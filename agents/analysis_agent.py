
from typing import Any

from agents.base_agent import BaseAgent
from core.llm_client import GeminiClient


class AnalysisAgent(BaseAgent):
    """Analyze information, compare options, and evaluate results."""

    name = "analysis"

    def __init__(
        self,
        gemini_client: GeminiClient | None = None,
    ) -> None:
        self.gemini_client = gemini_client

    def execute(self, task: str) -> dict[str, Any]:
        """Execute an analysis task using Gemini."""

        task = self.validate_task(task)

        if self.gemini_client is None:
            return {
                "status": "gemini_unavailable",
                "agent": self.name,
                "answer": (
                    "Analysis Agent cannot generate an analysis "
                    "because Gemini is unavailable."
                ),
            }

        prompt = (
            "You are JARVIS Analysis Agent, an analytical assistant.\n\n"
            "Your responsibilities:\n"
            "1. Analyze the information provided by the user.\n"
            "2. Compare options using clear criteria.\n"
            "3. Identify strengths, weaknesses, risks, and opportunities.\n"
            "4. Evaluate AI responses for accuracy, relevance, helpfulness, "
            "safety, clarity, and hallucinations when applicable.\n"
            "5. Prepare structured summaries and reports.\n"
            "6. Distinguish facts, assumptions, and opinions.\n"
            "7. Never invent missing data, statistics, or evidence.\n"
            "8. Clearly mention limitations when information is insufficient.\n"
            "9. Do not claim calculations or data processing were executed "
            "unless an actual tool performed them.\n"
            "10. Reply naturally in Roman Urdu by default, keeping "
            "technical terms in English where appropriate.\n\n"
            f"User's analysis task:\n{task}\n\n"
            "Provide a clear, structured, and evidence-conscious analysis."
        )

        try:
            answer = self.gemini_client.generate_response(prompt)

            if not answer or not answer.strip():
                raise RuntimeError(
                    "Gemini returned an empty analysis response."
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
                    "Analysis Agent could not complete the task: "
                    f"{type(exc).__name__}: {exc}"
                ),
            }
