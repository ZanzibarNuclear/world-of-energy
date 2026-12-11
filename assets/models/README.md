# Prop models (Blender → Godot)

Editable sources are the `.blend` files. Shipped game meshes are `.glb`.

## Basis Universal embed (default)

Game GLBs embed textures as **Basis Universal** (KTX2 / `KHR_texture_basisu`) so Godot does not unpack PNG/JPEG on import.

**Blender 5.3 UI:** File → Export → glTF 2.0 → Data → Images → enable **Create Compressed Images**, type **KTX2**, fallback off.

**API / scripts:** use `export_glb_basis.py` (`export_image_add_compressed_images=True`, `export_compressed_images_type="KTX2"`). The helper then rewrites the GLB to Basis-only (required `KHR_texture_basisu`, no PNG/JPEG image payloads). Blender 5.3’s Images enum no longer offers a primary `KTX2` format.

Studio Backdrop / softboxes / cameras / lights may live in the `.blend` for lookdev; they are excluded from GLB exports.

## Re-export existing props

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background \
  --python assets/models/reexport_basis_glbs.py
```

## Layout

| Asset | Folder |
| --- | --- |
| Water bottle | `water-bottle/` |
| Tastee Tack meals | `tastee-turkey-cranberry/`, `tastee-pioneer-breakfast/`, `tastee-nut-butter-sandwich/` |
| Field backpack | `field-backpack/` |
