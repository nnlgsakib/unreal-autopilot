---
description: Is Unreal open, is MCP answering, is the bridge on, is a render running
---
Run `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" status` and report each line in one short sentence. If MCP is not answering, tell the user to type `ModelContextProtocol.StartServer` in the Unreal console. If the bridge is off and MCP answers, offer `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" bridge`. If a render is running, say so and touch nothing else.
