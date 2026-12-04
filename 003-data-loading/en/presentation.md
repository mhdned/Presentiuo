# Proper data loading in neural network architectures

## 1. Introduction

A neural network does not read a dataset file. It reads tensors of a fixed shape, one
batch at a time, and it expects the tensors to mean what they appear to mean: every row
the same width, padding in places it can ignore, samples in an order that does not teach
the model a pattern that is not there.

Data loading is the layer between the table and the forward pass. It makes three
decisions that are easy to get wrong because the training loop still runs when they are
wrong: which samples go together in a batch, how a batch becomes a rectangle, and in
which order batches arrive. This document builds a loader by hand with numpy so every
decision is visible, measures their effect on a small review dataset, and then maps the
result onto PyTorch's `Dataset` and `DataLoader`.

## 2. From a table to a tensor

Four objects separate the table from the model.

| Object | Responsibility | Failure if missing |
|---|---|---|
| Vocabulary | text → integer ids, plus `<pad>` and `<unk>` | ids change between runs |
| Dataset | one sample per index: ids and label | the loop mixes rows and labels |
| Collate function | a list of samples → one padded batch | every batch has a different shape |
| Sampler / ordering | which indices form a batch, in what order | the model learns the file's order |

The vocabulary matters before batching. Two special ids are reserved: `<pad>` = 0, which
every padded cell carries, and `<unk>` = 1, which every word the vocabulary has not seen
carries. The vocabulary is sorted by frequency and then alphabetically, so its ids do not
depend on the order of rows in the file.

## 3. What the example does

`src/loader.py` loads sixteen English reviews with lengths between three and twelve
words. It builds everything from scratch and prints the measurements in Section 5.

| Step | Function | What it shows |
|---|---|---|
| Vocabulary | `Vocabulary.from_texts` | stable ids, `<pad>` and `<unk>` first |
| Dataset | `ReviewDataset` | index → `(ids, label)` |
| Fixed padding | `pad_fixed` | truncation and the mask of real tokens |
| Dynamic padding | `pad_dynamic` | the batch is only as wide as its longest sample |
| Collation | `collate` | a list of samples becomes `x`, `mask`, `y` |
| Batches | `batches` | seeded shuffle, last batch may be shorter |
| Length buckets | `bucket_by_length` | less padding, still shuffled between runs |

## 4. Implementation walkthrough

### 4.1 Padding and the mask

```python
def pad_fixed(ids: list[int], length: int) -> tuple[list[int], list[int]]:
    kept = ids[:length]
    padded = kept + [PAD] * (length - len(kept))
    mask = [1] * len(kept) + [0] * (length - len(kept))
    return padded, mask
```

Padding is unavoidable: a batch is an array, and an array is a rectangle. The mask is
what makes padding harmless. Where a real model with a causal attention layer sees
padding, it ignores it; without a mask it attends to `<pad>` tokens as if they were words,
and the same sentence gives a different embedding depending on who else is in the batch.

### 4.2 Dynamic padding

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

A fixed width is simpler but wastes work: if the longest sample in the whole dataset is
twelve tokens, every batch of three-token samples still computes nine padding columns.
Dynamic padding sets the width to the longest sample in *this* batch, so short batches
are cheap. The cost is that batch shapes change between steps, which some kernels handle
less well — a real trade-off, not a bug.

### 4.3 Collation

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

The collate function is where a list becomes a tensor, and it is the place to catch the
mistakes that a per-sample check cannot: a label that is a string instead of a number, a
sample with no tokens, two samples with different dtypes. It returns three arrays, and
every downstream step takes them together.

### 4.4 Ordering: shuffle, then bucket

```python
def batches(dataset, size, shuffle, seed):
    order = list(range(len(dataset)))
    if shuffle:
        random.Random(seed).shuffle(order)
    for start in range(0, len(order), size):
        yield order[start:start + size]
```

Shuffling is not cosmetic. When batches are taken in file order, a file written in runs
— all positives, then all negatives — gives the model whole batches of one label, and
the gradient swings with the file layout rather than the data. The seed makes the order
reproducible: the same seed gives the same batches on every run.

Length bucketing is the opposite trade. Samples are sorted by length, grouped into
batches, and the batch order is shuffled:

```python
def bucket_by_length(dataset, seed, batch_size):
    lengths = [len(ids) for ids in dataset.ids]
    order = sorted(range(len(dataset)), key=lambda i: (lengths[i], i))
    groups = [order[i:i + batch_size] for i in range(0, len(order), batch_size)]
    rng = random.Random(seed)
    rng.shuffle(groups)
    return [i for group in groups for i in group]
```

Each batch now has similar lengths, so dynamic padding wastes little. The batch order is
still random, but the labels inside a batch are correlated with length, which can bias
batch statistics; most large training pipelines accept this because the padding saving is
large.

### 4.5 The last batch

`range(0, len(order), size)` yields a final batch with fewer than `size` samples when the
dataset is not a multiple of the batch size. It is a normal batch with a smaller first
dimension. Some layers, batch normalisation in particular, behave differently on small
batches, which is why loaders often drop the last batch or pad it to full size.

### 4.6 The same loader in PyTorch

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

`DataLoader` supplies the loop, the shuffling, the workers and the device transfer;
`collate_fn` is exactly the function from Section 4.3 with tensors instead of arrays.
Everything this document measures — batch width, mask, order — is decided by those two
pieces, not by the loop.

## 5. Results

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

Three readings. First, the file runs alternate labels in pairs, and a batch taken in file
order inherits that pattern: `[1, 0, 1, 1]`. With a seed the first batch is `[1, 1, 1, 0]`
and, more importantly, different on every run of the experiment with a different seed.

Second, fixed width 8 is cheaper in pad cells (11) than dynamic padding (37) but destroys
22 tokens — longer reviews are silently cut. Fixed width is only safe when the chosen
length is above the dataset's maximum, and then it is the most expensive option.

Third, bucketing cuts padding from 37 to 21 cells without truncating anything: every
token is kept, the wasted columns are removed.

## 6. Discussion

**What the loader must guarantee.** Every batch has the same number of tensor dimensions;
every row in a batch has the same width; every padded cell has mask 0; every token id is
inside the vocabulary; the order is reproducible from a seed; and the set of (sample,
batch) pairs covers the dataset exactly once per epoch. These are cheap assertions and
worth writing as tests — they catch the mistakes that training loops hide.

**Where the framework helps.** PyTorch's `DataLoader`, TensorFlow's `tf.data`, and
Hugging Face's `DataCollatorWithPadding` implement all of the above, including workers,
prefetching and device transfer. The hand-written version here exists to show what those
pieces decide, and is useful as a reference when a framework's default padding choice
hurts.

**Where it does not.** None of these tools knows the vocabulary size, the maximum length,
or that dropping long samples changes the label distribution. Those are dataset decisions
and belong next to the dataset, with the seed and the split, as in the first topic.

## 7. Conclusion

Data loading is three decisions made once and then trusted thousands of times per epoch:
which samples form a batch, how the batch becomes a rectangle, and in which order. Making
them explicit in a small loader shows their cost: shuffle removes the file's order,
dynamic padding keeps the width proportional to the data, a mask keeps padding inert, and
length bucketing removes half the wasted columns. The framework implementation uses the
same three decisions; the only difference is who writes the loop.

## References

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
