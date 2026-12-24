# Máquinas de estados

Un sumador da siempre la misma salida para las mismas entradas. Un semáforo no: si alguien pulsa el botón de peatones, lo que hace después depende de si el verde de los coches acaba de empezar o ya lleva un rato. Un antirrebote tampoco: el mismo «contacto cerrado» es una pulsación nueva o un rebote según lo que vino antes. Casi todo el firmware tiene ese problema, y la herramienta que lo ordena es la **máquina de estados**.

En *Cómo funciona un ordenador* (capítulo 7) viste qué es una máquina de estados finitos: un registro que guarda el estado y una lógica combinacional que calcula el siguiente. Aquí vas a aprender a **diseñarlas**: del enunciado al diagrama y a la tabla, Moore o Mealy, cómo codificar los estados, cómo montarlas con biestables y escribirlas en C (en el PC y en el ATmega328P), y qué hacer con los estados que «no pueden pasar». Volverán en los capítulos 13, 18, 22 y 24.

## Lógica que se acuerda

Un circuito **combinacional** (capítulo 3) es una función: salida = f(entradas). Uno **secuencial** tiene memoria: salida = f(entradas, historia). La historia completa no cabe en ningún sitio, pero casi nunca hace falta entera: basta con un resumen, lo justo para decidir el futuro. Ese resumen es el **estado**.

Para un semáforo, el estado es «en qué fase está y cuánto lleva en ella»; para un antirrebote, «si el pulsador estaba suelto, pulsado o en duda». Diseñar una máquina de estados es, sobre todo, elegir ese resumen: el mínimo que distingue todas las situaciones que deben reaccionar distinto.

Una máquina de estados síncrona tiene un **registro de estado** (biestables D, capítulo 4) que se actualiza en cada flanco, una **lógica de estado siguiente** combinacional y una **lógica de salida**. Las dos familias clásicas se distinguen por esta última.

## Moore y Mealy

En una máquina de **Moore**, las salidas dependen **solo del estado**. En una de **Mealy**, del estado **y de las entradas** en ese momento.

Las consecuencias prácticas:

- **Moore reacciona un ciclo más tarde.** La entrada cambia el estado en el flanco, y solo entonces cambia la salida. En Mealy, la salida cambia en cuanto cambia la entrada, sin esperar al reloj.
- **Mealy suele necesitar menos estados**, porque la entrada participa en la salida.
- **La salida de Moore es más limpia**: depende solo de biestables que cambian en el flanco. La de Mealy arrastra a la salida cualquier ruido o *glitch* de la entrada (capítulo 3).

Un ejemplo: detectar la secuencia **1, 1, 0** en una entrada leída una vez por ciclo. Mealy necesita tres estados (nada, «1», «1 1») y avisa *en la transición* «1 1» → 0; Moore, un cuarto estado, «1 1 0», que es el que avisa:

```python
MEALY = {  # (estado, entrada) -> (estado siguiente, salida)
    ("nada", 0): ("nada", 0), ("nada", 1): ("1", 0),
    ("1", 0): ("nada", 0),    ("1", 1): ("11", 0),
    ("11", 0): ("nada", 1),   ("11", 1): ("11", 0),
}
MOORE = {  # (estado, entrada) -> estado siguiente; avisa el estado "110"
    ("nada", 0): "nada", ("nada", 1): "1",
    ("1", 0): "nada",    ("1", 1): "11",
    ("11", 0): "110",    ("11", 1): "11",
    ("110", 0): "nada",  ("110", 1): "1",
}

def mealy(bits):
    estado, salidas = "nada", []
    for b in bits:
        estado, z = MEALY[(estado, b)]
        salidas.append(z)
    return salidas

def moore(bits):
    estado, salidas = "nada", []
    for b in bits:
        salidas.append(int(estado == "110"))   # lo que se ve durante este ciclo
        estado = MOORE[(estado, b)]
    return salidas

bits = [1, 1, 0, 1, 1, 1, 0, 0]
print(mealy(bits))  # => [0, 0, 1, 0, 0, 0, 1, 0]
print(moore(bits))  # => [0, 0, 0, 1, 0, 0, 0, 1]
```

Moore avisa un ciclo después. A 16 MHz son 62,5 ns y da igual; en un protocolo que debe responder dentro del mismo bit, no.

## Del enunciado al diagrama y a la tabla

El método funciona igual para un circuito y para un programa:

1. **Escribe el enunciado** con todas las condiciones, también las aburridas («¿y si pulsan durante el rojo?»).
2. **Lista los estados**: cada situación que debe comportarse de forma distinta, con un nombre que se entienda.
3. **Dibuja el diagrama**: un círculo por estado y una flecha por transición, con su condición.
4. **Pásalo a una tabla**: una fila por estado. Una casilla vacía es una pregunta sin respuesta, y ahí están los fallos.

Un paso de peatones con pulsador: los coches tienen verde mientras nadie pulse; si alguien pulsa, el verde dura al menos 3 s desde que empezó, luego 1 s de ámbar y 2 s de verde para los peatones (cortos para que la simulación sea rápida).

![Diagrama de estados del paso de peatones. Tres estados, cada uno con sus luces de coches y de peatones: VERDE (verde / rojo), que es el estado inicial; AMBAR (ámbar / rojo) y PEATONES (rojo / verde). Una flecha va de VERDE a AMBAR con la condición «petición y t ≥ 3 s»; otra de AMBAR a PEATONES con «t ≥ 1 s»; y una flecha curva vuelve de PEATONES a VERDE con «t ≥ 2 s (y se borra la petición)».](figures/05-traffic-light-fsm.svg "El paso de peatones: tres estados y una transición de salida en cada uno")

| Estado | Luces (coches / peatones) | Condición | Siguiente |
|---|---|---|---|
| VERDE | verde / rojo | petición y t ≥ 3 s | AMBAR |
| AMBAR | ámbar / rojo | t ≥ 1 s | PEATONES |
| PEATONES | rojo / verde | t ≥ 2 s | VERDE (borra la petición) |

Dos decisiones que el enunciado no daba hechas: la pulsación se **recuerda** (una variable `peticion`), porque el peatón suelta el botón antes de los 3 s; y **t, el tiempo en el estado actual**, vuelve a cero en cada transición: forma parte del estado, aunque no se dibuje como círculos (serían cientos). Es una máquina de Moore: las luces dependen solo de la fase.

## Codificar los estados

En el diagrama los estados tienen nombres; en el circuito son bits. Hay tres codificaciones habituales:

- **Binaria**: N estados en ⌈log₂ N⌉ biestables. La que menos gasta; la salida hay que decodificarla.
- ***One-hot***: un biestable por estado, con exactamente uno a 1. Gasta biestables, pero la lógica es mínima (la salida «estoy en AMBAR» es un cable). Es la favorita en las FPGA, que tienen biestables de sobra.
- **Gray**: binaria, ordenada para que las transiciones habituales cambien **un solo bit**. Quien lea el estado durante un cambio ve el valor viejo o el nuevo, nunca una mezcla (el cruce entre relojes del capítulo 4).

Con un ciclo de cuatro estados (el semáforo con una fase de «todo en rojo» antes de volver al verde):

```python
CICLO = ["VERDE", "AMBAR", "PEATONES", "TODO_ROJO"]
BINARIA = {e: i for i, e in enumerate(CICLO)}            # 00, 01, 10, 11
GRAY = {e: i ^ (i >> 1) for i, e in enumerate(CICLO)}    # 00, 01, 11, 10
ONE_HOT = {e: 1 << i for i, e in enumerate(CICLO)}       # 0001, 0010, 0100, 1000

def bits_que_cambian(codigo):
    pares = zip(CICLO, CICLO[1:] + CICLO[:1])
    return [bin(codigo[a] ^ codigo[b]).count("1") for a, b in pares]

print(bits_que_cambian(BINARIA))  # => [1, 2, 1, 2]
print(bits_que_cambian(GRAY))  # => [1, 1, 1, 1]
print(bits_que_cambian(ONE_HOT))  # => [2, 2, 2, 2]
```

En binario, de AMBAR (01) a PEATONES (10) cambian dos bits; como dos biestables nunca conmutan exactamente a la vez, durante unos nanosegundos el estado vale 00 o 11, y una salida decodificada de él puede dar un pulso espurio. Con Gray no pasa. En software la codificación da casi igual: la variable del `enum` cambia de un golpe.

## La máquina en hardware

El detector de «1, 1, 0» de Moore tiene cuatro estados: caben en dos biestables. Elige la codificación nada = 00, «1» = 01, «11» = 11 y «110» = 10 (Gray a lo largo del camino que detecta). Escribe la tabla de estado siguiente bit a bit y saca las ecuaciones como en el capítulo 3:

| Q1 Q0 | x = 0 | x = 1 | Salida Z |
|---|---|---|---|
| 00 (nada) | 00 | 01 | 0 |
| 01 («1») | 00 | 11 | 0 |
| 11 («11») | 10 | 11 | 0 |
| 10 («110») | 00 | 01 | 1 |

Q0 siguiente vale 1 en toda la columna x = 1 y nunca en la otra: **D0 = x**. Q1 siguiente vale 1 en (01, x = 1), (11, x = 0) y (11, x = 1): **D1 = Q0 · (x + Q1)**. La salida es **Z = Q1 · ¬Q0**. Antes de montar, compruébalo con todas las combinaciones:

```python
TABLA = {  # (q1, q0, x) -> (q1 siguiente, q0 siguiente)
    (0, 0, 0): (0, 0), (0, 0, 1): (0, 1),
    (0, 1, 0): (0, 0), (0, 1, 1): (1, 1),
    (1, 1, 0): (1, 0), (1, 1, 1): (1, 1),
    (1, 0, 0): (0, 0), (1, 0, 1): (0, 1),
}

def siguiente(q1, q0, x):
    return (q0 & (x | q1), x)

print(all(siguiente(*k) == v for k, v in TABLA.items()))  # => True
```

En la mesa serían un 74HC74 (dos biestables D con el mismo reloj), una AND y una OR para D1, y un inversor y otra AND para Z. La entrada x debe respetar el *setup* (capítulo 4); si viene de un pulsador, se sincroniza antes con dos biestables. Las ecuaciones salieron sencillas por la codificación elegida; con otra asignación salen más puertas.

## La máquina en software: un `switch`

En C, una máquina de estados es un `enum`, una variable con el estado actual y un `switch` que, en cada paso, mira las entradas y decide el siguiente. El ejemplo que te acompañará todo el libro es el **antirrebote por software**: el rebote que filtraste con un RC en el capítulo 18 de *Circuitos*, filtrado por un programa que lee el pin una vez por milisegundo y solo cree un cambio que se mantiene **cinco lecturas seguidas**:

- **SUELTO**: si lee «pulsado», pasa a QUIZA_PULSADO y empieza a contar.
- **QUIZA_PULSADO**: si vuelve a leer «suelto», era un rebote: vuelve a SUELTO. Si lleva cinco lecturas «pulsado», pasa a PULSADO y **avisa** (es la pulsación).
- **PULSADO** y **QUIZA_SUELTO**: lo mismo al revés, sin avisar.

![Diagrama de estados del antirrebote por software. Cuatro estados en cuadro: SUELTO (el inicial) arriba a la izquierda, QUIZA_PULSADO arriba a la derecha, PULSADO abajo a la derecha y QUIZA_SUELTO abajo a la izquierda. De SUELTO a QUIZA_PULSADO: «lee pulsado: cuenta = 1»; de vuelta, de QUIZA_PULSADO a SUELTO: «lee suelto: era un rebote». De QUIZA_PULSADO a PULSADO: «5 lecturas pulsado: avisa (pulsación)». De PULSADO a QUIZA_SUELTO: «lee suelto: cuenta = 1»; de QUIZA_SUELTO a PULSADO: «lee pulsado: era un rebote». De QUIZA_SUELTO a SUELTO: «5 lecturas suelto». En los demás casos, la máquina se queda en su estado.](figures/05-debounce-fsm.svg "El antirrebote: dos estados firmes y dos de duda")

El aviso ocurre en una transición: es una salida de tipo Mealy. Y la lógica se puede probar en el PC, con lecturas inventadas, antes de tocar el chip:

```c
#include <stdio.h>
#include <stdint.h>

typedef enum { SUELTO, QUIZA_PULSADO, PULSADO, QUIZA_SUELTO } Estado;
#define MUESTRAS 5

static Estado estado = SUELTO;
static uint8_t cuenta;

// Un paso por milisegundo. Devuelve 1 cuando se confirma una pulsación.
static int paso(int pulsado) {
    switch (estado) {
    case SUELTO:
        if (pulsado) { estado = QUIZA_PULSADO; cuenta = 1; }
        break;
    case QUIZA_PULSADO:
        if (!pulsado) estado = SUELTO;
        else if (++cuenta >= MUESTRAS) { estado = PULSADO; return 1; }
        break;
    case PULSADO:
        if (!pulsado) { estado = QUIZA_SUELTO; cuenta = 1; }
        break;
    case QUIZA_SUELTO:
        if (pulsado) estado = PULSADO;
        else if (++cuenta >= MUESTRAS) estado = SUELTO;
        break;
    }
    return 0;
}

int main(void) {
    // 1 = contacto cerrado: rebota al pulsar (ms 2 a 5) y al soltar (ms 16 a 18)
    const int lecturas[] = {0, 0, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0};
    int n = sizeof lecturas / sizeof lecturas[0], avisos = 0, cuando = -1;
    for (int ms = 0; ms < n; ms++) {
        if (paso(lecturas[ms])) { avisos++; cuando = ms; }
    }
    printf("%d pulsación en el ms %d\n", avisos, cuando);  // => 1 pulsación en el ms 8
    printf("estado final: %d\n", estado);  // => estado final: 0
}
```

Una pulsación, confirmada en el milisegundo 8 (el contacto quedó firme en el 4), y vuelta a SUELTO tras el rebote de soltar. El precio es ese **retardo** de cinco milisegundos, imperceptible para una persona.

## Y en el ATmega328P

En el microcontrolador, el `switch` es igual; cambia de dónde salen las entradas y adónde van las salidas. Eso es GPIO, del capítulo 12; aquí bastan cuatro piezas:

- `DDRB = _BV(PB0) | …;` configura esos pines del puerto B como salidas; `PORTB = …` los pone a 1 (5 V) o a 0.
- `PORTD |= _BV(PD2);` con el pin como entrada (lo es tras el reset) activa su resistencia de *pull-up* interna: suelto, el pin lee 1; un pulsador a masa lo lleva a 0. `PIND & _BV(PD2)` lee su nivel.
- `_delay_ms(10)` (de `util/delay.h`) espera contando ciclos: una espera ocupada que en los capítulos 14 y 24 sustituirás por un temporizador.
- La salida de texto va por la UART con el `uart.h` del capítulo 10, que de momento puedes usar sin mirar dentro:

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

El semáforo es la tabla traducida, con un *tick* de 10 ms. No necesita antirrebote: un rebote solo activa otra vez la petición. El simulador no tiene pulsador, pero la directiva `// entrada:` fija el nivel de PD2 (D2 en un Arduino) en el tiempo: dos pulsaciones, a 1 s y a 9,2 s.

```avr
// entrada: PD2 = 1; PD2 = 0 @ 1 s; PD2 = 1 @ 1,2 s; PD2 = 0 @ 9,2 s; PD2 = 1 @ 9,3 s
#include "uart.h"
#include <util/delay.h>

// Tiempos en ticks de 10 ms.
#define T_VERDE_MIN 300
#define T_AMBAR 100
#define T_PEATONES 200

typedef enum { VERDE, AMBAR, PEATONES } Estado;

// Moore: las luces dependen solo del estado.
static const uint8_t LUCES[] = {
    [VERDE] = _BV(PB0) | _BV(PB4),     // coches: verde; peatones: rojo
    [AMBAR] = _BV(PB1) | _BV(PB4),
    [PEATONES] = _BV(PB2) | _BV(PB3),
};
static const char *const NOMBRE[] = {"VERDE", "AMBAR", "PEATONES"};

int main(void) {
    uart_iniciar();
    DDRB = _BV(PB0) | _BV(PB1) | _BV(PB2) | _BV(PB3) | _BV(PB4);
    PORTD |= _BV(PD2);                       // pull-up del pulsador
    Estado estado = VERDE;
    uint16_t t = 0;                          // ticks en el estado actual
    uint8_t peticion = 0;                    // alguien pulsó y espera
    for (uint16_t tick = 0; tick < 950; tick++) {
        if (!(PIND & _BV(PD2))) peticion = 1;
        Estado siguiente = estado;
        switch (estado) {
        case VERDE:
            if (peticion && t >= T_VERDE_MIN) siguiente = AMBAR;
            break;
        case AMBAR:
            if (t >= T_AMBAR) siguiente = PEATONES;
            break;
        case PEATONES:
            if (t >= T_PEATONES) { siguiente = VERDE; peticion = 0; }
            break;
        }
        if (siguiente != estado) {
            estado = siguiente;
            t = 0;
            printf("%u.%02u s: %s\n", tick / 100, tick % 100, NOMBRE[estado]);
        }
        t++;
        PORTB = LUCES[estado];
        _delay_ms(10);
    }
}
```

La primera pulsación, con el verde recién empezado, espera a cumplir los 3 s; la segunda llega con el verde puesto desde hace más de 3 s, y el ámbar sale en el *tick* siguiente. El simulador da:

```text
3.00 s: AMBAR
4.00 s: PEATONES
6.00 s: VERDE
9.15 s: AMBAR
```

¿Por qué 9,15 s si se pulsó a 9,2 s? Porque el programa cuenta *ticks*, no tiempo: los `printf` anteriores bloquearon el bucle mientras enviaban sus 45 caracteres (unos 47 ms a 9600 baudios, capítulo 20), y esos milisegundos no se contaron. Para un semáforo da igual; para un reloj, no: por eso el *tick* acabará saliendo de un temporizador (capítulos 14 y 24).

## Estados imposibles

Con dos biestables para tres estados sobra un código; con *one-hot* de cuatro biestables, 12 de los 16 valores son ilegales. Nadie los escribe a propósito, pero aparecen: al arrancar sin reset, con una bajada de tensión, con una entrada asíncrona que viola el *setup* (capítulo 4) o, en software, con un *array* desbordado que pisa la variable de estado. La pregunta es **qué hace la máquina si pasan**:

1. **Todo estado ilegal debe llevar a uno legal**, a ser posible al más seguro (en el semáforo, rojo para todos). En hardware, eso es definir el estado siguiente de los códigos sobrantes en lugar de dejarlos «indiferentes» en el mapa de Karnaugh, y conectar el reset de los biestables.
2. **En software, el `default` es para los valores corruptos, no para los olvidos.** Si hay un `case` por cada valor del `enum` y **no** hay `default`, `-Wall` (la opción `-Wswitch` de GCC) avisa cuando añades un estado y olvidas tratarlo. Un `default: break;` silencia ese aviso. Los valores corruptos se tratan **antes** del `switch` (`if (estado > ULTIMO) estado = SEGURO;`), o se compila con `-Wswitch-enum`, que avisa aunque haya `default`.

Y un estado legal del que no se sale nunca es igual de malo: cada condición de salida debe poder cumplirse. Un `t == 300` en lugar de `t >= 300` falla en cuanto `t` se salta el 300 una vez.

## En la mesa

Monta el semáforo en tu placa con ATmega328P: cinco LED con su resistencia de 330 Ω en serie hacia masa, y un pulsador entre PD2 y masa (el *pull-up* interno se encarga del resto). Un LED rojo cae unos 2 V y se lleva unos (5 − 2)/330 ≈ 9 mA; uno verde de InGaN cae más de 3 V y se lleva menos de la mitad (si brilla poco, baja su resistencia). Todo muy por debajo de lo que admite un pin; lo calcularás bien en el capítulo 6.

![Esquema del semáforo en la placa. Cinco patillas del ATmega328P van cada una por una resistencia de 330 Ω y un LED a masa: PB0 (D8) al verde de coches, PB1 (D9) al ámbar de coches, PB2 (D10) al rojo de coches, PB3 (D11) al verde de peatones y PB4 (D12) al rojo de peatones. PD2 (D2) va por un pulsador a masa, con el pull-up interno de PD2 activado.](figures/05-traffic-light-wiring.svg "Cinco LED con su resistencia y un pulsador a masa")

Graba el firmware de la sección anterior (capítulo 10). Lo que esperas ver: verde de coches y rojo de peatones al arrancar; tras pulsar, el ámbar a los 3 s del arranque, 1 s de ámbar, 2 s de verde de peatones y vuelta al verde. Cada impresión alarga unos milisegundos lo que tarda la fase siguiente; sin ellas, los tiempos serían los nominales con la tolerancia del resonador o el cristal de tu placa (capítulo 4). En el monitor serie (capítulo 10) verás las mismas líneas que en la simulación.

## Avería

Alguien añade al semáforo un segundo de **todo en rojo** tras el verde de peatones: `TODO_ROJO` en el `enum`, su entrada en `LUCES` (`_BV(PB2) | _BV(PB4)`) y en `NOMBRE`, y `siguiente = TODO_ROJO` en la transición de PEATONES. Su versión del `switch` tenía un `default: break;` «por si acaso», y compila con `-Wall -Wextra -Werror` sin un aviso. En la placa, el semáforo pasa por ámbar, peatones, todo en rojo… y se queda en rojo para siempre. El monitor serie muestra `6.00 s: TODO_ROJO` y nada más; pulsar no cambia nada.

<details class="ej" markdown="1">
<summary>Diagnóstico y arreglo</summary>

El bucle sigue dando vueltas, pero en TODO_ROJO ningún `case` coincide, el `default: break;` no hace nada y `siguiente` sigue valiendo `estado`. Es una **transición que falta**: en la tabla, la fila TODO_ROJO está vacía.

El arreglo es añadir el caso:

```text
case TODO_ROJO:
    if (t >= T_TODO_ROJO) siguiente = VERDE;
    break;
```

con `#define T_TODO_ROJO 100`, y quitar el `default: break;`: sin él, la próxima vez que alguien olvide un `case`, `-Wall` dirá *enumeration value 'X' not handled in switch* y `-Werror` parará la compilación. Al revisar una máquina de estados (tuya o de una IA), escribe la tabla con una fila por estado y comprueba que ninguna está vacía.
</details>

## Resumen

- Una máquina de estados resume la historia en un **estado**: lo mínimo que distingue las situaciones que reaccionan distinto.
- **Moore**: salidas del estado, limpias y un ciclo más tarde. **Mealy**: salidas del estado y de la entrada, inmediatas y con menos estados, pero arrastran el ruido de la entrada.
- Método: enunciado → estados → diagrama → **tabla**. Una casilla vacía es un fallo esperando su momento.
- Codificación: **binaria** (pocos biestables), ***one-hot*** (lógica mínima y rápida), **Gray** (un bit por transición: sin estados intermedios espurios).
- En hardware: biestables D y las ecuaciones de la tabla, comprobadas con todas las combinaciones. En software: `enum` + `switch`, probado en el PC antes de ir al chip.
- Los **estados imposibles** pasan: cada uno debe llevar a uno legal y seguro. En C, sin `default`, para que `-Wswitch` avise de los olvidos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el detector de «1, 1, 0» de Mealy necesita tres estados y el de Moore cuatro?</summary>

En Moore la salida es una propiedad del estado: tiene que existir un estado «acabo de ver 1, 1, 0». En Mealy va en la flecha: «estoy en "11" y entra un 0» basta para avisar en ese ciclo. El precio es que la salida de Mealy sigue a la entrada, pulsos espurios incluidos. Si va a algo sensible (una interrupción, un reloj), se prefiere Moore o se registra la salida de Mealy con un biestable, que la convierte, de hecho, en Moore.
</details>

<details class="ej" markdown="1">
<summary>2. Cambia el antirrebote del PC para que avise también al soltar, con otro valor de retorno, y pruébalo</summary>

Devuelve un código distinto en la transición QUIZA_SUELTO → SUELTO y cuenta en `main` los 1 y los 2 por separado:

```text
case QUIZA_SUELTO:
    if (pulsado) estado = PULSADO;
    else if (++cuenta >= MUESTRAS) { estado = SUELTO; return 2; }
    break;
```

Con la secuencia del ejemplo, la suelta se confirma en el milisegundo 22: el último rebote (un 1) está en el 17, el contacto queda abierto desde el 18 y la quinta lectura seguida a 0 es la del 22. Con las dos transiciones puedes medir cuánto dura una pulsación (larga frente a corta), otra máquina por encima de esta. La máquina no ha cambiado de estados, solo de salidas.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te genera un antirrebote que usa <code>if (estado == PULSADO &amp;&amp; !pulsado) estado = SUELTO;</code> y nada más. ¿Qué le falta?</summary>

Le faltan los estados de duda. Con solo SUELTO y PULSADO, cada rebote es una transición: cuatro rebotes, cuatro pulsaciones. Lo que filtra es exigir que la lectura se mantenga un tiempo, y eso necesita memoria: el contador, que forma parte del estado. Pruébalo en el PC con «1, 0, 1, 0, 1, 1, 1, 1, 1» (debe contar una pulsación) y con un ruido de una sola lectura con el pulsador quieto (no debe contar ninguna).
</details>
