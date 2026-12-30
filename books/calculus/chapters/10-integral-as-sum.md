# La integral como suma

La parte II respondía a la primera pregunta del capítulo 1: **cuánto cambia** algo en cada instante. Esta parte responde a la segunda: **cuánto se acumula**. Un amperímetro te dice la corriente que entra en un condensador ahora; ¿cuánta carga ha entrado en el primer segundo? Un velocímetro te da la velocidad; ¿cuántos metros llevas? Un servidor mide su caudal cada segundo; ¿cuántos gigabytes ha enviado hoy? Si lo que se acumula llegara a ritmo constante bastaría con multiplicar. Como no llega a ritmo constante, hay que trocear el tiempo, multiplicar en cada trozo y sumar.

Esa suma de trocitos, llevada al límite, es la **integral**. Al terminar este capítulo sabrás calcularla con un bucle de Python, por qué el bucle se acerca a un número concreto cuando los trozos se hacen pequeños, qué dice exactamente la definición, qué propiedades tiene y qué funciones no se pueden integrar. El capítulo 11 enseña el atajo que evita sumar (el teorema fundamental del cálculo) y el 13, cómo sumar con muchísima menos cuenta.

## Cuánto se acumula: la carga de un condensador

Vuelve al RC de referencia del libro: 10 kΩ, 100 µF, τ = R·C = 1 s, conectado a 5 V en t = 0 con el condensador descargado. La corriente de carga empieza en 5 V / 10 kΩ = 0,5 mA y cae como una exponencial (capítulo 3):

i(t) = 0,5·e^(−t) mA

La pregunta: ¿cuánta carga ha entrado entre t = 0 y t = 1 s?

Si la corriente fuera constante, la respuesta sería de primaria: carga = corriente × tiempo. Con 0,5 mA durante 1 s entran 0,5 mA·s, que son 0,5 mC (un culombio es un amperio durante un segundo). Pero la corriente no es constante: a los 0,5 s ya vale 0,30 mA y al segundo, 0,18 mA. Así que 0,5 mC es demasiado.

La idea que arregla esto es la de todo el capítulo. **Parte el intervalo en trozos tan cortos que, dentro de cada uno, la corriente casi no cambie.** En cada trozo, la carga es casi «corriente × duración del trozo». Suma los trozos. Con n trozos de duración Δt = 1/n, si tomas la corriente al principio de cada trozo:

```python
import math


def i(t):
    """Corriente de carga del RC de referencia, en mA."""
    return 0.5 * math.exp(-t)


def suma_izquierda(f, a, b, n):
    """Parte [a, b] en n trozos iguales y suma f(principio del trozo) · anchura."""
    dt = (b - a) / n
    return sum(f(a + k * dt) * dt for k in range(n))


for n in (1, 10, 100, 1000):
    print(n, f"{suma_izquierda(i, 0.0, 1.0, n):.6f} mC")
```

```text
1 0.500000 mC
10 0.332127 mC
100 0.317643 mC
1000 0.316218 mC
```

Con un solo trozo sale la cuenta ingenua, 0,5 mC. Con 10 trozos, 0,332; con 100, 0,3176; con 1000, 0,31622. Los resultados se van **estabilizando**: cada vez cambian menos. ¿Hacia qué número? Hay una forma de saberlo sin sumar: la carga del condensador es q = C·v (capítulo 14 de *Circuitos*), y su tensión al cabo de un segundo es 5·(1 − e^(−1)) V. Así que la carga que ha entrado es

```python
C = 100e-6                                        # F
q_exacta = C * 5 * (1 - math.exp(-1)) * 1e3       # en mC
print(f"{q_exacta:.6f} mC")  # => 0.316060 mC
```

Las sumas se acercan a 0,316060 mC. Ese número límite es la **integral** de la corriente entre 0 y 1 s, y se escribe

∫₀¹ i(t) dt ≈ 0,316060 mC

Lee la notación de izquierda a derecha. La ∫ es una S alargada de «suma». Los números de abajo y de arriba (0 y 1) dicen entre qué instantes se suma. i(t) es lo que vale la corriente en cada instante y dt representa la duración de cada trozo cuando los trozos se hacen arbitrariamente pequeños: es el Δt de la suma, con una d en vez de una Δ para recordar que es un límite (la misma convención que en dy/dx, capítulo 5). Las unidades salen de multiplicar: mA por segundos dan mC.

¿Por qué la suma con un trozo se pasa? Porque la corriente baja, y tomar la corriente del principio de cada trozo es tomar la **mayor** de cada trozo: cada rectángulo sobresale de la curva por arriba. Si tomas la del final, cada rectángulo se queda corto. La figura lo enseña con seis trozos y con veinticuatro.

![Dos gráficas, una encima de otra, de la corriente de carga del RC de referencia, i(t) = 0,5·e^(−t) mA, que baja desde 0,5 mA en t = 0 hasta unos 0,07 mA en t = 2 s. En cada una, el intervalo de 0 a 2 s está partido en rectángulos azules cuya altura es la corriente al principio de cada trozo, de modo que cada rectángulo sobresale un poco por encima de la curva en su lado derecho. Arriba hay 6 rectángulos anchos y los picos que sobresalen son grandes; abajo hay 24 rectángulos estrechos y lo que sobresale es casi invisible: la suma de sus áreas se acerca al área bajo la curva.](figures/10-riemann-sums.svg "La carga como suma de rectángulos: al estrecharlos, lo que sobresale de la curva desaparece")

En la gráfica, cada rectángulo tiene de altura una corriente y de anchura un tiempo: su área es una carga. La suma es el área de la escalera de rectángulos, y la integral es el **área bajo la curva**. Esa lectura geométrica es la que hace que todo lo de este capítulo se pueda dibujar.

## La distancia a partir de la velocidad

La misma cuenta aparece con cualquier magnitud que se acumula a partir de un ritmo. El ejemplo de siempre es el movimiento: si conoces la velocidad en cada instante, la distancia recorrida es la suma de «velocidad × tiempo» en trocitos.

Un coche arranca y acelera de forma uniforme: su velocidad es v(t) = 3·t m/s (a los 10 s va a 30 m/s, 108 km/h). ¿Cuánto ha recorrido en esos 10 s? En una gráfica de v frente a t, el área bajo la recta es un triángulo de base 10 s y altura 30 m/s, cuya área es base × altura / 2 = 150 m. Con trocitos sale lo mismo:

```python
v = lambda t: 3 * t                       # m/s
for n in (10, 100, 1000):
    print(n, round(suma_izquierda(v, 0.0, 10.0, n), 3))
```

```text
10 135.0
100 148.5
1000 149.85
```

La suma se acerca a 150 m por debajo (ahora la función sube, y la altura del principio de cada trozo es la menor). Aquí la geometría del colegio daba la respuesta exacta porque el área es un triángulo; con una curva cualquiera no hay fórmula de geometría, y por eso hace falta la integral.

En la vida real casi nunca tienes la fórmula de v(t): tienes **medidas**, como las que guarda un GPS cada segundo. Entonces no hay límite que tomar: la integral se estima con la suma de las medidas que tienes, y cuánto te equivocas depende de lo deprisa que cambie la magnitud entre una medida y la siguiente. El capítulo 13 enseña a sacar mucho más partido de las mismas medidas; la última sección de este, qué pasa cuando las medidas son demasiado escasas.

## Sumas de Riemann

Pon nombre a lo que has hecho. Tienes una función f definida en un intervalo [a, b] y quieres «sumarla» a lo largo del intervalo.

1. **Parte el intervalo** con puntos a = x₀ < x₁ < x₂ < … < xₙ = b. Es una **partición**; el trozo k-ésimo va de xₖ₋₁ a xₖ y mide Δxₖ = xₖ − xₖ₋₁. Los trozos no tienen por qué ser iguales, aunque en los ejemplos lo sean.
2. **Elige un punto** cₖ dentro de cada trozo (al principio, al final, en el centro o donde quieras).
3. **Suma** f(cₖ)·Δxₖ:

S = f(c₁)·Δx₁ + f(c₂)·Δx₂ + … + f(cₙ)·Δxₙ = Σₖ f(cₖ)·Δxₖ

Es una **suma de Riemann**, por Bernhard Riemann, que dio en su trabajo de habilitación de 1854 (publicado en 1868) la definición de integral que se sigue enseñando. La Σ (sigma mayúscula, otra S de «suma») abrevia la suma de todos los términos que resultan de dar a k los valores de 1 a n; en Python es literalmente `sum(f(c) * dx for c, dx in ...)`.

Según dónde elijas cₖ tienes la suma **por la izquierda**, **por la derecha** o **del punto medio**. Las tres se acercan al mismo número, pero no igual de deprisa:

```python
def suma_riemann(f, a, b, n, donde=0.5):
    """donde = 0 toma el principio de cada trozo; 1, el final; 0.5, el centro."""
    dt = (b - a) / n
    return sum(f(a + (k + donde) * dt) * dt for k in range(n))


for n in (10, 100, 1000):
    errores = [suma_riemann(i, 0.0, 1.0, n, d) - q_exacta for d in (0.0, 1.0, 0.5)]
    print(n, " ".join(f"{e:+.1e}" for e in errores))
```

```text
10 +1.6e-02 -1.6e-02 -1.3e-04
100 +1.6e-03 -1.6e-03 -1.3e-06
1000 +1.6e-04 -1.6e-04 -1.3e-08
```

Por la izquierda y por la derecha, el error es del mismo tamaño y de signo contrario, y se divide entre **10** cada vez que hay diez veces más trozos: es proporcional a la anchura del trozo, Δt. En el punto medio el error es cien veces menor ya con 10 trozos, y se divide entre **100** cada vez: es proporcional a Δt². Con 1000 trozos, el punto medio da ocho cifras buenas y los extremos, tres. El porqué (en el centro, lo que el rectángulo sobresale por un lado casi lo compensa lo que le falta por el otro) y cómo medirlo con rigor son el tema del capítulo 13. Por ahora, quédate con la idea: **todas las sumas de Riemann llevan al mismo sitio, pero hay caminos mucho más cortos que otros**.

## La definición: el límite de las sumas

Las sumas se acercan a un número cuando los trozos se estrechan, y ese número no depende de dónde tomes los puntos. Esa es la definición.

**Definición (integral de Riemann).** Una función f, definida y acotada en [a, b], es **integrable** si las sumas de Riemann se acercan todas a un mismo número I cuando la anchura del trozo más ancho tiende a cero, elijas como elijas la partición y los puntos cₖ. Ese número es la **integral** de f entre a y b:

∫ₐᵇ f(x) dx = I

«Se acercan todas» tiene el sentido preciso de los límites del capítulo 4: para cada tolerancia ε que propongas existe una anchura δ tal que **cualquier** suma de Riemann con trozos más estrechos que δ está a menos de ε de I. Es el juego ε-δ de aquel capítulo, con una diferencia: aquí el que quiere ganar tiene que acertar con todas las particiones y todas las elecciones de puntos a la vez, no con un solo x.

Hay una manera de comprobarlo que no obliga a probar infinitas elecciones de puntos. En cada trozo, toma el valor más alto que alcanza f (la suma resultante se llama **suma superior**) y el más bajo (**suma inferior**). Cualquier suma de Riemann de esa partición queda entre las dos, porque cada f(cₖ) está entre el mínimo y el máximo de su trozo. Si al estrechar los trozos la superior y la inferior se acercan a un mismo número, todas las demás, encajonadas entre ellas, también.

![Gráfica de una función que sube, baja y vuelve a subir entre 0 y 4, una curva suave con una cresta cerca de x = 1,2 y un valle cerca de x = 2,8. El intervalo está partido en 8 trozos. En cada trozo hay dos rectángulos superpuestos: uno amarillo claro cuya altura es el máximo de la función en el trozo, que sobresale por encima de la curva, y otro azul cuya altura es el mínimo, que se queda por debajo. El área amarilla visible entre los dos es la diferencia entre la suma superior y la inferior; la curva siempre pasa por la franja entre las dos alturas.](figures/10-upper-lower-sums.svg "Sumas superior (amarillo) e inferior (azul): cualquier suma de Riemann queda entre las dos")

Para el RC, como la corriente baja, el máximo de cada trozo está al principio y el mínimo al final: la suma superior es la suma por la izquierda y la inferior, la suma por la derecha. Las dos se acercan a 0,316060, y la diferencia entre ellas es exactamente (i(0) − i(1))·Δt, que se hace tan pequeña como quieras:

```python
for n in (10, 1000, 100_000):
    sup = suma_riemann(i, 0.0, 1.0, n, 0.0)
    inf = suma_riemann(i, 0.0, 1.0, n, 1.0)
    print(n, f"{inf:.7f} <= I <= {sup:.7f}", f"{(i(0) - i(1)) / n:.1e}")
```

```text
10 0.3005206 <= I <= 0.3321266 3.2e-02
1000 0.3159023 <= I <= 0.3162183 3.2e-04
100000 0.3160587 <= I <= 0.3160619 3.2e-06
```

Esto ya no es una estimación: es una **garantía**. Cualquier valor de la integral fuera del intervalo de la última línea es imposible, porque toda suma de Riemann con 100.000 trozos iguales está dentro. (Aquí la garantía se apoya en que la función baja; con una función que sube y baja, hay que buscar el máximo y el mínimo en cada trozo, y un ordenador solo puede buscarlos por muestreo, que ya no es una garantía.)

¿Qué funciones son integrables? El resultado que vas a usar siempre es este:

**Teorema.** Toda función **continua** en un intervalo cerrado [a, b] es integrable. También lo es toda función acotada en [a, b] que sea continua salvo en un número finito de puntos (por ejemplo, con unos cuantos saltos), y toda función monótona (que solo sube o solo baja).

La demostración del caso continuo no se da aquí: necesita una versión reforzada de la continuidad (la **continuidad uniforme**, que una función continua en un intervalo cerrado siempre tiene). La idea es la de la figura: si f es continua, en un trozo suficientemente estrecho no le da tiempo a cambiar mucho, así que su máximo y su mínimo en el trozo están muy cerca; y lo que hace falta es que eso pase **a la vez en todos los trozos** con una misma anchura, que es justo lo que garantiza la continuidad uniforme. Entonces la diferencia entre la suma superior y la inferior es como mucho «lo que cambia f en un trozo» × (b − a), y se va a cero.

Dos detalles de notación que confunden al principio:

- La variable de dentro es **muda**: ∫₀¹ i(t) dt, ∫₀¹ i(x) dx e ∫₀¹ i(s) ds son el mismo número, como `sum(f(k) for k in r)` y `sum(f(j) for j in r)` son la misma suma. Lo que importa son la función y los límites.
- La integral es **un número**, no una función: ∫₀¹ i(t) dt = 0,316 mC. Una integral cuyo límite de arriba cambia, como ∫₀ˣ i(t) dt, sí es una función de x (la carga acumulada hasta x), y es la protagonista del capítulo 11.

## Área con signo

Hasta aquí, todas las funciones eran positivas. ¿Qué pasa si f es negativa en parte del intervalo? En la suma de Riemann, f(cₖ)·Δxₖ es negativo en esos trozos y **resta**. La integral es un **área con signo**: lo que queda por encima del eje cuenta positivo y lo que queda por debajo, negativo.

Tiene sentido físico. Si el condensador se descarga, la corriente cambia de sentido: con el convenio de signos del capítulo 14 de *Circuitos*, se vuelve negativa, y la carga que sale resta de la que había entrado. La integral de la corriente es la carga **neta** que ha entrado.

El caso más claro es la senoidal de referencia del libro, la tensión de la red: 325 V de pico, 50 Hz, v(t) = 325·sin(2π·50·t). Durante el primer semiperiodo (10 ms) es positiva y durante el segundo, negativa, con la misma forma:

```python
red = lambda t: 325 * math.sin(2 * math.pi * 50 * t)        # V
print(round(suma_riemann(red, 0.0, 0.010, 1000), 4))  # => 2.069
print(round(suma_riemann(red, 0.010, 0.020, 1000), 4))  # => -2.069
print(abs(suma_riemann(red, 0.0, 0.020, 1000)) < 1e-12)  # => True
```

Medio periodo da 2,069 V·s; el otro medio, lo mismo con el signo cambiado; el periodo entero, cero (salvo el redondeo de la coma flotante). Que la integral de un periodo de una senoidal sea cero es la razón de que su **valor medio** sea cero, y por eso para la red se habla de valor eficaz, que no se anula (el capítulo 14 calcula de dónde salen los 230 V eficaces). El valor del semiperiodo, 2,069 V·s, sale exacto en el capítulo 11: es 2·325/(2π·50).

![Gráfica de un periodo de la senoidal de la red, v(t) = 325·sin(2π·50·t) V, de 0 a 20 ms, que sube hasta 325 V a los 5 ms, cruza el cero a los 10 ms y baja hasta −325 V a los 15 ms. El área entre la curva y el eje en el primer semiperiodo está sombreada en azul y rotulada con +2,069 V·s; la del segundo semiperiodo, por debajo del eje, está sombreada en amarillo y rotulada con −2,069 V·s. Un rótulo indica que la integral del periodo completo es cero.](figures/10-signed-area.svg "La integral es un área con signo: en un periodo de la senoidal, lo de arriba y lo de abajo se anulan")

Si lo que quieres es el área geométrica (la cantidad de pintura que haría falta para pintar la zona entre la curva y el eje), integra el valor absoluto, |f(x)|: la del periodo es 4,138 V·s. Es la cuenta que hace un rectificador de onda completa (capítulo 25 de *Circuitos*), que da la vuelta a los semiperiodos negativos.

## Propiedades

Las propiedades de la integral son las de las sumas. Cada una se cumple en **todas** las sumas de Riemann, y por eso se cumple en su límite. Merece la pena tenerlas a mano, porque son las que permiten partir una integral difícil en trozos fáciles.

**Linealidad.** La integral de una suma es la suma de las integrales, y las constantes salen fuera:

∫ₐᵇ (α·f(x) + β·g(x)) dx = α·∫ₐᵇ f(x) dx + β·∫ₐᵇ g(x) dx

En cada suma de Riemann, Σ (α·f(cₖ) + β·g(cₖ))·Δxₖ se separa en α·Σ f(cₖ)·Δxₖ + β·Σ g(cₖ)·Δxₖ con la propiedad distributiva.

**Aditividad respecto del intervalo.** Si a < b < c, integrar de a a c es integrar de a a b y luego de b a c:

∫ₐᶜ f(x) dx = ∫ₐᵇ f(x) dx + (integral de b a c de f(x) dx)

(Basta con usar particiones que tengan b entre sus puntos: la suma de a a c es la suma de las dos.) Para que esta regla valga con cualquier orden de a, b y c, se **define** la integral de b a a como −∫ₐᵇ f (recorrer el intervalo al revés cambia el signo, como si los Δx fueran negativos) e ∫ₐᵃ f = 0.

**Monotonía.** Si f(x) ≤ g(x) en todo el intervalo (y a < b), entonces ∫ₐᵇ f ≤ ∫ₐᵇ g. En particular, una función que no es negativa tiene integral que no es negativa.

**Cota.** Si m ≤ f(x) ≤ M en [a, b], entonces m·(b − a) ≤ ∫ₐᵇ f ≤ M·(b − a): el área está entre la del rectángulo bajo y la del alto. Y |∫ₐᵇ f| ≤ ∫ₐᵇ |f|: al integrar con signo, las partes pueden anularse, nunca reforzarse.

Con números, en el RC (con el punto medio y 10.000 trozos, que da diez cifras):

```python
def integral(f, a, b, n=10_000):
    return suma_riemann(f, a, b, n, 0.5)


g = lambda t: math.sin(t)
print(abs(integral(lambda t: 3 * i(t) - 2 * g(t), 0, 1) - (3 * integral(i, 0, 1) - 2 * integral(g, 0, 1))) < 1e-12)  # => True
print(abs(integral(i, 0, 1) + integral(i, 1, 3) - integral(i, 0, 3)) < 1e-8)  # => True
print(abs(integral(i, 1, 0) + integral(i, 0, 1)) < 1e-12)  # => True
print(i(1) * 1 <= integral(i, 0, 1) <= i(0) * 1)  # => True
```

La cota es la forma más barata de comprobar un resultado. En el primer segundo, la corriente nunca pasa de 0,5 mA ni baja de 0,18 mA, así que la carga está entre 0,18 y 0,5 mC: si alguien (o algo, como una IA o un programa con un error de unidades) te dice que es 0,6 mC o 0,06 mC, sin hacer ninguna integral sabes que está mal. Un 0,42 mC, en cambio, pasa esa cota. Para afinarla, parte el intervalo: en [0; 0,5] la corriente está entre 0,30 y 0,5 mA, y en [0,5; 1], entre 0,18 y 0,30, así que la carga está entre 0,5·(0,30 + 0,18) = 0,24 y 0,5·(0,5 + 0,30) = 0,40 mC. Ahora 0,42 también queda descartado. Partir y acotar es exactamente lo que hacen las sumas superior e inferior.

## Funciones que no se pueden integrar

La definición pide dos cosas: que la función esté **acotada** y que las sumas se pongan de acuerdo. Hay funciones que fallan en cada una, y conviene conocerlas porque marcan dónde se acaba la herramienta.

**Una función que no está acotada.** f(x) = 1/x en el intervalo (0, 1], completada con cualquier valor en 0 (por ejemplo, f(0) = 0). Cerca de 0 la función crece sin límite. En cualquier partición, el primer trozo empieza en 0, y en él la función toma valores tan grandes como quieras: eligiendo c₁ muy cerca de 0, la suma de Riemann sale tan grande como quieras.

```python
f = lambda x: 1 / x if x > 0 else 0.0
n = 100
dx = 1 / n
resto = sum(f((k + 0.5) * dx) * dx for k in range(1, n))
for c1 in (1e-3, 1e-6, 1e-9):
    print(c1, round(f(c1) * dx + resto, 1))
```

```text
0.001 14.6
1e-06 10004.6
1e-09 10000004.6
```

Misma partición de 100 trozos, distinto punto en el primer trozo: 14, 10.004 o diez millones. No hay número al que las sumas se acerquen, y la función no es integrable en el sentido de Riemann. Algunas funciones que explotan sí tienen una integral razonable, pero hay que definirla de otra forma (como un límite de integrales normales que se acercan al punto peligroso): son las **integrales impropias** del capítulo 15, y 1/x, en concreto, no la tiene.

Cuidado: un salto **no** es un problema. La función escalón que vale 0 hasta x = 1 y 1 a partir de ahí es acotada y solo tiene un punto malo; solo el trozo que contiene el salto queda «a medias», y su contribución, como mucho 1·Δx, se va a cero. Su integral de 0 a 2 es 1, como dice la geometría. La mayoría de las señales de la electrónica real (una onda cuadrada, un PWM, la corriente de un circuito que se conmuta) son de este tipo y se integran sin problema.

**Una función que salta en todas partes.** La **función de Dirichlet** vale 1 en los números racionales (las fracciones, como 1/3 o 7/2) y 0 en los irracionales (como √2 o π). Es acotada, pero en cualquier trozo, por estrecho que sea, hay racionales y hay irracionales. Así que en cada trozo el máximo es 1 y el mínimo es 0: la suma superior de **cualquier** partición de [0, 1] es 1 y la inferior, 0. Nunca se acercan, y la función no es integrable en el sentido de Riemann.

Este ejemplo no se puede programar, y la razón es instructiva: **todos los números en coma flotante son racionales**. Un `float` es una fracción cuyo denominador es una potencia de dos (capítulo 3 de *Cómo funciona un ordenador*), así que la función de Dirichlet evaluada en un ordenador vale siempre 1. Los irracionales no existen en un `float`: el `math.pi` de Python es una fracción muy cercana a π, no π.

```python
from fractions import Fraction

print(Fraction(math.pi))  # => 884279719003555/281474976710656
print(Fraction(math.sqrt(2)).denominator == 2 ** 52)  # => True
```

La función de Dirichlet parece un ejemplo de laboratorio, pero ejemplos como ella llevaron a una definición de integral más potente, la de Henri **Lebesgue** (1902), con la que sí es integrable (y su integral vale 0, porque en un sentido preciso hay «muchísimos más» irracionales que racionales). Esa integral es la que usan la teoría de la probabilidad y el análisis de Fourier avanzado; para todo lo de este libro, la de Riemann basta.

## Con el ordenador: la batería de un nodo de sensores

El capítulo 26 de *Electrónica digital y microcontroladores* calcula cuánto dura una pila en un sensor que duerme casi siempre y despierta una vez por segundo: unos 24 ms despierto a 10 mA, y el resto del segundo dormido a 7 µA. La carga que gasta en cada segundo es una integral de la corriente, y aquí la puedes hacer exacta, porque la corriente es constante a trozos: 10 mA × 0,024 s + 0,007 mA × 0,976 s.

Pero supón que no conoces el perfil y lo mides con un registrador que toma una muestra de corriente cada Δt y estima la carga con la suma de Riemann de las muestras. ¿Cada cuánto hay que muestrear?

```python
DESPIERTO_S = 0.024        # s despierto en cada periodo de 1 s
ACTIVO_MA, DORMIDO_MA = 10.0, 0.007
PILA_MAH = 2000


def i_nodo(t):
    return ACTIVO_MA if t % 1.0 < DESPIERTO_S else DORMIDO_MA


exacta = ACTIVO_MA * DESPIERTO_S + DORMIDO_MA * (1 - DESPIERTO_S)    # mA·s por segundo
print(round(exacta, 6), round(PILA_MAH / exacta / 24), "días")  # => 0.246832 338 días


def media_muestreada(dt, fase, duracion=60.0):
    """Corriente media estimada con muestras cada dt, la primera en t = fase."""
    n = round(duracion / dt)
    return sum(i_nodo(fase + k * dt) for k in range(n)) * dt / duracion


for dt in (0.001, 0.007, 0.1, 1.0):
    medias = [media_muestreada(dt, fase) for fase in (0.0003, 0.0503, 0.0903)]
    print(dt, [round(m, 4) for m in medias])
```

```text
0.001 [0.2468, 0.2468, 0.2468]
0.007 [0.2483, 0.246, 0.2483]
0.1 [1.0063, 0.007, 0.007]
1.0 [10.0, 0.007, 0.007]
```

Con una muestra cada milisegundo, la suma es exacta: el pulso dura 24 muestras justas. Con 7 ms (unas tres muestras por pulso, que no encajan con su duración), el error baja del 1 % y cambia según dónde caiga la primera muestra. Con 100 ms, la estimación es un disparate que depende de la suerte: 1,0 mA si una muestra de cada segundo cae en el pulso, 0,007 mA si ninguna lo hace. Con una muestra por segundo, las muestras caen siempre en el mismo punto del ciclo y el registrador «ve» una corriente constante: la pila duraría 8 días o 32 años, según la fase.

```python
for media in (10.0, 0.007):
    print(round(PILA_MAH / media / 24), "días")
```

```text
8 días
11905 días
```

La lección es la de la definición: la suma de Riemann solo se acerca a la integral cuando los trozos son **estrechos comparados con lo deprisa que cambia la función**. Muestrear a la misma frecuencia que la señal (o a un submúltiplo) es el caso extremo, y es el *aliasing* que el capítulo 12 de *Señales y control* estudia con la frecuencia. En un medidor de consumo real esto se resuelve integrando en analógico (un condensador que acumula carga, que es una integral exacta hecha por la física) o con muestras mucho más rápidas que el pulso más corto.

## Resumen

- La **integral** responde a «cuánto se acumula»: la carga a partir de la corriente, la distancia a partir de la velocidad, los bytes a partir del caudal.
- Se calcula partiendo el intervalo en trozos, multiplicando el valor de la función en un punto de cada trozo por su anchura y sumando: una **suma de Riemann**. La integral es el límite de esas sumas cuando los trozos se estrechan.
- ∫ₐᵇ f(x) dx es un **número**; la variable de dentro es muda y dx recuerda que es el límite de Δx. Sus unidades son las de f por las de x.
- La integral es el **área con signo** bajo la curva: lo que queda por debajo del eje resta. La de un periodo de una senoidal es cero.
- Las sumas por la izquierda y por la derecha tienen un error proporcional a Δx; la del punto medio, a Δx². Las sumas **superior** e **inferior** encierran la integral entre dos números.
- Toda función **continua** en un intervalo cerrado es integrable, y también las acotadas con un número finito de saltos. Una función **no acotada** (1/x cerca de 0) o que salta en todas partes (Dirichlet) no lo es en el sentido de Riemann.
- Propiedades: linealidad, aditividad respecto del intervalo, cambio de signo al invertir los límites, monotonía y cotas m·(b − a) ≤ ∫ ≤ M·(b − a).
- Una suma de muestras solo estima bien la integral si las muestras son densas comparadas con lo deprisa que cambia la señal.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La velocidad de un motor que arranca sube cada vez más despacio hasta su velocidad de régimen. Si estimas el ángulo girado con la suma de Riemann por la izquierda, ¿te sale de más o de menos? ¿Y por la derecha? ¿Cuál de las dos es la suma superior? Si la velocidad subiera y luego bajara, ¿seguiría siendo una de ellas la superior?</summary>

La velocidad sube, así que en cada trozo el valor del principio es el **menor**: los rectángulos por la izquierda se quedan por debajo de la curva y la suma por la izquierda sale **de menos**; por la derecha, de más. La suma por la derecha es la superior y la de la izquierda, la inferior: es el caso del coche de la sección de la distancia, al revés que el del RC, cuya corriente baja.

Si la velocidad sube y luego baja, en el trozo donde está el máximo el valor más alto no está en ningún extremo, sino dentro: ni la suma por la izquierda ni la de la derecha es la superior. Lo que sí se puede hacer es partir el intervalo en el máximo: a la izquierda, la función sube, y a la derecha, baja, y en cada parte vale el razonamiento anterior (es la aditividad respecto del intervalo).
</details>

<details class="ej" markdown="1">
<summary>2. Calcula ∫₀² x² dx **exactamente** a partir de la definición. Usa la suma por la derecha con n trozos iguales y la fórmula 1² + 2² + … + n² = n·(n + 1)·(2n + 1)/6. Comprueba la fórmula de la suma con fracciones exactas para n = 10 y n = 1000.</summary>

Con n trozos, Δx = 2/n y el final del trozo k es xₖ = 2k/n. La suma por la derecha es

Σₖ (2k/n)²·(2/n) = (8/n³)·Σₖ k² = (8/n³)·n·(n + 1)·(2n + 1)/6 = (8/6)·(1 + 1/n)·(2 + 1/n)

Al crecer n, 1/n se va a cero y la suma tiende a (8/6)·1·2 = 8/3 ≈ 2,6667. Con `Fraction` no hay redondeo de por medio y se ve que la fórmula y la suma coinciden exactamente:

```python
def suma_derecha_exacta(n):
    dx = Fraction(2, n)
    return sum((k * dx) ** 2 * dx for k in range(1, n + 1))


for n in (10, 1000):
    formula = Fraction(8, 6) * (1 + Fraction(1, n)) * (2 + Fraction(1, n))
    print(n, suma_derecha_exacta(n) == formula, float(formula))
```

```text
10 True 3.08
1000 True 2.670668
```

La suma de la derecha se pasa (x² sube) en (8/6)·(3/n + 1/n²) = 4/n + 4/(3n²): 0,41 con 10 trozos y 0,004 con 1000. Es la cuenta que hizo Arquímedes, hace más de 2200 años, para el área bajo una parábola, con triángulos en lugar de rectángulos. El capítulo 11 la hace en una línea.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: en un cortocircuito, un cable se calienta según la integral de i² (la **I²t** o integral de Joule): el capítulo 8 de *Instalaciones eléctricas y protecciones* exige I²t ≤ k²·S², con k = 115 para el cobre aislado con PVC. Con una corriente de falta de juguete que se amortigua como i(t) = 2000·e^(−t/0,01) A y un automático que corta a los 30 ms, ¿aguanta un cable de 1,5 mm²? ¿Cuántos trozos hacen falta para tener la I²t con un 0,1 % de error por la izquierda y por el punto medio?</summary>

La I²t es ∫₀^0,03 i(t)² dt, en A²·s. El límite del cable es 115²·1,5² = 29.756 A²·s.

```python
falta = lambda t: 2000 * math.exp(-t / 0.01)
cuadrado = lambda t: falta(t) ** 2
referencia = integral(cuadrado, 0.0, 0.03, 100_000)
print(round(referencia), round(115 ** 2 * 1.5 ** 2))  # => 19950 29756
for n in (10, 100, 1000):
    izq = suma_riemann(cuadrado, 0.0, 0.03, n, 0.0)
    med = suma_riemann(cuadrado, 0.0, 0.03, n, 0.5)
    print(n, f"{(izq - referencia) / referencia:+.4%}", f"{(med - referencia) / referencia:+.4%}")
```

```text
10 +32.9822% -1.4844%
100 +3.0300% -0.0150%
1000 +0.3003% -0.0001%
```

La I²t vale unos 19.950 A²·s y el cable aguanta (con un margen del 33 %). Por la izquierda, con 10 trozos el error es del 33 %: la función i² cae deprisa (como e^(−t/0,005), el doble de deprisa que la corriente) y en 3 ms baja a la mitad. Hacen falta más de 1000 trozos para bajar del 0,1 %. Con el punto medio bastan unos 40: el error del 1,5 % con 10 trozos baja con el cuadrado del número de trozos, y con 40 es dieciséis veces menor, un 0,09 %. La forma de la corriente es inventada para el ejercicio: en un cortocircuito real, la I²t que deja pasar un automático la da la gráfica de su fabricante, y el capítulo 5 de *Instalaciones eléctricas y protecciones* explica cómo se usa.
</details>
