import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from cynthia.daemons.dman import DMan

from cynx.manager import ControllerPolicy


def manager():
    dman = DMan.__new__(DMan)
    dman._DMan__running_daemons = {}
    dman._DMan__loaded_daemons = {
        "NXBTDaemon": type("Controller", (), {"MANAGER_POLICY": ControllerPolicy})
    }
    for name in ("_needs_restart", "_contained", "_intentional_stops"):
        setattr(dman, name, set())
    for name in (
        "_last_restart",
        "_recovery_attempts",
        "_healthy_since",
        "_guardian_incidents",
    ):
        setattr(dman, name, {})
    dman._guardian_snapshot = ()
    dman._shutting_down = False
    dman.stalled_daemons = Mock(return_value=[])
    return dman


def worker(alive=True):
    process = Mock()
    process.is_alive.return_value = alive
    process.exitcode = 1
    process.terminate.side_effect = lambda: setattr(
        process.is_alive, "return_value", False
    )
    return SimpleNamespace(process=process, ns=SimpleNamespace(run=True))


def test_shutdown_keeps_transport_alive_until_controller_disconnect_finishes():
    import asyncio

    events = []
    dman = DMan.__new__(DMan)
    nxbt = Mock(ns=SimpleNamespace(run=True, done=False))
    cynx = Mock(ns=SimpleNamespace(run=True, done=False))
    dman._DMan__running_daemons = {"CyNXDaemon": cynx, "NXBTDaemon": nxbt}
    dman._DMan__loaded_daemons = {
        "NXBTDaemon": type(
            "Controller",
            (),
            {"MANAGER_POLICY": ControllerPolicy, "STOP_BEFORE": ("CyNXDaemon",)},
        ),
        "CyNXDaemon": type("Transport", (), {}),
    }
    dman.resources, dman._resource_owners = {}, {}
    dman.manager = Mock()
    dman.manager.shutdown.side_effect = lambda: events.append("manager")
    nxbt.stop.side_effect = lambda: events.append("stop")

    def controller_alive():
        if not nxbt.ns.run and not nxbt.ns.done:
            assert cynx.ns.run
            events.append("disconnect")
            nxbt.ns.done = True
        return True

    def transport_alive():
        if not cynx.ns.run and not cynx.ns.done:
            assert "NXBTDaemon" not in dman.running_daemons
            events.append("release")
            cynx.ns.done = True
        return True

    nxbt.process.is_alive.side_effect = controller_alive
    cynx.process.is_alive.side_effect = transport_alive
    asyncio.run(dman.stop_daemons())

    assert events == ["stop", "disconnect", "release", "manager"]
    assert not dman.running_daemons


def test_non_allowlisted_controller_failure_stops_cynx_and_never_restarts(caplog):
    dman = manager()
    daemon = worker(alive=False)
    dman.running_daemons["NXBTDaemon"] = daemon

    async def timeout(*args, **kwargs):
        assert daemon.ns.run is False
        assert not dman.guardian_failures
        raise TimeoutError()

    dman.request = AsyncMock(side_effect=timeout)
    dman.restart_daemon = AsyncMock()

    async def run():
        await dman._monitor_daemons_once()
        incident = dman.guardian_failures
        assert len(incident) == 1
        assert incident[0]["daemon"] == "NXBTDaemon"
        assert incident[0]["exhausted"] is True
        assert incident[0]["incident_id"]
        dman._needs_restart.add("NXBTDaemon")
        await dman._monitor_daemons_once()
        assert dman.guardian_failures == incident
        dman.request.assert_awaited_once_with(
            "CyNXDaemon", "command", command="stop", timeout=10
        )
        dman.restart_daemon.assert_not_awaited()
        assert "NXBTDaemon" not in dman.running_daemons
        assert "CyNX stop was not confirmed" in caplog.text

    asyncio.run(run())
