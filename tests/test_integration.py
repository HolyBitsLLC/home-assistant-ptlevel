"""Tests for PTLevel Home Assistant integration."""

import json
from pathlib import Path

COMPONENT_DIR = Path(__file__).parent.parent / "custom_components" / "ptlevel"


def test_manifest_valid():
    """Verify manifest.json is valid JSON and has required fields."""
    manifest = json.loads((COMPONENT_DIR / "manifest.json").read_text())
    assert manifest["domain"] == "ptlevel"
    assert "name" in manifest
    assert manifest.get("iot_class") == "cloud_polling"
    assert manifest.get("config_flow") is True


def test_strings_valid():
    """Verify strings.json is valid JSON."""
    strings = json.loads((COMPONENT_DIR / "strings.json").read_text())
    assert "config" in strings


def test_translations_valid():
    """Verify translations/en.json is valid JSON."""
    translations = json.loads(
        (COMPONENT_DIR / "translations" / "en.json").read_text()
    )
    assert "config" in translations


def test_constants():
    """Verify const.py has required constants."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "const", COMPONENT_DIR / "const.py"
    )
    const = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(const)
    assert const.DOMAIN == "ptlevel"
    assert const.CONF_USERNAME == "username"
    assert const.CONF_PASSWORD == "password"


def test_services_yaml_exists():
    """Verify services.yaml exists (even if mostly commented)."""
    assert (COMPONENT_DIR / "services.yaml").exists()


def test_options_flow_strings_present():
    """The options flow must ship labels for every geometry field."""
    strings = json.loads((COMPONENT_DIR / "strings.json").read_text())
    data = strings["options"]["step"]["init"]["data"]
    for key in (
        "update_interval",
        "tank_shape",
        "tank_diameter_in",
        "tank_length_in",
        "tank_width_in",
        "tank_full_height_in",
        "tank_capacity_gal",
    ):
        assert key in data
    assert "invalid_geometry" in strings["options"]["error"]


def test_translations_options_flow_present():
    """translations/en.json must mirror strings.json."""
    translations = json.loads(
        (COMPONENT_DIR / "translations" / "en.json").read_text()
    )
    assert "options" in translations
    assert "init" in translations["options"]["step"]
