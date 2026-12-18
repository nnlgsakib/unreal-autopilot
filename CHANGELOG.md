# Changelog

## 0.10.0 (2026-12-18)

- The main skill is now a router. It sorts each request and loads the skill for its area:
  - `unreal-scene`
  - `unreal-environment`
  - `unreal-gameplay`
  - `unreal-characters`
  - `unreal-vfx`
  - `unreal-film`
  - `unreal-color`
  - `unreal-fix`

  Each skill names its guides, scripts, the agent for long jobs, and what "done" means. Claude Code can also pick these skills by itself from the request.
- Work across several areas runs through the scene plan. Each task kind names its skill and agent, and `plan.py next` prints them. New kinds: `gameplay`, `test`, `fix`.
- Each agent loads the core skill and its area skill.
- New offline check: every skill, agent and task kind the router names exists.

## 0.9.0 (2026-12-16)

- Scene plan: a scene, level or reference picture now starts with a plan the user approves (`references/scene-plan.md`):
  - creative direction
  - every piece sorted by where it comes from: in the project, Fab, Sketchfab, modelled here, outside CG work, by hand, materials, particles, light, atmosphere, sound, grade
  - small tasks, each with a check
- `project/plan.py` checks the plan, writes the page for the user, gives the next task, and ticks a task only with proof and in order.
- New `art-director` agent and `/unreal-plan` command.

## 0.8.0 (2026-12-16)

- Enemies and NPCs: `game/enemy.py`, an AI controller that chases the player along the navigation mesh.
- Game sound: `game/sound.py` builds MetaSounds from Python, with 3D falloff.
- Abilities: `game/ability.py` sets up the Gameplay Ability System from Blueprints: an effect, an ability, and granting it to a character.
- Vehicles: `game/vehicle.py` makes a drivable Chaos car with controls, camera and game mode.
- Destruction: `game/destructible.py` makes meshes fractured with Dataflow.
- Open worlds: `game/open_world.py` makes a World Partition level with Data Layers.
- Multiplayer: test with a listen server and a client in one editor.
- Performance: `project/perf.py` gives frame-time statistics.
- Source control: `project/git_setup.py` sets up git with LFS.
- Guide: what Python cannot do in 5.8:
  - Behavior Trees and StateTree
  - Mutable
  - cloth weight maps
  - hair without a groom
  - the Motion Matching node
  - MetaHuman builds without rigging

## 0.7.0 (2026-12-15)

- Gameplay: `game/starter.py` makes player controls, a character with a camera, a game mode and a save game. `game/ui.py` makes a HUD and a main menu.
- Automated tests: `game/functional_test.py` and `project/run_tests.py`, which runs tests in a hidden editor.
- `project/package.py` packages a build with BuildCookRun. Not tested yet.
- Specialist agents: level designer, gameplay programmer, technical artist, QA tester. Slash commands: `/unreal-status`, `/unreal-shot`, `/unreal-save`.
- `ROADMAP.md` is ticked only by tests (`tests/roadmap.py`).
- Fixes:
  - The bridge crashed the editor when a console command ran in Play mode.
  - Toolset errors were hidden.
  - Input events listened to a same-named action of another folder.

## 0.6.0

- Colour grading: `look/grade.py` with 16 looks and stylize passes, `pictures.py scopes`, and the `colorist` agent.
- Characters: retargeting, costumes, characters acting in film shots.
- Film: phone aspect ratio, sub-sequences, clay render presets. The bridge never runs Python inside a running script.

## 0.5.0

- Any environment, not only open landscapes. Cave builder, water bounce light, floating props.
- Editor window control, Blueprints, C++, new projects, engine-source debugging, Niagara guide.

## 0.1.0

- First release: MCP connection, the `ue.py` command line, the Python bridge, and recipes for landscapes, PCG and Sequencer films.
- Fixes:
  - Out-of-memory crash in long renders.
  - A stopped render can be continued.
