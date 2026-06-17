"""Config flow for the Bin Calendar integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BinCalendarApiClient, BinCalendarApiError, PropertyChoice
from .const import (
    CONF_POSTCODE,
    CONF_PROPERTY_DESCRIPTION,
    CONF_PROPERTY_NAME,
    CONF_UPDATE_INTERVAL,
    CONF_UPRN,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    UPDATE_INTERVAL_DAILY,
    UPDATE_INTERVAL_WEEKLY,
)


def _normalize_postcode(postcode: str) -> str:
    return " ".join(postcode.upper().split())


class BinCalendarConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Bin Calendar."""

    VERSION = 1
    MINOR_VERSION = 1

    def __init__(self) -> None:
        self._postcode: str | None = None
        self._properties: list[PropertyChoice] = []

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> config_entries.FlowResult:
        """Collect postcode and look up properties."""

        errors: dict[str, str] = {}
        if user_input is not None:
            postcode = _normalize_postcode(user_input[CONF_POSTCODE])
            api = BinCalendarApiClient(async_get_clientsession(self.hass))
            try:
                properties = await api.async_get_properties(postcode)
            except BinCalendarApiError:
                errors["base"] = "cannot_connect"
            else:
                if not properties:
                    errors["base"] = "invalid_postcode"
                else:
                    self._postcode = postcode
                    self._properties = properties
                    return await self.async_step_property()

        schema = vol.Schema(
            {
                vol.Required(CONF_POSTCODE, default=self._postcode or ""): selector.TextSelector(
                    selector.TextSelectorConfig()
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_property(self, user_input: dict[str, Any] | None = None) -> config_entries.FlowResult:
        """Let the user pick the exact property and update cadence."""

        errors: dict[str, str] = {}
        if user_input is not None:
            selected = next((item for item in self._properties if item.uprn == user_input[CONF_UPRN]), None)
            if selected is None:
                errors["base"] = "invalid_property"
            else:
                await self.async_set_unique_id(selected.uprn)
                self._abort_if_unique_id_configured()

                entry_data = {
                    CONF_POSTCODE: self._postcode,
                    CONF_UPRN: selected.uprn,
                    CONF_PROPERTY_NAME: selected.label,
                    CONF_PROPERTY_DESCRIPTION: selected.description,
                }
                entry_options = {
                    CONF_UPDATE_INTERVAL: user_input[CONF_UPDATE_INTERVAL],
                }
                return self.async_create_entry(
                    title=selected.label,
                    data=entry_data,
                    options=entry_options,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_UPRN): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            selector.SelectOptionDict(value=item.uprn, label=item.description)
                            for item in self._properties
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required(CONF_UPDATE_INTERVAL, default=DEFAULT_UPDATE_INTERVAL): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            selector.SelectOptionDict(value=UPDATE_INTERVAL_DAILY, label="Daily"),
                            selector.SelectOptionDict(value=UPDATE_INTERVAL_WEEKLY, label="Weekly"),
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
            }
        )
        return self.async_show_form(step_id="property", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        """Return the options flow handler."""

        return BinCalendarOptionsFlow(config_entry)


class BinCalendarOptionsFlow(config_entries.OptionsFlow):
    """Handle Bin Calendar options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> config_entries.FlowResult:
        """Manage update interval options."""

        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self._config_entry.options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
        schema = vol.Schema(
            {
                vol.Required(CONF_UPDATE_INTERVAL, default=current): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            selector.SelectOptionDict(value=UPDATE_INTERVAL_DAILY, label="Daily"),
                            selector.SelectOptionDict(value=UPDATE_INTERVAL_WEEKLY, label="Weekly"),
                        ],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
