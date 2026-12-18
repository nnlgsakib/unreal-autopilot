---
name: unreal-gameplay
description: Makes Unreal game features in Blueprints or C++ and proves them in Play mode: player controls (Enhanced Input), characters and cameras, game modes, save games, menus and HUD (UMG), enemies and AI with navigation, game sound and MetaSounds, abilities (Gameplay Ability System), vehicles (Chaos), destruction (Chaos fracture), multiplayer, open worlds (World Partition, Data Layers), doors, pickups, health and damage, reading and writing Blueprint graphs, C++ classes and Live Coding, functional and automated tests, packaging.
license: MIT
---

# Unreal gameplay: Blueprints, C++, proven in Play mode

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Order

Read the project (`.uproject` modules, `Source`, existing Blueprints with `read_graph_dsl`), decide C++ or Blueprint (C++ for systems and speed, Blueprint for content and quick logic), build the smallest version, compile with no warnings, test in Play mode and read the log, then grow it.

## Read
- `references/gameplay.md`: the list of features with tested scripts, facts found, and what Python cannot do.
- `references/blueprints.md` for the graph language and widgets.
- `references/cpp.md` for C++ classes, modules and compiling.

## Scripts
- `game/starter.py`, `game/ui.py`, `game/enemy.py`, `game/sound.py`, `game/ability.py`, `game/vehicle.py`, `game/destructible.py`, `game/open_world.py`, `game/functional_test.py`
- `project/run_tests.py`, `project/perf.py`, `project/package.py`

## Agents for long jobs
- `gameplay-programmer`: a feature from start to proof.
- `qa-tester`: play through, find bugs, write tests.

## Done when
In Play mode, with simulated input (`Input.+key`), the feature does what it should. Prove it with a measured value: distance moved, health, speed. The log has no Blueprint or script errors.
