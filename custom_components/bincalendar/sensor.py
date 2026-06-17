"""Sensors for the Bin Calendar integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import BinCollection
from .const import (
    ATTR_BINS,
    ATTR_CALENDAR_ROUND,
    ATTR_DESCRIPTION,
    ATTR_IMAGE_URL,
    ATTR_NEXT_COLLECTIONS,
    DOMAIN,
)
from .coordinator import BinCalendarCoordinator
from .entity import BinCalendarEntity


@dataclass(slots=True, frozen=True)
class BinCalendarCollectionDescription:
    """Descriptor for per-bin entities."""

    kind: str
    suffix: str


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bin Calendar sensors from a config entry."""

    coordinator: BinCalendarCoordinator = hass.data[DOMAIN][entry.entry_id]
    collections: list[BinCollection] = coordinator.data["collections"]

    entities: list[SensorEntity] = [
        NextCollectionDateSensor(coordinator),
        NextCollectionBinsSensor(coordinator),
        CalendarRoundSensor(coordinator),
    ]

    for collection in collections:
        entities.append(CollectionDateSensor(coordinator, collection.key, collection.name, "next"))
        entities.append(CollectionDateSensor(coordinator, collection.key, collection.name, "last"))

    async_add_entities(entities)


class NextCollectionDateSensor(BinCalendarEntity, SensorEntity):
    """Primary next collection date sensor."""

    _attr_name = "Next collection date"
    _attr_unique_id = "next_collection_date"
    _attr_device_class = SensorDeviceClass.DATE
    _attr_icon = "mdi:calendar"

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.config_entry.entry_id}_{self._attr_unique_id}"

    @property
    def native_value(self) -> date | None:
        return self.coordinator.data.get("next_collection_date")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = super().extra_state_attributes
        attrs[ATTR_BINS] = self.coordinator.data.get(ATTR_NEXT_COLLECTIONS, [])
        attrs[ATTR_CALENDAR_ROUND] = self.coordinator.data.get(ATTR_CALENDAR_ROUND)
        return attrs


class NextCollectionBinsSensor(BinCalendarEntity, SensorEntity):
    """Bins due on the next collection day."""

    _attr_name = "Next collection bins"
    _attr_unique_id = "next_collection_bins"
    _attr_icon = "mdi:trash-can-outline"

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.config_entry.entry_id}_{self._attr_unique_id}"

    @property
    def native_value(self) -> str | None:
        bins: list[str] = self.coordinator.data.get(ATTR_NEXT_COLLECTIONS, [])
        return ", ".join(bins) if bins else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = super().extra_state_attributes
        attrs[ATTR_BINS] = self.coordinator.data.get(ATTR_NEXT_COLLECTIONS, [])
        return attrs


class CalendarRoundSensor(BinCalendarEntity, SensorEntity):
    """Calendar round sensor, mainly for diagnostics."""

    _attr_name = "Calendar round"
    _attr_unique_id = "calendar_round"
    _attr_icon = "mdi:file-document-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.config_entry.entry_id}_{self._attr_unique_id}"

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.get(ATTR_CALENDAR_ROUND)


class CollectionDateSensor(BinCalendarEntity, SensorEntity):
    """A per-bin collection date sensor."""

    _attr_device_class = SensorDeviceClass.DATE

    def __init__(self, coordinator: BinCalendarCoordinator, collection_key: str, collection_name: str, kind: str) -> None:
        super().__init__(coordinator)
        self._collection_key = collection_key
        self._collection_name = collection_name
        self._kind = kind
        self._attr_name = f"{collection_name} {'next' if kind == 'next' else 'last'}"
        self._attr_unique_id = f"{collection_key}_{kind}"
        self._attr_icon = "mdi:trash-can"

    @property
    def unique_id(self) -> str:
        return f"{self.coordinator.config_entry.entry_id}_{self._attr_unique_id}"

    def _collection(self) -> BinCollection | None:
        for collection in self.coordinator.data["collections"]:
            if collection.key == self._collection_key:
                return collection
        return None

    @property
    def native_value(self) -> date | None:
        collection = self._collection()
        if collection is None:
            return None
        return collection.next_date if self._kind == "next" else collection.last_date

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = super().extra_state_attributes
        collection = self._collection()
        if collection is None:
            return attrs
        attrs[ATTR_DESCRIPTION] = collection.description
        attrs[ATTR_IMAGE_URL] = collection.image_url
        return attrs

