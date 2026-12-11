"""Print the accuracy of cnn_v1.keras on the CNRPark-EXT test split.

Usage:  python evaluate.py            (all 31,825 test images)
        python evaluate.py 2000       (a random 2,000 of them, faster)
"""

import random
import sys

import numpy as np
import tensorflow as tf
from tensorflow import keras

LABELS = ["empty", "taken"]
MODEL = keras.models.load_model("cnn_v1.keras")   # the CNRPark model, not the tabletop one

DATA = "/Users/yubraj/Downloads/CNR-EXT-Patches-150x150/"


def load(path):
    """Read one image file with the SAME preprocessing as predict_crop."""
    img = tf.image.decode_jpeg(tf.io.read_file(path), channels=3)
    return tf.image.resize(tf.cast(img, tf.float32), (64, 64)) / 255.0


# Each line of test.txt is "<image path> <label>", label 0 = empty, 1 = taken
with open(DATA + "LABELS/test.txt") as f:
    rows = [line.split() for line in f if line.strip()]
if len(sys.argv) > 1:
    rows = random.Random(0).sample(rows, int(sys.argv[1]))  # fixed seed: same sample every run

paths = [DATA + "PATCHES/" + p for p, _ in rows]
truth = np.array([int(label) for _, label in rows])

images = tf.data.Dataset.from_tensor_slices(paths).map(load).batch(256)
pred = np.argmax(MODEL.predict(images, verbose=1), axis=1)

print(f"\nAccuracy: {np.mean(pred == truth):.2%} on {len(truth)} test images\n")
print("Confusion matrix (rows = truth, columns = predicted):")
print(f"{'':>8}{LABELS[0]:>8}{LABELS[1]:>8}")
for t in range(2):
    print(f"{LABELS[t]:>8}" + "".join(f"{np.sum((truth == t) & (pred == p)):>8}" for p in range(2)))
