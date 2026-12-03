
import sqlite3
from pathlib import Path
from contextlib import contextmanager

# Define database location
DATABASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "travel.db"


def get_connection():
    """Create and return a SQLite database connection."""
    connection = sqlite3.connect(DATABASE_PATH)

    # Enable foreign-key enforcement
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


@contextmanager
def managed_connection():
    """Provide a database connection and ensure it is closed."""
    connection = get_connection()

    try:
        yield connection
    finally:
        connection.close()
