# Barriers

For the Godot 4.7 project at `godot/woe-2d`. This is a design for review. It does not change scenes, scripts, or art. Fences and waterways share one mechanism: a path that blocks the avatar, with allowances where a crossing is possible. The sample layout later in this document is only a way to play the cases. It is not the beta world, and it does not have to match outdoor-main.

The fog rules in [doc/world-map.md](world-map.md) stay. A cell is shown after the avatar enters it. Hints are the mist tile on authored neighbors of the current cell. The full map frames entered cells.

## Recommendation

Author each barrier as a polyline in the same local pixel space as the hex `TileMapLayer`. A fence and a waterway share that blocking path, and they are not the same kind of thing. A fence is a line that was built. A waterway flows: it can fall, collect behind a dam, spread and slow, run through a gorge, and grow where streams join. The game shows one waterway path for now, so those forms are named and not drawn. The polyline blocks the avatar. An allowance is a span of that polyline where a crossing can exist: a gate or a hole on a fence, a bridge or a ford on water. An obvious allowance can be used when its cell has been entered. An allowance that must be searched blocks, and is not drawn, until it is found. A gate also has open and closed. The avatar crosses only when the span is open and known.

Draw the fence by repeating a straight tilesheet image along each segment, with corner images near 45°, 90°, and 120°, and two gate pictures (one slides along the fence, one swings outward). Draw the river as a wavy ribbon along the same kind of path, wider or narrower for a river or a stream. The wave is visual. Blocking uses the smooth path and its width. On a map with contour lines, water runs perpendicular to those lines. We have no contour lines, so the 2D path ignores that. A 3D landscape is when the contours become visible.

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

A barrier is a path anywhere in the world. Fence and water share the block and the allowances. A later barrier that is just another built line (a wall, a hedge) would add a drawing and a width. It would use this same way to block and to cross. Water is the kind that is more than a width.

A fence is a line that was built. Its width is the mesh. It can bend, and it can have a gate or a hole. It does not flow. One fence does not gather other fences into a larger fence. Where two fences meet, that is a joint, welded so the avatar cannot slip through.

A waterway flows. Along real water the path changes:

- A waterfall or a cascade, where the water drops. The one alongside Clearwater Station is how that station gets hydropower.
- A dam, where the water collects and forms a reservoir or a lake.
- A flat, where the water spreads and flows more slowly. Upstream of Clearwater Station is one of these.
- A gorge, with high rocky cliffs. Upstream of that flat is one of these.
- Streams from various sources combine into larger streams and rivers.

For this game we show one waterway path, so the test stays one strip. That path does not branch, does not drop as a fall, does not pool behind a dam, and does not spread into a flat or a gorge. A stream and a river are that one path drawn narrower or wider. The sample uses the river width. Joining streams, falls, dams, lakes, flats, and gorges stay named here so a later waterway can grow them without making a fence follow water rules. Clearwater Station itself is not placed by this design.

The path is a polyline of straight segments. The author orders the points. That order is the direction of the path, which keeps the two sides stable and gives the flow marks a direction. A fence path does not branch. A water path can, where streams combine. This game shows one waterway, so the path in this design does not branch either. Where two barriers meet, they are two paths whose endpoints sit on the same point. Those endpoints weld: the avatar cannot slip between them.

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

The sample fence uses 90° corners. The 45° and 120° pieces are on the sheet so another fence can bend that way. The sample river bends at those other angles, so the stop and the slide there are played on the water.

## 3. How a river is drawn

The same polyline, for now one path and one strip. A stream is the narrow reading of that strip. A river is the wide one. The sample is a river. That width is the water difference we draw. The fall, the dam and the lake, the flat, the gorge, and streams joining are the rest of the difference from a fence, and they are not drawn yet. A flat or a lake would need the width to change along the path. One half-width is enough while the waterway is this single simple path.

The drawn water is a wavy ribbon. The wave is a displacement of the centerline at draw time. Its amplitude stays inside the half-width, so the picture does not show water on ground the avatar can walk. Flow marks point along the path from the first vertex toward the last, the way `stream_diag` already hints at flow. That is a drawing of direction. Collision ignores the wave and uses the smooth strip. The avatar stops at the bank.

Contour lines are the lines on a map that show elevation. A river or a stream runs perpendicular to them: it crosses the lines on the way from higher ground to lower, and it does not run along a contour. We do not have contour lines. The 2D path ignores that fact. A person draws the water by hand. When we draw a 3D landscape, the contour lines become visible, and the perpendicular run is the fact to pick up then. For 2D it is less important. This barrier does not check elevation, and it does not store a height.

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
- **Two barriers close together.** Each strip blocks on its own. The avatar stops at the first hit. A gap narrower than twice the stand-off cannot be stood in. Welded endpoints do not leave a crack. The sample leaves a walkable gap between one river leg and one fence side, wider than twice the stand-off, so the two barriers can be followed with one on each side. A gap too narrow to stand in stays a later case.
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

This is a sample to build later, on its own scene. It is not outdoor-main, and it is not the 14-cell cluster in `AUTHORED`. The paths are laid out so each test below has a place to stand. The count of cells is whatever that needs. About six cells cut by the fence is a lower sense of size, and more is fine.

Paint a field of pointy hexes, in non-negative coordinates, with margin around both barriers and cells on both banks of the river. The avatar starts outside the fence, in the walkable gap between the river and the fence. The start cell is `@export`.

**Fence.** One closed square, sides straight, corners at 90°. Size it from the walks, not from a width of six cells.

- A small cluster of cells sits wholly inside. The center-to-center steps between them never meet the fence, so the avatar can move freely inside and can reach those centers.
- Each side is long enough to slide along from the inside, and again from the outside, past a clear run of fence, past a gate or a hole, and into the corner.
- The fence line cuts through the cells around that interior. About six of those cells, or more if the interior needs the room. On some of them the line lies between the approach and the center, so the avatar stops short of that center. On others the center is on the near side of the line, so the step is allowed to finish at the center.
- The south side is the stop-short side for someone outside. It crosses the southern ring of cells between those cells' centers and the interior. From the south, a step toward an interior center stops at the fence before that center. From inside, the interior centers are still reachable.
- The north side is the reach-the-center side for someone outside. It crosses the northern ring so those centers stay outside the square. A step from further north reaches that center, and the next step toward the interior stops at the fence. From inside, a step toward that same center stops short of it.
- The west and east sides are vertical, on a line that follows the hex-edge / through-cell alternation in section 7. Some of each side lies on a shared vertical edge. Some of it cuts through the staggered cell.

The river does not enter the square. Allowances, one on each side, so the scenarios differ:

- West side, on a piece that lies on a shared hex edge: a slide gate, starting closed. Clear fence on both sides of it, inside and outside, so a slide can arrive at the gate and can pass the gate without going through.
- South side, where the line cuts cells in front of their approach to the interior: a swing gate, starting open. Crossing it is how the outside avatar first reaches an interior center.
- East side, on a piece that cuts through a staggered cell: a hole, starting unfound.
- North side, where the center of the cut cell stays outside: a hole, starting unfound. From outside, the avatar can stand at that center, meet the solid hole, and only later cross it.

**River.** One long water path. It starts at the top of the test field and leaves at the bottom, and it bends at several angles on the way: about 45°, about 90°, and about 120°, plus one straight run of several cells. The bends are spread across different cells, not piled on one vertex. The ribbon is wavy. The strip is the river half-width. Nothing in the path is an elevation check.

Place the bends and the straight run so the water plays cases the square does not:

- The 90° bend has its vertex inside a cell. The avatar can stop in that corner and slide onto either leg.
- The 120° bend is the hex-like turn. One leg runs along a vertical hex edge for that one edge, and the other leg cuts across cells.
- The 45° bend is the sharp turn, with both legs cutting cell interiors.
- The straight run crosses several cells. Part of it is the single hex-edge leg above. The rest cuts interiors, including one cell where the bank is between the approach and the center.
- One straight leg runs beside a fence side. The gap is wide enough to walk, more than twice the stand-off, and long enough to slide with the fence on one side and the river on the other. The river still does not meet the fence.
- Both ends cross the outer edge of the field, so the sample does not leave a walkable cap in the middle of a cell.

Crossings sit on different parts of that path:

- A bridge on the straight run, in a cell the river cuts across. Obvious. After the cross, the center on the far bank is reachable.
- A bridge on the leg just after the 90° bend, so the crossing is near a corner.
- A ford on the hex-edge leg, starting unfound.

The first test needs a way to flip a gate and a way to mark a search allowance found, while the avatar is in reach. Those are test controls so the cases below can be played. They are not the story's search, and they are not a lock.

Play these on that layout:

1. Inside the fence, step from one interior center to another. The fence never stops that step. The avatar arrives at the center.
2. From the south, outside, aim at an interior center. Stop at the south side, short of that center. The cell the fence cuts is entered. The interior cell stays unentered until a crossing.
3. From the north, outside, aim at the northern ring center that sits outside the square. Arrive at that center. The next step, toward the interior, stops at the north side short of the interior.
4. Walk the west side from the outside, along the hex-edge piece and along the through-cell piece, and around an outside corner. Enter through the swing gate. Walk the same side from the inside, into an inside corner, and stop there.
5. On the west edge piece, the neighbor across the edge stays unentered. The fence shows on the shared edge. The half that would lie in the hidden hex does not.
6. The slide gate starts closed and blocks. Slide up to it from either side without being pulled through. Open it, cross, and close it from the other side. Close the swing gate, and open it again.
7. Walk up to each hole before it is found. The fence is solid and shows no gap. The north hole is met from a center the avatar was allowed to reach. Find one hole. The ticks appear and the avatar can cross. The other hole still blocks.
8. Walk the gap between the river and the fence, fence on one side and water on the other.
9. On the river, stop short of a center where the bank cuts the cell. On another cell, reach the center on the near bank. Slide around the 45° bend, the 90° bend, and the 120° bend, staying on the same bank.
10. Cross the straight-run bridge once that cell is entered. Cross the bridge near the 90° bend. The ford blocks until it is found, then it crosses. No part of the river enters the fence.
11. Enter only some cells, then open the full map. Fence and river show on entered cells, including an edge against a hidden neighbor, and do not show on hidden ground. Hints hide, as they do now.
12. Stand where a neighbor is authored and a barrier blocks the step. The direction is still offered, and the neighbor still gets a mist hint.

The mechanism in section 7 also covers a free end inside a cell, a T junction, a gap narrower than twice the stand-off, and a locked gate. This sample does not play those. A later sample can add them. The 45° and 120° fence pictures are not on this square. The river bends are where those angles are played.

## 9. What this design leaves open

- Decorations: pictures, placement rules, and how a decoration interacts with anything. The editor change only leaves room for them.
- Story unlocks: why a search succeeds, keys, quests, and when a gate would be locked.
- Matching outdoor-main, or moving this sample onto the 14-cell cluster.
- Power stations and other landmarks.
- The mist painting. The fog tile stays as `doc/world-map.md` already describes it.
- Contour lines, and water running perpendicular to them. A 3D landscape will show the contours. The 2D map does not use them.
- Water beyond the one path: waterfalls and cascades, dams and the lakes or reservoirs they form, flats where the water spreads and slows, gorges with high rocky cliffs, and streams combining into larger streams and rivers. Clearwater Station is the example for the fall beside it (hydropower), the flat upstream, and the gorge upstream of the flat. The station is not laid out here.
- Roads and driveways.
- The legend, the clock, and captions.
- Saving the play state. The scene holds the starting open flags and the starting unfound allowances.
- How the figure faces, and how a move is animated.
- A collision radius richer than the stand-off.

## To settle

These are the sections to review. None of them is implemented here.

1. **Mechanism.** One strip along a polyline, allowances as spans, obvious versus search, and junctions as two paths that meet.
2. **Fence art.** A straight repeat, corners at about 45°, 90°, and 120° (nearest piece, true angle still blocks), a slide gate and a swing gate, hole ticks after the hole is found. The current stamps are the look, not the pieces to reuse.
3. **River.** A wavy ribbon on one path. Width is the only water difference we draw now (stream narrower, river wider). Falls, dams and lakes, flats, gorges, and joining streams are the difference from a fence, and they wait. Contour lines are settled: water runs perpendicular to them, and 2D ignores that until a 3D landscape shows the lines.
4. **Editor.** Painted `Source`, visible in the editor, hidden in `_ready`. `TileSet` on the layers. `Path2D` for the points. A tool script draws the art. The sample on its own scene. The split between the Inspector and the scripts in section 4.
5. **Fog clip.** Draw a point that is inside an entered hex or on its boundary. Clip the rest, including the hidden half of a barrier that sits on the edge of an entered cell.
6. **Gates.** The player opens and closes them. Crossing requires open. Locked waits, and the first test does not include it.
7. **Movement.** Six directions, continuous stop and slide, the stand-off, and the cases in section 7, including the vertical side that alternates between a hex edge and a cut through the staggered row.
8. **Sample.** The square sized for the walks in section 8, cutting about six cells or more, the two gates, the two holes, the long river with 45°, 90°, and 120° bends, the two bridges, and the ford.
9. **Left open.** The list in section 9.
