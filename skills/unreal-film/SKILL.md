---
name: unreal-film
description: Films an Unreal level: cameras and lenses, Sequencer shots and sub-sequences, camera moves, cinematic reels, sound tracks for a film, Movie Render Queue presets for 4K or phone formats, clay renders, render problems such as flicker, ghosting, grass missing or memory running out during a render. The user starts renders.
license: MIT
---

# Unreal film: shots, sequences, render presets

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Read
- `references/film.md`
- `references/troubleshooting.md` for flicker, ghosting and render crashes.

## Scripts
- `film/build_reel.py`, `film/shots_example.py`, `film/make_render_presets.py`, `film/film_quality.py`, `film/edge_check.py`, `film/make_cloud.py`, `film/pictures.py`

## Agent
- `colorist` for the grade of the film.

## Done when
- The first, middle and last frame of each shot are seen in pictures.
- Each preset is checked.
- Only the user starts a render.
