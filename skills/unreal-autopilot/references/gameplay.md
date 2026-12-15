# Gameplay basics: input, player, game mode, save games

## Start

```
python ue.py py game/starter.py '{"folder": "/Game/MyGame", "camera": "third", "mesh": "/Game/Hero/SK_Hero", "anim_bp": "/Game/Hero/ABP_Hero", "save": {"Score": "float"}, "use_in_level": true}'
```

It makes, in the folder:
- input actions `IA_<Folder>_Move`, `_Look`, `_Jump`
- `IMC_Default`, the key bindings: WASD and arrows, mouse, space, gamepad
- `BP_PlayerController`, which adds the key bindings for the local player
- `BP_PlayerCharacter`, with a camera (`third` puts it on a spring arm behind, `first` at eye height), movement, look and jump
- `BP_GameMode`, which uses both
- `BP_SaveData`, a save game class with the variables you name

`use_in_level` sets the game mode as the open level's GameMode Override in World Settings. This changes the user's level: ask first. For the whole project, set the default game mode in Project Settings > Maps & Modes (a config change: ask).

Add game logic afterwards with the graph language (`blueprints.md`): health, pickups, doors, score.

## Menus and HUD

```
python ue.py py game/ui.py '{"folder": "/Game/MyGame/UI", "hud_for": "/Game/MyGame/BP_GameMode", "menu": {"title": "My Game", "play_level": "/Game/Maps/Level1"}}'
```

- `WBP_HUD`: a score text and a health bar, with the functions `SetScore(Value)` and `SetHealth(Percent)` for game logic.
- `BP_GameHUD` (an Unreal HUD class) puts the HUD on screen. `hud_for` sets it as the HUD Class of that game mode, without changing its graphs.
- `menu` makes:
  - `WBP_MainMenu`, with a title, Play (opens `play_level`) and Quit
  - `BP_MenuHUD`, which shows it with the mouse cursor on
  - `BP_MenuGameMode`, which has no player body

  Set `BP_MenuGameMode` as the GameMode Override in the menu level.
- More widgets: `UMGToolSet` through Python with `unreal.get_default_object(unreal.UMGToolSet).call_method("AddWidget", (wbp, unreal.Button, "Name", parent, -1))`. Its functions are not plain Python methods. Then set properties on `info.widget`, and set layout on `info.slot`.
- Button events: `call_method("BindToEventProperty", (wbp, "OnClicked", "PlayButton", unreal.Button))`. In the graph language the event is called `OnClicked(PlayButton)`. Write it in quotes, `(event "OnClicked(PlayButton)" ...)`, or the brackets break the parser.
- A widget's own variables are read with `Variables|<WidgetBlueprintName>|Get<Name>`, not `Variables|Default|...`.
- To test, in Play mode `unreal.WidgetLibrary.get_all_widgets_of_class(world, cls, False)` finds the widgets on screen, `widget.call_method("SetScore", (7.0,))` calls a function, and `button.on_clicked.broadcast()` clicks a button.

## Enemies and NPCs

```
python ue.py py game/enemy.py '{"folder": "/Game/MyGame/AI", "name": "Enemy", "speed": 400, "chase_radius": 3000, "at": [800, 0, 100], "nav": [0, 0, 0, 5000]}'
```

- `BP_<name>AI` is an AI controller. Every frame, when the player is within `chase_radius` cm, it moves to the player. `BP_<name>` is a character that uses it.
- AI needs a navigation mesh: a Nav Mesh Bounds Volume over the walkable area. `nav` adds one if the level has none, which changes the user's level, so ask first. Press P in the viewport to see the mesh in green.
- A volume added from Python did not update the mesh by itself. It stayed a 1.6 m patch until the console command `RebuildNavigation` ran, so `enemy.py` runs it.
- To check reachability: `NavigationSystemV1.project_point_to_navigation(world, point, None, None, extent)` and `get_random_reachable_point_in_radius(world, origin, radius)`. An enemy placed where the mesh does not reach stands still.
- Behavior Trees and State Trees can only be inspected (`BehaviorTreeTools`, `StateTreeTools`), not edited, from Python or the 5.8 tools. Put the logic in the AI controller's graph, or let the user build the tree and start it with `AI|RunBehaviorTree`.

## Test in Play mode

1. Start Play mode: `LevelEditorSubsystem.editor_request_begin_play()`. It starts on the next frame, so wait a few seconds before the next script.
2. In Play mode, `UnrealEditorSubsystem.get_game_world()` gives the running world, and `GameplayStatics.get_player_pawn(world, 0)` gives the player.
3. Press keys without a person: the console command `Input.+key W` holds W every frame, and `Input.-key W` lets go. For the mouse, use `Input.+key Mouse2D X=5 Y=0`. `Input.+action NAME X=0 Y=1` holds an action directly, but it finds the action by short name only.
4. Measure the effect (position, rotation, a variable), then stop with `editor_request_end_play()`, and wait again.

`tests/live/_gameplay.py` does all of this.

## Facts found in testing (5.8)

- **Input events pick their action by name.** In the node list, every input action called `IA_Move` has the same id, so a new character listened to the template's `/Game/Input/Actions/IA_Move` and ignored its own. That is why `starter.py` puts the folder name in the action names and checks what the character uses at the end.
- The graph language attaches event code only to an event's `then` exit. Input events have `Triggered`, `Started` and `Completed` instead, so their nodes are wired by hand with `create_node` and `connect_pins`. When you read such a graph back, the graph language shows the input events empty even when they are wired.
- A call to a Blueprint's own function, made with `create_node`, can pick a same-named function of another loaded Blueprint. Use engine nodes, or check the pins of the node you made.
- During Play mode `get_editor_world()` returns None. A console command run with no world crashed the editor. The bridge's `console` uses the Play mode world while playing.
- Variables of a save game class must be instance editable, or Python and other Blueprints cannot set them.
- Python cannot reach the Enhanced Input local player subsystem in 5.8 (no `SubsystemBlueprintLibrary`). Use the console commands above.

## Sound

```
python ue.py py game/sound.py '{"folder": "/Game/MyGame/Audio", "name": "Waterfall", "wave": "/Game/Audio/SW_Waterfall", "loop": true, "volume": 0.8, "falloff": [400, 3000], "at": [0, 0, 100]}'
```

- `MS_<name>` is a MetaSound Source, made with the MetaSound Builder from Python: a Wave Player into a volume multiply into the output. A one-shot sound ends by itself through On Finished.
- `falloff` [inner, outer] in cm makes `SA_<name>`, a 3D falloff: full volume inside inner, silent beyond outer. Without it the sound is 2D, for music and interface sounds. `at` places an Ambient Sound that plays it.
- In game logic, use `Audio|PlaySoundatLocation`, `Audio|SpawnSoundAttached` or `Audio|PlaySound2D`.
- Builder facts (5.8):
  - `create_source_builder` returns (builder, on play output, on finished input, audio outputs, result).
  - `create_*_meta_sound_literal` returns (literal, type), so use the first item.
  - The node class for the player is `MetasoundFrontendClassName("UE", "Wave Player", "Mono")`, and the volume node is `("UE", "Multiply", "Audio by Float")`.
  - `MetaSoundEditorSubsystem.build_to_asset` saves the asset.
- Sound for films is in `film.md`.

## Abilities (Gameplay Ability System)

```
python ue.py py game/ability.py '{"folder": "/Game/MyGame/Abilities", "name": "Heal", "attribute": "MyAttributeSet.Health", "amount": 25, "duration": 0, "character": "/Game/MyGame/BP_PlayerCharacter", "start": {"Health": 100}}'
```

- It makes these assets:
  - `GE_<name>`: an effect that adds `amount` to the attribute. `duration` 0 is once, a number of seconds is for that long, -1 is until removed.
  - `GA_<name>`: an ability that commits, applies the effect to its owner, then ends.
  - With `character`:
    - an `AbilitySystem` component with starting values from `DT_<name>Start`
    - a `BPC_<name>Grant` component that gives the ability at BeginPlay
- Activate it in game logic with `TryActivateAbilitybyClass` on the AbilitySystem. Tested: Health 100 became 90.
- Facts (5.8, tested):
  - Attribute sets (Health, Mana...) are C++ only. To try things without C++, use the engine's `AbilitySystemTestAttributeSet`.
  - The component creates the set only when both the set and a starting table are given. Without the table, the attribute does not exist.
  - Set `GameplayModifierInfo` and `FGameplayAttribute` with `import_text`, for example `(AttributeName="Health",Attribute=/Script/Module.Set:Health,AttributeOwner="/Script/Module.Set")`.
  - The ability's event is `"Ability|EventActivateAbility"` in the graph language, and it needs quotes.
  - In Python, read values with `asc.get_gameplay_attribute_value(attribute)`. `GASToolsets.AbilitySystemInspectorToolset` shows the abilities, tags, effects and attributes of an actor in Play mode.
- Gameplay tags (cooldowns, states) are stored in the project config, so ask before adding them.

## Vehicles

```
python ue.py py game/vehicle.py '{"folder": "/Game/MyGame/Car", "name": "Car", "mesh": "/Game/Vehicles/SportsCar/SKM_SportsCar", "front": ["Phys_Wheel_FL", "Phys_Wheel_FR"], "rear": ["Phys_Wheel_BL", "Phys_Wheel_BR"], "use_in_level": false}'
```

- It needs the plugin `ChaosVehiclesPlugin` (`ue.py plugin ChaosVehiclesPlugin`, then restart; ask first). It also needs a skeletal mesh with one bone per wheel and a physics asset.
- The engine's Vehicle content pack has two such meshes. It ships with Unreal, so nothing is downloaded. Add it in the editor with Content Browser > Add > Add Feature or Content Pack > Vehicle. It is also the folder `Templates/TemplateResources/Standard/Vehicles/Content` in the engine; copied to `Content/Vehicles`, it gives `/Game/Vehicles/...`.
- It makes:
  - the wheel classes: front wheels steer, rear wheels have the handbrake, all four drive
  - the car, with a camera behind it
  - the controls: W/S/A/D, arrows, space and gamepad
  - a controller and a game mode that make the car the player
- Tested: holding W in Play drove the car 14 m at up to 23 km/h.
- Facts (5.8, tested):
  - The engine's default torque curve is empty, so the car gets no power at all. The script sets one.
  - The mesh needs Simulate Physics on (`body_instance.simulate_physics`).
  - Compile every Blueprint last, after setting class defaults. A Blueprint that still needs compiling is rebuilt at Play start, and the game mode then came up with the default pawn and controller.
  - Wheels are not seen to spin or steer without an Animation Blueprint of class VehicleAnimationInstance with a Wheel Controller node. That is made in the editor.

## Destruction

```
python ue.py py game/destructible.py '{"mesh": "/Game/Props/SM_Crate", "folder": "/Game/MyGame/Destruction", "pieces": [20, 30], "seed": 7, "at": [0, 0, 300]}'
```

- It makes a Chaos Geometry Collection from the engine's Dataflow template "GC Template StaticMesh": source mesh, Uniform Fracture, terminal. `pieces` sets the min and max Voronoi pieces.
- Facts (5.8, tested):
  - The Fracture editor mode has no Python API, but Dataflow does. `DataflowAgentToolset` creates the asset from the template and sets its variable and node values: from Python, through `call_method` on its default object.
  - Graph nodes are sub-objects named like `<asset>:EmbeddedDataflow.UniformFracture`.
  - `DataflowBlueprintLibrary.regenerate_asset_from_dataflow(gc)` evaluates the graph.
  - `get_initial_local_rest_transforms()` on a component counts the parts: the whole plus the pieces.
- Breaking it in game:
  - `crumble_active_clusters()` breaks everything (tested)
  - `apply_external_strain` breaks one spot
  - a Field System actor makes a radial blast
  - impacts break it by themselves when they are above the damage threshold

## Open worlds

```
python ue.py py game/open_world.py '{"level": "/Game/Maps/L_World", "layers": ["Day", "Night"], "unloaded": ["Night"], "actors": [["/Engine/BasicShapes/Cube", 0, 0, 0, "Day"]]}'
```

- It makes a new World Partition level and opens it. The level open before is closed **without saving**, so save it first.
- Data Layers are groups of actors that load together. `unloaded` lists layers that start switched off in the game. Game logic switches a layer with `SetDataLayerInstanceRuntimeState`.
- Facts (5.8, tested):
  - A Data Layer's starting state is Unloaded by default, so its actors are missing in Play mode. The script sets Activated unless the layer is in `unloaded`.
  - `DataLayerEditorSubsystem` does not exist in a hidden editor, so run this in the open editor.
  - Each actor is its own file under `Content/__ExternalActors__/<level path>`. The editor keeps these files locked until it restarts, even after the level is deleted.
- HLODs (simple far versions of parts of the world that are not loaded) are built with the commandlet `-run=WorldPartitionBuilderCommandlet -Builder=WorldPartitionHLODsBuilder`. Not tested by the plugin yet.

## Multiplayer

- Test with two players in one editor:
  1. Set the editor play settings `PlayNumberOfClients` 2, `PlayNetMode` `PIE_ListenServer` and `RunUnderOneProcess` true.
  2. Start Play mode.
  3. `EditorLevelLibrary.get_pie_worlds(False)` gives every world, and `SystemLibrary.is_server(world)` tells the server from the client.
- The play settings fields are private in Python. Read and set them with `ObjectTools.get_properties` and `set_properties` on `/Script/UnrealEd.Default__LevelEditorPlaySettings`. These are the user's editor preferences, so put the old values back afterwards. `tests/live/_mp.py` does this.
- Tested: with the `game/starter.py` character, a move made on the server reached the client exactly. Characters replicate movement by themselves.
- Your own state, such as health, score or doors, must be marked to replicate:
  - Replicates on the actor
  - Replication on each variable
  - events set to Run on Server for requests from a client

  Change state on the server only. Not tested by the plugin yet.

## Not possible from Python (5.8, checked)

- **Behavior Trees.** The run-time tree (`root_node`, `children`) can be read and written. The editor, though, rebuilds it from its own graph when the tree is opened and saved, so a tree built in Python is wiped. `BehaviorTreeTools` and `StateTreeTools` only inspect. Build trees in the editor, then start them from the AI controller with `AI|RunBehaviorTree`, or use the controller graph from `game/enemy.py`.
- **StateTree.** States, tasks and transitions are readable on `StateTreeEditorData`. Making task nodes and compiling are editor-only.
- **Mutable (switchable outfits).** Python can do these:
  - create an empty Customizable Object: `CustomizableObjectEditorFunctionLibrary.new_customizable_object`
  - compile it: `compile`
  - switch options on an instance: `set_int_parameter_selected_option`, `set_bool_parameter_selected_option` and similar

  It cannot add graph nodes (meshes, switches). Build the object in the editor, then let the agent switch and test options.

- **Chaos Cloth.** There is a Python route for each step:
  - The plugins `ChaosClothAssetEditor` and `ChaosClothAssetToolset` give Dataflow templates for a cloth asset: "Static Mesh Cloth" and "Skeletal Mesh Cloth" (`DataflowAgentToolset.CreateDataflowCompatibleAssetFromTemplate`, class `/Script/ChaosClothAssetEngine.ChaosClothAsset`).
  - `ChaosClothAssetToolset.CreateClothingAsset` and `AssignClothingToSection` put it on a skeletal mesh section.

  The missing step is the Max Distance weight map, which says which parts are pinned and which hang free. It is painted by hand in the cloth editor. `ProceduralSelection` cannot select by position. Without it the whole cloth is pinned, or none of it is.
- **Hair (groom).** Groom Dataflow templates only process hair that already exists. Hair cannot be made from nothing. Import an Alembic groom, or use MetaHuman hair.
- **Motion Matching.** The plugin `PoseSearch` gives `PoseSearchDatabase` and its schema in Python. The Motion Matching node, though, goes in an Animation Blueprint's AnimGraph, and anim graph nodes cannot be placed from Python or the 5.8 tools. Add that one node in the editor.

- **MetaHuman (in-editor Creator).** Plugin `MetaHumanCharacter`. Python can do these:
  - create the character: `AssetTools.create_asset(name, folder, MetaHumanCharacter, MetaHumanCharacterFactoryNew())`
  - open it for editing: `MetaHumanCharacterEditorSubsystem.try_add_object_to_edit`
  - shape the body: `get_body_constraints` and `set_body_constraints` give 30 measurements, such as Height
  - set face, skin, eyes and makeup: `commit_*_settings`
  - build and place it: `build_meta_human`, `spawn_meta_human_actor`

  A build needs a rigged character, though. Rigging is `request_auto_rigging`, which runs on Epic's online service with the user's Epic account, so ask first. Skin textures need the engine's MetaHuman optional content, a download in the Epic Games Launcher. Without both, the build fails with "Character is not rigged".

## Automated tests

```
python run_tests.py --setup game/functional_test.py '{"name": "DoorOpens", "level": "/Game/Tests/L_Tests", "body": ["(Asserts|AssertTrue :Condition true :Message \"door open\")"]}' --filter "Project.Functional Tests"
python run_tests.py --filter Project            # every project test; exit code 0 only if all passed
```

- `game/functional_test.py` makes a functional test: a Blueprint with parent `FunctionalTest`, placed in a test level. Its `body` is graph-language code for Event Start Test, using `Asserts|AssertTrue` and the other `Asserts|...` nodes. A failed assert fails the test, and `FinishTest` is added at the end.
- `project/run_tests.py` runs tests in a hidden editor (`UnrealEditor-Cmd`, no window, no sound). It prints each test with its first error, then `passed N of M`. The open editor is not touched. `--setup` runs a Python file in a hidden editor first, which is how a test level gets made without switching the user's level.
- Run on every change:
  - a git pre-commit hook containing `python .../run_tests.py --filter Project || exit 1`
  - or a CI job on a machine that has Unreal installed (hosted CI runners do not)
- Facts found in testing:
  - The hidden editor returns exit code 1 whenever its log has any error, even an unrelated project warning, so `run_tests.py` reads the log and the report instead.
  - A JSON argument on its command line loses its quotes, so `--setup` hands the JSON over as a file.
  - In the open editor, opening a test level asks to save the current one, and that dialog blocks the bridge. Use the hidden editor.

## Performance

```
python ue.py front
python ue.py py project/perf.py start
(let the scene run: Play mode, a camera move, a Sequencer playthrough)
python ue.py py project/perf.py '{"stop": true, "budget_ms": 16.67}'
```

- `perf.py` records every real frame and reports:
  - average FPS
  - median, p95 and p99 frame time, and the worst frame
  - the share of frames over the budget

  Budgets: 16.7 ms is 60 FPS, 33.3 ms is 30 FPS.
- Tested: with `t.MaxFPS 30` it measured 30.0 FPS. Unreal slows down on purpose while it is in the background, so bring it to the front first.
- Where the time goes. These were not run by the plugin's tests yet:
  - `stat unit` shows Game, Draw and GPU time.
  - `stat gpu` breaks GPU time down by pass (Lumen, shadows, Nanite, post process).
  - `ProfileGPU` writes one frame's GPU breakdown to the log.
  - `Trace.Start default,gpu`, then `Trace.Stop`, records a trace to open in Unreal Insights (`Engine/Binaries/Win64/UnrealInsights.exe`).
- Common big costs:
  - Lumen and virtual shadow maps at high screen percentage
  - translucent or masked overdraw (foliage, particles)
  - too many dynamic lights with shadows
  - many separate meshes instead of instances

  Change one thing at a time and measure again from the same camera.
