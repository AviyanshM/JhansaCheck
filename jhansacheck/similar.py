"""Find known scam messages that resemble the one being checked. Author: Aviyansh Manchanda."""
import json
from pathlib import Path

from .retrieval import tokens

PATH = Path(__file__).resolve().parent.parent / "data" / "kb" / "examples.json"


class Examples:
    def __init__(self, path=PATH):
        self.items = json.loads(Path(path).read_text(encoding="utf-8"))
        self.bags = [set(tokens(e["text"])) for e in self.items]

    def search(self, text, k=2, minimum=0.2):
        q = set(tokens(text))
        scored = sorted(((len(q & b) / len(q | b), i) for i, b in enumerate(self.bags) if q | b), reverse=True)
        return [{**self.items[i], "similarity": round(s, 2)} for s, i in scored[:k] if s >= minimum]
