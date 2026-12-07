"""Owner-only manual discovery, assessment and review controls."""
from html import escape
from hashlib import sha256
import os
import subprocess
import sys
import logging
import json
from pathlib import Path
import psycopg

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ingest.source_evidence import usable

import streamlit as st
if __package__:
    from .article_links import external_url, paper_link
    from . import assessment_agent as agent, library_access as access, article_intake
else:
    from article_links import external_url, paper_link
    import assessment_agent as agent
    import library_access as access
    import article_intake


def review_title(item):
    title = escape(item["title"] or "Untitled article")
    url = paper_link(item) or external_url(item.get("pdf_url")) or external_url(item.get("openalex_id"))
    if url:
        title = f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{title}</a>'
    return f"<strong class='review-title'>{title}</strong>"


def require_owner():
    if not access.owner_signed_in():
        raise PermissionError("Owner sign-in required.")


def sync_openalex():
    require_owner()
    url = os.getenv("MANUAL_SYNC_DATABASE_URL")
    if not url:
        raise RuntimeError("Configure MANUAL_SYNC_DATABASE_URL for manual discovery.")
    # Keep pipeline access out of the model tool registry. Invoke the existing CLI.
    result = subprocess.run([sys.executable, "-m", "ingest.sync", "--extra-discovery"],
        cwd=agent.ROOT, env={**os.environ,"DATABASE_URL":url}, capture_output=True, text=True)
    return json.loads(result.stdout.splitlines()[-1])


def review(pid, decision, note):
    require_owner()
    if decision not in ("accepted","rejected"):
        raise ValueError("Unsupported review decision")
    with agent.connection("app_reader") as db:
        return db.execute("""UPDATE public.agent_proposals SET status=%s,reviewed_at=now(),reviewer_note=%s
            WHERE proposal_id=%s AND status='pending' RETURNING status""",(decision,note.strip() or None,pid)).fetchone()


def set_reading_bookmark(work_id, saved):
    require_owner()
    access.set_bookmark(work_id, saved)
    if saved:
        st.session_state["notebook_status_filter"] = "Want to read"
    st.session_state["agent_review_notice"] = (
        "Saved to My reading under Want to read." if saved else "Bookmark removed."
    )


def add_form():
    mode = st.radio("Article source", ["Paste a link","Upload a PDF"], horizontal=True)
    link = st.text_input("Article link") if mode=="Paste a link" else ""
    upload = st.file_uploader("Article PDF",type="pdf") if mode=="Upload a PDF" else None
    identity = (mode,link,getattr(upload,"file_id",None))
    if identity != st.session_state.get("article_input"):
        st.session_state.pop("article_preview",None)
        st.session_state["article_input"] = identity
    if st.button("Preview article",disabled=not (link or upload)):
        try:
            item = article_intake.preview(link,upload)
            st.session_state["article_preview"] = item
            st.session_state["article_title"] = item["title"]
            st.session_state["article_doi"] = item.get("doi") or ""
            st.session_state["article_openalex"] = item.get("openalex") or ""
        except Exception:
            st.session_state.pop("article_preview",None)
            st.warning("Could not retrieve a readable passage. Nothing was added.")
    item = st.session_state.get("article_preview")
    if item:
        title = st.text_input("Title",key="article_title")
        st.text_area("Source text preview",item["excerpt"],disabled=True)
        doi = st.text_input("DOI (if known)",key="article_doi")
        oa = st.text_input("OpenAlex work URL (if known)",key="article_openalex")
        if st.button("Add to assessment queue"):
            try:
                article_intake.add(item,title,doi,oa)
                st.session_state.pop("article_preview")
                st.session_state["agent_review_notice"] = "Article added to the assessment queue."
                st.rerun()
            except ValueError as error:
                st.warning(str(error))


def clear_rejection():
    st.session_state.pop("pending_rejection", None)


@st.dialog("Reject this assessment?", on_dismiss=clear_rejection)
def confirm_rejection(pid, title, note):
    require_owner()
    st.text(title)
    st.write("Rejecting this assessment will return the article to **Articles Pending Assessment**. "
             "You can assess it again when you next select **Start AI Assessment**.")
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", key="cancel_rejection"):
        clear_rejection()
        st.rerun()
    if confirm.button("Confirm rejection", key="confirm_rejection"):
        result = review(pid, "rejected", note)
        clear_rejection()
        st.session_state["agent_review_notice"] = (
            "Assessment rejected. Article returned to Articles Pending Assessment."
            if result else "This assessment was already reviewed.")
        st.rerun()


@st.dialog("Permanently remove selected articles?")
def confirm_removal(rows):
    removal_controls(rows)


@st.dialog("Article failed the AI relevance check", dismissible=False)
def relevance_decision(row):
    removal_controls([row], relevance_failure=True)


def removal_controls(rows, relevance_failure=False):
    require_owner()
    for row in rows:
        st.text(row["title"])
    if relevance_failure:
        st.write("The assessment stopped because the stored source showed no identifiable AI connection. "
                 "No assessment was saved for approval. Keep this article in the assessment queue or permanently remove it?")
    st.write("Removal permanently deletes the listed articles and any attached notes, connections, and rejected assessments from your database. This cannot be undone.")
    if any(row["openalex_id"] or row["doi"] for row in rows):
        st.write("Future OpenAlex syncs will skip articles with a matching DOI or OpenAlex ID.")
    cancel, remove = st.columns(2)
    if cancel.button("Keep article" if relevance_failure else "Cancel"):
        if relevance_failure:
            st.session_state["relevance_decisions"].remove(rows[0]["work_id"])
            st.session_state["agent_review_notice"] = f"Kept “{rows[0]['title']}” in Articles Pending Assessment."
        st.rerun()
    if remove.button("Permanently remove", key="confirm_removal"):
        try:
            article_intake.remove_pending([(row["work_id"], row["title"]) for row in rows])
        except ValueError as error:
            st.warning(str(error))
            return
        except psycopg.Error as error:
            code = error.sqlstate or type(error).__name__
            logging.error("Article removal failed (%s)", code)
            st.error(f"Removal failed ({code}). Check the removal database connection and its permissions.")
            return
        if relevance_failure:
            st.session_state["relevance_decisions"].remove(rows[0]["work_id"])
        st.session_state["agent_review_notice"] = f"Removed “{rows[0]['title']}”." if len(rows) == 1 else f"Removed {len(rows)} articles."
        st.rerun()


def show_trace(run):
    steps = run["steps"]
    titles = {}
    for event in steps:
        if event.get("action") == "load source":
            titles[event["work_id"]] = (event.get("article") or {}).get("title") or f"Article {event['work_id']}"
    saved = sum(bool((e.get("result") or {}).get("proposal_id")) for e in steps
                if e.get("action") == "save_proposal")
    st.write(f"**{saved} {'assessment' if saved == 1 else 'assessments'} saved for approval**")
    st.caption(f"AI cost ${run['cost_usd']:.4f}")
    st.markdown("**What happened, in order**")
    for index, event in enumerate(steps, 1):
        action = event.get("action")
        title = titles.get(event.get("work_id"))
        if action == "get_data_freshness":
            result = event.get("result")
            sync = result[0] if isinstance(result, list) and result else {}
            added = sync.get("records_inserted")
            description = (f"Called get_data_freshness. The last successful OpenAlex sync added {added} articles."
                           if added is not None else "Called get_data_freshness. No successful sync was reported.")
        elif action == "select works":
            description = f"Selected {event.get('eligible', 0)} eligible articles from the library."
        elif action == "load source":
            description = f"Read stored source material and Kara’s questions for {title}."
        elif action == "model request":
            description = f"Asked the AI to assess {title} using that material."
        elif action == "model result":
            calls = event.get("calls") or []
            names = ", ".join(call.get("name", "unknown tool") for call in calls)
            description = (f"The AI requested {names} for {title}." if calls else
                           f"The AI deferred {title}: {event.get('text') or 'no explanation recorded'}.")
        elif action == "save_proposal":
            result = event.get("result") or {}
            description = (f"Called save_proposal. An assessment for {title} was saved for your approval."
                           if result.get("proposal_id") else
                           f"Called save_proposal. No assessment was saved for {title}: "
                           f"{result.get('skipped') or 'reason unavailable'}.")
        elif action in ("deferred", "skipped"):
            detail = f" {event['detail']}." if event.get("detail") else ""
            description = f"{title} was {action}: {event.get('reason') or 'reason unavailable'}.{detail}"
        elif action == "finish":
            endings = {"step limit": "The step limit was reached. Remaining articles stay eligible for another run.",
                       "time limit": "The time limit was reached.", "monthly budget": "The monthly spending limit was reached.",
                       "run cost limit": "The batch spending limit was reached.",
                       "eligible batch processed": "All selected articles were processed."}
            description = endings.get(event.get("reason"), f"The batch ended: {event.get('reason') or run['status']}.")
        else:
            description = f"Recorded {action or 'an event'}."
        with st.expander(f"{index}. {description}"):
            if action == "load source":
                st.write("The stored article text and research questions sent to the AI are below.")
            elif action == "model result":
                st.write("The AI response and any proposed tool arguments are below.")
            elif action == "save_proposal":
                st.write("The server's save result is below.")
            st.json(event, expanded=1)

    fingerprint = sha256(json.dumps(steps, sort_keys=True).encode()).hexdigest()
    review_file = agent.ROOT / "docs" / "trace_reviews" / f"{fingerprint}.md"
    if review_file.is_file():
        st.markdown("**Review of this batch**")
        st.markdown(review_file.read_text(encoding="utf-8"))



def workspace():
    require_owner()
    st.html("""<style>
      [data-testid="stMainBlockContainer"]:has(.st-key-assessment_review) {
        max-width: 68rem; padding-top: 3.6rem; padding-bottom: 1.5rem;
      }
      [data-testid="stMainBlockContainer"]:has(.st-key-assessment_review) > div,
      .st-key-assessment_review [data-testid="stVerticalBlock"],
      .st-key-assessment_review, .st-key-assessment_list { gap: .6rem; }
      .st-key-assessment_review {margin-top:1rem;}
      .st-key-assessment_review :is(h2,h3) { margin: 0; padding: .2rem 0 .5rem; }
      .st-key-assessment_review h2 { font-size: 1.55rem; }
      .review-metrics { display: grid; grid-template-columns: repeat(4,1fr); margin:0;
        padding: .4rem 0; border-block: 1px solid #ccc; }
      .review-metrics dt {font-size:.85rem;} .review-metrics dd {margin:0;font-size:1.35rem;font-weight:600;}
      .review-metrics.queue-counts {grid-template-columns:repeat(2,1fr);}
      .st-key-assessment_choices [data-testid="stHorizontalBlock"] {
        display:grid;grid-template-columns:max-content minmax(0,1fr);align-items:start;
      }
      .st-key-assessment_choices .review-title {overflow-wrap:anywhere;}
      .st-key-assessment_choices [data-testid="stCheckbox"] {margin:0;}
      .st-key-assessment_choices [data-testid="stCheckbox"] label {padding-block:.12rem;}
      .st-key-assessment_choices a:any-link {color:inherit;text-decoration:none;}
      .st-key-assessment_choices a:hover, .st-key-assessment_choices a:focus-visible {text-decoration:underline;}
      .review-title a:any-link {color:inherit;text-decoration:none;}
      .review-title a:hover, .review-title a:focus-visible {text-decoration:underline;}
      .st-key-start_assessment button, .st-key-approve_all button {background:#23673f;color:white;border-color:#23673f;}
      .st-key-remove_article button,.st-key-confirm_removal button,.st-key-confirm_rejection button {color:#922727;border-color:#b54c4c;}
      .batch-summary {font-size:.91rem;padding:.2rem 0;}
      .review-line {display:flex;gap:.75rem;align-items:baseline;justify-content:space-between;}
      .review-line strong {overflow-wrap:anywhere;} .review-line span {white-space:nowrap;}
      .st-key-assessment_review [class*="st-key-assessment_row_"] {padding:.7rem 1rem;}
      .assessment-meta {display:flex; flex-wrap:wrap; gap:.25rem 1.5rem; font-size:.9rem;}
      .assessment-meta span {white-space:nowrap;}
      .st-key-assessment_review [class*="st-key-assessment_row_"] button,
      .st-key-assessment_review details summary {min-height:1.8rem;padding-block:.15rem;}
      .st-key-assessment_review details summary {font-size:.85rem;}
      .st-key-assessment_review [class*="st-key-accepted-"] button {
        color:#17603a;border-color:#398058;background:#f2faf5;}
      .st-key-assessment_review [class*="st-key-rejected-"] button {
        color:#922727;border-color:#b54c4c;background:#fff5f5;}
      @media(min-width:720px) {
        .st-key-assessment_list {max-height:clamp(8rem,calc(100dvh - 31rem),36rem);
          overflow-y:auto;overscroll-behavior:contain;scrollbar-gutter:stable;}
      }
      @media(max-width:719px) {
        .review-metrics {grid-template-columns:repeat(2,1fr);gap:.25rem;}
      }
    </style>""")
    notice = st.session_state.pop("agent_review_notice", None)
    if notice:
        st.success(notice)
    outcome = st.session_state.pop("assessment_outcome", None)
    if outcome:
        saved, total = outcome
        message = f"{saved} of {total} selected articles had an assessment saved for approval."
        if saved == total:
            st.success(message)
        else:
            st.warning(message + " See Tool traces for the result of each article.")
    try:
        with agent.connection("app_reader") as db:
            pending = db.execute("""SELECT p.*, w.title, w.doi, w.source_url, w.pdf_url, w.openalex_id,
                EXISTS (SELECT FROM public.reading_notes n WHERE n.work_id=p.work_id
                    AND n.import_key='notebook:want-to-read:' || p.work_id AND n.deleted_at IS NULL) AS want_to_read
                FROM public.agent_proposals p JOIN public.works w USING(work_id)
                WHERE p.status='pending' ORDER BY p.created_at,p.proposal_id""").fetchall()
            rows = db.execute("""SELECT work_id,title,doi,source_url,pdf_url,openalex_id,left(abstract,6000) AS abstract,
                left(raw->>'excerpt',6000) AS excerpt,left(raw->>'full_text',6000) AS full_text
                FROM public.works w WHERE ai_scope IS DISTINCT FROM 'excluded'
                AND NOT EXISTS (SELECT FROM public.agent_proposals p WHERE p.work_id=w.work_id AND p.status <> 'rejected')
                AND NOT EXISTS (SELECT FROM public.work_assessments a WHERE a.work_id=w.work_id)
                ORDER BY first_seen_at,work_id""").fetchall()
    except (psycopg.Error, RuntimeError):
        st.error("The library is unavailable.")
        st.button("Retry")
        return
    ready = [r for r in rows if any(usable(r[k]) for k in ("abstract","excerpt","full_text"))]
    decisions = st.session_state.get("relevance_decisions", [])
    remaining = [row for row in ready if row["work_id"] in decisions]
    if remaining:
        relevance_decision(remaining[0])
    st.subheader("Summary")
    st.caption("An AI agent categorizes and summarizes each article, rates its value for Kara’s interests "
               "from 1 to 5, and explains the rating. It estimates reading time when possible. "
               "Once approved, the assessment leaves this queue and the article is added to your library.")
    st.html(f"<dl class='review-metrics queue-counts'><div><dt>Articles Pending Assessment</dt><dd>{len(ready)}</dd></div>"
            f"<div><dt>AI Assessments Pending Approval</dt><dd>{len(pending)}</dd></div></dl>")
    st.subheader("Articles Pending Assessment")
    if ready:
        st.caption("Select up to 5 articles for one AI assessment run.")
        selected_ids = []
        retained = 0
        for index, row in enumerate(ready):
            key = f"assess_work_{row['work_id']}"
            if st.session_state.get(key, index < 5):
                retained += 1
                if retained > 5:
                    st.session_state[key] = False
        selected_count = sum(bool(st.session_state.get(f"assess_work_{row['work_id']}", index < 5))
                             for index, row in enumerate(ready))
        with st.container(key="assessment_choices"):
            for index, row in enumerate(ready):
                key = f"assess_work_{row['work_id']}"
                was_selected = bool(st.session_state.get(key, index < 5))
                with st.container(horizontal=True, vertical_alignment="top", gap="small"):
                    selected = st.checkbox(f"Select {row['title']}", value=index < 5,
                                           key=key, label_visibility="collapsed",
                                           disabled=selected_count >= 5 and not was_selected)
                    st.html(review_title(row))
                selected_count += selected - was_selected
                if selected:
                    selected_ids.append(row["work_id"])
        left, right = st.columns(2)
        with right.container(horizontal=True, horizontal_alignment="right"):
            if st.button(f"Remove Article ({len(selected_ids)} selected)", key="remove_article",
                         disabled=not selected_ids):
                confirm_removal([row for row in ready if row["work_id"] in selected_ids])
        if left.button(f"Start AI Assessment ({len(selected_ids)} selected)", key="start_assessment",
                       disabled=not selected_ids):
            require_owner()
            events = []
            try:
                with st.spinner("Assessing articles…"):
                    st.session_state["article_review_run"] = agent.run(progress=events.append, selected_ids=selected_ids)
            except agent.DatabaseConfigurationError as error:
                st.error(f"AI assessment could not start. {error}")
            else:
                saved = sum(1 for event in events if event["action"] == "save_proposal"
                            and event["result"].get("proposal_id"))
                st.session_state["assessment_outcome"] = saved, len(selected_ids)
                st.session_state["relevance_decisions"] = [
                    event["work_id"] for event in events if event.get("reason_code") == "no_ai_relevance"
                ]
                st.rerun()
    else:
        st.write("No articles pending assessment.")
    with st.container(key="assessment_review"):
        st.subheader("AI Assessments Pending Approval")
        st.caption("Review each AI assessment, bookmark articles you want to read, then approve or reject.")
        if pending:
            with st.container(key="assessment_list"):
                for item in pending:
                    assessment_card(item)
            if len(pending) > 1:
                st.button("Approve all pending assessments", key="approve_all", on_click=accept_displayed,
                          args=(tuple(p["proposal_id"] for p in pending),),
                          help="Approve every displayed assessment without review notes. To save a note, approve that article individually.")
        else:
            st.caption("No assessments awaiting approval.")
    with st.expander("Add more Articles", expanded=False):
        sync_tab, upload_tab = st.tabs(["OpenAlex Sync", "Manual Upload"])
        with sync_tab:
            if st.button("Retrieve articles from OpenAlex",
                         help="Start an extra sync now to retrieve up to 5 additional articles from OpenAlex."):
                with st.spinner("Checking OpenAlex for eligible articles…"):
                    result = sync_openalex()
                st.session_state["agent_review_notice"] = (
                    f"Discovery {result.get('run_status',result.get('status'))} · "
                    f"{result.get('committed_records_inserted',0)} added · "
                    f"{result.get('skipped_no_text',0)} skipped without readable text · "
                    f"{result.get('source_lookup_limit',0)} skipped at retrieval limit")
                st.rerun()
        with upload_tab:
            add_form()
    with st.expander("Tool traces", expanded=False):
        with agent.connection("app_reader") as db:
            batches = {r["run_id"]: r["started_at"] for r in db.execute(
                "SELECT run_id, started_at FROM public.agent_runs ORDER BY run_id DESC")}
            if batches:
                rid = st.selectbox("Assessment batch", list(batches), format_func=lambda key:
                                   f"{batches[key]:%b %d, %Y at %I:%M %p %Z} · Batch {key}")
                run = db.execute("SELECT steps,cost_usd,status FROM public.agent_runs WHERE run_id=%s",(rid,)).fetchone()
                show_trace(run)
            else:
                st.caption("No assessments have run yet.")


def accept_displayed(ids):
    """Approve the displayed pending rows atomically."""
    require_owner()
    updated = 0
    with agent.connection("app_reader") as db, db.transaction():
        for pid in sorted(ids):
            updated += db.execute("""UPDATE public.agent_proposals
                SET status='accepted', reviewed_at=now()
                WHERE proposal_id=%s AND status='pending'""", (pid,)).rowcount
    if updated:
        st.cache_data.clear()
        subject = "1 article assessment was" if updated == 1 else f"{updated} article assessments were"
        message = f"{subject} added to your library."
    else:
        message = "Already reviewed. No new assessments were added to your library."
    st.session_state["agent_review_notice"] = message


def assessment_card(item):
    pid = item["proposal_id"]
    content = item["content"]
    status = item["status"]
    with st.container(key=f"assessment_row_{pid}", border=True):
        details, actions = st.columns([3, 1.5], gap="small", vertical_alignment="top")
        with details:
            st.html(review_title(item))
            st.html(f"<div class='assessment-meta'><span>Category: {escape(content.get('category') or 'Uncategorized')}</span>"
                    f"<span>Value: {escape(str(content.get('value_rating','?')))}/5</span></div>")
        with actions.container(horizontal=True, horizontal_alignment="right"):
            bookmark = st.button(" ", icon=(":material/bookmark:" if item["want_to_read"]
                                           else ":material/bookmark_add:"),
                                 key=f"want_to_read_{pid}",
                                 help=("Remove bookmark from Want to read" if item["want_to_read"]
                                       else "Save to My reading · Want to read"))
            if bookmark:
                try:
                    set_reading_bookmark(item["work_id"], not item["want_to_read"])
                except access.LibraryUnavailable as error:
                    st.warning(str(error))
                else:
                    st.rerun()
        with details.expander("AI summary and rating reason", expanded=False):
            st.markdown("**AI summary**")
            st.text(content.get("summary") or "Unavailable")
            st.markdown("**Reason for rating**")
            st.text(content.get("value_reason") or "Unavailable")
            minutes = content.get("estimated_reading_minutes")
            st.caption(f"Estimated reading time · {minutes} min" if minutes else "Estimated reading time unavailable")
            evidence = item.get("evidence") or {}
            st.markdown("**Supporting passage**")
            st.text(evidence.get("passage") or "No passage recorded for this proposal.")
            source = external_url(evidence.get("source_url"))
            if source:
                st.link_button("Open evidence source", source)
        if status == "pending":
            with details.expander("Add a review note (optional)", expanded=False):
                note = st.text_area("Review note", key=f"review_note_{pid}")
            with actions.container(horizontal=True, horizontal_alignment="right", gap="small"):
                accept = st.button("Approve", key=f"accepted-{pid}",
                                   help="Add this AI assessment to your library.")
                reject = st.button("Reject", key=f"rejected-{pid}",
                                   help="Return this article to the queue for a fresh AI assessment.")
            if reject:
                st.session_state["pending_rejection"] = pid
            if st.session_state.get("pending_rejection") == pid:
                confirm_rejection(pid, item["title"], note)
            if accept:
                result = review(pid, "accepted", note)
                if result:
                    st.cache_data.clear()
                st.session_state["agent_review_notice"] = (
                    "Assessment added to your library." if result else "This assessment was already reviewed."
                )
                st.rerun()
