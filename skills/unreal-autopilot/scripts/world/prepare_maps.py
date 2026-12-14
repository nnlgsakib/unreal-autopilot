"""Turns raw Gaea (or similar) maps into files Unreal accepts, and prints the numbers for the landscape import panel.

python prepare_maps.py <folder with raw maps> [--size 8129] [--world 8000] [--height 2400]
Writes <folder>/ue_ready/. The raw maps are never changed. Needs numpy and Pillow.

Why: 8192 is not a valid Unreal landscape size, raw layer masks overlap, and PCG must not spawn things under water or on snow.
Expected files (edit the names below to match your graph): Height_Out, Snow_Snow, T_Albedo_Out, and M_<Name>_Out for
Water, Rock, Scree, Grass, Forest, Shore, TreeDensity, Flowers, Boulders.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("folder", type=Path)
ap.add_argument("--size", type=int, default=8129, choices=(8129, 4033, 2017, 1009, 505))
ap.add_argument("--world", type=float, default=8000, help="terrain width in metres")
ap.add_argument("--height", type=float, default=2400, help="metres from black to white in the heightmap")
ap.add_argument("--pcg", type=int, default=4096, help="size of the PCG masks in pixels")
A = ap.parse_args()
HERE, SIZE, PCG = A.folder.resolve(), A.size, A.pcg
OUT = HERE / "ue_ready"


def load(name, size):
    a = np.asarray(Image.open(HERE / name))
    a = a.astype(np.float32) / (1 if a.dtype == bool else np.iinfo(a.dtype).max)
    return np.clip(np.asarray(Image.fromarray(a).resize((size, size), Image.BICUBIC)), 0, 1)


def save8(a, path):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path)


for d in ("landscape", "pcg", "textures"):
    (OUT / d).mkdir(parents=True, exist_ok=True)

# 1. Heightmap: 16-bit, values untouched so the documented Z scale stays correct.
h = load("Height_Out.png", SIZE)
Image.fromarray((h * 65535 + .5).astype(np.uint16)).save(OUT / "landscape" / f"Height_{SIZE}.png")
del h

# 2. Layer weights: snow on top, the rest share what is left, every pixel sums to exactly 255.
water = load("M_Water_Out.png", SIZE)
snow = load("Snow_Snow.png", SIZE) * (1 - water)
free = 1 - snow
names = ["Rock", "Scree", "Grass", "Forest", "Shore"]
w = np.stack([load(f"M_{n}_Out.png", SIZE) * (1 - water) for n in names])
w[4] = np.maximum(w[4], water)               # lake bed uses the shore material
total = w.sum(0)
w[0] += np.clip(1 - total, 0, 1)             # anything uncovered becomes rock
w *= free / w.sum(0)
w = np.concatenate([w, snow[None]])
names.append("Snow")
q = (w * 255 + .5).astype(np.int16)
top = w.argmax(0)[None]
np.put_along_axis(q, top, np.take_along_axis(q, top, 0) + (255 - q.sum(0))[None], 0)
assert q.min() >= 0 and (q.sum(0) == 255).all()
for n, layer in zip(names, q):
    Image.fromarray(layer.astype(np.uint8)).save(OUT / "landscape" / f"Layer_{n}_{SIZE}.png")
    print(f"layer {n:7s} covers {(layer > 127).mean():6.1%}")
del w, q, top, total, snow, free, water

# 3. PCG density masks: 0 = never spawn, 255 = full density. Nothing spawns under water or on snow.
water = load("M_Water_Out.png", PCG)
dry = (water < .01) * (1 - load("Snow_Snow.png", PCG))
forest = load("M_Forest_Out.png", PCG)
near = Image.fromarray((forest * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(8))
near = np.asarray(near).astype(np.float32) / 255
edge = np.clip(4 * near * (1 - near), 0, 1)  # strongest along forest borders
grass = load("M_Grass_Out.png", PCG)
masks = {
    "Trees": load("M_TreeDensity_Out.png", PCG),
    "Shrubs": edge * np.maximum(forest, grass),
    "Grass": grass,
    "Flowers": load("M_Flowers_Out.png", PCG),
    "Boulders": load("M_Boulders_Out.png", PCG),
}
for n, m in masks.items():
    save8(m * dry, OUT / "pcg" / f"PCG_{n}.png")
    print(f"pcg {n:9s} mean density {(m * dry).mean():.3f}")

# 4. Macro colour, 8 bits per channel.
Image.open(HERE / "T_Albedo_Out.png").convert("RGB").save(OUT / "textures" / "T_MacroColor.png")
print("done:", OUT)
print(f"""Landscape import panel (check the values again after choosing the file):
  Scale X, Y  {A.world * 100 / (SIZE - 1):.4f}
  Scale Z     {A.height * 100 / 512:.4f}
  Location    0, 0, {A.height * 50:.0f}     (the panel takes the centre; mid-grey is zero height, so lift by half the range)
  PCG Get Texture Data scale {A.world * 50:.0f}, {A.world * 50:.0f}, 1""")
