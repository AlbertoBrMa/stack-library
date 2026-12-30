# Proyecto: un integrador adaptativo

La regla de Simpson del capítulo 13 reparte sus puntos por igual. Es un derroche cuando la función es tranquila en casi todo el intervalo y difícil en un rincón. Mira √x en [0, 1]: es suave en todas partes salvo cerca de 0, donde su derivada se va al infinito, y eso basta para que Simpson pierda su orden h⁴. Con 100.000 tramos iguales, el error sigue siendo de 2,6·10⁻⁹. Un integrador **adaptativo** mide el error tramo a tramo y pone los puntos donde hacen falta: con menos de mil evaluaciones llega a 10⁻¹³, y más de la mitad caen en el primer 1 % del intervalo. Así funcionan las funciones de integración de las bibliotecas numéricas (la `quad` de SciPy, la `integral` de MATLAB), y vas a escribir una.

Vas a programar dos integradores. El primero es **Simpson adaptativo**: compara Simpson en un tramo con Simpson en sus dos mitades, y si no se parecen lo bastante, divide. El segundo es el diseño de QUADPACK, la biblioteca de Fortran que hay detrás de `scipy.integrate.quad`: la regla de **Gauss-Kronrod** de 15 puntos, que da a la vez un valor y una estimación de su error, y una estrategia **global** que siempre divide el tramo con más error, guardado en un montículo (capítulo 15 de *Estructuras de datos y algoritmos*). Al final, con el cambio de variable del capítulo 15, el segundo integrará también hasta el infinito y funciones que explotan en un extremo, y lo contrastarás con primitivas exactas, con √π y con `math.erf`. Repasa antes los capítulos 13 (Simpson, Gauss y la extrapolación de Richardson) y 15 (integrales impropias en el ordenador).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `heapq`, `typing`).

## Qué vas a construir

Tres funciones públicas, un tipo para el resultado y una excepción:

```py
r = simpson_adaptativo(math.sqrt, 0, 1, tol=1e-10)
print(r.valor, r.error, r.evaluaciones)    # 0.6666666666666387 3.58...e-11 985
r = integrar(lambda x: math.exp(-x * x), -math.inf, math.inf)
print(r.valor - math.sqrt(math.pi))        # 4.4e-16
valor, error = gauss_kronrod(math.exp, 0, 1)   # una sola regla de 15 puntos
integrar(lambda x: 1 / x, 0, 1)            # NoConverge: la integral diverge
```

- `Integral`: una `NamedTuple` con `valor`, `error` (la estimación del error que hace el propio integrador) y `evaluaciones` (cuántas veces ha llamado a f).
- `NoConverge`: excepción que hereda de `ArithmeticError`. Se lanza cuando el integrador agota su presupuesto sin llegar a la tolerancia.
- `simpson_adaptativo(f, a, b, tol=1e-10, profundidad=50) -> Integral`: Simpson adaptativo recursivo con la corrección de Richardson. Nunca evalúa f dos veces en el mismo punto. Lanza `NoConverge` si necesita dividir más de `profundidad` veces seguidas, y `ValueError` si `tol` no es positiva.
- `gauss_kronrod(f, a, b) -> tuple[float, float]`: la regla de Gauss-Kronrod de 15 puntos en [a, b]: el valor y la diferencia con la de Gauss de 7 puntos, que es la estimación del error. Evalúa f exactamente 15 veces y nunca en los extremos.
- `integrar(f, a, b, tol=1e-10, max_tramos=1000) -> Integral`: integrador global con Gauss-Kronrod y un montículo. Admite `a > b` (cambia el signo), límites infinitos (`math.inf`, `-math.inf`) y funciones que explotan en un extremo. Lanza `NoConverge` si llega a `max_tramos` tramos o si un tramo se hace tan estrecho que ya no se puede dividir, y `ValueError` si `tol` no es positiva o el intervalo no tiene sentido (de ∞ a ∞).

La tolerancia es **absoluta**: el integrador para cuando la suma de los errores estimados de todos los tramos es menor que `tol`.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(simpson_adaptativo, gauss_kronrod, integrar)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella. La función `contar` envuelve a f para saber cuántas veces y en qué puntos la llamas.

```python
import math


def comprobar(simpson_adaptativo, gauss_kronrod, integrar):
    def contar(f):
        def g(x):
            g.puntos.append(x)
            return f(x)
        g.puntos = []
        return g

    def falla(excepcion, funcion, *args, **opciones):
        try:
            funcion(*args, **opciones)
        except excepcion:
            return True
        return False

    escalon = lambda x: 0.0 if x < 1 / 3 else 1.0
    pico = lambda x: 1 / (1e-4 + (x - 0.3) ** 2)
    area_pico = 100 * (math.atan(70) + math.atan(30))
    casos = ((math.exp, 0, 1, math.e - 1), (math.sin, 0, math.pi, 2.0),
             (pico, 0, 1, area_pico), (math.sqrt, 0, 1, 2 / 3))

    # Etapa 1: Simpson en un tramo y su estimación del error
    cubica = contar(lambda x: x ** 3 - 2 * x + 1)
    r = simpson_adaptativo(cubica, 0, 2)
    assert abs(r.valor - 2) < 1e-14 and r.error < 1e-14
    assert r.evaluaciones == len(cubica.puntos) == 5

    # Etapa 2: la recursión adaptativa
    for f, a, b, exacta in casos:
        g = contar(f)
        r = simpson_adaptativo(g, a, b, tol=1e-10)
        assert abs(r.valor - exacta) < 1e-10 and r.error <= 1e-10, f"falla con {f}"
        assert r.evaluaciones == len(g.puntos) == len(set(g.puntos)), "evaluaciones repetidas"
    raiz = contar(math.sqrt)
    assert simpson_adaptativo(raiz, 0, 1).evaluaciones < 1000
    assert sum(x <= 0.01 for x in raiz.puntos) > len(raiz.puntos) / 2
    assert falla(ArithmeticError, simpson_adaptativo, escalon, 0, 1)
    assert falla(ValueError, simpson_adaptativo, math.exp, 0, 1, tol=0)

    # Etapa 3: Gauss-Kronrod de 15 puntos
    g = contar(lambda x: x ** 22)
    valor, error = gauss_kronrod(g, 0, 1)
    assert abs(valor - 1 / 23) < 1e-15 and len(g.puntos) == 15
    assert all(0 < x < 1 for x in g.puntos)
    assert gauss_kronrod(lambda x: x ** 13, 0, 1)[1] < 1e-15
    assert gauss_kronrod(lambda x: x ** 14, 0, 1)[1] > 1e-10
    assert abs(gauss_kronrod(math.exp, 0, 1)[0] - (math.e - 1)) < 1e-15

    # Etapa 4: el integrador global
    for f, a, b, exacta in casos:
        g = contar(f)
        r = integrar(g, a, b)
        assert abs(r.valor - exacta) < 1e-10 and r.error <= 1e-10, f"falla con {f}"
        assert r.evaluaciones == len(g.puntos)
    assert integrar(pico, 0, 1).evaluaciones * 5 < simpson_adaptativo(pico, 0, 1).evaluaciones
    assert abs(integrar(escalon, 0, 1).valor - 2 / 3) < 1e-10
    assert abs(integrar(math.exp, 1, 0).valor + (math.e - 1)) < 1e-14
    assert falla(ArithmeticError, integrar, math.sin, 0, 1000, max_tramos=10)
    assert falla(ArithmeticError, integrar, lambda x: 1 / x, 0, 1)
    assert falla(ValueError, integrar, math.exp, 0, 1, tol=-1)

    # Etapa 5: infinitos y singularidades
    gauss = lambda x: math.exp(-x * x)
    assert abs(integrar(gauss, -math.inf, math.inf).valor - math.sqrt(math.pi)) < 1e-12
    for x in (0.5, 1.0, 2.0):
        assert abs(2 / math.sqrt(math.pi) * integrar(gauss, 0, x).valor - math.erf(x)) < 1e-12
    assert abs(integrar(lambda t: math.exp(-t), 0, math.inf).valor - 1) < 1e-12
    assert abs(integrar(lambda x: 1 / (1 + x * x), -math.inf, 0).valor - math.pi / 2) < 1e-12
    assert abs(integrar(lambda x: 1 / math.sqrt(x), 0, 1).valor - 2) < 1e-9
    assert abs(integrar(math.log, 0, 1).valor + 1) < 1e-9
    assert falla(ArithmeticError, integrar, lambda x: 1 / x, 1, math.inf)
    assert falla(ValueError, integrar, gauss, math.inf, math.inf)
    return "todas las pruebas superadas"
```

Algunas pruebas merecen una explicación. La cúbica de la etapa 1 tiene integral 2 entre 0 y 2, y Simpson es exacta con cúbicas, así que el integrador tiene que aceptarla a la primera: 5 evaluaciones (los extremos, el centro y los centros de las dos mitades). En la etapa 2, `len(set(g.puntos))` comprueba que no repites evaluaciones, y la de √x, que el integrador amontona los puntos cerca de 0, donde está la dificultad. El escalón con el salto en 1/3 (que nunca cae en un punto de división, porque 1/3 no es una fracción de denominador potencia de 2) tiene que hacer fallar a Simpson adaptativo y no al integrador global: la etapa 4 explica por qué. En la etapa 3, Gauss-Kronrod de 15 puntos es exacta hasta grado 22, y su Gauss de 7 puntos, hasta grado 13: con x¹³ la estimación del error es cero, con x¹⁴ ya no.

## Etapa 1: Simpson y su estimación del error

Simpson en un tramo [a, b] con centro m es S₁ = (b − a)/6·(f(a) + 4f(m) + f(b)). Si aplicas Simpson a cada mitad y sumas, tienes S₂, con tramos de la mitad de anchura. El error de Simpson es proporcional a h⁵ en cada tramo (capítulo 13), así que en las dos mitades juntas es unas 2⁴ = 16 veces menor que en el tramo entero:

I − S₁ ≈ 16·(I − S₂)

Despejando I de esa relación sale I ≈ S₂ + (S₂ − S₁)/15, que es la **extrapolación de Richardson** del capítulo 13. Y sale gratis una estimación del error de S₂: |I − S₂| ≈ |S₂ − S₁|/15. Si es menor que la tolerancia, el tramo está terminado.

El integrador de esta etapa hace solo eso: calcula S₁ y S₂ en [a, b], y si el error estimado es pequeño, devuelve S₂ + (S₂ − S₁)/15 con su estimación de error y el número de evaluaciones. Si no lo es, de momento no hagas nada más: lo resuelve la etapa 2.

<details class="ej" markdown="1">
<summary>Pista: ¿qué devuelvo como error, el de S₂ o el del valor corregido?</summary>

El valor corregido es mucho mejor que S₂, normalmente varios órdenes de magnitud, pero no tienes forma de medir cuánto: la extrapolación supone que la función se comporta como un polinomio de grado 4 en el tramo, y es justo esa suposición la que falla donde la función es difícil. Lo honesto es devolver |S₂ − S₁|/15, que estima el error de S₂ y, por tanto, acota por arriba (con prudencia) el del valor corregido. Por eso, en las pruebas, el error real de √x es mil veces menor que el estimado. Los integradores serios pecan siempre de pesimistas: un error estimado demasiado pequeño es un fallo; uno demasiado grande, solo un gasto.
</details>

## Etapa 2: dividir donde hace falta

Si el tramo no cumple, divídelo en sus dos mitades y aplica lo mismo a cada una, con **la mitad de tolerancia** para cada mitad: así, si las dos cumplen, la suma de sus errores cumple la tolerancia del tramo entero. Es una recursión (capítulo 4 de *Estructuras de datos y algoritmos*): el valor de un tramo es su valor corregido si cumple, o la suma de los de sus mitades si no.

Dos detalles separan una versión de juguete de una buena. El primero, **reaprovechar evaluaciones**: los cinco puntos que usaste para S₁ y S₂ en un tramo (a, los dos cuartos, m, b) son los extremos y centros de sus dos mitades. Pásalos a la llamada recursiva y cada tramo nuevo solo necesitará evaluar f en dos puntos. El segundo, **parar**: si la función no se deja (un salto, una singularidad), la recursión podría bajar sin fin. Cuenta los niveles y lanza `NoConverge` al pasar de `profundidad`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo cuento las evaluaciones desde dentro de la recursión?</summary>

La función recursiva necesita modificar un contador que vive fuera de ella. Hay varias formas: una lista de un elemento (`contador = [3]` y `contador[0] += 2`), un `nonlocal`, o devolver el número de evaluaciones junto con el valor y el error y sumarlo al volver. Las tres valen; la tercera evita el estado compartido. Empieza en 3 (los extremos y el centro del tramo inicial) y suma 2 por cada tramo que visites.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué falla con un escalón?</summary>

Mira qué pasa en el tramo que contiene el salto. Si el salto mide J y el tramo mide h, S₁ y S₂ ven el salto en sitios distintos y se diferencian en algo proporcional a J·h. La tolerancia de ese tramo también es proporcional a h, porque se ha dividido entre dos en cada nivel, igual que la anchura. Las dos bajan a la vez, el cociente no mejora nunca y la recursión llega al límite de profundidad. Lo que falla no es Simpson, sino la regla de repartir la tolerancia a partes iguales entre las mitades: supone que el error baja mucho más deprisa que la anchura, como h⁵, y con un salto baja como h. El integrador global de la etapa 4 no tiene ese problema, porque no reparte la tolerancia: mira el error total.
</details>

Mide ahora cuánto ganas. Con la función de la introducción:

```py
r = simpson_adaptativo(math.sqrt, 0, 1)    # 985 evaluaciones, error real 3e-14
simpson(math.sqrt, 0, 1, 100_000)          # 100.001 evaluaciones, error 2,6e-9
```

## Etapa 3: la regla de Gauss-Kronrod

La cuadratura de Gauss del capítulo 13 elige los nodos y los pesos para ser exacta con el mayor grado posible: con 7 puntos, hasta grado 13. Su punto débil es que no dice nada de su error. Podrías comparar la Gauss de 7 puntos con la de 8, pero sus nodos son distintos y tendrías que evaluar f en 15 puntos para obtener una estimación peor que la de 15 puntos. A mediados de los años sesenta, el matemático soviético Aleksandr Kronrod resolvió el problema de otra forma: tomar los 7 nodos de Gauss y **añadirles** 8 nodos nuevos, elegidos para que la regla de 15 puntos resultante sea exacta hasta grado 22. Con 15 evaluaciones tienes dos reglas, una muy buena (Kronrod, K₁₅) y otra buena (Gauss, G₇), y su diferencia |K₁₅ − G₇| estima el error.

Los nodos y pesos en [−1, 1] no se pueden deducir aquí con una cuenta corta (salen de resolver un sistema de polinomios); los publica QUADPACK con 33 cifras, y se copian. Por simetría, solo hace falta la mitad:

```py
XK = (0.991455371120812639206854697526329, 0.949107912342758524526189684047851,
      0.864864423359769072789712788640926, 0.741531185599394439863864773280788,
      0.586087235467691130294144845693013, 0.405845151377397166906606412076961,
      0.207784955007898467600689403773245, 0.0)
WK = (0.022935322010529224963732008058970, 0.063092092629978553290700663189204,
      0.104790010322250183839876322541518, 0.140653259715525918745189590510238,
      0.169004726639267902826583426598550, 0.190350578064785409913256402421014,
      0.204432940075298892414161999234649, 0.209482141084727828012999174891714)
WG = (0.129484966168869693270611432679082, 0.279705391489276667901467771423780,
      0.381830050505118944950369775488975, 0.417959183673469387755102040816327)
```

`XK` son los nodos positivos de Kronrod, de fuera hacia dentro, y el último es el centro; los nodos de Gauss son los de posición impar (`XK[1]`, `XK[3]`, `XK[5]`) y el centro. `WK` son los pesos de Kronrod de cada nodo y `WG` los de Gauss para `XK[1]`, `XK[3]`, `XK[5]` y el centro. Cada nodo x ≠ 0 se usa dos veces, en +x y en −x, con el mismo peso.

![Gráfica de los pesos de la regla de Gauss-Kronrod de 15 puntos en el intervalo de −1 a 1. Quince líneas verticales amarillas, simétricas respecto al centro, marcan cada nodo de Kronrod con una altura igual a su peso: 0,209 en el centro, bajando hasta 0,023 en los nodos más exteriores, en ±0,991, cerca de los extremos pero sin tocarlos. Siete círculos azules, más altos, marcan los nodos de Gauss, que son uno de cada dos de los de Kronrod (el centro y ±0,406, ±0,742 y ±0,949), con sus pesos de 7 puntos: 0,418 en el centro, 0,382, 0,280 y 0,129. Los nodos se apiñan hacia los extremos.](figures/16-kronrod-nodes.svg "Kronrod añade ocho nodos a los siete de Gauss; con las mismas 15 evaluaciones salen dos reglas")

<details class="ej" markdown="1">
<summary>Pista: ¿cómo paso de [−1, 1] a [a, b]?</summary>

Con el cambio de variable lineal x = c + r·u, donde c = (a + b)/2 es el centro y r = (b − a)/2 el radio. Cuando u recorre [−1, 1], x recorre [a, b], y dx = r·du (capítulo 12): la integral es r·Σ wₖ·f(c + r·uₖ). Multiplica por r tanto el valor de Kronrod como el de Gauss antes de restarlos.

Compruébalo con lo que debe cumplir: los pesos de cada regla suman 2 (la longitud de [−1, 1], porque tienen que integrar bien la constante 1), y x²² en [0, 1] tiene que salir 1/23 casi en todas las cifras.
</details>

## Etapa 4: el integrador global

Simpson adaptativo decide **localmente**: cada tramo se juzga con su parte de tolerancia, sin mirar a los demás. La estrategia de QUADPACK es **global**: mantener una lista de todos los tramos con su valor y su error, y repetir «divide en dos el tramo con más error» hasta que la suma de errores baje de `tol`. Así no hay reparto fijo de tolerancia: un tramo difícil puede quedarse con un error relativamente grande mientras el total cumpla, que es lo que salva al escalón.

Para encontrar en cada paso el tramo con más error sin recorrer toda la lista, guárdalos en un **montículo** con `heapq`. Como `heapq` es de mínimos, guarda el error con el signo cambiado: `(-error, a, b, valor)`. Lleva el valor total y el error total como dos sumas que actualizas al sustituir un tramo por sus dos mitades (restas lo del viejo y sumas lo de los nuevos), en lugar de recalcularlas.

Comprueba que funciona con lo que vas a ver en las pruebas: el pico de la etapa 2 sale con 705 evaluaciones, frente a las más de 14.000 de Simpson adaptativo con la misma tolerancia. Parte de la diferencia es la regla (15 puntos que integran hasta grado 22 frente a 5 que integran hasta grado 3) y parte la estrategia.

![Gráfica de la función raíz de x más una campana estrecha centrada en x = 0,7, entre 0 y 1, en azul: sube en vertical desde el origen, se curva hacia la derecha y tiene un pico agudo en 0,7 que llega a 1,34. Debajo, dos filas de marcas verticales señalan dónde ha dividido el intervalo cada integrador con una tolerancia de 10⁻⁸. En la fila de Simpson adaptativo, amarilla, las marcas se amontonan junto a 0 y alrededor del pico, y en el resto hay pocas: 142 tramos y 569 evaluaciones. En la de Gauss-Kronrod global, azul, el patrón es el mismo con muchas menos marcas, apiñadas junto a 0 y repartidas alrededor del pico: 16 tramos y 465 evaluaciones.](figures/16-adaptive-intervals.svg "Los dos integradores ponen los tramos donde la función es difícil: junto a 0 y en el pico")

La figura muestra el reparto con otra función, que mezcla las dos dificultades (la raíz junto a 0 y un pico). Con tolerancias poco exigentes, Simpson adaptativo puede salir más barato, porque cada tramo suyo cuesta 2 evaluaciones y cada uno de Gauss-Kronrod, 30; a medida que la tolerancia baja, el orden alto de Kronrod gana de lejos: con 10⁻¹⁰, 1745 evaluaciones frente a 705.

<details class="ej" markdown="1">
<summary>Pista: ¿cuándo dejo de dividir?</summary>

Por presupuesto: cuando el montículo tenga `max_tramos` tramos, lanza `NoConverge` con el error que llevas, para que quien lo use sepa cuánto le faltaba. Y por resolución: si un tramo es tan estrecho que sus nodos ya no se distinguen de sus extremos en coma flotante (capítulo 3 de *Cómo funciona un ordenador*), dividirlo más no sirve y, en una singularidad, acabaría evaluando f justo en ella. Una condición razonable es que la anchura sea menor que unas mil veces `math.ulp` del mayor de sus extremos. Ojo: debe ser relativa a los extremos, no absoluta. Cerca de 0 los números de coma flotante están mucho más juntos, y un tramo de 10⁻¹⁸ junto al 0 sigue siendo perfectamente divisible (lo vas a necesitar con 1/√x).
</details>

## Etapa 5: hasta el infinito y las singularidades

Con los cambios de variable del capítulo 15:

- [a, ∞): x = a + t/(1 − t), dx = dt/(1 − t)², con t en [0, 1).
- (−∞, b]: x = b − t/(1 − t), con el mismo dx (los dos signos menos, el del cambio y el de invertir los límites, se cancelan).
- (−∞, ∞): x = t/(1 − t²), dx = (1 + t²)/(1 − t²)² dt, con t en (−1, 1).

Integra la función transformada en el intervalo finito con el integrador de la etapa 4. Gauss-Kronrod nunca evalúa los extremos, así que nunca evaluarás la función en t = 1, donde está el infinito. Por el mismo motivo, una función que explota en un extremo (1/√x en 0, ln x en 0) se integra sin cambiar nada: el integrador divide una y otra vez el tramo junto a la singularidad hasta que su error es pequeño. Y si la integral diverge (1/x de 1 a ∞), el error no baja nunca y acaba saltando `NoConverge`, que es lo que quieres: un integrador que devuelve un número para una integral que no existe es peor que uno que se niega.

<details class="ej" markdown="1">
<summary>Pista: ¿dónde pongo el cambio de variable?</summary>

En una función aparte que reciba (f, a, b) y devuelva (g, a', b'): la función transformada y su intervalo finito. Si los dos límites son finitos, devuelve f tal cual. Así `integrar` no se entera de si había un infinito, y la lógica del montículo no se mezcla con la de los cambios de variable. Haz que lance `ValueError` si a y b son el mismo infinito. El cambio de signo de a > b, hazlo antes, intercambiando los límites.
</details>

## Para ir más allá

- **Tolerancia relativa.** Con una tolerancia absoluta de 10⁻¹⁰, una integral que vale 10⁸ nunca cumple, porque el redondeo de la coma flotante ya es de 10⁻⁸. Añade `rel=1e-10` y para cuando el error sea menor que `max(tol, rel·|valor|)`, como hace `scipy.integrate.quad` con `epsabs` y `epsrel`.
- **Una estimación de error menos pesimista.** QUADPACK no usa |K₁₅ − G₇| tal cual, sino una fórmula empírica, (200·|K₁₅ − G₇|/R)^1,5·R, con R una medida del tamaño de f en el tramo, y vigila que no baje de lo que permite el redondeo. Compárala con la tuya en los casos de las pruebas: ¿cuántas evaluaciones ahorras?
- **Integrales oscilantes.** ∫ sin x dx entre 0 y 1000 necesita casi 15.000 evaluaciones: cada tramo debe contener pocas oscilaciones. Para integrales como la de Fourier (capítulo 5 de *Señales y control*), QUADPACK tiene reglas especiales (QAWO); como alternativa, integra periodo a periodo y suma las contribuciones.
- **Extrapolación ε.** Con singularidades fuertes, la sucesión de valores que da el integrador al dividir converge despacio. QUADPACK (QAGS) la acelera con el algoritmo ε de Wynn, un pariente de la extrapolación de Richardson.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa (ábrela solo al terminar)</summary>

```python
import heapq
import math
from typing import NamedTuple

XK = (0.991455371120812639206854697526329, 0.949107912342758524526189684047851,
      0.864864423359769072789712788640926, 0.741531185599394439863864773280788,
      0.586087235467691130294144845693013, 0.405845151377397166906606412076961,
      0.207784955007898467600689403773245, 0.0)
WK = (0.022935322010529224963732008058970, 0.063092092629978553290700663189204,
      0.104790010322250183839876322541518, 0.140653259715525918745189590510238,
      0.169004726639267902826583426598550, 0.190350578064785409913256402421014,
      0.204432940075298892414161999234649, 0.209482141084727828012999174891714)
WG = (0.129484966168869693270611432679082, 0.279705391489276667901467771423780,
      0.381830050505118944950369775488975, 0.417959183673469387755102040816327)
ULPS_MINIMOS = 1000        # un tramo más estrecho que esto (en ulp) ya no se divide


class Integral(NamedTuple):
    valor: float
    error: float
    evaluaciones: int


class NoConverge(ArithmeticError):
    """El integrador agotó su presupuesto sin llegar a la tolerancia pedida."""


def _comprobar_tolerancia(tol):
    if tol <= 0:
        raise ValueError(f"la tolerancia tiene que ser positiva, no {tol}")


def simpson_adaptativo(f, a, b, tol=1e-10, profundidad=50):
    _comprobar_tolerancia(tol)

    def tramo(a, b, fa, fm, fb, entera, tol, nivel):
        m = (a + b) / 2
        fi, fd = f((a + m) / 2), f((m + b) / 2)
        izq, der = (m - a) / 6 * (fa + 4 * fi + fm), (b - m) / 6 * (fm + 4 * fd + fb)
        diferencia = izq + der - entera
        if abs(diferencia) <= 15 * tol:
            return izq + der + diferencia / 15, abs(diferencia) / 15, 2
        if nivel >= profundidad:
            raise NoConverge(f"{profundidad} divisiones sin converger cerca de x = {m!r}")
        vi, ei, ni = tramo(a, m, fa, fi, fm, izq, tol / 2, nivel + 1)
        vd, ed, nd = tramo(m, b, fm, fd, fb, der, tol / 2, nivel + 1)
        return vi + vd, ei + ed, ni + nd + 2

    fa, fm, fb = f(a), f((a + b) / 2), f(b)
    entera = (b - a) / 6 * (fa + 4 * fm + fb)
    valor, error, evaluaciones = tramo(a, b, fa, fm, fb, entera, tol, 0)
    return Integral(valor, error, evaluaciones + 3)


def gauss_kronrod(f, a, b):
    centro, radio = (a + b) / 2, (b - a) / 2
    f_centro = f(centro)
    kronrod, gauss = WK[7] * f_centro, WG[3] * f_centro
    for j in range(7):
        par = f(centro - radio * XK[j]) + f(centro + radio * XK[j])
        kronrod += WK[j] * par
        if j % 2 == 1:
            gauss += WG[j // 2] * par
    return kronrod * radio, abs(kronrod - gauss) * radio


def _a_intervalo_finito(f, a, b):
    if math.isinf(a) and math.isinf(b):
        if a == b:
            raise ValueError(f"el intervalo de {a} a {b} no tiene sentido")
        return (lambda t: f(t / (1 - t * t)) * (1 + t * t) / (1 - t * t) ** 2), -1.0, 1.0
    if math.isinf(b):
        return (lambda t: f(a + t / (1 - t)) / (1 - t) ** 2), 0.0, 1.0
    if math.isinf(a):
        return (lambda t: f(b - t / (1 - t)) / (1 - t) ** 2), 0.0, 1.0
    return f, a, b


def _dividir(g, tramos, max_tramos):
    """Parte el tramo con más error; devuelve cuánto cambian el valor y el error totales."""
    if len(tramos) >= max_tramos:
        raise NoConverge(f"{max_tramos} tramos sin llegar a la tolerancia")
    menos_error, a, b, valor = heapq.heappop(tramos)
    if b - a <= ULPS_MINIMOS * math.ulp(max(abs(a), abs(b))):
        raise NoConverge(f"el error no baja cerca de x = {a!r}: ¿una singularidad?")
    m = (a + b) / 2
    vi, ei = gauss_kronrod(g, a, m)
    vd, ed = gauss_kronrod(g, m, b)
    heapq.heappush(tramos, (-ei, a, m, vi))
    heapq.heappush(tramos, (-ed, m, b, vd))
    return vi + vd - valor, ei + ed + menos_error


def integrar(f, a, b, tol=1e-10, max_tramos=1000):
    _comprobar_tolerancia(tol)
    signo = 1.0
    if a > b:
        a, b, signo = b, a, -1.0
    g, a, b = _a_intervalo_finito(f, a, b)
    valor, error = gauss_kronrod(g, a, b)
    tramos, evaluaciones = [(-error, a, b, valor)], 15
    while error > tol:
        cambio_valor, cambio_error = _dividir(g, tramos, max_tramos)
        valor, error, evaluaciones = valor + cambio_valor, error + cambio_error, evaluaciones + 30
    return Integral(signo * valor, error, evaluaciones)


print(comprobar(simpson_adaptativo, gauss_kronrod, integrar))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **Simpson adaptativo devuelve tres cosas** desde cada tramo: valor, error y evaluaciones. Así no hay contador compartido y la recursión es una función pura de sus argumentos, fácil de probar por separado.
- **Los pesos de Kronrod se comprueban a sí mismos.** Si copias mal una cifra, la prueba de x²² falla: un error de 10⁻¹⁵ en el resultado exige los pesos bien hasta la última cifra del `float`. Copiar constantes con 33 cifras y dejar que el `float` las redondee es más seguro que copiarlas con 17 y equivocarse en el redondeo.
- **El error total se lleva como una suma que se actualiza**, no se recalcula desde el montículo en cada paso. Es más rápido, pero acumula redondeo en cada actualización: con miles de tramos, el error total puede quedar desviado unas pocas unidades de 10⁻¹⁶ respecto a la suma real. Para una tolerancia de 10⁻¹⁰ no importa; para tolerancias cerca del redondeo, recalcula la suma al terminar.
- **La guarda de anchura mínima es relativa.** `math.ulp(x)` es la separación entre x y el siguiente `float`; con 1/x en [1, ∞), el tramo junto a t = 1 se estrecha hasta que sus nodos se confunden con 1 y la función transformada dividiría entre cero. Con 1/√x en [0, 1], el tramo junto a 0 se estrecha mucho más (hasta menos de 10⁻¹⁸) y la guarda no salta, porque cerca de 0 los `float` también están más juntos.
- **El error estimado es pesimista por diseño**: con √x, el integrador cree que se equivoca en 4·10⁻¹¹ y el error real es de 2·10⁻¹². Con el pico, cree 7·10⁻¹¹ y el real es de 6·10⁻¹⁴. Es el precio de no fiarse del valor más preciso, el de Kronrod, para estimar su propio error.

</details>
