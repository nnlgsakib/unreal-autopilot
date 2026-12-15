# Blueprints, widgets and other graph assets

Toolset: `editor_toolset.toolsets.blueprint.BlueprintTools`. Run `describe_toolset` first; input names are strict. Its Python source is in the engine at `Plugins/Experimental/Toolsets/EditorToolset/Content/Python/editor_toolset/toolsets/blueprint.py` (path from `ue.py engine`), so read it when an answer surprises you.

## Make a Blueprint from nothing

1. `create` with `folder_path`, `asset_name` and `asset_type`, the parent class, for example `{"refPath": "/Script/Engine.Actor"}` or a project class `/Script/MyGame.MyActor`. `ObjectTools.search_subclasses` finds class names.
2. Components: `ActorTools.add_component` with `owner` = the Blueprint, `component_type` (`/Script/Engine.StaticMeshComponent`), `name`. Then `set_properties` on the returned component (mesh, material, collision). `set_parent_component` builds the hierarchy.
3. Variables: `add_variable` (`bool int float byte string name text Vector Rotator Transform Vector2D LinearColor`), `add_struct_variable`, `add_object_variable`. Then `set_variable_instance_editable`, `set_variable_category`.
4. Functions and events: `add_function_graph`, `add_function_param`, `add_event`, `add_event_dispatcher`, `add_component_bound_event` (for example `OnComponentBeginOverlap`).
5. Logic: write it as text with the graph language below.
6. `compile_blueprint` with `warnings_as_errors: true`. Read the result and the log (`ue.py log "Blueprint|Kismet|Compile" -n 30`).
7. Default values: `get_default_object`, then `ObjectTools.set_properties` on it.
8. Use it: `SceneTools.add_to_scene_from_asset`, then `EditorToolset.EditorAppToolset.StartPIE` with `{"options": {}}` (an empty input is refused), wait a few seconds, read the log, `StopPIE`. `Print String` lines show in the log as `LogBlueprintUserMessages`.

Save with `AssetTools.save_assets` and `{"asset_paths": ["/Game/.../BP_Name"]}`.

## Logic as text: the graph language

The best way to read or write Blueprint logic. Call `get_graph_dsl_docs` once per session for the full grammar.

- `get_graph(blueprint, "EventGraph")` or a function name gives the graph.
- `read_graph_dsl(graph)` returns the whole graph as text. **Always read an existing graph first.**
- `write_graph_dsl(graph, code)` builds the nodes and compiles. Old nodes that are no longer reached from an event are deleted, so send the complete graph, not a fragment.
- Node names are type IDs: find them with `find_node_types(graph, "PrintString")` and their pins with `get_node_type_pins(graph, type_id)`. Do not guess them.

- **Each graph gets its own `write_graph_dsl` call.** Events go to `EventGraph`. A function needs its graph first: `add_function_graph`, then `add_function_param` for each input (`input_param: true`) and output (`false`), then `get_graph` with the function name and write only that `fn` into it. An `fn` sent to `EventGraph` fails with `AddEvent|DoubleIt does not exist`.

- Called from Python, toolset functions only log their errors (`LogScript: Warning`) and return an empty value. Scripts run by the bridge get the errors raised instead. Elsewhere, wrap calls in `toolset_registry.tool_raising_exceptions()`.
- Input events (Triggered, Started) cannot carry code in the graph language: see `gameplay.md`.

Tested example (`Score` is a float variable made with `add_variable` first). Into `EventGraph`:

```lisp
(event EventBeginPlay
  (Development|PrintString :InString "started" :Duration 5.0)
  (for i (range 3)
    (Development|PrintString i)))
```

Into graph `DoubleIt` (input `Value` float, output `Result` float):

```lisp
(fn DoubleIt (Value)
  (return (* Value 2)))
```

Into graph `AddScore` (input `Amount` float):

```lisp
(fn AddScore (Amount)
  (Variables|Default|SetScore (+ (Variables|Default|GetScore) Amount)))
```

In Play mode the log then shows `started`, `0`, `1`, `2`.

`Custom|Name` after `event` makes a custom event.

Class paths, enum values and asset paths must be in quotes, or they are read as variable names.

## Change a node by hand

`find_nodes` (by title, class or exec role), `get_node_infos`, `create_node`, `delete_node`, `connect_pins`, `break_pins`, `set_pin_value`, `get_pin_value`, `add_node_pin`, `arrange_nodes`, `retarget_node_class`, `set_create_event_function`. Use these for a small edit inside a big graph you do not want to rewrite.

## Fix a broken Blueprint

1. `compile_blueprint` and read every message.
2. `read_graph_dsl` on the failing graph. Look for pins left unconnected and nodes of a class that no longer exists.
3. Parent class moved or renamed in C++: `set_parent`, or a class redirect in `DefaultEngine.ini` (ask first).
4. Compile again, then test in Play mode.

## Other graph and editor assets

| Asset | Toolset |
|---|---|
| Widgets (menus, HUD) | `UMGToolSet.UMGToolSet`; view models: `MVVM` |
| Materials | `editor_toolset.toolsets.material.MaterialTools` (see `world.md`) |
| Particles | `NiagaraToolsets.NiagaraToolset_System`, `_Component`, `_Blueprint`, `_Assets` (see `niagara.md`) |
| Control Rig, animation in Sequencer | `animation_toolset.toolsets.controlrig.ControlRigTools`, `animation_toolset.toolsets.keyframing.SequencerKeyframingTools` |
| PCG graphs | `PCGToolset.PCGToolset` (see `nature.md`) |
| Data tables, curve tables, string tables, data assets | `editor_toolset.toolsets.data_table.DataTableTools`, `curve_table`, `string_table`, `data_asset` |
| Gameplay Ability System | `GASToolsets.*` |
| Gameplay tags | `GameplayTagsToolset.GameplayTagsToolset` |
| State Tree, Behavior Tree, Conversation | `StateTreeTools`, `BehaviorTreeTools`, `ConversationTools`: inspect only. Edit them through the bridge or the editor window |
| Physics assets | `PhysicsToolsets.PhysicsAssetToolset` |
| Project settings | `ConfigSettingsToolset.ConfigSettingsToolset` (ask before saving) |
| Plugins | `PluginToolset.PluginToolset` (create, enable: ask first) |
| Tests | `AutomationTestToolset.AutomationTestToolset` |

Anything without a tool: Unreal Python through the bridge (`unreal.BlueprintEditorLibrary`, `unreal.SubobjectDataSubsystem`, `unreal.EditorAssetLibrary`), or the editor window (`editor-ui.md`).
