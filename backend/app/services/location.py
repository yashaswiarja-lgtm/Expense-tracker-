from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LocationGuess:
    latitude: float
    longitude: float
    source: str


# Simple merchant -> location map hook (can be replaced with geocoding / Places API)
MERCHANT_LOCATION_MAP: dict[str, tuple[float, float]] = {
    # Example:
    # "KLH CANTEEN": (17.3925, 78.4821),
}


def infer_location_from_merchant(merchant: str | None) -> LocationGuess | None:
    if not merchant:
        return None
    key = merchant.strip().upper()
    if key in MERCHANT_LOCATION_MAP:
        lat, lng = MERCHANT_LOCATION_MAP[key]
        return LocationGuess(latitude=lat, longitude=lng, source="merchant_map")
    return None

