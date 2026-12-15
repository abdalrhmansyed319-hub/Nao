# -*- coding: utf-8 -*-
"""timeline.py — «سبعةٌ على سبعة» — 350 s master timeline (7 scenes).

All times in seconds. VO placements are computed from the measured clip durations
(seven_over_seven/fish/final/*.mp3) so the schedule is deterministic and re-derivable.
"""

W, H, FPS = 1920, 1080, 30
DURATION = 350.0

# --- scenes (id, title_ar, title_en, t0, t1, look) -------------------------------------------
SCENES = [
    dict(id=1, t0=0.0,   t1=40.0,  ar='المشهد الأول', en='The Keeper’s Room',   look='warm-oil',
         pal=dict(bg='#2a1c10', wall='#c98b55', acc='#ffd9a0', ink='#3a2414')),
    dict(id=2, t0=40.0,  t1=95.0,  ar='المشهد الثاني', en='The Pier',           look='dusk-teal',
         pal=dict(bg='#142a2a', wall='#3f6b66', acc='#f2a65a', ink='#10201f')),
    dict(id=3, t0=95.0,  t1=140.0, ar='المشهد الثالث', en='One Hundred and Thirty-Two Steps', look='amber-night',
         pal=dict(bg='#1d1208', wall='#7a4b22', acc='#ffcf7a', ink='#241408')),
    dict(id=4, t0=140.0, t1=200.0, ar='المشهد الرابع', en='The Black Room',     look='indigo-black',
         pal=dict(bg='#0a0c14', wall='#1c2638', acc='#f5c96b', ink='#05070c')),
    dict(id=5, t0=200.0, t1=290.0, ar='المشهد الخامس', en='Fog and Storm',      look='slate-white',
         pal=dict(bg='#1b2226', wall='#6f7f86', acc='#ffe08a', ink='#10161a')),
    dict(id=6, t0=290.0, t1=330.0, ar='المشهد السادس', en='The Pier at Dawn',   look='rose-gold',
         pal=dict(bg='#3a2230', wall='#e0a08a', acc='#ffe6b0', ink='#2a1a22')),
    dict(id=7, t0=330.0, t1=350.0, ar='المشهد السابع', en='Noon — Seven Over Seven', look='clean-blue',
         pal=dict(bg='#0e3a52', wall='#bfe3f2', acc='#ffffff', ink='#0a2434')),
]

def scene_at(t):
    for s in SCENES:
        if s['t0'] <= t < s['t1']:
            return s
    return SCENES[-1]

# --- VO placement (id, start) — start times hand-set so the dialogue breathes with the action;
#     all are within the 350 s and the ordering follows the script dialogue order.
#     (Computed offsets come from clip duration in the mixer; these are anchor times.)
VO_CUES = [
    # ---------------- Scene 1 (0–40)
    ('salem_s01_01', 24.0),   # «غداً... قالت الرسالة: غداً.» همس عند النافذة/المصباح
    ('salem_s01_02', 29.0),   # همس عدّ سريع على أصابعه (اختياري)
    # ---------------- Scene 2 (40–95) — arrive, intro, inspection talk
    ('fathy_s02_01', 45.5),   # أنا فتحي.
    ('fathy_s02_02', 48.0),   # ضيفٌ جاء قبل موعده يوماً. الليلةَ سبعة.
    ('salem_s02_01', 54.5),   # سبعة.
    ('rushdi_s02_01', 57.0),  # رشدي منصور، هيئة الموانئ...
    ('salem_s02_02', 62.5),   # الفنار مفتوحٌ لمن يصل.
    ('rushdi_s02_02', 66.0),  # ... تفتيشٌ سنوي...
    ('salem_s02_03', 76.5),   # إذن تتفضّل بالتوقيع... أو أوقّع أنا.
    ('rushdi_s02_03', 81.5),  # هنا.
    ('rushdi_s02_04', 84.0),  # وهذا الحبل؟
    ('salem_s02_04', 86.0),   # للغسيل.
    ('fathy_s02_03', 89.0),   # سأمرّ على الفنار عند الفجر.
    # ---------------- Scene 3 (95–140) — stairs + lamp room
    ('rushdi_s03_01', 106.0), # مئةٌ... وكم؟
    ('salem_s03_01', 108.5),  # اثنتان وثلاثون ومئة.
    ('salem_s03_02', 111.5),  # إصبعٌ ونصف...
    ('rushdi_s03_02', 118.0), # وكيف تعرف دون أن تنظر؟
    ('salem_s03_03', 120.0),  # الشعلةُ الجيدة لا تُسمَع...
    ('rushdi_s03_03', 128.5), # ... سبعة.
    ('salem_s03_04', 131.0),  # سبعة.
    ('rushdi_s03_04', 133.0), # خمّنتَ.
    ('salem_s03_05', 135.0),  # لا أخمّن في العدّ.
    # ---------------- Scene 4 (140–200) — night, log, crack, blackout
    ('rushdi_s04_01', 146.0),  # خرج سبعة — عاد سبعة... (×٢)
    ('rushdi_s04_01b', 152.0), # ألفان وخمسمئة ليلة...
    ('salem_s04_01', 157.0),   # الحساب لا يكذب.
    ('rushdi_s04_02', 159.4),  # وخطّك... لماذا بهذا الحجم؟
    ('salem_s04_02', 162.0),   # ليُقرأ من الشاطئ.
    ('salem_s04_03', 170.0),   # مبكّراً... الليلة...
    ('rushdi_s04_03', 178.5),  # سيدي! لا أرى شيئاً! أين...؟
    ('salem_s04_04', 181.5),   # ثلاث خطواتٍ إلى يمينك...
    ('rushdi_s04_04', 190.0),  # أنت... لا ترى.
    ('salem_s04_05', 192.5),   # منذ سبع سنين...
    ('rushdi_s04_05', 198.0),  # لكنّ...
    ('salem_s04_06', 199.4),  # اكتب في تقريرك ما تشاء بعد الفجر. الآن... أحتاج عينيك.
    # ---------------- Scene 5 (200–290) — fog, the seven horns, the sixth is missing, the measurement, the bell, the seventh horn
    ('salem_s05_01', 206.0),   # عوض... حسن... بخيت...
    ('salem_s05_02', 209.7),   # أين فتحي؟
    ('rushdi_s05_01', 211.4),  # فتحي... الذي أتى بي؟
    ('salem_s05_03', 214.2),   # ماذا ترى؟
    ('rushdi_s05_02', 215.6),  # ضباب.
    ('salem_s05_04', 216.8),   # انظر عند الصخور السود...
    ('rushdi_s05_03', 221.4),  # ضوءٌ... صغير...
    ('salem_s05_05', 228.3),   # الأسنان...
    ('salem_s05_06', 234.0),   # مُدَّ ذراعك...
    ('rushdi_s05_04', 238.5),  # لا أفهم...
    ('salem_s05_07', 239.8),   # بالأصابع...
    ('rushdi_s05_05', 243.4),  # أربعة... خمسة.
    ('salem_s05_08', 245.6),   # الآن؟
    ('rushdi_s05_06', 246.9),  # ثلاثة.
    ('salem_s05_09', 248.0),   # الآن؟
    ('rushdi_s05_07', 249.1),  # إصبعان.
    ('salem_s05_10', 250.2),   # الآن؟
    ('rushdi_s05_08', 251.3),  # إصبعٌ... لا! نصف!
    ('salem_s05_11', 254.2),   # ثبّتها. لا تتحرّك...
    ('rushdi_s05_09', 259.4),  # وأنت؟
    ('salem_s05_12', 260.5),   # سأعطيه صوتاً.
    ('salem_s05_13', 262.6),   # ماذا ترى؟ (من الشرفة)
    ('rushdi_s05_10', 264.1),  # يقترب! لقد دخل الشعاع!
    ('salem_s05_14', 266.7),   # ثبّت!
    ('salem_s05_16', 275.0),   # رشدي... ماذا يفعل الضوء؟
    ('rushdi_s05_11', 278.0),  # ...إنه يصل.
    ('salem_s05_17', 279.6),   # يمكنك أن تتركها الآن.
    ('rushdi_s05_12', 282.4),  # لا أستطيع... يداي لا تنفتحان.
    # ---------------- Scene 6 (290–330) — dawn, fishermen
    ('hasan_s06_01', 295.0),   # أنا حسن.
    ('salem_s06_01', 296.6),   # أهلاً يا حسن.
    ('awad_s06_01', 299.0),    # أنا عوض.
    ('salem_s06_02', 300.6),   # أهلاً يا عوض.
    ('bakheyt_s06_01', 303.0), # أنا بخيت.
    ('fisher_x1_s06_01', 307.6), # أنا سعيد. (اختياري)
    ('fisher_x2_s06_01', 309.4), # أنا رمضان. (اختياري)
    ('fisher_x3_s06_01', 311.2), # أنا جابر. (اختياري)
    ('salem_s06_03', 304.6),   # خير يا بخيت؟ كيف الشباك؟
    ('fathy_s06_01', 314.0),   # أنا فتحي.
    ('salem_s06_07', 316.0),   # تأخّرتَ.
    ('fathy_s06_02', 318.0),   # وجدتُ من يمسك لي الضوء.
    # ---------------- Scene 7 (330–350) — noon: no dialogue. Horns + form 7/7.
]

# optional lines (included in the mix at soft level)
VO_OPTIONAL = [
    ('salem_s05_15', 271.2),   # المحرّك مات... يجدّف وحده.
    ('salem_s05_18', 268.6),   # هَه... هَه... (ضحكة)
]

# --- SFX cues (procedural; rendered by sfx.py) -----------------------------------------------
# (time, name, params)
SFX = [
    # scene 1: pocket watch ticks (slow), kettle, pencil, gulls
    dict(t=1.0,  name='watch',   dur=39.0, bpm=58, gain=-26),
    dict(t=3.0,  name='gulls',   dur=8.0,  gain=-28),
    dict(t=10.0, name='pencil',  dur=5.0,  gain=-30),
    dict(t=16.0, name='kettle',  dur=6.0,  gain=-30),
    dict(t=30.0, name='boat_scrape', dur=5.0, gain=-26),   # قارب يحتك بالرصيف (جسر صوتي للمشهد ٢)
    # scene 2: waves, ropes, wind
    dict(t=40.0, name='waves',   dur=55.0, gain=-26),
    dict(t=52.0, name='rope',    dur=3.0,  gain=-28),
    dict(t=84.0, name='rope',    dur=2.0,  gain=-27),
    dict(t=90.0, name='steps_stone', dur=2.0, gain=-24),
    # scene 3: stairs, 7 horns (with 7 distinct pitches; the 7th is low & cracked), lamp ignite, gear ticking
    dict(t=95.0,  name='steps_stone', dur=8.0, gain=-27),
    dict(t=98.0,  name='panting',     dur=8.0, gain=-25),
    dict(t=113.0, name='flame',       dur=2.0, gain=-24),
    dict(t=122.0, name='horn', dur=1.3, pitch=0, gain=-18),  # 1 short sharp
    dict(t=123.8, name='horn', dur=1.5, pitch=1, gain=-18),
    dict(t=125.6, name='horn', dur=1.6, pitch=2, gain=-18),
    dict(t=127.4, name='horn', dur=1.5, pitch=3, gain=-18),
    dict(t=129.0, name='horn', dur=1.5, pitch=4, gain=-18),
    dict(t=130.5, name='horn', dur=1.6, pitch=5, gain=-18),
    dict(t=132.6, name='horn', dur=2.6, pitch=6, gain=-15),  # 7th: low & cracked
    dict(t=136.5, name='gear_start', dur=3.5, gain=-22),
    dict(t=137.0, name='beam_sweep', dur=3.0, gain=-26),
    # scene 4: night watch, wind, crack, glass burst, engine stop, black, match
    dict(t=140.0, name='watch', dur=60.0, bpm=58, gain=-28),
    dict(t=140.0, name='wind',  dur=60.0, gain=-30),
    dict(t=170.0, name='wind_rise', dur=8.0, gain=-24),
    dict(t=176.0, name='crack', dur=1.0, gain=-20),
    dict(t=178.0, name='glass_burst', dur=1.5, gain=-14),
    dict(t=179.5, name='gear_stop', dur=1.5, gain=-18),
    dict(t=188.0, name='match', dur=1.2, gain=-20),
    dict(t=189.0, name='gear_tick_slow', dur=8.0, gain=-24),
    # scene 5: fog/storm
    dict(t=200.0, name='wind', dur=90.0, gain=-24),
    dict(t=200.0, name='waves_far', dur=90.0, gain=-28),
    dict(t=202.0, name='horn', dur=2.2, pitch=0, gain=-24),
    dict(t=204.5, name='horn', dur=2.2, pitch=1, gain=-24),
    dict(t=206.5, name='horn', dur=2.2, pitch=2, gain=-24),
    dict(t=270.0, name='bell', dur=2.0, gain=-18),   # bell rings
    dict(t=272.0, name='bell', dur=2.0, gain=-18),
    dict(t=274.0, name='bell', dur=2.0, gain=-18),
    dict(t=275.0, name='oars', dur=5.0, gain=-24),
    dict(t=279.0, name='wood_rock', dur=1.5, gain=-22),
    dict(t=286.5, name='horn', dur=3.0, pitch=6, gain=-14),  # the 7th horn arrives!
    # scene 6: dawn
    dict(t=290.0, name='waves_soft', dur=40.0, gain=-28),
    dict(t=292.0, name='gulls', dur=6.0, gain=-28),
    dict(t=297.0, name='steps_wood', dur=3.0, gain=-28),
    dict(t=320.5, name='wind', dur=9.5, gain=-38),   # soft breath between scenes 6 and 7
    # scene 7: noon — seven horns in sequence, clock tick at the very end
    dict(t=330.0, name='waves_soft', dur=20.0, gain=-28),
    dict(t=333.0, name='horn', dur=1.3, pitch=0, gain=-16),
    dict(t=334.6, name='horn', dur=1.5, pitch=1, gain=-16),
    dict(t=336.2, name='horn', dur=1.5, pitch=2, gain=-16),
    dict(t=337.8, name='horn', dur=1.5, pitch=3, gain=-16),
    dict(t=339.4, name='horn', dur=1.5, pitch=4, gain=-16),
    dict(t=341.0, name='horn', dur=1.6, pitch=5, gain=-16),
    dict(t=343.0, name='horn', dur=2.8, pitch=6, gain=-13),  # 7th
    dict(t=347.5, name='watch_tick_single', dur=1.0, gain=-22),
]

# scenes' hard-silence windows (8 s black screen Scene 4)
BLACKOUT = (176.5, 184.5)   # 8 s of black — sound is the image
