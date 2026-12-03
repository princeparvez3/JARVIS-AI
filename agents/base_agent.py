
from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """Common interface for all JARVIS specialist agents."""

    name: str = "base_agent"

    @abstractmethod
    def execute(self, task: str) -> dict[str, Any]:
        """Execute a task and return a standardized result."""
        raise NotImplementedError

    @staticmethod
    def validate_task(task: str) -> str:
        """Validate and normalize a task."""
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task must be a non-empty string.")

        task = task.strip()

        if len(task) > 10000:
            raise ValueError("Task cannot exceed 10000 characters.")

        return task
