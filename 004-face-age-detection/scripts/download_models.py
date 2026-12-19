#!/usr/bin/env python3
"""Download the four OpenCV model files required by the age detector."""

from __future__ import annotations

import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"

USER_AGENT = "Mozilla/5.0 (face-age-homework model downloader)"

# name -> (minimum valid size in bytes, candidate URLs)
MODELS = {
    "deploy.prototxt": (
        10_000,
        [
            "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/dnn/face_detector/deploy.prototxt",
        ],
    ),
    "res10_300x300_ssd_iter_140000.caffemodel": (
        10_000_000,
        [
            "https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel",
        ],
    ),
    "age_deploy.prototxt": (
        1_000,
        [
            "https://raw.githubusercontent.com/smahesh29/Gender-and-Age-Detection/master/age_deploy.prototxt",
        ],
    ),
    "age_net.caffemodel": (
        40_000_000,
        [
            "https://raw.githubusercontent.com/smahesh29/Gender-and-Age-Detection/master/age_net.caffemodel",
        ],
    ),
}


def _looks_valid(path: Path, minimum_size: int) -> bool:
    return path.is_file() and path.stat().st_size >= minimum_size


def _download(url: str, destination: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=90) as response:
        total = response.headers.get("Content-Length")
        total_text = f"{int(total) / 1_048_576:.1f} MB" if total else "نامشخص"
        print(f"  دریافت از {url} (حجم: {total_text})")
        with destination.open("wb") as handle:
            while True:
                chunk = response.read(1024 * 64)
                if not chunk:
                    break
                handle.write(chunk)


def main() -> int:
    MODELS_DIR.mkdir(exist_ok=True)
    force = "--force" in sys.argv
    failed = []

    for name, (minimum_size, urls) in MODELS.items():
        destination = MODELS_DIR / name
        if not force and _looks_valid(destination, minimum_size):
            print(f"✓ {name} از قبل موجود است.")
            continue

        print(f"→ دانلود {name}")
        ok = False
        for url in urls:
            temp_path = destination.with_suffix(destination.suffix + ".part")
            try:
                _download(url, temp_path)
                if not _looks_valid(temp_path, minimum_size):
                    raise ValueError("فایل دانلودشده کوچک‌تر از حد انتظار است.")
                temp_path.replace(destination)
                print(f"  ✓ ذخیره شد: {destination}")
                ok = True
                break
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                print(f"  ✗ ناموفق ({url}): {exc}")
                temp_path.unlink(missing_ok=True)

        if not ok:
            failed.append(name)

    if failed:
        print("\nدانلود این فایل‌ها ناموفق بود:", ", ".join(failed))
        print("می‌توانید آن‌ها را دستی دانلود و در پوشه‌ی models/ قرار دهید:")
        for name in failed:
            print(f"  - {name}")
            for url in MODELS[name][1]:
                print(f"      {url}")
        return 1

    print("\nهمه‌ی مدل‌ها آماده‌اند.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
