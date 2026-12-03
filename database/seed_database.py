import json
from pathlib import Path

from database.connection import get_connection, DATABASE_PATH

HERE = Path(__file__).resolve().parent

DATA_DIR = HERE / "data"
SCHEMA_PATH = HERE / "schema.sql"


def seed():
    """Create the database and insert the supplied simulated data."""

    # Prevent accidental overwriting of an existing database
    if DATABASE_PATH.exists():
        raise FileExistsError(DATABASE_PATH)

    db = get_connection()

    try:
        # Create database tables
        db.executescript(
            SCHEMA_PATH.read_text(encoding="utf-8")
        )

        # Populate each table from its JSON file
        for table in ("flights", "hotels", "tours", "exchange_rates"):

            records = json.loads(
                (DATA_DIR / f"{table}.json").read_text(
                    encoding="utf-8"
                )
            )

            if not records:
                raise ValueError(f"No records found in {table}.json")

            cols = list(records[0])

            # Retrieve column names from the database
            allowed = [
                row[1]
                for row in db.execute(f"PRAGMA table_info({table})")
            ]

            # Validate JSON fields against the database schema
            if cols != allowed or any(
                list(record) != cols for record in records
            ):
                raise ValueError(f"Unexpected schema for {table}")

            # Generate parameterized SQL
            columns = ",".join(cols)
            placeholders = ",".join("?" for _ in cols)

            query = (
                f"INSERT INTO {table} "
                f"({columns}) VALUES ({placeholders})"
            )

            values = [
                tuple(record[col] for col in cols)
                for record in records
            ]

            db.executemany(query, values)

            print(f"Seeded {table}: {len(records)} records")

        # Save all inserted records
        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    return DATABASE_PATH


if __name__ == "__main__":
    print(f"Database created: {seed()}")
