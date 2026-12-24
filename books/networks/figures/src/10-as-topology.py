"""Capítulo 10: la topología de sistemas autónomos del simulador de BGP."""

from figures.blocks import BlockDiagram, Box
from figures.style import ACCENT, BLUE, PLAIN, WARM, Tone

W, WIDE, H = 104, 148, 44
COLUMNS = (90, 250, 410)
ROWS = (14, 94, 174, 254, 334)
NODES: dict[int, tuple[float, int, str, Tone]] = {
    64496: (COLUMNS[0], 0, "nivel 1", WARM),
    64497: ((COLUMNS[1] + COLUMNS[2]) / 2, 0, "nivel 1", WARM),
    64500: (COLUMNS[0], 1, "regional", PLAIN),
    64501: (COLUMNS[1], 1, "regional", PLAIN),
    64503: (COLUMNS[2], 1, "", PLAIN),
    64511: (COLUMNS[1], 2, "proveedor del usuario", PLAIN),
    64504: (COLUMNS[2], 2, "", PLAIN),
    64502: (COLUMNS[2], 3, "", PLAIN),
    64510: ((COLUMNS[0] + COLUMNS[2]) / 2, 4, "tu empresa", ACCENT),
}
USER_ISP = 64511
# Las dos subidas de 64510 entran por los lados de la caja.
ELBOWS = {(64500, 64510): "left", (64502, 64510): "right"}
PEERS = ((64496, 64497), (64500, 64501))
CUSTOMERS = (  # (proveedor, cliente)
    (64496, 64500), (64497, 64501), (64500, 64510), (64501, 64511),
    (64497, 64503), (64503, 64504), (64504, 64502), (64502, 64510),
)


def draw() -> str:
    d = BlockDiagram(500, ROWS[-1] + H + 62)
    boxes: dict[int, Box] = {}
    for asn, (cx, row, note, tone) in NODES.items():
        lines = [note] if note else []
        width = WIDE if asn == USER_ISP else W
        boxes[asn] = d.box(cx - width / 2, ROWS[row], width, H, str(asn), lines, tone=tone,
                           mono=True)
    for a, b in PEERS:
        left, right = boxes[a].right(), boxes[b].left()
        for dy in (-2.5, 2.5):
            d.line((left[0], left[1] + dy), (right[0], right[1] + dy), color=BLUE)
    for provider, customer in CUSTOMERS:
        top, bottom = boxes[provider], boxes[customer]
        start = top.bottom()
        end = bottom.top()
        side = ELBOWS.get((provider, customer))
        if side is None:
            d.line(start, end)
        else:
            entry = bottom.left() if side == "left" else bottom.right()
            d.line(start, (start[0], bottom.center[1]), entry)
    legend_y = ROWS[-1] + H + 32
    for dy in (-2.5, 2.5):
        d.line((20, legend_y + dy), (60, legend_y + dy), color=BLUE)
    d.label(68, legend_y, "pares", anchor="start")
    d.line((170, legend_y - 12), (170, legend_y + 12))
    d.label(180, legend_y, "proveedor arriba, cliente abajo", anchor="start")
    return d.svg()
