"""Research discovery library with a Google-authenticated owner notebook. Run with Streamlit from the repository root."""

from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import ipaddress
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from uuid import uuid4
import streamlit as st
from streamlit.errors import StreamlitMissingAuthlibError
from dotenv import dotenv_values, load_dotenv


if __package__:
    from . import chatbot, library_access as access, owner_workspace
else:  # streamlit run app/streamlit_app.py
    import library_access as access
    import chatbot
    import owner_workspace

LibraryUnavailable = access.LibraryUnavailable
ROOT = Path(__file__).resolve().parents[1]

CACHE_TTL_SECONDS = 900
FRESHNESS_LIMIT = chatbot.FRESHNESS_LIMIT
PAGE_SIZE = 10
RECOMMENDATION_MINIMUM = 3
REVIEW_BASIS_LABELS = {
    "metadata": "metadata only", "abstract": "abstract only",
    "excerpt": "excerpt only", "full_text": "full text",
}

# Select public-facing fields explicitly. Private notes, user assessments,
# import paths, raw JSON, and internal assessment context stay out. The
# database's public reader policy excludes works outside the curated AI scope.
PUBLIC_LIBRARY = """
WITH latest_ai AS (
    SELECT DISTINCT ON (work_id)
        work_id, value_rating, summary, value_reason, relevance_reason,
        review_basis, categories
    FROM public.work_assessments
    WHERE assessed_by = 'ai'
    ORDER BY work_id, first_seen_at DESC, assessment_id DESC
), public_works AS (
    SELECT work_id, title, publication_date, first_seen_at, openalex_topic,
           source, source_url, doi, openalex_id, abstract, publication_name, is_retracted
    FROM public.works
    JOIN latest_ai USING (work_id)
    WHERE (source = 'openalex' OR (source = 'upload' AND source_url ~* '^https?://'))
      AND latest_ai.summary ~ '[^[:space:]]'
)
"""

STATS_SQL = PUBLIC_LIBRARY + """
SELECT count(*) AS total_papers,
       count(*) FILTER (
           WHERE w.publication_date BETWEEN %s AND %s
       ) AS recent_papers,
       count(*) FILTER (WHERE a.value_rating IS NULL) AS awaiting_assessment
FROM public_works w
LEFT JOIN latest_ai a ON a.work_id = w.work_id
"""

TOPICS_SQL = PUBLIC_LIBRARY + """
SELECT topic, count(*) AS paper_count
FROM (
    SELECT work_id, nullif(btrim(openalex_topic), '') AS topic FROM public_works
) AS topics
WHERE topic IS NOT NULL
GROUP BY topic
ORDER BY lower(topic), topic
"""

ARTICLE_ROWS = PUBLIC_LIBRARY + """
SELECT w.work_id, w.title, w.publication_date, w.first_seen_at,
       w.abstract, w.openalex_topic, w.source, w.source_url, w.doi, w.openalex_id, w.publication_name, w.is_retracted,
       a.value_rating, a.summary, a.value_reason,
       a.relevance_reason, a.review_basis, a.categories,
       count(*) OVER () AS matching_papers
FROM public_works w
LEFT JOIN latest_ai a ON a.work_id = w.work_id
"""

ARTICLE_SQL = ARTICLE_ROWS + "WHERE w.work_id = %s"

FAVORITES_SQL = ARTICLE_ROWS + """
JOIN library_display.favorite_reads f ON f.work_id = w.work_id
ORDER BY f.position
LIMIT 5 OFFSET %s
"""

PAPERS_SQL = ARTICLE_ROWS + """
WHERE (%s = '' OR strpos(
          lower(concat_ws(' ', w.title, w.abstract, a.summary)), lower(%s)
      ) > 0)
  AND (%s::text IS NULL OR btrim(w.openalex_topic) = %s)
  AND (%s::text IS NULL OR %s = ANY(a.categories))
  AND (%s::date IS NULL OR w.publication_date >= %s)
  AND (%s::date IS NULL OR w.publication_date <= %s)
  AND (%s::integer IS NULL OR a.value_rating >= %s)
ORDER BY a.value_rating DESC NULLS LAST,
         w.publication_date DESC NULLS LAST, w.work_id
LIMIT %s OFFSET %s
"""

# Match db/sync_status.sql. Previews, skips, and targeted maintenance cannot
# make the last successful collection discovery look more recent.
FRESHNESS_SQL = """
SELECT max(finished_at) AS finished_at
FROM public.sync_runs
WHERE status = %s AND NOT dry_run AND mode = %s AND outcome = %s
  AND finished_at IS NOT NULL
"""


def reader_connection():
    return access.database_connection()


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def cached_select(statement, parameters, connection_identity, assessment_revision=None):
    """Cache successful public results and separate connection configurations."""
    with reader_connection() as conn:
        return conn.execute(statement, parameters).fetchall()


def select_rows(statement, parameters=(), *, assessment_revision=None):
    url = os.environ.get("APP_DATABASE_URL", "")
    if not url:
        raise LibraryUnavailable("The research library is not connected yet.")
    return cached_select(statement, parameters, sha256(url.encode()).hexdigest(), assessment_revision)


def fetch_papers(
    *, search="", topic=None, category=None, start=None, end=None, minimum=None,
    limit=PAGE_SIZE, offset=0,
):
    """Bind every input, including literal keyword searches."""
    parameters = (
        search, search, topic, topic, category, category,
        start, start, end, end, minimum, minimum, limit, offset,
    )
    return select_rows(PAPERS_SQL, parameters)


def freshness_state(finished_at, now):
    """Recalculate age at render time so a cached timestamp cannot freeze warnings."""
    if finished_at is None:
        return "warning", "A successful collection update cannot be confirmed yet."
    if finished_at.tzinfo is None or finished_at > now:
        return "warning", "The update time could not be confirmed. Freshness is unknown."
    age = now - finished_at
    message = (
        f"Last successful collection update  |  {finished_at:%b %d, %Y at %H:%M} UTC"
        f"  |  {age.total_seconds() / 3600:.1f} hours ago."
    )
    if age > FRESHNESS_LIMIT:
        return "warning", "Collection updates are overdue. " + message
    return "success", message


def freshness_banner():
    try:
        finished_at = select_rows(
            FRESHNESS_SQL, ("success", "discovery_only", "completed")
        )[0]["finished_at"]
        level, message = freshness_state(finished_at, datetime.now(timezone.utc))
    except Exception:
        level = "warning"
        message = "Update history is unavailable. Freshness cannot be confirmed."
    if level == "success":
        st.caption(f"Collection updated {finished_at:%b %d, %Y}")
    else:
        st.warning(message)


def markdown_text(value):
    """Display source content literally, including Markdown-like source text."""
    return re.sub(r"([\\\x60*_{}\[\]()#+.!|<>~\-])", r"\\\1", str(value))


def external_url(value):
    """Allow web links without embedded credentials or local targets."""
    if not value or re.search(r"[\s\x00-\x1f\x7f]", value):
        return None
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        if parsed.scheme not in ("https", "http") or not host:
            return None
        if parsed.username or parsed.password or host == "localhost" or host.endswith(".local"):
            return None
        try:
            if not ipaddress.ip_address(host).is_global:
                return None
        except ValueError:
            if "." not in host:
                return None
        return value
    except ValueError:
        return None


def paper_link(paper):
    doi = paper["doi"]
    if doi and doi.lower().startswith("10."):
        doi = "https://doi.org/" + doi
    return external_url(doi) or external_url(paper["source_url"])


def account_controls():
    if not st.user.get("is_logged_in"):
        if st.button("Owner sign in", key="google_login", width="stretch",
                     help="Kara uses Google to access her private notebook. Visitors can browse without signing in."):
            try:
                st.login()
            except StreamlitMissingAuthlibError:
                st.warning("Owner sign-in needs the Streamlit authentication dependency. "
                           "Install the project's requirements in the app's Python environment and restart Streamlit.")
            except Exception:
                st.warning("Google sign-in is unavailable. You can still browse the collection.")
        return
    if not access.owner_signed_in():
        st.warning(access.owner_access_issue())
        if not os.environ.get("NOTEBOOK_GOOGLE_SUB") and st.user.get("sub"):
            with st.expander("Set up owner access"):
                st.caption("Your signed-in Google account ID for the server's owner setting")
                st.text(str(st.user["sub"]))
    if st.button("Sign out", key="google_logout"):
        st.logout()


def note_form(work_id):
    key = f"notebook_entry_{work_id}"
    if key not in st.session_state:
        st.session_state[key] = uuid4().hex
    entry_id = st.session_state[key]
    with st.form(f"notebook_form_{work_id}_{entry_id}"):
        note = st.text_area("Add a note", placeholder="What stood out to you?")
        with st.expander("Add a quote or reference (optional)"):
            passage = st.text_area("Quoted passage", placeholder="Paste the author's exact words.")
            location = st.text_input("Passage location or reference", placeholder="Page, section, or timestamp")
        submitted = st.form_submit_button("Save note", type="primary")
    if submitted:
        retry_key = f"notebook_request_{entry_id}"
        try:
            access.save_note(work_id, st.session_state.get(retry_key, "notebook:" + entry_id),
                             note, passage, location, None)
        except access.EarlierSave as error:
            st.session_state[retry_key] = "notebook:" + uuid4().hex
            st.warning(str(error))
        except LibraryUnavailable as error:
            st.error(str(error))
        else:
            st.session_state.pop(key)
            st.session_state.pop(retry_key, None)
            st.session_state["notebook_saved"] = True
            st.rerun()


def rank_with_feedback(papers, feedback):
    """Stable, explainable keyword matching; explicit saved feedback only."""
    stop = {'about','their','these','those','which','would','could','should','research','study','paper','article'}
    def words(text):
        return set(re.findall(r"[a-z]{4,}",text.lower())) - stop
    weights = {}
    for item in feedback:
        weight = (item.get('value_rating') or 3) - 3
        for word in words((item.get('title') or '')+' '+(item.get('value_reason') or '')+' '+(item.get('notes') or '')):
            weights[word] = weights.get(word,0) + weight
    def score(paper):
        tokens=words(paper['title']+' '+(paper.get('summary') or ''))
        return sum(weights.get(word,0) for word in tokens)
    return sorted(papers,key=score,reverse=True)


def card(p, owner, editing=False, rating=None):
    with st.container(border=True, key=f"paper_{p['id']}"):
        st.subheader(markdown_text(p["title"]))
        st.caption(date.fromisoformat(p["published"]).strftime("%b %d, %Y") if p["published"]
                   else "Publication date unavailable")
        if p["summary"]:
            st.markdown(markdown_text(p["summary"]))
        if p.get("is_retracted"):
            st.warning("The source marks this article as retracted.")
        with st.expander("Details"):
            categories = p["categories"]
            topic = (p["topic"] or "").strip()
            labels = []
            if categories:
                labels.append(markdown_text(", ".join(categories)))
            if topic and all(topic.casefold() != c.strip().casefold() for c in categories):
                labels.append(markdown_text(topic))
            if labels:
                st.markdown(" · ".join(labels))
            authors, journal = p["byline"]
            credits = []
            if authors:
                credits.append("By " + markdown_text(authors))
            if journal:
                credits.append("Published in " + markdown_text(journal))
            if credits:
                st.markdown(" · ".join(credits))
            score = f" · AI estimate {p['score']}/5" if p["score"] is not None else ""
            if owner and rating is not None:
                score += f" · My rating {rating}/5"
            reader = "me" if owner else "Kara"
            st.markdown(f"**Why it might interest {reader}{score}**")
            st.markdown(markdown_text(p["reason"] or "No assessment available."))
            if p["limits"]:
                st.markdown("**Study limits**")
                st.markdown(markdown_text(p["limits"]))
            if p["url"]:
                st.link_button("View article", p["url"], key=f"article_{p['id']}")
            if owner and not editing:
                st.button("My notes", key=f"notes_{p['id']}", on_click=st.session_state.update,
                          args=({"editing": p["id"]},))


def reset_page():
    st.session_state.page = 0


def reset_filters():
    st.session_state.update(category=None, topic=None, minimum=None, search="",
                            start_date=None, end_date=None, date_range="Custom")
    reset_page()


RANGE_DAYS = {"7 days": 7, "30 days": 30, "90 days": 90, "365 days": 365}


def apply_range():
    days = RANGE_DAYS.get(st.session_state.date_range)
    if days:
        end = st.session_state.end_date or datetime.now(timezone.utc).date()
        st.session_state.end_date = end
        st.session_state.start_date = end - timedelta(days=days - 1)
    reset_page()


def edit_start_date():
    st.session_state.date_range = "Custom"
    reset_page()


def edit_end_date():
    if st.session_state.end_date:
        apply_range()
    else:
        edit_start_date()


def explore(papers):
    st.button("Reset filters", on_click=reset_filters)
    query = st.text_input("Search papers", key="search", on_change=reset_page).strip().casefold()
    left, middle, right = st.columns(3)
    left.selectbox("Range", ["Custom", *RANGE_DAYS], key="date_range", on_change=apply_range,
                   help="Count back from the end date, including that day.")
    start = middle.date_input("Start date", value=None, key="start_date", on_change=edit_start_date)
    end = right.date_input("End date", value=None, key="end_date", on_change=edit_end_date)
    if start and end and start > end:
        st.warning("Choose an end date on or after the start date.")
        return []
    base = [p for p in papers if (not query or any(query in p[k].casefold()
            for k in ("title", "abstract", "summary")))
            and (not start or p["published"] >= start.isoformat())
            and (not end or p["published"] and p["published"] <= end.isoformat())]
    fields = {"category": "Main category", "topic": "Topic", "minimum": "Minimum AI interest"}

    def matches(p, skip=None):
        category, topic, minimum = (st.session_state.get(k) for k in fields)
        return ((skip == "category" or not category or category in p["categories"])
                and (skip == "topic" or not topic or topic == p["topic"])
                and (skip == "minimum" or not minimum or (p["score"] or 0) >= minimum))

    # A text/date change may invalidate several previous selections at once.
    if not any(matches(p) for p in base):
        for key in fields:
            st.session_state[key] = None
    category_column, score_column = st.columns(2)
    controls = {"category": category_column, "minimum": score_column, "topic": st.container()}
    for key, column in controls.items():
        label = fields[key]
        candidates = [p for p in base if matches(p, key)]
        if key == "category":
            options = sorted({c for p in candidates for c in p["categories"]})
        elif key == "topic":
            options = sorted({p["topic"] for p in candidates if p["topic"]})
        else:
            options = list(range(1, 1 + max((p["score"] or 0 for p in candidates), default=0)))
        column.selectbox(label, options, index=None, placeholder="Any", key=key, on_change=reset_page)
    return sorted((p for p in base if matches(p)), key=lambda p: p["score"] or 0, reverse=True)


def close_editor():
    previous = st.session_state.pop("editing", None)
    st.session_state.pop(f"notebook_draft_{previous}", None)
    st.session_state.pop("notebook_saved", None)


def navigate():
    close_editor()
    reset_page()


def footer(papers, owner):
    about, policy = st.columns([3, 1])
    with about.expander("About this research library"):
        st.write("AI Research Discovery is Kara Taylor’s student project for BSAD 6153 at Newman University.")
        if papers is not None:
            st.caption(f"{len(papers):,} papers in the public collection")
        st.write("The collection brings together research from OpenAlex and references Kara collected separately. "
                 "AI summaries describe the research, and interest scores estimate its relevance to Kara.")
        st.write("The collection checks for new papers on Mondays and Thursdays at 8:15 a.m. Central. "
                 "An update warning appears after four days.")
        st.markdown("[Learn about OpenAlex](https://openalex.org/)")
        if owner and papers is not None:
            pending = sum(p["score"] is None for p in papers)
            st.caption(f"{pending:,} papers awaiting an AI interest score.")
    policy.markdown("[Privacy policy](?page=privacy)")


RECENT = "Recent Publications"
FAVORITES = "Kara’s favorite reads"
STATUSES = {"abstract_only": "Abstract Only", "partial": "Started", "complete": "Finished"}
COLLECTION_SQL = ARTICLE_ROWS + """
ORDER BY w.publication_date DESC NULLS LAST, w.work_id
"""
AUTHORS_SQL = PUBLIC_LIBRARY + """
SELECT au.work_id, au.author_name, au.author_order
FROM public.authorships au JOIN public_works w ON w.work_id=au.work_id
WHERE au.author_order <= 4 ORDER BY au.work_id, au.author_order
"""


def article(row, names=()):
    summary = (row.get("summary") or "").replace(
        "Assessment is limited to the supplied abstract; full text was not reviewed.", "")
    summary, _, limits = summary.partition("\nQualifications:")
    authors = ", ".join(names[:3]) + (" et al." if len(names) > 3 else "")
    published = row.get("publication_date")
    return dict(id=row["work_id"], title=row["title"], published=published.isoformat() if published else "",
                abstract=row.get("abstract") or "", summary=summary.strip(), limits=limits.strip(),
                score=row.get("value_rating"), reason=row.get("relevance_reason") or row.get("value_reason"),
                categories=row.get("categories") or [], topic=row.get("openalex_topic"),
                byline=(authors, row.get("publication_name")), url=paper_link(row),
                is_retracted=row.get("is_retracted"))


def assessment_revision():
    # New assessments are appended. Read the visible high-water mark outside the data cache.
    with reader_connection() as conn:
        return conn.execute("""SELECT max(assessment_id) AS revision FROM public.work_assessments
                               WHERE assessed_by = 'ai'""").fetchone()["revision"]


def collection():
    revision = assessment_revision()
    names = {}
    for row in select_rows(AUTHORS_SQL, assessment_revision=revision):
        names.setdefault(row["work_id"], []).append(row["author_name"])
    return [article(row, names.get(row["work_id"], ()))
            for row in select_rows(COLLECTION_SQL, assessment_revision=revision)]


def notebook_index(assessments, notes):
    readings = {row["work_id"]: dict(row) for row in assessments}
    for note in notes:
        if note["deleted_at"] or note["work_id"] is None:
            continue
        item = readings.setdefault(note["work_id"], {
            "work_id": note["work_id"], "title": note["title"], "doi": note["doi"],
            "source_url": note["source_url"], "last_updated_at": None})
        item.setdefault("entries", []).append(note)
    for item in readings.values():
        entries = item.get("entries", [])
        updated = item["last_updated_at"]
        progress = next((n for n in entries if n["reading_status"]), None)
        if progress and (not updated or progress["noted_at"] > updated):
            item["reading_status"] = progress["reading_status"]
        changes = [n["last_updated_at"] for n in entries]
        if updated:
            changes.append(updated)
        item["activity"] = max(changes)
    return readings


def reading_list(readings, by_id):
    st.caption("Papers you’ve saved, rated, starred, or taken notes on.")
    status_col, rating_col = st.columns([2, 1])
    st.session_state.setdefault("notebook_status_filter", "Started")
    group = status_col.radio("Show", [*STATUSES.values(), "All my reading"], index=None,
                             horizontal=True, key="notebook_status_filter", on_change=reset_page)
    ratings = rating_col.multiselect("My rating", ["5/5", "4/5", "3/5", "2/5", "1/5", "Unrated"],
                                     placeholder="Any rating", key="notebook_rating_filter", on_change=reset_page)
    query = st.text_input("Search titles, notes, and quotes", key="notebook_search", on_change=reset_page).strip().casefold()
    papers = []
    for item in sorted(readings.values(), key=lambda r: r["activity"], reverse=True):
        if group != "All my reading" and STATUSES.get(item.get("reading_status")) != group:
            continue
        rating = item.get("value_rating")
        if ratings and (f"{rating}/5" if rating else "Unrated") not in ratings:
            continue
        texts = [item["title"]] + [n[k] or "" for n in item.get("entries", []) for k in ("notes", "quoted_passage")]
        if query and not any(query in t.casefold() for t in texts):
            continue
        papers.append(owner_paper(item, by_id))
    return papers


def owner_paper(item, by_id):
    if item["work_id"] in by_id:
        return by_id[item["work_id"]]
    # Private historical entries may no longer belong to the curated public collection.
    return article({k: item[k] for k in ("work_id", "title", "doi", "source_url")})


def editor(p, current):
    st.button("Back to results", on_click=close_editor)
    card(p, True, editing=True, rating=current.get("value_rating"))
    st.header("My notes")
    if st.session_state.pop("notebook_saved", False):
        st.success("Saved.")
    draft_key = f"notebook_draft_{p['id']}"
    token, expected = st.session_state.setdefault(draft_key, (uuid4().hex, current.get("last_updated_at")))
    status = current.get("reading_status")
    with st.form(f"notebook_form_{p['id']}_{token}"):
        note = st.text_area("New note")
        quote = st.text_area("Quoted passage")
        location = st.text_input("Page, section, or reference")
        selected = st.pills("Reading status", list(STATUSES), format_func=STATUSES.get,
                            default=status if status in STATUSES else None)
        rating = st.pills("My interest rating", range(1, 6), default=current.get("value_rating"),
                          format_func=lambda n: f"{n}/5")
        reason = st.text_area("Why this interests me", value=current.get("value_reason") or "")
        favorite = st.checkbox("Include in Kara’s favorite reads", value=bool(current.get("is_favorite")))
        submitted = st.form_submit_button("Save", type="primary")
    if submitted:
        try:
            access.save_reading(p["id"], "notebook:" + st.session_state.get("notebook_retry_" + token, token), note, quote, location, rating,
                                reason, favorite, selected, expected)
        except access.EarlierSave as error:
            st.warning(str(error))
            # Rotate just the request key on the next submit; retain the form draft.
            st.session_state["notebook_retry_" + token] = uuid4().hex
        except LibraryUnavailable as error:
            st.error(str(error))
        else:
            del st.session_state[draft_key]
            st.session_state.pop("notebook_retry_" + token, None)
            st.session_state.notebook_saved = True
            st.rerun()
    for entry in current.get("entries", []):
        owner_workspace.show_note(entry)
    with st.expander("Related articles"):
        related = access.connections(p["id"])
        if not related:
            st.caption("No saved connections yet.")
        for item in related:
            st.write(item["title"])
            st.text(item["explanation"])
            st.button("My notes", key=f"related_{item['work_id']}_{item['connection_type']}",
                      on_click=st.session_state.update, args=({"editing": item["work_id"],
                      "notebook_related": item},))


def render_results(owner, view, papers):
    by_id = {p["id"]: p for p in papers}
    readings, notes, assessments = {}, [], []
    editing = st.session_state.get("editing") if owner else None
    if owner:
        assessments = access.read_assessments()
        notes = access.read_notes(editing) if editing or view == "My reading" else []
        readings = notebook_index(assessments, notes)
    if editing:
        current = readings.get(editing, {})
        paper = by_id.get(editing)
        if not paper:
            row = current or st.session_state.get("notebook_related")
            if row and row["work_id"] == editing:
                paper = owner_paper(row, by_id)
        if paper:
            editor(paper, current)
            return
        st.session_state.pop("editing", None)
    st.header(view)
    if view == RECENT:
        today = datetime.now(timezone.utc).date()
        start = (today - timedelta(days=89)).isoformat()
        papers = [p for p in papers if start <= p["published"] <= today.isoformat()]
        description = "papers published in the last 90 days, newest first"
    elif view == "Explore":
        papers = explore(papers)
        description = "matching papers"
    elif view == FAVORITES:
        with reader_connection() as conn:
            ids = conn.execute("SELECT work_id FROM library_display.favorite_reads ORDER BY position").fetchall()
        papers = [by_id[r["work_id"]] for r in ids if r["work_id"] in by_id]
        description = "favorite reads"
    else:
        papers = reading_list(readings, by_id)
        description = "papers"
    if papers:
        size = 10 if view == "Explore" else 5
        page = min(st.session_state.get("page", 0), (len(papers)-1)//size)
        start = page * size
        st.caption(f"Showing {start+1}–{min(start+size,len(papers))} of {len(papers):,} {description}")
        for p in papers[start:start+size]:
            card(p, owner, rating=readings.get(p["id"], {}).get("value_rating"))
        if len(papers) > size:
            prev, nxt = st.columns(2)
            prev.button("Previous", disabled=page == 0, on_click=st.session_state.update, args=({"page": page-1},))
            nxt.button("Next", disabled=start+size >= len(papers), on_click=st.session_state.update, args=({"page": page+1},))
    else:
        st.info("No papers published in the last 90 days." if view == RECENT else "No matching papers.")
    if view == "My reading":
        owner_workspace.notebook_tools(notes, assessments, note_form)


def main():
    load_dotenv(ROOT / "app" / ".env", override=False)
    # Root settings also contain pipeline credentials. Import only the chat settings.
    local = dotenv_values(ROOT / ".env", interpolate=False)
    for key in ("APP_PASSWORD", "OPENAI_API_KEY"):
        if local.get(key):
            os.environ.setdefault(key, local[key])
    st.set_page_config(page_title="AI Research Discovery", page_icon=":books:", layout="centered")
    owner = access.owner_signed_in()
    heading, account = st.columns([2.5, 1], vertical_alignment="center")
    heading.html("""
        <style>
          :is(.st-key-google_login, .st-key-instructor_signin) button {
            width: 100%;
            min-height: 2.5rem;
            justify-content: center;
            border: 1px solid #b9c3bb;
            border-radius: .5rem;
            background: #fff;
            color: #233d34;
          }
          :is(.st-key-google_login, .st-key-instructor_signin) button:hover {
            background: #eef3ed;
            border-color: #53725e;
          }
          .st-key-chat_launcher {
            position: fixed;
            right: max(1rem, env(safe-area-inset-right));
            bottom: max(1rem, env(safe-area-inset-bottom));
            width: fit-content;
            z-index: 99;
          }
          .st-key-chat_launcher button {
            border-radius: 2rem;
            box-shadow: 0 3px 12px #233d3433;
          }
          [data-testid="stMainBlockContainer"]:has(.st-key-chat_launcher) {
            padding-bottom: 5rem;
          }
          .st-key-topic input[role="combobox"],
          body:has(.st-key-topic [aria-expanded="true"]) [data-testid="stSelectboxVirtualDropdown"] [role="option"] * {
            font-size: 0.875rem;
          }
          [data-testid="stAppViewContainer"], [data-testid="stMain"] {
            background: #faf8f2;
          }
          [class*="st-key-paper_"], [data-testid="stForm"] {
            background: white; border-color: #deded3; color: #26352e;
          }
          [class*="st-key-paper_"] h3 {
            font-family: Georgia, serif; font-weight: 600; line-height: 1.3;
            color: #233d34;
          }
          [class*="st-key-paper_"] a { color: #245449; }
          [data-testid="stForm"] button[data-testid="stBaseButton-pillsActive"],
          [data-testid="stForm"] button[aria-pressed="true"] {
            color: #245449; background-color: #e6efe8; border-color: #245449;
          }
          :is(.st-key-library_view, .st-key-public_view) [role="radiogroup"] {
            gap: .25rem 1.15rem; flex-wrap: wrap; border-bottom: 1px solid #d6dbd1;
          }
          :is(.st-key-library_view, .st-key-public_view) label[data-baseweb="radio"] {
            margin: 0; padding: .4rem .1rem; border-bottom: 3px solid transparent;
          }
          :is(.st-key-library_view, .st-key-public_view) label[data-baseweb="radio"] > div:first-child { display: none; }
          :is(.st-key-library_view, .st-key-public_view) label:has(input:checked) {
            color: #245449; border-bottom-color: #245449;
          }
          :is(.st-key-library_view, .st-key-public_view) label:has(input:focus-visible) {
            outline: 2px solid #245449; outline-offset: 2px;
          }
          .research-intro { color: #40554a; margin: 0; }
          h1.research-title {
            display: flex; align-items: center; gap: .35em;
            font: 600 clamp(1.8rem, 5vw, 2.8rem)/1.12 Georgia, serif;
            letter-spacing: -.035em;
          }
          .research-book { display: inline-flex; flex: none; margin-inline: .04em; }
          .research-book span {
            display: grid; place-items: center; box-sizing: border-box;
            width: .88em; height: 1.13em; padding-bottom: .08em;
            color: #245449; background: #fff9e9; border: 2px solid #245449;
            box-shadow: 0 3px 0 #245449; font-weight: 700;
          }
          .research-book span:first-child {
            border-radius: .08em .25em 0 .08em; transform: skewY(8deg);
          }
          .research-book span:last-child {
            border-radius: .25em .08em .08em 0; transform: skewY(-8deg);
          }
        </style>
        <h1 class="research-title" aria-label="AI Research Discovery">
          <span class="research-book" aria-hidden="true"><span>A</span><span>I</span></span>
          <span>Research Discovery</span>
        </h1>
        <p class="research-intro">I collect research on how AI changes the way we learn, work, and make decisions. — Kara Taylor</p>
    """)
    if st.query_params.get("page") == "privacy":
        st.markdown((ROOT / "app" / "privacy.md").read_text(encoding="utf-8"))
        st.markdown("[Back to research library](./)")
        return
    with account:
        account_controls()
        if not owner:
            chatbot.instructor_controls()
    freshness_banner()
    if not owner:
        for key in list(st.session_state):
            if key.startswith(("notebook_","article_","article-select-")) or key in ("editing", "library_view"):
                del st.session_state[key]
    # Keep filter widgets when the owner opens a paper and then returns to results.
    for key in ("category", "topic", "minimum", "search", "start_date", "end_date", "date_range",
                "notebook_search", "notebook_status_filter", "notebook_rating_filter"):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]
    views = [RECENT, "Explore", FAVORITES] + (["My reading", "AI Assessment Agent"] if owner else [])
    view = st.radio("Browse research", views, horizontal=True, on_change=navigate,
                    key="library_view" if owner else "public_view", label_visibility="collapsed",
                    format_func=lambda name: f"☆ {name}" if name == FAVORITES else name)
    papers = None
    try:
        if owner and view == "AI Assessment Agent":
            if __package__:
                from .agent_workspace import workspace
            else:
                from agent_workspace import workspace
            workspace()
        else:
            papers = collection()
            render_results(owner, view, papers)
    except LibraryUnavailable as error:
        st.error(str(error))
    except Exception:
        st.error("This research view could not be loaded. Please try again.")
    footer(papers, owner)
    if owner or chatbot.instructor_signed_in():
        with st.container(key="chat_launcher"):
            with st.popover("Chatbot", icon=":material/chat_bubble:", key="research_chat"):
                chatbot.show_chat()
    else:
        st.session_state.pop("chat_exchange", None)


if __name__ == "__main__":
    main()
