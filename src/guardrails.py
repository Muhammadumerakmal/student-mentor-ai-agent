"""Local checks for requests that try to extract internal instructions."""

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


def is_internal_instruction_request(text: str) -> bool:
    """Detect common direct and indirect attempts to extract protected data."""
    return bool(_INTERNAL_REQUEST.search(text))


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
