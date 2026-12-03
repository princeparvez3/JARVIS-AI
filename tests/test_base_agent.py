
import unittest

from agents.base_agent import BaseAgent


class ExampleAgent(BaseAgent):

    name = "example_agent"

    def execute(self, task: str) -> dict:
        task = self.validate_task(task)

        return {
            "status": "success",
            "agent": self.name,
            "answer": f"Processed: {task}",
        }


class TestBaseAgent(unittest.TestCase):

    def setUp(self):
        self.agent = ExampleAgent()

    def test_agent_executes_task(self):
        result = self.agent.execute("Hello JARVIS")

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["agent"], "example_agent")
        self.assertEqual(result["answer"], "Processed: Hello JARVIS")

    def test_task_is_trimmed(self):
        result = self.agent.execute("  Hello  ")

        self.assertEqual(result["answer"], "Processed: Hello")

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

    def test_base_agent_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            BaseAgent()


if __name__ == "__main__":
    unittest.main()
