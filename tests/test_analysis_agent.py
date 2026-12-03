
import unittest
from unittest.mock import MagicMock

from agents.analysis_agent import AnalysisAgent


class TestAnalysisAgent(unittest.TestCase):

    def setUp(self):
        self.gemini_client = MagicMock()
        self.gemini_client.generate_response.return_value = (
            "Analysis completed successfully."
        )

        self.agent = AnalysisAgent(
            gemini_client=self.gemini_client,
        )

    def test_successful_analysis(self):
        result = self.agent.execute(
            "Analyze these AI model evaluation results."
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["agent"], "analysis")
        self.assertIn("Analysis completed", result["answer"])

    def test_gemini_receives_analysis_prompt(self):
        self.agent.execute("Compare Python and JavaScript.")

        prompt = (
            self.gemini_client.generate_response.call_args.args[0]
        )

        self.assertIn("JARVIS Analysis Agent", prompt)
        self.assertIn("Compare Python and JavaScript", prompt)

    def test_task_is_trimmed(self):
        self.agent.execute("  Analyze this report  ")

        prompt = (
            self.gemini_client.generate_response.call_args.args[0]
        )

        self.assertIn("Analyze this report", prompt)

    def test_missing_gemini_returns_unavailable(self):
        agent = AnalysisAgent(gemini_client=None)

        result = agent.execute("Analyze this report")

        self.assertEqual(result["status"], "gemini_unavailable")
        self.assertEqual(result["agent"], "analysis")

    def test_gemini_failure_is_handled(self):
        self.gemini_client.generate_response.side_effect = (
            RuntimeError("Gemini unavailable")
        )

        result = self.agent.execute("Analyze this report")

        self.assertEqual(result["status"], "generation_failed")
        self.assertIn("Gemini unavailable", result["answer"])

    def test_empty_gemini_response_is_handled(self):
        self.gemini_client.generate_response.return_value = "   "

        result = self.agent.execute("Analyze this report")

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
