# BEMRO Core

Turn a long video into short vertical clips with Arabic or English subtitles. It runs on your own computer and needs no API key.
## Why I made this

I make short videos and wanted a free tool that handles Arabic subtitles properly.
[العربية](#العربية)

## Install

You need Python 3.10+ and [FFmpeg](https://ffmpeg.org).

```
pip install .
```

## Use

```
bemro-core talk.mp4
bemro-core talk.mp4 --count 5 --min 15 --max 45 --language ar
bemro-core talk.mp4 --to-english
bemro-core talk.mp4 --srt talk.srt --fit blur
```

Clips and matching `.srt` files go into the `clips` folder. The first run downloads a Whisper speech model. `bemro-core --help` lists every option.

## How it picks clips

It scores each part of the transcript with simple rules: how much speech it has, whether it opens with a question, a number or a strong word, and whether it ends on a full sentence. The rules are in `bemro_core/picker.py`.

## Limits

- Subtitles are in the spoken language, or translated to English. It does not translate into Arabic.
- `--fit crop` cuts to the centre and does not follow faces. Use `--fit blur` to keep the whole picture.
- Use videos you own or have permission to edit.

## Development

```
pip install -e ".[dev]"
pytest
```

The first version was written with help from Claude. MIT license.

---

<div dir="rtl">

## العربية

أداة مجانية تحوّل الفيديو الطويل إلى مقاطع قصيرة عمودية مع ترجمة مكتوبة بالعربي أو الإنجليزي. تعمل على جهازك ولا تحتاج مفتاح API.

**التثبيت:** تحتاج Python 3.10 أو أحدث وبرنامج FFmpeg، ثم:

</div>

```
pip install .
bemro-core talk.mp4 --language ar
```

<div dir="rtl">

تجد المقاطع وملفات الترجمة في مجلد `clips`. أول تشغيل ينزّل موديل Whisper للتعرف على الكلام.

**الحدود:** النص يكون بلغة المتكلم أو مترجماً إلى الإنجليزية، ولا يترجم إلى العربية. القص يكون من وسط الصورة ولا يتابع الوجوه؛ استخدم `--fit blur` لإبقاء الصورة كاملة.

</div>
