
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

from memory.chat_history_manager import ChatHistoryManager
from memory.memory_manager import MemoryManager
from memory.database import connect_database


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQLITE_PATH = PROJECT_ROOT / "data" / "jarvis_memory.db"


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")

    database_url = os.getenv("JARVIS_DATABASE_URL", "").strip()

    if not database_url:
        raise RuntimeError(
            "JARVIS_DATABASE_URL is missing from the environment."
        )

    if not SQLITE_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found: {SQLITE_PATH}"
        )

    # Select PostgreSQL only inside this migration process.
    os.environ["JARVIS_DATABASE_BACKEND"] = "postgres"

    # Initialize all PostgreSQL tables and schema migrations.
    ChatHistoryManager(SQLITE_PATH)
    MemoryManager(SQLITE_PATH)

    source = sqlite3.connect(
        f"file:{SQLITE_PATH.resolve().as_posix()}?mode=ro",
        uri=True,
    )
    source.row_factory = sqlite3.Row

    try:
        chats = source.execute(
            """
            SELECT id, title, created_at, updated_at,
                   summary, summary_through_message_id
            FROM chats
            ORDER BY created_at, id
            """
        ).fetchall()

        messages = source.execute(
            """
            SELECT id, chat_id, role, content, created_at
            FROM chat_messages
            ORDER BY id
            """
        ).fetchall()

        memories = source.execute(
            """
            SELECT id, key, value, created_at, updated_at,
                   category, importance, access_count,
                   last_accessed_at
            FROM memories
            ORDER BY id
            """
        ).fetchall()

    finally:
        source.close()

    # Copy all records in one PostgreSQL transaction.
    with connect_database(SQLITE_PATH) as target:

        for row in chats:
            target.execute(
                """
                INSERT INTO chats (
                    id, title, created_at, updated_at,
                    summary, summary_through_message_id
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT (id) DO NOTHING
                """,
                tuple(row),
            )

        for row in messages:
            target.execute(
                """
                INSERT INTO chat_messages (
                    id, chat_id, role, content, created_at
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (id) DO NOTHING
                """,
                tuple(row),
            )

        for row in memories:
            target.execute(
                """
                INSERT INTO memories (
                    id, key, value, created_at, updated_at,
                    category, importance, access_count,
                    last_accessed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (key) DO NOTHING
                """,
                tuple(row),
            )

        # Keep the auto-increment sequence aligned with migrated IDs.
        target.execute(
            """
            SELECT setval(
                pg_get_serial_sequence('chat_messages', 'id'),
                COALESCE(MAX(id), 1),
                MAX(id) IS NOT NULL
            )
            FROM chat_messages
            """
        )

        target.execute(
            """
            SELECT setval(
                pg_get_serial_sequence('memories', 'id'),
                COALESCE(MAX(id), 1),
                MAX(id) IS NOT NULL
            )
            FROM memories
            """
        )

    print("NEON MIGRATION COMPLETED")
    print(f"Chats in SQLite: {len(chats)}")
    print(f"Messages in SQLite: {len(messages)}")
    print(f"Memories in SQLite: {len(memories)}")
    print("Original SQLite database was not modified.")


if __name__ == "__main__":
    main()
