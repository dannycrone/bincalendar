"""Constants for the Bin Calendar integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "bincalendar"
NAME: Final = "Bin Calendar"
MANUFACTURER: Final = "Telford & Wrekin Council"

CONF_POSTCODE: Final = "postcode"
CONF_UPRN: Final = "uprn"
CONF_PROPERTY_NAME: Final = "property_name"
CONF_PROPERTY_DESCRIPTION: Final = "property_description"
CONF_UPDATE_INTERVAL: Final = "update_interval"

UPDATE_INTERVAL_WEEKLY: Final = "weekly"
UPDATE_INTERVAL_DAILY: Final = "daily"
DEFAULT_UPDATE_INTERVAL: Final = UPDATE_INTERVAL_DAILY

UPDATE_INTERVALS: Final = {
    UPDATE_INTERVAL_WEEKLY: timedelta(days=7),
    UPDATE_INTERVAL_DAILY: timedelta(days=1),
}

BASE_URL: Final = "https://dac.telford.gov.uk"
POSTCODE_SEARCH_PATH: Final = "/BinDayFinder/Find/PostcodeSearch"
PROPERTY_SEARCH_PATH: Final = "/BinDayFinder/Find/PropertySearch"
BIN_ICON_BASE_URL: Final = f"{BASE_URL}/BinDayFinder/Content/BinIcons"

ATTR_BINS: Final = "bins"
ATTR_PROPERTY: Final = "property"
ATTR_POSTCODE: Final = "postcode"
ATTR_CALENDAR_ROUND: Final = "calendar_round"
ATTR_DESCRIPTION: Final = "description"
ATTR_IMAGE_URL: Final = "image_url"
ATTR_NEXT_COLLECTIONS: Final = "next_collections"
