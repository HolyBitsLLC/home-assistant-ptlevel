"""Tests for the PTLevel config and options flows."""

import inspect
from types import SimpleNamespace

from homeassistant import config_entries

from custom_components.ptlevel.config_flow import (
    PTLevelConfigFlow,
    PTLevelOptionsFlowHandler,
    _non_negative_float,
    _options_schema,
)


def test_options_flow_constructs_without_a_config_entry():
    """HA injects the entry; the handler must not require it in __init__."""
    handler = PTLevelOptionsFlowHandler()

    assert isinstance(handler, PTLevelOptionsFlowHandler)


def test_get_options_flow_returns_the_handler():
    flow = PTLevelConfigFlow.async_get_options_flow(SimpleNamespace())

    assert isinstance(flow, PTLevelOptionsFlowHandler)


def test_options_flow_does_not_assign_config_entry():
    """``OptionsFlow.config_entry`` is a read-only property in HA 2026.x.

    Assigning it in ``__init__`` raises AttributeError and breaks the flow.
    """
    source = inspect.getsource(PTLevelOptionsFlowHandler)

    assert "self.config_entry =" not in source


def test_options_flow_is_an_options_flow_on_every_supported_version():
    """The base class is picked per release, but always an OptionsFlow.

    Home Assistant 2025.2+ has ``OptionsFlowWithReload``; older releases only
    have ``OptionsFlow``. Both must yield a valid flow handler.
    """
    assert issubclass(PTLevelOptionsFlowHandler, config_entries.OptionsFlow)


def test_options_schema_contains_geometry_fields():
    schema = _options_schema({}, {})

    keys = {str(key) for key in schema.schema}
    assert {
        "update_interval",
        "tank_shape",
        "tank_diameter_in",
        "tank_length_in",
        "tank_width_in",
        "tank_full_height_in",
        "tank_capacity_gal",
    } <= keys


def test_options_schema_reads_existing_options():
    schema = _options_schema(
        {
            "update_interval": 600,
            "tank_shape": "cylinder",
            "tank_diameter_in": 24.0,
            "tank_full_height_in": 60.0,
        },
        {"update_interval": 300},
    )

    defaults = schema({})
    assert defaults["update_interval"] == 600
    assert defaults["tank_shape"] == "cylinder"
    assert defaults["tank_diameter_in"] == 24.0
    assert defaults["tank_full_height_in"] == 60.0


def test_options_schema_falls_back_to_entry_data_interval():
    """An entry created before the options flow existed still has a default."""
    schema = _options_schema({}, {"update_interval": 900})

    assert schema({})["update_interval"] == 900


def test_options_schema_tolerates_an_unknown_shape():
    schema = _options_schema({"tank_shape": "hexagon"}, {})

    assert schema({})["tank_shape"] == "rectangle"


def test_options_schema_accepts_a_complete_geometry_payload():
    schema = _options_schema({}, {})

    validated = schema(
        {
            "update_interval": 300,
            "tank_shape": "rectangle",
            "tank_length_in": 48.0,
            "tank_width_in": 24.0,
            "tank_full_height_in": 60.0,
            "tank_capacity_gal": 0.0,
            "tank_diameter_in": 0.0,
        }
    )

    assert validated["tank_length_in"] == 48.0


def test_non_negative_float_guard():
    assert _non_negative_float(None) == 0.0
    assert _non_negative_float("") == 0.0
    assert _non_negative_float("-3") == 0.0
    assert _non_negative_float("12.5") == 12.5
