"""timeline.py — the episode timeline for the KHAYAL sample (47.5 s, 16:9, 30 fps, Arabic)."""
from __future__ import annotations

W, H, FPS = 1920, 1080, 30
DURATION = 47.5

# --- Voice-over lines: (file stem, start_time, speech_duration_measured, text, chunk_texts)
# speech durations were measured from the generated VO (envelope above -40 dB).
VO_LINES = [
    dict(stem='s1', start=0.80, speech=4.00, text='في الثالثة وسبع دقائق صباحًا… تتوقّف الساعة.',
         chunks=['في الثالثة وسبع دقائق صباحًا…', 'تتوقّف الساعة.']),
    dict(stem='s2', start=6.40, speech=5.81, text='تفتح تطبيق خيال، وتكتب طلبًا مستحيلًا: أرجعني عشر ثوانٍ إلى الوراء.',
         chunks=['تفتح تطبيق خيال، وتكتب طلبًا مستحيلًا:', 'أرجعني عشر ثوانٍ إلى الوراء.']),
    dict(stem='s3', start=14.20, speech=5.17, text='يفكّر… ثلاث دقائق كاملة. ثم يردّ: تمّ.',
         chunks=['يفكّر… ثلاث دقائق كاملة.', 'ثم يردّ: تمّ.']),
    dict(stem='s4', start=21.00, speech=1.98, text='ولكن… رصيدك انتهى.',
         chunks=['ولكن… رصيدك انتهى.']),
    dict(stem='s5', start=26.20, speech=4.18, text='تدفع، ثم تفتح لوحة التحكّم: استثنِ المستخدم.',
         chunks=['تدفع، ثم تفتح لوحة التحكّم:', 'استثنِ المستخدم.']),
    dict(stem='s6', start=32.40, speech=3.67, text='الوقت يتوقّف… والكوب يسقط، ببطءٍ شديد.',
         chunks=['الوقت يتوقّف…', 'والكوب يسقط، ببطءٍ شديد.']),
    dict(stem='s7', start=38.40, speech=1.58, text='ثم تنكسر الغرفة.',
         chunks=['ثم تنكسر الغرفة.']),
    dict(stem='s8', start=41.60, speech=3.51, text='خيال. الحلقة الأولى: ثانيتان.',
         chunks=[]),  # spoken over the title card (no captions)
]


def build_cues():
    """Chunk timings proportional to character counts inside each speech window."""
    cues = []
    for ln in VO_LINES:
        chunks = ln['chunks']
        if not chunks:
            continue
        total_chars = sum(len(c) for c in chunks)
        t0 = ln['start'] + 0.06
        total_dur = ln['speech']
        cur = t0
        for i, ch in enumerate(chunks):
            dur = total_dur * len(ch) / total_chars
            end = cur + dur
            cues.append(dict(text=ch, start=round(cur, 3), end=round(end, 3)))
            cur = end
    # let each chunk hold slightly longer if the next starts later (no flicker gaps)
    for i in range(len(cues) - 1):
        cues[i]['end'] = max(cues[i]['end'], min(cues[i + 1]['start'], cues[i]['end'] + 0.001))
    return cues


CUES = build_cues()

# --- Shots -------------------------------------------------------------------------------
# kind: 'room' (plate + characters), 'ui' (cream UI screen), 'title'
SHOTS = [
    dict(id='s01-establish', kind='room', t0=0.0, t1=5.6, plate='wide',
         cam=dict(x0=0.50, y0=0.50, s0=1.00, x1=0.44, y1=0.52, s1=1.08), shake=0.004,
         grade=(0.0, 0.0), trans=('dip-black', 0.8),
         chars=[dict(id='hero', style='hero', pose='sit', x=0.235, y=0.645, scale=0.36,
                     yaw_deg=-52, expr='neutral', look=(0.5, 0.1), talk=False)]),
    dict(id='s02-dive', kind='dive', t0=5.6, t1=6.4),
    dict(id='s03-ui-picker', kind='ui', t0=6.0, t1=12.4, trans=('dissolve', 0.35),
         ui=dict(kind='picker', typed='أرجعني عشر ثوانٍ إلى الوراء', type_start=2.35, cps=13.0, send_at=5.85)),
    dict(id='s04-ui-typing', kind='ui', t0=12.4, t1=14.0,
         ui=dict(kind='typing', typed='أرجعني عشر ثوانٍ إلى الوراء', type_start=0.15, bubble_at=0.35)),
    dict(id='s05-ui-thinking', kind='ui', t0=14.0, t1=19.0,
         ui=dict(kind='thinking', typed='أرجعني عشر ثوانٍ إلى الوراء', thinking_at=0.35,
                 **{'from': 0, 'to': 180, 'think_dur': 3.1}, done_at=3.55, answer='تمّ.')),
    dict(id='s06-hero-smug', kind='room', t0=19.0, t1=21.0, plate='mid',
         cam=dict(x0=0.48, y0=0.46, s0=1.12, x1=0.50, y1=0.47, s1=1.20),
         grade=(0.0, 0.0),
         chars=[dict(id='hero', style='hero', pose='sit', x=0.40, y=0.78, scale=0.74,
                     yaw_deg=-18, expr='smug', talk=False)]),
    dict(id='s07-ui-error', kind='ui', t0=21.0, t1=23.8,
         ui=dict(kind='error', press_at=1.55, paid_at=2.05)),
    dict(id='s08-hero-deadpan', kind='room', t0=23.8, t1=25.4, plate='mid',
         cam=dict(x0=0.50, y0=0.47, s0=1.20, x1=0.49, y1=0.48, s1=1.26),
         grade=(0.0, 0.0),
         chars=[dict(id='hero', style='hero', pose='sit', x=0.40, y=0.80, scale=0.76,
                     yaw_deg=-12, expr='sleepy', talk=False)]),
    dict(id='s09-ui-control', kind='ui', t0=25.4, t1=31.0,
         ui=dict(kind='control', dial_at=1.15, dial_dur=2.75, **{'from': 0.05, 'to': 0.35},
                 cursor_at=4.15, check_at=4.90, warn_at=5.15)),
    dict(id='s10-room-sneak', kind='room', t0=31.0, t1=32.4, plate='wide',
         cam=dict(x0=0.47, y0=0.52, s0=1.08, x1=0.45, y1=0.53, s1=1.13),
         grade=(0.08, 0.38), trans=('dissolve', 0.45),
         chars=[dict(id='hero', style='hero', pose='sit', x=0.235, y=0.645, scale=0.36,
                     yaw_deg=-52, expr='worried', talk=False)]),
    dict(id='s11-mug-slowmo', kind='room', t0=32.4, t1=36.4, plate='mug',
         cam=dict(x0=0.50, y0=0.52, s0=1.02, x1=0.54, y1=0.58, s1=1.14), shake=0.006,
         grade=(0.38, 0.74), mug=dict(t0=32.6, t1=36.2),
         chars=[]),
    dict(id='s12-crisis-float', kind='room', t0=36.4, t1=38.4, plate='wide',
         cam=dict(x0=0.47, y0=0.52, s0=1.24, x1=0.46, y1=0.50, s1=1.42), shake=0.012,
         roll=(-0.03, 0.06),
         grade=(0.78, 1.0), cracks=[dict(x=0.62, y=0.20, at=0.45, branches=10, seed=7)],
         chars=[dict(id='hero', style='hero', pose='sit', x=0.36, y=0.46, scale=0.42,
                     yaw_deg=-30, expr='shock', talk=False, float=0.06)]),
    dict(id='s13-crack-room', kind='room', t0=38.4, t1=41.0, plate='wide',
         cam=dict(x0=0.46, y0=0.50, s0=1.36, x1=0.52, y1=0.46, s1=1.62), shake=0.018,
         roll=(0.06, -0.07),
         grade=(1.0, 1.0), cracks=[dict(x=0.44, y=0.16, at=0.15, branches=13, seed=3),
                                   dict(x=0.30, y=0.42, at=0.85, branches=8, seed=11)],
         chars=[dict(id='hero', style='hero', pose='sit', x=0.38, y=0.42, scale=0.44,
                     yaw_deg=-20, expr='shock', talk=False, float=0.10)]),
    dict(id='s14-title', kind='title', t0=41.0, t1=DURATION, trans=('dip-black', 0.5),
         title=dict(main='خيال', sub='الحلقة الأولى · ثانيتان')),
]

# keyframes for the falling mug (normalised plate coords 0..1 in the 16:9 view)
MUG_KEYS = [
    # t, x, y, rot_deg, scale
    (32.6, 0.36, -0.10, -18.0, 0.34),
    (34.6, 0.42, 0.30, 12.0, 0.36),
    (36.2, 0.455, 0.52, 28.0, 0.37),
]

SFX_CUES = [
    # (time, name, gain_db)
    (0.0, 'room_tone', -34), (5.55, 'whoosh', -12), (6.0, 'ui_in', -14),
    (6.35, 'pop', -16), (8.35, 'typing_start', -20), (11.85, 'click', -10),
    (12.4, 'pop_soft', -16), (12.75, 'pop', -15), (14.3, 'tick_loop', -22),
    (17.55, 'pop', -13), (19.0, 'cut_soft', -20), (20.95, 'whoomph', -13),
    (21.3, 'pop', -14), (22.0, 'error_blip', -14), (22.55, 'click', -9), (23.05, 'success_chime', -15),
    (25.4, 'ui_in', -15), (25.7, 'pop', -15), (26.55, 'dial_turn', -20),
    (30.30, 'click', -10), (30.55, 'riser', -13), (31.0, 'drone_in', -16),
    (32.4, 'slowmo_lowpass', -12), (34.0, 'heartbeat', -18), (36.4, 'heartbeat', -15),
    (36.85, 'crack_snap', -10), (38.4, 'boom', -8), (38.55, 'crack_snap', -9),
    (39.25, 'crack_snap', -10), (40.2, 'debris', -14),
    (41.0, 'title_hit', -9), (41.6, 'title_tail', -14),
]
