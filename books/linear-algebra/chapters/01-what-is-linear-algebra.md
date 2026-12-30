# Qué es el álgebra lineal

En el capítulo 9 de *Circuitos* resolviste un puente de resistencias escribiendo una ecuación por nodo y dejando que un bucle de Python hiciera el resto. Aquel bucle, la eliminación gaussiana, apareció entonces como una herramienta de paso: lo justo para sacar tres tensiones. Este libro va a por lo que había debajo. Porque ese mismo esquema, unas incógnitas que solo aparecen multiplicadas por números y sumadas, sale en sitios que no tienen nada que ver con un circuito: en el ajuste de una recta a unas medidas, en el giro de un dibujo en la pantalla, en cada capa de una red neuronal y en el algoritmo que ordenaba los resultados de un buscador. Todos son **álgebra lineal**, y todos se resuelven con las mismas ideas.

Este capítulo no demuestra nada todavía. Te enseña esos cinco problemas con números, te dice qué significa exactamente «lineal» (una propiedad que se puede comprobar con el ordenador) y por qué hasta los problemas que no son lineales acaban resueltos como una cadena de problemas lineales. Termina con el mapa del libro y con un ejemplo que lo resume todo: el puente con un diodo, resuelto como lo resuelve SPICE.

## El puente, otra vez

El **puente de referencia** de este libro es el del capítulo 9 de *Circuitos*: una pila de 9 V con 100 Ω de resistencia interna alimenta el nodo t; de t bajan dos ramas a masa, R1 = 1 kΩ hasta el nodo a y R2 = 2,2 kΩ de a a masa, y R3 = 2,2 kΩ hasta el nodo b y R4 = 1 kΩ de b a masa; entre a y b, R5 = 4,7 kΩ. Las incógnitas son las tensiones Vt, Va y Vb respecto a masa, y la ley de las corrientes en cada nodo da tres ecuaciones. Con conductancias (G = 1/R), el sistema se escribe «por inspección»: en la diagonal, la suma de las conductancias que tocan el nodo; fuera de ella, menos la conductancia que une los dos nodos; a la derecha, la corriente que entra desde la pila, 9 V/100 Ω:

```text
 ⎡ Gs + G1 + G3    −G1             −G3          ⎤   ⎡ Vt ⎤   ⎡ 9·Gs ⎤
 ⎢ −G1             G1 + G2 + G5    −G5          ⎥ · ⎢ Va ⎥ = ⎢  0   ⎥
 ⎣ −G3             −G5             G3 + G4 + G5 ⎦   ⎣ Vb ⎦   ⎣  0   ⎦
```

con Gs = 1/100 S (la resistencia interna de la pila), G1 = 1/1000 S, G2 = 1/2200 S, y así con las demás.

Es la forma **G·v = i**: una tabla de números (la **matriz** G) por una lista de incógnitas (el **vector** v) igual a otra lista de números conocidos. Para resolverlo, usa la función `resolver` del capítulo 9 de *Circuitos*, tal cual, con fracciones exactas. En el capítulo 5 la desmontarás pieza a pieza; de momento basta con saber que hace la eliminación gaussiana:

```python
from fractions import Fraction


def resolver(A, b):
    """Resuelve A·x = b por eliminación gaussiana con fracciones exactas (Circuitos, cap. 9)."""
    n = len(A)
    M = [[Fraction(v) for v in fila] + [Fraction(bi)] for fila, bi in zip(A, b)]
    for k in range(n):
        p = next((i for i in range(k, n) if M[i][k] != 0), None)
        if p is None:
            raise ValueError("matriz singular: el sistema no tiene solución única")
        M[k], M[p] = M[p], M[k]
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            for j in range(k, n + 1):
                M[i][j] -= f * M[k][j]
    x = [Fraction(0)] * n
    for i in reversed(range(n)):
        resto = sum(M[i][j] * x[j] for j in range(i + 1, n))
        x[i] = (M[i][n] - resto) / M[i][i]
    return x


def g(r):
    return Fraction(1, r)


G = [[g(100) + g(1000) + g(2200), -g(1000), -g(2200)],
     [-g(1000), g(1000) + g(2200) + g(4700), -g(4700)],
     [-g(2200), -g(4700), g(2200) + g(1000) + g(4700)]]
pila = [Fraction(9, 100), 0, 0]
v = resolver(G, pila)
print(v)  # => [Fraction(972, 115), Fraction(627, 115), Fraction(3, 1)]
print([round(float(x), 4) for x in v])  # => [8.4522, 5.4522, 3.0]
```

Vt = 972/115 ≈ 8,4522 V, Va = 627/115 ≈ 5,4522 V y Vb = 3 V exactos. Son los valores de *Circuitos*, y serán los mismos en todo el libro: los capítulos 5 a 9 vuelven a este puente para enseñar la eliminación, la factorización LU, el determinante, el condicionamiento y un simulador de circuitos completo.

Comprobar una solución es mucho más barato que encontrarla: basta con multiplicar la matriz por el vector y ver si sale el lado derecho. Esa multiplicación es la operación central del libro, así que conviene tenerla a mano. Cada fila de la matriz, multiplicada término a término por el vector y sumada, da un número del resultado:

```python
def mat_vec(A, x):
    """A·x: cada fila de A, multiplicada término a término por x y sumada."""
    return [sum(a * xj for a, xj in zip(fila, x)) for fila in A]


print(mat_vec(G, v) == pila)  # => True
```

En el código, como en todo Python, los índices empiezan en 0: `G[0][1]` es el elemento de la primera fila y la segunda columna. En el texto se cuenta desde 1, como en cualquier libro de matemáticas: ese mismo elemento es g₁₂. Es la única traducción que tendrás que hacer de cabeza.

## Lo mismo en otros cuatro sitios

### Calibrar un sensor

Un sensor de temperatura da una tensión que sube en línea recta con la temperatura: v = a + b·T. No conoces a ni b (cada unidad sale de fábrica un poco distinta), así que lo calibras: lo metes en un baño a 10 °C y lee 0,512 V; a 90 °C, 1,318 V. Cada medida es una ecuación con dos incógnitas:

```text
 a + 10·b = 0,512
 a + 90·b = 1,318
```

Es otro sistema A·x = b, ahora de 2 por 2, con las incógnitas a y b en el vector x:

```python
calibrado = resolver([[1, 10], [1, 90]], [Fraction("0.512"), Fraction("1.318")])
print([float(c) for c in calibrado])  # => [0.41125, 0.010075]
```

El sensor tiene 0,411 V de desplazamiento y 10,075 mV/°C de pendiente. Lo interesante viene cuando, para que el ruido de las medidas pese menos, tomas veinte medidas en lugar de dos: veinte ecuaciones con dos incógnitas, que no se cumplen todas a la vez porque cada medida tiene su error. No hay solución; hay una **mejor aproximación**, la de mínimos cuadrados, que es una proyección (capítulos 12 y 13) y el problema de calibración de una Pt100 que resolverás en el capítulo 14. *Cálculo* llegó a lo mismo por el camino de las derivadas (capítulo 22) y a su versión no lineal en el capítulo 26; aquí verás la geometría que hay detrás.

### Girar un dibujo en la pantalla

Un juego gira la nave del jugador 30° cada vez que pulsas una tecla. Cada vértice (x, y) del dibujo pasa a

```text
 x′ = cos 30°·x − sen 30°·y
 y′ = sen 30°·x + cos 30°·y
```

Las coordenadas nuevas son, otra vez, sumas de las viejas multiplicadas por números fijos. Esos cuatro números forman una matriz de 2 por 2, y girar es multiplicar esa matriz por cada vértice:

```python
import math

c, s = math.cos(math.radians(30)), math.sin(math.radians(30))
giro = [[c, -s], [s, c]]
nave = [(2.0, 0.0), (-1.0, 1.0), (-1.0, -1.0)]
girada = [mat_vec(giro, p) for p in nave]
print([[round(x, 3) for x in p] for p in girada])  # => [[1.732, 1.0], [-1.366, 0.366], [-0.366, -1.366]]
```

El capítulo 3 hace de esta idea el centro de todo: una matriz **es** una transformación del plano o del espacio (giro, escalado, cizalla, reflexión, proyección), y encadenar transformaciones es multiplicar matrices. Las tarjetas gráficas hacen exactamente esto con millones de vértices por fotograma.

### Una capa de una red neuronal

Una red neuronal está hecha de capas, y cada capa hace la misma cuenta: multiplica las entradas por una tabla de **pesos**, suma un vector de **sesgos** y aplica a cada resultado una función sencilla, por ejemplo la ReLU, max(0, z), que ya salió en el capítulo 5 de *Cálculo*. Con tres entradas y dos salidas:

```python
W = [[0.5, -1.0, 0.25],
     [2.0, 0.0, -0.5]]
sesgo = [0.1, -2.5]
entrada = [2.0, 1.0, 4.0]
z = [zi + bi for zi, bi in zip(mat_vec(W, entrada), sesgo)]
print(z, [max(0.0, zi) for zi in z])  # => [1.1, -0.5] [1.1, 0.0]
```

La cuenta pesada es W·x, una multiplicación de una matriz por un vector. En una red real, la matriz de una capa puede tener 4096 filas y 4096 columnas: 4096² = 16.777.216 multiplicaciones por cada entrada que pasa por la capa. Entrenar y usar estos modelos es, sobre todo, multiplicar matrices enormes, y por eso las GPU y las bibliotecas como BLAS existen: el capítulo 4 mide por qué el orden de unos bucles cambia el tiempo de una multiplicación en un factor de diez, y el capítulo 24 cuenta lo que hace numpy por debajo.

![Diagrama de una capa de red neuronal con tres entradas a la izquierda, x₁ = 2, x₂ = 1 y x₃ = 4, y dos salidas a la derecha, z₁ y z₂. Cada entrada está unida a cada salida por una línea con su peso: a z₁ llegan 0,5, −1 y 0,25; a z₂ llegan 2, 0 y −0,5. Bajo cada salida está su sesgo, 0,1 y −2,5, y su valor, z₁ = 1,1 y z₂ = −0,5; la ReLU deja z₁ en 1,1 y convierte z₂ en 0. Las líneas que llegan a z₁ forman la primera fila de la matriz W, y las que llegan a z₂, la segunda.](figures/01-neural-layer.svg "Una capa de red neuronal: cada salida es una fila de W por las entradas, más su sesgo")

### Ordenar páginas web

Cuatro páginas se enlazan así: A enlaza a B y a C, B a C, C a A, y D a C. Una idea para decidir cuál es la más importante: una página es importante si la enlazan páginas importantes, y cada página reparte su importancia a partes iguales entre las que enlaza. Si x_A es la importancia de A, la de C es x_A/2 (la mitad de lo que da A) + x_B (todo lo de B) + x_D (todo lo de D). Cada importancia es una suma de las otras multiplicadas por números fijos: un sistema lineal, con la particularidad de que el vector desconocido aparece a los dos lados, x = M·x. La forma más sencilla de buscarlo es repartir la importancia una y otra vez, empezando con todas iguales:

```python
enlaces = {"A": "BC", "B": "C", "C": "A", "D": "C"}
importancia = {p: 0.25 for p in enlaces}
for _ in range(60):
    nueva = {p: 0.0 for p in enlaces}
    for origen, destinos in enlaces.items():
        for destino in destinos:
            nueva[destino] += importancia[origen] / len(destinos)
    importancia = nueva
print({p: round(x, 4) for p, x in importancia.items()})  # => {'A': 0.4, 'B': 0.2, 'C': 0.4, 'D': 0.0}
```

A y C empatan con 0,4, B se queda con 0,2 y D, que no recibe ningún enlace, con nada. El vector que no cambia al aplicarle M es un **autovector** (capítulo 15); que el reparto repetido converja a él, y a qué velocidad, lo explican las cadenas de Markov del capítulo 18, y el proyecto del capítulo 19 lo convierte en PageRank, con lo que hace falta para que funcione en una red real: qué hacer con las páginas que no enlazan a nadie y por qué D no debería quedarse en cero.

## Qué quiere decir «lineal»

Los cinco problemas tienen la misma forma, pero «lineal» no es una forma de escribir: es una propiedad. Una función f que toma vectores y devuelve vectores es **lineal** si cumple dos cosas para cualesquiera vectores **u** y **w** y cualquier número c:

- f(**u** + **w**) = f(**u**) + f(**w**): la respuesta a una suma es la suma de las respuestas;
- f(c·**u**) = c·f(**u**): si escalas la entrada, la salida se escala igual.

Juntas se llaman **principio de superposición**, y es el mismo que usaste en el capítulo 10 de *Circuitos* para analizar un circuito con varias fuentes: la respuesta a todas las fuentes juntas es la suma de las respuestas a cada una por separado. Compruébalo en el puente. Añade una segunda fuente: un sensor que inyecta 2 mA en el nodo b. Resuelve con solo la pila, con solo el sensor y con las dos:

```python
sensor = [0, 0, Fraction(2, 1000)]
solo_pila = resolver(G, pila)
solo_sensor = resolver(G, sensor)
las_dos = resolver(G, [p + q for p, q in zip(pila, sensor)])
print([round(float(x), 4) for x in solo_sensor])  # => [0.0667, 0.1986, 1.2431]
print(las_dos == [p + q for p, q in zip(solo_pila, solo_sensor)])  # => True
print(resolver(G, [Fraction(12, 100), 0, 0]) == [x * Fraction(12, 9) for x in solo_pila])  # => True
```

La suma es exacta (con fracciones no hay redondeo que la disimule), y con una pila de 12 V en lugar de 9 todas las tensiones se multiplican por 12/9 sin volver a resolver nada. No es una casualidad de este circuito: la multiplicación de una matriz por un vector siempre es lineal. Mira la fila i de A·(**u** + **w**): es aᵢ₁·(u₁ + w₁) + aᵢ₂·(u₂ + w₂) + …, que por la propiedad distributiva de los números es (aᵢ₁·u₁ + aᵢ₂·u₂ + …) + (aᵢ₁·w₁ + aᵢ₂·w₂ + …), la fila i de A·**u** más la fila i de A·**w**. Lo mismo con c·**u**. Como resolver el puente es «deshacer» G (encontrar el v que G convierte en el i dado), la solución depende linealmente del lado derecho. El capítulo 3 demuestra el recíproco, que es la idea más útil del libro: **toda función lineal entre vectores es la multiplicación por una matriz**, y la matriz se lee mirando qué hace la función con unos pocos vectores.

Lo que no es lineal se delata enseguida:

- f(x) = x²: f(1 + 1) = 4, pero f(1) + f(1) = 2.
- f(x) = 3·x + 2, la recta de toda la vida, **no** es lineal en este sentido: f(0) = 2, y una función lineal tiene que llevar el 0 al 0 (por la segunda propiedad con c = 0). Es **afín**: lineal más una constante. La capa de la red neuronal, W·x + b, también es afín, y la ReLU que va detrás ni siquiera eso. El capítulo 3 enseña un truco, las coordenadas homogéneas, para tratar lo afín como lineal.
- Un diodo: la corriente es I_S·(e^(V/(n·V_T)) − 1). Duplicar la tensión no duplica la corriente, ni de lejos.

```python
def diodo(v, i_s=1.2e-9, n=1.75, vt=0.025852):
    return i_s * (math.exp(v / (n * vt)) - 1)


print(round(diodo(0.35) * 1e6, 2), round(diodo(0.7) * 1e3, 2))  # => 2.75 6.29
```

Con 0,35 V pasan 2,75 µA; con el doble de tensión, 0,7 V, 6,29 mA: más de dos mil veces más. Los parámetros son los del modelo del 1N4148 que usa *Electrónica analógica*.

## Por qué casi todo se linealiza

Si el mundo está lleno de diodos, transistores, motores que se saturan y redes neuronales con ReLU, ¿por qué un libro entero de lo lineal? Por la idea del capítulo 8 de *Cálculo*: **de cerca, una función suave se parece a su recta tangente**. f(x + Δx) ≈ f(x) + f′(x)·Δx, con un error que se hace despreciable frente a Δx cuando Δx es pequeño. Con varias variables y varias salidas pasa lo mismo, solo que la derivada ya no es un número sino una tabla de derivadas parciales, la **matriz jacobiana** J (capítulo 23 de *Cálculo*): F(**x** + Δ**x**) ≈ F(**x**) + J·Δ**x**. La parte que cambia, J·Δ**x**, es una matriz por un vector.

De ahí salen tres usos que verás una y otra vez:

- **Pequeña señal**: un amplificador con transistores no es lineal, pero alrededor de su punto de trabajo, para señales pequeñas, se comporta como uno lineal (capítulo 8 de *Cálculo* y capítulo 9 de *Electrónica analógica*). El análisis AC de SPICE es exactamente eso: linealiza y resuelve un sistema lineal complejo por cada frecuencia.
- **El método de Newton**: para resolver F(**x**) = **0** con F no lineal, se sustituye F por su aproximación lineal en el punto actual, se resuelve ese sistema lineal, J·Δ**x** = −F(**x**), y se repite desde el punto nuevo. En una variable era la recta tangente del capítulo 8 de *Cálculo*; el flujo de cargas del capítulo 9 de *Sistemas eléctricos de potencia* lo hace con miles de incógnitas. Cada iteración es un sistema lineal.
- **Optimizar**: el descenso de gradiente del capítulo 22 de *Cálculo* y el método de Gauss-Newton del capítulo 26 avanzan resolviendo, en cada paso, un problema lineal (a veces solo un producto, a veces un sistema de mínimos cuadrados).

Por eso el álgebra lineal es la parte de las matemáticas que más usa un ordenador: los problemas no lineales se resuelven como una sucesión de lineales, y los lineales se saben resolver bien, deprisa y con el error controlado. La sección «Con el ordenador» de este capítulo lo hace con el puente y un diodo.

## Dos formas de mirar un sistema

Antes de lanzarte a resolver sistemas grandes, conviene mirar uno pequeño de dos formas, porque las dos van a volver en todo el libro. El sistema

```text
 2x −  y = 1
  x +  y = 5
```

se puede leer **por filas**: cada ecuación es una recta en el plano (x, y), y la solución es el punto donde se cortan. O **por columnas**: escrito como x·(2, 1) + y·(−1, 1) = (1, 5), la pregunta es cuántas veces hay que tomar el vector (2, 1) y cuántas el (−1, 1) para llegar al (1, 5). La respuesta es la misma, x = 2 e y = 3, pero la imagen es otra:

![Dos gráficas, una encima de otra, del sistema 2x − y = 1, x + y = 5. Arriba, la imagen por filas: en el plano x-y, la recta 2x − y = 1, que sube con pendiente 2, y la recta x + y = 5, que baja con pendiente −1, se cortan en el punto azul (2, 3), la solución. Abajo, la imagen por columnas: las columnas de la matriz son los vectores a₁ = (2, 1), en azul, marcado con un punto, y a₂ = (−1, 1), en amarillo, dibujado desde el origen. Dos veces a₁ lleva del origen a (4, 2); desde allí, tres veces a₂ lleva a (1, 5), el vector b del lado derecho, dibujado en negro desde el origen. La solución dice cuánto hay que tomar de cada columna.](figures/01-row-column-pictures.svg "El mismo sistema por filas (rectas que se cortan) y por columnas (combinar vectores hasta llegar al lado derecho)")


```python
A = [[2, -1], [1, 1]]
sol_x, sol_y = resolver(A, [1, 5])
col1, col2 = [fila[0] for fila in A], [fila[1] for fila in A]
llegada = [sol_x * a + sol_y * b for a, b in zip(col1, col2)]
print(sol_x, sol_y, llegada == [1, 5])  # => 2 3 True
```

La imagen por filas es la que se aprende en el instituto, y sirve para ver cuántas soluciones hay. Dos rectas del plano pueden cortarse en un punto (una solución), ser paralelas (ninguna) o ser la misma recta (infinitas). Con tres incógnitas son planos en el espacio, y con n, «hiperplanos» que ya no se pueden dibujar.

La imagen por columnas es la que generaliza bien, y la que usa casi todo el libro: A·**x** es una **combinación** de las columnas de A, con los números de **x** como pesos. Resolver A·**x** = **b** es preguntar si **b** se puede fabricar con las columnas y con qué receta. Ninguna solución significa que **b** queda fuera de lo que las columnas pueden fabricar; infinitas, que hay columnas que sobran porque se fabrican con las otras. Esas dos ideas, lo que se puede alcanzar y lo que sobra, son el **espacio columna** y el **espacio nulo** del capítulo 11. Un ejemplo de cada caso, con la `resolver` de antes:

```python
for nombre, A, b in (("paralelas", [[1, 1], [2, 2]], [5, 7]),
                     ("la misma", [[1, 1], [2, 2]], [5, 10])):
    try:
        resolver(A, b)
    except ValueError as e:
        print(nombre, "->", e)
```

```text
paralelas -> matriz singular: el sistema no tiene solución única
la misma -> matriz singular: el sistema no tiene solución única
```

`resolver` ve lo mismo en los dos: la segunda columna es igual que la primera, así que la matriz es **singular** y no puede dar una solución única. No distingue entre «ninguna» e «infinitas», porque eso depende del lado derecho: x + y = 5 y 2x + 2y = 7 son rectas paralelas, y x + y = 5 y 2x + 2y = 10, la misma recta. En el circuito, una matriz singular era un nodo flotante, sin camino a masa (capítulo 9 de *Circuitos*), y el capítulo 11 vuelve a él con las herramientas para decir cuál de los dos casos es.

## Mapa del libro

El libro tiene cinco partes:

![Diagrama de bloques del libro con cinco cajas. Arriba, la parte I, «Vectores y matrices», capítulos 1 a 4. Una flecha baja a la parte II, «Sistemas de ecuaciones», capítulos 5 a 9. De ella salen dos flechas a dos cajas en paralelo: la parte III, «Espacios vectoriales», capítulos 10 a 14, a la izquierda, y la parte IV, «Autovalores», capítulos 15 a 19, a la derecha; una flecha va de la III a la IV, porque las matrices simétricas usan la ortogonalidad. Las dos llevan a la parte V, «La SVD y la práctica», capítulos 20 a 24, abajo.](figures/01-linear-algebra-map.svg "Las cinco partes del libro y de qué depende cada una")

- **I. Vectores y matrices** (capítulos 1–4). Vectores como flechas y como listas, el producto escalar y lo que mide (capítulo 2), las matrices como transformaciones del plano (capítulo 3) y el producto de matrices por dentro, con su coste y su relación con la caché (capítulo 4).
- **II. Sistemas de ecuaciones** (5–9). La eliminación gaussiana con pivoteo, la factorización LU, la inversa y el determinante (y por qué casi nunca se calculan), el condicionamiento y el error de redondeo, y un proyecto: un simulador de circuitos con matrices dispersas.
- **III. Espacios vectoriales** (10–14). Base, dimensión, rango y los cuatro subespacios de una matriz; ortogonalidad y proyecciones; mínimos cuadrados, y un proyecto: la factorización QR de Householder para calibrar un sensor.
- **IV. Autovalores** (15–19). Las direcciones que una matriz no gira, la diagonalización, las matrices simétricas y las formas cuadráticas, las cadenas de Markov y un proyecto: PageRank.
- **V. La SVD y la práctica** (20–24). La descomposición en valores singulares, el análisis de componentes principales, la compresión de una imagen, los sistemas que evolucionan en el tiempo y lo que hacen de verdad las bibliotecas numéricas.

Los capítulos 9, 14, 19 y 22 son **proyectos**: construyes algo completo sin ayuda, con unas pruebas que te dicen cuándo está terminado. Después de este libro vienen *Ecuaciones diferenciales* y *Probabilidad y procesos aleatorios*, que usan sobre todo los autovalores y la SVD.

## Cómo leer este libro

Cada idea sigue el mismo orden que en *Cálculo*: un problema real, unos números calculados en Python que enseñan lo que pasa, y después la notación y el razonamiento. La geometría del plano y del espacio va antes que la abstracción, porque en dos y tres dimensiones todo se puede dibujar y casi todo lo que vale allí vale en mil dimensiones.

Sobre el código:

- **Solo la biblioteca estándar**. Las matrices son listas de listas (una lista por fila), los vectores son listas, y cada capítulo programa a la vista lo que usa: la eliminación, la LU, la QR, el método de la potencia. Cuando la exactitud enseña algo, las cuentas se hacen con `fractions.Fraction`, sin redondeo; cuando importa lo que pasa en un ordenador de verdad, con `float`. numpy solo aparece en el capítulo 24, para contar lo que hace por debajo de lo que ya sabrás programar.
- Los bloques de un capítulo se ejecutan en orden en un mismo programa: un bloque puede usar lo que definió otro anterior. Una línea que termina en `# => valor` imprime exactamente eso, comprobado con CPython 3.14 y 3.15.
- Los costes de los algoritmos se **cuentan** en operaciones, como en el capítulo 2 de *Estructuras de datos y algoritmos*, no se miden con un reloj; los pocos tiempos que aparecen (capítulo 4) son de la máquina del autor y van como cocientes.

Sobre la notación:

- Vectores en negrita (**v**, **x**, **b**) y matrices en mayúscula (A, G, L, U). Aᵀ es la **transpuesta** (filas convertidas en columnas), A⁻¹ la **inversa**, I la **identidad**, det(A) el determinante y ‖**v**‖ la longitud de un vector. Los elementos de una matriz llevan dos subíndices, fila y columna: aᵢⱼ, o a_ij cuando no hay subíndice que valga.
- Las fórmulas van en texto plano, como en *Cálculo*, y las matrices en bloques alineados o en figuras. Los decimales llevan coma en el texto y punto en el código.
- **Teorema, definición, intuición y resultado numérico no son lo mismo**, y el libro dice siempre cuál es cuál. Las hipótesis de cada teorema (cuadrada, invertible, simétrica…) importan, y cuando una importa de verdad va acompañada de un contraejemplo.

## Con el ordenador: el puente con un diodo

Cambia R5 por un diodo 1N4148 con el ánodo en a y el cátodo en b. Ahora la corriente de a a b ya no es (Va − Vb)/4700, sino I_S·(e^((Va − Vb)/(n·V_T)) − 1), y el sistema deja de ser lineal: no hay matriz que lo resuelva de una vez. Lo que hace SPICE, y lo que harás aquí, es el método de Newton: en cada iteración sustituye el diodo por su aproximación lineal en la tensión actual (una conductancia g_d, la derivada de la corriente, en paralelo con una fuente de corriente) y resuelve el sistema lineal que queda.

Las ecuaciones de los nodos, F(**v**) = **0**, son las de antes con la corriente del diodo en lugar de la de R5. La jacobiana es la matriz G sin R5 más la conductancia del diodo estampada entre a y b, exactamente como se estampa una resistencia: +g_d en las dos casillas de la diagonal y −g_d en los dos cruces.

```python
I_S, N_D, V_T = 1.2e-9, 1.75, 0.025852


def corriente_diodo(vd):
    return I_S * (math.exp(vd / (N_D * V_T)) - 1)


def g_diodo(vd):
    return I_S / (N_D * V_T) * math.exp(vd / (N_D * V_T))


def F(v):
    vt, va, vb = v
    i_d = corriente_diodo(va - vb)
    return [(vt - 9) / 100 + (vt - va) / 1000 + (vt - vb) / 2200,
            (va - vt) / 1000 + va / 2200 + i_d,
            (vb - vt) / 2200 + vb / 1000 - i_d]


def jacobiana(v):
    gd = g_diodo(v[1] - v[2])
    return [[1 / 100 + 1 / 1000 + 1 / 2200, -1 / 1000, -1 / 2200],
            [-1 / 1000, 1 / 1000 + 1 / 2200 + gd, -gd],
            [-1 / 2200, -gd, 1 / 2200 + 1 / 1000 + gd]]


def newton(v, max_paso_diodo=0.1, iteraciones=50):
    historia = []
    for _ in range(iteraciones):
        paso = [float(d) for d in resolver(jacobiana(v), [-f for f in F(v)])]
        cambio_vd = abs(paso[1] - paso[2])
        escala = min(1.0, max_paso_diodo / cambio_vd) if cambio_vd else 1.0
        v = [x + escala * d for x, d in zip(v, paso)]
        historia.append(max(abs(f) for f in F(v)))
        if max(abs(d) for d in paso) < 1e-12:
            break
    return v, historia


v_d, historia = newton([0.0, 0.0, 0.0])
print([round(x, 4) for x in v_d])  # => [8.4062, 4.5251, 3.8811]
print(round(v_d[1] - v_d[2], 3), round(corriente_diodo(v_d[1] - v_d[2]) * 1000, 3))  # => 0.644 1.824
print(len(historia) < 20, historia[-1] < 1e-12)  # => True True
```

El diodo conduce con 0,644 V y 1,82 mA, y el puente se ha desequilibrado mucho menos de lo que lo estaba con R5 (de 2,45 V entre a y b a 0,64 V). Mira cómo baja el residuo, la corriente que no cuadra en el peor nodo, iteración a iteración:

```python
for k, r in enumerate(historia):
    print(k, f"{r:.0e}")
```

```text
0 9e-02
1 8e-02
2 8e-02
3 8e-02
4 8e-02
5 7e-02
6 2e-03
7 3e-04
8 2e-05
9 2e-07
10 6e-12
11 2e-17
12 2e-17
```

Las primeras iteraciones avanzan despacio a propósito: `max_paso_diodo` no deja que la tensión del diodo cambie más de 0,1 V por iteración. Sin ese freno, el primer paso lineal pone 3,2 V en el diodo, la exponencial da 10²¹ A de corriente que no cuadra, y Newton pasa casi sesenta iteraciones dando tumbos antes de encontrar el camino (pruébalo con `max_paso_diodo=100`: con el tope de 50 iteraciones de `newton`, ni siquiera llega). SPICE hace algo parecido, con una regla más refinada para limitar la tensión de cada unión. Cuando ya está cerca, cada iteración **duplica** las cifras correctas (de 10⁻³ a 10⁻⁵, a 10⁻⁷, a 10⁻¹²): es la convergencia cuadrática del capítulo 8 de *Cálculo*. Y lo importante para este libro: cada una de esas iteraciones ha sido un sistema lineal de 3 por 3. En un circuito de diez mil nodos, serían sistemas de diez mil por diez mil, y resolverlos deprisa, sin perder precisión y aprovechando que casi todos los elementos son cero, es el contenido de la parte II.

## Resumen

- Un **sistema lineal** tiene sus incógnitas multiplicadas por números y sumadas; se escribe A·**x** = **b**, con una **matriz** A y dos **vectores**. Aparece en circuitos, ajustes de datos, gráficos, redes neuronales y rankings de páginas.
- Comprobar una solución es multiplicar: A·**x** tiene que dar **b**. Cada elemento de A·**x** es una fila de A por **x**, término a término y sumado.
- Una función es **lineal** si respeta sumas y múltiplos (**superposición**): f(**u** + **w**) = f(**u**) + f(**w**) y f(c·**u**) = c·f(**u**). Multiplicar por una matriz siempre lo es; x², 3x + 2 (afín) y un diodo no lo son.
- De cerca, una función suave es lineal: F(**x** + Δ**x**) ≈ F(**x**) + J·Δ**x**, con la jacobiana J. Por eso los problemas no lineales (Newton, SPICE, flujo de cargas, optimización) se resuelven como una sucesión de sistemas lineales.
- Un sistema se lee **por filas** (rectas o planos que se cortan) o **por columnas** (qué combinación de las columnas da **b**). Puede tener una solución, ninguna o infinitas; en los dos últimos casos la matriz es **singular**.
- En el código, los índices empiezan en 0; en el texto, en 1.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuáles de estas funciones son lineales? f(x, y) = (x + y, x − y); g(x, y) = (x·y, x); h(x, y) = (2x, y + 1). Compruébalo con números y explica el porqué.</summary>

Basta con probar la superposición con un par de vectores. Si falla una vez, la función no es lineal; si se cumple en una prueba, es una pista, no una demostración:

```python
f = lambda p: (p[0] + p[1], p[0] - p[1])
g_ = lambda p: (p[0] * p[1], p[0])
h = lambda p: (2 * p[0], p[1] + 1)
u, w = (1, 2), (3, -1)
suma = (u[0] + w[0], u[1] + w[1])
for nombre, fun in (("f", f), ("g", g_), ("h", h)):
    por_partes = tuple(a + b for a, b in zip(fun(u), fun(w)))
    print(nombre, fun(suma) == por_partes)
print(f(suma) == tuple(a + b for a, b in zip(f(u), f(w))))  # => True
```

```text
f True
g False
h False
```

f es lineal, y lo es siempre, no solo con estos números: cada componente es una suma de x e y multiplicadas por números fijos, así que es la multiplicación por la matriz de filas (1, 1) y (1, −1). g no lo es porque multiplica dos incógnitas entre sí: con u + w = (4, 1), x·y vale 4, pero 1·2 + 3·(−1) = −1. h tampoco: es afín, porque el +1 hace que h(0, 0) = (0, 1) ≠ (0, 0). Para que la superposición falle basta con un término constante o un producto de incógnitas.
</details>

<details class="ej" markdown="1">
<summary>2. Resuelve el sistema x + 2y = 4, 3x − y = 5 con `resolver` y comprueba la solución con las dos imágenes: el punto pertenece a las dos rectas, y la combinación de columnas da el lado derecho.</summary>

```python
A2, b2 = [[1, 2], [3, -1]], [4, 5]
px, py = resolver(A2, b2)
print(px, py)  # => 2 1
print(mat_vec(A2, [px, py]) == b2)  # => True
print([px * A2[i][0] + py * A2[i][1] for i in range(2)] == b2)  # => True
```

La solución es x = 2, y = 1. Por filas: 2 + 2·1 = 4 y 3·2 − 1 = 5, así que el punto (2, 1) está en las dos rectas. Por columnas: 2·(1, 3) + 1·(2, −1) = (2 + 2, 6 − 1) = (4, 5). Fíjate en que las dos comprobaciones son la misma cuenta con los términos agrupados de otra forma: `mat_vec` recorre la matriz por filas y la última línea la recorre por columnas. El capítulo 4 saca partido de esa libertad para que la multiplicación vaya diez veces más deprisa.
</details>

<details class="ej" markdown="1">
<summary>3. En el puente de referencia (con R5), la pila baja de 9 V a 7,2 V al descargarse y, a la vez, el sensor del nodo b inyecta 0,5 mA. Calcula Va − Vb sin volver a resolver el sistema, a partir de las dos soluciones que ya tienes (`solo_pila` y `solo_sensor`). ¿Podrías hacer lo mismo en el puente con el diodo?</summary>

Por superposición, la solución con 7,2 V y 0,5 mA es 7,2/9 de la de la pila sola más 0,5/2 de la del sensor solo (que se calculó con 2 mA):

```python
mezcla = [Fraction(72, 90) * p + Fraction(1, 4) * q for p, q in zip(solo_pila, solo_sensor)]
print(mezcla == resolver(G, [Fraction(72, 1000), 0, Fraction(5, 10000)]))  # => True
print(round(float(mezcla[1] - mezcla[2]), 4))  # => 1.7006
```

Va − Vb = 1,7006 V, y coincide exactamente con resolver el sistema entero. Es lo que hace útil la linealidad en el diseño: calculas una vez la respuesta a cada fuente por separado (en el capítulo 6 verás que eso es resolver con varios lados derechos y la misma LU) y combinas después todas las situaciones que quieras con sumas y productos.

Con el diodo no se puede. La respuesta a la pila y al sensor juntos no es la suma de las respuestas por separado, porque la corriente del diodo depende exponencialmente de su tensión, y esa tensión depende de las dos fuentes a la vez. Hay que volver a lanzar Newton para cada combinación. Lo único que se puede hacer con superposición es lo que hace el análisis de pequeña señal: linealizar alrededor del punto de trabajo y sumar respuestas a **pequeñas** variaciones de las fuentes, que es justo la matriz `jacobiana` evaluada en la solución.
</details>
