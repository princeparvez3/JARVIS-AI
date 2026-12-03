
from core.config import get_settings
from core.llm_client import GeminiClient


def main() -> None:
    settings = get_settings()

    print("Checking Gemini configuration...")
    print(f"Model configured: {settings.gemini_model}")
    print(f"API key present: {bool(settings.gemini_api_key)}")

    if not settings.gemini_api_key:
        print("API key missing. Check your local .env file.")
        return

    print("Sending one short test request...")

    try:
        jarvis = GeminiClient()
        answer = jarvis.generate_response(
            "Reply with exactly: JARVIS connection successful."
        )
        print(f"Gemini reply: {answer}")
    except Exception as exc:
        print("Gemini request failed.")
        print(f"Error type: {type(exc).__name__}")
        print(f"Details: {exc}")


if __name__ == "__main__":
    main()
