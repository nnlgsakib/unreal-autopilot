---
name: unreal-autopilot
description: Drives a live Unreal Engine 5.8+ editor through MCP, a Python bridge, the editor window itself and C++ builds - from a new empty project to a finished game feature or film. Use when the user wants Claude to build, change, inspect, fix or film anything in Unreal - new projects and levels, Blueprints and their logic, Niagara particle effects (fire, smoke, explosions, fluids), characters and anything with bones (import, skeletons, physics bodies, retargeting animations between any skeletons, Animation Blueprints, Control Rig, costumes and outfits, Mutable, cloth, hair and fur, MetaHumans, motion capture, crowds), C++ classes and Live Coding, editor panels and dialogs, any asset type, any environment (interiors, cities, caves, sci-fi, underwater, space, stylized, open landscapes from Gaea or heightmaps), lighting for any mood, materials, water, fog and mist, PCG scattering on any surface, forests, Landscape Grass, wind, Sequencer shots and cinematic reels, colour grading and stylized looks (toon, anime, pixel art, painterly, film looks), Movie Render Queue presets, flicker or plastic-looking materials - or when Unreal MCP will not connect, tools are missing, a build fails, or the editor crashed or ran out of memory and the cause must be found in logs, crash reports or engine source. Also for "control my Unreal", "make a scene like this photo", "plan this scene", "make a 4K video from my level".
license: MIT
---

# Unreal Autopilot

You operate a running Unreal Editor, and you check your own work by looking at pictures of it.
`SCRIPTS` below means the `scripts` folder next to this file. Use its absolute path.

## Start of every session

1. Run `python SCRIPTS/ue.py status`. It shows: editor running, MCP answering, current level, newest log, bridge on, **render running**.
2. Not answering: read `references/setup.md`. More than one editor open: ask the user to close one, they fight over port 8000.
3. **Render running: hands off.** Only read-only calls, and work outside Unreal, until it ends.
4. Read the project's own notes (`AGENTS.md`, `CLAUDE.md`), then look at the level before you change it.
5. The editor may hold its own guides: `AgentSkillToolset.ListSkills`, then `GetSkills` for what fits (PCG, Niagara, lighting, materials).

## Ways to act. Take the first that fits

| Way | Good for | How |
|---|---|---|
| MCP tool | One action or question | `call_tool`, or `ue.py call TOOLSET TOOL JSON` |
| Sandbox script | Many tool calls in one go | `ProgrammaticToolset.execute_tool_script`, or `ue.py script FILE JSON` |
| Bridge | Full `unreal` Python: materials, Sequencer, render settings, screenshots, console | `ue.py bridge` once, then `ue.py py FILE`, `console`, `frame`, `shot` |
| Editor window | What only a panel or dialog can do; finding the code behind a button | `ue.py ui find`, `click`, `type`, `key`, `shot` (`references/editor-ui.md`) |
| C++ | New classes, engine-level behaviour, speed | Write files, then Live Coding or `ue.py build` (`references/cpp.md`) |
| Your own script | Anything repeated or with many steps | Write it, keep it in the project, run it again later (`control.md`, "Write a new script") |

If the MCP tools are missing from your session but `ue.py status` says MCP answers, do not wait for a restart: `ue.py` talks to Unreal by itself.
Tool map and input traps: `references/control.md`.

## The loop

1. **Look.** Picture and current values first. Dump a material's wiring before editing it (`world/material_dump.py`).
2. **Save.** Copy the asset file or save the level. Undo does not cover everything.
3. **Change one thing**, in a script that can run twice without harm: mark what you create, and delete your own marked things first.
4. **Read the answer.** Anything but clear success is a stop. Read the value back. Search the log for `Error` and `Failed to compile`.
5. **Look again** from the same camera, next to the old picture (`film/pictures.py sheet`). For video, also check it moving: flicker, popping and ghosting do not show in stills.
6. Keep or restore, then save. Write facts worth knowing into the project's notes, so the next session does not have to learn them again.

Find the cause before you tune. Switch suspects off one at a time (sun, specular, wind, motion blur, anti-aliasing) and measure.

## Rules that prevent disasters

- Ask before: editing `.uproject` or config files, restarting the editor, downloading or installing assets, deleting work, starting a render, anything that costs money.
- Never edit the user's bought or Fab originals. Duplicate into the project folder and edit the copy.
- Never invent meshes. If something is missing, say exactly what to get, with the Fab link a tool returned.
- Save before Play mode, big PCG builds, level reloads and landscape work. Check free memory before big builds.
- Do not run normal PCG grass over kilometres, do not render with Path Tracing over dense Nanite foliage, and never leave Movie Render Queue's grass distance scale at its default of 50. Each of these crashed an editor or filled 64 GB of memory.
- A tool that opens a pop-up window blocks every call until someone clicks it. Tell the user where to click.
- Put temporary console values back (`ue.py quality off`).
- Say what was checked and what was not. "Looks right in a still" is not "works in motion".

## Which guide to read

| Task | Read | Scripts |
|---|---|---|
| Connect, launch, after a restart | `references/setup.md` | `ue.py` |
| Calling tools, screenshots, window control, Fab | `references/control.md` | `ue.py`, `bridge.py` |
| **Any environment**: rooms, buildings, cities, caves, sci-fi, underwater, space, stylized; blockout, light by mood, dressing | `references/environments.md` | `sandbox/scatter.py` (`"surface": "any"`), `sandbox/volume.py`, `world/cave.py`, `world/water_bounce.py` |
| Open terrain from heightmaps (Gaea, World Machine, real elevation), landscape material, water, sunset, ground mist | `references/world.md` | `world/`, `sandbox/lake_mist.py` |
| Trees, rocks, grass, flowers, wind | `references/nature.md` | `world/make_biome_masks.py`, `sandbox/scatter.py`, `sandbox/volume.py`, `sandbox/grass_type.py` |
| Camera shots, reel, sound, render | `references/film.md` | `film/` |
| **Gameplay**: player controls (Enhanced Input), character and camera, game mode, save games, menus and HUD (UMG), enemies and navigation, game sound (MetaSounds, 3D), abilities (GAS), vehicles, multiplayer testing, destruction (Chaos fracture), open worlds (World Partition, Data Layers), performance, testing in Play mode, automated and functional tests | `references/gameplay.md` | `game/starter.py`, `game/ui.py`, `game/enemy.py`, `game/sound.py`, `game/ability.py`, `game/vehicle.py`, `game/destructible.py`, `game/open_world.py`, `project/perf.py`, `game/functional_test.py`, `project/run_tests.py` |
| **Colour grading** and stylized looks: film looks, matching a reference, white balance, LUTs, toon, anime, ink outlines, pixel art, painterly | `references/color.md` (or the `colorist` agent) | `look/grade.py`, `film/pictures.py scopes` |
| Anything broken, slow, ugly or crashed | `references/troubleshooting.md` | `film/pictures.py`, `ue.py log` |
| Clicking and typing in the editor window | `references/editor-ui.md` | `ue.py ui` |
| Blueprints, widgets, data tables, other assets with logic | `references/blueprints.md` | |
| Particles and effects: fire, smoke, sparks, explosions, magic, rain, fluids | `references/niagara.md` | `sandbox/niagara_inspect.py` |
| **Characters** and anything with bones: import, skeleton, physics bodies, retargeting, animation, costumes, cloth, hair, MetaHuman, crowds | `references/characters.md` | `character/retarget.py`, `character/dress.py` |
| C++ classes, modules, compiling | `references/cpp.md` | `ue.py build`, `ue.py engine` |
| **Scene plan**: creative direction, breakdown of a request or reference picture into props, models, Fab or Sketchfab assets, outside CG work, manual steps, materials, particles; small checked tasks done one by one | `references/scene-plan.md` (or the `art-director` agent) | `project/plan.py` |
| New project, level or asset from nothing | `references/create.md` | `project/new_project.py` |
| Finding the real cause in logs, crash reports, engine source, memory | `references/stack.md` | `ue.py engine`, `ue.py log` |

## Order for a game feature

Read the project (`.uproject` modules, `Source`, existing Blueprints with `read_graph_dsl`), decide C++ or Blueprint (C++ for systems and speed, Blueprint for content and quick logic), build the smallest version, compile with no warnings, test in Play mode and read the log, then grow it.

## Order for a whole scene

**Plan first.** For any new scene, level, environment or shot, and for every reference picture, read `references/scene-plan.md` (or use the `art-director` agent):
1. Write the creative direction and break the scene into every piece: props, what to model, what to get from Fab or Sketchfab, what needs outside CG work or the user's hands, materials, particles, light, atmosphere, sound and grade.
2. Turn the pieces into small tasks, each with a check.
3. Show the plan (`project/plan.py check`) and wait for a yes.
4. Build one task at a time. Tick each task only with proof (`plan.py done`).

Reference, blockout at real scale, camera, real assets, light, dressing, atmosphere, colour, then shots and render presets (`environments.md`). Do not start a step before the check of the last one passes. Match a reference picture in this order: big shapes and silhouette, light direction, exposure, colour, density of detail, foreground.

For open terrain from a heightmap, the ground comes first: maps, landscape, **height check by traces**, landscape material, water (`world.md`).

When the user is not technical: short numbered steps, exact button names, one decision at a time, and a picture of the result.
