# Outdoor map in Godot

For the Godot 4.7 project at `godot/woe-2d`. This is only the underlying hex map and how it reveals as the avatar walks. The beta is a first version of that. Its paint can change, and a change can be an improvement. Roads, streams, fences, openings, buildings, and the legend are features on top of the map. They are not part of this decision.

Cell names such as Origin are captions for the cell the avatar is standing on. They are not the name of the map.

## Recommendation

Author the whole outdoor map once, on one hex `TileMapLayer`, and leave that layer hidden. Godot draws a cell only after `set_cell`, and a `TileMapLayer` has no per-cell hide flag, so a second `TileMapLayer` is what the player sees. When the avatar enters a cell, copy it onto the visible layer and leave it there. Neighbors that exist on the source map and have not been entered get a hint, rebuilt from wherever the avatar is standing. That hint is one fog tile: a soft, uneven mist, mysterious rather than a flat gray fill or a "?". The mist stops at the hex edges. The corners of the 84×96 rectangle stay clear, so the tile does not draw as a box over its neighbors.

`Camera2D` follows the avatar at a close zoom while they walk, the way an explorer game does. A button pulls that same camera back to every entered cell (`get_used_rect()` on the visible layer). For the first few steps the revealed area already fits in the close frame, so the two views look the same. A later story part adds cells past the current edge of the same source layer. They show up by the same walk rule.

## 1. Can Godot reveal the world as the player moves?

Yes. Godot 4.7 has no fog-of-war node. Empty coordinates are not drawn, so the dark background shows through.

`get_surrounding_cells` returns the six edge neighbors of a hex. `get_cell_source_id` on the hidden source layer is `-1` when that neighbor was never authored. On each step:

- Copy the entered cell onto the visible layer with `set_cell`, using `get_cell_source_id` and `get_cell_atlas_coords` from the source. Do not erase it later.
- Clear the previous hints. Hint only the authored neighbors of the current cell that are not entered yet.

Entered cells accumulate. The hint follows the avatar, so a neighbor hint that is no longer adjacent goes away. Which cell comes next depends on the walk, not on a fixed route.

The hint is one fog tile on the hint `TileMapLayer`. Paint a cloudy pattern inside the pointy hex and leave every pixel outside that hex transparent. Godot will not clip the texture to the hexagon for you, so the hex edge has to be in the art. A "?" is not part of the tile.

`PointLight2D` with `CanvasModulate` reveals a circle. The hint here is a neighboring cell, or the edge of one, so a light is the wrong tool.

## 2. One drawn map, or tiles added one by one?

One map, drawn in the editor, shown one cell at a time.

The hidden source layer holds every outdoor cell. The visible layer starts with the start cell and gains a copy as the avatar enters each one. That copy is the tile already painted (`source_id`, atlas coordinates, alternative), not a tile chosen on the fly.

Showing the source layer would show the whole map on the first frame. `get_used_rect()` on that layer includes cells the player has not reached. There is no per-cell hide flag: `TileData` is shared by every cell that uses the same tile, so changing it would change every forest cell at once.

## 3. Can the edge grow when the next story part begins?

Yes. A `TileMapLayer` has no fixed width. `set_cell` past the cells that exist now extends `get_used_rect`. Coordinates saved with the layer run from `-32768` to `32767`, far past this map.

Add the new cells to the same source layer, in the same hex coordinates, so `get_surrounding_cells` still sees across the old edge. The close camera does not change. The new cells stay invisible until the avatar walks up to them. The full-map button frames whatever has been entered, including the new ground once it has.

## 4. How should the camera work?

Follow the avatar. That is the usual Godot `Camera2D`: it rides with the player at a close zoom, and `position_smoothing_enabled` keeps the walk steady. Play happens in that close view.

The full map is the same camera, not a second map. A button sets `zoom` and `position` so the visible layer's used rectangle fits the screen. Compare that fit with the close zoom. Godot's `zoom` is larger when the view is closer. If the fit zoom is greater than or equal to the close zoom, the revealed cells already sit inside the close frame, so leave the camera where it is. That is why the first few steps look the same either way. Once the walked area is bigger than the close frame, the button zooms out to the entered cells and the close view stays on the avatar.

Do not aim the full map at the source layer. That rectangle includes land the player has not reached. `limit_left`, `limit_top`, `limit_right`, and `limit_bottom` can wait until a camera needs a hard edge.

## Hex TileSet in Godot 4.7

The 4.7 manual does not use the words "pointy-top" or "flat-top". These settings are the ones in the class reference. Pages: [TileSet](https://docs.godotengine.org/en/4.7/classes/class_tileset.html), [TileMapLayer](https://docs.godotengine.org/en/4.7/classes/class_tilemaplayer.html), [Using TileSets](https://docs.godotengine.org/en/4.7/tutorials/2d/using_tilesets.html).

**Tile shape.** The default is Square. The other shapes are Isometric, Half-Offset Square, and Hexagon. Hexagon is `TILE_SHAPE_HEXAGON`. [Using TileSets](https://docs.godotengine.org/en/4.7/tutorials/2d/using_tilesets.html) says that for any shape other than Square you also set Tile Layout and Tile Offset Axis. `tile_size` is the encompassing rectangle of one cell, in pixels, and the smallest cell the atlas will accept.

**Tile offset axis.** For Isometric, Hexagon, and Half-Offset Square, this "determines the offset axis." `TILE_OFFSET_AXIS_HORIZONTAL` is "Horizontal half-offset." `TILE_OFFSET_AXIS_VERTICAL` is "Vertical half-offset." The default is Horizontal.

**Stacked and stacked offset.** For those same shapes, Tile Layout "changes the way tiles are indexed in the TileMapLayer grid." `TILE_LAYOUT_STACKED` is "Tile coordinates layout where both axis stay consistent with their respective local horizontal and vertical axis." `TILE_LAYOUT_STACKED_OFFSET` is "Same as `TILE_LAYOUT_STACKED`, but the first half-offset is negative instead of positive." The default layout is Stacked. The other layouts (stairs and diamond) aim an axis diagonally. We do not use them.

**Neighbors.** `TileMapLayer.get_surrounding_cells` returns every cell that touches an edge of the given cell. A square has 4. A hexagon has 6. `get_neighbor_cell` returns one neighbor, named with a `CellNeighbor` value, and "takes into account the different layouts a TileMap can take." The `CellNeighbor` names are sides (`RIGHT_SIDE`, `TOP_SIDE`, and so on) and corners (`RIGHT_CORNER`, and so on). Surrounding cells are the edge-touching ones.

**What we set for the beta's pointy-top hexes.** Tile shape Hexagon, tile offset axis Horizontal, tile layout Stacked. Horizontal and Stacked are already the defaults once the shape is Hexagon. Stacked offset would only flip the sign of the first half-offset. It would still be a horizontal half-offset. The class reference never says which offset axis puts a vertex at the top. In the 4.7.2 engine, `TileSet::get_tile_shape_polygon` in `scene/resources/2d/tile_set.cpp` builds that hexagon with vertices on the top and bottom, and swaps the axes when the offset axis is vertical. That function is not in the class reference. Horizontal half-offset is the pointy-top draw.

## Tilesheet

The source art is `assets/hex` on `main` of [world-of-energy](https://github.com/ZanzibarNuclear/world-of-energy), commit `6c20602` (11:04 AM Pacific, 2026-12-11). Those sheets are flat-top, and that orientation is wrong. The beta map is pointy-top. The plan is to recreate this pack as pointy-top hexes. `assets/hex/make_pack.py` redraws them (vertex at the top, cell 84×96). It does not rotate the old flat PNGs.

What is on disk now, so the recreate has a measured starting point:

| Group | Files | Measured size |
| --- | --- | --- |
| Terrain | `forest.png`, `clearing.png`, `rocky_gorge.png` | 96×84, flat-top |
| Overlays | road, driveway, stream, and fence stamps (9 files) | 96×84, flat-top |
| Decor | pines and rock clusters (8 files) | 23×24 up to 45×31 |
| Structures | shack, L-building, bridge, ford, two gates | 28×22 up to 72×24 |

`terrain_sheet.png` is 288×84, three 96×84 cells. `terrain_sheet.json` says Hexagon, Vertical offset axis, tile size 96×84. `make_pack.py` draws that hex with a vertex to the left and right (`60° × i`, radius 48). Vertical offset is the flat-top setting. Discard it for the TileSet.

Recreate with the beta's settings: tile shape Hexagon, tile offset axis Horizontal, tile layout Stacked. Horizontal half-offset is the pointy-top draw. Keep the same corner radius, 48. The cell swaps from 96×84 to **84×96**: 84 across the flat sides, 96 from point to point. `tile_size` and `texture_region_size` are that rectangle. In `make_pack.py`, start the hex at 30° so a vertex sits at the top, the same corner the beta uses, and set the recorded Godot fields to Horizontal and `[84, 96]`. Then regenerate the loose PNGs and the sheets.

Do not rotate the current sheets by 90°. That would turn the flat sides onto the left and right, and it would also turn north. Redraw the hex with north still up.

Godot still wants every cell in one atlas to share a size. [Using TileSets](https://docs.godotengine.org/en/4.7/tutorials/2d/using_tilesets.html) says to set `tile_size` before creating the atlas, then drag the image on and accept automatic tile creation. Fully transparent regions are skipped. Leave margins and separation at zero. `use_texture_padding` can stay on. Keep the transparent corners. UV clipping clips a tile to its rectangle on the sheet. It does not cut that rectangle into a hexagon. The fog pattern has to stop on the hex edge in the image itself.

Terrain and the hex-clipped overlays (road, driveway, stream, fence) are the cells that change shape. Decor and structures are loose sprites, not hex tiles. They stay off the terrain atlas. Overlay bands have to be redrawn onto the new sides: on a pointy-top hex the left and right sides are vertical, and the other four are diagonal.

Fog is not in the pack. Add it on a second `TileSetAtlasSource` with the same shape, Horizontal offset, Stacked layout, and `tile_size` of 84×96. A second source keeps the terrain coordinates still when the fog art changes.

**One fog tile.** One 84×96 cell. Inside the pointy hex, soft white-gray mist, lighter and darker like cloud, not a flat gray fill and not a "?". The mist ends at the hex edges. Outside the hex, the rectangle is transparent. The hint layer uses that atlas coordinate for every unentered neighbor.

No sheet was rebuilt here, and none of the source images were changed.

## Avatar

The avatar is its own image, not a cell on the tilesheet. A tilesheet cell is a hex of terrain. The figure walks from cell to cell, sits on top of the tile, and is not clipped to the hex. A `Sprite2D` with one PNG does that. The beta figure is a stick: round head, straight body, a horizontal arm line, and two legs. Draw that, with the feet at the texture origin, and add a small mark on one side of the head so "facing west" is visible. The beta drawing is symmetric, so without that mark the direction is only which neighbor is hinted.

Place the sprite at `map_to_local` of the current cell. At the start that cell is the first one, and the figure faces the western neighbor. `flip_h` is enough to turn the mark east or west. The other four facings can wait. `Camera2D` is a child of this sprite, so the close view follows the figure.

## What can change

The beta draws each unknown neighbor as a whole dark hex with a "?". The port uses a fog-pattern hex instead, with the mist kept inside the hex. The beta leaves the legend on screen. Hiding it behind a button does not change the map. The beta's close view is a fixed window centered on the current cell. A camera that stays with the avatar while they walk is the close view to build. Clocks, captions, and how features are drawn come later.

## What the underlying map still does

- One pointy-top hex map, authored in full and kept hidden. Where no cell has been shown, the ground stays empty.
- The avatar starts on the first cell. Only that cell is revealed. Its authored neighbors are hinted. Directions with no cell stay empty.
- Walking reveals the cell they enter, and that cell stays shown. Newly adjacent unentered cells pick up the hint. Already shown cells stay shown.
- Close play follows the avatar. The full map is an optional pullback of that same view. With only a few cells revealed, they match.
- A later part of the story can add cells past the current edge of this same map.
- The avatar is a stick-figure sprite on the current cell, facing the western neighbor at the start.

## Prototype

**The plan is in good shape.** The decisions are settled: one hidden pointy-top map, a visible layer that only gains cells, a hint rebuilt around the current cell, a camera that follows the figure with an optional pullback, and a separate stick-figure image. The hint is one fog-pattern hex, not flat gray and not a "?". Features stay out. Nothing here is blocked on a further design choice.

**It is well organized.** The recommendation comes first, then the four questions, then the Godot hex settings, then the art that has to be recreated, then this build check. The avatar and the run steps were the missing pieces. They are here, and they do not change the pointy-top recreate above.

**It is enough detail to build a prototype of the reveal and the camera.** It is not a plan for roads, the stream, the fence, the legend, or the clock. A prototype needs three terrain paintings (forest is enough to start), one fog-pattern hex with clear corners, a handful of authored cells with the first cell's west neighbor present, the stick figure, and the two camera framings. The full 14-cell outdoor map can be the hidden layer once those shots look right.

**Implementation steps to add, in order.**

1. Recreate the pointy-top terrain and one fog hex in `assets/hex` (`make_pack.py`: vertex at the top, cell 84×96, TileSet recorded as Hexagon, Horizontal, Stacked). The fog image is a misty pattern clipped to the hex, with transparent corners. Leave decor and structures alone.
2. Add the stick-figure PNG next to the Godot scene, not on the terrain sheet.
3. In `godot/woe-2d`, replace the title card with a dark background, a hidden source `TileMapLayer` painted with a few pointy cells, a visible layer, a hint layer, the `Sprite2D`, and a `Camera2D` child of the sprite.
4. On each step, copy the entered cell and rebuild hints, as in section 1. Offer every authored neighbor of the current cell from the hidden map. A direction with no cell is not offered. Another control toggles the full-map framing in section 4.
5. Save four viewport PNGs from a script, described below. Do not add overlays, a legend, or a clock for this pass.

**How a cloud agent runs it.** This machine does not have a Godot binary. The project asks for 4.7 (`godot/woe-2d/project.godot`, GL Compatibility). Install the Godot 4.7 Linux build, then run the prototype under a virtual display. `godot --headless` uses a dummy display and does not draw the map, so a black image is a failed capture, not a passed reveal.

```text
xvfb-run -a godot --path godot/woe-2d --quit-after 300
```

The prototype script waits until a frame has drawn, then saves `get_viewport().get_texture().get_image()` to `user://`. On Linux that directory is `~/.local/share/godot/app_userdata/World of Energy 2D/`. Save four shots, in this order: the opening, close view; one step west, close view; the full map at that same stand; then, after several more steps, the close view and the full map again.

Read the PNGs. The opening should show one terrain hex, the figure on it facing west, fog-pattern hints only on authored neighbors, and empty dark ground elsewhere. The fog should read as mist inside a hex, not a gray box and not a "?". After the step west, the first hex stays, the figure stands on the new hex, and the hint ring is the new neighbors. The full map at that stand should match the close view, because almost nothing is revealed. After several steps the close view stays tight on the figure and the full map shows every entered hex and none of the hidden source. Pointy tops, not the old flat 96×84 tiles.

Iterate on what the shots get wrong. One mismatch at a time: flat tops, fog drawn as a rectangle or a flat fill, the previous cell disappearing, the full map framing the hidden source, the figure off the cell, close and full differing on the first steps, or a black capture from the dummy display. Re-run the same four shots after each fix.

`godot/woe-2d` is that prototype. The steps on offer are the authored neighbors of the current cell. F (or Full map) toggles the pullback. With `WOE_CAPTURE=1` the scene saves the shots under `user://` and `res://shots/`.
