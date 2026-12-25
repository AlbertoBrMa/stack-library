# Pasivos de potencia

En un esquema, una bobina es un muelle dibujado y un condensador son dos rayas. En un convertidor, la bobina de 100 µH es el componente más grande de la placa, el que decide hasta cuánta corriente se puede pedir y el que zumba cuando algo va mal; el condensador de salida es el que se hincha y se seca al cabo de unos años, y el motivo más habitual por el que una fuente conmutada de un aparato viejo deja de funcionar. Los conmutados del capítulo 1 funcionan porque la bobina y el condensador guardan energía y la devuelven sin disiparla; en la práctica, la disipan un poco, y a veces mucho.

Este capítulo trata de los componentes pasivos reales de un circuito de potencia. Verás por qué una bobina de potencia tiene un núcleo y qué pasa cuando se **satura**, qué pérdidas tiene y cómo se leen sus dos corrientes nominales; y por qué un condensador real es en realidad un condensador, una resistencia y una bobina en serie, cuánto se calienta con la corriente de rizado, cuánta capacidad pierde un cerámico con tensión y cuánto vive un electrolítico. En la mesa medirás la **ESR** de un electrolítico con el generador y el osciloscopio.

## La bobina de potencia guarda energía en el núcleo

Una bobina guarda energía en su campo magnético, `E = ½·L·I²` (capítulo 15 de *Circuitos*). En un buck, en cada ciclo la bobina toma energía de la entrada mientras el MOSFET conduce y la entrega a la salida mientras conduce el diodo: es un depósito que se llena y se vacía cien mil veces por segundo.

Para conseguir muchos microhenrios en poco espacio, el hilo se enrolla alrededor de un **núcleo** de material magnético. El núcleo concentra el campo: su permeabilidad, cientos o miles de veces la del aire, multiplica la inductancia de las mismas espiras. Los materiales habituales:

- **Ferrita**: una cerámica de óxidos de hierro con manganeso y zinc (o níquel y zinc). Pierde poco a alta frecuencia, por eso domina en los convertidores de 50 kHz a unos MHz. Se satura con poca densidad de flujo, del orden de 0,3–0,5 T según el material y la temperatura.
- **Polvo de hierro y aleaciones en polvo**: partículas metálicas aisladas entre sí. Se saturan más tarde y de forma más suave, pero pierden más en el núcleo a alta frecuencia.
- **Acero laminado**: el de los transformadores de red de 50 Hz. A 100 kHz sería inservible por las corrientes que se inducen en el propio metal.

Un detalle contraintuitivo: casi toda la energía de una bobina de potencia de ferrita no se guarda en la ferrita, sino en un pequeño **entrehierro**, un hueco de aire de décimas de milímetro en el núcleo. La ferrita sola tendría tanta permeabilidad que se saturaría con una corriente minúscula; el entrehierro baja la permeabilidad efectiva, retrasa la saturación y es donde se almacena la energía. Las bobinas de potencia blindadas, como las SRR1260 de Bourns o las WE-PD de Würth, lo llevan dentro de su núcleo cerrado.

## La saturación

Un núcleo solo puede concentrar el campo hasta cierto punto. Al acercarse a su **densidad de flujo de saturación**, los dominios magnéticos del material ya están todos alineados y la permeabilidad se hunde hacia la del aire. Para el circuito, la inductancia **cae**: la bobina deja de oponerse a los cambios de corriente.

Eso es grave en un convertidor, porque la corriente en una bobina sube con una pendiente `di/dt = V/L`. Si L cae a la décima parte, la pendiente se multiplica por diez: la corriente se dispara en microsegundos, el MOSFET la conduce entera y se destruye, o salta la protección por corriente (capítulo 20). Para verlo, el banco más sencillo: 12 V aplicados a la bobina durante 50 µs, con un Schottky para que la corriente tenga por dónde seguir cuando se abre el interruptor.

![Esquema eléctrico del banco de saturación. Una fuente de 12 V alimenta, a través de un interruptor que se cierra durante 50 µs, el nudo x. Del nudo x baja la bobina L de 100 µH hasta masa y, en paralelo, el diodo Schottky DSS34, con el ánodo en masa y el cátodo en x, para dar paso a la corriente de la bobina cuando el interruptor se abre.](figures/04-saturation-test.svg "Aplicar 12 V a la bobina durante 50 µs: la corriente debería subir en rampa")

La bobina que se satura es un subcircuito de este capítulo: un integrador (el condensador de 1 F) calcula el flujo como la integral de la tensión, y una fuente de comportamiento da la corriente que corresponde a ese flujo, con una curva que se curva a partir de cierto flujo. Está ajustada para imitar una bobina de 100 µH que pierde un 10 % de su inductancia hacia los 3 A, del orden de la corriente de saturación de la WE-PD 7447709101 de Würth (3,1 A al 10 %, según su hoja). Al lado, una bobina ideal de 100 µH:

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
Saturacion: 12 V durante 50 us en una bobina que se satura y en una ideal
.include potencia.lib
* Bobina que se satura: phi = integral de v(a,b); i = phi/L0 * (1 + (phi/phis)^6)
.subckt LSAT a b params: l0=100u phis=610u
G1 0 phi a b 1
C1 phi 0 1
R1 phi 0 1e9
B1 a b I = v(phi)/{l0}*(1 + (abs(v(phi))/{phis})**6)
.ends LSAT
Vent vent 0 12
Vc c 0 PULSE(0 5 1u 10n 10n 50u 200u)
S1 vent x c 0 SWIDEAL
X1 x 0 LSAT
D1 0 x DSS34
Vent2 vent2 0 12
S2 vent2 x2 c 0 SWIDEAL
L2 x2 0 100u
D2 0 x2 DSS34
.control
tran 10n 51u 0 10n
let il = -i(Vent)
let il2 = -i(Vent2)
meas tran i20 find il at=21u
meas tran i40 find il at=41u
meas tran i50 find il at=51u
meas tran ideal50 find il2 at=51u
print i20  $ => 2,40 A
print i40  $ => 5,91 A
print i50  $ => 11,3 A
print ideal50  $ => 5,99 A
.endc
.end
```

Los primeros 20 µs, las dos bobinas son iguales: 2,4 A, la rampa de `12 V/100 µH = 0,12 A/µs`. A los 40 µs, la que se satura ya lleva 5,9 A en lugar de 4,8; a los 50 µs, **11,3 A**, casi el doble que la ideal, y subiendo cada vez más deprisa. Con un osciloscopio y una sonda de corriente, la saturación se reconoce por esa forma: la rampa recta que de pronto se curva hacia arriba.

Las hojas de datos dan dos corrientes, y conviene no confundirlas:

| | Corriente de saturación (I_sat) | Corriente nominal (I_rms, I_R) |
|---|---|---|
| Qué la limita | el núcleo: la inductancia cae un porcentaje | el calor: el hilo y el núcleo se calientan un número de grados |
| Cómo se define | L baja un 10 %, un 20 % o un 30 % (cada fabricante, el suyo) | subida de 40 °C, normalmente |
| Qué corriente comparar | el **pico** de corriente | el **valor eficaz** |
| Si se supera | la corriente se dispara en el mismo ciclo | la bobina se calienta en minutos |

Para las dos bobinas de 100 µH del ejemplo, según sus hojas: la Bourns SRR1260-101M da 1,7 A de I_rms y 1,7 A de I_sat (típica), con una resistencia de hilo de 180 mΩ como mucho; la Würth WE-PD 7447709101 da 2,5 A de I_R (con 40 °C de subida), 3,1 A de saturación al 10 % y 3,8 A al 30 %, con 100 mΩ típicos. Mismo valor, mismo tamaño aproximado de 12 × 12 mm, y una aguanta casi el doble que la otra antes de saturarse. En el buck de referencia, con 1 A de media y un rizado de 0,31 A pico a pico, el pico es de unos 1,16 A: las dos sirven, con distinto margen.

## Las pérdidas de una bobina

Una bobina real pierde energía por tres caminos:

1. **El cobre en continua**: la resistencia del hilo (DCR, de *DC resistance*), con `P = I_rms²·DCR`. Es la que mejor se calcula.
2. **El cobre en alterna**: a alta frecuencia, la corriente se concentra en la superficie del conductor (el **efecto pelicular**), y el hilo conduce como si fuera más delgado. La profundidad a la que la densidad de corriente cae a un 37 % es, para el cobre, de unos `66/√f` milímetros (con f en hercios):

```python
import math

def profundidad_pelicular_mm(f):
    """Profundidad pelicular en el cobre a temperatura ambiente, en mm."""
    return 66 / math.sqrt(f)

print(round(profundidad_pelicular_mm(50), 1))  # => 9.3
print(round(profundidad_pelicular_mm(100e3), 2))  # => 0.21
```

   A 100 kHz, la corriente apenas penetra 0,2 mm. Por suerte, en un buck la corriente de la bobina es casi continua: solo el rizado (0,31 A pico a pico) es alterna, y la pérdida extra es pequeña. En un transformador de un convertidor aislado (capítulo 15), donde toda la corriente es alterna, importa mucho, y por eso se usa hilo de Litz (muchos hilos finos aislados y trenzados).

3. **El núcleo**: cada vez que el campo magnético sube y baja, el material pierde algo de energía (por histéresis y por corrientes inducidas en el propio núcleo). Depende de cuánto varía el flujo, no de su valor medio: en un buck, del **rizado** de corriente. La forma empírica más usada es la ecuación de Steinmetz, `P = k·f^α·B^β`, con α entre 1 y 2 y β entre 2 y 3 según el material; los coeficientes los da el fabricante del núcleo, o una curva de pérdidas frente a la densidad de flujo. La hoja de la SRR1260 da un atajo: un «factor K» con el que la densidad de flujo pico a pico, en gauss, es `K·L(µH)·ΔI`:

```python
K, L_UH = 14, 100                          # SRR1260-101M, según su hoja
delta_i = 0.31                             # rizado del buck de referencia, A pico a pico
b_pp_gauss = K * L_UH * delta_i
print(round(b_pp_gauss), "G =", round(b_pp_gauss / 1e4 * 1e3), "mT pico a pico")  # => 434 G = 43 mT pico a pico
# Con β = 2,5, doblar el rizado multiplica las pérdidas del núcleo por:
print(round(2 ** 2.5, 1))  # => 5.7
```

   Con esa densidad, la curva de pérdidas del núcleo de la hoja da los milivatios. Lo importante es la forma: con β entre 2 y 3, **doblar el rizado multiplica las pérdidas del núcleo por cuatro a ocho**. Por eso una bobina más pequeña (más rizado) puede calentarse más aunque lleve la misma corriente media.

Las pérdidas en el cobre del buck de referencia, con las dos bobinas de antes y con la del diseño de referencia (50 mΩ, una bobina algo mayor, que el capítulo 14 elige):

```python
def i_rms_triangular(i_media, delta_i):
    """Valor eficaz de una corriente continua con un rizado triangular encima."""
    return math.sqrt(i_media ** 2 + delta_i ** 2 / 12)

i_rms = i_rms_triangular(1.0, 0.31)
print(round(i_rms, 4))  # => 1.004
for nombre, dcr in (("SRR1260-101M", 0.180), ("WE-PD 7447709101", 0.100), ("referencia", 0.050)):
    print(f"{nombre}: {i_rms ** 2 * dcr * 1000:.0f} mW")
```

```text
SRR1260-101M: 181 mW
WE-PD 7447709101: 101 mW
referencia: 50 mW
```

En un convertidor de 5 W, 181 mW son casi un 4 % de rendimiento: la DCR de la bobina es una de las primeras cifras que se miran al elegirla.

## El condensador real: C, ESR y ESL

Un condensador real no es solo una capacidad. Las placas y los terminales tienen resistencia, el dieléctrico pierde algo de energía en cada ciclo, y la corriente recorre un camino que tiene inductancia. Se modela con tres elementos en serie, más una resistencia de fuga en paralelo con la capacidad:

![Esquema del modelo de un condensador real. Entre el terminal positivo y el negativo hay, en serie, la capacidad C, la resistencia serie equivalente ESR y la inductancia serie equivalente ESL. En paralelo con la capacidad C hay una resistencia de fuga, R fuga.](figures/04-real-capacitor.svg "El condensador real: capacidad, ESR, ESL y una resistencia de fuga")

- La **ESR** (resistencia serie equivalente) agrupa todas las pérdidas. Es la que calienta el condensador con la corriente de rizado y la que añade rizado de tensión en la salida de un convertidor (`ΔV ≈ ΔI·ESR`).
- La **ESL** (inductancia serie equivalente), de unos pocos nanohenrios en un condensador de patillas y menos de uno en un cerámico pequeño, hace que por encima de cierta frecuencia el condensador se comporte como una bobina.
- La **fuga** es la pequeña corriente continua que lo atraviesa. En un electrolítico es de microamperios: la hoja de la serie FR-A de Panasonic la limita a `0,01·C·V` µA o 3 µA, lo que sea mayor, tras dos minutos con la tensión nominal.

La impedancia de un condensador real baja con la frecuencia como la de uno ideal (`1/(2π·f·C)`), hasta que se encuentra con la ESR, que pone un suelo; y por encima de la **resonancia serie** entre C y ESL, sube como la de una bobina. Un electrolítico de 100 µF con 0,3 Ω de ESR (lo que da la hoja de la FR-A para su 100 µF y 16 V, en un encapsulado de 5 × 11 mm, como impedancia a 100 kHz) y un cerámico de 10 µF con 5 mΩ; las ESL, de 10 nH y 1 nH, son valores supuestos, del orden habitual para cada tipo:

```spice
Impedancia de un electrolitico de 100 uF y un ceramico de 10 uF
I1 0 a dc 0 ac 1
C1 a b 100u
R1 b c 0.3
L1 c 0 10n
I2 0 a2 dc 0 ac 1
C2 a2 b2 10u
R2 b2 c2 5m
L2 c2 0 1n
.control
ac dec 100 100 100meg
meas ac e1k find vm(a) at=1k
meas ac e100k find vm(a) at=100k
meas ac eres when vp(a)=0
meas ac c100k find vm(a2) at=100k
meas ac c10meg find vm(a2) at=10meg
print e1k  $ => 1,62
print e100k  $ => 0,300
print eres  $ => 159 k
print c100k  $ => 0,159
print c10meg  $ => 0,0614
.endc
.end
```

Con 1 A de alterna inyectado, la tensión es la impedancia en ohmios. El electrolítico tiene 1,62 Ω a 1 kHz y se queda en 0,3 Ω (su ESR) desde unos 100 kHz; resuena a 159 kHz, y por encima es una bobina. El cerámico, con diez veces menos capacidad, tiene **la mitad de impedancia a 100 kHz** (0,16 Ω) y sigue bajando hasta su resonancia, hacia 1,6 MHz. Por eso en la salida de un convertidor se combinan: el electrolítico pone la capacidad para las variaciones lentas y los cerámicos la impedancia baja a la frecuencia de conmutación y por encima.

## La corriente de rizado

Por un condensador de un convertidor pasa una corriente alterna, el **rizado**, que calienta su ESR: `P = I_rms²·ESR`. Los electrolíticos dan en su hoja una **corriente de rizado nominal**: la FR-A de 100 µF y 16 V aguanta 280 mA eficaces a 100 kHz y 105 °C. Por encima, se calienta más de lo previsto y su vida se acorta (enseguida verás cuánto).

En el buck de referencia, el condensador de salida solo ve el rizado de la bobina; el de entrada, en cambio, ve la corriente pulsante del MOSFET, que es de 1 A mientras conduce y cero el resto del ciclo. Su valor eficaz, para un buck con ciclo de trabajo D, es aproximadamente `I_sal·√(D·(1 − D))`:

```python
d, i_sal, delta_i = 0.43, 1.0, 0.31
i_rms_salida = delta_i / math.sqrt(12)
i_rms_entrada = i_sal * math.sqrt(d * (1 - d))
print(round(i_rms_salida * 1000), "mA eficaces en el condensador de salida")  # => 89 mA eficaces en el condensador de salida
print(round(i_rms_entrada * 1000), "mA eficaces en el condensador de entrada")  # => 495 mA eficaces en el condensador de entrada
print(round(i_rms_entrada ** 2 * 0.3 * 1000), "mW en un electrolítico de 0,3 Ω")  # => 74 mW en un electrolítico de 0,3 Ω
```

El de salida, 89 mA: ningún problema. El de entrada, casi **medio amperio**, casi el doble de lo que aguanta ese electrolítico pequeño. Es un error clásico: el condensador que sufre en un buck es el de **entrada**, no el de salida, y por eso el diseño de referencia lleva ahí 22 µF de cerámico, con una ESR de miliohmios. El capítulo 14 lo calcula con detalle.

## El cerámico pierde capacidad con la tensión

Los condensadores cerámicos multicapa (MLCC) tienen ESR y ESL mínimas, no se secan y son baratísimos. Pero hay dos familias muy distintas:

- **Clase 1** (C0G, también llamada NP0): dieléctrico estable, la capacidad apenas cambia con la temperatura ni con la tensión. Solo existen en valores pequeños, hasta decenas de nanofaradios en tamaños habituales.
- **Clase 2** (X7R, X5R, Y5V…): dieléctricos de titanato de bario, con muchísima más capacidad por volumen, a cambio de que la capacidad dependa de la temperatura, de la tensión continua aplicada y del tiempo. El código EIA dice solo el rango de temperatura y la variación máxima **con la temperatura**: X7R es de −55 a +125 °C con ±15 %; X5R, de −55 a +85 °C con ±15 %.

Lo que el código no dice es lo que pasa con la **tensión continua** (*DC bias*): un cerámico de clase 2 pierde capacidad al aplicarle tensión, y en los encapsulados pequeños, muchísima. Un artículo técnico de Analog Devices (originalmente de Maxim) lo titula sin rodeos: «Temperature and Voltage Variation of Ceramic Capacitors, or Why Your 4.7µF Capacitor Becomes a 0.33µF Capacitor». En sus medidas, un 4,7 µF X5R de 6,3 V en encapsulado 0603, con 5 V aplicados y a 85 °C, se quedaba en unos 0,33 µF: un 93 % menos.

Las consecuencias prácticas, que verás en los capítulos de convertidores:

- **Mira la curva de capacidad frente a tensión** del fabricante (todos los grandes la publican, a menudo en herramientas en su web), no la cifra impresa.
- A igualdad de capacidad, un cerámico de más tensión nominal o de encapsulado más grande pierde menos con la misma tensión.
- Un filtro, o el lazo de control de un convertidor (parte IV), calculado con la capacidad nominal, puede tener en la placa la mitad o menos.

## La vida de un electrolítico

Un electrolítico de aluminio tiene un electrolito líquido que se evapora lentamente a través de su cierre de goma, y más deprisa cuanto más caliente está. Al secarse, la capacidad baja y la ESR sube, lo que lo calienta todavía más con el mismo rizado. Es el componente que más limita la vida de una fuente.

Su hoja da la **duración** (*endurance*) a su temperatura máxima con la tensión y el rizado nominales: para la serie FR-A, 5000 h a 105 °C en el encapsulado de 5 × 11 mm, y hasta 10 000 h en los más grandes, al final de las cuales la capacidad puede haber cambiado hasta un 25 % y el factor de pérdidas, duplicado. Fuera de ese punto, los fabricantes usan una regla empírica derivada de la ley de Arrhenius: **la vida se duplica por cada 10 °C menos**. Es una aproximación (cada fabricante tiene su fórmula, que incluye el rizado y la tensión), pero da los órdenes de magnitud:

```python
def vida_horas(vida_nominal, t_nominal, t_trabajo):
    """Regla de los 10 °C: la vida se duplica por cada 10 °C por debajo de la nominal."""
    return vida_nominal * 2 ** ((t_nominal - t_trabajo) / 10)

for t in (105, 85, 65, 45):
    h = vida_horas(5000, 105, t)
    print(f"{t:3d} °C: {h:7.0f} h = {h / 8760:4.1f} años encendido sin parar")
```

```text
105 °C:    5000 h =  0.6 años encendido sin parar
 85 °C:   20000 h =  2.3 años encendido sin parar
 65 °C:   80000 h =  9.1 años encendido sin parar
 45 °C:  320000 h = 36.5 años encendido sin parar
```

Un electrolítico de 5000 h que trabaja a 65 °C en su interior dura nueve años encendido día y noche; el mismo, junto a un disipador a 85 °C, poco más de dos. La temperatura de su **interior** es la del ambiente más lo que lo calienta su propio rizado: por eso importan la corriente de rizado y no ponerlo pegado al disipador del capítulo 2. Cuando un aparato viejo deja de arrancar, o su fuente silba, el primer sospechoso es un electrolítico seco, a menudo con la tapa abombada.

## En la mesa

Vas a medir la ESR de un electrolítico con el generador de funciones y el osciloscopio. A 100 kHz, la reactancia de 100 µF es de solo 0,016 Ω: la impedancia del condensador es prácticamente su ESR. El generador tiene una resistencia de salida de 50 Ω (capítulo 20 de *Circuitos*), que forma con el condensador un divisor de tensión: con una ESR de décimas de ohmio, en el condensador queda una tensión pequeña, proporcional a la ESR.

![Esquema eléctrico de la práctica. El generador de funciones, con 10 Vpp en vacío, tiene su resistencia interna Rg de 50 Ω en serie. Su salida llega al nudo c, donde está el electrolítico de 100 µF en prueba, con su positivo en c y el negativo a masa. El canal 1 del osciloscopio mide la tensión en c.](figures/04-esr-bench.svg "Medir la ESR: los 50 Ω del generador y el condensador forman un divisor")

Pon el generador en senoidal, sin continua, a 10 Vpp **en vacío** (si tiene ajuste de carga, en *High Z*), conecta el condensador con cables cortos y mide con el osciloscopio la amplitud en sus patillas, primero a 100 kHz y luego a 1 kHz. Con tan poca tensión, el condensador no sufre por recibir unas décimas de voltio al revés en cada semiciclo.

```python
def v_condensador(f, c, esr, v_pp=10.0, r_gen=50.0, esl=10e-9):
    z = esr + 1j * (2 * math.pi * f * esl - 1 / (2 * math.pi * f * c))
    return v_pp * abs(z / (r_gen + z))

def esr_desde_medida(v_medida, v_pp=10.0, r_gen=50.0):
    """Despeja la ESR del divisor, suponiendo que la reactancia es despreciable (100 kHz)."""
    return r_gen * v_medida / (v_pp - v_medida)

print(round(v_condensador(100e3, 100e-6, 0.3) * 1000, 1), "mVpp a 100 kHz")  # => 59.7 mVpp a 100 kHz
print(round(v_condensador(1e3, 100e-6, 0.3) * 1000), "mVpp a 1 kHz")  # => 322 mVpp a 1 kHz
print(round(esr_desde_medida(0.0597), 3), "Ω")  # => 0.3 Ω
print(round(v_condensador(100e3, 100e-6, 0.05) * 1000, 1), "mVpp con 50 mΩ")  # => 10.2 mVpp con 50 mΩ
```

| Medida (FR-A de 100 µF, 16 V, 5 × 11 mm) | Valor esperado | Margen razonable |
|---|---|---|
| Amplitud a 100 kHz | 60 mVpp (ESR de 0,3 Ω) | hasta 60 mVpp: la hoja da 0,3 Ω como impedancia máxima; un ejemplar nuevo suele quedar algo por debajo |
| Amplitud a 1 kHz | 0,32 Vpp | ±20 % (la tolerancia de la capacidad) |
| ESR calculada a partir de la medida a 100 kHz | 0,3 Ω o menos | — |

Si tu electrolítico es de otra serie, busca su impedancia a 100 kHz en su hoja: es la cifra con la que comparar. Repite con un electrolítico viejo de un aparato desguazado (sin red: de una placa ya desmontada) o con uno de la misma capacidad pero de una serie de propósito general, y compara. Si tienes un cerámico de 10 µF, verás menos de 10 mVpp: lo que se mide ya es la de los cables.

!!! nota "Precisión"
    Con una ESR de decenas de miliohmios, los cables y las pinzas del condensador ya pesan tanto como la ESR, como la R_DS(on) del capítulo 3. Conecta la sonda directamente en las patillas, con el muelle de masa corto en lugar de la pinza, y usa el modo de promediado del osciloscopio para bajar el ruido.

## Avería

Un buck idéntico al de referencia, que lleva años funcionando junto a un regulador caliente, empieza a dar problemas al microcontrolador que alimenta: reinicios esporádicos. La tensión media de salida sigue en 4,9 V, pero en el osciloscopio el rizado de salida, que al principio era de unos 15 mV, es ahora de unos **160 mV** pico a pico, con forma de diente de sierra. El condensador de salida tiene la tapa ligeramente abombada.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El rizado de salida de un buck tiene dos partes: la de la capacidad (la carga y descarga con el rizado de la bobina) y la de la ESR, `ΔI·ESR`. Con 100 µF y 50 mΩ, las dos son pequeñas. Si la tensión media no cambia pero el rizado se multiplica por diez con forma de diente de sierra (la forma triangular de la corriente de la bobina pasando por una resistencia), la sospechosa es la ESR:

```python
delta_i = 0.30
print(round(0.160 / delta_i, 2), "Ω de ESR, frente a 0,05 Ω al principio")  # => 0.53 Ω de ESR, frente a 0,05 Ω al principio
```

Una ESR de medio ohmio, diez veces la original: el electrolito se ha secado, acelerado por la temperatura (la regla de los 10 °C) y por su propio rizado. La tapa abombada lo confirma: el condensador ha generado gas por dentro. La simulación del buck de referencia con 0,6 Ω de ESR en lugar de 50 mΩ da unos 162 mV de rizado con la misma media.

Los 160 mV de rizado, más los picos que cada flanco del nodo de conmutación cuela a través de la ESL, bastan para que el detector de baja tensión del microcontrolador salte de vez en cuando. La reparación: cambiar el condensador por uno de la misma capacidad, tensión igual o mayor, ESR igual o menor y, si es posible, de 105 °C y más duración; y alejarlo del regulador caliente. Mide su ESR antes de montarlo, como en la mesa.
</details>

## Resumen

- La bobina de potencia guarda energía (`½·L·I²`) gracias a un núcleo (ferrita, polvo de hierro) y, en la ferrita, sobre todo en un pequeño entrehierro.
- Al saturarse el núcleo, la inductancia cae y la corriente se dispara: en la simulación, 11,3 A en lugar de 6 A en 50 µs. La hoja da dos corrientes: la de saturación (compárala con el pico) y la nominal por calor (con el valor eficaz).
- La bobina pierde en el cobre (`I_rms²·DCR`, más el efecto pelicular en alterna) y en el núcleo (Steinmetz: crece con la frecuencia y con el rizado elevado a 2–3).
- Un condensador real es C, ESR y ESL en serie: la impedancia tiene un suelo (la ESR) y por encima de la resonancia sube como una bobina. Electrolíticos para la capacidad, cerámicos para la impedancia a alta frecuencia.
- La corriente de rizado calienta la ESR. En un buck, el condensador que más sufre es el de entrada (`I·√(D(1 − D))`, casi 0,5 A en el de referencia).
- Los cerámicos de clase 2 (X5R, X7R) pierden capacidad con la tensión continua, mucho en encapsulados pequeños: mira la curva del fabricante.
- La vida de un electrolítico se duplica por cada 10 °C menos; al secarse, sube la ESR y sube el rizado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un buck de 12 V a 3,3 V y 2 A usa una bobina de 22 µH con una I_sat de 2,2 A y una I_rms de 3 A, a 300 kHz. ¿Sirve? Calcula el pico de corriente con la fórmula del rizado de un buck, ΔI = (Vent − Vsal)·D/(L·f).</summary>

```python
v_ent, v_sal, i, l, f = 12, 3.3, 2.0, 22e-6, 300e3
d = v_sal / v_ent
delta_i = (v_ent - v_sal) * d / (l * f)
print(round(delta_i, 3), round(i + delta_i / 2, 2))  # => 0.362 2.18
```

El rizado es de 0,36 A pico a pico y el pico, de 2,18 A, justo en la I_sat de 2,2 A. Por calor sobraría (el valor eficaz es poco más de 2 A frente a 3 A), pero por saturación no hay ningún margen: con la tolerancia de la inductancia (±20 % es habitual), un pico de carga o el arranque, la bobina se saturaría. Hay que elegir una con más I_sat (de 3 A o más) aunque sea algo mayor.
</details>

<details class="ej" markdown="1">
<summary>2. Necesitas 10 µF efectivos a 12 V en la salida de un convertidor. Tienes cerámicos X5R de 10 µF y 16 V en 0805 que, según la curva del fabricante, conservan un 35 % de su capacidad a 12 V, y de 10 µF y 25 V en 1206 que conservan un 70 %. ¿Cuántos de cada uno necesitas?</summary>

Con el de 16 V, cada uno da `10 · 0,35 = 3,5 µF` a 12 V: hacen falta tres (10,5 µF). Con el de 25 V, `10 · 0,70 = 7 µF`: hacen falta dos (14 µF), o uno si te basta con 7 µF.

Lo que parece más barato (el 0805 de 16 V) puede salir más caro y ocupar más. Y en la placa hay que sumar la tolerancia de fabricación (±10 % o ±20 %) y la pérdida con la temperatura (±15 % en X5R).
</details>

<details class="ej" markdown="1">
<summary>3. El fabricante de una fuente para una cámara de seguridad exterior te ofrece dos versiones: con un electrolítico de 2000 h a 105 °C o con uno de 8000 h a 105 °C. Dentro de la caja, al sol, el condensador llega a 75 °C en verano y a 45 °C el resto del año (supón medio año de cada). ¿Cuánto dura cada una, encendida siempre?</summary>

Con la regla de los 10 °C, la fracción de vida que se consume por hora a cada temperatura es `1/vida(T)`, y la media se combina así:

```python
def vida_media(vida_nominal, temperaturas, fracciones, t_nom=105):
    consumo = sum(f / (vida_nominal * 2 ** ((t_nom - t) / 10)) for t, f in zip(temperaturas, fracciones))
    return 1 / consumo

for v in (2000, 8000):
    print(v, "h:", round(vida_media(v, (75, 45), (0.5, 0.5)) / 8760, 1), "años")
```

```text
2000 h: 3.4 años
8000 h: 13.8 años
```

Unos 3,4 años frente a casi 14. El verano manda: medio año a 75 °C consume ocho veces más vida que medio año a 45 °C. Para un aparato encendido siempre y en el exterior, la versión de 8000 h es la única razonable, y aún mejor sería bajar la temperatura del condensador (alejarlo de las fuentes de calor, menos rizado).
</details>
