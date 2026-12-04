"""Turn tokenised reviews into padded batches, with masks, sorting, and a loader.

Every step is written by hand so the shapes are visible: vocabulary, dataset,
collation, length bucketing, and a loader loop. A short PyTorch translation is in the
document (Section 4.6), not in this file, so the example runs with pandas and numpy only.

Run from this directory:

    python src/loader.py
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "sample.csv"
OUT = ROOT / "data" / "processed"

PAD, UNK = 0, 1
TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
FIXED_LEN = 8       # every sequence is cut or padded to this length
BATCH_SIZE = 4
SEED = 42


@dataclass
class Vocabulary:
    tokens: list[str]

    @classmethod
    def from_texts(cls, texts: list[str], min_count: int = 1) -> "Vocabulary":
        counts: dict[str, int] = {}
        for text in texts:
            for token in tokenize(text):
                counts[token] = counts.get(token, 0) + 1
        # stable order: frequent first, then alphabetical, so ids never depend on row order
        kept = [t for t, n in counts.items() if n >= min_count]
        kept.sort(key=lambda t: (-counts[t], t))
        return cls(tokens=["<pad>", "<unk>"] + kept)

    def __len__(self) -> int:
        return len(self.tokens)

    def encode(self, text: str) -> list[int]:
        index = {t: i for i, t in enumerate(self.tokens)}
        return [index.get(token, UNK) for token in tokenize(text)]


def tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in TOKEN_RE.finditer(text)]


class ReviewDataset:
    """A list of (ids, label) pairs; indexing returns one raw example."""

    def __init__(self, rows: pd.DataFrame, vocab: Vocabulary):
        self.ids = [vocab.encode(text) for text in rows["text"]]
        self.labels = [1 if label == "positive" else 0 for label in rows["label"]]

    def __len__(self) -> int:
        return len(self.ids)

    def __getitem__(self, i: int) -> tuple[list[int], int]:
        return self.ids[i], self.labels[i]


def pad_fixed(ids: list[int], length: int) -> tuple[list[int], list[int]]:
    """Fixed-length padding: truncate, pad with PAD, and mask the real tokens."""
    kept = ids[:length]
    padded = kept + [PAD] * (length - len(kept))
    mask = [1] * len(kept) + [0] * (length - len(kept))
    return padded, mask


def pad_dynamic(batch: list[list[int]]) -> tuple[np.ndarray, np.ndarray]:
    """Dynamic padding: the batch gets the width of its longest sample only."""
    width = max(len(ids) for ids in batch)
    x = np.full((len(batch), width), PAD, dtype=np.int64)
    mask = np.zeros((len(batch), width), dtype=np.int64)
    for row, ids in enumerate(batch):
        x[row, : len(ids)] = ids
        mask[row, : len(ids)] = 1
    return x, mask


def collate(batch: list[tuple[list[int], int]], length: int | None = None):
    """Turn a list of samples into one padded batch. length=None means dynamic."""
    ids = [sample for sample, _ in batch]
    labels = np.array([label for _, label in batch], dtype=np.int64)
    if length is None:
        x, mask = pad_dynamic(ids)
    else:
        pairs = [pad_fixed(i, length) for i in ids]
        x = np.array([p for p, _ in pairs], dtype=np.int64)
        mask = np.array([m for _, m in pairs], dtype=np.int64)
    return x, mask, labels


def batches(dataset: ReviewDataset, size: int, shuffle: bool, seed: int):
    """Yield index lists. The last batch can be shorter; it is a batch like any other."""
    order = list(range(len(dataset)))
    if shuffle:
        random.Random(seed).shuffle(order)
    for start in range(0, len(order), size):
        yield order[start:start + size]


def batched_by_order(dataset: ReviewDataset, order: list[int], batch_size: int):
    """Yield batches in an explicit order (used for length bucketing)."""
    for start in range(0, len(order), batch_size):
        yield order[start:start + batch_size]


def bucket_by_length(dataset: ReviewDataset, seed: int, batch_size: int) -> list[int]:
    """Sort by length, shuffle the order of whole batches, keep each batch's widths similar.

    Unlike a global shuffle, this trades some randomness for less padding; the batches
    themselves are still in a different order on every seed.
    """
    lengths = [len(ids) for ids in dataset.ids]
    order = sorted(range(len(dataset)), key=lambda i: (lengths[i], i))
    groups = [order[i:i + batch_size] for i in range(0, len(order), batch_size)]
    rng = random.Random(seed)
    rng.shuffle(groups)
    return [i for group in groups for i in group]


def main() -> None:
    rows = pd.read_csv(RAW, dtype=str).fillna("")
    vocab = Vocabulary.from_texts(rows["text"].tolist())
    dataset = ReviewDataset(rows, vocab)

    print(f"rows {len(dataset)}  vocab {len(vocab)} tokens (incl. <pad>=0, <unk>=1)")
    print(f"lengths: min {min(map(len, dataset.ids))}  max {max(map(len, dataset.ids))}")

    # (1) order matters when the file is sorted
    print(f"label order in file: {''.join(map(str, dataset.labels))}  <- 1=positive, 0=negative: the file is written in short runs")
    first = list(batches(dataset, BATCH_SIZE, shuffle=False, seed=SEED))[0]
    print(f"batch 0, no shuffle : labels {[dataset.labels[i] for i in first]}")
    shuffled_first = list(batches(dataset, BATCH_SIZE, shuffle=True, seed=SEED))[0]
    print(f"batch 0, seed {SEED}   : labels {[dataset.labels[i] for i in shuffled_first]}")

    # (2) fixed length: counts tokens lost and pad cells created
    fixed = [pad_fixed(ids, FIXED_LEN) for ids in dataset.ids]
    lost = sum(len(ids) - sum(m) for ids, (_, m) in zip(dataset.ids, fixed))
    pad_cells = sum(len(m) - sum(m) for _, m in fixed)
    print(f"fixed length {FIXED_LEN}: {lost} tokens truncated, {pad_cells} pad cells")

    # (3) dynamic padding: width per batch, total pad cells
    total_pad, widths = 0, []
    for idx in batches(dataset, BATCH_SIZE, shuffle=True, seed=SEED):
        x, mask, _ = collate([dataset[i] for i in idx])
        widths.append(x.shape[1])
        total_pad += int((mask == 0).sum())
    print(f"dynamic padding: batch widths {widths}, {total_pad} pad cells")

    # (4) length bucketing: same dynamic padding, but every batch is made of similar
    # lengths, so each batch is only as wide as its own samples
    ordered = bucket_by_length(dataset, SEED, BATCH_SIZE)
    bucket_pad, bucket_widths = 0, []
    for idx in batched_by_order(dataset, ordered, BATCH_SIZE):
        x, mask, _ = collate([dataset[i] for i in idx])
        bucket_widths.append(x.shape[1])
        bucket_pad += int((mask == 0).sum())
    ratio = bucket_pad / total_pad if total_pad else 0
    print(f"length buckets  : batch widths {bucket_widths}, {bucket_pad} pad cells "
          f"({ratio:.0%} of shuffled, seed {SEED})")

    # (5) what a model must ignore: padding inside a real row
    x, mask, y = collate([dataset[i] for i in shuffled_first])
    short = int(np.argmin(mask.sum(axis=1)))
    print(f"decoded row {short}: {' '.join(vocab.tokens[i] for i in x[short])}")

    # (6) write the batch so the shapes can be inspected outside the script
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"row": range(len(y)), "label": y}).to_csv(OUT / "batch_labels.csv", index=False)
    np.save(OUT / "batch_x.npy", x)
    np.save(OUT / "batch_mask.npy", mask)
    print(f"x {x.shape}  mask {mask.shape}  y {y.shape}  -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
