"""Cadenas de Markov de los capítulos 18 y 19 de *Álgebra lineal*: única fuente de sus números.

- Las fuentes de alimentación del capítulo 18: estados sana, degradada y averiada, con las
  probabilidades semanales de pasar de uno a otro, sin reparación y con ella (0,5 por semana).
- La red de enlaces de referencia de los capítulos 18 y 19: siete páginas, A a G, con G colgante
  (sin enlaces de salida) y E y F formando una trampa; el factor de amortiguamiento, 0,85.
Las matrices son estocásticas por columnas: el elemento (i, j) es la probabilidad de ir de j a i.
"""

from collections.abc import Mapping, Sequence
from typing import Final

from figures.linalg import Matrix, mat_vec, solve

STATES: Final = ("S", "D", "A")
HEALTHY_STAY: Final = 0.97
HEALTHY_TO_DEGRADED: Final = 0.02
HEALTHY_TO_FAILED: Final = 0.01
DEGRADED_STAY: Final = 0.90
DEGRADED_TO_FAILED: Final = 0.10
REPAIR: Final = 0.5

PAGES: Final = "ABCDEFG"
LINKS: Final[Mapping[str, str]] = {
    "A": "BC", "B": "CD", "C": "A", "D": "CEG", "E": "F", "F": "E", "G": "",
}
DANGLING: Final = "G"
TRAP: Final = ("E", "F")
DAMPING: Final = 0.85


def reliability_chain(repair: float = 0.0) -> Matrix:
    """Transiciones semanales (S, D, A); `repair` es la probabilidad semanal de A a S."""
    return [[HEALTHY_STAY, 0.0, repair],
            [HEALTHY_TO_DEGRADED, DEGRADED_STAY, 0.0],
            [HEALTHY_TO_FAILED, DEGRADED_TO_FAILED, 1.0 - repair]]


def evolve(p: Sequence[Sequence[float]], start: Sequence[float], steps: int) -> list[list[float]]:
    """Repartos p₀, p₁, …, p_steps de pₖ₊₁ = P·pₖ."""
    history = [list(start)]
    for _ in range(steps):
        history.append(mat_vec(p, history[-1]))
    return history


def stationary(p: Sequence[Sequence[float]]) -> list[float]:
    """Reparto estacionario: (P - I)·π = 0 con la última ecuación cambiada por Σπ = 1."""
    n = len(p)
    rows = [[p[i][j] - (1.0 if i == j else 0.0) for j in range(n)] for i in range(n - 1)]
    rows.append([1.0] * n)
    return solve(rows, [0.0] * (n - 1) + [1.0])


def link_matrix(links: Mapping[str, str] = LINKS) -> Matrix:
    """Matriz de transición del paseante, con las páginas colgantes saltando a cualquier página."""
    n = len(PAGES)
    m = [[0.0] * n for _ in range(n)]
    for origin, targets in links.items():
        reach = targets or PAGES
        for target in reach:
            m[PAGES.index(target)][PAGES.index(origin)] = 1 / len(reach)
    return m


def google_step(m: Sequence[Sequence[float]], p: Sequence[float], alpha: float) -> list[float]:
    """alpha·M·p más (1 - alpha)/n en cada página: G·p sin formar G."""
    teleport = (1 - alpha) * sum(p) / len(p)
    return [alpha * x + teleport for x in mat_vec(m, p)]


def pagerank_changes(alpha: float, steps: int) -> list[float]:
    """‖pₖ₊₁ - pₖ‖₁ del método de la potencia en la red de referencia, desde el reparto uniforme."""
    m = link_matrix()
    p = [1 / len(PAGES)] * len(PAGES)
    changes = []
    for _ in range(steps):
        new = google_step(m, p, alpha)
        changes.append(sum(abs(a - b) for a, b in zip(new, p, strict=True)))
        p = new
    return changes


def pagerank(alpha: float = DAMPING, steps: int = 400) -> dict[str, float]:
    m = link_matrix()
    p = [1 / len(PAGES)] * len(PAGES)
    for _ in range(steps):
        p = google_step(m, p, alpha)
    return dict(zip(PAGES, p, strict=True))


__all__ = [
    "DAMPING", "DANGLING", "DEGRADED_STAY", "DEGRADED_TO_FAILED", "HEALTHY_STAY",
    "HEALTHY_TO_DEGRADED", "HEALTHY_TO_FAILED", "LINKS", "PAGES", "REPAIR", "STATES", "TRAP",
    "evolve", "google_step", "link_matrix", "pagerank", "pagerank_changes", "reliability_chain",
    "stationary",
]
