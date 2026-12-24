# Análisis nodal y por mallas

Las leyes de Kirchhoff (capítulo 7) y las reglas de serie, paralelo y divisores (capítulo 8) funcionan mientras sepas ver qué está en serie con qué. Basta con poner dos pilas en sitios distintos o una resistencia cruzada entre dos ramas para que ninguna reducción encaje y empieces a escribir ecuaciones sueltas sin saber si te faltan o te sobran.

Este capítulo te da un **método sistemático** que produce exactamente tantas ecuaciones como incógnitas: el **análisis nodal**, lo que hace SPICE por dentro y lo que harás tú en el simulador del capítulo 11. Por el camino verás el álgebra lineal justa (sistemas de ecuaciones y **eliminación gaussiana** en Python), el análisis por mallas y cómo tratar las fuentes de tensión.

## Por qué hace falta un método

Mira este circuito, un **puente**: una pila de 9 V con una resistencia pequeña en serie (100 Ω) alimenta dos ramas, y entre los puntos medios de las ramas hay otra resistencia, R5.

![Esquema del puente: una pila de 9 V pone a +9 V el nodo de arriba a la izquierda; de él, Rs de 100 Ω lleva al nodo t. Del nodo t bajan dos ramas a masa: a la izquierda, R1 de 1 kΩ hasta el nodo a y R2 de 2,2 kΩ hasta masa; a la derecha, R3 de 2,2 kΩ hasta el nodo b y R4 de 1 kΩ hasta masa. Entre a y b, en horizontal, está R5 de 4,7 kΩ. La masa vuelve al negativo de la pila.](figures/09-bridge.svg "Un puente que no se reduce con serie y paralelo: los nodos t, a y b, y R5 entre las dos ramas")

¿R1 está en serie con R2? No: en el punto `a` la corriente puede irse por R2 o cruzar por R5. ¿R1 está en paralelo con R3? Tampoco: sus extremos de abajo están en nodos distintos. Ninguna reducción del capítulo 8 sirve. Sin método, es fácil escribir una ecuación que no aporta nada o dejarte una.

El análisis nodal parte de una observación: **si conoces la tensión de cada nodo respecto a masa, conoces todo**. La corriente por cualquier resistencia sale de Ohm con la diferencia de tensión entre sus extremos. Así que las incógnitas serán las tensiones de nodo, y las ecuaciones, una ley de las corrientes (KCL) por nodo: el número cuadra solo.

## Análisis nodal, paso a paso

La receta tiene cuatro pasos:

1. **Elige la masa** (0 V). Lo cómodo es el negativo de la pila.
2. **Pon nombre a los demás nodos**. Los unidos a masa por una fuente de tensión ideal tienen tensión conocida (el `+9 V` del puente); el resto son incógnitas.
3. **En cada nodo desconocido, escribe KCL**: la suma de las corrientes que **salen** del nodo es cero. La que sale de `x` hacia `y` por una resistencia R es `(Vx − Vy)/R`, con el nodo propio primero. No hace falta adivinar sentidos: si una corriente sale negativa, es que entra.
4. **Resuelve el sistema**.

Para el puente, los nodos desconocidos son `t`, `a` y `b`:

```text
 nodo t:  (Vt − 9)/100 + (Vt − Va)/1000 + (Vt − Vb)/2200 = 0
 nodo a:  (Va − Vt)/1000 + Va/2200 + (Va − Vb)/4700 = 0
 nodo b:  (Vb − Vt)/2200 + Vb/1000 + (Vb − Va)/4700 = 0
```

Cada ecuación mira desde su propio nodo, con la forma «yo menos el vecino». La corriente por R5 sale en la ecuación de `a` como `(Va − Vb)/4700` y en la de `b` como `(Vb − Va)/4700`: la misma corriente vista desde los dos lados, con signo contrario.

Las divisiones son incómodas, así que se trabaja con **conductancias**: G = 1/R, en siemens (S). Agrupando por incógnitas aparece el patrón que usará el simulador: en la ecuación de cada nodo, el coeficiente de su propia tensión es la **suma de las conductancias que lo tocan**, y el de cada vecino, **menos la conductancia que los une**. A la derecha, lo que entra desde las fuentes. Con él escribes el sistema «por inspección».

## Álgebra lineal justa: matrices y sistemas

Un **sistema de ecuaciones lineales** es un conjunto de ecuaciones donde las incógnitas solo aparecen multiplicadas por números y sumadas: nada de `Va²` ni `Va·Vb`. Ohm y Kirchhoff son lineales, así que los circuitos de resistencias y fuentes dan siempre sistemas lineales.

La forma compacta de escribirlo es con una **matriz**, una tabla de números. Los coeficientes forman la matriz **G** (una fila por ecuación, una columna por incógnita), las incógnitas forman el vector **v** y los términos de la derecha, el vector **i**:

```text
 | G_s+G1+G3    −G1        −G3     |   | Vt |   | 9·G_s |
 |   −G1      G1+G2+G5     −G5     | · | Va | = |   0   |
 |   −G3        −G5      G3+G4+G5  |   | Vb |   |   0   |
```

La fila 1 multiplicada término a término por el vector y sumada da el lado izquierdo de la ecuación 1. Escrito así, **G·v = i**, resolver el circuito es «deshacer» esa multiplicación.

¿Tiene siempre una sola solución? No. Un sistema de n ecuaciones con n incógnitas tiene solución única cuando sus ecuaciones son **independientes** (ninguna sale de sumar múltiplos de otras). Si no, la matriz es **singular** (su determinante vale cero). En un circuito eso significa que algún grupo de nodos **no tiene camino hasta masa**: si dos nodos están unidos solo entre sí, puedes subir los dos 100 V a la vez sin que cambie ninguna corriente.

## Eliminación gaussiana en Python

«Despejar una incógnita y sustituirla en las demás», convertido en algoritmo, es la **eliminación gaussiana**. Tiene dos fases:

1. **Eliminación hacia delante**: con la ecuación 1 eliminas la primera incógnita de todas las de abajo (a cada fila le restas la fila 1 multiplicada por el número justo); luego, con la nueva ecuación 2, la segunda, y así hasta que la matriz queda **triangular**: ceros por debajo de la diagonal.
2. **Sustitución hacia atrás**: la última ecuación ya solo tiene una incógnita; la despejas, la sustituyes en la penúltima, y subes.

El número por el que divides en cada paso (el coeficiente de la diagonal) se llama **pivote**. Si un pivote sale cero, cambias esa fila por otra de más abajo que no lo tenga; si no hay ninguna, la matriz es singular. Con coma flotante conviene además elegir el pivote más grande para no amplificar errores de redondeo (pivoteo parcial, en el capítulo 11). Aquí usaremos `Fraction`, que hace las cuentas con fracciones exactas.

```python
from fractions import Fraction

def resolver(A, b):
    """Resuelve A·x = b por eliminación gaussiana con fracciones exactas."""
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

print(resolver([[2, 1], [1, 3]], [5, 10]))  # => [Fraction(1, 1), Fraction(3, 1)]
```

`M` es la **matriz ampliada**: cada fila lleva al final su término de la derecha, para que las restas lo arrastren. El ejemplo resuelve `2x + y = 5`, `x + 3y = 10`. Para el puente, una función monta la matriz con el patrón de antes: cada resistencia suma su conductancia en la diagonal de sus dos nodos y la resta en los dos cruces.

```python
def matriz_nodal(n, resistencias):
    """resistencias: (nodo1, nodo2, ohmios); los nodos van de 1 a n y 0 es masa."""
    G = [[Fraction(0)] * n for _ in range(n)]
    for a, b, r in resistencias:
        g = Fraction(1) / Fraction(r)
        for x in (a, b):
            if x:
                G[x - 1][x - 1] += g
        if a and b:
            G[a - 1][b - 1] -= g
            G[b - 1][a - 1] -= g
    return G

# Puente: nodo 1 = t, 2 = a, 3 = b. La pila de 9 V con Rs entra como corriente 9/Rs.
G = matriz_nodal(3, [(1, 0, 100), (1, 2, 1000), (2, 0, 2200),
                     (1, 3, 2200), (3, 0, 1000), (2, 3, 4700)])
vt, va, vb = resolver(G, [Fraction(9, 100), 0, 0])
print(f"{float(vt):.4f} {float(va):.4f} {float(vb):.4f}")  # => 8.4522 5.4522 3.0000
print(round(float((va - vb) / 4700) * 1000, 3))  # => 0.522
```

La pila de 9 V con Rs inyecta en `t` una corriente `(9 − Vt)/100`: el término `−Vt/100` es la conductancia de Rs hacia masa (la entrada `(1, 0, 100)`) y queda `9/100` a la derecha, una **transformación de fuente** que verás en el capítulo 10. Por R5 pasan 0,522 mA de `a` a `b`: el puente no está equilibrado (lo estaría si R1/R2 = R3/R4, como el de Wheatstone del capítulo 8).

Y el caso singular: dos nodos unidos solo entre sí.

```python
try:
    resolver(matriz_nodal(2, [(1, 2, 1000)]), [0, 0])
except ValueError as e:
    print(e)  # => matriz singular: el sistema no tiene solución única
```

## Análisis por mallas

Una **malla** es un lazo del circuito que no encierra a ningún otro (los «huecos» del dibujo). En el **análisis por mallas**, las incógnitas son **corrientes de malla**, imaginarias, que dan vueltas por cada malla en sentido horario; por una resistencia compartida pasa la diferencia de las dos. Las ecuaciones son la ley de las tensiones (KVL) en cada malla.

Lo usaremos con el circuito de la mesa: una pila de 9 V, dos AA en serie (3 V) y cinco resistencias.

![Esquema del circuito de la mesa: a la izquierda, una pila de 9 V con el positivo arriba; a la derecha, una pila de 3 V también con el positivo arriba. Por arriba, de izquierda a derecha: R1 de 1 kΩ hasta el nodo A, R3 de 2,2 kΩ hasta el nodo B y R4 de 1 kΩ hasta el positivo de la pila de 3 V. Del nodo A baja R2 de 1 kΩ a masa, y del nodo B baja R5 de 1 kΩ a masa; la línea de masa une los negativos de las dos pilas. Quedan tres mallas, de izquierda a derecha (malla 1, malla 2 y malla 3), cada una con su corriente de malla I1, I2 e I3 girando en el sentido de las agujas del reloj.](figures/09-mesh.svg "El circuito de la mesa y sus tres mallas, con las corrientes de malla en sentido horario")

Recorriendo cada malla en sentido horario, las caídas en las resistencias igualan a las subidas de las pilas:

```text
 malla 1:  1000·I1 + 1000·(I1 − I2)                 = 9
 malla 2:  1000·(I2 − I1) + 2200·I2 + 1000·(I2 − I3) = 0
 malla 3:  1000·(I3 − I2) + 1000·I3                  = −3
```

La malla 3 atraviesa la pila de 3 V de + a −: es una caída, y por eso va con signo menos. El patrón es el espejo del nodal: en la diagonal, la suma de resistencias de la malla; fuera, menos la compartida.

```python
I1, I2, I3 = resolver([[2000, -1000, 0], [-1000, 4200, -1000], [0, -1000, 2000]],
                      [9, 0, -3])
print(float(I1) * 1000, float(I3) * 1000)  # => 4.96875 -1.03125
print(float((I1 - I2) * 1000), float((I2 - I3) * 1000))  # => 4.03125 1.96875
```

La pila de 9 V da 4,97 mA. I3 sale negativa: gira al revés de lo supuesto, así que la pila de 3 V también **da** corriente (1,03 mA hacia B). Con la corriente neta por R2 y R5 salen VA = 4,03125 V y VB = 1,96875 V.

Aquí hay dos nodos desconocidos y tres mallas: el nodal da menos ecuaciones. Pero pesa más otra cosa: el de mallas solo funciona en circuitos **planos** (dibujables sin cruces), y el nodal es fácil de automatizar, porque cada componente se «estampa» en la matriz mirando solo sus dos nodos. Por eso SPICE usa el nodal.

## Fuentes de tensión en el análisis nodal

El circuito de la mesa por el método nodal es fácil porque las dos pilas tienen el negativo en masa: los nodos de sus positivos tienen tensión conocida (9 V y 3 V) y solo quedan A y B:

```python
G = matriz_nodal(2, [(1, 0, 1000), (1, 0, 1000), (1, 2, 2200), (2, 0, 1000), (2, 0, 1000)])
va, vb = resolver(G, [Fraction(9, 1000), Fraction(3, 1000)])
print(va, vb)  # => 129/32 63/32
print(float(va), float(vb))  # => 4.03125 1.96875
```

Es el truco del puente: cada pila con su resistencia en serie se convierte en una conductancia hacia masa más una corriente que entra al nodo. Coincide con el de mallas: exactamente 129/32 V y 63/32 V.

El problema aparece cuando una fuente de tensión está **entre dos nodos desconocidos**, sin tocar masa. Por una fuente de tensión ideal pasa la corriente que le pida el circuito, que no se puede escribir con Ohm, así que la KCL de sus nodos tiene un término que no sabes expresar. Hay dos soluciones.

### El supernodo

Dibuja una burbuja que encierre la fuente y sus dos nodos: un **supernodo**. La KCL vale para cualquier superficie cerrada, así que la suma de corrientes que salen de la burbuja es cero, y la corriente de la fuente, que queda dentro, no aparece. La ecuación que falta la da la fuente: la diferencia de tensión entre sus nodos es su valor.

Ejemplo: una pila de 9 V alimenta por R1 = 1 kΩ el nodo `a`; entre `a` y `b` hay una pila AA (1,5 V, positivo en `b`); de `a` a masa, R3 = 1 kΩ, y de `b` a masa, R2 = 2,2 kΩ.

```text
 supernodo {a, b}:  (Va − 9)/1000 + Va/1000 + Vb/2200 = 0
 la pila AA:         Vb − Va = 1,5
```

Sustituyendo la segunda en la primera queda una sola ecuación con una incógnita.

### La idea del análisis nodal modificado

La otra solución, la de SPICE y la del capítulo 11, es **añadir la corriente de cada fuente de tensión como una incógnita más** y su ecuación (Vb − Va = 1,5) como una ecuación más: el **análisis nodal modificado** (MNA, *modified nodal analysis*). No hay casos especiales y obtienes de regalo la corriente de cada pila. Aquí las incógnitas son `Va`, `Vb` e `If` (la corriente que entra a la pila AA por su positivo, el convenio de SPICE):

```python
g1, g2, g3 = Fraction(1, 1000), Fraction(1, 2200), Fraction(1, 1000)
A = [[g1 + g3, 0, -1],    # KCL en a: sale por R1 y R3; If sale de la pila hacia a
     [0, g2, 1],          # KCL en b: sale por R2; If se va de b hacia el + de la pila
     [-1, 1, 0]]          # la pila: Vb − Va = 1,5
va, vb, i_f = resolver(A, [9 * g1, 0, Fraction(3, 2)])
print(f"{float(va):.4f} {float(vb):.4f} {float(i_f) * 1000:.4f}")  # => 3.3889 4.8889 -2.2222
```

La corriente sale negativa: la pila AA entrega energía, 2,22 mA salen por su positivo. Fíjate en el cero de la diagonal: por casos así `resolver` cambia filas cuando un pivote se anula.

## Comprobación con ngspice

Recuerda la notación de netlist del capítulo 5: primera línea, el título; luego un componente por línea, con un nombre cuya primera letra dice el tipo (`R`, `V`, `I`), sus dos nodos (en una fuente, primero el positivo) y su valor (con prefijos como `k`); el nodo `0` es masa. Entre `.control` y `.endc` van las órdenes: `op` calcula el punto de trabajo en continua. `i(V1)` es la corriente que **entra** en la fuente por su positivo, negativa si la pila entrega energía; por eso se imprime `-i(V1)`.

```spice
circuito de la mesa: dos pilas y cinco resistencias
V1 p9 0 9
V2 p3 0 3
R1 p9 A 1k
R2 A 0 1k
R3 A B 2.2k
R4 B p3 1k
R5 B 0 1k
.control
op
print v(A)  $ => 4,03125 V
print v(B)  $ => 1,96875 V
print -i(V1)  $ => 4,96875 mA
print -i(V2)  $ => 1,03125 mA
.endc
.end
```

Coincide con Python. ngspice monta la misma matriz con MNA y la resuelve con una eliminación gaussiana pensada para matrices grandes y casi vacías (*sparse*).

## En la mesa

Monta el circuito de dos pilas de la sección de mallas en la placa de prototipos:

- Una pila de 9 V y dos pilas AA en un portapilas de 2 (3 V en serie). Los dos negativos van a la misma fila de masa.
- R1, R2, R4 y R5 de 1 kΩ y R3 de 2,2 kΩ, de 1/4 W. La que más disipa es R1, unos 25 mW: sobra margen.
- El multímetro en tensión continua, con la punta negra en masa.

Antes de conectar nada, **mide la tensión real de cada pila sin carga**: las cuentas dependen de ella. Luego mide VA y VB. Este cálculo da lo esperado con las tensiones que midas y el peor caso de las 32 combinaciones de resistencias al ±5 %:

```python
from itertools import product

def mesa(v1, v2, r1=1000, r2=1000, r3=2200, r4=1000, r5=1000):
    G = matriz_nodal(2, [(1, 0, r1), (1, 0, r2), (1, 2, r3), (2, 0, r4), (2, 0, r5)])
    va, vb = resolver(G, [Fraction(v1) / r1, Fraction(v2) / r4])
    return float(va), float(vb)

def rango(v1, v2, tol=0.05):
    nominales = (1000, 1000, 2200, 1000, 1000)
    res = [mesa(v1, v2, *(r * (1 + s * tol) for r, s in zip(nominales, signos)))
           for signos in product((-1, 1), repeat=5)]
    return [(round(min(x), 2), round(max(x), 2)) for x in zip(*res)]

print(rango(9, 3))  # => [(3.81, 4.25), (1.85, 2.08)]
print([round(x, 3) for x in mesa(9.4, 3.1)])  # => [4.208, 2.042]
print(round(0.005 * 4.03 + 2 * 0.01, 3))  # => 0.04
```

Con pilas de 9 V y 3 V exactos deberías medir VA entre 3,81 y 4,25 V y VB entre 1,85 y 2,08 V; con 9,4 V y 3,1 V, `mesa(9.4, 3.1)` mueve el centro a 4,21 y 2,04 V. Súmale la precisión del multímetro (con ±(0,5 % + 2 dígitos) en la escala de 20 V, hasta unos 40 mV a 4 V; capítulo 5). La resistencia interna de las pilas (capítulo 10) y la entrada del voltímetro (del orden de 10 MΩ) no se notan frente a resistencias de 1 kΩ.

Para cerrar, comprueba Kirchhoff con las medidas: VA/1000 (por R2) más (VA − VB)/2200 (por R3) debe igualar (V1 − VA)/1000 (por R1).

## Avería

Un compañero monta el mismo circuito. La pila de 9 V mide 9,0 V y el portapilas de AA mide 3,0 V sueltos. Con todo conectado mide VA = 3,56 V y VB = −0,56 V. Las resistencias tienen los colores correctos. ¿Qué ha pasado?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pista es el **signo**: VB es negativa. Con dos pilas que solo suben tensión respecto a masa y solo resistencias, ningún nodo puede quedar por debajo de masa. Si algo está a −0,56 V, alguna fuente está empujando hacia abajo: una pila **al revés**. Como VB es la que se hunde, la sospechosa es la de 3 V, pegada a B por R4.

Se comprueba con el mismo modelo poniendo −3 V:

```python
va, vb = mesa(9, -3)
print(va, vb)  # => 3.5625 -0.5625
print(round((vb - (-3)) / 1000 * 1000, 4))  # => 2.4375
```

Coincide con lo medido: el portapilas está al revés. La lección: antes de desmontar nada, **compara cada medida con el modelo** y busca el cambio que explica todas a la vez. Una tensión negativa imposible apunta a una polaridad invertida; un nodo que vale lo mismo que una pila, a un cortocircuito; uno que no cambia, a una conexión abierta.

Aquí no se rompe nada porque las resistencias limitan la corriente (por R4 pasan 2,44 mA). Sin ellas, una polaridad invertida es peor: los condensadores electrolíticos y los circuitos integrados no la soportan.
</details>

## Resumen

- El **análisis nodal** toma como incógnitas las tensiones de nodo y escribe una KCL por nodo desconocido, con las corrientes que **salen**: `(propio − vecino)/R`.
- Con conductancias, el sistema se escribe **por inspección**: en la diagonal, la suma de conductancias del nodo; fuera, menos la conductancia entre dos nodos; a la derecha, lo que inyectan las fuentes.
- **G·v = i** tiene solución única si sus ecuaciones son independientes; si no, la matriz es **singular**: casi siempre, nodos sin camino a masa.
- La **eliminación gaussiana** triangula la matriz y luego sustituye hacia atrás. Con `Fraction` es exacta; con flotantes conviene elegir el pivote más grande.
- El **análisis por mallas** usa corrientes de malla y KVL; solo vale en circuitos planos y es el espejo del nodal.
- Una fuente de tensión entre dos nodos desconocidos se resuelve con un **supernodo** o, como hace SPICE, con el **análisis nodal modificado**: su corriente pasa a ser una incógnita más y su tensión, una ecuación más.
- Para diagnosticar, compara cada medida con el modelo y busca el cambio que explique todas a la vez.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un circuito con 6 nodos (contando masa) y 9 resistencias, sin fuentes de tensión flotantes, ¿cuántas ecuaciones tiene el análisis nodal? ¿Y por qué la matriz nodal de un circuito de solo resistencias y fuentes de corriente es simétrica?</summary>

Cinco: una por nodo distinto de masa. El número de resistencias solo cambia cuántos términos tiene cada ecuación.

Es simétrica porque el término de la fila `x`, columna `y` es `−G` de la resistencia que une `x` con `y`, y el de la fila `y`, columna `x` es exactamente la misma conductancia: una resistencia no distingue sentido (es un componente **recíproco**). Las fuentes de corriente solo van al lado derecho.
</details>

<details class="ej" markdown="1">
<summary>2. En el circuito de la mesa, sustituye R3 (2,2 kΩ) por un cable. ¿Cuánto valen VA y VB? Calcúlalo con <code>resolver</code> y razónalo sin él.</summary>

Con R3 = 0, A y B son el mismo nodo. Quedan las dos pilas, cada una con 1 kΩ en serie, alimentando dos resistencias de 1 kΩ en paralelo (500 Ω). Por nodal con un solo nodo: `(V − 9)/1000 + (V − 3)/1000 + V/500 = 0`, es decir, `4V = 12` y V = 3 V.

```python
print(resolver([[Fraction(4, 1000)]], [Fraction(12, 1000)]))  # => [Fraction(3, 1)]
```

Ahora la pila de 3 V no da ni recibe corriente: su positivo y el nodo están a la misma tensión, así que por R4 no pasa nada. R3 = 0 no cabe en `matriz_nodal` (dividiría entre cero): un cable ideal se trata fusionando los dos nodos.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un sensor de 5 V tiene una salida que modelas como 4 V con 1 kΩ en serie. La llevas a un microcontrolador de 3,3 V con un divisor de 10 kΩ (arriba) y 20 kΩ (abajo). ¿Qué tensión llega al pin?</summary>

Un solo nodo, el punto medio `m`: el 1 kΩ del sensor y los 10 kΩ del divisor quedan en serie (11 kΩ) desde los 4 V, y de `m` salen 20 kΩ a masa:

```python
vm = resolver([[Fraction(1, 11000) + Fraction(1, 20000)]], [Fraction(4, 11000)])[0]
print(round(float(vm), 3))  # => 2.581
```

Unos 2,58 V. La resistencia de salida del sensor se suma a la de arriba del divisor: sin contarla saldría 4·20/30 = 2,667 V, un 3 % más. El capítulo 10 generaliza esta idea: el equivalente de Thévenin.
</details>