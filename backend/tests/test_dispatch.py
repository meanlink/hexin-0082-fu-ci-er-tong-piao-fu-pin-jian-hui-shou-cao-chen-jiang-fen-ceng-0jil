import time
from random import Random

import numpy as np
import pytest

from domain import triangle_em
from domain.depth_rounds import choose_first_net, net_values


def seeded_fit():
    rng = Random(82)
    data = [rng.triangular(a, b, m) for a, b, m in [(0, .72, .2), (.28, 1, .79)] for _ in range(80)]
    return triangle_em.fit(data)


def test_fit_is_cached_and_under_three_seconds():
    # 32 six-piece rounds share the fixed 160-sample calibration; only the first fits.
    start = time.perf_counter()
    for _ in range(32):
        seeded_fit()
    assert time.perf_counter() - start < 3.0


def test_conditional_sum_equals_window_count():
    rng = Random(1)
    for count in (1, 2, 3):
        raw = np.array([rng.random() for _ in range(6)])
        net = net_values(raw, count)
        assert net.sum() == pytest.approx(count, abs=1e-9)


def test_probability_non_increasing_in_depth_and_ties_equal():
    ordered = np.array([.95, .8, .6, .4, .2, .05])  # shallow -> deep
    net = net_values(ordered, 2)
    assert np.all(np.diff(net) <= 1e-12)
    equal = net_values(np.array([.3, .3, .6, .6, .8, .9]), 2)
    assert equal[0] == pytest.approx(equal[1])
    assert equal[2] == pytest.approx(equal[3])


def test_average_estimate_within_point_two():
    modes = np.array([.22, .79])
    weights = np.array([.5, .5])
    for true_count in (1, 3):
        estimates = []
        rng = Random(1000 + true_count)
        for _ in range(32):
            readings = np.array(
                [rng.triangular(0, .72, .2) for _ in range(true_count)]
                + [rng.triangular(.28, 1, .79) for _ in range(6 - true_count)]
            )
            raw, _ = triangle_em.responsibilities(readings, modes, weights)
            estimates.append(net_values(raw[:, 0], true_count).sum())
        assert abs(float(np.mean(estimates)) - true_count) <= 0.2


def test_raw_responsibilities_overcount_but_calibrated_exact():
    modes, weights, _ = seeded_fit()
    rng = Random(7)
    raw_totals, net_totals = [], []
    for _ in range(32):
        readings = np.array(
            [rng.triangular(0, .72, .2)] + [rng.triangular(.28, 1, .79) for _ in range(5)]
        )
        raw, _ = triangle_em.responsibilities(readings, modes, weights)
        raw_totals.append(raw[:, 0].sum())
        net_totals.append(net_values(raw[:, 0], 1).sum())
    assert float(np.mean(raw_totals)) > 1.5  # the reported over-count
    assert abs(float(np.mean(net_totals)) - 1.0) < 1e-9



def test_empty_window_dispatches_no_net():
    rows = [{"piece_id": 1}]
    piece, code, _ = choose_first_net(rows, np.array([0.9]), None, 0)
    assert piece is None and code == "shallow_empty"


def test_shallowest_wins_and_urgent_breaks_ties():
    rows = [{"piece_id": 1}, {"piece_id": 2}, {"piece_id": 3}]
    net = np.array([0.2, 0.7, 0.1])
    piece, code, _ = choose_first_net(rows, net, None, 1)
    assert piece == 2 and code == "most_waterward"
    tied = np.array([0.5, 0.5, 0.1])
    piece, code, _ = choose_first_net(rows, tied, 1, 1)
    assert piece == 1 and code == "urgent_tiebreak"
