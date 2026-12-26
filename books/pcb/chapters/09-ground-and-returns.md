# Masas y retornos

En un esquema, la masa es un símbolo: un triángulo o unas rayas que se repiten por todas partes y que significan «0 V, aquí y en cualquier sitio». Esa abstracción es tan cómoda que hace olvidar lo esencial: **toda corriente que sale de una fuente vuelve a ella**, y la masa es el camino de vuelta de casi todas. En la placa, ese camino es cobre, con su resistencia y su inductancia, y la tensión que cae en él hace que «0 V» valga cosas distintas en sitios distintos.

Este capítulo trata la masa como lo que es: el conductor de retorno de todas las corrientes. Verás que la corriente de vuelta no elige el camino más corto sino el de menor **impedancia**, que en cuanto los flancos son rápidos es el que va justo **debajo de la pista** de ida; calcularás cuánto se ensancha esa franja de retorno en las placas de referencia y cuánta inductancia tiene un lazo según su forma; verás qué le pasa a la corriente cuando encuentra una ranura en el plano, y por qué la vieja receta de separar la masa analógica de la digital suele empeorar las cosas. El capítulo 26 de *Electrónica de potencia* ya aplicó estas ideas al lazo caliente de un convertidor; aquí se explican desde la física y para cualquier señal.

## La corriente siempre vuelve

Una salida de un microcontrolador que pasa de 0 a 5 V empuja corriente por la pista hacia la entrada que la recibe, para cargar su capacidad y la de la pista. Esa corriente no se queda en la entrada: atraviesa la capacidad (como corriente de desplazamiento) y sigue por la masa hasta la patilla GND del microcontrolador, y por su condensador de desacoplo vuelve a la patilla VCC. El circuito completo es un **lazo**: la ida por la pista de señal y la vuelta por la masa.

Esa vuelta tiene tres consecuencias que el esquema no enseña:

1. La corriente de vuelta **cae tensión** en la masa (`R·I` y, sobre todo, `L·di/dt`). Todo lo que tome su referencia en ese tramo de masa ve esa caída como una señal.
2. El lazo es una **espira**: crea un campo magnético proporcional a su área, que induce tensión en los lazos vecinos (diafonía, capítulo 14) y radia (capítulo 17).
3. Por lo mismo, el lazo tiene una **inductancia** que crece con su área, y que limita lo deprisa que puede cambiar la corriente.

Las tres se reducen con la misma medida: que el lazo sea pequeño, es decir, que **la vuelta vaya pegada a la ida**.

## Por dónde vuelve: resistencia o inductancia

Imagina una pista en la cara de arriba de la placa de dos capas de referencia, con la cara de abajo entera de masa. La pista va de A a B dando un rodeo en forma de U para esquivar un conector. ¿Por dónde vuelve la corriente de B a A por el plano?

- En **continua**, la corriente se reparte para que la caída sea mínima: por el camino de menor **resistencia**, que en un plano es más o menos la línea recta de B a A, ensanchada.
- A frecuencias altas, la impedancia de cada camino es `R + jωL`, y `ωL` acaba mandando. La corriente se reparte para que la **inductancia** del lazo sea mínima, y el lazo de menos inductancia es el de menos área: el que va **justo debajo de la pista**, siguiendo la U.

El cambio de un régimen a otro llega cuando `ωL` se hace comparable a `R`. Con la pista en U del ejemplo (60 mm de recorrido, 30 mm de A a B) se puede estimar el orden de magnitud. La resistencia de lámina del plano de 35 µm es de 0,49 mΩ por cuadrado (capítulo 7). El camino recto, de 30 mm de largo y muy ancho, es más o menos un cuadrado; el que va bajo la pista, de 60 mm, se concentra en una franja de unos 9 mm (lo verás en la sección siguiente), unos siete cuadrados. La diferencia de inductancia entre los dos lazos, unas decenas de nanohenrios:

```python
import math

R_CUADRO = 1.72e-8 / 35e-6          # Ω por cuadrado, cobre de 35 µm
r_recto = 1 * R_CUADRO
r_debajo = 60 / 9 * R_CUADRO
delta_l = 40e-9                     # estimación de la diferencia de inductancia de los dos lazos
f_cambio = (r_debajo - r_recto) / (2 * math.pi * delta_l)
print(round(r_recto * 1000, 2), round(r_debajo * 1000, 2), "mΩ")  # => 0.49 3.28 mΩ
print(round(f_cambio / 1000), "kHz")  # => 11 kHz
```

Del orden de 10 kHz. Es una estimación de juguete (la corriente en un plano no elige entre dos caminos, se reparte de forma continua), pero el orden de magnitud es el que importa: en placas de tamaño normal, **por encima de unas decenas de kilohercios la corriente de vuelta sigue a la pista**. Y cualquier flanco digital, aunque la señal sea de 1 kHz, tiene su energía en las decenas de megahercios (capítulo 12). Para los flancos, la masa no es «un cobre cualquiera conectado a 0 V»: es la mitad del lazo de cada pista, y su forma la dibuja la pista.

![Dos vistas en planta de la misma placa, una encima de otra. Una pista de la cara de arriba va del punto A al punto B dando un rodeo en forma de U alrededor de un conector; la cara de abajo es un plano de masa. Arriba, en continua y baja frecuencia: la corriente de vuelta, en azul, va por el plano casi en línea recta de B a A, ensanchada, por el camino de menor resistencia, y el lazo que forma con la pista encierra toda el área de la U. Abajo, a frecuencias altas: la corriente de vuelta va por el plano justo debajo de la pista, siguiendo la U, por el camino de menor inductancia, y el lazo casi no encierra área.](figures/09-return-paths.svg "La vuelta por el camino de menor resistencia en continua y por debajo de la pista en alta frecuencia")

## La franja de retorno

¿Cuánto se ensancha la corriente de vuelta bajo la pista? Para una pista estrecha a una altura `h` sobre un plano, la densidad de corriente en el plano a una distancia `x` del eje de la pista sale del método de las imágenes, y es una fórmula clásica (Howard Johnson la usa para explicar la diafonía):

`J(x) = (I / (π·h)) · 1 / (1 + (x/h)²)`

Una curva en forma de campana cuyo ancho lo pone `h`. La fracción de la corriente que vuelve dentro de una franja de ±k·h es `(2/π)·atan(k)`:

```python
def fraccion(k):
    """Parte de la corriente de vuelta que va a menos de k alturas del eje de la pista."""
    return 2 / math.pi * math.atan(k)

print([round(fraccion(k), 3) for k in (1, 3, 10)])  # => [0.5, 0.795, 0.937]
```

La mitad de la corriente vuelve a menos de una altura del eje de la pista, el 80 % a menos de tres alturas y el 94 % a menos de diez. Con las placas de referencia (capítulo 8):

```python
for nombre, h in (("dos capas", 1.53), ("cuatro capas", 0.20)):
    print(f"{nombre}: el 80 % en ±{3 * h:.1f} mm, pico {1 / (math.pi * h):.2f} A/mm por amperio")
```

```text
dos capas: el 80 % en ±4.6 mm, pico 0.21 A/mm por amperio
cuatro capas: el 80 % en ±0.6 mm, pico 1.59 A/mm por amperio
```

En la placa de dos capas, la corriente de vuelta de una pista ocupa una franja de casi un centímetro de ancho; en la de cuatro, poco más de un milímetro. Esa franja es la que no conviene cortar, y la que se solapa con la de la pista vecina: dos pistas a 3 mm en una placa de dos capas comparten buena parte de su camino de vuelta y se acoplan (capítulo 14); en la de cuatro capas, apenas.

![Gráfica de la densidad de la corriente de vuelta en el plano frente a la distancia al eje de la pista, de −6 a +6 mm, para 1 A en la pista. Con la placa de dos capas, con el plano a 1,53 mm, la curva es una campana ancha y baja, con un pico de 0,21 A/mm. Con el apilado de cuatro capas, con el plano a 0,20 mm, la campana es estrecha y alta, con un pico de 1,59 A/mm, y cae casi a cero a 1 mm del eje. Las dos curvas encierran la misma área, 1 A.](figures/09-return-density.svg "La corriente de vuelta se concentra bajo la pista en una franja de unas pocas alturas: ancha en dos capas, estrecha en cuatro")

## El área del lazo es su inductancia

La inductancia de un lazo crece con su área, y se puede calcular para las formas sencillas. Para una pista sobre un plano, el plano actúa como un espejo: la vuelta se comporta como una pista imagen a una distancia `2h`, y la inductancia por unidad de longitud es la de un hilo sobre un plano, `(µ0/2π)·acosh(h/r)`, con `r` el radio equivalente de la pista (para una tira plana y delgada, un cuarto de su ancho). Para una pista con su vuelta por otra pista separada `s`, como en una placa sin plano, `(µ0/π)·acosh(s/2r)`:

```python
MU0 = 4e-7 * math.pi

def l_sobre_plano(h, ancho):
    """Inductancia del lazo pista-plano por metro (aproximada: válida si h es mayor que el ancho)."""
    return MU0 / (2 * math.pi) * math.acosh(h / (ancho / 4))

def l_dos_pistas(s, ancho):
    """Inductancia del lazo de dos pistas paralelas separadas s, por metro."""
    return MU0 / math.pi * math.acosh(s / (2 * ancho / 4))

nh_mm = 1e6   # de H/m a nH/mm
print(round(l_sobre_plano(1.53e-3, 0.3e-3) * nh_mm, 2), "nH/mm")  # => 0.74 nH/mm
print(round(l_sobre_plano(0.20e-3, 0.3e-3) * nh_mm, 2), "nH/mm")  # => 0.33 nH/mm
print(round(l_dos_pistas(10e-3, 0.3e-3) * nh_mm, 2), "nH/mm")  # => 1.96 nH/mm
print(round(l_dos_pistas(30e-3, 0.3e-3) * nh_mm, 2), "nH/mm")  # => 2.4 nH/mm
```

Una pista de 0,3 mm sobre el plano de la placa de dos capas forma un lazo de 0,74 nH por milímetro; sobre el de la de cuatro capas, unos 0,33 nH/mm (aquí la aproximación ya va justa, porque el plano está más cerca que el ancho de la pista; el capítulo 13 usa fórmulas mejores). Sin plano, con la vuelta por una pista a 1 o 3 cm, entre 2 y 2,4 nH/mm: **tres veces más que con el plano de la placa de dos capas, y siete más que con el de cuatro**. Fíjate en que la separación está dentro de un logaritmo: alejar la vuelta de 1 a 3 cm solo sube un 20 % la inductancia. Lo que de verdad la baja es tener la vuelta **pegada** a la ida en toda su longitud, y eso es justo lo que hace un plano.

Para un lazo rectangular de hilo, como el de un montaje con cables en la mesa, también hay fórmula. Un cuadrado de 10 cm de lado hecho con hilo de 0,5 mm de diámetro:

```python
def l_cuadrado(lado, radio):
    """Inductancia de una espira cuadrada de hilo redondo (fórmula clásica de Grover)."""
    return 2 * MU0 * lado / math.pi * (math.log(lado / radio) - 0.774)

print(round(l_cuadrado(0.10, 0.25e-3) * 1e9), "nH")  # => 417 nH
```

Más de 400 nH: casi medio microhenrio para un lazo que en la mesa parece inofensivo. Con 50 mA que cambian en 5 ns, `L·di/dt` son 4 V.

## Ranuras y planos partidos

Un plano de masa solo funciona si la corriente de vuelta puede ir por debajo de la pista. Una **ranura** en el plano bajo una pista (una fila de vías con sus antipads tan juntos que se tocan, un hueco para pasar otra pista por la cara del plano, o un corte hecho a propósito para «separar masas») obliga a la vuelta a **rodearla**. El lazo crece en lo que mide el rodeo, y con él la inductancia, el campo que se escapa y la tensión que cae en la masa.

![Dos vistas en planta de un plano de masa con una pista de reloj en la cara de arriba que lo cruza de izquierda a derecha. Arriba, el plano tiene una ranura vertical de varios centímetros justo donde pasa la pista: la corriente de vuelta, en azul, que iba bajo la pista, al llegar a la ranura tiene que bajar hasta su extremo, rodearla y volver a subir hasta debajo de la pista, de modo que el lazo encierra un área grande junto a la ranura. La masa de un ADC está conectada al plano justo en el camino del rodeo. Abajo, la misma placa con la ranura cerrada bajo la pista (el plano vuelve a ser continuo donde pasa la pista y la ranura empieza más abajo): la vuelta sigue recta bajo la pista y el ADC queda fuera de su camino.](figures/09-slot.svg "Una ranura bajo la pista obliga a la vuelta a rodearla: el lazo crece y la masa de lo que haya en el rodeo salta con cada flanco")

Cuánto empeora se ve en una simulación sencilla: el reloj de un bus SPI (una salida de 5 V con flancos de 3 ns, una hipótesis prudente para un pin CMOS rápido, y unos 25 Ω de resistencia de salida) carga 50 pF de pista y de entrada. Su corriente de vuelta pasa por un tramo de masa que comparte con la referencia de un ADC. Con el plano entero, ese tramo compartido tiene unas décimas de nanohenrio; con una ranura que obliga a un rodeo de un par de centímetros, del orden de 10 nH (con el orden de 1 nH por milímetro de rodeo de la sección anterior):

```spice
Rebote de masa: el reloj de SPI y la masa del ADC comparten un tramo de retorno
.subckt PLACA reloj params: lmasa=1n
* Salida del reloj: resistencia de salida del pin y carga de la pista y la entrada.
Rpin reloj a 25
Cpista a gl 50p
* El retorno del reloj pasa por el tramo compartido con la masa del ADC (nudo gl).
Lmasa gl g2 {lmasa}
Rmasa g2 0 1m
.ends PLACA
Vreloj reloj 0 pulse(0 5 0 3n 3n 59.5n 125n)
Xplano reloj PLACA lmasa=0.5n
Xranura reloj PLACA lmasa=10n
.control
tran 10p 500n 250n 10p
meas tran pp_plano pp v(xplano.gl)
meas tran pp_ranura pp v(xranura.gl)
print pp_plano  $ => 63,3 mV ±2 %
print pp_ranura  $ => 940 mV ±2 %
.endc
.end
```

Con el plano entero, la masa del ADC salta 63 mV pico a pico en cada flanco del reloj; con la ranura, casi un voltio. Son picos de nanosegundos: el ADC del ATmega no los ve enteros, porque su condensador de muestreo se carga a través de la impedancia de la fuente y de su interruptor interno, que los filtran en parte. Pero la lectura acaba dependiendo de si la muestra coincide o no con un flanco, y cada LSB de un ADC de 10 bits con 5 V de referencia son 4,9 mV:

```python
lsb = 5.0 / 1024
print(round(lsb * 1000, 2), "mV")  # => 4.88 mV
print(round(0.0633 / lsb), round(0.940 / lsb), "LSB")  # => 13 193 LSB
```

Las reglas que salen de aquí:

- **Nada de pistas en la cara del plano** que corten la franja de retorno de una señal rápida. En una placa de dos capas, si una pista tiene que cruzar por abajo, que sea un tramo corto y perpendicular, lejos de las señales rápidas, y con el plano unido a ambos lados por vías.
- **Filas de vías** (por ejemplo, las de un conector de muchos pines) con los antipads separados entre sí, para que quede cobre entre ellos.
- Si una señal rápida tiene que cruzar un hueco del plano inevitable, se pone un **condensador de paso** (*stitching capacitor*) junto al cruce, que une los dos lados del hueco en alta frecuencia (es la misma idea del cambio de capa del capítulo 8).

## El mito de las masas separadas

Una receta muy repetida dice: «separa la masa analógica de la digital y únelas en un solo punto». Viene de una época de placas de una cara y de circuitos de audio, y tiene un fondo razonable: que las corrientes de la parte digital no pasen por la masa de la parte analógica. Pero aplicada como un corte en el plano, suele producir justo lo contrario.

El problema es que las señales cruzan la frontera: el ADC recibe su reloj y su bus del microcontrolador, el sensor manda su señal al ADC. Cada pista que cruza el corte tiene su vuelta interrumpida bajo ella, y la vuelta rodea el corte hasta el punto de unión, quizá a varios centímetros: una ranura como la de la sección anterior, hecha a propósito. El lazo de cada señal que cruza se agranda y radia, y la corriente de vuelta de las señales digitales pasa por el punto de unión, justo donde se quería tener una masa tranquila.

Lo que funciona en casi todas las placas es lo que recomiendan los propios fabricantes de conversores (Analog Devices, en su tutorial MT-031 sobre la masa de los conversores y en su revista *Analog Dialogue*, o Texas Instruments en sus notas de aplicación): **un solo plano de masa continuo**, con las patillas AGND y DGND del conversor unidos a él junto al chip, y la separación hecha **por colocación**: la parte analógica en una zona del plano, la digital en otra, y las pistas de cada parte sobre su zona. La corriente de vuelta de cada señal va bajo su pista, así que las corrientes digitales se quedan en la zona digital sin necesidad de ningún corte. Es la idea que el capítulo 20 desarrolla con la báscula de *Electrónica analógica*.

### Cuándo sí un punto único

La masa en estrella, con cada circuito unido a un punto común por su propio conductor, sigue teniendo sentido cuando las frecuencias son bajas y las corrientes grandes, porque entonces manda la resistencia y no la inductancia:

- En **potencia**: el lazo caliente de un convertidor tiene su masa propia, corta, y se une al resto en un punto; las medidas se toman con conexión Kelvin (capítulo 7 y capítulo 26 de *Electrónica de potencia*).
- En **audio y medidas de precisión** a baja frecuencia, donde una caída de microvoltios en la masa compartida es un zumbido o un error.
- Entre **placas o equipos** unidos por cables, donde cada unión de masa forma un lazo con los cables (capítulo 17).

Lo que no tiene sentido es cortar el plano bajo una placa con microcontrolador y señales digitales para conseguirlo.

## Cables y conectores: el retorno también viaja

Todo lo anterior vale fuera de la placa. Una señal que sale por un conector necesita su vuelta **cerca** en el propio conector y en el cable: si diez señales comparten un único pin de masa al otro extremo del conector, cada una forma un lazo con ese pin, y los lazos se solapan (todas ven la caída de las demás en el pin compartido). Por eso los cables planos de los buses rápidos alternan señal y masa, los pares trenzados llevan cada señal con su vuelta, y los conectores de alta velocidad tienen tantos pines de masa como de señal, o más. En el lado de la placa, cada pin de masa del conector se une al plano con su propia vía, junto al pin.

## En la mesa

Necesitas una placa con ATmega328P (la de un Arduino Uno o un Nano sirve, o la del proyecto del capítulo 16), alimentada por USB, el osciloscopio de dos canales con las sondas ×10 y su muelle de masa, una resistencia de 100 Ω, un trozo de placa perforada y cable rígido de 0,5 mm.

1. Programa el pin PB5 para que conmute lo más deprisa posible (un bucle que invierte el pin). Mide con el muelle de masa en la patilla GND de la placa el tiempo de subida del flanco en PB5, del 10 al 90 %. Apúntalo: el resto de las cuentas dependen de él, y la hoja de datos del ATmega328P no lo da.
2. **Lazo grande**: en la placa perforada, lleva PB5 a la resistencia de 100 Ω por un cable que dé la vuelta a un cuadrado de 10 cm de lado, y devuelve la corriente a la masa de la placa del Arduino por el otro lado del cuadrado. Mide con el canal 1 la tensión entre el extremo de masa de la resistencia y la masa de la placa del Arduino (punta en un extremo, muelle en el otro): es la caída en el cable de vuelta.
3. **Lazo pequeño**: repite con los dos cables trenzados, ida y vuelta juntas, con la misma longitud.

Lo esperado: la corriente en la resistencia sube de 0 a unos 50 mA (5 V entre 100 Ω, menos la caída del pin), y el cable de vuelta, que es la mitad de un lazo de unos 400 nH, cae `L·di/dt` en cada flanco. Con tu tiempo de subida medido, por ejemplo 5 ns:

```python
def pico(l, di, t_subida):
    return l * di / t_subida

print(round(pico(417e-9 / 2, 0.05, 5e-9), 1), "V")  # => 2.1 V
```

| Medida | Lo esperado | Margen razonable |
|---|---|---|
| Caída en la vuelta del lazo de 10 cm, con flancos de 5 ns | picos del orden de 2 V | de 1 a 4 V (la mitad del lazo es una aproximación; recalcula con tu flanco) |
| Lo mismo con el par trenzado | diez veces menos o más | depende del trenzado |

El número exacto importa poco: la comparación sí. Un osciloscopio de 50 o 100 MHz no verá entero un pico de 5 ns, y medirá menos. Si al mover la sonda los picos cambian mucho, revisa que usas el muelle: la pinza de masa larga de la sonda es otro lazo de 15 cm (capítulo 26 de *Electrónica de potencia*).

## Avería

Una placa de dos capas lleva un ATmega328P que lee una célula de carga con un amplificador y el ADC interno, y manda los datos por SPI a una memoria. El diseñador separó «masa analógica» y «masa digital» con un corte en la cara de abajo, unidas en un punto junto al regulador. Las lecturas del ADC saltan ±8 cuentas mientras hay tráfico por SPI y se quedan quietas (±1) cuando el bus está parado. Mides con el muelle de masa:

- Entre la patilla GND del ATmega y la masa del amplificador: picos de unos 80 mV sincronizados con el reloj SCK.
- La pista de SCK va por la cara de arriba del microcontrolador a la memoria y cruza el corte del plano a 3 cm del punto de unión.
- Si pegas una tira de cinta de cobre sobre el corte, justo debajo de la pista de SCK, y la sueldas a los dos lados, los saltos bajan a ±2 cuentas.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El corte del plano es una ranura bajo la pista de SCK. La vuelta de cada flanco del reloj, que querría ir bajo la pista, tiene que rodear el corte hasta el punto de unión, 3 cm más allá, y volver: un lazo de varios centímetros que pasa por la zona analógica y cuya inductancia, multiplicada por el `di/dt` de cada flanco, aparece entre la masa del ATmega y la del amplificador. Es el caso «ranura» de la simulación, con decenas de milivoltios en lugar de los casi mil de aquella porque aquí la carga y los flancos son otros. Con 4,9 mV por cuenta, 80 mV de pico serían 16 cuentas si el ADC los viera enteros:

```python
print(round(0.080 / (5.0 / 1024), 1), "cuentas de pico")  # => 16.4 cuentas de pico
```

Filtrados por el muestreo, y según coincida o no la muestra con un flanco, dejan los ±8 que ves. La cinta de cobre lo confirma: al cerrar la ranura bajo SCK, la vuelta vuelve a ir bajo la pista y el lazo desaparece. El arreglo definitivo es quitar el corte: un plano de masa único y continuo, con la parte analógica (amplificador, célula, entrada del ADC) agrupada en una zona y lejos del recorrido de SCK, MOSI y MISO, cuyas vueltas irán bajo sus pistas, por la zona digital. Si además se quiere afinar, el ADC del ATmega tiene un modo de reducción de ruido que para la CPU durante la conversión (lo cita su hoja de datos entre las técnicas de cancelación de ruido), y no se lanzan transferencias SPI mientras se convierte.
</details>

## Resumen

- Toda corriente vuelve a su fuente. La masa es el conductor de vuelta y no vale 0 V en todas partes: cae `R·I` y `L·di/dt`.
- En continua, la vuelta va por el camino de menor resistencia; por encima de unas decenas de kilohercios, por el de menor inductancia, que es **justo bajo la pista**. Los flancos digitales siempre están en ese régimen.
- La densidad de la vuelta bajo una pista a altura `h` es una campana de ancho `h`: el 80 % va a menos de 3h. En la placa de dos capas, ±4,6 mm; en la de cuatro, ±0,6 mm.
- La inductancia del lazo crece con su área: 0,74 nH/mm para una pista de 0,3 mm sobre el plano de la placa de dos capas, 0,33 nH/mm en la de cuatro y unos 2 nH/mm con la vuelta por otra pista a 1 cm. Un cuadrado de hilo de 10 cm tiene unos 400 nH.
- Una ranura bajo una pista obliga a la vuelta a rodearla: más lazo, más radiación y más rebote de masa para lo que esté en el rodeo.
- No se corta el plano para separar masa analógica y digital: un plano continuo y la separación por colocación. La masa en estrella sirve en potencia, audio y entre equipos.
- En conectores y cables, cada señal rápida lleva su vuelta cerca.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si la corriente de vuelta de una señal rápida va bajo la pista, ¿por qué sigue siendo mala idea que dos pistas de reloj vayan paralelas a 2 mm en una placa de dos capas?</summary>

Porque sus franjas de retorno se solapan. Con el plano a 1,53 mm, la vuelta de cada pista se reparte en una campana de varios milímetros, y a 2 mm del eje de una pista sigue habiendo una densidad apreciable de su corriente:

```python
def densidad_relativa(x, h):
    return 1 / (1 + (x / h) ** 2)

print(round(densidad_relativa(2.0, 1.53), 2), round(densidad_relativa(2.0, 0.20), 3))  # => 0.37 0.01
```

En la placa de dos capas, bajo la pista vecina pasa el 37 % de la densidad de pico de la vuelta de la primera; en la de cuatro capas, el 1 %. Los lazos se solapan, comparten campo magnético y cada flanco de una pista induce tensión en la otra: diafonía (capítulo 14). Se arregla separándolas (la regla de 3W de ese capítulo), poniendo una pista de masa unida al plano entre ellas o acercando el plano, es decir, con cuatro capas.
</details>

<details class="ej" markdown="1">
<summary>2. Una placa de dos capas lleva el plano de masa abajo, pero hay que pasar una pista de 20 mm por la cara de abajo que cruza bajo el bus SPI. ¿Cómo la colocarías?</summary>

Cualquier pista en la cara del plano es una ranura de su longitud más los márgenes de aislamiento. Las tres decisiones que la hacen inofensiva:

1. **Perpendicular** a las pistas rápidas que cruza, y lo más corta posible: así corta la franja de retorno de cada una por el camino más corto. Una pista paralela a un bus por debajo cortaría las vueltas de todas sus líneas a lo largo.
2. **Lejos de las señales más rápidas** (SCK) y de la zona analógica, y sin pasar bajo el desacoplo de un chip.
3. Con **vías de masa** a ambos lados de la pista, cerca de los cruces, para que el plano no quede como una península unida por un solo lado.

Si la pista de abajo lleva una señal lenta (un LED, un pulsador), basta con eso. Si fueran muchas pistas, mejor reconsiderar la colocación o pasar a cuatro capas.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone, para una placa con un ATmega y un sensor analógico, «separar AGND y DGND con un corte y unirlas con una resistencia de 0 Ω bajo el ADC». ¿Qué le responderías?</summary>

Que la unión bajo el ADC es lo correcto que tiene la receta, y el corte, lo que sobra. Unir las dos zonas en un punto junto al conversor evita que las corrientes digitales recorran la masa analógica, pero el corte obliga a la vuelta de cualquier señal que cruce la frontera fuera de ese punto a rodearlo, y en una placa con un ATmega cruzan muchas: el bus, los pines de control, a veces la propia entrada analógica. Además, el ADC del ATmega está dentro del microcontrolador, que es a la vez la parte más digital de la placa: no hay un sitio limpio donde partir.

Lo que funciona: un plano continuo, la parte analógica (sensor, amplificador, filtro y la patilla del ADC) agrupada en una zona, las pistas digitales sin pasar por ella, AVCC filtrado como pide la hoja de datos del ATmega328P (una bobina y un condensador desde VCC) y el desacoplo pegado a cada patilla. Si se quiere comprobar quién tiene razón, una simulación como la de este capítulo o una prueba con cinta de cobre sobre el corte lo deja claro. El capítulo 20 trata esta placa con detalle.
</details>
