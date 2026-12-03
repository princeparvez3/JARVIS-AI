
from agents.base_agent import BaseAgent


class TaskRouter:
    """Route English and Roman Urdu tasks to specialist agents."""

    RESEARCH_PREFIXES = (
        # English
        "research ",
        "research:",
        "search ",
        "search for ",
        "search the web",
        "search web",
        "web search",
        "look up ",
        "find ",
        "find latest",
        "latest ",
        "latest news",
        "latest information",
        "current ",
        "current news",
        "who is ",
        "what happened ",
        "what is happening ",
        "news about ",
        "developments in ",
        "developments about ",
        "sources for ",
        "give me sources",
        "get sources",
        # Roman Urdu
        "research karo",
        "search karo",
        "search kar ke ",
        "web par search ",
        "internet par search ",
        "latest news batao",
        "latest maloomat ",
        "aaj ki news ",
        "haal hi mein ",
        "khabrein batao",
        "khabar batao",
        "maloomat dhoondo",
        "maloomat talash karo",
        "sources do",
        "source do",
        "lookup karo",
        "find karo",
        "dhoondo ",
        "talash karo",
        "kis ne ",
        "kab hua ",
    )

    CODING_PREFIXES = (
        # English
        "write code",
        "write a program",
        "write a python program",
        "write a function",
        "write a python function",
        "write python code",
        "write python program",
        "create a python function",
        "create a python script",
        "write a script",
        "code ",
        "debug ",
        "fix bug",
        "fix this code",
        "review this code",
        "implement ",
        "build an app",
        "create a script",
        "python code",
        "javascript code",
        "sql query",
        "programming ",
        # Roman Urdu
        "code likho",
        "code likh ",
        "program likho",
        "function likho",
        "script likho",
        "script banao",
        "code banao",
        "python code banao",
        "bug fix karo",
        "error fix karo",
        "debug karo",
        "implement karo",
        "app banao",
        "application banao",
        "website banao",
        "function banao",
        "class banao",
        "program banao",
    )

    ANALYSIS_PREFIXES = (
        # English
        "analyze ",
        "analyse ",
        "evaluate ",
        "compare ",
        "assess ",
        "break down ",
        "summarize ",
        "summarise ",
        "summary of ",
        "pros and cons",
        "classify ",
        "analyze this dataset",
        # Roman Urdu
        "analysis karo",
        "analyse karo",
        "tajziya karo",
        "muqabla karo",
        "compare karo",
        "farq batao",
        "difference batao",
        "faide aur nuqsanat",
        "fawaid aur nuqsanat",
        "jaiza lo",
        "evaluate karo",
        "summary do",
        "khulasa karo",
        "classify karo",
        "data ka tajziya",
    )

    def route(self, task: str) -> str:
        """Identify the appropriate agent category."""

        task = BaseAgent.validate_task(task)
        normalized_task = task.lower().strip()

        if self._matches(normalized_task, self.RESEARCH_PREFIXES):
            return "research"

        if self._matches(normalized_task, self.CODING_PREFIXES):
            return "coding"

        if self._matches(normalized_task, self.ANALYSIS_PREFIXES):
            return "analysis"

        return "general"

    @staticmethod
    def _matches(task: str, prefixes: tuple[str, ...]) -> bool:
        """Check whether a task matches any configured prefix."""

        return any(task.startswith(prefix) for prefix in prefixes)
