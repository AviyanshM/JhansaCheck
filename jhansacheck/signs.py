"""Plain warning signs found by rules (English, Hinglish, Hindi). Author: Aviyansh Manchanda."""
import re

NEG = r"(?<!do not )(?<!never )(?<!don't )"
RULES = [
    ("urgency", "Pressures you to act quickly.", r"immediately|urgent|today|tonight|within \d+|turant|jaldi|abhi\b|aaj (raat|hi)|तुरंत|आज रात|अभी"),
    ("threat", "Threatens blocking, disconnection or arrest.", r"block(ed)?\b|suspend|disconnect|deactivat|frozen|freeze|arrest|warrant|band ho|kat jayega|बंद हो|गिरफ्तार|काट"),
    ("secret", "Asks you to share or enter an OTP, PIN or CVV.", NEG + r"(share|send|tell|forward|reply with|enter)\b[^.]{0,30}\b(otp|pin|cvv|code)|(otp|pin|cvv)\b[^.]{0,20}(batao|bataiye|batayein|daal|dalein|daliye|bhej)|(ओटीपी|पिन)[^।.]{0,20}(बताएं|बताइए|डालें|भेजें)"),
    ("pay_first", "Asks for a fee or deposit before you get something.", r"(registration|processing|delivery|security|redelivery|joining)\s*(fee|charge|amount|deposit)|fee\b[^.]{0,15}(jama|bhar|bhej)|शुल्क|टैक्स"),
    ("reward", "Promises a prize, cashback or easy money.", r"lottery|you (have )?won|winner|prize|lucky draw|earn (up to )?(rs\.?\s*)?\d|guaranteed|bonus|jeet[ai]|inaam|kamaye|लॉटरी|इनाम|कमाएँ"),
    ("secrecy", "Asks you to keep it secret or stay on the call.", r"do not tell|don't tell|do not call|mat batana|mat kaatna|stay on|किसी को मत"),
    ("remote", "Asks you to install an app or share your screen.", r"anydesk|teamviewer|quicksupport|screen share|\.apk|app download|download (our )?apk"),
    ("receive_pin", "Mentions entering a PIN or approving a request to receive money.", r"(receive|refund|cashback)[^.]{0,40}\b(pin|approve|accept|scan)|(approve|accept|scan|pin)\b[^.]{0,40}\b(receive|refund|credit it)"),
]


def find(text):
    out = []
    for key, message, pattern in RULES:
        m = re.search(pattern, text, re.I)
        if m:
            out.append({"key": key, "message": message, "matched": m.group()[:60]})
    return out
