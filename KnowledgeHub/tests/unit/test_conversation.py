import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from knowledgehub.memory import conversation
from knowledgehub.memory.conversation import Conversation


class ConversationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        database = patch.object(conversation, "DB_PATH", Path(folder.name) / "test.db")
        database.start()
        self.addCleanup(database.stop)

    def test_reopen_and_recall(self):
        chat = Conversation("a", "claims")
        chat.append("My name is abcd", "Hello!")
        for i in range(conversation.RECENT_TURNS + 3):
            chat.append(str(i), "OK")
        history = Conversation("a", "claims").history()
        self.assertEqual(history[0]["question"], "My name is abcd")
        self.assertEqual(len(history), conversation.RECENT_TURNS + 1)
        self.assertEqual(history[-1]["question"], str(conversation.RECENT_TURNS + 2))

    def test_scope(self):
        chat = Conversation("a", "rag", "internal", "policy")
        chat.append("My name is abcd", "Hello!")
        self.assertEqual(chat.history(), [{"question": "My name is abcd", "answer": "Hello!"}])
        self.assertEqual(Conversation("b", "rag", "internal", "policy").history(), [])
        self.assertEqual(Conversation("a", "rag", "public", "policy").history(), [])
        self.assertEqual(Conversation("a", "rag", "internal").history(), [])
        self.assertEqual(Conversation("a", "claims").history(), [])

    def test_replayed_response_is_saved_once(self):
        chat = Conversation("a", "claims")
        for _ in range(2):
            chat.append("Hello", "Hi", thread_id="request-1")
        self.assertEqual(len(chat.history()), 1)
