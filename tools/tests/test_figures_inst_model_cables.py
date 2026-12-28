import pytest
from figures.inst_model_cable_heat import conductor_temp, iz_free_air
from figures.inst_model_cables import (
    ALPHA_CU_SHORT,
    BETA_CU,
    K_SHORT,
    MAX_TEMP,
    SHORT_TEMP,
    UnknownCaseError,
    ambient_factor,
    k_adiabatic,
    resistance,
    short_circuit_temperature,
    table_iz,
)


def test_table_iz_gives_the_itc_bt_25_values_for_method_b1() -> None:
    assert [table_iz(s, "B1", 2, "PVC") for s in (1.5, 2.5, 4.0, 6.0)] == [15, 21, 27, 36]
    assert table_iz(2.5, "E", 2, "XLPE") == 33
    with pytest.raises(UnknownCaseError):
        table_iz(1.5, "F", 2, "XLPE")
    with pytest.raises(UnknownCaseError):
        table_iz(2.5, "D", 2, "PVC")


def test_ambient_factor_reproduces_table_13_of_itc_bt_07() -> None:
    assert ambient_factor(40, "PVC") == 1
    assert ambient_factor(30, "PVC") == pytest.approx(1.15, abs=0.005)
    assert ambient_factor(60, "XLPE") == pytest.approx(0.77, abs=0.005)
    assert ambient_factor(30, "XLPE", reference=25) == pytest.approx(0.96, abs=0.005)


def test_resistance_and_k_follow_the_copper_constants() -> None:
    assert resistance(1.0, 70) == pytest.approx(1.196)
    k = k_adiabatic(3.45e-3, 1 / 58000, 0.00393, 70, 160)
    assert k == pytest.approx(K_SHORT[("Cu", "PVC")], rel=0.01)


def test_heat_balance_lands_a_few_percent_above_the_table() -> None:
    assert iz_free_air(2.5) == pytest.approx(34.5, abs=0.1)
    assert conductor_temp(iz_free_air(2.5), 2.5) == pytest.approx(90, abs=0.01)
    for s in (1.5, 4.0, 16.0):
        ratio = iz_free_air(s) / table_iz(s, "E", 2, "XLPE")
        assert 1.0 < ratio < 1.1


def test_short_circuit_alpha_is_the_annealed_copper_of_beta() -> None:
    assert abs(ALPHA_CU_SHORT - 1 / (BETA_CU + 20)) < 1e-5


def test_short_circuit_temperature_is_adiabatic_from_70_to_160() -> None:
    assert short_circuit_temperature(0.0, 1.0, 1.5) == pytest.approx(MAX_TEMP["PVC"])
    k2_s2 = K_SHORT[("Cu", "PVC")] ** 2 * 1.5**2
    assert short_circuit_temperature(1.0, k2_s2, 1.5) == pytest.approx(SHORT_TEMP["PVC"])
    hotter = short_circuit_temperature(200.0, 0.1, 1.5, theta_start=90.0)
    assert hotter > short_circuit_temperature(200.0, 0.1, 1.5)
