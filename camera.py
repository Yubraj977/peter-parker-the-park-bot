import cv2, time
for i in range(2):
    cam = cv2.VideoCapture(i)
    time.sleep(2)                       # wait for the camera to wake up
    for _ in range(15):                 # throw away the first dark frames
        ok, frame = cam.read()
    print(i, ok, frame.shape if ok else None)
    if ok: cv2.imwrite(f"cam{i}.jpg", frame)
    cam.release()