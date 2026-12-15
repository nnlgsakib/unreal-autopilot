---
description: Take a picture of the Unreal viewport and look at it
argument-hint: [WIDTHxHEIGHT]
---
1. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" status`. Stop if a render is running.
2. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" front`. The viewport only redraws while Unreal is in front.
3. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" shot "<scratch folder>/view.png" --size SIZE --wait 3`, where SIZE is `$ARGUMENTS`, or 1280x720 when that is empty.
4. Read the picture and describe what it shows in a few lines. Mention anything that looks broken, such as missing textures, black areas or lighting errors.
