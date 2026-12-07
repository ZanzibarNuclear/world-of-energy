# World of Energy

Rewrite of Zanzibar's World of Energy, an immersive energy experience. A running beta is at [fun.atomicambitions.com](https://fun.atomicambitions.com).

The port is based on an established game engine. Bevy, Fyrox, and Godot were considered. The engine is Godot.

## Bevy

[Bevy](https://bevy.org/) is a Rust engine with an object-driven, entity-component-system design. The approach looks promising. The platform is still unstable. A short trial against Bevy 0.20.1 is on the `setup/bevy` branch.

## Fyrox

[Fyrox](https://fyrox.rs/) is a Rust engine that looks complete. It borrows heavily from Godot, which has been around longer. Fyrox's documentation is lacking.

## Godot

[Godot](https://godotengine.org/) is written in C++ and has been in development for more than a decade. The manual for the current stable release is at [docs.godotengine.org/en/stable](https://docs.godotengine.org/en/stable/). The getting-started exercises are done.

Godot can load native modules. Behavior that is not available in Godot can be written in Rust and loaded through GDExtension. The binding for that is [godot-rust](https://godot-rust.github.io/) ([gdext](https://github.com/godot-rust/gdext)).

## Shared assets

Art that does not depend on the engine lives in `assets/`. The first set is 3D models of the game objects.
