
from core.llm_client import GeminiClient
from core.logger import setup_logger

from tools.computer_controller import ComputerController
from tools.permission_manager import PermissionManager
from agents.research_agent import ResearchAgent
from agents.coding_agent import CodingAgent
from agents.analysis_agent import AnalysisAgent
from agents.general_agent import GeneralAssistantAgent
from agents.agent_coordinator import AgentCoordinator

from memory.memory_router import MemoryCommandHandler
from tools.command_router import CommandRouter

from voice.speech_to_text import SpeechToText
from voice.text_to_speech import TextToSpeech


MAX_HISTORY_TURNS = 8

RESEARCH_PREFIXES = (
    "research ",
    "research:",
    "search the web for ",
    "search web for ",
    "web search ",
    "look up ",
)


def confirm_sensitive_action(prompt: str) -> bool:
    """Ask for explicit terminal approval before sensitive actions."""

    print("\n" + "=" * 55)
    print(prompt)
    print("=" * 55)

    try:
        response = input("Allow this action? (yes/no): ")
    except (EOFError, KeyboardInterrupt):
        print("Confirmation unavailable. Action denied.")
        return False

    approved = response.strip().lower() == "yes"

    if approved:
        print("Permission granted.")
    else:
        print("Permission denied.")

    return approved


def main() -> None:
    print("\nJARVIS AI - Voice Assistant")
    print("Speak in English or Roman Urdu.")
    print("Say 'exit' or 'quit' to stop.\n")

    # Initialize offline speech output.
    try:
        speaker = TextToSpeech()
    except Exception as exc:
        print(
            f"Speech output initialization failed: "
            f"{type(exc).__name__}: {exc}"
        )
        return

    # Initialize offline speech recognition.
    try:
        microphone = SpeechToText(model_size="small")
    except Exception as exc:
        print(
            f"Microphone/Whisper initialization failed: "
            f"{type(exc).__name__}: {exc}"
        )
        return

    # Initialize permission-protected computer commands.
    try:
        permission_manager = PermissionManager(
            confirmation_callback=confirm_sensitive_action
        )

        computer_controller = ComputerController(
            permission_manager=permission_manager
        )

        command_router = CommandRouter(
            computer=computer_controller
        )

        print("Computer permission system is available.")

    except Exception as exc:
        print(
            f"Computer control initialization failed: "
            f"{type(exc).__name__}: {exc}"
        )
        return

    # Initialize persistent memory.
    try:
        memory_router = MemoryCommandHandler()
        print("Persistent memory is available.")
    except Exception as exc:
        print(
            f"Memory initialization failed: "
            f"{type(exc).__name__}: {exc}"
        )
        return

    # Gemini is optional. Local commands work without it.
    jarvis = None

    try:
        jarvis = GeminiClient()
        print("Gemini chat is available.")
    except Exception as exc:
        print(
            f"Gemini chat unavailable: "
            f"{type(exc).__name__}: {exc}"
        )
        print(
            "Local computer and memory commands are still available."
        )

    # Initialize all specialist agents with the same Gemini client.
    research_agent = None
    agent_coordinator = None

    try:
        research_agent = ResearchAgent(
            gemini_client=jarvis
        )

        coding_agent = CodingAgent(
            gemini_client=jarvis
        )

        analysis_agent = AnalysisAgent(
            gemini_client=jarvis
        )

        general_agent = GeneralAssistantAgent(
            gemini_client=jarvis
        )

        # Register all specialist agents.
        agent_coordinator = AgentCoordinator(
            research_agent=research_agent,
            coding_agent=coding_agent,
            analysis_agent=analysis_agent,
            general_agent=general_agent,
        )

        print("Research Agent is available.")
        print("Coding Agent is available.")
        print("Analysis Agent is available.")
        print("General Assistant Agent is available.")
        print("Multi-Agent Coordinator is available.")

    except Exception as exc:
        print(
            f"Multi-Agent initialization failed: "
            f"{type(exc).__name__}: {exc}"
        )
        print("Local computer and memory commands remain available.")

    history: list[tuple[str, str]] = []

    # Initialize logging and microphone error recovery.
    logger = setup_logger()
    microphone_error_count = 0
    max_microphone_errors = 3

    print("\nJARVIS is ready. Listening now.")

    while True:
        # Recover safely from unexpected microphone errors.
        try:
            user_text = microphone.listen_and_transcribe()
            microphone_error_count = 0

        except Exception:
            microphone_error_count += 1

            logger.exception(
                "Unexpected microphone error (%s/%s).",
                microphone_error_count,
                max_microphone_errors,
            )

            print(
                f"Microphone error: "
                f"{microphone_error_count}/{max_microphone_errors}"
            )

            if microphone_error_count >= max_microphone_errors:
                print(
                    "Too many microphone errors. "
                    "JARVIS is shutting down safely."
                )
                break

            continue

        if not user_text or not user_text.strip():
            continue

        user_text = user_text.strip()

        print(f"\nYou said: {user_text}")

        command = user_text.lower().strip(" \t.,!?")
        command_words = command.split()

        # Exit command.
        if (
            command in {"exit", "quit", "goodbye"}
            or command_words[-1:] in [["exit"], ["quit"]]
        ):
            goodbye = "Allah Hafiz!"

            print(f"\nJARVIS: {goodbye}")

            try:
                speaker.speak(goodbye)
            except Exception as exc:
                print(
                    f"Goodbye speech failed: "
                    f"{type(exc).__name__}: {exc}"
                )

            break

        # Handle memory commands before computer commands.
        try:
            memory_response = memory_router.handle(user_text)

        except Exception as exc:
            print(
                f"Memory command failed: "
                f"{type(exc).__name__}: {exc}"
            )

            memory_response = (
                "I could not complete that memory command."
            )

        if memory_response is not None:
            print(f"\nJARVIS: {memory_response}\n")

            try:
                speaker.speak(memory_response)
            except Exception as exc:
                print(
                    f"Speech playback failed: "
                    f"{type(exc).__name__}: {exc}"
                )

            continue

        # Handle approved local computer commands.
        try:
            local_response = command_router.handle(user_text)

        except Exception as exc:
            print(
                f"Computer command failed: "
                f"{type(exc).__name__}: {exc}"
            )

            local_response = (
                "I could not complete that computer command."
            )

        if local_response is not None:
            print(f"\nJARVIS: {local_response}\n")

            try:
                speaker.speak(local_response)
            except Exception as exc:
                print(
                    f"Speech playback failed: "
                    f"{type(exc).__name__}: {exc}"
                )

            continue

        # Unsupported computer commands must not reach an AI agent.
        if command_router.is_computer_intent(user_text):
            message = (
                "I didn't recognize a supported computer command. "
                "Please repeat it clearly."
            )

            print(f"\nJARVIS: {message}\n")

            try:
                speaker.speak(message)
            except Exception as exc:
                print(
                    f"Speech playback failed: "
                    f"{type(exc).__name__}: {exc}"
                )

            continue

        # Preserve the existing explicit research command handling.
        research_query = None

        for prefix in RESEARCH_PREFIXES:
            if command.startswith(prefix):
                research_query = user_text[len(prefix):].strip()
                break

        if research_query is not None:
            if not research_query:
                message = (
                    "Please tell me what topic I should research."
                )

                print(f"\nJARVIS: {message}\n")

                try:
                    speaker.speak(message)
                except Exception as exc:
                    print(
                        f"Speech playback failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                continue

            if research_agent is None:
                message = (
                    "The Research Agent is currently unavailable."
                )

                print(f"\nJARVIS: {message}\n")

                try:
                    speaker.speak(message)
                except Exception as exc:
                    print(
                        f"Speech playback failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                continue

            print("\nJARVIS is researching the web...")

            try:
                result = research_agent.research(research_query)

                answer = result["answer"]

                print(f"\nJARVIS: {answer}\n")

                sources = result.get("sources", [])

                if sources:
                    print("Research Sources:")

                    for index, source in enumerate(
                        sources,
                        start=1
                    ):
                        print(f"\n[{index}] {source['title']}")
                        print(source["url"])

                else:
                    print("No web sources were returned.")

                try:
                    speaker.speak(answer)
                except Exception as exc:
                    print(
                        f"Speech playback failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

            except Exception as exc:
                message = (
                    "I could not complete the web research."
                )

                print(f"\nJARVIS: {message}")
                print(
                    f"Error: {type(exc).__name__}: {exc}"
                )

                try:
                    speaker.speak(message)
                except Exception as speech_exc:
                    print(
                        f"Speech playback failed: "
                        f"{type(speech_exc).__name__}: "
                        f"{speech_exc}"
                    )

            continue

        # Normal AI tasks require Gemini.
        if jarvis is None:
            unavailable = (
                "Gemini chat is currently unavailable. "
                "Local computer and memory commands are still working."
            )

            print(f"\nJARVIS: {unavailable}\n")

            try:
                speaker.speak(unavailable)
            except Exception as exc:
                print(
                    f"Speech playback failed: "
                    f"{type(exc).__name__}: {exc}"
                )

            continue

        if agent_coordinator is None:
            unavailable = (
                "The Multi-Agent system is currently unavailable."
            )

            print(f"\nJARVIS: {unavailable}\n")

            try:
                speaker.speak(unavailable)
            except Exception as exc:
                print(
                    f"Speech playback failed: "
                    f"{type(exc).__name__}: {exc}"
                )

            continue

        # Identify which agent should handle the task.
        try:
            selected_agent = agent_coordinator.task_router.route(
                user_text
            )

            print(
                f"\nJARVIS selected agent: "
                f"{selected_agent}"
            )

            task_for_agent = user_text

            # Add conversation history to general conversations only.
            if selected_agent == "general" and history:
                context_lines = []

                for previous_user, previous_answer in history:
                    context_lines.append(
                        f"User: {previous_user}"
                    )

                    context_lines.append(
                        f"JARVIS: {previous_answer}"
                    )

                conversation_context = "\n".join(context_lines)

                task_for_agent = (
                    f"{user_text}\n\n"
                    "Previous conversation:\n"
                    f"{conversation_context}\n\n"
                    "Use this previous context only when relevant "
                    "to the latest user message."
                )

            # Coordinator routes and executes the selected agent.
            result = agent_coordinator.execute(task_for_agent)

            answer = result.get("answer")

            if not isinstance(answer, str) or not answer.strip():
                print(
                    "The selected agent returned an empty or invalid answer."
                )
                continue

            answer = answer.strip()

            print(f"\nJARVIS: {answer}\n")

            history.append((user_text, answer))
            history = history[-MAX_HISTORY_TURNS:]

            try:
                print("JARVIS is speaking...")

                speaker.speak(answer)

                print("Speech playback finished.")

            except Exception as exc:
                print(
                    f"Speech playback failed: "
                    f"{type(exc).__name__}: {exc}"
                )

                print(
                    "The answer is available in the terminal."
                )

        except Exception as exc:
            print("\nJARVIS could not complete the task.")

            print(
                f"Error: {type(exc).__name__}: {exc}"
            )

            try:
                speaker.speak(
                    "I could not complete that task."
                )
            except Exception as speech_exc:
                print(
                    f"Speech playback failed: "
                    f"{type(speech_exc).__name__}: "
                    f"{speech_exc}"
                )


if __name__ == "__main__":
    main()
