import pytest
from figures.inst_model_cables import DROP_LIMIT
from figures.inst_model_common import U_PHASE
from figures.inst_model_house import (
    CIRCUITS_PER_RCD,
    DESIGNED_CIRCUITS,
    FINAL_RCD_GROUPS,
    HOUSE_CIRCUITS,
    HOUSE_IGA,
    HOUSE_POWER,
    UPGRADES,
    circuit_drop,
    di_drop,
    rcd_groups,
)


def test_house_matches_the_itc_bt_25_and_itc_bt_10() -> None:
    assert len(HOUSE_CIRCUITS) == 2 * CIRCUITS_PER_RCD
    assert [c.name for c in HOUSE_CIRCUITS] == [f"C{k}" for k in range(1, 11)]
    assert sum(c.breaker for c in HOUSE_CIRCUITS) == 179
    assert HOUSE_IGA * U_PHASE == HOUSE_POWER


def test_only_the_upgraded_circuits_change_after_chapter_7() -> None:
    changed = {c.name for c in HOUSE_CIRCUITS if DESIGNED_CIRCUITS[c.name] != c}
    assert changed == set(UPGRADES) == {"C7"}
    assert DESIGNED_CIRCUITS["C7"].section == 4.0
    assert [c.section for c in HOUSE_CIRCUITS if c.name == "C7"] == [2.5]


def test_rcd_groups_split_the_circuits_in_order() -> None:
    groups = rcd_groups()
    assert [len(g) for g in groups] == [CIRCUITS_PER_RCD, CIRCUITS_PER_RCD]
    assert (groups[0][0].name, groups[-1][-1].name) == ("C1", "C10")
    final = sorted(name for pair in FINAL_RCD_GROUPS for name in pair)
    assert final == sorted(DESIGNED_CIRCUITS)


def test_house_drops_match_chapter_7() -> None:
    assert di_drop() == pytest.approx(0.99, abs=0.005)
    assert circuit_drop("C6") == pytest.approx(3.41, abs=0.005)
    assert circuit_drop("C7") == pytest.approx(2.19, abs=0.005)
    assert circuit_drop("C6") + di_drop() < DROP_LIMIT["DI"] + DROP_LIMIT["circuito"]
    assert all(circuit_drop(n) <= DROP_LIMIT["circuito"] for n in DESIGNED_CIRCUITS if n != "C6")
