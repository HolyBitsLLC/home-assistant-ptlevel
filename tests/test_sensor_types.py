"""Tests for the sensor device-class table.

The expectations are checked against the Home Assistant constants installed in
the test environment, so a future HA release that changes a class's legal
units or state classes fails here instead of silently warning at runtime.
"""

import pytest
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.components.sensor.const import (
    DEVICE_CLASS_STATE_CLASSES,
    DEVICE_CLASS_UNITS,
)

from custom_components.ptlevel.const import (
    SENSOR_LAST_UPDATE,
    SENSOR_TANK_LEVEL,
    SENSOR_TANK_LEVEL_IN,
    SENSOR_TANK_VOLUME,
    SENSOR_TYPES,
)


def test_tank_level_is_a_percentage_without_a_device_class():
    """A level gauge is a ratio; it is not a water volume."""
    info = SENSOR_TYPES[SENSOR_TANK_LEVEL]

    assert info["unit"] == "%"
    assert info["device_class"] is None
    assert info["state_class"] == SensorStateClass.MEASUREMENT


def test_tank_depth_is_a_distance():
    info = SENSOR_TYPES[SENSOR_TANK_LEVEL_IN]
    device_class = SensorDeviceClass(info["device_class"])

    assert device_class is SensorDeviceClass.DISTANCE
    assert info["unit"] in DEVICE_CLASS_UNITS[device_class]
    assert (
        SensorStateClass(info["state_class"])
        in DEVICE_CLASS_STATE_CLASSES[device_class]
    )


def test_tank_volume_is_stored_volume():
    """Stored volume is VOLUME_STORAGE, not WATER and not VOLUME."""
    info = SENSOR_TYPES[SENSOR_TANK_VOLUME]
    device_class = SensorDeviceClass(info["device_class"])

    assert device_class is SensorDeviceClass.VOLUME_STORAGE
    assert info["unit"] in DEVICE_CLASS_UNITS[device_class]
    assert (
        SensorStateClass(info["state_class"])
        in DEVICE_CLASS_STATE_CLASSES[device_class]
    )


def test_last_update_is_a_unitless_timestamp():
    info = SENSOR_TYPES[SENSOR_LAST_UPDATE]

    assert info["device_class"] == SensorDeviceClass.TIMESTAMP
    assert info["unit"] is None
    assert info["state_class"] is None


@pytest.mark.parametrize(
    ("sensor_key", "info"),
    list(SENSOR_TYPES.items()),
)
def test_every_declared_device_class_unit_pair_is_legal(sensor_key, info):
    """No sensor may declare a device class and an illegal unit."""
    device_class = info.get("device_class")
    if device_class is None:
        return

    allowed_units = DEVICE_CLASS_UNITS.get(SensorDeviceClass(device_class))
    if allowed_units is None or info.get("unit") is None:
        return
    assert info["unit"] in allowed_units, sensor_key


@pytest.mark.parametrize(
    ("sensor_key", "info"),
    list(SENSOR_TYPES.items()),
)
def test_every_declared_state_class_is_legal_for_its_device_class(
    sensor_key, info
):
    """No sensor may pair a device class with an impossible state class."""
    device_class = info.get("device_class")
    state_class = info.get("state_class")
    if device_class is None or state_class is None:
        return

    allowed_states = DEVICE_CLASS_STATE_CLASSES.get(SensorDeviceClass(device_class))
    if allowed_states is None:
        return
    assert SensorStateClass(state_class) in allowed_states, sensor_key


def test_no_sensor_claims_to_be_water_consumption():
    """The device exposes no cumulative water usage, so nothing is WATER.

    ``SensorDeviceClass.WATER`` only accepts volume units and the ``total`` /
    ``total_increasing`` state classes; the integration has no such reading.
    """
    assert all(
        info.get("device_class") != SensorDeviceClass.WATER
        for info in SENSOR_TYPES.values()
    )
