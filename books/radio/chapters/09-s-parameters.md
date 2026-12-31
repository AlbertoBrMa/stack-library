# Parámetros S y el analizador vectorial

En baja frecuencia mides tensión y corriente, y con eso caracterizas un circuito: una resistencia es V/I y listo. A radiofrecuencia eso se estropea. A 433 MHz, un cable de 30 cm ya es una línea de transmisión, la tensión varía a lo largo del hilo, y no hay un punto único donde medir «la tensión». Lo que sí se puede medir con precisión es lo que sale y lo que entra por cada puerto, en forma de **ondas**. Los **parámetros S** son la manera de describir un circuito con esas ondas, y son el lenguaje con el que se especifican amplificadores, filtros, antenas y cables en RF.

En este capítulo verás qué son las ondas a y b, cómo se define cada parámetro S y qué significan para un cuadripolo, con dos ejemplos calculados: una carga desadaptada y una resistencia en serie en una línea de 50 Ω. Después, qué mide un analizador vectorial (VNA) y qué ficheros entrega, y por qué un NanoVNA es una buena herramienta para empezar. Las medidas de la mesa de este capítulo son las esperadas, no las medidas aquí.

## Ondas en lugar de tensiones

Una línea de transmisión con impedancia característica Z₀ (en este libro, 50 Ω) transporta dos ondas: una que va del generador a la carga, la **incidente**, y otra que vuelve de la carga, la **reflejada**. En cada punto, la tensión es la suma de las dos. Las ondas se definen normalizadas por Z₀ para que tengan unidades de raíz de potencia:

a = (V + Z₀ · I) / (2√Z₀)  (onda que entra en el puerto)
b = (V − Z₀ · I) / (2√Z₀)  (onda que sale del puerto)

Si la carga es exactamente Z₀, no hay onda reflejada (b = 0 en la carga). Si no lo es, parte de la onda vuelve. La fracción que vuelve es el **coeficiente de reflexión**, que ya viste en la carta de Smith (capítulo 3) y que aquí es el parámetro S₁₁ de un puerto. Cada parámetro es un cociente entre una onda que sale y una que entra, medido con las demás puertas terminadas en su impedancia característica para que no haya reflexiones extra.

## Los cuatro parámetros de un cuadripolo

Un cuadripolo tiene dos puertos. Sus cuatro parámetros S son:

- **S₁₁ = b₁ / a₁**, con el puerto 2 cargado en Z₀: la reflexión a la entrada (¿cuánto de lo que entra vuelve?).
- **S₂₁ = b₂ / a₁**, con el puerto 2 cargado: la transmisión de la entrada a la salida (la ganancia o la pérdida).
- **S₁₂ = b₁ / a₂**, con el puerto 1 cargado: la transmisión inversa.
- **S₂₂ = b₂ / a₂**, con el puerto 1 cargado: la reflexión a la salida.

Para un atenuador, S₂₁ te da la atenuación; para un filtro, S₂₁ es su curva de transmisión, que es la que mide el analizador en la figura del capítulo 8; y S₁₁ y S₂₂ te dicen si las dos puertas están adaptadas. Un amplificador se especifica con S₂₁ (ganancia) y con S₁₁ y S₂₂ (adaptación), y eso es todo lo que se necesita para conectarlo en cascada con otros, como verás en el capítulo 2 para la figura de ruido.

![Cuadripolo con dos puertos: a la izquierda entran a1 y sale b1; a la derecha entran a2 y sale b2.](figures/09-two-port.svg "Cada parámetro S es el cociente entre una onda que sale y una que entra")

## Primer ejemplo: una carga desadaptada

Una carga de 25 + j10 Ω conectada a una línea de 50 Ω tiene un coeficiente de reflexión Γ = (Z − Z₀) / (Z + Z₀). Como es un solo puerto, Γ es el S₁₁ de la carga. Con Python:

```python
Z0 = 50
Z = complex(25, 10)
gamma = (Z - Z0) / (Z + Z0)
print(round(abs(gamma), 3))  # => 0.356
```

Con |Γ| = 0,356 vuelve un 35,6 % de la amplitud (un 12,7 % de la potencia). Dos magnitudes derivadas que se leen en las pantallas de los analizadores son la **relación de onda estacionaria** (ROE) y la **pérdida de retorno**:

```python
import math

roe = (1 + abs(gamma)) / (1 - abs(gamma))
retorno = -20 * math.log10(abs(gamma))
print(round(roe, 1))       # => 2.1
print(round(retorno, 1))   # => 9.0
```

Con esas cuentas, la ROE sale de unas 2,1 y la pérdida de retorno de unos 9 dB. La ROE de 1 es adaptación perfecta. Lo importante es que la ROE y la pérdida de retorno son dos formas del mismo |Γ|: una sola medida con el analizador las da las dos.

## Segundo ejemplo: una resistencia en serie

Pon una resistencia de 50 Ω en serie en una línea de 50 Ω, con los dos extremos adaptados. ¿Cuánto vale S₂₁? Es el caso más sencillo de cuadripolo, y lo resuelves con las ondas: la potencia que llega a la salida es la que no se disipa en la resistencia. Para una serie Z entre dos puertos de impedancia Z₀:

S₂₁ = 2Z₀ / (2Z₀ + Z)

```python
Z0 = 50
Zs = 50
s21 = 2 * Z0 / (2 * Z0 + Zs)
print(round(s21, 3))                # => 0.667
print(round(20 * math.log10(s21), 2))  # => -3.52
```

La resistencia en serie deja pasar un 67 % de la amplitud, pero la potencia se reparte: −3,52 dB. Este es el valor que el analizador te mostraría como la transmisión de un atenuador de 3 dB ideal, sin reflexiones, con una pérdida que no depende de la frecuencia. Un atenuador de 6 dB adaptado es aún más directo: S₂₁ = 10^(−6/20) = 0,501. La ecuación es la misma: la RF no tiene nada de especial, pero las ondas dan la cifra limpia.

## El analizador vectorial

Un **analizador de redes vectorial** (VNA) mide los cuatro parámetros S de un cuadripolo, con su fase además de su amplitud. Por dentro tiene un generador barrido en frecuencia, puentes direccionales que separan las ondas incidentes y reflejadas en cada puerto, y receptores que comparan amplitud y fase. Lo que dan es, para cada frecuencia, un número complejo por cada parámetro.

Los resultados se guardan en ficheros **Touchstone**, con extensión `.s1p` (un puerto), `.s2p` (dos puertos) o `.sNp` (N puertos): texto con la frecuencia y, para cada parámetro, su parte real e imaginaria o su módulo y su fase. Muchas hojas de datos de componentes de RF dan sus parámetros S en ese formato, y las herramientas de diseño lo leen. Es la forma estándar de intercambiar datos de RF.

El **NanoVNA** es un VNA pequeño y barato que puedes usar de opcional en este libro. Sus medidas de adaptación y transmisión son útiles para diseñar y para depurar, pero tienen una incertidumbre mayor que un instrumento de laboratorio, y depende de su calibración, que es el tema del capítulo 11. Lo que se dice de sus medidas en este libro es lo esperado, no lo medido aquí.

## Qué se mide en la mesa

Con un VNA (o un NanoVNA) calibrado, mide la adaptación de una antena de juguete o de un filtro LC del capítulo 8. Lo que deberías ver es un S₁₁ que baja (en dB) cerca de la frecuencia de diseño, y que sube fuera de ella. Anota la frecuencia del mínimo y compárala con la de diseño: una diferencia de unos pocos megahercios se debe casi siempre a las tolerancias de los componentes o a la longitud de los cables. Los valores de referencia de estas pruebas son los que sale de los cálculos de este capítulo, no medidas del libro.

## Resumen

- Los parámetros S describen un circuito con ondas que entran y salen por cada puerto, normalizadas a la impedancia característica Z₀ = 50 Ω.
- S₁₁ es la reflexión de entrada y S₂₁ la transmisión directa. Para un cuadripolo, los cuatro parámetros lo caracterizan a una frecuencia.
- Con Γ = (Z − Z₀)/(Z + Z₀), la ROE y la pérdida de retorno son dos formas del mismo |Γ|.
- Una serie de 50 Ω en una línea de 50 Ω da S₂₁ = 0,667, es decir, −3,52 dB.
- Un VNA mide los cuatro parámetros con fase, y guarda los resultados en ficheros Touchstone (`.s1p`, `.s2p`).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ROE de una antena desadaptada</summary>

Una antena presenta Z = 100 + j0 Ω a una línea de 50 Ω. ¿Cuánto vale Γ, la ROE y la pérdida de retorno?

Solución: Γ = (100 − 50)/(100 + 50) = 1/3 = 0,333. La ROE es (1 + 0,333)/(1 − 0,333) = 2,0. La pérdida de retorno es −20·log₁₀(0,333) = 9,5 dB. Comprobación: la potencia reflejada es |Γ|² = 11 %; con eso, una ROE de 2 no es una alarma en un enlace de baja potencia, pero sí en un transmisor que necesita adaptación.

</details>

<details class="ej" markdown="1">
<summary>2. Atenuador de 10 dB</summary>

Un atenuador adaptado da S₂₁ = 0,316 en amplitud. Expresa esa atenuación en dB y explica por qué no depende de la impedancia si las dos puertas son de 50 Ω.

Solución: 20·log₁₀(0,316) = −10,0 dB. Un atenuador pasivo adaptado reparte la potencia entre sus resistencias; la relación entre las ondas de entrada y de salida depende solo de las resistencias del atenuador y de Z₀, así que, si Z₀ es 50 Ω en las dos puertas, el resultado es el mismo que en cualquier otro montaje con la misma pérdida. Es lo que hace útil a S₂₁ para especificar cadenas enteras.

</details>

<details class="ej" markdown="1">
<summary>3. Qué tiene que pasar con un VNA sin calibrar</summary>

Un VNA sin calibrar mide un S₁₁ de −3 dB en una carga que, en teoría, está bien adaptada. ¿Qué mirarías primero? Razona por las ondas, sin entrar todavía en el método de calibración.

Solución: primero, el cable y el adaptador entre el VNA y la carga: un cable mal terminado o un conector con reflexión propia suma su propia onda reflejada a la medida. Luego, la propia salida del VNA, que tiene una reflexión que no es cero. Ambas son reflexiones que no pertenecen a la carga y que la calibración del capítulo 11 mide y resta. Antes de culpar a la carga, separa las contribuciones.

</details>
