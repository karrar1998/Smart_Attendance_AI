"""Face detection, recognition, and attendance for webcam/IP phone cameras.

Examples:
    python ai/face_detection.py --camera 0 --lecture "Machine Learning" --classroom "Classroom 1"
    python ai/face_detection.py --camera "rtsp://10.0.0.20:8554/live" --lecture "AI" --classroom "Room 1"
    python ai/face_detection.py --camera "http://10.0.0.20:8080/video" --lecture "AI" --classroom "Room 1"

The phone and computer must be on the same network. The phone camera app must
provide an MJPEG/HTTP or RTSP stream that OpenCV/FFmpeg can read.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import time
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import cv2


BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "database" / "attendance.db"
MODEL_PATH = BASE_DIR / "ai" / "models" / "face_model.yml"
DEFAULT_WINDOW_TITLE = "Smart Attendance AI - Phone Attendance"
DEFAULT_MIN_SIZE = (60, 60)
DEFAULT_CAMERA_SOURCE = "rtsp://192.168.68.100:8554/live"


def load_face_cascade() -> cv2.CascadeClassifier:
    """Load OpenCV's frontal-face Haar cascade with a useful error message."""

    bundled_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    project_path = BASE_DIR / "ai" / "models" / "haarcascade_frontalface_default.xml"
    cascade_path = bundled_path if bundled_path.is_file() else project_path
    if not cascade_path.is_file():
        raise RuntimeError(
            "OpenCV Haar cascade is missing: "
            f"{cascade_path}. Install the OpenCV cascade or keep the bundled project model."
        )
    cascade = cv2.CascadeClassifier(str(cascade_path))
    if cascade.empty():
        raise RuntimeError(f"Could not load face cascade: {cascade_path}")
    return cascade


def _to_grayscale(image):
    """Return a grayscale image, validating the input shape."""

    if image is None or getattr(image, "size", 0) == 0:
        raise ValueError("image must be a non-empty OpenCV image")
    if len(image.shape) == 2:
        return image
    if len(image.shape) == 3 and image.shape[2] == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    raise ValueError("image must be grayscale or a 3-channel BGR image")


def detect_faces(
    image,
    cascade: cv2.CascadeClassifier | None = None,
    *,
    scale_factor: float = 1.1,
    min_neighbors: int = 5,
    min_size: tuple[int, int] = DEFAULT_MIN_SIZE,
) -> list[tuple[int, int, int, int]]:
    """Detect frontal faces and return ``(x, y, width, height)`` boxes."""

    if scale_factor <= 1.0:
        raise ValueError("scale_factor must be greater than 1.0")
    if min_neighbors < 0:
        raise ValueError("min_neighbors cannot be negative")
    if len(min_size) != 2 or min_size[0] <= 0 or min_size[1] <= 0:
        raise ValueError("min_size must contain two positive values")

    gray = _to_grayscale(image)
    detector = cascade if cascade is not None else load_face_cascade()
    if detector.empty():
        raise ValueError("cascade must be a loaded CascadeClassifier")
    boxes = detector.detectMultiScale(
        gray,
        scaleFactor=scale_factor,
        minNeighbors=min_neighbors,
        minSize=min_size,
    )
    return [tuple(int(value) for value in box) for box in boxes]


def draw_detections(
    frame,
    faces: Sequence[tuple[int, int, int, int]],
    *,
    labels: Sequence[str] | None = None,
) -> None:
    """Draw face boxes and optional labels on a BGR frame in place."""

    for index, (x, y, width, height) in enumerate(faces):
        label = labels[index] if labels and index < len(labels) else "Face Detected"
        color = (0, 255, 0) if label != "Unknown" else (0, 0, 255)
        cv2.rectangle(frame, (x, y), (x + width, y + height), color, 2)
        cv2.putText(
            frame,
            label,
            (x, max(25, y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )


def camera_source(value: str):
    """Convert a numeric camera argument to an integer device index."""

    value = str(value).strip()
    return int(value) if value.isdigit() else value


def open_camera(source):
    """Open a webcam, HTTP/MJPEG stream, or RTSP phone stream."""

    if isinstance(source, str) and source.lower().startswith("rtsp://"):
        # TCP is more reliable than UDP on Wi-Fi phone streams.
        os.environ.setdefault(
            "OPENCV_FFMPEG_CAPTURE_OPTIONS",
            "rtsp_transport;tcp|timeout;5000000",
        )

    backends = [cv2.CAP_ANY]
    if isinstance(source, str) and source.lower().startswith(("http://", "https://", "rtsp://")):
        backends = [cv2.CAP_FFMPEG, cv2.CAP_ANY]

    for backend in backends:
        camera = cv2.VideoCapture()
        camera.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000)
        camera.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000)
        camera.open(source, backend)
        if camera.isOpened():
            return camera
        camera.release()

    raise RuntimeError(
        "Could not open camera source. Check the phone URL, Wi-Fi connection, "
        "and that the phone camera app is streaming."
    )


def load_recognizer():
    """Load the trained LBPH recognizer used by this project."""

    if not hasattr(cv2, "face"):
        raise RuntimeError(
            "cv2.face is unavailable. Install opencv-contrib-python, not only opencv-python."
        )
    if not MODEL_PATH.is_file():
        raise RuntimeError(
            f"Face model not found: {MODEL_PATH}. Upload face photos and train the model first."
        )
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(str(MODEL_PATH))
    return recognizer


def load_students() -> dict[str, tuple[str, str]]:
    """Load known student labels as ``{id: (name, database_id)}``."""

    if not DB_PATH.is_file():
        raise RuntimeError(f"Attendance database not found: {DB_PATH}")
    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute("SELECT student_id, full_name FROM students").fetchall()
    return {str(student_id): (str(full_name), str(student_id)) for student_id, full_name in rows}


def mark_attendance(student_id: str, lecture: str, classroom: str) -> bool:
    """Insert or update today's attendance record.

    Returns ``True`` when a new record is inserted and ``False`` when the
    existing record is only updated.
    """

    now = datetime.now()
    date = now.strftime("%Y-%m-%d")
    clock = now.strftime("%H:%M:%S")
    with sqlite3.connect(DB_PATH, timeout=10) as connection:
        row = connection.execute(
            """SELECT id FROM attendance
               WHERE student_id=? AND lecture_name=? AND classroom=? AND date=?""",
            (str(student_id), lecture, classroom, date),
        ).fetchone()
        if row:
            connection.execute("UPDATE attendance SET last_seen=? WHERE id=?", (clock, row[0]))
            return False
        connection.execute(
            """INSERT INTO attendance
               (student_id, lecture_name, classroom, date, first_seen, last_seen, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (str(student_id), lecture, classroom, date, clock, clock, "Present"),
        )
        return True


def recognize_face(recognizer, face, students: dict[str, tuple[str, str]], threshold: float):
    """Return ``(student_id, name, distance)`` or ``None`` for an unknown face."""

    normalized = cv2.resize(_to_grayscale(face), (200, 200))
    predicted_id, distance = recognizer.predict(normalized)
    student_id = str(predicted_id)
    student = students.get(student_id)
    if student is None or distance > threshold:
        return None
    return student_id, student[0], float(distance)


def run_attendance(
    source,
    lecture: str,
    classroom: str,
    *,
    threshold: float = 60.0,
    confirm_frames: int = 3,
    cooldown_seconds: float = 10.0,
    quit_key: str = "q",
) -> int:
    """Read a camera stream and record confirmed recognitions in SQLite."""

    if not lecture.strip() or not classroom.strip():
        raise ValueError("lecture and classroom are required")
    if threshold <= 0 or confirm_frames < 1 or cooldown_seconds < 0:
        raise ValueError("threshold must be positive; confirm and cooldown must be valid")
    if len(quit_key) != 1:
        raise ValueError("quit_key must be a single character")

    cascade = load_face_cascade()
    recognizer = load_recognizer()
    students = load_students()
    if not students:
        raise RuntimeError("No students found. Add students and face photos first.")
    camera = open_camera(source)
    confirmation_streaks: dict[str, int] = {}
    last_recorded: dict[str, float] = {}

    print(f"Attendance started | Lecture: {lecture} | Classroom: {classroom}")
    print(f"Camera: {source} | Press {quit_key.upper()} or ESC to stop")

    try:
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                raise RuntimeError("Camera opened but no frame could be read")

            faces = detect_faces(frame, cascade)
            labels: list[str] = []
            visible_ids: set[str] = set()
            for x, y, width, height in faces:
                result = recognize_face(
                    recognizer,
                    frame[y : y + height, x : x + width],
                    students,
                    threshold,
                )
                if result is None:
                    labels.append("Unknown")
                    continue

                student_id, name, distance = result
                visible_ids.add(student_id)
                labels.append(f"{name} | {student_id} | {distance:.1f}")
                confirmation_streaks[student_id] = confirmation_streaks.get(student_id, 0) + 1

                now = time.monotonic()
                if confirmation_streaks[student_id] >= confirm_frames and (
                    now - last_recorded.get(student_id, float("-inf")) >= cooldown_seconds
                ):
                    inserted = mark_attendance(student_id, lecture, classroom)
                    last_recorded[student_id] = now
                    action = "marked present" if inserted else "attendance updated"
                    print(f"{name} ({student_id}) recognized: {action}")

            # A student must be visible in consecutive frames. This also
            # prevents a stale confirmation after a student leaves the frame.
            for student_id in set(confirmation_streaks) - visible_ids:
                del confirmation_streaks[student_id]

            draw_detections(frame, faces, labels=labels)
            cv2.imshow(DEFAULT_WINDOW_TITLE, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord(quit_key.lower()), 27):
                return 0
    finally:
        camera.release()
        cv2.destroyAllWindows()


def build_parser() -> argparse.ArgumentParser:
    """Create the attendance command-line parser."""

    parser = argparse.ArgumentParser(description="Record attendance from webcam or phone camera")
    parser.add_argument(
        "--camera",
        default=DEFAULT_CAMERA_SOURCE,
        help="0, 1, RTSP URL, or HTTP/MJPEG URL (defaults to the configured phone)",
    )
    parser.add_argument("--lecture", required=True, help="lecture name")
    parser.add_argument("--classroom", required=True, help="classroom name")
    parser.add_argument("--threshold", type=float, default=60.0, help="LBPH distance threshold")
    parser.add_argument("--confirm", type=int, default=3, help="matching frames required")
    parser.add_argument("--cooldown", type=float, default=10.0, help="seconds between DB writes")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""

    args = build_parser().parse_args(argv)
    try:
        return run_attendance(
            camera_source(args.camera),
            args.lecture,
            args.classroom,
            threshold=args.threshold,
            confirm_frames=args.confirm,
            cooldown_seconds=args.cooldown,
        )
    except (RuntimeError, ValueError) as error:
        print(f"Error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
