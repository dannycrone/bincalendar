"""Shared entity helpers for Bin Calendar."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_POSTCODE, CONF_PROPERTY_DESCRIPTION, DOMAIN, MANUFACTURER, NAME
from .coordinator import BinCalendarCoordinator


class BinCalendarEntity(CoordinatorEntity[BinCalendarCoordinator]):
    """Common base entity for Bin Calendar."""

    _attr_has_entity_name = True

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info for all entities in this config entry."""

        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            manufacturer=MANUFACTURER,
            name=self.coordinator.config_entry.title,
            model=NAME,
            configuration_url="https://dac.telford.gov.uk/bindayfinder/",
        )

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Return common attributes."""

        return {
            "postcode": self.coordinator.config_entry.data[CONF_POSTCODE],
            "property_description": self.coordinator.config_entry.data[CONF_PROPERTY_DESCRIPTION],
        }

