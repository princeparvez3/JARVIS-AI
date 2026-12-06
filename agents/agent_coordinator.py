
from typing import Any

from agents.base_agent import BaseAgent
from agents.task_router import TaskRouter
from agents.research_agent import ResearchAgent
from agents.coding_agent import CodingAgent
from agents.analysis_agent import AnalysisAgent
from agents.general_agent import GeneralAssistantAgent


class AgentCoordinator:
    """Coordinate and execute tasks through specialist agents."""

    def __init__(
        self,
        task_router: TaskRouter | None = None,
        research_agent: ResearchAgent | None = None,
        coding_agent: CodingAgent | None = None,
        analysis_agent: AnalysisAgent | None = None,
        general_agent: GeneralAssistantAgent | None = None,
    ) -> None:

        self.task_router = task_router or TaskRouter()

        self.agents: dict[str, BaseAgent] = {
            "research": research_agent or ResearchAgent(),
            "coding": coding_agent or CodingAgent(),
            "analysis": analysis_agent or AnalysisAgent(),
            "general": general_agent or GeneralAssistantAgent(),
        }

    def execute(
        self,
        task: str,
        agent_name: str | None = None,
        conversation_history: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Execute a task using automatic routing or a manually selected agent."""

        task = BaseAgent.validate_task(task)

        # Route using only the current user message.
        if agent_name is None or agent_name == "auto":
            agent_name = self.task_router.route(task)

        if not isinstance(agent_name, str) or agent_name not in self.agents:
            raise ValueError(
                f"Unsupported agent route: {agent_name!r}"
            )

        selected_agent = self.agents[agent_name]

        # Add recent conversation context without exceeding the task limit.
        contextual_task = task

        if conversation_history:
            history_lines = []

            for item in conversation_history:
                if not isinstance(item, dict):
                    continue

                role = item.get("role")
                content = item.get("content")

                if (
                    role in ("summary", "user", "assistant")
                    and isinstance(content, str)
                    and content.strip()
                ):
                    if role == "summary":
                        label = "CONVERSATION SUMMARY"
                    else:
                        label = role.upper()

                    history_lines.append(
                        f"{label}: {content.strip()}"
                    )

            while history_lines:
                candidate = (
                    "Previous conversation context:\n"
                    + "\n".join(history_lines)
                    + "\n\nUse this history only to understand context "
                    "and follow-up references. Respond to the current "
                    "user message below.\n\n"
                    + "Current user message:\n"
                    + task
                )

                if len(candidate) <= 10000:
                    contextual_task = candidate
                    break

                history_lines.pop(0)

        result = selected_agent.execute(contextual_task)

        if not isinstance(result, dict):
            raise TypeError(
                f"Agent '{agent_name}' must return a dictionary."
            )

        normalized_result = dict(result)
        normalized_result["agent"] = agent_name

        return normalized_result
