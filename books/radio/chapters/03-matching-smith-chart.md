# Adaptación y la carta de Smith

Conectas un módulo de 868 MHz a una antena de hilo, y el alcance es la mitad del que dice la hoja de datos. Nada está roto: la antena no se parece a la impedancia para la que se diseñó la salida del módulo, y una parte de la potencia rebota en la unión antes de salir al aire. Ese rebote es la **desadaptación**, y es el problema más frecuente en radiofrecuencia de un montaje casero.

Este capítulo define el coeficiente de reflexión, que mide cuánta potencia rebota; los números que se derivan de él (la ROE y la pérdida de retorno); la **carta de Smith**, la herramienta gráfica con la que los ingenieros de RF leen y diseñan adaptaciones; y las redes en L y en π, que son el circuito más sencillo para adaptar. Todo con cuentas que puedes repetir en Python.

## Qué es adaptar

Una línea de transmisión (un cable coaxial, una pista de la placa) tiene una **impedancia característica** Z₀. En radiofrecuencia el estándar es Z₀ = 50 Ω, y casi todo el equipo está diseñado para verla en sus puertos. Cuando la carta que ve el generador (la antena, un filtro, otro circuito) tiene una impedancia Z_L distinta, la onda que llega a la carga se refleja en parte, igual que un eco en un pasillo que cambia de anchura.

Si la carga coincide con Z₀, no hay reflexión y toda la potencia se transfiere. Si no coincide, la potencia se divide: una parte entra en la carga y otra vuelve al generador. **Adaptar** es añadir elementos entre la fuente y la carga para que el generador vea Z₀ y no rebote nada.

La adaptación no es un capricho de precisión. Con una antena desadaptada, la potencia que llega a radiarse baja, y además el amplificador del transmisor puede sufrir por la onda reflejada, y el receptor puede ver una señal más débil de la que cabría esperar. Por eso los módulos de RF traen un circuito de adaptación en la placa, y por eso el diseño de la placa es parte de la RF (capítulo 13 de *Diseño de placas*).

## El coeficiente de reflexión

Se define el **coeficiente de reflexión** Γ como el cociente entre la onda reflejada y la incidente en la carga:

Γ = (Z_L − Z₀) / (Z_L + Z₀)

Es un número complejo, porque la impedancia tiene parte real y parte imaginaria. Lo que importa es su módulo |Γ|: entre 0 (adaptación perfecta) y 1 (reflexión total, como un circuito abierto o un cortocircuito). Un caso práctico: si Z_L = Z₀, Γ = 0; si Z_L es un cortocircuito (Z_L = 0), Γ = −1; si es un circuito abierto (Z_L muy grande), Γ = +1.

De |Γ| salen tres magnitudes que verás en las hojas de datos y en los instrumentos:

- **ROE** (relación de onda estacionaria, VSWR en inglés): ROE = (1 + |Γ|) / (1 − |Γ|). Va de 1 (perfecta) hacia el infinito.
- **Pérdida de retorno**: RL = −20 · log₁₀|Γ| en dB. Cuanto más alta, mejor.
- **Pérdida por desadaptación**: la potencia que no entra en la carga, −10 · log₁₀(1 − |Γ|²) en dB.

Pensemos en una antena medida como 35 + j20 Ω a 868 MHz, conectada a una línea de 50 Ω. Calculamos Γ y lo demás:

```python
from math import log10

Z0 = 50
Z = complex(35, 20)  # impedancia de la antena, en ohmios

gamma = (Z - Z0) / (Z + Z0)
m = abs(gamma)
print(round(m, 3))  # => 0.286
print(round(-20 * log10(m), 1))  # => 10.9
print(round((1 + m) / (1 - m), 2))  # => 1.8
print(round(-10 * log10(1 - m ** 2), 2))  # => 0.37
```

Con |Γ| = 0,286, la pérdida de retorno es de 10,9 dB, la ROE de 1,80 y la potencia que no entra en la carga, 0,37 dB, es un 8 % de la que sale del transmisor. Una desadaptación así no se ve en el alcance de un vistazo, pero se nota en un enlace de cien metros, y por eso conviene medirla antes de dar por buena una antena. Fíjate en que el número de la pérdida de retorno y el de la ROE dicen lo mismo con otra escala: el ingeniero los usa según lo que lea en la hoja de datos.

## La carta de Smith

Calcular Γ para cada impedancia que pruebas es lento. En 1939, Phillip Smith dibujó un mapa en el que cada punto del plano de Γ corresponde a una impedancia normalizada z = Z/Z₀. Es la **carta de Smith**, y se usa desde entonces para leer una adaptación de un vistazo.

Su construcción tiene dos familias de curvas que conviene reconocer:

- **Círculos de resistencia constante** *r*. Son círculos tangentes a la línea vertical del extremo derecho del diagrama. Cuanto mayor es *r*, más pequeño el círculo y más cerca de ese extremo. El círculo de *r = 1* pasa por el centro de la carta, que es donde está la adaptación con 50 Ω.
- **Arcos de reactancia constante** *x*. Son arcos que nacen en el borde exterior y terminan en el extremo derecho. Una reactancia positiva (inductiva) queda en la mitad superior de la carta y una negativa (capacitiva) en la inferior.

El centro de la carta es z = 1, es decir, Z = Z₀ = 50 Ω: la adaptación perfecta. El borde exterior es |Γ| = 1, reflexión total. Un punto en el interior, a distancia *d* del centro, tiene |Γ| = d.

![Carta de Smith con los círculos de resistencia constante r = 0, 0,5, 1 y 2, los arcos de reactancia constante, el círculo unidad y el punto de la antena de 35 + j20 Ω normalizada, que queda a 0,70 + j0,40 y marcado con su ROE.](figures/03-rf-smith-chart.svg "La antena de 35 + j20 Ω sobre la carta de Smith de 50 Ω")

Cómo leer la figura: el punto 0,70 + j0,40 está en la mitad superior, cerca del centro, con una resistencia entre la de 0,5 y la de 1. Para adaptarlo hay que mover el punto hacia el centro. Ese movimiento es lo que hacen los elementos de la red de adaptación: una **inductancia en serie** sube el punto por el círculo de resistencia constante hacia arriba (reactancia positiva); una **capacidad en paralelo** lo mueve por el círculo de conductancia constante. Las direcciones exactas dependen de la carta que uses, y para trabajar con ella conviene practicar con un simulador o con la carta impresa, pero la idea es la misma: cada elemento desplaza el punto por una trayectoria conocida.

Conviene decirlo: la carta de Smith es un diagrama, no un cálculo. Las cuentas exactas se hacen con números, como en las secciones siguientes, y la carta sirve para comprobar que el resultado tiene sentido y para ver de un vistazo qué elemento hace falta.

## Adaptación con una red en L

La red más sencilla tiene dos elementos, uno en serie y otro en paralelo, y forma una L. Sirve para adaptar una resistencia alta a una baja, o al revés. Si la carga es R_L y la fuente ve R_alta > R_L, el método es el siguiente:

1. Calcular el factor de calidad Q = √(R_alta / R_L − 1).
2. Poner el elemento en **serie** en el lado de la carga de reactancia X_serie = Q · R_L.
3. Poner el elemento en **paralelo** en el lado de la fuente, de reactancia X_paralelo = R_alta / Q (con signo opuesto al de la serie).

Un ejemplo: adaptar una carga de 10 Ω a una línea de 50 Ω a 433,92 MHz. Aquí Q = √(50/10 − 1) = 2, la reactancia en serie es 20 Ω, y la del paralelo, 25 Ω. Como la serie es inductiva (+j20 Ω) y la paralelo capacitiva (−j25 Ω), los valores reales son L = X / (2πf) y C = 1 / (2πf · X):

```python
from math import pi, sqrt

f = 433.92e6
R_L, R_ALTA = 10, 50

q = sqrt(R_ALTA / R_L - 1)
x_serie = q * R_L
x_paralelo = R_ALTA / q

print(round(q, 2))  # => 2.0
print(round(x_serie / (2 * pi * f) * 1e9, 2))  # => 7.34
print(round(1 / (2 * pi * f * x_paralelo) * 1e12, 2))  # => 14.67
```

El resultado es una bobina de unos 7,3 nH en serie con la carga y un condensador de unos 14,7 pF en paralelo con la línea de 50 Ω. Compruébalo: la combinación 10 + j20 Ω en paralelo con −j25 Ω da exactamente 50 Ω. Hay dos advertencias. La primera es que estos valores solo adaptan a esa frecuencia: un L cambia su reactancia con la frecuencia, así que el ancho de banda de adaptación es estrecho, y cuanto mayor es la relación de resistencias, más estrecho. La segunda es que los valores reales de un condensador de 14,7 pF y de una bobina de 7,3 nH tienen parásitos, que el capítulo 4 estudia. Un diseño de 868 MHz con componentes SMD no coincide con el de la hoja, y lo que se hace en el laboratorio es un ajuste con un analizador (capítulo 9).

## Redes en π y el resto

Una red en π, con dos condensadores en paralelo y una bobina entre ellos, da más grados de libertad y se usa para filtrar armónicos a la vez que adapta. Es el circuito que verás en la salida de muchos transmisores, porque el propio filtro de salida atenúa lo que no sea la fundamental. Su diseño sale de combinar dos redes en L, y no lo necesitas para el resto del libro.

Otra solución habitual es el **balun** (transformador de impedancias o de modo), que adapta entre una línea asimétrica (el coaxial) y una simétrica (un dipolo). Y en un montaje de baja potencia, muchas veces la solución es una pista de longitud determinada, un *stub*, que el capítulo 13 de *Diseño de placas* sabe calcular. El criterio es el mismo en todos los casos: primero se mide la impedancia, luego se elige la red con la carta de Smith o con cuentas, y al final se comprueba con un analizador vectorial.

## Resumen

- **Adaptar** es que la carga vea la impedancia de la línea, normalmente 50 Ω, para que no rebote potencia.
- El **coeficiente de reflexión** Γ = (Z_L − Z₀)/(Z_L + Z₀) da la ROE = (1 + |Γ|)/(1 − |Γ|) y la pérdida de retorno −20 · log₁₀|Γ|.
- La **carta de Smith** dibuja impedancias normalizadas: el centro es la adaptación, los círculos son resistencias constantes y los arcos, reactancias constantes.
- Una **red en L** adapta dos resistencias con Q = √(R_alta/R_baja − 1): una reactancia en serie de Q·R_baja y otra en paralelo de R_alta/Q.
- Las redes son estrechas en frecuencia, y los componentes reales tienen parásitos: la adaptación se comprueba siempre con medida.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Pérdida de retorno de una carga de 75 Ω</summary>

Una antena tiene impedancia real de 75 Ω y la línea es de 50 Ω. Calcula |Γ|, la pérdida de retorno y la ROE.

Solución: Γ = (75 − 50)/(75 + 50) = 0,2. La pérdida de retorno es −20 · log₁₀(0,2) ≈ 14,0 dB, y la ROE = (1 + 0,2)/(1 − 0,2) = 1,5. Es una desadaptación que casi no se nota: solo un 4 % de la potencia se refleja. Compruébalo con `print(round(-20 * log10(0.2), 1))`, que da 14.0.

</details>

<details class="ej" markdown="1">
<summary>2. Adaptar 50 Ω a 200 Ω</summary>

Quieres adaptar una carga de 200 Ω a una línea de 50 Ω con una red en L a 868 MHz. ¿Qué elemento va en serie y cuál en paralelo, y cuáles son sus valores?

Solución: la resistencia alta es la de la carga (200 Ω), así que el elemento en paralelo va sobre la carga y el elemento en serie entre la carga y la línea. Q = √(200/50 − 1) = √3 ≈ 1,732. La reactancia en serie es Q·R_baja = 1,732 · 50 ≈ 86,6 Ω (inductiva, +j86,6 Ω) y la del paralelo, R_alta/Q = 200/1,732 ≈ 115,5 Ω (capacitiva, −j115,5 Ω). Los valores son L ≈ 15,9 nH y C ≈ 1,59 pF. Es el mismo método que en el texto, con los papeles invertidos. La única prueba que cuenta es comprobar que la impedancia vista desde la línea da 50 Ω: 200 Ω en paralelo con −j115,5 Ω da 50 − j86,6 Ω, y la serie +j86,6 Ω lo deja en 50 Ω.

</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué la carta de Smith tiene el centro en 50 Ω?</summary>

Explica qué significa que el centro de la carta sea z = 1 y por qué hace falta normalizar las impedancias antes de dibujarlas.

Solución: cada impedancia se divide entre Z₀ antes de representarla, de modo que el valor z = 1 corresponde a Z = Z₀. Así, la misma carta sirve para cualquier línea (50, 75 o 300 Ω): basta con normalizar la carga respecto a la impedancia de esa línea. El centro es el único punto de adaptación perfecta, porque en él Γ = 0. Si dibujáramos Z en ohmios, habría que rehacer la carta para cada Z₀, y los círculos y arcos cambiarían de sitio.

</details>
