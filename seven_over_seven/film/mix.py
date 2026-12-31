# -*- coding: utf-8 -*-
"""mix.py — assemble the final 350 s soundtrack: VO (77 clips) + procedural SFX, master to −16 LUFS.

Out: seven_over_seven/build/mix.wav (48 kHz stereo) + stems (voice.wav, sfx.wav)
"""
from __future__ import annotations
import os
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import timeline as TL  # noqa

ROOT = HERE.parent
SR = 48000
N = int(TL.DURATION * SR)
VO_DIR = ROOT / 'fish' / 'final'
BUILD = ROOT / 'build'
BUILD.mkdir(parents=True, exist_ok=True)


def hp(x, fc, o=2):
    return sosfilt(butter(o, fc / (SR / 2), btype='high', output='sos'), x)


def load_mp3(path):
    import av
    c = av.open(str(path)); a = c.streams.audio[0]; sr = a.rate
    x = np.concatenate([fr.to_ndarray().reshape(-1) for fr in c.decode(a)]).astype(np.float32)
    c.close()
    if sr != SR:
        n2 = int(round(len(x) * SR / sr))
        x = np.interp(np.linspace(0, len(x) - 1, n2), np.arange(len(x)), x).astype(np.float32)
    return x


def trim_silence(x, thresh_db=-45.0, pad=0.03):
    e = np.abs(x)
    idx = np.where(e > 10 ** (thresh_db / 20) * (np.max(e) + 1e-9))[0]
    if len(idx) == 0: return x
    a = max(0, idx[0] - int(pad * SR)); b = min(len(x), idx[-1] + int(pad * SR))
    return x[a:b]


def add(buf, t, sig, gain=1.0, pan=0.0):
    i0 = int(round(t * SR))
    if i0 >= len(buf): return
    i1 = min(len(buf), i0 + len(sig))
    if i1 <= i0: return
    seg = sig[:i1 - i0] * gain
    buf[i0:i1] += seg


def build_voice():
    voice = np.zeros(N, np.float32)
    used = []
    for (lid, t) in TL.VO_CUES + TL.VO_OPTIONAL:
        p = VO_DIR / f'{lid}.mp3'
        if not p.exists():
            print('missing VO', lid); continue
        x = trim_silence(load_mp3(p))
        x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
        x = hp(x, 60, 2)
        if '_05_18' in lid:      # laugh line: softer
            g = 0.62
        elif lid in ('salem_s05_15',):
            g = 0.68
        else:
            g = 1.0
        add(voice, t, x, g)
        used.append(lid)
    return voice, used


def reverb_tail(x, decay=1.2, mix=0.15, seed=3):
    r = np.random.default_rng(seed)
    n_ir = int(decay * SR)
    ir = r.standard_normal(n_ir) * np.exp(-np.arange(n_ir) / (decay * SR / 6.0))
    ir = sosfilt(butter(2, 4200 / (SR / 2), btype='low', output='sos'), ir)
    wet = np.convolve(x, ir, 'full')[: len(x) + n_ir]
    out = np.zeros(len(wet), np.float32)
    out[: len(x)] += x * (1 - mix)
    out += wet * mix * 0.12
    return out


def main():
    voice, used = build_voice()
    sfx, sr = sf.read(str(BUILD / 'sfx.wav'), dtype='float32')
    if sfx.ndim > 1: sfx = sfx.mean(axis=1)
    if sr != SR:
        n2 = int(round(len(sfx) * SR / sr)); sfx = np.interp(np.linspace(0, len(sfx) - 1, n2), np.arange(len(sfx)), sfx).astype(np.float32)
    if len(sfx) < N: sfx = np.pad(sfx, (0, N - len(sfx)))
    sfx = sfx[:N]

    # very light room/attic reverb on voice (scene 4-5 feel more out-doors: lower mix)
    voice_wet = reverb_tail(voice.astype(np.float32), decay=0.9, mix=0.10).astype(np.float32)[:N]

    music_bed = np.zeros(N, np.float32)     # NO MUSIC in this film — horns only
    mix = voice_wet + sfx * 0.78
    # subtle duck: sfx down 3 dB while voice is speaking
    env = np.abs(voice_wet)
    k = int(0.25 * SR); ker = np.ones(k, np.float32) / k
    env = np.convolve(env, ker, 'same')
    duck = 1.0 - 0.25 * np.clip(env * 6.0, 0, 1)
    mix = voice_wet + sfx * 0.78 * duck

    t = np.arange(N) / SR
    mix *= np.clip(t / 0.8, 0, 1) * np.clip((TL.DURATION - t) / 1.2, 0, 1)
    mix = hp(mix, 28, 2)
    meter = pyln.Meter(SR)
    st = np.stack([mix, mix], axis=1)
    lufs = meter.integrated_loudness(st)
    mix = mix * (10 ** ((-16.0 - lufs) / 20))
    ceiling = 10 ** (-1.5 / 20)
    for _ in range(6):
        l2 = meter.integrated_loudness(np.stack([mix, mix], axis=1))
        if abs(l2 + 16.0) < 0.12: break
        mix = mix * 10 ** ((-16.0 - l2) / 20)
        thr = ceiling * 0.75
        o = np.abs(mix) > thr
        mix[o] = np.sign(mix[o]) * (thr + (ceiling - thr) * np.tanh((np.abs(mix[o]) - thr) / (ceiling - thr)))
    # final safety: hard-limit to -1.6 dBFS with a smooth knee, then re-check loudness
    ceiling = 10 ** (-1.6 / 20)
    for _ in range(4):
        pk = np.max(np.abs(mix))
        if pk > ceiling:
            thr = ceiling * 0.80
            o = np.abs(mix) > thr
            mix[o] = np.sign(mix[o]) * (thr + (ceiling - thr) * np.tanh((np.abs(mix[o]) - thr) / (ceiling - thr)))
        l3 = meter.integrated_loudness(np.stack([mix, mix], axis=1))
        if abs(l3 + 16.0) < 0.25:
            break
        g = 10 ** ((-16.0 - l3) / 20)
        if g > 1.0 and np.max(np.abs(mix)) * g > ceiling:
            mix = mix * min(g, ceiling / (np.max(np.abs(mix)) + 1e-9))
        else:
            mix = mix * g
    l3 = meter.integrated_loudness(np.stack([mix, mix], axis=1))
    print(f'voice cues placed: {len(used)}  |  mastered: {l3:.2f} LUFS  peak {20*np.log10(np.max(np.abs(mix))+1e-9):.2f} dBFS')
    sf.write(BUILD / 'mix.wav', np.stack([mix, mix], axis=1).astype(np.float32), SR, subtype='PCM_16')
    sf.write(BUILD / 'voice.wav', voice.astype(np.float32), SR, subtype='PCM_16')
    print('wrote', BUILD / 'mix.wav')


if __name__ == '__main__':
    main()
