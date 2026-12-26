# Proyecto de mesa: placa con ATmega328P

El capítulo 15 decidió, pieza a pieza, cómo tiene que ser la placa de un ATmega328P alimentado por USB-C: dónde va el cristal y con qué condensadores, cómo se desacopla, qué se hace con AVCC, con RESET y con el par USB. Este proyecto la lleva hasta el final: un esquema en KiCad, una placa de cuatro capas colocada y rutada, el ERC y el DRC sin errores, los ficheros para el fabricante y, si decides encargarla, el montaje y las medidas que demuestran que funciona. Es la placa de *Electrónica digital y microcontroladores* convertida en un circuito impreso de 58 × 38 mm.

Antes de empezar, repasa el capítulo 15 entero, el 8 (apilados), el 9 (retornos), el 10 (desacoplo), el 14 (pares diferenciales) y los apartados de RESET del 18 y de AVCC del 20. El diseño vive en `books/pcb/designs/atmega-board/`: un programa en Python (`build.py`, con el esquema en `atmega_sheet.py`) que escribe el esquema y la placa con KiCad, y los ficheros que genera, que puedes abrir en KiCad 10. Para regenerarlo y comprobarlo, desde la raíz del repositorio, con un Python que tenga el módulo `pcbnew` de KiCad:

```bash
/usr/bin/python3.14 tools/check_designs_kicad.py books/pcb/designs/atmega-board
```

El comprobador ejecuta el programa, pasa el ERC y el DRC y exporta los Gerber y los taladros; si todo está bien, copia lo generado a la carpeta del diseño.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el valor está en que cada decisión del esquema y del rutado la tomes tú y sepas por qué. Usa el diseño del libro para comparar al final, no como plantilla desde el principio. Fabricar la placa es **opcional**: todo hasta la etapa 5 se hace en el ordenador, y las medidas esperadas están calculadas o simuladas, no medidas. Si la montas: la placa solo usa los 5 V del USB o una fuente de laboratorio con límite de corriente, nunca la red de 230 V; el soldador está a más de 300 °C (soporte, gafas, ventilación para el humo del fundente); y toca la placa con una pulsera antiestática o tocando antes una masa, porque el ATmega y el CH340C no perdonan una descarga en una patilla suelta.

## Lo que necesitas

Para la parte de diseño: KiCad 10 (el libro usa la 10.0.9) y, si quieres regenerar el diseño desde Python, el repositorio del libro. Para fabricarla, un fabricante que haga placas de cuatro capas con pistas y separaciones de 0,15 mm y vías de 0,3 mm de taladro (casi todos los que trabajan con prototipos las aceptan, pero mira sus capacidades antes de encargar).

Los componentes, con las huellas de las bibliotecas oficiales de KiCad que usa el diseño:

| Ref. | Valor | Huella (biblioteca oficial de KiCad) |
|---|---|---|
| U1 | ATmega328P-AU | `Package_QFP:TQFP-32_7x7mm_P0.8mm` |
| U2 | CH340C | `Package_SO:SOIC-16_3.9x9.9mm_P1.27mm` |
| J1 | receptáculo USB-C 2.0 de 16 contactos, HRO TYPE-C-31-M-12 | `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` |
| Y1 | cristal de 16 MHz, 12 pF de carga, ±50 ppm (Abracon ABM8 o equivalente) | `Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm` |
| C5, C6 | 15 pF C0G, 5 % | `Capacitor_SMD:C_0603_1608Metric` |
| C2, C3, C4, C7, C8, C9, C11 | 100 nF X7R, 10 % | 0603 |
| C10 | 1 µF X7R | 0603 |
| C1 | 10 µF X5R, 10 V o más | `Capacitor_SMD:C_0805_2012Metric` |
| L1 | 10 µH | `Inductor_SMD:L_0805_2012Metric` |
| R1, R2 | 5,1 kΩ, 1 % | 0603 |
| R3 | 10 kΩ, 1 % | 0603 |
| R4 | 10 Ω, 1 % | 0603 |
| R5 | 1 kΩ, 1 % | 0603 |
| D1 | 1N4148W (el 1N4148 en SOD-123) | `Diode_SMD:D_SOD-123` |
| D2 | LED rojo | `LED_SMD:LED_0603_1608Metric` |
| JP1 | puente de soldadura, cerrado de fábrica | `Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm` |
| J2 | tira de 2 × 3 pines, 2,54 mm (ISP) | `Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical` |
| J3, J4 | tiras de 1 × 11 y 1 × 10 pines, 2,54 mm | `…PinHeader_1x11…` y `…PinHeader_1x10…` |

Para montarla y medirla: soldador de punta fina, fundente, malla de desoldar, pinzas, lupa o microscopio (el TQFP tiene patillas cada 0,8 mm y el USB-C cada 0,5 mm), multímetro, osciloscopio, una fuente de laboratorio de 5 V con límite de corriente o un medidor USB, un programador ISP (el libro usa un USBasp con avrdude 8.3), un cable USB-C a USB-C y otro USB-A a USB-C.

## Las medidas esperadas

| Medida | Esperado | Margen y de dónde sale |
|---|---|---|
| +5 V en J3.1 | 5 V | lo que dé el puerto: la especificación USB 2.0 admite de 4,75 a 5,25 V en el host |
| AVCC (patilla 18) | igual que +5 V | unos milivoltios menos como mucho (estimación con hipótesis) |
| CC1 o CC2, con cable A a C | 0,42 V | de 0,40 a 0,44 V con un 5 % en la del cable y un 1 % en la de la placa (cálculo) |
| RESET en reposo | igual que +5 V | 10 kΩ a +5 V |
| RESET al abrir el puerto serie | baja a 0,05 V y vuelve en 0,69 ms; al subir DTR, salta a 5,8 V un instante | simulación; la anchura, ±10 % por C4 y R3 |
| RESET al abrir el puerto, con JP1 cortado | sin cambios | simulación |
| Reloj en PB0 (J3.8) con CKOUT | 16 MHz | ±800 Hz por la tolerancia del cristal (capítulo 15) |
| Corriente total, LED encendido | unos 25 mA | valores típicos de las hojas de datos (cálculo) |
| Corriente del LED | 3 mA | con 2 V de caída en el LED, una hipótesis |
| Velocidad real de la UART | 9615 baudios | +0,16 % sobre 9600 (cálculo) |

La tensión de CC es la del divisor entre el *pull-up* del otro extremo y los 5,1 kΩ de la placa. Un cable USB-A a USB-C lleva dentro 56 kΩ a VBUS («5 V con la corriente por defecto»); un cargador o un ordenador con USB-C puede usar en su lugar una fuente de corriente, de 80 µA para la corriente por defecto. Las dos dan casi lo mismo:

```python
def divisor(v, r_arriba, r_abajo):
    return v * r_abajo / (r_arriba + r_abajo)

print(round(divisor(5.0, 56e3, 5.1e3), 2), "V con un cable A a C")  # => 0.42 V con un cable A a C
print(round(80e-6 * 5.1e3, 2), "V con una fuente de 80 µA")  # => 0.41 V con una fuente de 80 µA
bajo = divisor(5.0, 56e3 * 1.05, 5.1e3 * 0.99)
alto = divisor(5.0, 56e3 * 0.95, 5.1e3 * 1.01)
print(round(bajo, 3), round(alto, 3))  # => 0.395 0.441
```

Solo una de las dos patillas CC tiene tensión: la que el cable une con el otro extremo, que depende del sentido en que enchufes. La otra se queda a 0 V a través de su 5,1 kΩ.

El consumo, con valores típicos: 9,2 mA del ATmega328P a 16 MHz y 5 V según su hoja de datos, unos 12 mA del CH340 según la hoja de la familia de WCH, y el LED, con una caída de 2 V que es una hipótesis (la hoja de tu LED te dará la suya).

```python
i_atmega, i_ch340 = 9.2e-3, 12e-3
i_led = (5.0 - 2.0) / 1e3
print(round(i_led * 1e3, 1), "mA en el LED")  # => 3.0 mA en el LED
print(round((i_atmega + i_ch340 + i_led) * 1e3, 1), "mA en total")  # => 24.2 mA en total
```

Una veintena de miliamperios, lejos de los 500 mA de cualquier puerto USB 2.0. Por L1 solo pasa la corriente del ADC y del puerto C, que es pequeña: con una hipótesis de 1 mA y 2 Ω de resistencia en continua (mira la de tu bobina), AVCC queda 2 mV por debajo de VCC, menos de lo que resuelve un multímetro de 3½ dígitos en la escala de 20 V.

La UART del firmware de prueba va a 9600 baudios. Con 16 MHz, el divisor que calcula `util/setbaud.h` es 103 y la velocidad real sale un 0,16 % alta, muy por debajo del 2 % que tolera una UART asíncrona; los ±50 ppm del cristal no cambian nada:

```python
ubrr = round(16e6 / (16 * 9600)) - 1
real = 16e6 / (16 * (ubrr + 1))
print(ubrr, round(real, 1), round((real / 9600 - 1) * 100, 2))  # => 103 9615.4 0.16
```

El auto-reset es la simulación del capítulo 18 con los componentes de esta placa, y una segunda copia del circuito con JP1 cortado (sin C4). La salida DTR del CH340C se modela como una fuente con 100 Ω, la misma hipótesis que en el capítulo 18, y el umbral de reset como 2,5 V:

```spice
Auto-reset de la placa: RESET con JP1 cerrado y con JP1 cortado
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
Vcc vcc 0 5
Vdtr d0 0 pulse(5 0 1m 100n 100n 2m 10m)
Rdtr d0 dtr 100
* JP1 cerrado: C4 une DTR con RESET
C4 dtr rst 100n
R3 vcc rst 10k
D1 rst vcc D1N4148
* JP1 cortado: RESET solo tiene R3 y D1
R3b vcc rstb 10k
D1b rstb vcc D1N4148
.control
tran 1u 6m 0 1u
meas tran bajo min v(rst)
meas tran alto max v(rst)
meas tran t_reset when v(rst)=2.5 rise=1
meas tran cortado min v(rstb)
let anchura = t_reset - 1m
print bajo  $ => 0,050 V ±5 %
print alto  $ => 5,80 V
print anchura  $ => 0,687 ms
print cortado  $ => 5 V
.endc
.end
```

Cuando el ordenador abre el puerto, DTR baja y arrastra RESET a unas centésimas de voltio (la caída en los 100 Ω supuestos de la salida); R3 lo devuelve por encima del umbral en 0,69 ms (`τ·ln 2`, con τ = 10 kΩ · 100 nF), tiempo de sobra para reiniciar el chip. Cuando DTR vuelve a subir, el diodo deja el salto en 5,8 V en lugar de los 9 V que el capítulo 18 calculó sin él. Con JP1 cortado, RESET ni se entera.

## Etapa 1: el esquema

El esquema se organiza por bloques, como el diagrama de la placa de referencia del capítulo 15: el conector USB, el conversor, el reset, el microcontrolador con su cristal y su AVCC, y los conectores. Los bloques no se unen con cables largos que crucen la hoja, sino con **etiquetas de red**: `USB_DP`, `RXD`, `DTR`, `RESET`… Dos etiquetas con el mismo nombre son la misma red, y KiCad les da un nombre que empieza por `/` (la hoja raíz). Así cada bloque se lee solo, y el esquema se parece a lo que hay que comprobar en la placa.

![Dos fragmentos del esquema. Arriba, el reset: la salida DTR# del CH340C (patilla 13) pasa por C4, de 100 nF, y por el puente de soldadura JP1, dibujado como una barra gruesa con la nota «se corta para debugWIRE», hasta el nudo de RESET. De ese nudo suben R3, de 10 kΩ, y el diodo D1, un 1N4148 con el cátodo hacia arriba, los dos hasta +5 V; el nudo sigue hacia la derecha hasta RESET, que es la patilla 29 de U1 y la 5 del conector ISP. Abajo, la alimentación analógica: +5 V entra por la bobina L1 de 10 µH hasta AVCC, la patilla 18 de U1; de AVCC bajan a masa C9, de 100 nF, y la rama de amortiguamiento, R4 de 10 Ω en serie con C10 de 1 µF. A la derecha, AREF, la patilla 20 de U1, con C11 de 100 nF a masa, y todas las masas se unen en la GND de la patilla 21.](figures/16-reset-avcc.svg "El reset con su puente para debugWIRE y el filtro amortiguado de AVCC")

Lo que no tendría una placa mínima son el diodo D1 (capítulo 18), la rama R4–C10 (capítulo 20) y el puente JP1, un **puente de soldadura cerrado de fábrica**: dos almohadillas unidas por una tira fina de cobre. Cerrado, el ordenador reinicia el chip al abrir el puerto serie. Para depurar con **debugWIRE**, que usa RESET como línea de datos, la hoja de datos del ATmega328P pide desconectar de RESET los condensadores y cualquier otra fuente de reset, con un *pull-up* de 10 kΩ como mínimo: se corta la tira con un cúter y el auto-reset desaparece (una gota de estaño lo recupera). R3, de 10 kΩ, se queda.

Cada símbolo sale de las bibliotecas oficiales de KiCad 10, con su nombre de biblioteca. El bloque del reset, en `atmega_sheet.py`:

```py
def reset(sch: Schematic) -> None:
    jp1 = sch.symbol("Jumper:SolderJumper_2_Bridged", "JP1", "debugWIRE", (74 * G, 100 * G),
                     footprint=JUMPER)
    sch.label("DTR_C", jp1.pin("1"))
    sch.label("RESET", jp1.pin("2"))
    d1 = sch.symbol("Diode:1N4148W", "D1", "1N4148W", (92 * G, 84 * G), footprint=SOD123)
    sch.power("power:+5V", d1.pin("K"))
    sch.label("RESET", d1.pin("A"))
    sch.text("Corta JP1 para usar debugWIRE", (64 * G, 106 * G))
```

Los demás símbolos: `MCU_Microchip_ATmega:ATmega328P-A`, `Interface_USB:CH340C`, `Connector:USB_C_Receptacle_USB2.0_16P`, `Device:Crystal_GND24` (el cristal de cuatro patillas, con la 2 y la 4 a masa, como el ABM8 según su hoja de datos), `Connector:AVR-ISP-6` y los genéricos de `Device` y `Connector_Generic`. Los componentes de dos patillas, que son la mitad de la placa, van en una lista (`TWO_PIN`) con su referencia, símbolo, valor, huella y sus dos redes.

Dos detalles que el ERC te va a pedir. Las patillas sin usar (SBU1 y SBU2 del USB-C; CTS#, DSR#, RI#, DCD#, RTS#, R232 y las dos sin conexión del CH340C) llevan una marca de **no conectado**, para que el ERC sepa que se dejaron sueltas a propósito. Y +5 V, que viene de la patilla VBUS del conector (la biblioteca la declara como entrada), lleva un `PWR_FLAG`, que le dice al ERC «esta red tiene quien la alimente»; AVCC también, porque la alimenta una bobina, que para el ERC es pasiva.

<details class="ej" markdown="1">
<summary>Pista: ¿qué valor lleva el condensador de V3 del CH340C?</summary>

Con el chip a 5 V, V3 es la salida de su regulador interno de 3,3 V y necesita un condensador a masa. Alguna hoja antigua de la familia CH340 habla de 0,01 µF; el capítulo 15 tomó 100 nF para el CH340C, y es lo que lleva la placa. Lo que importa más que el valor es que esté pegado a la patilla 4, con su masa corta.
</details>

## Etapa 2: la colocación y las capas

La primera decisión es el número de capas. El capítulo 8 lo resumió: con USB, las cuatro capas se pagan solas. En esta placa hay tres razones concretas:

- El **plano de masa continuo** del capítulo 9 a 0,2 mm de cada pista de L1. En dos capas, la cara inferior sería a la vez plano y paso para lo que se cruza (la UART, el reset hacia el ISP, media docena de patillas hacia los conectores), y cada pista que la cruza es una ranura en el plano.
- El **desacoplo** del capítulo 10: con masa en L2 y +5 V en L3, cada condensador llega a los dos raíles con una vía corta, sin pistas de alimentación. Los planos dan caminos de muy poca inductancia; capacidad apenas forman, a 1,1 mm de núcleo.
- El **USB-C** y el **TQFP-32** tienen las patillas cada 0,5 y 0,8 mm: sacar sus pistas sin cruces ni islas de plano es mucho más fácil con una capa más para lo poco que cruza.

El apilado es el de referencia del libro: L1 (F.Cu) con los componentes y casi todas las señales, L2 (In1.Cu) plano de masa, L3 (In2.Cu) plano de +5 V y L4 (B.Cu) con unas pocas pistas lentas. El fichero de la placa solo guarda el grosor total de 1,6 mm: los espesores y permitividades se ponen en *Board Setup* → *Physical Stackup*, con los del apilado que publique **tu** fabricante.

La colocación sigue el orden del capítulo 15: el conector manda (USB-C en el borde izquierdo), el CH340C pegado a él con UD+ y UD− mirando al conector, el ATmega en el centro con RXD y TXD hacia el CH340C, el cristal en la esquina de las patillas 7 y 8, el desacoplo en las patillas 3 a 6, el reset junto a la 29, AVCC y AREF en el lado derecho, y el LED y el ISP abajo a la derecha. Las patillas libres salen a dos tiras de pines en los bordes inferior y derecho, en el orden que menos cruces da: J3 lleva +5 V, PD2 a PD7, PB0 a PB2 y GND; J4, +5 V, PC5 a PC0, ADC7, ADC6 y GND. Ese orden sale de mirar en qué lado del TQFP está cada patilla.

![Las dos caras exteriores de la placa de 58 por 38 mm, vistas desde arriba. Arriba, L1, la cara de los componentes: el USB-C J1 en el borde izquierdo con R1 y R2 arriba y abajo de él y C1 en la esquina superior izquierda; a su derecha, el CH340C U2 con C3 y C2; en el centro, el ATmega328P U1, con C7 junto a su lado izquierdo, el cristal Y1 con C5 y C6 abajo a la izquierda del chip, y arriba la cadena C4, JP1, R3 y D1 del reset. A la derecha del chip, C11, C9, L1, R4 y C10 del filtro de AVCC; debajo, R5 y el LED D2, y el conector ISP J2 de 2 por 3. Por el borde derecho, la tira J4 de 10 pines, con seis pistas desde los lados superior y derecho del chip; por el borde inferior, la tira J3 de 11 pines, con seis pistas en abanico desde el lado inferior. Abajo, L4, en azul: las dos pistas de la UART, que salen de junto al CH340C, recorren la placa por arriba y bajan hasta las patillas 30 y 31 del ATmega; tres pistas desde el lado superior del chip hasta los pines 2, 3 y 4 de J3; dos desde el lado derecho hasta los pines 8 y 9 de J4; dos al ISP; la de RESET, que pasa bajo el chip hasta el pin 5 del ISP; y un tramo corto junto al USB-C. El resto son vías y taladros.](figures/16-atmega-board.svg "La placa terminada: L1 con los componentes y L4 con las pocas pistas que cruzan")

En `build.py`, la colocación es una lista (`PLACES`) con la referencia, la posición en milímetros y el giro de cada huella.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el USB-C no está pegado al borde de la placa?</summary>

Está unos 0,4 mm hacia dentro porque la huella dibuja su serigrafía hasta el frente del conector y el DRC exige una separación mínima entre serigrafía y borde. Lo que manda de verdad es la caja: mide dónde queda su agujero antes de fijar el conector.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué pierde L4 por tener debajo el plano de +5 V y no el de masa?</summary>

El retorno de una pista de L4 viaja por el plano más cercano, que es L3, a +5 V. Al cambiar de L1 a L4, la corriente de retorno tiene que saltar de L2 a L3, y lo hace a través del condensador de desacoplo más cercano, porque la capacidad entre los dos planos, a 1,1 mm, es pequeña (capítulo 10). Por eso en L4 solo van pistas lentas (la UART a 9600 baudios, las patillas que van a los conectores, RESET) y ninguna con flancos rápidos que importen, como el par USB principal o el reloj.
</details>

## Etapa 3: el rutado

Las reglas de la placa están en una línea de `build.py`:

```py
RULES = Rules(track_width=0.25, min_track_width=0.15, clearance=0.15, via_diameter=0.6,
              via_drill=0.3, copper_layers=4)
```

La separación de 0,15 mm no es un capricho: los contactos del USB-C tienen 0,3 mm de ancho cada 0,5 mm, y entre dos solo quedan 0,2 mm; con los 0,25 mm que el libro usa por defecto, el DRC daría errores dentro de la propia huella.

Las pistas son listas de puntos, donde `"U1.7"` es el centro de ese pad. El oscilador, con la masa de C5 y C6 unida aparte y bajada al plano con su propia vía, como pedía el capítulo 15:

```py
("XTAL1", F, None, ["C5.1", "Y1.3", (125.65, 119.0), "U1.7"]),
("XTAL2", F, None, ["C6.1", "Y1.1", (128.6, 122.7), (128.6, 119.8), "U1.8"]),
```

### El par USB y el conector reversible

El receptáculo USB-C tiene dos filas de contactos para que el enchufe entre en los dos sentidos: D+ en A6 y B6, D− en A7 y B7. En el borde de la placa, los doce contactos de la fila de abajo quedan, de arriba abajo, así: GND, VBUS, SBU2, CC1, **D− (B7), D+ (A6), D− (A7), D+ (B6)**, SBU1, CC2, VBUS, GND. Los dos pares están entrelazados, y unir D+ con D+ y D− con D− en la misma capa es imposible sin que una pista cruce la otra. La solución del diseño es la de casi todas las placas con USB-C 2.0: el par principal sale de A6 y A7, los dos del centro, recto hacia el CH340C; B6 se une con A6 por detrás de los contactos, en L1, con un pequeño lazo, y B7 baja a L4 por una vía, pasa por debajo del par y vuelve a subir junto al CH340C, donde se une a D−.

![Vista ampliada de la zona entre el USB-C y el ATmega, con L1 en amarillo y las pistas de L4 en azul claro por debajo. En el USB-C J1, los dos contactos centrales, A6 y A7, sacan el par D+ y D− hacia la derecha, juntas y paralelas hasta las patillas 5 y 6 del CH340C U2. Una flecha señala el lazo corto por detrás de los contactos con la nota «B6 se une a A6 por detrás de los pads». Otra flecha señala una vía junto al par con la nota «B7 baja a L4 y vuelve junto al CH340C»: desde el contacto B7 una pista de L4 pasa por debajo del par y sube con otra vía a D−. Arriba y abajo del conector, CC1 y CC2 van a R1 y R2. Más a la derecha, C4 y JP1 en la parte superior, C7 junto a las patillas de alimentación del ATmega, y abajo el cristal Y1 con C5 y C6, rodeados por un recuadro con la nota «isla del oscilador»: no hay pistas de L4 debajo de ellos.](figures/16-usb-detail.svg "El par USB: B6 se une por L1 y B7 por L4; a la derecha, la isla del oscilador")

¿Importan las diferencias de longitud y los ramales que deja esa unión? Las longitudes salen de las coordenadas de `build.py`, contando desde el centro de cada contacto:

```python
import math

def largo(puntos):
    return sum(math.dist(a, b) for a, b in zip(puntos, puntos[1:]))

d_mas = [(108.095, 118.05), (109.6, 118.05), (110.45, 118.9), (116.525, 118.905)]
d_menos = [(108.095, 118.55), (109.4, 118.55), (110.25, 119.4), (115.0, 119.4), (116.525, 120.175)]
lazo_b6 = [(108.095, 119.05), (106.9, 119.05), (106.9, 118.05), (107.37, 118.05)]
desvio_b7 = [(108.095, 117.55), (107.37, 117.55), (106.4, 117.2), (110.8, 117.2), (110.8, 119.4),
             (111.6, 120.2), (111.6, 119.4)]
cola_d_menos = [(111.6, 119.4), (115.0, 119.4), (116.525, 120.175)]
print(round(largo(d_mas), 2), round(largo(d_menos), 2))  # => 8.78 8.97
print(round(largo(desvio_b7), 1), "mm de ramal por B7")  # => 10.3 mm de ramal por B7
al_reves = (largo(desvio_b7) + largo(cola_d_menos)) - (largo(lazo_b6) + largo(d_mas))
v = 299.79 / math.sqrt(3.3)                       # mm/ns con εeff ≈ 3,3 en L1 y L4
print(round(al_reves, 2), "mm y", round(al_reves / v * 1e3), "ps con el enchufe al revés")  # => 3.95 mm y 24 ps con el enchufe al revés
```

Con el enchufe en un sentido, el par principal tiene 8,8 y 9,0 mm, y el desvío de B7 queda como un ramal de unos 10 mm. Con el enchufe al revés, la señal entra por B6 y B7 y las dos mitades del par se diferencian en 4 mm, unos 24 ps. El capítulo 15 simuló ramales de 5 mm y de 10 cm con flancos *full speed* de 4 ns: el de 10 mm queda entre los dos y no se notará, y 24 ps de desfase tampoco. Por lo mismo, el par es de 0,25 mm con 0,25 mm de separación, más fino que los 0,4/0,4 mm del capítulo 14 para 90 Ω: con 9 mm, muy por debajo de la longitud crítica de unos 11 cm (capítulo 12), la impedancia no importa. Con un conversor *high speed*, nada de esto valdría.

### La UART, el reset y lo que va por L4

TXD y RXD también se cruzan: la patilla 2 del CH340C (TXD) va a la 30 del ATmega (RXD) y la 3 a la 31, en orden invertido. Las dos bajan a L4 junto al CH340C, recorren el borde superior y suben junto a las patillas 30 y 31. Las redes se llaman como en el ATmega: `RXD` va de la patilla 2 del CH340C a la 30.

DTR va por L1 hasta C4 y JP1, y RESET es un nudo corto con R3 y D1 junto a la patilla 29, desde el que la pista hacia el ISP baja a L4 y pasa bajo el chip. También van por L4 PD2 a PD4 (salen por arriba y van a la tira de abajo), ADC6 y ADC7 (salen por dentro del filtro de AVCC) y MOSI y MISO. Al llegar a una tira de pines no hace falta vía: los pines pasantes tienen cobre en las cuatro capas.

La pista de SCK sale de la patilla 17 hacia abajo, al ISP y a R5 y el LED, sin pasar junto a AVCC (18), como pedía el capítulo 20. Y ninguna pista de L4 pasa por debajo de la isla del oscilador: las que bajan hacia J3 lo hacen por su izquierda, con los planos de L2 y L3 en medio.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué cada condensador de desacoplo tiene su propia vía a masa, en lugar de compartirla?</summary>

Por la inductancia del lazo (capítulo 10): entre la ESL del condensador y su montaje no debería pasar de unos 2 nH, y la vía es parte del montaje. Si dos condensadores comparten una, la comparten también los picos de corriente de los dos, y la vía se convierte en una impedancia común. Con una vía pegada a cada almohadilla, cada lazo condensador–patilla–plano es lo más pequeño posible.
</details>

## Etapa 4: ERC y DRC

El ERC comprueba el esquema: patillas de salida unidas entre sí, redes de alimentación sin quien las alimente, patillas sueltas sin marca de no conectado. Desde la línea de órdenes (salida real de KiCad 10.0.9, sobre una copia del diseño):

```bash
kicad-cli sch erc -o erc.rpt atmega-board.kicad_sch
```

```text
Encontradas 0 infracciones
Informe de ERC guardado a erc.rpt
```

El informe (`erc.rpt`) lista además las comprobaciones que se ignoran, que fija el `.kicad_pro` que la herramienta del libro escribe para todos sus diseños (entre ellas, que la huella no coincida con los filtros del símbolo).

El DRC comprueba la placa contra sus reglas (separaciones, anchos, anillos, distancia al borde, patios de componentes que se solapan, serigrafía sobre pads) y, con `--schematic-parity`, que la placa tenga exactamente los componentes y las conexiones del esquema:

```bash
kicad-cli pcb drc --schematic-parity -o drc.rpt atmega-board.kicad_pcb
```

```text
Encontradas 0 infracciones
Se encontraron 0 elementos no conectados
Se encontraron 0 problemas de paridad con el esquema
Informe de DRC guardado a drc.rpt
```

Cero no quiere decir que la placa esté bien, sino que cumple las reglas que le diste. Llegar a cero sí obligó a resolver cosas reales: patios solapados (C9 con R4, C6 con el cristal, el LED con el ISP), referencias encima de pads y la serigrafía del USB-C demasiado cerca del borde. La referencia de C8, que no cabía, quedó solo en la capa de fabricación (F.Fab), que ve el plano de montaje pero no la serigrafía. Y hay cosas que el DRC no sabe: que la isla del oscilador no tenga pistas debajo, que el LED no pase junto a AVCC o que las vías de desacoplo estén pegadas a sus condensadores. Eso lo revisas tú, con las figuras de la etapa 3 delante.

<details class="ej" markdown="1">
<summary>Pista: el puente JP1 une dos redes distintas, DTR_C y RESET. ¿Por qué no da un cortocircuito en el DRC?</summary>

Porque la huella del puente de soldadura de la biblioteca oficial está declarada como *net tie*: una huella que tiene permitido unir redes distintas entre sus pads. KiCad la trata como lo que es, una unión intencionada que se puede abrir. Si dibujaras el puente con dos pads y una pista entre ellos en una huella propia, el DRC lo marcaría como un cortocircuito entre redes, con razón.
</details>

## Etapa 5: la salida a fabricación

El fabricante necesita los Gerber de cada capa y el fichero de taladros. Con `kicad-cli`, eligiendo las capas con `-l` (salida real de KiCad 10.0.9):

```bash
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts -o fab/ atmega-board.kicad_pcb
kicad-cli pcb export drill -o fab/ atmega-board.kicad_pcb
```

```bash
ls fab/
```

```text
atmega-board-B_Cu.gbl
atmega-board-B_Mask.gbs
atmega-board-B_Silkscreen.gbo
atmega-board-Edge_Cuts.gm1
atmega-board-F_Cu.gtl
atmega-board-F_Mask.gts
atmega-board-F_Paste.gtp
atmega-board-F_Silkscreen.gto
atmega-board-In1_Cu.g1
atmega-board-In2_Cu.g2
atmega-board-job.gbrjob
atmega-board.drl
```

Cuatro capas de cobre (`.gtl`, `.g1`, `.g2`, `.gbl`), las dos máscaras, las dos serigrafías, la pasta de la cara de arriba (para la plantilla, si montas con pasta y aire caliente), el contorno y un fichero de trabajo (`.gbrjob`) que describe el conjunto. El fichero de taladros empieza por su lista de herramientas, con el tipo de cada agujero:

```text
; #@! TA.AperFunction,Plated,PTH,ViaDrill
T1C0.300
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T2C0.600
; #@! TA.AperFunction,Plated,PTH,ComponentDrill
T3C1.000
; #@! TA.AperFunction,NonPlated,NPTH,ComponentDrill
T4C0.650
```

En ese fichero hay 38 vías de 0,3 mm; 4 ranuras metalizadas de 0,6 mm para las patas del blindaje del USB-C; 27 agujeros de 1 mm para los pines de J2, J3 y J4 (6 + 11 + 10); y 2 agujeros sin metalizar de 0,65 mm para los tetones de posicionado del conector. Revisa las ranuras en el visor del fabricante: una ranura convertida en un agujero redondo deja el conector sin anclaje.

Al encargarla, di que son cuatro capas, de 1,6 mm, y elige su apilado estándar: con un par USB *full speed* de 9 mm no hace falta pedir impedancia controlada (etapa 3). La lista completa de lo que se envía y cómo se revisa tiene capítulo propio en la parte V.

## Etapa 6: el montaje y las medidas

Si has encargado la placa, móntala de lo difícil a lo fácil: el TQFP y el USB-C primero, con la placa aún despejada; luego el CH340C, los pasivos, el cristal, el LED y los pines pasantes. El protocolo completo de la puesta en marcha (placa desnuda, resistencia entre raíles, fuente con límite, fusibles, USB) tiene su capítulo en la parte V; aquí van las medidas propias de esta placa.

**1. Alimentación y reposo.** Con la fuente a 5 V y 100 mA de límite en J3.1 (+5 V) y J3.11 (GND), mide +5 V, AVCC en C9 y RESET en el pin 5 del ISP: tienen que dar lo mismo. Graba los fusibles por ISP para el cristal de oscilación completa con arranque lento, que eligió el capítulo 15 (`0xF7` en el byte bajo; el de fábrica es `0x62`, el RC interno dividido por 8). Los bytes salen de las tablas de fusibles de la hoja de datos, donde un 1 es «sin programar»:

```python
BAJO = ["CKSEL0", "CKSEL1", "CKSEL2", "CKSEL3", "SUT0", "SUT1", "CKOUT", "CKDIV8"]
ALTO = ["BOOTRST", "BOOTSZ0", "BOOTSZ1", "EESAVE", "WDTON", "SPIEN", "DWEN", "RSTDISBL"]

def fusibles(nombres, programados):
    return sum(1 << i for i, n in enumerate(nombres) if n not in programados)

print(hex(fusibles(BAJO, {"CKDIV8", "SUT0", "CKSEL3", "CKSEL2", "CKSEL0"})))  # => 0x62
print(hex(fusibles(BAJO, {"CKSEL3"})))  # => 0xf7
print(hex(fusibles(BAJO, {"CKSEL3", "CKOUT"})))  # => 0xb7
print(hex(fusibles(ALTO, {"SPIEN", "BOOTSZ1", "BOOTSZ0"})))  # => 0xd9
print(hex(fusibles(ALTO, {"SPIEN", "BOOTSZ1", "BOOTSZ0", "DWEN"})))  # => 0x99
```

`CKSEL3..0 = 0111` es el oscilador de oscilación completa y `SUT1..0 = 11` con `CKSEL0 = 1`, el arranque para un cristal con la alimentación subiendo despacio (16K ciclos más 65 ms, según la hoja de datos), una espera prudente con un VBUS que sube a su ritmo. Con un USBasp:

```bash
avrdude -c usbasp -p m328p -U lfuse:w:0xF7:m
```

**2. El reloj.** Programa el byte bajo a `0xB7` (lo mismo con CKOUT): el reloj del sistema sale por PB0, que en esta placa es el pin 8 de J3. Mide 16 MHz con el osciloscopio o su frecuencímetro y vuelve a `0xF7`. Es la forma de medir el oscilador sin tocar XTAL1 ni XTAL2 con la sonda (capítulo 15).

**3. El USB y el programa de prueba.** Conecta el cable USB-C y comprueba que el ordenador ve el CH340C (en Linux, aparece un `/dev/ttyUSB0`). El programa de prueba usa la UART como entrada y salida estándar, con la cabecera `uart.h` de los libros anteriores:

```avr
// archivo: uart.h
// La UART como salida y entrada estándar: printf y getchar viajan por el cable USB.
#ifndef UART_H
#define UART_H
#include <avr/io.h>
#include <stdio.h>
#define BAUD 9600
#include <util/setbaud.h>

static int uart_escribir(char c, FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(UDRE0))) {}
    UDR0 = c;
    return 0;
}

static int uart_leer(FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(RXC0))) {}
    return UDR0;
}

static FILE uart = FDEV_SETUP_STREAM(uart_escribir, uart_leer, _FDEV_SETUP_RW);

static inline void uart_iniciar(void) {
    UBRR0H = UBRRH_VALUE;
    UBRR0L = UBRRL_VALUE;
#if USE_2X
    UCSR0A |= _BV(U2X0);
#else
    UCSR0A &= ~_BV(U2X0);
#endif
    UCSR0B = _BV(TXEN0) | _BV(RXEN0);
    stdout = stdin = &uart;
}
#endif
```

El programa dice por qué ha arrancado (el registro `MCUSR` guarda la causa del último reset), espera una línea, la devuelve y enciende el LED de PB5:

```avr
// uart-entrada: hola\n
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include "uart.h"

int main(void) {
    uint8_t causa = MCUSR;                // por qué ha arrancado: encendido, RESET, watchdog...
    MCUSR = 0;
    DDRB |= _BV(DDB5);                    // el LED de PB5, que es también SCK
    uart_iniciar();
    printf("placa lista, MCUSR = 0x%02X\n", causa);  // => placa lista, MCUSR = 0x01
    char linea[16];
    uint8_t n = 0;
    for (;;) {                            // hasta el retorno de carro o el salto de línea
        int c = getchar();
        if (c == '\r' || c == '\n' || c == EOF) {
            break;
        }
        if (n < sizeof linea - 1) {
            linea[n++] = (char)c;
        }
    }
    linea[n] = '\0';
    PORTB |= _BV(PORTB5);
    printf("eco: %s, LED %s\n", linea, (PINB & _BV(PINB5)) ? "encendido" : "apagado");  // => eco: hola, LED encendido
    cli();
    sleep_mode();
}
```

En el simulador, el chip arranca por encendido y `MCUSR` vale `0x01` (el bit PORF). En la placa, abre un terminal a 9600 baudios en `/dev/ttyUSB0`: al abrir el puerto, el sistema activa DTR, el CH340C baja DTR# y el chip se reinicia por la patilla RESET. Lo que verás es `MCUSR = 0x02`, el bit EXTRF de la hoja de datos: reset externo. Escribe `hola`, pulsa Intro, y el LED se enciende.

**4. JP1 y debugWIRE.** Corta el puente JP1 con un cúter, con cuidado de no tocar las pistas vecinas, y comprueba con el multímetro que entre sus dos almohadillas ya no hay continuidad. Vuelve a abrir el terminal: ahora el chip **no** se reinicia (no sale el mensaje de arranque) y RESET, con el osciloscopio, ni se mueve, como predecía la simulación. A partir de aquí puedes programar el fusible DWEN (byte alto `0x99`) y depurar por la patilla RESET con una herramienta que hable debugWIRE. Mientras DWEN esté programado, RESET es la línea de depuración y el ISP no responde: para volver a ISP, la herramienta de depuración tiene una orden que desactiva debugWIRE. Y, según la hoja de datos, con DWEN programado parte del reloj sigue en marcha en todos los modos de bajo consumo: desprográmalo cuando no depures.

<details class="ej" markdown="1">
<summary>Pista: el LED parpadea mientras programas el chip. ¿Es un fallo?</summary>

No. PB5 es también SCK, el reloj del ISP: durante la programación, el programador mueve esa patilla y el LED la sigue. Es la razón de que el LED tenga 1 kΩ y no menos: 3 mA de carga en SCK no deforman sus flancos (capítulo 15). Si el LED se queda fijo mientras avrdude dice que programa, sospecha de la pista de SCK o del conector.
</details>

## Avería

Una placa montada funciona perfectamente conectada al ordenador con un cable USB-A a USB-C: el CH340C aparece, el programa de prueba responde, el LED se enciende. Con un cable USB-C a USB-C, al mismo ordenador o a un cargador de móvil con USB-C, no pasa nada: el ordenador no ve ningún dispositivo y en J3.1 no hay tensión. Con el cable A a C enchufado, mides en las dos patillas CC: una da 2,38 V y la otra, 0 V. Los condensadores y el resto de la placa están bien.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Un extremo USB-C no da VBUS hasta que ve en CC la resistencia de 5,1 kΩ de un dispositivo: es la señal de que al otro lado hay alguien que consume, y no un cable suelto. Un cable A a C, en cambio, lleva VBUS siempre, porque un puerto USB-A no sabe nada de CC; por eso con él la placa funciona aunque las resistencias estén mal.

La medida delata el valor. Con la resistencia de 56 kΩ del cable A a C, una Rd de 5,1 kΩ daría 0,42 V. 2,38 V es lo que da una de 51 kΩ:

```python
print(round(divisor(5.0, 56e3, 51e3), 2), "V con 51 kΩ")  # => 2.38 V con 51 kΩ
```

Se montaron R1 y R2 de 51 kΩ en lugar de 5,1 kΩ: un rollo equivocado, o un error de una cifra en la lista de materiales (`51k` por `5k1`). Con 51 kΩ, una fuente USB-C ve en CC una tensión muy por encima de la que produce una Rd, la que vería con la patilla al aire, y no activa VBUS. Desuelda una de las dos y mídela fuera de la placa para confirmarlo; luego cambia las dos por 5,1 kΩ, que es el valor que pide la especificación USB Type-C.

La lección: una placa con USB-C se prueba **siempre** con un cable C a C, porque el A a C se salta la negociación. Y en la lista de materiales, los valores parecidos (5k1 y 51k, 1k y 10k) son una trampa clásica: revísalos contra el esquema.
</details>

## Para ir más allá

- **Protección contra descargas.** El conector USB-C es la parte de la placa que se toca. Añade un USBLC6-2 junto a J1, con las líneas de datos pasando por sus patillas y la masa con una vía directa al plano, como en el capítulo 18. Tendrás que abrir sitio entre el conector y el CH340C y rehacer el desvío de B7.
- **La versión de dos capas.** Rehazla con la cara inferior como plano de masa y cuenta cuántas pistas tienen que cruzar por abajo y qué ranuras dejan en el plano (capítulo 9).
- **El cristal de verdad.** Compara la huella genérica de KiCad para cristales de 3,2 × 2,5 mm con la recomendada en la hoja de datos del ABM8 (o del que compres): los pads y sus separaciones no son idénticos.
- **Un *bootloader*.** Grábalo en la sección de arranque (fusibles BOOTSZ y BOOTRST) y programa por el puerto serie con el auto-reset de DTR: verás por qué JP1 viene cerrado.
- **El apilado del fabricante.** Busca el apilado de cuatro capas de tu fabricante, mételo en *Physical Stackup* y recalcula con el capítulo 13 qué anchura necesitaría el par USB para 90 Ω. ¿Cabría entre los contactos del USB-C?

## Solución

<details class="ej" markdown="1">
<summary>El diseño completo y por qué cada decisión</summary>

El diseño de referencia está en `books/pcb/designs/atmega-board/` y se regenera y comprueba con `/usr/bin/python3.14 tools/check_designs_kicad.py books/pcb/designs/atmega-board`. En resumen:

- **Cuatro capas**: L1 señales y componentes, L2 masa continua, L3 +5 V, L4 solo pistas lentas (UART, RESET al ISP, MOSI, MISO, PD2 a PD4, ADC6, ADC7 y el desvío de B7). Reglas de 0,25 mm con mínimo y separación de 0,15 mm, que impone el USB-C; vías de 0,6/0,3 mm; 58 × 38 mm.
- **USB-C**: 5,1 kΩ en CC1 y CC2; par desde A6 y A7, B6 unido por L1 y B7 por L4; 8,8 y 9,0 mm, sin resistencias en serie, y 24 ps de desfase con el enchufe al revés.
- **Cristal** de 12 pF con dos de 15 pF, pegado a las patillas 7 y 8, masa propia y nada debajo. **Desacoplo** de 100 nF por par VCC–GND con una vía por almohadilla. **AVCC** con 10 µH, 100 nF y la rama de 10 Ω y 1 µF; 100 nF en AREF.
- **Reset**: 10 kΩ, 1N4148W a +5 V (5,8 V de pico en lugar de 9 V) y 100 nF a DTR# a través de JP1 (0,69 ms de impulso). Con JP1 cortado, RESET cumple lo que pide debugWIRE.
- **Fusibles**: `0xF7`/`0xD9`; `0xB7` para ver el reloj en PB0 y `0x99` para debugWIRE.

Detalles que merece la pena mirar al comparar con tu diseño:

- El orden de J3 y J4 (PC5 antes que PC0, ADC7 antes que ADC6) está elegido para que nada se cruce en L1. Si el tuyo es más ordenado, cuenta cuántas pistas te ha costado bajar a L4.
- La UART cruza la placa por L4 en unos 4 cm. No importa, y no por los 9600 baudios: lo que decide es el flanco (capítulo 12), y 4 cm están muy por debajo de los 14 cm de longitud crítica de la hipótesis de 5 ns para el ATmega. A 1 Mbaudio, igual.
- El DRC llegó a cero moviendo componentes, no relajando reglas: la única regla por debajo de las del libro la impone la huella del USB-C.
</details>
