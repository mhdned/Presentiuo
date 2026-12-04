# 003 — Data loading

Status: **planned.** The document and the example are not written yet.

## Scope

How prepared data reaches a neural network: dataset objects, batching, padding,
collation, shuffling, and the difference between a correct loader and a fast one.

Planned outline:

1. From a table to a tensor — the interface a model expects
2. Batching — fixed vs. dynamic batch size, why the last batch is special
3. Padding and masks — sequences of different lengths
4. Collation — turning a list of samples into one batch
5. Shuffling, sampling and reproducibility
6. What `torch.utils.data.DataLoader` does for you, and what it does not
7. Conclusion

## Planned layout

Same shape as [001](../001-dataset-structure/):

```
003-data-loading/
├── README.md
├── en/presentation.md, presentation.tex
├── fa/presentation.md, presentation.tex
└── src/loader.py           batching + padding, implemented by hand
```

The example will implement the loop without PyTorch so every step is visible, then show
the equivalent `Dataset` / `DataLoader` code for comparison. That keeps the example
installable with `pandas` and `numpy` alone, which matters where downloading PyTorch is
slow.
