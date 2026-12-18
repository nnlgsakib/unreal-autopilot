---
name: unreal-characters
description: Works on Unreal characters and anything with bones: importing skeletal meshes, skeletons and physics bodies, retargeting animations between any skeletons (IK Rig, IK Retargeter), Animation Blueprints, Control Rig, costumes and outfits on a body, Mutable, cloth, hair and fur (groom), MetaHumans, motion capture, crowds, and characters acting in film shots.
license: MIT
---

# Unreal characters: skeletons, animation, costumes

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Read
- `references/characters.md`
- `references/gameplay.md`, section "Not possible from Python", for the cloth, hair, Motion Matching and MetaHuman limits.

## Scripts
- `character/retarget.py`, `character/dress.py`
- `game/starter.py`, to make a character playable.

## Agents for long jobs
- `gameplay-programmer` for a playable character.
- `technical-artist` for skinning, physics and performance problems.

## Done when
- A picture of the character in the pose or animation, from the shot camera.
- No stretched bones or sliding feet when it moves.
- Retargeted animations play on the target without errors.
