"""Tank-geometry helpers for deriving volume from level depth.

The PTDevices API reports ``volumeLevel`` only when the tank geometry is
configured in the vendor portal. When it is zero, the integration can derive a
volume from the reported depth and geometry the user enters in the options
flow.

A derived volume is only as accurate as that geometry: a straight-walled
cylinder or rectangular tank is assumed, and the result is clamped to the
configured full height and capacity. Curved, tapered, or irregular tanks will
not match. The vendor's own value always wins when it is non-zero.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from .const import (
    CONF_TANK_CAPACITY,
    CONF_TANK_DIAMETER,
    CONF_TANK_FULL_HEIGHT,
    CONF_TANK_LENGTH,
    CONF_TANK_SHAPE,
    CONF_TANK_WIDTH,
    DEFAULT_TANK_SHAPE,
    TANK_SHAPE_CYLINDER,
)

#: One US liquid gallon is exactly 231 cubic inches.
CUBIC_INCHES_PER_GALLON = 231.0

#: Volume sources reported on the tank-volume sensor.
VOLUME_SOURCE_VENDOR = "vendor"
VOLUME_SOURCE_COMPUTED = "computed"
VOLUME_SOURCE_UNAVAILABLE = "unavailable"


def _number(value: Any) -> float | None:
    """Return ``value`` as a finite float, or ``None`` when not parseable."""
    if value is None or value == "":
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(result):
        return None
    return result


def _length(value: Any) -> float:
    """Return a non-negative length; missing or negative values become 0."""
    result = _number(value)
    if result is None or result < 0:
        return 0.0
    return result


def get_tank_geometry(options: Mapping[str, Any] | None) -> dict[str, Any]:
    """Normalize config-entry options into a geometry mapping."""
    options = options or {}
    shape = options.get(CONF_TANK_SHAPE, DEFAULT_TANK_SHAPE)
    if shape != TANK_SHAPE_CYLINDER:
        shape = DEFAULT_TANK_SHAPE
    return {
        "shape": shape,
        "diameter_in": _length(options.get(CONF_TANK_DIAMETER)),
        "length_in": _length(options.get(CONF_TANK_LENGTH)),
        "width_in": _length(options.get(CONF_TANK_WIDTH)),
        "full_height_in": _length(options.get(CONF_TANK_FULL_HEIGHT)),
        "capacity_gal": _length(options.get(CONF_TANK_CAPACITY)),
    }


def has_geometry(geometry: Mapping[str, Any]) -> bool:
    """Return True when at least one geometry value is set."""
    return any(
        geometry.get(key, 0) > 0
        for key in (
            "diameter_in",
            "length_in",
            "width_in",
            "full_height_in",
            "capacity_gal",
        )
    )


def cross_section_area_in2(geometry: Mapping[str, Any]) -> float | None:
    """Return the tank's horizontal cross-section in square inches.

    Order of preference:
    1. cylinder diameter,
    2. rectangle length x width,
    3. capacity / full height (when only those two are known).
    """
    diameter = geometry.get("diameter_in", 0.0)
    if geometry.get("shape") == TANK_SHAPE_CYLINDER:
        if diameter > 0:
            return math.pi * (diameter / 2.0) ** 2
    else:
        length = geometry.get("length_in", 0.0)
        width = geometry.get("width_in", 0.0)
        if length > 0 and width > 0:
            return length * width

    capacity = geometry.get("capacity_gal", 0.0)
    full_height = geometry.get("full_height_in", 0.0)
    if capacity > 0 and full_height > 0:
        return capacity * CUBIC_INCHES_PER_GALLON / full_height
    return None


def derive_volume_gallons(
    depth_in: Any, geometry: Mapping[str, Any]
) -> float | None:
    """Derive a volume in US gallons from depth and tank geometry.

    Returns ``None`` when the geometry is insufficient (or the depth is not a
    usable number); ``0.0`` is a valid result for an empty tank.
    """
    depth = _number(depth_in)
    if depth is None:
        return None
    depth = max(depth, 0.0)

    area = cross_section_area_in2(geometry)
    if area is None:
        return None

    full_height = geometry.get("full_height_in", 0.0)
    if full_height > 0:
        depth = min(depth, full_height)

    volume = area * depth / CUBIC_INCHES_PER_GALLON

    capacity = geometry.get("capacity_gal", 0.0)
    if capacity > 0:
        volume = min(volume, capacity)
    return volume


def resolve_volume(
    vendor_volume: Any, depth_in: Any, geometry: Mapping[str, Any]
) -> tuple[float, str]:
    """Pick the reported volume and its source.

    Prefer the vendor-reported value whenever it is greater than zero; fall
    back to the geometry-derived value; otherwise report ``0.0`` and mark the
    source unavailable.
    """
    vendor = _number(vendor_volume)
    if vendor is not None and vendor > 0:
        return vendor, VOLUME_SOURCE_VENDOR

    computed = derive_volume_gallons(depth_in, geometry)
    if computed is not None:
        return computed, VOLUME_SOURCE_COMPUTED

    return 0.0, VOLUME_SOURCE_UNAVAILABLE


def validate_geometry(options: Mapping[str, Any] | None) -> str | None:
    """Validate a geometry options payload.

    Returns an error key (``"invalid_geometry"``) when the user supplied a
    partial geometry, ``None`` when the geometry is either fully absent
    (derivation disabled) or usable.
    """
    geometry = get_tank_geometry(options)
    if not has_geometry(geometry):
        return None

    if geometry.get("full_height_in", 0.0) <= 0:
        return "invalid_geometry"

    if geometry.get("shape") == TANK_SHAPE_CYLINDER:
        if geometry.get("diameter_in", 0.0) > 0:
            return None
    elif (
        geometry.get("length_in", 0.0) > 0
        and geometry.get("width_in", 0.0) > 0
    ):
        return None

    # Capacity plus full height is enough to recover the cross-section.
    if geometry.get("capacity_gal", 0.0) > 0:
        return None
    return "invalid_geometry"
