"""Build the field backpack (editable .blend + Basis Universal GLB).

Olive/drab canvas body, brown leather straps/handle, antique brass buckles,
main flap + drawstring, front pocket, side pockets, X-stitch leather anchors,
stuffed soft silhouette. Units are meters; origin at ground under the pack.

    /Applications/Blender.app/Contents/MacOS/Blender --background \\
        --python assets/models/field-backpack/make_field_backpack.py
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent
TEX = ROOT / "textures"
BLEND_PATH = ROOT / "field-backpack.blend"
GLB_PATH = ROOT / "field-backpack.glb"
PREVIEW_PATH = ROOT / "preview.png"
STORE_PREVIEW = Path(
    "/Users/dave/Library/Application Support/Cursor/AgentStores/"
    "cursor_agent_stores/bc-de9ffdd9-deac-43d5-8d9b-9868224d7f1e/files/"
    "media/field-backpack/preview.png"
)

W = 0.36
D = 0.20
H = 0.50

OLIVE = (0.18, 0.22, 0.12, 1.0)
OLIVE_DARK = (0.12, 0.15, 0.09, 1.0)
LEATHER = (0.22, 0.12, 0.06, 1.0)
BRASS = (0.55, 0.40, 0.18, 1.0)
CORD = (0.08, 0.07, 0.05, 1.0)
STITCH = (0.35, 0.24, 0.12, 1.0)


def link_object(obj, collection_name="FieldBackpack"):
    col = bpy.data.collections.get(collection_name)
    if col is None:
        col = bpy.data.collections.new(collection_name)
        bpy.context.scene.collection.children.link(col)
    if obj.name not in col.objects:
        col.objects.link(obj)
    # Detach from scene root if double-linked.
    sc = bpy.context.scene.collection
    if obj.name in sc.objects and obj.name in col.objects:
        sc.objects.unlink(obj)
    return obj


def set_input(node, names, value):
    for name in names:
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return name
    return None


def make_mat(name, color, *, rough=0.75, metal=0.0, spec=0.25, image=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    set_input(bsdf, ["Base Color"], color)
    set_input(bsdf, ["Roughness"], rough)
    set_input(bsdf, ["Metallic"], metal)
    set_input(bsdf, ["Specular IOR Level", "Specular"], spec)
    if image is not None:
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-400, 0)
        tex.image = image
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def shade_smooth(obj):
    mesh = obj.data
    if hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    else:
        for poly in mesh.polygons:
            poly.use_smooth = True


def mesh_from_bmesh(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_object(obj)
    shade_smooth(obj)
    return obj


def apply_object_transforms(obj):
    mw = obj.matrix_world.copy()
    obj.data.transform(mw)
    obj.matrix_world = Matrix.Identity(4)
    obj.data.update()


def write_canvas_texture(path: Path, size=512):
    """Procedural olive canvas albedo (mottled weave) for Basis embed."""
    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError:
        # Minimal PPM-less fallback via Blender generated image later.
        return False
    rng = random.Random(7)
    img = Image.new("RGB", (size, size), (46, 56, 32))
    px = img.load()
    for y in range(size):
        for x in range(size):
            weave = ((x // 2 + y // 2) % 2) * 6
            n = rng.randint(-10, 10)
            wear = int(8 * math.sin(x * 0.07) * math.cos(y * 0.05))
            r = max(0, min(255, 46 + weave + n + wear))
            g = max(0, min(255, 56 + weave + n + wear // 2))
            b = max(0, min(255, 32 + weave // 2 + n // 2))
            px[x, y] = (r, g, b)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return True


def write_leather_texture(path: Path, size=512):
    try:
        from PIL import Image, ImageFilter
    except ImportError:
        return False
    rng = random.Random(11)
    img = Image.new("RGB", (size, size), (58, 32, 16))
    px = img.load()
    for y in range(size):
        for x in range(size):
            n = rng.randint(-12, 14)
            grain = int(10 * math.sin(x * 0.4 + y * 0.15))
            edge = 8 if (x < 8 or y < 8 or x > size - 9 or y > size - 9) else 0
            r = max(0, min(255, 58 + n + grain + edge))
            g = max(0, min(255, 32 + n // 2 + grain // 2 + edge // 2))
            b = max(0, min(255, 16 + n // 3))
            px[x, y] = (r, g, b)
    img = img.filter(ImageFilter.GaussianBlur(radius=0.4))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return True


def ensure_textures():
    TEX.mkdir(parents=True, exist_ok=True)
    canvas_path = TEX / "canvas-olive.png"
    leather_path = TEX / "leather-brown.png"
    if not canvas_path.exists():
        if not write_canvas_texture(canvas_path):
            _blender_noise_image("canvas-olive", canvas_path, OLIVE)
    if not leather_path.exists():
        if not write_leather_texture(leather_path):
            _blender_noise_image("leather-brown", leather_path, LEATHER)
    canvas = bpy.data.images.load(str(canvas_path))
    leather = bpy.data.images.load(str(leather_path))
    canvas.pack()
    leather.pack()
    return canvas, leather


def _blender_noise_image(name, path, color):
    img = bpy.data.images.new(name, 512, 512)
    pixels = []
    rng = random.Random(hash(name) & 0xFFFF)
    for y in range(512):
        for x in range(512):
            n = rng.random() * 0.08 - 0.04
            pixels.extend(
                [
                    max(0, min(1, color[0] + n)),
                    max(0, min(1, color[1] + n)),
                    max(0, min(1, color[2] + n * 0.5)),
                    1.0,
                ]
            )
    img.pixels = pixels
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()


def stuffed_body():
    """Soft stuffed pack body via subdivided rounded cube + inflate."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for _ in range(3):
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)

    for v in bm.verts:
        x, y, z = v.co  # -0.5..0.5
        # Map to pack volume with stuffed midsection.
        nx, ny, nz = x * 2.0, y * 2.0, z * 2.0
        radial = math.sqrt(nx * nx * 0.7 + ny * ny)
        belly = 1.0 + 0.12 * math.exp(-((nz - 0.05) ** 2) / 0.55) * (1.0 - min(1.0, radial))
        # Round the vertical silhouette.
        round_z = 1.0 - 0.08 * (nz * nz)
        # Soft corners: pull in toward cylinder-ish hull.
        corner = max(abs(nx), abs(ny))
        soften = 1.0 - 0.08 * max(0.0, corner - 0.65) ** 2
        v.co = Vector(
            (
                nx * 0.5 * W * belly * soften * round_z,
                ny * 0.5 * D * belly * soften * round_z,
                (nz * 0.5 + 0.5) * H * 0.82,
            )
        )
        # Canvas crumple.
        v.co += v.co.normalized() * (
            0.003 * math.sin(v.co.x * 28 + v.co.z * 19) * math.cos(v.co.y * 31)
        )

    # Second pass subdivision for smoother cloth.
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    return mesh_from_bmesh("Body", bm)


def cloth_panel(name, size, location, *, rot=(0, 0, 0), belly=0.01, cuts=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=cuts, use_grid_fill=True)
    sx, sy, sz = size
    loc = Vector(location)
    rx, ry, rz = rot
    rot_m = (
        Matrix.Rotation(rx, 3, "X")
        @ Matrix.Rotation(ry, 3, "Y")
        @ Matrix.Rotation(rz, 3, "Z")
    )
    for v in bm.verts:
        local = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        # Soften toward center of panel.
        n = Vector((v.co.x * 2, v.co.y * 2, v.co.z * 2))
        edge = max(abs(n.x), abs(n.y), abs(n.z))
        local += local.normalized() * (belly * max(0.0, 1.0 - edge)) if local.length > 1e-6 else Vector()
        v.co = rot_m @ local + loc
    return mesh_from_bmesh(name, bm)


def leather_strap(name, length, width, thickness, location, *, rot=(0, 0, 0)):
    return cloth_panel(
        name,
        (width, thickness, length),
        location,
        rot=rot,
        belly=0.001,
        cuts=1,
    )


def _tube_ring(major_r, minor_r, major_segs=20, minor_segs=8):
    """Build a torus-like ring with bmesh (no create_torus in Blender 5.3)."""
    bm = bmesh.new()
    rings = []
    for i in range(major_segs):
        a = 2 * math.pi * i / major_segs
        center = Vector((math.cos(a) * major_r, 0.0, math.sin(a) * major_r))
        tangent = Vector((-math.sin(a), 0.0, math.cos(a)))
        normal = Vector((math.cos(a), 0.0, math.sin(a)))
        binorm = Vector((0.0, 1.0, 0.0))
        ring = []
        for j in range(minor_segs):
            b = 2 * math.pi * j / minor_segs
            p = center + (normal * math.cos(b) + binorm * math.sin(b)) * minor_r
            ring.append(bm.verts.new(p))
        rings.append(ring)
    bm.verts.ensure_lookup_table()
    for i in range(major_segs):
        i2 = (i + 1) % major_segs
        for j in range(minor_segs):
            j2 = (j + 1) % minor_segs
            bm.faces.new((rings[i][j], rings[i2][j], rings[i2][j2], rings[i][j2]))
    return bm


def brass_buckle(name, location, *, scale=1.0):
    objs = []
    bm = _tube_ring(0.011 * scale, 0.0022 * scale)
    # Flatten into buckle oval in XZ, thin in Y.
    for v in bm.verts:
        v.co.x *= 1.25
        v.co.y *= 0.45
        v.co.z *= 0.85
        v.co += Vector(location)
    frame = mesh_from_bmesh(f"{name}_Frame", bm)
    objs.append(frame)

    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        segments=8,
        radius1=0.0016 * scale,
        radius2=0.0012 * scale,
        depth=0.018 * scale,
    )
    bmesh.ops.rotate(
        bm,
        cent=(0, 0, 0),
        matrix=Matrix.Rotation(math.radians(90), 3, "X"),
        verts=bm.verts,
    )
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(location) + Vector((0, -0.001, -0.001)))
    prong = mesh_from_bmesh(f"{name}_Prong", bm)
    objs.append(prong)
    return objs


def x_stitch_anchor(name, location, *, size=0.028):
    patch = cloth_panel(
        f"{name}_Patch",
        (size, 0.004, size),
        location,
        belly=0.0,
        cuts=1,
    )
    bars = []
    for i, ang in enumerate((45, -45)):
        bar = cloth_panel(
            f"{name}_Stitch{i}",
            (size * 0.85, 0.0025, 0.0038),
            (location[0], location[1] - 0.003, location[2]),
            rot=(0, math.radians(ang), 0),
            belly=0.0,
            cuts=0,
        )
        bars.append(bar)
    return patch, bars


def handle_arch(name, location):
    """Leather top handle as a bent tube."""
    bm = bmesh.new()
    path_pts = []
    for i in range(17):
        t = i / 16
        x = (t - 0.5) * 0.16
        z = location[2] + 0.055 * math.sin(math.pi * t)
        y = location[1]
        path_pts.append(Vector((x, y, z)))
    # Build tube along polyline.
    segs = 10
    radius = 0.008
    rings = []
    for i, p in enumerate(path_pts):
        if i == 0:
            tangent = (path_pts[1] - p).normalized()
        elif i == len(path_pts) - 1:
            tangent = (p - path_pts[i - 1]).normalized()
        else:
            tangent = (path_pts[i + 1] - path_pts[i - 1]).normalized()
        up = Vector((0, 0, 1))
        if abs(tangent.dot(up)) > 0.9:
            up = Vector((0, 1, 0))
        binorm = tangent.cross(up).normalized()
        normal = binorm.cross(tangent).normalized()
        ring = []
        for s in range(segs):
            a = 2 * math.pi * s / segs
            ring.append(p + (binorm * math.cos(a) + normal * math.sin(a)) * radius)
        rings.append(ring)
    # Faces
    vert_index = {}
    for ri, ring in enumerate(rings):
        for si, co in enumerate(ring):
            vert_index[(ri, si)] = bm.verts.new(co)
    bm.verts.ensure_lookup_table()
    for ri in range(len(rings) - 1):
        for si in range(segs):
            sj = (si + 1) % segs
            v00 = vert_index[(ri, si)]
            v01 = vert_index[(ri, sj)]
            v10 = vert_index[(ri + 1, si)]
            v11 = vert_index[(ri + 1, sj)]
            bm.faces.new((v00, v10, v11, v01))
    return mesh_from_bmesh(name, bm)


def shoulder_strap(side: str, sx: float, mats):
    # Upper padded section from top-back down.
    pad = cloth_panel(
        f"ShoulderPad{side}",
        (0.06, 0.022, 0.34),
        (sx * 0.10, D * 0.38, H * 0.48),
        rot=(math.radians(-18), 0, sx * math.radians(8)),
        belly=0.008,
        cuts=3,
    )
    edge = cloth_panel(
        f"ShoulderLeather{side}",
        (0.062, 0.01, 0.32),
        (sx * 0.10, D * 0.40, H * 0.48),
        rot=(math.radians(-18), 0, sx * math.radians(8)),
        belly=0.002,
        cuts=1,
    )
    lower = leather_strap(
        f"ShoulderLower{side}",
        0.18,
        0.018,
        0.004,
        (sx * 0.13, D * 0.28, H * 0.12),
        rot=(math.radians(8), 0, 0),
    )
    bucks = brass_buckle(f"ShoulderBuckle{side}", (sx * 0.13, D * 0.30, H * 0.06), scale=0.95)
    assign(pad, mats["canvas"])
    assign(edge, mats["leather"])
    assign(lower, mats["leather"])
    for b in bucks:
        assign(b, mats["brass"])
    return [pad, edge, lower, *bucks]


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def uv_smart(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def build_pack(mats):
    parts = []

    body = stuffed_body()
    assign(body, mats["canvas"])
    parts.append(body)

    # Main flap draping over top/front.
    flap = cloth_panel(
        "MainFlap",
        (W * 0.90, 0.016, D * 0.95),
        (0.0, -D * 0.05, H * 0.78),
        rot=(math.radians(70), 0, 0),
        belly=0.012,
        cuts=4,
    )
    assign(flap, mats["canvas"])
    parts.append(flap)

    # Drawstring collar under flap.
    collar = cloth_panel(
        "DrawMouth",
        (W * 0.55, D * 0.40, 0.03),
        (0.0, 0.02, H * 0.80),
        belly=0.006,
        cuts=3,
    )
    assign(collar, mats["canvas_dark"])
    parts.append(collar)

    for i, x in enumerate((-0.03, 0.03)):
        cord = cloth_panel(
            f"DrawCord{i}",
            (0.007, 0.007, 0.08),
            (x, -D * 0.08, H * 0.74),
            rot=(math.radians(55), 0, 0),
            belly=0.0,
            cuts=0,
        )
        assign(cord, mats["cord"])
        knot = cloth_panel(
            f"DrawKnot{i}",
            (0.014, 0.014, 0.014),
            (x, -D * 0.12, H * 0.695),
            belly=0.0,
            cuts=1,
        )
        assign(knot, mats["cord"])
        parts.extend([cord, knot])

    # Front pocket.
    front = cloth_panel(
        "FrontPocket",
        (W * 0.52, 0.05, H * 0.26),
        (0.0, -D * 0.48, H * 0.30),
        belly=0.012,
        cuts=3,
    )
    assign(front, mats["canvas"])
    front_flap = cloth_panel(
        "FrontPocketFlap",
        (W * 0.50, 0.035, 0.055),
        (0.0, -D * 0.52, H * 0.46),
        rot=(math.radians(25), 0, 0),
        belly=0.006,
        cuts=2,
    )
    assign(front_flap, mats["canvas"])
    parts.extend([front, front_flap])

    # Side pockets.
    for side, sx in (("L", -1.0), ("R", 1.0)):
        pocket = cloth_panel(
            f"SidePocket{side}",
            (0.06, D * 0.50, H * 0.24),
            (sx * W * 0.48, -0.02, H * 0.28),
            belly=0.01,
            cuts=2,
        )
        assign(pocket, mats["canvas"])
        sflap = cloth_panel(
            f"SidePocketFlap{side}",
            (0.055, D * 0.46, 0.04),
            (sx * W * 0.49, -0.02, H * 0.42),
            rot=(math.radians(20), 0, 0),
            belly=0.004,
            cuts=1,
        )
        assign(sflap, mats["canvas"])
        parts.extend([pocket, sflap])

    # Handle.
    handle = handle_arch("Handle", (0.0, D * 0.12, H * 0.82))
    assign(handle, mats["leather"])
    parts.append(handle)

    # Main flap straps + X anchors + buckles (hang clearly over the front face).
    for i, x in enumerate((-0.075, 0.075)):
        patch, bars = x_stitch_anchor(f"FlapAnchor{i}", (x, -D * 0.48, H * 0.58), size=0.032)
        assign(patch, mats["leather"])
        for bar in bars:
            assign(bar, mats["stitch"])
        strap = leather_strap(
            f"FlapStrap{i}",
            0.20,
            0.018,
            0.0045,
            (x, -D * 0.56, H * 0.42),
        )
        assign(strap, mats["leather"])
        bucks = brass_buckle(f"FlapBuckle{i}", (x, -D * 0.58, H * 0.30), scale=1.25)
        for b in bucks:
            assign(b, mats["brass"])
        parts.extend([patch, *bars, strap, *bucks])

    # Front pocket strap.
    patch, bars = x_stitch_anchor("FrontAnchor", (0.0, -D * 0.58, H * 0.46), size=0.026)
    assign(patch, mats["leather"])
    for bar in bars:
        assign(bar, mats["stitch"])
    strap = leather_strap("FrontStrap", 0.13, 0.015, 0.004, (0.0, -D * 0.60, H * 0.36))
    assign(strap, mats["leather"])
    bucks = brass_buckle("FrontBuckle", (0.0, -D * 0.61, H * 0.28), scale=1.1)
    for b in bucks:
        assign(b, mats["brass"])
    parts.extend([patch, *bars, strap, *bucks])

    # Side pocket straps.
    for side, sx in (("L", -1.0), ("R", 1.0)):
        patch, bars = x_stitch_anchor(
            f"SideAnchor{side}",
            (sx * W * 0.52, -D * 0.22, H * 0.44),
            size=0.022,
        )
        assign(patch, mats["leather"])
        for bar in bars:
            assign(bar, mats["stitch"])
        strap = leather_strap(
            f"SideStrap{side}",
            0.10,
            0.012,
            0.003,
            (sx * W * 0.52, -D * 0.26, H * 0.34),
        )
        assign(strap, mats["leather"])
        bucks = brass_buckle(
            f"SideBuckle{side}",
            (sx * W * 0.52, -D * 0.28, H * 0.26),
            scale=0.85,
        )
        for b in bucks:
            assign(b, mats["brass"])
        parts.extend([patch, *bars, strap, *bucks])

    parts.extend(shoulder_strap("L", -1.0, mats))
    parts.extend(shoulder_strap("R", 1.0, mats))

    # UVs for textured mats.
    for obj in parts:
        if obj.data.materials and obj.data.materials[0] in (mats["canvas"], mats["canvas_dark"], mats["leather"]):
            try:
                uv_smart(obj)
            except Exception:
                pass

    return parts


def add_studio_lookdev():
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.08, 0.085, 0.08, 1)
    bg.inputs[1].default_value = 0.35

    def lamp(name, energy, loc, size=0.35):
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = energy
        data.size = size
        data.color = (1.0, 0.98, 0.94)
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = loc
        return obj

    key = lamp("EditKey", 35.0, (0.7, -1.0, 1.0), 0.5)
    key.rotation_euler = (math.radians(50), 0, math.radians(30))
    fill = lamp("EditFill", 12.0, (-0.8, -0.6, 0.7), 0.6)
    fill.rotation_euler = (math.radians(60), 0, math.radians(-35))
    rim = lamp("EditCap", 18.0, (0.1, 1.0, 0.9), 0.4)
    rim.rotation_euler = (math.radians(35), 0, math.radians(180))

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 2.2
        v.co.y *= 0.02
        v.co.z *= 1.8
        v.co += Vector((0.0, 0.85, 0.6))
    backdrop = mesh_from_bmesh("Backdrop", bm)
    assign(backdrop, make_mat("BackdropGray", (0.18, 0.18, 0.17, 1), rough=0.95))

    # Floor card.
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 2.0
        v.co.y *= 2.0
        v.co.z *= 0.02
        v.co += Vector((0.0, 0.0, -0.01))
    floor = mesh_from_bmesh("BackdropFloor", bm)
    # Rename-compatible: treat as studio via Backdrop* key.
    floor.name = "BackdropFloor"
    assign(floor, make_mat("FloorGray", (0.10, 0.10, 0.10, 1), rough=0.9))


def render_preview():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium Contrast"
    scene.view_settings.exposure = -0.35
    scene.render.filepath = str(PREVIEW_PATH)

    cam_data = bpy.data.cameras.new("PreviewCamera")
    cam_data.lens = 55
    cam = bpy.data.objects.new("PreviewCamera", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (0.62, -0.95, 0.42)
    direction = Vector((0.0, -0.05, H * 0.40)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    bpy.ops.render.render(write_still=True)
    STORE_PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    STORE_PREVIEW.write_bytes(PREVIEW_PATH.read_bytes())
    print(f"wrote {PREVIEW_PATH}")
    print(f"wrote {STORE_PREVIEW}")


def parent_pack_meshes(root):
    studio = {"Backdrop", "BackdropFloor", "EditKey", "EditFill", "EditCap", "PreviewCamera"}
    for obj in list(bpy.data.objects):
        if obj == root or obj.type != "MESH":
            continue
        if obj.name in studio or obj.name.startswith("Backdrop"):
            continue
        if obj.type == "LIGHT" or obj.name.startswith("Edit"):
            continue
        obj.parent = root


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"

    # Deselect all helper.
    bpy.ops.object.select_all(action="DESELECT")

    canvas_img, leather_img = ensure_textures()
    mats = {
        "canvas": make_mat("CanvasOlive", OLIVE, rough=0.9, spec=0.12, image=canvas_img),
        "canvas_dark": make_mat("CanvasOliveDark", OLIVE_DARK, rough=0.92, spec=0.1, image=canvas_img),
        "leather": make_mat("LeatherBrown", LEATHER, rough=0.58, spec=0.28, image=leather_img),
        "brass": make_mat("AntiqueBrass", BRASS, rough=0.38, metal=0.9, spec=0.55),
        "cord": make_mat("DrawCord", CORD, rough=0.92, spec=0.08),
        "stitch": make_mat("StitchThread", STITCH, rough=0.7, spec=0.2),
    }

    build_pack(mats)
    add_studio_lookdev()

    root = bpy.data.objects.new("FieldBackpack", None)
    link_object(root)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.05
    root["units"] = "meters"
    root["item"] = "field-backpack"
    parent_pack_meshes(root)

    ROOT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print(f"wrote {BLEND_PATH}")

    sys.path.insert(0, str(ROOT.parent))
    from export_glb_basis import export_glb_basis

    summary = export_glb_basis(GLB_PATH)
    if summary["ktx2_images"] < 1:
        raise RuntimeError("field backpack GLB missing Basis Universal textures")
    print(f"wrote {GLB_PATH}")

    try:
        render_preview()
    except Exception as exc:
        print(f"preview render failed: {exc}")

    for obj in bpy.data.objects:
        if obj.type == "LIGHT" or obj.name.startswith("Backdrop"):
            obj.hide_viewport = False
            obj.hide_render = False
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))


if __name__ == "__main__":
    main()
