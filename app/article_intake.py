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
    return psycopg.connect(os.environ["MANUAL_SYNC_DATABASE_URL"], row_factory=dict_row,
                           connect_timeout=5, options="-c statement_timeout=10000")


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


def remove(ids):
    with owner_connection() as db:
        db.execute("SELECT pg_advisory_xact_lock(%s)",(LOCK_ID,))
        rows = db.execute("""SELECT work_id,openalex_id,doi FROM public.works w WHERE work_id=ANY(%s)
            AND NOT EXISTS (SELECT FROM public.agent_proposals p WHERE p.work_id=w.work_id)
            AND NOT EXISTS (SELECT FROM public.work_assessments a WHERE a.work_id=w.work_id)
            FOR UPDATE""",(ids,)).fetchall()
        if len(rows)!=len(set(ids)):
            raise ValueError("The queue changed. Refresh and select the articles again.")
        keys = {key for row in rows for key in (row["openalex_id"],doi_key(row["doi"])) if key}
        if keys:
            db.execute("""INSERT INTO public.sync_state(pipeline,state) VALUES ('owner_removed_identifiers',%s)
                ON CONFLICT(pipeline) DO UPDATE SET state=sync_state.state || excluded.state,last_updated_at=now()""",
                (Jsonb(dict.fromkeys(keys,True)),))
        db.execute("DELETE FROM public.authorships WHERE work_id=ANY(%s)",(ids,))
        db.execute("DELETE FROM public.works WHERE work_id=ANY(%s)",(ids,))
