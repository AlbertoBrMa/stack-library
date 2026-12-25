# Semiconductores de potencia

Un 1N4148 y un 1N4007 son los dos «diodos», y un BS170 y un IRLZ44N los dos «MOSFET de canal N». Pero si cambias uno por otro en un convertidor, el circuito deja de funcionar, se calienta o revienta. Los semiconductores de potencia están hechos de las mismas uniones PN y los mismos canales que viste en *Electrónica analógica* (capítulos 2, 5 y 6), pero diseñados con otras prioridades: conducir amperios con la menor caída posible, aguantar decenas o cientos de voltios cuando están abiertos y pasar de un estado a otro lo bastante rápido.

Este capítulo abre los cuatro que vas a usar o encontrarte: el diodo rectificador, el Schottky, el MOSFET de potencia y, más brevemente, el IGBT y el bipolar de potencia. Para cada uno verás qué lo hace distinto por dentro, qué cifras de su hoja de datos importan y qué precio paga por sus virtudes. Simularás la **recuperación inversa**, el defecto que hace inservible un 1N4007 a 100 kHz, y leerás la zona de operación segura de un MOSFET. En la mesa medirás la R_DS(on) de un IRLZ44N con distintas tensiones de puerta, con el truco de las cuatro puntas.

## El diodo de potencia: la caída que se paga en vatios

Un diodo de potencia es una unión PN grande: más área para repartir la corriente, una cápsula que evacua el calor y una zona poco dopada más gruesa para aguantar tensión inversa. El 1N4007 aguanta 1000 V en inversa y 1 A de media, y su hoja de datos (Vishay, familia 1N4001–1N4007) garantiza una caída directa de 1,1 V como mucho a 1 A. El SS34, un Schottky, solo aguanta 40 V, pero cae 0,5 V como mucho **a 3 A** (Vishay, SS32–SS36).

Con corrientes de amperios, la caída de un diodo se paga directamente en vatios, `P ≈ V_F · I_media`. En el buck de referencia, el diodo conduce la corriente de la bobina mientras el MOSFET está abierto, un 57 % del tiempo:

```python
def p_diodo(v_f, i, fraccion):
    """Pérdidas de conducción de un diodo que lleva la corriente i una fracción del tiempo."""
    return v_f * i * fraccion

print(round(p_diodo(0.963, 1.0, 0.57), 2), "W con el 1N4007")  # => 0.55 W con el 1N4007
print(round(p_diodo(0.372, 1.0, 0.57), 2), "W con el SS34")  # => 0.21 W con el SS34
print(round(0.55 / 5 * 100, 1), "% de los 5 W de salida")  # => 11.0 % de los 5 W de salida
```

(Las caídas son las de `potencia.lib` a 1 A, del capítulo 1.) Con el 1N4007, el diodo solo se llevaría el 11 % de la potencia de salida. Pero ese no es el peor de sus problemas.

## La recuperación inversa

Una unión PN en conducción está llena de **portadores minoritarios**: huecos que han cruzado a la zona N y electrones que han cruzado a la P. Para que el diodo bloquee, esos portadores tienen que desaparecer, y no lo hacen al instante. Cuando se invierte la tensión, el diodo conduce **al revés** durante un tiempo, el **tiempo de recuperación inversa** `t_rr`, mientras se los lleva la corriente inversa. Es el efecto que el capítulo 2 de *Electrónica analógica* describió para el 1N4148; en un diodo de potencia, con más área y una zona más gruesa, dura muchísimo más. En el modelo lo fija el parámetro `TT`: 4 µs en el `D1N4007`, 6 ns en el `D1N4148`. La hoja de Vishay del 1N4007 no especifica el tiempo de recuperación: es un rectificador para la red de 50 Hz, donde unos microsegundos no importan. El valor del modelo es una suposición del orden de lo que se mide en estos diodos, y por eso conviene tomar la simulación como una ilustración del efecto, no como una cifra de la hoja.

El banco de prueba: una fuente que pasa de +5,5 V a −12 V, con una resistencia de 5 Ω que fija la corriente directa en unos 0,9 A, y el diodo:

![Esquema eléctrico del banco de recuperación inversa. Una fuente de onda cuadrada que pasa de +5,5 V a −12 V, con el negativo a masa, alimenta a través de la resistencia R de 5 Ω el nudo k. Del nudo k baja el diodo en prueba hasta masa, con el ánodo en k y el cátodo en masa.](figures/03-recovery-test.svg "Banco de recuperación inversa: el diodo conduce casi 1 A y de pronto recibe 12 V al revés")

Se prueban a la vez tres diodos: el 1N4007, el Schottky SS34 y el diodo interno del IRLZ44N (con su puerta unida a su fuente, para que el canal no conduzca). Antes, la biblioteca del libro:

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
Recuperacion inversa: 1N4007, SS34 y diodo interno del IRLZ44N
.include potencia.lib
V1 a 0 PULSE(5.5 -12 10u 10n 10n 20u 40u)
R1 a k 5
D1 k 0 D1N4007
V2 a2 0 PULSE(5.5 -12 10u 10n 10n 20u 40u)
R2 a2 k2 5
D2 k2 0 DSS34
V3 a3 0 PULSE(5.5 -12 10u 10n 10n 20u 40u)
R3 a3 k3 5
M3 0 k3 k3 k3 MIRLZ44N
.control
tran 1n 30u 0 2n
let i1 = (v(a)-v(k))/5
let i2 = (v(a2)-v(k2))/5
let i3 = (v(a3)-v(k3))/5
meas tran idir find i1 at=9u
meas tran irr1 min i1 from=10u to=30u
meas tran fin1 when i1=-0.24 cross=last
meas tran q1 integ i1 from=10u to=29u
meas tran q2 integ i2 from=10u to=29u
meas tran q3 integ i3 from=10u to=29u
let trr1 = fin1 - 10u
print idir  $ => 0,909 A
print irr1  $ => -2,56 A
print trr1  $ => 1,29 µs ±2 %
print q1  $ => -3,11 µ
print q3  $ => -54 n ±3 %
print q2  $ => 0 C ±1e-9
.endc
.end
```

Lo que dice la simulación, diodo por diodo:

- El **1N4007**, que conducía 0,91 A, conduce de golpe **2,56 A al revés**, toda la corriente que dejan pasar los 12 V y la resistencia (más su propia caída), durante **1,3 µs**. Mientras tanto se comporta como un cortocircuito. Saca 3,1 µC de carga, la **carga de recuperación** `Q_rr`.
- El diodo interno del IRLZ44N se recupera en unos 30 ns y saca 54 nC: es un diodo «rápido», pero no gratis. Su hoja da 80 ns y 210 nC típicos a 25 A (la carga crece con la corriente directa).
- El **Schottky** no saca carga: la integral es prácticamente cero (lo poco que mueve es la carga de su capacidad, que devuelve). No tiene recuperación inversa, porque no tiene portadores minoritarios que retirar.

¿Qué cuesta eso en un convertidor? En el buck, cuando el MOSFET se cierra, el diodo que estaba conduciendo recibe de golpe la tensión de entrada al revés. Mientras se recupera, el MOSFET y el diodo forman un cortocircuito de la entrada a masa, y cada ciclo se pierde, como mínimo, la energía de mover `Q_rr` a través de `Vin`:

```python
def p_recuperacion(q_rr, v_ent, f_sw):
    """Estimación mínima de las pérdidas por recuperación inversa: Qrr·Vin·f."""
    return q_rr * v_ent * f_sw

print(round(p_recuperacion(3.11e-6, 12, 100e3), 2), "W con el 1N4007")  # => 3.73 W con el 1N4007
print(round(p_recuperacion(54e-9, 12, 100e3), 3), "W con un diodo como el del IRLZ44N")  # => 0.065 W con un diodo como el del IRLZ44N
print(round(p_recuperacion(3.11e-6, 12, 100), 4), "W a 100 Hz")  # => 0.0037 W a 100 Hz
```

Un 1N4007 en el buck de referencia perdería casi 4 W solo en recuperación, casi tanto como la potencia de salida, y el MOSFET se llevaría la mayor parte de ese calor. A 100 Hz, rectificando la red, la misma recuperación cuesta 4 mW: por eso el 1N4007 es perfecto donde lo diseñaron y un desastre en un convertidor. Hay diodos de silicio **rápidos** y **ultrarrápidos** (familias como UF4007 o la serie de *ultrafast recovery*), con recuperaciones de decenas de nanosegundos, para los convertidores de más tensión donde un Schottky no llega.

!!! nota "Dónde mirar"
    En la hoja de un diodo para convertidores busca `t_rr` y `Q_rr` (y la `di/dt` a la que se midieron: la recuperación depende de lo rápido que se invierte la corriente). Si no aparecen, como en el 1N4007, es que no está pensado para conmutar.

## El Schottky: rápido y con poca caída, pero con fugas

Un diodo **Schottky** no es una unión PN, sino una unión **metal-semiconductor**: una capa de metal sobre silicio N. La corriente la llevan solo los portadores mayoritarios (electrones), así que no hay minoritarios almacenados y no hay recuperación inversa. Y la barrera que tienen que saltar los electrones es más baja que la de una unión PN de silicio, así que cae menos: 0,3–0,5 V en lugar de 0,7–1 V.

El precio está en la dirección contraria:

- **Aguanta poca tensión inversa.** Los Schottky de silicio habituales llegan a unas decenas de voltios, como mucho a unos 200 V; el SS34 aguanta 40 V. Para más tensión, un Schottky necesitaría una zona de deriva gruesa que se comería su ventaja de caída.
- **Fuga mucho, y más cuanto más caliente.** Con 40 V en inversa, la hoja del SS34 da como mucho 0,5 mA a 25 °C y **20 mA a 100 °C**:

```python
for t, i_fuga in ((25, 0.5e-3), (100, 20e-3)):
    print(t, "°C:", round(40 * i_fuga, 3), "W de pérdidas por fugas")
# Con 55 °C/W (la resistencia térmica de su hoja, sobre una placa con 14 × 14 mm de cobre):
print(round(0.8 * 55), "°C más de subida solo por las fugas")  # => 44 °C más de subida solo por las fugas
```

```text
25 °C: 0.02 W de pérdidas por fugas
100 °C: 0.8 W de pérdidas por fugas
```

Caliente, la fuga es una pérdida tan importante como la de conducción, y cierra otro lazo de realimentación positiva como el de la R_DS(on) del capítulo 2: más fuga, más calor, más fuga. Por eso un Schottky se elige con margen de tensión (no un SS34 con 38 V en inversa) y se mantiene frío. El modelo `DSS34` reproduce la fuga a temperatura ambiente con el codo de ruptura, pero no esa dependencia con el calor.

## El MOSFET de potencia por dentro

El MOSFET del capítulo 6 de *Electrónica analógica* era **lateral**: fuente, canal y drenador en la superficie del chip, uno al lado del otro. Para que aguantara 50 V, la distancia entre canal y drenador tendría que ser grande, y para que condujera 50 A, el canal tendría que ser anchísimo: un chip enorme. Los MOSFET de potencia resuelven las dos cosas poniendo el drenador **debajo**, al otro lado de la oblea: son **verticales** (VDMOS, de *vertical double-diffused MOS*, el nombre del modelo de ngspice).

![Corte de una celda de un MOSFET vertical de potencia. Arriba, el metal de la fuente S cubre la celda y baja por los dos lados a tocar a la vez una isla N+ y un pozo de cuerpo P. Entre los dos pozos P, sobre la superficie, está la puerta G, envuelta en su óxido aislante. Debajo de los pozos hay una zona gruesa de deriva N−, que es la que aguanta la tensión; debajo, el sustrato N+ y, en la cara inferior, el metal del drenador D. Una flecha muestra el camino de la corriente: sube desde el sustrato por la deriva N− y, cerca de la superficie, se abre hacia los dos lados para cruzar los canales, en la superficie de los pozos P bajo la puerta, hasta las islas N+. La unión entre el cuerpo P y la deriva N− es el diodo interno, con el ánodo en el cuerpo P, unido a la fuente, y el cátodo en la deriva, unida al drenador.](figures/03-vertical-mosfet.svg "Una celda de un MOSFET vertical: la corriente sube por la deriva y cruza los canales bajo la puerta")

Tres ideas salen del dibujo:

1. **Miles de celdas en paralelo.** Un chip como el del IRLZ44N tiene miles de celdas como esta, todas en paralelo. Sus resistencias se dividen, y por eso la R_DS(on) baja a miliohmios. Y como la R_DS(on) sube con la temperatura (capítulo 2), las celdas se reparten la corriente solas.
2. **La zona de deriva N− aguanta la tensión.** Cuando el MOSFET está abierto, la tensión cae en esa zona poco dopada. Más tensión exige una deriva más gruesa y menos dopada, que también conduce peor cuando el MOSFET está cerrado. En el silicio, la resistencia de un MOSFET por unidad de área crece aproximadamente con la potencia 2,5 de su tensión de ruptura: doblar la tensión multiplica la resistencia por más de cinco. Por eso un MOSFET de 600 V tiene una R_DS(on) de cientos de miliohmios en un TO-220, donde uno de 55 V tiene 20.
3. **El diodo interno viene gratis, quieras o no.** El cuerpo P está unido a la fuente (para que no flote) y forma con la deriva N− una unión PN entre fuente y drenador: el diodo interno (*body diode*), que conduce cuando el drenador queda por debajo de la fuente. Lo usaste como estufa en el capítulo 2, y en un puente H (capítulo 9) es el que da paso a la corriente de un motor cuando los transistores se abren. Es un diodo PN, con su caída de 0,7–1 V y su recuperación inversa.

El de **canal P**, como el IRF9540N, es la misma estructura con los dopados al revés. Conduce con huecos, que en el silicio se mueven unas dos o tres veces peor que los electrones: a igual tamaño y tensión, tiene más resistencia. El IRF9540N aguanta 100 V con 117 mΩ como mucho; el IRLZ44N, 55 V con 22 mΩ. Se usa en el lado alto cuando simplificar el control compensa esa resistencia (capítulo 8), como en el buck de referencia.

## La R_DS(on) y la tensión de puerta

La resistencia de un MOSFET cerrado depende de cuánto se ha cargado su puerta: con más V_GS, el canal es más conductor. La hoja de datos solo **garantiza** la R_DS(on) a unas pocas tensiones de puerta concretas, y esa lista es lo primero que hay que mirar:

| MOSFET | R_DS(on) máxima garantizada | V_GS(th) |
|---|---|---|
| IRLZ44N (Infineon) | 22 mΩ a 10 V, 25 mΩ a 5 V, 35 mΩ a 4 V | 1,0–2,0 V |
| IRFZ44N (Infineon) | 17,5 mΩ a 10 V (no garantiza nada por debajo) | 2,0–4,0 V |
| IRF9540N (Infineon) | 117 mΩ a −10 V | −2,0 a −4,0 V |

El IRLZ44N es de **nivel lógico** (la L del nombre): está garantizado con 4 y 5 V, la tensión de un pin de un microcontrolador de 5 V. El IRFZ44N, casi idéntico en la primera página, solo está garantizado con 10 V. Y la **tensión umbral** V_GS(th) no es la tensión a la que el MOSFET conduce bien: es a la que deja pasar 250 µA, una corriente ridícula. Un MOSFET con la puerta en su umbral es una resistencia enorme, no un interruptor cerrado.

El modelo `MIRLZ44N` con 1 A y distintas tensiones de puerta, cada caso con su fuente de puerta:

```spice
R_DS(on) del MIRLZ44N con 1 A y cinco tensiones de puerta
.include potencia.lib
V1 g1 0 10
I1 0 d1 1
M1 d1 g1 0 0 MIRLZ44N
V2 g2 0 5
I2 0 d2 1
M2 d2 g2 0 0 MIRLZ44N
V3 g3 0 4
I3 0 d3 1
M3 d3 g3 0 0 MIRLZ44N
V4 g4 0 3
I4 0 d4 1
M4 d4 g4 0 0 MIRLZ44N
V5 g5 0 2.5
I5 0 d5 1
M5 d5 g5 0 0 MIRLZ44N
.control
op
print v(d1)  $ => 15,4 mV
print v(d2)  $ => 20,4 mV
print v(d3)  $ => 24,0 mV
print v(d4)  $ => 32,6 mV
print v(d5)  $ => 44,5 mV
.endc
.end
```

Con 1 A, la tensión entre drenador y fuente en milivoltios es la R_DS(on) en miliohmios: 15, 20, 24, 33 y 45 mΩ. Por encima de unos 5 V de puerta, la resistencia apenas mejora, porque ya la dominan el drenador, la fuente y las conexiones internas (`Rd` y `Rs` del modelo, 12 mΩ entre las dos). Por debajo de unos 4 V empeora deprisa. Y en un ejemplar real, con su umbral en cualquier punto entre 1 y 2 V, la curva se desplaza: a 2,5 V de puerta, un IRLZ44N puede ir bien o fatal. Diseña con las tensiones que la hoja garantiza.

## La carga de puerta

La puerta de un MOSFET es un condensador: para cerrarlo hay que meterle carga, y para abrirlo, sacársela. La hoja lo resume en la **carga total de puerta** `Q_g`: 48 nC como mucho para el IRLZ44N, cargando hasta 5 V (con 44 V y 25 A en el drenador). La capacidad de entrada que da en la tabla, `C_iss` = 1700 pF, no basta para calcular, porque la capacidad entre puerta y drenador cambia con la tensión, y durante la conmutación se multiplica (la **meseta de Miller**, que el capítulo 7 desmenuza).

La consecuencia inmediata: el tiempo de conmutación es la carga dividida por la corriente con que se mueve la puerta, `t ≈ Q_g / I_puerta`. Un pin del ATmega328P a través de 220 Ω da unos pocos miliamperios; un driver de puerta (capítulo 8), amperios:

```python
def t_conmutacion(q_g, i_puerta):
    return q_g / i_puerta

print(round(t_conmutacion(48e-9, 0.009) * 1e6, 1), "µs con un pin y 220 Ω")  # => 5.3 µs con un pin y 220 Ω
print(round(t_conmutacion(48e-9, 1.5) * 1e9), "ns con un driver de 1,5 A")  # => 32 ns con un driver de 1,5 A
```

Para encender un motor una vez por segundo, 5 µs no importan. Para conmutar a 100 kHz, con un periodo de 10 µs, el MOSFET pasaría la mitad del tiempo a medio camino, con tensión y corriente a la vez: las pérdidas de conmutación del capítulo 7 se comerían el convertidor. De ahí que los MOSFET de potencia necesiten drivers.

## La zona de operación segura

Un MOSFET cerrado del todo o abierto del todo apenas disipa. El peligro está en medio, en **zona lineal** (en saturación, en la terminología del capítulo 6 de *Electrónica analógica*), con tensión y corriente a la vez: arrancando un motor con la puerta a medio cargar, en una carga electrónica, en el elemento en serie de un regulador lineal (capítulo 5). La hoja lo resume en la **zona de operación segura** (SOA, de *safe operating area*): en la del IRLZ44N, la figura 8, un gráfico logarítmico de I_D frente a V_DS con varias fronteras:

- arriba a la izquierda, una recta limitada por la R_DS(on): no puede pasar más corriente que `V_DS/R_DS(on)`;
- arriba, la corriente máxima por las conexiones internas y la cápsula;
- a la derecha, la tensión de ruptura (55 V);
- en diagonal, el **límite térmico**, una línea por cada duración de pulso (10 µs, 100 µs, 1 ms y 10 ms, en la del IRLZ44N), todas con la cápsula a 25 °C y la unión llegando a 175 °C.

Esas diagonales son la impedancia térmica transitoria del capítulo 2 escrita de otra forma: con un pulso de duración `t`, la potencia admisible es `(175 − 25)/ZθJC(t)`. Con los valores leídos en la figura 11:

```python
def potencia_pulso(z_th, tj_max=175, tc=25):
    return (tj_max - tc) / z_th

for t, z in (("1 ms", 0.4), ("10 ms", 1.0)):
    p = potencia_pulso(z)
    print(f"{t}: {p:.0f} W, es decir, {p / 10:.0f} A con 10 V en el drenador")
```

```text
1 ms: 375 W, es decir, 38 A con 10 V en el drenador
10 ms: 150 W, es decir, 15 A con 10 V en el drenador
```

En la figura 8, la línea de 10 ms pasa, con 10 V, por unos 15 A: es la misma cuenta. Hay dos letras pequeñas que conviene no olvidar. La primera: la del IRLZ44N **no tiene línea de continua**, y todas suponen la cápsula a 25 °C; con un disipador real y la cápsula a 70 °C, hay que recalcular. La segunda es más sutil. Los MOSFET modernos, con muchísimas celdas pequeñas, pueden fallar en zona lineal **por debajo** de su límite térmico: con poca tensión de puerta, una celda más caliente conduce **más** (el umbral baja con la temperatura y, a poca corriente, ese efecto gana a la subida de resistencia), se calienta más y acaba concentrando la corriente en un punto caliente. En la figura 3 de la hoja del IRLZ44N se ve el cruce: las curvas de transferencia a 25 y a 175 °C se cruzan hacia 3 V de puerta y unos 20 A. Por debajo de esa corriente, el MOSFET caliente conduce más. Los MOSFET pensados para trabajar en lineal lo dicen en su hoja (y dan una SOA con línea de continua); los de conmutación, como el IRLZ44N, se usan cerrados o abiertos, y pasando lo más rápido posible de un estado al otro.

## IGBT y bipolar de potencia

El **bipolar de potencia** fue el interruptor de potencia antes que el MOSFET. En saturación cae una tensión casi fija, `V_CE(sat)`, que no baja a miliohmios, y necesita una corriente de base continua: con β de 10 a 20 en un bipolar de potencia saturado, mover 5 A cuesta 250–500 mA de base. El **Darlington** (dos bipolares encadenados en un solo encapsulado, como el TIP120) arregla la corriente de base a costa de la caída: según la hoja de onsemi, el TIP120 garantiza una `V_CE(sat)` de 2 V como mucho con 3 A y 12 mA de base.

```python
i = 3.0
print(round(2.0 * i, 1), "W en un TIP120 saturado")  # => 6.0 W en un TIP120 saturado
print(round(i ** 2 * 0.025, 3), "W en un IRLZ44N con 5 V en la puerta")  # => 0.225 W en un IRLZ44N con 5 V en la puerta
```

Veintisiete veces más calor. Si un tutorial o una IA te propone un TIP120 para mover un motor de 3 A desde un microcontrolador, ahora sabes por qué necesitaría un disipador que el MOSFET no necesita.

El **IGBT** (*insulated gate bipolar transistor*) junta las dos cosas: una puerta de MOSFET, que se gobierna con tensión y sin corriente continua, que controla un bipolar PNP que lleva la corriente. Por dentro es un MOSFET vertical con una capa P más bajo el drenador; esa capa inyecta portadores minoritarios en la deriva y la vuelve mucho más conductora, así que la caída es casi fija, como en un bipolar, aunque la deriva sea muy gruesa. Por eso el IGBT gana a **alta tensión** (de 600 V en adelante), donde un MOSFET de silicio tendría cientos de miliohmios: en un inversor de una placa solar, un tren o una placa de inducción. El precio es la lentitud: al abrirse, esos minoritarios tienen que desaparecer, y queda una **cola de corriente** que, como la recuperación inversa de un diodo, cuesta energía en cada conmutación. Los IGBT trabajan a frecuencias de pocas decenas de kilohercios.

La comparación de pérdidas de conducción entre una caída fija y una resistencia tiene siempre la misma forma; con valores redondos, para ver la forma y no los de una pieza concreta:

```python
def p_resistiva(i, r):
    return i ** 2 * r

def p_caida_fija(i, v0, r):
    return v0 * i + r * i ** 2

for i in (2, 10, 30):
    print(f"{i:2d} A: MOSFET de 0,2 Ω {p_resistiva(i, 0.2):6.1f} W; IGBT de 1,5 V + 0,02 Ω {p_caida_fija(i, 1.5, 0.02):5.1f} W")
```

```text
 2 A: MOSFET de 0,2 Ω    0.8 W; IGBT de 1,5 V + 0,02 Ω   3.1 W
10 A: MOSFET de 0,2 Ω   20.0 W; IGBT de 1,5 V + 0,02 Ω  17.0 W
30 A: MOSFET de 0,2 Ω  180.0 W; IGBT de 1,5 V + 0,02 Ω  63.0 W
```

Con poca corriente gana la resistencia; con mucha, la caída fija. Los MOSFET de carburo de silicio (SiC) y los transistores de nitruro de galio (GaN) mueven hoy esa frontera, con resistencias bajas a alta tensión y conmutaciones muy rápidas: son los que hay en los cargadores USB-C pequeños y potentes.

## Elegir

| Componente | Dónde gana | Su precio |
|---|---|---|
| Rectificador PN (1N4007) | alta tensión, baja frecuencia, barato | caída de ~1 V, recuperación de microsegundos |
| Diodo rápido o ultrarrápido | convertidores de más de unos 100 V | caída de ~1 V, recuperación de decenas de ns |
| Schottky (SS34) | convertidores de baja tensión | poca tensión inversa, fugas que crecen con el calor |
| MOSFET de potencia | interruptor de baja y media tensión, rápido | la R_DS(on) crece deprisa con la tensión de ruptura; diodo interno lento |
| IGBT | alta tensión y alta corriente | caída fija, cola de corriente, frecuencia limitada |
| Bipolar y Darlington | piezas antiguas y casos sencillos | caída de 1–2 V, corriente de base continua |

## En la mesa

Vas a medir la R_DS(on) de un IRLZ44N con 1 A y distintas tensiones de puerta, y la caída del SS34 y del 1N4007 con 1 A. La dificultad es medir 15 mV con precisión cuando cualquier contacto de pinza añade varios miliohmios: la solución es la **medida a cuatro hilos** (o de Kelvin). La corriente entra y sale por unos cables, y la tensión se mide con **otros**, directamente en las patillas del componente: por los cables del voltímetro no pasa corriente, así que no caen nada.

![Esquema eléctrico de la práctica. Una fuente de laboratorio en modo corriente, de 1 A, empuja la corriente hacia el drenador D del IRLZ44N; la fuente S del MOSFET vuelve al negativo de la fuente y es la masa. La puerta G se alimenta desde una pila de 9 V a través de un potenciómetro de 10 kΩ conectado entre el positivo de la pila y masa: el cursor del potenciómetro va a G. Entre G y masa hay una resistencia de 100 kΩ.](figures/03-rdson-bench.svg "Medir la R_DS(on) con 1 A: la pila y el potenciómetro ajustan la tensión de puerta")

1. Monta el MOSFET con la fuente de laboratorio a 3 V y 1 A de límite, entre drenador y fuente; la pila de 9 V y el potenciómetro dan la tensión de puerta, y la resistencia de 100 kΩ asegura que la puerta no flote si se suelta el cursor. Empieza con el cursor a 0 V: la fuente estará limitando a 3 V sin corriente.
2. Con el cursor arriba del todo, la puerta recibe la tensión de la pila (unos 9 V, lo más cerca de los 10 V de la hoja que llegas con este montaje). Mide ahí y luego con 5, 4 y 3 V. En cada caso, mide V_GS y V_DS con las puntas del multímetro **en las patillas** (las de la puerta y la fuente para V_GS; las del drenador y la fuente para V_DS).
3. Cambia el MOSFET por el SS34 y luego por el 1N4007, en directa, y mide su caída con 1 A, también en sus patillas.

Lo esperado sale de las simulaciones de este capítulo y del 1 (para la pila, la R_DS(on) a 9 V es casi la de 10 V):

| Medida | Valor esperado (modelo) | Garantía de la hoja |
|---|---|---|
| V_DS con V_GS ≈ 9 V | 15–16 mV | menos de 22 mV (garantizado a 10 V) |
| V_DS con V_GS = 5 V | 20 mV | menos de 25 mV |
| V_DS con V_GS = 4 V | 24 mV | menos de 35 mV |
| V_DS con V_GS = 3 V | 33 mV | ninguna: depende del umbral de tu ejemplar |
| Caída del SS34 a 1 A | 0,37 V | menos de 0,5 V (garantizado a 3 A) |
| Caída del 1N4007 a 1 A | 0,96 V | menos de 1,1 V |

Tu MOSFET será, casi seguro, mejor que el máximo de la hoja y algo distinto del modelo, que imita un ejemplar típico. Además, con 1 A apenas se calienta (unos 15–30 mW): la R_DS(on) que mides es la de 25 °C. Si la de 3 V te sale muy distinta de la simulación, mide su umbral (ejercicio 1).

## Avería

Un compañero mide la R_DS(on) del IRLZ44N con la puerta a 9 V y le sale **58 mΩ**, casi cuatro veces lo esperado y más del doble del máximo de la hoja. Ha medido con el multímetro en las bornas de la fuente de laboratorio, que está unida al MOSFET con dos cables de 50 cm con pinzas de cocodrilo. Cambia de MOSFET y le sale prácticamente lo mismo.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Si dos MOSFET distintos dan lo mismo, el problema no está en el MOSFET, sino en lo que se mide además de él. Midiendo en las bornas de la fuente, el multímetro ve la caída del MOSFET más la de los dos cables y los cuatro contactos de las pinzas:

```python
r_mosfet = 0.0154
print(round((0.058 - r_mosfet) * 1000, 1), "mΩ en cables y contactos")  # => 42.6 mΩ en cables y contactos
```

Unos 43 mΩ en el camino: unos centímetros de cable fino y, sobre todo, contactos de pinza, cada uno con varios miliohmios (o decenas, si está oxidado o mal sujeto). Con la medida a cuatro hilos (las puntas del multímetro en las patillas del MOSFET), la corriente sigue pasando por los cables y las pinzas, pero el voltímetro no los ve.

La comprobación es medir la caída de cada tramo con el multímetro mientras pasa la corriente: cada cable, cada pinza. Es la misma técnica que en una avería real de potencia: con la corriente pasando, el voltímetro encuentra en segundos el contacto que se calienta.
</details>

## Resumen

- Los semiconductores de potencia usan las mismas uniones y canales que los de señal, diseñados para conducir amperios con poca caída, aguantar tensión y conmutar deprisa.
- La caída de un diodo se paga en vatios (`V_F·I`). Un rectificador PN como el 1N4007 cae ~1 V y, sobre todo, tarda microsegundos en recuperarse: en un buck a 100 kHz perdería casi 4 W en recuperación inversa.
- El Schottky no tiene recuperación inversa y cae menos (0,37 V a 1 A el SS34), pero aguanta poca tensión y sus fugas crecen mucho con la temperatura (0,5 mA a 25 °C, 20 mA a 100 °C a 40 V).
- El MOSFET de potencia es vertical: miles de celdas en paralelo, una zona de deriva que aguanta la tensión (y que hace crecer la R_DS(on) con ella) y un diodo interno inevitable. El de canal P conduce peor.
- La R_DS(on) solo está garantizada a las V_GS de la hoja; el umbral no es la tensión de conducción. Los de nivel lógico (IRLZ44N) están garantizados a 4–5 V.
- La puerta es una carga (Q_g, 48 nC en el IRLZ44N): sin un driver, la conmutación es lenta.
- La SOA es la impedancia térmica en otra forma, con la cápsula a 25 °C; en zona lineal, los MOSFET modernos pueden concentrar la corriente en puntos calientes.
- El IGBT, con una caída casi fija, gana a alta tensión y corriente; el bipolar y el Darlington pierden mucho más que un MOSFET.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cómo medirías la tensión umbral de tu IRLZ44N con el mismo montaje? ¿Por qué la hoja la define a 250 µA y con V_DS = V_GS?</summary>

Une la puerta al drenador (así V_DS = V_GS), quita el potenciómetro y pon la fuente de laboratorio en modo corriente con **250 µA** (o, si no baja tanto, una fuente de 5 V con una resistencia de 15 kΩ en serie, que da unos 250 µA cuando el MOSFET cae 1,3 V). La tensión que se mide entre drenador y fuente es V_GS(th).

Con V_DS = V_GS, el MOSFET está siempre en zona de saturación, y una corriente tan pequeña marca el momento en que el canal empieza a formarse, sin calentar nada. Es una definición cómoda de medir en fábrica, no la tensión a la que el MOSFET «se enciende»: con 250 µA no gobiernas ningún motor. El modelo da 1,27 V; la hoja permite de 1,0 a 2,0 V.
</details>

<details class="ej" markdown="1">
<summary>2. En un buck de 24 V a 5 V y 2 A, a 200 kHz, dudas entre un SS34 y un diodo ultrarrápido de 200 V que cae 0,9 V y tiene una Q_rr de 20 nC. El diodo conduce el 79 % del tiempo. Compara sus pérdidas. ¿Qué pasa con el SS34 si el diodo se calienta a 100 °C?</summary>

```python
d_cond = 1 - 5 / 24
p_ss34 = 0.45 * 2 * d_cond                     # unos 0,45 V con 2 A (entre 0,37 a 1 A y 0,5 V máximos a 3 A)
p_ultra = 0.9 * 2 * d_cond + 20e-9 * 24 * 200e3
print(round(p_ss34, 2), round(p_ultra, 2))  # => 0.71 1.52
print(round(24 * 20e-3 * d_cond, 2))  # => 0.38
```

El SS34 pierde unos 0,7 W de conducción y nada en recuperación; el ultrarrápido, 1,4 W de conducción y casi 0,1 W de recuperación. Gana el Schottky. Pero a 100 °C y 24 V en inversa (un 60 % de sus 40 V), su fuga puede llegar al orden de los 20 mA de la hoja (dados a 40 V; a 24 V será algo menos), y mientras está en inversa, el 21 % del tiempo, eso suma hasta casi 0,1 W, con un lazo térmico que empeora. Con margen de tensión (24 V sobre 40 V) y temperatura controlada, el SS34 sigue siendo la elección; con 36 V de entrada, ya no.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para mover un motor de 12 V y 4 A desde un ATmega328P a 5 V, un IRFZ44N «porque tiene menos R_DS(on) que el IRLZ44N». ¿Qué le contestas?</summary>

Que la cifra de 17,5 mΩ del IRFZ44N está garantizada **con 10 V de puerta**, y el ATmega solo da 5 V. Su umbral está entre 2 y 4 V: un ejemplar con el umbral en 4 V, con 5 V en la puerta, está apenas un voltio por encima, muy lejos de conducir bien, y la hoja no garantiza ninguna resistencia en esas condiciones. El motor iría flojo y el MOSFET se calentaría, quizá en zona lineal, donde la SOA manda.

El IRLZ44N está garantizado a 25 mΩ con 5 V: con 4 A, `4² · 0,025 = 0,4 W`, que un TO-220 sin disipador lleva a unos 50 °C de subida (con 62 °C/W). Si de verdad quieres los 17,5 mΩ del IRFZ44N, necesitas un driver que ponga 10–12 V en su puerta (capítulo 8).
</details>
