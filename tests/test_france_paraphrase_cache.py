"""Fix (1) regression guard: the France paraphrase pair must HIT with the real embedders, demo and live.

The product cache (threshold 0.97, band_low 0.0, normalize, guard) already serves
"So what is the capital of France?" -> "Tell me the capital of France" as a cache hit, because both prompts
normalize to "capital of france" (cache/band.py) and the exact/normalized path fires before any model
(pgvector_cache._choose). These tests pin that so a later change to band.py or _choose cannot silently break it.

Offline: HashEmbedder is the demo embedder. The MiniLM (live) case is skipped when sentence-transformers / the
ONNX model is not installed, so `make test` stays offline.
"""
import concurrent.futures as cf

import pytest

from chimera_core.cache.guard import make_guard
from chimera_core.cache.pgvector_cache import PgVectorCache
from skeleton.core.demo import HashEmbedder, MemStore

OLD = "So what is the capital of France?"
NEW = "Tell me the capital of France"
PAPER_OLD = "Please summarize this paper"
PAPER_NEW = "Can you summarize this paper?"


def _product_cache(embedder):
    """The same cache settings the skeleton apps run with in demo and live (skeleton/core/demo.py:demo_router,
    assistant._live_router): threshold 0.97, band_low 0.0, normalized prompts, guard on, prompt text stored."""
    c = PgVectorCache(embedder, MemStore(), threshold=0.97, store_text=True, normalize=True,
                      guard=make_guard(), budget_s=5.0)
    c._wpool.shutdown(wait=False)
    c._wpool = cf.ThreadPoolExecutor(max_workers=1, thread_name_prefix="test-cache-w")
    return c


def _put_get(embedder, old, new, answer):
    c = _product_cache(embedder)
    c.put(old, answer)
    c.flush()
    return c, c.get(new)


def test_band_low_is_zero_by_default():
    """The exact/normalized path, not a cosine band, is what serves the pair; band_low stays 0.0 (reviewer note)."""
    c = _product_cache(HashEmbedder())
    assert c.band_low == 0.0


def test_france_pair_hits_demo():
    c, hit = _put_get(HashEmbedder(), OLD, NEW, "Paris")
    assert hit is not None and hit[0] == "Paris"
    # the match is the normalized/exact path, not a cosine band
    assert c.lookup(NEW).via in ("normalized", "raw")


def test_summarize_pair_hits_demo():
    _, hit = _put_get(HashEmbedder(), PAPER_OLD, PAPER_NEW, "a short summary")
    assert hit is not None and hit[0] == "a short summary"


def _minilm():
    try:
        from chimera_core.cache.semantic_cache import OnnxMiniLMEmbedder
    except Exception:  # noqa: BLE001
        return None
    try:
        return OnnxMiniLMEmbedder()
    except Exception:  # noqa: BLE001  model weights not downloaded in this offline env
        return None


def test_france_pair_hits_live():
    emb = _minilm()
    if emb is None:
        pytest.skip("all-MiniLM-L6-v2 not installed (offline)")
    _, hit = _put_get(emb, OLD, NEW, "Paris")
    assert hit is not None and hit[0] == "Paris"


def test_summarize_pair_hits_live():
    emb = _minilm()
    if emb is None:
        pytest.skip("all-MiniLM-L6-v2 not installed (offline)")
    _, hit = _put_get(emb, PAPER_OLD, PAPER_NEW, "a short summary")
    assert hit is not None and hit[0] == "a short summary"
