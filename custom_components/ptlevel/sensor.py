"""Sensor platform for PTLevel integration."""

from datetime import UTC
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    SENSOR_BATTERY_STATUS,
    SENSOR_BATTERY_VOLTAGE,
    SENSOR_FIRMWARE,
    SENSOR_LAST_UPDATE,
    SENSOR_ONLINE,
    SENSOR_TANK_LEVEL,
    SENSOR_TANK_LEVEL_IN,
    SENSOR_TANK_VOLUME,
    SENSOR_TEMPERATURE,
    SENSOR_TYPES,
)
from .coordinator import PTLevelCoordinator
from .timestamp import parse_timestamp


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up PTLevel sensor based on a config entry."""
    coordinator: PTLevelCoordinator = hass.data[DOMAIN][entry.entry_id]

    try:
        time_zone = ZoneInfo(hass.config.time_zone)
    except (ZoneInfoNotFoundError, ValueError):
        time_zone = UTC

    entities = []
    for device in coordinator.data.get("devices", []):
        for sensor_key, sensor_info in SENSOR_TYPES.items():
            entities.append(
                PTLevelSensor(
                    coordinator=coordinator,
                    device=dict(device),
                    sensor_key=sensor_key,
                    sensor_info=sensor_info,
                    time_zone=time_zone,
                )
            )

    async_add_entities(entities)


class PTLevelSensor(CoordinatorEntity, SensorEntity):
    """Representation of a PTLevel Sensor."""

    def __init__(
        self,
        coordinator: PTLevelCoordinator,
        device: dict,
        sensor_key: str,
        sensor_info: dict,
        time_zone=UTC,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._device_id = device["id"]
        self._sensor_key = sensor_key
        self._time_zone = time_zone
        self._attr_name = f"{device['name']} {sensor_info['name']}"
        self._attr_unique_id = f"{device['id']}_{sensor_key}"
        self._attr_native_unit_of_measurement = sensor_info.get("unit")
        self._attr_device_class = sensor_info.get("device_class")
        self._attr_icon = sensor_info.get("icon")
        if sensor_info.get("state_class"):
            self._attr_state_class = sensor_info["state_class"]

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device["id"])},
            name=device["name"],
            manufacturer="ParemTech",
            model="PTLevel Wireless Tank Monitor",
            sw_version=device.get("firmware_version"),
            hw_version=(
                f"TX v{device.get('tx_version', '')}"
                if device.get("tx_version")
                else None
            ),
            configuration_url="https://ptdevices.com",
        )

    def _device_data(self) -> dict | None:
        """Return the latest coordinator payload for this device."""
        for device in self.coordinator.data.get("devices", []):
            if device["id"] == self._device_id:
                return device
        return None

    @property
    def native_value(self):
        """Return the state of the sensor."""
        device = self._device_data()
        if device is None:
            return None

        if self._sensor_key == SENSOR_TANK_LEVEL:
            return device.get("level_percent")
        if self._sensor_key == SENSOR_TANK_LEVEL_IN:
            return device.get("level_inches")
        if self._sensor_key == SENSOR_TANK_VOLUME:
            return device.get("volume")
        if self._sensor_key == SENSOR_BATTERY_VOLTAGE:
            return device.get("battery_voltage")
        if self._sensor_key == SENSOR_TEMPERATURE:
            return device.get("temperature")
        if self._sensor_key == SENSOR_BATTERY_STATUS:
            return "Good" if device.get("battery_ok") else "Low"
        if self._sensor_key == SENSOR_ONLINE:
            return "Online" if device.get("online") else "Offline"
        if self._sensor_key == SENSOR_FIRMWARE:
            return device.get("firmware_version")
        if self._sensor_key == SENSOR_LAST_UPDATE:
            # Home Assistant requires an aware datetime for the timestamp
            # device class; the vendor string has no zone, so parse it in the
            # HA instance time zone.
            return parse_timestamp(device.get("last_updated"), self._time_zone)
        return None

    @property
    def extra_state_attributes(self):
        """Expose whether the volume was reported or derived."""
        if self._sensor_key != SENSOR_TANK_VOLUME:
            return None
        device = self._device_data()
        if device is None:
            return None
        return {
            "volume_source": device.get("volume_source", "unavailable"),
            "vendor_volume": device.get("volume_vendor"),
        }
