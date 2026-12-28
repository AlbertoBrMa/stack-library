import pytest
from figures.grid_model_feeder import NODE_LOAD_MVA, NODES, feeder_flow


def test_feeder_flow_matches_the_reference_results() -> None:
    base = feeder_flow(0.0)
    assert len(base.voltages) == NODES and len(base.currents_ka) == NODES - 1
    assert base.voltages[-1] == pytest.approx(0.9770, abs=1e-4)
    assert feeder_flow(4.0).voltages[-1] == pytest.approx(1.0184, abs=1e-4)
    assert feeder_flow(4.0, 0.2).voltages[-1] == pytest.approx(1.0352, abs=1e-4)
    assert feeder_flow(4.0, tap=2).voltages[-1] < feeder_flow(4.0).voltages[-1]
    assert feeder_flow(4.0, q_pv=-1.2).voltages[-1] < feeder_flow(4.0).voltages[-1]


@pytest.mark.parametrize(("p_pv", "scale"), [(0.0, 1.0), (4.0, 1.0), (8.0, 0.2)])
def test_feeder_flow_balances_active_power(p_pv: float, scale: float) -> None:
    flow = feeder_flow(p_pv, scale)
    loads = (NODES - 1) * NODE_LOAD_MVA.real * scale
    assert flow.losses_mw > 0
    assert flow.source_mva.real + p_pv == pytest.approx(loads + flow.losses_mw, abs=1e-6)


def test_feeder_exports_to_the_grid_when_the_pv_exceeds_the_load() -> None:
    assert feeder_flow(0.0).source_mva.real > 0
    assert feeder_flow(8.0, 0.2).source_mva.real < 0
