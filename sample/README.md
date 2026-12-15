# KHAYAL — عيّنة إنتاج (Sample Episode)

عيّنة 47.5 ثانية من مسلسل قصير أُنشئت بالكامل عبر مهارة **hybrid-3d2d-episode-animator**:
غرفة ثلاثية الأبعاد + شخصيات 2D بأسلوب «كرتونة» + واجهات UI عربية + تعليق صوتي عربي أصلي + تصميم صوتي وموسيقى أصلية.

**الناتج النهائي:** `sample/deliver/khayal_sample.mp4` (70 MB) — 1920×1080، 30 fps، H.264 High yuv420p، AAC 192k 48 kHz stereo، −16.1 LUFS، true peak −2.0 dBTP.

> ملاحظة: مجلدَي `sample/build/` و`sample/out/` مؤقتان للعمل؛ النسخة النهائية في `sample/deliver/`، واللوحات والخامات الأصلية في `sample/assets/`.

## القصة في 47 ثانية
| الوقت | المشهد |
|---|---|
| 0:00–0:05.6 | لقطة تأسيسية للغرفة (كاميرا بطيئة، غبار في الضوء) + الشخصية الرئيسية على المكتب |
| 0:05.6–0:06.4 | «غطسة» داخل شاشة المراقب (Monitor Dive) بفلاش أبيض |
| 0:06.4–0:12.4 | واجهة خيال: قائمة الإصدارات + كتابة الأمر |
| 0:12.4–0:19 | إرسال الأمر → «جارٍ التفكير…» → «تمّ.» |
| 0:19–0:25.4 | قطع للشخصية (ضحكة ساخرة) → «الرصيد انتهى» → وجهها «لا يوجد شيء» |
| 0:25.4–0:31 | لوحة التحكّم: قرص الزمن 0.05× → 0.35× → «تمّ» |
| 0:31–0:36.4 | هبوط بطيء (Slow-mo) للكوب وهو يسقط |
| 0:36.4–0:41 | الأزمة: الشخصية تطفو، الكوب ينكسر، تشقّقات على الجدار، الكاميرا تميل |
| 0:41–0:47.5 | تايتل «خيال — الحلقة الأولى · ثانيتان» + انهيار للموسيقى |

## التشغيل
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python3 sample/render/plates.py        # (اختياري) إعادة رندر اللوحات الثلاث 2560×1440 (~20 ثانية لكل لوحة)
python3 sample/render/audio.py         # مزج الصوت: voice + bed + sfx → build/audio/mix.wav (−16 LUFS)
python3 sample/render/render.py --out sample/deliver/khayal_sample.mp4 --audio sample/build/audio/mix.wav   # ~8 دقائق
python3 sample/render/stills.py 3.0,9.5,33.4 sample/build/stills 0.5   # لقطات اختبار سريعة

# نسخة التسليم النهائية (CRF 19 من ماستر CRF 16 بنفس الجودة بصرياً بحجم أقل 35%):
#   ffmpeg -i out.mp4 -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -profile:v high -level 4.2 -c:a copy sample/deliver/khayal_sample.mp4
```

## البنية
```
sample/
  render/
    khayal/          محرّك الرسم النقي (numpy): easing, gfx, text (HarfBuzz), rt (ray-tracer), characters,
                     ui, timeline, captions, title, fx (cracks/dust/mug), engine
    render.py        مُصدِّر MP4 (rawvideo → ffmpeg H.264/AAC)
    plates.py        رندر اللوحات الثلاث من rt.py
    audio.py         تصميم صوتي كامل: ducking + موسيقى حجرة lo-fi 84 BPM (Dm) + SFX تركيبية + mastering
    stills.py        لقطات اختبار مع محاكاة حدود المشاهد
  assets/            خطوط عربية/لاتينية + خامات AI + لوحات الغرفة (plates) + مقاطع الصوت (vo)
  build/             مخرجات وسيطة مؤقتة (audio mix, stills)
  deliver/           الناتج النهائي khayal_sample.mp4
```

## نسخة 3D الحقيقية (v2 — بعد ملاحظات المراجعة)
النسخة الأولى (2.5D) رُفضت بصريًا؛ لذلك أُعيد بناء العيّنة كاملة كمشاهد **ثلاثية الأبعاد حقيقية**:
- محرّك ray-tracing برمجي بـ numba (`sample/render3d/tracer.py`): كرات/بيضاويات/كبسولات/صناديق/أسطوانات، ظلال مُسقطة من 5 مصادر ضوء، ضباب، حبيبات فيلم، وتحديد أسود (outline) حقيقي عبر كشف الحواف.
- غرفة 3D كاملة (`room.py`): جدران جصّية دافئة، نافذة مضيئة، ملصق كوكب، مكتب + شاشة + مصباح + صبّار + كوب أحمر + كرسي + مكتبة كتب ملوّنة + سجادة + مصباح معلّق.
- شخصية chibi ثلاثية الأبعاد (`character.py`): رأس كرة أبيض ضخم بوجه مرسوم يُسقط على الكرة، شعر بني غامق متشعّب (خصلات + فرقة + قمم)، جسم بيضاوي بكنزة خضراء محبوكة، ذراعان حبريتان وسندان أسودان (Mitten)، 9 تعبيرات وجه.
- 11 مشهداً: 6 مشاهد غرفة 3D بحركة كاميرا 3D حقيقية + 5 لقطات UI مسطّحة (كما في المرجع) + تايتل.
- الملف النهائي: `sample/deliver/khayal_sample3d.mp4` — 78 MB، 1920×1080، 30 fps، 1425 إطاراً، 47.50 s، H.264 High yuv420p، AAC 192k 48 kHz stereo، −16.09 LUFS، true peak −2.05 dBTP (24.3 دقيقة رندر على نواتين، ~1.0 fps).
- لقطات: `sample/deliver/stills3d/` وورقة لقطات `sample/deliver/khayal3d_contact_sheet.jpg`.

### تشغيل نسخة 3D
```bash
python3 sample/render3d/film3d.py --stills 3.0,20.0,37.2 --scale 0.5 --out /tmp   # لقطات سريعة
python3 sample/render3d/film3d.py --video sample/build3d/khayal_sample3d.mp4 --audio sample/build/audio/mix.wav
python3 sample/render3d/qa3d.py sample/build3d/khayal_sample3d.mp4 sample/build3d   # فحص + ورقة لقطات
```

## ملاحظات تقنية
- لا يعتمد على Chromium/Remotion: الرسم كله بـ numpy/Pillow، وتشكيل العربية عبر **HarfBuzz** (uharfbuzz) + FreeType.
- الشخصيات لديها وضعيات/تعبيرات: neutral, talk, shock, worried, angry, happy, smug, sleepy + رمش كل ~4.2 ثانية + كلام متزامن.
- الكاميرا: لقطة واسعة → متوسطة → قريبة للكوب، مع اهتزاز محمول وعمق ميداني خفيف وحبيبات فيلم.
- اللوحات الثلاث (2560×1440) مرسومة بـ ray-tracer برمجي بسيط (rt.py) من هندسة غرفة موصوفة إحداثياً.

## نتيجة فحص الجودة (QA)
| الفحص | النتيجة |
|---|---|
| الدقة / الإطارات / الكوديك | 1920×1080 · 30 fps · H.264 High yuv420p ✅ |
| المدة | 47.50 s (14 مشهداً مصمماً، متوسط 3.4 s/مشهد: تأسيسي 5.6، UI 6.0، slow-mo 4.0، تايتل 6.5) |
| الصوت | AAC 192 kbps · 48 kHz · stereo · −16.15 LUFS · true peak −1.96 dBTP ✅ |
| سرعة قراءة التعليق | 12 مقطعاً، أقصاها 11.4 حرف/ث (الحد 22) ✅ |
| الدفء اللوني (إطار الغرفة) | 94% بكسلات دافئة ✅ |
| الرندر | 1425 إطاراً خلال 473 ثانية (~3.0 fps) على نواتين بدون GPU |
