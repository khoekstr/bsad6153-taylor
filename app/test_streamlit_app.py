"""Regression checks for freshness, parameter binding, and public UI failures."""

from datetime import datetime, timedelta, timezone
import os
import unittest
from unittest.mock import MagicMock, patch

import psycopg
from streamlit.testing.v1 import AppTest

from app import streamlit_app as library


NOW = datetime(2026, 11, 23, 18, tzinfo=timezone.utc)


def paper(**changes):
    result = {
        "work_id": 1, "title": "AI and learning", "publication_date": NOW.date(),
        "first_seen_at": NOW, "openalex_topic": "Education", "source": "openalex",
        "source_url": "https://example.org/paper", "doi": "10.1234/example",
        "openalex_id": "https://openalex.org/W123", "abstract": "Original abstract.",
        "value_rating": 5, "summary": "A saved summary.", "value_reason": "Relevant to learning.",
        "relevance_reason": "Explores student motivation.", "review_basis": "abstract",
        "categories": ["Learning"], "matching_papers": 1,
    }
    result.update(changes)
    return result


class FreshnessTests(unittest.TestCase):
    def test_recent_and_exact_boundary(self):
        for age in (timedelta(hours=1), timedelta(days=4)):
            with self.subTest(age=age):
                self.assertEqual(library.freshness_state(NOW - age, NOW)[0], "success")

    def test_warning_after_four_days(self):
        level, message = library.freshness_state(NOW - timedelta(days=4, seconds=1), NOW)
        self.assertEqual(level, "warning")
        self.assertIn("overdue", message)

    def test_unknown_future_and_naive_times(self):
        for timestamp in (None, NOW + timedelta(seconds=1), NOW.replace(tzinfo=None)):
            with self.subTest(timestamp=timestamp):
                self.assertEqual(library.freshness_state(timestamp, NOW)[0], "warning")

    def test_cached_timestamp_does_not_freeze_age(self):
        finished = NOW - timedelta(days=4)
        self.assertEqual(library.freshness_state(finished, NOW)[0], "success")
        self.assertEqual(library.freshness_state(finished, NOW + timedelta(seconds=1))[0], "warning")

    def test_banner_selects_completed_live_discovery(self):
        with patch.object(library, "select_rows", return_value=[{"finished_at": NOW}]) as query:
            with patch.object(library.st, "success"), patch.object(library.st, "warning"):
                library.freshness_banner()
        statement, parameters = query.call_args.args
        self.assertIn("NOT dry_run", statement)
        self.assertIn("finished_at IS NOT NULL", statement)
        self.assertEqual(parameters, ("success", "discovery_only", "completed"))


class AccessTests(unittest.TestCase):
    def test_removing_favorite_only_updates_owner_flag(self):
        with patch.object(library.access, "database_connection") as database:
            library.access.remove_favorite(42)
        database.assert_called_once_with(notebook=True)
        sql, params = database.return_value.__enter__.return_value.execute.call_args.args
        self.assertIn("SET is_favorite = false", sql)
        self.assertIn("assessed_by = 'user'", sql)
        self.assertNotIn("value_rating", sql)
        self.assertEqual(params, (42,))

    def test_filter_values_are_bound(self):
        keyword = "%' OR 1=1; DROP TABLE works; --"
        with patch.object(library, "select_rows", return_value=[]) as query:
            library.fetch_papers(search=keyword, topic="Education", category="Learning", minimum=4)
        statement, values = query.call_args.args
        self.assertNotIn(keyword, statement)
        self.assertEqual(values[:6], (keyword, keyword, "Education", "Education", "Learning", "Learning"))
        self.assertEqual(values[-4:], (4, 4, library.PAGE_SIZE, 0))
        self.assertEqual(statement.count("%s"), len(values))

    def test_owner_credentials_are_rejected_before_connecting(self):
        with patch.dict(os.environ, {"APP_DATABASE_URL": "postgresql://postgres:secret@example.org/db"}):
            with patch.object(library.access.psycopg, "connect") as connect:
                with self.assertRaises(library.LibraryUnavailable):
                    with library.reader_connection():
                        self.fail("Owner account was accepted")
                connect.assert_not_called()

    def test_reader_role_and_read_only_transaction(self):
        connection = MagicMock()
        connection.execute.return_value.fetchone.return_value = {"role": "library_web_reader", "login": "library_web_reader"}
        connection.__enter__.return_value = connection
        with patch.dict(os.environ, {"APP_DATABASE_URL": "postgresql://library_web_reader.project:secret@example.org/db"}):
            with patch.object(library.access.psycopg, "connect", return_value=connection):
                with library.reader_connection() as actual:
                    self.assertIs(actual, connection)
                    self.assertTrue(connection.read_only)

    def test_connection_errors_have_safe_messages(self):
        with patch.dict(os.environ, {"APP_DATABASE_URL": "postgresql://library_web_reader:secret@example.org/db"}):
            with patch.object(library.access.psycopg, "connect", side_effect=psycopg.OperationalError("secret host details")):
                with self.assertRaises(library.LibraryUnavailable) as error:
                    with library.reader_connection():
                        pass
        self.assertNotIn("secret", str(error.exception))

    def test_cached_results_are_scoped_to_connection_settings(self):
        library.cached_select.clear()
        self.addCleanup(library.cached_select.clear)
        connection = MagicMock()
        connection.execute.return_value.fetchall.return_value = [{"count": 2}]
        context = MagicMock()
        context.__enter__.return_value = connection
        with patch.object(library, "reader_connection", return_value=context) as connect:
            with patch.dict(os.environ, {"APP_DATABASE_URL": "reader-configuration-one"}):
                self.assertEqual(library.select_rows("SELECT count(*) FROM works"), [{"count": 2}])
                library.select_rows("SELECT count(*) FROM works")
                self.assertEqual(connect.call_count, 1)
            with patch.dict(os.environ, {"APP_DATABASE_URL": "reader-configuration-two"}):
                library.select_rows("SELECT count(*) FROM works")
                self.assertEqual(connect.call_count, 2)

    def test_new_assessment_refreshes_cached_categories(self):
        library.cached_select.clear()
        self.addCleanup(library.cached_select.clear)
        with patch.dict(os.environ, {"APP_DATABASE_URL": "reader-config"}), patch.object(library, "reader_connection") as reader:
            conn = reader.return_value.__enter__.return_value
            cursor = conn.execute.return_value
            cursor.fetchone.side_effect = [{"revision": 1}, {"revision": 1}, {"revision": 2}]
            cursor.fetchall.side_effect = [[], [paper(categories=[])], [], [paper(categories=["Learning"])]]
            self.assertEqual(library.collection()[0]["categories"], [])
            self.assertEqual(library.collection()[0]["categories"], [])
            self.assertEqual(library.collection()[0]["categories"], ["Learning"])
            self.assertEqual(cursor.fetchall.call_count, 4)

    def test_connection_failures_are_retried_instead_of_cached(self):
        library.cached_select.clear()
        self.addCleanup(library.cached_select.clear)
        with patch.object(library, "reader_connection", side_effect=library.LibraryUnavailable("Unavailable")) as connect:
            with patch.dict(os.environ, {"APP_DATABASE_URL": "reader-configuration"}):
                for attempt in range(2):
                    with self.subTest(attempt=attempt), self.assertRaises(library.LibraryUnavailable):
                        library.select_rows("SELECT count(*) FROM works")
        self.assertEqual(connect.call_count, 2)

    def test_public_queries_exclude_private_fields(self):
        for statement in (library.PAPERS_SQL, library.TOPICS_SQL, library.STATS_SQL):
            for private_name in ("reading_notes", "assessment_context", "file_path", "is_favorite", "reading_status"):
                with self.subTest(statement=statement[:30], field=private_name):
                    self.assertNotIn(private_name, statement)
            self.assertIn("assessed_by = 'ai'", statement)

    def test_external_links_reject_unsafe_targets(self):
        for value in ("javascript:alert(1)", "file:///private", "https://user:secret@example.org/", "http://127.0.0.1/", "https://localhost/", "https://example.org/\nprivate"):
            with self.subTest(value=value):
                self.assertIsNone(library.external_url(value))
        self.assertEqual(library.external_url("https://doi.org/10.1234/example"), "https://doi.org/10.1234/example")


class PublicViewTests(unittest.TestCase):
    def setUp(self):
        today = datetime.now(timezone.utc).date()
        self.rows = [paper(work_id=i, title=f"Paper {i}", publication_date=today - timedelta(days=i),
                           categories=["Learning" if i % 2 else "Society"],
                           openalex_topic="Education" if i % 2 else "Culture") for i in range(12)]
        self.finished = datetime.now(timezone.utc)
        self.enterContext(patch.object(library, "assessment_revision", return_value=1))
        def query(statement, parameters=(), *, assessment_revision=None):
            if statement == library.FRESHNESS_SQL:
                return [{"finished_at": self.finished}]
            if statement == library.AUTHORS_SQL:
                return [{"work_id": 0, "author_name": "Example Author"}]
            self.assertEqual(statement, library.COLLECTION_SQL)
            return self.rows
        self.query = patch.object(library, "select_rows", side_effect=query)
        self.query.start()
        self.addCleanup(self.query.stop)

    def app(self):
        return AppTest.from_string("from app.streamlit_app import main\nmain()").run()

    def test_public_recent_cards_and_pagination(self):
        self.rows[-1]["publication_date"] -= timedelta(days=90)
        with patch.object(library.access, "read_assessments") as ratings, patch.object(library.access, "read_notes") as notes:
            app = self.app()
            self.assertFalse(app.error)
            self.assertEqual([x.value for x in app.subheader], [f"Paper {i}" for i in range(5)])
            self.assertTrue(any("of 11 papers published in the last 90 days" in c.value for c in app.caption))
            self.assertTrue(any("By Example Author" in m.value for m in app.markdown))
            self.assertFalse(any("Original abstract" in m.value for m in app.markdown))
            self.assertTrue(any("Privacy policy" in m.value for m in app.markdown))
            self.assertFalse(any("awaiting an AI" in c.value for c in app.caption))
            next(b for b in app.button if b.label == "Next").click().run()
            self.assertEqual(app.subheader[0].value, "Paper 5")
            ratings.assert_not_called()
            notes.assert_not_called()

    def test_linked_filters_date_presets_and_reset(self):
        app = self.app()
        app.radio(key="public_view").set_value("Explore").run()
        self.assertIsNone(app.date_input(key="end_date").value)
        app.selectbox(key="category").select("Society").run()
        self.assertEqual(app.selectbox(key="topic").options, ["Culture"])
        app.selectbox(key="date_range").select("7 days").run()
        self.assertEqual(app.date_input(key="start_date").value, app.date_input(key="end_date").value-timedelta(days=6))
        next(b for b in app.button if b.label=="Reset filters").click().run()
        self.assertIsNone(app.selectbox(key="category").value)
        self.assertIsNone(app.date_input(key="start_date").value)
        self.assertIsNone(app.date_input(key="end_date").value)
        self.assertFalse(app.error)

    def test_favorite_projection_and_unknown_update(self):
        self.finished = None
        with patch.object(library, "reader_connection") as reader:
            conn = reader.return_value.__enter__.return_value
            conn.execute.return_value.fetchall.return_value = [{"work_id": 4}]
            app=self.app()
            self.assertTrue(app.warning)
            app.radio(key="public_view").set_value(library.FAVORITES).run()
            self.assertEqual([x.value for x in app.subheader], ["Paper 4"])
            self.assertFalse(app.error)

    def test_error_does_not_leak_database_details(self):
        with patch.object(library, "select_rows", side_effect=RuntimeError("secret connection details")):
            app = self.app()
            self.assertTrue(app.error)
            self.assertTrue(app.warning)
            self.assertNotIn("secret connection details",str([x.value for x in app.error]))


if __name__ == "__main__":
    unittest.main()
