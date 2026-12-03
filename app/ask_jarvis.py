
from core.llm_client import GeminiClient


MAX_HISTORY_TURNS = 8


def main() -> None:
    print("\nJARVIS AI — Terminal Assistant")
    print("Roman Urdu conversation enabled.")
    print("Type 'exit' to close.\n")

    try:
        jarvis = GeminiClient()
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        return

    # Current session ki conversation history.
    history = []

    while True:
        try:
            prompt = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nJARVIS: Session closed.")
            break

        if prompt.lower() in {"exit", "quit"}:
            print("JARVIS: Allah Hafiz!")
            break

        if not prompt:
            continue

        # Pichli conversation ko current request ke saath bhejein.
        context = ""

        if history:
            context = "Previous conversation:\n"
            for user_message, assistant_message in history:
                context += (
                    f"User: {user_message}\n"
                    f"JARVIS: {assistant_message}\n"
                )
            context += "\n"

        full_prompt = (
            f"{context}"
            f"Latest user message: {prompt}\n"
            "Is latest message ka jawab do aur previous "
            "conversation ko context ke taur par use karo."
        )

        try:
            answer = jarvis.generate_response(full_prompt)
            print(f"\nJARVIS: {answer}\n")

            # Sirf successful exchanges history mein save honge.
            history.append((prompt, answer))
            history = history[-MAX_HISTORY_TURNS:]

        except Exception as exc:
            print(
                "\nJARVIS: Request complete nahi ho saki. "
                "Internet, API quota aur model settings check karein."
            )
            print(f"Error type: {type(exc).__name__}\n")


if __name__ == "__main__":
    main()
