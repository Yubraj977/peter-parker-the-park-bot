"""Where each parking spot is in the tabletop camera image.

Boxes are (left, top, right, bottom) in pixels of a 1920x1080 frame from the
tripod camera (camera index 1). They only work if the camera and whiteboard
stay where they were for cam1.jpg. If either moves, re-measure these numbers.
"""

import numpy as np
from PIL import Image

TOP = [205, 455, 692, 928, 1190, 1470]       # x of the lines between A1..A5
BOTTOM = [210, 468, 712, 938, 1165, 1480]    # x of the lines between B1..B5

SPOTS = {f"A{i + 1}": (TOP[i], 185, TOP[i + 1], 460) for i in range(5)}
SPOTS |= {f"B{i + 1}": (BOTTOM[i], 772, BOTTOM[i + 1], 998) for i in range(5)}


def crop_spots(image):
    """image: a PIL image or RGB numpy array of the whole board.
    Returns {"A1": crop, ...}, each crop a float32 RGB numpy array."""
    if not isinstance(image, Image.Image):
        image = Image.fromarray(np.asarray(image, dtype=np.uint8))
    return {name: np.asarray(image.crop(box), dtype=np.float32) for name, box in SPOTS.items()}
