"""Notebook access, persistence requests, and the private Streamlit workflow."""
from contextlib import contextmanager
import os
import time
import unittest
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

from app import library_access as access, streamlit_app as library
from app.test_streamlit_app import NOW, paper


IDENTITY = {"is_logged_in": True, "iss": "https://accounts.google.com",
            "sub": "owner-id", "exp": time.time() + 3600}


class NotebookAccessTests(unittest.TestCase):
    def test_only_configured_google_identity_can_use_either_private_operation(self):
        with patch.dict(os.environ, {"NOTEBOOK_GOOGLE_SUB": "owner-id"}):
            for changes in ({"is_logged_in": False}, {"sub": "someone-else"},
                            {"iss": "different-provider"}, {"exp": 1}, {"exp": None}):
                with self.subTest(changes=changes), patch.object(access.st, "user", IDENTITY | changes):
                    with patch.object(access.psycopg, "connect") as connect:
                        with self.assertRaises(access.LibraryUnavailable):
                            access.read_notes()
                        with self.assertRaises(access.LibraryUnavailable):
                            access.save_note(3, "notebook:k", "my thoughts", "", "", None)
                        connect.assert_not_called()
            with patch.object(access.st, "user", IDENTITY):
                self.assertTrue(access.owner_signed_in())
                with patch.dict(os.environ, {"NOTEBOOK_GOOGLE_SUB": ""}):
                    self.assertFalse(access.owner_signed_in())

    def test_wrong_role_is_refused_at_both_checks(self):
        with patch.object(access, "owner_signed_in", return_value=True):
            for username in ("postgres", "app_reader", "library_web_reader", "library_notebook"):
                url = f"postgresql://{username}.project@example.org/db"
                with self.subTest(username=username), patch.dict(os.environ, {"NOTEBOOK_DATABASE_URL": url}):
                    with patch.object(access.psycopg, "connect") as connect:
                        connection = connect.return_value.__enter__.return_value
                        connection.execute.return_value.fetchone.return_value = {
                            "role": "library_notebook", "login": "postgres"}
                        with self.assertRaises(access.LibraryUnavailable):
                            access.read_notes()
                        self.assertEqual(connect.call_count, int(username == "library_notebook"))

    def test_retry_uses_same_key_and_preserves_exact_words(self):
        db = MagicMock()
        text = "  O'Brien\nmy *own* thought  "
        fields = {"work_id": 7, "notes": text, "quoted_passage": "  quote ",
                  "key_references": "p. 3", "reading_status": None}
        db.execute.return_value.fetchone.side_effect = [{"note_id": 1}, None, fields, None, fields]
        @contextmanager
        def database(*, notebook):
            self.assertTrue(notebook)
            yield db
        with patch.object(access, "database_connection", database):
            for _ in range(2):
                access.save_note(7, "notebook:abc", text, "  quote ", "p. 3", None)
            with self.assertRaises(access.EarlierSave):
                access.save_note(7, "notebook:abc", "edited", "  quote ", "p. 3", None)
        sql, params = db.execute.call_args_list[0].args
        self.assertIn("ON CONFLICT (import_key) DO NOTHING", sql)
        self.assertNotIn(text, sql)
        self.assertEqual(params, (*fields.values(), "notebook:abc"))
        self.assertEqual(db.execute.call_args_list[0], db.execute.call_args_list[1])
        for call in db.execute.call_args_list:
            self.assertNotIn("work_assessments", call.args[0])

    def test_empty_note_and_location_only_do_not_open_database(self):
        with patch.object(access, "database_connection") as db:
            with self.assertRaises(access.LibraryUnavailable):
                access.save_note(1, "notebook:k", " ", "", "p. 2", None)
            db.assert_not_called()


class NotebookViewTests(unittest.TestCase):
    def test_combined_form_filter_and_public_privacy(self):
        now = library.datetime.now(library.timezone.utc)
        row = paper(publication_date=now.date())
        assessment = dict(row, last_updated_at=now, reading_status="partial",
                          value_rating=4, value_reason="private reason", is_favorite=False)
        def query(sql, parameters=(), *, assessment_revision=None):
            if sql == library.FRESHNESS_SQL:
                return [{"finished_at": now}]
            return [] if sql == library.AUTHORS_SQL else [row]
        with (patch.dict(os.environ, {"NOTEBOOK_GOOGLE_SUB":"owner-id"}),
              patch.object(access.st, "user", IDENTITY),
              patch.object(library, "assessment_revision", return_value=1),
              patch.object(library, "select_rows", side_effect=query),
              patch.object(access, "read_notes", return_value=[]),
              patch.object(access, "read_assessments", return_value=[assessment]),
              patch.object(access, "connections", return_value=[]),
              patch.object(access, "save_reading") as save):
            app=AppTest.from_string("from app.streamlit_app import main\nmain()").run()
            app.radio(key="library_view").set_value("My reading").run()
            app.multiselect[0].set_value(["4/5"]).run()
            self.assertTrue(any("My rating 4/5" in m.value for m in app.markdown))
            app.button(key="notes_1").click().run()
            app.text_area[0].set_value("First dated note")
            app.checkbox[0].check()
            save.side_effect=access.LibraryUnavailable("Please try again.")
            next(b for b in app.button if b.label=="Save").click().run()
            self.assertTrue(app.error)
            save.side_effect=None
            next(b for b in app.button if b.label=="Save").click().run()
            self.assertEqual(save.call_args_list[0],save.call_args_list[1])
            self.assertTrue(save.call_args.args[7])
            self.assertEqual(save.call_args.args[2],"First dated note")
            self.assertEqual(app.text_area[0].value,"")
            with patch.object(access.st, "user", IDENTITY | {"sub":"different"}):
                app.run()
                self.assertFalse(app.text_area)
                self.assertFalse(any("My rating" in m.value for m in app.markdown))
                self.assertFalse(app.error)


if __name__ == "__main__":
    unittest.main()
