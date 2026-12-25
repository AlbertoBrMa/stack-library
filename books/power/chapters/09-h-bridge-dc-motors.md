# Puente H y motores de continua

Un motor de continua con escobillas es la carga de potencia más común en un taller: ventiladores, bombas, juguetes, robots, cerraduras, retrovisores. En el capítulo 27 de *Circuitos* lo encendiste y lo apagaste con un MOSFET de lado bajo, y en el 15 de *Electrónica digital* regulaste un ventilador con PWM. Faltaban tres cosas: invertir el sentido de giro, frenarlo y entender qué le pasa a la corriente dentro del motor en cada periodo del PWM. Las tres las resuelve el **puente H**, cuatro interruptores alrededor del motor.

En este capítulo definirás el **motor de referencia** de la parte II, con datos de una hoja real, construirás su modelo eléctrico y mecánico y lo simularás arrancando, frenando e invirtiendo el giro. Después verás los modos de gobernar un puente H (signo y magnitud, antifase bloqueada, recirculación lenta y rápida), cómo elegir la frecuencia del PWM y por qué un motor puede romper su propia reductora si nadie limita su corriente. El capítulo 11 lo junta todo con el ATmega.

## El motor de referencia

Para hacer cuentas hacen falta números, y las hojas de los motores de juguete no los dan. Los de los motores industriales pequeños, sí. El motor de referencia de esta parte es el del motorreductor **GM8224S026** de Ametek Pittman: un motor de escobillas de 12 V y unos 30 mm de diámetro, con núcleo de hierro e imanes cerámicos, y una reductora de engranajes de 187,7:1. Según su hoja de datos:

| Parámetro | Símbolo | Valor |
|---|---|---|
| Tensión de referencia | V | 12 V |
| Resistencia en bornes | R | 4,33 Ω |
| Inductancia | L | 2,34 mH |
| Constante de fuerza contraelectromotriz | k_E | 2,29 V/krpm (0,0218 V·s/rad) |
| Constante de par | k_T | 0,0218 N·m/A |
| Par de fricción | T_F | 2,5 mN·m |
| Amortiguamiento viscoso | D | 1,4 µN·m·s/rad |
| Inercia del rotor | J | 1,6·10⁻⁶ kg·m² |
| Corriente sin carga (a la tensión de la serie, 24 V) | I_NL | 0,18 A |
| Reductora: relación, rendimiento y par máximo admisible | | 187,7; 0,72; 1,24 N·m |

Dos detalles de la tabla merecen un comentario. El primero: k_E y k_T valen lo mismo en unidades del SI. No es casualidad: la potencia eléctrica que se convierte (E·I = k_E·ω·I) tiene que ser igual a la mecánica (T·ω = k_T·I·ω), y eso obliga a k_E = k_T. Por eso a partir de aquí se llama simplemente **k**. El segundo: la hoja da la corriente sin carga del modelo de la serie que se alimenta a 24 V; con la fricción y el amortiguamiento de la tabla, a 12 V sale algo menos, como verás enseguida.

!!! nota "Si tu motor es otro"
    El capítulo 11 usa este motor, pero el método vale para cualquiera: R se mide con el óhmetro (girando el eje y quedándote con el valor típico), L con un medidor LCR o con el escalón de corriente de la sección «En la mesa», y k con la tensión que da el motor al hacerlo girar a una velocidad conocida. La fricción sale de la corriente sin carga: T_F ≈ k·I_NL.

## El modelo: una parte eléctrica y una mecánica

Eléctricamente, un motor de escobillas es una resistencia, una bobina y una fuente de tensión E = k·ω, la **fuerza contraelectromotriz** (el capítulo 27 de *Circuitos* ya la presentó). Mecánicamente, es una inercia J que recibe el par motor k·i y pierde el de fricción, el viscoso y el de la carga. Las dos ecuaciones están acopladas por k:

```text
V = R·i + L·di/dt + k·ω
J·dω/dt = k·i − T_F − D·ω − T_carga
```

![Esquema del modelo del motor de continua, en dos mitades acopladas. A la izquierda, la parte eléctrica: entre los bornes a y b, en serie, la resistencia R de 4,33 Ω, la bobina L de 2,34 mH y una fuente de tensión controlada E igual a k por omega, con k de 0,0218 V·s/rad. A la derecha, la parte mecánica representada como un circuito: una fuente de corriente controlada que inyecta el par motor k por i en el nudo w, cuya tensión es la velocidad omega en rad/s; del nudo w a masa, un condensador J de 1,6 µF que representa la inercia de 1,6·10⁻⁶ kg·m², y una carga que representa la fricción seca de 2,5 mN·m, el amortiguamiento viscoso de 1,4 µN·m·s y el par de la carga. El acoplamiento entre las dos mitades no se dibuja: la corriente i de la parte eléctrica gobierna el par, y la velocidad omega gobierna E.](figures/09-motor-model.svg "El motor en el simulador: la parte mecánica es otro circuito, con la velocidad como tensión y la inercia como condensador")

El truco para simularlo en ngspice es usar la **analogía eléctrica** de la mecánica: si un nudo tiene una tensión de 1 V por cada rad/s y los pares son corrientes de 1 A por cada N·m, la ecuación mecánica es la de un condensador de J faradios cargado por fuentes de corriente: C·dv/dt = suma de corrientes. Una inercia de 1,6·10⁻⁶ kg·m² es un condensador de 1,6 µF. El subcircuito del libro:

```spice
* archivo: motor.inc
* Motor de continua de referencia (Pittman GM8224S026): bornes a y b, velocidad en w (1 V = 1 rad/s).
.subckt MOTOR a b w params: tl=0
R1 a x 4.33
L1 x y 2.34m
Vi y z 0
Be z b V=0.0218*v(w)
Bt 0 w I=0.0218*i(Vi) - (2.5m + {tl})*tanh(v(w)/2) - 1.4u*v(w)
Cj w 0 1.6u
.ends MOTOR
```

`Vi` es un amperímetro de 0 V para que `Bt` lea la corriente. La fricción seca siempre se opone al giro, así que su signo depende del de ω; la tangente hiperbólica `tanh(ω/2)` es un signo suavizado (vale ±1 en cuanto el motor pasa de unos pocos rad/s), que evita que el simulador tropiece al cruzar por cero. El parámetro `tl` es el par de la carga, en N·m; sin decir nada, el motor gira en vacío.

Antes de simular, las cuentas de régimen permanente y las dos constantes de tiempo:

```python
import math

R, L = 4.33, 2.34e-3          # ohmios, henrios
K = 0.0218                    # V·s/rad = N·m/A
J = 1.6e-6                    # kg·m², solo el rotor
T_F, B_V = 2.5e-3, 1.4e-6     # fricción seca (N·m) y viscosa (N·m·s)
RED, REND = 187.7, 0.72       # reductora del GM8224S026

def regimen(v, par_carga=0.0):
    """Corriente y velocidad en régimen permanente con una tensión media v."""
    w = 0.0
    for _ in range(100):
        i = (T_F + B_V * w + par_carga) / K
        w = (v - R * i) / K
    return i, w

i0, w0 = regimen(12.0)
print(f"{i0:.3f} A, {w0:.0f} rad/s, {w0 * 60 / (2 * math.pi):.0f} rpm")  # => 0.148 A, 521 rad/s, 4976 rpm
print(f"{w0 * 60 / (2 * math.pi) / RED:.1f} rpm en el eje de salida")  # => 26.5 rpm en el eje de salida
print(f"{12 / R:.2f} A de arranque")  # => 2.77 A de arranque
print(f"τe = {L / R * 1e3:.2f} ms, τm = {R * J / K**2 * 1e3:.1f} ms")  # => τe = 0.54 ms, τm = 14.6 ms
```

El régimen se busca por iteración: la corriente depende de la velocidad (por la fricción viscosa) y la velocidad, de la corriente (por la caída en R). Tres cifras que conviene memorizar para este motor:

- **En vacío, 0,15 A y unas 5000 rpm** (26,5 rpm en el eje de salida; la hoja da 24 rpm medidas con la reductora, que añade su propio rozamiento).
- **Al arrancar, hasta 2,77 A**: con el rotor quieto, E = 0 y solo R limita la corriente. Casi veinte veces la de vacío.
- **Dos constantes de tiempo muy distintas**: la eléctrica, τe = L/R = 0,54 ms, y la mecánica, τm = R·J/k² = 14,6 ms (la hoja da 14,7 ms). La corriente se mueve treinta veces más deprisa que la velocidad. Esa separación es la que permite tratar el PWM como una tensión media, como verás.

## Arrancar: el pico de corriente

Con 12 V aplicados de golpe al motor en vacío:

```spice
Arranque directo del motor de referencia a 12 V
.include motor.inc
V1 a 0 pwl(0 0 1u 12)
X1 a 0 w MOTOR
.control
tran 10u 150m
let i = -i(V1)
meas tran i_pico max i
meas tran t_pico when i=i_pico
meas tran t63 when v(w)=328.6
meas tran w_final find v(w) at=150m
meas tran i_final find i at=150m
let rpm = w_final * 60 / (2 * pi)
print i_pico  $ => 2,53 A
print t_pico  $ => 1,91 ms
print t63  $ => 14,4 ms
print rpm  $ => 4975
print i_final  $ => 0,148 A
.endc
.end
```

La corriente sube con la constante eléctrica y llega a 2,53 A en 1,9 ms: no alcanza los 2,77 A teóricos porque en esos 2 ms el rotor ya ha empezado a girar y E ya resta algo. Después, a medida que el motor se acelera, E crece y la corriente cae; la velocidad llega al 63 % de la final en 14,4 ms, prácticamente τm, y la corriente se queda en los 0,148 A de vacío.

Ese pico es el que manda al dimensionar todo lo que hay delante: la fuente (que tiene que darlo sin caerse), los MOSFET, las pistas y el fusible (capítulo 10). Y si la carga tiene mucha inercia (una rueda, un ventilador grande), el pico no dura 2 ms sino lo que tarde el conjunto en acelerarse. La solución de siempre es arrancar con una **rampa** de tensión, que con PWM es trivial: el capítulo 11 lo hace en el firmware.

## El puente H

Con un solo MOSFET el motor gira en un sentido y solo se puede acelerar o dejarlo frenar por rozamiento. Para invertir hace falta cambiar la polaridad de la tensión en sus bornes, y para eso, cuatro interruptores en forma de H:

![Esquema eléctrico de un puente H. Entre la alimentación Vin de 12 V y masa hay dos ramas en paralelo. En la rama izquierda, el MOSFET de canal P QA arriba (MIRF9540N, fuente a Vin) y el de canal N QC abajo (MIRLZ44N, fuente a masa), unidos en el nodo A. En la rama derecha, QB (MIRF9540N) arriba y QD (MIRLZ44N) abajo, unidos en el nodo B. El motor M está conectado entre los nodos A y B. Cada MOSFET lleva dibujado su diodo de cuerpo, con el cátodo hacia el lado de Vin. Las puertas de QA y QB las mueven sendos drivers de lado alto del capítulo 8; las de QC y QD, señales lógicas de 0 a 5 V.](figures/09-h-bridge.svg "El puente H: dos medios puentes con el motor entre sus puntos medios")

Son dos medios puentes (capítulo 8) con el motor entre sus puntos medios A y B. Las combinaciones útiles:

| QA | QB | QC | QD | Tensión en el motor (A − B) | Qué hace |
|---|---|---|---|---|---|
| on | off | off | on | +V_in | gira hacia delante |
| off | on | on | off | −V_in | gira hacia atrás |
| off | off | on | on | 0 (los dos bornes a masa) | frena: el motor, en cortocircuito |
| on | on | off | off | 0 (los dos a V_in) | frena igual, por arriba |
| off | off | off | off | lo que decidan los diodos | libre: se para por rozamiento |
| on | off | on | off | — | **cortocircuito de la fuente** |

La última fila es el shoot-through del capítulo 8 por partida doble: QA y QC (o QB y QD) nunca pueden conducir a la vez. Con canal P arriba y N abajo, además, el apagado y el encendido de cada transistor tienen retardos distintos (el driver de lado alto tarda 155 ns en apagar el P), así que cualquier cambio de sentido se hace en dos pasos: primero se apaga todo, se espera, y luego se enciende la combinación nueva. El firmware del capítulo 11 lo garantiza con una función que es la única que toca esos pines.

Los puentes H integrados (de los antiguos L298 a los actuales con MOSFET) llevan esta lógica dentro y solo aceptan las combinaciones seguras. Montarlo discreto, como aquí, obliga a pensar en cada una.

## Frenar: libre, en cortocircuito o invirtiendo

Cuando el motor gira y deja de recibir tensión, sigue siendo un generador: tiene una fuerza contraelectromotriz E = k·ω y una energía cinética ½·J·ω². Lo que pase con esa energía depende de qué hagas con el puente:

- **Libre** (todo apagado). La corriente que llevaba la bobina se descarga en unos microsegundos por los diodos de cuerpo, contra la alimentación, y luego no circula nada: E queda en circuito abierto y el motor se para solo por rozamiento. Con la fricción de la hoja, desde la velocidad de vacío tarda unas 0,2 s; con una carga de mucha inercia y poco rozamiento, segundos.
- **Frenado dinámico** (los dos de abajo encendidos). El motor queda en cortocircuito: E hace circular una corriente E/R en sentido contrario al de marcha, que produce un par de frenado proporcional a la velocidad. Es como añadir un amortiguamiento k²/R, mucho mayor que el rozamiento: la energía se quema en la resistencia del bobinado.
- **Contramarcha** (invertir la tensión). La tensión aplicada y E se suman: la corriente inicial es (V + E)/R, casi el doble de la de arranque. Frena lo más rápido posible y, si no se corta a tiempo, arranca en sentido contrario.

Simulado, desde la velocidad de vacío, con el motor en cortocircuito y con −12 V:

```spice
Frenado dinamico y contramarcha desde la velocidad de vacio
.include motor.inc
Vf a 0 0
X1 a 0 w MOTOR
.ic v(w)=521
.control
tran 10u 200m uic
meas tran i_freno max i(vf)
meas tran t_paro when v(w)=5 fall=1
print i_freno  $ => 2,37 A
print t_paro  $ => 41,7 ms
alter vf dc=-12
tran 10u 200m uic
meas tran i_contra max i(vf)
meas tran t_cero when v(w)=0 fall=1
print i_contra  $ => 4,86 A
print t_cero  $ => 9,51 ms
.endc
.end
```

El frenado dinámico para el motor en unos 42 ms con un pico de 2,37 A (casi la corriente de arranque, pero en sentido contrario: la corriente sale del motor). La contramarcha lo lleva a velocidad cero en 9,5 ms, pero con un pico de **4,86 A**, más de lo que el motor y el puente ven nunca al arrancar. Moraleja para el firmware: un cambio de sentido brusco es el peor caso eléctrico, y se hace siempre pasando por una rampa hasta cero. Además, en el frenado y en la contramarcha la energía cinética tiene que ir a alguna parte, y parte de ella puede volver a la alimentación: el capítulo 10 explica por qué eso puede subir la tensión de la fuente y cómo evitarlo.

## PWM: la tensión media y el rizado

Con PWM a frecuencia alta, el motor no ve pulsos de 12 V: ve su media. La razón es la separación de constantes de tiempo: con un periodo de 50 µs (20 kHz), mucho menor que τe = 0,54 ms, la corriente apenas cambia en un periodo, y la velocidad, con τm = 14,6 ms, menos todavía. Es el mismo argumento del filtro RC como DAC del capítulo 14 de *Electrónica digital*, con la bobina del motor haciendo de filtro.

La forma más sencilla de gobernar un puente H con PWM es el **signo y magnitud**: el sentido lo deciden los transistores de arriba, fijos (QA encendido para ir hacia delante), y la magnitud, el PWM en el transistor de abajo de la otra rama (QD). Cuando QD se apaga, la corriente de la bobina sigue circulando por el diodo de cuerpo de QB, que está arriba en la misma rama: el motor queda en cortocircuito a través de QA y ese diodo, y la corriente decae despacio, frenada solo por E y R. Es la **recirculación lenta** (*slow decay*).

Simulado con los cuatro MOSFET del libro, D = 0,5 a 20 kHz, desde una velocidad cercana a la del régimen para no esperar el arranque:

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
Puente H en signo y magnitud: QA fijo, PWM en QD al 50 por ciento
.include potencia.lib
.include motor.inc
Vin vin 0 12
MQA a gqa vin MIRF9540N
MQB b gqb vin MIRF9540N
MQC a gqc 0 MIRLZ44N
MQD b gqd 0 MIRLZ44N
Vgqa gqa 0 0
Vgqb gqb 0 12
Vgqc gqc 0 0
Vpwm p 0 pulse(0 5 0 20n 20n 25u 50u)
Rg p gqd 10
Vsen a am 0
X1 am b w MOTOR
.ic v(w)=222
.control
tran 20n 40m 30m uic
let im = i(vsen)
meas tran i_media avg im from=30m to=40m
meas tran i_max max im from=39.9m to=40m
meas tran i_min min im from=39.9m to=40m
meas tran w_media avg v(w) from=30m to=40m
meas tran i_fuente avg i(vin) from=30m to=40m
let rizado = i_max - i_min
print i_media  $ => 136 mA
print rizado  $ => 67,5 mA
print w_media  $ => 234 rad/s
print i_fuente  $ => -69,0 mA
.endc
.end
```

La velocidad es 234 rad/s, algo menos de la mitad de la de vacío: la tensión media no es 0,5 · 12 = 6 V, porque durante la otra mitad del periodo el motor no ve 0 V sino el diodo de cuerpo en inversa, unos −0,8 V. La corriente media del motor es 136 mA, pero la de la fuente es la mitad (69 mA; el signo negativo es el convenio de ngspice para la corriente que sale de una fuente): durante la recirculación, la corriente del motor no pasa por la fuente. La potencia sí cuadra: 12 V · 69 mA ≈ 0,83 W entran, y salen 5,6 V · 136 mA de media hacia el motor más las pérdidas.

Las mismas cuentas, a mano, con el rizado: durante el encendido, la bobina ve V − E − R·i y la corriente sube a razón de (V − E − R·i)/L durante D·T:

```python
V, F = 12.0, 20e3
V_DIODO = 0.8                 # diodo de cuerpo del MOSFET de arriba

def pwm_lento(d, f=F):
    """Signo y magnitud con recirculación lenta: tensión media, velocidad y rizado."""
    v_med = d * V - (1 - d) * V_DIODO
    i, w = regimen(v_med)
    e = K * w
    rizado = (V - e - R * i) * d / f / L
    return v_med, w, i, rizado

v_med, w, i, rizado = pwm_lento(0.5)
print(f"{v_med:.1f} V, {w:.0f} rad/s, {i * 1000:.0f} mA, rizado {rizado * 1000:.1f} mA")  # => 5.6 V, 231 rad/s, 130 mA, rizado 68.4 mA
```

231 rad/s y 68 mA de rizado frente a los 234 rad/s y 67,5 mA simulados: la diferencia es la caída real del diodo de cuerpo, que el modelo da algo menor de 0,8 V con tan poca corriente.

## Recirculación lenta, rápida y antifase bloqueada

Hay otras dos formas comunes de hacer PWM con un puente H:

- **Recirculación rápida** (*fast decay*): en el semiperiodo apagado se apagan los dos transistores activos, y la corriente vuelve a la fuente por los dos diodos opuestos (los de QB y QC). El motor ve −V_in durante la recirculación, la corriente cae deprisa y, si se agota, se queda en cero. Responde más rápido a una bajada de consigna, pero el rizado es mayor y parte de la energía va y viene de la fuente.
- **Antifase bloqueada** (*locked anti-phase*): las dos diagonales se alternan en cada periodo (QA y QD, luego QB y QC). El motor ve +V_in una fracción D del periodo y −V_in el resto: la tensión media es (2D − 1)·V_in, así que con D = 0,5 el motor está parado y por encima o por debajo gira en un sentido u otro. Un solo PWM gobierna velocidad y sentido, y el paso por cero es suave, lo que gusta en servos. A cambio, la bobina ve saltos de 2·V_in y el rizado es mayor:

```python
def antifase(d, f=F):
    """Antifase bloqueada: el motor ve +V una fracción d del periodo y -V el resto."""
    v_med = (2 * d - 1) * V
    i, w = regimen(v_med)
    rizado = (V - K * w - R * i) * d / f / L
    return w, rizado

d_af = (1 + v_med / V) / 2
w_af, rizado_af = antifase(d_af)
print(f"D = {d_af:.3f}: {w_af:.0f} rad/s, rizado {rizado_af * 1000:.1f} mA")  # => D = 0.733: 231 rad/s, rizado 100.3 mA
```

A la misma velocidad, la antifase bloqueada tiene un 47 % más de rizado. Y con el motor parado (D = 0,5) el rizado es máximo, 12 V · 25 µs / 2,34 mH ≈ 0,13 A de pico a pico, que calientan el motor sin moverlo. Por eso el proyecto del capítulo 11 usa signo y magnitud con recirculación lenta.

## Qué frecuencia de PWM

El rizado es inversamente proporcional a la frecuencia. Con la misma función:

```python
for f in (200, 2e3, 20e3):
    print(f"{f:>6.0f} Hz: rizado {pwm_lento(0.5, f)[3] * 1000:7.1f} mA")
```

```text
   200 Hz: rizado  6837.6 mA
  2000 Hz: rizado   683.8 mA
 20000 Hz: rizado    68.4 mA
```

A 200 Hz y a 2 kHz, la fórmula da un rizado de pico a pico mucho mayor que el doble de la corriente media (130 mA): imposible, porque la corriente no puede bajar de cero (el diodo no la deja invertirse). Lo que pasa de verdad es que la corriente se anula en cada periodo: **conducción discontinua**, la misma situación que el capítulo 12 verá en el buck. En ese régimen, mientras la corriente es cero, el motor no ve el diodo sino su propia E, la tensión media sube y la velocidad deja de ser proporcional a D. Es la avería de este capítulo.

Los criterios para elegir la frecuencia:

1. **Por encima de lo audible.** El rizado de corriente es rizado de par, y el motor lo convierte en sonido. A 20 kHz o más no se oye; a 1–10 kHz, el motor pita.
2. **Rizado pequeño frente a la corriente de trabajo**, y desde luego conducción continua en el rango útil. Con un motor de mucha inductancia basta poco; con uno sin hierro (de núcleo hueco, con inductancias de cientos de microhenrios), hacen falta decenas de kilohercios o una bobina en serie.
3. **Pérdidas de conmutación asumibles** (capítulo 7), con los drivers que tengas.

Con el ATmega a 16 MHz, el Timer1 en fast PWM con TOP = 799 da exactamente 20 kHz con 800 pasos de resolución: el capítulo 11 lo usa.

## El par máximo y la reductora

Queda un número de la hoja que es fácil pasar por alto: la reductora admite como mucho 1,24 N·m en el eje de salida, y la propia hoja da un par de bloqueo de 6,4 N·m en el mismo eje. Es decir: **el motor puede romper su reductora** si se bloquea a plena tensión. El par en el eje de salida es el del motor multiplicado por la relación y por el rendimiento, y el del motor es k·i, así que limitar el par es limitar la corriente:

```python
par_max = 1.24                     # N·m, máximo admisible de la reductora
i_lim = (par_max / (RED * REND) + T_F) / K
print(f"{i_lim:.2f} A")  # => 0.54 A
```

Por encima de unos 0,54 A de corriente media, el eje de salida está pasando del par que la reductora admite. Esa es la razón de ser de la protección por corriente del capítulo 11, y no es exclusiva de este motor: cualquier motorreductor, cerradura o elevalunas tiene un par de bloqueo que su mecánica no aguantaría de forma continua.

## En la mesa

Dos prácticas con el motor de referencia (o con el tuyo, tras medir R) en el lado bajo de un IRLZ44N, sin puente H todavía: el diodo de libre circulación es un Schottky SS34 en paralelo con el motor (cátodo hacia +12 V), el MOSFET va a masa a través de una resistencia de 0,1 Ω y 1 W para medir la corriente con el osciloscopio, y la puerta la mueve el generador de 0 a 5 V por 100 Ω (capítulo 7). Fuente a 12 V con el límite de corriente en 1 A (el motor arranca con más, pero la fuente lo limitará sin daño durante el arranque; súbelo a 3 A si el motor no arranca).

!!! nota "Seguridad"
    El eje de salida de un motorreductor de 187:1 hace mucha fuerza a poca velocidad: no lo frenes con la mano ni dejes que enganche cables o ropa. Sujeta el motor a la mesa con una brida o un soporte.

**1. El escalón de corriente.** Con el generador en pulsos sueltos de 2 ms (o un tren de 2 ms encendido y 200 ms apagado), mira la tensión de la resistencia de 0,1 Ω: es la corriente del motor. En 2 ms el rotor apenas se mueve y la corriente sube con la constante eléctrica: la constante τe se mide donde la curva llega al 63 % de su asíntota. Simulado:

```spice
En la mesa: escalon de 2 ms en el lado bajo, con shunt de 0,1 ohmios
.include potencia.lib
.include motor.inc
Vin vin 0 12
X1 vin d w MOTOR
D1 d vin DSS34
M1 d g s MIRLZ44N
Rsh s 0 0.1
Vgen gen 0 pulse(0 5 0 20n 20n 2m 200m)
Rg gen g 100
.control
tran 1u 3m
meas tran vsh_05 find v(s) at=0.54m
meas tran vsh_2 find v(s) at=1.99m
print vsh_05  $ => 172 mV
print vsh_2  $ => 247 mV
.endc
.end
```

A 0,54 ms la resistencia marca 172 mV (1,72 A) y a los 2 ms, 247 mV (2,47 A). Si el rotor no girase, la asíntota sería 12 V / (4,33 + 0,1 + R_DS(on)) ≈ 2,7 A y el 63 % de ella, 1,70 A: a τe la curva simulada está justo ahí, y luego se queda por debajo de la asíntota porque el rotor ya empieza a girar. Para medir τe sin que el rotor estorbe habría que bloquear el eje, y con este motor **no se debe**: 2,5 A en el motor son unos 7 N·m en el eje de salida, cinco veces lo que admite la reductora (la sección del par máximo). Con 2 ms el rotor apenas ha girado y el error es pequeño: la pendiente inicial de la curva, V/L ≈ 5100 A/s (unos 0,5 mV por microsegundo en el shunt), da L directamente, y es la medida más fiable de las dos.

**2. PWM a 20 kHz.** Con una cuadrada continua de 20 kHz al 50 %, mira la corriente: un diente de sierra alrededor de una media pequeña. Simulado, en régimen:

```spice
En la mesa: PWM a 20 kHz y 50 por ciento en el lado bajo
.include potencia.lib
.include motor.inc
Vin vin 0 12
X1 vin d w MOTOR
D1 d vin DSS34
M1 d g s MIRLZ44N
Rsh s 0 0.1
Vgen gen 0 pulse(0 5 0 20n 20n 25u 50u)
Rg gen g 100
.ic v(w)=240
.control
tran 20n 40m 30m uic
meas tran w_media avg v(w) from=30m to=40m
meas tran vsh_max max v(s) from=39.9m to=40m
meas tran i_fuente avg i(vin) from=30m to=40m
let rpm_salida = w_media * 60 / (2 * pi) / 187.7
print rpm_salida  $ => 12,5
print vsh_max  $ => 16,6 mV
print i_fuente  $ => -69,0 mA
.endc
.end
```

| Medida | Esperado (simulado) | Margen razonable |
|---|---|---|
| Pico de corriente a los 2 ms (shunt) | 247 mV (2,47 A) | ±15 %: R del bobinado y de los cables |
| Velocidad del eje de salida con 20 kHz y 50 % | 12,5 rpm | ±20 %: rozamiento de la reductora (la hoja da 24 rpm en vacío a 12 V, y el modelo 26,5) |
| Pico de la corriente en el shunt con PWM | 16,6 mV (166 mA) | de 12 a 25 mV |
| Corriente media de la fuente | 69 mA | de 55 a 100 mA |

La velocidad de salida se mide sin instrumentos: un trozo de cinta en el eje y un cronómetro (12,5 rpm son una vuelta cada 4,8 s). En el shunt, con PWM, solo verás la corriente durante el encendido (durante la recirculación pasa por el diodo, no por el MOSFET): pulsos con la cima inclinada, de unos 100 a 166 mA.

## Avería

En la práctica 2, un compañero dice que su motor «no regula»: con el 50 % de ciclo de trabajo, el eje de salida da una vuelta cada 2,5 s (unas 24 rpm, casi lo mismo que a 12 V fijos), y con el 20 % sigue girando rápido. El motor pita con un tono grave. En el shunt, en lugar de pulsos de cima inclinada ve picos de unos 35 mV que vuelven a cero mucho antes de que termine cada pulso.

<details class="ej" markdown="1">
<summary>Solución</summary>

Pitido grave y corriente que vuelve a cero dentro del periodo: el PWM es lento. Lo más probable es que el generador esté a **200 Hz** (2 ms y 5 ms de periodo se confunden fácilmente con el mando de frecuencia en kHz o en Hz). A 200 Hz el periodo es de 5 ms, diez veces τe: la corriente sube, se estabiliza, y en el apagado cae a cero en unas décimas de milisegundo por el diodo. Mientras es cero, el diodo no conduce y el borne del motor no ve −0,4 V, sino la propia fuerza contraelectromotriz E: la tensión media en el motor ya no es D·V sino algo cercano a D·V + (1 − D)·E, que con el motor rápido se acerca a V. Es la conducción discontinua de la sección de la frecuencia: la velocidad deja de ser proporcional a D.

Simulado a 200 Hz con el 50 %:

```spice
Averia: PWM a 200 Hz
.include potencia.lib
.include motor.inc
Vin vin 0 12
X1 vin d w MOTOR
D1 d vin DSS34
M1 d g s MIRLZ44N
Rsh s 0 0.1
Vgen gen 0 pulse(0 5 0 20n 20n 2.5m 5m)
Rg gen g 100
.ic v(w)=240
.control
tran 2u 300m 250m uic
meas tran w_media avg v(w) from=250m to=300m
meas tran vsh_max max v(s) from=250m to=300m
let rpm_salida = w_media * 60 / (2 * pi) / 187.7
print rpm_salida  $ => 24,3
print vsh_max  $ => 35,1 mV
.endc
.end
```

24,3 rpm en el eje y picos de 35 mV en el shunt: lo mismo que ha visto. Pon el generador a 20 kHz y vuelve a medir. La lección práctica: si la velocidad de un motor con PWM no baja de forma proporcional al ciclo de trabajo, mira la forma de la corriente antes que el firmware.
</details>

## Resumen

- **Motor de referencia** (Pittman GM8224S026): R = 4,33 Ω, L = 2,34 mH, k = 0,0218 V·s/rad, J = 1,6·10⁻⁶ kg·m², fricción 2,5 mN·m + 1,4 µN·m·s·ω; reductora 187,7:1 que admite 1,24 N·m. A 12 V: 0,15 A en vacío, 2,77 A de arranque.
- Modelo: R, L y E = k·ω en el lado eléctrico; inercia J con par k·i en el mecánico. En ngspice, la mecánica es un condensador de J faradios con la velocidad como tensión.
- τe = L/R = 0,54 ms y τm = R·J/k² = 14,6 ms: la corriente se mueve mucho más deprisa que la velocidad, y un PWM de periodo mucho menor que τe se comporta como su tensión media.
- El **puente H** da las dos polaridades, frenado en cortocircuito y marcha libre; nunca dos transistores de la misma rama a la vez.
- La contramarcha pide (V + E)/R, casi el doble de la corriente de arranque: los cambios de sentido, siempre con rampa.
- **Signo y magnitud con recirculación lenta**: menos rizado; la antifase bloqueada da un control suave por cero a cambio de más rizado.
- La frecuencia del PWM, por encima de lo audible y suficiente para conducción continua; si no, la velocidad deja de ser proporcional a D.
- Limitar la corriente es limitar el par: este motor puede romper su reductora por encima de unos 0,54 A.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un motor parado consume mucha más corriente que girando, si la tensión es la misma? ¿Qué le pasa a la corriente si la carga frena el eje a la mitad de la velocidad de vacío?</summary>

Porque lo que limita la corriente no es solo la resistencia del bobinado, sino la diferencia entre la tensión aplicada y la fuerza contraelectromotriz: i = (V − k·ω)/R. Parado, E = 0 y la corriente es V/R = 2,77 A. En vacío, E es casi V y solo pasa la corriente necesaria para vencer el rozamiento. Con el eje frenado a la mitad de la velocidad de vacío, E ≈ 0,0218 · 260 ≈ 5,7 V y i ≈ (12 − 5,7)/4,33 ≈ 1,46 A: el motor da el par que pide la carga (k·i ≈ 32 mN·m en el motor, unos 4,3 N·m en el eje de salida, por encima del máximo de la reductora) a costa de una corriente diez veces la de vacío. Un motor sobrecargado se calienta por eso: R·i² crece con el cuadrado de la corriente.
</details>

<details class="ej" markdown="1">
<summary>2. Con signo y magnitud a 20 kHz, ¿qué ciclo de trabajo hace falta para que el eje de salida gire a 10 rpm en vacío? Calcúlalo con las funciones del capítulo.</summary>

Se busca el D que da ω = 10 · 187,7 · 2π/60 ≈ 196,6 rad/s en el motor. Por bisección, con `pwm_lento`:

```python
objetivo = 10 * RED * 2 * math.pi / 60
bajo, alto = 0.0, 1.0
for _ in range(40):
    d = (bajo + alto) / 2
    if pwm_lento(d)[1] < objetivo:
        bajo = d
    else:
        alto = d
print(f"D = {d:.3f}")  # => D = 0.440
```

Un 44 %. No es 10/26,5 = 38 % porque la relación entre D y la velocidad no es proporcional: la recirculación por el diodo resta tensión y la fricción pide su corriente aunque el motor gire despacio. En el Timer1 del capítulo 11 (TOP = 799) serían OCR1A = 0,440 · 800 ≈ 352.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el firmware de un robot: para invertir el sentido de las ruedas, el código cambia los pines de dirección del puente H en la misma instrucción en que el PWM está al 100 %. El robot resetea su microcontrolador algunas veces al cambiar de sentido. ¿Qué está pasando?</summary>

Dos problemas encadenados. El primero, eléctrico: invertir a plena tensión es contramarcha, con un pico de (V + E)/R, casi el doble de la corriente de arranque (4,86 A en el motor de referencia). Si la fuente es una batería con su resistencia interna o un regulador con poco margen, la tensión cae, y si la alimentación del microcontrolador sale de ahí sin un buen desacoplo, el detector de caída de tensión (*brown-out*) lo resetea (capítulo 26 de *Electrónica digital*). El segundo, de seguridad: cambiar los pines de dirección sin pasar por «todo apagado» puede dejar durante unos cientos de nanosegundos un transistor de arriba y uno de abajo de la misma rama conduciendo, por los retardos distintos de los drivers. La corrección: bajar el PWM con una rampa hasta cero, apagar todo, esperar un tiempo muerto, cambiar el sentido y subir con otra rampa. Y desacoplar bien la alimentación del microcontrolador, o alimentarlo de un regulador aparte.
</details>
