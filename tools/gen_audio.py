"""Procedurally synthesize all game SFX and ambience loops as 16-bit WAVs."""
import math
import os
import sys

import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "sfx")


# ---------------------------------------------------------------- helpers

def write_wav(name, data, loop=False):
    os.makedirs(OUT, exist_ok=True)
    data = np.clip(data, -1.0, 1.0)
    pcm = (data * 32000).astype(np.int16)
    import wave
    path = os.path.join(OUT, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def env_ad(n, a=0.01, d=0.3, curve=3.0):
    """Attack-decay envelope of length n samples."""
    e = np.ones(n)
    na = max(1, int(a * SR))
    nd = max(1, int(d * SR))
    e[:na] = np.linspace(0, 1, na)
    tail = min(n - na, nd)
    if tail > 0:
        e[na:na + tail] = np.linspace(1, 0, tail) ** curve
        if na + tail < n:
            e[na + tail:] = 0
    return e


def noise(n, seed=None):
    rng = np.random.default_rng(seed)
    return rng.standard_normal(n)


def lowpass(x, cutoff, sr=SR):
    """One-pole lowpass."""
    a = math.exp(-2 * math.pi * cutoff / sr)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def lowpass_fast(x, cutoff, sr=SR):
    """Vectorized approximation via FFT brickwall (good enough for SFX)."""
    n = len(x)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    X *= 1.0 / (1.0 + (freqs / max(cutoff, 1.0)) ** 2)
    return np.fft.irfft(X, n)


def highpass_fast(x, cutoff, sr=SR):
    n = len(x)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    g = (freqs / max(cutoff, 1.0)) ** 2 / (1.0 + (freqs / max(cutoff, 1.0)) ** 2)
    X *= g
    return np.fft.irfft(X, n)


def bandpass(x, lo, hi, sr=SR):
    return highpass_fast(lowpass_fast(x, hi, sr), lo, sr)


def sine(freq, dur, phase=0.0):
    return np.sin(2 * np.pi * freq * t_axis(dur) + phase)


def sweep_sine(f0, f1, dur, curve=1.0):
    t = t_axis(dur)
    f = f0 + (f1 - f0) * (t / dur) ** curve
    phase = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(phase)


def saw(freq, dur):
    t = t_axis(dur)
    return 2 * ((freq * t) % 1.0) - 1


def fit(x, n):
    """Pad (or truncate) x to exactly n samples."""
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros(n - len(x))])


def normalize(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return x * (peak / m)


def loopify(x, fade=0.35):
    """Crossfade tail into head for a seamless loop."""
    n = len(x)
    nf = int(fade * SR)
    nf = min(nf, n // 2)
    head = x[:nf].copy()
    tail = x[-nf:].copy()
    ramp = np.linspace(0, 1, nf)
    x[:nf] = head * ramp + tail * (1 - ramp)
    return x[:-nf]


# ---------------------------------------------------------------- ambience

def gen_ocean(dur=8.0):
    n = int(dur * SR)
    base = noise(n, 1)
    base = lowpass_fast(base, 900)
    # swell: slow amplitude modulation of two bands
    t = np.arange(n) / SR
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * t / dur * 2 - 1.2) ** 2
    swell2 = 0.6 + 0.4 * np.sin(2 * np.pi * t / dur * 3 + 0.4)
    hi = bandpass(noise(n, 2), 1400, 5200) * swell2 * 0.5
    x = base * swell + hi * 0.35
    # gentle wave "washing" peaks
    peak_env = 0.5 + 0.5 * np.sin(2 * np.pi * t / dur * 2 - 1.2)
    x *= 0.6 + 0.5 * peak_env
    return normalize(loopify(x), 0.7)


def gen_wind(dur=7.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = lowpass_fast(noise(n, 3), 700)
    gust = 0.4 + 0.6 * np.sin(2 * np.pi * t / dur * 2) ** 2
    whistle = bandpass(noise(n, 4), 800, 2400) * (0.3 + 0.7 * np.sin(2 * np.pi * t / dur * 3) ** 2)
    x = x * gust + whistle * 0.35
    return normalize(loopify(x), 0.65)


def gen_rain(dur=6.0):
    n = int(dur * SR)
    drops = noise(n, 5)
    drops = highpass_fast(drops, 1100)
    body = lowpass_fast(noise(n, 6), 2600) * 0.5
    x = drops * 0.7 + body
    # droplet ticks
    rng = np.random.default_rng(9)
    for _ in range(int(dur * 40)):
        i = rng.integers(0, n - 400)
        tick = env_ad(300, 0.001, 0.03, 5) * noise(300, int(rng.integers(0, 1e6))) * 0.5
        x[i:i + 300] += highpass_fast(tick, 2000)
    return normalize(loopify(x), 0.6)


def gen_underwater(dur=7.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    rumble = lowpass_fast(noise(n, 7), 180) * 1.4
    hum = np.sin(2 * np.pi * 48 * t) * 0.25 + np.sin(2 * np.pi * 71 * t) * 0.15
    # bubbles
    rng = np.random.default_rng(12)
    x = rumble + hum * (0.6 + 0.4 * np.sin(2 * np.pi * t / dur * 2))
    for _ in range(int(dur * 6)):
        i = rng.integers(0, n - 1200)
        f0 = rng.uniform(300, 700)
        b = sweep_sine(f0, f0 * 1.8, 0.05) * env_ad(int(0.05 * SR), 0.005, 0.04, 3) * 0.4
        x[i:i + len(b)] += b
    return normalize(loopify(x), 0.6)


def gen_port(dur=8.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # water lapping against docks
    lap = lowpass_fast(noise(n, 8), 500) * (0.5 + 0.5 * np.sin(2 * np.pi * t / dur * 4)) ** 2
    # distant gulls (short chirps)
    g = np.zeros(n)
    rng = np.random.default_rng(15)
    for _ in range(5):
        i = rng.integers(0, n - SR // 2)
        d = rng.uniform(0.18, 0.3)
        chirp = sweep_sine(rng.uniform(900, 1300), rng.uniform(1600, 2200), d, 0.6)
        chirp *= env_ad(len(chirp), 0.03, d * 0.8, 2.2)
        g[i:i + len(chirp)] += chirp * 0.16
    # faint crowd murmur
    murmur = bandpass(noise(n, 16), 260, 900) * 0.22 * (0.7 + 0.3 * np.sin(2 * np.pi * t / 3.1))
    x = lap * 0.8 + g + murmur
    return normalize(loopify(x), 0.6)


def gen_tavern(dur=8.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    chatter = bandpass(noise(n, 17), 300, 1400) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 1.7)) * 0.5
    fire = lowpass_fast(noise(n, 18), 3000) * 0.25
    rng = np.random.default_rng(21)
    crackle = np.zeros(n)
    for _ in range(int(dur * 9)):
        i = rng.integers(0, n - 800)
        c = env_ad(500, 0.001, 0.05, 6) * noise(500, int(rng.integers(0, 1e6)))
        crackle[i:i + 500] += highpass_fast(c, 1500) * 0.5
    # occasional glass clink
    for _ in range(2):
        i = rng.integers(0, n - SR // 2)
        d = 0.25
        cl = (sine(2400, d) * 0.5 + sine(3600, d) * 0.3) * env_ad(int(d * SR), 0.001, 0.2, 4)
        crackle[i:i + len(cl)] += cl * 0.2
    x = chatter + fire * 0.4 + crackle * 0.6
    return normalize(loopify(x), 0.6)


# ---------------------------------------------------------------- one-shots

def gen_seagull():
    parts = []
    for f0, f1, d in ((1150, 1900, 0.16), (1050, 2100, 0.2), (1200, 1800, 0.14)):
        c = sweep_sine(f0, f1, d, 1.4) * env_ad(int(d * SR), 0.02, d * 0.9, 2)
        parts.append(c)
        parts.append(np.zeros(int(0.08 * SR)))
    x = np.concatenate(parts)
    x = x * 0.8 + lowpass_fast(x, 2500) * 0.3
    return normalize(x, 0.55)


def gen_creak():
    d = 0.9
    n = int(d * SR)
    t = np.arange(n) / SR
    # stick-slip creak: resonant noise with wandering frequency
    src = noise(n, 23)
    f = 140 + 120 * np.sin(2 * np.pi * 2.3 * t) + 60 * np.sin(2 * np.pi * 5.1 * t)
    res = np.zeros(n)
    # crude resonator: modulate bandpassed noise
    res = bandpass(src, 120, 420) * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR / 10))
    e = env_ad(n, 0.08, d * 0.9, 1.4)
    x = res * e
    return normalize(x, 0.5)


def gen_sail_flap():
    d = 0.5
    n = int(d * SR)
    x = bandpass(noise(n, 24), 400, 3800)
    # flapping pulses
    t = np.arange(n) / SR
    x *= 0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 9 * t)) ** 0.7
    x *= env_ad(n, 0.02, d * 0.8, 2)
    return normalize(x, 0.5)


def gen_cannon():
    d = 1.4
    n = int(d * SR)
    boom = lowpass_fast(noise(n, 25), 500) * env_ad(n, 0.004, 0.5, 2.5)
    thump = sweep_sine(140, 45, 0.6, 1.2) * env_ad(int(0.6 * SR), 0.002, 0.5, 2.5)
    crack = highpass_fast(noise(n, 26), 3000) * env_ad(n, 0.001, 0.06, 4)
    tail = lowpass_fast(noise(n, 27), 900) * env_ad(n, 0.1, 1.2, 1.2) * 0.5
    x = boom * 1.1 + fit(thump, n) * 1.2 + crack * 0.7 + tail
    return normalize(x, 0.95)


def gen_cannon_impact():
    d = 0.7
    n = int(d * SR)
    splinter = highpass_fast(noise(n, 28), 800) * env_ad(n, 0.001, 0.25, 3)
    thud = lowpass_fast(noise(n, 29), 350) * env_ad(n, 0.003, 0.4, 2.2)
    return normalize(splinter * 0.9 + thud, 0.9)


def gen_splash(big=False):
    d = 1.0 if big else 0.55
    n = int(d * SR)
    rush = bandpass(noise(n, 30), 500, 4500) * env_ad(n, 0.01, d * 0.85, 2)
    low = lowpass_fast(noise(n, 31), 700) * env_ad(n, 0.01, d * 0.6, 2) * 1.2
    # droplets
    rng = np.random.default_rng(33)
    drop = np.zeros(n)
    for _ in range(14 if big else 7):
        i = rng.integers(0, n - 600)
        f0 = rng.uniform(1200, 2600)
        b = sweep_sine(f0, f0 * 0.6, 0.06) * env_ad(int(0.06 * SR), 0.002, 0.05, 4) * 0.5
        drop[i:i + len(b)] += b
    return normalize(rush * 0.9 + low + drop, 0.8)


def gen_coin():
    parts = []
    for f in (1980, 2640):
        s = sine(f, 0.18) * env_ad(int(0.18 * SR), 0.002, 0.15, 3)
        parts.append(s)
        parts.append(np.zeros(int(0.05 * SR)))
    x = np.concatenate(parts)
    return normalize(x, 0.55)


def gen_chime(up=True):
    freqs = [660, 880, 1100] if up else [1100, 880, 660]
    parts = []
    for f in freqs:
        s = (sine(f, 0.16) + 0.4 * sine(f * 2, 0.16)) * env_ad(int(0.16 * SR), 0.003, 0.13, 3)
        parts.append(s)
        parts.append(np.zeros(int(0.04 * SR)))
    return normalize(np.concatenate(parts), 0.5)


def gen_cast():
    d = 0.45
    n = int(d * SR)
    whoosh = bandpass(noise(n, 34), 700, 5000) * env_ad(n, 0.05, 0.38, 2)
    zing = sweep_sine(600, 1800, 0.2, 2) * env_ad(int(0.2 * SR), 0.01, 0.16, 3) * 0.4
    x = whoosh.copy()
    x[:len(zing)] += zing
    return normalize(x, 0.55)


def gen_reel():
    d = 1.0
    n = int(d * SR)
    x = np.zeros(n)
    for i in range(18):
        pos = int(i * 0.055 * SR)
        click = env_ad(220, 0.001, 0.03, 5) * noise(220, 40 + i)
        x[pos:pos + 220] += highpass_fast(click, 1800) * 0.5
    hum = lowpass_fast(noise(n, 41), 500) * env_ad(n, 0.1, 0.9, 1.5) * 0.3
    return normalize(x + hum, 0.5)


def gen_bite():
    d = 0.3
    s = sweep_sine(900, 1500, 0.1, 1.5) * env_ad(int(0.1 * SR), 0.002, 0.08, 3)
    s2 = sweep_sine(1500, 700, 0.16, 1.2) * env_ad(int(0.16 * SR), 0.002, 0.14, 3)
    x = np.concatenate([s, np.zeros(int(0.03 * SR)), s2])
    return normalize(x, 0.6)


def gen_success():
    # short triumphant flourish (sfx, not music)
    notes = [523, 659, 784, 1046]
    parts = []
    for i, f in enumerate(notes):
        d = 0.22 if i < 3 else 0.5
        s = (sine(f, d) + 0.35 * sine(f * 2, d) + 0.2 * sine(f * 3, d)) * env_ad(int(d * SR), 0.005, d * 0.9, 2.5)
        parts.append(s)
        parts.append(np.zeros(int(0.05 * SR)))
    return normalize(np.concatenate(parts), 0.55)


def gen_discovery():
    d = 1.6
    n = int(d * SR)
    t = np.arange(n) / SR
    shimmer = sum(sine(f, d) * (0.25 / (i + 1)) for i, f in enumerate((523, 698, 880, 1174, 1396)))
    shimmer *= 0.5 + 0.5 * np.sin(2 * np.pi * 2.2 * t)
    shimmer *= env_ad(n, 0.15, d * 0.9, 1.6)
    air = bandpass(noise(n, 42), 2000, 7000) * env_ad(n, 0.2, d * 0.8, 1.5) * 0.25
    return normalize(shimmer + air, 0.5)


def gen_bell():
    d = 2.0
    n = int(d * SR)
    x = np.zeros(n)
    for f, amp, dec in ((392, 1.0, 1.6), (588, 0.5, 1.2), (874, 0.3, 0.8), (1170, 0.18, 0.5)):
        x[:n] += sine(f, d) * amp * env_ad(n, 0.003, dec, 2.2)
    strike = highpass_fast(noise(n, 43), 3000) * env_ad(n, 0.001, 0.05, 4) * 0.6
    return normalize(x + strike, 0.75)


def gen_thunder():
    d = 2.6
    n = int(d * SR)
    crack = highpass_fast(noise(n, 44), 1200) * env_ad(n, 0.002, 0.12, 3)
    rumble = lowpass_fast(noise(n, 45), 220) * env_ad(n, 0.05, 2.4, 1.2) * 2.2
    sub = fit(sweep_sine(90, 35, 1.8, 1.5) * env_ad(int(1.8 * SR), 0.02, 1.7, 1.5) * 0.8, n)
    x = crack * 0.8 + rumble + sub
    return normalize(x, 0.9)


def gen_roar():
    d = 2.2
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 70 + 40 * np.sin(2 * np.pi * 1.7 * t) + 25 * np.sin(2 * np.pi * 4.3 * t)
    growl = saw(1, d) * 0  # placeholder
    phase = 2 * np.pi * np.cumsum(f) / SR
    growl = (np.sin(phase) + 0.5 * np.sin(2 * phase) + 0.3 * np.sin(3 * phase)) / 1.8
    breath = bandpass(noise(n, 46), 300, 2400) * 0.7
    e = env_ad(n, 0.12, d * 0.85, 1.6)
    return normalize((growl + breath) * e, 0.85)


def gen_harpoon():
    d = 0.7
    n = int(d * SR)
    whoosh = bandpass(noise(n, 47), 900, 6000) * env_ad(n, 0.02, 0.3, 2)
    tn = int(0.3 * SR)
    thunk = lowpass_fast(noise(tn, 48), 500) * env_ad(tn, 0.001, 0.2, 3)
    x = whoosh.copy()
    pos = int(0.28 * SR)
    end = min(n, pos + tn)
    x[pos:end] += thunk[:end - pos] * 1.4
    return normalize(x, 0.7)


def gen_splinter():
    d = 0.5
    n = int(d * SR)
    x = highpass_fast(noise(n, 49), 700) * env_ad(n, 0.002, 0.3, 3)
    knock = lowpass_fast(noise(n, 50), 900) * env_ad(n, 0.001, 0.12, 4) * 1.5
    return normalize(x * 0.9 + knock, 0.85)


def gen_hammer():
    d = 0.8
    n = int(d * SR)
    x = np.zeros(n)
    tn = int(0.35 * SR)
    for i in range(3):
        pos = int(i * 0.22 * SR)
        hit = lowpass_fast(noise(tn, 51 + i), 2500) * env_ad(tn, 0.001, 0.1, 4)
        ring = (sine(520, 0.3) * 0.4 + sine(830, 0.3) * 0.2) * env_ad(int(0.3 * SR), 0.001, 0.25, 4)
        seg = hit.copy()
        seg[:len(ring)] += ring
        end = min(n, pos + len(seg))
        x[pos:end] += seg[:end - pos] * (1.0 - i * 0.2)
    return normalize(x, 0.7)


def gen_click():
    d = 0.08
    n = int(d * SR)
    x = highpass_fast(noise(n, 52), 2200) * env_ad(n, 0.001, 0.05, 5)
    tick = sine(1800, d) * env_ad(n, 0.001, 0.04, 5) * 0.5
    return normalize(x + tick, 0.45)


def gen_door():
    # wooden panel open/close clack
    d = 0.45
    n = int(d * SR)
    creak = bandpass(noise(n, 53), 300, 1200) * env_ad(n, 0.05, 0.3, 2) * 0.7
    clack = lowpass_fast(noise(n, 54), 1800) * env_ad(n, 0.001, 0.1, 4) * 1.6
    x = creak.copy()
    pos = int(0.26 * SR)
    x[pos:] += clack[:n - pos]
    return normalize(x, 0.7)


def gen_page():
    d = 0.35
    n = int(d * SR)
    x = bandpass(noise(n, 55), 1500, 8000) * env_ad(n, 0.03, 0.3, 2.5)
    return normalize(x, 0.4)


def gen_footstep():
    d = 0.14
    n = int(d * SR)
    x = lowpass_fast(noise(n, 56), 1500) * env_ad(n, 0.002, 0.1, 4)
    scuff = bandpass(noise(n, 57), 800, 4000) * env_ad(n, 0.01, 0.09, 3) * 0.5
    return normalize(x + scuff, 0.4)


def gen_dive_enter():
    d = 1.0
    n = int(d * SR)
    splash = bandpass(noise(n, 58), 400, 4000) * env_ad(n, 0.01, 0.4, 2)
    glug = np.zeros(n)
    for i, f0 in enumerate((420, 350, 300, 260)):
        pos = int((0.2 + i * 0.1) * SR)
        b = sweep_sine(f0, f0 * 1.7, 0.12) * env_ad(int(0.12 * SR), 0.01, 0.1, 3) * 0.7
        glug[pos:pos + len(b)] += b
    return normalize(splash + glug, 0.8)


def gen_bubble_pop():
    d = 0.12
    n = int(d * SR)
    x = fit(sweep_sine(700, 1600, 0.08, 1.5), n) * env_ad(n, 0.002, 0.07, 4)
    return normalize(x, 0.5)


def gen_notify():
    d = 0.5
    x = (sine(1320, 0.14) * env_ad(int(0.14 * SR), 0.002, 0.12, 3))
    x = np.concatenate([x, np.zeros(int(0.06 * SR)),
                        sine(1760, 0.2) * env_ad(int(0.2 * SR), 0.002, 0.18, 3)])
    return normalize(x, 0.5)


def gen_anchor():
    d = 1.6
    n = int(d * SR)
    x = np.zeros(n)
    # chain links clanking
    for i in range(7):
        pos = int(i * 0.09 * SR)
        clank = (sine(900 + i * 60, 0.2) * 0.5 + sine(1500, 0.2) * 0.3) * env_ad(int(0.2 * SR), 0.001, 0.15, 4)
        x[pos:pos + len(clank)] += clank * (1 - i * 0.08)
    splash = bandpass(noise(n, 59), 300, 3000) * env_ad(n, 0.6, 0.9, 2)
    return normalize(x + splash * 1.1, 0.85)


def gen_whale_call():
    d = 2.8
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 180 - 90 * (t / d) + 30 * np.sin(2 * np.pi * 0.8 * t)
    phase = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(phase) * 0.9 + 0.4 * np.sin(2 * phase)
    x *= env_ad(n, 0.3, d * 0.95, 1.4)
    return normalize(x, 0.7)


def gen_alarm():
    d = 0.7
    n = int(d * SR)
    t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * 880 * t)) * 0.5
    x *= 0.5 + 0.5 * np.sin(2 * np.pi * 6 * t)
    x *= env_ad(n, 0.01, d * 0.95, 1.5)
    return normalize(lowpass_fast(x, 3000), 0.5)


def gen_hurt():
    d = 0.5
    n = int(d * SR)
    groan = saw(1, d) * 0
    t = np.arange(n) / SR
    f = 220 - 80 * (t / d)
    phase = 2 * np.pi * np.cumsum(f) / SR
    groan = np.sin(phase) * env_ad(n, 0.02, 0.4, 2.2) * 0.7
    impact = lowpass_fast(noise(n, 60), 800) * env_ad(n, 0.002, 0.18, 3)
    return normalize(groan + impact, 0.75)


def gen_sea_shanty_hum():
    """Not music: a brief sailor hum used as a flavor event cue."""
    d = 1.8
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 147 * (1 + 0.01 * np.sin(2 * np.pi * 5 * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(phase) + 0.3 * np.sin(2 * phase) + 0.15 * np.sin(3 * phase)
    x *= env_ad(n, 0.2, d * 0.9, 1.5)
    return normalize(x * 0.6, 0.45)


ONE_SHOTS = {
    "seagull": gen_seagull,
    "creak": gen_creak,
    "sail_flap": gen_sail_flap,
    "cannon_fire": gen_cannon,
    "cannon_impact": gen_cannon_impact,
    "splash": gen_splash,
    "splash_big": lambda: gen_splash(True),
    "coin": gen_coin,
    "buy": lambda: gen_chime(True),
    "sell": lambda: gen_chime(False),
    "cast": gen_cast,
    "reel": gen_reel,
    "bite": gen_bite,
    "catch": gen_success,
    "discovery": gen_discovery,
    "bell": gen_bell,
    "thunder": gen_thunder,
    "roar": gen_roar,
    "harpoon": gen_harpoon,
    "splinter": gen_splinter,
    "repair": gen_hammer,
    "click": gen_click,
    "door": gen_door,
    "page": gen_page,
    "footstep": gen_footstep,
    "dive_enter": gen_dive_enter,
    "bubble": gen_bubble_pop,
    "notify": gen_notify,
    "anchor": gen_anchor,
    "whale_call": gen_whale_call,
    "alarm": gen_alarm,
    "hurt": gen_hurt,
    "hum": gen_sea_shanty_hum,
}

LOOPS = {
    "ocean_loop": gen_ocean,
    "wind_loop": gen_wind,
    "rain_loop": gen_rain,
    "underwater_loop": gen_underwater,
    "port_loop": gen_port,
    "tavern_loop": gen_tavern,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for name, fn in ONE_SHOTS.items():
        write_wav(name, fn())
        n += 1
    for name, fn in LOOPS.items():
        write_wav(name, fn())
        n += 1
    print(f"audio: {n} wavs written to {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
