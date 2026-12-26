# Diseñar para probar y reparar

En el capítulo 24 pusiste en marcha la placa del ATmega328P etapa por etapa, y en cada una hacía falta medir algo: la resistencia entre VCC y masa, la corriente de la fuente, la tensión de RESET, el reloj en PB0. Todas esas medidas se hicieron donde se pudo: en las patillas del conector ISP, en un extremo de un condensador, con la punta del multímetro apoyada en una patilla de 0,8 mm de paso y la esperanza de no resbalar hacia la de al lado. Funciona, pero es la placa la que decide qué se puede medir, y lo decidió el día que alguien la dibujó sin pensar en ello.

Este capítulo trata de pensar en ello. **Diseñar para probar** (*design for test*, DFT) es dejar en la placa, a propósito, los sitios donde medir, los tramos que se pueden abrir y las señales que se pueden inyectar; **diseñar para reparar** es que un componente se pueda cambiar sin destrozar lo que tiene alrededor. Verás dónde poner puntos de prueba y por qué cada uno quiere una masa al lado (con una simulación de lo que le hace a un flanco la pinza de masa de la sonda), qué opciones hay para dejar un tramo que se pueda abrir (resistencias de 0 Ω, puentes de soldadura, tiras de pines) y cuánto le cuesta a la medida meter un amperímetro, cómo la placa de la báscula del capítulo 26 se prueba a sí misma con una resistencia de 1 MΩ, y qué documentación tiene que acompañar a la placa para que la pueda reparar alguien que no sea quien la diseñó.

## Qué tiene que poder contestar una placa

Una placa que no funciona plantea siempre la misma pregunta: **¿dónde está el fallo?** Contestarla es ir partiendo el circuito en trozos y preguntar a cada uno si hace lo que debe. Para eso hacen falta dos cosas, que en la jerga de la prueba se llaman así:

- **Observabilidad**: poder ver lo que pasa en un nudo. Una tensión, una corriente, una forma de onda. Un nudo que solo existe entre dos patillas de un SOIC, sin pista accesible, es casi invisible.
- **Controlabilidad**: poder forzar lo que pasa en un nudo. Inyectar una señal conocida, desconectar una etapa, alimentar una parte sin la otra. Una cadena de cinco etapas sin forma de cortar ninguna solo se puede probar entera: o funciona, o no se sabe por qué.

En la fabricación en serie esto se lleva al extremo: la prueba en circuito (*in-circuit test*, ICT) apoya una cama de agujas, una por nudo, sobre almohadillas de prueba en la cara de abajo; la prueba con sondas móviles (*flying probe*) toca los nudos de uno en uno sin utillaje. Las dos necesitan almohadillas planas y accesibles en cada red, y el fabricante te dirá el diámetro y la separación mínimos de las suyas. La prueba eléctrica de la placa desnuda, la que compara el cobre fabricado con la lista de redes (el IPC-D-356 del capítulo 21), es de la misma familia.

Para una placa de taller la escala es otra, pero la pregunta es la misma: cuando la báscula marque 12 g de más, **¿puedo saber si el error está en la célula, en la primera etapa, en la segunda o en el ADC sin desoldar nada?** Si la respuesta es sí, la placa está bien diseñada para probarla. La placa del capítulo 26 se diseñó con esa pregunta delante, y este capítulo usa sus decisiones como ejemplo.

## Puntos de prueba: dónde y cuáles

Un **punto de prueba** es una almohadilla (o un aro, o un pin) unida a un nudo y pensada para apoyar en ella una punta. En KiCad son huellas de la biblioteca `TestPoint`; la placa de la báscula usa dos tipos:

- `TestPoint_Pad_D1.5mm`: una almohadilla redonda de montaje superficial de 1,5 mm, sin agujero, en la que se apoya la punta del multímetro o del osciloscopio. Es barata (no lleva componente, solo cobre y máscara abierta) y no ocupa nada en la cara de abajo.
- `TestPoint_Loop_D2.50mm_Drill1.0mm`: un aro con agujero en el que se engancha una pinza de cocodrilo o el gancho de la sonda. Es lo que quieres para la masa, porque la pinza se queda puesta mientras mueves la punta por el resto.

**Qué nudos** merecen un punto de prueba no es una lista fija, pero hay un criterio: cada sitio donde **cambia la naturaleza de la señal**. En la báscula son ocho (TP1 a TP8): la alimentación AVCC; las dos salidas de la célula, OUTP y OUTN, antes de entrar al amplificador; las dos salidas de la primera etapa, O1 y O2; la referencia REF; la salida de la segunda etapa, O3; y la entrada del ADC, ya filtrada. Con esos ocho nudos puedes recorrer la cadena de principio a fin y decir en qué etapa se pierde la señal, que es justo lo que pide la avería de este capítulo. Y el aro de masa (TP9) junto al conector de la célula.

En la placa del capítulo 16 no hay puntos de prueba: todo lo que mediste en el capítulo 24 se midió en el conector ISP, en las tiras de pines o en las patillas del chip. Para una placa de un microcontrolador con todo a la vista en conectores es aceptable; para una cadena analógica con nudos intermedios que no salen a ningún sitio, no.

Tres detalles de colocación:

- **El nombre en la serigrafía**, junto a cada punto. Un punto de prueba sin rótulo obliga a abrir el esquema para saber qué mides; con el rótulo, la placa se explica sola.
- **En nudos de baja impedancia cuando se pueda.** La punta del multímetro no es invisible: su resistencia de entrada carga el nudo. La red que fija REF en la báscula es un divisor de 91 kΩ y 10 kΩ seguido de un seguidor de tensión; si pones el punto en el divisor en vez de a la salida del seguidor, el propio multímetro mueve la tensión.
- **Con una masa cerca**, por lo que viene en la sección siguiente.

Cuánto mueve el multímetro el divisor, suponiendo los 10 MΩ de entrada de la mayoría de multímetros digitales (mira la cifra del tuyo en su manual):

```python
def paralelo(*rs):
    return 1 / sum(1 / r for r in rs)

avcc, r_alta, r_baja = 5.0, 91e3, 10e3
v_div = avcc * r_baja / (r_alta + r_baja)
r_th = paralelo(r_alta, r_baja)             # resistencia de Thévenin del divisor
r_mult = 10e6                               # hipótesis: entrada del multímetro
v_medida = v_div * r_mult / (r_mult + r_th)
print(round(v_div, 5), "V sin multímetro")  # => 0.49505 V sin multímetro
print(round(r_th / 1e3, 2), "kΩ de Thévenin")  # => 9.01 kΩ de Thévenin
print(round((v_div - v_medida) * 1e3, 2), "mV de error")  # => 0.45 mV de error
```

Casi medio milivoltio, que en la báscula son unos 0,1 g (la sensibilidad de 0,232 g/mV del capítulo 20, la de mover REF). No es grave, pero es un error que pone el instrumento y no la placa. En la salida del seguidor, con una impedancia de salida de miliohmios, el mismo multímetro no mueve nada. Por eso el punto de prueba de REF está a la salida del seguidor.

## La masa de la sonda

Con el multímetro, la masa da igual: mides tensión continua y el cable negro puede ir a cualquier punto de masa de la placa. Con el osciloscopio no. La sonda tiene una punta y una **pinza de masa** en el extremo de un cable de unos 15 cm, y ese cable, junto con la punta, forma un lazo: una inductancia en serie con la capacidad de entrada de la sonda. Con el orden de 1 nH por milímetro de lazo del capítulo 9, son unos 150 nH; el muelle de masa que traen muchas sondas (un alambre corto que se apoya en una masa a un centímetro de la punta) se queda en unos 10 nH.

Esa inductancia y la capacidad de la punta forman un circuito resonante que **suena** cada vez que llega un flanco rápido. La simulación lo pone en números con hipótesis prudentes: una salida digital con 25 Ω de resistencia y un flanco de 2 ns de 0 a 5 V, 5 pF en el nudo y 10 pF en la punta de la sonda (la cifra de tu sonda está en su manual; las de 10:1 suelen andar por ahí):

```spice
Sonda de osciloscopio: pinza de masa larga frente a muelle corto
.subckt FLANCO nudo
Vs s 0 pwl(0 0 1n 0 3n 5)
Rs s nudo 25
Cn nudo 0 5p
.ends FLANCO
* Sin sonda, con pinza de masa de 15 cm (unos 150 nH) y con muelle de 1 cm (unos 10 nH).
X0 n0 FLANCO
X1 n1 FLANCO
Lpl n1 pl 150n
Cpl pl 0 10p
X2 n2 FLANCO
Lmu n2 mu 10n
Cmu mu 0 10p
.control
tran 10p 60n
meas tran pico_sin max v(n0)
meas tran pico_larga max v(pl)
meas tran pico_corta max v(mu)
meas tran t10 when v(pl)=5 rise=1
meas tran t20 when v(pl)=5 rise=2
let f_larga = 1/(t20 - t10)
print pico_sin  $ => 5,00 V
print pico_larga  $ => 8,21 V
print pico_corta  $ => 5,21 V
print f_larga  $ => 130,7 MHz
.endc
.end
```

La señal real sube de 0 a 5 V y se queda ahí. Con la pinza larga, la sonda enseña un pico de 8,2 V y una oscilación de 131 MHz que tarda decenas de nanosegundos en apagarse; con el muelle, un pico de 5,2 V y nada más. **La oscilación no está en tu placa: la fabrica la sonda.** Y si no lo sabes, perderás una tarde buscando un problema de integridad de señal que no existe (o, peor, poniendo resistencias en serie para arreglarlo).

![Gráfica de la tensión en la punta de la sonda frente al tiempo, de 0 a 40 ns. La señal real, sin sonda, en gris discontinuo, sube de 0 a 5 V entre 1 y 3 ns y se queda en 5 V. Con el muelle de masa de 1 cm (10 nH), en azul, sube casi igual, con un pico de 5,2 V hacia los 4 ns, y se asienta enseguida. Con la pinza de masa de 15 cm (150 nH), en amarillo, sube más tarde, llega a un pico de 8,2 V a los 6 ns, baja hasta 2,7 V y sigue oscilando a 131 MHz alrededor de 5 V, con picos cada vez menores: 6,7, 5,9, 5,5 V, todavía visibles a los 40 ns.](figures/25-probe-ground.svg "El mismo flanco de 2 ns visto con la pinza de masa de 15 cm y con el muelle de 1 cm")

Por qué una suena y la otra no se ve con dos números de la teoría de circuitos resonantes (capítulo 16 de *Circuitos*): la frecuencia de resonancia del lazo y su impedancia característica, que hay que comparar con la resistencia que lo amortigua, aquí los 25 Ω de la salida:

```python
import math

def resonancia(l, c):
    return 1 / (2 * math.pi * math.sqrt(l * c))

c_punta, l_pinza, l_muelle = 10e-12, 150e-9, 10e-9
print(round(resonancia(l_pinza, c_punta) / 1e6), "MHz con la pinza")  # => 130 MHz con la pinza
print(round(math.sqrt(l_pinza / c_punta)), "Ω con la pinza")  # => 122 Ω con la pinza
print(round(resonancia(l_muelle, c_punta) / 1e6), "MHz con el muelle")  # => 503 MHz con el muelle
print(round(math.sqrt(l_muelle / c_punta)), "Ω con el muelle")  # => 32 Ω con el muelle
print(round(0.35 / 2e-9 / 1e6), "MHz de ancho de banda del flanco")  # => 175 MHz de ancho de banda del flanco
```

Con la pinza, el lazo resuena a 130 MHz (la simulación da 131, medido entre dos cruces) y su impedancia característica, 122 Ω, es cinco veces la resistencia que lo amortigua: oscila mucho. Un flanco de 2 ns tiene contenido hasta unos 175 MHz (la regla de 0,35 dividido por el tiempo de subida), así que lo excita de lleno. Con el muelle, la resonancia sube a 500 MHz, por encima de lo que contiene el flanco, y su impedancia característica, 32 Ω, es del orden de los 25 Ω de la salida: amortiguamiento casi crítico.

La consecuencia para el diseño es concreta: **junto a cada punto de prueba de una señal rápida, una almohadilla o un aro de masa a un paso**, para que se pueda usar el muelle. En una señal lenta da igual: la salida de la báscula cambia a unos pocos hercios y la pinza larga no le hace nada, por eso la placa del capítulo 26 tiene un solo aro de masa. En la del capítulo 16, el reloj de 16 MHz que sacaste por PB0 con CKOUT en el capítulo 24 tiene flancos de nanosegundos: ahí sí. Y un detalle de medida que conviene recordar: tu osciloscopio solo enseña la oscilación de 131 MHz si su ancho de banda llega; con uno de 100 MHz verás algo menos, pero no la ausencia del problema.

## Conectores para programar y depurar

El conector de programación es un punto de prueba especial: por él entra el firmware, y en el capítulo 24 también la alimentación de las primeras etapas. Lo que hace que sea útil:

- **La distribución estándar.** El ISP de 2×3 de Microchip (1 MISO, 2 VCC, 3 SCK, 4 MOSI, 5 RESET, 6 GND, capítulo 15) es el que esperan todos los programadores. Inventarse otra distribución para ahorrar una pista obliga a fabricar un cable especial, que se pierde.
- **La patilla 1 marcada** en la serigrafía, con un punto o un chaflán en el contorno, y a ser posible un conector con muesca para que no entre al revés. El programador alimenta por VCC: un cable girado pone 5 V donde la placa espera MISO.
- **Accesible con la placa montada en su caja.** Un ISP debajo de un conector grande o pegado a un borde que queda contra la pared de la caja es un ISP que no existe.
- **Lo que comparte patillas, que no estorbe.** El LED de PB5 cuelga de SCK (capítulo 15) y se dimensionó para que el programador lo pudiera mover. La depuración por debugWIRE, que usa la patilla RESET, no funciona con el condensador de 100 nF del auto-reset; por eso la placa del capítulo 16 lleva **JP1**, un puente de soldadura cerrado de fábrica que se corta con un cúter para depurar y se vuelve a cerrar con una gota de estaño. Es controlabilidad diseñada desde el principio: el día que haga falta depurar, la placa ya lo permite.

El puerto serie es el otro conector de depuración, el más barato: un `printf` que dice en qué estado está el firmware vale más que muchas medidas. En la placa del capítulo 16 sale por el USB a través del CH340C; en una placa sin USB, deja al menos una tira de tres pines con TX, RX y masa.

## Tramos que se pueden abrir

Para encender una placa por etapas (capítulo 24), para medir la corriente de una parte o para aislar una etapa que sospechas, necesitas poder **abrir** un tramo de pista y volverlo a cerrar. Hay cuatro formas habituales, cada una con su coste:

![Cuatro paneles, cada uno con una pista amarilla interrumpida y una forma de cerrarla. Uno: una resistencia de 0 Ω entre dos almohadillas; se monta con la máquina, se abre desoldándola, tiene menos de 50 mΩ cerrada y admite 1 o 2 A según el tamaño. Dos: un puente de soldadura, dos medias almohadillas separadas, abierto; se cierra con una gota de estaño o viene cerrado con una pista fina que se corta, pensado para cambiarlo una vez. Tres: una tira de dos pines con un puente extraíble, como JP1 de la báscula; se abre y se cierra con los dedos, cerrado inyecta una señal de prueba y abierto deja meter un amperímetro. Cuatro: los dos pines con un amperímetro entre ellos; el amperímetro tiene su propia caída de tensión, la placa funciona con menos tensión mientras mides y hay que cerrar el tramo antes de calibrar.](figures/25-jumper-options.svg "Cuatro formas de dejar un tramo que se puede abrir, y la que cuesta medir con un amperímetro")

**La resistencia de 0 Ω** es un trozo de cobre con forma de resistencia. Se coloca con la máquina, como las demás, y se abre desoldándola. Según la especificación de la serie RC_L de Yageo, sus resistencias de 0 Ω tienen menos de 50 mΩ y admiten 1 A en 0603 y 2 A en 0805. Fíjate en la palabra: **menos** de 50 mΩ, no 50 mΩ. Es una cota, no un valor; no sirve como resistencia de medida de corriente, porque no sabes cuánto vale. Cuánto pesa en una placa como la báscula y en una de potencia:

```python
r_max = 0.050                       # Ω, cota de la hoja de Yageo
i_bascula, i_motor = 5.95e-3, 1.0
print(round(i_bascula * r_max * 1e3, 2), "mV con la báscula")  # => 0.3 mV con la báscula
print(round(i_motor * r_max * 1e3), "mV con 1 A")  # => 50 mV con 1 A
print(round(i_motor**2 * r_max * 1e3), "mW con 1 A")  # => 50 mW con 1 A
```

Con la corriente de la báscula (los 5,95 mA de la simulación del capítulo 26), nada. Con un amperio, 50 mV en el peor caso, que en un raíl de 3,3 V ya es un 1,5 %: hay que contarlo.

**El puente de soldadura** son dos medias almohadillas muy juntas, sin componente. Las hay abiertas (se cierran con una gota de estaño) y cerradas (con una pista finísima entre las dos mitades, que se corta). No cuesta nada en la lista de materiales y no ocupa casi sitio, pero está pensado para cambiarlo **una vez**: la almohadilla aguanta pocas soldaduras y desoldaduras antes de levantarse. Es la opción para configuraciones que se fijan en el taller, como el JP1 de debugWIRE.

**La tira de dos pines con un puente extraíble** (*jumper*) se abre y se cierra con los dedos todas las veces que quieras. Ocupa más y es un componente de agujero pasante, pero es la única de las tres que se puede usar en la mesa sin soldador. Es la que lleva la báscula como JP1, y no para abrir un tramo, sino para inyectar una señal, como verás más abajo.

**El amperímetro** se mete en un tramo abierto: con los dos pines al aire, sus puntas en cada uno y la corriente pasando por él. Lo que mucha gente olvida es que el amperímetro **no es un cable**: mide la tensión en una resistencia interna, y esa tensión se la quita a la placa mientras mides. La cifra de tu multímetro viene en su manual, muchas veces como caída de tensión por miliamperio en cada escala. Con una hipótesis de 10 Ω en la escala de miliamperios, intercalado en la alimentación de la báscula:

```python
avcc, i_bascula, r_amp = 5.0, 5.95e-3, 10.0   # r_amp: hipótesis, mira la de tu multímetro
caida = i_bascula * r_amp
print(round(caida * 1e3, 1), "mV de caída en el amperímetro")  # => 59.5 mV de caída en el amperímetro
sens = (avcc - caida) / avcc     # la célula ve menos excitación; el ADC, la misma referencia
print(round((1 / sens - 1) * 100, 2), "% de error de ganancia al quitarlo")  # => 1.2 % de error de ganancia al quitarlo
print(round(1000 / sens, 1), "g leería 1 kg")  # => 1012.0 g leería 1 kg
```

La báscula es **ratiométrica** (capítulo 26 de *Electrónica analógica*): la célula se excita con la misma tensión que usa de referencia el ADC, y las variaciones de la alimentación se cancelan. Pero el amperímetro rompe esa igualdad: la célula ve 59,5 mV menos y el ADC del ATmega sigue con su referencia de 5 V. Mientras el amperímetro esté puesto, la ganancia baja un 1,2 %. Si calibras así y luego lo quitas, cada kilo pesa 12 g de más. **Mide la corriente, cierra el tramo y después calibra.** (La cuenta supone que la corriente no cambia con los 60 mV de menos, que es una aproximación razonable para una carga casi resistiva.)

## La placa que se prueba a sí misma

La controlabilidad más útil es la que te deja meter una señal **conocida** en la entrada de la cadena y comprobar que sale lo que tiene que salir. En la báscula, la señal de entrada es un peso. Puedes poner pesas de calibración, pero no siempre las tienes a mano, y lo que quieres saber en una reparación no es si la báscula está calibrada, sino si el amplificador amplifica.

La placa del capítulo 26 lo resuelve con la técnica clásica de las células de carga, la **calibración por derivación** (*shunt calibration*): una resistencia grande y precisa, R14 = 1 MΩ, que JP1 conecta entre la salida OUTN de la célula y masa. Al cerrar JP1, R14 queda en paralelo con el brazo de abajo de ese lado del puente, su resistencia baja una milésima y el puente se desequilibra como si hubiera peso encima. Cuánto:

```python
avcc, r_brazo, r_cal = 5.0, 1000.0, 1e6
r_baja = r_brazo * r_cal / (r_brazo + r_cal)        # brazo con R14 en paralelo
dv = avcc * (0.5 - r_baja / (r_brazo + r_baja))     # cuánto baja OUTN
sens_celula = 1e-3 * avcc / 1000                    # 1 mV/V a fondo de escala, 1000 g
g1, g2 = 1 + 2 * 47e3 / 1e3, 82e3 / 10e3            # las dos etapas de la báscula
print(round(dv * 1e3, 4), "mV en la célula")  # => 1.2494 mV en la célula
print(round(dv / sens_celula, 1), "g equivalentes")  # => 249.9 g equivalentes
print(round(dv * g1, 4), "V entre O1 y O2")  # => 0.1187 V entre O1 y O2
print(round(dv * g1 * g2, 3), "V de salto en el ADC")  # => 0.973 V de salto en el ADC
```

Cerrar JP1 equivale a poner unos 250 g en la báscula (la simulación del circuito completo en el capítulo 26 da 250,45 g, porque la red de ajuste del cero también carga OUTN). Lo que hace de esto una herramienta de prueba es que el salto se puede seguir **etapa por etapa** con los puntos de prueba: 1,25 mV entre OUTP y OUTN, 0,119 V entre O1 y O2, 0,973 V en O3 y en la entrada del ADC. Si un número no sale, el fallo está entre ese punto de prueba y el anterior.

Dos límites que conviene tener claros. El primero: el salto depende de R14 (1 %, unos ±2,5 g) y de la resistencia real de los brazos de la célula, que no conoces con esa precisión; la derivación **comprueba** la cadena, no sustituye a la calibración con una pesa conocida. El segundo: con JP1 cerrado la báscula mide mal a propósito, así que el firmware no debería dejarlo pasar desapercibido. Un salto brusco de 250 g sin nadie cerca es fácil de detectar, y el propio firmware puede usarlo como autocomprobación al arrancar si le pides al usuario que cierre el puente.

## Serigrafía que sirve para algo

La serigrafía es la documentación que va siempre con la placa. Lo que la hace útil al probar y reparar:

- **Los nombres de las redes en los puntos de prueba** (AVCC, OUTP, O1, REF…), no solo «TP3».
- **La distribución de los conectores** junto a cada uno: «1 AVCC, 2 GND, 3 ADC, 4 GND». Es la información que se busca con la placa en la mano y el cable en la otra.
- **La polaridad** de lo que la tenga (condensadores electrolíticos, diodos, LED) y la **patilla 1** de cada integrado y conector, visible también con el componente puesto.
- **El nombre de la placa y su versión.** La báscula pone «Báscula: etapa analógica, v1». Cuando haya una v2 con un valor cambiado, sabrás cuál tienes en la mano sin compararlas pista a pista. Si cabe, también la fecha o un número de serie que puedas escribir a rotulador.

Las **referencias** (R5, C13…) son el caso difícil. En una placa densa no caben al lado de cada componente sin pisar almohadillas o quedar debajo de otra pieza. La báscula las lleva en la capa **F.Fab**, que no se fabrica, y deja la serigrafía para los nombres de las redes y los conectores. Las referencias aparecen en el **plano de montaje**, que se saca de F.Fab (en la sección de documentación). Es una decisión de compromiso: con la placa en la mano no ves qué resistencia es R9, pero sí qué nudo estás midiendo, que es lo que necesitas casi siempre.

## Reparar: lo que facilita cambiar un componente

Una placa se repara cambiando componentes, y algunas decisiones de diseño lo hacen fácil o casi imposible:

- **Encapsulados con patillas a la vista.** Un SOIC o un 0805 se desueldan con el soldador y malla; un QFN, con la almohadilla térmica debajo, pide aire caliente, y un BGA, un equipo de retrabajo. La báscula usa SOIC-8 y 0805 (y 1206 para los condensadores de 220 nF, por la razón que explica el capítulo 26) también por esto.
- **Sitio alrededor.** Para desoldar un componente necesitas meter la punta del soldador o las pinzas sin tocar los de al lado. Un condensador encajonado entre un conector alto y un integrado no se cambia sin quitar uno de los dos.
- **Componentes en una sola cara.** Además de abaratar el montaje (capítulo 23), deja la otra cara libre para apoyar la placa mientras calientas.
- **Alivios térmicos** en las almohadillas unidas a planos. El capítulo 19 explicaba que una térmica es una resistencia térmica grande en el camino del calor; para disipar es un problema, pero al soldar es justo lo que quieres: el calor del soldador se queda en la soldadura en vez de repartirse por toda la masa de la placa. Una almohadilla unida al plano sin térmica, con los dos planos de la placa de dos capas, puede no llegar a fundir el estaño con un soldador de taller. KiCad pone térmicas por omisión en las zonas; quítalas solo donde haga falta conducir calor o mucha corriente, y sabiendo que esa almohadilla costará desoldarla.
- **Zócalos y conectores** para lo que se pueda estropear desde fuera. La célula de la báscula llega por una tira de pines, J2, en vez de soldada: si se rompe un cable, se cambia la célula sin soldador.

## La documentación que acompaña a la placa

Quien repare la placa dentro de un año (a lo mejor, tú) necesitará cuatro cosas además de la placa:

1. **El esquema en PDF**, con los valores y las referencias, que se abre sin KiCad.
2. **El plano de montaje**: el contorno de la placa con el dibujo y la referencia de cada componente (la capa F.Fab). Es lo que dice dónde está R9.
3. **La lista de materiales**, con referencia, valor, huella y, para lo que importe, el fabricante y el modelo. Los puntos de prueba no salen en ella: no son componentes, y la báscula los marca como excluidos de la lista para que el montador no los busque.
4. **Las medidas esperadas**: la tabla de puesta en marcha del capítulo 24, adaptada a la placa. Una placa con su tabla de tensiones y corrientes esperadas en cada punto de prueba se diagnostica en minutos; sin ella, hay que rehacer las cuentas antes de saber si una medida está bien.

Las dos primeras salen con `kicad-cli`, sin abrir la interfaz. Con la placa de la báscula y KiCad 10.0.9 (que contesta en el idioma del sistema):

```bash
kicad-cli sch export pdf -o esquema.pdf scale-board.kicad_sch
kicad-cli pcb export pdf --layers F.Fab,Edge.Cuts --mode-single -o montaje.pdf scale-board.kicad_pcb
```

```text
Trazado a 'esquema.pdf'.
Listo.
Trazado a 'montaje.pdf'.
Listo.
```

La lista de materiales sale con `kicad-cli sch export bom`, como en el capítulo 21, y la tabla de medidas esperadas la escribes tú. Guarda las cuatro junto a los ficheros de fabricación, con la misma versión que la serigrafía.

## En la mesa

Necesitas la placa de la báscula del capítulo 26 montada y unida a la del ATmega (o la etapa de la báscula del capítulo 28 de *Electrónica analógica* en protoboard, con una resistencia de 1 MΩ que puedas conectar entre S− y masa), la célula, el multímetro y un osciloscopio. Las medidas esperadas salen de los cálculos de este capítulo y de la simulación del capítulo 26.

1. **La derivación, etapa por etapa.** Con la báscula vacía y el cero ajustado, mide la tensión entre OUTP y OUTN, entre O1 y O2 y en ADC con JP1 abierto. Cierra JP1 y repite. Los saltos esperados son 1,25 mV, 0,119 V y 0,973 V; los equivalentes en gramos, unos 250 g. Las tolerancias de las resistencias de ganancia (1 %) y de R14 dan un margen del orden del 2 % en cada salto.
2. **La corriente.** Abre el cable de alimentación de la báscula y mete el amperímetro: la simulación da 5,95 mA con la célula. Con el amperímetro puesto, mira cuánto se mueve la lectura del ADC con la báscula vacía: REF sigue a la alimentación de la báscula (es un divisor de ella), así que baja 5,9 mV si el amperímetro tiene 10 Ω, unos 1,5 g. Haz la cuenta con la caída de tu amperímetro.
3. **La masa de la sonda.** En la placa del capítulo 16, con el byte bajo de fusibles en `0xB7` (CKOUT, capítulo 24), mira el reloj en PB0 con la pinza de masa larga y luego con el muelle en una masa cercana. Calcula antes la resonancia que esperas con la capacidad de tu sonda y 150 nH, y compárala con el ancho de banda de tu osciloscopio: si la resonancia queda por encima, no la verás entera.

```python
dv_ref = 0.49505 * 59.5e-3 / 5.0    # REF es una fracción fija de la alimentación de la báscula
print(round(dv_ref * 1e3, 2), "mV baja REF con el amperímetro")  # => 5.89 mV baja REF con el amperímetro
print(round(dv_ref * 1e3 / 3.885, 1), "g se mueve el cero")  # => 1.5 g se mueve el cero
```

## Avería

Una báscula recién montada se calibra con una pesa de 500 g y luego mide bien, pero al comprobarla con la derivación el salto en la entrada del ADC es de 0,49 V en lugar de 0,97 V. Con el multímetro, JP1 abierto y cerrado:

- Entre OUTP y OUTN: el salto es de 1,25 mV.
- Entre O1 y O2: el salto es de 0,060 V.
- En O3: el salto es de 0,49 V.

¿Dónde está el fallo, qué componente sospechas y por qué la calibración con la pesa lo escondió?

<details class="ej" markdown="1">
<summary>Solución</summary>

Recorre la cadena con los puntos de prueba. El salto en la célula (1,25 mV) es el esperado, así que la célula, R14 y JP1 están bien. El salto entre O1 y O2 tendría que ser 0,119 V y es la mitad: **el fallo está en la primera etapa**. La segunda etapa está bien, porque multiplica por 8,2 lo que recibe (0,060 × 8,2 = 0,49 V).

La ganancia de la primera etapa es 1 + 2·47 kΩ/RG. Si es la mitad, RG vale el doble:

```python
def primera_etapa(rg):
    return 1 + 2 * 47e3 / rg

dv = 1.2494e-3
print(round(primera_etapa(1e3)), "y", round(primera_etapa(2e3)))  # => 95 y 48
print(round(dv * primera_etapa(2e3), 4), "V entre O1 y O2 con RG = 2 kΩ")  # => 0.06 V entre O1 y O2 con RG = 2 kΩ
print(round(dv * primera_etapa(2e3) * 8.2, 3), "V en O3")  # => 0.492 V en O3
```

Con RG = 2 kΩ en vez de 1 kΩ salen exactamente las medidas. Sospecha de R4: un carrete equivocado, o una resistencia de la bolsa de al lado. Mídela con la placa sin alimentar (en el circuito, con lo que tiene en paralelo, verás algo menos, pero la diferencia entre 1 y 2 kΩ se nota).

La calibración lo escondió porque calibrar es, precisamente, ajustar la pendiente para que la pesa dé lo que tiene que dar: el firmware compensó la mitad de ganancia con el doble de pendiente. La báscula mide «bien», pero con la mitad de resolución (unos 2,5 g por paso del ADC en lugar de 1,26) y con el ruido y la deriva del cero pesando el doble en gramos. Sin la derivación y los puntos de prueba, el fallo no se habría visto nunca: es el tipo de avería que solo encuentra una placa diseñada para probarse.
</details>

## Resumen

- Diseñar para probar es dar a la placa **observabilidad** (puntos donde medir) y **controlabilidad** (tramos que se abren, señales que se inyectan). La pregunta guía: ¿puedo saber en qué etapa está el fallo sin desoldar nada?
- Un punto de prueba en cada sitio donde cambia la naturaleza de la señal, con el nombre de la red en la serigrafía y, si puede ser, en un nudo de baja impedancia: un multímetro de 10 MΩ en el divisor de REF ya mueve 0,45 mV.
- La pinza de masa de 15 cm (unos 150 nH) con los 10 pF de la punta resuena a 130 MHz: un flanco de 2 ns se ve con un pico de 8,2 V que no existe. Con el muelle de 1 cm, 5,2 V. Las señales rápidas quieren una masa a un paso del punto de prueba.
- El ISP con la distribución estándar, la patilla 1 marcada y accesible; lo que comparte patillas, dimensionado para no estorbar (el LED en SCK, el JP1 de debugWIRE).
- Para abrir tramos: resistencia de 0 Ω (menos de 50 mΩ, 1 A en 0603 y 2 A en 0805 según Yageo; una cota, no un valor), puente de soldadura (para cambiarlo una vez) o tira de pines con puente (para la mesa).
- Un amperímetro intercalado quita tensión a la placa: con 10 Ω y 5,95 mA, la báscula pierde 59,5 mV y su ganancia baja un 1,2 %. Se mide, se cierra y después se calibra.
- La calibración por derivación (1 MΩ en un brazo del puente) equivale a unos 250 g y se sigue etapa por etapa: 1,25 mV, 0,119 V, 0,973 V. Comprueba la cadena; no sustituye a la pesa.
- Serigrafía con redes, distribución de conectores, polaridades, nombre y versión; referencias en F.Fab si no caben. Componentes reparables (SOIC, 0805), con sitio alrededor, en una cara y con térmicas.
- La placa va con su esquema en PDF, su plano de montaje, su lista de materiales y su tabla de medidas esperadas, todos con la versión de la serigrafía.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero mira la salida de la báscula (la entrada del ADC) con el osciloscopio y la pinza de masa larga, y te dice que no ve ninguna oscilación, así que «la pinza larga no es tan mala». Luego mira el reloj del ATmega en PB0 y ve picos de casi 8 V en una señal de 5 V. ¿Tiene razón en lo primero? ¿Qué está viendo en lo segundo?</summary>

En lo primero tiene razón, pero por un motivo que no generaliza. El lazo de la pinza resuena a unos 130 MHz con una sonda de 10 pF, y solo se excita si la señal tiene contenido a esas frecuencias. La salida de la báscula está filtrada por R13 y C13 (10 kΩ y 1 µF):

```python
import math
fc = 1 / (2 * math.pi * 10e3 * 1e-6)
print(round(fc, 1), "Hz")  # => 15.9 Hz
```

Una señal que no tiene nada por encima de unas decenas de hercios no excita una resonancia de 130 MHz: la pinza larga es inofensiva. En el reloj, con flancos de nanosegundos (contenido hasta cientos de megahercios), la resonancia se excita de lleno y aparece lo que dice la simulación del capítulo: un pico de unos 8 V y una oscilación que se apaga en decenas de nanosegundos. **No está en la placa**: si la mide con el muelle sobre una masa cercana, desaparece casi entera. La pinza larga no es buena ni mala; es un filtro resonante que importa o no según la señal que mires.
</details>

<details class="ej" markdown="1">
<summary>2. Diseñas una placa con un motor que consume 1,5 A, y quieres poder medir esa corriente con el amperímetro y, en el día a día, tenerla cerrada con una resistencia de 0 Ω. ¿Sirve una de 0603? ¿Y una de 0805? ¿Podrías usar la propia resistencia de 0 Ω para medir la corriente, midiendo su caída?</summary>

Según la especificación RC_L de Yageo, el 0603 de 0 Ω admite 1 A y el 0805, 2 A. Con 1,5 A, **el 0603 no sirve**; el 0805 sí, con margen. En el peor caso, con la cota de 50 mΩ:

```python
i, r_max = 1.5, 0.050
print(round(i * r_max * 1e3), "mV")  # => 75 mV
print(round(i**2 * r_max * 1e3), "mW")  # => 112 mW
```

75 mV y 112 mW como mucho; lo real será menos, pero no sabes cuánto.

Y por eso mismo **no puedes usarla para medir la corriente**: los 50 mΩ son una cota máxima, no un valor. Una resistencia de 0 Ω concreta puede tener 5 mΩ o 30 mΩ, y además cambia con la soldadura y la temperatura. Si quieres medir la corriente de forma permanente, pon una resistencia de medida de verdad (por ejemplo, 10 mΩ al 1 %) con su conexión Kelvin (capítulo 7). La de 0 Ω es para abrir y cerrar, nada más. Si quieres poder medir con el amperímetro sin desoldar, cambia la de 0 Ω por una tira de dos pines con un puente que aguante la corriente.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero calibra una báscula como la del capítulo 26 con una pesa de 1 kg mientras mide su consumo, con el amperímetro intercalado en el cable de alimentación de la placa analógica (su manual dice que mete 10 Ω en esa escala). Luego quita el amperímetro, cierra el cable y la pone en servicio. ¿Qué error tendrá a 1 kg y a 200 g? ¿Y el cero?</summary>

Mientras el amperímetro está puesto, la placa analógica recibe 59,5 mV menos que el ATmega. La célula se excita con esa tensión menor y el ADC sigue midiendo con su referencia de 5 V, así que la señal es un 1,19 % más pequeña. La calibración ajusta la pendiente para que esa señal pequeña dé 1 kg. Al quitar el amperímetro, la señal vuelve a su tamaño y todo pesa un 1,2 % más:

```python
caida = 5.95e-3 * 10.0
factor = 5.0 / (5.0 - caida)
print(round(1000 * factor, 1), "g a 1 kg")  # => 1012.0 g a 1 kg
print(round(200 * factor, 1), "g a 200 g")  # => 202.4 g a 200 g
print(round((factor - 1) * 100, 2), "% de error de ganancia")  # => 1.2 % de error de ganancia
```

12 g de más a 1 kg y 2,4 g a 200 g: un error proporcional, de ganancia, que a una báscula con 1,26 g de resolución le cuesta casi diez pasos a fondo de escala.

El cero también se mueve (REF es un divisor de la alimentación de la báscula y bajó 5,9 mV, unos 1,5 g), pero la tara lo vuelve a poner a cero en cuanto el usuario pulsa el botón, así que ese error no sobrevive. El de ganancia sí, y no se ve con la báscula vacía: hay que pesar algo conocido. La lección es la del capítulo: el amperímetro rompe la medida ratiométrica mientras está puesto. Se mide la corriente, se cierra el tramo y luego se calibra.
</details>
