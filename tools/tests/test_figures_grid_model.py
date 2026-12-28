import cmath
import math

import pytest
from figures.grid_model import (
    LINE_GAMMA,
    LINE_ZC,
    LOSSLESS_BETA,
    LOSSLESS_ZC,
    OMEGA,
    REF_LINES,
    REF_LOADS,
    REF_NODES,
    REF_UNITS,
    Z_BASE_HV,
    abcd,
    i_base,
    line_label,
    line_pu,
    ref_line,
    trafo_pu,
    z_base,
)


def test_bases_of_both_voltage_zones() -> None:
    assert pytest.approx(484.0) == Z_BASE_HV
    assert z_base(20.0) == pytest.approx(4.0)
    assert i_base(220.0) == pytest.approx(262.43, abs=0.01)
    assert i_base(20.0) == pytest.approx(2886.75, abs=0.01)


def test_reference_line_constants_match_chapter_6() -> None:
    assert pytest.approx(376.1, abs=0.05) == LOSSLESS_ZC
    assert pytest.approx(complex(377.2, -28.1), abs=0.05) == LINE_ZC
    assert LINE_GAMMA.imag == pytest.approx(1.066e-3, abs=1e-6)
    assert pytest.approx(OMEGA * math.sqrt(0.40 / OMEGA * 9e-9)) == LOSSLESS_BETA


def test_abcd_reduces_to_the_series_impedance_on_a_short_line() -> None:
    a, b = abcd(1.0)
    assert a == pytest.approx(1, abs=1e-5)
    assert b == pytest.approx(complex(0.06, 0.40), rel=1e-5)
    a300, _ = abcd(300.0)
    assert abs(a300) == pytest.approx(abs(cmath.cosh(LINE_GAMMA * 300)))


def test_per_unit_branches() -> None:
    z, b = line_pu(60)
    assert z == pytest.approx(complex(0.00744, 0.04959), abs=1e-5)
    assert b == pytest.approx(OMEGA * 9e-9 * 60 * 484)
    assert abs(trafo_pu(500)) == pytest.approx(0.024)
    assert trafo_pu(500).real == pytest.approx(0.0006)


def test_topology_and_labels() -> None:
    assert len(REF_LINES) == 6 and len(REF_NODES) == 7
    assert {line.start for line in REF_LINES} | {line.end for line in REF_LINES} <= set(REF_NODES)
    assert line_label("L35") == "L35 · 70 km"
    assert ref_line("L24").km == 50
    assert [u.trafo for u in REF_UNITS] == ["T1", "T3"]
    assert [ld.name for ld in REF_LOADS] == ["C2", "C4", "C5"]
    with pytest.raises(StopIteration):
        ref_line("L99")
