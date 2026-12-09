"""Build the Tastee Tack nut butter sandwich pouch and export it for Godot.

Units are meters. The origin is the bottom center of the seal, so the
pouch sits on Z = 0. Blender is Z-up; the glTF exporter converts to Y-up,
which Godot expects. The meal label faces Blender -Y, which becomes
Godot's forward (-Z) after import. The nutrition panel faces +Y.

Regenerate:

    blender --background --python assets/models/tastee-nut-butter-sandwich/make_pouch.py
"""

import math
import os
import shutil
import subprocess
import traceback
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
TEX = ROOT / "textures"
BLEND_PATH = ROOT / "nut-butter-sandwich.blend"
GLB_PATH = ROOT / "nut-butter-sandwich.glb"
PREVIEW_PATH = ROOT / "preview.png"
PREVIEW_BACK_PATH = ROOT / "preview-back.png"

# Face size. The texture is 2048 x 2480, so the height follows that aspect.
W = 0.150
H = W * 2480 / 2048
RAD = 0.016
SEAL = 0.012
BELLY = 0.016

# Tear notches on the left/right seals near the top (measured from refs ~12% from top).
NOTCH_Z = H * 0.876
NOTCH_HALF = 0.0034
NOTCH_DEPTH = 0.0040


def tear_notch_inset(z):
    """Meters to pull the outer left/right seal edge inward at the tear notches."""
    t = (z - NOTCH_Z) / NOTCH_HALF
    if abs(t) >= 1.0:
        return 0.0
    return NOTCH_DEPTH * math.sqrt(max(0.0, 1.0 - t * t))

# Straight sections, arc segments around each corner, and rings across the seal.
SX = 48
SZ = 72
NC = 8
NR = 7

GOLD = (0.78, 0.58, 0.32, 1.0)


def system_python():
    candidates = [
        os.environ.get("WOE_PYTHON", ""),
        shutil.which("python3") or "",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists() and "blender" not in candidate:
            return candidate
    raise RuntimeError("Could not find a system Python for the pouch textures.")


def draw_textures():
    subprocess.check_call([system_python(), str(ROOT / "make_textures.py")])


def set_input(node, names, value):
    for name in names:
        sock = node.inputs.get(name)
        if sock is not None:
            sock.default_value = value
            return name
    print(f"  no socket {names}; have {[s.name for s in node.inputs]}")
    return None


def new_principled(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (480, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, bsdf


def link_object(obj):
    collection = bpy.data.collections.get("TasteeNutButterSandwich")
    if collection is None:
        bpy.context.scene.collection.objects.link(obj)
    else:
        collection.objects.link(obj)
    return obj


def sdf(x, z):
    px = abs(x) - (W / 2 - RAD)
    pz = abs(z - H / 2) - (H / 2 - RAD)
    outside = math.hypot(max(px, 0.0), max(pz, 0.0))
    inside = min(max(px, pz), 0.0)
    return outside + inside - RAD


def project_inside(x, z):
    for _ in range(4):
        dist = sdf(x, z)
        if dist <= 1e-5:
            return x, z
        e = 1e-4
        gx = sdf(x + e, z) - sdf(x - e, z)
        gz = sdf(x, z + e) - sdf(x, z - e)
        length = math.hypot(gx, gz) or 1.0
        x -= dist * gx / length
        z -= dist * gz / length
    return x, z


def outward(x, z):
    e = 1e-4
    gx = sdf(x + e, z) - sdf(x - e, z)
    gz = sdf(x, z + e) - sdf(x, z - e)
    length = math.hypot(gx, gz) or 1.0
    return gx / length, gz / length


def label_factor(x, z):
    """1 on the printed face, 0 on the bare foil, so the type stays readable."""
    u = x / W + 0.5
    v = z / H

    def gate(p, a, b, feather):
        d = min(p - a, b - p)
        if d <= 0:
            return 0.0
        if d >= feather:
            return 1.0
        t = d / feather
        return t * t * (3 - 2 * t)

    return gate(u, 0.16, 0.84, 0.04) * gate(v, 0.14, 0.94, 0.045)


def half_extent(x, z, phase):
    dist = max(0.0, -sdf(x, z))
    if dist < SEAL:
        t = dist / SEAL
        ridge = 0.00022 * math.sin(t * math.pi * 9.0)
        return 0.00048 + 0.00040 * t + ridge
    t = min(1.0, (dist - SEAL) / 0.024)
    s = t * t * (3 - 2 * t)
    dome = s ** 0.65
    belly = 0.0009 + BELLY * dome
    calm = 1.0 - 0.78 * label_factor(x, z)
    amp = (0.20 + 0.80 * s) * calm
    wrinkle = 0.0
    wrinkle += math.sin(x * 52 + z * 26 + phase) * 0.00125
    wrinkle += math.sin(x * 21 - z * 58 + phase * 1.6) * 0.00095
    wrinkle += math.sin(x * 95 + z * 16 + phase) * 0.00040
    crease = math.exp(-((z - 0.125 - 0.28 * x) / 0.007) ** 2)
    wrinkle += 0.0014 * crease * math.sin(40 * x + phase)
    return belly + wrinkle * amp


def scallop(x, z, outer):
    if not outer:
        return x, z
    ox, oz = outward(x, z)
    tangent = -oz * x + ox * z
    wave = 0.00036 * math.sin(tangent * 200.0) + 0.00015 * math.sin(tangent * 72.0 + 0.4)
    # Tear notches: cut into the left/right seal walls near the top.
    inset = tear_notch_inset(z)
    if inset > 0.0 and abs(ox) > abs(oz):
        # ox points outward; move inward by inset.
        x -= ox * inset
        z -= oz * inset * 0.15
    if z <= 1e-4:
        return x + wave * 0.35, 0.0
    return x + ox * wave, z + oz * wave


def build_pouch():
    """Rounded rectangle made of a center panel, four seal strips, and four corner fans.

    A plain grid pinched when the sharp corners were projected onto the arc.
    The strips and fans meet on shared vertices, so the shell stays closed.
    """
    bm = bmesh.new()
    cx0, cx1 = -W / 2 + RAD, W / 2 - RAD
    cz0, cz1 = RAD, H - RAD

    def pair(x, z, outer=False):
        x, z = scallop(x, z, outer)
        front = bm.verts.new((x, -half_extent(x, z, 0.4), z))
        back = bm.verts.new((x, half_extent(x, z, 2.2), z))
        return front, back

    def lerp(a, b, t):
        return a + (b - a) * t

    center = [[pair(lerp(cx0, cx1, i / SX), lerp(cz0, cz1, j / SZ)) for i in range(SX + 1)] for j in range(SZ + 1)]
    bottom = [[pair(lerp(cx0, cx1, i / SX), lerp(0.0, cz0, r / NR), outer=(r == 0)) for i in range(SX + 1)] for r in range(NR)]
    top = [[pair(lerp(cx0, cx1, i / SX), lerp(H, cz1, r / NR), outer=(r == 0)) for i in range(SX + 1)] for r in range(NR)]
    left = [[pair(lerp(-W / 2, cx0, r / NR), lerp(cz0, cz1, j / SZ), outer=(r == 0)) for r in range(NR)] for j in range(SZ + 1)]
    right = [[pair(lerp(W / 2, cx1, r / NR), lerp(cz0, cz1, j / SZ), outer=(r == 0)) for r in range(NR)] for j in range(SZ + 1)]

    def corner_pair(kind, a, r):
        t = a / NC
        dist = RAD * (1.0 - r / NR)
        if kind == "bl":
            ang = -math.pi / 2 - math.pi / 2 * t
            origin = (cx0, cz0)
        elif kind == "br":
            ang = -math.pi / 2 + math.pi / 2 * t
            origin = (cx1, cz0)
        elif kind == "tr":
            ang = math.pi / 2 * t
            origin = (cx1, cz1)
        else:
            ang = math.pi / 2 + math.pi / 2 * t
            origin = (cx0, cz1)
        x = origin[0] + math.cos(ang) * dist
        z = origin[1] + math.sin(ang) * dist
        return pair(x, z, outer=(r == 0))

    corners = {
        kind: [[corner_pair(kind, a, r) for a in range(1, NC)] for r in range(NR)]
        for kind in ("bl", "br", "tr", "tl")
    }

    def cvert(kind, a, r, side):
        """side 0 is the front vertex, 1 is the back. a and r include the shared edges."""
        if r == NR:
            index = {"bl": (0, 0), "br": (SX, 0), "tr": (SX, SZ), "tl": (0, SZ)}[kind]
            return center[index[1]][index[0]][side]
        if a == 0:
            strip = {"bl": bottom, "br": bottom, "tr": right, "tl": top}[kind]
            if kind == "bl":
                return strip[r][0][side]
            if kind == "br":
                return strip[r][SX][side]
            if kind == "tr":
                return right[SZ][r][side]
            return top[r][0][side]
        if a == NC:
            if kind == "bl":
                return left[0][r][side]
            if kind == "br":
                return right[0][r][side]
            if kind == "tr":
                return top[NR - 1][SX][side] if False else top[r][SX][side]
            return left[SZ][r][side]
        return corners[kind][r][a - 1][side]

    def add_face(verts, material):
        face = bm.faces.new(verts)
        face.material_index = material
        face.smooth = True
        return face

    def quad(verts, material):
        add_face(verts, material)

    for side in (0, 1):
        material = 0 if side == 0 else 1
        wind = (lambda a, b, c, d: (a, b, c, d)) if side == 0 else (lambda a, b, c, d: (a, d, c, b))
        for j in range(SZ):
            for i in range(SX):
                quad(wind(
                    center[j][i][side],
                    center[j][i + 1][side],
                    center[j + 1][i + 1][side],
                    center[j + 1][i][side],
                ), material)
        for strip, along, fixed in (
            (bottom, SX, "h"),
            (top, SX, "h"),
            (left, SZ, "v"),
            (right, SZ, "v"),
        ):
            for r in range(NR):
                for i in range(along):
                    if fixed == "h":
                        inner0 = center[0 if strip is bottom else SZ][i][side] if r == NR - 1 else strip[r + 1][i][side]
                        inner1 = center[0 if strip is bottom else SZ][i + 1][side] if r == NR - 1 else strip[r + 1][i + 1][side]
                        quad(wind(strip[r][i][side], strip[r][i + 1][side], inner1, inner0), material)
                    else:
                        row = strip
                        inner0 = center[i][0 if strip is left else SX][side] if r == NR - 1 else row[i][r + 1][side]
                        inner1 = center[i + 1][0 if strip is left else SX][side] if r == NR - 1 else row[i + 1][r + 1][side]
                        quad(wind(row[i][r][side], inner0, inner1, row[i + 1][r][side]), material)
        for kind in ("bl", "br", "tr", "tl"):
            for a in range(NC):
                for r in range(NR):
                    v00 = cvert(kind, a, r, side)
                    v10 = cvert(kind, a + 1, r, side)
                    if r == NR - 1:
                        hub = cvert(kind, a, NR, side)
                        add_face((v00, v10, hub) if side == 0 else (v00, hub, v10), material)
                    else:
                        v01 = cvert(kind, a, r + 1, side)
                        v11 = cvert(kind, a + 1, r + 1, side)
                        quad(wind(v00, v10, v11, v01), material)

    # Seal edge, front to back, walking the silhouette once.
    loop_f = []
    loop_b = []

    def push(vert):
        loop_f.append(vert[0])
        loop_b.append(vert[1])

    for i in range(SX + 1):
        push(bottom[0][i])
    for a in range(1, NC):
        push(corners["br"][0][a - 1])
    for j in range(SZ + 1):
        push(right[j][0])
    for a in range(1, NC):
        push(corners["tr"][0][a - 1])
    for i in range(SX, -1, -1):
        push(top[0][i])
    for a in range(1, NC):
        push(corners["tl"][0][a - 1])
    for j in range(SZ, -1, -1):
        push(left[j][0])
    for a in range(NC - 1, 0, -1):
        push(corners["bl"][0][a - 1])

    for i in range(len(loop_f)):
        j = (i + 1) % len(loop_f)
        add_face((loop_f[i], loop_b[i], loop_b[j], loop_f[j]), 2)

    bm.normal_update()

    def face_outward(face):
        center_co = face.calc_center_median()
        normal = face.normal
        if face.material_index == 0:
            return normal.y < 0
        if face.material_index == 1:
            return normal.y > 0
        outward_xz = Vector((center_co.x, 0.0, center_co.z - H / 2))
        return Vector((normal.x, 0.0, normal.z)).dot(outward_xz) > 0

    for face in bm.faces:
        if not face_outward(face):
            face.normal_flip()
    bm.normal_update()

    for edge in bm.edges:
        mats = {face.material_index for face in edge.link_faces}
        if len(mats) > 1:
            edge.smooth = False

    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        for loop in face.loops:
            x, _y, z = loop.vert.co
            if face.material_index == 1:
                u = 0.5 - x / W
            else:
                u = x / W + 0.5
            v = z / H
            loop[uv].uv = (min(1.0, max(0.0, u)), min(1.0, max(0.0, v)))

    open_edges = sum(1 for edge in bm.edges if len(edge.link_faces) == 1)
    bad_edges = sum(1 for edge in bm.edges if len(edge.link_faces) not in (1, 2))
    mesh = bpy.data.meshes.new("Pouch")
    bm.to_mesh(mesh)
    bm.free()
    try:
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = math.radians(62)
    except AttributeError:
        pass
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new("Pouch", mesh)
    link_object(obj)
    print(f"boundary edges: {open_edges}  non-manifold: {bad_edges}")
    print(f"size x {W:.3f}  z {H:.3f}  y {mesh_depth(obj):.3f}")
    return obj


def mesh_depth(obj):
    ys = [v.co.y for v in obj.data.vertices]
    return max(ys) - min(ys)


def load_image(path, color=True):
    image = bpy.data.images.load(str(path))
    image.pack()
    image.colorspace_settings.name = "sRGB" if color else "Non-Color"
    return image


def textured_material(name, prefix):
    mat, bsdf = new_principled(name)
    set_input(bsdf, ["Roughness"], 0.8)
    set_input(bsdf, ["Metallic"], 0.0)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.22)
    tree = mat.node_tree
    color = tree.nodes.new("ShaderNodeTexImage")
    color.image = load_image(TEX / f"{prefix}-color.png", color=True)
    color.location = (-520, 180)
    metal = tree.nodes.new("ShaderNodeTexImage")
    metal.image = load_image(TEX / f"{prefix}-metal.png", color=False)
    metal.location = (-520, -40)
    rough = tree.nodes.new("ShaderNodeTexImage")
    rough.image = load_image(TEX / f"{prefix}-rough.png", color=False)
    rough.location = (-520, -260)
    normal = tree.nodes.new("ShaderNodeTexImage")
    normal.image = load_image(TEX / f"{prefix}-normal.png", color=False)
    normal.location = (-520, -480)
    nmap = tree.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-180, -480)
    set_input(nmap, ["Strength"], 0.28)
    tree.links.new(color.outputs["Color"], bsdf.inputs["Base Color"])
    tree.links.new(metal.outputs["Color"], bsdf.inputs["Metallic"])
    tree.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    tree.links.new(normal.outputs["Color"], nmap.inputs["Color"])
    tree.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def foil_material():
    mat, bsdf = new_principled("PouchFoil")
    set_input(bsdf, ["Base Color"], GOLD)
    set_input(bsdf, ["Metallic"], 1.0)
    set_input(bsdf, ["Roughness"], 0.32)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.5)
    return mat


def assign_materials(pouch):
    pouch.data.materials.append(textured_material("PouchFront", "front"))
    pouch.data.materials.append(textured_material("PouchBack", "back"))
    pouch.data.materials.append(foil_material())


def tris(obj):
    return sum(max(0, len(poly.vertices) - 2) for poly in obj.data.polygons)


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def clear_preview_rig():
    for obj in list(bpy.data.objects):
        if obj.name.startswith(("Preview", "Key", "Fill", "Rim")):
            bpy.data.objects.remove(obj, do_unlink=True)


def render_preview(pouch, path, eye, target, lens=68):
    clear_preview_rig()
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "CYCLES" if "CYCLES" in engines else engines[0]
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 1180
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("Studio")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (0.20, 0.18, 0.16, 1)
    background.inputs[1].default_value = 0.45
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.0

    cam_data = bpy.data.cameras.new("Preview")
    cam_data.type = "PERSP"
    cam_data.lens = lens
    camera = bpy.data.objects.new("PreviewCamera", cam_data)
    link_object(camera)
    camera.location = eye
    look_at(camera, target)
    scene.camera = camera

    def area(name, location, energy, size, color):
        light_data = bpy.data.lights.new(name, "AREA")
        light_data.energy = energy
        light_data.size = size
        light_data.color = color
        light = bpy.data.objects.new(name, light_data)
        link_object(light)
        light.location = location
        look_at(light, target)

    area("Key", (-0.24, -0.22, 0.34), 5, 0.16, (1.0, 0.96, 0.90))
    area("Fill", (0.22, -0.20, 0.14), 2.2, 0.42, (0.86, 0.90, 1.0))
    area("Rim", (0.04, 0.30, 0.24), 6, 0.14, (1.0, 0.95, 0.88))
    try:
        bpy.ops.render.render(write_still=True)
    except Exception:
        scene.cycles.use_denoising = False
        bpy.ops.render.render(write_still=True)
    print(f"preview {path}")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    collection = bpy.data.collections.new("TasteeNutButterSandwich")
    scene.collection.children.link(collection)

    if os.environ.get("WOE_SKIP_TEXTURES") != "1":
        draw_textures()
    pouch = build_pouch()
    assign_materials(pouch)

    root = bpy.data.objects.new("TasteeNutButterSandwich", None)
    link_object(root)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.03
    root["units"] = "meters"
    root["brand"] = "Tastee Tack"
    root["meal"] = "Nut Butter Sandwich"
    root["label_faces"] = "-Y in Blender, forward in Godot"
    pouch.parent = root

    count = tris(pouch)
    print(f"triangles: {count}")
    zs = [v.co.z for v in pouch.data.vertices]
    print(f"z range {min(zs):.4f} .. {max(zs):.4f}")

    ROOT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    bpy.ops.export_scene.gltf(
        filepath=str(GLB_PATH),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_texcoords=True,
        export_normals=True,
    )
    print(f"wrote {BLEND_PATH}")
    print(f"wrote {GLB_PATH}")

    target = (0.0, 0.0, H * 0.46)
    try:
        render_preview(pouch, PREVIEW_PATH, (0.105, -0.40, H * 0.62), target)
    except Exception:
        traceback.print_exc()
    try:
        render_preview(pouch, PREVIEW_BACK_PATH, (-0.04, 0.46, H * 0.50), target, lens=72)
    except Exception:
        traceback.print_exc()


if __name__ == "__main__":
    main()
