# Shot list for build_reel.py, make_render_presets.py and edge_check.py. Copy it into your project and edit.
# Helpers you can use here: ground(x, y), ahead((x, y), yaw, cm), on_ground((x, y), cm_up, pitch, yaw).
SEQUENCE = "/Game/Cinematics/LS_Reel"
MAP = "/Game/Maps/MyLevel"
FPS = 60
ASPECT = (16, 9)   # (9, 16) for Instagram Reels, TikTok and YouTube Shorts

_meadow = (34000, 347000)
SHOTS = [
    # name, first frame, end frame, lens mm, f-stop, focus keys [(frame in shot, cm)], start pose, end pose, handheld degrees
    # pose = (x, y, z, pitch, yaw) in cm and degrees. Each shot starts on the frame where the last one ends.
    # (28, 38) as the lens is a smooth zoom. The camera stands still here because both poses are the same.
    ("S0_Opening", 0, 300, (28, 38), 8.0, [(0, 100000)],
     (-140000, -354000, 227000, -46, 78), (-140000, -354000, 227000, -46, 78), 0),
    # slow push through grass, focus pulled from a near stem to the distance, slight handheld movement
    ("S1_Grass", 300, 510, 32, 2.8, [(0, 150), (40, 150), (130, 8000)],
     on_ground(_meadow, 62, 1.0, -110), on_ground(ahead(_meadow, -110, 450), 92, 2.5, -111.5), 0.10),
    # flight along a path: the start pose is a list of (frame in shot, (x, y, z, pitch, yaw, roll)) and the end pose is None
    ("S2_Dive", 510, 810, 20, 8.0, [(0, 30000)],
     [(0, (-174500, 354500, 15000, -7, -101, 0)), (170, (-175900, 344300, 12300, -12, -102, -4)),
      (300, (-177400, 335500, 10420, 0, -106, 0))], None, 0),
]
# track name, sound asset, first frame, end frame
AUDIO = [
    # ("Wind", "/Game/Sounds/Wind", 0, 810),
]
# A cloud bank that slides away in the first shot: material from make_cloud.py, metres ahead, then metres (right, up) at start and end.
CLOUD = None  # ("/Game/Cinematics/M_OpeningCloud", 600, (80, 0), (580, 50))
# Other sequences to play inside this one, e.g. physics baked into keys: (path, first frame, end frame).
SUBSEQUENCES = []  # [("/Game/Props/LS_BoatFloat", 0, 810)]
# Characters acting: (actor label in the level, animation, first frame, end frame). A costume made by character/dress.py moves with its body.
ANIMATIONS = []  # [("Hero", "/Game/Characters/Anims/Walk", 0, 240)]
