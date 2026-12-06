
import time

from google import genai
from google.genai import types

from core.config import Settings, get_settings


class GeminiClient:
    """Reusable client for Gemini text generation."""

    MAX_ATTEMPTS = 3
    RETRY_DELAYS = (1, 2)

    RETRYABLE_STATUS_CODES = {
        429,
        500,
        502,
        503,
        504,
    }

    def __init__(
        self,
        settings: Settings | None = None,
        client=None,
    ) -> None:
        self.settings = settings or get_settings()

        if not self.settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY is missing. Add it to the local .env file."
            )

        self._client = client or genai.Client(
            api_key=self.settings.gemini_api_key,
            http_options=types.HttpOptions(timeout=60000),
        )


    @classmethod
    def _is_retryable_error(cls, error: Exception) -> bool:
        """Check whether a Gemini API error is temporary."""

        current = error
        visited = set()

        while current is not None and id(current) not in visited:
            visited.add(id(current))

            if isinstance(current, (TimeoutError, ConnectionError)):
                return True

            error_name = type(current).__name__.lower()

            retryable_network_errors = (
                "timeout",
                "networkerror",
                "connecterror",
                "readerror",
                "writeerror",
                "remoteprotocolerror",
                "pooltimeout",
            )

            if any(
                name in error_name
                for name in retryable_network_errors
            ):
                return True

            status_code = getattr(current, "code", None)

            if status_code is None:
                status_code = getattr(current, "status_code", None)

            if status_code is None:
                response = getattr(current, "response", None)
                status_code = getattr(response, "status_code", None)

            if status_code in cls.RETRYABLE_STATUS_CODES:
                return True

            status_name = str(
                getattr(current, "status", "")
            ).upper()

            if status_name in {
                "UNAVAILABLE",
                "RESOURCE_EXHAUSTED",
                "INTERNAL",
                "DEADLINE_EXCEEDED",
            }:
                return True

            current = (
                getattr(current, "__cause__", None)
                or getattr(current, "__context__", None)
            )

        return False


    def _generate_with_retry(self, full_prompt: str):
        """Retry Gemini requests after temporary server errors."""

        for attempt in range(self.MAX_ATTEMPTS):
            try:
                return self._client.models.generate_content(
                    model=self.settings.gemini_model,
                    contents=full_prompt,
                )

            except Exception as exc:
                final_attempt = attempt == self.MAX_ATTEMPTS - 1

                if (
                    final_attempt
                    or not self._is_retryable_error(exc)
                ):
                    raise

                time.sleep(self.RETRY_DELAYS[attempt])

        raise RuntimeError("Gemini request failed unexpectedly.")


    def _transcribe_with_retry(
        self,
        audio_data: bytes,
        mime_type: str,
    ):
        """Send audio to Gemini with retry handling."""

        prompt = (
            "Transcribe the spoken audio accurately. "
            "Return only the words actually spoken, without explanations "
            "or additional commentary. "
            "Preserve the original spoken language. "
            "If the speaker uses Roman Urdu, write it in Latin letters. "
            "Do not translate the speech into another language."
        )

        contents = [
            prompt,
            types.Part.from_bytes(
                data=audio_data,
                mime_type=mime_type,
            ),
        ]

        for attempt in range(self.MAX_ATTEMPTS):
            try:
                return self._client.models.generate_content(
                    model=self.settings.gemini_model,
                    contents=contents,
                )

            except Exception as exc:
                final_attempt = attempt == self.MAX_ATTEMPTS - 1

                if (
                    final_attempt
                    or not self._is_retryable_error(exc)
                ):
                    raise

                time.sleep(self.RETRY_DELAYS[attempt])

        raise RuntimeError("Gemini audio transcription failed.")

    def transcribe_audio(
        self,
        audio_data: bytes,
        mime_type: str = "audio/webm",
    ) -> str:
        """Transcribe uploaded audio using Gemini."""

        if not isinstance(audio_data, bytes) or not audio_data:
            raise ValueError("Audio data must be non-empty bytes.")

        if not isinstance(mime_type, str) or not mime_type.startswith("audio/"):
            raise ValueError("A valid audio MIME type is required.")

        response = self._transcribe_with_retry(
            audio_data,
            mime_type,
        )

        transcript = response.text

        if not transcript or not transcript.strip():
            raise RuntimeError("Gemini returned an empty transcript.")

        return transcript.strip()


    def generate_response(self, prompt: str) -> str:
        """Generate a text response from Gemini."""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt must be a non-empty string.")


        instructions = (
            "You are JARVIS, a helpful personal AI assistant. "
            "By default, reply in natural Roman Urdu written using English "
            "letters, matching the user's conversational style. "
            "Keep technical terms in English when appropriate. "
            "If the user explicitly requests English or another language, "
            "follow that request. "
            "Understand the user's intent and answer helpfully; do not "
            "merely translate their words. "
            "Use clean, natural, conversational formatting. "
            "Do not use Markdown heading syntax such as #, ##, or ### "
            "for ordinary responses. "
            "Use short paragraphs and simple bullet points when needed. "
            "You may use bold text for important terms. "
            "Preserve Markdown code blocks and inline code when providing "
            "programming examples. "
            "Avoid unnecessary headings, excessive formatting, and "
            "decorative symbols."
        )

        full_prompt = (
            f"{instructions}\n\n"
            f"User message: {prompt.strip()}"
        )

        response = self._generate_with_retry(full_prompt)

        answer = response.text

        if not answer or not answer.strip():
            raise RuntimeError("Gemini returned an empty response.")

        return answer.strip()
