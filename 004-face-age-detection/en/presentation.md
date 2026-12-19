# Face Detection and Age-Range Estimation in a Local Web App

## 1. Introduction

Given an uploaded photo, a program should find every person and show an age range for
each face. This practice builds that program as a small Flask web application that runs
on a local machine, accepts one or more images in the browser, and annotates each photo
with a box around every face and the predicted age bucket and confidence.

Everything is processed locally. After a one-time download of four model files, the app
needs no internet connection and no external server. The interface is Persian and
right-to-left, and all feedback (missing models, unsupported format, empty file, no
face found) is shown in the page instead of failing silently.

## 2. Pipeline

The application chains two Caffe models through OpenCV's DNN module, with a thin Flask
layer for upload and rendering.

| Stage | Tool | Detail |
|---|---|---|
| Upload | Flask route `/` | multiple files, 20 MB per request |
| Decode | `cv2.imdecode` | accepts jpg, jpeg, png, bmp, webp |
| Face detection | ResNet-10 SSD | 300×300 input, confidence ≥ 0.5 |
| Face crop | numpy slicing | 15% margin on each side |
| Age prediction | 8-class CNN | 227×227 input, mean-subtracted |
| Output | `cv2.rectangle` + text | box, age range, confidence |
| Page | Jinja2 + CSS | Persian RTL review of all results |

The face detector is a single-shot detector (`res10_300x300_ssd_iter_140000`) that
outputs boxes and confidences in one pass. Each surviving box is expanded by 15% so the
age network sees the whole face, not just its inner part. The age network then returns
eight probabilities over fixed age ranges:

`(0-2)`, `(4-6)`, `(8-12)`, `(15-20)`, `(25-32)`, `(38-43)`, `(48-53)`, `(60-100)`

The predicted range is the argmax class, not a continuous age. This matters when reading
the result: the model expresses a bucket, and its confidence belongs to that bucket.

## 3. Implementation notes

### 3.1 Two Caffe models, one module

All inference lives in `src/face_age.py`. Models are loaded once and cached:

```python
@lru_cache(maxsize=1)
def _load_nets():
    face_net = cv2.dnn.readNetFromCaffe(str(FACE_PROTOTXT), str(FACE_MODEL))
    age_net = cv2.dnn.readNetFromCaffe(str(AGE_PROTOTXT), str(AGE_MODEL))
    return face_net, age_net
```

`analyze_image` builds a 300×300 blob for the detector, keeps boxes above the threshold,
and forwards each cropped face through the age network after subtracting the mean values
the age model expects. Results are sorted left to right so the numbered list in the page
matches the photo. `annotate_image` returns a copy with boxes and labels; the original
decoded image is never modified.

### 3.2 Models are downloaded, not committed

The four model files total about 55 MB, too large for a source repository. A script
(`scripts/download_models.py`) downloads them into `models/`, verifies a minimum file
size, retries alternative URLs, and prints manual instructions if all fail. The topic
keeps only `models/.gitkeep` in Git.

### 3.3 Web layer and offline constraint

`src/app.py` validates extensions, rejects empty or unreadable files, and stores each
annotated output in `static/results/`. The Flask app is configured with explicit template
and static folders at the topic root, so the Python code can live under `src/` like the
other topics. The only runtime requirements are `flask`, `numpy`, and
`opencv-python>=4.10,<5`; the upper bound matters because OpenCV 5 removed the Caffe
model readers that both networks use.

## 4. Verification

The app was started on `http://127.0.0.1:5000` and checked through the browser flow:

- A sample single-face photo was detected and labelled with age range `(25-32)` at 70%
  confidence; boxes, labels, and the per-face list rendered correctly in RTL.
- A two-face photo produced two boxes and two list entries.
- Empty files, wrong extensions, corrupt images, and photos with no face produced clear
  Persian messages instead of a server error.
- With the models already downloaded, the request path has no network dependency.

## 5. Limitations and responsible use

Age estimation here is an approximation. Accuracy drops with poor lighting, head rotation,
small faces, glasses or masks, and on children. The public datasets behind the models can
introduce systematic errors across demographic groups. The output should be shown as an
estimated range and should not be used for identity checks, surveillance, or any decision
about a person. This is a course exercise built to illustrate an offline inference
pipeline, not a production or sensitive-use system.

## 6. Conclusion

The project keeps the pipeline readable in two Python modules: download and pin the
models once, detect faces with a small SSD network, crop each face with a margin,
classify it into one of eight age buckets, and render the annotated image in a local
Flask page. The important engineering choices are visible in the code: fixed model
configuration, explicit file validation, local-only serving, and an OpenCV version pin
that protects the model readers.

## References

- OpenCV DNN module documentation, https://docs.opencv.org/4.x/d6/d0f/group__dnn.html
- Liu, W. et al. SSD: Single Shot MultiBox Detector. ECCV 2016.
- Levi, G., Hassner, T. Age and Gender Classification Using Convolutional Neural Networks.
  CVPR Workshops 2015.
- Sample age model files: https://github.com/smahesh29/Gender-and-Age-Detection
