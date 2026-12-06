
import tempfile
import unittest
from pathlib import Path

from memory.memory_manager import MemoryManager
from memory.memory_router import MemoryCommandHandler


class TestMemoryCommandHandler(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()

        database_path = (
            Path(self.temp_directory.name) / "test_memory.db"
        )

        self.memory = MemoryManager(database_path)
        self.router = MemoryCommandHandler(self.memory)

    def tearDown(self):
        self.temp_directory.cleanup()

    # English memory tests

    def test_save_memory(self):
        result = self.router.handle(
            "Remember that my favorite color is blue"
        )

        self.assertEqual(
            result,
            "I'll remember that your favorite color is blue.",
        )
        self.assertEqual(
            self.memory.get("favorite color"),
            "blue",
        )

    def test_retrieve_memory(self):
        self.memory.save("favorite color", "blue")

        result = self.router.handle(
            "What is my favorite color?"
        )

        self.assertEqual(
            result,
            "Your favorite color is blue.",
        )

    def test_update_memory(self):
        self.memory.save("favorite color", "blue")

        result = self.router.handle(
            "Update my favorite color to green"
        )

        self.assertEqual(
            result,
            "I have updated your favorite color to green.",
        )
        self.assertEqual(
            self.memory.get("favorite color"),
            "green",
        )

    def test_update_missing_memory(self):
        result = self.router.handle(
            "Update my favorite color to green"
        )

        self.assertEqual(
            result,
            "I couldn't find an existing memory for favorite color.",
        )

    def test_forget_memory(self):
        self.memory.save("favorite color", "blue")

        result = self.router.handle(
            "Forget my favorite color"
        )

        self.assertEqual(
            result,
            "I have forgotten your favorite color.",
        )
        self.assertIsNone(
            self.memory.get("favorite color")
        )

    def test_forget_missing_memory(self):
        result = self.router.handle(
            "Forget my favorite color"
        )

        self.assertEqual(
            result,
            "I couldn't find a saved memory for favorite color.",
        )

    def test_show_all_memories(self):
        self.memory.save("favorite color", "blue")
        self.memory.save("favorite food", "pizza")

        result = self.router.handle("What do you remember?")

        self.assertIn("favorite color: blue", result)
        self.assertIn("favorite food: pizza", result)

    def test_show_empty_memories(self):
        result = self.router.handle("Show my memories")

        self.assertEqual(
            result,
            "I don't have any saved memories yet.",
        )

    def test_unrecognized_command(self):
        result = self.router.handle("How are you?")

        self.assertIsNone(result)

    def test_conversation_summary_question_is_not_memory_command(self):
        result = self.router.handle(
            "What is the summary of our project now?"
        )

        self.assertIsNone(result)

    def test_personal_memory_question_is_still_recognized(self):
        self.memory.save("project name", "JARVIS AI")

        result = self.router.handle(
            "What is my project name?"
        )

        self.assertEqual(
            result,
            "Your project name is JARVIS AI.",
        )

    def test_jarvis_prefix(self):
        result = self.router.handle(
            "Hey Jarvis, remember that my favorite color is blue"
        )

        self.assertEqual(
            self.memory.get("favorite color"),
            "blue",
        )

    def test_direct_personal_statement(self):
        result = self.router.handle(
            "My favorite food is pizza"
        )

        self.assertEqual(
            self.memory.get("favorite food"),
            "pizza",
        )

    # Roman Urdu memory tests

    def test_roman_urdu_save_memory(self):
        result = self.router.handle(
            "Yaad rakho favorite color = blue"
        )

        self.assertEqual(
            result,
            "Theek hai, main yaad rakhunga ke tumhara favorite color blue hai.",
        )
        self.assertEqual(
            self.memory.get("favorite color"),
            "blue",
        )

    def test_roman_urdu_retrieve_memory(self):
        self.memory.save("favorite color", "blue")

        result = self.router.handle(
            "Mera favorite color kya hai?"
        )

        self.assertEqual(
            result,
            "Tumhara favorite color blue hai.",
        )

    def test_roman_urdu_update_memory(self):
        self.memory.save("favorite color", "blue")

        result = self.router.handle(
            "favorite color ko green set karo"
        )

        self.assertEqual(
            result,
            "Theek hai, main ne favorite color ko green se update kar diya hai.",
        )
        self.assertEqual(
            self.memory.get("favorite color"),
            "green",
        )

    def test_roman_urdu_forget_memory(self):
        self.memory.save("favorite color", "blue")

        result = self.router.handle(
            "favorite color bhool jao"
        )

        self.assertEqual(
            result,
            "Theek hai, main ne favorite color bhula diya hai.",
        )
        self.assertIsNone(
            self.memory.get("favorite color")
        )

    def test_roman_urdu_show_memories(self):
        self.memory.save("favorite color", "blue")

        result = self.router.handle(
            "Meri memories dikhao"
        )

        self.assertIn(
            "Mujhe ye baatein yaad hain:",
            result,
        )
        self.assertIn("favorite color: blue", result)

    def test_roman_urdu_show_empty_memories(self):
        result = self.router.handle(
            "Meri yaadein dikhao"
        )

        self.assertEqual(
            result,
            "Abhi meri memory mein kuch bhi save nahi hai.",
        )

    def test_roman_urdu_jarvis_prefix(self):
        result = self.router.handle(
            "Hey Jarvis, yaad rakho mera favorite food = pizza"
        )

        self.assertEqual(
            self.memory.get("favorite food"),
            "pizza",
        )
        self.assertIn("Theek hai", result)


if __name__ == "__main__":
    unittest.main()
