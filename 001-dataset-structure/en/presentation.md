# A Standard Dataset Structure for Python Programmers

## 1. Introduction

Most data projects begin with a file called `data.csv` in a folder. The file is edited by
hand, filtered inside notebooks, split once, and then reused for every experiment that
follows. Three months later nobody can say which rows were removed, which model saw which
rows, or why two runs of the same notebook disagree.

The problem is not the CSV format. The problem is that the dataset is treated as an
informal by-product of analysis instead of as a software artifact with a defined
interface. This document describes a small, explicit structure for datasets written in
Python, and walks through a working example that produces a dataset from a raw file with
five guarantees: a single schema, untouched raw input, validated types, deterministic
splits, and self-documentation.

## 2. The reference structure

The structure is deliberately small. It consists of four decisions.

**Raw and processed data are separate.** Files under `data/raw/` are read-only inputs.
Nothing in the pipeline writes to them. Every correction happens in code and is applied
again on each run, so the history of the data is the history of the script.

**One explicit schema.** The processed files have a declared set of columns and physical
types, written down in one place in the code. Readers do not have to guess whether `id`
is an integer or a string, and a change to the schema is a visible diff.

**Splits are fixed.** The train, validation and test partitions are derived with a fixed
random seed and a documented fraction. The same input file and the same seed always
produce the same partitions.

**The dataset documents itself.** A short generated card records the source file, its
hash, the seed, the row counts per split, and the schema. It is written by the same
script that writes the data, so it cannot drift out of date.

| Path | Role | Written by |
|---|---|---|
| `data/raw/sample.csv` | Input, never modified | a human |
| `data/processed/train.parquet` | Training split | `src/prepare.py` |
| `data/processed/val.parquet` | Validation split | `src/prepare.py` |
| `data/processed/test.parquet` | Test split | `src/prepare.py` |
| `data/processed/DATASET_CARD.md` | Generated metadata | `src/prepare.py` |

The example uses Parquet rather than CSV for the processed files. Parquet stores the
schema in the file itself and preserves the distinction between strings and categories,
which CSV does not. The cost is a dependency on `pyarrow`, which the project declares.

## 3. What the example does

The example is a single script, `src/prepare.py`, with one function per rule.

| Step | Function | Guarantee |
|---|---|---|
| Read | `pd.read_csv` | raw file is opened read-only |
| Clean | `clean` | whitespace trimmed, empty rows and exact duplicates dropped |
| Validate | `validate` | unknown labels rejected, table built against the schema |
| Split | `split` | stratified 70/15/15 split with a fixed seed |
| Document | `write_card` | card regenerated from the actual output |

Each function has one responsibility and no hidden state. The script ends by writing the
three Parquet files and the card into `data/processed/`.

## 4. Implementation walkthrough

### 4.1 One schema

```python
SCHEMA = pa.schema([
    ("id", pa.int32()),
    ("text", pa.string()),
    ("label", pa.dictionary(pa.int8(), pa.string())),
    ("source", pa.string()),
])
```

The schema is a value, not a convention. `label` is stored as a dictionary-encoded
string: the file keeps one copy of each distinct label and small integer codes per row,
which keeps repeated categories cheap without changing how the column is read.

### 4.2 Cleaning without editing the raw file

```python
def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["text"] = df["text"].str.strip()
    df = df[df["text"] != ""]
    df = df.drop_duplicates(subset=["text"])
    return df.reset_index(drop=True)
```

Trimming is part of cleaning because whitespace differences hide duplicates: two rows
that differ only by a trailing space are the same review. Dropping exact duplicates on
`text` removes the second copy. Nothing is written back to `data/raw/`.

### 4.3 Validation that fails loudly

```python
def validate(df: pd.DataFrame) -> pa.Table:
    bad_labels = sorted(set(df["label"]) - set(LABELS))
    if bad_labels:
        raise ValueError(f"unknown labels: {bad_labels}")
    table = pa.Table.from_pandas(df[SCHEMA.names], schema=SCHEMA, preserve_index=False)
    assert table.schema.equals(SCHEMA)
    return table
```

Two checks run before any file is written. The first rejects labels outside the declared
set and prints the offending values in sorted order, so the error is stable and
searchable. The second converts the frame to an Arrow table against the schema, which
either succeeds with exactly the declared types or raises.

### 4.4 A stratified, seeded split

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

The loop runs once per label, so every split keeps the label ratio of the full dataset.
Within a label the indices are permuted by a generator seeded with `SEED = 42`; the seed
is what makes the result reproducible. `table.take` then materialises each partition, and
`sorted` restores the original row order inside each split.

### 4.5 A card written from the output

`write_card` does not describe what the script intended to do; it reads the produced
tables and counts rows and labels. The card therefore cannot contradict the data it
describes. It also records the first sixteen hex characters of the SHA-256 hash of the
raw file, which identifies the exact input used.

## 5. Generated output

The bundled sample contains twenty short product reviews in Persian and English, labelled
`positive` or `negative`. Running the script produces:

```
raw rows:   20
clean rows: 18
train rows: 13
val   rows: 3
test  rows: 2
```

One row is removed because its text is only whitespace, and one because it duplicates
another review apart from trailing whitespace. The remaining eighteen rows split into
thirteen training, three validation and two test rows, with both labels present in every
split. The schema recorded in the card matches the declared schema exactly.

The output is small on purpose. The point of the example is the shape of the pipeline,
not the size of the data; the same script runs unchanged on a file with a million rows.

## 6. Discussion

The manual approach is appropriate when the dataset is small, the schema is stable, and
the pipeline must be readable in one sitting. It stops being appropriate when any of
those assumptions fails, and the following tools address the failure modes.

Hugging Face `datasets` provides memory-mapped Arrow tables, streaming, and a standard
`Dataset` interface; it is the natural next step when the data no longer fits comfortably
in memory or must be shared with others. Croissant is a metadata format for describing
datasets so that they can be discovered and loaded by tools; it generalises the idea of
the generated card. DVC versions data files and pipeline stages so that a commit
identifies the exact data behind a model. Great Expectations and similar libraries express
validation as declarative, testable rules instead of inline checks.

None of these tools removes the need for the four decisions in Section 2. They change
who enforces them, not what must be enforced.

## 7. Conclusion

A dataset is a program's input contract. Writing the contract down — a read-only raw
layer, one schema, seeded splits, and a card generated from the output — costs about
eighty lines of Python and removes the most common source of unreproducible results. The
example in `src/prepare.py` is intended to be small enough to read completely and to be
copied as a starting point, not to be a framework.

## References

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
9. Iterative. *DVC Documentation: Data Version Control*.
   https://dvc.org/doc
10. Great Expectations. *Great Expectations Documentation*.
    https://docs.greatexpectations.io/
11. Frictionless Data. *Data Package Specifications*.
    https://specs.frictionlessdata.io/
