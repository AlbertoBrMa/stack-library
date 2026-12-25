# El buck

El capítulo 1 presentó el buck de referencia y lo simuló: 12 V de entrada, 4,90 V de salida, un 94 % de rendimiento. Pero lo dejó como una caja que funciona. Este capítulo la abre. Vas a deducir, sin más herramientas que la ley de Ohm de la bobina (`v = L·di/dt`) y la del condensador (`i = C·dv/dt`), por qué la salida es `D·Vin`, cuánto rizado tienen la corriente y la tensión, qué corriente pasa por cada componente y qué ocurre cuando la carga es tan pequeña que la corriente de la bobina llega a cero.

Al terminar sabrás leer el esquema de cualquier convertidor reductor y predecir sus formas de onda con papel y lápiz, y entenderás los tres números que este libro va a usar una y otra vez: 0,43 de ciclo de trabajo, 0,30 A de rizado de corriente y unos 0,15 A de corriente de carga por debajo de la cual el buck cambia de régimen. Los capítulos 13 a 17 se construyen sobre estas cuentas, y la parte IV controla este mismo circuito.

## Trocear y promediar

Un regulador lineal (capítulo 5) baja 12 V a 5 V comiéndose la diferencia: con 1 A, 7 W de calor. El buck hace otra cosa: **trocea** la entrada. Un interruptor conecta el nodo de conmutación (`sw`) a 12 V durante una fracción `D` del periodo y lo suelta el resto; el nodo salta entre 12 V y casi 0 V. Esa onda cuadrada tiene un valor medio de `D·12 V`, y un filtro paso bajo LC deja pasar la media y frena casi todo lo demás. Como el interruptor ideal no disipa (o conduce sin tensión, o aguanta tensión sin conducir), la potencia no se quema: se entrega.

`D` es el **ciclo de trabajo** (*duty cycle*): el tiempo encendido dividido por el periodo `T = 1/f`. Con `f = 100 kHz`, `T = 10 µs`, y con `D = 0,43` el interruptor está cerrado 4,3 µs de cada 10. Es el PWM de los capítulos 14 y 15 de *Electrónica digital*, ahora moviendo amperios.

El valor medio de una onda cuadrada es el área de un periodo dividida por su duración:

```python
vin, d = 12.0, 0.43
t = 10e-6
area = vin * d * t + 0.0 * (1 - d) * t   # voltios por segundo en un periodo
print(round(area / t, 2))  # => 5.16
```

Hasta aquí, el buck parece un PWM con un filtro. La pregunta interesante es por qué la salida se queda en la media **aunque cambie la carga**, y para eso hay que mirar dentro de la bobina.

## Los dos estados del buck

El circuito tiene dos estados, según esté el interruptor (el MOSFET de canal P del capítulo 1) cerrado o abierto:

![Dos esquemas eléctricos del buck, uno encima de otro, con el camino de la corriente en azul. Arriba, con el interruptor S cerrado: la fuente Vin, el interruptor S, el nodo sw, la bobina L, el nodo sal, el condensador C y la resistencia de carga R a masa, y la vuelta por masa hasta la fuente; el diodo D, de masa (ánodo) a sw (cátodo), está en gris porque no conduce; la tensión en la bobina es Vin − Vsal y la corriente sube. Abajo, con S abierto: la fuente y el interruptor en gris; la corriente de la bobina circula por el diodo D desde masa hasta sw, por L hasta sal y vuelve por C y R a masa; la tensión en la bobina es −Vsal y la corriente baja.](figures/12-buck-states.svg "Los dos estados del buck: con el interruptor cerrado la bobina se carga desde la entrada; abierto, el diodo le da camino y se descarga en la salida")

- **Interruptor cerrado** (durante `D·T`). El nodo `sw` está a `Vin`. La bobina tiene `Vin` en un extremo y `Vsal` en el otro: `vL = Vin − Vsal`, positiva. Su corriente **sube** con pendiente `(Vin − Vsal)/L`. El diodo tiene el cátodo a 12 V y no conduce.
- **Interruptor abierto** (durante `(1 − D)·T`). La corriente de la bobina no puede pararse (capítulo 15 de *Circuitos*): baja la tensión de `sw` hasta que el diodo conduce, unos 0,4 V por debajo de masa con el Schottky. Ahora `vL ≈ −Vsal`, y la corriente **baja** con pendiente `Vsal/L`.

La corriente de la bobina es, por tanto, un diente de sierra: sube en un estado, baja en el otro. La salida ve esa corriente filtrada por el condensador, que se queda la parte alterna y deja pasar la media a la carga.

![Cronograma de tres periodos del buck en modo continuo. Arriba, la tensión del nodo sw: un pulso rectangular que vale Vin durante D·T y casi cero durante (1 − D)·T, con las dos duraciones acotadas en el primer periodo. Abajo, la corriente de la bobina iL: un diente de sierra que sube mientras sw vale Vin y baja mientras vale casi cero, centrado en una línea discontinua que marca su media, igual a la corriente de salida Isal; a la derecha, una cota marca la diferencia entre el pico y el valle, ΔI.](figures/12-buck-waveforms.svg "Formas de onda del buck en modo continuo: la tensión del nodo de conmutación y la corriente de la bobina, con su media y su rizado")

## El balance voltios-segundo

En régimen permanente la corriente de la bobina, al final de cada periodo, vuelve al mismo valor en el que empezó: si no fuera así, crecería o menguaría sin parar. Lo que sube en el primer estado tiene que bajar en el segundo. Como `di = vL·dt/L`, eso significa:

```text
(Vin − Vsal) · D·T  =  Vsal · (1 − D)·T
  voltios·segundo         voltios·segundo
   que la cargan           que la descargan
```

Despejando, `Vsal = D·Vin`. Es el **balance voltios-segundo** (*volt-second balance*): **la tensión media en una bobina en régimen permanente es cero**. Es la herramienta con la que se analiza cualquier convertidor conmutado: el capítulo 13 la aplica al boost y al buck-boost, y el 15, al flyback. Su gemelo para el condensador es el **balance de carga**: en régimen permanente, la corriente media por un condensador es cero, así que la corriente media de la bobina es exactamente la corriente de la carga.

Fíjate en lo que **no** sale en la fórmula: ni `L`, ni `C`, ni la carga. Mientras la corriente de la bobina no llegue a cero (lo que se llama **modo de conducción continua**, CCM), la salida depende solo de `D` y de `Vin`. Si la carga pide más, la corriente media sube, pero la forma del diente de sierra se mantiene y la salida no se mueve. Eso, con componentes ideales, es casi un regulador sin realimentación. En la realidad, las caídas en los componentes sí dependen de la corriente, y la parte IV añade un lazo para corregirlas.

Para el buck de referencia, el ciclo de trabajo ideal que da 5 V:

```python
vin, vsal = 12.0, 5.0
d = vsal / vin
print(round(d, 4))  # => 0.4167
t = 10e-6
print(round(d * t * 1e6, 3))  # => 4.167
```

4,17 µs de cada 10. El capítulo 1 usó `D = 0,43` y obtuvo 4,90 V: las pérdidas se comen algo, y lo veremos en la sección «El buck real».

## El rizado de la corriente

Mientras el interruptor está cerrado, la corriente sube a ritmo constante durante `D·T`. El incremento total es el **rizado de corriente** pico a pico:

```text
ΔI = (Vin − Vsal) · D·T / L  =  Vsal · (1 − D)·T / L
```

Las dos expresiones son iguales por el balance voltios-segundo; la segunda es más cómoda porque no necesita `Vin`. Con los valores de referencia:

```python
vin, vsal, l, f = 12.0, 5.0, 100e-6, 100e3
d = vsal / vin
di = vsal * (1 - d) / (l * f)
print(round(di, 3))  # => 0.292
i_sal = 1.0
print(round(i_sal + di / 2, 3))  # => 1.146
print(round(i_sal - di / 2, 3))  # => 0.854
```

0,29 A pico a pico, entre 0,85 y 1,15 A. Tres consecuencias:

1. **La bobina se elige por su pico, no por la media**: aquí 1,15 A, y por encima de eso hay que dejar margen hasta su corriente de saturación (capítulo 4). El capítulo 14 lo hace con una hoja de datos.
2. **El rizado no depende de la carga**, solo de las tensiones, de `L` y de `f`. Con 0,1 A de carga, el diente de sierra seguiría midiendo 0,29 A... si pudiera bajar de cero, que no puede (sección «Modo discontinuo»).
3. **Más frecuencia o más inductancia, menos rizado.** Doblar `f` permite una bobina de la mitad de inductancia para el mismo rizado, y por eso los convertidores modernos conmutan a megahercios con bobinas diminutas. El precio son las pérdidas de conmutación, que crecen con `f` (capítulo 7).

La regla habitual de diseño es elegir `L` para que `ΔI` quede entre el 20 y el 40 % de la corriente nominal. El buck de referencia está en el 29 %.

## El rizado de la tensión: carga en el condensador

El condensador de salida recibe la parte alterna de la corriente de la bobina: el diente de sierra de 0,29 A, sin la media. Mientras esa corriente es positiva (la mitad del periodo, la parte del triángulo por encima de la media), el condensador se carga; cuando es negativa, se descarga. La carga que entra en esa mitad es el área de un triángulo de base `T/2` y altura `ΔI/2`:

```text
ΔQ = ½ · (T/2) · (ΔI/2) = ΔI·T/8        ΔV = ΔQ/C = ΔI / (8·f·C)
```

Pero un condensador real tiene una resistencia en serie, su **ESR** (capítulo 4), y la corriente alterna también cae en ella: `ΔI·ESR` de pico a pico. Las dos componentes no están en fase (la de la ESR sigue a la corriente, triangular; la capacitiva es su integral, a trozos de parábola), pero para estimar el peor caso se suman:

```python
di, f, c, esr = 0.2917, 100e3, 100e-6, 0.050
dv_c = di / (8 * f * c)
dv_esr = di * esr
print(round(dv_c * 1e3, 2))  # => 3.65
print(round(dv_esr * 1e3, 2))  # => 14.59
print(round((dv_c + dv_esr) * 1e3, 1))  # => 18.2
```

La parte capacitiva es de 3,6 mV y la de la ESR, de 14,6 mV: **con un electrolítico, manda la ESR**. Es la lección que más sorprende la primera vez: poner un condensador del doble de capacidad apenas mejora el rizado si su ESR es la misma. Lo que hace falta es menos ESR (varios condensadores en paralelo, un polímero o un cerámico), y el capítulo 14 elige uno de verdad con ese criterio. La simulación del capítulo 1 dio 15 mV, entre la parte de la ESR sola y la suma, como cabía esperar al no estar las dos en fase.

!!! nota "Por qué la corriente del condensador es pequeña"
    Por el condensador de salida del buck solo pasa el rizado: un triángulo de 0,29 A pico a pico tiene un valor eficaz de `ΔI/√12 ≈ 84 mA`. El condensador de **entrada** lo tiene mucho peor: la corriente de entrada son pulsos de 1 A durante `D·T` y cero el resto, y la diferencia con la media la pone él. Su corriente eficaz es de casi medio amperio, y es la que suele calentarlo; el capítulo 14 la calcula.

## Las corrientes de cada componente

Con el balance de carga y la forma de onda de la figura, salen las corrientes medias de cada pieza, que son las que deciden su calentamiento:

- **La bobina** lleva la corriente de carga, con su rizado: 1 A de media.
- **El MOSFET** lleva la corriente de la bobina solo durante `D·T`: su media es `D·Isal` y es la misma que da la fuente de entrada.
- **El diodo** la lleva durante `(1 − D)·T`: su media es `(1 − D)·Isal`.

```python
d, i_sal = 0.4167, 1.0
print(round(d * i_sal, 3))  # => 0.417
print(round((1 - d) * i_sal, 3))  # => 0.583
p_sal = 5.0 * i_sal
print(round(p_sal / 12.0, 3))  # => 0.417
```

La corriente media de entrada, 0,417 A, coincide con la potencia de salida dividida entre la tensión de entrada: **un buck ideal es un transformador de continua**, que baja la tensión y sube la corriente en la misma proporción. Con 12 V de entrada y 5 V de salida, el diodo conduce más tiempo que el MOSFET, y por eso, en el buck asíncrono, el diodo suele ser la pérdida mayor. Los bucks **síncronos** sustituyen el diodo por un segundo MOSFET que conduce en su lugar (con los tiempos muertos del capítulo 8): con 20 mΩ, 0,58 A de media caen 12 mV en vez de 0,37 V.

## El buck real: por qué salen 4,90 V

El capítulo 1 simuló el buck con `D = 0,43` y salió 4,90 V, no los 5,16 V ideales. El balance voltios-segundo sigue valiendo; lo que cambia es la tensión de cada estado. Con el MOSFET cerrado, el nodo `sw` no está a 12 V sino a `12 − I·R_DS(on)`; con el MOSFET abierto, no está a 0 V sino a `−Vf` del diodo. Y la bobina tiene su resistencia de hilo (DCR). Repitiendo el balance:

```text
Vsal = D·(Vin − I·Rds) − (1 − D)·Vf − I·DCR
```

Con los valores del modelo (R_DS(on) del MIRF9540N ≈ 93 mΩ, Vf del DSS34 ≈ 0,37 V a 1 A, DCR 50 mΩ, capítulo 1):

```python
def vsal_real(d, vin=12.0, i=0.98, rds=0.093, vf=0.37, dcr=0.050):
    return d * (vin - i * rds) - (1 - d) * vf - i * dcr

print(round(vsal_real(0.43), 2))  # => 4.86
# ¿Qué D haría falta para 5 V? Se despeja de la misma ecuación.
i, vin, rds, vf, dcr = 1.0, 12.0, 0.093, 0.37, 0.050
d5 = (5.0 + vf + i * dcr) / (vin - i * rds + vf)
print(round(d5, 3))  # => 0.441
```

La fórmula da 4,86 V frente a los 4,90 V de la simulación. La diferencia de 40 mV es la conmutación: el MOSFET no se abre en el mismo instante en que la puerta empieza a subir, y los nanosegundos que tarda alargan un poco el tiempo en que `sw` está alto (lo verás en el capítulo 7). Para 5 V justos haría falta `D ≈ 0,44`; el lazo de control de la parte IV encuentra ese valor solo, y lo sigue cuando cambian la entrada o la carga.

La ecuación también dice algo de las pérdidas: la caída del diodo, `(1 − D)·Vf = 0,21 V`, es casi toda la diferencia con el ideal, y por la misma cuenta es la mayor pérdida (0,58 A · 0,37 V ≈ 0,21 W). El capítulo 14 reparte las pérdidas de todos los componentes.

## Modo discontinuo

La corriente de la bobina oscila 0,29 A pico a pico alrededor de la corriente de carga. Si la carga baja de `ΔI/2`, el valle del diente de sierra llegaría por debajo de cero, y no puede: el diodo no conduce al revés. La corriente llega a cero antes de que acabe el periodo y se queda ahí hasta el siguiente encendido. Es el **modo de conducción discontinua** (DCM). La frontera es la **corriente crítica**:

```python
vin, vsal, l, f = 12.0, 5.0, 100e-6, 100e3
d = vsal / vin
i_crit = vsal * (1 - d) / (2 * l * f)
print(round(i_crit, 3))  # => 0.146
print(round(vsal / i_crit, 1))  # => 34.3
```

Por debajo de 0,15 A de carga (una resistencia de más de unos 34 Ω), el buck de referencia trabaja en discontinuo. Ahí cambia todo:

- **El balance voltios-segundo tiene tres tramos**: subida, bajada y un tiempo en que la bobina no tiene corriente ni tensión. La salida ya no es `D·Vin`: depende de la carga, y **sube** cuando la carga baja.
- **El nodo `sw` oscila** en el tramo muerto: la bobina y las capacidades del diodo y del MOSFET forman un circuito resonante que zumba alrededor de `Vsal` (lo verás en el osciloscopio; es normal).
- **La planta cambia para el control**: el doble polo LC desaparece y el lazo de la parte IV se comporta de otra manera.

En discontinuo, la ganancia ideal del buck sale de igualar la carga que entrega la bobina en cada pulso con la que consume la carga. Con `K = 2L/(R·T)`:

```python
from math import sqrt

def ganancia_dcm(d, r, l=100e-6, t=10e-6):
    k = 2 * l / (r * t)
    return 2 / (1 + sqrt(1 + 4 * k / d**2))

print(round(12 * ganancia_dcm(0.43, 50), 2))  # => 5.84
print(round(12 * ganancia_dcm(0.43, 500), 2))  # => 10.14
print(round(12 * ganancia_dcm(0.43, 35.1), 2))  # => 5.16
```

Con 50 Ω (unos 0,12 A), la salida ideal sube a 5,84 V; con 500 Ω, a 10,1 V; en la frontera para `D = 0,43`, `2L/(T·(1 − D)) ≈ 35,1 Ω`, la fórmula vuelve a dar `D·Vin = 5,16 V`, como debe. Sin carga, la salida subiría hasta casi la entrada. Por eso un buck sin lazo con poca carga es peligroso para lo que alimenta, y por eso los controladores reales, en vacío, **se saltan pulsos** (*pulse skipping*) o pasan a modo ráfaga: no pueden hacer `D` tan pequeño como haría falta.

!!! nota "El buck síncrono no tiene modo discontinuo"
    Si el diodo se sustituye por un MOSFET, la corriente sí puede bajar de cero: el MOSFET inferior conduce en los dos sentidos. Un buck síncrono con `D` fijo sigue en modo continuo con cualquier carga, y `Vsal = D·Vin` también en vacío; a cambio, con poca carga la corriente va y viene sin hacer trabajo útil y el rendimiento cae. Muchos controladores síncronos detectan el paso por cero y apagan el MOSFET inferior para imitar al diodo, recuperando el discontinuo a propósito.

## La simulación

La netlist es la del capítulo 1, con la puerta movida por una fuente PULSE ideal de 12 V a 0 V entre puerta y masa en lugar del driver del capítulo 8. Mide también la corriente de la bobina y la tensión de `sw`, y repite con 50 Ω y 33 Ω de carga para ver el discontinuo y la frontera:

```spice
* archivo: potencia.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model MIRLZ44N VDMOS(Vto=1.6 Kp=35 Lambda=0.003 Rd=7m Rs=5m Rg=2 Ksubthres=0.1
+ Cgdmax=1.4n Cgdmin=80p A=0.5 Cgs=1.5n Cjo=0.9n M=0.5 Vj=0.8 Is=2p N=1.05 Rb=6m Tt=60n BV=55 trd1=12m)
.model MIRF9540N VDMOS(pchan Vto=-3.1 Kp=8 Lambda=0.003 Rd=55m Rs=20m Rg=3 Ksubthres=0.1
+ Cgdmax=1n Cgdmin=100p A=0.5 Cgs=1.2n Cjo=0.7n M=0.5 Vj=0.8 Is=5p N=1.05 Rb=20m Tt=100n BV=100)
.model D1N4007 D(IS=7n N=1.9 RS=40m CJO=15p M=0.33 VJ=0.5 TT=4u BV=1000 IBV=5u)
.model DSS34 D(IS=5u N=1.1 RS=25m CJO=250p M=0.5 VJ=0.4 BV=40 IBV=0.5m)
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DSMAJ15A D(IS=1p N=1.2 RS=0.4 CJO=600p BV=16.7 IBV=1m NBV=1.3)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
* Interruptor ideal controlado por tensión: cerrado por encima de 2,5 V.
.model SWIDEAL SW(Ron=10m Roff=100meg Vt=2.5 Vh=0.1)
```

```spice
Buck de referencia: continuo, frontera y discontinuo
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw DSS34
L1 sw l 100u
RL1 l sal 50m
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 5
.control
tran 20n 8m 0 20n uic
meas tran vsal avg v(sal) from=7m to=8m
meas tran rizado pp v(sal) from=7.9m to=8m
meas tran di pp i(L1) from=7.9m to=8m
meas tran ilmin min i(L1) from=7.9m to=8m
meas tran vswmin min v(sw) from=7.9m to=8m
meas tran ient avg i(vin) from=7m to=8m
let ientrada = -ient
print vsal  $ => 4,90 V
print rizado  $ => 15 mV ±10 %
print di  $ => 0,30 A ±3 %
print ilmin  $ => 0,83 A ±2 %
print vswmin  $ => -0,38 V ±5 %
print ientrada  $ => 0,426 A
alter Rcarga 33
tran 20n 20m 0 20n uic
meas tran vsal33 avg v(sal) from=19m to=20m
meas tran ilmin33 min i(L1) from=19.9m to=20m
print vsal33  $ => 5,05 V
print ilmin33  $ => 0 A ±0,02
alter Rcarga 50
tran 20n 20m 0 20n uic
meas tran vsal50 avg v(sal) from=19m to=20m
print vsal50  $ => 5,97 V
.endc
.end
```

Lo que dice la simulación:

- **Continuo, con 5 Ω**: 4,90 V, 15 mV de rizado, 0,30 A de rizado de corriente (la fórmula daba 0,29 A con 5 V; con 4,90 V y `D = 0,43`, sale lo mismo), corriente mínima de 0,83 A y el nodo `sw` bajando a −0,38 V cuando conduce el diodo. La corriente media de entrada, 0,426 A, es algo más que `D·Isal` porque cubre también las pérdidas.
- **Frontera, con 33 Ω** (0,15 A): el valle de la corriente toca cero y la salida sube ligeramente, a 5,05 V, porque con menos corriente caen menos tensión el MOSFET, el diodo y la bobina.
- **Discontinuo, con 50 Ω** (0,12 A): la salida salta a 5,97 V. La fórmula ideal daba 5,84 V; la diferencia viene de nuevo de la conmutación, que alarga `D` efectivo, y en discontinuo la salida es mucho más sensible a `D` que en continuo.

La frontera cae donde decía la cuenta, en torno a 0,15 A. Esa sensibilidad de la salida a la carga en discontinuo es la razón de que el lazo de control de la parte IV no sea un adorno.

## En la mesa

Monta el buck de referencia sobre una placa de puntos o, mejor, en una placa de cobre con pistas cortas y anchas (una placa de prototipos no aguanta bien un amperio ni un nodo que salta a 100 kHz). Material: fuente de laboratorio de 12 V con límite de corriente, el IRF9540N con un disipador pequeño, un SS34, una bobina de 100 µH de más de 1,5 A de corriente nominal, un electrolítico de 100 µF y 25 V de baja ESR, un cerámico de 22 µF y 25 V a la entrada, junto al MOSFET, y como carga dos resistencias de 10 Ω y 5 W en paralelo. La puerta la mueve el driver de lado alto del capítulo 8, gobernado por un generador de funciones con una onda cuadrada de 0 a 5 V, 100 kHz y un 43 % de ciclo de trabajo (o por el ATmega con el Timer1 en fast PWM, `TOP = ICR1 = 159` y `OCR1A` en 68 o 69, según la polaridad de tu driver).

Medidas y valores esperados (simulados con los modelos del libro):

| Medida | Instrumento | Esperado |
|---|---|---|
| Tensión media de salida | multímetro | 4,90 V |
| Rizado de salida | osciloscopio, acoplamiento AC, 20 MHz de ancho de banda | unos 15 mV pico a pico, depende de la ESR de tu condensador |
| Nodo `sw` | osciloscopio | pulsos de 12 V con un 43 %, bajando a −0,4 V |
| Corriente de entrada | fuente o multímetro | unos 0,43 A |
| Salida con 50 Ω de carga | multímetro | unos 6 V (discontinuo) |

!!! nota "Seguridad"
    Las resistencias de carga disipan 4,8 W entre las dos y pasan de 100 °C en pocos minutos: móntalas al aire y no las toques. El disipador del MOSFET y el diodo se templan. Pon el límite de corriente de la fuente en 1 A antes de conectar, y conecta la fuente con el generador ya en marcha: con la puerta sin señal, según tu driver, el MOSFET podría quedarse conduciendo y pondría 12 V en la salida.

Para medir el rizado, usa el muelle de masa de la sonda en lugar de la pinza larga, pegado al condensador de salida: la pinza forma una espira que recoge los saltos de 12 V del nodo de conmutación y verás picos de cientos de milivoltios que no están en el circuito (capítulo 26). Si quieres ver la corriente de la bobina, intercala una resistencia de 0,1 Ω entre la bobina y la salida y mide su tensión con la sonda: 30 mV pico a pico de diente de sierra sobre 100 mV de continua.

## Avería

Un compañero monta el buck con el mismo esquema y te enseña sus medidas: la salida da 4,57 V en lugar de 4,90 V, la fuente marca 0,66 A en lugar de 0,43 A, el diodo quema al tocarlo y el MOSFET está bastante más caliente que en tu montaje. En el osciloscopio, al cerrar el MOSFET, el nodo `sw` tiene un escalón raro: tarda microsegundos en subir del todo a 12 V. El rizado de salida es normal.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La potencia de entrada es `12 · 0,66 ≈ 7,9 W` para entregar `4,57² / 5 ≈ 4,2 W`: casi 4 W de pérdidas, frente a 0,3 W del buck sano, y concentradas en el diodo y el MOSFET. La pista del osciloscopio apunta al diodo: el nodo `sw` no puede subir mientras el diodo sigue conduciendo al revés. Es un diodo **lento**: en lugar del SS34 ha puesto un 1N4007, que se parece por fuera (encapsulado negro con una franja) y es un rectificador para 50 Hz.

Un diodo de unión PN almacena carga mientras conduce y tarda en vaciarla al invertirse la tensión: es la **recuperación inversa** (capítulo 3). El 1N4007 tarda microsegundos, y durante ese tiempo conduce hacia atrás, con el MOSFET recién cerrado poniendo 12 V en sus bornes: un cortocircuito de la entrada a masa a través de los dos, cien mil veces por segundo. Además, cae 0,96 V en conducción en lugar de 0,37 V. Simulado, cambiando solo el diodo:

```spice
Buck de referencia con un diodo lento
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 4.3u 10u)
M1 sw g vin vin MIRF9540N
D1 0 sw D1N4007
L1 sw l 100u
RL1 l sal 50m
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 5
.control
tran 20n 8m 0 20n uic
meas tran vsal avg v(sal) from=7m to=8m
meas tran ient avg i(vin) from=7m to=8m
let ientrada = -ient
let eta = vsal*vsal/5/(12*ientrada)
print vsal  $ => 4,57 V
print ientrada  $ => 0,66 A ±3 %
print eta  $ => 0,53 ±3 %
.endc
.end
```

El rendimiento cae al 53 %. El Schottky no tiene ese problema porque no almacena carga de minoritarios: solo tiene su capacidad de unión, que se carga y descarga en nanosegundos. Cambia el diodo y comprueba antes con el multímetro en prueba de diodo: el Schottky marca unos 0,2–0,3 V con la poca corriente del aparato; el 1N4007, unos 0,5–0,6 V. Y lee siempre lo que pone en el diodo: «SS34» o «1N4007» van serigrafiados en el cuerpo.
</details>

## Resumen

- El buck trocea la entrada con un interruptor y filtra la onda cuadrada con un LC: la salida es la media, `D·Vin`, y el interruptor ideal no disipa.
- **Balance voltios-segundo**: en régimen permanente la tensión media en una bobina es cero. Con él, `Vsal = D·Vin` en modo continuo, sin depender de `L`, de `C` ni de la carga.
- **Balance de carga**: la corriente media de un condensador es cero; la corriente media de la bobina es la de la carga. El MOSFET lleva `D·Isal` de media y el diodo `(1 − D)·Isal`.
- Rizado de corriente: `ΔI = Vsal·(1 − D)/(L·f)`, 0,29 A en el buck de referencia; la bobina se elige por el pico, `Isal + ΔI/2`.
- Rizado de tensión: `ΔI/(8·f·C)` más `ΔI·ESR`. Con electrolíticos manda la ESR: 3,6 mV frente a 14,6 mV en el buck de referencia.
- Las caídas del MOSFET, del diodo y de la bobina bajan la salida: 4,90 V con `D = 0,43`; para 5 V hace falta `D ≈ 0,44`.
- Por debajo de `ΔI/2` (0,15 A en el buck de referencia) la corriente de la bobina llega a cero: modo discontinuo, en el que la salida sube cuando baja la carga.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el buck de referencia, la fuente de entrada baja de 12 V a 9 V sin que nadie toque el ciclo de trabajo (0,43). ¿Qué pasa con la salida, con el rizado de corriente y con el de tensión? ¿Y si el lazo de control corrige D para mantener 5 V?</summary>

Con `D` fijo, la salida ideal baja en proporción: `0,43 · 9 = 3,87 V` (algo menos con las caídas). El rizado de corriente es `Vsal·(1 − D)/(L·f)`, con la nueva salida: `3,87 · 0,57/10 = 0,22 A`; el de tensión baja en la misma proporción, porque los dos términos son proporcionales a `ΔI`.

Si el lazo corrige `D` para mantener 5 V, hace falta `D = 5/9 ≈ 0,56`, y entonces `ΔI = 5 · (1 − 0,56)/10 ≈ 0,22 A`. El rizado **baja** al bajar la entrada: el tiempo de descarga, `(1 − D)·T`, se acorta y la bobina tiene la misma tensión (`Vsal`) para bajar. Por eso la bobina de un buck se dimensiona con la tensión de entrada **máxima**, que es la que da más rizado y más pico.

```python
vsal, l, f = 5.0, 100e-6, 100e3
for vin in (9.0, 12.0, 15.0):
    d = vsal / vin
    print(vin, round(vsal * (1 - d) / (l * f), 3))
```

```text
9.0 0.222
12.0 0.292
15.0 0.333
```
</details>

<details class="ej" markdown="1">
<summary>2. Quieres que el buck de referencia siga en modo continuo hasta 50 mA de carga. ¿Qué inductancia necesitas? ¿Qué inconveniente tiene?</summary>

La frontera es `Isal = ΔI/2 = Vsal·(1 − D)/(2·L·f)`. Despejando `L` para 0,05 A:

```python
vin, vsal, f, i_min = 12.0, 5.0, 100e3, 0.05
d = vsal / vin
l = vsal * (1 - d) / (2 * f * i_min)
print(round(l * 1e6))  # => 292
```

Unos 292 µH: casi el triple. Para la misma corriente de 1 A sin saturar, una bobina de tres veces la inductancia necesita más vueltas y más núcleo (la energía que almacena, `½·L·I²`, se triplica), y su resistencia de hilo sube, así que pierde más. Además, el rizado de 0,1 A hace más lenta la respuesta a un escalón de carga: la corriente de la bobina tarda más en subir. Lo habitual no es agrandar la bobina sino aceptar el discontinuo con poca carga y que el lazo de control lo gestione, o usar un buck síncrono.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un esquema generado por una IA para un buck de 24 V a 3,3 V, 2 A, a 300 kHz: propone 10 µH, un electrolítico de 100 µF con 0,3 Ω de ESR y un diodo Schottky de 3 A. ¿Qué cuentas haces antes de aceptarlo?</summary>

Primero, el rizado de corriente y el pico de la bobina:

```python
vin, vsal, f, l, i = 24.0, 3.3, 300e3, 10e-6, 2.0
d = vsal / vin
di = vsal * (1 - d) / (l * f)
print(round(d, 3), round(di, 2), round(i + di / 2, 2))
esr = 0.3
print(round(di * esr * 1e3), round(di / (8 * f * 100e-6) * 1e3, 1))
```

```text
0.137 0.95 2.47
285 4.0
```

El rizado es de 0,95 A (el 47 % de la corriente nominal, algo alto pero aceptable) y el pico, 2,47 A: la bobina tiene que aguantar al menos eso sin saturar, con margen. El problema es el condensador: con 0,3 Ω de ESR, el rizado de salida sería de unos 285 mV, casi el 9 % de 3,3 V. Hace falta un condensador de baja ESR (un polímero o varios cerámicos, capítulo 14). El diodo conduce `1 − D ≈ 86 %` del tiempo: lleva 1,72 A de media y disipa unos `1,72 · 0,45 ≈ 0,8 W`, que piden cobre en la placa; con un `D` tan pequeño, un buck síncrono tendría mucho mejor rendimiento. Y el tiempo encendido, `0,137 / 300 kHz ≈ 0,46 µs`, es corto pero todavía razonable para un MOSFET y su driver.
</details>
