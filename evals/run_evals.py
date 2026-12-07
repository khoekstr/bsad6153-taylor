"""Run privately from the repository root with python -m evals.run_evals."""

import argparse
import csv
import json
import os
from pathlib import Path
from time import perf_counter, sleep

from dotenv import load_dotenv
import psycopg

from app.chatbot import answer_question
from evals.check_reference import ROOT, check, json_value, read_questions


def run_question(question, free_tier):
    started = perf_counter()
    attempts = []
    for attempt in range(3 if free_tier else 1):
        trace = {}
        answer = answer_question(question, trace)
        attempts.append(trace)
        if trace["status"] != "rate_limited" or attempt == 2 or not free_tier:
            break
        sleep(15 * (attempt + 1))
    return {
        "answer": answer,
        "status": trace["status"],
        "trace_version": trace["trace_version"],
        "tool_calls": json.dumps([item["tools"] for item in attempts], ensure_ascii=False),
        "input_tokens": sum(item["input_tokens"] for item in attempts),
        "cached_input_tokens": sum(item["cached_input_tokens"] for item in attempts),
        "output_tokens": sum(item["output_tokens"] for item in attempts),
        "cost_usd": 0 if free_tier else sum(item["estimated_cost_usd"] for item in attempts),
        "response_seconds": round(perf_counter() - started, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "evals/results/m5.csv")
    parser.add_argument("--free-tier", action="store_true",
                        help="Record zero cost, pause between questions, and retry rate limits.")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists. Choose a different path to preserve grades.")
    load_dotenv(ROOT / "app/.env")
    load_dotenv(ROOT / ".env")
    url = os.environ.get("CHATBOT_DATABASE_URL")
    if not url or not os.environ.get("OPENAI_API_KEY"):
        parser.error("Local chatbot reader and API credentials are required.")
    questions = read_questions(ROOT / "evals/golden_questions.csv")
    try:
        with psycopg.connect(url, connect_timeout=15) as conn:
            references = check(conn, questions)
    except (psycopg.Error, ValueError):
        parser.error("Unable to verify the read-only app_reader reference connection.")
    failed = [f"{row['id']} ({row['reason']})" for row in references["results"] if row["status"] == "fail"]
    if failed:
        parser.error("Reference checks failed before evaluation: " + ", ".join(failed))
    fields = [
        "id", "question", "category", "correct_behavior", "answer", "status", "reference_as_of",
        "reference_result", "trace_version", "tool_calls", "input_tokens", "cached_input_tokens", "output_tokens",
        "cost_usd", "response_seconds", "grade", "grade_reason",
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for index, (question, reference) in enumerate(zip(questions, references["results"])):
            if index and args.free_tier:
                sleep(5)
            result = run_question(question["question"], args.free_tier)
            writer.writerow({
                **{key: question[key] for key in ("id", "question", "category", "correct_behavior")},
                **result,
                "reference_as_of": references["as_of"].isoformat(),
                "reference_result": json.dumps(reference, ensure_ascii=False, default=json_value),
            })
            handle.flush()
            print(f'{question["id"]} recorded ({result["status"]}).', flush=True)
            if result["status"] == "quota_exceeded":
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
