"""Owner-only manual discovery, assessment and review controls."""
import os
import subprocess
import sys
import json

import streamlit as st
if __package__:
    from . import assessment_agent as agent, library_access as access
else:
    import assessment_agent as agent
    import library_access as access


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


def workspace():
    require_owner()
    st.subheader("Article assessment")
    notice = st.session_state.pop("agent_review_notice", None)
    if notice:
        st.success(notice)
    if st.button("Sync OpenAlex now"):
        with st.spinner("Checking OpenAlex for eligible articles…"):
            result = sync_openalex()
        st.write("Discovery",result.get("run_status",result.get("status")),
                 "· Articles added",result.get("committed_records_inserted",0))
    if st.button("Run agent"):
        require_owner()
        message = st.empty()
        agent.run(lambda event: message.text(event["action"]))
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

