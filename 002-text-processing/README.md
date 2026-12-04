# 002 — Text processing

Status: **planned.** The document and the example are not written yet.

## Scope

How raw text becomes usable fields in a dataset: normalisation, tokenisation, and the
small decisions that change a model's input without anyone noticing.

Planned outline:

1. Why raw text is not a feature
2. Normalisation — Unicode, Arabic vs. Persian letter forms (`ي` → `ی`, `ك` → `ک`),
   ZWNJ (`نیم‌فاصله`), digits, diacritics
3. Tokenisation — whitespace, punctuation, subwords; what each choice costs
4. Cleaning as data, not as code — where rules live and how they are versioned
5. Measuring the effect — vocabulary size, out-of-vocabulary rate, duplicate rate
6. Conclusion

## Planned layout

Same shape as [001](../001-dataset-structure/):

```
002-text-processing/
├── README.md
├── en/presentation.md, presentation.tex
├── fa/presentation.md, presentation.tex
├── src/normalize.py        normalisation + tokenisation, readable in one sitting
└── data/raw/sample.csv     mixed Persian/English text
```

The example will use only `pandas` (no NLP framework), so the rules stay visible. A short
section of the document will compare the result with `hazm` and Hugging Face tokenizers.
