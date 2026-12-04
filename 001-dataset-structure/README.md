# 001 — Dataset structure

Build a standard dataset from a raw file: one schema, untouched raw input, validated
types, seeded stratified splits, and a generated dataset card.

| | |
|---|---|
| English document | [presentation.md](en/presentation.md) · [presentation.tex](en/presentation.tex) |
| سند فارسی | [presentation.md](fa/presentation.md) · [presentation.tex](fa/presentation.tex) |
| Code | [`src/prepare.py`](src/prepare.py) |
| Input | [`data/raw/sample.csv`](data/raw/sample.csv) |

The PDF is built by CI on every push: `<lang>/presentation.pdf` is committed next to its
`.tex`, and the root README links a Pages copy. Locally you can compile it yourself, see
*Build the document* below.

## Layout

```
001-dataset-structure/
├── en/                     English document (Markdown + LaTeX)
├── fa/                     Persian document (Markdown + LaTeX)
├── src/prepare.py          the whole pipeline, one function per rule
├── data/raw/sample.csv     20 short product reviews, never modified
└── data/processed/         generated: train/val/test.parquet + DATASET_CARD.md
```

## Run it

```bash
cd 001-dataset-structure

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -e . -i https://mirror-pypi.runflare.com/simple
python src/prepare.py
```

The mirror is only there because PyPI is often slow from Iran; drop `-i ...` if your
connection is fine. If `pip` still times out, retry or use
`pip install --no-build-isolation -e .`.

Expected output:

```
raw rows:   20
clean rows: 18
train rows: 13
val   rows: 3
test  rows: 2
written to data/processed
```

Two rows are dropped (one is empty, one duplicates another review). The script is
deterministic: the same input and `SEED = 42` always give the same three files.

## Build the document

LaTeX sources are compiled with XeLaTeX (Persian needs `xepersian`). CI runs this with
`xu-cheng/latex-action`; to do it yourself, from the `en/` or `fa/` folder:

```bash
xelatex presentation.tex
xelatex presentation.tex   # twice, for references
```

In Overleaf, upload the folder and set *Menu → Compiler → XeLaTeX*.

`notes/` is private and ignored by Git.
