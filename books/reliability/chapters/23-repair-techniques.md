# Técnicas de reparación

Has encontrado la avería con el método de la parte III: el condensador que falla, el regulador muerto, la pista cortada. Ahora hay que arreglarla, y aquí empieza un oficio distinto del de montar. El capítulo 23 de *Diseño de placas* enseñó a soldar una placa **nueva**: pads limpios, componentes que llegan de su cinta, un horno con un perfil para toda la placa. Reparar es trabajar sobre una placa que ya pasó por el horno, que tiene vecinos pegados al componente que quieres quitar, planos de masa que se llevan el calor, a veces barniz encima y casi siempre una aleación sin plomo que funde a 217 °C. Y con una condición que el montaje no tiene: **no estropear lo que funciona**.

Este capítulo explica por qué los pads se despegan (con la adherencia del cobre que dan las hojas de los laminados) y por qué un pad unido a un plano no llega a fundir aunque subas la temperatura (con una cuenta de resistencias térmicas que dice cuándo hace falta una punta más gruesa y cuándo precalentar); cómo se desuelda con malla, con bomba y con aire caliente; cómo se sustituyen chips de dos terminales, SOIC, QFP y QFN; cómo se rehacen pistas y pads levantados y se tienden puentes con hilo esmaltado; por qué el flux que no limpias puede crear una avería nueva meses después; y qué hacer con el barniz protector. Las cifras de los materiales salen de sus hojas de datos, citadas; los modelos térmicos son de primer orden y llevan sus hipótesis a la vista.

!!! nota "Seguridad"
    - **Solo placas de baja tensión.** Lo de este capítulo se hace en placas de aparatos de pilas o de USB, en la salida de un adaptador homologado y en las placas de los libros anteriores. Nada que se enchufe directamente a la red se abre (capítulo 27 de *Electrónica de potencia* y capítulo 25 de este libro). Antes de soldar, desconecta la alimentación y **descarga los condensadores grandes** con una resistencia (no con un destornillador).
    - **Baterías de litio, fuera.** Desconecta la batería antes de soldar en la placa y nunca sueldes directamente a una celda: el calor del soldador llega al interior de la celda, y una celda dañada puede incendiarse. Las celdas se cambian por otras con lengüetas soldadas de fábrica, o con su conector. Una batería hinchada no se carga ni se reutiliza: se lleva a reciclar.
    - **Humos.** Lo que sube al soldar es flux quemado, y los humos del flux de colofonia son una causa conocida de asma laboral (capítulo 23 de *Diseño de placas*): extractor o ventilador que aleje el humo de la cara.
    - **Plomo.** Si la placa es antigua o usas aleación con plomo, el riesgo es tragarlo: manos lavadas al terminar y nada de comer en la mesa.
    - **Alcohol isopropílico.** Su ficha internacional de seguridad química (ICSC 0554, de la OIT) lo clasifica como **muy inflamable**: punto de inflamación de 11,7 °C en vaso cerrado y mezclas explosivas con el aire entre el 2 y el 12 % en volumen. A temperatura ambiente ya desprende vapor suficiente para arder con una chispa. Úsalo en poca cantidad, con la estación de aire caliente apagada y lejos del soldador, y deja que se evapore antes de volver a calentar.
    - **Gafas.** La malla y la bomba salpican estaño, y los muelles de las pinzas lanzan componentes pequeños a la cara.

## Reparar no es montar

Tres diferencias hacen que una reparación no sea un montaje en pequeño, y cada una pide una precaución distinta.

**El calor ya no es uniforme.** En el horno, toda la placa sube a la vez y el componente que más tarda tiene tiempo de alcanzar a los demás (capítulo 23 de *Diseño de placas*). Con un soldador o una boquilla de aire calientas un punto y el resto de la placa está a temperatura ambiente: el calor se va hacia lo frío por el cobre, y la diferencia de temperatura entre el punto caliente y su entorno dobla y estira la placa. Por eso en reparación se **precalienta** siempre que se puede: una placa a 100 °C necesita mucho menos calor local para llegar a la fusión que una a 25 °C.

**Cada ciclo térmico consume vida.** La capa de intermetálicos que une la soldadura al pad crece cada vez que la soldadura se funde, y una capa gruesa es frágil. El adhesivo que pega el cobre al laminado se debilita con cada calentón. Los componentes cerámicos se agrietan con los cambios bruscos de temperatura (capítulo 3). Una reparación tiene que hacerse **en el menor número de calentamientos posible**: pensada antes de encender el soldador, no probando.

**Hay que documentar antes de quitar.** Una vez fuera, un diodo no dice hacia dónde estaba, un conector no dice qué patilla era la 1 y un puente de cero ohmios no dice si estaba puesto. Antes de desoldar: una foto con buena luz, la orientación de los polarizados apuntada, el código del componente leído con lupa (capítulo 14) y, si vas a cambiar varios, una etiqueta por cada uno. Es el primer apartado del informe de reparación del capítulo 26.

## Por qué un pad se despega

Un pad es una lámina de cobre de 35 µm pegada al laminado por la resina del propio laminado. Esa unión tiene una resistencia medible, la **adherencia al pelado** (*peel strength*): la fuerza, por milímetro de ancho, que hay que hacer para arrancar una tira de cobre tirando de ella. La hoja de datos del laminado Isola 370HR, un FR-4 de alta temperatura de transición vítrea (Tg de 180 °C), da **1,25 N/mm** para cobre de perfil normal, tanto después de un choque térmico como medida a 125 °C, y 1,14 N/mm después de los baños químicos del proceso de fabricación. Es poco más de un newton por milímetro: el peso de unos cien gramos.

```python
G = 9.81
ADHERENCIA = 1.25          # N/mm: Isola 370HR, cobre de perfil normal, a 125 °C


def fuerza_pelado(ancho_mm, adherencia=ADHERENCIA):
    """Fuerza para empezar a pelar un pad tirando de uno de sus bordes (N)."""
    return ancho_mm * adherencia


def gramos(newton):
    return round(newton / G * 1000)


print(round(fuerza_pelado(0.8), 2), gramos(fuerza_pelado(0.8)))  # => 1.0 102
print(round(fuerza_pelado(0.25), 2), gramos(fuerza_pelado(0.25)))  # => 0.31 32
```

Un pad de 0603 (0,8 mm de ancho en la huella de KiCad) se despega con el peso de cien gramos tirando de un borde; un pad de un QFN de 0,4 mm de paso (0,25 mm de ancho), con el de treinta. Con unas pinzas haces sin esfuerzo varios newtons. Y eso es a 125 °C: la hoja no da la adherencia a la temperatura de soldar, y no hay que inventarla, pero sí se sabe hacia dónde va. Por encima de su temperatura de transición vítrea, la resina pasa de rígida a gomosa, y la misma hoja lo muestra con otro número: la dilatación en el grueso de la placa (el eje z) pasa de 45 ppm/°C por debajo de la Tg a **230 ppm/°C** por encima, con una dilatación total del 2,8 % entre 50 y 260 °C.

```python
grueso = 1.6               # mm
dilatacion_total = 0.028   # 50 → 260 °C, Isola 370HR, eje z
print(round(grueso * dilatacion_total * 1000), "µm")  # => 45 µm
print(round(230 / 45, 1))  # => 5.1
```

Una placa de 1,6 mm crece 45 µm de grueso al pasar de 50 a 260 °C, más que el grueso del propio cobre, y por encima de la Tg crece cinco veces más deprisa que por debajo. Un FR-4 normal tiene la Tg bastante más baja que los 180 °C de este laminado, así que a la temperatura de soldar su resina está todavía más lejos de su estado rígido. De ahí las tres causas de casi todos los pads arrancados:

1. **Tirar antes de que funda del todo.** Es la causa número uno. Si un terminal sigue sujeto por estaño sólido y el otro ya está libre, al levantar el componente haces palanca sobre el pad sujeto, cuya resina está blanda: el pad sale con el componente. La regla es que **nada se levanta hasta que todo está líquido**, y entonces el componente sale solo, sin fuerza.
2. **Calentar demasiado tiempo o demasiadas veces.** Cada minuto por encima de la Tg ablanda la resina y la degrada; cada ciclo empeora la unión. Un pad que ha aguantado tres intentos fallidos sale en el cuarto.
3. **Raspar o hacer palanca con la punta.** La punta del soldador no es una herramienta mecánica: empujar un pad caliente de lado lo arranca como si fuera una pegatina.

Los pads con **vía** debajo o unidos a una pista ancha aguantan más, porque el cobre los ancla; los pads de una pista fina o aislados, como los de los componentes de dos terminales o los de las patillas que no se conectan a nada, son los más frágiles. Cuando estés a punto de desoldar uno de esos, más flux y más paciencia.

## La masa térmica: por qué un pad no funde

El problema contrario es igual de común: apoyas la punta en el terminal de un condensador unido al plano de masa y el estaño no funde, o funde a medias, con aspecto de arena. La tentación es subir la temperatura de la estación. Casi siempre es la decisión equivocada, y un modelo de resistencias térmicas lo explica.

El calor sale de la punta, cruza el contacto entre la punta y el pad (la gota de estaño fundido que hace de puente térmico) y se reparte por el cobre de la placa hacia las zonas frías. En régimen permanente es un divisor de tensión con temperaturas en lugar de voltios: la punta a `T_punta`, el ambiente a `T_amb`, la resistencia del contacto `R_c` y la del cobre que se lleva el calor `R_s`. El pad queda en

`T_pad = T_amb + (T_punta − T_amb) · R_s / (R_s + R_c)`

y la temperatura del pad solo se acerca a la de la punta si `R_s` es mucho mayor que `R_c`. Para el cobre, dos geometrías:

- **Un pad al final de una pista fina**: el calor se va por una tira de cobre de ancho `w`, grueso `t` y largo `L`: `R = L / (k·w·t)`.
- **Un pad unido a un plano sin alivio térmico**: el calor se reparte en todas las direcciones desde un círculo de radio `a` (el pad) hasta un radio `b` (donde el plano ya está frío): `R = ln(b/a) / (2π·k·t)`. Es la resistencia de una corona de cobre, la misma fórmula que la de un cable coaxial con conductividad en vez de resistividad.

La conductividad del cobre es del orden de 400 W/(m·K) (el electrodepositado de las placas conduce algo menos que el cobre puro). Tomo como **hipótesis** que el plano está frío a 20 mm del pad (en realidad el calor también se va al laminado y al aire, lo que hace el plano todavía más eficaz como disipador), y para el contacto entre punta y pad, 10 K/W con una punta cónica fina y 4 K/W con una punta de pala ancha. No son medidas: son órdenes de magnitud plausibles para ver la tendencia.

```python
import math

K_CU = 400.0               # W/(m·K), del orden del cobre de una placa
T_CU = 35e-6               # m: cobre de 35 µm (1 oz)


def r_pista(largo, ancho, t=T_CU):
    return largo / (K_CU * ancho * t)


def r_plano(a, b=20e-3, t=T_CU, planos=1):
    """Resistencia de una corona de cobre de radio a a radio b; varios planos en paralelo."""
    return math.log(b / a) / (2 * math.pi * K_CU * t) / planos


def t_pad(t_punta, r_cobre, r_contacto, t_amb=25.0):
    return t_amb + (t_punta - t_amb) * r_cobre / (r_cobre + r_contacto)


print(round(r_pista(10e-3, 0.25e-3)))  # => 2857
print(round(r_plano(0.5e-3), 1), round(r_plano(0.5e-3, planos=3), 1))  # => 41.9 14.0
```

Una pista de 0,25 mm y 10 mm de largo es casi un aislante térmico: 2857 K/W. Un plano de una placa de dos capas, 42 K/W. Y un pad que baja por una vía a los dos planos interiores de una placa de cuatro capas, además del plano de su cara, tiene tres coronas en paralelo: 14 K/W. Con la punta a 350 °C:

```python
casos = {
    "pista fina": r_pista(10e-3, 0.25e-3),
    "plano, 2 capas": r_plano(0.5e-3),
    "3 planos, 4 capas": r_plano(0.5e-3, planos=3),
}
for nombre, r in casos.items():
    fina, pala = t_pad(350, r, 10), t_pad(350, r, 4)
    print(f"{nombre:18} punta fina {fina:5.0f} °C   pala {pala:5.0f} °C")
```

```text
pista fina         punta fina   349 °C   pala   350 °C
plano, 2 capas     punta fina   287 °C   pala   322 °C
3 planos, 4 capas  punta fina   214 °C   pala   278 °C
```

En la placa de cuatro capas, la punta fina a 350 °C deja el pad en 214 °C: **por debajo de los 217 °C de la SAC305**. No funde, por mucho que esperes. Y si subes la estación a 400 °C, el pad llega a 244 °C, pero la punta quema el flux antes de que haga su trabajo, se oxida y el contacto empeora. La punta de pala, a los mismos 350 °C, deja el pad en 278 °C: la solución era la **geometría del contacto**, no los grados. Es la misma conclusión del capítulo 23 de *Diseño de placas* («mejor una punta más gruesa que más grados»), ahora con el porqué.

```python
p = (350 - 25) / (r_plano(0.5e-3, planos=3) + 4)
print(round(p, 1), "W")  # => 18.1 W
print(round(t_pad(400, r_plano(0.5e-3, planos=3), 10)))  # => 244
```

La punta tiene que entregar unos 18 W de forma continua para mantener ese pad fundido, y ahí aparece el segundo límite: la potencia del soldador. Un soldador pequeño o barato, con la resistencia térmica entre su calefactor y la punta, ve cómo la punta se enfría en cuanto toca el plano y tarda en recuperarse; las estaciones con el sensor cerca de la punta y más potencia lo notan menos. Las dos últimas herramientas contra la masa térmica son las de la sección del aire caliente: **precalentar** la placa desde abajo (que reduce lo que tiene que subir el pad) y, en los componentes de agujero pasante, calentar por las dos caras a la vez.

![Gráfica de la temperatura del pad frente a la de la punta del soldador, de 250 a 450 °C en el eje horizontal y de 150 a 450 °C en el vertical, con el modelo de primer orden del texto. Hay cuatro rectas: el pad al final de una pista fina, que sigue a la punta casi exactamente; el pad sobre el plano de una placa de dos capas con punta fina, por debajo; el pad unido a tres planos de una placa de cuatro capas con punta fina, todavía más abajo; y el mismo pad con punta de pala, entre las dos anteriores. Una línea horizontal marca la fusión de la SAC305 a 217 °C. Con la punta a 350 °C, el pad de los tres planos con punta fina queda justo por debajo de la fusión, en 214 °C, y con punta de pala sube a 278 °C. Un punto y una nota marcan ese caso: con la punta a 350 °C, el pad se queda en 214 °C y no funde.](figures/23-pad-heat.svg "Temperatura del pad según la de la punta: con tres planos debajo, una punta fina no llega a fundir la SAC305")

## Desoldar con malla

La **malla desoldadora** es una trenza de hilos finos de cobre, a menudo impregnada de flux. Apoyada sobre una unión y calentada con el soldador por encima, absorbe el estaño fundido por **capilaridad**: el estaño moja el cobre limpio de la trenza y se mete entre sus hilos por la misma tensión superficial que lo hace subir por un terminal. Por eso funciona solo si la trenza está limpia y con flux, y por eso la parte ya llena de estaño no absorbe más: se corta y se usa un trozo nuevo.

La técnica, para quitar el estaño de un pad o de una fila de patillas:

1. **Flux sobre la unión**, aunque la malla ya lo lleve: el estaño viejo está oxidado y el flux de la malla se quema en los primeros segundos.
2. La malla encima, con un ancho parecido al del pad (una malla mucho más ancha es un disipador más que hay que calentar).
3. La punta **encima de la malla**, apretando lo justo para el contacto térmico. Espera a ver el estaño subir por la trenza; tarda uno o dos segundos en un pad pequeño.
4. **Levanta la malla y la punta a la vez**. Si retiras primero la punta, el estaño se solidifica con la malla pegada al pad, y al tirar de la malla te llevas el pad. Es la causa número uno de la sección anterior en su versión de malla.
5. Nunca arrastres la malla con fuerza sobre los pads: es un estropajo de cobre sobre una pegatina caliente.

La malla es la herramienta para **limpiar** pads después de quitar un componente, para quitar puentes y para vaciar las patillas de un SOIC o un QFP antes de levantarlo. Para los terminales de agujero pasante vacía la superficie, pero no el interior del agujero.

## Desoldar con bomba

La **bomba desoldadora** es un pistón con un muelle: lo cargas, acercas la boquilla a la unión fundida y, al soltar el gatillo, el pistón retrocede de golpe y aspira el estaño. Es la herramienta de los componentes de agujero pasante: una sola aspiración bien hecha vacía el agujero entero y la patilla queda suelta.

Lo que decide si funciona es que el estaño esté **fundido en todo el agujero** cuando aspiras, no solo en la superficie. En un agujero unido a un plano, por la cuenta de la sección anterior, el estaño de dentro puede seguir sólido aunque el de arriba brille. Dos trucos:

- **Añadir estaño antes de aspirar.** Parece absurdo, pero una gota de estaño nuevo con su flux fresco mejora el contacto térmico entre la punta y la unión (baja `R_c`) y hace que todo el volumen funda a la vez. En una placa sin plomo, añadir estaño con plomo además baja la temperatura de fusión de la mezcla; si lo haces, ten en cuenta que esa placa ya no cumple la restricción de plomo de la directiva RoHS (capítulo 25), lo que en una reparación de un aparato propio es asunto tuyo, pero no en uno que vas a vender.
- **Calentar por el otro lado.** Con la placa de canto, la punta en la cara de abajo y la boquilla en la de arriba (o al revés), el calor no tiene que atravesar el agujero entero.

Si después de dos intentos la patilla sigue pegada a una pared del agujero, no fuerces: rellena de estaño y vuelve a empezar, o corta el componente (si lo vas a tirar) y saca las patillas de una en una mientras calientas. El retroceso de la bomba golpea la placa: sujétala bien y aleja la boquilla de los componentes pequeños de alrededor.

## Aire caliente

La **estación de aire caliente** funde todas las uniones de un componente a la vez, y es la única forma razonable de quitar un componente con los terminales debajo (QFN, componentes con almohadilla térmica) o con muchas patillas (QFP). También es la forma más rápida de estropear lo que hay alrededor, porque el aire no sabe dónde acaba el componente.

Los límites del componente son los del capítulo 23 de *Diseño de placas*: la norma J-STD-020 lo califica para aguantar un perfil hasta su temperatura de clasificación, de 245 a 260 °C según el grueso y el volumen del encapsulado, con no más de 30 s a menos de 5 °C de ese pico. El aire de la boquilla sale bastante más caliente que eso (lo que importa es la temperatura que alcanza la pieza, no la del aire), así que el control es el **tiempo**: mantener la boquilla moviéndose en círculos pequeños sobre el componente, mirar cuándo se funde la soldadura (los meniscos brillan y el componente se mueve un poco si lo tocas con las pinzas sin hacer fuerza) y retirarlo en ese instante.

El precalentamiento cambia mucho la cuenta. El calor que hay que meter en la zona para llevarla a la fusión es proporcional a lo que tiene que subir:

```python
FUSION = 217.0
for t_inicial in (25, 100, 150):
    print(t_inicial, round((FUSION - t_inicial) / (FUSION - 25), 2))
```

```text
25 1.0
100 0.61
150 0.35
```

Con la placa precalentada a 100 °C desde abajo (con una placa calefactora o un precalentador de infrarrojos), el aire tiene que aportar el 61 % del calor; a 150 °C, solo un tercio. Eso significa menos tiempo con el componente cerca de su límite, menos diferencia de temperatura entre la zona caliente y el resto (menos flexión de la placa, menos riesgo para los cerámicos vecinos) y menos tiempo con la resina por encima de la Tg. En reparación de placas de varias capas es casi obligatorio.

Para proteger lo de alrededor: **cinta de poliimida** sobre los conectores de plástico y los componentes vecinos, o una lámina de aluminio doblada como pantalla. Empieza con poco caudal de aire: un caudal alto sopla los 0402 de alrededor fuera de su sitio en cuanto se funde su estaño. Y retira los condensadores electrolíticos y las piezas de plástico cercanas antes de empezar si se pueden quitar con soldador.

## Sustituir componentes de montaje superficial

### Chips de dos terminales

Para quitarlos: dos soldadores a la vez (o unas pinzas térmicas, que son dos puntas enfrentadas) funden los dos extremos al mismo tiempo y el componente sale sin palanca. Con un solo soldador, una gota grande de estaño que cubra los dos terminales a la vez hace lo mismo en un 0603 o un 0402: el estaño fundido une térmicamente los dos extremos. Con aire caliente, un par de segundos y pinzas.

Después, **limpia los pads** con malla y flux hasta dejarlos planos, y suelda el nuevo como en el montaje: estaña un pad, fija el componente con ese estaño, suelda el otro y repasa el primero. Un condensador cerámico multicapa nuevo no se suelda nunca con la punta apoyada en su cuerpo: el choque térmico agrieta el cerámico por dentro (capítulo 3), una grieta que no se ve y que acaba en un cortocircuito semanas después. La punta va sobre el pad y el estaño llega al terminal.

### SOIC y QFP

Tres maneras de quitar un chip con patillas a los lados:

- **Aire caliente**, con la boquilla moviéndose por todo el perímetro hasta que todas las patillas estén fundidas, y el chip se levanta recto con pinzas (o con una ventosa) sin fuerza. Es la más rápida.
- **Aleación de bajo punto de fusión**: se funde sobre todas las patillas una aleación especial (con bismuto o indio) que, al mezclarse con la soldadura de la placa, baja su punto de fusión y la mantiene líquida varios segundos. Se recorre el perímetro con el soldador y el chip sale. Después hay que limpiar a fondo toda esa aleación con malla, porque una unión nueva hecha sobre restos de bismuto es frágil.
- **Cortar las patillas** con un cúter fino o una cuchilla, a ras del cuerpo, si el chip se va a tirar. Las patillas sueltas se quitan una a una con el soldador. Es la que menos calor mete en la placa y la más segura para los pads, y la única que vale cuando no hay aire caliente.

Para soldar el nuevo, el método del montaje a mano: pads limpios y planos, flux abundante, el chip alineado mirando las cuatro esquinas con lupa, dos patillas opuestas para fijarlo, comprobar de nuevo la alineación y arrastrar una gota por cada fila. Después, la inspección de la que nadie se libra: **todas** las parejas de patillas vecinas con el polímetro en continuidad (capítulo 24 de *Diseño de placas*).

### QFN y componentes con almohadilla térmica

Un QFN no tiene patillas: tiene pads en el borde de la cara de abajo y, casi siempre, una almohadilla térmica grande en el centro, soldada a un pad de la placa con vías al plano de masa. Esa almohadilla es la que complica todo: tiene la masa térmica de los planos detrás (la cuenta de la sección de la masa térmica) y es la última en fundir. Si levantas el chip cuando el borde ya está líquido y el centro no, arrancas el pad central con sus vías.

El orden: **precalentar** desde abajo, aire caliente por arriba hasta que el chip se mueva libremente al tocarlo, y levantarlo. Para el nuevo: limpia los pads con malla, estaña **muy poco** el pad central (un exceso hace que el chip flote sobre una gota y los pads del borde no lleguen a tocar los suyos) y estaña los del borde con una capa fina; o, mejor, pasta en jeringa con poca cantidad. Colócalo alineado, aire caliente hasta que se autocentre (se le ve moverse y asentarse), y deja enfriar sin tocarlo.

Los puentes de un QFN no se ven: están debajo. La comprobación es eléctrica: continuidad entre pads vecinos en las pistas que salen de ellos, la resistencia de cada alimentación a masa y, al encender, la fuente con límite de corriente (capítulo 13).

## Pistas cortadas y pads levantados

Una pista cortada (por un golpe, por una grieta en la placa, por un destornillador) o un pad arrancado no son el final de la placa. La reparación es un **puente** de hilo que sustituye al cobre perdido.

**Una pista cortada**: raspa con cuidado la máscara de soldadura a los dos lados del corte con un cúter o un lápiz de fibra de vidrio hasta ver el cobre brillante (unos milímetros a cada lado), estaña esas dos zonas, y suelda encima un trozo de hilo de cobre desnudo o esmaltado que una las dos. Si la pista es fina y el corte corto, un hilo de una trenza de malla vale. Fija el hilo con una gota de pegamento o de barniz para que no trabaje con las vibraciones.

**Un pad levantado**: si el pad se ha despegado pero sigue unido a su pista, a veces se puede pegar de nuevo con una gota de resina epoxi debajo, dejarla curar y soldar encima con muy poco calor. Lo más fiable es **olvidar el pad**: suelda el terminal del componente directamente a un hilo que vaya hasta el siguiente punto de la misma red (otro pad, una vía con su anillo raspado, el terminal de otro componente), y fija el componente con pegamento, porque ya no hay pad que lo sujete. Si el pad arrancado era el de una vía, un hilo fino a través de la vía, soldado por las dos caras, une de nuevo las capas.

¿Es el hilo peor conductor que la pista? Al contrario, casi siempre es mejor. La resistencia de un conductor es `ρ·L/A`, y un hilo de 0,2 mm de diámetro tiene más sección que una pista de 0,25 mm en cobre de 35 µm:

```python
import math

RHO_CU = 1.72e-8           # Ω·m, cobre a 20 °C


def r_hilo(largo, diametro):
    return RHO_CU * largo / (math.pi * (diametro / 2) ** 2)


def r_pista_el(largo, ancho, t=35e-6):
    return RHO_CU * largo / (ancho * t)


print(round(r_hilo(30e-3, 0.2e-3) * 1000, 1), "mΩ")  # => 16.4 mΩ
print(round(r_pista_el(30e-3, 0.25e-3) * 1000, 1), "mΩ")  # => 59.0 mΩ
print(round(math.pi * 0.1e-3**2 / (0.25e-3 * 35e-6), 1))  # => 3.6
```

Treinta milímetros de hilo de 0,2 mm tienen 16 mΩ, frente a los 59 mΩ de la misma longitud de pista: el hilo tiene 3,6 veces más sección. Para corrientes de alimentación de unos cientos de miliamperios, un hilo de 0,2–0,3 mm sobra. Donde el puente sí puede empeorar las cosas es en las **señales rápidas**: un hilo al aire, lejos del plano de retorno, tiene más inductancia que la pista sobre el plano (capítulo 9 de *Diseño de placas*), y un puente largo en una línea de reloj o en un par diferencial cambia su impedancia (capítulo 13 del mismo libro). En esas, el puente lo más corto posible y pegado a la placa.

![Dos dibujos en corte de una placa. Arriba, una pista cortada: a los dos lados del corte se ha raspado la máscara verde hasta el cobre, se ha estañado, y un hilo de cobre une las dos zonas por encima del corte, sujeto con una gota de pegamento. Abajo, un pad arrancado: el pad de cobre se ha despegado del laminado y ya no está; el terminal del componente se ha soldado a un hilo que va hasta la vía más cercana de la misma red, a la que se ha raspado el anillo; el componente queda sujeto a la placa con una gota de pegamento bajo su cuerpo.](figures/23-trace-repair.svg "Dos reparaciones con hilo: una pista cortada puenteada y un pad arrancado sustituido por un hilo hasta la vía más cercana")

## Puentes con hilo esmaltado

Los puentes largos (de una patilla de un chip a otra al otro lado de la placa, para corregir un error de diseño o sustituir una pista interior rota que no se ve) se hacen con **hilo esmaltado**: hilo de cobre fino cubierto con un esmalte aislante, el mismo de los bobinados. El esmalte deja tender el hilo por encima de otras pistas y componentes sin que haga contacto.

Hay dos familias de esmalte. Los **soldables** (habitualmente de poliuretano) se descomponen con el calor del estaño: basta con estañar la punta del hilo con el soldador y una gota de estaño hasta que el esmalte desaparece y el cobre se moja. Los **no soldables** (de mayor temperatura, los de motores) no se van con el estaño y hay que rasparlos con una cuchilla o papel de lija fino. Si al estañar la punta el estaño hace una bola que no se agarra, el esmalte es de los segundos. La hoja del hilo lo dice; si es de un rollo sin etiqueta, prueba en un trozo antes de trabajar en la placa.

El procedimiento:

1. Mide el recorrido y corta el hilo algo más largo. Estaña solo las dos puntas, unos milímetros.
2. Suelda primero el extremo más difícil (la patilla de paso fino) con muy poco estaño y la punta fina. Una patilla de un QFP de 0,5 mm acepta un hilo de 0,1–0,15 mm si se suelda en su codo, donde hay más metal.
3. Tiende el hilo por un camino que no pase por encima de componentes que se calienten, lejos de los bordes y de los tornillos, y fíjalo cada pocos centímetros con gotas de pegamento o de barniz.
4. Suelda el otro extremo y comprueba con el polímetro: continuidad entre los dos puntos que querías unir, y **ausencia** de continuidad con las patillas vecinas.
5. Apúntalo en el informe y en el esquema: el siguiente que abra la placa tiene que saber que ese hilo es intencionado.

Los fabricantes hacen lo mismo con los prototipos y con las primeras series cuando descubren un error: se llaman puentes de modificación (en la jerga, *ECO wires* o «hilos azules», por el color habitual del aislante) y se documentan en una orden de cambio.

## La limpieza del flux y por qué deja corrosión

El flux hace su trabajo limpiando óxidos con un activador ácido, y lo que queda después no es neutro por definición: es lo que sobró de un producto químico pensado para atacar metales. La norma IPC J-STD-004 clasifica los fluxes con un código de tres partes, como lo explica AIM en su guía: la **composición** (RO de colofonia, RE de resina sintética, OR orgánico, IN inorgánico, este último no se usa en electrónica), la **actividad** (L baja, M media, H alta) y la presencia de **haluros** (0 sin haluros, 1 con ellos). Un flux ROL0 es de colofonia, poco activo y sin haluros; un ORM1 es orgánico, de actividad media y con haluros, que son los que más corroen.

Los fluxes de **no limpiar** (*no-clean*) están formulados para que su residuo, después de calentado del todo en el horno, quede inerte y aislante. El problema de la reparación es la frase «calentado del todo»: con el soldador calientas un punto y extiendes el flux líquido por una zona mayor, y el flux de los bordes no llega a la temperatura que lo inactiva. Ese residuo a medio calentar conserva activador y absorbe humedad. Con humedad y una diferencia de tensión entre dos pistas, pasan dos cosas:

- **Fugas**: el residuo húmedo conduce un poco. En un nudo de baja impedancia no se nota; en uno de alta impedancia, sí.
- **Migración electroquímica**: los iones metálicos se disuelven en el ánodo y viajan hacia el cátodo, donde se depositan en forma de ramas metálicas (dendritas) que crecen entre las dos pistas hasta tocarse. Es el mecanismo de corrosión del capítulo 4, acelerado por el activador del flux.

Lo que hace una fuga en un nudo de alta impedancia, con un ejemplo de los que hay en cualquier aparato de pilas: un divisor de 1 MΩ y 1 MΩ que lleva al ADC la mitad de la tensión de la batería (alta impedancia para no gastar la batería), con un residuo entre la patilla del ADC y una pista de masa cercana. Si el residuo húmedo tiene 50 MΩ:

```python
def paralelo(a, b):
    return a * b / (a + b)


def lectura_divisor(v_bat, r_alto, r_bajo, r_fuga=None, v_fuga=0.0):
    """Tensión en el punto medio del divisor, con una fuga opcional hacia otra pista."""
    if r_fuga is None:
        return v_bat * r_bajo / (r_alto + r_bajo)
    # nudo con tres resistencias: a la batería, a masa y la fuga (a v_fuga)
    g = 1 / r_alto + 1 / r_bajo + 1 / r_fuga
    return (v_bat / r_alto + v_fuga / r_fuga) / g


limpio = lectura_divisor(3.7, 1e6, 1e6)
sucio = lectura_divisor(3.7, 1e6, 1e6, r_fuga=50e6)
print(round(limpio, 3), round(sucio, 3))  # => 1.85 1.832
print(round(2 * sucio, 3), "V de batería leídos")  # => 3.663 V de batería leídos
```

Con 50 MΩ, el error es de 37 mV en la batería: un 1 %, poco para un indicador de carga. Pero la resistencia de un residuo depende de la humedad como un interruptor: seco puede tener gigaohmios, y una mañana húmeda bajar a unos pocos megaohmios.

```python
for r in (1e9, 50e6, 5e6, 1e6):
    print(f"{r / 1e6:6.0f} MΩ  {2 * lectura_divisor(3.7, 1e6, 1e6, r_fuga=r):.2f} V")
```

```text
  1000 MΩ  3.70 V
    50 MΩ  3.66 V
     5 MΩ  3.36 V
     1 MΩ  2.47 V
```

Con 5 MΩ de fuga, el aparato cree que la batería tiene 3,36 V en lugar de 3,70; con 1 MΩ, 2,47 V: un indicador de carga que baila con el tiempo que hace, o un corte por batería baja antes de hora. Es una avería que no estaba antes de la reparación y que aparece semanas después, en días de humedad: exactamente el tipo de fallo intermitente del capítulo 12 que más cuesta encontrar. En nudos de impedancia todavía mayor (la entrada de un amplificador de un sensor, una referencia con su condensador, el oscilador de un reloj de 32 kHz con sus condensadores de pocos picofaradios) el efecto es mucho peor.

**Cómo se limpia**: alcohol isopropílico de alta pureza (el de 99 %, no el de farmacia rebajado con agua) y un cepillo de cerdas de nailon o un bastoncillo que no suelte fibras. El alcohol **disuelve** el residuo, pero si solo frotas, lo extiendes disuelto por una zona mayor y, al evaporarse, lo deja ahí otra vez. Hay que **arrastrarlo**: frotar y, con la placa inclinada, aclarar con más alcohol para que el residuo disuelto escurra fuera de la placa, o absorberlo con un papel sin pelusa. Debajo de los componentes (QFN, chips grandes) el residuo se queda atrapado y cuesta sacarlo: insiste con el cepillo por los bordes. Deja secar del todo antes de alimentar: el alcohol también conduce un poco mientras está húmedo, y es inflamable.

La regla práctica: **si has usado flux en una reparación, limpia**, aunque el bote diga «no limpiar». La etiqueta se refiere al proceso de horno para el que se formuló, no a tu soldador.

## Barniz protector

Muchas placas de aparatos que trabajan en ambientes húmedos o sucios llevan un **barniz protector** (*conformal coating*): una película fina de polímero que cubre la placa y sus componentes y la protege de la humedad, el polvo y la condensación. La norma IPC-CC-830 los clasifica por su química con dos letras: AR (acrílico), ER (epoxi), SR (silicona), UR (poliuretano) y XY (parileno, que se deposita en fase vapor). La guía de MG Chemicals da un grueso típico de 25 a 127 µm (1 a 5 milésimas de pulgada) y resume lo que importa al reparador: el **acrílico** destaca por su facilidad para repararse; el **epoxi** es difícil de trabajar y de reparar.

La razón está en cómo curan. El acrílico seca por evaporación de su disolvente: el polímero no cambia químicamente, y el mismo tipo de disolvente lo vuelve a disolver, así que se puede quitar localmente con un bastoncillo. El epoxi, el poliuretano y la silicona curan por una reacción química que forma una red de enlaces: ya no se disuelven, se ablandan con calor o se atacan con decapantes específicos, o se quitan mecánicamente raspando con cuidado. El parileno, muy fino y muy resistente, casi solo se quita mecánicamente.

Para reparar una placa barnizada:

1. **Identifícalo.** Muchos barnices llevan un trazador que brilla con luz ultravioleta, precisamente para inspeccionarlos: una linterna UV lo revela. Si no sabes cuál es, prueba el disolvente en un borde.
2. **Quítalo solo donde vas a trabajar**: un círculo alrededor del componente y de los puntos de medida. Las puntas del polímetro no atraviesan un barniz entero: una medida «abierta» en una placa barnizada puede ser solo barniz (capítulo 15).
3. **Repara, limpia el flux** (debajo de un barniz, el residuo queda encerrado con la humedad que ya tenía: peor que sin barniz).
4. **Vuelve a barnizar** la zona con un barniz compatible, enmascarando conectores, puntos de prueba, potenciómetros, interruptores y todo lo que tenga que hacer contacto. Un conector barnizado por dentro es un falso contacto garantizado (capítulo 22).

## En la mesa

Una práctica de reparación sobre una placa de desecho, mejor si es de un aparato de baja tensión que ya no se usa (un juguete, un mando, un router viejo; la placa sola, sin su fuente). Necesitas el soldador con una punta fina y otra de pala, malla, bomba, flux, pinzas, lupa, alcohol isopropílico, cepillo, hilo de cobre de 0,2 mm y esmaltado de 0,15 mm, polímetro y, si la tienes, la estación de aire caliente. Respeta todas las normas de la nota de seguridad.

1. **Masa térmica.** Busca dos condensadores cerámicos iguales, uno con sus pads en pistas finas y otro con un pad unido al plano de masa. Con la punta fina a 350 °C, cuenta cuánto tarda en fundir cada uno. Repite con la punta de pala.
2. **Desoldar y volver a soldar** cuatro resistencias de 0603 o 0805 y un SOIC-8, cada uno con un método distinto (dos soldadores o gota grande, malla, aire caliente, cortar patillas). Mide cada resistencia antes de quitarla y después de volver a soldarla.
3. **Un electrolítico de agujero pasante** unido a un plano: quítalo con la bomba, primero sin añadir estaño y después añadiendo una gota.
4. **Una pista cortada**: corta a propósito una pista de una zona que no uses con un cúter, y puentéala con 30 mm de hilo de 0,2 mm. Mide la resistencia entre dos puntos de la pista a 15 mm a cada lado del corte, antes de cortar y después de la reparación (con un polímetro de 4 hilos o con el método de la fuente y la caída de tensión: una fuente con 1 A de límite y el multímetro en milivoltios).
5. **Un puente con hilo esmaltado** entre dos patillas de un SOIC separadas varios centímetros. Comprueba la continuidad y la ausencia de cortos con las vecinas.
6. **Limpieza**: deja una zona con el flux sin limpiar y otra limpia con alcohol. Míralas con lupa con luz rasante, y, si tienes un megóhmetro o un polímetro que mida gigaohmios, mide la resistencia entre dos pistas vecinas de cada zona antes y después de echarles el aliento.

Lo que esperar, de los cálculos del capítulo:

```python
pista_antes = r_pista_el(30e-3, 0.25e-3)
reparada = r_hilo(30e-3, 0.2e-3)
print(round(pista_antes * 1000), "mΩ antes y", round(reparada * 1000), "mΩ con el puente")  # => 59 mΩ antes y 16 mΩ con el puente
print(round(1.0 * pista_antes * 1000), "mV con 1 A")  # => 59 mV con 1 A
```

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Tiempo hasta fundir, pad en pista fina | un segundo o menos | `R_s` de miles de K/W: el pad sigue a la punta |
| Tiempo hasta fundir, pad en plano, punta fina | bastante más, o no funde del todo | `R_s` de decenas de K/W, comparable a `R_c` |
| El mismo pad, punta de pala | funde antes que con la fina a la misma temperatura | `R_c` menor |
| Resistencias tras volver a soldarlas | el mismo valor que antes, dentro de su tolerancia | si cambia, unión mal mojada o componente dañado |
| 30 mm de pista de 0,25 mm (35 µm) | unos 59 mΩ (59 mV con 1 A) | `ρ·L/A`, según el ancho y el cobre reales de tu placa |
| Esa pista cortada y puenteada con 30 mm de hilo de 0,2 mm | unos 16 mΩ más las dos soldaduras | `ρ·L/A` |
| Puente esmaltado | continuidad entre sus extremos; nada con las vecinas | si pita con una vecina, esmalte raspado o estaño de más |
| Residuo de flux sin limpiar con aliento | la resistencia cae mucho respecto a la zona limpia | el residuo absorbe humedad |

Las dos últimas resistencias dependen del ancho real de la pista y del grueso del cobre de tu placa, que no conoces: lo que vale es la relación, que el puente no empeore la pista. Y si tu polímetro no mide gigaohmios, la medida de la limpieza se queda en la lupa: el residuo se ve como una película brillante o pegajosa alrededor de la unión.

## Avería

Una estación meteorológica de pilas, con un sensor de humedad y temperatura y una pantalla. El usuario cambió él mismo el conector de las pilas, que se había roto, soldando los cables nuevos en la placa con mucho flux en gel «para que quedara bien». Funcionó perfectamente durante dos semanas. Desde entonces, las mañanas húmedas el indicador de pilas marca «pila baja» y el aparato se apaga, y por la tarde vuelve a funcionar con las mismas pilas. Las medidas, una mañana húmeda, con el aparato apagado por pila baja:

- Tensión de las dos pilas AA, en bornes: 3,05 V (pilas a media vida).
- La placa usa un divisor de 1 MΩ y 1 MΩ para que el microcontrolador mida la batería por su ADC; la tensión en el punto medio, medida con un multímetro de 10 MΩ de impedancia de entrada: 1,30 V.
- Alrededor de los pads del conector nuevo y de las resistencias del divisor, que están al lado, hay una película brillante y algo pegajosa.
- Resistencia entre el punto medio del divisor y la masa, sin pilas: varía entre 0,6 y 0,8 MΩ según dónde apoyes la punta (el valor esperado, sin pilas y con la otra resistencia a la batería ausente, es 1 MΩ en paralelo con lo que haya colgado del ADC).

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El residuo de flux húmedo hace de **resistencia de fuga** en paralelo con la resistencia de abajo del divisor. Sin pilas, la resistencia del punto medio a masa debería ser 1 MΩ (la entrada del ADC apenas carga); se mide entre 0,6 y 0,8 MΩ, así que hay en paralelo algo de entre 1,5 y 4 MΩ:

```python
def fuga_paralela(r_medida, r_nominal=1e6):
    return r_medida * r_nominal / (r_nominal - r_medida)


print(round(fuga_paralela(0.6e6) / 1e6, 1), round(fuga_paralela(0.8e6) / 1e6, 1))  # => 1.5 4.0
```

Con las pilas, el multímetro de 10 MΩ también carga el punto medio, así que su lectura no es la que ve el ADC; pero la que ve el ADC sale igual de la cuenta. Con una fuga de 1,5 MΩ a masa en paralelo con la resistencia de abajo:

```python
r_bajo = paralelo(1e6, 1.5e6)
v_adc = 3.05 * r_bajo / (1e6 + r_bajo)
print(round(v_adc, 3), round(2 * v_adc, 2))  # => 1.144 2.29
```

El microcontrolador ve 1,14 V y, multiplicando por dos como si el divisor fuera el de diseño, cree que las pilas tienen 2,29 V: «pila baja», y apaga. Por la tarde el residuo se seca, su resistencia sube a cientos de megaohmios y la lectura vuelve a ser buena. Que el fallo empezara dos semanas después de la reparación y que dependa de la humedad son las dos pistas que lo delatan: el flux en gel extendido alrededor de las soldaduras nuevas, sin limpiar, a medio calentar.

La reparación: limpiar a fondo con alcohol isopropílico del 99 % y cepillo, arrastrando el residuo fuera de la placa, sobre todo alrededor del divisor; dejar secar; medir de nuevo la resistencia del punto medio a masa sin pilas (tiene que salir 1 MΩ, o muy cerca) y comprobarla otra vez después de echarle el aliento (no debe moverse). Si la placa lleva barniz, la zona del conector se vuelve a barnizar después de limpiar. En el informe, la causa raíz: residuo de flux de una reparación anterior; y la lección para la siguiente: si usas flux, limpias.
</details>

## Resumen

- Reparar no es montar: calor local en vez de uniforme (precalentar), cada ciclo térmico consume vida (pocas pasadas, pensadas antes), y hay que documentar antes de quitar nada.
- El cobre está pegado al laminado con una adherencia de poco más de 1 N/mm (1,25 N/mm a 125 °C en el Isola 370HR). Un pad de 0603 se arranca con el peso de 100 g tirando de un borde. Por encima de la Tg la resina se ablanda y la placa se dilata cinco veces más deprisa en su grueso. Nada se levanta hasta que todo está líquido.
- Un pad unido a planos es un divisor térmico entre el contacto de la punta y la resistencia del cobre. Con tres planos (14 K/W) y una punta fina (10 K/W de contacto, hipótesis), la punta a 350 °C deja el pad en 214 °C: no funde la SAC305. Una punta de pala lo deja en 278 °C. Mejor geometría y precalentamiento que más grados.
- Malla: flux fresco, punta encima, levantar malla y punta a la vez, nunca arrastrar. Bomba: todo el agujero fundido; añadir estaño y calentar por la otra cara ayuda.
- Aire caliente: el control es el tiempo; la J-STD-020 limita lo que aguanta el componente. Precalentar a 100 °C reduce al 61 % el calor que tiene que aportar el aire.
- Chips: dos terminales fundidos a la vez; SOIC y QFP con aire, aleación de bajo punto de fusión o cortando las patillas; QFN con precalentamiento, poco estaño en el pad central y comprobación eléctrica de los puentes que no se ven.
- Una pista o un pad se sustituyen por hilo: 30 mm de hilo de 0,2 mm (16 mΩ) conducen mejor que la pista de 0,25 mm (59 mΩ). En señales rápidas, el puente corto y pegado al plano.
- El residuo de flux a medio calentar absorbe humedad, conduce y favorece la migración electroquímica. En un divisor de 1 MΩ, una fuga de 5 MΩ falsea en un 9 % la lectura de la batería, y una de 1 MΩ en un tercio. Si usas flux, limpias con alcohol del 99 % arrastrando el residuo.
- Barniz: el acrílico se repara con disolvente; el epoxi, el poliuretano y la silicona, con decapantes o raspando. Se quita solo donde se trabaja, se limpia debajo y se vuelve a barnizar enmascarando los contactos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Al quitar un condensador de 0402 con dos soldadores, uno de los pads ha salido pegado al condensador. El compañero que lo hizo dice que «el pad estaba mal pegado de fábrica». ¿Qué le preguntarías antes de darle la razón?</summary>

Si los dos terminales estaban **fundidos a la vez** cuando levantó el condensador. La causa más probable de un pad arrancado no es un defecto de fábrica sino la palanca: si un extremo seguía sujeto por estaño sólido (por ejemplo, el del pad unido al plano de masa, que tarda más en fundir, como en la cuenta de la masa térmica), al levantar el componente hizo fuerza sobre ese pad, cuya resina estaba blanda por el calor. Un pad de 0402 mide algo más de medio milímetro de ancho: con la adherencia de 1,25 N/mm del Isola 370HR a 125 °C, se arranca con unos 0,7 N, el peso de unos 70 g, y a la temperatura de soldar con menos.

```python
print(round(fuerza_pelado(0.54), 2), gramos(fuerza_pelado(0.54)))  # => 0.68 69
```

Las otras preguntas: cuántas veces había calentado ese pad (los intentos repetidos degradan la unión), si arrastró la malla o la punta sobre él y si la estación estaba muy alta (que acelera el ablandamiento sin ayudar a fundir el lado del plano). Un pad «mal pegado de fábrica» existe, pero es raro, y en ese caso suelen soltarse varios a la vez en la misma zona, a veces con la placa ampollada.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que cambiar un regulador en encapsulado DPAK (TO-252) cuya pestaña está soldada a una zona de cobre grande en una placa de cuatro capas, unida por vías a los dos planos interiores. Solo tienes un soldador con punta fina y una estación de aire caliente. ¿Cómo lo planteas?</summary>

La pestaña es el caso extremo de la masa térmica: es grande, está unida a una zona de cobre amplia y, por las vías, a dos planos más. Con el modelo del capítulo, tres planos ya dan 14 K/W desde un pad de 1 mm; la pestaña tiene más superficie de contacto con el cobre (menos resistencia todavía), y la punta fina, con su contacto pequeño, no puede meter el calor necesario: el pad se quedaría por debajo de la fusión.

El plan:

1. **Precalentar** la placa desde abajo. Si no tienes placa calefactora ni precalentador, una segunda estación o la propia estación de aire caliente por la cara de abajo, a distancia, durante un par de minutos, hasta que la zona esté a unos 100–150 °C (un termopar o un termómetro de infrarrojos te lo dicen). Por la cuenta del capítulo, eso reduce entre un 40 y un 65 % el calor que hay que aportar arriba.
2. **Aire caliente por arriba** sobre la pestaña y las patillas, con la boquilla más grande que tengas y moviéndola. Las patillas pequeñas fundirán primero; la pestaña, la última. No levantes nada hasta que el regulador se mueva libremente al empujarlo con las pinzas sin hacer fuerza.
3. Protege con cinta de poliimida lo que haya alrededor y retira antes los electrolíticos cercanos si se pueden quitar.
4. Para soldar el nuevo, lo mismo al revés: limpia la zona con malla (con la placa caliente, la malla funciona mucho mejor), poca pasta o poco estaño en la zona de la pestaña, el regulador encima y aire con precalentamiento hasta que se asiente.

Si no consigues precalentar, la alternativa de emergencia para quitar el viejo (que vas a tirar) es cortar las patillas, quitarlas una a una, y luego despegar la pestaña con aire: sin patillas, el cuerpo se puede levantar en cuanto la pestaña funde, sin hacer palanca sobre los pads pequeños.
</details>

<details class="ej" markdown="1">
<summary>3. En una placa de un sensor de humedad para exterior, con barniz protector, hay que cambiar un condensador cerámico agrietado. Después de cambiarlo, el sensor da lecturas erráticas en días de lluvia que antes no daba. Las patillas del sensor están a tres milímetros del condensador. ¿Qué ha pasado probablemente y cómo lo arreglas?</summary>

Lo más probable es una combinación de dos cosas que el capítulo advierte. Para soldar, hubo que quitar el barniz alrededor del condensador (o se fundió con el calor), y si no se volvió a barnizar, la zona del sensor ha quedado sin protección frente a la humedad, justo en el aparato que la mide. Y si se usó flux sin limpiar, su residuo absorbe agua y conduce: las patillas de un sensor de humedad suelen ser de alta impedancia (los capacitivos miden pocos picofaradios; los resistivos, megaohmios), y una fuga de unos megaohmios o unos picofaradios de residuo húmedo entre ellas cambia la lectura.

Que el problema aparezca solo con lluvia y empezara tras la reparación apunta a eso, no al condensador nuevo. Para arreglarlo:

1. Quita localmente el barniz que quede alrededor (con el disolvente adecuado si es acrílico; con cuidado mecánico si no).
2. Limpia con alcohol isopropílico del 99 % y cepillo, arrastrando el residuo fuera, en toda la zona del condensador y de las patillas del sensor. Seca bien (unos minutos de aire templado, sin acercarte a la temperatura de soldar).
3. Comprueba en seco y con el aliento que la resistencia entre las patillas del sensor no cambia de forma apreciable (si tu polímetro llega a esos valores).
4. Vuelve a barnizar la zona con un barniz compatible, **enmascarando el elemento sensible del sensor**: un sensor de humedad barnizado deja de medir humedad. Su hoja de datos dice qué parte no se debe cubrir.

En el informe: la causa raíz (protección quitada y residuo de flux), la reparación y la advertencia de que en placas barnizadas toda reparación termina con limpieza y barniz.
</details>
