"""Watch the tabletop lot and write which spots are free for the MCP server.

Usage:  python main.py               (live: tripod camera, every 5 seconds)
        python main.py photo.jpg     (scan one saved photo once, for testing)
"""

import json
import os
import sys
import time
from datetime import datetime

import cv2
import numpy as np
import tensorflow as tf
from PIL import Image, ImageDraw, ImageFont
from tensorflow import keras

from spots import SPOTS, crop_spots

MODEL = keras.models.load_model("cnn_tabletop.keras")    # cnn_v1 fine-tuned on our table
LABELS = ["empty", "taken"]
CAMERA = 1                                               # the tripod camera (0 is the laptop webcam)
STATUS_FILE = "mcp/status.json"                          # Bibek's MCP server reads this
VIEW_FILE = "lot_view.jpg"                               # the board with every spot labelled


def predict_crop(rgb):
    """rgb: one spot crop as a numpy array (height, width, 3), colors in RGB order.
    Returns ("empty" or "taken", confidence)."""
    img = tf.image.resize(rgb, (64, 64)) / 255.0      # SAME preprocessing as training
    probs = MODEL.predict(img[None, ...], verbose=0)[0]   # [None] = batch of 1 image
    i = int(np.argmax(probs))
    return LABELS[i], float(probs[i])


def scan_lot(image):
    """Cut the board photo into spots, predict each one, build the status dict."""
    lots = {}
    for spot, crop in crop_spots(image).items():      # A1 ... B5
        label, conf = predict_crop(crop)
        lots.setdefault(spot[0], {})[spot] = label     # lot = first letter
        print(f"{spot}: {label} ({conf:.0%})")
    return {"updated": datetime.now().isoformat(timespec="seconds"), "lots": lots}


def save_view(image, status):
    """Draw each spot's box and name on the photo: green = empty, red = taken."""
    image = image.copy()
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=48)
    for spot, box in SPOTS.items():
        state = status["lots"][spot[0]][spot]
        color = (0, 170, 0) if state == "empty" else (220, 0, 0)
        draw.rectangle(box, outline=color, width=8)
        draw.text((box[0] + 15, box[1] + 10), f"{spot} {state}", fill=color, font=font)
    draw.text((30, 1020), f"updated {status['updated']}", fill=(255, 255, 255), font=font)
    image.save(VIEW_FILE)


def write_status(status):
    """Write to a temp file, then swap it in, so the server never reads half a file."""
    with open(STATUS_FILE + ".tmp", "w") as f:
        json.dump(status, f, indent=2)
    os.replace(STATUS_FILE + ".tmp", STATUS_FILE)
    free = {lot: list(s.values()).count("empty") for lot, s in status["lots"].items()}
    print("free spots:", free, "-> written", STATUS_FILE, "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1:                              # test on a saved photo
        image = Image.open(sys.argv[1]).convert("RGB")
        status = scan_lot(image)
        write_status(status)
        save_view(image, status)
        sys.exit()

    cam = cv2.VideoCapture(CAMERA)
    time.sleep(2)                                      # wait for the camera to wake up
    while True:                                        # keep scanning the live camera
        for _ in range(5):                             # skip old buffered frames
            cam.grab()
        ok, frame = cam.read()
        if not ok or frame.shape[:2] != (1080, 1920):
            print("Bad camera frame (spots.py needs 1920x1080), retrying")
        else:
            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))   # OpenCV gives BGR
            status = scan_lot(image)
            write_status(status)
            save_view(image, status)
        time.sleep(5)                                  # every 5 seconds (your slide)
