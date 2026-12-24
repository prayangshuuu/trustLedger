"""The live accuracy run needs real AI, so it is opt-in: RUN_LIVE_EVAL=1 uv run pytest -m live"""

import os
from pathlib import Path

import pytest
from app.llm.client import reset_llm_client

from evals.live.evaluate_live import evaluate_cohort, tx_key
from evals.live.synthetic_generator import generate_synthetic_cohort


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("RUN_LIVE_EVAL"), reason="set RUN_LIVE_EVAL=1 (about 10 minutes)")
def test_live_pipeline_meets_targets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODE", "live")
    reset_llm_client()
    assert all(evaluate_cohort(write=False)["targets_met"].values())


def test_eval_refuses_mock_ai() -> None:
    with pytest.raises(RuntimeError, match="Live AI is not available"):
        evaluate_cohort(write=False)


def test_cohort_is_reproducible_and_complete() -> None:
    first, second = generate_synthetic_cohort(), generate_synthetic_cohort()
    assert [u["export"] for u in first] == [u["export"] for u in second]
    assert len(first) == 20
    for user in first:
        assert len({tx_key(t) for t in user["true_transactions"]}) == len(user["true_transactions"])
        assert not user["bill"] or Path(user["bill_image"]).exists()
