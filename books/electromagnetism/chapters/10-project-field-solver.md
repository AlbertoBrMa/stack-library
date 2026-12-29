# Proyecto: una calculadora de campos y capacidades

Las calculadoras de impedancia de los fabricantes de placas y los *field solvers* de los programas de diseño hacen, en el fondo, lo mismo: resolver la ecuación de Laplace en el corte de una línea, calcular la carga de cada conductor y, de ahí, la capacidad por metro. En el capítulo 9 resolviste la caja con la tapa a 1 V por relajación; aquí vas a convertir esa idea en una herramienta, con tres cosas que la caja no tenía: **dieléctricos** distintos, **rejillas no uniformes** (finas donde el campo cambia deprisa y gruesas lejos) y el cálculo de la **capacidad**, por la ley de Gauss y por la energía.

Al final la usarás con el **coaxial de referencia** del capítulo 8 (el Belden 8240, un RG-58) y con la **microstrip** de 50 Ω de la placa de dos capas de *Diseño de placas* (apilado en su capítulo 8; la pista de 2,84 mm que da la fórmula de Hammerstad y Jensen, en el 13), y verás de dónde sale cada error. Repasa antes la relajación del capítulo 9, la capacidad del capítulo 8 y el análisis nodal del capítulo 9 de *Circuitos*.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`).

## La rejilla como una red de condensadores

Corta el problema en celdas rectangulares, con un nodo en cada esquina. Entre dos nodos vecinos, separados una distancia L, el campo atraviesa una «cara» de anchura A (media celda a cada lado del tramo): esa franja de dieléctrico es un **condensador plano** de ε·A/L por metro de línea (capítulo 8). La rejilla entera es una **red de condensadores**.

Un nodo libre (que no es de ningún conductor) no tiene carga: la suma de las cargas de sus condensadores es cero. Es la ley de nudos con condensadores, Σ C_k·(V_k − V) = 0, y despejando,

V = Σ C_k·V_k / Σ C_k

cada nodo es la **media ponderada** de sus vecinos, con las capacidades como pesos (con una rejilla cuadrada y un solo material, la media simple del capítulo 9). Resolver la ecuación de Laplace es el **análisis nodal** de una red de miles de nudos, y el SOR, una forma de hacerlo sin escribir la matriz.

![Detalle de una rejilla no uniforme con dos dieléctricos. Una línea horizontal separa el FR-4, abajo y sombreado en amarillo, del aire, arriba. Sobre la rejilla hay cuatro nodos dibujados como puntos: el central, destacado en azul, y sus vecinos a la izquierda, a la derecha, arriba y abajo, a distancias distintas. Cada nodo vecino está unido al central por un pequeño símbolo de condensador. Alrededor del nodo central, un rectángulo a trazos marca su celda de Gauss, que llega a la mitad de cada tramo; para el condensador de la derecha, una cota marca su longitud L, la distancia entre los dos nodos, y otra su cara A, que es medio tramo de aire por arriba y medio tramo de FR-4 por abajo. Una nota dice que su capacidad es (ε_aire·A_arriba + ε_FR4·A_abajo)/L.](figures/10-capacitor-network.svg "Cada tramo de la rejilla es un condensador; cada nodo, un nudo de Kirchhoff")

Así se resuelven de una vez tres cosas:

- **Dieléctricos.** La cara de un tramo por la frontera entre el aire y el FR-4 es mitad de cada uno: dos condensadores en paralelo. La continuidad de la **D** normal del capítulo 8 se cumple sola, porque es lo que dice Kirchhoff en un nodo de la frontera.
- **Rejillas no uniformes.** Tramos distintos, capacidades distintas; la fórmula no cambia.
- **Bordes y simetría.** Un nodo del borde que no esté fijado tiene menos vecinos, y por ese borde no sale carga: es la condición de Neumann, ∂V/∂n = 0, la de un plano de simetría. Puedes resolver medio problema (o un cuarto) y multiplicar la carga por dos (o por cuatro).

La **carga** de un conductor es la de los condensadores que lo unen con el resto, Q = Σ C·(V_conductor − V_vecino): la ley de Gauss sobre una superficie que lo rodea. La **energía** es la de todos los condensadores, W = ½·Σ C·ΔV². Con un conductor a V y los demás a masa, C = Q/V = 2W/V², y si las dos cuentas no coinciden, la red no ha terminado de relajarse.

## Qué vas a construir

Siete piezas. El uso final, para el coaxial de referencia (de él solo hace falta un cuarto del corte, porque el resto es simétrico):

```py
A, B = 0.8382e-3 / 2, 2.95e-3 / 2             # radios del vivo y de la malla
xs = uniforme(0, B, 60)
red = Red(xs, xs, lambda x, y: 2.25)          # polietileno
vivo = [(i, j) for i, x in enumerate(xs) for j, y in enumerate(xs) if math.hypot(x, y) <= A]
fijos = {nodo: 1.0 for nodo in vivo}
fijos |= {(i, j): 0.0 for i, x in enumerate(xs) for j, y in enumerate(xs) if math.hypot(x, y) >= B}
v, pasadas = resolver(red, fijos)
c = 4 * carga(red, v, vivo)                   # cuatro cuartos, a 1 V
print(round(c * 1e12, 1), "pF/m")             # 97.7 pF/m (la fórmula exacta da 99,5)
```

- `uniforme(a, b, n) -> list[float]`: n + 1 coordenadas igualmente espaciadas de a a b, las dos incluidas. `ValueError` si n < 1 o si b ≤ a.
- `graduada(a, b, punto, fino, crece) -> list[float]`: coordenadas crecientes de a a b, las dos incluidas, con un paso `fino` a los dos lados de `punto` (también incluido, y que puede ser a o b) y pasos que se multiplican por `crece` al alejarse de él; el último de cada lado se ajusta para llegar al extremo. `ValueError` si `punto` no está entre a y b, si b ≤ a, si `fino` ≤ 0 o si `crece` < 1.
- `Red(xs, ys, permitividad=...)`: la rejilla con nodos en todas las parejas (xs[i], ys[j]); `permitividad(x, y)` da la εr de la celda cuyo centro es (x, y), y por defecto vale 1. `red.cx(i, j)` es la capacidad del tramo entre (i, j) e (i + 1, j), y `red.cy(i, j)` la del tramo entre (i, j) e (i, j + 1), en unidades de ε0 (el εr·A/L de su condensador, sin unidades). `ValueError` si unas coordenadas no son al menos dos o no son estrictamente crecientes.
- `resolver(red, fijos, omega=None, tol=1e-7, max_iter=100_000) -> (v, pasadas)`: SOR sobre la red. `fijos` es un diccionario `{(i, j): tensión}` con los nodos de los conductores; los demás empiezan a 0 V. Para cuando ningún nodo cambia más de `tol` voltios en una pasada. Sin `omega`, usa el de Young del capítulo 9 con n = el mayor número de nodos de los dos ejes. Devuelve `v[i][j]` y el número de pasadas. `ValueError` si `fijos` está vacío o si `omega` no está entre 0 y 2; `RuntimeError` si no converge.
- `carga(red, v, conductor) -> float`: la carga por metro, en C/m, de los nodos de `conductor`, por la ley de Gauss en la red.
- `energia(red, v) -> float`: la energía por metro, en J/m, de todos los condensadores de la red.
- `linea(c, c_aire) -> (z0, eeff)`: la impedancia característica y la permitividad efectiva de una línea con capacidad por metro `c` con sus dieléctricos y `c_aire` con todo de aire. `ValueError` si alguna no es positiva.

La última necesita un resultado que el capítulo 23 deducirá de los campos y que aquí puedes tomar prestado. En una línea de dos conductores sin materiales magnéticos, la inductancia por metro no depende de los dieléctricos (el campo magnético no los ve), y la de la línea llena de aire cumple L′·C′_aire = 1/c², porque en el aire la onda va a la velocidad de la luz. Así que L′ = 1/(c²·C′_aire), y con la impedancia de una línea sin pérdidas, Z0 = √(L′/C′) (capítulo 13 de *Diseño de placas*):

Z0 = 1/(c·√(C′·C′_aire)),  εeff = C′/C′_aire

La **permitividad efectiva** es la de un dieléctrico uniforme imaginario que daría la misma capacidad: en una microstrip, parte del campo va por el aire y queda entre 1 y la εr del FR-4. La onda viaja a c/√εeff.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(uniforme, graduada, Red, resolver, carga, energia, linea)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella. Las comparaciones exactas usan una tolerancia relativa de 10⁻⁶.

```python
import math

C0 = 299_792_458.0
MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)

def comprobar(uniforme, graduada, Red, resolver, carga, energia, linea):
    def cerca(a, b, rel=1e-6):
        return abs(a - b) <= rel * max(abs(a), abs(b), 1e-300)

    def falla(funcion, *args):
        try:
            funcion(*args)
        except ValueError:
            return True
        return False

    def bordes(xs, ys, arriba=0.0):
        """Los cuatro lados a 0 V salvo la tapa (sin sus esquinas), a 'arriba'."""
        nx, ny = len(xs), len(ys)
        fijos = {}
        for i in range(nx):
            fijos[(i, 0)] = 0.0
            fijos[(i, ny - 1)] = arriba if 0 < i < nx - 1 else 0.0
        for j in range(ny):
            fijos[(0, j)] = fijos[(nx - 1, j)] = 0.0
        return fijos

    # Etapa 1: las coordenadas
    assert uniforme(0, 1, 4) == [0, 0.25, 0.5, 0.75, 1]
    assert falla(uniforme, 0, 1, 0) and falla(uniforme, 1, 1, 4)
    g = graduada(0.0, 10.0, 3.0, 0.1, 1.2)
    assert g[0] == 0 and g[-1] == 10 and 3.0 in g
    pasos = [q - p for p, q in zip(g, g[1:])]
    assert min(pasos) > 0
    k = g.index(3.0)
    assert cerca(pasos[k - 1], 0.1) and cerca(pasos[k], 0.1)
    assert all(0.4 < q / p < 2.5 for p, q in zip(pasos, pasos[1:]))
    assert len(g) < 40 and len(graduada(0.0, 10.0, 5.0, 0.01, 1.2)) < 70
    assert graduada(0.0, 1.0, 0.0, 0.25, 1.0) == [0, 0.25, 0.5, 0.75, 1]
    assert graduada(0.0, 1.0, 1.0, 0.5, 1.0) == [0, 0.5, 1]
    assert falla(graduada, 0, 1, 2, 0.1, 1.2) and falla(graduada, 0, 1, 0.5, 0, 1.2)
    assert falla(graduada, 0, 1, 0.5, 0.1, 0.9)

    # Etapa 2: la red de condensadores
    red = Red(uniforme(0, 1, 4), uniforme(0, 1, 4))
    assert cerca(red.cx(1, 1), 1) and cerca(red.cy(2, 2), 1)
    assert cerca(red.cx(0, 0), 0.5) and cerca(red.cy(4, 3), 0.5)
    red = Red([0, 1, 3], [0, 2])
    assert cerca(red.cx(0, 0), 1) and cerca(red.cx(1, 1), 0.5)
    assert cerca(red.cy(0, 0), 0.25) and cerca(red.cy(1, 0), 0.75)
    red = Red([0, 1, 2], [0, 1, 2], lambda x, y: 4.0 if y < 1 else 1.0)
    assert cerca(red.cx(0, 1), 2.5) and cerca(red.cy(1, 0), 4) and cerca(red.cy(1, 1), 1)
    assert falla(Red, [0, 0, 1], [0, 1]) and falla(Red, [0], [0, 1])

    # Etapa 3: resolver
    xs, ys = uniforme(0, 1, 4), uniforme(0, 1, 10)
    placas = {(i, 0): 0.0 for i in range(5)} | {(i, 10): 1.0 for i in range(5)}
    v, pasadas = resolver(Red(xs, ys), placas)
    assert pasadas > 1 and all(abs(v[i][j] - j / 10) < 1e-6 for i in range(5) for j in range(11))
    capas = Red(xs, uniforme(0, 2, 10), lambda x, y: 4.0 if y < 1 else 1.0)
    v, _ = resolver(capas, placas)
    assert abs(v[2][5] - 0.2) < 1e-6
    xs = uniforme(0, 1, 16)
    v, pasadas = resolver(Red(xs, xs), bordes(xs, xs, 1.0))
    assert abs(v[8][8] - 0.25) < 1e-6 and pasadas < 100
    v, _ = resolver(Red(xs, xs), bordes(xs, xs, 1.0), 1.0)
    assert abs(v[8][8] - 0.25) < 1e-5
    mitad = uniforme(0, 0.5, 8)
    fijos = {(0, j): 0.0 for j in range(17)} | {(i, 0): 0.0 for i in range(1, 9)}
    fijos |= {(i, 16): 1.0 for i in range(1, 9)}          # el borde x = 0,5 queda libre: simetría
    v, _ = resolver(Red(mitad, xs), fijos)
    assert abs(v[8][8] - 0.25) < 1e-6
    assert falla(resolver, Red(xs, xs), {}) and falla(resolver, Red(xs, xs), placas, 2.0)

    # Etapa 4: carga y energía
    ancho, d, er = 0.02, 1e-3, 4.5
    xs, ys = uniforme(0, ancho, 4), uniforme(0, d, 5)
    placas = {(i, 0): 0.0 for i in range(5)} | {(i, 5): 2.0 for i in range(5)}
    red = Red(xs, ys, lambda x, y: er)
    v, _ = resolver(red, placas)
    c = EPS0 * er * ancho / d
    assert cerca(carga(red, v, [(i, 5) for i in range(5)]), 2 * c)
    assert cerca(carga(red, v, [(i, 0) for i in range(5)]), -2 * c)
    assert cerca(energia(red, v), c * 2**2 / 2)
    xs = uniforme(0, 1, 16)
    red = Red(xs, xs)
    v, _ = resolver(red, bordes(xs, xs, 1.0), tol=1e-10)
    tapa = [(i, 16) for i in range(1, 16)]
    resto = [nodo for nodo in bordes(xs, xs) if nodo not in tapa]
    q = carga(red, v, tapa)
    assert q > 0 and abs(q + carga(red, v, resto)) < 1e-9 * q
    assert cerca(2 * energia(red, v), q, 1e-6)

    # Etapa 5: la línea de transmisión
    xs, ys = uniforme(0, ancho, 4), uniforme(0, d, 5)
    placas = {(i, 0): 0.0 for i in range(5)} | {(i, 5): 1.0 for i in range(5)}
    arriba = [(i, 5) for i in range(5)]
    cs = []
    for e in (er, 1.0):
        red = Red(xs, ys, lambda x, y: e)
        cs.append(carga(red, resolver(red, placas)[0], arriba))
    z0, eeff = linea(*cs)
    assert cerca(z0, ETA0 * d / (ancho * math.sqrt(er)), 1e-5) and cerca(eeff, er, 1e-5)
    assert falla(linea, 0.0, 1e-12) and falla(linea, 1e-12, -1e-12)
    return "todas las pruebas superadas"
```

Algunas pruebas merecen una explicación. Las **placas** de la etapa 3 tienen los lados libres: no sale carga por ellos, así que el campo es uniforme, sin efecto de borde (un borde libre es un espejo). Con dos capas de igual grueso y εr 4 y 1, la **D** normal es la misma en las dos, el campo de la de abajo es cuatro veces menor y la frontera queda a 0,2 V. La **media caja** comprueba la simetría. En la etapa 4, la carga de la tapa y la del resto suman cero (todas las líneas de campo de la tapa acaban en las paredes). Y la línea de placas sin efecto de borde de la etapa 5 tiene una impedancia exacta, η0·d/(w·√εr).

## Etapa 1: las coordenadas

`graduada` es la que hace práctica la calculadora. En la microstrip, junto a las aristas de la pista el campo cambia en fracciones de micra; a diez alturas, apenas cambia en un milímetro. Pero la región lejana hay que incluirla, porque una caja a masa cercana roba carga a la pista. Con pasos que crecen un 15 % cada vez, llegar de 40 µm a 60 mm cuesta unos 40 pasos; con una rejilla uniforme, miles.

Escribe una función auxiliar que avance desde `punto` hacia un extremo, multiplicando el paso por `crece` cada vez, y llámala hacia los dos lados.

<details class="ej" markdown="1">
<summary>Pista: el último paso me sale de una micra</summary>

Si avanzas mientras el punto siguiente no se pase del extremo y luego añades el extremo, el último tramo puede quedar diminuto, y un tramo muy corto junto a uno largo no aporta nada. Avanza solo mientras lo que falta sea más de un paso y medio: el último tramo medirá entre medio paso y uno y medio.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo junto los dos lados sin repetir el punto?</summary>

Haz que la función auxiliar devuelva los puntos **sin** el de partida y **con** el extremo. La lista es: los del lado izquierdo al revés, `punto` y los del derecho. Si `punto` es un extremo, ese lado devuelve una lista vacía.
</details>

## Etapa 2: la red

La clase guarda las coordenadas y la εr de cada celda, calculada una vez en su centro. Para el tramo horizontal entre (i, j) e (i + 1, j), la longitud es xs[i + 1] − xs[i] y la cara, media celda por debajo (altura ys[j] − ys[j − 1]) y media por encima (ys[j + 1] − ys[j]), cada una con su εr; en el borde falta una mitad. El vertical, igual con los ejes cambiados. En la prueba con dos materiales: (4·0,5 + 1·0,5)/1 = 2,5.

<details class="ej" markdown="1">
<summary>Pista: ¿qué celda es la (i, j)?</summary>

Con nx nodos en x hay nx − 1 celdas; la (i, j) tiene su esquina de abajo a la izquierda en el nodo (i, j). Los errores de índice se ven enseguida con la rejilla [0, 1, 3] por [0, 2] de las pruebas: dos celdas de anchuras 1 y 2 y una sola fila.
</details>

## Etapa 3: resolver

Es el SOR del capítulo 9 con la media ponderada. Los pesos C_k/ΣC_k no cambian: calcúlalos **una vez** antes de iterar, para cada nodo libre, junto con la posición de cada vecino. La tolerancia por defecto, 10⁻⁷ V, es mucho más fina que la precisión buscada, porque (capítulo 9) el error que queda es varias veces el cambio por pasada. Y el ω de Young es el de una caja **uniforme**: en una rejilla graduada el mejor está más cerca de 2 (etapa 6).

<details class="ej" markdown="1">
<summary>Pista: mi bucle es lentísimo</summary>

Saca del bucle de las pasadas todo lo que se repita: buscar en diccionarios, llamar a `red.cx`, construir tuplas. Guarda los potenciales en una lista plana (el nodo (i, j) en i·ny + j) y, para cada nodo libre, una tupla con su posición y sus cuatro parejas (vecino, peso). A los del borde les faltan vecinos: rellena con el propio nodo y peso cero, y el bucle no necesita ningún `if`.
</details>

<details class="ej" markdown="1">
<summary>Pista: la prueba de las capas da 0,5 en lugar de 0,2</summary>

Estás usando la media simple, o una capacidad que no ve el dieléctrico: en la frontera, el vecino de abajo (εr = 4) tiene que pesar cuatro veces más. Revisa que `permitividad` se evalúe en el **centro** de las celdas: en un nodo de la frontera, y < 1 es falso.
</details>

## Etapa 4: carga y energía

La carga es la suma, para cada nodo del conductor y cada vecino que **no** sea del conductor, de ε0·C·(V_nodo − V_vecino). La energía, ½·ε0·Σ C·ΔV² sobre todos los tramos, también los que unen dos conductores (el de la tapa con una esquina de la caja).

Coinciden porque, en la red como en el continuo, la energía es ½·Σ Q_conductor·V_conductor: los nodos libres no aportan porque su carga es cero, que es lo que el SOR impone. Si no ha convergido, les queda carga y las dos cuentas se separan.

<details class="ej" markdown="1">
<summary>Pista: la carga de la tapa y la del resto no suman cero</summary>

Que la tolerancia sea fina (la prueba usa 10⁻¹⁰), y que no te dejes los tramos entre fijos: el de un nodo de la tapa con una esquina a 0 V cuenta para la tapa y para la esquina, con signos opuestos.
</details>

## Etapa 5: la línea

Dos líneas. Lo interesante es el uso: hay que resolver **dos veces** el mismo problema, con los materiales y con todo de aire, y calcular la carga del vivo en las dos.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no basta con una sola resolución?</summary>

Porque Z0 = √(L′/C′) necesita L′ y la calculadora solo da capacidades; la línea de aire convierte una en otra, L′ = 1/(c²·C′_aire). En una microstrip el medio no es homogéneo y la onda es **casi** TEM: es la aproximación **cuasiestática**, buena mientras la sección sea mucho menor que la longitud de onda; a varios gigahercios la εeff sube con la frecuencia (la **dispersión** de la microstrip).
</details>

## Etapa 6: el coaxial y la microstrip de referencia

Con todas las pruebas superadas, usa la calculadora con las dos líneas del libro.

**El coaxial.** El Belden 8240 del capítulo 8: vivo de 0,8382 mm, polietileno de 2,95 mm, εr ≈ 2,25 (la hoja no la da; su velocidad del 66 % corresponde a 2,30). La fórmula exacta, 2πε/ln(b/a), da 99,5 pF/m. Resuelve un cuarto del corte con 30, 60 y 120 intervalos. Los círculos se dibujan con escalones, y el error bajará a la mitad al duplicar la rejilla, no a la cuarta parte: con «error ∝ h», Richardson es 2·C(fina) − C(gruesa).

![Un cuarto del corte del coaxial de referencia sobre una rejilla de 12 por 12 intervalos. En la esquina de abajo a la izquierda está el centro del cable; los ejes x e y, que son planos de simetría, son bordes libres. El arco del vivo, de radio a, y el de la malla, de radio b, están dibujados como curvas. Los nodos de la rejilla que caen dentro del vivo están marcados en azul y los que caen fuera de la malla, en gris: forman dos escaleras que siguen los arcos, la del vivo por dentro y la de la malla por fuera. Entre las dos escaleras, los nodos libres, como puntos pequeños. Una nota dice que la escalera hace los conductores efectivamente más pequeño el vivo y más grande la malla, así que la capacidad sale por debajo.](figures/10-coax-staircase.svg "El coaxial en una rejilla cuadrada: los círculos se convierten en escaleras")

**La microstrip.** La pista de 2,84 mm sobre 1,53 mm de FR-4 con εr = 4,5. Resuelve la **mitad derecha** (x = 0, el eje, queda libre) con el plano en la fila de abajo, la pista sin espesor como una fila de nodos a 1 V y una caja a masa a 40 alturas; coordenadas graduadas, finas en la arista (x = 1,42 mm) y a la altura de la pista. Prueba pasos finos de h/40, h/80 y h/160, y luego otro `crece`, otra caja y el espesor de 35 µm. Compara con Hammerstad y Jensen (capítulo 13 de *Diseño de placas*): sin espesor, 50,45 Ω y εeff = 3,390; con 35 µm, 49,98 Ω y 3,364.

![Corte de la microstrip de referencia, calculado con la calculadora, en la zona cercana a la pista. Abajo, el plano de masa como una línea gruesa; encima, el FR-4 de 1,53 mm, sombreado en amarillo, y sobre él la pista de 2,84 mm como un trazo grueso azul, centrada. Por encima del FR-4, aire. Al fondo, en gris claro, las líneas de la rejilla graduada: muy juntas en las aristas de la pista y a la altura de la pista, y cada vez más separadas hacia fuera. Encima, nueve equipotenciales de 0,1 a 0,9 V: las de valor alto envuelven la pista, apretadas junto a sus aristas, y las de valor bajo se extienden por el aire y el FR-4 y bajan hacia el plano lejos de la pista. Dentro del FR-4, bajo la pista, las equipotenciales son casi horizontales y están igualmente separadas, como en un condensador plano.](figures/10-microstrip-field.svg "La microstrip de referencia: equipotenciales sobre la rejilla graduada")

<details class="ej" markdown="1">
<summary>Pista: el resultado depende de omega aunque las pruebas pasan</summary>

Si depende, has parado antes de converger; lo que depende de ω es **cuántas pasadas** hacen falta. Prueba valores entre 1,9 y 1,99 con la rejilla gruesa: con h/40, 1,98 necesita unas 800 pasadas por resolución; 1,95, unas 1300, y el de Young (1,89), casi 3000.
</details>

<details class="ej" markdown="1">
<summary>Pista: con la pista gruesa, ¿qué coordenadas uso en y?</summary>

Dos tramos pegados: de 0 a h, fino en h (`punto` = b), y de h + t a la caja, fino en h + t (`punto` = a). La pista son las filas y = h e y = h + t, las dos a 1 V; la celda de 35 µm entre ellas es cobre y su εr da igual.
</details>

## Para ir más allá

- **El ancho de 50 Ω**: envuelve la microstrip en una bisección sobre la anchura, como `ancho_para` en el capítulo 13 de *Diseño de placas*, empezando con una rejilla gruesa.
- **Stripline y máscara**: pon un segundo plano encima (la stripline tiene fórmula exacta en ese capítulo: compruébala) o 20 µm de máscara de εr 3,5 sobre la pista, y mira cuánto baja la impedancia.
- **Pares diferenciales**: dos pistas a +1 V y −1 V dan la impedancia de modo impar del capítulo 14 de *Diseño de placas*; con simetría, basta media red, pero en el modo impar el plano de simetría es una **pared a 0 V**, no un borde libre.
- **Bordes curvos mejores**: acorta el condensador del tramo que cruza el círculo a la distancia real hasta él, y el error del coaxial bajará como h² en lugar de como h.
- **Campo máximo**: calcula **E** en cada celda y busca el máximo. En la arista de la pista sin espesor crece sin límite al afinar la rejilla: lo que limita el real es el radio de la arista.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
def uniforme(a, b, n):
    if n < 1 or not b > a:
        raise ValueError("hacen falta n >= 1 y b > a")
    return [a + (b - a) * k / n for k in range(n)] + [b]

def _lado(desde, hasta, fino, crece):
    """Puntos de 'desde' (sin incluirlo) a 'hasta' (incluido), con pasos que crecen."""
    sentido = 1 if hasta > desde else -1
    puntos, x, paso = [], desde, fino
    while abs(hasta - x) > 1.5 * paso:
        x += sentido * paso
        puntos.append(x)
        paso *= crece
    if desde != hasta:
        puntos.append(hasta)
    return puntos

def graduada(a, b, punto, fino, crece):
    if not a <= punto <= b or not b > a or fino <= 0 or crece < 1:
        raise ValueError("hace falta a <= punto <= b, a < b, fino > 0 y crece >= 1")
    return _lado(punto, a, fino, crece)[::-1] + [punto] + _lado(punto, b, fino, crece)

class Red:
    def __init__(self, xs, ys, permitividad=lambda x, y: 1.0):
        for c in (xs, ys):
            if len(c) < 2 or any(q <= p for p, q in zip(c, c[1:])):
                raise ValueError("las coordenadas tienen que ser al menos dos y crecientes")
        self.xs, self.ys = list(xs), list(ys)
        self.nx, self.ny = len(xs), len(ys)
        self.er = [[permitividad((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2)
                    for j in range(self.ny - 1)] for i in range(self.nx - 1)]

    def cx(self, i, j):
        xs, ys, er = self.xs, self.ys, self.er
        cara = 0.0
        if j > 0:
            cara += er[i][j - 1] * (ys[j] - ys[j - 1])
        if j < self.ny - 1:
            cara += er[i][j] * (ys[j + 1] - ys[j])
        return cara / 2 / (xs[i + 1] - xs[i])

    def cy(self, i, j):
        xs, ys, er = self.xs, self.ys, self.er
        cara = 0.0
        if i > 0:
            cara += er[i - 1][j] * (xs[i] - xs[i - 1])
        if i < self.nx - 1:
            cara += er[i][j] * (xs[i + 1] - xs[i])
        return cara / 2 / (ys[j + 1] - ys[j])

    def vecinos(self, i, j):
        """Los nodos vecinos de (i, j), cada uno con la capacidad del tramo que los une."""
        if i < self.nx - 1:
            yield (i + 1, j), self.cx(i, j)
        if i > 0:
            yield (i - 1, j), self.cx(i - 1, j)
        if j < self.ny - 1:
            yield (i, j + 1), self.cy(i, j)
        if j > 0:
            yield (i, j - 1), self.cy(i, j - 1)

def _pesos(red, fijos):
    """Para cada nodo libre: su posición y sus cuatro parejas (vecino, peso), en una tupla plana."""
    ny, libres = red.ny, []
    for i in range(red.nx):
        for j in range(ny):
            if (i, j) in fijos:
                continue
            k = i * ny + j
            pares = list(red.vecinos(i, j))
            total = sum(c for _, c in pares)
            pesos = [(a * ny + b, c / total) for (a, b), c in pares]
            pesos += [(k, 0.0)] * (4 - len(pesos))      # en el borde faltan vecinos: peso cero
            libres.append((k, *pesos[0], *pesos[1], *pesos[2], *pesos[3]))
    return libres

def resolver(red, fijos, omega=None, tol=1e-7, max_iter=100_000):
    if not fijos:
        raise ValueError("sin ningún nodo fijo, el potencial no está determinado")
    if omega is None:
        omega = 2 / (1 + math.sin(math.pi / max(red.nx, red.ny)))
    if not 0 < omega < 2:
        raise ValueError("omega tiene que estar entre 0 y 2")
    ny = red.ny
    v = [0.0] * (red.nx * ny)
    for (i, j), tension in fijos.items():
        v[i * ny + j] = tension
    libres = _pesos(red, fijos)
    for pasada in range(1, max_iter + 1):
        cambio = 0.0
        for k, a, pa, b, pb, c, pc, d, pd in libres:
            paso = omega * (pa * v[a] + pb * v[b] + pc * v[c] + pd * v[d] - v[k])
            v[k] += paso
            if abs(paso) > cambio:
                cambio = abs(paso)
        if cambio < tol:
            return [v[i * ny:(i + 1) * ny] for i in range(red.nx)], pasada
    raise RuntimeError(f"no converge en {max_iter} pasadas")

def carga(red, v, conductor):
    dentro = set(conductor)
    q = 0.0
    for i, j in dentro:
        for (a, b), c in red.vecinos(i, j):
            if (a, b) not in dentro:
                q += c * (v[i][j] - v[a][b])
    return EPS0 * q

def energia(red, v):
    w = 0.0
    for i in range(red.nx):
        for j in range(red.ny):
            if i < red.nx - 1:
                w += red.cx(i, j) * (v[i + 1][j] - v[i][j]) ** 2
            if j < red.ny - 1:
                w += red.cy(i, j) * (v[i][j + 1] - v[i][j]) ** 2
    return EPS0 * w / 2

def linea(c, c_aire):
    if c <= 0 or c_aire <= 0:
        raise ValueError("las capacidades tienen que ser positivas")
    return 1 / (C0 * math.sqrt(c * c_aire)), c / c_aire

print(comprobar(uniforme, graduada, Red, resolver, carga, energia, linea))  # => todas las pruebas superadas
```

La etapa 6, primero con el coaxial:

```python
A, B, ER_PE = 0.8382e-3 / 2, 2.95e-3 / 2, 2.25     # Belden 8240, capítulo 8

def coaxial(n):
    xs = uniforme(0, B, n)                          # un cuarto del corte
    red = Red(xs, xs, lambda x, y: ER_PE)
    vivo = [(i, j) for i, x in enumerate(xs) for j, y in enumerate(xs) if math.hypot(x, y) <= A]
    fijos = {nodo: 1.0 for nodo in vivo}
    fijos |= {(i, j): 0.0 for i, x in enumerate(xs) for j, y in enumerate(xs)
              if math.hypot(x, y) >= B}
    v, _ = resolver(red, fijos)
    return 4 * carga(red, v, vivo), 4 * 2 * energia(red, v)

exacta = 2 * math.pi * EPS0 * ER_PE / math.log(B / A)
print(round(exacta * 1e12, 2), "pF/m")  # => 99.48 pF/m
capacidades = {}
for n in (30, 60, 120):
    c, c_energia = coaxial(n)
    capacidades[n] = c
    print(n, round(c * 1e12, 2), round(c / exacta, 4), abs(c_energia / c - 1) < 1e-4)
richardson = 2 * capacidades[120] - capacidades[60]
print(round(richardson * 1e12, 1), "pF/m;", round(richardson / exacta, 3))  # => 99.3 pF/m; 0.998
```

```text
99.48 pF/m
30 94.97 0.9547 True
60 97.72 0.9824 True
120 98.5 0.9901 True
99.3 pF/m; 0.998
```

Y la microstrip:

```python
W, H, ER_FR4 = 2.84e-3, 1.53e-3, 4.5               # Diseño de placas, capítulos 8 y 13

def microstrip(fino, crece=1.15, borde=40 * H, t=0.0, omega=1.98):
    xs = graduada(0, borde, W / 2, fino, crece)     # la mitad derecha
    if t > 0:
        ys = graduada(0, H, H, fino, crece) + graduada(H + t, borde, H + t, fino, crece)
    else:
        ys = graduada(0, borde, H, fino, crece)
    tira = [(i, j) for i, x in enumerate(xs) for j, y in enumerate(ys)
            if x <= W / 2 and H <= y <= H + t]
    fijos = {nodo: 1.0 for nodo in tira}
    for i in range(len(xs)):
        fijos[(i, 0)] = fijos[(i, len(ys) - 1)] = 0.0  # el plano y la tapa de la caja
    for j in range(len(ys)):
        fijos[(len(xs) - 1, j)] = 0.0                # la pared de la caja (x = 0 queda libre)
    cs = []
    for er in (ER_FR4, 1.0):
        red = Red(xs, ys, lambda x, y: er if y < H else 1.0)
        v, _ = resolver(red, fijos, omega)
        cs.append(2 * carga(red, v, tira))
    return cs, len(xs), len(ys)

zs = []
for f in (40, 80, 160):
    cs, nx, ny = microstrip(H / f)
    z, eeff = linea(*cs)
    zs.append(z)
    print(f"h/{f}: {nx} x {ny} nodos, Z0 = {z:.2f} ohmios, eeff = {eeff:.3f}")
print(round(zs[1] - zs[0], 3), round(zs[2] - zs[1], 3), round(2 * zs[2] - zs[1], 2))  # => 0.151 0.084 50.34
for crece in (1.15, 1.08):
    print("crece", crece, round(linea(*microstrip(H / 40, crece)[0])[0], 3))
print("caja a 20 h:", round(linea(*microstrip(H / 40, borde=20 * H)[0])[0], 3))
cs, nx, ny = microstrip(H / 80, t=35e-6)
z, eeff = linea(*cs)
print(round(z, 2), round(eeff, 3))  # => 49.75 3.367
print(round(cs[0] * 1e12, 1), "pF/m;", round(1 / (C0**2 * cs[1]) * 1e9, 1), "nH/m")  # => 123.0 pF/m; 304.5 nH/m
```

```text
h/40: 54 x 54 nodos, Z0 = 50.02 ohmios, eeff = 3.391
h/80: 63 x 63 nodos, Z0 = 50.17 ohmios, eeff = 3.390
h/160: 73 x 73 nodos, Z0 = 50.25 ohmios, eeff = 3.389
0.151 0.084 50.34
crece 1.15 50.018
crece 1.08 50.067
caja a 20 h: 49.956
49.75 3.367
123.0 pF/m; 304.5 nH/m
```

Detalles que merece la pena mirar:

- **El coaxial: la escalera manda.** Con 30, 60 y 120 intervalos, la capacidad se queda un 4,5 %, un 1,8 % y un 1 % por debajo de la fórmula: el error es de **primer orden**, el de un borde dibujado con escalones de tamaño h, y siempre por debajo, porque la escalera encoge el vivo y agranda la malla. Richardson lo deja en un 0,2 %. La energía y la carga coinciden en las cuatro primeras cifras: la red ha convergido; lo que falla es la geometría. Los 93,5 pF/m de la hoja están un 6 % por debajo de la fórmula por razones físicas (capítulo 8), no numéricas.
- **La microstrip: tres errores.** El paso en la arista da un error de primer orden (0,151 Ω y luego 0,084), porque el campo en una arista afilada no tiene límite; Richardson da 50,34 Ω. Suavizar el crecimiento de 1,15 a 1,08 sube 0,05 Ω, y como ese error también va con (crece − 1), al límite le faltan unos 0,1 Ω. La caja a 40 alturas apenas roba nada (a 20 baja 0,06 Ω). Sumando, entre 50,4 y 50,5 Ω para la pista sin espesor: los 50,45 de Hammerstad y Jensen, dentro de la incertidumbre de las extrapolaciones. La εeff coincide con la fórmula (3,390) en todas las rejillas, porque es un cociente y los errores se cancelan.
- **El espesor.** Los 35 µm bajan la impedancia unos 0,4 Ω (Hammerstad y Jensen dicen 0,47): con las correcciones, la pista de 2,84 mm queda en unos **50,0 Ω** con εeff ≈ 3,37, y la calculadora confirma la anchura de *Diseño de placas*. La rejilla de h/80 da C′ = 123,0 pF/m y L′ = 304,5 nH/m; con Z0 = 50,0 Ω y εeff = 3,367, C′ = √εeff/(c·Z0) ≈ 122 pF/m y L′ = Z0·√εeff/c ≈ 306 nH/m, los valores que usará el capítulo 23. Las tolerancias de fabricación (±10 % en la impedancia) son cien veces mayores que estos errores: para diseñar, la rejilla gruesa sobra.
- **Por qué ω = 1,98.** Con 54 × 54 nodos, el ω de Young es 1,89 y la microstrip necesita casi 3000 pasadas; con 1,98, unas 800, con el mismo resultado. Los programas profesionales usan métodos más rápidos (multirrejilla, gradiente conjugado, elementos de contorno).
- **Un circuito, literalmente.** Ningún paso usa derivadas: solo condensadores planos y la ley de nudos. Es el método de los volúmenes finitos escrito como un circuito, y el capítulo 11 lo reutiliza cambiando condensadores por resistencias.
</details>
