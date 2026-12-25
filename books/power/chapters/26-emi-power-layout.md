# Interferencias y layout de potencia

Dos placas con el mismo esquema, los mismos componentes y el mismo firmware: una funciona y pasa las pruebas de emisiones a la primera; la otra hace que la radio del taller zumbe, resetea el microcontrolador cada vez que el motor arranca y quema el MOSFET a la semana. La diferencia está en dónde se pusieron las piezas y por dónde van las pistas. En electrónica de potencia, el **layout** (la disposición física de la placa) es parte del circuito: un centímetro de pista en el sitio equivocado es una bobina, y dos pistas paralelas son un condensador.

Este capítulo explica por qué un convertidor conmutado genera interferencias (**EMI**, *electromagnetic interference*), cuáles son los dos caminos por los que salen (conducidas por los cables y radiadas por el aire), qué es el **lazo caliente** del buck y por qué su área lo decide casi todo, cómo se comporta la **inductancia parásita** en una simulación del buck de referencia, cómo se amortigua un nodo que oscila, por qué un filtro de entrada mal diseñado puede hacer oscilar un convertidor que funcionaba (el criterio de **Middlebrook**) y qué reglas de masa y de colocación siguen los buenos diseños. Es el puente hacia el libro previsto de la serie, *Diseño de placas*, que tratará el diseño de circuitos impresos en general; aquí se queda lo que es propio de la potencia.

## Por qué conmutar ensucia

Un regulador lineal mueve corrientes y tensiones que cambian despacio. Un convertidor conmutado hace lo contrario a propósito: su rendimiento depende de que los transistores pasen de abierto a cerrado lo más deprisa posible (capítulo 7). En el buck de referencia, el nodo de conmutación salta de 0 a 12 V en unas decenas de nanosegundos, y la corriente del MOSFET pasa de 0 a 1 A en el mismo tiempo:

```python
dv_dt = 12 / 20e-9          # voltios por segundo en el nodo de conmutación
di_dt = 1.0 / 20e-9         # amperios por segundo en el lazo de entrada
print(f"{dv_dt:.0e} V/s y {di_dt:.0e} A/s")  # => 6e+08 V/s y 5e+07 A/s
```

Esas dos derivadas son el origen de todo. Una **corriente que cambia deprisa** induce tensión en cualquier inductancia por la que pase (`V = L · di/dt`) y crea un campo magnético que induce corriente en los lazos vecinos. Una **tensión que cambia deprisa** empuja corriente a través de cualquier capacidad hacia lo que tenga cerca (`I = C · dv/dt`). Con un picofaradio entre el nodo de conmutación y una pista de un sensor, la cuenta es inquietante:

```python
print(round(1e-12 * dv_dt * 1000, 2), "mA")  # => 0.6 mA
```

Seis décimas de miliamperio inyectadas en la pista del sensor en cada flanco: en una entrada de alta impedancia, voltios de pico.

### El espectro de una onda trapezoidal

El nodo de conmutación es una onda trapezoidal de 100 kHz. Su espectro tiene armónicos en todos los múltiplos de 100 kHz, y su **envolvente** baja a partir de dos esquinas (la derivación es la de la serie de Fourier del trapecio): plana hasta `1/(π·t_on)`, cae 20 dB por década hasta `1/(π·t_r)` y 40 dB por década a partir de ahí. Los flancos lentos solo mejoran las frecuencias altas:

```python
import math

def envolvente_dbuv(f, a=12.0, d=0.43, f_sw=100e3, tr=20e-9):
    """Cota de la amplitud de los armónicos a la frecuencia f, en dBµV."""
    t_on = d / f_sw
    v = 2 * a * d * min(1, 1 / (math.pi * f * t_on)) * min(1, 1 / (math.pi * f * tr))
    return round(20 * math.log10(v / 1e-6))

print([envolvente_dbuv(f) for f in (150e3, 1e6, 10e6, 30e6, 100e6)])  # => [134, 118, 98, 83, 62]
print([envolvente_dbuv(f, tr=60e-9) for f in (150e3, 1e6, 10e6, 30e6, 100e6)])  # => [134, 118, 92, 73, 52]
```

Las normas de emisiones de equipos electrónicos miden las interferencias **conducidas** (las que salen por el cable de alimentación) entre 150 kHz y 30 MHz, y las **radiadas** por encima de 30 MHz; por ejemplo, la CISPR 32 (EN 55032 en Europa) para equipos multimedia. Los límites están en decenas de dBµV, muy por debajo de los más de 100 dBµV de la tabla: el convertidor nunca podría pasar sin filtros, y la tabla no es lo que sale por el cable, sino lo que hay en el nodo. El trabajo del layout y del filtro es que muy poco de eso llegue fuera. Flancos tres veces más lentos ganan 6 dB a 10 MHz y 10 dB a partir de 30 MHz, a cambio de más pérdidas de conmutación (capítulo 7): es la primera palanca que se toca cuando una placa falla en radiadas.

## Los dos lazos del buck

Sigue la corriente del buck de referencia en sus dos estados (capítulo 12). Con el MOSFET cerrado, la corriente sale del condensador de entrada, pasa por el MOSFET y la bobina y vuelve por masa. Con el MOSFET abierto, la bobina sigue empujando la misma corriente, que ahora sube por el diodo desde masa. La bobina y el condensador de salida ven una corriente **continua con un rizado suave**: nada cambia de golpe en ese lado. Pero el tramo entre el condensador de entrada, el MOSFET y el diodo ve cómo la corriente salta de 1 A a 0 en cada conmutación: en un estado pasa por el MOSFET; en el otro, por el diodo.

![Esquema del buck de referencia con sus dos lazos de corriente marcados. El lazo caliente, en azul, recorre el condensador de entrada Cin de 22 µF, el MOSFET M1 de canal P, el nodo de conmutación sw y el diodo D1 de vuelta a masa y al negativo de Cin: es donde la corriente salta de 1 A a 0 en cada conmutación. El lazo de salida, en amarillo, recorre la bobina L de 100 µH, el condensador de salida Cout de 100 µF y la carga de 5 Ω, y vuelve por masa al diodo: su corriente es continua con un rizado triangular. Una nota marca el nodo sw como el que salta de 0 a 12 V.](figures/26-hot-loop.svg "El lazo caliente (Cin, MOSFET, diodo) lleva la corriente que salta; el de salida, una corriente suave")

Ese tramo es el **lazo caliente**. Todo el `di/dt` del convertidor está ahí, y la regla de oro del layout de potencia sale sola: **el lazo caliente tiene que tener el área más pequeña posible**. Un lazo de corriente es una espira: su inductancia y su capacidad de radiar campo magnético crecen con su área. El condensador de entrada (el cerámico, no el electrolítico) va pegado al MOSFET y al diodo, con pistas cortas y anchas, y la vuelta por masa justo debajo, en un plano. En un boost (capítulo 13), el lazo caliente es otro: el MOSFET, el diodo y el condensador de **salida**. Cada topología tiene el suyo, y se encuentra igual: buscando el tramo donde la corriente salta entre los dos estados.

## La inductancia parásita del lazo

Una pista o un cable tienen inductancia aunque nadie haya puesto una bobina: como regla práctica, del orden de 1 nH por milímetro para un conductor aislado, bastante menos si la vuelta va justo debajo en un plano de masa (los campos de ida y vuelta se cancelan). Un lazo caliente compacto, con el condensador cerámico pegado a los semiconductores, tiene unos pocos nanohenrios; uno hecho con el cerámico a 3 cm, o con cables en una placa de prototipos, unas decenas.

En el apagado, el MOSFET corta 1 A en unos nanosegundos, y esa corriente tiene que pasar de golpe al diodo, a través de la inductancia del lazo. En el encendido, la capacidad del diodo (y la del MOSFET) se carga a través de esa misma inductancia, y forman un circuito LC que oscila. La simulación del buck de referencia con el modelo del libro, cuatro placas a la vez: una con 2 nH en el lazo caliente, otra con 20 nH, la de 20 nH con un amortiguador RC en el diodo y la de 20 nH con flancos de puerta más lentos. La puerta es una fuente de impulsos de 12 a 0 V (como en los capítulos 12 y siguientes, en lugar del driver del capítulo 8), con flancos de 10 ns, o de 60 ns en la cuarta placa. La inductancia del lazo se reparte entre el lado del MOSFET y el del diodo. Primero, la biblioteca del libro (capítulo 1):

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
Cuatro placas del buck de referencia: el lazo caliente decide
.include potencia.lib
.subckt BUCK vin g out params: lpar=2n rs=1meg cs=1p
Rin vin vc 10m
Cin vc 0 22u
L1 vc s {lpar/2}
M1 sw g s s MIRF9540N
D1 a sw DSS34
L2 a 0 {lpar/2}
* Amortiguador RC en paralelo con el diodo (desconectado por defecto: 1 megohmio y 1 pF).
Rs sw sn {rs}
Cs sn a {cs}
L sw o 100u IC=1
RL o out 50m
Cout out e 100u IC=4.95
Resr e 0 50m
Rload out 0 5
.ends BUCK
Vin vin 0 12
Vg g 0 pulse(12 0 0 10n 10n 4.29u 10u)
Vlenta gl 0 pulse(12 0 0 60n 60n 4.24u 10u)
Xbuena vin g o1 BUCK lpar=2n
Xmala vin g o2 BUCK lpar=20n
Xamort vin g o3 BUCK lpar=20n rs=4.7 cs=1n
Xlenta vin gl o4 BUCK lpar=20n
.control
tran 0.5n 120u 100u 0.5n uic
meas tran pico_buena max v(xbuena.sw)
meas tran pico_mala max v(xmala.sw)
meas tran pico_amort max v(xamort.sw)
meas tran pico_lenta max v(xlenta.sw)
meas tran valle_buena min v(xbuena.sw)
meas tran valle_mala min v(xmala.sw)
meas tran valle_amort min v(xamort.sw)
print pico_buena  $ => 12,47 V ±2 %
print pico_mala  $ => 14,82 V ±2 %
print pico_amort  $ => 14,77 V ±2 %
print pico_lenta  $ => 12,49 V ±2 %
print valle_buena  $ => -1,20 V ±3 %
print valle_mala  $ => -3,99 V ±3 %
print valle_amort  $ => -1,42 V ±3 %
.endc
.end
```

Con 2 nH, el nodo de conmutación se pasa de los 12 V medio voltio al encender y baja a −1,2 V al apagar (la caída del diodo con el pico de corriente, más algo de inductancia). Con 20 nH, sube a 14,8 V y baja a −4 V. En el buck de referencia, con un MOSFET de 100 V y un diodo de 40 V, eso todavía no rompe nada; en un convertidor de 48 V con semiconductores de 60 V, el mismo error es una avería segura. Y en todos los casos, esos picos son energía de alta frecuencia oscilando en un lazo que radia.

Las otras dos placas muestran las dos curas cuando el layout ya no se puede cambiar:

- El **amortiguador RC** (*snubber*) en paralelo con el diodo, 4,7 Ω y 1 nF, se lleva la oscilación del apagado: el valle pasa de −4 a −1,4 V. Funciona porque la resistencia, del orden de la impedancia característica `√(L/C)` del LC parásito, absorbe la energía de la oscilación. El condensador tiene que ser bastante mayor que la capacidad parásita para que la resistencia actúe, y cada ciclo carga y descarga ese condensador: pierde `C·V²·f`, unos 14 mW aquí.
- Los **flancos lentos** (60 ns en lugar de 10) quitan el pico del encendido: con menos `di/dt`, la inductancia induce menos tensión. Cuestan pérdidas de conmutación.

```python
def p_amortiguador(c, v, f):
    return round(c * v**2 * f * 1000, 1)

def p_conmutacion(v, i, t_flancos, f):
    """La estimación del capítulo 7: la mitad de V·I durante cada flanco."""
    return round(0.5 * v * i * t_flancos * f * 1000)

print(p_amortiguador(1e-9, 12, 100e3), "mW")  # => 14.4 mW
print(p_conmutacion(12, 1.0, 2 * 20e-9, 100e3), p_conmutacion(12, 1.0, 2 * 60e-9, 100e3))  # => 24 72
```

Los dos parches cuestan rendimiento; el lazo pequeño, nada. Por eso el orden correcto es primero el layout y luego, si hace falta, el amortiguador.

## El nodo de conmutación

El nodo de conmutación (sw) es el otro foco: el que tiene el `dv/dt`. Toda la superficie de cobre unida a ese nodo es una placa de condensador que acopla los flancos a lo que tenga cerca, y una antena. Las reglas:

- **Tan pequeño como lo permita la corriente**: el cobre justo para unir MOSFET, diodo y bobina, sin regalarle superficie. Es el único nodo donde no se pone «cobre de sobra».
- **Lejos de lo sensible**: la realimentación del regulador, las entradas del ADC, los cristales de reloj, los conectores de señal. Una pista de realimentación que pasa bajo el nodo de conmutación recibe la inyección de la sección anterior en cada flanco.
- La **bobina** también importa: una bobina sin blindaje deja escapar campo magnético; una blindada lo encierra. Y el extremo del bobinado unido al nodo de conmutación se pone, si se puede, en el interior del bobinado, para que la capa exterior quede en el lado tranquilo.

## Masa: por dónde vuelve la corriente

«Masa» es un nombre, no un sitio: en el esquema es un símbolo que vale 0 V en todas partes, pero en la placa es cobre con resistencia e inductancia, y cada corriente que vuelve por él crea una caída. El error clásico es que la corriente de potencia y la referencia de una medida compartan un tramo de masa: la caída de la potencia se suma a la medida.

En baja frecuencia, la corriente vuelve por el camino de menor **resistencia**. En alta frecuencia (los flancos), por el de menor **inductancia**, que es el que encierra menos área con la ida: justo **debajo de la pista** de ida, si hay un plano de masa continuo. Por eso un plano de masa es tan eficaz y por eso cortarlo es tan dañino: una ranura en el plano bajo una pista obliga a la corriente de vuelta a rodearla, el lazo crece y con él la inductancia y la radiación.

Las reglas que salen de ahí:

- Un **plano de masa continuo** en una capa (en una placa de dos caras, la de abajo casi entera), sin ranuras bajo las pistas que llevan flancos.
- La masa del lazo caliente (el negativo del condensador de entrada y el ánodo del diodo) junta y corta, y unida al plano en un solo punto cerca de ellos; la masa de la parte de control (el microcontrolador, la referencia del ADC, la realimentación) se une al plano en un punto tranquilo, no en medio del camino de la corriente de potencia.
- Las medidas de tensión y de corriente se toman con **conexión Kelvin**: dos pistas propias que salen de los extremos de la resistencia de medida o del punto a medir, y no de la pista por la que pasa la corriente.
- El divisor de realimentación se conecta al condensador de salida, en el punto que se quiere regular, no a mitad de la pista de salida.

![Dos vistas desde arriba de la misma placa del buck. En la mala, arriba, el condensador de entrada Cin está a tres centímetros del MOSFET y del diodo, y las pistas de ida y vuelta forman un lazo caliente grande; la pista de realimentación pasa junto al nodo de conmutación y el plano de masa tiene una ranura bajo el lazo. En la buena, abajo, Cin está pegado al MOSFET M1 y al diodo D1, que forman un triángulo compacto con el lazo caliente mínimo; el nodo de conmutación es una isla pequeña entre M1, D1 y la bobina L; la bobina lleva al condensador de salida Cout y la realimentación sale con su propia pista de Cout, lejos del nodo de conmutación; la masa es un plano continuo con la vuelta del lazo caliente justo debajo.](figures/26-layout.svg "La misma placa dos veces: el lazo caliente y el nodo de conmutación deciden")

## El filtro de entrada

Aunque el lazo caliente sea perfecto, la corriente de entrada de un buck son pulsos de 1 A a 100 kHz (el condensador de entrada pone la diferencia con la media, pero no toda). Lo que no absorbe el condensador sale por los cables de alimentación: son las interferencias **conducidas**, y para frenarlas se pone un **filtro LC** delante del convertidor: una bobina en serie y el propio condensador de entrada.

El filtro funciona, y hay un efecto secundario que sorprende a todo el que lo ve por primera vez: puede hacer **oscilar** el convertidor. La razón es que un convertidor regulado, visto desde su entrada, es una **resistencia negativa**. Si la tensión de entrada sube, el lazo de control baja el ciclo de trabajo para mantener la salida; la potencia es la misma, así que la corriente de entrada **baja**. Más tensión, menos corriente: una pendiente negativa, `R_ent = −V²/P` a las frecuencias en que el lazo de control es rápido (por debajo de su frecuencia de cruce, capítulo 19). Un filtro LC con poco amortiguamiento, cargado con una resistencia negativa, es un oscilador.

```python
import math

v, p_ent = 12.0, 5.56                 # 5 W de salida con un 90 % de rendimiento
l, c, r_serie = 10e-6, 22e-6, 0.012   # filtro: 10 µH (10 mΩ) y el cerámico (2 mΩ)
z0 = math.sqrt(l / c)
f0 = 1 / (2 * math.pi * math.sqrt(l * c))
print(round(-v**2 / p_ent, 1), "ohmios")  # => -25.9 ohmios
print(round(z0, 3), round(f0))  # => 0.674 10730
print(round(z0**2 / r_serie, 1), "ohmios de pico")  # => 37.9 ohmios de pico
```

La impedancia de salida del filtro, en su resonancia, es aproximadamente `Z0²/R`, con R la resistencia en serie del lazo LC: con una bobina y un cerámico de muy buena calidad, 38 Ω. El **criterio de Middlebrook** (R. D. Middlebrook, 1976) dice que el convertidor con su filtro es estable, y su respuesta apenas cambia, si la impedancia de salida del filtro es **mucho menor** que el módulo de la impedancia de entrada del convertidor a todas las frecuencias. Aquí, 38 Ω frente a 26 Ω: no solo no es mucho menor, es mayor. El filtro oscilará.

![Esquema del filtro de entrada. La fuente de 12 V alimenta la bobina Lf de 10 µH, que llega al nudo de entrada del convertidor. En ese nudo, el condensador cerámico Cf de 22 µF va a masa y, en paralelo con él, la rama de amortiguamiento: la resistencia Rd de 0,68 Ω en serie con el condensador Cd de 100 µF. El nudo alimenta el buck, dibujado como un bloque que toma una potencia constante de 5,56 W.](figures/26-input-filter.svg "Filtro LC de entrada con su rama de amortiguamiento Rd-Cd delante del convertidor")

La cura es **amortiguar** el filtro sin perder su efecto a la frecuencia de conmutación. La forma clásica es una rama con una resistencia del orden de Z0 en serie con un condensador varias veces mayor que el del filtro, en paralelo con él: en continua no consume nada (el condensador bloquea), a la frecuencia de resonancia la resistencia absorbe la energía, y a 100 kHz el cerámico sigue mandando. Un electrolítico de 100 µF cuya ESR esté en torno a medio ohmio es, él solo, esa rama: por eso tantos convertidores llevan un electrolítico «que parece que sobra» al lado de los cerámicos.

Las dos versiones del filtro con un convertidor ideal que toma siempre 5,56 W (por encima de 6 V, como el bloqueo por baja tensión de un convertidor real), con un escalón de 11,5 a 12 V en la entrada a 1 ms para despertar la oscilación:

```spice
Filtro de entrada con y sin amortiguamiento delante de un convertidor de potencia constante
.subckt FILTRO ent sal params: rd=1meg cd=1p
Lf ent a 10u
Rlf a sal 10m
Cf sal e 22u
Resr e 0 2m
Rd sal d {rd}
Cd d 0 {cd}
.ends FILTRO
* Convertidor ideal: toma 5,56 W pase lo que pase, solo por encima de 6 V.
.subckt CARGA_P n params: p=5.56
Bp n 0 I=v(n) > 6 ? {p}/v(n) : 0
.ends CARGA_P
Vin vin 0 pulse(11.5 12 1m 1u 1u 1 2)
X1 vin s1 FILTRO
X2 vin s2 FILTRO rd=0.68 cd=100u
Xc1 s1 CARGA_P
Xc2 s2 CARGA_P
.control
tran 1u 20m 0 1u
meas tran pp_al_principio pp v(s1) from=2m to=3m
meas tran pp_sin pp v(s1) from=15m to=20m
meas tran pp_con pp v(s2) from=15m to=20m
print pp_al_principio  $ => 1,72 V ±5 %
print pp_sin  $ => 12,4 V ±5 %
print pp_con  $ => 0 V ±0,01
.endc
.end
```

Sin amortiguar, el escalón de medio voltio despierta una oscilación de 1,7 V pico a pico que **crece** hasta 12 V pico a pico: el convertidor entra y sale de su bloqueo por baja tensión a unos 11 kHz. Con la rama de amortiguamiento, el escalón se apaga y no queda nada. La impedancia de salida de los dos filtros, con un análisis en alterna:

```spice
Impedancia de salida del filtro de entrada, sin y con amortiguamiento
.subckt FILTRO ent sal params: rd=1meg cd=1p
Lf ent a 10u
Rlf a sal 10m
Cf sal e 22u
Resr e 0 2m
Rd sal d {rd}
Cd d 0 {cd}
.ends FILTRO
X1 0 s1 FILTRO
X2 0 s2 FILTRO rd=0.68 cd=100u
I1 0 s1 ac 1
I2 0 s2 ac 1
.control
ac dec 200 1k 1meg
meas ac z_sin max vm(s1)
meas ac z_con max vm(s2)
print z_sin  $ => 37,4 Ohm ±2 %
print z_con  $ => 0,705 Ohm ±2 %
.endc
.end
```

De 37 Ω a 0,7 Ω de pico: ahora sí es mucho menor que los 26 Ω del convertidor, y el criterio se cumple con un margen de más de 30 veces. Fíjate en que el problema solo aparece porque el filtro es **demasiado bueno**: con un electrolítico como único condensador de entrada, su ESR ya lo habría amortiguado. Los cerámicos de muy baja ESR y las bobinas de muy baja resistencia, que son justo lo que se elige para mejorar el rendimiento, son los que hacen oscilar los filtros. Y no hace falta poner una bobina para tener un filtro LC: los cables de alimentación ya tienen inductancia (del orden de un microhenrio por metro de lazo), y con un cerámico de entrada forman uno; con convertidores de baja tensión y mucha potencia, cuya resistencia negativa es pequeña, eso basta para que oscilen o para que la tensión de entrada se dispare al enchufarlos.

## Medir sin engañarse

Medir el nodo de conmutación con el osciloscopio tiene trampa: la pinza de masa de la sonda, con su cable de 15 cm, forma un lazo con la punta que recoge el campo magnético del lazo caliente, y su inductancia resuena con la capacidad de la punta. Lo que ves en pantalla puede ser la oscilación de tu sonda, no la del circuito:

```python
l_cable = 15 * 10e-9      # 15 cm a unos 10 nH/cm: una estimación
c_punta = 12e-12          # del orden de la capacidad de una sonda x10
f = 1 / (2 * math.pi * math.sqrt(l_cable * c_punta))
print(round(f / 1e6), "MHz")  # => 119 MHz
```

Una oscilación de unos 100 MHz que cambia cuando mueves el cable de masa es de la sonda. La forma correcta es quitar el capuchón y la pinza y usar el **muelle de masa** que traen las sondas, con la masa a milímetros de la punta, apoyado en el negativo del condensador de entrada o en el ánodo del diodo. La oscilación que siga ahí es del circuito.

Para las interferencias hay herramientas más baratas que una cámara de ensayos: una **sonda de campo cercano** (un lazo pequeño en la punta de un coaxial, que puedes hacer tú con un trozo de cable) conectada al osciloscopio o a un analizador de espectro, que pasada por encima de la placa encuentra el lazo que radia; y una **LISN** (red de estabilización de impedancia de línea) en la alimentación, que da a las interferencias conducidas una impedancia conocida para medirlas como lo haría el laboratorio.

## En la mesa

Necesitas el buck de referencia montado en los capítulos 12 y 14, con su carga de 5 Ω y el osciloscopio con una sonda ×10. La carga se calienta: no la toques.

1. Mide el nodo de conmutación con la pinza de masa larga de la sonda, enganchada a la masa del conector de entrada. Anota el pico al encender, el valle al apagar y la frecuencia de la oscilación que veas (con la base de tiempos en 20 ns/división).
2. Repite con el muelle de masa en el ánodo del diodo. El pico y la oscilación deberían bajar mucho: lo que desaparece era de la sonda.
3. Mide el valle al apagar con el muelle y compáralo con la tabla de la simulación: cerca de −1,2 V indica un lazo caliente de unos pocos nanohenrios; cerca de −4 V, de unos 20 nH, y es hora de acercar el cerámico de entrada.
4. Si tu placa oscila, prueba el amortiguador de la simulación: 4,7 Ω y 1 nF en serie, en paralelo con el diodo, con patillas cortas. La resistencia es pequeña pero disipa poco (14 mW).

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Pico del nodo, lazo de 2 nH / 20 nH | 12,5 V / 14,8 V | simulación de las cuatro placas |
| Valle del nodo, lazo de 2 nH / 20 nH | −1,2 V / −4,0 V | ídem |
| Valle con el amortiguador (20 nH) | −1,4 V | ídem |
| Oscilación de la sonda con la pinza larga | del orden de 100 MHz | estimación de la sección anterior |

Los valores de tu placa dependerán de su inductancia real, que no conoces de antemano: lo que importa es comparar las dos formas de medir y lo que cambia al poner el amortiguador. Cuidado con un detalle: un osciloscopio de 50 o 100 MHz no puede mostrar bien flancos de 10 ns ni oscilaciones de 100 MHz; verá menos pico del que hay.

## Avería

Un buck de referencia gobernado por el ATmega (como el del capítulo 22) se resetea solo de vez en cuando, sobre todo con la carga al máximo; con poca carga no pasa nunca. El ATmega tiene el detector de *brown-out* activado (capítulo 26 de *Electrónica digital*) y el registro MCUSR dice que los resets son de ese detector. Mides con el osciloscopio, con el muelle de masa:

- Entre VCC y GND del ATmega, en sus patillas: 5,0 V con picos de unos 1,5 V hacia abajo y hacia arriba, sincronizados con los flancos del nodo de conmutación.
- Entre la masa del ATmega y el negativo del condensador de salida: los mismos picos.
- El cable de masa de la placa del ATmega llega a la placa de potencia en el ánodo del diodo Schottky, «porque era el punto de masa más cercano».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El ánodo del diodo está **dentro del lazo caliente**. La corriente que salta de 1 A a 0 en cada conmutación pasa por el tramo de cobre que va del ánodo del diodo al negativo del condensador de entrada, y en su inductancia aparece `L · di/dt`. Unas decenas de nanohenrios bastan:

```python
di_dt = 1.0 / 20e-9
print([round(l * di_dt, 2) for l in (10e-9, 30e-9)])  # => [0.5, 1.5]
```

Con unos 30 nH en el tramo compartido, 1,5 V en cada flanco. La masa del ATmega «salta» con el lazo caliente respecto a todo lo demás, y su alimentación, medida en sus propias patillas, recibe los picos. Con la carga al máximo, la corriente que se conmuta es mayor, los picos crecen y alguno cruza el umbral del *brown-out*. Con poca carga, no llega.

La solución es de layout, no de componentes: llevar la masa del ATmega al **negativo del condensador de salida** (o al plano de masa en un punto fuera del lazo caliente), donde la corriente es continua, y poner su condensador de desacoplo de 100 nF pegado a sus patillas. El lazo caliente se queda con su masa propia, corta, unida al resto en un solo punto. Fíjate en que el síntoma era un reset «aleatorio» y la causa, un cable bien soldado: el esquema no tenía ningún error.
</details>

## Resumen

- Un convertidor conmutado genera interferencias porque cambia deprisa la corriente (`di/dt`, en los lazos) y la tensión (`dv/dt`, en el nodo de conmutación). El espectro de la onda trapezoidal cae 20 dB/década a partir de `1/(π·t_on)` y 40 dB/década a partir de `1/(π·t_r)`.
- El **lazo caliente** es el tramo por el que la corriente salta entre los dos estados: en el buck, condensador de entrada, MOSFET y diodo. Su área decide su inductancia y su radiación: el cerámico de entrada va pegado a los semiconductores.
- La inductancia parásita del lazo provoca picos y oscilaciones en el nodo de conmutación: con el modelo del libro, de +0,5 V y −1,2 V con 2 nH a +2,8 V y −4 V con 20 nH. Un amortiguador RC o flancos más lentos los reducen, a costa de pérdidas.
- El nodo de conmutación se hace pequeño y se aleja de lo sensible. La masa es un plano continuo, sin ranuras bajo las pistas con flancos; la corriente de alta frecuencia vuelve justo debajo de su pista de ida. Las medidas, con conexión Kelvin.
- Un convertidor regulado es una resistencia negativa (`−V²/P`) para su filtro de entrada. Según Middlebrook, la impedancia de salida del filtro tiene que ser mucho menor; se consigue amortiguando con una rama RC o con la ESR de un electrolítico. Los cables de alimentación también forman un filtro.
- La masa de la electrónica de control nunca se toma dentro del lazo caliente: allí salta `L·di/dt` en cada flanco.
- Medir el nodo de conmutación pide el muelle de masa de la sonda: la pinza larga añade su propia oscilación.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el lazo caliente de un buck es el de entrada y el de un boost es el de salida?</summary>

Porque el lazo caliente es donde la corriente **salta** entre los dos estados del convertidor. En el buck, la bobina está en el lado de salida: su corriente es continua, y es la entrada la que ve pulsos (por el MOSFET en un estado, por nada en el otro), así que el tramo condensador de entrada–MOSFET–diodo es el que cambia de golpe. En el boost (capítulo 13), la bobina está en la entrada y la corriente de entrada es continua; lo que salta es la corriente que llega al condensador de **salida**, que unas veces viene por el diodo y otras no. El lazo caliente del boost es MOSFET–diodo–condensador de salida, y es ese condensador el que va pegado a los semiconductores.

La regla general: dibuja la corriente en los dos estados y marca los tramos que solo conducen en uno. Esos tramos, cerrados por el condensador que los alimenta, son el lazo caliente.
</details>

<details class="ej" markdown="1">
<summary>2. Diseña la rama de amortiguamiento para un filtro de 4,7 µH con un cerámico de 10 µF delante de un convertidor de 10 W alimentado a 5 V.</summary>

La impedancia característica y la resistencia negativa del convertidor:

```python
l, c = 4.7e-6, 10e-6
z0 = math.sqrt(l / c)
r_neg = 5.0**2 / (10 / 0.9)            # 90 % de rendimiento
print(round(z0, 3), round(r_neg, 2))  # => 0.686 2.25
```

La rama clásica lleva una resistencia del orden de Z0, unos 0,68 Ω, en serie con un condensador de 4 a 10 veces el del filtro, 47 µF. Con ella, la impedancia de pico del filtro queda en torno a Z0 o algo más, 0,7–1 Ω, frente a los 2,25 Ω del convertidor: el criterio se cumple, pero con poco margen, porque un convertidor de baja tensión y mucha potencia tiene una resistencia negativa pequeña. Para más margen hay que bajar Z0: más capacidad y menos inductancia en el filtro (por ejemplo, 2,2 µH con 22 µF dan 0,32 Ω). Compruébalo siempre con una simulación como la del capítulo, con el convertidor de potencia constante y un escalón en la entrada.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el layout de una placa generada con ayuda de una herramienta automática: el buck de 5 V tiene el condensador de entrada en la otra cara de la placa, conectado con dos vías, y la pista de realimentación pasa por debajo de la bobina. ¿Qué cambiarías y por qué?</summary>

Las dos cosas, por este orden:

1. **El condensador de entrada**, a la misma cara que el MOSFET y el diodo y pegado a ellos. Con dos vías y el recorrido por la otra cara, el lazo caliente incluye el espesor de la placa y las vías (cada una, del orden de un nanohenrio), y probablemente varios milímetros de pista: decenas de nanohenrios, picos en el nodo de conmutación y más radiación. Si no cabe en la misma cara, al menos justo debajo de los semiconductores y con varias vías en paralelo para cada terminal, que reducen la inductancia.
2. **La realimentación**, lejos de la bobina y del nodo de conmutación, tomada del condensador de salida con su propia pista, y con el divisor junto al pin del controlador (la parte de alta impedancia, la más corta). El campo de la bobina y el `dv/dt` del nodo inducen ruido en una pista que va a una entrada de alta impedancia, y ese ruido entra en el lazo de control como si fuera error en la salida.

Las herramientas de enrutado automático no saben qué corriente lleva cada pista ni cuál es el lazo caliente; por eso las placas de potencia se colocan y se enrutan a mano en la zona de potencia, y la herramienta, como mucho, hace el resto.
</details>
