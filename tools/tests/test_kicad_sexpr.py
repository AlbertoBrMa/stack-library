import pytest
from kicad import sexpr

TEXT = '(kicad_sch (version 20260306) (lib "Device:R" (at 1.27 -2.54 90)) (title "a \\"b\\" c"))'


def test_parse_keeps_strings_with_quotes_and_nesting() -> None:
    tree = sexpr.parse(TEXT)
    assert tree[0] == "kicad_sch"
    assert sexpr.value(tree, "version") == "20260306"
    lib = sexpr.first(tree, "lib")
    assert lib is not None
    assert lib[1] == '"Device:R"'
    assert sexpr.atom(lib) == "Device:R"
    assert sexpr.at_of(lib) == (1.27, -2.54, 90.0)
    assert sexpr.value(tree, "title") == 'a "b" c'


def test_dump_round_trips_and_uses_kicad_layout() -> None:
    tree = sexpr.parse(TEXT)
    text = sexpr.dump(tree)
    assert sexpr.parse(text) == tree
    assert text.splitlines()[1] == "\t(version 20260306)"
    assert '\t(lib "Device:R"\n\t\t(at 1.27 -2.54 90)\n\t)' in text


def test_quote_and_unquote_are_inverse() -> None:
    for raw in ["simple", 'con "comillas"', "barra \\ y\nsalto", ""]:
        assert sexpr.unq(sexpr.q(raw)) == raw
    assert sexpr.unq("1.27") == "1.27"


@pytest.mark.parametrize(
    ("value", "text"),
    [(1.27, "1.27"), (2.0, "2"), (-0.0, "0"), (0.1 + 0.2, "0.3"), (-3.81, "-3.81"), (1e-9, "0")],
)
def test_num_is_short_and_stable(value: float, text: str) -> None:
    assert sexpr.num(value) == text


def test_walk_finds_nested_lists_and_children_only_direct_ones() -> None:
    tree = sexpr.parse("(a (pin (at 0 0)) (unit (pin (at 1 1)) (pin (at 2 2))))")
    assert len(list(sexpr.walk(tree, "pin"))) == 3
    assert len(list(sexpr.children(tree, "pin"))) == 1


@pytest.mark.parametrize("bad", ["", "a b", "(a (b)", "(a))", '(a "sin cerrar)', "(a) (b)"])
def test_parse_rejects_malformed_text(bad: str) -> None:
    with pytest.raises(sexpr.SexprError):
        sexpr.parse(bad)


def test_atom_reports_missing_position() -> None:
    with pytest.raises(sexpr.SexprError, match="posición 3"):
        sexpr.atom(["at", "1"], 3)
