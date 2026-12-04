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
        "docs": "Document",
        "docs_alt": "Document ({lang})",
        "pdf": "PDF",
        "code": "Code",
        "none": "—",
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
        "docs": "سند",
        "docs_alt": "سند ({lang})",
        "pdf": "PDF",
        "code": "کد",
        "none": "—",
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
        cells.append(" · ".join(parts) if parts else strings["none"])

    source = topic / "src"
    code = " · ".join(
        link(f, root) for f in sorted(source.glob("*.py")) if f.is_file()
    ) if source.is_dir() else ""
    cells.append(code or strings["none"])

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
    header = [strings["topic"], "en", "fa", strings["code"]]
    if pages_base:
        header.append(strings["pdf"])
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += [row_for(topic, root, lang, pages_base) for topic in topics]
    return "\n".join(lines)


def update_readme(readme: Path, root: Path, topics: list[Path], pages_base: str | None) -> bool:
    text = readme.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"skip {readme.name}: missing {START} / {END} markers")
        return False
    lang = lang_of(readme)
    table = table_for(root, topics, lang, pages_base)
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    updated = pattern.sub(f"{START}\n{table}\n{END}", text)
    if updated == text:
        return False
    readme.write_text(updated, encoding="utf-8")
    return True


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
    for topic in topics:
        ensure_topic_readme(topic, root)
    for readme in readme_files(root):
        changed = update_readme(readme, root, topics, pages_base)
        print(f"{readme.name}: {'updated' if changed else 'unchanged'}")

    print(f"{len(topics)} topic(s): {', '.join(t.name for t in topics)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
