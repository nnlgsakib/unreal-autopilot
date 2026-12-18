"""A scene plan: creative direction, every piece of the scene sorted by where it comes from, and small tasks that are done
one at a time, each ticked only with proof. Plain Python, no Unreal needed. The method is in references/scene-plan.md.

python plan.py check PLAN.json          check the plan and write PLAN.md next to it (the page to show the user)
python plan.py next PLAN.json           the next task whose earlier tasks are done
python plan.py done PLAN.json ID "proof"   tick a task; proof is a picture or file that exists, or a measured value
python plan.py block PLAN.json ID "why"    park a task (waiting for the user, a download, a bug) and go on with others
python plan.py open PLAN.json ID        back to to-do

PLAN.json: {"title": "...", "reference": "picture path or words",
  "direction": {"mood": "", "time": "", "light": "", "palette": "", "camera": "", "story": "", "eye_first": ["..."]},
  "tasks": [{"id": "B1", "kind": "blockout", "what": "...", "check": "how to prove it is done", "after": ["..."]}]}
"""
import json
import pathlib
import sys

KINDS = {   # kind: (heading on the page, who does it, skill to load, agent for a long job)
    "blockout": ("Blockout and scale", "agent", "unreal-environment", "level-designer"),
    "camera": ("Camera and shots", "agent", "unreal-film", ""),
    "have": ("Already in the project", "agent", "unreal-environment", "level-designer"),
    "fab": ("Get from Fab", "user", "unreal-environment", ""),
    "sketchfab": ("Get from Sketchfab", "user", "unreal-environment", ""),
    "model": ("Model here (shapes, Geometry Script, modeling tools)", "agent", "unreal-environment", "level-designer"),
    "cg": ("Needs outside CG work (Blender, ZBrush, Substance, Gaea, motion capture)", "user", "", ""),
    "manual": ("Done by hand in the editor", "user", "", ""),
    "procedural": ("Procedural (PCG scatter, landscape, splines)", "agent", "unreal-environment", "level-designer"),
    "material": ("Materials", "agent", "unreal-environment", "technical-artist"),
    "particle": ("Particles (Niagara)", "agent", "unreal-vfx", "technical-artist"),
    "light": ("Light", "agent", "unreal-environment", "technical-artist"),
    "atmosphere": ("Atmosphere (fog, clouds, volumes)", "agent", "unreal-environment", "technical-artist"),
    "animation": ("Animation and characters", "agent", "unreal-characters", ""),
    "gameplay": ("Game features (Blueprints, C++)", "agent", "unreal-gameplay", "gameplay-programmer"),
    "test": ("Tests in Play mode", "agent", "unreal-gameplay", "qa-tester"),
    "sound": ("Sound", "agent", "unreal-film", ""),
    "grade": ("Colour grade and look", "agent", "unreal-color", "colorist"),
    "fix": ("Fixes (bugs, speed, crashes)", "agent", "unreal-fix", "technical-artist"),
    "check": ("Checks against the reference", "agent", "unreal-scene", "art-director"),
}
DIRECTION = ("mood", "time", "light", "palette", "camera", "story", "eye_first")
PROOF_FILES = (".png", ".jpg", ".jpeg", ".exr", ".json", ".txt", ".log", ".csv", ".mp4", ".wav")


def load(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def problems(p):
    out = [k for k in ("title", "direction", "tasks") if not p.get(k)]
    out += ["direction has no %s" % k for k in DIRECTION if not p.get("direction", {}).get(k)]
    ids = [t.get("id") for t in p.get("tasks", [])]
    out += ["task id %s is used twice" % i for i in set(ids) if ids.count(i) > 1]
    for t in p.get("tasks", []):
        i = t.get("id", "?")
        if t.get("kind") not in KINDS:
            out.append("%s: kind must be one of %s" % (i, ", ".join(KINDS)))
        out += ["%s: no %s" % (i, k) for k in ("id", "what", "check") if not t.get(k)]
        out += ["%s: comes after %s, which does not exist" % (i, a) for a in t.get("after", []) if a not in ids]
        if t.get("status") == "done" and not t.get("proof"):
            out.append("%s: done without proof" % i)
    return out


def ready(p):
    done = {t["id"] for t in p["tasks"] if t.get("status") == "done"}
    return [t for t in p["tasks"] if t.get("status", "todo") == "todo" and set(t.get("after", [])) <= done]


def page(p):
    d, tasks = p["direction"], p["tasks"]
    done = sum(t.get("status") == "done" for t in tasks)
    L = ["# %s" % p["title"], "", "%d of %d tasks done." % (done, len(tasks)), ""]
    if p.get("reference"):
        L += ["Reference: %s" % p["reference"], ""]
    L += ["## Creative direction", ""]
    for k in DIRECTION:
        v = d.get(k)
        L.append("- **%s:** %s" % (k.replace("_", " ").capitalize(), "; ".join(v) if isinstance(v, list) else v))
    wait = [t for t in tasks if KINDS[t["kind"]][1] == "user" and t.get("status") != "done"]
    if wait:
        L += ["", "## Waiting on you", ""] + ["- **%s** %s (%s)" % (t["id"], t["what"], KINDS[t["kind"]][0].split(" (")[0]) for t in wait]
    for kind, (head, _, skill, _) in KINDS.items():
        rows = [t for t in tasks if t["kind"] == kind]
        if rows:
            L += ["", "## %s" % head, ""] + (["Skill: `%s`" % skill, ""] if skill else []) + ["- %s %s" % (t["id"], t["what"]) + (" (%s)" % t["source"] if t.get("source") else "") for t in rows]
    L += ["", "## Order of work", ""]
    for t in tasks:
        mark = {"done": "[x]", "blocked": "[ ] BLOCKED"}.get(t.get("status"), "[ ]")
        line = "- %s **%s** %s. Done when: %s" % (mark, t["id"], t["what"], t["check"])
        line += " Proof: %s" % t["proof"] if t.get("proof") else ""
        line += " Why: %s" % t["why"] if t.get("status") == "blocked" else ""
        L.append(line)
    return "\n".join(L) + "\n"


def save(path, p):
    pathlib.Path(path).write_text(json.dumps(p, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = pathlib.Path(path).with_suffix(".md")
    md.write_text(page(p), encoding="utf-8")
    return md


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "next", "done", "block", "open"):
        sys.exit(__doc__)
    cmd, path, rest = argv[0], argv[1], argv[2:]
    p = load(path)
    bad = problems(p)
    if bad:
        sys.exit("plan is not ready:\n- " + "\n- ".join(bad))
    if cmd == "check":
        print("ok, %d tasks. Show the user: %s" % (len(p["tasks"]), save(path, p)))
        return
    if cmd == "next":
        r = ready(p)
        if not r:
            left = [t["id"] for t in p["tasks"] if t.get("status") != "done"]
            print("all done" if not left else "nothing ready; blocked or waiting: " + ", ".join(left))
            return
        t = r[0]
        _, who, skill, agent = KINDS[t["kind"]]
        print("%s%s [%s] %s\ndone when: %s" % ("ASK THE USER: " if who == "user" else "", t["id"], t["kind"], t["what"], t["check"]))
        if skill:
            print("skill: %s%s" % (skill, "; agent for a long job: " + agent if agent else ""))
        return
    tid = rest[0] if rest else sys.exit("give a task id")
    t = [t for t in p["tasks"] if t["id"] == tid] or sys.exit("no task " + tid)
    t = t[0]
    if cmd == "done":
        proof = " ".join(rest[1:]).strip()
        if not proof:
            sys.exit("no proof: give the picture, file or measured value that shows it is done")
        if proof.lower().endswith(PROOF_FILES) and not pathlib.Path(proof).exists():
            sys.exit("proof file does not exist: " + proof)
        late = [a for a in t.get("after", []) if a not in {x["id"] for x in p["tasks"] if x.get("status") == "done"}]
        if late:
            sys.exit("%s comes after %s, not done yet" % (tid, ", ".join(late)))
        t.update(status="done", proof=proof)
    elif cmd == "block":
        t.update(status="blocked", why=" ".join(rest[1:]) or "not given")
    else:
        t.update(status="todo")
        t.pop("proof", None)
    print("%s %s. %s" % (tid, t["status"], save(path, p)))


if __name__ == "__main__":
    main(sys.argv[1:])
