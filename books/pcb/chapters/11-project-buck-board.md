# Proyecto de mesa: placa del buck de referencia

En *Electrónica de potencia* el buck de referencia (12 V a 5 V, 1 A, 100 kHz) se montó con cables y se simuló con unos pocos nanohenrios de lazo caliente que nadie había dibujado todavía. Aquí le vas a dar su placa: la etapa de potencia con el driver de lado alto del capítulo 8 de *Electrónica de potencia*, una entrada de PWM por un conector (el PWM lo genera el ATmega de otra placa, como en el capítulo 22 de *Electrónica de potencia*), la entrada de 12 V, la salida de 5 V, los divisores para que el ATmega mida las dos tensiones y puntos de medida para el osciloscopio.

Es el proyecto de la parte II, y usa todo lo que esta ha contado del cobre: los anchos y la resistencia de las pistas (capítulo 7), las capas y las vías (capítulo 8), el camino de vuelta por el plano de masa (capítulo 9) y dónde van los condensadores (capítulo 10). Recorrerás las etapas de cualquier placa: esquema, colocación, rutado, comprobaciones, salida a fabricación, montaje y medidas. El diseño completo está en `books/pcb/designs/buck/` y se genera con la herramienta del libro, la que se presentó al hablar de KiCad por dentro.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: cada decisión de esta placa sale de un capítulo anterior, y el ejercicio es tomarlas tú. Fabricarla es opcional; el diseño, las comprobaciones y las simulaciones se pueden hacer sin pedir ninguna placa. Si la montas: alimenta solo con una fuente de laboratorio de 12 V con **límite de corriente** (nada que se conecte a los 230 V de la red), no toques el MOSFET, el diodo, la bobina ni las resistencias de carga en funcionamiento ni recién apagado (las de carga pasan de 100 °C), y conecta la pinza de masa del osciloscopio solo a los puntos de masa de la placa: la lengüeta del MOSFET es el nodo de conmutación.

## Qué vas a construir

Una placa de dos capas de 55 × 40 mm con este esquema:

![Esquema de la placa. Arriba a la izquierda, la borna J1 de 12 V con tres condensadores a masa: C3, electrolítico de 100 µF, y C1 y C2, cerámicos de 22 µF. Los 12 V llegan a la fuente del MOSFET de canal P M1, IRF9540N, cuyo drenador es el nodo SW; de SW bajan el diodo D1, SS34, con el ánodo a masa, y sale la bobina L1 de 100 µH hasta la borna J2 de 5 V y 1 A, con C4, de 100 µF de polímero (OS-CON), a masa. La puerta de M1 la mueve el driver: la entrada PWM, pin 2 de J3, va por R1 de 1 kΩ en paralelo con C6 de 220 pF a la base del NPN Q1, con R3 de 10 kΩ de la base a masa; el colector de Q1 tira del nodo común de las bases de Q2 (NPN) y Q3 (PNP), que tiene R2 de 1 kΩ en 1206 hasta +12 V; Q2 tiene el colector en +12 V y Q3 en masa, y sus emisores unidos van por R4 de 10 Ω a la puerta. Abajo, dos divisores: R7 de 47 kΩ y R8 de 10 kΩ desde +12 V, con C8 de 1 nF, hasta J3-1 VIN_ADC; R5 y R6 de 10 kΩ desde los +5 V tomados en C4, con C7 de 1 nF, hasta J3-4 VOUT_ADC.](figures/11-buck-schematic.svg "El esquema de la placa: la etapa de potencia, el driver de lado alto y los divisores para el ADC")

El conector J3 lleva cuatro señales hacia la placa del ATmega: VIN_ADC, PWM, GND y VOUT_ADC. Para regenerar el diseño (esquema, placa, ERC, DRC con paridad, Gerber y taladros) en un ordenador con KiCad 10 y su Python:

```text
$ python3.14 tools/check_designs_kicad.py books/pcb/designs/buck
== buck: OK
```

Los ficheros que deja (`buck.kicad_pro`, `buck.kicad_sch`, `buck.kicad_pcb`) se abren en KiCad como cualquier proyecto. Las figuras de la placa de este capítulo se dibujan leyendo ese `.kicad_pcb`.

## Lo que necesitas

| Ref. | Componente | Encapsulado (huella de KiCad) |
|---|---|---|
| J1, J2 | Borna de tornillo de 2 polos, paso 5,08 mm | `TerminalBlock_Phoenix_MKDS-1,5-2-5.08` |
| C3 | 100 µF 25 V, electrolítico Panasonic EEU-FR1E101 | radial ø6,3 mm, paso 2,5 mm |
| C1, C2 | 22 µF 25 V X7R, Murata GRM32ER71E226K | 1210 |
| M1 | IRF9540N, MOSFET de canal P | TO-220 vertical |
| D1 | SS34, Schottky de 40 V y 3 A | SMA |
| L1 | 100 µH, Würth 7447709101 (WE-PD) | 12 × 12 mm (`L_Wuerth_WE-PD-Typ-LS`) |
| C4 | 100 µF 16 V de polímero, Panasonic OS-CON 16SVPT100M | SMD ø6,3 mm |
| Q1, Q2 / Q3 | MMBT3904 / MMBT3906 | SOT-23 |
| R4 | 10 Ω, 5 % | 0805 |
| R1, R2 | 1 kΩ (R2 en 1206, ¼ W) | 0805 y 1206 |
| R3, R5, R6, R8 | 10 kΩ, 1 % | 0805 |
| R7 | 47 kΩ, 1 % | 0805 |
| C6 / C7, C8 | 220 pF C0G / 1 nF X7R | 0805 |
| J3 | Tira de pines 1 × 4, paso 2,54 mm | THT |
| TP1–TP3 | Puntos de prueba (pads de 1,5 mm) | SMD |

La placa: dos capas, 1,6 mm de FR-4 y cobre de 35 µm, como en el capítulo 8. Los componentes son los del capítulo 14 de *Electrónica de potencia*, con dos cambios que se justifican en la etapa 1: los transistores del driver van en SOT-23 (las versiones de montaje superficial de los mismos transistores) y R4 sube de 4,7 a 10 Ω.

Instrumentos: fuente de laboratorio de 12 V con límite de corriente; generador de funciones con onda cuadrada de 0–5 V, 100 kHz y ciclo de trabajo ajustable al 43 % (o la placa del ATmega del capítulo 22 de *Electrónica de potencia*, con PB1 al pin 2 de J3 y la masa al 3); cargas de 10 Ω y 10 W (dos, que en paralelo dan los 5 Ω de 1 A); dos polímetros; osciloscopio de dos canales con sondas ×10 y su muelle de masa; y, si lo tienes, un termómetro de contacto o de infrarrojos.

## Las medidas esperadas

Los divisores del ADC, con los códigos del ATmega con AVCC = 5 V (como en el capítulo 22 de *Electrónica de potencia*), sus polos y lo que debe marcar el óhmetro antes de alimentar:

```python
import math

AVCC = 5.0

def codigo(v):                               # el ADC del ATmega: 1024 escalones de AVCC
    return int(v / AVCC * 1024)

def polo(r1, r2, c):                         # Thévenin del divisor contra su condensador
    return 1 / (2 * math.pi * (r1 * r2 / (r1 + r2)) * c)

v_out_adc = 5.0 * 10 / (10 + 10)             # R5 y R6
v_in_adc = 12.0 * 10 / (47 + 10)             # R7 y R8
print(v_out_adc, codigo(v_out_adc))  # => 2.5 512
print(round(v_in_adc, 3), codigo(v_in_adc))  # => 2.105 431
print(round(polo(10e3, 10e3, 1e-9) / 1e3, 1), round(polo(47e3, 10e3, 1e-9) / 1e3, 1))  # => 31.8 19.3
print(47 + 10, 10 + 10)  # => 57 20
```

El resto sale de simular la placa entera: el driver del capítulo 8 de *Electrónica de potencia*, el MOSFET con las inductancias de su encapsulado (4,5 nH en el drenador y 7,5 nH en la fuente, típicas según la hoja de datos de Infineon del IRF9540N), el lazo caliente de esta placa (6,5 nH, que calcularás en la etapa 2), los cerámicos con la capacidad que les queda a 12 V (9,2 µF de los 22, capítulo 14 de *Electrónica de potencia*), la bobina con su resistencia de 100 mΩ y el polímero con sus 24 mΩ de ESR según sus hojas de datos, y un cable de alimentación de 1 µH. Primero, los modelos del libro, idénticos a los de *Electrónica de potencia*:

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

La placa, como subcircuito, para usarla en todas las simulaciones del capítulo. `rg` es R4, `lp` la inductancia de cada mitad del lazo caliente que pone el cobre y `rcarga` la carga:

```spice
* archivo: placa.cir
* La placa del buck: driver, MOSFET, diodo, filtro, divisores y lo que añaden encapsulados y cobre.
.subckt PLACA pwm f out params: rg=10 lp=3.25n rcarga=5
Lcable f f1 1u
Rcable f1 vin 50m
C3 vin c3 100u
RC3 c3 0 130m
C1 vin c1 9.2u
RC1 c1 0 5m
C2 vin c2 9.2u
RC2 c2 0 5m
R1 pwm b1 1k
C6 pwm b1 220p
R3 b1 0 10k
Q1 n b1 0 Q2N3904
R2 vin n 1k
Q2 vin n gdrv Q2N3904
VQ3 q3c 0 0
Q3 q3c n gdrv Q2N3906
R4 gdrv g {rg}
Vm vin s0 0
Ls s0 s 7.5n
M1 d g s MIRF9540N
Ld d sw1 4.5n
Lpcb1 sw1 sw {lp}
D1 a sw DSS34
Lpcb2 a 0 {lp}
L1 sw x 100u
RL1 x out 100m
C4 out c4 100u
RC4 c4 0 24m
Rcarga out 0 {rcarga}
R7 vin vin_adc 47k
R8 vin_adc 0 10k
C8 vin_adc 0 1n
R5 out vout_adc 10k
R6 vout_adc 0 10k
C7 vout_adc 0 1n
.ends PLACA
```

Y la simulación con el PWM del 43 % y la carga de 5 Ω, ya en régimen (de 2,9 a 3 ms):

```spice
La placa del buck: medidas esperadas con 1 A
.include potencia.lib
.include placa.cir
Vfuente f 0 12
Vpwm pwm 0 pulse(0 5 0 10n 10n 4.3u 10u)
X1 pwm f out PLACA
.control
tran 1n 3m 2.9m 1n
let pm1 = (v(x1.s) - v(x1.d)) * i(v.x1.vm)
meas tran vo avg v(out) from=2.9m to=3m
meas tran rizado pp v(out) from=2.9m to=3m
meas tran rizado_in pp v(x1.vin) from=2.9m to=3m
meas tran gmin min v(x1.g) from=2.9m to=3m
meas tran sw_max max v(x1.sw) from=2.9m to=3m
meas tran sw_min min v(x1.sw) from=2.9m to=3m
meas tran tpwm when v(pwm)=2.5 fall=1 from=2.95m
meas tran tsw when v(x1.sw)=6 fall=1 from=2.95m
meas tran ient avg i(Vfuente) from=2.9m to=3m
meas tran pm avg pm1 from=2.9m to=3m
let vgs_on = gmin - 12
let retardo = tsw - tpwm
let iin = -ient
let eta = vo*vo/5/(12*iin)
print vo  $ => 5,00 V
print rizado  $ => 8,8 mV ±3 %
print rizado_in  $ => 108 mV ±3 %
print vgs_on  $ => -11,90 V
print sw_max  $ => 16,1 V ±2 %
print sw_min  $ => -0,89 V ±3 %
print retardo  $ => 172 ns ±5 %
print iin  $ => 0,457 A
print eta  $ => 0,911
print pm  $ => 0,073 W ±5 %
.endc
.end
```

| Medida | Dónde | Valor esperado | Margen razonable |
|---|---|---|---|
| Resistencia +12 V–GND, sin alimentar | J1 | sube hasta 57 kΩ | 55–60 kΩ al terminar de cargar C3 |
| Resistencia +5 V–GND (roja en +5 V) | J2, sin carga | 20 kΩ | 19,5–20,5 kΩ |
| Corriente sin PWM, sin carga | fuente | 0,21 mA | menos de 1 mA |
| VIN_ADC sin PWM | J3-1 | 2,105 V | ±1,5 % |
| Salida con 5 Ω | TP2–TP3 | 5,00 V | 4,8–5,2 V (en lazo abierto depende del ciclo de trabajo exacto del generador) |
| VOUT_ADC | J3-4 | la mitad de la salida | ±1 % |
| Rizado de salida | TP2–TP3, con el muelle | 8,8 mV pico a pico | 6–15 mV sin contar las agujas de los flancos |
| Rizado de entrada | C1 | 108 mV pico a pico | ±20 % (la capacidad real de C1 y C2) |
| V_GS de M1 encendido | puerta menos fuente | −11,9 V | ±0,3 V |
| Pico y valle de SW | drenador de M1–TP1, con el muelle | 16,1 V y −0,9 V | 14–18 V y −0,6 a −1,5 V (los modelos son aproximados) |
| Retardo del apagado | PWM a SW | 172 ns | 100–300 ns |
| Corriente de entrada | fuente | 0,46 A | 0,44–0,49 A |
| Rendimiento | P_sal / P_ent | 91 % | 88–93 % |

El pico de SW y el retardo dependen de las capacidades internas de M1 y de cuánto cobre y cuánta pata hay en el lazo: son los valores con más incertidumbre de la tabla, porque el modelo del libro es aproximado. Lo que sí debe salir es el orden de magnitud y, sobre todo, la comparación de la etapa 2.

## Etapa 1: el esquema

Copia el esquema del capítulo 8 de *Electrónica de potencia* y piensa en lo que cambia al pasar de los cables a una placa que recibe el PWM por un conector:

- **El conector puede estar suelto.** Si el cable de J3 se desconecta con la placa alimentada, la entrada PWM queda al aire. R3, de 10 kΩ de la base de Q1 a masa, apaga Q1; R2 sube el nodo de las bases a 12 V, Q2 lleva la puerta a 12 V y M1 se queda apagado. La placa sin PWM no hace nada, que es lo que quieres.
- **R2 se calienta.** Cuando Q1 conduce, R2 tiene los 12 V encima. Si el firmware se cuelga con el PWM en alto, conduce siempre.
- **El driver tiene que aguantar su pico de corriente.** Al cambiar de transistores de patas (TO-92) a SOT-23, mira la corriente de pico que admiten, no solo la continua.
- **Masa al lado del PWM.** En J3, el pin de masa va junto al del PWM: la corriente de los flancos vuelve por el cable de al lado (capítulo 9), y el cable plano de cuatro hilos no forma un lazo grande.

La potencia de R2, con el ciclo de trabajo del 43 % a 12 V, con 14 V de entrada (que necesita un 36 %) y con el PWM colgado en alto:

```python
def p_r2(v_in, d, r=1e3):
    return v_in**2 / r * d                 # R2 solo tiene tensión mientras Q1 conduce

print(round(p_r2(12, 0.43) * 1e3), round(p_r2(14, 0.36) * 1e3), round(p_r2(12, 1.0) * 1e3))  # => 62 71 144
```

144 mW es más de lo que admite una resistencia 0805 de uso general (⅛ W, 125 mW a 70 °C, según la hoja de la serie RC de Yageo); una 1206 admite ¼ W. Por eso R2 es la única 1206 de la placa.

<details class="ej" markdown="1">
<summary>Pista: ¿cuánta corriente de pico da Q3 y qué dice su hoja?</summary>

Q3 descarga la puerta de M1 a través de R4, así que su pico de corriente es, como mucho, 12 V partido por R4 y lo que añada el propio Q3; con 4,7 Ω, más de un amperio. La hoja de datos de onsemi del MMBT3906 (SOT-23) da 200 mA de colector en continua y 800 mA de pico, con la curva de área de operación segura como referencia. Simula el driver con tres valores de R4 y compáralos con esos 800 mA.
</details>

La simulación de tres placas a la vez, con R4 de 4,7, 10 y 15 Ω:

```spice
Tres resistencias de puerta: pico de corriente de Q3 y pico del nodo SW
.include potencia.lib
.include placa.cir
Vfuente f 0 12
Vpwm pwm 0 pulse(0 5 0 10n 10n 4.3u 10u)
Xa pwm f oa PLACA rg=4.7
Xb pwm f ob PLACA rg=10
Xc pwm f oc PLACA rg=15
.control
tran 1n 2m 1.95m 1n
meas tran iq3_a max i(v.xa.vq3) from=1.95m to=2m
meas tran iq3_b max i(v.xb.vq3) from=1.95m to=2m
meas tran iq3_c max i(v.xc.vq3) from=1.95m to=2m
meas tran sw_a max v(xa.sw) from=1.95m to=2m
meas tran sw_b max v(xb.sw) from=1.95m to=2m
meas tran sw_c max v(xc.sw) from=1.95m to=2m
print iq3_a  $ => 1,02 A ±3 %
print iq3_b  $ => 0,67 A ±3 %
print iq3_c  $ => 0,51 A ±3 %
print sw_a  $ => 18,1 V ±2 %
print sw_b  $ => 16,2 V ±2 %
print sw_c  $ => 15,1 V ±2 %
.endc
.end
```

Con 4,7 Ω, Q3 pasa de 1 A: por encima de su pico. Con 10 Ω se queda en unos 0,67 A, y de regalo el pico de SW baja dos voltios, porque el MOSFET se apaga algo más despacio y el `di/dt` en el lazo es menor. Con 15 Ω bajaría más, a cambio de un apagado más lento y más pérdidas de conmutación. R4 = 10 Ω es el compromiso; en el diseño es una línea de la lista de componentes de `build.py`, con su símbolo, su valor, su huella, su posición en el esquema y la red de cada pin:

```py
("R4", "Device:R", "10", R0805, (62, 34), 90, [("1", "GDRV", -3, 0), ("2", "GATE", 3, 0)]),
```

El resto del esquema, sin sorpresas: los divisores del capítulo 22 de *Electrónica de potencia* (el de la salida, tomado en C4, no a mitad de la pista), cada uno con 1 nF a masa (el del de entrada lo sugería ya una pista de ese capítulo: su resistencia de Thévenin pasa de los 10 kΩ que recomienda la hoja del ATmega), los PWR_FLAG en J1 y J2 para que el ERC sepa de dónde vienen las alimentaciones, y tres puntos de prueba: dos de masa (TP1 junto al MOSFET, TP3 junto a C4) y uno de salida (TP2).

## Etapa 2: la colocación

La colocación decide casi todo en un convertidor, y el orden es siempre el mismo: primero el lazo caliente, luego el de salida, luego lo demás.

El **lazo caliente** es el que recorre C1 (y C2), M1 y D1 (capítulo 26 de *Electrónica de potencia*): por él pasa toda la corriente que se conmuta en cada flanco. En la placa, M1 va de pie con las patas en fila (de arriba abajo: fuente, drenador, puerta), C1 y C2 a su derecha con un pad en la zona de 12 V y el otro en una isla de masa, y D1 justo debajo de C1, con el cátodo en la isla de SW y el ánodo en la misma isla de masa. El recorrido de la corriente es un rectángulo de unos 7,6 × 3,6 mm:

![Vista desde arriba de la placa, con el cobre de la cara superior en un tono pálido para que destaquen dos recorridos. En azul y continuo, el lazo caliente: sale de C1, pasa por la pata de fuente de M1, baja a la de drenador, cruza al cátodo de D1 y vuelve por el ánodo de D1 y la isla de masa a C1; es un rectángulo pequeño, de unos 7,6 por 3,6 mm, entre M1, C1 y D1. En negro y discontinuo, el lazo de salida: del nodo SW baja por la bobina L1, sigue hasta C4 y vuelve por el plano de masa de la cara de abajo hasta el diodo. A la izquierda, la borna J1 y C3; a la derecha, J2; abajo, el driver y los divisores con el conector J3.](figures/11-hot-loop.svg "Los dos lazos de corriente de la placa: el caliente, mínimo, y el de salida")

¿Cuánta inductancia es eso? Con la fórmula de Grover para un rectángulo de hilo, y con el plano de masa de la otra cara actuando como espejo (capítulo 9): un lazo imagen a dos veces la distancia al plano, recorrido en sentido contrario, que le resta su inductancia mutua. Las zonas del lazo tienen 1,6 mm de ancho útil, y una tira plana se comporta como un hilo de radio un cuarto de su ancho:

```python
import math

MU0 = 4e-7 * math.pi

def l_rect(a, b, r):                       # rectángulo de hilo de radio r (Grover)
    d = math.hypot(a, b)
    return MU0 / math.pi * (a * math.log(2 * a / r) + b * math.log(2 * b / r)
                            - a * math.log((a + d) / b) - b * math.log((b + d) / a)
                            + 2 * d - 2 * (a + b))

def m_par(l, d):                           # mutua de dos hilos paralelos de longitud l
    return MU0 / (2 * math.pi) * (l * math.asinh(l / d) - math.hypot(l, d) + d)

def m_rect(a, b, d):                       # mutua de dos rectángulos iguales separados d
    return (2 * (m_par(a, d) - m_par(a, math.hypot(d, b)))
            + 2 * (m_par(b, d) - m_par(b, math.hypot(d, a))))

a, b = 7.6e-3, 3.6e-3
propia = l_rect(a, b, 0.4e-3)              # 1,6 mm de ancho: radio equivalente de 0,4 mm
imagen = m_rect(a, b, 2 * 1.53e-3)         # el plano está a 1,53 mm, debajo del FR-4
print(round(propia * 1e9, 2), round(imagen * 1e9, 2), round((propia - imagen) * 1e9, 2))  # => 7.79 1.28 6.51
print(round(l_rect(30e-3, 8e-3, 0.25e-3) * 1e9, 1))  # => 48.3
```

Unos 6,5 nH de cobre, que la simulación reparte en dos mitades de 3,25 nH. La segunda cifra es la misma cuenta para un lazo de 30 × 8 mm con pistas de 1 mm: lo que tendrías con los cerámicos a 3 cm, junto al conector de entrada, «porque ahí es donde llega la alimentación». Fíjate también en lo que no depende de ti: el encapsulado TO-220 pone 4,5 + 7,5 = 12 nH, según la hoja de Infineon (medidos a 6 mm del cuerpo). En esta placa el encapsulado pesa ya más que el cobre.

Las dos placas, la buena y la de los cerámicos lejos, con el mismo driver:

```spice
La misma placa con el lazo caliente compacto y con los condensadores a 3 cm
.include potencia.lib
.include placa.cir
Vfuente f 0 12
Vpwm pwm 0 pulse(0 5 0 10n 10n 4.3u 10u)
Xbuena pwm f o1 PLACA
Xlejos pwm f o2 PLACA lp=24n
.control
tran 1n 3m 2.9m 1n
meas tran pico_placa max v(xbuena.sw) from=2.9m to=3m
meas tran valle_placa min v(xbuena.sw) from=2.9m to=3m
meas tran pico_lejos max v(xlejos.sw) from=2.9m to=3m
meas tran valle_lejos min v(xlejos.sw) from=2.9m to=3m
print pico_placa  $ => 16,1 V ±2 %
print valle_placa  $ => -0,89 V ±3 %
print pico_lejos  $ => 22,6 V ±2 %
print valle_lejos  $ => -3,04 V ±3 %
.endc
.end
```

Seis voltios más de pico y un valle tres veces más hondo, con oscilaciones que salen por los cables como interferencias (capítulo 17). Con un IRF9540N de 100 V no se rompe nada, pero la diferencia es solo de dónde pusiste dos condensadores.

Después del lazo caliente, lo demás:

- **L1 y C4** a la derecha, en fila con J2, y el lazo de salida cerrándose por el plano de abajo. La hoja de datos de Würth de la 7447709101 pide expresamente que no haya vías ni pistas sensibles debajo de la bobina: debajo solo hay parte de la isla de SW, que es de la propia bobina, y el plano entero.
- **El driver**, pegado a la puerta de M1: R4 justo debajo de la pata de puerta, Q2 y Q3 debajo de R4. El lazo de la puerta (Q3, R4, puerta, fuente de M1 y vuelta por los 12 V) lleva picos de 0,67 A en cada flanco; tiene que ser corto por la misma razón que el caliente.
- **J1 y C3** arriba a la izquierda: C3 es el depósito para el cable de alimentación; los cerámicos que importan para los flancos son C1 y C2.
- **Lo tranquilo**, en la esquina de abajo a la izquierda y abajo en el centro: los divisores y J3, lejos de SW.

<details class="ej" markdown="1">
<summary>Pista: la lengüeta de M1</summary>

En el TO-220 la lengüeta metálica está unida al drenador (pin 2, según la hoja de datos), es decir, al nodo SW: una placa de metal que salta 12 V cien mil veces por segundo. No la acerques a pistas de medida y, si algún día le pones un disipador, que esté aislado o que no toque nada unido a masa. Ponerlo de pie, con la lengüeta hacia el borde y no hacia el driver, le da además un poco de aire.
</details>

## Etapa 3: el rutado

Con la colocación hecha, la corriente fuerte va por **zonas** de la cara de arriba, no por pistas: +12 V, SW, la isla de masa del lazo caliente y +5 V. La cara de abajo es un plano de masa entero, sin cortes (capítulo 9). ¿Hace falta tanto cobre para 1 A? Por calor, no:

```python
def ancho_ipc(i, dt, oz=1.0):              # IPC-2221, capa exterior, en mm
    area_mils2 = (i / (0.048 * dt**0.44)) ** (1 / 0.725)
    return area_mils2 / (oz * 1.378) * 0.0254

r_cuadro = 1.72e-8 / 35e-6                 # resistencia por cuadrado del cobre de 35 µm
cuadros = 16 / 5.6                         # la zona de +5 V: 16 mm de largo y 5,6 de ancho
print(round(ancho_ipc(1.2, 10), 2), round(r_cuadro * 1e3, 3))  # => 0.39 0.491
print(round(cuadros * r_cuadro * 1e3, 2))  # => 1.4
```

Bastaría con 0,4 mm (capítulo 7, con un 20 % de margen sobre 1 A y 10 °C de subida), y la zona de salida pierde 1,4 mV con 1 A. Las zonas no se ponen por la resistencia: se ponen por la **inductancia** (un conductor ancho tiene menos, capítulo 9) y porque pegan los pads del lazo caliente unos a otros sin pistas de por medio. Por eso, además, se unen a sus pads **sin alivios térmicos**: un alivio son cuatro radios finos y añadiría nanohenrios justo donde no los quieres. Cuesta algo más soldar (el cobre se lleva el calor, como se ve en el capítulo 19), y en esta placa se acepta. En `build.py`:

```py
def full_zone(pcb: Board, net: str, corners: list[tuple[float, float]], priority: int) -> None:
    """Zona de la cara de arriba unida a sus pads sin alivios térmicos: menos inductancia."""
    zone = pcb.zone(net, "F.Cu", corners, priority=priority)
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
```

La zona de SW es la excepción a «cuanto más cobre, mejor»: es el nodo que salta de −0,9 a 16 V en nanosegundos, y cada milímetro cuadrado es un condensador hacia el plano de abajo y una antena (capítulo 17). Su contorno llega solo de la pata de drenador al cátodo de D1 y al pad de L1. Cuánto es eso, y qué pasaría si una pista de medida de 0,3 mm le pasara 10 mm por encima (no pasa: todas van lejos):

```python
EPS0 = 8.854e-12

def area(puntos):                          # fórmula del área de Gauss (de la lazada)
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2)
                   in zip(puntos, puntos[1:] + puntos[:1]))) / 2

sw = [(116.9, 113.3), (123.0, 113.3), (123.0, 116.8), (124.3, 119.8),
      (124.3, 126.1), (121.0, 126.1), (121.0, 117.5), (119.9, 116.0), (116.9, 116.0)]
c_plano = EPS0 * 4.5 * area(sw) * 1e-6 / 1.53e-3
c_pista = EPS0 * 4.5 * 0.3e-3 * 10e-3 / 1.53e-3
print(round(area(sw), 1), round(c_plano * 1e12, 2), round(c_pista * 1e12, 3))  # => 47.6 1.24 0.078
print(round(16 * c_pista / (c_pista + 1e-9) * 1e3, 2))  # => 1.25
```

Una pista de medida que pasara por encima del nodo SW recibiría su salto de 16 V a través de 0,078 pF; contra el condensador de 1 nF de su divisor, eso son 1,25 mV, por debajo del escalón del ADC (5 V / 1024 = 4,9 mV). Sin el condensador, la pista se quedaría sola contra la entrada del ADC y sus pocos picofaradios, y el salto llegaría casi entero. El condensador de 1 nF no solo filtra: es lo que hace inofensivas las capacidades que no dibujas.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la isla de masa del lazo caliente no está unida al plano por todas partes?</summary>

La corriente del lazo caliente tiene que cerrarse arriba, por la isla, entre los negativos de C1 y C2 y el ánodo de D1, sin pasar por el plano. La isla se une al plano en un solo sitio, con seis vías juntas al lado de D1 y C1 (en paralelo dividen la resistencia por seis y, como están separadas unos 2 mm, buena parte de la inductancia, capítulo 8). Así, los pulsos del lazo caliente no recorren el plano de abajo por debajo de los divisores, y la masa de la parte tranquila (las vías de R6, R8, C7 y C8, y el pin de masa de J3, que es de patas y toca el plano directamente) no está en el camino de la corriente de potencia. Es la regla del capítulo 26 de *Electrónica de potencia* y del capítulo 9.
</details>

Las **medidas** se rutan como conexiones Kelvin (capítulo 7): la del divisor de salida sale del pad positivo de C4 por una pista propia de 0,3 mm, pasa por TP2 y llega a R5; la de entrada sale de la zona de 12 V junto a J1, donde no hay pulsos fuertes. Ninguna de las dos cruza por encima de SW ni de la isla del lazo caliente. Los 12 V del driver llegan con una pista de 0,6 mm desde la zona de entrada hasta el colector de Q2 y el PWM sube de J3 a R1 por la cara de arriba, sin vías: las 16 vías de la placa son todas de masa. La placa terminada:

![La placa terminada vista desde arriba, de 55 por 40 mm. El cobre de la cara superior, en amarillo; el plano de masa de la cara inferior, que ocupa toda la placa, en azul claro de fondo. Arriba a la izquierda, la borna J1 de 12 V y debajo C3; ambas sobre una zona grande de 12 V que llega hasta la pata de fuente de M1, de pie en el centro, y hasta los pads izquierdos de C2 y C1. A la derecha de M1, una isla de masa que recoge los pads derechos de C2 y C1 y el ánodo de D1, con seis vías a su derecha. La isla de SW, pequeña, une el drenador de M1, el cátodo de D1 y el pad izquierdo de la bobina L1, que ocupa el centro de la mitad inferior. A la derecha, C4 sobre la zona de 5 V, que llega hasta la borna J2; junto a ellos, TP2 y TP3. Debajo de M1, R4 y los transistores Q2 y Q3; a la izquierda, Q1, R1, C6, R3 y R2. En la esquina inferior izquierda, el divisor R7, R8 y C8; abajo en el centro, R6, R5 y C7, y el conector J3 de cuatro pines, rotulado VIN PWM GND VOUT. Una pista fina sale de C4, pasa por TP2 y llega a R5.](figures/11-buck-board.svg "La placa del buck dibujada desde su .kicad_pcb")

## Etapa 4: las comprobaciones

El ERC y el DRC con paridad, en KiCad 10.0.9, sobre los ficheros generados:

```text
$ kicad-cli sch erc -o erc.rpt buck.kicad_sch
Encontradas 0 infracciones
Informe de ERC guardado a erc.rpt
$ kicad-cli pcb drc --schematic-parity --refill-zones -o drc.rpt buck.kicad_pcb
Encontradas 0 infracciones
Se encontraron 0 elementos no conectados
Se encontraron 0 problemas de paridad con el esquema
Informe de DRC guardado a drc.rpt
```

`--refill-zones` importa en esta placa: casi todo el cobre son zonas, y sin volver a rellenarlas el DRC juzgaría el relleno guardado en el fichero. El informe del DRC lo confirma:

```text
** Found 0 DRC violations **

** Found 0 unconnected pads **

** Found 0 Footprint errors **
```

Cero no quiere decir «buena placa»: el DRC no sabe qué es un lazo caliente, y la versión con los cerámicos a 3 cm pasaría igual de limpia. Lo que sí atrapa son los descuidos de la colocación. Una versión en la que acerqué la bobina 2,5 mm al MOSFET, para «compactar», da diez infracciones; las primeras:

```text
** Found 10 DRC violations **
[courtyards_overlap]: Courtyards overlap
    Rule: board setup constraints courtyard; error
    @(118.0000 mm, 117.0000 mm): Footprint M1
    @(125.1000 mm, 123.2000 mm): Footprint L1
[pth_inside_courtyard]: PTH inside courtyard
    Local override; error
    @(118.0000 mm, 117.0000 mm): PTH pad 1 [/GATE] of M1
    @(125.1000 mm, 123.2000 mm): Footprint L1
[shorting_items]: Items shorting two nets (nets /SW and /GATE)
    Local override; error
    @(120.1500 mm, 123.2000 mm): Pad 1 [/SW] of L1 on F.Cu
    @(118.0000 mm, 120.6875 mm): Pad 2 [/GATE] of R4 on F.Cu
```

El pad de la bobina acaba encima de R4: SW cortocircuitado con la puerta. El *courtyard* de L1 (el contorno que la huella reserva para el cuerpo y el montaje, que se vio al hablar de huellas) ya avisaba antes del cortocircuito.

<details class="ej" markdown="1">
<summary>Pista: lo que el DRC no mira y tú sí</summary>

Antes de dar la placa por buena, repasa a mano: el lazo caliente (¿C1, M1 y D1 juntos, sin vías en medio?), la isla de SW (¿solo lo imprescindible?), las vías de la isla de masa (¿juntas, al lado de D1?), las pistas de medida (¿salen de C4 y de la zona de entrada, lejos de SW?), la polaridad de C3, C4 y D1 en la serigrafía y que el orden de las patas de M1 sea el de la hoja (puerta, drenador, fuente).
</details>

## Etapa 5: la salida a fabricación

Los ficheros que pide un fabricante (como se vio al hablar de la fabricación) salen con `kicad-cli`, otra vez de KiCad 10.0.9: las capas de cobre, máscara, serigrafía, pasta y contorno, y los taladros:

```text
$ kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts -o fab/ buck.kicad_pcb
Trazado a 'fab/buck-F_Cu.gtl'.
Trazado a 'fab/buck-B_Cu.gbl'.
Trazado a 'fab/buck-F_Paste.gtp'.
Trazado a 'fab/buck-F_Silkscreen.gto'.
Trazado a 'fab/buck-B_Silkscreen.gbo'.
Trazado a 'fab/buck-F_Mask.gts'.
Trazado a 'fab/buck-B_Mask.gbs'.
Trazado a 'fab/buck-Edge_Cuts.gm1'.
$ kicad-cli pcb export drill -o fab/ buck.kicad_pcb
Archivo 'fab/buck.drl' creado
Listo.
```

Además de esos ocho Gerber y del taladro, KiCad deja `buck-job.gbrjob`, el fichero de trabajo que describe el conjunto. El fichero de taladros declara cinco brocas:

```text
T1C0.400
T2C0.800
T3C1.000
T4C1.100
T5C1.300
```

0,4 mm para las 16 vías de masa, 0,8 para C3, 1,0 para J3, 1,1 para las patas de M1 y 1,3 para las bornas. Comprueba que todas caben en las reglas del fabricante que elijas y que la pasta (`F_Paste`) solo tiene las aberturas de los componentes SMD: las patas de M1, J1, J2, C3 y J3 se sueldan a mano.

## Etapa 6: montaje y medidas

Si la fabricas, móntala de lo más bajo a lo más alto, como en el capítulo sobre montaje SMD: primero los SOT-23 y las 0805 del driver y los divisores; luego C1, C2 y D1, que están sobre zonas con conexión maciza y necesitan más calor (punta ancha o aire caliente); luego C4 y L1, la pieza con más masa térmica; y al final lo de patas: J3, C3, M1, J1 y J2. Antes de soldar, comprueba la polaridad de C3 (el «+» de la serigrafía), de C4 y de D1 (la banda del cátodo, hacia M1).

El encendido, por etapas, como en el capítulo sobre la primera prueba de una placa:

1. **Sin alimentar**, el óhmetro entre +12 V y masa sube mientras se carga C3 y se queda en unos 57 kΩ (el divisor R7 + R8); entre +5 V y masa, con la punta roja en +5 V, 20 kΩ. Si marca unos ohmios, hay un corto: no sigas.
2. **12 V sin PWM y sin carga**, con el límite de la fuente en 100 mA. La simulación de la placa con el conector J3 suelto (100 MΩ a masa en la entrada PWM):

```spice
La placa con 12 V y el conector del PWM suelto
.include potencia.lib
.include placa.cir
Vfuente f 0 12
Rsuelto pwm 0 100meg
X1 pwm f out PLACA
.control
op
let ient = -i(Vfuente)
let vgs = v(x1.g) - v(x1.s)
print ient  $ => 0,2105 mA
print vgs  $ => 0 V ±0,01
print v(out)  $ => 0 V ±0,001
print v(x1.vin_adc)  $ => 2,105 V
.endc
.end
```

   La fuente debe dar unos 0,21 mA (lo que se lleva el divisor de entrada), la puerta de M1 debe estar a la misma tensión que su fuente y la salida a 0 V. Si la salida sube con el PWM desconectado, M1 conduce: mira R3, Q1 y Q2.

3. **PWM y 10 Ω.** Sube el límite a 1 A, conecta el generador (o la placa del ATmega) y una sola carga de 10 Ω. La salida debe estar cerca de 5 V; si no, apaga y busca antes de seguir.
4. **PWM y 5 Ω.** Con las dos cargas en paralelo, toma las medidas de la tabla. Para el rizado de salida y para el nodo SW quita la pinza larga de la sonda y usa el muelle de masa: punta en TP2 y muelle en TP3 (están a 3,5 mm), o punta en la pata de drenador de M1 y muelle en TP1. El lazo de la pinza de 15 cm recogería el campo del lazo caliente y te enseñaría agujas que no están en la placa (capítulo 26 de *Electrónica de potencia*). Para V_GS, una sonda en la puerta y otra en la fuente de M1, y la resta en el osciloscopio.

La simulación da unos 73 mW en M1: con los 62 °C/W del TO-220 sin disipador (hoja de Infineon), unos 5 °C sobre el ambiente. D1 se calienta más (capítulo 14 de *Electrónica de potencia*: unos 58 °C con 40 °C de ambiente, sobre la isla de cobre de 14 × 14 mm que usa la hoja de onsemi). Aquí su ánodo está sobre la isla de masa, más pequeña por arriba pero unida al plano entero por seis vías; no tengo una cifra comprobada para este cobre, así que tómala como algo que vas a ver tú: debe quedarse tibio, no quemar.

## Avería

Montas una placa, conectas 12 V, el PWM al 43 % y la carga de 10 Ω, y la salida marca **8,8 V**. La fuente da **0,77 A** en lugar de algo menos de un cuarto de amperio, y al cabo de un minuto M1 quema al tocarlo. En el osciloscopio, la puerta de M1 no tiene flancos: sube y baja en rampas lentas, entre unos 2,4 y 10,1 V, en lugar de saltar entre unos 0 y 12 V. El PWM que llega a J3 está bien, y el colector de Q1 también tiene flancos limpios. ¿Qué componente está mal y por qué la salida sube en lugar de bajar?

<details class="ej" markdown="1">
<summary>Solución</summary>

Si el colector de Q1 tiene flancos limpios y la puerta no, el problema está entre los dos: Q2, Q3 o R4. Unas rampas lentas que no llegan a los extremos son una constante de tiempo RC demasiado grande: R4 contra la capacidad de puerta de M1 (más de un nanofaradio, y su carga total de puerta, hasta 97 nC según la hoja). Mide R4 sin alimentar: **1 kΩ**. Alguien montó una 0805 del carrete de «102» (1 kΩ) en lugar de «100» (10 Ω).

La simulación, con la placa sana y la averiada a la vez y la carga de 10 Ω:

```spice
Averia: R4 de 1 kilohmio frente a la de 10 ohmios, con 10 ohmios de carga
.include potencia.lib
.include placa.cir
Vfuente f 0 12
Vpwm pwm 0 pulse(0 5 0 10n 10n 4.3u 10u)
Xsana pwm f o1 PLACA rcarga=10
Xmal pwm f o2 PLACA rg=1k rcarga=10
.control
tran 1n 3m 2.9m 1n
let pm1 = (v(xmal.s) - v(xmal.d)) * i(v.xmal.vm)
meas tran vo_sana avg v(o1) from=2.9m to=3m
meas tran vo_mal avg v(o2) from=2.9m to=3m
meas tran gmin min v(xmal.g) from=2.9m to=3m
meas tran gmax max v(xmal.g) from=2.9m to=3m
meas tran tpwm when v(pwm)=2.5 fall=1 from=2.95m
meas tran tsw when v(xmal.sw)=6 fall=1 from=2.95m
meas tran pm avg pm1 from=2.9m to=3m
let retardo = tsw - tpwm
print vo_sana  $ => 5,0 V ±3 %
print vo_mal  $ => 8,84 V
print gmin  $ => 2,40 V ±2 %
print gmax  $ => 10,10 V
print retardo  $ => 3,95 µs ±2 %
print pm  $ => 1,23 W ±3 %
.endc
.end
```

El apagado tarda casi 4 µs en lugar de 172 ns: M1 sigue conduciendo mucho después de que el PWM haya bajado, así que el ciclo de trabajo efectivo pasa del 43 % a más del 80 %, y en lazo abierto la salida sube hacia los 12 V. Mientras tanto, M1 pasa cada flanco en la zona lineal, con tensión y corriente a la vez: 1,2 W, que con 62 °C/W son más de 70 °C sobre el ambiente. Con la carga de 5 Ω sería peor, y la fuente llegaría a su límite de 1 A. Con el ATmega cerrando el lazo (capítulo 22 de *Electrónica de potencia*), el firmware bajaría el ciclo de trabajo y la salida podría parecer correcta, pero M1 seguiría calentándose: una avería que la tensión de salida esconde y el termómetro no.

Cambia R4 por una de 10 Ω y comprueba en la puerta los flancos de 0 a 12 V.
</details>

## Para ir más allá

- **Medir la corriente.** Añade el shunt de 0,1 Ω del capítulo 22 de *Electrónica de potencia* en el retorno de la carga, con su salida por un quinto pin de J3. Rútalo con conexión Kelvin (capítulo 7): las dos pistas de medida salen de los extremos del shunt, no de las zonas, y van juntas hasta el conector.
- **Un MOSFET de montaje superficial.** Infineon tiene el IRF9540NS en D2PAK, el mismo chip con la lengüeta soldada a la placa: menos inductancia de encapsulado que los 12 nH del TO-220 y el calor a una zona de cobre (capítulo 19). Comprueba antes su disponibilidad, que varía entre distribuidores, y rehaz el lazo caliente alrededor de la huella nueva.
- **Un amortiguador RC.** Deja huella para una resistencia y un condensador en serie en paralelo con D1, junto a él, como el del capítulo 26 de *Electrónica de potencia*. Sin montar no estorba; montado, amortigua el valle y la oscilación de SW.
- **Cuatro capas.** Con un plano de masa justo debajo de la cara de arriba (a 0,2 mm en lugar de 1,53, capítulo 8), repite el cálculo del lazo imagen: la inductancia del lazo caliente baja mucho más.

## Solución

<details class="ej" markdown="1">
<summary>Las decisiones de la placa, una a una</summary>

**Esquema.** El del capítulo 8 de *Electrónica de potencia* con tres cambios: transistores en SOT-23 (MMBT3904 y MMBT3906; patillas 1 base, 2 emisor y 3 colector, según la hoja de onsemi), R4 de 10 Ω para que el pico de Q3 se quede en 0,67 A, y R2 en 1206 porque con el PWM colgado disipa 144 mW. R3 deja M1 apagado con el conector suelto, y el nanofaradio de cada divisor hace que el ADC vea una fuente de baja impedancia en alta frecuencia.

**Colocación.** El lazo caliente primero: 7,6 × 3,6 mm y unos 6,5 nH de cobre, frente a 48 nH con los cerámicos a 3 cm; 16,1 V de pico en SW frente a 22,6 V. Luego L1, C4 y J2 en fila, el driver pegado a la puerta y lo tranquilo en una esquina.

**Rutado.** Zonas con conexión maciza por la inductancia, no por el calor; la isla de SW mínima (47,6 mm², 1,24 pF hacia el plano); la masa del lazo caliente en una isla unida al plano por seis vías juntas; las medidas, con pistas propias desde C4 y desde la entrada.

**Medidas.** Los márgenes de la tabla salen de las tolerancias (divisores al 1 %, capacidad de los cerámicos) y, para picos y retardos, de que los modelos son aproximados: si tu placa da 15 o 17 V de pico en SW, está bien; si da 22, mira dónde están C1 y C2.
</details>
