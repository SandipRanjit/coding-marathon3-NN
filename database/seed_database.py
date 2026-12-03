from pathlib import Path
import argparse
import json
import sqlite3

HERE = Path(__file__).resolve().parent

DATA_DIR = HERE / "data"
SCHEMA_PATH = HERE / "schema.sql"


def seed(path):
    path = Path(path)

    if path.exists():
        raise FileExistsError(path)

    with sqlite3.connect(path) as db:

        # Create database tables
        db.executescript(SCHEMA_PATH.read_text())

        # Populate each table from its JSON file
        for table in ("flights", "hotels", "tours", "exchange_rates"):

            records = json.loads(
                (DATA_DIR / f"{table}.json").read_text()
            )

            cols = list(records[0])

            # Retrieve column names from the database
            allowed = [
                r[1]
                for r in db.execute(f"PRAGMA table_info({table})")
            ]

            # Validate JSON fields against the database schema
            if cols != allowed or any(
                list(r) != cols for r in records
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

    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument("database", type=Path)

    args = parser.parse_args()

    print(seed(args.database))