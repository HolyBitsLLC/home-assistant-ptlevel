"""Config flow for PTLevel integration."""

import logging

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_API_BASE,
    CONF_PASSWORD,
    CONF_TANK_CAPACITY,
    CONF_TANK_DIAMETER,
    CONF_TANK_FULL_HEIGHT,
    CONF_TANK_LENGTH,
    CONF_TANK_SHAPE,
    CONF_TANK_WIDTH,
    CONF_UPDATE_INTERVAL,
    CONF_USERNAME,
    DEFAULT_API_BASE,
    DEFAULT_TANK_SHAPE,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    TANK_SHAPES,
)
from .geometry import validate_geometry

_LOGGER = logging.getLogger(__name__)

# ``OptionsFlowWithReload`` (Home Assistant 2025.8+) schedules a reload of the
# config entry when options change. Older releases only have ``OptionsFlow``;
# there the integration registers its own update listener (see
# ``__init__.py``), because mixing an update listener with the reload flow
# raises in Home Assistant.
_OPTIONS_FLOW_BASE = getattr(
    config_entries, "OptionsFlowWithReload", config_entries.OptionsFlow
)
OPTIONS_FLOW_AUTO_RELOAD = hasattr(config_entries, "OptionsFlowWithReload")


def _non_negative_float(value, default: float = 0.0) -> float:
    """Return a non-negative float, falling back to ``default``."""
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if result >= 0 else default


def _options_schema(current: dict, entry_data: dict | None = None) -> vol.Schema:
    """Build the options schema from the current options and entry data.

    Kept as a pure function so the flow's defaults and field set can be tested
    without an event loop. ``asyncio.run()`` in a test resets the loop on exit,
    and Home Assistant's ``HassEventLoopPolicy`` then raises
    ``RuntimeError: There is no current event loop`` for every later test.
    """
    entry_data = entry_data or {}

    shape = current.get(CONF_TANK_SHAPE, DEFAULT_TANK_SHAPE)
    if shape not in TANK_SHAPES:
        shape = DEFAULT_TANK_SHAPE

    update_interval = current.get(
        CONF_UPDATE_INTERVAL,
        entry_data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
    )

    return vol.Schema(
        {
            vol.Optional(
                CONF_UPDATE_INTERVAL, default=update_interval
            ): vol.All(vol.Coerce(int), vol.Range(min=60, max=3600)),
            vol.Optional(CONF_TANK_SHAPE, default=shape): vol.In(TANK_SHAPES),
            vol.Optional(
                CONF_TANK_DIAMETER,
                default=_non_negative_float(current.get(CONF_TANK_DIAMETER)),
            ): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional(
                CONF_TANK_LENGTH,
                default=_non_negative_float(current.get(CONF_TANK_LENGTH)),
            ): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional(
                CONF_TANK_WIDTH,
                default=_non_negative_float(current.get(CONF_TANK_WIDTH)),
            ): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional(
                CONF_TANK_FULL_HEIGHT,
                default=_non_negative_float(current.get(CONF_TANK_FULL_HEIGHT)),
            ): vol.All(vol.Coerce(float), vol.Range(min=0)),
            vol.Optional(
                CONF_TANK_CAPACITY,
                default=_non_negative_float(current.get(CONF_TANK_CAPACITY)),
            ): vol.All(vol.Coerce(float), vol.Range(min=0)),
        }
    )


class PTLevelConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for PTLevel."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> FlowResult:
        """Handle the initial step."""
        errors = {}

        if user_input is not None:
            # TODO: Validate credentials against PTDevices API once endpoints are known.
            # For now, we accept the input and create the entry.
            await self.async_set_unique_id(user_input[CONF_USERNAME])
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=user_input[CONF_USERNAME],
                data=user_input,
            )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME): str,
                vol.Required(CONF_PASSWORD): str,
                vol.Optional(CONF_API_BASE, default=DEFAULT_API_BASE): str,
                vol.Optional(
                    CONF_UPDATE_INTERVAL, default=DEFAULT_UPDATE_INTERVAL
                ): vol.All(vol.Coerce(int), vol.Range(min=60, max=3600)),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
            description_placeholders={
                "docs_url": "https://github.com/HolyBitsLLC/home-assistant-ptlevel"
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> "PTLevelOptionsFlowHandler":
        """Return the options flow for this handler.

        Home Assistant instantiates the flow and injects the config entry
        itself. Do not pass ``config_entry`` to the constructor: since
        2024.11 ``OptionsFlow.config_entry`` is a read-only property, so
        assigning it raises ``AttributeError``.
        """
        return PTLevelOptionsFlowHandler()


class PTLevelOptionsFlowHandler(_OPTIONS_FLOW_BASE):
    """Handle PTLevel options, including optional tank geometry."""

    async def async_step_init(self, user_input=None) -> FlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}
        current = (
            dict(user_input)
            if user_input is not None
            else dict(self.config_entry.options)
        )

        if user_input is not None:
            error = validate_geometry(user_input)
            if error is None:
                return self.async_create_entry(title="", data=user_input)
            errors["base"] = error

        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(current, self.config_entry.data),
            errors=errors,
            description_placeholders={
                "vendor_url": "https://ptdevices.com",
            },
        )
