
import base64
import shutil
import subprocess


class TextToSpeech:
    """Windows offline speech synthesis."""

    def __init__(self, rate: int = 175, volume: float = 1.0) -> None:
        self.volume = max(0.0, min(volume, 1.0))

        self.powershell = (
            shutil.which("powershell.exe")
            or shutil.which("powershell")
        )

        if not self.powershell:
            raise RuntimeError("Windows PowerShell was not found.")

    def speak(self, text: str) -> None:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Speech text must be non-empty.")

        encoded_text = base64.b64encode(
            text.strip().encode("utf-8")
        ).decode("ascii")

        script = f"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech

$text = [System.Text.Encoding]::UTF8.GetString(
    [System.Convert]::FromBase64String('{encoded_text}')
)

$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.Volume = {round(self.volume * 100)}
$synth.Rate = 0

try {{
    $synth.Speak($text)
}}
finally {{
    $synth.Dispose()
}}
"""

        result = subprocess.run(
            [
                self.powershell,
                "-NoProfile",
                "-Command",
                script,
            ],
            check=False,
            timeout=120,
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"Windows speech process failed: {result.returncode}"
            )


def main() -> None:
    speaker = TextToSpeech()

    print("First speech test...")
    speaker.speak("Hello. This is the first JARVIS test.")

    print("Second speech test...")
    speaker.speak("Hello again. This is the second JARVIS test.")

    print("Both speech commands completed.")


if __name__ == "__main__":
    main()
