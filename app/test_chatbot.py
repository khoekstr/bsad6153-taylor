"""Offline Part A checks. No provider or database requests."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from openai import APIStatusError
from streamlit.testing.v1 import AppTest

from app import chatbot, streamlit_app as library


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, APP_PASSWORD="test-only", OPENAI_API_KEY="test-only"))
        self.client = self.enterContext(patch.object(chatbot, "OpenAI"))
        self.create = self.client.return_value.__enter__.return_value.responses.create
        self.create.return_value = SimpleNamespace(output=[], output_text="Answer", incomplete_details=None)

    def test_tool_results_sent_back_with_call_id(self):
        self.enterContext(patch.object(chatbot.st, "session_state", {}))
        self.enterContext(patch.object(chatbot.access, "owner_signed_in", return_value=True))
        final = self.create.return_value
        for tool, args in (("get_most_cited_papers", '{"limit":5}'),
                           ("get_top_rated_recent_papers", '{"days":90,"limit":10}'),
                           ("get_data_freshness", '{"scope":"latest_check"}')):
            call = SimpleNamespace(type="function_call", name=tool, arguments=args, call_id="abc")
            self.create.side_effect = [SimpleNamespace(output=[call]), final]
            with patch.object(chatbot.chat_tools, "_read_rows", return_value=[]) as query:
                self.assertEqual(chatbot.ask("Library question"), "Answer")
                query.assert_called_once()
            sent = self.create.call_args.kwargs["input"][-1]
            self.assertEqual(sent["call_id"], "abc")
            self.assertIn('"row_count": 0', sent["output"])

    def test_instructor_session(self):
        self.enterContext(patch.object(library, "freshness_banner"))
        self.enterContext(patch.object(library, "collection", return_value=[]))
        self.enterContext(patch.object(library.access, "owner_signed_in", return_value=False))
        app = AppTest.from_string("from app.streamlit_app import main\nmain()").run()
        def click(label):
            next(b for b in app.button if b.label == label).click().run()
            self.assertFalse(app.exception)
        self.assertFalse(app.text_area)
        click("Instructor sign in")
        app.text_input[0].set_value("wrong")
        click("Sign in to chat")
        self.assertFalse(app.text_area)
        app.text_input[0].set_value("test-only")
        click("Sign in to chat")
        self.assertNotIn("My reading", app.radio(key="public_view").options)
        self.assertEqual(len(app.get("popover")), 1)
        self.assertEqual(app.radio(key="public_view").value, library.RECENT)
        app.text_area[0].set_value("What is a case study?")
        click("Ask")
        self.assertIn("Answer", [entry.value for entry in app.text])
        self.create.assert_called_once()
        click("Instructor sign out")
        self.assertFalse(app.text_area)

    def test_limits_and_owner_access(self):
        state = {}
        self.enterContext(patch.object(chatbot.st, "session_state", state))
        owner = self.enterContext(patch.object(chatbot.access, "owner_signed_in", return_value=False))
        self.assertIn("sign in", chatbot.ask("hello"))
        owner.return_value = True
        self.assertIn("1,000", chatbot.ask("x" * 1001))
        self.assertIn("1,000", chatbot.ask(" "))
        self.client.assert_not_called()
        for _ in range(10):
            self.assertEqual(chatbot.ask("x" * 1000), "Answer")
        self.assertEqual(chatbot.ask("one more"), chatbot.SESSION_FULL)
        self.assertEqual(self.create.call_count, 10)
        self.assertEqual(self.create.call_args.kwargs["max_output_tokens"], chatbot.MAX_OUTPUT_TOKENS)
        self.assertFalse(self.create.call_args.kwargs["store"])

    def test_provider_errors_and_truncation(self):
        self.enterContext(patch.object(chatbot.st, "session_state", {}))
        self.enterContext(patch.object(chatbot.access, "owner_signed_in", return_value=True))
        for status, code, message in [(429, "rate_limit_exceeded", "wait a minute"),
                                      (429, "insufficient_quota", "spending"),
                                      (402, None, "spending"), (500, None, "unavailable")]:
            response = httpx.Response(status, request=httpx.Request("POST", "https://example.org"))
            self.create.side_effect = APIStatusError("private", response=response, body={"code": code})
            self.assertIn(message, chatbot.ask("test"))
        self.create.side_effect = None
        self.create.return_value.incomplete_details = SimpleNamespace(reason="max_output_tokens")
        self.assertIn("length limit", chatbot.ask("test"))
