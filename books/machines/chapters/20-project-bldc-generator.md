# Proyecto de mesa: un brushless de dron como generador

En este proyecto vas a montar una central eléctrica de juguete en la mesa: un **motor de continua** de 12 V hace de turbina y mueve, a través de un acoplamiento, un **motor brushless de dron** que hace de alternador. Sus tres fases se rectifican con un **puente trifásico de diodos** y alimentan una resistencia de carga. Es la cadena de un aerogenerador de imanes permanentes del capítulo 18, a 7 V y 4 W: la velocidad la fija el equilibrio entre el par que da el «motor primario» y el que pide la carga, la tensión cae al cargar, y la frecuencia eléctrica te dice la velocidad sin tacómetro. Al final, el ATmega mide esa velocidad con la captura de entrada del Timer1.

Repasa el alternador y su frecuencia (capítulo 17), las máquinas de imanes, la constante Kv y la forma de la fuerza contraelectromotriz (capítulo 18), y la máquina de continua (capítulo 12). De otros libros: el modelo del motor de continua (capítulo 9 de *Electrónica de potencia*), la fuerza contraelectromotriz de un brushless (capítulo 25 de ese libro), el rectificador con condensador (capítulos 25 de *Circuitos* y 27 de *Electrónica de potencia*) y la captura de entrada de los temporizadores (capítulo 14 de *Electrónica digital*).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: calcula tú cada valor esperado antes de medirlo, con los datos de las hojas, y compara después. Si una medida no cuadra, el cálculo y la medida juntos dicen dónde está el problema.

    **Seguridad**: todo sale de una **fuente de laboratorio limitada en corriente** (12 V y 2 A; nunca más de 24 V, el máximo de la hoja del motor de continua). La tensión que genera el brushless está calculada: unos 7,5 V en vacío a 12 V, y no más de unos 17 V aunque subieras la fuente a 24 V; siempre por debajo de 24 V. Lo peligroso aquí es **lo que gira**: a 7000 rpm, un acoplamiento mal apretado o una pieza suelta sale despedida. Atornilla los dos motores a una base rígida, comprueba la alineación a mano antes de dar tensión, tapa el conjunto con una cubierta (una caja de plástico transparente o una chapa doblada), no pongas **nunca** una hélice en el brushless, usa gafas y no acerques los dedos ni el pelo mientras gira. La resistencia de carga se calienta (casi 4 W): móntala al aire, lejos de los cables. Y desconectar la carga con el motor girando hace subir la tensión al valor de vacío: está calculado y es bajo, pero el condensador tiene que aguantarlo (25 V).

## Lo que necesitas

- **Motor de continua Mabuchi RS-385PH-2465** (escobillas de carbón, imanes de ferrita). Su hoja, en la web del fabricante, da a 12 V nominales (de 8 a 24 V de funcionamiento): 8000 rpm y 0,15 A en vacío; en el punto de máximo rendimiento, 6840 rpm, 0,86 A y 9,64 mN·m (6,91 W); y con el rotor bloqueado, 66,5 mN·m y 5,08 A.
- **Brushless T-Motor MN2212 V2.0 de 920 Kv**. Su hoja, en la tienda del fabricante, da: configuración 9N12P (9 ranuras y 12 polos, es decir, 6 pares), resistencia interna de 142 mΩ, corriente en vacío de 0,5 A a 10 V, eje de 4 mm y 54 g sin cables. No da su inductancia: el proyecto supone 20 µH por fase y la etapa 2 te enseña a comprobar si importa.
- Un **acoplamiento flexible** de aluminio (de los de mordaza o de muelle) con los diámetros de los dos ejes; mide el del RS-385 con el calibre. Dos soportes para los motores y una base rígida (un listón de madera dura o un perfil de aluminio), y una **cubierta** que tape las piezas que giran.
- **Seis diodos Schottky SS34** (3 A, 40 V) para el puente; un **condensador electrolítico de 470 µF y 25 V**; una resistencia de **1 kΩ y ½ W** de descarga, siempre conectada; una resistencia de carga de **10 Ω y 10 W** (de hilo bobinado, con aletas o cerámica) y un interruptor para conectarla.
- **Fuente de laboratorio** de 0 a 24 V con límite de corriente, **multímetro**, **osciloscopio** de dos canales con sondas ×10 y, para la etapa 5, la placa con el **ATmega328P**, una resistencia de **22 kΩ** y un diodo zener de **4,7 V**.

El montaje completo, en bloques:

![Diagrama de bloques del proyecto. A la izquierda, la fuente de laboratorio de 12 V limitada a 2 A alimenta el motor de continua Mabuchi RS-385PH-2465. Su eje va, por el acoplamiento flexible, al eje del brushless T-Motor MN2212 de 920 Kv, que tiene 6 pares de polos; los dos motores y el acoplamiento están bajo una cubierta. Las tres fases A, B y C del brushless llegan al puente de seis diodos Schottky SS34, cuya salida de continua tiene el condensador de 470 µF, la resistencia de descarga de 1 kΩ y, a través de un interruptor, la carga de 10 Ω. Desde la fase A, una resistencia de 22 kΩ y un zener de 4,7 V llevan la señal a la entrada de captura ICP1 (PB0) del ATmega328P, cuya masa es el negativo del puente; el ATmega envía la velocidad al PC por la UART.](figures/20-test-bench.svg "La central de juguete: motor primario, generador de imanes, rectificador, carga y medida de velocidad")

## Las medidas esperadas

Todos los valores son calculados o simulados (los cálculos y la simulación están en la solución), no medidos. Los márgenes vienen de que los parámetros de los dos motores se deducen de unos pocos datos de sus hojas, de las tolerancias de fabricación y de que el rozamiento real del acoplamiento y la alineación no está en ningún modelo.

| Medida | Valor esperado | Margen razonable | Dónde |
|---|---|---|---|
| Resistencia del RS-385 entre bornes | 2,36 Ω | ±20 %, más la de las escobillas | Etapa 1 |
| Corriente del RS-385 en vacío, solo, a 12 V | 0,15 A | de 0,1 a 0,25 A | Etapa 1 |
| Resistencia entre dos fases del MN2212 | 142 mΩ | difícil con un multímetro: ver la etapa 2 | Etapa 2 |
| Velocidad con el brushless en vacío, a 12 V | 7385 rpm | ±10 % | Etapa 2 |
| Frecuencia eléctrica en una fase | 738 Hz | ±10 %, como la velocidad | Etapa 2 |
| Tensión entre dos fases en vacío | 8,0 V de pico, 5,7 V eficaces | ±10 % | Etapa 2 |
| Corriente del RS-385 moviendo el brushless en vacío | 0,53 A | de 0,4 a 0,7 A | Etapa 2 |
| Tensión rectificada sin carga (solo los 1 kΩ) | 7,5 V | ±10 % | Etapa 3 |
| Con 10 Ω: velocidad | 6675 rpm (668 Hz) | ±10 % | Etapa 4 |
| Con 10 Ω: tensión en la carga | 6,13 V | ±10 % | Etapa 4 |
| Con 10 Ω: rizado de la tensión en la carga | 78 mV de pico a pico a 4 kHz | de 50 a 150 mV | Etapa 4 |
| Con 10 Ω: potencia en la carga | 3,75 W | ±20 % | Etapa 4 |
| Con 10 Ω: corriente de la fuente | 0,97 A (11,6 W) | ±15 % | Etapa 4 |
| Rendimiento del conjunto | 32 % | de 25 a 40 % | Etapa 4 |
| ATmega, con 668 Hz en ICP1 | 2992 ticks de 0,5 µs, 6684 rpm | exacto: lo da el cristal | Etapa 5 |
| Peor caso: fuente a 24 V, sin carga | unos 17 V | — | Solución |

## Etapa 1: el motor primario

Antes de acoplar nada, caracteriza el RS-385 solo, sujeto a su soporte y sin nada en el eje.

1. Mide su resistencia entre bornes con el multímetro, girando el eje a mano entre medidas y quedándote con la más baja: las escobillas pasan de una delga a otra del colector y la resistencia cambia con la posición. Esperas unos 2,36 Ω.
2. Aliméntalo a 12 V con el límite de corriente a 2 A (el arranque pide más de lo que la fuente da: limitará un instante y el motor arrancará igual). Mide la corriente en vacío: 0,15 A según la hoja.
3. Con esos dos números, calcula la constante del motor como en la solución: `k = (V − R·I0)/ω0`.

<details class="ej" markdown="1">
<summary>Pista: por qué la resistencia no sale en la hoja</summary>

La hoja de Mabuchi da la corriente con el rotor bloqueado (5,08 A a 12 V), y con el rotor parado no hay fuerza contraelectromotriz: toda la tensión cae en la resistencia del inducido y las escobillas, `12/5,08 = 2,36 Ω`. Es la forma de sacar la resistencia de cualquier motor de escobillas con una fuente y un amperímetro, sin bloquear el motor mucho tiempo (se calienta deprisa). La resistencia de las escobillas no es lineal: con la poca corriente del multímetro, la medida suele salir algo mayor que la deducida a 5 A.
</details>

## Etapa 2: el generador en vacío

Acopla los dos motores, comprueba a mano que el conjunto gira suave, sin puntos duros (si no, la alineación está mal y el acoplamiento empuja los rodamientos), y pon la cubierta. Los tres cables del brushless, sueltos y aislados, salvo dos (A y B) que van al osciloscopio con una sonda ×10, con su pinza de masa en B.

1. Antes de girar, intenta medir la resistencia entre dos fases. Con 142 mΩ, la resistencia de las puntas del multímetro (unos 0,1 a 0,3 Ω) es del mismo orden: júntalas, anota lo que marcan y réstalo. Si quieres un valor fiable, haz pasar 1 A de la fuente entre las dos fases y mide la caída con el multímetro: esperas 0,142 V.
2. Para comprobar la inductancia supuesta, usa el método del capítulo 18 con el generador de funciones a 1 kHz y una resistencia de 1 Ω en serie: con 2 × 20 µH, la reactancia de dos fases son 0,25 Ω. Si mides algo del mismo orden, el modelo vale: con la corriente del proyecto, la caída en la inductancia es pequeña frente a la de los diodos (lo verás en la solución).
3. Da 12 V a la fuente. En el osciloscopio, una senoide de unos 738 Hz y 8,0 V de pico. Mide también la corriente de la fuente: unos 0,53 A, más que los 0,15 A del motor solo, porque el brushless frena aunque no entregue corriente (rodamientos y pérdidas en el hierro de su estátor a 738 Hz).
4. Calcula la velocidad a partir de la frecuencia (`n = 60·f/p`, con p = 6) y comprueba la Kv: la tensión de pico entre fases por cada mil rpm.

<details class="ej" markdown="1">
<summary>Pista: el multímetro en alterna a 738 Hz</summary>

Muchos multímetros solo garantizan la medida de alterna hasta unos cientos de hercios (mira la especificación de tu modelo: suele estar en la tabla de precisión de tensión alterna). A 738 Hz, uno barato puede marcar menos de lo que hay. El osciloscopio no tiene ese problema: mide el pico y calcula el eficaz como pico/√2, que vale porque la tensión es casi senoidal. Para tensiones continuas, más adelante, el multímetro sí es la referencia.
</details>

<details class="ej" markdown="1">
<summary>Pista: de dónde sale el par de arrastre del brushless</summary>

La hoja da 0,5 A en vacío a 10 V: es la corriente que el brushless consume como motor para vencer sus propias pérdidas mecánicas y magnéticas a casi 9000 rpm. Multiplicada por su constante de par (`60/(2π·920)` = 10,4 mN·m/A), son unos 5,2 mN·m. El proyecto supone ese par constante; en realidad las pérdidas en el hierro crecen con la frecuencia, así que a 7000 rpm el arrastre será algo menor. Si la corriente de la fuente con el brushless en vacío te sale menor de 0,53 A, este es el sospechoso principal.
</details>

## Etapa 3: el rectificador

Apaga la fuente y espera a que el conjunto se pare. Monta el puente de seis SS34 (tres ánodos a las fases y los cátodos juntos a la salida positiva; tres cátodos a las fases y los ánodos juntos a la salida negativa), el condensador de 470 µF (¡polaridad!) y la resistencia de descarga de 1 kΩ, sin la carga.

![Esquema eléctrico del generador y el rectificador. El brushless se representa como tres fuentes senoidales en estrella, A, B y C, cada una con su resistencia de 71 mΩ y su inductancia de 20 µH en serie. Cada fase va al punto medio de una rama del puente de diodos: arriba, D1, D2 y D3 con los cátodos unidos al positivo de continua; abajo, D4, D5 y D6 con los ánodos unidos al negativo. Entre positivo y negativo, el condensador de 470 µF, la resistencia de descarga de 1 kΩ y, a través de un interruptor, la carga de 10 Ω.](figures/20-rectifier.svg "El generador como tres fuentes en estrella y el puente de seis diodos que lo rectifica")

1. Da 12 V. La tensión continua debería subir a unos 7,5 V: casi el pico de la tensión entre fases (8,0 V) menos la caída de dos diodos, porque con la poca corriente de los 1 kΩ el condensador se carga hasta cerca del pico.
2. Mira la tensión del condensador con el osciloscopio en alterna: un rizado de unos pocos milivoltios.
3. Con la otra sonda, mira la tensión de la fase A respecto al negativo del puente: una onda recortada entre unos −0,2 V y unos 7,7 V. Esa es la señal que el ATmega leerá en la etapa 5.

## Etapa 4: la carga

Cierra el interruptor de la carga de 10 Ω con todo girando. El motor primario se queja un poco (lo oirás bajar de vueltas) y la corriente de la fuente sube.

1. Mide la tensión en la carga con el multímetro en continua: unos 6,13 V. La potencia, `V²/R`, unos 3,75 W.
2. Mide la frecuencia de una fase con el osciloscopio: unos 668 Hz, es decir, 6675 rpm. La carga ha frenado el conjunto un 10 %.
3. Mide la corriente de la fuente (0,97 A) y calcula el rendimiento del conjunto: la potencia en la carga dividida por la que entrega la fuente.
4. Mira el rizado de la tensión de la carga en alterna: unos 78 mV de pico a pico, a seis veces la frecuencia eléctrica (unos 4 kHz).

<details class="ej" markdown="1">
<summary>Pista: dónde se va el 68 % de la potencia</summary>

Haz el balance tú antes de mirar la solución. En el motor primario se pierde `R·I²` en su resistencia (con casi 1 A y 2,36 Ω, más de 2 W) y su propio rozamiento; el brushless pierde su par de arrastre por la velocidad, `R·I²` en sus fases (poco: 71 mΩ por fase) y el puente pierde dos caídas de diodo por la corriente de continua. Compara cada término con los 3,75 W útiles: el mayor no está en el generador.
</details>

## Etapa 5: la velocidad con el ATmega

La frecuencia de una fase es la velocidad del generador multiplicada por sus 6 pares de polos, así que medir su periodo es medir la velocidad. La señal de la fase A (respecto al negativo del puente, que es también la masa del ATmega) pasa por la resistencia de 22 kΩ y el zener de 4,7 V a masa, que la recorta a una onda cuadrada de 0 a 4,7 V, y entra en **ICP1** (PB0), la entrada de captura del Timer1. En cada flanco de subida, el temporizador copia su cuenta en `ICR1` y salta una interrupción; la diferencia entre dos capturas es el periodo, en ticks de 0,5 µs con el preescalado de 8.

En el banco de pruebas de simavr no hay generador, así que el programa hace de generador con el Timer0: conmuta PD6 a 668,4 Hz (la frecuencia esperada con la carga) y un cable de la directiva `puente` la lleva a PB0. Primero, el `uart.h` de siempre:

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
// puente: PD6 -> PB0
// Velocidad del generador a partir del periodo de una fase: captura de entrada del Timer1 (ICP1).
// En el banco, el Timer0 hace de generador: conmuta PD6 a 668 Hz, como la fase A a unas 6680 rpm.
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include "uart.h"

#define PARES 6UL
#define F_TIMER1 2000000UL                 // 16 MHz / 8
#define MEDIDAS 8

static volatile uint16_t anterior, periodos[MEDIDAS];
static volatile uint8_t n;

ISR(TIMER1_CAPT_vect) {
    uint16_t ahora = ICR1;
    if (n > 0 && n <= MEDIDAS) periodos[n - 1] = ahora - anterior;   // resta módulo 2^16
    anterior = ahora;
    if (n <= MEDIDAS) n++;
}

int main(void) {
    uart_iniciar();
    DDRD |= _BV(PD6);                        // el «generador» del banco
    OCR0A = 186;                             // 16 MHz / (2 · 64 · 187) = 668,4 Hz
    TCCR0A = _BV(COM0A0) | _BV(WGM01);       // CTC, conmuta OC0A en cada coincidencia
    TCCR0B = _BV(CS01) | _BV(CS00);          // preescalado de 64
    TCCR1B = _BV(ICNC1) | _BV(ICES1) | _BV(CS11);   // filtro de ruido, flanco de subida, /8
    TIMSK1 = _BV(ICIE1);
    sei();
    while (n <= MEDIDAS) {}
    cli();
    uint32_t suma = 0;
    for (uint8_t k = 0; k < MEDIDAS; k++) suma += periodos[k];
    uint32_t ticks = (suma + MEDIDAS / 2) / MEDIDAS;
    printf("periodo: %lu ticks de 0,5 us\n", ticks);  // => periodo: 2992 ticks de 0,5 us
    printf("frecuencia: %lu Hz\n", (F_TIMER1 + ticks / 2) / ticks);  // => frecuencia: 668 Hz
    printf("velocidad: %lu rpm\n", 60UL * F_TIMER1 / (PARES * ticks));  // => velocidad: 6684 rpm
    sleep_mode();
}
```

En la mesa, quita las tres líneas del Timer0 y el `DDRD` (la señal viene del zener) y haz que el programa repita la medida cada medio segundo. Comprueba que la velocidad que imprime coincide con la que calculas a mano desde la frecuencia del osciloscopio, y mira cómo baja al conectar la carga.

<details class="ej" markdown="1">
<summary>Pista: por qué la resta funciona aunque el Timer1 desborde</summary>

El Timer1 cuenta de 0 a 65.535 y vuelve a empezar, unas 30 veces por segundo con 2 MHz. Si entre dos capturas ha desbordado, `ahora` es menor que `anterior`, pero la resta en `uint16_t` se hace módulo 2¹⁶ y da el número correcto de ticks, siempre que el periodo sea menor que 65.536 ticks (32,8 ms, es decir, por encima de 30 Hz o 305 rpm). Por debajo, harían falta un contador de desbordamientos o un preescalado mayor. Es el mismo razonamiento que el de la máscara del ángulo eléctrico del capítulo 18.
</details>

## Avería

Un compañero monta el proyecto y te enseña sus medidas con la carga de 10 Ω conectada: la tensión de continua en la carga es de **5,8 V**, apenas algo menos de lo esperado, la velocidad es de unas 6740 rpm, pero el rizado de la carga es de **0,6 V de pico a pico** y su frecuencia, en el osciloscopio, de **1,37 kHz**. La resistencia de carga se calienta igual que en tu montaje.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Un puente trifásico sano da un rizado a **seis** veces la frecuencia eléctrica: 6 × 674 Hz serían unos 4 kHz, con unos 80 mV. Un rizado a **dos** veces la frecuencia eléctrica (2 × 674 = 1348 Hz, lo que se mide), y ocho veces mayor, es el de un rectificador **monofásico** de onda completa: solo están trabajando dos fases. Falta una fase entera: un cable de una fase suelto o mal soldado en el conector del brushless, una pista cortada o un diodo de esa rama abierto, aunque en este último caso la rama perdería solo medio ciclo y el rizado tendría otra forma.

La simulación con la fase C abierta (en la solución) da 5,83 V, 0,60 V de rizado a 1368 Hz y 6739 rpm: el conjunto gira algo más deprisa porque el generador entrega algo menos de potencia. La tensión media apenas cambia, por eso el multímetro en continua no delata la avería: la dice el rizado. Para encontrarla, con el conjunto girando y la carga quitada, mide en el osciloscopio las tres tensiones entre fases (A-B, B-C y C-A): la que incluye la fase rota se verá bien antes del puente si el fallo está en el puente, y no se verá si el fallo está en el cable. Después, sin tensión, mide continuidad desde cada fase del motor hasta su rama del puente.
</details>

## Para ir más allá

- Cambia la carga por 4,7 Ω (calcula antes su potencia: unos 6 W). La solución predice 6099 rpm, 5,33 V y un rendimiento algo mayor, del 38 %. ¿Por qué sube el rendimiento si el motor primario va más cargado?
- Busca la carga que saca la máxima potencia del generador probando varias resistencias, y compárala con la resistencia interna equivalente del conjunto. Es el problema del seguimiento del punto de máxima potencia de un aerogenerador, el mismo que el del cargador solar del capítulo 28 de *Electrónica de potencia*.
- Sustituye la resistencia por el buck de *Electrónica de potencia* para cargar una batería a tensión constante: con la velocidad variable del «viento» (cambia la tensión de la fuente entre 8 y 14 V), el generador da una tensión variable que el convertidor tiene que adaptar.
- Usa el brushless como motor con el ESC de un dron y el RS-385 como generador, con una carga en sus bornes: es el mismo montaje al revés, y la tensión del RS-385 te dice su velocidad (`k·ω`).

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué sale cada valor</summary>

### El motor primario

De la hoja de Mabuchi: la resistencia sale del rotor bloqueado y la constante, de la velocidad en vacío descontando la caída en la resistencia. El rozamiento propio es la corriente en vacío por la constante. Los otros dos puntos de la hoja sirven para comprobar el modelo:

```python
import math

V_HOJA, N0, I0 = 12.0, 8000, 0.15
R_DC = V_HOJA / 5.08
W0 = N0 * 2 * math.pi / 60
K_DC = (V_HOJA - R_DC * I0) / W0                  # V·s/rad = N·m/A
T_F = K_DC * I0
print(round(R_DC, 3), round(K_DC, 6), round(T_F * 1000, 3))  # => 2.362 0.013901 2.085
print(round(K_DC * (5.08 - I0) * 1000, 1), "mN·m de par de arranque (hoja: 66,5)")  # => 68.5 mN·m de par de arranque (hoja: 66,5)
w_rend = (V_HOJA - R_DC * 0.86) / K_DC
print(round(w_rend * 60 / (2 * math.pi)), "rpm con 0,86 A (hoja: 6840)")  # => 6848 rpm con 0,86 A (hoja: 6840)
```

El modelo reproduce la hoja con un error del 3 % en el par de arranque y de 8 rpm en el punto de máximo rendimiento: suficiente.

### El generador

La Kv son rpm por voltio; su inversa en el SI es la tensión de pico entre fases por rad/s (capítulo 18), que dividida por √3 es la de una fase respecto al neutro. Con 142 mΩ entre fases, cada fase tiene 71 mΩ. El par de arrastre sale de la corriente en vacío de la hoja:

```python
P_PARES = 6
KE = 60 / (2 * math.pi * 920)                     # V de pico entre fases por rad/s
KE_FASE = KE / math.sqrt(3)
R_FASE, L_FASE = 0.142 / 2, 20e-6
T_G0 = 0.5 * KE
print(round(KE, 6), round(KE_FASE, 6), round(T_G0 * 1000, 2))  # => 0.01038 0.005993 5.19
```

En vacío, el motor primario tiene que vencer su rozamiento y el arrastre del brushless:

```python
i_vacio = I0 + T_G0 / K_DC
w_vacio = (12 - R_DC * i_vacio) / K_DC
n_vacio = w_vacio * 60 / (2 * math.pi)
v_pico = KE * w_vacio
print(round(i_vacio, 3), round(n_vacio), round(n_vacio * P_PARES / 60))  # => 0.523 7394 739
print(round(v_pico, 2), round(v_pico / math.sqrt(2), 2))  # => 8.04 5.68
```

7394 rpm, 739 Hz y 8,0 V de pico entre fases (5,7 V eficaces). La simulación de más abajo, con la resistencia de descarga, da 7385 rpm.

### El punto de trabajo con carga

El puente de seis diodos sin condensador daría una tensión media de `3/π` veces el pico de la tensión entre fases; con el condensador y una carga pequeña, algo más, y con carga, algo menos por las caídas: dos diodos en serie (el modelo DSS34 del libro), dos resistencias de fase y la **conmutación** de la corriente entre fases, que no es instantánea por la inductancia y resta `(3/π)·ωe·L·I`. El par que pide el generador es la potencia que sale de sus fuerzas electromotrices dividida por la velocidad, más su arrastre. La velocidad de equilibrio es la que iguala ese par al que da el motor primario:

```python
VT = 0.02585

def v_diodo(i):
    return 1.1 * VT * math.log(i / 5e-6) + 0.025 * i     # el modelo DSS34 del libro

def v_continua(w, r_carga):
    v = 3 / math.pi * KE * w
    for _ in range(50):
        i = v / r_carga
        v = (3 / math.pi * KE * w - 3 / math.pi * P_PARES * w * L_FASE * i
             - 2 * R_FASE * i - 2 * v_diodo(i))
    return v

def par_generador(w, r_carga):
    v = v_continua(w, r_carga)
    i = v / r_carga
    return (v + 2 * v_diodo(i) + 2 * R_FASE * i) * i / w + T_G0

def par_motor(w, v_fuente=12.0):
    return K_DC * (v_fuente - K_DC * w) / R_DC - T_F

def punto(r_carga, v_fuente=12.0):
    lo, hi = 1.0, 2000.0
    for _ in range(60):
        w = (lo + hi) / 2
        lo, hi = (w, hi) if par_motor(w, v_fuente) > par_generador(w, r_carga) else (lo, w)
    v = v_continua(w, r_carga)
    i_motor = (v_fuente - K_DC * w) / R_DC
    rend = v * v / r_carga / (v_fuente * i_motor)
    return round(w * 60 / (2 * math.pi)), round(v, 2), round(i_motor, 3), round(rend * 100, 1)

print(punto(10))  # => (6692, 6.11, 0.956, 32.6)
print(punto(4.7))  # => (6099, 5.33, 1.321, 38.1)
w10 = 6692 * 2 * math.pi / 60
print(round(3 / math.pi * P_PARES * w10 * L_FASE * 0.611, 3), "V de conmutación")  # => 0.049 V de conmutación
```

Con 10 Ω, 6692 rpm, 6,11 V y 0,96 A de la fuente: un rendimiento del 33 %. La caída por la inductancia supuesta es de 49 mV, frente a 0,7 V de los dos diodos: aunque la inductancia real fuera el doble o la mitad, el resultado casi no cambiaría. La conmutación pesa poco porque la frecuencia y la corriente son bajas; en un aerogenerador de verdad no.

![Gráfica de par frente a velocidad. La recta del motor primario a 12 V baja desde unos 68 mN·m con el eje parado hasta cero a casi 8000 rpm. La curva del par que pide el generador con 10 Ω de carga, más su arrastre, sube con la velocidad desde unos 5 mN·m. Las dos se cruzan en el punto de trabajo, a unas 6690 rpm y unos 11 mN·m. Las curvas del generador empiezan en 1000 rpm. Una tercera curva, con 4,7 Ω, sube más deprisa y corta la recta antes, hacia 6100 rpm.](figures/20-operating-point.svg "El punto de trabajo: donde el par del motor primario iguala el que pide el generador cargado")

### La simulación

El modelo analítico simplifica el rectificador. La simulación en ngspice no: el motor de continua con su resistencia y su fuerza contraelectromotriz, la mecánica como un condensador cuya tensión es la velocidad (la inercia de 5·10⁻⁶ kg·m² es una suposición que solo afecta al transitorio), el ángulo eléctrico como la integral de `p·ω`, tres fuentes senoidales con su resistencia y su inductancia, el puente de seis DSS34, el condensador y las resistencias. El par del generador se calcula en cada instante como la potencia de sus tres fuerzas electromotrices dividida por la velocidad. Los modelos de los diodos son el bloque `potencia.lib` de *Electrónica de potencia*, idéntico:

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
RS-385PH-2465 a 12 V, MN2212 KV920 como generador, puente de Schottky y 10 ohmios
.include potencia.lib
.param kdc=0.013902 rdc=2.362 tf=2.085m tg0=5.19m kph=0.005993 jt=5u
* Motor de continua: resistencia y fuerza contraelectromotriz
Vs vs 0 12
Rdc vs m1 {rdc}
Bem m1 0 V=kdc*v(w)
* Mecánica: v(w) es la velocidad en rad/s; la capacidad es la inercia y las corrientes, pares
Cj w 0 {jt} IC=699
Btm 0 w I=-kdc*i(Vs)
Btf w 0 I=(tf+tg0)*tanh(v(w)/10)
Btg w 0 I=(v(ea,n)*i(Va)+v(eb,n)*i(Vb)+v(ec,n)*i(Vc))/max(v(w),1)
* Ángulo eléctrico: v(th) es la integral de p·w, con p = 6
Cth th 0 1 IC=0
Bth 0 th I=6*v(w)
* Generador: tres fem senoidales en estrella, 71 mohm y 20 uH por fase
Bea ea n V=kph*v(w)*sin(v(th))
Beb eb n V=kph*v(w)*sin(v(th)-2.0944)
Bec ec n V=kph*v(w)*sin(v(th)+2.0944)
Rn n 0 1meg
Ra ea a1 71m
La a1 a2 20u
Va a2 pa 0
Rb eb b1 71m
Lb b1 b2 20u
Vb b2 pb 0
Rc ec c1 71m
Lc c1 c2 20u
Vc c2 pc 0
* Puente de seis Schottky, condensador, resistencia de descarga y carga
D1 pa dc DSS34
D2 pb dc DSS34
D3 pc dc DSS34
D4 0 pa DSS34
D5 0 pb DSS34
D6 0 pc DSS34
Cf dc 0 470u IC=6.1
Rd dc 0 1k
Rl dc 0 10
.control
tran 5u 0.15 0 5u uic
meas tran wm avg v(w) from=0.1 to=0.15
meas tran vdc avg v(dc) from=0.1 to=0.15
meas tran rizado pp v(dc) from=0.1 to=0.15
meas tran im avg i(Vs) from=0.1 to=0.15
let rpm = wm * 60 / (2 * pi)
let fe = wm * 6 / (2 * pi)
let pcarga = vdc * vdc / 10
let imotor = -im
let pfuente = 12 * imotor
let rend = pcarga / pfuente
print rpm  $ => 6675
print fe  $ => 667,5 Hz
print vdc  $ => 6,126 V
print rizado  $ => 78 mV ±5 %
print imotor  $ => 0,966 A
print pcarga  $ => 3,753 W
print pfuente  $ => 11,59 W
print rend  $ => 0,324
.endc
.end
```

La simulación da 6675 rpm, 6,13 V, 3,75 W y un rendimiento del 32,4 %, a menos de un 0,3 % del cálculo analítico. Las velocidades iniciales del rotor y del condensador (las `IC`) se eligen cerca del equilibrio para que el transitorio dure poco: en 0,1 s ya está estable. Sin la carga (solo la resistencia de descarga):

```spice
RS-385PH-2465 a 12 V, MN2212 KV920 como generador, puente de Schottky sin carga
.include potencia.lib
.param kdc=0.013902 rdc=2.362 tf=2.085m tg0=5.19m kph=0.005993 jt=5u
Vs vs 0 12
Rdc vs m1 {rdc}
Bem m1 0 V=kdc*v(w)
Cj w 0 {jt} IC=773
Btm 0 w I=-kdc*i(Vs)
Btf w 0 I=(tf+tg0)*tanh(v(w)/10)
Btg w 0 I=(v(ea,n)*i(Va)+v(eb,n)*i(Vb)+v(ec,n)*i(Vc))/max(v(w),1)
Cth th 0 1 IC=0
Bth 0 th I=6*v(w)
Bea ea n V=kph*v(w)*sin(v(th))
Beb eb n V=kph*v(w)*sin(v(th)-2.0944)
Bec ec n V=kph*v(w)*sin(v(th)+2.0944)
Rn n 0 1meg
Ra ea a1 71m
La a1 a2 20u
Va a2 pa 0
Rb eb b1 71m
Lb b1 b2 20u
Vb b2 pb 0
Rc ec c1 71m
Lc c1 c2 20u
Vc c2 pc 0
D1 pa dc DSS34
D2 pb dc DSS34
D3 pc dc DSS34
D4 0 pa DSS34
D5 0 pb DSS34
D6 0 pc DSS34
Cf dc 0 470u IC=7.7
Rd dc 0 1k
.control
tran 5u 0.15 0 5u uic
meas tran wm avg v(w) from=0.1 to=0.15
meas tran vdc avg v(dc) from=0.1 to=0.15
meas tran im avg i(Vs) from=0.1 to=0.15
let rpm = wm * 60 / (2 * pi)
let imotor = -im
print rpm  $ => 7385
print vdc  $ => 7,51 V
print imotor  $ => 0,529 A
.endc
.end
```

7,51 V: casi el pico de la tensión entre fases a 7385 rpm (unos 8 V) menos dos diodos con la poca corriente de los 1 kΩ. Es la tensión que aparece en el condensador si se desconecta la carga con todo girando.

### El peor caso

Si alguien sube la fuente al máximo de la hoja del RS-385, 24 V, sin carga:

```python
w_24 = (24 - R_DC * i_vacio) / K_DC
print(round(w_24 * 60 / (2 * math.pi)), "rpm;", round(KE * w_24, 1), "V de pico entre fases")  # => 15638 rpm; 17.0 V de pico entre fases
```

Unos 17 V entre fases y algo menos en continua: por debajo de los 24 V que el libro se pone como límite y de los 25 V del condensador. Pero a 15.600 rpm el acoplamiento, los rodamientos y la cubierta están en otra liga: el proyecto se hace a 12 V.

### La avería

La misma simulación con la fase C abierta (su resistencia de 71 mΩ cambiada por 1 MΩ). El rizado se mide entre dos cruces sucesivos de la tensión media:

```spice
Generador con la fase C abierta y 10 ohmios de carga
.include potencia.lib
.param kdc=0.013902 rdc=2.362 tf=2.085m tg0=5.19m kph=0.005993 jt=5u
Vs vs 0 12
Rdc vs m1 {rdc}
Bem m1 0 V=kdc*v(w)
Cj w 0 {jt} IC=720
Btm 0 w I=-kdc*i(Vs)
Btf w 0 I=(tf+tg0)*tanh(v(w)/10)
Btg w 0 I=(v(ea,n)*i(Va)+v(eb,n)*i(Vb)+v(ec,n)*i(Vc))/max(v(w),1)
Cth th 0 1 IC=0
Bth 0 th I=6*v(w)
Bea ea n V=kph*v(w)*sin(v(th))
Beb eb n V=kph*v(w)*sin(v(th)-2.0944)
Bec ec n V=kph*v(w)*sin(v(th)+2.0944)
Rn n 0 1meg
Ra ea a1 71m
La a1 a2 20u
Va a2 pa 0
Rb eb b1 71m
Lb b1 b2 20u
Vb b2 pb 0
Rc ec c1 1meg
Lc c1 c2 20u
Vc c2 pc 0
D1 pa dc DSS34
D2 pb dc DSS34
D3 pc dc DSS34
D4 0 pa DSS34
D5 0 pb DSS34
D6 0 pc DSS34
Cf dc 0 470u IC=5
Rd dc 0 1k
Rl dc 0 10
.control
tran 5u 0.15 0 5u uic
meas tran wm avg v(w) from=0.1 to=0.15
meas tran vdc avg v(dc) from=0.1 to=0.15
meas tran rizado pp v(dc) from=0.1 to=0.15
meas tran t1 when v(dc)=vdc rise=10
meas tran t2 when v(dc)=vdc rise=20
let rpm = wm * 60 / (2 * pi)
let frizado = 10 / (t2 - t1)
print rpm  $ => 6739
print vdc  $ => 5,83 V
print rizado  $ => 0,60 V ±5 %
print frizado  $ => 1368 Hz
.endc
.end
```

### Detalles que merece la pena mirar

- **El rendimiento lo hunde el motor primario.** Con 0,97 A, el RS-385 pierde `2,36 · 0,97² ≈ 2,2 W` en su resistencia; su rozamiento y el arrastre del brushless a 700 rad/s se llevan otros 5 W (los 7,3 mN·m juntos por la velocidad). Los diodos, `2 · 0,35 V · 0,61 A ≈ 0,4 W`, y el cobre del brushless, casi nada. Por eso el rendimiento sube con 4,7 Ω: las pérdidas mecánicas, casi fijas, pesan menos frente a una potencia útil mayor.
- **La frecuencia es la medida fiable.** La tensión depende de la carga y de las caídas; la frecuencia solo de la velocidad y del número de pares de polos, y el cristal del ATmega la mide con una precisión mucho mayor que la de cualquier modelo de este proyecto. Es lo mismo que hace un variador sin encoder cuando estima la velocidad de un motor (capítulos 24 y 25).
- **La tensión cae con la carga, pero poco.** De 7,5 V en vacío a 6,1 V con 10 Ω: casi toda la caída es la de la velocidad (el motor primario frena un 10 %) y la de los diodos; la resistencia y la inductancia del generador pesan poco. En un generador grande, la inductancia de fase y la reacción de inducido mandan, como la reactancia síncrona del capítulo 17.
- **Los Schottky importan a 7 V.** Dos diodos de silicio normales, como los 1N4007, caerían 1,6 V o más en lugar de 0,7: un 15 % de la tensión de salida. A tensiones bajas, cada décima de voltio de un diodo es potencia perdida.
</details>
