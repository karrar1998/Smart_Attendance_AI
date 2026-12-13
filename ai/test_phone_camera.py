
import os
import cv2

url = "rtsp://192.168.68.100:8554/live"

# Ask FFmpeg to use TCP for RTSP transport
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"

print("Testing iPhone RTSP stream over TCP...")

cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)

print("Camera opened:", cap.isOpened())

if not cap.isOpened():
    print("FAILED: OpenCV could not open the stream.")
else:
    print("Connected. Waiting for a video frame...")

    ret, frame = cap.read()

    if ret and frame is not None:
        print("SUCCESS: Video frame received.")
        cv2.imshow("iPhone Camera", frame)
        cv2.waitKey(0)
    else:
        print("Connected, but no video frame received.")

cap.release()
cv2.destroyAllWindows()
