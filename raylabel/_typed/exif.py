"""exifread adapter: GPS position extraction from image EXIF."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import exifread  # type: ignore[import-untyped]


@dataclass(frozen=True, slots=True)
class GpsFix:
    """WGS84 position from EXIF. ``altitude`` is metres above the ellipsoid/MSL as recorded."""

    latitude: float
    longitude: float
    altitude: float | None


def _ratio_to_float(value: Any) -> float:
    num = float(getattr(value, "num", value))
    den = float(getattr(value, "den", 1) or 1)
    return num / den


def _dms_to_deg(values: Any, ref: str) -> float:
    d, m, s = (_ratio_to_float(v) for v in values)
    deg = d + m / 60.0 + s / 3600.0
    return -deg if ref.strip().upper() in ("S", "W") else deg


def read_gps(path: Path) -> GpsFix | None:
    """Return the EXIF GPS fix of ``path`` or ``None`` if absent/invalid."""
    with path.open("rb") as fh:
        tags: dict[str, Any] = exifread.process_file(fh, details=False)
    lat = tags.get("GPS GPSLatitude")
    lon = tags.get("GPS GPSLongitude")
    if lat is None or lon is None:
        return None
    lat_ref = str(tags.get("GPS GPSLatitudeRef", "N"))
    lon_ref = str(tags.get("GPS GPSLongitudeRef", "E"))
    try:
        latitude = _dms_to_deg(lat.values, lat_ref)
        longitude = _dms_to_deg(lon.values, lon_ref)
    except (ValueError, ZeroDivisionError, TypeError):
        return None
    altitude: float | None = None
    alt = tags.get("GPS GPSAltitude")
    if alt is not None:
        try:
            altitude = _ratio_to_float(alt.values[0])
            alt_ref = tags.get("GPS GPSAltitudeRef")
            if alt_ref is not None and int(alt_ref.values[0]) == 1:
                altitude = -altitude
        except (ValueError, ZeroDivisionError, TypeError, IndexError):
            altitude = None
    if latitude == 0.0 and longitude == 0.0:
        return None
    return GpsFix(latitude, longitude, altitude)
