
import tempfile
import unittest
from pathlib import Path

from memory.memory_manager import MemoryManager


class TestMemoryManager(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = (
            Path(self.temp_directory.name) / "test_memory.db"
        )
        self.memory = MemoryManager(database_path)

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_save_memory(self):
        result = self.memory.save("favorite_color", "Blue")

        self.assertEqual(result, "Memory saved: favorite_color.")
        self.assertEqual(
            self.memory.get("favorite_color"),
            "Blue",
        )

    def test_retrieve_missing_memory(self):
        self.assertIsNone(self.memory.get("unknown"))

    def test_update_existing_memory(self):
        self.memory.save("favorite_color", "Blue")
        self.memory.save("favorite_color", "Green")

        self.assertEqual(
            self.memory.get("favorite_color"),
            "Green",
        )

    def test_get_all_memories(self):
        self.memory.save("favorite_color", "Blue")
        self.memory.save("favorite_food", "Pizza")

        result = self.memory.get_all()

        self.assertEqual(
            result,
            [
                {"key": "favorite_color", "value": "Blue"},
                {"key": "favorite_food", "value": "Pizza"},
            ],
        )

    def test_delete_memory(self):
        self.memory.save("favorite_color", "Blue")

        result = self.memory.delete("favorite_color")

        self.assertTrue(result)
        self.assertIsNone(self.memory.get("favorite_color"))

    def test_delete_missing_memory(self):
        self.assertFalse(self.memory.delete("unknown"))


    def test_memory_persists_after_reinitialization(self):
        self.memory.save("favorite_color", "Blue")

        # Create a new MemoryManager using the same database.
        new_memory = MemoryManager(self.memory.database_path)

        self.assertEqual(
            new_memory.get("favorite_color"),
            "Blue",
        )


    def test_memory_key_is_case_insensitive(self):
        self.memory.save("Favorite_Color", "Blue")

        self.assertEqual(
            self.memory.get("FAVORITE_COLOR"),
            "Blue",
        )

    def test_empty_key_is_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.save("", "Blue")

    def test_empty_value_is_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.save("favorite_color", " ")

    def test_empty_retrieval_key_is_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.get(" ")

    def test_empty_deletion_key_is_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.delete("")


    def test_save_memory_with_metadata(self):
        self.memory.save(
            "favorite_color",
            "Blue",
            category="preferences",
            importance="high",
        )

        result = self.memory.search(
            "favorite_color",
            category="preferences",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["category"], "preferences")
        self.assertEqual(result[0]["importance"], "high")

    def test_update_preserves_existing_metadata(self):
        self.memory.save(
            "favorite_color",
            "Blue",
            category="preferences",
            importance="high",
        )

        self.memory.save("favorite_color", "Green")

        result = self.memory.search(
            "favorite_color",
            category="preferences",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["value"], "Green")
        self.assertEqual(result[0]["importance"], "high")

    def test_get_updates_access_statistics(self):
        self.memory.save("favorite_color", "Blue")

        self.assertEqual(
            self.memory.get("favorite_color"),
            "Blue",
        )

        result = self.memory.search("favorite_color")

        self.assertEqual(result[0]["access_count"], 1)
        self.assertIsNotNone(result[0]["last_accessed_at"])

    def test_search_ranks_high_importance_first(self):
        self.memory.save(
            "favorite color",
            "Blue",
            importance="high",
        )
        self.memory.save(
            "favorite food",
            "Pizza",
            importance="low",
        )

        result = self.memory.search("favorite")

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["key"], "favorite color")

    def test_search_filters_by_category(self):
        self.memory.save(
            "favorite color",
            "Blue",
            category="preferences",
        )
        self.memory.save(
            "favorite food",
            "Pizza",
            category="personal",
        )

        result = self.memory.search(
            "favorite",
            category="preferences",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["key"], "favorite color")

    def test_invalid_importance_is_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.save(
                "favorite_color",
                "Blue",
                importance="urgent",
            )

    def test_invalid_search_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.memory.search("favorite", limit=0)



if __name__ == "__main__":
    unittest.main()
