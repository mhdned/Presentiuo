"""Keep the README topic tables in sync with the topic directories.

Scans the repository root for directories named like ``001-dataset-structure`` and
rewrites the table between the ``<!-- topics:start -->`` and ``<!-- topics:end -->``
markers in every README listed in TARGETS. Topic directories that have no README yet
get a basic one, so a newly pushed folder never sits in the repo without a landing page.

Run from the repository root:

    python scripts/build_readme.py

The --pages-base flag adds a browser-viewable PDF link (GitHub Pages) to each row.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

TOPIC_RE = re.compile(r"^(\d{3})-(.+)$")
START = "<!-- topics:start -->"
END = "<!-- topics:end -->"
TARGETS = ("README.md", "README.fa.md")

LABELS = {
    "en": {
        "topic": "Topic",
        "title": "Title",
        "docs": "English document",
        "docs_alt": "Document ({lang})",
        "pdf": "PDF",
        "code": "Code",
        "none": "—",
        "missing": "— no {lang} document yet —",
        "no_code": "— no code yet —",
        "readme_title": "Topic {num} — {title}",
        "readme_body": (
            "Status: **planned.** The document and the example are not written yet.\n\n"
            "## Layout\n\n"
            "Same shape as [001](../001-dataset-structure/): `src/` for the example, "
            "`en/` and `fa/` for the document, `presentation.md` and `presentation.tex` "
            "in each.\n"
        ),
    },
    "fa": {
        "topic": "موضوع",
        "title": "عنوان",
        "docs": "سند فارسی",
        "docs_alt": "سند ({lang})",
        "pdf": "PDF",
        "code": "کد",
        "none": "—",
        "missing": "— سند {lang} هنوز آماده نیست —",
        "no_code": "— هنوز کدی نیست —",
        "readme_title": "موضوع {num} — {title}",
        "readme_body": (
            "وضعیت: **برنامه‌ریزی‌شده.** سند و نمونه هنوز نوشته نشده‌اند.\n\n"
            "## ساختار\n\n"
            "همان شکل [001](../001-dataset-structure/): `src/` برای نمونه، `en/` و `fa/` "
            "برای سند و در هر کدام `presentation.md` و `presentation.tex`.\n"
        ),
    },
}


def discover_topics(root: Path) -> list[Path]:
    """Return topic directories sorted by their three-digit prefix."""
    topics = [
        path for path in root.iterdir()
        if path.is_dir() and TOPIC_RE.match(path.name) and not path.name.startswith(".")
    ]
    return sorted(topics, key=lambda p: (TOPIC_RE.match(p.name).group(1), p.name))


def readme_files(root: Path) -> list[Path]:
    return [root / name for name in TARGETS if (root / name).exists()]


def lang_of(readme: Path) -> str:
    return "fa" if readme.name.endswith(".fa.md") else "en"


def link(path: Path, root: Path) -> str:
    """Markdown link to a repo-relative path, URL-encoded for GitHub."""
    rel = path.relative_to(root).as_posix()
    return f"[{path.name}]({quote_path(rel)})"


def quote_path(rel: str) -> str:
    return "/".join(_encode(part) for part in rel.split("/"))


def _encode(part: str) -> str:
    from urllib.parse import quote

    return quote(part, safe="-._~")


def pdf_url(pages_base: str, path: Path, root: Path) -> str:
    rel = path.relative_to(root).as_posix()
    return f"{pages_base.rstrip('/')}/{quote_path(rel)}"


def code_files(topic: Path) -> list[Path]:
    """Runnable sources for the Code column: Python in src/, else Java in app/src/."""
    source = topic / "src"
    files = sorted(source.glob("*.py")) if source.is_dir() else []
    if not files:
        android_src = topic / "app" / "src"
        if android_src.is_dir():
            files = sorted(android_src.rglob("*.java"))
    return [f for f in files if f.is_file()]


def row_for(topic: Path, root: Path, lang: str, pages_base: str | None) -> str:
    num, slug = TOPIC_RE.match(topic.name).groups()
    strings = LABELS[lang]
    cells = [num, slug.replace("-", " ")]

    for doc_lang in ("en", "fa"):
        base = topic / doc_lang
        parts = []
        for name in ("presentation.md", "presentation.tex", "presentation.pdf"):
            file = base / name
            if file.exists():
                parts.append(link(file, root))
        # an empty-looking cell can be mistaken for the next column, so say which side it is
        if not parts:
            parts.append(strings["missing"].format(lang=doc_lang))
        cells.append(" · ".join(parts))

    code = " · ".join(link(f, root) for f in code_files(topic))
    # always an explicit label: a blank Code cell shifts the row when rendered
    cells.append(code or strings["no_code"])

    if pages_base:
        links = []
        for doc_lang in ("en", "fa"):
            pdf = topic / doc_lang / "presentation.pdf"
            if pdf.exists():
                links.append(f"[{doc_lang}]({pdf_url(pages_base, pdf, root)})")
        cells.append(" · ".join(links) if links else strings["none"])

    return "| " + " | ".join(cells) + " |"


def table_for(root: Path, topics: list[Path], lang: str, pages_base: str | None) -> str:
    strings = LABELS[lang]
    # full names in the header: "en"/"fa" reads like a format, not a column
    header = [strings["topic"], strings["title"], "English (en)", "فارسی (fa)", strings["code"]]
    if pages_base:
        header.append(strings["pdf"])
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += [row_for(topic, root, lang, pages_base) for topic in topics]
    return "\n".join(lines)


def check_table(table: str, lang: str) -> list[str]:
    """Verify column count and that each language column links only to its own folder."""
    strings = LABELS[lang]
    lines = table.splitlines()
    header = [c.strip() for c in lines[0].strip("|").split("|")]
    problems: list[str] = []
    en_col = header.index("English (en)")
    fa_col = header.index("فارسی (fa)")
    for line in lines[2:]:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != len(header):
            problems.append(f"{cells[0]}: {len(cells)} cells, expected {len(header)}")
            continue
        for col, folder, label in ((en_col, "/en/", "English"), (fa_col, "/fa/", "فارسی")):
            cell = cells[col]
            if strings["none"] in cell:
                continue
            links = re.findall(r"\]\(([^)]+)\)", cell)
            wrong = [link for link in links if folder not in link]
            if wrong:
                problems.append(f"{cells[0]}: {label} column links outside {folder}: {wrong[0]}")
    return problems


def update_readme(readme: Path, root: Path, topics: list[Path], pages_base: str | None) -> str:
    """Return "changed", "unchanged" or "error" (human-readable status)."""
    text = readme.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"skip {readme.name}: missing {START} / {END} markers", file=sys.stderr)
        return "error"
    lang = lang_of(readme)
    table = table_for(root, topics, lang, pages_base)
    problems = check_table(table, lang)
    if problems:
        for problem in problems:
            print(f"{readme.name}: {problem}", file=sys.stderr)
        return "error"
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    updated = pattern.sub(f"{START}\n{table}\n{END}", text)
    if updated == text:
        return "unchanged"
    readme.write_text(updated, encoding="utf-8")
    return "changed"


def ensure_topic_readme(topic: Path, root: Path) -> bool:
    readme = topic / "README.md"
    if readme.exists():
        return False
    num, slug = TOPIC_RE.match(topic.name).groups()
    title = slug.replace("-", " ").capitalize()
    body = LABELS["en"]["readme_body"]
    readme.write_text(
        f"# {LABELS['en']['readme_title'].format(num=num, title=title)}\n\n{body}",
        encoding="utf-8",
    )
    print(f"created {readme.relative_to(root)}")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument(
        "--pages-base",
        default=os.environ.get("PAGES_BASE", ""),
        help="GitHub Pages base URL, e.g. https://mhdned.github.io/Presentiuo",
    )
    parser.add_argument(
        "--with-pdf",
        action="store_true",
        default=bool(os.environ.get("PAGES_BASE")),
        help="add the PDF column (default: when --pages-base is given)",
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()
    topics = discover_topics(root)
    if not topics:
        print("no topic directories found", file=sys.stderr)
        return 1

    pages_base = (args.pages_base or None) if args.with_pdf else None
    failed = False
    for topic in topics:
        ensure_topic_readme(topic, root)
    for readme in readme_files(root):
        status = update_readme(readme, root, topics, pages_base)
        print(f"{readme.name}: {status}")
        failed = failed or status == "error"

    print(f"{len(topics)} topic(s): {', '.join(t.name for t in topics)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
