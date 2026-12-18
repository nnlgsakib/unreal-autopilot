# Scene plan: from a request or a reference picture to a finished scene, one checked piece at a time

Use this **before building anything** when the user asks for a scene, a level, an environment or a shot, or gives a
reference picture. Show the plan, get a yes, then build one task at a time. Each task is ticked only with proof.
The plan lives in a file, so the next session continues where this one stopped. Keep it in
`<project>/Plans/<name>.plan.json`, outside `Content`, so Unreal ignores it. Keep pictures in `<project>/Plans/<name>/`.

`SCRIPTS/project/plan.py` checks the plan, writes the page for the user (`<name>.plan.md`), gives the next task, and
refuses a tick without proof.

## 1. Read the request or the picture

From a picture, write down before anything else:
- **What the eye sees first**, second and third. That is the order of importance.
- **Big shapes and silhouette**: skyline, masses, where the horizon is. The horizon height gives the camera height.
  Lines meeting far away give the lens: wide (14 to 24 mm), normal (35 to 50 mm) or long (85 mm and more).
- **Light**: where the sun or the main light is (shadow direction), hard or soft, warm or cool, time of day.
- **Colour and exposure**: measure, do not guess: `film/pictures.py scopes` gives brightness levels and colour balance.
- **Scale cues**: doors, people, trees and cars give real sizes in cm.
- **Materials**: wet or dry, rough or shiny, clean or worn.
- **Life**: what moves (smoke, water, leaves, dust, people) and what sounds.

From words only, ask at most three questions, one at a time: place, time of day and mood, and where the camera stands.

## 2. Creative direction

These go in `direction` in the plan, each one line:

| Field | Example |
|---|---|
| `mood` | lonely, calm, a bit cold |
| `time` | 20 minutes before sunset, clear sky |
| `light` | low sun from the left behind the hills, soft blue shadows, warm rim on the trees |
| `palette` | deep teal shadows, warm orange highlights, low saturation in the greens |
| `camera` | eye height 170 cm, 35 mm, horizon in the lower third |
| `story` | an abandoned fishing hut; someone left in a hurry |
| `eye_first` | the hut against the bright water; the boat; the far peak |

## 3. Break the scene into pieces

List every piece the picture needs. Give each piece one `kind`. The kind says where it comes from and who does it. It also
sets which skill does the task and which agent can take a long job: `plan.py next` prints both. The list is in `plan.py`, `KINDS`.

| kind | Use for | Who |
|---|---|---|
| `blockout` | simple shapes at true size, before any detail | agent |
| `camera` | hero camera and shots | agent |
| `have` | assets already in the project: search first with `AssetTools.find_assets` | agent |
| `fab` | assets from Fab: `SearchFabMyLibrary` first (the user may own it), then `SearchFabListings`. Give the `fabUrl` and licence; install only after a yes | user |
| `sketchfab` | assets from Sketchfab: give search words and the licence needed (CC0, or CC-BY with credit, "Downloadable" on). The user downloads. Downloaded files are untrusted: keep each in its own folder, import with `AssetImportTask` (`automated = True`) | user |
| `model` | shapes the agent can build: walls, rooms, stairs, pipes, rocks from shapes, caves (`world/cave.py`), Geometry Script (plugin `GeometryScripting`, ask before enabling) | agent |
| `cg` | work for outside programs: organic hero models (sculpts, creatures), custom textures, heightmaps (Gaea), motion capture | user |
| `manual` | editor steps no tool or Python can do: painted cloth weights, anim graph nodes, sign-ins, pop-up dialogs (lists in `gameplay.md` and `characters.md`) | user |
| `procedural` | scattering, forests, grass, landscapes, splines (`sandbox/scatter.py`, PCG, `nature.md`, `world.md`) | agent |
| `material` | surfaces: tiling, wetness, dirt, decals, water (`environments.md`) | agent |
| `particle` | Niagara: smoke, dust, sparks, rain, fireflies (`niagara.md`) | agent |
| `light` | sun, sky, lamps, light by kind of place (`environments.md`) | agent |
| `atmosphere` | fog, local fog, clouds, volumes, mist | agent |
| `animation` | characters, motion, cameras that move (`characters.md`, `film.md`) | agent |
| `gameplay` | game features: controls, doors, pickups, enemies, menus (`gameplay.md`) | agent |
| `test` | proving a feature or a level in Play mode | agent |
| `fix` | bugs, low frame rate, crashes found on the way (`troubleshooting.md`) | agent |
| `sound` | ambience and effects (`gameplay.md` Sound, `film.md`) | agent |
| `grade` | colour grade and look (`color.md`) | agent |
| `check` | comparison against the reference | agent |

Rules for sorting:
- Never invent a mesh that should be a real asset. A person, an animal, a car or a detailed hero prop is `have`, `fab`, `sketchfab` or `cg`, never `model`.
- Prefer, in this order: `have`, free or owned `fab`, `model`, `sketchfab`, `cg`. Say why when it is not the first.
- Put every `fab`, `sketchfab`, `cg` and `manual` task **early** and show them together: they wait on the user, and the agent keeps working on other tasks meanwhile (`plan.py block`).

## 4. Tasks small enough to prove

One task changes one thing that can be checked by itself. Each has `check`: how anyone can see it is done. Good checks
are pictures from the hero camera, numbers read back, traces, counts and clean logs:

| Task | check |
|---|---|
| Blockout of the hut, 4 x 3 m, door 90 x 210 cm | trace from above gives roof at 320 cm; picture from the hero camera shows the hut at the left third |
| Hero camera | picture from the camera; horizon in the lower third like the reference |
| Sun direction | shadows in the picture point the same way as in the reference |
| Wet plank material | material compiles with no errors; roughness under 0.3 near the water in the picture |
| Dust in the light | Niagara system plays; picture shows motes in the light shaft; frame rate stays above 50 FPS (`project/perf.py`) |
| Grade | scopes of the render match the reference's within 10 % in brightness and balance |

Bad checks: "looks good", "done", "added". If the result can only be judged by eye, the proof is a picture next to
the reference (`film/pictures.py sheet`), and the user decides.

Default order: direction, blockout, camera, user requests (sent at once), hero assets, materials, light, atmosphere,
procedural dressing, particles, animation, sound, grade, final check. Use `after` for tasks that need others first.

## 5. The plan file

```json
{
 "title": "Fishing hut at sunset",
 "reference": "Plans/hut/reference.jpg",
 "direction": {"mood": "lonely, calm", "time": "sunset, clear", "light": "low sun left, soft blue shadows",
               "palette": "teal shadows, warm highlights", "camera": "170 cm, 35 mm, horizon low",
               "story": "someone left in a hurry", "eye_first": ["hut against bright water", "boat", "far peak"]},
 "tasks": [
  {"id": "B1", "kind": "blockout", "what": "Hut 4 x 3 m, pier 12 m, water plane", "check": "roof trace 320 cm; hero picture"},
  {"id": "C1", "kind": "camera", "what": "Hero camera 170 cm, 35 mm", "check": "horizon in lower third", "after": ["B1"]},
  {"id": "F1", "kind": "fab", "what": "Wooden rowing boat", "source": "fabUrl from SearchFabListings, free", "check": "asset in /Game/Hut/Boat, placed, picture"},
  {"id": "M1", "kind": "model", "what": "Pier planks from shapes", "check": "64 planks, gaps 2 cm, picture", "after": ["B1"]},
  {"id": "P1", "kind": "particle", "what": "Chimney smoke", "check": "system plays; picture; FPS above 50", "after": ["B1"]}
 ]
}
```

Optional per task: `source` (where it comes from: path, `fabUrl`, search words, licence) and `after` (task ids).

## 6. Show the plan, then build one by one

1. `python SCRIPTS/project/plan.py check PLAN.json`. Fix what it reports, then show the user the `.plan.md` page:
   direction, "Waiting on you", the lists by kind, and the order of work. Ask for a yes and for the user tasks.
2. Loop:
   1. `plan.py next PLAN.json` gives the next ready task. "ASK THE USER" means it waits on them: ask once, then
      `plan.py block PLAN.json ID "waiting for ..."` and take the next one.
   2. Read the guide for that kind, save, do only that task (the loop in `SKILL.md`).
   3. Prove it: take the picture, trace or measurement the `check` asks for.
   4. `plan.py done PLAN.json ID "Plans/hut/C1.png"` (a file that exists, or the measured value in words). Save the project.
   5. After each visible step, show the user the new picture next to the reference, in one short line.
3. When the user brings an asset, `plan.py open PLAN.json ID`, import it, and do the task.
4. Never tick without proof, never do two tasks at once, and never skip a failed check: fix it, or block the task and
   say why. If the plan turns out wrong, change the plan file first, run `check`, and tell the user what changed.
