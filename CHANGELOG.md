# Changelog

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
