"""Shared Godot GLB export: embed textures as Basis Universal (KTX2).

Blender 5.3 glTF UI/API (confirmed on thorium):

  File → Export → glTF 2.0 → Data → Images
    • Create Compressed Images = ON
    • Compressed Images Type = KTX2   (KTX2 with BasisU supercompression)
    • Compressed Images Fallback = OFF

  Python flags:
    export_image_add_compressed_images=True
    export_compressed_images_type="KTX2"
    export_compressed_images_fallback=False

Blender 5.3's Images enum no longer offers a primary ``KTX2`` format
(``AUTO`` / ``JPEG`` / ``WEBP`` / ``NONE`` only), so the exporter still
keeps a PNG/JPEG core ``source`` alongside ``KHR_texture_basisu``.
This helper post-processes the GLB so textures are Basis-only
(``KHR_texture_basisu`` required, no PNG/JPEG image payloads) — what Godot
needs to avoid unpacking everything on import.

Studio lookdev (Backdrop / softboxes / cameras / lights) is excluded from
the GLB; it may remain in the ``.blend``.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

import bpy

# Name fragments that mark lookdev-only objects (keep in .blend, omit from GLB).
STUDIO_NAME_KEYS = (
    "Backdrop",
    "BoxL",
    "BoxR",
    "BoxF",
    "EditBox",
    "PrevBox",
    "ShotCamera",
    "PreviewCamera",
    "EditKey",
    "EditFill",
    "EditCap",
    "EditKick",
    "PrevKey",
    "PrevFill",
    "PrevCap",
    "PrevKick",
    "BackdropFloor",
)


def is_studio_object(obj) -> bool:
    if obj.type in {"LIGHT", "CAMERA"}:
        return True
    return any(key in obj.name for key in STUDIO_NAME_KEYS)


def hide_studio_for_export():
    """Hide lookdev objects; returns list of (obj, hide_viewport, hide_render)."""
    saved = []
    for obj in bpy.data.objects:
        if not is_studio_object(obj):
            continue
        saved.append((obj, obj.hide_viewport, obj.hide_render))
        obj.hide_viewport = True
        obj.hide_render = True
    return saved


def restore_studio(saved):
    for obj, hide_v, hide_r in saved:
        obj.hide_viewport = hide_v
        obj.hide_render = hide_r


def _pad4(n: int) -> int:
    return (4 - (n % 4)) % 4


def glb_embed_basis_only(path: Path) -> dict:
    """Rewrite a GLB so textures use required KHR_texture_basisu only.

    Drops non-KTX2 images and packs a tight BIN chunk (no orphan PNG bytes).
    Returns a small summary dict for logging.
    """
    path = Path(path)
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"not a GLB: {path}")
    off = 12
    json_len, json_type = struct.unpack_from("<I4s", data, off)
    off += 8
    if json_type != b"JSON":
        raise ValueError("missing JSON chunk")
    root = json.loads(data[off : off + json_len])
    off += json_len
    bin_len, bin_type = struct.unpack_from("<I4s", data, off)
    off += 8
    if bin_type != b"BIN\x00":
        raise ValueError("missing BIN chunk")
    old_bin = data[off : off + bin_len]

    images = root.get("images") or []
    textures = root.get("textures") or []
    buffer_views = root.get("bufferViews") or []
    accessors = root.get("accessors") or []

    # Collect KTX2 image bytes we must keep.
    keep_image_old_idx = []
    ktx_bytes = []
    for i, image in enumerate(images):
        if image.get("mimeType") != "image/ktx2":
            continue
        bv_i = image.get("bufferView")
        if bv_i is None:
            raise ValueError(f"KTX2 image {i} missing bufferView")
        bv = buffer_views[bv_i]
        start = bv.get("byteOffset", 0)
        end = start + bv["byteLength"]
        keep_image_old_idx.append(i)
        ktx_bytes.append(old_bin[start:end])

    if images and not keep_image_old_idx:
        raise ValueError(
            f"{path}: no image/ktx2 payloads — export with "
            "export_image_add_compressed_images=True and "
            "export_compressed_images_type='KTX2'"
        )

    old_image_to_new = {old: new for new, old in enumerate(keep_image_old_idx)}

    # Rebuild binary: non-image bufferViews first (mesh/etc.), then KTX2 images.
    new_bin = bytearray()
    new_buffer_views = []
    old_bv_to_new = {}

    image_bv_indices = {
        images[i]["bufferView"] for i in keep_image_old_idx if "bufferView" in images[i]
    }
    # Also drop bufferViews that only served non-KTX2 images.
    all_image_bvs = {
        im["bufferView"] for im in images if "bufferView" in im
    }
    drop_bvs = all_image_bvs - image_bv_indices

    for old_i, bv in enumerate(buffer_views):
        if old_i in drop_bvs:
            continue
        if old_i in image_bv_indices:
            continue  # append images after mesh data
        start = bv.get("byteOffset", 0)
        chunk = old_bin[start : start + bv["byteLength"]]
        pad = _pad4(len(new_bin))
        new_bin.extend(b"\x00" * pad)
        new_bv = dict(bv)
        new_bv["byteOffset"] = len(new_bin)
        new_bv["buffer"] = 0
        new_buffer_views.append(new_bv)
        old_bv_to_new[old_i] = len(new_buffer_views) - 1
        new_bin.extend(chunk)

    new_images = []
    for old_i, payload in zip(keep_image_old_idx, ktx_bytes):
        pad = _pad4(len(new_bin))
        new_bin.extend(b"\x00" * pad)
        new_bv = {
            "buffer": 0,
            "byteOffset": len(new_bin),
            "byteLength": len(payload),
        }
        new_buffer_views.append(new_bv)
        new_bin.extend(payload)
        old_im = images[old_i]
        new_images.append(
            {
                "mimeType": "image/ktx2",
                "bufferView": len(new_buffer_views) - 1,
                **({"name": old_im["name"]} if "name" in old_im else {}),
            }
        )

    for acc in accessors:
        bv_i = acc.get("bufferView")
        if bv_i is not None:
            if bv_i not in old_bv_to_new:
                raise ValueError(f"accessor references dropped bufferView {bv_i}")
            acc["bufferView"] = old_bv_to_new[bv_i]

    # Sparse accessors, if any.
    for acc in accessors:
        sparse = acc.get("sparse")
        if not sparse:
            continue
        for key in ("indices", "values"):
            block = sparse.get(key)
            if not block:
                continue
            bv_i = block.get("bufferView")
            if bv_i is not None:
                block["bufferView"] = old_bv_to_new[bv_i]

    new_textures = []
    for tex in textures:
        exts = dict(tex.get("extensions") or {})
        basis = exts.get("KHR_texture_basisu")
        if basis and "source" in basis:
            src = basis["source"]
            if src not in old_image_to_new:
                raise ValueError(f"texture basis source {src} not in kept KTX2 images")
            new_src = old_image_to_new[src]
        elif "source" in tex and tex["source"] in old_image_to_new:
            new_src = old_image_to_new[tex["source"]]
        else:
            # Texture without Basis — keep only if its source was already KTX2.
            src = tex.get("source")
            if src not in old_image_to_new:
                raise ValueError(
                    f"texture lacks KHR_texture_basisu and source {src} is not KTX2"
                )
            new_src = old_image_to_new[src]
        new_tex = {k: v for k, v in tex.items() if k not in ("source", "extensions")}
        new_tex["extensions"] = {
            "KHR_texture_basisu": {"source": new_src},
            **{k: v for k, v in exts.items() if k != "KHR_texture_basisu"},
        }
        new_textures.append(new_tex)

    root["images"] = new_images
    root["textures"] = new_textures
    root["bufferViews"] = new_buffer_views
    if "buffers" in root and root["buffers"]:
        root["buffers"] = [{"byteLength": len(new_bin)}]

    used = set(root.get("extensionsUsed") or [])
    required = set(root.get("extensionsRequired") or [])
    if new_images:
        used.add("KHR_texture_basisu")
        required.add("KHR_texture_basisu")
    else:
        used.discard("KHR_texture_basisu")
        required.discard("KHR_texture_basisu")
    root["extensionsUsed"] = sorted(used) if used else None
    root["extensionsRequired"] = sorted(required) if required else None
    if root["extensionsUsed"] is None:
        root.pop("extensionsUsed", None)
    if root["extensionsRequired"] is None:
        root.pop("extensionsRequired", None)

    new_json = json.dumps(root, separators=(",", ":")).encode("utf-8")
    new_json += b" " * _pad4(len(new_json))
    new_bin.extend(b"\x00" * _pad4(len(new_bin)))

    out = bytearray()
    out += struct.pack("<4sII", b"glTF", 2, 0)
    out += struct.pack("<I4s", len(new_json), b"JSON")
    out += new_json
    out += struct.pack("<I4s", len(new_bin), b"BIN\x00")
    out += new_bin
    struct.pack_into("<I", out, 8, len(out))
    path.write_bytes(out)

    return {
        "path": str(path),
        "bytes": len(out),
        "ktx2_images": len(new_images),
        "extensionsRequired": root.get("extensionsRequired"),
    }


def _prepare_gltf_texture_links():
    """Make textured Principled graphs glTF-gatherable, then restore after export.

    Blender 5.3 skips some graphs that are fine for lookdev:
      • Hue/Sat (or similar) between Image Texture and Base Color
      • Mix Shader / dual-BSDF setups (water-bottle label front/back)

    We temporarily direct-link textures into a Principled that feeds Material
    Output, and stash enough to restore the editable graph afterward.
    """
    stashed = []
    for mat in bpy.data.materials:
        nt = mat.node_tree
        if nt is None:
            continue
        links = nt.links
        output = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if output is None:
            continue
        surface = output.inputs.get("Surface")
        if surface is None or not surface.is_linked:
            continue

        # Find a TEX_IMAGE in this tree.
        tex_nodes = [n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image is not None]
        if not tex_nodes:
            continue
        tex = tex_nodes[0]

        # Prefer a Principled that already consumes this texture upstream.
        principled = None
        for node in nt.nodes:
            if node.type != "BSDF_PRINCIPLED":
                continue
            base = node.inputs.get("Base Color")
            if base is None:
                continue
            # Walk from base color input.
            if base.is_linked:
                walk = base.links[0].from_node
                seen = set()
                while walk is not None and walk.name not in seen:
                    seen.add(walk.name)
                    if walk == tex or walk.type == "TEX_IMAGE":
                        principled = node
                        break
                    nxt = None
                    for inp in walk.inputs:
                        if inp.is_linked and inp.type == "RGBA":
                            nxt = inp.links[0].from_node
                            break
                    walk = nxt
            if principled is not None:
                break
        if principled is None:
            principled = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if principled is None:
            continue

        base = principled.inputs["Base Color"]
        # Stash surface link.
        surf_link = surface.links[0]
        stashed.append(
            (
                "surface",
                links,
                surf_link.from_socket,
                surface,
            )
        )
        links.remove(surf_link)
        links.new(principled.outputs["BSDF"], surface)

        # Stash / replace Base Color link with direct TEX_IMAGE.
        if base.is_linked:
            base_link = base.links[0]
            stashed.append(
                (
                    "base",
                    links,
                    base_link.from_socket,
                    base,
                )
            )
            links.remove(base_link)
        else:
            stashed.append(("base_empty", links, None, base))
        links.new(tex.outputs["Color"], base)

    return stashed


def _restore_gltf_texture_links(stashed):
    # Restore in reverse so surface/base come back cleanly.
    for item in reversed(stashed):
        kind = item[0]
        if kind == "base_empty":
            _, links, _, base = item
            for link in list(base.links):
                links.remove(link)
            continue
        _, links, from_socket, to_socket = item
        for link in list(to_socket.links):
            links.remove(link)
        links.new(from_socket, to_socket)


def export_glb_basis(filepath: str | Path, *, use_visible: bool = True) -> dict:
    """Export the current scene to a Basis-Universal-embedded GLB."""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    saved = hide_studio_for_export()
    tex_stash = _prepare_gltf_texture_links()
    try:
        bpy.ops.export_scene.gltf(
            filepath=str(filepath),
            export_format="GLB",
            export_apply=True,
            export_yup=True,
            export_materials="EXPORT",
            export_cameras=False,
            export_lights=False,
            export_texcoords=True,
            export_normals=True,
            use_visible=use_visible,
            # Blender 5.3: Create Compressed Images → KTX2 (BasisU)
            export_image_add_compressed_images=True,
            export_compressed_images_type="KTX2",
            export_compressed_images_fallback=False,
        )
    finally:
        _restore_gltf_texture_links(tex_stash)
        restore_studio(saved)

    summary = glb_embed_basis_only(filepath)
    print(
        f"basis-glb {filepath}  {summary['bytes']} bytes  "
        f"ktx2={summary['ktx2_images']}  required={summary.get('extensionsRequired')}"
    )
    return summary
