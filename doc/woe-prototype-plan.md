# WoE Godot prototype plan

Thin vertical-slice plan for porting **World of Energy (WoE)** into this Godot repo. Live beta (web): [fun.atomicambitions.com](https://fun.atomicambitions.com). Reference/web code lives in `~/projects/atomic-ambitions/atomic-adventures` (read-only scope cues only).

**Repo reality (as of this plan):** Engine choice in README is **Godot**. `main` already has:

- `assets/models/water-bottle/` — `.blend`, `.glb`, textures, helper scripts (first thorium model)
- `godot/woe-prototype/project.godot` — empty Godot **4.7** project (“WoE Prototype”, Forward Plus, Jolt Physics); no gameplay scenes yet
- `woe-engine/` — Bevy 0.20.1 trial merged via PR #2 (also historically on `setup/bevy`); **out of prototype scope** — do not expand it for this slice

This plan’s PR adds `doc/` only. Gameplay work lands later on uranium against `godot/woe-prototype/`.

---

## 1. Goals / non-goals

### Goals

- Prove a **thin vertical slice** in Godot: one playable scene, player move/look, one interaction, one imported 3D model authored on thorium.
- Keep **machine roles**, **git handoff**, and an **asset contract** so Blender work and Godot work can proceed in parallel without fighting.
- Grow the existing `godot/woe-prototype` project into a **small, reviewable** playable slice — enough to lock tooling, scale, and import flow before any broader port.

### Non-goals

- Full port of the web beta (maps, story DB, persistence, multi-location world, UI chrome).
- Matching web art/parity or reimplementing the Vue map engine.
- Shipping builds, multiplayer, save system, or content pipeline beyond one model + one scene.
- Expanding or integrating `woe-engine/` (Bevy); Godot is the chosen engine for this port.

---

## 2. Machine roles and handoff via git

| Machine | Role | Typical work |
| --- | --- | --- |
| **thorium** (macOS) | Blender / 3D | Author `.blend`, export glTF (`.glb`), textures, short asset notes; commit under `assets/` |
| **uranium** (Omarchy/Linux) | Godot editor + gameplay prototype | Extend `godot/woe-prototype/`: scenes, player controller, import models, interaction scripts |

**Handoff**

1. thorium pushes asset commits (prefer feature branches → PR into `main`, or short-lived asset branches).
2. uranium pulls `main` (or the asset branch), imports/updates the `.glb` in Godot, implements slice gameplay.
3. Avoid editing the same binary on both machines in one PR; prefer **assets first, then Godot consume**.
4. Source of truth for shared art: `assets/` (engine-agnostic). Godot-only files live under `godot/woe-prototype/`.

---

## 3. Repo layout

Layout on `main` (plus `doc/` from this plan):

```text
world-of-energy/
├── README.md
├── doc/                         # plans and short working notes (this file)
├── assets/                      # engine-agnostic art
│   └── models/
│       └── <kebab-name>/        # e.g. water-bottle/
│           ├── <name>.blend     # source
│           ├── <name>.glb       # export for Godot
│           ├── textures/        # if not fully embedded
│           └── preview.png      # optional
├── godot/
│   └── woe-prototype/           # Godot 4.7 project (exists; extend here)
│       ├── project.godot
│       ├── scenes/              # to add
│       └── scripts/             # to add
└── woe-engine/                  # Bevy trial on main — not used by the Godot slice
```

**Naming**

- Folders and files: `kebab-case` (matches `water-bottle`).
- One model per folder under `assets/models/<name>/`.
- Godot scenes/scripts: `snake_case` or Godot defaults; keep names short and descriptive (`player.tscn`, `slice_room.tscn`).

**Resolved:** Project path is `godot/woe-prototype/` (not repo root). Open that folder in the Godot editor on uranium.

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

**One scene, four proofs** (all inside `godot/woe-prototype/`):

1. **Scene** — A minimal 3D space (floor + light + camera rig) that runs in the Godot editor and as a local playtest.
2. **Player move/look** — WASD (or equivalent) move + mouse look (or gamepad stick); no full character controller polish required.
3. **One interaction** — e.g. approach the bottle and press interact to pick up / examine / trigger a simple signal or UI label.
4. **One imported model from thorium** — Place `water-bottle.glb` (or a successor export from thorium) in the scene via Godot’s glTF import.

Out of slice: story, inventory systems, map streaming, web content sync, audio design pass, VFX beyond what’s free with the import, and any Bevy/`woe-engine` work.

---

## 6. Godot version / assumptions

- **Pinned by project:** `godot/woe-prototype/project.godot` declares features **`4.7`** and **Forward Plus**; 3D physics engine is **Jolt Physics**.
- Standardize uranium (and any thorium import-check installs) on **Godot 4.7** matching that file.
- GDScript first for the prototype; GDExtension / godot-rust only if a later need appears (README already notes the option).
- Keep Forward Plus unless import/lighting forces a change; revisit Mobile only if needed for a target device.

---

## 7. Milestone checklist and “done” criteria

- [x] Godot project path settled: `godot/woe-prototype/` with `project.godot` on `main` (Godot 4.7).
- [ ] Note Godot 4.7 + open path in README (or keep this doc as the runbook pointer).
- [ ] thorium: confirm `water-bottle` export meets asset contract (or re-export once).
- [ ] uranium: add `scenes/` (+ scripts as needed); import `.glb`; place in slice scene with lighting that reads the materials.
- [ ] Player can move and look in the scene.
- [ ] One interactable wired to the bottle (input → visible result).
- [ ] Short run instructions in README (open `godot/woe-prototype`, F5/play main scene).
- [ ] PR(s) merged or ready: assets (if any) + Godot slice gameplay.

**Done means:** A new contributor on uranium can pull `main`, open `godot/woe-prototype` in Godot 4.7, press Play, walk up to the imported bottle, and trigger the interaction — without touching Blender or `woe-engine/`.

---

## 8. Open questions

1. Interaction flavor for the bottle: examine text, pick-up, or simple animation/signal only?
2. How should Godot reference shared art — copy/import `.glb` into `godot/woe-prototype/`, or link/path to `assets/models/`?
3. Should `.blend` stay in git long-term, or move large sources to LFS / external art storage after the prototype?
4. Input: keyboard+mouse only for slice, or also gamepad?
5. Beta URL naming: README uses `fun.atomicambitions.com`; confirm canonical public URL for docs links.
6. How much of web vertical-slice fantasy (Part I location/mood) should the Godot room echo vs staying abstract greybox + prop?
7. Keep `woe-engine/` on `main` as a historical trial, archive/remove later, or document “ignore for Godot work” in README?
