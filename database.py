import sqlite3

DB_NAME = "deadlines.db"


def init_db():
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS deadlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            task TEXT NOT NULL,
            due_date TEXT NOT NULL
        )
    """)
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            reminder_time TEXT
        )
    """)
  conn.commit()
  conn.close()


def add_deadline(user_id: int, subject: str, task: str, due_date: str):
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  cursor.execute(
      "INSERT INTO deadlines (user_id, subject, task, due_date) VALUES (?, ?,"
      " ?, ?)",
      (user_id, subject, task, due_date),
  )
  conn.commit()
  conn.close()


def get_user_deadlines(user_id: int):
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  cursor.execute(
      "SELECT id, subject, task, due_date FROM deadlines WHERE user_id = ? ORDER"
      " BY due_date ASC",
      (user_id,),
  )
  rows = cursor.fetchall()
  conn.close()
  return rows


def delete_deadline(deadline_id: int):
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  cursor.execute("DELETE FROM deadlines WHERE id = ?", (deadline_id,))
  conn.commit()
  conn.close()


def set_user_reminder(user_id: int, reminder_time: str):
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  cursor.execute(
      "INSERT INTO users (user_id, reminder_time) VALUES (?, ?) ON CONFLICT"
      "(user_id) DO UPDATE SET reminder_time = ?",
      (user_id, reminder_time, reminder_time),
  )
  conn.commit()
  conn.close()


def get_user_reminder(user_id: int):
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  cursor.execute(
      "SELECT reminder_time FROM users WHERE user_id = ?", (user_id,)
  )
  row = cursor.fetchone()
  conn.close()
  return row[0] if row else None


def get_users_by_reminder_time(reminder_time: str):
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  cursor.execute(
      "SELECT user_id FROM users WHERE reminder_time = ?", (reminder_time,)
  )
  rows = cursor.fetchall()
  conn.close()
  return [r[0] for r in rows]


def get_deadlines_for_dates(user_id: int, dates: list):
  if not dates:
    return []
  conn = sqlite3.connect(DB_NAME, check_same_thread=False)
  cursor = conn.cursor()
  placeholders = ",".join(["?"] * len(dates))
  query = (
      f"SELECT subject, task, due_date FROM deadlines WHERE user_id = ? AND"
      f" due_date IN ({placeholders}) ORDER BY due_date ASC"
  )
  cursor.execute(query, [user_id] + dates)
  rows = cursor.fetchall()
  conn.close()
  return rows
