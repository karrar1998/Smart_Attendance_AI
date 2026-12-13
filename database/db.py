import sqlite3
import os

DB_PATH = os.path.join(
    os.path.dirname(__file__),
    "attendance.db"
)


def create_database():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # جدول الطلبة
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        department TEXT,
        stage TEXT,
        classroom TEXT,
        image_path TEXT
    )
    """)

    # جدول القاعات
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS classrooms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        classroom_name TEXT UNIQUE NOT NULL,
        camera_ip TEXT
    )
    """)

    # جدول الحضور
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        lecture_name TEXT,
        classroom TEXT,
        date TEXT,
        first_seen TEXT,
        last_seen TEXT,
        status TEXT
    )
    """)

    conn.commit()
    conn.close()

    print("Database created successfully!")


if __name__ == "__main__":
    create_database()