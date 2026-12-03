
import queue
import threading
from queue import Empty
from typing import Any
from tkinter import messagebox

from ui.dashboard_controller import DashboardController


class DashboardRuntime:
    """Connect dashboard widgets to JARVIS using background workers."""

    def __init__(self, root, dashboard) -> None:
        self.root = root
        self.dashboard = dashboard

        self.result_queue: queue.Queue[dict[str, Any]] = queue.Queue()
        self.permission_queue: queue.Queue[dict[str, Any]] = queue.Queue()

        self.busy = False
        self.closing = False
        self.worker_thread: threading.Thread | None = None

            # Conversation Mode state.
        self.conversation_active = False
        self.conversation_stop_event = threading.Event()

        self.controller = DashboardController(
            permission_callback=self._request_permission_from_worker,
        )

        self._configure_dashboard()
        self.root.after(100, self._poll_results)

    def _configure_dashboard(self) -> None:
        status = self.controller.get_status()

        if status["ai_available"]:
            self.dashboard.system_status.configure(
                text="GEMINI CONNECTED",
                fg=self.dashboard.GREEN,
            )
            self.dashboard.activity_status.configure(
                text="AI agents initialized.\nWaiting for your message.",
            )
        else:
            self.dashboard.system_status.configure(
                text="AI UNAVAILABLE",
                fg=self.dashboard.ORANGE,
            )
            self.dashboard.activity_status.configure(
                text=str(status["message"]),
            )

        self._refresh_memory_count()

        self.dashboard.security_status.configure(
            text=str(
                status.get(
                    "security_status",
                    "Permission status unavailable.",
                )
            ),
            fg=self.dashboard.GREEN,
        )

        # Memory and computer commands work without Gemini.
        self.dashboard.send_button.configure(
            command=self.send_message,
        )
        self.dashboard.send_button.configure(
            state="normal",
        )

        self.dashboard.message_input.bind(
            "<Return>",
            self._on_enter,
        )

        self.dashboard.voice_button.configure(
            text="Push to Talk",
            command=self.start_voice_input,
            state="normal",
        )

                # Conversation Mode button states.
        self.dashboard.start_conversation_button.configure(
            text="Start Conversation",
            command=self.start_conversation,
            state="normal",
        )

        self.dashboard.stop_conversation_button.configure(
            text="Stop Conversation",
            command=self.stop_conversation,
            state="disabled",
        )

    def _refresh_memory_count(self) -> None:
        """Refresh the dashboard with the current saved-memory count."""

        try:
            self.dashboard.memory_count.configure(
                text=str(self.controller.memory_count),
            )
        except Exception:
            # Keep the dashboard responsive if the count cannot be read.
            pass

    def _refresh_security_status(self, approved: bool) -> None:
        """Display the latest permission decision without changing protection."""

        try:
            status = self.controller.get_status()

            protection = status.get(
                "security_status",
                "Permission protection active.",
            )

            decision = (
                "Last decision: APPROVED"
                if approved
                else "Last decision: DENIED"
            )

            self.dashboard.security_status.configure(
                text=f"{protection}\n{decision}",
                fg=(
                    self.dashboard.GREEN
                    if approved
                    else self.dashboard.ORANGE
                ),
            )
        except Exception:
            # A display failure must never affect permission handling.
            pass

    def _request_permission_from_worker(self, prompt: str) -> bool:
        """Request approval from the Tkinter main thread."""

        if self.closing:
            return False

        request = {
            "prompt": prompt,
            "event": threading.Event(),
            "approved": False,
        }

        self.permission_queue.put(request)

        if not request["event"].wait(timeout=120):
            request["approved"] = False
            request["event"].set()
            return False

        return request["approved"] is True

    def _process_permission_requests(self) -> None:
        """Display permission dialogs on the main UI thread."""

        while not self.closing:
            try:
                request = self.permission_queue.get_nowait()
            except Empty:
                break

            event = request["event"]

            if event.is_set():
                continue

            approved = False

            try:
                approved = messagebox.askyesno(
                    "JARVIS Permission Required",
                    request["prompt"],
                    parent=self.root,
                ) is True
            except Exception:
                approved = False

            request["approved"] = approved
            event.set()

            # Update SECURITY panel after every permission decision.
            self._refresh_security_status(approved)

    def _deny_pending_permissions(self) -> None:
        """Deny all pending permission requests during shutdown."""

        while True:
            try:
                request = self.permission_queue.get_nowait()
            except Empty:
                break

            request["approved"] = False
            request["event"].set()

    def _on_enter(self, event=None):
        self.send_message()
        return "break"

    def _set_busy(self, message: str) -> None:
        self.busy = True
        self.dashboard.send_button.configure(state="disabled")
        self.dashboard.voice_button.configure(state="disabled")
        self.dashboard.start_conversation_button.configure(state="disabled")
        self.dashboard.stop_conversation_button.configure(state="disabled")
        self.dashboard.activity_status.configure(text=message)

    def _set_idle(self) -> None:
        self.busy = False
        self.worker_thread = None

        if self.closing:
            return

        self.dashboard.send_button.configure(state="normal")
        self.dashboard.voice_button.configure(state="normal")
        self.dashboard.start_conversation_button.configure(state="normal")
        self.dashboard.stop_conversation_button.configure(state="disabled")
        self.dashboard.message_input.focus_set()

    def send_message(self) -> None:
        if self.closing or self.busy:
            return

        message = self.dashboard.message_input.get().strip()

        if not message:
            return

        if len(message) > 10000:
            self._append_message(
                "JARVIS",
                "Message is too long. Maximum length is 10000 characters.",
            )
            return

        # Capture the selected agent before starting the worker.
        selected_agent = self.dashboard.agent_selector.get().strip().lower()

        if not selected_agent:
            selected_agent = "auto"

        self.dashboard.message_input.delete(0, "end")
        self._append_message("YOU", message)

        self._set_busy("Processing your request...\nPlease wait.")

        self._start_worker(
            target=self._process_message,
            args=(message, selected_agent),
            name="JARVIS-AI-Worker",
        )

    def start_conversation(self) -> None:
        """Start continuous voice conversation in a background worker."""

        if self.closing or self.busy:
            return

        self.conversation_stop_event.clear()
        self.conversation_active = True

        self._set_busy(
            "Conversation Mode active.\nListening for your message..."
        )

        self.dashboard.stop_conversation_button.configure(
            state="normal"
        )

        self._start_worker(
            target=self._process_conversation,
            name="JARVIS-Conversation-Worker",
        )

    def stop_conversation(self) -> None:
        """Request the active conversation to stop safely."""

        if not self.conversation_active:
            return

        self.conversation_active = False
        self.conversation_stop_event.set()

        self.dashboard.activity_status.configure(
            text="Stopping Conversation Mode...\n"
            "Waiting for the current operation to finish."
        )

    def start_voice_input(self) -> None:
        """Start one microphone capture without blocking Tkinter."""

        if self.closing or self.busy:
            return

        self._set_busy(
            "Listening...\nSpeak clearly into your microphone.",
        )

        self._start_worker(
            target=self._process_voice,
            name="JARVIS-Voice-Worker",
        )


    def _start_worker(
        self,
        target,
        args: tuple = (),
        name: str = "JARVIS-Worker",
    ) -> None:
        try:
            worker = threading.Thread(
                target=target,
                args=args,
                daemon=True,
                name=name,
            )
            self.worker_thread = worker
            worker.start()

        except Exception as exc:
            self.worker_thread = None

            # Reset Conversation Mode if its worker cannot start.
            if name == "JARVIS-Conversation-Worker":
                self.conversation_active = False
                self.conversation_stop_event.set()

            self._append_message(
                "JARVIS",
                f"Unable to start worker: {type(exc).__name__}: {exc}",
            )

            self.dashboard.activity_status.configure(
                text="Worker startup failed.\nPlease try again.",
            )

            self._set_idle()

    def _process_message(
        self,
        message: str,
        selected_agent: str = "auto",
    ) -> None:
        try:
            result = self.controller.process_message(
                message,
                selected_agent=selected_agent,
            )

            if not isinstance(result, dict):
                raise TypeError("Invalid AI response format.")

        except Exception as exc:
            result = {
                "status": "processing_failed",
                "agent": None,
                "answer": (
                    f"JARVIS encountered an error: "
                    f"{type(exc).__name__}: {exc}"
                ),
                "sources": [],
            }

        self.result_queue.put(result)


    def _process_conversation(self) -> None:
        """Run continuous voice conversations in a background worker."""

        try:
            from voice.speech_to_text import SpeechToText
            from voice.text_to_speech import TextToSpeech

            # Load Whisper only once for the entire conversation.
            speech = SpeechToText(model_size="small")
            speaker = TextToSpeech()

            while (
                self.conversation_active
                and not self.conversation_stop_event.is_set()
            ):
                recognized_text = speech.listen_and_transcribe()

                # Stop requested while microphone was listening.
                if self.conversation_stop_event.is_set():
                    break

                # Silence is normal; continue listening.
                if not recognized_text or not recognized_text.strip():
                    if speech.last_status == "timeout":
                        self.conversation_stop_event.wait(0.2)
                        continue

                    if speech.last_status == "no_text":
                        self.conversation_stop_event.wait(0.2)
                        continue

                    if speech.last_status in (
                        "microphone_error",
                        "transcription_error",
                    ):
                        self.result_queue.put({
                            "status": "voice_processing_failed",
                            "agent": "voice",
                            "answer": (
                                "Conversation Mode stopped because of a "
                                f"{speech.last_status.replace('_', ' ')}."
                                " Please check your microphone and try again."
                            ),
                            "sources": [],
                        })
                        break

                    continue

                message = recognized_text.strip()

                # Handle voice commands to end Conversation Mode.
                exit_commands = {
                    "exit",
                    "quit",
                    "goodbye",
                    "allah hafiz",
                }

                normalized_command = " ".join(
                    message.casefold().split()
                ).rstrip(".,!?؛:")

                if normalized_command in exit_commands:
                    goodbye = "Allah Hafiz!"

                    try:
                        speaker.speak(goodbye)
                        voice_spoken = True
                    except Exception as exc:
                        voice_spoken = False
                        print(
                            f"Goodbye speech failed: "
                            f"{type(exc).__name__}: {exc}"
                        )

                    self.result_queue.put({
                        "status": "conversation_ended",
                        "agent": "voice",
                        "answer": goodbye,
                        "sources": [],
                        "voice_request": True,
                        "voice_spoken": voice_spoken,
                    })

                    self.conversation_active = False
                    self.conversation_stop_event.set()
                    break

                if len(message) > 10000:
                    self.result_queue.put({
                        "status": "voice_input_too_long",
                        "agent": "voice",
                        "answer": "Your voice message is too long.",
                        "sources": [],
                    })
                    continue

                self.result_queue.put({
                    "status": "voice_recognized",
                    "agent": "voice",
                    "answer": f"Recognized: {message}",
                    "sources": [],
                    "voice_intermediate": True,
                })

                try:
                    # Keep automatic agent routing for voice conversations.
                    result = self.controller.process_message(message)

                    if not isinstance(result, dict):
                        raise TypeError("Invalid AI response format.")

                except Exception as exc:
                    result = {
                        "status": "processing_failed",
                        "agent": "JARVIS",
                        "answer": (
                            f"JARVIS encountered an error: "
                            f"{type(exc).__name__}: {exc}"
                        ),
                        "sources": [],
                    }

                answer = result.get("answer", "")

                if isinstance(answer, str) and answer.strip():
                    try:
                        speaker.speak(answer)
                        result["voice_spoken"] = True
                    except Exception as exc:
                        result["voice_spoken"] = False
                        result["voice_error"] = (
                            f"{type(exc).__name__}: {exc}"
                        )
                else:
                    result["voice_spoken"] = False

                result["voice_request"] = True
                self.result_queue.put(result)

        except Exception as exc:
            self.result_queue.put({
                "status": "voice_processing_failed",
                "agent": "voice",
                "answer": (
                    f"Conversation Mode failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
                "sources": [],
            })

        finally:
            self.conversation_active = False
            self.result_queue.put({
                "conversation_stopped": True,
            })


    def _process_voice(self) -> None:
        """Capture, transcribe, process, and speak in the worker thread."""

        try:
            from voice.speech_to_text import SpeechToText

            speech = SpeechToText(model_size="small")
            recognized_text = speech.listen_and_transcribe()

            if not recognized_text or not recognized_text.strip():
                self.result_queue.put({
                    "status": "voice_no_speech",
                    "agent": "voice",
                    "answer": (
                        "I could not recognize your speech. "
                        "Please check your microphone and try again."
                    ),
                    "sources": [],
                })
                return

            message = recognized_text.strip()

            if len(message) > 10000:
                self.result_queue.put({
                    "status": "voice_input_too_long",
                    "agent": "voice",
                    "answer": "Your voice message is too long.",
                    "sources": [],
                })
                return

            self.result_queue.put({
                "status": "voice_recognized",
                "agent": "voice",
                "answer": f"Recognized: {message}",
                "sources": [],
                "voice_intermediate": True,
            })

            # Voice input continues to use automatic agent routing.
            result = self.controller.process_message(message)

            if not isinstance(result, dict):
                raise TypeError("Invalid AI response format.")

            answer = result.get("answer", "")

            if isinstance(answer, str) and answer.strip():
                try:
                    from voice.text_to_speech import TextToSpeech

                    speaker = TextToSpeech()
                    speaker.speak(answer)
                    result["voice_spoken"] = True

                except Exception as exc:
                    result["voice_spoken"] = False
                    result["voice_error"] = (
                        f"{type(exc).__name__}: {exc}"
                    )
            else:
                result["voice_spoken"] = False

            result["voice_request"] = True
            self.result_queue.put(result)

        except Exception as exc:
            self.result_queue.put({
                "status": "voice_processing_failed",
                "agent": "voice",
                "answer": (
                    f"Voice processing failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
                "sources": [],
            })


    def _poll_results(self) -> None:
        if self.closing:
            return

        self._process_permission_requests()

        try:
            while True:
                result = self.result_queue.get_nowait()

                # Handle Conversation Mode shutdown.
                if result.get("conversation_stopped"):
                    self.conversation_active = False
                    self.conversation_stop_event.clear()

                    self._append_message(
                        "JARVIS",
                        "Conversation Mode stopped.",
                    )

                    self._set_idle()
                    continue

                if result.get("voice_intermediate"):
                    self._append_message(
                        "JARVIS",
                        result.get("answer", ""),
                    )
                    self.dashboard.activity_status.configure(
                        text=(
                            "Speech recognized.\n"
                            "Processing your request..."
                        ),
                    )
                    continue

                self._display_result(result)

        except Empty:
            pass

        if not self.closing:
            self.root.after(100, self._poll_results)

    def _display_result(self, result: dict[str, Any]) -> None:
        if self.closing:
            return

        answer = result.get("answer", "No response was returned.")
        agent = result.get("agent") or "JARVIS"
        status = result.get("status", "unknown")

        if not isinstance(answer, str):
            answer = str(answer)

        self._append_message(
            f"JARVIS ({agent.upper()})",
            answer,
        )

        # Refresh memory count after every completed request.
        self._refresh_memory_count()

        sources = result.get("sources", [])

        if isinstance(sources, list) and sources:
            self._append_message("SOURCES", "")

            for index, source in enumerate(sources, start=1):
                if not isinstance(source, dict):
                    continue

                title = str(source.get("title", "Untitled"))
                url = str(source.get("url", ""))

                self._append_message(
                    f"Source {index}",
                    f"{title}\n{url}",
                )

        activity = (
            f"Last task status: {status}\n"
            f"Selected agent: {agent}"
        )

        if result.get("voice_request"):
            if result.get("voice_spoken"):
                activity += "\nVoice response completed."
            elif result.get("voice_error"):
                activity += (
                    "\nText response ready; speech output failed."
                )

        self.dashboard.activity_status.configure(text=activity)

        # Keep Conversation Mode active between voice turns.
        if not self.conversation_active:
            self._set_idle()

    def _display_result(self, result: dict[str, Any]) -> None:
        if self.closing:
            return

        answer = result.get("answer", "No response was returned.")
        agent = result.get("agent") or "JARVIS"
        status = result.get("status", "unknown")

        if not isinstance(answer, str):
            answer = str(answer)

        self._append_message(
            f"JARVIS ({agent.upper()})",
            answer,
        )

        # Refresh memory count after every completed request.
        self._refresh_memory_count()

        sources = result.get("sources", [])

        if isinstance(sources, list) and sources:
            self._append_message("SOURCES", "")

            for index, source in enumerate(sources, start=1):
                if not isinstance(source, dict):
                    continue

                title = str(source.get("title", "Untitled"))
                url = str(source.get("url", ""))

                self._append_message(
                    f"Source {index}",
                    f"{title}\n{url}",
                )

        activity = f"Last task status: {status}\nSelected agent: {agent}"

        if result.get("voice_request"):
            if result.get("voice_spoken"):
                activity += "\nVoice response completed."
            elif result.get("voice_error"):
                activity += "\nText response ready; speech output failed."

        self.dashboard.activity_status.configure(text=activity)

        self._set_idle()

    def _append_message(self, speaker: str, message: str) -> None:
        if self.closing:
            return

        chat = self.dashboard.chat_display
        chat.configure(state="normal")
        chat.insert("end", f"\n{speaker}\n")

        if message:
            chat.insert("end", f"{message}\n")

        chat.insert("end", "\n")
        chat.see("end")
        chat.configure(state="disabled")

    def is_worker_running(self) -> bool:
        """Return whether the active background worker is still running."""

        worker = self.worker_thread

        return (
            worker is not None
            and worker.is_alive()
        )

    def shutdown(self) -> None:
        if self.closing:
            return

        self.closing = True

        # Stop Conversation Mode during application shutdown.
        self.conversation_active = False
        self.conversation_stop_event.set()

        self._deny_pending_permissions()