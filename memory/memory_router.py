
import re

from memory.memory_manager import MemoryManager


class MemoryCommandHandler:
    """Recognize and execute English and Roman Urdu memory commands."""

    def __init__(
        self,
        memory: MemoryManager | None = None,
    ) -> None:
        self.memory = memory or MemoryManager()

    def handle(self, user_text: str) -> str | None:
        """Process a supported memory command."""

        if not isinstance(user_text, str) or not user_text.strip():
            return None

        command = user_text.strip()

        command = re.sub(
            r"^(?:hey\s+)?jarvis[\s,:-]*",
            "",
            command,
            flags=re.IGNORECASE,
        )

        command = command.strip(" \t.,!?")
        normalized = command.lower()

        # Do not intercept computer-control commands.
        computer_intents = (
            "mouse position",
            "screen size",
            "move mouse",
            "open notepad",
            "open calculator",
            "open visual studio code",
            "open vscode",
            "click",
            "type ",
            "press ",
        )

        if any(intent in normalized for intent in computer_intents):
            return None

        # Show all saved memories.
        english_show_commands = {
            "what do you remember",
            "show my memories",
            "list memories",
            "what do you know about me",
        }

        roman_urdu_show_commands = {
            "meri memories dikhao",
            "meri yaadein dikhao",
            "sab yaadein dikhao",
            "tumhe kya yaad hai",
            "mujhe kya yaad hai",
        }

        if normalized in english_show_commands:
            memories = self.memory.get_all()

            if not memories:
                return "I don't have any saved memories yet."

            lines = [
                f"{item['key']}: {item['value']}"
                for item in memories
            ]

            return "Here is what I remember:\n" + "\n".join(lines)

        if normalized in roman_urdu_show_commands:
            memories = self.memory.get_all()

            if not memories:
                return "Abhi meri memory mein kuch bhi save nahi hai."

            lines = [
                f"{item['key']}: {item['value']}"
                for item in memories
            ]

            return "Mujhe ye baatein yaad hain:\n" + "\n".join(lines)

        # Forget a saved memory.
        forget_match = re.fullmatch(
            r"(?:forget|delete|remove)\s+(?:my\s+)?(.+)",
            command,
            flags=re.IGNORECASE,
        )

        if forget_match:
            key = forget_match.group(1).strip(" .!?")

            if self.memory.delete(key):
                return f"I have forgotten your {key}."

            return f"I couldn't find a saved memory for {key}."

        roman_forget_match = re.fullmatch(
            r"(.+?)\s+(?:bhool jao|bhula do)",
            command,
            flags=re.IGNORECASE,
        )

        if roman_forget_match:
            key = roman_forget_match.group(1).strip(" .!?")

            key = re.sub(
                r"^(?:mera|meri)\s+",
                "",
                key,
                flags=re.IGNORECASE,
            )

            if self.memory.delete(key):
                return f"Theek hai, main ne {key} bhula diya hai."

            return f"Mujhe {key} ki koi saved memory nahi mili."

        # Update an existing memory.
        update_match = re.fullmatch(
            r"(?:update|change)\s+(?:my\s+)?(.+?)\s+to\s+(.+)",
            command,
            flags=re.IGNORECASE,
        )

        if update_match:
            key = update_match.group(1).strip()
            value = update_match.group(2).strip(" .!?")

            if not self.memory.get(key):
                return f"I couldn't find an existing memory for {key}."

            self.memory.save(key, value)
            return f"I have updated your {key} to {value}."

        roman_update_match = re.fullmatch(
            r"(.+?)\s+ko\s+(.+?)\s+(?:set|update)\s+karo",
            command,
            flags=re.IGNORECASE,
        )

        if roman_update_match:
            key = roman_update_match.group(1).strip()
            value = roman_update_match.group(2).strip(" .!?")

            key = re.sub(
                r"^(?:mera|meri)\s+",
                "",
                key,
                flags=re.IGNORECASE,
            )

            if not self.memory.get(key):
                return f"Mujhe {key} ki pehle se saved memory nahi mili."

            self.memory.save(key, value)
            return f"Theek hai, main ne {key} ko {value} se update kar diya hai."

        # Retrieve one saved memory.
        retrieve_match = re.fullmatch(
            r"(?:what is|do you remember)\s+(?:my\s+)?(.+)",
            command,
            flags=re.IGNORECASE,
        )

        if retrieve_match:
            key = retrieve_match.group(1).strip(" .!?")
            value = self.memory.get(key)

            if value is None:
                return f"I don't have a saved memory for {key}."

            return f"Your {key} is {value}."

        roman_retrieve_match = re.fullmatch(
            r"(?:mera|meri)\s+(.+?)\s+kya hai",
            command,
            flags=re.IGNORECASE,
        )

        if roman_retrieve_match:
            key = roman_retrieve_match.group(1).strip(" .!?")
            value = self.memory.get(key)

            if value is None:
                return f"Mujhe {key} ke bare mein kuch yaad nahi hai."

            return f"Tumhara {key} {value} hai."

        roman_remember_retrieve_match = re.fullmatch(
            r"kya tumhe\s+(?:mera|meri)\s+(.+?)\s+yaad hai",
            command,
            flags=re.IGNORECASE,
        )

        if roman_remember_retrieve_match:
            key = roman_remember_retrieve_match.group(1).strip(" .!?")
            value = self.memory.get(key)

            if value is None:
                return f"Nahi, mujhe {key} ke bare mein kuch yaad nahi hai."

            return f"Haan, tumhara {key} {value} hai."

        # Save a memory using an explicit English command.
        save_match = re.fullmatch(
            r"(?:remember|save|store)(?:\s+that)?\s+"
            r"(?:my\s+)?(.+?)\s+(?:is|=)\s+(.+)",
            command,
            flags=re.IGNORECASE,
        )

        if save_match:
            key = save_match.group(1).strip()
            value = save_match.group(2).strip(" .!?")

            if not key or not value:
                return "Please provide both a memory name and value."

            if len(key) > 80 or len(value) > 500:
                return "The memory is too long to save."

            self.memory.save(key, value)
            return f"I'll remember that your {key} is {value}."

        # Save a memory using an explicit Roman Urdu command.
        roman_save_match = re.fullmatch(
            r"yaad rakho(?:\s+ke)?\s+"
            r"(?:(?:mera|meri)\s+)?(.+?)\s*=\s*(.+)",
            command,
            flags=re.IGNORECASE,
        )

        if roman_save_match:
            key = roman_save_match.group(1).strip()
            value = roman_save_match.group(2).strip(" .!?")

            if not key or not value:
                return "Memory ka naam aur value dono batayein."

            if len(key) > 80 or len(value) > 500:
                return "Ye memory save karne ke liye bohat lambi hai."

            self.memory.save(key, value)
            return f"Theek hai, main yaad rakhunga ke tumhara {key} {value} hai."

        # Save a direct English personal statement.
        direct_save_match = re.fullmatch(
            r"my\s+(.+?)\s+is\s+(.+)",
            command,
            flags=re.IGNORECASE,
        )

        if direct_save_match:
            key = direct_save_match.group(1).strip()
            value = direct_save_match.group(2).strip(" .!?")

            if len(key) > 80 or len(value) > 500:
                return "The memory is too long to save."

            self.memory.save(key, value)
            return f"I'll remember that your {key} is {value}."

        # Save a direct Roman Urdu personal statement with "=".
        roman_direct_save_match = re.fullmatch(
            r"(?:(?:mera|meri)\s+)?(.+?)\s*=\s*(.+)",
            command,
            flags=re.IGNORECASE,
        )

        if roman_direct_save_match:
            key = roman_direct_save_match.group(1).strip()
            value = roman_direct_save_match.group(2).strip(" .!?")

            if len(key) > 80 or len(value) > 500:
                return "Memory ka naam aur value dono batayein."

            self.memory.save(key, value)
            return f"Theek hai, main yaad rakhunga ke tumhara {key} {value} hai."

        return None
