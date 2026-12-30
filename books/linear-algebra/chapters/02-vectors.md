# Vectores

Un buscador de documentos moderno no busca palabras: busca significados. Cada texto se convierte, con un modelo entrenado, en una lista de unos cientos de números, su *embedding*, y la pregunta del usuario también. Para decidir qué documentos se parecen a la pregunta, el buscador hace una sola cuenta con cada par de listas, y esa cuenta es la misma que da la potencia de un motor trifásico, la componente activa de una corriente alterna y el brillo de un triángulo iluminado en un videojuego: el **producto escalar**. Para entender por qué una sola operación sirve para cosas tan distintas hay que entender primero qué es un vector, y verlo de dos formas a la vez: como una flecha y como una lista de números.

En este capítulo vas a sumar vectores y multiplicarlos por números, a medir su longitud y el ángulo que forman, a demostrar la desigualdad de Cauchy-Schwarz (la que garantiza que hablar de ángulos tiene sentido en 384 dimensiones), a proyectar un vector sobre otro y a usar el producto vectorial en 3D. Al final programarás el buscador de juguete. Todo con funciones de cuatro líneas que escribirás tú.

## Flechas y listas

Un robot de reparto se mueve 3 m hacia el este y 1 m hacia el norte. Ese desplazamiento tiene una **longitud** (unos 3,2 m) y una **dirección** (un poco al norte del este), y se dibuja como una flecha. No importa desde dónde salga el robot: el mismo desplazamiento desde otro punto es la misma flecha trasladada. Eso es un **vector** en el sentido de la física: una magnitud con dirección, como una velocidad, una fuerza o un campo eléctrico.

Si pones unos ejes, la flecha queda descrita por dos números: cuánto avanza en x y cuánto en y. El desplazamiento del robot es **v** = (3, 1). En el espacio harían falta tres, (x, y, z). Y aquí está el salto que hace útil al álgebra lineal: una vez que el vector es una lista de números, nada impide que la lista tenga cinco, cien o un millón de números, aunque ya no se pueda dibujar:

- Las lecturas de cinco sensores de temperatura en un instante: (21,3; 22,0; 21,8; 35,2; 21,9).
- Un color en pantalla: (rojo, verde, azul) = (255, 128, 0).
- Una señal muestreada: 200 muestras de la tensión de la red forman un vector de 200 componentes (capítulo 12 de *Señales y control*).
- Las tensiones de los nodos del puente de referencia: (Vt, Va, Vb).
- El *embedding* de un texto: 384 números.

El conjunto de todas las listas de n números reales se llama **Rⁿ**: R² es el plano, R³ el espacio. Cada número de la lista es una **componente** del vector, y se escribe v₁, v₂, …, vₙ. En Python, un vector es una lista, con la advertencia del capítulo 1: `v[0]` es v₁.

La pregunta natural es qué se puede hacer con estas listas que tenga sentido. Para los vectores del plano la respuesta se ve en el dibujo, y la gracia es que las mismas operaciones, hechas componente a componente, siguen teniendo sentido con cualquier número de componentes.

## Sumar y multiplicar por un número

Si el robot hace primero el desplazamiento **u** = (3, 1) y después **v** = (1, 2), acaba en (4, 3): las componentes se suman. En el dibujo, la flecha de **v** se pone a continuación de la de **u**, y la suma va del principio de la primera al final de la segunda. Da igual el orden: **v** seguida de **u** llega al mismo sitio, y las dos rutas forman un paralelogramo cuya diagonal es **u** + **v**.

![Gráfica en el plano x-y con tres vectores que salen del origen: u = (3, 1) en azul, v = (1, 2) en amarillo y su suma u + v = (4, 3) en negro. Dos flechas discontinuas completan el paralelogramo: una copia de v que sale de la punta de u y una copia de u que sale de la punta de v, y las dos llegan a (4, 3). Otra flecha gris discontinua va de la punta de u a la punta de v: es la resta v − u = (−2, 1).](figures/02-vector-sum.svg "La suma es poner una flecha a continuación de la otra; la diagonal del paralelogramo es u + v, y v − u va de la punta de u a la de v")

Multiplicar un vector por un número c, un **escalar**, multiplica cada componente: 2·**u** = (6, 2) es una flecha en la misma dirección y el doble de larga, y −0,5·**v** = (−0,5, −1) apunta al lado contrario con la mitad de longitud. La **resta** **v** − **u** = **v** + (−1)·**u** es la flecha que va de la punta de **u** a la punta de **v**: si **u** y **v** son posiciones, **v** − **u** es el desplazamiento de una a otra.

```python
import math


def suma(u, v):
    return [a + b for a, b in zip(u, v, strict=True)]


def escala(c, v):
    return [c * a for a in v]


def resta(u, v):
    return [a - b for a, b in zip(u, v, strict=True)]


u, v = [3.0, 1.0], [1.0, 2.0]
print(suma(u, v), escala(2, u), escala(-0.5, v), resta(v, u))  # => [4.0, 3.0] [6.0, 2.0] [-0.5, -1.0] [-2.0, 1.0]
```

El `strict=True` de `zip` hace que sumar dos vectores de distinta longitud sea un error en lugar de cortar en silencio por el más corto, que es lo que haría `zip` sin él. En el plano no tiene sentido sumar (3, 1) y (1, 2, 5), y en un programa es un fallo que conviene que salte.

Estas dos operaciones cumplen las reglas que esperas de los números: la suma es conmutativa y asociativa, c·(**u** + **v**) = c·**u** + c·**v**, (c + d)·**u** = c·**u** + d·**u**, y el vector **0** = (0, 0, …) no cambia nada al sumarlo. Todas salen de que se cumplen en cada componente. El capítulo 10 les da la vuelta: cualquier cosa que se pueda sumar y escalar con esas reglas (polinomios, señales, funciones) es un **espacio vectorial**, y todo lo de este libro vale para ella.

## Combinaciones lineales

Sumar múltiplos de varios vectores da una **combinación lineal**: c₁·**v**₁ + c₂·**v**₂ + … + cₖ·**v**ₖ. Ya salió en el capítulo 1, en la imagen por columnas de un sistema: resolver A·**x** = **b** es encontrar con qué pesos hay que combinar las columnas de A para obtener **b**.

Con **u** = (3, 1) y **v** = (1, 2), ¿qué puntos del plano se pueden alcanzar? Todos. Para llegar a (7, 4) hay que resolver c₁·(3, 1) + c₂·(1, 2) = (7, 4), que son dos ecuaciones, 3c₁ + c₂ = 7 y c₁ + 2c₂ = 4, con solución c₁ = 2, c₂ = 1. Para cualquier otro punto saldrían otros pesos, pero siempre hay unos. En cambio, con **u** = (3, 1) y **w** = (6, 2) = 2·**u**, todas las combinaciones c₁·**u** + c₂·**w** = (c₁ + 2c₂)·**u** caen en la recta de **u**: el segundo vector no aporta ninguna dirección nueva.

```python
print(suma(escala(2, u), escala(1, v)))  # => [7.0, 4.0]
w = escala(2, u)
print([suma(escala(c1, u), escala(c2, w)) for c1, c2 in ((1, 0), (-1, 1), (3, -1))])  # => [[3.0, 1.0], [3.0, 1.0], [3.0, 1.0]]
```

Pesos distintos, mismo resultado: con **u** y **w** hay infinitas formas de llegar a (3, 1) y ninguna de llegar a (7, 4). Es la diferencia entre dos vectores **independientes**, que llenan el plano, y dos **dependientes**, que se quedan en una recta. Las ideas de **independencia**, **espacio generado**, **base** y **dimensión** que formalizan esto son el capítulo 10.

## El producto escalar

Compras 3 kg de patatas a 1,20 €/kg, 10 huevos a 0,35 € y 2 litros de aceite a 2,50 €. El total es 3·1,20 + 10·0,35 + 2·2,50 = 12,10 €: multiplicas componente a componente el vector de cantidades por el de precios y sumas. Esa cuenta es el **producto escalar**:

**u**·**v** = u₁·v₁ + u₂·v₂ + … + uₙ·vₙ

Toma dos vectores y devuelve un número (un escalar, de ahí el nombre). Ya lo has usado sin nombrarlo: cada elemento de A·**x** es el producto escalar de una fila de A por **x**. Y sale en la física: la potencia instantánea de un sistema trifásico es v_a·i_a + v_b·i_b + v_c·i_c, el producto escalar del vector de las tres tensiones por el de las tres corrientes (capítulo 23 de *Máquinas eléctricas y accionamientos*); el trabajo de una fuerza a lo largo de un desplazamiento es **F**·**d** (capítulo 2 de *Electromagnetismo y ondas*).

```python
def dot(u, v):
    return sum(a * b for a, b in zip(u, v, strict=True))


print(round(dot([3, 10, 2], [1.20, 0.35, 2.50]), 2))  # => 12.1
print(dot(u, v), dot(v, u))  # => 5.0 5.0
```

Las propiedades salen de la definición en una línea: es **simétrico** (**u**·**v** = **v**·**u**), **lineal** en cada vector ((c·**u** + **w**)·**v** = c·(**u**·**v**) + **w**·**v**) y **positivo**: **v**·**v** = v₁² + v₂² + … nunca es negativo, y solo vale cero si todas las componentes son cero. Lo que no dice la definición es qué **significa** ese número. Para eso hacen falta la longitud y el ángulo.

## Longitud y distancia

La longitud de (3, 4) es 5, por Pitágoras: √(3² + 4²). En el espacio, la diagonal de una caja de lados 1, 2 y 2 mide √(1 + 4 + 4) = 3 (Pitágoras dos veces: primero la diagonal de la base, luego con la altura). En general, la **norma** (euclídea) de un vector es

‖**v**‖ = √(v₁² + v₂² + … + vₙ²) = √(**v**·**v**)

y la **distancia** entre dos puntos es la norma de su diferencia, ‖**u** − **v**‖. Un vector de norma 1 es **unitario**; para fabricar uno con la dirección de **v** basta con dividirlo por su norma, **v**/‖**v**‖, que se llama **normalizar**.

```python
def norma(v):
    return math.sqrt(dot(v, v))


print(norma([3, 4]), norma([1, 2, 2]))  # => 5.0 3.0
unitario = escala(1 / norma(u), u)
print([round(x, 4) for x in unitario], round(norma(unitario), 12))  # => [0.9487, 0.3162] 1.0
print(round(norma(resta(u, v)), 4), round(math.sqrt(5), 4))  # => 2.2361 2.2361
```

Una aplicación que ya conoces sin saberlo: el **valor eficaz**. Si muestreas una senoidal de 325 V de pico en N instantes repartidos a lo largo de un periodo, el valor eficaz es la raíz de la media de los cuadrados (capítulo 14 de *Cálculo*), es decir, la norma del vector de muestras dividida por √N:

```python
N = 200
muestras = [325 * math.sin(2 * math.pi * k / N) for k in range(N)]
print(round(norma(muestras) / math.sqrt(N), 4), round(325 / math.sqrt(2), 4))  # => 229.8097 229.8097
```

Sale exactamente el pico entre √2, los 230 V de la red. La norma de una señal muestreada mide su energía, y esa idea, que las señales son vectores y que su «longitud» es su energía, es la base de las series de Fourier (capítulo 4 de *Señales y control*) y de la compresión del capítulo 22.

## El ángulo

En el plano, dos vectores forman un ángulo θ que se puede medir con un transportador. La sorpresa es que el producto escalar lo da sin transportador:

**u**·**v** = ‖**u**‖·‖**v**‖·cos θ

**Demostración**, en el plano o en el espacio, donde el ángulo ya tiene un significado geométrico. Los vectores **u**, **v** y **u** − **v** forman un triángulo (la resta va de la punta de **v** a la de **u**). El teorema del coseno, la versión de Pitágoras para un triángulo cualquiera, dice que ‖**u** − **v**‖² = ‖**u**‖² + ‖**v**‖² − 2·‖**u**‖·‖**v**‖·cos θ. Por otro lado, desarrollando con las propiedades del producto escalar:

‖**u** − **v**‖² = (**u** − **v**)·(**u** − **v**) = **u**·**u** − 2·**u**·**v** + **v**·**v** = ‖**u**‖² + ‖**v**‖² − 2·**u**·**v**

Igualando las dos expresiones, los términos ‖**u**‖² y ‖**v**‖² se cancelan y queda **u**·**v** = ‖**u**‖·‖**v**‖·cos θ. ∎

Leída al revés, la fórmula **define** el ángulo entre dos vectores de cualquier dimensión: cos θ = **u**·**v**/(‖**u**‖·‖**v**‖). De ahí salen las tres lecturas del signo del producto escalar:

- **Positivo**: el ángulo es agudo, los vectores apuntan «hacia el mismo lado».
- **Cero**: el ángulo es recto. Los vectores son **ortogonales** (perpendiculares, en el plano). Es la propiedad más útil de todo el libro: los capítulos 12 a 14 construyen sobre ella.
- **Negativo**: el ángulo es obtuso, apuntan a lados contrarios.

```python
def angulo(u, v):
    return math.degrees(math.acos(dot(u, v) / (norma(u) * norma(v))))


print(round(angulo([3, 4], [4, 3]), 2), angulo([1, 0], [0, 1]))  # => 16.26 90.0
print(round(angulo([1, 1, 1], [1, 0, 0]), 2))  # => 54.74
```

El último es el ángulo entre la diagonal de un cubo y una de sus aristas, 54,74°, algo nada evidente de ver y que el producto escalar da en una línea: (1, 1, 1)·(1, 0, 0) = 1, las normas son √3 y 1, y cos θ = 1/√3.

## La desigualdad de Cauchy-Schwarz

Para que la definición de ángulo tenga sentido en 384 dimensiones, donde no hay transportador ni triángulo que dibujar, el cociente **u**·**v**/(‖**u**‖·‖**v**‖) tiene que caer entre −1 y 1; si no, no habría ningún ángulo con ese coseno. Que siempre cae ahí es un teorema.

**Teorema (desigualdad de Cauchy-Schwarz).** Para cualesquiera vectores **u** y **v** de Rⁿ, |**u**·**v**| ≤ ‖**u**‖·‖**v**‖, y la igualdad se da solo si uno es múltiplo del otro.

**Demostración.** Si **v** = **0**, los dos lados valen 0. Si no, mira el vector **u** − t·**v** para un número t cualquiera. Su norma al cuadrado nunca es negativa:

0 ≤ ‖**u** − t·**v**‖² = ‖**u**‖² − 2t·(**u**·**v**) + t²·‖**v**‖²

El lado derecho es una parábola en t, que nunca baja de 0. Su mínimo está donde su derivada (capítulo 7 de *Cálculo*) se anula: −2·(**u**·**v**) + 2t·‖**v**‖² = 0, en t* = **u**·**v**/‖**v**‖². Sustituyendo t*:

0 ≤ ‖**u**‖² − 2·(**u**·**v**)²/‖**v**‖² + (**u**·**v**)²/‖**v**‖² = ‖**u**‖² − (**u**·**v**)²/‖**v**‖²

Multiplicando por ‖**v**‖², que es positivo, (**u**·**v**)² ≤ ‖**u**‖²·‖**v**‖², y tomando raíces, la desigualdad. La igualdad exige ‖**u** − t*·**v**‖ = 0, es decir, **u** = t*·**v**. ∎

Fíjate en que la demostración no ha usado ni dibujos ni la dimensión: solo que la norma al cuadrado no es negativa y que el producto escalar es lineal y simétrico. Por eso vale en cualquier espacio con un producto escalar, incluidos los de funciones. Comprobarlo con números no demuestra nada, pero cazaría un error en el código:

```python
import random

rng = random.Random(2026)
peor = 0.0
for _ in range(10_000):
    n = rng.randint(2, 50)
    a = [rng.gauss(0, 1) for _ in range(n)]
    b = [rng.gauss(0, 1) for _ in range(n)]
    peor = max(peor, abs(dot(a, b)) / (norma(a) * norma(b)))
print(peor <= 1, round(peor, 3))  # => True 1.0
print(round(abs(dot(u, escala(-3, u))) / (norma(u) * norma(escala(-3, u))), 12))  # => 1.0
```

Diez mil pares al azar se quedan todos por debajo de 1 (el peor, en dimensión 2, roza el 1 porque dos vectores al azar del plano pueden salir casi alineados). Y un vector frente a un múltiplo suyo da exactamente 1: la igualdad del teorema.

De Cauchy-Schwarz sale otra desigualdad que usarás para acotar errores: la **desigualdad triangular**, ‖**u** + **v**‖ ≤ ‖**u**‖ + ‖**v**‖ (un lado de un triángulo no es más largo que los otros dos juntos). Basta con desarrollar ‖**u** + **v**‖² = ‖**u**‖² + 2·**u**·**v** + ‖**v**‖² y acotar **u**·**v** por ‖**u**‖·‖**v**‖: queda (‖**u**‖ + ‖**v**‖)². El capítulo 8 la usa para medir cuánto puede crecer un error de redondeo.

## Proyectar un vector sobre otro

Por un cable circula una corriente alterna de 10 A eficaces retrasada 30° respecto a la tensión de 230 V. Con los fasores del capítulo 21 de *Circuitos* escritos como vectores del plano (parte real, parte imaginaria), **V** = (230, 0) e **I** = (10·cos(−30°), 10·sen(−30°)). Solo la parte de la corriente que va en la dirección de la tensión transporta potencia activa; la otra, perpendicular, va y vuelve. Separar esas dos partes es **proyectar**.

La **proyección** de **u** sobre la dirección de **v** es el vector de esa dirección que queda «debajo» de **u** cuando lo iluminas perpendicularmente:

proy_**v**(**u**) = (**u**·**v**/**v**·**v**)·**v**

El número **u**·**v**/**v**·**v** dice cuántas veces cabe **v** en la sombra de **u**. La fórmula se justifica con una condición: lo que sobra, **r** = **u** − proy_**v**(**u**), tiene que ser perpendicular a **v**. Y lo es: **r**·**v** = **u**·**v** − (**u**·**v**/**v**·**v**)·(**v**·**v**) = 0. Además, de todos los múltiplos de **v**, la proyección es el más cercano a **u** (el ejercicio 1 lo demuestra con Pitágoras). Esa idea, «el punto más cercano es el que deja el error perpendicular», es la de mínimos cuadrados del capítulo 13.

![Gráfica en el plano x-y con dos vectores que salen del origen: u = (2, 3) en negro y v = (4, 1) en azul, con un arco que marca el ángulo θ entre ellos. Sobre la recta de v, en amarillo, la proyección de u, (11/17)·v ≈ (2,59; 0,65). Una línea discontinua gris baja de la punta de u a la punta de la proyección; es el resto r = u − proyección, perpendicular a v, con una marca de ángulo recto.](figures/02-projection.svg "La proyección de u sobre v deja un resto perpendicular a v")

```python
def proyeccion(u, v):
    return escala(dot(u, v) / dot(v, v), v)


V = [230.0, 0.0]
I = [10 * math.cos(math.radians(-30)), 10 * math.sin(math.radians(-30))]
activa = proyeccion(I, V)
reactiva = resta(I, activa)
print([round(x, 4) + 0.0 for x in activa], [round(x, 4) + 0.0 for x in reactiva])  # => [8.6603, 0.0] [0.0, -5.0]
print(round(dot(reactiva, V), 9) + 0.0, round(dot(V, I), 1))  # => 0.0 1991.9
```

La componente activa es 8,66 A (10·cos 30°) y la reactiva, −5 A, perpendicular a la tensión. El producto escalar **V**·**I** = 230·8,66 = 1991,9 W es la potencia activa: V·I·cos φ, el factor de potencia del capítulo 24 de *Circuitos* escrito como un producto escalar. (El `+ 0.0` convierte el −0,0 que deja el redondeo en 0,0, solo para que la salida se lea mejor.)

## El producto vectorial

En el espacio hay otra multiplicación de vectores, que solo existe en tres dimensiones y que devuelve un vector: el **producto vectorial**,

**u** × **v** = (u₂·v₃ − u₃·v₂, u₃·v₁ − u₁·v₃, u₁·v₂ − u₂·v₁)

La fórmula no se recuerda fácil (cada componente usa las otras dos, en orden cíclico), pero lo que da sí:

- **u** × **v** es **perpendicular** a **u** y a **v**. Compruébalo con el producto escalar: **u**·(**u** × **v**) = u₁u₂v₃ − u₁u₃v₂ + u₂u₃v₁ − u₂u₁v₃ + u₃u₁v₂ − u₃u₂v₁ = 0, porque los seis términos se anulan por parejas.
- Su **longitud** es ‖**u**‖·‖**v**‖·sen θ, el **área del paralelogramo** que forman **u** y **v**.
- Su **sentido** lo da la regla de la mano derecha: si los dedos van de **u** a **v**, el pulgar apunta a **u** × **v**. Por eso **v** × **u** = −(**u** × **v**): no es conmutativo.

En *Electromagnetismo y ondas* (capítulo 2) es la herramienta de las fuerzas magnéticas y los pares, **F** = q·**v** × **B** y **τ** = **r** × **F**. En un programa, su uso más frecuente es calcular la **normal** de un triángulo, el vector perpendicular a su superficie. Los modelos 3D están hechos de triángulos, y la normal decide cuánta luz recibe cada uno: el brillo de una superficie mate es proporcional al coseno del ángulo entre la normal y la dirección de la luz (la ley de Lambert), es decir, al producto escalar de los dos vectores unitarios.

```python
def cruz(u, v):
    return [u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0]]


print(cruz([1, 0, 0], [0, 1, 0]), cruz([0, 1, 0], [1, 0, 0]))  # => [0, 0, 1] [0, 0, -1]
A, B, C = [0.0, 0.0, 0.0], [2.0, 0.0, 1.5], [0.0, 3.0, 0.0]
n = cruz(resta(B, A), resta(C, A))
print(n, dot(n, resta(B, A)), dot(n, resta(C, A)))  # => [-4.5, 0.0, 6.0] 0.0 0.0
print(norma(n), norma(n) / 2)  # => 7.5 3.75
luz = [0.0, 0.0, 1.0]
print(dot(escala(1 / norma(n), n), luz))  # => 0.8
```

![Dibujo en perspectiva de unos ejes x, y, z con un triángulo azul de vértices A en el origen, B = (2, 0, 1,5) y C = (0, 3, 0). Desde A salen las aristas B − A y C − A como flechas. Desde el centro del triángulo sale, en amarillo, la normal n = (B − A) × (C − A) = (−4,5; 0; 6), de longitud 7,5, perpendicular al triángulo. Una flecha gris que baja desde arriba representa la luz que llega en la dirección del eje z; el coseno entre la luz y la normal es 0,8.](figures/02-triangle-normal.svg "La normal de un triángulo es el producto vectorial de dos aristas; su producto escalar con la luz da el brillo")

La normal sale perpendicular a las dos aristas, su longitud es 7,5 y el área del triángulo, la mitad del paralelogramo, 3,75. Con luz que cae desde arriba (en la dirección del eje z), el brillo relativo de la cara es 0,8. El orden de los vértices importa: con A, C, B la normal saldría al revés, (4,5; 0; −6), y el motor gráfico creería que el triángulo da la espalda a la cámara. Por eso los formatos de modelos 3D fijan un sentido para recorrer los vértices de cada cara.

En el plano no hay producto vectorial, pero su tercera componente sí sirve: para **u** = (u₁, u₂) y **v** = (v₁, v₂), el número u₁·v₂ − u₂·v₁ es el área con signo del paralelogramo. Es positivo si **v** está a la izquierda de **u** (girando en sentido antihorario) y negativo si está a la derecha. Es la prueba de orientación con la que trabajan casi todos los algoritmos de geometría computacional, y en el capítulo 7 reaparecerá con otro nombre: el **determinante** de la matriz de columnas **u** y **v**.

## Con el ordenador: un buscador semántico de juguete

Seis documentos y una pregunta, cada uno convertido en un vector. En un buscador real, los vectores salen de un modelo entrenado y tienen cientos de componentes cuyo significado no se puede leer una a una; aquí son de cinco componentes, puestas a mano, que miden cuánto habla cada texto de electrónica, programación, cocina, deporte y finanzas, para que puedas seguir la cuenta. El buscador ordena los documentos por **similitud coseno**, el coseno del ángulo entre el vector del documento y el de la pregunta:

```python
documentos = {
    "Cómo elegir un condensador de desacoplo": [0.9, 0.2, 0.0, 0.0, 0.1],
    "Depurar un servidor FastAPI lento": [0.1, 0.9, 0.0, 0.0, 0.2],
    "Receta de paella valenciana": [0.0, 0.0, 0.95, 0.1, 0.0],
    "Firmware para un ATmega en C": [0.7, 0.7, 0.0, 0.0, 0.0],
    "Entrenar para una maratón": [0.0, 0.0, 0.2, 0.9, 0.0],
    "Presupuesto de una placa de cuatro capas": [0.6, 0.1, 0.0, 0.0, 0.7],
}
pregunta = [0.6, 0.8, 0.0, 0.0, 0.0]      # «programar un microcontrolador»


def coseno(u, v):
    return dot(u, v) / (norma(u) * norma(v))


ranking = sorted(documentos, key=lambda t: coseno(pregunta, documentos[t]), reverse=True)
for titulo in ranking:
    e = documentos[titulo]
    print(f"{coseno(pregunta, e):.3f}  {norma(resta(pregunta, e)):.3f}  {titulo}")
print(ranking[0])  # => Firmware para un ATmega en C
```

```text
0.990  0.141  Firmware para un ATmega en C
0.841  0.548  Depurar un servidor FastAPI lento
0.755  0.678  Cómo elegir un condensador de desacoplo
0.474  0.990  Presupuesto de una placa de cuatro capas
0.000  1.383  Receta de paella valenciana
0.000  1.360  Entrenar para una maratón
```

El documento del firmware gana, con un coseno de 0,99: apunta casi en la misma dirección que la pregunta. La paella y la maratón dan exactamente 0: sus vectores son ortogonales al de la pregunta, porque no comparten ninguna componente distinta de cero. La segunda columna es la distancia euclídea, que en este caso ordena casi igual. ¿Por qué no usar la distancia, entonces? Porque la longitud de un *embedding* suele depender de cosas que no son el tema (lo largo que es el texto, lo repetitivo que es), y la dirección no. Mira lo que pasa con un documento que habla de lo mismo que el del firmware pero «con más fuerza», un vector tres veces más largo:

```python
largo = escala(3, documentos["Firmware para un ATmega en C"])
print(round(coseno(pregunta, largo), 3), round(norma(resta(pregunta, largo)), 3))  # => 0.99 1.985
```

El coseno no cambia (multiplicar un vector por un número positivo no cambia su dirección), pero la distancia pasa de 0,141 a 1,985: con la distancia, el mismo tema en un texto más largo quedaría detrás de la paella. Un detalle de implementación que verás en las bibliotecas: si los vectores se **normalizan** al guardarlos, ‖**e**‖ = 1 para todos, y el coseno se reduce al producto escalar, una suma de productos sin raíces ni divisiones. Por eso tantas bases de datos vectoriales ofrecen el producto escalar como medida de similitud.

El coste es el de un producto escalar por documento: con un millón de documentos y vectores de 768 componentes, 768 millones de multiplicaciones por pregunta. Escrito como una matriz de un millón de filas (una por documento) por el vector de la pregunta, es una sola multiplicación matriz por vector, la operación que el capítulo 4 enseña a hacer deprisa. Para colecciones más grandes, los buscadores usan índices que solo comparan con una parte de los documentos y aceptan perder de vez en cuando el mejor; eso ya es otro libro.

## Resumen

- Un **vector** es a la vez una flecha (longitud y dirección) y una lista de números (sus componentes). Rⁿ es el conjunto de las listas de n números; la lista no tiene por qué poder dibujarse.
- Sumar vectores y multiplicarlos por escalares se hace componente a componente; en el plano, sumar es encadenar flechas (regla del paralelogramo). Una **combinación lineal** es una suma de múltiplos.
- **Producto escalar**: **u**·**v** = Σ uᵢvᵢ. Es simétrico, lineal y **v**·**v** ≥ 0. **Norma**: ‖**v**‖ = √(**v**·**v**); distancia ‖**u** − **v**‖; el valor eficaz de una señal muestreada es su norma entre √N.
- **u**·**v** = ‖**u**‖‖**v**‖cos θ (teorema del coseno). Producto escalar cero = **ortogonales**.
- **Cauchy-Schwarz**: |**u**·**v**| ≤ ‖**u**‖‖**v**‖, con igualdad solo para vectores paralelos; hace que el ángulo tenga sentido en cualquier dimensión e implica la desigualdad triangular.
- **Proyección**: proy_**v**(**u**) = (**u**·**v**/**v**·**v**)·**v**; el resto es perpendicular a **v** y la proyección es el múltiplo de **v** más cercano a **u**.
- **Producto vectorial** (solo en 3D): perpendicular a los dos, de longitud igual al área del paralelogramo, con el sentido de la mano derecha; da la normal de un triángulo.
- **Similitud coseno**: la dirección compara significados sin que influya la longitud; con vectores normalizados es un producto escalar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Demuestra que, de todos los múltiplos t·v, el más cercano a u es la proyección. Pista: escribe u − t·v como (u − p) + (p − t·v), con p la proyección, y usa Pitágoras.</summary>

Llama **p** = proy_**v**(**u**) y **r** = **u** − **p**, que es perpendicular a **v**. Para cualquier t,

**u** − t·**v** = **r** + (**p** − t·**v**)

y **p** − t·**v** es un múltiplo de **v** (porque **p** lo es), así que es perpendicular a **r**. Con dos vectores perpendiculares, el producto cruzado del desarrollo se anula y la norma al cuadrado de la suma es la suma de las normas al cuadrado (Pitágoras):

‖**u** − t·**v**‖² = ‖**r**‖² + ‖**p** − t·**v**‖²

El primer término no depende de t, y el segundo es mínimo, cero, cuando t·**v** = **p**. Ningún otro múltiplo de **v** está más cerca. Con números:

```python
u_, v_ = [2.0, 3.0], [4.0, 1.0]
mejor_t = min((k / 1000 for k in range(-2000, 2001)), key=lambda t: norma(resta(u_, escala(t, v_))))
print(mejor_t, round(dot(u_, v_) / dot(v_, v_), 3))  # => 0.647 0.647
```

La búsqueda a lo bruto encuentra t = 0,647 y la fórmula da 11/17 = 0,647. Es la misma demostración que el capítulo 13 hace con un subespacio entero en lugar de una recta.
</details>

<details class="ej" markdown="1">
<summary>2. Un motor de un juego tiene a un guardia en (2, 1) mirando en la dirección (1, 1) y a la jugadora en (5, 2). ¿Está la jugadora delante o detrás del guardia? ¿A su izquierda o a su derecha? ¿Entra en su campo de visión de 90° (45° a cada lado)?</summary>

Todo sale del vector que va del guardia a la jugadora, **d** = (5, 2) − (2, 1) = (3, 1), y de la dirección de la mirada, **m** = (1, 1):

```python
guardia, mirada, jugadora = [2.0, 1.0], [1.0, 1.0], [5.0, 2.0]
d = resta(jugadora, guardia)
delante = dot(mirada, d) > 0
izquierda = mirada[0] * d[1] - mirada[1] * d[0] > 0
print(delante, izquierda, round(angulo(mirada, d), 2), angulo(mirada, d) <= 45)  # => True False 26.57 True
```

El producto escalar **m**·**d** = 4 es positivo: la jugadora está delante (el ángulo es agudo). El área con signo m₁·d₂ − m₂·d₁ = 1·1 − 1·3 = −2 es negativa: está a la derecha de la mirada. Y el ángulo, 26,57°, es menor que 45°, así que el guardia la ve. Ninguna de las tres preguntas ha necesitado trigonometría para decidirse; el arcocoseno solo hace falta si quieres el ángulo en grados, y un juego que compara contra un ángulo fijo se lo ahorra comparando **m**·**d** con ‖**m**‖·‖**d**‖·cos 45°, que se calcula una vez.
</details>

<details class="ej" markdown="1">
<summary>3. Un sistema trifásico equilibrado tiene tensiones de 325 V de pico desfasadas 120° y corrientes de 14 A de pico retrasadas 30° respecto a sus tensiones. Calcula la potencia instantánea p = v·i (producto escalar de los vectores de tres fases) en varios instantes. ¿Qué observas?</summary>

```python
def fases(pico, theta):
    return [pico * math.cos(theta - 2 * math.pi * k / 3) for k in range(3)]


potencias = []
for k in range(8):
    theta = 2 * math.pi * k / 8
    potencias.append(dot(fases(325, theta), fases(14, theta - math.radians(30))))
print([round(p, 1) for p in potencias])  # => [5910.6, 5910.6, 5910.6, 5910.6, 5910.6, 5910.6, 5910.6, 5910.6]
print(round(1.5 * 325 * 14 * math.cos(math.radians(30)), 1))  # => 5910.6
```

La potencia instantánea es **constante**: 5910,6 W en cualquier instante, aunque cada tensión y cada corriente oscile. En monofásico, la potencia instantánea pulsa al doble de la frecuencia de la red; en trifásico equilibrado, las pulsaciones de las tres fases se cancelan en la suma. El valor es (3/2)·V̂·Î·cos φ, el del capítulo 23 de *Máquinas eléctricas y accionamientos*, y es la razón de que un motor trifásico dé un par sin rizado y de que la potencia en trifásico se transporte con menos cobre. Visto como vectores de tres componentes, en cada instante **v** e **i** tienen la misma longitud que en cualquier otro y forman el mismo ángulo, 30°: los dos giran juntos, y el producto escalar solo depende de las longitudes y del ángulo.
</details>
