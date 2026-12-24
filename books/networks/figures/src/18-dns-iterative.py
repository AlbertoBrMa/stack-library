"""Capítulo 18: la resolución iterativa de wikipedia.org (raíz, TLD y autoritativo)."""

from figures.networks_ladder import Actor, Arrow, Step, ladder

STUB, REC, ROOT, TLD, AUTH = "Tu programa", "Recursivo", "Raíz", "TLD org", "Wikipedia"
QUERY = "¿wikipedia.org A?"


def draw() -> str:
    return ladder(
        [
            Actor(STUB, "resolutor stub"),
            Actor(REC, "con caché"),
            Actor(ROOT, "zona «.»"),
            Actor(TLD, "autoritativos"),
            Actor(AUTH, "ns0.wikimedia.org"),
        ],
        [
            Step(Arrow(STUB, REC, QUERY, "RD = 1", mono=False, small=True)),
            Step(Arrow(REC, ROOT, QUERY, mono=False, small=True)),
            Step(Arrow(ROOT, REC, "referencia", "NS de org + glue", dashed=True,
                       mono=False, small=True)),
            Step(Arrow(REC, TLD, QUERY, mono=False, small=True)),
            Step(Arrow(TLD, REC, "referencia", "NS ns0.wikimedia.org + glue", dashed=True,
                       mono=False, small=True)),
            Step(Arrow(REC, AUTH, QUERY, mono=False, small=True)),
            Step(Arrow(AUTH, REC, "respuesta A", "flag AA (autoritativa)", highlight=True,
                       mono=False, small=True)),
            Step(Arrow(REC, STUB, "respuesta A", "queda en caché", highlight=True,
                       mono=False, small=True)),
        ],
        spacing=132,
        head_width=124,
    )
