---
name: unreal-color
description: Colour grades an Unreal scene or film and makes stylized looks: matching a reference picture or film look, exposure, white balance, colour casts, LUTs, teal and orange, noir, vintage, cyberpunk, toon or cel shading, anime, ink outlines, pixel art, painterly. Measures with colour scopes.
license: MIT
---

# Unreal colour: grade and looks

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Read
- `references/color.md`

## Scripts
- `look/grade.py`
- `film/pictures.py scopes`, `film/pictures.py sheet`

## Agent for long jobs
- `colorist`

## Done when
- The scopes of the picture match the target within the agreed amount.
- Before and after pictures sit side by side.
- The look can be removed with `{"off": true}`.
