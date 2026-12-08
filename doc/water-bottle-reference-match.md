# Water bottle → reference match

**Goal:** Make `assets/models/water-bottle/` look nearly identical to the studio photo in 3D (Material Preview / Rendered).

**Ground truth:** `assets/reference-artifacts/items/bubbling-spring-water.png` (local `reference.png` is synced from it).

**Branch:** `game-assets`  
**Regen:**
```bash
python3 assets/models/water-bottle/make_label.py
WOE_RENDER_PREVIEW=1 blender --background --python assets/models/water-bottle/make_water_bottle.py
```
**Verify:** reopen `.blend`, Material Preview, front (−Y) vs the artifact photo.

## Instructions (this or a fresh chat)

1. Work under `assets/models/water-bottle/` (label art from `reference-artifacts`).
2. Prefer photo-as-UV for the wrap; do not chase look by editing a flat preview PNG.
3. Edit `make_water_bottle.py` / `make_label.py`, rebuild `.blend` + `.glb`, check each item.
4. Use a **dark studio** world (product-shot look), not outdoor HDRI fill.
5. Cap = **deep navy** under Material Preview (dark base + high roughness + visible knurl).
6. Label fits **smooth mid-body**: arched top, full mountains + “Bubbling Spring” + drop, navy+silver wrap stripes.
7. Water free surface high in the **neck** with a small air gap below the cap.
8. Clear PET with a **cool blue tint**; dense condensation; ~7–8 lower ribs.
9. Commit/push on the asset branch; merge only if asked.
10. Optional new chat: paste this file as the brief.

## Checklist

- [x] Cap deep navy (not baby blue) + visible knurl
- [x] Label fits mid-body (not onto shoulder); art not cropped
- [x] Label top arc pronounced like reference
- [x] Mountains + Bubbling Spring + water-drop fully visible
- [x] Navy + silver stripes wrap full circumference
- [x] Water line at neck with air gap under cap (`WATER_Z ≈ 0.168`)
- [x] Plastic clear with appealing blue tint
- [x] Condensation droplets like reference (dense, including over label)
- [x] Lower ribs denser/sharper (~7–8 major ribs)
- [x] Studio look (dark bg, clean highlights)
- [x] Rebuild `.blend` / `.glb`; spot-check vs `reference.png`

## Tunables (if something still drifts)

| Look | Constant / place |
| --- | --- |
| Cap navy | `CAP_BLUE`, Edit* light energies |
| Label band | `LABEL_Z0`, `LABEL_Z1`, `LABEL_ARC` |
| Label art | `make_label.py` `REF_CROP`, `FRONT_FRAC` |
| Water height | `WATER_Z` |
| Blue PET | `BottlePlastic` Base Color |
| Condensation | `build_droplets()` count / spacing |
| Ribs | `wall_radius()` rib frequency / amplitude |
