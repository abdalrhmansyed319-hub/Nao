"""tracer.py — fast analytic ray tracer (numba) for the 3D diorama look.

Primitives: SPHERE, ELLIPSOID (rotated), CAPSULE, RBOX (rounded box, SDF-marched inside an AABB),
CYL (vertical cylinder / truncated cone), QUAD (axis-aligned rectangle).
Outputs float32 RGB + object-id / depth / normal buffers; a second pass inks cartoon outlines.
"""
from __future__ import annotations
import math
import numpy as np
from numba import njit, prange

SPHERE, ELLIP, CAPS, RBOX, CYL, QUAD, BOX = 0, 1, 2, 3, 4, 5, 6
BIG = 1e9


# ------------------------------------------------------------------ raster meshes (unit primitives)
def _uv_sphere_mesh(nu=16, nv=10):
    vs = []
    for j in range(nv + 1):
        th = math.pi * j / nv
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            vs.append((math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)))
    fs = []
    for j in range(nv):
        for i in range(nu):
            a = j * nu + i; b = j * nu + (i + 1) % nu; c = (j + 1) * nu + i; d = (j + 1) * nu + (i + 1) % nu
            fs.append((a, c, b)); fs.append((b, c, d))
    return np.array(vs, np.float32), np.array(fs, np.int32)


def _box_mesh():
    v = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                  (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], np.float32)
    f = np.array([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
                  (2, 3, 7), (2, 7, 6), (1, 2, 6), (1, 6, 5), (0, 4, 7), (0, 7, 3)], np.int32)
    return v, f


def _cyl_mesh(n=16):
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ca, sa = np.cos(ang), np.sin(ang)
    v = [(c, -1.0, s_) for c, s_ in zip(ca, sa)] + [(c, 1.0, s_) for c, s_ in zip(ca, sa)] + [(0, -1, 0), (0, 1, 0)]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + i)); f.append((j, n + j, n + i))
        f.append((2 * n, j, i)); f.append((2 * n + 1, n + i, n + j))
    return np.array(v, np.float32), np.array(f, np.int32)


def _capsule_mesh(n=12, rings=5):
    """Unit capsule along +Y from y=-1 to y=+1, radius 1."""
    vs = []
    fs = []
    # rings: bottom hemisphere (rings), cylinder 2 rings, top hemisphere (rings)
    ring_defs = []
    for k in range(rings):
        a = math.pi / 2 * (1 - k / rings)          # from -pi/2..0
        ring_defs.append((-1.0 + math.sin(a), math.cos(a)))
    ring_defs.append((-1.0, 1.0))
    ring_defs.append((1.0, 1.0))
    for k in range(rings):
        a = math.pi / 2 * (k / rings)
        ring_defs.append((1.0 + math.sin(a), math.cos(a)))
    nr = len(ring_defs)
    for (yy, rr) in ring_defs:
        for i in range(n):
            ang = 2 * math.pi * i / n
            vs.append((rr * math.cos(ang), yy, rr * math.sin(ang)))
    for k in range(nr - 1):
        for i in range(n):
            j = (i + 1) % n
            a = k * n + i; b = k * n + j; c = (k + 1) * n + i; d = (k + 1) * n + j
            fs.append((a, c, b)); fs.append((b, c, d))
    # caps (fans)
    bot = len(vs); vs.append((0, -1.0, 0))
    top = len(vs); vs.append((0, 1.0, 0))
    for i in range(n):
        j = (i + 1) % n
        fs.append((bot, i, j))
        fs.append((top, (nr - 1) * n + j, (nr - 1) * n + i))
    return np.array(vs, np.float32), np.array(fs, np.int32)


_MESH_SPH = None
_MESH_BOX = None
_MESH_CYL = None
_MESH_CAP = None


def _meshes():
    global _MESH_SPH, _MESH_BOX, _MESH_CYL, _MESH_CAP
    if _MESH_SPH is None:
        _MESH_SPH = _uv_sphere_mesh(14, 9)
        _MESH_BOX = _box_mesh()
        _MESH_CYL = _cyl_mesh(14)
        _MESH_CAP = _capsule_mesh(10, 4)
    return _MESH_SPH, _MESH_BOX, _MESH_CYL, _MESH_CAP


class Scene3D:
    """Collects primitives / materials / lights for one frame and packs them for the kernel."""

    def __init__(self):
        self.pt = []
        self.pc = []
        self.pd = []
        self.pr = []
        self.prot = []
        self.pmat = []
        self.pocc = []
        self.mcol = []
        self.mspec = []
        self.memit = []
        self.mtex = []
        self.mtpat = []
        self.mtsc = []
        self.mbump = []
        self.pbound = []
        self.pbc = []
        self.lpos = []
        self.lcol = []
        self.lint = []
        self.lrng = []
        self.amb = (1.0, 0.86, 0.70, 0.30)
        self.fogcol = (0.42, 0.25, 0.14)
        self.fog_near = 9.0
        self.fog_far = 26.0
        self.bg = (0.10, 0.06, 0.04)
        self.interior = False
        self.textures = []
        self.face_prim = -1
        self.mv = []      # per-prim vertex arrays (N,3)
        self.mf = []      # per-prim face arrays (M,4): v0,v1,v2,mat


    def _push_mesh(self, unit, mat, c, scale=(1.0, 1.0, 1.0), rot=None, axis_pair=None):
        """Transform a unit mesh and store for rasterisation."""
        uv, uf = unit
        v = uv * np.asarray(scale, np.float32)[None, :]
        if rot is not None:
            M = np.asarray(rot, np.float32).reshape(3, 3)
            v = v @ M.T
        elif axis_pair is not None:
            # stretch along segment A->B: local +Y along the segment
            a, b = axis_pair
            d = np.asarray(b, np.float32) - np.asarray(a, np.float32)
            L = float(np.linalg.norm(d)) * 0.5
            yv = d / (np.linalg.norm(d) + 1e-9)
            xv = np.cross(yv, np.array([0.0, 0.0, 1.0], np.float32))
            if np.linalg.norm(xv) < 1e-3:
                xv = np.cross(yv, np.array([1.0, 0.0, 0.0], np.float32))
            xv /= np.linalg.norm(xv)
            zv = np.cross(xv, yv)
            M = np.stack([xv, yv, zv], axis=1)
            v = v @ M.T
            c = (a[0] * 0.5 + b[0] * 0.5, a[1] * 0.5 + b[1] * 0.5, a[2] * 0.5 + b[2] * 0.5)
        v = v + np.asarray(c, np.float32)[None, :]
        self.mv.append(v.astype(np.float32))
        f4 = np.zeros((uf.shape[0], 4), np.int32)
        f4[:, :3] = uf
        f4[:, 3] = mat
        self.mf.append(f4)

    def raster_surfaces(self):
        """Concatenated (verts, faces) for the whole scene + camera info placeholder."""
        vx = np.concatenate(self.mv) if self.mv else np.zeros((1, 3), np.float32)
        fc = np.concatenate(self.mf) if self.mf else np.zeros((1, 4), np.int32)
        return vx, fc

    # ---------- materials ----------
    def mat(self, col, spec=0.03, emit=(0.0, 0.0, 0.0), tex=-1, pat=0, tsc=(1.0, 1.0), bump=0.0):
        self.mcol.append(tuple(col))
        self.mspec.append(float(spec))
        self.memit.append(tuple(emit))
        self.mtex.append(int(tex))
        self.mtpat.append(int(pat))
        self.mtsc.append(tuple(tsc))
        self.mbump.append(float(bump))
        return len(self.mcol) - 1

    def add_tex(self, arr):
        self.textures.append(np.ascontiguousarray(arr, dtype=np.float32))
        return len(self.textures) - 1

    # ---------- primitives ----------
    def sphere(self, c, r, mat, occ=1):
        self.pt.append(SPHERE); self.pc.append(tuple(c)); self.pd.append((0, 0, 0))
        self.pr.append((r, 0, 0, 0)); self.prot.append((1, 0, 0, 0, 1, 0, 0, 0, 1)); self.pmat.append(mat); self.pocc.append(occ)
        self.pbound.append(r); self.pbc.append(tuple(c))
        self._push_mesh(_meshes()[0], mat, c, scale=(r, r, r))
        return len(self.pt) - 1

    def ellip(self, c, radii, mat, rot=None, occ=1):
        self.pt.append(ELLIP); self.pc.append(tuple(c)); self.pd.append(tuple(radii))
        self.pr.append((0, 0, 0, 0)); self.prot.append(tuple(rot) if rot is not None else (1, 0, 0, 0, 1, 0, 0, 0, 1))
        self.pmat.append(mat); self.pocc.append(occ)
        self.pbound.append(max(radii)); self.pbc.append(tuple(c))
        self._push_mesh(_meshes()[0], mat, c, scale=radii, rot=rot)
        return len(self.pt) - 1

    def caps(self, a, b, r, mat, occ=0):
        self.pt.append(CAPS); self.pc.append(tuple(a)); self.pd.append(tuple(b))
        self.pr.append((r, 0, 0, 0)); self.prot.append((1, 0, 0, 0, 1, 0, 0, 0, 1)); self.pmat.append(mat); self.pocc.append(occ)
        Lhalf = 0.5 * float(np.linalg.norm(np.asarray(b, np.float64) - np.asarray(a, np.float64)))
        self.pbound.append(Lhalf + r); self.pbc.append(tuple((0.5 * (a[k] + b[k]) for k in range(3))))
        self._push_mesh(_meshes()[3], mat, None, scale=(r, Lhalf + r, r), axis_pair=(a, b))
        return len(self.pt) - 1

    def rbox(self, c, half, r, mat, occ=0):
        self.pt.append(RBOX); self.pc.append(tuple(c)); self.pd.append(tuple(half))
        self.pr.append((r, 0, 0, 0)); self.prot.append((1, 0, 0, 0, 1, 0, 0, 0, 1)); self.pmat.append(mat); self.pocc.append(occ)
        hx, hy, hz = half[0] + r * 0.6, half[1] + r * 0.6, half[2] + r * 0.6
        self.pbound.append(math.sqrt(hx * hx + hy * hy + hz * hz) + r); self.pbc.append(tuple(c))
        self._push_mesh(_meshes()[1], mat, c, scale=(hx, hy, hz))
        return len(self.pt) - 1

    def box(self, c, half, mat, occ=0):
        """Analytic axis-aligned box (cheap; for books, planks, frames)."""
        self.pt.append(BOX); self.pc.append(tuple(c)); self.pd.append(tuple(half))
        self.pr.append((0, 0, 0, 0)); self.prot.append((1, 0, 0, 0, 1, 0, 0, 0, 1)); self.pmat.append(mat); self.pocc.append(occ)
        self.pbound.append(math.sqrt(half[0] ** 2 + half[1] ** 2 + half[2] ** 2)); self.pbc.append(tuple(c))
        self._push_mesh(_meshes()[1], mat, c, scale=half)
        return len(self.pt) - 1

    def cyl(self, cx, cz, y0, y1, r0, r1, mat, occ=1):
        self.pt.append(CYL); self.pc.append((cx, y0, cz)); self.pd.append((r0, y1, r1))
        self.pr.append((r0, 0, 0, 0)); self.prot.append((1, 0, 0, 0, 1, 0, 0, 0, 1)); self.pmat.append(mat); self.pocc.append(occ)
        rr_ = max(r0, r1); hy_ = 0.5 * (y1 - y0)
        self.pbound.append(math.sqrt(rr_ * rr_ + hy_ * hy_)); self.pbc.append((cx, 0.5 * (y0 + y1), cz))
        self._push_mesh(_meshes()[2], mat, (cx, 0.5 * (y0 + y1), cz), scale=(r1, 0.5 * (y1 - y0), r1))
        return len(self.pt) - 1

    def quad(self, axis, coord, a0, a1, b0, b1, mat, occ=1):
        """axis 0: x=coord, (a=z, b=y); axis 1: y=coord, (a=x, b=z); axis 2: z=coord, (a=x, b=y)."""
        self.pt.append(QUAD); self.pc.append((a0, a1, 0.0)); self.pd.append((b0, b1, 0.0))
        self.pr.append((axis, coord, 0, 0)); self.prot.append((1, 0, 0, 0, 1, 0, 0, 0, 1)); self.pmat.append(mat); self.pocc.append(occ)
        if axis == 0:
            c = (coord, (b0 + b1) / 2, (a0 + a1) / 2); h = (0.001, (b1 - b0) / 2, (a1 - a0) / 2)
        elif axis == 1:
            c = ((a0 + a1) / 2, coord, (b0 + b1) / 2); h = ((a1 - a0) / 2, 0.001, (b1 - b0) / 2)
        else:
            c = ((a0 + a1) / 2, (b0 + b1) / 2, coord); h = ((a1 - a0) / 2, (b1 - b0) / 2, 0.001)
        self.pbound.append(math.sqrt(h[0] ** 2 + h[1] ** 2 + h[2] ** 2)); self.pbc.append(tuple(c))
        self._push_mesh(_meshes()[1], mat, c, scale=h)
        return len(self.pt) - 1

    def light(self, pos, col, inten, rng=8.0):
        self.lpos.append(tuple(pos)); self.lcol.append(tuple(col)); self.lint.append(float(inten)); self.lrng.append(float(rng))

    # ---------- packing ----------
    def pack(self):
        n = len(self.pt)
        T = self.textures if self.textures else [np.zeros((4, 4, 3), np.float32)]
        th = max(t.shape[0] for t in T); tw = max(t.shape[1] for t in T)
        TT = np.zeros((len(T), th, tw, 3), np.float32)
        THN = np.zeros(len(T), np.int32); TWN = np.zeros(len(T), np.int32)
        for i, t in enumerate(T):
            TT[i, :t.shape[0], :t.shape[1]] = t
            THN[i] = t.shape[0]; TWN[i] = t.shape[1]
        L = max(1, len(self.lpos))
        lpos = np.zeros((L, 3)); lcol = np.zeros((L, 3)); lint = np.zeros(L); lrng = np.zeros(L)
        for i in range(len(self.lpos)):
            lpos[i] = self.lpos[i]; lcol[i] = self.lcol[i]; lint[i] = self.lint[i]; lrng[i] = self.lrng[i]
        return dict(
            pt=np.array(self.pt, np.int32), pc=np.array(self.pc, np.float64).reshape(-1, 3),
            occ_idx=np.array([i for i, o in enumerate(self.pocc) if o] or [0], np.int32),
            nocc=len([1 for o in self.pocc if o]),
            pd=np.array(self.pd, np.float64).reshape(-1, 3), pr=np.array(self.pr, np.float64).reshape(-1, 4),
            prot=np.array(self.prot, np.float64).reshape(-1, 9), pmat=np.array(self.pmat, np.int32),
            mcol=np.array(self.mcol, np.float64).reshape(-1, 3), mspec=np.array(self.mspec, np.float64),
            memit=np.array(self.memit, np.float64).reshape(-1, 3), mtex=np.array(self.mtex, np.int32),
            mtpat=np.array(self.mtpat, np.int32), mtsc=np.array(self.mtsc, np.float64).reshape(-1, 2),
            mbump=np.array(self.mbump, np.float64),
            pbound=np.array(self.pbound, np.float64), pbc=np.array(self.pbc, np.float64).reshape(-1, 3),
            lpos=lpos, lcol=lcol, lint=lint, lrng=lrng, nlights=len(self.lpos),
            amb=np.array(self.amb, np.float64), fogcol=np.array(self.fogcol, np.float64),
            fog_near=self.fog_near, fog_far=self.fog_far, bg=np.array(self.bg, np.float64),
            T=TT, THN=THN, TWN=TWN, face_prim=self.face_prim, nprim=n, interior=(1 if self.interior else 0),
        )


# ------------------------------------------------------------------ intersect helpers
@njit(inline='always', fastmath=True)
def _sphere_hit(ox, oy, oz, dx, dy, dz, cx, cy, cz, r):
    lx = ox - cx; ly = oy - cy; lz = oz - cz
    b = lx * dx + ly * dy + lz * dz
    c = lx * lx + ly * ly + lz * lz - r * r
    h = b * b - c
    if h < 0.0:
        return -1.0, 0.0, 0.0, 0.0
    h = math.sqrt(h)
    t = -b - h
    if t < 1e-4:
        t = -b + h
        if t < 1e-4:
            return -1.0, 0.0, 0.0, 0.0
    px = lx + dx * t; py = ly + dy * t; pz = lz + dz * t
    inv = 1.0 / r
    return t, px * inv, py * inv, pz * inv


@njit(inline='always', fastmath=True)
def _aabb(ox, oy, oz, dx, dy, dz, x0, y0, z0, x1, y1, z1):
    """Slab test; returns (t_enter, t_exit) or (-1,-1) on miss."""
    t0 = 0.0; t1 = BIG
    if abs(dx) < 1e-12:
        if ox < x0 or ox > x1: return -1.0, -1.0
    else:
        inv = 1.0 / dx
        a = (x0 - ox) * inv; b = (x1 - ox) * inv
        if a > b: a, b = b, a
        if a > t0: t0 = a
        if b < t1: t1 = b
        if t0 > t1: return -1.0, -1.0
    if abs(dy) < 1e-12:
        if oy < y0 or oy > y1: return -1.0, -1.0
    else:
        inv = 1.0 / dy
        a = (y0 - oy) * inv; b = (y1 - oy) * inv
        if a > b: a, b = b, a
        if a > t0: t0 = a
        if b < t1: t1 = b
        if t0 > t1: return -1.0, -1.0
    if abs(dz) < 1e-12:
        if oz < z0 or oz > z1: return -1.0, -1.0
    else:
        inv = 1.0 / dz
        a = (z0 - oz) * inv; b = (z1 - oz) * inv
        if a > b: a, b = b, a
        if a > t0: t0 = a
        if b < t1: t1 = b
        if t0 > t1: return -1.0, -1.0
    return t0, t1


@njit(inline='always', fastmath=True)
def _rbox_sdf(px, py, pz, cx, cy, cz, hx, hy, hz, r):
    qx = abs(px - cx) - hx; qy = abs(py - cy) - hy; qz = abs(pz - cz) - hz
    mx = qx if qx > 0.0 else 0.0
    my = qy if qy > 0.0 else 0.0
    mz = qz if qz > 0.0 else 0.0
    outside = math.sqrt(mx * mx + my * my + mz * mz)
    inside = qx
    if qy > inside: inside = qy
    if qz > inside: inside = qz
    if inside > 0.0: inside = 0.0
    return outside + inside - r


@njit(inline='always', fastmath=True)
def _rbox_hit(ox, oy, oz, dx, dy, dz, cx, cy, cz, hx, hy, hz, r, tmax):
    t0, t1 = _aabb(ox, oy, oz, dx, dy, dz, cx - hx - r, cy - hy - r, cz - hz - r, cx + hx + r, cy + hy + r, cz + hz + r)
    if t0 < 0.0:
        return -1.0, 0.0, 0.0, 0.0
    if t0 > tmax:
        return -1.0, 0.0, 0.0, 0.0
    if t1 > tmax: t1 = tmax
    t = t0
    for _ in range(36):
        sd = _rbox_sdf(ox + dx * t, oy + dy * t, oz + dz * t, cx, cy, cz, hx, hy, hz, r)
        if sd < 0.0006:
            # normal via tetrahedron gradient
            e = 0.0012
            x = ox + dx * t; y = oy + dy * t; z = oz + dz * t
            n1 = _rbox_sdf(x + e, y - e, z - e, cx, cy, cz, hx, hy, hz, r)
            n2 = _rbox_sdf(x - e, y - e, z + e, cx, cy, cz, hx, hy, hz, r)
            n3 = _rbox_sdf(x - e, y + e, z - e, cx, cy, cz, hx, hy, hz, r)
            n4 = _rbox_sdf(x + e, y + e, z + e, cx, cy, cz, hx, hy, hz, r)
            nx = n1 - n2 - n3 + n4; ny = -n1 - n2 + n3 + n4; nz = -n1 + n2 - n3 + n4
            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nl < 1e-9:
                return t, 0.0, 1.0, 0.0
            return t, nx / nl, ny / nl, nz / nl
        t += sd * 0.85
        if t > t1:
            return -1.0, 0.0, 0.0, 0.0
    return -1.0, 0.0, 0.0, 0.0


@njit(inline='always', fastmath=True)
def _caps_hit(ox, oy, oz, dx, dy, dz, ax, ay, az, bx, by, bz, r):
    """Capsule (segment AB, radius r) intersection -> (t, nx, ny, nz)."""
    bax = bx - ax; bay = by - ay; baz = bz - az
    oax = ox - ax; oay = oy - ay; oaz = oz - az
    baba = bax * bax + bay * bay + baz * baz
    bard = bax * dx + bay * dy + baz * dz
    baoa = bax * oax + bay * oay + baz * oaz
    rdoa = dx * oax + dy * oay + dz * oaz
    oaoa = oax * oax + oay * oay + oaz * oaz
    a = baba - bard * bard
    b = baba * rdoa - baoa * bard
    c = baba * oaoa - baoa * baoa - r * r * baba
    h = b * b - a * c
    if h >= 0.0 and a > 1e-12:
        t = (-b - math.sqrt(h)) / a
        y = baoa + t * bard
        if y > 0.0 and y < baba:
            # body
            px = ox + dx * t - ax - bax * (y / baba)
            py = oy + dy * t - ay - bay * (y / baba)
            pz = oz + dz * t - az - baz * (y / baba)
            nl = math.sqrt(px * px + py * py + pz * pz)
            if t > 1e-4:
                return t, px / nl, py / nl, pz / nl
        else:
            # cap sphere
            cx = ax if y <= 0.0 else bx
            cy = ay if y <= 0.0 else by
            cz = az if y <= 0.0 else bz
            t2, nx, ny, nz = _sphere_hit(ox, oy, oz, dx, dy, dz, cx, cy, cz, r)
            if t2 > 1e-4:
                return t2, nx, ny, nz
    # also test both cap spheres directly (handles rays inside the infinite cylinder radius region)
    best = -1.0; bnx = 0.0; bny = 0.0; bnz = 0.0
    t2, nx, ny, nz = _sphere_hit(ox, oy, oz, dx, dy, dz, ax, ay, az, r)
    if t2 > 1e-4:
        best = t2; bnx = nx; bny = ny; bnz = nz
    t3, nx, ny, nz = _sphere_hit(ox, oy, oz, dx, dy, dz, bx, by, bz, r)
    if t3 > 1e-4 and (best < 0.0 or t3 < best):
        best = t3; bnx = nx; bny = ny; bnz = nz
    return best, bnx, bny, bnz


@njit(inline='always', fastmath=True)
def _cyl_hit(ox, oy, oz, dx, dy, dz, cx, y0, cz, r0, y1, r1):
    """Vertical truncated cone (r0 at y0, r1 at y1) with flat caps."""
    best = -1.0; bnx = 0.0; bny = 1.0; bnz = 0.0
    dyc = y1 - y0
    k = 0.0 if abs(dyc) < 1e-9 else (r1 - r0) / dyc
    # side: (x)^2 + (z)^2 = (r0 + k*(y-y0))^2 with x=ox+dx t ...
    Rx = ox - cx; Rz = oz - cz
    ra = r0 + k * (oy - y0)
    A = dx * dx + dz * dz - (k * dy) * (k * dy)
    B = 2.0 * (Rx * dx + Rz * dz - ra * k * dy)
    C = Rx * Rx + Rz * Rz - ra * ra
    if abs(A) > 1e-12:
        disc = B * B - 4.0 * A * C
        if disc >= 0.0:
            sq = math.sqrt(disc)
            for sgn in (-1.0, 1.0):
                t = (-B + sgn * sq) / (2.0 * A)
                if t > 1e-4:
                    yy = oy + dy * t
                    if yy >= min(y0, y1) and yy <= max(y0, y1):
                        if best < 0.0 or t < best:
                            rr = r0 + k * (yy - y0)
                            px = ox + dx * t - cx; pz = oz + dz * t - cz
                            nx = px; ny = -k * rr; nz = pz
                            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
                            if nl > 1e-9:
                                best = t; bnx = nx / nl; bny = ny / nl; bnz = nz / nl
    # caps
    if abs(dy) > 1e-9:
        for (cy, cr, ny_) in ((y0, r0, -1.0), (y1, r1, 1.0)):
            t = (cy - oy) / dy
            if t > 1e-4 and (best < 0.0 or t < best):
                px = ox + dx * t - cx; pz = oz + dz * t - cz
                if px * px + pz * pz <= cr * cr + 1e-9:
                    best = t; bnx = 0.0; bny = ny_; bnz = 0.0
    return best, bnx, bny, bnz


@njit(inline='always', fastmath=True)
def _quad_hit(ox, oy, oz, dx, dy, dz, axis, coord, a0, a1, b0, b1):
    if axis == 0:
        if abs(dx) < 1e-12: return -1.0, 0.0, 0.0, 0.0
        t = (coord - ox) / dx
        if t < 1e-4: return -1.0, 0.0, 0.0, 0.0
        a = oz + dz * t; b = oy + dy * t
        if a < a0 or a > a1 or b < b0 or b > b1: return -1.0, 0.0, 0.0, 0.0
        return t, (1.0 if dx < 0 else -1.0), 0.0, 0.0
    if axis == 1:
        if abs(dy) < 1e-12: return -1.0, 0.0, 0.0, 0.0
        t = (coord - oy) / dy
        if t < 1e-4: return -1.0, 0.0, 0.0, 0.0
        a = ox + dx * t; b = oz + dz * t
        if a < a0 or a > a1 or b < b0 or b > b1: return -1.0, 0.0, 0.0, 0.0
        return t, 0.0, (1.0 if dy < 0 else -1.0), 0.0
    if abs(dz) < 1e-12: return -1.0, 0.0, 0.0, 0.0
    t = (coord - oz) / dz
    if t < 1e-4: return -1.0, 0.0, 0.0, 0.0
    a = ox + dx * t; b = oy + dy * t
    if a < a0 or a > a1 or b < b0 or b > b1: return -1.0, 0.0, 0.0, 0.0
    return t, 0.0, 0.0, (1.0 if dz < 0 else -1.0)


@njit(inline='always', fastmath=True)
def _prim_hit(i, pt, pc, pd, pr, prot, ox, oy, oz, dx, dy, dz, tmax):
    ty = pt[i]
    if ty == 0:
        return _sphere_hit(ox, oy, oz, dx, dy, dz, pc[i, 0], pc[i, 1], pc[i, 2], pr[i, 0])
    if ty == 1:
        # ellipsoid: rotate ray into local space (M rows = local->world)
        cx = pc[i, 0]; cy = pc[i, 1]; cz = pc[i, 2]
        # cheap bounding-sphere reject (max axis radius)
        rmax = pd[i, 0]
        if pd[i, 1] > rmax: rmax = pd[i, 1]
        if pd[i, 2] > rmax: rmax = pd[i, 2]
        lx = ox - cx; ly = oy - cy; lz = oz - cz
        bq = lx * dx + ly * dy + lz * dz
        cq = lx * lx + ly * ly + lz * lz - rmax * rmax
        if bq * bq - cq < 0.0 and cq > 0.0:
            return -1.0, 0.0, 0.0, 0.0
        if cq > 0.0 and bq > 0.0:
            return -1.0, 0.0, 0.0, 0.0
        m0 = prot[i, 0]; m1 = prot[i, 1]; m2 = prot[i, 2]
        m3 = prot[i, 3]; m4 = prot[i, 4]; m5 = prot[i, 5]
        m6 = prot[i, 6]; m7 = prot[i, 7]; m8 = prot[i, 8]
        ax = pd[i, 0]; ay = pd[i, 1]; az = pd[i, 2]
        # local = M^T * v
        lox = (m0 * lx + m3 * ly + m6 * lz) / ax
        loy = (m1 * lx + m4 * ly + m7 * lz) / ay
        loz = (m2 * lx + m5 * ly + m8 * lz) / az
        ldx = (m0 * dx + m3 * dy + m6 * dz) / ax
        ldy = (m1 * dx + m4 * dy + m7 * dz) / ay
        ldz = (m2 * dx + m5 * dy + m8 * dz) / az
        aq = ldx * ldx + ldy * ldy + ldz * ldz
        if aq < 1e-12:
            return -1.0, 0.0, 0.0, 0.0
        b = lox * ldx + loy * ldy + loz * ldz
        c = lox * lox + loy * loy + loz * loz - 1.0
        h = b * b - aq * c
        if h < 0.0:
            return -1.0, 0.0, 0.0, 0.0
        h = math.sqrt(h)
        t = (-b - h) / aq
        if t < 1e-4:
            t = (-b + h) / aq
            if t < 1e-4 or t > tmax:
                return -1.0, 0.0, 0.0, 0.0
        elif t > tmax:
            return -1.0, 0.0, 0.0, 0.0
        qx = lox + ldx * t; qy = loy + ldy * t; qz = loz + ldz * t
        # local normal = q (unit sphere normal), world = M * q
        nx = m0 * qx + m1 * qy + m2 * qz
        ny = m3 * qx + m4 * qy + m5 * qz
        nz = m6 * qx + m7 * qy + m8 * qz
        nl = math.sqrt(nx * nx + ny * ny + nz * nz)
        return t, nx / nl, ny / nl, nz / nl
    if ty == 2:
        mx_ = 0.5 * (pc[i, 0] + pd[i, 0]); my_ = 0.5 * (pc[i, 1] + pd[i, 1]); mz_ = 0.5 * (pc[i, 2] + pd[i, 2])
        ex_ = 0.5 * (pd[i, 0] - pc[i, 0]); ey_ = 0.5 * (pd[i, 1] - pc[i, 1]); ez_ = 0.5 * (pd[i, 2] - pc[i, 2])
        rb = math.sqrt(ex_ * ex_ + ey_ * ey_ + ez_ * ez_) + pr[i, 0]
        lx_ = ox - mx_; ly_ = oy - my_; lz_ = oz - mz_
        bq = lx_ * dx + ly_ * dy + lz_ * dz
        cq = lx_ * lx_ + ly_ * ly_ + lz_ * lz_ - rb * rb
        if bq * bq - cq < 0.0 or (cq > 0.0 and bq > 0.0):
            return -1.0, 0.0, 0.0, 0.0
        return _caps_hit(ox, oy, oz, dx, dy, dz, pc[i, 0], pc[i, 1], pc[i, 2], pd[i, 0], pd[i, 1], pd[i, 2], pr[i, 0])
    if ty == 3:
        return _rbox_hit(ox, oy, oz, dx, dy, dz, pc[i, 0], pc[i, 1], pc[i, 2], pd[i, 0], pd[i, 1], pd[i, 2], pr[i, 0], tmax)
    if ty == 4:
        return _cyl_hit(ox, oy, oz, dx, dy, dz, pc[i, 0], pc[i, 1], pc[i, 2], pd[i, 0], pd[i, 1], pd[i, 2])
    if ty == 6:
        return _box_hit(ox, oy, oz, dx, dy, dz, pc[i, 0] - pd[i, 0], pc[i, 0] + pd[i, 0], pc[i, 1] - pd[i, 1], pc[i, 1] + pd[i, 1], pc[i, 2] - pd[i, 2], pc[i, 2] + pd[i, 2])
    return _quad_hit(ox, oy, oz, dx, dy, dz, int(pr[i, 0]), pr[i, 1], pc[i, 0], pc[i, 1], pd[i, 0], pd[i, 1])


@njit(inline='always', fastmath=True)
def _box_hit(ox, oy, oz, dx, dy, dz, x0, x1, y0, y1, z0, z1):
    tmin = 1e-4; tmax = BIG
    nx = 0.0; ny = 0.0; nz = 0.0
    if abs(dx) < 1e-12:
        if ox < x0 or ox > x1:
            return -1.0, 0.0, 0.0, 0.0
    else:
        inv = 1.0 / dx
        ta = (x0 - ox) * inv; tb = (x1 - ox) * inv
        s = -1.0
        if ta > tb:
            ta, tb = tb, ta; s = 1.0
        if ta > tmin:
            tmin = ta; nx = s; ny = 0.0; nz = 0.0
        if tb < tmax:
            tmax = tb
        if tmin > tmax:
            return -1.0, 0.0, 0.0, 0.0
    if abs(dy) < 1e-12:
        if oy < y0 or oy > y1:
            return -1.0, 0.0, 0.0, 0.0
    else:
        inv = 1.0 / dy
        ta = (y0 - oy) * inv; tb = (y1 - oy) * inv
        s = -1.0
        if ta > tb:
            ta, tb = tb, ta; s = 1.0
        if ta > tmin:
            tmin = ta; nx = 0.0; ny = s; nz = 0.0
        if tb < tmax:
            tmax = tb
        if tmin > tmax:
            return -1.0, 0.0, 0.0, 0.0
    if abs(dz) < 1e-12:
        if oz < z0 or oz > z1:
            return -1.0, 0.0, 0.0, 0.0
    else:
        inv = 1.0 / dz
        ta = (z0 - oz) * inv; tb = (z1 - oz) * inv
        s = -1.0
        if ta > tb:
            ta, tb = tb, ta; s = 1.0
        if ta > tmin:
            tmin = ta; nx = 0.0; ny = 0.0; nz = s
        if tb < tmax:
            tmax = tb
        if tmin > tmax:
            return -1.0, 0.0, 0.0, 0.0
    return tmin, nx, ny, nz


@njit(inline='always', fastmath=True)
def _trace(ox, oy, oz, dx, dy, dz, pt, pc, pd, pr, prot, pbound, pbc, tmax, interior):
    best = tmax; bi = -1
    bnx = 0.0; bny = 0.0; bnz = 0.0
    n = pt.shape[0]
    for i in range(n):
        # bounding-sphere reject
        br = pbound[i]
        lx = pbc[i, 0] - ox; ly = pbc[i, 1] - oy; lz = pbc[i, 2] - oz
        bq = lx * dx + ly * dy + lz * dz
        cq = lx * lx + ly * ly + lz * lz - br * br
        if cq > 0.0 and (bq < 0.0 or bq * bq < cq):
            continue
        t, nx, ny, nz = _prim_hit(i, pt, pc, pd, pr, prot, ox, oy, oz, dx, dy, dz, best)
        if t > 0.0 and t < best:
            best = t; bi = i; bnx = nx; bny = ny; bnz = nz
    return best, bi, bnx, bny, bnz


@njit(inline='always', fastmath=True)
def _occluded(ox, oy, oz, dx, dy, dz, maxd, pt, pc, pd, pr, prot, occ_idx, nocc):
    for k in range(nocc):
        i = occ_idx[k]
        ty = pt[i]
        if ty == 3:
            t0, t1 = _aabb(ox, oy, oz, dx, dy, dz, pc[i, 0] - pd[i, 0] - pr[i, 0], pc[i, 1] - pd[i, 1] - pr[i, 0], pc[i, 2] - pd[i, 2] - pr[i, 0],
                           pc[i, 0] + pd[i, 0] + pr[i, 0], pc[i, 1] + pd[i, 1] + pr[i, 0], pc[i, 2] + pd[i, 2] + pr[i, 0])
            if t0 < 0.0 or t0 > maxd:
                continue
            t = t0
            t1c = t1 if t1 < maxd else maxd
            for _ in range(16):
                sd = _rbox_sdf(ox + dx * t, oy + dy * t, oz + dz * t, pc[i, 0], pc[i, 1], pc[i, 2], pd[i, 0], pd[i, 1], pd[i, 2], pr[i, 0])
                if sd < 0.002:
                    return True
                t += sd * 0.9
                if t > t1c:
                    break
        elif ty == 5:
            t, nx, ny, nz = _quad_hit(ox, oy, oz, dx, dy, dz, int(pr[i, 0]), pr[i, 1], pc[i, 0], pc[i, 1], pd[i, 0], pd[i, 1])
            if t > 0.0 and t < maxd:
                return True
        else:
            t, nx, ny, nz = _prim_hit(i, pt, pc, pd, pr, prot, ox, oy, oz, dx, dy, dz, maxd)
            if t > 0.0 and t < maxd:
                return True
    return False


@njit(fastmath=True, cache=True)
def _samp_tex(T, TWN, THN, tid, u, v):
    w = TWN[tid]; h = THN[tid]
    fu = u * w - 0.5
    fv = v * h - 0.5
    x0 = int(math.floor(fu)); y0 = int(math.floor(fv))
    tx = fu - x0; ty = fv - y0
    x0 = x0 % w
    if x0 < 0: x0 += w
    x1 = (x0 + 1) % w
    y0 = y0 % h
    if y0 < 0: y0 += h
    y1 = (y0 + 1) % h
    r = (T[tid, y0, x0, 0] * (1 - tx) + T[tid, y0, x1, 0] * tx) * (1 - ty) + (T[tid, y1, x0, 0] * (1 - tx) + T[tid, y1, x1, 0] * tx) * ty
    g = (T[tid, y0, x0, 1] * (1 - tx) + T[tid, y0, x1, 1] * tx) * (1 - ty) + (T[tid, y1, x0, 1] * (1 - tx) + T[tid, y1, x1, 1] * tx) * ty
    b = (T[tid, y0, x0, 2] * (1 - tx) + T[tid, y0, x1, 2] * tx) * (1 - ty) + (T[tid, y1, x0, 2] * (1 - tx) + T[tid, y1, x1, 2] * tx) * ty
    return r, g, b


@njit(inline='always', fastmath=True)
def _hash1(x):
    s = math.sin(x * 12.9898) * 43758.5453
    return s - math.floor(s)






@njit(fastmath=True, cache=True)
def _tex_l(T, TWN, THN, tid, u, v):
    w = TWN[tid]; h = THN[tid]
    x = int(u * w) % w
    if x < 0: x += w
    y = int(v * h) % h
    if y < 0: y += h
    return 0.35 * T[tid, y, x, 0] + 0.45 * T[tid, y, x, 1] + 0.20 * T[tid, y, x, 2]

@njit(fastmath=True)
def _shade(hx, hy, hz, px, py, nx, ny, nz, dx, dy, dz, t, tu, tv, alb_r, alb_g, alb_b, mid, spec, bump, tid, tsc_u, tsc_v,
           face_a, er, eg, eb, T, TWN, THN,
           lpos, lcol, lint, lrng, nlights,
           amb_r, amb_g, amb_b, amb_i, fog_r, fog_g, fog_b, fog_near, fog_far, expo,
           pt, pc, pd, pr, prot, occ_idx, nocc):
    # ---------- bump mapping (perturb the shading normal from the texture gradient) ----------
    nbx = nx; nby = ny; nbz = nz
    if bump > 0.0 and tid >= 0:
        tux = ny * 0.37 - nz * 0.91; tuy = nz * 0.31 - nx * 0.37; tuz = nx * 0.91 - ny * 0.31
        tl = math.sqrt(tux * tux + tuy * tuy + tuz * tuz) + 1e-9
        tux /= tl; tuy /= tl; tuz /= tl
        tvx = ny * tuz - nz * tuy; tvy = nz * tux - nx * tuz; tvz = nx * tuy - ny * tux
        du = 0.010 / (tsc_u + 1e-6); dv = 0.010 / (tsc_v + 1e-6)
        lu0 = _tex_l(T, TWN, THN, tid, tu, tv)
        q1 = _tex_l(T, TWN, THN, tid, tu + du, tv)
        q2 = _tex_l(T, TWN, THN, tid, tu, tv + dv)
        gu = (q1 - lu0) * bump
        gv = (q2 - lu0) * bump
        nbx = nx - gu * tux - gv * tvx
        nby = ny - gu * tuy - gv * tvy
        nbz = nz - gu * tuz - gv * tvz
        bl = math.sqrt(nbx * nbx + nby * nby + nbz * nbz) + 1e-9
        nbx /= bl; nby /= bl; nbz /= bl

    # ---------- shading ----------
    hemi = 0.55 + 0.45 * ((nby + 1.0) * 0.5)
    cr = alb_r * amb_r * amb_i * hemi
    cg = alb_g * amb_g * amb_i * hemi
    cb = alb_b * amb_b * amb_i * hemi
    vx = -dx; vy = -dy; vz = -dz
    ndv = nbx * vx + nby * vy + nbz * vz
    if ndv < 0.0:
        ndv = 0.0
    fres = (1.0 - ndv) ** 3
    for li in range(nlights):
        lx_ = lpos[li, 0] - hx; ly_ = lpos[li, 1] - hy; lz_ = lpos[li, 2] - hz
        d2 = lx_ * lx_ + ly_ * ly_ + lz_ * lz_
        dist = math.sqrt(d2)
        if dist > lrng[li] * 1.6 or dist < 1e-4:
            continue
        inv = 1.0 / dist
        lx_ *= inv; ly_ *= inv; lz_ *= inv
        ndl = nbx * lx_ + nby * ly_ + nbz * lz_
        wrap = (ndl + 0.42) / 1.42
        if wrap <= 0.0:
            continue
        if wrap > 1.0: wrap = 1.0
        wrap = wrap ** 1.25
        jx = (_hash1(hx * 91.7 + hy * 13.3 + px * 0.171) - 0.5) * 0.045
        jy = (_hash1(hy * 57.3 + hz * 17.1 + py * 0.173) - 0.5) * 0.045
        jz = (_hash1(hz * 73.9 + hx * 11.7 + px * 0.179) - 0.5) * 0.045
        sx2 = lx_ + jx; sy2 = ly_ + jy; sz2 = lz_ + jz
        sn = math.sqrt(sx2 * sx2 + sy2 * sy2 + sz2 * sz2)
        sx2 /= sn; sy2 /= sn; sz2 /= sn
        if li < 1 and _occluded(hx + nx * 0.004, hy + ny * 0.004, hz + nz * 0.004, sx2, sy2, sz2, dist - 0.02, pt, pc, pd, pr, prot, occ_idx, nocc):
            vis = 0.0
        else:
            vis = 1.0
        xr = dist / lrng[li]
        win = 1.0 - xr * xr
        if win <= 0.0:
            continue
        win = win * win
        att = lint[li] * win / (1.0 + 0.35 * d2)
        lw = att * wrap * (0.16 + 0.84 * vis)
        cr += alb_r * lcol[li, 0] * lw
        cg += alb_g * lcol[li, 1] * lw
        cb += alb_b * lcol[li, 2] * lw
        graze = 0.5 + 0.5 * ndl
        rw = att * fres * graze * (0.30 + 0.70 * vis) * 0.30
        cr += (alb_r * 0.72 + 0.28) * lcol[li, 0] * rw
        cg += (alb_g * 0.72 + 0.28) * lcol[li, 1] * rw
        cb += (alb_b * 0.72 + 0.28) * lcol[li, 2] * rw
        if spec > 0.0 and vis > 0.5:
            hx2 = lx_ + vx; hy2 = ly_ + vy; hz2 = lz_ + vz
            hn = math.sqrt(hx2 * hx2 + hy2 * hy2 + hz2 * hz2)
            if hn > 1e-6:
                ndh = (nbx * hx2 + nby * hy2 + nbz * hz2) / hn
                if ndh > 0.0:
                    spw = spec * ((ndh ** 110.0) * 2.2 + (ndh ** 16.0) * 0.10) * att * (0.30 + 0.55 * fres + 0.30 * wrap)
                    if spw > 1.1: spw = 1.1
                    cr += lcol[li, 0] * spw
                    cg += lcol[li, 1] * spw
                    cb += lcol[li, 2] * spw
    if er > 0.0 or eg > 0.0 or eb > 0.0:
        cr += er; cg += eg; cb += eb
    if face_a > 0.01:
        ink_r = 0.030; ink_g = 0.019; ink_b = 0.027
        cr = cr * (1.0 - face_a) + ink_r * face_a * 1.2
        cg = cg * (1.0 - face_a) + ink_g * face_a * 1.2
        cb = cb * (1.0 - face_a) + ink_b * face_a * 1.2
    if t > fog_near:
        fk = (t - fog_near) / (fog_far - fog_near)
        if fk > 1.0: fk = 1.0
        cr = cr * (1 - fk) + fog_r * fk
        cg = cg * (1 - fk) + fog_g * fk
        cb = cb * (1 - fk) + fog_b * fk
    cr = max(0.0, cr * expo * 0.66); cg = max(0.0, cg * expo * 0.66); cb = max(0.0, cb * expo * 0.66)
    cr = (cr * (2.51 * cr + 0.03)) / (cr * (2.43 * cr + 0.59) + 0.14)
    cg = (cg * (2.51 * cg + 0.03)) / (cg * (2.43 * cg + 0.59) + 0.14)
    cb = (cb * (2.51 * cb + 0.03)) / (cb * (2.43 * cb + 0.59) + 0.14)
    if cr > 1.0: cr = 1.0
    if cg > 1.0: cg = 1.0
    if cb > 1.0: cb = 1.0
    return cr, cg, cb


@njit(parallel=True, fastmath=True, cache=True)
def render_kernel(ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz, tan_half, aspect, W, H,
                  pt, pc, pd, pr, prot, pmat, occ_idx, nocc, pbound, pbc,
                  mcol, mspec, memit, mtex, mtpat, mtsc, mbump,
                  lpos, lcol, lint, lrng, nlights,
                  amb_r, amb_g, amb_b, amb_i,
                  fog_r, fog_g, fog_b, fog_near, fog_far,
                  bg_r, bg_g, bg_b, expo, interior,
                  T, TWN, THN,
                  face_tex, face_prim, fcx, fcy, fcz, fR, fm0, fm1, fm2, fm3, fm4, fm5, fm6, fm7, fm8,
                  nface, fprim, fcx_a, fcy_a, fcz_a, fR_a, fm_a, FT,
                  out_rgb, out_obj, out_dep, out_nrm, out_face):
    fh = face_tex.shape[0]; fw = face_tex.shape[1]
    fsh = FT.shape[1]; fsw = FT.shape[2]
    for py in prange(H):
        ndc_y = (1.0 - 2.0 * (py + 0.5) / H) * tan_half
        for px in range(W):
            ndc_x = (2.0 * (px + 0.5) / W - 1.0) * tan_half * aspect
            dx = fx + rx * ndc_x + ux * ndc_y
            dy = fy + ry * ndc_x + uy * ndc_y
            dz = fz + rz * ndc_x + uz * ndc_y
            nl = math.sqrt(dx * dx + dy * dy + dz * dz)
            dx /= nl; dy /= nl; dz /= nl
            t, i, nx, ny, nz = _trace(ox, oy, oz, dx, dy, dz, pt, pc, pd, pr, prot, pbound, pbc, BIG, interior)
            if i < 0:
                out_rgb[py, px, 0] = bg_r; out_rgb[py, px, 1] = bg_g; out_rgb[py, px, 2] = bg_b
                out_obj[py, px] = -1; out_dep[py, px] = BIG
                out_nrm[py, px, 0] = 0.0; out_nrm[py, px, 1] = 1.0; out_nrm[py, px, 2] = 0.0
                out_face[py, px] = 0.0
                continue
            hx = ox + dx * t; hy = oy + dy * t; hz = oz + dz * t
            if interior and (nx * dx + ny * dy + nz * dz) > 0.0:
                nx = -nx; ny = -ny; nz = -nz
            mid = pmat[i]
            typ = pt[i]
            # ---------- uv ----------
            u = 0.0; v = 0.0
            if typ == 5:
                ax = int(pr[i, 0])
                if ax == 0: u = hz; v = hy
                elif ax == 1: u = hx; v = hz
                else: u = hx; v = hy
            elif typ == 1:
                # local coords
                lx = hx - pc[i, 0]; ly = hy - pc[i, 1]; lz = hz - pc[i, 2]
                m0 = prot[i, 0]; m1 = prot[i, 1]; m2 = prot[i, 2]
                m3 = prot[i, 3]; m4 = prot[i, 4]; m5 = prot[i, 5]
                m6 = prot[i, 6]; m7 = prot[i, 7]; m8 = prot[i, 8]
                u = (m0 * lx + m3 * ly + m6 * lz) * 0.5 + 0.5
                v = -(m1 * lx + m4 * ly + m7 * lz) * 0.5 + 0.5
            elif typ == 0:
                u = math.atan2(nx, nz) * 0.15915494 + 0.5
                v = math.acos(max(-1.0, min(1.0, ny))) * 0.31830989
            elif typ == 4:
                u = math.atan2(hx - pc[i, 0], hz - pc[i, 2]) * 0.15915494 + 0.5
                v = hy
            elif typ == 2:
                # capsule: cylindrical uv around the segment axis (strands flow along the lock)
                axx = pd[i, 0] - pc[i, 0]; axy = pd[i, 1] - pc[i, 1]; axz = pd[i, 2] - pc[i, 2]
                axl = math.sqrt(axx * axx + axy * axy + axz * axz) + 1e-9
                axx /= axl; axy /= axl; axz /= axl
                rx_ = hx - pc[i, 0]; ry_ = hy - pc[i, 1]; rz_ = hz - pc[i, 2]
                v = (rx_ * axx + ry_ * axy + rz_ * axz) / axl + 0.5
                # perpendicular basis
                if abs(axx) < 0.9:
                    e1x = 0.0; e1y = -axz; e1z = axy
                else:
                    e1x = -axz; e1y = 0.0; e1z = axx
                e1l = math.sqrt(e1x * e1x + e1y * e1y + e1z * e1z) + 1e-9
                e1x /= e1l; e1y /= e1l; e1z /= e1l
                e2x = axy * e1z - axz * e1y; e2y = axz * e1x - axx * e1z; e2z = axx * e1y - axy * e1x
                u = math.atan2(rx_ * e2x + ry_ * e2y + rz_ * e2z, rx_ * e1x + ry_ * e1y + rz_ * e1z) * 0.15915494 + 0.5
            else:
                # world planar by dominant normal axis
                ax = 0 if abs(nx) >= abs(ny) and abs(nx) >= abs(nz) else (1 if abs(ny) >= abs(nz) else 2)
                if ax == 0: u = hz; v = hy
                elif ax == 1: u = hx; v = hz
                else: u = hx; v = hy

            alb_r = mcol[mid, 0]; alb_g = mcol[mid, 1]; alb_b = mcol[mid, 2]
            pat = mtpat[mid]
            tid = mtex[mid]
            if tid >= 0 and pat > 0:
                tu = u * mtsc[mid, 0]
                tv = v * mtsc[mid, 1]
                if pat == 1:      # tex luminance modulation
                    tr, tg, tb = _samp_tex(T, TWN, THN, tid, tu, tv)
                    lum = 0.4 * tr + 0.4 * tg + 0.2 * tb
                    f = 0.55 + 1.15 * lum
                    alb_r *= f; alb_g *= f; alb_b *= f
                elif pat == 2:    # direct texture
                    alb_r, alb_g, alb_b = _samp_tex(T, TWN, THN, tid, tu, tv)
                elif pat == 3:    # knit: texture lum maps to chevron brightness around base colour
                    tr, tg, tb = _samp_tex(T, TWN, THN, tid, tu, tv)
                    lum = 0.35 * tr + 0.45 * tg + 0.2 * tb
                    f = 0.42 + 1.15 * lum
                    alb_r *= f; alb_g *= f; alb_b *= f
                elif pat == 4:    # wood
                    tr, tg, tb = _samp_tex(T, TWN, THN, tid, tu, tv)
                    lum = 0.4 * tr + 0.4 * tg + 0.2 * tb
                    f = 0.35 + 1.7 * lum
                    alb_r *= f; alb_g *= f; alb_b *= f
            if pat == 6:  # book bands
                fy2 = v * 26.0
                band = 0.86 + 0.14 * math.sin(fy2)
                alb_r *= band; alb_g *= band; alb_b *= band
            elif pat == 7:  # rug
                # handled with world uv: u=x, v=z
                fx2 = u * 0.9; fz2 = v * 0.9
                fu = fx2 - math.floor(fx2); fv = fz2 - math.floor(fz2)
                border = fu < 0.09 or fu > 0.91 or fv < 0.09 or fv > 0.91
                if border:
                    alb_r = 0.86; alb_g = 0.72; alb_b = 0.52
                else:
                    gx = (fu * 5.0) - math.floor(fu * 5.0) - 0.5
                    gy = (fv * 7.0) - math.floor(fv * 7.0) - 0.5
                    dd = abs(gx) + abs(gy)
                    if dd < 0.24:
                        alb_r = 0.86; alb_g = 0.68; alb_b = 0.45
                    elif dd < 0.40:
                        alb_r = 0.72; alb_g = 0.26; alb_b = 0.18
                    else:
                        alb_r = 0.60; alb_g = 0.20; alb_b = 0.15
            elif pat == 8:  # floor planks
                fv = (v * 1.1) + u * 0.02
                plank = math.floor(fv * 4.0)
                gap = (fv * 4.0 - math.floor(fv * 4.0)) < 0.055
                tone = 0.86 + 0.26 * _hash1(plank * 3.7)
                alb_r *= tone; alb_g *= tone; alb_b *= tone
                if gap:
                    alb_r *= 0.55; alb_g *= 0.55; alb_b *= 0.55

            # ---------- face textures on head spheres (multi-face) ----------
            face_a = 0.0
            for fk in range(nface):
                if i == fprim[fk]:
                    lx = hx - fcx_a[fk]; ly = hy - fcy_a[fk]; lz = hz - fcz_a[fk]
                    lnx = fm_a[fk, 0] * nx + fm_a[fk, 3] * ny + fm_a[fk, 6] * nz
                    lny = fm_a[fk, 1] * nx + fm_a[fk, 4] * ny + fm_a[fk, 7] * nz
                    lnz = fm_a[fk, 2] * nx + fm_a[fk, 5] * ny + fm_a[fk, 8] * nz
                    az = math.atan2(lnx, lnz)
                    el = math.asin(max(-1.0, min(1.0, lny)))
                    if az > -1.05 and az < 1.05 and el > -0.85 and el < 0.95:
                        uu = (az + 1.05) / 2.10
                        vv = (0.95 - el) / 1.80
                        ix = int(uu * (fsw - 1)); iy = int(vv * (fsh - 1))
                        if ix >= 0 and ix < fsw and iy >= 0 and iy < fsh:
                            face_a = FT[fk, iy, ix]
                    out_face[py, px] = face_a
                    break
            if i == face_prim and nface == 0:
                lx = hx - fcx; ly = hy - fcy; lz = hz - fcz
                lnx = fm0 * nx + fm3 * ny + fm6 * nz
                lny = fm1 * nx + fm4 * ny + fm7 * nz
                lnz = fm2 * nx + fm5 * ny + fm8 * nz
                az = math.atan2(lnx, lnz)
                el = math.asin(max(-1.0, min(1.0, lny)))
                if az > -1.05 and az < 1.05 and el > -0.85 and el < 0.95:
                    uu = (az + 1.05) / 2.10
                    vv = (0.95 - el) / 1.80
                    ix = int(uu * (fw - 1)); iy = int(vv * (fh - 1))
                    if ix >= 0 and ix < fw and iy >= 0 and iy < fh:
                        face_a = face_tex[iy, ix]
                out_face[py, px] = face_a

            cr, cg, cb = _shade(hx, hy, hz, px, py, nx, ny, nz, dx, dy, dz, t, tu, tv, alb_r, alb_g, alb_b,
                                mid, mspec[mid], mbump[mid], tid, mtsc[mid, 0], mtsc[mid, 1],
                                face_a, memit[mid, 0], memit[mid, 1], memit[mid, 2], T, TWN, THN,
                                lpos, lcol, lint, lrng, nlights,
                                amb_r, amb_g, amb_b, amb_i, fog_r, fog_g, fog_b, fog_near, fog_far, expo,
                                pt, pc, pd, pr, prot, occ_idx, nocc)
            out_rgb[py, px, 0] = cr; out_rgb[py, px, 1] = cg; out_rgb[py, px, 2] = cb
            out_obj[py, px] = i
            out_dep[py, px] = t
            out_nrm[py, px, 0] = nx; out_nrm[py, px, 1] = ny; out_nrm[py, px, 2] = nz


@njit(parallel=True, fastmath=True, cache=True)
def outline_kernel(rgb, obj, dep, nrm, ink_r, ink_g, ink_b, strength, rad, out):
    H, W = obj.shape
    for py in prange(H):
        for px in range(W):
            e = 0.0
            o0 = obj[py, px]; d0 = dep[py, px]
            n0x = nrm[py, px, 0]; n0y = nrm[py, px, 1]; n0z = nrm[py, px, 2]
            for k in range(1, rad + 1):
                for (ddy, ddx) in ((0, k), (k, 0), (k, k), (k, -k)):
                    qy = py + ddy; qx = px + ddx
                    if qy < 0 or qy >= H or qx < 0 or qx >= W:
                        continue
                    o1 = obj[qy, qx]; d1 = dep[qy, qx]
                    if o1 != o0:
                        # ignore background-vs-background
                        if not (o0 < 0 and o1 < 0):
                            e = 1.0
                    elif o0 >= 0:
                        if abs(1.0 / d0 - 1.0 / d1) > 0.085:
                            e = 1.0
                        else:
                            dot = n0x * nrm[qy, qx, 0] + n0y * nrm[qy, qx, 1] + n0z * nrm[qy, qx, 2]
                            if dot < 0.62 and e < 0.85:
                                if 1.0 / d0 < 1.2:
                                    e = 0.85
            r = rgb[py, px, 0]; g = rgb[py, px, 1]; b = rgb[py, px, 2]
            if e > 0.0:
                a = e * strength
                r = r * (1.0 - a) + ink_r * a
                g = g * (1.0 - a) + ink_g * a
                b = b * (1.0 - a) + ink_b * a
            out[py, px, 0] = r; out[py, px, 1] = g; out[py, px, 2] = b



@njit(parallel=True, fastmath=True, cache=True)
def raster_fill_kernel(pxs, pys, pzs, faces, rpx, rpy, rpz, fwd_x, fwd_y, fwd_z, rightx, righty, rightz,
                       upx, upy, upz, tan_half, aspect, W, H, zbuf, out_rgb, out_mat, mcol, memit, amb_r, amb_g, amb_b, amb_i, expo):
    F = faces.shape[0]
    for f in prange(F):
        i0 = faces[f, 0]; i1 = faces[f, 1]; i2 = faces[f, 2]
        x0 = pxs[i0]; y0 = pys[i0]; z0 = pzs[i0]
        x1 = pxs[i1]; y1 = pys[i1]; z1 = pzs[i1]
        x2 = pxs[i2]; y2 = pys[i2]; z2 = pzs[i2]
        # project
        sx0 = 0.0; sy0 = 0.0; sz0 = 0.0; sx1 = 0.0; sy1 = 0.0; sz1 = 0.0; sx2 = 0.0; sy2 = 0.0; sz2 = 0.0
        ok = True
        for k in range(3):
            if k == 0: vx = x0 - rpx; vy = y0 - rpy; vz = z0 - rpz
            elif k == 1: vx = x1 - rpx; vy = y1 - rpy; vz = z1 - rpz
            else: vx = x2 - rpx; vy = y2 - rpy; vz = z2 - rpz
            dep = vx * fwd_x + vy * fwd_y + vz * fwd_z
            if dep < 0.05:
                ok = False
                break
            cx_ = vx * rightx + vy * righty + vz * rightz
            cy_ = vx * upx + vy * upy + vz * upz
            sx = (cx_ / dep / tan_half / aspect * 0.5 + 0.5) * W
            sy = (0.5 - cy_ / dep / tan_half * 0.5) * H
            if k == 0: sx0 = sx; sy0 = sy; sz0 = dep
            elif k == 1: sx1 = sx; sy1 = sy; sz1 = dep
            else: sx2 = sx; sy2 = sy; sz2 = dep
        if not ok:
            continue
        minx = int(min(sx0, min(sx1, sx2)))
        maxx = int(max(sx0, max(sx1, sx2))) + 1
        miny = int(min(sy0, min(sy1, sy2)))
        maxy = int(max(sy0, max(sy1, sy2))) + 1
        if maxx < 0 or minx >= W or maxy < 0 or miny >= H:
            continue
        if minx < 0: minx = 0
        if miny < 0: miny = 0
        if maxx > W: maxx = W
        if maxy > H: maxy = H
        if (maxx - minx) > 900:
            continue
        area = (sx1 - sx0) * (sy2 - sy0) - (sx2 - sx0) * (sy1 - sy0)
        if abs(area) < 1e-9:
            continue
        inv_area = 1.0 / area
        mi = mat_id = faces[f, 3]
        er = memit[mi, 0]; eg = memit[mi, 1]; eb = memit[mi, 2]
        cr0 = mcol[mi, 0] * amb_r * amb_i * 0.75 + er
        cg0 = mcol[mi, 1] * amb_g * amb_i * 0.75 + eg
        cb0 = mcol[mi, 2] * amb_b * amb_i * 0.75 + eb
        cr0 = max(0.0, cr0 * expo * 0.66); cg0 = max(0.0, cg0 * expo * 0.66); cb0 = max(0.0, cb0 * expo * 0.66)
        cr0 = (cr0 * (2.51 * cr0 + 0.03)) / (cr0 * (2.43 * cr0 + 0.59) + 0.14)
        cg0 = (cg0 * (2.51 * cg0 + 0.03)) / (cg0 * (2.43 * cg0 + 0.59) + 0.14)
        cb0 = (cb0 * (2.51 * cb0 + 0.03)) / (cb0 * (2.43 * cb0 + 0.59) + 0.14)
        for py in range(miny, maxy):
            for px in range(minx, maxx):
                fx_ = px + 0.5; fy_ = py + 0.5
                w0 = ((sx1 - fx_) * (sy2 - fy_) - (sx2 - fx_) * (sy1 - fy_)) * inv_area
                w1 = ((sx2 - fx_) * (sy0 - fy_) - (sx0 - fx_) * (sy2 - fy_)) * inv_area
                w2 = 1.0 - w0 - w1
                if w0 < -0.001 or w1 < -0.001 or w2 < -0.001:
                    continue
                iz = w0 / sz0 + w1 / sz1 + w2 / sz2
                if iz > zbuf[py, px]:
                    zbuf[py, px] = iz
                    out_rgb[py, px, 0] = cr0; out_rgb[py, px, 1] = cg0; out_rgb[py, px, 2] = cb0
                    out_mat[py, px] = mat_id + 1


@njit(parallel=True, fastmath=True, cache=True)
def raster_outline_kernel(out_mat, obj, strength, ink_r, ink_g, ink_b, out):
    H, W = obj.shape
    for py in prange(H):
        for px in range(W):
            m0 = out_mat[py, px]
            o0 = obj[py, px]
            r = out[py, px, 0] if m0 > 0 else 0.0
            g = out[py, px, 1] if m0 > 0 else 0.0
            b = out[py, px, 2] if m0 > 0 else 0.0
            if m0 > 0:
                e = 0.0
                if px > 0 and out_mat[py, px - 1] == 0: e = 1.0
                elif py > 0 and out_mat[py - 1, px] == 0: e = 1.0
                elif px > 0 and out_mat[py, px - 1] != m0: e = 1.0
                if e > 0.0:
                    a = e * strength
                    r = r * (1.0 - a) + ink_r * a
                    g = g * (1.0 - a) + ink_g * a
                    b = b * (1.0 - a) + ink_b * a
            out[py, px, 0] = r; out[py, px, 1] = g; out[py, px, 2] = b


def rasterize(surf_list, p, f, r, u, fov, W, H, scene=None, strength=0.92, ink=(0.052, 0.030, 0.040)):
    """surf_list: list of dict(px,py,pz,faces(n,4),rpx,rpy,rpz). Returns (rgb, mat_id_img)."""
    import numpy as _np
    pxs = _np.concatenate([s['px'] for s in surf_list])
    pys = _np.concatenate([s['py'] for s in surf_list])
    pzs = _np.concatenate([s['pz'] for s in surf_list])
    faces = _np.concatenate([s['faces'] for s in surf_list])
    rpx, rpy, rpz = surf_list[0]['rpx'], surf_list[0]['rpy'], surf_list[0]['rpz']
    tan_half = math.tan(math.radians(fov) / 2.0)
    zbuf = _np.zeros((H, W), _np.float32)
    rgb = _np.zeros((H, W, 3), _np.float32)
    mat_id = _np.zeros((H, W), _np.int32)
    mcol = scene.mcol if scene is not None else _np.zeros((1, 3))
    memit = scene.memit if scene is not None else _np.zeros((1, 3))
    amb = scene.amb if scene is not None else (1.0, 0.9, 0.8, 0.5)
    raster_fill_kernel(pxs, pys, pzs, faces, rpx, rpy, rpz,
                       f[0], f[1], f[2], r[0], r[1], r[2], u[0], u[1], u[2],
                       tan_half, W / H, W, H, zbuf, rgb, mat_id,
                       _np.asarray(mcol, _np.float64), _np.asarray(memit, _np.float64),
                       float(amb[0]), float(amb[1]), float(amb[2]), float(amb[3]), 1.0)
    out = _np.zeros_like(rgb)
    obj = _np.zeros((H, W), _np.int32)
    raster_outline_kernel(mat_id, obj, float(strength), float(ink[0]), float(ink[1]), float(ink[2]), out)
    return out, mat_id


def look_at(pos, target, up=(0.0, 1.0, 0.0), roll=0.0):
    p = np.asarray(pos, dtype=np.float64)
    t = np.asarray(target, dtype=np.float64)
    f = t - p
    f /= np.linalg.norm(f)
    u0 = np.asarray(up, dtype=np.float64)
    r = np.cross(f, u0)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        r2 = r * c + u * s
        u2 = -r * s + u * c
        r, u = r2, u2
    return p, f, r, u


def render(scene: Scene3D, cam_pos, cam_target, fov=38.0, W=1920, H=1080, roll=0.0, expo=1.0,
           face_tex=None, face_frame=None, outline=True, outline_rad=2, outline_strength=0.92, faces=None):
    """Render a frame. face_frame = dict(c=(x,y,z), R=r, rot=(9,)) for the head sphere (face_prim must be set)."""
    pk = scene.pack()
    p, f, r, u = look_at(cam_pos, cam_target, roll=roll)
    tan_half = math.tan(math.radians(fov) / 2.0)
    aspect = W / H
    out_rgb = np.zeros((H, W, 3), np.float32)
    out_obj = np.zeros((H, W), np.int32)
    out_dep = np.zeros((H, W), np.float32)
    out_nrm = np.zeros((H, W, 3), np.float32)
    out_face = np.zeros((H, W), np.float32)
    if face_tex is None:
        face_tex = np.zeros((8, 8), np.float32)
    if face_frame is None:
        face_frame = dict(c=(0, 0, 0), R=1.0, rot=(1, 0, 0, 0, 1, 0, 0, 0, 1))
    fm = face_frame['rot']
    fc = face_frame['c']
    # multi-face arrays (faces = [(prim, frame, tex), ...])
    if faces:
        face_n = len(faces)
        fprim_a = np.array([int(f[0]) for f in faces], np.int32)
        fcx_a = np.array([float(f[1]['c'][0]) for f in faces], np.float64)
        fcy_a = np.array([float(f[1]['c'][1]) for f in faces], np.float64)
        fcz_a = np.array([float(f[1]['c'][2]) for f in faces], np.float64)
        fR_a = np.array([float(f[1]['R']) for f in faces], np.float64)
        fm_a = np.array([list(f[1]['rot']) for f in faces], np.float64).reshape(face_n, 9)
        fsz = faces[0][2].shape[0]
        FT_a = np.zeros((face_n, fsz, fsz), np.float32)
        for k, fx_ in enumerate(faces):
            t = fx_[2]
            if t.shape[0] != fsz:
                t = np.asarray(Image.fromarray((t * 255).astype(np.uint8)).resize((fsz, fsz), Image.LANCZOS), np.float32) / 255.0
            FT_a[k] = t
    else:
        face_n = 0
        fprim_a = np.zeros(1, np.int32); fcx_a = np.zeros(1); fcy_a = np.zeros(1); fcz_a = np.zeros(1)
        fR_a = np.zeros(1); fm_a = np.zeros((1, 9)); FT_a = np.zeros((1, 8, 8), np.float32)
    render_kernel(float(p[0]), float(p[1]), float(p[2]), float(f[0]), float(f[1]), float(f[2]),
                  float(r[0]), float(r[1]), float(r[2]), float(u[0]), float(u[1]), float(u[2]),
                  float(tan_half), float(aspect), int(W), int(H),
                  pk['pt'], pk['pc'], pk['pd'], pk['pr'], pk['prot'], pk['pmat'], pk['occ_idx'], int(pk['nocc']),
                  pk['pbound'], pk['pbc'],
                  pk['mcol'], pk['mspec'], pk['memit'], pk['mtex'], pk['mtpat'], pk['mtsc'], pk['mbump'],
                  pk['lpos'], pk['lcol'], pk['lint'], pk['lrng'], int(pk['nlights']),
                  float(pk['amb'][0]), float(pk['amb'][1]), float(pk['amb'][2]), float(pk['amb'][3]),
                  float(pk['fogcol'][0]), float(pk['fogcol'][1]), float(pk['fogcol'][2]), float(pk['fog_near']), float(pk['fog_far']),
                  float(pk['bg'][0]), float(pk['bg'][1]), float(pk['bg'][2]), float(expo), int(pk['interior']),
                  pk['T'], pk['TWN'], pk['THN'],
                  np.ascontiguousarray(face_tex, dtype=np.float32), int(pk['face_prim']),
                  float(fc[0]), float(fc[1]), float(fc[2]), float(face_frame['R']),
                  float(fm[0]), float(fm[1]), float(fm[2]), float(fm[3]), float(fm[4]), float(fm[5]), float(fm[6]), float(fm[7]), float(fm[8]),
                  int(face_n), fprim_a, fcx_a, fcy_a, fcz_a, fR_a, fm_a, FT_a,
                  out_rgb, out_obj, out_dep, out_nrm, out_face)
    if outline:
        fin = np.zeros_like(out_rgb)
        ink = np.array([0.052, 0.030, 0.040], np.float32)  # dark aubergine ink (#2B1B2B-ish in linear)
        outline_kernel(out_rgb, out_obj, out_dep, out_nrm, float(ink[0]), float(ink[1]), float(ink[2]),
                       float(outline_strength), int(outline_rad), fin)
    else:
        fin = out_rgb
    return fin, out_obj, out_dep, out_face
