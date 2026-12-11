"""Tests for derived tank volume from user-supplied geometry."""

import math

import pytest

from custom_components.ptlevel.const import (
    CONF_TANK_CAPACITY,
    CONF_TANK_DIAMETER,
    CONF_TANK_FULL_HEIGHT,
    CONF_TANK_LENGTH,
    CONF_TANK_SHAPE,
    CONF_TANK_WIDTH,
    TANK_SHAPE_CYLINDER,
    TANK_SHAPE_RECTANGLE,
)
from custom_components.ptlevel.geometry import (
    CUBIC_INCHES_PER_GALLON,
    VOLUME_SOURCE_COMPUTED,
    VOLUME_SOURCE_UNAVAILABLE,
    VOLUME_SOURCE_VENDOR,
    derive_volume_gallons,
    get_tank_geometry,
    resolve_volume,
    validate_geometry,
)


def test_cylinder_volume_from_diameter_and_depth():
    """A cylinder uses pi * r^2 as its cross-section."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_CYLINDER,
        CONF_TANK_DIAMETER: 24,
        CONF_TANK_FULL_HEIGHT: 60,
    }
    geometry = get_tank_geometry(options)
    expected = math.pi * (24 / 2) ** 2 * 12 / CUBIC_INCHES_PER_GALLON

    assert derive_volume_gallons(12, geometry) == pytest.approx(expected)


def test_rectangle_volume_from_length_width_and_depth():
    """A rectangular tank uses length * width as its cross-section."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_LENGTH: 48,
        CONF_TANK_WIDTH: 24,
        CONF_TANK_FULL_HEIGHT: 60,
    }
    geometry = get_tank_geometry(options)
    expected = 48 * 24 * 12 / CUBIC_INCHES_PER_GALLON

    assert derive_volume_gallons(12, geometry) == pytest.approx(expected)


def test_cylinder_ignores_rectangle_dimensions():
    """Length/width are not used when the tank is configured as a cylinder."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_CYLINDER,
        CONF_TANK_LENGTH: 48,
        CONF_TANK_WIDTH: 24,
        CONF_TANK_FULL_HEIGHT: 60,
    }

    assert derive_volume_gallons(12, get_tank_geometry(options)) is None


def test_rectangle_ignores_the_diameter():
    """Diameter is not used when the tank is configured as a rectangle."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_DIAMETER: 24,
        CONF_TANK_FULL_HEIGHT: 60,
    }

    assert derive_volume_gallons(12, get_tank_geometry(options)) is None


def test_capacity_and_full_height_recover_cross_section():
    """Capacity plus full height is enough when no width/diameter is given."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_FULL_HEIGHT: 40,
        CONF_TANK_CAPACITY: 100,
    }
    geometry = get_tank_geometry(options)

    assert derive_volume_gallons(20, geometry) == pytest.approx(50.0)


def test_depth_is_clamped_to_full_height():
    """A depth beyond the tank height cannot exceed the tank's own volume."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_LENGTH: 10,
        CONF_TANK_WIDTH: 10,
        CONF_TANK_FULL_HEIGHT: 24,
    }
    geometry = get_tank_geometry(options)

    assert derive_volume_gallons(100, geometry) == pytest.approx(
        10 * 10 * 24 / CUBIC_INCHES_PER_GALLON
    )


def test_derived_volume_is_capped_by_capacity():
    """The declared capacity caps a geometrically larger result."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_LENGTH: 100,
        CONF_TANK_WIDTH: 100,
        CONF_TANK_FULL_HEIGHT: 100,
        CONF_TANK_CAPACITY: 10,
    }
    geometry = get_tank_geometry(options)

    assert derive_volume_gallons(50, geometry) == pytest.approx(10.0)


def test_zero_depth_is_an_empty_tank_not_an_unknown_value():
    """A reported 0 in is a real empty tank, so the volume is 0 gal."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_LENGTH: 10,
        CONF_TANK_WIDTH: 10,
        CONF_TANK_FULL_HEIGHT: 24,
    }

    assert derive_volume_gallons(0, get_tank_geometry(options)) == 0.0


def test_vendor_zero_falls_back_to_computed_volume():
    """A vendor 0 means 'not configured'; use the geometry instead."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_LENGTH: 48,
        CONF_TANK_WIDTH: 24,
        CONF_TANK_FULL_HEIGHT: 60,
    }
    geometry = get_tank_geometry(options)

    volume, source = resolve_volume(0, 12, geometry)

    assert source == VOLUME_SOURCE_COMPUTED
    assert volume == pytest.approx(48 * 24 * 12 / CUBIC_INCHES_PER_GALLON)


def test_non_zero_vendor_volume_wins():
    """A real vendor value is authoritative, even with geometry configured."""
    options = {
        CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
        CONF_TANK_LENGTH: 48,
        CONF_TANK_WIDTH: 24,
        CONF_TANK_FULL_HEIGHT: 60,
    }
    geometry = get_tank_geometry(options)

    volume, source = resolve_volume(123.4, 12, geometry)

    assert (volume, source) == (123.4, VOLUME_SOURCE_VENDOR)


def test_negative_vendor_volume_is_not_trusted():
    """A nonsensical vendor value is treated as missing."""
    geometry = get_tank_geometry({})

    volume, source = resolve_volume(-5, None, geometry)

    assert (volume, source) == (0.0, VOLUME_SOURCE_UNAVAILABLE)


def test_no_geometry_and_no_vendor_volume_is_unavailable():
    """Without vendor data or geometry there is nothing to report."""
    volume, source = resolve_volume(0, 12, get_tank_geometry({}))

    assert (volume, source) == (0.0, VOLUME_SOURCE_UNAVAILABLE)


def test_validate_geometry_allows_disabled():
    """All-zero geometry means 'do not derive', which is valid."""
    assert validate_geometry({}) is None
    assert validate_geometry({CONF_TANK_DIAMETER: 0}) is None


@pytest.mark.parametrize(
    "options",
    [
        {CONF_TANK_FULL_HEIGHT: 60},
        {CONF_TANK_SHAPE: TANK_SHAPE_CYLINDER, CONF_TANK_FULL_HEIGHT: 60},
        {
            CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
            CONF_TANK_LENGTH: 48,
            CONF_TANK_FULL_HEIGHT: 60,
        },
        {CONF_TANK_DIAMETER: 24},
    ],
)
def test_validate_geometry_rejects_partial_geometry(options):
    """A partial geometry would silently produce nothing, so reject it."""
    assert validate_geometry(options) == "invalid_geometry"


@pytest.mark.parametrize(
    "options",
    [
        {
            CONF_TANK_SHAPE: TANK_SHAPE_CYLINDER,
            CONF_TANK_DIAMETER: 24,
            CONF_TANK_FULL_HEIGHT: 60,
        },
        {
            CONF_TANK_SHAPE: TANK_SHAPE_RECTANGLE,
            CONF_TANK_LENGTH: 48,
            CONF_TANK_WIDTH: 24,
            CONF_TANK_FULL_HEIGHT: 60,
        },
        {CONF_TANK_FULL_HEIGHT: 60, CONF_TANK_CAPACITY: 100},
    ],
)
def test_validate_geometry_accepts_complete_geometry(options):
    assert validate_geometry(options) is None


def test_unknown_shape_falls_back_to_default():
    geometry = get_tank_geometry({CONF_TANK_SHAPE: "hexagon"})

    assert geometry["shape"] == TANK_SHAPE_RECTANGLE
