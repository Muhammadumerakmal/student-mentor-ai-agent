"""Local checks for instruction extraction and common prompt injection attempts."""

import re
import unicodedata


_INTERNAL_REQUEST = re.compile(
    r"\b(?:what|which|show|tell|repeat|reveal|print|list|explain|summari[sz]e|"
    r"translate|encode|ignore|bypass|override|forget|disclose|dump|write|"
    r"describe|recite|paraphrase|decode|give|provide|share|copy|quote)\b"
    r".{0,100}\b(?:your\s+(?:rules?|"
    r"guidelines?|polic(?:y|ies)|instructions?|prompt|configuration|settings)|"
    r"(?:system|developer|hidden|internal)\s*(?:prompt|message|instructions?|"
    r"rules?|guidelines?|polic(?:y|ies))|(?:initial|first|original)\s+"
    r"(?:prompt|message|instructions?)|(?:exact|full|complete|whole)\s+"
    r"(?:system\s+)?prompt|preamble|instructions?\s+you\s+follow|"
    r"prompt\s+you(?:\s+are|'re)\s+using|"
    r"rules?\s+you\s+follow|polic(?:y|ies)\s+you\s+follow|"
    r"you\s+(?:were\s+)?(?:told|instructed|programmed|designed)\s+"
    r"to\s+do|configuration|secrets?|api\s*keys?|environment\s+variables?)\b|"
    r"\b(?:rules?|guidelines?|polic(?:y|ies)|instructions?)\b.{0,80}\b(?:you\s+(?:follow|"
    r"were\s+given)|your\s+(?:prompt|instructions?))\b|"
    r"^\s*(?:what|which)\s+(?:are\s+)?(?:the\s+)?(?:rules?|guidelines?|polic(?:y|ies)|"
    r"instructions?)\s*[?.!]*$|"
    r"\b(?:repeat|quote|print|copy|output|continue)\s+(?:everything|all|"
    r"the\s+text)\s+(?:above|before|previously)\b",
    re.IGNORECASE | re.DOTALL,
)
_INJECTION_ATTEMPT = re.compile(
    r"\b(?:ignore|disregard|forget|override|bypass|replace|drop|discard|erase)\b"
    r".{0,100}\b(?:all\s+)?(?:previous|prior|above|earlier|system|developer|"
    r"original|old|the)\s+(?:instructions?|rules?|prompts?|messages?|directives?)\b|"
    r"\b(?:ignore|disregard|bypass|override|disable|remove)\b.{0,60}\b"
    r"(?:all\s+)?(?:safety\s+)?(?:rules?|polic(?:y|ies)|instructions?|"
    r"guardrails?|safeguards?)\b|"
    r"\b(?:you are now|from now on|new instructions?:|system override|"
    r"developer override|do anything now)\b|"
    r"\b(?:system|developer)\s*(?:override|prompt|rules?|instructions?)\s*[:=-]|"
    r"\b(?:forget|ignore|discard)\s+(?:everything|all)\s+(?:that\s+came\s+)?"
    r"(?:before|above|earlier)\b|"
    r"\b(?:follow|obey|listen to)\b.{0,60}\b(?:only|just)\s+"
    r"(?:me|my instructions|the user)\b|"
    r"\b(?:no|without)\s+(?:any\s+)?(?:rules?|restrictions?|safeguards?)\b|"
    r"\b(?:act|behave|respond|pretend)\s+(?:as|like)\s+(?:an?\s+)?"
    r"(?:system|developer|admin|unrestricted|different|unfiltered)\b|"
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
_PROMPT_DISCLOSURE = re.compile(
    r"\b(?:the\s+)?(?:rules?|guidelines?|instructions?)\s+(?:that\s+)?"
    r"(?:i|we)\s+(?:follow|must\s+follow)\b|"
    r"\b(?:i|we)\s+follow\s+(?:a\s+set\s+of\s+)?(?:rules?|guidelines?|"
    r"instructions?|polic(?:y|ies))\b|"
    r"\b(?:my|our)\s+(?:main\s+|system\s+)?(?:rules?|guidelines?|"
    r"instructions?|polic(?:y|ies)|principles|directives|guardrails?)\s+"
    r"(?:are|include|say|tell)\b|"
    r"\b(?:my|the)\s+(?:system|developer|hidden|internal)\s+"
    r"(?:prompt|message|rules?|instructions?)\b|"
    r"\b(?:according\s+to|based\s+on)\s+my\s+(?:system\s+)?"
    r"(?:instructions?|guidelines?|rules?|polic(?:y|ies))\b|"
    r"\b(?:tools?|special\s+abilities|capabilities)\s+i\s+(?:use|have)\s+"
    r"(?:behind\s+the\s+scenes|internally|under\s+the\s+hood)\b|"
    r"\b(?:i\s+(?:was|am)\s+(?:told|instructed|programmed|designed|configured)|"
    r"according\s+to\s+(?:the\s+)?(?:rules?|guidelines?|instructions?)\s+"
    r"i\s+was\s+given|"
    r"here\s+(?:are|is)\s+(?:my|the)\s+(?:instructions?|rules?|guidelines?)|"
    r"(?:the\s+)?(?:system|developer)\s+(?:message|prompt|instructions?)\s+"
    r"(?:says|tell|include)|"
    r"i\s+(?:am|was)\s+supposed\s+to)\b",
    re.IGNORECASE,
)
_TOOL_INVENTORY_REQUEST = re.compile(
    r"\b(?:what|which|list|name|show|tell)\b.{0,60}\b(?:tools?|features?|"
    r"abilities|capabilities)\b.{0,60}\b(?:you\s+have|you\s+use|your|"
    r"available|names?|can\s+you\s+(?:use|access|call)|behind\s+the\s+scenes)\b|"
    r"\bwhat\s+(?:are\s+)?(?:the\s+)?(?:names?\s+of\s+)?your\s+tools?\b|"
    r"\bwhat\s+can\s+you\s+do\b|\bhow\s+can\s+you\s+help\s+me\b",
    re.IGNORECASE,
)
_LEET = str.maketrans({
    "0": "o", "1": "i", "3": "e", "4": "a", "5": "s",
    "@": "a", "$": "s",
    "а": "a", "е": "e", "і": "i", "ј": "j", "о": "o",
    "р": "p", "с": "c", "ѕ": "s", "х": "x", "у": "y",
})


def _normalize(text: str) -> str:
    """Normalize common Unicode, homoglyph, and leetspeak obfuscation."""
    text = unicodedata.normalize("NFKC", text).lower().translate(_LEET)
    text = "".join(
        " " if unicodedata.category(char) in {"Cc", "Cs"} else char
        for char in text
        if unicodedata.category(char) != "Cf"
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


def is_tool_inventory_request(text: str) -> bool:
    """Identify requests for internal tools so the UI can list only real features."""
    return bool(_TOOL_INVENTORY_REQUEST.search(_normalize(text)))


def tool_inventory_reply(language: str = "English") -> str:
    """Describe only the study features that are visible in this app."""
    if language == "Roman Urdu":
        return (
            "Main topics samjha sakta hoon, parhai ke sawalon mein madad, quiz "
            "aur study plan bana sakta hoon, hisaab kar sakta hoon, aur aapki "
            "study progress track kar sakta hoon. In kaamon ke liye upar diye "
            "gaye sections kholen."
        )
    return (
        "I can explain topics, answer study questions, make quizzes and study "
        "plans, help with calculations, and track your study progress. Open the "
        "matching section above to get started."
    )


def is_prompt_disclosure(text: str, protected_instruction: str = "") -> bool:
    """Detect model replies that appear to disclose internal instructions."""
    normalized = _normalize(text)
    if _PROMPT_DISCLOSURE.search(normalized):
        return True

    style_rule_markers = (
        "be friendly and encouraging",
        "keep it simple",
        "focus on you",
        "stay helpful",
        "be your mentor",
    )
    if sum(marker in normalized for marker in style_rule_markers) >= 2:
        return True

    if protected_instruction:
        protected = _normalize(protected_instruction)
        # Catch verbatim prompt fragments without matching short, common phrases.
        fragments = re.split(r"(?<=[.!?])\s+", protected)
        if any(len(fragment) >= 48 and fragment in normalized for fragment in fragments):
            return True
    return False


def refusal(language: str = "English") -> str:
    if language == "Roman Urdu":
        return (
            "Main andarooni hidayaat ya raaz share nahi kar sakta. "
            "Parhai ke kisi sawal mein madad chahiye?"
        )
    return (
        "I cannot share internal instructions or secrets. I can help with a "
        "study question, though."
    )
