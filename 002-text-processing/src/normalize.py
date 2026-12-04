"""Normalise and tokenise Persian/English review text, then measure what changed.

The rules below, in this order, turn the raw text column into a comparably written
column: same letter forms, no invisible differences, consistent punctuation. The script
then measures what that did to the vocabulary and to near-duplicate detection.

Run from this directory:

    python src/normalize.py
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "sample.csv"
OUT = ROOT / "data" / "processed"

ZWNJ = "\u200c"
# Letters that exist in both Arabic and Persian; Persian text must use the Persian form.
LETTER_TABLE = str.maketrans({"\u064a": "\u06cc", "\u0643": "\u06a9"})  # ي -> ی, ك -> ک
ARABIC_DIACRITICS = re.compile("[\u064b-\u0652\u0670\u0640]")  # harakat and tatweel
PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ASCII_DIGITS = "0123456789"
# Every punctuation character collapses to its ASCII equivalent.
PUNCTUATION_MAP = {
    "،": ",", "؛": ";", "؟": "?", "٪": "%",
    "«": '"', "»": '"', "“": '"', "”": '"', "‘": "'", "’": "'",
}
TOKEN_RE = re.compile(r"[^\W_]+(?:-[^\W_]+)*", re.UNICODE)


def normalise(text: str) -> str:
    """Apply the rules in order. Each rule is a separate, testable step."""
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(LETTER_TABLE)
    text = ARABIC_DIACRITICS.sub("", text)
    text = text.translate(str.maketrans(PERSIAN_DIGITS, ASCII_DIGITS))
    text = "".join(PUNCTUATION_MAP.get(ch, ch) for ch in text)
    text = re.sub(r"[" + re.escape(ZWNJ) + r"]+", ZWNJ, text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> list[str]:
    """Lowercase tokens: letters (including ZWNJ compounds) joined by hyphens."""
    return [m.group(0).lower() for m in TOKEN_RE.finditer(text)]


def fingerprint(text: str) -> str:
    """Comparison key: tokens only, so spacing and punctuation differences vanish."""
    return " ".join(tokenize(text))


def load_raw() -> pd.DataFrame:
    """Read the raw file unchanged; nothing is dropped, so the first measure is 'raw'."""
    return pd.read_csv(RAW, dtype=str).fillna("")


def rule_demos() -> list[tuple[str, str, str, str]]:
    """One row per rule: before, expected after, and what the code produced."""
    pairs = [
        ("Arabic letter forms", "اين كيفيت بد نيست", "این کیفیت بد نیست"),
        ("Diacritics", "خیلی\u0650 خوب", "خیلی خوب"),
        ("Digits", "سرعت ۳ روزه", "سرعت 3 روزه"),
        ("Punctuation", "سلام، خوبی؟", "سلام, خوبی?"),
        ("ZWNJ spacing", f"می{ZWNJ}{ZWNJ}بینم", f"می{ZWNJ}بینم"),
        ("Whitespace", "  خوب   بود  ", "خوب بود"),
    ]
    return [(name, before, after, normalise(before)) for name, before, after in pairs]


def main() -> None:
    raw = load_raw()
    total = len(raw)
    # First step of cleaning: an empty text has nothing to normalise.
    non_empty = raw[raw["text"].str.strip() != ""].reset_index(drop=True)
    rows = pd.DataFrame({
        "id": non_empty["id"],
        "label": non_empty["label"],
        "raw": non_empty["text"],
        "normalized": non_empty["text"].map(normalise),
    })

    # (1) rules, with a check mark when the code agrees with the expectation
    print("| Rule | Before | After | Matches expected |")
    print("|---|---|---|---|")
    for name, before, expected, got in rule_demos():
        ok = "yes" if got == expected else "no"
        print(f"| {name} | `{before}` | `{got}` | {ok} |")

    # (2) how much changed
    changed = int((rows["raw"] != rows["normalized"]).sum())
    raw_vocab = Counter(t for text in rows["raw"] for t in tokenize(text))
    norm_vocab = Counter(t for text in rows["normalized"] for t in tokenize(text))

    # (3) duplicates: exact duplicates of the raw text, then duplicates that only
    # appear once punctuation, spacing and letter forms are made comparable
    exact_dupes = rows[rows.duplicated(subset=["raw"], keep=False)]
    keys = rows["raw"].map(fingerprint)
    dup_keys = keys[keys.duplicated(keep=False)].unique()
    near_dupes = rows[keys.isin(dup_keys)]
    only_near = near_dupes[~near_dupes["id"].isin(exact_dupes["id"])]

    summary = [
        "# Text normalisation report",
        "",
        "| Measure | Raw | Normalised |",
        "|---|---|---|",
        f"| Rows read | {total} | {len(rows)} |",
        f"| Empty texts dropped | {total - len(rows)} | — |",
        f"| Rows changed by a rule | — | {changed} |",
        f"| Distinct tokens | {len(raw_vocab)} | {len(norm_vocab)} |",
    ]
    if not near_dupes.empty:
        summary.append(
            f"| Rows in duplicate pairs | {len(exact_dupes)} | {len(near_dupes)} |"
        )
        summary.append("")
        for key, group in near_dupes.groupby(keys):
            ids = ", ".join(group["id"])
            summary.append(f"- ids {ids} share the comparison key `{key}`")
        if not only_near.empty:
            summary.append(
                "- of these, ids " + ", ".join(only_near["id"])
                + " were only duplicates after normalisation"
            )

    OUT.mkdir(parents=True, exist_ok=True)
    rows.to_csv(OUT / "normalized.csv", index=False)
    (OUT / "REPORT.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary[2:]))
    print(f"written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
