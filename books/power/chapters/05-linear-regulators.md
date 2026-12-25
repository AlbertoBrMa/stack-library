# Reguladores lineales

Casi todas las placas que has usado tienen uno: el AMS1117 que baja los 5 V del USB a los 3,3 V de un ESP32, el LM7805 de los kits de iniciación, el MCP1700 que alimenta un sensor con pilas durante años. Son **reguladores lineales**: un transistor en serie con la carga que se come la tensión que sobra, gobernado por un lazo de realimentación que mantiene la salida fija pase lo que pase en la entrada o en la carga. El capítulo 1 ya dio su veredicto energético (su rendimiento nunca pasa de `Vsal/Vent`); este capítulo los abre para ver cómo funcionan, por qué unos necesitan 2 V de margen y otros 0,2 V, por qué algunos oscilan si les pones un condensador «demasiado bueno» y cuándo son la elección correcta.

Construirás uno en el simulador, con piezas que ya conoces: el MOSFET de canal P IRF9540N como elemento en serie, el operacional LM358 de *Electrónica analógica* como amplificador de error y un TL431 como referencia. Con él medirás la caída mínima, la regulación y, cambiando el condensador de salida, verás nacer una oscilación. En la mesa lo montarás.

## Del zener al regulador en serie

El regulador más simple es el del capítulo 4 de *Electrónica analógica*: una resistencia en serie y un zener en paralelo con la carga. El zener se queda con la corriente que la carga no quiere, y la resistencia cae la diferencia. Allí viste su defecto: con la carga desconectada, toda la corriente pasa por el zener, y con mucha carga, el zener se queda sin corriente y deja de regular. Es un regulador **paralelo** que despilfarra en reposo.

Un regulador **serie** pone el elemento que cae la tensión entre la entrada y la carga, y lo gobierna para que la salida valga lo que debe. Todos tienen los mismos cuatro bloques:

1. Una **referencia** de tensión precisa y estable (un *bandgap*, capítulo 4 de *Electrónica analógica*, de 1,2 a 2,5 V).
2. Un **divisor** que toma una fracción de la salida.
3. Un **amplificador de error** que compara las dos y amplifica la diferencia.
4. Un **elemento de paso**: el transistor en serie, que el amplificador abre más o menos.

Es la realimentación negativa del capítulo 15 de *Electrónica analógica*: si la salida baja, el amplificador abre más el transistor y la salida vuelve a subir. En equilibrio, la tensión del divisor iguala la de la referencia, así que `Vsal = Vref·(1 + R1/R2)`. Este es el que vas a simular y montar:

![Esquema eléctrico de un regulador LDO discreto. La fuente Vent alimenta la fuente del MOSFET de canal P M1 (IRF9540N), cuyo drenador es la salida sal. De sal bajan el divisor R1 de 10 kΩ y R2 de 10 kΩ, con el punto medio fb; el condensador de salida Cout de 22 µF en serie con su ESR, y la carga de 10 Ω, todo a masa. El amplificador de error LM358, alimentado entre Vent y masa, tiene su entrada no inversora (+) en fb, su entrada inversora (−) en el nudo ref, y su salida en la puerta de M1. La referencia es un TL431 conectado como zener de 2,5 V entre ref y masa, alimentado desde Vent a través de una resistencia de 1 kΩ.](figures/05-discrete-ldo.svg "Un LDO discreto: el IRF9540N en serie, el LM358 compara la mitad de la salida con los 2,5 V del TL431")

Fíjate en la polaridad. Con un MOSFET de canal P, **subir** la tensión de puerta lo **cierra** (V_GS se hace menos negativa) y baja la salida. Así que el divisor va a la entrada **no inversora**: si la salida sube, fb sube, la salida del amplificador sube, el MOSFET conduce menos y la salida vuelve a bajar. Con el divisor en la otra entrada, el lazo sería de realimentación positiva y la salida se iría a un extremo.

## Por qué cada regulador necesita su margen

La **caída mínima** (*dropout*) es la diferencia entre entrada y salida por debajo de la cual el regulador deja de regular: el elemento de paso ya está abierto del todo y no puede caer menos. La pone el tipo de elemento de paso, y separa tres familias:

| Familia | Elemento de paso | Ejemplo, según su hoja | Caída mínima | Corriente de reposo |
|---|---|---|---|---|
| Clásico | Darlington NPN | LM7805 (TI) | 2 V a 1 A | hasta 8 mA a 25 °C |
| Casi LDO | NPN gobernado por un PNP | AMS1117 (Advanced Monolithic Systems) | 1,1 V típica, 1,3 V máxima a 0,8 A | 5 mA típica |
| LDO bipolar | PNP | LM2940 (TI) | 0,5 V típica a 1 A | 30 mA típica a 1 A |
| LDO CMOS | MOSFET de canal P | MCP1700 (Microchip) | 178 mV típica a 250 mA | 1,6 µA típica |

- En el **clásico**, la salida está en el emisor del NPN. Para que conduzca, su base tiene que estar una V_BE por encima de la salida; en un Darlington, dos; y el transistor que alimenta esa base necesita su propio margen sobre la entrada. Suma unos 2 V.
- En el **casi LDO**, un PNP alimenta la base del NPN desde la entrada con solo su tensión de saturación de margen: la caída es una V_BE más esa saturación, poco más de 1 V.
- En el **LDO** (*low dropout*), el elemento de paso tiene la entrada en su emisor o en su fuente y la salida en su colector o drenador: solo hace falta que se sature. Con un PNP, la caída es su `V_CE(sat)`, unas décimas de voltio; con un MOSFET de canal P, `I·R_DS(on)`, que con poca corriente es casi nada.

La última columna tiene su historia. Un PNP como elemento de paso necesita una corriente de base proporcional a la de carga, que se pierde a masa: por eso el LM2940 consume 30 mA con 1 A de salida (con 5 V de diferencia; su hoja advierte de que consume más cerca de la caída mínima). Un MOSFET se gobierna con tensión y no consume corriente de puerta en continua: por eso el MCP1700 se conforma con 1,6 µA, y puede alimentar un sensor durante años con unas pilas.

El LDO discreto del dibujo es un LDO CMOS: su caída mínima es la del IRF9540N con la puerta tan abajo como la puede llevar el LM358 (prácticamente a 0 V). Las simulaciones de este capítulo usan la biblioteca del libro, la `potencia.lib` del capítulo 1, y el operacional LM358 del capítulo 17 de *Electrónica analógica*, copiado tal cual de su biblioteca:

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
* archivo: lm358.lib
* El operacional de Electrónica analógica (capítulo 17), copiado de su modelos.lib.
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
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
```

El TL431 se representa con una fuente ideal de 2,495 V (su valor típico, según la hoja de TI; garantiza entre 2,44 y 2,55 V), y el condensador de salida, con su ESR de 0,34 Ω, la que da Panasonic como impedancia a 100 kHz para un electrolítico FR-A de 22 µF y 50 V. Un barrido de la entrada de 4 a 9,5 V con 0,5 A y con 1 A de carga mide la caída mínima (la entrada a la que la salida ha caído un 1 %, a 4,94 V), y dos puntos de trabajo miden la regulación:

```spice
LDO discreto: caida minima, regulacion de linea y de carga
.include potencia.lib
.include lm358.lib
Vent vent 0 7
Rref vent ref 1k
Vtl ref 0 2.495
X1 fb ref vent 0 g LM358
M1 sal g vent vent MIRF9540N
R1 sal fb 10k
R2 fb 0 10k
Cout sal c 22u
Resr c 0 0.34
Rcarga sal 0 10
.control
op
print v(sal)  $ => 4,984 V
dc Vent 4 9.5 0.01
meas dc vcaida when v(sal)=4.94 cross=1
let caida05 = vcaida - 4.94
meas dc v6 find v(sal) at=6
meas dc v9 find v(sal) at=9
let linea = v9 - v6
print caida05  $ => 70 mV ±3 %
print linea  $ => 0 V ±1e-3
alter Rcarga 5
dc Vent 4 9.5 0.01
meas dc vcaida1 when v(sal)=4.94 cross=1
let caida1 = vcaida1 - 4.94
print caida1  $ => 138 mV ±3 %
alter Rcarga 100
op
print v(sal)  $ => 4,984 V
.endc
.end
```

Salen 4,984 V (los 2 × 2,495 = 4,99 V menos el doble de los 3 mV de desajuste de entrada del LM358). La caída mínima es de **70 mV con 0,5 A y 138 mV con 1 A**: la R_DS(on) del IRF9540N con unos 5 V de puerta, unos 0,14 Ω. Mejor que un LM2940 y treinta veces mejor que un LM7805. La salida no se mueve ni una décima de milivoltio entre 6 y 9 V de entrada ni entre 50 mA y 0,5 A de carga: con 100 000 de ganancia en el amplificador, el lazo corrige casi todo. En la placa real, la deriva y el ruido de la referencia, la tolerancia de las resistencias y la temperatura pesarán mucho más que eso.

## Disipación y rendimiento

Un regulador lineal disipa la diferencia de tensión por la corriente de carga, más la entrada por su propia corriente de reposo:

```python
def p_regulador(v_ent, v_sal, i_sal, i_q):
    return (v_ent - v_sal) * i_sal + v_ent * i_q

def rendimiento(v_ent, v_sal, i_sal, i_q):
    return v_sal * i_sal / (v_ent * (i_sal + i_q))

# Un AMS1117-3.3 alimentando un ESP32 (unos 300 mA en los picos de Wi-Fi) desde 5 V
print(round(p_regulador(5, 3.3, 0.3, 0.005), 3), "W")  # => 0.535 W
# En su SOT-223 con 225 mm² de cobre (65 °C/W, tabla 1 de su hoja), a 40 °C de ambiente:
print(round(40 + 0.535 * 65), "°C en la unión")  # => 75 °C en la unión
# El MCP1700 con un sensor que duerme a 5 µA, desde dos pilas AA (3 V) a 2,8 V:
print(f"{rendimiento(3.0, 2.8, 5e-6, 1.6e-6):.1%}")  # => 70.7%
```

El AMS1117 aguanta bien el ESP32 si la placa le da algo de cobre como disipador. El MCP1700 muestra el otro extremo: con una carga de microamperios, su propia corriente de reposo pesa ya un 25 %, y un regulador con 5 mA de reposo, como el AMS1117, gastaría mil veces más que el sensor que alimenta. Para equipos con pilas, la corriente de reposo es la primera cifra que se mira.

## La estabilidad: por qué importa la ESR del condensador

Un regulador es un lazo de realimentación, y como todo lazo, puede oscilar si la fase da la vuelta antes de que la ganancia caiga por debajo de uno: el margen de fase del capítulo 18 de *Electrónica analógica*. En un LDO el problema es especialmente delicado por cómo es su salida.

En un regulador clásico, la salida es un emisor (un seguidor), con una impedancia de salida baja: el condensador de salida apenas cambia nada. En un LDO, la salida es un colector o un drenador, una salida de **impedancia alta**. Con el condensador de salida forma un **polo** a una frecuencia baja, que además se mueve con la carga (con más carga, menos impedancia, el polo sube). Con el polo del propio amplificador de error, el lazo tiene dos polos dominantes: 180° de giro de fase, el camino directo a la oscilación.

El remedio clásico es la **ESR** del condensador de salida: en serie con la capacidad, pone un **cero** en `1/(2π·ESR·C)`, que devuelve fase justo donde hace falta. Si la ESR es muy pequeña, el cero queda demasiado alto para ayudar:

```python
import math

def cero_esr(esr, c):
    return 1 / (2 * math.pi * esr * c)

print(round(cero_esr(0.34, 22e-6) / 1e3, 1), "kHz con el electrolítico")  # => 21.3 kHz con el electrolítico
print(round(cero_esr(0.005, 22e-6) / 1e6, 2), "MHz con un cerámico")  # => 1.45 MHz con un cerámico
```

Por eso la hoja del LM2940 exige en la salida al menos 22 µF con una ESR **entre 0,1 y 1 Ω**: ni más ni menos. Con demasiada ESR, el cero baja tanto que la ganancia no cae a tiempo y el lazo se vuelve inestable por arriba (y el rizado y los saltos de tensión crecen con la ESR). La misma hoja avisa de que la ESR de un electrolítico de aluminio se multiplica por unas 30 al bajar de 25 a −40 °C, y sugiere poner un tántalo en paralelo. El AMS1117 pide 22 µF de tántalo sólido. Los LDO modernos, como el MCP1700, llevan compensación interna y son estables con un cerámico de 1 µF: su hoja lo pone en la primera página, porque no es algo que se pueda dar por supuesto.

El LDO discreto, con un escalón de carga de 0,1 a 0,6 A, primero con el electrolítico y después con un cerámico de 22 µF y 5 mΩ:

```spice
LDO discreto: escalon de carga con electrolitico y con ceramico
.include potencia.lib
.include lm358.lib
Vent vent 0 7
Rref vent ref 1k
Vtl ref 0 2.495
X1 fb ref vent 0 g LM358
M1 sal g vent vent MIRF9540N
R1 sal fb 10k
R2 fb 0 10k
Cout sal c 22u
Resr c 0 0.34
Rcarga sal 0 50
S1 sal x esc 0 SWIDEAL
Rx x 0 10
Vesc esc 0 PULSE(0 5 1m 1u 1u 1m 2m)
.control
tran 0.2u 2m 0 0.2u
meas tran vmin min v(sal) from=1m to=1.3m
meas tran rizado pp v(sal) from=1.8m to=2m
print vmin  $ => 4,82 V
print rizado  $ => 0 V ±1e-4
alter Resr 0.005
tran 0.2u 2m 0 0.2u
meas tran osc pp v(sal) from=1.8m to=2m
meas tran t1 when v(sal)=4.98 rise=1 from=1.8m
meas tran t2 when v(sal)=4.98 rise=4 from=1.8m
let f = 3/(t2-t1)
print osc  $ => 0,54 V ±5 %
print f  $ => 37 k ±5 %
.endc
.end
```

Con el electrolítico, el escalón de 0,5 A hunde la salida hasta 4,82 V un instante (el amplificador tarda en reaccionar y el condensador da la corriente mientras tanto) y luego queda quieta. Con el cerámico, la salida **oscila** sin parar: 0,54 V pico a pico a unos 37 kHz. Un multímetro seguiría marcando unos 4,98 V, porque promedia; solo el osciloscopio lo ve. En esta simulación, el circuito oscila con menos de unos 10–15 mΩ de ESR y aguanta bien hasta 1 Ω.

## Regulación, rechazo del rizado y protecciones

Las hojas de datos dan unas cuantas cifras más:

- **Regulación de línea** y **de carga**: cuánto cambia la salida con la entrada o con la carga, en continua. Para el LM2940, 20 mV típicos entre 7 V y 26 V de entrada y 35 mV entre 50 mA y 1 A de carga.
- **Rechazo del rizado de la entrada** (PSRR o *ripple rejection*): cuánto atenúa una variación de la entrada. A 120 Hz (el doble de la red de 60 Hz, de ahí la cifra de las hojas estadounidenses), 72 dB típicos para el LM2940 y 75 dB para el AMS1117 (con 22 µF de tántalo), según sus hojas: un rizado de 1 V a la entrada sale como unos 0,25 mV. Pero el rechazo depende del lazo, y el lazo pierde ganancia con la frecuencia: a 100 kHz, la frecuencia de un conmutado, es mucho menor. Un LDO detrás de un buck limpia algo su rizado, no todo; el capítulo 26 vuelve sobre esto.
- **Limitación de corriente**: si la carga pide demasiado, el regulador limita la corriente (el AMS1117, entre 0,9 y 1,5 A). En cortocircuito, la caída es toda la entrada: con 12 V y 1,5 A, 18 W, así que la limitación por sí sola no lo protege, y entra en juego la siguiente.
- **Apagado térmico**: por encima de unos 150 °C en la unión (en el LM7805, por ejemplo), el regulador se apaga y vuelve a arrancar al enfriarse: la avería del capítulo 1.
- **Corriente inversa**: si la salida queda por encima de la entrada (un condensador grande en la salida y la entrada que se desconecta, o una batería conectada en la salida), un LDO de canal P conduce hacia atrás por el **diodo interno** del MOSFET, de drenador a fuente. El LM2940 tiene protección de batería invertida; el LDO discreto, no. La cura habitual es un diodo de la salida a la entrada (que conduzca en ese caso, en vez del interno) o un LDO con bloqueo de corriente inversa.

## Cuándo basta y cuándo no

Un regulador lineal es la mejor opción cuando:

- La diferencia entre entrada y salida es pequeña: de 3,7 V (una batería de litio) a 3,3 V, de 5 V a 3,3 V con poca corriente.
- La corriente es pequeña: decenas de miliamperios, aunque la diferencia sea grande.
- Hace falta una tensión **limpia**: un ADC, un sensor, una referencia, un amplificador de audio. El lineal no tiene ruido de conmutación y además atenúa el que llega por la entrada.
- Importan el coste, el tamaño o la sencillez: tres patillas y dos condensadores.

Y no basta cuando la potencia perdida obliga a un disipador grande o a una caja ventilada, o cuando la batería no puede permitirse tirar la mitad de su energía:

```python
casos = [
    ("ESP32 desde USB", 5.0, 3.3, 0.3),
    ("LED de 1 W desde 12 V", 12.0, 3.2, 0.3),
    ("Raspberry Pi desde 12 V", 12.0, 5.0, 2.5),
]
for nombre, ve, vs, i in casos:
    print(f"{nombre}: {p_regulador(ve, vs, i, 0.005):.1f} W de calor, rendimiento {vs / ve:.0%}")
```

```text
ESP32 desde USB: 0.5 W de calor, rendimiento 66%
LED de 1 W desde 12 V: 2.7 W de calor, rendimiento 27%
Raspberry Pi desde 12 V: 17.6 W de calor, rendimiento 42%
```

El primero, con un SOT-223 y algo de cobre, está bien. El segundo pierde casi tres veces lo que da. El tercero necesitaría un disipador como el de un procesador: es trabajo para un buck. Y muchos diseños combinan los dos: un buck baja la tensión con buen rendimiento hasta un poco por encima de lo necesario, y un LDO de poca caída termina el trabajo y limpia el rizado.

## En la mesa

Vas a montar el LDO discreto del esquema y medir su salida, su caída mínima y su comportamiento con el electrolítico. Material: un IRF9540N atornillado al disipador del capítulo 2 con pasta, un LM358 (usa uno de sus dos amplificadores y conecta el otro como seguidor con su entrada + a masa, para que no oscile suelto), un TL431 con su patilla de referencia unida al cátodo, una resistencia de 1 kΩ, dos de 10 kΩ al 1 %, un electrolítico de 22 µF y 25 V o más (una serie de baja impedancia, como la FR-A de Panasonic), un cerámico de 100 nF entre las patillas de alimentación del LM358 y una carga de 10 Ω y 10 W.

1. Ajusta la fuente a 7 V con 0,8 A de límite. Mide la salida sin carga y con la carga de 10 Ω.
2. Con la carga, baja la entrada poco a poco desde 7 V y anota la entrada a la que la salida cae un 1 % por debajo de su valor (la caída mínima es la diferencia entre las dos).
3. Sube la entrada a 9 V, espera diez minutos y mide la temperatura de la lengüeta del IRF9540N. Calcula la potencia que disipa.
4. Con el osciloscopio en la salida (acoplamiento en alterna, 20 mV/div), conecta y desconecta la carga y mira el transitorio.

Los valores esperados, con la tolerancia del TL431 (2,44–2,55 V, según su hoja) y de las resistencias del 1 %:

```python
def v_salida(v_ref, r1, r2, v_os=0.003):
    return (v_ref - v_os) * (1 + r1 / r2)

print(round(v_salida(2.495, 10e3, 10e3), 3))  # => 4.984
lo = v_salida(2.44, 9.9e3, 10.1e3)
hi = v_salida(2.55, 10.1e3, 9.9e3)
print(round(lo, 2), round(hi, 2))  # => 4.83 5.15
# Potencia en el IRF9540N con 9 V y 0,5 A, y su temperatura con un disipador de 20 °C/W
p_mos = (9 - 4.984) * 0.4984
print(round(p_mos, 2), "W;", round(25 + p_mos * (1.1 + 0.5 + 20)), "°C en la unión")  # => 2.0 W; 68 °C en la unión
# Consumo propio: el TL431 (por su resistencia de 1 kΩ), el divisor y el LM358 (unos 0,7 mA)
i_q = (9 - 2.495) / 1e3 + 4.984 / 20e3 + 0.7e-3
print(round(i_q * 1000, 1), "mA;", f"rendimiento con 9 V: {rendimiento(9, 4.984, 0.4984, i_q):.1%}")  # => 7.5 mA; rendimiento con 9 V: 54.6%
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Salida, sin carga y con 10 Ω | 4,98 V | 4,83–5,15 V; entre las dos, menos de 1 mV de diferencia |
| Caída mínima con 0,5 A | 70 mV (modelo) | 50–150 mV: depende de la R_DS(on) de tu IRF9540N con unos −5 V de puerta, que la hoja no garantiza (solo da 117 mΩ con −10 V) |
| Potencia en el MOSFET con 9 V | 2,0 W | — |
| Lengüeta con 9 V, tras 10 min | unos 66 °C con 20 °C/W (la unión, a 68 °C) | según tu disipador |
| Transitorio al conectar la carga | un hundimiento de unos 0,15 V que se recupera en decenas de microsegundos | sin oscilación sostenida |

La caída mínima es el resultado más interesante: compárala con los 2 V del LM7805 y los 0,5 V del LM2940. Si la mides con 1 A (una carga de 5 Ω), debería doblarse, porque es una resistencia.

## Avería

Un compañero ha montado el LDO y, «para mejorarlo», ha cambiado el electrolítico de 22 µF por un cerámico de 22 µF, que tiene mucha menos ESR. El multímetro marca 4,98 V en la salida, como antes. Pero el LM358 está templado, el IRF9540N se calienta un poco más que antes con la misma carga y el microcontrolador que alimenta se reinicia de vez en cuando. En el osciloscopio, la salida es una senoide deformada de medio voltio pico a pico a unas decenas de kilohercios.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El regulador **oscila**. Con el electrolítico, la ESR de 0,34 Ω ponía un cero hacia 21 kHz que devolvía al lazo la fase que le quitaban el polo del amplificador y el de la salida. Con el cerámico, de 5 mΩ, el cero sube a 1,45 MHz, por encima de donde el lazo lo necesita: el margen de fase desaparece y el lazo se convierte en un oscilador. La simulación lo reproduce: 0,54 V pico a pico a unos 37 kHz.

El multímetro no lo ve, porque promedia: la media sigue siendo casi 4,98 V. El calor extra viene de que el MOSFET y el amplificador están todo el tiempo pasando por zona lineal, arriba y abajo, y los valles de la oscilación (unos 4,7 V) son los que hacen saltar el detector de baja tensión del microcontrolador.

Las curas, de más simple a más elegante: volver a poner el electrolítico (o el cerámico con una resistencia de 0,3 Ω en serie, que hace de ESR artificial); o compensar el lazo para que no dependa de la ESR, con un condensador pequeño entre la salida del amplificador y su entrada inversora (o un par RC), que baja el polo del amplificador y aleja el problema. Es lo que hacen por dentro los LDO modernos que admiten cerámicos. La lección vale para cualquier regulador: **el condensador de salida es parte del lazo**, y su ESR, una especificación más, como dice la hoja del LM2940.
</details>

## Resumen

- Un regulador lineal serie tiene una referencia, un divisor, un amplificador de error y un elemento de paso. La salida es `Vref·(1 + R1/R2)`.
- La caída mínima la pone el elemento de paso: unos 2 V con un Darlington NPN (LM7805), 1,1–1,3 V con un casi LDO (AMS1117), unas décimas con un PNP (LM2940) o `I·R_DS(on)` con un MOSFET de canal P (MCP1700, el LDO discreto: 70 mV con 0,5 A).
- Disipa `(Vent − Vsal)·I + Vent·I_q`. Para equipos con pilas, la corriente de reposo manda: 1,6 µA en el MCP1700 frente a 5 mA en el AMS1117.
- Un LDO tiene una salida de alta impedancia que, con el condensador de salida, pone un polo que se mueve con la carga. La ESR del condensador pone un cero que estabiliza: el LM2940 exige una ESR entre 0,1 y 1 Ω, y con un cerámico, el LDO discreto oscila a 37 kHz. Los LDO modernos se compensan por dentro.
- El rechazo del rizado es bueno a baja frecuencia (70–75 dB típicos a 120 Hz) y mucho peor a la frecuencia de un conmutado.
- Protecciones: limitación de corriente, apagado térmico y, en algunos, protección contra corriente inversa (un LDO de canal P conduce hacia atrás por su diodo interno).
- El lineal gana con poca diferencia de tensión, poca corriente o cuando hace falta una tensión limpia; para el resto, un conmutado, o un conmutado seguido de un LDO.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Diseñas una placa alimentada por una batería de litio (de 4,2 V cargada a 3,0 V descargada) que necesita 3,3 V y 150 mA. ¿Sirve un AMS1117-3.3? ¿Y un MCP1700-3.3? ¿Hasta qué tensión de batería regula cada uno?</summary>

El AMS1117 necesita su caída mínima, 1,1 V típica (1,3 V como máximo a 0,8 A; con 150 mA, algo menos, pero sigue rondando el voltio): regularía mientras la batería esté por encima de unos 4,3–4,4 V. Es decir, **nunca**: ni con la batería recién cargada. Su salida seguiría a la batería menos un voltio.

El MCP1700 tiene 178 mV típicos a 250 mA (su hoja garantiza 250 mA para las salidas de 2,5 V o más y 200 mA para las menores). Con 150 mA, algo menos de 0,15 V: regula hasta que la batería baja de unos 3,45 V, la mayor parte de su capacidad útil. Por debajo, la salida sigue a la batería, y un microcontrolador de 3,3 V suele funcionar todavía hasta 3,0 V o menos. Entre los dos, solo el MCP1700 (o un convertidor buck-boost, capítulo 13) sirve.
</details>

<details class="ej" markdown="1">
<summary>2. En el LDO discreto quieres 3,3 V en lugar de 5 V con el mismo TL431. ¿Qué cambias? ¿Funcionaría el circuito tal cual con 4 V de entrada?</summary>

Con la referencia de 2,495 V, `3,3 = 2,495·(1 + R1/R2)`, así que `R1/R2 = 0,323`: por ejemplo, R2 = 10 kΩ y R1 = 3,3 kΩ (que da 3,32 V).

Con 4 V de entrada el problema está en el LM358: su rango de modo común de entrada llega solo hasta 1,5 V por debajo de su alimentación (2 V en todo el rango de temperatura, según la hoja de TI), y su salida tampoco sube más allá (es el `vhi` del modelo). Con 4 V, eso deja las entradas como mucho en 2,5 V, justo donde está la referencia: sin ningún margen, y fuera de garantía en caliente. Abrir el MOSFET no es problema (la salida del LM358 sí baja hasta casi 0 V), pero comparar bien, sí.

Las soluciones: una referencia más baja (el TLV431 es un TL431 de 1,24 V) o un operacional *rail-to-rail*, como el MCP6002 de *Electrónica analógica*, que con 4 V trabaja dentro de sus 6 V máximos y con las entradas hasta la alimentación.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para alimentar un amplificador de audio de un altavoz bluetooth desde una batería de 7,4 V, «un buck a 5 V seguido de un LDO a 5 V, para eliminar el ruido». ¿Qué hay de malo? ¿Cómo lo arreglarías?</summary>

Un LDO de 5 V necesita su caída mínima por encima de los 5 V: con 5 V en la entrada, no regula, solo deja pasar el buck menos unas décimas, con todo su rizado (el lazo está saturado, con el elemento de paso abierto del todo, y no rechaza nada). La idea de combinar los dos es buena; las tensiones no.

La forma correcta: el buck a una tensión un poco por encima de la salida más la caída mínima del LDO, con margen para el rizado del buck y las tolerancias: con un LDO de 0,2 V de caída a la corriente del amplificador, el buck a unos 5,5–5,6 V. El LDO pierde entonces `0,5 V·I`, poco, y filtra el rizado del buck en la medida en que su rechazo a esa frecuencia lo permita (consulta la curva de PSRR frente a frecuencia en su hoja: a la frecuencia del buck puede ser de solo 20–40 dB). Si hace falta más, un filtro LC entre los dos (capítulo 26).
</details>
