"""Build labelled contact sheets from a render folder: python r2_sheet.py <image_dir> <out_png> <cols> [tile_w]"""
import os, sys
from PIL import Image, ImageDraw
d, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3])
tw = int(sys.argv[4]) if len(sys.argv) > 4 else 320
fs = sorted(f for f in os.listdir(d) if f.endswith(".png"))
if not fs: sys.exit("no images")
im0 = Image.open(os.path.join(d, fs[0])); th = int(tw * im0.height / im0.width)
rows = (len(fs) + cols - 1) // cols
sh = Image.new("RGB", (cols * tw, rows * (th + 16)), (20, 20, 20)); dr = ImageDraw.Draw(sh)
for i, f in enumerate(fs):
    im = Image.open(os.path.join(d, f)).convert("RGB").resize((tw, th))
    x, y = (i % cols) * tw, (i // cols) * (th + 16)
    sh.paste(im, (x, y + 16)); dr.text((x + 3, y + 2), f[:-4].replace("_rigged", "").replace("__", " | ")[:int(tw / 6)], fill=(255, 255, 255))
os.makedirs(os.path.dirname(out) or ".", exist_ok=True); sh.save(out); print(len(fs), "tiles ->", out)
