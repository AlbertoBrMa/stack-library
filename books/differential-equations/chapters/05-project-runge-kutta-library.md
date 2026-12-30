# Proyecto: una biblioteca de Runge-Kutta

En el capítulo 25 de *Cálculo* programaste Euler y Heun como funciones sueltas, cada una con su bucle, y mediste que el error de Euler baja como h y el de Heun como h². Runge-Kutta clásico (RK4) apareció solo como una promesa: cuatro pendientes por paso y orden 4. Si siguieras así, cada método nuevo sería otra función con su bucle, y compararlos sería copiar y pegar. Pero todos los métodos de Runge-Kutta explícitos son **el mismo algoritmo** con distintos números: cuántas pendientes se calculan en cada paso, en qué puntos y con qué pesos se combinan. Esos números caben en una tabla, la **tabla de Butcher**, y un solo programa que la lea sirve para todos.

Vas a construir esa biblioteca: un paso de Runge-Kutta definido por su tabla, que funciona con sistemas (el estado es una tupla) y con fracciones exactas; un integrador de paso fijo; una función que **mide** el orden de un método con la pendiente de la recta log-log del error frente al paso; otra que calcula su orden **teórico** a partir de la tabla, con las condiciones de orden de Butcher; la **extrapolación de Richardson**, que combina dos integraciones para ganar un orden y, de paso, estimar el error; y la **detección de eventos**, que encuentra el instante en que la solución cruza un umbral, como el comparador de un 555 cuando el condensador llega a 2/3 de la alimentación. Repasa el capítulo 25 de *Cálculo* (Euler, Heun, orden), el 18 (Taylor) y el 4 (bisección), y los capítulos 1 a 3 de este libro.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`, `fractions`, `typing`).

## Qué vas a construir

Una tabla de Butcher con s etapas tiene tres partes: los **nodos** c (en qué fracción del paso se evalúa cada pendiente), la matriz **a**, triangular inferior estricta (con qué pesos se combinan las pendientes anteriores para llegar al punto donde se evalúa la siguiente) y los **pesos** b (cómo se combinan todas al final). Para un paso de tamaño h desde (t, **y**):

```text
k_i = f(t + c_i·h,  y + h·Σ_{j<i} a_ij·k_j)      para i = 1…s
y_nuevo = y + h·Σ_i b_i·k_i
```

Se escribe en forma de tabla, con c a la izquierda, a en el centro y b debajo. La de RK4:

| c | a | | | |
|---|---|---|---|---|
| 0 | | | | |
| 1/2 | 1/2 | | | |
| 1/2 | 0 | 1/2 | | |
| 1 | 0 | 0 | 1 | |
| **b** | 1/6 | 1/3 | 1/3 | 1/6 |

La primera pendiente se evalúa al principio del paso; la segunda, a mitad de paso, avanzando con la primera; la tercera, también a mitad de paso, pero avanzando con la segunda; la cuarta, al final, avanzando con la tercera. El resultado pesa más las dos del centro, como la regla de Simpson (capítulo 13 de *Cálculo*), con la que coincide si f no depende de y. Euler es la tabla de una etapa con c = 0 y b = 1; Heun, la de dos con a21 = 1 y b = (1/2, 1/2).

```py
from fractions import Fraction as F

print(RK4.c, RK4.b)
# (0, Fraction(1, 2), Fraction(1, 2), 1) (Fraction(1, 6), Fraction(1, 3), Fraction(1, 3), Fraction(1, 6))
paso(RK4, lambda t, y: (-y[0],), 0, (F(1),), F(1, 10))   # (Fraction(72387, 80000),)
rc = lambda t, y: (5 - y[0],)
integrar(RK4, rc, 0.0, (0.0,), 1.0, 10)[-1]              # (1.0, (3.160601127937508,))
orden_teorico(RK38)                                      # 4
muelle = lambda t, y: (y[1], -y[0])
orden_medido(HEUN, muelle, 0.0, (1.0, 0.0), 2.0, (math.cos(2), -math.sin(2)), [20, 40, 80, 160])
# 2.012...
richardson(HEUN, rc, 0.0, (0.0,), 1.0, 10, 2)            # ((3.160644163576874,), 0.000837...)
evento(RK4, rc, 0.0, (0.0,), 0.05, lambda t, y: y[0] - 10 / 3, 10.0)
# (1.0986123480393875, (3.3333333333328206,))
```

- `Tabla`: una `NamedTuple` con `nombre`, `c`, `a` (tupla de filas: la fila i tiene i elementos) y `b`.
- `validar(tabla) -> Tabla`: devuelve la misma tabla si es coherente y lanza `ValueError` si no: las longitudes no cuadran, una fila de a no tiene los elementos que le tocan, algún c_i no es la suma de su fila de a o los pesos b no suman 1.
- `EULER`, `HEUN`, `PUNTO_MEDIO`, `RK4` y `RK38` (la regla 3/8 de Kutta): las cinco tablas, con `Fraction`, validadas.
- `paso(tabla, f, t, y, h) -> tuple`: un paso; `f(t, y)` devuelve una tupla del tamaño de `y`. Evalúa f exactamente s veces y funciona igual con `float` que con `Fraction`.
- `integrar(tabla, f, t0, y0, t_final, n) -> list`: los n + 1 puntos `(t, y)` de n pasos iguales, con t_k = t0 + k·h.
- `orden_medido(tabla, f, t0, y0, t_final, exacta, ns) -> float`: la pendiente, por mínimos cuadrados, de log(error) frente a log(h) con n pasos para cada n de `ns`, donde el error es el máximo de las componentes en t_final.
- `orden_teorico(tabla) -> int`: el mayor p ≤ 4 cuyas condiciones de orden se cumplen todas.
- `richardson(tabla, f, t0, y0, t_final, n, p) -> (tuple, float)`: el resultado extrapolado con n y 2n pasos para un método de orden p, y la estimación del error de la integración con 2n pasos.
- `evento(tabla, f, t0, y0, h, g, t_max) -> (t, y) | None`: integra con paso h hasta que g(t, y) cambia de signo y devuelve el instante del cruce y el estado allí, o `None` si no hay cruce antes de t_max.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(validar, paso, integrar, orden_medido, orden_teorico, richardson, evento, [EULER, HEUN, PUNTO_MEDIO, RK4, RK38])` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella.

```python
import math
from fractions import Fraction


def comprobar(validar, paso, integrar, orden_medido, orden_teorico, richardson, evento, tablas):
    EULER, HEUN, PUNTO_MEDIO, RK4, RK38 = tablas

    def falla(funcion, *args):
        try:
            funcion(*args)
        except ValueError:
            return True
        return False

    def contador(f):
        def g(t, y):
            g.n += 1
            return f(t, y)
        g.n = 0
        return g

    caida = lambda t, y: (-y[0],)
    muelle = lambda t, y: (y[1], -y[0])
    rc = lambda t, y: ((5 - y[0]) / 1.0,)

    # Etapa 1: tablas de Butcher
    assert [len(t.b) for t in tablas] == [1, 2, 2, 4, 4]
    for t in tablas:
        assert validar(t) is t and sum(t.b) == 1
    roto = RK4._replace(c=(0, Fraction(1, 2), Fraction(1, 3), 1))
    assert falla(validar, roto), "c[2] no es la suma de su fila"
    assert falla(validar, HEUN._replace(b=(Fraction(1, 2),) * 3)), "etapas que no cuadran"
    assert falla(validar, HEUN._replace(b=(1, 1))), "pesos que no suman 1"

    # Etapa 2: un paso, para sistemas, exacto con fracciones
    h = Fraction(1, 10)
    taylor = [sum((-h) ** k / math.factorial(k) for k in range(p + 1)) for p in range(5)]
    for tabla, p in ((EULER, 1), (HEUN, 2), (PUNTO_MEDIO, 2), (RK4, 4), (RK38, 4)):
        assert paso(tabla, caida, 0, (Fraction(1),), h) == (taylor[p],), tabla.nombre
    f = contador(muelle)
    y = paso(RK4, f, 0.0, (1.0, 0.0), 0.1)
    assert f.n == 4 and abs(y[0] - math.cos(0.1)) < 1e-7 and abs(y[1] + math.sin(0.1)) < 1e-7

    # Etapa 3: integrar y medir el orden
    puntos = integrar(HEUN, rc, 0.0, (0.0,), 1.0, 10)
    assert len(puntos) == 11 and puntos[0] == (0.0, (0.0,)) and abs(puntos[-1][0] - 1.0) < 1e-15
    f = contador(rc)
    integrar(RK38, f, 0.0, (0.0,), 1.0, 25)
    assert f.n == 100
    exacta = (math.cos(2.0), -math.sin(2.0))
    for tabla, p in ((EULER, 1), (HEUN, 2), (PUNTO_MEDIO, 2), (RK4, 4), (RK38, 4)):
        medido = orden_medido(tabla, muelle, 0.0, (1.0, 0.0), 2.0, exacta, [20, 40, 80, 160])
        assert abs(medido - p) < 0.15, (tabla.nombre, medido)

    # Etapa 4: las condiciones de orden
    assert [orden_teorico(t) for t in tablas] == [1, 2, 2, 4, 4]
    kutta3 = validar(RK4._replace(nombre="Kutta 3", c=(0, Fraction(1, 2), 1),
                                  a=((), (Fraction(1, 2),), (-1, 2)),
                                  b=(Fraction(1, 6), Fraction(2, 3), Fraction(1, 6))))
    assert orden_teorico(kutta3) == 3
    assert orden_teorico(RK4._replace(b=(Fraction(1, 4),) * 4)) == 2

    # Etapa 5: extrapolación de Richardson
    exacto = 5 * (1 - math.exp(-1.0))
    mejor, estimado = richardson(EULER, rc, 0.0, (0.0,), 1.0, 50, 1)
    solo = integrar(EULER, rc, 0.0, (0.0,), 1.0, 100)[-1][1][0]
    assert abs(mejor[0] - exacto) < abs(solo - exacto) / 50
    assert 0.5 < estimado / abs(solo - exacto) < 2, "la estimación del error del paso fino"
    mejor4, estimado4 = richardson(RK4, rc, 0.0, (0.0,), 1.0, 10, 4)
    assert abs(mejor4[0] - exacto) < 1e-8 and estimado4 < 1e-6

    # Etapa 6: eventos
    umbral = lambda t, y: y[0] - 5 * 2 / 3
    t_cruce, y_cruce = evento(RK4, rc, 0.0, (0.0,), 0.05, umbral, 10.0)
    assert abs(t_cruce - math.log(3)) < 1e-6 and abs(y_cruce[0] - 10 / 3) < 1e-6
    t_cero, _ = evento(RK4, muelle, 0.0, (1.0, 0.0), 0.05, lambda t, y: y[0], 10.0)
    assert abs(t_cero - math.pi / 2) < 1e-6
    assert evento(RK4, rc, 0.0, (0.0,), 0.1, lambda t, y: y[0] - 6.0, 10.0) is None
    return "todas las pruebas superadas"
```

## Etapa 1: la tabla de Butcher

Guarda las cinco tablas con `Fraction`, no con `float`: 1/3 o 1/6 no se pueden representar exactos en binario (capítulo 3 de *Cómo funciona un ordenador*), y las comprobaciones de esta etapa y de la 4 son igualdades exactas. Las de Euler, Heun y RK4 están arriba. La del punto medio tiene dos etapas: la segunda pendiente se evalúa a mitad de paso (c2 = 1/2, a21 = 1/2) y es la única que cuenta (b = (0, 1)). La regla 3/8, que Kutta publicó en 1901 junto con RK4, reparte las cuatro pendientes en los tercios del paso:

| c | a | | | |
|---|---|---|---|---|
| 0 | | | | |
| 1/3 | 1/3 | | | |
| 2/3 | −1/3 | 1 | | |
| 1 | 1 | −1 | 1 | |
| **b** | 1/8 | 3/8 | 3/8 | 1/8 |

`validar` comprueba que la tabla tiene sentido. Que c_i sea la suma de la fila i de a no es obligatorio en la teoría general, pero lo cumplen todos los métodos que se usan, y garantiza que el método trata igual una ecuación no autónoma que la autónoma que sale de añadir t como una componente más del estado (con t′ = 1). Que los pesos sumen 1 es la condición mínima para que el método sea **consistente**: si f es constante, el paso tiene que avanzar exactamente h·f.

<details class="ej" markdown="1">
<summary>Pista: por qué la fila i tiene i elementos</summary>

La pendiente k_i solo puede usar las pendientes **anteriores**, k_1 … k_(i−1), porque las demás todavía no se han calculado: es lo que hace al método **explícito**. Con índices desde 0, la fila 0 está vacía, la fila 1 tiene un elemento y la fila i, i elementos. Guardar solo esa parte triangular, como tuplas de longitud creciente, evita los ceros de relleno y hace imposible escribir por error un método implícito (uno en el que k_i dependa de sí misma o de las siguientes, que obliga a resolver ecuaciones en cada paso: capítulo 16).
</details>

<details class="ej" markdown="1">
<summary>Pista: modificar una tabla en las pruebas</summary>

Las pruebas fabrican tablas estropeadas con `RK4._replace(c=...)`, el método que tienen todas las `NamedTuple` para crear una copia con algún campo cambiado. Para que `validar` las rechace, tiene que mirar todas las condiciones, no solo la primera, y lanzar `ValueError` (con un mensaje que diga cuál falla: te ahorrará tiempo después).
</details>

## Etapa 2: un paso

`paso` es la fórmula del principio escrita con tuplas: para cada etapa, calcula el punto intermedio **y** + h·Σ a_ij·**k**_j componente a componente, evalúa f allí y guarda la pendiente; al final, combina las pendientes con los pesos b. Las pruebas lo comprueban de dos maneras. Con y′ = −y, y(0) = 1 y h = 1/10 en fracciones, un paso de un método de orden p tiene que dar **exactamente** el polinomio de Taylor de e^(−h) hasta grado p (para una ecuación lineal con coeficientes constantes, un Runge-Kutta de orden p es ese polinomio, y los de orden 4 con cuatro etapas no pueden dar más). Y con el oscilador y1′ = y2, y2′ = −y1, un paso de RK4 tiene que llamar a f exactamente 4 veces y acercarse a (cos h, −sen h).

<details class="ej" markdown="1">
<summary>Pista: una función para la combinación lineal</summary>

La misma operación, **y** + h·Σ w_j·**k**_j, aparece dos veces: con una fila de a para el punto intermedio y con b para el resultado. Escríbela una vez, como una función que recibe **y**, h, los pesos y la lista de pendientes ya calculadas (con `zip`, los pesos que sobren o falten no molestan). Saltar los pesos nulos no es solo eficiencia: en la tabla del punto medio, b1 = 0, y no hace falta multiplicar por cero una pendiente entera.
</details>

<details class="ej" markdown="1">
<summary>Pista: para que funcione con fracciones</summary>

Si todo lo que entra es `Fraction` (t, h, **y** y lo que devuelve f), las sumas y productos con los coeficientes de la tabla, también `Fraction` o enteros, dan `Fraction`. Basta con no introducir ningún `float` por el camino: nada de `0.0` como valor inicial de una suma (`sum` empieza en el entero 0, que no molesta) ni de `/ 2` en lugar de un coeficiente de la tabla.
</details>

## Etapa 3: integrar y medir el orden

`integrar` repite `paso` n veces. Calcula cada instante como t0 + k·h, no sumando h una y otra vez: con `float`, sumar 0,1 diez veces no da exactamente 1 (lo viste con Euler en el capítulo 25 de *Cálculo*), y la prueba mira que el último instante sea t_final.

Para medir el orden, el error de un método de orden p se comporta como E(h) ≈ C·h^p cuando h es pequeño, así que log E ≈ log C + p·log h: en una gráfica log-log, los errores caen sobre una recta de pendiente p. Con varios valores de n, la pendiente de la recta de mínimos cuadrados (capítulo 13 de *Álgebra lineal*) de los puntos (log h, log E) es una estimación del orden más robusta que el cociente de dos errores sueltos.

![Gráfica en escala logarítmica en los dos ejes del error en t = 2 frente al paso h, para el oscilador y1′ = y2, y2′ = −y1 desde (1, 0), con h de 0,2 a 0,0125 (de 10 a 160 pasos). Tres series de puntos unidos por líneas discontinuas, cada una casi una recta, con una leyenda abajo a la derecha: Euler, en amarillo, con pendiente 1, de 0,21 a 0,0115; Heun, en negro, con pendiente 2, de 0,0128 a 4,8·10⁻⁵; y RK4, en azul, con pendiente 4, de 2,6·10⁻⁵ a 3,7·10⁻¹⁰. Al dividir el paso entre dos, cada punto baja 2, 4 o 16 veces.](figures/05-ode-order-loglog.svg "En log-log, el error de cada método es una recta cuya pendiente es su orden")

<details class="ej" markdown="1">
<summary>Pista: la pendiente de mínimos cuadrados</summary>

Para puntos (x_i, y_i), la recta que mejor los ajusta tiene pendiente Σ(x_i − x̄)(y_i − ȳ)/Σ(x_i − x̄)², con x̄ e ȳ las medias. No hace falta nada más: ni matrices ni ecuaciones normales, porque con una sola variable se reducen a esa fórmula.
</details>

<details class="ej" markdown="1">
<summary>Pista: qué valores de n elegir</summary>

Ni muy pocos pasos (con h grande, los términos de orden p + 1 del error todavía pesan y la pendiente sale torcida) ni demasiados (con RK4 y n = 10.000, el error baja a 10⁻¹⁶ y lo que mides es el redondeo, no el método: es el compromiso entre truncamiento y redondeo del capítulo 5 de *Cálculo*). Las pruebas usan 20, 40, 80 y 160 pasos en el oscilador hasta t = 2, donde el error de RK4 va de 10⁻⁶ a 10⁻¹⁰: lejos de los dos extremos.
</details>

## Etapa 4: las condiciones de orden

¿Cómo se sabe que RK4 es de orden 4 sin medirlo? Desarrollando por Taylor (capítulo 18 de *Cálculo*) un paso del método y la solución exacta, y exigiendo que coincidan hasta h^p. John Butcher organizó esas cuentas en los años sesenta: cada término del desarrollo corresponde a un árbol con raíz, y cada árbol da una ecuación polinómica en los coeficientes de la tabla. Hasta orden 4 son ocho. Con la notación (**a**·**v**)_i = Σ_j a_ij·v_j y los productos de vectores componente a componente:

| orden | condición |
|---|---|
| 1 | Σ b_i = 1 |
| 2 | Σ b_i·c_i = 1/2 |
| 3 | Σ b_i·c_i² = 1/3 · Σ b_i·(**a**·**c**)_i = 1/6 |
| 4 | Σ b_i·c_i³ = 1/4 · Σ b_i·c_i·(**a**·**c**)_i = 1/8 · Σ b_i·(**a**·**c²**)_i = 1/12 · Σ b_i·(**a**·(**a**·**c**))_i = 1/24 |

Un método es de orden p si cumple todas las condiciones de orden 1 a p. El número de condiciones crece deprisa (17 hasta orden 5, 37 hasta orden 6), y por eso hay pocos métodos de orden alto y cada uno es un pequeño logro. También explica un límite que se demostró con estas cuentas: con s etapas se puede llegar a orden s solo hasta s = 4; para orden 5 hacen falta seis etapas. Por eso RK4 es tan popular: es el último en el que cada evaluación de f compra un orden.

<details class="ej" markdown="1">
<summary>Pista: de dónde sale Σ b_i·c_i = 1/2</summary>

Con y′ = f(t), que no depende de y, un Runge-Kutta es una regla de cuadratura: y_nuevo = y + h·Σ b_i·f(t + c_i·h). Para que integre exactamente f(t) = t − t0 (cuya integral en el paso es h²/2) hace falta h·Σ b_i·c_i·h = h²/2. Igual, Σ b_i·c_i² = 1/3 y Σ b_i·c_i³ = 1/4 dicen que integra exactos los polinomios de grado 2 y 3. Las condiciones con a son las que aparecen cuando f depende de y: miden cómo se propaga dentro del paso el error de las pendientes intermedias.
</details>

<details class="ej" markdown="1">
<summary>Pista: cómo organizar el cálculo</summary>

Escribe tres funciones pequeñas: el producto de a por un vector (con la fila i de longitud i, (a·v)_i = Σ_{j<i} a_ij·v_j), el producto componente a componente de dos vectores y la suma ponderada con b. Con ellas, cada condición es una línea. Guarda las ocho como tuplas (orden, valor, objetivo) y devuelve el mayor p tal que ninguna de orden ≤ p falla. Con `Fraction` las comparaciones son exactas; con `float`, 1/3 no sería 1/3 y tendrías que comparar con una tolerancia.
</details>

## Etapa 5: extrapolación de Richardson

Si un método tiene orden p, el error con paso h es E ≈ C·h^p, y con paso h/2, E/2^p. Con las dos integraciones, y_h e y_(h/2), se puede despejar C y eliminar ese término:

```text
y ≈ y_(h/2) + (y_(h/2) − y_h) / (2^p − 1)
```

Es la misma idea que la integración de Romberg del capítulo 13 de *Cálculo*. Da dos cosas: un resultado de orden p + 1 (al menos) y, sobre todo, una **estimación del error** de y_(h/2), el término (y_(h/2) − y_h)/(2^p − 1), sin conocer la solución exacta. Es la idea que, aplicada en cada paso, convierte un método de paso fijo en uno de paso adaptativo (capítulo 15): si el error estimado es demasiado grande, se reduce el paso.

<details class="ej" markdown="1">
<summary>Pista: por qué la estimación vale para y_(h/2) y no para el resultado extrapolado</summary>

Restando, y_(h/2) − y_h ≈ C·(h/2)^p − C·h^p = −C·(h/2)^p·(2^p − 1), así que (y_(h/2) − y_h)/(2^p − 1) ≈ −C·(h/2)^p, que es (con el signo cambiado) el error de y_(h/2). El resultado extrapolado tiene un error más pequeño, del orden de h^(p+1), que esta cuenta no ve. En la práctica se usa la estimación como una cota prudente del error del resultado extrapolado: si es pequeña, el extrapolado es todavía mejor.
</details>

## Etapa 6: eventos

Un 555 en monoestable carga su condensador desde 0 V a través de una resistencia hasta que llega a 2/3 de la alimentación, y en ese instante su comparador de umbral cambia la salida (capítulo 20 de *Electrónica analógica*). Con el RC de referencia (τ = 1 s, 5 V), el cruce de 10/3 V llega en t = τ·ln 3 ≈ 1,0986 s: la duración del pulso de un monoestable, el famoso 1,1·R·C de las hojas de datos. Un integrador no puede saber ese instante pidiendo la solución en una rejilla fija: lo más probable es que el cruce caiga entre dos puntos.

La solución es vigilar el signo de una **función de evento**, g(t, **y**) = v − 10/3. Mientras el signo no cambia, se sigue integrando. Cuando cambia entre t_k y t_k + h, el cruce está en ese paso, y se busca por **bisección** (capítulo 4 de *Cálculo*): para cada instante de prueba t_k + s, se da un solo paso de tamaño s desde (t_k, **y**_k) y se mira el signo de g allí.

![Gráfica de la tensión del condensador del RC de referencia frente al tiempo, de 0 a 2,5 s, con el eje vertical de 0 a 5 V. La curva gris es la carga exacta 5·(1 − e^(−t)). Sobre ella, en azul, los puntos de RK4 con paso de 0,25 s. Una línea horizontal discontinua marca el umbral de 2/3 de 5 V, 3,33 V. El cruce, marcado con un punto negro grande y una línea vertical discontinua hasta el eje, cae en t = ln 3 ≈ 1,0986 s, entre los puntos de 1 s (3,16 V) y 1,25 s (3,57 V): ningún punto de la rejilla está en el umbral.](figures/05-ode-event.svg "El cruce del umbral cae entre dos pasos: hay que buscarlo dentro del paso")

<details class="ej" markdown="1">
<summary>Pista: por qué un paso desde el principio del intervalo</summary>

Volver a integrar desde t_k con un paso de tamaño s, en lugar de interpolar entre **y**_k e **y**_(k+1), hace que cada estado de prueba tenga la misma precisión que un paso del método: con RK4, un error local del orden de s⁵. Una interpolación lineal entre los dos extremos tendría un error del orden de h², mucho peor que el del propio método, y desperdiciaría su precisión justo donde importa. (Los integradores profesionales usan una **salida densa**, un polinomio de interpolación del mismo orden que el método que sale gratis de las pendientes ya calculadas: capítulo 15.)
</details>

<details class="ej" markdown="1">
<summary>Pista: los casos que no hay que olvidar</summary>

Si no hay cruce antes de t_max, `evento` debe devolver `None`, no un instante cualquiera. Y la bisección necesita un criterio de parada: un ancho de intervalo de 10⁻¹² s es razonable cuando h es del orden de 0,1. La precisión final no la da ese ancho, sino el error acumulado de la integración hasta t_k: con RK4 y h = 0,05, unos 10⁻⁷ s.
</details>

## Para ir más allá

- **El 555 en astable.** Con eventos repetidos se simula un sistema que cambia de ecuación: el condensador se carga hacia la alimentación hasta 2/3, se descarga hacia 0 hasta 1/3, y vuelta a empezar. Integra con `evento`, cambia de ecuación en cada cruce y mide el periodo. Compáralo con los 0,693·(RA + 2·RB)·C del capítulo 20 de *Electrónica analógica*.
- **Otros métodos de orden 2.** Todos los métodos explícitos de dos etapas y orden 2 forman una familia de un parámetro: c2 = α, a21 = α, b = (1 − 1/(2α), 1/(2α)). Heun es α = 1; el punto medio, α = 1/2; el de Ralston, α = 2/3, minimiza una cota del error. Compruébalo con `orden_teorico` y compara sus errores con `integrar`.
- **Kutta de orden 3.** La tabla de las pruebas de la etapa 4 es el método de orden 3 de Kutta. Mide su orden y compara su coste (tres evaluaciones por paso) con el de RK4 para el mismo error.
- **Condiciones de orden 5.** Añade las nueve condiciones de orden 5 (los nueve árboles de cinco nodos) y prueba la tabla de seis etapas de Butcher de orden 5. Es un buen ejercicio de paciencia y de `Fraction`.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import math
from fractions import Fraction as F
from typing import NamedTuple


class Tabla(NamedTuple):
    nombre: str
    c: tuple
    a: tuple
    b: tuple


def validar(tabla):
    s = len(tabla.b)
    if len(tabla.c) != s or len(tabla.a) != s:
        raise ValueError(f"{tabla.nombre}: c, a y b deben tener {s} etapas")
    for i, fila in enumerate(tabla.a):
        if len(fila) != i:
            raise ValueError(f"{tabla.nombre}: la fila {i} de a debe tener {i} elementos")
        if sum(fila) != tabla.c[i]:
            raise ValueError(f"{tabla.nombre}: c[{i}] no es la suma de la fila {i} de a")
    if sum(tabla.b) != 1:
        raise ValueError(f"{tabla.nombre}: los pesos b no suman 1")
    return tabla


EULER = validar(Tabla("Euler", (0,), ((),), (1,)))
HEUN = validar(Tabla("Heun", (0, 1), ((), (1,)), (F(1, 2), F(1, 2))))
PUNTO_MEDIO = validar(Tabla("punto medio", (0, F(1, 2)), ((), (F(1, 2),)), (0, 1)))
RK4 = validar(Tabla("RK4", (0, F(1, 2), F(1, 2), 1),
                    ((), (F(1, 2),), (0, F(1, 2)), (0, 0, 1)),
                    (F(1, 6), F(1, 3), F(1, 3), F(1, 6))))
RK38 = validar(Tabla("regla 3/8", (0, F(1, 3), F(2, 3), 1),
                     ((), (F(1, 3),), (F(-1, 3), 1), (1, -1, 1)),
                     (F(1, 8), F(3, 8), F(3, 8), F(1, 8))))


def _combinar(y, h, pesos, ks):
    return tuple(yi + h * sum(w * k[j] for w, k in zip(pesos, ks) if w)
                 for j, yi in enumerate(y))


def paso(tabla, f, t, y, h):
    ks = []
    for ci, fila in zip(tabla.c, tabla.a):
        ks.append(tuple(f(t + ci * h, _combinar(y, h, fila, ks))))
    return _combinar(y, h, tabla.b, ks)


def integrar(tabla, f, t0, y0, t_final, n):
    h = (t_final - t0) / n
    puntos, y = [(t0, tuple(y0))], tuple(y0)
    for k in range(n):
        y = paso(tabla, f, t0 + k * h, y, h)
        puntos.append((t0 + (k + 1) * h, y))
    return puntos


def orden_medido(tabla, f, t0, y0, t_final, exacta, ns):
    xs, ys = [], []
    for n in ns:
        y = integrar(tabla, f, t0, y0, t_final, n)[-1][1]
        error = max(abs(a - b) for a, b in zip(y, exacta))
        xs.append(math.log((t_final - t0) / n))
        ys.append(math.log(error))
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)


def _condiciones(tabla):
    b, c, a = tabla.b, tabla.c, tabla.a
    s = len(b)
    def ac(v):
        return [sum(a[i][j] * v[j] for j in range(i)) for i in range(s)]
    def prod(u, v):
        return [x * y for x, y in zip(u, v)]
    def suma(v):
        return sum(x * y for x, y in zip(b, v))
    uno = [1] * s
    c2 = prod(c, c)
    return [
        (1, suma(uno), F(1)),
        (2, suma(c), F(1, 2)),
        (3, suma(c2), F(1, 3)),
        (3, suma(ac(c)), F(1, 6)),
        (4, suma(prod(c2, c)), F(1, 4)),
        (4, suma(prod(c, ac(c))), F(1, 8)),
        (4, suma(ac(c2)), F(1, 12)),
        (4, suma(ac(ac(c))), F(1, 24)),
    ]


def orden_teorico(tabla):
    orden = 4
    for p, valor, objetivo in _condiciones(tabla):
        if valor != objetivo:
            orden = min(orden, p - 1)
    return orden


def richardson(tabla, f, t0, y0, t_final, n, p):
    grueso = integrar(tabla, f, t0, y0, t_final, n)[-1][1]
    fino = integrar(tabla, f, t0, y0, t_final, 2 * n)[-1][1]
    factor = 2 ** p - 1
    mejorado = tuple(b + (b - a) / factor for a, b in zip(grueso, fino))
    error = max(abs(b - a) for a, b in zip(grueso, fino)) / factor
    return mejorado, error


def evento(tabla, f, t0, y0, h, g, t_max, tol=1e-12):
    t, y = t0, tuple(y0)
    while t < t_max:
        y_nuevo = paso(tabla, f, t, y, h)
        if g(t, y) * g(t + h, y_nuevo) <= 0 and g(t, y) != 0:
            lo, hi = 0.0, h
            while hi - lo > tol:
                m = (lo + hi) / 2
                if g(t, y) * g(t + m, paso(tabla, f, t, y, m)) <= 0:
                    hi = m
                else:
                    lo = m
            s = (lo + hi) / 2
            return t + s, paso(tabla, f, t, y, s)
        t, y = t + h, y_nuevo
    return None

TABLAS = [EULER, HEUN, PUNTO_MEDIO, RK4, RK38]
print(comprobar(validar, paso, integrar, orden_medido, orden_teorico, richardson, evento, TABLAS))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **La tabla es el método.** `paso` no sabe qué método está ejecutando: las cinco tablas pasan por el mismo código. Añadir un método es escribir una tabla, y compararlos es un bucle. Así están construidas las bibliotecas reales: `solve_ivp` de SciPy guarda sus métodos de Runge-Kutta como tablas de coeficientes y un único bucle de paso.
- **Las fracciones como banco de pruebas.** El mismo `paso` que integra con `float` comprueba con `Fraction` que un paso de RK4 sobre y′ = −y es exactamente el polinomio de Taylor de grado 4, sin ninguna tolerancia. Cuando una prueba exacta falla, el fallo está en la tabla o en el código, no en el redondeo.
- **Orden medido frente a orden teórico.** Las condiciones de la etapa 4 dicen que RK4 es de orden 4; la recta log-log de la etapa 3 lo confirma con 4,01. Las dos cosas hacen falta: la teoría dice qué esperar, y la medida detecta errores de código (una tabla mal copiada da un orden medido más bajo) y avisa de cuándo la teoría deja de aplicarse, por ejemplo si f no es suficientemente derivable.
- **El coste, en evaluaciones de f.** Para llegar a un error de 10⁻⁶ en el RC de referencia en t = 1, Euler necesita unos 900.000 pasos (otras tantas evaluaciones), Heun unos 560 pasos (1.120 evaluaciones) y RK4, 12 pasos (48 evaluaciones). Las pruebas cuentan las evaluaciones con un envoltorio de f; es la medida que importa cuando f es un circuito de mil nudos o un modelo químico, y la que usará el capítulo 15 para comparar el paso fijo con el adaptativo.
- **Richardson no es gratis.** Cuesta una integración y media de más (la de n pasos sobre la de 2n), pero da algo que ningún método de paso fijo da solo: una estimación del error sin conocer la solución.
- **Eventos con la precisión del método.** La bisección vuelve a dar un paso desde el principio del intervalo en cada prueba, así que el instante del cruce tiene el error de RK4, no el de una interpolación lineal. Con h = 0,05, el instante de los 2/3 sale con un error de 6·10⁻⁸ s.
