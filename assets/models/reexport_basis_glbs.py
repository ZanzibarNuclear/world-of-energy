"""Re-export shipped prop GLBs from editable .blend sources with Basis Universal.

Usage (from repo root, on thorium):

    /Applications/Blender.app/Contents/MacOS/Blender --background \\
        --python assets/models/reexport_basis_glbs.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from export_glb_basis import export_glb_basis  # noqa: E402

JOBS = [
    (ROOT / "water-bottle" / "water-bottle.blend", ROOT / "water-bottle" / "water-bottle.glb"),
    (
        ROOT / "tastee-turkey-cranberry" / "turkey-cranberry.blend",
        ROOT / "tastee-turkey-cranberry" / "turkey-cranberry.glb",
    ),
    (
        ROOT / "tastee-pioneer-breakfast" / "pioneer-breakfast.blend",
        ROOT / "tastee-pioneer-breakfast" / "pioneer-breakfast.glb",
    ),
    (
        ROOT / "tastee-nut-butter-sandwich" / "nut-butter-sandwich.blend",
        ROOT / "tastee-nut-butter-sandwich" / "nut-butter-sandwich.glb",
    ),
]


def main():
    for blend, glb in JOBS:
        if not blend.exists():
            raise FileNotFoundError(blend)
        print(f"open {blend}")
        bpy.ops.wm.open_mainfile(filepath=str(blend))
        summary = export_glb_basis(glb)
        print(f"  -> {summary}")


if __name__ == "__main__":
    main()
