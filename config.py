import os
from datetime import timedelta


class Config:
    """Application configuration for NoteNest."""

    # Secret key for session signing and CSRF protection.
    # Replace with a strong random value in production or set SECRET_KEY env var.
    SECRET_KEY = os.environ.get("SECRET_KEY", "notenest-dev-secret-key-change-in-production")

    # Database Engine: "sqlite" (built-in, zero setup) or "mysql" (external MySQL server)
    DB_BACKEND = os.environ.get("DB_BACKEND", "sqlite").lower()

    # Built-in SQLite Database Path (used when DB_BACKEND == "sqlite")
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLITE_DB_PATH = os.environ.get("SQLITE_DB_PATH", os.path.join(BASE_DIR, "notes_sharing.db"))

    # MySQL Database Configuration (used when DB_BACKEND == "mysql")
    # Update these values to match your local MySQL server credentials,
    # or set them via environment variables.
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", 3306))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "your_mysql_password")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "notes_sharing_db")

    # File Upload Settings
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload size
    ALLOWED_EXTENSIONS = {"pdf"}

    # Session Security Settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_ENV") == "production"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=4)

    # CSRF Protection (Flask-WTF)
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
