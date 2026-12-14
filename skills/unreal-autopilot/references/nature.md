# Plants, rocks and wind

## Think like nature, not like a scatter tool

Uniform scatter looks fake. Make one mask per species from rules (`world/make_biome_masks.py`):

- Wet hollows: spruce, birch, ferns. Dry ridges: pine, heather. At the treeline: small crooked trees, then none.
- Forests are stands with clearings, young trees along the edges and dead wood inside. Few stands are one species.
- Meadows get only small islands of trees. Flowers grow in patches, not under trees.
- Nothing on cliffs, on snow or in water. Soft edges everywhere.

Put shade, wetness and patchiness into one RGB map and let the ground material read it too, so the ground under a forest matches the forest.

## What places what

| Thing | Tool | Why |
|---|---|---|
| Trees, shrubs, boulders | PCG with masks, partitioned volume | Stays in place, seen from far |
| Grass, flowers, ferns, pebbles | Landscape Grass Type, driven by the material | Only exists near the camera. PCG over kilometres kills the editor |
| A few hero trees and rocks | By hand | Framing |

## PCG

1. Import masks with sRGB off, compression Masks, no mipmaps.
2. `PCGToolset.CreateGraph`, then one `sandbox/scatter.py` run per species.
3. `sandbox/volume.py` with 300 m first. Look. Then the whole map with `partition_cm`.

| Species | Per m² | Scale | Extra |
|---|---|---|---|
| Conifers | 0.01 | 0.7 to 1.3 | Upright |
| Shrubs | 0.01 | 0.6 to 1.2 | Upright |
| Boulders | 0.001 | 0.5 to 3 | Follow the slope, sunk 20 to 30 % |

Traps:

- **Get Texture Data has wrong defaults for masks.** Use Absolute Transform on, scale = half the world in cm, channel **Red** (the default, Alpha, is solid white, so things grow everywhere), Force Editor Only CPU Sampling on.
- Keep by probability: noise -1 to 0 added to the density, then a filter just above 0. A plain threshold cuts hard edges.
- Never resize a volume that has content: it stretches the plants. Delete it and spawn a new one.
- Editing a graph regenerates its volumes by itself, and calling `ExecuteGraphInstance` right after an edit fails. After spawning a volume or changing its parameters, call it yourself.
- Changing a spawner's descriptor through ObjectTools does not refresh it. Change a value on a node before it with `UpdateNode`.
- Whole map: save, free memory (close browsers, reload the level to empty undo), one partitioned volume. Eight species in one unpartitioned volume closed the editor.
- Before regenerating with another grid size, delete the old volume and its partition actors.

## Grass

- `sandbox/grass_type.py` fills a Landscape Grass Type. Connect it in the landscape material to a Landscape Grass Output node, with a weight such as meadow x patchiness x not under trees.
- Real grass at distance needs Nanite with Shape Preservation set to **Preserve Area**. Without Nanite the view dropped to about 3 FPS. With card LODs, far grass changed colour at about 30 m.
- Give varieties different cull distances (150 to 900 m), so they do not all pop at one line.
- Plants appear slowly near a moving camera because the engine builds about one cluster per frame. For a session: `grass.MaxCreatePerFrame 16` and `grass.MaxAsyncTasks 24`; it helps a little. For renders, Flush Grass Streaming does it fully.
- Tint copies of the plant materials, never the originals. Test which channel is brightness, contrast or saturation, because packs differ. Natural grass is less green than you think, and some of it is dry.

## Wind

- Megascans plants follow the engine's global foliage actor (`BP_GlobalFoliageActor_UE5` in the Procedural Vegetation Editor plugin). Hide it in the level, because it has a visible wind sock. Speed 12 is a breeze, 35 is a storm.
- Grass needs a wind distance: `instanceWorldPositionOffsetDisableDistance`, 200 m was good.
- Nanite skeletal trees need the **Instanced Skinned Mesh Spawner**, Nanite Foliage on in the project, and a wind `transformProvider` (`Wind_TransformProvider` from the same plugin) in every spawner's descriptor.
- **Frozen trees:** the log says `Object-space skinning buffer reached max capacity`. The limit is 4,194,302 floats, and each component uses bones x 7. Use a larger PCG grid (fewer components) and leave out trees with thousands of bones.
- Skeletal Mesh Actors cannot use this wind. For single trees use one `InstancedSkinnedMeshComponent` per tree, placed by the component transform, with one identity instance.
- Test quickly with `DynamicWind.OverrideSpeed 35`, then set it back to -1.
