import sqlite3
from pathlib import Path

DB_PATH = Path("data/camp.db")
SCHEMA_PATH = Path("schema.sql")

def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Missing {SCHEMA_PATH}. Create schema.sql in the project root.")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)
        conn.commit()
        print(f" Initialized database at: {DB_PATH.resolve()}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()