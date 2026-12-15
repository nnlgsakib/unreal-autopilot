---
description: Save every changed asset and level in the open Unreal editor, without dialogs
---
1. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" status`. If a render is running, do not save. Tell the user to wait.
2. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" py "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/project/save_all.py"`.
3. Report what was saved. If the level was skipped because it was never saved, tell the user to use File > Save Current Level As, because that opens a dialog that only they can answer.
