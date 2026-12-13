import sqlite3
import os

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "database",
    "attendance.db"
)


def list_students():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT student_id, full_name, department, stage, classroom
        FROM students
    """)

    students = cursor.fetchall()
    conn.close()

    print("\n========================================")
    print("        REGISTERED STUDENTS")
    print("========================================")

    if not students:
        print("No students found.")
        return

    for student in students:
        print(f"""
Student ID : {student[0]}
Name       : {student[1]}
Department : {student[2]}
Stage      : {student[3]}
Classroom  : {student[4]}
----------------------------------------
""")


if __name__ == "__main__":
    list_students()