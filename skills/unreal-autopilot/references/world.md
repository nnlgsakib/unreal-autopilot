# Open terrain: heightmaps, landscape material, water, outdoor light

For any other kind of place (rooms, cities, caves, underwater, space) start with `environments.md`; the material and light advice here still applies.

## Maps to landscape

1. `python world/prepare_maps.py <raw map folder> --size 8129 --world 8000 --height 2400`. It resizes to a valid size, makes the layers sum to 255 in every pixel, removes water and snow from the plant maps, and prints the import numbers.
2. Valid sizes include 505, 1009, 2017, 4033 and 8129. An 8192 map is **not** valid.
3. Scale X and Y = metres x 100 / (size - 1). Scale Z = height range in metres x 100 / 512. Location Z = half the height range in cm, because mid-grey is zero.
4. Build the landscape **material first**: the import panel lists the layers it finds in the material. Names must match exactly.
5. No tool creates a landscape. Give the user these clicks: Landscape Mode, Manage, New, Import from File, choose the heightmap, then set scale and location (check them after the file is chosen), material, one weight map per layer, Import. Each "create layer info" button opens a window only the user can click.
6. The finished actor's origin is its **corner**. The import panel uses the centre.

| Size | Section | Sections per component | Components |
|---|---|---|---|
| 8129 | 127 x 127 | 2 x 2 | 32 x 32 |
| 4033 | 63 x 63 | 2 x 2 | 32 x 32 |

**Check before anything else:** choose six points with known heights from the image, trace down with `SceneTools.trace_world` (it returns a distance), and compare.

| What is wrong | Cause |
|---|---|
| All heights off by the same amount | Location Z |
| Heights off by a ratio | Scale Z |
| Points swapped or mirrored | Map rotated or flipped |
| Far points miss | Scale X, Y |

After changing the Z scale, save and reload the level. Collision keeps the old scale until then.

Pixel to world for a centred square: `X = (u - 0.5) * width`, `Y = (v - 0.5) * width`. The top of the image is -Y.

## A landscape material that does not look like a game

- Layer Blend node with weight blend, and one set of colour, normal and roughness/occlusion per layer. World-aligned mapping on cliffs.
- Two tiling sizes per layer, blended by distance, plus a macro colour map of the whole terrain: about 35 % near the camera, 80 % beyond 500 m.
- A nature pass in one Custom node after the blend: shade under trees, wetness in hollows, dry patches from noise at three scales, and a dark damp band at the waterline.
- **Connect Specular.** Left empty it is 0.5, and a low sun turns the ground to plastic. Use about 0.12 for dry soil and rock, 0.5 for snow, 0.24 where wet.
- **Never one roughness number per layer.** Use the texture's roughness and occlusion. In Megascans ORM textures, R is occlusion, G roughness, B metal. Sampler type: Masks.
- **Keep bumps at distance.** If the detail normal fades out, far gravel turns into smooth caramel. Blend in the same normal at a larger tiling at about 30 % strength. At full strength the stones look giant.
- Wet only a thin band at the lake: `wet = 1 - smoothstep(water + 4, water + 24 + noise, Z)` in cm, with roughness about 0.62 there.
- Use shared samplers (`SSM_WRAP_WORLD_GROUP_SETTINGS`). A landscape material runs out of its own samplers fast.
- Add improvements as marked nodes at the end (`desc = "MyFix"`), and delete marked nodes at the start of the script. Then the script can run again.

## Water

- A calm lake: plane or Water Body, low roughness (0.03 to 0.08), two slow weak normal maps. Extend it far past the terrain for a clean horizon. Collision off.
- With the Water plugin, turn **Affects Landscape** off, or it reshapes an imported lake bed.
- Grainy reflections on Single Layer Water: `r.Water.SingleLayer.Reflection.Denoising 1`. Keeping it needs a config change, so ask.
- The lake bed shows through shallow water. A calm bed material matters as much as the surface.

## Sunset light

- Directional Light pitch -4 to -8, 300 to 1000 lux, Atmosphere Sun Light on. Sky Atmosphere makes the sunset colour, so do not also tint the sun orange.
- Sky Light with Real Time Capture. Low Exponential Height Fog with Volumetric Fog. Volumetric Cloud with a project copy of its material.
- Exposure last, with a Post Process Volume set to infinite. Then the grade: slightly warm white balance, cool shadows, warm highlights, contrast about 1.1, saturation about 1.08, light grain and vignette, modest bloom, lens flare off.
- Local Fog Volumes: radial extinction is multiplied by the radius in metres. Kilometre-size patches need about 0.001; the default 1 is solid white.
- Lake mist: `sandbox/lake_mist.py`. The volumetric fog distance must reach the far shore, for example 150000. Trees in front of it give real sun rays without extra effects.
- Boxes with volume materials must have collision off, or ground traces hit them.

## Small life in the air

For floating pollen, copy the engine's `HangingParticulates` Niagara template and use a box of about 40 m in front of the camera, not the whole map.
