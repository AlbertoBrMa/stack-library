import math
from statistics import fmean, stdev

import pytest
from figures.prob_stat_bayes_model import (
    BURN_IN,
    FLAT_PRIOR,
    GOOD_STEP,
    HISTORY_PRIOR,
    acceptance,
    adc_log_posterior,
    beta_inc,
    beta_name,
    beta_pdf,
    beta_quantile,
    coverage,
    credible_intervals,
    metropolis,
)


def test_beta_inc_matches_the_binomial_identity() -> None:
    binomial = sum(math.comb(9, j) * 0.3**j * 0.7 ** (9 - j) for j in range(3, 10))
    assert beta_inc(3, 7, 0.3) == pytest.approx(binomial, abs=1e-9)
    assert beta_inc(1, 101, 0.02) == pytest.approx(1 - 0.98**101, abs=1e-9)
    assert beta_inc(2, 5, 0.0) == 0.0
    assert beta_inc(2, 5, 1.0) == 1.0


def test_beta_quantile_inverts_the_distribution() -> None:
    assert beta_quantile(0.95, 1, 101) == pytest.approx(1 - 0.05 ** (1 / 101), abs=1e-9)
    assert 1 - beta_inc(5, 145, 0.05) == pytest.approx(0.129, abs=1e-3)


def test_beta_pdf_integrates_one() -> None:
    step = 1e-4
    area = sum(beta_pdf(step * (k + 0.5), 5, 145) for k in range(int(1 / step))) * step
    assert area == pytest.approx(1.0, abs=1e-4)
    assert beta_pdf(0.0, 2, 3) == 0.0


def test_coverage_of_the_chapter_priors() -> None:
    history, flat = credible_intervals(HISTORY_PRIOR), credible_intervals(FLAT_PRIOR)
    assert len(history) == 51
    assert coverage(0.05, history) == pytest.approx(0.72, abs=0.005)
    assert coverage(0.10, history) == pytest.approx(0.23, abs=0.005)
    assert coverage(0.05, flat) == pytest.approx(0.96, abs=0.005)


def test_log_posterior_rejects_impossible_points() -> None:
    assert adc_log_posterior(512.3, -0.1) == -math.inf
    assert adc_log_posterior(505.0, 0.3) == -math.inf
    assert adc_log_posterior(512.31, 0.29) > adc_log_posterior(512.2, 0.29)


def test_good_chain_reproduces_the_chapter_posterior() -> None:
    chain = metropolis(GOOD_STEP)
    assert acceptance(chain) == pytest.approx(0.43, abs=0.01)
    mus = [mu for mu, _ in chain[BURN_IN:]]
    sigmas = [s for _, s in chain[BURN_IN:]]
    assert fmean(mus) == pytest.approx(512.314, abs=2e-3)
    assert stdev(mus) == pytest.approx(0.024, abs=2e-3)
    assert fmean(sigmas) == pytest.approx(0.287, abs=3e-3)


def test_step_size_changes_the_acceptance() -> None:
    assert acceptance(metropolis(0.002, n=2000)) > 0.9
    assert acceptance(metropolis(0.3, n=2000)) < 0.05


def test_beta_name_formats_the_parameters() -> None:
    assert beta_name(HISTORY_PRIOR) == "Beta(2, 98)"
    assert beta_name(FLAT_PRIOR) == "Beta(1, 1)"
