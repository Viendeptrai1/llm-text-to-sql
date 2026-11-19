"""Few-shot examples: which solved questions to show the model before the real one.

The pool is the `fit` subset of the same dataset's train split (scripts/make_splits.py):
whole databases that are neither in `tune` nor in dev/test, with broken gold SQL
already left out. Its gold SQL is training data, so showing it is allowed; the gold
SQL of the question being answered is never used.

Two ways to choose k examples per question:

    random    k examples drawn with a seed derived from the question id (reproducible)
    similar   the k pool questions closest to this one by TF-IDF cosine over word
              unigrams and bigrams (question text, in the run's language)

Examples are shown as question (+ external knowledge) and SQL only, without their
schemas, which keeps prompts short (BIRD schemas run to thousands of tokens).
"""

from __future__ import annotations

import math
import random
import re
import threading
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass

from .data import Example, select_examples

SELECTIONS = ("similar", "random")
_WORD = re.compile(r"\w+", re.UNICODE)


def _terms(text: str) -> list[str]:
    words = _WORD.findall(unicodedata.normalize("NFC", text).lower())
    return words + [f"{a} {b}" for a, b in zip(words, words[1:], strict=False)]


@dataclass
class Retriever:
    """TF-IDF over the pool questions, with an inverted index for fast cosine scores."""

    pool: list[Example]

    def __post_init__(self):
        docs = [Counter(_terms(ex.question)) for ex in self.pool]
        df = Counter(t for d in docs for t in d)
        n = len(docs)
        self.idf = {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}
        self.index: dict[str, list[tuple[int, float]]] = defaultdict(list)
        for i, d in enumerate(docs):
            vec = self._weights(d)
            for t, w in vec.items():
                self.index[t].append((i, w))

    def _weights(self, counts: Counter) -> dict[str, float]:
        vec = {t: (1 + math.log(c)) * self.idf.get(t, 0.0) for t, c in counts.items()}
        norm = math.sqrt(sum(w * w for w in vec.values())) or 1.0
        return {t: w / norm for t, w in vec.items() if w}

    def top(self, question: str, k: int, exclude: str | None = None) -> list[Example]:
        """The k most similar pool examples, least similar first (closest next to the task)."""
        scores: dict[int, float] = defaultdict(float)
        for t, w in self._weights(Counter(_terms(question))).items():
            for i, v in self.index.get(t, ()):
                scores[i] += w * v
        ranked = sorted(scores, key=lambda i: (-scores[i], self.pool[i].id))
        best = [self.pool[i] for i in ranked if self.pool[i].id != exclude][:k]
        if len(best) < k:  # nothing in common: fill with the first pool examples
            seen = {ex.id for ex in best} | {exclude}
            best += [ex for ex in self.pool if ex.id not in seen][: k - len(best)]
        return best[::-1]


_LOCK = threading.Lock()
_POOLS: dict[tuple[str, str], tuple[list[Example], Retriever]] = {}


def pool_for(dataset: str, lang: str) -> tuple[list[Example], Retriever]:
    """The `fit` pool of a dataset and its retriever, built once per process."""
    with _LOCK:
        key = (dataset, lang)
        if key not in _POOLS:
            pool = select_examples(
                {"dataset": dataset, "split": "train", "subset": "fit", "lang": lang}
            )
            _POOLS[key] = (pool, Retriever(pool))
        return _POOLS[key]


def choose_shots(
    ex: Example,
    k: int,
    how: str,
    pool: list[Example],
    retriever: Retriever | None = None,
    seed: int = 0,
) -> list[Example]:
    if how not in SELECTIONS:
        raise ValueError(f"shot selection must be one of {SELECTIONS}, got {how!r}")
    if k <= 0:
        return []
    if how == "similar":
        return (retriever or Retriever(pool)).top(ex.question, k, exclude=ex.id)
    candidates = [p for p in pool if p.id != ex.id]
    return random.Random(f"{seed}:{ex.id}").sample(candidates, min(k, len(candidates)))


def shots_for(ex: Example, cfg) -> list[Example]:
    """The examples a run's configuration asks for (none for zero-shot)."""
    k = getattr(cfg, "shots", 0) or 0
    if k <= 0:
        return []
    pool, retriever = pool_for(ex.dataset, getattr(cfg, "lang", "vi"))
    return choose_shots(ex, k, getattr(cfg, "shot_select", "similar"), pool, retriever)
