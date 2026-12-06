
import unittest
from unittest.mock import MagicMock

from agents.agent_coordinator import AgentCoordinator


class TestAgentCoordinator(unittest.TestCase):

    def setUp(self):
        self.router = MagicMock()

        self.research_agent = MagicMock()
        self.coding_agent = MagicMock()
        self.analysis_agent = MagicMock()
        self.general_agent = MagicMock()

        self.research_agent.execute.return_value = {
            "status": "success",
            "answer": "Research completed.",
            "sources": [{"title": "Python"}],
        }

        self.coding_agent.execute.return_value = {
            "status": "success",
            "answer": "Code generated.",
        }

        self.analysis_agent.execute.return_value = {
            "status": "success",
            "answer": "Analysis completed.",
        }

        self.general_agent.execute.return_value = {
            "status": "success",
            "answer": "Hello!",
        }

        self.coordinator = AgentCoordinator(
            task_router=self.router,
            research_agent=self.research_agent,
            coding_agent=self.coding_agent,
            analysis_agent=self.analysis_agent,
            general_agent=self.general_agent,
        )

    def test_research_task_is_dispatched(self):
        self.router.route.return_value = "research"

        result = self.coordinator.execute("Research Python")

        self.research_agent.execute.assert_called_once_with(
            "Research Python"
        )
        self.assertEqual(result["agent"], "research")
        self.assertEqual(result["status"], "success")

    def test_coding_task_is_dispatched(self):
        self.router.route.return_value = "coding"

        result = self.coordinator.execute("Write Python code")

        self.coding_agent.execute.assert_called_once_with(
            "Write Python code"
        )
        self.assertEqual(result["agent"], "coding")

    def test_analysis_task_is_dispatched(self):
        self.router.route.return_value = "analysis"

        result = self.coordinator.execute("Analyze this report")

        self.analysis_agent.execute.assert_called_once_with(
            "Analyze this report"
        )
        self.assertEqual(result["agent"], "analysis")

    def test_general_task_is_dispatched(self):
        self.router.route.return_value = "general"

        result = self.coordinator.execute("Hello JARVIS")

        self.general_agent.execute.assert_called_once_with(
            "Hello JARVIS"
        )
        self.assertEqual(result["agent"], "general")

    def test_task_is_trimmed_before_routing(self):
        self.router.route.return_value = "general"

        self.coordinator.execute("  Hello JARVIS  ")

        self.router.route.assert_called_once_with("Hello JARVIS")
        self.general_agent.execute.assert_called_once_with(
            "Hello JARVIS"
        )

    def test_research_sources_are_preserved(self):
        self.router.route.return_value = "research"

        result = self.coordinator.execute("Research Python")

        self.assertEqual(
            result["sources"],
            [{"title": "Python"}],
        )

    def test_empty_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.coordinator.execute("")

    def test_whitespace_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.coordinator.execute("   ")

    def test_non_string_task_is_rejected(self):
        with self.assertRaises(ValueError):
            self.coordinator.execute(123)

    def test_task_over_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            self.coordinator.execute("A" * 10001)

    def test_unsupported_route_is_rejected(self):
        self.router.route.return_value = "unknown"

        with self.assertRaises(ValueError):
            self.coordinator.execute("Test task")

    def test_non_dictionary_agent_result_is_rejected(self):
        self.router.route.return_value = "general"
        self.general_agent.execute.return_value = "Invalid result"

        with self.assertRaises(TypeError):
            self.coordinator.execute("Hello")

    def test_agent_exception_is_propagated(self):
        self.router.route.return_value = "coding"
        self.coding_agent.execute.side_effect = RuntimeError(
            "Agent execution failed"
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "Agent execution failed",
        ):
            self.coordinator.execute("Write Python code")

    def test_only_selected_agent_is_executed(self):
        self.router.route.return_value = "analysis"

        self.coordinator.execute("Analyze this report")

        self.analysis_agent.execute.assert_called_once()
        self.research_agent.execute.assert_not_called()
        self.coding_agent.execute.assert_not_called()
        self.general_agent.execute.assert_not_called()

    def test_conversation_summary_is_included_in_context(self):
        self.router.route.return_value = "general"

        conversation_history = [
            {
                "role": "summary",
                "content": "Project name is JARVIS AI, built using Python.",
            },
            {
                "role": "user",
                "content": "My project name is JARVIS AI.",
            },
        ]

        self.coordinator.execute(
            "What is my project name?",
            conversation_history=conversation_history,
        )

        contextual_task = self.general_agent.execute.call_args[0][0]

        self.assertIn("CONVERSATION SUMMARY:", contextual_task)
        self.assertIn("Project name is JARVIS AI", contextual_task)
        self.assertIn("What is my project name?", contextual_task)


if __name__ == "__main__":
    unittest.main()
