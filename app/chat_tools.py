"""Read-only database tools for the signed-in research chatbot."""

import os
import json

import psycopg
from psycopg.rows import dict_row


def _read_rows(sql, params):
    url = os.environ.get("CHATBOT_DATABASE_URL")
    if not url:
        raise RuntimeError("The chatbot reader connection is not configured.")
    try:
        with psycopg.connect(url, connect_timeout=10, row_factory=dict_row) as conn:
            conn.read_only = True
            conn.execute("SET LOCAL statement_timeout = '10s'")
            conn.execute("SET LOCAL TIME ZONE 'America/Chicago'")
            identity = conn.execute("SELECT current_user, session_user").fetchone()
            if identity != {"current_user": "app_reader", "session_user": "app_reader"}:
                raise RuntimeError("The chatbot requires the app_reader login.")
            return conn.execute(sql, params).fetchall()
    except psycopg.Error:
        raise RuntimeError("Library data is temporarily unavailable.") from None


def get_data_freshness(scope):
    """Return the latest completed discovery check, optionally requiring new papers."""
    if scope not in ("latest_check", "latest_additions"):
        raise ValueError("Choose latest_check or latest_additions.")
    return _read_rows("""
                SELECT run_id, started_at, finished_at, trigger, records_fetched,
                       records_inserted, records_updated
                FROM public.sync_runs
                WHERE status = 'success' AND NOT dry_run AND mode = 'discovery_only'
                  AND outcome = 'completed' AND finished_at IS NOT NULL
                  AND records_inserted >= %s
                ORDER BY finished_at DESC, run_id
                LIMIT 1
                """, (int(scope == "latest_additions"),))


def _bounded_integer(value, maximum):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"Expected an integer from 1 to {maximum}.")


def get_top_rated_recent_papers(days, limit):
    _bounded_integer(days, 365)
    _bounded_integer(limit, 20)
    return _read_rows("""
        SELECT w.work_id, w.title, w.publication_date, a.value_rating AS ai_value_rating
        FROM public.works w
        JOIN LATERAL (
            SELECT value_rating FROM public.work_assessments
            WHERE work_id = w.work_id AND assessed_by = 'ai'
            ORDER BY first_seen_at DESC, assessment_id DESC LIMIT 1
        ) a ON true
        WHERE w.publication_date BETWEEN CURRENT_DATE - %s AND CURRENT_DATE
          AND a.value_rating IS NOT NULL
        ORDER BY a.value_rating DESC, w.publication_date DESC, w.work_id
        LIMIT %s
    """, (days - 1, limit))


def get_most_cited_papers(limit):
    _bounded_integer(limit, 20)
    return _read_rows("""
        SELECT work_id, title, publication_date, cited_by_count, publication_name,
               is_retracted, metadata_checked_at
        FROM public.works WHERE cited_by_count IS NOT NULL
        ORDER BY cited_by_count DESC, publication_date DESC NULLS LAST, work_id
        LIMIT %s
    """, (limit,))


def _schema(function, description, properties):
    return {"type": "function", "name": function.__name__, "description": description,
            "strict": True, "parameters": {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}}


LIMIT = {"type": "integer", "minimum": 1, "maximum": 20}
TOOLS = [
    _schema(get_data_freshness, "Latest successful discovery sync. Use latest_additions when asked when new papers were added.",
            {"scope": {"type": "string", "enum": ["latest_check", "latest_additions"]}}),
    _schema(get_top_rated_recent_papers, "Rank recently published library papers by latest AI relevance rating. Default to 90 days and 10 results.",
            {"days": {"type": "integer", "minimum": 1, "maximum": 365}, "limit": LIMIT}),
    _schema(get_most_cited_papers, "Rank library papers by incoming scholarly citations. Default to 5 results. No media attention or quality scores.",
            {"limit": LIMIT}),
]
FUNCTIONS = {f.__name__: f for f in (get_data_freshness, get_top_rated_recent_papers, get_most_cited_papers)}


def run_tool(name, arguments):
    function = FUNCTIONS.get(name)
    if function is None:
        return json.dumps({"error": "Unknown tool."})
    try:
        rows = function(**json.loads(arguments))
        return json.dumps({"records": rows, "row_count": len(rows)}, default=str)
    except (ValueError, TypeError):
        return json.dumps({"error": "Invalid tool arguments."})
    except RuntimeError:
        return json.dumps({"error": "The library reader is unavailable."})
