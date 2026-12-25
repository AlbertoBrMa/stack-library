# Etapas de salida

El amplificador de emisor común de la parte II da más de ochenta veces de ganancia con una carga de 10 kΩ. Conéctale unos auriculares de 32 Ω y la ganancia cae por debajo de 1: amplifica menos que un cable. El transistor no está mal; es que la etapa no puede dar corriente. Su salida se comporta como una fuente con 4,7 kΩ en serie, y 4,7 kΩ contra 32 Ω es un divisor que se come casi toda la señal. Para mover una carga baja (auriculares, un altavoz, un cable largo) hace falta una **etapa de salida**: un circuito con ganancia de tensión cercana a 1 que sí entrega corriente.

Verás la **clase A**, que conduce siempre y desperdicia casi toda la energía; la **clase B**, que reparte el trabajo entre un NPN y un PNP pero deforma la señal al pasar por cero, y la **clase AB**, que lo arregla con una pequeña corriente de reposo. Calcularás lo que disipa cada transistor y verás por qué una etapa de salida se embala al calentarse. Es la última pieza del amplificador de auriculares del capítulo 14.

## El problema: dar corriente a una carga baja

Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17, van en un fichero que usan todas las simulaciones del capítulo:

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
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

El amplificador de referencia (capítulos 8 y 9), con su carga de 10 kΩ y con 32 Ω en su lugar. La entrada tiene amplitud 1 en alterna, así que `vdb(sal)` es directamente la ganancia en decibelios:

```spice
Amplificador de referencia con carga de 10 k y de 32 ohmios
.include modelos.lib
Vcc vcc 0 9
Vin ent 0 dc 0 ac 1
C1 ent b 10u
R1 vcc b 56k
R2 b 0 10k
Q1 c b e Q2N3904
RC vcc c 4.7k
RE e 0 1k
CE e 0 100u
C2 c sal 10u
RL sal 0 10k
.control
op
print @q1[ic]  $ => 0,690 mA
ac dec 20 10 10meg
meas ac g10k find vdb(sal) at=1k
print g10k  $ => 38,3 dB ±0,1
alter RL 32
ac dec 20 10 10meg
meas ac g32 find vdb(sal) at=1k
print g32  $ => -1,57 dB ±0,05
.endc
.end
```

De 38,3 dB (82 veces) a −1,6 dB (0,84 veces). A mano: la etapa es una fuente de corriente g_m·v_be que empuja contra R_C en paralelo con la carga. Con g_m = I_C/V_T ≈ 26,7 mS, la ganancia es 26,7 mS · (4,7 kΩ‖10 kΩ) ≈ 85, y con 32 Ω, 26,7 mS · (4,7 kΩ‖32 Ω) ≈ 0,85. Bajar R_C a 32 Ω no es solución: para centrar el punto de trabajo harían falta unos 140 mA de reposo. Hace falta otra etapa detrás con impedancia de salida baja: el **seguidor de emisor** del capítulo 10, pensado para dar corriente. Las etapas de salida se clasifican por la parte del ciclo en que conduce cada transistor.

## Clase A: el seguidor que siempre conduce

En **clase A**, el transistor conduce durante todo el ciclo: su corriente de reposo es mayor que el pico que pide la carga. El ejemplo más sencillo es un seguidor de emisor con una resistencia a la alimentación negativa, con ±9 V (dos pilas de 9 V en serie, con la unión entre ellas como masa):

![Esquema eléctrico del seguidor en clase A. La entrada ent va a la base del transistor Q1, un 2N3904, con el colector a +9 V. Del emisor (nudo sal) baja la resistencia RE de 470 Ω a −9 V, y en serie sale el condensador CO de 1000 µF hasta el nudo car, con la carga RL de 100 Ω a 0 V.](figures/13-class-a-follower.svg "Seguidor de emisor en clase A con RE a la alimentación negativa")

En reposo pasan (9 − 0,7)/470 ≈ 17,6 mA por R_E. Cuando la señal sube, el transistor conduce más y empuja corriente a la carga. Cuando baja, quien tira de la carga es R_E, y con el transistor cortado la salida solo baja hasta que la corriente de reposo se reparte entre R_E y la carga: se recorta en −I_q·(R_E‖R_L).

```spice
Seguidor de emisor en clase A con carga de 100 ohmios
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
Vin ent 0 dc 0 sin(0 3 1k)
Q1 vcc ent sal Q2N3904
RE sal vee 470
CO sal car 1000u
RL car 0 100
.control
op
print @q1[ic]  $ => 17,5 mA
tran 1u 104.999m 100.999m 1u
meas tran vmax max v(car)
meas tran vmin min v(car)
print vmax  $ => 2,71 V ±2 %
print vmin  $ => -1,49 V ±2 %
.endc
.end
```

Con 3 V de pico a la entrada, la salida sube a 2,7 V pero no baja de −1,5 V (17,5 mA · 82 Ω = 1,44 V, más lo que aún conduce el transistor). Y las pilas entregan 18 V · 17,5 mA = 315 mW haya música o no, para dar a la carga, con la máxima señal simétrica, 1,44²/(2·100) ≈ 10 mW. Un 3 %.

Ni el caso ideal es bueno: con la carga en serie con la alimentación y el punto de trabajo en V/2, la carga recibe como mucho (V/2)²/(2R_L) de los V·(V/2)/R_L que entrega la fuente, un **rendimiento** del 25 %. Con una fuente de corriente y ±V, también 25 %, porque se toma I_q de las dos pilas; solo con un transformador en la carga se llega al 50 %. Y con música, de amplitud media mucho menor que la de pico, quedan pocos puntos. La clase A se usa donde la potencia es pequeña: un preamplificador, el seguidor de un sensor.

## Clase B: dos seguidores complementarios

En **clase B** nadie conduce sin motivo. Un seguidor NPN empuja la salida en el semiciclo positivo y uno PNP tira de ella en el negativo; en reposo los dos están cortados. Es el **push-pull** complementario:

![Esquema eléctrico del push-pull en clase B. La entrada ent va a las dos bases, unidas: la del NPN Q1 (2N3904), arriba, con el colector a +9 V, y la del PNP Q2 (2N3906), abajo, con el colector a −9 V. Los dos emisores se unen en la salida sal, con la carga RL de 100 Ω a 0 V.](figures/13-class-b-push-pull.svg "Push-pull complementario en clase B: un NPN empuja y un PNP tira")

El problema está en el cero. Cada seguidor necesita unos 0,6 V entre base y emisor para conducir: mientras la entrada está entre −0,6 y +0,6 V, ninguno conduce y la salida se queda a 0 V. La senoidal sale con una muesca plana en cada cruce: la **distorsión de cruce**.

Se mide con la **distorsión armónica total** (THD): una señal periódica deformada es su fundamental más armónicos a 2, 3, 4… veces su frecuencia (serie de Fourier), y la THD es el valor eficaz de los armónicos entre el de la fundamental. La orden `fourier` de ngspice solo imprime una tabla, así que la calculamos como se define: la amplitud del armónico k es el doble de la media del producto de la señal por sin(kωt) y por cos(kωt) en un número entero de periodos. Se guardan cuatro periodos exactos (de 1 a 4,999 ms, sin repetir el último punto), `linearize` los deja en pasos iguales y `define` crea la función `arm(k)`:

```spice
Push-pull en clase B: distorsion de cruce
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
Vin ent 0 sin(0 2 1k)
Q1 vcc ent sal Q2N3904
Q2 vee ent sal Q2N3906
RL sal 0 100
.control
tran 1u 4.999m 1m 1u
linearize v(sal)
let w = 2*pi*1k*time
define arm(k) 2*sqrt(mean(v(sal)*sin(k*w))^2 + mean(v(sal)*cos(k*w))^2)
let h1 = arm(1)
let thd = 100*sqrt(arm(2)^2 + arm(3)^2 + arm(4)^2 + arm(5)^2 + arm(6)^2 + arm(7)^2)/h1
print h1  $ => 1,113 V
print thd  $ => 22,0 ±2 %
.endc
.end
```

Con 2 V de pico a la entrada, la fundamental de salida es de 1,11 V y la THD, del 22 % (la orden `fourier` da lo mismo), casi toda de armónicos impares, porque la deformación es simétrica. Un 1 % ya se oye en un tono puro; un 22 % suena roto. Y la distorsión de cruce **empeora al bajar el volumen**: la zona muerta mide siempre ±0,6 V, así que cuanto más pequeña es la señal, más parte de ella cae dentro.

## Clase AB: polarizar con dos diodos

La cura es dejar los dos transistores **a punto de conducir**: con unos 1,3 V entre las bases, cada unión base-emisor está en su codo y una señal mínima hace que uno conduzca más. Una pequeña **corriente de reposo** I_q pasa de una pila a la otra por los dos transistores. Es la **clase AB**: cerca del cero conducen los dos, como en clase A; con señal grande, solo uno, como en clase B.

Los 1,3 V salen de **dos diodos** alimentados por dos resistencias: cada diodo copia aproximadamente la V_BE de su transistor, porque son uniones PN de silicio con corrientes parecidas (capítulo 2). Las resistencias de emisor son para la estabilidad térmica, que verás enseguida:

![Esquema eléctrico del push-pull en clase AB. A la izquierda, una cadena vertical de +9 V a −9 V: R1 de 4,7 kΩ, el nudo b1, el diodo D1 (ánodo en b1), el nudo m, la resistencia Rx, el nudo de la entrada ent, el diodo D2 (ánodo en ent), el nudo b2 y R2 de 4,7 kΩ. b1 va a la base del NPN Q1 (2N3904), con el colector a +9 V, y b2 a la base del PNP Q2 (2N3906), con el colector a −9 V. Del emisor de Q1 (e1) baja Re1 de 4,7 Ω hasta la salida sal, y de sal baja Re2 de 4,7 Ω hasta el emisor de Q2 (e2). La carga RL de 100 Ω va de sal a 0 V.](figures/13-class-ab-push-pull.svg "Clase AB: dos diodos separan las bases y Re1 y Re2 estabilizan la corriente de reposo")

Por los diodos pasan unos (9 − 0,65)/4.700 ≈ 1,8 mA. La simulación empieza con Rx = 0 (un cable) y luego le da 68 Ω:

```spice
Push-pull en clase AB con dos diodos
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
Vin ent 0 sin(0 2 1k)
R1 vcc b1 4.7k
D1 b1 m D1N4148
Rx m ent 1m
D2 ent b2 D1N4148
R2 b2 vee 4.7k
Q1 vcc b1 e1 Q2N3904
Q2 vee b2 e2 Q2N3906
Re1 e1 sal 4.7
Re2 sal e2 4.7
RL sal 0 100
.control
op
print @q1[ic]  $ => 0,636 mA
tran 1u 4.999m 1m 1u
linearize v(sal)
let w = 2*pi*1k*time
define arm(k) 2*sqrt(mean(v(sal)*sin(k*w))^2 + mean(v(sal)*cos(k*w))^2)
let thd = 100*sqrt(arm(2)^2 + arm(3)^2 + arm(4)^2 + arm(5)^2 + arm(6)^2 + arm(7)^2)/arm(1)
print arm(1)  $ => 1,795 V
print thd  $ => 0,97 ±3 %
alter Rx 68
op
print @q1[ic]  $ => 3,73 mA
tran 1u 4.999m 1m 1u
linearize v(sal)
let w = 2*pi*1k*time
let thd = 100*sqrt(arm(2)^2 + arm(3)^2 + arm(4)^2 + arm(5)^2 + arm(6)^2 + arm(7)^2)/arm(1)
print thd  $ => 0,41 ±3 %
.endc
.end
```

Con 0,64 mA de reposo, la fundamental sube a 1,80 V y la THD baja del 22 % a menos del 1 %. No llega a cero porque cada transistor tiene una resistencia dinámica de emisor r_e = V_T/I_C (capítulo 9), unos 40 Ω con 0,64 mA, no despreciable frente a 100 Ω: la ganancia del seguidor, R_L/(R_L + r_e + R_e), cambia a lo largo del ciclo. Con Rx = 68 Ω, unos 120 mV más entre bases multiplican la corriente de reposo por seis (es exponencial con V_BE) y la THD baja al 0,4 %. Esa sensibilidad es la razón de que los amplificadores serios cambien los diodos por un **multiplicador de V_BE**, un transistor con un divisor entre colector y base cuya tensión, V_BE·(1 + R_a/R_b), se ajusta con un potenciómetro. En el capítulo 14 usarás algo más sencillo: un *trimmer* en serie con los diodos.

## Rendimiento y potencia disipada

En clase B cada transistor conduce medio ciclo y solo con señal. Con una salida senoidal de amplitud V_p sobre R_L y alimentación ±V_CC, cada pila entrega una corriente media de V_p/(π·R_L) y la carga recibe V_p²/(2R_L). El resto se queda en los transistores; en cada uno:

```text
P_trans = V_CC·V_p/(π·R_L) − V_p²/(4·R_L)
```

Esa potencia **no es máxima con la máxima señal**. Derivando respecto a V_p sale V_p = 2V_CC/π, el 64 % de la alimentación, y ahí cada transistor disipa V_CC²/(π²·R_L). A plena señal, el rendimiento llega a π/4 ≈ 78,5 %:

```python
import math

def p_transistor(vp, vcc, rl):
    return vcc * vp / (math.pi * rl) - vp**2 / (4 * rl)

vcc = 9
print(round(p_transistor(9, vcc, 100) * 1000, 1))  # => 55.3
print(round(2 * vcc / math.pi, 2))  # => 5.73
print(round(vcc**2 / (math.pi**2 * 100) * 1000, 1))  # => 82.1
print(round(vcc**2 / (math.pi**2 * 8) * 1000))  # => 1026
print(round(2 * vcc / math.pi / 8 * 1000))  # => 716
```

Con 100 Ω, el peor caso son 82 mW por transistor (a plena señal, solo 55 mW). La hoja de datos del 2N3904 (onsemi, *2N3903/D*, tabla de máximos) admite 625 mW a 25 °C, con 200 °C/W de resistencia térmica unión-ambiente: 82 mW suben la unión unos 16 °C. Con un altavoz de 8 Ω, el peor caso pasa a 1,03 W por transistor y el pico de corriente a 716 mA, cuando el 2N3904 y el 2N3906 admiten 200 mA de colector (misma tabla en sus hojas, *2N3903/D* y *2N3906/D*). Para un altavoz hacen falta transistores de potencia con disipador (libro previsto *Electrónica de potencia*). La regla: **dimensiona la disipación para V_p = 2V_CC/π**.

## Deriva térmica y resistencias de emisor

La V_BE baja unos 2 mV por grado a corriente constante (capítulo 5). En una etapa AB, la tensión entre bases la fijan los diodos; si los transistores se calientan y los diodos no, la misma tensión da más corriente, que calienta más, que baja más la V_BE… Es la **deriva térmica**, que en una etapa de potencia mal diseñada termina en **embalamiento térmico**. La simulación sube 30 °C solo los transistores (`alter @q1[dtemp]`), sin resistencias de emisor y con 22 Ω:

```spice
Corriente de reposo y temperatura de los transistores
.include modelos.lib
Vcc vcc 0 9
Vee vee 0 -9
R1 vcc b1 4.7k
D1 b1 0 D1N4148
D2 0 b2 D1N4148
R2 b2 vee 4.7k
Q1 vcc b1 e1 Q2N3904
Q2 vee b2 e2 Q2N3906
Re1 e1 sal 1m
Re2 sal e2 1m
RL sal 0 100
.control
op
print @q1[ic]  $ => 0,713 mA
alter @q1[dtemp] = 30
alter @q2[dtemp] = 30
op
print @q1[ic]  $ => 4,47 mA
alter Re1 22
alter Re2 22
op
print @q1[ic]  $ => 1,50 mA
.endc
.end
```

Sin resistencias de emisor, 30 °C multiplican la corriente de reposo por 6,3; con 22 Ω (que en frío dan 0,48 mA), por 3,1. Las resistencias de emisor son **realimentación local** (la semilla del capítulo 15): si la corriente sube, la caída en R_e se resta de la tensión disponible para las uniones. Funcionan cuando esa caída es comparable a la variación de V_BE que absorben: con decenas de miliamperios de reposo bastan 0,22–0,47 Ω; con menos de un miliamperio, ni 22 Ω bastan del todo. La otra defensa es física: diodos **pegados** a los transistores, para que se calienten a la vez.

## Protección y clase D

Con la salida en cortocircuito, un seguidor da toda la corriente que su base permite. Los integrados (y los operacionales, capítulo 17) la **limitan** con una resistencia pequeña en el emisor y un transistor extra que roba la corriente de base cuando la caída llega a unos 0,6 V. Y las clases A, B y AB son **lineales**: el transistor disipa la diferencia entre alimentación y salida. En **clase D** los transistores conmutan (capítulo 26 de *Circuitos*) con una PWM que sigue a la señal (capítulo 14 de *Electrónica digital*) y un filtro LC recupera la media; el rendimiento pasa del 90 %. Es lo que lleva un altavoz Bluetooth, y es materia del libro previsto *Electrónica de potencia*.

## En la mesa

Vas a montar el push-pull en clase B, convertirlo en AB y mirar el cruce en el osciloscopio.

Material: dos pilas de 9 V en serie (+9 V, masa en la unión y −9 V), un 2N3904, un 2N3906, dos 1N4148, dos resistencias de 4,7 kΩ, dos de 4,7 Ω, una de 100 Ω de ¼ W, el generador y el osciloscopio. Mira en la hoja de tu fabricante el orden de las patillas, que cambia.

1. **Clase B**: las dos bases juntas al generador, senoidal de 1 kHz y 2 V de pico sin continua. Canal 1 en la entrada, canal 2 en la salida: verás la muesca en cada cruce. En modo XY, la transferencia es una recta con un escalón horizontal de unos ±0,6 V en el centro.
2. **Clase AB**: añade los diodos y las resistencias de 4,7 kΩ como en el esquema, con Rx = 0. La muesca desaparece.
3. **Corriente de reposo**: sin señal, mide la tensión en una de las resistencias de 4,7 Ω o pon el multímetro en serie con el colector del 2N3904.

Valores simulados con los modelos del libro, no medidos:

| Medida | Clase B | Clase AB |
|---|---|---|
| Pico de la salida con 2 V de entrada | unos 1,3 V | unos 1,8 V |
| Zona muerta en el modo XY | unos ±0,6 V | no se aprecia |
| Corriente de reposo | prácticamente cero | 0,64 mA en simulación (0,3–1,4 mA) |
| Tensión entre las bases en reposo | 0 V | unos 1,3 V |

La corriente de reposo es la que más se apartará: depende de la diferencia entre dos diodos y dos uniones base-emisor, con decenas de milivoltios de dispersión, y es exponencial (las dos uniones en serie se reparten la diferencia):

```python
import math

vt, iq = 0.02585, 0.636e-3
for dv in (-0.040, 0.040):
    print(f"{dv * 1000:+.0f} mV: {iq * math.exp(dv / (2 * vt)) * 1000:.2f} mA")
```

```text
-40 mV: 0.29 mA
+40 mV: 1.38 mA
```

Si mides decenas de miliamperios, revisa la orientación de los diodos. Toca los transistores con el dedo mientras mides: verás la deriva térmica en directo.

## Avería

Un compañero ha montado la clase AB y sigue viendo la muesca en los cruces. Sube la amplitud del generador y la muesca sigue ahí, del mismo ancho. En reposo mide: entre las dos bases, 0,00 V; colector del 2N3904, menos de 1 µA; entre las patillas de cada diodo, 0,00 V. Los diodos están con la banda hacia abajo, como en el esquema.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Una muesca de ancho constante, que no cambia con la amplitud, es la firma de la clase B: la zona muerta de ±0,6 V es fija. Con 0 V entre bases nada polariza las uniones y la corriente de reposo es nula. Cada diodo, bien orientado y con 1,8 mA, debería tener unos 0,65 V; tiene 0 V: está **cortocircuitado**. Que lo estén los dos a la vez apunta al montaje: en una placa de prototipos, un componente con las dos patillas en la misma tira de cinco agujeros queda en cortocircuito, y a los diodos, cortos, les pasa mucho.

Comprobación: sin alimentación, el multímetro en modo diodo marca 0 V en las dos polaridades; fuera de la placa, el diodo marca unos 0,6 V en directa. Colocados entre tiras distintas, la tensión entre bases sube a unos 1,3 V.
</details>

## Resumen

- Un emisor común tiene una resistencia de salida de unos R_C: con carga baja, la ganancia se hunde. Hace falta un seguidor que dé corriente.
- **Clase A**: conduce todo el ciclo; lineal, pero con un rendimiento máximo del 25 % (50 % con transformador), y la corriente de reposo limita la excursión.
- **Clase B**: push-pull complementario sin consumo en reposo y rendimiento máximo π/4 ≈ 78,5 %, pero con **distorsión de cruce**, peor cuanto menor es la señal.
- **Clase AB**: dos diodos (o un multiplicador de V_BE) dejan los transistores a punto de conducir; más corriente de reposo, menos distorsión.
- En clase B cada transistor disipa como mucho V_CC²/(π²R_L), con V_p = 2V_CC/π.
- La V_BE baja unos 2 mV/°C y la corriente de reposo sube al calentarse; las resistencias de emisor y el contacto térmico la frenan.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un amigo dice que la distorsión de cruce no importa porque «a volumen alto apenas se nota». ¿Tiene razón?</summary>

A medias. La zona muerta es fija, unos ±0,6 V: con 5 V de pico es una fracción pequeña del ciclo, con 2 V la THD ya es del 22 % y con 0,5 V la señal entera cae dentro y no sale casi nada. La música pasa la mayor parte del tiempo muy por debajo de su pico, y la muesca genera armónicos impares altos, los que peor suenan. Ningún amplificador de audio es clase B pura.
</details>

<details class="ej" markdown="1">
<summary>2. Con ±5 V y unos auriculares de 32 Ω en clase B, ¿cuánto disipa como mucho cada transistor? ¿Sirven el 2N3904 y el 2N3906?</summary>

```python
import math

vcc, rl = 5, 32
p = vcc**2 / (math.pi**2 * rl)
print(round(2 * vcc / math.pi, 2))  # => 3.18
print(round(p * 1000, 1))  # => 79.2
print(round(25 + p * 200))  # => 41
```

79 mW por transistor con 3,18 V de pico: la unión, a unos 41 °C. El pico de corriente a plena señal (156 mA) queda por debajo de los 200 mA de la hoja. Sirven, pero la hoja solo garantiza β ≥ 30 a 100 mA: la etapa anterior tendría que dar unos 5 mA de base en los picos. Algo así limita la amplitud en el capítulo 14.
</details>

<details class="ej" markdown="1">
<summary>3. Una etapa AB tiene 0,6 mA de reposo, pero tras tocar los transistores con los dedos sube a 1 mA y tarda en volver. Un compañero propone quitar las resistencias de emisor «porque solo restan amplitud». ¿Qué le dices?</summary>

Que el experimento demuestra lo contrario. Los dedos calientan los transistores unos grados y su V_BE baja unos 2 mV/°C, mientras la tensión entre bases, fijada por diodos fríos, no cambia: más corriente. Tarda en volver porque la cápsula tiene que enfriarse. Las resistencias de emisor frenan esa subida (la simulación: ×6,3 sin ellas, ×3,1 con 22 Ω, para 30 °C). Quitarlas lo empeoraría. Lo sensato es poner los diodos en contacto con los transistores y elegir las resistencias de emisor tan pequeñas como permita la estabilidad.
</details>
