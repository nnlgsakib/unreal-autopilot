# Niagara effects, simple to very complex

Five toolsets, all under `NiagaraToolsets.`: `NiagaraToolset_System` (build and edit, about 45 tools), `_Assets` (find modules), `_Component` (effects placed in a level), `_Blueprint` (wrap an effect in an actor), `_Info` (enum values). Run `describe_toolset` on each before first use. Their C++ is in `<engine>/Plugins/Experimental/Toolsets/NiagaraToolsets` and the data formats in `<engine>/Plugins/FX/Niagara/Source/NiagaraEditor/Public/NiagaraExternalSystemEditorUtilities.h` (`ue.py engine` gives the folder).

**Load Epic's own Niagara guides first:** `AgentSkillToolset.ListSkills`, then `GetSkills` for the Niagara ones: fundamentals, renderers, custom HLSL, optimization, level placement, Blueprint interop, cleanup. They are short and written for agents. This guide adds the workflow around them.

## Read an effect before changing it

`python ue.py script SCRIPTS/sandbox/niagara_inspect.py '{"system": "/Game/FX/NS_Fire.NS_Fire"}'` returns, in one short answer: user parameters, each emitter with sim target and renderers, compile state, and stack errors.

For detail, the tools themselves:

| Need | Tool |
|---|---|
| First look | `GetSystemSummary` |
| Every module of one emitter, in order | `GetEmitterTopology`, together with `GetEmitterInputValues` (topology has no values) |
| One module's inputs and their meaning | `GetModuleSchema`, `GetModuleInputValues` |
| A value that is computed by a chain of dynamic inputs | `GetDynamicInputChain` (follow it to the end before you decide anything) |
| Emitter, system, renderer settings | `GetEmitterData`, `GetSystemData`, `GetRendererData`; the field lists: `GetEmitterSchema`, `GetSystemSchema`, `GetRendererSchema` |
| What it uses | `GetSystemDependencies` |
| Is it broken | `GetSystemCompileState`, `GetStackIssues`; `ApplyStackIssueFix` applies the fix the editor offers |

Places in a system are given as a stack reference: system, emitter name, script name, module name, renderer index, input name path. **Copy references from the answers of topology tools** instead of writing them by hand; names must match exactly, including module instance names like `Add Velocity 001`.

## Build a new effect

1. **Start from a template, never from zero.** `CreateNiagaraSystem` with a template system, then `AddEmitter` with template emitters. Engine templates:
   - Systems: `/Niagara/DefaultAssets/Templates/Systems/` `SimpleExplosion`, `RadialBurst`, `DirectionalBurst`, `AttributeReaderTrails`
   - Emitters: `/Niagara/DefaultAssets/Templates/Emitters/` `Fountain`, `SimpleSpriteBurst`, `OmnidirectionalBurst`, `DirectionalBurst`, `ConfettiBurst`, `UpwardMeshBurst`, `HangingParticulates`, `BlowingParticles`, `SingleLoopingParticle`, `LocationBasedRibbon`, `DynamicBeam`, `StaticBeam`, `RecycleParticlesInView`, `Minimal`
   - Worked examples of single techniques: `/Niagara/DefaultAssets/Templates/BehaviorExamples/` (ribbons, mesh orientation, sprite facing, SubUV flipbooks, spawn groups, attribute use, render targets, audio)
   - Fire, smoke, explosions and liquids that are real simulations: the **Niagara Fluids** plugin (`/NiagaraFluids/Templates/Gas/2D|3D/Systems/` `Grid3D_Gas_Fire`, `Grid3D_Gas_Smoke`, `Grid3D_Gas_Explosion`, `Grid3D_Gas_DustExplosion`, ...; `/NiagaraFluids/Templates/Liquid/` `Grid3D_Flip_Pool`, `Grid3D_Flip_Splash`, shallow water). It is off by default: ask the user before enabling it.
2. **Find modules:** `FindNiagaraScripts` (by name, usage, folder; search `/Niagara/` and `/NiagaraToolsets/`, not only one folder) and `GetModuleSchemaFromAsset` to read inputs before adding.
3. **Add and set:** `AddModule`, `SetStackInputData` (a value, a link to a parameter, an HLSL expression or a dynamic input; `GetAvailableDynamicInputs` lists those), `AddSetParametersModule` for plain attribute writes, `SetModuleEnabled`, `RemoveModule`.
4. **Draw it:** `AddRenderer` (sprite, mesh, ribbon, light, decal, component), then `SetRendererData` with fields from `GetRendererSchema`.
5. **Expose controls:** `AddUserVariables` (`User.` parameters: colour, size, spawn rate, wind). They are what Blueprints, Sequencer and level instances change.
6. **Check after every few edits:** `GetSystemCompileState` and `GetStackIssues`. Open the system once in the editor (`EditorAppToolset.OpenEditorForAsset`): some stack errors only appear then.
7. **Look at it:** place it (`SceneTools.add_to_scene_from_asset`), frame it with `SetCameraTransform`, wait a few seconds, `CaptureViewport`. A burst needs a picture at the right moment: let a Sequencer track or `ue.py frame` decide the time instead of hoping.

## Input formats that work (tested on 5.8.4)

- Stack reference: `{"system": {"refPath": "/Game/FX/NS_Fire.NS_Fire"}, "emitterName": "Sparks", "scriptName": "EmitterUpdateScript", "moduleName": "SpawnRate", "inputNameStack": ["SpawnRate"]}`. Script names: `EmitterSpawnScript`, `EmitterUpdateScript`, `ParticleSpawnScript`, `ParticleUpdateScript`. Module and input names exactly as `GetEmitterTopology` prints them (`InitializeParticle`, `Lifetime Min`).
- `SetStackInputData` `inputData` is `{"struct": {"refPath": KIND}, "value": {...}}`:

| KIND | value |
|---|---|
| `/Script/Niagara.NiagaraFloat` (also `NiagaraInt32`, `NiagaraBool`) | `{"value": 400}` |
| `/Script/CoreUObject.Vector3f`, `LinearColor`, `Vector2f`, `Rotator`; `/Script/Niagara.NiagaraPosition` | `{"x":..}` or `{"r":..,"g":..,"b":..,"a":..}` |
| `/Script/NiagaraEditor.NiagaraExt_StackInputData_HlslExpression` | `{"hlslExpression": "200 + 100 * sin(Engine.Time)"}` |
| `/Script/NiagaraEditor.NiagaraExt_StackInputData_Linked` | `{"linkedVariable": {"name": "User.SparkRate", "type": {"classStructOrEnum": {"refPath": "/Script/Niagara.NiagaraFloat"}}}}` |
| `..._StackInputData_DynamicInput`, `..._Enum`, `..._DataInterface` | `{"dynamicInputAsset": ...}`, `{"enum", "enumName", "displayName"}`, `{"propertyValues": ...}` |

- `AddUserVariables`: `{"system": ..., "variablesToAdd": [{"name": "SparkRate", "description": "...", "type": {"classStructOrEnum": {"refPath": "/Script/Niagara.NiagaraFloat"}}, "defaultValue": {"struct": {"refPath": "/Script/Niagara.NiagaraFloat"}, "value": {"value": 300}}}]}`. The name gets `User.` in front by itself.
- Per placed copy: `ActorTools.get_components` on the Niagara actor gives `NiagaraComponent0`; then `NiagaraToolset_Component.SetVariable` with `{"component": ..., "variable": {"name": "User.SparkRate", "type": ..., "value": ...}}`.
- `GetSystemCompileState` right after an edit says `bIsCompiling: true`; ask again a moment later.
- Picture: `ue.py shot FILE --wait 3` (the bridge). `CaptureViewport` needs a full `captureTransform`.

## How complex effects are made

Big effects are layers, each an emitter (or one emitter with several renderers):

| Layer | Usual way |
|---|---|
| Hot core, flash | Sprite with high emissive colour, very short life; one Light renderer particle |
| Sparks, embers | GPU sprites, velocity-aligned, drag, gravity, collision |
| Smoke | Large soft sprites with a SubUV flipbook, slow growth, curl noise, lit translucent material; or a Niagara Fluids gas grid for close-ups |
| Debris | Mesh renderer, mesh array for variety, rotation forces, collision |
| Trails | Ribbon renderer, or the `AttributeReaderTrails` system reading another emitter |
| Shock wave, scorch mark | Mesh ring with distortion material; Decal renderer |
| Secondary bursts on impact | Collision events or an Attribute Reader on the first emitter |

Tools for behaviour beyond the standard modules:

- **Custom HLSL** in an input: one expression, CPU and GPU safe functions only (the custom HLSL skill lists them).
- **Data interfaces**: spawn from a skeletal or static mesh surface, sample curl noise, collision, render targets, audio spectrum. Schemas with `GetDataInterfaceSchema`.
- **Simulation stages and grids** (Grid2D/Grid3D): flocking, fluids, cellular effects. GPU only. Start from a Niagara Fluids or `BehaviorExamples` asset that already has the stages.
- **Scratch pad modules** (your own module graphs) and **Niagara Data Channels / lightweight emitters** are not supported by the toolset. Build scratch pads in the Niagara editor (`editor-ui.md`) or ask the user; say so instead of faking it.

## Materials for particles

Make them with `MaterialTools` (see `world.md`): turn on only the usage flags needed (`Used with Niagara Sprites`, `Ribbons`, `Mesh Particles`), read colour with `Particle Color`, per-particle values with `Dynamic Parameter` (index and channels must match the Niagara module, or the values are dropped silently), prefer Masked over Translucent, set Two Sided for cards seen from both sides. Use material instances for variations.

## Use it in a level, a Blueprint, a film

- Level: `NiagaraToolset_Component.SetSystem`, then `SetVariable` for per-instance user parameters.
- Blueprint: `ConstructNiagaraBPWrapperFromSystem` (`NS_Fire` becomes `B_Fire`), or add a Niagara component with `ActorTools.add_component` and drive user parameters from the graph (`blueprints.md`).
- Film: add the system to the Level Sequence and key its user parameters. Effects that must look the same in every render: turn on determinism with a fixed random seed on each emitter (`SetEmitterData`), give looping smoke a warm-up time on the system (`SetSystemData`), and keep Movie Render Queue warm-up frames (`film.md`). The Niagara Sim Caching plugin (on by default) can record a simulation once and replay it.

## Performance

Read Epic's optimization skill. Short version: fewest emitters, GPU only above a few hundred particles, fixed bounds where possible, an Effect Type for distance culling (shared asset: ask before making one), scalability per quality level. Measure in the editor with `stat niagara` and the Niagara debug overlay `fx.Niagara.Debug.Hud 1`, and look at frame time with `stat unit` before and after.

## When it looks wrong

| Symptom | Cause |
|---|---|
| Nothing visible | Emitter disabled, spawn rate 0, bounds too small (culled), material without the Niagara usage flag, wrong space |
| Particles stay at the world origin | Local Space off while the effect should follow the actor, or the reverse. Attachment sets where they start, the space setting what they do after |
| Hue shift does nothing | Base colour is white. Start from a saturated colour |
| Per-particle material value ignored | Dynamic Parameter index or channel does not match the material |
| Flipbook shows the whole sheet | SubUV grid size, the SubUV module and its renderer link must all match |
| Works on CPU, breaks on GPU (or the reverse) | A data interface or HLSL function only exists on one of them |
| Changes in the editor do not show in a render | Asset not saved, or the level instance overrides the user parameter |
| Sparks pass through the floor | Collision module missing, after forces and before the velocity solve |
