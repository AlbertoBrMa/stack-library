# Serie, paralelo y divisores

Kirchhoff te permite analizar cualquier circuito, pero hacerlo desde cero cada vez es lento. Igual que no reescribes `sort` en cada proyecto, en electrónica hay **patrones** cuyo resultado conviene saber de memoria: resistencias en serie, en paralelo y, sobre todo, el **divisor de tensión**, que está en los sensores, en las entradas de los microcontroladores, dentro del voltímetro (capítulo 5) y en el mando de volumen de cualquier aparato antiguo.

En este capítulo deducirás esos patrones de las leyes de Kirchhoff (capítulo 7), aprenderás a reducir un circuito a una sola resistencia, entenderás por qué un divisor **no es una fuente** de tensión (el error de diseño más común de los principiantes), usarás el potenciómetro, adaptarás una señal de 5 V a una entrada de 3,3 V con sus límites y conocerás el puente de Wheatstone, que en el capítulo 12 convertirá pequeños cambios de resistencia en tensiones medibles.

## Resistencias en serie

Dos componentes están **en serie** cuando por ellos pasa **la misma corriente**: van uno detrás de otro, sin derivaciones entre medias (ningún otro cable sale del nodo que los une). En una malla con una pila y dos resistencias en serie, KVL dice que V = V1 + V2, y Ohm, que V1 = I·R1 y V2 = I·R2. Juntándolo: V = I·(R1 + R2). El conjunto se comporta como una sola resistencia:

> **En serie, las resistencias se suman**: R_eq = R1 + R2 + …

Es como un cable más largo (capítulo 3): la equivalente siempre es **mayor** que la mayor. Cuidado: dos resistencias dibujadas en fila no están en serie si del nodo que las une sale otro cable. La prueba es la corriente, no el dibujo.

## Resistencias en paralelo

Dos componentes están **en paralelo** cuando sus dos extremos están unidos a los **mismos dos nodos**: por KVL, tienen **la misma tensión**. Cada uno deja pasar su propia corriente, V/R1 y V/R2, y por KCL la total es la suma: I = V/R1 + V/R2.

Aquí aparece una magnitud que simplifica todo: la **conductancia**, G = 1/R, que mide lo fácil que se lo pone un componente a la corriente. Se mide en **siemens** (S). Con ella, Ohm es I = G·V, y la corriente total es I = (G1 + G2)·V:

> **En paralelo, las conductancias se suman**: G_eq = G1 + G2 + …, es decir, 1/R_eq = 1/R1 + 1/R2 + …

Cada resistencia en paralelo es un camino más, como añadir carriles a una autopista: la equivalente es siempre **menor** que la menor. Para dos, «producto entre suma»:

```python
def serie(*rs):
    return sum(rs)

def paralelo(*rs):
    return 1 / sum(1 / r for r in rs)

print(serie(1000, 2200))  # => 3200
print(round(paralelo(1000, 2200), 1))  # => 687.5
print(round(1000 * 2200 / (1000 + 2200), 1))  # => 687.5
print(round(paralelo(1000, 1000), 6), round(paralelo(1000, 1e6), 1))  # => 500.0 999.0
```

Dos casos que conviene reconocer a ojo: dos resistencias **iguales** en paralelo dan la mitad, y una resistencia en paralelo con otra **mucho mayor** apenas cambia (1 kΩ con 1 MΩ dan 999 Ω). Ese último caso es justo el del voltímetro del capítulo 5: no molesta cuando su resistencia es mucho mayor que la del circuito.

## Reducir un circuito

Con serie y paralelo se puede simplificar un circuito por pasos, sustituyendo cada grupo por su equivalente hasta quedarte con una sola resistencia, y luego deshacer el camino para hallar tensiones y corrientes. Este, por ejemplo:

![Esquema: una pila de 9 V con el positivo en el nodo 1; R1 de 1 kΩ va del nodo 1 al nodo 2. Del nodo 2 bajan a masa (el nodo 0) dos ramas: una con R2 de 2,2 kΩ y otra con R3 de 1 kΩ y R4 de 3,3 kΩ en serie, con el nodo 3 entre ellas. Las dos ramas se juntan abajo y vuelven al negativo de la pila.](figures/08-reduction.svg "R3 y R4 en serie, en paralelo con R2, y todo en serie con R1")

1. R3 y R4 están en serie (por las dos pasa la misma corriente): 4,3 kΩ.
2. Esos 4,3 kΩ están en paralelo con R2 (los dos van del nodo 2 a masa).
3. El resultado está en serie con R1.

```python
r34 = serie(1000, 3300)
r234 = paralelo(2200, r34)
r_total = serie(1000, r234)
I = 9 / r_total
V2 = I * r234
print(round(r234, 1), round(r_total, 1))  # => 1455.4 2455.4
print(round(I * 1000, 3), round(V2, 3))  # => 3.665 5.335
print(round(V2 * 3300 / r34, 3))  # => 4.094
```

```spice
Reduccion serie-paralelo
V1 1 0 9
R1 1 2 1k
R2 2 0 2.2k
R3 2 3 1k
R4 3 0 3.3k
.control
op
print -i(V1)  $ => 3.665 mA
print v(2)  $ => 5.335 V
print v(3)  $ => 4.094 V
.endc
.end
```

No todos los circuitos se dejan reducir así: en cuanto hay dos fuentes o un «puente» (como el de Wheatstone, más abajo) que no está ni en serie ni en paralelo con nada, hace falta el análisis nodal del capítulo 9.

## El divisor de tensión

Dos resistencias en serie entre una tensión V y masa, y una salida en el punto medio:

![Esquema de un divisor de tensión: una fuente de tensión V alimenta dos resistencias en serie, R1 arriba y R2 abajo, que vuelven a masa. Del nodo entre R1 y R2 sale un cable hacia la derecha que termina en un terminal abierto, Vout.](figures/08-divider.svg "Divisor de tensión: la salida Vout es la tensión en extremos de R2")

Por las dos pasa la misma corriente, I = V / (R1 + R2), y la tensión de salida es la caída en R2:

> Vout = V · R2 / (R1 + R2)

La tensión se reparte **en proporción a las resistencias**: la resistencia mayor se queda con la mayor parte. Con R1 = R2, la mitad; con R2 = 2·R1, dos tercios. Solo importa la **relación** entre las dos, no su valor absoluto: 1 kΩ y 1 kΩ dan lo mismo que 1 MΩ y 1 MΩ… mientras no conectes nada a la salida.

Prueba el visor: mueve R1 y R2 y mira cómo se reparte la tensión; luego conecta una carga y mira cuánto baja la salida.

<div class="visor" data-visor="divisor"></div>

## El efecto de carga: un divisor no es una fuente

Aquí está la trampa. El divisor da V · R2/(R1 + R2) **sin nada conectado**. En cuanto conectas una carga a la salida (un LED, la entrada de otro circuito, un voltímetro), esa carga queda **en paralelo con R2**, la resistencia de abajo baja y la salida cae. Es el efecto de carga del voltímetro del capítulo 5, pero ahora con cargas que no son despreciables:

```python
def divisor(v, r1, r2):
    return v * r2 / (r1 + r2)

V, R1, R2 = 9.0, 10e3, 10e3
print(divisor(V, R1, R2))  # => 4.5
print(round(divisor(V, R1, paralelo(R2, 100e3)), 3))  # => 4.286
print(round(divisor(V, R1, paralelo(R2, 10e3)), 3))  # => 3.0
print(round(divisor(V, R1, paralelo(R2, 1e3)), 3))  # => 0.75
```

Con una carga de 100 kΩ, la salida baja de 4,5 a 4,29 V; con 10 kΩ, a 3 V; con 1 kΩ, a 0,75 V. Una fuente de tensión de verdad mantendría los 4,5 V con cualquiera de esas cargas.

Hay una forma de verlo que usarás muchísimo: visto desde la salida, el divisor se comporta como una fuente ideal de 4,5 V con una **resistencia en serie** igual a R1 y R2 en paralelo, aquí 5 kΩ. Es su **equivalente de Thévenin**, que el capítulo 10 demostrará. Con esa imagen, la carga y los 5 kΩ forman otro divisor: 4,5 · 10/(5 + 10) = 3 V. Cuanto menor sea esa resistencia interna frente a la carga, mejor aguanta la tensión. La regla práctica: **la carga debe ser al menos diez veces mayor** que R1 ∥ R2 (para perder menos de un 10 %), o cien veces si quieres un 1 %.

```spice
Divisor de 10k/10k con una carga de 10k
V1 1 0 9
R1 1 2 10k
R2 2 0 10k
Rcarga 2 0 10k
.control
op
print v(2)  $ => 3 V
print -i(V1)  $ => 0.6 mA
.endc
.end
```

¿Y divisores con resistencias muy pequeñas? Consumen siempre, haya carga o no: uno de 10 Ω + 10 Ω en 9 V gastaría 450 mA y 4 W para nada. Por eso **un divisor sirve para medir o para dar una referencia a una entrada que apenas consume**, nunca para alimentar algo. Para alimentar hace falta un **regulador**, que mantiene la tensión aunque cambie la carga; lo verás en *Electrónica de potencia*. Es exactamente el error de quien intenta sacar 5 V de una pila de 9 V con dos resistencias para alimentar un Arduino.

## El divisor de corriente

El caso simétrico: una corriente I que llega a varias resistencias en paralelo se reparte **en proporción a sus conductancias**. Como todas tienen la misma tensión V = I / G_total, la de la rama k es:

> I_k = I · G_k / (G1 + G2 + …)

Por la resistencia **menor** pasa la corriente **mayor**. Con dos: I1 = I · R2 / (R1 + R2) (fíjate en que arriba va la *otra* resistencia).

```python
I = 10e-3
G = [1 / 1000, 1 / 4000]
print([round(I * g / sum(G) * 1000, 3) for g in G])  # => [8.0, 2.0]
```

10 mA en 1 kΩ ∥ 4 kΩ se reparten en 8 y 2 mA. Es lo que pasaba con R2 y R3 en el capítulo 7.

## El potenciómetro

Un **potenciómetro** es una resistencia con un tercer terminal, el **cursor**, que se desliza por ella. Entre los extremos siempre hay la resistencia total (por ejemplo, 10 kΩ); el cursor la divide en dos trozos que suman ese total. Se usa de dos maneras:

- **Como divisor** (los tres terminales): extremos a V y a masa, salida en el cursor. Es un divisor de tensión ajustable de 0 a V: el mando de volumen clásico, o el ajuste de contraste de una pantalla LCD de caracteres. Con el cursor al 30 % del recorrido en 9 V, 2,7 V sin carga.
- **Como resistencia variable** o reóstato (un extremo y el cursor): una resistencia de 0 a 10 kΩ.

![Dos usos del potenciómetro. Como divisor: un extremo va a V, el otro a 0 y el cursor, una flecha que toca la resistencia por debajo, sale hacia la salida Vout. Como resistencia variable: se usan un extremo y el cursor, que salen cada uno a un terminal; el otro extremo queda libre.](figures/08-potentiometer.svg "El potenciómetro como divisor (tres terminales) y como resistencia variable (un extremo y el cursor)")

Peligro del segundo uso: en un extremo del recorrido la resistencia es **cero**. Si usas un potenciómetro para regular la corriente de un LED, al girarlo del todo el LED queda sin resistencia (capítulo 6). Pon siempre una resistencia fija en serie que proteja en el peor caso: 680 Ω fijos y 10 kΩ variables dan un LED que va de unos 0,7 mA a 10 mA.

```python
print(round((9 - 1.9) / (680 + 10e3) * 1000, 2), round((9 - 1.9) / 680 * 1000, 2))  # => 0.66 10.44
```

Dos detalles más: el cursor es un contacto mecánico que aguanta poca corriente (mira la hoja de datos), y hay potenciómetros de curva **lineal** y **logarítmica** (para audio, porque el oído percibe el volumen de forma logarítmica, capítulo 23); las letras que marcan cada curva cambian según el fabricante.

## Adaptar niveles: de 5 V a 3,3 V

Un caso real: un Arduino de 5 V envía una señal digital a un microcontrolador de 3,3 V (una Raspberry Pi o un ESP32), y muchas entradas de 3,3 V no toleran 5 V. La relación 3,3/5 = 0,66 se consigue, por ejemplo, con 2,2 kΩ arriba y 3,3 kΩ abajo (3,0 V) o con 10 kΩ y 20 kΩ (3,33 V). ¿Cuál? Hay que mirar los peores casos. El USB 2.0 admite entre 4,75 y 5,25 V en su alimentación, y las resistencias van al 5 %:

```python
def extremos(r1, r2, v_min=4.75, v_max=5.25, tol=0.05):
    alto = divisor(v_max, r1 * (1 - tol), r2 * (1 + tol))
    bajo = divisor(v_min, r1 * (1 + tol), r2 * (1 - tol))
    return round(bajo, 2), round(alto, 2)

print(extremos(10e3, 20e3))  # => (3.06, 3.61)
print(extremos(2.2e3, 3.3e3))  # => (2.73, 3.27)
```

Con 10 k/20 k la salida puede llegar a 3,61 V, por encima de los 3,3 V de alimentación del microcontrolador; con 2,2 k/3,3 k no pasa de 3,27 V, y en el peor caso por abajo da 2,73 V. Dos comprobaciones en la hoja de datos de tu microcontrolador: que el máximo admisible en una entrada no se supere, y que 2,73 V sigan contando como un «1» (el umbral se llama V_IH, tensión mínima de entrada alta).

Los límites de esta solución:

- **Solo funciona en un sentido**, de 5 V a 3,3 V. Para subir de 3,3 a 5 V o para buses bidireccionales (I2C) hacen falta otros circuitos, que verás en *Electrónica digital y microcontroladores*.
- **Consume siempre**: 5 V / 5,5 kΩ ≈ 0,9 mA mientras la señal está alta.
- **Es lento para señales rápidas**: la capacidad de la entrada y de los cables se carga a través de la resistencia de Thévenin del divisor (1,32 kΩ con 2,2 k/3,3 k; 6,7 kΩ con 10 k/20 k). Sobra para un pulsador o un puerto serie lento, no para un bus SPI de decenas de megahercios (la cuenta, τ = RC, en el capítulo 14).

```python
print(round(paralelo(2.2e3, 3.3e3)), round(5 / (2.2e3 + 3.3e3) * 1000, 2))  # => 1320 0.91
```

## El puente de Wheatstone

Muchos sensores son resistencias que cambian **muy poco** (una galga de una báscula, un termistor). En un divisor, el cambio es una variación pequeña sobre una tensión grande (de 4,5 a 4,52 V), difícil de ver. El **puente de Wheatstone** pone **dos divisores** en paralelo y mide la **diferencia** entre sus salidas:

![Esquema del puente de Wheatstone: del nodo V de arriba bajan dos ramas a masa. La de la izquierda tiene R1 arriba y R2 abajo, con el punto A entre ellas; la de la derecha, R3 arriba y R4 (el sensor) abajo, con el punto B entre ellas. De A y de B salen dos terminales enfrentados; la salida es la diferencia V_A − V_B.](figures/08-wheatstone.svg "El puente de Wheatstone: dos divisores en paralelo y la salida entre sus puntos medios")

Si R1/R2 = R3/R4, las dos salidas son iguales y la diferencia es **cero**: el puente está **equilibrado**. Si el sensor R4 cambia un poco, aparece una tensión pequeña **sobre cero**, que se puede medir en una escala sensible o amplificar (*Electrónica analógica*). Con cuatro resistencias de 10 kΩ y el sensor un 1 % por encima:

```python
V = 9.0
R = 10e3
d = 0.01
salida = divisor(V, R, R) - divisor(V, R, R * (1 + d))
print(round(salida * 1000, 2))  # => -22.39
print(round(V * d / 4 * 1000, 2))  # => 22.5
```

```spice
Puente de Wheatstone con el sensor un 1 % por encima
V1 1 0 9
R1 1 a 10k
R2 a 0 10k
R3 1 b 10k
R4 b 0 10.1k
.control
op
print v(b)-v(a)  $ => 22.39 mV
.endc
.end
```

22,4 mV que salen de cero, casi exactamente V·δ/4 (la aproximación para cambios pequeños). Además, si la pila baja o la temperatura cambia por igual las cuatro resistencias, el equilibrio no se mueve. Lo usarás en el capítulo 12.

## En la mesa

Un divisor de 9 V a 4,5 V, sin carga y con dos cargas distintas.

**Material**: pila de 9 V, cuatro resistencias de 10 kΩ (marrón, negro, naranja) y una de 100 kΩ (marrón, negro, amarillo), al 5 %, placa y multímetro. Las corrientes no pasan de 0,6 mA: nada se calienta.

1. Monta R1 y R2 entre los raíles con la salida en la tira que las une. Mide la pila y la salida. Esperas 4,5 V con la pila a 9,00 V.
2. Conecta una carga de **100 kΩ** entre la salida y masa: esperas 4,29 V.
3. Cambia la carga por **10 kΩ**: esperas 3,0 V.
4. Calcula R1 ∥ R2 con tus resistencias medidas y comprueba que el equivalente de Thévenin (Vsin carga y R1 ∥ R2) predice la tensión con carga.

Con tolerancias del 5 % en todas las resistencias, los márgenes son:

```python
import itertools
def margen(carga=None):
    vals = []
    for a, b, c in itertools.product((0.95, 1.05), repeat=3):
        r2 = R2 * b if carga is None else paralelo(R2 * b, carga * c)
        vals.append(divisor(9, R1 * a, r2))
    return round(min(vals), 2), round(max(vals), 2)

print(margen())  # => (4.28, 4.72)
print(margen(100e3))  # => (4.06, 4.51)
print(margen(10e3))  # => (2.8, 3.2)
```

Los 10 MΩ del voltímetro, dos mil veces los 5 kΩ del divisor, no pesan aquí.

## Avería

Has montado el divisor del paso 1 y, sin carga, la salida marca **2,81 V** en lugar de 4,5 V. La pila está a 9,00 V. Mides además la tensión en cada resistencia, sin desmontar nada: **6,19 V** en R1 y **2,81 V** en R2. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Primero se descarta el efecto de carga: no hay nada conectado a la salida salvo el voltímetro, cuyos 10 MΩ no explican una caída así (capítulo 5). Las dos tensiones suman 9,00 V, así que KVL se cumple y no hay pérdidas en contactos ni cables. Como por R1 y R2 pasa la misma corriente, la relación entre sus tensiones es la relación entre sus resistencias: 6,19 / 2,81 ≈ 2,2. Una de las dos no vale lo que crees: o R1 es 2,2 veces mayor de lo previsto, o R2 es 2,2 veces menor.

Desconecta la pila y mide las dos resistencias fuera de la placa: R2 da 10 kΩ y R1, **22 kΩ**. Sus bandas son rojo, rojo, naranja, y con poca luz el rojo y el marrón se confunden con facilidad (capítulo 3):

```python
print(round(divisor(9, 22e3, 10e3), 2), round(9 - divisor(9, 22e3, 10e3), 2))  # => 2.81 6.19
```

La técnica es general: en un divisor, **la relación de tensiones delata la relación de resistencias** sin desmontar nada. Si la salida hubiera estado baja pero se recuperara al quitar la carga, el culpable habría sido la carga, no las resistencias.
</details>

## Resumen

- **Serie**: misma corriente, las resistencias se suman. **Paralelo**: misma tensión, las **conductancias** (G = 1/R, en siemens) se suman; el equivalente es menor que la menor.
- **Divisor de tensión**: Vout = V·R2/(R1 + R2); la tensión se reparte en proporción a las resistencias.
- **Un divisor no es una fuente**: la carga queda en paralelo con R2 y la salida cae. Visto desde fuera, es una fuente con resistencia R1 ∥ R2 (Thévenin, capítulo 10). La carga debe ser al menos diez veces mayor.
- **Divisor de corriente**: la corriente se reparte en proporción a las conductancias; la resistencia menor se lleva la mayor parte.
- **Potenciómetro**: divisor ajustable o resistencia variable; como resistencia variable, protégelo con una fija en serie.
- **5 V a 3,3 V** con un divisor: calcula los peores casos; es unidireccional, consume y es lento.
- **Puente de Wheatstone**: dos divisores y su diferencia; convierte cambios pequeños de resistencia en una tensión que sale de cero.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes resistencias de 1 kΩ y necesitas 500 Ω, 1,5 kΩ y 667 Ω. ¿Cómo las combinas? ¿Qué potencia aguanta cada combinación si cada resistencia es de 1/4 W?</summary>

500 Ω: dos en paralelo. 1,5 kΩ: dos en paralelo más una en serie. 667 Ω: dos en serie (2 kΩ) en paralelo con una (1 kΩ).

```python
print(round(paralelo(1000, 1000)), round(serie(paralelo(1000, 1000), 1000)), round(paralelo(2000, 1000)))  # => 500 1500 667
```

La potencia: dos iguales en paralelo se reparten la corriente a partes iguales, así que el conjunto aguanta 1/2 W. En las combinaciones desiguales no se reparte igual: en la de 1,5 kΩ, la resistencia en serie lleva toda la corriente y las del paralelo la mitad cada una, así que disipa cuatro veces más que cada una de ellas; manda la de serie, y el conjunto aguanta 1/4 W · (1 + 2/4) = 3/8 W. Cuando combines resistencias para la potencia, usa valores iguales.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres leer con un microcontrolador la tensión de una batería de 12 V (que puede llegar a 14,4 V al cargarse) con una entrada analógica de 0 a 3,3 V. Diseña el divisor con valores E12 y comprueba el peor caso con resistencias al 5 %.</summary>

Hace falta una relación de, como mucho, 3,3/14,4 ≈ 0,229, y con margen para la tolerancia. Con 39 kΩ arriba y 10 kΩ abajo, la relación nominal es 10/49 ≈ 0,204:

```python
def peor_alto(v, r1, r2, tol=0.05):
    return divisor(v, r1 * (1 - tol), r2 * (1 + tol))

print(round(divisor(14.4, 39e3, 10e3), 2), round(peor_alto(14.4, 39e3, 10e3), 2))  # => 2.94 3.18
print(round(divisor(12, 39e3, 10e3), 2))  # => 2.45
```

```spice
Divisor para medir una bateria de 14,4 V
V1 1 0 14.4
R1 1 2 39k
R2 2 0 10k
.control
op
print v(2)  $ => 2.94 V
print -i(V1)  $ => 0.294 mA
.endc
.end
```

En el peor caso, 3,18 V: por debajo de 3,3 V. Consume 0,3 mA de la batería, poco pero constante: en un aparato que pasa meses guardado se usan resistencias diez veces mayores. Y la resistencia de Thévenin, 39 k ∥ 10 k ≈ 8 kΩ, tiene que ser compatible con lo que pida el ADC del microcontrolador (su hoja de datos da una impedancia máxima de la fuente); lo verás en *Electrónica digital y microcontroladores*.
</details>

<details class="ej" markdown="1">
<summary>3. Alguien alimenta un módulo de 5 V que consume 50 mA con un divisor de 470 Ω y 680 Ω desde 12 V (sin carga da 7,1 V, «de sobra»). El módulo no arranca. Calcula la tensión que le llega realmente, modelando el módulo como una resistencia.</summary>

El módulo, a 5 V y 50 mA, se comporta como unos 100 Ω, en paralelo con los 680 Ω de abajo:

```python
r_modulo = 5 / 0.050
print(round(divisor(12, 470, 680), 2), round(divisor(12, 470, paralelo(680, r_modulo)), 2))  # => 7.1 1.88
```

```spice
Divisor usado como fuente: no funciona
V1 1 0 12
R1 1 2 470
R2 2 0 680
Rmodulo 2 0 100
.control
op
print v(2)  $ => 1.88 V
.endc
.end
```

1,9 V en lugar de 5: el módulo no puede arrancar. La resistencia de Thévenin del divisor (470 ∥ 680 ≈ 278 Ω) es mayor que la del propio módulo, así que el divisor «se hunde». Y si el módulo consumiera menos en algún momento, la tensión subiría hacia los 7,1 V y podría dañarlo. Es el caso de libro de «un divisor no es una fuente»: hace falta un regulador de 5 V (*Electrónica de potencia*).
</details>
