
from collections.abc import Callable

from core.logger import setup_logger


class PermissionManager:
    """Require explicit user approval for sensitive computer actions."""

    CONFIRMATION_REQUIRED = frozenset({
        "open_app",
        "open_website",
        "browser_read_page",
        "browser_click",
        "browser_type",
        "browser_scroll",
        "close_app",
        "open_path",
        "copy_path",
        "move_path",
        "rename_path",
        "delete_path",
        "move_mouse",
        "click_mouse",
        "type_text",
        "press_key",
        "create_folder",
        "create_file",
        "write_file",
    })

    READ_ONLY_ACTIONS = frozenset({
        "get_screen_size",
        "get_mouse_position",
        "list_directory",
        "get_file_info",
        "read_file",
        "search_files",
        "search_file_contents",
        "search_project_code",
    })

    def __init__(
        self,
        confirmation_callback: Callable[[str], bool] | None = None,
    ) -> None:
        self.confirmation_callback = confirmation_callback
        self.logger = setup_logger()

    def request_permission(
        self,
        action: str,
        description: str = "",
    ) -> bool:
        """Authorize a known action, denying sensitive actions by default."""

        if not isinstance(action, str) or not action.strip():
            self.logger.warning("Permission denied: invalid action.")
            return False

        normalized_action = action.strip().lower()

        if normalized_action in self.READ_ONLY_ACTIONS:
            self.logger.info(
                "Read-only action allowed: %s",
                normalized_action,
            )
            return True

        if normalized_action not in self.CONFIRMATION_REQUIRED:
            self.logger.warning(
                "Permission denied: unrecognized action '%s'.",
                normalized_action,
            )
            return False

        if self.confirmation_callback is None:
            self.logger.warning(
                "Permission denied: no confirmation callback for '%s'.",
                normalized_action,
            )
            return False

        if not isinstance(description, str):
            self.logger.warning(
                "Permission denied: invalid description for '%s'.",
                normalized_action,
            )
            return False

        prompt = f"JARVIS wants to perform: {normalized_action}."

        if description.strip():
            prompt += f"\nDetails: {description.strip()}"

        try:
            approval = self.confirmation_callback(prompt)
        except Exception:
            self.logger.exception(
                "Permission callback failed for action: %s",
                normalized_action,
            )
            return False

        if approval is True:
            self.logger.info(
                "Permission approved for action: %s",
                normalized_action,
            )
            return True

        self.logger.warning(
            "Permission denied by user for action: %s",
            normalized_action,
        )
        return False
