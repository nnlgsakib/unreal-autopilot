"""Abilities with the Gameplay Ability System (GAS), Blueprint side: an effect, an ability that applies it, and a character
that owns both.

python ue.py py game/ability.py '{"folder": "/Game/MyGame/Abilities", "name": "Heal", "attribute": "MyAttributeSet.Health",
    "amount": 25, "duration": 0, "character": "/Game/MyGame/BP_PlayerCharacter"}'

Makes GE_<name> (a Gameplay Effect: adds amount to the attribute; duration 0 = once and permanent, more = for that many
seconds, -1 = until removed) and GA_<name> (a Gameplay Ability: commit, apply GE_<name> to its owner, end).
character: adds an Ability System Component "AbilitySystem" holding the attribute's set with starting values from
DT_<name>Start (start: {"Health": 100, ...}; default the attribute at 100), and BPC_<name>Grant, a component
that gives GA_<name> to its owner at BeginPlay. Activate it from game logic with TryActivateAbilitybyClass on the
AbilitySystem. Attribute sets (Health, Mana...) are C++ classes: a Blueprint cannot make one. Without C++ the engine's
AbilitySystemTestAttributeSet (Health, Mana, Damage...) works for trying things out.
"""
import json
import sys

import unreal as u
from editor_toolset.toolsets.blueprint import BlueprintTools as B

c = {"folder": "/Game/Game/Abilities", "name": "Ability", "attribute": "AbilitySystemTestAttributeSet.Health", "amount": -10.0,
     "duration": 0, "character": "", "start": {}}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(), "stop Play mode first"
F, EA, n = c["folder"], u.EditorAssetLibrary, c["name"]
set_name, attr = c["attribute"].split(".")
attr_set = getattr(u, set_name, None)
assert attr_set, "attribute set class not found: " + set_name
set_path = attr_set.static_class().get_path_name()


def blueprint(name, parent):
    if EA.does_asset_exist(F + "/" + name):
        EA.delete_asset(F + "/" + name)
    f = u.BlueprintFactory()
    f.set_editor_property("parent_class", parent)
    bp = u.AssetToolsHelpers.get_asset_tools().create_asset(name, F, u.Blueprint, f)
    assert bp, "could not make %s/%s; a deleted asset of that name may still be loaded: use another folder or restart" % (F, name)
    return bp


def cls_path(bp):
    return "%s/%s.%s_C" % (F, bp.get_name(), bp.get_name())


# --- effect ------------------------------------------------------------------------------------------------------------
ge = blueprint("GE_" + n, u.GameplayEffect)
B.compile_blueprint(ge)
d = u.get_default_object(ge.generated_class())
mod = u.GameplayModifierInfo()
assert mod.import_text('(Attribute=(AttributeName="%s",Attribute=%s:%s,AttributeOwner="%s"),ModifierOp=AddBase,'
                       'ModifierMagnitude=(MagnitudeCalculationType=ScalableFloat,ScalableFloatMagnitude=(Value=%f)))'
                       % (attr, set_path, attr, set_path, float(c["amount"]))), "could not set the modifier"
assert mod.export_text().count(attr) >= 2, "attribute not found on %s: %s" % (set_name, attr)
d.set_editor_property("modifiers", [mod])
dur = float(c["duration"])
if dur:
    d.set_editor_property("duration_policy", u.GameplayEffectDurationType.INFINITE if dur < 0 else u.GameplayEffectDurationType.HAS_DURATION)
    if dur > 0:
        m = d.get_editor_property("duration_magnitude")
        assert m.import_text("(MagnitudeCalculationType=ScalableFloat,ScalableFloatMagnitude=(Value=%f))" % dur), "could not set duration"
        d.set_editor_property("duration_magnitude", m)

# --- ability -----------------------------------------------------------------------------------------------------------
ga = blueprint("GA_" + n, u.GameplayAbility)
B.write_graph_dsl(B.get_graph(ga, "EventGraph"), """(event "Ability|EventActivateAbility" ()
  (Ability|CommitAbility)
  (Ability|ApplyGameplayEffectToOwner :GameplayEffectClass "%s" :GameplayEffectLevel 1 :Stacks 1)
  (Ability|EndAbility))
""" % cls_path(ge))
B.compile_blueprint(ga, True)
made = [ge, ga]

# --- character ---------------------------------------------------------------------------------------------------------
if c["character"]:
    grant = blueprint("BPC_%sGrant" % n, u.ActorComponent)
    B.write_graph_dsl(B.get_graph(grant, "EventGraph"), """(event EventBeginPlay ()
  (GameplayAbilities|GiveAbility :self (Ability|GetAbilitySystemComponent (Components|GetOwner)) :AbilityClass "%s" :Level 1 :InputID -1))
""" % cls_path(ga))
    B.compile_blueprint(grant, True)
    ch = u.load_asset(c["character"])
    assert isinstance(ch, u.Blueprint), "not a Blueprint: " + c["character"]
    sds, L = u.get_engine_subsystem(u.SubobjectDataSubsystem), u.SubobjectDataBlueprintFunctionLibrary
    root = sds.k2_gather_subobject_data_for_blueprint(ch)
    have = {L.get_object(L.get_data(h)).get_class().get_name() for h in root if L.get_object(L.get_data(h))}

    def component(cls, name):
        h, fail = sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root[0], new_class=cls, blueprint_context=ch))
        assert not str(fail), str(fail)
        sds.rename_subobject(h, name)
        return L.get_object(L.get_data(h))

    if "AbilitySystemComponent" not in have:
        asc = component(u.AbilitySystemComponent, "AbilitySystem")
        # starting values: without this table the engine does not create the attribute set at all
        rows = c["start"] or {attr: 100}
        dt_name = "DT_%sStart" % n
        if EA.does_asset_exist(F + "/" + dt_name):
            EA.delete_asset(F + "/" + dt_name)
        df = u.DataTableFactory()
        df.set_editor_property("struct", u.AttributeMetaData.static_struct())
        table = u.AssetToolsHelpers.get_asset_tools().create_asset(dt_name, F, u.DataTable, df)
        csv = "Name,BaseValue,MinValue,MaxValue,DerivedAttributeInfo,bCanStack\n" + "".join(
            "%s.%s,%f,0,%f,,False\n" % (set_name, k, v, v) for k, v in rows.items())
        assert u.DataTableFunctionLibrary.fill_data_table_from_csv_string(table, csv), "could not fill " + dt_name
        made.append(table)
        start = u.AttributeDefaults()
        start.set_editor_property("attributes", attr_set.static_class())
        start.set_editor_property("default_starting_table", table)
        asc.set_editor_property("default_starting_data", [start])
    if grant.generated_class().get_name() not in have:
        component(grant.generated_class(), "Grant" + n)
    B.compile_blueprint(ch, True)
    made += [grant, ch]
for a in made:
    EA.save_loaded_asset(a)
result = {"effect": F + "/GE_" + n, "ability": F + "/GA_" + n, "character": c["character"] or None}
