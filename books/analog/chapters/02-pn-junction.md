# La unión PN

En el capítulo 25 de *Circuitos* viste el diodo desde fuera: conduce en un sentido, su curva es exponencial y la tensión baja unos 2 mV por grado. Este capítulo abre la caja: por qué una unión de silicio dopado se comporta así, de dónde sale la ecuación de Shockley, por qué la mueve la temperatura, de dónde salen sus capacidades y por qué un diodo tarda en dejar de conducir.

Todo converge en una línea de texto: el **modelo D1N4148** de la biblioteca del libro, que al final leerás parámetro a parámetro frente a la hoja de datos. El bipolar (capítulo 5) son dos uniones como esta.

## Del silicio puro al silicio dopado

En un cristal de silicio, cada átomo comparte sus cuatro electrones exteriores con cuatro vecinos. Para que un electrón conduzca tiene que soltarse de su enlace, y eso cuesta una energía mínima: la **banda prohibida** (*bandgap*), unos 1,12 eV en el silicio a temperatura ambiente. En la imagen de **bandas**, los electrones atados están en la banda de valencia y los libres en la de conducción, separadas por ese hueco de energía. Cuando un electrón salta, deja en su enlace un **hueco**, que un electrón vecino puede rellenar dejando otro detrás: el hueco se mueve como una carga positiva. Electrones y huecos son los **portadores**.

La agitación térmica arranca pocos: en el silicio puro (**intrínseco**) hay del orden de 10¹⁰ electrones libres por centímetro cúbico, frente a unos 5·10²² átomos. Esa concentración, n_i, crece muy deprisa con la temperatura (va con `e^(−Eg/2kT)`): es la raíz de casi todo lo que la temperatura le hace a un semiconductor.

El **dopado** cambia el número de portadores a voluntad. Con átomos de fósforo (cinco electrones exteriores) sobra un electrón por átomo: silicio **tipo N**, con electrones como portadores **mayoritarios**. Con boro (tres), sobra un hueco: **tipo P**. Y una ley sencilla, la de **acción de masas**, fija la otra población: en equilibrio, `n · p = n_i²`. Dopar no solo añade portadores de un tipo, también reduce los del otro:

```python
import math

ni = 1e10          # cm^-3, orden de magnitud en el silicio a temperatura ambiente
atomos = 5e22      # cm^-3
nd = 1e16          # donadores: un átomo de fósforo por cada cinco millones de silicio
print(round(atomos / nd))  # => 5000000
n = nd                     # casi cada donador da un electrón libre
p = ni**2 / n              # los huecos que quedan (minoritarios)
print(f"{n:.0e} electrones, {p:.0e} huecos")  # => 1e+16 electrones, 1e+04 huecos
```

Un átomo de cada cinco millones multiplica los electrones libres por un millón y divide los huecos por otro millón. Los **minoritarios** (huecos en N, electrones en P) son poquísimos, y sin embargo son los que deciden la corriente del diodo.

## La unión: difusión, deriva y zona de agotamiento

Junta un trozo P y uno N. A un lado hay muchísimos huecos y al otro muchísimos electrones, y los portadores hacen lo que cualquier gas con distinta concentración: se **difunden**. Los electrones cruzan al lado P y se recombinan con huecos; los huecos cruzan al N. Pero al irse dejan atrás los átomos dopantes ionizados, fijos en la red: cargas positivas en el lado N junto a la unión, negativas en el lado P. Esa franja sin portadores libres es la **zona de agotamiento**.

![Diagrama de una unión PN en equilibrio. A la izquierda, la región P, con huecos libres (círculos con un signo más); a la derecha, la región N, con electrones libres (puntos). En el centro, entre las dos, la zona de agotamiento, sin portadores libres: en su mitad del lado P hay iones fijos negativos y en su mitad del lado N, iones fijos positivos. Debajo, una flecha de los iones positivos a los negativos indica el campo eléctrico, de N a P, que empuja a los portadores al revés que la difusión (la deriva) y deja la tensión de contacto V_bi a través de la zona.](figures/02-pn-junction.svg "La unión PN: la zona de agotamiento, sus iones fijos y su campo")

Las cargas fijas crean un campo eléctrico que empuja a los portadores en sentido contrario a la difusión: es la corriente de **deriva**. El equilibrio llega cuando las dos se compensan, con una diferencia de potencial a través de la zona, la **tensión de contacto** (o barrera de potencial):

```text
V_bi = V_T · ln(N_A · N_D / n_i²)
```

Con V_T = kT/q, la **tensión térmica**, que aparecerá en todas las fórmulas del libro:

```python
k = 1.380649e-23      # J/K
q = 1.602176634e-19   # C

def vt(tc):
    """Tensión térmica kT/q a tc grados Celsius."""
    return k * (tc + 273.15) / q

print(f"{vt(27) * 1000:.2f} mV")  # => 25.86 mV
na = 1e18                          # lado P muy dopado, lado N como antes
vbi = vt(27) * math.log(na * nd / ni**2)
print(f"{vbi:.2f} V")  # => 0.83 V
```

Unos 0,8 V, que no puedes medir con el multímetro: las barreras de los contactos metálicos los compensan y un diodo en reposo marca 0 V.

## Directa, inversa y la ecuación de Shockley

Con **polarización directa** (P más positivo que N), la tensión aplicada V se resta de la barrera: la zona de agotamiento se estrecha y la difusión gana a la deriva. Con **inversa**, la barrera crece, la zona se ensancha y solo queda una corriente de deriva diminuta, la de los pocos minoritarios que se acercan a la unión.

De ahí sale la exponencial. Los portadores que cruzan tienen que superar la barrera, y la fracción de ellos con energía suficiente sigue la estadística de Boltzmann: bajar la barrera en V multiplica esa fracción por `e^(V/V_T)`. Así, en el borde de la zona de agotamiento, la concentración de minoritarios inyectados pasa de su valor de equilibrio (n_i²/N_A en el lado P) a `n_i²/N_A · e^(V/V_T)`. Ese exceso se difunde hacia dentro y se recombina, y la corriente es proporcional a él:

```text
I = I_S · (e^(V/(N·V_T)) − 1)
```

- **I_S**, la corriente de saturación, es proporcional al área de la unión y a **n_i²**. Por eso es diminuta (nanoamperios en un 1N4148, mucho menos en un LED, cuya banda prohibida es mayor) y crece muchísimo con la temperatura.
- **N**, el factor de idealidad, vale 1 si toda la corriente es de difusión. Los portadores que se recombinan dentro de la propia zona de agotamiento dan una corriente que crece como `e^(V/(2V_T))`; un diodo real mezcla las dos y su N queda entre 1 y 2.
- El −1 es la corriente inversa: con V negativa, la exponencial desaparece y queda −I_S.

## La temperatura

A corriente constante, `V = N·V_T·ln(I/I_S)`. Al calentarse, V_T sube (proporcional a T), pero I_S sube mucho más deprisa (va con n_i²), y el logaritmo baja: **la tensión directa cae**. SPICE modela I_S(T) con la expresión de su manual, `I_S(T) = I_S · (T/T₀)^(XTI/N) · e^((T/T₀ − 1)·EG/(N·V_T))`, con los valores por defecto EG = 1,11 eV y XTI = 3. Con los parámetros del modelo D1N4148, a mano:

```python
IS, N, RS = 1.2e-9, 1.75, 0.6       # los del modelo D1N4148
EG, XTI, TNOM = 1.11, 3.0, 27       # valores por defecto de SPICE

def is_t(tc):
    t, t0 = tc + 273.15, TNOM + 273.15
    return IS * (t / t0) ** (XTI / N) * math.exp((t / t0 - 1) * EG / (N * vt(tc)))

def vf(i, tc):
    return N * vt(tc) * math.log(i / is_t(tc) + 1) + i * RS

print(round(is_t(50) / is_t(25), 1))  # => 7.8
print(round(vf(1e-3, 25), 4), round(vf(1e-3, 50), 4))  # => 0.6215 0.5737
print(round((vf(1e-3, 50) - vf(1e-3, 25)) / 25 * 1000, 2), "mV/°C")  # => -1.91 mV/°C
```

Veinticinco grados multiplican I_S por casi ocho, y la tensión a 1 mA baja 1,9 mV por grado. ngspice lo confirma con un barrido de temperatura (`dc temp`, que repite el punto de trabajo a cada temperatura). En la netlist, `I1 0 a 1m` empuja 1 mA a través del diodo:

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=2m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

Ese bloque es la biblioteca de modelos del libro (capítulo 1); este capítulo explica su primera línea. El barrido:

```spice
Tension directa del 1N4148 frente a la temperatura
.include modelos.lib
I1 0 a 1m
D1 a 0 D1N4148
.control
dc temp 0 100 25
meas dc v25 find v(a) at=25
meas dc v50 find v(a) at=50
let pendiente = (v50 - v25)/25*1000
print v25  $ => 0,6216 V
print v50  $ => 0,5738 V
print pendiente  $ => -1,91
.endc
.end
```

Esta deriva es una molestia en un amplificador (el punto de trabajo se mueve al calentarse: capítulo 8) y una ventaja en un termómetro: es casi recta, y en ella se basan muchos sensores de temperatura integrados. También es la mitad de la idea de la referencia *bandgap* del capítulo 4.

## La resistencia serie

Fuera de la unión, el silicio y los contactos son resistencias normales, que el modelo agrupa en **RS**. A 100 mA, 0,6 Ω añaden 60 mV y la curva en escala logarítmica se dobla (más tensión para la misma corriente): lo verás en el trazador del capítulo 7.

## Las capacidades: por qué un diodo no es instantáneo

La zona de agotamiento es una franja aislante entre dos zonas conductoras: un **condensador** (capítulo 13 de *Circuitos*). Con inversa se ensancha y la capacidad baja; el modelo la describe con tres parámetros, **CJO** (la capacidad a 0 V), **VJ** (la tensión de contacto) y **M** (el exponente, 0,5 para una unión abrupta):

```text
C_j(V) = CJO / (1 − V/VJ)^M
```

Por eso un diodo en inversa sirve de condensador variable (el **varicap**). En directa aparece además la **capacidad de difusión**: la carga de minoritarios inyectados que hay almacenada a ambos lados de la unión, proporcional a la corriente. Su constante es **TT**, el **tiempo de tránsito**: la carga almacenada vale `Q = TT · I`, y su capacidad es `C_d = TT · I/(N·V_T)`.

```python
CJO, VJ, M, TT = 4e-12, 0.6, 0.4, 6e-9
cj = CJO / (1 + 5 / VJ) ** M                     # con 5 V en inversa
print(f"{cj * 1e12:.2f} pF")  # => 1.64 pF
cd = TT * 10e-3 / (N * vt(27))                   # conduciendo 10 mA
print(f"{cd * 1e12:.0f} pF")  # => 1326 pF
```

En inversa, menos de 2 pF; en directa a 10 mA, más de un nanofaradio. ngspice calcula la de inversa con un análisis `.ac` (la corriente alterna por un condensador es `ω·C·V`; con 1 V de alterna, `C = Im(I)/(2πf)`):

```spice
Capacidad del 1N4148 a 0 V y con 5 V en inversa
.include modelos.lib
V1 a 0 dc -5 ac 1
D1 a 0 D1N4148
.control
ac lin 1 1meg 1meg
let c5 = imag(-i(V1))/(2*3.14159265*1meg)
print c5  $ => 1,64 pF
alter V1 dc=0
ac lin 1 1meg 1meg
let c0 = imag(-i(V1))/(2*3.14159265*1meg)
print c0  $ => 4,00 pF
.endc
.end
```

## La recuperación inversa

La carga almacenada tiene una consecuencia práctica. Un diodo que conduce no se apaga en cuanto le das la vuelta a la tensión: primero hay que **sacar** esa carga, y mientras sale, el diodo conduce **al revés**, limitado solo por el circuito. Cuando se agota, la corriente vuelve a cero. Ese intervalo es el **tiempo de recuperación inversa**, *t_rr*.

La hoja de datos del 1N4148 de Vishay (documento 81857, tabla *Electrical Characteristics*) lo garantiza con un ensayo concreto: conduciendo 10 mA, se invierte la tensión para que circulen 10 mA al revés, y se mide hasta que la corriente inversa baja a 1 mA; máximo, 8 ns. La misma prueba en ngspice: una fuente que salta de +10,6 V a −9,4 V a través de 1 kΩ (10 mA en cada sentido, contando los 0,6 V del diodo):

```spice
Recuperacion inversa del 1N4148: 10 mA en directa, 10 mA en inversa
.include modelos.lib
V1 g 0 pulse(10.62 -9.38 20n 1n 1n 100n 200n)
R1 g a 1k
D1 a 0 D1N4148
.control
tran 0.05n 80n 0 0.05n
let id = (v(g)-v(a))/1k
meas tran ifwd find id at=19n
meas tran imin min id
meas tran tcero when id=0 fall=1
meas tran trec when id=-1m rise=1
let trr = trec - tcero
print ifwd  $ => 9,89 mA
print imin  $ => -10,09 mA
print trr  $ => 8,3 ns ±5 %
.endc
.end
```

La corriente pasa de +9,9 mA a −10 mA, se queda ahí unos nanosegundos y se extingue: 8,3 ns desde el paso por cero hasta 1 mA, en el límite de lo garantizado (el modelo es algo pesimista, que es lo prudente). A mano, la parte plana (el **tiempo de almacenamiento**) se estima con `t_s ≈ TT · ln(1 + I_F/I_R)`:

```python
print(f"{TT * math.log(1 + 10 / 10) * 1e9:.1f} ns")  # => 4.2 ns
```

El resto es la caída de la corriente mientras se recarga la capacidad de la unión. Un rectificador de uso general como el 1N4001 almacena muchísima más carga, y su hoja de datos (Vishay, documento 88503) ni siquiera da su t_rr: está pensado para 50 Hz.

## La ruptura

Con inversa suficiente, el campo arranca portadores en cascada y la corriente crece de golpe: la **ruptura**, descrita por **BV** (la tensión) e **IBV** (la corriente a esa tensión). El zener trabaja ahí a propósito (capítulo 4).

## El modelo D1N4148, parámetro a parámetro

Ya puedes leer la primera línea de la biblioteca:

```text
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
```

| Parámetro | Valor | Qué fija |
|---|---|---|
| IS, N | 1,2 nA, 1,75 | la curva: 0,62 V a 1 mA y N·V_T·ln 10 ≈ 104 mV por década |
| RS | 0,6 Ω | la curva a corrientes altas: 0,89 V a 100 mA |
| CJO, VJ, M | 4 pF, 0,6 V, 0,4 | la capacidad en inversa (CJO, el máximo de la hoja) |
| TT | 6 ns | la carga almacenada y la recuperación inversa |
| BV, IBV | 100 V, 100 nA | la ruptura |

Y lo que dice la hoja de datos frente a lo que da el modelo:

```spice
El modelo D1N4148 frente a la hoja de datos
.include modelos.lib
I1 0 a 5m
D1 a 0 D1N4148
I2 0 b 10m
D2 b 0 D1N4148
V3 0 c 20
D3 c 0 D1N4148
I4 0 d 100u
D4 0 d D1N4148
.control
op
let ir20 = -i(V3)
print v(a)  $ => 0,693 V
print v(b)  $ => 0,727 V
print ir20  $ => 1,22 nA
print v(d)  $ => 100,9 V
.endc
.end
```

| Medida | Hoja de datos | Modelo |
|---|---|---|
| VF a 10 mA | ≤ 1 V (Vishay 81857; onsemi 1N914/D) | 0,727 V |
| VF a 5 mA | 0,62–0,72 V para el 1N4448, el mismo chip seleccionado (onsemi 1N914/D) | 0,693 V |
| IR a 20 V, 25 °C | ≤ 25 nA | 1,2 nA |
| V(BR) a 100 µA | ≥ 100 V | 100,9 V |
| CD a 0 V | ≤ 4 pF | 4,0 pF |
| t_rr (10 mA / 10 mA / 1 mA) | ≤ 8 ns | 8,3 ns |

Las hojas de datos **garantizan límites** y dan **curvas típicas** en gráficas; un modelo es un ejemplar concreto que cumple los límites y se pega a ellos donde conviene ser prudente (capacidad y recuperación). Lo que este modelo **no** modela: la dispersión entre ejemplares, la fuga real a alta temperatura (la hoja da hasta 50 µA a 150 °C; el modelo da menos, porque su fuga es solo I_S), el ruido, ni el calentamiento propio a corriente alta.

## En la mesa

Vas a usar un 1N4148 como termómetro. Desde el USB de 5 V, una resistencia de 4,3 kΩ y el diodo a masa: alrededor de 1 mA. Mide la tensión del diodo a temperatura ambiente y luego con el diodo metido en agua caliente del grifo (tápalo con un trozo de bolsa de plástico o termorretráctil para que el agua no toque las patas; nunca agua hirviendo) y con un termómetro de cocina al lado. La simulación entre 20 y 60 °C:

```spice
Diodo como termometro a unos 1 mA desde 5 V
.include modelos.lib
V1 vcc 0 5
R1 vcc a 4.3k
D1 a 0 D1N4148
.control
dc temp 20 60 40
meas dc v20 find v(a) at=20
meas dc v60 find v(a) at=60
let pendiente = (v60 - v20)/40*1000
print v20  $ => 0,632 V
print v60  $ => 0,556 V
print pendiente  $ => -1,89
.endc
.end
```

Qué esperar de verdad: la tensión absoluta de tu diodo puede estar unas decenas de milivoltios por encima o por debajo (la hoja solo garantiza límites, y tu USB no dará 5,00 V); lo que debe salir parecido es la **pendiente**, unos −2 mV/°C, porque depende sobre todo de la física y poco del ejemplar. Con dos puntos (temperatura ambiente y agua) calibras tu diodo: `T = T₁ + (V − V₁)/pendiente`. Con un multímetro de 1 mV de resolución, eso es medio grado.

## Avería

Un compañero ha montado un rectificador para sacar continua de una señal de 100 kHz y 5 V de pico (una bobina de carga inalámbrica de juguete, alimentada desde el generador): un diodo, 1 µF y una carga de 1 kΩ. Esperaba casi 4 V a la salida y mide 3,4 V; el diodo está templado al tacto. Con una resistencia de 1 Ω en serie con el diodo y el osciloscopio sobre ella, ve en cada ciclo un pico de corriente **negativa** de casi 200 mA justo después del pico positivo. El diodo es un 1N4007 que tenía en un cajón.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El diodo conduce al revés después de cada pico: es la **recuperación inversa**. El 1N4007 almacena muchísima carga (un TT de microsegundos), y a 100 kHz, con 10 µs de periodo, tarda en vaciarla una parte apreciable de cada ciclo. Mientras, el condensador se descarga hacia el generador: sale menos tensión y se disipa energía en el diodo (sobre todo al final de la recuperación, con tensión inversa y aún corriente; el modelo SPICE simple, que se recupera de golpe, subestima esa pérdida).

Para comprobarlo en simulación, un modelo genérico de rectificador lento (no está en la biblioteca: TT = 5 µs es un valor ilustrativo) frente al 1N4148:

```spice
Rectificador de 100 kHz con diodo rapido y con diodo lento
.include modelos.lib
V1 g 0 sin(0 5 100k)
R1 g a 10
D1 a o D1N4148
C1 o 0 1u
RL o 0 1k
V2 g2 0 sin(0 5 100k)
R2 g2 a2 10
D2 a2 o2 DLENTO
C2 o2 0 1u
RL2 o2 0 1k
.model DLENTO D(IS=15n N=1.8 RS=0.03 CJO=15p TT=5u)
.control
tran 10n 3m 2.9m 10n
meas tran vrapido avg v(o) from=2.9m to=3m
meas tran vlento avg v(o2) from=2.9m to=3m
meas tran iinversa max i(V2) from=2.9m to=3m
print vrapido  $ => 3,80 V
print vlento  $ => 3,42 V
print iinversa  $ => 192 mA ±5 %
.endc
.end
```

(`i(V2)` es positiva cuando la corriente entra en la fuente por su borne positivo: la corriente inversa del diodo.) La cura es un diodo rápido: un 1N4148 para corrientes pequeñas o un Schottky (capítulo 3), que no almacena minoritarios. Si ves un 1N400x en algo que conmuta a más de unos kilohercios, sospecha.
</details>

## Resumen

- El dopado fija los portadores mayoritarios; la ley de acción de masas (n·p = n_i²) deja muy pocos minoritarios, y son ellos los que deciden la corriente del diodo.
- En la unión, la difusión crea la zona de agotamiento y una tensión de contacto de casi un voltio que no se puede medir desde fuera.
- La ecuación de Shockley sale de la estadística de Boltzmann: bajar la barrera en V multiplica los portadores inyectados por e^(V/V_T). I_S va con n_i² y N está entre 1 y 2.
- A corriente constante, la tensión directa baja unos 2 mV/°C (1,9 en el modelo), porque I_S crece muy deprisa con la temperatura.
- La zona de agotamiento es un condensador que baja con la inversa (CJO, VJ, M); en directa domina la carga almacenada (TT), que causa la recuperación inversa.
- El modelo D1N4148 del libro cumple los límites de la hoja de datos y se pega a los máximos en capacidad y t_rr. No modela dispersión, autocalentamiento ni ruido.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si dopas el lado N diez veces más, ¿cuánto cambia la tensión de contacto? ¿Y la corriente de saturación de huecos inyectados en ese lado?</summary>

`V_bi = V_T · ln(N_A · N_D / n_i²)`: multiplicar N_D por 10 suma `V_T · ln 10 ≈ 25,9 mV · 2,303 ≈ 60 mV`. Poco.

La corriente de huecos inyectados en el lado N es proporcional a `n_i²/N_D`, que se divide por 10. Es la base del bipolar (capítulo 5): con el emisor mucho más dopado que la base, casi toda la corriente la llevan los portadores del emisor.
</details>

<details class="ej" markdown="1">
<summary>2. Un diodo marca 0,612 V a 1 mA a 22 °C. Con el mismo montaje marca 0,571 V. Usando la pendiente del modelo (−1,9 mV/°C), ¿a qué temperatura está? ¿Qué error tendrías si la pendiente real fuera −2,1 mV/°C?</summary>

`ΔV = 0,571 − 0,612 = −0,041 V`; `ΔT = −0,041 / −0,0019 ≈ 21,6 °C`; el diodo está a unos **43,6 °C**.

Con −2,1 mV/°C, ΔT sería 19,5 °C (41,5 °C): unos 2 °C de diferencia. Por eso un termómetro con diodo se calibra en **dos** puntos: el primero fija la tensión de partida de tu ejemplar y el segundo, su pendiente. El capítulo 27 trata la calibración a fondo.
</details>

<details class="ej" markdown="1">
<summary>3. En el esquema de un cargador USB que conmuta a 200 kHz, la IA te propone un 1N4148 para rectificar 1 A. ¿Qué dos cosas fallan?</summary>

La velocidad está bien (nanosegundos frente a 5 µs de periodo). Falla la **corriente**: la hoja de Vishay da como máximo 300 mA continuos y 150 mA de media rectificada. Y a 1 A la caída pasaría del voltio: más de 1 W en una cápsula de 500 mW como mucho. Toca un Schottky de potencia (capítulo 3; a fondo, en el libro previsto *Electrónica de potencia*).
</details>
