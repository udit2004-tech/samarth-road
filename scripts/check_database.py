"""Print database tables and RBAC counts for verification."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "instance" / "samarth_road.db"


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found: {DB_PATH}")
    connection = sqlite3.connect(DB_PATH)
    tables = [
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
        )
    ]
    print("Tables:", tables)
    for table in ("roles", "permissions", "users", "audit_logs"):
        count = connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]
        print(f"{table}: {count}")
    connection.close()


if __name__ == "__main__":
    main()
