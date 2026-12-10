"""CSV contract checks and opt-in read-only database safety checks."""
import csv
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from evals.check_reference import FIELDS, ROOT, check, read_questions, compare_reports


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_questions(ROOT/'evals/golden_questions.csv')

    def test_runner_stops_before_spending_or_opening_results_on_bad_reference(self):
        from evals import run_evals
        report = {'results': [{'id': 'Q03', 'status': 'fail', 'reason': 'sql_error'}]}
        with tempfile.TemporaryDirectory() as temp:
            result_path = Path(temp) / 'results.csv'
            with patch.dict(os.environ, CHATBOT_DATABASE_URL='fixture', OPENAI_API_KEY='fixture'), \
                    patch('sys.argv', ['run_evals', '--output', str(result_path)]), \
                    patch.object(run_evals.psycopg, 'connect'), patch.object(run_evals, 'check', return_value=report), \
                    patch.object(run_evals, 'run_question') as model, \
                    self.assertRaises(SystemExit), patch('sys.stderr') as stderr:
                run_evals.main()
            self.assertIn('Q03 (sql_error)', str(stderr.write.call_args_list))
            model.assert_not_called()
            self.assertFalse(result_path.exists())

    def test_agreed_set_and_sources(self):
        self.assertEqual(len(self.rows), 15)
        self.assertEqual(sum(r['source'] == 'baseline' for r in self.rows), 8)
        self.assertEqual(sum(r['category'] == 'should_decline' for r in self.rows), 3)

    def rejected(self, rows):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'questions.csv'
            with path.open('w', encoding='utf-8', newline='') as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaises(ValueError):
                read_questions(path)

    def test_duplicate_id_rejected(self):
        self.rows[1]['id'] = 'Q01'
        self.rejected(self.rows)

    def test_decline_sql_rejected(self):
        self.rows[-1]['reference_sql'] = 'SELECT 1'
        self.rejected(self.rows)

    def test_missing_baseline_source_rejected(self):
        self.rows[0]['source'] = 'other'
        self.rejected(self.rows)

    def test_admin_connection_rejected_before_question_execution(self):
        conn = Mock()
        conn.execute.return_value.fetchone.return_value = ('postgres','postgres','on',None)
        with self.assertRaises(ValueError):
            check(conn, self.rows)
        self.assertFalse(any(call.kwargs.get('prepare') for call in conn.execute.call_args_list))

    def test_comparison_detects_values_not_just_row_counts(self):
        from copy import deepcopy
        before = {'passed': True, 'as_of': 'earlier', 'questions_sha256': 'same',
                  'results': [{'id':'Q01', 'status':'pass', 'sql_sha256':'same',
                               'columns':['count'], 'rows': [[5]]}]}
        after = deepcopy(before)
        after['as_of'] = 'later'
        after['results'][0]['rows'] = [(5,)]
        self.assertEqual(compare_reports(before, after)['unchanged'], ['Q01'])
        after['results'][0]['rows'] = [(6,)]
        self.assertEqual(compare_reports(before, after)['changed'], ['Q01'])
        after['questions_sha256'] = 'different'
        with self.assertRaises(ValueError):
            compare_reports(before, after)


@unittest.skipUnless(os.getenv('REFERENCE_TEST_DATABASE') == '1', 'opt-in reader database checks')
class ReaderSafetyTests(unittest.TestCase):
    def connect(self):
        import psycopg
        from dotenv import dotenv_values
        return psycopg.connect(dotenv_values(ROOT/'.env')['APP_DATABASE_URL'], connect_timeout=15)

    def test_no_rows_writes_and_multiple_statements_fail_but_next_query_runs(self):
        queries = [
            'SELECT 1 WHERE false',
            'WITH attempted AS (DELETE FROM works WHERE false RETURNING work_id) SELECT * FROM attempted',
            'SELECT 1; SELECT 2',
            "SELECT current_setting('transaction_read_only'),current_user",
        ]
        questions = [dict(id=f'Q{i:02}', category='lookup', reference_sql=sql)
                     for i, sql in enumerate(queries, 1)]
        with self.connect() as conn:
            report = check(conn, questions)
            conn.rollback()
        results = report['results']
        self.assertFalse(report['passed'])
        self.assertEqual(results[0]['reason'], 'empty_result')
        self.assertIn(results[1]['sqlstate'], ('42501', '25006'))
        self.assertEqual(results[2]['reason'], 'sql_error')
        self.assertEqual(results[3]['rows'], [('on','app_reader')])

    def test_reading_activity_and_unpublished_proposal(self):
        questions = read_questions(ROOT/'evals/golden_questions.csv')
        # These read-only fixtures shadow the real tables for each query.
        fixture = """WITH works(work_id,title,publication_date,first_seen_at) AS
            (SELECT i,i::text,current_date,now() FROM generate_series(1,4) i),
            work_assessments(work_id,assessed_by,value_rating,first_seen_at,assessment_id) AS
            (SELECT i,'ai',5,now(),i FROM generate_series(1,3) i),
            reading_notes(work_id,deleted_at,import_key,reading_status,notes,quoted_passage,key_references) AS
            (VALUES (1,NULL::timestamptz,'notebook:want-to-read:1','not_started',NULL::text,NULL::text,NULL::text),
                    (2,now(),'old','complete','old note',NULL,NULL),
                    (3,NULL,'active','complete','current note',NULL,NULL)),
            agent_proposals(work_id,status) AS (VALUES (4,'pending'))"""
        with self.connect() as conn:
            conn.read_only = True
            unread = conn.execute(fixture + ', ' + questions[0]['reference_sql'].removeprefix('WITH ')).fetchall()
            self.assertEqual([row[0] for row in unread], ['1', '2'])
            count, unassessed = conn.execute(fixture + ', ' + questions[10]['reference_sql'].removeprefix('WITH ')).fetchone()
            self.assertEqual(count, 1)
            self.assertEqual([row['work_id'] for row in unassessed], [4])

    def test_no_pending_articles_is_an_explicit_nonempty_answer(self):
        questions = read_questions(ROOT/'evals/golden_questions.csv')
        pending = dict(questions[10])
        # Force an empty candidate set without modifying any source data.
        pending['reference_sql'] = pending['reference_sql'].replace(
            'FROM works w WHERE NOT EXISTS', 'FROM works w WHERE false AND NOT EXISTS')
        with self.connect() as conn:
            report = check(conn, [pending])
            conn.rollback()
        self.assertTrue(report['passed'])
        self.assertEqual(report['results'][0]['rows'], [(0, [])])


if __name__ == '__main__':
    unittest.main()
