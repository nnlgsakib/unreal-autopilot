"""Finds shots where the end of the terrain is visible. Runs outside Unreal, so it is instant and safe during a render.

python edge_check.py shots.py height.png --world 8000 --height 2400 --water 100.8 [--trees mask.png --tree-height 12]
height.png is the landscape heightmap (black = z-min, default 0 m). The terrain is taken as a square centred on the world origin,
image left to right = world X, top to bottom = world Y. Leave --water out if there is no water plane past the border.
A few percent of columns far away (over 3 km) is usually just a distant island. Anything near should be reframed.
Needs numpy and Pillow.
"""
import argparse
import math

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("shots")
ap.add_argument("height_png")
ap.add_argument("--world", type=float, default=8000, help="terrain width in metres")
ap.add_argument("--height", type=float, default=2400, help="metres from black to white")
ap.add_argument("--z-min", type=float, default=0, help="height of black in metres")
ap.add_argument("--water", type=float, help="water level in metres")
ap.add_argument("--trees")
ap.add_argument("--tree-height", type=float, default=12)
A = ap.parse_args()


def load(path):
    a = np.asarray(Image.open(path)).astype(np.float32)
    a = a[..., 0] if a.ndim == 3 else a
    a /= 65535 if a.max() > 255 else 255
    step = max(1, math.ceil(a.shape[0] / 4096))   # about 2 m per pixel is plenty here
    return a[::step, ::step]


W = A.world * 100
H = (load(A.height_png) * A.height + A.z_min) * 100
T = load(A.trees) if A.trees else None
WATER = A.water * 100 if A.water is not None else -1e9
D = np.concatenate([np.arange(600, 30000, 400), np.geomspace(30000, 1.6 * W, 700)])


def sample(a, x, y):
    n = a.shape[0]
    return a[np.clip((y / W + .5) * n, 0, n - 1).astype(int), np.clip((x / W + .5) * n, 0, n - 1).astype(int)]


def edge(pose, mm, cols=121):
    """Picture columns where land at the map border is visible: (side 0..1, height -1..1, metres away)."""
    x, y, z, pitch, yaw = pose[:5]
    p, q = math.radians(pitch), math.radians(yaw)
    f = np.array([math.cos(p) * math.cos(q), math.cos(p) * math.sin(q), math.sin(p)])
    r = np.array([-math.sin(q), math.cos(q), 0.])
    up = np.cross(f, r)
    hw, hh, bad = 18. / mm, 10.125 / mm, []   # 36 x 20.25 mm sensor, as in build_reel.py
    for s in np.linspace(-1, 1, cols):
        a = f + r * s * hw
        h = a[:2] / np.linalg.norm(a[:2])
        X, Y = x + h[0] * D, y + h[1] * D
        inside = (abs(X) < W * .49875) & (abs(Y) < W * .49875)
        g = np.where(inside, sample(H, X, Y), WATER if A.water is not None else -1e9)
        top = np.maximum(g, WATER)
        if T is not None:
            top = top + np.where(inside & (D > 4000) & (sample(T, X, Y) > .35), A.tree_height * 100, 0)
        v = np.stack([h[0] * D, h[1] * D, top - z], 1)
        w = v @ f
        sv = np.where(w > 0, (v @ up) / np.where(w > 0, w, 1) / hh, -9)   # height in the picture, 1 = top
        seen = sv > np.maximum.accumulate(np.concatenate([[-9], sv[:-1]])) + 1e-4
        border = inside & (np.maximum(abs(X), abs(Y)) > W * .485) & (g > WATER + 250)
        hit = seen & border & (abs(sv) < 1)
        if hit.any():
            bad.append((round(float(s + 1) / 2, 2), round(float(sv[hit].max()), 2), round(float(D[hit][0] / 100))))
    return len(bad) / cols, bad


def ground(x, y):
    return float(max(sample(H, np.array(x), np.array(y)), -1e9))


def ahead(p, yaw, d):
    a = math.radians(yaw)
    return p[0] + d * math.cos(a), p[1] + d * math.sin(a)


def on_ground(p, up, pitch, yaw):
    return (*p, ground(*p) + up, pitch, yaw)


exec(compile(open(A.shots, encoding="utf-8").read(), A.shots, "exec"))
assert all(a[2] == b[1] for a, b in zip(SHOTS, SHOTS[1:])), "gap or overlap between shots"
for n, a, e, mm, _, _, p0, p1, _ in SHOTS:
    mm = min(mm) if isinstance(mm, tuple) else mm   # widest lens of a zoom
    poses = [v for _, v in p0] if p1 is None else [[(1 - t) * i + t * j for i, j in zip(p0, p1)] for t in (0, .5, 1)]
    for i, q in enumerate(poses):
        share, bad = edge(q, mm)
        print(f"{n:16s} {i}  edge columns {share:4.0%}  " + (f"from {bad[0]} to {bad[-1]} (side, height, metres)" if bad else "clean"))
print(len(SHOTS), "shots,", SHOTS[-1][2] / FPS, "seconds")
