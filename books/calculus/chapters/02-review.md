# Lo que hay que repasar

El cálculo se apoya en unas pocas herramientas de la ESO: operar con potencias, despejar una incógnita, trabajar con desigualdades y, sobre todo, la idea de **función**. Si las tienes oxidadas, cada capítulo del libro se te hará cuesta arriba por motivos que no son del cálculo: no por no entender qué es una derivada, sino por no ver por qué (x³)² es x⁶ o por qué una desigualdad se da la vuelta al multiplicar por −1. Este capítulo repasa esas herramientas, cada una con el problema de ingeniería en el que aparece y con Python para comprobar las cuentas.

No hace falta leerlo entero si algo lo tienes fresco: las secciones son independientes. Pero dos merecen tu atención aunque creas dominarlas, porque el capítulo 4 las usa a fondo: el **valor absoluto como distancia** (la tolerancia de una resistencia es un valor absoluto) y la **función inversa** (deshacer una función es lo que haces cada vez que conviertes la lectura de un sensor en una temperatura).

## Los números

Los números con los que se cuenta, 0, 1, 2, 3…, son los **naturales**. Si permites restar sin límite aparecen los negativos, y con ellos los **enteros**. Si permites dividir, aparecen las fracciones, los **racionales**: cualquier número que se pueda escribir como un entero dividido entre otro (distinto de cero). En decimal, un racional o termina (1/4 = 0,25) o repite un grupo de cifras para siempre (1/3 = 0,333…, 1/7 = 0,142857142857…).

Python trabaja con enteros exactos de cualquier tamaño y, con el módulo `fractions`, con racionales exactos:

```python
from fractions import Fraction

print(2 ** 100)  # => 1267650600228229401496703205376
print(Fraction(1, 3) + Fraction(1, 6))  # => 1/2
print(Fraction(5, 7) * Fraction(14, 15))  # => 2/3
```

¿Son racionales todos los números? No, y la demostración es corta y enseña una forma de razonar que el libro usará: **suponer lo contrario y llegar a un absurdo**. La diagonal de un cuadrado de lado 1 mide √2 (por Pitágoras, d² = 1² + 1² = 2). Supón que √2 = a/b, con la fracción ya simplificada, de modo que a y b no son los dos pares. Elevando al cuadrado, a² = 2·b², así que a² es par, y entonces a también lo es (el cuadrado de un impar es impar). Si a = 2k, queda 4k² = 2b², o sea b² = 2k²: b también es par. Los dos pares, contra lo supuesto. Luego √2 no es una fracción: es un número **irracional**, con infinitas cifras decimales sin ningún grupo que se repita. π y el número e del capítulo 3 también lo son.

Racionales e irracionales juntos forman los **reales**: todos los puntos de una recta, sin huecos. Ese «sin huecos» parece un detalle de filósofos, pero el cálculo depende de él: el capítulo 4 lo usa para garantizar que una ecuación tiene solución.

El ordenador no tiene reales. Un `float` de Python guarda unas 16 cifras significativas en binario, y la mayoría de los decimales que escribes no tienen representación exacta (capítulo 3 de *Cómo funciona un ordenador*):

```python
import math

print(0.1 + 0.2)  # => 0.30000000000000004
print(0.1 + 0.2 == 0.3, math.isclose(0.1 + 0.2, 0.3))  # => False True
print(math.sqrt(2) ** 2)  # => 2.0000000000000004
```

La regla práctica: dos `float` calculados por caminos distintos casi nunca son iguales bit a bit, así que se comparan con una tolerancia (`math.isclose`, o `abs(a - b) < 1e-9`). Casi siempre la diferencia es irrelevante; el capítulo 4 enseña cuándo no lo es.

## Potencias y raíces

Una potencia es una multiplicación repetida: 2⁵ = 2·2·2·2·2 = 32. La base es el número que se multiplica y el exponente, cuántas veces. Todas las reglas salen de **contar factores**:

- a^m · a^n = a^(m+n): m factores y luego n factores son m + n factores.
- a^m / a^n = a^(m−n): los n de abajo se cancelan con n de los de arriba.
- (a^m)^n = a^(m·n): n grupos de m factores.
- (a·b)^n = a^n · b^n: se pueden reordenar los factores.

Ojo a lo que **no** es una regla: (a + b)² no es a² + b². Es (a + b)·(a + b) = a² + 2ab + b², y olvidar el término del medio es probablemente el error de álgebra más frecuente.

Las reglas de los exponentes enteros positivos obligan a darles un sentido a los demás. Si a^m / a^n = a^(m−n) tiene que valer también cuando m = n, entonces a⁰ = a^m / a^m = 1. Si tiene que valer cuando n > m, entonces a^(−n) = a⁰ / a^n = 1/a^n: un exponente negativo es «dividir». Y si (a^m)^n = a^(m·n) tiene que valer con fracciones, (a^(1/2))² = a¹ = a, así que a^(1/2) es el número que al cuadrado da a, la **raíz cuadrada** √a; en general, a^(1/n) es la raíz n-ésima y a^(m/n) es la raíz n-ésima de a^m.

```python
print(2 ** 0, 2 ** -3, 8 ** (1 / 3))  # => 1 0.125 2.0
print(10 ** 3 * 10 ** -6, 10 ** -3)  # => 0.001 0.001
print(round(1e-6 * 1e4, 12))  # => 0.01
```

La segunda línea es la **notación científica** de la electrónica: 1 kΩ · 1 µA = 10³ · 10⁻⁶ = 10⁻³ V = 1 mV. Cada prefijo del SI es una potencia de diez (k = 10³, M = 10⁶, m = 10⁻³, µ = 10⁻⁶, n = 10⁻⁹, p = 10⁻¹²), y multiplicar magnitudes es sumar exponentes. La tercera línea es τ = R·C con 10 kΩ y 1 µF: 10⁴ · 10⁻⁶ = 10⁻² s, 10 ms. Python escribe 10⁻⁶ como `1e-6`.

Tres trampas de Python con las potencias, que conviene ver una vez:

```python
print(-2 ** 2, (-2) ** 2)  # => -4 4
print((-8) ** (1 / 3))  # => (1.0000000000000002+1.7320508075688772j)
print(math.cbrt(-8))  # => -2.0
```

La primera: `**` se calcula antes que el signo menos, así que `-2 ** 2` es −(2²). La segunda: la raíz cúbica de −8 es −2, pero Python, al elevar un negativo a un exponente fraccionario, devuelve un número **complejo** (otra de las tres raíces cúbicas de −8; lo entenderás en el capítulo 19). `math.cbrt` da la raíz real. Y la tercera, que no es de Python sino de las matemáticas: √(x²) no es x, es |x|, el valor absoluto, porque la raíz cuadrada es por definición la positiva. √((−3)²) = √9 = 3.

## La recta y su pendiente

La función más sencilla después de la constante es la **recta**, y es la más importante del libro: la derivada es, en el fondo, la pendiente de una recta. Una recta es

y = m·x + b

donde b es la **ordenada en el origen** (lo que vale y cuando x = 0) y m es la **pendiente**: lo que sube y por cada unidad que avanza x. Si pasas de x₁ a x₂, y cambia en Δy = m·Δx, así que la pendiente se mide con dos puntos cualesquiera:

m = Δy/Δx = (y₂ − y₁)/(x₂ − x₁)

La Δ (delta mayúscula) significa «incremento»: Δx = x₂ − x₁. Que la pendiente salga igual con cualquier par de puntos es lo que define una recta, y la pendiente tiene unidades: las de y entre las de x. En la ley de Ohm, V = R·I, la recta de la tensión frente a la corriente pasa por el origen (b = 0) y su pendiente es la resistencia, en voltios por amperio, que es lo que significa ohmio.

![Gráfica de la recta y = 0,5·x + 1 con x de −1 a 7. Están marcados dos puntos de la recta, (2, 2) y (6, 4). Entre ellos se dibuja un triángulo rectángulo: un cateto horizontal azul de longitud Δx = 4 y uno vertical amarillo de longitud Δy = 2; la pendiente es Δy/Δx = 2/4 = 0,5. La recta corta el eje vertical en y = 1, la ordenada en el origen.](figures/02-slope-line.svg "La pendiente de una recta es Δy/Δx, y sale igual con cualquier par de puntos")

Con dos puntos se calcula la recta entera, y esa es la **calibración en dos puntos** de cualquier sensor lineal. Un sensor de temperatura da 0,62 V a 12 °C y 1,04 V a 54 °C; ¿qué temperatura corresponde a 0,90 V?

```python
def recta_por_dos_puntos(x1, y1, x2, y2):
    """Pendiente y ordenada en el origen de la recta que pasa por (x1, y1) y (x2, y2)."""
    m = (y2 - y1) / (x2 - x1)
    return m, y1 - m * x1


m, b = recta_por_dos_puntos(0.62, 12, 1.04, 54)     # x: voltios, y: grados
print(round(m, 3), round(b, 3))  # => 100.0 -50.0
print(round(m * 0.90 + b, 3))  # => 40.0
```

100 °C por voltio (o 10 mV por grado, al revés), y −50 °C de ordenada: el sensor daría 0 V a −50 °C. A 0,90 V, 40 °C.

## Despejar una incógnita

Una **ecuación** es una afirmación de que dos expresiones valen lo mismo, y resolverla es encontrar los valores de la incógnita que la hacen cierta. La única regla: lo que hagas a un lado, házselo al otro (sumar, multiplicar, elevar al cuadrado…), y nunca dividas entre algo que pueda valer cero.

En el divisor de tensión, Vout = Vin · R2/(R1 + R2). Si quieres 3,3 V a partir de 5 V con R1 = 10 kΩ, ¿qué R2 necesitas? Se despeja paso a paso:

1. Multiplica los dos lados por (R1 + R2): Vout·(R1 + R2) = Vin·R2.
2. Reparte: Vout·R1 + Vout·R2 = Vin·R2.
3. Pasa los términos con R2 a un lado: Vout·R1 = (Vin − Vout)·R2.
4. Divide entre (Vin − Vout), que no es cero si Vout < Vin: R2 = R1·Vout/(Vin − Vout).

```python
def r2_divisor(vin, vout, r1):
    return r1 * vout / (vin - vout)


r2 = r2_divisor(5.0, 3.3, 10e3)
print(round(r2))  # => 19412
print(round(5.0 * r2 / (10e3 + r2), 6))  # => 3.3
```

La segunda línea vuelve a meter el resultado en la ecuación original. Hazlo siempre: es la forma más barata de pillar un error de signo.

### Ecuaciones de segundo grado

Una fuente de 5 V con una resistencia interna de Rs = 10 Ω alimenta una carga R. La corriente es 5/(R + 10) y la potencia en la carga, P = R·I² = 25·R/(R + 10)². ¿Qué carga recibe exactamente 0,5 W? Quitando el denominador:

0,5·(R + 10)² = 25·R  →  0,5·R² + 10·R + 50 = 25·R  →  R² − 30·R + 100 = 0

Es una ecuación de **segundo grado**, a·x² + b·x + c = 0, y tiene fórmula. Merece la pena deducirla una vez, porque el truco, **completar el cuadrado**, vuelve a salir en el capítulo 12. Divide entre a y pasa c/a al otro lado: x² + (b/a)·x = −c/a. El lado izquierdo es el principio de (x + b/(2a))² = x² + (b/a)·x + b²/(4a²); suma b²/(4a²) a los dos lados para completarlo:

(x + b/(2a))² = (b² − 4ac)/(4a²)

Sacando la raíz cuadrada (con sus dos signos) y despejando:

x = (−b ± √(b² − 4ac)) / (2a)

El número de dentro de la raíz, b² − 4ac, es el **discriminante**: si es positivo hay dos soluciones; si es cero, una; si es negativo, ninguna real (hay dos complejas, capítulo 19).

```python
def segundo_grado(a, b, c):
    """Soluciones reales de a·x² + b·x + c = 0, de menor a mayor."""
    d = b * b - 4 * a * c
    if d < 0:
        return []
    raiz = math.sqrt(d)
    return sorted({(-b - raiz) / (2 * a), (-b + raiz) / (2 * a)})


cargas = segundo_grado(1, -30, 100)
print([round(r, 3) for r in cargas])  # => [3.82, 26.18]
print([round(25 * r / (r + 10) ** 2, 6) for r in cargas])  # => [0.5, 0.5]
```

Dos cargas, de 3,82 Ω y de 26,18 Ω, sacan 0,5 W de esa fuente. Con la pequeña pasa mucha corriente pero cae poca tensión en ella; con la grande, al revés. Que haya dos soluciones dice que la potencia sube, llega a un máximo y vuelve a bajar: el máximo está en algún punto entre las dos, y el capítulo 7 lo encuentra con una derivada (está en R = Rs, el teorema de máxima transferencia de potencia). El producto de las dos soluciones es c/a = 100 = Rs², un detalle que vuelve en los ejercicios. Y cuando b² es mucho mayor que 4ac, esta fórmula pierde precisión en coma flotante; el capítulo 4 explica por qué y cómo evitarlo.

## Desigualdades e intervalos

Muchas preguntas de ingeniería no piden un valor exacto sino un margen: ¿qué resistencias dan una salida **entre** 3,2 y 3,4 V? Una **desigualdad** compara con < (menor), ≤ (menor o igual), > y ≥. Se manipulan como las ecuaciones, con una diferencia que hay que tener presente siempre: **al multiplicar o dividir los dos lados por un número negativo, la desigualdad se da la vuelta.** Si 2 < 5, entonces −2 > −5. Lo mismo al tomar inversos de números del mismo signo: si 2 < 5, entonces 1/2 > 1/5.

Resuelve 3 − 2x < 7: resta 3 (−2x < 4) y divide entre −2, dándole la vuelta: x > −2.

```python
xs = [x / 10 for x in range(-50, 51)]
cumplen = [x for x in xs if 3 - 2 * x < 7]
print(min(cumplen), max(cumplen))  # => -1.9 5.0
```

La prueba numérica no demuestra nada (solo mira 101 puntos), pero confirma la dirección: cumplen los mayores que −2.

El conjunto de números entre dos valores es un **intervalo**, y se escribe con corchetes si el extremo está incluido y con paréntesis si no: [a, b] son los x con a ≤ x ≤ b; (a, b), los de a < x < b; [a, b), los de a ≤ x < b. El intervalo (−2, ∞) es la solución de antes: todos los mayores que −2, sin tope (el ∞ siempre lleva paréntesis, porque no es un número que se alcance).

## El valor absoluto como distancia

El **valor absoluto** de x, |x|, es x sin su signo: |3| = 3, |−3| = 3. Dicho de una forma más útil: |x| es la **distancia** de x al cero en la recta real, y |x − a| es la distancia entre x y a. Esa lectura convierte las tolerancias en desigualdades:

|x − a| < δ  significa  a − δ < x < a + δ

«x está a menos de δ de a» es lo mismo que «x está en el intervalo (a − δ, a + δ)». Una resistencia de 10 kΩ ± 1 % cumple |R − 10.000| ≤ 100. En el capítulo 4 esta línea es la protagonista: la definición de límite es una afirmación sobre dos distancias de este tipo.

Para resolver |2x − 3| < 1 se quita el valor absoluto con la equivalencia anterior y se despeja en los tres miembros a la vez: −1 < 2x − 3 < 1 → 2 < 2x < 4 → 1 < x < 2.

La propiedad más usada del valor absoluto es la **desigualdad triangular**:

|a + b| ≤ |a| + |b|

Si a y b tienen el mismo signo, los dos lados son iguales; si tienen signos distintos, se compensan en parte y el de la izquierda es menor. En ingeniería dice que **los errores en el peor caso se suman**: si una medida se equivoca como mucho en 2 mV y otra en 3 mV, su suma se equivoca como mucho en 5 mV (puede que menos, si se compensan, pero no más). Con números:

```python
import random

azar = random.Random(2026)
pares = [(azar.uniform(-10, 10), azar.uniform(-10, 10)) for _ in range(10_000)]
print(all(abs(a + b) <= abs(a) + abs(b) for a, b in pares))  # => True
print(abs(-3 + 5), abs(-3) + abs(5))  # => 2 8
```

## Qué es una función

Una **función** es una regla que a cada valor de entrada le asigna **un único** valor de salida. Se escribe f(x): f es el nombre de la regla, x la entrada (la **variable**) y f(x) la salida. La tensión del RC de referencia, v(t) = 5·(1 − e^(−t)), es una función del tiempo; la potencia en la carga de antes, P(R) = 25·R/(R + 10)², es una función de la resistencia.

Como programador ya conoces la idea, con un matiz: una función matemática es una función de Python **pura**, sin efectos secundarios ni estado: con la misma entrada da siempre la misma salida. Y «un único valor» es importante: una regla que a x = 4 le asignara a la vez 2 y −2 no es una función.

Dos conjuntos acompañan a cada función:

- El **dominio** es el conjunto de entradas en las que la función tiene sentido. √x solo está definida para x ≥ 0 (en los reales); 1/x, para x ≠ 0; el logaritmo del capítulo 3, para x > 0. A veces el dominio lo impone la física, no la fórmula: la potencia P(R) tiene sentido para R ≥ 0, aunque la fórmula también acepte negativos.
- La **imagen** (o recorrido) es el conjunto de salidas que de verdad se alcanzan. La imagen de x² es [0, ∞): nunca da negativos. La de v(t) para t ≥ 0 es [0, 5): se acerca a 5 V sin llegar.

Python avisa cuando sales del dominio, y conviene saber cómo:

```python
for f, x in ((math.sqrt, -1.0), (math.log, 0.0), (lambda x: 1 / x, 0.0)):
    try:
        f(x)
    except (ValueError, ZeroDivisionError) as error:
        print(type(error).__name__, error)
```

```text
ValueError expected a nonnegative input, got -1.0
ValueError expected a positive input, got 0.0
ZeroDivisionError division by zero
```

Muchas funciones de la electrónica se definen **a trozos**, con una regla distinta en cada tramo del dominio. Un amplificador de ganancia 10 alimentado a ±12 V no puede dar más de 12 V: su salida es 10·x mientras 10·x esté entre −12 y 12, y se queda en ±12 fuera de ahí (**satura**). Un rectificador ideal deja pasar los positivos y da cero con los negativos.

```python
def amplificador(x, ganancia=10.0, tope=12.0):
    return max(-tope, min(tope, ganancia * x))


def rectificador(x):
    return x if x > 0 else 0.0


print([amplificador(x) for x in (-2.0, -0.5, 0.3, 1.5)])  # => [-12.0, -5.0, 3.0, 12.0]
print([rectificador(x) for x in (-2.0, 0.0, 3.5)])  # => [0.0, 0.0, 3.5]
```

### Gráficas desde tablas de valores

La **gráfica** de una función son los puntos (x, f(x)) del plano. Antes de saber cálculo, la forma de dibujarla es la que usa Python: calcular una tabla y unir los puntos. Una tabla también responde preguntas sin dibujar nada: dónde vale cero, dónde crece y dónde decrece, dónde tiene un máximo.

```python
def tabla(f, inicio, fin, pasos):
    paso = (fin - inicio) / pasos
    return [(inicio + k * paso, f(inicio + k * paso)) for k in range(pasos + 1)]


potencia = lambda r: 25 * r / (r + 10) ** 2
filas = tabla(potencia, 0, 40, 8)
for r, p in filas:
    print(f"R = {r:4.0f} Ω   P = {p:.4f} W")
print(max(filas, key=lambda fila: fila[1]))  # => (10.0, 0.625)
```

```text
R =    0 Ω   P = 0.0000 W
R =    5 Ω   P = 0.5556 W
R =   10 Ω   P = 0.6250 W
R =   15 Ω   P = 0.6000 W
R =   20 Ω   P = 0.5556 W
R =   25 Ω   P = 0.5102 W
R =   30 Ω   P = 0.4688 W
R =   35 Ω   P = 0.4321 W
R =   40 Ω   P = 0.4000 W
```

La tabla dice que la potencia sube hasta algún sitio cerca de 10 Ω y luego baja, como anticipaba la ecuación de segundo grado. Pero una tabla solo mira donde le dices: no puede asegurarte que el máximo esté justo en 10 Ω y no en 10,3 Ω. Para eso hace falta la derivada (capítulo 7).

Hay un puñado de formas que conviene reconocer a simple vista, porque salen en todo el libro:

![Cinco gráficas pequeñas en fila, cada una con sus ejes cruzándose en el origen. La recta y = 0,5·x + 1, que sube con pendiente constante. La parábola y = x², simétrica respecto al eje vertical, con el mínimo en el origen. La hipérbola y = 1/x, con dos ramas, una en el primer cuadrante y otra en el tercero, que se pegan a los ejes sin tocarlos y no está definida en x = 0. La raíz y = √x, que solo existe para x ≥ 0 y crece cada vez más despacio. El valor absoluto y = |x|, con forma de V y un pico en el origen.](figures/02-function-gallery.svg "Cinco funciones que conviene reconocer a simple vista")

Y cuatro transformaciones que mueven o estiran cualquier gráfica, fáciles de comprobar con una tabla:

- f(x) + c sube la gráfica c unidades (y la baja si c es negativo).
- f(x − c) la desplaza c unidades **a la derecha**: el valor que f tenía en 0 lo tiene ahora en x = c. El signo despista: «menos» es «derecha».
- c·f(x) la estira en vertical (y la refleja si c < 0).
- f(c·x) la comprime en horizontal por un factor c: es lo que hace subir la frecuencia de una senoidal (capítulo 3).

![Gráfica con tres parábolas sobre los mismos ejes, con x de −3 a 5. En gris, la original, y = x², con el vértice en el origen. En azul, y = (x − 2)², la misma curva desplazada 2 unidades a la derecha, con el vértice en (2, 0). En amarillo, y = (x − 2)² + 1, desplazada además 1 unidad hacia arriba, con el vértice en (2, 1). Una flecha horizontal va del vértice gris al azul y otra vertical del azul al amarillo.](figures/02-transformations.svg "Restar dentro desplaza a la derecha; sumar fuera sube")

### Funciones pares e impares

Una función es **par** si f(−x) = f(x) (x², |x|, el coseno: su gráfica es simétrica respecto al eje vertical) e **impar** si f(−x) = −f(x) (x³, 1/x, el seno: simétrica respecto al origen). Parece una curiosidad, pero ahorra trabajo: una función impar tiene media cero en un intervalo simétrico, y en la parte de integrales (por ejemplo, en el capítulo 15) eso ahorra calcular integrales que ya se sabe que valen cero.

## Componer funciones

Si la tensión de una carga de 10 Ω es la del condensador, v(t), la potencia que recibe es P = v²/10. La potencia en función del tiempo es la **composición** de dos funciones: primero v, que lleva de t a voltios, y después P, que lleva de voltios a vatios. Se escribe P(v(t)), o (P ∘ v)(t), y se lee de dentro afuera:

```python
v = lambda t: 5 * (1 - math.exp(-t))
p = lambda tension: tension ** 2 / 10


def componer(f, g):
    """La función x ↦ f(g(x)): primero g, después f."""
    return lambda x: f(g(x))


p_de_t = componer(p, v)
print(round(p_de_t(1.0), 4))  # => 0.9989
print(round(componer(v, p)(1.0), 4))  # => 0.4758
```

El orden importa: v(P(1)) es otra cosa (y aquí no significa nada físico). Saber **descomponer** una expresión complicada en una cadena de funciones sencillas es una habilidad que el capítulo 6 convierte en la regla más importante para derivar, la **regla de la cadena**: e^(−t²) es «elevar al cuadrado, cambiar el signo, tomar la exponencial», y cada eslabón se deriva por separado.

## La función inversa

La calibración del sensor de temperatura daba la temperatura a partir de la tensión. Pero el fabricante, en la hoja de datos, da lo contrario: la tensión a partir de la temperatura. Pasar de una a otra es calcular la **función inversa**: la que deshace lo que hace la original. Si f lleva x a y, su inversa, que se escribe f⁻¹ (el −1 no es un exponente: no significa 1/f), lleva y de vuelta a x:

f⁻¹(f(x)) = x  y  f(f⁻¹(y)) = y

Para calcularla se escribe y = f(x) y se despeja x. Con el sensor, la tensión en función de la temperatura es y = 0,01·x + 0,5 (en voltios, con x en grados); despejando, x = (y − 0,5)/0,01 = 100·y − 50, que es la recta de la calibración.

No todas las funciones tienen inversa. Si dos entradas distintas dan la misma salida, al deshacer no sabrías a cuál volver: x² da 9 tanto con 3 como con −3. Una función tiene inversa cuando cada salida viene de **una sola** entrada (se dice que es **inyectiva**), y eso pasa, por ejemplo, si es siempre creciente o siempre decreciente. Cuando no lo es, se **restringe el dominio** a un tramo en el que sí lo sea: x² con x ≥ 0 tiene inversa, √x. Así se definen el logaritmo y las inversas trigonométricas del capítulo 3.

Gráficamente, invertir es intercambiar los papeles de x e y: la gráfica de la inversa es la de la original **reflejada en la diagonal** y = x. El punto (2, 4) de x² se convierte en el (4, 2) de √x.

![Gráfica con la diagonal y = x dibujada en gris discontinuo. En azul, la mitad derecha de la parábola y = x², con x ≥ 0. En amarillo, su inversa y = √x, que es la misma curva reflejada en la diagonal. El punto (2, 4) de la parábola y el punto (4, 2) de la raíz están marcados y unidos por un segmento discontinuo perpendicular a la diagonal, que corta en su punto medio.](figures/02-inverse-mirror.svg "La inversa es la misma curva reflejada en la diagonal: (2, 4) pasa a (4, 2)")

```python
cuadrado = lambda x: x ** 2
for x in (0.5, 2.0, 7.3):
    print(x, math.sqrt(cuadrado(x)), round(cuadrado(math.sqrt(x)), 12))
print(math.sqrt(cuadrado(-3.0)))  # => 3.0
```

```text
0.5 0.5 0.5
2.0 2.0 2.0
7.3 7.3 7.3
```

La última línea es la restricción del dominio en acción: −3 está fuera del tramo x ≥ 0, y la raíz no lo devuelve a −3 sino a 3.

Cuando no se puede despejar (y pasa a menudo: prueba a despejar t en t + e^(−t) = 2), la inversa existe igualmente, pero hay que calcularla con un método numérico. El capítulo 4 enseña el más sencillo y seguro, la bisección.

## Con el ordenador: un divisor que aguante las tolerancias

Quieres sacar 3,3 V de 5 V con un divisor, y el resultado tiene que quedar dentro de un 2 % (de 3,234 a 3,366 V) **en el peor caso**, con resistencias del 1 % de la serie E12 (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68 y 82, en cada década). ¿Qué pareja eliges?

El cálculo junta tres cosas del capítulo: despejar (la R2 ideal es 1,94 veces R1), desigualdades (el margen) y un razonamiento sobre cómo se mueve una función. Vout = 5·R2/(R1 + R2) **sube** si R2 sube y **baja** si R1 sube (con R2 fijo, el denominador crece). Así que el peor caso por arriba es R2 en su máximo y R1 en su mínimo, y por abajo, al revés: no hace falta probar todas las combinaciones de tolerancias, solo esas dos.

```python
E12 = (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82)
VALORES = [base * 10 ** d for d in (2, 3, 4) for base in E12]        # de 1 kΩ a 820 kΩ
TOL, VIN, OBJETIVO, MARGEN = 0.01, 5.0, 3.3, 0.02


def salida(r1, r2):
    return VIN * r2 / (r1 + r2)


def extremos(r1, r2):
    """Salida mínima y máxima con las dos resistencias en los bordes de su tolerancia."""
    baja = salida(r1 * (1 + TOL), r2 * (1 - TOL))
    alta = salida(r1 * (1 - TOL), r2 * (1 + TOL))
    return baja, alta


def peor_desviacion(par):
    baja, alta = extremos(*par)
    return max(abs(baja - OBJETIVO), abs(alta - OBJETIVO))


parejas = [(r1, r2) for r1 in VALORES for r2 in VALORES if 1e3 <= r1 <= 100e3]
validas = [par for par in parejas if peor_desviacion(par) <= MARGEN * OBJETIVO]
print(len(parejas), len(validas))  # => 900 0
```

Ninguna de las 900 parejas cumple. Antes de culpar al programa, mira las mejores, sin exigir el margen:

```python
for r1, r2 in sorted(parejas, key=peor_desviacion)[:3]:
    baja, alta = extremos(r1, r2)
    print(r1, r2, round(salida(r1, r2), 4), round(baja, 4), round(alta, 4))
```

```text
1200 2200 3.2353 3.2124 3.2581
1800 3300 3.2353 3.2124 3.2581
12000 22000 3.2353 3.2124 3.2581
```

La mejor razón de la serie E12 (22/12 = 33/18 = 1,83) da 3,235 V con resistencias perfectas, casi en el borde de abajo del margen (3,234 V), y en cuanto las tolerancias tiran hacia abajo se sale. El problema no es la tolerancia, sino que la serie no tiene ninguna razón cerca de 1,94. Es un resultado real: los divisores de 3,3 V con E12 no aguantan un 2 % en el peor caso. Se arregla de dos formas, y las dos se prueban con este mismo programa cambiando solo la lista de candidatas: usar la serie E24 o poner dos resistencias en serie en el lugar de R2 (ejercicio 3).

## Resumen

- Racionales e irracionales forman los **reales**, una recta sin huecos; √2 es irracional (por reducción al absurdo). El ordenador trabaja con `float`, que se comparan con tolerancia.
- Las reglas de las **potencias** salen de contar factores; a⁰ = 1, a^(−n) = 1/a^n y a^(1/n) es la raíz n-ésima. (a + b)² = a² + 2ab + b², y √(x²) = |x|.
- La **pendiente** de una recta es Δy/Δx, tiene unidades y sale igual con cualquier par de puntos; con dos puntos se calibra un sensor lineal.
- Despejar es hacer lo mismo a los dos lados; la fórmula de segundo grado sale de **completar el cuadrado**, y el discriminante dice cuántas soluciones hay.
- Una **desigualdad** se da la vuelta al multiplicar por un negativo. |x − a| < δ significa que x está en (a − δ, a + δ): una tolerancia. |a + b| ≤ |a| + |b|: los errores del peor caso se suman.
- Una **función** asigna a cada entrada una sola salida; tiene **dominio** e **imagen**, puede definirse a trozos y se **compone** con otras (primero la de dentro).
- La **inversa** deshace una función; existe si la función es inyectiva (o se restringe el dominio), y su gráfica es la reflejada en la diagonal y = x.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Simplifica (x³·x⁻⁵)² / x⁻⁴ contando exponentes y compruébalo con tres valores de x. ¿Hay algún valor de x para el que la expresión original no esté definida aunque la simplificada sí?</summary>

Dentro del paréntesis, x³·x⁻⁵ = x^(3−5) = x⁻². Al cuadrado, x⁻⁴. Dividido entre x⁻⁴, x^(−4−(−4)) = x⁰ = 1.

```python
original = lambda x: (x ** 3 * x ** -5) ** 2 / x ** -4
print([round(original(x), 12) for x in (0.5, 2.0, -3.0)])  # => [1.0, 1.0, 1.0]
```

En x = 0, la simplificada vale 1, pero la original no existe: x⁻⁵ = 1/x⁵ divide entre cero. Simplificar puede **ampliar el dominio** sin avisar: la expresión «es 1» salvo en x = 0. Ese hueco en un solo punto es exactamente el tipo de función que estudia el capítulo 4, donde la pregunta será a qué se acerca la original cuando x se acerca a 0 (a 1, aunque en 0 no esté definida).
</details>

<details class="ej" markdown="1">
<summary>2. En la ecuación de la potencia en la carga, el producto de las dos soluciones es 100 = Rs². Demuéstralo para cualquier potencia P (con la fuente de 5 V y Rs = 10 Ω) y explica qué significa físicamente.</summary>

Con P cualquiera, P·(R + 10)² = 25·R da P·R² + (20P − 25)·R + 100P = 0. Las dos soluciones de a·x² + b·x + c = 0 son (−b ± √d)/(2a); su producto es ((−b)² − d)/(4a²) = (b² − (b² − 4ac))/(4a²) = c/a. Aquí c/a = 100P/P = 100 = Rs².

```python
for p in (0.2, 0.5, 0.6):
    r_baja, r_alta = segundo_grado(p, 20 * p - 25, 100 * p)
    print(p, round(r_baja, 3), round(r_alta, 3), round(r_baja * r_alta, 9))
```

```text
0.2 0.961 104.039 100.0
0.5 3.82 26.18 100.0
0.6 6.667 15.0 100.0
```

Las dos cargas que sacan la misma potencia son siempre una «a cada lado» de 10 Ω, en el sentido de que 10 es su **media geométrica**: √(3,82·26,18) = 10. Cuanto más potencia pides, más se juntan, hasta coincidir en R = 10 Ω cuando P llega al máximo, 0,625 W (discriminante cero). Por encima no hay solución: esa fuente no puede dar más.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: arregla el divisor de la sección «Con el ordenador» de las dos formas: con la serie E24 y con dos resistencias E12 en serie en el lugar de R2. ¿Cuál es la mejor solución de cada tipo?</summary>

El programa ya está hecho: solo cambian las parejas candidatas. Con la E24, se amplía la lista de valores:

```python
E24 = E12 + (11, 13, 16, 20, 24, 30, 36, 43, 51, 62, 75, 91)
VALORES_24 = sorted(base * 10 ** d for d in (2, 3, 4) for base in E24)
parejas_24 = [(r1, r2) for r1 in VALORES_24 for r2 in VALORES_24 if 1e3 <= r1 <= 100e3]
mejor_24 = min(parejas_24, key=peor_desviacion)
print(mejor_24, round(salida(*mejor_24), 4), [round(x, 4) for x in extremos(*mejor_24)])
```

```text
(4700, 9100) 3.2971 [3.2746, 3.3195]
```

Para la serie, R2 = Ra + Rb con las dos del 1 %: la suma tiene también un 1 % de tolerancia en el peor caso (la desigualdad triangular: los errores se suman, y en proporción se quedan en el 1 %).

```python
sumas = sorted({a + b for a in VALORES for b in VALORES})
parejas_serie = [(r1, r2) for r1 in VALORES if 1e3 <= r1 <= 100e3 for r2 in sumas]
mejor_serie = min(parejas_serie, key=peor_desviacion)
print(mejor_serie, round(salida(*mejor_serie), 4), round(peor_desviacion(mejor_serie), 4))
```

```text
(6800, 13200) 3.3 0.0225
```

Con E24, 4,7 kΩ y 9,1 kΩ cumplen con holgura (de 3,275 a 3,320 V en el peor caso); con dos E12 en serie, R2 = 12 kΩ + 1,2 kΩ = 13,2 kΩ con R1 = 6,8 kΩ da justo la razón ideal, 13,2/6,8 = 1,941, y 3,300 V nominales. En los dos casos el peor caso se queda en torno a ±0,02 V: lo que limita ahora es la tolerancia del 1 %, no la serie. Es la forma de razonar de cualquier análisis de tolerancias: primero el valor nominal, y después cómo se mueve la salida cuando cada componente se va a su borde.
</details>
