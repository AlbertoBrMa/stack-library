# Proyecto: diferenciación automática

Las derivadas de los capítulos 5 a 8 se calculaban de dos formas: a mano, con las reglas del capítulo 6, o con una diferencia finita, que pierde la mitad de las cifras por el compromiso entre truncamiento y redondeo del capítulo 5. Un programa que entrena una red neuronal necesita las derivadas de una función con millones de parámetros, millones de veces, y exactas: ninguna de las dos formas sirve. Lo que usan PyTorch, JAX o TensorFlow es una tercera vía, la **diferenciación automática**: el programa calcula la función como siempre, operación a operación, y a la vez aplica a cada operación la regla de derivación que le toca, con números, no con fórmulas. El resultado es la derivada exacta salvo el redondeo de la última cifra, con un coste de unas pocas veces el de la propia función.

Vas a programar sus dos variantes. El **modo directo** con **números duales**: una clase `Dual` que lleva a la vez un valor y su derivada, y que hace que cualquier función de Python escrita con `+`, `*`, `exp`… devuelva su derivada sin cambiar una línea. Y el **modo inverso**: una clase `Var` que, al calcular, apunta en un grafo de qué depende cada resultado y, con `backward()`, recorre el grafo de la salida hacia las entradas aplicando la regla de la cadena. Es la retropropagación (*backpropagation*) de las redes neuronales, y da el gradiente respecto de **todas** las entradas en una sola pasada. Repasa antes las reglas del producto, del cociente y de la cadena (capítulo 6) y la derivada numérica centrada (capítulo 5), que usarás para comprobar. El capítulo 26 reutiliza lo que escribas aquí para ajustar un modelo a medidas.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`math`).

## Qué vas a construir

Dos clases y siete funciones. El uso final:

```py
print(derivada(lambda t: 5 * (1 - exp(-t)), 0.5))        # 3.032653298563167 = 5·e^(−0,5)
x = Dual(1.5, 1.0)
y = sin(x * x)
print(y.valor, y.derivada)                               # sin(2,25) y 2·1,5·cos(2,25)

a, b = Var(2.0), Var(3.0)
f = a * b + sin(a)
f.backward()
print(a.grad, b.grad)                                    # 3 + cos 2 = 2,584…  y  2.0
print(gradiente(lambda x, y: x * y + sin(x), 2.0, 3.0))  # (6.909…, [2.584…, 2.0])
```

- `Dual(valor, derivada=0.0)`: número dual. Atributos `valor` y `derivada`, siempre `float`. Admite `+`, `-`, `*`, `/`, `**` y el signo menos, con otro `Dual` o con un número a cualquiera de los dos lados (`2 * x`, `x / 3`, `1 - x`, `x ** 2`, `2 ** x`, `x ** x`).
- `exp`, `log`, `sin`, `cos`, `sqrt`: funciones que aceptan un número (y devuelven lo mismo que `math`), un `Dual` o un `Var`.
- `derivada(f, x) -> float`: f′(x) en modo directo.
- `Var(valor)`: nodo del grafo. Atributos `valor`, `grad` (0.0 al crearlo) y `padres`. Los mismos operadores que `Dual`, con `Var` o con números (no hace falta mezclar `Var` con `Dual`).
- `Var.backward()`: deja en el `grad` de cada nodo del que depende la salida la derivada de la salida respecto de ese nodo. Llamarlo dos veces da el mismo resultado (no acumula entre llamadas). Tiene que funcionar con grafos de decenas de miles de operaciones.
- `gradiente(f, *valores) -> (valor, lista de derivadas parciales)`, en modo inverso.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(Dual, derivada, Var, gradiente, exp, log, sin, cos, sqrt)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una pieza, pasa cualquier cosa en su lugar y las pruebas fallarán al llegar a ella. Comparan con las derivadas exactas, con una tolerancia relativa de 10⁻¹², o con la derivada centrada (tolerancia de 10⁻⁸, porque la centrada solo tiene unas 10 cifras buenas).

```python
import math
import random


def comprobar(Dual, derivada, Var, gradiente, exp, log, sin, cos, sqrt):
    def cerca(a, b, tol=1e-12):
        return abs(a - b) <= tol * max(1.0, abs(b))

    def centrada(f, x, h=1e-5):
        return (f(x + h) - f(x - h)) / (2 * h)

    # Etapa 1: aritmética de números duales
    x = Dual(3.0, 1.0)
    p = 3 * x * x - 5 * x + 7
    assert (p.valor, p.derivada) == (19.0, 13.0)
    assert ((x + 2).valor, (2 + x).derivada, (x - 1).valor, (1 - x).derivada) == (5.0, 1.0, 2.0, -1.0)
    assert ((-x).valor, (-x).derivada) == (-3.0, -1.0)
    q = Dual(0.5, 1.0) / (1 + Dual(0.5, 1.0) * Dual(0.5, 1.0))
    assert cerca(q.valor, 0.4) and cerca(q.derivada, 0.48)
    r = 10 / x
    assert cerca(r.valor, 10 / 3) and cerca(r.derivada, -10 / 9)
    assert isinstance(Dual(2, 0).valor, float) and Dual(2).derivada == 0.0

    # Etapa 2: funciones elementales y derivada
    assert exp(1.0) == math.exp(1.0) and sin(0.5) == math.sin(0.5) and log(2.0) == math.log(2.0)
    assert cerca(derivada(lambda t: 5 * (1 - exp(-t)), 0.5), 5 * math.exp(-0.5))
    assert derivada(lambda t: t ** 3, 2.0) == 12.0
    assert cerca(derivada(sqrt, 4.0), 0.25) and cerca(derivada(lambda t: t ** 0.5, 4.0), 0.25)
    assert cerca(derivada(lambda t: 2 ** t, 3.0), 8 * math.log(2))
    assert cerca(derivada(lambda t: t ** t, 2.0), 4 * (math.log(2) + 1))
    assert cerca(derivada(lambda t: sin(t) * cos(t), 0.3), math.cos(0.6))
    exacta = (math.cos(1.1) / (math.sin(1.1) + 2) / math.sqrt(1.1)
              - math.log(math.sin(1.1) + 2) / (2 * 1.1 ** 1.5))
    assert cerca(derivada(lambda t: log(sin(t) + 2) / sqrt(t), 1.1), exacta)
    raro = lambda t: exp(sin(3 * t)) / (1 + t ** 2) - log(1 + t * t) * cos(t) ** 3
    raro_f = lambda t: (math.exp(math.sin(3 * t)) / (1 + t ** 2)
                        - math.log(1 + t * t) * math.cos(t) ** 3)
    for t in (-1.3, 0.2, 2.7):
        assert cerca(derivada(raro, t), centrada(raro_f, t), 1e-8)

    # Etapa 3: el grafo y la pasada hacia atrás
    a, b = Var(3.0), Var(2.0)
    z = a * b + a
    z.backward()
    assert (z.valor, a.grad, b.grad) == (9.0, 3.0, 3.0)
    z.backward()
    assert (a.grad, b.grad) == (3.0, 3.0), "backward() no debe acumular entre llamadas"
    c = Var(3.0)
    cubo = c * c * c
    cubo.backward()
    assert c.grad == 27.0
    u, w = Var(6.0), Var(4.0)
    cociente = (2 - u / w) * 3 + 1 / w
    cociente.backward()
    assert cerca(u.grad, -0.75) and cerca(w.grad, 3 * 6 / 16 - 1 / 16)
    larga = s = Var(0.5)
    for _ in range(50000):
        s = s * 1.0 + 0.0
    s.backward()
    assert larga.grad == 1.0

    # Etapa 4: funciones elementales en el grafo y gradiente
    valor, (gx, gy) = gradiente(lambda x, y: x * y + sin(x), 2.0, 3.0)
    assert cerca(valor, 6 + math.sin(2)) and cerca(gx, 3 + math.cos(2)) and gy == 2.0
    valor, grad = gradiente(lambda x, y: x ** y + sqrt(x) * log(y) - exp(-x / y), 1.5, 2.5)
    for i in range(2):
        def parcial(t, i=i):
            args = [1.5, 2.5]
            args[i] = t
            return args[0] ** args[1] + sqrt(args[0]) * log(args[1]) - exp(-args[0] / args[1])
        assert cerca(grad[i], derivada(parcial, [1.5, 2.5][i]))
    rng = random.Random(2026)
    medidas = [(k / 10, 5 * (1 - math.exp(-k / 10))) for k in range(30)]
    perdida = lambda A, tau: sum((v - A * (1 - exp(-t / tau))) ** 2 for t, v in medidas)
    _, (dA, dtau) = gradiente(perdida, 5.0, 1.0)
    assert abs(dA) < 1e-12 and abs(dtau) < 1e-12, "en los parámetros verdaderos el gradiente es 0"
    A, tau = rng.uniform(3, 6), rng.uniform(0.5, 2)
    _, (dA, dtau) = gradiente(perdida, A, tau)
    assert cerca(dA, derivada(lambda t: perdida(t, tau), A), 1e-10)
    assert cerca(dtau, derivada(lambda t: perdida(A, t), tau), 1e-10)
    return "todas las pruebas superadas"
```

Algunas pruebas merecen una explicación. En la etapa 1, el polinomio 3x² − 5x + 7 en x = 3 vale 19 y su derivada 6x − 5 vale 13, y deben salir **exactos**: con duales no hay truncamiento. En la etapa 2, `raro` mezcla todas las funciones, y la comparación con la centrada caza cualquier regla mal escrita. En la etapa 3, `2 - u/w` multiplicado por 3 más `1/w` prueba las constantes a los dos lados y el cociente entre dos `Var` (∂/∂u = −3/w y ∂/∂w = 3u/w² − 1/w²); `c * c * c` prueba que un nodo usado varias veces acumula los caminos; y la cadena de 50.000 multiplicaciones prueba que `backward()` no es recursivo (Python corta la recursión a unos 1000 niveles). En la etapa 4, las medidas de la carga del RC de referencia (sin ruido) dan una pérdida cuadrática mínima, con gradiente cero, en A = 5 V y τ = 1 s; con parámetros al azar, el gradiente del modo inverso tiene que coincidir con el del modo directo variable a variable.

## Etapa 1: números duales

Un número dual es un par a + b·ε, donde ε es un número «infinitesimal» con una sola regla: **ε² = 0** (sin ser ε = 0). Se suman componente a componente y se multiplican como polinomios, tirando el ε²:

(a + b·ε)·(c + d·ε) = a·c + (a·d + b·c)·ε + b·d·ε² = a·c + (a·d + b·c)·ε

Fíjate en la parte de ε: a·d + b·c. Si a y c son los valores de dos funciones y b y d sus derivadas, es la **regla del producto**. Esa es toda la idea: si empiezas con x + 1·ε (el valor de x y su derivada respecto de x, que es 1) y haces las cuentas con duales, en cada paso la parte real es el valor de la expresión y la parte de ε, su derivada. No hay límite, ni h, ni redondeo extra: la regla de derivación está escondida en la aritmética.

![Diagrama de bloques del modo directo para y = sin(x²) en x = 1,5. La primera caja, azul, es x con Dual(1,5; 1), la semilla dx/dx = 1. Una flecha lleva a la segunda caja, u = x², con Dual(2,25; 3), cuya derivada es 2·1,5·1. Otra flecha lleva a la tercera, amarilla, y = sin u, con Dual(0,778; −1,885), cuya derivada es cos(2,25)·3. Debajo: cada operación calcula su valor y, con la regla de la cadena, su derivada; el resultado es dy/dx = 2x·cos x² = −1,885 en x = 1,5.](figures/09-dual-forward.svg "Modo directo: el par (valor, derivada) viaja hacia delante con el cálculo")

Escribe la clase `Dual` con sus operadores. La suma suma las dos partes; la resta y el signo menos, igual; el producto, como arriba. Para el cociente, aplica la regla del cociente del capítulo 6 a las partes de ε: (a + b·ε)/(c + d·ε) = a/c + ((b·c − a·d)/c²)·ε. Un número suelto k es el dual k + 0·ε: una constante tiene derivada cero.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo consigo que funcionen 2 * x y 1 - x?</summary>

Con `2 * x`, Python prueba primero `int.__mul__(2, x)`, que no sabe qué es un `Dual` y devuelve `NotImplemented`; entonces prueba `x.__rmul__(2)`, el operador «reflejado». Tienes que definir `__radd__`, `__rsub__`, `__rmul__`, `__rtruediv__` y `__rpow__`. La suma y el producto son conmutativos, así que `__radd__ = __add__` vale; la resta y el cociente no: `1 - x` es `x.__rsub__(1)`, y tiene que calcular 1 − x, no x − 1. Lo más limpio es un método auxiliar que convierta un número en `Dual(k, 0.0)` y deje pasar los `Dual`, y usarlo al principio de cada operador.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué funciona con funciones que no son polinomios?</summary>

Porque las funciones de Python que derivas son, al final, una secuencia de operaciones con `+`, `*`, `/`… Si cada operación propaga bien la derivada, la composición entera la propaga bien: es la regla de la cadena aplicada paso a paso. Con un `if` dentro de la función también funciona (se deriva la rama que se ejecute), salvo en el punto exacto en que cambia la rama, donde la función puede no ser derivable (la esquina de `abs` del capítulo 5).
</details>

## Etapa 2: funciones elementales y potencias

Para una función f cualquiera, la regla de la cadena dice qué hacer con un dual:

f(a + b·ε) = f(a) + f′(a)·b·ε

El valor es f(a) y la derivada, la de fuera por la de dentro. Así que `exp(Dual(a, b))` es `Dual(e^a, e^a·b)`, `sin(Dual(a, b))` es `Dual(sin a, cos a·b)`, y así con la tabla del capítulo 6. Escribe `exp`, `log`, `sin`, `cos` y `sqrt` de forma que con un número normal devuelvan lo mismo que `math` (las necesitarás para la parte del cálculo que no se deriva) y con un `Dual` apliquen la regla.

Para las potencias hay tres casos. Con exponente numérico, x^n tiene derivada n·x^(n−1). Con base numérica, a^x = e^(x·ln a). Y con los dos duales, x^y = e^(y·ln x), que con las funciones que ya tienes sale solo. Por último, `derivada(f, x)` es una línea: evalúa f en el dual con semilla 1 y devuelve la parte de ε.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo evito escribir cinco veces el mismo código?</summary>

Las cinco funciones hacen lo mismo con dos datos distintos: la función y su derivada. Escribe una función auxiliar que reciba x, f y f′ y decida según el tipo de x: si es un número, devuelve f(x); si es un `Dual`, devuelve `Dual(f(x.valor), f′(x.valor) * x.derivada)`. Cada elemental queda en una línea, por ejemplo `sin(x)` es la auxiliar con `math.sin` y `math.cos`. En la etapa 4 añadirás a esa misma auxiliar el caso de `Var`.
</details>

<details class="ej" markdown="1">
<summary>Pista: la prueba de t ** t falla</summary>

Con `t ** t`, el exponente es un `Dual`, y la regla n·x^(n−1) no vale: trata el exponente como constante y te da t·t^(t−1) = t^t, cuando la derivada de verdad es t^t·(ln t + 1). Distingue en `__pow__` si el exponente es un `Dual` y, si lo es, calcula `exp(n * log(self))`. Y define `__rpow__` para `2 ** t`, que es `exp(t * ln 2)` con `math.log(2)`, un número.
</details>

## Etapa 3: el grafo y la pasada hacia atrás

El modo directo calcula **una** derivada por pasada: la respecto de la variable que lleva la semilla 1. Con una función de n entradas (los n pesos de un modelo), el gradiente completo cuesta n pasadas. El modo inverso lo hace al revés: primero calcula la función guardando el **grafo** de operaciones, y luego lo recorre una sola vez desde la salida hacia las entradas, repartiendo «cuánto influye cada nodo en la salida».

![Grafo de cálculo de f(x, y) = x·y + sin x en el punto (2, 3). A la izquierda, dos nodos de entrada, y (valor 3, grad 2) y x (valor 2, grad 2,584). En el centro, a = x·y (valor 6, grad 1), al que llegan flechas desde y, con la derivada local ∂a/∂y = x = 2, y desde x, con ∂a/∂x = y = 3; y b = sin x (valor 0,909, grad 1), al que llega una flecha desde x con ∂b/∂x = cos 2. A la derecha, f = a + b (valor 6,909, grad 1), al que llegan flechas desde a y desde b, las dos con derivada local 1. Debajo: el grad de x es 1·3 + 1·cos 2, la suma de los dos caminos.](figures/09-computation-graph.svg "Modo inverso: cada nodo guarda sus padres con la derivada local, y el grad baja de la salida a las entradas")

Cada `Var` guarda su valor y una tupla `padres` con pares (nodo padre, derivada local): para a = x·y, los pares son (x, y) y (y, x), porque ∂a/∂x = y y ∂a/∂y = x. El `grad` de un nodo, cuando termine `backward()`, será ∂f/∂nodo. Por la regla de la cadena, ese número es la suma, sobre todos los nodos que usan este como padre, de su `grad` por la derivada local. Para calcularlo hay que procesar cada nodo **después** de todos los que dependen de él: un **orden topológico** del grafo, recorrido al revés (el capítulo 22 de *Estructuras de datos y algoritmos* explica el orden topológico; aquí basta un recorrido en profundidad).

1. Recorre el grafo desde la salida y apunta los nodos en **postorden**: cada nodo después de todos sus padres.
2. Pon `grad = 0` en todos y `grad = 1` en la salida (∂f/∂f = 1).
3. Recorre la lista al revés, de la salida a las entradas, y en cada nodo suma a cada padre `local * nodo.grad`.

Empieza por `+`, `-`, `*` y `/`, con `Var` o con números a los dos lados. Un número no es un nodo del grafo: no hace falta guardarlo como padre, porque nadie va a pedir su derivada.

<details class="ej" markdown="1">
<summary>Pista: x * x me da grad 3 en lugar de 6 (o 2x a medias)</summary>

Cuando un nodo se usa dos veces, su `grad` recibe una contribución por cada camino: en x·x, la derivada local respecto del primer factor es x y respecto del segundo también x, y las dos se suman (2x, la regla del producto). Usa `padre.grad += local * nodo.grad`, nunca `=`. Por la misma razón hay que poner los `grad` a cero al empezar cada `backward()`: si no, la segunda llamada sumaría encima de la primera (PyTorch acumula a propósito entre llamadas, y por eso obliga a poner los gradientes a cero antes de cada paso de entrenamiento; las pruebas piden el comportamiento sin acumulación).
</details>

<details class="ej" markdown="1">
<summary>Pista: RecursionError con la cadena de 50.000 operaciones</summary>

Un recorrido en profundidad recursivo necesita un nivel de pila por nodo de la cadena, y Python lo corta hacia los 1000. Hazlo con una pila explícita de pares (nodo, terminado): al sacar un nodo sin terminar, márcalo como visto, vuelve a meterlo como terminado y mete encima sus padres sin terminar; al sacar un nodo terminado, añádelo a la lista. Como encima de él estaban sus padres, cuando sale terminado ya han salido todos, y la lista queda en postorden. Usa un `set` para los vistos: como `Var` no define `__eq__`, sus objetos se comparan y se guardan en conjuntos por identidad, que es lo que quieres.
</details>

## Etapa 4: funciones elementales en el grafo y gradiente

Añade el caso `Var` a la función auxiliar de las elementales: el resultado es una `Var` con valor f(x.valor) y un solo padre, x, con derivada local f′(x.valor). Las potencias, igual que en la etapa 2. Y escribe `gradiente(f, *valores)`: crea una `Var` nueva por cada valor, llama a f con ellas, haz `backward()` en el resultado y devuelve el valor y los `grad` de las entradas. Crear `Var` nuevas en cada llamada evita que se mezclen grafos de llamadas anteriores.

Con esto ya tienes las dos herramientas. ¿Cuándo usar cada una? Si la función tiene **pocas entradas y muchas salidas** (una curva que depende de un parámetro), el modo directo: una pasada por entrada. Si tiene **muchas entradas y una salida** (la pérdida de un modelo con millones de pesos), el modo inverso: una pasada para todo el gradiente, a cambio de guardar el grafo en memoria. Por eso el entrenamiento de redes neuronales usa el inverso.

<details class="ej" markdown="1">
<summary>Pista: la prueba de la pérdida falla por poco en el modo inverso</summary>

Si el gradiente coincide con el directo solo en 8 o 9 cifras, alguna derivada local está calculada con una diferencia finita o con una fórmula reescrita que pierde precisión. Con las reglas exactas, los dos modos hacen casi las mismas operaciones y coinciden hasta el redondeo (10⁻¹⁴ o mejor). Revisa sobre todo la división (−x/y² respecto del denominador) y la potencia con exponente numérico, que con `** 2` se usa en cada término de la pérdida.
</details>

## Para ir más allá

- **Segundas derivadas**: si `_elemental` llamara a las propias `exp`, `sin`… en lugar de a las de `math`, un `Dual` cuyo valor y derivada fuesen a su vez `Dual` daría la segunda derivada (duales anidados). Prueba a generalizar la clase para que acepte cualquier tipo numérico en sus dos partes.
- **Comparar costes**: cuenta las operaciones que hace cada modo para el gradiente de la suma de n términos x_i·sin(x_i) con n = 10, 100 y 1000. El directo necesita n pasadas; el inverso, una ida y una vuelta. Mide también la memoria del grafo con `sys.getsizeof` o contando nodos.
- **Más funciones**: `tanh` (la activación clásica de las redes neuronales), `abs` y una `relu` con el convenio de derivada 0 en la esquina, y comparaciones (`<`, `>`) por el valor, para que funcionen los `if` y `max`.
- **Descenso de gradiente**: con `gradiente`, minimiza la pérdida de la etapa 4 partiendo de A = 4 y τ = 0,5, con pasos de la forma θ ← θ − η·∇f. Es el principio del capítulo 26, donde lo harás con medidas con ruido y verás por qué conviene Gauss-Newton.
- **Un grafo con vectores**: las bibliotecas no crean un nodo por número, sino por operación sobre matrices enteras, con derivadas locales que son matrices (lo verás en *Álgebra lineal*). Reescribe `Var` para que su valor sea una lista y la derivada de una suma o un producto elemento a elemento se propague de una vez.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import math


def _valor(x):
    return x.valor if isinstance(x, (Dual, Var)) else x


class Dual:
    """Número dual valor + derivada·ε, con ε² = 0: lleva f(x) y f′(x) a la vez."""

    def __init__(self, valor, derivada=0.0):
        self.valor = float(valor)
        self.derivada = float(derivada)

    def __repr__(self):
        return f"Dual({self.valor!r}, {self.derivada!r})"

    @staticmethod
    def _dual(x):
        return x if isinstance(x, Dual) else Dual(x, 0.0)

    def __add__(self, otro):
        otro = Dual._dual(otro)
        return Dual(self.valor + otro.valor, self.derivada + otro.derivada)

    __radd__ = __add__

    def __neg__(self):
        return Dual(-self.valor, -self.derivada)

    def __sub__(self, otro):
        return self + (-Dual._dual(otro))

    def __rsub__(self, otro):
        return Dual._dual(otro) + (-self)

    def __mul__(self, otro):
        otro = Dual._dual(otro)
        return Dual(self.valor * otro.valor,
                    self.derivada * otro.valor + self.valor * otro.derivada)

    __rmul__ = __mul__

    def __truediv__(self, otro):
        otro = Dual._dual(otro)
        return Dual(self.valor / otro.valor,
                    (self.derivada * otro.valor - self.valor * otro.derivada) / otro.valor ** 2)

    def __rtruediv__(self, otro):
        return Dual._dual(otro) / self

    def __pow__(self, n):
        if isinstance(n, Dual):
            return exp(n * log(self))
        return Dual(self.valor ** n, n * self.valor ** (n - 1) * self.derivada)

    def __rpow__(self, base):
        return exp(self * math.log(base))


class Var:
    """Nodo del grafo de cálculo: guarda su valor, sus padres con la derivada local y su grad."""

    def __init__(self, valor, padres=()):
        self.valor = float(valor)
        self.padres = padres            # tuplas (Var, ∂este/∂padre)
        self.grad = 0.0

    def __repr__(self):
        return f"Var({self.valor!r}, grad={self.grad!r})"

    def __add__(self, otro):
        if isinstance(otro, Var):
            return Var(self.valor + otro.valor, ((self, 1.0), (otro, 1.0)))
        return Var(self.valor + otro, ((self, 1.0),))

    __radd__ = __add__

    def __neg__(self):
        return Var(-self.valor, ((self, -1.0),))

    def __sub__(self, otro):
        return self + (-otro)

    def __rsub__(self, otro):
        return (-self) + otro

    def __mul__(self, otro):
        if isinstance(otro, Var):
            return Var(self.valor * otro.valor, ((self, otro.valor), (otro, self.valor)))
        return Var(self.valor * otro, ((self, otro),))

    __rmul__ = __mul__

    def __truediv__(self, otro):
        if isinstance(otro, Var):
            return self * otro ** -1
        return self * (1 / otro)

    def __rtruediv__(self, otro):
        return otro * self ** -1

    def __pow__(self, n):
        if isinstance(n, Var):
            return exp(n * log(self))
        return Var(self.valor ** n, ((self, n * self.valor ** (n - 1)),))

    def __rpow__(self, base):
        return exp(self * math.log(base))

    def backward(self):
        """Pone grad = ∂self/∂nodo en todos los nodos de los que depende self."""
        orden, vistos, pila = [], set(), [(self, False)]
        while pila:                              # recorrido en profundidad sin recursión
            nodo, terminado = pila.pop()
            if terminado:
                orden.append(nodo)
            elif nodo not in vistos:
                vistos.add(nodo)
                pila.append((nodo, True))
                pila.extend((padre, False) for padre, _ in nodo.padres)
        for nodo in orden:
            nodo.grad = 0.0
        self.grad = 1.0
        for nodo in reversed(orden):             # de la salida hacia las entradas
            for padre, local in nodo.padres:
                padre.grad += local * nodo.grad


def _elemental(x, f, df):
    if isinstance(x, Dual):
        return Dual(f(x.valor), df(x.valor) * x.derivada)
    if isinstance(x, Var):
        return Var(f(x.valor), ((x, df(x.valor)),))
    return f(x)


def exp(x):
    return _elemental(x, math.exp, math.exp)


def log(x):
    return _elemental(x, math.log, lambda v: 1 / v)


def sin(x):
    return _elemental(x, math.sin, math.cos)


def cos(x):
    return _elemental(x, math.cos, lambda v: -math.sin(v))


def sqrt(x):
    return _elemental(x, math.sqrt, lambda v: 0.5 / math.sqrt(v))


def derivada(f, x):
    """f′(x) en modo directo: una pasada con la semilla Dual(x, 1)."""
    return f(Dual(x, 1.0)).derivada


def gradiente(f, *valores):
    """Valor de f y lista de sus derivadas parciales, en modo inverso (una pasada hacia atrás)."""
    entradas = [Var(v) for v in valores]
    salida = f(*entradas)
    salida.backward()
    return salida.valor, [x.grad for x in entradas]


print(comprobar(Dual, derivada, Var, gradiente, exp, log, sin, cos, sqrt))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **`float()` en los constructores.** Las pruebas exigen que `valor` y `derivada` sean siempre `float`. Convertir al crear el objeto evita sorpresas más adelante: con enteros, `x ** n` con n grande se calcularía con enteros de precisión ilimitada (lento y distinto de `math`), y una función que espere coma flotante recibiría un `int`.
- **Una sola auxiliar para las elementales.** `_elemental` es el único sitio donde se aplica la regla de la cadena a una función: los dos modos comparten la misma tabla de derivadas (la del capítulo 6). Añadir una función nueva es añadir una línea.
- **La división de `Var` reutiliza la potencia.** `x / y` se calcula como `x * y ** -1`, con lo que la regla del cociente no aparece escrita: sale del producto y de la potencia. Cuesta un nodo más que escribir el cociente directamente, a cambio de menos código que pueda estar mal.
- **El orden topológico.** El bucle de `backward` es un recorrido en profundidad iterativo en postorden: cada nodo se añade a `orden` cuando ya se han añadido todos sus padres, así que, recorrida al revés, la lista visita cada nodo antes que a sus padres, y cuando un nodo reparte su `grad`, este ya está completo.
- **Qué no se ha hecho.** No se mezclan `Dual` y `Var`, no hay comparaciones, y `sqrt` y `log` en 0 lanzan `ZeroDivisionError` o `ValueError`, como `math` (allí la función no es derivable o no existe). Las bibliotecas reales tienen convenios para esos puntos (la ReLU del capítulo 5).
- **Exactitud.** Las derivadas salen con el error de redondeo de las propias operaciones, unas pocas unidades en la última cifra: lo que la derivada numérica del capítulo 5 no conseguía ni con el paso óptimo. La única aproximación es la de la coma flotante.
