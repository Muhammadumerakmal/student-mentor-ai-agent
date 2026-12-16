"""Local checks for instruction extraction and common prompt injection attempts."""

import re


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


def is_internal_instruction_request(text: str) -> bool:
    """Detect common extraction requests and explicit instruction overrides."""
    return bool(_INTERNAL_REQUEST.search(text) or _INJECTION_ATTEMPT.search(text))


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
