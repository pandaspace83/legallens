"""What kind of document is this, and a question that says "the document" said in the document's own word (DT-6.7).

The reranker scores "in the document" low against every passage, because no passage talks about a document. The
same question that says "in this policy" scores about ten times higher. The lawyer never has to say which kind of
document it is: the kind is read from the document's file name and its first words, and only the text used to search
changes. The answer model still reads the question as typed.
"""

import re
from collections.abc import Iterable

# The word as it appears in a title or file name, and the word to search with. The file name is read first, then
# the start of the text; in each, the first of these words wins.
_KINDS = {
    "policy": "policy",
    "agreement": "agreement",
    "contract": "contract",
    "lease": "lease",
    "letter": "letter",
    "e-mail": "email",
    "email": "email",
    "invoice": "invoice",
    "opinion": "opinion",
    "complaint": "complaint",
    "motion": "motion",
    "brief": "brief",
    "order": "order",
    "deed": "deed",
    "statement": "statement",
    "report": "report",
    "memorandum": "memo",
    "memo": "memo",
    "subpoena": "subpoena",
    "settlement": "settlement",
}
_KIND_WORD = re.compile(
    r"(?<![a-z])(" + "|".join(sorted(map(re.escape, _KINDS), key=len, reverse=True)) + r")s?(?![a-z])"
)
TITLE_CHARS = 400

# "the document", "this file", "my attachment": a question that points at the document without naming it. Plural
# forms ("the documents") are left alone: they say there is more than one.
_GENERIC = re.compile(
    r"\b(?:the|this|that|my|our|attached|uploaded)\s+(?:document|file|attachment|pdf|paper|upload)\b", re.I
)


def kind_of(filename: str, opening: str = "") -> str | None:
    """The kind of one document, from its file name first and then the start of its text; None if neither says."""
    name = re.sub(r"[_\-.]+", " ", filename.lower())
    for source in (name, opening[:TITLE_CHARS].lower()):
        match = _KIND_WORD.search(source)
        if match:
            return _KINDS[match.group(1)]
    return None


def shared_kind(kinds: Iterable[str | None]) -> str | None:
    """The one kind every document in scope has; None when they differ or any is unknown."""
    found = set(kinds)
    return found.pop() if len(found) == 1 and None not in found else None


def name_the_document(question: str, kind: str | None) -> str:
    """The question with "the document" or "this file" said as "the policy" (or whichever kind it is)."""
    if not kind:
        return question
    return _GENERIC.sub(f"the {kind}", question)
