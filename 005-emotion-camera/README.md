# 005 — Emotion camera

Second course practice: a native, fully offline Android app that watches the camera,
detects faces, and draws an emotion icon with its Persian name below each face. It needs
no server and requests only the camera permission. The detailed Persian guide is in
[README.fa.md](README.fa.md).

| | |
|---|---|
| English document | [presentation.md](en/presentation.md) · [presentation.tex](en/presentation.tex) · [presentation.pdf](en/presentation.pdf) |
| سند فارسی | [presentation.md](fa/presentation.md) · [presentation.tex](fa/presentation.tex) · [presentation.pdf](fa/presentation.pdf) |
| Code | [`MainActivity.java`](app/src/ir/mehtiuo/emotioncamera/MainActivity.java) · [`EmotionClassifier.java`](app/src/ir/mehtiuo/emotioncamera/EmotionClassifier.java) · [`OverlayView.java`](app/src/ir/mehtiuo/emotioncamera/OverlayView.java) · [`Detection.java`](app/src/ir/mehtiuo/emotioncamera/Detection.java) |
| APK | [`output/EmotionCamera-debug.apk`](output/EmotionCamera-debug.apk) |
| Build | [`scripts/build_apk.sh`](scripts/build_apk.sh) |
| Notices | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

## Layout

```
005-emotion-camera/
├── en/                     English document (Markdown + LaTeX + PDF)
├── fa/                     Persian document (Markdown + LaTeX + PDF)
├── app/
│   ├── AndroidManifest.xml only CAMERA permission (no INTERNET)
│   ├── assets/emotion_model.tflite   234 KB TFLite classifier
│   ├── res/                layout, Persian strings, emotion icons
│   └── src/ir/mehtiuo/emotioncamera/
│       ├── MainActivity.java          camera, permission, rotation, FaceDetector
│       ├── EmotionClassifier.java     TFLite preprocessing and inference
│       ├── OverlayView.java           face box + icon and label below the face
│       └── Detection.java
├── tools/convert_model.py  HDF5 -> TFLite conversion (reproducible)
├── tools/make_icons.py     generates the emotion icons and launcher icon
├── scripts/build_apk.sh    command-line APK build (no Android Studio)
├── output/EmotionCamera-debug.apk
└── THIRD_PARTY_NOTICES.md
```

## Install

Copy `output/EmotionCamera-debug.apk` to an Android 7.0+ phone, allow installation from
unknown sources for the file manager, open the app and grant camera access. The APK is
debug-signed and built for arm64-v8a, armeabi-v7a, x86 and x86_64.

## Build it yourself

Without Android Studio or Gradle:

```bash
export JAVA_HOME=/path/to/jdk-17
export ANDROID_SDK=/path/to/android-sdk    # build-tools;34.0.0 + platforms;android-34
cd 005-emotion-camera
scripts/build_apk.sh
```

The script downloads the TensorFlow Lite 2.16.1 AARs from Maven Central on first run,
compiles with `aapt2` and `javac`, dexes with `d8`, aligns with `zipalign`, and signs
with `apksigner`. See the topic document and `README.fa.md` for details and test results.

## Build the document

Both `.tex` files compile with XeLaTeX (Persian needs `xepersian` and Vazirmatn). Locally,
from `en/` or `fa/`:

```bash
xelatex presentation.tex
xelatex presentation.tex   # twice, for references
```

or, without a TeX install, `tectonic presentation.tex` (see the root README for the font
step).
