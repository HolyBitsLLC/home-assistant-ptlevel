"""The PTLevel integration."""

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .api import PTDevicesAPI
from .const import (
    CONF_API_BASE,
    CONF_PASSWORD,
    CONF_UPDATE_INTERVAL,
    CONF_USERNAME,
    DEFAULT_API_BASE,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
)
from .coordinator import PTLevelCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR]

# Home Assistant 2025.8+ ships ``OptionsFlowWithReload``, which reloads the
# entry when options change. On older releases the integration reloads it from
# an update listener instead.
OPTIONS_FLOW_AUTO_RELOAD = hasattr(config_entries, "OptionsFlowWithReload")


async def _async_options_updated(
    hass: HomeAssistant, entry: ConfigEntry
) -> None:
    """Reload the entry after the options flow saved new options."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up PTLevel from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    update_interval = entry.options.get(
        CONF_UPDATE_INTERVAL,
        entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
    )

    api = PTDevicesAPI(
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        base_url=entry.data.get(CONF_API_BASE, DEFAULT_API_BASE),
        update_interval=update_interval,
    )

    # Authenticate on setup
    if not await api.authenticate():
        # Config flow should prevent this, but handle gracefully
        return False

    coordinator = PTLevelCoordinator(hass, api, options=entry.options)

    # Fetch initial data so we have data when entities subscribe
    await coordinator.async_config_entry_first_refresh()

    hass.data[DOMAIN][entry.entry_id] = coordinator

    if not OPTIONS_FLOW_AUTO_RELOAD:
        entry.async_on_unload(
            entry.add_update_listener(_async_options_updated)
        )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.api_client.close()

    return unload_ok
