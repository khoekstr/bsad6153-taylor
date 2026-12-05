"""Regression cases for unrelated search hits and misleading high scores."""
import unittest
from datetime import date
from ingest.ai_scope import has_ai_evidence, record_has_ai_evidence
from ingest.sync import eligible
from ingest.test_sync import work, plan, FakeClient, page
from ingest.sync import discover


class ScopeTests(unittest.TestCase):
    def test_unrelated_and_ambiguous_terms_are_not_evidence(self):
        for title in [
            'Transparency that sells: the impact of anti-pre-made dishes attitude disclosure on restaurant patronage intentions',
            'Emotional intelligence and student motivation',
            'AI in cattle breeding', 'Restaurant patronage and consumer trust']:
            with self.subTest(title=title):
                self.assertFalse(has_ai_evidence(title))

    def test_substantive_ai_terms(self):
        for title in ['AI cognitive offloading scale', 'Generative AI and creativity',
                      'Human–AI collaboration',
                      'ChatGPT in education', 'Large language models and trust']:
            self.assertTrue(has_ai_evidence(title), title)
        self.assertTrue(has_ai_evidence('Student motivation', 'We evaluate artificial intelligence tutoring.'))

    def test_older_ai_work_qualifies(self):
        record = work(title='Machine learning for student feedback')
        record.update(publication_date='2015-03-01', publication_year=2015)
        self.assertTrue(eligible(record, plan(), date(2026, 12, 4)))

    def test_assessment_and_topic_cannot_make_unrelated_work_eligible(self):
        record = work(title='Restaurant patronage')
        record['abstract_inverted_index'] = {'Consumer': [0], 'trust': [1]}
        record.update(value_rating=5, summary='Artificial intelligence',
                      primary_topic={'display_name': 'Artificial intelligence'})
        self.assertFalse(record_has_ai_evidence(record))
        self.assertFalse(eligible(record, plan(), date(2026,11,25)))
        client = FakeClient([page([record])])
        self.assertEqual(discover(client, {}, {}, plan(), date(2026,11,25)), [])
        self.assertEqual(len(client.calls), 1)

    def test_initial_import_rejects_unrelated_seed(self):
        from ingest.fetch import collect
        from collections import Counter
        client = FakeClient([page([{'id':'https://openalex.org/W1', 'display_name':'Restaurant patronage'}])])
        config = {'required_titles':['Restaurant patronage'], 'manual_additions':[], 'groups':[]}
        report = collect(client, config, 1)
        self.assertEqual(report['unique_works'], 0)
        self.assertEqual(report['stats']['no_ai_evidence'], 1)
