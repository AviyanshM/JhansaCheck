"""Choose a model on dev data, evaluate once on held-out data, export. Author: Aviyansh Manchanda.

Run from the project root, after build_pool.py: python training/train.py
"""
import json
import sys

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import ComplementNB

sys.path.insert(0, ".")
sys.path.insert(0, "training")
from common import SEED, SELECT_ON, family, load_split, metrics  # noqa: E402
from jhansacheck.analyze import analyse  # noqa: E402
from jhansacheck.model import Classifier, features  # noqa: E402

WEIGHT = {"india": 3.0, "ridham_synth": 2.0, "own_synth": 3.0, "uci": 1.0, "bulk": 1.0}


def vectorizer(docs, max_features):
    return TfidfVectorizer(analyzer=lambda d: d, min_df=3, max_features=max_features, sublinear_tf=True, dtype=np.float32).fit(docs)


def score_by_family(rows, p, t):
    out = {}
    for fam in SELECT_ON:
        i = [k for k, r in enumerate(rows) if family(r) == fam]
        out[fam] = metrics([rows[k] for k in i], p[i] >= t)
    return out


def main():
    dev, test, external, synthetic = load_split(with_synthetic=True)
    print("dev", len(dev), "test", len(test), "external", len(external), flush=True)
    feats = [features(r["text"]) for r in dev]
    y = np.array([r["label"] == "scam" for r in dev])
    w = np.array([WEIGHT[family(r)] for r in dev])
    folds = list(StratifiedGroupKFold(3, shuffle=True, random_state=SEED).split(
        dev, [family(r) + r["label"] for r in dev], [r["group"] for r in dev]))

    configs = [("word 1-2", "w:", 40000, "lr", 8), ("char 3-5", "c:", 40000, "lr", 8),
               ("word+char", "", 40000, "lr", 2), ("word+char", "", 40000, "lr", 8),
               ("word+char", "", 40000, "lr", 30), ("word+char NB", "", 40000, "nb", 0)]
    results = []
    for name, prefix, size, kind, C in configs:
        docs = [[f for f in d if f.startswith(prefix)] for d in feats] if prefix else feats
        vec = vectorizer(docs, size)
        X = vec.transform(docs)
        p = np.zeros(len(dev))
        for tr, va in folds:
            m = ComplementNB() if kind == "nb" else LogisticRegression(C=C, class_weight="balanced", max_iter=2000, solver="liblinear")
            m.fit(X[tr], y[tr], sample_weight=w[tr])
            p[va] = m.predict_proba(X[va])[:, 1]
        best_t, best = 0.5, -1
        for t in np.arange(0.3, 0.91, 0.05):
            s = float(np.mean([v["f1"] for v in score_by_family(dev, p, t).values()]))
            if s > best:
                best_t, best = round(float(t), 2), s
        fam = score_by_family(dev, p, best_t)
        label = f"{name} {'C=' + str(C) if C else ''}".strip()
        results.append({"model": label, "threshold": best_t, "mean_f1": round(best, 3),
                        "f1_by_source": {k: v["f1"] for k, v in fam.items()}, "_cfg": (prefix, size, kind, C), "_p": p})
        print(label, best_t, round(best, 3), results[-1]["f1_by_source"], flush=True)

    chosen = max((r for r in results if r["_cfg"][2] == "lr"), key=lambda r: r["mean_f1"])
    prefix, size, _, C = chosen["_cfg"]
    high = chosen["threshold"]
    low = round(max(0.2, high - 0.25), 2)
    np.save("data/raw/dev_probs.npy", chosen["_p"])

    docs = [[f for f in d if f.startswith(prefix)] for d in feats] if prefix else feats
    vec = vectorizer(docs, size)
    model = LogisticRegression(C=C, class_weight="balanced", max_iter=3000, solver="liblinear")
    model.fit(vec.transform(docs), y, sample_weight=w)

    typed = [i for i, r in enumerate(dev) if r["label"] == "scam" and r["type"] != "other"]
    tvec = TfidfVectorizer(analyzer=lambda d: d, min_df=2, max_features=12000, sublinear_tf=True).fit([feats[i] for i in typed])
    tm = LogisticRegression(C=10, class_weight="balanced", max_iter=3000)
    tm.fit(tvec.transform([feats[i] for i in typed]), [dev[i]["type"] for i in typed])

    def export(v, m, classes):
        return {"vocab": {k: int(i) for k, i in v.vocabulary_.items()}, "idf": [round(float(x), 4) for x in v.idf_],
                "coef": [[round(float(x), 4) for x in row] for row in m.coef_],
                "intercept": [float(x) for x in m.intercept_], "classes": classes}

    blob = {"binary": export(vec, model, ["scam"]), "types": export(tvec, tm, [str(c) for c in tm.classes_]), "low": low, "high": high}
    with open("models/model.json", "w", encoding="utf-8") as f:
        json.dump(blob, f, ensure_ascii=False, separators=(",", ":"))

    clf = Classifier()

    def evaluate(rows):
        out = [analyse(clf, r["text"]) for r in rows]
        return {"model_only": metrics(rows, [o["score"] >= clf.high for o in out]),
                "full_checker_flags": metrics(rows, [o["verdict"] != "no warning signs found" for o in out]),
                "full_checker_likely": metrics(rows, [o["verdict"] == "likely scam" for o in out])}, out

    test_out = {fam: evaluate([r for r in test if family(r) == fam])[0]
                for fam in ("india", "uci", "bulk") if any(family(r) == fam for r in test)}
    test_all = evaluate(test)[0]
    synth_out = evaluate(synthetic)[0]
    test_lang = {l: evaluate([r for r in test if r["lang"] == l])[0] for l in ("en", "hi", "hinglish")}
    ext_all, ext_pred = evaluate(external)
    ext_lang = {l: evaluate([r for r in external if r["lang"] == l])[0] for l in ("en", "hi", "hinglish")}
    ext_src = {s: evaluate([r for r in external if r["source"] == s])[0] for s in sorted({r["source"] for r in external})}
    typed_test = [r for r in external if r["label"] == "scam" and r["type"] != "other"]
    type_acc = {"n": len(typed_test), "accuracy": round(float(np.mean([clf.scam_type(r["text"]) == r["type"] for r in typed_test])), 3)}

    # A scam type never seen in training.
    loto = {}
    Xd = vec.transform(docs)
    for t in ("job", "kyc", "loan_app", "lottery", "otp", "parcel_arrest", "upi_collect"):
        tr = [i for i, r in enumerate(dev) if r["type"] != t]
        held = [r for r in test + external if r["type"] == t]
        if not held:
            continue
        m = LogisticRegression(C=C, class_weight="balanced", max_iter=2000, solver="liblinear").fit(Xd[tr], y[tr], sample_weight=w[tr])
        hd = [features(r["text"]) for r in held]
        hd = [[f for f in d if f.startswith(prefix)] for d in hd] if prefix else hd
        loto[t] = {"n": len(held), "recall": round(float(np.mean(m.predict_proba(vec.transform(hd))[:, 1] >= high)), 3)}
    # A source never seen: train without India data, test on it.
    tr = [i for i, r in enumerate(dev) if r["source"] != "india"]
    m = LogisticRegression(C=C, class_weight="balanced", max_iter=2000, solver="liblinear").fit(Xd[tr], y[tr], sample_weight=w[tr])
    india = [r for r in test if r["source"] == "india"]
    hd = [features(r["text"]) for r in india]
    hd = [[f for f in d if f.startswith(prefix)] for d in hd] if prefix else hd
    unseen = metrics(india, m.predict_proba(vec.transform(hd))[:, 1] >= high)

    with open("data/pool/sources.csv", encoding="utf-8") as f:
        import csv
        sources = list(csv.DictReader(f))
    report = {"data": {"dev_rows": len(dev), "test_rows": len(test), "external_rows": len(external),
                       "train_scams": int(y.sum()), "sources": sources},
              "chosen": {"model": chosen["model"], "low": low, "high": high, "features": len(vec.vocabulary_)},
              "selection_cv_dev": [{k: v for k, v in r.items() if not k.startswith("_")} for r in results],
              "test_all": test_all, "synthetic_heldout": synth_out, "test_by_source": test_out, "test_by_language": test_lang, "external": ext_all,
              "external_by_language": ext_lang, "external_by_source": ext_src, "scam_type": type_acc,
              "unseen_scam_type": loto, "unseen_source_india": unseen}
    for p in ("reports/metrics.json", "public/metrics.json"):
        with open(p, "w") as f:
            json.dump(report, f, indent=1)
    print(json.dumps({k: report[k] for k in ("chosen", "scam_type", "unseen_scam_type", "unseen_source_india")}))
    for title, block in (("test", test_out), ("test_lang", test_lang), ("ext", {"all": ext_all, **ext_lang})):
        for k, v in block.items():
            for mode, m in v.items():
                print(title, k, mode[:12], m["scams"], m["genuine"], "P", m["precision"], "R", m["recall"], "F", m["f1"], "FA", m["false_alarm_rate"])


if __name__ == "__main__":
    main()
