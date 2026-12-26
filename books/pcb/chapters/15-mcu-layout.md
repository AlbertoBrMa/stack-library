# El layout de un microcontrolador

Las partes II y III del libro han ido construyendo herramientas: el cobre como resistencia y como inductancia, los retornos, el desacoplo, las líneas de transmisión, la diafonía. Este capítulo las aplica todas a una placa concreta, la que el capítulo 16 llevará a KiCad y a la fábrica: un **ATmega328P** a 5 V alimentado por **USB-C**, con un conversor **CH340C** para el puerto serie, un cristal de 16 MHz, el conector **ISP** para programarlo y un LED. Es la placa de *Electrónica digital y microcontroladores* convertida en un circuito impreso, y es, con variaciones, la placa de casi cualquier proyecto con un microcontrolador.

No hay una sola decisión difícil: hay una docena de decisiones pequeñas, cada una con su porqué. Dónde va el cristal y qué condensadores lleva; dónde van los condensadores de desacoplo y por qué importa más su sitio que su valor; qué se hace con AVCC, con RESET y con el par USB; y cómo se reparte todo en la placa para que las corrientes ruidosas no pasen por donde no deben. Cada dato de los chips sale de su hoja de datos oficial: la del ATmega328P de Microchip (DS40002061B), la del CH340 de WCH y la del cristal elegido, de Abracon.

## La placa de referencia

![Diagrama de bloques de la placa de referencia. El conector USB-C, con 5,1 kΩ a masa en CC1 y en CC2, da 5 V de VBUS y el par D+/D− al CH340C, que usa UD+ (patilla 5) y UD− (patilla 6), con 100 nF en V3 (patilla 4) y en VCC (patilla 16). La TXD del CH340C (patilla 2) va a la RXD PD0 del ATmega (patilla 30) y la RXD del CH340C (patilla 3) recibe de la TXD PD1 (patilla 31). La DTR# del CH340C (patilla 13) va al bloque de RESET (patilla 29): 10 kΩ a VCC, un diodo 1N4148 y 100 nF desde DTR#. El ATmega328P-AU, en TQFP-32 a 5 V, lleva 100 nF en cada VCC (patillas 4 y 6), un filtro LC en AVCC (patilla 18) y 100 nF en AREF (patilla 20). El cristal de 16 MHz va a XTAL1 (7) y XTAL2 (8) con C1 = C2 = 15 pF. El LED cuelga de PB5 (patilla 17) con 1 kΩ. El conector ISP de 2×3 usa MISO 16, SCK 17, MOSI 15 y RESET 29. Los 5 V de VBUS alimentan el CH340C, el ATmega, AVCC filtrada y el ISP.](figures/15-reference-board.svg "La placa de referencia: USB-C, CH340C, ATmega328P, cristal, ISP y LED")

Los números de patilla son los del encapsulado TQFP-32 del ATmega328P-AU y los del SOP-16 del CH340C, según sus hojas de datos. Respecto a la descripción inicial de la placa, este libro le ha hecho tres cambios, cada uno justificado en su capítulo:

- Un **diodo 1N4148 de RESET a VCC**, con el cátodo en VCC. La patilla RESET no tiene diodo de protección interno hacia VCC, y el auto-reset por DTR la empuja a unos 9 V cuando DTR vuelve a subir. Lo recomienda la nota de aplicación AN2519 de Microchip, y el capítulo 18 lo simula.
- El filtro de **AVCC** es el LC de 10 µH y 100 nF que recomienda la hoja de datos, pero **amortiguado** con una rama de 10 Ω en serie con 1 µF en paralelo con el condensador de 100 nF: sin ella, el filtro resuena y amplifica el ruido cerca de 159 kHz en lugar de quitarlo (capítulo 20).
- El **cristal** se elige con una capacidad de carga de 12 pF, y sus dos condensadores son de 15 pF. La sección del cristal explica por qué.

## Primero, la colocación

En una placa con un microcontrolador, la mitad del trabajo se hace antes de trazar una sola pista: al colocar los componentes. El orden sale de seguir las señales y las corrientes:

1. **El conector manda**: el USB-C va en un borde, donde lo pide la caja. Todo lo demás se ordena desde él.
2. **El CH340C junto al conector**, para que el par USB sea corto, y orientado para que UD+ y UD− (patillas 5 y 6) miren al conector y TXD y RXD (2 y 3) miren al ATmega.
3. **El ATmega en el centro**, girado para que sus patillas 30 y 31 (RXD y TXD) queden hacia el CH340C. El TQFP-32 tiene las patillas 1 a 8 en el lado izquierdo, de arriba abajo, con el punto de la patilla 1 en la esquina, y sigue en sentido antihorario: 9 a 16 abajo, 17 a 24 a la derecha, 25 a 32 arriba.
4. **El cristal pegado a XTAL1 y XTAL2** (7 y 8), en la esquina inferior izquierda del chip, con sus condensadores.
5. **Los condensadores de desacoplo** en las patillas 4 y 6 (VCC), junto a las 3 y 5 (GND), y el filtro de AVCC (18) con AREF (20) y la GND del ADC (21), todo en el lado derecho.
6. **El reset** junto a la patilla 29, arriba, y el **ISP** donde sus pistas (MOSI 15, MISO 16, SCK 17, RESET 29) sean cortas y no crucen la zona del cristal.
7. **El LED** de PB5 (patilla 17) con su resistencia, con la pista saliendo **lejos** de AVCC (18), que está justo al lado (capítulo 20).

![Vista desde arriba de la colocación de la placa de referencia, sobre un plano de masa continuo en la capa L2 que ocupa toda la placa. El conector USB-C J1 está en el borde izquierdo y el par D+/D− va recto y corto hasta el CH340C, a su derecha. El ATmega328P está en el centro, con la patilla 1 arriba a la izquierda; junto a su lado izquierdo, dos condensadores de 100 nF en las patillas de alimentación. En la esquina inferior izquierda, junto a las patillas 7 y 8, el cristal Y1 con C1 y C2 debajo, y una nota: el cristal en la esquina de XTAL1 y XTAL2, sin pistas debajo. Arriba, junto a la patilla 29, el reset: 100 nF, 10 kΩ y el diodo. A la derecha, junto a las patillas 18 y 17, la zona de AVCC con su filtro LC amortiguado: 10 µH, 100 nF y la rama de 10 Ω y 1 µF. La pista del LED sale de la patilla 17 hacia abajo, hasta la resistencia de 1 kΩ y el LED, lejos de AVCC. Abajo en el centro, el conector ISP de 2×3, al que llegan MOSI 15, MISO 16 y SCK 17.](figures/15-floorplan.svg "Colocación de la placa de referencia: cada pieza junto a las patillas que usa")

Debajo de todo, en una placa de cuatro capas con el apilado de referencia, el plano de masa de L2, **continuo**, sin ranuras ni zonas separadas (capítulos 9 y 20). En una de dos capas, la cara inferior casi entera como plano de masa, con las pistas de esa cara cortas y en la dirección que menos lo trocee.

## El cristal

El oscilador del ATmega es un **oscilador Pierce**: un inversor dentro del chip, entre XTAL1 (entrada) y XTAL2 (salida), y fuera el cristal entre las dos patillas y un condensador de cada patilla a masa. El cristal se comporta, cerca de su frecuencia, como un circuito resonante con una resistencia en serie (su **ESR**), y el inversor tiene que dar ganancia suficiente para compensar esas pérdidas.

El fabricante del cristal lo ajusta para que oscile a su frecuencia nominal con una **capacidad de carga** `CL` concreta: la que ve entre sus dos terminales. Esa capacidad es la de los dos condensadores en serie más la capacidad parásita `Cs` de las patillas y las pistas, como explica la nota de aplicación AN2867 de STMicroelectronics (*Guidelines for oscillator design*): `CL = C1·C2/(C1 + C2) + Cs`. Con `C1 = C2`, cada uno vale `2·(CL − Cs)`.

Para la placa tomamos un cristal ABM8 de Abracon (3,2 × 2,5 mm). Según su hoja de datos: capacidad de carga estándar de 18 pF (se puede pedir otra, desde 6 pF), capacidad en paralelo `C0` de 3 pF como máximo y una ESR máxima de 70 Ω entre 16 y 20 MHz. La hoja de datos del ATmega328P no da la capacidad de sus patillas XTAL; tomamos `Cs` = 5 pF como **hipótesis**, el mismo valor que usa la AN2867 en su ejemplo:

```python
import math

def condensador_carga(cl, cs=5e-12):
    """Valor de C1 = C2 para que el cristal vea su capacidad de carga cl."""
    return 2 * (cl - cs)

def carga_vista(c, cs=5e-12):
    return c / 2 + cs

print(round(condensador_carga(18e-12) * 1e12), "pF con CL = 18 pF")  # => 26 pF con CL = 18 pF
print(round(condensador_carga(12e-12) * 1e12), "pF con CL = 12 pF")  # => 14 pF con CL = 12 pF
print(round(carga_vista(15e-12) * 1e12, 1), "pF con dos de 15 pF")  # => 12.5 pF con dos de 15 pF
```

Con el cristal estándar de 18 pF salen 26 pF, fuera del intervalo de 12 a 22 pF que la hoja de datos del ATmega328P da como guía inicial para cristales (tablas 9-3 y 9-5). Con un cristal de 12 pF salen 14 pF, y el valor normalizado más cercano, 15 pF, le da 12,5 pF de carga: medio picofaradio por encima, unos pocos ppm de error de frecuencia, nada que note una UART. Hay una segunda razón para preferir la carga pequeña. La AN2867 da la **transconductancia crítica** que tiene que superar el inversor para que el oscilador arranque, `gm_crit = 4·ESR·(2πf)²·(C0 + CL)²`, y recomienda que la del inversor sea al menos cinco veces mayor:

```python
def gm_critica(esr, f, c0, cl):
    return 4 * esr * (2 * math.pi * f) ** 2 * (c0 + cl) ** 2

for cl in (18e-12, 12.5e-12):
    print(round(gm_critica(70, 16e6, 3e-12, cl) * 1e3, 2), "mA/V")
print(round(gm_critica(70, 16e6, 3e-12, 18e-12) / gm_critica(70, 16e6, 3e-12, 12.5e-12), 2))  # => 1.84
```

1,25 mA/V con la carga de 18 pF y 0,68 mA/V con la de 12,5 pF: la carga grande pide casi el doble de ganancia al inversor. La hoja de datos del ATmega328P no da la transconductancia de su oscilador, así que no podemos calcular el margen; lo que sí podemos hacer es no gastarlo. Por la misma razón, conviene el **oscilador de oscilación completa** (*full swing*, `CKSEL3..1 = 011`), que la hoja de datos recomienda en entornos ruidosos, frente al de bajo consumo (`111` para 8 a 16 MHz), que reduce la amplitud en XTAL2 y, según la misma hoja, puede ser más sensible al ruido.

### El layout del oscilador

El oscilador es la parte más delicada de la placa por dos motivos. Sus nudos son de **alta impedancia** (la entrada del inversor y un cristal con una resistencia equivalente de megaohmios fuera de la resonancia): cualquier capacidad parásita cambia la carga y cualquier pista vecina con flancos le inyecta ruido por diafonía (capítulo 14). Y por el lazo cristal–condensadores–masa circula la corriente de la oscilación, que es un lazo como cualquier otro (capítulo 9). Las reglas:

![Vista desde arriba, ampliada, de la esquina del ATmega328P con las patillas 3 a 8. Entre la patilla 3 (GND) y la 4 (VCC), un condensador de 100 nF pegado a ellas, con una vía a masa en su almohadilla; lo mismo entre la 5 (GND) y la 6 (VCC). Las patillas 7 (XTAL1) y 8 (XTAL2) van con pistas cortas y paralelas al cristal Y1, y desde él a los condensadores C1 y C2, cuyas masas se unen y bajan al plano con una vía propia. Un recuadro discontinuo rodea el cristal y sus condensadores: la isla del oscilador, sin otras pistas dentro ni debajo; una nota dice que la masa de C1 y C2 baja al plano cerca de la vía de la patilla 5.](figures/15-crystal-corner.svg "La esquina del oscilador: el cristal pegado a XTAL1 y XTAL2 y el desacoplo pegado a cada VCC")

- El cristal **pegado** a las patillas 7 y 8, con pistas cortas y de la misma longitud. Cada milímetro de pista añade capacidad (unos 0,12 pF por milímetro sobre el plano, capítulo 12) y área al lazo.
- C1 y C2 al lado del cristal, con sus masas **juntas** y unidas al plano con una vía propia, cerca de la vía de la GND del chip (patilla 5). Así el lazo de la oscilación se cierra en un área mínima y su corriente no recorre el plano.
- **Nada por debajo ni por dentro** de la isla del oscilador: ni pistas de señal en la otra cara ni en una capa interior, salvo el plano de masa. Y lejos de las pistas con flancos (TXD, SCK, el LED).
- En una placa de dos capas, un relleno de masa alrededor de la isla, unido al plano de abajo con varias vías, hace de pantalla. En una de cuatro, el plano de L2 ya cumple esa función.

## El desacoplo

En el TQFP del ATmega328P, cada VCC está junto a una GND (4 con 3 y 6 con 5), y eso permite que el condensador de desacoplo forme un lazo mínimo: un 100 nF 0603 **entre** las dos patillas vecinas, a menos de un par de milímetros, con la vía a masa en la almohadilla. Cada milímetro de pista y cada vía suman inductancia al lazo, y el capítulo 8 midió lo que eso cuesta: el mismo condensador rinde casi cuatro veces más montado junto al chip con una vía corta al plano que en la otra cara. Con una petición de corriente de 100 mA en 1 ns (la hipótesis redonda de los capítulos 8 y 10):

```python
di_dt = 0.1 / 1e-9
for montaje, l_nh in (("pegado, vía en la almohadilla", 0.4), ("en la otra cara, dos vías", 4.6)):
    print(montaje, round(l_nh * 1e-9 * di_dt, 2), "V")
print(round(4.6e-9 * di_dt / (0.4e-9 * di_dt), 1))  # => 11.5
```

Una caída once veces mayor en la inductancia de montaje. El condensador puede ser el mismo; su sitio no.

El **CH340C** lleva lo que pide su hoja de datos para 5 V: 100 nF en VCC (patilla 16) y otros 100 nF en V3 (patilla 4), que a 5 V solo lleva ese condensador (a 3,3 V se uniría a VCC). En AVCC (patilla 18) va el filtro amortiguado del capítulo 20, con su condensador de 100 nF entre las patillas 18 y 21, que es la GND del ADC; en AREF (20), 100 nF a la misma GND 21. Y en la entrada de 5 V, junto al conector, un condensador de mayor valor para la corriente que llega por el cable (el capítulo 10 hace la cuenta de cuántos y de qué valores).

## Reset e ISP

El circuito de reset (10 kΩ a VCC, 100 nF desde la DTR# del CH340C y el 1N4148 a VCC) va **junto a la patilla 29**: la pista de RESET es una entrada de alta impedancia que, si capta un pico por diafonía o una descarga, reinicia el chip. Según la hoja de datos, basta un nivel bajo de más de 2,5 µs (`tRST`) por debajo del umbral, que puede estar entre 0,2 y 0,9 VCC; el pulso del auto-reset dura unos 0,69 ms (capítulo 18), de sobra. Dos detalles de la hoja de datos condicionan el diseño:

- El *pull-up* interno de RESET es de 30 a 60 kΩ, débil para un entorno ruidoso: de ahí los 10 kΩ externos.
- Para usar **debugWIRE** (la depuración por la propia patilla RESET), la resistencia de *pull-up* no puede ser menor de 10 kΩ y los condensadores conectados a RESET tienen que desconectarse. Con el de 100 nF del auto-reset puesto, debugWIRE no funciona: si quieres depurar, déjalo sin soldar o con un puente que se pueda abrir.

El **conector ISP** de 2×3 sigue la distribución estándar de Microchip: 1 MISO, 2 VCC, 3 SCK, 4 MOSI, 5 RESET, 6 GND. Sus señales son las del SPI (patillas 15, 16 y 17) y RESET. La complicación de esta placa es que **el LED está en PB5, que es SCK**: durante la programación, el programador mueve SCK con el LED colgando. Con una resistencia de 1 kΩ y un LED rojo (2 V de caída como **hipótesis**; mira la de tu LED):

```python
i_led = (5.0 - 2.0) / 1000
print(round(i_led * 1e3), "mA de carga en SCK")  # => 3 mA de carga en SCK
```

Tres miliamperios que cualquier programador puede dar sin deformar la señal, y suficientes para ver el LED. Con 220 Ω serían casi 14 mA, y algunos programadores con resistencias en serie en sus líneas (para proteger al destino) ya no darían flancos limpios. Es la razón de usar 1 kΩ y no un valor menor, aunque el LED brille menos.

## El par USB

El USB-C de un dispositivo que solo usa USB 2.0 necesita poco: una resistencia de **5,1 kΩ a masa en CC1 y otra en CC2** (patillas A5 y B5 del receptáculo), que dicen al host que hay un dispositivo conectado y le permiten dar los 5 V de VBUS; y el par D+/D−. El receptáculo tiene **dos pares**, uno en la fila A (A6 D+, A7 D−) y otro en la fila B (B6 D+, B7 D−), porque el conector se puede enchufar en los dos sentidos; en la placa se unen D+ con D+ y D− con D−. Esa unión crea un **ramal**: desde el punto de unión, un tramo de pista que va a un par de patillas que en ese momento no usa nadie. Con lo del capítulo 13, ¿importa?

Con flancos *full speed* de 4 ns, no. La simulación de medio par (cada pista ve la impedancia impar, 45 Ω, la mitad de los 90 Ω diferenciales), con el emisor del CH340C como una fuente de 3,3 V y 36 Ω (en mitad del intervalo de 28 a 44 Ω que la especificación USB 2.0 pide a un emisor *full speed*), 3 cm de pista hasta el conector, un metro de cable y 10 pF de carga en el host (una **hipótesis**), sin ramal, con un ramal de 5 mm y con uno de 10 cm:

```spice
USB full speed: el ramal que forma el USB-C
.subckt ENLACE d lejos params: tramal=30p
Rd d a 36
T1 a 0 b 0 Z0=45 TD=0.18n
Tr b 0 r 0 Z0=45 TD={tramal}
T2 b 0 lejos 0 Z0=45 TD=5n
Cl lejos 0 10p
.ends ENLACE
.subckt SINRAMAL d lejos
Rd d a 36
T1 a 0 b 0 Z0=45 TD=0.18n
T2 b 0 lejos 0 Z0=45 TD=5n
Cl lejos 0 10p
.ends SINRAMAL
Vd d 0 pulse(0 3.3 1n 4n 4n 80n 166n)
X0 d l0 SINRAMAL
X1 d l1 ENLACE tramal=30p
X2 d l2 ENLACE tramal=600p
.control
tran 10p 40n
meas tran p0 max v(l0)
meas tran p1 max v(l1)
meas tran p2 max v(l2)
meas tran t0 when v(l0)=1.65 rise=1
meas tran t1 when v(l1)=1.65 rise=1
meas tran t2 when v(l2)=1.65 rise=1
let pico_5mm = p1 - p0
let pico_10cm = p2 - p0
let retraso_5mm = t1 - t0
let retraso_10cm = t2 - t0
print p0  $ => 3,67 V
print pico_5mm  $ => -4 mV ±1
print pico_10cm  $ => 25 mV ±2
print retraso_5mm  $ => 13 ps ±3
print retraso_10cm  $ => 264 ps ±3 %
.endc
.end
```

El ramal de 5 mm cambia el pico en el host 4 mV y retrasa el flanco 13 ps; incluso uno absurdo de 10 cm solo lo retrasa 0,26 ns, frente a un bit de 83 ns. El pico de 3,67 V de las tres versiones no es cosa del ramal: es el cable de 45 Ω, más impedancia que el emisor de 36, abierto en el host. Con *high speed* (480 Mbit/s, flancos de cientos de picosegundos), el ramal de 10 cm sí sería un problema, y el de 5 mm habría que vigilarlo.

```python
print(round(1 / 12e6 * 1e9, 1), "ns por bit a 12 Mbit/s")  # => 83.3 ns por bit a 12 Mbit/s
```

Las reglas del par, del capítulo 14: juntas, de la misma longitud y sobre el plano, con la impedancia diferencial cerca de 90 Ω si la capa lo permite (en el apilado de referencia, pistas de unos 0,4 mm con 0,4 mm de separación), y **sin resistencias en serie**, que el CH340C ya lleva dentro según su hoja de datos. En una placa de dos capas, 90 Ω diferenciales piden pistas mucho más anchas que las patillas del CH340C; a *full speed*, con unos centímetros de pista, no pasa nada por trazarlas finas, juntas y cortas. La protección contra descargas del conector, que es la parte de la placa que se toca, es tema del capítulo 18.

## En la mesa

Necesitas una placa con ATmega328P y cristal de 16 MHz: la de *Electrónica digital* en placa de prototipos o cualquier placa de tipo Arduino, un programador ISP, el osciloscopio y, si lo tienes, un frecuencímetro (muchos osciloscopios lo traen).

1. **El reloj sin tocar el cristal**: programa el fusible **CKOUT**, que según la hoja de datos saca el reloj del sistema por PB0 (patilla 12 del TQFP, 14 del DIP). Mide su frecuencia.
2. **Lo que hace la sonda**: con el reloj en PB0 a la vista, toca XTAL2 con la sonda ×10. La sonda añade su capacidad (unos 10 a 15 pF) a C2.
3. **La carga del LED**: con el LED en PB5 y su resistencia de 1 kΩ, programa el chip por ISP y mira SCK en el conector durante la programación.

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Frecuencia en PB0 | 16 MHz, dentro de ±50 ppm (±800 Hz) más lo que se aparte la carga | tolerancia estándar del ABM8 a 25 °C, según su hoja de datos |
| Con la sonda en XTAL2 | la frecuencia baja algo o el oscilador se para | la carga sube de 12,5 a unos 15 pF (cálculo de abajo) |
| SCK durante la programación | flancos limpios entre 0 y 5 V, con 3 mA de carga | cálculo del LED |

```python
c_sonda = 12e-12
cl_con_sonda = (15e-12 * (15e-12 + c_sonda)) / (30e-12 + c_sonda) + 5e-12
print(round(cl_con_sonda * 1e12, 1), "pF")  # => 14.6 pF
```

Por eso no se mide un oscilador de cristal poniendo la sonda en sus patillas: lo que ves es otro oscilador, con otra carga, si es que oscila. CKOUT, o una salida de temporizador, mide el reloj sin tocarlo.

## Avería

Una tanda de placas con el ATmega328P funciona casi siempre, pero algunas no arrancan al enchufarlas; al desenchufar y volver a enchufar, unas veces sí y otras no. Con el fusible CKOUT programado, en PB0 no hay nada mientras la placa está «muerta». Si se acerca un dedo al cristal, a veces arranca. Las placas montadas con el ATmega usando el oscilador RC interno funcionan todas. Midiendo los condensadores del cristal de una placa que falla, sueltos, dan 47 pF en lugar de 15.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Se montó un rollo equivocado de condensadores, y el oscilador **no tiene ganancia suficiente** para arrancar siempre. Con 47 pF, la carga que ve el cristal sube de 12,5 a 28,5 pF, y la transconductancia crítica de la AN2867 crece con el cuadrado de `C0 + CL`:

```python
print(round(carga_vista(47e-12) * 1e12, 1), "pF")  # => 28.5 pF
print(round(gm_critica(70, 16e6, 3e-12, 28.5e-12) / gm_critica(70, 16e6, 3e-12, 12.5e-12), 1))  # => 4.1
```

Cuatro veces más ganancia necesaria. Si el inversor del ATmega tenía un margen de unas cinco veces con la carga correcta, ahora está al límite: los chips con un poco más de ganancia arrancan y los que tienen un poco menos, o los cristales con algo más de ESR, no. El dedo añade ruido y capacidad que a veces basta para iniciar la oscilación. Además, aunque arrancara, la frecuencia estaría desplazada por la carga equivocada.

La solución es poner los condensadores de 15 pF. Y la lección es la del oscilador en general: es un circuito analógico de lazo cerrado con poco margen dentro de un chip digital, y sus averías son **intermitentes**, dependen del chip, del cristal y de la temperatura. Por eso conviene calcular el margen con los datos que se tengan, elegir un cristal de carga pequeña y ESR baja, y comprobarlo en varias placas en frío y en caliente, no solo en la primera.
</details>

## Resumen

- La placa de referencia: ATmega328P-AU a 5 V desde USB-C (5,1 kΩ en CC1 y CC2), CH340C sin cristal, cristal de 16 MHz, ISP de 2×3 y LED en PB5. Este libro le añade un 1N4148 de RESET a VCC (capítulo 18), amortigua el filtro de AVCC (capítulo 20) y elige un cristal de 12 pF de carga.
- La colocación decide casi todo: conector, CH340C junto a él, ATmega en el centro orientado hacia sus señales, cristal en la esquina de XTAL1/XTAL2, desacoplo en cada pareja VCC–GND, reset junto a la patilla 29 y el LED lejos de AVCC. Debajo, un plano de masa continuo.
- Los condensadores del cristal salen de `CL = C1·C2/(C1 + C2) + Cs`: con un cristal de 12 pF y 5 pF de parásitas, dos de 15 pF, dentro de la guía de 12 a 22 pF de la hoja de datos. La transconductancia crítica crece con `(C0 + CL)²`: una carga pequeña deja más margen al oscilador.
- El oscilador es una isla: cristal pegado, masas de C1 y C2 juntas con su vía, nada por debajo ni cerca. No se mide con la sonda en sus patillas: se usa CKOUT.
- El desacoplo vale por su sitio: 100 nF entre cada VCC y su GND vecina, con la vía en la almohadilla. El CH340C lleva 100 nF en VCC y en V3 a 5 V.
- El LED de PB5 comparte SCK con el ISP: 1 kΩ lo deja en 3 mA de carga. Con el condensador del auto-reset, debugWIRE no funciona.
- El par USB a *full speed* no es una línea de transmisión en la placa: el ramal de unir A6/B6 y A7/B7 no se nota. Se traza como par de unos 90 Ω y sin resistencias en serie.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la hoja de datos coloca cada VCC del ATmega junto a una GND, y qué perderías si conectaras el condensador de desacoplo de la patilla 6 entre la 6 y la 21?</summary>

Porque el condensador de desacoplo entrega su corriente a través de un lazo que va del condensador a VCC, por dentro del chip, y de GND al condensador. El área de ese lazo es su inductancia (capítulo 9), y con VCC y GND en patillas vecinas el lazo puede ser de un par de milímetros. Si el condensador va de la patilla 6 a la 21, que está al otro lado del chip, el lazo rodea medio encapsulado o se cierra a través de las vías y el plano: varios nanohenrios en lugar de unas décimas, y la caída en cada pico de corriente se multiplica en la misma proporción que en el cálculo de la sección del desacoplo. Además, la 21 es la masa del ADC: llevar allí el retorno de la alimentación digital mete esas corrientes justo donde el capítulo 20 no las quiere.
</details>

<details class="ej" markdown="1">
<summary>2. Un compañero quiere usar un cristal de 16 MHz de 20 pF de carga que tiene en el cajón. ¿Qué condensadores le pondrías? ¿Cuánto sube la transconductancia crítica respecto a la elección de la placa? (Usa los mismos 3 pF de C0, 70 Ω de ESR y 5 pF de parásitas.)</summary>

```python
c = condensador_carga(20e-12)
print(round(c * 1e12), "pF")  # => 30 pF
print(round(gm_critica(70, 16e6, 3e-12, 20e-12) / gm_critica(70, 16e6, 3e-12, 12.5e-12), 2))  # => 2.2
```

30 pF cada uno (en la serie E12, 27 o 33 pF; con 27 pF la carga queda en 18,5 pF y la frecuencia algo alta, unos ppm). Está fuera de la guía de 12 a 22 pF de la hoja de datos del ATmega328P, y el oscilador necesita 2,2 veces más ganancia que con el cristal de 12 pF. Probablemente funcionará, porque los fabricantes dejan margen, pero se está gastando un margen que no conocemos. Si es para un prototipo, vale; para una tanda de placas, mejor el cristal adecuado.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un layout generado con ayuda de una herramienta automática para esta placa. El cristal está a 15 mm del ATmega, al otro lado del CH340C, con las pistas de XTAL1 y XTAL2 pasando entre las de TXD y RXD. Los condensadores de desacoplo están todos juntos en una esquina de la placa, junto al conector USB. ¿Qué le dirías?</summary>

Dos cosas, por orden de gravedad:

1. **El cristal**: 15 mm de pista en cada patilla del oscilador son unos 1,8 pF más de carga cada una (0,12 pF/mm, capítulo 12), un lazo de oscilación grande y, lo peor, dos nudos de alta impedancia en paralelo con TXD y RXD, que conmutan con flancos de nanosegundos: diafonía directa al oscilador (capítulo 14). El cristal va pegado a las patillas 7 y 8, con su isla limpia.
2. **El desacoplo**: un condensador junto al conector no desacopla el ATmega; es el condensador de entrada de la alimentación. Los de 100 nF van cada uno entre su VCC y su GND vecina, con la vía en la almohadilla, y los del CH340C, junto a sus patillas 16 y 4.

```python
print(round(15 * 0.119, 1), "pF de más en cada patilla del oscilador")  # => 1.8 pF de más en cada patilla del oscilador
```

Las herramientas automáticas colocan por conectividad, no por inductancias ni por impedancias: no saben que un cristal es un nudo de alta impedancia ni que un condensador de desacoplo es un lazo. La colocación de las piezas críticas se hace a mano, como en el capítulo 26 de *Electrónica de potencia*.
</details>
