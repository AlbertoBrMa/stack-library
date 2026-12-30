# Proyecto: una herramienta de retratos de fase

En los capítulos 10 a 13 has dibujado retratos de fase a mano: eliges unas cuantas condiciones iniciales, integras, buscas los equilibrios, miras el jacobiano y, si hay una silla, trazas sus separatrices para ver dónde se separan los destinos. Cada sistema nuevo pide repetir lo mismo. Ese trabajo es mecánico, y por eso existen herramientas que lo hacen solas (`pplane`, el clásico de MATLAB de John Polking, o las funciones de retratos de Mathematica). En este proyecto vas a escribir la tuya: le das una función **f**(x, y), una caja y unas semillas, y te devuelve un SVG con el campo de direcciones, las trayectorias, los equilibrios clasificados y las separatrices de cada silla.

El SVG lo escribes tú, con cadenas, sin ninguna biblioteca de gráficos: es texto con unas pocas etiquetas (`<line>`, `<polyline>`, `<circle>`), y generarlo a mano obliga a pensar en lo que de verdad importa, como pasar de unidades del problema a píxeles, decidir cuándo para una trayectoria o qué hacer cuando el integrador devuelve un infinito. Repasa antes el capítulo 5 (RK4), el 10 (clasificación por traza y determinante y sus fronteras en coma flotante) y el 11 (Newton con el jacobiano numérico y la linealización).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `typing` y, para las pruebas, `xml.etree.ElementTree`).

## Qué vas a construir

Un módulo con seis funciones públicas, un tipo para los equilibrios y una excepción. Así se usa con el modelo de competencia entre dos especies x′ = x·(3 − x − 2y), y′ = y·(2 − x − y), el mismo tipo de sistema que el último ejercicio del capítulo 13:

```py
competencia = lambda x, y: (x * (3 - x - 2 * y), y * (2 - x - y))
caja = (-0.5, 3.5, -0.5, 2.5)                  # xmin, xmax, ymin, ymax
equilibrios(competencia, caja)
# [Equilibrio(x=0.0, y=0.0, tipo='nodo inestable'), Equilibrio(x=0.0, y=2.0, tipo='nodo estable'),
#  Equilibrio(x=1.0, y=1.0, tipo='silla'),
#  Equilibrio(x=3.0, y=-2.877764582246251e-27, tipo='nodo estable')]
svg = retrato(competencia, caja, semillas=[(0.2, 0.1), (3.0, 2.0), (0.5, 2.3)])
open("competencia.svg", "w").write(svg)          # ábrelo con el navegador
```

- `Equilibrio`: una `NamedTuple` con `x`, `y` y `tipo`.
- `NoConverge`: excepción que hereda de `ArithmeticError`; la lanza Newton cuando no llega a un equilibrio.
- `jacobiano(f, x, y)`: la matriz 2 × 2 de derivadas parciales en (x, y), con diferencias centradas, como tupla de filas.
- `clasificar(j, tol=1e-7)`: el tipo de equilibrio que corresponde a esa matriz: `"silla"`, `"nodo estable"`, `"nodo inestable"`, `"foco estable"`, `"foco inestable"` o `"no hiperbólico"` (determinante o traza nulos dentro de la tolerancia, donde la linealización no decide: capítulo 11).
- `equilibrios(f, caja, n=9)`: lanza Newton desde una rejilla de n × n semillas y devuelve, ordenados, los equilibrios distintos que caen dentro de la caja, cada uno con su tipo.
- `trayectoria(f, x, y, caja, h=0.01, pasos=3000)`: la lista de puntos de RK4 desde (x, y), con h negativo hacia el pasado. Para al salir de la caja, al llegar a un equilibrio (la velocidad se hace despreciable) o si aparece un infinito o un NaN, y nunca devuelve puntos fuera de la caja.
- `separatrices(f, eq, caja, h=0.01, pasos=3000)`: las cuatro ramas de una silla, como pares `(tipo, puntos)` con tipo `"estable"` o `"inestable"`. Lanza `ValueError` si el equilibrio no es una silla.
- `retrato(f, caja, semillas, ancho=480, alto=360, h=0.01, pasos=3000)`: el SVG completo, como cadena.

La figura muestra el resultado para la competencia, dibujado con la misma receta: el origen es un nodo inestable (las dos especies, si son pocas, crecen), los nodos estables (3, 0) y (0, 2) son los dos finales posibles (una especie echa a la otra) y la coexistencia (1, 1) es una silla. La separatriz estable de esa silla parte el primer cuadrante en las dos cuencas de atracción: de qué lado empiezas decide quién gana.

![Retrato de fase del modelo de competencia, con la especie x en horizontal, de menos 0,5 a 3,5, y la especie y en vertical, de menos 0,5 a 2,5, con un campo de flechas gris de fondo. Hay cuatro equilibrios: puntos llenos, estables, en (3, 0) y (0, 2), y puntos huecos en el origen, nodo inestable, y en (1, 1), la silla. Desde la silla salen dos separatrices negras, una hacia (0, 2) y otra hacia (3, 0), con flechas que se alejan de la silla. Las dos separatrices estables, amarillas, llegan a la silla: una desde el origen y otra desde la esquina de arriba a la derecha, con flechas que apuntan hacia la silla; juntas forman la frontera entre las dos cuencas. Siete trayectorias azules con flechas acaban todas en uno de los dos nodos estables: las que empiezan por encima de la curva amarilla, en (0, 2), y las de debajo, en (3, 0).](figures/14-ode-portrait-tool.svg "El retrato de la competencia: dos finales posibles y la separatriz estable de la silla como frontera")

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(jacobiano, clasificar, equilibrios, trayectoria, separatrices, retrato)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella. Usan cuatro sistemas que ya conoces: el péndulo amortiguado del capítulo 11 (g/L = 9,81 y b = 0,5 s⁻¹), la competencia, Lotka-Volterra del capítulo 13 y Van der Pol con μ = 1 del capítulo 12. Del SVG no miran los píxeles, sino su estructura: lo leen con `xml.etree.ElementTree` y cuentan trayectorias, separatrices y equilibrios.

```python
import math
import xml.etree.ElementTree as ET


def comprobar(jacobiano, clasificar, equilibrios, trayectoria, separatrices, retrato):
    pendulo = lambda x, y: (y, -9.81 * math.sin(x) - 0.5 * y)
    competencia = lambda x, y: (x * (3 - x - 2 * y), y * (2 - x - y))
    lotka = lambda x, y: (x * (1 - 0.1 * y), y * (-1.5 + 0.075 * x))
    van_der_pol = lambda x, y: (y, (1 - x * x) * y - x)
    cerca = lambda p, q, tol=1e-6: math.dist(p, q) < tol

    # Etapa 1: el jacobiano y la clasificación
    (a, b), (c, d) = jacobiano(pendulo, 0.0, 0.0)
    assert cerca((a, b, c, d), (0.0, 1.0, -9.81, -0.5))
    (a, b), (c, d) = jacobiano(lotka, 20.0, 10.0)
    assert cerca((a, d), (0.0, 0.0), 1e-9) and cerca((b, c), (-2.0, 0.75))
    tipos = {((-1, 0), (0, -2)): "nodo estable", ((1, 0), (0, 3)): "nodo inestable",
             ((1, 0), (0, -1)): "silla", ((-0.1, 1), (-1, -0.1)): "foco estable",
             ((1, 1), (-1, 1)): "foco inestable", ((0, 1), (-1, 0)): "no hiperbólico",
             ((0, 0), (0, 1)): "no hiperbólico", ((-1, 1), (0, -1)): "nodo estable"}
    for matriz, tipo in tipos.items():
        assert clasificar(matriz) == tipo, (matriz, clasificar(matriz))
    assert clasificar(((1e-13, 1.0), (-1.0, 0.0))) == "no hiperbólico"

    # Etapa 2: los equilibrios
    eqs = equilibrios(pendulo, (-4.0, 4.0, -3.0, 3.0))
    assert len(eqs) == 3
    assert [e.tipo for e in eqs] == ["silla", "foco estable", "silla"]
    assert cerca((eqs[0].x, eqs[2].x), (-math.pi, math.pi), 1e-9)
    eqs = equilibrios(competencia, (-0.5, 3.5, -0.5, 2.5))
    esperados = [((0, 0), "nodo inestable"), ((0, 2), "nodo estable"),
                 ((1, 1), "silla"), ((3, 0), "nodo estable")]
    assert len(eqs) == 4
    for e, (punto, tipo) in zip(eqs, esperados):
        assert cerca((e.x, e.y), punto, 1e-9) and e.tipo == tipo
    eqs = equilibrios(lotka, (-1.0, 40.0, -1.0, 25.0))
    assert [e.tipo for e in eqs] == ["silla", "no hiperbólico"]
    assert [e.tipo for e in equilibrios(van_der_pol, (-3.0, 3.0, -3.0, 3.0))] == ["foco inestable"]
    assert equilibrios(lambda x, y: (1.0, x), (-1.0, 1.0, -1.0, 1.0)) == []

    # Etapa 3: trayectorias que saben cuándo parar
    caja = (-2.0, 2.0, -2.0, 2.0)
    hacia = trayectoria(lambda x, y: (-x, -2 * y), 1.0, 1.0, caja, 0.01, 5000)
    assert hacia[0] == (1.0, 1.0) and len(hacia) < 5001 and math.hypot(*hacia[-1]) < 1e-5
    fuera = trayectoria(lambda x, y: (x, y), 1.0, 1.0, caja, 0.01, 5000)
    assert all(abs(x) <= 2 and abs(y) <= 2 for x, y in fuera) and fuera[-1][0] > 1.95
    assert cerca(fuera[1], (math.exp(0.01), math.exp(0.01)), 1e-10)
    atras = trayectoria(lambda x, y: (x, y), 1.0, 1.0, caja, -0.01, 5000)
    assert math.hypot(*atras[-1]) < 1e-5
    ciclo = trayectoria(van_der_pol, 0.1, 0.0, (-3.0, 3.0, -4.0, 4.0), 0.01, 3000)
    assert len(ciclo) == 3001 and 1.9 < max(x for x, _ in ciclo[2000:]) < 2.1
    explota = trayectoria(lambda x, y: (x * x, 0.0), 1.0, 0.0, (0.0, 1e300, -1.0, 1.0), 0.01, 500)
    assert all(math.isfinite(x) for x, _ in explota)

    # Etapa 4: las separatrices de una silla
    caja = (-0.5, 3.5, -0.5, 2.5)
    silla = [e for e in equilibrios(competencia, caja) if e.tipo == "silla"][0]
    ramas = separatrices(competencia, silla, caja)
    assert sorted(tipo for tipo, _ in ramas) == ["estable"] * 2 + ["inestable"] * 2
    finales = sorted((round(p[-1][0], 2), round(p[-1][1], 2))
                     for tipo, p in ramas if tipo == "inestable")
    assert finales == [(0.0, 2.0), (3.0, 0.0)]
    hacia_origen = [p for tipo, p in ramas if tipo == "estable" and math.hypot(*p[-1]) < 1e-3]
    assert len(hacia_origen) == 1
    try:
        separatrices(competencia, equilibrios(competencia, caja)[0], caja)
        assert False, "un nodo no tiene separatrices"
    except ValueError:
        pass

    # Etapa 5: el SVG
    semillas = [(0.2, 0.1), (3.0, 2.0), (0.5, 2.3), (3.3, 0.3), (2.0, 2.4)]
    svg = retrato(competencia, caja, semillas, ancho=480, alto=360)
    assert "nan" not in svg.lower() and "inf" not in svg.lower()
    raiz = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"
    assert raiz.tag == ns + "svg" and raiz.get("viewBox") == "0 0 480 360"
    lineas = raiz.findall(f".//{ns}polyline")
    clases = [p.get("class") for p in lineas]
    assert clases.count("trayectoria") == len(semillas)
    assert clases.count("separatriz estable") == 2 and clases.count("separatriz inestable") == 2
    for p in lineas:
        pares = [tuple(map(float, xy.split(","))) for xy in p.get("points").split()]
        assert len(pares) >= 2 and all(0 <= x <= 480 and 0 <= y <= 360 for x, y in pares)
    puntos = raiz.findall(f".//{ns}circle")
    assert sorted(c.get("data-tipo") for c in puntos) == sorted(t for _, t in esperados)
    assert len(raiz.findall(f".//{ns}line")) > 100
    assert len(svg) < 60_000, len(svg)
    return "todas las pruebas superadas"
```

## Etapa 1: el jacobiano y la clasificación

`jacobiano` aproxima cada columna con una diferencia centrada: la primera, (**f**(x + hx, y) − **f**(x − hx, y))/(2·hx); la segunda, igual moviendo y. El error de truncamiento es del orden de h², y el de redondeo, del orden de ε·|**f**|/h, con ε ≈ 2,2·10⁻¹⁶ (capítulo 8 de *Cálculo*): con h = 10⁻⁵·(1 + |x|) los dos quedan por debajo de 10⁻⁹ en los sistemas de las pruebas. Que h crezca con |x| importa: con un paso fijo de 10⁻⁵, en x = 10⁶ el desplazamiento se perdería en el redondeo de x.

`clasificar` es el plano traza-determinante del capítulo 10 con una diferencia: aquí los números salen de diferencias finitas y nunca son exactos, así que «cero» significa «cero dentro de la tolerancia». El orden de las preguntas importa. Primero el determinante: si es casi cero, un autovalor es casi cero y no hay nada que clasificar. Después su signo: negativo es una silla, sea cual sea la traza. Solo entonces la traza: casi cero con determinante positivo es un centro del linealizado, que en el sistema no lineal puede ser un centro, un foco lento o algo peor (el foco oculto del capítulo 11). Al final, el discriminante traza² − 4·det separa focos de nodos, y el signo de la traza, estable de inestable.

<details class="ej" markdown="1">
<summary>Pista: ¿tolerancia absoluta o relativa?</summary>

Una tolerancia absoluta de 10⁻⁷ trataría igual una matriz con entradas de 10⁶ que una con entradas de 10⁻³, y las dos se equivocarían: en la primera, el ruido de las diferencias finitas pasa de 10⁻⁷; en la segunda, una traza de verdad de 10⁻⁸ sería «cero». Escala la tolerancia con el tamaño de la matriz: la traza tiene las unidades de las entradas, así que compárala con tol·escala; el determinante es un producto de dos entradas, así que compáralo con tol·escala². Con escala = max(1, |a|, |b|, |c|, |d|), el 1 evita que una matriz diminuta haga la tolerancia diminuta también.
</details>

<details class="ej" markdown="1">
<summary>Pista: el nodo degenerado</summary>

La prueba con [[−1, 1], [0, −1]] tiene traza² = 4·det exactamente: autovalor doble con un solo autovector, el nodo de Jordan del capítulo 10. Las trayectorias no giran, así que es un nodo; usa `traza**2 < 4 * det` (estricto) para los focos y el caso frontera cae del lado del nodo. En coma flotante, el discriminante de un jacobiano numérico casi nunca es exactamente cero, y un nodo degenerado puede salir «foco» por 10⁻¹². Para un retrato da igual: un foco tan lento que no llega a dar una vuelta se dibuja como un nodo.
</details>

## Etapa 2: Newton y los equilibrios

`newton` es el del capítulo 11: en cada paso, resuelve J·Δ = **f** con la fórmula de Cramer de 2 × 2 y resta Δ. Para cuando el paso es despreciable frente al tamaño del punto, y lanza `NoConverge` si el jacobiano es singular, si **f** da un infinito o un NaN, o si se acaban las iteraciones.

`equilibrios` lanza Newton desde el centro de cada celda de una rejilla de n × n sobre la caja. Cada semilla converge (o no) al equilibrio de su cuenca de Newton, que no tiene nada que ver con las cuencas de atracción del sistema: es la geometría del método, y puede ser fractal. Por eso hacen falta muchas semillas. Al final, se descartan los que caen fuera de la caja y los repetidos, y se clasifica cada uno con su jacobiano.

<details class="ej" markdown="1">
<summary>Pista: ¿cuándo son el mismo equilibrio?</summary>

Newton, desde semillas distintas, llega al mismo equilibrio con diferencias en las últimas cifras: el (3, 0) de la competencia sale como (3,0, −2,9·10⁻²⁷) desde una semilla, como (3,0, −1,2·10⁻²⁵) desde otra y como (3,0, 0,0) exacto desde una tercera. Compara la distancia con una fracción pequeña del tamaño de la caja (10⁻⁶·tamaño, por ejemplo), no con cero. Y no redondees las coordenadas para compararlas: dos números a ambos lados de un límite de redondeo (0,4999… y 0,5000…) darían dos equilibrios.
</details>

<details class="ej" markdown="1">
<summary>Pista: el sistema sin equilibrios</summary>

La última prueba de la etapa usa x′ = 1, y′ = x, que no tiene ningún equilibrio. Su jacobiano, [[0, 0], [1, 0]], es singular en todas partes: Newton tiene que darse cuenta en la primera iteración y lanzar `NoConverge`, y `equilibrios` tiene que atraparla y seguir con la siguiente semilla. Si en vez de comprobar `det == 0` dejas que salte un `ZeroDivisionError`, la función entera se cae con el primer sistema raro que le des.
</details>

## Etapa 3: trayectorias que saben cuándo parar

`trayectoria` es el bucle de RK4 del capítulo 5 con tres condiciones de parada. Si la trayectoria **sale de la caja**, se para sin añadir el punto de fuera: no se va a dibujar, y el SVG tiene que quedarse dentro de su `viewBox`. Si **llega a un equilibrio**, la velocidad |**f**| se hace pequeñísima y seguir es gastar pasos en dibujar el mismo píxel: para cuando |**f**| baje de 10⁻⁶·tamaño de la caja. Y si el paso da un **infinito o un NaN**, para también: con x′ = x², la solución desde x = 1 explota en t = 1 (capítulo 2), y RK4 acaba multiplicando infinitos.

Con h negativo, la misma función integra hacia el pasado. Es lo que permite trazar una trayectoria entera a partir de una semilla (pasado y futuro, pegados) y, en la etapa siguiente, las separatrices estables, que solo se pueden calcular yendo hacia atrás.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la condición de velocidad y no la de distancia al equilibrio?</summary>

Podrías parar cuando la trayectoria esté cerca de uno de los equilibrios de la etapa 2, pero entonces `trayectoria` dependería de `equilibrios`, y los centros no la harían parar nunca (una órbita de Lotka-Volterra no se acerca a su centro). La velocidad es local: no hay que saber dónde están los equilibrios, y en un ciclo límite como el de Van der Pol no se hace pequeña, así que la órbita sigue dando vueltas hasta agotar los pasos, que es lo que quieres. La prueba de Van der Pol lo comprueba: 3000 pasos, 3001 puntos y una amplitud de 2 (capítulo 12).
</details>

<details class="ej" markdown="1">
<summary>Pista: el orden de las comprobaciones dentro del bucle</summary>

Comprueba la velocidad **antes** de dar el paso (en el punto en el que estás) y la caja y los infinitos **después** (en el punto nuevo, antes de añadirlo). Si miras la caja antes de dar el paso, añadirás un punto de fuera; si miras la velocidad después, el punto de partida exacto de un equilibrio daría un paso inútil. Y fíjate en que la comparación de la caja tiene que fallar con NaN: `x0 <= x <= x1` es falso si x es NaN, así que con escribir `not (x0 <= x <= x1 ...)` el NaN también para. Aun así, compruébalo con `math.isfinite`: deja claro qué estás haciendo.
</details>

## Etapa 4: las separatrices de una silla

Por el teorema de la variedad estable (capítulo 11), de una silla salen dos curvas y entran otras dos, tangentes a los autovectores del jacobiano. Para la rama **inestable**, empieza un poco apartado de la silla en la dirección del autovector de autovalor positivo e integra hacia el futuro: el error de no estar exactamente sobre la variedad crece como e^(λ₁t), con λ₁ > 0, pero la componente que te aparta de ella se apaga como e^(λ₂t), con λ₂ < 0, así que la trayectoria se pega a la rama. Para la rama **estable**, al revés: empieza en la dirección del autovector de autovalor negativo e integra hacia el pasado, donde los papeles se cambian. Cada dirección se recorre en los dos sentidos (±), y salen cuatro ramas.

Los autovalores de una matriz 2 × 2 salen de traza y determinante: λ = (traza ± √(traza² − 4·det))/2, reales y de signo contrario si det < 0. Un autovector de λ es cualquier vector no nulo del núcleo de J − λI: (b, λ − a) si b ≠ 0, o (λ − d, c) en otro caso.

<details class="ej" markdown="1">
<summary>Pista: ¿cuánto me aparto de la silla?</summary>

Si te apartas mucho, la curva empieza fuera de la variedad y el error se nota en el dibujo; si te apartas poco, tarda mucho en despegar (cada factor 10 menos cuesta ln 10/λ₁ de tiempo más) y, por debajo de unos 10⁻⁸, el redondeo de RK4 empieza a ser comparable al desplazamiento. 10⁻⁴ veces el tamaño de la caja va bien. Y elige la fórmula del autovector con el elemento mayor de b o c: con b = 10⁻¹⁷, (b, λ − a) es casi vertical por puro ruido. Las pruebas comprueban que las ramas inestables de la competencia acaban en (3, 0) y (0, 2), y que una de las estables viene del origen.
</details>

## Etapa 5: el SVG

Un SVG es XML: una etiqueta `<svg>` con su `viewBox="0 0 ancho alto"` (el sistema de coordenadas del dibujo, con y hacia **abajo**) y dentro, elementos. Te bastan cuatro:

- `<line x1=… y1=… x2=… y2=…/>` para cada flecha del campo de direcciones: un segmento corto y de longitud fija en la dirección de **f**, centrado en un punto de una rejilla. La longitud fija es deliberada: si fuera proporcional a |**f**|, cerca de los equilibrios no se vería nada y lejos se saldrían de la caja. La punta de flecha la pone un `<marker>` definido una vez en `<defs>` y aplicado a todo el grupo con `marker-end`.
- `<polyline points="x1,y1 x2,y2 …"/>` para cada trayectoria y cada separatriz, con `fill="none"` para que no se rellene.
- `<circle cx=… cy=… r=…>` para cada equilibrio, con su tipo en un atributo `data-tipo` y en un `<title>` (el navegador lo enseña al pasar el ratón).
- `<g>` para agrupar elementos que comparten color (`stroke`) y clase.

El paso de unidades del problema a píxeles es una función afín: px = (x − xmin)/(xmax − xmin)·ancho y py = (ymax − y)/(ymax − ymin)·alto. La resta está al revés en y porque en SVG crece hacia abajo.

<details class="ej" markdown="1">
<summary>Pista: el tamaño del archivo</summary>

Cada trayectoria puede tener 6000 puntos (3000 hacia atrás y 3000 hacia delante), casi todos amontonados junto a los equilibrios, donde se avanza despacio. Escribirlos todos da un SVG de casi 200 KB con decenas de puntos en el mismo píxel. Antes de escribir una polilínea, quédate solo con los puntos que estén a más de un píxel del último que guardaste (y siempre con el último de todos). La prueba exige menos de 60 KB; la solución ocupa unos 32. Escribe las coordenadas con un decimal: una décima de píxel es más resolución de la que ningún ojo distingue.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué las pruebas buscan `nan` e `inf` en el texto</summary>

Si un NaN se cuela en las coordenadas, `f"{x:.1f}"` escribe `nan`, el SVG sigue siendo XML válido y el navegador descarta en silencio la polilínea entera, o la dibuja hasta ese punto. Es el tipo de fallo que no se ve en las pruebas que miran solo la estructura, por eso hay una que busca el texto. Si tu `trayectoria` de la etapa 3 para bien con los infinitos, nunca llegarán aquí; si te falla, mira primero el campo de direcciones: en un punto donde |**f**| sea 0 o infinito, normalizar el vector da NaN, y ese punto hay que saltárselo.
</details>

## Para ir más allá

- **Semillas automáticas.** Elegir semillas a mano es la parte más artesanal. Prueba a sembrar una rejilla gruesa y descartar las trayectorias que pasan a menos de unos píxeles de otra ya dibujada, como hacen los algoritmos de líneas de corriente de Jobard y Lefer (1997).
- **Ciclos límite.** Busca órbitas periódicas con la sección de Poincaré del capítulo 12: corta la trayectoria con una semirrecta, encuentra el punto fijo de la aplicación con la secante y dibuja el ciclo en otro color, con su multiplicador en el `<title>`.
- **Paso adaptativo.** Con paso fijo, h = 0,01 es demasiado pequeño para la competencia y demasiado grande para Van der Pol con μ = 1000 (capítulo 16). Cambia RK4 por el Dormand-Prince del capítulo 15 y compara el número de evaluaciones de **f** por retrato.
- **Nulclinas.** Las curvas donde x′ = 0 o y′ = 0 cruzan en los equilibrios y dividen el plano en regiones donde el campo apunta en un cuadrante fijo. Dibújalas con marching squares sobre una rejilla de los signos de f₁ y f₂.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa (ábrela solo al terminar)</summary>

```python
import math
from typing import Callable, NamedTuple

Sistema = Callable[[float, float], tuple[float, float]]
Caja = tuple[float, float, float, float]          # xmin, xmax, ymin, ymax
Punto = tuple[float, float]
Matriz = tuple[tuple[float, float], tuple[float, float]]


class NoConverge(ArithmeticError):
    """Newton no ha llegado a un equilibrio."""


class Equilibrio(NamedTuple):
    x: float
    y: float
    tipo: str


def jacobiano(f: Sistema, x: float, y: float) -> Matriz:
    hx, hy = 1e-5 * (1 + abs(x)), 1e-5 * (1 + abs(y))
    (a1, c1), (a0, c0) = f(x + hx, y), f(x - hx, y)
    (b1, d1), (b0, d0) = f(x, y + hy), f(x, y - hy)
    return (((a1 - a0) / (2 * hx), (b1 - b0) / (2 * hy)),
            ((c1 - c0) / (2 * hx), (d1 - d0) / (2 * hy)))


def clasificar(j: Matriz, tol: float = 1e-7) -> str:
    (a, b), (c, d) = j
    escala = max(1.0, abs(a), abs(b), abs(c), abs(d))
    traza, det = a + d, a * d - b * c
    if abs(det) <= tol * escala**2:
        return "no hiperbólico"
    if det < 0:
        return "silla"
    if abs(traza) <= tol * escala:
        return "no hiperbólico"
    forma = "foco" if traza**2 < 4 * det else "nodo"
    return forma + (" estable" if traza < 0 else " inestable")


def newton(f: Sistema, x: float, y: float, tol: float = 1e-12, max_iter: int = 50) -> Punto:
    for _ in range(max_iter):
        u, v = f(x, y)
        if not (math.isfinite(u) and math.isfinite(v)):
            break
        (a, b), (c, d) = jacobiano(f, x, y)
        det = a * d - b * c
        if det == 0:
            break
        dx, dy = (d * u - b * v) / det, (a * v - c * u) / det
        x, y = x - dx, y - dy
        if abs(dx) + abs(dy) <= tol * (1 + abs(x) + abs(y)):
            return x, y
    raise NoConverge(f"Newton no converge cerca de ({x}, {y})")


def equilibrios(f: Sistema, caja: Caja, n: int = 9) -> list[Equilibrio]:
    x0, x1, y0, y1 = caja
    tam = max(x1 - x0, y1 - y0)
    hallados: list[Equilibrio] = []
    for i in range(n):
        for k in range(n):
            try:
                x, y = newton(f, x0 + (i + 0.5) * (x1 - x0) / n, y0 + (k + 0.5) * (y1 - y0) / n)
            except NoConverge:
                continue
            dentro = x0 <= x <= x1 and y0 <= y <= y1
            nuevo = all(math.hypot(x - e.x, y - e.y) > 1e-6 * tam for e in hallados)
            if dentro and nuevo:
                hallados.append(Equilibrio(x, y, clasificar(jacobiano(f, x, y))))
    return sorted(hallados)


def paso_rk4(f: Sistema, x: float, y: float, h: float) -> Punto:
    k1 = f(x, y)
    k2 = f(x + h / 2 * k1[0], y + h / 2 * k1[1])
    k3 = f(x + h / 2 * k2[0], y + h / 2 * k2[1])
    k4 = f(x + h * k3[0], y + h * k3[1])
    return (x + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
            y + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]))


def trayectoria(f: Sistema, x: float, y: float, caja: Caja,
                h: float = 0.01, pasos: int = 3000) -> list[Punto]:
    x0, x1, y0, y1 = caja
    quieto = 1e-6 * max(x1 - x0, y1 - y0)
    puntos = [(x, y)]
    for _ in range(pasos):
        if math.hypot(*f(x, y)) < quieto:
            break                                   # ha llegado a un equilibrio
        x, y = paso_rk4(f, x, y, h)
        if not (math.isfinite(x) and math.isfinite(y)):
            break
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            break
        puntos.append((x, y))
    return puntos


def separatrices(f: Sistema, eq: Equilibrio, caja: Caja,
                 h: float = 0.01, pasos: int = 3000) -> list[tuple[str, list[Punto]]]:
    (a, b), (c, d) = jacobiano(f, eq.x, eq.y)
    traza, det = a + d, a * d - b * c
    if det >= 0:
        raise ValueError(f"({eq.x}, {eq.y}) no es una silla")
    raiz = math.sqrt(traza**2 - 4 * det)
    tam = max(caja[1] - caja[0], caja[3] - caja[2])
    ramas = []
    for lam in ((traza - raiz) / 2, (traza + raiz) / 2):
        vx, vy = (b, lam - a) if abs(b) >= abs(c) else (lam - d, c)
        norma = math.hypot(vx, vy)
        tipo, sentido = ("estable", -h) if lam < 0 else ("inestable", h)
        for signo in (1, -1):
            e = signo * 1e-4 * tam / norma
            ramas.append((tipo, trayectoria(f, eq.x + e * vx, eq.y + e * vy,
                                            caja, sentido, pasos)))
    return ramas


PUNTA = ('<defs><marker id="punta" viewBox="0 0 6 6" refX="6" refY="3" markerWidth="5" '
         'markerHeight="5" orient="auto"><path d="M0,0 L6,3 L0,6 z" fill="#bbb"/></marker></defs>')


def a_pixeles(caja: Caja, ancho: int, alto: int) -> Callable[[float, float], Punto]:
    x0, x1, y0, y1 = caja

    def px(x: float, y: float) -> Punto:
        return ((x - x0) / (x1 - x0) * ancho, (y1 - y) / (y1 - y0) * alto)
    return px


def polilinea(px: Callable[[float, float], Punto], puntos: list[Punto], clase: str) -> str:
    pixeles = [px(x, y) for x, y in puntos]
    elegidos = [pixeles[0]]
    for i, p in enumerate(pixeles[1:], start=1):
        if math.dist(p, elegidos[-1]) >= 1.0 or i == len(pixeles) - 1:
            elegidos.append(p)
    pares = " ".join(f"{x:.1f},{y:.1f}" for x, y in elegidos)
    return f'<polyline class="{clase}" points="{pares}"/>'


def campo(f: Sistema, caja: Caja, px: Callable[[float, float], Punto], n: int = 16) -> list[str]:
    x0, x1, y0, y1 = caja
    largo = 0.3 * min(x1 - x0, y1 - y0) / n         # media flecha
    flechas = []
    for i in range(n):
        for k in range(n):
            x, y = x0 + (i + 0.5) * (x1 - x0) / n, y0 + (k + 0.5) * (y1 - y0) / n
            u, v = f(x, y)
            r = math.hypot(u, v)
            if r == 0 or not math.isfinite(r):
                continue
            ax, ay = px(x - largo * u / r, y - largo * v / r)
            bx, by = px(x + largo * u / r, y + largo * v / r)
            flechas.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}"/>')
    return flechas


def retrato(f: Sistema, caja: Caja, semillas: list[Punto], ancho: int = 480, alto: int = 360,
            h: float = 0.01, pasos: int = 3000) -> str:
    px = a_pixeles(caja, ancho, alto)
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}">', PUNTA,
              '<g class="campo" stroke="#bbb" marker-end="url(#punta)">', *campo(f, caja, px),
              '</g><g class="trayectorias" fill="none" stroke="#2b5b84">']
    for x, y in semillas:
        atras = trayectoria(f, x, y, caja, -h, pasos)
        delante = trayectoria(f, x, y, caja, h, pasos)
        partes.append(polilinea(px, atras[::-1] + delante[1:], "trayectoria"))
    partes.append('</g><g class="separatrices" fill="none" stroke="#c0392b">')
    eqs = equilibrios(f, caja)
    for eq in eqs:
        if eq.tipo == "silla":
            for tipo, puntos in separatrices(f, eq, caja, h, pasos):
                partes.append(polilinea(px, puntos, "separatriz " + tipo))
    partes.append('</g><g class="equilibrios">')
    for eq in eqs:
        cx, cy = px(eq.x, eq.y)
        partes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" data-tipo="{eq.tipo}">'
                      f"<title>({eq.x:.3f}, {eq.y:.3f}) {eq.tipo}</title></circle>")
    partes.append("</g></svg>")
    return "\n".join(partes)


print(comprobar(jacobiano, clasificar, equilibrios, trayectoria, separatrices, retrato))  # => todas las pruebas superadas
```
</details>

Detalles que merece la pena mirar:

- **Tres tolerancias distintas, cada una con su escala.** `clasificar` compara la traza con tol·escala y el determinante con tol·escala²; `equilibrios` da por iguales dos puntos a menos de 10⁻⁶ veces la caja; `trayectoria` para con una velocidad de 10⁻⁶ veces la caja por unidad de tiempo. Ninguna es un cero absoluto, y todas se miden con algo del problema. Es la lección de las fronteras en coma flotante del capítulo 10 llevada a todo un programa.
- **Las cuencas de Newton no son las del sistema.** Desde una rejilla de 9 × 9 semillas, Newton encuentra los cuatro equilibrios de la competencia, pero el reparto de semillas entre ellos no tiene nada que ver con quién gana la competencia: es la geometría del método. Por eso `equilibrios` no intenta adivinar a cuál llegará cada semilla, sino que las prueba todas y se queda con lo distinto.
- **Las separatrices estables, hacia el pasado.** Integrar hacia el futuro desde cerca de una silla aleja de la rama estable, porque el error crece con el autovalor positivo; hacia el pasado, la misma rama se vuelve atractora. Es el mismo truco que usó el capítulo 11 para la región de atracción del generador.
- **Parar es tan importante como integrar.** Las tres condiciones de parada de `trayectoria` son las que hacen que el retrato salga siempre: sin la de la caja, el SVG se saldría del `viewBox`; sin la de la velocidad, se gastarían miles de pasos junto a cada nodo; sin la de los infinitos, un solo sistema que explota llenaría el SVG de `nan`. Las pruebas tienen un caso para cada una.
- **El SVG es texto.** Unas 150 líneas de Python, sin ninguna biblioteca gráfica, dan un archivo que cualquier navegador abre y que se puede comprobar con un analizador de XML. Las figuras de este libro se generan igual, con una biblioteca propia que escribe SVG a mano (y por eso cambian de color con el modo oscuro de la web); la diferencia es solo de pulido.
- **Lo que no detecta.** La herramienta no sabe nada de ciclos límite, centros no lineales ni equilibrios no aislados (una recta entera de equilibrios, como x′ = 0, y′ = x, confunde a Newton porque el jacobiano es singular en todos ellos). Un `"no hiperbólico"` en la salida es la forma honesta de decir «aquí el jacobiano no basta»: en Lotka-Volterra, la cantidad conservada del capítulo 13 es la que demuestra que (20, 10) es un centro.
