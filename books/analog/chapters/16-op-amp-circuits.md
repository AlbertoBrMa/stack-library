# Circuitos con operacionales

Con las dos reglas del capítulo 15 (las entradas no toman corriente y, con realimentación negativa, están a la misma tensión) se analiza casi cualquier circuito con operacionales en un par de líneas. Este capítulo es un catálogo de los que más vas a encontrar en esquemas reales: el que mezcla señales, el que mide una diferencia ignorando lo común, el que convierte la corriente de un fotodiodo en tensión, el que integra, el que da una corriente fija y el que rectifica milivoltios. De cada uno verás la idea, la cuenta, la simulación y la trampa que lo estropea en la mesa, casi siempre una de tres: resistencias que deberían ser iguales y no lo son, una continua pequeña que el circuito amplifica sin querer, o un lazo que deja de ser estable. Salvo uno, todos usan el MCP6002 a 5 V, y todos empiezan por una masa virtual bien hecha.

## La masa virtual bien hecha

La **masa virtual** de 2,5 V más sencilla (capítulo 15), un divisor de dos resistencias de 10 kΩ, es vista desde fuera una fuente de 2,5 V con 5 kΩ en serie: cualquier corriente que le entre por las resistencias que van a ella la mueve. Por eso se desacopla: 10 µF con 5 kΩ ponen un polo en 3,2 Hz, y por encima es casi un cortocircuito en alterna; el mismo condensador filtra el ruido de la alimentación, que el divisor dejaría pasar a la mitad. Si varias etapas la comparten o le piden continua, se **amortigua con un seguidor**: el divisor desacoplado a la entrada no inversora de medio MCP6002, cuya salida tiene décimas de ohmio (capítulo 15). Sin un condensador grande pegado a esa salida, o con unas decenas de ohmios delante de él: un seguidor con carga capacitiva puede oscilar (capítulo 18).

Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

## El sumador

Varias resistencias de entrada a la misma entrada inversora: como esa entrada está fija, cada fuente inyecta su corriente (v_i − v_ref)/R_i sin enterarse de las demás, y todas pasan por R_f, así que v_sal = v_ref − R_f·Σ(v_i − v_ref)/R_i. Es el **mezclador** de una mesa de sonido: tres entradas de 10 kΩ y R_f = 10 kΩ suman tres señales con ganancia −1. Que las entradas no se carguen entre sí es mérito de la masa virtual.

## El amplificador diferencial

Un sensor en puente, una resistencia de medida en un cable de alimentación, una línea balanceada de audio: muchas señales útiles son la **diferencia** entre dos tensiones que comparten una componente grande, el **modo común**. El amplificador diferencial con un operacional y cuatro resistencias da

```text
v_sal = (R_2/R_1)·(v₊ − v₋) + v_ref      si R_3/R_4 = R_1/R_2
```

con R_1 de la entrada v₋ a la entrada inversora, R_2 de la salida a la inversora, R_3 de v₊ a la no inversora y R_4 de la no inversora a v_ref. La condición entre paréntesis es la trampa: el modo común solo se cancela si los dos divisores son **iguales**. Si no, una parte del modo común pasa a la salida. La **relación de rechazo al modo común** (CMRR) es la ganancia diferencial dividida por la de modo común. Simulado con ganancia 1, 10 mV de diferencia sobre 2,5 V de modo común, y después con 1 V más de modo común y una resistencia un 1 % alta:

```spice
Amplificador diferencial y de instrumentacion
.include modelos.lib
Vdd vdd 0 5
Vref ref 0 2.5
Vcm cm 0 2.5
Vd dd 0 dc 10m
Ep inp cm dd 0 0.5
En inn cm dd 0 -0.5
R1 inn a 10k
R2 a sd 10k
R3 inp b 10k
R4 b ref 10k
X1 b a vdd 0 sd MCP6002
XA inp na vdd 0 oa MCP6002
XB inn nb vdd 0 ob MCP6002
Rfa oa na 10k
Rg na nb 1k
Rfb ob nb 10k
R5 ob c 10k
R6 c si 10k
R7 oa d 10k
R8 d ref 10k
XC d c vdd 0 si MCP6002
.control
op
let gd = (v(sd)-2.5)/10m
let gi = (v(si)-2.5)/10m
print gd  $ => 1,000
print gi  $ => 21,0
alter Vd dc = 0
alter Vcm dc = 3.5
alter R4 10.1k
op
let acm = v(sd)-2.5
let cmrr = 20*log10(1/abs(acm))
print acm  $ => 4,98 mV
print cmrr  $ => 46,1 dB ±0,1
.endc
.end
```

Con una sola resistencia un 1 % alta, 1 V de modo común produce 5 mV a la salida, los mismos que produciría una diferencia de 5 mV: un CMRR de 46 dB. En el peor caso, con las cuatro resistencias en el extremo de su tolerancia en la dirección mala:

```python
import itertools
import math

def ganancia_comun(r1, r2, r3, r4):
    return r4 / (r3 + r4) * (1 + r2 / r1) - r2 / r1

for t in (0.05, 0.01):
    peor = max(abs(ganancia_comun(*(10e3 * f for f in fs)))
               for fs in itertools.product((1 - t, 1 + t), repeat=4))
    print(f"{t:.0%}: CMRR {20 * math.log10(1 / peor):.1f} dB")
```

```text
5%: CMRR 19.6 dB
1%: CMRR 33.9 dB
```

Con resistencias del 5 %, el modo común puede salir atenuado solo diez veces; del 1 %, cincuenta. La aproximación habitual es CMRR ≈ (1 + G)/(4t) para ganancia G y tolerancia t. Por eso los diferenciales integrados llevan resistencias emparejadas en el chip, y por eso el CMRR del operacional (76 dB típicos en el MCP6002 según su hoja) casi nunca es el límite: lo son tus resistencias.

## El amplificador de instrumentación

El diferencial carga al sensor (su entrada es de 10–20 kΩ) y cambiar su ganancia exige cambiar dos resistencias sin desemparejarlas. El **amplificador de instrumentación** de tres operacionales pone delante dos no inversores que comparten una sola resistencia R_g entre sus entradas inversoras. Por el cortocircuito virtual, la diferencia de entrada aparece entera sobre R_g; su corriente, (v₊ − v₋)/R_g, pasa también por las dos R_f, así que la diferencia entre las salidas de la primera etapa es (v₊ − v₋)·(1 + 2R_f/R_g). El **modo común**, en cambio, pasa por la primera etapa con ganancia 1: no circula corriente por R_g si las dos entradas suben a la vez. Después, el diferencial de ganancia 1 resta y refiere el resultado a v_ref:

![Esquema del amplificador de instrumentación de tres operacionales. v₊ entra por la entrada + de XA y v₋ por la entrada + de XB. La entrada − de XA es el nodo na y la de XB, el nodo nb; entre na y nb está Rg de 1 kΩ. Rfa de 10 kΩ va de la salida oa a na y Rfb de 10 kΩ de la salida ob a nb. En la segunda etapa, oa pasa por R7 de 10 kΩ al nodo d, la entrada + de XC, y R8 de 10 kΩ va de d a ref; ob pasa por R5 de 10 kΩ al nodo c, la entrada − de XC, y R6 de 10 kΩ va de c a la salida si.](figures/16-instrumentation-amp.svg "El amplificador de instrumentación: dos no inversores que comparten Rg y un diferencial")

En la simulación anterior, con R_f = 10 kΩ y R_g = 1 kΩ, la ganancia es 1 + 20 = 21, y se cambia con una sola resistencia. La usarás para la báscula del capítulo 28. Sus límites con alimentación única: las salidas de la primera etapa son el modo común más y menos la diferencia amplificada, y las dos tienen que caber entre los raíles.

## El integrador y el derivador

Con un condensador en lugar de R_f, la corriente v_ent/R que entra por la resistencia carga el condensador, y la salida es la integral de la entrada: v_sal = −(1/RC)·∫v_ent dt. Una cuadrada se convierte en triangular, que es como funciona el generador del capítulo 25. Pero el integrador integra **todo**, incluida la tensión de offset del operacional: en continua no tiene realimentación (el condensador es un circuito abierto), su ganancia es la de lazo abierto y unos milivoltios de offset llevan la salida a un raíl. La cura es una resistencia grande en paralelo con el condensador, que limita la ganancia en continua a R_p/R a costa de que el circuito solo integre por encima de 1/(2πR_pC). Un MCP6002 con 3 mV de offset (dentro de los ±4,5 mV máximos de la hoja; el MCP6002 de la biblioteca tiene 0 mV, así que se usa el genérico con sus mismos parámetros y ese offset):

```spice
Integrador con y sin resistencia en paralelo
.include modelos.lib
Vdd vdd 0 5
Vref ref 0 2.5
R1 ref n1 10k
C1 n1 s1 100n
X1 ref n1 vdd 0 s1 OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=3m vhi=0.025 vlo=0.025 iq=0.1m
R2 ref n2 10k
C2 n2 s2 100n
Rp n2 s2 1meg
X2 ref n2 vdd 0 s2 OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=3m vhi=0.025 vlo=0.025 iq=0.1m
.ic v(s1)=2.5 v(n1)=2.5 v(s2)=2.5 v(n2)=2.5
.control
op
print v(s1)  $ => 4,98 V ±0,02
print v(s2)  $ => 2,803 V
tran 1m 2 0 1m uic
meas tran t4 when v(s1)=4 rise=1
print t4  $ => 0,499 s
.endc
.end
```

Sin entrada, el análisis de continua ya da la respuesta: sin resistencia en paralelo, la salida está en el raíl. Partiendo de 2,5 V, sube a 3 mV/(10 kΩ · 100 nF) = 3 V/s y llega a 4 V en medio segundo. Con 1 MΩ en paralelo, el offset sale multiplicado por 101: 2,803 V.

El **derivador** (condensador a la entrada, resistencia en la realimentación) tiene dos problemas: su ganancia crece con la frecuencia, así que amplifica sobre todo ruido, y su realimentación añade un retraso de fase que, con el del operacional, deja el lazo casi sin margen (capítulo 18). La cura es una resistencia en serie con el condensador:

```spice
Derivador ideal y derivador con resistencia en serie
.include modelos.lib
Vdd vdd 0 5
Vref ref 0 2.5
Vin ent ref dc 0 ac 1
C1 ent n1 100n
R1 n1 s1 10k
X1 ref n1 vdd 0 s1 MCP6002
Rs ent a 1k
C2 a n2 100n
R2 n2 s2 10k
X2 ref n2 vdd 0 s2 MCP6002
.control
op
ac dec 100 10 1meg
meas ac pico max vdb(s1)
meas ac fpico when vdb(s1)=pico
meas ac pico2 max vdb(s2)
print pico  $ => 81,6 dB ±2 %
print fpico  $ => 12,6 kHz ±2 %
print pico2  $ => 20,0 dB ±0,1
.endc
.end
```

El derivador ideal debería ganar 2π·f·RC, unos 38 dB a 12,6 kHz (la media geométrica entre 1/(2πRC) ≈ 159 Hz y el GBW); tiene un pico de más de 80 dB, una resonancia que en la mesa se ve como oscilación. Con 1 kΩ en serie, la ganancia se aplana en R_2/R_s = 10 (20 dB) y el pico desaparece.

## El amplificador de transimpedancia

Un fotodiodo da una **corriente** proporcional a la luz: según la hoja del BPW34 (Vishay, documento 81521), 50 µA típicos y 40 µA como mínimo con 1 mW/cm² a 950 nm, y 75 µA típicos con 1.000 lux de iluminante A. Con una resistencia a masa, la tensión del diodo cambia con la luz y con ella su capacidad y su linealidad. El **amplificador de transimpedancia** lleva la corriente a la entrada inversora, que el lazo mantiene a 0 V, y la hace pasar por R_f: v_sal = I·R_f, con el diodo siempre a 0 V.

La capacidad del fotodiodo es la trampa: está en la entrada inversora, y con R_f forma un polo en la red de realimentación que, como en el derivador, se come el margen de fase. La hoja da 25 pF típicos con 3 V inversos y más cuanto menor es la tensión; la simulación supone 50 pF con 0 V, una suposición prudente. La cura es un condensador pequeño en paralelo con R_f, del orden de √(C_d/(2π·R_f·GBW)) ≈ 9 pF:

```spice
Transimpedancia con fotodiodo
.include modelos.lib
Vdd vdd 0 5
Ifd n1 0 dc 20u ac 1u
Cd n1 0 50p
Rf s n1 100k
X1 0 n1 vdd 0 s MCP6002
Ifd2 n2 0 dc 20u ac 1u
Cd2 n2 0 50p
Rf2 s2 n2 100k
Cf2 s2 n2 10p
X2 0 n2 vdd 0 s2 MCP6002
.control
op
print v(s)  $ => 2,000 V
ac dec 100 100 10meg
meas ac pico max vdb(s)
let realce = pico - vdb(s)[0]
let ref = vdb(s2)[0] - 3
meas ac f3 when vdb(s2)=ref
print realce  $ => 20,7 dB ±0,2
print f3  $ => 200 kHz ±2 %
.endc
.end
```

Con 20 µA y 100 kΩ, la salida está en 2,0 V. Sin condensador de realimentación, la respuesta tiene un pico de 20,7 dB hacia 180 kHz: casi oscila. Con 10 pF queda plana hasta 200 kHz. El fotodiodo va con el cátodo a la entrada inversora y el ánodo a masa, para que la salida sea positiva.

## La fuente de corriente de Howland

A veces hace falta una corriente fija que no dependa de la carga: excitar una NTC o una galga (capítulo 26), probar un LED. La **fuente de Howland** usa cuatro resistencias iguales: la tensión de control entra por R_4 al nodo de la carga, R_3 va de la salida a ese mismo nodo (realimentación positiva) y R_1–R_2 forman un no inversor de ganancia 2 desde la carga (negativa). Las dos realimentaciones se compensan de forma que la corriente por la carga es v_ent/R, sea cual sea la carga. Necesita salida hacia los dos lados, así que la simulación usa el operacional genérico con ±9 V:

```spice
Fuente de corriente de Howland
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
Vin ent 0 1
R1 0 n 10k
R2 n s 10k
R3 s x 10k
R4 ent x 10k
RL x 0 1k
X1 x n vcc vee s OPAMP
.control
op
let il = v(x)/1k
print il  $ => 100 µA
alter RL 4.7k
op
let il2 = v(x)/4.7k
print il2  $ => 100 µA
.endc
.end
```

100 µA con 1 kΩ y con 4,7 kΩ. Como en el diferencial, depende de que las resistencias estén emparejadas: si no, la resistencia de salida es finita (incluso negativa) y con ciertas cargas oscila.

## El rectificador de precisión

Un diodo no rectifica una señal de 100 mV: no llega a su codo. Metido dentro del lazo de un seguidor, sí. En el **superdiodo**, el diodo va entre la salida del operacional y el nodo de salida, y la realimentación se toma después del diodo: cuando la entrada es positiva, el operacional sube su salida lo que haga falta (la señal más la caída del diodo) para que la salida siga a la entrada; cuando es negativa, el diodo se corta y la carga deja la salida a 0 V. La caída del diodo queda dividida por la ganancia de lazo. Con 0,1 V de pico a 1 kHz:

```spice
Rectificador de precision frente a un diodo solo
.include modelos.lib
Vdd vdd 0 5
Vin ent 0 sin(0 0.1 1k)
D1 ent s1 D1N4148
R1 s1 0 10k
X1 ent s2 vdd 0 o MCP6002
D2 o s2 D1N4148
R2 s2 0 10k
.control
tran 2u 5m 1m 2u
meas tran m1 max v(s1)
meas tran m2 max v(s2)
print m1  $ => 98,6 µV ±2 %
print m2  $ => 100,0 mV
.endc
.end
```

El diodo solo deja pasar 0,1 mV; el superdiodo, los 100 mV enteros. Su límite es la velocidad: en cada semiciclo negativo la salida del operacional cae al raíl y al volver sube con su *slew rate* (0,6 V/µs), un retraso de cerca de un microsegundo que a decenas de kilohercios ya se nota. Y la entrada baja de 0 V: el MCP6002 lo admite hasta −0,3 V (rango en modo común de su hoja).

## En la mesa

Monta la transimpedancia con un BPW34 y medio MCP6002 a 5 V: entrada no inversora a masa, cátodo del fotodiodo (la patilla marcada) a la entrada inversora y ánodo a masa, R_f = 100 kΩ y C_f = 10 pF en paralelo, 100 nF entre las patillas de alimentación.

1. Mide la salida tapando el fotodiodo con el dedo y luego con la luz de la habitación.
2. Excita un LED rojo con el generador (onda cuadrada de 0 a 5 V, 1 kHz, a través de 330 Ω) y ponlo frente al fotodiodo: en el osciloscopio verás la cuadrada en la salida, con flancos de unos microsegundos.

La tensión esperada con luz de bombilla de incandescencia (iluminante A) sale de la cifra de la hoja, 75 µA por cada 1.000 lux:

```python
def salida(lux, rf=100e3):
    corriente = 75e-6 * lux / 1000
    return min(corriente * rf, 4.975)

print(round(salida(300), 2))  # => 2.25
print(round(salida(1000), 3))  # => 4.975
print(round(100e3 * 10e-12 * 2.2 * 1e6, 1))  # => 2.2
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Salida a oscuras | unos 25 mV (el mínimo de la salida, según la hoja) | la corriente de oscuridad (2 nA típicos) daría solo 0,2 mV |
| Salida con 300 lx de luz incandescente | 2,25 V | ±20 % por la sensibilidad (40–50 µA mínima y típica a 950 nm) y mucho más por el ángulo y la medida de la luz |
| Salida con luz de LED | menos que con incandescente | una lámpara LED casi no emite infrarrojo, donde el BPW34 es más sensible |
| Tiempo de subida (10–90 %) | unos 2,2 µs (2,2·R_f·C_f) | más si el LED es lento o C_f real es mayor |

Si la salida está a 5 V con cualquier luz, baja R_f a 22 kΩ (y sube C_f a 47 pF). Si oscila (una franja ancha en lugar de una línea), falta C_f.

## Avería

Un compañero ha montado el integrador con R = 10 kΩ y C = 100 nF para convertir una cuadrada en triangular. Al poco, la salida se queda pegada a 5 V, con generador o sin él. Con la entrada a la masa virtual, la salida va de 2,5 V al raíl en algo menos de un segundo, y más deprisa si toca el chip.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Sin señal, la salida debería quedarse quieta, y se mueve a unos 3 V/s: es una integral de algo constante. Ese algo es la **tensión de offset** del MCP6002: el lazo obliga a la entrada inversora a estar a v_ref + V_os, y la corriente V_os/R carga el condensador sin parar. 3 V/s con 10 kΩ y 100 nF corresponden a 3 mV de offset, dentro de los ±4,5 mV que permite la hoja. Que vaya más deprisa al tocar el chip es la deriva del offset con la temperatura (capítulo 17).

Un integrador sin nada que fije su continua no tiene punto de trabajo: en continua su ganancia es la de lazo abierto. El arreglo es una resistencia en paralelo con el condensador: con 1 MΩ, la ganancia en continua es 100 y la salida queda a 2,5 V + 0,3 V, como en la simulación del capítulo. El circuito sigue integrando por encima de 1/(2π · 1 MΩ · 100 nF) ≈ 1,6 Hz, de sobra para una cuadrada de 1 kHz. Si el offset de 0,3 V molesta, acopla la entrada con un condensador o ajusta v_ref.
</details>

## Resumen

- La masa virtual de un divisor tiene su resistencia de Thévenin: desacóplala y, si varias etapas la usan, amortíguala con un seguidor.
- **Diferencial**: (R_2/R_1)·(v₊ − v₋); su CMRR lo limitan las resistencias: unos 20 dB en el peor caso con el 5 % y 34 dB con el 1 % (ganancia 1).
- **Instrumentación** de tres operacionales: entrada de alta impedancia, ganancia 1 + 2R_f/R_g con una sola resistencia y el modo común con ganancia 1 en la primera etapa.
- **Integrador**: integra también el offset; necesita una resistencia en paralelo. **Derivador**: amplifica el ruido y resuena; necesita una resistencia en serie.
- **Transimpedancia**: v_sal = I·R_f con el fotodiodo a 0 V; la capacidad del diodo pide un condensador en paralelo con R_f.
- **Howland**: corriente v_ent/R independiente de la carga, con resistencias emparejadas.
- **Superdiodo**: rectifica milivoltios metiendo el diodo dentro del lazo; lo limita el *slew rate*.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el modo común pasa con ganancia 1 por la primera etapa de un amplificador de instrumentación, si cada mitad es un no inversor de ganancia 11?</summary>

Cada mitad sería un no inversor de ganancia 1 + R_f/(R_g/2) si R_g fuera a masa por su punto medio, pero no lo es: va de una entrada inversora a la otra. Si las dos entradas suben lo mismo, las dos entradas inversoras suben lo mismo (cortocircuito virtual) y no hay tensión sobre R_g. Sin corriente en R_g no hay corriente en las R_f, así que cada salida sigue a su entrada: ganancia 1. Solo la diferencia produce corriente en R_g, y esa corriente pasa por las dos R_f. Por eso la primera etapa amplifica la diferencia 1 + 2R_f/R_g veces y deja el modo común igual: el CMRR mejora en ese factor antes de llegar al diferencial.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres medir la corriente de un motor de 5 V con una resistencia de 0,1 Ω en el lado alto (entre los 5 V y el motor) y un diferencial de ganancia 20 con MCP6002. ¿Qué tensiones ven las entradas del operacional? ¿Qué error da el modo común con resistencias del 1 %?</summary>

Las dos patas están a unos 5 V de modo común y difieren 0,1 V por amperio. Con R_1 = R_3 = 10 kΩ, R_2 = R_4 = 200 kΩ y v_ref a masa, las entradas del operacional están a 5 · 200/210 ≈ 4,76 V, dentro de su rango. Con CMRR ≈ (1 + G)/(4t) = 21/0,04 = 525 (54 dB), 5 V de modo común equivalen a 5/525 ≈ 9,5 mV diferenciales: 95 mA de error, casi un 10 % con un motor de 1 A. Es el caso para un amplificador de medida de corriente integrado.
</details>

<details class="ej" markdown="1">
<summary>3. Un esquema de una placa de sensor de luz barata conecta el fotodiodo entre los 5 V y una resistencia de 1 MΩ a masa, y mide en el punto medio. Con poca luz funciona; con luz de ventana la lectura deja de cambiar. ¿Por qué? ¿Qué propondrías?</summary>

Con 1 MΩ, bastan 5 µA para que caigan 5 V en la resistencia: el fotodiodo se queda sin tensión inversa y la lectura se satura. La transimpedancia mantiene el diodo a 0 V y el rango lo fija R_f: con 22 kΩ, la salida llega a 5 V con unos 230 µA, la corriente del BPW34 con unos 3.000 lux de iluminante A.
</details>
