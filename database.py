
import sqlite3


# Create the sessions table
def create_table():
    conn = sqlite3.connect("focus.db")

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                Id INTEGER PRIMARY KEY AUTOINCREMENT,
                Subject TEXT NOT NULL,
                Start_time TEXT,
                End_time TEXT,
                Duration_minutes REAL,
                Focus_minutes REAL,
                User_id INTEGER
            )
        """)

        # Add the new column to an older sessions table if it is missing.
        cursor.execute("PRAGMA table_info(sessions)")
        columns = cursor.fetchall()
        has_user_id = False

        for column in columns:
            if column[1] == "User_id":
                has_user_id = True

        if not has_user_id:
            cursor.execute("ALTER TABLE sessions ADD COLUMN User_id INTEGER")

        conn.commit()
        print("Sessions table created successfully!")

    finally:
        conn.close()


# Add a new session
def add_session(Subject, Start_time, End_time,
                Duration_minutes, Focus_minutes, User_id):
    conn = sqlite3.connect("focus.db")

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO sessions
            (Subject, Start_time, End_time,
             Duration_minutes, Focus_minutes, User_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            Subject, Start_time, End_time,
            Duration_minutes, Focus_minutes, User_id
        ))

        conn.commit()
        print(f"Session for {Subject} added successfully!")
        return True

    except Exception as e:
        conn.rollback()
        print(f"Error adding session: {e}")
        return False

    finally:
        conn.close()


# Display all sessions
def get_all_sessions():
    conn = sqlite3.connect("focus.db")

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sessions")

        sessions = cursor.fetchall()

        for session in sessions:
            print(session)

        print(f"Total sessions retrieved: {len(sessions)}")

    finally:
        conn.close()


# Display a session by ID
def get_session_by_id(Id):
    conn = sqlite3.connect("focus.db")

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM sessions WHERE Id = ?",
            (Id,)
        )

        session = cursor.fetchall()

        if session:
            print(session)
        else:
            print(f"No session found with ID {Id}.")

    finally:
        conn.close()


# Display sessions for a particular subject
def get_sessions_by_subject(Subject):
    conn = sqlite3.connect("focus.db")

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM sessions WHERE Subject = ?",
            (Subject,)
        )

        sessions = cursor.fetchall()

        if sessions:
            for session in sessions:
                print(session)
        else:
            print(f"No sessions found for {Subject}.")

    finally:
        conn.close()


# Delete a session by ID
def delete_session(Id):
    conn = sqlite3.connect("focus.db")

    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM sessions WHERE Id = ?",
            (Id,)
        )

        if cursor.rowcount > 0:
            conn.commit()
            print(f"Session with ID {Id} deleted successfully!")
        else:
            conn.rollback()
            print(f"No session found with ID {Id}.")

    finally:
        conn.close()




    





