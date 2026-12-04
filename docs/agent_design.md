# Milestone 6, Part A — Article assessment workflow

After a sync or manual article entry succeeds, a background job checks the new articles and the previously unassessed backlog, even when the reviewer is signed out. An authenticated **Run Agent** button starts the same check on demand. The task fits a conditional workflow because the goal, permitted evidence, decision branches, and stopping point are known in advance. The model judges relevance within those bounds. An autonomous agent would have no additional decision to make about where to search or when to publish.

## One run per eligible article

1. **Check eligibility.** Resolve the intake record to its canonical work. Skip duplicate records, works with an existing assessment, and works with a pending, accepted, or rejected proposal. Retain rejection history. Overlapping triggers and retries must claim the same work only once and allow at most one pending proposal.
2. **Check evidence.** Read the work’s stored metadata and available abstract, excerpt, or full text alongside the research questions. If metadata is missing, use the remaining evidence and identify the gap. If the work cannot be identified or the evidence cannot support an assessment, log the reason and defer until the missing material becomes available.
3. **Draft for review.** Insert a pending proposal with its category, a short article summary, the research question it serves and why, a predicted personal value rating (1–5), and the reason for that rating. Estimate reading time from the article’s word count and record the assumed reading pace. Use **unknown** when length evidence is insufficient. Cite the supporting passage or field and identify its source. Link the proposal to the work and run so the reviewer can trace the inputs, decisions, and outcome.

## Review across syncs

Build the review summary from saved database records. Show how many works were assessed, skipped, or deferred per intake, then summarize the cumulative pending proposals by category and value, with links to their reasons and evidence. Three syncs that each produce five proposals leave 15 waiting if none have been reviewed. The reviewer can accept or reject one proposal or approve an explicitly selected batch. Unselected proposals stay pending.

The agent may write run traces to `agent_runs` and insert pending rows into `agent_proposals`. A separately authorized review process records the reviewer’s decision and applies each accepted proposal to `work_assessments` once, in the same transaction as acceptance. Rejection closes the proposal. Personal `reading_notes` stay untouched throughout.

**Suggested limits, pending confirmation.** Allow up to 8 steps, $0.10, and 120 seconds per article run, with a shared $5 monthly cap. Check remaining capacity before each step and reserve spend across concurrent runs. On exhaustion, stop, record the deferral, and leave the article eligible when budget is available.
