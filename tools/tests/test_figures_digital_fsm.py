import math
import xml.etree.ElementTree as ET

import pytest
from figures.digital_fsm import State, Transition, control_point, curve_midpoint, state_diagram

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def test_boundary_lies_on_the_ellipse() -> None:
    state = State("A", 100, 50, rx=60, ry=20)
    for target in [(300, 50), (100, 200), (180, 120), (0, 0)]:
        x, y = state.boundary(target)
        assert math.isclose(((x - 100) / 60) ** 2 + ((y - 50) / 20) ** 2, 1)
    assert state.boundary((300, 50)) == (160, 50)
    assert state.boundary(state.center) == state.center


def test_positive_bend_goes_to_the_left_of_the_direction() -> None:
    # Hacia la derecha, la izquierda es arriba (la y del SVG crece hacia abajo).
    assert control_point((0, 0), (100, 0), 30) == (50, -30)
    assert control_point((100, 0), (0, 0), 30) == (50, 30)
    assert control_point((0, 0), (100, 0), 0) == (50, 0)


def test_curve_midpoint_is_halfway_to_the_control_point() -> None:
    assert curve_midpoint((0, 0), (50, -40), (100, 0)) == (50, -20)


def test_state_diagram_draws_states_transitions_and_labels() -> None:
    svg = state_diagram(
        400, 160,
        [State("ROJO", 80, 60, detail="para"), State("VERDE", 300, 60)],
        [
            Transition("ROJO", "VERDE", "t ≥ 2 s", bend=20),
            Transition("VERDE", "ROJO", "pulsado\ny t ≥ 3 s", bend=20),
        ],
        initial="ROJO", initial_from=(20, 20), notes=[((10, 150), "nota")],
    )
    root = parse(svg)
    assert root.get("viewBox") == "0 0 400 160"
    assert len(list(root.iter(f"{SVG}ellipse"))) == 2
    assert len(list(root.iter(f"{SVG}path"))) == 2
    texts = [t.text for t in root.iter(f"{SVG}text")]
    assert texts == ["t ≥ 2 s", "pulsado", "y t ≥ 3 s", "ROJO", "para", "VERDE", "nota"]
    # Dos puntas de transición y la de la flecha inicial.
    assert len(list(root.iter(f"{SVG}polygon"))) == 3


def test_unknown_states_are_reported() -> None:
    with pytest.raises(ValueError, match="FANTASMA"):
        state_diagram(100, 100, [State("A", 50, 50)], [Transition("A", "FANTASMA")])
    with pytest.raises(ValueError, match="B"):
        state_diagram(100, 100, [State("A", 50, 50)], [], initial="B")


def test_self_loops_are_rejected_instead_of_drawn_as_a_point() -> None:
    with pytest.raises(ValueError, match="a sí mismo no se saben dibujar: A"):
        state_diagram(100, 100, [State("A", 50, 50)], [Transition("A", "A")])
