"""Turn the raw CSV into a standard dataset: validated, typed, split, documented."""

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "sample.csv"
OUT = ROOT / "data" / "processed"
SEED = 42
LABELS = ["negative", "positive"]
SPLIT_FRACTIONS = {"train": 0.7, "val": 0.15, "test": 0.15}

# Rule 1: one explicit schema. Every processed file has exactly these columns and types.
SCHEMA = pa.schema([
    ("id", pa.int32()),
    ("text", pa.string()),
    ("label", pa.dictionary(pa.int8(), pa.string())),
    ("source", pa.string()),
])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Rule 2: raw files are never edited; every fix happens here and is repeatable."""
    df = df.copy()
    # Remove the unwanted character from the text of the raws data.
    df["text"] = df["text"].str.strip()
    
    # drop empty rows
    df = df[df["text"] != ""]
    
    # drop exact duplicates
    df = df.drop_duplicates(subset=["text"])  
    return df.reset_index(drop=True)


def validate(df: pd.DataFrame) -> pa.Table:
    """Rule 3: fail loudly if the data does not match the schema."""
    bad_labels = sorted(set(df["label"]) - set(LABELS))
    if bad_labels:
        raise ValueError(f"unknown labels: {bad_labels}")
    table = pa.Table.from_pandas(df[SCHEMA.names], schema=SCHEMA, preserve_index=False)
    assert table.schema.equals(SCHEMA)
    return table


def split(table: pa.Table) -> dict[str, pa.Table]:
    """Rule 4: fixed, stratified splits. Same seed -> same splits, every run."""
    labels = table.column("label").to_pylist()
    rng = np.random.default_rng(SEED)
    parts: dict[str, list[int]] = {name: [] for name in SPLIT_FRACTIONS}
    # shuffle inside each label so every split keeps the same label ratio
    for label in LABELS:
        rows = rng.permutation([i for i, y in enumerate(labels) if y == label])
        n = len(rows)
        n_train = round(n * SPLIT_FRACTIONS["train"])
        n_val = round(n * SPLIT_FRACTIONS["val"])
        parts["train"] += list(rows[:n_train])
        parts["val"] += list(rows[n_train:n_train + n_val])
        parts["test"] += list(rows[n_train + n_val:])
    return {name: table.take(sorted(idx)) for name, idx in parts.items()}


def write_card(splits: dict[str, pa.Table]) -> None:
    """Rule 5: the dataset documents itself (a small datasheet)."""
    lines = [
        "# Sample sentiment dataset",
        "",
        f"- Raw file: `data/raw/sample.csv` (sha256 `{sha256(RAW)[:16]}`)",
        f"- Built by: `src/prepare.py` with seed `{SEED}`",
        "",
        "| split | rows | negative | positive |",
        "|---|---|---|---|",
    ]
    for name, table in splits.items():
        labels = table.column("label").to_pylist()
        lines.append(
            f"| {name} | {table.num_rows} | {labels.count('negative')} | {labels.count('positive')} |"
        )
    lines += ["", "## Schema", "", "```", str(SCHEMA), "```"]
    (OUT / "DATASET_CARD.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    raw = pd.read_csv(RAW)
    print(f"raw rows:   {len(raw)}")
    table = validate(clean(raw))
    print(f"clean rows: {table.num_rows}")
    splits = split(table)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, part in splits.items():
        pq.write_table(part, OUT / f"{name}.parquet")
        print(f"{name:<5} rows: {part.num_rows}")
    write_card(splits)
    print(f"written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
