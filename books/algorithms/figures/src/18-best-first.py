"""Capítulo 18: qué nodos expande sugerir("co", 2) y en qué orden."""

from figures.dsa import FAINT, Node, draw_tree, tree_size
from figures.dsa_trees import view_title
from figures.style import ACCENT, PLAIN, Tone
from figures.svg import Canvas


def n(label: str, edge: str, order: int, children: list[Node | None] | None = None,
      *, found: bool = False) -> Node:
    tone: Tone = ACCENT if found else PLAIN if order else FAINT
    mark = f"{order}.º" if order else "sin abrir"
    if not edge:
        return Node(label, children or [], tone=tone, note=mark)
    return Node(label, children or [], tone=tone, edge_label=f"{edge} · {mark}")


def draw() -> str:
    colas = n("6", "s", 0)
    cola = n("6", "a", 5, [colas], found=True)
    col = n("6", "l", 4, [cola])
    como = n("9", "m", 2, [n("9", "o", 3, found=True)])
    con = n("1", "n", 0)
    root = n("9", "", 1, [col, como, con])
    gaps = {"leaf_gap": 140.0, "level_gap": 60.0}
    width, height = tree_size(root, **gaps)
    total = width + 220
    c = Canvas(total, height + 100)
    view_title(c, total / 2, 14,
               "sugerir(\"co\", 2): orden en que se sacan los nodos del montículo")
    draw_tree(c, root, 90, 50, **gaps)
    view_title(c, total / 2, height + 86, "resultado: como (9) y cola (6); colas y con no se abren")
    return c.render()
