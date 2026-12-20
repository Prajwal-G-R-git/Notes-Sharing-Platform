import mysql.connector
from mysql.connector import Error
from flask import current_app


class DatabaseError(Exception):
    """Custom exception raised when a database operation fails."""


def get_db_connection():
    """Create and return a new MySQL database connection using app config."""
    try:
        connection = mysql.connector.connect(
            host=current_app.config["MYSQL_HOST"],
            port=current_app.config["MYSQL_PORT"],
            user=current_app.config["MYSQL_USER"],
            password=current_app.config["MYSQL_PASSWORD"],
            database=current_app.config["MYSQL_DATABASE"],
            autocommit=False,
        )
        return connection
    except Error as exc:
        raise DatabaseError(f"Unable to connect to MySQL database: {exc}") from exc


# ------------------------------------------------------------------
# User CRUD Operations
# ------------------------------------------------------------------

def get_user_by_email(email):
    """Fetch a single user record by email address."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, email, password, created_at FROM users WHERE email = %s",
            (email,),
        )
        return cursor.fetchone()
    except Error as exc:
        raise DatabaseError(f"Failed to query user by email: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def get_user_by_id(user_id):
    """Fetch a single user record by primary key."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = %s",
            (user_id,),
        )
        return cursor.fetchone()
    except Error as exc:
        raise DatabaseError(f"Failed to query user by id: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def create_user(name, email, hashed_password):
    """Insert a new user record and return the newly created user ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hashed_password),
        )
        conn.commit()
        return cursor.lastrowid
    except Error as exc:
        conn.rollback()
        raise DatabaseError(f"Failed to create user: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


# ------------------------------------------------------------------
# Notes CRUD Operations
# ------------------------------------------------------------------

def create_note(title, subject, semester, description, filename, uploaded_by):
    """Insert a new note record and return the newly created note ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO notes (title, subject, semester, description, filename, uploaded_by)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (title, subject, semester, description, filename, uploaded_by),
        )
        conn.commit()
        return cursor.lastrowid
    except Error as exc:
        conn.rollback()
        raise DatabaseError(f"Failed to save note metadata: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def get_all_notes(search_query="", subject_filter="", semester_filter=""):
    """Fetch notes joined with uploader names, filtered via parameterized SQL."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        sql = """
            SELECT
                n.id,
                n.title,
                n.subject,
                n.semester,
                n.description,
                n.filename,
                n.uploaded_by,
                n.uploaded_at,
                u.name AS uploader_name
            FROM notes n
            INNER JOIN users u ON n.uploaded_by = u.id
            WHERE 1=1
        """
        params = []

        if search_query:
            like_pattern = f"%{search_query}%"
            sql += " AND (n.title LIKE %s OR n.subject LIKE %s OR n.description LIKE %s OR u.name LIKE %s)"
            params.extend([like_pattern, like_pattern, like_pattern, like_pattern])

        if subject_filter:
            sql += " AND n.subject = %s"
            params.append(subject_filter)

        if semester_filter:
            sql += " AND n.semester = %s"
            params.append(semester_filter)

        sql += " ORDER BY n.uploaded_at DESC"
        cursor.execute(sql, tuple(params))
        return cursor.fetchall()
    except Error as exc:
        raise DatabaseError(f"Failed to fetch notes: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def get_note_by_id(note_id):
    """Fetch a single note with its uploader name."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                n.id,
                n.title,
                n.subject,
                n.semester,
                n.description,
                n.filename,
                n.uploaded_by,
                n.uploaded_at,
                u.name AS uploader_name
            FROM notes n
            INNER JOIN users u ON n.uploaded_by = u.id
            WHERE n.id = %s
            """,
            (note_id,),
        )
        return cursor.fetchone()
    except Error as exc:
        raise DatabaseError(f"Failed to fetch note: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def get_notes_by_user(user_id):
    """Fetch all notes uploaded by a specific user."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                id,
                title,
                subject,
                semester,
                description,
                filename,
                uploaded_by,
                uploaded_at
            FROM notes
            WHERE uploaded_by = %s
            ORDER BY uploaded_at DESC
            """,
            (user_id,),
        )
        return cursor.fetchall()
    except Error as exc:
        raise DatabaseError(f"Failed to fetch user uploads: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def delete_note_by_id(note_id, user_id):
    """
    Delete a note only if it belongs to the given user_id.
    Returns the number of deleted rows (1 if deleted, 0 otherwise).
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "DELETE FROM notes WHERE id = %s AND uploaded_by = %s",
            (note_id, user_id),
        )
        conn.commit()
        return cursor.rowcount
    except Error as exc:
        conn.rollback()
        raise DatabaseError(f"Failed to delete note: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def get_filter_options():
    """Return distinct subjects and semesters present in the notes table."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT DISTINCT subject FROM notes ORDER BY subject ASC")
        subjects = [row["subject"] for row in cursor.fetchall()]

        cursor.execute("SELECT DISTINCT semester FROM notes ORDER BY semester ASC")
        semesters = [row["semester"] for row in cursor.fetchall()]

        return subjects, semesters
    except Error as exc:
        raise DatabaseError(f"Failed to fetch filter options: {exc}") from exc
    finally:
        cursor.close()
        conn.close()


def get_dashboard_stats(user_id):
    """Fetch aggregate counts, recent notes, and popular subjects for the dashboard."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS total_notes FROM notes")
        total_notes = cursor.fetchone()["total_notes"]

        cursor.execute(
            "SELECT COUNT(*) AS my_uploads FROM notes WHERE uploaded_by = %s",
            (user_id,),
        )
        my_uploads = cursor.fetchone()["my_uploads"]

        cursor.execute("SELECT COUNT(DISTINCT subject) AS total_subjects FROM notes")
        total_subjects = cursor.fetchone()["total_subjects"]

        cursor.execute(
            """
            SELECT
                n.id,
                n.title,
                n.subject,
                n.semester,
                n.uploaded_at,
                u.name AS uploader_name
            FROM notes n
            INNER JOIN users u ON n.uploaded_by = u.id
            ORDER BY n.uploaded_at DESC
            LIMIT 5
            """
        )
        recent_notes = cursor.fetchall()

        cursor.execute(
            """
            SELECT subject, COUNT(*) AS note_count
            FROM notes
            GROUP BY subject
            ORDER BY note_count DESC, subject ASC
            LIMIT 6
            """
        )
        popular_subjects = cursor.fetchall()

        return {
            "total_notes": total_notes,
            "my_uploads": my_uploads,
            "total_subjects": total_subjects,
            "recent_notes": recent_notes,
            "popular_subjects": popular_subjects,
        }
    except Error as exc:
        raise DatabaseError(f"Failed to load dashboard statistics: {exc}") from exc
    finally:
        cursor.close()
        conn.close()
