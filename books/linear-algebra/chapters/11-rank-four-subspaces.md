# El rango y los cuatro subespacios

Simulas un circuito y el programa se queja: «singular matrix: check node 3». La eliminación ha encontrado un pivote nulo y no puede seguir. ¿Qué quiere decir eso del circuito? ¿Que no tiene solución, o que tiene infinitas? ¿Y cuál de las dos cosas pasa depende de la matriz o también de las fuentes? Lo mismo ocurre al ajustar un modelo con dos columnas de datos que dicen lo mismo con otras unidades (la temperatura en grados Celsius y en kelvin): la matriz es singular y el ajuste no tiene una respuesta única.

El capítulo 10 dio el vocabulario (espacio generado, independencia, base, dimensión). Este lo aplica a una matriz cualquiera, cuadrada o no, y contesta del todo la pregunta de cuándo tiene solución A·**x** = **b** y cuántas. La respuesta cabe en un número, el **rango**, y en cuatro subespacios que cada matriz lleva consigo. Al final los verás aparecer en un circuito con un nodo flotante y en la matriz de incidencia del puente de referencia, donde los cuatro tienen significado eléctrico: tensiones, potenciales, corrientes de malla y corrientes inyectadas.

## La forma escalonada reducida

Toma esta matriz de 3 × 4:

```text
    | 1  2  0  1 |
A = | 2  4  1  4 |
    | 3  6  1  5 |
```

La eliminación del capítulo 5 la deja escalonada. Si después divides cada fila por su pivote y haces ceros también **por encima** de cada pivote, llegas a la **forma escalonada reducida** R, que es única para cada matriz (el orden de las operaciones no importa; no lo demostramos aquí). Es la forma más fácil de leer, porque en ella cada columna con pivote es una columna de la identidad.

```python
from fractions import Fraction


def escalonada(filas):
    """Forma escalonada por filas, con fracciones exactas, y las columnas que tienen pivote."""
    m = [[Fraction(x) for x in fila] for fila in filas]
    pivotes, fila = [], 0
    for col in range(len(m[0])):
        candidata = next((i for i in range(fila, len(m)) if m[i][col] != 0), None)
        if candidata is None:
            continue
        m[fila], m[candidata] = m[candidata], m[fila]
        for i in range(fila + 1, len(m)):
            factor = m[i][col] / m[fila][col]
            m[i] = [a - factor * b for a, b in zip(m[i], m[fila])]
        pivotes.append(col)
        fila += 1
        if fila == len(m):
            break
    return m, pivotes


def reducida(filas):
    """Forma escalonada reducida: pivotes a 1 y ceros encima y debajo de cada uno."""
    m, pivotes = escalonada(filas)
    for fila, col in reversed(list(enumerate(pivotes))):
        m[fila] = [x / m[fila][col] for x in m[fila]]
        for i in range(fila):
            factor = m[i][col]
            m[i] = [a - factor * b for a, b in zip(m[i], m[fila])]
    return m, pivotes


def ver(m):
    return [[str(x) for x in fila] for fila in m]


A = [[1, 2, 0, 1], [2, 4, 1, 4], [3, 6, 1, 5]]
R, pivotes = reducida(A)
print(ver(R))  # => [['1', '2', '0', '1'], ['0', '0', '1', '2'], ['0', '0', '0', '0']]
print(pivotes)  # => [0, 2]
```

Los pivotes están en las columnas 1 y 3 (0 y 2 en el código). La tercera fila se ha quedado a cero porque la fila 3 de A es la suma de las dos primeras.

R se lee sin hacer ninguna cuenta más. Las operaciones de fila conservan las relaciones entre las columnas (capítulo 10), y en R esas relaciones están a la vista: la columna 2 es 2 veces la columna 1, y la columna 4 es 1 vez la columna 1 más 2 veces la columna 3. Por tanto, en A también: (2, 4, 6) = 2·(1, 2, 3) y (1, 4, 5) = (1, 2, 3) + 2·(0, 1, 1).

## El rango

**Definición.** El **rango** de una matriz, r, es su número de pivotes.

La matriz A de antes tiene rango 2. Dicho así parece un dato del algoritmo, pero mide algo de la matriz: el número de columnas independientes. Las columnas con pivote son independientes y cada columna sin pivote es combinación de ellas, así que las r columnas con pivote de A (las de A, no las de R) son una base del espacio que generan todas las columnas, y su dimensión es r.

Lo sorprendente es que el rango también cuenta las **filas** independientes:

**Teorema.** El número de filas independientes de una matriz es igual al de columnas independientes.

*Demostración.* Las operaciones de fila no cambian el espacio que generan las filas: cada fila nueva es combinación de las antiguas y, como las operaciones se pueden deshacer, cada fila antigua es combinación de las nuevas. Así que A y R generan el mismo espacio de filas. En R, las r filas no nulas son independientes: cada una tiene un 1 en la columna de su pivote donde las demás tienen 0, así que ninguna combinación con algún peso no nulo puede dar cero. Las filas de A generan, por tanto, un espacio de dimensión r, igual que sus columnas. ∎

No es evidente: en A, que la fila 3 sea suma de las otras dos y que la columna 2 sea el doble de la 1 son hechos que no tienen nada que ver, y sin embargo cada relación entre filas «consume» lo mismo que una entre columnas. Dos consecuencias inmediatas:

- **r ≤ m y r ≤ n**: como mucho un pivote por fila y uno por columna. Una matriz de 3 × 1000 tiene rango 3 como mucho.
- **El rango de Aᵀ es el de A**: las filas de una son las columnas de la otra.

Una matriz de m × n tiene **rango completo por columnas** si r = n (todas las columnas independientes) y **por filas** si r = m. Una cuadrada con rango completo es invertible (capítulo 10).

## El espacio columna y el espacio nulo

Cada matriz de m × n tiene dos subespacios que salen directamente de su definición:

- El **espacio columna** C(A) es el generado por sus columnas: el conjunto de todos los A·**x**. Vive en Rᵐ y tiene dimensión r. Es el conjunto de los **b** para los que A·**x** = **b** tiene solución (capítulo 10).
- El **espacio nulo** N(A) es el conjunto de las soluciones de A·**x** = **0**. Vive en Rⁿ y es un subespacio porque es el conjunto de soluciones de un sistema homogéneo (capítulo 10).

El espacio nulo se calcula con R, porque A·**x** = **0** y R·**x** = **0** tienen las mismas soluciones. En R·**x** = **0**, las variables de las columnas sin pivote (las **variables libres**, aquí x₂ y x₄) pueden valer cualquier cosa, y cada fila de R despeja la variable de su pivote:

```text
x₁ + 2x₂      +  x₄ = 0     →   x₁ = −2x₂ − x₄
           x₃ + 2x₄ = 0     →   x₃ = −2x₄
```

Dando a una variable libre el valor 1 y a las demás 0 sale una **solución especial** por cada variable libre: con x₂ = 1, x₄ = 0, **s**₁ = (−2, 1, 0, 0); con x₂ = 0, x₄ = 1, **s**₂ = (−1, 0, −2, 1). Toda solución es x₂·**s**₁ + x₄·**s**₂, y las soluciones especiales son independientes (cada una tiene un 1 donde las otras tienen un 0), así que son una base de N(A).

```python
def espacio_nulo(a):
    """Base del espacio nulo: una solución especial por cada columna sin pivote."""
    r, pivotes = reducida(a)
    n = len(a[0])
    base = []
    for libre in (j for j in range(n) if j not in pivotes):
        x = [Fraction(0)] * n
        x[libre] = Fraction(1)
        for fila, col in enumerate(pivotes):
            x[col] = -r[fila][libre]
        base.append(x)
    return base


def por(a, x):
    return [sum(aij * xj for aij, xj in zip(fila, x)) for fila in a]


nulo = espacio_nulo(A)
print(ver(nulo))  # => [['-2', '1', '0', '0'], ['-1', '0', '-2', '1']]
print(all(por(A, s) == [0, 0, 0] for s in nulo))  # => True
```

Contando: hay una columna con pivote o una variable libre por cada una de las n columnas, así que sale el teorema más útil del capítulo.

**Teorema (rango y nulidad).** Para una matriz de m × n con rango r, dim C(A) + dim N(A) = r + (n − r) = n.

Las n incógnitas se reparten entre las r que fijan las ecuaciones y las n − r que quedan libres. Cada ecuación independiente quita un grado de libertad, y la dimensión del espacio nulo es lo que queda.

## Los cuatro subespacios

Aplicando lo mismo a Aᵀ salen otros dos subespacios, y los cuatro juntos son el retrato completo de la matriz:

| Subespacio | Qué es | Vive en | Dimensión |
|---|---|---|---|
| C(A), espacio columna | todos los A·**x** | Rᵐ | r |
| N(A), espacio nulo | soluciones de A·**x** = **0** | Rⁿ | n − r |
| C(Aᵀ), espacio fila | lo que generan las filas | Rⁿ | r |
| N(Aᵀ), espacio nulo por la izquierda | soluciones de Aᵀ·**y** = **0** | Rᵐ | m − r |

El espacio fila tiene dimensión r por el teorema de las filas y las columnas, y una base son las filas no nulas de R. El espacio nulo por la izquierda se llama así porque Aᵀ·**y** = **0** es lo mismo que **y**ᵀ·A = **0**ᵀ: **y** da los pesos de una combinación de **filas** que se anula. En el ejemplo, fila 1 + fila 2 − fila 3 = **0**, así que **y** = (1, 1, −1) está en N(Aᵀ), y como m − r = 3 − 2 = 1, es una base (el código da su opuesto, que genera la misma recta).

```python
def traspuesta(a):
    return [list(col) for col in zip(*a)]


print(ver(reducida(A)[0][:2]))  # => [['1', '2', '0', '1'], ['0', '0', '1', '2']]
print(ver(espacio_nulo(traspuesta(A))))  # => [['-1', '-1', '1']]
```

![Diagrama de los cuatro subespacios de una matriz A de m por n y rango r. A la izquierda, un recuadro rotulado Rⁿ, el espacio de las incógnitas x, partido en dos: arriba, en azul, el espacio fila C(Aᵀ), de dimensión r; abajo, en gris, el espacio nulo N(A), de dimensión n − r, con el símbolo de perpendicular entre los dos. A la derecha, un recuadro rotulado Rᵐ, el espacio de los lados derechos b, partido igual: arriba, en azul, el espacio columna C(A), de dimensión r; abajo, en gris, el espacio nulo por la izquierda N(Aᵀ), de dimensión m − r, también con el símbolo de perpendicular. Una flecha azul va del espacio fila al espacio columna con el rótulo A·x; otra flecha gris va del espacio nulo a un punto marcado 0 en el lado derecho. Debajo, una nota: cada pareja es perpendicular y sus dimensiones suman n (izquierda) o m (derecha).](figures/11-four-subspaces.svg "Los cuatro subespacios: A lleva el espacio fila al espacio columna y el espacio nulo al cero")

Fíjate en el símbolo de perpendicular de la figura. Si **x** está en N(A), cada fila de A multiplicada por **x** da cero: **x** es **perpendicular a todas las filas**, y por tanto a todo el espacio fila. Lo mismo pasa con N(Aᵀ) y C(A). Los dos subespacios de cada lado son perpendiculares y sus dimensiones suman lo que debe (r + (n − r) = n): se reparten el espacio entero. El capítulo 12 desarrolla esa perpendicularidad, y es lo que convierte los mínimos cuadrados del capítulo 13 en una proyección.

## Ninguna, una o infinitas soluciones

Con los cuatro subespacios, la pregunta del principio tiene respuesta completa. A·**x** = **b**:

1. **Tiene solución si y solo si b está en C(A).** Para comprobarlo sin resolver, usa N(Aᵀ): si **y**ᵀ·A = **0**ᵀ, entonces **y**ᵀ·**b** = **y**ᵀ·A·**x** = 0. Cada vector de N(Aᵀ) da una **condición de compatibilidad** que **b** tiene que cumplir. (Que esas condiciones también bastan es la perpendicularidad de C(A) y N(Aᵀ), del capítulo 12.)
2. **Si tiene solución, todas son x = x_p + x_n**, con **x**_p una solución cualquiera (la **particular**) y **x**_n cualquier vector de N(A). Si A·**x**_p = **b** y A·**x** = **b**, restando, A·(**x** − **x**_p) = **0**. Las soluciones son el espacio nulo trasladado: una recta, un plano… que no pasa por el origen.

En el ejemplo, N(Aᵀ) = gen((1, 1, −1)), así que A·**x** = **b** tiene solución si y solo si b₁ + b₂ − b₃ = 0. Con **b** = (1, 3, 4), 1 + 3 − 4 = 0: tiene solución. Con **b** = (1, 3, 5), no. Para una particular, escalona la matriz ampliada y pon las variables libres a cero:

```python
def solucion_particular(a, b):
    """Una solución de A·x = b con las variables libres a cero, o None si no hay."""
    r, pivotes = reducida([fila + [bi] for fila, bi in zip(a, b)])
    n = len(a[0])
    if n in pivotes:
        return None
    x = [Fraction(0)] * n
    for fila, col in enumerate(pivotes):
        x[col] = r[fila][n]
    return x


xp = solucion_particular(A, [1, 3, 4])
print(ver([xp]))  # => [['1', '0', '1', '0']]
print(solucion_particular(A, [1, 3, 5]))  # => None
otra = [p + 3 * s1 - 2 * s2 for p, s1, s2 in zip(xp, *nulo)]
print(por(A, otra) == [1, 3, 4])  # => True
```

Si **b** no está en C(A), la matriz ampliada tiene un pivote en la última columna: una fila (0 0 0 0 | 1), que dice 0 = 1. Eso es lo que comprueba `n in pivotes`.

Según el rango, hay cuatro casos:

| Rango | Forma de A | Soluciones de A·**x** = **b** |
|---|---|---|
| r = m = n | cuadrada e invertible | una, para cada **b** |
| r = n < m | alta y estrecha (más ecuaciones) | ninguna o una |
| r = m < n | baja y ancha (más incógnitas) | infinitas, para cada **b** |
| r < m, r < n | sin rango completo | ninguna o infinitas |

Con r = n, el espacio nulo es solo {**0**}: si hay solución, es única. Con r = m, el espacio columna es Rᵐ entero (m dimensiones independientes en Rᵐ): siempre hay solución. El segundo caso es el que más se da con datos reales: veinte medidas para ajustar dos parámetros, un sistema de 20 × 2 con rango 2, que casi nunca tiene solución porque el ruido saca **b** del plano C(A). El capítulo 13 busca entonces el **b** de C(A) más cercano.

## Un nodo flotante

Este circuito tiene una fuente de corriente de 1 mA que entra en el nodo 1, una R1 de 1 kΩ del nodo 1 a masa, un condensador C1 del nodo 1 al 2 y una R2 de 2 kΩ del nodo 2 al 3. En continua, el condensador es un circuito abierto, y los nodos 2 y 3 se quedan unidos solo entre sí: una isla sin camino a masa. Es el error clásico de una simulación en continua cuando un trozo del circuito solo se conecta al resto por condensadores. ngspice 47 lo dice así (salida recortada):

```text
Warning: singular matrix:  check node 3
Note: Starting dynamic gmin stepping
Warning: singular matrix:  check node 3
Warning: Dynamic gmin stepping failed
```

La matriz nodal, construida como en el capítulo 9 de *Circuitos*, tiene, en milisiemens, la conductancia de R1 en el nodo 1 y la de R2, 0,5 mS, entre 2 y 3:

```text
    | 1    0     0   |          | 1 |
G = | 0   0,5  −0,5  |      i = | 0 |   (mA)
    | 0  −0,5   0,5  |          | 0 |
```

```python
G = [[1, 0, 0], [0, Fraction(1, 2), Fraction(-1, 2)], [0, Fraction(-1, 2), Fraction(1, 2)]]
print(reducida(G)[1])  # => [0, 1]
print(ver(espacio_nulo(G)))  # => [['0', '1', '1']]
print(ver(espacio_nulo(traspuesta(G))))  # => [['0', '1', '1']]
print(ver([solucion_particular(G, [1, 0, 0])]))  # => [['1', '0', '0']]
print(solucion_particular(G, [1, 1, 0]))  # => None
```

Rango 2 en una matriz de 3 × 3: singular. Los cuatro subespacios dicen exactamente qué pasa:

- **N(G) = gen((0, 1, 1))**: puedes sumar la misma tensión a los nodos 2 y 3 sin que cambie ninguna corriente. Las tensiones de la isla no están determinadas, solo su diferencia.
- **N(Gᵀ) = gen((0, 1, 1))** (G es simétrica, así que coincide con N(G)): la condición de compatibilidad es i₂ + i₃ = 0. La corriente neta que se inyecta en la isla tiene que ser cero, porque no tiene por dónde salir: es la ley de las corrientes aplicada a la isla entera.
- Con i = (1, 0, 0) se cumple, y hay **infinitas** soluciones: V₁ = 1 V y V₂ = V₃ = cualquier valor. Con una fuente que metiera 1 mA en el nodo 2, (1, 1, 0), **ninguna**: la corriente no tendría adónde ir.

ngspice, tras fallar con la matriz singular, recurre a otras estrategias (en este caso, un análisis transitorio hasta el reposo) y acaba dando V₂ = V₃ = 1 V: elige una de las infinitas soluciones, la que deja el condensador descargado. Si añades `.option rshunt=1e12`, que conecta una resistencia de 1 TΩ de cada nodo a masa, ngspice ya no avisa y da V₂ = V₃ = 0 V: otra de las infinitas soluciones, elegida esta vez por unas resistencias que no existen. La matriz deja de ser singular, pero queda muy mal condicionada (capítulo 8). En los dos casos, el número que da el simulador es una elección suya, no una propiedad del circuito.

## La ley de mallas: el espacio nulo de la incidencia

El ejemplo más bonito de los cuatro subespacios es el de la **matriz de incidencia** del capítulo 4 de *Sistemas eléctricos de potencia*: una fila por rama, una columna por nodo, y en la fila de la rama que va del nodo i al j, un +1 en la columna i y un −1 en la j. Para el puente de referencia, con los nodos en el orden (masa, t, a, b) y las seis ramas orientadas como en la figura:

![Grafo del puente de referencia con cuatro nodos: t arriba, a a la izquierda, b a la derecha y masa abajo. Seis ramas con flecha: la pila va de masa a t por la izquierda del dibujo, R1 de t a a, R3 de t a b, R2 de a a masa, R4 de b a masa y R5 de a a b, en horizontal por el centro. Tres flechas circulares azules, numeradas 1, 2 y 3 y que giran en el sentido de las agujas del reloj, marcan las tres mallas: la malla 1 recorre masa, t, a y masa (pila, R1 y R2); la malla 2 recorre t, b, a y t (R3, y luego R5 y R1 recorridas al revés); la malla 3 recorre a, b, masa y a (R5, R4 y R2 en sentido contrario).](figures/11-bridge-graph.svg "El puente como grafo: cuatro nodos, seis ramas y tres mallas independientes")

```python
NODOS = ("masa", "t", "a", "b")
RAMAS = (("pila", "masa", "t"), ("R1", "t", "a"), ("R2", "a", "masa"),
         ("R3", "t", "b"), ("R4", "b", "masa"), ("R5", "a", "b"))


def incidencia(nodos, ramas):
    return [[(n == desde) - (n == hasta) for n in nodos] for _, desde, hasta in ramas]


INC = incidencia(NODOS, RAMAS)
print(INC[0], INC[5])  # => [1, -1, 0, 0] [0, 0, 1, -1]
print(len(reducida(INC)[1]))  # => 3
print(ver(espacio_nulo(INC)))  # => [['1', '1', '1', '1']]
```

Rango 3 en una matriz de 6 × 4. Los cuatro subespacios, uno a uno:

**El espacio nulo, N(A), dimensión 4 − 3 = 1.** Multiplicar A por un vector de potenciales **φ** da la tensión de cada rama, φ_desde − φ_hasta. El espacio nulo son los potenciales que no producen ninguna tensión: los constantes, (1, 1, 1, 1). Es la libertad de elegir el cero de tensiones. Por eso, en el análisis nodal se fija la masa a 0 V y se quita su columna: la matriz que queda, de 6 × 3, tiene rango completo por columnas. Y por eso la Ybus = Aᵀ·Yprim·A de *Sistemas eléctricos de potencia* es singular si no hay nada a tierra: tiene el mismo espacio nulo que A.

**El espacio columna, C(A), dimensión 3.** Son las listas de seis tensiones de rama que salen de algún potencial. No toda lista de seis números lo es: si las tensiones vienen de potenciales, al recorrer un camino cerrado se vuelve al potencial de partida y la suma (con signo) es cero. Es la **ley de las tensiones de Kirchhoff**, y dice que las tensiones de rama solo tienen 3 grados de libertad, no 6.

**El espacio nulo por la izquierda, N(Aᵀ), dimensión 6 − 3 = 3.** Aᵀ·**i**, con **i** las seis corrientes de rama, da en cada nodo la corriente que sale menos la que entra. Aᵀ·**i** = **0** es la **ley de las corrientes de Kirchhoff** en todos los nodos. Sus soluciones son las corrientes que circulan en bucles cerrados, y una base son las tres **mallas** del capítulo 9 de *Circuitos*: el análisis por mallas usa exactamente tres incógnitas porque N(Aᵀ) tiene dimensión 3. En general, en un grafo conexo, el número de mallas independientes es ramas − nodos + 1 (el número ciclomático del grafo; los grafos y sus recorridos están en el capítulo 19 de *Estructuras de datos y algoritmos*), y aquí sale de la tabla: m − r = 6 − (4 − 1).

**El espacio fila, C(Aᵀ), dimensión 3.** Son las corrientes inyectadas en los nodos que puede producir algún reparto de corrientes de rama. Las cuatro inyecciones tienen que sumar cero (lo que entra en el circuito por un nodo sale por otro), y esa es la única condición: 4 − 1 = 3.

Compruébalo con la solución del puente (capítulo 5): Vt = 972/115 V, Va = 627/115 V y Vb = 3 V.

```python
mallas = {"malla 1": [1, 1, 1, 0, 0, 0], "malla 2": [0, -1, 0, 1, 0, -1],
          "malla 3": [0, 0, -1, 0, 1, 1]}
print(all(por(traspuesta(INC), m) == [0, 0, 0, 0] for m in mallas.values()))  # => True
print(reducida(traspuesta(list(mallas.values())))[1])  # => [0, 1, 2]

phi = [Fraction(0), Fraction(972, 115), Fraction(627, 115), Fraction(3)]
tensiones = por(INC, phi)
print([int(sum(m_k * v_k for m_k, v_k in zip(m, tensiones))) for m in mallas.values()])  # => [0, 0, 0]
```

Las tres mallas están en N(Aᵀ) y son independientes (tres pivotes), así que son una base. Y las tensiones de rama de los potenciales del puente suman cero en cada malla: un vector de C(A) es perpendicular a uno de N(Aᵀ), la perpendicularidad de la figura de los cuatro subespacios.

Ahora las corrientes. En cada resistencia, la ley de Ohm da la corriente con la tensión de su rama; en la pila (9 V con 100 Ω) la corriente sale de su fuerza electromotriz menos la caída: (9 − Vt)/100, de masa a t.

```python
R = {"R1": 1000, "R2": 2200, "R3": 2200, "R4": 1000, "R5": 4700}
corrientes = [(9 - phi[1]) / 100] + [tensiones[k] / R[nombre]
                                     for k, (nombre, _, _) in enumerate(RAMAS) if k > 0]
print(por(traspuesta(INC), corrientes) == [0, 0, 0, 0])  # => True
print([round(float(x) * 1000, 4) for x in corrientes])  # => [5.4783, 3.0, 2.4783, 2.4783, 3.0, 0.5217]
```

Las corrientes cumplen la ley de los nodos, así que están en N(Aᵀ) y son una combinación de las tres mallas. Los pesos de esa combinación son las **corrientes de malla** del capítulo 9 de *Circuitos*: las coordenadas de **i** en la base de las mallas (capítulo 10).

```python
def resolver_compatible(a, b):
    x = solucion_particular(a, b)
    if x is None:
        raise ValueError("b no está en el espacio columna")
    return x


coordenadas = resolver_compatible(traspuesta(list(mallas.values())), corrientes)
print([round(float(c) * 1000, 4) for c in coordenadas])  # => [5.4783, 2.4783, 3.0]
```

La malla 1 lleva 5,478 mA (la corriente de la pila), la 2 lleva 2,478 mA y la 3, 3 mA; la corriente de R5 es la diferencia de las mallas que la comparten, 3 − 2,478 = 0,522 mA, la misma del capítulo 9 de *Circuitos*. El análisis nodal y el de mallas son dos formas de elegir coordenadas: los potenciales parametrizan C(A) (las tensiones posibles) y las corrientes de malla parametrizan N(Aᵀ) (las corrientes posibles). Las dos leyes de Kirchhoff son, respectivamente, «las tensiones están en C(A)» y «las corrientes están en N(Aᵀ)».

## Con el ordenador

Un comprobador de netlists que avise de los nodos flotantes antes de simular, como hacen las reglas eléctricas (ERC) de un programa de diseño de placas. La idea es la de la sección del nodo flotante: construir la matriz nodal en continua (los condensadores, abiertos) **sin** quitar la masa, y añadirle una fila más, la ecuación φ_masa = 0. El espacio nulo de esa matriz son las tensiones que se pueden cambiar sin que cambie ninguna corriente y sin tocar la masa: una dimensión por cada isla.

```python
def matriz_nodal(nodos, componentes):
    """Matriz nodal en continua, con la masa incluida (condensadores abiertos)."""
    indice = {n: k for k, n in enumerate(nodos)}
    g = [[Fraction(0)] * len(nodos) for _ in nodos]
    for tipo, a, b, valor in componentes:
        if tipo != "R":
            continue
        y, i, j = Fraction(1) / valor, indice[a], indice[b]
        g[i][i] += y
        g[j][j] += y
        g[i][j] -= y
        g[j][i] -= y
    return g


def nodos_flotantes(nodos, componentes, masa="0"):
    """Islas sin camino a masa: la base del espacio nulo con la masa fijada a 0 V."""
    g = matriz_nodal(nodos, componentes)
    g.append([Fraction(n == masa) for n in nodos])
    return [[n for n, x in zip(nodos, v) if x != 0] for v in espacio_nulo(g)]


NETLIST = [("R", "1", "0", 1000), ("C", "1", "2", 1e-6), ("R", "2", "3", 2000),
           ("R", "4", "5", 330), ("C", "5", "0", 1e-7), ("R", "6", "1", 470)]
print(nodos_flotantes(["0", "1", "2", "3", "4", "5", "6"], NETLIST))  # => [['2', '3'], ['4', '5']]
```

El comprobador encuentra las dos islas: la de los nodos 2 y 3, detrás del condensador C1, y la de 4 y 5, que solo llega a masa por otro condensador. El nodo 6 cuelga de una sola resistencia, pero no flota: está unido al nodo 1 y por él a masa.

¿Por qué cada vector de la base es justo una isla y no una mezcla de dos? Un vector del espacio nulo no hace circular corriente por ninguna resistencia, así que tiene el mismo valor en los dos extremos de cada una: es constante en cada trozo conexo del circuito, y vale 0 en el de la masa. Cada isla aporta una variable libre, y la solución especial que pone esa variable a 1 y las demás a 0 vale 1 en su isla y 0 en las otras. Un comprobador para producción no usaría fracciones: buscaría las **componentes conexas** del grafo con un recorrido en anchura (capítulo 19 de *Estructuras de datos y algoritmos*), que da la misma respuesta en tiempo lineal. El álgebra lineal dice **qué** significa la singularidad (una dimensión de N(G) por cada isla) y el grafo, **cómo** encontrarla deprisa.

## Resumen

- La **forma escalonada reducida** R tiene pivotes a 1 y ceros encima y debajo. Conserva las relaciones entre columnas de A y las enseña a simple vista.
- El **rango** r es el número de pivotes, y es a la vez el número de columnas independientes y el de filas independientes. r ≤ m, r ≤ n y rango(Aᵀ) = rango(A).
- Los **cuatro subespacios** de una matriz de m × n: el espacio columna C(A) (en Rᵐ, dimensión r), el espacio nulo N(A) (en Rⁿ, n − r), el espacio fila C(Aᵀ) (en Rⁿ, r) y el espacio nulo por la izquierda N(Aᵀ) (en Rᵐ, m − r). El espacio nulo es perpendicular al espacio fila, y N(Aᵀ) al espacio columna.
- Una base de N(A) son las **soluciones especiales**, una por variable libre. **Rango y nulidad**: r + dim N(A) = n.
- A·**x** = **b** tiene solución si y solo si **b** ∈ C(A), lo que se comprueba con las condiciones **y**ᵀ·**b** = 0 de los vectores de N(Aᵀ). Las soluciones son **x**_p + N(A): ninguna, una o infinitas, según el rango.
- Un **nodo flotante** hace la matriz nodal singular: su espacio nulo son las tensiones indeterminadas de la isla y la condición de compatibilidad dice que la corriente neta que entra en ella tiene que ser cero.
- En la **matriz de incidencia**, N(A) son los potenciales constantes, C(A) las tensiones que cumplen la ley de mallas, N(Aᵀ) las corrientes que cumplen la ley de nodos (con las mallas como base) y C(Aᵀ) las inyecciones que suman cero.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una matriz de 5 × 8 tiene rango 3. ¿Qué dimensión tiene cada uno de sus cuatro subespacios? ¿Puede A·x = b tener solución para todo b? ¿Puede tener solución única para algún b?</summary>

Con m = 5, n = 8 y r = 3: C(A) tiene dimensión 3 (en R⁵), N(A) tiene 8 − 3 = 5 (en R⁸), el espacio fila tiene 3 (en R⁸) y N(Aᵀ) tiene 5 − 3 = 2 (en R⁵). Comprueba las sumas: 3 + 5 = 8 = n y 3 + 2 = 5 = m.

**No** tiene solución para todo **b**: C(A) es un subespacio de dimensión 3 dentro de R⁵, y los **b** de fuera (casi todos) no se alcanzan. Hay dos condiciones de compatibilidad, una por cada vector de una base de N(Aᵀ).

**Nunca** tiene solución única: cuando la tiene, las soluciones son **x**_p + N(A), y N(A) tiene dimensión 5. Un conjunto de soluciones de 5 dimensiones: para fijar una solución harían falta cinco condiciones más. Las dos cosas pasan porque r es menor que m y menor que n, el cuarto caso de la tabla.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con el código del capítulo los cuatro subespacios de la matriz de 3 × 3 con filas (1, 2, 3), (2, 4, 6) y (1, 0, 1). ¿Para qué b tiene solución A·x = b? Da la solución general para b = (2, 4, 2).</summary>

```python
B = [[1, 2, 3], [2, 4, 6], [1, 0, 1]]
print(reducida(B)[1], ver(reducida(B)[0]))  # => [0, 1] [['1', '0', '1'], ['0', '1', '1'], ['0', '0', '0']]
print(ver(espacio_nulo(B)), ver(espacio_nulo(traspuesta(B))))  # => [['-1', '-1', '1']] [['-2', '1', '0']]
print(ver([solucion_particular(B, [2, 4, 2])]))  # => [['2', '0', '0']]
```

Rango 2. El espacio columna está generado por las columnas 1 y 2 de B, (1, 2, 1) y (2, 4, 0); el espacio fila por (1, 0, 1) y (0, 1, 1), las filas no nulas de R. El espacio nulo es la recta de (−1, −1, 1): la columna 3 es la suma de las dos primeras. N(Bᵀ) es la recta de (−2, 1, 0): la fila 2 es el doble de la 1.

La condición de compatibilidad es −2·b₁ + b₂ = 0, es decir, b₂ = 2·b₁: la segunda ecuación tiene que ser el doble de la primera también en el lado derecho, porque en el izquierdo lo es. **b** = (2, 4, 2) la cumple, con la solución particular (2, 0, 0), y la general es

**x** = (2, 0, 0) + t·(−1, −1, 1), para cualquier t real,

una recta de R³ que no pasa por el origen. Comprueba un punto, t = 1: (1, −1, 1) da 1 − 2 + 3 = 2, 2 − 4 + 6 = 4 y 1 + 0 + 1 = 2.
</details>

<details class="ej" markdown="1">
<summary>3. Un programa de regresión ajusta el consumo de un edificio con tres columnas de datos: temperatura en °C, temperatura en kelvin y una columna de unos (el término independiente). La biblioteca avisa de que la matriz es singular. Explica qué pasa con los cuatro subespacios y qué haría falta para que el ajuste tenga una respuesta única.</summary>

La columna en kelvin es la de grados Celsius más 273,15 veces la columna de unos: K = °C + 273,15·**1**. Las tres columnas son dependientes, la matriz de datos (de N × 3, con N medidas) tiene rango 2 y su espacio nulo tiene dimensión 3 − 2 = 1, generado por (1, −1, 273,15) en el orden (°C, K, unos): un grado Celsius más, un kelvin menos y 273,15 en el término independiente no cambian ninguna predicción.

Eso significa que, si **c** es un juego de coeficientes que ajusta bien, **c** + t·(1, −1, 273,15) ajusta exactamente igual para cualquier t: hay infinitos ajustes igual de buenos, y la biblioteca no tiene con qué elegir. Por eso avisa (o elige uno por su cuenta, como la pseudoinversa del capítulo 20, que da el de norma mínima).

La solución es quitar la columna redundante: con °C y la de unos, la matriz tiene rango completo por columnas (siempre que no todas las temperaturas sean iguales) y el espacio nulo es {**0**}: un solo ajuste, el de mínimos cuadrados del capítulo 13. Con datos reales el problema suele ser más sutil: columnas **casi** dependientes, como la temperatura exterior y la hora del día, que no dan una matriz singular sino una mal condicionada (capítulo 8), con coeficientes enormes y de signo opuesto que se compensan. El rango numérico del capítulo 10 y la SVD del capítulo 20 lo detectan.
</details>
