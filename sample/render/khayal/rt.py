"""rt.py — analytic ray tracer (numba) for the warm 3D diorama room plates.

Geometry is built from axis-aligned boxes, spheres and vertical cylinders/capsules.
Surfaces use AI-painted textures (wall plaster / floor wood / poster) sampled as
luminance modulation, warm point lights with soft shadows, ambient, depth fog.
"""
from __future__ import annotations
import math
from pathlib import Path

import numpy as np
from numba import njit, prange
from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / 'assets'
PLATES = Path(__file__).resolve().parents[2] / 'build' / 'plates'

# primitive types
BOX, SPHERE, CYL, QUAD = 0, 1, 2, 3  # QUAD: axis-aligned rectangle facing +-x/+-z/+-y

# material fields: albedo(3), spec, emissive(3), pattern, tex_scale_u, tex_scale_v, uv_off_u, uv_off_v, tint_mix, roughness
MAT_FIELDS = 14


def _load_tex(name: str, size=(512, 512)) -> np.ndarray:
    p = ASSETS / 'tex' / name
    im = Image.open(p).convert('RGB').resize(size, Image.LANCZOS)
    return (np.asarray(im, dtype=np.float32) / 255.0).copy()


class Scene:
    def __init__(self):
        self.prims = []      # (type, params(12), mat_idx)
        self.mats = []       # list of dicts
        self.lights = []     # (pos(3), color(3), intensity, range)
        self.textures = []   # list of float32 arrays (H, W, 3) or empty
        self.fog = dict(color=(0.478, 0.29, 0.165), near=9.0, far=30.0)
        self.ambient = (1.0, 0.85, 0.69, 0.30)
        self.bg = (0.10, 0.062, 0.042)

    # ---- materials ----
    def mat(self, albedo, spec=0.05, emissive=(0, 0, 0), pattern=0, tex=0,
            tex_scale=(1.0, 1.0), uv_off=(0.0, 0.0), tint_mix=0.0):
        m = dict(albedo=albedo, spec=spec, emissive=emissive, pattern=pattern, tex=tex,
                 tex_scale=tex_scale, uv_off=uv_off, tint_mix=tint_mix)
        self.mats.append(m)
        return len(self.mats) - 1

    def tex(self, arr):
        self.textures.append(np.ascontiguousarray(arr.astype(np.float32)))
        return len(self.textures) - 1

    # ---- primitives ----
    def box(self, x0, x1, y0, y1, z0, z1, mat):
        self.prims.append((BOX, (x0, x1, y0, y1, z0, z1, 0, 0, 0, 0, 0, 0), mat))

    def sphere(self, cx, cy, cz, r, mat):
        self.prims.append((SPHERE, (cx, cy, cz, r, 0, 0, 0, 0, 0, 0, 0, 0), mat))

    def cyl(self, cx, cz, y0, y1, r, mat, r_top=None):
        rt = r if r_top is None else r_top
        self.prims.append((CYL, (cx, cz, y0, y1, r, rt, 0, 0, 0, 0, 0, 0), mat))

    def quad(self, axis, coord, a0, a1, b0, b1, mat):
        """axis 0: x=coord plane, spans (z=a, y=b); axis 2: z=coord, spans (x=a,y=b); axis 1: y=coord spans (x=a,z=b)."""
        self.prims.append((QUAD, (x__ := 0, axis, coord, a0, a1, b0, b1, 0, 0, 0, 0, 0), mat))

    def light(self, pos, color, intensity, rng=10.0):
        self.lights.append((tuple(pos), tuple(color), float(intensity), float(rng)))


def _pack(sc: Scene):
    n = len(sc.prims)
    p_type = np.zeros(n, dtype=np.int32)
    p_par = np.zeros((n, 12), dtype=np.float64)
    p_mat = np.zeros(n, dtype=np.int32)
    for i, (t, par, m) in enumerate(sc.prims):
        p_type[i] = t
        p_par[i, :len(par)] = par
        p_mat[i] = m
    mats = np.zeros((len(sc.mats), MAT_FIELDS), dtype=np.float64)
    for i, m in enumerate(sc.mats):
        mats[i, 0:3] = m['albedo']
        mats[i, 3] = m['spec']
        mats[i, 4:7] = m['emissive']
        mats[i, 7] = m['pattern']
        mats[i, 8:10] = m['tex_scale']
        mats[i, 10:12] = m['uv_off']
        mats[i, 12] = m['tint_mix']
        mats[i, 13] = m['tex']
    L = len(sc.lights)
    l_pos = np.zeros((L, 3)); l_col = np.zeros((L, 3)); l_int = np.zeros(L); l_rng = np.zeros(L)
    for i, (p, c, it, rg) in enumerate(sc.lights):
        l_pos[i] = p; l_col[i] = c; l_int[i] = it; l_rng[i] = rg
    # textures: flatten into one padded array (N, 512, 512, 3)
    texs = sc.textures if sc.textures else [np.zeros((4, 4, 3), np.float32)]
    th = max(t.shape[0] for t in texs)
    tw = max(t.shape[1] for t in texs)
    T = np.zeros((len(texs), th, tw, 3), dtype=np.float32)
    for i, t in enumerate(texs):
        T[i, :t.shape[0], :t.shape[1]] = t
    return p_type, p_par, p_mat, mats, l_pos, l_col, l_int, l_rng, T


@njit(cache=True, fastmath=True)
def _box_hit(ox, oy, oz, dx, dy, dz, x0, x1, y0, y1, z0, z1):
    """Returns (t, nx, ny, nz) with t=-1 if miss."""
    tmin = -1e30
    tmax = 1e30
    nx = ny = nz = 0.0
    # x
    if abs(dx) < 1e-12:
        if ox < x0 or ox > x1:
            return -1.0, 0.0, 0.0, 0.0
    else:
        inv = 1.0 / dx
        t1 = (x0 - ox) * inv
        t2 = (x1 - ox) * inv
        s = -1.0
        if t1 > t2:
            t1, t2 = t2, t1
            s = 1.0
        if t1 > tmin:
            tmin = t1; nx, ny, nz = s, 0.0, 0.0
        if t2 < tmax:
            tmax = t2
        if tmin > tmax:
            return -1.0, 0.0, 0.0, 0.0
    if abs(dy) < 1e-12:
        if oy < y0 or oy > y1:
            return -1.0, 0.0, 0.0, 0.0
    else:
        inv = 1.0 / dy
        t1 = (y0 - oy) * inv
        t2 = (y1 - oy) * inv
        s = -1.0
        if t1 > t2:
            t1, t2 = t2, t1
            s = 1.0
        if t1 > tmin:
            tmin = t1; nx, ny, nz = 0.0, s, 0.0
        if t2 < tmax:
            tmax = t2
        if tmin > tmax:
            return -1.0, 0.0, 0.0, 0.0
    if abs(dz) < 1e-12:
        if oz < z0 or oz > z1:
            return -1.0, 0.0, 0.0, 0.0
    else:
        inv = 1.0 / dz
        t1 = (z0 - oz) * inv
        t2 = (z1 - oz) * inv
        s = -1.0
        if t1 > t2:
            t1, t2 = t2, t1
            s = 1.0
        if t1 > tmin:
            tmin = t1; nx, ny, nz = 0.0, 0.0, s
        if t2 < tmax:
            tmax = t2
        if tmin > tmax:
            return -1.0, 0.0, 0.0, 0.0
    if tmax < 0:
        return -1.0, 0.0, 0.0, 0.0
    if tmin < 0:
        # origin inside the box -> ignore (no interior shading needed)
        return -1.0, 0.0, 0.0, 0.0
    return tmin, nx, ny, nz


@njit(cache=True, fastmath=True)
def _sphere_hit(ox, oy, oz, dx, dy, dz, cx, cy, cz, r):
    lx = ox - cx; ly = oy - cy; lz = oz - cz
    b = lx * dx + ly * dy + lz * dz
    c = lx * lx + ly * ly + lz * lz - r * r
    disc = b * b - c
    if disc < 0:
        return -1.0, 0.0, 0.0, 0.0
    s = math.sqrt(disc)
    t = -b - s
    if t < 1e-4:
        t = -b + s
        if t < 1e-4:
            return -1.0, 0.0, 0.0, 0.0
    inv = 1.0 / r
    return t, (ox + dx * t - cx) * inv, (oy + dy * t - cy) * inv, (oz + dz * t - cz) * inv


@njit(cache=True, fastmath=True)
def _cyl_hit(ox, oy, oz, dx, dy, dz, cx, cz, y0, y1, r0, r1):
    # tapered vertical cylinder (cone frustum); returns nearest positive t with normal
    tbest = -1.0; nx = ny = nz = 0.0
    h = y1 - y0
    if h <= 1e-9:
        return tbest, nx, ny, nz
    k = (r1 - r0) / h
    # side: (x-cx)^2 + (z-cz)^2 = (r0 + k*(y-y0))^2
    px = ox - cx; pz = oz - cz
    py = oy - y0
    rad = r0 + k * py
    a = dx * dx + dz * dz - (k * dy) * (k * dy)
    b = 2.0 * (px * dx + pz * dz - rad * k * dy)
    c = px * px + pz * pz - rad * rad
    if abs(a) > 1e-12:
        disc = b * b - 4 * a * c
        if disc >= 0:
            s = math.sqrt(disc)
            for si in range(2):
                t = (-b - s) / (2 * a) if si == 0 else (-b + s) / (2 * a)
                if t > 1e-4:
                    y = oy + dy * t
                    if y >= y0 and y <= y1:
                        # normal
                        rx = ox + dx * t - cx
                        rz = oz + dz * t - cz
                        rr = r0 + k * (y - y0)
                        inv = 1.0 / max(rr, 1e-6)
                        nx = rx * inv; nz = rz * inv; ny = -k
                        nl = math.sqrt(nx * nx + ny * ny + nz * nz)
                        nx /= nl; ny /= nl; nz /= nl
                        tbest = t
                        break
    # caps
    if abs(dy) > 1e-12:
        for cap in range(2):
            ycap = y0 if cap == 0 else y1
            rc = r0 if cap == 0 else r1
            t = (ycap - oy) / dy
            if t > 1e-4 and (tbest < 0 or t < tbest):
                x = ox + dx * t - cx
                z = oz + dz * t - cz
                if x * x + z * z <= rc * rc:
                    tbest = t
                    nx = 0.0; ny = -1.0 if cap == 0 else 1.0; nz = 0.0
    return tbest, nx, ny, nz


@njit(cache=True, fastmath=True)
def _trace(ox, oy, oz, dx, dy, dz, p_type, p_par, p_mat, skip_mat):
    """Nearest hit. skip_mat >= 0 skips primitives with that material (not used now)."""
    tbest = 1e30
    best_i = -1
    nx = ny = nz = 0.0
    n = p_type.shape[0]
    for i in range(n):
        t = p_type[i]
        par = p_par[i]
        if t == 0:
            th, hx, hy, hz = _box_hit(ox, oy, oz, dx, dy, dz, par[0], par[1], par[2], par[3], par[4], par[5])
        elif t == 1:
            th, hx, hy, hz = _sphere_hit(ox, oy, oz, dx, dy, dz, par[0], par[1], par[2], par[3])
        elif t == 2:
            th, hx, hy, hz = _cyl_hit(ox, oy, oz, dx, dy, dz, par[0], par[1], par[2], par[3], par[4], par[5])
        else:
            continue
        if th > 1e-4 and th < tbest:
            tbest = th; best_i = i; nx = hx; ny = hy; nz = hz
    return tbest, best_i, nx, ny, nz


@njit(cache=True, fastmath=True)
def _occluded(ox, oy, oz, dx, dy, dz, max_t, p_type, p_par):
    """Any-hit shadow query."""
    n = p_type.shape[0]
    for i in range(n):
        t = p_type[i]
        par = p_par[i]
        if t == 0:
            th, _, _, _ = _box_hit(ox, oy, oz, dx, dy, dz, par[0], par[1], par[2], par[3], par[4], par[5])
        elif t == 1:
            th, _, _, _ = _sphere_hit(ox, oy, oz, dx, dy, dz, par[0], par[1], par[2], par[3])
        elif t == 2:
            th, _, _, _ = _cyl_hit(ox, oy, oz, dx, dy, dz, par[0], par[1], par[2], par[3], par[4], par[5])
        else:
            continue
        if th > 1e-3 and th < max_t:
            return True
    return False


@njit(cache=True, fastmath=True)
def _hash(n):
    x = math.sin(n * 12.9898) * 43758.5453
    return x - math.floor(x)


@njit(cache=True, fastmath=True)
def _sample_tex(T, tid, u, v):
    _, th, tw, _ = T.shape
    u = u - math.floor(u)
    v = v - math.floor(v)
    x = u * (tw - 1)
    y = (1.0 - v) * (th - 1)
    x0 = int(x); y0 = int(y)
    x1 = min(x0 + 1, tw - 1); y1 = min(y0 + 1, th - 1)
    fx = x - x0; fy = y - y0
    c00 = T[tid, y0, x0]; c10 = T[tid, y0, x1]; c01 = T[tid, y1, x0]; c11 = T[tid, y1, x1]
    r = (c00[0] * (1 - fx) + c10[0] * fx) * (1 - fy) + (c01[0] * (1 - fx) + c11[0] * fx) * fy
    g = (c00[1] * (1 - fx) + c10[1] * fx) * (1 - fy) + (c01[1] * (1 - fx) + c11[1] * fx) * fy
    b = (c00[2] * (1 - fx) + c10[2] * fx) * (1 - fy) + (c01[2] * (1 - fx) + c11[2] * fx) * fy
    return r, g, b


@njit(cache=True, fastmath=True)
def _surface_albedo(px, py, pz, nx, ny, nz, mats, mid, T):
    par = mats[mid]
    ar = par[0]; ag = par[1]; ab = par[2]
    pat = int(par[7])
    ts = par[8]; tv = par[9]
    uo = par[10]; vo = par[11]
    tint_mix = par[12]
    tid = int(par[13])
    # base uv by dominant face
    if abs(ny) > 0.7:
        u = px; v = pz
    elif abs(nx) > 0.7:
        u = pz; v = py
    else:
        u = px; v = py
    u = u * ts + uo
    v = v * tv + vo
    if pat == 1:  # plaster: modulate with texture luminance
        tr, tg, tb = _sample_tex(T, tid, u, v)
        lum = (tr + tg + tb) / 3.0
        f = 0.55 + (lum / 0.62) * 0.55
        return ar * f, ag * f, ab * f
    if pat == 2:  # wood: stronger texture modulation
        tr, tg, tb = _sample_tex(T, tid, u, v)
        lum = (tr * 0.4 + tg * 0.4 + tb * 0.2)
        f = 0.45 + (lum / 0.35) * 0.65
        return ar * f, ag * f, ab * f
    if pat == 3:  # poster: direct texture
        tr, tg, tb = _sample_tex(T, tid, u, v)
        return tr, tg, tb
    if pat == 4:  # rug: stripes + border
        fu = u - math.floor(u)
        fv = v - math.floor(v)
        border = 1.0 if (fu < 0.075 or fu > 0.925 or fv < 0.075 or fv > 0.925) else 0.0
        if border > 0.5:
            # cream border with small red ticks
            tick = 0.5 + 0.5 * math.sin((fu + fv) * 90.0)
            k = 0.82 + 0.10 * tick
            return 0.87 * k, 0.74 * k, 0.56 * k
        # red field with diamond motif
        gx = (fu * 6.0) % 1.0 - 0.5
        gy = (fv * 9.0) % 1.0 - 0.5
        d = abs(gx) + abs(gy)
        motif = 1.0 if d < 0.26 else 0.0
        d2 = abs(gx) + abs(gy)
        ring = 1.0 if (d > 0.36 and d < 0.44) else 0.0
        r = 0.66 + 0.16 * motif + 0.05 * ring
        g = 0.21 + 0.34 * motif + 0.10 * ring
        b = 0.15 + 0.30 * motif + 0.08 * ring
        return r, g, b
    if pat == 5:  # screen: emissive cream with UI hint
        tr = tg = tb = 1.0
        return tr, tg, tb
    if pat == 6:  # window glow: vertical gradient + mullion hint
        fu = u - math.floor(u)
        fv = v - math.floor(v)
        # soft vignette toward frame
        dx = abs(fu - 0.5); dy = abs(fv - 0.5)
        f = 1.0 - 0.35 * (dx * dx + dy * dy) * 2.0
        return 1.0 * f, 0.88 * f, 0.66 * f
    if pat == 7:  # book spine: slight banding
        fu = u - math.floor(u)
        band = 0.82 + 0.18 * math.sin(fv * 26.0)
        return ar * band, ag * band, ab * band
    if pat == 8:  # plank wood floor with gaps
        fv = v - math.floor(v)
        plank = int(math.floor(v * 7.0))
        gap = 1.0 if (fv * 7.0 - math.floor(fv * 7.0)) < 0.045 else 0.0
        tr, tg, tb = _sample_tex(T, tid, u, v)
        lum = (tr * 0.4 + tg * 0.4 + tb * 0.2)
        f = 0.42 + (lum / 0.35) * 0.62
        tone = 0.88 + 0.22 * _hash(plank * 3.7)
        f *= tone
        if gap > 0.5:
            f *= 0.45
        return ar * f, ag * f, ab * f
    if pat == 9:  # knit/textured cloth
        tr, tg, tb = _sample_tex(T, tid, u, v)
        lum = (tr + tg + tb) / 3.0
        f = 0.55 + (lum / 0.4) * 0.65
        return ar * f, ag * f, ab * f
    if pat == 10:  # poster frame mat / solid with slight AO noise
        f = 0.95 + 0.05 * _hash(px * 13.1 + py * 7.7)
        return ar * f, ag * f, ab * f
    return ar, ag, ab


@njit(parallel=True, cache=True, fastmath=True)
def _render(ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz, tan_half, aspect, W, H,
            p_type, p_par, p_mat, mats, l_pos, l_col, l_int, l_rng, T,
            amb_r, amb_g, amb_b, amb_i, fog_r, fog_g, fog_b, fog_near, fog_far,
            bg_r, bg_g, bg_b, expo, out):
    for py in prange(H):
        for px in range(W):
            ndc_x = (px + 0.5) / W * 2.0 - 1.0
            ndc_y = 1.0 - (py + 0.5) / H * 2.0
            sxx = ndc_x * aspect * tan_half
            syy = ndc_y * tan_half
            dx = fx + rx * sxx + ux * syy
            dy = fy + ry * sxx + uy * syy
            dz = fz + rz * sxx + uz * syy
            nl = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= nl; dy /= nl; dz /= nl
            t, i, nx, ny, nz = _trace(ox, oy, oz, dx, dy, dz, p_type, p_par, p_mat, -1)
            if i < 0:
                out[py, px, 0] = bg_r; out[py, px, 1] = bg_g; out[py, px, 2] = bg_b
                continue
            hx = ox + dx * t; hy = oy + dy * t; hz = oz + dz * t
            mid = p_mat[i]
            mp = mats[mid]
            alr, alg, alb = _surface_albedo(hx, hy, hz, nx, ny, nz, mats, mid, T)
            er = mp[4]; eg = mp[5]; eb = mp[6]
            spec = mp[3]
            # ambient (hemisphere-ish)
            hemi = 0.65 + 0.35 * (ny * 0.5 + 0.5)
            cr = alr * amb_r * amb_i * hemi
            cg = alg * amb_g * amb_i * hemi
            cb = alb * amb_b * amb_i * hemi
            # lights
            nL = l_pos.shape[0]
            for li in range(nL):
                lx = l_pos[li, 0] - hx
                ly = l_pos[li, 1] - hy
                lz = l_pos[li, 2] - hz
                dist2 = lx * lx + ly * ly + lz * lz
                dist = math.sqrt(dist2)
                if dist > l_rng[li]:
                    continue
                inv = 1.0 / dist
                lx *= inv; ly *= inv; lz *= inv
                ndl = nx * lx + ny * ly + nz * lz
                if ndl <= 0.0:
                    continue
                # soft shadow: 4 jittered samples
                acc = 0.0
                for si in range(4):
                    jx = (_hash(hx * 91.7 + si * 17.3 + li * 5.1) - 0.5) * 0.03
                    jy = (_hash(hy * 57.3 + si * 29.1 + li * 3.7) - 0.5) * 0.03
                    jz = (_hash(hz * 73.9 + si * 11.7 + li * 7.9) - 0.5) * 0.03
                    sx2 = lx + jx; sy2 = ly + jy; sz2 = lz + jz
                    sn = math.sqrt(sx2 * sx2 + sy2 * sy2 + sz2 * sz2)
                    sx2 /= sn; sy2 /= sn; sz2 /= sn
                    if not _occluded(hx + nx * 0.004, hy + ny * 0.004, hz + nz * 0.004, sx2, sy2, sz2, dist - 0.02, p_type, p_par):
                        acc += 1.0
                acc *= 0.25
                if acc <= 0.0:
                    continue
                # falloff: smooth window
                x = dist / l_rng[li]
                win = max(0.0, 1.0 - x * x * x)
                win = win * win
                light = l_int[li] * win * ndl * acc / (1.0 + dist2 * 0.22)
                cr += alr * l_col[li, 0] * light
                cg += alg * l_col[li, 1] * light
                cb += alb * l_col[li, 2] * light
                # blinn specular
                if spec > 0.0:
                    vx = -dx; vy = -dy; vz = -dz
                    hx2 = lx + vx; hy2 = ly + vy; hz2 = lz + vz
                    hn = math.sqrt(hx2 * hx2 + hy2 * hy2 + hz2 * hz2)
                    if hn > 1e-6:
                        ndh = (nx * hx2 + ny * hy2 + nz * hz2) / hn
                        if ndh > 0.0:
                            sp = ndh ** 42.0
                            spw = spec * sp * l_int[li] * win * acc / (1.0 + dist2 * 0.22) * 6.0
                            cr += l_col[li, 0] * spw
                            cg += l_col[li, 1] * spw
                            cb += l_col[li, 2] * spw
            # emissive
            if er > 0.0 or eg > 0.0 or eb > 0.0:
                if int(mp[7]) == 5:
                    # screen: soft radial UI glow
                    du = (hx + 4.615) / 1.3
                    dv = (hz - 0.37) / 1.3
                    gl = 1.0 - 0.22 * (du * du + dv * dv)
                    cr = er * gl; cg = eg * gl; cb = eb * gl
                else:
                    cr = er; cg = eg; cb = eb
            # fog
            fd = t
            if fd > fog_near:
                fk = (fd - fog_near) / (fog_far - fog_near)
                if fk > 1.0:
                    fk = 1.0
                cr = cr * (1 - fk) + fog_r * fk
                cg = cg * (1 - fk) + fog_g * fk
                cb = cb * (1 - fk) + fog_b * fk
            # exposure + gentle filmic curve
            cr *= expo; cg *= expo; cb *= expo
            cr = cr / (1.0 + cr * 0.18 * 0.5)
            cg = cg / (1.0 + cg * 0.18 * 0.5)
            cb = cb / (1.0 + cb * 0.18 * 0.5)
            out[py, px, 0] = cr; out[py, px, 1] = cg; out[py, px, 2] = cb


def look_at(pos, target, up=(0.0, 1.0, 0.0)):
    p = np.asarray(pos, dtype=np.float64)
    t = np.asarray(target, dtype=np.float64)
    f = t - p
    f /= np.linalg.norm(f)
    u = np.asarray(up, dtype=np.float64)
    r = np.cross(f, u)
    r /= np.linalg.norm(r)
    u2 = np.cross(r, f)
    return p, f, r, u2


def render_plate(sc: Scene, cam_pos, cam_target, fov=38.0, W=2560, H=1440, expo=1.45, roll=0.0):
    p_type, p_par, p_mat, mats, l_pos, l_col, l_int, l_rng, T = _pack(sc)
    p, f, r, u = look_at(cam_pos, cam_target)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        r, u = r * c + u * s, -r * s + u * c
    tan_half = math.tan(math.radians(fov) / 2.0)
    aspect = W / H
    out = np.zeros((H, W, 3), dtype=np.float32)
    _render(float(p[0]), float(p[1]), float(p[2]), float(f[0]), float(f[1]), float(f[2]),
            float(r[0]), float(r[1]), float(r[2]), float(u[0]), float(u[1]), float(u[2]),
            float(tan_half), float(aspect), W, H,
            p_type, p_par, p_mat, mats, l_pos, l_col, l_int, l_rng, T,
            sc.ambient[0], sc.ambient[1], sc.ambient[2], sc.ambient[3],
            sc.fog['color'][0], sc.fog['color'][1], sc.fog['color'][2], sc.fog['near'], sc.fog['far'],
            sc.bg[0], sc.bg[1], sc.bg[2], expo, out)
    return out


# ---------------------------------------------------------------- scene build
BOOK_COLORS = [
    (0.72, 0.24, 0.18), (0.20, 0.41, 0.52), (0.84, 0.60, 0.22), (0.26, 0.45, 0.28),
    (0.45, 0.29, 0.50), (0.82, 0.42, 0.20), (0.88, 0.82, 0.70), (0.16, 0.22, 0.32),
    (0.58, 0.20, 0.14), (0.70, 0.52, 0.30), (0.32, 0.50, 0.44), (0.76, 0.30, 0.22),
]


def build_room(with_mug=True) -> Scene:
    sc = Scene()
    plaster = sc.tex(_load_tex('wall_plaster.png', (512, 512)))
    wood = sc.tex(_load_tex('floor_wood.png', (512, 512)))
    poster = sc.tex(_load_tex('poster_planet.png', (256, 341)))

    m_wall = sc.mat((0.79, 0.545, 0.333), spec=0.02, pattern=1, tex=plaster, tex_scale=(0.16, 0.16))
    m_ceil = sc.mat((0.72, 0.475, 0.29), spec=0.02, pattern=1, tex=plaster, tex_scale=(0.14, 0.14), uv_off=(0.2, 0.3))
    m_floor = sc.mat((0.48, 0.267, 0.133), spec=0.06, pattern=8, tex=wood, tex_scale=(0.12, 0.26))
    m_desk = sc.mat((0.54, 0.294, 0.141), spec=0.06, pattern=2, tex=wood, tex_scale=(0.35, 0.9))
    m_desk_dark = sc.mat((0.40, 0.21, 0.10), spec=0.05, pattern=2, tex=wood, tex_scale=(0.35, 0.9))
    m_chair = sc.mat((0.56, 0.33, 0.17), spec=0.08, pattern=2, tex=wood, tex_scale=(0.5, 0.9))
    m_shelf = sc.mat((0.43, 0.23, 0.105), spec=0.04, pattern=2, tex=wood, tex_scale=(0.4, 0.9))
    m_dark = sc.mat((0.09, 0.075, 0.095), spec=0.25)
    m_metal = sc.mat((0.88, 0.69, 0.38), spec=0.6)
    m_screen = sc.mat((0.0, 0.0, 0.0), spec=0.0, emissive=(1.42, 1.38, 1.24), pattern=5)
    m_window = sc.mat((0.0, 0.0, 0.0), spec=0.0, emissive=(2.5, 2.0, 1.25), pattern=6)
    m_frame = sc.mat((0.36, 0.20, 0.10), spec=0.05, pattern=2, tex=wood, tex_scale=(0.6, 0.6))
    m_poster = sc.mat((1, 1, 1), spec=0.02, pattern=3, tex=poster, tex_scale=(1.0, 1.0))
    m_mat = sc.mat((0.90, 0.84, 0.74), spec=0.02, pattern=10)
    m_rug_cream = sc.mat((0.85, 0.70, 0.50), spec=0.01, pattern=4, tex_scale=(1.0, 1.0))
    m_rug = sc.mat((0.66, 0.23, 0.16), spec=0.01, pattern=4, tex_scale=(1.0, 1.0))
    m_bulb = sc.mat((0, 0, 0), spec=0.0, emissive=(3.2, 2.3, 1.2))
    m_shade = sc.mat((0.80, 0.42, 0.24), spec=0.08, emissive=(0.5, 0.24, 0.09))
    m_mug = sc.mat((0.62, 0.08, 0.09), spec=0.55)
    m_pot = sc.mat((0.70, 0.34, 0.16), spec=0.08, pattern=2, tex=wood, tex_scale=(2.0, 1.0))
    m_cactus = sc.mat((0.16, 0.36, 0.16), spec=0.06)
    m_kbd = sc.mat((0.11, 0.09, 0.11), spec=0.15)

    # room shell
    sc.box(-5.3, 5.3, -0.25, 4.65, -4.45, -4.2, m_wall)      # back wall
    sc.box(-5.3, -5.05, -0.25, 4.65, -4.45, 4.25, m_wall)    # left wall
    sc.box(5.05, 5.3, -0.25, 4.65, -4.45, 4.25, m_wall)      # right wall
    sc.box(-5.3, 5.3, -0.25, 0.0, -4.45, 4.25, m_floor)      # floor
    sc.box(-5.3, 5.3, 4.4, 4.65, -4.45, 4.25, m_ceil)        # ceiling
    # outer base slab for the diorama cut edge
    sc.box(-5.45, 5.45, -0.55, -0.25, -4.6, 4.25, m_desk_dark)

    # window on back wall
    wx0, wx1, wy0, wy1 = -4.05, -2.55, 2.05, 3.5
    sc.box(wx0, wx1, wy0, wy1, -4.20, -4.17, m_window)  # glowing pane (slightly in front of wall)
    # frame
    for (fx0, fx1, fy0, fy1) in [(wx0 - 0.12, wx0, wy0 - 0.12, wy1 + 0.12), (wx1, wx1 + 0.12, wy0 - 0.12, wy1 + 0.12),
                                 (wx0, wx1, wy1, wy1 + 0.12), (wx0 - 0.02, wx1 + 0.02, wy0 - 0.18, wy0)]:
        sc.box(fx0, fx1, fy0, fy1, -4.16, -4.02, m_frame)
    sc.box((wx0 + wx1) / 2 - 0.035, (wx0 + wx1) / 2 + 0.035, wy0, wy1, -4.15, -4.06, m_frame)
    sc.box(wx0, wx1, (wy0 + wy1) / 2 - 0.035, (wy0 + wy1) / 2 + 0.035, -4.15, -4.06, m_frame)

    # poster on back wall
    px0, px1, py0, py1 = -1.95, -1.15, 2.15, 3.12
    sc.box(px0 - 0.06, px1 + 0.06, py0 - 0.06, py1 + 0.06, -4.20, -4.14, m_mat)
    sc.box(px0, px1, py0, py1, -4.14, -4.10, m_poster)

    # desk (left side)
    dx0, dx1, dy0, dy1, dz0, dz1 = -4.95, -3.2, 1.02, 1.12, -1.5, 1.7
    sc.box(dx0, dx1, dy0, dy1, dz0, dz1, m_desk)
    sc.box(dx0 + 0.06, dx1 - 0.06, dy0 - 0.16, dy0, dz0 + 0.06, dz1 - 0.06, m_desk_dark)  # apron
    # legs
    for (lx, lz) in [(dx0 + 0.1, dz0 + 0.1), (dx0 + 0.1, dz1 - 0.2), (dx1 - 0.2, dz0 + 0.1), (dx1 - 0.2, dz1 - 0.2)]:
        sc.box(lx, lx + 0.12, 0.0, dy0, lz, lz + 0.12, m_desk_dark)
    # drawer unit
    sc.box(-4.85, -3.5, 0.28, dy0 - 0.16, -1.35, -0.35, m_desk_dark)
    sc.sphere(-3.5, 0.72, -0.85, 0.045, m_metal)
    sc.box(-4.85, -3.5, 0.28, dy0 - 0.16, -0.28, 0.55, m_desk_dark)
    sc.sphere(-3.5, 0.72, 0.13, 0.045, m_metal)

    # monitor
    sc.box(-4.80, -4.30, dy1, dy1 + 0.12, 0.15, 0.75, m_kbd)       # foot
    sc.box(-4.72, -4.52, dy1 + 0.12, dy1 + 0.45, 0.36, 0.52, m_kbd)  # neck
    sc.box(-4.92, -4.66, dy1 + 0.42, dy1 + 1.36, -0.25, 1.10, m_kbd)  # body
    sc.box(-4.665, -4.645, dy1 + 0.50, dy1 + 1.28, -0.17, 1.02, m_screen)  # screen face (+x)
    # keyboard
    sc.box(-4.25, -3.62, dy1, dy1 + 0.05, 0.02, 1.02, m_kbd)
    # mouse
    sc.sphere(-3.5, dy1 + 0.05, 1.35, 0.09, m_kbd)

    # chair (faces desk -> -x)
    sx = -2.78
    sc.box(sx - 0.46, sx + 0.46, 0.94, 1.05, 0.42, 1.42, m_chair)        # seat
    sc.box(sx + 0.42, sx + 0.56, 1.05, 2.02, 0.52, 1.32, m_chair)       # backrest
    sc.box(sx + 0.44, sx + 0.54, 1.6, 1.9, 0.66, 1.18, m_chair)          # backrest cross panel
    sc.box(sx - 0.07, sx + 0.07, 0.16, 0.94, 0.86, 1.0, m_dark)          # pole
    # star base
    for ang in range(5):
        a = ang * 2 * math.pi / 5 + 0.4
        ex = sx + 0.42 * math.cos(a)
        ez = 0.93 + 0.42 * math.sin(a)
        sc.box(min(sx, ex) - 0.04, max(sx, ex) + 0.04, 0.11, 0.18, min(0.93, ez) - 0.04, max(0.93, ez) + 0.04, m_dark)
        sc.sphere(ex, 0.08, ez, 0.075, m_dark)

    # bookshelf on back wall (right)
    bx0, bx1, bz0, bz1 = 1.75, 4.55, -4.18, -3.45
    sc.box(bx0, bx0 + 0.09, 0.0, 3.45, bz0, bz1, m_shelf)
    sc.box(bx1 - 0.09, bx1, 0.0, 3.45, bz0, bz1, m_shelf)
    sc.box(bx0, bx1, 0.0, 0.14, bz0, bz1, m_shelf)
    sc.box(bx0, bx1, 3.34, 3.5, bz0, bz1, m_shelf)
    sc.box(bx0, bx1, 0.0, 3.5, bz0, bz0 + 0.05, m_shelf)
    n_shelves = 5
    shelf_h = (3.34 - 0.14) / n_shelves
    rnd = np.random.default_rng(11)
    for k in range(n_shelves):
        sy = 0.14 + k * shelf_h
        sc.box(bx0 + 0.09, bx1 - 0.09, sy, sy + 0.055, bz0 + 0.05, bz1 - 0.02, m_shelf)
        # books row
        x = bx0 + 0.16
        while x < bx1 - 0.2:
            w = float(rnd.uniform(0.07, 0.15))
            h = float(rnd.uniform(0.42, 0.62)) * min(shelf_h / 0.62, 1.0)
            d = float(rnd.uniform(0.42, 0.55))
            col = BOOK_COLORS[int(rnd.integers(0, len(BOOK_COLORS)))]
            shade = float(rnd.uniform(0.72, 1.0))
            m = sc.mat((col[0] * shade, col[1] * shade, col[2] * shade), spec=0.05, pattern=7, tex_scale=(1.0, 14.0))
            sc.box(x, x + w, sy + 0.055, sy + 0.055 + h, bz1 - 0.06 - d, bz1 - 0.06, m)
            x += w + float(rnd.uniform(0.0, 0.025))
            if rnd.random() < 0.08:
                x += float(rnd.uniform(0.08, 0.2))

    # rug
    sc.box(-3.0, 1.45, 0.001, 0.012, -2.1, 2.25, m_rug_cream)
    sc.box(-2.86, 1.31, 0.012, 0.02, -1.96, 2.11, m_rug)

    # pendant lamp over desk
    px, pz = -3.75, 0.55
    sc.box(px - 0.015, px + 0.015, 3.4, 4.4, pz - 0.015, pz + 0.015, m_dark)  # cord
    sc.cyl(px, pz, 2.72, 3.42, 0.34, m_shade, r_top=0.10)
    sc.sphere(px, 2.70, pz, 0.13, m_bulb)

    # cactus on desk
    sc.cyl(-4.72, 1.42, dy1, dy1 + 0.2, 0.12, m_pot, r_top=0.15)
    sc.sphere(-4.72, dy1 + 0.36, 1.42, 0.14, m_cactus)

    # red mug on desk
    if with_mug:
        my = dy1
        sc.cyl(-3.70, 1.22, my, my + 0.30, 0.155, m_mug)
        sc.cyl(-3.70, 1.22, my + 0.26, my + 0.30, 0.135, m_dark)  # coffee top
        # handle (three small boxes on the +z side)
        sc.box(-3.745, -3.655, my + 0.08, my + 0.245, 1.375, 1.43, m_mug)
        sc.box(-3.745, -3.655, my + 0.245, my + 0.30, 1.375, 1.455, m_mug)
        sc.box(-3.745, -3.655, my + 0.02, my + 0.08, 1.375, 1.455, m_mug)

    # small frame on left wall
    sc.box(-5.045, -5.02, 2.0, 2.7, -1.4, -0.6, m_mat)
    sc.box(-5.04, -5.01, 2.07, 2.63, -1.33, -0.67, m_poster)

    # lights
    sc.light((px, 2.62, pz), (1.0, 0.72, 0.42), 5.2, 8.5)          # pendant key
    sc.light((-3.25, 2.75, -3.6), (1.0, 0.86, 0.62), 2.6, 8.0)      # window glow light
    sc.light((-4.4, 2.0, 0.4), (1.0, 0.95, 0.84), 1.7, 5.5)         # monitor fill
    sc.light((0.8, 3.6, 1.2), (0.95, 0.78, 0.58), 1.1, 9.0)         # room fill

    sc.ambient = (1.0, 0.85, 0.69, 0.34)
    sc.fog = dict(color=(0.42, 0.25, 0.14), near=10.0, far=26.0)
    sc.bg = (0.085, 0.052, 0.036)
    return sc


VIEWS = {
    # name: (cam_pos, cam_target, fov, expo)
    'wide': ((1.15, 1.95, 9.6), (-0.55, 1.52, -1.3), 38.0, 1.5),
    'mid': ((0.1, 1.65, 4.6), (-2.3, 1.45, 0.5), 36.0, 1.5),
    'mug': ((-3.10, 1.75, 2.35), (-3.66, 1.28, 1.24), 30.0, 1.5),
}

if __name__ == '__main__':
    import time
    PLATES.mkdir(parents=True, exist_ok=True)
    sc = build_room()
    for name in (['wide'] if len(__import__('sys').argv) < 2 else __import__('sys').argv[1:]):
        pos, tgt, fov, expo = VIEWS[name]
        t0 = time.time()
        img = render_plate(sc, pos, tgt, fov, W=2560, H=1440, expo=expo)
        print(name, 'rendered in %.1fs' % (time.time() - t0), img.shape, img.min(), img.max())
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(PLATES / f'room_{name}.png')
