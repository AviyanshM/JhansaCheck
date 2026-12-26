"""Rule-based inspector for links, UPI IDs and phone numbers. Author: Aviyansh Manchanda.

Nothing here touches the network: a submitted link is only read as text.
"""
import ipaddress
import re
from urllib.parse import urlsplit

from .textnorm import EMAIL_RE, PHONE_RE, UPI_RE, URL_RE

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "ow.ly", "shorturl.at", "t.ly", "1kx.in", "rebrand.ly", "tiny.cc", "s.id"}
ODD_TLDS = {"xyz", "top", "icu", "click", "link", "live", "shop", "vip", "gq", "tk", "ml", "cf", "work", "buzz", "cam", "rest", "cc", "online", "site", "info"}
# Brand keyword -> domains that brand really uses.
BRANDS = {
    "sbi": {"sbi.co.in", "onlinesbi.sbi", "sbi.bank.in", "sbicard.com"},
    "hdfc": {"hdfcbank.com", "hdfc.bank.in"}, "icici": {"icicibank.com", "icici.bank.in"},
    "axis": {"axisbank.com", "axis.bank.in"}, "kotak": {"kotak.com", "kotak.bank.in"},
    "paytm": {"paytm.com", "paytm.in", "paytmbank.com"}, "phonepe": {"phonepe.com"},
    "npci": {"npci.org.in"}, "rbi": {"rbi.org.in"}, "amazon": {"amazon.in", "amazon.com", "amzn.in"},
    "flipkart": {"flipkart.com"}, "indiapost": {"indiapost.gov.in"}, "fedex": {"fedex.com"},
    "airtel": {"airtel.in", "airtel.com"}, "jio": {"jio.com"}, "netflix": {"netflix.com"},
    "cybercrime": {"cybercrime.gov.in"}, "uidai": {"uidai.gov.in"}, "incometax": {"incometax.gov.in"},
}
OFFICIAL = set().union(*BRANDS.values())
UPI_HANDLES = {"ybl", "ibl", "axl", "okaxis", "okhdfcbank", "okicici", "oksbi", "paytm", "ptyes", "ptsbi", "pthdfc", "ptaxis", "upi", "apl", "yapl", "sbi", "icici", "hdfcbank", "axisbank", "kotak", "barodampay", "idfcbank", "indus", "federal", "freecharge", "ikwik", "waaxis", "wahdfcbank", "waicici", "wasbi", "fam", "slice", "naviaxis", "jupiteraxis"}
BAIT = ("refund", "kyc", "support", "help", "care", "reward", "cashback", "prize", "lottery", "verify", "customer", "officer", "police", "cbi", "rbi", "npci", "army")


def _is_official(host):
    return (host.endswith((".gov.in", ".nic.in", ".bank.in"))
            or any(host == d or host.endswith("." + d) for d in OFFICIAL))


def _distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _result(kind, value, findings):
    """findings: list of (points, sentence)."""
    points = sum(p for p, _ in findings)
    return {"kind": kind, "value": value, "risk": "high" if points >= 3 else "medium" if points else "none found",
            "reasons": [r for _, r in findings]}


def check_url(raw):
    raw = raw.rstrip(".,;:)!?")
    try:
        parts = urlsplit(raw if "://" in raw else "//" + raw)
        host = (parts.hostname or "").rstrip(".")
    except ValueError:
        return _result("link", raw, [(2, "The link is malformed.")])
    f = []
    try:
        ipaddress.ip_address(host)
        f.append((3, "Uses a bare IP address instead of a website name."))
    except ValueError:
        pass
    if "@" in parts.netloc:
        f.append((3, "Has an '@' in the address, which can hide the real destination."))
    if "xn--" in host or not host.isascii():
        f.append((3, "Uses look-alike international characters in the name."))
    if host in SHORTENERS:
        f.append((2, "Shortened link: the real destination is hidden."))
    official = _is_official(host)
    labels = host.split(".")
    if not official and host not in SHORTENERS:
        if labels[-1] in ODD_TLDS:
            f.append((2, f"Unusual ending '.{labels[-1]}'."))
        tokens = re.split(r"[.\-_]", host)
        swapped = [t.translate(str.maketrans("0135", "oies")) for t in tokens]
        for brand in BRANDS:
            hit = any(t == brand or (len(brand) >= 4 and brand in t) for t in tokens + swapped)
            near = len(brand) >= 5 and any(abs(len(t) - len(brand)) <= 1 and _distance(t, brand) == 1 for t in tokens)
            if hit or near:
                f.append((3, f"Looks like '{brand}' but is not one of its known domains."))
                break
        if host.count("-") >= 2 or len(labels) >= 5:
            f.append((1, "Unusually complicated website name."))
        if re.search(r"(kyc|verify|login|reward|update|secure|claim|wallet)", host):
            f.append((1, "The name uses bait words such as verify, KYC or reward."))
    if parts.scheme == "http" and not official:
        f.append((1, "Not encrypted (http)."))
    if parts.path.lower().endswith(".apk"):
        f.append((3, "Downloads an Android app file (APK) from outside the app store."))
    return _result("link", raw, f)


def check_upi(value):
    name, handle = value.lower().rsplit("@", 1)
    f = []
    if handle not in UPI_HANDLES:
        f.append((1, f"'@{handle}' is not in this tool's list of common UPI handles. Check it carefully."))
    if any(w in name for w in BAIT):
        f.append((3, "The ID uses words like support, refund or KYC. Personal IDs can be named anything."))
    return _result("upi id", value, f)


def check_phone(value):
    digits = re.sub(r"\D", "", value)
    f = []
    if value.strip().startswith("+") and not value.strip().startswith("+91"):
        f.append((3, "International number. Be careful if it claims to be an Indian bank or office."))
    elif len(digits) in (10, 12) and digits[-10] in "6789":
        f.append((1, "Ordinary mobile number. Do not treat it as a bank or government line without checking."))
    return _result("phone", value.strip(), f)


def inspect(text):
    out, seen = [], set()

    def add(item):
        if item["value"] not in seen:
            seen.add(item["value"])
            out.append(item)

    # Full URLs first: "https://bank.com@evil.top" must not be mistaken for an email address.
    for m in re.finditer(r"(?i)\bhttps?://[^\s<>\"']+", text):
        add(check_url(m.group()))
    rest = re.sub(r"(?i)\bhttps?://[^\s<>\"']+", " ", text)
    rest = EMAIL_RE.sub(" ", rest)
    for m in UPI_RE.finditer(rest):
        add(check_upi(m.group()))
    rest = UPI_RE.sub(" ", rest)
    for m in URL_RE.finditer(rest):
        add(check_url(m.group()))
    for m in re.finditer(r"\+(?!91)\d[\d\s-]{8,15}\d", rest):
        add(check_phone(m.group()))
    for m in PHONE_RE.finditer(rest):
        add(check_phone(m.group()))
    return out[:15]
