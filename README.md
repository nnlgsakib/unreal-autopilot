# Unreal Autopilot

A Claude Code plugin that lets Claude work in your running Unreal Editor: build a landscape, make materials, grow a forest, light a sunset, set up camera shots and prepare a 4K render. Claude takes pictures of the viewport and checks its own work.

It comes from building one real project with Claude: an 8 x 8 km alpine lake at sunset and an 11-shot, 4K, 60 FPS film.

> Community project. Not made or endorsed by Epic Games or Anthropic. Unreal Engine is a trademark of Epic Games.

## What is inside

| Part | What it does |
|---|---|
| **MCP connection** | Connects Claude Code to the MCP server that ships with Unreal 5.8 |
| **Skill** | How to work safely in the editor, plus guides for control, world, nature, film and troubleshooting |
| **`ue.py`** | Command line control: status, tools, Python, console, screenshots, log. Works even when the MCP connection of your chat is down |
| **`bridge.py`** | Small helper inside the editor that gives full Unreal Python and returns results |
| **Recipes** | Gaea maps to Unreal, nature masks, PCG scatter, grass types, lake mist, opening cloud, film reel from a shot list, render presets, "can you see the end of the map" check, flicker measurement |

The plugin does not contain the MCP server itself. That is part of Unreal Engine.

## You need

- Unreal Engine **5.8** or newer
- Claude Code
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

Just ask:

- "Build a landscape from the Gaea maps in this folder"
- "The sand looks like plastic, fix it"
- "Make a 30 second 4K reel of this level, start with a cloud moving away"
- "Why does Unreal crash when I render?"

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
| `ue.py status`, `describe`, `log` | Run against a live editor |
| `bridge.py`, and the general versions of the sandbox and film scripts | **Not yet run in a live editor.** Checked with stand-ins and against the real tool inputs |

Please open an issue if something fails on your machine.

Run the checks without Unreal: `python tests/test_tools.py`

## License

MIT. See also [Privacy](PRIVACY.md).
