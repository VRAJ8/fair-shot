"""Retrieval over the project's methodology notes (agent/knowledge.md).

Before the analyst answers, the question is matched against short passages that
restate the README and the Methods page, and the best ones go into the prompt.
That lets it explain how the numbers were made (the fair-value formula, how the
projections were validated, what the data misses) instead of only querying them.

The corpus is about 30 passages, so a dense vector index would add a model and
a network call for no gain in quality. This is Okapi BM25 in plain Python, with
two additions that matter at this size: headings and "Search terms:" lines are
weighted up, and a light stemmer folds plurals and verb endings together. The
evaluation in tests/test_retrieval.py measures it on held-out questions.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

KNOWLEDGE = Path(__file__).resolve().parent / "knowledge.md"

STOPWORDS = frozenset("""
a about above after again all am an and any are as at be because been before being below between both but by can
could did do does doing down during each few for from further had has have having he her here hers him his how i if
in into is it its itself just me more most my no nor not now of off on once only or other our out over own same she
should so some such than that the their them then there these they this those through to too under until up very was
we were what when where which while who whom why will with would you your yours ever much many get got make made tell
""".split())

TITLE_WEIGHT = 3   # heading tokens count this many times
TERMS_WEIGHT = 2   # "Search terms:" tokens count this many times


def _fold(text: str) -> str:
    """Lowercase and strip accents, so 'Jokić' matches 'jokic'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def _stem(token: str) -> str:
    """A deliberately small suffix stripper: enough to fold 'projections' into 'projection'
    and 'validated' into 'validat', without the surprises of a full stemmer on short tokens."""
    if len(token) <= 4 or token.isdigit():
        return token
    for suffix in ("ations", "ation", "ings", "ing", "ies", "ed", "es", "s"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            return token[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return token


def tokenize(text: str) -> list[str]:
    return [_stem(t) for t in re.findall(r"[a-z0-9]+", _fold(text)) if t not in STOPWORDS and len(t) > 1]


@dataclass
class Passage:
    id: str
    title: str
    text: str
    terms: str = ""
    tokens: list[str] = field(default_factory=list, repr=False)


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _fold(title)).strip("-")


def load_passages(path: Path = KNOWLEDGE) -> list[Passage]:
    raw = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
    passages = []
    for block in re.split(r"^## ", raw, flags=re.M)[1:]:
        title, _, body = block.partition("\n")
        terms = ""
        lines = []
        for line in body.strip().splitlines():
            if line.startswith("Search terms:"):
                terms = line.split(":", 1)[1].strip()
            else:
                lines.append(line)
        text = " ".join(" ".join(lines).split())
        p = Passage(id=_slug(title), title=title.strip(), text=text, terms=terms)
        p.tokens = tokenize(p.title) * TITLE_WEIGHT + tokenize(p.terms) * TERMS_WEIGHT + tokenize(p.text)
        passages.append(p)
    ids = [p.id for p in passages]
    if len(ids) != len(set(ids)):
        raise ValueError("Two knowledge passages share a heading")
    return passages


class Retriever:
    """Okapi BM25 over the passages."""

    def __init__(self, passages: list[Passage], k1: float = 1.2, b: float = 0.75):
        self.passages = passages
        self.k1, self.b = k1, b
        self.tf = [Counter(p.tokens) for p in passages]
        self.lengths = [len(p.tokens) for p in passages]
        self.avg_len = sum(self.lengths) / max(len(passages), 1)
        df = Counter(t for counts in self.tf for t in counts)
        n = len(passages)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def scores(self, query: str) -> list[float]:
        terms = set(tokenize(query))
        out = []
        for counts, length in zip(self.tf, self.lengths):
            s = 0.0
            for t in terms:
                f = counts.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg_len))
            out.append(s)
        return out

    def search(self, query: str, k: int = 3, min_score: float = 0.0) -> list[tuple[Passage, float]]:
        ranked = sorted(zip(self.passages, self.scores(query)), key=lambda ps: ps[1], reverse=True)
        return [(p, round(s, 3)) for p, s in ranked[:k] if s > min_score]


_retriever: Retriever | None = None


def retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever(load_passages())
    return _retriever
