"""Binary sensors for the Bin Calendar integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.util import dt as dt_util

from .const import ATTR_BINS, ATTR_NEXT_COLLECTIONS, DOMAIN
from .coordinator import BinCalendarCoordinator
from .entity import BinCalendarEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bin Calendar binary sensors from a config entry."""

    coordinator: BinCalendarCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            CollectionTodayBinarySensor(coordinator),
            CollectionTomorrowBinarySensor(coordinator),
        ]
    )


class _BaseCollectionDayBinarySensor(BinCalendarEntity, BinarySensorEntity):
    """Shared collection day binary sensor implementation."""

    _offset = 0
    _unsub_midnight_refresh: CALLBACK_TYPE | None = None

    async def async_added_to_hass(self) -> None:
        """Schedule state writes when the local date changes."""

        await super().async_added_to_hass()
        self.async_on_remove(self._cancel_midnight_refresh)
        self._schedule_midnight_refresh()

    @property
    def is_on(self) -> bool:
        next_collection_date = self.coordinator.data.get("next_collection_date")
        if next_collection_date is None:
            return False
        target_date = dt_util.now().date() + timedelta(days=self._offset)
        return next_collection_date == target_date

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = super().extra_state_attributes
        attrs[ATTR_BINS] = self.coordinator.data.get(ATTR_NEXT_COLLECTIONS, [])
        return attrs

    def _cancel_midnight_refresh(self) -> None:
        """Cancel the scheduled midnight state write."""

        if self._unsub_midnight_refresh is not None:
            self._unsub_midnight_refresh()
            self._unsub_midnight_refresh = None

    def _schedule_midnight_refresh(self) -> None:
        """Schedule a state write at the next local midnight."""

        self._cancel_midnight_refresh()
        next_midnight = dt_util.start_of_local_day((dt_util.now() + timedelta(days=1)).date())
        self._unsub_midnight_refresh = async_track_point_in_time(
            self.hass,
            self._handle_midnight_refresh,
            next_midnight,
        )

    def _handle_midnight_refresh(self, now) -> None:
        """Refresh the stored binary state after the date rolls over."""

        self.async_write_ha_state()
        self._schedule_midnight_refresh()


class CollectionTodayBinarySensor(_BaseCollectionDayBinarySensor):
    """Whether collection is today."""

    _offset = 0
    _attr_name = "Collection today"
    _attr_icon = "mdi:calendar-today"
    _attr_unique_id = "collection_today"

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.config_entry.entry_id}_{self._attr_unique_id}"


class CollectionTomorrowBinarySensor(_BaseCollectionDayBinarySensor):
    """Whether collection is tomorrow."""

    _offset = 1
    _attr_name = "Collection tomorrow"
    _attr_icon = "mdi:calendar-arrow-right"
    _attr_unique_id = "collection_tomorrow"

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.config_entry.entry_id}_{self._attr_unique_id}"
