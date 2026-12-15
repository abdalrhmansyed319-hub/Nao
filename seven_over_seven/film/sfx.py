# -*- coding: utf-8 -*-
"""sfx.py — procedural sound design for «سبعةٌ على سبعة» (no music — only the seven horns are melody).

Everything is synthesized (numpy/scipy) and deterministic. run: python3 sfx.py  -> build/sfx.wav (350 s)
"""
from __future__ import annotations
import math
import os
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import timeline as TL  # noqa

SR = 48000
N = int(TL.DURATION * SR)
RNG = np.random.default_rng(707)
OUT = HERE.parent / 'build'
OUT.mkdir(parents=True, exist_ok=True)


def sos(kind, fc, order=2):
    if isinstance(fc, (list, tuple)):
        return butter(order, [fc[0] / (SR / 2), fc[1] / (SR / 2)], btype=kind, output='sos')
    return butter(order, fc / (SR / 2), btype=kind, output='sos')


def bp(x, lo, hi, o=2): return sosfilt(sos('band', (lo, hi), o), x)
def lp(x, fc, o=2): return sosfilt(sos('low', fc, o), x)
def hp(x, fc, o=2): return sosfilt(sos('high', fc, o), x)


def add(buf, t, sig, gain_db=0.0):
    i0 = int(round(t * SR))
    if i0 >= len(buf): return
    i1 = min(len(buf), i0 + len(sig))
    if i1 <= i0: return
    buf[i0:i1] += sig[:i1 - i0] * (10 ** (gain_db / 20))


def env_ad(n, a, d, curve=1.0):
    t = np.arange(n) / SR
    return np.clip(t / max(a, 1e-4), 0, 1) * np.exp(-t / max(d, 1e-4) * curve)


# ------------------------------------------------------------------ the seven horns
# 7 distinct pitches/characters; #1 short & sharp, #7 low & cracked (the 6th horn is missing in scene 5)
HORNS = [
    dict(f=233.08, dur=1.3, sharp=0.9, crack=0.0, bright=1.0),   # 1: short, sharp
    dict(f=207.65, dur=1.5, sharp=0.7, crack=0.0, bright=0.9),   # 2
    dict(f=185.00, dur=1.6, sharp=0.55, crack=0.0, bright=0.8),  # 3
    dict(f=164.81, dur=1.5, sharp=0.5, crack=0.05, bright=0.75), # 4
    dict(f=146.83, dur=1.5, sharp=0.45, crack=0.08, bright=0.7), # 5
    dict(f=130.81, dur=1.6, sharp=0.4, crack=0.12, bright=0.65), # 6
    dict(f=98.00,  dur=2.8, sharp=0.25, crack=0.55, bright=0.45), # 7: low & cracked
]


def horn(i, dur=None, distortion=1.0):
    """A fog-horn / boat-horn: brassy sawtooth-ish tone through a resonant low-pass, slight doppler-ish wobble."""
    h = HORNS[i % 7]
    dur = dur or h['dur']
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = h['f']
    # attack pitch scoop up into the note (a real horn 'blats' into pitch)
    scoop = 1.0 - 0.045 * np.exp(-t / 0.06)
    vibr = 1.0 + 0.003 * np.sin(2 * np.pi * 5.2 * t)
    f = f0 * scoop * vibr
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.zeros(n)
    nharm = 14
    for k in range(1, nharm + 1):
        if f0 * k > 5000: break
        y += (1.0 / k ** (1.15 - 0.35 * h['bright'])) * np.sin(k * ph + RNG.uniform(0, 6))
    # brass "blat": formant around 380-800 Hz + a nasal 1.2 kHz
    y = bp(y, 80, 1600, 2) * 0.8 + bp(y, 500, 900, 2) * 0.9 + bp(y, 1100, 1400, 2) * 0.35 * h['bright']
    # envelope: hard-ish start, long sustain, soft release
    a = 0.045 * (1.15 - h['sharp'] * 0.6)
    rel = 0.28
    env = np.clip(t / a, 0, 1) * np.clip((dur - t) / rel, 0, 1) ** 1.3
    env *= (0.82 + 0.18 * np.exp(-t / 0.35))
    y *= env
    # crackle (only the 7th): amplitude jitter + a gritty AM at ~70 Hz, with dropouts
    if h['crack'] > 0:
        c = h['crack']
        am = 1.0 - c * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 62 * t + 0.6 * np.sin(2 * np.pi * 3.1 * t))))
        am = np.clip(am, 0.15, 1.0)
        grit = lp(RNG.standard_normal(n), 900) * c * 0.35
        y = y * am + grit * env
    # growl distortion (tanh) + distance lowpass
    y = np.tanh(y * distortion * 1.2) / 1.2
    y = lp(y, 2600 * h['bright'] + 500, 2)
    # long reverb tail over fog
    tail = int(1.1 * SR)
    ir = RNG.standard_normal(tail) * np.exp(-np.arange(tail) / (0.42 * SR))
    ir = lp(ir, 1800)
    wet = np.convolve(y, ir, 'full')[: n + tail] * 0.16
    out = np.zeros(max(n + tail, len(wet)))
    out[:n] += y
    out[:len(wet)] += wet
    return out / (np.max(np.abs(out)) + 1e-9)


# ------------------------------------------------------------------ ambience
def waves(dur, lo=90, hi=520, swell=5.5, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(100 + seed)
    # noise shaped by a slow 'swell' envelope (each wave crest)
    base = bp(r.standard_normal(n), lo, hi, 2) * 0.9 + bp(r.standard_normal(n), 300, 1400, 1) * 0.25
    crest = 0.55 + 0.45 * np.sin(2 * np.pi * t / swell + r.uniform(0, 6)) ** 2
    crest *= 0.7 + 0.3 * np.sin(2 * np.pi * t / (swell * 2.3) + 1.0) ** 2
    hiss = bp(r.standard_normal(n), 1800, 5200, 1) * (np.sin(2 * np.pi * t / swell + 0.4) ** 6) * 0.35
    return (base * crest + hiss) * gain


def wind(dur, lo=180, hi=900, gust=0.35, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(200 + seed)
    # band-limited noise with a moving band centre (wind 'howl' = resonant sweep)
    x = r.standard_normal(n)
    y = np.zeros(n)
    seg = int(0.5 * SR)
    for i in range(0, n, seg):
        p = i / max(1, n - seg)
        fc = 380 + 260 * math.sin(2 * math.pi * (p * 2.2) + r.uniform(0, 1))
        b = bp(x, max(80, fc - 170), fc + 170, 2)
        y[i:i + seg] = b[:min(seg, n - i)]
    lfo = 0.6 + 0.4 * np.sin(2 * np.pi * t / 3.1 + r.uniform(0, 6)) * np.sin(2 * np.pi * t / 7.3 + 1)
    y = y * (1.0 - gust + gust * lfo)
    return y * gain


def gulls(dur, gain=1.0, seed=0):
    n = int(dur * SR); out = np.zeros(n)
    r = np.random.default_rng(300 + seed)
    tcur = 0.3
    while tcur < dur - 1.0:
        rep = int(r.integers(2, 4))
        for k in range(rep):
            d = r.uniform(0.22, 0.38); m = int(d * SR); tt = np.arange(m) / SR
            f = r.uniform(1500, 2100) * (1.0 + 0.35 * np.sin(np.pi * tt / d)) * (1 + 0.05 * np.sin(2 * np.pi * 32 * tt))
            ph = 2 * np.pi * np.cumsum(f) / SR
            y = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)
            y *= np.clip(tt / 0.02, 0, 1) * np.clip((d - tt) / 0.09, 0, 1)
            y = bp(y, 900, 4500, 1)
            i0 = int((tcur + k * 0.3) * SR)
            if i0 + m < n: out[i0:i0 + m] += y * r.uniform(0.5, 1.0)
        tcur += r.uniform(2.6, 5.5)
    return out * gain


def ticks(dur, bpm=58, gain=1.0, seed=0):
    """Pocket-watch tick-tock: short filtered clicks alternating higher/lower."""
    n = int(dur * SR); out = np.zeros(n)
    period = 60.0 / bpm
    r = np.random.default_rng(400 + seed)
    tcur = 0.0; k = 0
    while tcur < dur - 0.1:
        m = int(0.03 * SR); tt = np.arange(m) / SR
        f0 = 3100 if k % 2 == 0 else 2500
        click = bp(r.standard_normal(m), f0 * 0.7, f0 * 1.5, 2) * np.exp(-tt / 0.004)
        click += np.sin(2 * np.pi * (f0 * 0.45) * tt) * np.exp(-tt / 0.006) * 0.5
        i0 = int(tcur * SR)
        if i0 + m < n: out[i0:i0 + m] += click * (0.85 + 0.3 * r.uniform(-1, 1) * 0.3)
        tcur += period * 0.5; k += 1
    return out * gain


def pencil(dur, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(500 + seed)
    x = r.standard_normal(n)
    strokes = 0.35 + 0.65 * np.abs(np.sin(2 * np.pi * t * 1.7 + 0.6 * np.sin(2 * np.pi * 0.4 * t))) ** 1.6
    y = bp(x, 1400, 5200, 2) * strokes
    y += bp(x, 400, 1100, 1) * strokes * 0.25      # wood body
    return y * gain


def kettle(dur, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(600 + seed)
    # approaching whistle: narrow band noise + rising sine wail at the end
    centre = 2600 + 900 * np.clip((t - dur * 0.5) / (dur * 0.5), 0, 1)
    x = r.standard_normal(n)
    y = np.zeros(n)
    seg = int(0.25 * SR)
    for i in range(0, n, seg):
        c = centre[min(n - 1, i + seg // 2)]
        y[i:i + seg] = bp(x, c - 230, c + 230, 2)[:min(seg, n - i)]
    lvl = 0.25 + 0.75 * np.clip((t - dur * 0.35) / (dur * 0.5), 0, 1)
    wail = np.sin(2 * np.pi * (1150 + 450 * np.clip((t - dur * 0.6) / (dur * 0.4), 0, 1)) * t) * 0.12 * lvl
    return (y * lvl * 1.4 + wail) * gain


def flame(dur, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(700 + seed)
    whoosh = bp(r.standard_normal(n), 300, 2400, 2) * np.clip(t / 0.12, 0, 1) ** 2 * np.exp(-t / 0.6)
    crackle = np.zeros(n)
    for _ in range(18):
        p = int(r.uniform(0, dur * 0.8) * SR); m = int(0.02 * SR)
        if p + m < n:
            tt = np.arange(m) / SR
            crackle[p:p + m] += bp(r.standard_normal(m), 900, 4000, 2) * np.exp(-tt / 0.003)
    return (whoosh * 1.2 + crackle * 0.5) * gain


def match(dur, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(800 + seed)
    scratch = bp(r.standard_normal(n), 1500, 5500, 2) * np.clip(t / 0.03, 0, 1) * np.exp(-t / 0.07)
    whoomp = bp(r.standard_normal(n), 180, 900, 2) * np.clip((t - 0.14) / 0.05, 0, 1) * np.exp(-np.clip(t - 0.14, 0, None) / 0.22)
    return (scratch * 1.1 + whoomp * 1.3) * gain


def gear(dur, gain=1.0, stopping=False, seed=0):
    """Heavy clockwork: tick every 0.42 s with a low 'tock' body; optional slowing stop."""
    n = int(dur * SR); out = np.zeros(n)
    r = np.random.default_rng(900 + seed)
    tcur = 0.0; k = 0
    while tcur < dur - 0.05:
        rate = 0.42
        if stopping:
            p = tcur / dur
            rate = 0.42 + 0.55 * p ** 2
        m = int(0.09 * SR); tt = np.arange(m) / SR
        tick = bp(r.standard_normal(m), 1800, 4200, 2) * np.exp(-tt / 0.006)
        tock = np.sin(2 * np.pi * 140 * tt * np.exp(-tt * 8)) * np.exp(-tt / 0.02) * 0.8
        i0 = int(tcur * SR)
        if i0 + m < n:
            out[i0:i0 + m] += (tick * 0.8 + tock) * (0.85 if k % 2 else 1.0)
            if not stopping and k % 4 == 0:
                out[i0:i0 + m] += np.sin(2 * np.pi * 70 * tt) * np.exp(-tt / 0.04) * 0.4
        tcur += rate; k += 1
    return out * gain


def bell(dur=1.6, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1000 + seed)
    f0 = 392.0
    y = np.zeros(n)
    for ratio, a, dec in ((1.0, 1.0, 0.55), (2.76, 0.5, 0.32), (5.40, 0.28, 0.18), (8.93, 0.14, 0.10)):
        y += a * np.sin(2 * np.pi * f0 * ratio * t + r.uniform(0, 6)) * np.exp(-t / dec)
    y += bp(r.standard_normal(n), 2000, 6000, 2) * np.exp(-t / 0.02) * 0.5
    return y * np.clip(t / 0.002, 0, 1) * gain


def steps_material(dur, kind='stone', gain=1.0, rate=0.55, seed=0):
    n = int(dur * SR); out = np.zeros(n)
    r = np.random.default_rng(1100 + seed + (0 if kind == 'stone' else 5))
    tcur = 0.15
    while tcur < dur - 0.1:
        m = int(0.16 * SR); tt = np.arange(m) / SR
        if kind == 'stone':
            heel = bp(r.standard_normal(m), 700, 2600, 2) * np.exp(-tt / 0.012)
            body = np.sin(2 * np.pi * 95 * tt) * np.exp(-tt / 0.03) * 0.5
        else:
            heel = bp(r.standard_normal(m), 220, 900, 2) * np.exp(-tt / 0.02)
            body = np.sin(2 * np.pi * 80 * tt) * np.exp(-tt / 0.05) * 0.7
        i0 = int(tcur * SR)
        if i0 + m < n: out[i0:i0 + m] += (heel + body) * r.uniform(0.7, 1.0)
        tcur += rate * r.uniform(0.92, 1.08)
    return out * gain


def panting(dur, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1200 + seed)
    env = 0.5 + 0.5 * np.sin(2 * np.pi * t * 0.85) ** 2
    y = bp(r.standard_normal(n), 500, 2200, 2) * env ** 2
    y = lp(y, 2600, 2)
    return y * gain


def rope(dur=2.5, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1300 + seed)
    creak = bp(r.standard_normal(n), 220, 1000, 2) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t + 0.7 * np.sin(2 * np.pi * 1.3 * t)))
    return creak * np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.15, 0, 1) * gain


def boat_scrape(dur=5.0, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1400 + seed)
    gr = bp(r.standard_normal(n), 120, 700, 2) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.9 * t + 1.2) ** 2)
    gr += bp(r.standard_normal(n), 900, 2200, 2) * np.sin(2 * np.pi * 0.45 * t) ** 2 * 0.35
    return gr * np.clip(t / 0.3, 0, 1) * np.clip((dur - t) / 0.8, 0, 1) * gain


def oars(dur=5.0, gain=1.0, seed=0):
    n = int(dur * SR); out = np.zeros(n)
    r = np.random.default_rng(1500 + seed)
    tcur = 0.4
    while tcur < dur - 0.6:
        m = int(0.45 * SR); tt = np.arange(m) / SR
        splash = bp(r.standard_normal(m), 700, 3400, 2) * np.exp(-tt / 0.11) * np.clip(tt / 0.02, 0, 1)
        i0 = int(tcur * SR)
        if i0 + m < n: out[i0:i0 + m] += splash * r.uniform(0.7, 1.0)
        tcur += 1.55
    return out * gain


def wood_rock(dur=1.5, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1600 + seed)
    thud = lp(r.standard_normal(n), 380, 2) * np.exp(-t / 0.07) * np.clip(t / 0.01, 0, 1)
    creak = bp(r.standard_normal(n), 380, 1100, 2) * (0.5 + 0.5 * np.sin(2 * np.pi * 12 * t)) * np.clip((t - 0.08) / 0.1, 0, 1) * np.exp(-np.clip(t - 0.08, 0, None) / 0.25)
    return (thud * 1.2 + creak * 0.6) * gain


def glass_burst(dur=1.5, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1700 + seed)
    snap = bp(r.standard_normal(n), 1200, 7000, 2) * np.exp(-t / 0.045) * 1.3
    shatter = np.zeros(n)
    for _ in range(46):
        p = int(r.uniform(0.01, dur * 0.55) * SR); m = int(r.uniform(0.02, 0.09) * SR)
        if p + m < n:
            tt = np.arange(m) / SR
            f = r.uniform(2400, 7200)
            shatter[p:p + m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.012) * r.uniform(0.15, 0.5)
            shatter[p:p + m] += bp(r.standard_normal(m), f * 0.8, f * 1.3, 2) * np.exp(-tt / 0.006) * 0.3
    return (snap + shatter * 0.8) * gain


def crack(dur=1.0, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1800 + seed)
    out = np.zeros(n)
    for k in range(3):
        p = int((0.02 + k * 0.12) * SR); m = int(0.05 * SR)
        if p + m < n:
            tt = np.arange(m) / SR
            out[p:p + m] += bp(r.standard_normal(m), 1400, 5200, 2) * np.exp(-tt / 0.006) * (1.0 - 0.25 * k)
            out[p:p + m] += np.sin(2 * np.pi * 260 * tt) * np.exp(-tt / 0.012) * 0.4
    return out * gain


def beam_sweep(dur=3.0, gain=1.0, seed=0):
    n = int(dur * SR); t = np.arange(n) / SR
    r = np.random.default_rng(1900 + seed)
    x = r.standard_normal(n)
    y = np.zeros(n); seg = int(0.2 * SR)
    for i in range(0, n, seg):
        p = i / n
        c = 500 + 2200 * math.sin(math.pi * p) ** 2
        y[i:i + seg] = bp(x, c * 0.7, c * 1.3, 2)[:min(seg, n - i)]
    env = np.sin(np.pi * t / dur) ** 1.5
    return y * env * gain


def room_tone(dur=350.0, gain=1.0, seed=0):
    n = int(dur * SR)
    r = np.random.default_rng(2000 + seed)
    return lp(r.standard_normal(n), 220, 2) * gain


# ------------------------------------------------------------------ build the whole SFX track
def build():
    buf = np.zeros(N, np.float32)
    # very low room tone across the film (so silence is never digital-zero)
    add(buf, 0.0, room_tone(TL.DURATION).astype(np.float32), -46)
    for c in TL.SFX:
        nm = c['name']; t = c['t']; d = c.get('dur', 2.0); g = c.get('gain', -20)
        try:
            if nm == 'watch':            sig = ticks(d, bpm=c.get('bpm', 58))
            elif nm == 'watch_tick_single': sig = ticks(min(d, 1.2), bpm=120)
            elif nm == 'gulls':          sig = gulls(max(d, 4.0))
            elif nm == 'pencil':         sig = pencil(d)
            elif nm == 'kettle':         sig = kettle(d)
            elif nm == 'flame':          sig = flame(d)
            elif nm == 'match':          sig = match(d)
            elif nm == 'gear_start':     sig = gear(d)
            elif nm == 'gear_tick_slow': sig = gear(d, seed=3)
            elif nm == 'gear_stop':      sig = gear(d, stopping=True)
            elif nm == 'bell':           sig = bell(min(d, 1.6))
            elif nm == 'steps_stone':    sig = steps_material(d, 'stone')
            elif nm == 'steps_wood':     sig = steps_material(d, 'wood', rate=0.7)
            elif nm == 'panting':        sig = panting(d)
            elif nm == 'rope':           sig = rope(d)
            elif nm == 'boat_scrape':    sig = boat_scrape(d)
            elif nm == 'oars':           sig = oars(d)
            elif nm == 'wood_rock':      sig = wood_rock(d)
            elif nm == 'glass_burst':    sig = glass_burst(d)
            elif nm == 'crack':          sig = crack(d)
            elif nm == 'beam_sweep':     sig = beam_sweep(d)
            elif nm == 'waves':          sig = waves(d, seed=1)
            elif nm == 'waves_far':      sig = waves(d, lo=70, hi=380, swell=7.0, seed=2) * 0.8
            elif nm == 'waves_soft':     sig = waves(d, lo=120, hi=480, swell=6.2, seed=3) * 0.7
            elif nm == 'wind':           sig = wind(d, seed=4)
            elif nm == 'wind_rise':      sig = wind(d, gust=0.5, seed=5) * np.linspace(0.4, 1.0, int(d * SR))
            elif nm == 'horn':           sig = horn(c.get('pitch', 0), dur=d if nm == 'horn' else None)
            else:
                print('unknown sfx', nm); continue
            add(buf, t, sig.astype(np.float32), g)
        except Exception as e:
            print('sfx fail', nm, e)
    # global fades
    tt = np.arange(N) / SR
    buf *= np.clip(tt / 0.8, 0, 1) * np.clip((TL.DURATION - tt) / 1.2, 0, 1)
    return buf


if __name__ == '__main__':
    x = build()
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.85
    sf.write(OUT / 'sfx.wav', x.astype(np.float32), SR, subtype='PCM_16')
    print('wrote', OUT / 'sfx.wav', round(len(x) / SR, 1), 's  peak', round(float(np.max(np.abs(x))), 2))
