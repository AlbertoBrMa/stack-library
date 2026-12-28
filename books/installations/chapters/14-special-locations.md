# Locales especiales

Las reglas de los capítulos 10 a 13 suponen a una persona de pie, con zapatos, sobre un suelo seco: la impedancia convencional del cuerpo, la resistencia del calzado y del suelo y una tensión límite de 50 V. En un baño, nada de eso se cumple. La persona está descalza, mojada, a veces sumergida; toca a la vez un grifo unido a las tuberías del edificio y un radiador toallero unido al conductor de protección; y el agua le pone en contacto con todo. En una piscina, el cuerpo está dentro del medio conductor. En una obra, el suelo es barro y las herramientas se arrastran por él.

El Reglamento responde a esos casos con instrucciones propias: la ITC-BT-27 para los locales con bañera o ducha, la ITC-BT-30 para los húmedos y mojados, la ITC-BT-31 para piscinas y fuentes, la ITC-BT-33 para las obras y la ITC-BT-36 para la muy baja tensión, que es la herramienta común de todas. Este capítulo no las resume artículo por artículo, sino que busca la lógica que las une: **dividir el espacio según lo cerca que está el agua**, bajar la tensión que puede aparecer, **igualar los potenciales** de todo lo que se puede tocar a la vez y, donde ni eso basta, alimentar con muy baja tensión desde una fuente aislada. Como en todo el libro, es para entender y calcular: lo que aquí se describe lo proyecta y ejecuta una empresa instaladora.

## Por qué el agua cambia las cuentas

El capítulo 10 contaba que la impedancia del cuerpo es sobre todo la de la piel, que baja cuando la piel está mojada y cuando el área de contacto es grande, y que la resistencia de los pies depende del calzado y del suelo. En una ducha, el calzado no existe y el suelo es un plato mojado unido a un desagüe; en una bañera, el contacto es el cuerpo entero.

Con los números convencionales del capítulo 10 (cuerpo de 1000 Ω, calzado de 2000 Ω por pie y contacto de cada pie con el suelo de tres veces la resistividad superficial), la diferencia entre una persona calzada sobre un suelo seco y una descalza sobre un suelo mojado se ve enseguida:

```python
def corriente_ma(u, rho_suelo, calzado=True):
    pie = (2000 if calzado else 0) + 3 * rho_suelo
    return u / (1000 + pie / 2) * 1000

print(round(corriente_ma(50, 1000)))  # => 14
print(round(corriente_ma(50, 50, calzado=False)))  # => 47
print(round(corriente_ma(24, 50, calzado=False)))  # => 22
```

Con 50 V, una persona calzada sobre un suelo seco recibe 14 mA; descalza sobre un suelo mojado (50 Ω·m es una resistividad baja, propia de un suelo empapado, elegida como ejemplo), 47 mA, más del triple; con 24 V, todavía 22 mA. Estas cuentas no reproducen las de la norma internacional en la que se apoya el Reglamento, que no es pública, pero muestran la dirección: con el cuerpo mojado y descalzo, la misma tensión hace mucho más daño y hay que bajarla. De ahí los **24 V**: la ITC-BT-18 (apartado 9) pide que la resistencia de tierra no permita tensiones de contacto de más de 24 V en un local o emplazamiento conductor y de 50 V en los demás, y la ITC-BT-33 aplica 24 V a las obras. Y en un baño, los volúmenes más próximos al agua solo admiten muy baja tensión de 12 V en alterna.

Hay una segunda diferencia, menos evidente: en un baño hay muchas **partes conductoras ajenas a la instalación** (tuberías metálicas de agua y desagüe, la propia bañera si es de acero o de fundición, la estructura) que llegan a tierra por su cuenta, por un camino distinto del conductor de protección. Si una masa sube de potencial por un defecto y una tubería no, la persona que las toca a la vez queda entre las dos, y en un baño el contacto es bueno. La respuesta no es una tierra mejor, sino que **las dos suban juntas**: la conexión equipotencial suplementaria.

## Los volúmenes del baño (ITC-BT-27)

La ITC-BT-27 divide un local con bañera o ducha en cuatro **volúmenes**, de más a menos peligroso:

- **Volumen 0**: el interior de la bañera o del plato de ducha. En una ducha sin plato, el suelo hasta 5 cm de altura en un radio de 1,2 m alrededor de la toma de agua de la pared (0,6 m si el difusor es fijo).
- **Volumen 1**: encima del volumen 0, hasta 2,25 m sobre el suelo, limitado por el plano vertical del borde de la bañera o ducha; incluye el espacio bajo la bañera si es accesible sin herramientas.
- **Volumen 2**: una franja de **0,6 m** alrededor del volumen 1, desde el suelo hasta 2,25 m. Si el techo está más alto, el espacio entre el volumen 1 y el techo (hasta 3 m como mucho) también es volumen 2.
- **Volumen 3**: otra franja de **2,4 m** más allá del volumen 2, hasta 2,25 m. Si el techo es más alto, el espacio sobre el volumen 2 hasta el techo (o 3 m) es volumen 3. También lo es el espacio bajo la bañera si solo es accesible con herramientas y su cierre es al menos IPX4.

Los falsos techos y las mamparas **no** separan volúmenes: una mampara no impide que el agua o una mano mojada lleguen al otro lado. Una pared fija sí, y la ITC trae figuras para cada caso (bañera, ducha, ducha sin plato, con y sin pared fija, cabina prefabricada).

![Alzado de un baño con una bañera de 0,7 metros de ancho junto a la pared izquierda y un techo a 2,5 metros. El interior de la bañera es el volumen 0. Encima de la bañera, desde su borde hasta 2,25 metros, el volumen 1, y entre 2,25 metros y el techo, volumen 2. A la derecha de la bañera, una franja de 0,6 metros desde el suelo hasta 2,25 metros es volumen 2, y entre 2,25 metros y el techo, volumen 3. Más allá, una franja de 2,4 metros hasta 2,25 metros de altura es volumen 3; por encima de ella, hasta el techo, queda fuera de volúmenes.](figures/14-bathroom-volumes.svg "Volúmenes de un baño con bañera junto a la pared, según la ITC-BT-27, con un techo de 2,5 m")

### Qué se puede poner en cada volumen

La tabla 1 de la ITC-BT-27 fija tres cosas por volumen: el grado de protección contra el agua, el cableado admitido y los mecanismos y aparatos. Lo esencial:

| Volumen | Grado de protección | Mecanismos (interruptores, enchufes) | Aparatos fijos |
|---|---|---|---|
| 0 | IPX7 | No | Solo los hechos para ese volumen |
| 1 | IPX4 | No, salvo interruptores de MBTS de 12 V CA o 30 V CC con la fuente fuera de 0, 1 y 2 | MBTS ≤ 12 V CA o 30 V CC; calentadores, bombas de ducha e hidromasaje con diferencial ≤ 30 mA |
| 2 | IPX4 | No, salvo MBTS con la fuente fuera de 0, 1 y 2 y bases para afeitadoras con transformador de separación | Lo del volumen 1, más luminarias, ventiladores y calefactores con diferencial ≤ 30 mA |
| 3 | IPX5 solo en baños comunes con chorros de limpieza (IPX1 según la guía) | Bases protegidas por transformador de aislamiento, MBTS o diferencial ≤ 30 mA | Ídem |

Además, en el volumen 1 basta IPX2 por encima del difusor fijo más alto, y en los baños comunes (colegios, polideportivos) se pide IPX5 donde haya chorros de limpieza. La GUÍA-BT-27 añade que, según la UNE 20460-7-701, las cajas de conexión van fuera de los volúmenes 0, 1 y 2.

La lógica de la tabla es la del capítulo 10. Donde el cuerpo puede estar dentro del agua (0 y 1), solo se admite una tensión que no puede hacer daño incluso sin piel que la frene, o aparatos fijos diseñados para ello y protegidos con 30 mA. Donde puede llegar una mano mojada o una salpicadura (2), nada que se manipule con la mano en tensión de red. Donde ya solo hay humedad (3), lo normal de una vivienda, con su diferencial de 30 mA. La ITC-BT-25 ya exige ese diferencial en todos los circuitos de una vivienda, así que en un baño doméstico el volumen 3 apenas añade nada; lo que decide es no poner un enchufe a 0,5 m de la bañera.

### Clasificar un punto

Para una bañera junto a la pared y sin pared fija lateral, la clasificación se programa en pocas líneas, a partir de la distancia horizontal al borde de la bañera y de la altura:

```python
def volumen_bano(distancia, altura, techo=2.5, dentro=False):
    """Volumen de la ITC-BT-27 de un punto; distancia <= 0 es la vertical de la bañera."""
    tope = min(techo, 3.0)
    if dentro:
        return 0
    if distancia <= 0:
        return 1 if altura <= 2.25 else (2 if altura <= tope else None)
    if distancia <= 0.6:
        return 2 if altura <= 2.25 else (3 if altura <= tope else None)
    if distancia <= 3.0:
        return 3 if altura <= 2.25 else None
    return None

print(volumen_bano(0.5, 1.1))  # => 2
print(volumen_bano(0.9, 1.1))  # => 3
print(volumen_bano(0.0, 2.45))  # => 2
print(volumen_bano(1.0, 2.4))  # => None
```

Un enchufe junto al lavabo a 0,5 m del borde de la bañera está en el volumen 2: no se admite, salvo una base para afeitadora con su transformador. A 0,9 m, en el volumen 3, sí, con el diferencial de 30 mA. Un plafón en el techo encima de la bañera, a 2,45 m, está en el volumen 2: necesita IPX4 y diferencial. Y uno en el techo a 1 m de la bañera queda fuera de volúmenes. Es una comprobación que conviene hacer en el plano antes de colocar las cajas, no cuando ya están empotradas.

## La conexión equipotencial suplementaria

La ITC-BT-27 (2.2) pide que una conexión equipotencial local suplementaria una el conductor de protección con las partes conductoras accesibles de los equipos de clase I de los volúmenes 1, 2 y 3, incluidas las tomas de corriente, y con las **partes conductoras externas** de los volúmenes 0 a 3: canalizaciones metálicas de agua, gas y desagües, de calefacción y de aire acondicionado, partes metálicas accesibles de la estructura y cualquier otra parte que pueda transferir tensiones. Las bañeras y duchas metálicas cuentan como partes conductoras externas, salvo que estén aisladas de la estructura con al menos 100 kΩ. La ITC-BT-18 (apartado 8) fija la sección: un conductor suplementario entre una masa y un elemento conductor no puede ser menor que la mitad del conductor de protección de esa masa.

No es una «segunda tierra». Su misión no es llevar corriente a tierra, sino **que no haya diferencia de tensión** entre las cosas que una mano y otra (o una mano y un pie) pueden tocar a la vez, aunque algo esté en defecto y aunque el diferencial todavía no haya cortado. La sección «Con el ordenador» lo cuantifica: con la conexión, la tensión entre un toallero en defecto y el grifo de la bañera baja de decenas de voltios a décimas.

## Locales húmedos y mojados (ITC-BT-30)

La ITC-BT-30 distingue dos grados:

- **Húmedos**: con condensación, manchas salinas o moho en techos y paredes, aunque no haya gotas. Canalizaciones estancas y aparamenta con **IPX1** (caída vertical de gotas), cubiertas no metálicas, luminarias IPX1 que no sean de clase 0, aparatos portátiles de alumbrado de clase II.
- **Mojados**: suelos, techos y paredes impregnados de humedad, con gotas gruesas, lodo o vaho prolongado; **las instalaciones a la intemperie** lo son. Todo lo anterior y, además, **IPX4** (proyecciones de agua), aparamenta y enchufes fuera del local siempre que se pueda, un dispositivo de protección en el origen de cada circuito que entre en él y una prohibición tajante: **nada de aparatos móviles o portátiles** salvo con separación de circuitos o MBTS (ITC-BT-36).

La terraza y el jardín de la vivienda de referencia son emplazamientos mojados; el garaje, como mucho, húmedo. La tensión límite de 24 V de la ITC-BT-18 para emplazamientos conductores es la que se aplica con criterio en los mojados, y con la tierra del capítulo 13 sobra margen:

```python
ra, ra_seco = 10.0, 30.0
print(round(24 / 0.030), round(24 / 0.300))  # => 800 80
print(round(ra * 0.030, 2), round(ra_seco * 0.300, 2))  # => 0.3 9.0
```

Con 30 mA, la condición RA · IΔn ≤ 24 V admite hasta 800 Ω; con 300 mA, 80 Ω. La tierra de la vivienda (10 Ω; 30 Ω en el verano seco) cumple con 30 mA de sobra: 0,3 V de tensión de contacto con IΔn. Incluso un diferencial de 300 mA, que en vivienda no se usa (capítulo 12), daría 9 V con la tierra seca. En un emplazamiento mojado, el límite no lo pone la tierra, sino la corriente que puede pasar por una persona mojada que toca una parte activa, y eso solo lo resuelven los 30 mA, el IP y la MBTS.

## Piscinas y fuentes (ITC-BT-31)

En una piscina, el cuerpo está dentro del agua, y el agua de la piscina está en contacto con el vaso, con las escaleras metálicas y con el terreno. La ITC-BT-31 define tres **zonas**:

- **Zona 0**: el interior del vaso, sus canales, los pediluvios y el interior de inyectores y cascadas.
- **Zona 1**: hasta un plano vertical a **2 m** del borde del vaso, desde el suelo o la superficie ocupable hasta **2,5 m** de altura; alrededor de trampolines, bloques de salida y toboganes, 1,5 m alrededor y 2,5 m sobre la superficie más alta ocupable.
- **Zona 2**: otra franja de **1,5 m** más allá de la zona 1, hasta 2,5 m. Las fuentes ornamentales no tienen zona 2.

![Alzado de un lado de una piscina enterrada. El vaso, por debajo del suelo, es la zona 0. Desde el borde del vaso, una franja de 2 metros de ancho y 2,5 metros de alto sobre la playa es la zona 1, que también ocupa el espacio sobre el agua. A continuación, otra franja de 1,5 metros de ancho y 2,5 metros de alto es la zona 2.](figures/14-pool-zones.svg "Zonas de una piscina según la ITC-BT-31")

Las exigencias suben de grado respecto al baño. Grado de protección: IPX8 en la zona 0 (inmersión), IPX5 en la 1 (IPX4 en piscinas interiores que no se limpian con chorros) e IPX2, IPX4 o IPX5 en la 2 según sea interior, exterior o se limpie con chorros. En las zonas 0 y 1 **solo se admite MBTS de 12 V en alterna o 30 V en continua**, con la fuente de seguridad fuera de las zonas 0, 1 y 2 (salvo los equipos fijos específicos de piscina del apartado 4, con requisitos de envolvente, llave y corte al abrir). En la zona 2, MBTS, diferencial de 30 mA o separación eléctrica con un transformador por equipo. No se admiten la protección por obstáculos o alejamiento ni la de locales no conductores, y **todos los elementos conductores** de las tres zonas, incluidos **los suelos no aislados**, se unen a la conexión equipotencial suplementaria: una malla bajo la playa no está ahí por tierra, sino por equipotencialidad.

Para piscinas pequeñas, donde no hay sitio para poner los enchufes fuera de la zona 1, la ITC admite bases a al menos 1,25 m del borde del vaso y 0,3 m sobre el suelo, con MBTS de hasta 25 V en alterna, diferencial de 30 mA o separación eléctrica. Y los equipos que solo funcionan cuando no hay nadie en el agua (un limpiafondos, por ejemplo) llevan un aviso de que no se usen con la piscina ocupada. La clasificación de un punto es como la del baño:

```python
def zona_piscina(distancia, altura):
    """Zona de la ITC-BT-31 de un punto de la playa; distancia < 0 es dentro del vaso."""
    if distancia < 0:
        return 0
    if altura > 2.5:
        return None
    if distancia <= 2.0:
        return 1
    if distancia <= 3.5:
        return 2
    return None

print(zona_piscina(1.25, 0.3), zona_piscina(3.0, 1.0), zona_piscina(4.0, 1.0))  # => 1 2 None
```

## Obras (ITC-BT-33)

Una instalación de obra es provisional, se monta y desmonta, sus cables se arrastran por el suelo y la pisan camiones, el suelo es tierra y barro, y las herramientas portátiles pasan de mano en mano. La ITC-BT-33 responde con tres medidas:

- **Tensión límite de 24 V** en alterna (60 V en continua) cuando la protección contra contactos indirectos es por corte automático en un esquema TT. Con 30 mA, eso pide una tierra de 800 Ω como mucho, como en un local mojado.
- **Cada base o grupo de bases** de toma de corriente protegidas por un diferencial de 30 mA como máximo, o alimentadas con MBTS, o por separación eléctrica con un transformador individual.
- Material robusto: envolventes, aparamenta y bases a la intemperie con **IP45** como mínimo; tubos con resistencia a la compresión y al impacto «muy fuerte»; cables exteriores de 450/750 V con cubierta de policloropreno o similar aptos para servicios móviles; un cuadro general en el origen con seccionamiento que se pueda bloquear en abierto.

Los circuitos de seguridad (bombas de achique, montacargas para personas) se alimentan de forma que la protección contra contactos indirectos no dependa de cortar, con grupo electrógeno o baterías.

## La muy baja tensión (ITC-BT-36)

La herramienta que aparece en todos los locales anteriores es la **muy baja tensión**: una tensión nominal que no pasa de **50 V en alterna o 75 V en continua**. La ITC-BT-36 distingue tres clases, y la diferencia entre ellas no es la tensión, sino **de dónde sale y cómo se aísla**:

- **MBTS** (muy baja tensión de seguridad): alimentada por una fuente con aislamiento de protección, típicamente un **transformador de seguridad** (la ITC cita la UNE-EN 60742 y la UNE-EN 61558-2-4), una batería o un grupo independiente; sus circuitos tienen aislamiento de protección respecto a los demás y **no se conectan a tierra**, ni sus partes activas ni sus masas.
- **MBTP** (de protección): como la MBTS, pero con el circuito o las masas unidos a tierra por razones funcionales.
- **MBTF** (funcional): cualquier otra muy baja tensión, sin esas garantías, por ejemplo la que sale de un transformador con aislamiento principal. A efectos de protección, cuenta como un circuito normal.

¿Por qué no se pone a tierra la MBTS? Porque su protección está en que un primer defecto **no tiene por dónde cerrar el circuito**. Si nada del secundario está unido a tierra, tocar uno de sus conductores estando en contacto con tierra no hace pasar corriente (salvo la de las capacidades, minúscula a 50 Hz); y si el primario entra en contacto con el secundario por un fallo del transformador, el aislamiento de protección del transformador de seguridad es lo que lo impide. Unir a tierra una masa de MBTS la pondría al potencial de las masas de otros circuitos en defecto, que es justo lo que se quería evitar. La ITC lo dice así: si las masas de MBTS pueden tocar masas de otros circuitos, la protección deja de ser la MBTS y pasa a ser la de esos otros circuitos.

La ITC-BT-36 también fija cuándo hace falta proteger contra contactos directos: en MBTS, por encima de **25 V en alterna o 60 V en continua sin ondulación** (barreras IP2X o aislamiento que soporte 500 V durante un minuto); por debajo, no hace falta salvo en influencias externas especiales. Esos son los valores que la ITC-BT-27 y la ITC-BT-31 bajan a **12 V en alterna y 30 V en continua** para los volúmenes donde el cuerpo puede estar sumergido, donde ninguna piel frena la corriente. Y la caída de tensión en el alumbrado de MBTS no puede pasar del 5 %, que con tensiones tan bajas obliga a secciones grandes:

```python
def seccion_mbts(potencia, u, largo, caida=0.05, rho=0.0172):
    """Sección de cobre (mm²) para que una línea monofásica de ida y vuelta no caiga más de `caida`."""
    corriente = potencia / u
    return 2 * largo * corriente * rho / (caida * u)

print(round(seccion_mbts(60, 12, 10), 2))  # => 2.87
print(round(seccion_mbts(60, 230, 10), 3))  # => 0.008
```

Para llevar 60 W a 12 V a 10 m del transformador con un 5 % de caída hacen falta casi 3 mm² de cobre (la resistividad del cobre a 20 °C, la del capítulo 5); a 230 V, la misma potencia y la misma caída se conseguirían con una sección cuatrocientas veces menor, y la sección la fijaría la resistencia mecánica. La seguridad de la muy baja tensión se paga en cobre, y por eso solo se usa donde hace falta.

## Con el ordenador

### La conexión equipotencial en ngspice

Un radiador toallero de clase I, en el volumen 2 del baño, sufre un defecto franco entre la fase y su carcasa. La carcasa está unida al conductor de protección (0,2 Ω hasta el borne principal) y este a la tierra de la vivienda (RA = 10 Ω); el neutro del transformador, a RB = 20 Ω (capítulo 11). El grifo de la bañera está unido a las tuberías metálicas del edificio, que llegan a tierra por su cuenta: se suponen 50 Ω hasta la tierra lejana (una hipótesis; depende de cada edificio). Una persona toca a la vez el toallero y el grifo, con 1000 Ω de cuerpo. Primero, con la conexión equipotencial suplementaria (2 m de cobre de 2,5 mm²: 14 mΩ); luego, sin ella:

```spice
Toallero en defecto y grifo de la banera, con y sin conexion equipotencial
VRED f nb 230
RB nb 0 20
RLINEA f fd 0.2
RDEF fd masa 1m
RPE masa borne 0.2
RA borne 0 10
RAGUA grifo 0 50
RBOND masa grifo 14m
RCUERPO masa grifo 1000
.control
op
let i_con = i(VRED)
let u_con = v(masa) - v(grifo)
print u_con  $ => 19,0 mV
alter RBOND 1e9
op
let u_sin = v(masa) - v(grifo)
let i_cuerpo_sin = u_sin / 1000
print u_sin  $ => 73,0 V
print i_cuerpo_sin  $ => 73,0 mA
.endc
.end
```

Sin la conexión equipotencial, la persona queda entre la masa, que sube a unos 76 V, y el grifo, que las tuberías mantienen cerca de la tierra lejana: 73 V y 73 mA por el cuerpo. El diferencial de 30 mA corta en 40 ms como mucho, y la persona probablemente lo cuente; pero si el diferencial falla, o mientras dispara, es una corriente en la zona de riesgo de fibrilación del capítulo 10. Con la conexión, la tensión entre los dos es de 19 milivoltios: toda la corriente que las tuberías se llevan a tierra pasa por el conductor equipotencial y no por la persona. La masa sigue a 76 V respecto a la tierra lejana, pero el grifo sube con ella, y en el baño no hay nada a la tierra lejana que se pueda tocar.

## Avería

En la vivienda de referencia, alguien nota un hormigueo al tocar a la vez el radiador toallero eléctrico y el grifo del lavabo, siempre con el toallero encendido. El diferencial ID2, del que cuelga el circuito, no ha saltado nunca y dispara bien con su botón de prueba. Hace un mes se cambió el toallero por otro más grande. Una empresa instaladora mide, con el toallero encendido, 205 V entre su carcasa y el grifo y, con la instalación desconectada, una resistencia de aislamiento de 20 kΩ entre la resistencia calefactora del toallero, cerca de su extremo de la fase, y la carcasa. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Dos fallos que se tapan el uno al otro. El toallero nuevo tiene un aislamiento degradado (20 kΩ es un defecto de aislamiento, no una fuga normal). Si su carcasa estuviera unida al conductor de protección, la fuga iría por él a tierra, la carcasa apenas subiría de potencial y, con 11,5 mA, el diferencial probablemente no saltaría (su umbral está entre 15 y 30 mA), pero nadie notaría nada. Que la carcasa esté a 205 V respecto al grifo dice que **no** está unida ni al conductor de protección ni a la conexión equipotencial: al cambiarlo, se conectaron la fase y el neutro y no la tierra. La carcasa queda flotando a la tensión que fijan su aislamiento y lo que la rodea, y la persona que la toca cierra el circuito hacia el grifo:

```python
r_aislamiento, r_cuerpo = 20_000, 1000
i_persona = 230 / (r_aislamiento + r_cuerpo) * 1000
print(round(i_persona, 1))  # => 11.0
print(10 < i_persona < 15)  # => True
```

Unos 11 mA: más que el umbral de no soltar del capítulo 10 en contactos largos, y por debajo de los 15 mA a los que podría empezar a disparar un diferencial de 30 mA. El diferencial ve esa corriente (va a tierra por el grifo, fuera de su toroide), pero no basta para hacerlo disparar: el diferencial de 30 mA es la protección complementaria, no la principal. La principal (la unión de la masa al conductor de protección) falta. La solución, que hace una empresa instaladora, es conectar el conductor de protección y la conexión equipotencial suplementaria del toallero y sustituirlo o repararlo por su defecto de aislamiento; mientras tanto, no se usa.
</details>

## Resumen

- En baños, piscinas, locales mojados y obras, la persona está descalza, mojada o sumergida: la corriente con la misma tensión se multiplica, y la tensión límite baja de 50 V a 24 V (ITC-BT-18, ITC-BT-33) o a 12 V en alterna en los volúmenes con agua.
- La ITC-BT-27 divide el baño en volúmenes: 0 (interior de bañera o ducha), 1 (encima, hasta 2,25 m), 2 (0,6 m más) y 3 (2,4 m más). Las mamparas y los falsos techos no separan volúmenes. Cada uno tiene su IP y lo que admite: nada de enchufes en 0, 1 y 2, salvo MBTS y bases para afeitadora.
- La conexión equipotencial suplementaria une el conductor de protección con las masas de clase I y con las tuberías, desagües y estructuras de los volúmenes: no lleva corriente a tierra, iguala potenciales para que no haya tensión entre lo que se toca a la vez.
- Los locales húmedos piden IPX1 y los mojados (y la intemperie) IPX4, aparamenta fuera y nada de aparatos portátiles salvo con MBTS o separación.
- Piscinas (ITC-BT-31): zona 0 (vaso), 1 (2 m y 2,5 m de altura) y 2 (1,5 m más); solo MBTS de 12 V CA o 30 V CC en las zonas 0 y 1, y equipotencialidad que incluye los suelos.
- Obras (ITC-BT-33): 24 V de tensión límite en TT, diferencial de 30 mA por base o grupo de bases, IP45 a la intemperie.
- La MBTS (≤ 50 V CA o 75 V CC) se protege por su fuente aislada y por no tener nada a tierra; por encima de 25 V CA pide además protección contra contactos directos. Su precio es el cobre: a 12 V las secciones crecen cientos de veces.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la ITC-BT-27 dice que una mampara no separa volúmenes y una pared fija sí?</summary>

Porque los volúmenes no miden distancias geométricas, sino hasta dónde pueden llegar el agua y la persona mojada. Una mampara se abre, no llega al techo, se salpica por encima y alguien que sale de la ducha la rodea con la mano mojada: el riesgo al otro lado es el mismo. Una pared fija hasta la altura que fijan las figuras de la ITC sí obliga a rodearla, alarga el camino del agua y de la mano, y por eso los volúmenes se miden a partir de ella. Lo mismo pasa con los falsos techos: el espacio sobre ellos sigue siendo el que el agua (el vapor, la condensación) alcanza.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres poner una toma de corriente para un secador junto al lavabo, que está a 0,8 m del borde de una ducha con plato, a 1,2 m de altura, en un baño con el techo a 2,6 m. ¿En qué volumen está? ¿Se admite? ¿Y una lámpara en el techo justo encima del plato de ducha?</summary>

Con plato de ducha, los volúmenes se miden desde el borde del plato como desde el de una bañera:

```python
print(volumen_bano(0.8, 1.2, techo=2.6))  # => 3
print(volumen_bano(0.0, 2.6, techo=2.6))  # => 2
```

La toma está en el volumen 3 (más de 0,6 m del borde): se admite protegida por un diferencial de 30 mA, que en una vivienda ya lleva todo circuito. La lámpara del techo encima del plato está en el volumen 2, porque el techo pasa de 2,25 m y el espacio sobre el volumen 1 hasta el techo (o 3 m) es volumen 2: necesita IPX4 y diferencial de 30 mA. Lo que no cabe es moverla a 0,5 m del borde y a 1,8 m de altura como aplique de pared con su interruptor: interruptores en el volumen 2 solo de MBTS.
</details>

<details class="ej" markdown="1">
<summary>3. Para iluminar el jardín, un asistente de IA propone tirar desde el cuadro una manguera de 230 V con enchufes en la terraza «con un diferencial de 300 mA para que no salte con la lluvia». ¿Qué le corregirías?</summary>

Tres cosas. La terraza y el jardín son emplazamientos mojados (la ITC-BT-30 incluye las instalaciones a la intemperie): canalizaciones y aparamenta con IPX4 como mínimo, y nada de una «manguera» que se deja por el suelo; una línea fija, con su protección en el origen. La segunda: en una vivienda, la ITC-BT-25 pide diferencial de 30 mA en todos los circuitos, y uno de 300 mA no protege contra contactos directos (capítulo 10); además, con la tierra en el verano seco (30 Ω), 300 mA darían 9 V de tensión de contacto, que cumplirían los 24 V, pero lo que se quiere evitar es la corriente por una persona mojada, que no ve la tierra. La tercera: si «salta con la lluvia» es que el agua llega a partes activas, y eso es un defecto que hay que corregir, no un diferencial que hay que insensibilizar. Una alternativa sensata para el alumbrado del jardín es la MBTS: un transformador de seguridad dentro de casa y luminarias de 12 o 24 V en el exterior.
</details>
