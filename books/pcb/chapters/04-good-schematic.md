# Un esquema bien hecho

En los libros anteriores, un esquema era un dibujo para entender un circuito: lo mirabas, calculabas y montabas en la protoboard. En una placa, el esquema es mucho más: es la **fuente** de la que sale todo lo demás. De él salen la lista de conexiones que el editor de placas obliga a respetar, la lista de materiales con la que se compran las piezas, la huella de cada componente y, meses después, la única documentación que tendrás cuando la placa falle en el banco y no recuerdes por qué pusiste aquel condensador. Un error en el esquema se copia fielmente a todo lo que sale de él: el editor de placas no sabe que una resistencia debería ser de medio vatio si el esquema no lo dice.

Este capítulo trata de cómo se dibuja un esquema que sirva para eso: que se lea de un vistazo, que diga todo lo que hace falta para comprar y montar cada pieza, que explique sus propias decisiones y que pase el ERC, la comprobación eléctrica de KiCad. Verás también lo que el ERC no puede ver, que es casi todo lo que importa, y cómo resolver el caso del regulador de la fuente del capítulo 6 de *Electrónica de potencia*, el LM2940, que no está en las bibliotecas de KiCad. Los ficheros y las herramientas de KiCad salieron en el capítulo 3; la huella de cada símbolo es el tema del capítulo 5.

## Para quién se dibuja un esquema

Un esquema tiene cuatro lectores. **Tú, dentro de seis meses**, con la placa en el banco y un fallo raro, buscando en segundos una señal y el porqué de un valor. **Quien monta la placa**, que necesita saber qué pieza exacta va en cada sitio. **Quien revisa el diseño**, que quiere seguir la señal sin saltar por toda la hoja y encontrar las decisiones explicadas. Y **el editor de placas**, que no lee nada: solo recibe la **netlist** (qué patilla va con qué patilla), las huellas y los campos de cada símbolo. Los tres primeros necesitan un dibujo claro; el cuarto, uno correcto.

## El orden: la señal de izquierda a derecha

La regla que hace legible cualquier esquema: **la señal fluye de izquierda a derecha y la alimentación de arriba abajo**. Entradas a la izquierda, procesado en el centro, salidas a la derecha; tensiones positivas arriba y masa abajo, de forma que las corrientes «bajan» por el dibujo. Así estaban todos los esquemas de los libros anteriores, y así es la fuente regulada:

![Esquema eléctrico de la fuente regulada, dibujado con la entrada a la izquierda y la masa abajo. El conector J1, de 9 V (admite de 6 a 26 V), entra por la izquierda a la red VIN, donde está el punto de prueba TP1. VIN llega a C1, de 0,47 µF, 50 V y dieléctrico X7R, que va a masa, y a la patilla 1 (IN) de U1, un LM2940CT-5.0. La patilla 2 (GND) de U1 baja a la línea de masa, que recorre todo el esquema por abajo. La patilla 3 (OUT) va a la red +5V, con el electrolítico C2 de 47 µF y 35 V, con una nota de ESR entre 0,1 y 1 Ω, a masa; la resistencia R1 de 1 kΩ y ¼ W en serie con el LED verde D1 a masa; el punto de prueba TP2 y el conector de salida J2, de 5 V y 1 A. La línea de masa une J1 GND, el punto de prueba TP3, C1, U1, C2, D1 y J2 GND, y lleva el símbolo de masa bajo U1.](figures/04-supply-schematic.svg "La fuente regulada con orden: entrada a la izquierda, salida a la derecha, masa abajo y cada valor completo")

El dibujo anticipa la placa: el condensador de entrada está a la izquierda del regulador y el de salida a la derecha, que es donde tienen que ir, pegados a cada patilla (capítulo 5 de *Electrónica de potencia*). Un esquema que dibuja el condensador de salida junto al conector de entrada, porque había hueco, invita a colocarlo allí en la placa.

Tres convenciones más:

- **Uniones en T, nunca cruces de cuatro.** Dos cables que se cruzan sin punto no están conectados; con punto, sí. Pero un punto se pierde en una copia borrosa, y entonces una conexión parece un cruce. Por eso se hacen dos uniones en T separadas, que solo se pueden leer de una manera. El ERC de KiCad tiene una comprobación para eso («Four connection points are joined together»), desactivada por defecto.
- **Etiquetas para lo que viaja lejos.** Un cable que cruza la hoja se sustituye por dos **etiquetas** con el mismo nombre. Úsalas para buses, relojes y líneas de comunicación, no para unir dos componentes vecinos: para seguir la señal hay que buscar la otra etiqueta.
- **Hojas legibles impresas.** Texto horizontal, sin solaparse con cables, y una hoja A4 que se lea en papel. Si no cabe, el circuito pide jerarquía.

![Cuatro maneras de unir cables en un esquema, de izquierda a derecha. Primera: un cable horizontal y uno vertical que se cruzan sin punto; no están conectados, y así lo interpreta KiCad. Segunda: el mismo cruce con un punto en el centro; están conectados, pero el punto se puede perder en una mala copia. Tercera: un cable horizontal con un cable que llega desde arriba y otro que sale hacia abajo un poco más a la derecha, cada uno con su punto; son dos uniones en T, que solo se pueden leer como conexiones. Cuarta: dos tramos de cable sueltos, cada uno con una etiqueta SDA; están en la misma red sin un cable que los una.](figures/04-junctions.svg "Un cruce, un cruce con punto, dos uniones en T y dos etiquetas iguales")

## Los nombres de las redes

Cada conjunto de patillas unidas es una **red** (*net*). Si no le das nombre, KiCad se inventa uno a partir de una patilla («Net-(R1-Pad2)»), exacto pero mudo. Pon nombre a toda red que vayas a medir, que salga de la hoja o que la placa tenga que tratar de forma especial: `VIN`, `+5V`, `LED_A`, `ADC_NTC` se encuentran luego en el editor de placas, en el informe del DRC y en el banco.

En KiCad hay tres clases de etiqueta, y su diferencia es el alcance. Según su manual de KiCad 10, las **locales** «solo hacen conexiones dentro de una hoja»; las **globales**, en cualquier hoja; y las **jerárquicas** conectan con los pines de la hoja en la hoja madre. Los **símbolos de alimentación** (`+5V`, `GND`) son globales: su campo `Value` decide el nombre de la red, y dos con el mismo valor quedan unidos en todo el esquema. Por eso basta un símbolo de masa debajo de cada componente.

La trampa es que `+5V` y `+5V0` son dos redes distintas aunque en tu cabeza sean la misma. El ERC avisa de nombres que solo se diferencian en mayúsculas («Labels are similar»), y de dos etiquetas distintas en una misma red, pero no de `+5V` frente a `+5V0`.

## La jerarquía

Cuando un circuito no cabe en una hoja, se reparte en varias. KiCad hace esto con **hojas jerárquicas**: la hoja raíz contiene unos rectángulos (las hojas hijas), cada uno con su fichero `.kicad_sch`, y en el borde de cada rectángulo están los **pines de hoja**, que se corresponden con las etiquetas jerárquicas de dentro. En la hoja raíz, los pines de hoja se unen con cables, como si cada hija fuera un componente más:

![Diagrama de bloques de un esquema jerárquico. Dentro de la hoja raíz, que corresponde a una placa con ATmega328P, hay cuatro hojas hijas. A la izquierda, Alimentación, en el fichero power.kicad_sch, con el USB-C, los 5 V y el desacoplo general. En el centro, Microcontrolador, en mcu.kicad_sch, con el ATmega328P, el cristal, el reset y el ISP. A la derecha, USB-serie, en usb_serial.kicad_sch, con el CH340C. Abajo, Sensor, en sensor.kicad_sch, con una NTC y su filtro. Flechas azules, que son pines de hoja con su etiqueta jerárquica dentro de cada hija, unen las hojas: VBUS va de Alimentación a Microcontrolador; TXD/RXD es una flecha doble entre Microcontrolador y USB-serie; DTR va de USB-serie a Microcontrolador; NTC_OUT sube de Sensor a Microcontrolador. Una nota dice que +5V y GND no necesitan cable entre hojas porque sus símbolos son globales.](figures/04-hierarchy.svg "Un esquema jerárquico: cada hoja hija es un bloque con sus pines, y la alimentación viaja por sus símbolos globales")

La hoja raíz se convierte así en el **diagrama de bloques** del diseño, y una hoja hija se puede colocar varias veces (dos canales de un sensor) con sus componentes numerados por separado. La regla práctica: cada hoja, una función que quepa en una frase, y no más de dos o tres niveles. La fuente cabe en una hoja; la placa con ATmega328P del capítulo 16 pide dos o tres.

## El campo de valor no basta

El símbolo de una resistencia lleva una referencia (`R1`) y un valor (`1k`). Para comprarla, no basta: puede ser de 1 % o de 5 %, de ⅛ W o de 2 W, en 0603 o con patillas. Un 47 µF puede ser un electrolítico de 6,3 V o uno de 50 V. **Todo lo que cambie la pieza que se compra tiene que estar en el esquema.**

Se puede escribir en el propio valor («47µ 35V») o en **campos**: KiCad 10 da a cada símbolo los campos `Reference`, `Value`, `Footprint`, `Datasheet` y `Description`, y deja añadir otros (`Tolerance`, `Voltage`, `Power`, `MPN` para la referencia del fabricante). La **tabla de campos de símbolos** (*Symbol Fields Table*) los muestra como una hoja de cálculo y, según el manual, «también hace de herramienta de lista de materiales». Lo habitual es una mezcla: en el valor visible, lo que ayuda a leer el circuito; en los campos, lo que solo hace falta para comprar. Pero el dato tiene que estar, y para ponerlo hay que calcularlo.

### La potencia de una resistencia

Un LED rojo desde 12 V con 470 Ω parece cosa de ¼ W. La potencia se calcula en el **peor caso**: la resistencia en el extremo bajo de su tolerancia y la tensión del LED en el suyo (tomo 1,8 V como hipótesis para un LED rojo; la del tuyo está en su hoja):

```python
def led(v, r, tol, vf):
    """Corriente y potencia en la resistencia de un LED con la resistencia más baja de su tolerancia."""
    r_min = r * (1 - tol)
    i = (v - vf) / r_min
    return i, i ** 2 * r_min

i, p = led(12.0, 470, 0.05, 1.8)
print(f"{i * 1000:.1f} mA, {p:.3f} W")  # => 22.8 mA, 0.233 W
```

El 93 % de 0,25 W, con la tensión nominal. La potencia nominal de una resistencia vale hasta una temperatura ambiente y por encima se reduce según la curva de su hoja; dentro de una caja, no cabe. Aquí toca ½ W, y el esquema tiene que decirlo. En el piloto de la fuente, en cambio, sobra margen:

```python
i, p = led(5.25, 1000, 0.05, 1.8)
print(f"{i * 1000:.2f} mA, {p * 1000:.1f} mW")  # => 3.63 mA, 12.5 mW
```

Con 5,25 V, el máximo de la salida del LM2940 en todo su rango según su hoja de datos, la resistencia disipa 12,5 mW, y ¼ W se pone por comodidad.

### La tensión de un condensador

Un condensador se elige con margen sobre su tensión nominal; la costumbre más extendida en electrolíticos es no pasar del 80 % (no es una norma: cada fabricante publica sus reglas, y los de tántalo piden más). La pregunta es qué tensión de trabajo: no la nominal del circuito, sino **la máxima que pueda llegar**. La fuente se alimenta con 9 V, pero el LM2940 admite hasta 26 V según su hoja, y nada impide enchufar en J1 un adaptador de 24 V. Si el esquema dice «de 6 a 26 V», el condensador de entrada tiene que aguantar 26:

```python
SERIE = (6.3, 10, 16, 25, 35, 50, 63, 100)

def tension_nominal(v_max, margen=0.8):
    """La primera tensión de la serie que deja la de trabajo por debajo del margen."""
    return next(v for v in SERIE if v_max <= margen * v)

print(tension_nominal(9.0), tension_nominal(26.0), tension_nominal(5.25))  # => 16 35 10
```

Pensando solo en los 9 V sale uno de 16 V, que revienta el día del adaptador de 24 V; con la entrada máxima, 35 V. En la salida bastarían 10 V; la figura pone 35 V en C2 para que la lista de materiales tenga una línea menos, y eso también se escribe. El cerámico C1 va de 50 V porque los X7R pierden capacidad con la tensión continua (capítulo 10). Y dos datos más que el valor tiene que llevar: la **ESR** del electrolítico de salida (el LM2940 pide entre 0,1 y 1 Ω; con un cerámico oscila, capítulo 5 de *Electrónica de potencia*) y el **dieléctrico** de los cerámicos.

## Referencias y anotación

Las **referencias** identifican cada pieza en el esquema, la placa y la lista de materiales con prefijos de convenio que KiCad sigue en sus símbolos: `R`, `C`, `L`, `D` (diodos y LED), `Q` (transistores), `U` (integrados), `J` (conectores), `SW`, `TP` (puntos de prueba), `F`, `Y` (cristales). La herramienta de **anotación** las numera; conviene hacerlo en el orden del dibujo y **no volver a anotar** cuando la placa ya existe, o la serigrafía dejará de coincidir con el esquema: las piezas nuevas se numeran a continuación, aunque queden huecos. Una referencia sin anotar (`R?`) o repetida es un error del ERC.

## Las notas de diseño

Un esquema explica las decisiones que alguien podría deshacer sin saber que rompen algo. En la fuente, junto a C2: «Electrolítico con ESR entre 0,1 y 1 Ω en todo el rango de temperatura (hoja del LM2940). No sustituir por un cerámico: oscila.» Junto a U1: «Con 9 V y 1 A disipa 4,3 W: disipador de 10 °C/W o menos.» Y para quien haga la placa: «C1 y C2 a menos de 1 cm de las patillas de U1.» KiCad pone texto libre en la hoja, y el cajetín tiene campos para la versión, la fecha y los cambios.

## Un símbolo que no está en la biblioteca

La biblioteca de símbolos de KiCad 10 tiene cientos de reguladores, pero no el LM2940: en `Regulator_Linear` hay LM2931, LM2936, LM1117, LM7805 y muchos más, y ningún LM2940. Pasa a menudo con piezas antiguas, muy nuevas o de un fabricante poco común. Hay tres salidas, de mejor a peor:

1. **Dibujar el símbolo** en una biblioteca propia del proyecto, a partir de la hoja de datos: tres patillas con su número, su nombre y su **tipo eléctrico** (IN y GND como entrada de alimentación, OUT como salida de alimentación).
2. **Reutilizar un símbolo compatible patilla a patilla**, cambiando el valor. Es lo que hace el diseño del capítulo 6, con el símbolo `LM7805_TO220`. Antes, hay que comprobarlo: la hoja de TI del LM2940 da, para el TO-220, la patilla 1 IN, la 2 GND y la 3 OUT (la lengüeta, unida a la 2). El símbolo de KiCad, leído de su biblioteca, tiene la 1 «VI» como entrada de alimentación, la 2 «GND» como entrada de alimentación y la 3 «VO» como salida de alimentación. Coinciden número, función y tipo. El valor del símbolo se cambia a `LM2940CT-5.0`, y una nota en el esquema dice que el símbolo es el del 7805 y por qué.
3. **Usar cualquier símbolo de tres patillas.** Es lo peor, porque es fácil equivocarse y nada lo detecta.

El peligro de la segunda opción está en el «compatible». En la misma biblioteca, el símbolo del `LM1117T-5.0`, otro regulador en TO-220 con la misma huella, tiene la patilla 1 GND, la 2 VO y la 3 VI. Si eliges ese símbolo para un LM2940 y lo cableas por los nombres de sus patillas, que es lo natural (la entrada a VI, la salida a VO), el esquema queda perfecto, el ERC no protesta y la placa sale con la entrada de 9 V en la patilla 3 del LM2940, que es su salida, y la masa en la patilla 1, que es su entrada. El ERC no puede saberlo: para él, el símbolo es coherente consigo mismo. La comprobación se hace a mano, una vez, con la hoja de datos delante, y se apunta.

## El ERC por dentro

El **ERC** (*Electrical Rules Check*) recorre la netlist y busca combinaciones de patillas sin sentido. Cada patilla tiene un **tipo eléctrico** (entrada, salida, bidireccional, triestado, pasiva, entrada o salida de alimentación, colector abierto, sin especificar…) y la **matriz de conflictos** (*Pin Conflicts Map*, en la configuración del esquema) dice qué pares son error, aviso o correctos: dos salidas unidas, error; una salida con una entrada, lo normal; una patilla pasiva, casi con cualquier cosa. Además comprueba patillas sin conectar, cables sueltos, etiquetas que no tocan nada, referencias repetidas o sin anotar y símbolos distintos de su copia en la biblioteca.

La regla más famosa es que **toda entrada de alimentación esté alimentada por una salida de alimentación**. En la fuente, la alimentación llega por J1, cuyas patillas son pasivas, así que la patilla IN del regulador queda «sin alimentar» para el ERC. La solución es el símbolo **PWR_FLAG**, que según el manual de KiCad «es simplemente un símbolo con una sola patilla de salida de alimentación»: se pone donde entra la alimentación. El manual añade que la masa suele necesitarlo aunque la alimentación positiva no, porque los reguladores declaran su salida como salida de alimentación pero su masa como entrada.

Para verlo, he generado con la herramienta del libro (capítulo 3) una versión de la fuente con tres errores típicos: sin los PWR_FLAG, con el cátodo del LED sin conectar (el cable de masa se queda a un paso de él) y con una etiqueta mal escrita, `VOTU`, que no toca nada. Este es el informe de `kicad-cli sch erc`, de KiCad 10.0.9:

```text
ERC report (2026-12-26T14:31:41, Encoding UTF8)
Report includes: Errors, Warnings

***** Sheet /
[label_dangling]: Label not connected
    ; error
    @(25.40 mm, 30.48 mm): Label 'VOTU'
[power_pin_not_driven]: Input Power pin not driven by any Output Power pins
    ; error
    @(43.18 mm, 45.72 mm): Symbol U1 Pin 1 [VI, Power input, Line]
[power_pin_not_driven]: Input Power pin not driven by any Output Power pins
    ; error
    @(50.80 mm, 53.34 mm): Symbol U1 Pin 2 [GND, Power input, Line]
[pin_not_connected]: Pin not connected
    ; error
    @(71.12 mm, 64.77 mm): Symbol D1 Pin 1 [K, Passive, Line]
[unconnected_wire_endpoint]: Unconnected wire endpoint
    ; warning
    @(60.96 mm, 66.04 mm): Horizontal Wire, length 10.16 mm

 ** ERC messages: 5  Errors 4  Warnings 1

 ** Ignored checks:
    - Global label only appears once in the schematic
    - Four connection points are joined together
    - SPICE model issue
    - Assigned footprint doesn't match footprint filters
```

Cada línea da el tipo de infracción, su gravedad y su posición en milímetros. Las dos `power_pin_not_driven` son una por red (entrada y masa), marcadas en el regulador; el manual avisa de que el sitio de la marca es arbitrario, y el arreglo va en el conector. El LED sale dos veces: la patilla sin conectar y el cable de masa con un extremo suelto. Con los dos PWR_FLAG, el cable hasta el cátodo y la etiqueta corregida:

```text
***** Sheet /

 ** ERC messages: 0  Errors 0  Warnings 0
```

La lista «Ignored checks» son comprobaciones desactivadas por defecto, entre ellas la de las uniones de cuatro cables y la de si la huella asignada encaja con los filtros de huellas del símbolo; en la configuración del esquema (*Schematic Setup*) se pueden subir a aviso o error. Con `--exit-code-violations`, `kicad-cli sch erc` devuelve un código distinto de cero si hay infracciones, y así se mete el ERC en una integración continua, como hace el comprobador de diseños del libro.

## Lo que el ERC no ve

Un ERC limpio dice que las conexiones son coherentes con los tipos de las patillas, no que el circuito funcione. Errores reales que lo pasan sin un aviso:

- **Una patilla mal asignada en un símbolo**, como el LM1117 de antes: el ERC confía en el símbolo.
- **Una huella que no corresponde.** Un 2N3904 tiene las patillas en orden emisor, base, colector; un BC547, en la misma huella TO-92, colector, base, emisor (en KiCad, sus símbolos son `Q_NPN_EBC` y `Q_NPN_CBE`). Si quien monta pone un BC547 «equivalente», colector y emisor quedan cambiados (capítulo 5).
- **Tensiones, potencias y polaridades.** Un condensador de 16 V en una red de 26 V, un electrolítico dibujado al revés, un MOSFET de canal P con fuente y drenador cambiados: todo pasivo y bien conectado.
- **Lo que falta**: el desacoplo que no se dibujó, el *pull-up* olvidado. El ERC comprueba lo que hay.
- **Valores absurdos.** Un divisor que baja 12 V a unos 3,8 V para el ADC del ATmega328P se puede hacer con muchas parejas de valores:

```python
def divisor(v, r1, r2):
    i = v / (r1 + r2)
    return v * r2 / (r1 + r2), i, i ** 2 * r1, r1 * r2 / (r1 + r2)

for r1, r2 in ((100, 47), (22e3, 10e3), (1e6, 470e3)):
    vo, i, p1, rth = divisor(12.0, r1, r2)
    print(f"{r1:>9.0f} Ω / {r2:>6.0f} Ω: {vo:.2f} V, {i * 1000:.3f} mA, "
          f"P(R1) = {p1 * 1000:.1f} mW, Rth = {rth / 1000:.2f} kΩ")
```

```text
      100 Ω /     47 Ω: 3.84 V, 81.633 mA, P(R1) = 666.4 mW, Rth = 0.03 kΩ
    22000 Ω /  10000 Ω: 3.75 V, 0.375 mA, P(R1) = 3.1 mW, Rth = 6.88 kΩ
  1000000 Ω / 470000 Ω: 3.84 V, 0.008 mA, P(R1) = 0.1 mW, Rth = 319.73 kΩ
```

Los tres pasan el ERC. El primero gasta 82 mA y quema dos tercios de vatio en R1, que en 0603 se fundiría. El tercero tiene 320 kΩ de resistencia de Thévenin, cuando el ADC del ATmega pide fuentes de 10 kΩ o menos (capítulo 16 de *Electrónica digital*). Solo el del medio es razonable.

Por eso existe la **revisión del esquema**: imprimir las hojas, tomar la hoja de datos de cada circuito integrado y recorrerlo patilla por patilla con un rotulador. Es tedioso y es lo que más errores encuentra antes de fabricar; el capítulo 21 tiene la lista de lo que hay que revisar antes de pedir una placa.

## En la mesa

Esta práctica comprueba que lo que el esquema dice de un componente se cumple en el componente real. Necesitas la fuente de laboratorio con límite de corriente, un multímetro, una protoboard, resistencias de 1 kΩ y de 470 Ω de ¼ W, un LED verde y uno rojo, el termopar y cinta de Kapton.

**El piloto.** Monta la resistencia de 1 kΩ en serie con el LED verde, con 5,0 V. Antes de encender, mide la resistencia con el óhmetro. Enciende, mide la tensión en la resistencia y en el LED, y calcula la corriente con el valor medido de la resistencia. El margen lo pone tu LED, cuya tensión va de menos de 2 V a más de 3 V según su color y su tecnología (mira su hoja):

```python
for vf in (2.0, 3.0):
    i = (5.0 - vf) / 1000
    print(f"Vf = {vf} V: {i * 1000:.1f} mA, {i ** 2 * 1000 * 1000:.0f} mW en la resistencia")
```

```text
Vf = 2.0 V: 3.0 mA, 9 mW en la resistencia
Vf = 3.0 V: 2.0 mA, 4 mW en la resistencia
```

**La resistencia al límite.** Cambia a 470 Ω y el LED rojo, y sube la fuente a 12,0 V con 50 mA de límite. Mide la tensión en la resistencia, calcula su potencia y sujeta el termopar a su cuerpo con Kapton durante cinco minutos. Con el LED entre 1,8 y 2,0 V y la tolerancia del 5 %:

```python
for vf, r in ((2.0, 470 * 1.05), (1.8, 470 * 0.95)):
    print(f"{(12.0 - vf) ** 2 / r:.3f} W")
```

```text
0.203 W
0.233 W
```

La temperatura que alcance depende del modelo de resistencia y del montaje, así que no hay un valor esperado: compárala con la que da su hoja para la potencia nominal, si la da. Lo que verás es que una resistencia de ¼ W al 90 % de su potencia **quema**: no la toques, mide. Es la razón para escribir la potencia en el esquema.

## Avería

Una compañera ha dibujado en KiCad la fuente del capítulo 6 de *Electrónica de potencia* con un piloto. Como no encontró el símbolo del LED que le gustaba, se hizo uno propio: un triángulo con dos patillas, la 1 a la izquierda, que dibujó como ánodo, y la 2 a la derecha, como cátodo. Le asignó la huella `LED_THT:LED_D3.0mm` de la biblioteca de KiCad. El ERC sale limpio, el DRC también, la placa llega del fabricante y la monta con el LED en el sentido que marca la serigrafía (la huella marca el pad 1 con una forma cuadrada). Al alimentarla con 9 V, la salida da 5,0 V con la carga, pero el piloto no se enciende. Con el multímetro mide 0,00 V en la resistencia de 1 kΩ y 5,0 V entre las patillas del LED. El LED está sano: probado con el diodo del multímetro, se enciende débilmente en un sentido. ¿Dónde está el error?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El LED está montado al revés, y el error está en el **símbolo**. En el símbolo `Device:LED` de KiCad, la patilla 1 es el cátodo y la 2 el ánodo, y la huella `LED_D3.0mm` sigue la misma convención: el pad 1, el cuadrado, es el cátodo. Su símbolo dice lo contrario. Ni el ERC (dos patillas pasivas conectadas) ni el DRC (la placa respeta la netlist) pueden verlo: la red de la resistencia, que ella llamó ánodo, va al pad 1, y quien monta pone allí el cátodo, como marca la huella.

Las medidas cuadran: sin corriente, la resistencia no cae nada y toda la salida queda en el LED, en inversa. Con 5 V no suele estropearse (muchos LED especifican unos 5 V de tensión inversa máxima; mira la del tuyo).

Arreglo en esta placa: girar el LED contra la serigrafía. Arreglo de verdad: el símbolo de la biblioteca, o el suyo con la patilla 1 como cátodo. Símbolos y huellas se emparejan **por número de patilla**, y ese número es un contrato que nadie comprueba por ti.
</details>

## Resumen

- El esquema es la fuente del diseño: de él salen la netlist, la lista de materiales y las huellas. Un error en el esquema se copia a la placa sin que nada lo detecte.
- Señal de izquierda a derecha, alimentación arriba y masa abajo, uniones en T y no cruces de cuatro cables, etiquetas para lo que viaja lejos.
- Las redes con nombre (`VIN`, `+5V`, `ADC_NTC`) se encuentran luego en la placa y en el banco. Etiquetas locales, globales y jerárquicas se diferencian por su alcance; los símbolos de alimentación son globales por su valor.
- La jerarquía convierte la hoja raíz en un diagrama de bloques y permite reutilizar hojas; para circuitos pequeños, una hoja basta.
- Todo lo que cambia la pieza que se compra (tolerancia, tensión, potencia, dieléctrico, ESR) tiene que estar en el valor o en los campos, calculado en el peor caso.
- Las notas explican las decisiones que otro podría deshacer sin saberlo.
- El ERC comprueba conexiones contra tipos de patilla; PWR_FLAG marca las redes alimentadas desde un conector. Un ERC limpio no dice nada de valores, tensiones, potencias, polaridades, huellas ni de lo que falta: para eso está la revisión patilla a patilla.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el ERC se queja de la red de masa de la fuente y no de la de +5 V, si las dos llegan a patillas de alimentación del regulador?</summary>

La red de +5 V está unida a la patilla 3 del regulador, que el símbolo declara como **salida de alimentación**: para el ERC, esa red ya tiene quien la alimente, y las entradas de alimentación que cuelguen de ella (por ejemplo, la de un microcontrolador) están servidas. La red de masa solo tiene la patilla 2 del regulador, que es una **entrada de alimentación**, y patillas pasivas (condensadores, LED, conector). Nadie la «alimenta», así que el ERC da el error. Es lo que dice el manual de KiCad: los reguladores declaran su masa como entrada para que varios puedan compartirla sin que haya dos salidas de alimentación unidas. La solución es un PWR_FLAG en la masa del conector de entrada, por donde entra realmente la alimentación; y otro en la entrada de 9 V, que tiene el mismo problema con la patilla IN.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres alimentar desde la salida de la fuente (5 V) un LED azul de 3,0 V a unos 10 mA, con una resistencia de la serie E12 y tolerancia del 5 %. Elige el valor y la potencia, y escribe lo que pondrías en el esquema.</summary>

Con 5 V y 3,0 V de LED quedan 2 V para la resistencia: `2/0,010 = 200 Ω`. En E12, 180 o 220 Ω. Con 220 Ω la corriente nominal es de 9,1 mA, que está bien. El peor caso de potencia, con la salida en su máximo de 5,25 V, la tensión del LED en un mínimo que tomo de 2,8 V (compruébalo en la hoja del LED) y la resistencia un 5 % baja:

```python
i, p = led(5.25, 220, 0.05, 2.8)
print(f"{i * 1000:.1f} mA, {p * 1000:.0f} mW")  # => 11.7 mA, 29 mW
```

11,7 mA y 29 mW: una resistencia de ⅛ W (125 mW) tiene margen de sobra, y una de ¼ W, más. En el esquema: `R2`, valor `220`, campos `Tolerance = 5%` y `Power = 0.125W` (o «220 5% ⅛W» en el valor si prefieres verlo en el dibujo), la huella que corresponda a la potencia elegida, y en el LED, el color y la referencia del fabricante, porque la tensión directa depende de ella.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el esquema de un compañero: un sensor de 3,3 V con salida I2C conectado a un ATmega328P a 5 V, con resistencias de pull-up de 4,7 kΩ a +5V en SDA y SCL. El ERC sale limpio. ¿Lo darías por bueno?</summary>

No sin mirar la hoja del sensor. El ERC no sabe nada de niveles: SDA y SCL son bidireccionales o de colector abierto en los dos símbolos, y la conexión es válida para su matriz. Pero con los *pull-up* a 5 V, en reposo, las patillas del sensor de 3,3 V quedan a 5 V. Si su hoja no las declara tolerantes a 5 V (lo habitual es un máximo absoluto de la alimentación más unas décimas), la corriente entra por sus diodos de protección y puede dañarlo o alimentarlo a través de ellos. Soluciones: *pull-up* a 3,3 V (comprobando en la hoja del ATmega328P que su umbral de entrada alto a 5 V, que da como fracción de la alimentación, lo admite) o un traductor de niveles. Y una nota en el esquema con lo decidido. Es el tipo de error que solo encuentra una revisión con las hojas de datos delante.
</details>
