import pytest

from src.risk_metrics import tail_metrics


@pytest.mark.parametrize("confidence", [-1, 0, 1, 1.2, float("nan")])
def test_bad_confidence(confidence):
    with pytest.raises(ValueError, match="Confidence"):
        tail_metrics([1, 2], confidence)


@pytest.mark.parametrize("losses,level,var,es", [
    ([30, 10, 20, 40, 100], 0.60, 30, 70),
    ([10, 20, 30, 40, 100], 0.70, 40, 80),
    ([0, 1, 3, 3, 7], 0.60, 3, 5),
    ([1, 4, 8], 0.99, 8, 8),
    ([1, 4, 7], 1e-30, 1, 4),
    ([0.1] * 1000, 0.95, 0.1, 0.1),
    (range(1, 101), 0.95, 95, 98),
    (range(1, 101), 0.99, 99, 100),
])
def test_tail_metrics(losses, level, var, es):
    threshold, shortfall = tail_metrics(losses, level)
    assert threshold == var
    assert shortfall == pytest.approx(es)
    assert shortfall >= threshold
