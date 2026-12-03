import os
import shutil
from datetime import datetime
from pathlib import Path


class FileManager:
    """Safely manage files and folders inside JARVIS workspace."""

    def __init__(self, workspace: str | Path | None = None):
        project_root = Path(__file__).resolve().parent.parent
        self.project_root = project_root

        self.workspace = Path(
            workspace if workspace is not None else project_root / "exports"
        ).resolve()

        self.workspace.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _is_sensitive_path(path: Path) -> bool:
        """Identify files that may contain secrets or credentials."""

        name = path.name.casefold()

        return (
            name.startswith(".env")
            or name in {
                "secrets.json",
                "credentials.json",
            }
        )

    def _resolve_path(
        self,
        relative_path: str = "",
        *,
        allow_root: bool = True,
    ) -> Path:
        """Resolve a relative path and prevent workspace escape."""

        if not isinstance(relative_path, str):
            raise ValueError("Path must be a string.")

        relative_path = relative_path.strip()

        if "\x00" in relative_path:
            raise ValueError("Invalid path.")

        candidate_input = Path(relative_path)

        if candidate_input.is_absolute():
            raise ValueError("Absolute paths are not allowed.")

        if candidate_input.drive or candidate_input.root:
            raise ValueError("Drive and root paths are not allowed.")

        if ".." in candidate_input.parts:
            raise ValueError("Parent directory traversal is not allowed.")

        if not relative_path:
            if not allow_root:
                raise ValueError(
                    "Workspace root is not allowed for this operation."
                )
            candidate = self.workspace
        else:
            candidate = self.workspace / candidate_input

        resolved = candidate.resolve()

        try:
            resolved.relative_to(self.workspace)
        except ValueError as exc:
            raise ValueError(
                "Path is outside the allowed workspace."
            ) from exc

        return resolved

    def list_directory(self, relative_path: str = "") -> list[dict]:
        """List files and folders inside the workspace."""

        directory = self._resolve_path(relative_path)

        if not directory.exists():
            raise FileNotFoundError("Directory does not exist.")

        if not directory.is_dir():
            raise NotADirectoryError(
                "The requested path is not a directory."
            )

        results = []

        for item in sorted(
            directory.iterdir(),
            key=lambda path: path.name.casefold(),
        ):
            resolved_item = self._resolve_path(
                str(item.relative_to(self.workspace))
            )
            if self._is_sensitive_path(resolved_item):
                continue

            if resolved_item.is_dir():
                item_type = "directory"
                size_bytes = None
            elif resolved_item.is_file():
                item_type = "file"
                size_bytes = resolved_item.stat().st_size
            else:
                item_type = "other"
                size_bytes = None

            results.append({
                "name": item.name,
                "type": item_type,
                "size_bytes": size_bytes,
            })

        return results

    def get_file_info(self, relative_path: str) -> dict:
        """Return basic information about an existing file or directory."""

        target = self._resolve_path(relative_path, allow_root=False)

        if not target.exists():
            raise FileNotFoundError(
                "File or directory does not exist."
            )

        if target.is_file():
            item_type = "file"
            size_bytes = target.stat().st_size
        elif target.is_dir():
            item_type = "directory"
            size_bytes = None
        else:
            item_type = "other"
            size_bytes = None

        modified_at = datetime.fromtimestamp(
            target.stat().st_mtime
        ).astimezone().isoformat(timespec="seconds")

        return {
            "name": target.name,
            "type": item_type,
            "size_bytes": size_bytes,
            "modified_at": modified_at,
        }

    def open_path(self, relative_path: str) -> dict:
        """Open an existing file or folder inside the approved workspace."""

        if not isinstance(relative_path, str):
            raise TypeError("Path must be a string.")

        if not relative_path.strip():
            raise ValueError("Path cannot be empty.")

        target = self._resolve_path(relative_path, allow_root=False)

        if not target.exists():
            raise FileNotFoundError(
                f"File or folder not found: {relative_path}"
            )

        if self._is_sensitive_path(target):
            raise ValueError(
                "Sensitive files cannot be opened by JARVIS."
            )

        os.startfile(str(target))

        return {
            "path": str(target.relative_to(self.workspace)),
            "type": "folder" if target.is_dir() else "file",
            "message": f"Opened: {relative_path}",
        }


    def copy_path(
        self,
        source_path: str,
        destination_path: str,
    ) -> dict:
        """Copy a file or folder inside the approved workspace."""

        source = self._resolve_path(
            source_path,
            allow_root=False,
        )

        destination = self._resolve_path(
            destination_path,
            allow_root=False,
        )

        if not source.exists():
            raise FileNotFoundError("Source does not exist.")

        if (
            self._is_sensitive_path(source)
            or self._is_sensitive_path(destination)
        ):
            raise ValueError(
                "Sensitive files cannot be copied."
            )

        if not source.is_file() and not source.is_dir():
            raise ValueError("Unsupported source type.")

        if destination.exists():
            raise FileExistsError(
                "Destination already exists."
            )

        if not destination.parent.exists():
            raise FileNotFoundError(
                "Destination parent directory does not exist."
            )

        if not destination.parent.is_dir():
            raise NotADirectoryError(
                "Destination parent is not a directory."
            )

        if source.is_dir():
            try:
                destination.relative_to(source)
            except ValueError:
                pass
            else:
                raise ValueError(
                    "A folder cannot be copied inside itself."
                )

            for root, directories, files in os.walk(
                source,
                followlinks=False,
            ):
                for name in directories + files:
                    item = Path(root) / name

                    if self._is_sensitive_path(item):
                        raise ValueError(
                            "Folders containing sensitive files "
                            "cannot be copied."
                        )

                    if item.is_symlink():
                        raise ValueError(
                            "Folders containing symbolic links "
                            "cannot be copied."
                        )

            shutil.copytree(
                source,
                destination,
                symlinks=True,
            )

            item_type = "directory"

        else:
            if source.is_symlink():
                raise ValueError(
                    "Symbolic links cannot be copied."
                )

            shutil.copy2(source, destination)
            item_type = "file"

        return {
            "success": True,
            "source": str(
                source.relative_to(self.workspace)
            ),
            "destination": str(
                destination.relative_to(self.workspace)
            ),
            "type": item_type,
            "message": (
                f"Copied: {source.name}"
            ),
        }


    def move_path(
        self,
        source_path: str,
        destination_path: str,
    ) -> dict:
        """Move a file or folder inside the approved workspace."""

        source = self._resolve_path(
            source_path,
            allow_root=False,
        )

        destination = self._resolve_path(
            destination_path,
            allow_root=False,
        )

        if not source.exists():
            raise FileNotFoundError("Source does not exist.")

        # Block sensitive source and destination paths.
        if (
            self._is_sensitive_path(source)
            or self._is_sensitive_path(destination)
        ):
            raise ValueError(
                "Sensitive files cannot be moved."
            )

        if not source.is_file() and not source.is_dir():
            raise ValueError("Unsupported source type.")

        if destination.exists():
            raise FileExistsError(
                "Destination already exists."
            )

        if not destination.parent.exists():
            raise FileNotFoundError(
                "Destination parent directory does not exist."
            )

        if not destination.parent.is_dir():
            raise NotADirectoryError(
                "Destination parent is not a directory."
            )

        if source.is_dir():
            try:
                destination.relative_to(source)
            except ValueError:
                pass
            else:
                raise ValueError(
                    "A folder cannot be moved inside itself."
                )

            for root, directories, files in os.walk(
                source,
                followlinks=False,
            ):
                for name in directories + files:
                    item = Path(root) / name

                    if self._is_sensitive_path(item):
                        raise ValueError(
                            "Folders containing sensitive files "
                            "cannot be moved."
                        )

                    if item.is_symlink():
                        raise ValueError(
                            "Folders containing symbolic links "
                            "cannot be moved."
                        )

            item_type = "directory"

        else:
            if source.is_symlink():
                raise ValueError(
                    "Symbolic links cannot be moved."
                )

            item_type = "file"

        shutil.move(str(source), str(destination))

        return {
            "success": True,
            "source": str(
                source.relative_to(self.workspace)
            ),
            "destination": str(
                destination.relative_to(self.workspace)
            ),
            "type": item_type,
            "message": f"Moved: {source.name}",
        }

    def rename_path(
        self,
        source_path: str,
        new_name: str,
    ) -> dict:
        """Safely rename a file or folder inside the workspace."""

        source = self._resolve_path(
            source_path,
            allow_root=False,
        )

        if not source.exists():
            raise FileNotFoundError("Source does not exist.")


        if not source.is_file() and not source.is_dir():
            raise ValueError("Unsupported source type.")

        if not isinstance(new_name, str):
            raise TypeError("New name must be a string.")

        new_name = new_name.strip()

        if not new_name:
            raise ValueError("New name cannot be empty.")

        if (
            new_name in {".", ".."}
            or "/" in new_name
            or "\\" in new_name
            or Path(new_name).is_absolute()
            or Path(new_name).name != new_name
        ):
            raise ValueError("Invalid new name.")

        if source.is_symlink():
            raise ValueError("Symbolic links cannot be renamed.")

        destination = source.with_name(new_name)

        if (
            self._is_sensitive_path(source)
            or self._is_sensitive_path(destination)
        ):
            raise ValueError(
                "Sensitive files cannot be renamed."
            )

        if destination == source:
            raise ValueError("New name is the same as the current name.")

        if destination.exists():
            raise FileExistsError(
                "Destination already exists."
            )

        item_type = (
            "directory" if source.is_dir() else "file"
        )

        source_name = source.name

        source.rename(destination)

        return {
            "success": True,
            "source": str(
                source.relative_to(self.workspace)
            ),
            "destination": str(
                destination.relative_to(self.workspace)
            ),
            "type": item_type,
            "message": f"Renamed: {source_name} to {new_name}",
        }



    def delete_path(self, relative_path: str) -> dict:
        """Safely delete a file or folder inside the workspace."""

        relative = Path(
            relative_path.strip()
        ) if isinstance(relative_path, str) else Path("")

        source = self._resolve_path(
            relative_path,
            allow_root=False,
        )

        if source == self.workspace:
            raise ValueError(
                "Workspace root is not allowed for deletion."
            )

        # Reject symbolic links in every path component.
        current = self.workspace

        for part in relative.parts:
            current = current / part

            if current.is_symlink():
                raise ValueError(
                    "Symbolic links cannot be deleted."
                )

        if not source.exists():
            raise FileNotFoundError("Path does not exist.")

        if self._is_sensitive_path(source):
            raise ValueError(
                "Sensitive files cannot be deleted."
            )

        if source.is_dir():
            for root, directories, files in os.walk(
                source,
                followlinks=False,
            ):
                for name in directories + files:
                    item = Path(root) / name

                    if self._is_sensitive_path(item):
                        raise ValueError(
                            "Folders containing sensitive files "
                            "cannot be deleted."
                        )

        if source.is_symlink():
            raise ValueError(
                "Symbolic links cannot be deleted."
            )

        if source.is_file():
            item_type = "file"
            source.unlink()

        elif source.is_dir():
            item_type = "directory"
            shutil.rmtree(source)

        else:
            raise ValueError("Unsupported source type.")

        return {
            "success": True,
            "path": str(relative),
            "type": item_type,
            "message": f"Deleted: {relative.name}",
        }


    def read_file(self, relative_path: str) -> dict:
        """Read a small UTF-8 text file inside the exports workspace."""

        allowed_extensions = {
            ".txt", ".md", ".json", ".csv", ".log",
        }
        max_size_bytes = 100 * 1024

        target = self._resolve_path(
            relative_path,
            allow_root=False,
        )

        if not target.exists():
            raise FileNotFoundError("File does not exist.")

        if not target.is_file():
            raise IsADirectoryError(
                "The requested path is not a file."
            )

        if self._is_sensitive_path(target):
            raise ValueError(
                "Sensitive files cannot be read by JARVIS."
            )

        if target.suffix.lower() not in allowed_extensions:
            raise ValueError(
                "This file type is not allowed for reading."
            )

        size_bytes = target.stat().st_size

        if size_bytes > max_size_bytes:
            raise ValueError(
                "File exceeds the 100 KB reading limit."
            )

        content_bytes = target.read_bytes()

        if b"\x00" in content_bytes:
            raise ValueError("Binary files cannot be read.")

        try:
            content = content_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                "File must contain valid UTF-8 text."
            ) from exc

        return {
            "success": True,
            "name": target.name,
            "path": str(target.relative_to(self.workspace)),
            "size_bytes": size_bytes,
            "content": content,
        }

    def search_files(self, query: str) -> list[dict]:
        """Search filenames recursively inside the exports workspace."""

        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if len(query) > 100:
            raise ValueError(
                "Search query cannot exceed 100 characters."
            )

        matches = []
        normalized_query = query.casefold()

        for item in self.workspace.rglob("*"):
            relative_path = str(
                item.relative_to(self.workspace)
            )

            try:
                resolved_item = self._resolve_path(
                    relative_path,
                    allow_root=False,
                )
            except ValueError:
                continue

            if not resolved_item.is_file():
                continue

            if normalized_query not in resolved_item.name.casefold():
                continue

            matches.append({
                "name": resolved_item.name,
                "path": str(
                    resolved_item.relative_to(self.workspace)
                ),
                "size_bytes": resolved_item.stat().st_size,
            })

            if len(matches) >= 100:
                break

        return matches

    def search_file_contents(self, query: str) -> list[dict]:
        """Search text content in supported files inside exports."""

        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if len(query) > 100:
            raise ValueError(
                "Search query cannot exceed 100 characters."
            )

        allowed_extensions = {
            ".txt", ".md", ".json", ".csv", ".log",
        }

        matches = []
        normalized_query = query.casefold()

        for item in self.workspace.rglob("*"):
            relative_path = str(
                item.relative_to(self.workspace)
            )

            try:
                target = self._resolve_path(
                    relative_path,
                    allow_root=False,
                )
            except ValueError:
                continue

            if not target.is_file():
                continue

            if self._is_sensitive_path(target):
                continue

            if target.suffix.lower() not in allowed_extensions:
                continue

            try:
                if target.stat().st_size > 100 * 1024:
                    continue

                content = target.read_bytes()

                if b"\x00" in content:
                    continue

                text_content = content.decode("utf-8")

            except (OSError, UnicodeDecodeError):
                continue

            matching_lines = []

            for line_number, line in enumerate(
                text_content.splitlines(),
                start=1,
            ):
                if normalized_query in line.casefold():
                    matching_lines.append({
                        "line": line_number,
                        "text": line[:500],
                    })

            if matching_lines:
                matches.append({
                    "name": target.name,
                    "path": str(
                        target.relative_to(self.workspace)
                    ),
                    "matches": matching_lines[:20],
                })

            if len(matches) >= 100:
                break

        return matches

    def search_project_code(self, query: str) -> list[dict]:
        """Search code and documentation throughout the JARVIS project."""

        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if len(query) > 100:
            raise ValueError(
                "Search query cannot exceed 100 characters."
            )

        allowed_extensions = {
            ".py", ".js", ".jsx", ".ts", ".tsx",
            ".html", ".css", ".json", ".md",
            ".yaml", ".yml", ".toml", ".ini",
            ".txt", ".sql", ".bat", ".ps1",
        }

        ignored_directories = {
            ".git",
            ".venv",
            "venv",
            "__pycache__",
            "node_modules",
            ".pytest_cache",
            ".mypy_cache",
            ".idea",
            ".vscode",
        }

        ignored_files = {
            ".env",
            "secrets.json",
            "credentials.json",
        }

        matches = []
        normalized_query = query.casefold()

        for item in self.project_root.rglob("*"):
            relative_item = item.relative_to(self.project_root)

            if any(
                part.casefold() in ignored_directories
                for part in relative_item.parts
            ):
                continue

            if item.is_symlink() or not item.is_file():
                continue

            if item.name.casefold() in ignored_files:
                continue

            if item.name.casefold().startswith(".env"):
                continue

            if item.suffix.lower() not in allowed_extensions:
                continue

            try:
                resolved = item.resolve()
                resolved.relative_to(self.project_root)

                if resolved.stat().st_size > 100 * 1024:
                    continue

                content = resolved.read_bytes()

                if b"\x00" in content:
                    continue

                text_content = content.decode("utf-8")

            except (OSError, UnicodeDecodeError, ValueError):
                continue

            matching_lines = []

            for line_number, line in enumerate(
                text_content.splitlines(),
                start=1,
            ):
                if normalized_query in line.casefold():
                    matching_lines.append({
                        "line": line_number,
                        "text": line[:500],
                    })

                if len(matching_lines) >= 20:
                    break

            if matching_lines:
                matches.append({
                    "name": resolved.name,
                    "path": str(
                        resolved.relative_to(self.project_root)
                    ),
                    "matches": matching_lines,
                })

            if len(matches) >= 100:
                break

        return matches

    def create_folder(self, relative_path: str) -> dict:
        """Create one new folder inside the workspace without overwriting."""

        target = self._resolve_path(
            relative_path,
            allow_root=False,
        )

        if target.exists():
            raise FileExistsError(
                "A file or folder with this name already exists."
            )

        if not target.parent.exists():
            raise FileNotFoundError(
                "Parent directory does not exist."
            )

        if not target.parent.is_dir():
            raise NotADirectoryError(
                "Parent path is not a directory."
            )

        target.mkdir(exist_ok=False)

        return {
            "success": True,
            "name": target.name,
            "path": str(target.relative_to(self.workspace)),
        }

    def create_file(self, relative_path: str) -> dict:
        """Create a new empty text file without overwriting."""

        allowed_extensions = {
            ".txt", ".md", ".json", ".csv", ".log", ".py",
        }

        target = self._resolve_path(
            relative_path,
            allow_root=False,
        )

        if target.exists():
            if target.is_dir():
                raise FileExistsError(
                    "A file or folder with this name already exists."
                )

            raise FileExistsError(
                "A file or folder with this name already exists."
            )

        if target.suffix.lower() not in allowed_extensions:
            raise ValueError(
                "This file type is not allowed."
            )

        if not target.parent.exists():
            raise FileNotFoundError(
                "Parent directory does not exist."
            )

        if not target.parent.is_dir():
            raise NotADirectoryError(
                "Parent path is not a directory."
            )

        target.touch(exist_ok=False)

        return {
            "success": True,
            "name": target.name,
            "path": str(target.relative_to(self.workspace)),
            "size_bytes": 0,
            "message": f"Created: {target.name}",
        }

    def write_file(
        self,
        relative_path: str,
        content: str,
    ) -> dict:
        """Replace the contents of an existing UTF-8 text file."""

        allowed_extensions = {
            ".txt", ".md", ".json", ".csv", ".log", ".py",
        }
        max_size_bytes = 100 * 1024

        if not isinstance(content, str):
            raise TypeError("File content must be a string.")

        if "\x00" in content:
            raise ValueError(
                "Null bytes are not allowed in text content."
            )

        content_bytes = content.encode("utf-8")

        if len(content_bytes) > max_size_bytes:
            raise ValueError(
                "Content exceeds the 100 KB writing limit."
            )

        target = self._resolve_path(
            relative_path,
            allow_root=False,
        )

        if not target.exists():
            raise FileNotFoundError("File does not exist.")

        if not target.is_file():
            raise IsADirectoryError(
                "The requested path is not a file."
            )

        if target.suffix.lower() not in allowed_extensions:
            raise ValueError(
                "This file type is not allowed for writing."
            )

        existing_bytes = target.read_bytes()

        if b"\x00" in existing_bytes:
            raise ValueError("Binary files cannot be overwritten.")

        try:
            existing_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(
                "Existing file must contain valid UTF-8 text."
            ) from exc

        target.write_bytes(content_bytes)

        return {
            "success": True,
            "name": target.name,
            "path": str(target.relative_to(self.workspace)),
            "size_bytes": len(content_bytes),
            "message": f"Updated: {target.name}",
        }
