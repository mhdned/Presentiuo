"""Local Flask web app: upload photos and get detected faces with age ranges."""

from __future__ import annotations

import uuid
from pathlib import Path

import cv2
import numpy as np
from flask import Flask, render_template, request

from face_age import (
    BASE_DIR,
    analyze_image,
    annotate_image,
    missing_models,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
RESULT_DIR = ROOT_DIR / "static" / "results"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

app = Flask(
    __name__,
    template_folder=str(ROOT_DIR / "templates"),
    static_folder=str(ROOT_DIR / "static"),
)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB per request


def _clear_previous_results() -> None:
    for path in RESULT_DIR.glob("*.jpg"):
        path.unlink(missing_ok=True)


def _extension(filename: str) -> str:
    return Path(filename).suffix.lower()


@app.route("/", methods=["GET", "POST"])
def index():
    results = []
    error = None

    if request.method == "POST":
        files = [f for f in request.files.getlist("images") if f and f.filename]
        if not files:
            error = "هیچ فایلی انتخاب نشده است. حداقل یک عکس انتخاب کنید."
        else:
            missing = missing_models()
            if missing:
                error = (
                    "فایل‌های مدل موجود نیستند: "
                    + "، ".join(missing)
                    + ". ابتدا دستور `python scripts/download_models.py` را اجرا کنید."
                )
            else:
                _clear_previous_results()
                for upload in files:
                    original_name = Path(upload.filename).name
                    if _extension(original_name) not in ALLOWED_EXTENSIONS:
                        results.append(
                            {
                                "name": original_name,
                                "error": "فرمت فایل پشتیبانی نمی‌شود (jpg, jpeg, png, bmp, webp).",
                            }
                        )
                        continue

                    raw = upload.read()
                    if not raw:
                        results.append(
                            {
                                "name": original_name,
                                "error": "فایل خالی است.",
                            }
                        )
                        continue

                    image = cv2.imdecode(
                        np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR
                    )
                    if image is None:
                        results.append(
                            {
                                "name": original_name,
                                "error": "تصویر قابل خواندن نیست یا فایل خراب است.",
                            }
                        )
                        continue

                    try:
                        faces = analyze_image(image)
                    except Exception as exc:  # keep the page usable if inference fails
                        results.append(
                            {
                                "name": original_name,
                                "error": f"خطا در پردازش تصویر: {exc}",
                            }
                        )
                        continue

                    annotated = annotate_image(image, faces)
                    output_name = f"{uuid.uuid4().hex}.jpg"
                    cv2.imwrite(str(RESULT_DIR / output_name), annotated)

                    results.append(
                        {
                            "name": original_name,
                            "url": f"/static/results/{output_name}",
                            "face_count": len(faces),
                            "faces": [
                                {
                                    "age_range": face.age_range,
                                    "confidence": round(face.confidence * 100),
                                }
                                for face in faces
                            ],
                        }
                    )

    return render_template("index.html", results=results, error=error)


@app.errorhandler(413)
def too_large(_error):
    return (
        render_template(
            "index.html",
            results=[],
            error="حجم فایل‌ها بیش از حد مجاز است (حداکثر ۲۰ مگابایت).",
        ),
        413,
    )


if __name__ == "__main__":
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    missing = missing_models()
    if missing:
        print("مدل‌های زیر پیدا نشدند:", ", ".join(missing))
        print("ابتدا این دستور را اجرا کنید: python scripts/download_models.py")
        raise SystemExit(1)

    print("برنامه روی http://127.0.0.1:5000 در حال اجراست. برای توقف Ctrl+C بزنید.")
    app.run(host="127.0.0.1", port=5000, debug=False)
