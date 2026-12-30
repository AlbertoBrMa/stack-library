# Proyecto: simulación térmica de una placa

En el capítulo 19 de *Diseño de placas* calculaste cuánto se calienta un regulador LM1117 en SOT-223 soldado a una pulgada cuadrada de cobre con dos modelos de juguete. El estacionario salía de un **modelo de lámina** con simetría circular: anillos concéntricos de cobre y FR-4, cada uno con una resistencia hacia el siguiente y otra hacia el aire, resueltos como una escalera; daba 64 °C/W frente a los 66 de la hoja de datos. El transitorio salía de un **solo nudo**: toda la placa bajo la pulgada cuadrada a la misma temperatura, con 2,14 J/K de capacidad y 55,6 °C/W hacia el aire, una constante de tiempo de 119 s. Los dos dejaban preguntas abiertas: el cobre es un cuadrado y la lengüeta un rectángulo, y la placa no está a una temperatura única mientras se calienta.

Vas a responderlas con la ecuación del calor en dos dimensiones. La placa se parte en 3481 celdas de 1,2 mm: el método de las líneas del capítulo 21, en un plano. El estacionario es un sistema lineal grande y disperso, que resolverás con **gradiente conjugado** (capítulo 24 de *Álgebra lineal*); el transitorio, una EDO rígida (capítulo 16), que integrarás con **Euler implícito** y pasos que crecen. Al final compararás la RθJA con la tabla del LM1117 y con el modelo de lámina, y la subida de temperatura con la del nudo único, y medirás cuánto tarda la placa en llegar al 63 %. Repasa los capítulos 20 (la ecuación del calor y la aleta), 21 (diferencias finitas e implícitos), 22 (Laplace en una rejilla) y 16 (rigidez), y el 19 de *Diseño de placas*, de donde salen todos los datos.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `typing` y, para las pruebas, `random`).

## Qué vas a construir

La placa es una lámina delgada: 1,6 mm de FR-4 frente a decenas de milímetros de ancho. La temperatura apenas cambia a través del espesor: cruzarlo cuesta t/k = 0,004 m²·K/W, frente al 0,1 m²·K/W (1/h) que cuesta entregar el calor al aire, un 4 %. Basta con una temperatura por punto del plano, T(x, y, t), en kelvin sobre el aire. Un trozo de placa de lado Δ intercambia calor con sus vecinos a través de la **conductancia por cuadro** de sus capas, κ = k_Cu·t_Cu + k_FR4·t_FR4 (en W/K; 0,0137 del cobre de 1 oz más 0,00064 del FR-4), lo pierde por sus dos caras con h = 10 W/(m²·K) y lo acumula con una capacidad por unidad de área c = ρc_Cu·t_Cu + ρc_FR4·t_FR4. El balance de energía del capítulo 20, hecho en un plano, da

```text
c·∂T/∂t = ∇·(κ ∇T) − 2h·T + q(x, y)
```

con q la potencia por unidad de área bajo la lengüeta. Es la ecuación de la aleta (capítulo 20) en dos dimensiones y con coeficientes que cambian de sitio: κ es 22 veces mayor sobre el cobre que fuera.

La rejilla: celdas cuadradas de Δ = 25,4/21 mm ≈ 1,21 mm, para que la pulgada cuadrada de cobre sean exactamente 21 × 21 celdas. La placa tiene 59 × 59 celdas, 71,4 mm de lado: casi la misma área que el círculo de 40 mm de radio del modelo de lámina. La lengüeta, de unos 3,3 × 6,5 mm, son 3 × 5 celdas en el centro (3,6 × 6,0 mm, 22 mm²). Cada celda es un nudo de un circuito térmico:

- hacia cada vecina, la conductancia de dos medias celdas en serie: cada media celda tiene 1/(2κ) de resistencia (media longitud por todo el ancho), así que la conexión vale 2·κ_i·κ_j/(κ_i + κ_j), la **media armónica**. Dentro del cobre es κ_Cu; en el borde del cobre, casi el doble de la del FR-4, porque manda la mitad que peor conduce;
- hacia el aire, 2·h·Δ², por las dos caras;
- su capacidad, Δ²·c;
- en los bordes de la placa, nada: el canto de 1,6 mm pierde poco, y se trata como aislado.

La potencia P se reparte a partes iguales entre las 15 celdas de la lengüeta, y la unión está por encima de la media de esas celdas lo que marca la RθJB de la hoja: T_j = T_lengüeta + 10,4·P. Así se usa la misma RθJB que en *Diseño de placas*, y la RθJA del modelo es (T_j sobre el aire)/P.

```py
placa = construir_placa(59, 21)            # 59 × 59 celdas, 21 × 21 de cobre
placa.n, len(placa.lengueta)               # (59, 15)
T = estacionario(placa, 0.28)
round(max(T), 2)                           # 16.33 K sobre el aire, bajo la lengüeta
sum(a * t for a, t in zip(placa.aire, T))  # 0.28: todo el calor sale al aire
theta_ja(placa)                            # 66.22... °C/W
curva = transitorio(placa, 0.28, 1200.0)
len(curva), curva[1]                       # (68, (1.0, 4.477...))
cruce(curva, (1 - math.exp(-1)) * 0.28 * theta_ja(placa))   # 56.17... s
```

- `Placa`: una `NamedTuple` con `n` (celdas por lado) y cinco listas de n² elementos o menos, con las celdas numeradas por filas, k = i·n + j: `este` (conductancia con la celda de la derecha, 0 en la última columna), `sur` (con la de abajo, 0 en la última fila), `aire`, `capacidad` y `lengueta` (los índices de las celdas bajo la lengüeta).
- `construir_placa(n, n_cobre, lengueta=(3, 5), celda=CELDA) -> Placa`: n × n celdas con un cuadrado de n_cobre × n_cobre de cobre y la lengüeta (ancho × alto, en celdas) centrados. Usa n y tamaños impares para que el centro sea una celda.
- `aplicar(placa, T, extra=None) -> list`: el calor que sale de cada celda con las temperaturas T, es decir, el producto A·**T** de la matriz de conductancias; con `extra`, suma además extra_k·T_k a cada celda.
- `gradiente_conjugado(placa, b, x0, extra=None, tol=1e-10) -> (list, int)`: resuelve (A + diag(extra))·**T** = **b** desde x0 y devuelve la solución y las iteraciones.
- `estacionario(placa, potencia) -> list` y `theta_ja(placa) -> float`: las temperaturas con la potencia repartida bajo la lengüeta y la RθJA en °C/W.
- `transitorio(placa, potencia, t_final, dt0=1.0, crecimiento=1.1, dt_max=30.0) -> list`: los puntos (t, subida de la unión) desde (0, 0) hasta pasar de t_final, con Euler implícito y un paso que empieza en dt0 y crece en cada paso hasta dt_max.
- `cruce(curva, nivel) -> float | None`: el primer instante en que la curva llega a `nivel`, interpolando entre puntos, o `None` si no llega.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(construir_placa, aplicar, gradiente_conjugado, estacionario, theta_ja, transitorio, cruce)` cuando creas que tienes una etapa terminada. Las de la etapa 4 usan la placa completa: con la solución, todas tardan un par de segundos.

```python
import math
import random


def comprobar(construir_placa, aplicar, gradiente_conjugado, estacionario, theta_ja, transitorio, cruce):
    cerca = lambda a, b, rel=1e-9: abs(a - b) <= rel * max(abs(a), abs(b), 1e-300)
    azar = random.Random(24)

    # Etapa 1: la rejilla
    p = construir_placa(9, 3, (1, 1), celda=1e-3)
    cobre, fr4 = 390 * 35e-6 + 0.4 * 1.6e-3, 0.4 * 1.6e-3
    assert p.n == 9 and len(p.este) == len(p.sur) == len(p.aire) == 81 and p.lengueta == [40]
    assert cerca(p.este[3 * 9 + 3], cobre) and cerca(p.este[0], fr4)
    assert cerca(p.este[3 * 9 + 5], 2 * cobre * fr4 / (cobre + fr4)), "media armónica en el borde del cobre"
    assert p.este[8] == 0 and p.sur[72] == 0, "sin vecinos fuera de la placa"
    assert cerca(sum(p.aire), 2 * 10 * (9e-3) ** 2)
    assert cerca(sum(p.capacidad), 81e-6 * 1.6e-3 * 2e6 + 9e-6 * 35e-6 * 3.45e6)
    assert len(construir_placa(59, 21).lengueta) == 15

    # Etapa 2: el balance de cada celda
    uno = aplicar(p, [1.0] * 81)
    assert all(cerca(a, b) for a, b in zip(uno, p.aire)), "sin diferencias, solo sale calor al aire"
    x = [azar.uniform(0, 10) for _ in range(81)]
    y = [azar.uniform(0, 10) for _ in range(81)]
    assert cerca(sum(aplicar(p, x)), sum(a * t for a, t in zip(p.aire, x))), "la conducción no crea calor"
    producto = lambda u, v: sum(a * b for a, b in zip(u, v))
    assert cerca(producto(x, aplicar(p, y)), producto(y, aplicar(p, x))), "la matriz es simétrica"
    extra = [azar.uniform(0, 1) for _ in range(81)]
    con = aplicar(p, x, extra)
    assert all(cerca(c - s, e * t, 1e-7) for c, s, e, t in zip(con, aplicar(p, x), extra, x))

    # Etapa 3: el gradiente conjugado
    T, iteraciones = gradiente_conjugado(p, [3 * a for a in p.aire], [0.0] * 81)
    assert all(abs(t - 3) < 1e-8 for t in T) and iteraciones < 81
    b = [azar.uniform(-1, 1) for _ in range(81)]
    T, _ = gradiente_conjugado(p, b, [0.0] * 81)
    assert max(abs(r - s) for r, s in zip(aplicar(p, T), b)) < 1e-9 * max(map(abs, b))
    n, celda = 40, 2e-3
    tira = construir_placa(n, n, (1, 1), celda=celda)
    borde = [1 / n if k % n == 0 else 0.0 for k in range(n * n)]
    T, iteraciones = gradiente_conjugado(tira, borde, [0.0] * n * n)
    m, largo = math.sqrt(2 * 10 / cobre), n * celda
    perfil = lambda x: math.cosh(m * (largo - x))
    for j in (10, 20, 39):
        cociente = (T[5 * n + j] / T[5 * n]) / (perfil((j + 0.5) * celda) / perfil(celda / 2))
        assert abs(cociente - 1) < 2e-3, ("la aleta de cobre", j, cociente)
    assert iteraciones < 300

    # Etapa 4: el estacionario y la RθJA
    placa = construir_placa(59, 21)
    T = estacionario(placa, 0.28)
    assert cerca(sum(a * t for a, t in zip(placa.aire, T)), 0.28, 1e-8), "todo el calor sale al aire"
    espejo = lambda k: (58 - k // 59) * 59 + (58 - k % 59)
    assert max(abs(T[k] - T[espejo(k)]) for k in range(59 * 59)) < 1e-8, "simetría"
    assert max(T) == max(T[k] for k in placa.lengueta)
    una = theta_ja(placa)
    assert 62 < una < 70, ("1 in² de cobre: la tabla da 66 y el modelo de lámina 64", una)
    assert theta_ja(construir_placa(59, 11)) > una > theta_ja(construir_placa(59, 41))
    assert theta_ja(construir_placa(59, 41)) - theta_ja(construir_placa(59, 59)) < 3, "el cobre lejano"

    # Etapa 5: el transitorio
    sola = construir_placa(1, 1, (1, 1))
    c, g = sola.capacidad[0], sola.aire[0]
    curva = transitorio(sola, 1.0, 10.0, dt0=1.0, crecimiento=1.0, dt_max=1.0)
    t = 0.0
    for (tiempo, subida), k in zip(curva[1:], range(1, 11)):
        t = (c * t + 1.0) / (c + g)
        assert cerca(tiempo, k) and cerca(subida, 10.4 + t, 1e-8), "Euler implícito en un nudo"
    assert curva[0] == (0.0, 0.0) and len(curva) == 11
    chica = construir_placa(15, 5, (1, 1))
    curva = transitorio(chica, 0.5, 3000.0)
    pasos = [b[0] - a[0] for a, b in zip(curva, curva[1:])]
    assert pasos[0] == 1.0 and max(pasos) <= 30.0 + 1e-12 and curva[-1][0] >= 3000
    assert all(b[1] >= a[1] for a, b in zip(curva, curva[1:])), "calentar no enfría"
    final = 0.5 * (10.4 + estacionario(chica, 1.0)[chica.lengueta[0]])
    assert abs(curva[-1][1] - final) < 1e-3 * final

    # Etapa 6: el tiempo hasta el 63 %
    assert cruce([(0.0, 0.0), (1.0, 1.0), (2.0, 2.0)], 1.5) == 1.5
    exponencial = [(k / 100, 1 - math.exp(-k / 100)) for k in range(1001)]
    assert abs(cruce(exponencial, 1 - math.exp(-1)) - 1) < 1e-4
    assert cruce(exponencial, 2.0) is None
    return "todas las pruebas superadas"
```

## Etapa 1: la rejilla

Recorre las celdas fila a fila y, para cada una, decide si está sobre el cobre y bajo la lengüeta comparando su fila y su columna con el tramo centrado: un cuadrado de ancho a en una placa de n celdas empieza en (n − a)//2. Guarda la conductancia por cuadro de cada celda y su capacidad, y calcula después las conexiones con la media armónica. Con n = 9, un cobre de 3 y una lengüeta de 1 × 1, la lengüeta es la celda 40, la del centro, y la conexión entre una celda de cobre y una de FR-4 vale 0,00122 W/K, menos del doble de la del FR-4 solo: el cobre no ayuda a cruzar su borde.

Las unidades son las del Sistema Internacional en todo el programa: metros, vatios, kelvin, julios. La capacidad del FR-4, 2 J/(cm³·K), es 2·10⁶ J/(m³·K), y la del cobre, 3,45·10⁶; las dos son las de *Diseño de placas* 19.

<details class="ej" markdown="1">
<summary>Pista: por qué la media armónica y no la aritmética</summary>

Entre los centros de dos celdas vecinas hay media celda de cada una, en serie. Las resistencias en serie se suman: 1/(2κ_i) + 1/(2κ_j). Si una es de cobre y la otra de FR-4, la suma la domina la del FR-4, y la conductancia queda en 2·κ_FR4 aproximadamente. Con la media aritmética, (κ_i + κ_j)/2, el borde del cobre conduciría como medio cobre, y el calor saltaría al FR-4 once veces mejor de lo que puede: la RθJA saldría más baja de la cuenta. Es el mismo cuidado que el capítulo 21 tuvo con las condiciones de contorno: lo que pasa en las fronteras entre materiales decide el resultado.
</details>

<details class="ej" markdown="1">
<summary>Pista: los bordes de la placa</summary>

Guarda una conductancia 0 hacia fuera de la placa: la celda k no tiene vecina a la derecha si k % n == n − 1, ni debajo si k ≥ n² − n. Así el borde aislado no necesita ningún caso especial en las etapas siguientes: multiplicar por cero hace el trabajo.
</details>

## Etapa 2: el balance de cada celda

`aplicar` es el corazón del programa: dado un vector de temperaturas, devuelve cuánto calor sale de cada celda, que es lo que hay que igualar a la potencia que entra. Para la celda k es

```text
(aire_k + suma de sus conductancias)·T_k − Σ conductancia_kv·T_v
```

sumando sobre sus vecinas v. La conductancia con la vecina de la izquierda es la `este` de la celda k − 1, y la de arriba, la `sur` de la celda k − n. Las pruebas comprueban tres propiedades de cualquier balance de calor bien escrito: con todo a la misma temperatura solo sale lo que se lleva el aire; la suma de lo que sale de todas las celdas es lo que se lleva el aire (la conducción solo mueve calor); y la matriz es **simétrica**, x·(A·y) = y·(A·x), porque la conductancia de k a v es la de v a k.

<details class="ej" markdown="1">
<summary>Pista: hacerlo rápido sin numpy</summary>

El gradiente conjugado llamará a `aplicar` cientos de veces con 3481 celdas, y en Python puro el bucle importa. En lugar de recorrer las celdas con índices, construye cuatro listas desplazadas de T (la vecina de la derecha de cada celda es `T[1:] + [0.0]`, la de abajo `T[n:] + [0.0] * n`, y así) y las de conductancias hacia el oeste y el norte (`[0.0] + este[:-1]` y `[0.0] * n + sur[:-n]`), y combina todo con un solo `zip` en una comprensión de listas. Los ceros de los bordes cuadran solos: donde la vecina no existe, la conductancia es 0. Así, una llamada tarda menos de un milisegundo.
</details>

## Etapa 3: el gradiente conjugado

El estacionario es A·**T** = **b**, con A simétrica y definida positiva: cada celda pierde algo al aire, así que la diagonal domina, y la energía **T**·A·**T** es la suma de conductancia × diferencia² más el aire × T², positiva para cualquier **T** no nula. Es el sistema para el que se inventó el **gradiente conjugado** (capítulo 24 de *Álgebra lineal*): no necesita la matriz, solo saber multiplicarla por un vector (tu `aplicar`), y converge en muchas menos iteraciones que Jacobi o Gauss-Seidel (capítulo 22). Usa el precondicionador de Jacobi: dividir el residuo por la diagonal antes de cada paso. Aquí importa, porque las celdas de cobre tienen una diagonal 22 veces mayor que las de FR-4.

La segunda prueba de esta etapa es una comprobación física: una tira de 80 mm toda de cobre, calentada a lo largo de un borde. El calor solo avanza en una dirección, y la solución tiene que ser la de la aleta con la punta aislada del capítulo 20, θ ∝ cosh(m·(L − x)) con m = √(2h/κ): la longitud característica 1/m es de 26,7 mm (los 26 de *Diseño de placas*, que no contaban el FR-4). La rejilla de 2 mm la reproduce con un error del 0,07 %.

<details class="ej" markdown="1">
<summary>Pista: el algoritmo con precondicionador</summary>

Con **r** = **b** − A·**x**, **z** = **r**/diag y **p** = **z**, cada vuelta calcula A·**p**, el paso α = (**r**·**z**)/(**p**·A·**p**), avanza **x** += α·**p** y **r** −= α·A·**p**, comprueba si |**r**| < tol·|**b**|, y si no, recalcula **z** = **r**/diag, β = (**r**·**z**)_nuevo/(**r**·**z**)_antes y **p** = **z** + β·**p**. Una sola llamada a `aplicar` por vuelta. Compara los cuadrados de las normas para no calcular raíces.
</details>

<details class="ej" markdown="1">
<summary>Pista: el término extra</summary>

El transitorio de la etapa 5 resuelve en cada paso (C/Δt + A)·**T** = **b**, que es la misma matriz con más diagonal. Si `aplicar` y la diagonal del precondicionador aceptan el vector `extra`, el mismo gradiente conjugado sirve para las dos etapas, y con más diagonal converge todavía más deprisa.
</details>

## Etapa 4: el estacionario y la tabla de la hoja

Con las tres piezas, `estacionario` es montar el vector de potencias (P/15 en cada celda de la lengüeta, cero en las demás) y resolver desde cero, y `theta_ja` es la media de la lengüeta con 1 W más la RθJB. Con 1 in² de cobre tienes que obtener 66,2 °C/W: la hoja del LM1117 da 66 y el modelo de lámina, 64. Prueba con otros cobres:

| Cobre (celdas) | 11 × 11 | 15 × 15 | 21 × 21 | 29 × 29 | 41 × 41 | 59 × 59 |
|---|---|---|---|---|---|---|
| Área (in²) | 0,27 | 0,51 | 1,00 | 1,91 | 3,81 | 7,89 |
| RθJA de la simulación (°C/W) | 113,7 | 86,6 | 66,2 | 53,8 | 46,3 | 43,6 |
| Hoja del LM1117 | 84 (0,3 in²) | 75 (0,53) | 66 | | | |
| Modelo de lámina | 108 (0,3 in²) | 84 (0,53) | 64 | 51 (2 in²) | 43 (4) | 41 (8) |

![Gráfica de la resistencia térmica unión-ambiente, de 0 a 150 °C/W, frente al área de cobre, de 0 a 8 pulgadas cuadradas. Los puntos amarillos son la tabla de la hoja del LM1117: 136 y 123 °C/W con casi nada de cobre, 84 con 0,3 in², 75 con 0,53, 69 con 0,76 y 66 con 1. La línea azul con puntos es la simulación 2D: 113,7 con 0,27 in², 86,6 con 0,51, 66,2 con 1, 53,8 con 1,91, 46,3 con 3,81 y 43,6 con 7,89. La línea gris de trazos es el modelo de lámina, que va casi encima de la azul, un par de grados por debajo: 108, 84, 64, 51, 43 y 41. Las dos curvas de los modelos coinciden con la tabla en 1 in² y quedan por encima de ella con menos cobre.](figures/24-ode-theta-vs-copper.svg "La RθJA frente al área de cobre: la simulación 2D, el modelo de lámina y la hoja de datos")

La simulación y el modelo de lámina cuentan la misma física, y casi coinciden: la forma cuadrada del cobre y la rectangular de la lengüeta cambian la RθJA en un par de grados. Con poco cobre, los dos modelos quedan por encima de la tabla, por la razón que ya daba *Diseño de placas*: la placa de prueba de TI tiene el cobre de las otras patillas y las pistas, que ninguno de los dos modelos incluye. Y con mucho cobre, la curva se aplana: de 3,8 a 7,9 in², menos de 3 °C/W.

![Mapa de la placa vista desde arriba, de −35 a 35 mm en los dos ejes. El borde de la placa es un cuadrado negro de 71,4 mm de lado; en el centro, un cuadrado amarillo de 25,4 mm, el cobre, y dentro, un rectángulo azul de 3,6 por 6,0 mm, la lengüeta. Seis isotermas negras, con la placa disipando 0,28 W, marcan 14, 12, 8, 4, 2 y 1 K sobre el aire. La de 14 K es un óvalo pequeño que rodea la lengüeta; la de 12, un círculo de unos 14 mm de diámetro dentro del cobre; la de 8 K es un cuadrado de esquinas redondeadas justo por fuera del borde del cobre; las de 4, 2 y 1 K, cada vez más redondeadas, a unos 6, 9 y 13 mm por fuera del cobre. Una leyenda a la derecha identifica el cobre, la lengüeta y la potencia.](figures/24-ode-board-isotherms.svg "Isotermas de la placa con 1 in² de cobre y 0,28 W: el cobre casi isotermo y la caída brusca en el FR-4")

El mapa enseña por qué funciona el modelo de lámina. Sobre el cobre la temperatura apenas cambia, de 16,3 K bajo la lengüeta a 10,8 en el borde del cobre: el cobre es una aleta con 26,7 mm de longitud característica, más que su propio tamaño. En el FR-4, la caída es brusca: de 9,6 K en la primera celda fuera del cobre a 1 K a 13 mm, con la longitud característica de 5,7 mm de *Diseño de placas*. El FR-4 de las esquinas de la placa está a 0,05 K: ese material no hace nada.

<details class="ej" markdown="1">
<summary>Pista: cuántas iteraciones esperar</summary>

Con la placa completa y la tolerancia de 10⁻¹⁰, el gradiente conjugado con el precondicionador de Jacobi converge en 136 iteraciones (136 productos por la matriz); sin precondicionador, en 444. En mis pruebas, Gauss-Seidel necesita unos 10.500 barridos para la misma precisión, y SOR con ω = 1,9, unos 450. Si ves miles de iteraciones, mira primero el precondicionador; si no converge nunca, comprueba la simetría de `aplicar` con la prueba de la etapa 2, porque el gradiente conjugado solo funciona con matrices simétricas.
</details>

## Etapa 5: el transitorio

El sistema semidiscreto es C·**T**′ = −A·**T** + **b**, con C la diagonal de capacidades. Es rígido, como el método de las líneas del capítulo 21: la escala de tiempo más rápida es la de una celda de cobre que reparte calor con sus vecinas, y la más lenta, la de la placa entera entregándolo al aire. Por el círculo de Gershgorin, el autovalor más negativo de C⁻¹·A no pasa de 23,5 s⁻¹, así que Euler explícito necesitaría pasos de menos de 0,085 s (2/23,5) para no explotar: más de 14.000 pasos para simular 20 minutos. Euler implícito (capítulo 16) no tiene límite de estabilidad:

```text
(C/Δt + A)·T_nuevo = (C/Δt)·T + b
```

Cada paso es un sistema como el del estacionario, con la diagonal reforzada, que resuelves con el gradiente conjugado de la etapa 3 empezando desde la temperatura del paso anterior. El paso puede crecer a medida que la placa se calma: empieza en 1 s, multiplícalo por 1,1 en cada paso y no pases de 30 s. Con eso, 20 minutos son 67 pasos. Guarda en cada paso la subida de la unión, media de la lengüeta más RθJB·P.

La primera prueba de esta etapa usa una placa de una sola celda, donde Euler implícito tiene una fórmula cerrada: T_nuevo = (C·T + Δt·P)/(C + Δt·g). La segunda, una placa pequeña que, tras 50 minutos, tiene que haber llegado al estacionario de la etapa 4.

<details class="ej" markdown="1">
<summary>Pista: por qué no Crank-Nicolson</summary>

Crank-Nicolson es de orden 2 y Euler implícito de orden 1, pero el primero no amortigua los modos rápidos con pasos grandes: con Δt = 30 s, un modo de 23,5 s⁻¹ tiene un factor (1 − 352)/(1 + 352) ≈ −0,99 por paso, y oscila sin apagarse, como en el capítulo 21. Al encender el regulador hay un escalón de potencia, que excita justo esos modos. Euler implícito los aplasta (factor 1/(1 + 705)) y, con pasos que empiezan en 1 s, su error es pequeño donde la curva cambia deprisa. Si quieres orden 2 sin oscilaciones, BDF2 (capítulo 16) es la opción.
</details>

## Etapa 6: el tiempo hasta el 63 %

La pregunta que dejó abierta *Diseño de placas*: ¿cuánto tarda la placa? En un sistema de primer orden, la constante de tiempo es el instante en que la respuesta a un escalón llega a 1 − 1/e ≈ 63,2 % de su valor final. Con más de un modo ya no hay una constante de tiempo única, pero el instante del 63 % sigue siendo una buena medida de «cuánto tarda». `cruce` busca el primer par de puntos de la curva que rodea el nivel y lo interpola con una recta.

![Gráfica de la temperatura de la unión, de 25 a 45 °C, frente al tiempo, de 0 a 1200 s, con 0,28 W desde t = 0. La curva azul continua es la simulación 2D: salta a unos 28 °C al principio, llega a 36,9 °C al minuto y a 43,4 a los diez minutos. La amarilla de trazos es el modelo de un nudo de Diseño de placas: también salta casi 3 °C al principio pero sube más despacio, 34,1 °C al minuto. Una línea gris de trazos horizontal marca el estacionario, 43,5 °C. Dos puntos marcan el 63 % de la subida: el azul a los 56 s y el amarillo a los 99 s. A partir de unos 400 s las dos curvas van casi juntas.](figures/24-ode-board-transient.svg "La unión del LM1117 en el tiempo: la simulación 2D frente al modelo de un nudo")

La comparación con el nudo único tiene sorpresa. La simulación 2D va **por delante** al principio: 36,9 °C al minuto frente a 34,1, y el 63 % de la subida de la unión a los 56 s frente a 99. La razón es que la capacidad que ve la lengüeta en los primeros segundos no es la de toda la pulgada cuadrada, sino la del cobre y el FR-4 que tiene alrededor: se calienta primero lo cercano. A cambio, la cola es más larga: las celdas de FR-4 de fuera del cobre se calientan con constantes de tiempo propias, de casi tres minutos (la capacidad de una celda entre su conductancia al aire, 160 s), y la lengüeta tarda 600 s en llegar al 99 % de su subida, cuando un nudo con τ = 119 s llegaría en 550. A los diez minutos, los dos modelos coinciden en 43,4 °C. Es la lección de la serie de modos del capítulo 20: con muchos modos, la respuesta no es una exponencial.

<details class="ej" markdown="1">
<summary>Pista: el 63 % de qué</summary>

De la subida total de la unión, desde 0 hasta el estacionario (0,28 W × 66,2 °C/W = 18,5 K): el nivel es 0,632 × 18,5. La subida incluye los 2,9 K que la RθJB añade de golpe, sin capacidad. Si quitas ese salto y miras solo la lengüeta, el 63 % de su subida llega a los 76 s: sigue siendo más deprisa que los 119 s del nudo único.
</details>

## Para ir más allá

- **Radiación sin linealizar.** h = 10 W/(m²·K) junta convección y radiación a 50 °C. Sustituye la pérdida de cada celda por h_c·T + ε·σ·((T + T_a)⁴ − T_a⁴), como en la aleta que radia del capítulo 23. El estacionario deja de ser lineal: resuélvelo con Newton, con un gradiente conjugado para cada sistema lineal (la jacobiana sigue siendo simétrica).
- **Dos capas de cobre y vías térmicas.** Añade una segunda lámina para la cara de abajo, unida a la de arriba por el FR-4 (178 °C/W bajo la lengüeta, repartido por celdas) y por vías térmicas bajo la lengüeta (unos 190 °C/W cada una con los datos de *Diseño de placas* 19). El sistema dobla su tamaño y sigue siendo simétrico.
- **ADI.** El método de direcciones alternadas de Peaceman y Rachford resuelve cada paso del transitorio con sistemas tridiagonales, uno por fila y luego uno por columna, con el algoritmo de Thomas del capítulo 21. Compara su coste con el del gradiente conjugado.
- **Rejilla no uniforme.** El calor cambia deprisa cerca de la lengüeta y despacio en las esquinas. Una rejilla con celdas pequeñas en el centro y grandes fuera daría la misma RθJA con muchas menos celdas.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import math
from typing import NamedTuple

K_CU, T_CU = 390.0, 35e-6                    # W/(m·K) y m: cobre de 1 oz
K_FR4, T_FR4 = 0.4, 1.6e-3                   # W/(m·K) y m
CV_CU, CV_FR4 = 3.45e6, 2.0e6                # J/(m³·K)
H = 10.0                                     # W/(m²·K) por cara
CELDA = 25.4e-3 / 21                         # m: 21 celdas por pulgada
R_JB = 10.4                                  # °C/W, de la hoja del LM1117


class Placa(NamedTuple):
    n: int
    este: list
    sur: list
    aire: list
    capacidad: list
    lengueta: list


def centrada(i, n, ancho):
    inicio = (n - ancho) // 2
    return inicio <= i < inicio + ancho


def construir_placa(n, n_cobre, lengueta=(3, 5), celda=CELDA):
    cuadro, capacidad, bajo = [], [], []
    for i in range(n):
        for j in range(n):
            cobre = centrada(i, n, n_cobre) and centrada(j, n, n_cobre)
            cuadro.append(K_FR4 * T_FR4 + (K_CU * T_CU if cobre else 0.0))
            capacidad.append(celda**2 * (CV_FR4 * T_FR4 + (CV_CU * T_CU if cobre else 0.0)))
            if centrada(i, n, lengueta[1]) and centrada(j, n, lengueta[0]):
                bajo.append(i * n + j)
    enlace = lambda a, b: 2 * cuadro[a] * cuadro[b] / (cuadro[a] + cuadro[b])
    este = [enlace(k, k + 1) if k % n < n - 1 else 0.0 for k in range(n * n)]
    sur = [enlace(k, k + n) if k < n * n - n else 0.0 for k in range(n * n)]
    return Placa(n, este, sur, [2 * H * celda**2] * (n * n), capacidad, bajo)


def vecinos(placa):
    n = placa.n
    return placa.este, [0.0] + placa.este[:-1], placa.sur, [0.0] * n + placa.sur[:-n]


def diagonal(placa, extra):
    este, oeste, sur, norte = vecinos(placa)
    return [a + e + o + s + m + x for a, e, o, s, m, x in zip(placa.aire, este, oeste, sur, norte, extra)]


def aplicar(placa, T, extra=None):
    n = placa.n
    este, oeste, sur, norte = vecinos(placa)
    d = diagonal(placa, extra or [0.0] * (n * n))
    derecha, izquierda = T[1:] + [0.0], [0.0] + T[:-1]
    abajo, arriba = T[n:] + [0.0] * n, [0.0] * n + T[:-n]
    return [di * t - e * td - o * ti - s * tb - m * ta for di, t, e, td, o, ti, s, tb, m, ta
            in zip(d, T, este, derecha, oeste, izquierda, sur, abajo, norte, arriba)]


def producto(u, v):
    return sum(a * b for a, b in zip(u, v))


def gradiente_conjugado(placa, b, x0, extra=None, tol=1e-10, max_iter=10_000):
    extra = extra or [0.0] * (placa.n**2)
    d = diagonal(placa, extra)
    x = list(x0)
    r = [bi - ai for bi, ai in zip(b, aplicar(placa, x, extra))]
    z = [ri / di for ri, di in zip(r, d)]
    p, rz, limite = list(z), producto(r, z), tol**2 * producto(b, b)
    for iteracion in range(1, max_iter + 1):
        ap = aplicar(placa, p, extra)
        alfa = rz / producto(p, ap)
        x = [xi + alfa * pi for xi, pi in zip(x, p)]
        r = [ri - alfa * a for ri, a in zip(r, ap)]
        if producto(r, r) < limite:
            return x, iteracion
        z = [ri / di for ri, di in zip(r, d)]
        rz, rz_antes = producto(r, z), rz
        p = [zi + rz / rz_antes * pi for zi, pi in zip(z, p)]
    raise ArithmeticError("el gradiente conjugado no converge")


def fuente(placa, potencia):
    b = [0.0] * (placa.n**2)
    for k in placa.lengueta:
        b[k] = potencia / len(placa.lengueta)
    return b


def media_lengueta(placa, T):
    return sum(T[k] for k in placa.lengueta) / len(placa.lengueta)


def estacionario(placa, potencia):
    return gradiente_conjugado(placa, fuente(placa, potencia), [0.0] * (placa.n**2))[0]


def theta_ja(placa):
    return R_JB + media_lengueta(placa, estacionario(placa, 1.0))


def transitorio(placa, potencia, t_final, dt0=1.0, crecimiento=1.1, dt_max=30.0):
    T, b0 = [0.0] * (placa.n**2), fuente(placa, potencia)
    t, dt, curva = 0.0, dt0, [(0.0, 0.0)]
    while t < t_final:
        extra = [c / dt for c in placa.capacidad]
        b = [bi + e * v for bi, e, v in zip(b0, extra, T)]
        T, _ = gradiente_conjugado(placa, b, T, extra, tol=1e-8)
        t += dt
        curva.append((t, R_JB * potencia + media_lengueta(placa, T)))
        dt = min(dt * crecimiento, dt_max)
    return curva


def cruce(curva, nivel):
    for (ta, va), (tb, vb) in zip(curva, curva[1:]):
        if vb >= nivel:
            return ta + (nivel - va) * (tb - ta) / (vb - va)
    return None


placa = construir_placa(59, 21)
print(round(theta_ja(placa), 1), gradiente_conjugado(placa, fuente(placa, 1.0), [0.0] * 59**2)[1])  # => 66.2 136
cobres = (11, 15, 21, 29, 41, 59)
print([round((c / 21) ** 2, 2) for c in cobres])  # => [0.27, 0.51, 1.0, 1.91, 3.81, 7.89]
print([round(theta_ja(construir_placa(59, c)), 1) for c in cobres])  # => [113.7, 86.6, 66.2, 53.8, 46.3, 43.6]


def en(curva, t):
    for (ta, va), (tb, vb) in zip(curva, curva[1:]):
        if tb >= t:
            return va + (vb - va) * (t - ta) / (tb - ta)


curva = transitorio(placa, 0.28, 1200.0)
final, salto = 0.28 * theta_ja(placa), 0.28 * R_JB
print([round(25 + en(curva, t), 1) for t in (60, 120, 300, 600, 1200)])  # => [36.9, 39.5, 42.4, 43.4, 43.5]
lengueta = [(t, v - salto if t else 0.0) for t, v in curva]
nivel = 1 - math.exp(-1)
print(round(cruce(curva, nivel * final)), round(cruce(lengueta, nivel * (final - salto))))  # => 56 76
print(comprobar(construir_placa, aplicar, gradiente_conjugado, estacionario, theta_ja, transitorio, cruce))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **Un solo programa para el estacionario y el transitorio.** `aplicar` con su vector `extra` es la matriz A del estacionario y la C/Δt + A de cada paso de Euler implícito. El gradiente conjugado no sabe cuál de las dos resuelve, y con la diagonal reforzada converge en menos iteraciones: los 67 pasos de 20 minutos cuestan unos 3.000 productos por la matriz, menos que un solo estacionario resuelto con Gauss-Seidel.
- **Las pruebas físicas.** Las comprobaciones más valiosas no comparan con la solución, que no existe en forma cerrada, sino con leyes que se tienen que cumplir: que todo el calor salga al aire, que la placa sea simétrica, que una tira de cobre reproduzca la aleta del capítulo 20 y que una sola celda reproduzca Euler implícito en un nudo. Un error de índices en `aplicar` rompe alguna de ellas.
- **El modelo de lámina era bueno.** La simulación, con la geometría real, se aparta un par de grados de la escalera de anillos. Su valor está en lo que el modelo simple no podía hacer: el mapa, un cobre de forma cualquiera y el transitorio.
- **El nudo único se equivoca en la forma.** Da el estacionario y el orden de magnitud del tiempo, minutos, pero no la forma de la curva: la simulación se calienta antes y termina después. Para dimensionar un disipador basta el estacionario; para saber si un pico de un minuto de 1 W quema el regulador, hace falta el transitorio de verdad.
- **Lo que queda fuera.** La RθJB sin capacidad (la cápsula también almacena calor), h constante (la convección natural crece con la diferencia de temperatura), el FR-4 isotermo en el espesor y el canto aislado. Cada hipótesis mueve la RθJA unos pocos grados: menos de lo que cambia al poner la placa en vertical o dentro de una caja.
