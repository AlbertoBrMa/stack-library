# Biestables, relojes y tiempos

El capítulo 3 terminó con una idea: si la lógica da tumbos mientras se asienta, no la mires hasta que esté quieta. Quien decide cuándo mirar es un **biestable** con su **reloj**: captura la entrada en un flanco y la sostiene hasta el siguiente. Lo construiste con puertas ideales en *Cómo funciona un ordenador* (capítulo 7); aquí sale de una hoja de datos, con sus condiciones: la entrada debe estar quieta un rato alrededor del flanco, o el biestable puede quedarse indeciso entre 0 y 1.

Al terminar sabrás a qué frecuencia puede ir un circuito síncrono, por qué toda señal de fuera se sincroniza con dos biestables, cómo funcionan los contadores y el 74HC595, y de dónde sale el reloj y cuánto se desvía.

## Del biestable abstracto al 74HC74

El 74HC74 tiene dos **biestables D por flanco de subida**: entrada D, reloj CLK, salidas Q y Q', y dos entradas **asíncronas** activas bajas que actúan sin esperar al reloj, PRE (pone Q a 1) y CLR (pone Q a 0) (TI, hoja SCLS094F). Las que no uses, a VCC: un CLR al aire (capítulo 2) borra el biestable cuando le apetece. En cada flanco de subida, Q copia D; la hoja añade **cuándo** debe estar quieta D y **cuánto** tarda Q.

## *Setup*, *hold* y retardo reloj–salida

Tres tiempos definen un biestable real (74HC74 a 4,5 V, 25 °C, tablas 6.7 y 6.9):

- **Tiempo de *setup*** (t_su): D tiene que llevar estable al menos **20 ns** antes del flanco. El biestable necesita ese rato para que el valor recorra su etapa de entrada.
- **Tiempo de *hold*** (t_h): D tiene que seguir estable al menos **0 ns** después del flanco. Cero significa que puede cambiar justo en el flanco; en otros chips es positivo.
- **Retardo reloj–salida** (t_pd de CLK a Q, a veces t_CQ): Q tiene el valor nuevo como mucho **35 ns** después del flanco (20 ns típicos; 44 ns como máximo hasta 85 °C).

![Cronograma de un biestable D con tres señales: D, CLK y Q. Una línea discontinua vertical marca el flanco de subida de CLK. D puede cambiar (zona rayada) hasta un tiempo t_su antes del flanco, se queda quieta durante la ventana de setup y hold, sombreada, que va de t_su antes del flanco a t_h después, y luego puede volver a cambiar. Q mantiene el valor anterior hasta un tiempo t_CQ después del flanco, cuando pasa al valor nuevo.](figures/04-setup-hold-timing.svg "Setup, hold y retardo reloj-salida")

Si D cambia dentro de la ventana de *setup* y *hold*, el fabricante no garantiza nada: Q puede tomar el valor viejo, el nuevo o, peor, quedarse un tiempo en medio. Es la **metaestabilidad**, y tiene sección propia.

## La frecuencia máxima de un circuito síncrono

En un circuito síncrono, entre dos flancos la señal sale de un biestable, atraviesa la lógica y debe llegar al siguiente biestable con t_su de antelación. El periodo del reloj tiene que cubrir el camino más lento:

```text
T_reloj ≥ t_CQ + t_lógica (ruta crítica, capítulo 3) + t_su
```

El ejemplo más pequeño: un contador de 2 bits con dos biestables del 74HC74 y un XOR del 74HC86 que calcula el bit alto (Q1 nuevo = Q1 ⊕ Q0). Con los máximos a 4,5 V y 25 °C:

```python
t_cq, t_su, t_xor = 35, 20, 20
periodo = t_cq + t_xor + t_su
print(periodo, "ns", round(1e3 / periodo, 1), "MHz")  # => 75 ns 13.3 MHz
print(round(1e3 / (t_cq + t_su), 1), "MHz")  # => 18.2 MHz
```

13,3 MHz garantizados; el bit bajo, que solo se invierte (Q' a D), daría 18,2 MHz. La hoja del 74HC74 dice 31 MHz (f_clock, tabla 6.7), pero eso es lo que el biestable *acepta* en su reloj (pulsos de 16 ns), no lo que puede tu circuito: eso lo marca la ruta crítica.

Falta un término: el **desfase de reloj** (*skew*). El flanco no llega a la vez a todos los biestables (pistas de distinta longitud, *buffers*). Si el destino lo ve antes que el origen, se come margen de *setup*; si lo ve después, peligra el *hold*. En una placa de 74HC son nanosegundos; en una CPU a GHz, repartir el reloj es de lo más difícil del diseño.

## Metaestabilidad

Un biestable son dos inversores que se sujetan mutuamente: dos estados estables y un **equilibrio inestable** con los dos en su umbral, como una bola en la cima de una colina. Si D cambia dentro de la ventana, puede quedar cerca de la cima. Acabará cayendo a un lado, pero **no se sabe cuándo**: la probabilidad de seguir indeciso tras un tiempo t cae como e^(−t/τ), con τ una constante del biestable. No se puede eliminar (una señal sin relación con el reloj alguna vez caerá en la ventana); se le da tiempo. El **tiempo medio entre fallos** de un biestable que captura una señal asíncrona es:

```text
MTBF = e^(t_r / τ) / (T0 · f_reloj · f_datos)
```

t_r es el tiempo que se deja para resolverse; τ y T0, constantes que la lógica estándar como el 74HC no suele publicar. Con números **ilustrativos** (τ = 1 ns, T0 = 10 ns), reloj de 16 MHz y una señal que cambia mil veces por segundo, usar la salida tras 10 ns frente a esperar un ciclo más (62,5 ns, lo que hace un segundo biestable):

```python
import math

def mtbf(t_res, tau, t0, f_reloj, f_datos):
    return math.exp(t_res / tau) / (t0 * f_reloj * f_datos)

uno = mtbf(10e-9, 1e-9, 10e-9, 16e6, 1e3)
dos = mtbf(10e-9 + 62.5e-9, 1e-9, 10e-9, 16e6, 1e3)
print(f"{uno:.0f} s")  # => 138 s
print(f"{dos / 3.156e7:.1e} años")  # => 6.1e+21 años
```

Un fallo cada dos minutos frente a uno cada 6·10²¹ años. Los números dependen de τ; la forma no: **cada nanosegundo de espera multiplica el MTBF por e^(1/τ)**.

## El sincronizador de dos biestables

De ahí el **sincronizador**: dos biestables en cadena con el mismo reloj. El primero puede quedar metaestable; el segundo lo mira un ciclo después, cuando casi seguro ya se ha resuelto, y la lógica solo usa el segundo.

![Esquema lógico del sincronizador: la señal externa entra por D del biestable FF1; su salida Q, q1, va a la entrada D de FF2, y la salida Q de FF2, q2, va a la lógica síncrona. Una misma línea de reloj llega a las entradas de reloj de los dos biestables.](figures/04-two-flop-synchronizer.svg "Sincronizador de dos biestables con el mismo reloj")

Cuesta dos ciclos de retardo. La regla: **toda señal que no nace del mismo reloj se sincroniza antes de usarla** (un pulsador, un sensor, otro chip con su oscilador). El ATmega328P lo hace por ti en cada pin: según su hoja de datos (DS40002061B, sección 14.2.4), un *latch* y el propio bit de PINx forman un sincronizador «para evitar la metaestabilidad», y por eso un cambio en el pin aparece en PINx con un retardo de entre medio y un ciclo y medio de reloj (capítulo 12). Una señal de varios bits no se sincroniza bit a bit (ejercicio 3).

## Contadores asíncronos y síncronos

El contador **asíncrono** (de rizado, *ripple*) encadena biestables que se invierten: la salida de cada uno es el reloj del siguiente, y cada bit cambia un t_CQ después del anterior. De 0111 a 1000, con los 20 ns típicos del 74HC74:

```python
def rizado(antes, despues, t_cq=20):
    estados, valor, t = [], antes, 0
    for bit in range(4):
        t += t_cq
        valor ^= 1 << bit
        estados.append((t, f"{valor:04b}"))
        if despues >> bit & 1:
            break
    return estados

print(rizado(0b0111, 0b1000))  # => [(20, '0110'), (40, '0100'), (60, '0000'), (80, '1000')]
```

Pasa por 6, 4 y 0 antes de llegar a 8: un decodificador que busque el 0 lo verá, falso (el glitch del capítulo 3 hecho contador).

El **síncrono** lleva el reloj a todos los biestables y calcula con lógica cuál invertir: todos cambian juntos. El **74HC161** (TI SCLS297D) es uno de 4 bits: salidas QA–QD (QA el bit bajo), carga paralela síncrona (LOAD' bajo, entradas A–D), borrado **asíncrono** (CLR' bajo), habilitaciones ENP y ENT (las dos a 1 para contar) y RCO, un pulso alto al llegar a 15 para encadenar. A 4,5 V y 25 °C cuenta hasta 31 MHz y sus salidas cambian como mucho 41 ns tras el flanco.

Encadenado tiene trampa, documentada por TI: la RCO de la segunda etapa da un *glitch* de 7 a 12 ns por una carrera interna, y la tercera no debe verlo en su flanco. f_max = 1/(t_pd CLK→RCO + t_glitch) = 1/(43 + 12 ns), unos **18 MHz** (SCLS297D, «Application information»): la fórmula de la frecuencia máxima con un término más.

## El registro de desplazamiento 74HC595

Un **registro de desplazamiento** es una fila de biestables en la que cada uno toma el valor del anterior en cada flanco. El 74HC595 (TI SCLS041J) convierte **serie en paralelo**: tres pines de un microcontrolador gobiernan ocho salidas, o más encadenando chips. El registro **de desplazamiento** recibe SER (patilla 14) en cada flanco de SRCLK (11) y saca el último bit por QH' (9) hacia el siguiente chip; el **de salida** (*latch*) lo copia entero en el flanco de RCLK (12) y es el que se ve en QA–QH. OE' (13) alto deja las salidas en alta impedancia; SRCLR' (10) bajo borra. Sin el *latch*, las salidas enseñarían cada paso del desplazamiento:

```python
class HC595:
    def __init__(self):
        self.desplazamiento, self.salidas = 0, 0

    def srclk(self, ser):  # flanco de subida en SRCLK: entra un bit por QA
        self.desplazamiento = ((self.desplazamiento << 1) | ser) & 0xFF

    def rclk(self):  # flanco de subida en RCLK: el latch copia
        self.salidas = self.desplazamiento

chip = HC595()
for bit in (1, 0, 1, 1, 0, 0, 1, 0):  # el primer bit acabará en QH
    chip.srclk(bit)
print(f"{chip.desplazamiento:08b} {chip.salidas:08b}")  # => 10110010 00000000
chip.rclk()
print(f"{chip.salidas:08b}")  # => 10110010
```

Las salidas cambian de golpe con RCLK. Tiempos (tabla 6.6, 4,5 V y 25 °C): SER estable 20 ns antes de SRCLK, el último SRCLK 15 ns antes de RCLK, reloj hasta 31 MHz. El capítulo 21 lo gobierna con el SPI del ATmega.

## De dónde sale el reloj

**Oscilador RC con un 74HC14.** Un inversor Schmitt con una resistencia de la salida a la entrada y un condensador de la entrada a masa: el condensador se carga hasta el umbral superior V_T+, la salida cambia, se descarga hasta V_T−, y vuelta a empezar. El periodo sale de las exponenciales del RC (*Circuitos*, capítulo 14):

```python
def periodo_hc14(r, c, v, vtp, vtm):
    return r * c * (math.log((v - vtm) / (v - vtp)) + math.log(vtp / vtm))

r, c = 100e3, 10e-6
print(round(1 / periodo_hc14(r, c, 4.5, 2.5, 1.6), 2), "Hz")  # => 1.22 Hz
print(round(1 / periodo_hc14(r, c, 4.5, 1.55, 1.15), 2), "Hz")  # => 2.35 Hz
print(round(1 / periodo_hc14(r, c, 4.5, 3.13, 0.9), 2), "Hz")  # => 0.45 Hz
```

Con los umbrales típicos a 4,5 V (V_T+ = 2,5 V, V_T− = 1,6 V), 1,2 Hz. Pero la hoja (TI SCLS085L, tabla 5.5) solo garantiza V_T+ de 1,55 a 3,13 V, V_T− de 0,9 a 2,45 V e histéresis de 0,4 a 2,1 V: en los extremos, de 0,45 a 2,35 Hz, **un factor cinco** entre chips. Vale para un reloj lento de prácticas, no para medir el tiempo.

**El 555 en modo astable.** El NE555 compara la tensión de su condensador con 1/3 y 2/3 de la alimentación (el 2/3 es el del temporizador del capítulo 18 de *Circuitos*), y como esos umbrales son proporcionales a VCC, la frecuencia no depende de la alimentación. Con RA entre VCC y la patilla de descarga y RB entre descarga y el condensador, f ≈ 1,44/((RA + 2·RB)·C) (TI, hoja SLFS022K, sección 6.3.2):

```python
def f555(ra, rb, c):
    return 1.44 / ((ra + 2 * rb) * c)

print(round(f555(10e3, 68e3, 10e-6), 2), "Hz")  # => 0.99 Hz
print(round(f555(10e3, 68e3, 8e-6), 2), round(f555(10e3, 68e3, 12e-6), 2))  # => 1.23 0.82
```

Con RA = 10 kΩ, RB = 68 kΩ y 10 µF, 1 Hz; la precisión la marcan los componentes: con un electrolítico del ±20 %, de 0,82 a 1,23 Hz.

**El cristal de cuarzo.** Un cuarzo tallado vibra a una frecuencia fijada por su geometría, y por el efecto piezoeléctrico esa vibración es una tensión que un amplificador mantiene. Su precisión va en **partes por millón** (ppm): uno de ±20 ppm puede desviarse 20 µs por segundo. Al día:

```python
def deriva(ppm, dias=1):
    return ppm * 1e-6 * 86400 * dias

print(round(deriva(20), 2), round(deriva(50), 2))  # => 1.73 4.32
print(round(deriva(20, 30) / 60, 2), "min al mes")  # => 0.86 min al mes
```

Casi un minuto al mes con 20 ppm aunque el código sea perfecto: por eso los ordenadores sincronizan la hora por red. Y según la documentación de Arduino, la Uno usa un **resonador cerámico**, un primo barato del cristal con peor tolerancia (mira la hoja del de tu placa: cada 0,1 % son 86 s al día). Sobra para contar milisegundos, no para un reloj de pared (capítulo 14).

## El rebote, visto por un contador

Un pulsador rebota durante uno o varios milisegundos (*Circuitos*, capítulo 14: según Jack Ganssle, 1,6 ms de media), y como reloj de un contador cada rebote es un flanco. El ATmega328P hace aquí de «contador»: vigila un pin y cuenta flancos mientras el banco de pruebas simula una pulsación con un rebote inventado pero realista (tres cierres en 2 ms al pulsar, dos al soltar). Usa el `uart.h` del capítulo 10:

```avr
// archivo: uart.h
// La UART como salida y entrada estándar: printf y fgets viajan por el cable USB-serie.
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

```avr
// entrada: PD2 = 1; PD2 = 0 @ 10 ms; PD2 = 1 @ 10,3 ms; PD2 = 0 @ 10,8 ms; PD2 = 1 @ 11 ms; PD2 = 0 @ 11,9 ms; PD2 = 1 @ 40 ms; PD2 = 0 @ 40,2 ms; PD2 = 1 @ 40,6 ms
#include "uart.h"

int main(void) {
    uart_iniciar();
    PORTD |= _BV(PD2);               // pulsador de PD2 (D2) a masa, con pull-up
    TCCR1B = _BV(CS12) | _BV(CS10);  // temporizador 1: un tic cada 64 us
    uint8_t antes = 1, subidas = 0, bajadas = 0;
    while (TCNT1 < 938) {            // unos 60 ms
        uint8_t ahora = (PIND >> PD2) & 1;
        if (ahora && !antes) subidas++;
        if (!ahora && antes) bajadas++;
        antes = ahora;
    }
    printf("bajadas: %u, subidas: %u\n", bajadas, subidas);  // => bajadas: 4, subidas: 4
}
```

Una pulsación, cuatro flancos de subida: un 74HC161 avanzaría cuatro. El bucle lee el pin cerca de un millón de veces por segundo (unas quince instrucciones por vuelta), así que, como un contador que vigila su reloj sin descanso, lo ve todo. El capítulo 5 hace el antirrebote por software; sin microcontrolador, el remedio es hardware.

## En la mesa

Un **contador de 4 bits** con un 74HC161 y cuatro LED, con dos relojes: un 555 a 1 Hz y un pulsador con antirrebote RC + 74HC14. Alimentación, 5 V de la placa; 100 nF junto a cada chip.

![Esquema eléctrico del contador con un 74HC161 (DIP-16). Las patillas 1 (CLR', activa baja), 9 (LOAD', activa baja), 7 (ENP) y 10 (ENT) van unidas a +5 V. La patilla 2 (CLK) recibe el reloj, de un 555 o de un 74HC14. Las entradas de carga A a D, patillas 3 a 6, van a masa. Las salidas QA (patilla 14), QB (13), QC (12) y QD (11) van cada una a una resistencia de 1 kΩ y a un LED con el cátodo a masa: bit 0, bit 1, bit 2 y bit 3. La patilla 15 (RCO) queda sin usar. La 16 (VCC) va a +5 V con un condensador de 100 nF a masa, y la 8 (GND), a masa.](figures/04-hc161-counter.svg "Contador de 4 bits con un 74HC161")

Las entradas A–D, a masa aunque no se usen (capítulo 2). Cada LED con 1 kΩ lleva unos 2–2,4 mA, dentro de los ±4 mA con que TI caracteriza las salidas.

**Con el 555** (RA = 10 kΩ, RB = 68 kΩ, C = 10 µF): patillas 4 y 8 a 5 V, 1 a masa, RA entre 8 y 7, RB entre 7 y 6, 2 y 6 unidas, C de 6 a masa, 100 nF de 5 a masa y la salida (3) al CLK. Usa la versión CMOS, el TLC555 (misma fórmula; su salida alta pasa de 4,1 V con 1 mA a 5 V, hoja SLFS043K, tabla 5.6): la del NE555 bipolar solo está garantizada por encima de 2,75 V (con 100 mA; 3,3 V típicos, SLFS022K), por debajo de la V_IH de un 74HC a 5 V. Si solo tienes un NE555, pasa su salida por un inversor del 74HC14. En 60 s cronometrados deberías ver entre 49 y 74 avances (el cálculo de arriba con un electrolítico del ±20 %); tras el 15 vuelve al 0.

**Con pulsador y antirrebote**, el del capítulo 14 de *Circuitos* con un Schmitt detrás:

![Esquema eléctrico del antirrebote: +5 V pasa por una resistencia de 10 kΩ hasta un nodo; del nodo a masa hay un pulsador y, en paralelo, un condensador de 1 µF. El nodo va a la patilla 1 (1A) de un inversor Schmitt del 74HC14, y su salida, la patilla 2 (1Y), va al CLK del 74HC161.](figures/04-rc-debounce-hc14.svg "Antirrebote RC con un Schmitt detrás")

Al pulsar, el condensador se descarga casi al instante y el 74HC14, que invierte, da un flanco de subida: un avance. Un rebote de medio milisegundo apenas lo recarga, y al soltar tarda unos milisegundos en cruzar V_T+ (umbrales a 4,5 V):

```python
tau = 10e3 * 1e-6
print(round(4.5 * (1 - math.exp(-0.5e-3 / tau)), 2), "V")  # => 0.22 V
print([round(tau * math.log(4.5 / (4.5 - vtp)) * 1e3, 1) for vtp in (1.55, 2.5, 3.13)])  # => [4.2, 8.1, 11.9]
```

0,22 V, lejos de V_T+ (1,55 V como poco): el Schmitt no se entera. Al soltar, la salida baja de 4 a 12 ms después según el chip. Un número por pulsación.

## Avería

Alguien conecta el pulsador (a 5 V, con *pull-down* de 10 kΩ) directamente al CLK del 74HC161. Cada pulsación avanza dos, tres o cinco números, y a veces uno más al soltar. El multímetro marca 0 V en reposo y 5 V pulsado.

<details class="ej" markdown="1">
<summary>¿Qué pasa, por qué el multímetro no lo ve y cómo lo arreglas?</summary>

El **rebote**: cada reapertura y cierre de los contactos es un flanco de subida en CLK (la simulación de arriba da cuatro por pulsación), y si el contacto rebota al soltar, uno más. El multímetro no lo ve porque se refresca unas pocas veces por segundo; el analizador lógico, con disparo en el flanco, enseñaría la ráfaga (capítulo 19). Además, un flanco sucio que pasa despacio por la zona prohibida puede conmutar varias veces una entrada sin histéresis (capítulo 2).

El arreglo tiene dos piezas: el **RC**, que no puede seguir los rebotes, y el **Schmitt**, que convierte su rampa lenta en un flanco limpio, como en «En la mesa». Con microcontrolador, el antirrebote por software del capítulo 5.
</details>

## Resumen

- El biestable D por flanco (74HC74) captura D en el flanco de subida. Exige D estable **t_su** antes y **t_h** después del flanco (20 ns y 0 ns a 4,5 V), y su salida cambia **t_CQ** después (hasta 35 ns).
- La frecuencia máxima síncrona es 1/(t_CQ + ruta crítica + t_su), con margen para el *skew*.
- Si D cambia en la ventana, el biestable puede quedar **metaestable** un tiempo impredecible; no se elimina, se le da tiempo.
- Toda señal externa se **sincroniza con dos biestables** antes de usarla. El ATmega328P lo hace en cada pin de entrada.
- Un contador **asíncrono** pasa por estados intermedios; uno **síncrono** (74HC161) cambia todos los bits a la vez.
- El **74HC595** desplaza bits en serie y los muestra en paralelo de golpe con su *latch* (RCLK).
- Un reloj RC con 74HC14 varía un factor cinco entre chips; un 555 depende de sus componentes; un **cristal** se mide en ppm (20 ppm = 1,7 s al día).
- Un pulsador como reloj cuenta cada **rebote**: hace falta RC + Schmitt, o antirrebote por software.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el segundo biestable de un sincronizador no se queda también metaestable, si su entrada viene de uno que puede estarlo?</summary>

Puede, pero solo si el primero *sigue* indeciso un periodo de reloj después, y esa probabilidad cae como e^(−t/τ) con decenas de τ por periodo. El sincronizador no hace imposible el fallo; lo hace tan improbable que en la práctica no ocurre. Con relojes muy rápidos se ponen tres.
</details>

<details class="ej" markdown="1">
<summary>2. Un circuito síncrono con 74HC74 tiene una ruta crítica de un 74HC00 y un 74HC08 en serie entre dos biestables. ¿Cuál es su frecuencia máxima garantizada a 4,5 V y 25 °C, y cuál hasta 85 °C?</summary>

Con los máximos de las hojas: t_CQ 35 ns (44 ns a 85 °C), NAND 18 ns (23), AND 20 ns (25), t_su 20 ns (25):

```python
a25 = 35 + 18 + 20 + 20
a85 = 44 + 23 + 25 + 25
print(a25, round(1e3 / a25, 1), a85, round(1e3 / a85, 1))  # => 93 10.8 117 8.5
```

10,8 MHz a 25 °C y 8,5 MHz hasta 85 °C. Se diseña con la segunda: lo que funciona en tu mesa a 10 MHz puede fallar en una caja al sol.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas un diseño en el que una señal de 8 bits llega de un chip con su propio reloj y se captura con un registro de 8 biestables en el reloj del microcontrolador. De vez en cuando aparece un valor que el otro chip nunca envió. ¿Por qué, y cómo lo arreglarías?</summary>

Cada biestable muestrea su bit por su cuenta. Si el flanco cae mientras los bits cambian (con relojes independientes, alguna vez caerá), unos capturan el valor viejo y otros el nuevo: de 0111 1111 a 1000 0000 puede salir 1111 1111. Sincronizar cada bit no lo arregla.

Soluciones: (1) una señal de «dato válido» que cambie con el dato ya quieto, sincronizada con dos biestables, y capturar cuando ella lo diga; (2) si es un contador, enviarlo en **código Gray** (un bit por paso: sale el valor viejo o el nuevo, nunca uno inventado; capítulo 5); (3) un protocolo serie (capítulos 20–22).
</details>
