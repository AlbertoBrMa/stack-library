# Sistemas trifásicos

Casi todas las máquinas de este libro que pasan de un kilovatio se alimentan con tres fases: el motor de inducción de referencia, los generadores de las centrales, los transformadores de distribución y los inversores de los coches eléctricos. En el capítulo 24 de *Circuitos* viste lo esencial: tres senoides desfasadas 120° que suman cero, 400 V entre fases y una potencia total constante. Allí todo era equilibrado. En la realidad, las cargas de un edificio no lo son, un neutro puede cortarse, una fase puede bajar, y para entender un motor hace falta saber cómo se conectan sus devanados y cómo se mide su potencia con un instrumento de dos hilos.

Este capítulo cubre esas piezas: la secuencia de fases y por qué decide el sentido de giro, las conexiones en estrella y en triángulo, la potencia con cargas equilibradas y desequilibradas, el peligro de un neutro cortado, el método de los dos vatímetros y una introducción a las componentes simétricas, la herramienta para analizar desequilibrios. En la mesa harás una trifásica de juguete de pocos voltios con el ATmega328P y verás moverse el punto de estrella de una carga desequilibrada.

## Fases, líneas y secuencia

Un sistema trifásico tiene tres tensiones de fase (de cada fase al neutro) de igual amplitud, desfasadas 120°. Con fasores eficaces (capítulo 21 de *Circuitos*) y la fase a como referencia, se escriben con el **operador a**, un número complejo de módulo 1 y ángulo 120°: multiplicar por a gira un fasor 120° en sentido antihorario, y multiplicar por a², 240° (o −120°).

**Va = V, Vb = a²·V, Vc = a·V**

Las tensiones entre dos fases, las **tensiones de línea**, son las diferencias: Uab = Va − Vb, y así las otras dos. En módulo valen √3 veces la de fase, y van **30° adelantadas** respecto a la fase de la que salen:

```python
import cmath
import math

A = cmath.rect(1, 2 * math.pi / 3)               # el operador a: 1 con ángulo de 120°

def polar(z, digitos=1):
    """Módulo y ángulo en grados de un fasor, redondeados."""
    return round(abs(z), digitos), round(math.degrees(cmath.phase(z)), digitos) + 0.0

va, vb, vc = 230.0, 230 * A ** 2, 230 * A
print(polar(vb), polar(vc))  # => (230.0, -120.0) (230.0, 120.0)
print(polar(va - vb), polar(vb - vc), polar(vc - va))  # => (398.4, 30.0) (398.4, -90.0) (398.4, 150.0)
print(round(abs(1 + A + A ** 2), 12))  # => 0.0
```

![Diagrama fasorial de un sistema trifásico equilibrado de 230/400 V. Desde el origen N salen los tres fasores de fase, en azul: Va hacia la derecha, Vb a menos 120 grados y Vc a 120 grados, todos de 230 V. Los tres fasores de línea, en amarillo, unen las puntas de los de fase formando un triángulo equilátero: Uab va de la punta de Vb a la de Va, Ubc de la de Vc a la de Vb y Uca de la de Va a la de Vc. Una nota indica que las tensiones de línea valen 230 por raíz de 3, unos 398 V, y van adelantadas 30 grados respecto a la fase de la que salen.](figures/04-phasors.svg "Tensiones de fase y de línea: las de línea forman un triángulo y valen √3 veces más")

El orden en que las fases llegan a su máximo es la **secuencia**: en la directa (abc), primero a, luego b (120° después) y luego c. Si se intercambian dos cables cualesquiera, la secuencia pasa a ser inversa (acb). A una resistencia le da igual; a un motor no: el campo giratorio del estátor (capítulo 11) gira en el sentido de la secuencia, y el motor con él. **Intercambiar dos fases invierte el sentido de giro de un motor trifásico**, y es exactamente lo que hace un inversor de giro con contactores. Por eso, antes de acoplar una bomba o un compresor que solo debe girar en un sentido, se comprueba la secuencia con un secuencímetro o se da un toque breve para ver hacia dónde gira.

## Estrella y triángulo

Tres cargas se pueden conectar a una red trifásica de dos formas.

![A la izquierda, una carga en estrella: las tres líneas a, b y c llegan cada una a una impedancia Z, y los otros extremos de las tres impedancias se unen en el punto de estrella N′; desde N′ un cable azul vuelve al neutro N, que puede no estar. A la derecha, una carga en triángulo: tres impedancias Z forman los lados de un triángulo, y cada línea a, b y c llega a un vértice.](figures/04-star-delta.svg "Las dos conexiones: en estrella, cada carga ve la tensión de fase; en triángulo, la de línea")

- En **estrella** (Y), cada carga va de una línea a un punto común, el punto de estrella, que puede unirse al neutro o no. Cada carga ve la tensión de fase (230 V en una red de 230/400 V) y por ella pasa la corriente de su línea.
- En **triángulo** (Δ), cada carga va entre dos líneas. Ve la tensión de línea (400 V), y la corriente de cada línea es la diferencia de las corrientes de las dos cargas que llegan a su vértice: √3 veces mayor que la de cada carga y retrasada 30°.

```python
z = cmath.rect(53.0, math.radians(28.7))           # Ω por carga: un motor de unos 4 kW
uab, ubc, uca = va - vb, vb - vc, vc - va
i_ab, i_bc, i_ca = uab / z, ubc / z, uca / z         # corrientes de las cargas del triángulo
i_a = i_ab - i_ca                                    # Kirchhoff en el vértice a
print(polar(i_ab, 2), polar(i_a, 2))  # => (7.52, 1.3) (13.02, -28.7)
print(round(abs(i_a) / abs(i_ab), 4))  # => 1.7321
# Tres impedancias Z en triángulo equivalen a tres Z/3 en estrella:
print(polar(va / (z / 3), 2))  # => (13.02, -28.7)
```

La última línea es la **equivalencia estrella-triángulo** para cargas equilibradas: tres Z en triángulo piden a la red lo mismo que tres Z/3 en estrella. Dicho al revés: las mismas tres impedancias conectadas en triángulo consumen **tres veces más** corriente de línea y tres veces más potencia que en estrella, porque cada una ve √3 veces más tensión.

Esa es la razón de que la placa de un motor indique dos tensiones, por ejemplo «230/400 V Δ/Y»: sus devanados están hechos para 230 V. En una red de 230/400 V se conectan en estrella (cada devanado ve 230 V); en una red antigua de 127/230 V, o en la salida trifásica de 230 V entre fases de un variador alimentado a 230 V monofásicos, en triángulo. Equivocarse en el sentido peligroso (triángulo en una red de 400 V) aplica √3 veces la tensión de diseño a cada devanado: el núcleo se satura (capítulo 2) y el motor se quema en minutos. Y en el otro sentido nace el **arranque estrella-triángulo**: se arranca en estrella (un tercio de la corriente y del par) y se pasa a triángulo cuando el motor ha cogido velocidad (capítulo 14).

## Potencia en trifásica

La potencia de un sistema trifásico es la suma de las de sus tres fases. Si está equilibrado, las tres son iguales, y con las magnitudes de línea (que son las que se miden con un amperímetro de pinza en un cable y un voltímetro entre dos cables):

**P = √3·U·I·cos φ    Q = √3·U·I·sin φ    S = √3·U·I**

donde U es la tensión de línea, I la corriente de línea y φ el desfase entre la tensión y la corriente **de cada carga** (no entre U e I de línea, que están desfasadas 30° más). La fórmula vale igual en estrella y en triángulo. Con el motor de inducción de referencia en su punto nominal (7,55 A con cos φ = 0,877 a 400 V; capítulo 13):

```python
U, I, FP = 400.0, 7.546, 0.877
fi = math.acos(FP)
p, q, s = (math.sqrt(3) * U * I * f for f in (FP, math.sin(fi), 1))
print(round(p), round(q), round(s))  # => 4585 2512 5228
```

4,59 kW, 2,51 kvar y 5,23 kVA. En el capítulo 24 de *Circuitos* comprobaste que la potencia instantánea de tres resistencias iguales no late. Con una carga inductiva sigue siendo verdad, y no es un detalle: cada fase sola tiene una potencia que oscila al doble de la frecuencia (y que se hace negativa en parte del ciclo), pero las tres oscilaciones están desfasadas 120° y se anulan:

```python
W = 2 * math.pi * 50

V_F = U / math.sqrt(3)                           # 230,9 V: la tensión de fase exacta

def p_total(t, v_ef=V_F, i_ef=I, fi=fi):
    """Suma de v·i de las tres fases en el instante t."""
    total = 0.0
    for desfase in (0, -2 * math.pi / 3, 2 * math.pi / 3):
        v = math.sqrt(2) * v_ef * math.cos(W * t + desfase)
        i = math.sqrt(2) * i_ef * math.cos(W * t + desfase - fi)
        total += v * i
    return total

def p_fase_a(t, v_ef=V_F, i_ef=I, fi=fi):
    return 2 * v_ef * i_ef * math.cos(W * t) * math.cos(W * t - fi)

ts = [k * 0.02 / 200 for k in range(200)]
print(round(min(map(p_total, ts))), round(max(map(p_total, ts))))  # => 4585 4585
print(round(min(map(p_fase_a, ts))), round(max(map(p_fase_a, ts))))  # => -214 3271
```

La fase a sola va de −214 a 3271 W cien veces por segundo; las tres juntas dan 4585 W constantes. Para un motor, potencia constante con velocidad constante significa **par constante**: un motor trifásico no vibra a 100 Hz como uno monofásico, que tiene que almacenar energía en el rotor para pasar los instantes en que la potencia es negativa (capítulo 15).

## Cargas desequilibradas y el neutro

Con cargas distintas en cada fase, las corrientes ya no suman cero. Si hay neutro, la diferencia vuelve por él: es lo que pasa en un edificio de viviendas, donde cada vivienda (o cada grupo) va a una fase distinta y el reparto nunca es exacto. Con tres cargas resistivas de 2000, 500 y 100 W en las fases a, b y c:

```python
r_cargas = [230 ** 2 / p for p in (2000, 500, 100)]      # Ω
v_fases = [va, vb, vc]
i_fases = [v / r for v, r in zip(v_fases, r_cargas)]
print([round(abs(i), 2) for i in i_fases], round(abs(sum(i_fases)), 2))  # => [8.7, 2.17, 0.43] 7.54
```

Por el neutro vuelven 7,5 A. Cada carga sigue viendo sus 230 V, porque el neutro fija el punto de estrella.

Ahora corta el neutro. El punto de estrella queda libre y se va a la posición en que las tres corrientes suman cero. Su tensión la da el **teorema de Millman** (el análisis nodal del capítulo 9 de *Circuitos* con un solo nudo): la tensión del nudo es la media de las tensiones de las fuentes, ponderada por las admitancias Y = 1/Z que las unen a él:

**V_N′N = (Va·Ya + Vb·Yb + Vc·Yc) / (Ya + Yb + Yc)**

```python
def millman(tensiones, impedancias):
    admitancias = [1 / z for z in impedancias]
    return sum(v * y for v, y in zip(tensiones, admitancias)) / sum(admitancias)

v_estrella = millman(v_fases, r_cargas)
print(round(abs(v_estrella), 1))  # => 153.5
print([round(abs(v - v_estrella)) for v in v_fases])  # => [85, 314, 351]
```

El punto de estrella se desplaza 153 V hacia la carga más fuerte, y las tensiones de las cargas se descompensan: la de 2000 W se queda con 85 V, y la de 100 W recibe **351 V**. En un edificio, un **neutro cortado** (un borne flojo que acaba quemándose) es una de las averías más destructivas que hay: los aparatos de las viviendas con poco consumo reciben casi 400 V y se queman, mientras los de las viviendas con mucho consumo apenas funcionan. Las protecciones habituales no lo ven, porque no hay sobrecorriente ni fuga a tierra; por eso existen los protectores contra sobretensiones permanentes en los cuadros.

En una carga trifásica sin neutro (un motor, que es una carga equilibrada), el punto de estrella está en su sitio por simetría y el neutro no hace falta: por eso los motores trifásicos se conectan con solo tres cables.

## El método de los dos vatímetros

Un vatímetro mide la potencia media de una corriente con una tensión: P = media de v·i. Para medir la potencia de una carga trifásica de tres hilos (sin neutro), ¿hacen falta tres? No: **bastan dos**, conectados como en la figura, sea la carga equilibrada o no, en estrella o en triángulo.

![Esquema del método de los dos vatímetros. Las tres líneas a, b y c van de izquierda a derecha hasta una carga trifásica, en estrella o triángulo, equilibrada o no. El vatímetro W1 está intercalado en la línea a, por la que pasa su corriente, y su borne de tensión va con una línea discontinua a la línea c. El vatímetro W2 está intercalado en la línea b y su borne de tensión también va a la línea c. Arriba, la ecuación P igual a W1 más W2.](figures/04-two-wattmeters.svg "Dos vatímetros miden la potencia de cualquier carga de tres hilos: cada uno con la corriente de su línea y la tensión respecto a la tercera")

La demostración es una línea de álgebra. La potencia instantánea es p = va·ia + vb·ib + vc·ic. Sin neutro, las tres corrientes suman cero, así que ic = −ia − ib, y al sustituir:

**p = (va − vc)·ia + (vb − vc)·ib = uac·ia + ubc·ib**

Cada término es lo que mide un vatímetro con la corriente de una línea y la tensión de esa línea respecto a la tercera. No se ha supuesto nada sobre la carga. Con fasores, cada lectura es la parte real de U·I\*:

```python
def dos_vatimetros(i_a, i_b, tensiones=(va, vb, vc)):
    a, b, c = tensiones
    w1 = ((a - c) * i_a.conjugate()).real
    w2 = ((b - c) * i_b.conjugate()).real
    return w1, w2

# Motor de referencia: carga equilibrada e inductiva, I retrasada fi respecto a su fase
red = tuple(v * V_F / 230 for v in (va, vb, vc))  # la red exacta de 400 V
i_a = cmath.rect(I, -fi)
i_b = i_a * A ** 2
w1, w2 = dos_vatimetros(i_a, i_b, red)
print(round(w1), round(w2), round(w1 + w2), round(math.sqrt(3) * (w1 - w2)))  # => 3018 1567 4585 2512
```

Con una carga equilibrada, las lecturas son U·I·cos(φ − 30°) y U·I·cos(φ + 30°): su suma es la potencia activa (4585 W, como antes) y su diferencia por √3, la **reactiva** (2512 var). Con una carga resistiva pura las dos lecturas son iguales; cuando el factor de potencia baja de 0,5 (φ > 60°), cos(φ + 30°) se hace negativo y uno de los vatímetros marca **negativo**: no está mal conectado, y hay que restar su lectura. Pasa con un motor en vacío, que tiene un factor de potencia muy bajo.

Con la carga desequilibrada de antes (sin neutro, en estrella), la suma sigue dando la potencia total, que se puede comprobar sumando la de cada resistencia con su tensión real:

```python
corrientes = [(v - v_estrella) / r for v, r in zip(v_fases, r_cargas)]
w1, w2 = dos_vatimetros(corrientes[0], corrientes[1])
directa = sum(abs(v - v_estrella) ** 2 / r for v, r in zip(v_fases, r_cargas))
print(round(w1 + w2, 1), round(directa, 1))  # => 1442.3 1442.3
```

Los contadores trifásicos de tres hilos y los analizadores de red usan este principio. Con neutro (cuatro hilos) ya no vale, porque ic ≠ −ia − ib: hacen falta tres medidas, una por fase.

## Componentes simétricas

Un desequilibrio de tensiones es difícil de razonar fase a fase. Charles Fortescue demostró en 1918 que **cualquier** terna de fasores, por desequilibrada que esté, es la suma de tres ternas equilibradas:

- una de **secuencia directa** (V1): tres fasores iguales a 120° en el orden abc, como una red perfecta;
- una de **secuencia inversa** (V2): tres fasores iguales a 120°, pero en orden acb;
- una de **secuencia homopolar** (V0): tres fasores iguales y en fase.

Las tres componentes salen de las tensiones de fase con el operador a:

**V0 = (Va + Vb + Vc)/3    V1 = (Va + a·Vb + a²·Vc)/3    V2 = (Va + a²·Vb + a·Vc)/3**

```python
def simetricas(a_, b_, c_):
    return (a_ + b_ + c_) / 3, (a_ + A * b_ + A ** 2 * c_) / 3, (a_ + A ** 2 * b_ + A * c_) / 3

# La fase b baja un 10 %
v0, v1, v2 = simetricas(va, 0.9 * vb, vc)
print(polar(v1), polar(v2), polar(v0))  # => (222.3, 0.0) (7.7, -60.0) (7.7, 60.0)
print(f"{abs(v2) / abs(v1):.2%}")  # => 3.45%
# Y se recompone: la fase b es la suma de sus tres componentes
print(polar(v0 + A ** 2 * v1 + A * v2))  # => (207.0, -120.0)
```

Una fase un 10 % baja da un 3,45 % de secuencia inversa. ¿Por qué importa? Porque cada componente actúa sobre un motor de forma distinta. La directa crea el campo que gira en el sentido del rotor y da par. La **inversa** crea un campo que gira al revés: frena el motor y, sobre todo, induce en el rotor corrientes de casi el doble de la frecuencia de la red, que encuentran una impedancia muy baja. Unos pocos por ciento de tensión inversa producen bastante más corriente inversa en proporción y calientan el rotor (el capítulo 15 lo cuantifica con el motor de referencia). Por eso los relés de protección de motores vigilan el desequilibrio, y por eso las normas de calidad de suministro lo limitan a unos pocos por ciento.

La **homopolar** solo puede circular si hay neutro: en una estrella sin neutro, las tres corrientes suman cero por fuerza, y la componente homopolar de la corriente es nula. Con neutro, la homopolar vuelve entera por él: tres veces la de cada fase. Esto tiene una consecuencia que afecta a los centros de datos y a las oficinas llenas de ordenadores: las fuentes de alimentación sin PFC piden corriente en picos, con mucho tercer armónico, y el tercer armónico de las tres fases está **en fase** (desfasar 120° la fundamental es desfasar 360° el tercer armónico). Se suma en el neutro en lugar de anularse:

```python
i_tercer_armonico = 4.0                          # A eficaces de 150 Hz en cada fase
tercero = [cmath.rect(i_tercer_armonico, 3 * d) for d in (0, -2 * math.pi / 3, 2 * math.pi / 3)]
print(round(abs(sum(tercero)), 6))  # => 12.0
```

Un neutro dimensionado como las fases, con cargas así, puede llevar más corriente que cualquiera de ellas aunque la carga esté perfectamente repartida.

## En la mesa: una trifásica de juguete con el ATmega

Vas a generar un sistema trifásico de unos pocos voltios con tres salidas PWM del ATmega328P, filtradas con tres RC, y a conectarle una carga en estrella para ver cómo se mueve su punto de estrella cuando se desequilibra. Es un anticipo del inversor de referencia del capítulo 21, con la misma configuración de temporizadores: fase a en OC1A (PB1), fase b en OC1B (PB2) y fase c en OC2A (PB3), Timer1 y Timer2 en modo *phase correct* de 8 bits sin preescalado (16 MHz / 510 = 31,37 kHz), arrancados a la vez con el registro GTCCR.

!!! nota "Seguridad"
    El ATmega alimentado por USB o por una fuente de 5 V; las tensiones del montaje no pasan de 5 V. Nada se conecta a la red.

![Esquema eléctrico del banco. Tres salidas del ATmega, PB1 (OC1A), PB2 (OC1B) y PB3 (OC2A), pasan cada una por una resistencia de 1 kΩ hasta los nudos a, b y c, cada uno con un condensador de 1 µF a masa: tres filtros RC. De cada nudo sale una resistencia de 100 kΩ hacia arriba, a una barra común, N′, el neutro artificial; y otra resistencia hacia la derecha, a otra barra común, S, la estrella de la carga: 100 kΩ en las fases a y b y Rc en la fase c, que vale 100 kΩ o 10 kΩ.](figures/04-bench.svg "La trifásica de juguete: tres PWM filtradas, una carga en estrella (S) y un neutro artificial (N′) para medir respecto a él")

Cada salida PWM tiene un valor medio de 5 V·OCR/255. El programa cambia los tres OCR 31.372 veces por segundo siguiendo una tabla senoidal de 256 valores (128 + 127·sen), con un desfase de 85 y 171 posiciones (120° y 240°), y el filtro RC se queda con la media: tres senoides de 50 Hz alrededor de 2,5 V. Como las tres tienen la misma componente continua, el «neutro» de este sistema no es masa, sino el punto que está en la media de las tres: lo fabrica un **neutro artificial**, tres resistencias iguales en estrella (N′). El punto de estrella de la carga (S) se mide respecto a N′ con el osciloscopio (canal 1 en S, canal 2 en N′ y la función matemática que los resta).

La frecuencia la fija un **acumulador de fase** de 32 bits, la técnica de los generadores DDS: en cada interrupción se le suma un incremento, y sus 8 bits altos indican la posición en la tabla. Con un incremento de 50·2³²/31.372,5 ≈ 6.845.104 (aquí, 6.845.105, redondeado por arriba para que la cuenta entera del programa dé 50.000 mHz justos; el capítulo 21 usa 6.845.104), la tabla se recorre 50 veces por segundo; cambiar la frecuencia es cambiar un número. El programa comprueba la configuración, calcula la frecuencia que sale del incremento y, al cabo de exactamente un periodo de 50 Hz, captura los tres OCR. Usa el `uart.h` de *Señales y control*:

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
#include "uart.h"
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <math.h>
#include <stdint.h>

#define PASOS 256
#define F_PWM_X1000 31372549UL                   // 16 MHz / 510, en milihercios
#define INCREMENTO 6845105UL                     // 50 Hz · 2^32 / f_PWM = 6845104,1, por arriba

static uint8_t seno[PASOS];
static volatile uint32_t fase;                   // acumulador de fase de 32 bits
static volatile uint16_t interrupciones;
static volatile uint8_t captura[3];
static volatile uint8_t capturado;

ISR(TIMER1_OVF_vect) {                           // una vez por periodo de PWM: 31,37 kHz
    fase += INCREMENTO;
    uint8_t k = (uint8_t)(fase >> 24);           // los 8 bits altos: posición en la tabla
    OCR1A = seno[k];                             // fase a
    OCR1B = seno[(uint8_t)(k + 171)];            // fase b: 120° de retraso (−85,3 ≡ +170,7)
    OCR2A = seno[(uint8_t)(k + 85)];             // fase c: 240° de retraso
    if (++interrupciones == 628) {               // 20 ms: un periodo de 50 Hz
        captura[0] = OCR1A;
        captura[1] = OCR1B;
        captura[2] = OCR2A;
        capturado = 1;
    }
}

int main(void) {
    uart_iniciar();
    for (uint16_t k = 0; k < PASOS; k++) {
        seno[k] = (uint8_t)lround(128.0 + 127.0 * sin(2.0 * M_PI * k / PASOS));
    }
    DDRB |= _BV(PB1) | _BV(PB2) | _BV(PB3);      // OC1A, OC1B y OC2A como salidas
    GTCCR = _BV(TSM) | _BV(PSRASY) | _BV(PSRSYNC);   // detiene los preescaladores
    TCCR1A = _BV(COM1A1) | _BV(COM1B1) | _BV(WGM10); // phase correct de 8 bits, no invertido
    TCCR1B = _BV(CS10);                              // sin preescalado
    TCCR2A = _BV(COM2A1) | _BV(WGM20);               // phase correct con TOP = 0xFF
    TCCR2B = _BV(CS20);
    TCNT1 = 0;
    TCNT2 = 0;
    TIMSK1 = _BV(TOIE1);
    GTCCR = 0;                                       // los dos arrancan a la vez
    printf("tabla: %u %u %u %u\n", seno[0], seno[64], seno[128], seno[192]);  // => tabla: 128 255 128 1
    printf("TCCR1A=%02X TCCR2A=%02X\n", TCCR1A, TCCR2A);  // => TCCR1A=A1 TCCR2A=81
    uint32_t f_mhz = (uint32_t)(((uint64_t)INCREMENTO * F_PWM_X1000) >> 32);
    printf("f = %lu mHz\n", (unsigned long)f_mhz);  // => f = 50000 mHz
    sei();
    while (!capturado) {}
    cli();
    uint8_t a = captura[0], b = captura[1], c = captura[2];
    printf("a=%u b=%u c=%u suma=%u\n", a, b, c, a + b + c);  // => a=128 b=17 c=239 suma=384
    sleep_mode();
}
```

Tres comprobaciones salen de la UART: la tabla va de 1 a 255 con el centro en 128; la frecuencia que sale del incremento es 50,000 Hz (con un acumulador de 32 bits, la resolución es de 31.372,5/2³² ≈ 7 µHz); y al cabo de un periodo, las tres fases valen 128, 17 y 239, que suman 384, tres veces el centro. Que sumen siempre lo mismo (salvo el redondeo de la tabla, de una o dos unidades) es la versión digital de «las tres fases suman cero». El redondeo de 85,33 a 85 posiciones desfasa la fase c 0,47° de más; no se ve en el osciloscopio. La interrupción tiene que terminar en menos de 510 ciclos (un periodo de PWM); con tres lecturas de tabla y una suma de 32 bits, le sobra mucho.

Los valores esperados en los nudos y en la estrella salen de simular el montaje con el valor medio de cada PWM (una fuente senoidal de 2,5098 V de continua y 2,4902 V de pico, que son 5·128/255 y 5·127/255) y los filtros y las cargas reales. Dos estrellas: una equilibrada (Rc = 100 kΩ) y otra con Rc = 10 kΩ:

```spice
Trifasica de juguete: PWM promediadas, filtros RC y carga en estrella
.subckt fase pin nodo
R1 pin nodo 1k
C1 nodo 0 1u
.ends
.subckt carga a b c s n rc=100k
Ra a s 100k
Rb b s 100k
Rc c s {rc}
Rna a n 100k
Rnb b n 100k
Rnc c n 100k
.ends
* Valor medio de cada PWM: 5 V·OCR/255, con OCR = 128 + 127·sen
Va pa 0 SIN(2.5098 2.4902 50 0 0 0)
Vb pb 0 SIN(2.5098 2.4902 50 0 0 -120)
Vc pc 0 SIN(2.5098 2.4902 50 0 0 120)
X1 pa a fase
X2 pb b fase
X3 pc c fase
XL a b c s n carga rc=100k
* La misma trifásica con la fase c más cargada
Va2 qa 0 SIN(2.5098 2.4902 50 0 0 0)
Vb2 qb 0 SIN(2.5098 2.4902 50 0 0 -120)
Vc2 qc 0 SIN(2.5098 2.4902 50 0 0 120)
X4 qa a2 fase
X5 qb b2 fase
X6 qc c2 fase
XL2 a2 b2 c2 s2 n2 carga rc=10k
.control
tran 20u 200m
let d1 = v(s) - v(n)
let d2 = v(s2) - v(n2)
meas tran apico pp v(a) from=100m to=200m
meas tran equil pp d1 from=100m to=200m
meas tran deseq pp d2 from=100m to=200m
meas tran cmedia avg v(c2) from=100m to=200m
let amplitud = apico / 2
let desplaz = deseq / 2
print amplitud  $ => 2,333 V
print equil  $ => 0 V ±1e-9
print desplaz  $ => 1,727 V
print cmedia  $ => 2,510 V
.endc
.end
```

El filtro deja en cada nudo una senoide de 2,33 V de pico alrededor de 2,51 V: los 2,49 V de la PWM, atenuados un 4,7 % por el RC a 50 Hz (su frecuencia de corte es 1/(2π·1 kΩ·1 µF) = 159 Hz) y un 2 % más por la carga. Con la carga equilibrada, S y N′ coinciden exactamente. Con Rc = 10 kΩ, la estrella S se desplaza **1,73 V de pico** respecto a N′, hacia la fase c, como el neutro cortado del edificio pero en pequeño. Millman lo confirma, con y sin la impedancia del filtro:

```python
w50 = 2 * math.pi * 50
z_c = 1 / (1j * w50 * 1e-6)
z_th = 1000 * z_c / (1000 + z_c)                     # impedancia de salida de cada filtro
fuentes = [cmath.rect(2.4902, math.radians(d)) for d in (0, -120, 120)]
v_th = [v * z_c / (1000 + z_c) for v in fuentes]      # tensión de cada filtro en vacío
print(polar(v_th[0], 3))  # => (2.376, -17.441)
cargas = [100e3, 100e3, 10e3]
print(round(abs(millman(v_th, cargas)), 3))  # => 1.782
print(round(abs(millman(v_th, [z_th + r for r in cargas])), 3))  # => 1.742
# Rizado de la PWM que queda tras el filtro (primer armónico de una onda cuadrada de 5 V)
f_pwm = 16e6 / 510
print(round(4 / math.pi * 2.5 / abs(1 + 1j * 2 * math.pi * f_pwm * 1e-3) * 1000, 1), "mV")  # => 16.1 mV
```

Con fuentes ideales, la estrella se desplazaría 1,78 V; con la impedancia de salida de los filtros, 1,74 V; la simulación, que además tiene el neutro artificial cargando los nudos, da 1,73 V. Sobre todo eso queda un rizado de la PWM de unos 16 mV de pico a 31 kHz, que se ve como un engrosamiento de la traza.

Lo que deberías medir: en a, b y c, senoides de unos 2,33 V de pico sobre 2,51 V de continua, con b retrasada unos 6,6 ms respecto a a (120° de 20 ms) y c otros 6,6 ms; la diferencia S − N′, casi cero con la carga equilibrada (lo que dejen las tolerancias de las resistencias: con resistencias del 1 %, unos pocos milivoltios) y una senoide de unos 1,7 V de pico con Rc = 10 kΩ, casi en fase con c. Con resistencias del 5 % y condensadores del 10 %, espera los valores dentro de un ±10 %.

## Avería

Otro compañero carga el mismo programa, pero al medir ve que el canal 2 (fase b) llega a su máximo **unos 6,6 ms antes** que el canal 1 (fase a), no después. Las amplitudes, la continua y la estrella equilibrada están bien. En su código, la línea de la fase b es `OCR1B = seno[(uint8_t)(k + 85)];` y la de la c, `OCR2A = seno[(uint8_t)(k + 171)];`.

<details class="ej" markdown="1">
<summary>¿Qué ha cambiado y por qué importaría con un motor?</summary>

Ha intercambiado los desfases de b y c. Sumar 85 posiciones a k es **adelantar** 120° (la tabla se lee antes de tiempo), no retrasar: con k + 85, la fase b va 120° por delante de a; con k + 171 = k − 85, por detrás. Su sistema tiene secuencia inversa (acb):

```python
for nombre, desplazamiento in (("b correcta", 171), ("b del compañero", 85)):
    grados = desplazamiento * 360 / 256
    retraso = -grados if grados <= 180 else 360 - grados
    print(nombre, round(retraso, 1), "° de retraso;", round(retraso / 360 * 20, 2), "ms")
```

```text
b correcta 119.5 ° de retraso; 6.64 ms
b del compañero -119.5 ° de retraso; -6.64 ms
```

(Los 119,5° en lugar de 120° son el redondeo de 170,67 a 171 posiciones.) Con resistencias no cambia nada: una carga en estrella equilibrada no distingue la secuencia, y por eso las amplitudes y la estrella están bien. Con un motor, sí: el campo giratorio gira con la secuencia, y el motor giraría **al revés**. Es el mismo efecto que intercambiar dos cables de un motor trifásico, pero hecho en el firmware. En un inversor real, un error así hace que un ventilador sople hacia dentro o que una bomba gire en vacío sin bombear; si el accionamiento tiene un lazo de velocidad con encoder, el lazo ve la velocidad con el signo cambiado y se desboca. Por eso la secuencia de fases se comprueba con el osciloscopio antes de conectar ninguna máquina.
</details>

## Resumen

- Tensiones de fase Va, a²·Va, a·Va con el operador a = 1∠120°. Las de línea valen √3 veces más y van 30° adelantadas. La **secuencia** decide el sentido de giro: intercambiar dos fases lo invierte.
- **Estrella**: cada carga ve la tensión de fase. **Triángulo**: la de línea, y la corriente de línea es √3 veces la de la carga. Z en triángulo equivale a Z/3 en estrella. Un motor «230/400 V Δ/Y» va en estrella en una red de 400 V.
- **P = √3·U·I·cos φ**, con φ el ángulo de cada carga. La potencia instantánea total es constante aunque la de cada fase oscile y se haga negativa.
- Con cargas desequilibradas, el neutro lleva la diferencia. **Sin neutro**, la estrella se desplaza (Millman) y una carga pequeña puede recibir casi 400 V: el neutro cortado.
- **Dos vatímetros** miden cualquier carga de tres hilos; con carga equilibrada, √3·(W1 − W2) es la reactiva, y uno marca negativo si cos φ < 0,5.
- **Componentes simétricas**: directa, inversa y homopolar. La inversa frena y calienta los motores; la homopolar solo circula por el neutro, donde se suman los terceros armónicos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un motor tiene en su placa «400/690 V Δ/Y» y la red es de 230/400 V. ¿Cómo se conecta? ¿Qué pasaría si lo conectaras en estrella?</summary>

Sus devanados están hechos para 400 V (lo que ven en triángulo en una red de 400 V entre fases, o en estrella en una red de 690 V). En una red de 230/400 V se conecta en **triángulo**: cada devanado ve los 400 V de línea.

En estrella, cada devanado vería 230 V, √3 veces menos de lo previsto. Como el par de un motor de inducción crece con el cuadrado de la tensión (capítulo 14), daría un tercio del par:

```python
print(round((230 / 400) ** 2, 3), round(1 / 3, 3))  # => 0.331 0.333
```

En vacío o con poca carga funcionaría, pero con su carga nominal se iría frenando, pediría más corriente para dar el par y se calentaría. Es justo lo que se aprovecha en el arranque estrella-triángulo: arrancar en estrella (un tercio de corriente y de par) y pasar a triángulo al coger velocidad. Solo funciona con motores cuya tensión de triángulo es la de la red, como este.
</details>

<details class="ej" markdown="1">
<summary>2. Con el método de los dos vatímetros sobre un motor en vacío lees W1 = 820 W y W2 = −410 W. ¿Qué potencia activa y reactiva consume, y qué factor de potencia tiene?</summary>

La potencia activa es la suma algebraica (con el signo de la lectura negativa) y, si la carga es equilibrada, la reactiva es √3 por la diferencia:

```python
w1, w2 = 820.0, -410.0
p = w1 + w2
q = math.sqrt(3) * (w1 - w2)
print(p, round(q), round(p / math.hypot(p, q), 3))  # => 410.0 2130 0.189
```

410 W, 2,13 kvar y un factor de potencia de 0,19: lo típico de un motor de inducción en vacío, que necesita casi la misma corriente magnetizante que a plena carga pero apenas hace trabajo (las pérdidas en el hierro, el rozamiento y el cobre). Si se te hubiera olvidado restar la lectura negativa, habrías creído que consume 1230 W, tres veces más. Un factor de potencia así es también la razón de que los motores sobredimensionados, que trabajan casi en vacío, empeoren el factor de potencia de una fábrica.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: una nave alimenta a 230/400 V tres líneas de alumbrado LED, una por fase, de 3, 3 y 1 kW, todas con factor de potencia 1. Un electricista quiere poner el neutro con la mitad de sección que las fases «porque en trifásica el neutro casi no lleva corriente». ¿Cuánta lleva? ¿Y si las fuentes de los LED tienen un tercer armónico del 80 % de la fundamental?</summary>

Primero, la fundamental: las corrientes de las fases son distintas y su suma no es cero.

```python
i50 = [cmath.rect(p / 230, d) for p, d in ((3000, 0), (3000, -2 * math.pi / 3), (1000, 2 * math.pi / 3))]
print([round(abs(i), 2) for i in i50], round(abs(sum(i50)), 2))  # => [13.04, 13.04, 4.35] 8.7
i150 = [0.8 * abs(i) * cmath.exp(3j * cmath.phase(i)) for i in i50]
print(round(abs(sum(i150)), 2))  # => 24.35
fase_total = math.hypot(13.04, 0.8 * 13.04)
neutro_total = math.hypot(abs(sum(i50)), abs(sum(i150)))
print(round(fase_total, 2), round(neutro_total, 2))  # => 16.7 25.85
```

Con la carga desequilibrada, el neutro lleva 8,7 A de 50 Hz: menos que las fases, pero no poco. Con un 80 % de tercer armónico (posible en fuentes baratas sin PFC), los terceros armónicos de las tres fases están en fase y se suman: 24,4 A de 150 Hz. En total, el neutro lleva unos 25,9 A eficaces mientras la fase más cargada lleva 16,7 A. El «neutro casi no lleva corriente» solo vale para cargas equilibradas y lineales; con cargas electrónicas, el neutro puede ser el cable más cargado, y reducir su sección es un riesgo de incendio. La regla práctica es la contraria: con cargas con muchos armónicos, neutro de la misma sección que las fases o mayor.
</details>
