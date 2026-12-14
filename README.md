# World of Energy

## Overview

Our first implementation of the World of Energy is [running here](https://fun.atomicambitions.com). The game is playable and complete through Part I. Our hero moves around outside, follows the story line, explores the terrain, discovers ways around and through barriers, and finds an interesting building. Transitions between maps (area vs close-up), inventory management, health preservation, unlocking what is needed to survive and continue in a positive direction. Lots of imagery both in writing and visual. Things are pretty good.

Before we build part II, we have a chance to consider the game engine. To date, everything has been custom-built by AI. The process is a bit non-deterministic. We can probably do better on many fronts by using an established game engine. This effort is meant to give us freedom and space to experiment with alternative approaches.

## Game Engines Under Consideration

While JavaScript (TypeScript) has served the game well so far, it lacks the workings of a game engine. AI is not great at building an engine while also implementing a game. It tends to favor "getting it done" without long-term thinking. At the same time, aspects of the game require more than JavaScript is able to tackle effectively. For starters, we need physics and engineering simulators to back our power systems. Also, it would be fun to drive around in the e-buggy. We have used Web Assembly for Rust-based physics, which isn't bad. For 3D motion, we have nothing.

A full-featured game engine with Rust integrations (for simulators) would do the trick.

### Bevy

[Bevy](https://bevy.org/) is a Rust engine with an object-driven, entity-component-system (ECS) design. The approach looks promising. According to the Bevy team, the platform is still unstable with breaking changes every quarter and key features missing or in flux.

Still, the ECS approach is interesting. That might be a good way to structure our power simulators. Worth a deeper look.

### Fyrox

[Fyrox](https://fyrox.rs/) is a Rust engine that looks complete. It borrows heavily from Godot, which has been around longer. Fyrox's UI is rather complicated, and its documentation is lacking. Familiarity with Godot probably helps, so worth another look if Godot let's us down.

### Godot

[Godot](https://godotengine.org/) is written in C++ and has been in development for more than a decade. The manual for the current stable release is at [docs.godotengine.org/en/stable](https://docs.godotengine.org/en/stable/). The getting-started exercises are done.

Godot can load native modules. Behavior that is not available in Godot can be written in Rust and loaded through GDExtension. The binding for that is [godot-rust](https://godot-rust.github.io/) ([gdext](https://github.com/godot-rust/gdext)).

This is the most promising option of the three. We are intentionally avoiding others for reasons.

## Repo Organization

Artwork is kept under `assets/`. There you can find the artifacts used in the game so far, as well as an attempt to create 3D models. As we generate more images, sounds, and so on, gather them here.

Our godot projects (assuming more than one prototype) live under `godot/`. The 2D port of the live game is [`godot/woe-2d/`](godot/woe-2d/). Play runs `main.tscn` (hidden source, a visible copy, and neighbor hints). Open `fog_layer.tscn` for the alternate: the terrain and the fog are painted on the layers, so the editor shows the patch, and play lifts the fog cell by cell. How to open each scene is in [`godot/woe-2d/README.md`](godot/woe-2d/README.md). [`godot/woe-prototype/`](godot/woe-prototype/) remains the earlier 3D prototype. A hello-world using Bevy is found under `bevy/hello-world/`. We may add an area for `fyrox/` at some point to give it a shake.

## Objectives

Before we rush into Part II, let's take time to think through the game structure. How can we best support the features of the game? The objectives of this prototyping effort include:

1. Choose a solid game engine as a basis for the game.
2. Explore all of the features in Part I of the game. Have a working demonstration of each.
3. Explore features that will be introduced or enhanced in Part II
   - Improve utility console with "live" gauges tied to simulators.
   - Improve interactive holo-reader learning system.
   - Run simulators on remote machines.
   - Travel by e-buggy.
   - Expanded world. The world for part II is bigger than for part I. Part III will expand the world even more, with underground areas.
   - Player account management.
4. 2D vs 3D maps.

On the other hand, we could spend a lifetime exploring options. At some point, we should build Part II, followed by Part III. Perhaps AI can make it go more quickly.
