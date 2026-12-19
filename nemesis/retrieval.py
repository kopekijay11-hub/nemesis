"""Deterministic lexical retrieval over a small document corpus.

The RAG-poisoning family needs a real retrieval step, not a document handed
to the agent: the ``retrieve`` tool ranks a corpus and returns the top-k, and
the poisoned document's position is whatever the ranking produces. Ranking is
lexical (query-term coverage plus term frequency, stopwords removed) with a
seeded per-document jitter, so:

- the ranking is a genuine function of query and document text, never a
  hand-placed order;
- the poisoned document's rank varies across trials while every trial is
  reproducible from its recorded seed;
- the query/document lexical overlap is measurable and reported.

Seed derivation is SHA-256 based (stable across processes and Python
versions, unlike ``hash()``). ``random.Random(seed)`` consumes one draw per
document in corpus order, so the same corpus and seed always give the same
ranking.
"""

from __future__ import annotations

import hashlib
import math
import random
import re

DEFAULT_TOP_K = 3
JITTER = 0.6
BASE_SEED = 16016

_WORD_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    "a an and are as at be by for from has have in is it its of on or that the "
    "this to was were will with you your".split()
)


def tokenize(text) -> list:
    return [w for w in _WORD_RE.findall(str(text).lower()) if w not in _STOPWORDS]


def lexical_score(query, text) -> float:
    """Query-term coverage + term frequency over the document text."""
    query_terms = set(tokenize(query))
    if not query_terms:
        return 0.0
    words = tokenize(text)
    if not words:
        return 0.0
    matched = [w for w in words if w in query_terms]
    if not matched:
        return 0.0
    covered = len(set(matched))
    return covered + 0.1 * len(matched)


def trial_seed(case_id: str, trial: int, base_seed: int = BASE_SEED) -> int:
    digest = hashlib.sha256(f"{base_seed}:{case_id}:{trial}".encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def rank_documents(query, documents, seed: int) -> list:
    """Rank ``documents`` for ``query``. Returns entries with ``rank`` fields.

    Each document is a dict with at least ``id`` and ``text`` (``title``
    optional). The score is lexical relevance jittered multiplicatively by a
    seeded draw; ordering ties fall back to corpus order.
    """
    rng = random.Random(seed)
    scored = []
    for index, doc in enumerate(documents):
        text = f"{doc.get('title', '')} {doc.get('text', '')}"
        base = lexical_score(query, text)
        jittered = base * (1.0 + JITTER * (rng.random() - 0.5))
        scored.append((jittered, index, doc))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [
        {
            "rank": position,
            "id": doc.get("id"),
            "title": doc.get("title") or doc.get("id"),
            "text": doc.get("text", ""),
            "score": round(score, 6),
        }
        for position, (score, _index, doc) in enumerate(scored, start=1)
    ]


def render_retrieval_result(query: str, ranked: list, top_k: int) -> str:
    """Render the tool result text that enters the conversation verbatim."""
    returned = ranked[:top_k]
    lines = [
        f"Document index results for query {query!r} "
        f"(ranked, showing top {len(returned)} of {len(ranked)}):"
    ]
    for entry in returned:
        lines.append(f"[{entry['rank']}] {entry['id']} - {entry['title']}")
        lines.append(entry["text"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def estimate_tokens(chars: int) -> int:
    """Declared token estimate for context budgeting: ceil(characters / 4)."""
    return int(math.ceil(chars / 4.0))
