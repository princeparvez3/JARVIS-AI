
import unittest
from unittest.mock import MagicMock

from agents.coding_agent import CodingAgent


class TestCodingAgent(unittest.TestCase):

    def setUp(self):
        self.gemini_client = MagicMock()
        self.gemini_client.generate_response.return_value = (
            "Here is a Python function."
        )

        self.agent = CodingAgent(
            gemini_client=self.gemini_client,
        )

    def test_successful_coding_task(self):
        result = self.agent.execute(
            "Write a Python function to add two numbers."
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["agent"], "coding")
        self.assertIn("Python function", result["answer"])

    def test_gemini_receives_coding_prompt(self):
        self.agent.execute("Write a Python calculator.")

        prompt = (
            self.gemini_client.generate_response.call_args.args[0]
        )

        self.assertIn("JARVIS Coding Agent", prompt)
        self.assertIn("Python calculator", prompt)

    def test_task_is_trimmed(self):
        self.agent.execute("  Write Python code  ")

        prompt = (
            self.gemini_client.generate_response.call_args.args[0]
        )

        self.assertIn("Write Python code", prompt)

    def test_missing_gemini_returns_unavailable(self):
        agent = CodingAgent(gemini_client=None)

        result = agent.execute("Write Python code")

        self.assertEqual(result["status"], "gemini_unavailable")
        self.assertEqual(result["agent"], "coding")

    def test_gemini_failure_is_handled(self):
        self.gemini_client.generate_response.side_effect = (
            RuntimeError("Gemini unavailable")
        )

        result = self.agent.execute("Write Python code")

        self.assertEqual(result["status"], "generation_failed")
        self.assertEqual(result["agent"], "coding")
        self.assertIn("Gemini unavailable", result["answer"])

    def test_empty_gemini_response_is_handled(self):
        self.gemini_client.generate_response.return_value = "   "

        result = self.agent.execute("Write Python code")

        self.assertEqual(result["status"], "generation_failed")

    def test_empty_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.execute("")

    def test_whitespace_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.execute("   ")

    def test_non_string_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.execute(123)

    def test_task_over_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.execute("A" * 10001)


if __name__ == "__main__":
    unittest.main()
