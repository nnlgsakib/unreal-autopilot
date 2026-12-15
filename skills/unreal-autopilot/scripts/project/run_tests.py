"""Run Unreal automation tests (functional tests, engine and project tests) in a hidden editor and read the report.

python run_tests.py [--project P] [--filter "Project.Functional Tests"] [--setup SCRIPT.py [JSON]] [--out FOLDER]

--setup runs a Python file in a hidden editor first (for example game/functional_test.py, which opens a test level).
The open editor is not touched and need not be closed, but both use memory. Exit code 0 only when every test passed,
so it fits a git hook or a CI job on a machine with Unreal: `python run_tests.py --filter Project || exit 1`.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import ue  # noqa: E402


def editor_cmd(project):
    e = ue.engine_root(project) / "Binaries"
    return str(e / "Win64/UnrealEditor-Cmd.exe") if os.name == "nt" else str(e / ("Mac/UnrealEditor" if sys.platform == "darwin" else "Linux/UnrealEditor"))


def hidden(project, extra, log):
    uproject = str(next(project.glob("*.uproject")))
    cmd = [editor_cmd(project), uproject, "-unattended", "-nullrhi", "-nosplash", "-nosound", "-stdout", "-NoLiveCoding",
           "-abslog=%s" % log] + extra
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=3600).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project")
    ap.add_argument("--filter", default="Project")
    ap.add_argument("--setup", nargs="+", metavar=("SCRIPT", "JSON"))
    ap.add_argument("--out")
    a = ap.parse_args()
    project = ue.find_project(a.project)
    out = pathlib.Path(a.out or project / "Saved/Autopilot/tests").resolve()
    out.mkdir(parents=True, exist_ok=True)
    if a.setup:
        args = out / "setup_args.json"   # JSON on a command line loses its quotes: hand it over as a file
        args.write_text(a.setup[1] if len(a.setup) > 1 else "{}", encoding="utf-8")
        script = "%s %s" % (pathlib.Path(a.setup[0]).resolve().as_posix(), args.as_posix())
        hidden(project, ["-run=pythonscript", "-script=%s" % script], out / "setup.log")
        # The exit code is 1 whenever the log has any error, even unrelated project warnings: read the log instead.
        if "Python script executed successfully" not in (out / "setup.log").read_text(encoding="utf-8", errors="replace"):
            sys.exit("setup failed: read %s" % (out / "setup.log"))
    report = out / "report"
    hidden(project, ['-ExecCmds=Automation RunTests %s; Quit' % a.filter, "-TestExit=Automation Test Queue Empty",
                     "-ReportExportPath=%s" % report], out / "tests.log")
    index = report / "index.json"
    if not index.exists():
        sys.exit("no report: read %s" % (out / "tests.log"))
    r = json.loads(index.read_text(encoding="utf-8-sig"))
    tests = r.get("tests", [])
    for t in tests:
        errs = [e["event"]["message"] for e in t.get("entries", []) if e.get("event", {}).get("type") == "Error"][:2]
        print("%-8s %s %s" % (t.get("state"), t.get("fullTestPath"), "; ".join(errs)))
    passed = sum(t.get("state") == "Success" for t in tests)
    print("passed %d of %d" % (passed, len(tests)))
    sys.exit(0 if tests and passed == len(tests) else 1)


if __name__ == "__main__":
    main()
