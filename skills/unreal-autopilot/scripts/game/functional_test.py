"""A functional test: a Blueprint actor in a test level that runs checks in Play and reports pass or fail.

Runs in a hidden editor (project/run_tests.py --setup), because it opens the test level:
python run_tests.py --setup game/functional_test.py '{"name": "Smoke", "level": "/Game/Tests/L_Tests",
    "body": ["(Asserts|AssertTrue :Condition true :Message \\"it works\\")"]}' --filter "Project.Functional Tests"

body: graph-language lines for Event Start Test (see references/blueprints.md); FinishTest(Succeeded) is added at the
end. A failed Assert marks the test failed. Run it in the open editor only after the user saved: opening the level
there asks to save changes, and that dialog blocks the bridge.
"""
import json
import sys

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

c = {"name": "Smoke", "level": "/Game/Tests/L_Tests", "body": ['(Asserts|AssertTrue :Condition true :Message "it works")']}
if len(sys.argv) > 1:   # JSON, or a file with JSON (run_tests.py --setup passes a file)
    c.update(json.loads(open(sys.argv[1], encoding="utf-8").read() if sys.argv[1].endswith(".json") else sys.argv[1]))
EA, les = u.EditorAssetLibrary, u.get_editor_subsystem(u.LevelEditorSubsystem)
if EA.does_asset_exist(c["level"]):
    les.load_level(c["level"])
else:
    les.new_level(c["level"])
folder = c["level"].rsplit("/", 1)[0]
name = "BP_FT_" + c["name"]
for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
    if a.get_actor_label() == "FT_" + c["name"]:
        a.destroy_actor()
if EA.does_asset_exist(folder + "/" + name):
    EA.delete_asset(folder + "/" + name)
f = u.BlueprintFactory()
f.set_editor_property("parent_class", u.FunctionalTest)
bp = u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, u.Blueprint, f)
B.write_graph_dsl(B.get_graph(bp, "EventGraph"), "(event EventStartTest\n  %s\n  (FunctionalTesting|FinishTest :TestResult \"Succeeded\" :Message \"done\"))"
                  % "\n  ".join(c["body"]))
B.compile_blueprint(bp, True)
EA.save_loaded_asset(bp)
a = u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(bp.generated_class(), u.Vector(0, 0, 0))
a.set_actor_label("FT_" + c["name"])
les.save_current_level()
result = {"test": "Project.Functional Tests.%s.FT_%s" % (c["level"].replace("/Game/", "").replace("/", "."), c["name"]), "level": c["level"]}
print(json.dumps(result))
