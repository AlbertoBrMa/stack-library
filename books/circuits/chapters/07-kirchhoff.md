# Las leyes de Kirchhoff

Con la ley de Ohm sabes qué pasa en **un** componente. Pero en cuanto hay dos resistencias que se reparten la corriente, o una pila que alimenta varias cosas a la vez, Ohm no basta: necesitas saber cómo se reparte la corriente en los cruces y cómo se reparte la tensión a lo largo de un recorrido. Esas dos preguntas las responden las **leyes de Kirchhoff**, formuladas por Gustav Kirchhoff en 1845, y son, junto con Ohm, todo lo que necesitas para analizar cualquier circuito de continua de este libro.

No son reglas que memorizar: son la **conservación de la carga** y la **conservación de la energía** con ropa de circuito. Verás de dónde sale cada una, los convenios de signo que evitan casi todos los errores, cómo resolver a mano un circuito de tres resistencias y comprobarlo con Python y ngspice, y cuándo dejan de valer. En la mesa las comprobarás con tus medidas, y en la avería verás cómo el amperímetro puede hacerte creer que Kirchhoff se equivoca.

## Nodos, ramas y mallas

Tres palabras para hablar de la forma de un circuito, sin importar qué componentes tenga:

- Un **nodo** es un punto de conexión: todo el cobre unido entre sí, que con cables ideales está a una sola tensión (capítulo 5). En la placa de prototipos, una tira de cinco agujeros.
- Una **rama** es un camino entre dos nodos con un solo componente (o varios en fila, sin derivaciones). Por toda una rama circula la misma corriente.
- Una **malla** es un recorrido cerrado que sale de un nodo y vuelve a él sin pasar dos veces por el mismo sitio.

Este es el circuito que usarás en todo el capítulo: una pila de 9 V, una resistencia R1 en serie y, después, dos resistencias R2 y R3 que se reparten la corriente.

![Esquema del circuito del capítulo: una pila de 9 V con el positivo en el nodo 1; de ahí, R1 de 330 Ω lleva al nodo 2, con la corriente I1 entrando en él. En el nodo 2 el cable se divide en dos ramas que bajan a masa (el nodo 0): una con R2 de 470 Ω, por la que baja I2, y otra con R3 de 680 Ω, por la que baja I3. Las dos ramas se juntan abajo y vuelven al negativo de la pila.](figures/07-kirchhoff-circuit.svg "El circuito del capítulo: R1 en serie y R2 y R3 en paralelo; I1 se reparte en I2 e I3")

Tiene tres nodos (1, 2 y la masa), cuatro ramas (la pila, R1, R2 y R3) y dos mallas independientes: pila–R1–R2 y R2–R3. I1 entra en el nodo 2 y se reparte en I2 e I3.

## La ley de las corrientes

La carga no se crea ni se destruye, y en un nodo (un trozo de cobre) tampoco se puede acumular: un cable no es un almacén. Así que **toda la carga que entra en un nodo por segundo tiene que salir por segundo**. Eso es la **ley de las corrientes de Kirchhoff** (KCL, por sus siglas en inglés, o primera ley):

> La suma de las corrientes que entran en un nodo es igual a la suma de las que salen.

O, con signos, la suma algebraica de las corrientes de un nodo es cero: las que entran cuentan positivas y las que salen, negativas (o al revés, pero el mismo convenio para todas). En el nodo 2: I1 = I2 + I3.

La analogía hidráulica funciona bien aquí: el agua que llega a una bifurcación sale por las ramas, ni más ni menos.

¿Y un condensador, que sí acumula carga? Por cada electrón que llega a una placa sale otro de la opuesta (capítulo 13): para la ley de los nodos, es una rama más.

## La ley de las tensiones

La tensión entre dos puntos es la energía que gana o pierde cada culombio al ir de uno al otro (capítulo 2). Si recorres un camino cerrado y vuelves al punto de partida, vuelves a la misma tensión: no puedes haber ganado ni perdido energía por el camino, porque el punto de llegada es el de salida. Esa es la **ley de las tensiones de Kirchhoff** (KVL, segunda ley):

> La suma algebraica de las tensiones a lo largo de cualquier recorrido cerrado es cero.

La imagen buena es la **altura** en una excursión de ida y vuelta: subes y bajas, pero al volver a casa estás a la altura de la que saliste, sea cual sea el camino. La pila es una cuesta arriba de 9 V; cada resistencia, una cuesta abajo. En la malla pila–R1–R2: 9 V = V_R1 + V_R2. En la malla R2–R3, sin pila: V_R2 − V_R3 = 0, es decir, **dos componentes en paralelo tienen la misma tensión**, porque sus extremos son los mismos dos nodos.

Por lo mismo, la tensión entre dos nodos es la misma vayas por la rama que vayas.

## Convenios de signo: cómo no liarse

Casi todos los errores con Kirchhoff son de signo. Tres reglas los evitan:

1. **Elige un sentido para cada corriente** antes de hacer cuentas, y dibújalo con una flecha. Si no sabes hacia dónde va, da igual: si al final sale negativa, va al revés, y el número sigue siendo correcto.
2. **En una resistencia, la corriente entra por el extremo de mayor tensión** (el `+` de su caída). Con el sentido que elegiste en el paso 1, marca `+` donde entra la flecha y `−` donde sale. Es el **convenio de signos pasivo**: con él, P = V·I positiva significa que el componente **absorbe** energía. En una pila que alimenta un circuito, la corriente **sale** por el `+`, y la potencia sale negativa: la pila **entrega** energía.
3. **Al recorrer una malla**, ve sumando: si pasas de `−` a `+` de un componente, la tensión sube (súmala); de `+` a `−`, baja (réstala). Al volver al inicio, el total es cero.

Un ejemplo en el que los signos importan: dos pilas, una de 9 V y otra de 1,5 V, conectadas **enfrentadas** (positivo con positivo) a través de una resistencia de 1 kΩ. Supón la corriente en sentido horario, saliendo del `+` de la de 1,5 V. Al recorrer la malla en ese sentido, subes 1,5 V, bajas I·1000 en la resistencia y, al atravesar la de 9 V de `+` a `−`, bajas 9 V:

```python
V_a, V_b, R = 1.5, 9.0, 1000.0
# KVL en sentido horario: +V_a - I*R - V_b = 0
I = (V_a - V_b) / R
print(round(I * 1000, 2))  # => -7.5
```

−7,5 mA: la corriente va al revés de lo supuesto, entra por el `+` de la pila de 1,5 V y la **carga** a la fuerza. No lo montes: una alcalina no está hecha para recargarse y puede calentarse y perder electrolito. Lo importante: el signo negativo no es un error, es información.

## Resolver un circuito a mano

Vamos a por el circuito de las tres resistencias. Incógnita: la tensión del nodo 2, V2 (respecto a masa). En cuanto la tengas, todo lo demás sale con Ohm.

1. **KVL** te da las tensiones de cada rama a partir de V2: la caída en R1 es 9 − V2, y R2 y R3, en paralelo, tienen V2 las dos.
2. **Ohm** convierte esas tensiones en corrientes: I1 = (9 − V2)/330, I2 = V2/470, I3 = V2/680.
3. **KCL** en el nodo 2 da la ecuación: I1 = I2 + I3.

Una ecuación con una incógnita: (9 − V2)/330 = V2/470 + V2/680. Pasando todos los términos con V2 a un lado, V2·(1/330 + 1/470 + 1/680) = 9/330. Con `fractions` (capítulo 3) la resolvemos exacta, sin errores de redondeo, y comprobamos que KCL se cumple al pie de la letra:

```python
from fractions import Fraction as F

V, R1, R2, R3 = F(9), F(330), F(470), F(680)
V2 = (V / R1) / (1 / R1 + 1 / R2 + 1 / R3)
I1, I2, I3 = (V - V2) / R1, V2 / R2, V2 / R3
print(V2)  # => 28764/6991
print(round(float(V2), 4))  # => 4.1144
print(I1 == I2 + I3)  # => True
print([round(float(i) * 1000, 3) for i in (I1, I2, I3)])  # => [14.805, 8.754, 6.051]
```

V2 = 4,114 V; por R1 pasan 14,8 mA, que se reparten en 8,75 mA por R2 y 6,05 mA por R3: más por la resistencia menor, como el agua por la tubería más ancha. Y KVL en la malla de la pila: 9 V = 4,886 V (en R1) + 4,114 V (en R2).

Un detalle que vale oro para revisar cuentas: si sumas las potencias de todos los componentes con el convenio pasivo, el resultado es **cero**. La pila entrega exactamente lo que disipan las resistencias, porque la energía también se conserva:

```python
potencias = {
    "pila": -V * I1,  # la corriente sale por su +: entrega
    "R1": (V - V2) * I1,
    "R2": V2 * I2,
    "R3": V2 * I3,
}
print(sum(potencias.values()))  # => 0
print({k: round(float(p) * 1000, 1) for k, p in potencias.items()})  # => {'pila': -133.2, 'R1': 72.3, 'R2': 36.0, 'R3': 24.9}
```

Las tres resistencias de 1/4 W van holgadas: la que más disipa, R1, se queda en 72 mW. Esa suma nula tiene nombre, **teorema de Tellegen**, y la usarás en el capítulo 11 para comprobar tu propio simulador.

En circuitos mayores aparecen sistemas de varias ecuaciones; el capítulo 9 lo convierte en un procedimiento sistemático (el **análisis nodal**), que es lo que hace SPICE por dentro.

## Comprobarlo con ngspice

La misma netlist, con fuentes de 0 V como amperímetros ideales en cada rama (capítulo 5) para ver las tres corrientes:

```spice
Kirchhoff: pila de 9 V, R1 en serie y R2 // R3
V1 1 0 9
R1 1 2 330
V2am 2 3 0
R2 3 0 470
V3am 2 4 0
R3 4 0 680
.control
op
print v(2)  $ => 4.1144 V
print -i(V1)  $ => 14.805 mA
print i(V2am)  $ => 8.754 mA
print i(V3am)  $ => 6.051 mA
print -i(V1) - i(V2am) - i(V3am)  $ => 0 pA ±1
print 9 - (v(1) - v(2)) - v(2)  $ => 0 nV ±1
.endc
.end
```

Las dos últimas líneas son Kirchhoff escrito en ngspice: el nodo 2 y la malla de la pila suman cero. SPICE plantea sus ecuaciones con Kirchhoff, así que siempre lo cumple, hasta su tolerancia numérica.

## Cuándo dejan de valer

Kirchhoff es exacto para el **modelo** de circuito: componentes que solo interactúan por sus patas, unidos por cables ideales. El mundo real se aparta de él de tres maneras.

**Los cables tienen resistencia.** Un cable no es un nodo perfecto: tiene una resistencia pequeña (capítulo 3) y en él cae una tensión proporcional a la corriente. Con la resistividad del cobre, unos 1,7·10⁻⁸ Ω·m:

```python
rho_cu = 1.7e-8  # ohmios·metro
def r_cable(longitud_m, seccion_mm2):
    return rho_cu * longitud_m / (seccion_mm2 * 1e-6)

print(round(r_cable(0.10, 0.326) * 1000, 1))  # => 5.2
print(round(r_cable(1.0, 0.081), 3))  # => 0.21
```

Un cable de placa de 10 cm (calibre 22 AWG, 0,326 mm²) tiene 5 mΩ: con los 15 mA de este capítulo caen 78 µV, invisibles. Pero un hilo fino de 0,081 mm² (28 AWG, el de algunos cables USB baratos) tiene 0,21 Ω por metro: con 2 A de un cargador, más de 0,4 V en cada hilo, ida y vuelta (capítulo 4). Kirchhoff sigue valiendo: el cable es **otra resistencia** que hay que dibujar. De aquí salen las «masas» que no están a 0 V en todas partes (ejercicio 3).

**Los campos magnéticos que cambian.** KVL depende de que la tensión entre dos puntos no dependa del camino, y eso deja de ser cierto si por dentro del recorrido pasa un campo magnético que varía: entonces aparece una tensión inducida en el propio lazo (la ley de Faraday, capítulo 15). Los circuitos la «encierran» dentro de las bobinas y los transformadores, que se tratan como componentes con su tensión entre patas, y Kirchhoff sigue funcionando fuera de ellos.

**Las frecuencias altas.** El modelo supone que lo que pasa en un extremo del cable se nota en el otro «a la vez». Las señales viajan a una fracción importante de la velocidad de la luz; si el circuito es pequeño comparado con la **longitud de onda** de la señal, el retraso no importa:

```python
c = 3e8  # m/s, en el vacío; en un cable, algo menos
print(round(c / 50 / 1000))  # => 6000
print(round(c / 2.4e9 * 100, 1))  # => 12.5
```

A 50 Hz la longitud de onda es de 6000 km: cualquier circuito de tu mesa es diminuto. A los 2,4 GHz de la Wi-Fi, 12,5 cm: una pista de unos centímetros ya es una fracción importante, y hay que tratarla como una línea de transmisión. El curso *Circuits and Electronics* del MIT llama a este conjunto de supuestos la ***lumped matter discipline***, la disciplina de los elementos concentrados: es el contrato que permite usar Kirchhoff, y lo que harás en todo este libro.

## En la mesa

Monta el circuito del capítulo y comprueba las dos leyes con tus medidas.

**Material**: pila de 9 V, resistencias de 330 Ω (naranja, naranja, marrón), 470 Ω (amarillo, violeta, marrón) y 680 Ω (azul, gris, marrón), al 5 % y de 1/4 W, placa y multímetro. La que más disipa, R1, se queda en unos 72 mW.

1. **Mide cada resistencia suelta** y apúntala.
2. **Monta**: R1 del raíl `+` a la tira A; R2 y R3 de la tira A a dos tiras distintas, cada una unida al raíl `-` con un cable. Esos cables son los que quitarás para medir las corrientes de R2 y R3.
3. **Tensiones** (KVL): la pila en carga, V_R1 (entre el raíl `+` y la tira A) y V_A (de la tira A al raíl `-`). Con la pila a 9,00 V, esperas 4,89 V y 4,11 V: deben sumar la tensión de la pila, sean cuales sean las tolerancias, porque KVL no depende de los valores.
4. **Corrientes** (KCL), con el amperímetro en la escala de 20 mA, una a una: I1 intercalado entre el raíl `+` y R1; I2 en lugar del cable de R2; I3 en lugar del de R3. Devuelve la punta a `VΩ` al terminar.

Las corrientes que leerás no son exactamente las calculadas: cada vez, el amperímetro mete su *shunt* de 10 Ω en la rama que mides y cambia un poco el circuito. Esto es lo que esperas, con resistencias exactas:

```python
def paralelo(a, b):
    return a * b / (a + b)

V, R1, R2, R3, SHUNT = 9.0, 330.0, 470.0, 680.0, 10.0
I1m = V / (R1 + SHUNT + paralelo(R2, R3))
def rama(r_medida, r_otra):
    rp = paralelo(r_medida + SHUNT, r_otra)
    return V / (R1 + rp) * rp / (r_medida + SHUNT)
I2m, I3m = rama(R2, R3), rama(R3, R2)
print([round(i * 1000, 2) for i in (I1m, I2m, I3m)])  # => [14.57, 8.63, 5.98]
print(round((I2m + I3m - I1m) * 1000, 2))  # => 0.05
```

14,57 mA por R1 frente a 8,63 + 5,98 = 14,61 mA: una diferencia de 0,05 mA, un 0,3 %, por debajo de la precisión típica de una escala de corriente. Con resistencias al 5 % cada corriente puede desviarse varios por ciento, pero I1 ≈ I2 + I3 tiene que cumplirse con tus medidas.

## Avería

Alguien hace la práctica con prisa y deja el amperímetro **intercalado** entre el raíl `+` y R1 (escala de 20 mA) mientras mide las tensiones con un segundo multímetro. Anota:

```text
Pila, entre sus bornes:          9,00 V
V_R1:                            4,81 V
V_A (tira A a masa):             4,05 V
I1 (amperímetro):               14,57 mA
```

4,81 + 4,05 = 8,86 V. «Faltan 0,14 V: Kirchhoff no se cumple». ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

KVL dice que la suma de las tensiones a lo largo de **todo** el recorrido cerrado es cero, y el recorrido tiene un componente que no se ha medido: **el amperímetro**. Su *shunt* de 10 Ω está en serie con R1, y con 14,57 mA cae en ella 10 × 0,01457 ≈ 0,146 V. Esos son los 0,14 V que «faltan»:

```spice
Amperimetro olvidado en serie con R1
V1 1 0 9
Rshunt 1 5 10
Vamp 5 6 0
R1 6 2 330
R2 2 0 470
R3 2 0 680
.control
op
print i(Vamp)  $ => 14.565 mA
print v(6)-v(2)  $ => 4.806 V
print v(2)  $ => 4.048 V
print v(1)-v(6)  $ => 0.1457 V
.endc
.end
```

Mide la tensión entre las dos puntas del amperímetro con el voltímetro y la verás. La lección va más allá del multímetro: cuando Kirchhoff «no cuadra», no es la ley la que falla, sino que hay **un elemento en el recorrido que no has tenido en cuenta**: un instrumento, un contacto que se calienta, un cable con resistencia o una soldadura fría. Buscar la tensión que falta, tramo a tramo, es una de las técnicas de diagnóstico más útiles que existen.
</details>

## Resumen

- **Nodo**: punto de conexión; **rama**: camino entre dos nodos con la misma corriente; **malla**: recorrido cerrado.
- **Ley de las corrientes** (conservación de la carga): lo que entra en un nodo sale. En el nodo 2, I1 = I2 + I3.
- **Ley de las tensiones** (conservación de la energía): la suma de tensiones en un recorrido cerrado es cero. Dos componentes en paralelo tienen la misma tensión.
- **Signos**: elige sentidos y respétalos; un resultado negativo indica el sentido contrario. Con el convenio pasivo, P = V·I > 0 es energía absorbida y la suma de potencias de todo el circuito es cero.
- **Método a mano**: incógnita en las tensiones de nodo, Ohm para las corrientes, KCL para la ecuación. El capítulo 9 lo sistematiza.
- Kirchhoff vale en el modelo de **elementos concentrados**: cables con resistencia (dibújalos como resistencias), campos magnéticos variables (encerrados en bobinas) y circuitos grandes frente a la longitud de onda lo rompen.
- Cuando las medidas «no cuadran», falta un elemento en el recorrido: muy a menudo, el propio amperímetro.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un nodo se unen cuatro cables. Por el primero entran 12 mA, por el segundo salen 5 mA y por el tercero entran 3 mA. ¿Cuánto vale la corriente del cuarto y hacia dónde va? ¿Y si mides 15 mA saliendo por el cuarto?</summary>

Con las que entran positivas: 12 − 5 + 3 + I4 = 0, así que I4 = −10 mA: **salen** 10 mA por el cuarto cable. Comprobación: entran 12 + 3 = 15 mA y salen 5 + 10 = 15 mA.

Si mides 15 mA saliendo por el cuarto, la suma da −5 mA: no cuadra, y como la carga no se acumula, hay un **quinto camino** que no ves (otro componente en el nodo, una fuga por la placa mojada) o una medida está mal (el amperímetro cambió el circuito, un signo al revés). Usado así, Kirchhoff encuentra conexiones que no sabías que existían.
</details>

<details class="ej" markdown="1">
<summary>2. Sin usar la ley de Ohm, solo Kirchhoff: en el circuito del capítulo con otras resistencias, mides V_pila = 8,80 V, V_R1 = 3,30 V, I2 = 6,0 mA e I1 = 10,0 mA. ¿Cuánto valen V_R2, V_R3 e I3? Después, con Ohm, deduce el valor de las tres resistencias y comprueba con ngspice.</summary>

KVL en la malla de la pila: V_R2 = 8,80 − 3,30 = 5,50 V. R2 y R3 en paralelo: V_R3 = 5,50 V. KCL en el nodo: I3 = 10,0 − 6,0 = 4,0 mA. Con Ohm: R1 = 3,30 V / 10 mA = 330 Ω, R2 = 5,50 / 0,006 ≈ 917 Ω y R3 = 5,50 / 0,004 = 1375 Ω.

```python
from fractions import Fraction as F
Vp, VR1, I1, I2 = F("8.80"), F("3.30"), F("0.010"), F("0.006")
VR2 = Vp - VR1
I3 = I1 - I2
print(float(VR2), float(I3 * 1000))  # => 5.5 4.0
print(round(VR1 / I1), round(VR2 / I2), round(VR2 / I3))  # => 330 917 1375
```

```spice
Ejercicio 2: valores deducidos solo de medidas
V1 1 0 8.8
R1 1 2 330
R2 2 0 916.667
R3 2 0 1375
.control
op
print v(2)  $ => 5.5 V
print -i(V1)  $ => 10 mA
.endc
.end
```

Kirchhoff reduce el número de cosas que tienes que medir.
</details>

<details class="ej" markdown="1">
<summary>3. Un microcontrolador y un motorcito comparten la pila de 6 V y un mismo cable de masa de 0,2 Ω hasta el negativo. El microcontrolador consume 20 mA y el motor 1 A. ¿A qué tensión está la «masa» del microcontrolador respecto al negativo de la pila? ¿Qué tensión le queda?</summary>

Por el cable de masa compartido vuelven las dos corrientes: KCL en el punto donde se unen da 1,02 A por el cable, y en sus 0,2 Ω caen 0,204 V. La «masa» del microcontrolador ya no está a 0 V respecto a la pila, sino a +0,204 V; si el cable de alimentación positivo también es compartido y tiene otros 0,2 Ω, al microcontrolador le llegan 6 − 0,204 − 0,204 ≈ 5,59 V.

```spice
Masa compartida entre un motor y un microcontrolador
Vpila 1 0 6
Rpos 1 2 0.2
Rmasa 3 0 0.2
Imcu 2 3 20m
Imotor 2 3 1
.control
op
print v(3)  $ => 0.204 V
print v(2)-v(3)  $ => 5.592 V
.endc
.end
```

(Las fuentes de corriente modelan los consumos; las conocerás en el capítulo 10.) Peor aún: la corriente del motor varía al arrancar y con cada vuelta, así que la «masa» del microcontrolador **salta** y sus entradas pueden leer valores falsos o reiniciarse. La solución es que el motor tenga su propio cable de masa hasta la pila (masa en estrella) y desacoplar la alimentación; lo verás en el proyecto del capítulo 27 y en el libro previsto *Diseño de placas*.
</details>
