# Capas, vías y apilado

Una placa de una cara obliga a que ninguna pista se cruce con otra: o se dibuja un laberinto, o se ponen puentes de cable. Una de dos caras permite cruzar por debajo, y una de cuatro deja dos capas enteras para algo que una placa barata no se puede permitir: planos de cobre continuos de masa y de alimentación. Pero cada capa nueva trae sus propias preguntas. ¿A qué distancia queda cada capa de la de al lado, y de qué material está hecho lo de en medio? ¿Qué es por dentro una vía, ese agujero metalizado que une capas, y cuánta resistencia e inductancia añade a un circuito?

Este capítulo responde con números. Verás cómo se fabrica una placa multicapa (núcleos, *prepreg* y láminas de cobre), presentarás el **apilado de referencia** de cuatro capas que usará el resto del libro, distinguirás las vías pasantes, ciegas y enterradas, y calcularás la resistencia, la capacidad de corriente y la inductancia de una vía. Al final, una simulación muestra por qué un condensador de desacoplo unido con dos vías largas apenas desacopla. El camino de vuelta de la corriente, que es lo que de verdad decide el apilado, se queda para el capítulo 9.

## De qué está hecha una placa

El material de casi todas las placas es el **FR-4**: un tejido de fibra de vidrio impregnado de resina epoxi, con un retardante de llama (la «FR» del nombre). Viene en dos formas:

- El **núcleo** (*core*): una lámina de FR-4 ya curada, rígida, con cobre pegado en las dos caras. Una placa de dos caras es, básicamente, un núcleo de 1,6 mm al que se le graban las pistas y se le taladran y metalizan los agujeros.
- El **prepreg** (de *pre-impregnated*): tejido de vidrio con la resina sin curar del todo. Es el pegamento: se intercala entre núcleos y láminas de cobre, y en la prensa, con calor y presión, la resina fluye, rellena los huecos entre las pistas y endurece.

Una placa de cuatro capas típica se hace con un núcleo cuyas dos caras serán las capas interiores (se graban primero), una hoja de prepreg a cada lado y una lámina de cobre fuera de cada prepreg. Se prensa todo, se taladra, se metalizan los agujeros (y con ellos las caras exteriores, que ganan algo de cobre) y se graban las capas exteriores. Por último se aplican la **máscara de soldadura** (la laca verde, o del color que sea, que tapa el cobre salvo en las almohadillas), el acabado de las almohadillas y la serigrafía.

El FR-4 no es un material único con unas propiedades fijas. Su **permitividad relativa** `εr` (lo que multiplica la capacidad respecto al vacío) depende de la proporción de vidrio y resina de cada tipo de prepreg o núcleo, y baja algo con la frecuencia. Para lo que interesa en este capítulo bastan los valores típicos del libro; para la impedancia controlada (capítulo 13) se usan los del fabricante, a la frecuencia de trabajo.

## La placa de dos capas de referencia

El libro usa dos placas de referencia, con valores típicos que muchos fabricantes ofrecen como opción estándar. La de dos capas: **1,6 mm de FR-4 con cobre de 35 µm en las dos caras**, lo que deja unos 1,53 mm de dieléctrico entre caras, con `εr = 4,5`.

Ese 1,53 mm es la distancia entre una pista de la cara de arriba y un plano de masa en la de abajo, y es un número que importa: la capacidad entre ellas, la inductancia del lazo que forman (capítulo 9) y la impedancia de la pista (capítulo 13) dependen de él. La capacidad por unidad de superficie de un condensador plano es `ε0·εr/d`:

```python
E0 = 8.8541878128e-12   # F/m

def c_superficie_pf_cm2(er, d):
    """Capacidad entre dos planos de cobre separados d metros, en pF por cm²."""
    return E0 * er / d * 1e12 / 1e4

print(round(c_superficie_pf_cm2(4.5, 1.53e-3), 2), "pF/cm²")  # => 2.6 pF/cm²
```

## El apilado de referencia de cuatro capas

El **apilado** (*stackup*) es la lista de capas de una placa, de arriba abajo, con su función, su grueso y su material. El de cuatro capas que usa el libro es el más común para placas con microcontroladores:

| Capa | Función | Grueso |
|---|---|---|
| L1 | señal y componentes | cobre de 35 µm (acabado) |
| — | prepreg, `εr = 4,4` | 0,20 mm |
| L2 | **plano de masa** | cobre de 17,5 µm |
| — | núcleo | ≈ 1,1 mm |
| L3 | **plano de alimentación** | cobre de 17,5 µm |
| — | prepreg, `εr = 4,4` | 0,20 mm |
| L4 | señal y componentes | cobre de 35 µm (acabado) |

```python
capas_mm = [0.035, 0.20, 0.0175, 1.1, 0.0175, 0.20, 0.035]
print(round(sum(capas_mm), 3), "mm")  # => 1.605 mm
```

1,6 mm en total, sin contar la máscara. Las cifras de esta tabla son **valores de referencia del libro**, típicos y redondos: cada fabricante publica su propio apilado estándar (con sus prepregs concretos, sus gruesos y su `εr` medido) y **se diseña con el suyo**, sobre todo si hay impedancias que controlar. El editor de placas de KiCad guarda el apilado en la configuración de la placa, con el grueso y el material de cada capa, y lo usa al calcular el grueso total y al exportar los datos de fabricación.

![Dos cortes de placa, uno encima de otro, con los gruesos exagerados para que se vean. Arriba, la placa de dos capas de referencia: cobre de 35 µm arriba (capa F, de *front*), 1,53 mm de FR-4 con εr de 4,5 y cobre de 35 µm abajo (capa B, de *back*), 1,6 mm en total. Abajo, el apilado de referencia de cuatro capas: L1 de señal con cobre de 35 µm, prepreg de 0,20 mm con εr de 4,4, L2 plano de masa de 17,5 µm, núcleo de unos 1,1 mm, L3 plano de alimentación de 17,5 µm, prepreg de 0,20 mm con εr de 4,4 y L4 de señal con 35 µm. Una nota señala que las señales de L1 tienen el plano de masa a 0,20 mm y las de L4, el de alimentación a la misma distancia.](figures/08-stackups.svg "La placa de dos capas y el apilado de referencia de cuatro capas del libro (gruesos no a escala)")

### Por qué ese orden

Fíjate en tres decisiones del apilado:

1. **Cada capa de señal tiene un plano pegado**: L1 está a 0,20 mm del plano de masa, y L4 a 0,20 mm del de alimentación. Comparado con la placa de dos capas, la pista queda siete veces y media más cerca de su plano, y eso reduce el lazo que forma con su corriente de vuelta (capítulo 9), la diafonía con sus vecinas (capítulo 14) y lo que radia (capítulo 17).
2. **Los planos van dentro**: así las capas exteriores quedan libres para componentes y pistas, y los planos, que no tienen que soldarse a nada, no se interrumpen con almohadillas.
3. **Los dos planos están lejos entre sí**: 1,1 mm de núcleo. Si estuvieran pegados, formarían un condensador de alimentación de buena calidad; aquí son un condensador pobre:

```python
print(round(c_superficie_pf_cm2(4.4, 0.20e-3), 1), "pF/cm²")  # => 19.5 pF/cm²
print(round(c_superficie_pf_cm2(4.5, 1.1e-3), 1), "pF/cm²")  # => 3.6 pF/cm²
```

(Para el núcleo, el libro no fija una `εr`; la cuenta usa 4,5 como hipótesis.) Entre L2 y L3, 3,6 pF/cm²: en una placa de 5 × 5 cm, unos 90 pF. El capítulo 10 explica por qué ese condensador apenas ayuda a desacoplar a las frecuencias de un ATmega, y por qué hay apilados de alta velocidad que ponen los planos de masa y alimentación a menos de una décima de milímetro.

Este no es el único orden posible. Otro clásico pone la masa en L2 y L3 (dos planos de masa) y reparte la alimentación por pistas anchas o zonas en las capas de señal: así cada capa de señal tiene un plano de **masa** de referencia, lo que simplifica los cambios de capa de las señales rápidas (lo verás al final del capítulo). Para placas con microcontroladores y alguna señal rápida, el de referencia funciona bien y es el que usa el libro.

## Las vías

Una **vía** es un agujero metalizado que une eléctricamente dos o más capas. Se taladra la placa ya prensada, se deposita una capa muy fina de cobre químico sobre las paredes del agujero (el vidrio y la resina no conducen) y luego se engorda por electrólisis. El resultado es un **tubo de cobre** (el «barril») de unas veinte micras de pared, unido a una corona de cobre en cada capa a la que se conecta (el **anillo**, *annular ring*). En las capas que la vía atraviesa sin conectarse, el plano lleva un hueco alrededor (el **antipad**) para no tocarla.

Por su recorrido, las vías son de tres tipos:

- **Pasantes** (*through*): atraviesan toda la placa. Son las únicas que tiene una placa de dos capas, y las más baratas.
- **Ciegas** (*blind*): van de una cara exterior a una capa interior, sin atravesar.
- **Enterradas** (*buried*): unen capas interiores sin asomar a ninguna cara.

Las ciegas y enterradas necesitan taladrar y metalizar en varias fases (o taladrar con láser hasta una profundidad), y encarecen mucho la placa. Las **microvías** son vías ciegas muy pequeñas hechas con láser, típicas de los teléfonos y de los encapsulados BGA de paso fino. Para las placas de este libro, todas las vías serán pasantes: con un apilado de cuatro capas y vías pasantes se hace casi todo lo que no sea alta densidad.

![Corte de una placa de cuatro capas con cuatro vías. Una vía pasante atraviesa las cuatro capas, con su barril de cobre y su anillo en L1 y en L4, y conectada al plano de L2; en L3 el plano tiene un hueco alrededor (el antipad) y no la toca. Una vía ciega va de L1 a L2. Una vía enterrada une L2 y L3 sin asomar fuera. Una microvía, más pequeña y cónica, une L1 con L2. Unos rótulos señalan el taladro, el barril de cobre de unas 20 µm de pared y el antipad de L3.](figures/08-via-types.svg "Vías pasante, ciega, enterrada y microvía en una placa de cuatro capas; los planos llevan un hueco (antipad) donde la vía no debe conectarse")

Hay otra decisión sobre las vías que se toma al diseñar: si quedan cubiertas por la máscara de soldadura (**tapadas**, *tented*), lo normal para las que no se van a medir, o descubiertas, para usarlas como punto de prueba (capítulo 25). Y una vía dentro de una almohadilla (*via-in-pad*) roba estaño al soldar si no se rellena y se tapa, un proceso extra que el fabricante cobra aparte.

## La resistencia de una vía

El barril es un tubo de cobre de pared `t`, diámetro `d` y longitud `h`. Su sección es la de un anillo, casi `π·(d + t)·t` si `d` es el diámetro del agujero terminado. El grueso de pared depende del fabricante y de la clase de fabricación: los valores que se citan para las clases 2 y 3 de IPC-6012 (la norma de calidad de las placas rígidas) están en torno a 20 y 25 µm de media. Con 20 µm, una vía de 0,3 mm en una placa de 1,6 mm:

```python
import math

RHO = 1.72e-8   # Ω·m

def r_via(alto, diametro, pared=20e-6):
    return RHO * alto / (math.pi * (diametro + pared) * pared)

print(round(r_via(1.6e-3, 0.3e-3) * 1000, 2), "mΩ")  # => 1.37 mΩ
print(round(r_via(1.6e-3, 0.3e-3, 25e-6) * 1000, 2), "mΩ")  # => 1.08 mΩ
```

Algo más de un miliohmio: unos tres cuadrados de pista de 35 µm. Como resistencia, una vía casi nunca preocupa. Diez vías en paralelo dejan una décima de miliohmio y no hay que pensar más.

### Cuánta corriente lleva

La capacidad de corriente es otra cosa. La sección del barril es pequeña:

```python
seccion = math.pi * (0.3e-3 + 20e-6) * 20e-6
print(round(seccion * 1e6, 4), "mm²")  # => 0.0201 mm²
print(round(seccion / 35e-6 * 1000, 2), "mm de pista de 35 µm")  # => 0.57 mm de pista de 35 µm
area_mil2 = seccion / 25.4e-6**2
print(round(0.024 * 10**0.44 * area_mil2**0.725, 2), "A")  # => 0.8 A
```

Una vía de 0,3 mm tiene la sección de una pista de 0,57 mm de cobre de 35 µm. Un criterio prudente, que usan muchas calculadoras, es tratar el barril como una pista **interior** de IPC-2221 con esa sección (capítulo 7): unos 0,8 A con 10 °C de subida. Es conservador por la misma razón que la curva interior de IPC-2221: el barril es corto, toca el cobre de las capas a las que se une y el calor sale enseguida por ellas. Pero la conclusión práctica no cambia: **una vía por amperio**, más o menos, y las pistas de potencia cambian de capa con varias vías en paralelo, no con una. Los 2,77 A del arranque del motor de referencia, por ejemplo, piden al menos tres o cuatro vías de 0,3 mm, o vías más gordas.

## La inductancia de una vía

Una vía es también un trozo de conductor vertical, y todo conductor tiene inductancia. La fórmula clásica para una vía aislada, de Howard Johnson y Martin Graham (*High-Speed Digital Design*, 1993), con la altura `h` y el diámetro `d` en pulgadas:

`L ≈ 5,08 · h · [ln(4h/d) + 1]` nanohenrios

```python
def l_via_nh(alto, diametro):
    """Inductancia aproximada de una vía (metros en la entrada, nH en la salida)."""
    h, d = alto / 25.4e-3, diametro / 25.4e-3
    return 5.08 * h * (math.log(4 * h / d) + 1)

print(round(l_via_nh(1.6e-3, 0.3e-3), 2), "nH")  # => 1.3 nH
print(round(l_via_nh(1.6e-3, 0.6e-3), 2), "nH")  # => 1.08 nH
print(round(l_via_nh(0.2e-3, 0.3e-3), 2), "nH")  # => 0.08 nH
```

Una vía pasante de 0,3 mm en una placa de 1,6 mm tiene **del orden de un nanohenrio**; doblar el diámetro apenas la baja, porque el diámetro está dentro de un logaritmo. Lo que cuenta es la **longitud**. Una vía que solo baja de L1 al plano de masa de L2, 0,2 mm, tiene una décima de nanohenrio (la fórmula pierde precisión cuando la vía es tan corta como ancha, pero el orden de magnitud vale).

Dos matices importantes sobre esta cifra:

- Una inductancia «de una vía» solo tiene sentido como parte de un **lazo**: la corriente que baja por la vía vuelve por algún sitio, y la inductancia que importa es la del lazo completo (capítulo 9). La fórmula supone que la vuelta está lejos; si hay una vía de vuelta al lado, el lazo es más pequeño y la inductancia efectiva baja.
- Varias vías en paralelo dividen la resistencia exactamente, pero la inductancia solo si están **separadas**: dos vías pegadas comparten buena parte de su campo (su inductancia mutua es grande) y dan bastante menos que la mitad de mejora. Separarlas algo más que su diámetro ya ayuda.

## Por qué importa: el desacoplo

Un nanohenrio parece poco hasta que se multiplica por lo que cambia la corriente. Un chip digital que en cada flanco de reloj pide de golpe 100 mA más, en 1 ns, ve en cada nanohenrio de su camino de alimentación:

```python
print(round(1e-9 * 0.1 / 1e-9, 2), "V por nanohenrio")  # => 0.1 V por nanohenrio
```

Una décima de voltio por nanohenrio. (Esos 100 mA en 1 ns son una hipótesis redonda para un chip CMOS que conmuta varias salidas con carga a la vez; el capítulo 10 hace la cuenta con las del ATmega328P.) El condensador de desacoplo está para entregar esa corriente desde cerca, pero «cerca» se mide en nanohenrios: los de su propio encapsulado (la ESL: unos 0,8 nH para un cerámico 0603 de 100 nF, valor de referencia del libro) más los de su **montaje**, las pistas y vías que lo unen al chip y a los planos.

Compara tres montajes del mismo condensador de 100 nF junto a un chip que pide 100 mA en 1 ns, con la alimentación llegando desde lejos por 20 nH y 0,1 Ω de pista:

- **Dos capas**: el condensador en la cara de abajo, unido con una vía en cada almohadilla y unos milímetros de pista hasta las patillas: dos vías de 1,3 nH y unos 2 nH de pistas (una estimación: depende del lazo, capítulo 9), unos 4,6 nH de montaje.
- **Cuatro capas**: el condensador junto al chip, en la misma cara, con una vía al plano en cada almohadilla, que baja solo 0,2 mm: unos 0,4 nH contando almohadillas y pistas cortas.
- **Sin condensador**.

```spice
Desacoplo de un chip: tres montajes del mismo condensador de 100 nF
.subckt PUNTO vcc_lejos params: lm=1n
* La alimentación llega desde lejos: 20 nH y 0,1 ohmios de pista.
Lpista vcc_lejos a 20n
Rpista a chip 0.1
* Condensador con su ESL (0,8 nH), su ESR (30 mohmios) y la inductancia de montaje lm.
Lmont chip c1 {lm}
Lesl c1 c2 0.8n
Resr c2 c3 30m
C1 c3 0 100n IC=5
* El chip pide 100 mA en 1 ns durante 10 ns.
Ichip chip 0 pulse(0 0.1 10n 1n 1n 10n 1u)
.ends PUNTO
Vcc vcc 0 5
Xdos vcc PUNTO lm=4.6n
Xcuatro vcc PUNTO lm=0.4n
* Sin condensador: con 1 µH en serie, es como si no estuviera.
Xsin vcc PUNTO lm=1u
.control
tran 10p 60n 0 10p uic
meas tran min_dos min v(xdos.chip)
meas tran min_cuatro min v(xcuatro.chip)
meas tran min_sin min v(xsin.chip)
print min_dos  $ => 4,572 V
print min_cuatro  $ => 4,884 V
print min_sin  $ => 3,03 V ±2 %
.endc
.end
```

Sin condensador, la alimentación del chip cae 2 V: los 20 nH del camino largo se oponen a todo el cambio. Con el condensador en la otra cara, 0,43 V; con el montaje de cuatro capas, 0,12 V. El mismo componente rinde casi cuatro veces más según cómo se monte, y la diferencia la ponen las vías y las pistas, no el condensador. De ahí las reglas que desarrolla el capítulo 10: el condensador en la cara del chip, pegado a sus patillas, con las vías a los planos **en** las almohadillas o justo al lado, y nunca una pista larga entre la almohadilla y la vía.

## Cuando una señal cambia de capa

Queda un efecto de las vías que no se ve en el esquema y que el apilado decide. Una señal que va por L1 tiene su corriente de vuelta en la cara de arriba del plano de L2, justo debajo de la pista (capítulo 9). Si la señal baja por una vía a L4, su vuelta pasa a ir por el plano que tiene encima L4, que en el apilado de referencia es **L3, el de alimentación**. La corriente de vuelta tiene que saltar de L2 a L3 cerca de la vía, y entre esos dos planos no hay cobre: hay 1,1 mm de núcleo.

Encuentra un camino de todos modos (la corriente siempre vuelve), pero por donde puede: a través de la pequeña capacidad entre planos, o por el condensador de desacoplo más cercano, que une masa y alimentación. Si ese condensador está lejos, el lazo de la señal se agranda alrededor de la vía, con más inductancia y más radiación. Las soluciones:

- Poner un condensador de desacoplo (de alimentación a masa) **junto a la vía** donde una señal rápida cambia de referencia.
- Si las dos referencias son masa (el apilado con dos planos de masa), una **vía de masa** al lado de la vía de señal une los dos planos y da a la vuelta un camino directo.
- Pasar las señales rápidas de capa lo menos posible, y hacerlo cerca de condensadores o de vías de masa.

![Corte del apilado de referencia de cuatro capas por una vía de señal. Una pista de señal llega por L1 desde la izquierda, baja por la vía y sigue por L4 hacia la derecha. Su corriente de vuelta, dibujada con flechas, va de derecha a izquierda por la cara de abajo de L3, bajo la pista de L4, llega junto a la vía y tiene que pasar a la cara de arriba de L2 para seguir bajo la pista de L1. Lo hace a través de un condensador de desacoplo de 100 nF montado en L1 junto a la vía, con una vía a L3 y otra a L2. La vía de señal atraviesa los dos planos por sus antipads, sin tocarlos. Una nota alternativa dice que, si las dos capas de referencia fueran masa, bastaría una vía de masa al lado.](figures/08-via-return.svg "Al cambiar de capa, la vuelta cambia de plano: necesita un condensador o una vía de masa junto a la vía de señal")

## Lo que cuesta cada capa

Pasar de dos a cuatro capas encarece la placa (con fabricantes de prototipos baratos, la diferencia es cada vez menor, pero existe) y a cambio da:

- Planos continuos de masa y alimentación sin esfuerzo: en dos capas, mantener la cara de abajo como un plano de masa sin cortes exige enrutar casi todo por arriba (capítulo 9).
- Pistas a 0,2 mm de su plano: lazos pequeños, impedancias razonables con anchos razonables (capítulo 13) y menos diafonía.
- Más sitio para enrutar.

Para un circuito con un microcontrolador a 16 MHz y nada más rápido, una placa de dos caras bien hecha, con la cara de abajo casi entera de masa, suele funcionar y pasar los ensayos de emisiones. Con USB, buses rápidos, convertidores conmutados compactos o una placa que tiene que pasar un ensayo de EMC a la primera, las cuatro capas se pagan solas. Y aprender a hacer bien la masa en dos capas, sin la red de seguridad de un plano interior, es la mejor escuela para aprovechar después las cuatro.

## En la mesa

Necesitas una placa de dos capas ya fabricada con alguna vía de 0,3 mm o más accesible por las dos caras (la del proyecto del capítulo 6, o cualquier placa vieja de un aparato desmontado), la fuente de laboratorio con límite de corriente, el multímetro con la escala de 200 mV, dos puntas finas para la corriente y otras dos para la medida.

1. Elige una vía con pista en las dos caras. Rasca con cuidado un poco de máscara en la pista de cada cara, a 1–2 mm de la vía, si hace falta.
2. **Cuatro hilos**: inyecta 1 A con la fuente (límite en 1 A, tensión en 0,5 V) entre una pista de arriba y otra de abajo, a unos milímetros de la vía; mide la caída con el multímetro con las otras dos puntas, lo más cerca posible del anillo en cada cara.
3. Mira la placa a contraluz contra una lámpara potente. En una de dos caras se ve el dibujo de las pistas; en una de cuatro capas, los planos interiores tapan casi toda la luz salvo alrededor de las vías (los *antipads*).

Lo esperado: una vía de 0,3 mm con 20 µm de pared en 1,6 mm de placa tiene 1,37 mΩ, así que a 1 A la caída será de algo más de un milivoltio, más lo que añadan los milímetros de pista entre las puntas y el anillo:

| Medida | Lo esperado | Margen razonable |
|---|---|---|
| Caída en la vía de 0,3 mm a 1 A (cuatro hilos) | 1,4 mV | de 1 a 2 mV (pared de 18 a 25 µm, pista entre las puntas) |
| Caída en una vía de 0,6 mm a 1 A | unos 0,7 mV | la mitad de la anterior, más o menos |

```python
print(round(r_via(1.6e-3, 0.6e-3) * 1000, 2), "mΩ")  # => 0.71 mΩ
```

Con la escala de 200 mV y su décima de milivoltio de resolución, la medida es justa, pero se ve. Si te da diez veces más, la punta de medida está pisando la de corriente o hay mucha pista entre ellas y la vía.

## Avería

Una placa de dos capas con un microcontrolador a 16 MHz funciona en la mesa, pero se cuelga de vez en cuando cuando el programa conmuta a la vez las ocho salidas del puerto D, cargadas con pistas largas hacia un conector. Con el osciloscopio y el muelle de masa en las patillas VCC y GND del chip ves 5 V con picos hacia abajo de casi medio voltio en cada flanco de las salidas. El condensador de 100 nF de ese VCC está en la cara de abajo, bajo el chip, unido a las patillas con una vía en cada almohadilla y unos 6 mm de pista en la cara de arriba. El esquema es correcto y el condensador mide 100 nF.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Es el caso «dos capas» de la simulación. El condensador está en el esquema, pero no está **cerca** en nanohenrios: dos vías de 1,6 mm (1,3 nH cada una) y dos tramos de pista suman unos 4–5 nH en serie con su ESL, y en cada flanco de las ocho salidas el chip pide de golpe la corriente que carga sus pistas. Con 100 mA en 1 ns, la simulación da 0,43 V de caída: lo que ves en el osciloscopio. Un pico así, en el peor momento, puede bastar para que la lógica interna se equivoque o para que el detector de caída de tensión actúe (capítulo 26 de *Electrónica digital*).

El arreglo es de montaje: el condensador en la cara del chip, pegado a las patillas VCC y GND (con un 0603 cabe entre la patilla y la vía), y la vía a la masa en la almohadilla del condensador o justo al lado, no al final de una pista. Si no hay sitio, un segundo condensador lo más cerca posible ayuda, y frenar los flancos de las salidas (resistencias en serie de unas decenas de ohmios, capítulo 13) reduce el `di/dt` que lo provoca. La lección: un condensador de desacoplo vale lo que vale su lazo.
</details>

## Resumen

- Una placa multicapa se hace con **núcleos** (FR-4 curado con cobre) y **prepreg** (el pegamento), prensados con láminas de cobre fuera. La `εr` del FR-4 depende del tipo y de la frecuencia.
- Placa de dos capas de referencia: 1,6 mm de FR-4, 35 µm de cobre, 1,53 mm entre caras, `εr = 4,5`.
- **Apilado de referencia de cuatro capas**: L1 señal / prepreg de 0,20 mm (`εr = 4,4`) / L2 masa / núcleo de ≈ 1,1 mm / L3 alimentación / prepreg de 0,20 mm / L4 señal; 35 µm fuera y 17,5 µm dentro, 1,6 mm en total. Cada fabricante publica el suyo y se diseña con el suyo.
- Las vías son pasantes, ciegas o enterradas; las microvías se hacen con láser. Las placas del libro usan vías pasantes.
- Una vía de 0,3 mm con 20 µm de pared en 1,6 mm de placa tiene 1,4 mΩ y la sección de una pista de 0,57 mm; como pista interior de IPC-2221, unos 0,8 A con 10 °C. Las corrientes grandes cambian de capa por varias vías.
- Una vía pasante tiene del orden de 1 nH (fórmula de Johnson y Graham); cuenta la longitud, no el diámetro. Una décima de voltio por nanohenrio con 100 mA en 1 ns.
- El montaje decide el desacoplo: el mismo condensador deja caer 0,43 V con vías y pistas largas y 0,12 V con un montaje corto en cuatro capas.
- Una señal que cambia de capa cambia de plano de referencia; su vuelta necesita un condensador o una vía de masa al lado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué, en el apilado de referencia, las pistas de L4 tienen como referencia el plano de alimentación y no el de masa? ¿Es eso un problema?</summary>

Porque la referencia de una pista es el plano **más cercano**, sea cual sea su tensión: para una corriente que cambia, un plano de alimentación desacoplado es tan buena vuelta como uno de masa, porque la corriente de vuelta solo necesita cobre continuo debajo de la pista. L4 está a 0,20 mm de L3 y a 1,3 mm de L2, así que su vuelta va por L3.

No es un problema mientras L3 esté bien unido a masa en alta frecuencia, que es lo que hacen los condensadores de desacoplo, y mientras la señal no cambie de capa lejos de ellos (la vuelta tendría que saltar de L3 a L2 y no tendría por dónde). Por eso las señales más delicadas suelen ir por L1, sobre el plano de masa, y por eso existe el apilado alternativo con dos planos de masa.
</details>

<details class="ej" markdown="1">
<summary>2. La pista de 2 A de un ventilador baja de L1 a L4 en una placa de 1,6 mm. ¿Cuántas vías de 0,3 mm pondrías, y qué caída y qué inductancia tendría el conjunto?</summary>

Con el criterio de pista interior de IPC-2221, cada vía de 0,3 mm lleva unos 0,8 A con 10 °C de subida, así que hacen falta al menos tres; cuatro dejan margen:

```python
n = 4
print(round(r_via(1.6e-3, 0.3e-3) / n * 1000, 2), "mΩ")  # => 0.34 mΩ
print(round(2.0 * r_via(1.6e-3, 0.3e-3) / n * 1000, 2), "mV")  # => 0.68 mV
print(round(l_via_nh(1.6e-3, 0.3e-3) / n, 2), "nH como mucho")  # => 0.32 nH como mucho
```

0,34 mΩ y menos de un milivoltio de caída: despreciable. La inductancia sería 0,32 nH si las cuatro vías estuvieran lo bastante separadas para no acoplarse; juntas, algo más. Para un ventilador alimentado en continua la inductancia da igual; si fuera la pista de un convertidor conmutado, interesaría ponerlas en fila a lo ancho de la pista y con algo de separación.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el diseño de una placa de cuatro capas que alguien encargó con el apilado «por defecto» del fabricante sin mirarlo, y la impedancia de las pistas de USB, calculada para 0,20 mm de prepreg, sale distinta de lo esperado. El fabricante usa 0,11 mm de prepreg entre L1 y L2. ¿Qué ha cambiado y por qué?</summary>

La pista está ahora casi el doble de cerca de su plano. La capacidad por unidad de longitud entre la pista y el plano sube y la inductancia del lazo baja, y la impedancia, que es `√(L/C)` por unidad de longitud (capítulo 13), baja bastante. Con la capacidad por superficie se ve la escala del cambio:

```python
print(round(c_superficie_pf_cm2(4.4, 0.11e-3) / c_superficie_pf_cm2(4.4, 0.20e-3), 2))  # => 1.82
```

Un 82 % más de capacidad por superficie bajo la pista (la de una pista real cambia algo menos, por los campos de los bordes). El ancho calculado para 0,20 mm da una impedancia demasiado baja en el apilado de 0,11 mm; para recuperar la impedancia, la pista tiene que ser más estrecha. Por eso el apilado se pide al fabricante **antes** de calcular anchos, y se calcula con su `εr` y sus gruesos, no con los del libro ni con los de otro fabricante.
</details>
