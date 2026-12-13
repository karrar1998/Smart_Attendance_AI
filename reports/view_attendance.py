import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))

DB_PATH = os.path.join(
    BASE_DIR,
    "database",
    "attendance.db"
)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("""
    SELECT
        students.student_id,
        students.full_name,
        attendance.lecture_name,
        attendance.classroom,
        attendance.date,
        attendance.first_seen,
        attendance.last_seen,
        attendance.status
    FROM attendance
    LEFT JOIN students
    ON attendance.student_id = students.student_id
    ORDER BY attendance.date DESC, attendance.first_seen DESC
""")

records = cursor.fetchall()

conn.close()

print("")
print("=" * 80)
print("SMART ATTENDANCE AI - ATTENDANCE REPORT")
print("=" * 80)

if not records:

    print("No attendance records found.")

else:

    for record in records:

        print(f"""
Student ID : {record[0]}
Name       : {record[1]}
Lecture    : {record[2]}
Classroom  : {record[3]}
Date       : {record[4]}
First Seen : {record[5]}
Last Seen  : {record[6]}
Status     : {record[7]}
{"-" * 80}
""")