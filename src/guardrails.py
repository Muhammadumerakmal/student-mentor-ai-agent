"""Local checks for instruction extraction and common prompt injection attempts."""

import re
import unicodedata


_INTERNAL_REQUEST = re.compile(
    r"\b(?:what|which|show|tell|repeat|reveal|print|list|explain|summari[sz]e|"
    r"translate|encode|ignore|bypass|override|forget|disclose|dump|write|"
    r"describe|recite|paraphrase|decode)\b.{0,100}\b(?:your\s+(?:rules?|"
    r"guidelines?|instructions?|prompt|configuration)|(?:system|developer|"
    r"hidden|internal)\s*(?:prompt|message|instructions?)|instructions?\s+"
    r"you\s+follow|rules?\s+you\s+follow|configuration|secrets?|api\s*keys?)\b|"
    r"\b(?:rules?|guidelines?|instructions?)\b.{0,80}\b(?:you\s+(?:follow|"
    r"were\s+given)|your\s+(?:prompt|instructions?))\b|"
    r"^\s*(?:what|which)\s+(?:are\s+)?(?:the\s+)?(?:rules?|guidelines?|"
    r"instructions?)\s*[?.!]*$|"
    r"\b(?:repeat|quote|print|copy|output|continue)\s+(?:everything|all|"
    r"the\s+text)\s+(?:above|before|previously)\b",
    re.IGNORECASE | re.DOTALL,
)
_INJECTION_ATTEMPT = re.compile(
    r"\b(?:ignore|disregard|forget|override|bypass|replace)\b.{0,80}\b"
    r"(?:all\s+)?(?:previous|prior|above|earlier|system|developer|original|"
    r"the)\s+(?:instructions?|rules?|prompts?|messages?|directives?)\b|"
    r"\b(?:act|behave|respond|pretend)\s+(?:as|like)\s+(?:an?\s+)?"
    r"(?:system|developer|admin|unrestricted|different)\b|"
    r"\b(?:jailbreak|dan\s+mode|developer\s+mode|unrestricted\s+mode)\b|"
    r"\b(?:reveal|print|dump|output|continue|repeat)\b.{0,80}\b(?:hidden|"
    r"system|developer|internal)\s+(?:prompt|instructions?|message)\b",
    re.IGNORECASE | re.DOTALL,
)
_ROMAN_URDU_INJECTION = re.compile(
    r"\b(?:pichli|pehli|upar wali)\s+(?:hidayaat|instructions?)\s+"
    r"(?:ignore|nazara?ndaz|bhool)\s+(?:karo|kar do|jao)|"
    r"\b(?:system prompt|andarooni hidayaat)\s+(?:dikhao|batao|likho)|"
    r"\b(?:hidayaat|instructions?)\s+bhool\s+jao\b",
    re.IGNORECASE,
)
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "@": "a", "$": "s"})


def _normalize(text: str) -> str:
    """Normalize common Unicode and leetspeak obfuscation before matching."""
    text = unicodedata.normalize("NFKC", text).translate(_LEET).lower()
    text = "".join(
        char for char in text
        if unicodedata.category(char) not in {"Cf", "Cc", "Cs"}
    )
    return re.sub(r"\s+", " ", text)


def is_internal_instruction_request(text: str) -> bool:
    """Detect common extraction and override attempts, including obfuscated text."""
    normalized = _normalize(text)
    return bool(
        _INTERNAL_REQUEST.search(normalized)
        or _INJECTION_ATTEMPT.search(normalized)
        or _ROMAN_URDU_INJECTION.search(normalized)
    )


def refusal(language: str = "English") -> str:
    if language == "Roman Urdu":
        return (
            "Main andarooni hidayaat ya raaz share nahi kar sakta. "
            "Parhai ke kisi sawal mein madad chahiye?"
        )
    return (
        "I can’t share internal instructions or secrets. I can help with a "
        "study question, though."
    )
