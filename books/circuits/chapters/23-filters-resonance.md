# Filtros pasivos y resonancia

Un ecualizador sube los graves sin tocar los agudos; un altavoz de dos vías reparte la señal entre un altavoz grande y uno pequeño; una radio escoge una emisora entre todas las que llegan a la antena. Todo eso son **filtros**: circuitos que tratan distinto cada frecuencia. En el capítulo 22 viste el primero sin buscarlo: un divisor RC que deja pasar los graves y atenúa los agudos.

En este capítulo vas a describir un filtro con su **respuesta en frecuencia**, en **decibelios** y con un **diagrama de Bode**; a diseñar filtros RC paso bajo, paso alto y paso banda sin caer en el efecto de carga; y a entender la **resonancia** y su factor Q. Todo, comprobado con Python y con barridos `.ac` de ngspice; en la mesa medirás un paso bajo de audio con la tarjeta de sonido, como ensayo del capítulo 28.

## La respuesta en frecuencia

Un circuito lineal convierte una senoide de entrada en otra senoide de la misma frecuencia, con otra amplitud y otra fase (capítulo 21). El cociente entre los fasores de salida y de entrada es la **función de transferencia** H(f) = Vsal/Vent, un número complejo que depende de la frecuencia: su módulo |H| es la **ganancia** (cuánto se multiplica la amplitud) y su ángulo, el **desfase**.

|H| y su fase frente a la frecuencia son la **respuesta en frecuencia**, la huella dactilar de un filtro. Como cualquier señal es una suma de senoides (*Señales y control* lo cuenta con Fourier), H(f) dice qué hará el filtro con cualquier señal: los graves de una canción salen multiplicados por |H| a 100 Hz; los agudos, por |H| a 10 kHz.

## Decibelios

Las ganancias de un filtro abarcan órdenes de magnitud (0,99 a 100 Hz, 0,0001 a 1 MHz), y en escala lineal todo lo que no es «casi 1» se aplasta contra el cero. La solución, como en el oído, que percibe proporciones, es una escala **logarítmica**: el **decibelio** (dB).

El decibelio se define para un cociente de **potencias**: 10·log₁₀(P₂/P₁). Como la potencia en una resistencia es proporcional al cuadrado de la tensión (capítulo 4), para tensiones queda:

ganancia en dB = 20·log₁₀(|V₂|/|V₁|)

```python
import math, cmath

def db(x):
    return 20 * math.log10(abs(x))

print([round(db(x), 2) for x in (10, 2, 1, 1 / math.sqrt(2), 0.5, 0.1, 0.01)])  # => [20.0, 6.02, 0.0, -3.01, -6.02, -20.0, -40.0]
```

Cifras para memorizar: ×10 en tensión son +20 dB; ×2, unos +6 dB; la mitad, −6 dB; una décima, −20 dB. Y la más importante en filtros: **−3 dB** es 1/√2 ≈ 0,707 en tensión, es decir, **la mitad de potencia**. Los decibelios de cada etapa se suman: dos filtros en cadena que atenúan −20 dB cada uno dan −40 dB, si el segundo no carga al primero (lo veremos más abajo).

## Escala logarítmica y diagrama de Bode

Las frecuencias también van en escala logarítmica: cada **década** (×10) ocupa el mismo ancho, como en el oído, donde una **octava** (×2) suena igual en todo el teclado. Un **diagrama de Bode** son dos gráficas con ese eje: arriba, la ganancia en dB; abajo, la fase. En él, los filtros sencillos son casi líneas rectas, las **asíntotas**, que se dibujan a mano.

## El filtro paso bajo RC

El divisor del capítulo 22, una resistencia R en serie y un condensador C a masa, tiene esta función de transferencia:

H(f) = Z_C/(R + Z_C) = 1/(1 + jωRC)

![Esquema del filtro paso bajo RC: del terminal ent, la resistencia R de 1 kΩ llega al terminal sal; del mismo nodo, el condensador C de 100 nF baja a la línea de 0.](figures/23-rc-lowpass-filter.svg "El filtro paso bajo RC: R de 1 kΩ en serie y C de 100 nF a masa")

A frecuencias bajas, ωRC ≪ 1 y H ≈ 1: la salida copia la entrada (0 dB). A frecuencias altas, H ≈ 1/(jωRC): la ganancia cae como 1/f, **−20 dB por década** (unos −6 dB por octava), y la fase tiende a −90°. La frontera está en ωRC = 1, la **frecuencia de corte**:

f_c = 1/(2πRC)

En f_c, H = 1/(1 + j): módulo 1/√2 (−3 dB) y fase −45°. Con 1 kΩ y 100 nF, f_c ≈ 1.592 Hz.

```python
def paso_bajo(f, R=1e3, C=100e-9):
    return 1 / (1 + 1j * 2 * math.pi * f * R * C)

fc = 1 / (2 * math.pi * 1e3 * 100e-9)
print(round(fc, 1))  # => 1591.5
print([round(db(paso_bajo(f)), 2) for f in (fc / 10, fc, 10 * fc, 100 * fc)])  # => [-0.04, -3.01, -20.04, -40.0]
```

Las asíntotas del Bode son dos rectas: 0 dB hasta f_c y una caída de −20 dB/década desde ahí. La curva real se separa de ellas como mucho 3 dB, justo en el codo. La fase va de 0° a −90°, pasando por −45° en f_c.

Mueve R y C en el visor: la frecuencia de corte se desplaza con ellas, y la curva se mueve sin cambiar de forma.

<div class="visor" data-visor="bode-rc"></div>

ngspice hace el barrido entero. En los capítulos 21 y 22 usaste `ac lin 1` para un solo punto; aquí `ac dec 100 10 1meg` pide 100 puntos por década entre 10 Hz y 1 MHz. `vdb()` es la ganancia en dB, `meas ac … when` busca la frecuencia en la que se cumple una condición y `meas ac … find … at=` lee un valor a una frecuencia:

```spice
Paso bajo RC
V1 ent 0 dc 0 ac 1
R1 ent sal 1k
C1 sal 0 100n
.control
ac dec 100 10 1meg
meas ac fc when vdb(sal)=-3.0103
meas ac fase find vp(sal) at=1591.5
meas ac g10 find vdb(sal) at=15915
meas ac g100 find vdb(sal) at=159155
let grados = fase*180/pi
print fc  $ => 1591,5 Hz
print grados  $ => -45
print g10  $ => -20,04
print g100  $ => -40
.endc
.end
```

## El filtro paso alto RC

Si cambias de sitio la resistencia y el condensador, el condensador queda en serie y la resistencia a masa:

H(f) = R/(R + Z_C) = jωRC/(1 + jωRC)

Ahora es al revés: en continua y a frecuencias bajas el condensador bloquea y la salida es casi nula (sube +20 dB por década); a frecuencias altas el condensador es casi un cable y H ≈ 1. La frecuencia de corte es la misma fórmula, 1/(2πRC), con +45° de fase en ella.

```python
def paso_alto(f, R=1e3, C=100e-9):
    x = 1j * 2 * math.pi * f * R * C
    return x / (1 + x)

print(round(db(paso_alto(fc)), 2), round(math.degrees(cmath.phase(paso_alto(fc))), 1))  # => -3.01 45.0
print(round(db(paso_alto(fc / 10)), 2))  # => -20.04
```

Lo conoces sin saberlo: es el **condensador de acoplo** de la entrada de la tarjeta de sonido (capítulo 20) o de un amplificador. Bloquea la continua (por eso la tarjeta no ve un nivel fijo) y deja pasar el audio, siempre que su frecuencia de corte quede por debajo de los 20 Hz que oímos.

## Paso banda con dos etapas, y el efecto de carga

Para quedarte con una banda (por ejemplo, la voz, de unos cientos de hercios a unos pocos kilohercios), la idea obvia es poner en cadena un paso bajo y un paso alto. Si cada uno hace lo suyo, la ganancia total es el producto, y en dB, la suma. Pero eso solo es verdad si **la segunda etapa no carga a la primera**: es el efecto de carga del capítulo 8, ahora con impedancias.

Mira dos versiones con las mismas frecuencias de corte (15,9 kHz el paso bajo y 159 Hz el paso alto). En la primera, las dos etapas tienen impedancias parecidas: paso bajo de 1 kΩ y 10 nF, paso alto de 1 µF y 1 kΩ. En la segunda, el paso alto tiene diez veces más impedancia (100 nF y 10 kΩ):

![Esquema del paso banda de dos etapas: del terminal ent, R1 de 1 kΩ llega al nodo a, del que baja C1 de 10 nF a la línea de 0 (el paso bajo). De a, el condensador C2 en serie llega a la salida sal, de la que baja R2 a la línea de 0 (el paso alto).](figures/23-bandpass.svg "Paso bajo (R1 y C1) seguido de paso alto (C2 y R2)")

```spice
Paso banda: efecto de carga
V1 ent 0 dc 0 ac 1
R1 ent a 1k
C1 a 0 10n
C2 a sal 1u
R2 sal 0 1k
R3 ent b 1k
C3 b 0 10n
C4 b sal2 100n
R4 sal2 0 10k
.control
ac dec 200 10 1meg
meas ac igual find vdb(sal) at=1591.5
meas ac x10 find vdb(sal2) at=1591.5
print igual  $ => -6,06
print x10  $ => -0,91
.endc
.end
```

El producto de las dos etapas por separado daría −0,09 dB en el centro de la banda:

```python
def banda_ideal(f):
    return paso_bajo(f, 1e3, 10e-9) * paso_alto(f, 1e3, 1e-6)

print(round(db(banda_ideal(1591.5)), 2))  # => -0.09
```

Con impedancias iguales, el circuito real pierde 6 dB porque el paso alto, en el centro de la banda casi una resistencia de 1 kΩ, forma un divisor con la de 1 kΩ del paso bajo. Con diez veces más impedancia, la pérdida baja a 0,9 dB. La regla práctica de siempre: **la impedancia de entrada de cada etapa, al menos diez veces la de salida de la anterior**. Si no puede ser, se pone entre las dos un amplificador separador (un *buffer*), con un amplificador operacional; es de *Electrónica analógica*.

## Filtros RL

Con una bobina se hacen los mismos filtros con los papeles cambiados, porque la bobina deja pasar las bajas: bobina en serie y resistencia a masa es un **paso bajo** con f_c = R/(2πL), la τ = L/R del capítulo 16 vista en frecuencia. Con resistencias de kilohmios harían falta bobinas enormes, así que los RL aparecen con cargas de pocos ohmios, como el altavoz del *crossover* de más abajo.

## Resonancia en un RLC serie

Pon en serie una resistencia, una bobina y un condensador. La impedancia total es

Z = R + jωL + 1/(jωC) = R + j(ωL − 1/(ωC))

La reactancia de la bobina sube con la frecuencia y la del condensador baja, y tienen signos opuestos. Hay una frecuencia en la que son iguales y **se anulan**: la **frecuencia de resonancia**,

f₀ = 1/(2π√(LC))

Ahí la impedancia es solo R y la corriente es máxima y en fase con la tensión. Es la oscilación del capítulo 16: la energía va y viene entre la bobina y el condensador, y la fuente solo repone lo que se pierde en R; a otra frecuencia «empuja a destiempo», como a un columpio a contrapié. Con L = 10 mH y C = 100 nF, f₀ ≈ 5.033 Hz, y la tensión del condensador es la corriente V/R por su reactancia, que puede ser mucho mayor que R:

```python
L, C = 10e-3, 100e-9
f0 = 1 / (2 * math.pi * math.sqrt(L * C))
print(round(f0, 1))  # => 5032.9
R = 10
I = 1 / R                                   # 1 V de pico; en resonancia Z = R
vc = abs(I / (1j * 2 * math.pi * f0 * C))
print(round(vc, 2))  # => 31.62
```

¡31,6 V en el condensador con 1 V de entrada! No se crea energía: es la que oscila entre L y C, acumulada ciclo a ciclo; la tensión de la bobina es igual y opuesta, y las dos suman cero. En un circuito resonante, los componentes pueden ver tensiones muy superiores a la de alimentación (ejercicio 3).

## Factor Q y ancho de banda

Ese factor de 31,6 tiene nombre: es el **factor de calidad Q** del circuito,

Q = (1/R)·√(L/C) = X_L(f₀)/R

Q compara la energía almacenada con la que se pierde por ciclo (con un factor 2π). Q alto, resonancia estrecha y alta; Q bajo, ancha y roma. El **ancho de banda** entre los dos puntos de −3 dB de la corriente es

BW = f₀/Q

Con R = 10 Ω, Q ≈ 31,6 y BW ≈ 159 Hz. La simulación mide la resonancia (donde la fase de la corriente cruza el cero), los puntos de −3 dB y la tensión del condensador; como `meas` no trabaja con diferencias de tensión, la netlist lleva dos copias del circuito, una con la resistencia abajo (su tensión es proporcional a la corriente) y otra con el condensador abajo. Con R = 100 Ω, Q baja a 3,16 y el ancho de banda sube a 1.592 Hz.

![Esquema del RLC serie: del terminal ent, la bobina L1 de 10 mH llega al nodo a; de a, el condensador C1 de 100 nF llega al nodo b; de b, R1 de 10 Ω baja a la línea de 0.](figures/23-series-rlc.svg "El RLC serie de la resonancia: L1 de 10 mH, C1 de 100 nF y R1 de 10 Ω")

```spice
Resonancia RLC serie
V1 ent 0 dc 0 ac 1
L1 ent a 10m
C1 a b 100n
R1 b 0 10
L2 ent c 10m
R2 c d 10
C2 d 0 100n
.control
ac dec 2000 1k 20k
meas ac f0 when vp(b)=0
meas ac f1 when vdb(b)=-3.0103 rise=1
meas ac f2 when vdb(b)=-3.0103 fall=1
let bw = f2 - f1
meas ac vc0 max vm(d)
print f0  $ => 5033 Hz
print bw  $ => 159,2 Hz ±2 %
print vc0  $ => 31,6
.endc
.end
```

```python
print(round(math.sqrt(L / C) / 100, 2), round(f0 / (math.sqrt(L / C) / 100), 1))  # => 3.16 1591.5
```

Para qué sirve:

- **Sintonizar una radio.** Una radio antigua de onda media tiene una bobina y un condensador variable: al girar el dial cambias C, y con ello f₀. La antena recibe todas las emisoras a la vez, y el circuito resonante solo deja crecer la que coincide con f₀. Cuanto mayor es Q, mejor separa emisoras cercanas.
- **Ecualizadores.** Cada banda es un filtro centrado en una frecuencia, con un Q que decide su anchura.
- **La Wi-Fi.** La antena también es un resonador, sin bobina ni condensador separados: un conductor de la longitud justa en el que las ondas van y vienen. Una de cuarto de onda para 2,4 GHz mide c/(4f) ≈ 31 mm (algo menos en la práctica, por los materiales que la rodean).

```python
print(round(299_792_458 / (4 * 2.4e9) * 1000, 1))  # => 31.2
```

## Resonancia en paralelo

Con la bobina y el condensador en paralelo pasa lo contrario: en f₀ sus corrientes son iguales y opuestas y se anulan, y el conjunto parece una impedancia **muy alta**. Alimentado a través de una resistencia, la tensión en el paralelo es máxima en f₀: es el «circuito tanque» de la sintonía. Lo que limita su impedancia es la resistencia r del hilo de la bobina: aproximadamente L/(r·C), unos 10 kΩ con 10 mH, 100 nF y 10 Ω de hilo:

```spice
Resonancia en paralelo
V1 ent 0 dc 0 ac 1
R1 ent t 10k
L1 t x 10m
RL x 0 10
C1 t 0 100n
.control
ac dec 2000 1k 20k
meas ac vmax max vm(t)
meas ac fmax when vp(t)=0
print vmax  $ => 0,5 ±2 %
print fmax  $ => 5030 Hz
.endc
.end
```

En resonancia, el tanque es casi una resistencia de 10 kΩ y divide por la mitad con los 10 kΩ de entrada.

## Un ejemplo real: el crossover de un altavoz

Un altavoz de dos vías tiene uno grande para los graves (*woofer*) y uno pequeño para los agudos (*tweeter*), al que los graves pueden romper. El **crossover** más sencillo es una bobina en serie con el woofer (paso bajo RL) y un condensador en serie con el tweeter (paso alto RC), con el propio altavoz haciendo de resistencia.

Para un corte en 3 kHz con altavoces de 8 Ω (suponiéndolos resistencias, que no lo son: el capítulo 22 contó que su impedancia cambia con la frecuencia):

```python
Rh, fx = 8, 3000
Lx = Rh / (2 * math.pi * fx)
Cx = 1 / (2 * math.pi * fx * Rh)
print(f"{Lx * 1e3:.3f} mH {Cx * 1e6:.2f} µF")  # => 0.424 mH 6.63 µF
```

```spice
Crossover de primer orden
V1 ent 0 dc 0 ac 1
L1 ent w 0.4244m
Rw w 0 8
C1 ent t 6.631u
Rt t 0 8
.control
ac dec 200 20 20k
meas ac gw find vdb(w) at=3k
meas ac gtw find vdb(t) at=3k
meas ac gw20k find vdb(w) at=20k
print gw  $ => -3,01
print gtw  $ => -3,01
print gw20k  $ => -16,7 ±0,2
.endc
.end
```

En 3 kHz, cada altavoz recibe −3 dB, la mitad de la potencia, y entre los dos suman la potencia entera. A 20 kHz, el woofer recibe −16,7 dB. Los crossovers comerciales suelen ser de orden mayor (−12 o −24 dB por octava) y compensan la impedancia real de cada altavoz; el principio es este.

## En la mesa: un paso bajo de audio

Vas a medir el paso bajo de 1 kΩ y 100 nF (f_c ≈ 1.592 Hz) con la tarjeta de sonido, como ensayo del capítulo 28. Material: resistencia de 1 kΩ (±1 % o ±5 %), condensador **de película** de 100 nF (±5 % o ±10 %), un cable con clavija partido y los tonos WAV del capítulo 20 a 200 Hz, 1 kHz, 1,6 kHz, 5 kHz y 10 kHz.

Usa la entrada de línea **estéreo**: el canal izquierdo graba la entrada del filtro y el derecho, la salida, y el cociente no depende del volumen ni de la ganancia de la tarjeta (compruébalo antes grabando la misma señal en los dos canales). Respeta los límites del capítulo 20: volumen bajo, del orden de 0,5 V.

La entrada de la tarjeta carga la salida del filtro. Si es de unos 10 kΩ (típico en una entrada de línea; mira la de la tuya), la ganancia en graves baja a 10/11 (−0,83 dB) y el corte sube a 1/(2π·(1 kΩ ∥ 10 kΩ)·C) ≈ 1.751 Hz:

```python
def con_carga(f, R=1e3, C=100e-9, Rin=10e3):
    zc = 1 / (1j * 2 * math.pi * f * C)
    abajo = zc * Rin / (zc + Rin)
    return abajo / (R + abajo)

tonos = (200, 1000, 1600, 5000, 10000)
print([round(db(paso_bajo(f)), 1) for f in tonos])  # => [-0.1, -1.4, -3.0, -10.4, -16.1]
print([round(db(con_carga(f)), 1) for f in tonos])  # => [-0.9, -2.1, -3.5, -10.4, -16.1]
print(round(1 / (2 * math.pi * (1e3 * 10e3 / 11e3) * 100e-9)))  # => 1751
```

(El corte de un filtro cargado se define 3 dB por debajo de su ganancia en graves, en −3,84 dB.)

Para cada tono, graba unos segundos, calcula el valor eficaz de cada canal con el programa del capítulo 20 y su cociente en dB. Lo que deberías medir: la tabla «con carga» de arriba. El margen razonable sale de las tolerancias: con la resistencia al ±5 % y el condensador al ±10 %, el corte (ya cargado) puede estar entre unos 1.520 y 2.040 Hz, y a 1,6 kHz la ganancia, entre −2,9 y −4,1 dB.

```python
def corte(R, C, Rin=10e3):
    return 1 / (2 * math.pi * (R * Rin / (R + Rin)) * C)

print(round(corte(1050, 110e-9)), round(corte(950, 90e-9)))  # => 1523 2038
g = [db(con_carga(1600, r, c)) for r in (950, 1050) for c in (90e-9, 110e-9)]
print(round(max(g), 1), round(min(g), 1))  # => -2.9 -4.1
```

Si tu tarjeta solo graba en mono, mide la entrada y la salida por separado sin tocar el volumen; y si tienes osciloscopio, mide las dos amplitudes directamente. El multímetro no sirve aquí: por encima de unos cientos de hercios o 1 kHz deja de medir bien la alterna (capítulo 19).

## Avería: el corte no está donde debe

Montas el paso bajo con una resistencia de 1 kΩ (marrón, negro, rojo, oro) y un condensador cerámico marcado «104» que sacaste de un surtido. Mides con el método estéreo y la caída de −3,84 dB (la del filtro cargado) aparece hacia **1,3 kHz** en lugar de 1,75 kHz. A 200 Hz la ganancia es la esperada, unos −0,9 dB. La resistencia mide 0,99 kΩ con el multímetro. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Diagnóstico y solución</summary>

En graves la ganancia es la esperada, así que la resistencia y la carga de la tarjeta están bien. Lo que mueve el corte sin cambiar los graves es el condensador. Despeja la capacidad que daría 1,3 kHz:

```python
Rp = 990 * 10e3 / (990 + 10e3)          # resistencia vista por el condensador
c_real = 1 / (2 * math.pi * Rp * 1300)
print(f"{c_real * 1e9:.0f} nF")  # => 136 nF
```

Unos 136 nF en lugar de 100 nF: un 36 % más. Ninguna tolerancia de ±10 % lo explica, pero sí la de un **cerámico de clase 2** barato (dieléctricos como Y5V o Z5U), que puede llevar una tolerancia de −20 %/+80 % (letra Z del código de tolerancias de IEC 60062) y cuya capacidad, además, cambia mucho con la temperatura y la tensión continua (capítulo 13). Si tu multímetro mide capacidad, compruébalo: debería dar del orden de 130–140 nF.

Solución: en filtros, condensadores **de película** o cerámicos **C0G/NP0**, estables y de ±5 % o mejores; los de clase 2 son para desacoplo. La lección: si la curva tiene la forma correcta pero desplazada en frecuencia, busca un valor equivocado (R o C); si cambia la ganancia en la banda de paso, busca cargas o divisores.
</details>

## Resumen

- La **respuesta en frecuencia** H(f) = Vsal/Vent da ganancia y desfase a cada frecuencia; describe qué hace un circuito lineal con cualquier señal.
- **Decibelios**: 20·log₁₀ del cociente de tensiones. ×10 = +20 dB, ×2 ≈ +6 dB, **−3 dB = mitad de potencia** (0,707 en tensión). En cadena, se suman.
- En un **diagrama de Bode** (frecuencia logarítmica), los filtros RC son casi rectas: 0 dB y una pendiente de ±20 dB/década a partir de f_c = 1/(2πRC), donde la fase vale ∓45°.
- Dos etapas en cadena solo multiplican sus ganancias si la segunda no carga a la primera: impedancia de entrada al menos diez veces la de salida de la anterior.
- En un RLC serie, las reactancias se anulan en **f₀ = 1/(2π√(LC))**: impedancia mínima, corriente máxima, y tensiones en L y C que pueden ser Q veces la de entrada. En paralelo, impedancia máxima.
- **Q = (1/R)√(L/C)**, ancho de banda BW = f₀/Q: Q alto, resonancia estrecha (sintonía selectiva).
- Para filtros, condensadores de película o C0G; los cerámicos de clase 2 desplazan el corte.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un paso bajo atenúa 46 dB a cierta frecuencia. ¿Por cuánto multiplica la tensión? ¿Y la potencia?</summary>

46 dB = 40 dB + 6 dB: ×1/100 por 40 dB y ×1/2 por 6 dB, así que la tensión queda multiplicada por unos 1/200 y la potencia, por el cuadrado, unos 1/40.000.

```python
print(round(10 ** (-46 / 20), 5), round(10 ** (-46 / 10), 7))  # => 0.00501 2.51e-05
```

Descomponer en 20 y 6 dB permite hacer la cuenta de cabeza.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña un paso alto que deje pasar la voz y quite el zumbido de 50 Hz con al menos 12 dB de atenuación a 50 Hz, usando valores E12 y un condensador de 100 nF. ¿Qué frecuencia de corte tiene?</summary>

Un RC de primer orden cae 20 dB/década, así que para −12 dB a 50 Hz el corte debe estar unas 4 veces por encima: |H| = x/√(1+x²) con x = f/f_c; −12 dB es |H| ≈ 0,25, que da x ≈ 0,26, f_c ≈ 194 Hz. Con 100 nF, R = 1/(2π·194·100 nF) ≈ 8,2 kΩ, que es un valor E12.

```python
fc2 = 1 / (2 * math.pi * 8200 * 100e-9)
print(round(fc2), round(db(paso_alto(50, 8200, 100e-9)), 1), round(db(paso_alto(300, 8200, 100e-9)), 1))  # => 194 -12.1 -1.5
```

−12,1 dB a 50 Hz y solo −1,5 dB a 300 Hz. Para más atenuación sin comerte la voz hace falta un filtro de orden mayor (*Electrónica analógica*).
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un circuito de sintonía con L = 10 mH y C = 100 nF tiene una bobina con 2 Ω de hilo y se alimenta con 5 V de pico a través de solo esa resistencia. El condensador elegido es de 50 V. ¿Es seguro?</summary>

En resonancia, la corriente solo está limitada por los 2 Ω, y Q = (1/2)·√(L/C) ≈ 158. La tensión en el condensador sería Q·5 V ≈ 790 V de pico en teoría:

```python
Q = math.sqrt(10e-3 / 100e-9) / 2
print(round(Q), round(Q * 5))  # => 158 791
```

No es seguro: el condensador de 50 V se perforaría (y 2,5 A de pico calentarían la bobina). Las pérdidas reales bajan algo el Q, pero el orden de magnitud manda: en un circuito resonante se mira la tensión en L y C, no solo la de alimentación.
</details>
