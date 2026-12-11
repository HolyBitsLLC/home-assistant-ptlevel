"""Data update coordinator for PTLevel."""

import logging
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_UPDATE_INTERVAL, DOMAIN
from .geometry import get_tank_geometry, resolve_volume

_LOGGER = logging.getLogger(__name__)


class PTLevelCoordinator(DataUpdateCoordinator):
    """My custom coordinator."""

    def __init__(
        self,
        hass: HomeAssistant,
        api_client,
        options: Mapping[str, Any] | None = None,
    ) -> None:
        """Initialize my coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=api_client.update_interval or DEFAULT_UPDATE_INTERVAL
            ),
        )
        self.api_client = api_client
        self.options = dict(options or {})
        self.tank_geometry = get_tank_geometry(self.options)

    async def _async_update_data(self):
        """Fetch data from API endpoint.

        This is the place to pre-process the data to lookup tables
        so entities can quickly look up their data.
        """
        try:
            data = await self.api_client.fetch_data()
        except Exception as err:
            raise UpdateFailed(f"Error communicating with API: {err}") from err

        # The vendor only reports a volume when tank geometry is configured in
        # the PTLevel portal. Keep the raw value, prefer it when non-zero, and
        # otherwise derive a volume from the depth and the user-supplied tank
        # geometry (see geometry.py for the caveats).
        for device in data.get("devices", []):
            vendor_volume = device.get("volume")
            volume, source = resolve_volume(
                vendor_volume,
                device.get("level_inches"),
                self.tank_geometry,
            )
            device["volume_vendor"] = vendor_volume
            device["volume"] = volume
            device["volume_source"] = source

        return data
