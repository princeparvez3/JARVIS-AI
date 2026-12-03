
import unittest
from unittest.mock import MagicMock, patch

from ui.dashboard_runtime import DashboardRuntime


class TestDashboardVoice(unittest.TestCase):

    def setUp(self):
        self.root = MagicMock()
        self.dashboard = MagicMock()

        self.dashboard.GREEN = "#34D399"
        self.dashboard.ORANGE = "#FBBF24"

        self.controller_patcher = patch(
            "ui.dashboard_runtime.DashboardController"
        )
        self.mock_controller_class = self.controller_patcher.start()

        self.controller = self.mock_controller_class.return_value
        self.controller.is_ai_available = True
        self.controller.get_status.return_value = {
            "ai_available": True,
            "provider": "gemini",
            "model": "gemini-test",
            "message": "Gemini connected.",
        }

        self.runtime = DashboardRuntime(
            self.root,
            self.dashboard,
        )

    def tearDown(self):
        self.runtime.shutdown()
        self.controller_patcher.stop()

    @patch("ui.dashboard_runtime.threading.Thread")
    def test_push_to_talk_starts_background_worker(self, mock_thread):
        self.runtime.start_voice_input()

        mock_thread.assert_called_once()

        worker = mock_thread.return_value
        worker.start.assert_called_once()

        self.assertTrue(self.runtime.busy)

        self.assertEqual(
            mock_thread.call_args.kwargs["name"],
            "JARVIS-Voice-Worker",
        )

    @patch("ui.dashboard_runtime.threading.Thread")
    def test_busy_runtime_blocks_another_voice_session(self, mock_thread):
        self.runtime.busy = True

        self.runtime.start_voice_input()

        mock_thread.assert_not_called()

    @patch("voice.text_to_speech.TextToSpeech")
    @patch("voice.speech_to_text.SpeechToText")
    def test_voice_input_transcribes_processes_and_speaks(
        self,
        mock_speech_class,
        mock_tts_class,
    ):
        mock_speech_class.return_value.listen_and_transcribe.return_value = (
            "Hello JARVIS"
        )

        self.controller.process_message.return_value = {
            "status": "success",
            "agent": "general",
            "answer": "Hello! How can I help?",
            "sources": [],
        }

        self.runtime._process_voice()

        mock_speech_class.assert_called_once_with(
            model_size="small"
        )

        self.controller.process_message.assert_called_once_with(
            "Hello JARVIS"
        )

        mock_tts_class.return_value.speak.assert_called_once_with(
            "Hello! How can I help?"
        )

        intermediate = self.runtime.result_queue.get_nowait()
        final_result = self.runtime.result_queue.get_nowait()

        self.assertTrue(intermediate["voice_intermediate"])
        self.assertEqual(
            intermediate["answer"],
            "Recognized: Hello JARVIS",
        )

        self.assertTrue(final_result["voice_request"])
        self.assertTrue(final_result["voice_spoken"])
        self.assertEqual(
            final_result["answer"],
            "Hello! How can I help?",
        )

    @patch("voice.speech_to_text.SpeechToText")
    def test_empty_voice_input_does_not_call_ai(
        self,
        mock_speech_class,
    ):
        mock_speech_class.return_value.listen_and_transcribe.return_value = ""

        self.runtime._process_voice()

        self.controller.process_message.assert_not_called()

        result = self.runtime.result_queue.get_nowait()

        self.assertEqual(
            result["status"],
            "voice_no_speech",
        )

    @patch("voice.text_to_speech.TextToSpeech")
    @patch("voice.speech_to_text.SpeechToText")
    def test_tts_failure_preserves_text_response(
        self,
        mock_speech_class,
        mock_tts_class,
    ):
        mock_speech_class.return_value.listen_and_transcribe.return_value = (
            "Test message"
        )

        self.controller.process_message.return_value = {
            "status": "success",
            "agent": "general",
            "answer": "Text response is ready.",
            "sources": [],
        }

        mock_tts_class.return_value.speak.side_effect = RuntimeError(
            "TTS unavailable"
        )

        self.runtime._process_voice()

        self.runtime.result_queue.get_nowait()
        result = self.runtime.result_queue.get_nowait()

        self.assertEqual(
            result["answer"],
            "Text response is ready.",
        )
        self.assertFalse(result["voice_spoken"])
        self.assertIn("TTS unavailable", result["voice_error"])

    @patch("voice.text_to_speech.TextToSpeech")
    @patch("voice.speech_to_text.SpeechToText")
    def test_conversation_processes_multiple_turns_and_stops(
        self,
        mock_speech_class,
        mock_tts_class,
    ):
        speech = mock_speech_class.return_value
        speaker = mock_tts_class.return_value

        speech.listen_and_transcribe.return_value = "Hello JARVIS"

        self.controller.process_message.return_value = {
            "status": "success",
            "agent": "general",
            "answer": "Hello! How can I help?",
            "sources": [],
        }

        speaker.speak.side_effect = (
            lambda answer: self.runtime.conversation_stop_event.set()
        )

        self.runtime.conversation_active = True

        self.runtime._process_conversation()

        mock_speech_class.assert_called_once_with(
            model_size="small"
        )

        speech.listen_and_transcribe.assert_called_once()

        self.controller.process_message.assert_called_once_with(
            "Hello JARVIS"
        )

        speaker.speak.assert_called_once_with(
            "Hello! How can I help?"
        )

        intermediate = self.runtime.result_queue.get_nowait()
        final_result = self.runtime.result_queue.get_nowait()
        stopped = self.runtime.result_queue.get_nowait()

        self.assertTrue(intermediate["voice_intermediate"])
        self.assertTrue(final_result["voice_request"])
        self.assertTrue(final_result["voice_spoken"])
        self.assertTrue(stopped["conversation_stopped"])
        self.assertFalse(self.runtime.conversation_active)

    @patch("voice.text_to_speech.TextToSpeech")
    @patch("voice.speech_to_text.SpeechToText")
    def test_conversation_continues_after_silence(
        self,
        mock_speech_class,
        mock_tts_class,
    ):
        speech = mock_speech_class.return_value

        speech.listen_and_transcribe.side_effect = [
            "",
            "Hello JARVIS",
        ]
        speech.last_status = "timeout"

        self.controller.process_message.return_value = {
            "status": "success",
            "agent": "general",
            "answer": "Hello!",
            "sources": [],
        }

        def stop_after_response(_answer):
            self.runtime.conversation_stop_event.set()

        mock_tts_class.return_value.speak.side_effect = (
            stop_after_response
        )

        self.runtime.conversation_active = True

        self.runtime._process_conversation()

        self.assertEqual(
            speech.listen_and_transcribe.call_count,
            2,
        )

        self.controller.process_message.assert_called_once_with(
            "Hello JARVIS"
        )

        self.assertFalse(self.runtime.conversation_active)

    @patch("voice.text_to_speech.TextToSpeech")
    @patch("voice.speech_to_text.SpeechToText")
    def test_conversation_stops_on_microphone_error(
        self,
        mock_speech_class,
        mock_tts_class,
    ):
        speech = mock_speech_class.return_value
        speech.listen_and_transcribe.return_value = ""
        speech.last_status = "microphone_error"

        self.runtime.conversation_active = True

        self.runtime._process_conversation()

        self.controller.process_message.assert_not_called()
        mock_tts_class.return_value.speak.assert_not_called()

        error_result = self.runtime.result_queue.get_nowait()
        stopped_result = self.runtime.result_queue.get_nowait()

        self.assertEqual(
            error_result["status"],
            "voice_processing_failed",
        )
        self.assertIn(
            "microphone error",
            error_result["answer"].lower(),
        )
        self.assertTrue(stopped_result["conversation_stopped"])
        self.assertFalse(self.runtime.conversation_active)

    def test_stop_conversation_sets_stop_event(self):
        self.runtime.conversation_active = True
        self.runtime.conversation_stop_event.clear()

        self.runtime.stop_conversation()

        self.assertFalse(self.runtime.conversation_active)
        self.assertTrue(
            self.runtime.conversation_stop_event.is_set()
        )

        self.dashboard.activity_status.configure.assert_called_with(
            text=(
                "Stopping Conversation Mode...\n"
                "Waiting for the current operation to finish."
            )
        )

    def test_shutdown_stops_active_conversation(self):
        self.runtime.conversation_active = True
        self.runtime.conversation_stop_event.clear()

        self.runtime.shutdown()

        self.assertTrue(self.runtime.closing)
        self.assertFalse(self.runtime.conversation_active)
        self.assertTrue(
            self.runtime.conversation_stop_event.is_set()
        )


if __name__ == "__main__":
    unittest.main()
