# Convertidores aislados

El cargador del móvil toma 230 V de la red y te da 5 V en un conector que tocas con los dedos mojados sin que pase nada. Entre el enchufe y el USB no hay un buck: un buck tiene la entrada y la salida unidas por la masa, y si se estropea el MOSFET, la salida recibe la entrada entera. Lo que hay es un convertidor **aislado**: la energía cruza de un lado a otro a través del campo magnético de un transformador, sin un solo hilo de cobre que una el primario con el secundario.

En este capítulo verás por qué aislar exige conmutar, cómo el buck-boost del capítulo 13 se convierte en un **flyback** con solo añadir un segundo devanado a la bobina, qué hace la inductancia de dispersión con el MOSFET y cómo se doma, cómo se regula la salida a través de la barrera con un TL431 y un optoacoplador, y qué es un **forward**. Todo lo que se monta y se simula aquí es a 12 V: un flyback de 12 V a 5 V que tiene los mismos problemas que el de un cargador, sin el peligro.

!!! nota "Seguridad: un cargador de red no se abre"
    Este capítulo explica qué hay dentro de un cargador de red, pero **no lo abras ni lo midas enchufado**. Dentro hay un condensador cargado a unos 325 V de continua que puede seguir cargado minutos después de desenchufar, y el lado primario no tiene ninguna protección frente a tus manos. Las prácticas usan una fuente de laboratorio de 12 V. El capítulo 27 explica, solo en teoría, la parte de red: rectificación, PFC, distancias de aislamiento y normativa.

## Por qué aislar

Aislar (*aislamiento galvánico*) significa que no hay camino de continua entre la entrada y la salida: la salida «flota» respecto a la entrada. Hay tres razones para quererlo:

1. **Seguridad.** Si la entrada es la red, la salida no puede estar unida a ella: un fallo de un componente no debe poner 230 V en algo que se toca. Es la razón principal, y la que exige normas, distancias y ensayos.
2. **Masas distintas.** Un sensor en una máquina lejana, un instrumento conectado a dos equipos, un bus de comunicaciones entre edificios: unir sus masas crea **bucles de masa** por los que circulan corrientes que meten ruido o queman pistas. Una alimentación aislada rompe el bucle.
3. **Tensiones flotantes.** El driver del MOSFET de lado alto de un puente de varios cientos de voltios necesita una alimentación de 12 V referida a la fuente de ese MOSFET, que salta arriba y abajo cien mil veces por segundo. Un pequeño convertidor aislado se la da.

Un transformador aísla, pero **solo transmite cambios**: la tensión en un devanado es `N·dΦ/dt`, y con continua el flujo no cambia. Para pasar energía de continua a continua a través de un transformador hay que trocearla primero (conmutar), pasarla y rectificarla al otro lado. Y cuanto mayor es la frecuencia, menos vueltas y menos núcleo hacen falta para el mismo flujo, porque el flujo que hay que mover en cada periodo es menor: un transformador de 50 Hz para 10 W pesa cientos de gramos; un núcleo de flyback a 100 kHz para la misma potencia cabe en un dedal. Por eso los cargadores de hoy son tan pequeños y los de hace treinta años pesaban tanto.

## Qué hay dentro de un cargador

![Diagrama de bloques de un cargador USB de red, dividido por una barrera de aislamiento vertical. A la izquierda, el primario, a tensión de red: la red de 230 V del enchufe pasa por un fusible y un filtro contra interferencias, luego por un puente rectificador y carga un condensador a unos 325 V de continua; de ahí se alimenta el controlador con su MOSFET de alta tensión, que excita el transformador. El transformador está sobre la barrera: pasa energía sin conexión eléctrica. A la derecha, el secundario, a baja tensión: un rectificador (a menudo síncrono) y la salida USB-C. Desde la salida, un TL431 compara la tensión de salida, con una referencia que ajusta el controlador USB PD (de 5 a 20 V), y manda su error a través de un optoacoplador, que también está sobre la barrera y pasa la señal con luz, de vuelta al controlador del primario.](figures/15-charger-blocks.svg "Dentro de un cargador USB: la energía cruza la barrera por el transformador y la información de vuelta, por el optoacoplador")

Siguiendo la energía:

1. **Fusible y filtro.** El fusible protege a la instalación si algo se cortocircuita dentro. El filtro (bobinas y condensadores especiales) impide que el ruido de conmutación salga por el cable de red (capítulo 26).
2. **Rectificador y condensador.** Un puente de diodos (capítulo 3 de *Electrónica analógica*) y un electrolítico de alta tensión convierten la alterna en continua: los 230 V eficaces tienen un pico de `230·√2 ≈ 325 V`, y a eso se carga el condensador.
3. **El convertidor**, casi siempre un **flyback** hasta unas decenas de vatios: un controlador integrado, un MOSFET de 600 a 800 V y un transformador. Por encima, otras topologías (forward, puente, LLC).
4. **Rectificación de salida.** Un diodo Schottky o, en los cargadores rápidos, un MOSFET controlado (rectificador síncrono, como el buck síncrono del capítulo 12) para no perder 0,4 V con varios amperios.
5. **Realimentación aislada.** El controlador está en el primario y la tensión que hay que regular, en el secundario. Un **TL431** compara la salida con su referencia (capítulo 4 de *Electrónica analógica*) y mueve la corriente del LED de un **optoacoplador**; el fototransistor, en el primario, le dice al controlador que conmute más o menos. La información cruza la barrera como luz.
6. **USB Power Delivery.** En los cargadores USB-C, un controlador en el secundario negocia con el dispositivo por la línea CC del conector y, según lo acordado, cambia la tensión de salida modificando el divisor del TL431. La especificación USB PD (revisión 3.3) define como tensiones fijas 5, 9, 15 y 20 V, hasta 100 W, y en su modo de potencia extendida, 28, 36 y 48 V, hasta 240 W.

El resto del capítulo construye a 12 V las piezas 3 y 5.

## Del buck-boost al flyback

Mira otra vez el buck-boost inversor del capítulo 13: la bobina se carga desde la entrada con el interruptor cerrado y descarga su energía en la salida, a través del diodo, con el interruptor abierto. La entrada y la salida nunca están conectadas a la vez a la bobina. Así que nada impide que sean **dos devanados distintos** sobre el mismo núcleo: uno que se carga (el primario) y otro que se descarga (el secundario). Eso es un **flyback**.

El componente magnético de un flyback se llama transformador, pero funciona como una **bobina acoplada**: almacena energía en su núcleo durante el encendido (en el entrehierro, el pequeño hueco de aire que se deja en el núcleo precisamente para eso; capítulo 4) y la entrega durante el apagado. Un transformador «de verdad», como el de 50 Hz o el del forward, transmite la energía en el mismo instante, sin almacenarla. Los dos estados:

- **MOSFET cerrado**: el primario tiene `Vin` en bornes y su corriente sube. Los puntos de polaridad están en extremos opuestos, así que la tensión inducida en el secundario polariza el diodo en inversa: el secundario no conduce. La energía se queda en el núcleo.
- **MOSFET abierto**: el flujo del núcleo no puede desaparecer de golpe. Como el primario ya no puede conducir, el flujo sigue a través del secundario: su tensión se invierte, el diodo conduce y la corriente carga la salida. La tensión del secundario es `Vsal + Vf`, y se **refleja** en el primario multiplicada por la relación de vueltas.

Con `n = Ns/Np`, el balance voltios-segundo sobre el núcleo (el flujo que sube en el encendido tiene que bajar en el apagado) da:

```text
Vin · D / Np  =  (Vsal + Vf) · (1 − D) / Ns      →      Vsal + Vf = n · Vin · D / (1 − D)
```

Es la fórmula del buck-boost con un factor `n` delante, y sin el signo menos: la polaridad la eliges al conectar el secundario. La relación de vueltas da un grado de libertad que el buck-boost no tenía: con `n` se coloca `D` donde convenga, aunque la relación entre la entrada y la salida sea enorme.

![Esquema eléctrico del flyback de 12 V a 5 V. En el primario, una fuente Vin de 12 V con el condensador Cin de 22 µF alimenta el extremo con punto del devanado primario del transformador (Lp = Ls = 100 µH, coeficiente de acoplamiento k = 0,98); el otro extremo del primario es el nodo d, el drenador del MOSFET de canal N M1 (MIRLZ44N), cuya fuente va a masa y cuya puerta recibe 0/5 V. Del nodo d sale también el clamp RCD: el diodo Schottky Dc, con el ánodo en d y el cátodo en el nodo cl, y desde cl, en paralelo, el condensador Cc de 10 nF y la resistencia Rc de 1 kΩ hasta Vin. Una línea discontinua vertical, la barrera de aislamiento, separa el primario del secundario. En el secundario, el extremo sin punto del devanado va al ánodo del diodo D2 (DSS34), cuyo cátodo es la salida sal de 5 V, con el condensador Cout de 100 µF y la carga de 10 Ω hasta la masa de salida, aislada, que es el extremo con punto del secundario. Los puntos de los dos devanados están en extremos opuestos.](figures/15-flyback.svg "El flyback de 12 V a 5 V: un buck-boost con la bobina partida en dos devanados, más el clamp que absorbe la energía de la dispersión")

Para el flyback de la mesa, de 12 V a 5 V con 0,5 A, usaremos una relación 1:1 (una bobina doble acoplada, de las que todos los fabricantes venden para SEPIC y flyback pequeños):

```python
vin, vsal, vf, n = 12.0, 5.0, 0.4, 1.0
d = (vsal + vf) / (n * vin + vsal + vf)
print(round(d, 3))  # => 0.31
v_reflejada = (vsal + vf) / n
print(round(vin + v_reflejada, 1))  # => 17.4
```

`D = 0,31`, y el MOSFET, con el interruptor abierto, ve la entrada más la tensión reflejada: 17,4 V. Eso es la teoría; la realidad tiene un pico más.

## La inductancia de dispersión y el clamp

El acoplamiento entre los dos devanados nunca es perfecto: una pequeña parte del flujo del primario se cierra por el aire sin atravesar el secundario. Esa parte se comporta como una pequeña bobina en serie con el primario, la **inductancia de dispersión** (*leakage inductance*), y el secundario no puede descargarla: cuando el MOSFET se abre, la corriente de la dispersión no tiene a dónde ir y su tensión sube hasta que algo conduce. Con un coeficiente de acoplamiento `k`, la dispersión vista desde el primario es aproximadamente `(1 − k²)·Lp`:

```python
lp, k, f = 100e-6, 0.98, 100e3
l_disp = (1 - k**2) * lp
print(round(l_disp * 1e6, 2))  # => 3.96
i_pico = 1.06            # pico de la corriente del primario (de la simulación de abajo)
p_disp = 0.5 * l_disp * i_pico**2 * f
print(round(p_disp, 3))  # => 0.222
```

Un 2 % de flujo perdido son 4 µH, y en cada apagado esos 4 µH guardan `½·L·I²`: 0,22 W a 100 kHz que hay que tirar a algún sitio. Si no hay nada preparado, la tensión del drenador sube hasta la de avalancha del MOSFET (capítulo 3) y la energía se disipa en él. La solución clásica es un **clamp RCD**: un diodo del drenador a un condensador que se mantiene a una tensión algo mayor que `Vin + V_reflejada`, con una resistencia que lo descarga. El condensador absorbe el pico y la resistencia lo convierte en calor de forma controlada. Los convertidores grandes recuperan esa energía con clamps activos o topologías resonantes; los pequeños la queman.

La simulación del flyback de la figura, con un acoplamiento de 0,98, la puerta movida por una fuente de 0 a 5 V con `D = 0,33` y los modelos del capítulo 1. El paso de simulación es de 5 ns: con picos tan rápidos en la dispersión, un paso mayor da potencias medias poco fiables:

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
Flyback de 12 V a 5 V con clamp RCD
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Lp vin d 100u
Ls 0 a 100u
K1 Lp Ls 0.98
Vg g 0 PULSE(0 5 0 20n 20n 3.3u 10u)
Vm d dd 0
M1 dd g 0 0 MIRLZ44N
Dc d cl DSS34
Cc cl vin 10n
Rc cl vin 1k
D2 a sal DSS34
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 10
.control
tran 5n 6m 0 5n uic
meas tran vsal avg v(sal) from=5m to=6m
meas tran rizado pp v(sal) from=5.9m to=6m
meas tran vdmax max v(d) from=5.9m to=6m
meas tran vclamp avg v(cl) from=5m to=6m
meas tran ipico max i(Lp) from=5.9m to=6m
meas tran ient avg i(vin) from=5m to=6m
let pm = v(dd)*i(Vm)
let prc = (v(cl)-v(vin))^2/1k
meas tran pmos avg pm from=5m to=6m
meas tran pclamp avg prc from=5m to=6m
let eta = vsal*vsal/10/(-12*ient)
print vsal  $ => 5,19 V
print rizado  $ => 67 mV ±5 %
print vdmax  $ => 36,9 V ±3 %
print vclamp  $ => 27,4 V ±2 %
print ipico  $ => 1,06 A ±2 %
print pmos  $ => 10,5 mW ±10 %
print pclamp  $ => 256 mW ±5 %
print eta  $ => 0,852 ±2 %
.endc
.end
```

La salida queda en 5,19 V, con el MOSFET aguantando 37 V de pico: más del doble de los 17,4 V de la teoría. El condensador del clamp se mantiene a 27,4 V, 15 V por encima de la entrada, y la resistencia del clamp disipa 0,26 W, algo más que la energía de la dispersión (0,22 W) porque el clamp también se come parte de la tensión reflejada mientras conduce. El rendimiento, del 85 %, es bastante peor que el del buck: el clamp, por sí solo, se lleva casi un 10 % de la potencia de salida. Por eso en un flyback **el acoplamiento del transformador lo es todo**: devanados intercalados, el secundario entre dos mitades del primario, cinta aislante fina. Un transformador bien hecho tiene dispersiones de menos del 1 %.

El clamp se diseña eligiendo su tensión: más alta, menos energía robada a la tensión reflejada pero más tensión en el MOSFET; más baja, al revés. Con 1 kΩ, el clamp queda unos 15 V por encima de la entrada; con 2,2 kΩ subiría y el MOSFET vería más.

## Regular a través de la barrera

El flyback de la simulación tiene `D` fijo, sin regulación. Un flyback real tiene un controlador en el primario (con su propio oscilador, su PWM y su protección de corriente) que necesita saber cuánto vale la salida, que está al otro lado de la barrera. La solución universal es la pareja **TL431 y optoacoplador**:

- El **TL431** es una referencia ajustable: conduce corriente de cátodo a ánodo cuando su patilla de referencia pasa de 2,495 V. Según la hoja de datos de Texas Instruments (SLVS543S), la versión A tiene una referencia de 2,470 a 2,520 V (±1 %) a 25 °C y necesita al menos 1 mA de corriente de cátodo para regular (0,6 mA máximo en la versión TL431AC, 1 mA en la estándar). Con un divisor de la salida a su patilla de referencia, el TL431 es un amplificador de error de mucha ganancia.
- El **optoacoplador** (un LED y un fototransistor en el mismo encapsulado, separados por un plástico transparente aislante) lleva esa corriente al primario como luz. El PC817 de Sharp aísla 5 kV eficaces, según su hoja de datos; su relación de transferencia de corriente (CTR: corriente del transistor dividida por la del LED) va del 50 % al 600 % con 5 mA en el LED según la tabla de la hoja, y Sharp lo vende clasificado en rangos más estrechos (A, B, C, D) para quien lo necesite.

```python
vref = 2.495
r_sup, r_inf = 10e3, 10e3
print(round(vref * (1 + r_sup / r_inf), 2))  # => 4.99
# Con las tolerancias del TL431A (±1 %) y resistencias del 1 %:
v_min = 2.470 * (1 + 0.99 * r_sup / (1.01 * r_inf))
v_max = 2.520 * (1 + 1.01 * r_sup / (0.99 * r_inf))
print(round(v_min, 2), round(v_max, 2))  # => 4.89 5.09
```

Con dos resistencias iguales de 10 kΩ, la salida se regula a 4,99 V, entre 4,89 y 5,09 V en el peor caso de tolerancias: dentro del ±5 % que pide USB. Para un cargador USB PD, el controlador del secundario cambia `r_inf` (conmutando resistencias en paralelo) para pasar a 9, 15 o 20 V.

La CTR del optoacoplador es el punto débil: una variación de 12 a 1 entre unidades (de 50 % a 600 %) es una variación de 12 a 1 en la **ganancia del lazo**. El lazo se compensa (capítulos 18 y 19) para que sea estable con el peor caso, y la CTR además baja con la temperatura y con los años, porque el LED envejece. La hoja del PC817 añade un aviso que conviene leer: con menos de 1 mA en el LED, la dispersión de la CTR aumenta. Por eso el TL431 lleva una resistencia en paralelo con el LED del opto, que le garantiza su mínimo de 1 mA aunque el opto pida poco.

!!! nota "Sin optoacoplador: regulación por el primario"
    Muchos cargadores baratos no llevan TL431 ni optoacoplador. Un tercer devanado en el primario (el auxiliar, que también alimenta el controlador) ve, durante el apagado, la tensión del secundario reflejada, y el controlador la mide ahí. Es la **regulación por el lado primario** (*primary-side regulation*): menos piezas, menos precisión (la caída del diodo y la dispersión enturbian la medida). Es suficiente para un cargador de 5 V; no para una fuente de laboratorio.

## El forward

El flyback guarda toda la energía en el núcleo en cada periodo, y eso lo limita: la energía almacenada es `½·L·I²`, y un núcleo con entrehierro solo admite cierta energía antes de saturar. Por encima de unos 100 W, los núcleos se hacen grandes y los picos de corriente, enormes. El **forward** usa el transformador como transformador: el secundario conduce **a la vez** que el primario, con los puntos en el mismo extremo, y la energía pasa sin almacenarse en el núcleo. Lo que hay en el secundario es un buck: un diodo que rectifica, un diodo de rueda libre y un filtro LC. La salida es la del buck multiplicada por la relación de vueltas:

```text
Vsal = n · D · Vin
```

El precio: el núcleo de un transformador se magnetiza un poco en cada encendido (la corriente magnetizante) y hay que **desmagnetizarlo** antes del siguiente, o el flujo crece periodo a periodo hasta saturar. Un forward clásico lleva un tercer devanado de reset con un diodo, que devuelve esa energía a la entrada y obliga a que `D` no pase de 0,5. Las variantes de mayor potencia (push-pull, medio puente, puente completo) usan el núcleo en los dos sentidos y no tienen ese problema. Y los cargadores de portátil y las fuentes de PC modernas usan muchas veces un convertidor **resonante LLC**, que conmuta con tensión cero en el MOSFET y consigue rendimientos altísimos; su análisis queda fuera de este libro.

Resumiendo, para una fuente aislada:

| Topología | Potencia típica | Componentes magnéticos | Lo que la caracteriza |
|---|---|---|---|
| Flyback | hasta unas decenas de vatios | un transformador con entrehierro | la más sencilla; muchas salidas con un solo núcleo |
| Forward | decenas a cientos de vatios | transformador y bobina de salida | menos rizado de salida; reset del núcleo |
| Puentes y LLC | cientos de vatios en adelante | transformador y bobinas | mejor rendimiento; más complejidad |

## Aislar de verdad

El flyback de 12 V de la mesa tiene un aislamiento **funcional**: separa las masas, pero nadie ha comprobado que aguante miles de voltios ni lo haría. Un aislamiento de **seguridad** frente a la red es otra cosa, y depende de detalles que no aparecen en el esquema:

- **Distancias.** Entre el primario y el secundario, en la placa y en el transformador, hay que dejar una distancia mínima por el aire (*clearance*, contra el arco) y por la superficie (*creepage*, contra la conducción a través de la suciedad y la humedad). Las fija la norma del producto según la tensión, el grado de contaminación y el tipo de aislamiento. En un cargador verás una ranura fresada en la placa bajo el optoacoplador y el transformador: es para alargar el camino por la superficie.
- **Materiales.** El hilo del secundario de un transformador de seguridad suele ser triple aislado, y entre devanados va cinta aislante con su tensión de ensayo.
- **El condensador Y.** Entre la masa del primario y la del secundario casi siempre hay un condensador pequeño, de tipo Y (homologado para que, si falla, falle abierto), que devuelve al primario el ruido que el transformador acopla por su capacidad entre devanados. Es la razón de que, al tocar la carcasa metálica de un portátil cargándose, a veces notes un cosquilleo: una corriente muy pequeña, limitada por norma, que pasa por ese condensador.
- **Ensayos.** Cada unidad se prueba en fábrica aplicando varios kilovoltios entre primario y secundario.

Ninguna de estas cosas se ve en un esquema ni se puede comprobar en casa, y por eso no se fabrican fuentes de red en una placa de prototipos. El capítulo 27 vuelve sobre ello.

## En la mesa

Monta el flyback de la figura: una bobina doble acoplada 1:1 de 2 × 100 µH (busca *coupled inductor* en tu proveedor; elige una con más de 1,5 A de saturación y que dé su acoplamiento o su dispersión en la hoja), el IRLZ44N, dos SS34 (el del secundario y el del clamp), un condensador de 10 nF y 50 V, una resistencia de 1 kΩ y ½ W para el clamp, un electrolítico de 100 µF y 16 V en la salida, un cerámico de 22 µF en la entrada y una carga de 10 Ω y 5 W. La puerta, desde el ATmega a 100 kHz con `OCR1A = 52` (un 33 %), con 22 Ω en serie y 10 kΩ a masa. Comprueba la polaridad de los devanados con la marca de punto de la hoja: si los conectas como en un forward, no saldrá casi nada.

Valores esperados (simulados, con el acoplamiento de 0,98 de la simulación; el de tu bobina cambiará el pico y la potencia del clamp): 5,2 V en la salida, unos 0,26 A de entrada, el drenador saltando hasta unos 37 V con el clamp a 27 V. Mide el drenador con la sonda en ×10 y el muelle de masa: verás una meseta a 17 V (la tensión reflejada) con un pico al principio, recortado por el clamp, y una oscilación al final cuando el secundario deja de conducir (si la carga es pequeña y el flyback entra en discontinuo). Comprueba también, con el multímetro en continuidad y la fuente **desconectada**, que no hay conexión entre las masas del primario y del secundario. La resistencia del clamp se calienta: es su trabajo.

## Avería

Otro montaje del mismo flyback funciona, da sus 5,2 V, pero el MOSFET se calienta mucho más que en el tuyo, y a los pocos minutos de prueba a plena carga deja de conmutar: ha quedado en cortocircuito entre drenador y fuente. En el osciloscopio, antes de que muriera, el drenador tenía una meseta plana en unos 55 V justo después de cada apagado. La resistencia del clamp estaba fría.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La resistencia del clamp fría dice que el clamp no estaba trabajando; la meseta plana a 55 V dice quién se comía la energía de la dispersión: el MOSFET, en **avalancha**, recortando el pico a su tensión de ruptura (el modelo tiene 55 V, la tensión máxima del IRLZ44N). Lo habitual: el diodo del clamp está al revés o tiene una soldadura abierta. Simulado sin el diodo del clamp:

```spice
Flyback sin clamp
.include potencia.lib
Vin vin 0 12
Cin vin 0 22u
Lp vin d 100u
Ls 0 a 100u
K1 Lp Ls 0.98
Vg g 0 PULSE(0 5 0 20n 20n 3.3u 10u)
Vm d dd 0
M1 dd g 0 0 MIRLZ44N
D2 a sal DSS34
C1 sal c 100u
RC1 c 0 50m
Rcarga sal 0 10
.control
tran 5n 6m 0 5n uic
meas tran vsal avg v(sal) from=5m to=6m
meas tran vdmax max v(d) from=5.9m to=6m
let pm = v(dd)*i(Vm)
meas tran pmos avg pm from=5m to=6m
print vsal  $ => 5,19 V
print vdmax  $ => 55,7 V ±2 %
print pmos  $ => 175 mW ±5 %
.endc
.end
```

La salida apenas cambia y el rendimiento hasta mejora un poco (la energía que antes quemaba el clamp, y parte de la reflejada que robaba, ahora se pierde solo en la avalancha), pero el MOSFET pasa de disipar 10 mW a 175 mW, diecisiete veces más, **concentrados en pulsos de avalancha** de unas decenas de nanosegundos con más de un amperio y 55 V. Cada pulso calienta la unión de golpe. La hoja de datos de un MOSFET especifica cuánta energía de avalancha aguanta (en un solo pulso y repetitiva, con condiciones de temperatura), y operar en avalancha repetitiva sin comprobarlo lo acaba matando, como aquí.

Comprueba el diodo del clamp con el multímetro en prueba de diodo: ánodo en el drenador, cátodo en el nodo del condensador. Cambia el MOSFET (el que estaba en cortocircuito ya no sirve) y verifica en el osciloscopio que el pico queda recortado en torno a 37 V antes de dejarlo a plena carga. La lección general: en un flyback, el pico del drenador se mira **siempre** con el osciloscopio el primer día, y el margen frente a la tensión del MOSFET se deja amplio.
</details>

## Resumen

- Un convertidor aislado pasa energía de la entrada a la salida a través de un campo magnético, sin conexión eléctrica; hace falta conmutar, porque un transformador solo transmite cambios. A más frecuencia, núcleo más pequeño.
- Un cargador de red: filtro, rectificador y condensador a unos 325 V, un flyback con su controlador y su MOSFET de alta tensión, rectificación en el secundario y realimentación con TL431 y optoacoplador. No se abre ni se mide enchufado.
- El flyback es un buck-boost con la bobina partida en dos devanados: `Vsal + Vf = n·Vin·D/(1 − D)`. Almacena la energía en el entrehierro del núcleo.
- El MOSFET de un flyback ve `Vin + V_reflejada` más el pico de la inductancia de dispersión. El clamp RCD absorbe ese pico; sin él, el MOSFET entra en avalancha.
- En la simulación, con un acoplamiento de 0,98, el clamp se lleva 0,26 W de 2,7 W: el acoplamiento del transformador decide el rendimiento de un flyback.
- La salida se regula con un TL431 en el secundario y un optoacoplador que cruza la barrera; la CTR del opto varía mucho y el lazo se compensa para el peor caso.
- El forward transmite la energía sin almacenarla y tiene un buck en el secundario: `Vsal = n·D·Vin`, con el núcleo que hay que desmagnetizar.
- El aislamiento de seguridad son distancias, materiales y ensayos que el esquema no muestra.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un flyback de cargador trabaja con 325 V en el condensador de entrada y da 5 V. Si eliges una relación de vueltas que refleje 100 V al primario, ¿cuántas vueltas de primario por cada una de secundario? ¿Qué D necesita? ¿Qué tensión aguanta el MOSFET?</summary>

```python
vin, vsal, vf, v_refl = 325.0, 5.0, 0.5, 100.0
np_ns = v_refl / (vsal + vf)
print(round(np_ns, 1))  # => 18.2
n = 1 / np_ns
d = (vsal + vf) / (n * vin + vsal + vf)
print(round(d, 3))  # => 0.235
print(round(vin + v_refl))  # => 425
```

Unas 18 vueltas de primario por cada una de secundario, con `D ≈ 0,24`, y el MOSFET aguantando 425 V más el pico de la dispersión, que el clamp limita a, por ejemplo, unos 100 V más: más de 500 V. Por eso los MOSFET de los cargadores son de 600 a 800 V. Una tensión reflejada mayor reduce la corriente del primario (para la misma potencia, `D` sube) pero sube la tensión del MOSFET; menor, al revés. Además, la tensión de red no siempre es 230 V: con el margen de entrada que exige un cargador universal (los de 100 a 240 V), el condensador puede estar entre unos 120 y 375 V, y `D` tiene que cubrir todo ese rango.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Por qué un flyback necesita entrehierro en el núcleo y un forward no?</summary>

Porque el flyback **almacena** la energía en el núcleo durante el encendido y la entrega en el apagado: la energía que transfiere en cada periodo es `½·L·I_pico²`, y tiene que caber en el núcleo sin saturarlo. La energía magnética se almacena sobre todo donde la permeabilidad es baja: en el aire. Un núcleo de ferrita sin hueco satura con muy poca energía; con un entrehierro de una fracción de milímetro, la inductancia baja, pero la corriente que satura el núcleo sube mucho más, y el producto `L·I²` (la energía) crece.

El forward transmite la energía en el instante: la corriente del secundario compensa casi toda la del primario y el flujo neto en el núcleo es solo el de la pequeña corriente magnetizante. No interesa almacenar nada; al contrario, cuanto mayor sea la inductancia magnetizante (sin entrehierro), menor es esa corriente y menos energía hay que tirar en el reset. La bobina de salida del forward sí almacena energía, como la de un buck, y esa sí lleva entrehierro.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para alimentar un sensor aislado con 5 V y 20 mA desde los 5 V de una placa, «un flyback con un controlador integrado, un transformador hecho a mano y un TL431 con optoacoplador». ¿Qué le contestas?</summary>

Que es mucho circuito para 0,1 W. Para potencias tan pequeñas existen **módulos convertidores aislados** completos (de 1 o 2 W, en un encapsulado del tamaño de un circuito integrado grande, de 5 V a 5 V aislados) y controladores integrados de *push-pull* sin realimentación que mueven un transformador pequeño comercial con relación fija: la salida no está regulada con precisión, pero con una carga constante varía poco, y si hace falta, se añade un regulador lineal en el secundario (capítulo 5).

El diseño propuesto obliga a fabricar y caracterizar un transformador, compensar un lazo con un optoacoplador de CTR incierta y gestionar el clamp. Merece la pena cuando hay muchos vatios, varias salidas o un coste de fabricación en serie que optimizar; para un sensor, el módulo hecho es más fiable, ocupa menos y su aislamiento viene certificado en la hoja. Lo que sí hay que mirar en ese módulo es su tensión de aislamiento y si es funcional o de seguridad.
</details>
