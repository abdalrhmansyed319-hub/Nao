"""ui.py — cream + coral 'Khayal' AI chat screens (the monitor-dive layer).

All screens are drawn analytically with numpy sprites; Arabic text uses the
HarfBuzz/FreeType renderer in text.py (correct shaping, zero letter-spacing).
RTL layout: logical start = right side for the conversation column.
"""
from __future__ import annotations
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import text as T
from .gfx import hex_rgb, over, over_centered, solid_sprite, scale_sprite, new_frame
from .easing import clamp01, lerp, prog, EASE, noise1

UI = dict(
    bg='#FBF9F0', card='#FFFFFF', text='#A89E94', strong='#6B625A', coral='#F0987A',
    coral_soft='#F8C9B8', error='#E4684A', bubble='#F6ECDD', selected='#FBF0D9',
    line='#EFE8DC', bezel_top='#241E22', bezel_bot='#120E12', green='#3F8F5A',
    panel='#FFFFFF', track='#F1EAE0',
)


# --------------------------------------------------------------- primitives
@lru_cache(maxsize=64)
def rounded_rect(w: int, h: int, r: float, fill: str, shadow: float = 0.0, ss: int = 2):
    """Premultiplied RGBA rounded rectangle sprite (optionally with soft drop shadow)."""
    pad = int(shadow * 3) + 2 if shadow > 0 else 0
    W, H = int(w) + pad * 2, int(h) + pad * 2
    c = hex_rgb(fill)
    img = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([pad * ss, pad * ss, (pad + w) * ss - 1, (pad + h) * ss - 1], radius=r * ss, fill=255)
    m = np.asarray(img.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255.0
    out = np.zeros((H, W, 4), dtype=np.float32)
    if shadow > 0:
        sh = Image.new('L', (W, H), 0)
        ds = ImageDraw.Draw(sh)
        ds.rounded_rectangle([pad, pad + shadow * 0.35, pad + w, pad + h + shadow * 0.35], radius=r, fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(shadow * 0.55))
        sa = np.asarray(sh, dtype=np.float32) / 255.0 * 0.35
        sc = np.array([0.40, 0.30, 0.22], dtype=np.float32)
        out[..., 0] = sc[0] * sa
        out[..., 1] = sc[1] * sa
        out[..., 2] = sc[2] * sa
        out[..., 3] = sa
    # fill over shadow
    out[..., 0] = out[..., 0] * (1 - m) + c[0] * m
    out[..., 1] = out[..., 1] * (1 - m) + c[1] * m
    out[..., 2] = out[..., 2] * (1 - m) + c[2] * m
    out[..., 3] = out[..., 3] * (1 - m) + m
    return out, pad


@lru_cache(maxsize=32)
def ring_sprite(size: int, r: float, width: float, color: str, ss: int = 3):
    """Premultiplied RGBA ring (circle stroke)."""
    img = Image.new('L', (size * ss, size * ss), 0)
    d = ImageDraw.Draw(img)
    m = int(width * ss / 2)
    d.ellipse([m, m, size * ss - m - 1, size * ss - m - 1], outline=255, width=int(width * ss))
    a = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    c = hex_rgb(color)
    out = np.zeros((size, size, 4), dtype=np.float32)
    out[..., 0] = c[0] * a; out[..., 1] = c[1] * a; out[..., 2] = c[2] * a; out[..., 3] = a
    return out


@lru_cache(maxsize=32)
def disc_sprite(size: int, color: str, ss: int = 3):
    img = Image.new('L', (size * ss, size * ss), 0)
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, size * ss - 1, size * ss - 1], fill=255)
    a = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    c = hex_rgb(color)
    out = np.zeros((size, size, 4), dtype=np.float32)
    out[..., 0] = c[0] * a; out[..., 1] = c[1] * a; out[..., 2] = c[2] * a; out[..., 3] = a
    return out


def _over_at(dst, src, x, y, opacity=1.0):
    over(dst, src, int(round(x)), int(round(y)), opacity)


def _over_center(dst, src, cx, cy, opacity=1.0):
    over_centered(dst, src, cx, cy, opacity)


# --------------------------------------------------------------- small components
def _burst_sprite(size: int, spin_deg: float = 0.0, color: str = UI['coral']):
    """8 rounded bars radiating from centre (original Khayal mark)."""
    ss = 2
    S = size * ss
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = tuple(int(v * 255) for v in hex_rgb(color)) + (255,)
    cx = cy = S / 2
    bar_w = max(2, int(S * 0.085))
    r_in = S * 0.20
    r_out = S * 0.46
    for i in range(8):
        a = math.radians(spin_deg + i * 45.0)
        x0 = cx + math.sin(a) * r_in
        y0 = cy - math.cos(a) * r_in
        x1 = cx + math.sin(a) * r_out
        y1 = cy - math.cos(a) * r_out
        d.line([(x0, y0), (x1, y1)], fill=c, width=bar_w)
        for (px_, py_) in ((x0, y0), (x1, y1)):
            d.ellipse([px_ - bar_w / 2, py_ - bar_w / 2, px_ + bar_w / 2, py_ + bar_w / 2], fill=c)
    out = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    out[..., :3] *= out[..., 3:4]
    return out[..., :4].copy()


def draw_ui_frame(W: int, H: int, shot: dict, t: float, lang: str = 'ar') -> np.ndarray:
    """Render one frame of a UI screen shot.

    shot = dict(kind='picker'|'typing'|'thinking'|'error'|'control', t0, t1, ...)
    """
    u = min(W, H) / 100.0 * 1.28
    fr = new_frame(W, H, hex_rgb(UI['bg']))
    # top warm glow
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    glow = np.clip(1 - yy * 2.6, 0, 1) ** 1.6 * 0.55
    fr += glow * (np.array([1.0, 1.0, 0.99], np.float32) - fr)
    # slow push-in on the whole UI (keeps diving)
    dur = shot['t1'] - shot['t0']
    zoom = 1.0 + 0.06 * prog(t, shot['t0'], dur, 'inOut')
    # screen bezel bars top/bottom (small, keeps the "monitor" feeling at the edges)
    bz_top = solid_sprite(W, int(u * 2.2), UI['bezel_top'], 0.92)
    over(fr, bz_top, 0, 0)
    bz_bot = solid_sprite(W, int(u * 3.4), UI['bezel_bot'], 0.95)
    over(fr, bz_bot, 0, H - int(u * 3.4))
    # soft vignette inside the bezel bottom
    grad = np.linspace(0, 1, int(u * 3.4), dtype=np.float32)[:, None, None] ** 1.5 * 0.35
    fr[H - int(u * 3.4):, :, :] *= (1 - grad)

    # compose the UI layer at 1.0 scale then scale by zoom (transform origin 50% 30%)
    layer = np.zeros((H, W, 4), dtype=np.float32)
    kind = shot['kind']
    col_w = W * 0.50
    col_x = (W - col_w) / 2
    if lang == 'ar':
        rtl = True
    else:
        rtl = False

    def place(sprite, cx, cy, op=1.0):
        """Place premult sprite at centre (cx, cy) in layer space."""
        _over_center(layer, sprite, cx, cy, op)

    def card_at(sprite, pad, x_start, y_top, op=1.0, align='start'):
        """Place a rounded card at (x_start, y_top); returns bottom y. align 'start' = right for RTL."""
        sw = sprite.shape[1] - pad * 2
        x0 = (W - sw - (x_start if rtl else x_start)) if align == 'start' else x_start
        _over_at(layer, sprite, x_start - pad - (0 if not rtl else 0), y_top - pad, op)
        return y_top + (sprite.shape[0] - pad * 2)

    def draw_card(x0, y0, w, h, r=22.0, fill=UI['card'], shadow=18.0, op=1.0, pop=1.0, anchor='topleft'):
        """x0 for RTL = right edge."""
        sp, pad = rounded_rect(int(w), int(h), r, fill, shadow)
        if pop != 1.0:
            sp = scale_sprite(sp, pop)
            pad = int(pad * pop)
        if anchor == 'topleft':
            _over_at(layer, sp, x0 - pad, y0 - pad, op)
        else:  # x0 is right edge
            _over_at(layer, sp, x0 - w - pad, y0 - pad, op)

    header_y = H * 0.105
    # ---- header: Khayal mark + brand name at the logical start (right in RTL)
    mark_size = int(u * 6.4)
    burst = _burst_sprite(mark_size, spin_deg=(t * 18) % 360)
    brand_sp, _ = T.text_block('خيال 9' if lang == 'ar' else 'Khayal 9', 'cairo' if lang == 'ar' else 'montserrat', 800, u * 3.5, fill=UI['strong'], rtl=rtl)
    hdr_cy = header_y + u * 3.0
    if rtl:
        _over_at(layer, burst, col_x + col_w - mark_size, hdr_cy - mark_size / 2)
        _over_at(layer, brand_sp, col_x + col_w - mark_size - u * 1.6 - brand_sp.shape[1], hdr_cy - brand_sp.shape[0] / 2 + u * 0.2)
    else:
        _over_at(layer, burst, col_x, hdr_cy - mark_size / 2)
        _over_at(layer, brand_sp, col_x + mark_size + u * 1.6, hdr_cy - brand_sp.shape[0] / 2 + u * 0.2)

    # separator line
    line = solid_sprite(int(col_w), max(2, int(u * 0.18)), UI['line'], 0.8)
    _over_at(layer, line, col_x, header_y + u * 7.6)

    y = header_y + u * 11.0

    def appear(at, dur=0.35):
        """Return (dy_px, opacity, scale) for elements appearing at `at` (A3)."""
        p = prog(t, at, dur, 'outBackSoft')
        o = prog(t, at, 0.2, 'outCubic')
        return (1 - p) * 26.0 * (u / 10.8), o, 0.96 + 0.04 * p

    # ------------------------------------------------------------ PICKER T3
    if kind == 'picker':
        at0 = shot['t0'] + 0.35
        dy, o, sc = appear(at0)
        if o > 0:
            cw, ch = col_w * 0.62, u * 22.0
            cx0 = col_x + col_w - cw if rtl else col_x
            sp, pad = rounded_rect(int(cw), int(ch), 24.0, UI['card'], 20.0)
            _over_at(layer, sp, cx0 - pad, y + dy - pad, o)
            row_h = (ch - u * 2.6) / 2
            # selected row background
            sel, spad = rounded_rect(int(cw - u * 2.6), int(row_h), 18.0, UI['selected'], 0.0)
            _over_at(layer, sel, cx0 + u * 1.3, y + dy + u * 1.3, o)
            nm1, _ = T.text_block('خيال 9' if lang == 'ar' else 'Khayal 9', 'cairo' if rtl else 'montserrat', 800, u * 4.1, fill=UI['strong'], rtl=rtl)
            badge_txt, _ = T.text_block('جديد' if rtl else 'New', 'tajawal' if rtl else 'nunitosans', 700, u * 2.5, fill='#FFFFFF', rtl=rtl)
            bg_w = badge_txt.shape[1] + u * 2.8
            bg_h = u * 4.4
            badge_bg, bpad = rounded_rect(int(bg_w), int(bg_h), u * 2.2, UI['coral'], 0.0)
            chk = _check_sprite(int(u * 3.4), UI['strong'])
            row1_cy = y + dy + u * 1.3 + row_h / 2
            inner_pad = u * 3.4
            if rtl:
                _over_at(layer, nm1, cx0 + cw - inner_pad - nm1.shape[1], row1_cy - nm1.shape[0] / 2 - u * 0.1, o)
                bx = cx0 + cw - inner_pad - nm1.shape[1] - u * 1.6 - bg_w
                _over_at(layer, badge_bg, bx - bpad, row1_cy - bg_h / 2 - bpad, o)
                _over_center(layer, badge_txt, bx + bg_w / 2, row1_cy - u * 0.05, o)
                _over_at(layer, chk, cx0 + inner_pad - u * 0.6, row1_cy - chk.shape[0] / 2, o)
            else:
                _over_at(layer, nm1, cx0 + inner_pad, row1_cy - nm1.shape[0] / 2 - u * 0.1, o)
                bx = cx0 + inner_pad + nm1.shape[1] + u * 1.6
                _over_at(layer, badge_bg, bx - bpad, row1_cy - bg_h / 2 - bpad, o)
                _over_center(layer, badge_txt, bx + bg_w / 2, row1_cy - u * 0.05, o)
                _over_at(layer, chk, cx0 + cw - inner_pad - chk.shape[1] + u * 0.6, row1_cy - chk.shape[0] / 2, o)
            nm2, _ = T.text_block('خيال 8' if lang == 'ar' else 'Khayal 8', 'cairo' if rtl else 'montserrat', 700, u * 3.9, fill=UI['text'], rtl=rtl)
            row2_cy = y + dy + u * 1.3 + row_h * 1.5
            if rtl:
                _over_at(layer, nm2, cx0 + cw - inner_pad - nm2.shape[1], row2_cy - nm2.shape[0] / 2 - u * 0.1, o)
            else:
                _over_at(layer, nm2, cx0 + inner_pad, row2_cy - nm2.shape[0] / 2 - u * 0.1, o)
            cur_t = t - (shot['t0'] + 0.8)
            if cur_t > 0:
                mx = cx0 + cw * (0.55 if rtl else 0.42) + noise1(cur_t * 0.7, 3) * u * 0.6
                my = row1_cy + u * 1.2 + noise1(cur_t * 0.9, 8) * u * 0.4
                _over_at(layer, _cursor_sprite(u), mx, my, min(1.0, cur_t * 4))
            y += ch + u * 4.0

    # ------------------------------------------------------------ TYPING (composer) — shown in picker & typing shots
    if kind in ('picker', 'typing'):
        # composer bar at the bottom of the column
        comp_h = u * 9.4
        comp_y = H * 0.80 - comp_h
        dy, o, sc = appear(shot['t0'] + 0.15, 0.3)
        if o > 0:
            cw = col_w
            cx0 = col_x
            sp, pad = rounded_rect(int(cw), int(comp_h), 26.0, UI['card'], 16.0)
            sp = scale_sprite(sp, sc)
            _over_at(layer, sp, cx0 - int(pad * sc), comp_y + dy - int(pad * sc), o)
            # typed text
            full = shot.get('typed', '')
            type_at = shot['t0'] + shot.get('type_start', 1.6)
            cps = shot.get('cps', 13.0)
            n_chars = int(clamp01((t - type_at) * cps / max(1, len(full))) * len(full)) if t >= type_at else 0
            typed = full[:n_chars]
            if typed:
                tsp, _ = T.text_block(typed, 'tajawal' if rtl else 'nunitosans', 500 if rtl else 700, u * 3.7, fill=UI['strong'], rtl=rtl)
                tx = cx0 + cw - u * 16.5 - tsp.shape[1] if rtl else cx0 + u * 4.0
                ty = comp_y + dy + (comp_h - tsp.shape[0]) / 2
                _over_at(layer, tsp, tx, ty, o)
                # caret
                caretx = (cx0 + cw - u * 16.5 - tsp.shape[1] - u * 0.9) if rtl else (cx0 + u * 4.0 + tsp.shape[1] + u * 0.5)
                if (t * 2.0) % 1.0 < 0.55:
                    caret = solid_sprite(max(2, int(u * 0.32)), int(u * 4.2), UI['coral'], 1.0)
                    _over_at(layer, caret, caretx, comp_y + dy + (comp_h - u * 4.2) / 2, o)
            else:
                ph, _ = T.text_block('اكتب رسالة…' if rtl else 'Type a message…', 'tajawal' if rtl else 'nunitosans', 400, u * 3.5, fill=UI['text'], rtl=rtl)
                tx = cx0 + cw - u * 16.5 - ph.shape[1] if rtl else cx0 + u * 4.0
                _over_at(layer, ph, tx, comp_y + dy + (comp_h - ph.shape[0]) / 2, o * 0.8)
            # send button (coral circle with up arrow) on the logical end side
            sb = int(u * 6.6)
            sbx = (cx0 + u * 1.6) if rtl else (cx0 + cw - sb - u * 1.6)
            sby = comp_y + dy + (comp_h - sb) / 2
            sent = t >= shot['t0'] + shot.get('send_at', 99)
            press = 0.0
            if sent:
                press = prog(t, shot['t0'] + shot.get('send_at', 99), 0.18, 'outCubic')
            disc = disc_sprite(sb, UI['coral'])
            _over_at(layer, disc, sbx, sby, o)
            arrow = _arrow_up_sprite(int(sb * 0.42), '#FFFFFF')
            _over_at(layer, arrow, sbx + sb / 2 - arrow.shape[1] / 2, sby + sb / 2 - arrow.shape[0] / 2 - (1 - math.cos(press * math.pi)) * u * 0.3, o)
            if sent:
                # small pulse ring
                pr = prog(t, shot['t0'] + shot.get('send_at', 99), 0.45, 'outCubic')
                if pr < 1:
                    rr = int(sb * (1.0 + 0.7 * pr))
                    ring = ring_sprite(rr, 0, max(2, u * 0.3), UI['coral'])
                    _over_center(layer, ring, sbx + sb / 2, sby + sb / 2, (1 - pr) * 0.7)

    # ------------------------------------------------------------ user bubble (typing shot)
    if kind == 'typing':
        at = shot['t0'] + shot.get('bubble_at', 2.6)
        dy, o, sc = appear(at)
        if o > 0:
            full = shot.get('typed', '')
            txt_sp, meta = T.text_block(full, 'cairo' if rtl else 'montserrat', 700 if rtl else 700, u * 3.8, max_width=col_w * 0.62, align='center', fill=UI['strong'], line_height=1.5 if rtl else 1.35, rtl=rtl)
            bw = txt_sp.shape[1] + u * 7.0
            bh = txt_sp.shape[0] + u * 3.6
            sp, pad = rounded_rect(int(bw), int(bh), u * 2.8, UI['bubble'], 10.0)
            bx0 = col_x + col_w - bw if rtl else col_x
            _over_at(layer, sp, bx0 - pad, y + dy - pad, o)
            _over_center(layer, txt_sp, bx0 + bw / 2, y + dy + bh / 2, o)
            y += bh + u * 4.0

    # ------------------------------------------------------------ THINKING T4
    if kind == 'thinking':
        at0 = shot['t0'] + 0.2
        dy, o, sc = appear(at0)
        if o > 0:
            # user bubble repeated at top
            ub = shot.get('typed', '')
            ub_sp, _ = T.text_block(ub, 'cairo' if rtl else 'montserrat', 700, u * 3.8, max_width=col_w * 0.62, align='center', fill=UI['strong'], line_height=1.5 if rtl else 1.35, rtl=rtl)
            bw = ub_sp.shape[1] + u * 7.0
            bh = ub_sp.shape[0] + u * 3.6
            sp, pad = rounded_rect(int(bw), int(bh), u * 2.8, UI['bubble'], 10.0)
            bx0 = col_x + col_w - bw if rtl else col_x
            _over_at(layer, sp, bx0 - pad, y - pad, 1.0)
            _over_center(layer, ub_sp, bx0 + bw / 2, y + bh / 2, 1.0)
            y += bh + u * 5.0
            # thinking row: burst + label + counter
            tk = shot.get('thinking_at', 0.4) + shot['t0']
            tiny = 1.0 if t >= tk else 0.0
            if tiny:
                th_dy, th_o, th_sc = appear(tk)
                bsize = int(u * 5.2)
                bsp = _burst_sprite(bsize, spin_deg=(t * 120) % 360)
                _over_at(layer, bsp, col_x + (col_w - bsize if rtl else 0) - (0 if rtl else 0) + (0), y + th_dy, th_o)
                # label «جارٍ التفكير…» + mm:ss counter
                secs_from = shot.get('from', 0.0)
                secs_to = shot.get('to', 1.0)
                frac = clamp01((t - tk) / max(0.1, shot.get('think_dur', 3.2)))
                val = lerp(secs_from, secs_to, frac)
                mm = int(val // 60)
                ss = int(val % 60)
                label = 'جارٍ التفكير…' if rtl else 'Thinking…'
                lab_sp, _ = T.text_block(label, 'tajawal' if rtl else 'nunitosans', 700 if rtl else 700, u * 3.8, fill=UI['text'], rtl=rtl)
                cnt_sp, _ = T.text_block(f'{mm:02d}:{ss:02d}', 'jetbrainsmono', 400, u * 3.4, fill=UI['coral'], rtl=False)
                lx = col_x + col_w - bsize - u * 2.2 - lab_sp.shape[1] if rtl else col_x + bsize + u * 2.2
                _over_at(layer, lab_sp, lx, y + th_dy + ((bsize * 0.42) - lab_sp.shape[0] / 2) + u * 0.6, th_o)
                cx_ = (lx - u * 2.0 - cnt_sp.shape[1]) if rtl else (lx + lab_sp.shape[1] + u * 2.0)
                _over_at(layer, cnt_sp, cx_, y + th_dy + ((bsize * 0.42) - cnt_sp.shape[0] / 2) + u * 0.8, th_o)
                y += u * 9.5
        # done bubble (AI answer) appears at done_at
        done_at = shot.get('done_at')
        if done_at is not None:
            dy2, o2, sc2 = appear(done_at)
            if o2 > 0:
                ans = shot.get('answer', 'تمّ.')
                asp, _ = T.text_block(ans, 'cairo' if rtl else 'montserrat', 700, u * 4.4, fill=UI['strong'], rtl=rtl)
                # AI bubble aligned to logical start (right in RTL? no: AI replies from the assistant side = same side as header = right in RTL)
                bw = asp.shape[1] + u * 7.4
                bh = asp.shape[0] + u * 3.8
                sp, pad = rounded_rect(int(bw), int(bh), u * 2.8, UI['card'], 14.0)
                bx0 = col_x + col_w - bw if rtl else col_x
                _over_at(layer, sp, bx0 - pad, y + dy2 - pad, o2)
                _over_center(layer, asp, bx0 + bw / 2, y + dy2 + bh / 2, o2)
                # tick badge on the bubble
                tick = disc_sprite(int(u * 3.2), UI['green'])
                _over_at(layer, tick, bx0 + bw - u * 1.0, y + dy2 + bh - u * 2.4, o2 * 0.95)
                chk = _check_sprite(int(u * 1.7), '#FFFFFF')
                _over_center(layer, chk, bx0 + bw - u * 1.0 + u * 1.6, y + dy2 + bh - u * 0.8, o2)
                y += bh + u * 4.0

    # ------------------------------------------------------------ ERROR T11
    if kind == 'error':
        at0 = shot['t0'] + 0.3
        dy, o, sc = appear(at0)
        if o > 0:
            cw = col_w
            cx0 = col_x
            ch = u * 29.0
            sp, pad = rounded_rect(int(cw), int(ch), 26.0, UI['card'], 20.0)
            _over_at(layer, sp, cx0 - pad, y + dy - pad, o)
            # coral-red side bar at logical start (right in RTL)
            bar, bpad = rounded_rect(int(u * 0.9), int(ch - u * 3.4), u * 0.45, UI['error'], 0.0)
            _over_at(layer, bar, cx0 + (cw - u * 2.3 if rtl else u * 1.4), y + dy + u * 1.7, o)
            pad_s = u * 4.6
            tri = _warn_sprite(int(u * 5.2), UI['error'])
            msg1, _ = T.text_block('الرصيد انتهى' if rtl else 'Out of credits', 'cairo' if rtl else 'montserrat', 800, u * 4.6, fill=UI['error'], rtl=rtl)
            msg2, _ = T.text_block('أضف رصيدًا لتشغيل التحكّم الكامل بالزمن.' if rtl else 'Add credits to unlock full time control.', 'tajawal' if rtl else 'nunitosans', 400, u * 2.9, fill=UI['text'], rtl=rtl)
            if rtl:
                _over_at(layer, tri, cx0 + cw - pad_s - tri.shape[1], y + dy + u * 4.6, o)
                _over_at(layer, msg1, cx0 + cw - pad_s - tri.shape[1] - u * 2.2 - msg1.shape[1], y + dy + u * 5.4, o)
                _over_at(layer, msg2, cx0 + cw - pad_s - msg2.shape[1], y + dy + u * 12.2, o)
            else:
                _over_at(layer, tri, cx0 + pad_s, y + dy + u * 4.6, o)
                _over_at(layer, msg1, cx0 + pad_s + tri.shape[1] + u * 2.2, y + dy + u * 5.4, o)
                _over_at(layer, msg2, cx0 + pad_s, y + dy + u * 12.2, o)
            # separator
            sep = solid_sprite(int(cw - u * 9.2), max(2, int(u * 0.16)), UI['line'], 0.9)
            _over_at(layer, sep, cx0 + pad_s - u * 0.6, y + dy + u * 18.2, o)
            # button
            btn_label = 'أضف رصيدًا — 4$' if rtl else 'Add credits — $4'
            bl_sp, _ = T.text_block(btn_label, 'cairo' if rtl else 'montserrat', 700 if rtl else 800, u * 3.3, fill='#FFFFFF', rtl=rtl)
            bw = bl_sp.shape[1] + u * 9.0
            bh = u * 7.4
            bsp, bpad = rounded_rect(int(bw), int(bh), u * 3.7, UI['coral'], 14.0)
            press_at = shot.get('press_at', shot['t0'] + 1.9)
            press = 1.0 - 0.07 * math.sin(clamp01(prog(t, press_at - 0.05, 0.30, 'outCubic')) * math.pi)
            bsp2 = scale_sprite(bsp, press)
            bx0 = cx0 + (cw - bw) / 2
            by0 = y + dy + ch - bh - u * 2.6
            _over_at(layer, bsp2, bx0 - int(bpad * press), by0 - int(bpad * press), o)
            _over_center(layer, bl_sp, bx0 + bw / 2, by0 + bh / 2, o)
            cur_at = shot['t0'] + 0.5
            if t > cur_at:
                p = prog(t, cur_at, max(0.3, press_at - cur_at - 0.05), 'inOut')
                sx, sy = cx0 + cw * 0.30, y + dy + ch * 0.62
                ex, ey = bx0 + bw * 0.66, by0 + bh * 0.55
                mx_ = lerp(sx, ex, p) + noise1(t * 0.8, 4) * u * 0.5 * (1 - p)
                my_ = lerp(sy, ey, p) + noise1(t * 0.9, 9) * u * 0.4 * (1 - p)
                _over_at(layer, _cursor_sprite(u), mx_, my_, min(1.0, (t - cur_at) * 5))
                if t >= press_at - 0.02:
                    pr = prog(t, press_at - 0.02, 0.4, 'outCubic')
                    if pr < 1:
                        ring = ring_sprite(int(u * 3.5 * (1 + 0.9 * pr)), 0, max(2, u * 0.28), UI['coral'])
                        _over_center(layer, ring, ex + u * 0.6, ey + u * 0.8, (1 - pr) * 0.8)
            y += ch + u * 4.6
        paid_at = shot.get('paid_at')
        if paid_at is not None:
            dy2, o2, sc2 = appear(paid_at)
            if o2 > 0:
                ttxt, _ = T.text_block('تمّت إضافة الرصيد' if rtl else 'Credits added', 'tajawal' if rtl else 'nunitosans', 700, u * 3.0, fill=UI['green'], rtl=rtl)
                bw = ttxt.shape[1] + u * 10.0
                bh = u * 6.2
                sp, pad = rounded_rect(int(bw), int(bh), u * 3.1, '#EAF6EE', 10.0)
                bx0 = col_x + (col_w - bw if rtl else 0)
                _over_at(layer, sp, bx0 - pad, y + dy2 - pad, o2)
                chk = _check_sprite(int(u * 2.4), UI['green'])
                if rtl:
                    _over_at(layer, chk, bx0 + bw - u * 3.6, y + dy2 + bh / 2 - chk.shape[0] / 2, o2)
                    _over_at(layer, ttxt, bx0 + bw - u * 5.2 - ttxt.shape[1], y + dy2 + bh / 2 - ttxt.shape[0] / 2, o2)
                else:
                    _over_at(layer, chk, bx0 + u * 1.6, y + dy2 + bh / 2 - chk.shape[0] / 2, o2)
                    _over_at(layer, ttxt, bx0 + u * 4.4, y + dy2 + bh / 2 - ttxt.shape[0] / 2, o2)
                y += bh + u * 4.0

    # ------------------------------------------------------------ CONTROL PANEL T10
    if kind == 'control':
        at0 = shot['t0'] + 0.25
        dy, o, sc = appear(at0)
        if o > 0:
            cw = col_w * 0.9
            cx0 = col_x + (col_w - cw if rtl else 0)
            ch = u * 47.0
            sp, pad = rounded_rect(int(cw), int(ch), 28.0, UI['card'], 22.0)
            _over_at(layer, sp, cx0 - pad, y + dy - pad, o)
            title, _ = T.text_block('لوحة التحكّم' if rtl else 'Control panel', 'cairo' if rtl else 'montserrat', 800, u * 4.0, fill=UI['strong'], rtl=rtl)
            tx_ = cx0 + cw - u * 4.4 - title.shape[1] if rtl else cx0 + u * 4.4
            _over_at(layer, title, tx_, y + dy + u * 2.2, o)
            sub, _ = T.text_block('نمط خيال 9 · الزمن' if rtl else 'Khayal 9 · Time', 'tajawal' if rtl else 'nunitosans', 400, u * 2.6, fill=UI['text'], rtl=rtl)
            sx_ = cx0 + cw - u * 4.4 - sub.shape[1] if rtl else cx0 + u * 4.4
            _over_at(layer, sub, sx_, y + dy + u * 8.3, o)
            # ---- dial
            dial_cx = cx0 + cw / 2
            dial_cy = y + dy + u * 23.0
            R = u * 9.6
            v = lerp(shot.get('from', 0.05), shot.get('to', 0.35), prog(t, shot.get('dial_at', shot['t0'] + 0.6), shot.get('dial_dur', 3.0), 'inOut'))
            dial = _dial_sprite(int(R * 2 + u * 3), v, rtl)
            _over_center(layer, dial, dial_cx, dial_cy, o)
            # centre label + live value
            cen, _ = T.text_block(shot.get('center', 'الزمن' if rtl else 'TIME'), 'cairo' if rtl else 'montserrat', 800, u * 3.2, fill=UI['strong'], rtl=rtl)
            _over_center(layer, cen, dial_cx, dial_cy - u * 1.5, o)
            val_txt = f"{lerp(shot.get('from',0.05), shot.get('to',0.35), prog(t, shot.get('dial_at', shot['t0'] + 0.6), shot.get('dial_dur', 3.0), 'inOut')):.2f}×"
            vsp2, _ = T.text_block(val_txt, 'jetbrainsmono', 400, u * 2.5, fill=UI['coral'], rtl=False)
            _over_center(layer, vsp2, dial_cx, dial_cy + u * 2.0, o)
            # labels left/right (physical: left = بطيء, right = طبيعي)
            lv = shot.get('label_left', 'بطيء' if rtl else 'slow')
            rv = shot.get('label_right', 'طبيعي' if rtl else 'normal')
            lsp, _ = T.text_block(lv, 'tajawal' if rtl else 'nunitosans', 500, u * 2.8, fill=UI['text'], rtl=rtl)
            rsp, _ = T.text_block(rv, 'tajawal' if rtl else 'nunitosans', 500, u * 2.8, fill=UI['text'], rtl=rtl)
            _over_at(layer, lsp, dial_cx - R - u * 1.5 - lsp.shape[1], dial_cy + R * 0.62, o)
            _over_at(layer, rsp, dial_cx + R + u * 1.5, dial_cy + R * 0.62, o)
            # ---- checkbox row «استثنِ المستخدم»
            row_y = y + dy + u * 38.6
            cb_at = shot.get('check_at')
            checked = cb_at is not None and t >= cb_at
            box_s = int(u * 3.7)
            row_x = cx0 + (cw - u * 4.4 - box_s if rtl else u * 4.4)
            box_sp, bpad = rounded_rect(box_s, box_s, u * 0.9, UI['coral'] if checked else '#FFFFFF', 0.0)
            # outline
            outline_sp, opad = rounded_rect(box_s, box_s, u * 0.9, UI['coral'] if checked else UI['line'], 0.0)
            _over_at(layer, outline_sp, row_x, row_y, o)
            inner_sp, ipad = rounded_rect(box_s - 4, box_s - 4, u * 0.7, UI['coral'] if checked else '#FFFFFF', 0.0)
            _over_at(layer, inner_sp, row_x + 2, row_y + 2, o)
            if checked:
                pr = prog(t, cb_at, 0.25, 'outBack')
                chk = _check_sprite(int(box_s * 0.72 * (0.8 + 0.2 * pr)), '#FFFFFF')
                _over_center(layer, chk, row_x + box_s / 2, row_y + box_s / 2, min(1.0, pr * 1.6))
            cbl, _ = T.text_block(shot.get('check_label', 'استثنِ المستخدم' if rtl else 'Exclude user'), 'cairo' if rtl else 'montserrat', 700 if rtl else 700, u * 3.5, fill=UI['strong'], rtl=rtl)
            cbl_x = (row_x - u * 2.2 - cbl.shape[1]) if rtl else (row_x + box_s + u * 2.2)
            _over_at(layer, cbl, cbl_x, row_y + (box_s - cbl.shape[0]) / 2 + u * 0.1, o)
            # cursor: glide to checkbox, click
            cur_at = shot.get('cursor_at', shot['t0'] + 0.5)
            if cb_at is not None and t > cur_at:
                p = prog(t, cur_at, max(0.3, cb_at - cur_at - 0.05), 'inOut')
                sx, sy = cx0 + cw * 0.5, y + dy + ch * 0.76
                ex, ey = row_x + box_s * 0.5, row_y + box_s * 0.6
                mx_ = lerp(sx, ex, p) + noise1(t * 0.8, 4) * u * 0.5 * (1 - p)
                my_ = lerp(sy, ey, p) + noise1(t * 0.9, 9) * u * 0.4 * (1 - p)
                _over_at(layer, _cursor_sprite(u), mx_, my_, min(1.0, (t - cur_at) * 5))
                if t >= cb_at:
                    pr = prog(t, cb_at, 0.4, 'outCubic')
                    if pr < 1:
                        ring = ring_sprite(int(u * 3.2 * (1 + 0.9 * pr)), 0, max(2, u * 0.26), UI['coral'])
                        _over_center(layer, ring, ex, ey, (1 - pr) * 0.8)
            y += ch + u * 4.0
        # crimson warning toast
        warn_at = shot.get('warn_at')
        if warn_at is not None:
            dy2, o2, _ = appear(warn_at)
            if o2 > 0:
                wl, _ = T.text_block('تحذير: سيستمرّ الزمن في التوقّف بدونك.' if rtl else 'Warning: time will keep stopping without you.', 'tajawal' if rtl else 'nunitosans', 500, u * 2.9, fill=UI['error'], rtl=rtl)
                bw = wl.shape[1] + u * 6.0
                bh = u * 6.0
                sp, pad = rounded_rect(int(bw), int(bh), u * 3.0, '#FDEDE8', 10.0)
                bx0 = col_x + (col_w - bw if rtl else 0)
                wy = H * 0.875
                _over_at(layer, sp, bx0 - pad, wy - pad + (1 - o2) * 20, o2)
                _over_center(layer, wl, bx0 + bw / 2, wy + bh / 2, o2)

    # apply zoom (origin 50% 30%) and composite layer over background
    if abs(zoom - 1.0) > 1e-4:
        # scale the layer around (W/2, H*0.3)
        nw, nh = int(round(W * zoom)), int(round(H * zoom))
        chans = []
        for c in range(4):
            im = Image.fromarray(layer[..., c], mode='F').resize((nw, nh), Image.BICUBIC)
            chans.append(np.asarray(im, dtype=np.float32))
        lay2 = np.stack(chans, axis=-1)
        # origin mapping: we want point (W/2, H*0.3) fixed
        ox_px = int(round(W / 2 - (W / 2) * zoom))
        oy_px = int(round(H * 0.3 - (H * 0.3) * zoom))
        # paste section
        sx0 = max(0, -ox_px); sy0 = max(0, -oy_px)
        dx0 = max(0, ox_px); dy0 = max(0, oy_px)
        w_ = min(W - dx0, lay2.shape[1] - sx0); h_ = min(H - dy0, lay2.shape[0] - sy0)
        if w_ > 0 and h_ > 0:
            a = lay2[sy0:sy0 + h_, sx0:sx0 + w_, 3:4]
            fr[dy0:dy0 + h_, dx0:dx0 + w_] = fr[dy0:dy0 + h_, dx0:dx0 + w_] * (1 - a) + lay2[sy0:sy0 + h_, sx0:sx0 + w_, :3]
    else:
        a = layer[..., 3:4]
        fr = fr * (1 - a) + layer[..., :3]
    return fr


# --------------------------------------------------------------- tiny icon sprites
@lru_cache(maxsize=16)
def _check_sprite(size: int, color: str):
    ss = 3
    img = Image.new('L', (size * ss * 2, size * ss * 2), 0)
    d = ImageDraw.Draw(img)
    w = int(max(2, size * ss * 0.26))
    pts = [(size * ss * 0.5, size * ss * 1.25), (size * ss * 0.95, size * ss * 1.75), (size * ss * 2.0, size * ss * 0.55)]
    d.line(pts, fill=255, width=w, joint='curve')
    for (x, y) in pts:
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)
    a = np.asarray(img.resize((size * 2, size * 2), Image.LANCZOS), dtype=np.float32) / 255.0
    c = hex_rgb(color)
    out = np.zeros((size * 2, size * 2, 4), dtype=np.float32)
    out[..., 0] = c[0] * a; out[..., 1] = c[1] * a; out[..., 2] = c[2] * a; out[..., 3] = a
    return out


@lru_cache(maxsize=16)
def _arrow_up_sprite(size: int, color: str):
    ss = 3
    img = Image.new('L', (size * ss, size * ss), 0)
    d = ImageDraw.Draw(img)
    w = int(max(2, size * ss * 0.16))
    c = size * ss / 2
    d.line([(c, size * ss * 0.86), (c, size * ss * 0.18)], fill=255, width=w)
    d.line([(c, size * ss * 0.18), (c - size * ss * 0.26, size * ss * 0.44)], fill=255, width=w)
    d.line([(c, size * ss * 0.18), (c + size * ss * 0.26, size * ss * 0.44)], fill=255, width=w)
    for (x, y) in [(c, size * ss * 0.86), (c, size * ss * 0.18), (c - size * ss * 0.26, size * ss * 0.44), (c + size * ss * 0.26, size * ss * 0.44)]:
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)
    a = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    col = hex_rgb(color)
    out = np.zeros((size, size, 4), dtype=np.float32)
    out[..., 0] = col[0] * a; out[..., 1] = col[1] * a; out[..., 2] = col[2] * a; out[..., 3] = a
    return out


@lru_cache(maxsize=8)
def _cursor_sprite(u: float):
    """Mouse arrow pointer."""
    s = int(u * 3.4)
    ss = 3
    img = Image.new('L', (s * ss, s * ss), 0)
    d = ImageDraw.Draw(img)
    pts = [(0.14, 0.06), (0.14, 0.86), (0.36, 0.64), (0.52, 0.94), (0.66, 0.88), (0.50, 0.58), (0.80, 0.56)]
    d.polygon([(x * s * ss, y * s * ss) for x, y in pts], fill=255)
    a = np.asarray(img.resize((s, s), Image.LANCZOS), dtype=np.float32) / 255.0
    # white fill + dark outline
    from scipy.ndimage import binary_erosion, binary_dilation
    solid = a > 0.4
    edge = binary_dilation(solid, iterations=2) & ~binary_erosion(solid, iterations=1)
    out = np.zeros((s, s, 4), dtype=np.float32)
    ea = edge.astype(np.float32) * 0.9
    out[..., 0] = 0.10 * ea; out[..., 1] = 0.07 * ea; out[..., 2] = 0.10 * ea; out[..., 3] = ea
    fa = a
    out[..., 0] = out[..., 0] * (1 - fa) + 1.0 * fa
    out[..., 1] = out[..., 1] * (1 - fa) + 0.98 * fa
    out[..., 2] = out[..., 2] * (1 - fa) + 0.94 * fa
    out[..., 3] = out[..., 3] * (1 - fa) + fa
    return out


@lru_cache(maxsize=8)
def _warn_sprite(size: int, color: str):
    ss = 3
    S = size * ss
    img = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(img)
    d.polygon([(S * 0.5, S * 0.08), (S * 0.94, S * 0.88), (S * 0.06, S * 0.88)], fill=255)
    a = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    c = hex_rgb(color)
    out = np.zeros((size, size, 4), dtype=np.float32)
    out[..., 0] = c[0] * a; out[..., 1] = c[1] * a; out[..., 2] = c[2] * a; out[..., 3] = a
    # exclamation
    ex = Image.new('L', (S, S), 0)
    de = ImageDraw.Draw(ex)
    de.rounded_rectangle([S * 0.455, S * 0.34, S * 0.545, S * 0.62], radius=S * 0.04, fill=255)
    de.ellipse([S * 0.455, S * 0.68, S * 0.545, S * 0.77], fill=255)
    ea = np.asarray(ex.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    out[..., 0] = out[..., 0] * (1 - ea) + 1.0 * ea
    out[..., 1] = out[..., 1] * (1 - ea) + 1.0 * ea
    out[..., 2] = out[..., 2] * (1 - ea) + 1.0 * ea
    out[..., 3] = np.clip(out[..., 3] + ea * (1 - out[..., 3]), 0, 1)
    return out


def _dial_sprite(size: int, v: float, rtl: bool):
    """Dial 270° arc from 135° to 405° (screen coords, degrees clockwise from +x)."""
    ss = 2
    S = size * ss
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S / 2
    R = S * 0.40
    w = S * 0.075
    a0, sweep = 135.0, 270.0
    # full track
    box = [c - R, c - R, c + R, c + R]
    d.arc(box, start=a0, end=a0 + sweep, fill=tuple(int(x * 255) for x in hex_rgb(UI['coral_soft'])) + (110,), width=int(w))
    end = a0 + sweep * v
    if v > 0.01:
        d.arc(box, start=a0, end=end, fill=tuple(int(x * 255) for x in hex_rgb(UI['coral'])) + (255,), width=int(w))
    # knob tick
    ang = math.radians(end)
    kx, ky = c + math.cos(ang) * R, c + math.sin(ang) * R
    d.line([(c + math.cos(ang) * (R - w), c + math.sin(ang) * (R - w)), (kx, ky)], fill=(90, 79, 72, 255), width=int(S * 0.035))
    d.ellipse([c + math.cos(ang) * R - S * 0.045, c + math.sin(ang) * R - S * 0.045, c + math.cos(ang) * R + S * 0.045, c + math.sin(ang) * R + S * 0.045], fill=tuple(int(x * 255) for x in hex_rgb(UI['coral'])) + (255,))
    # centre disc
    d.ellipse([c - R * 0.58, c - R * 0.58, c + R * 0.58, c + R * 0.58], fill=tuple(int(x * 255) for x in hex_rgb('#FFFDF8')) + (255,), outline=tuple(int(x * 255) for x in hex_rgb('#EFE6D8')) + (255,), width=int(S * 0.012))
    out = np.asarray(img.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255.0
    out[..., :3] *= out[..., 3:4]
    return out
