# From level to film

The user presses Render, unless they clearly ask you to. A 4K render uses the whole computer for an hour or more.

## Design the shots

- The first seconds decide. Start with the strongest view or a reveal: a cloud slides away, the camera rises over a ridge.
- One movement per shot: push, rise, glide, or a still camera with a slow zoom. 3 to 6 seconds each.
- Change scale between shots: wide, low in the grass, over the water, close on flowers, mountain, rising wide.
- Move slowly near the ground. Fast only for one dive.
- Focus tells the story: start on a near stem, pull to the distance. 20 to 24 mm for space, 45 mm and longer for mountains.
- Tiny handheld movement (0.05 to 0.15 degrees) near the ground, none in the air.
- Match the user's own screenshots when they send some. Keep every shot they have: only add, and let them choose after rendering.

## Build

1. Copy `film/shots_example.py` into the project as `shots.py` and fill it in. Poses are x, y, z, pitch, yaw.
2. Look for the end of the terrain, outside Unreal: `python film/edge_check.py shots.py height.png --world 8000 --height 2400 --water 100.8 --trees trees.png`. Anything near must be reframed. A few percent beyond 3 km is usually a distant island; check it in a picture.
3. `ue.py py film/build_reel.py shots.py`. It remakes all tracks, so edits made by hand in the sequence are lost; change the list instead. It refuses a sequence it did not make, unless you add `--replace`.
4. Optional opening cloud: `ue.py py film/make_cloud.py /Game/Cinematics/M_OpeningCloud -46 78` (camera pitch and yaw), then set `CLOUD` in the shot list and build again.
5. Look at the start, middle and end of every shot: `ue.py frame N`, then `ue.py shot`.

Phone video (Reels, TikTok, Shorts): `ASPECT = (9, 16)` in the shot list. `build_reel.py` sets the camera filmback and `make_render_presets.py` the sizes (1080 x 1920, 2160 x 3840). The sensor is then only 20 mm wide, so a lens looks much longer than in 16:9: use 14 to 20 mm where the shot must show the surroundings. Tested on a sea cave: 24 mm and up showed only the boat.

Clay version (like Blender's clay or Workbench view): `make_render_presets.py` also makes `MRQ_Clay` (Lighting Only pass: grey models, real light, water turns into a flat grey floor) and `MRQ_ClayWater` (Detail Lighting pass: grey models with normal-map detail, water keeps its colour). Their jobs start unticked. To see them in the editor: `AutomationLibrary.set_editor_active_viewport_view_mode(ViewModeIndex.VMI_LIGHTING_ONLY)` or `VMI_LIT_DETAIL_LIGHTING`. The view mode called `VMI_CLAY` in 5.8 is a debug view with wire lines, not a clay render.

Baked physics (a floating boat recorded into keys) plays inside the film with `SUBSEQUENCES = [(path, first, end)]`.

Find camera spots with line traces from the subject to the camera before writing poses: a rock between them is easy to miss in numbers, and a pose too close to the subject fills the tall frame with it.

Rebuilding while the Sequencer window shows the sequence crashed the editor once (access violation in MovieSceneTools while it redrew deleted bindings). `build_reel.py` now closes the sequence before it clears it.

`create_camera` leaves keys for lens, focus and aperture at the playhead, which make the lens drift during the shot. `build_reel.py` removes them. Do the same if you write your own.

Sound: one audio track per sound. Ask the user about music. You cannot hear it, so say that the levels are not checked.

## Render settings

`ue.py py film/make_render_presets.py shots.py` saves `MRQ_Draft` (1080p, 4 samples) and `MRQ_4K` (3840 x 2160, 8 samples), fills the queue and keeps a copy as `MRQ_Queue`. It starts nothing.

| Setting | Value | Why |
|---|---|---|
| Game Overrides, grass and view distance scale | **1** | The default 50 grows grass on the whole map and fills all memory |
| Flush Grass Streaming | On | Grass is meant to be complete in every frame |
| Cinematic quality switch | Off | It also raises view distance and PCG. `film_quality.py` lists safer values |
| Anti-aliasing | TSR, 1 spatial, 8 temporal samples | Clean leaves, and motion blur from real sub-frames |
| TSR history | 100 % | 200 % made far trees sparkle more and costs memory |
| Warm-up | 60 engine and 32 render frames | Mist, light and wind settle before each shot |
| Path tracing | Never with dense foliage | It hung the graphics card |
| Output | PNG frames and WAV, never MP4 | Finished frames are kept if a render stops. The MP4 output keeps every frame in memory until the end: 1740 frames in 4K used 99 GB and crashed |

Reference point: 8 km forest, 4K, 8 samples, 16 GB card: about 10 GB of graphics memory in stills, 2 to 3 s per frame.

Tell the user: **Window, Cinematics, Movie Render Queue**. Tick the Draft job, untick the 4K job, press **Render (Local)**. Watch the draft, then do 4K. Jobs they add by hand use basic settings, not these presets. During the render: no other heavy programs, and no second view of the level (camera preview, second viewport), which smears wind-animated trees.

## Check a finished render

Join the frames: `ffmpeg -framerate 60 -i reel.%04d.png -i reel.wav -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p -c:a aac -b:a 320k -shortest reel.mp4`. If a render stopped, run `make_render_presets.py` again with the first missing frame. Its jobs use `set_configuration`: Unreal resets a job with a preset origin to the saved preset when the render starts. Closing the render window during warm-up of a job with sound crashes the editor.

Use `ffprobe` on the MP4 for size, frame rate and length. Make a sheet of one frame per second. Look at moving parts for flicker, popping grass, ghost trees and jumps at cuts. Judge noise on the PNG frames, not on the compressed video.
