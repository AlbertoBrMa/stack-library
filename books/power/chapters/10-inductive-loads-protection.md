# Cargas inductivas y protecciones

Todo lo que se conmuta en este libro tiene una bobina: el bobinado de un motor, la de un relé, la de un convertidor, las inductancias parásitas de los cables. Y una bobina tiene una propiedad que no admite negociación: su corriente no puede cambiar de golpe. Si un transistor intenta cortarla en nanosegundos, la bobina genera la tensión que haga falta para seguir empujando corriente, y esa tensión suele ser mucho mayor que la de la alimentación. En el capítulo 15 de *Circuitos* lo viste con un pico de cientos de voltios, y en el 27 pusiste el diodo de libre circulación que lo evita.

Este capítulo va más allá del diodo. Verás cuánta energía hay que gestionar y adónde puede ir: al transistor (avalancha), a un diodo, a un Zener o un supresor TVS, a una red RC o de vuelta a la fuente. Después, las protecciones de la entrada de alimentación que todo equipo con motores necesita: contra la tensión que el propio motor devuelve al frenar, contra la batería conectada al revés y contra el cortocircuito. Todo con el motor de referencia del capítulo 9.

## La energía que hay que sacar

Una bobina con una corriente I guarda una energía ½·L·I². Al abrir el interruptor, esa energía tiene que salir por algún sitio, y la tensión que aparece es la que haga circular la corriente por el camino disponible. El motor de referencia con el rotor quieto es una bobina de 2,34 mH en serie con 4,33 Ω; con un pulso de 2 ms a 12 V, la corriente llega a 2,52 A (capítulo 9). La energía guardada:

```python
L, I = 2.34e-3, 2.517          # motor de referencia tras un pulso de 2 ms a 12 V
e = 0.5 * L * I**2
print(f"{e * 1000:.2f} mJ")  # => 7.41 mJ
```

Siete milijulios es poco: lo que gasta un LED encendido unos milisegundos. Pero si se descarga en un microsegundo, son kilovatios de pico. Y si se repite en cada periodo de un PWM de 20 kHz, son 150 W. La protección no se diseña por la energía de un solo corte, sino por **qué componente la absorbe, a qué tensión y cuántas veces por segundo**.

## Sin protección: la avalancha

Sin ningún camino para la corriente, el drenador del MOSFET sube hasta que algo conduce, y lo primero que conduce es el propio MOSFET: su unión de cuerpo rompe por **avalancha**, a una tensión algo por encima de su V_(BR)DSS. Los MOSFET de potencia modernos están diseñados para aguantarlo una vez (*avalanche rated*): la hoja del IRLZ44N da una energía de avalancha de un solo pulso, E_AS, de 210 mJ, y una repetitiva, E_AR, de 11 mJ, limitada por la temperatura.

![Esquema eléctrico de las tres formas de cortar la corriente del bobinado del motor. La alimentación Vin de 12 V va al borne superior del motor M, cuyo borne inferior es el drenador d del MOSFET M1, un MIRLZ44N con la fuente a masa y la puerta movida por un pulso de 0 a 5 V. Entre el drenador y Vin hay tres opciones dibujadas en paralelo con el motor: nada (la corriente solo puede seguir por avalancha del MOSFET); el diodo Schottky D1 (DSS34) con el ánodo en el drenador y el cátodo en Vin; y el diodo D1 en serie con el supresor TVS Dz (DSMAJ15A), con el TVS orientado de modo que rompe cuando el drenador supera Vin más unos 17 V.](figures/10-flyback-options.svg "Tres caminos para la corriente del bobinado al abrir el MOSFET: la avalancha, el diodo y el diodo con un TVS")

La simulación con el modelo del libro, que imita la avalancha con el `BV=55` de su diodo de cuerpo:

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
* archivo: motor.inc
* Motor de continua de referencia (Pittman GM8224S026): bornes a y b, velocidad en w (1 V = 1 rad/s).
.subckt MOTOR a b w params: tl=0
R1 a x 4.33
L1 x y 2.34m
Vi y z 0
Be z b V=0.0218*v(w)
Bt 0 w I=0.0218*i(Vi) - (2.5m + {tl})*tanh(v(w)/2) - 1.4u*v(w)
Cj w 0 1.6u
.ends MOTOR
```

```spice
Corte del bobinado sin proteccion: avalancha del MOSFET
.include potencia.lib
.include motor.inc
Vin vin 0 12
X1 vin d w MOTOR
M1 d g 0 MIRLZ44N
Vg g 0 pulse(0 5 0 20n 20n 2m 100m)
.control
tran 0.1u 3m
meas tran vd_max max v(d) from=1.9m to=3m
let p_mos = v(d) * (-i(vin)) * (time gt 2m)
meas tran e_mos integ p_mos from=2m to=3m
meas tran t_fin when v(d)=30 fall=1 from=2m
let t_avalancha = t_fin - 2m
print vd_max  $ => 55,7 V
print e_mos  $ => 7,95 mJ
print t_avalancha  $ => 118 µs ±3 %
.endc
.end
```

El drenador se queda clavado en 55,7 V durante 118 µs y el MOSFET absorbe 7,95 mJ. Es más que la energía de la bobina (7,4 mJ menos lo que se queda en la resistencia del bobinado) porque, mientras dura la avalancha, la fuente sigue empujando corriente a través del motor hacia el MOSFET: la fórmula habitual es E ≈ ½·L·I² · V_BR/(V_BR − V_in), que aquí da 9,4 mJ (la diferencia con la simulación es lo que disipa la resistencia del bobinado). Un corte así está dentro de los 210 mJ de un pulso, pero en un PWM a 20 kHz sería un horno: 160 W. Moraleja: la avalancha es una red de seguridad para el día que falla otra cosa, no una forma de trabajar.

## El diodo de libre circulación

El diodo en paralelo con la carga (con el cátodo hacia V_in) le da a la corriente un camino de vuelta: al abrir el MOSFET, la corriente del bobinado sigue circulando por el diodo, la tensión del drenador sube solo hasta V_in más la caída del diodo, y la energía se disipa en la resistencia del bobinado y en el diodo. Con el Schottky DSS34 y con el diodo más un TVS (que se explica en la sección siguiente):

```spice
Corte del bobinado con diodo de libre circulacion
.include potencia.lib
.include motor.inc
Vin vin 0 12
Vsen vin m 0
X1 m d w MOTOR
M1 d g 0 MIRLZ44N
D1 d k DSS34
Vk k vin 0
Vg g 0 pulse(0 5 0 20n 20n 2m 100m)
.control
tran 0.1u 4m
meas tran vd_max max v(d) from=1.9m to=4m
meas tran i0 find i(vsen) at=2m
let i10 = i0 / 10
meas tran t10 when i(vsen)=i10 fall=1 from=2m
let t_descarga = t10 - 2m
print vd_max  $ => 12,47 V
print t_descarga  $ => 0,821 ms
.endc
.end
```

El drenador no pasa de 12,47 V. El precio es el tiempo: la corriente tarda 0,82 ms en bajar al 10 %. Con el diodo, lo único que se opone a la corriente es la resistencia del bobinado, la caída del diodo y, si el rotor gira, su fuerza contraelectromotriz; si el motor estuviera quieto del todo, la descarga seguiría la constante τe = 0,54 ms y tardaría τe · ln 10 = 1,24 ms en bajar al 10 %. En un PWM eso es exactamente lo que se quiere: la corriente del motor sigue circulando durante el semiperiodo apagado (es la recirculación del capítulo 9). En un relé, en cambio, es un problema, como verás.

Qué diodo elegir:

- **Rápido.** En un PWM, cada vez que el MOSFET se enciende, el diodo pasa de conducir a bloquear, y un diodo lento conduce al revés durante su tiempo de recuperación, cortocircuitando la fuente a través del MOSFET (capítulos 3 y 7). Un Schottky como el SS34 (Vishay da 0,5 V máximos a 3 A, y su modelo 0,37 V a 1 A) no tiene recuperación de portadores minoritarios. El 1N4007 vale para un relé que conmuta una vez por segundo, pero no para un PWM: su hoja (Vishay, documento 88503) ni siquiera da un tiempo de recuperación.
- **La corriente de la carga**, no una menor: en régimen, el diodo conduce la corriente del motor durante toda la recirculación.
- **Cerca de la carga**, con cables cortos: la inductancia del cable entre el diodo y el MOSFET sigue sin protección (la del capítulo 7).

En un puente H, los diodos de cuerpo de los MOSFET hacen este papel, como viste en el capítulo 9. Son lentos (el IRLZ44N da 80 ns típicos de recuperación con 25 A), así que en puentes con PWM rápido se ponen Schottky en paralelo, o se reduce el tiempo que conducen con rectificación síncrona.

## Más rápido: diodo y Zener, o un TVS

Si hace falta que la corriente se extinga deprisa (un relé que tiene que soltar rápido, una electroválvula, una recirculación rápida en un motor paso a paso), hay que dejar que la tensión suba más, pero de forma controlada. La solución es un diodo en serie con un **Zener** o con un **supresor de tensiones transitorias** (TVS), que no es más que un Zener de unión grande, diseñado para absorber picos de mucha potencia. El SMAJ15A de Littelfuse, según su hoja (serie SMAJ, revisión de julio de 2022): tensión de trabajo de 15 V, ruptura entre 16,7 y 18,5 V con 1 mA, 24,4 V como máximo con su corriente de pico de 16,4 A y 400 W de pico con un pulso normalizado de 10/1000 µs.

Con el TVS en serie con el diodo, la corriente del bobinado tiene que vencer V_in + 0,4 V + unos 17 V. La bobina descarga su energía contra una tensión fija, y la corriente baja en rampa, no en exponencial:

```python
v_tvs = 16.7 + 0.4        # ruptura del TVS más el Schottky
t_rampa = L * I * 0.9 / v_tvs     # del 100 % al 10 % a tensión constante
print(f"{t_rampa * 1000:.2f} ms")  # => 0.31 ms
```

```spice
Corte del bobinado con diodo y TVS en serie
.include potencia.lib
.include motor.inc
Vin vin 0 12
Vsen vin m 0
X1 m d w MOTOR
M1 d g 0 MIRLZ44N
D1 d k DSS34
Dz vin k DSMAJ15A
Vg g 0 pulse(0 5 0 20n 20n 2m 100m)
.control
tran 0.1u 4m
meas tran vd_max max v(d) from=1.9m to=4m
meas tran i0 find i(vsen) at=2m
let i10 = i0 / 10
meas tran t10 when i(vsen)=i10 fall=1 from=2m
let t_descarga = t10 - 2m
print vd_max  $ => 30,9 V
print t_descarga  $ => 0,215 ms
.endc
.end
```

El drenador sube a 30,9 V, lejos de los 55 V del IRLZ44N, y la corriente cae al 10 % en 0,22 ms, casi cuatro veces más deprisa que con el diodo solo (la estimación de 0,31 ms ignoraba la resistencia del bobinado y la fuerza contraelectromotriz, que también ayudan). La regla general: **cuanto mayor es la tensión de recorte, más rápido se extingue la corriente**, porque di/dt = V/L. El límite lo pone el transistor, con un margen: la tensión de recorte más la de alimentación tiene que quedar por debajo de su V_(BR)DSS con holgura, en el peor caso del TVS (24,4 V máximos con mucha corriente, más 12 V, más el diodo: 37 V frente a 55 V).

## Relés

Un relé es el caso de libro de la carga inductiva: una bobina que mueve una armadura. El G5LE-1 de Omron de 12 V tiene una bobina de 360 Ω que consume 33,3 mA (unos 400 mW), según su hoja de datos (Omron, K100-E1-07); garantiza que cierra con el 75 % de la tensión nominal (9 V) y que suelta por debajo del 10 % (1,2 V), con un tiempo de cierre de 10 ms como máximo y de apertura de 5 ms como máximo.

El transistor que lo mueve (un 2N3904 con 33 mA, o un MOSFET pequeño) necesita su diodo de libre circulación igual que el motor, con una diferencia práctica: la energía de la bobina es pequeña, pero el transistor también, y un 2N3904 no está pensado para avalancha (su hoja da 40 V entre colector y emisor como máximo). Y aparece un efecto que el motor no tenía: **el diodo retrasa la apertura**. Con el diodo, la corriente de la bobina decae despacio, con su constante L/R, y la armadura no suelta hasta que la corriente baja lo suficiente. La hoja del G5LE no dice con qué protección mide sus 5 ms ni da la inductancia de la bobina, así que el retardo real hay que medirlo; lo que sí se puede afirmar es la tendencia, la misma que en la simulación del motor. Si la apertura lenta importa (por ejemplo, porque el contacto, al separarse despacio, hace un arco que lo desgasta), la solución es un Zener o un TVS en serie con el diodo.

## La red RC: el snubber

El diodo se ocupa de la inductancia de la carga, pero no de la inductancia parásita que queda entre el diodo y el MOSFET. El capítulo 7 mostró que 100 nH bastan para que el drenador suba de 12 V a casi 30 V en un apagado rápido, y después oscile: la inductancia parásita resuena con la capacidad de salida del MOSFET y la del diodo. Esa oscilación de decenas de megahercios no daña nada por sí sola, pero es un emisor de interferencias magnífico (capítulo 26) y añade pérdidas.

Un **snubber RC** es una resistencia en serie con un condensador, en paralelo con el MOSFET (o con el diodo). El condensador ofrece un camino a la corriente durante el apagado y la resistencia amortigua la resonancia. El diseño clásico tiene tres pasos:

1. Medir (o simular) la frecuencia de la oscilación sin snubber, f_r.
2. Si se conoce la inductancia parásita (o se mide añadiendo una capacidad conocida y viendo cómo baja f_r), sacar la capacidad que resuena: C = 1/((2π·f_r)²·L).
3. Elegir R igual a la impedancia característica, √(L/C), que amortigua de forma crítica, y C_s de tres a cuatro veces C, para que el condensador domine sin disipar demasiado.

Con el circuito del capítulo 7 (100 nH en serie con el drenador), la oscilación sin snubber es de 25,3 MHz:

```python
import math

f_r, l_par = 25.26e6, 100e-9
c_res = 1 / ((2 * math.pi * f_r)**2 * l_par)
r_s = math.sqrt(l_par / c_res)
print(f"{c_res * 1e12:.0f} pF, R = {r_s:.1f} Ω, Cs ≈ {4 * c_res * 1e9:.1f} nF")  # => 397 pF, R = 15.9 Ω, Cs ≈ 1.6 nF
c_s, v, f = 1.5e-9, 12.0, 100e3
print(f"{c_s * v**2 * f * 1000:.1f} mW")  # => 21.6 mW
```

Con valores normalizados, 15 Ω y 1,5 nF. El snubber disipa C_s·V²·f en cada carga y descarga: 22 mW a 100 kHz, en la resistencia. Simulado:

```spice
Apagado con 100 nH parasitos, sin y con snubber RC de 15 ohmios y 1,5 nF
.include potencia.lib
Vdd vdd 0 12
IL vdd n 2
DL n vdd DSS34
Ls n d 100n
M1 d g 0 MIRLZ44N
Vgg gg 0 pulse(0 5 1u 5n 5n 5u 10u)
Rg gg g 10
Rs d s1 15
Cs s1 0 1.5n
.control
tran 0.1n 9u
meas tran v_pico max v(d) from=5u to=9u
print v_pico  $ => 24,7 V
alter Cs = 1f
tran 0.1n 9u
meas tran v_pico_sin max v(d) from=5u to=9u
print v_pico_sin  $ => 30,1 V
.endc
.end
```

El pico baja de 30,1 a 24,7 V y, sobre todo, la oscilación desaparece en un ciclo en lugar de durar microsegundos. El primer pico no se puede eliminar del todo con un snubber de este tamaño: lo marca L·di/dt, y para reducirlo de verdad hay que reducir L (un layout compacto, capítulo 26) o di/dt (conmutar más despacio, con más pérdidas).

## La tensión que vuelve: el bombeo de la alimentación

El capítulo 9 dejó pendiente una pregunta: al frenar un motor, ¿adónde va su energía cinética? Con el frenado dinámico, a la resistencia del bobinado. Pero si el puente frena con PWM síncrono (bajando el ciclo de trabajo de golpe con los transistores complementarios conmutando), la tensión media que aplica queda por debajo de la fuerza contraelectromotriz, la corriente se invierte y el motor **devuelve energía a la alimentación**. Con una batería no pasa nada: se carga un poco. Con una fuente de laboratorio, que solo sabe dar corriente, o con un regulador o un diodo en serie con la entrada, la energía no tiene adónde ir salvo al condensador de entrada, y su tensión sube. Es el **bombeo** de la alimentación (*bus pumping*).

La simulación: el motor de referencia a la velocidad de vacío, un puente H ideal (interruptores `SWIDEAL` con sus diodos), un condensador de entrada de 100 µF y la fuente de 12 V detrás de un Schottky que representa una fuente que no absorbe corriente. En t = 0, el ciclo de trabajo pasa de golpe del 100 % al 20 %, con recirculación síncrona:

```spice
Bombeo de la alimentacion al frenar con PWM sincrono, sin TVS
.include potencia.lib
.include motor.inc
Vfuente f 0 12
Dserie f bus DSS34
Cbus bus 0 100u
SA bus a on 0 SWIDEAL
SC a 0 off 0 SWIDEAL
SB bus b pb 0 SWIDEAL
SD b 0 pd 0 SWIDEAL
DA a bus DSS34
DC 0 a DSS34
DB b bus DSS34
DD 0 b DSS34
Von on 0 5
Voff off 0 0
Vpd pd 0 pulse(0 5 0 50n 50n 9.9u 50u)
Vpb pb 0 pulse(0 5 10.1u 50n 50n 39.7u 50u)
Vsen a am 0
Ca a 0 1n
Cb b 0 1n
X1 am b w MOTOR
.ic v(w)=521 v(bus)=11.6
.control
tran 0.2u 80m 0 0.2u uic
meas tran vbus_max max v(bus)
meas tran i_motor_min min i(vsen)
print vbus_max  $ => 35,0 V
print i_motor_min  $ => -1,76 A
.endc
.end
```

El condensador de entrada llega a **35 V** con una fuente de 12 V: más que la tensión de un electrolítico de 16 o 25 V, más que la máxima de muchos reguladores de 5 V (el L7805 de ST admite 35 V de entrada como máximo absoluto, según su hoja de datos) y más de lo que admite el ATmega si se alimenta de ahí con un regulador que deje pasar el pico. La energía del rotor era ½·J·ω² = 0,22 J; una parte se queda en la resistencia del bobinado, y lo que llega al condensador de 100 µF basta para subirlo a 35 V. Con una carga con inercia (una rueda, un ventilador) sería mucho peor.

Las soluciones: un condensador de entrada mucho mayor (que solo retrasa el problema), frenar con una rampa más suave (el firmware), un circuito que queme el exceso en una resistencia cuando la tensión pasa de un umbral (el *chopper* de frenado de los variadores industriales) o, para picos esporádicos, un TVS en la entrada. Con un SMAJ15A entre el bus y masa:

```spice
Bombeo de la alimentacion con un TVS SMAJ15A en el bus
.include potencia.lib
.include motor.inc
Vfuente f 0 12
Dserie f bus DSS34
Cbus bus 0 100u
Rtv bus tv 0.1
Dtvs 0 tv DSMAJ15A
SA bus a on 0 SWIDEAL
SC a 0 off 0 SWIDEAL
SB bus b pb 0 SWIDEAL
SD b 0 pd 0 SWIDEAL
DA a bus DSS34
DC 0 a DSS34
DB b bus DSS34
DD 0 b DSS34
Von on 0 5
Voff off 0 0
Vpd pd 0 pulse(0 5 0 50n 50n 9.9u 50u)
Vpb pb 0 pulse(0 5 10.1u 50n 50n 39.7u 50u)
Vsen a am 0
Ca a 0 1n
Cb b 0 1n
X1 am b w MOTOR
.ic v(w)=521 v(bus)=11.6
.control
tran 0.2u 80m 0 0.2u uic
let i_tvs = (v(bus) - v(tv)) / 0.1
let p_tvs = v(tv) * i_tvs
meas tran vbus_max max v(bus)
meas tran e_tvs integ p_tvs from=0 to=80m
meas tran i_tvs_max max i_tvs
print vbus_max  $ => 17,0 V
print e_tvs  $ => 66,1 mJ
print i_tvs_max  $ => 5,19 A
.endc
.end
```

El TVS recorta el bus en 17 V absorbiendo 66 mJ, con picos de 5,2 A: dentro de lo que el SMAJ15A aguanta en un pulso (16,4 A a 24,4 V con la onda de 10/1000 µs), pero no de forma repetida: su hoja da 120 °C/W de la unión al aire, y unos vatios de media lo matarían. Para frenadas frecuentes, el firmware (rampas) o una resistencia de frenado. La resistencia `Rtv` de 0,1 Ω solo está para medir la corriente.

## La batería al revés

Una batería conectada al revés, en un circuito sin protección, hace conducir los diodos de cuerpo de todos los MOSFET y los diodos de protección de todos los chips: la corriente solo la limita la batería, y algo se quema. Dos protecciones habituales:

- **Un diodo en serie.** Sencillo e infalible, pero cae su tensión directa con toda la corriente: con el DSS34 y 1 A, 0,37 V y 0,37 W perdidos, y el circuito recibe menos tensión.
- **Un MOSFET de canal P en la línea positiva**, con el drenador hacia la batería, la fuente hacia el circuito y la puerta a masa a través de una resistencia. Al conectar la batería bien, el diodo de cuerpo conduce primero, la fuente sube a casi 12 V, V_GS ≈ −12 V y el canal se enciende: la caída pasa a ser I·R_DS(on). Al revés, la puerta queda por encima de la fuente y el diodo de cuerpo, en inversa: no conduce nada.

```spice
Proteccion contra polaridad inversa: MOSFET P frente a diodo, con 1 A
.include potencia.lib
Vbat ent 0 12
M1 ent g sal MIRF9540N
Rg g 0 10k
Rl sal 0 12
Vb2 ent2 0 12
D2 ent2 sal2 DSS34
Rl2 sal2 0 12
.control
op
let caida_mos = v(ent) - v(sal)
let caida_diodo = v(ent2) - v(sal2)
print caida_mos  $ => 88,5 mV
print caida_diodo  $ => 0,371 V
alter Vbat dc=-12
alter Vb2 dc=-12
op
let i_inversa_mos = v(sal) / 12
print i_inversa_mos  $ => 0 A ±1e-9
.endc
.end
```

88 mV frente a 0,37 V: el MOSFET pierde cuatro veces menos. Con la batería al revés, la corriente es nula. Dos detalles: la V_GS es toda la tensión de la batería, así que por encima de unos 18 V hace falta un Zener entre puerta y fuente (el IRF9540N admite ±20 V); y el MOSFET conduce en los dos sentidos cuando está encendido, así que no impide que el bombeo de la sección anterior vuelva hacia la batería (lo que, con una batería, es bueno).

## Fusibles rearmables

La última línea de defensa es el fusible: si algo falla en cortocircuito (un MOSFET roto, un cable pelado, un motor bloqueado), corta la corriente antes de que se quemen las pistas o la batería se caliente. En equipos pequeños es muy común el **fusible rearmable** de polímero (PTC): un material que conduce bien en frío y que, al calentarse por la corriente, se dilata, rompe sus caminos conductores y pasa a una resistencia alta. Al quitar la causa y enfriarse, vuelve a conducir.

El MF-R110 de Bourns, según su hoja (serie MF-R, revisión AR): conduce 1,1 A sin dispararse (I_hold) y se dispara seguro con 2,2 A (I_trip), a 23 °C; admite 30 V como máximo y 40 A de corriente de cortocircuito; en frío tiene de 0,10 a 0,18 Ω, y dispara en 6,6 s como máximo con 5,5 A. Disparado, disipa unos 0,7 W para mantenerse caliente, dejando pasar una corriente de fuga pequeña.

Lo que eso significa para el motor de referencia:

- En marcha normal (hasta los 0,54 A que la reductora admite), ni se entera; sus 0,1–0,18 Ω restan unos 0,1 V.
- El pico de arranque (2,5 A durante unos milisegundos) no lo dispara: un PTC necesita segundos para calentarse a esas corrientes.
- Con el motor bloqueado (2,77 A), acabará disparando, pero en segundos, no en milisegundos: a la reductora le da tiempo a romperse y al MOSFET a calentarse. Por eso **el fusible no sustituye a la limitación de corriente del firmware** (capítulo 11): protege contra el fallo del firmware o del hardware, no contra el funcionamiento anormal.

Y la tensión máxima importa: un PTC de 30 V no puede ir en un circuito de 48 V, porque al dispararse tiene que aguantar toda la tensión entre sus bornes.

## En la mesa

Repite el escalón de 2 ms del capítulo 9 (el motor en el lado bajo del IRLZ44N con la resistencia de 0,1 Ω en la fuente) y, en vez de mirar la corriente al encender, mira el drenador **al apagar**, en tres montajes: con el SS34 en paralelo con el motor; con el SS34 en serie con un SMAJ15A (la banda del TVS, que marca el cátodo, hacia +12 V); y, solo en simulación, sin nada (no lo hagas en la mesa: funciona gracias a la avalancha, pero cada prueba gasta un margen del MOSFET que no conoces). Canal 1 en el drenador. La resistencia de la fuente del MOSFET no sirve para ver la descarga, porque con el MOSFET abierto la corriente del motor ya no pasa por ella: para el tiempo de descarga, pon otra resistencia de 0,1 Ω en serie con el motor por el lado de +12 V y mide su tensión con los dos canales restados (modo diferencial: canal 2 a un lado, canal 3 o la referencia al otro), o usa una sonda de corriente si la tienes.

!!! nota "Seguridad"
    Sujeta el motor. Con el TVS montado, el drenador llega a unos 31 V: no toques el circuito con el generador en marcha. Si el TVS se calienta, algo está mal (está conduciendo de forma continua: orientación o tensión de la fuente).

| Medida | Esperado (simulado) | Margen razonable |
|---|---|---|
| Pico del drenador con el SS34 | 12,5 V | de 12,3 a 13 V (más con cables largos: ves el pico de la inductancia parásita) |
| Tiempo hasta el 10 % de la corriente, con el SS34 | 0,82 ms | de 0,6 a 1,1 ms |
| Pico del drenador con SS34 y SMAJ15A | 30,9 V | de 30 a 32 V (la ruptura del TVS va de 16,7 a 18,5 V) |
| Tiempo hasta el 10 %, con SS34 y SMAJ15A | 0,22 ms | de 0,18 a 0,3 ms |

## Avería

Un compañero ha montado la versión con TVS y te dice que «no cambia nada»: el pico del drenador es de **14,5 V** y la corriente tarda **0,68 ms** en bajar al 10 %, casi lo mismo que con el diodo solo. El TVS no se calienta y, medido fuera del circuito con la escala de diodos del multímetro, da unos 0,6 V en un sentido y nada en el otro.

<details class="ej" markdown="1">
<summary>Solución</summary>

El TVS está **al revés**. En la escala de diodos, un TVS unidireccional se comporta como un diodo normal (unos 0,6 V en directa y circuito abierto en inversa, porque los 2 o 3 V del multímetro no llegan a su ruptura de 16,7 V), así que la prueba del multímetro no distingue nada raro: solo dice que el componente está vivo. Montado con la banda hacia el drenador, el TVS queda en **directa** en el camino de la corriente de libre circulación: suma su caída directa (unos 0,8 V con 2,5 A) en lugar de su ruptura. El drenador sube a 12 + 0,4 + 0,8 ≈ 13,2 V, y la descarga es casi tan lenta como con el diodo solo. Simulado con el TVS invertido:

```spice
Averia: TVS montado al reves
.include potencia.lib
.include motor.inc
Vin vin 0 12
Vsen vin m 0
X1 m d w MOTOR
M1 d g 0 MIRLZ44N
D1 d k DSS34
Dz k vin DSMAJ15A
Vg g 0 pulse(0 5 0 20n 20n 2m 100m)
.control
tran 0.1u 4m
meas tran vd_max max v(d) from=1.9m to=4m
meas tran i0 find i(vsen) at=2m
let i10 = i0 / 10
meas tran t10 when i(vsen)=i10 fall=1 from=2m
let t_descarga = t10 - 2m
print vd_max  $ => 14,5 V
print t_descarga  $ => 0,676 ms
.endc
.end
```

Gíralo: el cátodo (la banda) hacia +12 V, de forma que la corriente del motor lo atraviese en inversa y lo haga romper. La lección: el multímetro comprueba que un semiconductor no está roto, pero no que esté bien orientado en el circuito; para eso, la tensión que se mide en el propio circuito.
</details>

## Resumen

- La corriente de una bobina no puede cambiar de golpe: al abrir el interruptor, la tensión sube hasta que algo conduzca, y la energía ½·L·I² va a ese algo.
- Sin protección, conduce el MOSFET por **avalancha**: aguanta algún pulso (E_AS), no un PWM.
- El **diodo de libre circulación** fija la tensión en V_in + V_F y deja que la corriente decaiga despacio: perfecto para PWM; en relés, retrasa la apertura. Rápido (Schottky) si hay PWM.
- **Diodo y Zener o TVS** en serie: la corriente se extingue más rápido (di/dt = V/L), a costa de una tensión mayor, que el transistor tiene que aguantar con margen.
- El **snubber RC** amortigua la resonancia de la inductancia parásita: R ≈ √(L/C) y C_s de 3 a 4 veces la capacidad que resuena; disipa C_s·V²·f.
- Al frenar con PWM síncrono, el motor devuelve energía: si la fuente no la absorbe, el condensador de entrada sube (35 V con una fuente de 12 V en la simulación). Rampas, resistencia de frenado o TVS.
- Polaridad inversa: un MOSFET P en la línea positiva pierde mucho menos que un diodo.
- El **fusible rearmable** protege del fallo, en segundos; no sustituye a la limitación de corriente.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un diodo de libre circulación hace que un relé tarde más en soltar, y por qué un Zener en serie lo acelera?</summary>

La armadura del relé suelta cuando la fuerza del electroimán, que depende de la corriente de la bobina, baja por debajo de la del muelle. Con solo el diodo, al cortar el transistor la bobina queda en cortocircuito a través del diodo: la tensión que frena la corriente es apenas la caída del diodo más la caída en la propia resistencia de la bobina, y la corriente decae con la constante L/R de la bobina, que en un relé es de milisegundos. Con un Zener en serie, la bobina tiene que vencer además la tensión del Zener: di/dt = −(V_Z + V_F + R·i)/L, mucho mayor, y la corriente cae en una fracción del tiempo. El precio es que el transistor ve V_alimentación + V_Z + V_F al cortar, así que hay que elegirlo con margen.
</details>

<details class="ej" markdown="1">
<summary>2. El motor de referencia gira en vacío a 521 rad/s y lo frenas bajando el PWM de golpe, con una fuente que no absorbe corriente y un condensador de entrada de 100 µF a 12 V. Si toda la energía cinética llegase al condensador, ¿a qué tensión subiría? ¿Y si el condensador fuera de 2200 µF?</summary>

La energía del rotor es ½·J·ω² y la del condensador pasa de ½·C·12² a ½·C·V²:

```python
import math
e_rotor = 0.5 * 1.6e-6 * 521**2
for c in (100e-6, 2200e-6):
    v = math.sqrt(12**2 + 2 * e_rotor / c)
    print(f"{c * 1e6:.0f} µF: {v:.1f} V")
```

```text
100 µF: 67.0 V
2200 µF: 17.8 V
```

Con 100 µF, 67 V en el caso extremo; la simulación da 35 V porque buena parte de la energía se disipa en la resistencia del bobinado y la fricción. Con 2200 µF, como mucho 17,8 V, tolerable para un electrolítico de 25 V. Un condensador grande resuelve el caso de este motor sin carga, pero con una carga de mucha inercia la energía crece con J y el condensador necesario se vuelve absurdo: entonces se frena con rampa, con una resistencia de frenado o devolviendo la energía a una batería.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el esquema de una placa de control de una persiana de 24 V que te ha propuesto una IA: puente H con MOSFET de 30 V, un MF-R110 en la entrada y un SMAJ15A entre los 24 V y masa «para proteger de picos». ¿Qué está mal?</summary>

Tres cosas, y una es grave. **El SMAJ15A empieza a conducir entre 16,7 y 18,5 V**: con 24 V de alimentación, estaría en ruptura de forma permanente, conduciendo amperios desde la fuente, y se quemaría en el primer encendido (o haría disparar el fusible una y otra vez). Para 24 V haría falta un TVS con una tensión de trabajo de al menos 24 V más el margen de la fuente: un SMAJ26A o un SMAJ28A, con una ruptura mínima de 28,9 o 31,1 V según la misma hoja de Littelfuse; y entonces su tensión de recorte máxima, 42,1 o 45,4 V, **supera los 30 V de los MOSFET**, que es el segundo problema: con 24 V hay que usar MOSFET de 60 V o más, para que el margen permita un TVS útil. El tercero: **el MF-R110 admite 30 V como máximo**, demasiado justo para 24 V con picos de bombeo; habría que elegir un PTC de más tensión (en la serie MF-R, los de 60 V solo llegan a 0,9 A de I_hold, así que quizá haga falta otra serie o un fusible convencional). Además, el fusible no sustituye a una limitación de corriente en el firmware cuando la persiana llega a su tope y el motor se bloquea.
</details>
