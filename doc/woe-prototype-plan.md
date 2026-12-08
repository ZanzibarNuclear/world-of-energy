# World of Energy - Re-platform Prototype

## Overview

Part I of the World of Energy is online as a playable beta. Players can get through the first story arc. A variety of game features are working. Everything is written in TypeScript, using local (to the browser) storage to preserve game state. Players can travel by outdoor maps and internal floor plan. Many locations have corresponding still images of the scene.

Players have an inventory of whatever they happen to be carrying, starting with a backpack, a bottle of water, and some last bits of food. Player health stats are also visible and dynamic. The game clock is on and ticking. Movement has a cost in time, as do certain activities, like studying. A player who fails to eat or drink will eventually die.

The scenes change as the player moves, time passes, and milestones are reached. Everything about the game is scripted and told through narrative that matches what the player is seeing and doing. The object is to live the tale of Zanzibar, the good-natured, optimistic explorer.

In short, everything is working rather well through the first major story arc. We could just continue to build part II, the second story arc. On the other hand, this is a good point to evaluate our choices. How fun is this game to play? How interesting is it? Can people enjoy the open-world game play as much as following the story line. Part II includes driving around the compound in an e-buggy. Can we make that look realistic? The scene images are rather stunning. Can we model 3D objects with the same high-quality look while enabling real-time interactions?

Also, we need to integrate simlulators that model various means of electrical production. Clearwater Creek and the penstock hydro generator, solar panels and a fleet of batteries (to be discovered in Part II). These need real physics models behind. Ideally we will code these components in Rust.

Finally, we should level up the user support with long-lived accounts, recoverable game state, stats collection, and a way for players to interact or even work together.

Our live beta is [here](https://fun.atomicambitions.com).

## Game Engines

Three game engines are good candidates. [Godot](https://docs.godotengine.org/en/stable/tutorials/best_practices/index.html) is the best. Written in C++, it has GDScript and a ton of features.

Two engine are written in Rust: [Bevy](https://bevy.org/learn/quick-start/introduction/) and [Fyrox](https://fyrox-book.github.io/scripting/scripting.html). The former is attempting to adhere to component-based design. The system is unstable, or so says the website. Fyrox seems to have borrowed lots of ideas (including its layout) from Godot. The documentation is rather sparse.

Godot has great "Getting Started" tutorials, so that's where we'll start. It also has connectors for Rust modules, which we would used to access our custom physics models. (Game engines have physics models, but nothing like we will build.)
