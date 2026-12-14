"""Nature rules as pictures: one density mask per species, made from height, slope, wetness, treeline and canopy edges.

python make_biome_masks.py <folder with raw maps> [--size 8129] [--world 8000] [--height 2400] [--water 100.8] [--treeline 520]
Run prepare_maps.py first. Writes <folder>/ue_ready/pcg/ECO_*.png at 4096 pixels. Needs numpy and Pillow.
Change the rules at the bottom, run again, import the masks (sRGB off, Masks compression) and regenerate PCG.
The heights in the rules (170, 230, 290, 480 m) and the sun direction in `shade` fit an 8 km alpine lake; adapt them to your terrain.
"""
import argparse
import os

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("folder")
ap.add_argument("--size", type=int, default=8129)
ap.add_argument("--world", type=float, default=8000)
ap.add_argument("--height", type=float, default=2400)
ap.add_argument("--water", type=float, default=100.8)
ap.add_argument("--treeline", type=float, default=520)
A = ap.parse_args()
os.chdir(A.folder)
N, PX = 4096, A.world / 4096
R = 'ue_ready/'

def load(p):
    im = Image.open(p)
    a = np.asarray(im).astype(np.float32)
    if a.ndim == 3: a = a[..., 0]
    a /= 65535 if a.max() > 255 else 255
    return np.asarray(Image.fromarray(a).resize((N, N), Image.BOX))

def blur(a, sigma):
    """Near-gaussian: three box blurs, sigma in pixels."""
    r = max(1, round(sigma))
    for ax in (0, 1) * 3:
        pad = [(0, 0), (0, 0)]; pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode='edge').astype(np.float64), axis=ax)
        w = 2 * r + 1
        a = ((c[w:] - c[:-w]) if ax == 0 else (c[:, w:] - c[:, :-w])) / w
    return a.astype(np.float32)

def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def noise(metres, seed):
    """Smooth noise, uniform 0..1 distribution, features about `metres` wide."""
    c = int(np.ceil(A.world / metres)) + 3
    g = np.random.default_rng(seed).normal(size=(c, c)).astype(np.float32)
    a = np.asarray(Image.fromarray(g).resize((N, N), Image.BICUBIC))
    s = np.sort(a[::16, ::16].ravel())
    return (np.searchsorted(s, a) / len(s)).astype(np.float32)

def fbm(metres, seed):
    a = noise(metres, seed) + .5 * noise(metres / 2.3, seed + 1) + .28 * noise(metres / 5.1, seed + 2)
    s = np.sort(a[::16, ::16].ravel())
    return (np.searchsorted(s, a) / len(s)).astype(np.float32)

L = {n: load(R + f'landscape/Layer_{n}_{A.size}.png') for n in ['Rock', 'Scree', 'Grass', 'Forest', 'Shore', 'Snow']}
H = load(R + f'landscape/Height_{A.size}.png') * A.height
T = np.clip(load(R + 'pcg/PCG_Trees.png') / .55, 0, 1)
B = load(R + 'pcg/PCG_Boulders.png')
flow = load('M_Flow_Out.png')
above = H - A.water
land = step(.6, 2.0, above)

gy, gx = np.gradient(blur(H, 2), PX)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
hollow = np.clip((blur(H, 30) - blur(H, 3)) / 8, -1, 1)          # + in gullies, - on ridges
shade = -(gx * .44 + gy * .9) / np.maximum(np.hypot(gx, gy), .05)  # + faces away from the evening sun side
water = np.exp(-np.clip(above, 0, None) / 14)
wet = np.clip(.42 + .33 * hollow + .30 * step(.15, .6, blur(flow, 3)) * land + .42 * water
              + .10 * shade - .012 * np.clip(slope - 18, 0, 40) + .30 * (fbm(260, 10) - .5), 0, 1)

line = A.treeline + 130 * (fbm(500, 20) - .5) + 60 * hollow              # local treeline, higher in gullies
low = 1 - step(line - 130, line, H)
soil = step(.25, .75, L['Forest'] + .35 * L['Grass'] + .25 * L['Scree'])
steep = 1 - step(36, 47, slope)

# stands: dense groups with clearings. Meadows only get small islands of trees
open_ = fbm(230, 30)
forest = T * step(.28, .55, open_ + .25 * (fbm(45, 33) - .5)) * (.55 + .45 * step(.2, .6, noise(22, 36)))
island = L['Grass'] * step(.86, .96, fbm(120, 40)) * step(.35, .7, noise(20, 41)) * .8
canopy = np.clip(np.maximum(forest, island), 0, 1) * land * steep * (1 - L['Snow'])

sp = fbm(190, 50) - .5                                             # species patches
birch = step(.66, .86, wet + .5 * sp) * (1 - step(170, 290, H))
pine = 1 - step(.28, .48, wet + .5 * (fbm(210, 55) - .5))
pine = np.maximum(pine, .6 * step(230, 480, H)) * (1 - birch)
spruce = np.clip(1 - birch - pine, 0, 1)
spruce, pine, birch = [.8 * w + m for w, m in ((spruce, .11), (pine, .06), (birch * (H < 290), .03))]   # few stands are pure
tall = canopy * low
edge = np.clip(blur(tall, 7) * 2.2, 0, 1) * (1 - step(.25, .6, blur(tall, 2))) * land * steep * (1 - L['Snow'])
stunted = T * step(line - 190, line - 60, H) * (1 - step(line + 20, line + 110, H)) * steep * step(.35, .7, fbm(70, 60)) * (1 - L['Snow'])

out = {
    'Spruce': tall * spruce,
    'Pine': tall * pine,
    'Birch': tall * birch + .35 * edge * step(.55, .8, wet) * (1 - step(170, 290, H)),
    'Saplings': edge * step(.35, .75, fbm(60, 70)),
    'Stunted': stunted,
    'Dead': 5 * (tall * (.035 + .10 * pine) * step(.5, .8, fbm(90, 80)) + .18 * stunted),
    'Heath': np.clip(soil + L['Grass'], 0, 1) * land * steep * (1 - .8 * blur(tall, 3)) * (1 - step(.45, .7, wet))
             * step(.55, .78, fbm(75, 90)) * (1 - step(line + 60, line + 220, H)),
    'Boulders': np.clip(B * .5 + .6 * L['Scree'] + .25 * L['Shore'], 0, 1) * land * step(.6, .9, fbm(85, 95)) * (1 - L['Snow']),
}
for k, v in out.items():
    v = np.clip(v, 0, 1); assert v[above < .3].max() < .02, k
    Image.fromarray((v * 255).astype(np.uint8)).save(R + f'pcg/ECO_{k}.png')
    print(f'{k:9s} {v.mean() * A.world ** 2:12.0f} m2 weighted')
# R canopy shade, G wetness, B patchiness: read by the landscape material
shadow = np.clip(blur(tall, 2) * 1.2, 0, 1)
Image.fromarray((np.dstack([shadow, wet, fbm(38, 99)]) * 255).astype(np.uint8)).save(R + 'pcg/ECO_Ground.png')
f = L['Forest'] > .5
print('closed canopy in forest', round(float((tall[f] > .5).mean()), 2), 'wet', np.percentile(wet[land > .5], [5, 50, 95]).round(2))
