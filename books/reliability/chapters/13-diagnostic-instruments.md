# Instrumentos para diagnosticar

El capítulo 12 dio el método: elegir la medida que discrimina y predecir su resultado. Este da las herramientas para hacer esas medidas, y casi todas son instrumentos que ya conoces de los libros anteriores, usados de otra manera. La fuente de laboratorio no está ahí solo para alimentar: con su límite de corriente es un detector de cortocircuitos, y con el polímetro en milivoltios dice en qué milímetro de pista está el corto. El osciloscopio sirve para mirar señales, pero en modo diagnóstico caza el único pulso raro de cada mil. Y hay dos instrumentos nuevos que merecen su sección: el medidor de ESR, que encuentra electrolíticos secos sin desoldarlos, y la imagen térmica, que dice dónde se va la potencia, con una trampa física que conviene entender antes de fiarse de ella.

Todo en este capítulo se hace sobre circuitos de baja tensión: placas alimentadas por la fuente de laboratorio, por USB o por la salida de un adaptador homologado. Nada de esto se hace dentro de un aparato conectado a la red (capítulo 25).

## La fuente con límite como detector de cortocircuitos

El capítulo 24 de *Diseño de placas* explicó los dos modos de la fuente de laboratorio: con una carga normal mantiene la tensión (CV); si la carga pide más corriente que el límite, baja la tensión hasta que la corriente es la del límite (CC). Para diagnosticar, ese segundo modo es una medida: **la tensión que marca la fuente en CC, dividida por el límite, es la resistencia de la carga**. Con el límite en 0,5 A:

```python
I_LIMITE = 0.5
for v_fuente in (0.012, 0.15, 1.8):
    print(f"{v_fuente} V -> {v_fuente / I_LIMITE * 1000:.0f} mΩ")
```

```text
0.012 V -> 24 mΩ
0.15 V -> 300 mΩ
1.8 V -> 3600 mΩ
```

Cada cifra apunta a un tipo de avería distinto. Unas decenas de miliohmios son un **cortocircuito metálico**: un puente de estaño, una pista tocando otra, un MLCC agrietado que se ha fundido por dentro, un tantalio en corto. Unos cientos de miliohmios suelen ser un **chip en corto** (su silicio dañado, con una resistencia más alta que el cobre) o un MLCC que conduce por la grieta. Varios ohmios pueden ser una **carga legítima pero excesiva**: un chip girado que conduce por sus diodos de protección, un regulador oscilando o un motor arrancando. El polímetro en ohmios distinguiría peor estos casos, porque su corriente de prueba es de microamperios o miliamperios y casi cualquier cosa en paralelo con el raíl (los diodos de protección de los chips, los condensadores cargándose) le cambia la lectura.

### Seguir la corriente hasta el cortocircuito

Saber que hay un cortocircuito no dice **dónde**. En una placa, un raíl de alimentación llega a decenas de componentes, y desoldarlos uno a uno es lo más caro del capítulo 12. El cobre da una forma mejor, que el capítulo 24 de *Diseño de placas* presentó en una pista: la corriente de la fuente va del punto de inyección al cortocircuito **por un solo camino**, y en ese camino la pista cae unos milivoltios; en las ramas que no llevan al corto no circula corriente, y toda la rama queda a la tensión del punto donde se separa del camino.

Con la resistencia de la pista del capítulo 7 de *Diseño de placas* (0,49 mΩ por cuadro en cobre de 35 µm), un raíl de 3,3 V con cinco nudos y un MLCC en corto en el nudo E, inyectando 0,5 A desde la salida del regulador U2:

```python
RHO, T_CU = 1.72e-8, 35e-6
R_CUADRO = RHO / T_CU                      # Ω por cuadro

def pista(largo_mm, ancho_mm):
    return R_CUADRO * largo_mm / ancho_mm

# nudo: (nudo anterior, largo en mm, ancho en mm)
red = {"A": ("U2", 30, 0.5), "B": ("A", 15, 0.3), "C": ("A", 20, 0.5),
       "D": ("C", 10, 0.3), "E": ("C", 12, 0.3)}
CORTO, I = "E", 0.5

def camino(nudo):                          # los nudos entre el corto y la inyección
    resultado = []
    while nudo != "U2":
        resultado.append(nudo)
        nudo = red[nudo][0]
    return set(resultado)

con_corriente = camino(CORTO)
caida = {"U2": 0.0}
for nudo, (anterior, largo, ancho) in red.items():
    tramo = I * pista(largo, ancho) if nudo in con_corriente else 0.0
    caida[nudo] = caida[anterior] + tramo
print({n: round(v * 1000, 1) for n, v in caida.items()})
```

```text
{'U2': 0.0, 'A': 14.7, 'B': 14.7, 'C': 24.6, 'D': 24.6, 'E': 34.4}
```

![Diagrama en árbol de un raíl de 3,3 V. El regulador U2, a la izquierda, es el punto de inyección de la fuente, con 0,5 A. Una pista de 30 mm y 0,5 mm de ancho lleva al nudo A, que marca 14,7 mV de caída respecto a U2. De A sale una rama de 15 mm y 0,3 mm hacia B (un condensador C1), que marca también 14,7 mV porque no lleva corriente, y otra de 20 mm y 0,5 mm hacia C, con 24,6 mV. De C salen una rama de 10 mm y 0,3 mm hacia D (el microcontrolador), que marca 24,6 mV, y otra de 12 mm y 0,3 mm hacia E, el MLCC en corto, con 34,4 mV. El camino de la corriente, U2–A–C–E, está resaltado; las ramas sin corriente, B y D, están en gris. Una nota dice: la caída solo crece hacia el corto; una rama que no lleva corriente queda a la tensión de su unión.](figures/13-short-tree.svg "Buscar un cortocircuito por la caída en el cobre: la tensión solo cambia en el camino de la corriente")

El procedimiento es otra búsqueda en mitades (capítulo 12), con una pregunta distinta en cada punto: «¿la caída sigue creciendo aquí?». La punta negra del polímetro se queda en el punto de inyección; la roja recorre los nudos. Si al avanzar la lectura sube, vas hacia el corto; si una rama entera marca lo mismo que su unión, el corto no está en ella. Tres detalles prácticos:

- **Las puntas de medida, aparte de los cables de la fuente.** La caída en los cables y en las pinzas de la fuente es de decenas de milivoltios; si el polímetro midiera en el mismo punto de contacto, la sumaría. Es la conexión a cuatro hilos (Kelvin) del capítulo 7 de *Diseño de placas*: unos cables meten la corriente y otras puntas, que casi no llevan corriente, miden la tensión.
- **La masa también cae.** Mide siempre en el mismo raíl (VCC respecto al punto de inyección de VCC), no respecto a masa: la corriente vuelve por el plano y su caída se sumaría a la que buscas.
- **La tensión, baja.** Con la tensión de la fuente limitada a unos cientos de milivoltios, nada de la placa llega a encenderse (ni las uniones PN, que necesitan medio voltio) y lo único que conduce es el corto. Si subes la tensión para que el corto se caliente (la sección siguiente), hazlo poco a poco y sin pasar de la tensión nominal del raíl.

Cuando la caída acaba en un componente, no te fíes aún: si hay dos condensadores en el mismo nudo, la caída no distingue entre ellos. Ahí entra el calor.

## El calor: dónde se va la potencia

Un cortocircuito disipa `I²·R`. Si es metálico y la corriente es pequeña, casi nada: un puente de estaño de 5 mΩ con 0,5 A son 1,25 mW, que no calientan nada. Pero un chip en corto o un MLCC agrietado tienen más resistencia, y con una corriente de un amperio o dos se calientan decenas de grados en el punto exacto del fallo:

```python
for r_corto, i in ((0.005, 0.5), (0.2, 0.5), (0.2, 2.0)):
    print(f"{r_corto * 1000:.0f} mΩ con {i} A: {i * i * r_corto * 1000:.1f} mW, {i * r_corto:.2f} V")
```

```text
5 mΩ con 0.5 A: 1.2 mW, 0.00 V
200 mΩ con 0.5 A: 50.0 mW, 0.10 V
200 mΩ con 2.0 A: 800.0 mW, 0.40 V
```

Con 2 A en un corto de 200 mΩ la fuente marca 0,4 V, todavía por debajo de lo que enciende una unión PN, y el corto disipa 0,8 W en un milímetro cuadrado. Hay tres formas de verlo.

**Nunca el dedo.** Es lo que se ve hacer en muchos vídeos y es mala idea por partida doble: un componente en corto puede pasar de 100 °C en segundos (un 0603 con 0,8 W te quema la piel antes de que retires el dedo), y el dedo es una fuente de descargas electrostáticas sobre una placa abierta (capítulo 18 de *Diseño de placas*). Además, el dedo no tiene resolución: no distingue entre dos condensadores a un milímetro.

**Alcohol isopropílico.** Una capa fina sobre la zona sospechosa, con la placa sin alimentar; se alimenta con el límite de corriente y se mira: el alcohol se evapora primero sobre el punto caliente, que aparece como una mancha seca en una zona mojada. Es barato, preciso y no necesita nada más. Pero el alcohol isopropílico es **inflamable**: muy poca cantidad, ventilación, nada de llama ni del soldador caliente cerca, y espera a que se evapore del todo antes de soldar o de alimentar con la tensión normal.

**Espray de frío.** Funciona al revés: se rocía la placa (sin alimentar) hasta que se cubre de escarcha, se alimenta y se mira dónde se derrite primero. Sirve además para lo que el alcohol no hace: las **averías intermitentes térmicas** (capítulo 12). Si un aparato falla al calentarse, enfriar un componente cada vez con un chorro corto hasta que el fallo desaparece señala al culpable (una soldadura agrietada, un oscilador sin margen, un semiconductor con fugas). Dos precauciones: el hielo que se forma deja agua al derretirse, así que se seca antes de alimentar con la tensión normal; y el choque térmico puede agrietar un MLCC grande o un chip cerámico (el mismo mecanismo del capítulo 3), así que chorros cortos y nunca sobre algo que ya está muy caliente.

### La cámara térmica y la emisividad

Una cámara térmica (o una sonda que se acopla al móvil) da la imagen entera de una vez y es el instrumento más rápido para encontrar un punto caliente. Pero no mide temperatura: mide la **radiación infrarroja** que le llega, y la convierte en temperatura suponiendo cuánto emite la superficie. Esa propiedad es la **emisividad** ε, entre 0 y 1: la fracción de la radiación de un cuerpo negro a la misma temperatura que emite la superficie. La máscara de soldadura, el plástico y la cerámica están cerca de 0,9; el metal brillante (el estaño, la pestaña de cobre niquelado de un regulador, un blindaje) puede estar por debajo de 0,1. Y lo que no emite, refleja: una superficie metálica brillante muestra sobre todo la temperatura de lo que tiene delante, que suele ser la habitación (o tu cara).

Una estimación con la ley de Stefan-Boltzmann (la potencia radiada es proporcional a `ε·T⁴`, con T en kelvin), para una pestaña a 80 °C en una habitación a 25 °C, vista por una cámara ajustada a ε = 0,95:

```python
SIGMA = 5.670e-8                           # W/(m²·K⁴), constante de Stefan-Boltzmann

def kelvin(c):
    return c + 273.15

def temperatura_aparente(t_real, eps_real, t_amb, eps_camara=0.95):
    """Lo que marca la cámara: emisión propia más el ambiente reflejado."""
    w = eps_real * SIGMA * kelvin(t_real) ** 4 + (1 - eps_real) * SIGMA * kelvin(t_amb) ** 4
    t4 = (w - (1 - eps_camara) * SIGMA * kelvin(t_amb) ** 4) / (eps_camara * SIGMA)
    return t4 ** 0.25 - 273.15

for eps in (0.95, 0.5, 0.1):
    print(eps, round(temperatura_aparente(80, eps, 25), 1))
```

```text
0.95 80.0
0.5 57.3
0.1 32.3
```

La pestaña está a 80 °C y la cámara marca 32 °C. Es una aproximación (las cámaras miden solo en una banda del infrarrojo, típicamente de 8 a 14 µm, no en todo el espectro como supone la ley de Stefan-Boltzmann), pero el orden de magnitud es el real: **en metal brillante, la cámara marca de menos, y mucho**. El remedio es tapar el punto con algo de emisividad alta y conocida: un trozo de cinta de poliimida (Kapton) o de cinta de pintor, o una gota de pintura mate. Las cámaras dejan ajustar la emisividad, pero el valor del metal brillante depende tanto del acabado que la cinta es más fiable.

La cámara tiene otra limitación: su **resolución**. Una cámara de 160 × 120 píxeles que ve una placa de 10 cm de ancho asigna unos 0,6 mm a cada píxel; un 0402 ocupa un par de píxeles y su temperatura se promedia con la de su entorno. Acércate, o usa la cámara para encontrar la zona y el alcohol para el componente.

## Inyectar señal

Seguir una señal es medirla en puntos sucesivos de la cadena; inyectarla es **sustituir** un bloque por algo que sabes que está bien y ver si lo que hay detrás funciona. Es la sustitución como medida del capítulo 12, sin desoldar nada. Tres usos típicos:

- **En audio y en cualquier cadena analógica**: el generador de funciones entra por un punto intermedio (1 kHz, con la amplitud que debería tener la señal ahí) y se escucha la salida o se mira con el osciloscopio. Si suena bien, todo lo que hay detrás del punto de inyección está sano.
- **Un reloj externo**: un microcontrolador que no arranca porque su cristal no oscila (o porque unos fusibles mal escritos piden un cristal que no está) revive si el generador mete una onda cuadrada en XTAL1. El capítulo 20 lo usa para recuperar un ATmega «muerto» por los fusibles.
- **Una señal de control a mano**: abrir un lazo (capítulo 12) es justo esto. En el buck de *Diseño de placas*, el PWM llega por un conector, y meterlo con el generador en vez de con el ATmega separa el firmware de la etapa de potencia.

Inyectar sin estropear lo que hay alrededor tiene dos reglas. La primera, **no cambiar la polarización** del punto: casi todos los nudos de una cadena analógica tienen una tensión continua de trabajo (la mitad de la alimentación en un amplificador de un solo raíl, capítulo 16 de *Electrónica analógica*), y el generador, con su salida de 50 Ω referida a masa, la arrastraría. Se inyecta a través de un condensador, que solo deja pasar la variación. Con 100 nF y un nudo de 10 kΩ, el corte del filtro paso alto que forman queda muy por debajo de la banda de audio:

```python
import math
print(round(1 / (2 * math.pi * 10e3 * 100e-9)), "Hz")  # => 159 Hz
```

La segunda, **limitar la corriente**: si el punto está dentro de un chip o el generador se deja en una amplitud excesiva, una resistencia en serie de 1 kΩ evita que el generador fuerce la patilla por encima de la alimentación del chip a través de sus diodos de protección. Y la amplitud, la que tendría la señal en ese punto, nunca más.

## El medidor de ESR

Los electrolíticos de aluminio son la pieza que más falla en las fuentes y en casi todo lo que se calienta (capítulos 3 y 7): el electrolito se evapora poco a poco y la **resistencia serie equivalente** (ESR) sube. Un electrolítico seco puede conservar casi toda su capacidad (el polímetro en modo capacidad lo da por bueno) y tener una ESR diez o cien veces mayor, que es lo que importa en un filtro: el rizado de una fuente conmutada es la corriente de rizado por la ESR (capítulo 12 de *Electrónica de potencia*). Y un condensador no se puede medir dentro del circuito con el polímetro: todo lo que tiene en paralelo cambia la lectura.

El medidor de ESR resuelve las dos cosas con un truco. Mete en el condensador una señal alterna **pequeña** y **de alta frecuencia**, y mide la tensión que aparece:

- **De alta frecuencia**, del orden de 100 kHz, porque ahí la reactancia de un electrolítico de decenas de microfaradios o más es despreciable (`1/(2π·100 kHz·100 µF)` = 16 mΩ) y lo que queda es su ESR. Por debajo de unos pocos microfaradios ya no: lo que se mide es la reactancia. Los fabricantes suelen dar la ESR a esas frecuencias, según el manual del medidor ESR70 de Peak Electronic Design, que mide con unos 50 kHz; el de un diseño clásico de kit, el *Blue ESR*, habla de una frecuencia equivalente de unos 100 kHz.
- **Pequeña**, por debajo de 100 mV, porque así ninguna unión PN de lo que hay en paralelo (diodos, transistores, los diodos de protección de los chips) llega a conducir, y el condensador se puede medir **sin desoldarlo**. El manual del *Blue ESR* lo dice así: menos de 100 mV de prueba, que no polarizan en directa diodos ni transistores; el ESR70 da ±40 mV de pico a fondo de escala.

Para ver cuánto importa cada una de las dos condiciones, una simulación en ngspice de un medidor de ESR sencillo: una senoidal de 100 kHz y 100 mV de pico en vacío, con 10 Ω de resistencia de salida. El medidor solo mide la amplitud de la tensión en el condensador y la convierte en ohmios como si fuera una resistencia (`R = 10·V/(V_vacío − V)`). Los modelos del libro, idénticos a los de *Electrónica de potencia*:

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

Cinco casos: el electrolítico de 100 µF sano, con la ESR de 0,13 Ω que el capítulo 11 de *Diseño de placas* usa para el C3 del buck y 5 nH de inductancia (una hipótesis); el mismo, seco, con 3 Ω; un cerámico de 1 µF; un electrolítico casi abierto (100 Ω de ESR) con un diodo en paralelo, como lo tendría en una placa; y ese mismo caso con una señal de prueba de 2 V de pico, veinte veces mayor:

```spice
Medidor de ESR simulado: 100 kHz, 100 mV de pico en vacío, 10 ohmios de salida
.include potencia.lib
.param vs=0.1 rs=10
* 1) electrolítico sano: 100 uF, ESR 0,13 ohm, ESL 5 nH
V1 s1 0 sin(0 {vs} 100k)
R1 s1 d1 {rs}
C1 d1 e1 100u
RE1 e1 l1 0.13
LE1 l1 0 5n
* 2) el mismo, seco: ESR 3 ohm
V2 s2 0 sin(0 {vs} 100k)
R2 s2 d2 {rs}
C2 d2 e2 100u
RE2 e2 l2 3
LE2 l2 0 5n
* 3) cerámico de 1 uF: lo que se lee es su reactancia
V3 s3 0 sin(0 {vs} 100k)
R3 s3 d3 {rs}
C3 d3 e3 1u
RE3 e3 0 10m
* 4) electrolítico casi abierto (ESR 100 ohm) con un diodo en paralelo, a 100 mV
V4 s4 0 sin(0 {vs} 100k)
R4 s4 d4 {rs}
C4 d4 e4 100u
RE4 e4 0 100
D4 d4 0 D1N4148
* 5) lo mismo con una señal de prueba de 2 V de pico
V5 s5 0 sin(0 2 100k)
R5 s5 d5 {rs}
C5 d5 e5 100u
RE5 e5 0 100
D5 d5 0 D1N4148
.control
tran 10n 5m 4.98m 10n
meas tran p1 pp v(d1) from=4.98m to=5m
meas tran p2 pp v(d2) from=4.98m to=5m
meas tran p3 pp v(d3) from=4.98m to=5m
meas tran p4 pp v(d4) from=4.98m to=5m
meas tran p5 pp v(d5) from=4.98m to=5m
let r1 = 10*p1/(0.2-p1)
let r2 = 10*p2/(0.2-p2)
let r3 = 10*p3/(0.2-p3)
let r4 = 10*p4/(0.2-p4)
let r5 = 10*p5/(4-p5)
print r1  $ => 0,131 Ω ±2 %
print r2  $ => 3,00 Ω
print r3  $ => 1,86 Ω
print r4  $ => 100 Ω
print r5  $ => 21,1 Ω ±2 %
.endc
.end
```

El sano da 0,131 Ω (su ESR: lo que queda de reactancia apenas suma) y el seco, 3,00 Ω: la diferencia es de veinte veces, imposible de confundir. El cerámico de 1 µF marca 1,86 Ω, que no es su ESR (10 mΩ) sino su reactancia a 100 kHz (1,59 Ω) leída como si fuera una resistencia: con condensadores pequeños, el medidor de ESR no sirve. Y el diodo en paralelo no molesta con 100 mV (el condensador casi abierto da sus 100 Ω), pero con 2 V conduce en cada semiperiodo y la lectura baja a 21 Ω: un condensador inservible parecería solo regular. Esa es la razón de la amplitud pequeña.

![Gráfica en escalas logarítmicas del módulo de la impedancia frente a la frecuencia, de 100 Hz a 10 MHz y de 1 mΩ a 10 kΩ. Tres curvas: el electrolítico de 100 µF sano (ESR 0,13 Ω y 5 nH) baja con pendiente de −20 dB por década hasta unos 10 kHz, se aplana en 0,13 Ω y vuelve a subir por encima de unos 4 MHz por la inductancia; el mismo seco (ESR 3 Ω) se aplana antes, hacia 500 Hz, en 3 Ω; el cerámico de 1 µF baja como 1/(2πfC), a 100 kHz vale 1,6 Ω y sigue bajando hasta su resonancia, hacia 5 MHz, donde marca su ESR de 10 mΩ. Una línea vertical marca 100 kHz, la frecuencia del medidor de ESR: ahí el electrolítico sano y el seco están en su meseta, separados veinte veces, y el cerámico todavía está en su tramo capacitivo.](figures/13-esr-impedance.svg "Por qué el medidor de ESR mide a 100 kHz: ahí un electrolítico grande ya solo es su ESR")

Antes de medir, **descarga** el condensador (un electrolítico de una fuente puede guardar carga durante horas tras apagarla) y, si es grande, a través de una resistencia, no con un destornillador: un cortocircuito directo puede soldar las puntas y dañar el condensador. Y una tensión residual en el condensador puede dañar el propio medidor: mira qué admite el tuyo en su manual.

## El osciloscopio en modo diagnóstico

Para medir una señal que ya conoces, el osciloscopio se usa en su modo normal. Para diagnosticar, hay funciones que se usan poco y que son justo las que encuentran lo raro:

- **Disparo único** (*single*): captura una vez y se para. Es la forma de ver lo que pasa al conectar la alimentación (el pico de AVCC del capítulo 24 de *Diseño de placas*), el arranque de un regulador o el pulso de reset.
- **Disparo por anchura de pulso o por pulso enano** (*runt*): dispara solo con los pulsos más cortos (o más largos) que un valor, o con los que no llegan al nivel lógico. Un *glitch* de 50 ns en una línea de reloj que aparece una vez por segundo es invisible con el disparo por flanco y salta en cuanto se dispara por anchura.
- **Persistencia infinita**: superpone todas las capturas. Una señal sana dibuja una traza fina; si una vez de cada mil la señal se va, queda pintado. Es la herramienta para las averías intermitentes.
- **Modo XY**: un canal en el eje horizontal y otro en el vertical. Con una resistencia de medida, es un trazador de curvas (capítulo 15).
- **La FFT**: el espectro de una señal. Un zumbido en un audio que sale en la FFT a 50 Hz y sus armónicos impares es una cosa (masa, capítulo 21); a la frecuencia de una fuente conmutada, otra.
- **El modo *roll***: la traza avanza en tiempo real como un registrador. Para fenómenos lentos, como una tensión que cae poco a poco con la temperatura o una batería que se descarga.

Y una regla que se olvida al diagnosticar: la pinza de masa de la sonda está unida a la tierra de la instalación a través del osciloscopio. En un circuito de baja tensión alimentado por la fuente de laboratorio, si la pinza toca un punto que no es la masa del circuito, cortocircuita ese punto a masa. En el buck de *Diseño de placas*, la pestaña del MOSFET es el nodo de conmutación: la masa, siempre en los puntos de masa. Para el rizado, el muelle de masa corto del capítulo 25 de *Diseño de placas*.

## El analizador lógico

Cuando la avería es de comunicaciones (un sensor I2C que no contesta, una UART que da basura, un SPI que lee siempre 0xFF), el osciloscopio de dos canales se queda corto: hacen falta muchos canales, capturas largas y, sobre todo, que alguien **decodifique** los bits. Eso es el analizador lógico (capítulo 19 de *Electrónica digital*): captura niveles lógicos, no tensiones, y traduce los flancos a bytes de cada protocolo, con su ACK o su NACK.

Lo que encuentra de un vistazo y el osciloscopio no: un dispositivo I2C que responde NACK porque su dirección es otra (el bit de lectura/escritura contado dos veces es un error clásico), una trama SPI con el modo de reloj equivocado, un byte que el firmware manda dos veces, o una UART a otra velocidad. Con la avería del capítulo 24 de *Diseño de placas*, en la que el ATmega seguía a 1 MHz con un programa compilado para 16 MHz, el analizador mide la anchura de un bit:

```python
print(round(1e6 / 9600, 1), "µs por bit a 9600 baudios")  # => 104.2 µs por bit a 9600 baudios
print(round(1e6 / 601), "µs por bit a 601 baudios")  # => 1664 µs por bit a 601 baudios
```

Un bit de 1,66 ms en vez de 104 µs: dieciséis veces más largo. El diagnóstico sale solo, sin pensar en fusibles: el reloj del chip es dieciséis veces más lento de lo que el programa cree.

Lo que el analizador **no** ve: los niveles analógicos. Una línea I2C con un *pull-up* demasiado débil, cuyos flancos de subida tardan tanto que el receptor lee mal, sale en el analizador como bits erróneos sin más explicación; el osciloscopio enseña el flanco lento y la causa. Por eso los dos instrumentos se complementan: el analizador dice **qué** se dijo y el osciloscopio, **cómo** sonaba.

## En la mesa

Necesitas la fuente de laboratorio con límite de corriente, el polímetro con resolución de 0,1 mV (o mejor, 10 µV), alcohol isopropílico y un pincel, y, si lo tienes, un medidor de ESR. Como placa de pruebas sirve la del ATmega328P de *Diseño de placas* sin el chip, o una placa de prototipos de tiras de cobre con unas pistas largas.

1. **El corto sembrado.** En la placa de tiras, monta una tira de unos 10 cm como raíl, con tres ramas de cable rígido y un condensador al final de cada una. Pon un trozo de cable entre el extremo de una rama y la tira de masa: es el cortocircuito. Calcula antes la caída esperada con la resistencia de tu tira (mide su ancho y usa los 0,49 mΩ por cuadro) y apúntala.
2. Fuente a 0,3 V y 0,5 A, conectada al principio del raíl. Anota la tensión que marca en CC y calcula la resistencia del corto.
3. Con la punta negra en el punto de inyección, mide en cada unión y al final de cada rama. Comprueba que la rama del corto es la única donde la lectura sigue creciendo.
4. **El alcohol.** Sustituye el cable del corto por una resistencia de 0,22 Ω y 1 W, pinta la zona con una capa fina de alcohol (sin alimentar), alimenta con 1,5 A y mira dónde se seca primero. Desconecta en cuanto lo veas.
5. **La ESR.** Si tienes medidor de ESR, mide los electrolíticos de cualquier placa vieja sin desoldarlos, y después uno nuevo del mismo valor. Mide también un cerámico de 1 µF y comprueba que lo que marca se parece a su reactancia a la frecuencia de tu medidor.

Lo que debes ver: una caída que solo crece hacia el corto, del orden de lo calculado (la tira de cobre de una placa de prototipos suele ser más gruesa que 35 µm, así que menos milivoltios); la resistencia de 0,22 Ω disipando unos 0,5 W, que seca el alcohol en segundos; y los electrolíticos viejos con más ESR que el nuevo, a veces mucha más.

## Avería

Una placa de baja tensión con un regulador lineal en encapsulado TO-220 se apaga a los pocos minutos de funcionar y vuelve a arrancar al rato. Su dueño ha mirado con una cámara térmica (ajustada a ε = 0,95) y te dice que «el regulador está a 39 °C, así que no es el calor». La pestaña del regulador es de metal niquelado brillante. Al poner un trozo de cinta de poliimida sobre la pestaña y volver a mirar con la cámara, en el mismo punto de funcionamiento, la imagen marca 118 °C.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La primera lectura estaba equivocada por la emisividad. El metal brillante emite poco y refleja mucho: la cámara, ajustada a 0,95, veía sobre todo la habitación reflejada. Con la estimación de la ley de Stefan-Boltzmann del capítulo, una pestaña a unos 118 °C con una emisividad de 0,1 en una habitación a 25 °C marcaría una temperatura aparente de unos 39 °C:

```python
SIGMA = 5.670e-8

def aparente(t_real, eps_real, t_amb, eps_camara=0.95):
    k = 273.15
    w = eps_real * SIGMA * (t_real + k) ** 4 + (1 - eps_real) * SIGMA * (t_amb + k) ** 4
    return ((w - (1 - eps_camara) * SIGMA * (t_amb + k) ** 4) / (eps_camara * SIGMA)) ** 0.25 - k

print(round(aparente(118, 0.1, 25)))  # => 39
```

La cinta tiene una emisividad alta, del orden de la que supone la cámara, y su lectura es la buena: 118 °C en la pestaña. La unión está aún más caliente (la diferencia es la potencia por la resistencia térmica unión-cápsula, capítulo 2 de *Electrónica de potencia*). Un regulador lineal se protege con un **apagado térmico** que corta la salida al pasar de una temperatura interna y la recupera al enfriarse: el síntoma de apagarse y volver a arrancar es el de esa protección actuando.

La causa, por tanto, es que el regulador disipa demasiado para su disipador: `(V_entrada − V_salida)·I`. Las preguntas siguientes del ciclo son por qué: ¿la placa consume más de lo previsto (y entonces hay algo detrás que tira de más), la tensión de entrada es mayor de la de diseño (un adaptador cambiado), o el disipador no hace contacto (sin pasta térmica, un tornillo flojo)? La corriente de la salida y la tensión de entrada, medidas con el polímetro, discriminan entre las tres.
</details>

## Resumen

- La fuente con límite de corriente, en modo CC, mide la resistencia de la carga (tensión entre límite): decenas de miliohmios son un corto metálico; cientos, un chip o un MLCC agrietado; varios ohmios, una carga excesiva.
- El cortocircuito se encuentra siguiendo la caída de tensión en el cobre: con la fuente limitada y a poca tensión, la caída solo crece en el camino de la corriente; una rama sin corriente queda a la tensión de su unión. Puntas de medida aparte de los cables de la fuente y siempre en el mismo raíl.
- El calor localiza el componente: nunca con el dedo; con alcohol isopropílico, que se seca primero sobre el punto caliente (inflamable: poca cantidad y sin llama); con espray de frío, que además encuentra las averías intermitentes térmicas.
- La cámara térmica mide radiación, no temperatura: en metal brillante (ε ≈ 0,1) marca de menos, decenas de grados. Cinta de poliimida o pintura mate sobre el punto.
- Inyectar una señal sustituye un bloque por algo que se sabe bueno: a través de un condensador (sin cambiar la polarización) y con una resistencia en serie.
- El medidor de ESR mide con una señal de unos 50–100 kHz, donde un electrolítico grande solo es su ESR, y de menos de 100 mV, para que las uniones PN en paralelo no conduzcan y se pueda medir en placa. No sirve para condensadores de pocos microfaradios.
- El osciloscopio diagnostica con el disparo único, por anchura de pulso o por pulso enano, la persistencia infinita, el modo XY, la FFT y el modo *roll*. El analizador lógico dice qué bytes se dijeron; el osciloscopio, cómo eran los flancos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La fuente, con el límite en 1 A, marca 0,35 V sobre el raíl de 5 V de una placa sin alimentar. ¿Qué resistencia tiene el corto, cuánta potencia disipa y qué tipo de avería sugiere? ¿Por qué no conviene subir el límite a 3 A para «calentarlo más»?</summary>

```python
v, i = 0.35, 1.0
print(round(v / i * 1000), "mΩ")  # => 350 mΩ
print(round(v * i, 2), "W")  # => 0.35 W
print(round(3 * v / i, 2), "V con 3 A")  # => 1.05 V con 3 A
```

350 mΩ es demasiado para un puente de estaño o una pista tocando otra (miliohmios) y poco para una carga normal: suena a un chip en corto o a un MLCC agrietado que conduce por la grieta. Disipa 0,35 W, que el alcohol isopropílico ya enseña en un 0603 o en un chip pequeño.

Con 3 A, la tensión del corto subiría a 1,05 V (si su resistencia no cambia) y la potencia, a 3,15 W. A 1 V empiezan a conducir las uniones PN de los demás chips del raíl, así que la corriente ya no va solo al corto y la búsqueda se confunde; y 3 W en un punto pequeño pueden quemar el laminado o levantar el pad, convirtiendo una avería que se arregla en otra que no. Se sube la corriente poco a poco, mirando la tensión de la fuente, y se para en cuanto el alcohol o la cámara enseñan el punto.
</details>

<details class="ej" markdown="1">
<summary>2. Un medidor de ESR marca 0,9 Ω en un electrolítico de 470 µF y 16 V de la salida de una fuente conmutada de 12 V. Otro idéntico y nuevo marca 0,05 Ω. ¿Qué rizado añade el condensador viejo, si la corriente de rizado de la bobina es de 0,4 A pico a pico? ¿Se puede fiar uno de la lectura sin desoldarlo?</summary>

El rizado que causa la ESR es la corriente de rizado por la ESR (capítulo 12 de *Electrónica de potencia*):

```python
di = 0.4
print(round(di * 0.9 * 1000), "mV con el viejo")  # => 360 mV con el viejo
print(round(di * 0.05 * 1000), "mV con el nuevo")  # => 20 mV con el nuevo
```

360 mV de rizado frente a 20: dieciocho veces más, y una salida de 12 V con un rizado del 3 % puede reiniciar lo que alimenta. Además, la ESR alta calienta el condensador (`I_rms²·ESR`), que se seca más deprisa: el fallo se acelera solo.

La lectura en placa es fiable por dos razones. A la frecuencia del medidor, la reactancia de 470 µF es de milésimas de ohmio, así que lo que se lee es la ESR. Y con una señal de menos de 100 mV, nada de lo que el condensador tenga en paralelo (los diodos del convertidor, la carga) conduce. Lo único que puede engañar es otro condensador grande en paralelo, que bajaría la lectura: si el viejo marca 0,9 Ω con otro en paralelo, el viejo solo estaría aún peor. Para confirmarlo, compáralo con la misma medida en una placa buena (capítulo 15).
</details>

<details class="ej" markdown="1">
<summary>3. Un amplificador de auriculares alimentado por USB no suena por el canal izquierdo. El derecho va bien. Tienes un generador de funciones y un osciloscopio. Diseña el diagnóstico con inyección de señal.</summary>

La cadena de cada canal es entrada, condensador de acoplo, control de volumen, etapa amplificadora, condensador de salida y conector. Que el derecho funcione da una referencia en cada punto: lo que mida el derecho es lo que debería medir el izquierdo (la comparación del capítulo 15).

Primero, sin inyectar nada, la polarización de la etapa del canal izquierdo con el polímetro: si su salida en continua no está donde la del derecho (por ejemplo, la mitad de la alimentación en un amplificador de un solo raíl), la avería está en la etapa y no hace falta seguir con señal.

Si la continua es igual, se divide en mitades inyectando señal: 1 kHz con una amplitud de unos 100 mV (la de una salida de línea con el volumen a medias), a través de un condensador de 1 µF y una resistencia de 1 kΩ, en la entrada de la etapa amplificadora (después del volumen). Con el osciloscopio en la salida del conector (con una carga de 32 Ω que haga de auricular):

- Si sale la señal amplificada, la etapa y lo que hay detrás están bien: la avería está delante (condensador de acoplo de la entrada, potenciómetro con la pista izquierda rota, el conector de entrada).
- Si no sale, se mueve el osciloscopio hacia atrás: la salida de la etapa antes del condensador de salida. Si ahí hay señal y en el conector no, es el condensador de salida (abierto, o seco: con el medidor de ESR) o el propio conector.

Cada medida tiene su predicción hecha antes con el canal sano. El capítulo 21 vuelve sobre las averías típicas de esta cadena.
</details>
