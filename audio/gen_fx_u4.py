#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kungfu Kick Evolution, batch U4: pack_fx = the sounds of the brick reveal, the tier effects (buy / equip) and the secret shot cutscene.
Synthesised by code only (numpy), with the tools of gen_sfx.py (same loudness method). Every sound starts on its first sample, so the
game can play it on the very frame of the event.
Run:  python gen_fx_u4.py            (in F:\\KungfuKick\\audio)
Writes pack_fx.wav, sfx_u4\\<name>.wav and ADDS the pack and its sounds to manifest.json (the other packs are not touched).
Then: upload pack_fx.wav, put its id in assets.json as "pack_fx", run tools\\build_sounddata.py."""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_sfx as g

g.rng = np.random.default_rng(5151)
SR = g.SR
T, nz, filt, ex, gl, tone, mix, nm, sat, reverb = g.T, g.nz, g.filt, g.ex, g.gl, g.tone, g.mix, g.nm, g.sat, g.reverb
note = g.note

# ---------- brick reveal ----------
def s_brick_burst():                                    # the bricks burst out of the pit and fly up to their orbit
    d = 0.6
    pop = g.thud(170, 60, 0.3, 0.07, 300, 2600, 0.9, 0.012)
    air = g.whoosh(d, 350, 2400, 1.4, 0.35, 1.3) * 0.7
    clat = g.grains(d, 26, 1200, 6500, (0.004, 0.012), None, 0.25) * 0.5
    return mix((nm(pop), 0, 1.0), (nm(air), 0.01, 0.55), (nm(clat), 0.03, 0.35))

def s_brick_lock():                                     # one brick snaps into its place: a hard plastic click with a short pitch
    d = 0.09
    click = filt(nz(d), 1800, 9000) * ex(d, 0.004, 0.0003)
    body = g.fmbell(note(22), d, 2.3, 1.2, 0.018)
    knock = tone(gl(520, 330, d, 0.4)) * ex(d, 0.012, 0.0005)
    return mix((nm(click), 0, 0.8), (nm(body), 0, 0.6), (nm(knock), 0, 0.7))

def s_brick_flash():                                    # the flash when the footballer is complete: bright hit and a ringing chord
    d = 1.1
    hit = filt(nz(0.25), 700, 12000) * ex(0.25, 0.03, 0.0004)
    low = g.thud(130, 55, 0.4, 0.09, 200, 1500, 0.4)
    chord = sum(nm(g.bell(note(s), d, 1.0, 0.4)) * a for s, a in ((7, 1.0), (12, 0.8), (19, 0.6), (24, 0.4)))
    shim = filt(nz(d), 5000, 14000) * ex(d, 0.22, 0.004) * 0.25
    return reverb(mix((nm(hit), 0, 0.9), (nm(low), 0, 0.8), (nm(chord), 0, 0.9), (shim, 0, 1.0)), 0.6, 0.18)

# ---------- tier effects ----------
def s_tier_buy():                                       # a new ball or Chi tier is bought: rising run, then a bell with a shimmer
    runs = g.run([7, 10, 12, 15, 19], 0.055, 0.45, 0.8)
    top = nm(g.bell(note(24), 0.9, 1.0, 0.35))
    spark = filt(nz(0.7), 6000, 15000) * ex(0.7, 0.16, 0.003) * 0.3
    return reverb(mix((nm(runs), 0, 0.9), (top, 0.28, 1.0), (spark, 0.28, 1.0)), 0.7, 0.2)

def s_tier_equip():                                     # an owned tier is put on: a ping and a short sweep of air
    ping = nm(g.fmbell(note(19), 0.4, 1.5, 1.6, 0.12))
    air = nm(g.whoosh(0.3, 900, 4200, 1.8, 0.3, 1.2))
    snap = filt(nz(0.05), 1500, 8000) * ex(0.05, 0.005, 0.0003)
    return reverb(mix((ping, 0, 1.0), (air, 0, 0.35), (nm(snap), 0, 0.5)), 0.3, 0.12)

# ---------- secret shot cutscene ----------
CUT_RISE = 77 / 30                                      # the foot meets the ball 77 samples (30 per second) after the start

def s_cut_wind():                                       # wind that rises through the whole jump; it ends on the contact frame
    d = CUT_RISE
    t = T(d) / d
    wind = g.svf(nz(d), gl(220, 2600, d, 1.6), 1.3, 'bp') * (0.12 + 0.88 * t ** 2.2)
    high = g.svf(nz(d), gl(1500, 7000, d, 2.0), 2.2, 'bp') * t ** 3.5 * 0.5
    sub = tone(gl(45, 110, d, 1.5)) * (0.05 + 0.95 * t ** 2.5) * 0.5
    return nm(wind) * 0.9 + nm(high) * 0.45 + sub

def s_cut_hit():                                        # the foot meets the ball upside down in the air: a heavy, dry hit
    body = g.impact(190, 48, 0.6, 0.11, (700, 300, 0.02, 0.7), (600, 6000, 0.012, 0.9), 0.4)
    drum = g.taiko(82, 0.6, 1.2)
    crack = filt(nz(0.12), 2500, 11000) * ex(0.12, 0.012, 0.0003)
    return sat(mix((nm(body), 0, 1.0), (nm(drum), 0, 0.7), (nm(crack), 0, 0.6)), 1.6)

def s_cut_boom():                                       # the ball leaves the foot: an explosion with a long low tail
    d = 1.8
    sub = tone(gl(95, 30, d, 0.3)) * ex(d, 0.5, 0.002)
    blast = filt(nz(d), 60, 1800) * ex(d, 0.32, 0.002)
    crack = filt(nz(0.3), 1200, 9000) * ex(0.3, 0.035, 0.0004)
    debris = g.grains(d, 40, 300, 3000, (0.01, 0.04), 0.35, 0.5) * 0.4
    return reverb(sat(mix((nm(sub), 0, 1.0), (nm(blast), 0, 0.9), (nm(crack), 0, 0.7), (debris, 0.05, 1.0)), 1.8), 1.0, 0.22, 3500)

S, A, B, C, D, E, F = -7.5, -9.5, -11.5, -14.0, -16.5, -19.5, -22.0
REG = [
 ('brick_burst', s_brick_burst, C, 'Reveal bricks', 0.04, 'Bricks burst out', 'Brick reveal: the frame the bricks leave the pit'),
 ('brick_lock', s_brick_lock, F, 'Reveal bricks', 0.08, 'Brick locks in', 'Brick reveal: the frame a brick reaches its place in the figure (higher pitch towards the head)'),
 ('brick_flash', s_brick_flash, B, 'Reveal bricks', 0.0, 'Flash', 'Brick reveal: the frame of the flash; lower and louder for a higher rarity'),
 ('tier_buy', s_tier_buy, C, 'Tier effects', 0.0, 'Tier bought', 'Shop: a new ball or Chi tier is bought'),
 ('tier_equip', s_tier_equip, D, 'Tier effects', 0.03, 'Tier equipped', 'Shop: an owned ball or Chi tier is put on'),
 ('cut_wind', s_cut_wind, D, 'Secret cutscene', 0.0, 'Rising wind', 'Secret shot cutscene: from its first frame, 2.57 s long, cut on the contact frame'),
 ('cut_hit', s_cut_hit, S, 'Secret cutscene', 0.0, 'Contact', 'Secret shot cutscene: the frame the foot meets the ball'),
 ('cut_boom', s_cut_boom, S, 'Secret cutscene', 0.0, 'Explosion', 'Secret shot cutscene: the frame the ball leaves the foot (cut to the flight)'),
]
PACK = 'pack_fx'

def main():
    os.makedirs(os.path.join(HERE, 'sfx_u4'), exist_ok=True)
    man = json.load(open(os.path.join(HERE, 'manifest.json'), encoding='utf-8'))
    gap = man['gap']
    for name in [n for n, s in man['sounds'].items() if s['pack'] == PACK]:
        del man['sounds'][name]
    parts, pos = [], 0.0
    for name, fn, target, cat, pv, label, when in REG:
        x0 = g.fade(filt(np.asarray(fn(), dtype=float), 38, 17000), 0.0005, 0.02)
        x = g.norm(x0); L = g.lkf(x); thr = 1.0
        for t in (0.8, 0.65, 0.5):
            if target - L <= 0.3: break
            x = g.norm(g.limit(x0, t)); L = g.lkf(x); thr = t
        if name != 'cut_wind':
            while len(x) > SR * 0.05 and np.max(np.abs(x[-int(SR * 0.02):])) < 2e-4: x = x[:-int(SR * 0.02)]
        x = g.fade(x, 0.0005, 0.004 if name == 'cut_wind' else 0.01); d = len(x) / SR
        vol = round(min(1.0, 10 ** ((target - L) / 20)), 2)
        g.save(os.path.join(HERE, 'sfx_u4', name + '.wav'), x)
        first = int(np.argmax(np.abs(x) > 0.1 * np.max(np.abs(x)))) / SR * 1000
        man['sounds'][name] = {'pack': PACK, 'start': round(pos, 6), 'end': round(pos + d, 6), 'dur': round(d, 6), 'vol': vol, 'pitchVar': pv,
                               'cat': cat, 'label': label, 'when': when, 'target': target, 'lkf': round(L, 1)}
        parts += [x, np.zeros(int(SR * gap))]; pos += d + int(SR * gap) / SR
        print(f'{name:12s} {d:5.2f}s  lkf {L:6.1f}  target {target:6.1f}  vol {vol:4.2f}  reaches 10% of its peak after {first:.1f} ms' + (f'  limited {thr}' if thr < 1 else ''))
    y = np.concatenate(parts); g.save(os.path.join(HERE, PACK + '.wav'), y)
    man['packs'][PACK] = {'dur': round(len(y) / SR, 3)}
    for cat in ('Reveal bricks', 'Tier effects', 'Secret cutscene'):
        if cat not in man['cats']: man['cats'].append(cat)
    json.dump(man, open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('pack', PACK, round(len(y) / SR, 3), 's')

if __name__ == '__main__':
    main()
