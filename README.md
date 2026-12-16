# Unreal Autopilot

A Claude Code plugin that lets Claude work in your running Unreal Editor like a developer: make a new project, write Blueprint logic and C++, click and type in editor panels, build a landscape, grow a forest, light a sunset, set up camera shots and prepare a 4K render. Claude takes pictures of the viewport and checks its own work, and when something breaks it reads logs, crash reports and the engine source to find the cause.

It comes from building one real project with Claude: an 8 x 8 km alpine lake at sunset and an 11-shot, 4K, 60 FPS film.

> Community project. Not made or endorsed by Epic Games or Anthropic. Unreal Engine is a trademark of Epic Games.

## What is inside

| Part | What it does |
|---|---|
| **MCP connection** | Connects Claude Code to the MCP server that ships with Unreal 5.8 |
| **Skill** | How to work safely in the editor, plus guides for: any environment (interiors, cities, caves, sci-fi, underwater, space), gameplay (player controls, character and camera, game mode, save games, menus and HUD, enemies, automated tests), characters (skeletons, retargeting, animation, costumes, cloth, hair, MetaHuman), colour grading and stylized looks (with a `colorist` agent), control, editor window, Blueprints, C++, Niagara effects, new projects and assets, world, nature, film, troubleshooting, and digging through the engine stack |
| **Agents** | Specialists Claude can hand work to: `art-director` (plans a scene from a request or reference picture and builds it task by task), `colorist` (grading by colour scopes), `level-designer`, `gameplay-programmer` (proves features in Play mode), `technical-artist` (materials, effects, performance), `qa-tester` (plays through, reports bugs with evidence) |
| **Slash commands** | `/unreal-plan` (scene plan progress and next task), `/unreal-status`, `/unreal-shot` (picture of the viewport, described), `/unreal-save` (saves everything without dialogs) |
| **`ue.py`** | Command line control: status, tools, Python, console, screenshots, log, clicking and typing in the editor window (`ui`), engine folders (`engine`), C++ builds (`build`), plugins (`plugin`). Works even when the MCP connection of your chat is down |
| **`bridge.py`** | Small helper inside the editor that gives full Unreal Python and returns results |
| **`new_project.py`** | A new Blueprint or C++ project from the engine's Blank template, with MCP and all toolsets already on |
| **Recipes** | PCG scatter on landscapes or any surface (floors, roofs, caves, ceilings), cave builder (walls, roof opening with sun shaft, water, fog), ripple light bounced from water onto walls, Gaea maps to Unreal, nature masks, grass types, lake mist, opening cloud, film reel from a shot list, render presets, "can you see the end of the map" check, flicker measurement |

The plugin does not contain the MCP server itself. That is part of Unreal Engine.

## You need

- Unreal Engine **5.8** or newer
- Claude Code
- For C++: Visual Studio 2022 with "Game development with C++" and the .NET Framework 4.8 SDK
- Python 3.9 or newer. `numpy` and `Pillow` for the map and picture tools, `ffmpeg` for flicker checks
- Windows for `ue.py front` and screen recording. The rest has no Windows-only parts, but was only used on Windows

## Install

In Claude Code:

```
/plugin marketplace add nnlgsakib/unreal-autopilot
/plugin install unreal-autopilot@unreal-autopilot
```

In Unreal:

1. Open **Edit > Plugins**. Turn on **Model Context Protocol** and **All Toolsets**. For films also **Movie Render Queue**. Restart the editor.
2. Type this in the console at the bottom of the window: `ModelContextProtocol.StartServer`
3. In Claude Code, run `/mcp` and check that `unreal-mcp` is connected.

Other port: set `UNREAL_MCP_URL`, for example `http://127.0.0.1:8123/mcp`, before you start Claude Code.

## Use

Just ask. For a scene, a level or a reference picture, Claude first shows a plan and waits for your yes:

1. Creative direction: mood, time of day, light, colours, camera, what the eye sees first.
2. Every piece of the scene, sorted by where it comes from:
   - already in your project
   - from Fab
   - from Sketchfab
   - modelled in Unreal
   - outside CG work (Blender, Gaea, Substance)
   - steps you do by hand
   - materials, particles, light, fog, sound and grade
3. "Waiting on you": what you need to download or click.
4. Small tasks in order. Each one has a check: a picture, a measurement or a clean log. A task is ticked only with that proof, one at a time. The plan is saved in `<project>/Plans/`, so the next session continues where this one stopped.

Examples:

- "Build a landscape from the Gaea maps in this folder"
- "The sand looks like plastic, fix it"
- "Make a 30 second 4K reel of this level, start with a cloud moving away"
- "Why does Unreal crash when I render?"
- "Build a rainy neon street at night like this picture"
- "Make a cave with torches and dust in the light"
- "Make a new C++ project with a door that opens when the player walks up"
- "Read the logic of BP_Enemy and make it patrol between two points"
- "Open Project Settings and turn on ray traced shadows"
- "Make a big fire with sparks, smoke and a light that flickers"

Or call it directly: `/unreal-autopilot:unreal-autopilot`

## Safety

- Claude is told to ask before it changes config files, restarts the editor, installs assets, deletes work or starts a render. Keep backups anyway.
- `ue.py bridge` refuses to start during a Movie Render Queue render.
- The bridge runs Python files handed to it through `<Project>/Saved/Autopilot`. Any program that can write to that folder can use it while it runs. Stop it with `ue.py bridge-stop`, or close the editor.
- Everything runs on your computer. The plugin sends nothing to other services. Claude itself sees what it reads, including screenshots.

## What was tested

| Part | State |
|---|---|
| Recipes in their original form | Used for the real project on Unreal 5.8.4, Windows 11 |
| `prepare_maps.py`, `make_biome_masks.py` | Output identical to the original scripts |
| `edge_check.py` | Same results as the original on 11 shots |
| `ue.py status`, `describe`, `log`, `bridge`, `py`, `bridge-stop`, `front` | Run against a live editor |
| `bridge.py` | Ran live: filled the render queue, opened Sequencer |
| Continuing a stopped render (`make_render_presets.py FRAME`) | Same steps ran live in the original project; continued a 4K render from frame 1740 |
| `ue.py engine`, `new_project.py` | Run on a real Unreal 5.8.4 install; the made project matches the engine template |
| `ue.py build`, Live Coding, `cpp.md` example class | Full build of a new C++ project, then the guide's `ASpinningActor` added with Live Coding in the open editor, placed, and turning in Play mode |
| `new_project.py` opened in the editor | MCP started by itself, all toolsets loaded |
| `ue.py ui` | All ten actions ran live: windows, find (with `--source`), click, type, key, select, hover, drag, shot, wait |
| Blueprint guide | Blueprint made, logic written as text, compiled, placed; Play mode printed the expected lines |
| Niagara guide, `niagara_inspect.py` | System from a template, emitter added, values, HLSL expression, user parameter and link set, placed copy changed, sparks seen in the viewport |
| `scatter.py`, `volume.py`, `grass_type.py`, `lake_mist.py` | Ran live on a test landscape. Found and fixed: scatter spawned nothing (mesh attribute not set), grass type could not be created by the sandbox |
| `scatter.py` with `"surface": "any"` | Ran live in an empty project: crates on floor and table tops only, cones hung from a tagged ceiling. Found and fixed: wrong input pin name on the raycast node |
| `world/cave.py` | Built a sea cave in an empty project from Megascans boulders and compared it with a reference photo: roof opening with sun shaft, open far end, reflections, warm rock. Found and fixed on the way: rocks crossing the tunnel (fixed scale), roof opening blocked (pivots at the base; now cut by traces), white or teal cave (exposure and fog colour) |
| `world/water_bounce.py` | Ran live in the test cave: moving caustic lines on the roof and wall above the sunlit water |
| `build_reel.py`, `make_render_presets.py` (also from a frame), `pictures.py sheet` | Ran live on a two-shot test sequence; no render started |
| `make_cloud.py` | Crashed the editor once on a bad path; now stops with a message first (tested). Cloud bank seen in a test shot, sliding away |
| `character/retarget.py`, `character/dress.py`, `ANIMATIONS` in `build_reel.py` | Ran live in a Third Person template project: UE4 tutorial mannequin animations retargeted onto UE5 Manny and checked against the source playing beside it; costume part follows the body's pose (same hand position); two characters acting in a test shot. Found and fixed: arms lifted (the alignment needs a new retarget pose), reruns made `_RT1` copies, construction script and getter names in the graph language |
| `look/grade.py`, `pictures.py scopes`, `colorist` agent tools | Ran live in a Third Person template project: six colour looks measured against neutral with the scopes, four stylize passes (toon, painting, pixel art, anime) seen in pictures, removed again with `off`. Found and fixed: warm and cold looks were reversed (white balance direction), scrambled stylize passes (screen reads), empty passes (blendable arguments, reused asset names) |
| `ue.py plugin` | Wrote the plugin into a test `.uproject`; the engine's `SetPluginEnabled` tool does not save to disk |

Please open an issue if something fails on your machine.

What is done and what is still missing: [ROADMAP.md](ROADMAP.md). Its boxes are ticked by tests only: `python tests/roadmap.py`, and `python tests/roadmap.py --live PROJECT` in a throwaway Unreal project with the editor open.

Run the checks without Unreal: `python tests/test_tools.py`

## License

MIT. See also [Privacy](PRIVACY.md).
