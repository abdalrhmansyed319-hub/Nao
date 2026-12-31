"""Easing / interpolation helpers — Python port of the skill's easing.ts (same curves)."""
from __future__ import annotations
import math


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


clamp01 = lambda x: clamp(x, 0.0, 1.0)
lerp = lambda a, b, t: a + (b - a) * t


def cubic_bezier(x1: float, y1: float, x2: float, y2: float):
    cx, bx, ax = 3 * x1, 3 * (x2 - x1) - 3 * x1, 1 - 3 * x1 - (3 * (x2 - x1) - 3 * x1)
    cy, by, ay = 3 * y1, 3 * (y2 - y1) - 3 * y1, 1 - 3 * y1 - (3 * (y2 - y1) - 3 * y1)

    def sx(t):
        return ((ax * t + bx) * t + cx) * t

    def sy(t):
        return ((ay * t + by) * t + cy) * t

    def dx(t):
        return (3 * ax * t + 2 * bx) * t + cx

    def fn(x):
        if x <= 0:
            return 0.0
        if x >= 1:
            return 1.0
        t = x
        for _ in range(8):
            err = sx(t) - x
            if abs(err) < 1e-6:
                return sy(t)
            d = dx(t)
            if abs(d) < 1e-6:
                break
            t -= err / d
        lo, hi = 0.0, 1.0
        t = x
        for _ in range(40):
            v = sx(t)
            if abs(v - x) < 1e-6:
                break
            if x > v:
                lo = t
            else:
                hi = t
            t = (hi - lo) / 2 + lo
            if hi - lo < 1e-7:
                break
        return sy(t)

    return fn


EASE = {
    'linear': lambda t: t,
    'outBack': cubic_bezier(0.34, 1.56, 0.64, 1),
    'outBackSoft': cubic_bezier(0.30, 1.25, 0.50, 1),
    'inOut': cubic_bezier(0.45, 0.0, 0.55, 1),
    'inOutStrong': cubic_bezier(0.65, 0.0, 0.35, 1),
    'outCubic': cubic_bezier(0.33, 1.0, 0.68, 1),
    'outExpo': cubic_bezier(0.16, 1.0, 0.30, 1),
    'inCubic': cubic_bezier(0.32, 0.0, 0.67, 0),
}


def prog(t: float, start: float, dur: float, ease='linear') -> float:
    """Normalised eased progress of t inside [start, start+dur]."""
    f = EASE[ease] if isinstance(ease, str) else ease
    if dur <= 0:
        return 1.0 if t >= start else 0.0
    return f(clamp01((t - start) / dur))


def spring(t: float, stiffness=170.0, damping=15.0, mass=1.0) -> float:
    if t <= 0:
        return 0.0
    w0 = math.sqrt(stiffness / mass)
    zeta = damping / (2 * math.sqrt(stiffness * mass))
    if zeta < 1:
        wd = w0 * math.sqrt(1 - zeta * zeta)
        return 1 - math.exp(-zeta * w0 * t) * (math.cos(wd * t) + (zeta * w0 / wd) * math.sin(wd * t))
    return 1 - math.exp(-w0 * t) * (1 + w0 * t)


def keyframes(t: float, keys, ease='inOut') -> float:
    """keys: [(time, value)] or [(time, value, ease)]."""
    if not keys:
        return 0.0
    if t <= keys[0][0]:
        return keys[0][1]
    for i in range(1, len(keys)):
        a, b = keys[i - 1], keys[i]
        if t <= b[0]:
            e = b[2] if len(b) > 2 else ease
            return lerp(a[1], b[1], prog(t, a[0], b[0] - a[0], e))
    return keys[-1][1]


def noise1(x: float, seed: int = 0) -> float:
    """Cheap smooth 1-D noise in [-1, 1] (deterministic)."""
    def s(n):
        v = math.sin(n * 12.9898 + seed * 78.233) * 43758.5453
        return (v - math.floor(v)) * 2 - 1
    i = math.floor(x)
    f = x - i
    u = f * f * (3 - 2 * f)
    return s(i) + (s(i + 1) - s(i)) * u


def smoothstep(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = clamp01((x - a) / (b - a))
    return t * t * (3 - 2 * t)
