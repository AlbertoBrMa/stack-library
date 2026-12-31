# Mezcladores: cambiar de frecuencia

Tu receptor de 433 MHz recibe una señal a 433 MHz, pero el circuito que la amplifica y la filtra con precisión funciona mejor a 10 MHz. ¿Cómo pasas de una frecuencia a otra sin cambiar la información que lleva? La respuesta es el **mezclador**: un circuito que multiplica dos señales. Con esa multiplicación aparecen frecuencias nuevas, la suma y la diferencia de las originales, y casi todos los receptores y transmisores que existen usan una variante de esta idea en algún punto de la cadena.

En este capítulo verás por qué multiplicar dos senoidales produce la suma y la diferencia de sus frecuencias, cómo se construye un mezclador real a partir de un elemento no lineal, y por qué aparecen dos problemas que no tenías: la **frecuencia imagen**, que entra por el mismo sitio que la señal útil, y los **espurios**, combinaciones de múltiplos de ambas frecuencias que llegan a la salida sin que nadie las haya invitado. Al final, una práctica de mesa con un mezclador de juguete y un generador de señal.

## El problema: una frecuencia que no quieres

Un receptor superheterodino (capítulo 14) convierte la señal de RF a una **frecuencia intermedia** (FI) fija. Así, el filtro, el amplificador y la demodulación trabajan siempre a la misma frecuencia, con independencia de en qué canal estés sintonizando. Para eso hace falta un oscilador local (LO) que se pueda ajustar y un circuito que combine ambos. Ese circuito es el mezclador.

La idea no es nueva para ti: la forma más sencilla de pensar en ella es la de los **batidos** de dos cuerdas casi iguales. Si tocas dos notas a 440 Hz y a 443 Hz, oyes un batido de 3 Hz: la diferencia. Un mezclador hace algo parecido en el dominio eléctrico, pero con frecuencias de megahercios.

## Por qué multiplicar produce frecuencias nuevas

Multiplicar dos senoidales da, con la identidad trigonométrica del producto:

cos(a) · cos(b) = ½ · [cos(a − b) + cos(a + b)]

Es decir, la salida tiene dos componentes, una a la **diferencia** de las frecuencias y otra a la **suma**. Con una RF de 433 MHz y un LO de 423 MHz, obtienes 10 MHz (la FI que querías) y 856 MHz (que se filtra después). La amplitud de cada componente es la mitad del producto de las amplitudes.

Comprobémoslo con números. Como el ordenador no puede manejar 433 MHz en tiempo continuo, uso una frecuencia de muestreo de 2000 Hz y 2000 muestras: la resolución es de 1 Hz, y las frecuencias de este ejemplo caben en la banda. Las frecuencias son las del ejemplo de la mesa, escaladas en el mismo factor para que el cálculo sea exacto.

```python
import math

FS = 2000          # muestras por segundo
N = 2000           # muestras: resolución de 1 Hz
RF, LO = 433, 423  # hercios (escalados)

def amplitud_en(x, f):
    """Amplitud de la componente de frecuencia f (Hz) de la señal x."""
    re = sum(x[n] * math.cos(2 * math.pi * f * n / FS) for n in range(N))
    im = sum(x[n] * math.sin(2 * math.pi * f * n / FS) for n in range(N))
    return 2 * math.hypot(re, im) / N

mezcla = [math.cos(2 * math.pi * RF * n / FS) * math.cos(2 * math.pi * LO * n / FS)
          for n in range(N)]
print(round(amplitud_en(mezcla, 10), 2))   # => 0.5
print(round(amplitud_en(mezcla, 856), 2))  # => 0.5
print(round(amplitud_en(mezcla, 433), 2))  # => 0.0
```

La componente de 10 Hz (la diferencia) y la de 856 Hz (la suma) tienen amplitud 0,5, que es la mitad de 1 · 1. La entrada original, 433 Hz, ha desaparecido: el producto no contiene la señal de partida. Por eso al mezclador se le llama también **convertidor de frecuencia**: no amplifica lo que entra, lo traslada.

## Un mezclador real: el elemento no lineal

Un multiplicador ideal es un bloque de matemáticas. En hardware, la multiplicación sale de un elemento **no lineal**: un diodo, un par de transistores o un conjunto de diodos en anillo. La clave es que la corriente que pasa por el elemento no es proporcional a la tensión aplicada. Si metes en él dos señales a la vez, la respuesta contiene los productos cruzados que buscas.

Los mezcladores **pasivos**, de diodos, no tienen alimentación propia y necesitan que el LO entregue bastante potencia para conmutar los diodos. Sus pérdidas de conversión (la potencia de la FI frente a la de la RF) son altas: del orden de 6 a 7 dB en los mezcladores equilibrados de anillo, un dato típico que tienes que tomar de la hoja de datos del modelo que compres. Los mezcladores **activos**, de transistores (la celda de Gilbert, por ejemplo), pueden dar ganancia de conversión, a cambio de consumir corriente y de ser menos lineales con señales grandes.

Hay una magnitud que resume lo lineal que es un mezclador: el **punto de intercepción de tercer orden** (IIP3), la potencia de entrada a la que los productos de intermodulación igualarían la señal útil. Para ti basta con saber que un mezclador con un IIP3 alto tolera mejor las señales fuertes cercanas a la útil; el capítulo 15 vuelve sobre la sensibilidad y el ruido del receptor.

![Diagrama de bloques de un mezclador: la señal de RF y la del oscilador local entran y la frecuencia intermedia sale; el oscilador local se encuentra encima del mezclador.](figures/07-mixer-block.svg "Un mezclador es una caja con tres puertos: RF, LO y FI")

## La frecuencia imagen

Vuelve a la cuenta. Si la FI es la diferencia RF − LO, también lo es la de cualquier señal a LO − FI, porque |LO − (LO − FI)| = FI. Con el LO en 423 MHz y la FI en 10 MHz, una señal a 413 MHz produce **la misma FI**. Esa señal es la **frecuencia imagen**: entra por el mismo sitio que la útil, y el filtro de FI no puede distinguirlas.

Lo compruebo con el mismo montaje:

```python
imagen = [math.cos(2 * math.pi * 413 * n / FS) * math.cos(2 * math.pi * LO * n / FS)
          for n in range(N)]
print(round(amplitud_en(imagen, 10), 2))  # => 0.5
```

Para cada LO hay dos frecuencias de RF que dan la misma FI: la que quieres y su imagen, a 2 · FI de distancia de la primera. El remedio es doble: un **filtro de preselección** en la entrada, que deja pasar la banda de RF y atenúa la imagen (con el margen de 20 MHz de este ejemplo es fácil; con una FI baja y una banda llena, no), y elegir una FI **alta** para que la imagen quede lejos. Los receptores de banda ancha usan incluso dos conversiones para alejar la imagen.

## Espurios: las combinaciones que nadie pidió

La no linealidad no solo produce la suma y la diferencia. Un elemento real genera también múltiplos: las combinaciones n · LO ± m · RF, con n y m enteros. Son los **espurios** de un mezclador, y aparecen en la FI aunque la RF no tenga ninguna componente próxima.

```python
lista = sorted(set(abs(n * LO - m * RF) for n in range(1, 3) for m in range(1, 3)))
print(lista)  # => [10, 20, 413, 443]
```

Con 2 · LO − 2 · RF sale 20 Hz (el doble de la FI), con 2 · LO − RF sale 413 Hz (la imagen), y con LO − 2 · RF, 443 Hz. Sus amplitudes dependen de la potencia del LO y de la no linealidad del elemento, y la hoja de datos da, para cada mezclador, la potencia de las combinaciones más fuertes. Lo que sí debes recordar es el método: antes de elegir la FI, lista las combinaciones de orden bajo que caen en la banda de salida y mira cuáles tienen que filtrarse.

Hay dos reglas que ahorran mucho disgusto. La primera: a mayor potencia de RF, más espurios de orden alto; por eso no conviene meter una señal fuerte en un mezclador. La segunda: un mezclador equilibrado (de anillo o doble equilibrado) suprime las componentes de LO y de RF en la salida, así que deja solo las combinaciones de orden impar.
## Qué se mide en la mesa

Con un generador de señal (capítulo 10 y su analizador de espectros), un mezclador de juguete y un segundo generador para el LO, puedes ver con tus ojos estas cuentas. Pon la RF a −20 dBm y el LO a +7 dBm, como indica la hoja del mezclador, y mira la salida en el analizador: la FI a la diferencia, la suma y los espurios. Anota las amplitudes de cada una. Los valores que vas a leer no son los de este capítulo: dependen del modelo concreto, de los cables y del LO, y lo que importa es que la FI aparezca donde la cuenta dice y que la imagen se pueda atenuar con el filtro.

## Resumen

- Un mezclador multiplica dos señales. Con cos(a)·cos(b) = ½[cos(a − b) + cos(a + b)], la salida tiene la diferencia y la suma de las frecuencias.
- La multiplicación sale de un elemento no lineal (diodos, transistores). Los pasivos pierden potencia en la conversión; los activos pueden dar ganancia.
- La FI de RF − LO tiene una imagen en LO − FI, a 2 · FI de la señal útil. Se elimina con preselección y con una FI alta.
- Las combinaciones n · LO ± m · RF son espurios. Lístalas antes de elegir la FI y mira cuáles caen en la banda.
- Un mezclador equilibrado suprime LO y RF en la salida; la hoja de datos da las pérdidas de conversión, el IIP3 y las potencias de LO que hacen falta.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Frecuencia de FI y de imagen</summary>

Un receptor sintoniza una RF de 868,3 MHz con un LO de 878,3 MHz. ¿Cuál es la FI? ¿Qué frecuencia imagen tiene?

Solución: la FI es |RF − LO| = 10 MHz. Una frecuencia f produce la misma FI si |f − LO| = 10 MHz, y la que no es la RF es f = LO + 10 MHz = 888,3 MHz. Es decir, la imagen está a 2·FI de la RF, al otro lado del LO. Comprobación: |888,3 − 878,3| = 10 MHz.

</details>

<details class="ej" markdown="1">
<summary>2. Combinaciones de orden 2</summary>

Con LO = 423 MHz y RF = 433 MHz, ¿qué combinaciones de orden 2 de la forma n·LO − m·RF dan 20 MHz y 413 MHz?

Solución: 2·RF − 2·LO = 866 − 846 = 20 MHz, el doble de la FI. Y 2·LO − RF = 846 − 433 = 413 MHz, que es la frecuencia imagen del capítulo: por eso la imagen aparece también en la lista de espurios. Listar las combinaciones te dice qué tiene que filtrar la preselección.

</details>

<details class="ej" markdown="1">
<summary>3. El sentido de la conversión</summary>

¿Por qué un mezclador con pérdidas de 6 dB puede ser preferible a uno activo con 10 dB de ganancia en un receptor con una señal fuerte cerca de la útil? Responde con el concepto de linealidad.

Solución: el mezclador activo tiene ganancia, pero si la señal fuerte cercana entra en su zona no lineal, genera productos de intermodulación que caen sobre la útil y no pueden filtrarse. El pasivo, aunque pierda potencia, suele tener un IIP3 más alto. En un receptor, la ganancia se puede recuperar después con un amplificador de FI, pero la intermodulación, una vez creada, ya no se separa de la señal. Por eso la hoja de datos del mezclador da el IIP3 junto a las pérdidas.

</details>
