# Desacoplo y alimentación

«Pon un condensador de 100 nF en cada patilla de alimentación» es probablemente el consejo más repetido del diseño de placas, y casi todo el mundo lo sigue sin saber por qué 100 nF, por qué en cada patilla ni por qué tan cerca. El porqué es que un chip digital no consume una corriente continua: consume pulsos de corriente de nanosegundos en cada flanco de su reloj y de sus salidas, y la fuente que lo alimenta está demasiado lejos, en nanohenrios, para entregarlos a tiempo. Lo que no llega desde la fuente lo tiene que dar alguien cerca, y si nadie lo da, la tensión del chip se hunde.

Este capítulo convierte el consejo en un diseño. Verás la alimentación de una placa como una **red de distribución** (PDN, *power distribution network*) con una impedancia que depende de la frecuencia, calcularás la **impedancia objetivo** que tiene que cumplir, entenderás por qué un condensador real deja de serlo a partir de cierta frecuencia y por qué dos condensadores en paralelo pueden ser peores que uno, y simularás con ngspice la impedancia de varias combinaciones. Al final sabrás decidir cuántos condensadores, de qué valor y dónde. El capítulo 8 ya mostró que el montaje decide; aquí se completa la historia.

## Lo que pide un chip

La hoja de datos del ATmega328P da su corriente de alimentación en modo activo: 5,2 mA típicos y 9 mA como máximo a 8 MHz y 5 V (tabla 29-8, «ATmega328P DC characteristics»), y una curva que crece con la frecuencia. Es la **media**. Por dentro, cada flanco del reloj carga y descarga de golpe las capacidades de miles de puertas, y la corriente instantánea son picos muy por encima de esa media. A eso se suma lo que piden las **salidas** al conmutar: para cambiar la tensión de una pista y de la entrada que la recibe, la salida tiene que cargar su capacidad, `I = C·dV/dt`.

La hoja de datos del ATmega328P no da el tiempo de subida de sus salidas, así que la cuenta necesita una hipótesis explícita: cuatro salidas que conmutan a la vez, cada una con 30 pF de pista y entrada, con flancos de 5 ns:

```python
salidas, c_carga, dv, t_flanco = 4, 30e-12, 5.0, 5e-9
pico = salidas * c_carga * dv / t_flanco
print(round(pico * 1000), "mA")  # => 120 mA
```

120 mA durante unos nanosegundos, frente a unos pocos miliamperios de media. Esa es la corriente que tiene que salir de algún sitio sin que la tensión del chip se mueva demasiado.

## La impedancia objetivo

Mira la alimentación desde las patillas del chip. Todo lo que hay detrás (el regulador, las pistas, los planos, los condensadores) se puede resumir en una **impedancia** `Z(f)`: si el chip pide una corriente que cambia en `ΔI` a una frecuencia `f`, la tensión cambia en `ΔI·|Z(f)|`. Si se acepta una variación `ΔV` de la alimentación, la red tiene que cumplir

`|Z(f)| ≤ Z_objetivo = ΔV / ΔI`

en todas las frecuencias en que el chip pide corriente. Con un margen de ruido de 100 mV (el 2 % de 5 V, una elección prudente) y el pico de antes:

```python
z_objetivo = 0.100 / pico
print(round(z_objetivo, 2), "ohmios")  # => 0.83 ohmios
```

¿Hasta qué frecuencia? Un flanco de tiempo de subida `t_r` tiene casi toda su energía por debajo de `0,35/t_r` (capítulo 12): con 5 ns, unos 70 MHz. Así que la red de alimentación del ATmega, vista desde sus patillas, debería quedarse por debajo de unos 0,8 Ω desde continua hasta decenas de megahercios. Ningún componente solo lo consigue en todo ese intervalo:

- En **continua y baja frecuencia** (hasta unos kilohercios o decenas de kilohercios), el **regulador** mantiene la tensión: su lazo de control corrige las variaciones lentas (capítulo 19 de *Electrónica de potencia*).
- Por encima, el lazo del regulador ya no llega, y además está detrás de centímetros de pista. Entran los **condensadores**: los grandes (de 10 µF o más, cerca del regulador o de la entrada de la placa) para los cientos de kilohercios, y los pequeños, junto al chip, para los megahercios.
- Por encima de unas decenas de megahercios, ningún condensador de la placa llega, por la inductancia de su montaje (capítulo 8). Lo cubre la capacidad que el propio chip lleva dentro, entre sus redes de alimentación y masa.

Para un procesador moderno de 1,2 V que pide un escalón de 1 A con un 3 % de tolerancia (otra hipótesis redonda), el objetivo sería de 36 mΩ, veinte veces más exigente: por eso las placas de los ordenadores llevan decenas de condensadores bajo el procesador.

## El condensador real

Un condensador cerámico multicapa (MLCC) no es solo una capacidad. Tiene una pequeña resistencia en serie, la **ESR** (de las placas y los terminales), y una pequeña inductancia en serie, la **ESL** (de la corriente que entra por un terminal y sale por el otro). Su impedancia es la de un RLC en serie:

`Z(f) = ESR + j·(2πf·ESL − 1/(2πf·C))`

Por debajo de su **frecuencia de autorresonancia** (SRF), `1/(2π·√(ESL·C))`, se comporta como un condensador y su impedancia baja con la frecuencia; en la SRF, la parte capacitiva y la inductiva se cancelan y solo queda la ESR; por encima, es una **bobina** cuya impedancia sube con la frecuencia, y el valor de la capacidad ya no importa. Los valores de referencia del libro para los tres condensadores que se usan en el desacoplo (órdenes de magnitud típicos de MLCC): 100 nF X7R 0603 con 30 mΩ y 0,8 nH; 1 µF X7R 0603 con 10 mΩ y 0,8 nH; 10 µF X5R 0805 con 5 mΩ y 1 nH. Son del orden de lo que publican los fabricantes; Kyocera AVX, por ejemplo, da en su nota sobre parásitos de los MLCC 870 pH para un 0603 de 100 nF y 1,05 nH para un 0805.

```python
import math

def srf(c, l):
    return 1 / (2 * math.pi * math.sqrt(c * l))

def z_cond(f, c, esr, esl):
    w = 2 * math.pi * f
    return abs(complex(esr, w * esl - 1 / (w * c)))

for nombre, c, l in (("100 nF", 100e-9, 0.8e-9), ("1 µF", 1e-6, 0.8e-9), ("10 µF", 10e-6, 1e-9)):
    print(f"{nombre}: SRF {srf(c, l) / 1e6:.1f} MHz")
print(round(z_cond(50e6, 100e-9, 0.03, 0.8e-9), 3), round(z_cond(50e6, 10e-6, 0.005, 1e-9), 3))  # => 0.222 0.314
```

```text
100 nF: SRF 17.8 MHz
1 µF: SRF 5.6 MHz
10 µF: SRF 1.6 MHz
```

A 50 MHz, el condensador de 100 nF tiene 0,22 Ω y el de 10 µF, cien veces mayor, tiene **más** impedancia, 0,31 Ω: a esas frecuencias los dos son bobinas, y gana el de menos ESL, que suele ser el encapsulado más pequeño. Por eso no se pone «un condensador muy grande y ya está»: el grande es bueno a baja frecuencia y el pequeño, a alta.

![Gráfica en escala logarítmica del módulo de la impedancia frente a la frecuencia, de 10 kHz a 1 GHz y de 1 mΩ a 100 Ω, para tres condensadores cerámicos con los parásitos de referencia del libro. Cada curva baja en línea recta mientras se comporta como condensador, toca un mínimo igual a su ESR en su frecuencia de autorresonancia y sube por encima como una bobina. El de 10 µF (5 mΩ y 1 nH) tiene el mínimo a 1,6 MHz; el de 1 µF (10 mΩ y 0,8 nH), a 5,6 MHz; el de 100 nF (30 mΩ y 0,8 nH), a 17,8 MHz. Por encima de unos 20 MHz las tres curvas suben casi juntas, porque las fija su ESL. Una línea discontinua muestra el condensador ideal de 100 nF, que seguiría bajando.](figures/10-capacitor-impedance.svg "Impedancia de los tres condensadores de referencia: capacidad abajo, ESR en la autorresonancia y ESL arriba")

### La capacidad que se pierde

Hay un efecto de los cerámicos X7R y X5R que no sale en el modelo y que conviene tener presente: su capacidad **baja con la tensión continua** aplicada (y con la temperatura y el tiempo). Un condensador de 10 µF en 0805 puede quedarse en una fracción de su valor nominal a 5 V. Cuánto depende de cada referencia, y los fabricantes publican curvas para cada una (Murata en su herramienta SimSurfing, TDK y KEMET en las suyas). Para el desacoplo de alta frecuencia importa poco, porque ahí manda la ESL; para el condensador de entrada o de salida de un regulador, que se elige por su capacidad, hay que mirar la curva.

## El montaje: la ESL que no viene en la hoja

El capítulo 8 lo dejó claro con una simulación: lo que ve el chip no es la ESL del condensador, sino la ESL **más la inductancia del lazo de montaje**: las pistas de las patillas del chip al condensador, las vías a los planos y el tramo de plano entre las vías del condensador y las del chip. Con un nanohenrio de montaje, la autorresonancia del 100 nF baja de 17,8 a 11,9 MHz; con los 4,6 nH de la placa de dos capas del capítulo 8, a 6,8 MHz:

```python
for montaje in (0, 1e-9, 4.6e-9):
    print(round(srf(100e-9, 0.8e-9 + montaje) / 1e6, 1), "MHz")
```

```text
17.8 MHz
11.9 MHz
6.8 MHz
```

Por encima de la autorresonancia, la impedancia es `2πf·L_total`, y con el objetivo de 0,83 Ω del ATmega la inductancia total que se puede permitir a 70 MHz es:

```python
print(round(z_objetivo / (2 * math.pi * 70e6) * 1e9, 2), "nH")  # => 1.89 nH
```

Menos de 2 nH entre ESL y montaje: con un 0603 de 0,8 nH quedan 1,1 nH para todo lo demás. Se consigue en cuatro capas, con el condensador pegado al chip y una vía corta al plano en cada almohadilla; en dos capas, solo con el condensador en la misma cara, a milímetros de las patillas, y la masa del chip y la del condensador unidas por el camino más corto. Y es la razón de las reglas de colocación:

1. El condensador **en la misma cara** que el chip, lo más cerca posible de la pareja VCC–GND que desacopla.
2. La corriente tiene que pasar **por el condensador** camino del chip: la pista de alimentación llega al condensador y del condensador sale al chip, o el condensador está entre la vía y la patilla. Un condensador colgado de una pista lateral, lejos del camino, añade su propia pista al lazo.
3. **Las vías en las almohadillas o pegadas a ellas**, y varias si hay sitio. Nunca una pista larga entre la almohadilla y la vía.
4. El lazo VCC–condensador–GND lo más **estrecho** posible: las dos vías del condensador juntas (sus campos se cancelan en parte) y, en el chip, el condensador orientado para que su terminal de masa quede cerca de la patilla GND.

![Dos vistas en planta del desacoplo de un chip. En la mala, arriba, el condensador de 100 nF está a un centímetro y medio del chip, colgado de la pista de alimentación por un ramal lateral; su almohadilla de masa llega a una vía de masa por una pista de varios milímetros, y la patilla GND del chip va por otra pista a otra vía de masa lejana: el lazo entre la patilla VCC, el condensador, las dos vías y la patilla GND, sombreado, es grande. En la buena, abajo, el condensador está pegado a las patillas VCC y GND, la pista de alimentación entra primero en su almohadilla y de ella sale a la patilla VCC, su otra almohadilla va directa a la patilla GND y la vía de masa está en el borde de esa almohadilla: el lazo sombreado es pequeño](figures/10-placement.svg "El mismo condensador, dos lazos de montaje: lejos y colgado de un ramal, o pegado a las patillas con las vías en las almohadillas")

## Varios condensadores en paralelo: la antirresonancia

Si un condensador cubre bien una banda, la idea natural es poner varios de valores distintos para cubrir más: 10 µF para los cientos de kilohercios, 100 nF para los megahercios. Funciona, pero con una trampa. Entre la autorresonancia del grande y la del pequeño hay una banda en la que el grande ya es una **bobina** y el pequeño todavía es un **condensador**: una bobina y un condensador en paralelo forman un circuito resonante paralelo, y en su resonancia la impedancia **sube**. Es la **antirresonancia**, y su frecuencia es aproximadamente la de la inductancia del grande con la capacidad del pequeño:

```python
l_grande = 1e-9 + 1e-9     # ESL del 10 µF más 1 nH de montaje
l_pequeno = 0.8e-9 + 1e-9  # ESL del 100 nF más 1 nH de montaje
f_anti = 1 / (2 * math.pi * math.sqrt((l_grande + l_pequeno) * 100e-9))
print(round(f_anti / 1e6, 2), "MHz")  # => 8.16 MHz
print(round(z_cond(f_anti, 100e-9, 0.03, l_pequeno), 3), "ohmios")  # => 0.107 ohmios
```

En esa frecuencia, el 100 nF **solo** tiene 0,107 Ω. La simulación de tres redes, cada condensador con 1 nH de montaje: el 100 nF solo, el 10 µF con el 100 nF, y los tres valores de referencia juntos. Una fuente de corriente de 1 A en alterna inyectada en la red hace que la tensión en voltios sea la impedancia en ohmios:

```spice
Impedancia de la red de alimentación con uno, dos y tres condensadores
.subckt MLCC a params: c=100n esr=30m esl=0.8n lm=1n
* Condensador cerámico con su ESR, su ESL y la inductancia de montaje lm.
Lm a n1 {lm}
Lesl n1 n2 {esl}
Resr n2 n3 {esr}
C1 n3 0 {c}
.ends MLCC
* 1: solo 100 nF
X1 z1 MLCC
I1 0 z1 ac 1
* 2: 10 µF y 100 nF
X2a z2 MLCC c=10u esr=5m esl=1n
X2b z2 MLCC
I2 0 z2 ac 1
* 3: 10 µF, 1 µF y 100 nF
X3a z3 MLCC c=10u esr=5m esl=1n
X3b z3 MLCC c=1u esr=10m
X3c z3 MLCC
I3 0 z3 ac 1
.control
ac dec 400 10k 1g
meas ac z1_1m find vm(z1) at=1meg
meas ac z2_1m find vm(z2) at=1meg
meas ac z1_8m find vm(z1) at=8.16meg
meas ac pico_dos max vm(z2) from=1.5meg to=11meg
meas ac pico_tres max vm(z3) from=1.5meg to=11meg
meas ac z1_100m find vm(z1) at=100meg
meas ac z3_100m find vm(z3) at=100meg
print z1_1m  $ => 1,58 Ohm
print z2_1m  $ => 6,0 mOhm ±2 %
print z1_8m  $ => 0,107 Ohm ±2 %
print pico_dos  $ => 0,308 Ohm ±2 %
print pico_tres  $ => 98 mOhm ±2 %
print z1_100m  $ => 1,13 Ohm ±2 %
print z3_100m  $ => 0,386 Ohm ±2 %
.endc
.end
```

Cuatro lecturas:

- A 1 MHz, el 10 µF hace su trabajo: la red baja de 1,58 Ω (el 100 nF solo, por encima del objetivo del ATmega) a 6 mΩ.
- Hacia los 8 MHz, la red de dos condensadores tiene un **pico de 0,31 Ω**, casi el triple que el 100 nF solo a esa frecuencia (0,107 Ω). Añadir un condensador ha empeorado la red en esa banda.
- El 1 µF intermedio rellena el hueco: el pico baja a 98 mΩ. Por eso es habitual escalonar los valores de década en década, o poner varios iguales.
- A 100 MHz, todo es inductancia: el 100 nF solo da 1,13 Ω y los tres juntos, 0,39 Ω, porque sus tres lazos de montaje están en paralelo. Más condensadores, aunque sean iguales, es menos inductancia.

Para el ATmega, con su objetivo de 0,83 Ω, cualquiera de las redes con el 10 µF cumple hasta unas decenas de megahercios: el pico de 0,31 Ω queda por debajo. Para el procesador de 36 mΩ de la sección anterior, ninguna de las tres serviría, y el pico de antirresonancia sería el primer problema. La antirresonancia se controla con valores escalonados, con varios condensadores iguales o con algo de ESR (un electrolítico o un condensador de polímero, cuya ESR amortigua el pico, como el filtro de entrada del capítulo 26 de *Electrónica de potencia*).

![Gráfica en escala logarítmica del módulo de la impedancia frente a la frecuencia, de 100 kHz a 1 GHz, para tres redes de desacoplo, cada condensador con 1 nH de montaje. La del 100 nF solo baja hasta su mínimo de 30 mΩ hacia 12 MHz y sube después. La del 10 µF con el 100 nF baja mucho antes, hasta unas milésimas de ohmio cerca de 1 MHz, pero tiene un pico de antirresonancia de 0,31 Ω hacia 8 MHz, por encima de la curva del 100 nF solo en esa zona. La de los tres valores, 10 µF, 1 µF y 100 nF, tiene un pico mucho menor, de unos 0,1 Ω. Por encima de unos 20 MHz las tres suben como bobinas, la de tres condensadores algo más abajo. Una línea horizontal discontinua marca la impedancia objetivo del ATmega, 0,83 Ω.](figures/10-antiresonance.svg "Dos condensadores en paralelo pueden ser peores que uno en la banda entre sus autorresonancias: la antirresonancia")

## ¿Y los planos?

Dos planos de cobre enfrentados son un condensador, y en las placas de alta velocidad se aprovecha: con un dieléctrico muy fino entre el plano de alimentación y el de masa, la capacidad entre planos tiene muy poca inductancia (la corriente se reparte por toda la superficie) y cubre los cientos de megahercios a los que ningún condensador discreto llega. En el apilado de referencia, los planos están separados por 1,1 mm de núcleo (capítulo 8):

```python
E0 = 8.8541878128e-12
c_planos = E0 * 4.5 * (0.05 * 0.05) / 1.1e-3     # 5 × 5 cm, εr = 4,5 como hipótesis
print(round(c_planos * 1e12), "pF")  # => 91 pF
print(round(1 / (2 * math.pi * 70e6 * c_planos), 1), "ohmios a 70 MHz")  # => 25.1 ohmios a 70 MHz
```

91 pF y 25 Ω a 70 MHz: no desacoplan nada a las frecuencias del ATmega. En este apilado, los planos sirven para dar caminos de baja inductancia a la corriente (desde los condensadores hasta las patillas, y la vuelta de las señales, capítulo 9), no como condensador. Eso basta para un microcontrolador de 16 MHz; los diseños rápidos usan apilados con los planos de alimentación y masa juntos.

## Cuántos y dónde

Con todo lo anterior, la receta para una placa con microcontroladores se puede justificar paso a paso:

1. **Un condensador cerámico pequeño (100 nF) por cada pareja de patillas VCC–GND**, pegado a ella. No por la capacidad, sino porque cada pareja de patillas tiene su propio lazo, y un condensador a 2 cm de una patilla está, en nanohenrios, igual de lejos que la fuente. El ATmega328P-AU tiene dos patillas VCC y una AVCC: tres condensadores.
2. **AVCC con su filtro**: la hoja de datos del ATmega328P, en sus técnicas de reducción de ruido del ADC, pide unir AVCC a VCC a través de una red LC, y su figura de conexiones de alimentación del ADC muestra una bobina de 10 µH y un condensador de 100 nF. El capítulo 15 lo diseña.
3. **Un condensador de más capacidad (10 µF) por zona de la placa o junto al regulador**, para los cientos de kilohercios, cuando el lazo del regulador ya no responde y antes de que los pequeños lleguen.
4. **El condensador de entrada y el de salida del regulador**, que los elige la hoja de datos del regulador por su estabilidad (capítulo 5 de *Electrónica de potencia*), no el desacoplo.
5. **Un condensador de entrada de la placa** donde llega la alimentación por un cable, con algo de ESR o con un electrolítico, para amortiguar la resonancia del cable con los cerámicos (lo verás en la avería).

Todo se comprueba igual: la impedancia vista desde el chip tiene que quedar bajo el objetivo hasta la frecuencia que fijan sus flancos, y las antirresonancias, lejos de las frecuencias que el chip excita (las de su reloj y sus armónicos).

## En la mesa

Necesitas el generador de funciones (con salida de 50 Ω y hasta 20 MHz o más), el osciloscopio de dos canales, un condensador cerámico de 100 nF de patillas (de los de disco o de los moldeados, con 5 mm de patilla a cada lado) y otro de 100 nF en 0603 soldado en un trozo de placa con dos hilos muy cortos, y un conector BNC con pinzas.

1. Conecta la salida del generador directamente al condensador (sin resistencia: la de 50 Ω del generador está dentro) y mide la tensión en el condensador con la sonda ×10 y su muelle de masa, en sus mismos terminales. Mide también la salida del generador en vacío (sin el condensador) a cada frecuencia.
2. Barre la frecuencia de 100 kHz a 20 MHz. Mientras la impedancia del condensador sea mucho menor que 50 Ω, `|Z| ≈ 50 Ω · V_cond / V_vacío`.
3. Busca el mínimo de la tensión: es la autorresonancia, la del condensador **con lo que tiene montado** (sus patillas y la sonda).
4. Repite con el 0603.

Lo esperado, con una hipótesis sobre la inductancia de cada montaje: unos 10 nH para el condensador de patillas (las patillas y el lazo que forman con el generador, del orden de 1 nH por milímetro), unos 2 nH para el 0603 con hilos cortos:

```python
for nombre, l in (("de patillas", 10e-9), ("0603", 2e-9)):
    f = srf(100e-9, l)
    print(f"{nombre}: autorresonancia {f / 1e6:.1f} MHz; a 1 MHz, {z_cond(1e6, 100e-9, 0.03, l):.2f} ohmios")
```

```text
de patillas: autorresonancia 5.0 MHz; a 1 MHz, 1.53 ohmios
0603: autorresonancia 11.3 MHz; a 1 MHz, 1.58 ohmios
```

| Medida | Lo esperado | Margen razonable |
|---|---|---|
| Módulo de la impedancia a 1 MHz, los dos condensadores | unos 1,6 Ω (V_cond ≈ 3 % de V_vacío) | ±20 % (tolerancia del condensador) |
| Autorresonancia del de patillas | unos 5 MHz | de 3 a 8 MHz, según la longitud de las patillas |
| Autorresonancia del 0603 con hilos cortos | unos 11 MHz | de 8 a 16 MHz |

En el mínimo, la tensión será muy pequeña (la ESR y la de los hilos, decenas de miliohmios: menos de un milivoltio por voltio) y quedará en el ruido del osciloscopio: lo que se ve bien es dónde deja de bajar y empieza a subir. Acorta las patillas del condensador de disco y la autorresonancia subirá: esa es la medida que importa.

## Avería

Una placa con ATmega328P, alimentada por USB con un cable de 1 m, mueve un servo de modelismo. Cada vez que el servo arranca, el ATmega se reinicia; el registro MCUSR dice que es el detector de caída de tensión (*brown-out*), configurado a 4,3 V. Con el servo conectado a una fuente aparte, no pasa nunca. En la placa solo hay los 100 nF de cada patilla del ATmega; el diseñador quitó el condensador de entrada «porque el USB ya da 5 V limpios». Con el osciloscopio en la entrada de la placa ves, al arrancar el servo, una caída de casi 1 V seguida de una oscilación amortiguada de unos 500 kHz.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El cable de 1 m es una inductancia (del orden de 1 µH por metro de lazo, ida y vuelta) con algo de resistencia (unos 0,4 Ω contando los dos hilos de alimentación de un cable fino), y con los 100 nF de la placa forma un circuito LC poco amortiguado:

```python
l_cable, r_cable, c_placa = 1e-6, 0.43, 100e-9
z0 = math.sqrt(l_cable / c_placa)
print(round(srf(c_placa, l_cable) / 1e3), "kHz;", round(z0, 2), "ohmios")  # => 503 kHz; 3.16 ohmios
print(round(0.3 * z0, 2), "V de caída inicial, como mucho")  # => 0.95 V de caída inicial, como mucho
```

La oscilación de 500 kHz es esa resonancia. Cuando el servo pide de golpe 300 mA, el cable no puede dar la corriente al instante (es una bobina) y los 100 nF, que son los únicos que hay, se descargan: la tensión cae hasta cerca de `ΔI·Z0`, casi un voltio. La simulación, con el servo pidiendo 300 mA en 0,2 µs, con y sin un cerámico de 10 µF a la entrada:

```spice
Placa alimentada por un cable USB de 1 m: escalón de carga de 300 mA
.subckt PLACA vbus params: cb=1p
Lcable vbus a 1u
Rcable a v 0.43
* Los 100 nF del microcontrolador
L1 v n1 1n
R1 n1 n2 30m
C1 n2 0 100n
* Condensador de entrada (desconectado por defecto: 1 pF)
L2 v n3 1n
R2 n3 n4 5m
C2 n4 0 {cb}
* El servo arranca: 300 mA en 0,2 µs a los 10 µs
Icarga v 0 pulse(0 0.3 10u 0.2u 0.2u 1 2)
.ends PLACA
Vusb vbus 0 5
Xsolo vbus PLACA
Xcon vbus PLACA cb=10u
.control
tran 10n 60u 0 10n
meas tran min_solo min v(xsolo.v) from=9u to=60u
meas tran min_con min v(xcon.v) from=9u to=60u
print min_solo  $ => 4,04 V
print min_con  $ => 4,86 V
.endc
.end
```

Sin condensador de entrada, la tensión baja a 4,04 V: por debajo del umbral del detector, que según la hoja de datos del ATmega328P está entre 4,1 y 4,5 V con el ajuste de 4,3 V. Con un cerámico de 10 µF a la entrada, la impedancia característica del LC baja a 0,31 Ω, la resistencia del cable lo amortigua y la tensión solo cae a 4,86 V, que es la caída de los 300 mA en la resistencia del cable (0,13 V).

El arreglo: un condensador de entrada en el conector USB, de 10 µF o más. Si es un cerámico de muy baja ESR, conviene comprobar que el LC con el cable quede amortiguado (aquí lo deja la propia resistencia del cable); un electrolítico o un tántalo, con su ESR, lo amortiguan solos. Y alimentar el servo, que tiene arranques de corriente mucho mayores que el microcontrolador, por su propio camino desde el conector, sin pasar por la zona del ATmega.
</details>

## Resumen

- Un chip digital pide pulsos de corriente de nanosegundos (`I = C·dV/dt` en sus salidas, más los de su lógica interna), muy por encima de su consumo medio. La fuente está demasiado lejos para darlos.
- La red de alimentación se diseña por su **impedancia** vista desde el chip: `Z_objetivo = ΔV/ΔI`, hasta unos `0,35/t_r`. Con las hipótesis del capítulo, 0,83 Ω hasta 70 MHz para el ATmega.
- El regulador cubre la baja frecuencia; los condensadores grandes, los cientos de kilohercios; los pequeños junto al chip, los megahercios; por encima, la capacidad interna del chip.
- Un MLCC es un RLC serie: condensador por debajo de su autorresonancia, ESR en ella, bobina por encima. A alta frecuencia gana el de menos ESL, no el de más capacidad. Los X7R y X5R pierden capacidad con la tensión continua.
- La inductancia de montaje se suma a la ESL y suele ser mayor que ella: el condensador en la misma cara, pegado al chip, con las vías en las almohadillas y en el camino de la corriente.
- Dos condensadores de valores distintos en paralelo tienen una **antirresonancia** entre sus autorresonancias: 0,31 Ω hacia 8 MHz con 10 µF y 100 nF, frente a 0,11 Ω del 100 nF solo. Se doma escalonando valores, repitiéndolos o con ESR.
- Los planos del apilado de referencia, a 1,1 mm, apenas forman capacidad: dan caminos de baja inductancia, no desacoplo.
- Un cable de alimentación y los cerámicos de la placa forman un LC: la entrada lleva un condensador de más capacidad, amortiguado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué no basta con un único condensador de 100 µF para desacoplar todos los chips de una placa?</summary>

Por dos motivos, los dos de inductancia. El primero: un condensador grande tiene una ESL igual o mayor que uno pequeño (más aún si es electrolítico, con su ESL de nanohenrios y su ESR de décimas de ohmio), así que por encima de unos pocos megahercios es una bobina y su capacidad da igual. El segundo, y más importante: un único condensador está lejos de casi todos los chips. Entre él y cada patilla hay centímetros de pista o de plano y sus vías, cada uno con su inductancia en serie. A 70 MHz, cada nanohenrio son 0,44 Ω:

```python
print(round(2 * math.pi * 70e6 * 1e-9, 2), "ohmios por nanohenrio")  # => 0.44 ohmios por nanohenrio
```

Para quedar bajo 0,83 Ω hay que estar a menos de 2 nH de cada patilla, y eso solo se consigue con un condensador pequeño pegado a cada una. El de 100 µF tiene su sitio (la entrada de la placa, el regulador, los cientos de kilohercios), pero no sustituye a los pequeños.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la impedancia de cuatro condensadores iguales de 100 nF en paralelo, cada uno con 1 nH de montaje, a 100 MHz. ¿Qué ventaja tiene sobre uno de 100 nF y otro de 10 µF?</summary>

Cuatro ramas iguales en paralelo dividen por cuatro la impedancia de una rama (si sus montajes no se acoplan entre sí):

```python
una = z_cond(100e6, 100e-9, 0.03, 1.8e-9)
print(round(una, 3), round(una / 4, 3))  # => 1.115 0.279
```

0,28 Ω a 100 MHz, frente a 1,1 Ω de uno solo. Y al ser iguales no hay antirresonancia entre ellos: sus autorresonancias coinciden. Lo que pierden es la baja frecuencia: 400 nF son mucho menos que 10 µF por debajo de 1 MHz. En la práctica se combinan: varios pequeños iguales junto a los chips (cada uno pegado a su pareja de patillas) y uno o dos grandes por zona, con la antirresonancia comprobada con una simulación como la del capítulo.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas una placa en la que alguien ha puesto, junto a cada patilla VCC de un microcontrolador, un condensador de 10 µF en 0805 «porque es mejor que 100 nF, tiene más capacidad». ¿Qué le dirías?</summary>

Que a las frecuencias de las que se encarga ese condensador, más capacidad no es mejor. Por encima de su autorresonancia (1,6 MHz con los parásitos de referencia; menos con el montaje), el 10 µF es una bobina de 1 nH más el montaje, y el 100 nF en 0603 es una bobina de 0,8 nH más el montaje: el de 10 µF es algo **peor** a 50 MHz (0,31 Ω frente a 0,22 Ω, calculado al principio del capítulo). Además, la capacidad real de un 10 µF X5R en 0805 a 5 V puede ser bastante menor que su valor nominal (hay que mirar la curva del fabricante), y es un componente más caro.

No es un error grave (entre 1 y 10 MHz el 10 µF es mejor), pero lo razonable es un 100 nF pegado a cada patilla y un 10 µF compartido cerca, o un 1 µF en 0402 si se quiere más capacidad sin perder ESL. Y en cualquier caso, comprobar la red completa con una simulación de su impedancia, porque la antirresonancia aparece entre el 10 µF de una patilla y los 100 nF que haya en el resto de la placa.
</details>
