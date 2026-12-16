# Any environment: interiors, cities, caves, sci-fi, underwater, space, stylized

The other guides grew out of one outdoor valley. This one is the general method. Terrain from heightmaps is only one way to get ground (`world.md`).

## The method, for every kind of place

Make the scene plan first (`scene-plan.md`): it turns these steps into small tasks with checks, and lists what waits on the user.

1. **Reference.** Ask for pictures or describe the target in a few words: place, time of day, weather, mood, camera height. Write down what the eye notices first.
2. **Blockout with simple shapes.** Cubes, cylinders and planes from `/Engine/BasicShapes/` with `SceneTools.add_to_scene_from_asset` (location, rotation, scale in the `xform`). 1 unit = 1 cm: a door is about 210 x 90 cm, a ceiling 270 to 300 cm, a street lane 350 cm, a human eye 160 cm. Get size and composition right before any detail. `PrimitiveTools.add_cube/add_sphere/add_cylinder/add_cone` add shapes to an existing actor (one actor per room or building keeps the outliner tidy).
3. **Camera early.** Put the camera where the picture will be taken (`EditorAppToolset.SetCameraTransform`, or a Cine Camera) and look through it after every step. A place only has to work from where it is seen.
4. **Real assets.** Search the project (`AssetTools.find_assets`), then Fab (`FabToolset`, only what the user owns or free, and ask before installing). Modular kits (walls, floors, pillars) snap on a grid: read one piece's bounds and place the rest by multiples. Never invent meshes; say what is missing.
5. **Light** (below). Most of the look comes from here.
6. **Dressing.** Hand-place hero objects, scatter the rest with `sandbox/scatter.py` (`"surface": "any"` drops objects onto floors, tables, roofs, cave floors or ceilings; `only_tag` limits it to tagged actors), Niagara for life in the air (`niagara.md`), decals for dirt and wear.
7. **Atmosphere and grade.** Fog, Local Fog Volumes, volume materials, Post Process Volume.
8. **Check from the camera**, next to the reference, and fix the biggest difference first.

## Scatter on any surface (tested on 5.8.4)

`scatter.py` with `"surface": "any"` makes a grid of points at the **height of the PCG volume's centre**, jitters it, and casts a ray from each point (`World Raycast` node, input pin `Origins`). Down lands on the first top below: floor, table, shelf, roof, cave floor. Up lands on the first underside above: ceiling, cave roof, bridge. Make the volume the same size as `area_m`, with its centre between floor and ceiling, one storey per volume. `only_tag` sets the ray to need actors with that tag (Actor Tags on the actor). Engine shapes and most meshes have their pivot in the middle, so raise `sink_cm` to stop them sinking halfway.

Tested in an empty project: 81 crates landed only on floor and table tops, 9 cones hung from a ceiling tagged `Ceiling`.

## Ground and shapes without a heightmap

| Need | Way |
|---|---|
| Flat or hand-shaped ground | New landscape from the Landscape mode (user clicks) and its sculpt tools, or plain meshes |
| Rooms, buildings, streets | Modular kit meshes, or blockout cubes replaced later |
| Caves, overhangs, arches, cliffs with holes | Meshes (Fab rock and cave kits, Nanite). A landscape cannot make overhangs |
| Custom shapes by code | Geometry Script (plugin `GeometryScripting`, ask before enabling) or Modeling Mode by hand |
| Repeating along a line: fences, pipes, cables, roads, rails | Spline mesh actors, or a PCG graph with a `Spline Sampler` node |
| Large repetition: city blocks, rubble, crates, books on shelves | PCG (`scatter.py` with `"surface": "any"`) or Instanced Static Mesh components |

## Caves (tested on 5.8.4 against a sea-cave photo)

`scripts/world/cave.py` builds one from real rock meshes in a new level: walls and roof, a roof opening with a sun shaft, an open far end, ledges, water, sun, fog and fixed exposure. Start there, then dress by hand. Lessons from building it:

- **Walls from boulders.** Big round boulders (Megascans tested) placed around an oval, 9 to 13 m each, plus an outer layer 1.5 times bigger, close a tunnel. Scale each rock to a target size, not by a fixed factor: a 5 m boulder at 10x crossed the whole tunnel.
- **Rock pivots sit at the base**, not the centre, so placing or testing by position maths is off by metres.
- **Cut openings with traces, not maths.** Cast rays from the sun through the wanted opening and delete every rock they hit (`unreal.SystemLibrary.line_trace_single` works in the editor world on Megascans collision). That gives a clean shaft exactly along the sun.
- **Light:** low sun intensity (20) with a fixed exposure (min = max EV100, about -3), Sky Light 0.5, volumetric fog density 0.02 with dark warm inscattering colour and the sun's Volumetric Scattering Intensity 6. Auto exposure washed the cave white; a bluish fog colour turned every rock teal.
- **Colour:** tint copies of the rock materials (`BaseColor Tint` on Megascans). Keep `Saturation` at 1 or more, or the tint vanishes. Bounce light from lit water tints shaded walls teal; that is real, keep it subtle.
- **Water:** opaque plane, dark blue-green, roughness about 0.035, two slow panning normals at 25%. Mirror reflections of the bright opening sell the shot.
- **The user may fly the viewport while you work.** Set the camera through the bridge right before each picture (`set_level_viewport_camera_info`); `cave.py` does this at the end.
- **Water plugin water body** (tested in the same cave): make a copy of `/Water/Materials/WaterSurface/Water_Material_CustomMesh` and set it as the body's `water_material`. `Absorption` is how far each colour travels (bigger = more of it): the default 10, 150, 350 reads postcard blue; cave sea water looked right at 4, 100, 105 (alpha 8). Keep `Scattering` low (about 0.02, 0.06, 0.06) or shaded water glows like a lit pool. See-through water needs a bottom: lay rocky ground meshes 2.5 to 6 m under the surface.
- **Plants by traces:** trace down onto rock tops and keep hits with normal Z above 0.55 (grass and flowers in sun, ferns on shaded ledges just above the water); trace up from inside the cave and keep normal Z below -0.2 to hang grass and ferns from the roof edge. Plants lit inside the sun beam sell the shot.
- **Dust in the beam:** an unlit (emissive) mote material glows in the shade like fireflies. Default Lit, translucent, lighting mode `Surface Per Pixel Lighting`, with only a trace of emissive, shows motes only where the sun hits (tested).
- **Volumetric fog distance** of about 50 m keeps the shafts inside the cave and stops sunlit fog outside washing the far opening white. Put something sunlit behind the opening (a cliff of big rocks with plants) so it is not empty sky.
- **Find what is on screen:** trace from the camera through the pixel to get the actor. When deleting a rock, also delete plants inside its bounds, or they float.
- **Ripple light on walls** (sun bouncing off lit water): `scripts/world/water_bounce.py`. It finds where the sun lands on the water by traces, puts a spot light there pointing up, and gives it a light function with animated caustic lines projected from that point. The Water plugin's own caustic light functions need pre-generated textures and are black by default. Ripple size `scale` 4 and 220 candelas looked right; a smaller scale makes broad blurry patches.
- **Wet rock at the waterline:** one big decal box over the cave (projecting down), translucent deferred decal, dark base colour, roughness 0.12, opacity from world height (wet to about 40 cm above the water, gone by 110 cm, with a little wobble so the line is not straight).
- **Final polish that helped:** Lumen final gather, reflection and scene quality 2; contrast 1.08; warm highlights and slightly cool shadows; vignette about 0.3 (0.45 crushed the corners); grain 0.12; depth of field f/2.8 focused 26 m; sun temperature 5600 K. Exposure -3.5 EV100 for this cave.
- **Save after every step.** A power cut during this test reset the PC; only the steps after the last save were lost, and one script file written just before was left full of null bytes. Check files with null bytes after any crash.
- **Noise when the camera moves:** catch it, do not guess. Move the viewport camera in a `register_slate_post_tick_callback` for a few seconds and take `ue.py ui shot` (the real viewport, with its motion history) mid-move, then crop the area. In the cave the "noise" was hanging cotton grass and tundra grass: thin pale tufts read as white flakes. Hanging ferns read clean. Film grain also changes every frame; keep it at 0 for moving shots.
- **Water that reacts:** gentle Gerstner waves make the surface move and lap against rocks and break up reflections. The waves asset hides its wave field from Python, so put a `unreal.GerstnerWaterWaves(water_body)` with a `GerstnerWaterWaveGeneratorSimple` (12 waves, wavelength 1.8 to 9 m, amplitude 0.6 to 3.5 cm) straight into the water body's `water_waves`. The water material's rock-contact foam did not show on a custom water body in a cave, whatever its foam values.
- **Lake bed colour:** mossy ground lit through teal water turns neon green. Use a desaturated sandy copy of its material (saturation 0.35) and let a little red through the water (`Absorption` about 22, 110, 115).
- **Floating props (boats, logs, crates) that ride the waves:** use the Water plugin's `BuoyancyComponent`. Tested with a 4 m Megascans rowboat on a custom water body with Gerstner waves:
  - Pontoons can only be set on a class, not on a placed actor ("cannot be edited on instances"). Make a Blueprint with parent `StaticMeshActor`, add the component with `SubobjectDataSubsystem.add_new_subobject(... blueprint_context=bp)`, set `buoyancy_data` on that template, and set `auto_activate` True (it was off).
  - The water only tells the boat on a *begin* overlap. A boat placed in the water at level start gets none, so set `generate_overlap_events_during_level_streaming` True on the Blueprint and `generate_overlap_events` True on its mesh.
  - The engine splits the weight over the pontoons (their shares add up to 1), so total lift is about one sphere's submerged volume (cm³) × `buoyancy_coefficient`. To float half sunk: coefficient = mass × 980 / (2/3 × π × r³). For 250 kg and r 30 cm that is about 4.3; 3.0 sat the keel 10 cm deep.
  - `buoyancy_damp` 1500 and `buoyancy_damp2` 0 settle it without bouncing. Lower the centre of mass (`com_nudge` z -15) and spread the pontoons to the hull sides so it does not roll over. Set `center_pontoons_on_com` False to give pontoon positions in mesh space.
  - Do **not** lock axes (`lock_x_translation` and the others with `DOFMode.SIX_DOF`): the lock joint flipped the boat on its side within a frame. Without locks it stayed within 1 m and stopped.
  - Place it at its settled height and yaw (run Simulate once and read them), or renders open with a settling jolt.
  - Physics does not run in the editor viewport. Test with `LevelEditorSubsystem.editor_play_simulate()` and a slate tick callback that logs the actor's height and tilt from `UnrealEditorSubsystem.get_game_world()`. Play, Simulate and Movie Render Queue all run it.
  - Result: the boat rises and falls about 1 cm and tilts up to 1 degree as swells of 2 to 14 m and up to 6 cm pass. The water did not show inside the hull.
- **Water showing inside a hull:** the water surface is one plane, so it draws inside any boat whose floor is below the waterline. First check the real numbers: trace the hull floor with `line_trace_component` (it returns location, normal, bone, hit; `None` on a miss). A real boat model with floorboards well above its draft needs nothing. If the floor is lower, Single Layer Water may read custom depth: copy `/Water/Materials/WaterSurface/Water_Material` and check the copy has as many nodes as the original and `use_material_attributes` True (one copy came out broken, 16 of 62 nodes), put Break and Make Material Attributes after its output, and feed Opacity Mask from `CustomDepth < PixelDepth - 2 ? 0 : 1`. Then give the boat thin slabs inside the hull, just above the waterline, drawn only into custom depth (`render_in_main_pass` off, `render_custom_depth` on, no shadow, no collision). Tested: interior dry, water outside unchanged.
- **Mooring rope:** `CableActor` at the rock, its end attached to the boat. `attach_end_to` is a `ComponentReference` whose `component_property` is the actor's *property name* (`StaticMeshComponent` on a `StaticMeshActor` child), not the component's object name; check `get_attached_component()` is not None. `end_location` is in the boat's local space, so the rope follows the floating boat. Length 1.08 × the gap gives a natural sag.
- **Baking the floating motion:** run Simulate, record the boat's location and rotation every tick against `GameplayStatics.get_time_seconds` of the game world, then write keys into a Level Sequence transform track (channels in order Location X Y Z, Rotation X roll, Y pitch, Z yaw, Scale) and switch physics off on the placed boat. The motion then plays in the editor and in renders, the same every time.
- Real model tested: an 8 m wooden boat, 350 kg, 8 pontoons of 40 cm along the hull. Lift came out stronger than the one-sphere estimate, so tune the coefficient from one Simulate run: new = old × (submerged volume you got ÷ the one you want). It settled 17 cm deep, rising and falling ±2.5 cm and rocking ±0.4°.
- Still needs hand work: real ivy or vines (none were in the test project), flat stacked ledges, drips with splash rings, a wake or ripple ring around floating props.

## Light by kind of place

Lumen does bounce light and reflections by itself: keep it on. Exposure last, with an infinite Post Process Volume.

| Place | Main light | Fill and mood |
|---|---|---|
| Interior by day | Sun through windows (Directional Light), Sky Light | Rect Lights at windows only if the inside is too dark; exposure lower than outside |
| Interior at night | Rect, Spot and Point Lights where real lamps are, warm 2700 to 3500 K (`use_temperature`) | Emissive materials on lamps; each light needs a visible source, or it looks fake |
| Night city | Street and window lights, emissive signs | Wet ground (low roughness, puddle decals) doubles every light; height fog for glow |
| Cave or mine | Light only from openings and torches | Strong darkness; Local Fog Volumes in shafts of light; Niagara dust |
| Underwater | Directional Light from above, blue-green tint in fog | Exponential Height Fog with high density and blue-green colour, caustics from a light function or decal, particles drifting |
| Space or sci-fi interior | Hard key light, few sources | Sky Atmosphere off in space, black sky, bloom on emissive panels |
| Desert, snow, beach | Strong sun, bright sky | Lower exposure, high specular sparkle only where wet or icy, heat haze or blowing particles |
| Stylized | Fewer, softer lights | Flat or toon materials, strong colour grade |

Useful actor classes for `SceneTools.add_to_scene_from_class`: `/Script/Engine.DirectionalLight`, `SkyLight`, `SkyAtmosphere`, `VolumetricCloud`, `ExponentialHeightFog`, `LocalFogVolume`, `PointLight`, `SpotLight`, `RectLight`, `PostProcessVolume`, `DecalActor`, `CineCameraActor`.

## Materials

- Use the project's or Fab's surfaces. Make a material instance per variation; never edit the originals.
- Scale matters more than detail: a brick 21 cm wide, a floor tile 30 to 60 cm. Check texel size from the camera.
- Break repetition: world-aligned textures, a second tiling size by distance, vertex paint or decals for dirt and wear.
- Connect specular and roughness from the textures; a missing input makes everything plastic (see `world.md`, it applies to every surface).
- Glass, water and other see-through surfaces: Substrate or translucent materials cost a lot; keep them small on screen.

## Performance

Nanite meshes for detailed static geometry, instancing for repeats, few dynamic shadow-casting lights indoors (each costs), and measure with `stat unit` and `stat gpu` from the camera, not from far away.

## Check

From the camera, next to the reference: shapes and composition, light direction and contrast, colour, density of detail, life (particles, movement). Then a moving check for flicker and popping (`troubleshooting.md`).
