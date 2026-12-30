"""La placa del proyecto final (capítulo 24) de *Ecuaciones diferenciales*: calor en 2D.

El SOT-223 del capítulo 19 de *Diseño de placas* sobre un cuadrado de cobre de 1 oz en el centro
de una placa cuadrada de FR-4 de 1,6 mm, con h = 10 W/(m²·K) por cara. La placa se parte en
celdas cuadradas de lado `CELL` (1/21 de pulgada, para que 1 in² sean 21 x 21 celdas); cada celda
es un nudo con su conductancia hacia las cuatro vecinas (media armónica de la conductancia por
cuadro de las dos), su conductancia al aire por las dos caras y su capacidad térmica.

- `build`: la placa; `apply`: el calor que sale de cada celda; `conjugate_gradient`: resuelve
  con gradiente conjugado y precondicionador de Jacobi;
- `steady_state` y `theta_ja`: el estacionario con la potencia repartida bajo la lengüeta;
- `transient`: Euler implícito con pasos que crecen, y `lumped`: el modelo de un nudo de *Diseño
  de placas* 19, para comparar.

Las funciones devuelven números en bruto; las figuras los pasan por `ode_plot.steady`.
"""

import itertools
import math
from typing import Final, NamedTuple

K_CU: Final = 390.0                  # W/(m·K)
T_CU: Final = 35e-6                  # m, 1 oz
K_FR4: Final = 0.4                   # W/(m·K)
T_FR4: Final = 1.6e-3                # m
H_FACE: Final = 10.0                 # W/(m²·K) por cara
CV_CU: Final = 3.45e6                # J/(m³·K)
CV_FR4: Final = 2.0e6                # J/(m³·K), orden de magnitud
INCH: Final = 25.4e-3                # m
CELLS_PER_INCH: Final = 21
CELL: Final = INCH / CELLS_PER_INCH  # m
BOARD_CELLS: Final = 59              # 71,4 mm: el área del círculo de 40 mm de radio
COPPER_CELLS: Final = 21             # 1 in²
TAB_CELLS: Final = (3, 5)            # ancho y alto: 3,6 x 6,0 mm, unos 22 mm²
R_JB: Final = 10.4                   # °C/W, RθJB de la hoja del LM1117
POWER: Final = 0.28                  # W, el regulador de la mesa de *Diseño de placas* 19
AMBIENT: Final = 25.0                # °C
TOLERANCE: Final = 1e-10
STEP_TOLERANCE: Final = 1e-8
MAX_ITERATIONS: Final = 10_000
FIRST_STEP: Final = 1.0              # s
STEP_GROWTH: Final = 1.1
MAX_STEP: Final = 30.0               # s
LUMPED_R: Final = 55.6               # °C/W, de la placa al aire (66 - 10,4)
LUMPED_C: Final = 2.14               # J/K, la placa bajo 1 in²
ONE_TAU: Final = 1 - math.exp(-1)    # el 63,2 %


class NoConvergenceError(ArithmeticError):
    def __init__(self) -> None:
        super().__init__("el gradiente conjugado no converge")


class Board(NamedTuple):
    n: int
    east: list[float]
    south: list[float]
    air: list[float]
    capacity: list[float]
    tab: list[int]


def _centred(i: int, n: int, width: int) -> bool:
    start = (n - width) // 2
    return start <= i < start + width


def build(n: int = BOARD_CELLS, copper: int = COPPER_CELLS,
          tab: tuple[int, int] = TAB_CELLS, cell: float = CELL) -> Board:
    """Placa de n x n celdas con `copper` x `copper` de cobre y la lengüeta en el centro."""
    sheet: list[float] = []
    capacity: list[float] = []
    tab_cells: list[int] = []
    for i in range(n):
        for j in range(n):
            cu = _centred(i, n, copper) and _centred(j, n, copper)
            sheet.append(K_FR4 * T_FR4 + (K_CU * T_CU if cu else 0.0))
            capacity.append(cell**2 * (CV_FR4 * T_FR4 + (CV_CU * T_CU if cu else 0.0)))
            if _centred(i, n, tab[1]) and _centred(j, n, tab[0]):
                tab_cells.append(i * n + j)

    def link(a: int, b: int) -> float:
        return 2 * sheet[a] * sheet[b] / (sheet[a] + sheet[b])

    east = [link(k, k + 1) if k % n < n - 1 else 0.0 for k in range(n * n)]
    south = [link(k, k + n) if k + n < n * n else 0.0 for k in range(n * n)]
    return Board(n, east, south, [2 * H_FACE * cell**2] * (n * n), capacity, tab_cells)


def _diagonal(board: Board, extra: list[float]) -> list[float]:
    n = board.n
    west = [0.0, *board.east[:-1]]
    north = [0.0] * n + board.south[:-n]
    return [a + e + w + s + u + x for a, e, w, s, u, x in
            zip(board.air, board.east, west, board.south, north, extra, strict=True)]


def apply(board: Board, temps: list[float], extra: list[float]) -> list[float]:
    """Calor que sale de cada celda (W) con las subidas `temps`, más extra·T en la diagonal."""
    n = board.n
    west = [0.0, *board.east[:-1]]
    north = [0.0] * n + board.south[:-n]
    right = [*temps[1:], 0.0]
    left = [0.0, *temps[:-1]]
    down = temps[n:] + [0.0] * n
    up = [0.0] * n + temps[:-n]
    diag = _diagonal(board, extra)
    return [d * t - e * r - w * lf - s * dn - u * upv for d, t, e, r, w, lf, s, dn, u, upv in
            zip(diag, temps, board.east, right, west, left, board.south, down, north, up,
                strict=True)]


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def conjugate_gradient(board: Board, rhs: list[float], start: list[float],
                       extra: list[float], tol: float = TOLERANCE) -> tuple[list[float], int]:
    """Resuelve (A + diag(extra))·T = rhs desde `start`; devuelve T y las iteraciones."""
    diag = _diagonal(board, extra)
    x = list(start)
    r = [b - a for b, a in zip(rhs, apply(board, x, extra), strict=True)]
    z = [ri / di for ri, di in zip(r, diag, strict=True)]
    direction = list(z)
    rz = _dot(r, z)
    limit = tol**2 * _dot(rhs, rhs)
    for iteration in range(1, MAX_ITERATIONS + 1):
        ad = apply(board, direction, extra)
        step = rz / _dot(direction, ad)
        x = [xi + step * di for xi, di in zip(x, direction, strict=True)]
        r = [ri - step * ai for ri, ai in zip(r, ad, strict=True)]
        if _dot(r, r) < limit:
            return x, iteration
        z = [ri / di for ri, di in zip(r, diag, strict=True)]
        rz_new = _dot(r, z)
        direction = [zi + rz_new / rz * di for zi, di in zip(z, direction, strict=True)]
        rz = rz_new
    raise NoConvergenceError


def source(board: Board, power: float) -> list[float]:
    """La potencia repartida a partes iguales entre las celdas de la lengüeta."""
    rhs = [0.0] * board.n**2
    for k in board.tab:
        rhs[k] = power / len(board.tab)
    return rhs


def tab_mean(board: Board, temps: list[float]) -> float:
    return sum(temps[k] for k in board.tab) / len(board.tab)


def steady_state(board: Board, power: float = POWER) -> list[float]:
    zeros = [0.0] * board.n**2
    return conjugate_gradient(board, source(board, power), zeros, zeros)[0]


def theta_ja(board: Board) -> float:
    """RθJA en °C/W: RθJB más la subida media de la lengüeta por vatio."""
    return R_JB + tab_mean(board, steady_state(board, 1.0))


def transient(board: Board, t_final: float, power: float = POWER) -> list[tuple[float, float]]:
    """Subida de la unión (K) en el tiempo, con Euler implícito y pasos que crecen."""
    temps = [0.0] * board.n**2
    rhs = source(board, power)
    t, dt = 0.0, FIRST_STEP
    curve = [(0.0, 0.0)]
    while t < t_final:
        extra = [c / dt for c in board.capacity]
        stored = [b + e * v for b, e, v in zip(rhs, extra, temps, strict=True)]
        temps = conjugate_gradient(board, stored, temps, extra, STEP_TOLERANCE)[0]
        t += dt
        curve.append((t, R_JB * power + tab_mean(board, temps)))
        dt = min(dt * STEP_GROWTH, MAX_STEP)
    return curve


def lumped(t: float, power: float = POWER) -> float:
    """Subida de la unión en el modelo de un nudo: RθJB y la placa como un RC."""
    if t <= 0:
        return 0.0
    return power * (R_JB + LUMPED_R * (1 - math.exp(-t / (LUMPED_R * LUMPED_C))))


def crossing(curve: list[tuple[float, float]], level: float) -> float:
    """Primer instante en que la curva llega a `level`, interpolando entre puntos."""
    for (ta, va), (tb, vb) in itertools.pairwise(curve):
        if vb >= level:
            return ta + (level - va) * (tb - ta) / (vb - va)
    return math.inf
