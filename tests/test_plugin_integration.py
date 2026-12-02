import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest
from cynthia.bot.applications.tree import CommandTree
from cynthia.daemons import dman as dman_module
from cynthia.plugins import Plugin, PluginManager, read_manifest
from cynthia.utils.config import Config
from cynthia.utils.drive import Drive
from cynthia.utils.namespace import Namespace
from cynthia.utils.onmessage import OnMessage

from cynx.macros import Macro


def test_controller_daemons_are_owned_by_plugin(monkeypatch, tmp_path):
    monkeypatch.setattr(dman_module.DMan, "run_daemons", lambda self: None)
    plugins = PluginManager(tmp_path / "plugins.toml")
    plugins.active["cynx"] = read_manifest(
        Path(__file__).resolve().parents[1],
        Plugin("cynx", "https://github.com/serenagrace/cynx.git"),
    )
    context = SimpleNamespace(
        plugins=plugins,
        config=Config({}),
        env=Namespace({}),
        args=Namespace({}),
        drive_path=str(tmp_path),
    )
    manager = dman_module.DMan(context)
    try:
        assert manager.loaded_daemons["NXBTDaemon"].__module__ == "cynx.nxbt"
        assert manager.loaded_daemons["CyNXDaemon"].__module__ == "cynx.wired"
        assert manager.resources == {}
        assert not plugins.disabled
    finally:
        asyncio.run(manager.stop_daemons())


def test_controller_commands_and_saved_macros_require_plugin(tmp_path):
    async def run():
        original_tree = Macro._macro_tree
        Macro._macro_tree = None
        (tmp_path / "macros.json").write_text(json.dumps({"my_macro": "A"}))
        client = discord.Client(intents=discord.Intents.none())
        client.drive = Drive(tmp_path)
        client.plugins = PluginManager()
        from cynthia.utils.plugin_events import NoticeHandlers

        client.daemon_notice_handlers = NoticeHandlers()
        tree = CommandTree(client)
        try:
            await tree.load_commands()
            assert tree.get_command("connect") is None
            client.plugins.active["cynx"] = Plugin(
                "cynx", "", applications=("cynx.applications",)
            )
            _, errors = await tree.load_commands()
            assert not errors
            assert tree.get_command("connect") is not None
            assert tree.get_command("cynx") is not None
            assert Macro._macro_tree["my_macro"] == "A"
        finally:
            Macro._macro_tree = original_tree
            await client.close()

    asyncio.run(run())


def test_channel_input_uses_plugin_macro_tree(monkeypatch):
    from cynx.applications import channel_input

    monkeypatch.setitem(OnMessage.action_handlers, "nxbt", channel_input)

    async def run():
        original_tree = Macro._macro_tree
        Macro.bind_macro_tree({})
        daemon = SimpleNamespace(connected=True)
        dman = SimpleNamespace(
            running_daemons={"NXBTDaemon": daemon}, request=AsyncMock()
        )
        try:
            await OnMessage(action_type="nxbt").registered_action(
                SimpleNamespace(dman=dman), SimpleNamespace(content="A")
            )
            dman.request.assert_awaited_once()
            assert dman.request.await_args.args == ("NXBTDaemon", "queue")
            assert dman.request.await_args.kwargs["macro"] == "A"
        finally:
            Macro._macro_tree = original_tree

    asyncio.run(run())


def test_registered_channel_input_is_inert_after_plugin_is_disabled(monkeypatch):
    from cynx import applications

    handler = AsyncMock()
    monkeypatch.setattr(applications, "channel_input", handler)
    client = SimpleNamespace(plugins=SimpleNamespace(active={"cynx": object()}))
    asyncio.run(applications.registered_channel_input(client, object()))
    assert handler.await_count == 1
    client.plugins.active.clear()
    asyncio.run(applications.registered_channel_input(client, object()))
    assert handler.await_count == 1


def test_controller_and_cv_commands_can_load_together(tmp_path):
    pytest.importorskip("cycv.applications")

    async def run():
        original_tree = Macro._macro_tree
        client = discord.Client(intents=discord.Intents.none())
        client.drive = Drive(tmp_path)
        client.plugins = PluginManager()
        from cynthia.utils.plugin_events import NoticeHandlers

        client.daemon_notice_handlers = NoticeHandlers()
        client.plugins.active = {
            "cynx": Plugin("cynx", "", applications=("cynx.applications",)),
            "cycv": Plugin(
                "cycv", "", applications=("cycv.applications", "cycv.pokemon")
            ),
        }
        try:
            tree = CommandTree(client)
            _, errors = await tree.load_commands()
            assert not errors
            assert all(
                tree.get_command(name) is not None
                for name in (
                    "connect",
                    "cynx",
                    "show",
                    "set_hunt",
                    "set_status",
                    "pokemon",
                    "ev",
                )
            )
        finally:
            Macro._macro_tree = original_tree
            await client.close()

    asyncio.run(run())
