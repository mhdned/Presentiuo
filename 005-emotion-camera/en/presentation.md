# On-Device Facial Emotion Recognition on Android, Fully Offline

## 1. Introduction

The task is a phone camera app that recognises the feeling on a person's face and shows
an icon under that face. It must be a native Android app that works without internet
access and without a server: no frames leave the phone, no API key, no cloud model.

The result is a small Java application (package `ir.mehtiuo.emotioncamera`) that opens
the front camera, finds faces, classifies each face into one of seven emotions, and
draws a coloured box plus a pill under the face containing an icon and the Persian name
of the emotion: خوشحال (happy), غمگین (sad), عصبانی (angry), ترسیده (fear),
شگفت‌زده (surprise), منزجر (disgust), خنثی (neutral). The APK requests only the camera
permission; the manifest contains no `INTERNET` permission at all.

## 2. Architecture

The app uses only the Android framework and TensorFlow Lite, without AndroidX or an
image-processing library. Frames are analysed three to four times per second, and the
result for each tracked face is smoothed over time so labels do not flicker.

| Stage | Component | Detail |
|---|---|---|
| Preview | `Camera` + `SurfaceView` | portrait, preview size ≤ 1280×720 |
| Frame input | `onPreviewFrame` | NV21 luminance (Y) plane only |
| Orient | rotation loop | rotate to portrait and mirror the selfie view |
| Face detect | `android.media.FaceDetector` | up to 5 frontal faces |
| Crop | eye midpoint and distance | box ≈ 2.3d × 2.8d around the eyes |
| Classify | TFLite `Interpreter` | 64×64 gray, `(p/127.5) − 1` |
| Smooth | exponential moving average | blend 0.55 old / 0.45 new probabilities |
| Overlay | custom `View` | box + icon and label below the face |

### Why these choices

- **Luminance only.** The emotion model was trained on grayscale faces, so the Y plane
  is enough. Rotating it directly avoids converting NV21 to RGB and cuts work per frame.
- **Built-in face detector.** `FaceDetector` needs no extra model and is good for
  frontal, well-lit faces. Using a separate neural face detector would add size and
  post-processing for limited benefit in a single-face camera use.
- **A small TFLite model.** The classified network is mini_XCEPTION with about 58,000
  parameters. The exported model is 239,528 bytes, so it is bundled in the APK assets
  and loaded once at startup.
- **No internet permission.** Offline operation is enforced by the manifest rather than
  promised in the UI. The only permission requested at runtime is `CAMERA`.

## 3. Model and evaluation

We evaluated several publicly available FER2013 models on the 7,178-image FER2013 test
set with Python before choosing one. The selected model is the converted
`fer2013_mini_XCEPTION.102-0.66.hdf5` from `oarriaga/face_classification` (MIT): it
reached 65.4% overall accuracy, ahead of the other candidates we tested, with a fraction
of their size. Conversion to TFLite is reproducible (`tools/convert_model.py`) and
produces identical bytes on each run.

Output order and per-class accuracy on the test set:

| Index | Emotion | Persian label | Accuracy |
|---|---|---|---|
| 0 | angry | عصبانی | 62% |
| 1 | disgust | منزجر | 48% |
| 2 | fear | ترسیده | 39% |
| 3 | happy | خوشحال | 86% |
| 4 | sad | غمگین | 52% |
| 5 | surprise | شگفت‌زده | 77% |
| 6 | neutral | خنثی | 65% |

The model ends in a softmax layer, so its output is already a probability vector; the
Java code only guards against numerical drift. Crops are rescaled to 64×64 and
normalised with `(gray − 127.5) / 127.5` to match the training preprocessing.

## 4. Building and verifying without Android Studio

The APK is built on the command line without Gradle. `scripts/build_apk.sh` compiles
resources with `aapt2`, Java with `javac` against `android-34`, converts classes with
`d8`, packages `classes.dex`, the TensorFlow Lite 2.16.1 native libraries for four ABIs
and the model asset, aligns with `zipalign`, and signs with `apksigner`. The resulting
debug APK is about 6.4 MB (minimum Android 7.0, API 24).

Verification performed on a headless Android 11 (API 30) emulator:

- First launch shows the system camera permission dialog; denying it displays a Persian
  explanation panel and a button that re-requests or opens app settings.
- Granting permission opens the front camera and shows the live preview and UI.
- A temporary self-test (not included in the final app) ran four real FER2013 faces
  through the same `FaceDetector` and TFLite path: all four were classified correctly
  (happy, angry, sad, surprise) with probabilities 0.99–1.00, and boxes, icons and
  Persian labels were drawn below each face.
- The orientation/mirroring transform was checked against the emulator preview, and the
  APK was checked for a valid signature and for having `CAMERA` as its only permission.

## 5. Limitations and privacy

The model is about two-thirds accurate on FER2013, with weaker classes (fear, disgust).
Lighting, head pose, glasses, masks and small faces reduce detection and classification
quality. The displayed label is an estimate of an expression, not a measurement of the
person's inner emotional state. The app processes images on-device and has no network
permission, which is a genuine privacy advantage; nevertheless it should not be used for
sensitive decisions, medical claims or surveillance.

## 6. Conclusion

A native, fully offline emotion camera is achievable with a small stack: Android's
camera preview and face detector, a 234 KB TensorFlow Lite classifier, and a custom
overlay. The engineering effort that matters is in the boundaries: aligning the analysis
frame with the mirrored preview, cropping faces consistently with the training data,
smoothing noisy frame-level predictions, and keeping network access out of the manifest.
The project builds with command-line tools alone and its APK is ready to install.

## References

- Arriaga, O., Valdenegro-Toro, M., Plöger, P. Real-time Convolutional Neural Networks
  for Emotion and Gender Classification. arXiv:1710.07557, 2017.
- Goodfellow, I. et al. Challenges in Representation Learning: A report on three machine
  learning contests (FER2013). ICML Workshop, 2013.
- oarriaga/face_classification, https://github.com/oarriaga/face_classification
- TensorFlow Lite for Android, https://www.tensorflow.org/lite/android
- Android `FaceDetector`, https://developer.android.com/reference/android/media/FaceDetector
