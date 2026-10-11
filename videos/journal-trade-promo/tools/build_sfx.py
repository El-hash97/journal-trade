"""Synthesize the promo's SFX bus (royalty-free, generated) -> assets/sfx-bus.wav.

Every cue time is in video seconds and mirrors the GSAP timelines in
compositions/sNN-*.html (scene start + local tween time). Deterministic: fixed seeds.
Run: python tools/build_sfx.py
"""
import wave
from pathlib import Path

import numpy as np

SR = 48000
DUR = 45.0
OUT = Path(__file__).resolve().parent.parent / "assets" / "sfx-bus.wav"
rng = np.random.default_rng(7)


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def biquad_bp(x, f0, q):
    """Band-pass with per-sample centre frequency (f0 may be an array)."""
    f0 = np.broadcast_to(np.asarray(f0, dtype=float), x.shape)
    w = 2 * np.pi * np.minimum(f0, SR * 0.45) / SR
    alpha = np.sin(w) / (2 * q)
    a0 = 1 + alpha
    b0, b2 = alpha / a0, -alpha / a0
    a1, a2 = -2 * np.cos(w) / a0, (1 - alpha) / a0
    y = np.zeros_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        yi = b0[i] * x[i] + b2[i] * x2 - a1[i] * y1 - a2[i] * y2
        x2, x1, y2, y1 = x1, x[i], y1, yi
        y[i] = yi
    return y


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


# ---------- instruments ----------
def whoosh(sec=0.45, lo=300, hi=4000, reverse=False):
    n = int(sec * SR)
    t = np.linspace(0, 1, n)
    shape = t ** 2.2 * (1 - np.clip((t - 0.92) / 0.08, 0, 1)) if reverse else np.sin(np.pi * t) ** 1.6
    sweep = lo * (hi / lo) ** t
    return norm(biquad_bp(rng.standard_normal(n), sweep, 1.4) * shape)


def click(freq=3200, sec=0.03):
    t = t_axis(sec)
    body = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.004)
    noise = rng.standard_normal(len(t)) * np.exp(-t / 0.0015)
    return norm(body + 0.6 * noise)


def key(freq):
    t = t_axis(0.05)
    tick = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.003)
    thock = np.sin(2 * np.pi * 170 * t) * np.exp(-t / 0.012)
    noise = rng.standard_normal(len(t)) * np.exp(-t / 0.002)
    return norm(0.6 * tick + 0.5 * thock + 0.5 * noise)


def pop(f_hi=950, f_lo=320, sec=0.09):
    t = t_axis(sec)
    f = f_lo + (f_hi - f_lo) * np.exp(-t / 0.018)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.03))


def blip(freq=1400, sec=0.12):
    t = t_axis(sec)
    s = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    return norm(s * np.exp(-t / 0.035) * np.clip(t / 0.003, 0, 1))


def ding(freq=1320, sec=0.9):
    t = t_axis(sec)
    s = sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t / d)
            for m, a, d in [(1, 1, 0.35), (2.76, 0.35, 0.18), (5.4, 0.15, 0.08)])
    return norm(s * np.clip(t / 0.002, 0, 1))


def impact(sec=1.4, big=True):
    t = t_axis(sec)
    f = 34 + 70 * np.exp(-t / 0.08)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.45 if big else 0.2))
    crack = lowpass(rng.standard_normal(len(t)), 2500) * np.exp(-t / 0.05)
    return norm(np.tanh(1.8 * (sub + 0.9 * norm(crack))))


def riser(sec=1.0, lo=250, hi=7000):
    n = int(sec * SR)
    t = np.linspace(0, 1, n)
    noise = biquad_bp(rng.standard_normal(n), lo * (hi / lo) ** (t ** 1.3), 2.0)
    tone = np.sign(np.sin(2 * np.pi * np.cumsum(140 * (8 ** t)) / SR)) * 0.25
    return norm((norm(noise) + lowpass(tone, 3000)) * t ** 2.4)


def glitch(sec=0.32):
    out = []
    for i in range(int(sec / 0.02)):
        t = t_axis(0.02)
        f = [180, 1200, 420, 2600, 90, 760][i % 6]
        sq = np.sign(np.sin(2 * np.pi * f * t))
        out.append(np.round(sq * 4) / 4 * (0.4 if i % 3 == 2 else 1.0))
    return norm(np.concatenate(out))


def buzz(sec=0.2):
    t = t_axis(sec)
    s = np.sign(np.sin(2 * np.pi * 110 * t)) + np.sign(np.sin(2 * np.pi * 117 * t))
    return norm(lowpass(s, 1800) * np.clip((sec - t) / 0.03, 0, 1) * np.clip(t / 0.004, 0, 1))


def shimmer(sec=1.2, n=26, seed=3):
    r = np.random.default_rng(seed)
    out = np.zeros(int(sec * SR))
    for _ in range(n):
        st = int(r.uniform(0, sec * 0.6) * SR)
        b = ding(r.uniform(2400, 6400), 0.5) * r.uniform(0.3, 1)
        end = min(len(out), st + len(b))
        out[st:end] += b[: end - st]
    return norm(out)


def boom(sec=1.6):
    t = t_axis(sec)
    s = np.sin(2 * np.pi * np.cumsum(48 + 30 * np.exp(-t / 0.1)) / SR) * np.exp(-t / 0.5)
    s[: int(0.02 * SR)] += 0.4 * click(900, 0.02)
    return norm(s)


def swell(sec=1.8):
    n = int(sec * SR)
    t = np.linspace(0, 1, n)
    return norm(lowpass(rng.standard_normal(n), 900) * np.sin(np.pi * t) ** 2)


# ---------- cue sheet (video seconds, gain dB, pan -1..1) ----------
cues = []


def cue(at, snd, db=0.0, pan=0.0):
    cues.append((at, snd, db, pan))


# 01 hook (0-3)
cue(0.05, boom(), -4)
for t in (0.5, 1.0, 1.5, 2.0):
    cue(t, click(1800, 0.03), -20)
cue(0.35, whoosh(0.5, 400, 2500), -18)
cue(1.8, whoosh(0.55, 600, 5000), -14, 0.2)
cue(2.35, riser(0.65, 300, 5000), -12)
# 02 chaos (3-7)
cue(3.0, impact(0.6, big=False), -8)
for i in range(8):
    cue(3.05 + i * 0.3, whoosh(0.32, 500 + i * 60, 3500 + (i % 3) * 900), -14, [-0.5, 0.5, 0, 0.5, -0.5, 0.3, -0.3, 0][i])
for t in (4.3, 5.6):
    cue(t, impact(0.35, big=False), -9)
cue(6.15, glitch(0.32), -14)
cue(6.6, riser(0.4, 400, 4000), -14)
# 03 pain (7-10)
cue(7.0, impact(0.8), -7)
for i in range(22):
    cue(7.05 + 1.5 * (1 - (1 - i / 22) ** 0.5), click(2600, 0.02), -22, 0.15)
for i, t in enumerate((7.8, 8.1, 8.4, 8.7)):
    cue(t, whoosh(0.3, 300, 1800), -18, -0.3 + i * 0.2)
for t in (8.0, 8.3, 8.6):
    cue(t, buzz(0.16), -17)
cue(8.9, riser(1.1, 200, 8000), -6)
# 04 turn (10-12) — lands on the music drop
cue(10.0, impact(1.6), -2)
cue(10.22, impact(0.5, big=False), -9)
cue(11.35, whoosh(0.6, 200, 3000, reverse=True), -11)
cue(11.62, pop(1100, 400), -10)
# 05 sync (12-16)
cue(12.0, pop(800, 260, 0.12), -9)
for i in range(3):
    cue(12.25 + i * 0.12, whoosh(0.25, 800, 4000), -18, -0.6)
cue(12.6, whoosh(0.45, 300, 2500), -16)
for i in range(6):
    cue(13.25 + i * 0.3, blip(1300 + (i % 3) * 220), -14, 0.5)
cue(15.2, ding(1760, 0.8), -16, 0.4)
# 06 dashboard (16-20)
cue(16.08, whoosh(0.5, 400, 3500), -13)
for i in range(3):
    cue(16.4 + i * 0.18, click(2400, 0.025), -14, 0.6)
for i in range(16):
    cue(16.6 + 1.8 * (1 - (1 - i / 16) ** 0.5), click(3000, 0.015), -24, 0.5)
cue(16.35, riser(2.3, 300, 2500), -24, -0.3)
cue(18.5, ding(1980, 0.9), -14, 0.5)
# 07 calendar (20-24)
cue(20.0, whoosh(0.45, 500, 4500), -13)
for i in range(9):
    cue(20.3 + i * 0.09, pop(700 + i * 70, 250 + i * 20, 0.07), -16, -0.2 + 0.08 * i)
cue(21.95, whoosh(0.85, 200, 2200), -12)
cue(22.55, pop(1200, 420), -10, 0.3)
# 08 journal (24-28)
cue(24.0, whoosh(0.5, 400, 3500), -13, -0.3)
for i in range(24):
    cue(24.45 + i * 0.07, key(2600 + (i * 373) % 1400), -15 - (i % 3), -0.2)
cue(25.6, whoosh(0.3, 900, 4500), -17, 0.4)
cue(25.85, click(2000, 0.03), -14, 0.4)
for i in range(4):
    cue(26.1 + i * 0.12, pop(900 + i * 120, 350, 0.08), -13, -0.3)
cue(26.6, whoosh(0.4, 500, 3000), -15, 0.5)
# 09 playbook (28-32)
cue(28.0, whoosh(0.5, 400, 3500), -13)
for i in range(4):
    cue(28.75 + i * 0.3, ding(1320 * (1.12 ** i), 0.6), -15, 0.4)
cue(29.95, buzz(0.2), -12, 0.4)
cue(30.2, whoosh(0.5, 300, 2500), -15, -0.4)
cue(30.4, whoosh(0.5, 250, 1800), -17, -0.4)
cue(30.9, click(1500, 0.03), -14, 0.4)
# 10 analytics (32-36)
cue(32.0, whoosh(0.5, 400, 3500), -13)
for i in range(4):
    cue(32.2 + i * 0.14, click(2200 + i * 200, 0.025), -14, [-0.5, 0.5, -0.5, 0.5][i])
cue(32.6, whoosh(0.6, 300, 2000), -16, -0.4)
cue(32.75, whoosh(0.7, 500, 3000), -16, 0.5)
for i in range(12):
    cue(33.0 + i * 0.1, blip(1800 + (i % 4) * 160, 0.06), -21, -0.4)
for i in range(6):
    cue(33.3 + i * 0.13, click(2800, 0.02), -18, 0.4)
# 11 payoff (36-40)
cue(36.0, swell(1.6), -10)
cue(36.0, whoosh(0.9, 150, 2500), -12)
cue(36.65, impact(0.4, big=False), -10)
cue(36.82, impact(0.4, big=False), -10)
cue(37.3, shimmer(1.0, 14, 5), -18, 0.2)
cue(38.0, swell(1.8), -13)
cue(39.0, riser(1.0, 250, 7000), -7)
# 12 outro (40-45)
cue(40.0, impact(1.8), -3)
cue(40.05, whoosh(0.6, 200, 2000), -14)
for i in range(5):
    cue(40.45 + i * 0.1, pop(700 + i * 160, 300 + i * 40, 0.08), -12, -0.4 + i * 0.2)
cue(41.0, whoosh(0.45, 600, 6000), -12, 0.4)
cue(41.38, shimmer(1.6, 30, 9), -10, 0.3)
cue(41.45, whoosh(0.5, 400, 3000), -15, -0.2)
cue(42.1, ding(990, 2.0), -12)
cue(42.1, ding(1485, 2.0), -16)


def main():
    n = int(DUR * SR)
    bus = np.zeros((n, 2))
    for at, snd, db, pan in cues:
        st = int(at * SR)
        g = 10 ** (db / 20)
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        end = min(n, st + len(snd))
        seg = snd[: end - st] * g
        bus[st:end, 0] += seg * l * 1.414
        bus[st:end, 1] += seg * r * 1.414
    # small room: FFT convolution with a decaying-noise impulse response
    ir_t = t_axis(0.9)
    ir = np.random.default_rng(11).standard_normal(len(ir_t)) * np.exp(-ir_t / 0.22)
    ir /= np.sqrt(np.sum(ir ** 2))
    size = 1 << int(np.ceil(np.log2(n + len(ir))))
    IR = np.fft.rfft(ir, size)
    for ch in range(2):
        wet = np.fft.irfft(np.fft.rfft(bus[:, ch], size) * IR, size)[:n]
        bus[:, ch] = bus[:, ch] + 0.22 * wet
    bus = np.tanh(bus / max(np.max(np.abs(bus)), 1e-9) * 1.2) * 0.7  # soft limit, peak ~-3 dBFS
    pcm = (bus * 32767).astype("<i2")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"wrote {OUT} ({len(cues)} cues, {DUR}s)")


if __name__ == "__main__":
    main()
