# De la red a la placa

Todo lo que has montado en este libro se alimenta de una fuente de laboratorio, de un USB, de una pila o de un panel solar. Detrás de casi todo eso hay, en algún momento, un enchufe de 230 V: el cargador del móvil, la fuente de laboratorio, el adaptador del portátil. Este capítulo explica qué pasa dentro de esas cajas, de la clavija al conector de baja tensión: la rectificación, por qué un rectificador con condensador maltrata la red y cómo lo corrige el **PFC**, cómo el **aislamiento** separa la parte peligrosa de la que tocas, qué son las **distancias de fuga y de aislamiento** y qué dicen las normas, empezando por la **IEC 62368-1**.

Es un capítulo **solo de teoría**, y no por pereza. En la red, el error que en baja tensión cuesta un componente cuesta una persona. Aquí no hay ninguna práctica con la red, ni abrir una fuente, ni medir en ella; la práctica de la mesa reproduce el comportamiento del rectificador con el generador de funciones, a unos voltios. Lo que sí vas a ganar es saber por qué una fuente de red está hecha como está, leer su etiqueta y reconocer, en el diseño de otros o en lo que te propone una IA, lo que no debe hacerse.

## Por qué no se abre una fuente de red

Las razones, antes que nada:

- **La tensión de pico.** 230 V eficaces son 325 V de pico, y la tolerancia de la red llega hasta un 10 % más. Por encima de unas decenas de voltios, la piel deja de proteger: una corriente de decenas de miliamperios a través del pecho puede provocar fibrilación ventricular.
- **El condensador de entrada.** Una fuente de red rectifica a unos 320 V de continua y los guarda en un electrolítico que **sigue cargado** después de desenchufar, a veces minutos si la resistencia de descarga se ha abierto. Desenchufada no significa segura.
- **El primario no está aislado de la red.** Todo lo que hay antes del transformador (el puente, el condensador, el MOSFET, el disipador que a veces está unido a él) está a potencial de red. Una sonda de osciloscopio con su masa conectada a tierra, enganchada en el primario, cortocircuita la red a través de la tierra del osciloscopio: el resultado es una explosión en la punta de la sonda.
- **El aislamiento depende de detalles invisibles**: la distancia entre pistas, una ranura en la placa, una cinta en el transformador. Una fuente abierta y vuelta a cerrar puede haber perdido alguno.

Trabajar en fuentes de red exige formación, un transformador de aislamiento, sondas diferenciales y un banco preparado. Este libro no da nada de eso, así que la regla es simple: **las fuentes de red no se abren**. Si una no funciona, se sustituye.

```python
import math

v_red = 230.0
v_pico = v_red * math.sqrt(2)
print(round(v_pico, 1), round(v_pico * 1.10, 1))  # => 325.3 357.8
```

Por eso los condensadores de entrada de las fuentes de red son de 400 V: dan margen sobre esos 358 V del pico máximo de la red.

## Rectificar y filtrar

El primer bloque de una fuente de red es el del capítulo 3 de *Electrónica analógica*, a escala: un **puente de diodos** que convierte la alterna en jorobas positivas y un **condensador** grande que se carga hasta el pico y alimenta el resto entre picos. Con el puente de cuatro 1N4007 de la biblioteca del libro, un electrolítico de 47 µF y una carga equivalente de unos 20 W (4,7 kΩ a 317 V), en **simulación**:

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
Rectificador de red con condensador (solo simulacion: nada de esto se monta)
.include potencia.lib
.options method=gear
V1 l n sin(0 325.3 50)
Rn n 0 1meg
Rm m 0 1meg
Rs l l1 2
D1 l1 p D1N4007
D2 n p D1N4007
D3 m l1 D1N4007
D4 m n D1N4007
Cb p m 47u
Rl p m 4.7k
.control
tran 20u 1 0.8 20u
let vdc = v(p)-v(m)
let pinst = -(v(l)-v(n))*i(V1)
meas tran vmed avg vdc from=0.9 to=1
meas tran vmin min vdc from=0.9 to=1
meas tran ipico max i(V1) from=0.9 to=1
meas tran irms rms i(V1) from=0.9 to=1
meas tran pot avg pinst from=0.9 to=1
let fp = pot/(230*irms)
print vmed  $ => 317 V
print vmin  $ => 310,5 V
print pot  $ => 21,7 W ±2 %
print ipico  $ => 1,06 A ±3 %
print irms  $ => 0,233 A ±2 %
print fp  $ => 0,405 ±3 %
.endc
.end
```

La salida son 317 V con 13 V de rizado. Lo llamativo está en la entrada: para dar 21,7 W, una resistencia de verdad tomaría `21,7 / 230 = 94 mA` eficaces; el rectificador toma **233 mA** eficaces, con picos de más de un amperio. Es el fenómeno de la «corriente de pico» del rectificador (capítulo 3 de *Electrónica analógica*): el condensador solo se recarga en un intervalo estrecho junto al pico de la senoide, y toda la carga de un semiperiodo entra en ese pulso.

## Factor de potencia y armónicos

El cociente entre la potencia real y el producto de las tensiones y corrientes eficaces es el **factor de potencia** (capítulo 24 de *Circuitos*): aquí, 0,41. En *Circuitos* venía del desfase entre tensión y corriente; aquí no hay desfase, sino **distorsión**: la corriente está en fase con el pico de la tensión, pero es un pulso estrecho, lleno de armónicos impares (150 Hz, 250 Hz, 350 Hz…).

¿Por qué importa, si el contador de casa solo cobra la potencia real? Por la red:

- Los cables y transformadores de distribución se calientan con la corriente **eficaz**, 2,5 veces mayor que la necesaria.
- Los armónicos distorsionan la tensión de la red para todos los vecinos: la caída de los picos de corriente en la impedancia de la red **aplana** la cresta de la senoide.
- En una instalación trifásica, los armónicos múltiplos de tres de las tres fases se **suman** en el neutro en lugar de cancelarse, y el neutro, dimensionado pensando en que se cancelan, se calienta.

La norma que limita esos armónicos es la **IEC 61000-3-2**, para equipos de hasta 16 A por fase. Fija límites por armónico según la clase del equipo; para la mayoría de los equipos de 75 W o menos no fija límites, así que un cargador de móvil puede tener un factor de potencia de 0,5 y cumplir. Por encima, hace falta **corrección del factor de potencia**.

El **PFC pasivo** es una bobina grande de 50 Hz en serie, que ensancha los pulsos; es pesado y llega hasta cierto punto. El **PFC activo** es un convertidor **boost** (capítulo 13) justo después del puente, sin condensador grande delante: su control hace que la corriente de entrada siga la forma de la tensión rectificada, como si fuera una resistencia, y lleva la energía a un condensador de salida a unos 400 V de continua. El factor de potencia sube por encima de 0,9 y la corriente deja de ser pulsada. El condensador grande sigue existiendo, pero detrás del boost, a tensión estable. Es el mismo boost de la parte III con un lazo de control distinto: en lugar de regular la tensión de salida a corto plazo, regula la **forma** de la corriente de entrada, y la tensión de salida con un lazo muy lento, de unos pocos hercios, para no deformar la senoide.

![Diagrama de bloques de una fuente de red. De la clavija salen fase, neutro y, en las de clase I, tierra; pasan por un fusible y un varistor, por el filtro de interferencias con su bobina de modo común y sus condensadores X entre fase y neutro y Y hacia tierra, por un termistor NTC que limita el pico de arranque, y llegan al puente de diodos. Tras el puente, en las fuentes de más de 75 W, un boost de PFC que lleva la tensión a unos 400 V de continua sobre el condensador de entrada; en las pequeñas, el condensador directamente tras el puente. Después, el convertidor aislado (un flyback en los cargadores, un resonante en las fuentes grandes), cuyo transformador cruza la barrera de aislamiento, marcada con una línea discontinua. En el lado de baja tensión, el rectificador de salida y el condensador, y el control, que mide la salida y devuelve la información al primario a través de un optoacoplador que también cruza la barrera.](figures/27-offline-chain.svg "De la clavija a la salida: protección, filtro, rectificador, PFC, convertidor aislado y realimentación a través de la barrera")

## El arranque, el fusible y la protección

En el instante de enchufar, el condensador de entrada está descargado y es un cortocircuito: la corriente de arranque (*inrush*) solo la limitan la resistencia de los cables y la de los diodos. Por eso las fuentes llevan un **termistor NTC** en serie: frío, tiene unos ohmios y limita el pico; al calentarse con el paso de la corriente, su resistencia baja y deja de perder potencia. Su punto débil es el arranque en caliente: si desenchufas y vuelves a enchufar enseguida, todavía está caliente y no limita. Las fuentes grandes lo puentean con un relé tras el arranque.

El **fusible** de entrada no protege la carga ni la fuente: protege la **instalación** de un incendio si algo se cortocircuita dentro. Un fusible fundido en una fuente de red indica casi siempre una avería grave en el primario (el MOSFET o el puente en cortocircuito), y cambiarlo sin más suele acabar con otro fusible fundido, o con algo peor.

El **varistor** (MOV) en paralelo con la entrada absorbe los picos de tensión de la red (una tormenta, la desconexión de un motor cercano): por encima de su tensión, su resistencia cae y se lleva el pico. Es un TVS (capítulo 10) para la red.

## Aislamiento

En una fuente de red, la salida que tocas está separada de la red por una **barrera de aislamiento**: el transformador, cuyos devanados primario y secundario no tienen conexión eléctrica, y el optoacoplador que lleva la realimentación por luz. El transformador del flyback (capítulo 15) trabaja a decenas o cientos de kilohercios, y por eso es pequeño; el aislamiento lo da su construcción: hilo con varias capas de aislante, cintas entre devanados y distancias entre las patillas.

Los niveles de aislamiento tienen nombre:

- **Funcional**: el necesario para que el circuito funcione, sin papel de seguridad.
- **Básico**: una barrera que protege frente a una descarga.
- **Suplementario**: una segunda barrera, independiente, por si la básica falla.
- **Doble**: básico más suplementario.
- **Reforzado**: una sola barrera equivalente al doble aislamiento.

Y los equipos se clasifican según cómo protegen frente a un fallo del aislamiento básico (las clases de la norma IEC 61140):

- **Clase I**: aislamiento básico y las partes metálicas accesibles unidas al **conductor de protección** (la tierra del enchufe). Si el aislamiento falla y la carcasa toca la fase, la corriente va a tierra y salta el diferencial o el fusible.
- **Clase II**: **doble o reforzado** aislamiento, sin tierra. El símbolo es un cuadrado dentro de otro, y es el de casi todos los cargadores.
- **Clase III**: se alimenta de una fuente de muy baja tensión de seguridad, y dentro no hay tensiones peligrosas. Todo lo que has montado en este libro, alimentado desde un cargador de clase II, es de clase III.

Dos componentes cruzan la barrera además del transformador y el optoacoplador, y los dos son condensadores de seguridad, con su propia norma (la IEC 60384-14):

- Los **condensadores X** van entre fase y neutro, en el filtro de interferencias. Si fallan en cortocircuito, funde el fusible; se fabrican para fallar abiertos o de forma segura.
- Los **condensadores Y** van entre el primario y el secundario (o la tierra): devuelven al primario las corrientes de alta frecuencia que el transformador acopla por su capacidad entre devanados, y sin ellos la fuente radiaría mucho más. Pero dejan pasar una pequeña corriente de 50 Hz hacia la salida, la **corriente de contacto**. Es la causa de ese hormigueo que a veces notas al rozar la carcasa metálica de un portátil cargándose. Su valor está limitado por la norma del equipo y por eso los condensadores Y son pequeños y de una categoría que garantiza que **nunca** fallan en cortocircuito: si lo hicieran, conectarían la salida a la red.

## Distancias de fuga y de aislamiento

Una barrera de aislamiento no es solo el aislante: es también el **aire** y la **superficie** entre los conductores a uno y otro lado. Dos distancias tienen nombre:

- **Distancia de aislamiento** (*clearance*): el camino más corto **por el aire** entre dos conductores. Protege frente a la ruptura del aire con los picos de tensión (sobretensiones transitorias de la red).
- **Distancia de fuga** (*creepage*): el camino más corto **por la superficie** del aislante. Protege frente a la corriente que, con el tiempo, recorre una superficie sucia o húmeda y la carboniza poco a poco (el *tracking*).

![Corte de una placa de circuito impreso con dos pistas, una del primario y otra del secundario. La distancia de aislamiento es la línea recta por el aire entre los bordes de las dos pistas. La distancia de fuga es el camino por la superficie de la placa entre ellas. En la segunda vista, una ranura fresada en la placa entre las pistas obliga al camino de fuga a bajar por una pared de la ranura y subir por la otra, alargándolo, mientras la distancia por el aire no cambia.](figures/27-creepage-clearance.svg "Distancia de aislamiento (por el aire) y de fuga (por la superficie); una ranura alarga la de fuga")

Los valores necesarios **no son un número fijo**: se leen en las tablas de la norma del equipo y de la norma de coordinación del aislamiento, la **IEC 60664-1**, y dependen de:

- la **tensión de trabajo** (eficaz para la fuga, de pico y transitoria para el aislamiento);
- la **categoría de sobretensión**, de I a IV: cuánto pico puede llegar por la red según dónde esté conectado el equipo (un aparato enchufado a una base de casa está en la II);
- el **grado de contaminación**, de 1 a 4: si el entorno es limpio y seco, tiene polvo o condensación;
- el **grupo de material** del aislante, según su resistencia al *tracking* medida con el índice CTI: grupos I, II, IIIa y IIIb, de mejor a peor (el FR-4 normal de las placas suele estar en el IIIb, salvo que el fabricante lo garantice mejor);
- la **altitud**, porque el aire enrarecido aguanta menos tensión (las tablas son para hasta 2000 m y se corrigen por encima);
- el nivel de **aislamiento** necesario: para reforzado, aproximadamente el doble que para básico.

Para un aislamiento reforzado entre la red de 230 V y una salida accesible, las tablas dan **varios milímetros** de fuga. Es la razón de la ranura fresada que ves bajo los optoacopladores de muchas fuentes y del hueco sin cobre que divide sus placas en dos mitades: la placa no tiene espacio para la distancia por la superficie, y la ranura la alarga sin separar las piezas. También es la razón de que un transformador para fuentes de red tenga un carrete con separadores y de que los optoacopladores «de seguridad» tengan las patillas de un lado muy separadas de las del otro. Nada de eso es decorativo, y por eso una placa de red no se diseña copiando la distancia que «parece suficiente».

## La IEC 62368-1

La norma de seguridad de los equipos de audio, vídeo, tecnologías de la información y comunicación (cargadores, ordenadores, televisores, routers) es la **IEC 62368-1** (EN 62368-1 en Europa), que sustituyó a las antiguas IEC 60950-1 (informática) e IEC 60065 (audio y vídeo). Su enfoque es distinto al de sus predecesoras: en lugar de una lista de requisitos de construcción, es una norma **basada en los peligros**. Identifica las **fuentes de energía** del equipo que pueden hacer daño (eléctrica, térmica, mecánica, de radiación, química, de incendio), las clasifica por su severidad y exige **salvaguardas** entre cada fuente y las personas.

Para la energía eléctrica, las clases son:

- **ES1**: segura para todo el mundo, incluidos niños. Por ejemplo, una superficie accesible cuya tensión respecto a tierra no pasa de 60 V en continua es ES1 sea cual sea la corriente de contacto.
- **ES2**: puede doler y provocar una reacción involuntaria, pero no lesiona.
- **ES3**: puede provocar lesiones: fibrilación, paro cardíaco o respiratorio, quemaduras. La red es ES3.

Y el número de salvaguardas depende de **quién** puede tocar: entre una fuente ES3 y una **persona normal** (el usuario de un cargador), la norma exige dos salvaguardas (o una reforzada); una **persona instruida** o **cualificada** puede necesitar menos. Así, el aislamiento reforzado del transformador de un cargador es la salvaguarda que convierte la red (ES3) en una salida ES1 que se puede tocar. La norma también limita la corriente de contacto, las temperaturas de las superficies, la energía disponible para iniciar un incendio y la tensión que queda en las patillas de la clavija después de desenchufar (la razón de las resistencias de descarga de los condensadores X).

No vas a certificar ningún equipo con este capítulo; certificar es trabajo de un laboratorio con la norma entera delante. Pero sí sabes ya leerla: un cargador barato sin marcas, sin el símbolo de clase II, que pesa poco y cuyo enchufe se calienta, probablemente ha ahorrado justo en lo que la norma exige: distancias, aislamiento del transformador y condensadores Y de verdad.

## Lo que hay dentro de un cargador USB

Juntándolo todo, la cadena de un cargador USB de unas decenas de vatios, de la clavija a la salida:

1. **Fusible** y, a veces, **varistor**.
2. **Filtro de interferencias**: una bobina de modo común (dos devanados en el mismo núcleo, que frena las corrientes que van por fase y neutro en el mismo sentido) y un condensador X.
3. **Puente de diodos** y **condensador de entrada** de 400 V; en los de más de 75 W, **PFC** delante.
4. **Flyback** (capítulo 15) con un MOSFET de alta tensión y su controlador, o, en los cargadores rápidos más compactos, interruptores de **nitruro de galio** (GaN), que conmutan más deprisa con menos pérdidas y permiten un transformador más pequeño.
5. **Transformador** con aislamiento reforzado y un **condensador Y** entre primario y secundario.
6. **Rectificación síncrona** en el secundario (un MOSFET en lugar del diodo, como el buck síncrono) y condensadores de salida.
7. El **control** del secundario y el **optoacoplador** que lleva la realimentación al primario a través de la barrera; en los cargadores USB PD, un chip que negocia la tensión con el aparato (5, 9, 15 o 20 V) y cambia la consigna.

## En la mesa

Nada de red. Vas a ver la corriente de pico y el factor de potencia de un rectificador con condensador a escala de mesa, con el **generador de funciones** como fuente: una senoidal de 50 Hz y 10 V de pico en vacío (20 V pico a pico en la pantalla del generador si está en «alta impedancia»), cuya resistencia de salida de 50 Ω hace de la del transformador. Media onda, porque la masa del generador y la del osciloscopio están unidas (capítulo 3 de *Electrónica analógica*): un diodo 1N4148, un electrolítico de 100 µF y 16 V (respeta la polaridad), una carga de 1 kΩ y una resistencia de 10 Ω entre la carga y la masa del generador para medir la corriente con el osciloscopio.

![Esquema del montaje de mesa. El generador de funciones, con su resistencia interna de 50 Ω, alimenta el ánodo del diodo D1, un 1N4148. Del cátodo, nudo k, salen en paralelo el condensador C1 de 100 µF (positivo hacia k) y la carga RL de 1 kΩ, que se unen abajo en el nudo r. Entre r y la masa del generador está la resistencia de medida Rsh de 10 Ω; el canal 1 del osciloscopio mide en k y el canal 2 en r, con la masa del osciloscopio en la del generador.](figures/27-half-wave-bench.svg "El rectificador de la red a escala de mesa: generador, diodo, condensador, carga y una resistencia de 10 Ω para ver la corriente")

Lo que dice la simulación del montaje, con el condensador sano y con uno «seco» (de 22 µF efectivos y 5 Ω de ESR, que es como acaba un electrolítico viejo):

```spice
Media onda desde el generador: condensador sano y condensador seco
.include potencia.lib
.subckt MEDIA g params: c=100u esr=0.1
Rg g a 50
D1 a k D1N4148
C1 k e {c}
Re e r {esr}
RL k r 1k
Rsh r 0 10
.ends MEDIA
Vg g 0 sin(0 10 50)
Xsano g MEDIA
Xseco g MEDIA c=22u esr=5
.control
tran 20u 2 1.5 20u
let vsano = v(xsano.k)-v(xsano.r)
let vseco = v(xseco.k)-v(xseco.r)
let isano = v(xsano.r)/10
let psano = v(xsano.a)*isano
meas tran med_sano avg vsano from=1.8 to=2
meas tran riz_sano pp vsano from=1.8 to=2
meas tran riz_seco pp vseco from=1.8 to=2
meas tran ipico max isano from=1.8 to=2
meas tran imed avg isano from=1.8 to=2
meas tran irms rms isano from=1.8 to=2
meas tran vrms rms v(xsano.a) from=1.8 to=2
meas tran pot avg psano from=1.8 to=2
let fp = pot/(vrms*irms)
print med_sano  $ => 6,61 V
print riz_sano  $ => 1,02 V ±2 %
print riz_seco  $ => 4,02 V ±2 %
print ipico  $ => 42 mA ±3 %
print imed  $ => 6,61 mA
print fp  $ => 0,52 ±3 %
.endc
.end
```

Con el osciloscopio, en el canal 2 (la tensión de la resistencia de 10 Ω, 10 mV por miliamperio), deberías ver pulsos de unos 40 mA (0,4 V en pantalla) durante un trozo corto de cada periodo, para una corriente media de 6,6 mA: más de seis veces la media. El factor de potencia en la salida del generador es de 0,52. Aquí lo mejora la resistencia de 50 Ω del generador, que ensancha los pulsos; con un transformador de verdad, de resistencia mucho menor, los pulsos serían más altos y estrechos, como en la simulación de red. Si tu osciloscopio calcula el valor eficaz y la media de un canal, mídelos y calcula el cociente.

## Avería

Una vieja fuente de 9 V de un teclado electrónico, con transformador, puente y condensador (una fuente lineal de las de antes, cerrada; no se abre), produce un zumbido de 100 Hz en los altavoces que antes no tenía. Con el teclado a volumen bajo, el zumbido sigue ahí. Mides en el conector de salida, con el teclado encendido:

- Media: 10,2 V (antes daba unos 11).
- Rizado: 3,5 V pico a pico a 100 Hz (no recuerdas cuánto daba, pero el manual del teclado pide «una fuente de 9 V estabilizada o con poco rizado»).

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El rizado de un rectificador con condensador es `I/(f·C)` en media onda o `I/(2f·C)` en onda completa (capítulo 3 de *Electrónica analógica*): si se multiplica por más de tres sin que haya cambiado la carga, es que la capacidad ha caído a menos de un tercio. Es la avería más típica de las fuentes viejas: el electrolítico **se seca** (el electrolito se evapora con los años y el calor), pierde capacidad y gana ESR. La simulación de la mesa lo muestra a escala: con el condensador seco, el rizado pasa de 1,0 a 4,0 V y la media baja.

```python
rizado_sano, rizado_seco = 1.02, 4.02
print(round(rizado_seco / rizado_sano, 1))  # => 3.9
```

La media también baja porque la tensión cae más entre picos. El zumbido es el rizado de 100 Hz que llega al amplificador, cuya alimentación ya no está tan limpia.

La solución, en una fuente de pared cerrada y conectada a la red, es **sustituirla** por otra equivalente (misma tensión, polaridad del conector y corriente igual o mayor), no abrirla para cambiar el condensador: es justo lo que este capítulo pide no hacer. Si fuera una fuente de baja tensión de tu propio montaje, el electrolítico de recambio iría de la misma capacidad o mayor, con la misma tensión o mayor y de 105 °C, que dura más con el calor (capítulo 4).
</details>

## Resumen

- La red de 230 V tiene 325 V de pico y hasta un 10 % más. Una fuente de red rectifica a unos 320 V de continua y guarda esa tensión en un condensador que sigue cargado al desenchufar. El primario está a potencial de red. Las fuentes de red no se abren.
- El rectificador con condensador toma la corriente en pulsos estrechos junto al pico: factor de potencia de 0,4–0,6, con armónicos. La IEC 61000-3-2 los limita para equipos de más de 75 W, que llevan **PFC**: un boost que hace que la corriente siga la forma de la tensión.
- El arranque lo limita un NTC; el fusible protege la instalación; el varistor absorbe los picos de la red.
- La barrera de aislamiento (transformador, optoacoplador, condensador Y) separa el primario de la salida. Aislamiento básico, suplementario, doble y reforzado; equipos de clase I (con tierra), II (doble aislamiento, sin tierra) y III (muy baja tensión). Los condensadores X y Y son de seguridad y tienen su propia norma.
- Las distancias de aislamiento (por el aire) y de fuga (por la superficie) dependen de la tensión, la categoría de sobretensión, el grado de contaminación, el material y la altitud, y se leen en las tablas de la IEC 60664-1 y de la norma del equipo. Las ranuras en las placas alargan la fuga.
- La IEC 62368-1 se basa en los peligros: clasifica las fuentes de energía (ES1, ES2, ES3 para la eléctrica) y exige salvaguardas según quién pueda tocar; dos, o una reforzada, entre la red y un usuario normal.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuánta energía guarda el condensador de entrada de 47 µF de la simulación, y por qué es peligroso aunque «solo» sean unos julios?</summary>

```python
c, v = 47e-6, 317.0
print(round(0.5 * c * v**2, 2), "J")  # => 2.36 J
```

Unos 2,4 J: poca energía para calentar algo, pero el peligro de una descarga no es la energía total, sino la **corriente** que la tensión empuja a través del cuerpo y por dónde pasa. 317 V sobre la resistencia del cuerpo humano, de unos cientos o pocos miles de ohmios con la piel húmeda o una herida, dan decenas o cientos de miliamperios durante el tiempo que tarde el condensador en descargarse, que es mucho más que un ciclo cardíaco. Además, la sorpresa provoca el tirón involuntario que hace que te golpees o tires el aparato. Por eso las fuentes llevan resistencias de descarga, por eso se descargan antes de manipularlas (quien está formado para ello) y por eso la regla del libro es no abrirlas.
</details>

<details class="ej" markdown="1">
<summary>2. Un cargador de 65 W para portátil y otro de 120 W: ¿cuál necesita PFC según la IEC 61000-3-2 y qué cambia por dentro?</summary>

La norma deja sin límites de armónicos a la mayoría de los equipos de 75 W o menos, así que el de 65 W puede no llevar PFC y tener un factor de potencia de 0,5 o 0,6; el de 120 W tiene que cumplir los límites de su clase, y en la práctica eso exige PFC activo.

Por dentro, el de 120 W tiene un convertidor más: un **boost** justo tras el puente, con su bobina, su MOSFET, su diodo (o un segundo MOSFET) y su controlador, que lleva la tensión a unos 400 V de continua. El condensador de entrada pasa de estar tras el puente a estar tras el boost, a tensión más estable, y el convertidor aislado que sigue trabaja con una entrada casi constante, lo que facilita su diseño. El precio es más componentes, algo menos de rendimiento total (un convertidor más en la cadena) y más tamaño, que es lo que los cargadores de GaN intentan recuperar.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el esquema de una placa que alimenta un ATmega desde la red con un condensador en serie y un zener (una «fuente sin transformador»), y la placa lleva un conector USB para programarla. ¿Qué le dices al autor?</summary>

Que esa placa **no tiene aislamiento**: una fuente capacitiva sin transformador deja todo el circuito, ATmega incluido, a potencial de red. El zener fija la tensión entre los dos raíles de la placa, pero los dos raíles están conectados (a través del condensador o directamente) a la fase y al neutro. Conectar el USB del ordenador une la masa del ordenador, que suele estar a tierra, con un punto a potencial de red: en el mejor caso salta el diferencial o se quema el puerto; en el peor, la carcasa del ordenador o el propio cable quedan a tensión peligrosa.

Ese tipo de fuente solo es aceptable en productos totalmente cerrados, sin ninguna parte accesible y sin conectores de baja tensión, diseñados y certificados con la norma delante. Para un montaje con microcontrolador, USB y tus manos cerca, la fuente correcta es un adaptador de clase II certificado (o un módulo de fuente aislado con sus certificados), que entrega una salida ES1 detrás de un aislamiento reforzado.
</details>
