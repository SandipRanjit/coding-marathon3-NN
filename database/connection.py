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

    # Return rows that support column-name access
    connection.row_factory = sqlite3.Row
    
    return connection

def get_read_only_connection():
    """Create a read-only SQLite database connection."""

    database_uri = f"{DATABASE_PATH.resolve().as_uri()}?mode=ro"

    connection = sqlite3.connect(database_uri, uri=True)

    connection.row_factory = sqlite3.Row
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


@contextmanager
def managed_read_only_connection():
    connection = get_read_only_connection()

    try:
        yield connection
    finally:
        connection.close()
