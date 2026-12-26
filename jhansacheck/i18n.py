"""Hindi text for verdicts, warning signs and link findings. Author: Aviyansh Manchanda."""
import re

VERDICT = {"likely scam": "संभवतः धोखाधड़ी", "suspicious": "संदिग्ध", "no warning signs found": "कोई चेतावनी संकेत नहीं मिला"}
TYPE = {"kyc": "KYC / खाता अपडेट", "upi_collect": "UPI कलेक्ट अनुरोध", "job": "नकली नौकरी", "lottery": "लॉटरी / इनाम",
        "parcel_arrest": "पार्सल या 'डिजिटल अरेस्ट'", "loan_app": "लोन ऐप", "otp": "OTP चोरी", "other": "अन्य"}
SIGNS = {"urgency": "जल्दी करने का दबाव डालता है।", "threat": "खाता बंद, बिजली कटने या गिरफ्तारी की धमकी देता है।",
         "secret": "OTP, PIN या CVV बताने या डालने को कहता है।", "pay_first": "कुछ मिलने से पहले शुल्क या जमा राशि माँगता है।",
         "reward": "इनाम, कैशबैक या आसान कमाई का वादा करता है।", "secrecy": "बात गुप्त रखने या कॉल पर बने रहने को कहता है।",
         "remote": "ऐप इंस्टॉल करने या स्क्रीन साझा करने को कहता है।", "receive_pin": "पैसे पाने के लिए PIN डालने या अनुरोध स्वीकार करने की बात करता है।"}
LINKS = [
    ("The link is malformed.", "लिंक गलत ढंग से बना है।"),
    ("Uses a bare IP address instead of a website name.", "वेबसाइट के नाम की जगह सीधा IP पता है।"),
    ("Has an '@' in the address, which can hide the real destination.", "पते में '@' है, जिससे असली मंज़िल छिप सकती है।"),
    ("Uses look-alike international characters in the name.", "नाम में मिलते-जुलते दिखने वाले विदेशी अक्षर हैं।"),
    ("Shortened link: the real destination is hidden.", "छोटा किया गया लिंक: असली मंज़िल छिपी है।"),
    (r"Unusual ending '(.+)'\.", "असामान्य अंत '{0}'।"),
    (r"Looks like '(.+)' but is not one of its known domains\.", "'{0}' जैसा दिखता है पर उसका ज्ञात डोमेन नहीं है।"),
    ("Unusually complicated website name.", "वेबसाइट का नाम असामान्य रूप से उलझा है।"),
    ("The name uses bait words such as verify, KYC or reward.", "नाम में verify, KYC या reward जैसे लुभाने वाले शब्द हैं।"),
    ("Not encrypted (http).", "एन्क्रिप्टेड नहीं है (http)।"),
    ("Downloads an Android app file (APK) from outside the app store.", "ऐप स्टोर के बाहर से Android ऐप फ़ाइल (APK) डाउनलोड करता है।"),
    (r"'(.+)' is not in this tool's list of common UPI handles\. Check it carefully\.", "'{0}' इस टूल की आम UPI हैंडल सूची में नहीं है। ध्यान से जाँचें।"),
    ("The ID uses words like support, refund or KYC. Personal IDs can be named anything.", "ID में support, refund या KYC जैसे शब्द हैं। निजी ID का नाम कुछ भी रखा जा सकता है।"),
    ("International number. Be careful if it claims to be an Indian bank or office.", "विदेशी नंबर है। ऐसे नंबर से आए बैंक या पुलिस के दावे पर भरोसा न करें।"),
    ("Ordinary mobile number. Do not treat it as a bank or government line without checking.", "साधारण मोबाइल नंबर। जाँचे बिना इसे बैंक या सरकारी लाइन न मानें।"),
]


def reason(text):
    for pattern, hindi in LINKS:
        m = re.fullmatch(pattern if "(.+)" in pattern else re.escape(pattern), text)
        if m:
            return hindi.format(*m.groups())
    return text


def localise(result, lang):
    """Add display labels; translate messages when lang is 'hi'."""
    result["verdict_label"] = VERDICT[result["verdict"]] if lang == "hi" else result["verdict"].capitalize()
    kind = result.get("scam_type")
    if lang == "hi":
        result["type_label"] = TYPE.get(kind, kind)
        for sign in result["warning_signs"]:
            sign["message"] = SIGNS[sign["key"]]
        for item in result["identifiers"]:
            item["reasons"] = [reason(r) for r in item["reasons"]]
    else:
        result["type_label"] = {"kyc": "KYC / account update", "upi_collect": "UPI collect request", "job": "Fake job",
                                "lottery": "Lottery or prize", "parcel_arrest": "Parcel or digital arrest",
                                "loan_app": "Loan app", "otp": "OTP theft", "other": "Other"}.get(kind, kind)
    return result
