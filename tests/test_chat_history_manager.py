
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from memory.chat_history_manager import ChatHistoryManager


class TestChatHistoryManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test.db"
        self.manager = ChatHistoryManager(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_create_chat(self):
        chat_id = self.manager.create_chat("Test Chat")

        self.assertTrue(chat_id)
        chats = self.manager.get_chats()

        self.assertEqual(len(chats), 1)
        self.assertEqual(chats[0]["title"], "Test Chat")
        self.assertEqual(chats[0]["message_count"], 0)

    def test_create_chat_rejects_empty_title(self):
        with self.assertRaises(ValueError):
            self.manager.create_chat("   ")

    def test_add_and_restore_messages(self):
        chat_id = self.manager.create_chat()

        self.manager.add_message(chat_id, "user", "Hello JARVIS")
        self.manager.add_message(chat_id, "assistant", "Hello!")

        messages = self.manager.get_messages(chat_id)

        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["role"], "user")
        self.assertEqual(messages[0]["content"], "Hello JARVIS")
        self.assertEqual(messages[1]["role"], "assistant")
        self.assertEqual(messages[1]["content"], "Hello!")

    def test_chat_message_count(self):
        chat_id = self.manager.create_chat()

        self.manager.add_message(chat_id, "user", "First")
        self.manager.add_message(chat_id, "assistant", "Second")

        chats = self.manager.get_chats()

        self.assertEqual(chats[0]["message_count"], 2)

    def test_invalid_role_is_rejected(self):
        chat_id = self.manager.create_chat()

        with self.assertRaises(ValueError):
            self.manager.add_message(chat_id, "system", "Invalid")

    def test_empty_message_is_rejected(self):
        chat_id = self.manager.create_chat()

        with self.assertRaises(ValueError):
            self.manager.add_message(chat_id, "user", "   ")

    def test_message_length_limit(self):
        chat_id = self.manager.create_chat()
        long_message = "x" * (
            ChatHistoryManager.MAX_MESSAGE_LENGTH + 1
        )

        with self.assertRaises(ValueError):
            self.manager.add_message(
                chat_id,
                "user",
                long_message,
            )

    def test_add_message_to_missing_chat(self):
        with self.assertRaises(ValueError):
            self.manager.add_message(
                "missing-chat",
                "user",
                "Hello",
            )

    def test_rename_chat(self):
        chat_id = self.manager.create_chat("Old Title")

        result = self.manager.rename_chat(chat_id, "New Title")

        self.assertTrue(result)
        self.assertEqual(
            self.manager.get_chats()[0]["title"],
            "New Title",
        )

    def test_rename_missing_chat(self):
        self.assertFalse(
            self.manager.rename_chat("missing-chat", "New Title")
        )

    def test_rename_rejects_empty_title(self):
        chat_id = self.manager.create_chat()

        with self.assertRaises(ValueError):
            self.manager.rename_chat(chat_id, "   ")

    def test_delete_chat(self):
        chat_id = self.manager.create_chat("Delete Me")

        self.assertTrue(self.manager.delete_chat(chat_id))
        self.assertEqual(self.manager.get_chats(), [])

    def test_delete_missing_chat(self):
        self.assertFalse(self.manager.delete_chat("missing-chat"))

    def test_delete_chat_cascades_messages(self):
        chat_id = self.manager.create_chat()
        self.manager.add_message(chat_id, "user", "Hello")

        self.assertTrue(self.manager.delete_chat(chat_id))

        with closing(sqlite3.connect(self.database_path)) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM chat_messages"
            ).fetchone()[0]

        self.assertEqual(count, 0)

    def test_existing_memories_table_is_not_modified(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }

        self.assertIn("chats", tables)
        self.assertIn("chat_messages", tables)
        self.assertNotIn("memories", tables)


if __name__ == "__main__":
    unittest.main()
