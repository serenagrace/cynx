from pathlib import Path

import pytest
from cynthia.plugins import Plugin, PluginManager, read_manifest


@pytest.fixture
def cynx_registry():
    manager = PluginManager()
    manager.active["cynx"] = read_manifest(
        Path(__file__).resolve().parents[1], Plugin("cynx", "")
    )
    return manager.settings_registry()
