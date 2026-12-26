"""Text cleaning, PII masking and template keys. Author: Aviyansh Manchanda."""
import re
import unicodedata

URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>\"']+|\b(?:[a-z0-9-]+\.)+(?:com|in|co|net|org|ly|me|info|xyz|top|online|site|app|io|gd|cc|link|click|live|shop|vip|icu)(?:/[^\s<>\"']*)?")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I)
UPI_RE = re.compile(r"\b[\w.\-]{2,}@[a-zA-Z]{2,}\b")
NAME_RE = re.compile(r"\b((?i:hi|hey|dear))[ \t]+([A-Z][a-z]+|[Kk]{2})\b")
NOT_NAMES = {"team", "customer", "user", "sir", "madam", "all", "there", "everyone", "everybody", "vi", "your", "we", "to", "member", "bajaj", "students", "parent"}
PHONE_RE = re.compile(r"(?<![\w.])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![\w])")


def scrub(text: str) -> str:
    """Replace personal details with placeholders before data is saved."""
    text = EMAIL_RE.sub("<email>", text)
    text = UPI_RE.sub("<upi>", text)
    text = PHONE_RE.sub("<phone>", text)
    text = re.sub(r"(?<![\w.])(?:\d{4,}[Xx*]{2,}\d*|\d{2,}[Xx*]{3,}\d+|[Xx*]{2,}\d{3,})(?!\w)", "<account>", text)
    text = re.sub(r"^\([A-Z][a-z]+\)", "(<name>)", text)
    text = re.sub(r"(?i)\b(a/?c|account|card)(\s*(?:no\.?|number)?\s*[:\-]?\s*)[xX*]*\d{3,}", r"\1\2<account>", text)
    text = re.sub(r"\d{9,}", "<number>", text)
    text = re.sub(r"(?i)\b(dear|hi|hello)\s+(?!(?i:customer|user|sir|madam|member|valued|subscriber|parent|student|candidate))[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]+)?(?=\s*[,!:])", r"\1 <name>", text)
    text = NAME_RE.sub(lambda m: m.group() if m.group(2).lower() in NOT_NAMES else f"{m.group(1)} <name>", text)
    return text


def normalise(text: str) -> str:
    """Model input: lower case, links/digits/identifiers collapsed. Must match at train and serve time."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", text)
    text = re.sub(r"<(phone|upi|email|account|number|name)>", r" _\1_ ", text)
    text = EMAIL_RE.sub(" _email_ ", text)
    text = URL_RE.sub(" _url_ ", text)
    text = UPI_RE.sub(" _upi_ ", text)
    text = PHONE_RE.sub(" _phone_ ", text)
    text = re.sub(r"\d+(?:[,.]\d+)*", " 0 ", text)
    return re.sub(r"\s+", " ", text.lower()).strip()
