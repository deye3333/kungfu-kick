#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kungfu Kick Evolution: bộ tiếng tổng hợp hoàn toàn bằng code (numpy), không dùng mẫu thu âm nào.
Chạy: python3 gen_sfx.py <thư mục ra>. Cùng hạt giống thì ra đúng cùng một bộ file.
Ra: sfx/<tên>.wav (từng tiếng), pack_*.wav (ghép theo nhóm để upload ít file), loop_*.wav, manifest.json.
Mọi nốt nhạc nằm trong La thứ ngũ cung (La Đô Rê Mi Sol) để các tiếng chồng lên nhau không chỏi.
Âm lượng gợi ý (vol) tính từ độ to đo được (K-weighting, cửa sổ 125 ms) để tiếng nào cũng đúng bậc to nhỏ đã định."""
import numpy as np, wave, json, os, sys

SR = 44100
rng = np.random.default_rng(4747)
PAD = 2048

# ---------- công cụ ----------
def T(d): return np.arange(int(round(SR * d))) / SR
def nz(d): return rng.standard_normal(int(round(SR * d)))
def fade(x, a=0.002, r=0.02):
    y = np.array(x, dtype=float); n = len(y)
    na = min(n // 2, int(SR * a)); nr = min(n // 2, int(SR * r))
    if na > 1: y[:na] *= np.linspace(0, 1, na)
    if nr > 1: y[-nr:] *= np.linspace(1, 0, nr)
    return y
def _resp(n, lo, hi, order):
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-6); H = np.ones(len(f))
    if lo: H = H / np.sqrt(1 + (lo / f) ** (2 * order))
    if hi: H = H / np.sqrt(1 + (f / hi) ** (2 * order))
    return H
def filt(x, lo=None, hi=None, order=2):
    """Lọc pha 0 qua FFT, có đệm 0 hai đầu để không bị vòng đầu đuôi."""
    xp = np.concatenate([np.zeros(PAD), np.asarray(x, dtype=float), np.zeros(PAD)]); n = len(xp)
    return np.fft.irfft(np.fft.rfft(xp) * _resp(n, lo, hi, order), n)[PAD:PAD + len(x)]
def pfilt(x, lo=None, hi=None, order=2):
    """Lọc vòng (giữ tính tuần hoàn), dùng cho tiếng lặp."""
    n = len(x); return np.fft.irfft(np.fft.rfft(x) * _resp(n, lo, hi, order), n)
def reso(x, fc, q):
    xp = np.concatenate([np.zeros(PAD), np.asarray(x, dtype=float), np.zeros(PAD)]); n = len(xp)
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-6); H = 1 / np.sqrt(1 + (q * (f / fc - fc / f)) ** 2)
    return np.fft.irfft(np.fft.rfft(xp) * H, n)[PAD:PAD + len(x)]
def svf(x, fc, q=1.0, mode='bp'):
    """Bộ lọc biến trạng thái, tần số cắt đổi theo thời gian (fc là số hoặc mảng)."""
    n = len(x)
    fc = np.full(n, float(fc)) if np.ndim(fc) == 0 else np.asarray(fc, dtype=float)
    fl = (2 * np.sin(np.pi * np.clip(fc, 20, SR / 6.5) / SR)).tolist(); xl = np.asarray(x, dtype=float).tolist()
    damp = 1.0 / q; low = 0.0; bnd = 0.0; out = [0.0] * n
    m = 0 if mode == 'lp' else (1 if mode == 'bp' else 2)
    for i in range(n):
        fi = fl[i]; low += fi * bnd; high = xl[i] - low - damp * bnd; bnd += fi * high
        out[i] = low if m == 0 else (bnd if m == 1 else high)
    return np.array(out)
def ex(d, tau, att=0.002):
    """Đường bao gõ: vào nhanh, tắt theo hàm mũ, và nhả hẳn về 0 ở cuối để chỗ cắt không kêu "tách"."""
    t = T(d); return (1 - np.exp(-t / max(att, 1e-5))) * np.exp(-t / tau) * np.clip((d - t) / min(0.03, d * 0.25), 0, 1)
def swell(d, peak=0.5, p=1.0):
    t = T(d) / d; a = np.where(t < peak, t / peak, (1 - t) / (1 - peak)); return np.sin(0.5 * np.pi * np.clip(a, 0, 1)) ** p
def gl(f0, f1, d, curve=1.0):
    t = T(d) / d; return f0 * (f1 / f0) ** (t ** curve)
def tone(f, d=None):
    if np.ndim(f) == 0: f = np.full(int(round(SR * d)), float(f))
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def harm(f, amps, d=None):
    if np.ndim(f) == 0: f = np.full(int(round(SR * d)), float(f))
    ph = 2 * np.pi * np.cumsum(f) / SR; y = np.zeros(len(f)); fmax = float(np.max(f))
    for k, a in enumerate(amps, start=1):
        if a == 0 or k * fmax > SR * 0.45: continue
        y += a * np.sin(k * ph)
    return y
def mix(*parts):
    n = max(int(round(SR * o)) + len(s) for s, o, g in parts); y = np.zeros(n)
    for s, o, g in parts:
        i = int(round(SR * o)); y[i:i + len(s)] += np.asarray(s) * g
    return y
def sat(x, drive=1.5): return np.tanh(np.asarray(x) * drive) / np.tanh(drive)
def norm(x, peak=0.89):
    m = float(np.max(np.abs(x))); return x * (peak / m) if m > 0 else x
def nm(x): return norm(x, 1.0)
def reverb(x, dur=0.8, wet=0.25, bright=5000, pre=0.012):
    n = int(SR * dur); ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n); ir = filt(ir, 250, bright)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12
    N = len(x) + n; W = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)
    p = int(SR * pre); out = np.zeros(N + p); out[:len(x)] += x; out[p:] += W * wet
    return out
def limit(x, thr=0.6, win=0.004):
    """Hạn biên nhìn trước: ép các đỉnh xuống thr lần đỉnh lớn nhất mà không bẻ dạng sóng, để tiếng dày và to hơn ở cùng mức đỉnh."""
    a = np.abs(x); w = max(3, int(SR * win)) | 1; h = w // 2
    env = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(h, a[0]), a, np.full(h, a[-1])]), w).max(axis=1)
    k = np.hanning(w + 2)[1:-1]; env = np.convolve(np.concatenate([np.full(h, env[0]), env, np.full(h, env[-1])]), k / k.sum(), 'valid')
    t = thr * float(np.max(a)); return x * (t / np.maximum(env, t))
def lkf(x, win=0.125):
    """Độ to gần với tai nghe: K-weighting (ITU BS.1770) rồi lấy cửa sổ 125 ms to nhất, dB so với mức đầy thang."""
    n = len(x) + 4096; X = np.fft.rfft(x, n); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-6)
    Vh = 10 ** (3.99984 / 20); Vb = Vh ** 0.49967; s = 1j * f / 1681.97; H = (Vh * s * s + Vb * s / 0.7072 + 1) / (s * s + s / 0.7072 + 1)
    s2 = 1j * f / 38.135; H = H * s2 * s2 / (s2 * s2 + s2 / 0.5003 + 1)
    y = np.fft.irfft(X * H, n)[:len(x)]; w = int(SR * win)
    if len(y) < w: y = np.concatenate([y, np.zeros(w - len(y))])
    c = np.concatenate([[0.0], np.cumsum(y * y)]); return float(10 * np.log10(np.max(c[w:] - c[:-w]) / w + 1e-12))

# ---------- nhạc cụ ----------
A4 = 440.0
def note(semi): return A4 * 2 ** (semi / 12)           # nửa cung tính từ La4
PENT = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22, 24]         # La thứ ngũ cung: La Đô Rê Mi Sol
COIN_STEPS = [0, 3, 5, 8, 10, 12, 15, 17]               # tiền nảy gốc Mi6: Mi Sol La Đô Rê Mi Sol La
CHIME_STEPS = [-5, -2, 0, 3, 5, 7]                      # chuông gió gốc La6: Mi Sol La Đô Rê Mi
def bell(f, d, bright=1.0, tau=0.35):
    parts = [(1.0, 1.0, 1.0), (2.0, 0.55, 0.75), (2.76, 0.38, 0.55), (4.07, 0.22 * bright, 0.4), (5.4, 0.16 * bright, 0.3), (8.93, 0.08 * bright, 0.2)]
    t = T(d); y = np.zeros(len(t))
    for m, a, ds in parts:
        if f * m < SR * 0.45: y += a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (tau * ds))
    return y * (1 - np.exp(-t / 0.0008)) * np.clip((d - t) / min(0.08, d * 0.3), 0, 1)
def fmbell(f, d, ratio=1.4, idx=2.0, tau=0.2):
    t = T(d); return np.sin(2 * np.pi * f * t + idx * np.exp(-t / 0.05) * np.sin(2 * np.pi * f * ratio * t)) * ex(d, tau, 0.0008)
def pluck(f, d, bright=0.6, damp=0.996):
    """Dây gảy kiểu Karplus-Strong (gần tiếng đàn tranh). Vòng trễ N mẫu kèm bộ lọc trung bình cho chu kỳ thật là N - 0,5 mẫu,
    nên lấy mẫu lại theo tỉ lệ để ra đúng cao độ (không sửa thì nốt cao lệch tới nửa cung)."""
    N = max(2, int(round(SR / f))); ratio = f / (SR / (N - 0.5)); n = int(round(SR * d))
    buf = rng.uniform(-1, 1, N); buf = pfilt(buf, None, 1500 + 9000 * bright); buf -= np.mean(buf)
    reps = int(np.ceil((n * ratio + 2) / N)) + 1; out = np.empty(reps * N)
    for i in range(reps):
        out[i * N:(i + 1) * N] = buf; buf = damp * 0.5 * (buf + np.roll(buf, -1))
    return np.interp(np.arange(n) * ratio, np.arange(len(out)), out) * np.clip((n - np.arange(n)) / (SR * min(0.04, d * 0.3)), 0, 1)
def brass(f, d, vib=0.004):
    t = T(d); n = len(t); y = np.zeros(n); rel = np.clip((d - t) / 0.07, 0, 1)
    K = int(min(24, SR * 0.45 / f))
    for det in (-0.003, 0.0, 0.003):
        fv = f * (1 + det) * (1 + vib * np.sin(2 * np.pi * 5.2 * t + rng.uniform(0, 6.28)) * np.minimum(t / 0.25, 1))
        ph = 2 * np.pi * np.cumsum(fv) / SR
        for k in range(1, K + 1):                       # hài bậc cao vào chậm hơn: tiếng kèn mở dần
            y += np.sin(k * ph) * (1 - np.exp(-t / (0.012 + 0.006 * k))) / k ** 1.15
    return filt(y * rel / 3, 150, 3600)
def taiko(f=95, d=0.7, hard=1.0):
    """Trống lớn: thân trượt cao độ, thêm 3 mode màng trống (1,59 / 2,14 / 2,65) để loa nhỏ vẫn nghe ra tiếng trống."""
    t = T(d); body = tone(gl(f * 2.0, f, d, 0.10)) * ex(d, 0.17, 0.001)
    modes = sum(a * np.sin(2 * np.pi * f * m * t + p) * ex(d, tau, 0.001) for m, a, tau, p in ((1.59, 0.45, 0.09, 0.0), (2.14, 0.3, 0.06, 1.0), (2.65, 0.2, 0.04, 2.0)))
    skin = reso(nz(d), f * 3.2, 2.5) * ex(d, 0.045, 0.001) * 0.6
    stick = filt(nz(d), 900, 6000) * ex(d, 0.005, 0.0004) * 0.8 * hard
    return sat(body + modes + skin + stick, 1.8)
def gong(f=110, d=3.6):
    t = T(d); y = np.zeros(len(t))
    mults = [1, 1.19, 1.48, 2.02, 2.43, 2.74, 3.01, 3.66, 4.23, 5.07, 5.9, 6.8, 7.9, 9.1, 10.6]
    for i, m in enumerate(mults):
        for det in (0.0, rng.uniform(0.002, 0.008)):   # mỗi hài có một bản lệch nhẹ để tạo phách
            fr = f * m * (1 + det)
            if fr > SR * 0.45: continue
            a = 1 / (1 + 0.35 * i); tau = d / (2.2 + 0.55 * i); att = 0.004 + 0.035 * i   # hài cao nở chậm: tiếng cồng bừng lên
            y += a * np.sin(2 * np.pi * fr * t + rng.uniform(0, 6.28)) * (1 - np.exp(-t / att)) * np.exp(-t / tau)
    return nm(y * np.clip((d - t) / 0.25, 0, 1)) + nm(filt(nz(d), 80, 2500) * ex(d, 0.03, 0.001)) * 0.5
def choir(freqs, d, vowel=(750, 1150, 2750)):
    t = T(d); n = len(t); y = np.zeros(n)
    for f in freqs:
        K = int(min(40, SR * 0.4 / f))
        g = [sum(w * np.exp(-0.5 * ((f * k - c) / bw) ** 2) for c, bw, w in ((vowel[0], 130, 1.0), (vowel[1], 160, 0.6), (vowel[2], 250, 0.3))) + 0.03 for k in range(1, K + 1)]
        for v in range(4):
            fv = f * (1 + rng.uniform(-0.006, 0.006)) * (1 + 0.006 * np.sin(2 * np.pi * rng.uniform(4.8, 6.0) * t + rng.uniform(0, 6.28)))
            ph = 2 * np.pi * np.cumsum(fv) / SR
            for k in range(1, K + 1): y += g[k - 1] * np.sin(k * ph) / k ** 0.5
    return y * np.minimum(1, t / 0.18) * np.clip((d - t) / 0.35, 0, 1)
def whoosh(d, f0, f1, q=1.6, peak=0.45, p=1.5):
    return svf(nz(d), gl(f0, f1, d), q, 'bp') * swell(d, peak, p)
def thud(f0, f1, d, tau, clo, chi, camt, ctau=0.008, curve=0.35):
    return tone(gl(f0, f1, d, curve)) * ex(d, tau, 0.001) + filt(nz(d), clo, chi) * ex(d, ctau, 0.0005) * camt
def impact(f0, f1, d, tau, pok=(620, 340, 0.022, 0.5), slap=(500, 4500, 0.014, 0.7), h2=0.3):
    """Cú chạm: thân trầm trượt xuống + hài bậc 2 (loa nhỏ vẫn nghe) + tiếng "pốc" của da bóng + tiếng vỗ."""
    body = tone(gl(f0, f1, d, 0.35)) * ex(d, tau, 0.001)
    body2 = tone(gl(f0 * 2, f1 * 2, d, 0.35)) * ex(d, tau * 0.6, 0.001) * h2
    pk = tone(gl(pok[0], pok[1], d, 0.5)) * ex(d, pok[2], 0.0008) * pok[3]
    sl = filt(nz(d), slap[0], slap[1]) * ex(d, slap[2], 0.0004) * slap[3]
    return body + body2 + pk + sl
def grains(d, count, lo, hi, glen=(0.008, 0.03), density_tau=None, amp_tau=None):
    n = int(round(SR * d)); y = np.zeros(n)
    for _ in range(count):
        tt = rng.exponential(density_tau) if density_tau else rng.uniform(0, d)
        if tt >= d - 0.06: continue
        L = int(SR * rng.uniform(*glen)); g = filt(rng.standard_normal(L), lo * rng.uniform(0.7, 1.4), hi * rng.uniform(0.7, 1.3)) * np.exp(-np.arange(L) / (L / 4))
        k = int(SR * tt); m = min(L, n - k); y[k:k + m] += g[:m] * rng.uniform(0.3, 1.0) * (np.exp(-tt / amp_tau) if amp_tau else 1)
    return y
def clickset(times, lo, hi, tau, amps):
    d = max(times) + 0.08; y = np.zeros(int(SR * d)); L = int(SR * 0.06)
    for tt, a in zip(times, amps):
        c = filt(rng.standard_normal(L), lo, hi) * np.exp(-np.arange(L) / (SR * tau)); k = int(SR * tt); m = min(L, len(y) - k); y[k:k + m] += c[:m] * a
    return y
def jag(n, rate):
    steps = max(2, int(n / SR * rate) + 2); lv = rng.uniform(0.1, 1.0, steps) ** 1.5
    e = np.repeat(lv, int(np.ceil(n / steps)))[:n]; return np.convolve(e, np.ones(80) / 80, 'same')
def run(notes, gap, dur, bright=0.7):
    return mix(*[(nm(pluck(note(s), dur, bright)), i * gap, 1.0) for i, s in enumerate(notes)])
def fanfare(seq):                                       # seq: [(nửa cung, giây bắt đầu, dài)]
    return mix(*[(nm(brass(note(s), d)), st, 1.0) for s, st, d in seq])

# ---------- nhóm SÚT ----------
def s_rel_tick():
    d = 0.05; return nm(tone(gl(1500, 900, d, 0.5)) * ex(d, 0.008, 0.0004)) + nm(filt(nz(d), 2000, 7000) * ex(d, 0.003, 0.0003)) * 0.4
def s_rel_perfect():                                    # Mi6 + Mi7: báo trước tiếng ngân của cú Perfect
    return reverb(mix((nm(bell(note(19), 0.35, 1.0, 0.16)), 0, 1.0), (nm(bell(note(31), 0.3, 1.0, 0.12)), 0.03, 0.5)), 0.25, 0.1, 9000)
def s_step():
    d = 0.16; return tone(gl(150, 80, d, 0.5)) * ex(d, 0.028, 0.002) + filt(nz(d), 1200, 6500) * ex(d, 0.04, 0.006) * 0.6
def s_charge():
    d = 1.26; t = T(d); u = np.clip(t / 1.2, 0, 1)
    w = svf(nz(d), 260 * (2800 / 260) ** (u ** 1.4), 2.2, 'bp') * u ** 1.8
    hum = harm(170 * (560 / 170) ** (u ** 1.8), [1, 0.4, 0.2]) * u ** 1.8
    trem = 1 + 0.22 * np.sin(2 * np.pi * np.cumsum(7 + 14 * u) / SR)
    return (nm(w) + nm(hum) * 0.28) * trem
def s_kick_miss():
    d = 0.26; return impact(140, 72, d, 0.04, (320, 200, 0.02, 0.3), (300, 1400, 0.02, 0.5), 0.2) + filt(nz(d), 700, 2600) * ex(d, 0.05, 0.01) * 0.25
def s_kick_ok():
    return reverb(impact(200, 72, 0.32, 0.06, (620, 340, 0.022, 0.6), (500, 4500, 0.016, 0.9)), 0.22, 0.16)
def s_kick_good():
    return reverb(mix((nm(impact(235, 62, 0.42, 0.085, (700, 360, 0.025, 0.6), (700, 7000, 0.018, 1.0))), 0, 1.0), (nm(whoosh(0.32, 650, 3400, 1.4, 0.3)), 0.01, 0.45)), 0.3, 0.16)
def s_kick_perfect():
    crack = filt(nz(0.07), 2500, 12000) * ex(0.07, 0.007, 0.0004)
    boom = impact(190, 52, 0.8, 0.17, (760, 380, 0.03, 0.5), (800, 9000, 0.02, 0.8), 0.35)
    t = T(1.1); ring = (np.sin(2 * np.pi * note(19) * t) + 0.6 * np.sin(2 * np.pi * note(26) * t) + 0.3 * np.sin(2 * np.pi * note(31) * t)) * ex(1.1, 0.26, 0.001)   # Mi6 Si6 Mi7
    x = mix((nm(crack), 0, 0.7), (nm(boom), 0, 1.0), (nm(ring), 0.004, 0.22), (nm(whoosh(0.4, 800, 5200, 1.3, 0.25)), 0.01, 0.35))
    return reverb(sat(x, 1.6), 0.9, 0.22)
def s_sp_force():
    boom = impact(165, 52, 1.0, 0.22, (500, 260, 0.04, 0.4), (300, 3000, 0.03, 0.5), 0.35)
    burst = filt(nz(0.9), 120, 5000) * ex(0.9, 0.12, 0.003)
    air = whoosh(0.9, 400, 3000, 1.0, 0.15, 1.2)
    return reverb(sat(mix((nm(boom), 0, 1.0), (nm(burst), 0, 0.6), (nm(air), 0.02, 0.45)), 1.8), 1.0, 0.25)
def s_sp_wind():
    d = 1.3; u = T(d) / d
    whistle = svf(nz(d), 500 * (2600 / 500) ** (np.sin(np.pi * u) ** 1.2), 9.0, 'bp') * swell(d, 0.4, 1.3)
    gust = svf(nz(d), gl(300, 1600, d), 1.2, 'bp') * swell(d, 0.3, 1.0)
    return reverb(mix((nm(whistle), 0, 0.7), (nm(gust), 0, 0.6), (nm(impact(210, 62, 0.35, 0.07, slap=(700, 5000, 0.014, 0.7))), 0, 0.9)), 0.7, 0.18)
def s_sp_fire():
    d = 1.3
    roar_ = svf(nz(d), gl(280, 1300, d, 0.5), 0.9, 'lp') * swell(d, 0.18, 1.0)
    crack = grains(d, 80, 1500, 7000, (0.002, 0.008), amp_tau=0.6)
    return reverb(sat(mix((nm(filt(roar_, 90, None)), 0, 0.9), (nm(crack), 0.03, 0.45), (nm(impact(215, 58, 0.4, 0.08)), 0, 0.9)), 1.4), 0.7, 0.18)
def s_sp_thunder():
    crack = filt(nz(0.25), 1500, 14000) * ex(0.25, 0.02, 0.0003)
    crack2 = grains(0.3, 14, 2000, 12000, (0.002, 0.01), density_tau=0.06)
    rumble = filt(nz(1.8), 55, 320) * ex(1.8, 0.45, 0.01) * (1 + 0.5 * np.sin(2 * np.pi * 9 * T(1.8)))
    boom = impact(135, 50, 1.2, 0.3, (420, 220, 0.05, 0.4), (250, 2500, 0.03, 0.5), 0.4)
    zap = tone(gl(3200, 400, 0.12, 0.6)) * ex(0.12, 0.03, 0.0005)
    return reverb(sat(mix((nm(crack), 0, 0.9), (nm(crack2), 0.01, 0.5), (nm(rumble), 0.02, 0.8), (nm(boom), 0.01, 0.9), (nm(zap), 0, 0.2)), 1.6), 1.3, 0.3)
def roar(d, f0, f1, formants, growl=28):
    t = T(d); u = t / d
    f = (f0 + (f1 - f0) * u) * (1 + 0.04 * np.sin(2 * np.pi * 5 * t)) * (1 + 0.03 * nm(filt(nz(d), None, 30)))
    src = harm(f, [1 / k ** 0.8 for k in range(1, 40)])
    src = src * (1 + 0.45 * np.sin(2 * np.pi * growl * t) + 0.35 * nm(filt(nz(d), None, 60)))   # tiếng rung gầm
    y = sum(w * nm(reso(src, c, q)) for c, q, w in formants) + 0.12 * nm(filt(nz(d), 600, 3500))
    return y * swell(d, 0.3, 0.8)
def s_sp_tiger():
    r = roar(1.2, 115, 78, ((450, 4, 1.0), (1000, 6, 0.6), (2500, 8, 0.25)), 32)
    return reverb(sat(mix((nm(r), 0.02, 1.0), (nm(impact(205, 58, 0.4, 0.08)), 0, 0.8)), 2.2), 0.8, 0.2)
def s_sp_dragon():
    r = roar(1.6, 86, 58, ((300, 3, 1.0), (750, 5, 0.6), (1900, 7, 0.2)), 22)
    sub = tone(gl(95, 55, 1.5, 0.6)) * swell(1.5, 0.25, 1.0)
    shim = svf(nz(1.5), gl(1500, 4500, 1.5), 5, 'bp') * swell(1.5, 0.6, 2.0)
    return reverb(sat(mix((nm(r), 0.03, 1.0), (nm(sub), 0, 0.3), (nm(shim), 0.1, 0.15), (nm(impact(195, 55, 0.5, 0.1)), 0, 0.8)), 2.0), 1.2, 0.28)
def s_sp_divine():
    b = nm(bell(880, 1.8, 1.0, 0.6)) + 0.6 * nm(bell(1318.51, 1.8, 1.0, 0.5))
    c = choir([220, 329.63, 440, 659.26], 1.7)
    return reverb(mix((nm(b), 0, 0.5), (nm(c), 0.02, 0.8), (nm(impact(185, 58, 0.4, 0.08, slap=(900, 5000, 0.012, 0.5))), 0, 0.7)), 1.6, 0.35)
def s_ball_land():
    d = 0.55; roll = filt(nz(d), 90, 800) * ex(d, 0.14, 0.01) * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * T(d)))
    return mix((nm(impact(160, 70, 0.25, 0.05, (400, 240, 0.02, 0.4), (400, 2500, 0.012, 0.5))), 0, 1.0), (nm(roll), 0.03, 0.45))

# ---------- nhóm TƯỜNG ----------
def s_crack_paper():
    d = 0.24; n = int(round(SR * d)); return filt(nz(d), 1800, 8000) * jag(n, 70) * swell(d, 0.25, 0.7)
def s_break_paper():
    d = 0.5; n = int(round(SR * d))
    x = svf(nz(d), gl(6500, 1600, d), 1.1, 'bp') * jag(n, 55) * swell(d, 0.15, 0.6) * (1 + 0.35 * np.sin(2 * np.pi * 31 * T(d)))
    return mix((nm(x), 0, 1.0), (nm(thud(150, 80, 0.12, 0.03, 500, 3000, 0.5)), 0, 0.45))
def s_crack_wood():
    cl = clickset([0, 0.016, 0.045, 0.08], 900, 8000, 0.004, [1, 0.6, 0.8, 0.4])
    knock = tone(gl(260, 150, 0.07, 0.5)) * ex(0.07, 0.018, 0.0005)
    return mix((nm(cl), 0, 0.7), (nm(reso(cl, 520, 6)), 0, 0.9), (nm(reso(cl, 1150, 8)), 0, 0.5), (nm(knock), 0, 0.6))
def s_break_wood():
    big = filt(nz(0.07), 600, 8000) * ex(0.07, 0.01, 0.0003)
    ts = np.sort(np.clip(rng.exponential(0.07, 16), 0, 0.3)); spl = clickset(ts, 1200, 9000, 0.004, rng.uniform(0.3, 0.9, 16))
    both = mix((nm(big), 0, 1.0), (nm(spl), 0.012, 0.6))
    return mix((both, 0, 0.8), (nm(reso(both, 420, 5)), 0, 0.9), (nm(reso(both, 980, 7)), 0, 0.5), (nm(impact(180, 75, 0.3, 0.07, (520, 300, 0.03, 0.5), (400, 2500, 0.02, 0.4))), 0, 0.9))
def s_crack_brick():
    return mix((nm(impact(135, 75, 0.22, 0.045, (380, 230, 0.02, 0.4), (400, 2200, 0.012, 0.5))), 0, 1.0), (nm(grains(0.4, 28, 500, 3500, (0.008, 0.025), density_tau=0.1, amp_tau=0.15)), 0.01, 0.6))
def s_break_brick():
    boom = impact(130, 56, 0.7, 0.16, (400, 220, 0.04, 0.4), (300, 2500, 0.03, 0.5), 0.35)
    rub = grains(1.0, 140, 300, 2800, (0.012, 0.04), density_tau=0.22, amp_tau=0.3)
    rum = filt(nz(0.9), 60, 260) * ex(0.9, 0.25, 0.01)
    crk = filt(nz(0.05), 600, 6000) * ex(0.05, 0.008, 0.0004)
    return reverb(sat(mix((nm(boom), 0, 1.0), (nm(rub), 0.02, 0.8), (nm(rum), 0, 0.5), (nm(crk), 0, 0.7)), 1.5), 0.6, 0.15)
def s_crack_glass():
    d = 0.3; y = np.zeros(int(round(SR * d))); L = int(SR * 0.04); a = np.arange(L)
    for tt in np.sort(rng.uniform(0, 0.2, 9)):
        k = int(SR * tt); y[k:k + L] += np.sin(2 * np.pi * rng.uniform(2600, 9500) * a / SR) * np.exp(-a / (SR * 0.006)) * rng.uniform(0.4, 1)
    return nm(y) + nm(filt(nz(d), 3000, 13000) * ex(d, 0.025, 0.0005)) * 0.35 + nm(filt(nz(d), 1200, 5000) * ex(d, 0.004, 0.0003)) * 0.4
def s_break_glass():
    d = 1.05; n = int(round(SR * d)); y = np.zeros(n)
    burst = filt(nz(0.08), 2000, 14000) * ex(0.08, 0.012, 0.0003)
    for _ in range(70):                                 # mảnh vỡ: nốt cao tắt nhanh, dày ở đầu
        tt = min(rng.exponential(0.09), 0.6); L = int(SR * rng.uniform(0.03, 0.16)); a = np.arange(L); k = int(SR * tt); m = min(L, n - k)
        y[k:k + m] += (np.sin(2 * np.pi * rng.uniform(2200, 11000) * a / SR + rng.uniform(0, 6.28)) * np.exp(-a / (L / 5)))[:m] * rng.uniform(0.15, 0.8) * np.exp(-tt / 0.35)
    for tt in rng.uniform(0.35, 0.9, 12):               # lanh canh rơi sau
        L = int(SR * 0.08); a = np.arange(L); k = int(SR * tt); m = min(L, n - k)
        y[k:k + m] += (np.sin(2 * np.pi * rng.uniform(3500, 9000) * a / SR) * np.exp(-a / (SR * 0.015)))[:m] * rng.uniform(0.08, 0.3)
    return reverb(mix((nm(burst), 0, 0.9), (nm(y), 0.004, 0.8), (nm(thud(190, 90, 0.15, 0.03, 800, 4000, 0.4)), 0, 0.4)), 0.5, 0.12, 9000)
def s_boss_phase():
    hit = impact(165, 62, 0.7, 0.16, (480, 250, 0.04, 0.4), (500, 4000, 0.02, 0.5), 0.35)
    t = T(0.8); clang = sum(a * np.sin(2 * np.pi * 230 * m * t) * np.exp(-t / tau) for m, a, tau in ((1, 1, 0.22), (2.32, 0.7, 0.18), (3.86, 0.5, 0.12), (5.3, 0.35, 0.09), (7.1, 0.2, 0.06)))
    crk = filt(nz(0.06), 800, 8000) * ex(0.06, 0.008, 0.0004)
    return reverb(sat(mix((nm(hit), 0, 1.0), (nm(clang), 0, 0.45), (nm(crk), 0, 0.7)), 1.6), 0.9, 0.25)
def s_boss_break():
    sub = tone(gl(120, 56, 1.7, 0.35)) * ex(1.7, 0.5, 0.002) + tone(gl(240, 112, 1.7, 0.35)) * ex(1.7, 0.3, 0.002) * 0.5
    burst = filt(nz(1.0), 80, 900) * ex(1.0, 0.25, 0.003)
    crk = filt(nz(0.09), 500, 9000) * ex(0.09, 0.012, 0.0004)
    rub = grains(1.7, 190, 250, 2600, (0.012, 0.05), density_tau=0.4, amp_tau=0.55)
    return reverb(sat(mix((nm(sub), 0, 0.9), (nm(burst), 0, 0.9), (nm(crk), 0, 0.8), (nm(rub), 0.03, 0.8)), 1.9), 1.8, 0.35)
def s_coin():                                           # Mi6, kèm quãng 5 và quãng 8
    d = 0.42; t = T(d); f = note(19); x = (np.sin(2 * np.pi * f * t) + 0.7 * np.sin(2 * np.pi * f * 1.5 * t) + 0.25 * np.sin(2 * np.pi * f * 2 * t)) * ex(d, 0.085, 0.0006)
    return nm(x) + nm(filt(nz(d), 4000, 12000) * ex(d, 0.004, 0.0003)) * 0.2

# ---------- nhóm PHÁT HIỆN, KẾT QUẢ, KHÁN GIẢ ----------
def s_rv_common():
    d = 0.2; return nm(tone(gl(520, 990, d, 0.6)) * ex(d, 0.03, 0.001)) + nm(filt(nz(d), 2000, 8000) * ex(d, 0.004, 0.0003)) * 0.25
def s_rv_uncommon(): return reverb(bell(note(19), 0.7, 0.8, 0.3), 0.4, 0.12)
def s_rv_rare(): return reverb(mix((nm(bell(note(19), 0.9, 0.9, 0.32)), 0, 1.0), (nm(bell(note(24), 0.8, 0.9, 0.3)), 0.12, 0.9)), 0.6, 0.16)
def s_rv_epic():
    return reverb(mix((nm(taiko(100, 0.5)), 0, 0.8), (nm(run([0, 3, 5, 7, 12], 0.055, 0.6)), 0.02, 0.6), (nm(fanfare([(0, 0.05, 0.3), (7, 0.32, 0.75)])), 0, 0.7)), 0.8, 0.2)
def s_rv_legend():
    f = fanfare([(0, 0.1, 0.26), (5, 0.34, 0.26), (7, 0.58, 0.3), (12, 0.86, 1.2), (7, 0.86, 1.2), (0, 0.86, 1.2)])
    r = run([0, 3, 5, 7, 10, 12, 15, 17, 19], 0.06, 0.7)
    return reverb(mix((nm(taiko(92, 0.6)), 0, 0.9), (nm(taiko(92, 0.6)), 0.84, 1.0), (nm(f), 0, 0.75), (nm(r), 0.9, 0.5), (nm(bell(note(24), 1.2, 1, 0.5)), 1.45, 0.35)), 1.2, 0.25)
def s_rv_mythic():
    hits = [0, 0.2, 0.37, 0.51, 0.62, 0.71]
    roll = mix(*[(nm(taiko(88, 0.5)), h, 0.45 + 0.09 * i) for i, h in enumerate(hits)])
    f = fanfare([(0, 0.85, 1.7), (7, 0.85, 1.7), (12, 0.85, 1.7), (-12, 0.85, 1.7)])
    r = run([0, 3, 5, 7, 10, 12, 15, 17, 19, 22, 24], 0.07, 0.8)
    c = choir([note(-12), note(-5), note(0), note(7)], 2.0)
    x = mix((nm(roll), 0, 0.8), (nm(taiko(78, 0.9, 1.3)), 0.84, 1.0), (nm(gong(110, 2.3)), 0.84, 0.5), (nm(c), 0.86, 0.6), (nm(f), 0, 0.55), (nm(r), 1.0, 0.45), (nm(bell(note(24), 1.3, 1, 0.6)), 1.85, 0.35))
    return fade(reverb(sat(x, 1.3), 1.2, 0.3)[:int(SR * 3.95)], 0.002, 0.4)   # màn Phát hiện tự đóng sau 4 giây
def s_count_tick():
    d = 0.035; return np.sin(2 * np.pi * 1400 * T(d)) * ex(d, 0.006, 0.0005)
def s_record(): return reverb(mix((nm(run([12, 15, 17, 19], 0.055, 0.5, 0.8)), 0, 0.8), (nm(bell(note(24), 0.8, 1, 0.3)), 0.22, 0.7)), 0.5, 0.15)
def s_first_break(): return reverb(bell(note(31), 0.5, 1.0, 0.22), 0.35, 0.12)       # Mi7: quãng 5 trên nốt La6 của tiếng kỷ lục
def s_gem(): return reverb(mix((fmbell(note(27), 0.5, 1.4, 2.0, 0.2), 0, 1.0), (fmbell(note(34), 0.5, 1.4, 1.6, 0.18), 0.08, 0.8)), 0.4, 0.15, 9000)   # Đô7, Sol7
VOW = [(750, 1200, 2700), (550, 1750, 2500), (450, 900, 2600)]
def yell(d, f0, vowel, breath=0.5):
    """Một giọng hò: nguồn có hài trộn với hơi (nhiễu) rồi qua 3 formant nguyên âm. Hơi càng nhiều càng giống đám đông ở xa."""
    t = T(d); u = t / d
    f = f0 * (1 + 0.22 * np.sin(np.pi * u)) * (1 + 0.012 * np.sin(2 * np.pi * 6 * t + rng.uniform(0, 6.28))) * (1 + 0.015 * nm(filt(nz(d), None, 12)))
    src = nm(harm(f, [1 / k ** 0.7 for k in range(1, 26)])) * (1 - breath) + nm(filt(nz(d), 200, 7000)) * breath
    return (nm(reso(src, vowel[0], 6)) + 0.6 * nm(reso(src, vowel[1], 8)) + 0.25 * nm(reso(src, vowel[2], 10))) * np.sin(np.pi * u) ** 0.5
def roarbed(d):
    """Tiếng ồ của đám đông: nhiễu qua formant chữ "a", dập dềnh chậm."""
    src = nz(d); y = nm(reso(src, 620, 1.6)) + 0.7 * nm(reso(src, 1150, 2.2)) + 0.3 * nm(reso(src, 2500, 3.0))
    return y * (0.75 + 0.25 * nm(filt(nz(d), None, 5)))
def applause(d, rate):
    n = int(round(SR * d)); y = np.zeros(n)
    for _ in range(int(d * rate)):
        tt = rng.uniform(0, d - 0.03); L = int(SR * rng.uniform(0.006, 0.014)); c = filt(rng.standard_normal(L), 900, 5000) * np.exp(-np.arange(L) / (L / 3))
        k = int(SR * tt); m = min(L, n - k); y[k:k + m] += c[:m] * rng.uniform(0.3, 1.0)
    return y
def crowd(d, nv, clap_rate):
    n = int(round(SR * d)); y = np.zeros(n)
    for _ in range(nv):
        dur = rng.uniform(0.45, min(1.3, d * 0.8)); st = rng.uniform(0, d - dur) * rng.uniform(0.2, 1.0)
        v = nm(yell(dur, rng.uniform(150, 340), VOW[rng.integers(0, 3)], rng.uniform(0.35, 0.7))) * rng.uniform(0.3, 1.0); k = int(SR * st); m = min(len(v), n - k); y[k:k + m] += v[:m]
    return mix((nm(y), 0, 0.6), (nm(roarbed(d) * swell(d, 0.2, 0.7)), 0, 0.8), (nm(applause(d, clap_rate) * swell(d, 0.3, 0.6)), 0, 0.3))
def s_cheer_short(): return filt(reverb(crowd(1.6, 26, 220), 0.9, 0.3, 4500), 180, 5200)
def s_cheer_big():
    c = crowd(3.2, 60, 300)
    wh = mix(*[(tone(gl(1700 + 200 * i, 2500 + 150 * i, 0.4, 0.5)) * swell(0.4, 0.3, 0.8), tt, 0.5) for i, tt in enumerate([0.5, 1.3, 1.9])])
    return filt(reverb(mix((nm(c), 0, 1.0), (nm(wh), 0, 0.07)), 1.1, 0.3, 4500), 180, 5200)

# ---------- nhóm GIAO DIỆN, LÊN ĐAI ----------
def s_ui_click():
    d = 0.03; return nm(filt(nz(d), 1200, 5200) * ex(d, 0.0035, 0.0003)) + nm(np.sin(2 * np.pi * 880 * T(d)) * ex(d, 0.006, 0.0005)) * 0.35
def s_ui_open(): return whoosh(0.15, 450, 2600, 1.5, 0.55, 1.2)
def s_ui_close(): return whoosh(0.12, 2200, 420, 1.5, 0.3, 1.2)
def s_upgrade():                                        # Mi5 La5 Mi6 đi lên rồi một cú chắc
    b = mix(*[(nm(harm(note(s), [1, 0.3, 0.1], 0.1) * ex(0.1, 0.035, 0.001)), i * 0.07, 1.0) for i, s in enumerate([7, 12, 19])])
    return reverb(mix((nm(b), 0, 0.8), (nm(whoosh(0.45, 500, 4200, 1.6, 0.75, 1.5)), 0, 0.35), (nm(impact(170, 78, 0.2, 0.04, (420, 260, 0.02, 0.4), (600, 3000, 0.012, 0.4))), 0.3, 0.6)), 0.4, 0.14)
def s_equip():
    return mix((nm(filt(nz(0.2), 700, 4200) * swell(0.2, 0.4, 1.3)), 0, 0.6), (nm(thud(230, 120, 0.08, 0.02, 500, 2500, 0.4)), 0.13, 0.9))
def s_deny():
    p = filt(harm(155, [1, 0, 0.33, 0, 0.2, 0, 0.14], 0.075), None, 1300) * swell(0.075, 0.2, 0.4)
    return mix((p, 0, 1.0), (p, 0.105, 0.9))
def s_coins():
    c = nm(s_coin()); out = []
    for tt in np.concatenate([[0.0], np.sort(rng.uniform(0.03, 0.8, 12))]):
        sp = 2 ** (float(rng.choice([-7, -4, -2, 0, 3, 5])) / 12); idx = (np.arange(int(len(c) / sp)) * sp).astype(int)   # La5 Đô6 Rê6 Mi6 Sol6 La6
        out.append((c[idx], float(tt), rng.uniform(0.4, 0.9)))
    return mix(*out)
def s_drumroll():
    ts = [0.0]; iv = 0.19
    while ts[-1] < 0.9: iv = max(0.05, iv * 0.86); ts.append(ts[-1] + iv)        # cú cuối rơi trước giây 1,0: lúc giữ nút Lên đai xong
    return mix(*[(nm(taiko(96, 0.35, 0.8)), t, 0.35 + 0.65 * (t / ts[-1]) ** 1.5) for t in ts])
def s_rebirth():
    f = fanfare([(-5, 0.2, 0.3), (0, 0.48, 0.3), (5, 0.76, 0.34), (12, 1.08, 1.6), (7, 1.08, 1.6), (0, 1.08, 1.6)])   # Mi4 La4 Rê5 rồi hợp âm La
    r = run([12, 15, 17, 19, 22, 24], 0.07, 0.8)
    return reverb(mix((nm(gong(110, 3.6)), 0, 0.7), (nm(taiko(80, 0.9, 1.3)), 0, 0.9), (nm(f), 0, 0.6), (nm(r), 1.15, 0.4)), 1.8, 0.3)
def s_tut_pop(): return mix((nm(s_rv_common()), 0, 0.6), (nm(pluck(note(7), 0.25, 0.7)), 0.02, 0.8))
def s_tut_done(): return reverb(run([12, 19], 0.08, 0.4, 0.8), 0.3, 0.12)

# ---------- nền: chim và chuông gió là tiếng rời, game phát ngẫu nhiên để không nghe ra vòng lặp ----------
def chirp(f0, f1, d): return tone(gl(f0, f1, d, 1.0)) * np.hanning(int(round(SR * d)))
def bird(kind):
    if kind == 0: parts = [(chirp(3000 + 120 * i, 4500 + 150 * i, 0.07), i * 0.11, 1.0 - 0.12 * i) for i in range(4)]
    elif kind == 1: parts = [(chirp(5200, 3300, 0.12), i * 0.2, 1.0 - 0.3 * i) for i in range(2)]
    else: parts = [(chirp(3900, 4500, 0.035), i * 0.055, 0.6 + 0.4 * np.sin(np.pi * i / 6)) for i in range(7)]
    return reverb(mix(*parts), 0.5, 0.25, 8000)
def s_bird_a(): return bird(0)
def s_bird_b(): return bird(1)
def s_bird_c(): return bird(2)
def s_chime(): return reverb(bell(note(24), 1.2, 0.6, 0.5), 0.9, 0.4)

# ---------- tiếng lặp (nối đầu đuôi liền mạch) ----------
def band(lo, hi, o=2): return lambda f: 1 / np.sqrt(1 + (lo / f) ** (2 * o)) / np.sqrt(1 + (f / hi) ** (2 * o))
def pnoise(d, shape):
    n = int(round(SR * d)); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1e-6)
    X = shape(f) * np.exp(1j * rng.uniform(0, 2 * np.pi, len(f))); X[0] = 0; return np.fft.irfft(X, n)
def lfo(d, cycles, depth, ph=None):
    return 1 + depth * np.sin(2 * np.pi * cycles * T(d) / d + (rng.uniform(0, 6.28) if ph is None else ph))
def wrap_add(y, x, t0, g=1.0):
    n = len(y); idx = (int(SR * t0) % n + np.arange(len(x))) % n; np.add.at(y, idx, np.asarray(x) * g)
def s_loop_ballwind():
    d = 2.0; return (nm(pnoise(d, band(260, 2600))) + 0.5 * nm(pnoise(d, band(900, 5000)))) * lfo(d, 2, 0.14) * lfo(d, 5, 0.07)
def s_loop_crowd():
    d = 6.0; y = nm(pnoise(d, lambda f: band(220, 1500)(f) / f ** 0.3) * lfo(d, 3, 0.18) * lfo(d, 7, 0.1))
    for _ in range(14): wrap_add(y, nm(yell(rng.uniform(0.3, 0.7), rng.uniform(140, 300), VOW[rng.integers(0, 3)], 0.6)), rng.uniform(0, d), rng.uniform(0.04, 0.12))
    return y
def s_loop_village():                                   # chỉ còn gió và lá; chim, chuông gió phát rời
    d = 12.0
    y = nm(pnoise(d, lambda f: band(110, 700)(f) / f ** 0.5) * lfo(d, 2, 0.3) * lfo(d, 3, 0.2)) * 0.8
    return y + nm(pnoise(d, band(2500, 8000)) * lfo(d, 2, 0.45, 1.0) * lfo(d, 5, 0.25)) * 0.12

# ---------- danh sách: (tên, hàm, độ to đích dB, gói, nhóm hiển thị, độ lệch cao độ ngẫu nhiên, tên hiển thị, lúc dùng) ----------
S, A, B, C, D, E, F, G = -7.5, -9.5, -11.5, -14.0, -16.5, -19.5, -22.0, -25.0
REG = [
 ('rel_tick', s_rel_tick, F, 'kick', 'Sút', 0.0, 'Thả nút', 'Lúc thả nút SÚT; nhịp Trượt phát chậm 0,8, Ổn 1,0, Tốt 1,2'),
 ('rel_perfect', s_rel_perfect, D, 'kick', 'Sút', 0.0, 'Thả nút trúng Perfect', 'Lúc thả nút đúng ô Perfect'),
 ('step', s_step, F, 'kick', 'Sút', 0.06, 'Bước chân', 'Mỗi bước lúc chạy đà'),
 ('charge', s_charge, E, 'kick', 'Sút', 0.0, 'Tụ lực', 'Từ lúc thả nút tới lúc chạm bóng: dài đúng 1,2 giây, đỉnh rơi vào lúc chạm, cắt khi chạm'),
 ('kick_miss', s_kick_miss, C, 'kick', 'Sút', 0.05, 'Sút: Trượt', 'Chạm bóng, nhịp Trượt'),
 ('kick_ok', s_kick_ok, B, 'kick', 'Sút', 0.05, 'Sút: Ổn', 'Chạm bóng, nhịp Ổn'),
 ('kick_good', s_kick_good, A, 'kick', 'Sút', 0.04, 'Sút: Tốt', 'Chạm bóng, nhịp Tốt'),
 ('kick_perfect', s_kick_perfect, S, 'kick', 'Sút', 0.0, 'Sút: Perfect', 'Chạm bóng, đúng lúc đứng hình'),
 ('ball_land', s_ball_land, D, 'kick', 'Sút', 0.06, 'Bóng chạm đất', 'Bóng hết đà giữa hai tường'),
 ('sp_force', s_sp_force, S, 'kick', 'Tuyệt chiêu', 0.03, 'Kình Lực', 'Chạm bóng khi chưa đeo Khí'),
 ('sp_wind', s_sp_wind, S, 'kick', 'Tuyệt chiêu', 0.03, 'Cuồng Phong Cước', 'Khí Gió'),
 ('sp_fire', s_sp_fire, S, 'kick', 'Tuyệt chiêu', 0.03, 'Hỏa Diệm Cước', 'Khí Lửa'),
 ('sp_thunder', s_sp_thunder, S, 'kick', 'Tuyệt chiêu', 0.03, 'Lôi Đình Cước', 'Khí Sấm'),
 ('sp_tiger', s_sp_tiger, S, 'kick', 'Tuyệt chiêu', 0.03, 'Mãnh Hổ Cước', 'Khí Hổ'),
 ('sp_dragon', s_sp_dragon, S, 'kick', 'Tuyệt chiêu', 0.03, 'Thăng Long Cước', 'Khí Rồng'),
 ('sp_divine', s_sp_divine, S, 'kick', 'Tuyệt chiêu', 0.0, 'Thiên Thần Cước', 'Khí Thần'),
 ('crack_paper', s_crack_paper, C, 'wall', 'Tường', 0.06, 'Giấy: rách', 'Tường Giấy bị nứt'),
 ('break_paper', s_break_paper, B, 'wall', 'Tường', 0.06, 'Giấy: xé toạc', 'Tường Giấy vỡ'),
 ('crack_wood', s_crack_wood, C, 'wall', 'Tường', 0.06, 'Gỗ: rắc', 'Tường Gỗ bị nứt'),
 ('break_wood', s_break_wood, B, 'wall', 'Tường', 0.06, 'Gỗ: gãy vỡ', 'Tường Gỗ vỡ'),
 ('crack_brick', s_crack_brick, C, 'wall', 'Tường', 0.06, 'Gạch: rạn', 'Tường Gạch bị nứt'),
 ('break_brick', s_break_brick, A, 'wall', 'Tường', 0.05, 'Gạch: đổ sập', 'Tường Gạch vỡ'),
 ('crack_glass', s_crack_glass, C, 'wall', 'Tường', 0.06, 'Kính: rạn', 'Tường Kính bị nứt'),
 ('break_glass', s_break_glass, B, 'wall', 'Tường', 0.05, 'Kính: vỡ tan', 'Tường Kính vỡ'),
 ('boss_phase', s_boss_phase, A, 'wall', 'Tường', 0.03, 'Trùm: qua mốc máu', 'Trùm nứt qua mốc 66% và 33%'),
 ('boss_break', s_boss_break, S, 'wall', 'Tường', 0.0, 'Trùm: vỡ', 'Cú hạ trùm, lúc quay chậm'),
 ('coin', s_coin, -15.0, 'wall', 'Tường', 0.0, 'Tiền nảy', 'Mỗi tường vỡ; trong một cú, tường sau cao hơn tường trước một nốt (8 nốt)'),
 ('rv_common', s_rv_common, E, 'reveal', 'Phát hiện cầu thủ', 0.0, 'Thường', 'Màn Phát hiện'),
 ('rv_uncommon', s_rv_uncommon, D, 'reveal', 'Phát hiện cầu thủ', 0.0, 'Khá', 'Màn Phát hiện'),
 ('rv_rare', s_rv_rare, C, 'reveal', 'Phát hiện cầu thủ', 0.0, 'Hiếm', 'Màn Phát hiện'),
 ('rv_epic', s_rv_epic, B, 'reveal', 'Phát hiện cầu thủ', 0.0, 'Sử thi', 'Màn Phát hiện'),
 ('rv_legend', s_rv_legend, A, 'reveal', 'Phát hiện cầu thủ', 0.0, 'Huyền thoại', 'Màn Phát hiện'),
 ('rv_mythic', s_rv_mythic, S, 'reveal', 'Phát hiện cầu thủ', 0.0, 'Thần thoại', 'Màn Phát hiện'),
 ('count_tick', s_count_tick, G, 'reveal', 'Thẻ kết quả', 0.0, 'Số chạy', 'Phát lặp lúc số trên thẻ kết quả chạy'),
 ('record', s_record, C, 'reveal', 'Thẻ kết quả', 0.0, 'Kỷ lục mới', 'Thẻ kết quả'),
 ('first_break', s_first_break, D, 'reveal', 'Thẻ kết quả', 0.0, 'Phá tường lần đầu', 'Thẻ kết quả, sau tiếng kỷ lục 0,35 giây nếu có cả hai'),
 ('gem', s_gem, D, 'reveal', 'Thẻ kết quả', 0.0, 'Nhận Ngọc', 'Mỗi lần được Ngọc'),
 ('cheer_short', s_cheer_short, C, 'reveal', 'Khán giả', 0.03, 'Reo', 'Cú Perfect, Tuyệt chiêu; chậm 0,15 giây sau lúc chạm bóng'),
 ('cheer_big', s_cheer_big, B, 'reveal', 'Khán giả', 0.03, 'Reo lớn', 'Hạ trùm, Lên đai'),
 ('ui_click', s_ui_click, G, 'ui', 'Giao diện', 0.03, 'Bấm nút', 'Mọi nút'),
 ('ui_open', s_ui_open, F, 'ui', 'Giao diện', 0.03, 'Mở bảng', 'Mọi bảng'),
 ('ui_close', s_ui_close, F, 'ui', 'Giao diện', 0.03, 'Đóng bảng', 'Mọi bảng'),
 ('upgrade', s_upgrade, C, 'ui', 'Giao diện', 0.0, 'Nâng cấp', 'Mua cấp ở Võ đường'),
 ('equip', s_equip, D, 'ui', 'Giao diện', 0.04, 'Mặc đồ', 'Mua hoặc đổi giày, bóng, Khí'),
 ('deny', s_deny, D, 'ui', 'Giao diện', 0.0, 'Không đủ tiền', 'Bấm mua khi thiếu tiền'),
 ('coins', s_coins, D, 'ui', 'Giao diện', 0.0, 'Xu đổ', 'Thẻ chào trở lại, bán cầu thủ'),
 ('tut_pop', s_tut_pop, E, 'ui', 'Giao diện', 0.0, 'Lời HLV hiện', 'Bong bóng hướng dẫn'),
 ('tut_done', s_tut_done, D, 'ui', 'Giao diện', 0.0, 'Xong một bước', 'Hướng dẫn'),
 ('drumroll', s_drumroll, C, 'ui', 'Lên đai', 0.0, 'Trống dồn', 'Lúc giữ nút Lên đai 1 giây; tiếng cồng vào ở giây 1,0, đè lên đuôi trống'),
 ('rebirth', s_rebirth, S, 'ui', 'Lên đai', 0.0, 'Cồng và kèn', 'Lên đai xong'),
 ('bird_a', s_bird_a, G, 'ui', 'Nền làng võ', 0.08, 'Chim 1', 'Ngẫu nhiên mỗi 6 tới 18 giây'),
 ('bird_b', s_bird_b, G, 'ui', 'Nền làng võ', 0.08, 'Chim 2', 'Ngẫu nhiên mỗi 6 tới 18 giây'),
 ('bird_c', s_bird_c, G, 'ui', 'Nền làng võ', 0.08, 'Chim 3', 'Ngẫu nhiên mỗi 6 tới 18 giây'),
 ('chime', s_chime, F, 'ui', 'Nền làng võ', 0.0, 'Chuông gió', 'Ngẫu nhiên mỗi 10 tới 25 giây, 1 tới 3 nốt ngũ cung'),
]
LOOPS = [
 ('loop_ballwind', s_loop_ballwind, -17.0, 'Sút', 'Gió (lặp)', 'Lúc giữ nút: nhỏ, cao dần. Lúc bóng bay: cao độ và âm lượng theo tốc độ'),
 ('loop_crowd', s_loop_crowd, -27.0, 'Khán giả', 'Rì rầm (lặp)', 'Khi đứng gần khán đài'),
 ('loop_village', s_loop_village, -27.0, 'Nền làng võ', 'Gió làng (lặp)', 'Nền, luôn phát'),
]
PACK_NAME = {'kick': 'pack_kick', 'wall': 'pack_wall', 'reveal': 'pack_reveal', 'ui': 'pack_ui'}
CATS = ['Sút', 'Tuyệt chiêu', 'Tường', 'Phát hiện cầu thủ', 'Thẻ kết quả', 'Khán giả', 'Giao diện', 'Lên đai', 'Nền làng võ']
GAP = 0.15

def save(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def main(out):
    os.makedirs(os.path.join(out, 'sfx'), exist_ok=True)
    man = {'sampleRate': SR, 'gap': GAP, 'cats': CATS, 'coinSteps': COIN_STEPS, 'chimeSteps': CHIME_STEPS, 'sounds': {}, 'loops': {}, 'packs': {}}
    packs = {k: [] for k in PACK_NAME}; pos = {k: 0.0 for k in PACK_NAME}
    for name, fn, target, grp, cat, pv, label, when in REG:
        x0 = fade(filt(np.asarray(fn(), dtype=float), 38, 17000), 0.002, 0.05 if name == 'charge' else 0.02)
        x = norm(x0); L = lkf(x); thr = 1.0
        for t in (0.8, 0.65, 0.5):                       # file ở mức đỉnh vẫn chưa đủ to so với bậc đã định: ép đỉnh, tối đa 6 dB
            if target - L <= 0.3: break
            x = norm(limit(x0, t)); L = lkf(x); thr = t
        while len(x) > SR * 0.05 and np.max(np.abs(x[-int(SR * 0.02):])) < 2e-4: x = x[:-int(SR * 0.02)]   # cắt đuôi im lặng
        x = fade(x, 0.001, 0.01); d = len(x) / SR; vol = round(min(1.0, 10 ** ((target - L) / 20)), 2)
        save(os.path.join(out, 'sfx', name + '.wav'), x)
        man['sounds'][name] = {'pack': PACK_NAME[grp], 'start': round(pos[grp], 6), 'end': round(pos[grp] + d, 6), 'dur': round(d, 6), 'vol': vol,
                               'pitchVar': pv, 'cat': cat, 'label': label, 'when': when, 'target': target, 'lkf': round(L, 1)}
        packs[grp] += [x, np.zeros(int(SR * GAP))]; pos[grp] += d + int(SR * GAP) / SR
        print(f'{name:14s} {d:5.2f}s  lkf {L:6.1f}  đích {target:6.1f}  vol {vol:4.2f}' + (f'  ép đỉnh {thr}' if thr < 1 else '') + (f'  THIẾU {target - L:.1f} dB' if target - L > 0.3 else ''))
    for grp, parts in packs.items():
        y = np.concatenate(parts); save(os.path.join(out, PACK_NAME[grp] + '.wav'), y); man['packs'][PACK_NAME[grp]] = {'dur': round(len(y) / SR, 3)}
    for name, fn, target, cat, label, when in LOOPS:
        x = norm(pfilt(np.asarray(fn(), dtype=float), 38, 17000), 0.8); L = lkf(np.concatenate([x, x[:int(SR * 0.2)]])); vol = round(min(1.0, 10 ** ((target - L) / 20)), 2)
        save(os.path.join(out, name + '.wav'), x); save(os.path.join(out, 'sfx', name + '.wav'), x)
        man['loops'][name] = {'dur': round(len(x) / SR, 6), 'vol': vol, 'cat': cat, 'label': label, 'when': when, 'target': target, 'lkf': round(L, 1)}
        print(f'{name:14s} {len(x) / SR:5.2f}s  lkf {L:6.1f}  đích {target:6.1f}  vol {vol:4.2f}  (lặp)')
    json.dump(man, open(os.path.join(out, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out')
