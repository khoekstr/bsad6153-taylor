"""Checks for boundaries that must hold even when the model ignores instructions."""
import os
import unittest
from unittest.mock import MagicMock, Mock, patch

from app import agent_workspace as workspace, assessment_agent as agent


class AssessmentBoundaryTests(unittest.TestCase):
    def test_individual_review_controls(self):
        from streamlit.testing.v1 import AppTest
        script = """from app.agent_workspace import assessment_card
for pid in (10, 20):
    assessment_card(dict(proposal_id=pid, work_id=pid, title=f'Paper {pid}', status='pending',
        content={}, evidence={'passage': 'Saved source passage'}, want_to_read=False,
        source_url=None, doi=None, pdf_url=None, openalex_id=None))
"""
        for decision, confirm in (("accepted", True), ("rejected", True), ("rejected", False)):
            for note in ("", "Check the methods section"):
                with self.subTest(decision=decision, confirm=confirm, note=note), \
                        patch.object(workspace, "require_owner"), patch.object(agent, "connection") as connect:
                    db = connect.return_value.__enter__.return_value
                    app = AppTest.from_string(script).run()
                    app.text_area(key="review_note_10").set_value("Other proposal")
                    app.text_area(key="review_note_20").set_value(note)
                    app.button(key=f"{decision}-20").click().run()
                    if decision == "rejected":
                        db.execute.assert_not_called()
                        key = "confirm_rejection" if confirm else "cancel_rejection"
                        app.button(key=key).click().run()
                    self.assertFalse(list(app.exception))
                    if confirm:
                        db.execute.assert_called_once()
                        self.assertEqual(db.execute.call_args.args[1], (decision, note or None, 20))
                    else:
                        db.execute.assert_not_called()

    def test_relevance_decisions_apply_only_to_the_displayed_article(self):
        row = dict(work_id=7, title="Reciprocal teaching", openalex_id=None, doi=None)
        for choice in ("keep", "remove", "error"):
            with self.subTest(choice=choice), patch.object(workspace, "st") as ui, \
                    patch.object(workspace, "require_owner"), \
                    patch.object(workspace.article_intake, "remove_pending") as remove:
                keep_button, remove_button = MagicMock(), MagicMock()
                keep_button.button.return_value = choice == "keep"
                remove_button.button.return_value = choice != "keep"
                ui.columns.return_value = keep_button, remove_button
                ui.session_state = {"relevance_decisions": [7, 8]}
                if choice == "error":
                    remove.side_effect = ValueError("Article has changed")
                workspace.removal_controls([row], relevance_failure=True)
                if choice == "keep":
                    remove.assert_not_called()
                else:
                    remove.assert_called_once_with([(7, "Reciprocal teaching")])
                self.assertEqual(ui.session_state["relevance_decisions"],
                                 [7, 8] if choice == "error" else [8])

    def test_invalid_writer_url_identifies_setting_without_revealing_value(self):
        with patch.dict(os.environ, AGENT_DATABASE_URL="malformed-secret-value"):
            with self.assertRaises(agent.DatabaseConfigurationError) as caught:
                with agent.connection("agent_writer"):
                    self.fail("Invalid connection settings should prevent a run")
        self.assertIn("AGENT_DATABASE_URL", str(caught.exception))
        self.assertNotIn("malformed-secret-value", str(caught.exception))

    def setUp(self):
        self.article = dict(work_id=4, title="AI tutors", abstract="AI tutors gave students practice with fractions.",
                            biblio={}, excerpt=None, full_text=None)
        self.db = Mock()
        self.db.execute.return_value.fetchone.return_value = self.article
        self.arguments = dict(content=dict(category="Learning", summary="Tutoring practice.",
            value_rating=3,
            value_reason="Relevant to classroom use."), evidence=dict(work_id=4, field="abstract",
            passage=self.article["abstract"]))

    def test_wrong_existing_work_and_invented_passage_are_rejected(self):
        for changes in (dict(work_id=5), dict(passage="Invented about a different work.")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                agent.save_proposal(self.db, 1, self.article,
                                    dict(self.arguments, evidence={**self.arguments["evidence"], **changes}), 3)
        self.assertFalse(any("INSERT" in str(call) for call in self.db.execute.call_args_list))

    def test_changed_source_is_rechecked(self):
        self.db.execute.return_value.fetchone.return_value = dict(self.article, abstract="Revised source.")
        with self.assertRaises(ValueError):
            agent.save_proposal(self.db, 1, self.article, self.arguments, 3)

    def test_selected_passage_is_saved_using_the_stored_wording(self):
        sentence = "Effective governance emerges through institutionalised rules-in-use."
        self.article["abstract"] = "This study examines AI platforms. " + sentence
        passages = agent.source_passages(self.article)
        call = dict(content=self.arguments["content"], passage_id="abstract.2")
        options = agent.save_tool(passages)["parameters"]["properties"]["passage_id"]["enum"]
        self.assertIn(call["passage_id"], options)
        arguments = agent.proposal_arguments(self.article, passages, call)
        agent.save_proposal(self.db, 1, self.article, arguments, 3)
        evidence = self.db.execute.call_args.args[1][2].obj
        self.assertEqual(evidence["passage"], sentence)
        self.assertEqual(evidence["field"], "abstract")
        with self.assertRaises(ValueError):
            agent.proposal_arguments(self.article, passages, dict(call, passage_id="abstract.3"))

    def test_model_cannot_supply_review_fields(self):
        self.arguments["content"]["status"] = "accepted"
        with self.assertRaises(ValueError):
            agent.save_proposal(self.db, 1, self.article, self.arguments, 3)
        self.db.execute.assert_not_called()

    def test_signed_out_review_and_sync_are_blocked_before_io(self):
        with patch.object(workspace.access, "owner_signed_in", return_value=False):
            with self.assertRaises(PermissionError):
                workspace.review(1, "accepted", "")
            with self.assertRaises(PermissionError):
                workspace.sync_openalex()

