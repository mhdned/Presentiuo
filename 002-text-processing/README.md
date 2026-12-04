# 002 — Text processing

Normalise and tokenise Persian/English text in a dataset, then measure what the rules
changed: distinct tokens and near-duplicates.

| | |
|---|---|
| English document | [presentation.md](en/presentation.md) · [presentation.tex](en/presentation.tex) · [presentation.pdf](en/presentation.pdf) |
| سند فارسی | [presentation.md](fa/presentation.md) · [presentation.tex](fa/presentation.tex) · [presentation.pdf](fa/presentation.pdf) |
| Code | [`src/normalize.py`](src/normalize.py) |
| Input | [`data/raw/sample.csv`](data/raw/sample.csv) |

## Layout

```
002-text-processing/
├── en/                     English document (Markdown + LaTeX + PDF)
├── fa/                     Persian document (Markdown + LaTeX + PDF)
├── src/normalize.py        rules, tokeniser, comparison key, report
├── data/raw/sample.csv     18 reviews with Arabic letter forms, diacritics, near-duplicates
└── data/processed/         generated: normalized.csv + REPORT.md
```

## Run it

```bash
cd 002-text-processing

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -e . -i https://mirror-pypi.runflare.com/simple
python src/normalize.py
```

Expected output (the rule table, then):

```
Rows read               : 18
Rows changed by a rule  : 5
Distinct tokens         : 78 raw, 76 normalised
Rows in duplicate pairs : 0 raw, 4 normalised
```

`data/processed/REPORT.md` contains the same numbers with the duplicate ids listed. The
rules are pure functions, so `normalise("اين")` gives `"این"` in a single line — try it in
a REPL to see one rule at a time.

## Build the document

Both `.tex` files compile with XeLaTeX (Persian needs `xepersian` and Vazirmatn). The CI
workflow builds them on every push; locally, from `en/` or `fa/`:

```bash
xelatex presentation.tex
xelatex presentation.tex   # twice, for references
```

or, without a TeX install, `tectonic presentation.tex` (see the root README for the font
step).
