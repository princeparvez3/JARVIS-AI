
from core.config import get_settings
from core.logger import setup_logger


def main() -> None:
    settings = get_settings()
    logger = setup_logger()

    logger.info("%s foundation starting.", settings.app_name)
    logger.info("Configuration loaded successfully.")
    logger.info("Configured AI provider: %s", settings.ai_provider)
    logger.info("AI API calls are not enabled yet.")

    print(f"\n{settings.app_name}")
    print("-" * len(settings.app_name))
    print("Foundation initialized successfully.")
    print(f"Configured provider: {settings.ai_provider}")
    print("AI connection: Not configured yet.")


if __name__ == "__main__":
    main()
