"""Verify course reader and pending-proposal review privileges without committing changes."""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
TABLES = {'works': 'title', 'authorships': 'work_id', 'reading_notes': 'work_id',
          'work_assessments': 'work_id', 'work_connections': 'from_work_id',
          'sync_state': 'pipeline', 'sync_runs': 'status', 'agent_runs': 'goal', 'agent_proposals': 'content'}


def check(conn):
    user, login = conn.execute('SELECT current_user, session_user').fetchone()
    print('Database user:', user)
    if (user, login) != ('app_reader', 'app_reader'):
        print('[FAIL] Refusing permission tests with another role.')
        return 1
    failed = False
    for table, column in TABLES.items():
        query = sql.SQL('SELECT count(*) FROM public.{}').format(sql.Identifier(table))
        print(query.as_string(conn) + ';')
        print('  SELECT succeeded; rows:', conn.execute(query).fetchone()[0])
        privileges = conn.execute(
            "SELECT has_table_privilege(current_user,%s,p) FROM "
            "unnest(ARRAY['INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER']) p",
            ('public.' + table,),
        ).fetchall()
        if any(row[0] for row in privileges):
            print('[FAIL] Unexpected non-SELECT table privilege:', table)
            failed = True
        # Empty predicates prevent changes even if permissions are incorrect.
        # Rollback provides an additional safeguard; INSERT uses no sequence.
        probes = [
            sql.SQL('DELETE FROM public.{} WHERE false').format(sql.Identifier(table)),
            sql.SQL('INSERT INTO public.{} ({}) SELECT {} FROM public.{} WHERE false').format(
                sql.Identifier(table), sql.Identifier(column), sql.Identifier(column), sql.Identifier(table)),
        ]
        probes.append(sql.SQL('UPDATE public.{} SET {} = {} WHERE false').format(
            sql.Identifier(table), sql.Identifier(column), sql.Identifier(column)))
        writable = conn.execute("""SELECT attname FROM pg_attribute
            WHERE attrelid = %s::regclass AND attnum > 0 AND NOT attisdropped
              AND has_column_privilege(current_user, attrelid, attnum, 'UPDATE')""",
            ('public.' + table,)).fetchall()
        expected = {'status', 'reviewed_at', 'reviewer_note'} if table == 'agent_proposals' else set()
        if {name for name, in writable} != expected:
            print('[FAIL] Unexpected writable columns:', table)
            failed = True
        for query in probes:
            print(query.as_string(conn) + ';')
            try:
                with conn.transaction(force_rollback=True):
                    conn.execute(query)
            except psycopg.errors.InsufficientPrivilege:
                print('  permission denied (SQLSTATE 42501) [expected]')
            else:
                print('[FAIL] Write command was permitted; no rows changed.')
                failed = True
    with conn.transaction(force_rollback=True):
        pending = conn.execute("SELECT proposal_id FROM public.agent_proposals WHERE status='pending' ORDER BY proposal_id LIMIT 1").fetchone()
        if pending:
            changed = conn.execute("""UPDATE public.agent_proposals SET status='rejected',
                reviewed_at=now(), reviewer_note='rollback-only access test'
                WHERE proposal_id=%s AND status='pending' RETURNING proposal_id""", pending).fetchone()
            if changed != pending:
                print('[FAIL] Pending proposal could not be reviewed.')
                failed = True
            else:
                print('Pending proposal review succeeded inside a rolled-back transaction.')
        else:
            print('Review column grants checked; a pending fixture is needed to exercise a row transition.')
    if conn.execute("SELECT has_schema_privilege(current_user,'public','CREATE')").fetchone()[0]:
        print('[FAIL] Unexpected CREATE permission on public schema.')
        failed = True
    print('[FAIL] Access checks failed.' if failed else f'[ok] All {len(TABLES)} tables readable; INSERT and DELETE denied; no changes committed.')
    return int(failed)


def main():
    load_dotenv(ROOT / '.env')
    url = os.environ.get('APP_DATABASE_URL')
    if not url:
        print('[FAIL] APP_DATABASE_URL is not set.')
        return 1
    try:
        with psycopg.connect(url, connect_timeout=10, autocommit=True) as conn:
            return check(conn)
    except Exception as error:
        print('[FAIL] ' + type(error).__name__ + '; connection details omitted for privacy.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
