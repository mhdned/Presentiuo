# Presentiuo

یادداشت‌های پژوهشی شخصی من درباره‌ی آماده‌سازی داده برای یادگیری ماشین، به انگلیسی و
فارسی. هر موضوع یک پوشه‌ی مستقل است که یک سند کوتاه (Markdown و LaTeX) و یک نمونه‌ی
اجرایی پایتون دارد.

تمرکز روی بخشی است که معمولاً نانوشته می‌ماند: ساختار مجموعه‌داده، پاک‌سازی متن و نحوه‌ی
رسیدن batch‌ها به مدل. نمونه‌ها آن‌قدر کوچک‌اند که در یک نشست خوانده شوند و به‌عنوان
نقطه‌ی شروع کپی شوند.

## موضوع‌ها

<!-- topics:start -->
| موضوع | en | fa | کد |
|---|---|---|---|
| 001 | dataset structure | [presentation.md](001-dataset-structure/en/presentation.md) · [presentation.tex](001-dataset-structure/en/presentation.tex) | [presentation.md](001-dataset-structure/fa/presentation.md) · [presentation.tex](001-dataset-structure/fa/presentation.tex) | [prepare.py](001-dataset-structure/src/prepare.py) |
| 002 | text processing | — | — | — |
| 003 | data loading | — | — | — |
<!-- topics:end -->

وضعیت: موضوع ۰۰۱ کامل است؛ ۰۰۲ و ۰۰۳ برنامه‌ریزی شده‌اند (به `README.md` هر پوشه
نگاه کنید). این جدول با `scripts/build_readme.py` و در CI با هر push دوباره ساخته
می‌شود.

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
└── 003-data-loading/
```

همه‌ی موضوع‌ها یک شکل دارند: `src/` نمونه را نگه می‌دارد، `en/` و `fa/` سند را به هر دو
زبان، و `data/` ورودی را. فایل‌های تولیدشده و یادداشت‌های خصوصی با `.gitignore` کنار
گذاشته می‌شوند.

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

ساخت دستی:

- **Overleaf:** پوشه‌ی `fa/` یا `en/` را آپلود کنید، `presentation.tex` را باز کنید و از
  *Menu → Compiler* گزینه‌ی XeLaTeX را انتخاب کنید.
- **محلی:** `xelatex presentation.tex` را دو بار اجرا کنید (اجرای دوم ارجاع‌ها را
  حل می‌کند).
- سند فارسی از `xepersian` و قلم Vazirmatn استفاده می‌کند که هر دو در TeX Live 2023 و
  بعد از آن موجودند.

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
