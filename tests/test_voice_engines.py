
import base64
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from voice.speech_to_text import SpeechToText
from voice.text_to_speech import TextToSpeech


class TestSpeechToText(unittest.TestCase):

    @patch("voice.speech_to_text.WhisperModel")
    @patch("voice.speech_to_text.sr.Recognizer")
    def test_whisper_uses_local_cpu_int8_configuration(
        self,
        mock_recognizer,
        mock_whisper,
    ):
        speech = SpeechToText(model_size="small")

        mock_recognizer.assert_called_once()
        mock_whisper.assert_called_once_with(
            "small",
            device="cpu",
            compute_type="int8",
        )

        self.assertEqual(speech.microphone_index, None)

    @patch("voice.speech_to_text.sr.Microphone")
    @patch("voice.speech_to_text.WhisperModel")
    @patch("voice.speech_to_text.sr.Recognizer")
    def test_audio_is_transcribed_by_local_whisper(
        self,
        mock_recognizer_class,
        mock_whisper_class,
        mock_microphone,
    ):
        speech = SpeechToText()

        source = MagicMock()
        mock_microphone.return_value.__enter__.return_value = source

        audio = MagicMock()
        audio.get_wav_data.return_value = b"fake-wav-audio"

        recognizer = mock_recognizer_class.return_value
        recognizer.listen.return_value = audio

        whisper = mock_whisper_class.return_value
        whisper.transcribe.return_value = (
            iter([
                SimpleNamespace(text=" Hello "),
                SimpleNamespace(text=" JARVIS "),
            ]),
            MagicMock(),
        )

        result = speech.listen_and_transcribe()

        self.assertEqual(result, "Hello JARVIS")

        recognizer.adjust_for_ambient_noise.assert_called_once_with(
            source,
            duration=0.5,
        )

        recognizer.listen.assert_called_once()

        whisper.transcribe.assert_called_once()
        args, kwargs = whisper.transcribe.call_args

        self.assertFalse(Path(args[0]).exists())
        self.assertEqual(kwargs["task"], "transcribe")
        self.assertEqual(kwargs["beam_size"], 5)
        self.assertEqual(kwargs["temperature"], 0.0)
        self.assertTrue(kwargs["vad_filter"])

    @patch("voice.speech_to_text.sr.Microphone")
    @patch("voice.speech_to_text.WhisperModel")
    @patch("voice.speech_to_text.sr.Recognizer")
    def test_microphone_timeout_returns_empty_text(
        self,
        mock_recognizer_class,
        mock_whisper_class,
        mock_microphone,
    ):
        speech = SpeechToText()

        recognizer = mock_recognizer_class.return_value

        import speech_recognition as sr

        recognizer.listen.side_effect = sr.WaitTimeoutError()

        result = speech.listen_and_transcribe()

        self.assertEqual(result, "")
        mock_whisper_class.return_value.transcribe.assert_not_called()

    @patch("voice.speech_to_text.WhisperModel")
    @patch("voice.speech_to_text.sr.Recognizer")
    def test_existing_audio_file_is_transcribed(
        self,
        mock_recognizer,
        mock_whisper,
    ):
        speech = SpeechToText()

        whisper = mock_whisper.return_value
        whisper.transcribe.return_value = (
            iter([
                SimpleNamespace(text=" Hello "),
                SimpleNamespace(text=" JARVIS "),
            ]),
            MagicMock(),
        )

        with patch("voice.speech_to_text.Path.is_file", return_value=True):
            result = speech.transcribe_audio_file("sample.webm")

        self.assertEqual(result, "Hello JARVIS")
        self.assertEqual(speech.last_status, "success")

        args, kwargs = whisper.transcribe.call_args

        self.assertEqual(args[0], "sample.webm")
        self.assertEqual(kwargs["task"], "transcribe")
        self.assertEqual(kwargs["beam_size"], 5)
        self.assertTrue(kwargs["vad_filter"])


class TestTextToSpeech(unittest.TestCase):

    @patch("voice.text_to_speech.shutil.which")
    @patch("voice.text_to_speech.subprocess.run")
    def test_speech_uses_windows_offline_synthesizer(
        self,
        mock_run,
        mock_which,
    ):
        mock_which.return_value = "powershell.exe"
        mock_run.return_value.returncode = 0

        speaker = TextToSpeech()
        speaker.speak("Hello JARVIS")

        mock_which.assert_called_once_with("powershell.exe")
        mock_run.assert_called_once()

        args = mock_run.call_args.args[0]
        script = args[-1]

        self.assertEqual(args[0], "powershell.exe")
        self.assertIn("System.Speech", script)
        self.assertIn("SpeechSynthesizer", script)
        self.assertIn("$synth.Speak($text)", script)

        encoded_text = base64.b64encode(
            b"Hello JARVIS"
        ).decode("ascii")

        self.assertIn(encoded_text, script)

    @patch("voice.text_to_speech.shutil.which")
    def test_missing_powershell_raises_error(self, mock_which):
        mock_which.return_value = None

        with self.assertRaises(RuntimeError):
            TextToSpeech()

    @patch("voice.text_to_speech.shutil.which")
    @patch("voice.text_to_speech.subprocess.run")
    def test_empty_speech_text_is_rejected(
        self,
        mock_run,
        mock_which,
    ):
        mock_which.return_value = "powershell.exe"

        speaker = TextToSpeech()

        with self.assertRaises(ValueError):
            speaker.speak("   ")

        mock_run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
