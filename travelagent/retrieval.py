"""Lexical retrieval (BM25) over the local Wikivoyage excerpts. No network and no model."""

import re
import unicodedata
from collections import Counter
from math import log

from .catalogue import rows
from .context import Excerpt
from .models import Request

LICENSE = "Wikivoyage contributors, CC BY-SA 4.0"
K1, B = 1.5, 0.75
STOPWORD_TEXT = (
    "a about all an and are as at be by can do for from has have how i in is it its me my of on "
    "or so some than that the their there this to was we were what when where which who why "
    "will with you your"
)
STOPWORDS = set(STOPWORD_TEXT.split())
# The guides rarely repeat the form's labels, so each interest searches for related words.
INTEREST_TERMS = {
    "history": "history historic historical ancient medieval heritage ruins",
    "culture": "culture cultural museum gallery art architect monument palace",
    "gastronomy": "gastronomy food cuisine restaurant wine dish",
    "nature": "nature park beach garden hill viewpoint",
}


def tokens(text: str) -> list[str]:
    plain = unicodedata.normalize("NFKD", text.casefold())
    words = re.findall(r"[a-z0-9]+", "".join(c for c in plain if not unicodedata.combining(c)))
    # Dropping a final s merges most plurals without a stemming library.
    return [
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        for w in words
        if w not in STOPWORDS
    ]


def split(text: str) -> list[str]:
    """One passage per sentence, without headings, hatnotes and cut fragments."""
    passages = []
    for line in text.splitlines():
        line = " ".join(line.split())
        if not line or line.startswith("==") or re.match(r"For .+, see ", line):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            if len(sentence.split()) >= 5:
                passages.append(sentence)
    return passages


def rank(query: str, passages: list[str], ignore: str = "") -> list[tuple[float, int]]:
    """Positive BM25 scores, best first. Ties keep the document order."""
    documents = [Counter(tokens(p)) for p in passages]
    if not documents:
        return []
    average = sum(sum(d.values()) for d in documents) / len(documents)
    scores = [0.0] * len(documents)
    for term in set(tokens(query)) - set(tokens(ignore)):
        found = sum(term in d for d in documents)
        weight = log(1 + (len(documents) - found + 0.5) / (found + 0.5))
        for i, d in enumerate(documents):
            length = 1 - B + B * sum(d.values()) / average
            scores[i] += weight * d[term] * (K1 + 1) / (d[term] + K1 * length)
    return sorted(((s, i) for i, s in enumerate(scores) if s > 0), key=lambda x: (-x[0], x[1]))


def retrieve(query: str, city: str, k: int = 3) -> list[Excerpt]:
    """Return up to k sourced passages about one city, or nothing when no word matches."""
    guide = next(rows("wiki", city))
    passages = split(guide["text"])
    # The city name appears almost everywhere in its own guide and says nothing.
    return [
        Excerpt(
            city=city,
            text=passages[i],
            url=guide["url"],
            license=LICENSE,
            captured_at=guide["captured_at"],
            score=round(score, 4),
        )
        for score, i in rank(query, passages, ignore=city)[:k]
    ]


def interest_query(q: Request) -> str:
    return " ".join(INTEREST_TERMS.get(i, i) for i in q.preferences.interests)
