# Connect to Unreal

Needs Unreal Engine 5.8 or newer (the MCP server is an experimental engine plugin) and Python 3.9+ outside the editor.

## First time

1. Ask the user to enable two plugins and restart the editor: **Model Context Protocol** (`ModelContextProtocol`) and **All Toolsets** (`AllToolsets`). With only the first, the server runs but has no tools. For films also **Movie Render Queue** (`MovieRenderPipeline`).
2. In the Unreal console: `ModelContextProtocol.StartServer`. The address is `http://127.0.0.1:8000/mcp`.
3. To start it with every launch, put this in `<Project>/Saved/Config/WindowsEditor/EditorPerProjectUserSettings.ini` while the editor is closed. Ask first, it is a config file.

```ini
[/Script/ModelContextProtocolEngine.ModelContextProtocolSettings]
bAutoStartServer=True
ServerPortNumber=8000
ServerUrlPath=/mcp
```

4. This plugin already tells Claude Code where the server is. For another port, set the environment variable `UNREAL_MCP_URL` before starting Claude Code. `ue.py` reads the same variable.
5. Check: `python ue.py status` must show `"mcp": "answering"`. In Claude Code, `/mcp` should list `unreal-mcp` as connected. Reconnect there if the editor was started later.

## The bridge

`python ue.py bridge` types one `py` command into the console box of the editor window. From then on it answers requests from `<Project>/Saved/Autopilot/`. It ends when the editor closes, so start it once per editor session. If typing fails, ask the user to paste this into the Unreal console: `py "<SCRIPTS>/bridge.py"`.

It runs any Python that is put into that folder, so any program on this computer that can write to the project folder can run code in the editor. `python ue.py bridge-stop` ends it.

## Launch the editor yourself (only when the user agreed)

Check first that none is running. Windows:

```powershell
Start-Process '<Engine>\Binaries\Win64\UnrealEditor.exe' -ArgumentList '"<Project>.uproject" /Game/Maps/MyLevel -ModelContextProtocolStartServer'
```

Then repeat `ue.py status` until it answers. A big level can take minutes.

## After every editor restart

- Window references (`tb4`, `b12`) are new. Take a new snapshot.
- The bridge and all console values are gone.
- The Movie Render Queue window is empty. Run `film/make_render_presets.py` again.
- The log may be `<Project>_2.log`. `ue.py log` always picks the newest.
- Landscape grass grows back over a minute or more.
- Reopen the sequence: `animation_toolset.toolsets.sequencer.SequencerTools`, tool `open_sequence`, with `{"sequence": {"refPath": "/Game/Path/LS.LS"}}`.
