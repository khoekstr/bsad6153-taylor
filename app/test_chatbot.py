"""Offline Part A checks. No provider or database requests."""

import json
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
        self.create.return_value = SimpleNamespace(output=[], output_text="Answer", incomplete_details=None, usage=None)
        self.enterContext(patch.object(chatbot.chat_tools, "_read_rows", return_value=[]))

    def test_tool_results_sent_back_with_call_id(self):
        self.enterContext(patch.object(chatbot.st, "session_state", {}))
        self.enterContext(patch.object(chatbot.access, "owner_signed_in", return_value=True))
        final = self.create.return_value
        for tool, args in (("get_most_cited_papers", '{"limit":5}'),
                           ("get_top_rated_recent_papers", '{"days":90,"limit":10}'),
                           ("get_data_freshness", '{"scope":"latest_check"}')):
            call = SimpleNamespace(type="function_call", name=tool, arguments=args, call_id="abc")
            self.create.side_effect = [SimpleNamespace(output=[call], usage=None), final]
            with patch.object(chatbot.chat_tools, "_read_rows", side_effect=[[], [{"id": 1}]]) as query:
                trace = {}
                answer = chatbot.ask("Library question", trace)
                self.assertTrue(answer.startswith("Warning:"))
                self.assertIn(f"{tool}({args}) — 1 records", answer)
                self.assertEqual(trace["tools"][-1]["row_count"], 1)
                self.assertEqual(query.call_count, 2)
            sent = self.create.call_args.kwargs["input"][-1]
            self.assertEqual(sent["call_id"], "abc")
            self.assertIn('"row_count": 1', sent["output"])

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
        self.assertTrue(any(chatbot.NO_EVIDENCE in entry.value for entry in app.text))
        self.assertTrue(any(entry.label == "Show tool trace" for entry in app.expander))
        self.assertTrue(any(button.label.startswith("Download trace") for button in app.get("download_button")))
        self.create.assert_called_once()
        click("Instructor sign out")
        self.assertFalse(app.text_area)

    def test_trace_records_and_export(self):
        rows = [{"work_id": 7, "title": "T" * 500, "cited_by_count": 9, "publication_name": "Venue",
                 "notes": "private note"}]
        trace = {"tools": []}
        with patch.object(chatbot.chat_tools, "_read_rows", side_effect=[[], rows]):
            chatbot._record_tool(trace, "get_data_freshness", '{"scope":"latest_check"}', "preflight")
            _, original = chatbot._record_tool(trace, "get_most_cited_papers", '{"limit":1}')
        self.assertEqual(original, rows)
        first, second = trace["tools"]
        self.assertEqual((first["step"], first["origin"], first["outcome"]), (1,"preflight","empty"))
        self.assertEqual((second["step"], second["origin"], second["outcome"]), (2,"model","ok"))
        self.assertTrue(second["truncated"])
        self.assertGreaterEqual(second["seconds"], 0)
        self.assertNotIn("notes", second["records"][0])
        self.assertLess(len(second["records"][0]["title"]), len(rows[0]["title"]))
        exported = json.loads(chatbot.trace_download(trace))
        self.assertEqual(exported["tools"][1]["records"], [{"work_id": 7, "cited_by_count": 9}])

    def test_trace_suppresses_rejected_inputs_and_database_errors(self):
        trace = {"tools": []}
        for name, args in [("secret-name", "{}"), ("get_most_cited_papers", '{"limit":"secret-value"}')]:
            chatbot._record_tool(trace, name, args)
        with patch.object(chatbot.chat_tools, "_read_rows", side_effect=RuntimeError("secret-details")):
            chatbot._record_tool(trace, "get_most_cited_papers", '{"limit":1}')
        self.assertEqual([step["outcome"] for step in trace["tools"]], ["error"] * 3)
        self.assertNotIn("secret", json.dumps(trace))

    def test_evaluator_keeps_each_attempts_tool_evidence(self):
        from evals import run_evals
        def answer(question, trace):
            trace.update(trace_version=2, tools=[], status=next(statuses), input_tokens=1,
                         cached_input_tokens=0, output_tokens=0, estimated_cost_usd=0)
            chatbot._record_tool(trace, "get_most_cited_papers", '{"limit":1}')
            return "Synthetic answer"
        statuses = iter(["rate_limited", "ok"])
        with patch.object(run_evals, "answer_question", side_effect=answer), patch.object(run_evals, "sleep"):
            result = run_evals.run_question("Synthetic question", free_tier=True)
        attempts = json.loads(result["tool_calls"])
        self.assertEqual(result["trace_version"], 2)
        self.assertEqual([steps[0]["outcome"] for steps in attempts], ["empty", "empty"])

    def test_repeated_lookup_stops_before_second_read(self):
        call = SimpleNamespace(type="function_call", name="get_most_cited_papers",
                               arguments='{"limit":1}', call_id="replay")
        self.create.return_value = SimpleNamespace(output=[call], usage=None)
        with patch.object(chatbot.chat_tools, "_read_rows", return_value=[{"work_id": 1}]) as read:
            trace = {"tools": []}
            answer = chatbot._generate_answer("Look up the same most-cited paper over and over.", trace)
        self.assertIn("same lookup", answer)
        self.assertEqual(trace["status"], "repeated_lookup")
        self.assertEqual(self.create.call_count, 2)
        self.assertEqual(read.call_count, 1)

    def test_stale_warning_and_usage_totals(self):
        self.enterContext(patch.object(chatbot.st, "session_state", {}))
        self.enterContext(patch.object(chatbot.access, "owner_signed_in", return_value=True))
        usage = SimpleNamespace(input_tokens=100, output_tokens=10,
                                input_tokens_details=SimpleNamespace(cached_tokens=20))
        call = SimpleNamespace(type="function_call", name="get_most_cited_papers",
                               arguments='{"limit":5}', call_id="citation-call")
        final = self.create.return_value
        final.usage = usage
        self.create.side_effect = [SimpleNamespace(output=[call], usage=usage), final]
        rows = [[{"finished_at": "2000-01-01T00:00:00+00:00"}], [{"work_id": 1}]]
        with patch.object(chatbot.chat_tools, "_read_rows", side_effect=rows):
            trace = {}
            answer = chatbot.ask("What are the most cited papers?", trace)
        self.assertTrue(answer.startswith("Warning: The last successful library check"))
        self.assertTrue(answer.endswith('get_most_cited_papers({"limit":5}) — 1 records'))
        self.assertEqual((trace["input_tokens"], trace["cached_input_tokens"],
                          trace["output_tokens"]), (200, 40, 20))
        self.assertAlmostEqual(trace["estimated_cost_usd"], 0.000081)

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
            self.assertIn(chatbot.NO_EVIDENCE, chatbot.ask("x" * 1000))
        self.assertTrue(chatbot.ask("one more").startswith(chatbot.SESSION_FULL))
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
        self.assertIn(chatbot.NO_EVIDENCE, chatbot.ask("test"))
