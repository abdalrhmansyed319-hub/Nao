"""audio.py — builds the full sound design for the KHAYAL sample from the TTS voice-over:
voice + original synthesized lo-fi chamber music bed (sidechain-ducked) + room tone + crisis drone +
heartbeat + SFX, mastered to -16 LUFS / TP <= -1.5 dBTP. Writes build/audio/mix.wav (+ stems).
"""
from __future__ import annotations
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy.signal import butter, sosfilt, sosfiltfilt, lfilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from khayal.timeline import VO_LINES, SFX_CUES, DURATION, CUES  # noqa: E402

SR = 48000
N = int(round(DURATION * SR))
RNG = np.random.default_rng(2026)
VO_DIR = ROOT / 'build' / 'vo'
OUT = ROOT / 'build' / 'audio'
OUT.mkdir(parents=True, exist_ok=True)


def t_axis(n=N):
    return np.arange(n, dtype=np.float64) / SR


def bp(x, lo, hi, order=2):
    sos = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype='band', output='sos')
    return sosfilt(sos, x)


def lp(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), btype='low', output='sos')
    return sosfilt(sos, x)


def hp(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), btype='high', output='sos')
    return sosfilt(sos, x)


def add(buf, start, sig, gain=1.0):
    i0 = int(round(start * SR))
    if i0 >= len(buf):
        return
    i1 = min(len(buf), i0 + len(sig))
    buf[i0:i1] += sig[: i1 - i0] * gain


def env_ad(n, attack, decay, curve=2.0):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    d = np.exp(-t * (decay and 1.0 / decay) * curve)
    return a * d


def reverb_tail(x, decay=1.6, mix=0.25, seed=3):
    """Cheap convolution reverb with an exponentially decaying noise IR (stereo-ish mono ok)."""
    rng = np.random.default_rng(seed)
    n_ir = int(decay * SR)
    ir = rng.standard_normal(n_ir) * np.exp(-np.arange(n_ir) / (decay * SR / 6.5))
    ir = lp(ir, 5200)
    ir[: int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    total = len(x) + n_ir
    wet = np.convolve(x, ir, mode='full')[:total]
    out = np.zeros(total)
    out[: len(x)] += x * (1 - mix)
    out[: len(wet)] += wet * mix * 0.22
    return out


# ------------------------------------------------------------------ voice
def load_voice():
    """Place the 8 VO lines on the timeline. Returns mono voice track and speech mask."""
    voice = np.zeros(N)
    for ln in VO_LINES:
        wav = VO_DIR / f"{ln['stem']}.wav"
        if not wav.exists():
            WO = ROOT / 'assets' / 'vo'
            wav.parent.mkdir(parents=True, exist_ok=True)
            if (WO / f"{ln['stem']}.wav").exists():
                sf.write(wav, sf.read(WO / f"{ln['stem']}.wav")[0], SR, subtype='PCM_16')
            elif (WO / f"{ln['stem']}.mp3").exists():
                import subprocess
                FF = __import__('imageio_ffmpeg').get_ffmpeg_exe()
                subprocess.run([FF, '-y', '-v', 'error', '-i', str(WO / f"{ln['stem']}.mp3"), '-ac', '1', '-ar', str(SR), str(wav)], check=True)
        x, sr = sf.read(wav, dtype='float32')
        if x.ndim > 1:
            x = x.mean(axis=1)
        if sr != SR:
            n_new = int(round(len(x) * SR / sr))
            x = np.interp(np.linspace(0, len(x) - 1, n_new), np.arange(len(x)), x).astype(np.float32)
            sr = SR
        # remove edge silence (threshold -42 dB), keep 15 ms padding
        env = np.abs(x)
        idx = np.where(env > 10 ** (-42 / 20))[0]
        if len(idx):
            a = max(0, idx[0] - int(0.015 * SR))
            b = min(len(x), idx[-1] + int(0.03 * SR))
            x = x[a:b]
        x = x / max(1e-6, np.max(np.abs(x))) * 0.85
        # light voice processing: highpass 70 Hz, presence lift, gentle compression
        x = hp(x, 75, 2)
        pres = bp(x, 2200, 5200, 2)
        x = x + 0.18 * pres
        # compressor (simple envelope follower)
        envf = np.abs(x)
        envf = lp(envf, 25, 2)
        gr = np.where(envf > 0.18, 0.18 / np.maximum(envf, 1e-6) ** 0.42, 1.0)
        x = x * gr
        x = x / max(1e-6, np.max(np.abs(x))) * 0.86
        add(voice, ln['start'], x.astype(np.float64))
    # speech activity mask: envelope > threshold, dilated
    env = np.abs(voice)
    env = lp(env, 18, 2)
    mask = (env > 0.02).astype(float)
    k = int(0.28 * SR)
    ker = np.ones(k) / k
    mask = np.clip(np.convolve(mask, ker, mode='same') * 2.2, 0, 1)
    return voice, mask


# ------------------------------------------------------------------ music (original lo-fi chamber, 84 BPM, D minor)
def compose_music():
    bpm = 84.0
    beat = 60.0 / bpm
    bar = beat * 4
    out = np.zeros(N)
    # felt-piano-ish pluck: additive sine with fast decay + slight inharmonic ring
    def note(freq, dur=1.6, amp=0.5, soft=True):
        n = int(dur * SR)
        t = np.arange(n) / SR
        env = np.clip(t / 0.012, 0, 1) * np.exp(-t / (0.42 if soft else 0.25))
        y = np.sin(2 * math.pi * freq * t) * 0.62
        y += np.sin(2 * math.pi * freq * 2.001 * t) * 0.20 * np.exp(-t / 0.22)
        y += np.sin(2 * math.pi * freq * 3.002 * t) * 0.09 * np.exp(-t / 0.12)
        y += np.sin(2 * math.pi * freq * 4.01 * t) * 0.04 * np.exp(-t / 0.07)
        # felt thump
        y += lp(RNG.standard_normal(n), 420) * 0.10 * np.exp(-t / 0.02)
        return y * env * amp

    def pizz(freq, dur=0.55, amp=0.4):
        n = int(dur * SR)
        t = np.arange(n) / SR
        env = np.clip(t / 0.004, 0, 1) * np.exp(-t / 0.13)
        y = np.sin(2 * math.pi * freq * t) + 0.5 * np.sin(2 * math.pi * freq * 2 * t + 0.3) + 0.28 * np.sin(2 * math.pi * freq * 3 * t)
        y = lp(y, 2400)
        return y * env * amp

    def pad(freq, dur, amp=0.12):
        n = int(dur * SR)
        t = np.arange(n) / SR
        env = np.clip(t / 1.2, 0, 1) * np.clip((dur - t) / 1.2, 0, 1)
        y = np.zeros(n)
        for det, a in ((0.997, 0.4), (1.0, 0.5), (1.004, 0.4), (2.0, 0.12)):
            y += np.sin(2 * math.pi * freq * det * t + RNG.uniform(0, 6)) * a
        y = lp(y, 900)
        return y * env * amp

    # D minor: i - VI - III - VII  (Dm, Bb, F, C)
    prog_chords = [
        [146.83, 174.61, 220.00],   # Dm  (D3 F3 A3)
        [116.54, 146.83, 174.61],   # Bb  (Bb2 D3 F3)
        [130.81, 164.81, 196.00],   # C/E-ish (C3 E3 G3)
        [130.81, 164.81, 196.00],   # C
    ]
    melody = [
        # (beat offset in 4-bar phrase, freq, amp)
        (0.0, 440.00, 0.30), (1.5, 523.25, 0.24), (2.5, 587.33, 0.26), (3.5, 523.25, 0.20),
        (4.0, 466.16, 0.26), (5.5, 440.00, 0.22), (6.5, 349.23, 0.24), (7.5, 392.00, 0.18),
        (8.0, 440.00, 0.28), (9.0, 523.25, 0.22), (10.5, 659.25, 0.24), (11.5, 587.33, 0.20),
        (12.0, 523.25, 0.24), (13.5, 493.88, 0.22), (14.5, 440.00, 0.26),
    ]
    phrase_bars = 4
    phrase_len = phrase_bars * bar
    n_phrases = int(math.ceil(DURATION / phrase_len)) + 1
    for ph in range(n_phrases):
        t_ph = ph * phrase_len
        # chords pad + root plucks
        for ci, ch in enumerate(prog_chords):
            t0 = t_ph + ci * bar
            for f in ch:
                add(out, t0, pad(f, bar * 1.08, 0.055))
            add(out, t0, note(ch[0] / 2, 2.2, 0.36, soft=True))       # bass root
            add(out, t0 + beat * 2, note(ch[0] / 2, 1.6, 0.20, soft=True))
            # gentle arpeggio
            for k, f in enumerate(ch):
                add(out, t0 + beat * (0.5 + k * 1.0), pizz(f * 2, 0.5, 0.14))
            add(out, t0 + beat * 3.5, pizz(ch[2] * 2, 0.4, 0.10))
        # melody (only after the first 2.6 s: cold open has no music before the hook line)
        for (bo, f, a) in melody:
            t0 = t_ph + bo * beat
            if t0 < 3.4 or t0 > 38.0:
                continue
            add(out, t0, note(f, 1.8, a * 0.82, soft=True))
            add(out, t0 + 0.01, reverb_tail(note(f, 1.2, a * 0.20, soft=True), 1.4, 0.3, seed=5)[: int(1.6 * SR)])
    # vinyl crackle + soft hiss
    hiss = lp(RNG.standard_normal(N), 5000, 2) * 0.006
    crackle = np.zeros(N)
    for _ in range(int(DURATION * 7)):
        p = int(RNG.uniform(0, N - 900))
        c = RNG.standard_normal(240) * np.exp(-np.arange(240) / 40.0) * RNG.uniform(0.02, 0.07)
        crackle[p:p + 240] += c
    out = out + hiss + bp(crackle, 1200, 7000)
    # gentle lowpass for lo-fi warmth + highpass to avoid mud under voice
    out = lp(hp(out, 60, 2), 6500, 2)
    return out


# ------------------------------------------------------------------ sfx
def sfx_whoosh(dur=0.55):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = RNG.standard_normal(n)
    # sweep bandpass by crossfading 3 fixed bands
    y = bp(noise, 300, 900) * np.clip(1 - t / dur * 1.6, 0, 1)
    y += bp(noise, 700, 2200) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    y += bp(noise, 1500, 5200) * np.clip(t / dur * 1.8, 0, 1) * np.exp(-t * 5)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4
    return y * env


def sfx_pop(f0=760, dur=0.09):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * np.exp(-t * 9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / 0.028) * 0.9


def sfx_tick(dur=0.03):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return bp(RNG.standard_normal(n), 2500, 7000) * np.exp(-t / 0.004) * 0.6


def sfx_click():
    a = sfx_tick(0.025) * 1.2
    n2 = int(0.08 * SR)
    t = np.arange(n2) / SR
    thud = np.sin(2 * np.pi * 180 * t * np.exp(-t * 6)) * np.exp(-t / 0.02) * 0.7
    out = np.zeros(int(0.1 * SR))
    out[: len(a)] += a
    out[: len(thud)] += thud
    return out


def sfx_whoomph(dur=0.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 130 * np.exp(-t * 3.2) + 42
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.clip(t / 0.06, 0, 1) * np.exp(-t / 0.30)
    y = np.sin(ph) * env * 0.9
    y += lp(RNG.standard_normal(n), 500) * env * 0.25
    return y


def sfx_error_blip():
    out = np.zeros(int(0.42 * SR))
    a = sfx_pop(520, 0.12)
    b = sfx_pop(392, 0.16)
    out[: len(a)] = a * 0.8
    i = int(0.13 * SR)
    out[i:i + len(b)] += b * 0.8
    return out


def sfx_success_chime():
    out = np.zeros(int(0.7 * SR))
    for i, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
        n = int(0.45 * SR)
        t = np.arange(n) / SR
        y = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t / 0.12) * 0.5
        add(out, i * 0.045, y)
    return out


def sfx_dial_turn(dur=2.8):
    n = int(dur * SR)
    t = np.arange(n) / SR
    # ratchet: rising rate ticks
    out = np.zeros(n)
    pos = 0.0
    rate = 10.0
    while pos < dur:
        k = sfx_tick(0.02) * (0.35 + 0.35 * pos / dur)
        add(out, pos, k)
        pos += 1.0 / rate
        rate += 6.0 / dur * 0.35
    hum = np.sin(2 * np.pi * (160 + 120 * t / dur) * t) * 0.05 * np.sin(np.pi * np.clip(t / dur, 0, 1))
    return out + hum


def sfx_riser(dur=2.1):
    n = int(dur * SR)
    t = np.arange(n) / SR
    p = t / dur
    f = 55 * (2 ** (p * 2.2))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) * 0.42 + np.sin(ph * 2.01) * 0.16
    noise = bp(RNG.standard_normal(n), 400, 4500) * (p ** 2.4) * 0.34
    env = np.clip(p * 1.1, 0, 1) ** 1.8
    out = (tone + noise) * env
    out[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
    return out


def sfx_crack_snap():
    n = int(0.55 * SR)
    out = np.zeros(n)
    t = np.arange(int(0.09 * SR)) / SR
    snap = bp(RNG.standard_normal(len(t)), 900, 5200) * np.exp(-t / 0.012) * 1.4
    thud = np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.035) * 0.9
    out[: len(snap)] += snap + thud
    # wood creak tail
    n2 = int(0.4 * SR)
    t2 = np.arange(n2) / SR
    creak = bp(RNG.standard_normal(n2), 350, 1100) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t2)) * np.exp(-t2 / 0.14) * 0.35
    out[int(0.07 * SR): int(0.07 * SR) + n2] += creak
    return out


def sfx_boom():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    f = 62 * np.exp(-t * 1.1) + 34
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t / 0.55) * 1.0
    y += lp(RNG.standard_normal(n), 700) * np.exp(-t / 0.20) * 0.5
    y += np.sin(2 * np.pi * 46 * t) * np.exp(-t / 0.9) * 0.5
    return y


def sfx_debris(dur=1.1):
    n = int(dur * SR)
    out = np.zeros(n)
    for _ in range(22):
        p = RNG.uniform(0, dur - 0.1)
        k = bp(RNG.standard_normal(int(0.04 * SR)), 1800, 6500) * np.exp(-np.arange(int(0.04 * SR)) / (0.006 * SR)) * RNG.uniform(0.2, 0.6)
        add(out, p, k)
    return out


def sfx_title_hit():
    n = int(2.4 * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 55 * t) * np.exp(-t / 0.6) * 0.9
    y += np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.4) * 0.45
    y += np.sin(2 * np.pi * 220 * t) * np.exp(-t / 0.25) * 0.2
    y += lp(RNG.standard_normal(n), 900) * np.exp(-t / 0.05) * 0.5
    return reverb_tail(y, 2.2, 0.35, seed=9)[:n]


def sfx_title_tail(dur=4.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f, a in ((293.66, 0.5), (440.0, 0.35), (587.33, 0.25), (880.0, 0.12)):
        y += np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) * a
    env = np.clip(t / 0.8, 0, 1) * np.exp(-t / 1.6)
    return lp(y, 1600) * env * 0.25


def build_music_with_crisis(music):
    # crisis drone: 30.6 → 41.0 s, low detuned saws + heartbeat 60 bpm
    t = t_axis()
    crisis_env = np.clip((t - 30.4) / 1.6, 0, 1) * np.clip((41.2 - t) / 0.8, 0, 1)
    drone = np.zeros(N)
    for f, a in ((36.71, 0.5), (73.42, 0.4), (38.2, 0.3), (110.0, 0.15)):
        ph = 2 * np.pi * f * t
        saw = sum(np.sin(ph * k) / k for k in range(1, 7))
        drone += saw * a
    drone = lp(drone, 260, 2) * (0.55 + 0.25 * np.sin(2 * np.pi * 0.17 * t))
    drone = hp(drone, 28, 2)
    music = music * (1 - 0.55 * crisis_env)  # music recedes under crisis
    # heartbeat pulses (60 bpm)
    hb = np.zeros(N)
    bt = 32.4
    while bt < 41.0:
        n = int(0.26 * SR)
        tt = np.arange(n) / SR
        thump = (np.sin(2 * np.pi * 52 * tt * np.exp(-tt * 3)) * np.exp(-tt / 0.09) * 0.8)
        add(hb, bt, thump)
        add(hb, bt + 0.16, thump * 0.55)
        bt += 1.0
    hb_env = np.clip((t - 32.0) / 0.8, 0, 1) * np.clip((41.2 - t) / 0.6, 0, 1)
    return music + drone * crisis_env * 0.55 + hb * hb_env


def _mixinto(a, b, at=0.0):
    n = max(len(a), int(at * SR) + len(b))
    out = np.zeros(n)
    out[: len(a)] += a
    i = int(at * SR)
    out[i:i + len(b)] += b
    return out


def build_sfx():
    out = np.zeros(N)
    table = {
        'whoosh': (0.55, sfx_whoosh(), -12),
        'ui_in': (0.6, _mixinto(reverb_tail(sfx_whoosh(0.45), 0.8, 0.2) * 0.8, sfx_pop(520, 0.12) * 0.7, 0.05), -14),
        'pop': (0.1, sfx_pop(), -16),
        'pop_soft': (0.1, sfx_pop(620), -16),
        'typing_start': (2.9, None, -20),
        'click': (0.1, sfx_click(), -10),
        'tick_loop': (3.4, None, -22),
        'cut_soft': (0.25, sfx_whoosh(0.3) * 0.7, -20),
        'whoomph': (0.8, sfx_whoomph(), -13),
        'error_blip': (0.42, sfx_error_blip(), -14),
        'success_chime': (0.7, sfx_success_chime(), -15),
        'dial_turn': (2.8, sfx_dial_turn(), -20),
        'riser': (2.1, sfx_riser(), -13),
        'drone_in': (1.0, sfx_whoomph(1.0) * 0.6, -16),
        'slowmo_lowpass': (4.0, sfx_whoosh(4.0) * 0.5, -12),
        'heartbeat': (1.0, None, -18),
        'crack_snap': (0.55, sfx_crack_snap(), -10),
        'boom': (1.6, sfx_boom(), -8),
        'debris': (1.1, sfx_debris(), -14),
        'title_hit': (2.4, sfx_title_hit(), -9),
        'title_tail': (4.5, sfx_title_tail(), -14),
        'room_tone': (0.0, None, -34),
    }
    # typing clicks during the composer typing window (8.35 → 8.35 + 29/13)
    for k in range(30):
        tt = 8.35 + k / 13.0
        if tt < 11.8:
            add(out, tt, sfx_tick(0.02) * RNG.uniform(0.5, 0.9), 10 ** (-19 / 20))
    # thinking ticks 14.35 → 17.5 (accelerating slightly)
    tt = 14.35
    step = 0.26
    while tt < 17.5:
        add(out, tt, sfx_tick(0.015) * 0.8, 10 ** (-23 / 20))
        tt += step
        step = max(0.12, step * 0.96)
    for (t0, name, gain_db) in SFX_CUES:
        dur, sig, db = table[name]
        if sig is None:
            continue
        g = 10 ** (gain_db / 20)
        if name == 'riser':
            add(out, max(0, t0 + 2.1 - dur), sig, g)  # riser ends exactly on its cue time
        else:
            add(out, t0, sig, g)
    return out


def main():
    voice, speech_mask = load_voice()
    music = compose_music()
    music = build_music_with_crisis(music)
    # sidechain ducking: music -7 dB while voice is active (plus a constant low bed level)
    duck = 1.0 - 0.58 * speech_mask
    music_bed = music * duck * 10 ** (-15.5 / 20)
    t = t_axis()
    # room tone: brown-ish noise bed
    rt = lp(RNG.standard_normal(N), 240, 2) * 1.0
    rt = hp(rt, 40)
    rt_env = np.clip((t - 0.1) / 0.5, 0, 1)
    room_tone = rt * rt_env * 10 ** (-30 / 20)
    sfx = build_sfx()
    # slow-mo muffle on the whole bed during 32.4–36.4: lowpass the music+room there
    slow_env = np.clip((t - 32.3) / 0.3, 0, 1) * np.clip((36.5 - t) / 0.3, 0, 1)
    bed_lp = lp(music_bed + room_tone, 700, 2)
    bed = (music_bed + room_tone) * (1 - slow_env) + bed_lp * slow_env

    mix = voice + bed + sfx
    # fade out at the very end
    fade = np.clip((DURATION - t) / 0.6, 0, 1)
    mix = mix * fade
    # master: remove DC, gentle highpass, loudness normalize to -16 LUFS, true-peak safety
    mix = hp(mix, 28, 2)
    meter = pyln.Meter(SR)
    # NOTE: the file is dual-mono stereo, so measure the 2-channel signal (mono measures 3 dB lower)
    mix_st = np.stack([mix, mix], axis=1)
    lufs = meter.integrated_loudness(mix_st)
    mix = mix * (10 ** ((-16.0 - lufs) / 20))
    # soft limiter for true peak <= -1.5 dBTP
    tp = np.max(np.abs(mix))
    ceiling = 10 ** (-1.5 / 20)
    if tp > ceiling * 0.8:
        # soft knee limiter
        thr = ceiling * 0.75
        over_ = np.abs(mix) > thr
        mix[over_] = np.sign(mix[over_]) * (thr + (ceiling - thr) * np.tanh((np.abs(mix[over_]) - thr) / (ceiling - thr)))
    for _ in range(3):
        lufs2 = meter.integrated_loudness(mix)
        if abs(-16.0 - lufs2) < 0.15:
            break
        g = 10 ** ((-16.0 - lufs2) / 20)
        cand = mix * g
        if np.max(np.abs(cand)) > ceiling:
            break
        mix = cand
    # iterative gain + soft-knee limiter until -16.0 LUFS (stereo) is met with peak <= -1.6 dBFS
    ceiling = 10 ** (-1.6 / 20)
    for _ in range(8):
        lufs2 = meter.integrated_loudness(np.stack([mix, mix], axis=1))
        if abs(-16.0 - lufs2) < 0.12:
            break
        mix = mix * 10 ** ((-16.0 - lufs2) / 20)
        thr = ceiling * 0.72
        over_ = np.abs(mix) > thr
        mix[over_] = np.sign(mix[over_]) * (thr + (ceiling - thr) * np.tanh((np.abs(mix[over_]) - thr) / (ceiling - thr)))
    lufs2 = meter.integrated_loudness(np.stack([mix, mix], axis=1))
    print(f'pre-master {lufs:.2f} LUFS -> mastered {lufs2:.2f} LUFS, peak {np.max(np.abs(mix)):.3f} ({20*np.log10(np.max(np.abs(mix))):.2f} dBFS)')
    # write stereo (slight width on bed: keep mono-compatible: L=R for voice, slight stereo on bed)
    stereo = np.stack([mix, mix], axis=1).astype(np.float32)
    sf.write(OUT / 'mix.wav', stereo, SR, subtype='PCM_16')
    sf.write(OUT / 'voice.wav', voice.astype(np.float32), SR, subtype='PCM_16')
    sf.write(OUT / 'bed.wav', (bed * 1.0).astype(np.float32), SR, subtype='PCM_16')
    sf.write(OUT / 'sfx.wav', sfx.astype(np.float32), SR, subtype='PCM_16')
    np.save(OUT / 'speech_mask.npy', speech_mask)
    print('wrote', OUT / 'mix.wav')


if __name__ == '__main__':
    main()
