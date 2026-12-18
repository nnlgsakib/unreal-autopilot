---
name: unreal-vfx
description: Makes and fixes Unreal particle effects with Niagara: fire, smoke, sparks, explosions, magic, rain, snow, dust in light, fireflies, waterfalls and fluids, and effects that flicker, vanish at distance or cost too much.
license: MIT
---

# Unreal effects: Niagara

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Read
- `references/niagara.md`

## Scripts
- `sandbox/niagara_inspect.py`

## Agent for long jobs
- `technical-artist`

## Done when
- The system plays from the shot camera, seen in a picture and in motion.
- The frame rate stays in budget (`project/perf.py`).
- No compile errors in the log.
