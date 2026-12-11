"""Take tabletop photos for training.

Usage:  python capture.py
Move the toys, press Enter to take a photo, repeat. Type q + Enter to stop.
Photos are saved as tabletop/photo_02.jpg, photo_03.jpg, ...
After each photo, add a line to tabletop/labels.csv saying which spots are taken.
"""

import os
import time

import cv2

CAMERA = 1              # the tripod camera (0 is the laptop webcam)
OUT_DIR = "tabletop"

os.makedirs(OUT_DIR, exist_ok=True)
cam = cv2.VideoCapture(CAMERA)
time.sleep(2)                                   # wait for the camera to wake up

n = len([f for f in os.listdir(OUT_DIR) if f.endswith(".jpg")])
while input("Move the toys, then press Enter (q to quit): ").strip().lower() != "q":
    for _ in range(15):                         # throw away old buffered frames
        ok, frame = cam.read()
    if not ok:
        print("Camera read failed, try again.")
        continue
    n += 1
    path = os.path.join(OUT_DIR, f"photo_{n:02}.jpg")
    cv2.imwrite(path, frame)
    print(f"Saved {path} ({frame.shape[1]}x{frame.shape[0]})")
cam.release()
