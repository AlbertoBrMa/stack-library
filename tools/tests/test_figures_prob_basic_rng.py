from itertools import islice

import pytest
from figures.prob_basic_rng import PCG_BITS, box_muller, lcg, pcg32, randu, uniforms


def test_published_check_values() -> None:
    assert list(islice(randu(), 3)) == [65539, 393225, 1769499]
    assert list(islice(lcg(16807, 0, 2**31 - 1, 1), 10_000))[-1] == 1043618065
    assert list(islice(pcg32(42, 54), 2)) == [0xA15C02B7, 0x7B47F409]


def test_uniforms_are_in_unit_interval() -> None:
    values = uniforms(pcg32(2026, 54), 1000, PCG_BITS)
    assert len(values) == 1000
    assert all(0 <= v < 1 for v in values)


def test_box_muller_radius() -> None:
    z1, z2 = box_muller(0.5, 0.125)
    assert z1 == pytest.approx(z2, abs=1e-9)
    assert z1**2 + z2**2 == pytest.approx(2 * 0.6931471805599453, rel=1e-6)
