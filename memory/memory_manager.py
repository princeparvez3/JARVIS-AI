
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class MemoryManager:
    """Store, retrieve, and search JARVIS memories using local SQLite."""

    VALID_IMPORTANCE = {"low", "medium", "high"}

    def __init__(
        self,
        database_path: str | Path | None = None,
    ) -> None:
        if database_path is None:
            project_root = Path(__file__).resolve().parent.parent
            database_path = (
                project_root / "data" / "jarvis_memory.db"
            )

        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Commit or roll back transactions, then always close."""

        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize_database(self) -> None:
        """Create the table and safely migrate older database schemas."""

        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT NOT NULL UNIQUE,
                    value TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            existing_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(memories)"
                ).fetchall()
            }

            migrations = {
                "category": (
                    "ALTER TABLE memories "
                    "ADD COLUMN category TEXT NOT NULL DEFAULT 'general'"
                ),
                "importance": (
                    "ALTER TABLE memories "
                    "ADD COLUMN importance TEXT NOT NULL DEFAULT 'medium'"
                ),
                "access_count": (
                    "ALTER TABLE memories "
                    "ADD COLUMN access_count INTEGER NOT NULL DEFAULT 0"
                ),
                "last_accessed_at": (
                    "ALTER TABLE memories "
                    "ADD COLUMN last_accessed_at TIMESTAMP"
                ),
            }

            for column, statement in migrations.items():
                if column not in existing_columns:
                    connection.execute(statement)

    def save(
        self,
        key: str,
        value: str,
        category: str | None = None,
        importance: str | None = None,
    ) -> str:
        """Save a memory or update an existing one."""

        if not isinstance(key, str) or not key.strip():
            raise ValueError(
                "Memory key must be a non-empty string."
            )

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "Memory value must be a non-empty string."
            )

        if category is not None:
            if not isinstance(category, str) or not category.strip():
                raise ValueError(
                    "Memory category must be a non-empty string."
                )
            category = category.strip().lower()

        if importance is not None:
            if not isinstance(importance, str):
                raise ValueError("Invalid memory importance.")

            importance = importance.strip().lower()

            if importance not in self.VALID_IMPORTANCE:
                raise ValueError(
                    "Importance must be low, medium, or high."
                )

        key = key.strip().lower()
        value = value.strip()

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO memories (
                    key,
                    value,
                    category,
                    importance
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    category = COALESCE(?, memories.category),
                    importance = COALESCE(?, memories.importance),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    key,
                    value,
                    category or "general",
                    importance or "medium",
                    category,
                    importance,
                ),
            )

        return f"Memory saved: {key}."

    def get(self, key: str) -> str | None:
        """Retrieve a memory and update its access statistics."""

        if not isinstance(key, str) or not key.strip():
            raise ValueError(
                "Memory key must be a non-empty string."
            )

        normalized_key = key.strip().lower()

        with self._connect() as connection:
            connection.execute(
                """
                UPDATE memories
                SET
                    access_count = access_count + 1,
                    last_accessed_at = CURRENT_TIMESTAMP
                WHERE key = ?
                """,
                (normalized_key,),
            )

            row = connection.execute(
                "SELECT value FROM memories WHERE key = ?",
                (normalized_key,),
            ).fetchone()

        return row["value"] if row else None

    def get_all(self) -> list[dict[str, str]]:
        """Return all memories using the original response format."""

        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT key, value
                FROM memories
                ORDER BY key
                """
            ).fetchall()

        return [
            {"key": row["key"], "value": row["value"]}
            for row in rows
        ]

    def search(
        self,
        query: str,
        limit: int = 5,
        category: str | None = None,
    ) -> list[dict]:
        """Find relevant memories using keyword and importance ranking."""

        if not isinstance(query, str) or not query.strip():
            raise ValueError(
                "Search query must be a non-empty string."
            )

        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("Search limit must be a positive integer.")

        if category is not None:
            if not isinstance(category, str) or not category.strip():
                raise ValueError(
                    "Memory category must be a non-empty string."
                )
            category = category.strip().lower()

        query_terms = set(re.findall(r"\w+", query.lower()))

        if not query_terms:
            return []

        sql = """
            SELECT
                key,
                value,
                category,
                importance,
                access_count,
                created_at,
                updated_at,
                last_accessed_at
            FROM memories
        """

        parameters = []

        if category is not None:
            sql += " WHERE category = ?"
            parameters.append(category)

        with self._connect() as connection:
            rows = connection.execute(
                sql,
                parameters,
            ).fetchall()

        importance_scores = {
            "low": 1,
            "medium": 2,
            "high": 3,
        }

        results = []

        for row in rows:
            key_terms = set(re.findall(r"\w+", row["key"].lower()))
            value_terms = set(re.findall(r"\w+", row["value"].lower()))

            key_matches = len(query_terms & key_terms)
            value_matches = len(query_terms & value_terms)

            if key_matches + value_matches == 0:
                continue

            score = (
                key_matches * 3
                + value_matches
                + importance_scores.get(row["importance"], 1)
            )

            results.append(
                {
                    "key": row["key"],
                    "value": row["value"],
                    "category": row["category"],
                    "importance": row["importance"],
                    "access_count": row["access_count"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "last_accessed_at": row["last_accessed_at"],
                    "relevance_score": score,
                }
            )

        results.sort(
            key=lambda item: (
                item["relevance_score"],
                item["access_count"],
            ),
            reverse=True,
        )

        return results[:limit]

    def delete(self, key: str) -> bool:
        """Delete one memory by its key."""

        if not isinstance(key, str) or not key.strip():
            raise ValueError(
                "Memory key must be a non-empty string."
            )

        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM memories WHERE key = ?",
                (key.strip().lower(),),
            )

        return cursor.rowcount > 0
