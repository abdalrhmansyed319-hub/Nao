# KHAYAL — عيّنة إنتاج (Sample Episode)

عيّنة 47.5 ثانية من مسلسل قصير أُنشئت بالكامل عبر مهارة **hybrid-3d2d-episode-animator**:
غرفة ثلاثية الأبعاد + شخصيات 2D بأسلوب «كرتونة» + واجهات UI عربية + تعليق صوتي عربي أصلي + تصميم صوتي وموسيقى أصلية.

**الناتج النهائي:** `sample/out/khayal_sample.mp4` — 1920×1080، 30 fps، H.264 High، AAC 192k، −16 LUFS.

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
python3 sample/render/vo.py            # (اختياري) توليد الصوت – الملفات موجودة في build/vo
python3 sample/render/plates.py        # (اختياري) رندر اللوحات الثلاث 2560×1440
python3 sample/render/audio.py         # مزج الصوت: voice + bed + sfx → build/audio/mix.wav (−16 LUFS)
python3 sample/render/render.py --out sample/out/khayal_sample.mp4 --audio sample/build/audio/mix.wav
python3 sample/render/stills.py 3.0,9.5,33.4 sample/build/stills 0.5   # لقطات اختبار سريعة
```

## البنية
```
sample/
  render/
    khayal/          محرّك الرسم النقي (numpy): easing, gfx, text (HarfBuzz), rt (ray-tracer), characters,
                     ui, timeline, captions, title, fx (cracks/dust/mug), engine
    render.py        مُصدِّر MP4 (rawvideo → ffmpeg H.264/AAC)
    audio.py         تصميم صوتي كامل: ducking + موسيقى حجرة lo-fi 84 BPM (Dm) + SFX تركيبية + mastering
    stills.py        لقطات اختبار مع محاكاة حدود المشاهد
  assets/            خطوط عربية/لاتينية (static instances) + خامات AI
  build/             مخرجات وسيطة (plates, vo, audio, stills)
  out/               الناتج النهائي khayal_sample.mp4
```

## ملاحظات تقنية
- لا يعتمد على Chromium/Remotion: الرسم كله بـ numpy/Pillow، وتشكيل العربية عبر **HarfBuzz** (uharfbuzz) + FreeType.
- الشخصيات لديها وضعيات/تعبيرات: neutral, talk, shock, worried, angry, happy, smug, sleepy + رمش كل ~4.2 ثانية + كلام متزامن.
- الكاميرا: لقطة واسعة → متوسطة → قريبة للكوب، مع اهتزاز محمول وعمق ميداني خفيف وحبيبات فيلم.
- اللوحات الثلاث (2560×1440) مرسومة بـ ray-tracer برمجي بسيط (rt.py) من هندسة غرفة موصوفة إحداثياً.
