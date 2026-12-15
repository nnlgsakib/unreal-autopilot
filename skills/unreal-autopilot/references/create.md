# Make anything from nothing

## A new project

`python SCRIPTS/project/new_project.py NAME PARENT_FOLDER [--cpp]`

Copies the engine's Blank template exactly like the New Project window: renames, render defaults (Lumen, virtual shadow maps, DX12, ray tracing, Substrate), a new ProjectID. It also turns on Model Context Protocol and All Toolsets, plus Live Coding tools with `--cpp`, and starts the MCP server with the editor. It never overwrites a folder.

- With `--cpp`: `python ue.py --project <folder> build` once, then open the `.uproject`.
- Templates with content (Third Person, Top Down, Vehicle) also copy shared content packs. Use Unreal's own New Project window for those (`editor-ui.md`), then turn on the two plugins.
- Start the editor only after the user agreed (`setup.md`).

## A new level

Bridge:

```python
import unreal as u
u.get_editor_subsystem(u.LevelEditorSubsystem).new_level("/Game/Maps/L_New", False)   # True: World Partition. Or new_level_from_template(path, template_path)
```

Empty means black: add a Directional Light (Atmosphere Sun Light on), Sky Atmosphere, Sky Light (real time capture), Exponential Height Fog, Volumetric Cloud and a Post Process Volume (infinite extent), or follow the lighting skill from `AgentSkillToolset.ListSkills`. Save with `SceneTools`/`AssetTools`.

## Any asset

| Thing | Tool or Python |
|---|---|
| Material, material function, instance | `MaterialTools.create_material`, `MaterialInstanceTools` |
| Blueprint, components, logic | `blueprints.md` |
| Data asset of any class | `DataAssetTools.create` |
| Data table, curve table, string table | Their toolsets in `blueprints.md` |
| Widget | `UMGToolSet` |
| Particle system | `NiagaraToolsets.NiagaraToolset_System` |
| Level sequence, camera, keys | `SequencerTools`, `SequencerKeyframingTools` (see `film.md`) |
| PCG graph and volume | `PCGToolset` (see `nature.md`) |
| Import a file (fbx, gltf, png, wav, exr) | `TextureTools.import_file` for pictures; for others the bridge: `unreal.AssetImportTask` with `automated = True` and `unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])` |
| Anything else | Bridge: `unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.<Class>, unreal.<Class>Factory())`. Find the factory with `dir(unreal)` or by searching the engine for `UFactory` subclasses |
| Simple shapes | `/Engine/BasicShapes/Cube`, `Sphere`, `Plane`, `Cylinder`, `Cone`; `PrimitiveTools` adds them as components |
| Real meshes and surfaces | Fab (`control.md`): search the user's library first, never invent meshes |

## Writing your own tools

When nothing fits, write a script, keep it, and reuse it. See "Write a new script" in `control.md`.

## Source control

`python project/git_setup.py PROJECT [--init]` writes two files:
- `.gitignore`, so the generated folders (Binaries, DerivedDataCache, Intermediate, Saved) stay out.
- `.gitattributes`, which puts binary assets in Git LFS and makes `.uasset` and `.umap` lockable.

It never overwrites existing files. `--init` also runs `git init` and `git lfs install --local`: ask first.

Assets cannot be merged, so lock before editing: `git lfs lock Content/Maps/Main.umap`, and `git lfs unlock` after. Locking needs a server with LFS locks (GitHub, GitLab, Gitea). Big art teams often use Perforce instead. Unreal's Revision Control menu supports both.
