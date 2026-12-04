# Presentiuo

یادداشت‌های پژوهشی شخصی من درباره‌ی آماده‌سازی داده برای یادگیری ماشین، به انگلیسی و
فارسی. هر موضوع یک پوشه‌ی مستقل است که یک سند کوتاه (Markdown و LaTeX) و یک نمونه‌ی
اجرایی پایتون دارد.

تمرکز روی بخشی است که معمولاً نانوشته می‌ماند: ساختار مجموعه‌داده، پاک‌سازی متن و نحوه‌ی
رسیدن batch‌ها به مدل. نمونه‌ها آن‌قدر کوچک‌اند که در یک نشست خوانده شوند و به‌عنوان
نقطه‌ی شروع کپی شوند.

## موضوع‌ها

| # | موضوع | English | فارسی | کد |
|---|---|---|---|---|
| ۰۰۱ | ساختار مجموعه‌داده | [md](001-dataset-structure/en/presentation.md) · [tex](001-dataset-structure/en/presentation.tex) | [md](001-dataset-structure/fa/presentation.md) · [tex](001-dataset-structure/fa/presentation.tex) | [src](001-dataset-structure/src/prepare.py) |
| ۰۰۲ | پردازش متن | — | — | — |
| ۰۰۳ | بارگذاری داده | — | — | — |

وضعیت: موضوع ۰۰۱ کامل است؛ ۰۰۲ و ۰۰۳ برنامه‌ریزی شده‌اند (به `README.md` هر پوشه
نگاه کنید).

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

- **Overleaf:** پوشه‌ی `fa/` یا `en/` را آپلود کنید، `presentation.tex` را باز کنید و از
  *Menu → Compiler* گزینه‌ی XeLaTeX را انتخاب کنید.
- **محلی:** `xelatex presentation.tex` را دو بار اجرا کنید (اجرای دوم ارجاع‌ها را
  حل می‌کند).
- سند فارسی از `xepersian` و قلم Vazirmatn استفاده می‌کند که هر دو در TeX Live 2023 و
  بعد از آن موجودند.

## مجوز

MIT — فایل [LICENSE](LICENSE) را ببینید.
