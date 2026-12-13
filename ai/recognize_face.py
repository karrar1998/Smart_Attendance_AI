import cv2
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

DB_PATH = os.path.join(
    BASE_DIR,
    "database",
    "attendance.db"
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "ai",
    "models",
    "face_model.yml"
)

# تحميل نموذج التعرف
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(MODEL_PATH)

# نموذج اكتشاف الوجه
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades +
    "haarcascade_frontalface_default.xml"
)


def get_student(student_id):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT full_name
        FROM students
        WHERE student_id = ?
        """,
        (str(student_id),)
    )

    student = cursor.fetchone()
    conn.close()

    return student


camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera could not be opened.")
    exit()

print("Smart Attendance AI started.")
print("Press Q to exit.")

while True:

    ret, frame = camera.read()

    if not ret:
        break

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80)
    )

    for (x, y, w, h) in faces:

        face = gray[y:y+h, x:x+w]

        face = cv2.resize(
            face,
            (200, 200)
        )

        student_id, confidence = recognizer.predict(face)

        student = get_student(student_id)

        # في LBPH الرقم الأقل أفضل
        if student and confidence < 70:

            student_name = student[0]

            text = f"{student_name} - ID: {student_id}"

        else:

            text = "Unknown"

        cv2.rectangle(
            frame,
            (x, y),
            (x+w, y+h),
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            text,
            (x, y-10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        print(
            f"Prediction: {student_id} | "
            f"Confidence: {confidence:.2f}"
        )

    cv2.imshow(
        "Smart Attendance AI",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


camera.release()
cv2.destroyAllWindows()