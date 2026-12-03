import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_PATH = HERE / "travel.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(
        f"{DB_PATH.as_uri()}?mode=ro",
        uri=True
    )

    conn.row_factory = sqlite3.Row

    return conn

if __name__ == "__main__":
    conn = get_connection()

    try:
        for table in ("flights", "hotels", "tours", "exchange_rates"):
            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count} records")

        print("Database connection successful!")

    finally:
        conn.close()