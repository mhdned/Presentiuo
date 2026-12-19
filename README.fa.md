# Presentiuo

یادداشت‌های پژوهشی شخصی من درباره‌ی آماده‌سازی داده برای یادگیری ماشین، به انگلیسی و
فارسی. هر موضوع یک پوشه‌ی مستقل است که یک سند کوتاه (Markdown و LaTeX) و یک نمونه‌ی
اجرایی پایتون دارد.

تمرکز روی بخشی است که معمولاً نانوشته می‌ماند: ساختار مجموعه‌داده، پاک‌سازی متن و نحوه‌ی
رسیدن batch‌ها به مدل. نمونه‌ها آن‌قدر کوچک‌اند که در یک نشست خوانده شوند و به‌عنوان
نقطه‌ی شروع کپی شوند.

## موضوع‌ها

<!-- topics:start -->
| موضوع | عنوان | English (en) | فارسی (fa) | کد |
|---|---|---|---|---|
| 001 | dataset structure | [presentation.md](001-dataset-structure/en/presentation.md) · [presentation.tex](001-dataset-structure/en/presentation.tex) · [presentation.pdf](001-dataset-structure/en/presentation.pdf) | [presentation.md](001-dataset-structure/fa/presentation.md) · [presentation.tex](001-dataset-structure/fa/presentation.tex) · [presentation.pdf](001-dataset-structure/fa/presentation.pdf) | [prepare.py](001-dataset-structure/src/prepare.py) |
| 002 | text processing | [presentation.md](002-text-processing/en/presentation.md) · [presentation.tex](002-text-processing/en/presentation.tex) · [presentation.pdf](002-text-processing/en/presentation.pdf) | [presentation.md](002-text-processing/fa/presentation.md) · [presentation.tex](002-text-processing/fa/presentation.tex) · [presentation.pdf](002-text-processing/fa/presentation.pdf) | [normalize.py](002-text-processing/src/normalize.py) |
| 003 | data loading | [presentation.md](003-data-loading/en/presentation.md) · [presentation.tex](003-data-loading/en/presentation.tex) · [presentation.pdf](003-data-loading/en/presentation.pdf) | [presentation.md](003-data-loading/fa/presentation.md) · [presentation.tex](003-data-loading/fa/presentation.tex) · [presentation.pdf](003-data-loading/fa/presentation.pdf) | [loader.py](003-data-loading/src/loader.py) |
| 004 | face age detection | [presentation.md](004-face-age-detection/en/presentation.md) · [presentation.tex](004-face-age-detection/en/presentation.tex) · [presentation.pdf](004-face-age-detection/en/presentation.pdf) | [presentation.md](004-face-age-detection/fa/presentation.md) · [presentation.tex](004-face-age-detection/fa/presentation.tex) · [presentation.pdf](004-face-age-detection/fa/presentation.pdf) | [app.py](004-face-age-detection/src/app.py) · [face_age.py](004-face-age-detection/src/face_age.py) |
| 005 | emotion camera | [presentation.md](005-emotion-camera/en/presentation.md) · [presentation.tex](005-emotion-camera/en/presentation.tex) · [presentation.pdf](005-emotion-camera/en/presentation.pdf) | [presentation.md](005-emotion-camera/fa/presentation.md) · [presentation.tex](005-emotion-camera/fa/presentation.tex) · [presentation.pdf](005-emotion-camera/fa/presentation.pdf) | [Detection.java](005-emotion-camera/app/src/ir/mehtiuo/emotioncamera/Detection.java) · [EmotionClassifier.java](005-emotion-camera/app/src/ir/mehtiuo/emotioncamera/EmotionClassifier.java) · [MainActivity.java](005-emotion-camera/app/src/ir/mehtiuo/emotioncamera/MainActivity.java) · [OverlayView.java](005-emotion-camera/app/src/ir/mehtiuo/emotioncamera/OverlayView.java) |
<!-- topics:end -->

وضعیت: هر پنج موضوع کامل‌اند — ۰۰۱ تا ۰۰۳ یادداشت‌های آماده‌سازی داده و ۰۰۴ و ۰۰۵ دو
تمرین درسی (وب‌اپ محلی تشخیص چهره و بازه‌ی سنی، و اپلیکیشن آفلاین تشخیص احساس اندروید)
هستند. این جدول با `scripts/build_readme.py` و در CI با هر push دوباره ساخته می‌شود.

## ساختار مخزن

```
Presentiuo/
├── README.md               همین راهنما به انگلیسی
├── README.fa.md            نسخه‌ی فارسی
├── LICENSE
├── 001-dataset-structure/
│   ├── README.md           صفحه‌ی موضوع: هدف، ساختار، اجرا
│   ├── en/presentation.*   سند انگلیسی (Markdown + LaTeX)
│   ├── fa/presentation.*   سند فارسی (Markdown + LaTeX)
│   ├── src/                نمونه‌ی اجرایی
│   └── data/raw/           داده‌ی ورودی، هرگز تغییر نمی‌کند
├── 002-text-processing/
├── 003-data-loading/
├── 004-face-age-detection/  وب‌اپ محلی Flask برای تشخیص چهره و بازه‌ی سنی
└── 005-emotion-camera/      اپلیکیشن آفلاین تشخیص احساس اندروید (سورس + APK)
```

موضوع‌ها یک شکل مشترک دارند: `en/` و `fa/` سند را به هر دو زبان نگه می‌دارند، `src/`
نمونه‌ی پایتون را (و موضوع‌های داده `data/` ورودی را)، و موضوع‌های اپلیکیشنی پروژه را
کنار آن‌ها دارند (۰۰۴ فایل `src/app.py` و ۰۰۵ پوشه‌ی `app/` و `scripts/build_apk.sh`).
فایل‌های تولیدشده، وزن‌های مدل و یادداشت‌های خصوصی با `.gitignore` کنار گذاشته می‌شوند.

## اجرای نمونه

هر موضوع مستقل است. الگوی کلی:

```bash
cd 001-dataset-structure
python3 -m venv .venv
source .venv/bin/activate
pip install -e . -i https://mirror-pypi.runflare.com/simple
python src/prepare.py
```

آینه‌ی `-i` برای وقتی است که PyPI کند است؛ اگر اتصال خوب است حذفش کنید. دستورهای کامل و
خروجی مورد انتظار در `README.md` هر موضوع آمده است.

## ساخت سندها

نسخه‌ی Markdown مستقیم روی GitHub خوانده می‌شود و نسخه‌ی LaTeX فرم چاپی است.

PDFها خودکار ساخته می‌شوند: با هر push به `main`، هر `presentation.tex` با XeLaTeX
کامپایل می‌شود، `presentation.pdf` کنارش commit می‌شود و نسخه‌ای برای دیدن در مرورگر روی
GitHub Pages منتشر می‌شود ([`.github/workflows/build-docs.yml`](.github/workflows/build-docs.yml)).
پیوندهای PDF در جدول موضوع‌ها را همین workflow اضافه می‌کند.

سندهای فارسی از قلم Vazirmatn استفاده می‌کنند که بخشی از TeX Live نیست. دو فایل
[`assets/fonts/`](assets/fonts/) در CI خودکار به latex-action داده می‌شوند
(`extra_fonts`). برای ساخت محلی یک بار نصب کنید:

```bash
mkdir -p ~/.local/share/fonts && cp assets/fonts/*.ttf ~/.local/share/fonts/ && fc-cache -f
```

ساخت دستی:

- **آسان‌ترین راه — Overleaf:** پوشه‌ی `fa/` یا `en/` را آپلود کنید، `presentation.tex`
  را باز کنید، از *Menu → Compiler* گزینه‌ی XeLaTeX را انتخاب کنید و PDF را دانلود کنید.
- **محلی:** داخل پوشه‌ی `en/` یا `fa/` دستور `xelatex presentation.tex` را دو بار اجرا
  کنید (اجرای دوم ارجاع‌ها را حل می‌کند). به TeX Live با `xepersian` و قلم Vazirmatn
  نیاز دارید (TeX Live 2023 یا بعد از آن).
- **بدون نصب TeX — Tectonic:** یک دستور، بقیه را خودش دانلود می‌کند:

  ```bash
  cd 001-dataset-structure/en && tectonic presentation.tex
  cd ../fa && tectonic presentation.tex
  ```

  اگر پیام `font "Vazirmatn" cannot be found` دیدید، قلم را یک‌بار دانلود کنید:
  `curl -LO https://github.com/rastikerdar/vazirmatn/releases/download/v33.003/vazirmatn-v33.003.zip`
  را اجرا کنید، فایل را باز کنید و `Vazirmatn-Regular.ttf` و `Vazirmatn-Bold.ttf` را در
  `~/.local/share/fonts/` بگذارید، سپس `fc-cache -f` را اجرا کنید. اگر متن PDF از کادر
  بیرون زده، یکی از دانلودها ناقص مانده است: پوشه‌ی `~/.cache/Tectonic` را پاک کنید و
  دوباره بسازید.

سند انگلیسی عمداً `fontenc` و `lmodern` ندارد: مرحله‌ی ساخت PDF در Tectonic 0.15 فونت‌های
Type 1 را که این بسته‌ها انتخاب می‌کنند، وقتی سند از یک صفحه بیشتر شود رد می‌کند.

جدول‌های موضوع‌ها با [`scripts/build_readme.py`](scripts/build_readme.py) ساخته می‌شوند.
وقتی پوشه‌ی جدید `NNN-topic/` push شود، workflow برایش یک سطر اضافه می‌کند و اگر
`README.md` نداشته باشد یک نسخه‌ی شروع می‌سازد. اسکریپت هرگز متنی بیرون از نشانه‌های
`topics:start` و `topics:end` را تغییر نمی‌دهد.

## تنظیم یک‌باره‌ی workflow

1. یک secret به نام `GH_TOKEN` بسازید: یک personal access token با scope‌ی `repo`.
   workflow با آن commitهای خودش را push می‌کند؛ commitی که با توکن پیش‌فرض
   `GITHUB_TOKEN` push شود باعث اجرای deployment Pages نمی‌شود.
2. به *Settings → Pages* بروید و *Source* را روی **GitHub Actions** بگذارید.

## مجوز

MIT — فایل [LICENSE](LICENSE) را ببینید.
