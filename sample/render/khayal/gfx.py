"""2D compositing helpers working on float32 RGB frames in [0, 1]."""
from __future__ import annotations
import numpy as np
from PIL import Image, ImageFilter

from .easing import clamp01, lerp


def hex_rgb(h: str):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def mix(a, b, t: float):
    """Mix two colours (hex strings or arrays)."""
    if isinstance(a, str):
        a = hex_rgb(a)
    if isinstance(b, str):
        b = hex_rgb(b)
    return a * (1 - t) + b * t


def new_frame(w: int, h: int, color=(0, 0, 0)) -> np.ndarray:
    f = np.empty((h, w, 3), dtype=np.float32)
    f[:] = np.asarray(color, dtype=np.float32)
    return f


def to_pil(frame: np.ndarray) -> Image.Image:
    return Image.fromarray((np.clip(frame, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')


def from_pil(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert('RGB'), dtype=np.float32) / 255.0


def over(dst: np.ndarray, src: np.ndarray, x: int, y: int, opacity: float = 1.0):
    """Composite a premultiplied RGBA float sprite onto dst (in place).

    dst may be RGB (H,W,3) or premultiplied RGBA (H,W,4).
    """
    if opacity <= 0:
        return
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    xi, yi = int(round(x)), int(round(y))
    x0, y0 = max(0, xi), max(0, yi)
    x1, y1 = min(W, xi + w), min(H, yi + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - yi:y1 - yi, x0 - xi:x1 - xi]
    if s.dtype == np.uint8:
        s = s.astype(np.float32) / 255.0
    if s.shape[-1] == 3:
        s = np.concatenate([s[..., :3] * s[..., 3:4], s[..., 3:4]], axis=-1) if False else s
    a = s[..., 3:4] * np.float32(opacity)
    region = dst[y0:y1, x0:x1]
    if dst.shape[-1] == 4:
        region[..., :3] = s[..., :3] * np.float32(opacity) + region[..., :3] * (1 - a)
        region[..., 3:4] = a + region[..., 3:4] * (1 - a)
    else:
        region *= (1 - a)
        region += s[..., :3] * np.float32(opacity)


def over_centered(dst: np.ndarray, src: np.ndarray, cx: float, cy: float, opacity: float = 1.0):
    h, w = src.shape[:2]
    over(dst, src, int(round(cx - w / 2)), int(round(cy - h / 2)), opacity)


def scale_sprite(src: np.ndarray, scale: float) -> np.ndarray:
    """Scale a premultiplied RGBA float sprite with high-quality resampling."""
    if abs(scale - 1.0) < 1e-3:
        return src
    h, w = src.shape[:2]
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    chans = []
    for c in range(src.shape[2]):
        im = Image.fromarray(src[..., c], mode='F').resize((nw, nh), Image.LANCZOS)
        chans.append(np.asarray(im, dtype=np.float32))
    out = np.stack(chans, axis=-1)
    return np.clip(out, 0, None)


def rotate_sprite(src: np.ndarray, angle_deg: float) -> np.ndarray:
    if abs(angle_deg) < 1e-3:
        return src
    h, w = src.shape[:2]
    diag = int(np.ceil(np.hypot(w, h)))
    chans = []
    for c in range(src.shape[2]):
        im = Image.fromarray(src[..., c], mode='F')
        big = Image.new('F', (diag, diag), 0.0)
        big.paste(im, ((diag - w) // 2, (diag - h) // 2))
        rot = big.rotate(-angle_deg, resample=Image.BICUBIC, expand=False)
        chans.append(np.asarray(rot, dtype=np.float32))
    return np.stack(chans, axis=-1)


def solid_sprite(w: int, h: int, color, alpha: float = 1.0) -> np.ndarray:
    """Premultiplied RGBA float sprite of a flat colour."""
    c = hex_rgb(color) if isinstance(color, str) else np.asarray(color, dtype=np.float32)
    a = np.float32(alpha)
    s = np.empty((int(h), int(w), 4), dtype=np.float32)
    s[..., 0] = c[0] * a
    s[..., 1] = c[1] * a
    s[..., 2] = c[2] * a
    s[..., 3] = a
    return s


def vignette_mask(w: int, h: int, strength: float = 0.38, power: float = 2.4) -> np.ndarray:
    ys = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    xs = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    r = np.sqrt((xs * 0.92) ** 2 + (ys * 0.92) ** 2)
    v = np.clip(1 - strength * np.clip(r, 0, 1.5) ** power, 0, 1)
    return v[..., None].astype(np.float32)


def apply_vignette(frame: np.ndarray, strength: float = 0.38):
    h, w = frame.shape[:2]
    frame *= vignette_mask(w, h, strength)


def grain_field(h: int, w: int, seed: int, amp: float = 0.07) -> np.ndarray:
    rng = np.random.default_rng(seed)
    g = rng.standard_normal((h // 2, w // 2), dtype=np.float32)
    g = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)
    if g.shape != (h, w):
        g = np.resize(g, (h, w))
    return (g * amp)[..., None]


def apply_grain(frame: np.ndarray, seed: int, amp: float = 0.07):
    h, w = frame.shape[:2]
    frame += grain_field(h, w, seed, amp)


def blur_frame(frame: np.ndarray, radius: float) -> np.ndarray:
    if radius <= 0.05:
        return frame
    img = to_pil(frame).filter(ImageFilter.GaussianBlur(radius))
    return from_pil(img)


def grade_crimson(frame: np.ndarray, crisis: float):
    """Amber -> crimson crisis wash (soft-light + multiply + warm shift), matching style-guide."""
    if crisis <= 0.001:
        return
    c = float(clamp01(crisis))
    lum = (frame[..., 0] * 0.299 + frame[..., 1] * 0.587 + frame[..., 2] * 0.114)[..., None]
    # soft-light wash with #FF5A3A
    wash = np.array([1.0, 0.353, 0.227], dtype=np.float32)
    soft = np.where(lum < 0.5, 2 * lum * wash + wash * wash * (1 - 2 * lum) * 0 + (wash - 0) * 0, 0)
    # simple perceptual blend: pull toward wash tint while keeping luminance structure
    tinted = frame * (0.55 + 0.45 * np.array([1.0, 0.52, 0.42], dtype=np.float32)) + np.array([0.16, 0.02, 0.01], dtype=np.float32) * lum
    # multiply #7A2A18 layer at 28 %
    mul = np.array([122 / 255, 42 / 255, 24 / 255], dtype=np.float32)
    mul_layer = frame * mul * 2.2
    out = frame * (1 - 0.45 * c) + tinted * (0.45 * c)
    out = out * (1 - 0.28 * c) + mul_layer * (0.28 * c)
    # deeper shadows
    out *= (1 - 0.10 * c * (1 - lum))
    frame[:] = np.clip(out, 0, 1)
