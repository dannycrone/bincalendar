"""Coordinator for the Bin Calendar integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BinCalendarApiClient, BinCalendarApiError
from .const import (
    ATTR_POSTCODE,
    ATTR_PROPERTY,
    CONF_POSTCODE,
    CONF_PROPERTY_DESCRIPTION,
    CONF_PROPERTY_NAME,
    CONF_UPDATE_INTERVAL,
    CONF_UPRN,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    UPDATE_INTERVALS,
)


class BinCalendarCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Handle fetching Telford bin calendar data."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        entry: ConfigEntry,
        api: BinCalendarApiClient,
    ) -> None:
        update_interval_key = entry.options.get(
            CONF_UPDATE_INTERVAL,
            entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
        )
        super().__init__(
            hass,
            logger=hass.data[DOMAIN]["logger"],
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=UPDATE_INTERVALS[update_interval_key],
        )
        self.config_entry = entry
        self._api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            payload = await self._api.async_get_collections(self.config_entry.data[CONF_UPRN])
        except BinCalendarApiError as err:
            raise UpdateFailed(str(err)) from err

        payload[ATTR_POSTCODE] = self.config_entry.data[CONF_POSTCODE]
        payload[ATTR_PROPERTY] = self.config_entry.data[CONF_PROPERTY_NAME]
        payload["property_description"] = self.config_entry.data[CONF_PROPERTY_DESCRIPTION]
        return payload
