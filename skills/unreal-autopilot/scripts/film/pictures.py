"""Look at results: put pictures side by side, and measure flicker.

python pictures.py sheet OUT.png A.png B.png ... [--cols 2] [--width 900]
python pictures.py record OUT.mkv X Y W H [--frames 40]      record part of the screen (Windows, needs ffmpeg)
python pictures.py flicker A.mkv B.mkv ... [--box X0,Y0,X1,Y1]   compare recordings (needs ffmpeg)
python pictures.py scopes A.png [REF.png]     colour numbers of a picture, and how far it is from a reference (needs numpy)
Needs Pillow; flicker also needs numpy. A lower "sparkles" number is better; compare runs of the same view only.
"""
import argparse
import json
import subprocess

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
p = sub.add_parser("sheet"); p.add_argument("out"); p.add_argument("files", nargs="+"); p.add_argument("--cols", type=int, default=2); p.add_argument("--width", type=int, default=900)
p = sub.add_parser("record"); p.add_argument("out"); p.add_argument("area", nargs=4, type=int); p.add_argument("--frames", type=int, default=40)
p = sub.add_parser("flicker"); p.add_argument("files", nargs="+"); p.add_argument("--box")
p = sub.add_parser("scopes"); p.add_argument("file"); p.add_argument("ref", nargs="?")


def sheet(a):
    from PIL import Image
    pics = [Image.open(f).convert("RGB") for f in a.files]
    h = max(round(i.height * a.width / i.width) for i in pics)
    rows = -(-len(pics) // a.cols)
    out = Image.new("RGB", (a.cols * a.width, rows * (h + 4)))
    for k, i in enumerate(pics):
        out.paste(i.resize((a.width, round(i.height * a.width / i.width))), (k % a.cols * a.width, k // a.cols * (h + 4)))
    out.save(a.out)
    print("saved", a.out)


def record(a):
    x, y, w, h = map(str, a.area)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "gdigrab", "-framerate", "30", "-draw_mouse", "0", "-offset_x", x,
                    "-offset_y", y, "-video_size", w + "x" + h, "-i", "desktop", "-frames:v", str(a.frames), "-c:v", "ffv1", "-pix_fmt", "bgr0", a.out], check=True)


def measure(path):
    """What a colourist reads off scopes: brightness spread, clipping, saturation, and the colour cast in
    shadows, mid-tones and highlights (red minus blue and green minus magenta, in 0..255 steps)."""
    import numpy as np
    from PIL import Image
    p = np.asarray(Image.open(path).convert("RGB").resize((480, 270)), dtype=np.float32)
    lum = p @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    mx, mn = p.max(2), p.min(2)
    out = {"brightness 1/5/50/95/99 %": [round(float(np.percentile(lum, q))) for q in (1, 5, 50, 95, 99)],
           "crushed % (below 3)": round(float((lum < 3).mean() * 100), 1),
           "clipped % (above 252)": round(float((mx > 252).mean() * 100), 1),
           "saturation 0..100": round(float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean() * 100), 1)}
    for name, lo, hi in (("shadows", 0, 64), ("midtones", 64, 180), ("highlights", 180, 256)):
        m = (lum >= lo) & (lum < hi)
        if m.sum() < 50:
            out[name] = "too few pixels"
            continue
        r, g, b = (float(p[..., i][m].mean()) for i in range(3))
        out[name] = {"share %": round(float(m.mean() * 100)), "warm(+)/cool(-)": round(r - b, 1), "green(+)/magenta(-)": round(g - (r + b) / 2, 1)}
    return out


def scopes(a):
    m = measure(a.file)
    if a.ref:
        r = measure(a.ref)
        m = {"picture": m, "reference": r, "difference (picture minus reference)": {
            "median brightness": m["brightness 1/5/50/95/99 %"][2] - r["brightness 1/5/50/95/99 %"][2],
            "saturation": round(m["saturation 0..100"] - r["saturation 0..100"], 1),
            **{k: {kk: round(m[k][kk] - r[k][kk], 1) for kk in ("warm(+)/cool(-)", "green(+)/magenta(-)")}
               for k in ("shadows", "midtones", "highlights") if isinstance(m[k], dict) and isinstance(r[k], dict)}}}
    print(json.dumps(m, indent=1))


def flicker(a):
    import numpy as np
    for f in a.files:
        s = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", f], capture_output=True, check=True).stdout)["streams"][0]
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
        v = np.frombuffer(raw, np.uint8).reshape(-1, s["height"], s["width"]).astype(np.float32)
        if a.box:
            x0, y0, x1, y1 = map(int, a.box.split(","))
            v = v[:, y0:y1, x0:x1]
        v = v[[0] + [i for i in range(1, len(v)) if np.abs(v[i] - v[i - 1]).mean() > .02]]   # drop repeated frames
        if len(v) < 4:
            print(f"{f}: only {len(v)} different frames. Is the editor window in front?")
            continue
        flash = v[1:-1] - np.maximum(v[:-2], v[2:])   # pixels that are bright for one frame only
        print(f"{f}: {len(v)} frames, flicker {np.abs(v[:-2] - 2 * v[1:-1] + v[2:]).mean():.2f}, sparkles per megapixel {(flash > 20).mean() * 1e6:.0f}")


a = ap.parse_args()
{"sheet": sheet, "record": record, "flicker": flicker, "scopes": scopes}[a.cmd](a)
