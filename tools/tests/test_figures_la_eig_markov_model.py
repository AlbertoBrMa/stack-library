from fractions import Fraction

import pytest
from figures.la_eig_markov_model import (
    DAMPING,
    PAGES,
    evolve,
    google_step,
    link_matrix,
    pagerank,
    pagerank_changes,
    reliability_chain,
    stationary,
)


def test_chains_are_column_stochastic() -> None:
    for m in (reliability_chain(), reliability_chain(0.5), link_matrix()):
        for j in range(len(m)):
            assert sum(row[j] for row in m) == pytest.approx(1.0, abs=1e-15)


def test_reliability_with_repair_reaches_the_chapter_distribution() -> None:
    p = evolve(reliability_chain(0.5), [1.0, 0.0, 0.0], 2000)[-1]
    expected = [Fraction(50, 63), Fraction(10, 63), Fraction(1, 21)]
    assert p == pytest.approx([float(x) for x in expected], abs=1e-12)
    assert evolve(reliability_chain(), [1.0, 0.0, 0.0], 0) == [[1.0, 0.0, 0.0]]
    assert stationary(reliability_chain(0.5)) == pytest.approx(p, abs=1e-12)


def test_stationary_is_a_fixed_point_that_adds_up_to_one() -> None:
    chain = reliability_chain(0.5)
    pi = stationary(chain)
    assert sum(pi) == pytest.approx(1.0, abs=1e-15)
    assert evolve(chain, pi, 1)[-1] == pytest.approx(pi, abs=1e-15)


def test_dangling_page_jumps_anywhere() -> None:
    m = link_matrix()
    assert [row[PAGES.index("G")] for row in m] == [1 / 7] * 7
    assert m[PAGES.index("F")][PAGES.index("E")] == 1.0


def test_pagerank_matches_chapters_18_and_19() -> None:
    ranks = pagerank()
    expected = {"A": 0.1561, "B": 0.0934, "C": 0.1519, "D": 0.0667, "E": 0.2481, "F": 0.2379,
                "G": 0.0459}
    assert {k: round(v, 4) for k, v in ranks.items()} == expected
    p = list(ranks.values())
    assert google_step(link_matrix(), p, DAMPING) == pytest.approx(p, abs=1e-15)


def test_changes_fall_as_the_damping_factor() -> None:
    for alpha in (0.85, 0.95):
        changes = pagerank_changes(alpha, 100)
        assert changes[90] / changes[89] == pytest.approx(alpha, rel=1e-2)
    assert pagerank_changes(0.5, 1)[0] == pytest.approx(0.176871, abs=1e-6)
