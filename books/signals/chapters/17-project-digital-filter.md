# Proyecto de mesa: un filtro digital en el ATmega

Vas a convertir el ATmega328P en un filtro: una senoide entra por un conector, el chip la muestrea 10 000 veces por segundo, la pasa por el biquad de referencia (un paso bajo Butterworth de 100 Hz) y la devuelve por el PWM, que un segundo filtro analógico convierte otra vez en una tensión continua en el tiempo. Por fuera parecerá un filtro analógico de 100 Hz más. Por dentro es la parte III entera, y en la mesa se ve cada pieza: el antialias que decide qué entra, el muestreo y su *aliasing*, el retraso, la respuesta en frecuencia de un H(z) con sus coeficientes enteros, la sobreoscilación de un escalón calculada bit a bit y la reconstrucción.

Repasa el muestreo, el *aliasing* y el retenedor de orden cero (capítulo 12), la respuesta en frecuencia de un H(z) (capítulo 13), el biquad de referencia y su `biquad.h` (capítulo 15) y el firmware, el presupuesto de ciclos y el pin de prueba del capítulo 16. Del lado analógico, el Sallen-Key de 1 kHz del capítulo 22 de *Electrónica analógica*, que ya mediste en el proyecto del capítulo 11; del microcontrolador, el ADC (capítulo 16 de *Electrónica digital*), los temporizadores y el PWM (capítulo 14) y las interrupciones (capítulo 13).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el firmware sale de juntar trozos de los capítulos 14 a 16, y las medidas esperadas se calculan con las funciones de este capítulo; las pistas están plegadas, ábrelas solo cuando te atasques. Seguridad: todo funciona con los 5 V del USB de la placa. Ninguna tensión del montaje debe salir de 0–5 V: ajusta el *offset* y la amplitud del generador **antes** de conectarlo, con el osciloscopio, porque un generador puede dar ±10 V y eso destruye la entrada del ATmega o del operacional. En la etapa en la que se puentea el antialias, la señal llega al pin a través de una resistencia de 1 kΩ, por la misma razón.

## Qué vas a construir

![Diagrama de bloques del proyecto. El generador, con 2,5 V de offset, entra en el Sallen-Key A, el antialias de 1 kHz, cuya salida va a ADC0 del ATmega328P a 16 MHz. Dentro del ATmega, el ADC convierte cada 100 µs, el biquad en Q2.14 filtra con un corte de 100 Hz y el Timer2 genera un PWM de 62,5 kHz; el Timer1 da una interrupción cada 1600 ciclos. La salida OC2A (PB3) pasa por un RC de 1 kΩ y 100 nF y por el Sallen-Key B, el filtro de reconstrucción, hasta el canal 2 del osciloscopio. El canal 1 mide la salida del generador.](figures/17-signal-chain.svg "La cadena completa: antialias, ADC, biquad, PWM y reconstrucción")

El firmware es el del capítulo 16 con una instrumentación mínima: un pin (PD7) que marca la duración de la interrupción, la salida OC1A (PB1) que cambia en cada comparación del Timer1 y sirve de referencia al osciloscopio, un contador de retrasos y un informe por la UART cada vez que la entrada da un salto: el valor de OCR2A en seis instantes después del escalón, para compararlo con el cálculo.

## Lo que necesitas

- La placa del ATmega328P a 16 MHz (un Uno o la del capítulo 10 de *Electrónica digital*), alimentada por USB, con la UART al PC.
- Un **MCP6002**, operacional doble de entrada y salida *rail-to-rail* (los dos Sallen-Key en un solo chip), con 100 nF de desacoplo entre sus patillas 8 y 4.
- Dos juegos de los componentes del Sallen-Key del capítulo 22 de *Analógica*: R1 = 7,5 kΩ y R2 = 15 kΩ al 1 %; C1 = 22 nF y C2 = 10 nF al 5 %, cerámicos C0G o de film (no X7R: su capacidad cambia con la tensión y distorsiona).
- La **masa virtual** de 2,5 V para los dos Sallen-Key: dos resistencias de 10 kΩ de 5 V a masa y un electrolítico de 10 µF en el punto medio (el negativo a masa), como en el capítulo 11.
- El **RC** delante del segundo Sallen-Key: 1 kΩ al 1 % y 100 nF de film al 5 %.
- Una resistencia de 1 kΩ y un puente (o un conmutador) para saltarse el antialias en la etapa 4.
- Generador de funciones con *offset*, osciloscopio de dos canales, polímetro y una placa de prototipos.

## Las medidas esperadas

Todo lo que se mide en la salida es el producto de cinco piezas: el antialias, el biquad, el retenedor de orden cero del PWM, el retraso entre la muestra y el ciclo de trabajo nuevo y el filtro de reconstrucción (RC más Sallen-Key B). El biquad no tiene tolerancias: sus coeficientes son enteros y su respuesta, la de su H(z) evaluado en la circunferencia unidad (capítulo 13). Los dos filtros analógicos sí, pero a 100 Hz casi no intervienen. Las funciones:

```python
import cmath
import math

FS = 10_000
R1, R2, C1, C2 = 7.5e3, 15e3, 22e-9, 10e-9        # el Sallen-Key del capítulo 22 de Analógica
RF, CF = 1e3, 100e-9                              # el RC delante del segundo
B, A = (16, 31, 15), (16384, -31313, 14991)       # el biquad de referencia, en Q2.14
LATENCIA = 125e-6                                 # de la muestra al ciclo de trabajo nuevo (capítulo 16)

def sk(f, r1=R1, r2=R2, c1=C1, c2=C2):
    """Sallen-Key de ganancia 1 con el operacional ideal."""
    s = 2j * math.pi * f
    return 1 / (1 + s * c2 * (r1 + r2) + s * s * r1 * r2 * c1 * c2)

def rc_sk(f):
    """RC de 1 kΩ y 100 nF cargado por el Sallen-Key: análisis nodal con el seguidor ideal."""
    s = 2j * math.pi * f
    vp = 1.0                                       # se impone la salida y se recorre hacia atrás
    vx = vp * (1 + s * C2 * R2)                    # nodo p: (vx − vp)/R2 = vp·s·C2
    i_r1 = (vx - vp) / R2 + (vx - vp) * s * C1     # lo que llega al nodo x por R1
    vin = vx + i_r1 * R1
    vpwm = vin + (vin * s * CF + i_r1) * RF
    return vp / vpwm

def biquad(f):
    z1 = cmath.exp(-2j * math.pi * f / FS)
    return (B[0] + B[1] * z1 + B[2] * z1 * z1) / (A[0] + A[1] * z1 + A[2] * z1 * z1)

def retenedor(f):
    x = math.pi * f / FS
    return math.sin(x) / x * cmath.exp(-1j * x)

def cadena(f, filtrar=True):
    h = sk(f) * retenedor(f) * rc_sk(f) * cmath.exp(-2j * math.pi * f * LATENCIA)
    return h * biquad(f) if filtrar else h

def db(h):
    return 20 * math.log10(abs(h))

def retraso_ms(h, f):
    """Retraso entre los cruces por 2,5 V de la entrada y la salida, en milisegundos."""
    fase = cmath.phase(h)
    while fase > 0:
        fase -= 2 * math.pi
    return -fase / (2 * math.pi * f) * 1000

print(round(db(sk(100)), 2), round(db(sk(1000)), 2), round(db(sk(9950)), 1))  # => -0.0 -3.01 -39.7
print(round(db(rc_sk(100)), 2), round(db(rc_sk(1000)), 1))  # => -0.02 -5.1
print([round(1000 * abs(cadena(f))) for f in (20, 50, 100, 200, 500)])  # => [999, 970, 706, 240, 35]
print([round(retraso_ms(cadena(f), f), 2) for f in (20, 50, 100)])  # => [3.01, 3.14, 3.23]
h = cadena(100, filtrar=False)
print(round(abs(h), 3), round(retraso_ms(h, 100), 2))  # => 0.997 0.74
```

Los filtros analógicos, con el macromodelo del MCP6002, salen igual que con el operacional ideal en la banda que importa. El antialias a 100 Hz, 1 kHz y en los dos tonos de la etapa 4, y el RC más el Sallen-Key B con el PWM de verdad a la entrada (62,5 kHz al 50 %, el peor caso del rizado). Los modelos son los del libro *Electrónica analógica*:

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
Antialias: el Sallen-Key A de 1 kHz delante del ADC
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
ac lin 1 100 100
let const.g100 = db(v(out))
ac lin 1 1k 1k
let const.g1k = db(v(out))
ac lin 1 9950 9950
let const.g9950 = db(v(out))
ac lin 1 10050 10050
let const.g10050 = db(v(out))
print const.g100  $ => 0 dB ±0,01
print const.g1k  $ => -3,01 dB ±0,05
print const.g9950  $ => -39,73 dB ±0,1
print const.g10050  $ => -39,9 dB ±0,1
.endc
.end
```

```spice
Reconstruccion: el PWM de 62,5 kHz al 50 % por el RC y el Sallen-Key B
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vpwm pwm 0 PULSE(0 5 0 10n 10n 7.99u 16u)
Rf pwm in 1k
Cf in 0 100n
R1 in x 7.5k
R2 x p 15k
C1 x out 22n
C2 p mid 10n
X1 p out vcc 0 out MCP6002
.control
tran 50n 4m 3m
meas tran vmax MAX v(out) FROM=3m TO=4m
meas tran vmin MIN v(out) FROM=3m TO=4m
meas tran vmed AVG v(out) FROM=3m TO=4m
let rizado = vmax - vmin
print vmed  $ => 2,5 V
print rizado  $ => 0,133 mV ±10 %
.endc
.end
```

**La cadena**, con una senoide de 1 V de pico a pico y 2,5 V de *offset* a la entrada (el retraso Δt se mide entre los cruces por 2,5 V de los dos canales):

| Entrada | Salida (pp) | Δt | Margen razonable |
|---|---|---|---|
| 20 Hz | 1,00 V | 3,0 ms | ±2 % (amplitud del generador y del osciloscopio) |
| 50 Hz | 0,97 V | 3,1 ms | ±2 % |
| 100 Hz | 0,71 V (−3,0 dB) | 3,2 ms | ±3 %; Δt ±0,1 ms |
| 200 Hz | 0,24 V | — | ±5 % |
| 500 Hz | 35 mV | — | entre 25 y 45 mV: son menos de dos escalones del PWM |
| 1 kHz | unos 5 mV | — | por debajo de un escalón del PWM (19,5 mV): ruido de cuantificación |
| 100 Hz, sin el biquad (etapa 2) | 1,00 V | 0,74 ms | ±2 %; Δt ±0,05 ms |

**Los filtros analógicos**, medidos por separado (1 V de pico a pico): el antialias da 1,00 V a 100 Hz y 0,71 V a 1 kHz, con el corte entre unos 950 y 1060 Hz por las tolerancias de los condensadores (el Monte Carlo del capítulo 22 de *Analógica*); el RC más el Sallen-Key B, 1,00 V a 100 Hz y 0,56 V a 1 kHz. El rizado del PWM a la salida, 0,13 mV de pico a pico: por debajo del ruido del osciloscopio.

**El escalón** (etapa 3), con una cuadrada de 10 Hz de 1 V a 4 V, y **el *aliasing*** (etapa 4), con una senoide de 4 V de pico a pico (de 0,5 a 4,5 V):

| Prueba | Lo esperado | Margen |
|---|---|---|
| Escalón: subida del 10 al 90 % | 3,4 ms | ±0,2 ms |
| Escalón: pico | 4,12 V, a los 6,5 ms del flanco; 137 mV por encima del final | ±20 mV (un escalón del PWM) |
| 9,95 kHz con antialias | 50 Hz, 40 mV de pico a pico | entre 36 y 45 mV por tolerancias |
| 9,95 kHz sin antialias (por 1 kΩ) | 50 Hz, 3,88 V de pico a pico | ±3 % |
| 10,05 kHz con antialias | 50 Hz, 39 mV | entre 36 y 45 mV |

**El firmware**, con el pin PD7 y la referencia OC1A: OC1A, cuadrada de 5 kHz; PD7, un pulso cada 100 µs, de unos 37 µs (con la instrumentación), que empieza unos 2,5 µs después de cada flanco de OC1A; y por la UART, con el escalón de 2,5 a 3 V, `escalon, OCR2A: 129 132 139 150 154 153` (calculado en la solución, bit a bit).

## Etapa 1: los dos filtros analógicos

Monta los dos Sallen-Key con las dos mitades del MCP6002 (la A entre las patillas 1, 2 y 3; la B entre 5, 6 y 7) y la masa virtual común, y el RC delante de la entrada del B. Todavía sin el ATmega: mide cada filtro con el generador, con 1 V de pico a pico y 2,5 V de *offset*, en 100 Hz y 1 kHz, y el antialias también en 9,95 kHz. Es el procedimiento del capítulo 11; si ya tienes ese Sallen-Key montado, sirve como antialias.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un RC delante del segundo Sallen-Key, si el Sallen-Key ya atenúa 62,5 kHz más de 70 dB?</summary>

Sobre el papel, un segundo orden con el corte en 1 kHz atenúa 62,5 kHz unos 72 dB. Pero a esa frecuencia, C1 (22 nF, 116 Ω a 62,5 kHz) es casi un cortocircuito entre el nodo x y la salida: la onda cuadrada de 5 V del PWM empuja por R1 una corriente de casi 0,7 mA que entra por C1 en la salida del operacional, y la salida no es una fuente ideal (el macromodelo tiene 50 Ω, y la del chip real crece con la frecuencia porque la realimentación tiene cada vez menos ganancia). Simulado sin el RC, el rizado a la salida son unos 66 mV de pico a pico, más de tres escalones del PWM. Es la fuga de los Sallen-Key a alta frecuencia del capítulo 22 de *Analógica*. El RC de 1,6 kHz quita casi toda la portadora antes de que llegue al Sallen-Key, y el rizado baja a 0,13 mV.
</details>

## Etapa 2: el ATmega sin filtrar

Conecta la salida del antialias a ADC0 (PC0, A0) y la salida PB3 (pin 11) al RC. Escribe el firmware con la interrupción del Timer1 a 10 kHz del capítulo 16, pero sin el biquad: la salida es la entrada, `y = x`. Comprueba con el osciloscopio que OC1A (PB1) da una cuadrada de 5 kHz y que PD7 da un pulso cada 100 µs. Después, con la senoide de 100 Hz, la salida tiene que ser igual a la entrada, retrasada unos 0,74 ms.

<details class="ej" markdown="1">
<summary>Pista: de dónde salen los 0,74 ms si la conversión y el cálculo duran menos de 0,2 ms</summary>

La mayor parte del retraso no es digital. A 100 Hz, el antialias tiene una fase de −8° (−8°/360° · 10 ms ≈ 0,22 ms) y el RC con el Sallen-Key B, de −12° (0,34 ms). Lo digital son unos 0,17 ms: los 125 µs desde que se retiene la muestra hasta que el PWM cambia (capítulo 16) más la mitad de un periodo de muestreo, los 50 µs del retenedor de orden cero (capítulo 12). Si mides mucho más, mira que la ganancia del canal no sea la que da el retraso: con el osciloscopio en continua y los dos canales en la misma escala, el cruce por 2,5 V es el de verdad.
</details>

<details class="ej" markdown="1">
<summary>Pista: la salida tiene escalones, sobre todo con señales pequeñas</summary>

El PWM tiene 256 niveles: 19,5 mV por escalón. Con 1 V de pico a pico, la salida recorre unos 51 niveles; con 50 mV, solo dos o tres. Los 10 bits del ADC se reducen a 8 en la salida (`y >> 7` sobre una entrada `<< 5`), y es el límite de este DAC. El filtro de reconstrucción redondea los escalones de 100 µs del retenedor, pero no puede inventar niveles intermedios. Para ver mejor señales pequeñas, el modo promedio del osciloscopio ayuda si disparas con la entrada; para tener más niveles, un DAC de verdad (en «Para ir más allá»).
</details>

## Etapa 3: el biquad

Añade el biquad de referencia con el `biquad.h` del capítulo 15 y repite el barrido de la tabla: 20, 50, 100, 200 y 500 Hz. Después, la cuadrada de 10 Hz de 1 V a 4 V: mide la subida y el pico. Por último, con la UART abierta, cambia el *offset* del generador de golpe (con la amplitud a cero) y mira el informe del escalón.

<details class="ej" markdown="1">
<summary>Pista: a 100 Hz sale 0,68 V en lugar de 0,71</summary>

Antes de culpar al filtro digital (que no tiene tolerancias), comprueba que la frecuencia de muestreo es la que crees: el periodo de PD7 tiene que ser de 100,0 µs. Todas las frecuencias del biquad son proporcionales a fs y, por tanto, al reloj de la placa; con un cristal, el error es despreciable. Después mira la amplitud de la entrada en el canal 1 (no en el dial del generador) y el antialias, que a 100 Hz no debería quitar nada. Si todo eso está bien, mira el informe del escalón por la UART: si no coincide con el calculado, el problema está en el firmware (un coeficiente mal copiado mueve el corte), y el banco del capítulo 15 en el PC te dirá cuál.
</details>

<details class="ej" markdown="1">
<summary>Pista: el pico del escalón sale bien, pero la subida tiene una muesca o un pico estrecho al principio</summary>

Es el Sallen-Key A: la cuadrada del generador tiene flancos rapidísimos, y el antialias, con su Q de 0,7, sobreoscila un 4 % durante menos de un milisegundo antes de que el biquad lo vea. El biquad lo suaviza casi del todo (su respuesta tarda milisegundos), pero si el escalón es grande o el antialias tiene más Q de la debida por las tolerancias, queda una huella. Míralo poniendo el canal 2 un momento en la salida del antialias.
</details>

## Etapa 4: el *aliasing* a la vista

Sube el generador a 4 V de pico a pico (de 0,5 a 4,5 V; compruébalo en el osciloscopio antes de conectarlo) y pon 9,95 kHz. Con el antialias, a la salida aparece una senoide de 50 Hz de unos 40 mV: 9,95 kHz muestreados a 10 kHz dan las mismas muestras que 50 Hz (capítulo 12), y el biquad deja pasar 50 Hz. Ahora sáltate el antialias: une el generador a ADC0 a través de la resistencia de 1 kΩ. La senoide de 50 Hz de la salida pasa a casi 4 V de pico a pico. Mueve despacio la frecuencia del generador entre 9,9 y 10,1 kHz y mira cómo la de la salida baja a cero y vuelve a subir.

<details class="ej" markdown="1">
<summary>Pista: sin antialias, a 10,000 kHz justos la salida es una tensión continua que cambia cada vez que tocas el generador</summary>

A exactamente fs, cada muestra cae en el mismo punto de la senoide: la secuencia de muestras es constante, y su valor depende de la fase entre el generador y el reloj del ATmega, que es cualquiera. Como los dos relojes nunca son idénticos, en la práctica verás una senoide lentísima (la diferencia entre las dos frecuencias, quizá décimas de hercio). Es la versión extrema del *aliasing*: una señal de 10 kHz se ha convertido en continua, y ningún filtro digital puede distinguirla de una continua de verdad. Solo el antialias, delante del ADC, puede.
</details>

## Avería

Un compañero ha montado el mismo proyecto y dice que el filtro «corta en 50 Hz». Sus medidas, con 1 V de pico a pico: 0,99 V a 20 Hz, 0,71 V a 50 Hz y 0,24 V a 100 Hz. Con 4 V de pico a pico y el antialias puesto, una senoide de 4,95 kHz a la entrada da a la salida una senoide de 50 Hz de unos 120 mV, cuando en tu montaje no da nada visible. OC1A, en su osciloscopio, es una cuadrada de 2,5 kHz.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

OC1A cambia en cada comparación del Timer1: 2,5 kHz significa una comparación cada 200 µs, así que la frecuencia de muestreo es de **5 kHz**, no de 10. Su firmware tiene `OCR1A = 3199` (lo habrá copiado de una versión a 5 kHz) en lugar de 1599. El biquad no sabe nada de la frecuencia de muestreo: sus coeficientes fijan el corte en 0,01·fs, que ahora son 50 Hz. Todas las medidas encajan con ese cambio:

```python
def biquad_fs(f, fs):
    z1 = cmath.exp(-2j * math.pi * f / fs)
    return (B[0] + B[1] * z1 + B[2] * z1 * z1) / (A[0] + A[1] * z1 + A[2] * z1 * z1)

def retenedor_fs(f, fs):
    x = math.pi * f / fs
    return math.sin(x) / x

def cadena_fs(f, fs):
    return abs(sk(f) * biquad_fs(f, fs) * retenedor_fs(f, fs) * rc_sk(f))

print([round(1000 * cadena_fs(f, 5000)) for f in (20, 50, 100)])  # => [988, 708, 242]
print(round(4000 * abs(sk(4950)) * cadena_fs(50, 5000) / abs(sk(50))))  # => 118
```

0,99, 0,71 y 0,24 V. Y 4,95 kHz muestreados a 5 kHz se disfrazan de 50 Hz: el antialias de 1 kHz, que estaba pensado para 10 kHz, a 4,95 kHz solo atenúa 28 dB, y pasan 118 mV. En tu montaje, a 10 kHz, 4,95 kHz se pliega a 5,05 kHz (fuera de la banda del biquad) y no se ve nada. La lección es doble: el corte de un filtro digital se mueve con el reloj de muestreo, y el antialias tiene que diseñarse para la fs que de verdad se usa. Con el periodo de PD7 (200 µs en lugar de 100) se habría visto al primer vistazo.
</details>

## Para ir más allá

- **Otros filtros sin tocar el hardware.** Con los mismos `biquad.h` y montaje, diseña con las fórmulas del capítulo 15 un paso alto de 100 Hz o un filtro de rechazo de 50 Hz a 10 kHz, y cámbialos con un pulsador (dos juegos de coeficientes en `const`, y un índice que se cambia en el bucle principal con las interrupciones desactivadas un instante).
- **Cuarto orden.** Dos biquads en cascada (capítulo 15). El presupuesto del capítulo 16 dice que caben: comprueba con PD7 que la interrupción no pasa del 70 % del periodo.
- **Más bits a la salida.** Sustituye el PWM por un DAC de 12 bits por SPI (un MCP4921 o similar, con el bus del capítulo 21 de *Electrónica digital*) y mide cuánto baja el ruido de cuantificación a 1 kHz.
- **Medir la distorsión.** Con el capítulo 4, la FFT del capítulo 6 o la función FFT del osciloscopio, mide los armónicos de la salida con una senoide de 50 Hz y compáralos con los de la entrada: ¿cuánto aporta el PWM de 8 bits?
- **Disparo por hardware.** Cambia el arranque de la conversión por el disparo automático con la comparación B del Timer1 (capítulo 16) y mira con persistencia si cambia el *jitter* del pulso de PD7 respecto a OC1A. (El pulso empezará en la interrupción del ADC, unos 54 µs después.)

## Solución

<details class="ej" markdown="1">
<summary>El firmware, el escalón calculado bit a bit y por qué sale cada valor</summary>

**El firmware.** Es la interrupción del capítulo 16 con la instrumentación: PD7 marca la duración, OC1A cambia en cada comparación, `retrasos` cuenta las veces que la comparación siguiente llegó antes de terminar, y un salto de más de 64 unidades de Q15 (dos códigos del ADC) en la entrada arranca el registro de OCR2A en seis instantes, que el bucle principal envía por la UART. El comprobador escribe aparte los dos ficheros comunes, el de la UART:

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

y el `biquad.h` del capítulo 15:

```avr
// archivo: biquad.h
// biquad.h: una sección de segundo orden en coma fija (forma directa I), igual en el PC y en el ATmega.
#ifndef BIQUAD_H
#define BIQUAD_H
#include <stdint.h>

// Coeficientes en Q2.14 (1,0 = 16384); muestras en Q15 (1,0 = 32768).
// y[n] = b0·x[n] + b1·x[n-1] + b2·x[n-2] - a1·y[n-1] - a2·y[n-2]
typedef struct {
    int16_t b0, b1, b2, a1, a2;     // coeficientes, en Q2.14
    int16_t x1, x2, y1, y2;         // las dos entradas y las dos salidas anteriores
    int32_t resto;                  // lo que se tiró al redondear la salida anterior
} biquad_t;

static inline int16_t saturar16(int32_t v) {
    return v > INT16_MAX ? INT16_MAX : (v < INT16_MIN ? INT16_MIN : (int16_t)v);
}

static inline int16_t biquad_paso(biquad_t *f, int16_t x) {
    int32_t acc = f->resto;                      // realimentación del error de redondeo
    acc += (int32_t)f->b0 * x + (int32_t)f->b1 * f->x1 + (int32_t)f->b2 * f->x2;
    acc -= (int32_t)f->a1 * f->y1 + (int32_t)f->a2 * f->y2;
    f->resto = acc & 0x3FFF;                     // los 14 bits que el desplazamiento tira
    int16_t y = saturar16(acc >> 14);            // desplazamiento aritmético (GCC, Clang, avr-gcc)
    f->x2 = f->x1;
    f->x1 = x;
    f->y2 = f->y1;
    f->y1 = y;
    return y;
}
#endif
```

En el simulador, la entrada pasa de 2,5 a 3 V a los 30,05 ms (a mitad de un periodo de muestreo, para que no haya duda de qué muestra ve el salto primero):

```avr
// adc: ADC0 = 2,5 V; ADC0 = 3 V @ 30,05 ms
// simular: 200 ms
#include "uart.h"
#include "biquad.h"
#include <avr/interrupt.h>

// Paso bajo Butterworth de 100 Hz a 10 kHz (capítulo 15), en Q2.14.
static biquad_t filtro = {16, 31, 15, -31313, 14991, 0, 0, 0, 0, 0};

// Lo que el firmware mide de sí mismo, para la UART.
static volatile uint16_t retrasos, fin_max, muestras;
static volatile int16_t k = -1;                  // muestras desde el último escalón (-1: ninguno)
static volatile uint8_t ocr[6];
static const int16_t instantes[6] = {5, 10, 20, 40, 70, 200};
static int16_t x_antes;

ISR(TIMER1_COMPA_vect) {                         // cada 100 µs
    PORTD |= _BV(PD7);                           // osciloscopio: empieza la interrupción
    int16_t x = (int16_t)(ADC - 512) << 5;       // la conversión anterior, en Q15 a media escala
    ADCSRA |= _BV(ADSC);                         // la siguiente
    int16_t y = biquad_paso(&filtro, x);
    int16_t pwm = (y >> 7) + 128;                // de Q15 a 0..255
    OCR2A = (uint8_t)(pwm < 0 ? 0 : (pwm > 255 ? 255 : pwm));

    // Instrumentación: un salto de más de 64 en la entrada arranca el registro del escalón.
    int16_t salto = x - x_antes;
    x_antes = x;
    if (muestras < 100) muestras++;              // los primeros 10 ms no cuentan
    else if (k < 0 && (salto > 64 || salto < -64)) k = 0;
    if (k >= 0 && k <= 200) {
        for (uint8_t i = 0; i < 6; i++) if (k == instantes[i]) ocr[i] = OCR2A;
        k++;
    }
    if (TIFR1 & _BV(OCF1A)) retrasos++;          // ¿ha llegado ya la comparación siguiente?
    uint16_t t = TCNT1;
    if (t > fin_max) fin_max = t;
    PORTD &= ~_BV(PD7);                          // osciloscopio: termina
}

int main(void) {
    uart_iniciar();
    DDRD |= _BV(PD7);                                 // pin 7 del Uno: la duración de la interrupción
    DDRB |= _BV(PB1) | _BV(PB3);                      // OC1A (referencia de 5 kHz) y OC2A (salida)
    TCCR2A = _BV(COM2A1) | _BV(WGM21) | _BV(WGM20);   // Timer2: fast PWM de 8 bits, no inversor
    TCCR2B = _BV(CS20);                               // sin preescalador: 62,5 kHz
    ADMUX = _BV(REFS0);                               // AVCC, canal 0
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADPS2) | _BV(ADPS1);   // 250 kHz; la primera, ya
    while (ADCSRA & _BV(ADSC)) {}
    TCCR1A = _BV(COM1A0);                             // OC1A cambia en cada comparación
    TCCR1B = _BV(WGM12) | _BV(CS10);                  // Timer1 en CTC, sin preescalador
    OCR1A = 1599;                                     // 16 MHz / 1600 = 10 kHz
    TIMSK1 = _BV(OCIE1A);
    sei();
    for (;;) {
        if (k > 200) {                           // un escalón registrado: informe y a esperar otro
            printf("escalon, OCR2A: %u %u %u %u %u %u\n", ocr[0], ocr[1], ocr[2], ocr[3], ocr[4], ocr[5]);  // => escalon, OCR2A: 129 131 138 150 154 153
            printf("fin de la interrupcion: ciclo %u; retrasos: %u\n", fin_max, retrasos);  // => fin de la interrupcion: ciclo 628; retrasos: 0
            k = -1;
        }
    }
}
```

**El escalón, bit a bit.** El ATmega y el PC hacen las mismas cuentas enteras (capítulo 15), así que Python puede reproducir el firmware exactamente, con los `>>` y `&` de los enteros de Python, que redondean hacia −∞ y se comportan como el complemento a dos igual que los del C de este libro:

```python
def saturar16(v):
    return max(-32768, min(32767, v))

class Biquad:
    """El biquad.h, línea a línea, con enteros de Python."""
    def __init__(self, b, a1, a2):
        self.b, self.a1, self.a2 = b, a1, a2
        self.x1 = self.x2 = self.y1 = self.y2 = self.resto = 0

    def paso(self, x):
        acc = self.resto + self.b[0] * x + self.b[1] * self.x1 + self.b[2] * self.x2
        acc -= self.a1 * self.y1 + self.a2 * self.y2
        self.resto = acc & 0x3FFF
        y = saturar16(acc >> 14)
        self.x2, self.x1, self.y2, self.y1 = self.x1, x, self.y1, y
        return y

def ocr(y):
    return max(0, min(255, (y >> 7) + 128))

def escalon(codigo_antes, codigo_despues, n=401):
    f = Biquad((16, 31, 15), -31313, 14991)
    for _ in range(3000):                            # que se asiente en el valor de antes
        f.paso((codigo_antes - 512) << 5)
    return [f.paso((codigo_despues - 512) << 5) for _ in range(n)]

simavr = escalon(511, 613)                           # el simulador escala con 1023
chip = escalon(512, 614)                             # el ADC real: 2,5 V y 3 V con 1024
print([ocr(simavr[k]) for k in (5, 10, 20, 40, 70, 200)])  # => [129, 131, 138, 150, 154, 153]
print([ocr(chip[k]) for k in (5, 10, 20, 40, 70, 200)])  # => [129, 132, 139, 150, 154, 153]
```

Los mismos seis valores que la UART del simulador. El simulador lee 2,5 V como 511 y 3 V como 613 porque escala con 1023 (capítulo 16 de *Electrónica digital*); el chip leerá 512 y 614, y su informe será la segunda línea. La cuadrada de 1 V a 4 V de la etapa 3, en voltios a la salida del PWM (el valor medio, lo que deja pasar la reconstrucción):

```python
voltios = [5 * ocr(y) / 256 for y in escalon(204, 819)]   # 1 V y 4 V con el ADC real
antes, final = 5 * ocr((204 - 512) << 5) / 256, voltios[-1]
pico = max(voltios)
salto = final - antes
t10 = next(k for k, v in enumerate(voltios) if v >= antes + 0.1 * salto)
t90 = next(k for k, v in enumerate(voltios) if v >= antes + 0.9 * salto)
print(round(antes, 3), round(final, 3), round(pico, 3), voltios.index(pico) / 10)  # => 0.996 3.984 4.121 6.5
print(round((pico - final) * 1000), (t90 - t10) / 10)  # => 137 3.4
```

![Gráfica del escalón de la salida del PWM, en valor medio, de −2 a 20 ms desde el escalón de la entrada de 1 V a 4 V. Antes del escalón, la salida está en 0,996 V. Sube en escalones de 100 µs, cruza 3 V hacia los 3 ms, pasa del valor final hacia los 5 ms, llega al pico de 4,121 V a los 6,5 ms, 137 mV por encima del final, y baja despacio hasta 3,984 V, donde se queda desde unos 12 ms.](figures/17-step.svg "El escalón calculado bit a bit: la sobreoscilación del 4 % del Butterworth, en escalones del PWM")

El 4,6 % de sobreoscilación (137 mV sobre 2,99 V) es el 4,3 % del Butterworth de segundo orden más el redondeo a escalones de 19,5 mV del PWM; el pico a los 6,5 ms está cerca de los 7,1 ms del sistema continuo equivalente (π/(ωn·√(1 − ζ²)) con ωn = 2π·100 y ζ = 0,707), adelantado por el mismo redondeo. Los filtros analógicos no cambian la forma: su respuesta es diez veces más rápida que la del biquad.

**La respuesta en frecuencia.** El biquad da los −3 dB en 100 Hz por diseño (bilineal con predistorsión, capítulo 15): con los coeficientes enteros, la ganancia en continua es 1 exacta y el corte se mueve un 0,15 %, a 100,15 Hz. A 200 Hz, un Butterworth de segundo orden da −12,3 dB; a 500 Hz, −28 dB, y a partir de ahí la bilineal hunde la respuesta hacia el cero de fs/2 más deprisa que el analógico. Sobre eso, los filtros analógicos y el retenedor quitan menos de 0,1 dB hasta 100 Hz y algo más de 1 dB a 500 Hz (el biquad solo daría 39 mV; la cadena, 35). La figura junta las tres curvas:

![Diagrama de Bode de la ganancia, de 10 Hz a 5 kHz y de 0 a −80 dB. La curva discontinua amarilla del Sallen-Key A es plana hasta unos 500 Hz, pasa por −3 dB en 1 kHz y baja 40 dB por década. La curva discontinua azul del biquad solo pasa por −3 dB en 100 Hz y baja 40 dB por década hasta unos 1,5 kHz, y luego cae más deprisa hacia el cero de 5 kHz. La curva continua de la cadena entera coincide con la del biquad hasta unos 500 Hz y a partir de ahí cae más deprisa, por la suma del antialias y la reconstrucción. Cinco puntos marcan los valores de la tabla: 20, 50, 100, 200 y 500 Hz.](figures/17-chain-bode.svg "La cadena: el biquad decide hasta 500 Hz; por encima, los filtros analógicos")

**El retraso.** A 100 Hz, la fase del Butterworth en su corte es −90° (2,5 ms); los dos Sallen-Key y el RC suman unos 0,56 ms más, y lo digital (la latencia de 125 µs y medio periodo del retenedor), 0,17 ms: 3,2 ms en total. Los ±0,1 ms del margen cubren la incertidumbre de la latencia: el ciclo de trabajo nuevo entra en el siguiente BOTTOM del Timer2, que cae en cualquier punto de sus 16 µs, y la muestra se retiene en el siguiente flanco del reloj del ADC, en cualquier punto de sus 4 µs (capítulo 16).

**El *aliasing*.** 9,95 kHz se pliegan a |9950 − 10 000| = 50 Hz. Lo que llega a la salida es la entrada atenuada por el antialias a 9,95 kHz (−39,7 dB), por el biquad a 50 Hz (−0,26 dB) y por la reconstrucción a 50 Hz (casi nada):

```python
for f in (9950, 10050):
    pliegue = abs(f - FS)
    resto = abs(biquad(pliegue) * retenedor(pliegue) * rc_sk(pliegue))
    print(f, pliegue, round(4000 * abs(sk(f)) * resto), round(4000 * resto))
extremos = [abs(sk(9950, R1 * a, R2 * a, C1 * b, C2 * b)) for a in (0.99, 1.01) for b in (0.95, 1.05)]
print(round(4000 * min(extremos) * 0.97), round(4000 * max(extremos) * 0.97))  # => 36 45
```

```text
9950 50 40 3880
10050 50 39 3880
```

40 mV con el antialias y 3,88 V sin él: un factor 97, los 39,7 dB del Sallen-Key a 9,95 kHz. Muy por encima del corte, la ganancia de un segundo orden es casi 1/(ω²·R1·R2·C1·C2): las tolerancias de las cuatro piezas multiplican, y con las resistencias al 1 % y los condensadores al 5 % los 40 mV pueden quedar entre 36 y 45. A 10,05 kHz, el pliegue también es de 50 Hz y la atenuación, algo mayor (39 mV).

**El presupuesto de tiempo.** La interrupción termina en el ciclo 628 en el peor caso: el cuerpo del capítulo 16 (462) más unos 170 ciclos de instrumentación. Con el epílogo, unos 710 ciclos de 1600: el 44 % del procesador, y ningún retraso. El pulso de PD7 empieza tras la respuesta y el prólogo (unos 2,5 µs, 39 ciclos en el capítulo 16) y dura unos 37 µs; si se quita la instrumentación, baja a los 26 µs del capítulo 16.

**Detalles que merece la pena mirar.**

- El informe del escalón no es una comprobación cualquiera: es la prueba de que el firmware de la placa es **bit a bit** el filtro que se ha calculado en el PC. Si algún día cambias de compilador u optimización, repite el escalón y compara.
- El mismo `biquad.h` ha pasado por tres comprobadores distintos (C en el PC, el ATmega simulado y Python): es la ventaja de escribir el procesado en un fichero sin dependencias del hardware.
- La resolución de la salida (8 bits) es el eslabón más débil de la cadena, no el ADC (10 bits) ni el filtro (16): lo que se ve en la mesa a 500 Hz y 1 kHz es casi todo cuantificación del PWM.
- El antialias está diseñado para 10 kHz con poco margen: a 9,95 kHz solo atenúa 40 dB, unos 7 bits. Si la entrada tuviera mucha energía cerca de 10 kHz (un convertidor conmutado, el PWM de un motor), haría falta un cuarto orden o muestrear más deprisa y diezmar, como discutió el capítulo 24 de *Analógica*.
</details>
