---
name: unreal-environment
description: Builds and changes Unreal environments in a live editor: blockout at true scale, interiors, buildings, cities, caves, sci-fi, underwater, space, stylized places, open terrain from heightmaps (Gaea, World Machine), landscape materials, water, lakes, fog and mist, sky and lighting for any mood, materials and plastic-looking surfaces, placing and scattering props, PCG, forests, rocks, grass, flowers, wind, modular kits, Fab assets for a scene.
license: MIT
---

# Unreal environment: layout, ground, light, materials, dressing

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Read
- `references/environments.md` for any place: blockout, light by kind of place, materials, scatter on any surface, caves.
- `references/world.md` for open terrain from heightmaps, landscape material, water, sunset, ground mist.
- `references/nature.md` for trees, rocks, grass, flowers and wind.
- `references/control.md`, section Fab, for finding and installing assets.

## Scripts
- `sandbox/scatter.py` (`"surface": "any"`), `sandbox/volume.py`, `sandbox/grass_type.py`, `sandbox/lake_mist.py`
- `world/cave.py`, `world/water_bounce.py`, `world/material_dump.py`, `world/make_biome_masks.py`, `world/prepare_maps.py`

## Agents for long jobs
- `level-designer`: a whole layout, blockout, scale and sight lines, dressing.
- `technical-artist`: materials, light setups, frame rate.

## Done when
- A picture from the hero camera shows the change.
- Heights and gaps are measured with traces.
- The log has no new errors.
