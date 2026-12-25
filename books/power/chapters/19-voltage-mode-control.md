# Control en modo tensión

Con la planta del capítulo 18 en la mano, toca cerrar el lazo: medir la salida, compararla con una referencia y mover el ciclo de trabajo para corregir la diferencia. Es lo que hacía el operacional del capítulo 15 de *Electrónica analógica* con un amplificador, pero aquí lo que se realimenta tiene un doble polo con un pico de resonancia y casi 180° de retraso a pocos kilohercios. Un integrador sin más, el controlador más obvio, oscila.

Este capítulo diseña el lazo clásico de una fuente conmutada, el **control en modo tensión**: un amplificador de error con una red de compensación, un modulador PWM y el buck de referencia. Verás por qué el **compensador tipo II** no basta con un condensador de baja ESR, cómo se colocan los dos ceros y los dos polos del **tipo III**, cómo se comprueba el margen de fase en ngspice y qué hace el lazo ante un **escalón de carga** y en el arranque, con el modelo promediado y con la simulación conmutada. Los conceptos de ganancia de lazo, margen de fase y margen de ganancia son los del capítulo 18 de *Electrónica analógica*; aquí no se repiten.

## El lazo, bloque a bloque

![Diagrama de bloques del control en modo tensión. La referencia Vref de 2,5 V entra en la entrada positiva del amplificador de error. Su salida, la tensión de control vc, pasa por la red de compensación Gc(s) y llega al modulador PWM, que la compara con una rampa de 0 a 1 V a 100 kHz y da el ciclo de trabajo d = vc/Vm, con Vm = 1 V. El ciclo de trabajo mueve el buck, cuya función de transferencia es Gvd(s), con su doble polo a 1,6 kHz y su cero de la ESR a 31,8 kHz. La salida Vout, de 5 V, vuelve por el divisor de 10 kΩ y 10 kΩ, H = 0,5, a la entrada negativa del amplificador de error. La carga es una perturbación que entra en la salida a través de la impedancia de salida Zout.](figures/19-voltage-mode-loop.svg "El control en modo tensión: amplificador de error con compensación, modulador PWM, planta y divisor")

Cuatro piezas, cada una con su ganancia:

- El **divisor** de 10 kΩ y 10 kΩ lleva los 5 V de salida a 2,5 V, la tensión de la referencia. En continua, H = 0,5.
- El **amplificador de error** compara la salida dividida con Vref y amplifica la diferencia, con una ganancia que depende de la frecuencia: eso es la **red de compensación**, Gc(s). Su salida es la tensión de control vc.
- El **modulador PWM** es el del capítulo 18: un comparador que enciende el MOSFET mientras vc supera una rampa de 0 a 1 V. El ciclo de trabajo es d = vc/Vm, con Vm = 1 V la altura de la rampa: una ganancia de 1/Vm.
- La **planta**, Gvd(s), del capítulo 18.

La ganancia de lazo es el producto de todo: T(s) = Gc(s) · (1/Vm) · Gvd(s), con un detalle. Con el compensador montado en el amplificador de error como un inversor (la red entre la salida y la entrada inversora), la resistencia de abajo del divisor no aparece en alterna: la entrada inversora es una masa virtual y la resistencia de 10 kΩ a masa no ve tensión alterna. El divisor fija el punto de trabajo; la ganancia en alterna la fijan la resistencia de arriba, R1, y la red de realimentación. Así que, para el diseño, H no está en T: está dentro de Gc, que «ve» Vout directamente a través de R1.

## Qué tiene que hacer el compensador

Tres objetivos, por orden de importancia:

1. **Ganancia infinita en continua**: un integrador, para que el error en régimen permanente sea cero. Con ganancia finita K, la salida se queda a 1/(1 + K) de la referencia; con un integrador, la única forma de que la salida del integrador esté quieta es que su entrada, el error, valga cero.
2. **Cruzar 0 dB tan arriba como se pueda**, pero no más allá de fsw/10 (10 kHz): más ancho de banda es una corrección más rápida y una impedancia de salida más baja en lazo cerrado; por encima de fsw/10, el modelo promediado ya no es de fiar (capítulo 18) y el rizado de conmutación entra en el lazo.
3. **Margen de fase de 45° como mínimo y 60° como objetivo** en el cruce, con todas las cargas y con la ESR en todo su rango (capítulo 18 de *Electrónica analógica*).

El problema se ve en la fase de la planta a 10 kHz. Con el modelo con pérdidas del capítulo 18 (12,28 V de ganancia efectiva y 0,12 Ω en serie):

```python
import cmath
import math

L, C, R, ESR = 100e-6, 100e-6, 5.0, 0.05
RS, VIN_EF, VM = 0.12, 12.28, 1.0      # modelo con pérdidas (capítulo 18) y rampa de 1 V

def planta(f, r=R, esr=ESR):
    """Del control vc a la salida: Gvd/Vm."""
    s = 2j * math.pi * f
    zo = 1 / (1 / r + 1 / (esr + 1 / (s * C)))
    return VIN_EF * zo / (RS + s * L + zo) / VM

p = planta(10e3)
print(round(20 * math.log10(abs(p)), 1), round(math.degrees(cmath.phase(p)), 1))  # => -9.6 -159.1
```

A 10 kHz, la planta atenúa 9,6 dB y retrasa 159,1°. Un integrador añade −90°: la fase de T sería −249,1°, mucho más allá de −180°. Para que el margen sea de 60°, la fase de T en el cruce tiene que valer −120°, así que el compensador, que de partida (integrador) aporta −90°, necesita **adelantar** la fase: −120 − (−159,1) = 39,1° de fase neta, es decir, 129,1° por encima de los −90° del integrador. Un cero adelanta como mucho 90°: hacen falta **dos**.

## El tipo II y por qué no llega

El compensador **tipo II** es un integrador con un cero y un polo: R2 y C1 en serie en la realimentación (el cero, en 1/(2πR2C1)) y C2 en paralelo con ellos (el polo, en 1/(2πR2C2), que corta la ganancia a alta frecuencia para no amplificar el rizado). Su fase va de −90° a baja frecuencia a casi 0° entre el cero y el polo: adelanta como mucho 90°, menos de los 129,1° que pide el buck.

Con el cero en el doble polo (1,6 kHz) y el polo en 50 kHz, con R1 = 10 kΩ, R2 = 4,7 kΩ, C1 = 22 nF y C2 = 680 pF, la ganancia de lazo cruza hacia 4,2 kHz con un margen de **−8°**: oscila. Bajar la ganancia no lo arregla: el cruce baja hacia la resonancia, donde la fase de la planta se desploma, y a la izquierda de ella el pico de 10 dB vuelve a subir la ganancia por encima de 0 dB justo donde la fase pasa por −180°.

El tipo II **sí** basta en dos casos que conviene reconocer:

- Con un condensador de **ESR alta**, cuyo cero caiga por debajo del cruce (el electrolítico de 0,5 Ω de la avería del capítulo 18, con el cero a 3,2 kHz): la propia planta devuelve 90° de fase y el compensador solo tiene que aportar el resto. Así se compensaban las fuentes con electrolíticos baratos, y por eso tantas hojas de datos de reguladores piden «un condensador con ESR entre tal y cual»: el lazo interno cuenta con ese cero.
- Con **control en modo corriente** (capítulo 20), donde el doble polo desaparece de la planta.

## El tipo III: dos ceros y dos polos

El **tipo III** añade una segunda rama en la entrada: R3 y C3 en serie, en paralelo con R1. A baja frecuencia, C3 no conduce y la entrada es R1; por encima de 1/(2π(R1 + R3)C3), C3 conduce y la ganancia sube (un segundo cero); por encima de 1/(2πR3C3), queda R3, más pequeña que R1, y la ganancia se estabiliza (un segundo polo):

![Esquema del compensador tipo III. Vout llega por R1, de 10 kΩ, a la entrada inversora del amplificador de error, que es el nodo fb; en paralelo con R1, la rama R3 de 470 Ω en serie con C3 de 10 nF. De fb a masa, Rb de 10 kΩ, la otra mitad del divisor. La entrada no inversora va a Vref, 2,5 V. Entre fb y la salida vc, dos ramas en paralelo: R2 de 4,7 kΩ en serie con C1 de 22 nF, y C2 de 680 pF.](figures/19-type3-compensator.svg "Compensador tipo III: R3 y C3 añaden a la entrada el segundo cero y el segundo polo")

| Singularidad | Fórmula | Dónde se pone |
|---|---|---|
| Polo en el origen | integrador (C1, C2) | siempre |
| Cero 1 | 1/(2π·R2·C1) | en f0, el doble polo |
| Cero 2 | 1/(2π·(R1 + R3)·C3) | en f0 |
| Polo 1 | 1/(2π·R3·C3) | en el cero de la ESR |
| Polo 2 | 1/(2π·R2·C2) | en fsw/2 |

La receta es cancelar: los dos ceros devuelven los 180° que quita el doble polo, el primer polo anula el cero de la ESR (que, si no, seguiría subiendo la ganancia hasta la frecuencia de conmutación) y el segundo hace caer la ganancia por encima de fsw/2, donde solo hay rizado. Lo que queda entre medias es un integrador con fase de sobra.

El diseño, con R1 = 10 kΩ elegida (es la mitad de arriba del divisor). C3 sale de que los dos extremos de la rama R3-C3 den el segundo cero y el primer polo; R2 se elige al final para que |T| = 1 en el cruce, sabiendo que, con C1 y C2 escaladas como 1/R2, toda la realimentación es proporcional a R2:

```python
def tipo3(f, r1, r2, r3, c1, c2, c3):
    """Ganancia del compensador (sin el signo del inversor): Zf/Zin."""
    s = 2j * math.pi * f
    zin = 1 / (1 / r1 + 1 / (r3 + 1 / (s * c3)))
    zf = 1 / (1 / (r2 + 1 / (s * c1)) + s * c2)
    return zf / zin

fc, f0, fesr, fp2, r1 = 10e3, 1592, 31831, 50e3, 10e3
c3 = (1 / f0 - 1 / fesr) / (2 * math.pi * r1)     # (R1 + R3)·C3 y R3·C3
r3 = 1 / (2 * math.pi * fesr * c3)
unidad = abs(tipo3(fc, r1, 1, r3, 1 / (2 * math.pi * f0), 1 / (2 * math.pi * fp2), c3))
r2 = 1 / (unidad * abs(planta(fc)))               # |T(fc)| = 1
c1 = 1 / (2 * math.pi * f0 * r2)
c2 = 1 / (2 * math.pi * fp2 * r2)
print(round(c3 * 1e9, 2), round(r3), round(r2), round(c1 * 1e9, 1), round(c2 * 1e12))  # => 9.5 526 5172 19.3 615
```

Valores de la serie E12 más cercanos: C3 = 10 nF, R3 = 470 Ω, R2 = 4,7 kΩ, C1 = 22 nF y C2 = 680 pF. El cero de R2-C1 queda en 1,54 kHz, el de C3 en 1,52 kHz, los polos en 33,9 y 49,8 kHz. ¿Cuánto margen dan los valores redondeados? El cruce se busca por bisección entre 3 y 50 kHz, donde |T| baja sin rebotes:

```python
def lazo(f, r=R, esr=ESR):
    return tipo3(f, 10e3, 4.7e3, 470, 22e-9, 680e-12, 10e-9) * planta(f, r, esr)

def cruce(r=R, esr=ESR):
    lo, hi = 3e3, 50e3
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if abs(lazo(mid, r, esr)) > 1 else (lo, mid)
    return lo, 180 + math.degrees(cmath.phase(lazo(lo, r, esr)))

print([(round(f), round(mf, 1)) for f, mf in (cruce(), cruce(20.0))])  # => [(9604, 65.8), (9676, 64.4)]
```

9,6 kHz y 65,8° con 1 A; con 0,25 A (20 Ω), 64,4°. El signo del inversor no entra en la cuenta: es el que convierte la realimentación en negativa, y el margen se mide respecto a −180° de lo demás.

!!! nota "Otras recetas"
    Hay más métodos para colocar los ceros y los polos. El **factor K** de Venable reparte los dos ceros y los dos polos simétricamente alrededor del cruce (los ceros en fc/√K y los polos en fc·√K) y elige K por la fase que hace falta; da compensadores menos dependientes de dónde esté exactamente el doble polo. Las herramientas de los fabricantes (TI, Analog Devices) hacen estas cuentas con su modulador y su amplificador de error. Todas parten de lo mismo: la planta, la fase que falta y el cruce deseado.

## Comprobarlo en ngspice

El amplificador de error es un subcircuito propio del capítulo, sencillo: 80 dB de ganancia, 1 MHz de producto ganancia-ancho de banda (el del MCP6002, capítulo 17 de *Electrónica analógica*) y la salida limitada entre 0,02 y 4,98 V, como uno *rail-to-rail* alimentado a 5 V. El modulador limita el ciclo de trabajo a 0,9, como un controlador de verdad. La primera netlist escribe los modelos del libro, que usan las simulaciones conmutadas:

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
* archivo: lazo.lib
* Amplificador de error: 80 dB, GBW de 1 MHz, salida de 0,02 a 4,98 V.
.subckt AE inp inn out
G1 0 n1 inp inn 1m
R1 n1 0 10meg
C1 n1 0 159p
Bo out 0 V=max(0.02, min(4.98, v(n1)))
.ends AE
* Compensador tipo III entre la salida (sal), la entrada inversora (fb) y vc.
.subckt TIPO3 sal fb vc
R1 sal fb 10k
Rb fb 0 10k
R3 sal n3 470
C3 n3 fb 10n
R2 fb n2 4.7k
C1 n2 vc 22n
C2 fb vc 680p
.ends TIPO3
```

Para medir la ganancia de lazo hay que abrirlo sin cambiar el punto de trabajo. El capítulo 18 de *Electrónica analógica* lo hacía con una bobina y un condensador enormes; aquí basta algo más sencillo, una **fuente de tensión en serie** entre la salida del buck y el divisor, `Vinj top out ac 1`. La señal que da la vuelta al lazo entra por `top` y vuelve por `out`, y T = −v(out)/v(top). Es el método de Middlebrook en su versión de solo tensión, que es exacto cuando la impedancia de un lado del punto de inyección es mucho menor que la del otro: aquí, la salida del buck (unos 50 mΩ) frente a los 10 kΩ del divisor. Con el modelo promediado con pérdidas del capítulo 18 y dos cargas:

```spice
Ganancia de lazo del buck en modo tension con compensador tipo III
.include lazo.lib
Vin in 0 12
Vref ref 0 2.5
XA ref fb vc AE
Bd d 0 V=min(max(v(vc), 0), 0.9)
Bsw sw 0 V=v(d)*(v(in)-0.093*i(Vs)) - (1-v(d))*(0.317+0.053*i(Vs))
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 5
Vinj top out dc 0 ac 1
XC top fb vc TIPO3
.control
op
print v(out)  $ => 5,000 V
print v(vc)  $ => 441 mV
foreach r 5 20
  alter Rload resistance=$r
  ac dec 200 10 1meg
  let t = -v(out)/v(top)
  let tdb = vdb(t)
  let fase = 180/pi*cph(t)
  meas ac fc when tdb=0
  meas ac pfc find fase when tdb=0
  let const.fc$r = fc
  let const.mf$r = 180 + pfc
end
print const.fc5  $ => 9,75 kHz
print const.mf5  $ => 64,0
print const.fc20  $ => 9,83 kHz
print const.mf20  $ => 62,7
.endc
.end
```

La salida, 5,000 V exactos (el integrador ha anulado el error) con vc = 0,441 V, el ciclo de trabajo que pide el modelo con pérdidas. El cruce, a 9,75 kHz con 64° de margen con 1 A, y 62,7° con 0,25 A. Respecto a Python, un par de grados menos: es el polo del amplificador de error real, que a 1 MHz de GBW ya se nota a 10 kHz con una ganancia de 10 en la rama de alta frecuencia. Con un amplificador de 10 MHz, la simulación coincide con Python al décimo de grado.

## El escalón de carga

El margen de fase es una promesa; lo que el usuario de la fuente ve es qué pasa cuando la carga cambia de golpe. Un microcontrolador que despierta, un motor que arranca o una radio que transmite piden corriente en microsegundos, y la salida cae hasta que el lazo reacciona. La caída la da la impedancia de salida del capítulo 18 **dividida por 1 + T**: cuanto más alto el cruce, antes empieza el lazo a mandar.

Una estimación de bolsillo: hasta que el lazo reacciona, la corriente extra sale del condensador de salida, y el lazo tarda del orden de 1/(2π·fc) en responder. La caída es entonces del orden de ΔI/(2π·fc·C):

```python
print(round(0.5 / (2 * math.pi * 9.75e3 * 100e-6) * 1000))  # => 82
```

Unos 80 mV para un escalón de 0,5 A. En el modelo promediado, con la carga pasando de 10 a 5 Ω a los 3 ms (una segunda resistencia de 10 Ω que conecta el interruptor `SWIDEAL`) y la referencia subiendo en 1 ms desde cero:

```spice
Escalon de carga de 0,5 a 1 A, modelo promediado en lazo cerrado
.include potencia.lib
.include lazo.lib
Vin in 0 12
Vref ref 0 PWL(0 0 1m 2.5)
XA ref fb vc AE
Bd d 0 V=min(max(v(vc), 0), 0.9)
Bsw sw 0 V=v(d)*(v(in)-0.093*i(Vs)) - (1-v(d))*(0.317+0.053*i(Vs))
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 10
Rload2 out k 10
Sk k 0 ctl 0 SWIDEAL
Vctl ctl 0 PULSE(0 5 3m 1u 1u 10m 20m)
XC out fb vc TIPO3
.control
tran 0.2u 5m 0 0.2u
meas tran v0 avg v(out) from=2.8m to=3m
meas tran vmin min v(out) from=3m to=4m
meas tran vfin avg v(out) from=4.8m to=5m
meas tran trec when v(out)=4.95 rise=1 from=3m
let caida = (v0 - vmin)*1000
let recupera = (trec - 3m)*1e6
print caida  $ => 65 ±3 %
print recupera  $ => 44 ±5 %
print vfin  $ => 5,000 V
.endc
.end
```

Una caída de 65 mV, de vuelta por encima de 4,95 V (el 1 %) en 44 µs y, al final, otra vez 5,000 V: el integrador ha recuperado incluso los 60 mV que en lazo abierto se quedarían en las resistencias (0,5 A por 0,12 Ω, capítulo 18). Sin lazo, el mismo escalón haría oscilar la salida a 1,6 kHz con la impedancia de 2,7 Ω de la resonancia durante milisegundos.

## La simulación conmutada

El modelo promediado es la herramienta de diseño; la prueba es el circuito conmutado. Es la misma netlist con el MOSFET, el diodo y el modulador del capítulo 18 (la rampa, el comparador y el límite de 0,9). La puerta la mueve una fuente B en lugar del driver de lado alto del capítulo 8. Una diferencia importante: `uic`. Sin ella, ngspice calcula un punto de trabajo inicial con la rampa en cero y el MOSFET conduciendo, y la simulación empieza con la salida a 12 V; con `uic`, empieza todo descargado, como al enchufar:

```spice
Buck conmutado en lazo cerrado: arranque suave y escalon de carga
.include potencia.lib
.include lazo.lib
Vin in 0 12
Cin in 0 22u
Vref ref 0 PWL(0 0 1m 2.5)
XA ref fb vc AE
Vramp ramp 0 PULSE(0 1 0 9.98u 10n 10n 10u)
Bg g 0 V=6-6*tanh(2000*(min(v(vc),0.9)-v(ramp)))
M1 sw g in in MIRF9540N
D1 0 sw DSS34
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 10
Rload2 out k 10
Sk k 0 ctl 0 SWIDEAL
Vctl ctl 0 PULSE(0 5 3m 1u 1u 10m 20m)
XC out fb vc TIPO3
.control
tran 10n 5m 0 10n uic
meas tran pico max v(out) from=0 to=2.5m
meas tran ipico max i(Vs) from=0 to=2.5m
meas tran v0 avg v(out) from=2.8m to=3m
meas tran vmin min v(out) from=3m to=4m
meas tran trec when v(out)=4.95 rise=1 from=3m
let caida = (v0 - vmin)*1000
let recupera = (trec - 3m)*1e6
print pico  $ => 5,32 V ±1 %
print ipico  $ => 1,17 A ±3 %
print v0  $ => 5,000 V ±0,005
print caida  $ => 69 ±5 %
print recupera  $ => 35 ±10 %
.endc
.end
```

La caída sale algo mayor que en el promediado (69 mV frente a 65), porque en conmutado se suma la mitad del rizado; la recuperación, algo más rápida, 35 µs, porque el rizado cruza 4,95 V antes que la media. El arranque, con la referencia subiendo en 1 ms, llega a 5,32 V: un 6 % de sobreoscilación, con un pico de corriente de 1,17 A.

## El arranque, y por qué es suave

Al conectar, el condensador de salida está descargado y el error es enorme: 2,5 V en la entrada del amplificador de error. El integrador satura vc en su máximo, el modulador da el ciclo de trabajo máximo, y la corriente de la bobina sube sin freno mientras la salida no llega a 5 V. Cuando llega, el integrador está «cargado» de todo el error acumulado y tarda en descargarse: la salida se pasa. Es la **saturación del integrador** (*windup*), y en un convertidor tiene dos consecuencias: un pico de corriente que puede saturar la bobina (capítulo 4) o disparar la protección, y una sobretensión a la salida. Con la referencia aplicada de golpe:

```spice
Arranque sin rampa: la referencia aparece de golpe
.include potencia.lib
.include lazo.lib
Vin in 0 12
Cin in 0 22u
Vref ref 0 PWL(0 0 1u 2.5)
XA ref fb vc AE
Vramp ramp 0 PULSE(0 1 0 9.98u 10n 10n 10u)
Bg g 0 V=6-6*tanh(2000*(min(v(vc),0.9)-v(ramp)))
M1 sw g in in MIRF9540N
D1 0 sw DSS34
Vs sw s1 0
L1 s1 x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 10
XC out fb vc TIPO3
.control
tran 10n 2m 0 10n uic
meas tran pico max v(out)
meas tran ipico max i(Vs)
print pico  $ => 7,85 V ±2 %
print ipico  $ => 7,94 A ±3 %
.endc
.end
```

7,9 V en una salida de 5 V y 7,9 A de pico en una bobina pensada para 1 A con su margen (capítulo 14): la bobina se saturaría y el MOSFET lo sufriría. La cura es el **arranque suave** (*soft start*): la referencia no aparece de golpe, sube en una rampa (aquí, 1 ms), y el lazo la sigue sin saturarse. Los controladores integrados lo hacen cargando un condensador con una corriente constante; el del capítulo 21 lo hace con una variable que crece en cada muestra. La corriente de arranque es entonces la de la carga más la que carga el condensador de salida, C·dV/dt = 100 µF · 5 V/1 ms = 0,5 A: los 1,17 A de antes.

## Lo que no se ve en el Bode

- **El rizado entra en el lazo.** El amplificador de error ve el rizado de 15 mV a 100 kHz; el segundo polo, en fsw/2, lo atenúa, pero no del todo. Si llegara a vc con una pendiente comparable a la de la rampa, el comparador conmutaría más de una vez por periodo. Por eso el polo de fsw/2 no es opcional.
- **La tensión de entrada cambia la ganancia.** Gvd es proporcional a Vin: con 9 V a la entrada, la ganancia de lazo baja un 27 % y el cruce pasa de 9,6 a 7,3 kHz; con 18 V, la ganancia sube un 47 % y el cruce se va a 13,6 kHz. Muchos controladores hacen la rampa proporcional a Vin (*feedforward*), y entonces Vin se cancela de la ganancia del lazo.
- **El ciclo de trabajo tiene límites.** Con vc limitado a 0,9, el lazo no puede corregir más allá: si la entrada baja de 5,6 V, la salida cae sin que el lazo pueda hacer nada, y el integrador se satura (y después se pasa al volver).

## En la mesa

Monta el lazo analógico sobre el buck del capítulo 14 (con el driver de lado alto del capítulo 8): un MCP6002 alimentado a 5 V como amplificador de error, con la red tipo III de la figura (resistencias del 1 %, condensadores cerámicos C0G o de película para C1, C2 y C3: un X7R pierde capacidad con la tensión, capítulo 4); un TL431 como referencia de 2,495 V (capítulo 4 de *Electrónica analógica*); y un LM393 como comparador, con la entrada positiva en vc, la negativa en la rampa y una resistencia de *pull-up* de 1 kΩ a 5 V en su salida, que va a la entrada del driver. La rampa la da el generador de funciones: diente de sierra de 100 kHz, de 0 a 1 V. El LM393 admite en sus entradas hasta Vcc − 2 V (3 V con 5 V) y responde en 1,3 µs con poca sobretensión de entrada y 0,3 µs con escalones grandes, según la hoja de datos de TI: ese retraso no está en la simulación y alarga un poco cada pulso, algo que el integrador corrige solo.

Fuente de 12 V con el límite en 1,5 A. Para el escalón de carga, una resistencia de 10 Ω y 10 W fija y otra de 10 Ω que conecta un IRLZ44N movido por el ATmega (un pin que cambia cada 5 ms, como en el capítulo 9). Las resistencias de carga **se calientan**: no las toques.

Con el osciloscopio en la salida, acoplamiento en alterna y 20 mV por división, disparando con el pin del ATmega:

- La salida, en continua, a 4,99 V (el TL431 da 2,495 V, no 2,5).
- Al conectar la segunda resistencia: una caída de unos 70 mV que se recupera en unos 40 µs, sin oscilaciones posteriores. Al desconectarla, lo simétrico hacia arriba.
- El arranque (con la sonda en continua): una subida de 1 ms aproximadamente si haces la rampa de la referencia con un RC en la entrada no inversora; sin él, mira el pico.

Si la respuesta al escalón muestra varios rizos que se apagan despacio, el margen es menor del calculado: revisa los valores de C1 y C3 (un 47 nF por un 4,7 nF cambia un cero una década).

## Avería

Montas el lazo y, sin carga variable, la salida oscila: unos 0,4 V de pico a pico alrededor de 5 V a unos 4 kHz, con el multímetro marcando 5,00 V tan tranquilo. Revisas el amplificador de error y la referencia y están bien.

<details class="ej" markdown="1">
<summary>¿Qué falta en la placa?</summary>

Una oscilación mantenida a unos 4 kHz, por encima del doble polo y muy por debajo del cruce de diseño, es la firma del tipo II: falta la rama R3-C3 (un condensador sin soldar, una pista abierta). Sin ella, la ganancia de lazo cruza hacia 4,2 kHz con −8° de margen, y el circuito oscila a esa frecuencia hasta que la amplitud la limitan las no linealidades (el ciclo de trabajo se satura en cada pico). El multímetro promedia y no lo ve. La simulación conmutada sin R3 ni C3 lo reproduce:

```spice
Buck con compensador tipo II: falta la rama R3-C3
.include potencia.lib
.include lazo.lib
.subckt TIPO2 sal fb vc
R1 sal fb 10k
Rb fb 0 10k
R2 fb n2 4.7k
C1 n2 vc 22n
C2 fb vc 680p
.ends TIPO2
Vin in 0 12
Cin in 0 22u
Vref ref 0 PWL(0 0 1m 2.5)
XA ref fb vc AE
Vramp ramp 0 PULSE(0 1 0 9.98u 10n 10n 10u)
Bg g 0 V=6-6*tanh(2000*(min(v(vc),0.9)-v(ramp)))
M1 sw g in in MIRF9540N
D1 0 sw DSS34
L1 sw x 100u
RL x out 50m
C1 out c 100u
Resr c 0 50m
Rload out 0 10
XC out fb vc TIPO2
.control
tran 10n 8m 0 10n uic
meas tran vpp pp v(out) from=6m to=8m
meas tran ta when v(out)=5 rise=1 from=6m
meas tran tb when v(out)=5 rise=5 from=6m
let fosc = 4/(tb - ta)
print vpp  $ => 0,385 V ±5 %
print fosc  $ => 4,0 kHz ±5 %
.endc
.end
```

0,39 V de pico a pico a 4,0 kHz, igual a los 6 ms que a los 16: no crece ni se apaga. Con la rama en su sitio, la salida es una continua limpia. Al reparar, comprueba con un escalón de carga que la respuesta es la esperada: un margen escaso no oscila, pero se ve en los rizos.
</details>

## Resumen

- El **control en modo tensión** cierra el lazo con un amplificador de error compensado, un modulador PWM de ganancia 1/Vm y el divisor de la salida. Con el compensador en el amplificador inversor, la resistencia de abajo del divisor no entra en la ganancia en alterna.
- El compensador necesita un **integrador** (error cero en continua), cruzar 0 dB hacia **fsw/10** como mucho y dejar **45° a 60° de margen** con todas las cargas.
- El buck retrasa unos 160° a 10 kHz: el **tipo II** (un cero) no llega cuando el cero de la ESR está por encima del cruce; con un condensador de baja ESR, el lazo oscila.
- El **tipo III** pone **dos ceros en el doble polo**, un polo en el **cero de la ESR** y otro en **fsw/2**. En el buck de referencia: R1 = 10 kΩ, R3 = 470 Ω, C3 = 10 nF, R2 = 4,7 kΩ, C1 = 22 nF, C2 = 680 pF, con el cruce a 9,75 kHz y 64° de margen.
- La ganancia de lazo se mide en ngspice con una **fuente en serie** en un punto de impedancias muy distintas (Middlebrook).
- Un escalón de carga cae del orden de **ΔI/(2π·fc·C)**: de 65 a 70 mV para 0,5 A, recuperados en unos 40 µs.
- Sin **arranque suave**, el integrador se satura: 7,9 V y 7,9 A de pico en el arranque. Con una rampa de 1 ms en la referencia, 5,3 V y 1,2 A.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Si cambias el condensador de salida por uno cerámico de 100 µF con 5 mΩ de ESR, ¿qué singularidades del compensador tienes que mover y adónde?</summary>

El cero de la ESR sube de 31,8 kHz a 1/(2π · 5 mΩ · 100 µF) ≈ 318 kHz, por encima de fsw: deja de existir a efectos del lazo. El polo 1 (R3·C3), que estaba puesto para cancelarlo, ya no cancela nada y quita fase en el cruce; se lleva también a fsw/2 o cerca, para que siga atenuando el rizado. Además, con menos resistencia en serie el Q del LC sube (la ESR aportaba 0,05 de los 0,3 del denominador, capítulo 18), y el salto de fase en la resonancia es más brusco: los dos ceros conviene ponerlos algo por debajo de f0. Y ojo con el cerámico real: con 5 V aplicados puede perder la mitad de la capacidad (capítulo 4), lo que sube f0 un 40 %.
</details>

<details class="ej" markdown="1">
<summary>2. Usa la función `cruce` para ver qué pasa con el margen si la tensión de entrada baja a 9 V. Pista: en `planta`, la ganancia es proporcional a la tensión de entrada.</summary>

Con 9 V, la ganancia de la planta es 9/12,28 ≈ 0,73 veces la de diseño (unos −2,7 dB) y la ganancia de lazo cruza antes. Basta con multiplicar `lazo` por ese factor y repetir la bisección: el cruce baja a 7,3 kHz y el margen apenas cambia (63,9° en lugar de 65,8°), porque la fase del tipo III con la planta es casi plana entre 5 y 15 kHz (es lo que se buscaba al poner los ceros en el doble polo). Lo que empeora es el escalón de carga: con el cruce más bajo, la estimación ΔI/(2π·fc·C) sube de 83 a 108 mV. Por eso muchos controladores usan *feedforward*: la rampa proporcional a Vin mantiene el cruce fijo.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para «acelerar» el lazo, subir R2 a 22 kΩ (y bajar C1 y C2 en proporción) y así cruzar a 45 kHz. ¿Qué le contestas?</summary>

Que el cruce se iría a unos 45 kHz, casi en fsw/2, donde el modelo promediado ya no vale (capítulo 18) y donde el modulador muestrea: el margen calculado con él no significa nada. Además, el polo de fsw/2 quedaría por debajo del cruce y no podría atenuar el rizado, que entraría en vc con una pendiente comparable a la de la rampa y haría conmutar varias veces por periodo. La regla de fsw/10 no es una costumbre: es el límite de validez del modelo y del modulador. Si hace falta más velocidad, sube fsw (con sus pérdidas de conmutación, capítulo 7), pasa a modo corriente (capítulo 20) o pon más capacidad de salida.
</details>
