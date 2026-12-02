# kkb_measure.py -- colour check of a Brick screenshot (same maths as the kkb_measure function of the B1b brief, PIL instead of bpy).
# usage: python kkb_measure.py picture.png [more.png]     (also converts a .jpg to .png when a second "name.png" target is given with --png)
import sys
import numpy as np
from PIL import Image


def kkb_measure(path):
    a = np.asarray(Image.open(path).convert('RGB'), dtype=np.float32) / 255.0
    h, w = a.shape[:2]
    a = a[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
    px = a.reshape(-1, 3); mx = px.max(1); mn = px.min(1); V = mx; d = np.maximum(mx - mn, 1e-6); S = (mx - mn) / np.maximum(mx, 1e-6)
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    H = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    out = {}
    for name, lo, hi in (('green', 95, 135), ('red', 345, 372), ('orange', 15, 38), ('sky', 190, 230)):
        Hh = np.where(H < lo, H + 360, H) if hi > 360 else H
        m = (Hh >= lo) & (Hh < hi) & (S > 0.25) & (V > 0.30)
        if m.sum() < 500: out[name] = None; continue
        s = S[m]; v = V[m]; lit = v >= np.quantile(v, 0.6); sh = v <= np.quantile(v, 0.25)
        out[name] = dict(share=round(float(m.mean()), 3), lit_S=round(float(np.median(s[lit])), 2), lit_V=round(float(np.median(v[lit])), 2),
                         shade_S=round(float(np.median(s[sh])), 2), shade_V=round(float(np.median(v[sh])), 2))
    return out


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '--png':          # --png source.jpg target.png : convert, then measure the png
        Image.open(args[1]).convert('RGB').save(args[2]); args = [args[2]]
    for p in args:
        print(p); [print('  ', k, v) for k, v in kkb_measure(p).items()]
