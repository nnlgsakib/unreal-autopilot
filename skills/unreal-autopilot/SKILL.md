---
name: unreal-autopilot
description: Drives a live Unreal Engine 5.8+ editor through MCP, a Python bridge, the editor window itself and C++ builds - from a new empty project to a finished game feature or film. Use when the user wants Claude to build, change, inspect, fix or film anything in Unreal - new projects and levels, Blueprints and their logic, Niagara particle effects (fire, smoke, explosions, fluids), characters and anything with bones (import, skeletons, physics bodies, retargeting animations between any skeletons, Animation Blueprints, Control Rig, costumes and outfits, Mutable, cloth, hair and fur, MetaHumans, motion capture, crowds), C++ classes and Live Coding, editor panels and dialogs, any asset type, any environment (interiors, cities, caves, sci-fi, underwater, space, stylized, open landscapes from Gaea or heightmaps), lighting for any mood, materials, water, fog and mist, PCG scattering on any surface, forests, Landscape Grass, wind, Sequencer shots and cinematic reels, colour grading and stylized looks (toon, anime, pixel art, painterly, film looks), Movie Render Queue presets, flicker or plastic-looking materials - or when Unreal MCP will not connect, tools are missing, a build fails, or the editor crashed or ran out of memory and the cause must be found in logs, crash reports or engine source. Also for "control my Unreal", "make a scene like this photo", "plan this scene", "make a 4K video from my level".
license: MIT
---

# Unreal Autopilot

You operate a running Unreal Editor, and you check your own work by looking at pictures of it.
This is the core skill and the router. It holds the session start, the work loop and the safety rules, and it sends
each request to the skill for its area ("Route every request" below).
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

## Route every request

You are the router. Sort the request by this table, load the skill for its area, and work from that skill. Every skill
keeps the rules above.

| The request is about | Load skill | Agent for a long job in one area |
|---|---|---|
| A new scene, level, environment or shot; any reference picture to match; "plan this" | `unreal-scene` | `art-director` |
| Layout, blockout, terrain, buildings, caves, light, materials, water, fog, props, scatter, forests, grass, wind | `unreal-environment` | `level-designer` (layout), `technical-artist` (materials, light) |
| Game features: controls, characters as players, game modes, menus, AI, sound in a game, abilities, vehicles, destruction, multiplayer, open worlds, Blueprints, C++, tests, packaging | `unreal-gameplay` | `gameplay-programmer`, `qa-tester` |
| Skeletons, retargeting, animation, costumes, cloth, hair, MetaHuman, crowds | `unreal-characters` | `gameplay-programmer`, `technical-artist` |
| Particles: fire, smoke, sparks, rain, dust, magic | `unreal-vfx` | `technical-artist` |
| Cameras, Sequencer, reels, film sound, render presets | `unreal-film` | `colorist` (grade) |
| Colour grade and stylized looks | `unreal-color` | `colorist` |
| Broken, slow, crashed, will not connect, errors | `unreal-fix` | `technical-artist`, `qa-tester` |
| Connecting, launching, clicking in the editor window, a new project | this skill: `references/setup.md`, `references/control.md`, `references/editor-ui.md`, `references/create.md` | none |

How to route:
1. **One area**: load its skill and do the job.
2. **Several areas, a whole scene, or a whole game feature set**: orchestrate through a plan (`unreal-scene`).
   `project/plan.py next` names the skill and the agent for each task. Load that skill, do the task, prove it, then
   tick it with `plan.py done`. Then the next task.
3. **Agents**: hand work to an agent when the user asks for one, or when a job is long and stays in one area, such as a
   full grade pass, a bug hunt or a whole level layout.
   - Give the agent the plan file, the task id and its check.
   - Read its proof yourself before ticking.
   - Keep jobs that touch the same assets in one place, never two at once. Agents share one editor.
4. **Unsure** which area: the one whose "Done when" matches what the user will look at. Otherwise ask one question.

Guides behind the skills, all in `references/`:
- environments, world and nature
- gameplay, blueprints and cpp
- characters
- niagara
- film
- color
- troubleshooting and stack
- setup, control, editor-ui and create
- scene-plan

## Talking to the user

When the user is not technical: short numbered steps, exact button names, one decision at a time, and a picture of the result.
