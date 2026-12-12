# Barriers

For the Godot 4.7 project at `godot/woe-2d`. This is a design for review. It does not change scenes, scripts, or art. Fences and waterways share one mechanism: a path that blocks the avatar, with allowances where a crossing is possible. The sample layout later in this document is only a way to play the cases. It is not the beta world, and it does not have to match outdoor-main.

The fog rules in [doc/world-map.md](world-map.md) stay. A cell is shown after the avatar enters it. Hints are the mist tile on authored neighbors of the current cell. The full map frames entered cells.

## Recommendation

Author each barrier as a polyline in the same local pixel space as the hex `TileMapLayer`. A fence and a river are the same kind of object with different art and a different width. The polyline blocks the avatar. An allowance is a span of that polyline where a crossing can exist: a gate or a hole on a fence, a bridge or a ford on water. An obvious allowance can be used when its cell has been entered. An allowance that must be searched blocks, and is not drawn, until it is found. A gate also has open and closed. The avatar crosses only when the span is open and known.

Draw the fence by repeating a straight tilesheet image along each segment, with corner images near 45°, 90°, and 120°, and two gate pictures (one slides along the fence, one swings outward). Draw the river as a wavy ribbon along the same kind of path, wider or narrower for a river or a stream. The wave is visual. Blocking uses the smooth path and its width. Elevation is not designed yet. The path is ordered from the high end to the low end so a later elevation check has something to read. The note on elevation stopped at "we have not thought about", and this design does not finish that sentence.

The prototype still builds the outdoor cells in code, so the Godot editor shows empty layers. Paint the source layer in the editor, keep it visible there, and hide it when the game starts. Place barrier paths on top of that painted map, with the barrier art drawn while the points are moved. Walk, reveal, hint rebuild, camera pullback, gate toggles, and search-found stay in scripts. Values a person sets by looking at the scene stay on the node or on `@export`.

## What the prototype does today

`godot/woe-2d/main.tscn` has three `TileMapLayer` nodes, `Source`, `Visible`, and `Hints`, plus the avatar sprite and a `Camera2D` on the avatar. `Source` is saved hidden. The terrain sheet, the fog texture, and the tile size are `@export` on `Main`. The tile size is 84×96.

`map.gd` builds the `TileSet` in `_build_map`. The shape is Hexagon, the offset axis is Horizontal, the layout is Stacked. Those are the pointy-top settings from `doc/world-map.md`. The script then stamps the `AUTHORED` list with `set_cell`. Opening the scene in the editor shows no cells, because the cells exist only after the script runs. A person cannot drag a fence across the world they are designing.

A step is center to center. `_step_toward` takes the neighbor cell. If that cell is on the hidden map, `here` becomes that cell, the cell is copied onto `Visible`, hints rebuild, and the sprite is placed at `map_to_local(here)`. Nothing stops the sprite between centers.

The art on disk is in `assets/hex`. The sheets and the PNGs are pointy-top, 84×96. `assets/hex/PNG/Overlays/README.md` still says 96×84 flat-top. The images and `Spritesheets/overlays_sheet.json` are the ones to trust.

Fence files are hex-clipped stamps, not a strip that can follow a bend:

| File | What it is |
| --- | --- |
| `PNG/Overlays/fence_ew.png` | Horizontal chain-link, clipped to the hex |
| `PNG/Overlays/fence_ns.png` | Vertical chain-link, clipped to the hex |
| `PNG/Overlays/fence.png` | One diagonal, clipped to the hex |
| `PNG/Overlays/fence_break.png` | A gap in that mesh, with grey ticks, clipped to the hex |

`make_pack.py` builds those by rotating an 11 px chain-link band (`#d4cbb4`) and clipping it to the hex. `PNG/Structures/gate_closed.png` and `gate_open.png` are 72×24 sprites of one panel that slides sideways. The open and closed pictures bake a road rectangle into the sprite. There is no gate that swings outward. `stream_ns.png` and `stream_diag.png` are short wavy blue stamps, also clipped to one hex. `bridge.png` and `ford.png` are small loose sprites. The overlay README already says continuous multi-hex paths are later work. These stamps cannot bend at an arbitrary angle, cannot stop in the middle of a cell, and cannot tile along a path the designer moves.

## 1. One mechanism

A barrier is a path anywhere in the world. Fence and water are two kinds. A stream and a river are the water kind at two widths. A new path-like barrier later (a wall, a hedge) would add a drawing and a width. It would not add a new way to block or to cross.

The path is a polyline of straight segments. The author orders the points. For water, the first point is the high end and the last point is the low end. For a fence, the order only gives the path a direction so "left side" and "right side" are stable. The path does not branch. Where two barriers meet, they are two paths whose endpoints sit on the same point. Those endpoints weld: the avatar cannot slip between them.

The blocking shape is a strip around the polyline. Half the width is a value on that barrier. The fence strip is the chain-link band. The water strip is the water. The avatar's point stays outside the strip. An allowance is a span along the path, with a length, where the strip can be removed.

Two facts decide whether the span is removed:

- **Known.** An obvious allowance is known when the cell under it has been entered. A search allowance is known only after it has been found. Until then it is solid, and it is not drawn.
- **Open.** A bridge, a ford, and a hole have no open/closed state. Once known, they are open. A gate is known when its cell is entered, and it is open only while its state is open.

The avatar may cross the strip only inside a span that is currently removed. Beside that span, the strip still blocks. Roles for the first test:

| Role | Kind | Known by | State |
| --- | --- | --- | --- |
| Gate | Fence | Obvious, when the cell is entered | Open or closed. The player can flip it. |
| Hole | Fence | Search | Open once found |
| Bridge | Water | Obvious, when the cell is entered | Open once the cell is entered |
| Ford | Water | Search | Open once found |

Locked can be a later gate state: drawn as closed, and the flip does nothing. It uses this same span. The first test does not need a locked gate.

## 2. How a fence is drawn

Each segment is straight. A bend is a vertex. The angle at the vertex may be any angle. In practice many bends are 90°. Hex edges meet at 120°, so a fence that follows two hex edges wants a 120° corner. A sharper turn wants about 45°.

The picture is a repeated tilesheet, not a hex stamp:

- A straight piece, seamless along its length, with the same diamond mesh as the current band. Sample it with nearest filtering. `make_pack.py` already notes that a soft filter turns the lattice into dots.
- Corner pieces near 45°, 90°, and 120°, placed on the vertex and rotated to the bisector. The piece used is the nearest of those three. The strip still blocks along the true angle when the picture is only a nearby corner.
- A slide gate: the panel moves along the fence from the span onto one side. No road and no terrain baked into the picture. The side it slides to is a value on that gate.
- A swing gate: the same panel fills the span when closed, and rotates outward off the line when open. The side it swings to is a value on that gate.
- The hole ticks from `fence_break`, drawn in the span after the hole is found.

The current hex stamps and the two gate sprites are the look to redraw from. They are the wrong shape for this path. A segment that crosses only part of a cell, or that bends in the middle of one, cannot be made out of `fence_ew`, `fence_ns`, and `fence.png`.

The sample square uses 90° corners only. The 45° and 120° pieces are on the sheet so another fence can bend that way. The sample does not exercise them.

## 3. How a river is drawn

The same polyline, with a wider or narrower strip. A stream is the narrow one. A river is the wide one. The sample is a river.

The drawn water is a wavy ribbon. The wave is a displacement of the centerline at draw time. Its amplitude stays inside the half-width, so the picture does not show water on ground the avatar can walk. Flow marks point from the first vertex toward the last, the way `stream_diag` already hints at flow. Collision ignores the wave and uses the smooth strip. The avatar stops at the bank.

The path is authored from higher ground to lower ground. On the sample, that is from the top of the map to the bottom, by hand. When elevation exists, each next vertex should be lower or level, using whatever height sits under that vertex. Flow marks already point that way, so the check and the drawing agree.

Elevation itself is not designed. The note stopped at "we have not thought about". This design does not complete it. These questions stay open:

- What an elevation is: one number on a cell, a surface, or contours.
- Whether a person draws the river and a check warns when it runs uphill, or the river is traced from the heights.
- Flats, basins, splits, joins, lakes, waterfalls, and dry channels.
- Depth, and whether a ford is shallower water than the rest of the strip.
- Anything about a stream besides a narrower strip.

The barrier can be played with a hand-drawn path before any of that exists.

## 4. The map in the editor

`doc/world-map.md` already says to author the whole outdoor map on one hidden source layer. The prototype has not done the authoring part. `AUTHORED`, `_atlas_for`, and `_make_tileset` live in `map.gd`, and `Source` is empty in the scene. Barrier points have to be placed on the full world, with the fence and the water visible, while the points are moved. Decorations later need the same view. This is the mechanic change that makes that possible. The runtime fog rules do not change.

**Paint the cells on `Source`.** Save a `TileSet` resource: Hexagon, Horizontal, Stacked, tile size 84×96, terrain atlas and fog atlas. Assign it to `Source`, `Visible`, and `Hints`. The person paints every outdoor cell on `Source` with the tilemap editor. The atlas coordinate on the cell is the terrain. `_atlas_for` and the `AUTHORED` list leave the script. The script copies whatever is painted, which `_show_cell` already does.

**The editor shows `Source`. The game hides it.** `Source` is visible in the saved scene, so the full map is on screen while designing. `map.gd` is not a tool script. At the start of `_ready` it sets `Source` hidden, then reveals the start cell as it does now. Godot presents the first frame after `_ready`, so the full source is not the player's first frame. `Visible` and `Hints` stay empty in the editor. They do not cover the painted map.

**Paths sit on that map.** Each barrier is a `Path2D` under a `Barriers` node, with the same origin as the tilemaps, so curve points are in `TileMapLayer` local space. Handles on the curve stay at zero length, so every segment is straight. A tool script on the barrier draws the fence or the ribbon in the editor from the whole curve. Dragging a point updates the art. At runtime the same draw clips to entered cells. The tool script does not run the walk or the reveal. `Engine.is_editor_hint()` is the split.

**Allowances are child nodes.** Each one stores a distance along the path and a span length. The editor marker is placed from that distance, so moving the fence keeps the gate on the fence. Dragging the marker writes the distance back. Discovery, the initial open flag, the gate style, and which way a gate slides or swings are `@export` on that child.

**What a person sets by looking, and what the script owns.**

On the node or `@export`:

- The painted cells and their terrain, on `Source`.
- The `TileSet`, including the sheets and the 84×96 size.
- The start cell, on `Main`.
- Each barrier's points, kind (fence or water), and half-width.
- Each allowance's distance, span, role, discovery, initial open flag, and gate style.
- The stand-off and the reach distance, on `Main`, so they can be tuned in the Inspector.
- The fence sheet and the water colors, assigned as textures.

In scripts:

- Hiding `Source` when the game starts.
- Copying an entered cell onto `Visible` and leaving it there.
- Rebuilding hints around the cell the avatar is in.
- The camera follow and the full-map pullback.
- The avatar's position during a move, the stop, and the slide.
- Whether a gate is open right now, starting from the exported flag.
- Whether a search allowance has been found, starting from not found.
- Clipping the barrier draw to entered cells.

A later decoration is a sprite a person places by looking at this same map. It is shown when the cell under it has been entered. This design does not choose decoration pictures or decoration rules. The painted source layer is what makes that placement possible.

The sample field should be its own scene, sharing the reveal script with `main.tscn`. The current 14-cell cluster and the viewport shots stay on `main.tscn`. The sample is not a claim about outdoor-main.

## 5. Fog on a path

A barrier follows the same fog as the ground. The player does not see a barrier on ground they have not entered. Hints are not entered cells. The full-map pullback does not reveal extra cells, and it does not reveal extra barrier.

Clip the drawn strip, corners, gates, hole ticks, bridges, and fords to the hexes of entered cells. The hex is the pointy polygon for this `TileSet`: top and bottom vertices 48 px from the cell center, and vertical sides at 42 px left and right of the center, running from 24 px above the center to 24 px below it. Cell centers come from `map_to_local`. A point of the barrier is drawn if it lies inside an entered hex or on that hex's boundary. A point strictly inside a hex that has not been entered is not drawn.

A path that crosses several hexes is cut at each hex boundary. The piece inside an entered hex is drawn. The piece inside a hidden hex is not. A segment that starts in an entered cell and leaves into a hidden cell stops at the shared edge.

A barrier on the edge between an entered cell and a hidden cell is on the boundary of the entered hex, so it is drawn. The player can see the wall they are standing against. The thickness that falls strictly inside the hidden hex is not drawn. That half appears when the neighbor is entered. The mist tile on the neighbor still stops at the hex edge, so the visible half of the barrier sits on the entered side of the mist.

An allowance is drawn only where that same test passes, and a search allowance is drawn only after it is found. A gate or a bridge on the edge between an entered cell and a hidden cell can be used from the entered side. The far cell is entered only if the avatar actually crosses into it.

The current hint rule stays. An authored neighbor of the cell the avatar is in gets a mist tile even when a barrier blocks the step. The barrier does not remove the hint. The hint does not show the barrier inside that neighbor.

## 6. Gates

A gate is an obvious allowance on a fence. Its exported flag is the state at the start. The script keeps the state after that.

The player, standing within reach on the near side, may open a closed gate or close an open gate. Reach is the distance from the avatar to the nearest point of the span along the edge they are stopped against (the fence line or the bank), and it is larger than the stand-off. It is a value on `Main`. The avatar passes that span only while the gate is open. Closing the gate behind them is allowed. The picture is either the slide panel or the swing panel, from the gate's style.

Opening a gate does not reveal the cell beyond it. The avatar still has to cross. Entering that cell uses the same reveal as any other step.

Locked, later, is a third state on this same gate. It draws as closed and ignores the flip. The first test uses open and closed only.

## 7. Movement

Without a barrier, the avatar still goes from hex center to hex center. The six directions stay. They are the six neighbors of the cell the avatar is in, offered when that neighbor exists on `Source`, as they are now. A direction is still offered when a barrier blocks it. The player learns the block by walking up to it.

With a barrier, the aim is still the neighbor center (`map_to_local` of that neighbor), but the travel is a continuous segment from the avatar's current point. That point is in the tilemap's local space, the same space as the path. The avatar is a point with a stand-off of a few pixels, so the figure stops short of the mesh and does not sit inside the strip. A full collision radius can wait. If two strips are closer than twice the stand-off, the avatar cannot stand between them.

The current cell is `local_to_map` of the avatar's point. If the point is exactly on a boundary, it stays in the cell the avatar already occupies, on the side they are on. Hints and the six directions use that cell. Entering a cell means the point has gone inside it. Reaching the center is not required. The cell is copied onto `Visible` at the moment the point crosses the boundary, and it stays. If the rest of the move then hits a barrier, the cell already entered stays shown, and cells past the barrier do not.

**Stop.** Walk the segment toward the aim point. If it hits a strip, stop at the hit, pulled back by the stand-off, still outside the strip and still on the near side. If it hits nothing, the avatar arrives at the neighbor center.

**Slide.** The leftover of the aim, after the stop, projects onto the side of the strip the avatar is touching. The avatar may travel along that side. The slide does not cross the strip. At a convex corner (the outside of a bend), the stand-off path arcs around the corner and the slide may continue on the next segment. At a concave corner (the inside of a bend), the slide stops in the corner. At a free end, the avatar may walk around the cap onto the other side. Going around the end is the way past a barrier that stops in a field. Crossing through the middle of a segment is not.

**An open, known span.** The strip has a gap there. A segment that stays inside the span may cross. A segment that leaves the span and hits the strip stops at the strip. Sliding along a side does not pull the avatar through the gap. The player crosses by aiming through the gap.

**An unknown span, or a closed gate.** The strip is solid. Nothing marks the gap. The stop and the slide are the same as for the rest of the path.

Cases:

- **Mid-edge.** The segment hits the interior of a barrier segment. The avatar stops there and does not cross. They may then slide along that side.
- **Corners and bends.** The vertex belongs to both segments, so there is no gap at the corner to slip through. Outside a square, the corner is convex and the avatar can go around it. Inside a square, the corner is concave and the avatar stops in the corner.
- **A junction.** Two paths welded at a shared endpoint. The avatar cannot pass through the joint. A slide along one path stops at the joint if continuing would enter the other strip. One path does not branch. A T, if we want one later, is two paths that meet.
- **A barrier that ends inside a cell.** The strip is capped at the last vertex. The avatar walks around the cap. They do not cross the last segment.
- **Along a hex edge.** On this tile shape the vertical sides of a hex are the only edges that are straight in screen axes, and they are only 48 px tall. A center-to-center step across that edge hits the strip on the boundary. The avatar stops in the near cell. The far cell is not entered. The shared edge is drawn, because the near cell is entered. The half of the thickness inside the far hex is not drawn.
- **Cutting across a hex.** The strip has interior points inside the hex. The avatar can enter by some other edge, the cell is revealed, and the avatar stops before the center. The whole cell is shown, including the ground on the far side of the barrier inside that same cell. The next cell stays hidden. Pointy-top hexes have no horizontal edge, so a horizontal fence always cuts across hexes.
- **A long straight vertical side.** Odd rows are shifted by half a cell (42 px) under Stacked + Horizontal. A straight vertical line that lies on a hex edge in an even row passes through the top and bottom vertices of the staggered cell in the odd row. One straight side of a large fence alternates, row by row, between "on a shared hex edge" and "cutting through a cell". Both cases above happen on one side.
- **Two barriers close together.** Each strip blocks on its own. The avatar stops at the first hit. A gap narrower than twice the stand-off cannot be stood in. Welded endpoints do not leave a crack. The sample fence and the sample river stay apart, so this case is a rule for later play.
- **An allowance the player has not found.** Treated as solid. No gap in the strip and no ticks, stones, or break in the water.
- **An allowance that is known, and open.** The span is a gap. A hole or a ford shows its mark. An open gate shows the panel aside or swung out. A bridge shows the deck. The avatar may cross inside the span only.

A blocked move leaves the avatar where it stopped, which may not be a cell center. The next direction starts from that point and aims at a neighbor center of the cell they are in. One press does not pathfind along the whole fence. The player aims along the wall to slide, and aims through a gap to cross.

Starting numbers, stored on the nodes so they can be tuned by looking. They are not a beta spec.

| Value | Start |
| --- | --- |
| Stand-off | 8 px |
| Fence half-width | 6 px |
| River half-width | 16 px |
| Gate, hole, and ford span | 32 px along the path |
| Reach | 20 px |

Cell centers, for checking a point by hand: under Hexagon, Horizontal, Stacked, and tile size 84×96, cell `(x, y)` is at local `(x * 84 + (y % 2) * 42, y * 72)`. Odd rows sit 42 px to the east. The implementation should call `map_to_local` and `local_to_map` so it stays on the engine's grid. Keep the sample in non-negative cell coordinates. A negative row and `% 2` disagree between languages, and the shift can land on the wrong side.

`map_to_local` returns the center. The avatar already stands on that point today. The six neighbor steps should keep using `get_neighbor_cell`, so the aim points match the painted grid.

## 8. Sample layout

This is a sample to build later, on its own scene. It is not outdoor-main, and it is not the 14-cell cluster in `AUTHORED`.

Paint a field of pointy hexes, in non-negative coordinates, with a margin of cells around the fence and cells on both banks of the river. The avatar starts outside the fence, on the near bank, between the river and the fence, so the first walks can reach either barrier. The start cell is `@export`.

**Fence.** One closed rectangle, about six cells across and six rows down, sides straight, corners at 90°. The west and east sides are vertical, placed on a line that follows the hex-edge / through-cell alternation in section 7, so some of each side lies on shared vertical edges and some of it cuts through staggered cells. The north and south sides are horizontal, so they cut across hexes. The river does not meet the fence.

- West side, on a piece that lies on a shared hex edge: a slide gate, starting closed.
- South side, where the line cuts through cells: a swing gate, starting open.
- East side, on a piece that lies on a shared hex edge: a hole, starting unfound.
- North side, where the line cuts through cells: a hole, starting unfound.

**River.** One water path from the top of the map to the bottom, on the west of the fence, with a margin of walkable bank between the strip and the fence. One gentle bend, so the path is not a single straight canal, still clear of the fence. The path crosses the outer edge of the top cells and the outer edge of the bottom cells, so the sample does not leave a walkable cap at either end. Order is top to bottom, standing in for downhill. The ribbon is wavy. The strip is the river half-width.

- Upper third: a bridge, obvious.
- Middle: a ford, starting unfound.
- Lower third: a bridge, obvious.

The first test needs a way to flip a gate and a way to mark a search allowance found, while the avatar is in reach. Those are test controls so the cases below can be played. They are not the story's search, and they are not a lock.

Play these on that layout:

1. Walk into the middle of the south side. The cell is entered. The avatar stops before the center. The next cell stays hidden. The fence is visible across the entered cell.
2. Walk into a west-side piece that lies on a hex edge. Stop in the near cell. The neighbor across the edge stays unentered. The fence shows on the shared edge. The half that would lie in the hidden hex does not.
3. Enter only some cells, then open the full map. Fence and river show on entered cells, including an edge against a hidden neighbor, and do not show on hidden ground. Hints hide, as they do now.
4. From outside, walk around an outside corner without crossing. Enter through the swing gate, which starts open. Walk into an inside corner and stop there, still on the inside.
5. The slide gate starts closed and blocks. Open it, cross, and close it from the other side. Close the swing gate, and open it again.
6. Walk along a side toward a gate. The avatar stays on that side and can start the next press from a point that is not a cell center.
7. Walk up to each hole before it is found. The fence is solid and shows no gap. Find one hole. The ticks appear and the avatar can cross. The other hole still blocks.
8. Walk up to the river and stop on the bank. Cross the upper bridge once that cell is entered. The ford blocks until it is found, then it crosses. Cross the lower bridge. No part of the river enters the fence.
9. Stand where a neighbor is authored and a barrier blocks the step. The direction is still offered, and the neighbor still gets a mist hint.

The mechanism in section 7 also covers a free end inside a cell, a T junction, corners near 45° and 120°, two barriers closer than twice the stand-off, and a locked gate. This sample does not play those. A later sample can add them.

## 9. What this design leaves open

- Decorations: pictures, placement rules, and how a decoration interacts with anything. The editor change only leaves room for them.
- Story unlocks: why a search succeeds, keys, quests, and when a gate would be locked.
- Matching outdoor-main, or moving this sample onto the 14-cell cluster.
- Power stations and other landmarks.
- The mist painting. The fog tile stays as `doc/world-map.md` already describes it.
- Elevation, past the ordered path in section 3. The note stopped at "we have not thought about".
- Roads and driveways.
- The legend, the clock, and captions.
- Saving the play state. The scene holds the starting open flags and the starting unfound allowances.
- How the figure faces, and how a move is animated.
- A collision radius richer than the stand-off.

## To settle

These are the sections to review. None of them is implemented here.

1. **Mechanism.** One strip along a polyline, allowances as spans, obvious versus search, and junctions as two paths that meet.
2. **Fence art.** A straight repeat, corners at about 45°, 90°, and 120° (nearest piece, true angle still blocks), a slide gate and a swing gate, hole ticks after the hole is found. The current stamps are the look, not the pieces to reuse.
3. **River and elevation.** A wavy ribbon whose width is the only difference between a stream and a river. The wave does not affect blocking. The path runs from high to low. Elevation past that stays unfinished.
4. **Editor.** Painted `Source`, visible in the editor, hidden in `_ready`. `TileSet` on the layers. `Path2D` for the points. A tool script draws the art. The sample on its own scene. The split between the Inspector and the scripts in section 4.
5. **Fog clip.** Draw a point that is inside an entered hex or on its boundary. Clip the rest, including the hidden half of a barrier that sits on the edge of an entered cell.
6. **Gates.** The player opens and closes them. Crossing requires open. Locked waits, and the first test does not include it.
7. **Movement.** Six directions, continuous stop and slide, the stand-off, and the cases in section 7, including the vertical side that alternates between a hex edge and a cut through the staggered row.
8. **Sample.** The square, the two gates, the two holes, the river, the two bridges, and the ford, and the play list in section 8.
9. **Left open.** The list in section 9.
