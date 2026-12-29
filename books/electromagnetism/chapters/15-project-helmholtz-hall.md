# Proyecto de mesa: bobinas de Helmholtz y una sonda Hall

Vas a construir un par de bobinas de Helmholtz de 150 mm de diámetro, con 150 espiras cada una, y una sonda de campo con el sensor Hall DRV5055 leído por el ADC del ATmega328P. Las bobinas dan un campo que se **calcula** con su geometría y una corriente bien medida, y con ese campo **calibras** la sonda, como un laboratorio con un patrón; después recorres el campo y lo comparas con Biot-Savart. Al final, medirás el campo de la Tierra, que es cien veces más débil que el de las bobinas y más pequeño que un escalón del ADC.

Repasa la fuerza de Lorentz, el efecto Hall y la ley de Biot-Savart de la espira, con la condición de Helmholtz (capítulo 12); la superposición y ∇·**B** = 0 (capítulo 13); las condiciones de frontera y el aviso sobre el hierro cercano (capítulo 14); y, del lado del chip, el ADC, la referencia AVCC y la medida ratiométrica (capítulo 16 de *Electrónica digital*) y el sobremuestreo con ruido (capítulo 24 de *Electrónica analógica*).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: cada cálculo cabe en unas líneas de Python y el firmware en unas decenas de líneas de C, y la gracia es que predigas cada número antes de medirlo. Las pistas están plegadas; ábrelas solo si te atascas. Seguridad: una fuente de laboratorio en modo de corriente constante, con la tensión limitada a 12 V; nada se conecta a la red. A 2 A, las bobinas disipan casi 20 W y se calientan unos grados por minuto: el régimen continuo es 1 A, y 2 A solo en medidas de menos de un minuto. Pon el diodo de libre circulación antes de encender, y no abras el circuito con corriente: baja la corriente a cero con la fuente. Aleja de la mesa imanes, herramientas y cualquier pieza de hierro.

## Qué vas a construir

![Corte del montaje por un plano que contiene el eje de las bobinas, horizontal. Dos bobinas iguales, dibujadas como cuatro rectángulos de bobinado en corte, dos arriba y dos abajo del eje, con radio medio R igual a 75 milímetros, colocadas en z igual a menos 37,5 y más 37,5 milímetros, de modo que su separación es igual a su radio. En los rectángulos de arriba la corriente sale del papel y en los de abajo entra, igual en las dos bobinas. En el centro, sobre el eje, un sensor Hall en un carro que se desliza a lo largo del eje, con su cara marcada perpendicular al eje; una flecha marca la coordenada z a lo largo del eje y otra la distancia rho al eje. Unas líneas de campo azules atraviesan las dos bobinas casi rectas y paralelas en la zona central.](figures/15-helmholtz-bench.svg "El montaje: dos bobinas de radio R separadas R; el sensor recorre el eje (z) y se aparta de él (ρ)")

El resultado es un programa que, por la UART, da el campo en microteslas:

```text
cero: 131328
calibrada: 1
z = 30 mm: 1748 uT
z = 60 mm: 1360 uT
rho = 40 mm: 1700 uT
apagadas: 0 uT
```

## Lo que necesitas

- **Bobinas**: dos carretes iguales de plástico o madera (impresos en 3D, o dos aros de contrachapado con una garganta), con el fondo de la garganta a **68,5 mm de radio** y una garganta de **9 mm de ancho** y 14 mm de fondo. Unos **150 m de hilo de cobre esmaltado de 0,8 mm** de diámetro de cobre (grado 1: con el esmalte mide algo menos de 0,9 mm); cada bobina lleva **150 espiras** en 15 capas de 10, que quedan en unos 8,6 × 12,9 mm y dejan el **radio medio en 75 mm**. Un soporte que mantenga las dos bobinas coaxiales con sus planos medios a **75 mm**: cuatro varillas roscadas de **latón o nailon** (de acero, no: capítulo 14) o un tablero con dos ranuras.
- **Sensor**: un **DRV5055A1QLPG** de Texas Instruments (TO-92, 100 mV/mT a 5 V, ±21 mT; hoja de datos SBAS640C), un condensador cerámico de 100 nF, una resistencia de 1 kΩ, tres hilos de unos 50 cm y un carro de plástico que deslice a lo largo del eje sobre una varilla de madera de 6 mm, con una escala en milímetros. El elemento Hall está 1,03 mm por dentro de la cara marcada (figura 6-5 de la hoja).
- **Electrónica**: la placa del ATmega328P a 16 MHz de *Electrónica digital*, alimentada por USB, con el cable USB-serie para ver la UART; un diodo **1N5408** (3 A) para las bobinas; cables con terminales.
- **Instrumentos**: fuente de laboratorio de 0–30 V y 0–3 A con limitación de corriente; un multímetro como amperímetro en serie (mejor que el indicador de la fuente: busca ±0,5 %) y otro como óhmetro; un calibre; una brújula para orientar el montaje; un termómetro si lo tienes.

![Esquema eléctrico del proyecto, en dos partes. Arriba, el circuito de las bobinas: la fuente de laboratorio en modo de corriente constante, con la tensión limitada a 12 V, alimenta a través de un amperímetro A las dos bobinas L1 y L2 en serie, de 2,42 ohmios cada una, conectadas de modo que la corriente gire en el mismo sentido en las dos. En paralelo con el conjunto, un diodo 1N5408 con el cátodo hacia el positivo. Abajo, la sonda: el sensor DRV5055A1 tiene su patilla VCC a los 5 V de la placa del ATmega, con un condensador de 100 nF entre VCC y GND junto al sensor, GND a la masa de la placa y la salida OUT, a través de una resistencia de 1 kilohmio, a la entrada ADC0, la patilla PC0 del ATmega328P. La referencia del ADC es AVCC, la misma alimentación de 5 V del sensor.](figures/15-wiring.svg "La conexión: las bobinas en serie con su diodo, y el sensor alimentado con la misma tensión que usa el ADC como referencia")

## Las medidas esperadas

Todos los valores de esta sección están calculados; ninguno está medido. Primero, las bobinas. Su resistencia sale de la longitud del hilo (150 vueltas de 75 mm de radio medio, dos veces) y de la resistividad del cobre recocido a 20 °C de la norma IEC 60028, 1/58 Ω·mm²/m:

```python
import math

MU0 = 1.25663706127e-6
RHO_20, ALFA_CU = 1 / 58 * 1e-6, 0.00393        # Ω·m a 20 °C; 1/K
R_BOB, N_BOB, D_HILO = 0.075, 150, 0.8e-3

largo = 2 * 2 * math.pi * R_BOB * N_BOB
r_bobinas = RHO_20 * largo / (math.pi * D_HILO**2 / 4)
print(round(largo, 1), "m;", round(r_bobinas, 2), "ohm")  # => 141.4 m; 4.85 ohm
for i in (1.0, 2.0):
    print(f"{i} A: {r_bobinas * i:.2f} V, {r_bobinas * i * i:.1f} W; con 40 °C más, {r_bobinas * (1 + ALFA_CU * 40) * i:.2f} V")
```

```text
1.0 A: 4.85 V, 4.8 W; con 40 °C más, 5.61 V
2.0 A: 9.70 V, 19.4 W; con 40 °C más, 11.22 V
```

Con 2 A en caliente, la fuente todavía tiene margen hasta sus 12 V. El diámetro del hilo tiene una tolerancia de algunas milésimas de milímetro y la espira media depende de lo apretado que bobines: da por buena una resistencia entre 4,6 y 5,1 Ω. El calentamiento, estimado con un coeficiente de convección de unos 10 W/(m²·K) (el dato más incierto: puede ser la mitad o el doble): a 1 A, las bobinas acaban unos 12 °C por encima del ambiente, con una constante de tiempo de unos 10 minutos; a 2 A se calientan unos 5 °C cada minuto. De ahí la regla de la nota.

El campo en el centro, con las 150 espiras de cada bobina tomadas como filamentos en el radio medio, es la fórmula del capítulo 12, (4/5)^{3/2}·μ0·N·I/R. El bobinado real ocupa una sección de 8,6 × 12,9 mm; para ver cuánto cambia, suma las 150 espiras de cada bobina en su sitio, con la fórmula exacta de la espira fuera del eje (con las integrales elípticas completas K y E, calculadas por la media aritmético-geométrica):

```python
def elipticas(m):
    a, b, potencia, suma = 1.0, math.sqrt(1 - m), 0.5, m / 2
    while abs(a - b) > 1e-15:
        c = (a - b) / 2
        a, b = (a + b) / 2, math.sqrt(a * b)
        potencia *= 2
        suma += potencia * c * c
    k = math.pi / (2 * a)
    return k, k * (1 - suma)

def espira(radio, rho, z):
    """(Bρ, Bz) de una espira con 1 A en el plano z = 0, en el punto (ρ, z)."""
    if rho < 1e-12:
        return 0.0, MU0 * radio**2 / (2 * (radio**2 + z**2) ** 1.5)
    q = (radio + rho) ** 2 + z**2
    k, e = elipticas(4 * radio * rho / q)
    lejos = (radio - rho) ** 2 + z**2
    pre = MU0 / (2 * math.pi * math.sqrt(q))
    return pre * z / rho * (-k + (radio**2 + rho**2 + z**2) / lejos * e), pre * (k + (radio**2 - rho**2 - z**2) / lejos * e)

PASO = 0.86e-3                                   # mm por espira, con el esmalte
def helmholtz(rho, z, i=1.0, sentidos=(1, 1)):
    br = bz = 0.0
    for z_bobina, sentido in zip((-R_BOB / 2, R_BOB / 2), sentidos):
        for col in range(10):
            for capa in range(15):
                b = espira(R_BOB + (capa - 7) * PASO, rho, z - z_bobina - (col - 4.5) * PASO)
                br, bz = br + sentido * i * b[0], bz + sentido * i * b[1]
    return br, bz

k_ideal = (4 / 5) ** 1.5 * MU0 * N_BOB / R_BOB
B0 = helmholtz(0.0, 0.0)[1]
print(round(k_ideal * 1e3, 4), round(B0 * 1e3, 4), "mT/A")  # => 1.7984 1.7975 mT/A
```

La sección del bobinado baja el campo un 0,05 %: despreciable frente a la medida del radio (medio milímetro de error en 75 mm es un 0,7 %). **1,80 mT por amperio**. Con el sensor A1, eso son 180 mV a 1 A, con su ±5 % de sensibilidad:

```python
print(round(B0 * 1e3 * 0.100 * 1e3, 1), "mV a 1 A")  # => 179.7 mV a 1 A
```

El perfil, relativo al centro, en el eje y fuera de él a mitad de camino entre las bobinas:

```python
for z_mm in (15, 30, 37.5, 60):
    print(f"z = {z_mm} mm: {helmholtz(0.0, z_mm / 1e3)[1] / B0:.4f}")
for rho_mm in (20, 40, 60):
    print(f"ρ = {rho_mm} mm: {helmholtz(rho_mm / 1e3, 0.0)[1] / B0:.4f}")
```

```text
z = 15 mm: 0.9985
z = 30 mm: 0.9761
z = 37.5 mm: 0.9466
z = 60 mm: 0.7728
ρ = 20 mm: 0.9974
ρ = 40 mm: 0.9541
ρ = 60 mm: 0.7306
```

A 15 mm del centro, un 0,15 % menos; en el plano de una bobina (z = 37,5 mm), un 5 %, y a 60 mm, fuera ya del par, un 23 % menos. Hacia fuera del eje cae algo más despacio. La zona útil, donde el módulo del campo es uniforme al 1 %, mide unos 47 mm a lo largo del eje y 57 mm de través, en el centro; en las diagonales el campo sube un poco en vez de bajar, y la forma de la zona no es la de una esfera:

![Mapa de la uniformidad del campo de las bobinas de Helmholtz de referencia, en el semiplano que contiene el eje: z horizontal de menos 75 a 75 milímetros y rho vertical de 0 a 75 milímetros, con los cortes del bobinado arriba, en z igual a más y menos 37,5 milímetros y rho igual a 75. Curvas azules marcan dónde el módulo de B se aparta del valor del centro un 0,1 % y curvas negras, un 1 %; continuas donde el campo queda por debajo del centro y discontinuas donde queda por encima. En el eje, la curva continua del 0,1 % lo corta a unos 13 milímetros del centro y la del 1 %, a unos 24; hacia arriba, en el plano medio, a unos 16 y 28 milímetros. En las diagonales, entre unos 30 y 70 grados del eje, el campo sube un poco por encima del centro, y las curvas discontinuas forman dos lóbulos que se abren hacia las bobinas: la zona de menos del 0,1 % no es una esfera sino una cruz con cuatro brazos.](figures/15-uniformity-map.svg "Uniformidad: dentro de cada curva, |B| se aparta del centro menos de ese porcentaje")

Por último, el campo de la Tierra. Con el eje de las bobinas horizontal y orientado al norte con la brújula, la componente que ve la sonda es la horizontal, que en Madrid es de unos **25,8 µT** (modelo WMM2025 de la NOAA y el BGS, calculado para 40,4° N, 3,7° O y 2027; la declinación es de +0,7°, así que la brújula basta). Para anularla con las bobinas hace falta una corriente de:

```python
B_TIERRA = 25.8e-6
print(round(B_TIERRA / B0 * 1e3, 1), "mA")  # => 14.4 mA
```

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Resistencia de las dos bobinas a 20 °C | 4,85 Ω | 4,6–5,1 Ω |
| Tensión a 1 A, en frío | 4,85 V | 4,6–5,1 V |
| B en el centro a 1 A | 1,797 mT | ±1 % (geometría y corriente) |
| Salida del DRV5055A1 en el centro a 1 A | 180 mV sobre el reposo | 171–189 mV (sensibilidad ±5 %) |
| Reposo del DRV5055A1 sin campo, a 5 V | 2,50 V | 2,43–2,57 V |
| B a z = 30 mm, relativo al centro | 0,976 | ±0,5 % (posición del carro) |
| B a z = 60 mm, relativo al centro | 0,773 | ±1 % |
| B a ρ = 40 mm, relativo al centro | 0,954 | ±1 % |
| Componente horizontal del campo terrestre | 25,8 µT | 24–28 µT en la Península, de norte a sur (y el hierro de la casa) |
| Corriente que la anula | 14,4 mA | ±1 mA |

## Etapa 1: las bobinas

Bobina cada carrete con sus 150 espiras en capas ordenadas, **las dos en el mismo sentido** (marca en cada carrete por dónde entra el hilo y hacia dónde gira). Deja colas de 20 cm, rasca el esmalte de las puntas y estáñalas. Mide la resistencia de cada una: tienen que salir iguales a un 2 %. Monta los carretes en el soporte, coaxiales, con los planos medios a 75 mm (mide con el calibre de centro a centro de las gargantas), y conéctalos en serie: el final de la primera con el principio de la segunda.

<details class="ej" markdown="1">
<summary>Pista: cómo saber si las dos bobinas van en el mismo sentido sin la sonda</summary>

Con una brújula. Con 0,2 A y el eje de las bobinas en dirección este-oeste, la aguja en el centro tiene que girar con decisión hacia el eje (360 µT frente a los 26 µT de la Tierra), y por fuera de cada bobina, en el eje, apuntar en el mismo sentido en los dos lados. Si las bobinas están enfrentadas, en el centro apenas se mueve y por fuera apunta en sentidos opuestos: es la avería de este proyecto.
</details>

## Etapa 2: la sonda

Suelda el DRV5055A1 a sus tres hilos con el condensador de 100 nF entre VCC y GND, pegado a las patas, y monta el sensor en el carro con la **cara marcada perpendicular al eje**, de modo que el elemento Hall quede en el eje. Conecta VCC a los 5 V de la placa, GND a masa y OUT, a través de la resistencia de 1 kΩ, a ADC0. La resistencia protege la entrada si el cable se suelta y se toca con otra cosa; no lleva condensador a masa en ADC0: la hoja pide no cargar la salida directamente con un condensador y, como verás en la etapa 5, aquí el ruido del sensor es un aliado.

Con el multímetro, sin corriente en las bobinas, la salida tiene que estar entre 2,43 y 2,57 V. Con 1 A, debe subir unos 180 mV si el polo sur equivalente de las bobinas mira a la cara marcada; si baja, la corriente va al revés o el sensor está dado la vuelta.

El firmware lee ADC0 con la referencia AVCC, la misma tensión que alimenta el sensor: la medida es ratiométrica, y si el USB da 4,85 V, reposo, sensibilidad y referencia bajan en la misma proporción (hoja, sección 6.3.4). Suma 256 conversiones (un sobremuestreo de 4⁴: cuatro bits más si hay ruido suficiente, capítulo 24 de *Analógica*) y convierte a microteslas con dos puntos: un **cero**, con las bobinas apagadas, y una **escala**, con un campo conocido. Antes de calibrar, usa la sensibilidad típica: 100 mV/mT a 5 V son 0,1 mV/µT, que en una suma de 256 códigos de 5 V/1024 dan:

```python
print(round(256 * 0.1e-3 / (5 / 1024) * 1000))  # => 5243
```

5243 cuentas por cada 1000 µT. El `uart.h` común de *Electrónica digital* (capítulo 10):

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

La interfaz de la sonda:

```avr
// archivo: sonda.h
#ifndef SONDA_H
#define SONDA_H
#include <stdint.h>

#define SONDA_MUESTRAS 256

typedef struct {
    uint32_t cero;       // suma de 256 conversiones sin campo
    int32_t escala;      // cuentas de la suma que corresponden a b_ref
    int32_t b_ref;       // µT del campo de calibración
} Sonda;

void sonda_iniciar(Sonda *s);
uint32_t sonda_leer(void);
void sonda_tarar(Sonda *s, uint32_t suma);
uint8_t sonda_calibrar(Sonda *s, uint32_t suma, int32_t b_ref);
int32_t sonda_microteslas(const Sonda *s, uint32_t suma);
#endif
```

Escríbela tú antes de mirar la pista.

<details class="ej" markdown="1">
<summary>Pista: el tamaño de los números</summary>

La suma de 256 conversiones de 10 bits llega a 261.888: no cabe en 16 bits, va en `uint32_t`. Para convertir, (suma − cero)·b_ref/escala: con una diferencia de hasta ±262.144 y b_ref de unos 1800 µT, el producto llega a 4,7·10⁸, que cabe en un `int32_t` (2,1·10⁹); con 2 A y 3600 µT, también. La resta de dos `uint32_t` hay que pasarla a `int32_t` **después** de restar, para que una lectura por debajo del cero dé un número negativo. Y redondea al dividir, con el mismo criterio para los negativos (la báscula del capítulo 28 de *Analógica* hacía lo mismo). La calibración tiene que rechazar una escala absurda: si al calibrar la diferencia es pequeña, alguien se olvidó de encender las bobinas.
</details>

## Etapa 3: calibrar con las bobinas

El orden de las operaciones importa: el cero se toma con las bobinas **apagadas** y la sonda **en su sitio** (incluye el reposo del sensor y el campo de la Tierra, que así se resta), y la escala con la sonda en el centro y 1,000 A medidos con el amperímetro: 1797 µT calculados.

Para probar el programa en simavr hacen falta las tensiones que vería ADC0. Salen del modelo con un sensor que no es el típico, para que la calibración tenga algo que corregir: un reposo de **2,512 V** y una sensibilidad de **98,5 mV/mT**, dentro de las tolerancias de la hoja, con la sonda en el centro, a z = 30 mm, a z = 60 mm, a ρ = 40 mm y otra vez con las bobinas apagadas:

```python
V_REPOSO, SENS = 2.512, 0.0985                   # V y V/mT de «tu» sensor
puntos = [(0.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 0.030, 1.0), (0.0, 0.060, 1.0), (0.040, 0.0, 1.0)]
print([round((V_REPOSO + SENS * helmholtz(rho, z, i)[1] * 1e3) * 1000) for rho, z, i in puntos])  # => [2512, 2689, 2685, 2649, 2681]
```

El programa sigue el guion de la mesa: tarar, calibrar, recorrer y comprobar el cero al final.

```avr
// archivo: sonda.c
#include <avr/io.h>
#include "sonda.h"

#define ESCALA_NOMINAL 5243      // 100 mV/mT típicos: cuentas de la suma por B_NOMINAL
#define B_NOMINAL 1000           // µT
#define ESCALA_MINIMA 1000       // por debajo, la calibración no tenía campo

void sonda_iniciar(Sonda *s) {
    ADMUX = _BV(REFS0);                                          // AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // 125 kHz
    s->cero = (uint32_t)SONDA_MUESTRAS * 512;                    // VCC/2: el reposo típico
    s->escala = ESCALA_NOMINAL;
    s->b_ref = B_NOMINAL;
    sonda_leer();                                                // la primera, descartada
}

uint32_t sonda_leer(void) {
    uint32_t suma = 0;
    for (uint16_t i = 0; i < SONDA_MUESTRAS; i++) {
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {}
        suma += ADC;
    }
    return suma;
}

void sonda_tarar(Sonda *s, uint32_t suma) {
    s->cero = suma;
}

uint8_t sonda_calibrar(Sonda *s, uint32_t suma, int32_t b_ref) {
    int32_t delta = (int32_t)(suma - s->cero);
    if (delta < ESCALA_MINIMA) {
        return 0;
    }
    s->escala = delta;
    s->b_ref = b_ref;
    return 1;
}

int32_t sonda_microteslas(const Sonda *s, uint32_t suma) {
    int32_t num = (int32_t)(suma - s->cero) * s->b_ref;
    int32_t mitad = s->escala / 2;
    return (num >= 0 ? num + mitad : num - mitad) / s->escala;   // redondeo simétrico
}
```

```avr
// adc: ADC0 = 2512 mV; ADC0 = 2689 mV @ 500 ms; ADC0 = 2685 mV @ 1 s; ADC0 = 2649 mV @ 1,5 s; ADC0 = 2681 mV @ 2 s; ADC0 = 2512 mV @ 2,5 s
// con: sonda.c
#include "uart.h"
#include "sonda.h"
#include <util/delay.h>

int main(void) {
    uart_iniciar();
    Sonda s;
    sonda_iniciar(&s);
    _delay_ms(100);
    uint32_t suma = sonda_leer();                // bobinas apagadas, sonda en el centro
    printf("sin calibrar: %ld uT\n", sonda_microteslas(&s, suma));  // => sin calibrar: 49 uT
    sonda_tarar(&s, suma);
    printf("cero: %lu\n", s.cero);  // => cero: 131328
    _delay_ms(500);                              // 1,000 A en las bobinas
    printf("calibrada: %u\n", sonda_calibrar(&s, sonda_leer(), 1797));  // => calibrada: 1
    printf("escala: %ld\n", s.escala);  // => escala: 9472
    _delay_ms(500);                              // el carro, a 30 mm del centro
    printf("z = 30 mm: %ld uT\n", sonda_microteslas(&s, sonda_leer()));  // => z = 30 mm: 1748 uT
    _delay_ms(500);                              // a 60 mm
    printf("z = 60 mm: %ld uT\n", sonda_microteslas(&s, sonda_leer()));  // => z = 60 mm: 1360 uT
    _delay_ms(500);                              // en el plano medio, a 40 mm del eje
    printf("rho = 40 mm: %ld uT\n", sonda_microteslas(&s, sonda_leer()));  // => rho = 40 mm: 1700 uT
    _delay_ms(500);                              // bobinas apagadas
    printf("apagadas: %ld uT\n", sonda_microteslas(&s, sonda_leer()));  // => apagadas: 0 uT
}
```

Sin calibrar, el reposo de 2,512 V se lee como 49 µT de campo (un escalón por encima de 512): el reposo real del sensor puede estar 70 mV por encima o por debajo de VCC/2, que son ±700 µT, así que el cero es obligatorio. Calibrado, el programa da 1748, 1360 y 1700 µT donde el modelo dice 1754, 1389 y 1715. La diferencia es la resolución: el ADC de simavr no tiene ruido, así que las 256 conversiones dan el mismo código y la suma no gana nada; cada escalón vale 1797/37 = 48,6 µT (la calibración ocupa 37 escalones de 4,9 mV). En la mesa, el ruido del sensor hará que el promedio interpole entre escalones (etapa 5). Y simavr escala con 1023 en vez de 1024 (capítulo 16 de *Electrónica digital*): la calibración se lo traga, igual que la sensibilidad real de tu sensor.

<details class="ej" markdown="1">
<summary>Pista: el firmware de verdad</summary>

En la mesa no hay guion: el bucle lee cada 200 ms y escribe el campo; un pulsador en PD2 (con su antirrebote, capítulo 18 de *Circuitos*) tara, y otro en PD3 calibra con el valor que le hayas dado por la UART (calculado con tu corriente medida: 1,797 mT/A por los amperios del amperímetro). Guarda la escala en la EEPROM con `eeprom_update_dword`; el cero, no: cambia con la temperatura del sensor y con la orientación del montaje respecto a la Tierra.
</details>

## Etapa 4: recorrer el campo

Con 1 A y la sonda calibrada en el centro, mueve el carro a lo largo del eje de −75 a 75 mm en pasos de 7,5 mm, y apunta el campo en cada posición. Después, en el plano medio (z = 0), aparta la sonda del eje a 20, 40 y 60 mm (necesitarás un segundo carro o un taco que la mantenga a esa distancia, con la cara marcada todavía perpendicular al eje). Compara con los perfiles de la sección de medidas esperadas, en forma relativa: divide cada lectura entre la del centro.

![Gráfica del campo en el eje de las bobinas, relativo al del centro, frente a la posición z de menos 100 a 100 milímetros. La curva azul de las bobinas de Helmholtz es plana en el centro, vale 0,946 en los planos de las bobinas, en z igual a más y menos 37,5 milímetros, y cae a 0,77 a 60 milímetros y a 0,39 a 100. Una curva gris discontinua muestra una sola bobina en z igual a menos 37,5 milímetros, con el doble de espiras, normalizada igual, que tiene su máximo de 1,4 en su plano y cae a los lados. Una curva amarilla es la de las bobinas conectadas al revés, anti-Helmholtz: vale cero en el centro y cambia de signo, positiva a la izquierda y negativa a la derecha, con extremos de más y menos 0,48 hacia z igual a más y menos 45 milímetros, justo por fuera de los planos de las bobinas. Unas líneas verticales marcan los planos de las bobinas.](figures/15-axial-profile.svg "El campo en el eje: plano en el centro con Helmholtz; con una bobina al revés, nulo en el centro")

<details class="ej" markdown="1">
<summary>Pista: el perfil sale torcido, más alto hacia una bobina que hacia la otra</summary>

Algo del montaje no es simétrico. Por orden de probabilidad: las bobinas no tienen el mismo número de espiras (un 3 % de diferencia de resistencia son 4 o 5 espiras); la varilla del carro está desplazada del eje y una bobina ve la sonda más cerca de su hilo; o hay hierro cerca de una bobina (un tornillo de acero, la pata de la mesa, el transformador de la fuente), que concentra el flujo (capítulo 14). Aleja la fuente al menos medio metro y repite.
</details>

## Etapa 5: el campo de la Tierra

Ahora lo difícil. Apaga las bobinas, orienta el eje del montaje hacia el norte con la brújula y deja la sonda en el centro. Lo que lee la sonda es su reposo más el campo de la Tierra a lo largo del eje, unos 2,5 mV. Si giras **solo la sonda** 180° (la cara marcada al sur en vez de al norte), su reposo no cambia y el campo terrestre cambia de signo: la diferencia entre las dos lecturas es el doble del campo, 51,6 µT, que son 5,1 mV, **un escalón del ADC**.

Con un ADC sin ruido, eso daría 24,8 o 49,6 µT según dónde cayese el reposo dentro de un escalón: un error de hasta el 100 %. Aquí es donde el ruido del sensor ayuda. La hoja da una densidad de ruido de 130 nT/√Hz en un ancho de banda de 20 kHz, unos 18 µT eficaces, 1,8 mV: casi cuatro décimas de escalón. Si nada lo filtra, cada conversión cae unas veces en un código y otras en el vecino, en proporción a dónde está la tensión de verdad, y el promedio de 256 recupera la fracción de escalón (capítulo 24 de *Analógica*). Compruébalo con un modelo del ADC con y sin ese ruido:

```python
import random

def promedio_adc(v, ruido, n=256):
    """Media de n conversiones de 10 bits con 5 V de referencia, con ruido gaussiano en la entrada."""
    return sum(min(1023, max(0, int((v + random.gauss(0, ruido)) * 1024 / 5))) for _ in range(n)) / n

def tierra(v_reposo, ruido):
    norte = promedio_adc(v_reposo + SENS * B_TIERRA * 1e3, ruido)
    sur = promedio_adc(v_reposo - SENS * B_TIERRA * 1e3, ruido)
    return (norte - sur) * 5 / 1024 / SENS / 2 * 1e3        # µT

ruido_sensor = 130e-9 * math.sqrt(20e3) * 0.100 * 1e3         # V eficaces a la salida
print(round(ruido_sensor * 1e3, 2), "mV")  # => 1.84 mV
print([round(tierra(v, 0.0), 1) for v in (2.512, 2.5171)])  # => [24.8, 49.6]
random.seed(15)
medidas = [tierra(2.512, ruido_sensor) for _ in range(20)]
media = sum(medidas) / len(medidas)
dispersion = math.sqrt(sum((m - media) ** 2 for m in medidas) / (len(medidas) - 1))
print(abs(media - 25.8) < 1.5, dispersion < 2.5)  # => True True
```

Sin ruido, 24,8 o 49,6 µT, según el reposo. Con el ruido del propio sensor, la media de veinte medidas está a menos de 1,5 µT del valor real, con una dispersión de un par de microteslas por medida. Por eso este montaje **no lleva condensador** en ADC0: un filtro de 160 Hz (10 kΩ y 100 nF) bajaría el ruido a 0,2 mV, un 4 % de escalón, y el promedio ya no interpolaría.

Hay un método mejor, que no depende de la sensibilidad del sensor: usar las bobinas para **anular** el campo de la Tierra. Con la sonda en el centro, sube la corriente poco a poco hasta que la lectura sea la misma con la sonda mirando al norte y al sur: en ese punto, el campo de las bobinas compensa al terrestre y la sonda solo ve su reposo. Ese campo es 1,797 mT/A por la corriente, unos 14,4 mA. La medida depende solo de la geometría de las bobinas y del amperímetro, como la calibración. Si tu fuente no regula bien unos pocos miliamperios, pon 330 Ω en serie y usa el modo de tensión: 14,4 mA son unos 4,8 V.

<details class="ej" markdown="1">
<summary>Pista: el campo terrestre sale el doble o la mitad del esperado, y cambia al mover el montaje por la mesa</summary>

Dentro de una casa, el hierro (la armadura del hormigón, los radiadores, el frigorífico) deforma el campo de la Tierra: cerca de una viga puede cambiar decenas de microteslas en un metro, y su dirección, decenas de grados; la aguja de la brújula también se desvía. Lo que mides es el campo **local**. Lejos de todo (en el centro de una habitación grande, o fuera), el valor debe acercarse al del modelo WMM.
</details>

## Avería

Un compañero monta las bobinas y obtiene, a 1 A y con la sonda calibrada en el centro con el método de la etapa 3, un desastre: la calibración falla (`calibrada: 0`). Con la calibración nominal (sin calibrar), la sonda da **5 µT** en el centro, **−420 µT** a z = +15 mm y **+410 µT** a z = −15 mm. La resistencia de las bobinas es de 4,86 Ω y el amperímetro marca 1,00 A.

<details class="ej" markdown="1">
<summary>¿Qué le pasa al montaje, y qué dicen sus números?</summary>

Un campo nulo en el centro que cambia de signo a cada lado es la firma de las bobinas **conectadas al revés**: las dos corrientes giran en sentidos opuestos (una configuración anti-Helmholtz). En el centro, cada bobina crea el mismo campo y se restan; a los lados, gana la más cercana. El modelo, con la segunda bobina al revés:

```python
for z_mm in (-15, 0, 15):
    b = helmholtz(0.0, z_mm / 1e3, sentidos=(1, -1))[1]
    print(f"z = {z_mm:3d} mm: {b * 1e6:6.0f} µT")
```

```text
z = -15 mm:    414 µT
z =   0 mm:      0 µT
z =  15 mm:   -414 µT
```

±414 µT a 15 mm del centro, como mide (los 5 µT del centro son el error del cero nominal y la desalineación del carro). La calibración falla porque en el centro no hay campo: la diferencia con el cero está por debajo del mínimo y el programa la rechaza, que es justo lo que tenía que hacer. La cura: dar la vuelta a las conexiones de una sola bobina.

No es un montaje inútil: el campo de un par anti-Helmholtz crece linealmente desde el centro, con un **gradiente** constante, unos 27,6 mT/m por amperio aquí. Es lo que se usa para atrapar átomos fríos en las trampas magneto-ópticas y para medir la susceptibilidad de un material por la fuerza que siente en un gradiente (capítulo 14: un dipolo en un campo no uniforme).
</details>

## Para ir más allá

- **La relación e/m.** Las bobinas de Helmholtz de 150 mm son las de los tubos de e/m de los laboratorios de física (que suelen llevarlas más grandes). Calcula, con el capítulo 12, qué corriente haría falta para que un electrón de 100 eV describiese un círculo de 40 mm de radio, y por qué el tubo necesita un gas a baja presión para que se vea el haz.
- **Un magnetómetro de tres ejes.** Tres pares de bobinas perpendiculares, cada uno con su corriente, anulan las tres componentes del campo terrestre y dejan una zona de «campo cero» en el centro: así se prueban los magnetómetros de los satélites. Con dos pares ya puedes orientar una brújula hacia donde quieras.
- **El ruido como señal.** Mide la dispersión de 100 lecturas de 256 conversiones con las bobinas apagadas y compárala con lo que da la hoja (130 nT/√Hz): un ruido mucho mayor indica interferencias (un cargador de móvil cerca, la fuente conmutada del portátil), y el capítulo 23 de *Analógica* te dice cómo sumarlas.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué sale cada valor</summary>

**Resistencia y calor.** 141 m de hilo de 0,8 mm (0,503 mm²) con la resistividad del cobre recocido dan 4,85 Ω; la potencia va con el cuadrado de la corriente, 4,8 W a 1 A y 19,4 W a 2 A. Como la fuente trabaja en modo de corriente, el calor no cambia el campo, solo la tensión: a diferencia del electroimán del proyecto 5 de *Máquinas*, aquí no hay deriva.

**El campo en el centro.** Con la condición de Helmholtz, el campo de cada bobina en el centro (a R/2 de ella) es μ0·N·I·R²/(2·(R² + R²/4)^{3/2}) = (4/5)^{3/2}·μ0·N·I/(2R), y las dos suman (4/5)^{3/2}·μ0·N·I/R: 1,7984 mT/A. Las espiras repartidas por la sección del bobinado lo bajan un 0,05 %, porque las de dentro (más pequeñas) suben el campo y las de fuera lo bajan casi en la misma medida, y las de los lados, más lejos del centro, lo bajan algo. Lo que de verdad limita la exactitud es la geometría: el radio medio con ±0,5 mm es un ±0,7 %, la separación con ±1 mm un ±0,2 % (alrededor de d = R, el campo en el centro cambia poco con d), y el amperímetro, ±0,5 %. Un ±1 % es honrado.

**La uniformidad.** Con d = R se anulan la primera, la segunda y la tercera derivada del campo en el centro, y la desviación crece con la cuarta potencia de la distancia: el 0,15 % a 15 mm se convierte en un 2,4 % a 30 mm (dieciséis veces más). Fuera del eje, el término de cuarto orden es unas tres veces menor y el campo cae más despacio. La zona del 1 % mide unos 47 mm a lo largo del eje y 57 mm de través: para calibrar una sonda pequeña sobra.

**La calibración.** Las bobinas son un patrón porque su campo depende de la geometría y de una corriente que se mide con un ±0,5 %; el sensor, de una sensibilidad con ±5 % y un reposo con ±70 mV, que además cambian con la temperatura (0,12 %/°C típico en las versiones A, que compensan la deriva de los imanes de neodimio). Calibrar el sensor contra las bobinas convierte el ±5 % en el ±1 % de las bobinas. Que la medida sea ratiométrica hace que la tensión del USB no importe.

**La resolución.** Cada escalón de 4,88 mV son 48,8 µT. Sin ruido, el promedio no gana nada (simavr); con el ruido del sensor (casi 0,4 escalones eficaces), la media de 256 conversiones interpola hasta una centésima de escalón, y un filtro de paso bajo en la entrada destruiría esa interpolación.

**La Tierra.** La componente horizontal en Madrid, 25,8 µT, es la del modelo WMM2025 para 2027 (calculada, no medida: el modelo da el campo de la Tierra sin las deformaciones locales del hierro de los edificios). El método de las dos orientaciones mide 2·B con la sensibilidad calibrada; el de la anulación, B = k·I con la constante de las bobinas, sin depender del sensor más que como detector de cero.

**La avería.** Con una bobina al revés, las dos aportan lo mismo en el centro con signos contrarios, y el gradiente del campo es el doble de la pendiente del campo de una sola bobina en su punto de inflexión.

### Detalles que merece la pena mirar

- Un patrón de campo no tiene por qué ser caro: dos bobinas, una regla y un buen amperímetro dan B con un 1 %, mejor que la hoja de datos de cualquier sensor barato.
- El cero de un sensor Hall se toma **en su sitio**, con todo apagado: incluye el reposo del chip y el campo de la Tierra, que cambia con la orientación.
- El ruido justo es un aliado: casi 0,4 escalones eficaces bastan para que el sobremuestreo dé microteslas con un ADC de 49 µT por escalón. Quitarlo con un filtro empeora la medida.
</details>
