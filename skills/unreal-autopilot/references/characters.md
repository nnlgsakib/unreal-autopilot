# Characters, skeletons, animation, costumes, cloth, hair

Anything with bones: people, animals, monsters, robots, vehicles with moving parts, and plants built as skeletal meshes.
Order: get the mesh in, check its skeleton, give it physics bodies, animate it (copy animations from another skeleton if needed), dress it, then film it or make it playable.

Tested on 5.8 in a Third Person template project: `character/retarget.py` (UE4 tutorial mannequin to UE5 Manny, walk and idle), `character/dress.py` (body plus one part; the part's hand bone sat exactly on the body's), and `ANIMATIONS` in the film builder (two clips in a row on two characters). Cloth, hair, MetaHuman and Mutable below come from the engine source and have not been run yet: say so when you use them.

## Tools that already exist in 5.8

Run `describe_toolset` before first use; the names below come from the engine's Python and C++ sources.

| Toolset | What it does |
|---|---|
| `SkeletalMeshTools` (EditorToolset) | `import_file`, bone names and parents, sockets (add, move, rename), materials, morph targets, physics asset, LODs, bounds |
| `PhysicsAssetToolset` | `CreateFromMesh`, bodies and shapes (sphere, capsule, box), body mode (kinematic or simulated), mass, constraints and their limits |
| `ClothAssetToolset` | Make a clothing asset from a mesh section, assign or remove it, list them, convert to the newer Chaos Cloth Asset |
| `ControlRigTools`, `SequencerControlRigTools` | Build a Control Rig (bones, nulls, controls, graphs); key controls in Sequencer, bake animation onto a rig, load an animation into a rig |
| `SequencerTools`, `SequencerKeyframingTools`, `SequencerImportExportTools` | Sequences, keys, curves, FBX import and export, export a Sequencer take as an Animation Sequence |
| `SequencerAnimMixerToolset` | Layer and blend animations in Sequencer with transitions |
| `MetaHumanToolset` (MetaHumanGenerator plugin) | Create a MetaHuman, set body shape, skin tone, eye colour |
| `DataflowAgent` | Dataflow graphs, used by Chaos Cloth Assets and other procedural assets |

Python, through the bridge, covers the rest: `IKRigController`, `IKRetargeterController`, `IKRetargetBatchOperation`, `SkeletalMeshEditorSubsystem`, `AnimationLibrary`, Mutable's `CustomizableObjectInstance`.

Free test characters without downloads:
- `/Engine/Tutorial/SubEditors/TutorialAssets/Character/TutorialTPP` (UE4 mannequin) with `Tutorial_Idle` and `Tutorial_Walk_Fwd`. These are in every project.
- The UE5 Manny and Quinn with many animations: `Templates/TemplateResources/High/Characters/Content` in the engine folder. Copy the folder into a test project's `Content/Characters`, outside the editor or before opening the project.

## 1. Bring a character in

- FBX: `SkeletalMeshTools.import_file`. Pick the existing skeleton if the character shares one (all Mannequin-based outfits do), or let it make a new one.
- glTF, USD and Alembic (`.abc`, for hair and baked simulations) import through Interchange or `AssetImportTask`. Run `AssetImportTask` with `automated = True`, or a dialog blocks every call.
- Downloaded files are untrusted. Put each in its own new folder and read what is inside before importing.
- Scale: Unreal uses centimetres. A human is about 180 cm tall. Check the bounds after import; 1.8 cm or 18000 cm means the export units were wrong.
- Facing: characters look along +X in Unreal. Rotate the mesh in the import options, not the actor, so animations and sockets agree.
- Check: `get_bone_names`, `get_material_slots`, bounds, and one picture of the mesh in the level.

## 2. Physics bodies

Ragdolls, cloth collision, hit detection and correct shadow bounds need a Physics Asset.
`PhysicsAssetToolset.CreateFromMesh`, then `assign_physics_asset`. Capsules suit limbs. Fix bodies that overlap their neighbours, or the ragdoll explodes. Test it in Simulate and watch the result. See `environments.md`, "Floating props", for the Simulate-and-record method.

## 3. Animation from another skeleton (retargeting)

`character/retarget.py` copies animations between any two humanoid skeletons: UE4 and UE5 mannequins, MetaHuman, Mixamo, Daz, and most game characters.

```
python ue.py py character/retarget.py '{"source": "/Game/A/SK_Source", "target": "/Game/B/SKM_Target", "anims": ["/Game/A/Anims"], "folder": "/Game/Retargeted"}'
```

It makes an IK Rig per mesh with Unreal's automatic setup, a retargeter with chains matched by name, lines up the target's arms with the source pose, and writes retargeted copies.
- `source_known: false` means Unreal did not recognise that skeleton. Name its chains by hand (`IKRigController.add_retarget_chain`, start and end bone), then run again.
- `chains_without_partner` lists limbs that will not move. Map them with `IKRetargeterController.set_source_chain`.
- The script lines the target's rest pose up with the source's in a new retarget pose called `Aligned`; the default pose cannot be changed. Without that, a T-pose source on an A-pose target lifts every arm.
- From the UE4 to the UE5 mannequin, eight `...Metacarpal` chains have no partner. That is normal: UE4 has no metacarpal bones, and the fingers still move.
- A rerun replaces its own results. Before it overwrote, the batch tool added copies named `_RT1`.
- **Compare with the source before fixing anything.** Play the source on its own mesh next to the target in the same shot (`ANIMATIONS` with both actors). In the test, arms reaching forward looked like a broken retarget, but the engine's tutorial clips are a rifle walk and a rifle idle.
- Feet that slide or sink: set the IK goals in the IK Rig. Arms through the body: compare the two rest poses.

Same skeleton but different proportions needs no retargeting. Use the animation directly, or set up compatible skeletons in the Skeleton asset.

## 4. Animate

- **A film shot:** set `ANIMATIONS` in the shot list, as `(actor label, animation, first frame, end frame)`, and `film/build_reel.py` adds animation tracks. For hand animation, add a Control Rig track (`SequencerControlRigTools`), key the controls, then bake.
- **A looping background character:** set Animation Mode to "Use Animation Asset" with looping on (`dress.py` does this with `"anim"`). It plays in Play mode. In the editor, `play_animation` on a placed actor showed only the rest pose, so look at motion through Sequencer.
- **A playable character:** make an Animation Blueprint from the skeleton with a state machine (idle, walk, run, jump) or Motion Matching (PoseSearch plugin) for large animation sets. Give it a Character Blueprint with input. `blueprints.md` covers writing the graphs.
- **Crowds:** many skinned characters are expensive. For far crowds, bake animation into textures (AnimToTexture plugin) or use Mass. Instanced skinned meshes have a memory limit: see "Many skinned meshes" below.
- **Face:** MetaHumans have a face rig driven by animation curves. Live Link Face on an iPhone, or MetaHuman Animator, records them.
- **Motion capture:** Live Link brings in live data from other software or suits. Record it with Take Recorder, then clean up in Sequencer.

## 5. Costumes and outfits

Choose by what the costume must do:

| Need | Use |
|---|---|
| Fixed outfit, parts skinned to the same skeleton | `character/dress.py`: body plus parts in one Blueprint; parts follow the body's pose |
| Loose prop (sword, helmet, backpack, glasses) | A socket on a bone (`SkeletalMeshTools.add_socket`), then attach a Static Mesh to it |
| Many outfits to switch, mix colours, random crowds | Mutable (Customizable Object). Python: `CustomizableObjectInstance.set_int_parameter_selected_option`, `set_color_parameter_selected_option`, `set_random_values`, then `update_skeletal_mesh_async` |
| Fabric that hangs and moves (skirt, cape, coat tails) | Cloth, below |

```
python ue.py py character/dress.py '{"name": "BP_Hero", "body": "/Game/Hero/SK_Body", "parts": ["/Game/Hero/SK_Shirt"], "anim": "/Game/Hero/Idle", "at": [0, 0, 0, 90]}'
```

- Leader Pose (what `dress.py` uses) is cheapest: parts copy the body's bone transforms and do not run their own animation. Parts need the same bone names. Bones the body lacks stay still.
- Leader Pose cannot be stored as a default value, so `dress.py` writes it into the construction script with the graph language. Two traps there: the graph is called `ConstructionScript` in the text, not `UserConstructionScript`, and getter nodes drop underscores from component names (`Part_Shirt` becomes `Variables|Default|GetPartShirt`). The script names parts with letters and digits only.
- A film's animation track on such a Blueprint drives the body, and the parts follow.
- Body showing through clothes while moving: hide the covered body parts with a material mask, or cut them from the mesh. Do not push the clothes outward.
- Mixing outfits from different shops: retarget or reskin to one skeleton first.

## 6. Cloth

- Quick: Chaos Cloth on a mesh section (`ClothAssetToolset.CreateClothingAsset`, `AssignClothingToSection`). Paint max distance in the Skeletal Mesh editor (zero where cloth is sewn on), and give the physics asset capsules on the legs and body for collision.
- Better: the Chaos Cloth Asset (Panel Cloth, `ConvertClothingAssetCommonToChaosClothAsset`), built in a Dataflow graph from sewn pattern pieces.
- For films, warm the cloth up before the first frame. Movie Render Queue's warm-up frames do this, the same as for mist.
- Cloth jitters when a collision body sits inside its rest shape. Shrink the body, or move the cloth out.

## 7. Hair and fur

Groom (Hair Strands plugin): import `.abc` from Blender or Houdini as a Groom asset, make a Groom Binding to the skeletal mesh, add a Groom component attached to the head. Strands are heavy: use cards or meshes for crowds and far shots. MetaHumans come with grooms.

## 8. MetaHuman

Make one in the editor (MetaHuman Character plugin, or `MetaHumanToolset.create` with body shape, skin tone and eye colour). It comes with face and body rigs, grooms and level-of-detail settings. Retarget other animations onto its body with `retarget.py`. MetaHumans are heavy: one hero is fine, crowds are not.

## 9. Check a character

1. A picture from the front and side, in the T-pose and in motion. Look for stretched skin at shoulders, hips and wrists.
2. Feet on the ground: trace down at each foot (`line_trace_component` or `SystemLibrary.line_trace_single`). Feet sinking or floating by more than 2 cm show in close-ups.
3. In motion: play a few seconds and capture several frames. Sliding feet, popping between animations, and cloth or hair jitter do not show in stills.
4. Log: `ue.py log "Error|Warning.*(Skeletal|Anim|Cloth|Groom|Retarget)" -n 30`.

## Many skinned meshes

The engine's object-space skinning buffer holds 4,194,302 floats. Each skinned component uses bones x 7. Over the limit the log says `Object-space skinning buffer reached max capacity`, and the meshes freeze. Seen with skinned trees in a forest: fewer components and fewer bones fixed it. Crowds hit the same wall. Count before spawning hundreds.

Rendering a second view of the scene (camera preview, a second viewport, a Scene Capture) smeared skinned animation that is driven per frame. Render final video with one view only.
