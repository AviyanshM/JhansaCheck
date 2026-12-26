"""Pool loading, splitting and metrics shared by training scripts. Author: Aviyansh Manchanda."""
import csv
import math
import random

from sklearn.model_selection import StratifiedGroupKFold

csv.field_size_limit(10**7)
SEED = 7
BULK = ("super_sms", "vinit", "iiitd_2011")
MAX_BULK_GENUINE = 25000
SELECT_ON = ("india", "uci", "ridham_synth", "bulk")


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def family(r):
    return "bulk" if r["source"] in BULK else r["source"]


def load_split(with_synthetic=False):
    """About 80% dev and 20% test. Whole template groups stay on one side."""
    pool = read("data/raw/pool.csv")
    bulk_genuine = [r for r in pool if r["source"] in BULK and r["label"] == "genuine"]
    keep = set(map(id, random.Random(SEED).sample(bulk_genuine, min(MAX_BULK_GENUINE, len(bulk_genuine)))))
    pool = [r for r in pool if r["source"] not in BULK or r["label"] == "scam" or id(r) in keep]
    strata = [family(r) + r["label"] for r in pool]
    split = StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(pool, strata, [r["group"] for r in pool])
    dev_i, test_i = next(split)
    dev, test = [pool[i] for i in dev_i], [pool[i] for i in test_i]
    assert not {r["group"] for r in dev} & {r["group"] for r in test}
    external = read("data/raw/external.csv")
    assert not {r["group"] for r in external} & {r["group"] for r in pool}
    # Synthetic rows never enter the main test set; held-out ones are reported on their own.
    synthetic = [r for r in test if r["synthetic"] == "1"]
    test = [r for r in test if r["synthetic"] != "1"]
    return (dev, test, external, synthetic) if with_synthetic else (dev, test, external)


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def metrics(rows, pred):
    y, pred = [r["label"] == "scam" for r in rows], [bool(v) for v in pred]
    tp = sum(a and b for a, b in zip(y, pred))
    fp = sum(b and not a for a, b in zip(y, pred))
    fn = sum(a and not b for a, b in zip(y, pred))
    tn = len(y) - tp - fp - fn
    return {"n": len(y), "scams": tp + fn, "genuine": fp + tn,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "recall": round(tp / (tp + fn), 3) if tp + fn else None, "recall_ci95": wilson(tp, tp + fn),
            "f1": round(2 * tp / (2 * tp + fp + fn), 3) if tp else 0.0,
            "false_alarm_rate": round(fp / (fp + tn), 3) if fp + tn else None,
            "false_alarm_ci95": wilson(fp, fp + tn)}
