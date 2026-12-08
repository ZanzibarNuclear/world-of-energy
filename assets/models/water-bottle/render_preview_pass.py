"""Second-pass Cycles product shot for water-bottle.blend.

Invoked as:
  blender --background water-bottle.blend --python render_preview_pass.py

Kept separate from make_water_bottle.py because in-process / same-file
preview renders were missing emissive softbox light (crushed-dark body).
"""

from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent
PREVIEW_PATH = ROOT / "preview.png"


def main():
    scene = bpy.context.scene

    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT" or "Box" in obj.name:
            obj.hide_render = True
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Prev") or obj.name in ("ShotCamera", "Backdrop"):
            obj.hide_render = False
    for obj in bpy.data.objects:
        if obj.name.startswith("PrevBox"):
            obj.visible_camera = False
            obj.visible_shadow = False
            obj.visible_diffuse = False
            obj.visible_glossy = True
            obj.visible_transmission = True

    if "PreviewStudio" not in bpy.data.worlds or "ShotCamera" not in bpy.data.objects:
        raise RuntimeError("preview rig missing — rebuild with make_water_bottle.py first")

    scene.world = bpy.data.worlds["PreviewStudio"]
    scene.camera = bpy.data.objects["ShotCamera"]
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 128
    scene.cycles.use_denoising = True
    scene.cycles.caustics_refractive = True
    scene.cycles.caustics_reflective = True
    scene.cycles.sample_clamp_indirect = 0.0
    scene.render.resolution_x = 720
    scene.render.resolution_y = 960
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.1
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PREVIEW_PATH)

    if getattr(scene, "compositing_node_group", None) is not None:
        scene.compositing_node_group = None

    bpy.ops.render.render(write_still=True)
    print(f"preview {PREVIEW_PATH}")


if __name__ == "__main__":
    main()
