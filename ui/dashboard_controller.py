
from typing import Any, Callable

from agents.agent_coordinator import AgentCoordinator
from agents.analysis_agent import AnalysisAgent
from agents.coding_agent import CodingAgent
from agents.general_agent import GeneralAssistantAgent
from agents.research_agent import ResearchAgent
from core.config import get_settings
from core.llm_client import GeminiClient
from memory.memory_manager import MemoryManager
from memory.memory_router import MemoryCommandHandler
from tools.command_router import CommandRouter
from tools.computer_controller import ComputerController
from tools.permission_manager import PermissionManager


class DashboardController:
    """Connect dashboard with AI, memory and computer-control tools."""

    def __init__(
        self,
        permission_callback: Callable[[str], bool] | None = None,
    ) -> None:
        self.settings = get_settings()
        self.gemini_client = None
        self.coordinator = None
        self.initialization_error = None

        # One shared memory manager and database.
        self.memory_manager = MemoryManager()
        self.memory_handler = MemoryCommandHandler(
            memory=self.memory_manager,
        )

        # Sensitive actions remain denied without explicit approval.
        self.permission_callback = permission_callback
        self.permission_manager = PermissionManager(
            confirmation_callback=permission_callback,
        )
        self.computer_controller = ComputerController(
            permission_manager=self.permission_manager,
        )
        self.command_router = CommandRouter(
            computer=self.computer_controller,
        )

        self._initialize_agents()

    def _initialize_agents(self) -> None:
        """Initialize Gemini and all existing specialist agents."""

        if self.settings.ai_provider != "gemini":
            self.initialization_error = (
                "Dashboard currently supports the Gemini provider only."
            )
            return

        if not self.settings.gemini_api_key:
            self.initialization_error = (
                "Gemini API key is not configured in the local .env file."
            )
            return

        try:
            self.gemini_client = GeminiClient(
                settings=self.settings,
            )

            research_agent = ResearchAgent(
                gemini_client=self.gemini_client,
            )
            coding_agent = CodingAgent(
                gemini_client=self.gemini_client,
            )
            analysis_agent = AnalysisAgent(
                gemini_client=self.gemini_client,
            )
            general_agent = GeneralAssistantAgent(
                gemini_client=self.gemini_client,
            )

            self.coordinator = AgentCoordinator(
                research_agent=research_agent,
                coding_agent=coding_agent,
                analysis_agent=analysis_agent,
                general_agent=general_agent,
            )

        except Exception as exc:
            self.gemini_client = None
            self.coordinator = None
            self.initialization_error = (
                f"{type(exc).__name__}: {exc}"
            )

    @property
    def is_ai_available(self) -> bool:
        return self.coordinator is not None

    @property
    def memory_count(self) -> int:
        """Return the number of saved memories."""

        return len(self.memory_manager.get_all())

    @property
    def security_status(self) -> str:
        """Describe the current computer-action protection."""

        if self.permission_callback is None:
            return "Protected: sensitive actions denied without approval."

        return "Protected: sensitive actions require confirmation."

    def get_status(self) -> dict[str, Any]:
        """Return safe dashboard status without exposing secrets."""

        return {
            "ai_available": self.is_ai_available,
            "provider": self.settings.ai_provider,
            "model": (
                self.settings.gemini_model
                if self.settings.ai_provider == "gemini"
                else "Not configured"
            ),
            "message": (
                "Gemini connected and agents initialized."
                if self.is_ai_available
                else self.initialization_error
            ),
            "memory_count": self.memory_count,
            "security_status": self.security_status,
        }

    def process_message(
        self,
        message: str,
        selected_agent: str = "auto",
    ) -> dict[str, Any]:
        """Route commands first, then use automatic or manual AI selection."""

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message must not be empty.")

        cleaned_message = message.strip()

        if len(cleaned_message) > 10000:
            raise ValueError("Message cannot exceed 10000 characters.")

        try:
            # Priority 1: Supported computer commands.
            computer_result = self.command_router.handle(
                cleaned_message,
            )

            if computer_result is not None:
                return {
                    "status": "computer_command",
                    "agent": "computer",
                    "answer": computer_result,
                    "sources": [],
                }

            # Priority 2: Never send unsupported computer intents to AI.
            if self.command_router.is_computer_intent(cleaned_message):
                return {
                    "status": "computer_command_unsupported",
                    "agent": "computer",
                    "answer": (
                        "This computer command is not supported. "
                        "Please use an approved command."
                    ),
                    "sources": [],
                }

            # Priority 3: Explicit memory commands.
            memory_result = self.memory_handler.handle(cleaned_message)

            if memory_result is not None:
                return {
                    "status": "memory_command",
                    "agent": "memory",
                    "answer": memory_result,
                    "sources": [],
                }

        except Exception as exc:
            return {
                "status": "processing_failed",
                "agent": None,
                "answer": (
                    f"JARVIS could not process this request: "
                    f"{type(exc).__name__}: {exc}"
                ),
                "sources": [],
            }

        # Priority 4: Normal AI request.
        if not self.is_ai_available:
            return {
                "status": "gemini_unavailable",
                "agent": None,
                "answer": (
                    "JARVIS AI is unavailable. "
                    f"{self.initialization_error}"
                ),
                "sources": [],
            }

        try:
            if not isinstance(selected_agent, str):
                raise ValueError("Invalid agent selection.")

            agent_name = selected_agent.strip().lower()

            if agent_name == "auto":
                result = self.coordinator.execute(cleaned_message)
            else:
                result = self.coordinator.execute(
                    cleaned_message,
                    agent_name=agent_name,
                )

            if not isinstance(result, dict):
                raise TypeError(
                    "Agent coordinator returned an invalid result."
                )

            result.setdefault("sources", [])
            return result

        except Exception as exc:
            return {
                "status": "processing_failed",
                "agent": None,
                "answer": (
                    f"JARVIS could not process this request: "
                    f"{type(exc).__name__}: {exc}"
                ),
                "sources": [],
            }
