"""Pick known scam examples from openly licensed sets. Author: Aviyansh Manchanda."""
import csv
import json
from pathlib import Path

from jhansacheck.textnorm import scrub

ROOT = Path(__file__).resolve().parent.parent
QUOTA = {"india": 150, "ridham_synth": 120, "own_synth": 60}  # MIT, CC BY 4.0, written for this project

if __name__ == "__main__":
    rows = list(csv.DictReader((ROOT / "data/raw/pool.csv").open(encoding="utf-8")))
    out, seen = [], set()
    for source, limit in QUOTA.items():
        n = 0
        for r in rows:
            if n < limit and r["source"] == source and r["label"] == "scam" and r["group"] not in seen and 30 < len(r["text"]) < 400:
                seen.add(r["group"])
                out.append({"text": scrub(r["text"]), "source": source, "synthetic": source != "india"})
                n += 1
    (ROOT / "data/kb/examples.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out), {s: sum(e["source"] == s for e in out) for s in QUOTA})
