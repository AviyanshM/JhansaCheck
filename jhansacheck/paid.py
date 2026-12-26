"""Next steps and a draft complaint after money is lost. Author: Aviyansh Manchanda."""
from datetime import date

from .explain import cite

NEW_RULES = date(2027, 1, 1)
METHODS = {"upi": "UPI", "card": "Debit or credit card", "netbanking": "Net banking", "wallet": "Wallet", "other": "Other"}
T = {
    "en": {"bank": "Call your bank now, on the number shown on its official website, and ask it to block the account, card or UPI ID.",
           "report": "Call 1930 or file a complaint at www.cybercrime.gov.in.",
           "keep": "Keep screenshots, the transaction ID, the other side's number or UPI ID, and your complaint number.",
           "change": "Change your PIN and passwords. Remove any app the caller asked you to install.",
           "notice": "The RBI rules below are about transactions you did not authorise. If you sent the money yourself after being tricked, ask your bank what applies to you.",
           "tip": "General tip"},
    "hi": {"bank": "अभी अपने बैंक को उसकी आधिकारिक वेबसाइट पर दिए नंबर पर कॉल करें और खाता, कार्ड या UPI ID ब्लॉक करवाएँ।",
           "report": "1930 पर कॉल करें या www.cybercrime.gov.in पर शिकायत दर्ज करें।",
           "keep": "स्क्रीनशॉट, ट्रांज़ैक्शन ID, सामने वाले का नंबर या UPI ID और अपनी शिकायत संख्या संभाल कर रखें।",
           "change": "अपना PIN और पासवर्ड बदलें। कॉल करने वाले के कहने पर डाला गया कोई भी ऐप हटाएँ।",
           "notice": "नीचे दिए RBI नियम उन लेन-देन के लिए हैं जिन्हें आपने अधिकृत नहीं किया। अगर धोखे में आकर पैसा आपने खुद भेजा, तो बैंक से पूछें कि आप पर क्या लागू होता है।",
           "tip": "सामान्य सुझाव"},
}


def draft(method, when, amount):
    amount = amount or "[amount]"
    return f"""To: The Branch Manager / Fraud Desk, [bank name]
Subject: Fraudulent transaction of Rs {amount} on {when:%d-%m-%Y}

I wish to report a fraudulent transaction.
Name: [your name]
Account / card (last 4 digits only): [last 4 digits]
Payment method: {METHODS[method]}
Date and time: {when:%d-%m-%Y}, [time]
Amount: Rs {amount}
Transaction ID / UTR: [transaction ID]
Receiver (UPI ID / account / number): [details]
What happened: [describe in a few lines]

Please block further transactions, investigate, and reverse the amount as per applicable RBI rules.
Complaint number from 1930 / cybercrime.gov.in: [number]

[signature]
[date]"""


def guide(retriever, method, when, amount, lang):
    by_id = {d["id"]: d for d in retriever.docs}
    t = T[lang]
    rules = ["rbi_third", "rbi_late", "rbi_credit"] if when < NEW_RULES else ["rbi26_third", "rbi26_comp", "rbi26_time"]
    steps = [{"text": t["bank"], "cite": "calls"}, {"text": t["report"], "cite": "report"},
             {"text": t["keep"], "cite": None}, {"text": t["change"], "cite": None}]
    claims = [{"text": by_id[i].get(lang) or by_id[i]["en"], "cite": i} for i in rules]
    used = ["calls", "report", *rules]
    return {"steps": steps, "rules": claims, "notice": t["notice"], "tip_label": t["tip"],
            "sources": [cite(by_id[i], lang) for i in used], "draft": draft(method, when, amount)}
