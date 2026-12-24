"""Capítulo 17: libros y etiquetas, unidos por la tabla intermedia libro_etiqueta."""

from figures.er import ROW, Column, Relation, Table, er_diagram

TOP = 12


def draw() -> str:
    libros = Table("libros", [Column("id", "int", pk=True), Column("titulo", "text")], 10, TOP, 160)
    keys = [
        Column("libro_id", "int", pk=True, fk=True),
        Column("etiqueta_id", "int", pk=True, fk=True),
    ]
    intermedia = Table("libro_etiqueta", keys, 230, TOP, 220)
    etiquetas = Table(
        "etiquetas", [Column("id", "int", pk=True), Column("nombre", "text")], 510, TOP + ROW, 160,
    )
    relations = [
        Relation(intermedia, "libro_id", libros, "id"),
        Relation(intermedia, "etiqueta_id", etiquetas, "id"),
    ]
    return er_diagram([libros, intermedia, etiquetas], relations, width=680, height=TOP + ROW + 100)
