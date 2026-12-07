"""Verify source data and save/compare a private fingerprint across loader reruns."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ingest.load import assessment_text, prepare, prepare_assessments, prepare_connections


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, default=ROOT / 'data/raw/20261029T155716Z_d357540f')
    parser.add_argument('--assessments', type=Path)
    parser.add_argument('--connections', type=Path)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--compare', action='store_true')
    args = parser.parse_args()
    try:
        import psycopg
        from dotenv import load_dotenv
        load_dotenv(ROOT / '.env')
        rows = prepare(args.run_dir)
        source_ids = [values[0] for values, _, _ in rows]
        prior = json.loads(args.snapshot.read_text()) if args.compare else None
        assessments = prepare_assessments(args.assessments, rows)
        connections = prepare_connections(args.connections, rows)
        with psycopg.connect(os.environ['DATABASE_URL'], connect_timeout=10) as conn:
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            works = conn.execute('''SELECT openalex_id,title,doi,publication_date,
                publication_year,work_type,language,abstract,openalex_topic,is_open_access,
                pdf_url,source_url FROM works WHERE source='openalex' AND openalex_id = ANY(%s) ORDER BY openalex_id''', (source_ids,)).fetchall()
            assert works == sorted([tuple(v) for v, _, _ in rows]), 'Work/source mismatch'
            credits = conn.execute('''SELECT w.openalex_id,a.author_openalex_id,a.author_name,a.author_order
                FROM authorships a JOIN works w USING(work_id)
                WHERE w.source='openalex' AND w.openalex_id = ANY(%s) ORDER BY 1,2''', (source_ids,)).fetchall()
            expected = sorted((v[0], *credit) for v, _, cs in rows for credit in cs)
            assert credits == expected, 'Author/source mismatch'
            for key, source_id, _, assessment in assessments:
                found = conn.execute('''SELECT to_jsonb(a),w.openalex_id FROM work_assessments a
                    JOIN works w USING(work_id) WHERE a.import_key=%s''', (key,)).fetchone()
                assert found and found[1] == source_id, 'Missing/wrong assessment parent'
                summary, _ = assessment_text(assessment)
                for field in ('assessed_by', 'categories', 'value_rating', 'value_reason',
                              'relevance_reason', 'estimated_reading_minutes', 'review_basis',
                              'assessment_reason', 'model_used'):
                    assert found[0][field] == assessment.get(field), 'Assessment mismatch'
                assert found[0]['summary'] == summary, 'Assessment summary mismatch'
            if connections:
                actual = {key: (record, source, target) for key, record, source, target in conn.execute('''
                    SELECT c.import_key,to_jsonb(c),f.openalex_id,t.openalex_id
                    FROM work_connections c JOIN works f ON f.work_id=c.from_work_id
                    JOIN works t ON t.work_id=c.to_work_id WHERE c.import_key = ANY(%s)
                    ''', ([key for key, _ in connections],)).fetchall()}
                assert len(actual) == len(connections), 'Missing connections'
                for key, expected in connections:
                    record, source, target = actual[key]
                    assert (source, target) == (expected['from_openalex_id'], expected['to_openalex_id']), 'Wrong connection parents'
                    assert all(record[k] == expected[k] for k in (
                        'connection_type','explanation','evidence','review_basis','proposed_by','review_status')), 'Connection mismatch'
                    assert record['user_comment'] is None, 'Unexpected personal comment'
            tables = conn.execute("SELECT relname,relrowsecurity FROM pg_class WHERE relnamespace='public'::regnamespace AND relkind='r' ORDER BY relname").fetchall()
            secured = {name for name, enabled in tables if enabled}
            core = {'works', 'authorships', 'work_assessments', 'reading_notes', 'work_connections'}
            assert core <= secured, 'Missing core table or row-level security'
            if prior is None or prior.get('scope') == 'selected_import':
                snapshots = {
                    'works': conn.execute('SELECT to_jsonb(w) FROM works w WHERE openalex_id = ANY(%s) ORDER BY work_id', (source_ids,)).fetchall(),
                    'authorships': conn.execute('''SELECT to_jsonb(a) FROM authorships a JOIN works USING(work_id)
                        WHERE openalex_id = ANY(%s) ORDER BY authorship_id''', (source_ids,)).fetchall(),
                    'work_assessments': conn.execute('SELECT to_jsonb(a) FROM work_assessments a WHERE import_key = ANY(%s) ORDER BY assessment_id',
                                                     ([row[0] for row in assessments],)).fetchall(),
                    'work_connections': conn.execute('SELECT to_jsonb(c) FROM work_connections c WHERE import_key = ANY(%s) ORDER BY connection_id',
                                                     ([row[0] for row in connections],)).fetchall(),
                }
            else:
                # Earlier milestone snapshots fingerprinted the whole library.
                snapshots = {
                    'works': conn.execute('SELECT to_jsonb(w) FROM works w ORDER BY work_id').fetchall(),
                    'authorships': conn.execute('SELECT to_jsonb(a) FROM authorships a ORDER BY authorship_id').fetchall(),
                    'work_assessments': conn.execute('SELECT to_jsonb(a) FROM work_assessments a ORDER BY assessment_id').fetchall(),
                    'reading_notes': conn.execute('SELECT to_jsonb(n) FROM reading_notes n ORDER BY note_id').fetchall(),
                    'work_connections': conn.execute('SELECT to_jsonb(c) FROM work_connections c ORDER BY connection_id').fetchall(),
                }
        counts = {k: len(v) for k, v in snapshots.items()}
        digest = hashlib.sha256(json.dumps(snapshots, sort_keys=True, default=str).encode()).hexdigest()
        evidence = {'counts': counts, 'sha256': digest}
        if prior is None or prior.get('scope') == 'selected_import':
            evidence['scope'] = 'selected_import'
        if args.compare:
            assert prior == evidence, 'Rerun changed stored records'
        else:
            args.snapshot.parent.mkdir(parents=True, exist_ok=True)
            with args.snapshot.open('x', encoding='utf-8') as handle:
                handle.write(json.dumps(evidence, indent=2)+'\n')
        print('Verified source fields, author credits, supplied assessments/connections, and RLS.')
        print(json.dumps(counts))
        print('Snapshot rows and audit timestamps unchanged.' if args.compare else 'Saved private rerun fingerprint.')
        return 0
    except Exception as error:
        print('Verification failed (' + type(error).__name__ + '). Details suppressed to protect private data.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
