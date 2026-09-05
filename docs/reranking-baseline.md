# Reranking baseline fixture

The test `test_keyword_hybrid_and_reranking_fixture` in `tests/test_rag.py` compares a two-document synthetic ranking for the exact query `RX_READY`. The relevant UART chunk starts second in a supplied semantic ranking; the optional keyword-overlap reranker moves it first.

| Measure | Before | After |
| --- | ---: | ---: |
| Rank of expected UART chunk | 2 | 1 |
| Reciprocal rank for this one query | 0.5 | 1.0 |

Run `python -m pytest -q tests/test_rag.py` to reproduce it. This is a deliberately constructed example, not a measured improvement on real documents. Reranking can also make results worse; evaluate a representative dataset before relying on it.
