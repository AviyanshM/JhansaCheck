"""Combine model, rules and link checks into one result. Author: Aviyansh Manchanda."""
from . import links, signs

SEVERE = {"secret", "remote", "receive_pin", "pay_first", "secrecy"}


def analyse(clf, text):
    prob, vec = clf.score(text)
    found = signs.find(text)
    items = links.inspect(text)
    bad_link = any(i["risk"] == "high" for i in items)
    level = 2 if prob >= clf.high else 1 if prob >= clf.low else 0
    if bad_link or any(s["key"] in SEVERE for s in found) or len(found) >= 3:
        level = max(level, 1)
    if level == 1 and bad_link and found:
        level = 2
    verdict = ("no warning signs found", "suspicious", "likely scam")[level]
    return {
        "verdict": verdict,
        "score": round(prob, 3),
        "scam_type": clf.scam_type(text) if level else None,
        "warning_signs": found,
        "words": clf.explain_words(text, vec) if level else [],
        "identifiers": items,
    }
