"""Look at results: put pictures side by side, and measure flicker.

python pictures.py sheet OUT.png A.png B.png ... [--cols 2] [--width 900]
python pictures.py record OUT.mkv X Y W H [--frames 40]      record part of the screen (Windows, needs ffmpeg)
python pictures.py flicker A.mkv B.mkv ... [--box X0,Y0,X1,Y1]   compare recordings (needs ffmpeg)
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
{"sheet": sheet, "record": record, "flicker": flicker}[a.cmd](a)
