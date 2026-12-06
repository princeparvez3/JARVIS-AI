
try:
    import pyautogui
except Exception:
    # Desktop automation may be unavailable in headless cloud environments.
    pyautogui = None


class DesktopController:
    """Provide safe desktop mouse and keyboard controls."""

    def __init__(self, duration: float = 0.5) -> None:
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise TypeError("Duration must be a number.")

        if duration < 0 or duration > 5:
            raise ValueError("Duration must be between 0 and 5 seconds.")

        self.duration = float(duration)

        if pyautogui is not None:
            # Emergency stop: move mouse to a screen corner.
            pyautogui.FAILSAFE = True

    @staticmethod
    def _require_desktop() -> None:
        if pyautogui is None:
            raise RuntimeError(
                "Desktop automation is unavailable in this environment. "
                "Run JARVIS on your local Windows computer to use this feature."
            )

    def get_screen_size(self) -> tuple[int, int]:
        """Return screen width and height."""
        self._require_desktop()

        size = pyautogui.size()
        return size.width, size.height

    def get_mouse_position(self) -> tuple[int, int]:
        """Return current mouse coordinates."""
        self._require_desktop()

        position = pyautogui.position()
        return position.x, position.y

    def _validate_coordinates(self, x: int, y: int) -> None:
        """Validate coordinates before desktop interaction."""
        if isinstance(x, bool) or not isinstance(x, int):
            raise TypeError("X coordinate must be an integer.")

        if isinstance(y, bool) or not isinstance(y, int):
            raise TypeError("Y coordinate must be an integer.")

        width, height = self.get_screen_size()

        if not (0 <= x < width and 0 <= y < height):
            raise ValueError("Coordinates are outside the screen.")

    def move_mouse(self, x: int, y: int) -> str:
        """Move mouse to a valid screen coordinate."""
        self._require_desktop()
        self._validate_coordinates(x, y)

        pyautogui.moveTo(x, y, duration=self.duration)

        return f"Mouse moved to ({x}, {y})."

    def click_mouse(
        self,
        x: int,
        y: int,
        button: str = "left",
        clicks: int = 1,
    ) -> str:
        """Click at validated coordinates."""
        self._require_desktop()
        self._validate_coordinates(x, y)

        if button not in {"left", "right"}:
            raise ValueError("Button must be 'left' or 'right'.")

        if isinstance(clicks, bool) or not isinstance(clicks, int):
            raise TypeError("Clicks must be an integer.")

        if clicks not in {1, 2}:
            raise ValueError("Only single or double clicks are allowed.")

        pyautogui.click(
            x=x,
            y=y,
            clicks=clicks,
            interval=0.2,
            button=button,
        )

        action = "Double-clicked" if clicks == 2 else "Clicked"
        return f"{action} at ({x}, {y}) with {button} button."

    def type_text(self, text: str) -> str:
        """Type plain text using the keyboard."""
        self._require_desktop()

        if not isinstance(text, str):
            raise TypeError("Text must be a string.")

        if not text.strip():
            raise ValueError("Text cannot be empty.")

        if len(text) > 1000:
            raise ValueError("Text cannot exceed 1000 characters.")

        pyautogui.write(text, interval=0.02)

        return f"Typed {len(text)} characters."

    def press_key(self, key: str) -> str:
        """Press one approved keyboard key."""
        self._require_desktop()

        if not isinstance(key, str):
            raise TypeError("Key must be a string.")

        key = key.strip().lower()

        allowed_keys = {
            "enter",
            "tab",
            "esc",
            "space",
            "backspace",
            "delete",
            "up",
            "down",
            "left",
            "right",
        }

        if key not in allowed_keys:
            raise ValueError("This keyboard key is not approved.")

        pyautogui.press(key)

        return f"Pressed {key}."
