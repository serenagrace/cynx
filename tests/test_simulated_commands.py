import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from discord import app_commands
from host_support import cynthia_host, cynthia_ipc

from cynx import applications as nxbt_app


def test_loop_command_uses_real_host_and_ipc(cynthia_host, cynthia_ipc):
    async def run():
        set_loop = AsyncMock(return_value={})
        async with cynthia_host() as bot:
            async with cynthia_ipc(bot, {"NXBTDaemon": {"set_loop": set_loop}}):
                interaction = SimpleNamespace(
                    client=bot,
                    response=SimpleNamespace(defer=AsyncMock()),
                    followup=SimpleNamespace(send=AsyncMock()),
                )
                await nxbt_app.loop.callback(interaction, True)
                set_loop.assert_awaited_once_with(loop=True)
                interaction.followup.send.assert_awaited_once()

    asyncio.run(run())


def test_nxbt_macro_autocomplete_is_bounded_and_case_insensitive(monkeypatch):
    async def run():
        from cynx.macros import Macro

        old_tree = Macro._macro_tree
        Macro._macro_tree = {"zoom": "A", "cleanup": "B", "uxie": "X"}
        try:
            choices = await nxbt_app.macro_autocomplete(SimpleNamespace(), "O")
        finally:
            Macro._macro_tree = old_tree

        assert [choice.value for choice in choices] == ["zoom"]

    asyncio.run(run())


def test_simulated_switch_connect_and_disconnect_only_call_daemon():
    async def run():
        daemon = SimpleNamespace(
            connected=False,
            connect=AsyncMock(return_value=True),
            disconnect=AsyncMock(return_value=True),
        )
        interaction = SimpleNamespace(
            client=SimpleNamespace(
                dman=SimpleNamespace(
                    running_daemons={"NXBTDaemon": daemon},
                    request=AsyncMock(return_value=True),
                )
            ),
            response=SimpleNamespace(defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

        await nxbt_app.connect.callback(interaction)
        interaction.client.dman.request.assert_awaited_once_with(
            "NXBTDaemon", "connect", backend=None, timeout=40
        )
        assert "Connected" in interaction.followup.send.await_args.args[0]

        interaction.response.defer.reset_mock()
        interaction.followup.send.reset_mock()
        daemon.connected = True
        await nxbt_app.disconnect.callback(interaction)
        interaction.client.dman.request.assert_awaited_with(
            "NXBTDaemon", "disconnect", backend=None, timeout=70
        )
        assert "Disconnected" in interaction.followup.send.await_args.args[0]

    asyncio.run(run())


def test_simulated_switch_and_queue_macro_only_queue_mocked_daemon():
    async def run():
        from cynx.macros import Macro

        old_tree = Macro._macro_tree
        Macro._macro_tree = {"zoom": "A"}
        try:
            daemon = SimpleNamespace(
                connected=True,
                queue=Mock(),
                unpause=Mock(),
            )
            interaction = SimpleNamespace(
                client=SimpleNamespace(
                    dman=SimpleNamespace(
                        running_daemons={"NXBTDaemon": daemon}, request=AsyncMock()
                    )
                ),
                response=SimpleNamespace(defer=AsyncMock()),
                followup=SimpleNamespace(send=AsyncMock()),
            )

            await nxbt_app.switch.callback(
                interaction,
                app_commands.Choice(name="A", value="A"),
            )
            request = interaction.client.dman.request
            assert request.await_args_list[0].args == ("NXBTDaemon", "queue")
            assert request.await_args_list[1].args == ("NXBTDaemon", "unpause")

            request.reset_mock()
            interaction.followup.send.reset_mock()
            await nxbt_app.queue_macro.callback(interaction, "zoom")
            request.assert_awaited_once_with("NXBTDaemon", "queue", macro="A")
            assert "Queued" in interaction.followup.send.await_args.args[0]
        finally:
            Macro._macro_tree = old_tree

    asyncio.run(run())


@pytest.mark.parametrize(
    "name,arguments,operation,fields",
    [
        ("pause", (), "pause", {}),
        ("unpause", (), "unpause", {}),
        ("loop", (True,), "set_loop", {"loop": True}),
        ("stop", (), "stop", {"timeout": 15}),
    ],
)
def test_controller_commands_defer_before_ipc(name, arguments, operation, fields):
    async def run():
        events = []

        async def defer(**kwargs):
            assert kwargs == {"thinking": False, "ephemeral": True}
            events.append("defer")

        async def request(peer, op, **kwargs):
            assert (peer, op, kwargs) == ("NXBTDaemon", operation, fields)
            events.append("ipc")

        async def send(*args, **kwargs):
            events.append("followup")

        interaction = SimpleNamespace(
            client=SimpleNamespace(dman=SimpleNamespace(request=request)),
            response=SimpleNamespace(defer=defer),
            followup=SimpleNamespace(send=send),
        )
        await getattr(nxbt_app, name).callback(interaction, *arguments)
        assert events == ["defer", "ipc", "followup"]

    asyncio.run(run())
