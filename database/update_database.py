import sqlite3
import os

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DB_PATH = os.path.join(
    BASE_DIR,
    "database",
    "attendance.db"
)


def update_database():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # معرفة الأعمدة الموجودة حالياً
    cursor.execute("PRAGMA table_info(students)")

    columns = [
        column[1]
        for column in cursor.fetchall()
    ]

    # إضافة Specialization إذا لم يكن موجوداً
    if "specialization" not in columns:

        cursor.execute(
            """
            ALTER TABLE students
            ADD COLUMN specialization TEXT
            """
        )

        print("Specialization column added successfully.")

    else:

        print("Specialization column already exists.")

    conn.commit()
    conn.close()

    print("Database update completed successfully.")


if __name__ == "__main__":
    update_database()