"""Feature extraction and dependency-free inference. Author: Aviyansh Manchanda.

The same features() function is used by training (scikit-learn) and serving (pure Python),
so the two cannot drift apart. A test checks that their scores match.
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

from .textnorm import normalise

TOKEN_RE = re.compile(r"[^\s.,!?;:()\[\]{}\"'“”‘’<>|/\\=+*~`।-]+")


def tagged_features(text):
    """Yield (feature, source words) for word 1-2 grams and in-word character 3-5 grams."""
    words = TOKEN_RE.findall(normalise(text))
    for i, w in enumerate(words):
        yield "w:" + w, (w,)
        if i + 1 < len(words):
            yield f"w:{w} {words[i + 1]}", (w, words[i + 1])
        padded = f" {w} "
        for n in (3, 4, 5):
            for j in range(len(padded) - n + 1):
                yield "c:" + padded[j:j + n], (w,)


def features(text):
    return [f for f, _ in tagged_features(text)]


class LinearText:
    """TF-IDF (sublinear, L2) followed by one linear score per class."""

    def __init__(self, blob):
        self.vocab, self.idf = blob["vocab"], blob["idf"]
        self.coef, self.intercept, self.classes = blob["coef"], blob["intercept"], blob["classes"]

    def vector(self, text):
        tf = Counter(f for f in features(text) if f in self.vocab)
        v = {f: (1 + math.log(c)) * self.idf[self.vocab[f]] for f, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {f: x / norm for f, x in v.items()}

    def scores(self, vec):
        return [b + sum(x * row[self.vocab[f]] for f, x in vec.items())
                for row, b in zip(self.coef, self.intercept)]


class Classifier:
    def __init__(self, path=None):
        path = Path(path or Path(__file__).resolve().parent.parent / "models" / "model.json")
        if not path.exists():
            raise RuntimeError(f"Model file missing: {path}. Run: python training/train.py")
        blob = json.loads(path.read_text(encoding="utf-8"))
        self.binary = LinearText(blob["binary"])
        self.types = LinearText(blob["types"])
        self.low, self.high = blob["low"], blob["high"]

    def score(self, text):
        vec = self.binary.vector(text)
        return 1 / (1 + math.exp(-self.binary.scores(vec)[0])), vec

    def explain_words(self, text, vec, top=6):
        """Words whose n-grams pushed the score up the most."""
        coef, vocab = self.binary.coef[0], self.binary.vocab
        counts = Counter(f for f, _ in tagged_features(text))
        credit = Counter()
        for f, words in tagged_features(text):
            if f in vec:
                for w in words:
                    credit[w] += vec[f] * coef[vocab[f]] / counts[f] / len(words)
        return [{"word": w, "weight": round(c, 3)} for w, c in credit.most_common()
                if c > 0.02 and not w.startswith("_") and w != "0" and len(w) > 1][:top]

    def scam_type(self, text):
        s = self.types.scores(self.types.vector(text))
        return self.types.classes[max(range(len(s)), key=s.__getitem__)]
