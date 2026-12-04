import time
from types import SimpleNamespace

import pytest
from cynthia.utils.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cynx.routes import create_router


def test_inputs_are_available_without_twitch():
    context = SimpleNamespace(
        active_plugins={"cyapi", "cynx"},
        config=Config({"cystream": {"delay_ms": 100}, "obsfeed": {"delay_ms": 300}}),
        uns=SimpleNamespace(pressed_buttons=["A"]),
    )
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        assert 'id="DPAD_UP"' in client.get("/pane/inputs").text
        assert client.get("/api/inputs").json() == {"pressed": ["A"]}


def test_inputs_are_delayed_to_match_video():
    pytest.importorskip("cycapture.timing")
    context = SimpleNamespace(
        active_plugins={"cyapi", "cynx"},
        config=Config({"cystream": {"delay_ms": 100}, "obsfeed": {"delay_ms": 300}}),
        uns=SimpleNamespace(pressed_buttons=["A"]),
    )
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        time.sleep(0.4)
        context.uns.pressed_buttons = ["B"]
        time.sleep(0.15)
        assert client.get("/api/inputs?delayed=true").json() == {"pressed": ["B"]}
        assert client.get("/api/inputs?delayed=true&feed=obs").json() == {
            "pressed": ["A"]
        }


def test_controller_api_and_overlay_switches_are_independent():
    context = SimpleNamespace(
        active_plugins={"cyapi", "cynx"},
        config=Config({"cynx": {"api_enabled": False, "overlay_enabled": True}}),
        uns=SimpleNamespace(pressed_buttons=[]),
    )
    router = create_router(context)
    assert router.routes == []
    assert "API is disabled" in router.cynthia_web_warnings[0]
    context.config.set("cynx.api_enabled", True)
    context.config.set("cynx.overlay_enabled", False)
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        assert client.get("/api/inputs").json() == {"pressed": []}
        assert client.get("/pane/inputs").status_code == 404
