
import cv2

url = "rtsp://192.168.68.100:8554/live"
cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("ERROR: Could not connect to iPhone camera.")
else:
    print("SUCCESS: Camera connected!")

    while True:
        ret, frame = cap.read()

        if not ret:
            print("ERROR: Could not read video.")
            break

        cv2.imshow("iPhone Camera Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
