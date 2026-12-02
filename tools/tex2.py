# tex2.py -- Kungfu Kick Evolution, brick textures v2 (TX1). Pure numpy, no bpy. Does NOT touch brickkit.py.
# Same UV scheme as brickkit (UV = studs / 8, one tile = 8 x 8 studs, V = up on walls), so the three images drop in
# for kkb_stud_color / kkb_chk4_color / kkb_stud_normal without re-exporting any mesh.
# LOOK (direction taken from Nhat's reference pictures 2026-12-02 20:46, nothing copied):
#   * stud = rounded square, 50% of the cell, corner radius 19% of its width, flat top
#   * crisp bevel (11% of the stud width) drawn as a dark band: light on the upper edge, darker on the sides,
#     darkest on the lower edge, so a stud still reads in full shade
#   * soft contact shadow around the base, slightly longer below the stud
#   * fine grain on the whole surface (colour + normal)
# Colour maps are BLACK RGBA overlays (alpha = darkening), like v1: they only darken, which is right whichever way
# Roblox combines vertex colour and SurfaceAppearance Overlay. The normal map is tangent space, OpenGL (+Y up).
import numpy as np, struct, zlib, os, sys, json

TILE = 8.0


def _png(path, a):
    h, w, c = a.shape; raw = b''.join(bytes([0]) + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    with open(path, 'wb') as f:
        f.write(bytes([137, 80, 78, 71, 13, 10, 26, 10]) + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0))
                + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))


def _sm(x, a, b):
    y = np.clip((x - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)


def _noise(n, lo, hi, seed):
    """Seamless band-limited noise (wavelength lo..hi pixels), mean 0, std 1."""
    rng = np.random.default_rng(seed); f = np.fft.fftfreq(n)
    fx, fy = np.meshgrid(f, f); r = np.hypot(fx, fy)
    band = np.exp(-0.5 * ((r - 0.5 * (1 / lo + 1 / hi)) / (0.5 * (1 / lo - 1 / hi))) ** 2)
    z = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * band).real
    return (z - z.mean()) / z.std()


def _pebble(n, cells, seed):
    """Seamless pebbled-leather cells: returns 0 on the creases between cells, 1 on the cell tops."""
    rng = np.random.default_rng(seed); c = n / cells
    jx_, jy_ = rng.random((cells, cells)), rng.random((cells, cells))
    yy, xx = np.mgrid[0:n, 0:n]; gx, gy = (xx + 0.5) / c, (yy + 0.5) / c
    ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    f1 = np.full((n, n), 9.0); f2 = np.full((n, n), 9.0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            kx, ky = (ix + dx) % cells, (iy + dy) % cells
            dd = np.hypot(ix + dx + jx_[ky, kx] - gx, iy + dy + jy_[ky, kx] - gy)
            f2 = np.where(dd < f1, f1, np.minimum(f2, dd)); f1 = np.minimum(f1, dd)
    return _sm(f2 - f1, 0.0, 0.42)


def _sdf(X, Y, hs, rc):
    qx, qy = np.abs(X) - (hs - rc), np.abs(Y) - (hs - rc)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rc


def make_textures(out, n=1024, prefix='kkb2', stud=0.52, corner=0.24, bevel=0.14, height=0.084,
                  a_top=0.0, a_side=0.17, a_bot=0.30, a_field=0.02, halo_a=0.14, halo_w=0.050, halo_drop=0.012,
                  grain_a=0.018, grain_n=0.0011, cells=224, dark=0.16, flip_g=False, seed=7):
    """stud / corner / bevel are fractions (stud of the cell, corner and bevel of the stud width); height = stud height
    in studs (normal map strength); a_* = darkening of the bevel (upper edge, sides, lower edge) and of the open field;
    halo_* = contact shadow; grain_a / grain_n = grain in colour / in the normal map; dark = checker darkness."""
    os.makedirs(out, exist_ok=True)
    px = TILE / n                                              # studs per pixel
    t = (np.arange(n) + 0.5) * px                              # index 0 = v 0 = bottom row of the image
    f = t - np.floor(t) - 0.5; X, Y = np.meshgrid(f, f)        # X = along u (columns), Y = along v (rows)
    hs = stud / 2; rc = corner * stud; bw = bevel * stud; e = 0.9 * px
    d = _sdf(X, Y, hs, rc)                                     # < 0 inside the stud outline
    gy, gx = np.gradient(d, px); ln = np.maximum(np.hypot(gx, gy), 1e-9); oy = gy / ln
    band = _sm(d, -bw - e, -bw + e) * (1 - _sm(d, -e, e))      # 1 on the bevel
    top = 1 - _sm(d, -bw - e, -bw + e)                         # 1 on the flat top
    field = _sm(d, -e, e)                                      # 1 outside the stud
    up, dn = np.clip(oy, 0, 1), np.clip(-oy, 0, 1)
    a_bev = a_side + (a_top - a_side) * up + (a_bot - a_side) * dn
    d2 = _sdf(X, Y + halo_drop, hs, rc)
    halo = halo_a * (1 - _sm(d2, 0.0, halo_w)) ** 1.6
    peb = _pebble(n, int(cells), seed); g2 = _noise(n, 10.0, 26.0, seed + 1)        # leather cells + a slow waviness
    grain = np.clip(grain_a * (1 - peb) + 0.25 * grain_a * (0.5 + 0.5 * np.tanh(g2)), 0, 1) * (1 - band)
    keep = (1 - band * a_bev) * (1 - field * (a_field + halo)) * (1 - grain)      # what is left of the brick colour
    cu, cv = np.meshgrid(np.floor(t / 4), np.floor(t / 4)); res = {}
    for name, k in ((prefix + '_stud_color', 0.0), (prefix + '_chk4_color', (cu + cv) % 2)):
        a = 1 - keep * (1 - dark * k); z = np.zeros_like(a)
        img = np.stack([z, z, z, a], -1)[::-1]
        img = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8); _png(os.path.join(out, name + '.png'), img); res[name] = int(img.sum())
    h = height * np.clip(-d / bw, 0, 1) + grain_n * (1 - band) * (peb + 0.35 * g2 * 0.5)      # the bevel itself stays clean
    dv, du = np.gradient(h, px)
    nx, ny = -du, -dv * (-1 if flip_g else 1); l = np.sqrt(nx * nx + ny * ny + 1)
    img = (np.stack([nx / l, ny / l, 1 / l], -1)[::-1] * 0.5 + 0.5)
    img = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8); _png(os.path.join(out, prefix + '_stud_normal.png'), img); res[prefix + '_stud_normal'] = int(img.sum())
    res['stats'] = dict(field_alpha=round(float(1 - keep[field > 0.99].mean()), 4), mean_alpha=round(float(1 - keep.mean()), 4),
                        bevel_px=round(bw / px, 1), stud_px=round(stud / px, 1), max_slope=round(height / bw, 2))
    return res


if __name__ == '__main__':
    kw = dict(a.split('=') for a in sys.argv[2:]); kw = {k: (v if k == 'prefix' else float(v)) for k, v in kw.items()}
    print(json.dumps(make_textures(sys.argv[1] if len(sys.argv) > 1 else 'tex2_out', **kw)))
