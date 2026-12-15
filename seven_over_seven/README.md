# سبعةٌ على سبعة — Seven Over Seven (350 s)

فيلم رسوم متحرّك قصير (٥:٥٠) مبنيّ بالكامل من السيناريو المرفوع `script_ar.txt`، بأسلوب **وِس أندرسون**:
تناظر مركزي، لوحات ألوان مغلقة لكل مشهد، كاميرا لوحة بطيئة (push-in مركزي ٣٫٥٪)، بطاقات فصول، وشخصيات مسطّحة بخطوط سميكة.

## ملفات التسليم
- `deliver/seven_over_seven.mp4` — 1920×1080 · 30 fps · 10,500 إطار · **350.0 s** · H.264 High yuv420p + AAC 192k 48k stereo · **−16.01 LUFS** · قمة −1.64 dBFS · 75 MB
- `deliver/seven_over_seven_contact_sheet.jpg` + `deliver/stills/` — ٢٢ لقطة
- `build/seven_over_seven_1080p30.mp4` — ماستر بجودة أعلى (113 MB، ليس في الريبو)
- `build/mix.wav` — مزيج الصوت النهائي 350 ث (صوت + مؤثرات، بلا موسيقى)

## الأصوات (Fish Audio — s3-pro-free، صوت مثبّت لكل شخصية)
| الشخصية | صوت كرتوني | F0 |
|---|---|---|
| سالم عبد الستار (الحارس) | «العم جدو» (كرتون نتورك) | ~165 Hz |
| رشدي منصور (المفتّش) | «روبن» أبطال التايتنز | ~186 Hz |
| فتحي (القبطان) | «باتمان» الدبلجة العربية | ~86 Hz |
| حسن / عوض / بخيت | المعلم روشي / كرتون / صوت كرتون | — |

- ٧٧ سطرًا في `fish/final/` (٧١ للثلاثي + ٦ للصيادين) — كلها **بلا وسوم أداء** (الوسوم كانت تخلط الصوت)، مع اختيار أفضل محاولة من ٣ لكل سطر حسب طبقة الشخصية.
- سكربت التوليد: `fish/run.py` + GitHub Actions `.github/workflows/fish-vo.yml` (الـsandbox لا يصل إلى api.fish.audio).

## الصوت غير الكلامي (توليد إجرائي — `film/sfx.py`)
٧ أبواق قوارب بنغمات مميزة (الأول حادّ قصير، السابع منخفض مشروخ)، الموج، الريح، الجرس النحاسي، الكبريت، تكتّكة ساعة الجيب والآلة، الصرير، الزجاج المكسور، المجاديف… **بلا موسيقى** (كما يشترط السيناريو).

## التايم لاين (`film/timeline.py`)
| # | المشهد | الوقت | المدة | لوحة اللون |
|---|---|---|---|---|
| 1 | غرفة الحارس | 0:00–0:40 | 40 س | أوكر دافئ |
| 2 | الرصيف والغروب | 0:40–1:35 | 55 س | أزرق مخضر → برتقالي |
| 3 | السلّم وغرفة المصباح | 1:35–2:20 | 45 س | عنبري → أزرق داكن |
| 4 | غرفة المصباح ليلاً (٨ ث سواد) | 2:20–3:20 | 60 س | نيلي/أسود |
| 5 | الضباب والعاصفة | 3:20–4:50 | 90 س | رمادي أزرق |
| 6 | الرصيف عند الفجر | 4:50–5:30 | 40 س | وردي/ذهبي |
| 7 | الظهيرة — ٧ / ٧ | 5:30–5:50 | 20 س | أزرق نظيف |

## إعادة التوليد
```bash
cd seven_over_seven/film
python3 sfx.py      # 30 s — مؤثرات صوتية 350 s
python3 mix.py      # 2 min — مزج مع الأسطر → ../build/mix.wav (−16 LUFS)
python3 render.py --stills 12,50,300 --out /tmp/stills
python3 render.py --video ../build/seven_over_seven_1080p30.mp4 --audio ../build/mix.wav   # ~27 min
```

## البنية
```
seven_over_seven/
  script_ar.txt / VO_lines.csv / VO_tts_list.tsv / VO_CASTING.md / VO_provenance.md   (دفتر الأدوار)
  fish/          run.py · final/ (77 mp3) · lead_final.html · audition*.html · plans
  film/          timeline.py · lib.py · scenes.py · sfx.py · mix.py · render.py
  deliver/       seven_over_seven.mp4 · contact sheet · stills/
  build/         mix.wav · sfx.wav · voice.wav · master mp4 (gitignored)
```
