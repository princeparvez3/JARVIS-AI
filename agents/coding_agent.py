
from typing import Any

from agents.base_agent import BaseAgent
from core.llm_client import GeminiClient


class CodingAgent(BaseAgent):
    """Handle programming, debugging, and code review tasks."""

    name = "coding"

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
    ) -> None:
        self.gemini_client = gemini_client

    def execute(self, task: str) -> dict[str, Any]:
        """Execute a coding task using Gemini."""

        task = self.validate_task(task)

        if self.gemini_client is None:
            return {
                "status": "gemini_unavailable",
                "agent": self.name,
                "answer": (
                    "Coding Agent cannot generate a response because "
                    "Gemini is unavailable."
                ),
            }

        prompt = (
            "You are JARVIS Coding Agent, an expert programming assistant.\n\n"
            "Your responsibilities:\n"
            "1. Generate correct and readable code.\n"
            "2. Explain code clearly when requested.\n"
            "3. Identify likely bugs and suggest fixes.\n"
            "4. Review code for errors, security issues, and maintainability.\n"
            "5. Prefer simple, practical, and maintainable solutions.\n"
            "6. Never claim that code was executed or tested unless "
            "an execution tool actually verified it.\n"
            "7. Do not invent test results or successful execution.\n"
            "8. If essential information is missing, state your assumptions "
            "or ask for clarification.\n"
            "9. Never expose API keys, passwords, or other secrets.\n"
            "10. Reply naturally in Roman Urdu by default, keeping "
            "programming terms and code in English.\n\n"
            f"User's coding task:\n{task}\n\n"
            "Provide a useful and technically accurate response."
        )

        try:
            answer = self.gemini_client.generate_response(prompt)

            if not answer or not answer.strip():
                raise RuntimeError(
                    "Gemini returned an empty coding response."
                )

            return {
                "status": "success",
                "agent": self.name,
                "answer": answer.strip(),
            }

        except Exception as exc:
            return {
                "status": "generation_failed",
                "agent": self.name,
                "answer": (
                    "Coding Agent could not complete the task: "
                    f"{type(exc).__name__}: {exc}"
                ),
            }
