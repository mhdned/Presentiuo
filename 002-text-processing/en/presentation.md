# Types of text processing in dataset structure

## 1. Introduction

A dataset column of strings is not a feature. Two reviews that a reader considers
identical can differ in a byte: an Arabic `ي` instead of a Persian `ی`, a hidden
non-joiner in the middle of a word, Persian digits in one row and Latin digits in the
next. A model does not see "the same review"; it sees two different token sequences.
Text processing is the step that decides which differences matter and removes the ones
that do not.

This document describes the kinds of processing a text dataset needs, in the order they
are applied, and measures their effect on a small bilingual sample with a script that
uses only the Python standard library and pandas.

## 2. The kinds of text processing

Text processing in a dataset is usually described as one step. In practice it is several
steps with different purposes, and conflating them is where most bugs come from.

| Kind | Question it answers | Example |
|---|---|---|
| Character normalisation | Are two characters the same letter? | `ي` → `ی` |
| Invisible-character handling | Is there a character with no glyph? | diacritics, tatweel |
| Number normalisation | Is `۱۲` the number twelve? | Persian digits → ASCII |
| Punctuation normalisation | Is `،` the same separator as `,`? | `،` → `,` |
| Whitespace normalisation | Is a double space a separator? | runs of spaces → one |
| Comparison keying | Should these rows be compared at all? | tokens only, no punctuation |
| Deduplication | Are two rows the same example? | exact and near duplicates |
| Tokenisation | What is the unit fed to a model? | words, characters, subwords |

The first five are *canonicalisation*: they make equivalent text identical. The next two
are *measurement*: they use the canonical form to count how much duplication the dataset
contains. Tokenisation is a separate choice that changes the vocabulary itself.

## 3. What the example does

The example, `src/normalize.py`, processes eighteen short reviews in Persian and English,
with two near-duplicate pairs and five rows that a rule changes. It applies the rules in
a fixed order and then reports what changed.

| Step | Code | Effect |
|---|---|---|
| Unicode form | `unicodedata.normalize("NFKC", …)` | composed characters become one code point |
| Letter forms | `str.translate(LETTER_TABLE)` | `ي`→`ی`, `ك`→`ک` |
| Diacritics | `ARABIC_DIACRITICS.sub` | harakat and tatweel removed |
| Digits | `str.maketrans(PERSIAN_DIGITS, …)` | `۰–۹` → `0–9` |
| Punctuation | `PUNCTUATION_MAP` | `، ؛ ؟ ٪ «» “” ‘'` → ASCII |
| ZWNJ and spaces | two `re.sub` calls | repeated non-joiners and spaces collapse |
| Tokens | `TOKEN_RE` | letters and hyphenated words, lowercased |

The order matters. Digits are converted after diacritics are removed, so a mark attached
to a digit cannot survive; punctuation is mapped after digits, so the percent sign becomes
`%` and stays attached to the number; whitespace is collapsed last so earlier rules never
have to think about it.

## 4. Implementation walkthrough

### 4.1 A translation table, not a loop

```python
LETTER_TABLE = str.maketrans({"\u064a": "\u06cc", "\u0643": "\u06a9"})  # ي -> ی, ك -> ک

def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(LETTER_TABLE)
    text = ARABIC_DIACRITICS.sub("", text)
    text = text.translate(str.maketrans(PERSIAN_DIGITS, ASCII_DIGITS))
    text = "".join(PUNCTUATION_MAP.get(ch, ch) for ch in text)
    text = re.sub(r"[\u200c]+", ZWNJ, text)
    text = re.sub(r"\s+", " ", text).strip()
    return text
```

The mapping is written with `str.maketrans`, which builds the table `str.translate`
expects. Writing it as a plain `dict` happens to work in most cases but skips the
canonicalisation step of `maketrans`; using the function keeps the intent explicit.
Every rule is a pure function of the string, so each can be tested on its own — which is
exactly what the report does.

### 4.2 A tokeniser that keeps Persian compounds

```python
TOKEN_RE = re.compile(r"[^\W_]+(?:-[^\W_]+)*", re.UNICODE)

def tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in TOKEN_RE.finditer(text)]
```

`\W` matches anything that is not a letter or digit. In Python 3 the `re` module is
Unicode-aware, so Persian letters count as letters and `نمی‌شه` stays one token, ZWNJ
included. `[^\W_]+` excludes the underscore, and the optional `(?:-[^\W_]+)*` keeps
hyphenated English compounds such as `data-loading` together.

### 4.3 A comparison key separate from the display text

```python
def fingerprint(text: str) -> str:
    return " ".join(tokenize(text))
```

The normalised text is what a human reads. The fingerprint is what duplicate detection
uses: it drops punctuation and case, so `Great value.` and `great value!` collide. Keeping
two forms is cheap and prevents the usual mistake of over-normalising the display text
until it is no longer readable.

## 5. Results

All six rules match their expected output, including the Arabic letter forms.

```
| Measure                  | Raw | Normalised |
|--------------------------|-----|------------|
| Rows read                | 18  | 18         |
| Empty texts dropped      | 0   | —          |
| Rows changed by a rule   | —   | 5          |
| Distinct tokens          | 78  | 76         |
| Rows in duplicate pairs  | 0   | 4          |
```

Five rows changed: id 1 used Arabic `ي` forms, id 9 carried a diacritic, and ids 13 and
18 wrote the same number with Latin and Persian digits. Ids 11 and 17 were already
normalised; they differ from other rows only by case or punctuation, which is why they do
not appear here but do appear in the duplicate count.

The more useful number is the last row. Before any processing, no two rows are equal
character for character. After the comparison key, two pairs collide: ids 2 and 14
(`The delivery was fast…` with a trailing period and a lowercase `the`), and ids 10 and
15 (`The manual is missing…` with an exclamation mark). Four rows — 22% of the sample —
would be counted twice by any model trained on it.

The vocabulary shrank from 78 to 76 distinct tokens. That is the expected direction: each
canonicalisation merges spellings rather than creating new ones.

## 6. Discussion

**Where the rules belong.** Rules expressed in code are versioned with the code; the same
file always produces the same output. Rules applied by hand in a spreadsheet are not
reproducible and cannot be reviewed. When a rule changes, the report changes, and the
diff shows exactly which rows moved — which is why the report is generated, not written.

**What the example does not do.** It does not handle Arabic-Indic digits (`٠١٢`), which
appear in text copied from Arabic sources; it does not fold the two forms of `ه` used at
word end; and it does not stem or lemmatise, so `ارسال` and `فرستادن` remain separate
tokens. Each is a rule that can be added to `normalise` and will show up in the report.

**Larger tools.** `hazm` and `parsivar` implement the Persian rules with a much longer
list, including affix handling and lemmatisation. Hugging Face tokenisers handle
subword splitting. Neither replaces the decisions above: they still have to be applied
in a fixed order, versioned, and measured. The value of the small example is that every
rule is visible in one screen.

**Tokenisation is a modelling choice.** Word tokens keep the vocabulary interpretable but
grow with spelling variation; character or subword tokens remove out-of-vocabulary
words but lose the direct link between a token and a word. The choice should be recorded
next to the dataset, because it changes what "the same text" means downstream.

## 7. Conclusion

Text processing in a dataset is canonicalisation plus measurement. Canonicalisation makes
equivalent text identical with a short, ordered list of pure string functions.
Measurement uses the canonical form to find the duplicates and the vocabulary that the
dataset really has — in this sample, 22% of the rows. Both belong in code, under version
control, with the report generated on every run.

## References

1. Unicode Consortium. *Unicode Standard Annex #15: Unicode Normalization Forms*.
   https://unicode.org/reports/tr15/
2. Unicode Consortium. *Unicode Standard Annex #31: Unicode Identifiers and Syntax*.
   https://unicode.org/reports/tr31/
3. The Unicode Consortium. *The Unicode Character Database*.
   https://www.unicode.org/ucd/
4. Roshanzamir, M., et al. (2022). parsivar: A Language Processing Toolkit for Persian.
   *Proceedings of the Thirteenth Language Resources and Evaluation Conference (LREC)*.
5. hazm: Python library for Persian text processing.
   https://github.com/roshan-research/hazm
6. Kudo, T., & Richardson, J. (2018). SentencePiece: A simple and language independent
   subword tokenizer and detokenizer for Neural Text Processing. *arXiv:1808.06226*.
7. Sennrich, R., Haddow, B., & Birch, A. (2016). Neural Machine Translation of Rare Words
   with Subword Units. *Proceedings of ACL 2016*.
8. Python Software Foundation. *re — Regular expression operations*.
   https://docs.python.org/3/library/re.html
9. Python Software Foundation. *Unicode and text*.
   https://docs.python.org/3/howto/unicode.html
10. Gebru, T., Morgenstern, J., Vecchione, B., et al. (2021). Datasheets for Datasets.
    *Communications of the ACM*, 64(12), 86–92.
