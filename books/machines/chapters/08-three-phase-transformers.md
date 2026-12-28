# Transformadores trifásicos

El transformador de distribución del capítulo 7 se trató fase a fase, como si fueran tres monofásicos independientes. Para las pérdidas y la caída de tensión equilibradas, vale. Pero un transformador trifásico tiene dos cosas que tres monofásicos sueltos no explican: comparte un solo núcleo entre las tres fases, y sus devanados se pueden conectar en **estrella**, en **triángulo** o en **zigzag**, en cada lado por separado. La conexión decide cosas muy concretas: si hay neutro para las cargas de 230 V, qué le pasa al transformador cuando una de esas cargas va sola en una fase, adónde va el tercer armónico de la corriente magnetizante y cuánto **desfase** introduce el transformador entre sus tensiones de alta y de baja.

Este capítulo explica la nomenclatura que aparece en cualquier placa (**Dyn11**, Yzn11, Yyn0), la calcula con números complejos (capítulo 4) y la simula en ngspice, y termina con lo que hay que comprobar para poner dos transformadores en paralelo. La práctica genera un sistema trifásico de baja tensión con el ATmega para ver con el osciloscopio el desfase de 30° que está en el corazón de todo esto.

## Un núcleo para tres fases

La forma más directa de transformar un sistema trifásico es un **banco** de tres transformadores monofásicos, uno por fase. Se usa en potencias muy grandes (por transporte: un trifásico de cientos de megavoltamperios no cabe por una carretera) y donde se quiere tener una unidad de reserva barata. Pero hay una forma más ingeniosa de verlo. Junta los tres núcleos por una columna cada uno: por esa columna común pasa la suma de los tres flujos, y tres flujos senoidales iguales desfasados 120° **suman cero** (capítulo 4). La columna común sobra.

Quitándola y poniendo las tres columnas en un plano se llega al **núcleo de tres columnas**, el de casi todos los transformadores trifásicos de distribución: el flujo de cada columna vuelve por las otras dos. Ahorra hierro (y con él, pérdidas en vacío) frente a tres monofásicos de la misma potencia.

![Esquema de un núcleo trifásico de tres columnas visto de frente, con un devanado de alta y uno de baja en cada columna. Sobre la columna izquierda, los devanados de la fase A; sobre la central, los de la fase B; sobre la derecha, los de la fase C. El devanado de baja va dentro, junto a la columna, y el de alta, fuera. Encima de cada columna, el nombre de su flujo: ΦA, ΦB y ΦC, desfasados 120°. Una nota dice que ΦA + ΦB + ΦC = 0, así que el flujo de cada columna se cierra por las otras dos sin necesidad de una cuarta columna de retorno. La columna central tiene un camino magnético más corto hacia las otras dos.](figures/08-three-leg-core.svg "Núcleo de tres columnas: los tres flujos suman cero y cada uno vuelve por las otras dos columnas")

La geometría deja una pequeña asimetría: la columna central tiene un camino de vuelta más corto que las de los extremos, así que necesita menos fuerza magnetomotriz para el mismo flujo y su corriente de vacío es menor. En el ensayo de vacío de un transformador trifásico, las tres corrientes no salen iguales, y no es una avería.

La suma cero tiene otra consecuencia: un núcleo de tres columnas **no tiene camino de hierro para un flujo que sea igual en las tres columnas a la vez** (lo que se llama un flujo **homopolar**, de secuencia cero, la componente que el capítulo 4 presentaba entre las componentes simétricas). Un flujo así tendría que cerrarse por el aire y la cuba, con mucha reluctancia. Hay núcleos de cinco columnas, con dos columnas de retorno a los lados, que sí lo tienen. Esto importará enseguida.

## Estrella, triángulo y zigzag

En cada lado del transformador, los tres devanados de fase se pueden unir de tres formas:

- **Estrella (Y, y)**: un extremo de cada devanado a un punto común, el **neutro**, que se puede sacar a un borne (se escribe YN o yn). Cada devanado ve la tensión de fase, U/√3, y lleva la corriente de línea.
- **Triángulo (D, d)**: cada devanado entre dos líneas. Ve la tensión de línea entera y lleva la corriente de línea entre √3. No tiene neutro.
- **Zigzag (Z, z)**: cada fase partida en dos mitades sobre columnas distintas, unidas en serie y en estrella. Tiene neutro y reparte cada fase entre dos columnas; se usa en baja tensión con cargas muy desequilibradas y en transformadores de puesta a tierra.

La letra mayúscula es el lado de alta y la minúscula el de baja. En el transformador del capítulo 7, **Dyn11**: triángulo en 20 kV, estrella con neutro accesible en 400 V, y un desfase que indica el 11. Con triángulo en alta, cada devanado de alta ve 20 kV; con estrella en baja, cada devanado de baja ve 230,9 V. La relación de **espiras** no es la de las tensiones de línea:

```python
import math, cmath

U_at, U_bt = 20e3, 400.0
relacion_tensiones = U_at / U_bt
relacion_espiras = U_at / (U_bt / math.sqrt(3))    # devanado en triángulo / devanado en estrella
print(relacion_tensiones, round(relacion_espiras, 2))  # => 50.0 86.6
print(round(relacion_espiras / relacion_tensiones, 4))  # => 1.7321
```

La relación de espiras es √3 veces la de tensiones. Por eso, en un transformador trifásico, la **relación de transformación** de la placa se da siempre como cociente de tensiones de línea en vacío (20.000/400), no como cociente de espiras.

## El índice horario: el 11 de Dyn11

Mira qué pasa con la fase. En el lado de alta, cada devanado está conectado **entre dos líneas**, así que su tensión es una tensión de línea, adelantada 30° respecto a la de fase (capítulo 4). Su devanado de baja, en la misma columna, tiene la tensión en fase con él, pero en baja esa tensión es la **de fase** (estrella). El resultado: la tensión de fase de baja está desfasada 30° respecto a la tensión de fase de alta. Un transformador trifásico puede **girar** las tensiones, algo que un monofásico no hace (solo puede ponerlas en fase o en contrafase).

Como los desfases posibles con estas conexiones son múltiplos de 30°, se expresan como las **horas de un reloj**: se pone la tensión de fase de alta en las 12 y se mira a qué hora apunta la de baja. Cada hora son 30° de **retraso**. El 11 son 330° de retraso, es decir, **30° de adelanto**. Con fasores, para el Dyn11 (el devanado de baja de la fase a está en la misma columna que el devanado de alta conectado entre las líneas A y B):

```python
def tensiones(U, desfase=0.0):
    """Tensiones de fase de un sistema directo de valor eficaz U, con la fase a en desfase grados."""
    return [cmath.rect(U, math.radians(desfase - 120 * k)) for k in range(3)]

def indice_horario(V_alta, V_baja):
    """Hora del reloj: cuántos múltiplos de 30° se retrasa la baja respecto a la alta."""
    retraso = math.degrees(cmath.phase(V_alta) - cmath.phase(V_baja)) % 360
    return round(retraso / 30) % 12

VA, VB, VC = tensiones(U_at / math.sqrt(3))
V_dev_AB = VA - VB                       # el devanado de alta entre A y B
Va = V_dev_AB / relacion_espiras          # el de baja, en la misma columna: la fase a
print(round(abs(Va), 1), round(math.degrees(cmath.phase(Va)), 1))  # => 230.9 30.0
print(indice_horario(VA, Va))  # => 11
```

Con el devanado de alta conectado entre A y C, en lugar de entre A y B, el mismo transformador sería Dyn1 (30° de retraso). Y la letra no cambia: cambiar unos cables de sitio cambia el índice horario.

```python
Va_dyn1 = (VA - VC) / relacion_espiras
print(indice_horario(VA, Va_dyn1))  # => 1
print(indice_horario(VA, VA / 50), indice_horario(VA, -VA / 50))  # => 0 6
```

La última línea son las dos conexiones estrella-estrella más simples: Yy0 (en fase) y Yy6 (invertida). En Europa, la norma IEC 60076-1 recoge los grupos habituales, y en distribución los más frecuentes son **Dyn11** y, en transformadores pequeños de redes rurales, **Yzn11**.

![Dos diagramas fasoriales como esferas de reloj, uno al lado del otro. A la izquierda, el lado de alta en triángulo: las tres tensiones de fase VA, VB y VC, con VA apuntando a las 12, y la tensión del devanado VAB, adelantada 30° respecto a VA. A la derecha, el lado de baja en estrella: la tensión de fase Va, paralela a VAB, apunta a las 11 del reloj; Vb (a las 3) y Vc (a las 7) completan la estrella a 120°. Una flecha discontinua gris apunta a las 12, como referencia, y un rótulo marca los 30° que la separan de Va.](figures/08-dyn11-clock.svg "Dyn11: la tensión de fase de baja apunta a las 11 cuando la de alta apunta a las 12, 30° de adelanto")

¿Por qué importa un desfase de 30°, si una casa no se entera? Importa cuando dos sistemas se unen: dos transformadores en paralelo con índices distintos estarían cortocircuitando dos tensiones desfasadas (lo verás al final del capítulo), y una protección diferencial del transformador, que compara las corrientes de alta y de baja, tiene que compensar el desfase para no disparar sin motivo.

## Por qué la distribución usa Dyn

El triángulo en alta y la estrella con neutro en baja resuelven tres problemas a la vez.

**Primero, el neutro.** Las viviendas son cargas monofásicas de 230 V entre una fase y el neutro. La estrella de baja da ese neutro; los 400 V entre fases quedan para las cargas trifásicas.

**Segundo, las cargas desequilibradas.** Una carga conectada entre una fase y el neutro de baja hace circular corriente por un solo devanado de baja. Para que el transformador funcione, ese devanado necesita en su misma columna unos amperios-vuelta que lo compensen (capítulo 6). Con el **triángulo** en alta no hay problema: el devanado de alta de esa columna lleva la corriente reflejada, que entra por una línea de alta y sale por otra. La simulación con un banco de tres monofásicos Dyn11 de 400 kVA, sin carga en las fases a y b y con 2,5 Ω (92 A) entre la fase c y el neutro, en análisis de alterna a 50 Hz:

```spice
Banco Dyn11 con una carga monofasica en la fase c de baja
VA ha 0 ac 11547 0
VB hb 0 ac 11547 -120
VC hc 0 ac 11547 120
* Alta en triangulo: devanados entre ha-hb, hb-hc y hc-ha
LH1 ha x1 1000
RH1 x1 hb 8
LH2 hb x2 1000
RH2 x2 hc 8
LH3 hc x3 1000
RH3 x3 ha 8
* Baja en estrella con neutro
LL1 a1 n 0.1333
RL1 a1 a 1.08m
LL2 b1 n 0.1333
RL2 b1 b 1.08m
LL3 c1 n 0.1333
RL3 c1 c 1.08m
K1 LH1 LL1 0.9995
K2 LH2 LL2 0.9995
K3 LH3 LL3 0.9995
Vn n 0 0
Ra a n 1meg
Rb b n 1meg
Rc c n 2.5
.control
ac lin 1 50 50
let fase = 180/pi*(vp(a)-vp(ha))
let ia_ = mag(i(VA))
let ib_ = mag(i(VB))
let ic_ = mag(i(VC))
print fase  $ => 30,0
print vm(a)  $ => 230,8 V
print vm(c)  $ => 230,6 V
print ia_  $ => 1,125 A
print ib_  $ => 110 mA
print ic_  $ => 1,015 A
.endc
.end
```

El desfase sale de 30,0°, el Dyn11. La fase c cargada solo baja de 230,8 a 230,6 V, y en alta, la carga aparece en las líneas A y C (las del devanado hc-ha, que comparte columna con la fase c de baja: 92 A entre 86,6 son 1,06 A), mientras que por B solo pasa la corriente magnetizante, 0,11 A. (Las relaciones de espiras van en las inductancias, L_alta/L_baja = 86,6²; las resistencias dan un εR del 0,8 % y la corriente de vacío es de un 1 %, como en el transformador del capítulo 7.)

Ahora la misma carga con alta en **estrella sin neutro** (un Yyn0 hecho con tres monofásicos). La corriente de la fase c de baja tendría que reflejarse en la línea C de alta y volver por el neutro de alta, que no existe: las tres corrientes de línea de alta tienen que sumar cero. Los amperios-vuelta de la carga quedan sin compensar, actúan como una corriente magnetizante enorme en las tres columnas, y el punto de estrella de alta se desplaza:

```spice
Banco Yyn0 sin neutro en alta, con la misma carga en la fase c
VA ha 0 ac 11547 0
VB hb 0 ac 11547 -120
VC hc 0 ac 11547 120
LH1 ha x1 333.3
RH1 x1 s 2.67
LH2 hb x2 333.3
RH2 x2 s 2.67
LH3 hc x3 333.3
RH3 x3 s 2.67
Rs s 0 1g
LL1 a1 n 0.1333
RL1 a1 a 1.08m
LL2 b1 n 0.1333
RL2 b1 b 1.08m
LL3 c1 n 0.1333
RL3 c1 c 1.08m
K1 LH1 LL1 0.9995
K2 LH2 LL2 0.9995
K3 LH3 LL3 0.9995
Vn n 0 0
Ra a n 1meg
Rb b n 1meg
Rc c n 2.5
.control
ac lin 1 50 50
print vm(a)  $ => 414,7 V
print vm(b)  $ => 374,3 V
print vm(c)  $ => 40,6 V
print vm(s)  $ => 11,33 kV
.endc
.end
```

Un desastre: la fase cargada se hunde a 40,6 V y las otras dos suben a 415 V y 374 V, casi la tensión entre fases. Los equipos de 230 V de esas dos fases se quemarían. En un banco de monofásicos es así de grave; en un núcleo de tres columnas, el flujo homopolar tiene que cerrarse por el aire y la cuba, lo que lo limita mucho, pero calienta la cuba y aun así desequilibra las tensiones. Por eso el **Yyn solo se usa con cargas casi equilibradas** o con un devanado terciario en triángulo, y por eso la distribución prefiere el triángulo en alta (o el zigzag en baja, que reparte cada fase entre dos columnas y compensa los amperios-vuelta dentro del propio devanado de baja).

**Tercero, el tercer armónico.** La corriente magnetizante lleva un 20 % largo de tercer armónico (capítulo 6). Los terceros armónicos de las tres fases están **en fase entre sí** (tres veces 120° son 360°): son homopolares, como la corriente de antes. En una estrella sin neutro no pueden circular, la corriente magnetizante se queda senoidal y es el **flujo** el que se deforma, con tensiones inducidas con tercer armónico. En un triángulo, en cambio, el tercer armónico circula dentro del propio triángulo, sin salir a las líneas, y el flujo y las tensiones se quedan senoidales.

```python
sumas = [round(abs(sum(cmath.rect(1, math.radians(-120 * k * h)) for k in range(3))), 6)
         for h in (1, 3, 5)]
print(sumas)  # => [0.0, 3.0, 0.0]
```

La fundamental y el quinto armónico de las tres fases suman cero (el quinto es un sistema inverso, pero equilibrado); el tercero suma el triple: va a la vez por las tres fases y necesita un camino de vuelta. Es el mismo fenómeno que sobrecarga el neutro de un edificio de oficinas lleno de fuentes conmutadas, cuyos terceros armónicos se suman en el neutro en lugar de anularse.

## Transformadores en paralelo

Cuando la carga de un centro de transformación crece, una solución es añadir un segundo transformador en paralelo con el primero. Para que se repartan la carga sin que circulen corrientes entre ellos, tienen que cumplir cuatro condiciones:

1. **El mismo índice horario.** Dos transformadores con 30° de diferencia (Dyn11 y Dyn1, por ejemplo, son 60°) tendrían en el secundario dos tensiones iguales desfasadas, y la diferencia, |2·sin(30°)| = 1 pu, cortocircuitada a través de dos impedancias de cortocircuito del 4 %: unas doce veces la corriente nominal circulando entre ellos sin carga.
2. **La misma relación de transformación** (con las tomas en la misma posición). Una diferencia del 0,5 % en las tensiones de vacío hace circular una corriente que solo limitan las dos Zcc.
3. **Tensiones de cortocircuito parecidas.** La carga se reparte en proporción inversa a sus impedancias: el de menor uk se carga antes.
4. La misma secuencia de fases, claro, y potencias no muy distintas (una regla habitual: que no pasen de 3 a 1).

```python
def circulante(diferencia, uk1, uk2):
    """Corriente que circula entre dos transformadores iguales en paralelo, en pu de la nominal."""
    return diferencia / (uk1 + uk2)

print(round(circulante(abs(2 * math.sin(math.radians(30))), 0.04, 0.04), 1))  # => 12.5
print(round(circulante(0.005, 0.04, 0.04), 4))  # => 0.0625

def reparto(S_carga, Sn1, uk1, Sn2, uk2):
    """Potencia que toma cada transformador (en kVA): proporcional a Sn/uk."""
    a1, a2 = Sn1 / uk1, Sn2 / uk2
    return round(S_carga * a1 / (a1 + a2)), round(S_carga * a2 / (a1 + a2))

print(reparto(800, 400, 0.04, 400, 0.04))  # => (400, 400)
print(reparto(800, 400, 0.04, 400, 0.05))  # => (444, 356)
```

Con un 0,5 % de diferencia de tensión, un 6,25 % de la corriente nominal circula entre los dos transformadores todo el tiempo, calentándolos sin hacer nada útil. Y con uk del 4 % y del 5 %, al pedir 800 kVA a dos transformadores de 400 kVA, el primero carga 444 kVA (un 11 % de sobrecarga) mientras el segundo se queda en 356: la pareja no puede dar su potencia nominal sin que uno se sobrecargue.

## En la mesa: un sistema trifásico de juguete

No vas a trabajar con trifásica de red, pero puedes ver el desfase de 30° que explica los índices horarios con tres señales de 50 Hz que genera el ATmega. Es una versión mínima del inversor de referencia que construye el capítulo 21: tres salidas PWM (OC1A en PB1, OC1B en PB2 y OC2A en PB3) a 31,37 kHz, con el Timer1 y el Timer2 en modo de fase correcta, sin preescalado y arrancados a la vez, cuyas anchuras sigue una tabla de seno con 120° entre fases. Cada salida va a un filtro RC de 10 kΩ y 100 nF que deja pasar los 50 Hz y se come el PWM. Todo a 5 V: no hay nada peligroso. Si hiciste la práctica del capítulo 4, ya tienes el montaje: es el mismo generador (allí, para ver moverse el punto de estrella), aquí con filtros de 10 kΩ y 100 nF y sin carga.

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

El programa calcula la tabla al arrancar, genera las tres fases durante 7.843 periodos de PWM (unos 250 ms) y, para poder comprobarlo, se detiene e imprime los registros de los temporizadores y las tres anchuras en ese instante. El acumulador de fase de 32 bits avanza en cada periodo de PWM lo justo para dar 50 Hz; sus 8 bits altos indexan la tabla:

```avr
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <math.h>

#define PASO 6845104UL           // 50 Hz con 31.372,5 Hz de PWM: 50 * 2^32 / 31372,5
#define PERIODOS 7843U           // unos 250 ms

static uint8_t seno[256];
static volatile uint32_t fase;
static volatile uint16_t cuenta;

ISR(TIMER1_OVF_vect) {           // una vez por periodo de PWM, en el fondo del triángulo
    fase += PASO;
    uint8_t k = fase >> 24;
    OCR1A = seno[k];
    OCR1B = seno[(uint8_t)(k + 171)];   // 120° de retraso (171 = 256 − 85)
    OCR2A = seno[(uint8_t)(k + 85)];    // 240° de retraso
    if (++cuenta == PERIODOS) TIMSK1 = 0;
}

int main(void) {
    uart_iniciar();
    for (uint16_t k = 0; k < 256; k++)
        seno[k] = (uint8_t)lround(127.5 + 127.0 * sin(2 * M_PI * k / 256));
    DDRB = _BV(PB1) | _BV(PB2) | _BV(PB3);            // OC1A, OC1B y OC2A como salidas
    GTCCR = _BV(TSM) | _BV(PSRSYNC) | _BV(PSRASY);    // detiene los dos temporizadores
    TCCR1A = _BV(COM1A1) | _BV(COM1B1) | _BV(WGM10);  // fase correcta de 8 bits
    TCCR1B = _BV(CS10);                               // sin preescalado
    TCCR2A = _BV(COM2A1) | _BV(WGM20);                // fase correcta
    TCCR2B = _BV(CS20);
    TCNT1 = 0;
    TCNT2 = 0;
    TIMSK1 = _BV(TOIE1);
    GTCCR = 0;                                        // arrancan los dos a la vez
    sei();
    while (TIMSK1) {}
    cli();
    printf("TCCR1A=%02X TCCR1B=%02X TCCR2A=%02X TCCR2B=%02X\n", TCCR1A, TCCR1B, TCCR2A, TCCR2B);  // => TCCR1A=A1 TCCR1B=01 TCCR2A=81 TCCR2B=01
    printf("k=%u A=%u B=%u C=%u\n", (unsigned)(fase >> 24), OCR1A, OCR1B, OCR2A);  // => k=127 A=131 B=236 C=15
    sleep_mode();
}
```

Las mismas cuentas en Python dicen qué esperar: la frecuencia exacta, el índice de la tabla tras 7.843 periodos y lo que verás en el osciloscopio a la salida de los filtros.

```python
f_pwm = 16e6 / 510
paso = round(50 * 2 ** 32 / f_pwm)
print(paso, round(paso * f_pwm / 2 ** 32, 4))  # => 6845104 50.0
seno = [math.floor(127.5 + 127 * math.sin(2 * math.pi * k / 256) + 0.5) for k in range(256)]
k = (7843 * paso) % 2 ** 32 >> 24
print(k, seno[k], seno[(k + 171) % 256], seno[(k + 85) % 256])  # => 127 131 236 15

R, C = 10e3, 100e-9
H50 = 1 / complex(1, 2 * math.pi * 50 * R * C)           # el filtro RC a 50 Hz
amplitud = 127 / 255 * 5 * abs(H50)                       # pico de cada fase, V
print(round(abs(H50), 3), round(-math.degrees(cmath.phase(H50)), 1))  # => 0.954 17.4
print(round(amplitud, 2), round(math.sqrt(3) * amplitud, 2))  # => 2.38 4.11
```

Cada salida filtrada es una senoide de 2,38 V de pico montada sobre 2,5 V de continua, retrasada 17,4° por el filtro (las tres por igual, así que no cambia los desfases entre ellas). Con el osciloscopio:

1. Canal 1 en la fase A filtrada y canal 2 en la B: dos senoides de 2,38 V de pico, la B retrasada 120° (6,67 ms).
2. Con la función matemática, A − B: la tensión «de línea». Esperas 4,11 V de pico, √3 veces la de fase, sin la continua (se resta).
3. Compara A − B con A: está **adelantada 30°**, 1,67 ms. Es el adelanto que pone el 11 en Dyn11: un devanado conectado entre dos líneas ve una tensión girada 30° respecto a la de fase.

## Avería

Montas la práctica y, en el paso 1, la fase B sale **adelantada** 120° respecto a la A en lugar de retrasada, y A − B sale **retrasada** 30° respecto a A. Las amplitudes son las correctas.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Las amplitudes correctas descartan los filtros y el PWM; lo que está mal es el **orden** de las fases: tienes una secuencia **inversa** (A, C, B). Con 240° de retraso, una fase está 120° adelantada; si en el programa se han intercambiado los desplazamientos de la tabla (85 para OC1B y 171 para OC2A), o si en la placa se han cruzado los cables de B y C, el sistema gira al revés. Y con secuencia inversa, una tensión de línea queda retrasada 30° respecto a la de fase en lugar de adelantada:

```python
VA_i, VB_i, VC_i = (cmath.rect(1, math.radians(a)) for a in (0, 120, -120))   # secuencia inversa
print(round(abs(VA_i - VB_i), 3), round(math.degrees(cmath.phase(VA_i - VB_i)), 1))  # => 1.732 -30.0
```

En un transformador de verdad pasa lo mismo: el índice horario está definido para secuencia directa, y si alguien conecta las líneas de alta en otro orden, un Dyn11 se comporta como un Dyn1 visto desde la baja. Poner en paralelo dos transformadores con las fases cruzadas es el error de la condición 1. Y en un motor de inducción, la secuencia inversa hace que gire al revés (capítulo 11), que es justo como se invierte el sentido de un motor trifásico: cambiando dos fases.
</details>

## Resumen

- Tres flujos senoidales desfasados 120° suman cero: el **núcleo de tres columnas** no necesita columna de retorno. A cambio, no tiene camino de hierro para un flujo **homopolar**, y la columna central pide menos corriente de vacío.
- Cada lado se conecta en **estrella** (Y, con neutro YN), **triángulo** (D) o **zigzag** (Z); la mayúscula es alta. La relación de transformación de la placa es de tensiones de línea, no de espiras (en Dy, las espiras son √3 veces más).
- El **índice horario** es el retraso de la baja respecto a la alta en múltiplos de 30°: Dyn11 son 30° de adelanto. Cambia con cómo se conecten los devanados, y para secuencia inversa se invierte.
- La distribución usa **Dyn** porque da neutro en baja, compensa las cargas monofásicas en el triángulo de alta y deja circular el tercer armónico dentro del triángulo. Un **Yyn** con una carga monofásica fuerte desplaza el neutro: 40,6 V en la fase cargada y 415 V en otra, en el banco simulado.
- En paralelo: mismo índice horario, misma relación, uk parecidas. Un 0,5 % de diferencia de tensión hace circular un 6,25 % de la nominal; con uk de 4 y 5 %, uno se sobrecarga un 11 %.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un transformador Yd tiene en alta 132 kV en estrella y en baja 20 kV en triángulo. ¿Qué tensión ve cada devanado y cuál es la relación de espiras?</summary>

En estrella, cada devanado ve la tensión de fase; en triángulo, la de línea:

```python
print(round(132e3 / math.sqrt(3)), round(132e3 / math.sqrt(3) / 20e3, 3))  # => 76210 3.811
```

Cada devanado de alta ve 76,2 kV y cada devanado de baja, 20 kV; la relación de espiras es 3,81, frente a una relación de tensiones de 6,6. Es la situación inversa al Dy: aquí la estrella está en alta. Se usa en las subestaciones que bajan del transporte a la distribución, donde el neutro de alta se conecta a tierra y el triángulo de baja deja circular los terceros armónicos.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con fasores el índice horario de un Yd en el que el devanado de baja de la fase a está en la misma columna que el devanado de alta de la fase A, y está conectado entre las líneas a y b de baja (es decir, la tensión de línea a − b de baja está en fase con la de fase A de alta).</summary>

Si la tensión de línea Vab está en fase con VA, la de fase Va va 30° por detrás de Vab (en un sistema directo, la de línea adelanta 30° a la de fase):

```python
Vab = VA / abs(VA)                         # en fase con VA, módulo 1
Va_yd = Vab / math.sqrt(3) * cmath.rect(1, math.radians(-30))
print(indice_horario(VA, Va_yd))  # => 1
```

Es un **Yd1**: la baja va retrasada 30°. Cambiando el triángulo de baja para que el devanado de la fase a esté entre a y c, sale Yd11.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: una empresa quiere poner en paralelo su transformador Dyn11 de 630 kVA (uk = 4 %) con uno de segunda mano de 400 kVA cuya placa dice Dyn11, uk = 6 %. La carga máxima es de 950 kVA. ¿Funciona el reparto?</summary>

El índice horario coincide, así que no hay corriente de circulación por desfase (falta comprobar la relación y las tomas). El reparto, proporcional a Sn/uk:

```python
s630, s400 = reparto(950, 630, 0.04, 400, 0.06)
print(s630, s400, round(s630 / 630, 3), round(s400 / 400, 3))  # => 667 283 1.059 0.708
```

El de 630 kVA se lleva 667 kVA, un 5,9 % por encima de su nominal, mientras el de 400 kVA se queda al 71 %. Los dos juntos suman 1.030 kVA, pero con estas uk no pueden dar 950 kVA sin que el grande se sobrecargue: la potencia útil de la pareja es la que hace llegar al grande justo a su nominal.

```python
total_util = 630 * (630 / 0.04 + 400 / 0.06) / (630 / 0.04)
print(round(total_util))  # => 897
```

Unos 897 kVA. Para aprovecharlos mejor, el segundo transformador debería tener una uk parecida, del 4 %. Y antes de conectarlos, el instalador mide la tensión entre los bornes homólogos de baja de los dos con ambos en vacío: debe ser prácticamente cero.
</details>
