"""Capítulo 24: un proxy de salida junto a los clientes y uno inverso junto a los servidores."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTED, PLAIN, WARM

TOP = 56
ROW = 50
H = 34


def draw() -> str:
    d = BlockDiagram(660, TOP + 3 * ROW + 20)
    d.group(6, 6, 236, TOP + 3 * ROW + 6, "proxy de salida", tone=WARM)
    d.label(18, 40, "(lo elige el cliente)", anchor="start")
    d.group(386, 6, 268, TOP + 3 * ROW + 6, "proxy inverso", tone=ACCENT)
    d.label(398, 40, "(lo pone el servidor)", anchor="start")
    mid = TOP + ROW + H / 2
    proxy = d.box(158, mid - H / 2, 70, H, "proxy", tone=PLAIN)
    net = d.box(262, mid - H / 2, 104, H, "internet", tone=MUTED)
    nginx = d.box(400, mid - H / 2, 104, H, "nginx/CDN", tone=PLAIN)
    for i in range(3):
        y = TOP + i * ROW
        client = d.box(18, y, 100, H, "navegador", tone=PLAIN)
        d.line(client.right(), (138, client.right()[1]), (138, mid), proxy.left())
        server = d.box(540, y, 104, H, f"uvicorn {i + 1}", tone=PLAIN)
        d.line(nginx.right(), (522, mid), (522, server.left()[1]), server.left())
    for a, b in ((proxy.right(), net.left()), (net.right(), nginx.left())):
        for dy in (-2.5, 2.5):
            d.line((a[0], a[1] + dy), (b[0], b[1] + dy), color=BLUE)
    return d.svg()
