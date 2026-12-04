# ساختار استاندارد مجموعه‌داده برای برنامه‌نویسان پایتون

## ۱. مقدمه

بیشتر پروژه‌های داده با یک فایل به نام `data.csv` در یک پوشه شروع می‌شوند. فایل با دست
ویرایش می‌شود، داخل نوت‌بوک فیلتر می‌شود، یک‌بار تقسیم می‌شود و بعد در تمام آزمایش‌های
بعدی دوباره استفاده می‌شود. سه ماه بعد هیچ‌کس نمی‌تواند بگوید کدام سطرها حذف شدند، کدام
مدل کدام سطرها را دیده، یا چرا دو اجرای همان نوت‌بوک نتیجه‌ی متفاوتی می‌دهند.

مشکل، قالب CSV نیست. مشکل این است که مجموعه‌داده به‌جای یک اثر نرم‌افزاری با رابط مشخص،
محصول جانبیِ غیررسمیِ تحلیل در نظر گرفته می‌شود. این سند یک ساختار کوچک و صریح برای
مجموعه‌داده‌های پایتونی توصیف می‌کند و یک نمونه‌ی اجرایی را گام‌به‌گام مرور می‌کند که
داده را از یک فایل خام با پنج تضمین می‌سازد: یک schema واحد، ورودی خام دست‌نخورده،
نوع‌های اعتبارسنجی‌شده، تقسیم‌بندی قطعی و مستندسازی خودکار.

## ۲. ساختار مرجع

این ساختار عمداً کوچک است و از چهار تصمیم تشکیل می‌شود.

**داده‌ی خام و پردازش‌شده جدا هستند.** فایل‌های `data/raw/` فقط ورودی و فقط‌خواندنی‌اند و
هیچ بخشی از خط لوله در آن‌ها نمی‌نویسد. هر اصلاحی در کد انجام می‌شود و در هر اجرا دوباره
اعمال می‌شود؛ بنابراین تاریخ داده همان تاریخ اسکریپت است.

**یک schema صریح.** فایل‌های پردازش‌شده مجموعه‌ی مشخصی از ستون‌ها و نوع‌های فیزیکی
دارند که در یک نقطه از کد نوشته شده است. خواننده لازم نیست حدس بزند `id` عدد است یا
رشته، و تغییر schema یک diff قابل‌مشاهده است.

**تقسیم‌بندی‌ها ثابت‌اند.** بخش‌های train، validation و test با یک seed ثابت و کسر
مستندشده ساخته می‌شوند. فایل ورودی یکسان و seed یکسان همیشه همان بخش‌بندی را تولید
می‌کنند.

**مجموعه‌داده خودش را مستند می‌کند.** یک card کوتاه و تولیدشده، فایل منبع، هش آن، seed،
تعداد سطرهای هر بخش و schema را ثبت می‌کند. این card با همان اسکریپتی نوشته می‌شود که
داده را می‌نویسد، پس نمی‌تواند از داده عقب بماند.

| مسیر | نقش | نویسنده |
|---|---|---|
| `data/raw/sample.csv` | ورودی، هرگز تغییر نمی‌کند | انسان |
| `data/processed/train.parquet` | بخش آموزش | `src/prepare.py` |
| `data/processed/val.parquet` | بخش اعتبارسنجی | `src/prepare.py` |
| `data/processed/test.parquet` | بخش آزمون | `src/prepare.py` |
| `data/processed/DATASET_CARD.md` | فراداده‌ی تولیدشده | `src/prepare.py` |

نمونه برای فایل‌های پردازش‌شده از Parquet به‌جای CSV استفاده می‌کند. Parquet خودِ schema
را در فایل ذخیره می‌کند و تفاوت رشته و دسته را حفظ می‌کند، کاری که CSV نمی‌کند. هزینه‌ی
آن وابستگی به `pyarrow` است که پروژه آن را اعلام می‌کند.

## ۳. نمونه چه کاری انجام می‌دهد

نمونه یک اسکریپت واحد است، `src/prepare.py`، با یک تابع برای هر قاعده.

| گام | تابع | تضمین |
|---|---|---|
| خواندن | `pd.read_csv` | فایل خام فقط‌خواندنی باز می‌شود |
| پاک‌سازی | `clean` | فاصله‌های اضافی، سطرهای خالی و تکراری‌ها حذف می‌شوند |
| اعتبارسنجی | `validate` | برچسب ناشناخته رد می‌شود، جدول با schema ساخته می‌شود |
| تقسیم | `split` | تقسیم لایه‌بندی‌شده‌ی ۷۰/۱۵/۱۵ با seed ثابت |
| مستندسازی | `write_card` | card از خروجی واقعی بازتولید می‌شود |

هر تابع یک مسئولیت دارد و حالت پنهانی نگه نمی‌دارد. اسکریپت در پایان سه فایل Parquet و
card را در `data/processed/` می‌نویسد.

## ۴. مرور پیاده‌سازی

### ۴.۱ یک schema

```python
SCHEMA = pa.schema([
    ("id", pa.int32()),
    ("text", pa.string()),
    ("label", pa.dictionary(pa.int8(), pa.string())),
    ("source", pa.string()),
])
```

schema یک مقدار است، نه یک قرارداد نانوشته. ستون `label` به‌صورت رشته‌ی
دیکشنری‌کدشده ذخیره می‌شود: فایل یک نسخه از هر برچسب متمایز و کد عددی کوچک برای هر
سطر را نگه می‌دارد؛ این کار دسته‌های پرتکرار را ارزان می‌کند بدون آنکه نحوه‌ی خواندن
ستون تغییر کند.

### ۴.۲ پاک‌سازی بدون دست‌زدن به فایل خام

```python
def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["text"] = df["text"].str.strip()
    df = df[df["text"] != ""]
    df = df.drop_duplicates(subset=["text"])
    return df.reset_index(drop=True)
```

حذف فاصله‌های ابتدا و انتها بخشی از پاک‌سازی است، چون تفاوت فاصله تکراری‌ها را پنهان
می‌کند: دو سطری که فقط در یک فاصله‌ی انتهایی تفاوت دارند، همان نظر تکراری‌اند. حذف
تکراری‌های دقیق روی `text` نسخه‌ی دوم را برمی‌دارد. هیچ چیزی در `data/raw/` بازنویسی
نمی‌شود.

### ۴.۳ اعتبارسنجی که با صدای بلند شکست می‌خورد

```python
def validate(df: pd.DataFrame) -> pa.Table:
    bad_labels = sorted(set(df["label"]) - set(LABELS))
    if bad_labels:
        raise ValueError(f"unknown labels: {bad_labels}")
    table = pa.Table.from_pandas(df[SCHEMA.names], schema=SCHEMA, preserve_index=False)
    assert table.schema.equals(SCHEMA)
    return table
```

دو بررسی پیش از نوشتن هر فایلی اجرا می‌شود. اولی برچسب‌های خارج از مجموعه‌ی مجاز را رد
می‌کند و مقادیر متخلف را به‌صورت مرتب چاپ می‌کند تا پیام خطا پایدار و قابل‌جست‌وجو باشد.
دومی DataFrame را با schema به جدول Arrow تبدیل می‌کند؛ این تبدیل یا دقیقاً با نوع‌های
اعلام‌شده موفق می‌شود یا خطا می‌دهد.

### ۴.۴ تقسیم لایه‌بندی‌شده با seed

```python
def split(table: pa.Table) -> dict[str, pa.Table]:
    labels = table.column("label").to_pylist()
    rng = np.random.default_rng(SEED)
    parts = {name: [] for name in SPLIT_FRACTIONS}
    for label in LABELS:
        rows = rng.permutation([i for i, y in enumerate(labels) if y == label])
        n = len(rows)
        n_train = round(n * SPLIT_FRACTIONS["train"])
        n_val = round(n * SPLIT_FRACTIONS["val"])
        parts["train"] += list(rows[:n_train])
        parts["val"] += list(rows[n_train:n_train + n_val])
        parts["test"] += list(rows[n_train + n_val:])
    return {name: table.take(sorted(idx)) for name, idx in parts.items()}
```

حلقه برای هر برچسب یک‌بار اجرا می‌شود، پس هر بخش نسبت برچسب‌های کل مجموعه‌داده را حفظ
می‌کند. درون هر برچسب، اندیس‌ها با مولد seedدارِ `SEED = 42` جایگشت داده می‌شوند؛ همین
seed است که نتیجه را قابل بازتولید می‌کند. سپس `table.take` هر بخش را می‌سازد و `sorted`
ترتیب اصلی سطرها را درون هر بخش برمی‌گرداند.

### ۴.۵ cardی که از خروجی نوشته می‌شود

تابع `write_card` آنچه اسکریپت قصد انجامش را داشته توصیف نمی‌کند؛ جدول‌های تولیدشده را
می‌خواند و سطرها و برچسب‌ها را می‌شمارد. پس card نمی‌تواند با داده‌ای که توصیف می‌کند
تناقض داشته باشد. همچنین شانزده کاراکتر اول هش SHA-256 فایل خام را ثبت می‌کند که ورودی
دقیقِ استفاده‌شده را مشخص می‌کند.

## ۵. خروجی تولیدشده

نمونه‌ی همراه شامل بیست نظر کوتاه محصول به فارسی و انگلیسی است با برچسب `positive` یا
`negative`. اجرای اسکریپت این خروجی را می‌دهد:

```
raw rows:   20
clean rows: 18
train rows: 13
val   rows: 3
test  rows: 2
```

یک سطر حذف می‌شود چون متنش فقط فاصله است و یکی چون تکرار دیگری است، جز فاصله‌ی انتهایی.
هجده سطر باقی‌مانده به سیزده سطر آموزش، سه سطر اعتبارسنجی و دو سطر آزمون تقسیم می‌شوند و
هر دو برچسب در هر بخش حاضرند. schema ثبت‌شده در card دقیقاً با schema اعلام‌شده یکسان است.

کوچک بودن خروجی عمدی است. هدف نمونه شکل خط لوله است، نه اندازه‌ی داده؛ همان اسکریپت
بدون تغییر روی فایلی با یک میلیون سطر اجرا می‌شود.

## ۶. بحث

رویکرد دستی وقتی مناسب است که مجموعه‌داده کوچک، schema پایدار و خط لوله در یک نشست
قابل‌خواندن باشد. وقتی هر یک از این فرض‌ها از بین برود، این رویکرد هم مناسب نیست و
ابزارهای زیر همان حالت‌های شکست را پوشش می‌دهند.

کتابخانه‌ی `datasets` از Hugging Face جدول‌های Arrow نگاشت‌شده در حافظه، پخش جریانی
(streaming) و رابط استاندارد `Dataset` را فراهم می‌کند؛ گام طبیعی بعدی است وقتی داده دیگر
راحت در حافظه جا نمی‌شود یا باید با دیگران به اشتراک گذاشته شود. Croissant یک قالب
فراداده برای توصیف مجموعه‌داده‌هاست تا ابزارها بتوانند آن‌ها را کشف و بارگذاری کنند و
ایده‌ی card تولیدشده را تعمیم می‌دهد. DVC فایل‌های داده و مراحل خط لوله را نسخه‌بندی
می‌کند تا یک commit داده‌ی دقیقِ پشت یک مدل را مشخص کند. Great Expectations و
کتابخانه‌های مشابه اعتبارسنجی را به‌صورت قواعد اعلانی و قابل‌آزمون بیان می‌کنند، نه
بررسی‌های درون‌خطی.

هیچ‌کدام از این ابزارها نیاز به چهار تصمیم بخش ۲ را حذف نمی‌کند؛ فقط تغییر می‌دهند که
چه‌کسی آن‌ها را اعمال کند، نه اینکه چه چیزی باید اعمال شود.

## ۷. نتیجه‌گیری

مجموعه‌داده، قرارداد ورودی برنامه است. نوشتن این قرارداد — یک لایه‌ی خام فقط‌خواندنی، یک
schema، تقسیم‌های seedدار و cardی که از خروجی تولید می‌شود — حدود هشتاد خط پایتون هزینه
دارد و شایع‌ترین منبع نتایج غیرقابل‌بازتولید را حذف می‌کند. نمونه‌ی `src/prepare.py`
عمداً آن‌قدر کوچک است که کامل خوانده شود و به‌عنوان نقطه‌ی شروع کپی شود، نه به‌عنوان یک
فریم‌ورک.

## منابع

1. Gebru, T., Morgenstern, J., Vecchione, B., et al. (2021). Datasheets for Datasets.
   *Communications of the ACM*, 64(12), 86–92.
2. Sculley, D., Holt, G., Golovin, D., et al. (2015). Hidden Technical Debt in Machine
   Learning Systems. *Advances in Neural Information Processing Systems 28*.
3. Pineau, J., Vincent-Lamarre, P., Sinha, K., et al. (2021). Improving Reproducibility
   in Machine Learning Research. *Journal of Machine Learning Research*, 22(164), 1–20.
4. pandas development team. *pandas: IO tools (text, CSV, HDF5, Parquet)*.
   https://pandas.pydata.org/docs/user_guide/io.html
5. Apache Software Foundation. *Apache Parquet Documentation*.
   https://parquet.apache.org/docs/
6. Apache Arrow Developers. *PyArrow Documentation*.
   https://arrow.apache.org/docs/python/
7. Hugging Face. *Datasets: a library for efficient data loading*.
   https://huggingface.co/docs/datasets/
8. Akhtar, M., Benjelloun, O., Conforti, C., et al. (2024). Croissant: A Metadata Format
   for Datasets. *arXiv:2403.19546*.
9. Iterative. *DVC Documentation: Data Version Control*. https://dvc.org/doc
10. Great Expectations. *Great Expectations Documentation*.
    https://docs.greatexpectations.io/
11. Frictionless Data. *Data Package Specifications*.
    https://specs.frictionlessdata.io/
