# When something is wrong

First `ue.py status`, then `ue.py log "Error|Failed|memory|capacity" -n 40`.

## Connection and editor

| Symptom | Cause and fix |
|---|---|
| Cannot reach the server | Editor closed or still loading, or server not started: `ModelContextProtocol.StartServer` |
| Server answers, no toolsets | The `AllToolsets` plugin is off |
| The wrong project answers | Two editors share port 8000. Close one |
| A call never returns | A pop-up window waits for a click, shaders compile, or a long job runs. Look at the window before you repeat the call |
| `_StrictDict.get() does not support a default value` | Sandbox results: use `[]`, or convert with `json.loads(json.dumps(x))` |
| "is required by the function input schema" | Wrong input name. Read `describe_toolset` |
| Answers are cut off | Return less from the script |
| Same screenshot every time | Unreal is in the background. `ue.py front` |
| Log does not change | Old file after a restart. `ue.py log` picks the newest |
| Editor closed by itself | Check free memory and the last lines of the log. Ask the user before starting it again |

## Memory and speed

| Symptom | Cause and fix |
|---|---|
| Memory fills during a render | Grass distance scale 50 in Game Overrides. Use 1 |
| Editor closes during PCG generate | Volume not partitioned, or too little free memory |
| `DXGI_ERROR_DEVICE_HUNG` | Path tracing, or too much graphics memory |
| About 3 FPS with grass | Grass meshes without Nanite at long distance |
| Play mode starts with bare ground | Grass grows slowly; not a fault. Play mode also copies the whole level, so keep it short |

## Picture

| Symptom | Cause and fix |
|---|---|
| Ground looks like plastic | Specular not connected (0.5), one roughness number, bumps fade with distance. See `world.md` |
| Far trees sparkle with single bright dots | Twigs or bark far brighter than the needles. Darken them in a material copy (about 0.35 to 0.85 brightness, 0.6 saturation). TSR, grain and motion blur settings did not fix it |
| Trees smear or ghost in the editor | A selected camera's preview draws the scene twice. Select nothing. Expect the same from scene captures and second viewports |
| Trees do not move | See Wind in `nature.md` |
| Far grass changes colour or gets thin | Card LODs. Use Nanite with Preserve Area |
| Plants pop in a line | Same cull distance for all of them |
| Spiky lake edge from high above | Long tree shadows drawn too coarsely: `r.Shadow.Virtual.ResolutionLodBiasDirectional -2.5` |
| Noisy water reflections | `r.Water.SingleLayer.Reflection.Denoising 1` |
| White wall of fog | Local Fog Volume extinction too high for its size |
| Plants everywhere, also in the lake | The PCG mask reads Alpha instead of Red |
| Lens or focus drifts in a shot | Leftover keys from `create_camera` |
| First frames of a shot look unfinished | Warm-up frames missing |

## How to find a cause

1. Same camera, same frame, `ue.py quality on`.
2. Record a short piece: `film/pictures.py record a.mkv X Y W H`. Measure it with `flicker`.
3. Switch one suspect off with a console value, record again, compare the numbers, put the value back.
4. Change the thing that moved the number. Record again, and look at it moving.

## Crashes from Python scripts

- Check every asset that a script makes or loads before using it. `create_asset` returns `None` for a bad path, and passing `None` into `MaterialEditingLibrary` crashed the editor (access violation in `python311` under `UnrealEditor-MaterialEditor`).
- Git Bash on Windows rewrites arguments like `/Game/X` into `C:/Program Files/Git/Game/X`. `ue.py py` turns them back; for other programs set `MSYS_NO_PATHCONV=1`.
- A crash with only `python311` and `ntdll` in the stack happened once right after `make_render_presets.py` on a freshly opened editor, and did not happen again on the next run. If it repeats, wait until the editor has finished loading before starting the bridge.
