---
description: Show the scene plan, its progress and the next task
argument-hint: "[path to .plan.json]"
---
Find the plan: the argument if given, else the newest `Plans/*.plan.json` in the Unreal project folder (from `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/ue.py" status`). If there is none, say so and offer to make one with the art-director agent from a request or a reference picture (`references/scene-plan.md`).
Run `python "${CLAUDE_PLUGIN_ROOT}/skills/unreal-autopilot/scripts/project/plan.py" check PLAN` and then `next PLAN`. Report in a few lines: tasks done out of all, what is waiting on the user, any blocked tasks with the reason, and the next task with its check. Do not start the task unless the user asks.
