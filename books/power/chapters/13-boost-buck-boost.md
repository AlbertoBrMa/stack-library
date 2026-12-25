# Boost y buck-boost

El buck solo sabe bajar: su salida es una fracción `D` de la entrada. Pero muchas veces hace falta lo contrario. Un USB da 5 V y la tira de LED pide 12 V; una celda de litio da entre 3 y 4,2 V y el microcontrolador quiere 3,3 V justos, ni más ni menos; un amplificador operacional necesita una alimentación negativa que la placa no tiene. Con los mismos cuatro componentes del buck (un interruptor, un diodo, una bobina y un condensador), colocados de otra manera, se consigue subir la tensión o darle la vuelta.

En este capítulo aplicarás el balance voltios-segundo del capítulo 12 al **boost** (elevador) y al **buck-boost** inversor, verás por qué la ganancia de un boost no puede crecer sin límite aunque la fórmula ideal diga que sí, y descubrirás las dos trampas del boost que más montajes rompen: la salida no se puede desconectar de la entrada, y sin carga la tensión sube hasta que algo cede.

## El boost: la bobina en la entrada

El boost reordena las piezas del buck: la bobina va de la entrada al nodo de conmutación, el interruptor (ahora un MOSFET de canal N, con la fuente a masa) va de ese nodo a masa, y el diodo, del nodo a la salida.

![Esquema eléctrico del boost. Una fuente Vin de 5 V, con el condensador Cin de 22 µF en paralelo, alimenta la bobina L de 100 µH (resistencia de hilo 50 mΩ), que llega al nodo sw. Del nodo sw baja el MOSFET de canal N M1 (modelo MIRLZ44N), con el drenador en sw y la fuente a masa, y su puerta recibe una señal de 0 a 5 V. Del nodo sw sale también el diodo Schottky D1 (DSS34), con el ánodo en sw y el cátodo en el nodo de salida sal. En la salida están el condensador Cout de 100 µF, con 50 mΩ de resistencia serie, y la carga de 48 Ω, ambos a masa.](figures/13-boost.svg "El boost: con el MOSFET cerrado la bobina se carga desde la entrada; al abrirse, su tensión se suma a la de la entrada y empuja la corriente por el diodo hasta la salida")

Los dos estados:

- **MOSFET cerrado** (durante `D·T`): el nodo `sw` está a masa. La bobina tiene toda la entrada en sus bornes, `vL = Vin`, y su corriente sube. El diodo tiene el ánodo a 0 V y el cátodo a la salida: no conduce, y la carga se alimenta solo del condensador de salida.
- **MOSFET abierto** (durante `(1 − D)·T`): la corriente de la bobina no puede pararse, así que el nodo `sw` sube hasta que el diodo conduce y la entrega a la salida. Ahora `vL = Vin − Vsal`, negativa, y la corriente baja.

El balance voltios-segundo:

```text
Vin · D·T  =  (Vsal − Vin) · (1 − D)·T      →      Vsal = Vin / (1 − D)
```

La salida es siempre **mayor** que la entrada: con `D = 0` el MOSFET nunca se cierra y la salida es la entrada menos un diodo; con `D = 0,5`, el doble; con `D = 0,9`, diez veces. La idea física: durante el encendido, la bobina almacena energía tomada de la entrada; durante el apagado, la entrega a la salida **sumando** su tensión a la de la fuente, igual que una persona que sube una cuesta en bicicleta tras coger carrerilla.

Para pasar de 5 V a 12 V con 0,25 A de carga (48 Ω), los números ideales:

```python
vin, vsal, i_sal = 5.0, 12.0, 0.25
l, f = 100e-6, 100e3
d = 1 - vin / vsal
print(round(d, 4))  # => 0.5833
i_l = i_sal / (1 - d)          # corriente media de la bobina
print(round(i_l, 3))  # => 0.6
di = vin * d / (l * f)         # rizado de corriente, del estado encendido
print(round(di, 3))  # => 0.292
print(round(i_l + di / 2, 3))  # => 0.746
```

La corriente media de la bobina, 0,6 A, es **mayor** que la de la carga: la bobina lleva la corriente de **entrada**, y por conservación de la energía `Vin·Iin = Vsal·Isal`, así que `Iin = Isal·Vsal/Vin = Isal/(1 − D)`. El boost es el espejo del buck: sube la tensión y baja la corriente.

## Dónde está el rizado en un boost

En el buck, la bobina está en la salida y le da una corriente continua con un pequeño rizado; el condensador de salida lo tiene fácil. En el boost es al revés:

- **La entrada** ve la corriente de la bobina: continua, con su diente de sierra. El condensador de entrada sufre poco.
- **La salida** ve la corriente del diodo, que son **pulsos**: cero durante `D·T` (la carga vive del condensador) y la corriente de la bobina, entre 0,45 y 0,75 A, durante el resto.

Durante `D·T`, el condensador de salida entrega toda la corriente de la carga sin recibir nada: pierde `Isal·D·T` de carga. Y cuando el diodo empieza a conducir, la corriente del condensador salta de `−Isal` a `I_pico − Isal`, y ese salto multiplicado por la ESR es un escalón de tensión:

```python
i_sal, d, f, c, esr = 0.25, 0.5833, 100e3, 100e-6, 0.050
dv_c = i_sal * d / (f * c)
i_pico = 0.746
dv_esr = i_pico * esr
print(round(dv_c * 1e3, 1))  # => 14.6
print(round(dv_esr * 1e3, 1))  # => 37.3
print(round((dv_c + dv_esr) * 1e3))  # => 52
```

Con una cuarta parte de la corriente del buck de referencia y los mismos condensadores, el rizado de salida es más del triple: el boost necesita mejores condensadores de salida que el buck para la misma potencia, y la corriente eficaz que los calienta es mucho mayor. El buck-boost hereda lo peor de los dos: pulsos a la entrada y a la salida.

## La simulación del boost

El MOSFET de lado bajo es el MIRLZ44N, de nivel lógico: con 5 V en la puerta conduce del todo (R_DS(on) de unos 21 mΩ con el modelo, capítulo 1), así que puede moverlo directamente un pin del ATmega con una resistencia de puerta, o mejor un driver de lado bajo (capítulo 8). Aquí, una fuente PULSE de 0 a 5 V con `D = 0,6`, algo más que el ideal para compensar las pérdidas. Los modelos son los del capítulo 1:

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
Boost de 5 V a 12 V con 0,25 A
.include potencia.lib
Vin vin 0 5
Cin vin 0 22u
L1 vin l 100u
RL1 l sw 50m
Vg g 0 PULSE(0 5 0 20n 20n 6u 10u)
M1 sw g 0 0 MIRLZ44N
D1 sw sal DSS34
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 48
.control
tran 20n 15m 0 20n uic
meas tran vsal avg v(sal) from=14m to=15m
meas tran rizado pp v(sal) from=14.9m to=15m
meas tran di pp i(L1) from=14.9m to=15m
meas tran il avg i(L1) from=14m to=15m
meas tran vswmax max v(sw) from=14.9m to=15m
meas tran ient avg i(vin) from=14m to=15m
let eta = vsal*vsal/48/(-5*ient)
print vsal  $ => 12,13 V
print rizado  $ => 69 mV ±5 %
print di  $ => 0,30 A ±2 %
print il  $ => 0,638 A
print vswmax  $ => 12,57 V
print eta  $ => 0,961
.endc
.end
```

Con `D = 0,6` (el ideal para 12 V sería 0,583) salen 12,13 V: el ideal con 0,6 serían 12,5 V, y la diferencia son las caídas, como en el buck. El rizado de salida, 69 mV, está por encima de la estimación de 52 mV porque el pico real de corriente es algo mayor (la bobina lleva 0,64 A de media, no 0,6) y porque el escalón de la ESR se suma a la caída capacitiva en el peor instante. El nodo `sw`, cuando conduce el diodo, sube a 12,57 V: la salida más la caída del Schottky. Y el rendimiento es del 96 %, alto porque el MOSFET de lado bajo es muy bueno y la corriente es pequeña.

## Los límites de la ganancia

La fórmula ideal `1/(1 − D)` sube sin límite al acercarse `D` a 1. La realidad no. Con `D` cerca de 1, la bobina pasa casi todo el tiempo cargándose y apenas tiene tiempo para entregar; para que la salida reciba la misma potencia, la corriente de la bobina, `Isal/(1 − D)`, tiene que ser enorme, y las pérdidas en su resistencia crecen con el cuadrado. Llamando `r` a la resistencia de pérdidas en serie con la bobina (su DCR más la del MOSFET y el diodo, en una aproximación sencilla) y `R` a la carga, el balance de potencias da:

```text
Vsal / Vin = 1/(1 − D) · 1 / (1 + r / (R·(1 − D)²))
```

La ganancia tiene un máximo, aproximadamente `½·√(R/r)`, cuando `(1 − D)² = r/R`. Por encima de ese `D`, aumentar el ciclo de trabajo **baja** la salida: el convertidor se dedica a calentar su propia bobina. Con `r = 0,1 Ω` y la carga de 48 Ω:

```python
from math import sqrt

def ganancia_boost(d, r, carga):
    off = 1 - d
    return 1 / off / (1 + r / (carga * off**2))

r, carga = 0.1, 48.0
for d in (0.5, 0.8, 0.9, 0.95, 0.98):
    print(d, round(ganancia_boost(d, r, carga), 2), round(1 / (1 - d), 1))
d_max = 1 - sqrt(r / carga)
print(round(d_max, 3), round(ganancia_boost(d_max, r, carga), 1))  # => 0.954 11.0
```

```text
0.5 1.98 2.0
0.8 4.75 5.0
0.9 8.28 10.0
0.95 10.91 20.0
0.98 8.05 50.0
```

Con estas pérdidas, el máximo es de unas 11 veces, con `D ≈ 0,95`, y por encima la ganancia cae. Con más carga (`R` menor), el máximo baja: un boost que da 5 V → 48 V en vacío puede no dar ni 30 V con su carga nominal. En la práctica, nadie diseña un boost por encima de `D ≈ 0,8–0,85`: además de la ganancia, el tiempo de apagado se hace tan corto que el diodo no llega a entregar la corriente, y los picos de corriente obligan a sobredimensionarlo todo. Para relaciones de más de cinco o seis veces se usan convertidores con transformador (capítulo 15) o boost en cascada.

![Gráfica de la relación Vsal/Vin frente al ciclo de trabajo D, de 0 a 1, con el eje vertical de 0 a 6. La recta del buck, D, va de 0 a 1. La curva ideal del boost, 1/(1 − D), empieza en 1 y crece cada vez más deprisa hasta salirse de la gráfica hacia D = 0,83. La del buck-boost, D/(1 − D), empieza en 0, vale 1 en D = 0,5 y se sale hacia D = 0,86. Una curva discontinua, el boost con una resistencia de pérdidas del 1 % de la carga, sigue a la ideal hasta D ≈ 0,6, se separa, llega a un máximo de 5 en D = 0,9 y cae bruscamente hasta 1 cerca de D = 1.](figures/13-gain-curves.svg "Ganancia ideal del buck, del boost y del buck-boost; la curva discontinua es un boost con pérdidas, que tiene un máximo y luego cae")

!!! nota "La ganancia se da la vuelta: el cero en el semiplano derecho"
    En el boost, si el lazo de control aumenta `D` para subir la salida, en el primer instante la salida **baja**: el diodo conduce menos tiempo en ese periodo, y la bobina todavía no ha tenido tiempo de cargar más corriente. Solo después de varios periodos, con más corriente en la bobina, la salida sube. Esta respuesta «al revés» es un cero en el semiplano derecho, y limita la velocidad a la que se puede controlar un boost o un buck-boost. El buck no lo tiene. La parte IV lo trata con el modelo promediado.

## El boost no se puede apagar

Mira otra vez el esquema: con el MOSFET abierto, de la entrada a la salida hay un camino de continua por la bobina y el diodo. **Un boost con el MOSFET apagado no desconecta la carga**: le deja la entrada menos un diodo. Tres consecuencias:

1. **Un cortocircuito en la salida no lo protege el MOSFET.** La corriente pasa de la fuente a la salida por la bobina y el diodo, y ningún controlador puede limitarla abriendo el interruptor. Lo para el fusible, el límite de la fuente o el humo. Los boost integrados para baterías añaden un MOSFET de desconexión en serie (*true shutdown*), o se protegen con un fusible rearmable (capítulo 10).
2. **El arranque es un pico de corriente.** Al conectar, el condensador de salida descargado está unido a la entrada por la bobina y el diodo: se carga de golpe y la bobina y el condensador forman un circuito resonante que puede subir la salida por encima de la entrada antes de que el controlador haga nada. Los controladores reales arrancan con un *soft-start* (capítulo 22).
3. **No sirve para bajar.** Si la entrada es mayor que la salida deseada, el boost no puede hacer nada. Para una celda de litio (de 3 a 4,2 V) que debe dar 3,3 V justos, ni el buck ni el boost sirven: hace falta un convertidor que pueda hacer las dos cosas.

## El buck-boost inversor

El buck-boost clásico pone la bobina de `sw` a masa: el interruptor de lado alto (el MIRF9540N del buck) la carga desde la entrada y, al abrirse, la bobina descarga su corriente a través del diodo en el condensador de salida... **por debajo de masa**.

![Esquema eléctrico del buck-boost inversor. Una fuente Vin de 12 V, con el condensador Cin de 22 µF en paralelo, alimenta la fuente del MOSFET de canal P M1 (modelo MIRF9540N), cuya puerta alterna entre 12 V y 0 V. El drenador de M1 es el nodo sw. Del nodo sw baja la bobina L de 100 µH hasta masa. Del nodo sw sale el diodo Schottky D1 (DSS34) hacia la derecha, con el cátodo en sw y el ánodo en la salida sal, que queda a −5 V. De la salida bajan a masa el condensador Cout de 100 µF y la carga de 10 Ω.](figures/13-buck-boost.svg "El buck-boost inversor: la bobina se carga desde la entrada y se descarga en la salida a través del diodo, empujando la salida por debajo de masa")

- **MOSFET cerrado**: `vL = Vin`, la corriente de la bobina sube (hacia masa). El diodo tiene el cátodo a 12 V: no conduce. La carga vive del condensador.
- **MOSFET abierto**: la corriente de la bobina sigue saliendo de `sw` hacia masa, así que tiene que entrar por `sw` desde el diodo, que la saca de la salida: el condensador de salida se carga **negativamente**. `vL = Vsal`, negativa.

Balance: `Vin·D = −Vsal·(1 − D)`, es decir, `Vsal = −Vin·D/(1 − D)`. Con `D < 0,5`, la salida (en valor absoluto) es menor que la entrada; con `D > 0,5`, mayor. Para obtener −5 V desde 12 V con 0,5 A:

```python
vin, vsal, i_sal, l, f = 12.0, 5.0, 0.5, 100e-6, 100e3   # vsal en valor absoluto
d = vsal / (vin + vsal)
print(round(d, 4))  # => 0.2941
i_l = i_sal / (1 - d)
print(round(i_l, 3))  # => 0.708
di = vin * d / (l * f)
print(round(di, 3))  # => 0.353
```

En el buck-boost, la bobina lleva la suma de las corrientes de entrada y de salida (`Iin + Isal = Isal/(1 − D)`), y el interruptor y el diodo tienen que aguantar `Vin + |Vsal|`, 17 V aquí. Son más esfuerzos que en un buck o un boost de la misma potencia: el precio de poder hacer las dos cosas.

```spice
Buck-boost inversor de 12 V a -5 V con 0,5 A
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Vg g 0 PULSE(12 0 0 20n 20n 3.1u 10u)
M1 sw g vin vin MIRF9540N
L1 sw l 100u
RL1 l 0 50m
D1 sal sw DSS34
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 10
.control
tran 20n 10m 0 20n uic
meas tran vsal avg v(sal) from=9m to=10m
meas tran rizado pp v(sal) from=9.9m to=10m
meas tran di pp i(L1) from=9.9m to=10m
meas tran il avg i(L1) from=9m to=10m
meas tran ient avg i(vin) from=9m to=10m
let eta = vsal*vsal/10/(-12*ient)
print vsal  $ => -5,03 V
print rizado  $ => 76 mV ±5 %
print di  $ => 0,373 A ±2 %
print il  $ => 0,735 A
print eta  $ => 0,913
.endc
.end
```

Con `D = 0,31` sale −5,03 V, con un rendimiento del 91 %: menos que el buck de referencia, porque el MOSFET de canal P conduce una corriente mayor (la de la bobina) y los pulsos de salida llevan más corriente eficaz por el condensador. El rizado, 76 mV, refleja lo mismo que en el boost: los pulsos del diodo en la salida.

### Otros convertidores que suben y bajan

El inversor es sencillo, pero da la vuelta a la tensión, y a menudo no se quiere. Hay alternativas que suben y bajan sin invertir, y que conviene reconocer en un esquema:

- **Buck-boost de cuatro interruptores**: un buck seguido de un boost compartiendo la bobina, con dos MOSFET en cada lado. Con la entrada por encima de la salida trabaja como buck; por debajo, como boost; cerca, alterna. Es lo que llevan los cargadores USB-C que tienen que dar de 5 a 20 V desde una batería de varias celdas, y los reguladores de 3,3 V para una celda de litio.
- **SEPIC**: un boost seguido de un condensador de acoplo y una segunda bobina (a menudo, las dos en el mismo núcleo). Salida positiva, `Vsal = Vin·D/(1 − D)`, como el buck-boost pero sin invertir, y con la entrada continua como un boost. A cambio, dos bobinas y un condensador por el que pasa toda la corriente.
- **Ćuk**: la salida invertida, como el buck-boost, pero con corriente continua en la entrada y en la salida (bobinas a los dos lados). Menos rizado y menos interferencias, más componentes.
- **Flyback**: un buck-boost en el que la bobina tiene dos devanados. Da aislamiento y cualquier relación de tensiones con la relación de vueltas. Es el capítulo 15.

## La corriente crítica y el boost sin carga

Como en el buck, si la corriente media de la bobina baja de `ΔI/2`, el boost pasa a modo discontinuo. La corriente de la bobina es la de la entrada, `Isal/(1 − D)`, así que la carga crítica es:

```python
vin, l, f, d, vsal = 5.0, 100e-6, 100e3, 0.5833, 12.0
di = vin * d / (l * f)
i_sal_crit = di / 2 * (1 - d)
print(round(i_sal_crit * 1e3, 1))  # => 60.8
print(round(vsal / i_sal_crit))  # => 197
```

Por debajo de unos 61 mA (cargas de más de unos 200 Ω), el boost de 5 a 12 V trabaja en discontinuo. Y aquí está la segunda trampa del boost. En discontinuo, cada periodo la bobina se carga desde cero hasta `I_pico = Vin·D·T/L` y entrega **toda** su energía, `½·L·I_pico²`, a la salida, pase lo que pase en la salida. Con `D` fijo, el boost en discontinuo es una **fuente de potencia constante**: si la carga es pequeña, la tensión sube hasta que la carga consume esa potencia (`V²/R = P`). Sin carga, la tensión sube indefinidamente: primero revienta el condensador de 16 V, o el MOSFET entra en avalancha, lo que llegue antes.

```python
vin, l, t, d = 5.0, 100e-6, 10e-6, 0.6
i_pico = vin * d * t / l
p_bobina = 0.5 * l * i_pico**2 / t     # energía entregada por segundo
print(round(i_pico, 3), round(p_bobina, 3))  # => 0.3 0.45
```

0,45 W: la energía que la bobina transfiere cada segundo de la entrada al condensador; a eso se suma la potencia que la entrada aporta directamente mientras el diodo conduce. Con un `D` fijo de 0,6 y una carga de 1 kΩ, la salida sube a más de 20 V, como verás en la avería. Por eso un boost **siempre** lleva lazo de control o, como mínimo, una protección de sobretensión que deje de conmutar cuando la salida pase de un límite.

## En la mesa

Monta el boost de 5 V a 12 V: fuente de laboratorio a 5 V con el límite de corriente en 1 A, la bobina de 100 µH del capítulo 12, el IRLZ44N, el SS34, un electrolítico de 100 µF y **25 V** a la salida (no de 16 V: verás por qué en la avería) y un cerámico de 22 µF en la entrada. La carga, una resistencia de 47 Ω y 5 W (el valor normalizado más cercano a 48 Ω; disipa unos 3 W y se calienta). La puerta, desde el ATmega con el Timer1 en fast PWM a 100 kHz (`ICR1 = 159`, `OCR1A = 95` para un 60 %), a través de una resistencia de 22 Ω, o desde un generador de 0 a 5 V. Pon una resistencia de 10 kΩ de la puerta a masa: si el pin queda flotando al reiniciar el ATmega, el MOSFET no debe quedarse cerrado con la bobina en cortocircuito sobre la fuente.

Valores esperados (simulados): salida de 12,1 V, unos 70 mV de rizado de salida (depende de tu condensador), el nodo `sw` saltando entre 0 y 12,6 V, unos 0,63 A de entrada. Cambia `OCR1A` y comprueba que la salida sigue a `Vin/(1 − D)` mientras `D` es moderado. **No subas `D` por encima de 0,8** con esta carga: la corriente de entrada pasaría de 2 A.

Luego monta el inversor de 12 V a −5 V con el MIRF9540N y el driver de lado alto del capítulo 8, una carga de 10 Ω y 5 W y el electrolítico con el **positivo a masa** (la salida es negativa). Valores esperados: −5,0 V con un 31 % de ciclo de trabajo y unos 0,23 A de entrada.

## Avería

Has montado el boost de 5 a 12 V con un electrolítico de 16 V a la salida y funciona bien con la carga de 47 Ω. Desconectas la carga para cambiarla por el circuito final, que de momento solo tiene un LED piloto con su resistencia (en total, alrededor de 1 kΩ). Al cabo de unos segundos, el condensador de salida se calienta y su tapa se abomba; el multímetro marca más de 20 V en la salida.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El ciclo de trabajo es fijo (60 %) y no hay lazo de control. Con 1 kΩ de carga, unos 22 mA a 22 V, el boost está muy por debajo de la corriente crítica (61 mA): trabaja en **discontinuo** y entrega una potencia casi constante, la que la bobina transfiere en cada periodo, más lo que aporta la entrada. Para disipar esa potencia en 1 kΩ, la salida sube hasta donde `V²/R` la iguala. Simulado (`ic=22.2` arranca el condensador cerca del valor final para no simular décimas de segundo de carga lenta):

```spice
Boost con D fijo y casi sin carga
.include potencia.lib
Vin vin 0 5
Cin vin 0 22u
L1 vin l 100u
RL1 l sw 50m
Vg g 0 PULSE(0 5 0 20n 20n 6u 10u)
M1 sw g 0 0 MIRLZ44N
D1 sw sal DSS34
C1 sal c 100u ic=22.2
RC1 c 0 50m
Rcarga sal 0 1k
.control
tran 50n 30m 0 50n uic
meas tran vsal avg v(sal) from=29m to=30m
print vsal  $ => 22,2 V ±2 %
.endc
.end
```

22 V en un condensador de 16 V: por encima de su tensión nominal, la capa de óxido del electrolítico (capítulo 4) conduce, se calienta, genera gas y abomba la tapa; si sigue, abre la válvula de seguridad o revienta. El MOSFET aguanta 55 V; con 10 kΩ de carga, la salida pasaría de esa cifra y el MOSFET entraría en avalancha cada periodo.

La solución tiene tres niveles: cambiar ya el condensador (está dañado aunque vuelva a funcionar: su ESR y su corriente de fugas han subido) por uno de 25 V o 35 V; no dejar nunca un boost sin lazo de control y con poca carga; y, en el diseño final, añadir una protección de sobretensión (un divisor de la salida a un comparador, o a una entrada del ATmega, que corte el PWM por encima de, por ejemplo, 14 V) y un TVS a la salida (capítulo 10) como última barrera.
</details>

## Resumen

- El boost pone la bobina en la entrada y el interruptor a masa: `Vsal = Vin/(1 − D)`, siempre por encima de la entrada. La bobina lleva la corriente de entrada, `Isal/(1 − D)`.
- El buck-boost inversor pone la bobina a masa: `Vsal = −Vin·D/(1 − D)`, por encima o por debajo de la entrada en valor absoluto. Su bobina lleva `Iin + Isal` y sus semiconductores aguantan `Vin + |Vsal|`.
- En el boost y el buck-boost, la salida recibe pulsos de corriente: más rizado y más corriente eficaz en el condensador de salida que en un buck de la misma potencia.
- Las pérdidas limitan la ganancia del boost a un máximo de unas `½·√(R/r)` veces; por encima de ese `D`, la salida baja. En la práctica, `D` no pasa de 0,8–0,85.
- El boost no desconecta la salida de la entrada: ni protege de un cortocircuito ni puede bajar la tensión.
- En discontinuo y con `D` fijo, el boost es una fuente de potencia constante: sin carga, la salida sube hasta romper algo. Siempre con lazo de control o protección de sobretensión.
- El SEPIC, el Ćuk y el buck-boost de cuatro interruptores suben y bajan sin invertir; el flyback es un buck-boost con transformador.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un boost alimentado con 3,7 V (una celda de litio) da 5 V y 1 A a un dispositivo USB. ¿Qué corriente media sale de la celda si el rendimiento es del 90 %? ¿Y cuando la celda baja a 3,0 V?</summary>

Por conservación de la energía, `Iin = Psal/(η·Vin)`:

```python
psal, eta = 5.0 * 1.0, 0.90
for vin in (3.7, 3.0):
    print(vin, round(psal / (eta * vin), 2))
```

```text
3.7 1.5
3.0 1.85
```

1,5 A con la celda llena y 1,85 A cuando está baja, y eso sin contar el rizado (el pico de la bobina será algo mayor). La corriente de entrada de un boost **sube** al descargarse la batería, justo cuando su resistencia interna es mayor (capítulo 23): la tensión en bornes cae aún más y el ciclo de trabajo tiene que subir. Por eso la bobina, el MOSFET y la protección de la celda se dimensionan con la tensión mínima de la batería, no con la nominal.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Por qué el boost de la simulación tiene mejor rendimiento (96 %) que el buck de referencia (94 %), si los dos usan el mismo diodo y la misma bobina?</summary>

Por las corrientes. En el boost, el diodo lleva la corriente de salida de media, 0,25 A, y pierde unos `0,25 · 0,35 ≈ 0,09 W`; en el buck lleva `(1 − D)·1 A ≈ 0,57 A` y pierde 0,21 W. La bobina lleva 0,64 A en el boost frente a 1 A en el buck: `0,64² · 0,05 ≈ 0,02 W` frente a 0,05 W. Y el MOSFET del boost es el IRLZ44N, de canal N y unos 21 mΩ, frente a los 93 mΩ del IRF9540N de canal P, con una corriente eficaz además menor. La potencia de salida del boost es de 3,1 W frente a 4,8 W, así que la comparación no es entre convertidores de la misma potencia; con 1 A de salida, el boost tendría 2,4 A en la bobina y su rendimiento caería por debajo del del buck.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para sacar −12 V a 50 mA de un raíl de 5 V para un amplificador operacional, un buck-boost inversor con un MOSFET de 20 V y un diodo de 20 V. ¿Lo aceptas?</summary>

El interruptor y el diodo de un buck-boost ven `Vin + |Vsal|`: 5 + 12 = 17 V en régimen permanente, más los picos de la inductancia parásita en cada conmutación, que fácilmente añaden varios voltios. Un componente de 20 V se queda con un margen de solo el 15 %, cuando lo habitual es pedir al menos un 20–30 % (capítulo 2). Mejor 30 V o 40 V, que cuestan lo mismo.

Además, la ganancia: `D = 12/(5 + 12) ≈ 0,71`, razonable. Y para 50 mA, con 0,6 W de salida, un buck-boost con bobina es posible, pero también lo son una bomba de carga (capítulo 16) seguida de un regulador lineal negativo, o un pequeño convertidor integrado: con tan poca corriente, la simplicidad pesa más que el rendimiento. Lo que no hay que aceptar es el margen de tensión.
</details>
