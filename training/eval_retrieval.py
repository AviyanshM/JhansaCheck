"""Recall@k for keyword, embedding and combined search, plus refusals. Author: Aviyansh Manchanda.

Questions were written by the same author as the passages, so scores are optimistic.
Odd-numbered questions are dev (used to pick the refusal threshold); even ones are test.
"""
import json
import sys

sys.path.insert(0, ".")
sys.path.insert(0, "training")
from jhansacheck.explain import MIN_SCORE  # noqa: E402
from jhansacheck.retrieval import Retriever  # noqa: E402

try:
    from embedder import Embedder
    emb = Embedder()
except Exception as exc:
    print("Embedding search skipped:", exc)
    emb = None

questions = json.load(open("data/kb/questions.json", encoding="utf-8"))
r = Retriever(emb)
report = {"questions": len(questions["answerable"]), "out_of_scope": len(questions["out_of_scope"]), "threshold": MIN_SCORE, "methods": {}}
for mode in ["keyword"] + (["embedding", "hybrid"] if emb else []):
    res = {}
    for split, start in (("dev", 0), ("test", 1)):
        qs = questions["answerable"][start::2]
        ranks = [[p["id"] for p, _ in r.search(q, 5, mode)] for q, _ in qs]
        res[split] = {f"recall@{k}": round(sum(bool(set(g.split()) & set(x[:k])) for (_, g), x in zip(qs, ranks)) / len(qs), 3) for k in (1, 3, 5)}
        res[split]["n"] = len(qs)
    report["methods"][mode] = res

for split, start in (("dev", 0), ("test", 1)):
    bad, good = questions["out_of_scope"][start::2], [q for q, _ in questions["answerable"][start::2]]
    top = lambda q: (r.search(q, 1) or [(None, 0)])[0][1]
    report[f"refusal_{split}"] = {"out_of_scope_refused": sum(top(q) < MIN_SCORE for q in bad), "out_of_scope": len(bad),
                                  "answerable_wrongly_refused": sum(top(q) < MIN_SCORE for q in good), "answerable": len(good),
                                  "sweep": {str(t): [sum(top(q) < t for q in bad), sum(top(q) < t for q in good)] for t in (1.5, 2.0, 2.5, 3.0, 3.5, 4.5)}}
for path in ("reports/retrieval.json", "public/retrieval.json"):
    with open(path, "w") as f:
        json.dump(report, f, indent=1)
print(json.dumps(report["methods"]))
print(report["refusal_dev"], report["refusal_test"])
