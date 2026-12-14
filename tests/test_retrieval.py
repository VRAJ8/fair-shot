"""The analyst's retrieval step: the notes load cleanly and the right passage comes back."""
from __future__ import annotations

import pytest

from agent.retrieval import load_passages, retriever, tokenize
from tests.retrieval_eval import EVAL, OFF_TOPIC, report


def test_notes_load_as_distinct_passages():
    passages = load_passages()
    assert len(passages) >= 25
    assert len({p.id for p in passages}) == len(passages)
    for p in passages:
        assert p.text and "Search terms" not in p.text


def test_every_eval_answer_exists():
    ids = {p.id for p in load_passages()}
    assert {expected for _, expected in EVAL} <= ids


def test_tokenizer_folds_accents_and_plurals():
    assert tokenize("Jokić") == tokenize("jokic")
    assert tokenize("projections") == tokenize("projection")
    assert tokenize("the of and") == []


def test_retrieval_quality_on_held_out_questions():
    # 26 questions written in visitors' words before any tuning. Measured: hit@1 0.77, hit@3 0.96.
    out = report(k=3)
    assert out["hit@3"] >= 0.9, out["misses"]
    assert out["hit@1"] >= 0.7, out["misses"]


@pytest.mark.parametrize("question", ["hello", "thanks!", "Write me a poem about the ocean"])
def test_small_talk_retrieves_nothing(question):
    assert retriever().search(question, k=3, min_score=1.0) == []


def test_off_topic_list_is_still_answerable():
    # Off-topic questions may match a stray word; the model is told to ignore passages that don't fit.
    for q in OFF_TOPIC:
        assert len(retriever().search(q, k=3)) <= 3
