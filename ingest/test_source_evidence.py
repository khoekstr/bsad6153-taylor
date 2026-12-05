import unittest
from datetime import date
from unittest.mock import patch

from ingest.source_evidence import extract, usable
from ingest.sync import discover
from ingest.test_sync import FakeClient, page, plan, work

PASSAGE = "Researchers compared machine learning estimates with observed costs in twelve independent field projects."


class EvidenceTests(unittest.TestCase):
    def test_article_body_is_required(self):
        page_text = f"<title>Study</title><article><p>{PASSAGE}</p></article>"
        self.assertEqual(extract(page_text.encode())["excerpt"], PASSAGE)
        with self.assertRaises(ValueError):
            extract(b"<title>Paper</title><nav>Browse the journal archive</nav>")
        self.assertFalse(usable("Abstract unavailable"))

    def test_recovers_text_skips_empty_and_blocks_identifiers(self):
        rows = [work(n,f"Machine learning article {n}") for n in range(1,6)]
        for r in rows:
            r["abstract_inverted_index"] = {}
        rows[2]["doi"] = "https://doi.org/10.1234/blocked"
        rows[-1] = work(5, "Article with abstract")
        client = FakeClient([page(rows)])
        def retrieve(record):
            if record["id"].endswith("2"):
                return {"excerpt":PASSAGE,"evidence_url":"https://example.org/paper"}
            return None
        with patch("ingest.sync.recover",side_effect=retrieve) as fetch:
            chosen = discover(client,{}, {},plan(),date(2026,12,4),
                              {"https://openalex.org/W4","10.1234/blocked"})
        self.assertEqual([r["id"] for r in chosen],[rows[4]["id"],rows[1]["id"]])
        self.assertEqual(chosen[1]["excerpt"],PASSAGE)
        self.assertEqual(client.stats["skipped_no_text"],1)
        self.assertEqual(fetch.call_count,2)
