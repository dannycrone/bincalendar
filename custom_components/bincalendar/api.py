"""API client for the Bin Calendar integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import json
import re
from typing import Any

from aiohttp import ClientError, ClientSession

from .const import (
    ATTR_CALENDAR_ROUND,
    ATTR_DESCRIPTION,
    ATTR_IMAGE_URL,
    ATTR_NEXT_COLLECTIONS,
    BASE_URL,
    BIN_ICON_BASE_URL,
    POSTCODE_SEARCH_PATH,
    PROPERTY_SEARCH_PATH,
)


class BinCalendarApiError(Exception):
    """Raised when the remote bin calendar API fails."""


@dataclass(slots=True, frozen=True)
class PropertyChoice:
    """A selectable property returned from postcode search."""

    uprn: str
    label: str
    description: str


@dataclass(slots=True, frozen=True)
class BinCollection:
    """Bin collection details for a single stream."""

    key: str
    name: str
    description: str
    last_date: date | None
    next_date: date | None
    image_url: str | None


def slugify(value: str) -> str:
    """Return a Home Assistant friendly slug."""

    normalized = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return normalized or "collection"


def _strip_ordinal_suffix(value: str) -> str:
    return re.sub(r"(\d{1,2})(st|nd|rd|th)", r"\1", value)


def _parse_collection_date(value: str | None, *, reference: date, kind: str) -> date | None:
    """Parse dates such as 'Wednesday 17th June' into a concrete year."""

    if not value:
        return None

    cleaned = _strip_ordinal_suffix(value).strip()
    parts = cleaned.split(" ", 1)
    candidate_text = parts[1] if len(parts) == 2 else cleaned

    candidates: list[date] = []
    for year in (reference.year - 1, reference.year, reference.year + 1):
        try:
            parsed = datetime.strptime(candidate_text + f" {year}", "%d %B %Y").date()
        except ValueError:
            continue
        candidates.append(parsed)

    if not candidates:
        return None

    if kind == "next":
        future = [candidate for candidate in candidates if candidate >= reference]
        if future:
            return min(future)
    if kind == "last":
        past = [candidate for candidate in candidates if candidate <= reference]
        if past:
            return max(past)

    return min(candidates, key=lambda candidate: abs((candidate - reference).days))


def _decode_payload(payload: str) -> dict[str, Any]:
    """Decode the council API's double-encoded JSON payload."""

    decoded: Any = json.loads(payload)
    if isinstance(decoded, str):
        decoded = json.loads(decoded)
    if not isinstance(decoded, dict):
        raise BinCalendarApiError("Unexpected payload returned from council service")
    return decoded


class BinCalendarApiClient:
    """Thin async client for the council bin day endpoints."""

    def __init__(self, session: ClientSession) -> None:
        self._session = session

    async def _get_json(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        url = f"{BASE_URL}{path}"
        try:
            async with self._session.get(
                url,
                params=params,
                raise_for_status=True,
                headers={"Accept": "application/json"},
            ) as response:
                payload = _decode_payload(await response.text())
        except (ClientError, TimeoutError, json.JSONDecodeError) as err:
            raise BinCalendarApiError(f"Unable to fetch {url}") from err

        if not payload.get("success", False):
            message = payload.get("errormessage") or "Unknown error"
            raise BinCalendarApiError(message)

        return payload

    async def async_get_properties(self, postcode: str) -> list[PropertyChoice]:
        """Return properties for a postcode."""

        payload = await self._get_json(POSTCODE_SEARCH_PATH, {"postcode": postcode})
        properties: list[PropertyChoice] = []
        for item in payload.get("properties", []):
            description = item.get("Description", "").strip()
            label = item.get("PrimaryName", "").strip() or description
            secondary_name = item.get("SecondaryName", "").strip()
            if secondary_name:
                label = f"{label} ({secondary_name})"
            uprn = item.get("UPRN", "").strip()
            if not uprn:
                continue
            properties.append(PropertyChoice(uprn=uprn, label=label, description=description))
        return properties

    async def async_get_collections(self, uprn: str) -> dict[str, Any]:
        """Return collection data for a property UPRN."""

        payload = await self._get_json(PROPERTY_SEARCH_PATH, {"uprn": uprn})
        today = date.today()
        collections: list[BinCollection] = []

        for item in payload.get("bincollections", []):
            name = item.get("name", "").strip()
            description = item.get("description", "").strip()
            image_name = (item.get("imageURL") or "").strip()
            image_url = f"{BIN_ICON_BASE_URL}/{image_name}" if image_name else None
            collections.append(
                BinCollection(
                    key=slugify(name),
                    name=name,
                    description=description,
                    last_date=_parse_collection_date(item.get("lastDate"), reference=today, kind="last"),
                    next_date=_parse_collection_date(item.get("nextDate"), reference=today, kind="next"),
                    image_url=image_url,
                )
            )

        next_dates = [collection.next_date for collection in collections if collection.next_date is not None]
        next_collection_date = min(next_dates) if next_dates else None
        next_collection_names = [
            collection.name
            for collection in collections
            if collection.next_date is not None and collection.next_date == next_collection_date
        ]

        return {
            "collections": collections,
            ATTR_CALENDAR_ROUND: payload.get("calendarroundname"),
            ATTR_NEXT_COLLECTIONS: next_collection_names,
            "next_collection_date": next_collection_date,
        }
