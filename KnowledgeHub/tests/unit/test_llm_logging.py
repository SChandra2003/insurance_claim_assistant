from contextlib import redirect_stdout
from io import StringIO
from unittest import TestCase
from unittest.mock import patch

from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from knowledgehub.observability.tracing import llm_config


class LoggingTests(TestCase):
    def test_usage(self):
        reply = AIMessage(content="private answer", usage_metadata={
            "input_tokens": 850, "output_tokens": 120, "total_tokens": 970,
        })
        model = FakeMessagesListChatModel(responses=[reply])
        with redirect_stdout(StringIO()) as output, patch(
            "knowledgehub.observability.tracing.perf_counter", side_effect=[0, 1.42]
        ):
            self.assertEqual(model.invoke("private question", config=llm_config()).content, reply.content)
        self.assertEqual(output.getvalue().splitlines(), [
            "[LLM] Execution started",
            "[LLM] Execution completed",
            "[LLM] Execution time: 1.42 seconds",
            "[LLM] Input tokens: 850",
            "[LLM] Output tokens: 120",
            "[LLM] Total tokens: 970",
        ])

    def test_error_is_logged_and_propagated(self):
        model = FakeMessagesListChatModel(responses=[])
        with patch.object(type(model), "_generate", side_effect=TimeoutError("offline")), \
                redirect_stdout(StringIO()) as output, self.assertRaises(TimeoutError):
            model.invoke("question", config=llm_config())
        self.assertIn("[LLM] Execution failed: TimeoutError: offline", output.getvalue())
        self.assertIn("[LLM] Execution time:", output.getvalue())
