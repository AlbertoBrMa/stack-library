import xml.etree.ElementTree as ET

import pytest
from figures.bitfields import Field, bitfield, place, ruler_labels
from figures.blocks import BlockDiagram
from figures.er import Column, Relation, Table, er_diagram, sides
from figures.memmap import Region, memory_map
from figures.queues import fifo, ring_buffer, stack
from figures.sequence import Message, sequence

SVG = "{http://www.w3.org/2000/svg}"


def texts(svg: str) -> list[str]:
    root = ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros
    assert root.get("viewBox")
    return [t.text or "" for t in root.iter(f"{SVG}text")]


def test_block_diagram_boxes_give_anchor_points() -> None:
    d = BlockDiagram(300, 200)
    box = d.box(10, 20, 100, 60, "CPU", ["ALU"])
    assert box.top() == (60, 20)
    assert box.right(0.5) == (110, 50)
    d.bus(0, 300, 150, "bus")
    d.arrow(box.bottom(), (60, 144), both=True)
    assert texts(d.svg()) == ["CPU", "ALU", "bus"]


def test_bitfield_numbers_the_edges_of_each_field() -> None:
    fields = [Field("op", 4), Field("ra", 2), Field("rb", 2), Field("inm", 8)]
    labels = ruler_labels(place(fields, 16), "msb", 16)
    assert labels == {0: "15", 3: "12", 4: "11", 5: "10", 6: "9", 7: "8", 8: "7", 15: "0"}
    assert {"op", "ra", "rb", "inm"} <= set(texts(bitfield(fields)))


def test_bitfield_spans_whole_rows_and_rejects_fields_across_rows() -> None:
    placed = place([Field("a", 16), Field("b", 16), Field("datos", 64)], 32)
    assert [(p.row, p.start, p.rows) for p in placed] == [(0, 0, 1), (0, 16, 1), (1, 0, 2)]
    with pytest.raises(ValueError, match="cruza el final"):
        place([Field("a", 24), Field("b", 16), Field("c", 24)], 32)
    with pytest.raises(ValueError, match="múltiplo"):
        place([Field("a", 12)], 16)


def test_bitfield_with_offsets_in_bytes() -> None:
    svg = bitfield([Field("v", 4), Field("ihl", 4), Field("resto", 24)], row_bits=32,
                   bit_width=18, numbering="offset", byte_offsets=True)
    assert {"0", "31"} <= set(texts(svg))


def test_er_diagram_draws_tables_and_finds_sides() -> None:
    a = Table("a", [Column("id", "int", pk=True)], 0, 0)
    b = Table("b", [Column("a_id", "int", fk=True)], 300, 0)
    assert sides(Relation(b, "a_id", a, "id")) == ("left", "right")
    svg = er_diagram([a, b], [Relation(b, "a_id", a, "id")], width=520, height=80)
    assert {"a", "b", "id", "a_id", "PK", "FK"} <= set(texts(svg))
    with pytest.raises(ValueError, match="no tiene la columna"):
        a.row_y("nada")


def test_ring_buffer_marks_head_and_tail_in_ring_and_array() -> None:
    svg = ring_buffer(8, {2: "x"}, head=3, tail=2, array_name="datos[8]")
    assert texts(svg).count("cabeza") == 2
    assert texts(svg).count("cola") == 2
    stacked = ring_buffer(4, {}, head=1, tail=1, stacked=True, array_name="d")
    assert "cabeza = cola" in texts(stacked)


def test_fifo_stack_memory_map_and_sequence() -> None:
    assert {"entra", "sale", "a", "b"} <= set(texts(fifo(["a", "b"])))
    assert "cima" in texts(stack(["x", "y"]))
    regions = [Region("pila", "0x7fff", note="crece hacia abajo"), Region("código", "0x1000")]
    assert {"pila", "0x7fff", "0x0000"} <= set(texts(memory_map(regions, end="0x0000")))
    svg = sequence(["cliente", "servidor"], [Message("cliente", "servidor", "SYN", slant=10)])
    assert {"cliente", "servidor", "SYN"} <= set(texts(svg))
