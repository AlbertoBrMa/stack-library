# Esquemas de conexión a tierra

El capítulo 10 dejó una condición: si falla el aislamiento de un aparato, su carcasa no puede quedarse por encima de 50 V (24 V en un local mojado) más tiempo del que aguanta el cuerpo. Cómo se cumple depende de dos decisiones que se toman muy lejos del enchufe: qué se hace con el neutro del transformador que alimenta la instalación y a dónde se llevan las masas de los aparatos. Las combinaciones posibles son los **esquemas de conexión a tierra**, y cada una cambia por completo el camino de la corriente de defecto, su valor y el aparato que tiene que cortarla.

Este capítulo recorre los esquemas TT, TN (en sus variantes S, C y C-S) e IT de la ITC-BT-08 con la vivienda de referencia y la red de baja tensión del capítulo 3: el bucle de defecto de cada uno, cuánta corriente circula y qué tensión de contacto aparece, por qué en un esquema TT el magnetotérmico no protege a las personas y en un TN sí, qué tiene de especial el IT de un quirófano y por qué las viviendas españolas son TT por reglamento. El capítulo 15 de *Sistemas eléctricos de potencia* estudió el régimen de neutro de una red de media tensión; aquí se baja al último tramo, el de baja tensión, donde además de la red hay personas.

## Dos letras: el neutro y las masas

La ITC-BT-08 nombra cada esquema con letras:

- La **primera** dice qué hace la alimentación con la tierra: **T**, un punto (normalmente el neutro) unido directamente a tierra; **I**, todas las partes activas aisladas de tierra, o un punto unido a través de una impedancia.
- La **segunda** dice a dónde van las masas de la instalación: **T**, a una toma de tierra propia, independiente de la de la alimentación; **N**, al punto de la alimentación puesto a tierra (el neutro) mediante conductores de protección.
- Las **siguientes**, solo en los TN, dicen si el neutro y el conductor de protección van separados (**S**) o combinados en un único conductor, el **CPN** (o PEN: **C**).

Quedan cinco esquemas: TT, TN-S, TN-C, TN-C-S e IT. Todos tienen algo en común: las masas siempre están unidas a algo (una toma de tierra o el neutro), porque una masa suelta se queda a la tensión que le dé el defecto. Lo que cambia es **por dónde vuelve la corriente de defecto a la fuente**, y eso decide todo lo demás.

## El esquema TT

Es el de la vivienda de referencia y el de cualquier instalación alimentada desde la red pública de baja tensión en España. El neutro del transformador del centro de transformación está unido a una toma de tierra (la **tierra de servicio**, de resistencia RB) y las masas de la vivienda, a otra, la del anillo de su cimentación (RA). Entre las dos solo hay terreno.

![Esquema TT. A la izquierda, el secundario del transformador con las fases L1, L2 y L3 y el neutro N, que se extienden hacia la derecha. Junto al transformador, el neutro baja a su toma de tierra, la resistencia RB, clavada en el terreno. A la derecha, un receptor alimentado entre L1 y N, dentro de una caja que es su masa; la masa baja a su propia toma de tierra, la resistencia RA. Un rayo marca un defecto entre la fase y la masa. Una línea gruesa azul con flecha sigue la corriente de defecto: sale por L1, entra en el receptor, pasa a la masa por el defecto, baja por RA al terreno, recorre el terreno hasta RB y sube por RB hasta el neutro del transformador.](figures/11-tt-loop.svg "Esquema TT: la corriente de defecto vuelve por el terreno, a través de RA y RB")

Sigue la corriente cuando la fase toca la carcasa: sale del transformador por la fase, atraviesa el defecto, baja por el conductor de protección y por RA al terreno, cruza el terreno y sube por RB al neutro. El bucle tiene la impedancia de la red y de los cables (unas décimas de ohmio, del orden de 0,6 Ω hasta el final de un circuito de la vivienda, como se verá abajo) y, en serie, **RA + RB**, decenas de ohmios. Las tomas de tierra mandan. Con la tierra de la vivienda de referencia (RA = 10 Ω, capítulo 13) y una tierra de servicio en el centro de transformación de RB = 20 Ω:

```python
U0 = 230.0                     # V, tensión simple
RA, RB = 10.0, 20.0            # Ω: tierra de la vivienda y tierra de servicio del CT
Z_CABLES = 0.58                # Ω, red, derivación individual y circuito, ida y vuelta (abajo)

i_defecto = U0 / (RA + RB + Z_CABLES)
u_masa = RA * i_defecto        # tensión de defecto: la masa respecto a la tierra lejana
u_neutro = RB * i_defecto      # cuánto sube el neutro del CT respecto a la tierra lejana
print(round(i_defecto, 2))  # => 7.52
print(round(u_masa, 1))  # => 75.2
print(round(u_neutro, 1))  # => 150.4
```

Siete amperios y medio. Para un magnetotérmico de 16 A eso no es un defecto: es menos que su corriente asignada, y no dispararía nunca. Mientras tanto, la carcasa estaría a 75 V respecto a la tierra lejana, por encima de los 50 V, indefinidamente. Esa es la lección del esquema TT: **la corriente de defecto es demasiado pequeña para las protecciones de sobreintensidad**, porque la limitan las resistencias de tierra.

### La condición del TT: RA · Ia ≤ U

La ITC-BT-24 (apartado 4.1.2) pide en un esquema TT:

`RA · Ia ≤ U`

con RA la resistencia de la toma de tierra más la de los conductores de protección, U la tensión límite convencional (50 V, o 24 V en locales conductores) e Ia la corriente que asegura el disparo de la protección: la sensibilidad IΔn si es un diferencial; la de disparo en 5 s como máximo si es un automático de tiempo inverso. La lectura física es directa: si por RA circula justo la corriente que hace saltar la protección, la masa no puede pasar de U. Por debajo de esa corriente la masa está por debajo de U; por encima, la protección corta.

Con un automático, la GUÍA-BT-24 hace la cuenta para uno de 25 A: su corriente de disparo en 5 s es del orden de 5 In, 125 A, y con 24 V saldría RA ≤ 0,2 Ω, «que debería garantizarse a lo largo de toda la vida útil de la instalación». Ningún electrodo doméstico se acerca a eso, y por eso la guía concluye que en la práctica los dispositivos de sobreintensidad no sirven para los contactos indirectos en TT. Con un diferencial, en cambio:

```python
for u_limite in (50, 24):
    for i_dn in (0.03, 0.3):
        print(u_limite, "V,", i_dn * 1000, "mA: RA máxima", round(u_limite / i_dn), "Ω")
print(round(50 / 0.03))  # => 1667
print(round(24 / 0.3))  # => 80
```

Con 30 mA, la toma de tierra puede llegar a 1667 Ω (800 Ω en un local mojado). La vivienda de referencia, con 10 Ω, va sobradísima; el margen sirve para que siga cumpliendo cuando el terreno se seque o el electrodo se corroa (capítulo 13). Y el tiempo: la corriente de defecto, 7,5 A, es 250 veces IΔn, así que el diferencial corta en 40 ms como mucho, muy por debajo de los 0,2 s que la UNE-HD 60364-4-41 fija para un circuito final en TT a 230 V (lo recoge la GUÍA-BT-24).

La ITC-BT-24 añade dos reglas que se entienden con el bucle delante: todas las masas protegidas por un mismo diferencial van unidas a la **misma** toma de tierra (si no, cada masa tendría su propia RA y la condición se complicaría), y el neutro de cada transformador o generador se pone a tierra.

### Lo que sube el neutro

La tercera cifra del cálculo es fácil de pasar por alto: durante el defecto, el neutro del centro de transformación sube 150 V respecto a la tierra lejana, porque la corriente atraviesa RB. Todos los vecinos colgados de ese transformador ven su neutro a 150 V durante los 40 ms que tarda el diferencial. En un TT eso no les afecta, porque sus masas no están unidas al neutro sino a sus propias tomas de tierra, que siguen a potencial de tierra: **un defecto en una casa no se transmite a las masas de otra**. Es la gran virtud del esquema TT, y también lo que lo hace robusto frente a un neutro de la red cortado (capítulo 26): las masas no dependen del neutro.

## Los esquemas TN

En un esquema TN las masas no van a una toma de tierra propia, sino al neutro de la alimentación, que sí está a tierra. Hay tres variantes:

- **TN-S**: el neutro (N) y el conductor de protección (PE) van separados desde el transformador hasta el último receptor.
- **TN-C**: un único conductor CPN hace de neutro y de protección en toda la instalación.
- **TN-C-S**: CPN desde el transformador hasta un punto (la entrada del edificio, normalmente), y separados a partir de ahí. Una vez separados, la ITC-BT-18 (apartado 7) prohíbe volver a unirlos aguas abajo.

![Esquema TN-C-S. A la izquierda, el secundario del transformador con las fases L1, L2 y L3 y el conductor PEN, que combina neutro y protección; el PEN está unido a la toma de tierra RB junto al transformador. A mitad de camino, el PEN se separa en dos conductores: el neutro N y el conductor de protección PE. A la derecha, un receptor alimentado entre L1 y N, con su masa unida al PE; no hay toma de tierra propia. Un rayo marca un defecto entre fase y masa. Una línea gruesa azul sigue la corriente de defecto: sale por L1, pasa por el defecto a la masa, vuelve por el PE hasta el punto de separación, sigue por el PEN y llega al neutro del transformador sin pasar por el terreno.](figures/11-tn-loop.svg "Esquema TN-C-S: la corriente de defecto vuelve por conductores, sin pasar por el terreno")

Ahora el bucle de defecto es todo metálico: fase, defecto, conductor de protección, CPN y neutro del transformador. La ITC-BT-08 lo dice así: en un TN, un defecto franco fase-masa **es un cortocircuito**. La corriente ya no la limitan las tomas de tierra, sino la impedancia del bucle Zs, y es lo bastante grande para que la corte el magnetotérmico. La condición de la ITC-BT-24 (apartado 4.1.1) es:

`Zs · Ia ≤ U0`

con Ia la corriente que hace disparar la protección en el tiempo de su tabla 1: **0,4 s** para U0 = 230 V, 0,2 s para 400 V y 0,1 s por encima. Para un automático de curva C, que dispara en modo instantáneo entre 5 y 10 veces su corriente asignada (capítulo 15), se toma el extremo prudente, 10 In.

Haz la cuenta con la vivienda de referencia **como si** la red la alimentara en TN-C-S, como es habitual en otros países. El bucle hasta la caja de protección y medida lo calcula el capítulo 3 a partir de la norma particular de e-distribución: 0,0804 + j0,0393 Ω con los conductores a 90 °C, el caso de corriente mínima. Detrás van la derivación individual (20 m) y el circuito C2 de tomas, de 2,5 mm² con su conductor de protección de la misma sección, hasta un enchufe a 25 m. Es un ejemplo aparte, con números redondos: la derivación, de 10 mm² de cobre, y no la de 16 mm² que fija el capítulo 7 (con ella, y los 24 m reales de C2, la corriente de defecto subiría a unos 435 A y la longitud máxima a 79 m; las conclusiones no cambian). El cobre, a 70 °C:

```python
import math

RHO_CU_70 = 0.0172 * (1 + 0.00393 * 50)   # Ω·mm²/m
R_RED, X_RED = 0.0804, 0.0393              # Ω, bucle hasta la CPM (capítulo 3, caso mínimo)


def r_ida_vuelta(longitud, seccion):
    return 2 * longitud * RHO_CU_70 / seccion


r_di = r_ida_vuelta(20, 10)
r_c2 = r_ida_vuelta(25, 2.5)
zs = math.hypot(R_RED + r_di + r_c2, X_RED)
i_defecto = U0 / zs
print(round(zs, 3))  # => 0.576
print(round(i_defecto))  # => 400
print(i_defecto >= 10 * 16)  # => True
```

Cuatrocientos amperios, dos veces y media lo que necesita el C16 para disparar al instante: el defecto se corta en una o dos centésimas de segundo sin diferencial. La misma cuenta, al revés, da la **longitud máxima** del circuito para que el automático siga protegiendo a las personas, porque cada metro de cable añade impedancia al bucle:

```python
zs_max = U0 / (10 * 16)                        # Ω, ITC-BT-24: Zs · Ia ≤ U0
r_libre = math.sqrt(zs_max**2 - X_RED**2) - R_RED - r_di
longitud_max = r_libre / (2 * RHO_CU_70 / 2.5)
print(round(zs_max, 4))  # => 1.4375
print(round(longitud_max))  # => 77
```

Hasta 77 m de C2 está protegido por el propio magnetotérmico; más allá, la corriente de defecto no llegaría a 160 A y el C16 podría tardar segundos. El capítulo 16 vuelve sobre esta longitud máxima, que también limita la protección contra cortocircuitos.

¿Y la tensión de contacto? La corriente de defecto vuelve por el conductor de protección, y su caída de tensión es la que toma la masa respecto al borne principal de tierra del edificio, al que están unidas las tuberías y la estructura (la conexión equipotencial principal, ITC-BT-18):

```python
r_pe = r_c2 / 2 + r_di / 2       # solo el conductor de protección, del enchufe al borne principal
print(round(i_defecto * r_pe))  # => 99
```

Noventa y nueve voltios. Mucho más que los 75 V del TT, pero durante centésimas de segundo, no indefinidamente: la tabla de la ITC-RAT-13 del capítulo 10 admite más de 600 V durante 0,1 s. Es la filosofía opuesta al TT: **tensión de contacto alta, pero corte inmediato por el propio magnetotérmico**. Si la sección del conductor de protección fuera igual a la de fase en todo el bucle, la tensión de contacto rondaría la mitad de U0 (unos 115 V), una cifra que conviene tener de referencia.

### El punto débil: el CPN

En un TN-C o en el tramo TN-C de un TN-C-S, el CPN lleva la corriente de retorno de todas las cargas y además es la referencia de las masas. Si se corta, las masas que cuelgan de él quedan unidas, a través de las propias cargas, a la fase: una lavadora parada con su carcasa en el CPN cortado está a 230 V. Por eso la ITC-BT-18 (apartado 7) exige que el CPN tenga al menos 10 mm² (salvo cables concéntricos especiales), que esté aislado y que la parte TN-C **no** esté protegida por un diferencial: un diferencial que corta el CPN dejaría las masas sin protección justo al disparar. La ITC-BT-24 lo repite: en TN-C no se pueden usar diferenciales, y en un TN-C-S el conductor de protección se conecta al CPN aguas arriba del diferencial.

La red de un esquema TN tiene que cumplir además las condiciones del apartado 2 de la ITC-BT-08: neutro de sección suficiente en todo el recorrido, puesto a tierra en los extremos de las derivaciones de más de 200 m, **resistencia de tierra del neutro de 5 Ω como mucho** cerca del centro de transformación y en los últimos 200 m de cada derivación, y **2 Ω como mucho** para el conjunto de todas sus tomas. Compáralo con los 20 Ω de la tierra de servicio de este libro: un TN exige una red con muchas tomas de tierra del neutro y muy bajas, porque cuando el neutro sube (por un defecto o por el desequilibrio de las cargas), suben con él todas las masas conectadas a él, las de todos los edificios. El TN traslada la seguridad de cada casa a la red de la distribuidora.

## El esquema IT

En el IT, ningún punto de la alimentación está unido directamente a tierra: el transformador queda aislado o unido a tierra a través de una impedancia alta, y las masas van a su toma de tierra. Un **primer defecto** fase-masa no encuentra camino de vuelta metálico. Solo puede cerrar el bucle por la impedancia del neutro, si la hay, y por las **capacidades** de las otras fases y de los cables respecto a tierra, que son pequeñas.

![Esquema IT. A la izquierda, el secundario del transformador con L1, L2, L3 y N; el neutro está unido a tierra a través de una impedancia Z alta y de la toma RB. En medio, tres pequeños condensadores, uno por fase, unen cada fase con el terreno: son las capacidades de los cables respecto a tierra. A la derecha, un receptor entre L1 y N con su masa unida a su toma de tierra RA. Un rayo marca un defecto entre fase y masa. Una línea azul discontinua sigue la pequeña corriente del primer defecto: sale por L1, pasa a la masa, baja por RA, cruza el terreno y vuelve a las fases sanas a través de sus capacidades.](figures/11-it-first-fault.svg "Esquema IT: el primer defecto solo cierra el bucle por las capacidades de las fases sanas")

En una red trifásica aislada con una capacidad C por fase respecto a tierra, un defecto franco de una fase a tierra lleva las otras dos a la tensión compuesta respecto a tierra, y la corriente de defecto es la suma de las corrientes capacitivas de las fases sanas, `3 ω C U0` (el capítulo 15 de *Sistemas eléctricos de potencia* lo deduce con componentes simétricas). Con un microfaradio por fase, una cifra de ejemplo para una instalación de tamaño medio:

```python
C_FASE = 1e-6                             # F por fase respecto a tierra, ejemplo
i_primer = 3 * 2 * math.pi * 50 * C_FASE * U0
print(round(i_primer * 1000))  # => 217
print(round(RA * i_primer, 2))  # => 2.17
```

Doscientos diecisiete miliamperios y dos voltios en la masa: inofensivo. Por eso la ITC-BT-24 (4.1.3) dice que con un solo defecto «no es imperativo el corte»: la instalación sigue funcionando, y la condición `RA · Id ≤ UL` se cumple con holgura. La ITC-BT-08 añade que puede ser necesario limitar la extensión de la instalación (más cable, más capacidad, más corriente) y recomienda no distribuir el neutro.

El precio es el **segundo defecto**. Con una fase ya en tierra, un defecto en otra fase es un cortocircuito entre fases a través de las dos masas, y entonces hay que cortar como en un TN (si las masas comparten conductor de protección, con `2 · Zs · Ia ≤ U`) o como en un TT (si tienen tierras separadas). Para que nunca se llegue a eso, el IT lleva un **controlador permanente de aislamiento** que vigila la resistencia de la red a tierra y avisa, con señal acústica o visual, en cuanto aparece el primer defecto, para buscarlo y repararlo con la instalación en marcha.

Ese es su uso: donde cortar es peor que el riesgo de seguir. La ITC-BT-38 exige en cada quirófano un **transformador de aislamiento** y un **dispositivo de vigilancia del nivel de aislamiento**, con su alarma dentro del quirófano: un defecto en un equipo de soporte vital no puede dejarlo sin tensión en mitad de una operación. Lo mismo vale para procesos industriales que no admiten una parada imprevista, siempre que haya personal que atienda la alarma.

## Los cinco, comparados

| | TT | TN-S | TN-C | IT |
|---|---|---|---|---|
| Corriente de un defecto fase-masa | Pequeña (limitada por RA + RB) | De cortocircuito | De cortocircuito | Muy pequeña (capacitiva) el primero |
| Quién corta | Diferencial | Magnetotérmico o fusible (o diferencial) | Magnetotérmico o fusible; diferencial prohibido | Nadie el primero; el segundo, como TN o TT |
| Tensión de contacto | Hasta U0·RA/(RA+RB), corte en 0,2 s | Del orden de U0/2, corte en 0,4 s | Del orden de U0/2, corte en 0,4 s | Unos voltios el primer defecto |
| Depende de la red | Poco: solo de que el neutro esté a tierra | Del PE hasta el transformador | Del CPN, que no se puede cortar | De vigilar el aislamiento |
| Uso típico en España | Red pública de BT: viviendas, locales | Instalaciones con su propio centro de transformación | Tramos de distribución con CPN | Quirófanos, procesos que no pueden parar |

El TN-C-S combina las dos columnas de TN: lo dicho para el CPN vale hasta el punto de separación, y lo del TN-S desde ahí.

## Por qué en España las viviendas son TT

La ITC-BT-08 (apartado 1.4) lo dice sin margen: las redes públicas de baja tensión tienen el neutro puesto a tierra «por prescripción reglamentaria», y el esquema de las instalaciones alimentadas directamente desde ellas **es el TT**. Solo quien tiene su propio centro de transformación puede elegir entre TT, TN e IT, y cualquier instalación puede crear una parte en IT con un transformador de aislamiento. La ITC-BT-26 repite que las viviendas se consideran alimentadas en TT, y la ITC-BT-25 prevé el caso excepcional de una vivienda en otro esquema «que eventualmente pudiera autorizarse».

Las cuentas de este capítulo dan las razones de fondo:

- **Independencia de la red.** En TT, la seguridad de cada instalación depende de su toma de tierra y de su diferencial, que están en el edificio y se verifican en él (capítulo 25). En TN depende además de que el CPN de la red llegue intacto y de que las tomas de tierra del neutro cumplan 5 Ω y 2 Ω durante décadas, algo que la instalación no controla.
- **Un defecto no se propaga.** Los 150 V que sube el neutro durante un defecto no llegan a las masas de los vecinos; en TN, sí.
- **El diferencial de 30 mA ya es obligatorio** en las viviendas para los contactos directos (capítulo 10), así que la protección contra contactos indirectos en TT no cuesta un aparato más.

El precio también está a la vista: cada edificio necesita su toma de tierra, y la protección contra contactos indirectos descansa en un aparato, el diferencial, que tiene que funcionar. Por eso la ITC-BT-18 pide revisar la toma de tierra cada año y por eso el botón de prueba del diferencial está ahí para pulsarlo (capítulo 12).

## Con el ordenador: TT y TN en ngspice

La misma vivienda, el mismo defecto en el enchufe del final de C2, en los dos esquemas. La netlist reparte el bucle hasta la caja de protección y medida, 0,08 Ω, entre la fase y el neutro (se desprecia su reactancia, que pesa poco al lado de la resistencia de C2), y pone la derivación individual y C2 con los valores de arriba: 0,0412 Ω y 0,2058 Ω por conductor. El borne principal de tierra es el nudo `bpt`. En el TT va a RA; en el TN, al neutro de la red por el conductor de protección de la derivación individual y el CPN. Con `alter` se pasa de un esquema a otro:

```spice
Defecto fase-masa al final de C2: esquema TT frente a TN-C-S
VRED l0 n0 230
RB n0 0 20
RFRED l0 l1 0.04
RFDI l1 l2 0.04116
RFC2 l2 l3 0.20580
RDEF l3 masa 1m
RPEC2 masa bpt 0.20580
RA bpt 0 10
RPEDI bpt pen 0.04116
RCPN pen n1 1e9
RNRED n1 n0 0.04
.control
op
let id_tt = (v(l3) - v(masa)) / 1m
let uc_tt = v(masa)
print id_tt  $ => 7,54 A
print uc_tt  $ => 77,0 V
alter RA 1e9
alter RCPN 1m
op
let id_tn = (v(l3) - v(masa)) / 1m
let uc_tn = v(masa) - v(bpt)
print id_tn  $ => 401 A
print uc_tn  $ => 82,5 V
.endc
.end
```

El TT da 7,54 A y 77,0 V: lo de antes, con la tensión de la masa algo mayor porque ahora incluye la caída en su conductor de protección. El TN, 401 A (algo más que los 400 A de Python, que contaba la reactancia de la red) y 82,5 V entre la masa y el borne principal, por la caída en el conductor de protección de C2. La cifra de Python, 99 V, sumaba también la caída en el conductor de protección de la derivación individual, porque medía la masa respecto al neutro de la red; aquí se mide respecto al borne principal de tierra, que es lo que toca la otra mano de quien agarra el aparato y el grifo a la vez. Cambiar la referencia cambia la tensión de contacto: por eso la conexión equipotencial principal une al borne todo lo metálico que entra en el edificio.

## Avería

En la vivienda de referencia, el diferencial ID1 (C1 a C5) salta cada vez que alguien enciende el horno, aunque el horno sea nuevo. Con el horno desenchufado salta igual al poner en marcha la placa. Con cargas pequeñas (luces, la televisión) no salta nunca. La empresa instaladora comprueba los receptores uno a uno y no encuentra fugas: todos dan más de 1 MΩ de aislamiento. Al abrir la caja de registro del circuito C3 encuentra que, en una reforma, alguien unió el neutro y el conductor de protección en un empalme «porque sobraba un cable».

Datos: el neutro, desde ese empalme hasta el neutro del transformador, tiene unos 0,13 Ω (C3 de 6 mm², la derivación individual y la red); el camino del conductor de protección hasta el neutro del transformador es el borne principal, RA = 10 Ω, el terreno y RB = 20 Ω. El horno consume 13 A y la placa, unos 20 A. Explica el síntoma.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Aguas abajo del diferencial, el neutro y el conductor de protección están unidos, así que la corriente de retorno de las cargas de C3 tiene dos caminos: el neutro, que pasa por el diferencial, y el conductor de protección, que no pasa por él y vuelve al transformador por RA, el terreno y RB. Se reparte en proporción inversa a las resistencias:

```python
r_neutro, r_tierras = 0.13, 30.0
for carga, i in (("televisión", 0.5), ("horno", 13), ("placa", 20)):
    fuga_ma = i * r_neutro / (r_neutro + r_tierras) * 1000
    print(carga, round(fuga_ma, 1), "mA")
print(round(13 * 0.13 / 30.13 * 1000, 1))  # => 56.1
```

El 0,4 % de la corriente de retorno se escapa por el conductor de protección. Con medio amperio son 2 mA, que el diferencial no ve; con el horno, 56 mA, y con la placa, 86 mA: más de 30 mA, así que dispara, y hace bien, porque para él es corriente que no vuelve. El empalme es además peligroso: con el neutro unido al conductor de protección, cualquier corte del neutro aguas arriba del empalme deja las masas de toda la vivienda unidas al neutro de las cargas, es decir, a la fase a través de ellas. La ITC-BT-18 (apartado 7) prohíbe volver a unir el neutro y el conductor de protección una vez separados. La solución es deshacer el empalme y llevar cada conductor a su borne, trabajo de una empresa instaladora; no cambiar el diferencial por uno «menos sensible», que solo escondería el error.
</details>

## Resumen

- La ITC-BT-08 nombra los esquemas con dos letras: qué hace la alimentación con la tierra (T o I) y a dónde van las masas (T o N); en los TN, S o C según el neutro y el conductor de protección vayan separados o combinados en el CPN.
- TT: la corriente de defecto vuelve por el terreno, limitada por RA + RB (7,5 A en la vivienda de referencia); el magnetotérmico no la ve. Condición RA · Ia ≤ U: con 30 mA, RA ≤ 1667 Ω (800 Ω en locales mojados). Un defecto sube el neutro de la red, pero no las masas de los vecinos.
- TN: el defecto es un cortocircuito (unos 400 A al final de C2); lo corta el magnetotérmico si Zs · Ia ≤ U0, en 0,4 s a 230 V. La tensión de contacto ronda la mitad de U0, pero dura poco. El circuito tiene una longitud máxima protegida (77 m para C2 con un C16 en el ejemplo).
- El CPN no se corta ni se protege con diferencial (ITC-BT-18 y 24), y una red TN exige tierras del neutro de 5 Ω y 2 Ω (ITC-BT-08).
- IT: el primer defecto solo cierra por las capacidades (unos cientos de miliamperios); se vigila con un controlador de aislamiento y se corta al segundo. Es el esquema de los quirófanos (ITC-BT-38).
- Las instalaciones alimentadas desde la red pública de BT son TT por reglamento (ITC-BT-08, 1.4); solo con centro de transformación propio se elige otro esquema.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un esquema TT, ¿por qué no basta con un magnetotérmico de 10 A para proteger contra los contactos indirectos un circuito de alumbrado, si su curva B dispara al instante con solo 50 A?</summary>

Porque la corriente de defecto en TT la limitan las resistencias de tierra, no la del cable. Con RA = 10 Ω y RB = 20 Ω, un defecto franco da unos 7,5 A, muy lejos de los 50 A de disparo instantáneo (y por debajo incluso de la corriente asignada de 10 A): el automático no se entera. Para que lo hiciera, la condición RA · Ia ≤ 50 V con Ia = 50 A pediría RA ≤ 1 Ω, y aun así la corriente sería 230/(1 + 20) ≈ 11 A, que tampoco llega a 50 A, porque RB también cuenta. En TT la protección de las personas es cosa del diferencial; el magnetotérmico protege el cable.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula, para la misma vivienda alimentada hipotéticamente en TN-C-S, la longitud máxima del circuito C1 de alumbrado (1,5 mm², automático de 10 A curva C) para que el propio automático proteja contra contactos indirectos.</summary>

La condición es Zs · Ia ≤ U0 con Ia = 10 · 10 = 100 A, así que Zs ≤ 2,3 Ω. Del bucle disponible se restan la red y la derivación individual, y lo que queda es para los dos conductores de C1:

```python
zs_max_c1 = 230 / (10 * 10)
libre = math.sqrt(zs_max_c1**2 - X_RED**2) - R_RED - r_di
print(round(libre / (2 * RHO_CU_70 / 1.5)))  # => 78
```

Unos 78 m. Es casi lo mismo que los 77 m de C2: la sección es menor, pero el automático también, y las dos cosas se compensan. En una vivienda ningún circuito llega a esas longitudes, pero en una nave o en un alumbrado exterior sí, y entonces hay que subir la sección o poner un diferencial.
</details>

<details class="ej" markdown="1">
<summary>3. Un fabricante de cargadores para coche eléctrico publica en su manual: «Instalación válida para esquemas TN; en esquemas TT, añada una pica de tierra exclusiva para el cargador». Te piden revisar si eso encaja en una vivienda española. ¿Qué dirías?</summary>

En una vivienda española el esquema es TT y la ITC-BT-24 pide que todas las masas protegidas por un mismo diferencial vayan a la **misma** toma de tierra. Una pica exclusiva para el cargador, separada del anillo del edificio, crearía dos tierras distintas en la misma instalación: un defecto en el coche pondría su carcasa a la tensión que dé su pica, mientras el resto de las masas (y el suelo del garaje, unido a la estructura) siguen con la del edificio, y entre las dos puede haber decenas de voltios. Si el cargador necesita una tierra mejor, se mejora la del edificio o se demuestra que la existente cumple RA · Ia ≤ U con su diferencial. Recomendaciones así suelen pensar en redes TN-C-S, donde una toma de tierra separada evita que el coche quede unido a un CPN que podría cortarse; en TT ese problema no existe, porque no hay CPN. El capítulo 23 trata la ITC-BT-52, que es la que manda en la recarga.
</details>
