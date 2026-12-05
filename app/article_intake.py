"""Owner-only intake and confirmed removal. These actions are outside the agent registry."""
import os
from pathlib import Path
import re
from urllib.parse import quote

import psycopg
import requests
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from ingest.source_evidence import extract, read_link, recover, usable
from ingest.load import abstract_text
from ingest.sync import LOCK_ID, doi_key
if __package__:
    from . import library_access as access
else:
    import library_access as access


def owner_connection():
    if not access.owner_signed_in():
        raise PermissionError("Sign in as the library owner.")
    url = os.getenv("MANUAL_SYNC_DATABASE_URL")
    if not url:
        raise ValueError("Set MANUAL_SYNC_DATABASE_URL in the service environment.")
    try:
        return psycopg.connect(url, row_factory=dict_row, connect_timeout=5,
                               options="-c statement_timeout=10000")
    except psycopg.ProgrammingError:
        raise ValueError("MANUAL_SYNC_DATABASE_URL contains an invalid PostgreSQL connection string.") from None
    except psycopg.OperationalError:
        raise ValueError("Could not connect to the database using MANUAL_SYNC_DATABASE_URL. Check the login and connection settings.") from None


def remove_pending(articles):
    """Recheck and remove the confirmed (work_id, title) pairs in one transaction."""
    if not 1 <= len(articles) <= 5 or len({wid for wid, _ in articles}) != len(articles):
        raise ValueError("Select one to five different articles.")
    with owner_connection() as db:
        db.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        for work_id, title in sorted(articles):
            _remove_article(db, work_id, title)


def _remove_article(db, work_id, title):
    row = db.execute("""SELECT openalex_id, doi FROM public.works
        WHERE work_id=%s AND title=%s AND ai_scope IS DISTINCT FROM 'excluded'
        FOR UPDATE""", (work_id, title)).fetchone()
    if not row or db.execute("""SELECT 1 FROM public.agent_proposals WHERE work_id=%s AND status <> 'rejected'
            UNION ALL SELECT 1 FROM public.work_assessments WHERE work_id=%s""",
            (work_id, work_id)).fetchone():
        raise ValueError("This article has changed or left the queue. Refresh before continuing.")
    identifiers = [v for v in (row["openalex_id"], doi_key(row["doi"])) if v]
    if identifiers:
        db.execute("""INSERT INTO public.sync_state(pipeline,state)
            VALUES ('owner_removed_identifiers',%s)
            ON CONFLICT(pipeline) DO UPDATE SET state=sync_state.state || EXCLUDED.state,
            last_updated_at=now()""", (Jsonb(dict.fromkeys(identifiers, True)),))
    db.execute("DELETE FROM public.agent_proposals WHERE work_id=%s AND status='rejected'", (work_id,))
    db.execute("DELETE FROM public.work_connections WHERE from_work_id=%s OR to_work_id=%s",
               (work_id, work_id))
    db.execute("DELETE FROM public.reading_notes WHERE work_id=%s", (work_id,))
    db.execute("DELETE FROM public.authorships WHERE work_id=%s", (work_id,))
    if db.execute("DELETE FROM public.works WHERE work_id=%s RETURNING work_id", (work_id,)).fetchone() is None:
        raise ValueError("Removal was blocked. No selected articles were removed.")


def preview(link, upload):
    if not access.owner_signed_in():
        raise PermissionError("Sign in as the library owner.")
    if upload is not None:
        data = upload.getvalue()
        if not data.startswith(b"%PDF"):
            raise ValueError("Choose a PDF file.")
        item = extract(data, filename=Path(upload.name).stem)
        item["filename"] = Path(upload.name).name
    else:
        link = link.strip()
        identifier = re.fullmatch(r"https://openalex\.org/(W\d+)/?", link, re.I)
        doi = doi_key(link) if link.lower().startswith("https://doi.org/") else ""
        item = None
        if identifier or doi:
            lookup = identifier.group(1).upper() if identifier else "https://doi.org/" + doi
            try:
                response = requests.get("https://api.openalex.org/works/" + quote(lookup,safe="/:"),
                                        params={"api_key":os.getenv("OPENALEX_API_KEY","")},
                                        timeout=8, allow_redirects=False)
                if response.status_code == 200:
                    record = response.json()
                    abstract = abstract_text(record.get("abstract_inverted_index"))
                    item = (dict(excerpt=abstract, abstract=abstract, evidence_url=record["id"])
                            if usable(abstract) else recover(record))
                    if item:
                        item.update(title=record["display_name"],doi=record.get("doi"),openalex=record["id"])
            except (requests.RequestException,ValueError,KeyError):
                pass
        if not item:
            item = read_link(link)
    item["link"] = link.strip()
    return item


def add(item, title, doi="", openalex=""):
    title = title.strip()
    if not title or not usable(item["excerpt"]):
        raise ValueError("A title and a readable article passage are required.")
    link = item["link"]
    doi = doi_key(doi or item.get("doi") or (link if link.startswith("https://doi.org/") else ""))
    openalex = openalex.strip() or (link if re.fullmatch(r"https://openalex.org/W\d+", link) else "")
    if doi and not re.fullmatch(r"10\.\d{4,9}/\S+", doi, re.I):
        raise ValueError("Enter a DOI starting with 10.")
    if openalex and not re.fullmatch(r"https://openalex.org/W\d+", openalex):
        raise ValueError("Use the full OpenAlex work URL.")
    with owner_connection() as db:
        db.execute("SELECT pg_advisory_xact_lock(%s)",(LOCK_ID,))
        exists = db.execute("""SELECT work_id FROM public.works WHERE lower(btrim(title))=lower(%s)
            OR openalex_id=%s OR lower(regexp_replace(doi,'^https?://doi.org/','','i'))=%s
            OR source_url=%s""",(title,openalex or None,doi or None,link or None)).fetchone()
        if exists:
            raise ValueError("This article is already in your library.")
        block = db.execute("SELECT state FROM public.sync_state WHERE pipeline='owner_removed_identifiers'").fetchone()
        if block and ({doi,openalex} - {""}).intersection(block["state"]):
            raise ValueError("This article was previously deleted and blocked.")
        return db.execute("""INSERT INTO public.works(source,file_path,title,doi,openalex_id,source_url,abstract,raw)
            VALUES ('upload',%s,%s,%s,%s,%s,%s,%s) RETURNING work_id""",
            (item.get("filename") or link,title,doi or None,openalex or None,link or None,item.get("abstract"),
             Jsonb({k:item[k] for k in ("excerpt","evidence_url")}))).fetchone()["work_id"]
