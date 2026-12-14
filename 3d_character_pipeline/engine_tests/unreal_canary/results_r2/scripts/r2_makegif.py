"""r2_makegif.py <frames_dir> <gif_dir>: one looping GIF per <name>__<anim> folder of f###.png (30 fps source frames).
Timing: durations repeat 30,30,40 ms (GIF stores centiseconds) = exactly 33.33 ms average = real-time 30 fps."""
import sys, os, glob
from PIL import Image
src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
for d in sorted(glob.glob(f"{src}/*__*")):
    base = os.path.basename(d); name, anim = base.split("__", 1)
    clip = anim[len(name):].lstrip("_") if anim.startswith(name) else anim
    short = name.split("_")[0]
    fs = sorted(glob.glob(f"{d}/f*.png"))
    if not fs: continue
    ims = [Image.open(f).convert("RGB").resize((400, 300), Image.LANCZOS) for f in fs]
    w, h = ims[0].size
    pick = ims[::max(1, len(ims)//12)]
    mont = Image.new("RGB", (w, h*len(pick)))
    for i, im in enumerate(pick): mont.paste(im, (0, i*h))
    pal = mont.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    fr = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    dur = [[30, 30, 40][i % 3] for i in range(len(fr))]
    out = f"{dst}/{short}_{clip}.gif"
    fr[0].save(out, save_all=True, append_images=fr[1:], duration=dur, loop=0, optimize=True, disposal=1)
    print(out, len(fr), "frames", round(os.path.getsize(out)/1e6, 2), "MB", "sum_ms", sum(dur))
