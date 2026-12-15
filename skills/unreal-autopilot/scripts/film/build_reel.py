"""Builds a Level Sequence from a shot list: one spawnable Cine Camera per shot, a Camera Cuts track, sound and an optional cloud.

python ue.py py build_reel.py <shots.py> [--replace]
Every track is deleted and made again, so edits made by hand in the sequence are lost. A sequence this script did not make
is refused unless --replace is given. The shot list format is explained in shots_example.py.
"""
import math
import sys

import unreal as u

args = [x for x in sys.argv[1:] if x != "--replace"]
TAG = "UnrealAutopilot"
CLOUD = None
AUDIO = []
ASPECT = (16, 9)      # (9, 16) for phone video
SUBSEQUENCES = []     # (sequence path, first frame, end frame), e.g. baked physics
ANIMATIONS = []       # (actor label in the level, animation path, first frame, end frame): characters acting


def ground(x, y):
    """Height of the terrain or whatever is on it, in cm."""
    channel = getattr(u.TraceTypeQuery, "ECC_VISIBILITY", None) or u.TraceTypeQuery.TRACE_TYPE_QUERY1
    w = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    hit = u.SystemLibrary.line_trace_single(w, u.Vector(x, y, 1000000), u.Vector(x, y, -1000000), channel,
                                            True, [], u.DrawDebugTrace.NONE, True)
    assert hit, "no ground at %s" % ((x, y),)
    return hit.to_tuple()[4].z


def ahead(p, yaw, d):
    a = math.radians(yaw)
    return p[0] + d * math.cos(a), p[1] + d * math.sin(a)


def on_ground(p, up, pitch, yaw):
    return (p[0], p[1], ground(*p) + up, pitch, yaw)


exec(compile(open(args[0], encoding="utf-8").read(), args[0], "exec"))   # SEQUENCE, MAP, FPS, SHOTS, AUDIO, CLOUD
assert all(a[2] == b[1] for a, b in zip(SHOTS, SHOTS[1:])), "gap or overlap between shots"
for path in [x[1] for x in AUDIO] + [x[0] for x in SUBSEQUENCES] + [x[1] for x in ANIMATIONS] + ([CLOUD[0]] if CLOUD else []):   # before anything is deleted
    assert u.EditorAssetLibrary.does_asset_exist(path), "missing asset " + path


def cloud(ls, a, e, pose):
    mat, dist, p0, p1 = CLOUD
    r = u.Rotator(roll=0, pitch=pose[3], yaw=pose[4])
    fw, rt, up = (f(r) for f in (u.MathLibrary.get_forward_vector, u.MathLibrary.get_right_vector, u.MathLibrary.get_up_vector))
    at = [u.Vector(*pose[:3]) + (fw * dist + rt * p[0] + up * p[1]) * 100 for p in (p0, p1)]
    act = u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(u.StaticMeshActor, at[0])
    act.set_actor_label("OpeningCloud")
    c = act.static_mesh_component
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"))
    c.set_material(0, u.load_asset(mat))
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    c.set_cast_shadow(False)
    act.set_actor_scale3d(u.Vector(2600, 2600, 2600))
    b = ls.add_spawnable_from_instance(act)
    act.destroy_actor()
    b.set_display_name("OpeningCloud")
    s = b.add_track(u.MovieScene3DTransformTrack).add_section()
    s.set_range(a, e)
    ch = {str(x.channel_name): x for x in s.get_all_channels()}
    for cn in ("X", "Y", "Z"):
        for f, v in ((a, at[0]), (e, at[1])):
            ch["Location." + cn].add_key(u.FrameNumber(f), getattr(v, cn.lower()), interpolation=u.MovieSceneKeyInterpolation.LINEAR)
        ch["Scale." + cn].set_default(2600.0)


def build():
    lib = u.EditorAssetLibrary
    if lib.does_asset_exist(SEQUENCE):
        ls = u.load_asset(SEQUENCE)
        if not lib.get_metadata_tag(ls, TAG) and "--replace" not in sys.argv:
            raise RuntimeError(SEQUENCE + " was not made by this script. Add --replace to overwrite it.")
    else:
        folder, name = SEQUENCE.rsplit("/", 1)
        ls = u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, u.LevelSequence, u.LevelSequenceFactoryNew())
    lib.set_metadata_tag(ls, TAG, "1")
    out = {}
    les = u.LevelSequenceEditorBlueprintLibrary
    sub = u.get_editor_subsystem(u.LevelSequenceEditorSubsystem)
    # Clear it with the Sequencer window closed: removing bindings while it draws them crashed the editor.
    les.close_level_sequence()
    for b in ls.get_bindings():
        b.remove()
    for tr in ls.get_tracks():
        ls.remove_track(tr)
    les.open_level_sequence(ls)
    ls.set_display_rate(u.FrameRate(FPS, 1))
    ls.set_playback_start(0)
    ls.set_playback_end(SHOTS[-1][2])
    ids = []
    I = u.MovieSceneKeyInterpolation
    for i, (name, a, e, mm, stop, foc, p0, p1, shake) in enumerate(SHOTS):
        b, cam = sub.create_camera(True)
        b.set_display_name(name)
        ids.append((b, a, e))
        cc = cam.get_cine_camera_component()
        fb = cc.get_editor_property("filmback")
        w, h = ASPECT   # the long side stays 36 mm, so a lens looks the same along it in any shape
        fb.sensor_width, fb.sensor_height = (36.0, 36.0 * h / w) if w >= h else (36.0 * w / h, 36.0)
        cc.set_editor_property("filmback", fb)
        n = e - a
        done = []
        for c in [b] + list(b.get_child_possessables()):
            for tr in c.get_tracks():
                dn = str(tr.get_display_name())
                secs = tr.get_sections()
                if not secs:
                    continue
                ch = {str(x.channel_name): x for x in secs[0].get_all_channels()}
                if dn != "Spawned":  # create_camera leaves keys at the playhead; they made the lens drift
                    for x in ch.values():
                        for old in x.get_keys():
                            x.remove_key(old)

                def key(cn, f, v, ip=I.LINEAR):
                    ch[cn].add_key(u.FrameNumber(int(f)), float(v), interpolation=ip)
                only = next(iter(ch), None)
                if dn == "Transform" and p1 is None:
                    for f, p in p0:
                        ip = I.LINEAR if f in (0, n) else I.AUTO
                        for cn, v in zip(("Location.X", "Location.Y", "Location.Z", "Rotation.Y", "Rotation.Z", "Rotation.X"), p):
                            key(cn, a + f, v, ip)
                elif dn == "Transform":
                    for k, cn in enumerate(("Location.X", "Location.Y", "Location.Z")):
                        key(cn, a, p0[k]); key(cn, e, p1[k])
                    key("Rotation.X", a, 0)
                    for f in sorted({*range(0, n, 15), n}) if shake else (0, n):
                        q, v = f / FPS, f / n
                        dp = shake * (math.sin(2.3 * q + i) + .5 * math.sin(5.1 * q + 2 * i))
                        dy = shake * (math.sin(1.9 * q + 3 * i) + .5 * math.sin(4.3 * q + i))
                        ip = I.AUTO if shake else I.LINEAR
                        key("Rotation.Y", a + f, p0[3] + (p1[3] - p0[3]) * v + dp, ip)
                        key("Rotation.Z", a + f, p0[4] + (p1[4] - p0[4]) * v + dy, ip)
                elif "FocalLength" in dn.replace(" ", ""):
                    if isinstance(mm, tuple):
                        for f in sorted({*range(0, n, 10), n}):
                            v = f / n
                            key(only, a + f, mm[0] * (mm[1] / mm[0]) ** (v * v * (3 - 2 * v)), I.AUTO)
                    else:
                        key(only, a, mm)
                elif "Aperture" in dn:
                    key(only, a, stop)
                elif "FocusDistance" in dn.replace(" ", ""):
                    for f, v in foc:
                        key(only, a + f, v, I.AUTO)
                else:
                    continue
                done.append(dn)
        sub.save_default_spawnable_state(b)
        out[name] = done
    if CLOUD:
        cloud(ls, *SHOTS[0][1:3], SHOTS[0][6])
    for tr in ls.get_tracks():
        ls.remove_track(tr)
    cut = ls.add_track(u.MovieSceneCameraCutTrack)
    for b, a, e in ids:
        s = cut.add_section()
        s.set_range(a, e)
        s.set_camera_binding_id(ls.get_binding_id(b))
    for label, asset, a, e in AUDIO:
        tr = ls.add_track(u.MovieSceneAudioTrack)
        tr.set_display_name(label)
        s = tr.add_section()
        s.set_sound(u.load_asset(asset))
        s.set_range(a, e)
    actors = {x.get_actor_label(): x for x in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
    held = {}
    for label, path, a, e in ANIMATIONS:   # one binding per actor; clips on one actor play one after another
        assert label in actors, "no actor labelled %s in the level" % label
        if label not in held:
            held[label] = ls.add_possessable(actors[label]).add_track(u.MovieSceneSkeletalAnimationTrack)
        s = held[label].add_section()
        s.set_range(a, e)
        p = s.get_editor_property("params")
        p.set_editor_property("animation", u.load_asset(path))
        s.set_editor_property("params", p)
    for path, a, e in SUBSEQUENCES:
        s = ls.add_track(u.MovieSceneSubTrack).add_section()
        s.set_sequence(u.load_asset(path))
        s.set_range(a, e)
    les.refresh_current_level_sequence()
    les.set_lock_camera_cut_to_viewport(True)
    out["cuts"] = [(s.get_start_frame(), s.get_end_frame()) for s in cut.get_sections()]
    out["saved"] = u.EditorAssetLibrary.save_asset(SEQUENCE, False)
    return out


result = build()
