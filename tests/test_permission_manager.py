
import unittest
from unittest.mock import Mock

from tools.permission_manager import PermissionManager


class TestPermissionManager(unittest.TestCase):

    def test_read_only_action_is_allowed(self):
        manager = PermissionManager()

        self.assertTrue(
            manager.request_permission("get_screen_size")
        )

    def test_mouse_position_is_allowed_without_confirmation(self):
        manager = PermissionManager()

        self.assertTrue(
            manager.request_permission("get_mouse_position")
        )

    def test_sensitive_action_requires_confirmation(self):
        manager = PermissionManager()

        self.assertFalse(
            manager.request_permission("open_app")
        )

    def test_browser_actions_require_confirmation(self):
        manager = PermissionManager()

        browser_actions = (
            "browser_read_page",
            "browser_click",
            "browser_type",
            "browser_scroll",
        )

        for action in browser_actions:
            with self.subTest(action=action):
                self.assertFalse(
                    manager.request_permission(action)
                )

    def test_move_path_requires_confirmation(self):
        manager = PermissionManager()

        self.assertFalse(
            manager.request_permission("move_path")
        )

    def test_rename_path_requires_confirmation(self):
        manager = PermissionManager()

        self.assertFalse(
            manager.request_permission("rename_path")
        )

    def test_delete_path_requires_confirmation(self):
        manager = PermissionManager()

        self.assertFalse(
            manager.request_permission("delete_path")
        )

    def test_explicit_approval_is_accepted(self):
        callback = Mock(return_value=True)
        manager = PermissionManager(callback)

        result = manager.request_permission(
            "open_app",
            "Open Notepad",
        )

        self.assertTrue(result)
        callback.assert_called_once()

    def test_explicit_rejection_is_denied(self):
        callback = Mock(return_value=False)
        manager = PermissionManager(callback)

        self.assertFalse(
            manager.request_permission("click_mouse")
        )

    def test_non_boolean_approval_is_denied(self):
        callback = Mock(return_value=1)
        manager = PermissionManager(callback)

        self.assertFalse(
            manager.request_permission("type_text")
        )

    def test_callback_exception_is_denied(self):
        callback = Mock(side_effect=RuntimeError("Confirmation failed"))
        manager = PermissionManager(callback)

        self.assertFalse(
            manager.request_permission("press_key")
        )

    def test_unknown_action_is_denied(self):
        callback = Mock(return_value=True)
        manager = PermissionManager(callback)

        self.assertFalse(
            manager.request_permission("delete_files")
        )

        callback.assert_not_called()

    def test_invalid_action_is_denied(self):
        manager = PermissionManager(Mock(return_value=True))

        self.assertFalse(manager.request_permission(""))
        self.assertFalse(manager.request_permission(None))

    def test_non_string_description_is_denied(self):
        callback = Mock(return_value=True)
        manager = PermissionManager(callback)

        self.assertFalse(
            manager.request_permission("open_app", 123)
        )

        callback.assert_not_called()

    def test_confirmation_receives_action_details(self):
        callback = Mock(return_value=True)
        manager = PermissionManager(callback)

        manager.request_permission(
            "type_text",
            "Type Hello in Notepad",
        )

        prompt = callback.call_args.args[0]

        self.assertIn("type_text", prompt)
        self.assertIn("Type Hello in Notepad", prompt)


if __name__ == "__main__":
    unittest.main()
