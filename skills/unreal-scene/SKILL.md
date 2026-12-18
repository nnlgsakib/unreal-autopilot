---
name: unreal-scene
description: Plans a new Unreal scene, level, environment or shot from a request or a reference picture before anything is built: creative direction (mood, time of day, light, palette, camera, story), a breakdown of every piece by where it comes from (already in the project, Fab, Sketchfab, modelled in Unreal, outside CG work, by hand, materials, particles, light, atmosphere, sound, grade), and small tasks that each have a check, built one at a time with proof. Use for "make a scene like this photo", "build me a level", "plan this shot", or any picture to match.
license: MIT
---

# Unreal scene: plan, then build piece by piece

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Read
- `references/scene-plan.md`, the method. Follow it exactly.
- `references/environments.md` for the order of a scene.

## Order

Reference, blockout at real scale, camera, real assets, light, dressing, atmosphere, colour, then shots and render presets (`references/environments.md`). Do not start a step before the check of the last one passes. Match a reference picture in this order: big shapes and silhouette, light direction, exposure, colour, density of detail, foreground.

For open terrain from a heightmap, the ground comes first: maps, landscape, **height check by traces**, landscape material, water (`references/world.md`).

## Scripts
- `project/plan.py check`, `next`, `done`, `block`, `open`.
- `film/pictures.py scopes` measures the reference picture.

## Orchestrate
`plan.py next` prints the task, its check, and the skill and agent for it.
1. Load that skill and do the task here.
2. Prove it with its check.
3. Tick it with `plan.py done`.
4. Go to the next task.

Hand the whole job to the `art-director` agent when the user asks for it, or when the scene is big and the user wants to come back to a finished plan.

## Done when
- The plan page was shown and the user said yes.
- Every task is ticked with proof, or blocked with a reason.
- A last picture from the hero camera sits next to the reference.
