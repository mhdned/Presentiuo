# Third-party notices

This project bundles the following third-party components:

1. **TensorFlow Lite 2.16.1** (`libtensorflowlite_jni.so` and Java runtime classes)
   - Copyright The TensorFlow Authors
   - License: Apache License 2.0 — https://www.apache.org/licenses/LICENSE-2.0
   - Source: https://github.com/tensorflow/tensorflow
   - The native libraries are extracted from the official Maven Central AARs
     `org.tensorflow:tensorflow-lite:2.16.1` and
     `org.tensorflow:tensorflow-lite-api:2.16.1` during the APK build.

2. **mini_XCEPTION facial emotion model weights** (`app/assets/emotion_model.tflite`)
   - Derived from `fer2013_mini_XCEPTION.102-0.66.hdf5` in
     https://github.com/oarriaga/face_classification
   - Copyright Octavio Arriaga
   - License: MIT — https://github.com/oarriaga/face_classification/blob/master/LICENSE
   - Converted to TensorFlow Lite by `tools/convert_model.py`.

3. **Icons** (`app/res/drawable-nodpi/emotion_*.png`, `app/res/mipmap-*/ic_launcher.png`)
   - Generated for this project by `tools/make_icons.py` (original artwork, no external assets).

The FER2013 test set was used only to evaluate the model during development and is not
included in the app or repository.
