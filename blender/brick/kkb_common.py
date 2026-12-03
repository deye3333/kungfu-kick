# kkb_common.py -- shared by every Brick build driver (batch B1b). brickkit.py itself is never edited.
import colorsys

KEEP = ('yel', 'cyan', 'pink', 'lime', 'sky')          # neon / highlight colours stay
# batch B2: the reds are raised to full value (in game a red face not turned to the sun measured V 0.79, sample A wants 0.86 .. 0.93)
BRIGHT = {'redA': 1 / 0.925, 'redB': 1 / 0.925}


def soften(P, k=0.84, keep=KEEP):
    """Lowers the saturation of every palette colour (HSV S * k). Call right after all K.P.update(...) and BEFORE building any
    piece (K.selftest() numbers only match before soften). Check: grassA '#52D934' -> '#68D94E', redA '#EC4440' -> '#EC5F5C'."""
    for name, hx in list(P.items()):
        if name in keep: continue
        r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        if name in BRIGHT: v = min(v * BRIGHT[name], 1.0)
        r, g, b = colorsys.hsv_to_rgb(h, s * k, v)
        P[name] = '#%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255))
