"""Keyword (BM25), embedding and combined search. Author: Aviyansh Manchanda."""
import json
import math
import re
from collections import Counter
from pathlib import Path

KB = Path(__file__).resolve().parent.parent / "data" / "kb" / "passages.json"
TOKEN = re.compile(r"[a-z0-9]+|[\u0900-\u097f]+")
STOP = set("a an and any are as at be been but by can could did do does for from get got had has have he her his how i if in is it its me my no not of on or our she so some that the their them there they this to was we what when where which who why will with would you your should am".split()) | {
    "hai", "hain", "ka", "ki", "ke", "ko", "se", "me", "mein", "kya", "aur", "ho", "kare", "karu", "karna", "mera", "meri", "mujhe", "aap", "है", "हैं", "का", "की", "के", "को", "से", "में", "क्या", "और", "हो", "करें", "मेरा", "मुझे", "पर", "कि", "यह"}


def tokens(text):
    out = []
    for w in TOKEN.findall(text.lower()):
        if w in STOP:
            continue
        if w.isascii() and len(w) > 3 and w.endswith("s"):
            w = w[:-1]
        out.append(w)
    return out


class Retriever:
    def __init__(self, embedder=None, path=KB):
        self.docs = json.loads(Path(path).read_text(encoding="utf-8"))
        bags = [Counter(tokens(f"{d['en']} {d['hi']} {d['keywords']}")) for d in self.docs]
        self.bags, self.lengths = bags, [sum(b.values()) for b in bags]
        self.avg = sum(self.lengths) / len(bags)
        df = Counter(t for b in bags for t in b)
        self.idf = {t: math.log(1 + (len(bags) - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.embedder = embedder
        if embedder:
            self.vectors = embedder.encode([d["en"] + " " + d["keywords"] for d in self.docs])

    def bm25(self, query):
        q = set(tokens(query))
        out = []
        for bag, n in zip(self.bags, self.lengths):
            out.append(sum(self.idf[t] * bag[t] * 2.2 / (bag[t] + 1.2 * (0.25 + 0.75 * n / self.avg)) for t in q if t in bag))
        return out

    def dense(self, query):
        return [float(x) for x in self.vectors @ self.embedder.encode([query])[0]]

    def search(self, query, k=3, mode="keyword"):
        """Return [(passage, score)], best first. 'score' is BM25 or cosine; hybrid fuses ranks."""
        if mode == "keyword":
            scores = self.bm25(query)
        elif mode == "embedding":
            scores = self.dense(query)
        else:
            scores = [0.0] * len(self.docs)
            for part in (self.bm25(query), self.dense(query)):
                for rank, i in enumerate(sorted(range(len(part)), key=lambda i: -part[i])):
                    scores[i] += 1 / (60 + rank)
        best = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [(self.docs[i], scores[i]) for i in best if scores[i] > 0]
