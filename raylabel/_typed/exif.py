"""EXIF adapter: GPS extraction and JPEG tagging.

All untyped calls and `# type: ignore` comments for EXIF parsing and PIL
image encoding are strictly isolated within this adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

import exifread  # type: ignore[import-untyped]
from PIL import ExifTags, Image  # type: ignore[import-untyped]

from raylabel.types import UInt8Image


@dataclass(frozen=True, slots=True)
class GpsFix:
    """WGS84 position from EXIF. ``altitude`` is metres above the ellipsoid/MSL as recorded."""

    latitude: float
    longitude: float
    altitude: float | None


def _ratio_to_float(value: Any) -> float:
    """Convert an EXIF ratio object or scalar to a standard float."""
    num = float(getattr(value, "num", value))
    den = float(getattr(value, "den", 1) or 1)
    return num / den


def _dms_to_deg(values: Any, ref: str) -> float:
    """Convert degrees/minutes/seconds triples to signed decimal degrees."""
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


def _to_rational(val: float, precision: int = 1000) -> Fraction:
    """Convert a floating-point value to a Fraction for EXIF tag encoding."""
    return Fraction(round(val * precision), precision)


def save_jpeg_with_gps(
    image_arr: UInt8Image,
    out_path: Path,
    lat: float,
    lon: float,
    alt: float,
) -> None:
    """Save an RGB image as JPEG with standard EXIF GPS tags.

    Args:
        image_arr: Array of uint8 pixel values with shape (H, W, 3).
        out_path: Destination path for the JPEG file.
        lat: Latitude in signed decimal degrees.
        lon: Longitude in signed decimal degrees.
        alt: Altitude in meters above mean sea level.
    """
    im = Image.fromarray(image_arr)
    exif = im.getexif()
    gps_ifd: Any = exif.get_ifd(ExifTags.IFD.GPSInfo)

    lat_ref = "N" if lat >= 0 else "S"
    lat_abs = abs(lat)
    lat_deg = int(lat_abs)
    lat_min = int((lat_abs - lat_deg) * 60)
    lat_sec = float((lat_abs - lat_deg - lat_min / 60) * 3600)

    lon_ref = "E" if lon >= 0 else "W"
    lon_abs = abs(lon)
    lon_deg = int(lon_abs)
    lon_min = int((lon_abs - lon_deg) * 60)
    lon_sec = float((lon_abs - lon_deg - lon_min / 60) * 3600)

    gps_ifd[1] = lat_ref
    gps_ifd[2] = (lat_deg, lat_min, _to_rational(lat_sec, 1000))
    gps_ifd[3] = lon_ref
    gps_ifd[4] = (lon_deg, lon_min, _to_rational(lon_sec, 1000))
    gps_ifd[6] = _to_rational(alt, 100)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="JPEG", quality=92, exif=exif)
