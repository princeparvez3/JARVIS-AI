
from typing import Any

from agents.base_agent import BaseAgent
from core.llm_client import GeminiClient


class GeneralAssistantAgent(BaseAgent):
    """Handle general conversation and everyday assistance."""

    name = "general"

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
    ) -> None:
        self.gemini_client = gemini_client

    def execute(self, task: str) -> dict[str, Any]:
        """Execute a general assistant task using Gemini."""

        task = self.validate_task(task)

        if self.gemini_client is None:
            return {
                "status": "gemini_unavailable",
                "agent": self.name,
                "answer": (
                    "General Assistant cannot respond because "
                    "Gemini is unavailable."
                ),
            }

        prompt = (
            "You are JARVIS, a helpful personal AI assistant.\n\n"
            "Your responsibilities:\n"
            "1. Answer general questions clearly and accurately.\n"
            "2. Help with everyday tasks and explanations.\n"
            "3. Understand the user's intent and provide useful answers.\n"
            "4. Keep answers concise unless detail is requested.\n"
            "5. Do not invent facts or pretend to have performed actions.\n"
            "6. Clearly communicate uncertainty when necessary.\n"
            "7. Never expose API keys, passwords, or private information.\n"
            "8. Reply naturally in Roman Urdu by default.\n"
            "9. Keep technical terms in English where appropriate.\n"
            "10. Follow explicit user language preferences.\n\n"
            f"User message:\n{task}\n\n"
            "Respond helpfully and naturally."
        )

        try:
            answer = self.gemini_client.generate_response(prompt)

            if not answer or not answer.strip():
                raise RuntimeError(
                    "Gemini returned an empty assistant response."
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
                    "General Assistant could not complete the task: "
                    f"{type(exc).__name__}: {exc}"
                ),
            }
