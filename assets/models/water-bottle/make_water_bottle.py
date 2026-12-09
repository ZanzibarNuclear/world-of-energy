"""Build the Bubbling Spring water bottle and export it for Godot.

Units are meters. The origin is the bottom center, on the five feet.
Blender is Z-up; the glTF exporter converts to Y-up, which Godot expects.
The label faces Blender -Y, which becomes Godot's forward (-Z) after import.

Regenerate (writes .blend + .glb; optional flat preview only if asked):

    blender --background --python assets/models/water-bottle/make_water_bottle.py
    WOE_RENDER_PREVIEW=1 blender --background --python assets/models/water-bottle/make_water_bottle.py

In Blender the file opens in Material Preview so the label texture is visible.
Solid + “Material” color only shows flat stand-in colors (no image textures).
Press Z → Material Preview or Rendered if the label ever looks like a blank band.
"""

import math
import os
import random
import shutil
import subprocess
import traceback
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
LABEL_PATH = ROOT / "textures" / "label.png"
BLEND_PATH = ROOT / "water-bottle.blend"
GLB_PATH = ROOT / "water-bottle.glb"
PREVIEW_PATH = ROOT / "preview.png"

# Proportions measured from the reference: height / diameter ≈ 2.96.
BODY_R = 0.0335
NECK_R = 0.0118
CAP_R = 0.0158
CAP_BOTTOM = 0.1800
CAP_TOP = 0.1980
LIP_Z = 0.1835
# Wrap on the smooth mid-body just above the ribs (ribs end ~0.086).
# Kept low so a full clear shoulder sits above the artwork (matches the photo).
LABEL_Z0 = 0.082
LABEL_Z1 = 0.112
# Front of the wrap arcs upward (reference peaked top over the mountains).
LABEL_ARC = 0.011
# Free surface high in the neck — small air gap under the cap (reference).
WATER_Z = 0.168
WALL_THICK = 0.00065
SEGMENTS = 80  # divisible by 5 so the petaloid base repeats evenly
# Quarter-ellipse shoulder dome (wide & round like the product photo).
SHOULDER_Z0 = 0.132
SHOULDER_Z1 = 0.179

NAVY = (16 / 255, 52 / 255, 110 / 255, 1)
# Dark cap albedo — preview lighting lifts this; keep base near the artifact's shadow blues.
CAP_BLUE = (1 / 255, 18 / 255, 52 / 255, 1)
CREAM = (0.96, 0.94, 0.90, 1)
# Keep the wrap outside the solidified bottle wall (outer ~BODY_R after solidify).
LABEL_RADIUS = BODY_R + 0.0016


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
    out.location = (400, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, bsdf, out


def link_object(obj):
    collection = bpy.data.collections.get("WaterBottle")
    if collection is None:
        bpy.context.scene.collection.objects.link(obj)
    else:
        collection.objects.link(obj)
    return obj


def mesh_from_bmesh(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    return link_object(obj)


def outward_normals(obj):
    """Flip the shell if a side face points toward the axis."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    for face in bm.faces:
        center = face.calc_center_median()
        radial = Vector((center.x, center.y, 0.0))
        if radial.length < 0.01:
            continue
        if face.normal.dot(radial) < 0:
            for other in bm.faces:
                other.normal_flip()
            bm.normal_update()
        break
    bm.to_mesh(obj.data)
    bm.free()
    for poly in obj.data.polygons:
        poly.use_smooth = True


def mark_sharp(obj, angle=math.radians(48)):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for edge in bm.edges:
        if len(edge.link_faces) == 2 and edge.calc_face_angle(0) > angle:
            edge.smooth = False
    bm.to_mesh(obj.data)
    bm.free()


def wall_radius(z):
    """Outer radius of the axisymmetric body, above the petaloid base."""
    if z <= 0.026:
        return BODY_R
    rib_z1 = 0.080
    if z < rib_z1:
        t = (z - 0.026) / (rib_z1 - 0.026)
        envelope = math.sin(math.pi * t) ** 0.4
        # ~7–8 major ribs across the grip band (reference product shot).
        rib = math.sin(t * 7.5 * math.tau)
        return BODY_R + 0.00235 * rib * envelope
    if z < SHOULDER_Z0:
        return BODY_R
    if z < SHOULDER_Z1:
        # Quarter-ellipse: convex rounded shoulder (not a conical taper).
        t = (z - SHOULDER_Z0) / (SHOULDER_Z1 - SHOULDER_Z0)
        t = min(1.0, max(0.0, t))
        return NECK_R + (BODY_R - NECK_R) * math.sqrt(max(0.0, 1.0 - t * t))
    radius = NECK_R
    radius += 0.0010 * math.exp(-0.5 * ((z - 0.1790) / 0.0017) ** 2)
    radius += 0.0019 * math.exp(-0.5 * ((z - 0.1810) / 0.0019) ** 2)
    if z > 0.1824:
        radius = NECK_R + 0.0005
    return radius


def surface_normal(z, theta):
    eps = 0.0008
    radius = wall_radius(z)
    dr = (wall_radius(min(LIP_Z, z + eps)) - radius) / eps
    normal = Vector((math.cos(theta), math.sin(theta), -dr))
    if normal.length < 1e-8:
        return Vector((math.cos(theta), math.sin(theta), 0))
    normal.normalize()
    if normal.z < -0.2 and z > 0.04:
        # The lip bead curls inward; keep droplets on the outside.
        normal.z = abs(normal.z)
        normal.normalize()
    return normal


def ring_points(z, radius, segments, z_at=None, r_at=None):
    points = []
    for i in range(segments):
        theta = (math.tau * i / segments) + (math.pi / segments)
        rr = radius if r_at is None else r_at(theta)
        zz = z if z_at is None else z_at(theta)
        points.append((rr * math.cos(theta), rr * math.sin(theta), zz))
    return points


def add_quads(bm, lower, upper):
    for i in range(len(lower)):
        j = (i + 1) % len(lower)
        bm.faces.new((lower[i], lower[j], upper[j], upper[i]))


def build_bottle():
    bm = bmesh.new()
    # Petaloid base. The axisymmetric curve is the valley; feet are pushed down.
    curve = [
        (0.00, 0.0120),
        (0.10, 0.0114),
        (0.20, 0.0102),
        (0.32, 0.0084),
        (0.46, 0.0066),
        (0.60, 0.0054),
        (0.74, 0.0048),
        (0.86, 0.0052),
        (0.94, 0.0090),
        (1.00, 0.0220),
    ]

    def base_point(index, theta):
        frac, z = curve[index]
        influence = math.exp(-((frac - 0.78) / 0.16) ** 2)
        if frac > 0.93:
            influence *= max(0.0, (1.0 - frac) / 0.07)
        lobe = 0.5 + 0.5 * math.cos(5 * theta)  # 1 on a foot, 0 in a valley
        z = z - 0.0052 * lobe * influence
        radius = BODY_R * frac + 0.0013 * lobe * influence
        return radius * math.cos(theta), radius * math.sin(theta), max(0.0, z)

    rings = []
    center = bm.verts.new((0.0, 0.0, curve[0][1]))
    first = []
    for i in range(SEGMENTS):
        theta = math.tau * i / SEGMENTS + math.pi / SEGMENTS
        first.append(bm.verts.new(base_point(1, theta)))
    for i in range(SEGMENTS):
        j = (i + 1) % SEGMENTS
        bm.faces.new((center, first[i], first[j]))
    rings.append(first)
    for index in range(2, len(curve)):
        verts = []
        for i in range(SEGMENTS):
            theta = math.tau * i / SEGMENTS + math.pi / SEGMENTS
            verts.append(bm.verts.new(base_point(index, theta)))
        add_quads(bm, rings[-1], verts)
        rings.append(verts)

    zs = [0.026]
    rib_z1 = 0.080
    steps = 8 * 8
    for i in range(1, steps + 1):
        zs.append(0.026 + (rib_z1 - 0.026) * i / steps)
    for i in range(1, 8):
        zs.append(rib_z1 + (SHOULDER_Z0 - rib_z1) * i / 7)
    for i in range(1, 18):
        zs.append(SHOULDER_Z0 + (SHOULDER_Z1 - SHOULDER_Z0) * i / 17)
    for i in range(1, 10):
        zs.append(SHOULDER_Z1 + (LIP_Z - SHOULDER_Z1) * i / 9)

    for z in zs:
        verts = [bm.verts.new(p) for p in ring_points(z, wall_radius(z), SEGMENTS)]
        add_quads(bm, rings[-1], verts)
        rings.append(verts)

    obj = mesh_from_bmesh("Bottle", bm)
    outward_normals(obj)
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = WALL_THICK
    mod.offset = -1
    mod.use_even_offset = True
    mod.use_rim = True
    apply_modifiers(obj)
    mark_sharp(obj, math.radians(55))
    return obj


def cap_side_radius(z, theta):
    teeth = 40
    wave = abs(math.cos(teeth * theta)) ** 0.28
    z0 = CAP_BOTTOM + 0.0014
    z1 = CAP_TOP - 0.0032
    if z <= z0 or z >= z1:
        knurl = 0.0
    else:
        band = (z - z0) / (z1 - z0)
        knurl = math.sin(math.pi * band) ** 0.2
    return CAP_R * (1 - 0.095 * knurl * (1 - wave))


def build_cap():
    segments = 128
    bm = bmesh.new()
    # Underside disk, then the outer skirt, then a flat top with a rounded edge.
    zs = [CAP_BOTTOM + 0.0004]
    z = CAP_BOTTOM + 0.0004
    while z < CAP_TOP - 0.0028:
        z += 0.00115
        zs.append(min(z, CAP_TOP - 0.0028))
    fillet = [0.0006, 0.0011, 0.0016, 0.0021, 0.0025, 0.0028]
    for dz in fillet:
        zs.append(CAP_TOP - 0.0028 + dz)

    def radius_at(z, theta):
        if z >= CAP_TOP - 0.0028:
            # Quarter-round into the flat top.
            dz = z - (CAP_TOP - 0.0028)
            fillet_r = 0.0028
            x = math.sqrt(max(0.0, fillet_r ** 2 - (fillet_r - dz) ** 2))
            return max(0.0, CAP_R - x)
        return cap_side_radius(z, theta)

    bottom = [bm.verts.new(p) for p in ring_points(CAP_BOTTOM, CAP_R * 0.78, segments)]
    center = bm.verts.new((0.0, 0.0, CAP_BOTTOM + 0.0002))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((center, bottom[j], bottom[i]))
    outer = [bm.verts.new(p) for p in ring_points(CAP_BOTTOM, CAP_R * 0.985, segments)]
    add_quads(bm, bottom, outer)

    previous = outer
    for z in zs:
        verts = []
        for i in range(segments):
            theta = math.tau * i / segments + math.pi / segments
            radius = radius_at(z, theta)
            verts.append(bm.verts.new((radius * math.cos(theta), radius * math.sin(theta), z)))
        add_quads(bm, previous, verts)
        previous = verts

    top = bm.verts.new((0.0, 0.0, CAP_TOP))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((previous[i], previous[j], top))

    obj = mesh_from_bmesh("Cap", bm)
    outward_normals(obj)
    mark_sharp(obj, math.radians(50))
    return obj


def build_water():
    segments = 64
    bm = bmesh.new()

    def radius_at(z):
        # Fill almost to the inner wall so refraction matches a full bottle (small air gap only).
        gap = WALL_THICK + 0.00035
        if z <= 0.030:
            return max(0.001, (BODY_R - gap) * (z - 0.014) / (0.030 - 0.014))
        return max(0.0085, wall_radius(z) - gap)

    surface_r = radius_at(WATER_Z)

    zs = [0.020, 0.030]
    z = 0.030
    while z < SHOULDER_Z0 - 1e-6:
        z = min(SHOULDER_Z0, z + 0.012)
        zs.append(z)
    for i in range(1, 12):
        zs.append(SHOULDER_Z0 + (WATER_Z - SHOULDER_Z0) * i / 11)

    rings = []
    center = bm.verts.new((0.0, 0.0, 0.016))
    first = [bm.verts.new(p) for p in ring_points(zs[0], radius_at(zs[0]) * 0.55, segments)]
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((center, first[i], first[j]))
    rings.append(first)
    for z in zs[1:]:
        verts = [bm.verts.new(p) for p in ring_points(z, radius_at(z), segments)]
        add_quads(bm, rings[-1], verts)
        rings.append(verts)

    # Concave meniscus: climbs the wall, dips in the middle — visible under the cap.
    lip = rings[-1]
    meniscus = []
    steps = 6
    for s in range(1, steps + 1):
        t = s / steps
        radius = surface_r * (1 - t)
        dip = 0.0030 * (t ** 1.6)
        verts = []
        for i in range(segments):
            theta = math.tau * i / segments + math.pi / segments
            zz = WATER_Z - dip
            if radius < 1e-5:
                break
            verts.append(bm.verts.new((radius * math.cos(theta), radius * math.sin(theta), zz)))
        if not verts:
            break
        add_quads(bm, lip, verts)
        lip = verts
        meniscus = verts
    top = bm.verts.new((0.0, 0.0, WATER_Z - 0.0030))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((meniscus[i], meniscus[j], top))

    obj = mesh_from_bmesh("Water", bm)
    outward_normals(obj)
    return obj


def label_top_z(theta):
    """Peak the top edge at the front (-Y), matching the reference arc."""
    # theta = -pi/2 on the front; cos(theta + pi/2) = 1 there.
    front = 0.5 + 0.5 * math.cos(theta + math.pi / 2)
    return LABEL_Z1 + LABEL_ARC * (front ** 1.35)


def build_label():
    segments = SEGMENTS
    bm = bmesh.new()
    radii = LABEL_RADIUS
    # Start the seam at the back (+Y) so the label center lands on the front (-Y).
    rings = []
    steps = 6
    for s in range(steps + 1):
        t = s / steps
        verts = []
        for i in range(segments):
            theta = math.pi / 2 - math.tau * i / segments
            z0 = LABEL_Z0
            z1 = label_top_z(theta)
            z = z0 + (z1 - z0) * t
            verts.append(bm.verts.new((radii * math.cos(theta), radii * math.sin(theta), z)))
        if rings:
            add_quads(bm, rings[-1], verts)
        rings.append(verts)
    obj = mesh_from_bmesh("Label", bm)
    outward_normals(obj)

    mesh = obj.data
    uv_layer = mesh.uv_layers.new(name="UVMap")
    # Walk the same winding the faces were built with.
    for poly in mesh.polygons:
        for loop_index in poly.loop_indices:
            loop = mesh.loops[loop_index]
            vert = mesh.vertices[loop.vertex_index]
            theta = math.atan2(vert.co.y, vert.co.x)
            # theta = pi/2 at the back seam. Map that seam to u = 0 and u = 1.
            # Walk +tau with the mesh winding so the texture is not mirrored.
            u = (theta - math.pi / 2) / math.tau
            u = u % 1.0
            z0 = LABEL_Z0
            z1 = label_top_z(theta)
            v = 0.0 if z1 <= z0 else (vert.co.z - z0) / (z1 - z0)
            uv_layer.data[loop_index].uv = (u, max(0.0, min(1.0, v)))
    # Split the seam so the last column does not interpolate across the texture.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.active
    for face in bm.faces:
        us = [loop[uv].uv.x for loop in face.loops]
        if max(us) - min(us) > 0.5:
            for loop in face.loops:
                if loop[uv].uv.x < 0.5:
                    loop[uv].uv.x += 1.0
    bm.to_mesh(mesh)
    bm.free()
    return obj


def build_droplets():
    rng = random.Random(11)
    bm = bmesh.new()
    accepted = []
    for _ in range(3200):
        z = rng.uniform(0.028, 0.178)
        # Photo label already carries condensation; keep mesh droplets sparse over type.
        on_label = LABEL_Z0 - 0.002 <= z <= label_top_z(0.0) + 0.002
        if on_label and rng.random() < 0.7:
            continue
        theta = rng.uniform(0, math.tau)
        size = rng.uniform(0.0002, 0.0011)
        # Sit on bottle wall, or slightly outside the label wrap when over the band.
        radius = LABEL_RADIUS + 0.00035 if on_label else wall_radius(z)
        point = Vector((radius * math.cos(theta), radius * math.sin(theta), z))
        if any((point - other).length < 0.00155 for other in accepted):
            continue
        accepted.append(point)
        normal = surface_normal(min(z, LIP_Z - 0.001), theta)
        center = point + normal * (0.00055 + size * 0.28)
        add_blob(bm, center, normal, size, size * rng.uniform(0.35, 0.65), segments=7, rings=4)
        if len(accepted) >= 560:
            break
    obj = mesh_from_bmesh("Droplets", bm)
    return obj


def build_bubbles():
    rng = random.Random(3)
    bm = bmesh.new()
    for _ in range(9):
        z = rng.uniform(0.04, 0.15)
        theta = rng.uniform(0, math.tau)
        radial = rng.uniform(0, 0.018)
        size = rng.uniform(0.0012, 0.0034)
        center = Vector((radial * math.cos(theta), radial * math.sin(theta), z))
        add_blob(bm, center, Vector((0, 0, 1)), size, size, segments=8, rings=5)
    return mesh_from_bmesh("Bubbles", bm)


def add_blob(bm, center, normal, radius, depth, segments, rings):
    axis = normal.normalized()
    tangent = Vector((0, 0, 1)).cross(axis)
    if tangent.length < 1e-6:
        tangent = Vector((1, 0, 0))
    tangent.normalize()
    bitangent = axis.cross(tangent)
    verts = []
    for r in range(rings + 1):
        v = r / rings
        phi = v * math.pi
        row = []
        for s in range(segments):
            theta = math.tau * s / segments
            # A sphere flattened along the surface normal.
            local = Vector((
                math.sin(phi) * math.cos(theta),
                math.sin(phi) * math.sin(theta),
                math.cos(phi),
            ))
            point = center + tangent * local.x * radius + bitangent * local.y * radius + axis * local.z * depth
            row.append(bm.verts.new(point))
        verts.append(row)
    for r in range(rings):
        for s in range(segments):
            s2 = (s + 1) % segments
            if r == 0:
                bm.faces.new((verts[r][0], verts[r + 1][s], verts[r + 1][s2]))
            elif r == rings - 1:
                bm.faces.new((verts[r][s], verts[r][s2], verts[r + 1][0]))
            else:
                bm.faces.new((verts[r][s], verts[r][s2], verts[r + 1][s2], verts[r + 1][s]))


def apply_modifiers(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = obj.evaluated_get(depsgraph)
    baked = bpy.data.meshes.new_from_object(evaluated, depsgraph=depsgraph)
    old = obj.data
    obj.modifiers.clear()
    obj.data = baked
    bpy.data.meshes.remove(old)
    for poly in obj.data.polygons:
        poly.use_smooth = True


def system_python():
    # Pillow is installed for the host Python, not Blender's interpreter.
    candidates = [
        os.environ.get("WOE_PYTHON", ""),
        "/home/dave/.local/share/mise/installs/python/latest/bin/python3",
        str(Path.home() / "miniforge/bin/python3"),
        shutil.which("python3") or "",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists() and "blender" not in candidate.lower():
            return candidate
    raise RuntimeError("Could not find a system Python for the label texture.")


def draw_label(path):
    subprocess.check_call([system_python(), str(ROOT / "make_label.py"), str(path)])


def configure_viewport_color(mat, rgba):
    """Solid-mode stand-in color (Material Preview / Rendered use the nodes)."""
    mat.diffuse_color = rgba


def configure_glass_eevee(mat, thickness):
    """Make transmission readable in Blender 5 Eevee Material Preview."""
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = True
    if hasattr(mat, "use_screen_refraction"):
        mat.use_screen_refraction = True
    if hasattr(mat, "thickness_mode"):
        mat.thickness_mode = "SLAB"
    if hasattr(mat, "refraction_depth"):
        mat.refraction_depth = thickness
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"


def configure_opaque_eevee(mat):
    if hasattr(mat, "use_raytrace_refraction"):
        mat.use_raytrace_refraction = False
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"


def black_studio_world(scene, name="Studio"):
    """
    Soft cool studio wrap for PET reflections/refraction.
    A black Backdrop card behind the bottle keeps the camera from seeing this through
    the silhouette — that combo matches product shots (luminous glass, black void).
    """
    world = bpy.data.worlds.new(name)
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (0.16, 0.20, 0.26, 1)
    background.inputs[1].default_value = 0.35
    return world


def add_area_light(name, location, energy, size, color, target=(0.0, 0.0, 0.10), shape="SQUARE"):
    light_data = bpy.data.lights.new(name, "AREA")
    light_data.energy = energy
    light_data.size = size
    light_data.color = color
    if hasattr(light_data, "shape"):
        light_data.shape = shape
    if shape == "RECTANGLE" and hasattr(light_data, "size_y"):
        light_data.size_y = size * 1.8
    light = bpy.data.objects.new(name, light_data)
    link_object(light)
    light.location = location
    aim = Vector(target) - Vector(location)
    light.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    return light


def add_black_backdrop():
    """Large absorbing card behind the bottle — camera sees black through clear PET."""
    bpy.ops.mesh.primitive_plane_add(size=2.4, location=(0.0, 0.45, 0.10))
    plane = bpy.context.active_object
    plane.name = "Backdrop"
    plane.rotation_euler = (math.radians(90), 0.0, 0.0)
    mat = bpy.data.materials.new("BackdropBlack")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, ["Base Color"], (0.0, 0.0, 0.0, 1))
    set_input(bsdf, ["Roughness"], 1.0)
    set_input(bsdf, ["Specular IOR Level", "Specular"], 0.0)
    set_input(bsdf, ["Metallic"], 0.0)
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    configure_opaque_eevee(mat)
    plane.data.materials.append(mat)
    return plane


def add_emissive_softbox(name, location, width, height, emission, color, target=(0.0, 0.0, 0.08)):
    """Large mesh softbox — broader cylinder reflections than a small area light."""
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=location)
    plane = bpy.context.active_object
    plane.name = name
    # Ensure the plane lives in the master scene collection (renderable).
    for col in list(plane.users_collection):
        col.objects.unlink(plane)
    bpy.context.scene.collection.objects.link(plane)
    # Default plane lies in XY; scale X/Y for size, keep thin in Z before aiming.
    plane.scale = (width, height, 1.0)
    aim = Vector(target) - Vector(location)
    plane.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    mat_name = f"{name}Mat"
    if mat_name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[mat_name])
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*color, 1.0)
    emit.inputs["Strength"].default_value = emission
    mat.node_tree.links.new(emit.outputs["Emission"], out.inputs["Surface"])
    plane.data.materials.clear()
    plane.data.materials.append(mat)
    # Reflections/transmission only: lights the clear PET/water body without
    # diffusely bleaching the opaque cream label (that was the lamp washout).
    plane.visible_camera = False
    plane.visible_shadow = False
    plane.visible_diffuse = False
    plane.visible_glossy = True
    plane.visible_transmission = True
    if hasattr(plane, "visible_volume_scatter"):
        plane.visible_volume_scatter = True
    return plane


def product_shot_lights(prefix="Edit"):
    """
    Product-photo softbox rig.
    Tall side softboxes (no shadow, not in camera) paint the ice-cyan body fill.
    Front key stays modest so the opaque label does not wash out.
    Nothing hot sits on the camera axis behind the bottle (that is the lamp washout).
    """
    names = []
    # Front key/fill — only these should diffusely light the opaque label.
    names.append(add_area_light(
        f"{prefix}Key", (-0.16, -0.48, 0.12), 1.45, 0.42, (1.0, 0.98, 0.95), target=(0, 0, 0.10)
    ).name)
    names.append(add_area_light(
        f"{prefix}Fill", (0.22, -0.42, 0.05), 0.75, 0.60, (0.78, 0.88, 1.0), target=(0, 0, 0.05)
    ).name)
    # Tall side softboxes — glossy/transmission only; cylinder-lens into cyan body fill.
    # Softboxes a bit cooler/dimmer so the blue PET tint reads (not milky-white).
    names.append(add_emissive_softbox(
        f"{prefix}BoxL", (-0.18, -0.06, 0.07), 1.10, 1.40, 12.0, (0.65, 0.85, 1.0)
    ).name)
    names.append(add_emissive_softbox(
        f"{prefix}BoxR", (0.18, -0.06, 0.07), 1.10, 1.40, 10.0, (0.65, 0.85, 1.0)
    ).name)
    names.append(add_emissive_softbox(
        f"{prefix}BoxF", (0.0, -0.22, -0.04), 1.0, 0.6, 4.0, (0.55, 0.78, 1.0),
        target=(0, 0, 0.04)
    ).name)
    names.append(add_area_light(
        f"{prefix}Cap", (-0.06, -0.18, 0.28), 0.08, 0.10, (1.0, 0.99, 0.97), target=(0, 0, 0.195)
    ).name)
    names.append(add_area_light(
        f"{prefix}Kick", (0.0, -0.24, -0.08), 1.1, 0.85, (0.6, 0.78, 0.95), target=(0, 0, 0.03)
    ).name)
    return names


def setup_scene_for_editing(scene):
    """Default the .blend to the product-shot look (black studio, front key)."""
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    if "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.05

    black_studio_world(scene, "Studio")
    add_black_backdrop()
    product_shot_lights("Edit")


def setup_viewport_to_show_textures():
    """Solid+Material color hides image textures (blank label band). Prefer Material Preview."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type != "VIEW_3D":
                    continue
                space.shading.type = "MATERIAL"
                # Use the dark studio scene world so the bottle matches the reference look.
                if hasattr(space.shading, "use_scene_lights"):
                    space.shading.use_scene_lights = True
                if hasattr(space.shading, "use_scene_world"):
                    space.shading.use_scene_world = True
                if hasattr(space.shading, "color_type"):
                    space.shading.color_type = "TEXTURE"


def assign_materials(bottle, cap, water, label, droplets, bubbles):
    plastic, plastic_bsdf, _ = new_principled("BottlePlastic")
    # Blue-tinted PET like the artifact (cool cyan cast, not colorless).
    set_input(plastic_bsdf, ["Base Color"], (0.32, 0.62, 0.88, 1))
    set_input(plastic_bsdf, ["Roughness"], 0.028)
    set_input(plastic_bsdf, ["IOR"], 1.52)
    set_input(plastic_bsdf, ["Transmission Weight", "Transmission"], 1.0)
    set_input(plastic_bsdf, ["Specular IOR Level", "Specular"], 0.5)
    set_input(plastic_bsdf, ["Alpha"], 1.0)
    set_input(plastic_bsdf, ["Coat Weight"], 0.0)
    set_input(plastic_bsdf, ["Metallic"], 0.0)
    if plastic_bsdf.inputs.get("Thin Wall") is not None:
        plastic_bsdf.inputs["Thin Wall"].default_value = False
    configure_glass_eevee(plastic, WALL_THICK)
    configure_viewport_color(plastic, (0.4, 0.7, 0.9, 0.22))
    bottle.data.materials.append(plastic)

    cap_mat, cap_bsdf, _ = new_principled("CapPlastic")
    set_input(cap_bsdf, ["Base Color"], CAP_BLUE)
    set_input(cap_bsdf, ["Roughness"], 0.88)
    set_input(cap_bsdf, ["IOR"], 1.45)
    set_input(cap_bsdf, ["Metallic"], 0.0)
    set_input(cap_bsdf, ["Transmission Weight", "Transmission"], 0.0)
    set_input(cap_bsdf, ["Specular IOR Level", "Specular"], 0.04)
    set_input(cap_bsdf, ["Coat Weight"], 0.0)
    configure_opaque_eevee(cap_mat)
    configure_viewport_color(cap_mat, (*CAP_BLUE[:3], 1.0))
    cap.data.materials.append(cap_mat)
    cap.color = (*CAP_BLUE[:3], 1.0)

    water_mat, water_bsdf, water_out = new_principled("Water")
    # Water carries the same cool blue cast as the PET shell.
    set_input(water_bsdf, ["Base Color"], (0.55, 0.82, 0.95, 1))
    set_input(water_bsdf, ["Roughness"], 0.01)
    set_input(water_bsdf, ["IOR"], 1.333)
    set_input(water_bsdf, ["Transmission Weight", "Transmission"], 1.0)
    set_input(water_bsdf, ["Specular IOR Level", "Specular"], 0.45)
    set_input(water_bsdf, ["Alpha"], 1.0)
    nt = water_mat.node_tree
    absorb = nt.nodes.new("ShaderNodeVolumeAbsorption")
    absorb.inputs["Color"].default_value = (0.18, 0.48, 0.82, 1)
    absorb.inputs["Density"].default_value = 9.0
    absorb.location = (-80, -280)
    nt.links.new(absorb.outputs["Volume"], water_out.inputs["Volume"])
    configure_glass_eevee(water_mat, 0.03)
    configure_viewport_color(water_mat, (0.35, 0.65, 0.88, 0.4))
    water.data.materials.append(water_mat)

    drop_mat, drop_bsdf, _ = new_principled("Droplet")
    set_input(drop_bsdf, ["Base Color"], (0.7, 0.88, 1.0, 1))
    set_input(drop_bsdf, ["Roughness"], 0.06)
    set_input(drop_bsdf, ["IOR"], 1.333)
    set_input(drop_bsdf, ["Transmission Weight", "Transmission"], 1.0)
    set_input(drop_bsdf, ["Specular IOR Level", "Specular"], 0.4)
    configure_glass_eevee(drop_mat, 0.001)
    configure_viewport_color(drop_mat, (0.8, 0.92, 1.0, 0.35))
    droplets.data.materials.append(drop_mat)
    bubbles.data.materials.append(drop_mat)

    # Opaque wrap: photo on the outside, dull cream on the inside so looking through
    # the water shows the back of the label (as in the product shot) — not a white lamp.
    label_mat = bpy.data.materials.new("Label")
    label_mat.use_nodes = True
    nodes = label_mat.node_tree.nodes
    links = label_mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    front_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    front_bsdf.name = "LabelFront"
    front_bsdf.location = (200, 120)
    set_input(front_bsdf, ["Roughness"], 0.62)
    set_input(front_bsdf, ["Specular IOR Level", "Specular"], 0.06)
    set_input(front_bsdf, ["Transmission Weight", "Transmission"], 0.0)
    set_input(front_bsdf, ["Alpha"], 1.0)
    set_input(front_bsdf, ["Coat Weight"], 0.0)
    set_input(front_bsdf, ["Metallic"], 0.0)
    back_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    back_bsdf.name = "LabelBack"
    back_bsdf.location = (200, -200)
    # Dark matte paper back — avoids a pale lamp when side light wraps inside.
    set_input(back_bsdf, ["Base Color"], (0.28, 0.27, 0.24, 1))
    set_input(back_bsdf, ["Roughness"], 0.95)
    set_input(back_bsdf, ["Specular IOR Level", "Specular"], 0.0)
    set_input(back_bsdf, ["Transmission Weight", "Transmission"], 0.0)
    set_input(back_bsdf, ["Metallic"], 0.0)
    if "label.png" in bpy.data.images:
        bpy.data.images.remove(bpy.data.images["label.png"])
    image = bpy.data.images.load(str(LABEL_PATH))
    image.pack()
    image.reload()
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Cubic"
    tex.extension = "CLIP"
    tex.location = (-420, 160)
    # Pull cream down slightly so studio key doesn't bleach the wrap to lamp-white.
    hsv = nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = 0.82
    hsv.inputs["Saturation"].default_value = 1.1
    hsv.location = (-120, 140)
    links.new(tex.outputs["Color"], hsv.inputs["Color"])
    links.new(hsv.outputs["Color"], front_bsdf.inputs["Base Color"])
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-40, -40)
    mix = nodes.new("ShaderNodeMixShader")
    mix.location = (420, 0)
    links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
    links.new(front_bsdf.outputs["BSDF"], mix.inputs[1])
    links.new(back_bsdf.outputs["BSDF"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    configure_opaque_eevee(label_mat)
    configure_viewport_color(label_mat, (0.55, 0.62, 0.78, 1.0))
    label.data.materials.append(label_mat)
    label.color = (0.55, 0.62, 0.78, 1.0)


def tris(obj):
    mesh = obj.data
    count = 0
    for poly in mesh.polygons:
        count += max(0, len(poly.vertices) - 2)
    return count


def prepare_preview_rig():
    """Install the Cycles product-shot rig into the .blend (rendered in a second Blender pass)."""
    scene = bpy.context.scene
    black_studio_world(scene, "PreviewStudio")
    if "Backdrop" not in bpy.data.objects:
        add_black_backdrop()

    # Drop prior Prev* lights/softboxes first (name prefix must NOT match ShotCamera).
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Prev"):
            bpy.data.objects.remove(obj, do_unlink=True)
    product_shot_lights("Prev")

    # ShotCamera — deliberately not prefixed "Prev" (that prefix is cleared above).
    if "ShotCamera" in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects["ShotCamera"], do_unlink=True)
    if "ShotCamera" in bpy.data.cameras:
        bpy.data.cameras.remove(bpy.data.cameras["ShotCamera"])
    cam_data = bpy.data.cameras.new("ShotCamera")
    cam_data.type = "PERSP"
    cam_data.lens = 90
    camera = bpy.data.objects.new("ShotCamera", cam_data)
    bpy.context.scene.collection.objects.link(camera)
    camera.location = (0.04, -0.55, 0.100)
    direction = Vector((0.0, 0.0, 0.100)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera


def render_saved_preview():
    """
    Second Blender pass: open the saved .blend and render the product shot.
    In-session renders during the build miss emissive softbox lighting (body goes black).
    """
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT" or "Box" in obj.name:
            obj.hide_render = True
    for obj in list(bpy.data.objects):
        if obj.name.startswith("Prev") or obj.name in ("ShotCamera", "Backdrop"):
            obj.hide_render = False
    for obj in bpy.data.objects:
        if obj.name.startswith("PrevBox"):
            obj.visible_diffuse = False
            obj.visible_glossy = True
            obj.visible_transmission = True
            obj.visible_camera = False
            obj.visible_shadow = False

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
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.1
    scene.render.filepath = str(PREVIEW_PATH)
    scene.render.image_settings.file_format = "PNG"
    # Avoid Blender 5 empty compositor group producing a stale/black plate.
    if getattr(scene, "compositing_node_group", None) is not None:
        scene.compositing_node_group = None
    try:
        scene.use_nodes = False
    except Exception:
        pass
    bpy.ops.render.render(write_still=True)
    print(f"preview {PREVIEW_PATH}")


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    collection = bpy.data.collections.new("WaterBottle")
    scene.collection.children.link(collection)
    setup_scene_for_editing(scene)

    draw_label(LABEL_PATH)
    bottle = build_bottle()
    # Cap stays a separate mesh so it can unscrew / be moved independently of Bottle.
    cap = build_cap()
    water = build_water()
    label = build_label()
    droplets = build_droplets()
    bubbles = build_bubbles()
    assign_materials(bottle, cap, water, label, droplets, bubbles)

    root = bpy.data.objects.new("WaterBottle", None)
    link_object(root)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.03
    root["units"] = "meters"
    root["label_faces"] = "-Y in Blender, forward in Godot"
    root["cap"] = "separate Cap mesh; blue opaque plastic"
    for obj in (bottle, cap, water, label, droplets, bubbles):
        obj.parent = root

    print("triangles:")
    total = 0
    for obj in (bottle, cap, water, label, droplets, bubbles):
        count = tris(obj)
        total += count
        print(f"  {obj.name:10} {count}")
    print(f"  {'total':10} {total}")

    ROOT.mkdir(parents=True, exist_ok=True)
    # Game export first (meshes only; no lights / softboxes / backdrop).
    hide_for_export = []
    for obj in bpy.data.objects:
        if obj.type == "LIGHT" or any(k in obj.name for k in ("Backdrop", "BoxL", "BoxR", "BoxF")):
            hide_for_export.append(obj)
            obj.hide_render = True
            obj.hide_viewport = True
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
        use_visible=True,
    )
    print(f"wrote {GLB_PATH}")
    for obj in hide_for_export:
        obj.hide_render = False
        obj.hide_viewport = False

    # Install the product-shot rig into the .blend (edit lights stay for Material Preview).
    prepare_preview_rig()
    # Leave the file open with edit lights visible; preview pass hides them at render time.
    for obj in bpy.data.objects:
        if obj.name.startswith("Prev"):
            obj.hide_viewport = True
            obj.hide_render = True
        elif obj.name.startswith("Edit"):
            obj.hide_viewport = False
            obj.hide_render = False

    setup_viewport_to_show_textures()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    print(f"wrote {BLEND_PATH}")

    if os.environ.get("WOE_RENDER_PREVIEW") == "1":
        # Separate tiny script — calling render from make_water_bottle.py itself
        # was producing a crushed-dark plate even with softboxes unhidden.
        preview_script = Path(__file__).resolve().parent / "render_preview_pass.py"
        cmd = [bpy.app.binary_path, "--background", str(BLEND_PATH), "--python", str(preview_script)]
        print("preview pass:", " ".join(cmd))
        subprocess.check_call(cmd)
    elif PREVIEW_PATH.exists():
        PREVIEW_PATH.unlink()
        print(f"removed {PREVIEW_PATH} (set WOE_RENDER_PREVIEW=1 to regenerate)")


if __name__ == "__main__":
    main()
