import re

from tools.computer_controller import ComputerController


class CommandRouter:
    """Recognize and execute explicitly approved voice commands."""

    NUMBER_WORDS = {
        "zero": 0, "one": 1, "two": 2, "three": 3,
        "four": 4, "five": 5, "six": 6, "seven": 7,
        "eight": 8, "nine": 9, "ten": 10,
        "eleven": 11, "twelve": 12, "thirteen": 13,
        "fourteen": 14, "fifteen": 15, "sixteen": 16,
        "seventeen": 17, "eighteen": 18, "nineteen": 19,
        "twenty": 20, "thirty": 30, "forty": 40,
        "fifty": 50, "sixty": 60, "seventy": 70,
        "eighty": 80, "ninety": 90,
    }

    def __init__(
        self,
        computer: ComputerController | None = None,
    ) -> None:
        self.computer = computer or ComputerController()

    def _normalize(self, text: str) -> str:
        text = text.strip()

        text = re.sub(
            r"^(?:hey\s+)?jarvis[\s,:-]*",
            "",
            text,
            flags=re.IGNORECASE,
        )

        return text.strip()

    def is_computer_intent(self, text: str) -> bool:
        """Identify likely computer-action requests, even if unsupported."""

        if not isinstance(text, str) or not text.strip():
            return False

        command = self._normalize(text).lower()

        return bool(
            re.match(
                r"^(open|move mouse|mouse position|what is my mouse|"
                r"tell me my mouse|click|type|press|screen size|"
                r"what is my screen|tell me my screen|"
                r".*\bfolder\b.*|"
                r".*\bexports\b.*|"
                r".*\bfile\b.*|"
                r".*\bcontent\s+search\b.*|"
                r"search\s+(google|bing|youtube|github)\b.*|"
                r"(google|bing|youtube|github)\s+"
                r"(search|par|mein)\b.*|"
                r"(google|bing|youtube|github)\s+.*"
                r"\b(dhondo|dhundho|talash karo)$)",
                command,
            )
        )

    def _parse_number_words(self, phrase: str) -> int | None:
        """Parse a limited English integer phrase."""

        words = phrase.lower().replace("-", " ").split()

        if not words:
            return None

        total = 0
        current = 0
        previous_small_number = False

        for word in words:
            if word == "and":
                continue

            if word in self.NUMBER_WORDS:
                value = self.NUMBER_WORDS[word]

                if value < 20:
                    if previous_small_number:
                        return None

                    current += value
                    previous_small_number = True

                else:
                    if previous_small_number:
                        return None

                    current += value
                    previous_small_number = False

            elif word == "hundred":
                if current < 1 or current > 9:
                    return None

                current *= 100
                previous_small_number = False

            elif word == "thousand":
                if current < 1 or current > 999:
                    return None

                total += current * 1000
                current = 0
                previous_small_number = False

            else:
                return None

        return total + current

    def _parse_spoken_coordinates(
        self,
        phrase: str,
    ) -> tuple[int, int] | None:
        """Parse exactly two unambiguous spoken coordinate values."""

        if "," in phrase or re.search(r"\band\b", phrase, re.IGNORECASE):
            parts = re.split(
                r",|\band\b",
                phrase,
                flags=re.IGNORECASE,
            )

            if len(parts) != 2:
                return None

            x = self._parse_number_words(parts[0].strip())
            y = self._parse_number_words(parts[1].strip())

            if x is None or y is None:
                return None

            return (x, y)

        words = phrase.lower().split()

        if len(words) < 4:
            return None

        matches = set()

        for split_index in range(2, len(words) - 1):
            x_phrase = " ".join(words[:split_index])
            y_phrase = " ".join(words[split_index:])

            x = self._parse_number_words(x_phrase)
            y = self._parse_number_words(y_phrase)

            if x is not None and y is not None:
                matches.add((x, y))

        if len(matches) != 1:
            return None

        return matches.pop()

    def handle(self, user_text: str) -> str | None:
        """Execute an explicitly approved computer command."""

        if not isinstance(user_text, str) or not user_text.strip():
            return None

        command = self._normalize(user_text)

        if not command:
            return None

        normalized = command.lower().rstrip(" .!?")
        original_normalized = command.rstrip(" .!?")

        # --------------------------------------------------
        # FILE AND FOLDER AUTOMATION
        # --------------------------------------------------

        # List exports root or a named folder.
        list_match = re.fullmatch(
            r"(?:(.+?)\s+)?folder\s+(?:dikhao|show karo|show)",
            normalized,
        )

        if list_match:
            folder_name = (list_match.group(1) or "").strip()

            if folder_name in {"exports", "export"}:
                folder_name = ""

            result = self.computer.list_directory(folder_name)

            if not result:
                return "The folder is empty or could not be accessed."

            names = []

            for item in result:
                size_bytes = item.get("size_bytes")

                if size_bytes is None:
                    size_display = "N/A"
                elif size_bytes < 1024:
                    size_display = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    size_display = f"{size_bytes / 1024:.2f} KB"
                else:
                    size_display = (
                        f"{size_bytes / (1024 * 1024):.2f} MB"
                    )

                names.append(
                    f"{item['name']} ({item['type']}, {size_display})"
                )

            return "Folder contents:\n" + "\n".join(names)

            return "Folder contents: " + ", ".join(names)

        # Search code throughout the JARVIS project.
        # This MUST be before exports content and filename search.
        project_search_match = re.fullmatch(
            r"project\s+mein\s+(.+?)\s+"
            r"(?:code\s+)?search\s+karo",
            command.rstrip(" .!?"),
            flags=re.IGNORECASE,
        )

        if project_search_match:
            query = project_search_match.group(1).strip()

            if query.lower() in {
                "file", "files", "folder", "code", "project",
            }:
                return "Please provide a project code search term."

            try:
                results = self.computer.search_project_code(query)
            except (ValueError, TypeError):
                return "Invalid project code search query."

            if not results:
                return f"No project code matches found for: {query}"

            lines = []

            for item in results:
                lines.append(f"File: {item['path']}")

                for match in item["matches"]:
                    lines.append(
                        f"  Line {match['line']}: {match['text']}"
                    )

            return (
                f"Found matches in {len(results)} project file(s):\n"
                + "\n".join(lines)
            )

        # Search text inside supported files.
        # This MUST be before filename search.
        content_search_match = re.fullmatch(
            r"(?:exports\s+mein\s+)?(.+?)\s+"
            r"content\s+search karo",
            command.rstrip(" .!?"),
            flags=re.IGNORECASE,
        )

        if content_search_match:
            query = content_search_match.group(1).strip()

            if query.lower() in {
                "file", "files", "folder", "content",
            }:
                return "Please provide a content search term."

            try:
                results = self.computer.search_file_contents(query)
            except (ValueError, TypeError):
                return "Invalid file content search query."

            if not results:
                return f"No file content matches found for: {query}"

            lines = []

            for item in results:
                lines.append(f"File: {item['path']}")

                for match in item["matches"]:
                    lines.append(
                        f"  Line {match['line']}: {match['text']}"
                    )

            return (
                f"Found matches in {len(results)} file(s):\n"
                + "\n".join(lines)
            )

        # Search filenames inside the exports workspace.
        search_match = re.fullmatch(
            r"(?:exports\s+mein\s+)?(.+?)\s+"
            r"(?:files?\s+)?(?:search karo|dhoondo|talash karo)",
            normalized,
        )

        if search_match:
            query = search_match.group(1).strip()

            if query.lower() in {"file", "files", "folder"}:
                return "Please provide a filename search term."

            try:
                results = self.computer.search_files(query)
            except (ValueError, TypeError):
                return "Invalid file search query."

            if not results:
                return f"No files found matching: {query}"

            lines = []

            for item in results:
                size_bytes = item.get("size_bytes")

                if size_bytes < 1024:
                    size_display = f"{size_bytes} B"
                elif size_bytes < 1024 * 1024:
                    size_display = f"{size_bytes / 1024:.2f} KB"
                else:
                    size_display = (
                        f"{size_bytes / (1024 * 1024):.2f} MB"
                    )

                lines.append(
                    f"{item['name']} — {item['path']} "
                    f"({size_display})"
                )

            return (
                f"Found {len(results)} matching file(s):\n"
                + "\n".join(lines)
            )

            return (
                f"Found {len(results)} matching file(s):\n"
                + "\n".join(lines)
            )

        # Read a supported text file inside exports.
        read_match = re.fullmatch(
            r"(.+?)\s+file\s+(?:parho|read karo|ka content dikhao)",
            normalized,
        )

        if read_match:
            relative_path = read_match.group(1).strip()

            try:
                result = self.computer.read_file(relative_path)
            except (ValueError, TypeError):
                return (
                    "Invalid or unsupported file. Only supported "
                    "text files inside exports can be read."
                )
            except FileNotFoundError:
                return "The requested file was not found."
            except IsADirectoryError:
                return "The requested path is a folder, not a file."

            if not result:
                return "File could not be read."

            return (
                f"File: {result['name']}\n"
                f"Content:\n{result['content']}"
            )

        # Get file or folder information.
        info_match = re.fullmatch(
            r"(.+?)\s+(?:folder|file)\s+ki\s+information\s+do",
            normalized,
        )

        if info_match:
            relative_path = info_match.group(1).strip()

            try:
                info = self.computer.get_file_info(relative_path)
            except (ValueError, TypeError):
                return "Invalid file or folder path."

            if not info:
                return "Could not retrieve file or folder information."

            size_bytes = info.get("size_bytes")

            if size_bytes is None:
                size_display = "Not applicable"
            elif size_bytes < 1024:
                size_display = f"{size_bytes} bytes"
            elif size_bytes < 1024 * 1024:
                size_display = f"{size_bytes / 1024:.2f} KB"
            else:
                size_display = f"{size_bytes / (1024 * 1024):.2f} MB"

            extension = (
                relative_path.rsplit(".", 1)[-1]
                if "." in info["name"]
                else "None"
            )

            return (
                f"Name: {info['name']}\n"
                f"Type: {info['type']}\n"
                f"Extension: {extension}\n"
                f"Size: {size_display}\n"
                f"Modified: {info['modified_at']}"
            )

        # Open a file or folder inside exports.
        open_path_match = re.fullmatch(
            r"(?:open\s+(?:file|folder)|(?:file|folder)\s+kholo)\s+(.+)",
            normalized,
        )

        if open_path_match:
            relative_path = open_path_match.group(1).strip()

            try:
                result = self.computer.open_path(relative_path)
            except (ValueError, TypeError):
                return "Invalid file or folder path."
            except FileNotFoundError:
                return "The requested file or folder was not found."
            except OSError:
                return "Could not open the requested file or folder."

            if isinstance(result, dict):
                return result.get("message", "File or folder opened.")

            return str(result)

                # Copy a file or folder inside exports.
        copy_path_match = re.fullmatch(
            r"copy\s+(?:file|folder)\s+(.+?)\s+to\s+(.+)",
            normalized,
        )

        if copy_path_match:
            source_path = copy_path_match.group(1).strip()
            destination_path = copy_path_match.group(2).strip()

            try:
                result = self.computer.copy_path(
                    source_path,
                    destination_path,
                )
            except (ValueError, TypeError):
                return "Invalid source or destination path."
            except FileNotFoundError:
                return "The source file or folder was not found."
            except FileExistsError:
                return "The destination already exists."
            except OSError:
                return "Could not copy the requested file or folder."

            if isinstance(result, dict):
                return result.get("message", "Copy operation completed.")

            return str(result)
                # Move a file or folder inside exports.
        move_path_match = re.fullmatch(
            r"move\s+(?:file|folder)\s+(.+?)\s+to\s+(.+)",
            normalized,
        )

        if move_path_match:
            source_path = move_path_match.group(1).strip()
            destination_path = move_path_match.group(2).strip()

            try:
                result = self.computer.move_path(
                    source_path,
                    destination_path,
                )
            except (ValueError, TypeError):
                return "Invalid source or destination path."
            except FileNotFoundError:
                return "The source file or folder was not found."
            except FileExistsError:
                return "The destination already exists."
            except OSError:
                return "Could not move the requested file or folder."

            if isinstance(result, dict):
                return result.get("message", "Move operation completed.")

            return str(result)

                # Rename a file or folder inside exports.
        rename_path_match = re.fullmatch(
            r"rename\s+(?:file|folder)\s+(.+?)\s+to\s+(.+)",
            normalized,
        )

        if rename_path_match:
            source_path = rename_path_match.group(1).strip()
            new_name = rename_path_match.group(2).strip()

            try:
                result = self.computer.rename_path(
                    source_path,
                    new_name,
                )
            except (ValueError, TypeError):
                return "Invalid source or new name."
            except FileNotFoundError:
                return "The source file or folder was not found."
            except FileExistsError:
                return "The new name already exists."
            except OSError:
                return "Could not rename the requested file or folder."

            if isinstance(result, dict):
                return result.get(
                    "message",
                    "Rename operation completed.",
                )

            return str(result)


        # Delete a file or folder inside exports.
        delete_path_match = re.fullmatch(
            r"delete\s+(file|folder)\s+(.+)",
            normalized,
        )

        if delete_path_match:
            item_type = delete_path_match.group(1)
            relative_path = delete_path_match.group(2).strip()

            try:
                result = self.computer.delete_path(
                    relative_path,
                )
            except (ValueError, TypeError):
                return "Invalid file or folder path."
            except FileNotFoundError:
                return "The file or folder was not found."
            except OSError:
                return "Could not delete the requested file or folder."

            if isinstance(result, dict):
                return result.get(
                    "message",
                    f"{item_type.capitalize()} deletion completed.",
                )

            return str(result)



        # Create a project with multi-level subfolders and files containing content.
        nested_project_match = re.fullmatch(
            r"create\s+project\s+folder\s+(.+?)\s+with\s+folders\s+(.+?)\s+and\s+file\s+contents\s+([\s\S]+)",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if nested_project_match:
            folder_name = nested_project_match.group(1).strip()
            folders_text = nested_project_match.group(2).strip()
            contents_text = nested_project_match.group(3).strip()

            if (
                not folder_name
                or "/" in folder_name
                or "\\" in folder_name
                or folder_name in {".", ".."}
            ):
                return "Invalid project folder name."

            subfolders = [
                item.strip()
                for item in folders_text.split(",")
            ]

            if not subfolders:
                return "At least one subfolder is required."

            for subfolder in subfolders:
                parts = subfolder.split("/")

                if (
                    not subfolder
                    or "\\" in subfolder
                    or any(part in {"", ".", ".."} for part in parts)
                ):
                    return "Invalid subfolder path."

            if len(set(subfolders)) != len(subfolders):
                return "Duplicate subfolder paths are not allowed."

            folder_set = set(subfolders)

            # Every nested folder must have its parent declared.
            for subfolder in subfolders:
                parent = "/".join(subfolder.split("/")[:-1])

                if parent and parent not in folder_set:
                    return "Every parent folder must be declared."

            file_entries = []

            for entry in contents_text.split(";"):
                entry = entry.strip()

                if ":" not in entry:
                    return "Invalid file entry. Use path: content format."

                file_path, content = entry.split(":", 1)
                file_path = file_path.strip()
                content = content.strip()
                parts = file_path.split("/")

                if (
                    not file_path
                    or "\\" in file_path
                    or any(part in {"", ".", ".."} for part in parts)
                    or len(parts) < 2
                ):
                    return "Invalid nested file path."

                parent_folder = "/".join(parts[:-1])

                if parent_folder not in folder_set:
                    return "File parent folder must be declared."

                file_entries.append((file_path, content))

            if not file_entries:
                return "At least one file is required."

            try:
                result = self.computer.create_folder(folder_name)
                if isinstance(result, str) and (
                    "permission denied" in result.lower()
                    or "error" in result.lower()
                ):
                    return result

                # Create parent folders before their child folders.
                ordered_folders = sorted(
                    subfolders,
                    key=lambda path: path.count("/"),
                )

                for subfolder in ordered_folders:
                    result = self.computer.create_folder(
                        f"{folder_name}/{subfolder}"
                    )

                    if isinstance(result, str) and (
                        "permission denied" in result.lower()
                        or "error" in result.lower()
                    ):
                        return result

                completed_files = []

                for file_path, content in file_entries:
                    full_path = f"{folder_name}/{file_path}"

                    result = self.computer.create_file(full_path)
                    if isinstance(result, str) and (
                        "permission denied" in result.lower()
                        or "error" in result.lower()
                    ):
                        return result

                    result = self.computer.write_file(
                        full_path,
                        content,
                    )
                    if isinstance(result, str) and (
                        "permission denied" in result.lower()
                        or "error" in result.lower()
                    ):
                        return result

                    completed_files.append(file_path)

            except (ValueError, TypeError):
                return "Invalid project structure or file path."
            except OSError:
                return "Could not complete project creation."

            return (
                f"Project created successfully: {folder_name}. "
                f"Folders: {', '.join(ordered_folders)}. "
                f"Files written: {', '.join(completed_files)}"
            )


        # Create multiple project files and write individual contents.
        create_project_contents_match = re.fullmatch(
            r"create\s+project\s+folder\s+(.+?)\s+with\s+file\s+contents\s+([\s\S]+)",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if create_project_contents_match:
            folder_name = create_project_contents_match.group(1).strip()
            contents_text = create_project_contents_match.group(2).strip()

            file_entries = [
                entry.strip()
                for entry in contents_text.split(";")
            ]

            if not folder_name or not file_entries:
                return "Invalid project folder or file contents."

            parsed_files = []

            # Validate every entry before creating the folder.
            for entry in file_entries:
                if ":" not in entry:
                    return "Invalid file entry. Use filename: content."

                file_name, content = entry.split(":", 1)
                file_name = file_name.strip()
                content = content.strip()

                if (
                    not file_name
                    or "/" in file_name
                    or "\\" in file_name
                    or file_name in {".", ".."}
                ):
                    return "Invalid project file name."

                parsed_files.append((file_name, content))

            # Step 1: Create project folder.
            try:
                result = self.computer.create_folder(folder_name)
            except (ValueError, TypeError):
                return "Invalid project folder path."
            except FileExistsError:
                return "The project folder already exists."
            except (FileNotFoundError, OSError):
                return "Could not create the project folder."

            if isinstance(result, str):
                return result

            if not isinstance(result, dict) or not result.get("success"):
                return "Project folder creation failed."

            completed_files = []

            # Step 2: Create each file and write its content.
            for file_name, content in parsed_files:
                file_path = f"{folder_name}/{file_name}"

                try:
                    result = self.computer.create_file(file_path)
                except (ValueError, TypeError):
                    return f"Invalid file path: {file_name}"
                except FileExistsError:
                    return f"File already exists: {file_name}"
                except FileNotFoundError:
                    return "The project folder was not found."
                except OSError:
                    return f"Could not create file: {file_name}"

                if isinstance(result, str):
                    return result

                if not isinstance(result, dict) or not result.get("success"):
                    return f"File creation failed: {file_name}"

                try:
                    result = self.computer.write_file(
                        file_path,
                        content,
                    )
                except (ValueError, TypeError):
                    return f"Invalid content or path: {file_name}"
                except FileNotFoundError:
                    return f"File not found: {file_name}"
                except OSError:
                    return f"Could not write file: {file_name}"

                if isinstance(result, str):
                    return result

                if not isinstance(result, dict) or not result.get("success"):
                    return f"File writing failed: {file_name}"

                completed_files.append(file_name)

            return (
                f"Project created successfully: {folder_name}. "
                f"Files written: {', '.join(completed_files)}"
            )

        # Create a project folder containing multiple empty files.
        create_project_files_match = re.fullmatch(
            r"create\s+project\s+folder\s+(.+?)\s+with\s+files\s+([\s\S]+)",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if create_project_files_match:
            folder_name = create_project_files_match.group(1).strip()
            files_text = create_project_files_match.group(2).strip()

            file_names = [
                name.strip()
                for name in files_text.split(",")
            ]

            if (
                not folder_name
                or not file_names
                or any(not name for name in file_names)
            ):
                return "Invalid project folder or file names."

            # Validate simple file names before creating anything.
            if any(
                "/" in name or "\\" in name
                or name in {".", ".."}
                for name in file_names
            ):
                return "Please provide file names without folder paths."

            # Step 1: Create project folder.
            try:
                result = self.computer.create_folder(folder_name)
            except (ValueError, TypeError):
                return "Invalid project folder path."
            except FileExistsError:
                return "The project folder already exists."
            except (FileNotFoundError, OSError):
                return "Could not create the project folder."

            if isinstance(result, str):
                return result

            if not isinstance(result, dict) or not result.get("success"):
                return "Project folder creation failed."

            # Step 2: Create each file with separate permission approval.
            created_files = []

            for file_name in file_names:
                file_path = f"{folder_name}/{file_name}"

                try:
                    result = self.computer.create_file(file_path)
                except (ValueError, TypeError):
                    return (
                        f"Invalid file name: {file_name}. "
                        f"Previously created files: {len(created_files)}."
                    )
                except FileExistsError:
                    return f"File already exists: {file_name}"
                except FileNotFoundError:
                    return "The project folder was not found."
                except OSError:
                    return f"Could not create file: {file_name}"

                if isinstance(result, str):
                    return result

                if not isinstance(result, dict) or not result.get("success"):
                    return f"File creation failed: {file_name}"

                created_files.append(file_name)

            return (
                f"Project created successfully: {folder_name}. "
                f"Files created: {', '.join(created_files)}"
            )

        # Create a project folder, create a file, and write its content.
        create_project_match = re.fullmatch(
            r"create\s+project\s+folder\s+(.+?)\s+with\s+file\s+(.+?)\s+and\s+content\s+([\s\S]+)",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if create_project_match:
            folder_name = create_project_match.group(1).strip()
            file_name = create_project_match.group(2).strip()
            content = create_project_match.group(3).strip()

            if not folder_name or not file_name:
                return "Invalid project folder or file name."

            file_path = f"{folder_name}/{file_name}"

            # Step 1: Create project folder.
            try:
                result = self.computer.create_folder(folder_name)
            except (ValueError, TypeError):
                return "Invalid project folder path."
            except FileExistsError:
                return "The project folder already exists."
            except (FileNotFoundError, OSError):
                return "Could not create the project folder."

            if isinstance(result, str):
                return result

            if not isinstance(result, dict) or not result.get("success"):
                return "Project folder creation failed."

            # Step 2: Create file inside the project folder.
            try:
                result = self.computer.create_file(file_path)
            except (ValueError, TypeError):
                return "Invalid project file path."
            except FileExistsError:
                return "The project file already exists."
            except FileNotFoundError:
                return "The project folder was not found."
            except OSError:
                return "Could not create the project file."

            if isinstance(result, str):
                return result

            if not isinstance(result, dict) or not result.get("success"):
                return "Project file creation failed."

            # Step 3: Write content into the file.
            try:
                result = self.computer.write_file(
                    file_path,
                    content,
                )
            except (ValueError, TypeError):
                return "Invalid file content or path."
            except FileNotFoundError:
                return "The project file was not found."
            except OSError:
                return "Could not write project file content."

            if isinstance(result, str):
                return result

            if not isinstance(result, dict) or not result.get("success"):
                return "Writing project file content failed."

            return (
                f"Project created successfully: "
                f"{folder_name}/{file_name}"
            )

        # Create a new file inside exports.
        create_file_match = re.fullmatch(
            r"create\s+file\s+(.+)",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if create_file_match:
            relative_path = create_file_match.group(1).strip()

            try:
                result = self.computer.create_file(relative_path)
            except (ValueError, TypeError):
                return "Invalid file path."
            except FileExistsError:
                return "The file already exists."
            except FileNotFoundError:
                return "The parent folder was not found."
            except OSError:
                return "Could not create the requested file."

            if isinstance(result, dict):
                return result.get("message", "File created successfully.")

            return str(result)

        # Write content to an existing file inside exports.
        write_file_match = re.fullmatch(
            r"write\s+file\s+(.+?)\s+content\s+([\s\S]+)",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if write_file_match:
            relative_path = write_file_match.group(1).strip()
            content = write_file_match.group(2)

            try:
                result = self.computer.write_file(relative_path, content)
            except (ValueError, TypeError):
                return "Invalid file path or content."
            except FileNotFoundError:
                return "The file was not found."
            except IsADirectoryError:
                return "The requested path is a folder, not a file."
            except OSError:
                return "Could not write to the requested file."

            if isinstance(result, dict):
                return result.get("message", "File updated successfully.")

            return str(result)


        # Create a new default folder inside exports.
        create_exports_match = re.fullmatch(
            r"exports\s+mein\s+new\s+folder\s+banao",
            normalized,
        )

        if create_exports_match:
            result = self.computer.create_folder("New Folder")

            if isinstance(result, dict) and result.get("success"):
                return f"Folder created successfully: {result['path']}"

            return str(result)

        # Create a named folder inside exports.
        create_match = re.fullmatch(
            r"(.+?)\s+naam\s+ka\s+folder\s+banao",
            normalized,
        )

        if create_match:
            folder_name = create_match.group(1).strip()

            if folder_name.lower() in {"exports", "export"}:
                return "Please provide a new folder name."

            result = self.computer.create_folder(folder_name)

            if isinstance(result, dict) and result.get("success"):
                return f"Folder created successfully: {result['path']}"

            return str(result)

        # Create a folder using the explicit exports command.
        create_exports_named_match = re.fullmatch(
            r"exports\s+mein\s+(.+?)\s+folder\s+banao",
            normalized,
        )

        if create_exports_named_match:
            folder_name = create_exports_named_match.group(1).strip()

            if not folder_name:
                return "Please provide a folder name."

            result = self.computer.create_folder(folder_name)

            if isinstance(result, dict) and result.get("success"):
                return f"Folder created successfully: {result['path']}"

            return str(result)

        # --------------------------------------------------
        # APPLICATION LAUNCH COMMANDS
        # --------------------------------------------------

        app_commands = {
            "open notepad": "notepad",
            "open calculator": "calculator",
            "open vs code": "vs code",
            "open vscode": "vs code",
            "open visual studio code": "vs code",
        }

        # --------------------------------------------------
        # BROWSER WEBSITE COMMANDS
        # --------------------------------------------------

        website_match = re.fullmatch(
            r"(?:open\s+website|website\s+(?:kholo|open karo)|open)\s+"
            r"(https?://\S+|[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:/\S*)?)",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if website_match:
            website_url = website_match.group(1)

            if not website_url.lower().startswith(("http://", "https://")):
                website_url = "https://" + website_url

            try:
                return self.computer.open_website(website_url)
            except (ValueError, TypeError):
                return "Invalid website URL."

        # --------------------------------------------------
        # YOUTUBE SEARCH COMMANDS
        # --------------------------------------------------

        youtube_search_match = re.fullmatch(
            r"(?:"
            r"search\s+youtube\s+for\s+|"
            r"youtube\s+search\s+for\s+|"
            r"youtube\s+par\s+|"
            r"youtube\s+mein\s+|"
            r"youtube\s+"
            r")(.+?)"
            r"(?:\s+(?:dhondo|dhundho|talash karo))?",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if youtube_search_match:
            youtube_query = youtube_search_match.group(1).strip()

            try:
                return self.computer.search_youtube(youtube_query)
            except (ValueError, TypeError):
                return "Invalid YouTube search query."

        # --------------------------------------------------
        # GITHUB SEARCH COMMANDS
        # --------------------------------------------------

        github_search_match = re.fullmatch(
            r"(?:"
            r"search\s+github\s+for\s+|"
            r"github\s+search\s+for\s+|"
            r"github\s+par\s+|"
            r"github\s+mein\s+|"
            r"github\s+"
            r")(.+?)"
            r"(?:\s+(?:dhondo|dhundho|talash karo))?",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if github_search_match:
            github_query = github_search_match.group(1).strip()

            try:
                return self.computer.search_github(github_query)
            except (ValueError, TypeError):
                return "Invalid GitHub search query."

        # --------------------------------------------------
        # BING SEARCH COMMANDS
        # --------------------------------------------------

        bing_search_match = re.fullmatch(
            r"(?:"
            r"search\s+bing\s+for\s+|"
            r"bing\s+search\s+for\s+|"
            r"bing\s+par\s+|"
            r"bing\s+mein\s+|"
            r"bing\s+"
            r")(.+?)"
            r"(?:\s+(?:dhondo|dhundho|talash karo))?",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if bing_search_match:
            bing_query = bing_search_match.group(1).strip()

            try:
                return self.computer.search_bing(bing_query)
            except (ValueError, TypeError):
                return "Invalid Bing search query."

        # --------------------------------------------------
        # GOOGLE SEARCH COMMANDS
        # --------------------------------------------------

        search_match = re.fullmatch(
            r"(?:"
            r"(?:"
            r"search\s+(?:google\s+for\s+|on\s+google\s+)?|"
            r"google\s+search\s+for\s+|"
            r"search\s+web\s+|"
            r"search\s+for\s+|"
            r"find\s+|"
            r"search karo\s+|"
            r"google par\s+|"
            r"internet par\s+|"
            r"dhondo\s+|"
            r"dhundho\s+|"
            r"talash karo\s+"
            r")(.+)"
            r"|"
            r"(.+?)\s+(?:dhondo|dhundho|talash karo)"
            r")",
            original_normalized,
            flags=re.IGNORECASE,
        )

        if search_match:
            search_query = (
                search_match.group(1) or search_match.group(2)
            ).strip()

            try:
                return self.computer.search_web(search_query)
            except (ValueError, TypeError):
                return "Invalid search query."

        # --------------------------------------------------
        # APPLICATION NAME ALIASES
        # --------------------------------------------------

        app_aliases = {
            "chrome kholo": "Google Chrome",
            "chrome open karo": "Google Chrome",
            "open chrome": "Google Chrome",
            "browser kholo": "Google Chrome",
            "browser open karo": "Google Chrome",
            "open browser": "Google Chrome",

            "excel kholo": "Excel",
            "excel open karo": "Excel",
            "open excel": "Excel",

            "notepad kholo": "notepad",
            "notepad open karo": "notepad",

            "calculator kholo": "calculator",
            "calculator open karo": "calculator",

            "vs code kholo": "vs code",
            "vs code open karo": "vs code",
            "vscode kholo": "vs code",

            "file explorer kholo": "File Explorer",
            "explorer kholo": "File Explorer",

            "github desktop kholo": "GitHub Desktop",
            "handbrake kholo": "HandBrake",
        }

        if normalized in app_aliases:
            return self.computer.open_app(app_aliases[normalized])

        # --------------------------------------------------
        # INSTALLED APPLICATION DISCOVERY
        # --------------------------------------------------

        app_list_commands = {
            "installed apps dikhao",
            "show installed apps",
            "list installed apps",
            "apps dikhao",
            "mere laptop ke apps dikhao",
        }

        if normalized in app_list_commands:
            apps = self.computer.list_installed_apps()

            if not apps:
                return "No installed application shortcuts were found."

            app_names = [
                app["name"]
                for app in apps[:50]
            ]

            result = (
                f"Found {len(apps)} installed application shortcut(s):\n"
                + "\n".join(app_names)
            )

            if len(apps) > 50:
                result += "\nOnly the first 50 applications are shown."

            return result

        if normalized in app_commands:
            return self.computer.open_app(app_commands[normalized])

        # --------------------------------------------------
        # DYNAMIC APPLICATION LAUNCH
        # --------------------------------------------------

        dynamic_app_match = re.fullmatch(
            r"open\s+(.+)",
            normalized,
            flags=re.IGNORECASE,
        )

        if dynamic_app_match:
            app_name = dynamic_app_match.group(1).strip()

            if app_name and not app_name.startswith(("http://", "https://")):
                try:
                    return self.computer.open_app(app_name)
                except ValueError:
                    return f"'{app_name}' was not found in installed applications."

        # --------------------------------------------------
        # APPLICATION CLOSE COMMANDS
        # --------------------------------------------------

        close_commands = {
            "close notepad": "notepad",
            "close calculator": "calculator",
            "close vs code": "vs code",
            "close vscode": "vs code",
            "close visual studio code": "vs code",
            "notepad band karo": "notepad",
            "calculator band karo": "calculator",
            "vs code band karo": "vs code",
            "vscode band karo": "vs code",
            "notepad close karo": "notepad",
            "calculator close karo": "calculator",
            "vs code close karo": "vs code",
            "vscode close karo": "vs code",
        }

        if normalized in close_commands:
            return self.computer.close_app(
                close_commands[normalized]
            )

        # --------------------------------------------------
        # READ-ONLY DESKTOP INFORMATION
        # --------------------------------------------------

        if normalized in {
            "what is my screen size",
            "tell me my screen size",
            "screen size",
        }:
            width, height = self.computer.get_screen_size()
            return f"Your screen size is {width} by {height} pixels."

        if normalized in {
            "what is my mouse position",
            "tell me my mouse position",
            "mouse position",
        }:
            x, y = self.computer.get_mouse_position()
            return f"Your mouse position is X {x}, Y {y}."

        # --------------------------------------------------
        # MOUSE AUTOMATION
        # --------------------------------------------------

        move_match = re.fullmatch(
            r"move\s+mouse\s+to\s+(-?\d+)\s*[, ]\s*(-?\d+)",
            normalized,
        )

        if move_match:
            x = int(move_match.group(1))
            y = int(move_match.group(2))
            return self.computer.move_mouse(x, y)

        spoken_match = re.fullmatch(
            r"move\s+mouse\s+to\s+(.+)",
            normalized,
        )

        if spoken_match:
            coordinates = self._parse_spoken_coordinates(
                spoken_match.group(1)
            )

            if coordinates is None:
                return None

            x, y = coordinates
            return self.computer.move_mouse(x, y)

        # --------------------------------------------------
        # KEYBOARD AUTOMATION
        # --------------------------------------------------

        type_match = re.match(
            r"^type\s*[: ]\s*(.+)$",
            command,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if type_match:
            text_to_type = type_match.group(1).strip()

            if not text_to_type:
                return None

            if len(text_to_type) > 200:
                return (
                    "Typing command is too long. "
                    "Maximum 200 characters allowed."
                )

            return self.computer.type_text(text_to_type)

        key_aliases = {
            "enter": "enter",
            "tab": "tab",
            "escape": "esc",
            "esc": "esc",
            "space": "space",
            "space bar": "space",
            "backspace": "backspace",
            "delete": "delete",
            "up": "up",
            "down": "down",
            "left": "left",
            "right": "right",
        }

        if normalized.startswith("press "):
            requested_key = normalized[6:].strip()
            approved_key = key_aliases.get(requested_key)

            if approved_key:
                return self.computer.press_key(approved_key)

        return None