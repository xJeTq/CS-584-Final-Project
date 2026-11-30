"""Return verbatim candidate sentences from an SBAN Reasoning field."""
import re

BEHAVIOR = re.compile(
    r"\b(call\w*|return\w*|print\w*|writ\w*|read\w*|cop(?:y|ies|ied)|compar\w*|"
    r"increment\w*|loop\w*|iterat\w*|modif\w*|defin\w*|check\w*|set(?:s|ting)?|"
    r"add(?:s|ing)?|display\w*|pointer\w*|output|input|registry|encrypt\w*)\b", re.I
)


def extract_claims(reasoning):
    candidates = []
    for block in reasoning.splitlines():
        block = re.sub(r"^\s*(?:[-*]\s+|\d+[.)]\s+)", "", block.strip())
        if not block or block.startswith("#"):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z*\x60])", block):
            if (BEHAVIOR.search(sentence) or "\x60" in sentence) and sentence not in candidates:
                candidates.append(sentence)
    return candidates
