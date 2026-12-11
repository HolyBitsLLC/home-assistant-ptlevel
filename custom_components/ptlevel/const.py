"""Constants for the PTLevel integration."""

DOMAIN = "ptlevel"

# API Configuration
DEFAULT_API_BASE = "https://ptdevices.com"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_API_BASE = "api_base"
CONF_UPDATE_INTERVAL = "update_interval"

DEFAULT_UPDATE_INTERVAL = 300  # 5 minutes

# Tank geometry, supplied by the user in the options flow. All lengths are
# inches and capacity is US gallons. The PTDevices account only reports a
# non-zero ``volumeLevel`` when tank geometry is configured in the vendor
# portal; these options let Home Assistant derive the volume instead.
CONF_TANK_SHAPE = "tank_shape"
CONF_TANK_DIAMETER = "tank_diameter_in"
CONF_TANK_LENGTH = "tank_length_in"
CONF_TANK_WIDTH = "tank_width_in"
CONF_TANK_FULL_HEIGHT = "tank_full_height_in"
CONF_TANK_CAPACITY = "tank_capacity_gal"

TANK_SHAPE_CYLINDER = "cylinder"
TANK_SHAPE_RECTANGLE = "rectangle"
TANK_SHAPES = [TANK_SHAPE_CYLINDER, TANK_SHAPE_RECTANGLE]
DEFAULT_TANK_SHAPE = TANK_SHAPE_RECTANGLE

# Sensor types
SENSOR_TANK_LEVEL = "tank_level"
SENSOR_TANK_LEVEL_IN = "tank_level_inches"
SENSOR_TANK_VOLUME = "tank_volume"
SENSOR_BATTERY_VOLTAGE = "battery_voltage"
SENSOR_TEMPERATURE = "temperature"
SENSOR_BATTERY_STATUS = "battery_status"
SENSOR_ONLINE = "online"
SENSOR_FIRMWARE = "firmware_version"
SENSOR_LAST_UPDATE = "last_update"

# Device-class notes (verified against Home Assistant 2026.10.4,
# ``homeassistant/components/sensor/const.py``):
#
# * ``SensorDeviceClass.WATER`` is a *water consumption* class: it only allows
#   volume units (gal/L/m³/ft³/CCF/MCF) and the ``total``/``total_increasing``
#   state classes. Setting it on a ``%`` level sensor is invalid and would only
#   log "not a valid unit for the device class" instead of making the entity
#   usable on the Energy dashboard.
# * ``SensorDeviceClass.VOLUME_STORAGE`` is the class for a stored volume (a
#   tank/reservoir). It allows any volume unit and requires ``measurement``,
#   which is exactly what a live tank-volume reading is.
# * ``SensorDeviceClass.VOLUME`` is also consumption-shaped (``total`` /
#   ``total_increasing`` only), so it is wrong for a tank volume as well.
# * A percentage level gauge is a ratio, not a volume. It stays unit-less by
#   device class (``unit: %`` + ``state_class: measurement``).
SENSOR_TYPES = {
    SENSOR_TANK_LEVEL: {
        "name": "Tank Level",
        "unit": "%",
        "device_class": None,
        "icon": "mdi:water-percent",
        "state_class": "measurement",
    },
    SENSOR_TANK_LEVEL_IN: {
        "name": "Tank Depth",
        "unit": "in",
        "device_class": "distance",
        "icon": "mdi:arrow-collapse-vertical",
        "state_class": "measurement",
    },
    SENSOR_TANK_VOLUME: {
        "name": "Tank Volume",
        "unit": "gal",
        "device_class": "volume_storage",
        "icon": "mdi:water",
        "state_class": "measurement",
    },
    SENSOR_BATTERY_VOLTAGE: {
        "name": "Battery Voltage",
        "unit": "V",
        "device_class": "voltage",
        "icon": "mdi:battery",
        "state_class": "measurement",
    },
    SENSOR_TEMPERATURE: {
        "name": "Temperature",
        "unit": "°F",
        "device_class": "temperature",
        "icon": "mdi:thermometer",
        "state_class": "measurement",
    },
    SENSOR_BATTERY_STATUS: {
        "name": "Battery Status",
        "unit": None,
        "device_class": None,
        "icon": "mdi:battery-check",
        "state_class": None,
    },
    SENSOR_ONLINE: {
        "name": "Online",
        "unit": None,
        # "connectivity" is a BinarySensorDeviceClass, not a SensorDeviceClass;
        # this entity is a text state, so it carries no sensor device class.
        "device_class": None,
        "icon": "mdi:cloud-check",
        "state_class": None,
    },
    SENSOR_FIRMWARE: {
        "name": "Firmware Version",
        "unit": None,
        "device_class": None,
        "icon": "mdi:chip",
        "state_class": None,
    },
    SENSOR_LAST_UPDATE: {
        "name": "Last Update",
        "unit": None,
        "device_class": "timestamp",
        "icon": "mdi:clock-outline",
        "state_class": None,
    },
}
