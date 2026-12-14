"""Arabic/Latin text renderer: HarfBuzz shaping + FreeType rasterisation.

Produces premultiplied RGBA float32 sprites. Outline is a round ring built with a
Euclidean distance transform (the same look as the style's text-shadow ring), which
is safe for connected Arabic letters (no -webkit-text-stroke jagged joins).
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import freetype
import uharfbuzz as hb
from PIL import Image
from scipy.ndimage import distance_transform_edt

from .gfx import hex_rgb

FONT_DIR = Path(__file__).resolve().parents[2] / 'assets' / 'fonts'

FONT_FILES = {
    ('cairo', 700): 'Cairo-Bold.ttf',
    ('cairo', 800): 'Cairo-ExtraBold.ttf',
    ('cairo', 900): 'Cairo-Black.ttf',
    ('montserrat', 700): 'Montserrat-Bold.ttf',
    ('montserrat', 800): 'Montserrat-ExtraBold.ttf',
    ('montserrat', 900): 'Montserrat-Black.ttf',
    ('tajawal', 400): 'Tajawal-Regular.ttf',
    ('tajawal', 500): 'Tajawal-Medium.ttf',
    ('tajawal', 700): 'Tajawal-Bold.ttf',
    ('tajawal', 800): 'Tajawal-ExtraBold.ttf',
    ('tajawal', 900): 'Tajawal-Black.ttf',
    ('nunitosans', 400): 'NunitoSans-Regular.ttf',
    ('nunitosans', 700): 'NunitoSans-Bold.ttf',
    ('nunitosans', 800): 'NunitoSans-ExtraBold.ttf',
    ('jetbrainsmono', 400): 'JetBrainsMono-Regular.ttf',
    ('almarai', 700): 'Almarai-Bold.ttf',
    ('almarai', 800): 'Almarai-ExtraBold.ttf',
}


@dataclass
class FontHandle:
    name: str
    ft: freetype.Face
    hb_font: hb.Font
    upem: int


@lru_cache(maxsize=64)
def get_font(family: str, weight: int = 400) -> FontHandle:
    family = family.lower()
    key = (family, weight)
    if key not in FONT_FILES:
        # nearest available weight
        cands = sorted({w for (f, w) in FONT_FILES if f == family}, key=lambda w: abs(w - weight))
        key = (family, cands[0])
    path = str(FONT_DIR / FONT_FILES[key])
    face = freetype.Face(path)
    blob = hb.Blob.from_file_path(path)
    hb_face = hb.Face(blob)
    hb_font = hb.Font(hb_face)
    return FontHandle(name=f"{family}-{weight}", ft=face, hb_font=hb_font, upem=face.units_per_EM)


def _is_arabic(text: str) -> bool:
    for ch in text:
        if '\u0600' <= ch <= '\u06FF' or '\u0750' <= ch <= '\u077F' or '\uFB50' <= ch <= '\uFDFF':
            return True
    return False


def _char_kind(ch: str):
    if ch.isascii() and ch.isalnum():
        return 'ltr'
    if '\u0600' <= ch <= '\u06FF' or '\u0750' <= ch <= '\u077F' or '\uFB50' <= ch <= '\uFDFF':
        return 'rtl'
    return None  # neutral / punctuation / space


def split_bidi_runs(text: str):
    """Split a logical string into directional runs [(text, 'ltr'|'rtl', gap_after_spaces)].

    Whitespace between runs becomes a neutral gap; neutrals/punctuation attach to the
    current run. Digits and Latin words become LTR runs that stay LTR inside Arabic.
    """
    tokens = []  # list of [core, kind]
    spaces = 0
    cur = ''
    cur_kind = None
    pending = ''

    def flush():
        nonlocal cur, cur_kind, spaces
        if cur:
            tokens.append((cur, cur_kind, spaces))
        cur, cur_kind, spaces = '', None, 0

    for ch in text:
        if ch == ' ':
            if cur_kind is None:
                pending += ' '
            else:
                spaces += 1
            continue
        k = _char_kind(ch)
        if k is None:
            # neutral: attach to current run (or pending)
            if cur_kind is None:
                pending += ch
            else:
                cur += ch
            continue
        if cur_kind is None:
            cur_kind = k
            cur = pending + ch
            pending = ''
        elif k == cur_kind:
            cur += ch
        else:
            flush()
            cur_kind = k
            cur = ch
    flush()
    if not tokens and pending:
        tokens.append((pending, 'rtl' if _is_arabic(text) else 'ltr', 0))
    if pending and tokens:
        c, kd, sp = tokens[-1]
        tokens[-1] = (c + pending, kd, sp)
    return tokens


def _shape_run(font: FontHandle, text: str, size_px: float, rtl: bool, tracking: float):
    """Shape a single-direction run. Returns ([(gid, x, y)], advance)."""
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.direction = 'rtl' if rtl else 'ltr'
    if rtl:
        buf.script = 'arab'
        buf.language = 'ar'
    else:
        buf.language = 'en'
    hb.shape(font.hb_font, buf, {'kern': True, 'liga': True, 'calt': True, 'mark': True, 'mkmk': True})
    scale = size_px / font.upem
    pen_x = 0.0
    pen_y = 0.0
    glyphs = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        glyphs.append((info.codepoint, pen_x + pos.x_offset * scale, pen_y + pos.y_offset * scale))
        pen_x += pos.x_advance * scale + tracking * size_px
        pen_y += pos.y_advance * scale
    return glyphs, pen_x


def shape_line(font: FontHandle, text: str, size_px: float, rtl: bool | None = None, tracking: float = 0.0,
               space_factor: float | None = None):
    """Shape one line with simple bidi word layout. Returns ([(gid, x_px, y_px)], advance_px).

    Word spacing is explicit (`space_factor * size_px`) instead of the font's own space
    advance, because Cairo/Tajawal ship a very narrow space that looks cramped in headings.
    """
    arabic = _is_arabic(text)
    if rtl is None:
        rtl = arabic
    if space_factor is None:
        space_factor = 0.24 if arabic else 0.28
    space_adv = space_factor * size_px
    # words with kinds; whitespace simply separates words
    raw_words = text.split()
    words = []
    for w in raw_words:
        runs = split_bidi_runs(w)
        for rt, kind, _sp in runs:
            if rt.strip():
                words.append((rt, kind))
    if not words:
        return [], 0.0
    shaped = []
    total = 0.0
    for i, (wt, kind) in enumerate(words):
        gl, adv = _shape_run(font, wt, size_px, kind == 'rtl', tracking)
        shaped.append((gl, adv))
        total += adv + (space_adv if i < len(words) - 1 else 0.0)
    glyphs = []
    if rtl:
        cursor = total
        for i, (gl, adv) in enumerate(shaped):
            cursor -= adv
            glyphs += [(g, x + cursor, y) for (g, x, y) in gl]
            cursor -= space_adv if i < len(shaped) - 1 else 0.0
    else:
        cursor = 0.0
        for i, (gl, adv) in enumerate(shaped):
            glyphs += [(g, x + cursor, y) for (g, x, y) in gl]
            cursor += adv + (space_adv if i < len(shaped) - 1 else 0.0)
    return glyphs, total


def measure(font: FontHandle, text: str, size_px: float, rtl: bool | None = None) -> float:
    _, adv = shape_line(font, text, size_px, rtl)
    return adv


def _rasterize_glyph_mask(font: FontHandle, glyphs, size_px: float, ss: int):
    """Rasterise shaped glyphs into a single supersampled alpha mask (float32).

    Returns (mask, ox, oy, baseline_y) where (ox, oy) is the mask canvas offset from
    the pen origin, baseline_y is the baseline inside the mask.
    """
    face = font.ft
    px_ss = max(1, int(round(size_px * ss)))
    face.set_pixel_sizes(0, px_ss)
    asc = face.size.ascender / 64.0
    desc = face.size.descender / 64.0  # negative
    s = px_ss / size_px  # actual supersample scale

    # First pass: glyph bitmaps
    placed = []
    min_x = min_y = 1e9
    max_x = max_y = -1e9
    for gid, gx, gy in glyphs:
        face.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        g = face.glyph
        bm = g.bitmap
        rows, width = bm.rows, bm.width
        bx = gx * s + g.bitmap_left
        by = -gy * s - g.bitmap_top  # relative to baseline (up is negative)
        if rows and width:
            buf = np.frombuffer(bytes(bm.buffer), dtype=np.uint8).reshape(rows, bm.pitch)[:, :width]
            placed.append((bx, by, buf))
            min_x = min(min_x, bx)
            min_y = min(min_y, by)
            max_x = max(max_x, bx + width)
            max_y = max(max_y, by + rows)
    pad = int(round(size_px * ss * 0.25)) + 8
    if not placed:
        return None, 0, 0, 0
    x0 = int(np.floor(min_x)) - pad
    y0 = int(np.floor(min_y)) - pad
    x1 = int(np.ceil(max_x)) + pad
    y1 = int(np.ceil(max_y)) + pad
    canvas = np.zeros((y1 - y0, x1 - x0), dtype=np.float32)
    for bx, by, buf in placed:
        ix = int(round(bx - x0))
        iy = int(round(by - y0))
        h, w = buf.shape
        region = canvas[iy:iy + h, ix:ix + w]
        np.maximum(region, buf.astype(np.float32) / 255.0, out=region)
    baseline_y = -y0  # baseline sits at local y=0 (plus glyphs gy already folded in)
    return canvas, x0, y0, baseline_y


def _downsample(mask: np.ndarray, ss: int) -> np.ndarray:
    if ss == 1:
        return mask
    h, w = mask.shape
    nw, nh = max(1, int(round(w / ss))), max(1, int(round(h / ss)))
    im = Image.fromarray(mask.astype(np.float32), mode='F').resize((nw, nh), Image.LANCZOS)
    return np.clip(np.asarray(im, dtype=np.float32), 0, 1)


def _with_outline(alpha: np.ndarray, outline_px: float, ss: int):
    """Return (fill_alpha, outline_alpha) using a Euclidean ring around the glyph mask."""
    if outline_px <= 0:
        return alpha, None
    solid = alpha > 0.35
    if not solid.any():
        return alpha, None
    dist = distance_transform_edt(~solid).astype(np.float32) / ss
    ring = np.clip(outline_px + 0.5 - dist, 0, 1)
    ring = np.where(solid, 1.0, ring)
    return alpha, ring


@lru_cache(maxsize=512)
def _line_sprite_cached(text: str, family: str, weight: int, size_px: float,
                        fill_rgba: tuple, outline_rgba: tuple | None, outline_px: float,
                        rtl: int | None, tracking: float, shadow_px: float):
    font = get_font(family, weight)
    glyphs, adv = shape_line(font, text, size_px, None if rtl is None else bool(rtl), tracking)
    ss = 2
    mask, ox, oy, baseline = _rasterize_glyph_mask(font, glyphs, size_px, ss)
    if mask is None:
        return None
    fill_a, ring_a = _with_outline(mask, outline_px * ss, ss)
    fill_a = _downsample(fill_a, ss)
    ring_a = _downsample(ring_a, ss) if ring_a is not None else None
    h, w = fill_a.shape
    out = np.zeros((h, w, 4), dtype=np.float32)
    fill = np.array(fill_rgba, dtype=np.float32)
    ocolor = np.array(outline_rgba, dtype=np.float32) if outline_rgba else None
    # ring (outline) first
    if ring_a is not None and ocolor is not None:
        ra = ring_a * ocolor[3]
        out[..., 0] += ra * ocolor[0]
        out[..., 1] += ra * ocolor[1]
        out[..., 2] += ra * ocolor[2]
        out[..., 3] = np.maximum(out[..., 3], ra)
        # fill over ring
        fa = fill_a * fill[3]
        out[..., 0] = out[..., 0] * (1 - fa) + fa * fill[0]
        out[..., 1] = out[..., 1] * (1 - fa) + fa * fill[1]
        out[..., 2] = out[..., 2] * (1 - fa) + fa * fill[2]
        out[..., 3] = out[..., 3] * (1 - fa) + fa
    else:
        fa = fill_a * fill[3]
        out[..., 0] = fa * fill[0]
        out[..., 1] = fa * fill[1]
        out[..., 2] = fa * fill[2]
        out[..., 3] = fa
    # soft drop shadow (optional) — blurred offset copy underneath for legibility on bright bgs
    if shadow_px > 0:
        from scipy.ndimage import gaussian_filter
        sh = gaussian_filter(fill_a, shadow_px * 0.6) * 0.45
        sy, sx = int(round(shadow_px * 0.5)), 0
        sh2 = np.zeros_like(sh)
        sh2[sy:, :] = sh[: sh.shape[0] - sy, :]
        base_a = out[..., 3]
        out[..., :3] = out[..., :3] * (1 - sh2[..., None]) + 0.0 * sh2[..., None]
        out[..., 3] = base_a * (1 - sh2) + sh2
    return out, ox / ss if False else None, baseline / ss


def line_sprite(text: str, family: str, weight: int, size_px: float,
                fill=(1, 1, 1, 1), outline=None, outline_px: float = 0.0,
                rtl: bool | None = None, tracking: float = 0.0, shadow_px: float = 0.0):
    """Rasterise a single line. Returns (premultiplied RGBA float32 sprite, baseline_y)."""
    if isinstance(fill, str):
        fill_rgba = tuple(list(hex_rgb(fill)) + [1.0])
    else:
        arr = np.asarray(fill, dtype=np.float32)
        fill_rgba = (float(arr[0]), float(arr[1]), float(arr[2]), float(arr[3]) if len(arr) > 3 else 1.0)
    out_rgba = None
    if outline is not None:
        if isinstance(outline, str):
            out_rgba = tuple(list(hex_rgb(outline)) + [1.0])
        else:
            arr = np.asarray(outline, dtype=np.float32)
            out_rgba = (float(arr[0]), float(arr[1]), float(arr[2]), float(arr[3]) if len(arr) > 3 else 1.0)
    res = _line_sprite_cached(text, family, int(weight), float(round(size_px, 2)), fill_rgba, out_rgba,
                              float(round(outline_px, 2)), None if rtl is None else int(rtl),
                              float(round(tracking, 4)), float(round(shadow_px, 2)))
    if res is None:
        return None, 0.0
    return res[0], res[2]


def wrap_lines(text: str, font: FontHandle, size_px: float, max_width: float, rtl: bool):
    """Greedy word wrap by measured advance."""
    words = text.split()
    lines, cur = [], ''
    for w in words:
        cand = (cur + ' ' + w).strip()
        if cur and measure(font, cand, size_px, rtl) > max_width:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def text_block(text: str, family: str, weight: int, size_px: float, max_width: float | None = None,
               line_height: float = 1.3, align: str = 'center', rtl: bool | None = None,
               fill=(1, 1, 1, 1), outline=None, outline_px: float = 0.0, tracking: float = 0.0,
               shadow_px: float = 0.0, max_lines: int | None = None):
    """Render a (wrapped) block. Returns (sprite, meta) — sprite is premultiplied RGBA float32.

    align: 'center' | 'left' | 'right' (visual alignment on the canvas).
    """
    if rtl is None:
        rtl = _is_arabic(text)
    font = get_font(family, weight)
    if max_width:
        lines = wrap_lines(text, font, size_px, max_width, rtl)
        if max_lines and len(lines) > max_lines:
            size_px = size_px * max_lines / len(lines) * 0.98
            lines = wrap_lines(text, font, size_px, max_width, rtl)
    else:
        lines = [text]
    sprites = []
    for ln in lines:
        sp, base = line_sprite(ln, family, weight, size_px, fill=fill, outline=outline,
                               outline_px=outline_px, rtl=rtl, tracking=tracking, shadow_px=shadow_px)
        if sp is None:
            continue
        sprites.append((sp, base))
    if not sprites:
        return None, {}
    line_gap = size_px * line_height
    max_w = max(sp.shape[1] for sp, _ in sprites)
    # vertical layout: place each line's baseline at k*line_gap, sprite origin = baseline - base
    first_base = sprites[0][1]
    total_h = int(round(first_base + line_gap * (len(sprites) - 1) + max(sp.shape[0] - b for sp, b in sprites)))
    canvas = np.zeros((total_h, max_w, 4), dtype=np.float32)
    for k, (sp, base) in enumerate(sprites):
        ly = int(round(first_base + k * line_gap - base))
        if align == 'center':
            lx = (max_w - sp.shape[1]) // 2
        elif align == 'right' or (align == 'start' and rtl):
            lx = max_w - sp.shape[1]
        else:
            lx = 0
        region = canvas[ly:ly + sp.shape[0], lx:lx + sp.shape[1]]
        a = sp[..., 3:4]
        region[..., :3] = region[..., :3] * (1 - a) + sp[..., :3]
        region[..., 3:4] = region[..., 3:4] * (1 - a) + a
    meta = {'lines': len(sprites), 'width': max_w, 'height': total_h, 'size': size_px,
            'line_gap': line_gap, 'baseline0': first_base}
    return canvas, meta
