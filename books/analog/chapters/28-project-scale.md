# Proyecto final de mesa: báscula

Este proyecto junta el libro entero en un aparato que usarás en la cocina: una **báscula de 1 kg** con una célula de carga, un amplificador de instrumentación con dos MCP6002, un filtro, el ADC del ATmega con sobremuestreo y un firmware que hace la tara y la calibración de dos puntos. Lo analógico está simulado en ngspice; el firmware, en simavr. La cadena es la que diseñó el capítulo 26 y cuyo presupuesto de error calculó el 27: aquí se monta, se ajusta y se compara con lo que la báscula debería dar.

Repasa el puente y el amplificador de instrumentación (capítulo 26), el presupuesto de error y la calibración (capítulo 27), el ADC y su impedancia de fuente (capítulo 24 y capítulo 16 de *Electrónica digital*), el filtro paso bajo (capítulo 22) y el offset del operacional real (capítulo 17).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: calcula antes de montar y razona cada diferencia. Todo va a 5 V del USB de la placa del ATmega; **el MCP6002 admite como mucho 6 V** (hoja de datos DS20001733L). Atornilla la célula a dos tablas o placas rígidas por sus extremos, con la flecha hacia abajo y sin que el centro toque nada: una célula mal sujeta da lecturas que ninguna electrónica arregla. Los valores de este capítulo salen de cálculos y simulaciones con los modelos del libro, no de medidas.

## Lo que necesitas

- Una **célula de carga de barra de 1 kg** (1,0 ± 0,15 mV/V, unos 1000 Ω, según las fichas genéricas del capítulo 26), con su soporte.
- **Dos MCP6002**.
- **Resistencias al 1 %**, de película metálica: 47 kΩ (×2), 1 kΩ, 10 kΩ (×3), 82 kΩ (×2), 91 kΩ y 100 kΩ. Las seis primeras fijan la ganancia: si puedes, mide las parejas y empareja las más parecidas.
- Un **trimmer multivuelta de 10 kΩ** (de 15 o 25 vueltas) para el ajuste de cero.
- **Condensadores**: 220 nF (×2) de película o C0G (marcados «224»), 1 µF (×2) y 100 nF de desacoplo (×2).
- La placa con el ATmega328P del libro 2, con su USB-serie.
- **Masas de calibración**: una de 500 g conocida con ±0,5 g o mejor. Si no tienes pesas, las monedas de euro tienen masas oficiales (8,50 g la de 2 €, según el Banco Central Europeo), aunque cada moneda tiene su tolerancia y su desgaste; o pesa un objeto en una báscula de confianza.
- Multímetro con escala de milivoltios y osciloscopio.

## El circuito

![Esquema completo de la báscula. La célula de carga de 1 kg tiene el hilo rojo (excitación +) a 5 V de AVCC, el negro a masa, el verde en outp y el blanco en outn. Ajuste de cero: un trimmer de 10 kΩ va de 5 V a masa y su cursor w inyecta corriente en outp a través de Rz de 100 kΩ. Amplificador: outp entra por la entrada + de A1 y outn por la + de A2; la entrada − de A1 es f1 y la de A2, f2; RG de 1 kΩ va de f1 a f2, R5 de 47 kΩ de o1 (salida de A1) a f1 y R6 de 47 kΩ de o2 (salida de A2) a f2. o1 pasa por R8 de 10 kΩ al nodo np, entrada + de A3, y de np a ref están en paralelo R10 de 82 kΩ y C10 de 220 nF. o2 pasa por R7 de 10 kΩ al nodo nm, entrada − de A3, y de nm a la salida o3 están en paralelo R9 de 82 kΩ y C9 de 220 nF. o3 pasa por R13 de 10 kΩ al nodo adc, el pin ADC0 del ATmega, con C13 de 1 µF de adc a masa. Referencia: R11 de 91 kΩ de 5 V al nodo dr, R12 de 10 kΩ y C11 de 1 µF de dr a masa, y A4 como seguidor de dr, cuya salida es ref.](figures/28-scale-circuit.svg "La báscula: célula, ajuste de cero, amplificador de instrumentación filtrado y entrada del ADC")

El primer MCP6002 lleva A1 y A2; el segundo, A3 y A4. La célula se alimenta de AVCC (medida **ratiométrica**, capítulo 26). El trimmer inyecta por Rz una pequeña corriente en `outp` que compensa los offsets y el desequilibrio de la célula **antes** de amplificar. C9 y C10 hacen del diferencial un paso bajo; R13 y C13 añaden otro polo y un depósito para el muestreo del ADC (capítulo 24).

## Las medidas esperadas

Los cálculos a mano: sensibilidad a la salida, gramos por escalón del ADC, alcance del ajuste de cero, la referencia con sus tolerancias y cuánto sube la salida con 1 kg en 500 básculas al azar (célula ±15 %, resistencias al 1 %):

```python
import random

V = 5.0
G1, G2 = 1 + 2 * 47e3 / 1e3, 82e3 / 10e3
CARGA = 100e3 / (100e3 + 500)            # Rz carga la rama outp (500 Ω de Thévenin)
S_OUT = V * 1e-3 / 1000 * (1 + CARGA) / 2 * G1 * G2     # V por gramo en la salida
print(round(S_OUT * 1e3, 3))  # => 3.885
print(round(5 / 1024 / S_OUT, 3))  # => 1.257

# Alcance del ajuste de cero: el cursor de 0 a 5 V, inyectado por 100 kΩ en 500 Ω
alcance = (V / 2) * 500 / (100e3 + 500)
print(round(alcance * 1e3, 1))  # => 12.4
print(round(2 * 4.5 + 0.1 * V, 1))  # => 9.5

# Referencia: divisor de 91 kΩ y 10 kΩ, en los extremos de su tolerancia
ref_min = V * 9.9 / (9.9 + 91.91)
ref_max = V * 10.1 / (10.1 + 90.09)
print(round(V * 10 / 101, 3), round(ref_min, 3), round(ref_max, 3))  # => 0.495 0.486 0.504

random.seed(28)
u = random.uniform
saltos = []
for _ in range(500):
    g1 = 1 + (47e3 * u(0.99, 1.01) + 47e3 * u(0.99, 1.01)) / (1e3 * u(0.99, 1.01))
    g2 = 82e3 * u(0.99, 1.01) / (10e3 * u(0.99, 1.01))
    saltos.append(V * 1e-3 * u(0.85, 1.15) * (1 + CARGA) / 2 * g1 * g2)
saltos.sort()
print(round(saltos[5], 2), round(saltos[-6], 2))  # => 3.3 4.5
```

El ajuste alcanza ±12,4 mV en la entrada y el peor caso que tiene que compensar es de 9,5 mV (los dos offsets máximos del MCP6002 en contra más el desequilibrio de ±0,1 mV/V de la célula). La simulación de la etapa, con los modelos del libro (capítulos 2, 5, 6 y 17) escritos en `modelos.lib`:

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
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=2m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

```spice
Etapa de la bascula: celula, ajuste de cero, INA, filtro y patilla del ADC
.include modelos.lib
.param m=0
.param d={m/1000}
Vcc vcc 0 5
Ra vcc outn {1000+d}
Rb outn 0 {1000-d}
Rc vcc outp {1000-d}
Rd outp 0 {1000+d}
Rp1 vcc w 5k
Rp2 w 0 5k
Rz w outp 100k
X1 outp f1 vcc 0 o1 MCP6002
X2 outn f2 vcc 0 o2 MCP6002
R5 o1 f1 47k
RG f1 f2 1k
R6 o2 f2 47k
R7 o2 nm 10k
R9 nm o3 82k
C9 nm o3 220n
R8 o1 np 10k
R10 np ref 82k
C10 np ref 220n
X3 np nm vcc 0 o3 MCP6002
R11 vcc dr 91k
R12 dr 0 10k
C11 dr 0 1u
X4 dr ref vcc 0 ref MCP6002
R13 o3 adc 10k
C13 adc 0 1u
.nodeset v(o1)=2.5 v(o2)=2.5 v(o3)=0.5 v(adc)=0.5 v(ref)=0.5 v(f1)=2.5 v(f2)=2.5
.control
op
let v0 = v(adc)
let consumo = -i(vcc)
print v0  $ => 0,4951 V
print consumo  $ => 5,95 mA
alterparam m=500
reset
op
let v500 = v(adc)
print v500  $ => 2,437 V
alterparam m=1000
reset
op
let v1000 = v(adc)
print v1000  $ => 4,380 V
.endc
.end
```

El trimmer está simulado en el centro (dos resistencias de 5 kΩ): con el modelo, sin offsets, no hace falta corregir nada. La respuesta en frecuencia, con el puente sustituido por dos fuentes que dan la señal diferencial:

```spice
Respuesta en frecuencia de la etapa de la bascula
.include modelos.lib
Vcc vcc 0 5
Vp outp 0 dc 2.5 ac 0.5
Vn outn 0 dc 2.5 ac 0.5 180
X1 outp f1 vcc 0 o1 MCP6002
X2 outn f2 vcc 0 o2 MCP6002
R5 o1 f1 47k
RG f1 f2 1k
R6 o2 f2 47k
R7 o2 nm 10k
R9 nm o3 82k
C9 nm o3 220n
R8 o1 np 10k
R10 np ref 82k
C10 np ref 220n
X3 np nm vcc 0 o3 MCP6002
R11 vcc dr 91k
R12 dr 0 10k
C11 dr 0 1u
X4 dr ref vcc 0 ref MCP6002
R13 o3 adc 10k
C13 adc 0 1u
.control
ac dec 50 0.1 10k
meas ac g0 find vdb(adc) at=0.1
let nivel = g0 - 3.0103
meas ac fc when vdb(adc)=nivel fall=1
meas ac g50 find vdb(adc) at=50
let atenuacion = g0 - g50
print g0  $ => 57,83
print fc  $ => 7,18 Hz
print atenuacion  $ => 25,56
.endc
.end
```

| Medida | Esperado | Margen razonable |
|---|---|---|
| Excitación del puente | 5,0 V (la del USB) | 4,75 a 5,25 V: no importa, es ratiométrica |
| `outp` y `outn` sin peso | 2,50 V | ±1 mV entre ellas (±0,1 mV/V) |
| `outp` − `outn` con 500 g | 2,5 mV | 2,1 a 2,9 mV (célula ±15 %) |
| `ref` | 0,495 V | 0,486 a 0,504 V |
| `o1` y `o2` sin peso, antes de ajustar | 2,50 V | ±0,45 V (offsets × 95) |
| `adc` sin peso, tras el ajuste | la que ajustes: 0,40 a 0,50 V | — |
| Subida de `adc` con 1 kg | 3,885 V | 3,3 a 4,5 V |
| Gramos por escalón del ADC | 1,26 g | 1,1 a 1,5 g |
| Frecuencia de corte del filtro | 7,2 Hz | ±15 % (condensadores) |
| Atenuación a 50 Hz | 25,6 dB | ±2 dB |
| Consumo de la etapa | 5,9 mA | casi todo, la célula |
| Error leyendo 1 kg, tarando antes (capítulo 27) | 2 g (mediana) | 4,7 g (95 %) |

Fíjate en el margen de la subida con 1 kg: con una célula del +15 % y la ganancia alta, 4,5 V; si además dejas el cero en 0,5 V, la salida llegaría a 5 V y se recortaría antes del kilo. Por eso conviene ajustar el cero entre 0,40 y 0,50 V, y si con 1 kg tu salida pasa de 4,8 V, cambia RG por 1,1 kΩ.

## Etapa 1: el puente

Identifica los hilos de la célula con el óhmetro (capítulo 26) y aliméntala con 5 V. Mide con el multímetro en la escala de milivoltios entre `outp` y `outn`: sin peso, unas décimas de milivoltio (el desequilibrio de cero); con 500 g, unos 2,5 mV más. Si la tensión baja al poner peso, intercambia `outp` y `outn`: la célula está al revés o los colores no son los habituales.

<details class="ej" markdown="1">
<summary>Pista: por qué la célula no va a otra fuente</summary>

Una fuente más limpia o de más tensión daría más señal, pero rompería lo ratiométrico (avería del capítulo 26), y con 10 V el puente disiparía 100 mW y derivaría más al calentarse (capítulo 27). Lo que sí conviene es que AVCC tenga su filtro desde VCC, como recomienda la hoja de datos del ATmega.
</details>

## Etapa 2: el amplificador y el ajuste de cero

Monta A1, A2 con R5, R6 y RG, y A4 con su divisor. Antes de montar A3, mide `o1` y `o2` sin peso: los dos cerca de 2,5 V, con una diferencia que es el offset y el desequilibrio multiplicados por 95. Monta A3 y el trimmer, pon el cursor a la mitad y mide `o3`. Puede que esté pegada a un raíl: es lo que predijo el capítulo 26. Gira el trimmer hasta que `o3` baje a unos 0,45 V. Con un multivuelta de 25 vueltas, cada vuelta mueve la salida unos 0,8 V: ve despacio al final.

<details class="ej" markdown="1">
<summary>Pista: por qué el ajuste va en el puente y no en la referencia</summary>

Mover `ref` mueve la salida voltio a voltio, pero el offset a compensar está en la entrada multiplicado por 779: hasta 7 V, más que todo el rango de `ref`. Compensarlo donde nace, antes de la ganancia, solo exige inyectar unos milivoltios, y la primera etapa no llega a saturarse por el camino. Que el trimmer cuelgue de los mismos 5 V que el puente mantiene la medida ratiométrica. El precio es una deriva nueva: la de Rz (capítulo 27).
</details>

<details class="ej" markdown="1">
<summary>Pista: comprobar la ganancia sin pesas</summary>

Pon en paralelo con una de las ramas de la célula, entre `outn` y masa, una resistencia de 1 MΩ: baja esa rama de 1000 Ω a 999 Ω y el puente se desequilibra 1,25 mV, lo mismo que con unos 250 g (compruébalo con el divisor). Es el **shunt de calibración** que usan los equipos de galgas: comprueba la electrónica sin depender de la mecánica.
</details>

## Etapa 3: el filtro y la entrada del ADC

Añade C9 y C10 sobre R9 y R10, y R13 con C13 hasta la patilla ADC0. Con el osciloscopio en `o3`, toca con el dedo los cables de la célula: verás el zumbido de 50 Hz que recoges, atenuado por el filtro. En `adc` debería ser casi invisible. La señal tarda en asentarse: con dos polos de 8,8 y 15,9 Hz, del orden de 150 ms al poner o quitar peso.

<details class="ej" markdown="1">
<summary>Pista: los 10 kΩ de R13 y lo que pide el ADC</summary>

La hoja de datos del ATmega recomienda fuentes de 10 kΩ o menos (capítulo 16 de *Electrónica digital*). R13 está en el límite, pero C13, de 1 µF, hace de depósito: cuando el condensador de muestreo, de 14 pF, se conecta, toma su carga de C13 y la tensión apenas baja 14 pF/1 µF, una parte en setenta mil. El precio es que la entrada se recupera con τ = 10 ms: vale para una báscula, no para una señal rápida. La corriente de fuga del pin del ADC por R13 da un offset fijo, que la tara quita.
</details>

## Etapa 4: el firmware

Carga el `uart.h` de siempre (el del capítulo 16 de *Electrónica digital*):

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

La lógica va aparte, sin tocar el hardware (como el termostato del capítulo 18 de *Electrónica digital*). Trabaja con la **suma de 16 lecturas** (0 a 16 368), que gana resolución si hay algo de ruido (capítulo 24). La tara guarda el cero; la calibración, la escala; la conversión es la regla de tres del capítulo 27 con enteros de 32 bits y redondeo simétrico (−0,6 g da −1, no 0):

```avr
// archivo: bascula.h
// La lógica de la báscula, sin tocar el hardware: tara, calibración y conversión a gramos.
#ifndef BASCULA_H
#define BASCULA_H
#include <stdint.h>

typedef struct {
    uint16_t cero;       // suma de 16 lecturas con el plato vacío (o con el recipiente)
    uint16_t escala;     // cuánto sube la suma con el peso de calibración
    uint16_t peso_cal;   // ese peso, en gramos
} Bascula;

void bascula_tarar(Bascula *b, uint16_t suma);
uint8_t bascula_calibrar(Bascula *b, uint16_t suma, uint16_t gramos);
int32_t bascula_gramos(const Bascula *b, uint16_t suma);
#endif
```

```avr
// archivo: bascula.c
#include "bascula.h"

#define ESCALA_MINIMA (16 * 50)   // 50 escalones del ADC: menos, y la calibración no vale

void bascula_tarar(Bascula *b, uint16_t suma) {
    b->cero = suma;                              // un punto: solo el offset
}

uint8_t bascula_calibrar(Bascula *b, uint16_t suma, uint16_t gramos) {
    if (suma < b->cero + ESCALA_MINIMA) return 0;   // sin peso, o al revés
    b->escala = suma - b->cero;                  // el segundo punto: la ganancia
    b->peso_cal = gramos;
    return 1;
}

int32_t bascula_gramos(const Bascula *b, uint16_t suma) {
    int32_t num = ((int32_t)suma - b->cero) * b->peso_cal;   // como mucho 16368 · 65535: cabe
    int32_t mitad = b->escala / 2;
    return (num >= 0 ? num + mitad : num - mitad) / b->escala;  // redondeo simétrico
}
```

Para probarlo en simavr hacen falta las tensiones que vería ADC0. Salen de la simulación de la etapa con una célula de **0,92 mV/V** (dentro de su ±15 %, para que la calibración tenga algo que corregir): 0,495 V sin peso, 2,282 V con 500 g, 1,389 V con 250 g, 0,895 V con un cuenco de 112 g y 1,539 V con el cuenco y 180 g de harina (la misma netlist de arriba con `d={0.92*m/1000}`). El programa sigue un guion: tara al encender, calibra con la pesa de 500 g, pesa algo, tara con el cuenco, pesa la harina y quita el cuenco:

```avr
// adc: ADC0 = 495 mV; ADC0 = 2282 mV @ 500 ms; ADC0 = 1389 mV @ 1 s; ADC0 = 895 mV @ 1,5 s; ADC0 = 1539 mV @ 2 s; ADC0 = 495 mV @ 2,5 s
// con: bascula.c
#include "uart.h"
#include "bascula.h"
#include <util/delay.h>

static uint16_t leer16(void) {                   // sobremuestreo: suma de 16 conversiones
    uint16_t suma = 0;
    for (uint8_t i = 0; i < 16; i++) {
        ADCSRA |= _BV(ADSC);
        while (ADCSRA & _BV(ADSC)) {}
        suma += ADC;
    }
    return suma;
}

int main(void) {
    uart_iniciar();
    ADMUX = _BV(REFS0);                          // AVCC como referencia, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);   // 125 kHz
    leer16();                                    // la primera conversión, se descarta
    Bascula b = {0, 0, 0};
    _delay_ms(250);
    bascula_tarar(&b, leer16());
    printf("plato vacio: %u\n", b.cero);  // => plato vacio: 1616
    _delay_ms(500);                               // pones la pesa de 500 g
    uint8_t ok = bascula_calibrar(&b, leer16(), 500);
    printf("calibrada: %u, %u por 500 g\n", ok, b.escala);  // => calibrada: 1, 5840 por 500 g
    _delay_ms(500);                               // quitas la pesa y pones 250 g
    printf("%ld g\n", bascula_gramos(&b, leer16()));  // => 251 g
    _delay_ms(500);                               // un cuenco vacío: tara
    bascula_tarar(&b, leer16());
    printf("tara: %ld g\n", bascula_gramos(&b, leer16()));  // => tara: 0 g
    _delay_ms(500);                               // 180 g de harina en el cuenco
    printf("%ld g\n", bascula_gramos(&b, leer16()));  // => 179 g
    _delay_ms(500);                               // quitas el cuenco
    printf("%ld g\n", bascula_gramos(&b, leer16()));  // => -112 g
}
```

250 g leen 251 y 180 g leen 179: cada escalón vale aquí 1,37 g (la célula da menos que la nominal), y el ADC de simavr no tiene ruido, así que las 16 lecturas son idénticas y el sobremuestreo no añade resolución. En la mesa, el ruido de la entrada (capítulo 27) mueve la salida alrededor de un escalón y el promedio interpola, a cambio de que la última cifra baile ±1 g. Y simavr escala con 1023 en lugar de 1024 (capítulo 16 de *Electrónica digital*): la calibración se lo traga, como la sensibilidad de la célula y la ganancia. Ninguna constante del programa depende de ellas.

<details class="ej" markdown="1">
<summary>Pista: el bucle de verdad</summary>

El de la cocina lee cada 100 ms y presenta; un pulsador con antirrebote (capítulo 18 de *Circuitos*) tara, y otro, mantenido al encender, calibra. Guarda `escala` y `peso_cal` en la EEPROM con `eeprom_update_word` (de `avr/eeprom.h`); la tara, no.
</details>

## Etapa 5: lo esperado frente a la mesa

Calibra con tu masa de 500 g y pesa cosas conocidas: tarando antes, según el capítulo 27, dentro de ±2 g la mayoría de las veces y de ±5 g casi siempre. Pesa diez veces el mismo objeto: si la dispersión es de ±1 g pero el valor está desplazado, recalibra; si es mayor, busca en la mecánica (un soporte que roza) o en el ruido (la avería).

## Avería

Montada la báscula, sin nada encima, la lectura salta sin parar entre −20 y +20 g. Mides:

- En `adc`, con el osciloscopio disparado por la red: una senoidal de 50 Hz de unos 156 mV pico a pico sobre los 0,45 V de continua.
- En `o3`: la misma senoidal, de unos 515 mV pico a pico.
- Los condensadores sobre R9 y R10 llevan escrito «221».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

«221» son 22 × 10¹ pF = 220 pF, no 220 nF («224»). Con 220 pF, el polo del diferencial se va a 8,8 kHz y a 50 Hz solo atenúa R13 con C13. La simulación en alterna con 220 pF:

```spice
Averia: la etapa de la bascula con 220 pF en lugar de 220 nF
.include modelos.lib
Vcc vcc 0 5
Vp outp 0 dc 2.5 ac 0.5
Vn outn 0 dc 2.5 ac 0.5 180
X1 outp f1 vcc 0 o1 MCP6002
X2 outn f2 vcc 0 o2 MCP6002
R5 o1 f1 47k
RG f1 f2 1k
R6 o2 f2 47k
R7 o2 nm 10k
R9 nm o3 82k
C9 nm o3 220p
R8 o1 np 10k
R10 np ref 82k
C10 np ref 220p
X3 np nm vcc 0 o3 MCP6002
R11 vcc dr 91k
R12 dr 0 10k
C11 dr 0 1u
X4 dr ref vcc 0 ref MCP6002
R13 o3 adc 10k
C13 adc 0 1u
.control
ac dec 50 0.1 10k
meas ac g50 find vdb(adc) at=50
meas ac o50 find vdb(o3) at=50
print g50  $ => 47,47
print o50  $ => 57,83
.endc
.end
```

A 50 Hz, la ganancia hasta la patilla es de 47,5 dB (236 veces) y hasta `o3`, la ganancia entera, 57,8 dB: el cociente, 3,3, es exactamente el de las dos medidas (515/156). Con los 220 nF correctos, la ganancia a 50 Hz hasta la patilla sería de 32,3 dB (la de la simulación de las medidas esperadas, 57,83 − 25,56). Con las cifras:

```python
g_mal, g_bien = 10 ** (47.47 / 20), 10 ** ((57.83 - 25.56) / 20)
zumbido_entrada = 0.156 / g_mal                  # V pico a pico en la entrada
print(round(zumbido_entrada * 1e6))  # => 660
print(round(0.156 / 2 / S_OUT))  # => 20
print(round(zumbido_entrada * g_bien / 2 / S_OUT, 1))  # => 3.5
```

Los 660 µV pico a pico de zumbido en la entrada son mucho: cables de la célula largos, sin trenzar o junto a cables de red. El firmware toma las 16 lecturas en 1,7 ms, así que cada suma es casi una foto instantánea de la senoidal: 78 mV de pico, 20 g arriba y abajo. Con los 220 nF, quedarían ±3,5 g; el resto se arregla en el origen (cables cortos y trenzados) o en el firmware (siguiente sección). El razonamiento: los 50 Hz exactos, disparados por la red, descartan el ruido propio del circuito, y el cociente entre `o3` y `adc` dice qué parte del filtro funciona.
</details>

## Para ir más allá

- **Promediar un periodo de red entero.** Si las 16 lecturas se reparten en 20 ms exactos (una cada 1,25 ms, con el Timer1 en modo CTC y OCR1A = 2499 con preescalado 8), la suma de una senoidal de 50 Hz, y de sus armónicos hasta el 15.º, es cero sea cual sea su fase. Compruébalo en Python antes de programarlo:

  ```python
  import math

  def peor_suma(separacion, n=16):
      return max(abs(sum(math.sin(2 * math.pi * 50 * (k * separacion) + f / 100)
                         for k in range(n))) / n for f in range(629))

  print(round(peor_suma(104e-6), 3), round(peor_suma(1.25e-3), 6))  # => 0.952 0.0
  ```

  Con las lecturas seguidas, el promedio conserva el 95 % del zumbido; repartidas en 20 ms, nada.
- **Sobrecarga**: si alguna lectura vale 1023, la salida está recortada. Que el firmware muestre «----» en lugar de un peso falso.
- **Autocero** (capítulo 27): si la lectura lleva 2 s quieta dentro de ±0,5 g, acerca el cero un poco a ella.
- **Un ADC de báscula**: los módulos baratos llevan un ADC sigma-delta de 24 bits con amplificador integrado y la excitación como referencia. Compara su ruido y su deriva con tu presupuesto.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos, simulación y por qué cada valor</summary>

**Sensibilidad.** La célula da 1 mV/V × 5 V = 5 mV a 1 kg, 5 µV/g. Rz (100 kΩ) carga la rama `outp`, cuya resistencia de Thévenin es de 500 Ω, y le quita un 0,5 % de su mitad de la señal: 4,99 µV/g. Por 95 × 8,2 = 779, la salida sube 3,885 mV/g, y la simulación da (4,380 − 0,495)/1000 = 3,885 mV/g. Un escalón del ADC (4,88 mV) son 1,257 g.

**Ganancias.** La primera etapa, 95 para la diferencia y 1 para el modo común: `o1` y `o2` quedan en 2,5 ± 0,24 V con un kilo. El diferencial, 8,2. Toda la ganancia en la primera etapa haría que sus salidas, montadas sobre 2,5 V, se saturasen con los offsets antes del ajuste.

**Ajuste de cero.** Con el cursor en un extremo, la corriente por Rz mueve `outp` (5/2)·500/100,5 k = 12,4 mV; el peor caso a compensar, 9,5 mV. El ajuste es ratiométrico porque el trimmer cuelga de los mismos 5 V.

**Referencia.** 0,495 V (0,486 a 0,504 V con el 1 %). Su valor exacto no importa, pero sale de AVCC (ratiométrica) y por un seguidor: R10 tiene que ver una fuente de impedancia casi nula o desequilibraría el diferencial.

**Filtro.** Dos polos: 1/(2π · 82 kΩ · 220 nF) = 8,8 Hz y 1/(2π · 10 kΩ · 1 µF) = 15,9 Hz. Juntos, −3 dB a 7,2 Hz y 25,6 dB de atenuación a 50 Hz, según la simulación. Los dos condensadores del diferencial tienen que ser iguales: si no, el modo común (2,5 V, y cualquier zumbido común) se cuela por el desequilibrio en alterna.

**Consumo.** 5 V sobre 1000 Ω: 5 mA en la célula; el trimmer, 0,5 mA; los cuatro operacionales del modelo, 0,4 mA; el divisor, 0,05 mA. En total, 5,95 mA en la simulación.

**Firmware.** Con la célula de 0,92 mV/V, las tensiones de la simulación dan en el ADC de simavr 101, 466, 284, 183 y 314 (⌊mV · 1023/5000⌋), y sus sumas de 16, 1616, 7456, 4544, 2928 y 5024. La escala es 7456 − 1616 = 5840 por 500 g; los 250 g, (4544 − 1616) · 500/5840 = 250,7 → 251 g; tras tarar con el cuenco (2928), la harina, (5024 − 2928) · 500/5840 = 179,45 → 179 g; y sin el cuenco, (1616 − 2928) · 500/5840 = −112,3 → −112 g. El producto más grande posible, 16 368 · 65 535, cabe en los 32 bits con signo de `int32_t`.

**Presupuesto.** Lo calculó el capítulo 27 para esta misma etapa: tarando antes de pesar, unos ±2 g en cuadratura a 500 g y 10 °C de diferencia; sin tarar, unos ±6 g, dominados por la deriva del offset de A1 y A2. En la mesa, súmale lo mecánico (el soporte, la fluencia) y lo que tu cocina meta por los cables.
</details>
