"""Measure real frame times in the editor or in Play mode: average FPS, slow frames and the share over budget.

python ue.py front                      (Unreal in the background runs slower on purpose: measure with it in front)
python ue.py py project/perf.py start
... wait while the scene runs (a camera move, Play mode, a Sequencer playthrough) ...
python ue.py py project/perf.py '{"stop": true, "budget_ms": 16.67}'

It records the time of every frame the editor draws. For where the time goes, use Unreal Insights (references/gameplay.md).
"""
import builtins
import json
import sys

import unreal as u

arg = sys.argv[1] if len(sys.argv) > 1 else "start"
c = {"stop": False, "budget_ms": 1000 / 60.0}
c.update(json.loads(arg) if arg.startswith("{") else {"stop": arg == "stop"})
rec = getattr(builtins, "_autopilot_perf", None)   # kept between bridge calls

if not c["stop"]:
    if rec:
        u.unregister_slate_post_tick_callback(rec["handle"])
    frames = []
    rec = {"frames": frames, "handle": u.register_slate_post_tick_callback(lambda dt: frames.append(dt * 1000.0))}
    builtins._autopilot_perf = rec
    result = "recording frame times; run again with stop"
else:
    assert rec, "not recording: run perf.py start first"
    u.unregister_slate_post_tick_callback(rec["handle"])
    del builtins._autopilot_perf
    ms = sorted(rec["frames"][1:])   # the first frame includes the bridge call itself
    assert len(ms) > 10, "only %d frames: was Unreal in front and running?" % len(ms)
    pick = lambda q: round(ms[min(len(ms) - 1, int(q * len(ms)))], 2)  # noqa: E731
    total = sum(ms)
    result = {"frames": len(ms), "seconds": round(total / 1000, 1), "average_fps": round(1000 * len(ms) / total, 1),
              "frame_ms": {"median": pick(0.5), "p95": pick(0.95), "p99": pick(0.99), "worst": round(ms[-1], 2)},
              "over_budget_percent": round(100.0 * sum(m > c["budget_ms"] for m in ms) / len(ms), 1), "budget_ms": round(c["budget_ms"], 2)}
