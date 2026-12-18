---
name: unreal-fix
description: Finds why Unreal is broken, slow or crashed and fixes the cause: MCP will not connect, tools missing, the editor crashed or ran out of memory, shaders fail to compile, a build fails, low frame rate, long loads, flicker, plastic-looking materials, errors in the log, crash reports, and reading engine source to find the real cause.
license: MIT
---

# Unreal fix: find the cause, then fix it

Part of Unreal Autopilot. Load the `unreal-autopilot` skill first if it is not loaded: it has the session start, the work loop and the safety rules, and they apply here. Its folder sits next to this one: `SCRIPTS` is `../unreal-autopilot/scripts` and guides are in `../unreal-autopilot/references`, both from this skill's folder. Use absolute paths.

## Read
- `references/troubleshooting.md` for symptoms and causes.
- `references/stack.md` for logs, crash reports, engine source and memory.
- `references/setup.md` for connection and launch.

## Scripts
- `ue.py status`, `ue.py log`, `ue.py engine`
- `project/perf.py`, `film/pictures.py`, `world/material_dump.py`

## Agents for long jobs
- `technical-artist` for frame rate, materials and shaders.
- `qa-tester` to reproduce a bug and report it.

## Done when
- The cause is named with evidence: a log line, a number, or a source line.
- After the fix the same check passes.
- Nothing else changed.
