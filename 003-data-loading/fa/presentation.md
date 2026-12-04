# بارگذاری مناسب داده در معماری شبکه‌های عصبی

## ۱. مقدمه

شبکه‌ی عصبی فایل مجموعه‌داده را نمی‌خواند. تانسورهایی با شکل ثابت می‌خواند، یک batch در هر
گام، و انتظار دارد تانسورها همان چیزی باشند که به نظر می‌رسند: هر سطر هم‌عرض، padding در
جاهایی که بتواند نادیده بگیرد و نمونه‌ها به ترتیبی که الگویی آموزش ندهد که وجود ندارد.

بارگذاری داده لایه‌ی میان جدول و forward pass است. سه تصمیم می‌گیرد که به‌راحتی اشتباه
می‌شوند، چون حتی وقتی غلط باشند حلقه‌ی آموزش اجرا می‌شود: کدام نمونه‌ها در یک batch قرار
می‌گیرند، batch چگونه به یک مستطیل تبدیل می‌شود و batchها به چه ترتیبی می‌رسند. این سند
یک loader را با numpy از صفر می‌سازد تا هر تصمیم دیده شود، اثرشان را روی یک مجموعه‌ی کوچک
نظر اندازه‌گیری می‌کند و بعد نتیجه را به `Dataset` و `DataLoader` در PyTorch نگاشت می‌کند.

## ۲. از جدول تا تانسور

چهار شیء جدول را از مدل جدا می‌کند.

| شیء | مسئولیت | اگر نباشد چه می‌شود |
|---|---|---|
| واژگان | متن → شناسه‌ی عددی، به‌همراه `<pad>` و `<unk>` | شناسه‌ها بین اجراها تغییر می‌کنند |
| Dataset | یک نمونه به ازای هر اندیس: شناسه‌ها و برچسب | حلقه سطرها و برچسب‌ها را قاطی می‌کند |
| تابع collate | فهرست نمونه‌ها → یک batch پدشده | هر batch شکل متفاوتی دارد |
| ترتیب / sampler | کدام اندیس‌ها یک batch را می‌سازند و به چه ترتیبی | مدل ترتیب فایل را یاد می‌گیرد |

واژگان پیش از batch کردن اهمیت دارد. دو شناسه‌ی ویژه رزرو می‌شوند: توکن padding صفر است که
هر خانه‌ی پدشده آن را دارد، و توکن ناشناخته یک است که هر کلمه‌ای که واژگان ندیده آن را
دارد. واژگان بر اساس بسامد و بعد الفبا مرتب می‌شود، پس شناسه‌هایش به ترتیب سطرهای فایل
وابسته نیست.

## ۳. نمونه چه کاری انجام می‌دهد

`src/loader.py` شانزده نظر انگلیسی با طول سه تا دوازده کلمه را بارگذاری می‌کند. همه چیز را
از صفر می‌سازد و اندازه‌گیری‌های بخش ۵ را چاپ می‌کند.

| گام | تابع | چه چیزی را نشان می‌دهد |
|---|---|---|
| واژگان | `Vocabulary.from_texts` | شناسه‌های پایدار، pad و unk اول |
| مجموعه‌داده | `ReviewDataset` | اندیس → (شناسه‌ها، برچسب) |
| padding ثابت | `pad_fixed` | برش و ماسک توکن‌های واقعی |
| padding پویا | `pad_dynamic` | عرض batch فقط به اندازه‌ی بلندترین نمونه‌اش |
| collation | `collate` | فهرست نمونه‌ها به `x`، `mask`، `y` تبدیل می‌شود |
| batchها | `batches` | شافل seedدار؛ batch آخر ممکن است کوچک‌تر باشد |
| سطل‌های طول | `bucket_by_length` | padding کمتر، همچنان به‌هم‌ریخته |

## ۴. مرور پیاده‌سازی

### ۴.۱ padding و ماسک

```python
def pad_fixed(ids: list[int], length: int) -> tuple[list[int], list[int]]:
    kept = ids[:length]
    padded = kept + [PAD] * (length - len(kept))
    mask = [1] * len(kept) + [0] * (length - len(kept))
    return padded, mask
```

padding اجتناب‌ناپذیر است: batch یک آرایه است و آرایه یک مستطیل است. ماسک است که padding را
بی‌ضرر می‌کند. بدون ماسک، مدل به توکن‌های padding مثل کلمه توجه می‌کند و یک جمله، بسته به
اینکه چه کسی دیگر در batch است، انتخاب‌های متفاوتی می‌گیرد.

### ۴.۲ padding پویا

```python
def pad_dynamic(batch: list[list[int]]) -> tuple[np.ndarray, np.ndarray]:
    width = max(len(ids) for ids in batch)
    x = np.full((len(batch), width), PAD, dtype=np.int64)
    mask = np.zeros((len(batch), width), dtype=np.int64)
    for row, ids in enumerate(batch):
        x[row, : len(ids)] = ids
        mask[row, : len(ids)] = 1
    return x, mask
```

عرض ثابت ساده‌تر است ولی محاسبه هدر می‌دهد: اگر بلندترین نمونه‌ی کل مجموعه‌داده دوازده
توکن باشد، هر batch از نمونه‌های سه‌توکنی هم نه ستون padding را محاسبه می‌کند. padding پویا
عرض را به بلندترین نمونه‌ی همین batch محدود می‌کند، پس batchهای کوتاه ارزان‌اند. هزینه این
است که شکل batchها بین گام‌ها تغییر می‌کند و بعضی کرنل‌ها با آن کندتر کار می‌کنند — یک
معاوضه‌ی واقعی، نه یک باگ.

### ۴.۳ collation

```python
def collate(batch, length=None):
    ids = [sample for sample, _ in batch]
    labels = np.array([label for _, label in batch], dtype=np.int64)
    if length is None:
        x, mask = pad_dynamic(ids)
    else:
        pairs = [pad_fixed(i, length) for i in ids]
        x = np.array([p for p, _ in pairs], dtype=np.int64)
        mask = np.array([m for _, m in pairs], dtype=np.int64)
    return x, mask, labels
```

تابع collate همان جایی است که فهرست به تانسور تبدیل می‌شود و جایی برای گرفتن خطاهایی که
بررسی تک‌نونه‌ای نمی‌گیرد: برچسبی که به‌جای عدد رشته است، نمونه‌ای بدون توکن، دو نمونه با
نوع داده‌ی متفاوت. سه آرایه برمی‌گرداند و هر گام بعدی آن‌ها را با هم می‌گیرد.

### ۴.۴ ترتیب: اول شافل، بعد سطل‌بندی

```python
def batches(dataset, size, shuffle, seed):
    order = list(range(len(dataset)))
    if shuffle:
        random.Random(seed).shuffle(order)
    for start in range(0, len(order), size):
        yield order[start:start + size]
```

شافل تزئینی نیست. وقتی batchها به ترتیب فایل گرفته می‌شوند، فایلی که به‌صورت دنباله‌ای
نوشته شده batchهای کاملاً یک‌برچسبی به مدل می‌دهد و gradient با چیدمان فایل نوسان می‌کند، نه
با داده. seed ترتیب را قابل بازتولید می‌کند.

سطل‌بندی طول معاوضه‌ی دیگری است. نمونه‌ها بر اساس طول مرتب، به batch گروه‌بندی و ترتیب
batchها شافل می‌شود:

```python
def bucket_by_length(dataset, seed, batch_size):
    lengths = [len(ids) for ids in dataset.ids]
    order = sorted(range(len(dataset)), key=lambda i: (lengths[i], i))
    groups = [order[i:i + batch_size] for i in range(0, len(order), batch_size)]
    rng = random.Random(seed)
    rng.shuffle(groups)
    return [i for group in groups for i in group]
```

هر batch حالا طول‌های نزدیک دارد، پس padding پویا چیز کمی هدر می‌دهد. برچسب‌های درون یک batch
با طول همبستگی پیدا می‌کنند که می‌تواند آمار batch را منحرف کند؛ بیشتر خط لوله‌های بزرگ این
را می‌پذیرند چون صرفه‌جویی padding زیاد است.

### ۴.۵ batch آخر

حلقه‌ی `range` وقتی اندازه‌ی مجموعه‌داده مضرب batch نباشد، batch آخری با نمونه‌های کمتر
برمی‌گرداند. یک batch عادی با بعد اول کوچک‌تر است. نرمال‌سازی batch روی batchهای کوچک رفتار
متفاوتی دارد و به همین دلیل loaderها اغلب batch آخر را دور می‌ریزند یا تا اندازه‌ی کامل
پد می‌کنند.

### ۴.۶ همان loader در PyTorch

```python
from torch.utils.data import Dataset, DataLoader

class Reviews(Dataset):
    def __init__(self, ids, labels):
        self.ids, self.labels = ids, labels
    def __len__(self):
        return len(self.ids)
    def __getitem__(self, i):
        return {"input_ids": self.ids[i], "labels": self.labels[i]}

loader = DataLoader(
    Reviews(ids, labels),
    batch_size=4,
    shuffle=True,
    collate_fn=collate_fn,
    num_workers=2,
    pin_memory=True,
)
```

`DataLoader` حلقه، شافل، workerها و انتقال به دستگاه را فراهم می‌کند و `collate_fn` دقیقاً
همان تابع بخش ۴.۳ با تانسور به‌جای آرایه است. هر چیزی که این سند اندازه می‌گیرد — عرض batch،
ماسک، ترتیب — با همین دو قطعه تعیین می‌شود، نه با حلقه.

## ۵. نتایج

```
rows 16  vocab 100 tokens (incl. <pad>=0, <unk>=1)
lengths: min 3  max 12
label order in file: 1011010101011010
batch 0, no shuffle : labels [1, 0, 1, 1]
batch 0, seed 42    : labels [1, 1, 1, 0]
fixed length 8: 22 tokens truncated, 11 pad cells
dynamic padding: batch widths [12, 11, 11, 10], 37 pad cells
length buckets  : batch widths [11, 9, 12, 8], 21 pad cells (57% of shuffled)
```

سه خوانش. برچسب‌های فایل جفت‌جفت تکرار می‌شوند و batch به ترتیب فایل همان الگو را ارث
می‌برد (۱، ۰، ۱، ۱)؛ با seed اولین batch «۱، ۱، ۱، ۰» است و با هر seed تازه تغییر می‌کند.
عرض ثابت ۸ از padding پویا کمتر خانه‌ی خالی می‌سازد (۱۱ در مقابل ۳۷) ولی بی‌صدا ۲۲ توکن را
می‌برد. سطل‌بندی این را جبران می‌کند: ۳۷ خانه‌ی خالی به ۲۱ می‌رسد و هیچ توکنی از دست
نمی‌رود.

## ۶. بحث

**چه چیزی را loader باید تضمین کند.** هر batch همان تعداد بعد را دارد؛ هر سطر در یک batch
هم‌عرض است؛ هر خانه‌ی پدشده ماسک صفر دارد؛ هر شناسه‌ی توکن داخل واژگان است؛ ترتیب با seed
قابل بازتولید است؛ و مجموعه‌ی (نمونه، batch) در هر epoch دقیقاً یک‌بار پوشش داده می‌شود.
این‌ها assertهای ارزانی‌اند که ارزش تست شدن دارند، چون خطاهایی را می‌گیرند که حلقه‌ی آموزش
پنهان می‌کند.

**کجا چارچوب کمک می‌کند.** `DataLoader` در PyTorch، `tf.data` در TensorFlow و
`DataCollatorWithPadding` در Hugging Face همه‌ی موارد بالا را، با worker، prefetch و انتقال
به دستگاه پیاده کرده‌اند. نسخه‌ی دست‌نویس این‌جا نشان می‌دهد این قطعه‌ها چه تصمیمی می‌گیرند و
وقتی پیش‌فرض‌های چارچوب ضرر می‌زند مرجع است.

**کجا کمک نمی‌کند.** هیچ ابزاری اندازه‌ی واژگان را نمی‌داند یا نمی‌داند که دور ریختن نمونه‌های
بلند توزیع برچسب‌ها را تغییر می‌دهد؛ این‌ها تصمیم‌های مجموعه‌داده‌اند و کنار مجموعه‌داده، با
seed و تقسیم‌بندی، ثبت می‌شوند.

## ۷. نتیجه‌گیری

بارگذاری داده سه تصمیم است که یک‌بار گرفته می‌شوند و بعد هزاران بار در هر epoch به آن‌ها
اعتماد می‌شود: کدام نمونه‌ها یک batch می‌سازند، batch چگونه مستطیل می‌شود و به چه ترتیبی
می‌رسد. نوشتن صریح این تصمیم‌ها در یک loader کوچک هزینه‌شان را نشان می‌دهد: شافل ترتیب فایل
را از بین می‌برد، padding پویا عرض را در تناسب با داده نگه می‌دارد، ماسک padding را خنثی
می‌کند و سطل‌بندی طول نیمی از ستون‌های هدررفته را حذف می‌کند. پیاده‌سازی چارچوب همین سه
تصمیم را می‌گیرد؛ تنها تفاوت این است که چه کسی حلقه را می‌نویسد.

## منابع

1. Paszke, A., Gross, S., Massa, F., et al. (2019). PyTorch: An Imperative Style,
   High-Performance Deep Learning Library. *Advances in Neural Information Processing
   Systems 32*.
2. PyTorch. *torch.utils.data — DataLoader and Dataset documentation*.
   https://pytorch.org/docs/stable/data.html
3. TensorFlow. *tf.data: Build TensorFlow input pipelines*.
   https://www.tensorflow.org/guide/data
4. Hugging Face. *Padding and truncation*.
   https://huggingface.co/docs/transformers/padding-and-truncation
5. Hugging Face. *Data collators*.
   https://huggingface.co/docs/transformers/main_classes/data_collator
6. Kudo, T., & Richardson, J. (2018). SentencePiece: A simple and language independent
   subword tokenizer and detokenizer for Neural Text Processing. *arXiv:1808.06226*.
7. Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need.
   *Advances in Neural Information Processing Systems 30*.
8. Sculley, D., Holt, G., Golovin, D., et al. (2015). Hidden Technical Debt in Machine
   Learning Systems. *Advances in Neural Information Processing Systems 28*.
9. Ioffe, S., & Szegedy, C. (2015). Batch Normalization: Accelerating Deep Network
   Training by Reducing Internal Covariate Shift. *Proceedings of ICML 2015*.
10. Harris, C. R., Millman, K. J., van der Walt, S. J., et al. (2020). Array programming
    with NumPy. *Nature*, 585, 357–362.
