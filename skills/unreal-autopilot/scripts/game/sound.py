"""Game sound: a MetaSound that plays a sound file (looping or once, with a volume), and a 3D falloff (attenuation).

python ue.py py game/sound.py '{"folder": "/Game/MyGame/Audio", "name": "Waterfall", "wave": "/Game/Audio/SW_Waterfall",
    "loop": true, "volume": 0.8, "falloff": [400, 3000], "at": [0, 0, 100]}'

Makes MS_<name> (a MetaSound Source: Wave Player into the output, volume as a Gain) and, with falloff [inner, outer] in
cm, SA_<name>: full volume inside inner, silent beyond outer, panned in 3D. Without falloff the sound is 2D: music and
interface sounds. at: place an Ambient Sound in the open level that plays it (3D sounds only make sense placed).
In game logic, play it with Audio|PlaySoundatLocation, Audio|SpawnSoundAttached or Audio|PlaySound2D.
"""
import json
import sys

import unreal as u

c = {"folder": "/Game/Game/Audio", "name": "Sound", "wave": "/Engine/EngineSounds/WhiteNoise", "loop": True, "volume": 1.0,
     "falloff": None, "at": None}
c.update(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
F, EA = c["folder"], u.EditorAssetLibrary
wave = u.load_asset(c["wave"])
assert isinstance(wave, u.SoundWave), "not a Sound Wave: " + c["wave"]


def check(r, what):
    assert r is None or not hasattr(r, "get_editor_property") or str(r.get_editor_property("result")).endswith("SUCCEEDED"), "%s failed: %s" % (what, r)


bs = u.get_engine_subsystem(u.MetaSoundBuilderSubsystem)
builder, on_play, on_finished, outs, r = bs.create_source_builder("Autopilot" + c["name"], u.MetaSoundOutputAudioFormat.MONO, not c["loop"])
check(r, "create builder")
player, r = builder.add_node_by_class_name(u.MetasoundFrontendClassName("UE", "Wave Player", "Mono"))
check(r, "add Wave Player")
gain, r = builder.add_node_by_class_name(u.MetasoundFrontendClassName("UE", "Multiply", "Audio by Float"))
check(r, "add Multiply")


def pin(node, name, out=False):
    h, r = (builder.find_node_output_by_name if out else builder.find_node_input_by_name)(node, name)
    check(r, "pin " + name)
    return h


check(builder.connect_nodes(on_play, pin(player, "Play")), "connect On Play")
check(builder.connect_nodes(pin(player, "Out Mono", True), pin(gain, "PrimaryOperand")), "connect wave to volume")
check(builder.connect_nodes(pin(gain, "Out", True), outs[0]), "connect volume to output")
if not c["loop"]:
    check(builder.connect_nodes(pin(player, "On Finished", True), on_finished), "connect On Finished")
def lit(r):
    return r[0] if isinstance(r, tuple) else r   # the create_*_literal functions return (literal, data type)


check(builder.set_node_input_default(pin(player, "Wave Asset"), lit(bs.create_object_meta_sound_literal(wave))), "set wave")
check(builder.set_node_input_default(pin(player, "Loop"), lit(bs.create_bool_meta_sound_literal(bool(c["loop"])))), "set loop")
check(builder.set_node_input_default(pin(gain, "AdditionalOperands"), lit(bs.create_float_meta_sound_literal(float(c["volume"])))), "set volume")

name = "MS_" + c["name"]
if EA.does_asset_exist(F + "/" + name):
    EA.delete_asset(F + "/" + name)
ms, r = u.get_editor_subsystem(u.MetaSoundEditorSubsystem).build_to_asset(builder, "Unreal Autopilot", name, F)
check(r, "build MetaSound asset")
ms = u.load_asset(F + "/" + name)
assert ms, "MetaSound was not made"

att = None
if c["falloff"]:
    inner, outer = c["falloff"]
    att_name = "SA_" + c["name"]
    if EA.does_asset_exist(F + "/" + att_name):
        EA.delete_asset(F + "/" + att_name)
    att = u.AssetToolsHelpers.get_asset_tools().create_asset(att_name, F, u.SoundAttenuation, u.SoundAttenuationFactory())
    s = att.get_editor_property("attenuation")
    s.set_editor_property("attenuation_shape_extents", u.Vector(float(inner), 0, 0))   # sphere: full volume inside this radius
    s.set_editor_property("falloff_distance", float(outer - inner))
    s.set_editor_property("spatialize", True)
    att.set_editor_property("attenuation", s)
    ms.set_editor_property("attenuation_settings", att)
for a in (ms, att):
    if a:
        EA.save_loaded_asset(a)

placed = None
if c["at"]:
    amb = u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(u.AmbientSound, u.Vector(*c["at"]))
    amb.audio_component.set_editor_property("sound", ms)
    amb.set_actor_label("Sound_" + c["name"])
    placed = amb.get_actor_label()
result = {"metasound": F + "/" + name, "attenuation": F + "/SA_" + c["name"] if att else None, "placed": placed}
