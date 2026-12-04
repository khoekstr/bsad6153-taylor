"""Checks for boundaries that must hold even when the model ignores instructions."""
import unittest
from unittest.mock import Mock, patch

from app import agent_workspace as workspace, assessment_agent as agent


class AssessmentBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.article = dict(work_id=4, title="AI tutors", abstract="AI tutors gave students practice with fractions.",
                            biblio={}, excerpt=None, full_text=None)
        self.db = Mock()
        self.db.execute.return_value.fetchone.return_value = self.article
        self.arguments = dict(content=dict(category="Learning", summary="Tutoring practice.",
            ai_relevance="AI tutors", relevance_reason="Learning applications", value_rating=3,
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

