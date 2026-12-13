import cv2
import os

student_id = input("Enter Student ID: ").strip()

if not student_id:
    print("Student ID cannot be empty.")
    exit()

save_path = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "students",
    "faces",
    student_id
)

os.makedirs(save_path, exist_ok=True)

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera could not be opened.")
    exit()

count = 0
MAX_IMAGES = 20

print("Look at the camera.")
print("Move your face slightly left/right/up/down.")
print("Press Q to cancel.")

while True:

    ret, frame = camera.read()

    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80)
    )

    for (x, y, w, h) in faces:

        face = frame[y:y+h, x:x+w]

        cv2.rectangle(
            frame,
            (x, y),
            (x+w, y+h),
            (0, 255, 0),
            2
        )

        if count < MAX_IMAGES:

            image_path = os.path.join(
                save_path,
                f"{count + 1}.jpg"
            )

            cv2.imwrite(image_path, face)

            count += 1

            print(
                f"Captured {count}/{MAX_IMAGES}"
            )

        cv2.putText(
            frame,
            f"Images: {count}/{MAX_IMAGES}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

    cv2.imshow(
        "Smart Attendance AI - Register Face",
        frame
    )

    if count >= MAX_IMAGES:
        break

    if cv2.waitKey(100) & 0xFF == ord("q"):
        break


camera.release()
cv2.destroyAllWindows()

print("------------------------------")

if count >= MAX_IMAGES:
    print("Face registered successfully!")
    print("Student ID:", student_id)
else:
    print("Registration cancelled.")