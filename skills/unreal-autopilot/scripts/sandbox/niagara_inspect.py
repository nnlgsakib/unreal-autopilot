# Reads a Niagara system in one call: user parameters, emitters, compile state and stack errors.
# python ue.py script niagara_inspect.py '{"system": "/Game/FX/NS_Fire"}'
# Read-only. For one emitter's modules in order, call GetEmitterTopology and GetEmitterInputValues next.
import json

CONFIG = {
    "system": "/Game/FX/NS_Fire",
}


def run():
    p = CONFIG["system"].split(".")[0]
    s = {"refPath": p + "." + p.rsplit("/", 1)[1]}

    def t(tool, **k):
        r = execute_tool("NiagaraToolsets.NiagaraToolset_System." + tool, json.dumps(k))
        return r["returnValue"] if "returnValue" in r else r

    return {
        "summary": t("GetSystemSummary", system=s),
        "compile": t("GetSystemCompileState", system=s),
        "issues": t("GetStackIssues", system=s),
    }
