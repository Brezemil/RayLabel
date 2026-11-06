# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""GDAL adapter: windowed raster reads, georeferenced writes, DSM gridding, hole filling."""

from __future__ import annotations

import contextlib
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import numpy as np
from osgeo import gdal, osr  # type: ignore[import-untyped]

from raylabel.types import Float32Array, Float64Array, UInt8Image

gdal.UseExceptions()


def _to_uint8(block: Any, nodata: float | None) -> UInt8Image:
    arr = np.asarray(block)
    if arr.dtype == np.uint8:
        return arr.astype(np.uint8, copy=False)
    if arr.dtype == np.uint16:
        return (arr >> 8).astype(np.uint8)
    f = arr.astype(np.float64)
    if nodata is not None:
        f = np.where(f == nodata, 0.0, f)
    hi = float(np.percentile(f, 99.5)) if f.size else 1.0
    lo = float(np.percentile(f, 0.5)) if f.size else 0.0
    scale = 255.0 / max(hi - lo, 1e-9)
    return np.clip((f - lo) * scale, 0, 255).astype(np.uint8)


class RasterReader:
    """Windowed reader for any GDAL-readable image (JPEG, PNG, (Geo)TIFF, ...).

    Only the requested window is decoded; for tiled TIFFs this avoids loading
    multi-gigabyte rasters into memory.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self._ds: Any = gdal.Open(str(path), gdal.GA_ReadOnly)
        if self._ds is None:
            raise FileNotFoundError(path)
        self.width: int = int(self._ds.RasterXSize)
        self.height: int = int(self._ds.RasterYSize)
        self.bands: int = int(self._ds.RasterCount)

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._ds = None

    def read_rgb(self, x0: int, y0: int, w: int, h: int) -> UInt8Image:
        """Read a window as ``(h, w, 3)`` uint8 RGB (grey is replicated, alpha dropped)."""
        nb = min(self.bands, 3)
        planes: list[UInt8Image] = []
        for b in range(1, nb + 1):
            band: Any = self._ds.GetRasterBand(b)
            nodata_raw = band.GetNoDataValue()
            nodata = float(nodata_raw) if nodata_raw is not None else None
            planes.append(_to_uint8(band.ReadAsArray(x0, y0, w, h), nodata))
        while len(planes) < 3:
            planes.append(planes[0])
        return np.ascontiguousarray(np.stack(planes, axis=-1))

    def read_alpha(self, x0: int, y0: int, w: int, h: int) -> UInt8Image | None:
        """Alpha/mask band as ``(h, w)`` uint8, or ``None`` if the raster has none."""
        if self.bands >= 4:
            band: Any = self._ds.GetRasterBand(4)
            if band.GetColorInterpretation() == gdal.GCI_AlphaBand:
                return np.asarray(band.ReadAsArray(x0, y0, w, h), dtype=np.uint8)
        return None


def raster_size(path: Path) -> tuple[int, int]:
    """``(width, height)`` without decoding pixels."""
    ds: Any = gdal.Open(str(path), gdal.GA_ReadOnly)
    if ds is None:
        raise FileNotFoundError(path)
    return int(ds.RasterXSize), int(ds.RasterYSize)


def write_image(path: Path, rgb: UInt8Image, jpeg_quality: int | None = None) -> None:
    """Write an ``(h, w, 3|4)`` uint8 image as PNG (lossless) or JPEG."""
    h, w, c = rgb.shape
    mem: Any = gdal.GetDriverByName("MEM").Create("", w, h, c, gdal.GDT_Byte)
    for i in range(c):
        mem.GetRasterBand(i + 1).WriteArray(rgb[:, :, i])
    path.parent.mkdir(parents=True, exist_ok=True)
    if jpeg_quality is not None:
        gdal.GetDriverByName("JPEG").CreateCopy(
            str(path), mem, options=[f"QUALITY={int(jpeg_quality)}"]
        )
    else:
        gdal.GetDriverByName("PNG").CreateCopy(str(path), mem, options=["ZLEVEL=6"])
    mem = None
    aux = Path(str(path) + ".aux.xml")
    if aux.exists():
        aux.unlink()


@dataclass(frozen=True, slots=True)
class GeoGrid:
    """North-up raster grid in a projected CRS.

    ``x0, y0`` is the *top-left corner* of the top-left pixel, ``res`` the ground sampling
    distance (metres/pixel).
    """

    x0: float
    y0: float
    res: float
    width: int
    height: int
    epsg: int

    @property
    def geotransform(self) -> tuple[float, float, float, float, float, float]:
        return (self.x0, self.res, 0.0, self.y0, 0.0, -self.res)

    def pixel_centers(
        self, col0: int, row0: int, w: int, h: int
    ) -> tuple[Float64Array, Float64Array]:
        """World ``(X, Y)`` of pixel centres for a block, each shaped ``(h, w)``."""
        cols = col0 + np.arange(w, dtype=np.float64) + 0.5
        rows = row0 + np.arange(h, dtype=np.float64) + 0.5
        xs = self.x0 + cols * self.res
        ys = self.y0 - rows * self.res
        gx, gy = np.meshgrid(xs, ys)
        return gx, gy


def _srs_wkt(epsg: int) -> str:
    srs: Any = osr.SpatialReference()
    srs.ImportFromEPSG(int(epsg))
    return str(srs.ExportToWkt())


class GeoTiffWriter:
    """Block-wise writer for a tiled GeoTIFF that is converted to a COG on ``finalize``."""

    def __init__(
        self,
        path: Path,
        grid: GeoGrid,
        bands: int,
        dtype: str = "uint8",
        nodata: float | None = None,
    ) -> None:
        gdal_type = {"uint8": gdal.GDT_Byte, "float32": gdal.GDT_Float32}[dtype]
        self.path = path
        self._tmp = path.with_suffix(".tmp.tif")
        path.parent.mkdir(parents=True, exist_ok=True)
        self._ds: Any = gdal.GetDriverByName("GTiff").Create(
            str(self._tmp),
            grid.width,
            grid.height,
            bands,
            gdal_type,
            options=["TILED=YES", "BIGTIFF=IF_SAFER", "COMPRESS=DEFLATE"],
        )
        self._ds.SetGeoTransform(grid.geotransform)
        self._ds.SetProjection(_srs_wkt(grid.epsg))
        if bands == 4 and dtype == "uint8":
            for i, ci in enumerate(
                (gdal.GCI_RedBand, gdal.GCI_GreenBand, gdal.GCI_BlueBand, gdal.GCI_AlphaBand)
            ):
                self._ds.GetRasterBand(i + 1).SetColorInterpretation(ci)
        if nodata is not None:
            for i in range(bands):
                self._ds.GetRasterBand(i + 1).SetNoDataValue(nodata)

    def write_block(self, col0: int, row0: int, block: Any) -> None:
        """Write ``(h, w)`` (single band) or ``(h, w, bands)`` data at the given offset."""
        arr = np.asarray(block)
        if arr.ndim == 2:
            self._ds.GetRasterBand(1).WriteArray(arr, col0, row0)
            return
        for i in range(arr.shape[2]):
            self._ds.GetRasterBand(i + 1).WriteArray(arr[:, :, i], col0, row0)

    def finalize(self, cog: bool = True) -> Path:
        self._ds.FlushCache()
        self._ds = None
        if self.path.exists():
            self.path.unlink()
        if cog:
            gdal.Translate(
                str(self.path),
                str(self._tmp),
                format="COG",
                creationOptions=["COMPRESS=DEFLATE", "BIGTIFF=IF_SAFER", "OVERVIEWS=AUTO"],
            )
            self._tmp.unlink(missing_ok=True)
        else:
            self._tmp.replace(self.path)
        return self.path


def grid_points(
    xyz: Float64Array,
    grid: GeoGrid,
    out_path: Path,
    radius: float,
    nodata: float = -9999.0,
    max_points: int = 12,
) -> Path:
    """Interpolate scattered ``(N, 3)`` points onto ``grid`` with ``gdal.Grid`` (IDW, nearest-N).

    Points are written to a temporary CSV that GDAL reads through its CSV driver.
    """
    fd, csv_name = tempfile.mkstemp(suffix=".csv")
    os.close(fd)
    csv_path = Path(csv_name)
    try:
        with csv_path.open("w", encoding="ascii") as fh:
            fh.write("X,Y,Z\n")
            np.savetxt(fh, xyz, delimiter=",", fmt="%.4f")
        src: Any = gdal.OpenEx(
            str(csv_path),
            gdal.OF_VECTOR,
            open_options=["X_POSSIBLE_NAMES=X", "Y_POSSIBLE_NAMES=Y", "Z_POSSIBLE_NAMES=Z"],
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        x1 = grid.x0 + grid.width * grid.res
        y1 = grid.y0 - grid.height * grid.res
        opts: Any = gdal.GridOptions(
            format="GTiff",
            outputType=gdal.GDT_Float32,
            width=grid.width,
            height=grid.height,
            outputBounds=[grid.x0, grid.y0, x1, y1],
            outputSRS=f"EPSG:{grid.epsg}",
            algorithm=(
                f"invdistnn:power=2.0:radius={radius}:max_points={max_points}"
                f":min_points=1:nodata={nodata}"
            ),
            zfield="Z",
            creationOptions=["TILED=YES", "COMPRESS=DEFLATE"],
        )
        ds: Any = gdal.Grid(str(out_path), src, options=opts)
        ds.GetRasterBand(1).SetNoDataValue(nodata)
        ds.FlushCache()
        ds = None
        src = None
    finally:
        csv_path.unlink(missing_ok=True)
    return out_path


def read_band_f32(path: Path) -> Float32Array:
    ds: Any = gdal.Open(str(path), gdal.GA_ReadOnly)
    return np.asarray(ds.GetRasterBand(1).ReadAsArray(), dtype=np.float32)


def read_geotransform(path: Path) -> tuple[float, float, float, float, float, float]:
    """Read 6-element GDAL geotransform tuple (x0, res_x, rot_x, y0, rot_y, res_y)."""
    ds: Any = gdal.Open(str(path), gdal.GA_ReadOnly)
    if ds is None:
        raise FileNotFoundError(path)
    gt: Any = ds.GetGeoTransform()
    if gt is None:
        raise ValueError(f"Raster at {path} does not contain geotransform metadata.")
    return (
        float(gt[0]),
        float(gt[1]),
        float(gt[2]),
        float(gt[3]),
        float(gt[4]),
        float(gt[5]),
    )


def read_raster_crs(path: Path) -> tuple[str, int | None]:
    """Read CRS WKT and EPSG code (if available) from a raster dataset."""
    ds: Any = gdal.Open(str(path), gdal.GA_ReadOnly)
    if ds is None:
        raise FileNotFoundError(path)
    wkt = str(ds.GetProjectionRef() or ds.GetProjection() or "")
    epsg: int | None = None
    if wkt:
        srs: Any = osr.SpatialReference()
        srs.ImportFromWkt(wkt)
        code: Any = srs.GetAuthorityCode(None)
        if code is not None:
            with contextlib.suppress(ValueError, TypeError):
                epsg = int(code)
    return wkt, epsg


def write_rgba_cog(
    path: Path,
    rgba: UInt8Image,
    geotransform: tuple[float, float, float, float, float, float],
    epsg: int,
) -> Path:
    """Write an RGBA image array to disk as a Cloud-Optimized GeoTIFF (COG)."""
    h, w = rgba.shape[:2]
    x0, res_x, _, y0, _, _ = geotransform
    res = float(res_x)
    grid = GeoGrid(x0=float(x0), y0=float(y0), res=res, width=w, height=h, epsg=epsg)
    writer = GeoTiffWriter(path, grid=grid, bands=4, dtype="uint8")
    writer.write_block(0, 0, rgba)
    return writer.finalize(cog=True)
