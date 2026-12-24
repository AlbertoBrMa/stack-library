# Estabilidad y compensación

Montas un seguidor, le conectas un cable largo o un condensador a la salida y el osciloscopio enseña una senoide de cientos de kilohercios que nadie ha pedido. O no oscila, pero cada flanco llega con un rizo que tarda en apagarse. La realimentación negativa del capítulo 15 tenía letra pequeña: a alta frecuencia, los retrasos del circuito pueden darle la vuelta.

Este capítulo explica cuándo pasa y cómo se mide: la **ganancia de lazo**, los **márgenes de fase y de ganancia**, cómo abrir el lazo en una simulación, por qué el operacional trae un condensador que le quita ancho de banda a propósito y qué hacer con una carga capacitiva. La teoría completa (Laplace, Nyquist) es del libro previsto *Señales y control*; aquí basta el Bode del capítulo 23 de *Circuitos*.

## Por qué oscila un amplificador realimentado

En el capítulo 15, con ganancia en lazo abierto A y una fracción β de la salida devuelta a la entrada, la ganancia en lazo cerrado era A/(1 + Aβ). Al producto **T = Aβ** se le llama **ganancia de lazo**: lo que le pasa a una señal que da una vuelta completa al lazo, desde la entrada inversora hasta la salida y de vuelta. Mientras T sea grande y positivo, la ganancia es 1/β y todo va bien.

Pero A no es un número: es complejo y depende de la frecuencia. Cada polo del operacional (y de lo que cuelgue de su salida) retrasa la señal hasta 90°. Si a alguna frecuencia la fase de T llega a −180°, la señal que vuelve llega invertida respecto a lo que la realimentación esperaba: la resta se convierte en suma, la realimentación pasa a ser positiva. Si a esa frecuencia, además, |T| ≥ 1, cada vuelta refuerza la anterior: el denominador 1 + T se anula y el circuito oscila sin señal de entrada, arrancando con el ruido. Es el criterio de Barkhausen del capítulo 20 visto desde el otro lado.

Con |T| algo menor que 1 en ese punto no oscila, pero 1 + T es pequeño y el lazo cerrado tiene un pico de ganancia a esa frecuencia: en el tiempo, cada escalón produce un rizo amortiguado, la **sobreoscilación** (*overshoot*) y el *ringing*.

## Margen de fase y margen de ganancia

Sobre el Bode de T se leen dos números:

- **Margen de fase**: en la frecuencia de cruce, donde |T| = 1 (0 dB), cuántos grados le faltan a la fase de T para llegar a −180°. Con 0° oscila; con 45° hay un pico apreciable; con 60° o más, la respuesta es limpia.
- **Margen de ganancia**: en la frecuencia donde la fase de T vale −180°, cuántos decibelios le faltan a |T| para llegar a 0 dB. Dice cuánto podría crecer la ganancia del lazo (por ejemplo, con otra carga o con un ejemplar de más GBW) antes de oscilar.

Un operacional con un solo polo nunca pasa de −90°: es incondicionalmente estable. Con dos polos se acerca a −180° sin llegar; con tres, la pasa. El macromodelo del libro tiene dos (capítulo 17), y una carga capacitiva le añade el tercero.

## Medir la ganancia de lazo en simulación

Para medir T hay que abrir el lazo sin cambiar el punto de trabajo: si se corta la realimentación sin más, el operacional se va a un raíl con su ganancia de 100 dB. El truco clásico en SPICE es una **bobina enorme** en la realimentación, que en continua es un cable (el punto de trabajo se calcula con el lazo cerrado) y en alterna un circuito abierto; y un **condensador enorme** que inyecta la señal de prueba en la entrada inversora, que en continua no hace nada. Con 1 kH y 1 kF, a partir de unos pocos hercios el lazo está abierto. La salida del operacional, cambiada de signo, es T (con 1 V de prueba):

![Esquema para medir la ganancia de lazo. La entrada + del MCP6002 va a ref. Su entrada − es el nodo f1. La bobina L1 de 1 kH va de la salida o1 a f1, y el condensador C1 de 1 kF va de f1 al nodo x, donde la fuente Vt (ac 1 V) inyecta la señal de prueba respecto a masa. La ganancia de lazo es T = −v(o1).](figures/18-loop-gain-probe.svg "La bobina cierra el lazo en continua y lo abre en alterna; el condensador inyecta la prueba")

Su defecto es que la impedancia que ve la salida no es exactamente la del circuito cerrado. El método de **Middlebrook** inyecta en el lazo una tensión y una corriente y combina las dos medidas, lo que lo hace exacto aun con impedancias que interactúan; en el laboratorio se usa con un transformador de inyección. Con una salida de baja impedancia y resistencias de kilohmios, la bobina basta.

La primera netlist escribe los modelos del libro (capítulos 2, 5, 6 y 17); las siguientes los incluyen:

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

Tres casos: el seguidor sin carga, el seguidor con 10 nF a la salida y un no inversor de ganancia 10 (90 kΩ y 10 kΩ) con los mismos 10 nF, todos con MCP6002 a 5 V y la referencia a 2,5 V:

```spice
Ganancia de lazo: seguidor y ganancia 10, sin carga y con 10 nF
.include modelos.lib
Vcc vcc 0 5
Vref ref 0 2.5
Vt x 0 dc 0 ac 1
X1 ref f1 vcc 0 o1 MCP6002
L1 o1 f1 1k
C1 f1 x 1k
X2 ref f2 vcc 0 o2 MCP6002
Cl2 o2 0 10n
L2 o2 f2 1k
C2 f2 x 1k
X3 ref n3 vcc 0 o3 MCP6002
Cl3 o3 0 10n
L3 o3 f3 1k
C3 f3 x 1k
R3a f3 n3 90k
R3b n3 ref 10k
.control
ac dec 100 1k 100meg
let t1 = -v(o1)
let t2 = -v(o2)
let t3 = -v(o3)
let a1 = vdb(t1)
let a2 = vdb(t2)
let a3 = vdb(t3)
let p1 = 180/3.14159265*cph(t1)
let p2 = 180/3.14159265*cph(t2)
let p3 = 180/3.14159265*cph(t3)
meas ac fc1 when a1=0
meas ac fc2 when a2=0
meas ac fc3 when a3=0
meas ac ph1 find p1 when a1=0
meas ac ph2 find p2 when a2=0
meas ac ph3 find p3 when a3=0
meas ac f180 when p2=-180
meas ac mg find a2 when p2=-180
let mf1 = 180 + ph1
let mf2 = 180 + ph2
let mf3 = 180 + ph3
print fc1  $ => 910 kHz
print mf1  $ => 65,5
print fc2  $ => 512 kHz
print mf2  $ => 17,5
print f180  $ => 798 kHz
print mg  $ => -7,3
print fc3  $ => 95,6 kHz
print mf3  $ => 70,6
.endc
.end
```

El seguidor solo cruza a 910 kHz con 65,5° de margen. Con 10 nF, el cruce baja a 512 kHz y el margen se queda en 17,5°; la fase llega a −180° a 798 kHz con |T| = −7,3 dB: no oscila, por poco. El no inversor de ganancia 10 con la misma carga tiene 70,6°.

## El seguidor, el caso más difícil

¿Por qué el no inversor aguanta y el seguidor no? Porque en el seguidor β = 1: T es la curva de A y cruza 0 dB a la frecuencia más alta posible, cerca del GBW, donde el segundo polo y el de la carga ya han robado fase. Con β = 0,1, T es 20 dB más baja y cruza hacia los 100 kHz, donde los polos altos apenas actúan. Por eso las hojas dan el margen de fase «con G = +1»: es el peor caso. Y es justo la configuración que más se usa para «aislar» algo.

## Compensación interna por polo dominante

Si el operacional tuviera sus polos internos donde caen solos, estarían todos hacia unos pocos megahercios y el seguidor oscilaría. El fabricante añade un pequeño condensador interno, Cc, entre la entrada y la salida de la etapa de ganancia (capítulo 12), que, multiplicado por el efecto Miller (capítulo 11), crea un polo **dominante** a pocos hercios y hace caer la ganancia a 20 dB por década hasta pasar por 0 dB antes de llegar al segundo polo. Es una decisión deliberada: sacrifica ancho de banda para que el chip sea estable en cualquier configuración resistiva.

¿Dónde tiene que cruzar? Con el segundo polo en fp2 y el dominante muy abajo, la fase en el cruce es −90° − atan(fu/fp2). Para 60° de margen, atan(fu/fp2) = 30°, es decir, fu = 0,577·fp2:

```python
import math
fp2 = 2e6                                   # segundo polo del MCP6002 del libro
fu = fp2 * math.tan(math.radians(30))       # cruce para 60° de margen
gbw = fu * math.sqrt(1 + (fu / fp2) ** 2)   # |A(fu)| = 1 con los dos polos
print(round(fu), round(gbw))  # => 1154701 1333333
```

Con el segundo polo en 2 MHz, el GBW no debería pasar de 1,3 MHz; el modelo usa 1 MHz y obtiene 65,5°. Por eso el GBW de un operacional es «como es»: lo fija el segundo polo que deja el proceso, no un capricho. Algunos operacionales se venden **descompensados**: con un Cc menor, más GBW y *slew rate*, pero solo estables a partir de cierta ganancia mínima que la hoja indica. Usados como seguidores, oscilan.

## La carga capacitiva

La salida de un operacional no es una fuente ideal: tiene una resistencia en lazo abierto, Ro. Con un condensador CL en la salida, Ro y CL forman un paso bajo dentro del lazo, un polo más en 1/(2π·Ro·CL). En el modelo, Ro = 50 Ω, así que con 10 nF el polo cae en 318 kHz, por debajo del cruce del seguidor: es lo que ha hundido el margen a 17,5°.

En el tiempo, un escalón pequeño de 20 mV (para no tocar el *slew rate*) en el seguidor, sin carga y con 10 nF:

```spice
Escalon de 20 mV en un seguidor MCP6002 con 10 nF de carga
.include modelos.lib
Vcc vcc 0 5
Vin inp 0 pulse(2.49 2.51 5u 10n 10n 50u 100u)
X0 inp o0 vcc 0 o0 MCP6002
X1 inp o1 vcc 0 o1 MCP6002
Cl1 o1 0 10n
.control
tran 5n 40u
meas tran m0 max v(o0) from=5u to=30u
meas tran m1 max v(o1) from=5u to=30u
meas tran t1 when v(o1)=2.51 rise=1
meas tran t2 when v(o1)=2.51 rise=2
let so0 = (m0 - 2.51)/0.02*100
let so1 = (m1 - 2.51)/0.02*100
let fr = 1/(t2 - t1)
print so0  $ => 4,27 ±2 %
print so1  $ => 60,6 ±2 %
print fr  $ => 536 kHz ±2 %
.endc
.end
```

Sin carga, un 4 % de sobreoscilación; con 10 nF, un 61 %, con un rizo de unos 536 kHz que tarda varios ciclos en apagarse.

!!! nota "El modelo es optimista aquí"
    La salida de un operacional real tiene bastante más de 50 Ω en lazo abierto a esas frecuencias (el LM358B da 300 Ω a 1 MHz en su tabla 5.5), así que el polo de la carga cae más abajo y el margen se pierde con condensadores mucho menores. Microchip recomienda una resistencia en serie para cargas de más de 100 pF con ganancia +1 (sección 4.3 de la hoja del MCP6002), y TI da 100 pF como carga capacitiva para el LM358B. El modelo del libro aguanta 1 nF con soltura; el chip, no. Usa la simulación para entender el mecanismo, y la hoja de datos para los valores.

Las cargas capacitivas aparecen solas: un cable coaxial, del orden de 100 pF por metro; el condensador de filtro a la entrada de un ADC; el electrolítico que «estabiliza» una referencia.

## Curas: resistencia aislante y realimentación dual

La cura más sencilla es una **resistencia aislante**, Riso, entre la salida del operacional y el condensador, con la realimentación tomada antes de ella. A alta frecuencia, el operacional ve una resistencia en lugar de un condensador puro, y el polo de la carga se convierte en un polo con un cero que devuelve la fase. Con 10 nF y 47 Ω, la ganancia de lazo del seguidor:

```spice
Margen de fase del seguidor con 10 nF y 47 ohmios aislantes
.include modelos.lib
Vcc vcc 0 5
Vref ref 0 2.5
Vt x 0 dc 0 ac 1
X1 ref f1 vcc 0 o1 MCP6002
Riso o1 c1 47
Cl c1 0 10n
L1 o1 f1 1k
C1 f1 x 1k
.control
ac dec 100 1k 100meg
let t = -v(o1)
let a = vdb(t)
let p = 180/3.14159265*cph(t)
meas ac ph find p when a=0
let mf = 180 + ph
print mf  $ => 59,8
.endc
.end
```

De 17,5° a 60°. El precio: con una carga resistiva además de la capacitiva, la corriente continua cae en Riso y la tensión en la carga ya no es la de la entrada, porque la realimentación no ve Riso.

La **realimentación dual** arregla las dos cosas: la continua vuelve desde la carga por una resistencia Rf (precisión), y la alta frecuencia desde la salida del operacional por un condensador Cf (estabilidad). Con una carga de 1 kΩ en paralelo con 10 nF, los tres montajes (en el tercero, Rf de c3 a la entrada inversora y Cf de out3 a la entrada inversora):

```spice
Curas de la carga capacitiva con 1 k y 10 nF de carga
.include modelos.lib
Vcc vcc 0 5
Vin inp 0 pulse(2.49 2.51 5u 10n 10n 50u 100u)
X1 inp out1 vcc 0 out1 MCP6002
Rl1 out1 0 1k
Cl1 out1 0 10n
X2 inp out2 vcc 0 out2 MCP6002
Riso2 out2 c2 47
Rl2 c2 0 1k
Cl2 c2 0 10n
X3 inp n3 vcc 0 out3 MCP6002
Riso3 out3 c3 47
Rl3 c3 0 1k
Cl3 c3 0 10n
Rf3 c3 n3 10k
Cf3 out3 n3 1n
.control
op
print v(c2)  $ => 2,378 V
print v(c3)  $ => 2,49 V
tran 5n 40u
meas tran m1 max v(out1) from=5u to=30u
meas tran m2 max v(c2) from=5u to=30u
meas tran m3 max v(c3) from=5u to=30u
meas tran f1 find v(out1) at=40u
meas tran f2 find v(c2) at=40u
meas tran f3 find v(c3) at=40u
let so1 = (m1 - f1)/0.02*100
let so2 = (m2 - f2)/0.02*100
let so3 = (m3 - f3)/0.02*100
print so1  $ => 57,9 ±2 %
print so2  $ => 1,75 ±0,2
print so3  $ => 1,27 ±0,2
.endc
.end
```

Con Riso, la sobreoscilación baja del 58 % a menos del 2 %, pero la carga se queda en 2,378 V en lugar de 2,49: un 4,5 % de error, el divisor de 47 Ω y 1 kΩ. Con la realimentación dual, igual de limpio y 2,49 V exactos. La condición para elegir los valores: Rf·Cf (10 µs aquí) bastante mayor que Riso·CL (0,47 µs), para que el camino rápido mande a alta frecuencia. Otras curas: un operacional especificado para cargas capacitivas grandes o, si se puede, ganancia mayor que 1.

## Margen de fase y sobreoscilación

¿Cuánto margen basta? En un lazo de segundo orden (un polo dominante y otro alto: un operacional sin carga), el margen de fase fija el amortiguamiento ζ, y ζ la sobreoscilación ante un escalón, exp(−πζ/√(1 − ζ²)). La relación entre margen y ζ sale de imponer |T| = 1; aquí se invierte con una bisección:

```python
import math

def margen(z):
    return math.degrees(math.atan(2 * z / math.sqrt(math.sqrt(1 + 4 * z**4) - 2 * z**2)))

def zeta(mf):
    lo, hi = 1e-6, 2.0
    for _ in range(60):                      # margen(z) crece con z: bisección
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if margen(mid) < mf else (lo, mid)
    return (lo + hi) / 2

def sobreoscilacion(z):
    return 100 * math.exp(-math.pi * z / math.sqrt(1 - z * z))

tabla = [(mf, round(zeta(mf), 3), round(sobreoscilacion(zeta(mf)), 1)) for mf in (20, 30, 45, 60, 65.5, 70)]
print(tabla)  # => [(20, 0.176, 56.9), (30, 0.269, 41.6), (45, 0.42, 23.3), (60, 0.612, 8.8), (65.5, 0.707, 4.3), (70, 0.803, 1.4)]
```

45° dan un 23 % de sobreoscilación; 60°, un 9 %. Los 65,5° del seguidor sin carga predicen un 4,3 %, y la simulación dio 4,27 %. Con 17,5°, algo más del 57 %, y la simulación, 61 %: con tres polos ya no es exactamente de segundo orden, pero la tabla orienta. Por eso se pide **45° como mínimo y 60° como objetivo**.

## En la mesa

Monta un MCP6002 como seguidor a 5 V (USB o tres pilas AA), con 100 nF entre alimentación y masa junto al chip. Con el generador, una cuadrada de 10 kHz de 20 mV de pico a pico con 2,5 V de *offset* (si tu generador no baja tanto, usa un divisor de 100 a 1 con 10 kΩ y 100 Ω, con su salida centrada en 2,5 V). Mira la salida con la sonda en x10 y acoplamiento en alterna para ver los milivoltios.

Sin carga, la simulación da un 4 % de sobreoscilación. Con 10 nF (cerámico) entre la salida y masa, un 61 % con un rizo de unos 536 kHz; el chip real, con más impedancia de salida que el modelo, dará un rizo más largo y de otra frecuencia, o una oscilación mantenida. Después, 47 Ω en serie entre la salida y el condensador, con la realimentación (patilla 2) tomada en la patilla 1: el rizo tiene que casi desaparecer. Si aún ves pico, prueba 100 Ω.

## Avería

Un seguidor con MCP6002 lleva la tensión de un sensor por dos metros de cable apantallado hasta otra placa, cuya entrada tiene un condensador de 10 nF a masa como filtro. Con el cable desconectado, la salida es una continua limpia. Con el cable puesto, el multímetro marca la tensión correcta, pero el osciloscopio enseña una oscilación de varios cientos de kilohercios y algunos milivoltios encima de la continua, y el consumo del chip ha subido.

<details class="ej" markdown="1">
<summary>¿Qué pasa y cómo lo arreglas?</summary>

Sin el cable no pasa: el circuito está bien hasta que ve la carga. El multímetro promedia y no ve la oscilación; el consumo sube porque la salida carga y descarga el condensador cientos de miles de veces por segundo. Los 10 nF del filtro, más unos 200 pF del cable, son una carga capacitiva en la salida de un seguidor: un polo dentro del lazo cerca del cruce. En el modelo, el margen cae a 17,5° con un rizo de unos 536 kHz; el chip real, con más impedancia de salida, pierde el margen entero y oscila.

Arreglos: 47 a 100 Ω en serie en la salida, con la realimentación tomada antes (con carga de alta impedancia, el error en continua es despreciable); la realimentación dual si la carga consume; o poner el condensador de filtro detrás de una resistencia en la placa de destino. Compruébalo con una cuadrada pequeña.
</details>

## Resumen

- Un amplificador realimentado oscila si la **ganancia de lazo** T = Aβ llega a −180° de fase con |T| ≥ 1: la realimentación negativa se vuelve positiva.
- **Margen de fase**: lo que le falta a la fase en el cruce de 0 dB. **Margen de ganancia**: lo que le falta a |T| cuando la fase vale −180°. Objetivo: 60° de margen de fase, 45° como mínimo.
- En simulación, el lazo se abre con una **bobina enorme** en la realimentación y un **condensador enorme** que inyecta la prueba. Middlebrook es la versión exacta.
- El **seguidor** (β = 1) es el caso más difícil: cruza a la frecuencia más alta.
- La **compensación por polo dominante** sacrifica ancho de banda para cruzar antes del segundo polo: por eso el GBW es el que es.
- Una **carga capacitiva** añade un polo con la resistencia de salida; se cura con **Riso** o con **realimentación dual**. El modelo del libro, con 50 Ω, es optimista: los valores, en la hoja de datos.
- Margen de fase y sobreoscilación van de la mano: 45° ≈ 23 %, 60° ≈ 9 %, 70° ≈ 1,4 %.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un operacional tiene un polo dominante y un segundo polo en 3 MHz, y 1 MHz de GBW. ¿Qué margen de fase tendrá como seguidor? ¿Y como no inversor de ganancia 2?</summary>

Como seguidor, cruza hacia 0,95 MHz (algo menos de 1 MHz por el segundo polo): fase −90° − atan(0,95/3) ≈ −107,6°, margen de unos 72°. Con ganancia 2, β = 0,5 y T cruza hacia 0,5 MHz: −90° − atan(0,5/3) ≈ −99,5°, unos 80°. Más ganancia, más margen.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres comprobar en ngspice si un seguidor con LM358 del libro es estable con una carga de 47 nF. ¿Cómo montas la simulación y qué miras?</summary>

Bobina de 1 kH de la salida a la entrada inversora, 1 kF de la entrada inversora a una fuente `ac 1`, 47 nF en la salida. T es `-v(out)`; con `meas ac … when` busca dónde `vdb` vale 0 y la fase allí: el margen es 180° más esa fase. Mira también el margen de ganancia y confírmalo con un escalón pequeño en `.tran`. Con 50 Ω y 47 nF, el polo de la carga cae en unos 68 kHz, muy por debajo del cruce de 637 kHz: espera un margen muy pequeño o negativo, y el chip real, peor.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone usar un MCP6002 como seguidor para dar una referencia de 2,5 V a varios sensores, con un electrolítico de 100 µF en la salida «para que sea más estable». ¿Qué le dices?</summary>

Que es al revés: es la carga capacitiva de este capítulo, y la hoja del MCP6002 pide resistencia aislante a partir de 100 pF con ganancia +1; 100 µF es un millón de veces eso. Si quieres el condensador (para los picos de corriente de los sensores), pon antes unas decenas de ohmios con la realimentación tomada antes de ellos, o la realimentación dual, y compruébalo con un escalón pequeño.
</details>
