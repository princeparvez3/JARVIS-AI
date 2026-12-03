
import os
import shutil
import subprocess
from pathlib import Path


class AppController:
    """Safely launch and close a small allow-list of Windows applications."""

    ALLOWED_APPS = {
        "notepad": ["notepad.exe"],
        "calculator": ["calc.exe"],
    }

    CLOSE_PROCESS_NAMES = {
        "notepad": "notepad.exe",
        "calculator": "CalculatorApp.exe",
        "vs code": "Code.exe",
        "vscode": "Code.exe",
        "visual studio code": "Code.exe",
    }

    def __init__(self) -> None:
        self.local_app_data = Path(
            os.environ.get("LOCALAPPDATA", "")
        )

        self.program_files = Path(
            os.environ.get("ProgramFiles", "")
        )

        self.start_menu_paths = [
            Path(os.environ.get("APPDATA", ""))
            / "Microsoft"
            / "Windows"
            / "Start Menu"
            / "Programs",
            Path(os.environ.get("PROGRAMDATA", ""))
            / "Microsoft"
            / "Windows"
            / "Start Menu"
            / "Programs",
        ]

    def discover_apps(self) -> list[dict]:
        """Discover installed applications from Windows Start Menu shortcuts."""

        discovered = {}

        for start_menu in self.start_menu_paths:
            if not start_menu.is_dir():
                continue

            try:
                shortcuts = start_menu.rglob("*.lnk")

                for shortcut in shortcuts:
                    try:
                        if not shortcut.is_file():
                            continue

                        app_name = shortcut.stem.strip()

                        if not app_name:
                            continue

                        normalized_name = app_name.casefold()

                        discovered.setdefault(
                            normalized_name,
                            {
                                "name": app_name,
                                "path": str(shortcut),
                            },
                        )

                    except OSError:
                        continue

            except OSError:
                continue

        return sorted(
            discovered.values(),
            key=lambda app: app["name"].casefold(),
        )

    def _get_command(self, app_name: str) -> list[str]:
        if not isinstance(app_name, str):
            raise TypeError("Application name must be a string.")

        name = app_name.strip().lower()

        if not name:
            raise ValueError("Application name cannot be empty.")

        if name in self.ALLOWED_APPS:
            return self.ALLOWED_APPS[name].copy()

        if name in {"vs code", "vscode", "visual studio code"}:
            candidates = []

            if str(self.local_app_data):
                candidates.append(
                    self.local_app_data
                    / "Programs"
                    / "Microsoft VS Code"
                    / "Code.exe"
                )

            if str(self.program_files):
                candidates.append(
                    self.program_files
                    / "Microsoft VS Code"
                    / "Code.exe"
                )

            code_on_path = shutil.which("code")

            if code_on_path:
                return [code_on_path]

            for candidate in candidates:
                if candidate.is_file():
                    return [str(candidate)]

            raise FileNotFoundError(
                "VS Code was not found. Install it or add 'code' to PATH."
            )

        raise ValueError(
            f"'{app_name}' is not an approved application."
        )

    def open_app(self, app_name: str) -> str:
        """Open an approved app or a discovered Start Menu shortcut."""

        if not isinstance(app_name, str):
            raise TypeError("Application name must be a string.")

        name = app_name.strip()

        if not name:
            raise ValueError("Application name cannot be empty.")

        try:
            command = self._get_command(name)

        except ValueError:
            normalized_name = name.casefold()

            matches = [
                app for app in self.discover_apps()
                if app["name"].casefold() == normalized_name
            ]

            if not matches:
                raise ValueError(
                    f"'{app_name}' was not found in installed applications."
                )

            shortcut_path = matches[0]["path"]

            try:
                os.startfile(shortcut_path)
            except OSError as exc:
                raise RuntimeError(
                    f"Windows could not launch {app_name}: {exc}"
                ) from exc

            return f"Opening {name}."

        try:
            subprocess.Popen(command, shell=False)

        except FileNotFoundError as exc:
            raise FileNotFoundError(
                f"Could not launch {name}. Check that it is installed."
            ) from exc

        except OSError as exc:
            raise RuntimeError(
                f"Windows could not launch {name}: {exc}"
            ) from exc

        return f"Opening {name}."

    def close_app(self, app_name: str) -> str:
        """Request graceful closure of an approved application."""

        if not isinstance(app_name, str):
            raise TypeError("Application name must be a string.")

        name = app_name.strip().lower()

        if not name:
            raise ValueError("Application name cannot be empty.")

        process_name = self.CLOSE_PROCESS_NAMES.get(name)

        if process_name is None:
            raise ValueError(
                f"'{app_name}' is not an approved application."
            )

        command = [
            "taskkill",
            "/IM",
            process_name,
            "/T",
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                shell=False,
                check=False,
            )

        except OSError as exc:
            raise RuntimeError(
                f"Windows could not close {app_name}: {exc}"
            ) from exc

        if result.returncode != 0:
            error = (result.stderr or result.stdout).strip()

            raise RuntimeError(
                f"Could not close {app_name}: {error}"
            )

        return f"Closing {app_name.strip()}."
