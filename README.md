# Presentiuo

My personal research notes on preparing data for machine learning, written in English and
Persian (فارسی). Each topic is a self-contained directory containing a short written
document (Markdown and LaTeX) and a runnable Python example.

The focus is the part that is usually left implicit: how a dataset is structured, how text
is cleaned, and how batches reach a model. The examples are small enough to read in one
sitting and are meant to be copied as starting points.

## Topics

| # | Topic | English | فارسی | Code |
|---|---|---|---|---|
| 001 | Dataset structure | [md](001-dataset-structure/en/presentation.md) · [tex](001-dataset-structure/en/presentation.tex) | [md](001-dataset-structure/fa/presentation.md) · [tex](001-dataset-structure/fa/presentation.tex) | [src](001-dataset-structure/src/prepare.py) |
| 002 | Text processing | — | — | — |
| 003 | Data loading | — | — | — |

Status: 001 complete; 002 and 003 are planned (see each directory's `README.md`).

## Repository layout

```
Presentiuo/
├── README.md               this file
├── README.fa.md            Persian version
├── LICENSE
├── 001-dataset-structure/
│   ├── README.md           topic page: purpose, layout, how to run
│   ├── en/presentation.*   English document (Markdown + LaTeX)
│   ├── fa/presentation.*   Persian document (Markdown + LaTeX)
│   ├── src/                runnable example
│   └── data/raw/           input data, never modified
├── 002-text-processing/
└── 003-data-loading/
```

Every topic follows the same shape: `src/` holds the example, `en/` and `fa/` hold the
document in both languages, and `data/` holds its input. Generated files and private notes
are excluded by `.gitignore`.

## Running an example

Each topic is independent. The general pattern:

```bash
cd 001-dataset-structure
python3 -m venv .venv
source .venv/bin/activate
pip install -e . -i https://mirror-pypi.runflare.com/simple
python src/prepare.py
```

The `-i` mirror helps when PyPI is slow; remove it if your connection is fine. Full
instructions and expected output are in each topic's `README.md`.

## Building the documents

The Markdown version reads directly on GitHub. The LaTeX version is the printable form.

- **Overleaf:** upload the `fa/` or `en/` folder, open `presentation.tex`, set
  *Menu → Compiler → XeLaTeX*.
- **Local:** `xelatex presentation.tex` twice (the second run resolves references).
- The Persian document uses `xepersian` and the Vazirmatn font, both available in TeX Live
  2023 and later.

## License

MIT — see [LICENSE](LICENSE).
