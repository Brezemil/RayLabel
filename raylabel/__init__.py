"""RayLabel: 3D multi-view photogrammetry annotation propagation and leakage-free dataset export."""

import os
import sys

# Prevent roaming user site-packages from shadowing Pixi / Conda dependencies
os.environ.setdefault("PYTHONNOUSERSITE", "1")
sys.path[:] = [
    p
    for p in sys.path
    if "appdata\\roaming\\python" not in p.lower()
    and "appdata/roaming/python" not in p.lower()
    and ".local/lib/python" not in p.lower()
]

# On Windows, preload system ICU DLLs and ensure Qt plugins point to PySide6's own plugin dir
# to prevent Procedure Not Found conflicts between conda-forge C++ dependencies (GDAL/Open3D)
# and pip PySide6 / Qt6Core.
if sys.platform == "win32":
    import contextlib
    import ctypes
    import pathlib

    _sys32 = pathlib.Path(os.environ.get("SYSTEMROOT", "C:/Windows")) / "System32"
    for _dll in ("icu.dll", "icuuc.dll", "icuin.dll"):
        _p = _sys32 / _dll
        if _p.is_file():
            with contextlib.suppress(Exception):
                ctypes.WinDLL(str(_p))

    _pyside_plugins = pathlib.Path(sys.prefix) / "Lib" / "site-packages" / "PySide6" / "plugins"
    if _pyside_plugins.is_dir() and "QT_PLUGIN_PATH" not in os.environ:
        os.environ["QT_PLUGIN_PATH"] = str(_pyside_plugins)

__version__ = "0.1.0"
