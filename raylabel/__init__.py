"""RayLabel: drone photogrammetry, raycast label propagation, slicing and SSL."""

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

__version__ = "0.1.0"
