"""Package a playable build with Unreal's own BuildCookRun, then start it once without a window to prove it loads.

python package.py OUT_FOLDER [--project P] [--config Development|Shipping] [--platform Win64] [--map /Game/Maps/Start] [--no-run]

NOT TESTED YET. First try (UE 5.8.4, Blueprint-only project, editor open) failed at the build step: "Unable to build
while Live Coding is active". Close the editor first, or turn Live Coding off.
The build lands in OUT_FOLDER/<Platform folder> (Windows, Linux, Mac). Its first map is Project Settings > Maps & Modes >
Game Default Map, unless --map is given. Shipping builds write no log, so the start check needs Development.
Android, iOS and consoles need their SDKs installed and set in Project Settings > Platforms; the same command works with
--platform Android once they are.
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import ue  # noqa: E402

FOLDER = {"Win64": "Windows", "Linux": "Linux", "Mac": "Mac", "Android": "Android"}


def package(project, out, config, platform, game_map):
    engine = ue.engine_root(project)
    uat = engine / "Build/BatchFiles" / ("RunUAT.bat" if os.name == "nt" else "RunUAT.sh")
    uproject = next(project.glob("*.uproject"))
    cmd = [str(uat), "BuildCookRun", "-project=%s" % uproject, "-noP4", "-platform=%s" % platform, "-clientconfig=%s" % config,
           "-build", "-cook", "-stage", "-pak", "-archive", "-archivedirectory=%s" % out, "-unattended", "-utf8output"]
    if game_map:
        cmd.append("-map=%s" % game_map)
    log = out / "package.log"
    out.mkdir(parents=True, exist_ok=True)
    print("packaging, log in", log, flush=True)
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        code = subprocess.call(cmd, stdout=f, stderr=subprocess.STDOUT)
    text = log.read_text(encoding="utf-8", errors="replace")
    errors = [line.strip() for line in text.splitlines() if re.search(r"\bError:|ERROR:", line)][:10]
    return code, errors


def smoke(project, out, platform, seconds=60):
    """Start the game with no window and no sound, then read its log: did a world start, and no fatal error."""
    name = next(project.glob("*.uproject")).stem
    root = out / FOLDER.get(platform, platform)
    exe = root / (name + ".exe") if os.name == "nt" else root / (name + ".sh")
    if not exe.exists():
        return False, "no %s" % exe
    p = subprocess.Popen([str(exe), "-nullrhi", "-nosound", "-unattended", "-log"], cwd=root)
    logfile = root / name / "Saved/Logs" / (name + ".log")
    seen = ""
    for _ in range(seconds):
        time.sleep(1)
        seen = logfile.read_text(encoding="utf-8", errors="replace") if logfile.exists() else ""
        if "Bringing World" in seen or "Fatal error" in seen or p.poll() is not None:
            break
    time.sleep(3)
    if p.poll() is None:
        p.terminate()
        p.wait(10)
    seen = logfile.read_text(encoding="utf-8", errors="replace") if logfile.exists() else seen
    world = re.search(r"Bringing World (\S+) up for play", seen)
    fatal = re.search(r"Fatal error.*", seen)
    if fatal:
        return False, fatal.group(0)[:200]
    return bool(world), ("started world %s" % world.group(1)) if world else "no world started in %d s (log: %s)" % (seconds, logfile)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--project")
    ap.add_argument("--config", default="Development")
    ap.add_argument("--platform", default={"nt": "Win64"}.get(os.name, "Mac" if sys.platform == "darwin" else "Linux"))
    ap.add_argument("--map")
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    project, out = ue.find_project(a.project), pathlib.Path(a.out).resolve()
    code, errors = package(project, out, a.config, a.platform, a.map)
    print("BuildCookRun exit code", code)
    for e in errors:
        print("  ", e)
    if code:
        sys.exit("packaging failed: read %s" % (out / "package.log"))
    if not a.no_run:
        good, detail = smoke(project, out, a.platform)
        print("start check:", "ok," if good else "FAILED,", detail)
        if not good:
            sys.exit(1)


if __name__ == "__main__":
    main()
