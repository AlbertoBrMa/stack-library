# Circuitos con diodos

Con el diodo entendido por dentro (capítulo 2), toca ponerlo a trabajar. Casi todo lo que hace un diodo en un circuito se reduce a una idea: **conduce cuando su ánodo supera a su cátodo en unos 0,6 V, y entonces fija esa diferencia; si no, es un circuito abierto**. Con esa regla, unos condensadores y unas resistencias salen el rectificador del cargador, el recortador que protege la entrada de un pedal de guitarra, el fijador que desplaza una señal, el detector de pico, el doblador de tensión y los diodos que protegen la entrada de un microcontrolador.

El rectificador del capítulo 25 de *Circuitos* se mira aquí con más cuidado: cuándo falla la fórmula del rizado y por qué la corriente del diodo es mucho mayor que la de la carga. Toda la alterna de este capítulo es de baja tensión: el generador de funciones o un **transformador de pared** cerrado con salida en alterna (los antiguos de 9 V AC). No se abre nada conectado a la red.

## El rectificador de media onda

Un diodo en serie con la carga deja pasar los semiciclos positivos y bloquea los negativos. Sin condensador, la salida es una sucesión de jorobas con una media de `V_p/π` (menos la caída del diodo): continua, en el sentido de que no cambia de signo, pero inútil para alimentar nada. Con un **condensador de filtrado** en paralelo con la carga, el diodo carga el condensador hasta el pico y, mientras la entrada baja, el diodo se queda en inversa y el condensador alimenta la carga solo. Lo que baja en ese intervalo es el **rizado**.

A mano: si la carga consume una corriente I casi constante y el condensador no recibe nada durante casi un periodo entero T = 1/f, pierde `ΔV = I·T/C = I/(f·C)`. Es la carga de un condensador que conoces del capítulo 13 de *Circuitos*, `Q = C·V`, leída al revés.

## El puente: onda completa

Con cuatro diodos en **puente**, los dos semiciclos llegan a la carga con el mismo signo: en cada uno conducen dos diodos en diagonal. El condensador se recarga dos veces por periodo y el rizado se reduce a la mitad, `ΔV = I/(2·f·C)`, a cambio de **dos** caídas de diodo en serie.

![Esquema eléctrico del puente de diodos con filtro. Los cuatro diodos forman un rombo: la entrada de alterna llega por los terminales a1 (vértice izquierdo) y b (vértice derecho); D1 va de a1 a sal y D2 de b a sal, con los cátodos en el vértice de arriba (sal); D3 va de 0 V a a1 y D4 de 0 V a b, con los ánodos en el vértice de abajo (0 V, a masa). Entre sal y 0 V están en paralelo el condensador electrolítico C1 de 220 µF (positivo hacia sal) y la carga RL de 1 kΩ.](figures/03-bridge-rectifier.svg "Puente de cuatro diodos con condensador de filtrado y carga")

Un transformador de pared de 9 V eficaces da `9·√2 ≈ 12,7 V` de pico. Con dos caídas de diodo de unos 0,85 V (los diodos conducen pulsos de decenas de miliamperios), una carga de 1 kΩ y 220 µF:

```python
import math

vp = 9 * math.sqrt(2)                  # 9 V eficaces del transformador
v_sal = vp - 2 * 0.85                  # menos dos diodos del puente
i = v_sal / 1000                       # carga de 1 kΩ
print(round(vp, 2), round(v_sal, 2))  # => 12.73 11.03
print(round(i / (2 * 50 * 220e-6), 2), "V de rizado en onda completa")  # => 0.5 V de rizado en onda completa
print(round(i / (50 * 220e-6), 2), "V en media onda")  # => 1.0 V en media onda
```

En la simulación, el transformador es una fuente senoidal con 2 Ω en serie (la resistencia de su devanado; un valor ilustrativo, el tuyo puede tener más), los diodos son 1N4148 (para 11 mA sobra; para más corriente harían falta rectificadores, que son del libro previsto *Electrónica de potencia*) y `Rb` da a la fuente flotante un camino a masa para que ngspice pueda resolverla. Antes, la biblioteca de modelos del libro (capítulo 1):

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

El puente, simulado un segundo para que el condensador llegue al régimen permanente (se mide el último décimo):

```spice
Puente de diodos con filtro desde un transformador de 9 V AC
.include modelos.lib
V1 a b sin(0 12.73 50)
Rw a a1 2
Rb b 0 10meg
D1 a1 sal D1N4148
D2 b sal D1N4148
D3 0 a1 D1N4148
D4 0 b D1N4148
C1 sal 0 220u
RL sal 0 1k
.control
tran 20u 1 0.8 20u
meas tran vmax max v(sal) from=0.9 to=1
meas tran vmin min v(sal) from=0.9 to=1
meas tran vmed avg v(sal) from=0.9 to=1
meas tran ipico max i(V1) from=0.9 to=1
let rizado = vmax - vmin
print vmax  $ => 10,95 V
print vmed  $ => 10,75 V
print rizado  $ => 0,394 V ±2 %
print ipico  $ => 92,7 mA ±2 %
.endc
.end
```

El rizado simulado (0,39 V) es menor que la estimación (0,50 V), y por la misma razón que en *Circuitos*: la fórmula supone que el condensador se descarga durante todo el semiperiodo, pero en realidad se recarga durante una parte. La estimación es **pesimista**, que es lo que quieres al elegir el condensador. Con un solo diodo (media onda), la misma simulación da 11,73 V de pico (una caída de diodo menos) y 0,92 V de rizado, algo más del doble.

## La corriente de pico

Mira el último número: **93 mA de pico** en los diodos, para una carga que consume 10,75 mA de media. No es un error. El condensador pierde su carga durante casi todo el semiperiodo y la recupera solo en el rato en que la entrada supera a su tensión, cerca del pico. Toda la carga de 10 ms tiene que entrar en un pulso estrecho.

La anchura del pulso sale de la geometría: el diodo empieza a conducir cuando la senoide sube hasta la tensión del condensador, `V_p − ΔV`, es decir, a un ángulo θ antes del pico con `cos θ = 1 − ΔV/V_p`. Si toda la carga entrara en un pulso rectangular de esa duración:

```python
rizado = i / (2 * 50 * 220e-6)
theta = math.acos(1 - rizado / v_sal)        # ángulo de conducción antes del pico
dt = theta / (2 * math.pi * 50)
print(round(dt * 1000, 2), "ms")  # => 0.96 ms
print(round(i * 0.010 / dt * 1000), "mA")  # => 114 mA
```

La cuenta da el orden de magnitud: unas diez veces la media. Los diodos y el transformador se eligen por estos picos, no por la media, y el condensador se calienta con la corriente eficaz de los pulsos (su *ripple current*). Más condensador da menos rizado pero pulsos más cortos y altos. La resistencia del devanado ayuda: ensancha y aplana el pulso.

## Recortadores

Un **recortador** (*clipper*) limita la amplitud de una señal. Dos diodos en antiparalelo a masa, después de una resistencia, dejan pasar intacta cualquier señal de menos de unos 0,5 V y recortan lo que sobrepasa unos ±0,65 V: cada diodo conduce en su semiciclo y fija la tensión. Es la distorsión de muchos pedales de guitarra, y también la protección de la entrada de un amplificador sensible:

```spice
Recortador con dos 1N4148 en antiparalelo
.include modelos.lib
V1 ent 0 sin(0 3 1k)
R1 ent sal 1k
D1 sal 0 D1N4148
D2 0 sal D1N4148
RL sal 0 100k
.control
tran 1u 3m 1m 1u
meas tran vmax max v(sal)
meas tran vmin min v(sal)
print vmax  $ => 0,657 V
print vmin  $ => -0,657 V
.endc
.end
```

La resistencia en serie es imprescindible: limita la corriente de los diodos, aquí a `(3 − 0,66)/1k ≈ 2,3 mA` en el pico. El recorte no es una esquina viva sino la curva exponencial del diodo, más suave cuanto más se acerca al umbral; por eso suena distinto que el recorte duro de un amplificador que se sale de su alimentación. Con un zener (capítulo 4), o con un diodo en serie con una pila, el umbral se desplaza a la tensión que quieras.

## Fijadores, detector de pico y doblador

Un condensador en serie y un diodo a masa forman un **fijador** (*clamp*): en el primer semiciclo negativo el diodo carga el condensador hasta el pico, y desde entonces la señal sale **desplazada**, con su mínimo en −0,6 V y la misma forma.

Un diodo seguido de un condensador a masa es un **detector de pico**: el condensador se carga hasta el máximo de la entrada (menos una caída) y, con una carga grande, lo retiene; con una RC adecuada sigue una envolvente lenta, como el demodulador de la radio AM.

Encadena los dos y tienes un **doblador de tensión**. El fijador desplaza una senoide de 5 V de pico para que vaya de −0,6 a +9,4 V, y el detector de pico se queda con el máximo:

![Esquema eléctrico del doblador de tensión. Desde el terminal ent, el condensador C1 de 10 µF en serie llega al nudo f. En f, el diodo D1 va a 0 V con el ánodo a 0 V y el cátodo en f (es el fijador), y el diodo D2 sigue en serie con el ánodo en f y el cátodo en el nudo sal. Entre sal y 0 V están en paralelo el condensador C2 de 10 µF (el detector de pico) y la carga RL de 100 kΩ.](figures/03-voltage-doubler.svg "Doblador de tensión: un fijador (C1 y D1) seguido de un detector de pico (D2 y C2)")

```spice
Doblador de tension: fijador y detector de pico
.include modelos.lib
V1 ent 0 sin(0 5 1k)
C1 ent f 10u
D1 0 f D1N4148
D2 f sal D1N4148
C2 sal 0 10u
RL sal 0 100k
.control
tran 2u 200m 190m 2u
meas tran fmax max v(f)
meas tran fmin min v(f)
meas tran vsal avg v(sal)
print fmin  $ => -0,655 V
print fmax  $ => 9,34 V
print vsal  $ => 8,69 V
.endc
.end
```

De 5 V de pico salen 8,7 V de continua: `2·V_p` menos dos caídas de diodo. Encadenando etapas sale un **multiplicador** (de Cockcroft-Walton). Su debilidad es la carga: con consumo, la tensión se hunde enseguida, así que sirven para microamperios o pocos miliamperios. Las «bombas de carga» de los chips de la familia MAX232 (capítulo 20 de *Electrónica digital*) usan la misma idea con interruptores.

## Proteger entradas

Toda entrada de un chip CMOS lleva diodos de protección a la alimentación y a masa (capítulo 6 de *Electrónica digital*), pensados para descargas electrostáticas, no para corriente continua. Si a una entrada del ATmega a 5 V puede llegar algo de 12 V (un sensor de coche, un cable cambiado), hace falta limitar la corriente con una **resistencia en serie** y, si es posible, dar a esa corriente un camino fuera del chip con **diodos externos a los raíles**:

![Esquema eléctrico de la protección de una entrada. Desde el terminal ent, la resistencia R1 de 10 kΩ llega al nudo pin, que sigue con una flecha hacia el pin del ATmega. Del nudo pin salen dos diodos: D1 hacia arriba, con el ánodo en pin y el cátodo a +5 V, y D2 hacia abajo, con el ánodo a masa (0 V) y el cátodo en pin.](figures/03-input-protection.svg "Resistencia en serie y diodos a los raíles delante de un pin del ATmega")

```spice
Proteccion de una entrada con resistencia y diodos a los railes
.include modelos.lib
V5 vcc 0 5
Rcarga vcc 0 1k
V1 ent 0 12
R1 ent pin 10k
D1 pin vcc D1N4148
D2 0 pin D1N4148
Rpin pin 0 100meg
.control
op
let id = (v(ent)-v(pin))/10k
print v(pin)  $ => 5,60 V
print id  $ => 0,640 mA
alter V1 dc=-12
op
print v(pin)  $ => -0,624 V
.endc
.end
```

El pin queda a 5,6 V (o a −0,62 V con −12 V) y por el diodo pasan 0,64 mA. Tres detalles que se olvidan:

- **La corriente va a parar al raíl de 5 V.** Si el resto del circuito consume menos de lo que entra (un aparato en reposo, o apagado), esa corriente **sube** la tensión de la alimentación o incluso alimenta el chip a través de la entrada. Aquí `Rcarga` consume 5 mA y absorbe de sobra los 0,64 mA.
- **El 1N4148 no gana a los diodos internos**: los dos conducen hacia 0,6 V y la corriente se reparte. Un **Schottky** (unión metal-semiconductor, con menos caída: los 1N5817-1N5819 del capítulo 25 de *Circuitos* garantizan como mucho 0,45–0,60 V a 1 A) conduce antes y se lleva casi toda. A cambio, fuga más en inversa.
- **Contra picos de energía** (descargas, cables largos) se usa un **TVS**, un diodo de avalancha hecho para absorber pulsos de muchos amperios; su elección es del libro previsto *Diseño de placas*.

Dos diodos en antiparalelo **entre** las entradas de un operacional que no tolere mucha tensión diferencial son otra protección clásica.

## En la mesa

Vas a montar un rectificador de onda completa y medir el rizado con el osciloscopio. Hay un detalle previo que se lleva por delante muchos montajes: **la masa del generador y la del osciloscopio suelen estar unidas entre sí** (por la toma de tierra de los dos aparatos, o directamente si comparten caja). En un puente, el negativo de la salida no es ninguno de los dos bornes de la entrada: si conectas la pinza de masa del osciloscopio al negativo del puente con el generador conectado a la red, cortocircuitas un diodo a través de las tierras y el puente funciona como media onda.

Dos montajes sin esa trampa:

1. **Con un transformador de pared de 9 V AC**, cuyo secundario está aislado: el puente del primer ejemplo, con 1N4148, 220 µF (electrolítico: su terminal negativo, marcado con una franja, al negativo del puente) y 1 kΩ. Valores esperados: los de la simulación, 10,95 V de pico y 0,39 V de rizado, que verás a 100 Hz.
2. **Con un generador de dos canales**, cada uno a 5 V de pico (10 Vpp con el ajuste de carga en *High Z*) y 50 Hz, el segundo invertido (fase de 180°). Los dos canales comparten masa, que hace de toma central: es el rectificador de onda completa de dos diodos de los transformadores con toma media. Un 1N4148 desde cada canal a la salida, 100 µF y 1 kΩ:

```spice
Onda completa con toma central: generador de dos canales en contrafase
.include modelos.lib
V1 g1 0 sin(0 5 50)
V2 g2 0 sin(0 -5 50)
R1 g1 a 50
R2 g2 b 50
D1 a sal D1N4148
D2 b sal D1N4148
C1 sal 0 100u
RL sal 0 1k
.control
tran 20u 0.6 0.4 20u
meas tran vmax max v(sal) from=0.5 to=0.6
meas tran vmin min v(sal) from=0.5 to=0.6
meas tran vmed avg v(sal) from=0.5 to=0.6
let rizado = vmax - vmin
print vmax  $ => 3,64 V
print vmed  $ => 3,52 V
print rizado  $ => 0,228 V ±2 %
alter C1 80u
tran 20u 0.6 0.4 20u
meas tran vmax max v(sal) from=0.5 to=0.6
meas tran vmin min v(sal) from=0.5 to=0.6
let rizado80 = vmax - vmin
print rizado80  $ => 0,284 V ±2 %
alter C1 120u
tran 20u 0.6 0.4 20u
meas tran vmax max v(sal) from=0.5 to=0.6
meas tran vmin min v(sal) from=0.5 to=0.6
let rizado120 = vmax - vmin
print rizado120  $ => 0,190 V ±2 %
.endc
.end
```

Las resistencias `R1` y `R2` son los 50 Ω de salida de cada canal (capítulo 20 de *Circuitos*), y se notan: los pulsos de corriente hacen caer en ellas casi un voltio, y la salida se queda en 3,6 V en lugar de los 4,4 V que darían 5 V menos un diodo. Mide la salida en continua con el multímetro y el rizado con el osciloscopio en acoplamiento de alterna (AC), que quita la continua para que puedas ampliar los 0,23 Vpp. Con el electrolítico al ±20 % (las dos últimas simulaciones, con 80 y 120 µF), espera el rizado entre 0,19 y 0,28 V, algo más si la salida de tu generador no son exactamente 50 Ω; la **frecuencia** del rizado, 100 Hz, no depende de tolerancias y es lo primero que debes comprobar.

## Avería

El puente con el transformador de 9 V AC, que la semana pasada daba 10,9 V con 0,4 V de rizado, ahora da 10,5 V de media y un rizado de 0,85 V. Con el osciloscopio ves que los «dientes» del rizado están separados 20 ms, no 10 ms. El condensador, medido fuera del circuito con el multímetro, da 215 µF.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La pista definitiva es la **frecuencia** del rizado: 20 ms entre recargas son 50 Hz, la frecuencia de la entrada. Un puente sano recarga el condensador en cada semiciclo (100 Hz); este solo lo hace en uno. Funciona como **media onda**: un diodo del puente está **abierto** (o una soldadura de una de sus patas). El rizado, el doble, cuadra con `I/(f·C)` en lugar de `I/(2·f·C)`. Simulado, con D2 quitado:

```spice
Puente con un diodo abierto
.include modelos.lib
V1 a b sin(0 12.73 50)
Rw a a1 2
Rb b 0 10meg
D1 a1 sal D1N4148
D3 0 a1 D1N4148
D4 0 b D1N4148
C1 sal 0 220u
RL sal 0 1k
.control
tran 20u 1 0.8 20u
meas tran vmax max v(sal) from=0.9 to=1
meas tran vmin min v(sal) from=0.9 to=1
meas tran vmed avg v(sal) from=0.9 to=1
let rizado = vmax - vmin
print vmed  $ => 10,45 V
print rizado  $ => 0,839 V ±2 %
.endc
.end
```

El condensador está bien (215 µF está dentro de la tolerancia de uno de 220 µF), y uno seco daría más rizado **a 100 Hz**. Para encontrar el diodo, con todo desconectado, usa la prueba de diodo del multímetro en cada uno: el sano marca unos 0,5–0,6 V en un sentido y «OL» en el otro; el abierto, «OL» en los dos. Por qué se abre: lo habitual es un pico de corriente que lo fundió (al conectar, el condensador descargado es un cortocircuito y el primer pulso es enorme) o una pata rota por fatiga.

Si el síntoma aparece solo al conectar el osciloscopio, la causa es otra con la misma firma: la pinza de masa ha puesto en cortocircuito un diodo a través de la tierra (sección anterior).
</details>

## Resumen

- Un diodo conduce cuando su ánodo supera al cátodo en unos 0,6 V y fija esa diferencia; si no, es un circuito abierto. Casi todos los circuitos con diodos salen de ahí.
- Rizado con condensador: `ΔV ≈ I/(f·C)` en media onda, `I/(2·f·C)` en onda completa. La estimación es pesimista porque el condensador se recarga parte del tiempo.
- El diodo recarga el condensador en pulsos estrechos: la corriente de pico es del orden de diez veces la media, y los componentes se eligen por ella.
- Recortadores (diodos en antiparalelo), fijadores (condensador y diodo), detectores de pico y dobladores son combinaciones de la misma regla.
- Para proteger una entrada: resistencia en serie y diodos a los raíles, mejor Schottky; esa corriente va a la alimentación y alguien tiene que consumirla.
- En la mesa, cuidado con las masas del generador y del osciloscopio: pueden cortocircuitar medio puente.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un circuito consume 50 mA de una fuente con puente y transformador de 50 Hz, y admite como mucho 1 V de rizado. ¿Qué condensador eliges? ¿Y si te equivocas y montas media onda?</summary>

En onda completa, `C ≥ I/(2·f·ΔV) = 0,05/(2 · 50 · 1) = 500 µF`. El siguiente valor normalizado es 680 µF, que deja margen para la tolerancia del electrolítico (a menudo −20 %: 544 µF en el peor caso) y su pérdida de capacidad con los años.

En media onda, con el mismo condensador, el rizado sería `0,05/(50 · 680·10⁻⁶) ≈ 1,5 V`: el doble del de onda completa, y por encima del límite. La estimación es pesimista (el rizado real será algo menor), pero no lo bastante para salvarte.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres sacar la envolvente de una señal de 10 kHz modulada a unos 20 Hz con un detector de pico de 1N4148, un condensador y una resistencia. ¿Qué constante de tiempo RC eliges?</summary>

El condensador tiene que **retener** la tensión entre dos picos de la portadora, separados 100 µs, y a la vez **seguir** la envolvente, que cambia en decenas de milisegundos (un periodo de 20 Hz son 50 ms). Hace falta `100 µs ≪ RC ≪ 50 ms`: por ejemplo, RC ≈ 2 ms, con 100 nF y 22 kΩ (2,2 ms).

Con RC muy pequeño, la salida baja entre picos y queda un rizado de 10 kHz; con RC muy grande, la salida no puede bajar cuando la envolvente baja y se pierden los valles. Es el mismo compromiso que el rizado del rectificador, con la envolvente en el papel de la tensión de salida.
</details>

<details class="ej" markdown="1">
<summary>3. En el esquema que te propone una IA para leer un sensor de 0 a 12 V con un pin del ATmega a 5 V, hay un divisor de 10 kΩ y 4,7 kΩ y nada más. ¿Qué falta si el cable del sensor es largo y puede recibir picos? ¿Qué cambiarías?</summary>

El divisor da `12 · 4,7/14,7 ≈ 3,84 V` a plena escala: en funcionamiento normal está bien. Pero un pico de cientos de voltios en el cable llega al pin dividido solo por ese mismo divisor, y la única protección son los diodos internos del ATmega, que no están hechos para eso.

Lo razonable: una resistencia en serie antes del pin (1 kΩ, por ejemplo), Schottky externos a 5 V y a masa después de ella, y un condensador de 100 nF a masa que filtre los picos rápidos; para picos energéticos, un TVS a la entrada del cable. Y que el raíl de 5 V tenga siempre consumo que absorba la corriente desviada.
</details>
