"""Run the configured LLM on the test questions and write a sheet for hand review.
Author: Aviyansh Manchanda.

Needs LLM_PROVIDER (and GROQ_API_KEY for groq). Run: python training/eval_answers.py
"""
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, ".")
from jhansacheck import llm  # noqa: E402
from jhansacheck.explain import MIN_SCORE, with_model  # noqa: E402
from jhansacheck.retrieval import Retriever  # noqa: E402

if __name__ == "__main__":
    if not llm.provider():
        sys.exit("Set LLM_PROVIDER to groq (with GROQ_API_KEY) or ollama first.")
    questions = json.loads(Path("data/kb/questions.json").read_text(encoding="utf-8"))
    retriever, rows = Retriever(), []
    for question, _ in (questions["answerable"] if isinstance(questions, dict) else questions)[1::2]:
        found = [(p, s) for p, s in retriever.search(question) if s >= MIN_SCORE]
        if not found:
            rows.append([question, "", "REFUSED", "", ""])
            continue
        try:
            result = with_model(found, question, "en")
            texts = {s["id"]: s["text"] for s in result["sources"]}
            rows += [[question, c["cite"], c["claim"], texts[c["cite"]], ""] for c in result["claims"]]
        except Exception as exc:
            rows.append([question, "", f"NO ANSWER: {exc}", "", ""])
        time.sleep(2)
    out = Path("reports/answer_review.csv")
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([["question", "cited", "claim", "passage", "supported? (y/n)"], *rows])
    print(f"Wrote {len(rows)} rows to {out}. Fill the last column; share supported = y / (y + n).")
