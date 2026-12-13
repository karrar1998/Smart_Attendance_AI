import cv2
import os
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

FACES_DIR = os.path.join(
    BASE_DIR,
    "students",
    "faces"
)

MODEL_DIR = os.path.join(
    BASE_DIR,
    "ai",
    "models"
)

os.makedirs(MODEL_DIR, exist_ok=True)

MODEL_PATH = os.path.join(
    MODEL_DIR,
    "face_model.yml"
)

faces = []
labels = []

print("Starting face training...")

for student_id in os.listdir(FACES_DIR):

    student_folder = os.path.join(
        FACES_DIR,
        student_id
    )

    if not os.path.isdir(student_folder):
        continue

    # حالياً Student ID يجب أن يكون رقماً
    try:
        label = int(student_id)
    except ValueError:
        print(f"Skipped invalid folder: {student_id}")
        continue

    for image_name in os.listdir(student_folder):

        image_path = os.path.join(
            student_folder,
            image_name
        )

        image = cv2.imread(
            image_path,
            cv2.IMREAD_GRAYSCALE
        )

        if image is None:
            continue

        # توحيد حجم صور الوجه
        image = cv2.resize(
            image,
            (200, 200)
        )

        faces.append(image)
        labels.append(label)

        print(
            f"Loaded: Student {student_id} - {image_name}"
        )


if len(faces) == 0:
    print("No face images found.")
    exit()


recognizer = cv2.face.LBPHFaceRecognizer_create()

recognizer.train(
    faces,
    np.array(labels)
)

recognizer.write(MODEL_PATH)

print("\n================================")
print("Face training completed!")
print("Students:", len(set(labels)))
print("Images:", len(faces))
print("Model saved:")
print(MODEL_PATH)
print("================================")