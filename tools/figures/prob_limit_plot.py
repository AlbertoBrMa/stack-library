"""La densidad de Irwin-Hall de los capítulos 9 y 10 de *Probabilidad y procesos aleatorios*.

`uniform_sum_pdf` es la densidad de la suma de n uniformes en [0, 1], que dibujan las figuras de
la convolución (capítulo 9) y del teorema central del límite (capítulo 10). Los histogramas y las
rectas verticales de esas figuras son los comunes de `prob_plot`.
"""

import math

from figures.ode_plot import steady


def uniform_sum_pdf(x: float, n: int) -> float:
    """Densidad de U₁ + … + Uₙ con Uᵢ uniformes en [0, 1] (fórmula de Irwin-Hall)."""
    if not 0 <= x <= n:
        return 0.0
    total = sum((-1) ** k * math.comb(n, k) * (x - k) ** (n - 1) for k in range(math.floor(x) + 1))
    return steady(total / math.factorial(n - 1))


__all__ = ["uniform_sum_pdf"]
