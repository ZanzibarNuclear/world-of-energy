# WoE Godot prototype plan

Thin vertical-slice plan for porting **World of Energy (WoE)** into this Godot repo. Live beta (web): [fun.atomicambitions.com](https://fun.atomicambitions.com). Reference/web code lives in `~/projects/atomic-ambitions/atomic-adventures` (read-only scope cues only). This document is planning only — no engine scaffolding yet.

**Repo reality (as of this plan):** `main` has README + `assets/models/water-bottle/` (`.blend`, `.glb`, textures, helper scripts). No `project.godot` yet. Engine choice in README is **Godot**. A Bevy trial exists only on branch `setup/bevy` (`woe-engine/`) and is out of prototype scope.

---

## 1. Goals / non-goals

### Goals

- Prove a **thin vertical slice** in Godot: one playable scene, player move/look, one interaction, one imported 3D model authored on thorium.
- Establish **machine roles**, **git handoff**, and an **asset contract** so Blender work and Godot work can proceed in parallel without fighting.
- Keep the first Godot project **small and reviewable** — enough to decide tooling, scale, and import flow before any broader port.

### Non-goals

- Full port of the web beta (maps, story DB, persistence, multi-location world, UI chrome).
- Matching web art/parity or reimplementing the Vue map engine.
- Shipping builds, multiplayer, save system, or content pipeline beyond one model + one scene.
- Expanding the Bevy trial; Godot is the chosen engine for this port.

---

## 2. Machine roles and handoff via git

| Machine | Role | Typical work |
| --- | --- | --- |
| **thorium** (macOS) | Blender / 3D | Author `.blend`, export glTF (`.glb`), textures, short asset notes; commit under `assets/` |
| **uranium** (Omarchy/Linux) | Godot editor + gameplay prototype | Create/maintain Godot project, scenes, player controller, import models, interaction scripts |

**Handoff**

1. thorium pushes asset commits (prefer feature branches → PR into `main`, or short-lived asset branches).
2. uranium pulls `main` (or the asset branch), imports/updates the `.glb` in Godot, implements slice gameplay.
3. Avoid editing the same binary on both machines in one PR; prefer **assets first, then Godot consume**.
4. Source of truth for shared art: `assets/` (engine-agnostic). Godot-only files live in the Godot project root (proposed below).

---

## 3. Proposed repo layout

Keep existing `assets/` as the shared art tree. Add a Godot project at repo root (or a single subfolder if uranium prefers isolation — default below is a clear subfolder so root stays tidy next to `assets/` and `doc/`).

```text
world-of-energy/
├── README.md
├── doc/                      # plans and short working notes (this file)
├── assets/                   # engine-agnostic art (already present)
│   └── models/
│       └── <kebab-name>/     # e.g. water-bottle/
│           ├── <name>.blend  # source
│           ├── <name>.glb    # export for Godot
│           ├── textures/     # if not fully embedded
│           └── preview.png   # optional
└── godot/                    # Godot 4.x project root (to create on uranium)
    ├── project.godot
    ├── scenes/
    ├── scripts/
    └── imported or res:// refs into ../assets as decided on first import
```

**Naming**

- Folders and files: `kebab-case` (matches `water-bottle`).
- One model per folder under `assets/models/<name>/`.
- Godot scenes/scripts: `snake_case` or Godot defaults; keep names short and descriptive (`player.tscn`, `slice_room.tscn`).

**Note:** If uranium finds root-level `project.godot` simpler for Godot’s file dialogs, that is an acceptable alternative — pick one layout on first Godot commit and stick to it.

---

## 4. Asset contract

| Topic | Contract |
| --- | --- |
| Format | Prefer **glTF 2.0 binary (`.glb`)** for Godot import. Keep `.blend` as editable source in the same folder. |
| Units / scale | Author in **meters**; 1 Blender unit = 1 meter. Apply scale before export. Document any intentional oversized props. |
| Up / forward | Y-up, −Z forward (glTF / Godot-friendly). Apply rotation before export when needed. |
| Naming | Mesh/material/object names: clear, stable, `PascalCase` or `snake_case`; avoid Blender defaults like `Cube.001` in final exports. |
| Textures | Prefer embedded in `.glb` for the prototype; if external, keep under `textures/` next to the model and reference relatively. |
| Origin | Model origin at a sensible ground/contact point for placement in Godot. |

### Blender → Godot export checklist

1. Apply transforms (location/rotation/scale) on exportables.
2. Confirm real-world scale (meters); quick sanity check vs a 1.8 m reference if needed.
3. Clean unused materials/slots; name materials intentionally.
4. Export **glTF 2.0** → `.glb` (mesh + materials; include animations only if needed later).
5. Drop/update `.glb` beside `.blend` under `assets/models/<name>/`.
6. Optional: refresh `preview.png`.
7. Commit blend + glb (+ textures) together when both changed.

Existing first asset: `assets/models/water-bottle/water-bottle.glb` — default candidate for the slice import.

---

## 5. Vertical slice definition

**One scene, four proofs:**

1. **Scene** — A minimal 3D space (floor + light + camera rig) that runs in the Godot editor and as a local playtest.
2. **Player move/look** — WASD (or equivalent) move + mouse look (or gamepad stick); no full character controller polish required.
3. **One interaction** — e.g. approach the bottle and press interact to pick up / examine / trigger a simple signal or UI label.
4. **One imported model from thorium** — Place `water-bottle.glb` (or a successor export from thorium) in the scene via Godot’s glTF import.

Out of slice: story, inventory systems, map streaming, web content sync, audio design pass, VFX beyond what’s free with the import.

---

## 6. Godot version / assumptions

- **Repo does not pin a Godot version yet** (no `project.godot` on `main`).
- **Recommend Godot 4.x** current stable on uranium; record the exact minor version in `README.md` or `doc/` when the project is created (e.g. 4.3 / 4.4 / 4.5).
- GDScript first for the prototype; GDExtension / godot-rust only if a later need appears (README already notes the option).
- Assume Forward+ or Mobile renderer is fine for a single indoor/outdoor prop scene — pick default and revisit only if import/lighting breaks.

---

## 7. Milestone checklist and “done” criteria

- [ ] Agree Godot project path (`godot/` vs repo root) and create `project.godot` on uranium; pin version in docs/README.
- [ ] thorium: confirm `water-bottle` export meets asset contract (or re-export once).
- [ ] uranium: import `.glb`, place in slice scene with lighting that reads the materials.
- [ ] Player can move and look in the scene.
- [ ] One interactable wired to the bottle (input → visible result).
- [ ] Short run instructions in README (open project, F5/play scene).
- [ ] PR(s) merged or ready: assets (if any) + Godot slice.

**Done means:** A new contributor on uranium can pull `main`, open the Godot project, press Play, walk up to the imported bottle, and trigger the interaction — without touching Blender.

---

## 8. Open questions

1. Godot project at `godot/` vs repository root?
2. Exact Godot 4.x minor to standardize on uranium (and whether thorium installs the same editor build for import checks)?
3. Interaction flavor for the bottle: examine text, pick-up, or simple animation/signal only?
4. Should `.blend` stay in git long-term, or move large sources to LFS / external art storage after the prototype?
5. Input: keyboard+mouse only for slice, or also gamepad?
6. Beta URL naming: README uses `fun.atomicambitions.com`; confirm canonical public URL for docs links.
7. How much of web vertical-slice fantasy (Part I location/mood) should the Godot room echo vs staying abstract greybox + prop?
