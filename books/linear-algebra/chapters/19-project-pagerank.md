# Proyecto: PageRank

En el capítulo 18 calculaste el reparto del paseante aleatorio sobre la red de referencia con una matriz llena de 7×7. La web real tiene miles de millones de páginas, y una matriz llena de ese tamaño no cabe en ningún ordenador: con 10⁹ páginas serían 10¹⁸ números. Pero cada página enlaza, de media, a unas pocas decenas de otras, así que la matriz es casi toda ceros. El algoritmo que Sergey Brin y Larry Page describieron en 1998 para ordenar los resultados de su buscador es el método de la potencia del capítulo 15 aplicado a esa matriz sin construirla nunca: en cada iteración se recorren los enlaces una vez, y unas decenas de iteraciones bastan.

Vas a programarlo entero: la red guardada en formato **disperso**, un paso del método que aplica la matriz de Google G = α·M_c + (1 − α)/n·**1****1**ᵀ sin formarla (tratando las páginas **colgantes** sin construir su columna), un **criterio de parada** que garantiza el error del resultado, y la **solución exacta** como sistema lineal, con fracciones, para comprobar que el método converge a lo que debe. Al final lo aplicarás a una red aleatoria de 20.000 páginas y 100.000 enlaces. Repasa antes el capítulo 15 (método de la potencia), el 18 (matrices estocásticas, Perron-Frobenius y el teletransporte), el 9 (matrices dispersas) y el 5 (eliminación de Gauss).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `random`, `fractions`, `typing`).

## Qué vas a construir

![Grafo dirigido de siete páginas. A, B, C y D forman un bloque a la izquierda: A enlaza a B y a C; B enlaza a C y a D; C enlaza a A; D enlaza a C, a E y a G. A la derecha, E y F, rellenos de azul claro, se enlazan solo entre sí, de E a F y de F a E, por dos flechas curvas. Abajo, G, relleno de amarillo claro, recibe un enlace de D y no tiene ninguno de salida. En total hay diez enlaces.](figures/18-link-network.svg "La red de referencia del capítulo 18, con la que se prueba el proyecto: G no enlaza a nadie (página colgante) y E y F forman una trampa de la que no se sale")

Las páginas se numeran de 0 a n − 1 (en la red de referencia, A es la 0 y G la 6) y los enlaces son pares (origen, destino):

```py
pares = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 0), (3, 2), (3, 4), (3, 6), (4, 5), (5, 4)]
red = construir(pares, 7)
print(red.inicio, red.destinos, red.colgantes)
# [0, 2, 4, 5, 8, 9, 10, 10] [1, 2, 2, 3, 0, 2, 4, 6, 5, 4] [6]
r = pagerank(red, alfa=0.85, tol=1e-10)
print(r.iteraciones, r.cota)            # 125 5.5e-10
print([round(x, 4) for x in r.rango])   # [0.1561, 0.0934, 0.1519, 0.0667, 0.2481, 0.2379, 0.0459]
exacto(red, Fraction(17, 20))[6]        # Fraction(2162277, 47114027)
pagerank(red, max_iter=5)               # NoConverge: sin converger en 5 iteraciones
```

- `Red`: una `NamedTuple` con `n`, `inicio`, `destinos` y `colgantes`. Los enlaces que salen de la página j son `destinos[inicio[j]:inicio[j + 1]]`, en orden creciente; `colgantes` es la lista ordenada de las páginas sin enlaces de salida.
- `construir(pares, n) -> Red`: ignora los enlaces repetidos y los de una página a sí misma, y lanza `ValueError` si algún índice está fuera de 0…n − 1.
- `paso(red, x, alfa) -> list`: devuelve G·**x** sin formar G, en tiempo proporcional a n más el número de enlaces. Funciona igual con `float` que con `Fraction`.
- `Rango`: una `NamedTuple` con `rango` (la lista de PageRank), `iteraciones`, `cambio` (‖**x**ₖ − **x**ₖ₋₁‖₁ en la última iteración) y `cota` (la cota garantizada del error ‖**x**ₖ − **π**‖₁).
- `NoConverge`: excepción que hereda de `ArithmeticError`.
- `pagerank(red, alfa=0.85, tol=1e-10, max_iter=1000) -> Rango`: método de la potencia desde el reparto uniforme; para cuando el cambio en norma 1 es menor que `tol`. Lanza `NoConverge` si llega a `max_iter`, y `ValueError` si `alfa` no está en [0, 1) o `tol` no es positiva.
- `exacto(red, alfa=0.85) -> list`: resuelve el sistema lineal cuya solución es el PageRank exacto, con eliminación de Gauss. Con `alfa` de tipo `Fraction`, el resultado es exacto. Es para redes pequeñas: cuesta del orden de n³.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(construir, paso, pagerank, exacto)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math
import random
from fractions import Fraction


def comprobar(construir, paso, pagerank, exacto):
    def falla(excepcion, funcion, *args, **opciones):
        try:
            funcion(*args, **opciones)
        except excepcion:
            return True
        return False

    paginas = "ABCDEFG"
    enlaces = {"A": "BC", "B": "CD", "C": "A", "D": "CEG", "E": "F", "F": "E", "G": ""}
    pares = [(paginas.index(o), paginas.index(d)) for o, ds in enlaces.items() for d in ds]

    # Etapa 1: la red en formato disperso
    red = construir(pares, 7)
    assert red.n == 7 and red.inicio[0] == 0 and red.inicio[-1] == len(red.destinos) == 10
    assert [red.inicio[j + 1] - red.inicio[j] for j in range(7)] == [2, 2, 1, 3, 1, 1, 0]
    assert red.destinos[red.inicio[3]:red.inicio[4]] == [2, 4, 6] and red.colgantes == [6]
    assert construir(pares + [(0, 1), (3, 3), (1, 2)], 7) == red, "repetidos o a sí misma"
    assert falla(ValueError, construir, [(0, 7)], 7) and falla(ValueError, construir, [(-1, 0)], 7)

    # Etapa 2: un paso sin formar la matriz
    alfa = 0.85
    densa = [[alfa * (1 / len(enlaces[paginas[j]]) if paginas[i] in enlaces[paginas[j]] else 0)
              if enlaces[paginas[j]] else alfa / 7 for j in range(7)] for i in range(7)]
    densa = [[g + (1 - alfa) / 7 for g in fila] for fila in densa]
    x = [(k + 1) / 28 for k in range(7)]
    y = paso(red, x, alfa)
    esperado = [sum(g * xj for g, xj in zip(fila, x)) for fila in densa]
    assert max(abs(a - b) for a, b in zip(y, esperado)) < 1e-15 and abs(sum(y) - 1) < 1e-15
    assert all(abs(v - 1 / 7) < 1e-15 for v in paso(red, x, 0.0)), "con alfa = 0 todo es azar"
    yf = paso(red, [Fraction(1, 7)] * 7, Fraction(17, 20))
    assert sum(yf) == 1 and all(isinstance(v, Fraction) for v in yf)

    # Etapa 3: el método de la potencia y cuándo parar
    r = pagerank(red)
    assert r.cambio < 1e-10 and abs(sum(r.rango) - 1) < 1e-12
    assert r.iteraciones <= math.ceil(math.log(1e-10 / 2) / math.log(0.85))
    assert abs(r.cota - 0.85 * r.cambio / 0.15) < 1e-20
    orden = sorted(range(7), key=lambda k: -r.rango[k])
    assert "".join(paginas[k] for k in orden) == "EFACBDG"
    assert pagerank(red, alfa=0.5).iteraciones < pagerank(red, alfa=0.95).iteraciones
    assert falla(ArithmeticError, pagerank, red, max_iter=5)
    assert falla(ValueError, pagerank, red, alfa=1) and falla(ValueError, pagerank, red, tol=0)

    # Etapa 4: la solución exacta
    pi = exacto(red, Fraction(17, 20))
    assert all(isinstance(v, Fraction) for v in pi) and sum(pi) == 1
    assert paso(red, pi, Fraction(17, 20)) == pi, "no es el estacionario"
    assert sum(abs(a - b) for a, b in zip(r.rango, pi)) <= r.cota
    azar = random.Random(2026)
    pequena = construir([(azar.randrange(60), azar.randrange(60)) for _ in range(150)], 60)
    rp = pagerank(pequena, alfa=0.9, tol=1e-12)
    assert sum(abs(a - b) for a, b in zip(rp.rango, exacto(pequena, 0.9))) <= rp.cota + 1e-13

    # Etapa 5: una red grande
    n = 20_000
    grande = construir([(azar.randrange(n), azar.randrange(n)) for _ in range(100_000)], n)
    assert len(grande.inicio) == n + 1 and len(grande.destinos) <= 100_000
    rg = pagerank(grande, tol=1e-9)
    assert rg.iteraciones < 100 and abs(sum(rg.rango) - 1) < 1e-9
    assert min(rg.rango) >= 0.15 / n - 1e-15, "toda página recibe al menos el teletransporte"
    return "todas las pruebas superadas"
```

## Etapa 1: la red en formato disperso

La matriz de enlaces M tiene, en la columna j, el valor 1/dⱼ en las filas de las dⱼ páginas a las que enlaza j. Guardar M llena cuesta n² números; guardarla dispersa, uno por enlace. Como la columna j está entera determinada por la lista de destinos de j (todos sus valores son 1/dⱼ), basta con guardar esas listas, una detrás de otra, en un único vector `destinos`, y un vector `inicio` de n + 1 posiciones que dice dónde empieza la de cada página. Es el formato **CSR** del capítulo 9 aplicado a las listas de salida (que, vistas como columnas de M, son su formato CSC): `inicio[j + 1] − inicio[j]` es el grado de salida de j y las páginas colgantes son las que tienen grado cero.

Dos decisiones de modelo que las pruebas comprueban: un enlace repetido cuenta una vez (dos enlaces de A a B no deben darle a B el doble de voto), y un enlace de una página a sí misma se descarta (no puede votarse a sí misma).

<details class="ej" markdown="1">
<summary>Pista: cómo agrupar los enlaces por origen</summary>

Lo más directo es pasar primero por una lista de conjuntos, uno por página: cada par (origen, destino) añade el destino al conjunto del origen, y los conjuntos se encargan de los repetidos. Después recorres las páginas en orden, añades a `destinos` los elementos del conjunto ordenados y anotas en `inicio` la longitud que lleva `destinos`. El orden importa para que dos redes iguales den exactamente la misma `Red`, que es lo que comprueba la prueba de los repetidos.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué no un diccionario de diccionarios</summary>

Un diccionario por fila, como en el capítulo 9, también es una matriz dispersa y funcionaría. Pero aquí no hace falta modificar la matriz después de construirla, solo recorrerla muchas veces por columnas, y dos listas planas son más compactas y más rápidas de recorrer (cada `dict` de Python gasta decenas de bytes por entrada, y recorrerlo salta por la memoria; capítulo 12 de *Cómo funciona un ordenador*). Es la misma razón por la que las bibliotecas de matrices dispersas usan CSR para los productos.
</details>

## Etapa 2: un paso sin formar la matriz

La matriz de Google es G = α·M_c + (1 − α)/n·**1****1**ᵀ, donde M_c es M con las columnas de las páginas colgantes sustituidas por 1/n en todas las filas. Formarla es imposible con una red grande, porque **1****1**ᵀ y las columnas colgantes son **llenas**. Pero G·**x** se puede escribir término a término:

G·**x** = α·M·**x** + α·(Σ_{j colgante} xⱼ)/n·**1** + (1 − α)·(Σⱼ xⱼ)/n·**1**

El primer término es el único que depende de los enlaces, y se calcula recorriéndolos una vez. Los otros dos son el mismo número sumado a todas las componentes: lo que se pierde por las colgantes, repartido por igual, y el teletransporte. Cada paso cuesta del orden de n + e operaciones, con e el número de enlaces.

<details class="ej" markdown="1">
<summary>Pista: recorrer M·x por columnas</summary>

M·**x** es la combinación de las columnas de M con los pesos xⱼ (capítulo 4). La columna j reparte xⱼ/dⱼ a cada uno de sus destinos, así que basta con empezar con un vector de ceros y, para cada página j con enlaces, sumar xⱼ/dⱼ a la posición de cada destino. Es un bucle sobre los enlaces, sin multiplicar por ningún cero.
</details>

<details class="ej" markdown="1">
<summary>Pista: para que funcione con fracciones</summary>

Si escribes `y = [0.0] * n`, la primera suma convierte las fracciones en `float`. Usa un cero del mismo tipo que los datos, por ejemplo `0 * x[0]`, y no uses ninguna constante `float` en las cuentas. Con eso, la misma función sirve para calcular en coma flotante y para comprobar exactamente que un vector es el estacionario.
</details>

## Etapa 3: el método de la potencia y cuándo parar

Empieza en el reparto uniforme y aplica `paso` hasta que el cambio ‖**x**ₖ − **x**ₖ₋₁‖₁ baje de `tol`. ¿Qué garantiza eso sobre el error de verdad, ‖**x**ₖ − **π**‖₁? Aquí entra lo que el capítulo 18 dijo sobre el teletransporte: para cualquier vector **z** cuyas componentes sumen 0 (la diferencia de dos repartos), ‖G·**z**‖₁ ≤ α·‖**z**‖₁. Con eso, la cota es una línea de cuentas, y es la que hay que devolver en `cota`. También da el número máximo de iteraciones: el cambio inicial es como mucho 2 (la distancia máxima entre dos repartos), y cada iteración lo multiplica como mucho por α.

<details class="ej" markdown="1">
<summary>Pista: de dónde sale ‖G·z‖₁ ≤ α·‖z‖₁</summary>

Si las componentes de **z** suman 0, el término del teletransporte, (1 − α)·(Σzⱼ)/n·**1**, desaparece, y queda α·M_c·**z**. M_c es estocástica, y en el capítulo 18 viste que una matriz estocástica no aumenta la norma 1. Así que ‖G·**z**‖₁ = α·‖M_c·**z**‖₁ ≤ α·‖**z**‖₁.
</details>

<details class="ej" markdown="1">
<summary>Pista: la cota del error</summary>

Como **π** = G·**π**, el error cumple **x**ₖ − **π** = G·(**x**ₖ₋₁ − **π**), así que ‖**x**ₖ − **π**‖₁ ≤ α·‖**x**ₖ₋₁ − **π**‖₁. Ahora escribe **x**ₖ₋₁ − **π** = (**x**ₖ₋₁ − **x**ₖ) + (**x**ₖ − **π**), usa la desigualdad triangular y despeja ‖**x**ₖ − **π**‖₁. Sale ‖**x**ₖ − **π**‖₁ ≤ α·δ/(1 − α), con δ el último cambio. Con α = 0,85, el factor es 5,7: el error puede ser casi seis veces el cambio. Con α = 0,99 sería 99 veces, y un criterio de parada ingenuo («el cambio es pequeño, ya está») engañaría.
</details>

## Etapa 4: la solución exacta

El estacionario cumple **π** = G·**π** y Σπᵢ = 1. Sustituyendo la expresión de G·**x** de la etapa 2 y usando que Σπⱼ = 1, sale un sistema lineal **no homogéneo**, que tiene solución única (no hace falta quitar ninguna ecuación, como en el capítulo 18):

(I − α·M_c)·**π** = (1 − α)/n·**1**

La matriz I − α·M_c es invertible porque los autovalores de α·M_c tienen módulo como mucho α < 1, así que ninguno vale 1. Constrúyela llena (para redes pequeñas) y resuélvela con eliminación de Gauss con pivoteo parcial (capítulo 5). Si los datos son `Fraction`, el resultado es exacto, y sirve para comprobar el método iterativo sin ninguna duda sobre el redondeo.

<details class="ej" markdown="1">
<summary>Pista: los elementos de la matriz</summary>

Empieza con la identidad y resta α·M_c columna a columna: en la columna de una página j con enlaces, resta α/dⱼ en la fila de cada destino; en la de una colgante, resta α/n en todas las filas. Añade el lado derecho, (1 − α)/n, como columna extra de la matriz ampliada. Para que todo sea del tipo de `alfa`, escribe el uno de la identidad como `alfa ** 0`: con una `Fraction` da `Fraction(1)`, y con un `float`, 1.0.
</details>

<details class="ej" markdown="1">
<summary>Pista: el pivoteo con fracciones</summary>

Con fracciones no hay error de redondeo, así que el pivoteo parcial no hace falta para la precisión; solo hace falta no dividir por cero. Pero el mismo código tiene que funcionar con `float`, y ahí sí importa (capítulo 5). Elegir el pivote de mayor valor absoluto sirve para los dos casos, porque `abs` funciona con `Fraction`.
</details>

## Etapa 5: una red grande

Con 20.000 páginas y 100.000 enlaces aleatorios, la matriz llena tendría 4·10⁸ elementos; la dispersa, 100.000. Tu `pagerank` tiene que converger en menos de 100 iteraciones sin cambiar nada. Si tarda mucho, mira si en `paso` hay algo que no sea proporcional a n + e: un `sum` dentro del bucle de las páginas, una búsqueda en una lista en lugar de un índice, una copia de la lista entera en cada página.

<details class="ej" markdown="1">
<summary>Pista: por qué converge más deprisa que la red de referencia</summary>

La cota del capítulo 18 dice que el error baja al menos como αᵏ, pero solo es una cota. La velocidad de verdad la da |λ₂| de G, que es α por el segundo autovalor de M_c. En la red de referencia ese autovalor vale −1 por la trampa E–F, y la convergencia es exactamente 0,85ᵏ. En una red aleatoria grande, los enlaces mezclan muy deprisa (desde cualquier página se llega a casi cualquier otra en pocos saltos) y el segundo autovalor de M_c es pequeño, así que unas pocas decenas de iteraciones bastan.
</details>

## Para ir más allá

- **PageRank personalizado.** Cambia el teletransporte uniforme por un reparto **v** (por ejemplo, concentrado en las páginas que un usuario ha marcado como favoritas): G = α·M_c + (1 − α)·**v****1**ᵀ. El resultado ordena las páginas por cercanía a esas favoritas. Comprueba que la cota de la etapa 3 sigue valiendo.
- **Sensibilidad a α.** Calcula el PageRank exacto de la red de referencia con α = 0,5; 0,85; 0,95 y 0,99. ¿Qué pasa con E y F cuando α → 1? Relaciónalo con la cadena sin teletransporte del capítulo 18.
- **Gauss-Seidel.** El sistema de la etapa 4 se puede resolver con métodos iterativos (capítulo 24): Gauss-Seidel usa en cada componente los valores ya actualizados en la misma iteración. Mide cuántas iteraciones ahorra respecto al método de la potencia.
- **Una red real.** Descarga un grafo público de enlaces (por ejemplo, de la colección SNAP de Stanford), léelo línea a línea y calcula su PageRank. Mira qué fracción del PageRank se llevan las páginas colgantes y cuántas iteraciones hacen falta.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
from typing import NamedTuple


class Red(NamedTuple):
    n: int
    inicio: list
    destinos: list
    colgantes: list


class Rango(NamedTuple):
    rango: list
    iteraciones: int
    cambio: float
    cota: float


class NoConverge(ArithmeticError):
    pass


def construir(pares, n):
    salida = [set() for _ in range(n)]
    for origen, destino in pares:
        if not (0 <= origen < n and 0 <= destino < n):
            raise ValueError(f"enlace fuera de rango: {origen} -> {destino}")
        if origen != destino:
            salida[origen].add(destino)
    inicio, destinos = [0], []
    for vecinos in salida:
        destinos.extend(sorted(vecinos))
        inicio.append(len(destinos))
    colgantes = [j for j in range(n) if inicio[j] == inicio[j + 1]]
    return Red(n, inicio, destinos, colgantes)


def paso(red, x, alfa):
    y = [0 * x[0]] * red.n
    for j in range(red.n):
        a, b = red.inicio[j], red.inicio[j + 1]
        if a < b:
            parte = x[j] / (b - a)
            for i in red.destinos[a:b]:
                y[i] += parte
    perdida = sum(x[j] for j in red.colgantes)
    comun = (alfa * perdida + (1 - alfa) * sum(x)) / red.n
    return [alfa * yi + comun for yi in y]


def _validar(alfa, tol):
    if not 0 <= alfa < 1:
        raise ValueError("alfa tiene que estar en [0, 1)")
    if tol <= 0:
        raise ValueError("tol tiene que ser positiva")


def pagerank(red, alfa=0.85, tol=1e-10, max_iter=1000):
    _validar(alfa, tol)
    x = [1 / red.n] * red.n
    cambio = math.inf
    for k in range(1, max_iter + 1):
        nuevo = paso(red, x, alfa)
        cambio = sum(abs(a - b) for a, b in zip(nuevo, x))
        x = nuevo
        if cambio < tol:
            return Rango(x, k, cambio, alfa * cambio / (1 - alfa))
    raise NoConverge(f"sin converger en {max_iter} iteraciones (cambio {cambio:.1e})")


def _matriz_google(red, alfa):
    n = red.n
    a = [[alfa ** 0 * (i == j) for j in range(n)] + [(1 - alfa) / n] for i in range(n)]
    for j in range(n):
        ini, fin = red.inicio[j], red.inicio[j + 1]
        filas = red.destinos[ini:fin] if fin > ini else range(n)
        peso = alfa / (fin - ini) if fin > ini else alfa / n
        for i in filas:
            a[i][j] -= peso
    return a


def exacto(red, alfa=0.85):
    _validar(alfa, 1)
    n = red.n
    a = _matriz_google(red, alfa)
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(a[i][k]))
        a[k], a[p] = a[p], a[k]
        for i in range(k + 1, n):
            factor = a[i][k] / a[k][k]
            if factor:
                for j in range(k, n + 1):
                    a[i][j] -= factor * a[k][j]
    x = [0] * n
    for i in reversed(range(n)):
        x[i] = (a[i][n] - sum(a[i][j] * x[j] for j in range(i + 1, n))) / a[i][i]
    return x


print(comprobar(construir, paso, pagerank, exacto))  # => todas las pruebas superadas
```
</details>

### Detalles que merece la pena mirar

**El resultado exacto.** Con α = 17/20, el PageRank de la red de referencia es un vector de fracciones con denominadores de diez cifras, y el método de la potencia, en 125 iteraciones, coincide con él a 4,5·10⁻¹¹ en norma 1, por debajo de la cota garantizada de 5,5·10⁻¹⁰:

```python
paginas = "ABCDEFG"
pares = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 0), (3, 2), (3, 4), (3, 6), (4, 5), (5, 4)]
red = construir(pares, 7)
pi = exacto(red, Fraction(17, 20))
print(pi[6], round(float(pi[4]), 6))  # => 2162277/47114027 0.248093
r = pagerank(red)
error = sum(abs(a - b) for a, b in zip(r.rango, pi))
print(r.iteraciones, f"{error:.1e}", f"{r.cota:.1e}")  # => 125 4.5e-11 5.5e-10
```

La cota es pesimista en un factor 12, y no es casualidad: supone el peor caso en cada paso, y la red de referencia tiene |λ₂| = α exactamente, que es el peor caso para la velocidad, pero no para la dirección del error.

**Iteraciones frente a α.** El número de iteraciones crece como log(tol)/log α, que se dispara cuando α → 1. La figura enseña el cambio en cada iteración para tres valores, sobre las rectas αᵏ:

```python
for alfa in (0.5, 0.85, 0.95, 0.99):
    r = pagerank(red, alfa=alfa, max_iter=5000)
    print(alfa, r.iteraciones, math.ceil(math.log(1e-10 / 2) / math.log(alfa)), f"{r.cota:.0e}")
```

```text
0.5 30 35 7e-11
0.85 125 146 6e-10
0.95 396 463 2e-09
0.99 2019 2361 1e-08
```

![Gráfica en escala logarítmica del cambio entre iteraciones sucesivas, de 1 a 10 elevado a −12, frente al número de iteración, de 0 a 150, para la red de referencia, con un punto cada cinco iteraciones y una leyenda abajo en el centro. Con α = 0,5, en negro, el cambio cae deprisa y llega a 10 elevado a −12 en la iteración 35; con α = 0,85, en azul, baja más despacio y llega a unos 10 elevado a −12 en la iteración 150; con α = 0,95, en amarillo, en la iteración 150 sigue en 3 por 10 elevado a −5. A partir de la iteración 10, los puntos de cada serie siguen una recta gris discontinua que baja un factor α por iteración.](figures/19-damping-convergence.svg "Con la trampa E–F, el cambio baja exactamente como αᵏ: α = 0,95 necesita tres veces más iteraciones que 0,85")

Con α = 0,99, el modelo se parece más a la web sin teletransporte, pero hacen falta 2000 iteraciones y la cota del error es 99 veces el cambio. Además, el resultado se vuelve muy sensible a la estructura: casi todo el PageRank se va a la trampa. Por eso se usa 0,85, un compromiso entre fidelidad al grafo de enlaces y velocidad y estabilidad del cálculo, que ya era el valor de los experimentos del artículo original.

**La red grande.** La red aleatoria de 20.000 páginas converge en menos de 30 iteraciones, mucho antes que la de referencia, porque su segundo autovalor es pequeño (pista de la etapa 5). Cada iteración recorre los 100.000 enlaces una vez: unas 2·10⁵ operaciones, frente a las 8·10⁸ de un producto por una matriz llena de 20.000×20.000, que además ocuparía 3,2 GB en `float`. La dispersión no es una optimización: es lo que hace posible el cálculo.

**El nodo colgante sin columna.** `paso` nunca construye las columnas de las páginas colgantes; las trata como un único número, la probabilidad que tienen, que se reparte por igual. En la web real, una parte importante de las páginas son colgantes (documentos PDF, páginas que nadie ha rastreado todavía), y guardar sus columnas llenas sería n números por cada una. La misma idea, tratar una parte de rango 1 de la matriz como un número, es la que hace que el teletransporte no cueste nada.
