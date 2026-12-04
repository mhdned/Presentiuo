# 003 — Data loading

How prepared data reaches a neural network: batching, padding, masks, shuffling and
length bucketing, implemented by hand with numpy and mapped onto PyTorch.

| | |
|---|---|
| English document | [presentation.md](en/presentation.md) · [presentation.tex](en/presentation.tex) · [presentation.pdf](en/presentation.pdf) |
| سند فارسی | [presentation.md](fa/presentation.md) · [presentation.tex](fa/presentation.tex) · [presentation.pdf](fa/presentation.pdf) |
| Code | [`src/loader.py`](src/loader.py) |
| Input | [`data/raw/sample.csv`](data/raw/sample.csv) |

## Layout

```
003-data-loading/
├── en/                     English document (Markdown + LaTeX + PDF)
├── fa/                     Persian document (Markdown + LaTeX + PDF)
├── src/loader.py           vocabulary, dataset, collate, shuffle, buckets
├── data/raw/sample.csv     16 English reviews, 3 to 12 words
└── data/processed/         generated: batch_x.npy + batch_mask.npy + batch_labels.csv
```

## Run it

```bash
cd 003-data-loading

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -e . -i https://mirror-pypi.runflare.com/simple
python src/loader.py
```

Expected output:

```
rows 16  vocab 100 tokens (incl. <pad>=0, <unk>=1)
lengths: min 3  max 12
label order in file: 1011010101011010  <- 1=positive, 0=negative
batch 0, no shuffle : labels [1, 0, 1, 1]
batch 0, seed 42    : labels [1, 1, 1, 0]
fixed length 8: 22 tokens truncated, 11 pad cells
dynamic padding: batch widths [12, 11, 11, 10], 37 pad cells
length buckets  : batch widths [11, 9, 12, 8], 21 pad cells (57% of shuffled, seed 42)
```

The example needs only `pandas` and `numpy`. The PyTorch `Dataset` / `DataLoader`
translation is in the document (Section 4.6); copying it in a training script is the
next step.

## Build the document

Both `.tex` files compile with XeLaTeX (Persian needs `xepersian` and Vazirmatn). The CI
workflow builds them on every push; locally, from `en/` or `fa/`:

```bash
xelatex presentation.tex
xelatex presentation.tex   # twice, for references
```

or, without a TeX install, `tectonic presentation.tex` (see the root README for the font
step).
