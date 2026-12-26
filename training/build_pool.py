"""Download every source, label, scrub, de-duplicate and group. Author: Aviyansh Manchanda.

Writes data/raw/pool.csv and data/raw/external.csv (evaluation only). Some sources state no
licence, so data/raw is never committed. Run from the project root: python training/build_pool.py
"""
import csv
import hashlib
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

sys.path.insert(0, ".")
from jhansacheck.textnorm import normalise, scrub  # noqa: E402

csv.field_size_limit(10**7)
RAW = Path("data/raw")
REPOS = {
    "junior": "junioralive/india-spam-sms-classification",
    "aradhay": "AradhayVij/ScamShield",
    "raghav": "raghavjangid72309-svg/scamshield-ai",
    "kavach": "45luckyy/kavach",
    "super": "smspamresearch/spstudy",
    "vinit": "vinit9638/SMS-scam-detection-dataset",
    "princebari": "princebari/-SMS-Spam-Classification-on-Indian-Dataset-A-Crowdsourced-Collection-of-Hindi-and-English-Messages",
    "khushii": "khushiipatidar/scam-message-detector",
    "kodigant": "kodigantnikhil702-cmd/scamshield-india-",
}


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    commits = {}
    for name, repo in REPOS.items():
        d = RAW / name
        if not d.exists():
            subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/{repo}.git", str(d)], check=True)
        commits[repo] = subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()[:10]
    return commits


def read(path):
    with open(RAW / path, encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def key_hash(text):
    return hashlib.sha1(re.sub(r"\W+", "", text.lower())[:80].encode()).hexdigest()[:16]


INDIA_SCAM = re.compile(r"(?i)part.?time job|work online|urgently recruiting|bonus is (credited|waiting).{0,40}wallet|credited t0|winning (parcel|fund)|y0u|is added t0|wallet (account|a/c).{0,30}(withdraw|directly)")
UK_FRAUD = re.compile(r"(?i)\b(won|winner|win a|prize|claim|awarded|guaranteed|selected to receive|urgent|cash award|£\d{3,})|\b09\d{8,}")
PHISH = re.compile(r"(?i)(verify|suspend|locked|unusual activity|confirm your|refund|parcel|redelivery|password).{0,80}(http|www\.|\.com/|bit\.ly|call)|(http|www\.|bit\.ly).{0,80}(verify|suspend|locked|refund)")
HINDI_FRAUD = re.compile(r"इनाम|पुरस्कार|जीत|लॉटरी|दावा|विजेता|गारंटी")


def is_fraud(text):
    """Big corpora mix advertising with fraud. Only clear fraud patterns become positives."""
    return bool(INDIA_SCAM.search(text) or UK_FRAUD.search(text) or PHISH.search(text) or HINDI_FRAUD.search(text))


TYPE_MAP = {"job_fee": "job", "task": "job", "kyc": "kyc", "account_takeover": "kyc", "electricity": "kyc", "prize": "lottery",
            "wallet_bonus": "other", "fake_loan": "loan_app", "otp": "otp", "card_cvv": "otp", "upi_pin": "upi_collect",
            "debit_alert": "other", "generic": "other", "fake_kyc": "kyc", "electricity_bill": "kyc", "job_offer": "job",
            "loan_offer": "loan_app", "lottery": "lottery", "courier_customs": "parcel_arrest", "fake_bank_otp": "otp",
            "digital_arrest": "parcel_arrest", "task_job": "job", "phishing": "kyc", "qr_scam": "upi_collect",
            "olx_buyer": "upi_collect", "wrong_transfer": "upi_collect"}


def rows():
    hashes = {r["text_hash"]: r["type"] for r in csv.DictReader(open("data/labels/india_scam_hashes.csv"))}
    pool, external = [], []

    def add(to, source, text, label, lang="en", kind="other", synthetic=False):
        text = scrub(" ".join(str(text).split()))
        if len(text) >= 8:
            to.append({"source": source, "text": text, "label": label, "type": kind if label == "scam" else "none",
                       "lang": lang, "synthetic": int(synthetic)})

    # Real Indian SMS. Spam there is mostly advertising, so only known scams are positive.
    india = [(r["Msg"], r["Label"]) for r in read("junior/dataset/spam_ham_india.csv")]
    india += [(r["text"], r["label"]) for r in read("aradhay/data/scam_hum_india.csv")]
    for text, label in india:
        h = key_hash(text)
        scam = h in hashes or (label == "spam" and INDIA_SCAM.search(text))
        add(pool, "india", text, "scam" if scam else "genuine", kind=TYPE_MAP.get(hashes.get(h), "other"))

    # UCI (UK/Singapore) and the Ridham115 synthetic corpus, via a repo that carries both.
    for part in ("train", "val", "test"):
        for r in read(f"raghav/ml/data/processed/{part}.csv"):
            scam = r["label"] == "1"
            if r["source"] == "uci":
                if scam and not is_fraud(r["text"]):
                    continue  # plain advertising: neither a clear scam nor clearly genuine
                add(pool, "uci", r["text"], "scam" if scam else "genuine", kind="lottery")
            else:
                lang = r["language"] if r["language"] in ("en", "hi", "hinglish") else "indic_mix"
                add(pool, "ridham_synth", r["text"], "scam" if scam else "genuine", lang, TYPE_MAP.get(r["scam_type"], "other"), True)
    for name in ("synthetic_train",):
        for r in csv.DictReader(open(f"data/synthetic/{name}.csv", encoding="utf-8")):
            add(pool, "own_synth", r["text"], r["label"], r["lang"], r["type"], True)

    # External tests: nothing here is ever used for training or for choosing anything.
    for r in read("kavach/data_eval/hi_test.csv"):
        add(external, "kavach_hand", r["text"], "scam" if r["label"] == "scam" else "genuine",
            "hi" if r["language"] == "hindi" else "hinglish", synthetic=True)
    for r in read("raghav/ml/data/challenge.csv"):
        add(external, "raghav_hand", r["text"], "scam" if r["label"] == "1" else "genuine", r["language"], TYPE_MAP.get(r["scam_type"], "other"), True)
    for r in csv.DictReader(open("data/synthetic/synthetic_challenge.csv", encoding="utf-8")):
        add(external, "own_hand", r["text"], r["label"], r["lang"], r["type"], True)
    for r in read("khushii/hindi.csv"):
        lang = "hi" if re.search("[\u0900-\u097f]", r["text"]) else "hinglish"
        add(external, "khushii_hand", r["text"], "scam" if r["label"].strip().lower() in ("scam", "spam", "1") else "genuine", lang, synthetic=True)
    for r in read("kodigant/data/sample_messages.csv"):
        add(external, "kodigant_hand", r["text"], "scam" if r["label"].strip().lower() in ("scam", "spam", "1") else "genuine", synthetic=True)

    # Large public collections with no stated licence: used to train, never redistributed.
    def bulk(source, text, spam, lang="en"):
        if len(text) > 500 or (spam and not is_fraud(text)):
            return
        add(pool, source, text, "scam" if spam else "genuine", lang)

    for r in read("super/Data/super_sms_dataset.csv"):
        if r["Labels"] in ("0", "1"):
            bulk("super_sms", r["SMSes"], r["Labels"] == "1")
    for r in read("vinit/sms_scam_detection_dataset_merged_with_lang.csv"):
        if r["lang"] in ("hindi", "en", "english", "hi", ""):
            bulk("vinit", r["text"], r["label"].lower() == "spam", "hi" if r["lang"] in ("hindi", "hi") else "en")
    for r in read("princebari/indian_spam.csv"):
        bulk("iiitd_2011", r["v2"], r["v1"].lower() == "spam")
    return pool, external


def group(texts, threshold=0.7, block=2000):
    """Union-find over character 5-gram cosine similarity: same template, same group."""
    cleaned = [re.sub(r"_\w+_|\b0\b", " ", normalise(t)) for t in texts]
    unique = list(dict.fromkeys(cleaned))
    X = TfidfVectorizer(analyzer="char_wb", ngram_range=(5, 5), max_df=0.05).fit_transform(unique)
    parent = list(range(len(unique)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for start in range(0, len(unique), block):
        sim = (X[start:start + block] @ X.T).tocoo()
        for i, j, v in zip(sim.row + start, sim.col, sim.data):
            if v >= threshold and j < i:
                parent[find(i)] = find(j)
    index = {t: find(i) for i, t in enumerate(unique)}
    return [index[t] for t in cleaned]


def main():
    commits = fetch()
    pool, external = rows()
    everything = pool + external
    before = Counter(r["source"] for r in everything)
    for r, g in zip(everything, group([r["text"] for r in everything])):
        r["group"] = g
    # Exact duplicates out; external rows sharing a group with training data are leaks, so drop them.
    seen, kept = set(), []
    for r in everything:
        k = normalise(r["text"])
        if k not in seen:
            seen.add(k)
            kept.append(r)
    pool = [r for r in kept if not r["source"].endswith("_hand")]
    taken = {r["group"] for r in pool}
    external = [r for r in kept if r["source"].endswith("_hand") and r["group"] not in taken]
    cols = ["source", "text", "label", "type", "lang", "synthetic", "group"]
    for path, data in ((RAW / "pool.csv", pool), (RAW / "external.csv", external)):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, cols)
            w.writeheader()
            w.writerows(data)
    after = Counter(r["source"] for r in pool + external)
    with open("data/pool/sources.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "rows_loaded", "rows_kept", "scam_kept", "groups"])
        for s in before:
            mine = [r for r in pool + external if r["source"] == s]
            w.writerow([s, before[s], after[s], sum(r["label"] == "scam" for r in mine), len({r["group"] for r in mine})])
    print(open("data/pool/sources.csv").read())
    print("commits", commits)
    print("pool", len(pool), "scam", sum(r["label"] == "scam" for r in pool), "| external", len(external))


if __name__ == "__main__":
    main()
