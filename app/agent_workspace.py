"""Owner-only manual discovery, assessment and review controls."""
import os
import subprocess
import sys
import json
import psycopg
from ingest.source_evidence import usable

import streamlit as st
if __package__:
    from . import assessment_agent as agent, library_access as access, article_intake
else:
    import assessment_agent as agent
    import library_access as access
    import article_intake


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


def add_form():
    with st.expander("Add my own article"):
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


def workspace():
    require_owner()
    st.subheader("Articles pending assessment")
    notice = st.session_state.pop("agent_review_notice", None)
    if notice:
        st.success(notice)
    try:
        with agent.connection("app_reader") as db:
            rows = db.execute("""SELECT work_id,title,source,left(abstract,6000) AS abstract,
                left(raw->>'excerpt',6000) AS excerpt,left(raw->>'full_text',6000) AS full_text
                FROM public.works w WHERE ai_scope IS DISTINCT FROM 'excluded'
                AND NOT EXISTS (SELECT FROM public.agent_proposals p WHERE p.work_id=w.work_id)
                AND NOT EXISTS (SELECT FROM public.work_assessments a WHERE a.work_id=w.work_id)
                ORDER BY first_seen_at,work_id""").fetchall()
    except (psycopg.Error,RuntimeError):
        st.error("Couldn’t load the assessment queue. Check the database connection.")
        if st.button("Retry"):
            st.rerun()
        return
    selected, titles = [], {}
    ready = {r["work_id"] for r in rows if any(usable(r[k]) for k in ("abstract","excerpt","full_text"))}
    st.write(f"{len(ready)} ready to assess." if ready else "No articles pending assessment.")
    for row in rows:
        wid = row["work_id"]
        titles[wid] = row["title"]
        source = "OpenAlex" if row["source"]=="openalex" else "Your library"
        basis = ("Abstract available" if usable(row["abstract"]) else "Article text available"
                 if wid in ready else "Older record without source text")
        if st.checkbox(row["title"],key=f"article-select-{wid}",help=f"{source} · {basis}"):
            selected.append(wid)
        st.caption(f"{source} · {basis}")
    if ready:
        st.write("Would you like the AI Assessment Agent to assess the selected articles?")
        if st.button("Assess selected",disabled=not selected or not set(selected)<=ready):
            require_owner()
            message = st.empty()
            agent.run(lambda event: message.text(event["action"]), selected_ids=selected)
            st.rerun()
    if selected and st.button("Delete selected"):
        st.session_state["article_delete_confirm"] = {wid:titles[wid] for wid in selected}
    confirmation = st.session_state.get("article_delete_confirm")
    if confirmation:
        st.warning("Delete these articles from your library? Future OpenAlex syncs will skip their known IDs and DOIs. This cannot be undone.")
        for title in confirmation.values():
            st.text(title)
        if st.button("Cancel deletion"):
            st.session_state.pop("article_delete_confirm")
            st.rerun()
        if st.button(f"Confirm deletion of {len(confirmation)} article(s)"):
            try:
                article_intake.remove(list(confirmation))
                st.session_state.pop("article_delete_confirm")
                st.session_state["agent_review_notice"] = "Selected articles deleted."
                st.rerun()
            except (ValueError,psycopg.IntegrityError):
                st.warning("Deletion canceled. A selected article changed or has linked library records.")
    if st.button("Retrieve articles from OpenAlex"):
        with st.spinner("Checking OpenAlex for eligible articles…"):
            result = sync_openalex()
        st.session_state["agent_review_notice"] = (
            f"Discovery {result.get('run_status',result.get('status'))} · "
            f"{result.get('committed_records_inserted',0)} added · "
            f"{result.get('skipped_no_text',0)} skipped without readable text · "
            f"{result.get('source_lookup_limit',0)} skipped at retrieval limit")
        st.rerun()
    add_form()
    with agent.connection("app_reader") as db:
        run_ids = [r["run_id"] for r in db.execute("SELECT run_id FROM public.agent_runs ORDER BY run_id DESC")]
        selected = st.selectbox("Saved run", run_ids) if run_ids else None
        latest = db.execute("""SELECT r.*, (SELECT count(*) FROM public.agent_proposals p
            WHERE p.run_id=r.run_id) AS saved FROM public.agent_runs r WHERE run_id=%s""",(selected,)).fetchone()
        pending = db.execute("""SELECT p.*,w.title FROM public.agent_proposals p LEFT JOIN public.works w USING(work_id)
            WHERE status='pending' ORDER BY created_at,proposal_id""").fetchall()
    if latest:
        st.write(f"Run {latest['run_id']} · {latest['status']} · {latest['saved']} proposals saved")
        deferred = sum(e["action"]=="deferred" for e in latest["steps"])
        st.caption(f"{deferred} deferred · {latest['tokens_in']} input tokens · "
                   f"{latest['tokens_out']} output tokens · ${latest['cost_usd']:.6f}")
        for event in latest["steps"]:
            if event["action"]=="get_data_freshness":
                fresh=event["result"]
                st.text(f"Last successful sync: {fresh[0]['finished_at']} · Added {fresh[0]['records_inserted']}"
                        if fresh else "No successful discovery sync recorded.")
            elif event["action"]=="select works":
                st.text("Skipped: " + ", ".join(f"{n} {reason}" for reason,n in event["skipped"].items()))
            elif event["action"] in ("deferred","skipped"):
                st.text(f"Work {event['work_id']} · {event['reason']}")
            elif event["action"]=="finish":
                st.text(event["reason"])
        with st.expander("Full run trace"):
            st.json(latest["steps"])
    st.subheader(f"Pending review ({len(pending)})")
    for item in pending:
        pid=item["proposal_id"]
        with st.container(border=True):
            st.text(item["title"] or f"Proposal {pid}")
            content, evidence = item["content"], item["evidence"]
            st.caption(f"Proposal {pid} · Run {item['run_id']} · {content.get('category','Uncategorized')}")
            st.text(content.get("summary",""))
            st.write("AI relevance")
            st.text(content.get("ai_relevance","") + " " + content.get("relevance_reason",""))
            st.write(f"Predicted personal value · {content.get('value_rating','?')}/5")
            st.text(content.get("value_reason",""))
            st.caption(content.get("estimated_reading_basis") or "Reading time unknown")
            st.write("Source evidence")
            st.caption(f"Work {item['work_id']} · {evidence.get('field','')} · Trace entry {evidence.get('source_step','')}")
            st.text(evidence.get("passage",""))
            if evidence.get("source_url"):
                st.text(evidence["source_url"])
            note=st.text_input("Optional review note",key=f"proposal-note-{pid}")
            for label,status in (("Accept","accepted"),("Reject","rejected")):
                if st.button(label,key=f"{status}-{pid}"):
                    result = review(pid,status,note)
                    if result:
                        st.session_state["agent_review_notice"] = (
                            f"Accepted proposal {pid} and published its AI assessment."
                            if status == "accepted" else f"Rejected proposal {pid}.")
                    else:
                        st.session_state["agent_review_notice"] = f"Proposal {pid} was already reviewed."
                    st.rerun()

