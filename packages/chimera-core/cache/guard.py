"""False-hit guard for the semantic cache (MeanCache, arXiv 2403.02694: cosine alone gives false hits).

A cosine hit is accepted only if the two prompts also agree on the things embeddings blur:
numbers, negation, and named entities / identifiers. No model, no training, microseconds per check.
shortcut: rule list, so a paraphrase that changes a rare word ("sum" vs "product") still passes;
upgrade to a trained pair classifier (see docs/research.md) if the measured false-hit rate is too high.
"""
from __future__ import annotations

import re

NEG = {"not", "no", "never", "without", "cannot", "cant", "dont", "doesnt", "isnt", "wont", "none", "neither", "nor",
       "avoid", "except", "unless", "non"}  # "non": "romantic" vs "non-romantic" (bench/results_paraphrase_cache.md)
# Asks that change what a correct answer must contain, so a cached answer without them is incomplete:
# "write fizzbuzz(n)" (code only) vs "write fizzbuzz(n) and explain it" (code + prose). If one prompt asks for
# elaboration and the other does not, the cached answer for the plain one is a false hit for the richer one.
ELABORATE = {"explain", "why", "comment", "comments", "commented", "annotate", "annotated", "docstring",
             "describe", "reasoning", "walkthrough"}
NUM = re.compile(r"\d+(?:[.,]\d+)*")
WORD = re.compile(r"[A-Za-z][A-Za-z0-9_']*")
# Antonym-like swaps that flip the answer while keeping the cosine high.
OPPOSITES = [{"min", "max"}, {"minimum", "maximum"}, {"smallest", "largest"}, {"lowest", "highest"},
             {"first", "last"}, {"before", "after"}, {"increase", "decrease"}, {"ascending", "descending"},
             {"encode", "decode"}, {"true", "false"}, {"odd", "even"}, {"add", "subtract"}, {"sum", "product"}]


def _signature(text: str) -> tuple[frozenset, bool, tuple, frozenset, frozenset, bool]:
    nums = frozenset(n.replace(",", "") for n in NUM.findall(text))
    words = WORD.findall(text)
    key = lambda w: re.sub(r"'s$", "", w.lower()).replace("'", "")  # noqa: E731  "Japan's" -> "japan"
    low = {key(w) for w in words}
    neg = bool(low & NEG) or "n't" in text.lower()
    elaborate = bool(low & ELABORATE)
    # Entities: capitalised words not at a sentence start (but not the pronoun "I"), plus identifiers
    # (snake_case, camelCase, ALLCAPS).
    ents: dict[str, None] = {}  # insertion order = order of first appearance
    for i, w in enumerate(words):
        if w != "I" and ((w[0].isupper() and i > 0) or "_" in w or (len(w) > 1 and w.isupper())
                         or re.search(r"[a-z][A-Z]", w)):
            ents.setdefault(key(w))  # same rule as `low`
    opp = frozenset(w for pair in OPPOSITES for w in pair if w in low)
    return nums, neg, tuple(ents), opp, frozenset(low), elaborate


def consistent(a: str, b: str) -> bool:
    """True when the two prompts agree on numbers, negation, entities (and their order), opposite-word choice,
    and whether they ask for an explanation (an "explain it" ask needs more than a code-only cached answer)."""
    na, ga, oa_ents, oa, la, xa = _signature(a)
    nb, gb, ob_ents, ob, lb, xb = _signature(b)
    if xa != xb:
        return False
    ea, eb = frozenset(oa_ents), frozenset(ob_ents)
    # Same entities in another order flip the question: "Celsius to Fahrenheit" vs "Fahrenheit to Celsius".
    # shortcut: also rejects "Python vs Java" / "Java vs Python", which would share an answer (safe direction).
    if ea == eb and oa_ents != ob_ents:
        return False
    # An entity only counts as missing if the other prompt does not mention it at all (any case).
    return na == nb and ga == gb and oa == ob and ea <= lb and eb <= la


def make_guard():
    """A callable for SemanticCache(guard=...): (query, cached_prompt, similarity) -> accept?"""
    return lambda query, cached, sim: consistent(query, cached)
