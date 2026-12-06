
import tempfile
import time
from pathlib import Path

import speech_recognition as sr
from faster_whisper import WhisperModel


class SpeechToText:
    """Capture microphone audio and transcribe it locally with Whisper."""

    INITIAL_PROMPT = (
        "JARVIS voice assistant commands. "
        "Open Notepad. Open Calculator. Open Visual Studio Code. "
        "What is my screen size? What is my mouse position? "
        "Move mouse to five hundred three hundred. "
        "Move mouse to coordinates five hundred three hundred. "
        "Type text. Press Enter. Press Escape. "
        "The speaker may use English or Roman Urdu."
    )

    def __init__(
        self,
        model_size: str = "small",
        microphone_index: int | None = None,
    ) -> None:
        self.microphone_index = microphone_index
        self.recognizer = sr.Recognizer()
        self.last_status = "idle"

        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 1.2
        self.recognizer.non_speaking_duration = 0.6

        print(f"Loading Whisper '{model_size}' model...")

        self.model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
        )

        print("Whisper model ready.")


    def listen_and_transcribe(
        self,
        timeout: int = 10,
        phrase_time_limit: int = 30,
    ) -> str:
        """Record one phrase and return its locally generated transcription."""

        self.last_status = "listening"

        try:
            with sr.Microphone(
                device_index=self.microphone_index
            ) as source:
                print("\nSpeak now...")

                self.recognizer.adjust_for_ambient_noise(
                    source,
                    duration=0.5,
                )

                audio = self.recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit,
                )

        except sr.WaitTimeoutError:
            self.last_status = "timeout"
            print("No speech detected before timeout.")
            return ""

        except (OSError, AttributeError) as exc:
            self.last_status = "microphone_error"
            print(f"Microphone error: {exc}")
            return ""

        temp_path = None

        try:
            audio_bytes = audio.get_wav_data()

            with tempfile.NamedTemporaryFile(
                suffix=".wav",
                delete=False,
            ) as temp_file:
                temp_path = Path(temp_file.name)
                temp_file.write(audio_bytes)

            segments, _info = self.model.transcribe(
                str(temp_path),
                task="transcribe",
                beam_size=5,
                temperature=0.0,
                initial_prompt=self.INITIAL_PROMPT,
                condition_on_previous_text=False,
                vad_filter=True,
                vad_parameters={
                    "min_silence_duration_ms": 500,
                },
            )

            text = " ".join(
                segment.text.strip()
                for segment in segments
                if segment.text.strip()
            ).strip()

            if text:
                self.last_status = "success"
                print(f"Recognized: {text}")
            else:
                self.last_status = "no_text"
                print("Speech was captured, but no text was recognized.")

            return text

        except Exception as exc:
            self.last_status = "transcription_error"
            print(
                f"Transcription error: {type(exc).__name__}: {exc}"
            )
            return ""

        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)



    def transcribe_audio_file(self, audio_path: str | Path, beam_size: int = 5) -> str:
        """Transcribe an existing audio file locally with Whisper."""

        self.last_status = "transcribing"

        try:
            file_path = Path(audio_path)

            if not file_path.is_file():
                raise FileNotFoundError(
                    f"Audio file not found: {file_path}"
                )

            transcription_started = time.perf_counter()

            segments, info = self.model.transcribe(
                str(file_path),
                task="transcribe",
                beam_size=beam_size,
                temperature=0.0,
                initial_prompt=self.INITIAL_PROMPT,
                condition_on_previous_text=False,
                vad_filter=True,
                vad_parameters={
                    "min_silence_duration_ms": 500,
                },
            )

            text = " ".join(
                segment.text.strip()
                for segment in segments
                if segment.text.strip()
            ).strip()

            transcription_elapsed = time.perf_counter() - transcription_started
            audio_duration = getattr(info, "duration", None)

            if isinstance(audio_duration, (int, float)):
                print(
                    f"[WHISPER TIMING] Processing: {transcription_elapsed:.2f}s | "
                    f"Audio duration: {info.duration:.2f}s",
                    flush=True,
            )
            else:
                print(
                    f"[WHISPER TIMING] Processing: {transcription_elapsed:.2f}s",
                    flush=True,
                )

            if text:
                self.last_status = "success"
                print(f"Recognized: {text}")
            else:
                self.last_status = "no_text"
                print("Audio was processed, but no text was recognized.")

            return text

        except Exception as exc:
            self.last_status = "transcription_error"
            print(
                f"Audio transcription error: "
                f"{type(exc).__name__}: {exc}"
            )
            return ""



def main() -> None:
    try:
        speech = SpeechToText(model_size="small")
    except Exception as exc:
        print(
            f"Could not initialize speech recognition: "
            f"{type(exc).__name__}: {exc}"
        )
        return

    print("\nJARVIS Offline Speech Test")
    print("Speak in English or Roman Urdu.")
    print("Say 'exit' in English to stop.")

    while True:
        text = speech.listen_and_transcribe()

        if text.strip().lower() == "exit":
            print("Speech test ended.")
            break


if __name__ == "__main__":
    main()
