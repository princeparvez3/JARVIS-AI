
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from memory.database import connect_database


class ChatHistoryManager:
    """Persist JARVIS conversations using SQLite or PostgreSQL."""

    VALID_ROLES = {"user", "assistant"}
    MAX_TITLE_LENGTH = 200
    MAX_MESSAGE_LENGTH = 10000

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

        self._initialize_database()

    @contextmanager
    def _connect(self) -> Iterator:
        """Connect using the configured SQLite or PostgreSQL backend."""

        with connect_database(self.database_path) as connection:
            yield connection

    def _initialize_database(self) -> None:
        """Create chat tables without modifying existing chat data."""

        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chats (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            chat_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(chats)"
                ).fetchall()
            }

            if "summary" not in chat_columns:
                connection.execute(
                    """
                    ALTER TABLE chats
                    ADD COLUMN summary TEXT NOT NULL DEFAULT ''
                    """
                )

            if "summary_through_message_id" not in chat_columns:
                connection.execute(
                    """
                    ALTER TABLE chats
                    ADD COLUMN summary_through_message_id
                    INTEGER NOT NULL DEFAULT 0
                    """
                )

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id TEXT NOT NULL,
                    role TEXT NOT NULL
                        CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(chat_id)
                        REFERENCES chats(id)
                        ON DELETE CASCADE
                )
                """
            )

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_chat_messages_chat_id
                ON chat_messages(chat_id, id)
                """
            )

    def create_chat(self, title: str = "New Chat") -> str:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Chat title must not be empty.")

        title = title.strip()[:self.MAX_TITLE_LENGTH]
        chat_id = str(uuid.uuid4())

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO chats (id, title)
                VALUES (?, ?)
                """,
                (chat_id, title),
            )

        return chat_id

    def add_message(
        self,
        chat_id: str,
        role: str,
        content: str,
    ) -> int:
        if not isinstance(chat_id, str) or not chat_id.strip():
            raise ValueError("Invalid chat ID.")

        if role not in self.VALID_ROLES:
            raise ValueError("Invalid message role.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content must not be empty.")

        content = content.strip()

        if len(content) > self.MAX_MESSAGE_LENGTH:
            raise ValueError("Message exceeds the maximum length.")

        with self._connect() as connection:
            chat = connection.execute(
                "SELECT id FROM chats WHERE id = ?",
                (chat_id,),
            ).fetchone()

            if chat is None:
                raise ValueError("Chat does not exist.")

            if connection.is_postgres:
                cursor = connection.execute(
                    """
                    INSERT INTO chat_messages (chat_id, role, content)
                    VALUES (?, ?, ?)
                    RETURNING id
                    """,
                    (chat_id, role, content),
                )
                message_id = cursor.fetchone()["id"]

            else:
                cursor = connection.execute(
                    """
                    INSERT INTO chat_messages (chat_id, role, content)
                    VALUES (?, ?, ?)
                    """,
                    (chat_id, role, content),
                )
                message_id = cursor.lastrowid

            connection.execute(
                """
                UPDATE chats
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (chat_id,),
            )

            return int(message_id)

    def get_chats(self) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    c.id,
                    c.title,
                    c.created_at,
                    c.updated_at,
                    COUNT(m.id) AS message_count
                FROM chats AS c
                LEFT JOIN chat_messages AS m
                    ON m.chat_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC, c.id DESC
                """
            ).fetchall()

        return [dict(row) for row in rows]

    def get_messages(self, chat_id: str) -> list[dict]:
        with self._connect() as connection:
            chat = connection.execute(
                "SELECT id FROM chats WHERE id = ?",
                (chat_id,),
            ).fetchone()

            if chat is None:
                raise ValueError("Chat does not exist.")

            rows = connection.execute(
                """
                SELECT id, chat_id, role, content, created_at
                FROM chat_messages
                WHERE chat_id = ?
                ORDER BY id ASC
                """,
                (chat_id,),
            ).fetchall()

        return [dict(row) for row in rows]

    def get_chat_summary(self, chat_id: str) -> dict:
        """Return a chat's saved summary and coverage position."""

        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT summary, summary_through_message_id
                FROM chats
                WHERE id = ?
                """,
                (chat_id,),
            ).fetchone()

        if row is None:
            raise ValueError("Chat does not exist.")

        return {
            "summary": row["summary"],
            "through_message_id": row[
                "summary_through_message_id"
            ],
        }

    def update_chat_summary(
        self,
        chat_id: str,
        summary: str,
        through_message_id: int,
    ) -> bool:
        """Save a summary and the last message it covers."""

        if not isinstance(summary, str):
            raise ValueError("Summary must be a string.")

        if (
            not isinstance(through_message_id, int)
            or through_message_id < 0
        ):
            raise ValueError("Invalid summary message position.")

        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE chats
                SET summary = ?,
                    summary_through_message_id = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (summary.strip(), through_message_id, chat_id),
            )

            return cursor.rowcount > 0

    def rename_chat(self, chat_id: str, title: str) -> bool:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Chat title must not be empty.")

        title = title.strip()[:self.MAX_TITLE_LENGTH]

        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE chats
                SET title = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (title, chat_id),
            )

            return cursor.rowcount > 0

    def delete_chat(self, chat_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM chats WHERE id = ?",
                (chat_id,),
            )

            return cursor.rowcount > 0
