# Proyecto: un relé digital de sobreintensidad

Los capítulos 17 y 18 han tratado el relé como una caja que mide, compara y dispara. Dentro de esa caja hay un microcontrolador que, mil veces por segundo o más, recibe una muestra de cada corriente, estima su fasor y decide. En este proyecto vas a construir esa caja para el relé R1 del capítulo 17, el de la cabecera del alimentador de referencia: primero en Python, con enteros, como referencia; después en C, comprobado en el PC con GCC y Clang, y por último en el ATmega328P, simulado en simavr, con el tiempo de cada muestra medido en ciclos de reloj.

Repasa la DFT de un ciclo (capítulo 18), las curvas de la IEC 60255-151 y los ajustes de R1 (capítulo 17), la coma fija del capítulo 16 de *Señales y control* y las interrupciones y temporizadores del ATmega (capítulos 13 y 14 de *Electrónica digital y microcontroladores*).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que sepas explicar cada desplazamiento de bits y cada redondeo, porque en un relé de verdad son los que deciden si un alimentador se queda sin servicio. Consulta los capítulos citados y la hoja de datos del ATmega328P cuando te haga falta. Si te atascas más de media hora en una etapa, abre la pista; la solución, solo al final.

## Qué vas a construir

Un relé con dos funciones, la 51 (tiempo inverso, curva normal inversa) y la 50 (instantánea), con los ajustes de R1: arranque de 360 A, TMS = 0,14 e instantáneo de 3940 A primarios, con un TI de 400/5 A. Cada milisegundo llega una muestra de la corriente de una fase, ya convertida por el ADC de 10 bits. Una resistencia de carga en el secundario y un amplificador centrado en 2,5 V dejan la escala así: **una cuenta son 5/32 A de pico del secundario**, de modo que el fondo de escala (±512 cuentas) son ±80 A de pico, unos 4500 A eficaces primarios, un poco más que el instantáneo. En el ATmega, un temporizador marca el milisegundo; en las pruebas, las muestras salen de una tabla del seno en la flash en lugar del ADC.

```py
rele = Rele(is_q4=461, i50_q4=5043, tms100=14)
for n in range(2000):
    evento = rele.paso(senal(n, 100, 8, 343))   # carga de 74 A y, desde n = 100, falta de 3031 A
    if evento:
        print(n - 100, evento)
```

```text
3 1
458 2
```

El relé arranca (evento 1) a los 3 ms de la falta y dispara por la 51 (evento 2) a los 458 ms; la curva de la IEC da 450 ms. La diferencia, 8 ms, es lo que tarda la ventana de la DFT en llenarse de muestras de falta. El firmware hace lo mismo y lo cuenta por la UART.

![Diagrama de bloques del firmware del relé. Un recuadro grande representa la interrupción del Timer1, que se ejecuta cada milisegundo (16 000 ciclos). Dentro, una fila superior de izquierda a derecha: la muestra x (del ADC o de la tabla del seno), la ventana circular de 20 muestras, la DFT de un ciclo (re e im, de Q15 a Q4) y la raíz cuadrada entera, que da el valor eficaz I en Q4. De la raíz baja una flecha a la pregunta «¿I ≥ I50?», el instantáneo. Si la respuesta es no, la fila inferior sigue de derecha a izquierda: M = I/Is en Q8 con la tabla y la interpolación, el integrador, que dispara al llegar a TMS·100·2²⁰, y, por la salida marcada 51, el bloque de disparo, que pone PB0 a uno y deja un evento. Si la respuesta es sí, una flecha por debajo de la fila lleva directamente al disparo. Fuera de la interrupción, una flecha discontinua lleva el evento al bucle principal, que lo recoge junto con su número de muestra (variables volatile) y lo pasa a la UART de 9600 baudios, que escribe líneas como «3031 A: arranque 3 ms, 51 a 458 ms».](figures/19-relay-firmware.svg "Lo que hace el relé con cada muestra: ventana, DFT, raíz, curva e integrador")

## Las pruebas

Escribe cinco piezas: `senal(n, n0, a_antes, a_despues)`, `isqrt(v)`, `magnitud(ventana)`, `tasa(m)` y la clase `Rele(is_q4, i50_q4, tms100)` con su método `paso(x)`, que devuelve 0 (nada), 1 (arranque), 2 (disparo de la 51) o 3 (disparo de la 50), y sus atributos `acumulado`, `arrancado` y `disparado`. Cada etapa explica qué tiene que hacer cada una. Las pruebas:

```python
import math


def comprobar(senal, isqrt, magnitud, tasa, Rele):
    # Etapa 1: la señal de prueba, en cuentas del ADC, recortada como él
    assert [senal(n, 0, 0, 343) for n in range(6)] == [0, 106, 202, 277, 326, 343]
    assert senal(5, 0, 0, 651) == 511 and senal(15, 0, 0, 651) == -512
    assert senal(5, 10, 8, 343) == 8 and senal(25, 10, 8, 343) == 343
    # Etapa 2: la DFT de un ciclo en coma fija
    assert [isqrt(v) for v in (0, 1, 15, 16, 2**32 - 1)] == [0, 1, 3, 4, 65535]
    assert magnitud([100] * 20) == 0
    for a in (8, 142, 343, 500):
        ventana = [senal(n, 0, 0, a) for n in range(20)]
        assert abs(magnitud(ventana) - a * 16 / math.sqrt(2)) <= 2
        assert all(abs(magnitud(ventana[k:] + ventana[:k]) - magnitud(ventana)) <= 2 for k in range(20))
    # Etapa 3: la curva en una tabla
    assert tasa(256) == 0 and tasa(100) == 0
    assert tasa(512) == 10455 and tasa(272) == 883 and tasa(10**6) == 46247
    assert all(tasa(m) < tasa(m + 1) for m in range(256, 5120))
    assert -(-(14 << 20) // tasa(5 * 256)) == 600
    # Etapa 4: el relé

    def eventos(a, n_falta=2000, a_despues=8):
        rele = Rele(461, 5043, 14)
        salida = []
        for n in range(100 + n_falta + 500):
            x = senal(n, 100, 8, a) if n < 100 + n_falta else senal(n, 0, 0, a_despues)
            e = rele.paso(x)
            if e:
                salida.append((n - 100, e))
        return salida, rele

    assert eventos(8)[0] == []
    assert eventos(343)[0] == [(3, 1), (458, 2)]
    assert eventos(651)[0] == [(2, 1), (15, 3)]
    salida, rele = eventos(343, n_falta=300)
    assert salida == [(3, 1)] and rele.acumulado == 0 and not rele.arrancado
    for a in (51, 142, 276, 343, 407):
        (ms, _), = [ev for ev in eventos(a, 6000)[0] if ev[1] == 2]
        m = a / (math.sqrt(2) * 6.4) * 80 / 360
        t = 0.14 * 0.14 / (m**0.02 - 1)
        assert abs(ms / 1000 - t) <= 0.02 * t + 0.02, (a, ms, t)
    return "todas las pruebas superadas"
```

## Etapa 1: la señal de prueba

Antes de procesar nada hace falta algo que procesar, y que sea igual en Python, en el PC y en el ATmega, bit a bit. `senal(n, n0, a_antes, a_despues)` da la muestra `n` de una senoidal de 50 Hz muestreada a 1 kHz, con amplitud de pico `a_antes` cuentas antes de la muestra `n0` y `a_despues` desde ella. Se calcula con una tabla de 20 valores del seno en Q15, `SENO[k] = round(32767·sen(2πk/20))`, y redondeo: `(a·SENO[n % 20] + 16384) >> 15`. El resultado se recorta a −512…511, lo que puede dar un ADC de 10 bits centrado. Para pasar de corriente primaria a amplitud: `a = I/80·√2·6,4`, redondeado; la carga de 74 A son 8 cuentas y la falta de 3031 A, 343.

<details class="ej" markdown="1">
<summary>Pista: por qué una tabla y no `math.sin`</summary>

Porque el ATmega no debe calcular senos en tiempo real y, sobre todo, porque las tres versiones tienen que dar las mismas muestras para que sus resultados se puedan comparar al milisegundo. Con una tabla de enteros y una operación entera, Python, GCC, Clang y avr-gcc obtienen exactamente lo mismo. El `>> 15` de Python redondea hacia menos infinito con números negativos; el de C con un `int32_t` negativo depende de la implementación, pero GCC, Clang y avr-gcc hacen desplazamiento aritmético, que da lo mismo. Súmale 16384 (media unidad en Q15) antes de desplazar para redondear en lugar de truncar.
</details>

## Etapa 2: la DFT en coma fija

`magnitud(ventana)` recibe las 20 últimas muestras, la más antigua primero, y devuelve el valor eficaz de la componente de 50 Hz en **dieciseisavos de cuenta** (Q4). Es la DFT de un ciclo del capítulo 18 con enteros:

- Los coeficientes: `COEF[k] = round(√2/20 · 2^15 · sen(2πk/20))`. El factor `√2/20` va dentro, para que el módulo salga directamente en valor eficaz; el coseno es el mismo seno desplazado cinco posiciones, `COEF[(k + 5) % 20]`.
- Las sumas `re = Σ x[k]·COEF[(k+5) % 20]` e `im = Σ x[k]·COEF[k]` quedan en Q15; con `>> 11` pasan a Q4.
- El módulo es `isqrt(re² + im²)`, la parte entera de la raíz cuadrada, calculada con enteros.

`isqrt(v)` tiene que funcionar para cualquier entero de 32 bits sin signo y devolver `floor(√v)`.

<details class="ej" markdown="1">
<summary>Pista: ¿caben los números en 32 bits?</summary>

Haz la cuenta del peor caso antes de escribir el C. Una muestra cabe en ±512 y un coeficiente en ±2317: cada producto, menos de 1,2 millones, y veinte, menos de 24 millones, muy lejos de 2^31. Tras el `>> 11`, `re` e `im` no pasan de unas 11 600, y sus cuadrados suman menos de 2,7·10^8, que cabe en un `uint32_t` (y en un `int32_t`). Si no hubieras metido el `√2/20` en los coeficientes, las sumas serían unas catorce veces mayores y sus cuadrados ya no cabrían: por eso se escala antes y no después.
</details>

<details class="ej" markdown="1">
<summary>Pista: la raíz cuadrada entera</summary>

El método «bit a bit» es el de la raíz a mano en base 4: empieza por la mayor potencia de 4 que no pase de `v` y, en cada paso, prueba si el bit siguiente del resultado cabe. Solo usa sumas, restas y desplazamientos, y hace 16 vueltas como mucho para 32 bits: es determinista y rápido en un procesador de 8 bits sin división. `math.isqrt` de Python sirve para comprobar la tuya.
</details>

## Etapa 3: la curva en una tabla

El relé no puede evaluar `M^0,02` en cada muestra. Lo que hace es **integrar**: en cada milisegundo suma al acumulador la fracción de la curva que corresponde a la corriente de ese momento, `1 ms / t(M)`, y dispara cuando la suma llega a uno. Con corriente constante dispara en `t(M)`, como la fórmula; con corriente que cambia, como un disco de inducción, que avanza más deprisa cuanto más corriente hay.

Para TMS = 1, el avance por milisegundo, escalado por `100·2^20`, es `TABLA[k] = round(100·2^20 · 10⁻³ · ((1 + k/8)^0,02 − 1)/0,14)`, para `k` de 0 a 152 (M de 1 a 20 en pasos de 1/8). El umbral de disparo es `TMS·100·2^20`, que con el TMS en centésimas es `tms100 << 20`. `tasa(m)` recibe `M` en Q8 (256 es M = 1), devuelve 0 si `m ≤ 256`, interpola linealmente entre los dos valores de la tabla que lo rodean y, por encima de M = 20, se queda en el último valor.

<details class="ej" markdown="1">
<summary>Pista: el índice y la fracción</summary>

Con `d = m − 256`, cada paso de la tabla son 256/8 = 32 unidades de `d`: el índice es `d >> 5` y la fracción, `d & 31`, en treintaidosavos. La interpolación es `TABLA[k] + ((TABLA[k+1] − TABLA[k])·f >> 5)`. La tabla sale de `pow` con números de coma flotante, pero se calcula **una vez**, al arrancar: lo que se hace en cada muestra son una resta, dos desplazamientos, una multiplicación y una suma. Prueba qué pasa si la tabla va de 1 en 1 en vez de 1/8 en 1/8: entre M = 1 y M = 2 la curva cambia tanto que la interpolación lineal se equivoca en más de un 10 %.
</details>

## Etapa 4: el relé

`Rele(is_q4, i50_q4, tms100)` guarda la ventana de 20 muestras (a cero al empezar), el acumulador y dos indicadores. En cada `paso(x)`:

1. Mete `x` en la ventana y saca la más antigua.
2. Si ya ha disparado, devuelve 0 sin hacer nada más: el disparo se mantiene hasta que alguien lo repone.
3. Calcula la magnitud. Si llega a `i50_q4`, dispara la 50 (devuelve 3).
4. Calcula `m = (I << 8) // is_q4`. Si `m ≤ 256`, la corriente no llega al arranque: pone el acumulador a cero (reposición instantánea), `arrancado` a falso y devuelve 0.
5. Suma `tasa(m)` al acumulador. Si llega al umbral, dispara la 51 (devuelve 2). Si no, y es la primera muestra por encima del arranque, devuelve 1.

Los ajustes de R1 en estas unidades: `is_q4 = round(4,5 A · 6,4 · 16) = 461` (360 A primarios son 4,5 A secundarios eficaces), `i50_q4 = round(49,25 · 102,4) = 5043` y `tms100 = 14`. Si todo va bien, sus disparos caen así sobre la curva de R1:

![Gráfica doble logarítmica del tiempo de disparo frente a la corriente primaria de falta, de 0,3 a 7 kA y de 0,01 a 10 s. Una curva gris gruesa es la característica teórica de R1: normal inversa con 360 A de arranque y TMS 0,14, que baja de 10 s cerca de 0,38 kA a 0,40 s en 3,94 kA, donde cae verticalmente hasta el instantáneo. Doce puntos azules son los disparos del relé digital simulado: de 4,36 s con 450 A a 0,42 s con 3600 A, todos sobre la curva o un poco por encima, y, con 4200 y 5753 A, dos puntos a 17 y 15 ms, los disparos del instantáneo.](figures/19-trip-times.svg "Los disparos del relé digital caen sobre la curva de R1; los dos últimos son del instantáneo")

<details class="ej" markdown="1">
<summary>Pista: por qué el relé tarda más que la fórmula</summary>

La prueba de tiempos admite un 2 % más 20 ms. El 2 % cubre la cuantificación: la amplitud es un entero de cuentas, la magnitud tiene un error de ±2 dieciseisavos y la tabla se interpola. Los 20 ms cubren la ventana: durante el primer ciclo de la falta, la DFT mezcla muestras de carga y de falta, y la magnitud sube poco a poco, así que el integrador avanza más despacio que con la corriente final. Las hojas de características de los relés reales también dan la precisión del tiempo de disparo como un porcentaje más un error absoluto mínimo.
</details>

## Etapa 5: a C y al ATmega

Pasa el relé a C en un `rele.h` que compilen igual el PC y el ATmega: tipos de `<stdint.h>` con su tamaño exacto, la ventana como búfer circular (un índice que da la vuelta, en lugar de desplazar las 20 muestras) y la tabla en un `uint32_t[153]` que se rellena al arrancar. Comprueba en el PC que da los mismos eventos que Python. Después, en el ATmega: el Timer1 en modo CTC y sin preescalado genera una interrupción cada 16 000 ciclos (1 ms a 16 MHz), y en ella se lee la muestra y se llama a `rele_paso`. Como el contador cuenta ciclos, leerlo antes y después de `rele_paso` mide cuánto tarda; el peor caso tiene que caber holgadamente en los 16 000 ciclos del periodo, porque la interrupción siguiente no espera.

<details class="ej" markdown="1">
<summary>Pista: qué hace la interrupción y qué hace el bucle principal</summary>

La interrupción solo hace lo que no puede esperar: tomar la muestra, procesarla y, si hay disparo, poner a uno el pin del interruptor. Escribir por la UART a 9600 baudios cuesta un milisegundo por carácter: si `printf` estuviera dentro de la interrupción, se perderían decenas de muestras. Por eso la interrupción deja el evento y su número de muestra en variables `volatile` y el bucle principal los recoge con las interrupciones desactivadas un instante (para leer los dos de una vez, sin que cambien a medias) y los escribe. Es la misma separación que en un relé real entre la protección, que corre con prioridad máxima, y el registro de eventos y la comunicación con el SCADA, que pueden esperar.
</details>

## Para ir más allá

- **DFT recursiva**: en vez de recalcular las 20 sumas en cada muestra, suma la contribución de la muestra que entra y resta la de la que sale. Son dos multiplicaciones por muestra en vez de cuarenta; a cambio, los errores de redondeo se acumulan si no se hace con cuidado.
- **Filtro mímico** delante de la DFT (capítulo 18): mete en `senal` una componente continua que decae y mide cuánto se adelanta el instantáneo sin el filtro.
- **Reposición temporizada**: con la reposición instantánea, una falta intermitente que cae por debajo del arranque un milisegundo pierde todo lo acumulado. Haz que el acumulador baje con una curva de reposición en lugar de ponerse a cero.
- **Tres fases y el 51N**: tres ventanas, tres magnitudes y la corriente residual `3I0 = Ia + Ib + Ic` (capítulo 17), muestra a muestra. Mide si sigue cabiendo en el milisegundo.
- **El ADC de verdad**: arranca la conversión en la interrupción del Timer1, como en el capítulo 16 de *Señales y control*, y comprueba con la directiva `adc` del banco de pruebas que una tensión continua en ADC0 da magnitud cero.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

La referencia en Python, con los mismos enteros que irán al C:

```python
N = 20
SENO = [round(32767 * math.sin(2 * math.pi * k / N)) for k in range(N)]
COEF = [round(math.sqrt(2) / N * 32768 * math.sin(2 * math.pi * k / N)) for k in range(N)]
TABLA = [round(100 * 2**20 * 1e-3 * ((1 + k / 8) ** 0.02 - 1) / 0.14) for k in range(153)]
NADA, ARRANQUE, DISPARO_51, DISPARO_50 = 0, 1, 2, 3


def senal(n, n0, a_antes, a_despues):
    a = a_antes if n < n0 else a_despues
    return max(-512, min(511, (a * SENO[n % N] + 16384) >> 15))


def isqrt(v):
    r, bit = 0, 1 << 30
    while bit > v:
        bit >>= 2
    while bit:
        if v >= r + bit:
            v -= r + bit
            r = (r >> 1) + bit
        else:
            r >>= 1
        bit >>= 2
    return r


def magnitud(ventana):
    re = sum(x * COEF[(k + 5) % N] for k, x in enumerate(ventana)) >> 11
    im = sum(x * COEF[k] for k, x in enumerate(ventana)) >> 11
    return isqrt(re * re + im * im)


def tasa(m):
    d = m - 256
    if d <= 0:
        return 0
    k, f = d >> 5, d & 31
    if k >= len(TABLA) - 1:
        return TABLA[-1]
    return TABLA[k] + (((TABLA[k + 1] - TABLA[k]) * f) >> 5)


class Rele:
    def __init__(self, is_q4, i50_q4, tms100):
        self.is_q4, self.i50_q4, self.umbral = is_q4, i50_q4, tms100 << 20
        self.ventana = [0] * N
        self.acumulado = 0
        self.arrancado = self.disparado = False

    def paso(self, x):
        self.ventana = self.ventana[1:] + [x]
        if self.disparado:
            return NADA
        i = magnitud(self.ventana)
        if i >= self.i50_q4:
            self.disparado = True
            return DISPARO_50
        m = (i << 8) // self.is_q4
        if m <= 256:
            self.arrancado, self.acumulado = False, 0
            return NADA
        self.acumulado += tasa(m)
        if self.acumulado >= self.umbral:
            self.disparado = True
            return DISPARO_51
        if not self.arrancado:
            self.arrancado = True
            return ARRANQUE
        return NADA


print(COEF[:6], TABLA[8])  # => [0, 716, 1362, 1875, 2204, 2317] 10455
print(comprobar(senal, isqrt, magnitud, tasa, Rele))  # => todas las pruebas superadas
```

El mismo relé en C, en un `rele.h` que se incluye tal cual en el PC y en el ATmega:

```c
// archivo: rele.h
// Relé de sobreintensidad digital: DFT de un ciclo en coma fija y curva IEC normal inversa.
// Lo mismo en el PC y en el ATmega: solo enteros por muestra; pow() únicamente al arrancar.
#ifndef RELE_H
#define RELE_H
#include <math.h>
#include <stdbool.h>
#include <stdint.h>

#define N_MUESTRAS 20                    // 1 kHz: 20 muestras por ciclo de 50 Hz
#define PASOS_M 8                        // la tabla avanza M de 1/8 en 1/8...
#define N_TABLA (19 * PASOS_M + 1)       // ...de M = 1 a M = 20

enum { NADA, ARRANQUE, DISPARO_51, DISPARO_50 };

// round(√2/20 · 2^15 · sen(2πk/20)): el coseno es el mismo desplazado 5 posiciones.
static const int16_t COEF[N_MUESTRAS] = {0, 716, 1362, 1875, 2204, 2317, 2204, 1875, 1362, 716,
                                         0, -716, -1362, -1875, -2204, -2317, -2204, -1875,
                                         -1362, -716};
static uint32_t tabla[N_TABLA];          // avance del integrador por milisegundo, TMS = 1

static void tabla_iniciar(void) {
    for (uint16_t k = 0; k < N_TABLA; k++) {
        double m = 1.0 + (double)k / PASOS_M;
        tabla[k] = (uint32_t)lround(100.0 * 1048576.0 * 1e-3 * (pow(m, 0.02) - 1.0) / 0.14);
    }
}

static uint16_t raiz(uint32_t v) {      // parte entera de la raíz cuadrada, bit a bit
    uint32_t r = 0, bit = 1UL << 30;
    while (bit > v) bit >>= 2;
    while (bit) {
        if (v >= r + bit) {
            v -= r + bit;
            r = (r >> 1) + bit;
        } else {
            r >>= 1;
        }
        bit >>= 2;
    }
    return (uint16_t)r;
}

// Valor eficaz de 50 Hz, en dieciseisavos de cuenta, de la ventana que empieza en v[inicio].
static uint16_t magnitud(const int16_t *v, uint8_t inicio) {
    int32_t re = 0, im = 0;
    uint8_t j = inicio, c = 5;           // j: muestra; c: coeficiente del coseno
    for (uint8_t k = 0; k < N_MUESTRAS; k++) {
        re += (int32_t)v[j] * COEF[c];
        im += (int32_t)v[j] * COEF[k];
        if (++j == N_MUESTRAS) j = 0;
        if (++c == N_MUESTRAS) c = 0;
    }
    re >>= 11;                           // de Q15 a Q4 (desplazamiento aritmético)
    im >>= 11;
    return raiz((uint32_t)(re * re) + (uint32_t)(im * im));
}

static uint32_t tasa(uint32_t m) {      // m = I/Is en Q8
    if (m <= 256) return 0;
    uint32_t d = m - 256, k = d >> 5, f = d & 31;
    if (k >= N_TABLA - 1) return tabla[N_TABLA - 1];
    return tabla[k] + (((tabla[k + 1] - tabla[k]) * f) >> 5);
}

typedef struct {
    uint16_t is_q4, i50_q4;              // arranque del 51 y ajuste del 50
    uint32_t umbral, acumulado;          // el integrador dispara al llegar a TMS·100·2^20
    int16_t ventana[N_MUESTRAS];
    uint8_t pos;                         // dónde va la próxima muestra (y empieza la ventana)
    bool arrancado, disparado;
} Rele;

static void rele_iniciar(Rele *r, uint16_t is_q4, uint16_t i50_q4, uint8_t tms100) {
    *r = (Rele){.is_q4 = is_q4, .i50_q4 = i50_q4, .umbral = (uint32_t)tms100 << 20};
}

static uint8_t rele_paso(Rele *r, int16_t x) {
    r->ventana[r->pos] = x;
    if (++r->pos == N_MUESTRAS) r->pos = 0;
    if (r->disparado) return NADA;
    uint16_t i = magnitud(r->ventana, r->pos);
    if (i >= r->i50_q4) {
        r->disparado = true;
        return DISPARO_50;
    }
    uint32_t m = ((uint32_t)i << 8) / r->is_q4;
    if (m <= 256) {
        r->arrancado = false;
        r->acumulado = 0;
        return NADA;
    }
    r->acumulado += tasa(m);
    if (r->acumulado >= r->umbral) {
        r->disparado = true;
        return DISPARO_51;
    }
    if (!r->arrancado) {
        r->arrancado = true;
        return ARRANQUE;
    }
    return NADA;
}
#endif
```

La prueba en el PC, con las mismas señales que en Python:

```c
#include <stdio.h>
#include "rele.h"

#define IS_Q4 461        // 360 A primarios: 4,5 A secundarios por 102,4
#define I50_Q4 5043      // 3940 A primarios
#define TMS100 14        // TMS = 0,14
#define N0 100           // la falta empieza en la muestra 100

static const int16_t SENO[N_MUESTRAS] = {0, 10126, 19260, 26509, 31163, 32767, 31163, 26509,
                                         19260, 10126, 0, -10126, -19260, -26509, -31163,
                                         -32767, -31163, -26509, -19260, -10126};

static int16_t senal(uint32_t n, int16_t a_antes, int16_t a_despues) {
    int32_t a = n < N0 ? a_antes : a_despues;
    int32_t x = (a * SENO[n % N_MUESTRAS] + 16384) >> 15;
    return (int16_t)(x > 511 ? 511 : x < -512 ? -512 : x);
}

static void ensayar(unsigned corriente, int16_t amplitud) {
    Rele r;
    rele_iniciar(&r, IS_Q4, I50_Q4, TMS100);
    long arranque = -1, disparo = -1;
    uint8_t tipo = NADA;
    for (uint32_t n = 0; n < 2000 && disparo < 0; n++) {
        uint8_t e = rele_paso(&r, senal(n, 8, amplitud));
        if (e == ARRANQUE) arranque = (long)n - N0;
        if (e == DISPARO_51 || e == DISPARO_50) disparo = (long)n - N0, tipo = e;
    }
    if (disparo < 0) printf("%u A: sin disparo\n", corriente);
    else printf("%u A: arranque %ld ms, %s a %ld ms\n", corriente, arranque,
                tipo == DISPARO_50 ? "50" : "51", disparo);
}

int main(void) {
    tabla_iniciar();
    printf("%lu %lu %lu\n", (unsigned long)tabla[1], (unsigned long)tabla[8],
           (unsigned long)tabla[N_TABLA - 1]);  // => 1766 10455 46247
    ensayar(74, 8);  // => 74 A: sin disparo
    ensayar(1257, 142);  // => 1257 A: arranque 5 ms, 51 a 786 ms
    ensayar(3031, 343);  // => 3031 A: arranque 3 ms, 51 a 458 ms
    ensayar(5753, 651);  // => 5753 A: arranque 2 ms, 50 a 15 ms
    return 0;
}
```

Para el ATmega, el `uart.h` de *Señales y control* (capítulo 12) y el mismo `rele.h` otra vez (el comprobador de cada lenguaje trabaja en su propio directorio):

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
```

```avr
// archivo: rele.h
// Relé de sobreintensidad digital: DFT de un ciclo en coma fija y curva IEC normal inversa.
// Lo mismo en el PC y en el ATmega: solo enteros por muestra; pow() únicamente al arrancar.
#ifndef RELE_H
#define RELE_H
#include <math.h>
#include <stdbool.h>
#include <stdint.h>

#define N_MUESTRAS 20                    // 1 kHz: 20 muestras por ciclo de 50 Hz
#define PASOS_M 8                        // la tabla avanza M de 1/8 en 1/8...
#define N_TABLA (19 * PASOS_M + 1)       // ...de M = 1 a M = 20

enum { NADA, ARRANQUE, DISPARO_51, DISPARO_50 };

// round(√2/20 · 2^15 · sen(2πk/20)): el coseno es el mismo desplazado 5 posiciones.
static const int16_t COEF[N_MUESTRAS] = {0, 716, 1362, 1875, 2204, 2317, 2204, 1875, 1362, 716,
                                         0, -716, -1362, -1875, -2204, -2317, -2204, -1875,
                                         -1362, -716};
static uint32_t tabla[N_TABLA];          // avance del integrador por milisegundo, TMS = 1

static void tabla_iniciar(void) {
    for (uint16_t k = 0; k < N_TABLA; k++) {
        double m = 1.0 + (double)k / PASOS_M;
        tabla[k] = (uint32_t)lround(100.0 * 1048576.0 * 1e-3 * (pow(m, 0.02) - 1.0) / 0.14);
    }
}

static uint16_t raiz(uint32_t v) {      // parte entera de la raíz cuadrada, bit a bit
    uint32_t r = 0, bit = 1UL << 30;
    while (bit > v) bit >>= 2;
    while (bit) {
        if (v >= r + bit) {
            v -= r + bit;
            r = (r >> 1) + bit;
        } else {
            r >>= 1;
        }
        bit >>= 2;
    }
    return (uint16_t)r;
}

// Valor eficaz de 50 Hz, en dieciseisavos de cuenta, de la ventana que empieza en v[inicio].
static uint16_t magnitud(const int16_t *v, uint8_t inicio) {
    int32_t re = 0, im = 0;
    uint8_t j = inicio, c = 5;           // j: muestra; c: coeficiente del coseno
    for (uint8_t k = 0; k < N_MUESTRAS; k++) {
        re += (int32_t)v[j] * COEF[c];
        im += (int32_t)v[j] * COEF[k];
        if (++j == N_MUESTRAS) j = 0;
        if (++c == N_MUESTRAS) c = 0;
    }
    re >>= 11;                           // de Q15 a Q4 (desplazamiento aritmético)
    im >>= 11;
    return raiz((uint32_t)(re * re) + (uint32_t)(im * im));
}

static uint32_t tasa(uint32_t m) {      // m = I/Is en Q8
    if (m <= 256) return 0;
    uint32_t d = m - 256, k = d >> 5, f = d & 31;
    if (k >= N_TABLA - 1) return tabla[N_TABLA - 1];
    return tabla[k] + (((tabla[k + 1] - tabla[k]) * f) >> 5);
}

typedef struct {
    uint16_t is_q4, i50_q4;              // arranque del 51 y ajuste del 50
    uint32_t umbral, acumulado;          // el integrador dispara al llegar a TMS·100·2^20
    int16_t ventana[N_MUESTRAS];
    uint8_t pos;                         // dónde va la próxima muestra (y empieza la ventana)
    bool arrancado, disparado;
} Rele;

static void rele_iniciar(Rele *r, uint16_t is_q4, uint16_t i50_q4, uint8_t tms100) {
    *r = (Rele){.is_q4 = is_q4, .i50_q4 = i50_q4, .umbral = (uint32_t)tms100 << 20};
}

static uint8_t rele_paso(Rele *r, int16_t x) {
    r->ventana[r->pos] = x;
    if (++r->pos == N_MUESTRAS) r->pos = 0;
    if (r->disparado) return NADA;
    uint16_t i = magnitud(r->ventana, r->pos);
    if (i >= r->i50_q4) {
        r->disparado = true;
        return DISPARO_50;
    }
    uint32_t m = ((uint32_t)i << 8) / r->is_q4;
    if (m <= 256) {
        r->arrancado = false;
        r->acumulado = 0;
        return NADA;
    }
    r->acumulado += tasa(m);
    if (r->acumulado >= r->umbral) {
        r->disparado = true;
        return DISPARO_51;
    }
    if (!r->arrancado) {
        r->arrancado = true;
        return ARRANQUE;
    }
    return NADA;
}
#endif
```

Y el firmware: el Timer1 marca el milisegundo, la interrupción procesa la muestra y mide su coste en ciclos, y el bucle principal escribe los eventos:

```avr
#include <avr/interrupt.h>
#include <avr/pgmspace.h>
#include <avr/sleep.h>
#include "rele.h"
#include "uart.h"

#define IS_Q4 461
#define I50_Q4 5043
#define TMS100 14
#define N0 100
#define DISPARO_PIN PB0

static const int16_t SENO[N_MUESTRAS] PROGMEM = {0, 10126, 19260, 26509, 31163, 32767, 31163,
                                                 26509, 19260, 10126, 0, -10126, -19260, -26509,
                                                 -31163, -32767, -31163, -26509, -19260, -10126};

static int16_t senal(uint16_t n, int16_t a_antes, int16_t a_despues) {
    int32_t a = n < N0 ? a_antes : a_despues;
    int32_t x = (a * (int16_t)pgm_read_word(&SENO[n % N_MUESTRAS]) + 16384) >> 15;
    return (int16_t)(x > 511 ? 511 : x < -512 ? -512 : x);
}

static Rele rele;
static volatile int16_t amplitud;
static volatile uint16_t n;              // muestras desde el principio del ensayo
static volatile uint8_t evento;          // el último evento, para el bucle principal
static volatile uint16_t n_evento;
static volatile uint16_t ciclos_max;

ISR(TIMER1_COMPA_vect) {                 // 1 kHz: una muestra
    int16_t x = senal(n, 8, amplitud);   // en el relé real: la lectura del ADC
    uint16_t t0 = TCNT1;
    uint8_t e = rele_paso(&rele, x);
    uint16_t t = TCNT1 - t0;
    if (t > ciclos_max) ciclos_max = t;
    if (e != NADA) {
        if (e != ARRANQUE) PORTB |= _BV(DISPARO_PIN);
        evento = e;
        n_evento = n;
    }
    n++;
}

static void ensayar(unsigned corriente, int16_t a) {
    cli();
    rele_iniciar(&rele, IS_Q4, I50_Q4, TMS100);
    PORTB &= ~_BV(DISPARO_PIN);
    amplitud = a;
    n = 0;
    evento = NADA;
    TCNT1 = 0;
    sei();
    int arranque = -1;
    for (;;) {
        cli();
        uint8_t e = evento;
        uint16_t ne = n_evento, ahora = n;
        evento = NADA;
        sei();
        if (e == ARRANQUE) arranque = (int)ne - N0;
        if (e == DISPARO_51 || e == DISPARO_50) {
            printf("%u A: arranque %d ms, %s a %d ms\n", corriente, arranque,
                   e == DISPARO_50 ? "50" : "51", (int)ne - N0);
            return;
        }
        if (ahora >= 1000) {
            printf("%u A: sin disparo\n", corriente);
            return;
        }
    }
}

int main(void) {
    uart_iniciar();
    tabla_iniciar();
    DDRB |= _BV(DISPARO_PIN);
    TCCR1B = _BV(WGM12) | _BV(CS10);     // CTC, sin preescalado: TCNT1 cuenta ciclos
    OCR1A = F_CPU / 1000 - 1;            // 15999: 1 kHz
    TIMSK1 = _BV(OCIE1A);
    ensayar(74, 8);  // => 74 A: sin disparo
    ensayar(1257, 142);  // => 1257 A: arranque 5 ms, 51 a 786 ms
    ensayar(3031, 343);  // => 3031 A: arranque 3 ms, 51 a 458 ms
    ensayar(5753, 651);  // => 5753 A: arranque 2 ms, 50 a 15 ms
    cli();
    printf("peor muestra: %u ciclos de 16000\n", ciclos_max);  // => peor muestra: 4484 ciclos de 16000
    uint16_t t0 = TCNT1;
    volatile uint16_t i = magnitud(rele.ventana, rele.pos);
    uint16_t t1 = TCNT1;
    volatile uint32_t v = tasa(((uint32_t)i << 8) / IS_Q4);
    uint16_t t2 = TCNT1;
    (void)v;
    printf("magnitud: %u ciclos; división y tasa: %u\n", t1 - t0, t2 - t1);  // => magnitud: 3551 ciclos; división y tasa: 879
    sleep_mode();
}
```

Detalles que merece la pena mirar:

- Los cuatro ensayos dan **los mismos milisegundos** en Python, en el PC (GCC y Clang) y en el ATmega, aunque la tabla se calcule con `pow` de 64 bits en el PC y con el de 32 bits de avr-libc (el `double` de avr-gcc es de 32 bits por defecto). Las diferencias de una unidad que pueda haber en alguna entrada de la tabla no llegan a mover un disparo ni un milisegundo en estos ensayos; con una falta justo en el límite, podrían.
- La peor muestra cuesta 4484 ciclos: el 28 % del periodo. Casi todo es la DFT (3551 ciclos: cuarenta productos de 16 × 16 bits con resultado de 32, que el AVR hace por software) y la división de 32 bits para sacar `M` (buena parte de los 879 de la última línea). Con `COEF[(k + 5) % 20]` dentro del bucle, como en Python, la peor muestra subía a unos 8800 ciclos: el `%` es una división, y el AVR no divide por hardware. El índice que da la vuelta lo evita.
- La falta de 5753 A satura el ADC (651 cuentas de pico recortadas a 511) y aun así el instantáneo dispara a los 15 ms: la componente fundamental de una senoidal recortada sigue por encima del ajuste. Con una saturación más fuerte, o la del TI del capítulo 17, ya no sería tan seguro, y por eso los relés reales tienen un detector de picos además de la DFT.
- El disparo de la 51 llega 8 ms después de lo que dice la curva para 3031 A y 12 ms después para 1257 A: el ciclo que tarda la ventana en llenarse pesa más cuanto más lenta es la integración en ese primer ciclo.
- `TABLA` ocupa 612 bytes de los 2048 de RAM del ATmega328P. En la flash, con `PROGMEM`, no ocuparía RAM, pero tendría que generarse antes de compilar (con el propio Python de la referencia) en vez de al arrancar: es el cambio habitual cuando la RAM aprieta.

</details>
