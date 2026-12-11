"""Fine-tune cnn_v1.keras on our own tabletop photos.

Usage:  python finetune.py
Reads tabletop/labels.csv, cuts every photo into its 10 spots (spots.py),
trains starting from cnn_v1.keras and saves cnn_tabletop.keras.
The last 2 photos in labels.csv are held out to test on, never trained on.

labels.csv format, one photo per line, listing the TAKEN spots:
    photo,taken
    photo_01.jpg,A3 A4 A5
    photo_02.jpg,              <- nothing taken
"""

import csv

import numpy as np
import tensorflow as tf
from PIL import Image
from tensorflow import keras

from spots import SPOTS, crop_spots

DIR = "tabletop/"
TEST_PHOTOS = 2
EPOCHS = 15


def load_crops(rows):
    """Turn labelled photos into (64x64 crops, labels) with 0 = empty, 1 = taken."""
    x, y = [], []
    for photo, taken in rows:
        taken = set(taken.upper().split())
        bad = taken - set(SPOTS)
        if bad:
            raise ValueError(f"{photo}: unknown spots {bad}")
        for name, crop in crop_spots(Image.open(DIR + photo).convert("RGB")).items():
            x.append(tf.image.resize(crop, (64, 64)) / 255.0)   # SAME preprocessing as main.py
            y.append(int(name in taken))
    return np.stack(x), np.array(y)


def augment(img, label):
    """Random flips, lighting and a small shift, so 100 crops act like thousands."""
    img = tf.image.random_flip_left_right(img)
    img = tf.image.random_flip_up_down(img)
    img = tf.image.random_brightness(img, 0.15)
    img = tf.image.random_contrast(img, 0.8, 1.2)
    img = tf.image.resize_with_crop_or_pad(img, 72, 72)          # pad, then crop back:
    img = tf.image.random_crop(img, (64, 64, 3))                 # = shift by up to 4 px
    return tf.clip_by_value(img, 0.0, 1.0), label


def report(model, x, y, title):
    pred = np.argmax(model.predict(x, verbose=0), axis=1)
    print(f"{title}: {np.mean(pred == y):.0%} correct "
          f"(taken spots found: {np.sum((pred == 1) & (y == 1))} of {np.sum(y == 1)}, "
          f"empty spots called taken: {np.sum((pred == 1) & (y == 0))})")


with open(DIR + "labels.csv") as f:
    rows = [(r["photo"].strip(), r["taken"] or "") for r in csv.DictReader(f) if r["photo"].strip()]
if len(rows) > TEST_PHOTOS:
    train_rows, test_rows = rows[:-TEST_PHOTOS], rows[-TEST_PHOTOS:]
else:
    print(f"Only {len(rows)} photo(s): no held-out test, scores below are on training data.\n")
    train_rows, test_rows = rows, rows

x_train, y_train = load_crops(train_rows)
x_test, y_test = load_crops(test_rows)
print(f"{len(train_rows)} training photos -> {len(y_train)} crops ({y_train.sum()} taken), "
      f"{len(test_rows)} test photos -> {len(y_test)} crops\n")

model = keras.models.load_model("cnn_v1.keras")
report(model, x_test, y_test, "Before fine-tuning")

# There are usually more empty spots than taken ones; weight them evenly.
counts = np.bincount(y_train, minlength=2)
class_weight = {c: len(y_train) / (2 * max(counts[c], 1)) for c in range(2)}

train = (tf.data.Dataset.from_tensor_slices((x_train, y_train))
         .shuffle(len(y_train)).repeat(20).map(augment).batch(32))
model.compile(optimizer=keras.optimizers.Adam(1e-4),            # small steps: adjust, don't forget
              loss="sparse_categorical_crossentropy", metrics=["accuracy"])
model.fit(train, epochs=EPOCHS, class_weight=class_weight, verbose=2)

report(model, x_test, y_test, "\nAfter fine-tuning")
model.save("cnn_tabletop.keras")
print("Saved cnn_tabletop.keras")
