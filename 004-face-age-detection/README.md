# 004 — Face age detection

First course practice: a local Flask web application that accepts uploaded photos,
detects every face, and labels each one with an estimated age range and confidence.
The full Persian user guide is in [README.fa.md](README.fa.md).

| | |
|---|---|
| English document | [presentation.md](en/presentation.md) · [presentation.tex](en/presentation.tex) · [presentation.pdf](en/presentation.pdf) |
| سند فارسی | [presentation.md](fa/presentation.md) · [presentation.tex](fa/presentation.tex) · [presentation.pdf](fa/presentation.pdf) |
| Code | [`src/app.py`](src/app.py) · [`src/face_age.py`](src/face_age.py) |
| Models | [`scripts/download_models.py`](scripts/download_models.py) |
| Persian guide | [README.fa.md](README.fa.md) |

## Layout

```
004-face-age-detection/
├── en/                     English document (Markdown + LaTeX + PDF)
├── fa/                     Persian document (Markdown + LaTeX + PDF)
├── src/app.py              Flask routes, upload validation, rendered results
├── src/face_age.py         face detector + age classifier + annotation
├── scripts/download_models.py
├── templates/index.html    Persian RTL page
├── static/style.css
├── models/                 downloaded models (kept out of Git)
└── static/results/         annotated outputs (kept out of Git)
```

## Run it

```bash
cd 004-face-age-detection

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt -i https://mirror-pypi.runflare.com/simple
python scripts/download_models.py
python src/app.py
```

Then open <http://127.0.0.1:5000>. The model download is a one-time step of about 55 MB;
afterwards everything runs locally with no network access. `requirements.txt` pins
`opencv-python>=4.10,<5` because OpenCV 5 removed the Caffe model readers used by both
networks.

## Build the document

Both `.tex` files compile with XeLaTeX (Persian needs `xepersian` and Vazirmatn). Locally,
from `en/` or `fa/`:

```bash
xelatex presentation.tex
xelatex presentation.tex   # twice, for references
```

or, without a TeX install, `tectonic presentation.tex` (see the root README for the font
step).
