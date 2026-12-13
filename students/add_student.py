import sqlite3
import os

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "database",
    "attendance.db"
)


def add_student():

    print("\n=== Add New Student ===")

    student_id = input("Student ID: ")
    full_name = input("Full Name: ")
    department = input("Department: ")
    stage = input("Stage: ")
    classroom = input("Classroom: ")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO students
            (student_id, full_name, department, stage, classroom)
            VALUES (?, ?, ?, ?, ?)
        """, (
            student_id,
            full_name,
            department,
            stage,
            classroom
        ))

        conn.commit()

        print("\nStudent added successfully!")

    except sqlite3.IntegrityError:
        print("\nStudent ID already exists!")

    finally:
        conn.close()


if __name__ == "__main__":
    add_student()