# Proyecto de mesa: la respuesta en frecuencia de un sistema real

En este proyecto vas a medir el diagrama de Bode de dos sistemas reales y a sacar de las medidas su función de transferencia: el proceso inverso al de los capítulos 8 a 10, donde los polos salían de las ecuaciones. Se llama **identificación**, y es lo primero que se hace con una planta antes de diseñarle un lazo de control (capítulo 19). El primer sistema es el filtro Sallen-Key de 1 kHz del capítulo 22 de *Electrónica analógica*, que se mide con el generador y el osciloscopio. El segundo es el motor de referencia, gobernado por el puente H del capítulo 11 de *Electrónica de potencia*, y ahí no hay generador que valga: es el propio ATmega el que hace oscilar el ciclo de trabajo con una senoide, cuenta los flancos del encoder y calcula el módulo y la fase con una **detección síncrona**, el mismo principio de un analizador de respuesta en frecuencia de laboratorio.

Repasa la función de transferencia y los polos (capítulo 8), el Bode y el modo XY (capítulo 10) y la respuesta temporal del segundo orden (capítulo 9). Del lado del hardware: el Sallen-Key y su montaje (capítulo 22 de *Analógica*), el motor de referencia y su modelo (capítulo 9 de *Potencia*) y el puente H con su `puente.h` (capítulo 11 de *Potencia*); del microcontrolador, los temporizadores (capítulo 14 de *Electrónica digital*), las interrupciones (capítulo 13) y la UART (capítulo 20).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que la cuenta de la detección síncrona y el ajuste de la función de transferencia los entiendas tú, porque son las herramientas con las que identificarás las plantas de la parte IV. La lógica del firmware se prueba primero en el PC contra el motor simulado; el ATmega solo se graba cuando el PC da los números esperados.

    **Seguridad**: el motor se alimenta con una **fuente de laboratorio de 12 V con el límite de corriente a 1,5 A**, como en el capítulo 11 de *Potencia*; nada usa la red de 230 V. Monta y cambia cables con la fuente apagada. El motorreductor hace mucha fuerza en el eje de salida: sujeta el motor a la mesa y **no metas los dedos en la reductora** ni frenes el eje con la mano. En este proyecto el motor gira siempre hacia delante, entre el 30 y el 70 % del ciclo de trabajo, y los MOSFET apenas se calientan; si alguno se calienta, apaga la fuente y revisa el puente antes de seguir.

## Lo que necesitas

**Para el filtro:**

- El **Sallen-Key paso bajo de 1 kHz** del capítulo 22 de *Analógica*: un MCP6002, R1 = 7,5 kΩ y R2 = 15 kΩ al 1 %, C1 = 22 nF y C2 = 10 nF (C0G o de film), la masa virtual de 2,5 V con dos resistencias de 10 kΩ y un electrolítico de 10 µF, y 100 nF de desacoplo junto al chip. Alimentación de 5 V (el USB de la placa del ATmega sirve).
- **Generador de funciones** y **osciloscopio** de dos canales con sondas en x10.

**Para el motor:**

- El **controlador del capítulo 11 de *Potencia***: placa con ATmega328P a 16 MHz, puente H con dos IRF9540N arriba (con los drivers de lado alto del capítulo 8 de *Potencia*), dos IRLZ44N abajo, los SS34 y las protecciones de la entrada. El shunt y el filtro del ADC pueden quedarse: este firmware no los usa.
- El **motor de referencia**, Ametek Pittman GM8224S026 (capítulo 9 de *Potencia*), **con el encoder E30A** de Pittman en el eje del motor: 500 líneas por vuelta del motor y salidas de cuadratura de 5 V (TTL), según el catálogo de encoders incrementales de Pittman (el capítulo 28 lo presenta entero). Aquí solo se usa el canal A, en su flanco de subida, así que se cuentan 500 flancos por vuelta. Si el tuyo tiene otra resolución, cambia la constante `LINEAS` y las cuentas esperadas en proporción. Si sus salidas son de colector abierto, ponles una resistencia de 4,7 kΩ a 5 V.
- Canal A del encoder a **PD4** (T0, la entrada de reloj externo del Timer0; el pin D4 de la placa), su alimentación a 5 V y su masa a la masa de la placa.
- Fuente de laboratorio de 12 V con límite de corriente, y un cable USB para la UART.

## Las medidas esperadas

**El filtro**, con una senoide de 1 V de pico a pico y 2,5 V de *offset* a la entrada. Los valores salen del análisis AC con el MCP6002 de la sección siguiente; el retraso Δt es lo que se mide en el osciloscopio entre los cruces por 2,5 V de la entrada y la salida (φ = −360°·f·Δt):

| Frecuencia | Salida (pico a pico) | Fase | Retraso Δt | Margen razonable |
|---|---|---|---|---|
| 100 Hz | 1,00 V | −8,1° | 0,225 ms | ±0,02 V; ±2° |
| 300 Hz | 0,99 V | −25,0° | 0,231 ms | ±0,02 V; ±2° |
| 600 Hz | 0,94 V | −52,7° | 0,244 ms | ±0,03 V; ±3° |
| 1000 Hz | 0,71 V | −89,2° | 0,248 ms | ±0,04 V; ±5° |
| 1500 Hz | 0,41 V | −119,6° | 0,221 ms | ±0,04 V; ±5° |
| 3000 Hz | 0,113 V | −151,7° | 0,140 ms | ±0,015 V; ±3° |
| f0 y Q ajustadas (etapa 2) | 1012 Hz; 0,705 | | | f0 de 950 a 1070 Hz; Q de 0,66 a 0,74 |

**El motor**, alrededor del 50 % de ciclo de trabajo (unos 6 V de media), con una oscilación de ±20 %. La ganancia está en **cuentas del encoder por milisegundo por unidad de ciclo de trabajo** (multiplícala por 2π·1000/500 = 12,57 para tenerla en rad/s); los valores salen de la simulación en C de la etapa 4, con el modelo del motor y el firmware tal cual:

| Frecuencia | Ganancia | Fase | Margen razonable |
|---|---|---|---|
| Velocidad media al 50 % | 249 rad/s (19,8 cuentas por ms; 12,7 rpm en el eje de salida) | | ±20 %: rozamiento de la reductora |
| 0,488 Hz | 43,1 | −2,5° | ±20 % |
| 0,977 Hz | 43,0 | −5,1° | ±20 %; ±2° |
| 1,953 Hz | 42,5 | −10,0° | ±20 %; ±3° |
| 3,906 Hz | 40,8 | −19,6° | ±20 %; ±4° |
| 7,812 Hz | 35,7 | −35,8° | ±20 %; ±6° |
| 15,625 Hz | 25,6 | −56,8° | ±25 %; ±8° |
| 31,25 Hz | 14,8 | −76,1° | ±25 %; ±8° |
| 62,5 Hz | 7,5 | −92,0° | ±30 %; ±10° |
| τ y retardo identificados (etapa 5) | 13,8 ms; 0,58 ms | | τ de 11 a 20 ms |

Los márgenes del motor son anchos a propósito. El modelo solo conoce la inercia del rotor; la reductora añade su propia inercia y, sobre todo, su rozamiento, que la hoja no da con detalle (el capítulo 9 de *Potencia* ya encontró 24 rpm medidas frente a 26,5 del modelo en vacío). Lo que tiene que salir parecido es la **forma**: plano a baja frecuencia, un codo hacia 10 Hz, −45° hacia el codo y −90° hacia los 60 Hz.

## Etapa 1: el Bode del filtro con el osciloscopio

Monta el Sallen-Key como en el capítulo 22 de *Analógica*. Del generador, una senoide de 1 V de pico a pico con 2,5 V de *offset*; canal 1 en la entrada, canal 2 en la salida, los dos en continua y con la misma escala, y el disparo en el canal 1. Para cada frecuencia de la tabla, mide:

- La **amplitud de pico a pico de la salida** (con la medida automática del osciloscopio o con los cursores). El cociente con la de la entrada es |H|.
- El **retraso Δt** entre un cruce ascendente de la entrada por 2,5 V y el siguiente cruce ascendente de la salida. La fase es φ = −360°·f·Δt.

Los valores esperados, del análisis AC con el bloque `modelos.lib` de *Electrónica analógica* (idéntico al de aquel libro):

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

```spice
Sallen-Key de 1 kHz: los puntos del Bode que se miden
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 dc 2.5 ac 1
R1 in x 7.5k
R2 x p 15k
C1 x out 22n
C2 p mid 10n
X1 p out vcc 0 out MCP6002
.control
ac dec 100 10 100k
let fase = 180/pi*cph(out)
meas ac g100 find vm(out) at=100
meas ac p100 find fase at=100
meas ac g600 find vm(out) at=600
meas ac p600 find fase at=600
meas ac g1k find vm(out) at=1k
meas ac p1k find fase at=1k
meas ac g3k find vm(out) at=3k
meas ac p3k find fase at=3k
meas ac g10k find vm(out) at=10k
print g100  $ => 0,9997
print p100  $ => -8,131
print g600  $ => 0,9369
print p600  $ => -52,66
print g1k  $ => 0,7073
print p1k  $ => -89,17
print g3k  $ => 0,1126
print p3k  $ => -151,7
print g10k  $ => 0,01021
.endc
.end
```

Y el paso de las fases a los retrasos que vas a ver en la pantalla:

```python
import cmath
import math

medidas = [            # (f en Hz, salida de pico a pico con 1 V de entrada, fase en grados)
    (100, 1.00, -8.1), (300, 0.99, -25.0), (600, 0.94, -52.7),
    (1000, 0.71, -89.2), (1500, 0.41, -119.6), (3000, 0.113, -151.7),
]
for f, g, fase in medidas:
    print(f, round(-fase / (360 * f) * 1e3, 3))
```

```text
100 0.225
300 0.231
600 0.244
1000 0.248
1500 0.221
3000 0.14
```

Fíjate en que el retraso es casi constante, unos 0,23 ms, por debajo de 1 kHz: en la banda de paso, el filtro se comporta casi como un retardo puro (su **retardo de grupo**), y por eso un buen filtro de audio no deforma la forma de onda de lo que deja pasar.

<details class="ej" markdown="1">
<summary>Pista: a 3 kHz la salida es tan pequeña que el retraso baila</summary>

Con 113 mV de pico a pico en un canal y 1 V en el otro, si los dos canales están a la misma escala la salida ocupa poco más de media división y el ruido mueve el cruce por 2,5 V. Sube la escala del canal 2 (la fase no depende de la escala, solo la amplitud) y usa el promediado del osciloscopio, con 16 o 32 adquisiciones: con el disparo en la entrada, el ruido se promedia y la senoide no. Y mide el retraso entre los cruces, no entre los máximos: el máximo de una senoide es plano y su posición es imprecisa; el cruce por el valor medio es donde la señal cambia más deprisa.
</details>

<details class="ej" markdown="1">
<summary>Pista: el signo de la fase</summary>

Por debajo de 1 kHz el retraso es menor que un cuarto de periodo y no hay duda. A 3 kHz, el periodo es de 333 µs y la salida va 140 µs por detrás, casi medio periodo: si eliges mal el cruce, puedes leer un adelanto de 193 µs (+209°) en lugar de un retraso de 140 µs (−152°). Un paso bajo de segundo orden siempre retrasa, entre 0 y −180°, así que si te sale un adelanto, has emparejado mal los cruces. El modo XY del capítulo 10 da un control rápido: en 1 kHz la elipse tiene que estar casi derecha.
</details>

## Etapa 2: de las medidas a H(s)

Con los puntos medidos, se busca la función de transferencia de segundo orden que mejor los explica. Se escribe al revés, como 1/H:

```text
1/H(jω) = 1 − ω²/ω0² + jω/(Q·ω0)
```

Su parte real es una recta en ω² y su parte imaginaria, una recta en ω que pasa por el origen. Las dos pendientes, a = 1/ω0² y b = 1/(Q·ω0), salen de un ajuste por **mínimos cuadrados** de una recta por el origen, que es una división de dos sumas: la pendiente que minimiza Σ(yi − m·xi)² es m = Σxi·yi/Σxi². Con las medidas de la tabla (las de la simulación, redondeadas como las leerías en el osciloscopio):

```python
def ajusta_segundo_orden(medidas):
    """f0 y Q por mínimos cuadrados sobre 1/H: Re = 1 − a·ω², Im = b·ω."""
    sxa = sya = sxb = syb = 0.0
    for f, g, fase in medidas:
        w = 2 * math.pi * f
        inversa = 1 / cmath.rect(g, math.radians(fase))
        sxa += w**4                       # x = ω², y = 1 − Re(1/H)
        sya += w**2 * (1 - inversa.real)
        sxb += w**2                       # x = ω, y = Im(1/H)
        syb += w * inversa.imag
    a, b = sya / sxa, syb / sxb
    w0 = 1 / math.sqrt(a)
    return w0 / (2 * math.pi), 1 / (b * w0)

f0, q = ajusta_segundo_orden(medidas)
print(round(f0), round(q, 3))  # => 1012 0.705
print(round(1 / (2 * math.pi * math.sqrt(7.5e3 * 15e3 * 22e-9 * 10e-9))), 0.699)  # => 1012 0.699
```

1012 Hz y Q = 0,705, frente a los 1012 Hz y 0,699 del diseño: el ajuste recupera la función de transferencia con un 1 % de error en Q, que es lo que cabe esperar de amplitudes leídas con dos cifras. Con los polos en −ω0/(2Q) ± jω0·√(1 − 1/(4Q²)), el filtro queda identificado.

Ahora añade el punto de 10 kHz (0,0102 V y −172,6° en la simulación):

```python
print([round(v, 3) for v in ajusta_segundo_orden(medidas + [(10000, 0.0102, -172.6)])])  # => [1009.03, 0.775]
```

La Q salta a 0,775. El ajuste por mínimos cuadrados sobre 1/H da mucho peso a los puntos de alta frecuencia (donde 1/H es enorme), y a 10 kHz el filtro ya no es un segundo orden ideal: los polos y ceros del operacional del capítulo 8 empiezan a notarse. Dos lecciones de identificación: **el modelo vale en una banda, y el ajuste solo debe ver los puntos de esa banda**; y **la forma de escribir el error decide qué puntos mandan**. Un ajuste más cuidadoso pondera cada punto por la incertidumbre de su medida.

![Diagrama de Bode del filtro en dos gráficas, módulo en decibelios y fase en grados frente a la frecuencia de 50 Hz a 20 kHz en escala logarítmica. La curva continua es el segundo orden ajustado, con 1012 Hz y Q de 0,705: plana en 0 dB hasta unos 500 Hz, −3 dB y −90° en 1 kHz y caída de 40 dB por década después, con la fase acercándose a −180°. Seis círculos amarillos, las medidas de 100 Hz a 3 kHz, caen sobre la curva; un séptimo círculo gris en 10 kHz, fuera de la banda del ajuste, también está cerca de ella.](figures/11-filter-fit.svg "Las medidas del filtro y el segundo orden que sale del ajuste")

<details class="ej" markdown="1">
<summary>Pista: por qué ajustar 1/H y no H</summary>

H(jω) = 1/(1 − ω²/ω0² + jω/(Qω0)) depende de ω0 y Q de forma no lineal: ajustarla exige un método iterativo (Gauss-Newton, Levenberg-Marquardt) que puede no converger si se parte lejos. Su inversa, en cambio, es lineal en los dos parámetros a y b, y el ajuste se resuelve con dos divisiones. Es un truco clásico (el método de **Levy**, de 1959) con un precio: cambia el peso de los puntos, porque un error pequeño en H es un error grande en 1/H donde H es pequeña. Por eso conviene limitar el rango, o ponderar con |H|².
</details>

## Etapa 3: el motor y su contador

Para medir el motor hace falta una entrada senoidal y una medida de la velocidad, las dos en el ATmega. El firmware tiene tres piezas, cada una con un temporizador:

- **Timer1**: el PWM de 20 kHz del puente, con el `puente.h` del capítulo 11 de *Potencia* sin tocar una línea. El motor gira hacia delante con QA encendido y el PWM en QD.
- **Timer0**: con la entrada de reloj externo (CS02, CS01 y CS00 a 1), cuenta los flancos de subida que llegan a T0 (PD4) desde el canal A del encoder, sin interrupciones ni código: el contador de 8 bits avanza solo.
- **Timer2**: en modo CTC con el divisor de 64 y OCR2A = 249, interrumpe cada 16 MHz/64/250 = **1 kHz**. Cada milisegundo, la interrupción lee TCNT0, resta la lectura anterior (en 8 bits, así que el desbordamiento del contador no importa mientras no lleguen más de 255 flancos en un milisegundo) y obtiene las cuentas de ese milisegundo: la velocidad media, en flancos por milisegundo.

Con 500 flancos por vuelta y el motor a unos 250 rad/s, llegan unos 20 flancos por milisegundo, y el máximo de la oscilación, al 70 %, no pasa de 30: lejos de 255. Contar flancos durante un milisegundo es medir la velocidad **media** en ese milisegundo, con una resolución de un flanco (unos 12,6 rad/s): basta para el promedio de miles de muestras que hará la etapa siguiente.

Los dos ficheros comunes, `uart.h` y `puente.h`, son los del capítulo 11 de *Potencia*, idénticos:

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
// archivo: puente.h
// El puente H del proyecto: QA y QB (MIRF9540N, con el driver del capítulo 8) en PD6 y PD7;
// QC y QD (IRLZ44N) en OC1A (PB1) y OC1B (PB2). PWM de 20 kHz en signo y magnitud.
#ifndef PUENTE_H
#define PUENTE_H
#include <avr/io.h>

#define TOP_PWM 799u                    // 16 MHz / 800 = 20 kHz

static inline void puente_iniciar(void) {
    PORTD &= ~(_BV(PD6) | _BV(PD7));    // los dos de arriba, apagados
    DDRD |= _BV(PD6) | _BV(PD7);
    PORTB &= ~(_BV(PB1) | _BV(PB2));    // los de abajo, a 0 mientras no haya PWM
    DDRB |= _BV(PB1) | _BV(PB2);
    ICR1 = TOP_PWM;
    TCCR1A = _BV(WGM11);                // modo 14: fast PWM con TOP = ICR1; salidas desconectadas
    TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
}

// La única función que toca los pines del puente. dir: +1 adelante (QA fijo y PWM en QD),
// -1 atrás (QB fijo y PWM en QC), 0 todo apagado. d de 0 a 800.
static inline void puente_aplicar(int8_t dir, uint16_t d) {
    static int8_t dir_actual = 0;
    if (dir != dir_actual) {            // cambio de sentido: primero, todo apagado
        TCCR1A &= ~(_BV(COM1A1) | _BV(COM1B1));
        PORTD &= ~(_BV(PD6) | _BV(PD7));
        dir_actual = 0;
        if (dir == 0) return;
        PORTD |= (dir > 0) ? _BV(PD6) : _BV(PD7);
        dir_actual = dir;
    }
    if (dir == 0) return;
    uint8_t com = (dir > 0) ? _BV(COM1B1) : _BV(COM1A1);
    if (d == 0) {
        TCCR1A &= ~com;                 // 0 %: el pin vuelve a PORTB, que está a 0
    } else {
        if (dir > 0) OCR1B = d - 1; else OCR1A = d - 1;
        TCCR1A |= com;
    }
}
#endif
```

El contador se prueba sin motor con el truco de aquel capítulo: un cable de una salida del Timer1 a PD4 (aquí, PB1 con un ciclo de trabajo fijo; el porqué de no usar PB2 está en la etapa siguiente), con el ATmega solo, sin el puente. Como el Timer1 da exactamente 20 periodos en cada milisegundo del Timer2 (los dos cuentan el mismo reloj: 20 · 800 = 250 · 64), el contador tiene que dar 20 flancos por milisegundo, siempre. Esta prueba usa ya la detección síncrona de la etapa siguiente (`lockin.h` y `medida.h`, que se explican allí) con una medida muy corta, para ver además que la interrupción cabe holgada en su milisegundo.

## Etapa 4: la detección síncrona

El ciclo de trabajo se mueve como d(t) = 0,5 + 0,2·sen(ωt), y la velocidad responde con su propia senoide, de amplitud y fase desconocidas, montada sobre una media grande (los 20 flancos por milisegundo) y con el error de cuantificación del contador encima. ¿Cómo se saca de ahí la amplitud y la fase de la componente a ω? Con la idea de Fourier del capítulo 4: **multiplicar por una senoide de referencia y promediar**. Si y(t) = Y0 + Y·sen(ωt + φ) + ruido, entonces, promediando sobre un número entero de periodos:

```text
promedio de y(t)·sen(ωt) = (Y/2)·cos φ        promedio de y(t)·cos(ωt) = (Y/2)·sen φ
```

La media Y0 se cancela (la integral de un seno en periodos enteros es cero), los armónicos también (las senoides de frecuencias distintas son ortogonales), y el ruido, que no tiene nada que ver con la referencia, se promedia hacia cero con la raíz del número de muestras. De las dos sumas salen la amplitud, Y = 2·√(S² + C²)/N, y la fase, φ = atan2(C, S). Es un **amplificador *lock-in*** hecho con sumas, y es lo que hacen los analizadores de respuesta en frecuencia comerciales.

En el firmware, la senoide sale de una tabla de 256 valores de −127 a 127 y un **acumulador de fase** de 16 bits (la síntesis digital directa, DDS): cada milisegundo se le suma un paso, y su byte alto indexa la tabla. Con un paso p, la frecuencia es p·1000/65 536 Hz, y si p es una potencia de dos, el periodo es un número entero de milisegundos (65 536/p): con 4096 muestras siempre se acumulan periodos enteros. Los pasos de 32 a 4096 dan ocho frecuencias, una por octava, de 0,49 a 62,5 Hz.

El detalle que decide si la fase sale bien es **qué referencia se multiplica por qué medida**. Las cuentas que se leen en el milisegundo k son los flancos de [k − 1, k], y durante ese intervalo estuvo aplicado el ciclo de trabajo que se calculó en el milisegundo k − 1. Así que las cuentas se correlacionan con la referencia **anterior** (la que está aplicada), y solo después se avanza la fase y se calcula el ciclo de trabajo siguiente. Con eso, el ciclo de trabajo se mantiene constante durante cada milisegundo y la velocidad se promedia durante el mismo milisegundo: los dos efectos retrasan medio milisegundo y adelantan medio milisegundo y se cancelan, y lo único que queda es una atenuación de sinc²(ωT/2) (un 1,3 % a 62,5 Hz). La avería de este capítulo enseña qué pasa si te equivocas.

La lógica, sin nada del hardware, para que la compilen igual el PC y el ATmega:

```c
// archivo: lockin.h
// La detección síncrona del proyecto: el ciclo de trabajo oscila con una senoide de la tabla y
// las cuentas del encoder se correlacionan con esa misma senoide. Sin nada del hardware.
#ifndef LOCKIN_H
#define LOCKIN_H
#include <math.h>
#include <stdint.h>

#define PI 3.14159265358979
#define D_CENTRO 400        // 50 % de 800
#define D_AMPLITUD 160      // ±20 %: de 240 a 560
#define VUELTA 65536UL      // el acumulador de fase da una vuelta cada 65 536 unidades

static int8_t tabla[256];   // una vuelta de seno, de −127 a 127

typedef struct {
    uint16_t fase;          // acumulador de fase (DDS)
    uint16_t paso;          // incremento por milisegundo: f = paso · 1000 / 65 536 Hz
    uint8_t aplicado;       // índice de la tabla del ciclo de trabajo que está aplicado ahora
    int32_t suma_s, suma_c; // correlación con el seno y con el coseno
    uint16_t n;             // muestras acumuladas
} lockin_t;

static inline void lockin_tabla(void) {
    for (int k = 0; k < 256; k++) {
        tabla[k] = (int8_t)lround(127.0 * sin(2.0 * PI * k / 256.0));
    }
}

static inline void lockin_iniciar(lockin_t *l, uint16_t paso) {
    l->fase = 0;
    l->paso = paso;
    l->aplicado = 0;
    l->suma_s = l->suma_c = 0;
    l->n = 0;
}

static inline uint16_t lockin_ciclo(uint8_t indice) {
    return (uint16_t)(D_CENTRO + (D_AMPLITUD * tabla[indice]) / 127);
}

// Cada milisegundo: las cuentas del milisegundo que acaba de terminar se correlacionan con el
// ciclo de trabajo que estuvo aplicado durante ese milisegundo; después avanza la fase y devuelve
// el ciclo de trabajo del milisegundo siguiente.
static inline uint16_t lockin_muestra(lockin_t *l, uint8_t cuentas, uint8_t acumular) {
    if (acumular) {
        l->suma_s += (int32_t)cuentas * tabla[l->aplicado];
        l->suma_c += (int32_t)cuentas * tabla[(uint8_t)(l->aplicado + 64)];
        l->n++;
    }
    l->fase += l->paso;
    l->aplicado = (uint8_t)(l->fase >> 8);
    return lockin_ciclo(l->aplicado);
}

// Ganancia (cuentas por milisegundo por unidad de ciclo de trabajo) y fase en grados.
static inline void lockin_resultado(const lockin_t *l, double *ganancia, double *grados) {
    double s = (double)l->suma_s, c = (double)l->suma_c;
    double amplitud = 2.0 * sqrt(s * s + c * c) / (127.0 * l->n);
    *ganancia = amplitud / (D_AMPLITUD / 800.0);
    *grados = atan2(c, s) * 180.0 / PI;
}
#endif
```

El motor simulado: el modelo del capítulo 9 de *Potencia* (el de `motor.inc`, con la fricción seca suavizada con una tanh), integrado con RK4 en pasos de 10 µs, alimentado con la tensión media del PWM (12 V por el ciclo de trabajo; con τe = 0,54 ms frente a los 50 µs del PWM, el rizado de corriente no mueve la velocidad), y un encoder que cuenta los flancos por los que pasa el ángulo:

```c
// archivo: planta.h
// El motor de referencia (capítulo 9 de Electrónica de potencia) con el encoder E30A:
// 500 flancos de subida del canal A por vuelta del eje del motor.
#ifndef PLANTA_H
#define PLANTA_H
#include <math.h>
#include <stdint.h>

#define LINEAS 500.0
#ifndef PI
#define PI 3.14159265358979
#endif

typedef struct {
    double i, w, theta;      // corriente (A), velocidad (rad/s) y ángulo (rad) del eje del motor
    long cuentas;            // flancos contados desde el principio
} motor_t;

static void derivadas(const double x[3], double v, double d[3]) {
    const double R = 4.33, L = 2.34e-3, K = 0.0218, J = 1.6e-6, TF = 2.5e-3, B = 1.4e-6;
    d[0] = (v - R * x[0] - K * x[1]) / L;
    d[1] = (K * x[0] - TF * tanh(x[1] / 2) - B * x[1]) / J;
    d[2] = x[1];
}

// Un milisegundo con la tensión media v (el PWM de 20 kHz, promediado), en pasos de 10 µs con RK4.
// Devuelve los flancos del encoder en ese milisegundo.
static uint8_t motor_ms(motor_t *m, double v) {
    const double h = 10e-6;
    for (int paso = 0; paso < 100; paso++) {
        double x[3] = {m->i, m->w, m->theta}, k1[3], k2[3], k3[3], k4[3], y[3];
        derivadas(x, v, k1);
        for (int j = 0; j < 3; j++) y[j] = x[j] + h / 2 * k1[j];
        derivadas(y, v, k2);
        for (int j = 0; j < 3; j++) y[j] = x[j] + h / 2 * k2[j];
        derivadas(y, v, k3);
        for (int j = 0; j < 3; j++) y[j] = x[j] + h * k3[j];
        derivadas(y, v, k4);
        m->i += h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]);
        m->w += h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]);
        m->theta += h / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]);
    }
    long ahora = (long)floor(m->theta * LINEAS / (2 * PI));
    uint8_t flancos = (uint8_t)(ahora - m->cuentas);
    m->cuentas = ahora;
    return flancos;
}
#endif
```

Y la medida completa, en el PC, con el mismo orden de operaciones que hará la interrupción: arrancar al 50 %, y para cada frecuencia, 500 ms para que se asiente y 4096 ms de acumulación:

```c
#include "lockin.h"
#include "planta.h"
#include <stdio.h>

static char fila[8][48];

int main(void) {
    lockin_tabla();
    motor_t m = {0};
    lockin_t l;
    uint16_t d = D_CENTRO;
    for (int k = 0; k < 2000; k++) (void)motor_ms(&m, 12.0 * d / 800);   // arranque al 50 %
    printf("al 50 %%: %.1f rad/s\n", m.w);  // => al 50 %: 249.3 rad/s
    for (int p = 0; p < 8; p++) {
        uint16_t paso = (uint16_t)(32u << p);
        lockin_iniciar(&l, paso);
        for (int k = 0; k < 500 + 4096; k++) {
            uint8_t cuentas = motor_ms(&m, 12.0 * d / 800);
            d = lockin_muestra(&l, cuentas, k >= 500);
        }
        double g, grados;
        lockin_resultado(&l, &g, &grados);
        snprintf(fila[p], sizeof fila[p], "%7.3f Hz %6.2f %6.1f", paso * 1000.0 / 65536, g, grados);
    }
    printf("%s\n", fila[0]);  // =>   0.488 Hz  43.08   -2.5
    printf("%s\n", fila[1]);  // =>   0.977 Hz  42.97   -5.1
    printf("%s\n", fila[2]);  // =>   1.953 Hz  42.51  -10.0
    printf("%s\n", fila[3]);  // =>   3.906 Hz  40.83  -19.6
    printf("%s\n", fila[4]);  // =>   7.812 Hz  35.70  -35.8
    printf("%s\n", fila[5]);  // =>  15.625 Hz  25.55  -56.8
    printf("%s\n", fila[6]);  // =>  31.250 Hz  14.81  -76.1
    printf("%s\n", fila[7]);  // =>  62.500 Hz   7.52  -92.0
}
```

Son las medidas esperadas de la tabla. La teoría, con la planta del capítulo 10 en cuentas por milisegundo (543,5 rad/s por unidad de ciclo de trabajo por 500/(2π·1000)) y la atenuación sinc² del contador:

```python
P1, P2 = 72.2596, 1779.0428
K_CUENTAS = 12 * 45.2938 * 500 / (2 * math.pi * 1000)

def esperado(f):
    s = 2j * math.pi * f
    x = math.pi * f * 1e-3                      # ωT/2 con T = 1 ms
    return K_CUENTAS / ((1 + s / P1) * (1 + s / P2)) * (math.sin(x) / x) ** 2

print(round(K_CUENTAS, 2))  # => 43.25
for f in (0.488, 7.812, 62.5):
    h = esperado(f)
    print(f, round(abs(h), 2), round(math.degrees(cmath.phase(h)), 1))
```

```text
0.488 43.21 -2.5
7.812 35.76 -35.8
62.5 7.55 -92.0
```

La simulación da un 0,3 % menos en ganancia que la teoría en todas las frecuencias: es la división entera de `lockin_ciclo`, que trunca hacia cero y deja la amplitud real del ciclo de trabajo un poco por debajo de 160. Las fases coinciden a la décima. Con eso, la cuenta del firmware está comprobada antes de tocar el motor.

En el ATmega, la misma lógica (el mismo `lockin.h`, escrito otra vez porque cada comprobador del libro usa su propio directorio) y el `medida.h` con los temporizadores:

```avr
// archivo: lockin.h
// La detección síncrona del proyecto: el ciclo de trabajo oscila con una senoide de la tabla y
// las cuentas del encoder se correlacionan con esa misma senoide. Sin nada del hardware.
#ifndef LOCKIN_H
#define LOCKIN_H
#include <math.h>
#include <stdint.h>

#define PI 3.14159265358979
#define D_CENTRO 400        // 50 % de 800
#define D_AMPLITUD 160      // ±20 %: de 240 a 560
#define VUELTA 65536UL      // el acumulador de fase da una vuelta cada 65 536 unidades

static int8_t tabla[256];   // una vuelta de seno, de −127 a 127

typedef struct {
    uint16_t fase;          // acumulador de fase (DDS)
    uint16_t paso;          // incremento por milisegundo: f = paso · 1000 / 65 536 Hz
    uint8_t aplicado;       // índice de la tabla del ciclo de trabajo que está aplicado ahora
    int32_t suma_s, suma_c; // correlación con el seno y con el coseno
    uint16_t n;             // muestras acumuladas
} lockin_t;

static inline void lockin_tabla(void) {
    for (int k = 0; k < 256; k++) {
        tabla[k] = (int8_t)lround(127.0 * sin(2.0 * PI * k / 256.0));
    }
}

static inline void lockin_iniciar(lockin_t *l, uint16_t paso) {
    l->fase = 0;
    l->paso = paso;
    l->aplicado = 0;
    l->suma_s = l->suma_c = 0;
    l->n = 0;
}

static inline uint16_t lockin_ciclo(uint8_t indice) {
    return (uint16_t)(D_CENTRO + (D_AMPLITUD * tabla[indice]) / 127);
}

// Cada milisegundo: las cuentas del milisegundo que acaba de terminar se correlacionan con el
// ciclo de trabajo que estuvo aplicado durante ese milisegundo; después avanza la fase y devuelve
// el ciclo de trabajo del milisegundo siguiente.
static inline uint16_t lockin_muestra(lockin_t *l, uint8_t cuentas, uint8_t acumular) {
    if (acumular) {
        l->suma_s += (int32_t)cuentas * tabla[l->aplicado];
        l->suma_c += (int32_t)cuentas * tabla[(uint8_t)(l->aplicado + 64)];
        l->n++;
    }
    l->fase += l->paso;
    l->aplicado = (uint8_t)(l->fase >> 8);
    return lockin_ciclo(l->aplicado);
}

// Ganancia (cuentas por milisegundo por unidad de ciclo de trabajo) y fase en grados.
static inline void lockin_resultado(const lockin_t *l, double *ganancia, double *grados) {
    double s = (double)l->suma_s, c = (double)l->suma_c;
    double amplitud = 2.0 * sqrt(s * s + c * c) / (127.0 * l->n);
    *ganancia = amplitud / (D_AMPLITUD / 800.0);
    *grados = atan2(c, s) * 180.0 / PI;
}
#endif
```

```avr
// archivo: medida.h
// La medida en el ATmega: Timer0 cuenta los flancos del canal A del encoder en T0 (PD4) y el
// Timer2 interrumpe cada milisegundo para leerlos y mover el ciclo de trabajo del puente.
#ifndef MEDIDA_H
#define MEDIDA_H
#include "lockin.h"
#include "puente.h"
#include <avr/interrupt.h>

#ifndef ESPERA
#define ESPERA 500u          // ms para que el motor se asiente en cada frecuencia
#endif
#ifndef N_MUESTRAS
#define N_MUESTRAS 4096u     // ms que se acumulan: un número entero de periodos para cada paso
#endif

static lockin_t l;
static volatile uint16_t muestras = ESPERA + N_MUESTRAS;
static volatile uint8_t ultimo, ultimas;   // TCNT0 anterior y cuentas del último milisegundo
static volatile uint16_t isr_max;          // la ISR más larga, en ciclos de reloj

ISR(TIMER2_COMPA_vect) {
    uint16_t t0 = TCNT1;
    uint8_t ahora = TCNT0;
    uint8_t cuentas = (uint8_t)(ahora - ultimo);   // la resta en 8 bits salva el desbordamiento
    ultimo = ahora;
    ultimas = cuentas;
    uint16_t k = muestras;
    uint8_t acumular = k >= ESPERA && k < ESPERA + N_MUESTRAS;
    puente_aplicar(+1, lockin_muestra(&l, cuentas, acumular));
    if (k < ESPERA + N_MUESTRAS) muestras = k + 1;
    uint16_t t1 = TCNT1;                           // el Timer1 cuenta ciclos de 0 a 799
    uint16_t ciclos = t1 >= t0 ? t1 - t0 : t1 + TOP_PWM + 1 - t0;
    if (ciclos > isr_max) isr_max = ciclos;
}

static void medida_iniciar(void) {
    lockin_tabla();
    puente_iniciar();
    lockin_iniciar(&l, 0);                         // paso 0: el ciclo de trabajo se queda al 50 %
    puente_aplicar(+1, D_CENTRO);
    TCCR0A = 0;
    TCCR0B = _BV(CS02) | _BV(CS01) | _BV(CS00);    // Timer0: flancos de subida en T0
    TCCR2A = _BV(WGM21);                           // Timer2 en CTC
    OCR2A = 249;                                   // 16 MHz / 64 / 250 = 1 kHz
    TCCR2B = _BV(CS22);                            // divisor de 64
    TIMSK2 = _BV(OCIE2A);
    sei();
}

static void medir(uint16_t paso, double *ganancia, double *grados) {
    cli();
    lockin_iniciar(&l, paso);
    muestras = 0;
    sei();
    while (muestras < ESPERA + N_MUESTRAS) {}
    cli();                                         // barrera: lee las sumas ya cerradas
    lockin_resultado(&l, ganancia, grados);
    sei();
}
#endif
```

La interrupción mide su propia duración leyendo TCNT1 al entrar y al salir: el Timer1 cuenta ciclos de reloj de 0 a 799, así que la diferencia (con la vuelta corregida) son los ciclos que ha tardado, siempre que sean menos de 800. Para la prueba de la etapa 3 hace falta una señal de 20 kHz exactos en PD4, y el propio Timer1 la da: su salida OC1A (PB1) con OCR1A fijo en 399 es una cuadrada de 20 kHz cuyos flancos de subida caen en el cero del contador, así que cada milisegundo trae exactamente 20. Con las cuentas fijas en 20, la componente a la frecuencia de la referencia es exactamente cero. La prueba se hace con el ATmega solo, **sin el puente conectado**: PB1 es la puerta de QC, que está en la misma rama que QA, y con QA encendido para el sentido adelante, encender QC sería un cortocircuito de la fuente. Una medida corta basta (10 ms de espera y 256 muestras, 16 periodos de la frecuencia más alta).

Un detalle de por qué la prueba no usa PB2, la salida que de verdad mueve el ciclo de trabajo: en el chip real, OCR1B tiene doble búfer en modo *fast PWM* y el valor nuevo solo entra en el cero del contador, así que sus flancos de subida tampoco dependen del ciclo de trabajo. Pero simavr (el simulador con el que se comprueban estos programas) escribe OCR1B al instante, y al cambiarlo a mitad de periodo se gana o se pierde algún flanco de vez en cuando: con PB2 la prueba saldría 21, 19 en algunos milisegundos y una ganancia de unas décimas que el montaje real no tiene. Usar una salida con OCR fijo deja fuera ese defecto del simulador:

```avr
// cc: -DESPERA=10u -DN_MUESTRAS=256u
// puente: PB1 -> PD4
#include "uart.h"
#include "medida.h"
#include <avr/sleep.h>
#include <util/delay.h>

int main(void) {
    uart_iniciar();
    medida_iniciar();
    OCR1A = 399;           // OC1A (PB1): 20 kHz fijos, con flancos de subida en el cero del Timer1
    TCCR1A |= _BV(COM1A1);
    _delay_ms(5);
    printf("%u cuentas por ms\n", ultimas);  // => 20 cuentas por ms
    printf("ciclo de trabajo: %u y %u\n", lockin_ciclo(64), lockin_ciclo(192));  // => ciclo de trabajo: 560 y 240
    double g, grados;
    medir(4096, &g, &grados);
    int g100 = (int)(g * 100 + 0.5);
    printf("ganancia %d,%02d\n", g100 / 100, g100 % 100);  // => ganancia 0,00
    printf("ISR: %s 800 ciclos\n", isr_max < 800 ? "menos de" : "más de");  // => ISR: menos de 800 ciclos
    cli();
    sleep_mode();
}
```

La interrupción cabe de sobra en los 16 000 ciclos de su milisegundo (sus multiplicaciones de 32 bits son lo más caro), y el bucle principal queda libre para calcular la raíz y el arcotangente en coma flotante al final de cada medida (en avr-gcc, `double` es de 32 bits salvo que se pida otra cosa). El programa que se graba recorre las ocho frecuencias y escribe una línea por cada una; tarda unos 37 s:

```avr
// simular: 30 ms
#include "uart.h"
#include "medida.h"

int main(void) {
    uart_iniciar();
    medida_iniciar();
    printf("f (mHz)  ganancia  fase\n");
    for (uint16_t paso = 32; paso <= 4096; paso *= 2) {
        double g, grados;
        medir(paso, &g, &grados);
        uint32_t mhz = (uint32_t)paso * 1000000UL / 65536UL;
        int g100 = (int)(g * 100 + 0.5);
        printf("%6lu  %3d,%02d  %4d\n", (unsigned long)mhz, g100 / 100, g100 % 100,
               (int)(grados < 0 ? grados - 0.5 : grados + 0.5));
    }
    puente_aplicar(0, 0);
    for (;;) {}
}
```

Antes de grabarlo con el motor conectado, pon la fuente de 12 V con el límite de corriente a 1,5 A, arranca con el eje libre y comprueba con el osciloscopio en PD4 que llegan los flancos del encoder (unos 20 kHz con el motor al 50 %). Si el motor no gira o gira al revés, apaga y revisa: con el motor al revés la velocidad no puede bajar de cero, pero el encoder solo cuenta flancos, así que la medida saldría igual y el sentido no importa para este proyecto; lo que importa es que gire.

<details class="ej" markdown="1">
<summary>Pista: la ganancia sale ruidosa en las frecuencias altas</summary>

A 62,5 Hz, la oscilación de la velocidad es de unos 1,5 flancos por milisegundo de amplitud, menos que la resolución del contador en cada muestra. La detección síncrona lo resuelve promediando: el error de cuantificación, de ±0,5 flancos, no está correlacionado con la referencia y su efecto baja con la raíz de N. Con 4096 muestras, el error típico de la amplitud es de unos 0,29·√(2/4096) ≈ 0,006 flancos por milisegundo, despreciable. Si aun así baila, mira el rozamiento: la reductora tiene juego y rozamiento que cambian a lo largo de la vuelta del eje de salida, y eso sí puede coincidir con alguna frecuencia de la medida. Repite la medida dos veces y compara.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué periodos enteros?</summary>

Si se acumula un número no entero de periodos, la media Y0 (los 20 flancos por milisegundo) no se cancela del todo: el trozo de periodo que sobra aporta Y0 multiplicado por la suma de un seno incompleto, y con Y0 diez veces mayor que la oscilación, el error es grande. Es la **fuga espectral** del capítulo 5, vista desde dentro: la ventana rectangular de N muestras solo es ortogonal a las senoides con un número entero de periodos en ella. Con pasos que son potencias de dos y N = 4096, el periodo (65 536/paso milisegundos) divide siempre a N.
</details>

## Etapa 5: identificar el motor

Con las ocho medidas, el modelo más útil para un lazo de control es el del capítulo 9: un **primer orden con retardo**, K·e^(−sθ)/(1 + sτ). Se identifica en tres pasos que se entienden uno a uno:

1. **K**, la ganancia a la frecuencia más baja (a 0,49 Hz, el primer orden apenas ha empezado a caer).
2. **τ**, despejado del módulo en cada frecuencia: |H| = K/√(1 + ω²τ²), así que τ = √((K/|H|)² − 1)/ω. Las frecuencias muy bajas dan τ imprecisas (K/|H| es casi 1 y la raíz amplifica el error), así que se promedian las de la zona del codo.
3. **θ**, lo que sobra de fase: el primer orden explica −arctan(ωτ), y el retardo, el resto, −ωθ.

```python
motor = [(0.488, 43.08, -2.5), (0.977, 42.97, -5.1), (1.953, 42.51, -10.0), (3.906, 40.83, -19.6),
         (7.812, 35.70, -35.8), (15.625, 25.55, -56.8), (31.25, 14.81, -76.1), (62.5, 7.52, -92.0)]
K = motor[0][1]
taus = [math.sqrt((K / g) ** 2 - 1) / (2 * math.pi * f) for f, g, _ in motor[3:7]]
tau = sum(taus) / len(taus)
thetas = [-(math.radians(fase) + math.atan(2 * math.pi * f * tau)) / (2 * math.pi * f) for f, _, fase in motor[3:]]
theta = sum(thetas) / len(thetas)
print(round(K, 2), round(tau * 1e3, 2), round(theta * 1e3, 2))  # => 43.08 13.8 0.58
print(round(1e3 / P1, 2), round(1e3 / P2, 2))  # => 13.84 0.56
```

τ = 13,8 ms y θ = 0,58 ms. El modelo del capítulo 8 tiene un polo lento de 13,84 ms y uno rápido de 0,56 ms, y el capítulo 9 ya había visto que el polo rápido se comporta como un retardo de su misma constante: la identificación lo recupera sin saber nada de las ecuaciones. El retardo identificado es un poco mayor que 0,56 ms porque la curva de fase de un polo no es exactamente la de un retardo, y el ajuste reparte esa diferencia.

![Diagrama de Bode del motor en dos gráficas, de 0,2 a 200 Hz en escala logarítmica. Arriba, el módulo en decibelios de las cuentas por milisegundo por unidad de ciclo de trabajo: los ocho círculos amarillos de las medidas siguen la curva azul del modelo identificado (K de 43,1, τ de 13,8 ms y retardo de 0,58 ms), plana en unos 33 dB y con el codo marcado en 11,5 Hz. Abajo, la fase: las medidas siguen la curva azul, que baja de 0° a más de −90° en 62,5 Hz y sigue cayendo; una curva gris discontinua, el mismo primer orden sin retardo, se queda en −90°, y la diferencia entre las dos crece con la frecuencia.](figures/11-motor-measured.svg "El Bode medido del motor y el primer orden con retardo identificado")

Con tus medidas reales, haz las mismas cuentas. Lo más probable es que K salga algo menor (el rozamiento de la reductora frena más que la fricción del modelo) y τ algo distinto (la reductora añade inercia, que la alarga, y rozamiento viscoso, que la acorta). Ese K y ese τ son los de **tu** planta, y son los que usarás si le diseñas un lazo de velocidad (capítulos 22 y 28).

## Avería

Un compañero ha escrito su propia `lockin_muestra` y le sale una ganancia idéntica a la de la tabla en todas las frecuencias, pero las fases cada vez más retrasadas: −2,7° a 0,49 Hz, −38,6° a 7,8 Hz, −87,3° a 31,25 Hz y −114,5° a 62,5 Hz. Su código avanza la fase y calcula el ciclo de trabajo **antes** de acumular, y acumula con la referencia nueva.

<details class="ej" markdown="1">
<summary>¿Qué error de fase produce eso, y cómo se reconoce en las medidas sin mirar el código?</summary>

Las diferencias con las fases correctas son −0,2°, −2,8°, −11,2° y −22,5°: proporcionales a la frecuencia. Un error de fase proporcional a f con el módulo intacto es la firma de un **retardo** (capítulo 10): Δφ = −360°·f·θ. Despejando:

```python
for f, mal, bien in ((0.488, -2.7, -2.5), (7.812, -38.6, -35.8), (31.25, -87.3, -76.1), (62.5, -114.5, -92.0)):
    print(f, round(mal - bien, 1), round(-(mal - bien) / (360 * f) * 1e3, 2))
```

```text
0.488 -0.2 1.14
7.812 -2.8 1.0
31.25 -11.2 1.0
62.5 -22.5 1.0
```

Un milisegundo exacto (la primera fila es imprecisa porque el error, de 0,2°, está en el redondeo). Al acumular con la referencia nueva, las cuentas del milisegundo k se multiplican por el ciclo de trabajo que se va a aplicar en el milisegundo k + 1, no por el que las produjo: la referencia va un periodo de muestreo por delante de lo que mide, y el resultado parece un milisegundo más de retraso del motor. La ganancia no cambia, porque un retardo no cambia el módulo.

El arreglo es el orden de `lockin_muestra`: primero acumular con el índice `aplicado`, después avanzar la fase. La lección vale para cualquier sistema muestreado: **un periodo de muestreo de diferencia entre la referencia y la medida es un retardo**, y en un lazo de control ese retardo se come margen de fase (capítulo 24). Si identificaras el motor con estas medidas, le atribuirías 1,6 ms de retardo en lugar de 0,6 ms, y un PID sintonizado para esa planta sería más lento de lo necesario.
</details>

## Para ir más allá

- **Más resolución en velocidad.** Con los dos canales del encoder y una interrupción en cada flanco, se cuenta en cuadratura (×4): 2000 cuentas por vuelta y el sentido de giro, a costa de unas 80 000 interrupciones por segundo. Mide cuánto tiempo de CPU se lleva y si sigue cabiendo la interrupción de 1 kHz.
- **Una amplitud que se adapta.** Con una oscilación de ±20 % a 62,5 Hz, la velocidad apenas se mueve 1,5 flancos por milisegundo. Sube la amplitud con la frecuencia (el motor filtra, así que la velocidad no crece) y compara el ruido de la fase.
- **La corriente.** Con el shunt y el ADC del capítulo 11 de *Potencia*, mide a la vez la respuesta de la corriente al ciclo de trabajo: tiene un cero cerca del origen (capítulo 8) y su Bode sube con la frecuencia hasta el polo lento.
- **La no linealidad.** Repite la medida centrada en el 35 % y en el 65 %, y con amplitudes de ±5 % y ±30 %. Si la planta fuese lineal, los resultados serían iguales; el rozamiento de la reductora y la fricción seca a baja velocidad dirán cuánto no lo es.
- **El Nyquist del motor.** Dibuja las ocho medidas en el plano complejo (capítulo 10) junto con el modelo identificado.

## Solución

<details class="ej" markdown="1">
<summary>Los cálculos, el firmware y por qué cada valor</summary>

**El filtro.** Los valores esperados son los del análisis AC con el MCP6002; con un operacional ideal salen casi iguales por debajo de 3 kHz (el ideal da 1012 Hz y Q = 0,699 exactos). Los márgenes de la tabla salen del Monte Carlo del capítulo 22 de *Analógica*: los condensadores al 5 % mueven el corte unos ±50 Hz y apenas tocan la Q, que depende de cocientes. El ajuste de la etapa 2, con los seis puntos de hasta 3 kHz, da 1012 Hz y 0,705.

**El motor.** La ganancia en continua es la del capítulo 8: k/(R·B + k²) = 45,29 rad/s por voltio, por 12 V del puente, por 500/(2π·1000) flancos por milisegundo por rad/s: 43,25 flancos por milisegundo por unidad de ciclo de trabajo. La fase de −90° cae entre los dos polos, en 57 Hz (capítulo 10), un poco por debajo de 62,5 Hz, donde la medida da −92°. El firmware completo son los cinco ficheros de las etapas 3 y 4: `uart.h` y `puente.h` sin cambios, `lockin.h` (la lógica, compartida con el PC), `medida.h` (los temporizadores y la interrupción) y el programa principal.

Detalles que merece la pena mirar:

- **La resta en 8 bits.** `(uint8_t)(ahora - ultimo)` da las cuentas correctas aunque TCNT0 haya pasado de 255 a 0 entre dos lecturas: la aritmética módulo 256 es la del propio contador. Solo falla si llegan 256 flancos o más en un milisegundo (un motor a más de 3200 rad/s con este encoder).
- **El orden de la interrupción**: leer las cuentas, acumular con la referencia aplicada y solo después calcular el ciclo de trabajo nuevo. Es lo que hace que la medida no tenga retardo de más (la avería).
- **La barrera de `medir`.** El bucle de espera lee `muestras`, que es `volatile`; las sumas de `l` no lo son, y sin el `cli()` (que en avr-libc incluye una barrera de memoria para el compilador) nada impediría que el compilador leyera las sumas antes de que la interrupción las cierre.
- **El retardo de la actualización.** OCR1B se actualiza en el siguiente periodo del PWM (en *fast PWM*, el registro tiene doble búfer y se copia al llegar a BOTTOM), así que el ciclo de trabajo nuevo empieza entre 0 y 50 µs después de la interrupción. A 62,5 Hz, 25 µs de media son 0,6° de retraso, por debajo de lo que la medida distingue.
- **La división entera** de `lockin_ciclo` trunca hacia cero y deja la amplitud un 0,3 % baja, igual en todas las frecuencias: no afecta a τ ni a θ, solo a K, y en una parte en trescientos.
- **El modelo simulado** usa la tensión media del PWM. Con el puente real, las caídas en los MOSFET y en los SS34 durante la recirculación restan unas décimas de voltio que dependen de la corriente; en el capítulo 11 de *Potencia* la simulación completa del puente al 75 % daba 19,6 rpm frente a las que darían 9 V ideales. Esas caídas cambian algo la ganancia y nada la forma.
</details>
