"""motion.py — fluid animation layer for the 3D hero (no hinges: all channels are continuous curves).

Everything here is a pure function of time, so frames can be rendered in any order / in parallel.

  MotionState fields (all continuous):
    expr, expr2, expr_w      expression + blend (e.g. sleepy -> smug)
    viseme, mouth_open       lip-sync (from the voice track envelope/phoneme estimate)
    blink                    0..1 eyelid (auto-blink + micro-blinks, smooth attack/release)
    turn, nod, tilt          head yaw (deg, relative to facing), nod (deg +), tilt (deg roll)
    look                     (x, y) eye gaze
    sway                     (lateral_deg, forward_deg) body sway
    breath                   0..1 breathing cycle (chest)
    twist                    deg shoulder twist
    lean                     deg torso lean back
    typing                   (phase, amp) or None
    float_y                  crisis levitation
"""
from __future__ import annotations
import math
from functools import lru_cache

import numpy as np

FPS = 30
DURATION = 47.5


# ------------------------------------------------------------------ math helpers
def smoothstep(x, a, b):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def smootherstep(x, a, b):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def spring(x, w0=14.0, zeta=0.62):
    """Normalised step response of an under-damped spring (0->1, slight overshoot)."""
    if x <= 0.0:
        return 0.0
    wd = w0 * math.sqrt(max(1e-6, 1.0 - zeta * zeta))
    return 1.0 - math.exp(-zeta * w0 * x) * (math.cos(wd * x) + (zeta * w0 / wd) * math.sin(wd * x))


def ease_back(x):
    """easeOutBack on 0..1"""
    t = min(1.0, max(0.0, x))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def keys(ks, t):
    """Smooth piecewise eval over [(t, value), ...] with smoothstep between keys; Catmull-Rom when 4+ keys."""
    if t <= ks[0][0]:
        return float(ks[0][1])
    if t >= ks[-1][0]:
        return float(ks[-1][1])
    for i in range(len(ks) - 1):
        t0, v0 = ks[i]
        t1, v1 = ks[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            # C1 Hermite with finite-difference tangents (clamped) -> smooth, no velocity jumps
            def slope(j):
                if j <= 0:
                    return (ks[1][1] - ks[0][1]) / max(1e-9, ks[1][0] - ks[0][0]) * 0.0
                if j >= len(ks) - 1:
                    return (ks[-1][1] - ks[-2][1]) / max(1e-9, ks[-1][0] - ks[-2][0]) * 0.0
                return 0.5 * ((ks[j + 1][1] - ks[j][1]) / max(1e-9, ks[j + 1][0] - ks[j][0]) +
                              (ks[j][1] - ks[j - 1][1]) / max(1e-9, ks[j][0] - ks[j - 1][0]))
            m0 = slope(i) * (t1 - t0)
            m1 = slope(i + 1) * (t1 - t0)
            h00 = 2 * u ** 3 - 3 * u ** 2 + 1
            h10 = u ** 3 - 2 * u ** 2 + u
            h01 = -2 * u ** 3 + 3 * u ** 2
            h11 = u ** 3 - u ** 2
            return h00 * v0 + h10 * m0 + h01 * v1 + h11 * m1
    return float(ks[-1][1])


def wobble(t, seed=0.0, f1=0.31, f2=0.713, f3=1.37, a1=1.0, a2=0.6, a3=0.35):
    """Smooth pseudo-random drift in about [-1, 1] (sum of incommensurate sines, never noisy)."""
    return (a1 * math.sin(t * f1 * 2 * math.pi + seed * 1.7) +
            a2 * math.sin(t * f2 * 2 * math.pi + seed * 3.1 + 1.3) +
            a3 * math.sin(t * f3 * 2 * math.pi + seed * 5.3 + 2.7)) / (a1 + a2 + a3)


# ------------------------------------------------------------------ lip-sync from the actual voice track
@lru_cache(maxsize=1)
def _voice_env():
    """Per-frame (30 fps) low-band/high-band envelopes of the voice track for viseme driving."""
    from pathlib import Path
    import soundfile as sf
    from scipy.signal import butter, sosfilt
    p = Path(__file__).resolve().parent.parent / 'build' / 'audio' / 'voice.wav'
    if not p.exists():
        return np.zeros(int(DURATION * FPS) + 2, np.float32), np.zeros(int(DURATION * FPS) + 2, np.float32)
    x, sr = sf.read(str(p), dtype='float32')
    if x.ndim > 1:
        x = x.mean(axis=1)
    # split into low (vowels a/o/u -> ~300-1200 Hz) / high (e/f/s -> 2-5 kHz) bands
    lo = sosfilt(butter(2, [250 / (sr / 2), 1100 / (sr / 2)], btype='band', output='sos'), x)
    hi = sosfilt(butter(2, [2000 / (sr / 2), 5200 / (sr / 2)], btype='band', output='sos'), x)
    hop = sr // FPS
    n = len(x) // hop
    def env(sig):
        e = np.array([np.sqrt(np.mean(sig[i * hop:(i + 1) * hop] ** 2)) for i in range(n)], np.float32)
        return e
    elo, ehi = env(lo), env(hi)
    eall = env(x)
    eall = eall / (np.percentile(eall, 98) + 1e-9)
    elo = elo / (np.percentile(elo, 98) + 1e-9)
    ehi = ehi / (np.percentile(ehi, 98) + 1e-9)
    # smooth (attack fast, release slow) so mouth never flickers
    out = np.zeros((3, n), np.float32)
    for k, arr in enumerate((eall, elo, ehi)):
        acc = 0.0
        for i in range(n):
            v = min(1.0, max(0.0, float(arr[i])))
            acc = v if v > acc else acc * 0.55 + v * 0.45
            out[k, i] = acc
    return out


def voice_at(t):
    """(activity, low_band, high_band) at time t (30 fps tables, linearly interpolated)."""
    env = _voice_env()
    n = env.shape[1]
    f = t * FPS
    i = int(f)
    if i < 0 or i >= n - 1:
        return 0.0, 0.0, 0.0
    fr = f - i
    return tuple(float(env[k, i] * (1 - fr) + env[k, i + 1] * fr) for k in range(3))


def lipsync(t, gain=1.0):
    """Return (viseme, mouth_open) from the voice track: band energies -> vowel/consonant family."""
    act, lo, hi = voice_at(t)
    act *= gain
    if act < 0.05:
        return 'rest', 0.0
    # syllable rhythm: the mouth opens on vowel peaks and closes between them (m/f) — use the local slope
    act_prev = voice_at(t - 0.055)[0] * gain
    act_next = voice_at(t + 0.055)[0] * gain
    open_amt = min(1.0, max(0.0, (act - 0.05) * 1.35))
    falling = act < act_prev * 0.88 and act > act_next * 1.02
    low_act = act < 0.17
    # nasal / labial closure: low activity OR falling edge with weak high band
    if low_act or (falling and open_amt < 0.30 and hi < lo * 0.75):
        return 'm', max(0.0, open_amt - 0.08)
    if hi > lo * 1.20 and hi > 0.30:
        vis = 'e' if open_amt > 0.34 else 'f'
    elif lo > 0.50 and open_amt > 0.55:
        vis = 'a'
    elif lo > 0.36:
        vis = 'o' if open_amt > 0.38 else 'u'
    elif hi > lo * 0.9:
        vis = 'e'
    else:
        vis = 'a' if open_amt > 0.3 else 'u'
    return vis, open_amt


# ------------------------------------------------------------------ blink: natural, irregular, continuous
def blink_curve(t):
    """Continuous eyelid closure 0..1: a few natural blinks + occasional double-blink.

    Each blink: 70 ms close, 30 ms hold, 140 ms open (asymmetric, like a real blink).
    """
    times = [1.35, 4.05, 6.9, 9.8, 13.1, 16.4, 23.15, 23.44, 27.4, 30.6, 33.2, 35.85, 36.62, 38.78, 40.62]
    v = 0.0
    for bt in times:
        d = t - bt
        if -0.02 <= d < 0.26:
            if d < 0.075:
                c = smoothstep(d, 0.0, 0.075)
            elif d < 0.105:
                c = 1.0
            else:
                c = 1.0 - smootherstep(d, 0.105, 0.245)
            v = max(v, c)
    # slow, lazy blink for the sleepy/smug shots (longer, half-lidded close — feels weighty)
    for bt in (20.35, 24.05):
        d = t - bt
        if -0.02 <= d < 0.48:
            if d < 0.16:
                c = 0.92 * smoothstep(d, 0.0, 0.16)
            elif d < 0.22:
                c = 0.92
            else:
                c = 0.92 * (1.0 - smootherstep(d, 0.22, 0.46))
            v = max(v, c)
    # eyelid micro-drift (eyes never perfectly still)
    v = min(1.0, max(0.0, v + 0.012 * (math.sin(t * 2.1) * 0.5 + 0.5)))
    return v


# ------------------------------------------------------------------ per-shot acting curves
def _shot_a1(tl, dur, t):
    """Establishing shot: typing, turns head to camera on the narration hook, half-smile, keeps typing."""
    tr = keys([(0.0, -6.0), (0.9, -8.0), (2.05, 54.0), (2.9, 47.0), (5.6, 44.0)], tl)
    # the turn is a clean arc: head leads, then the shoulders follow a beat later
    turn = keys([(0.0, -6.0), (0.85, -9.0), (1.55, 6.0), (2.15, 44.0), (2.55, 54.0), (3.2, 47.5), (5.6, 44.5)], tl)
    nod = keys([(0.0, 12.0), (0.8, 9.0), (1.7, 6.0), (2.2, 4.0), (5.6, 5.0)], tl) + 1.4 * math.sin(t * 0.9)
    tilt = keys([(0.0, 0.0), (1.2, -2.0), (2.1, 3.5), (3.0, 0.0), (5.6, -1.5)], tl) + 1.2 * math.sin(t * 0.7 + 0.5)
    sway_x = 1.9 * wobble(t, 0.3, 0.22, 0.47) + keys([(0.0, 0.0), (1.6, 0.0), (2.5, 2.2), (5.6, 1.4)], tl)
    sway_f = keys([(0.0, 0.0), (1.5, 0.0), (2.5, 2.6), (5.6, 1.6)], tl)      # leans in toward camera
    twist = keys([(0.0, -4.0), (0.9, -5.0), (2.4, 6.0), (5.6, 4.0)], tl)
    typing_amp = keys([(0.0, 1.0), (1.7, 1.0), (2.35, 0.0), (5.6, 0.0)], tl)
    # small smile appears after the line lands
    expr_w = smoothstep(tl, 2.9, 3.9) * 0.85
    return dict(
        expr='neutral', expr2='smug', expr_w=expr_w,
        turn=turn, nod=nod, tilt=tilt, look=(keys([(0.0, 0.35), (1.3, 0.35), (2.2, 0.12), (5.6, 0.06)], tl),
                                        keys([(0.0, -0.10), (1.3, -0.10), (2.2, -0.12), (5.6, -0.10)], tl)),
        sway=(sway_x, sway_f), twist=twist, breath=0.5 + 0.5 * math.sin(t * 2 * math.pi / 3.6),
        typing=(t, typing_amp) if typing_amp > 0.01 else None,
        head_lead=(0.0, 0.0),
    )


def _shot_a2(tl, dur, t):
    """Medium shot: says "تمّ." — lip-sync, then deadpan calm, then the smug look settles in."""
    nod = keys([(0.0, -1.0), (0.30, 5.5), (0.55, -3.5), (0.95, -2.0), (1.5, -2.6), (2.0, -2.2)], tl) + 1.1 * math.sin(t * 1.0)
    turn = keys([(0.0, 108.0), (0.40, 113.0), (0.95, 118.0), (1.6, 121.0), (2.0, 122.5)], tl)
    tilt = keys([(0.0, 0.0), (0.30, -2.8), (0.75, 1.8), (1.2, -1.2), (1.7, 0.9), (2.0, 0.4)], tl)
    sway_x = 1.3 * wobble(t, 1.7, 0.25, 0.51) + keys([(0.0, 0.0), (0.4, 1.4), (1.2, 0.0), (2.0, 0.0)], tl)
    sway_f = 0.9 * wobble(t, 2.3, 0.19, 0.43) + keys([(0.0, 1.5), (0.45, 3.0), (1.3, 0.6), (2.0, 0.5)], tl)
    return dict(
        expr='smug', expr2='smug', expr_w=0.0,
        turn=turn, nod=nod, tilt=tilt, look=(0.02, 0.0),
        sway=(sway_x, sway_f), twist=keys([(0.0, 5.0), (0.4, 7.0), (1.3, 2.0), (2.0, 2.5)], tl),
        breath=0.5 + 0.5 * math.sin(t * 2 * math.pi / 3.2),
        brow_lift=keys([(0.0, 0.0), (0.28, 0.07), (0.7, 0.02), (1.3, 0.0), (2.0, 0.0)], tl),
    )


def _shot_a3(tl, dur, t):
    """Deadpan: the look of 'really?' — head tilts slowly, brows drop, gaze flicks down then to camera."""
    turn = keys([(0.0, 122.0), (0.5, 120.0), (1.1, 116.0), (1.6, 118.0)], tl)
    nod = keys([(0.0, -2.0), (0.4, 2.5), (0.9, 4.5), (1.6, 3.5)], tl) + 0.8 * math.sin(t * 1.1)
    tilt = keys([(0.0, 0.0), (0.7, -4.5), (1.6, -3.0)], tl)
    return dict(
        expr='sleepy', expr2='sleepy', expr_w=0.0,
        turn=turn, nod=nod, tilt=tilt,
        look=(keys([(0.0, 0.10), (0.8, 0.0), (1.6, 0.02)], tl), keys([(0.0, 0.15), (0.6, 0.05), (1.6, 0.08)], tl)),
        sway=(1.0 * wobble(t, 3.1, 0.23, 0.49), 0.7 * wobble(t, 3.9, 0.17, 0.41)),
        twist=keys([(0.0, 2.0), (1.6, 0.0)], tl), breath=0.5 + 0.5 * math.sin(t * 2 * math.pi / 3.8),
        brow_lift=keys([(0.0, 0.0), (0.6, -0.02), (1.6, -0.03)], tl),
    )


def _shot_a4(tl, dur, t):
    """Warning beat: worried, glancing at the screen then back over the shoulder; shoulders rise."""
    turn = keys([(0.0, 44.0), (0.35, 78.0), (0.85, 62.0), (1.4, 70.0)], tl)
    nod = keys([(0.0, 8.0), (0.5, 4.0), (1.4, 5.0)], tl)
    tilt = keys([(0.0, 2.0), (0.7, -3.0), (1.4, -1.0)], tl)
    return dict(
        expr='worried', expr2='worried', expr_w=0.0,
        turn=turn, nod=nod, tilt=tilt,
        look=(keys([(0.0, -0.25), (0.55, 0.10), (1.4, 0.05)], tl), keys([(0.0, -0.10), (0.55, -0.15), (1.4, -0.12)], tl)),
        sway=(1.4 * wobble(t, 4.3, 0.27, 0.53), -2.0 + 1.0 * wobble(t, 4.9, 0.21, 0.45)),
        twist=keys([(0.0, -3.0), (0.6, 3.0), (1.4, 1.0)], tl),
        breath=0.5 + 0.5 * math.sin(t * 2 * math.pi / 2.6),
        typing=(t, keys([(0.0, 0.9), (0.5, 0.5), (1.2, 0.2), (1.4, 0.15)], tl)),
        brow_lift=keys([(0.0, 0.03), (0.6, 0.06), (1.4, 0.05)], tl),
    )


def _shot_a6(tl, dur, t):
    """Crisis: shock, body floats up, arms drift outward, head cranes back, whole body sways slowly."""
    fl = smoothstep(tl, 0.15, 1.7)
    turn = keys([(0.0, 102.0), (0.45, 94.0), (1.1, 86.0), (2.0, 88.0)], tl)
    nod = keys([(0.0, 0.0), (0.5, -7.0), (1.2, -4.0), (2.0, -5.0)], tl) + 1.2 * math.sin(t * 1.3)
    tilt = keys([(0.0, 0.0), (0.6, 5.0), (1.4, -3.0), (2.0, 2.0)], tl)
    return dict(
        expr='shock', expr2='shock', expr_w=0.0,
        turn=turn, nod=nod, tilt=tilt, look=(0.0, -0.22),
        sway=(2.6 * math.sin(t * 1.5) * (0.4 + 0.6 * fl), 1.6 * math.sin(t * 1.1 + 0.8) * fl),
        twist=2.2 * math.sin(t * 1.2 + 0.4) * fl, breath=0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.9),
        float_y=0.05 * fl, arms='float',
        brow_lift=0.03 * fl,
    )


def _shot_a7(tl, dur, t):
    """Break: stronger float and drift, looking around in alarm; tiny shakes in the body."""
    fl = smoothstep(tl, 0.0, 1.0)
    turn = keys([(0.0, 100.0), (0.5, 92.0), (1.0, 100.0), (1.7, 80.0), (2.6, 86.0)], tl)
    nod = keys([(0.0, -2.0), (0.6, -9.0), (1.3, -4.0), (2.6, -6.0)], tl) + 1.4 * math.sin(t * 1.6)
    tilt = keys([(0.0, 2.0), (0.8, -5.0), (1.6, 4.0), (2.6, -2.0)], tl)
    return dict(
        expr='shock', expr2='worried', expr_w=0.25 + 0.25 * math.sin(t * 2.2),
        turn=turn, nod=nod, tilt=tilt,
        look=(keys([(0.0, 0.15), (0.7, -0.20), (1.5, 0.18), (2.2, -0.05)], tl), keys([(0.0, -0.25), (1.5, -0.18)], tl)),
        sway=(3.4 * math.sin(t * 1.8) * fl, 2.2 * math.sin(t * 1.35 + 0.7) * fl),
        twist=3.0 * math.sin(t * 1.45 + 0.3) * fl, breath=0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.7),
        float_y=0.09 * fl, arms='float',
        brow_lift=0.04 * fl,
    )


_ACTING = {
    'a1-wide': _shot_a1,
    'a2-mid': _shot_a2,
    'a3-deadpan': _shot_a3,
    'a4-sneak': _shot_a4,
    'a6-crisis': _shot_a6,
    'a7-crack': _shot_a7,
}


def motion(shot_id, tl, dur, t):
    """Full continuous motion state for the hero at local shot time `tl` (global time `t`)."""
    fn = _ACTING.get(shot_id)
    st = fn(tl, dur, t) if fn else dict(expr='neutral', expr2='neutral', expr_w=0.0, turn=0.0, nod=0.0, tilt=0.0,
                                       look=(0.0, 0.0), sway=(0.0, 0.0), twist=0.0, breath=0.5)
    st = dict(st)
    # head-lead: head turn gets a slight lag behind the torso sway so motion feels weighty
    # (implemented as a tiny delay of the turn curve)
    tl_lag = max(0.0, tl - 0.06)
    if fn:
        try:
            st_l = fn(tl_lag, dur, t - 0.06)
            st['turn'] = 0.72 * st['turn'] + 0.28 * st_l['turn']
        except Exception:
            pass
    # lip-sync (only while the shot has a talking beat, and never for the 'thinking/closed' expressions)
    vis, op = lipsync(t)
    thinks = st.get('expr') in ('sleepy', 'closed', 'happy') and st.get('expr2') in ('sleepy', 'closed', 'happy', None)
    if shot_id in ('a1-wide', 'a2-mid', 'a4-sneak') and not thinks:
        st['viseme'], st['mouth_open'] = vis, op * (0.9 if shot_id != 'a4-sneak' else 0.6)
    else:
        st['viseme'], st['mouth_open'] = 'rest', 0.0
    st['blink'] = blink_curve(t)
    return st
