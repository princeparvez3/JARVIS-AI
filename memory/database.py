
import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class DatabaseConnection:
    """Provide a compatible interface for SQLite and PostgreSQL."""

    def __init__(self, connection, is_postgres: bool) -> None:
        self._connection = connection
        self.is_postgres = is_postgres

    def execute(self, sql: str, parameters=()):
        if self.is_postgres:
            pragma_match = re.fullmatch(
                r"\s*PRAGMA\s+table_info\((\w+)\)\s*",
                sql,
                re.IGNORECASE,
            )

            if pragma_match:
                table_name = pragma_match.group(1)

                return self._connection.execute(
                    """
                    SELECT column_name AS name
                    FROM information_schema.columns
                    WHERE table_schema = current_schema()
                      AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                    (table_name,),
                )

            sql = re.sub(
                r"INTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT",
                "BIGSERIAL PRIMARY KEY",
                sql,
                flags=re.IGNORECASE,
            )

            sql = sql.replace("?", "%s")

        return self._connection.execute(sql, parameters)

    def __enter__(self):
        self._connection.__enter__()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return self._connection.__exit__(
            exc_type,
            exc_value,
            traceback,
        )

    def close(self) -> None:
        self._connection.close()


@contextmanager
def connect_database(
    database_path: str | Path,
) -> Iterator[DatabaseConnection]:
    """Use the selected backend; default to local SQLite."""

    database_backend = os.getenv(
        "JARVIS_DATABASE_BACKEND",
        "sqlite",
    ).strip().lower()

    database_url = os.getenv(
        "JARVIS_DATABASE_URL",
        "",
    ).strip()

    if database_backend == "postgres":
        if not database_url:
            raise RuntimeError(
                "JARVIS_DATABASE_URL is required for PostgreSQL."
            )

        import psycopg
        from psycopg.rows import dict_row

        connection = psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=10,
        )

        wrapped = DatabaseConnection(connection, True)

    elif database_backend == "sqlite":
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        wrapped = DatabaseConnection(connection, False)

    else:
        raise ValueError(
            "JARVIS_DATABASE_BACKEND must be 'sqlite' or 'postgres'."
        )

    try:
        with wrapped:
            yield wrapped
    finally:
        wrapped.close()
