"""TF-IDF vs multilingual-e5-small on the same split. Author: Aviyansh Manchanda."""
import json
import random
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, ".")
sys.path.insert(0, "training")
from common import SEED, SELECT_ON, family, load_split, metrics  # noqa: E402
from embedder import Embedder  # noqa: E402
from jhansacheck.model import Classifier  # noqa: E402

LIMIT = 10000  # dev rows embedded, to keep CPU time reasonable

dev, test, external = load_split()
tfidf_dev = np.load("data/raw/dev_probs.npy")  # out-of-fold probabilities from train.py
pick = list(range(len(dev)))
random.Random(SEED).shuffle(pick)
must = [i for i in pick if dev[i]["label"] == "scam"]
pick = sorted(set(must) | set([i for i in pick if dev[i]["label"] != "scam"][:LIMIT - len(must)]))
sub = [dev[i] for i in pick]
enc = Embedder()
Xd, Xt, Xe = (enc.encode([r["text"] for r in rows]) for rows in (sub, test, external))
y = np.array([r["label"] == "scam" for r in sub])

p = np.zeros(len(sub))
folds = StratifiedGroupKFold(3, shuffle=True, random_state=SEED).split(sub, [family(r) + r["label"] for r in sub], [r["group"] for r in sub])
for tr, va in folds:
    p[va] = LogisticRegression(C=30, class_weight="balanced", max_iter=3000).fit(Xd[tr], y[tr]).predict_proba(Xd[va])[:, 1]
final = LogisticRegression(C=30, class_weight="balanced", max_iter=3000).fit(Xd, y)

clf = Classifier()
tf_test = np.array([clf.score(r["text"])[0] for r in test])
tf_ext = np.array([clf.score(r["text"])[0] for r in external])
e_test, e_ext = final.predict_proba(Xt)[:, 1], final.predict_proba(Xe)[:, 1]


def best_threshold(probs):
    def score(t):
        return np.mean([metrics([sub[i] for i, r in enumerate(sub) if family(r) == f],
                                [probs[i] >= t for i, r in enumerate(sub) if family(r) == f])["f1"] for f in SELECT_ON])
    t = max(np.arange(0.2, 0.91, 0.05), key=score)
    return float(t), round(float(score(t)), 3)


report = {}
for name, dp, tp, ep in (("tfidf", tfidf_dev[pick], tf_test, tf_ext), ("e5", p, e_test, e_ext),
                         ("average of both", (p + tfidf_dev[pick]) / 2, (e_test + tf_test) / 2, (e_ext + tf_ext) / 2)):
    t, cv = best_threshold(dp)
    report[name] = {"threshold": round(t, 2), "cv_mean_f1": cv,
                    "india_test": metrics([r for r in test if r["source"] == "india"], [v >= t for v, r in zip(tp, test) if r["source"] == "india"]),
                    "all_test": metrics(test, tp >= t), "external": metrics(external, ep >= t)}
    for lang in ("hi", "hinglish"):
        report[name]["external_" + lang] = metrics([r for r in external if r["lang"] == lang], [v >= t for v, r in zip(ep, external) if r["lang"] == lang])
for path in ("reports/e5_compare.json", "public/e5_compare.json"):
    with open(path, "w") as f:
        json.dump(report, f, indent=1)
print(json.dumps({k: {s: (v[s] if not isinstance(v[s], dict) else [v[s]["recall"], v[s]["false_alarm_rate"], v[s]["f1"]]) for s in v} for k, v in report.items()}))
