#!/usr/bin/env python3
"""Convert the mini_XCEPTION FER2013 emotion model (HDF5) to TFLite.

The resulting file is committed at app/assets/emotion_model.tflite, so you only
need to run this script if you want to reproduce the conversion.

Model: fer2013_mini_XCEPTION.102-0.66.hdf5
Source: https://github.com/oarriaga/face_classification (MIT License)
Input : 1 x 64 x 64 x 1 grayscale, normalized as (pixel / 127.5) - 1
Output: 1 x 7 probabilities, order:
        angry, disgust, fear, happy, sad, surprise, neutral

Tested with Python 3.11 + tensorflow-cpu==2.15.1 + h5py.
TensorFlow 2.15 (Keras 2) is required to load the legacy HDF5 architecture.
"""
import hashlib
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app", "assets", "emotion_model.tflite")
CACHE_DIR = os.path.join(ROOT, "build")
HDF5 = os.path.join(CACHE_DIR, "fer2013_mini_XCEPTION.102-0.66.hdf5")
URL = ("https://raw.githubusercontent.com/oarriaga/face_classification/master/"
       "trained_models/emotion_models/fer2013_mini_XCEPTION.102-0.66.hdf5")


def download():
    os.makedirs(CACHE_DIR, exist_ok=True)
    if os.path.isfile(HDF5) and os.path.getsize(HDF5) > 500_000:
        return
    print("Downloading model weights ...")
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(HDF5, "wb") as f:
        f.write(r.read())
    print("Saved", HDF5, os.path.getsize(HDF5), "bytes")


def main():
    download()
    import tensorflow as tf

    model = tf.keras.models.load_model(HDF5, compile=False)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    tflite_model = converter.convert()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(tflite_model)
    digest = hashlib.sha256(tflite_model).hexdigest()
    print("Wrote", OUT)
    print("Size  ", len(tflite_model), "bytes")
    print("SHA256", digest)

    interpreter = tf.lite.Interpreter(model_content=tflite_model)
    interpreter.allocate_tensors()
    print("Input ", interpreter.get_input_details()[0]["shape"])
    print("Output", interpreter.get_output_details()[0]["shape"])


if __name__ == "__main__":
    sys.exit(main())
