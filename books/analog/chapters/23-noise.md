# Ruido

Sube el volumen de unos auriculares sin nada sonando y oirás un soplido; conecta un micrófono a un amplificador con mucha ganancia y el soplido crece; pon el osciloscopio a 1 mV por división en la salida de cualquier etapa y verás una banda borrosa que no se va con ningún cable mejor. Es **ruido**: fluctuaciones aleatorias que generan los propios componentes, porque las cargas se agitan con el calor y cruzan las uniones de una en una. No es un defecto ni una interferencia: es física, y pone el suelo por debajo del cual ninguna señal se distingue.

Calcularás el ruido de una resistencia y de un operacional, aprenderás a sumar fuentes de ruido (no se suman como tensiones), verás por qué las resistencias altas hacen soplar a un amplificador y usarás el análisis `.noise` de ngspice. Al terminar sabrás estimar, antes de montar nada, si una etapa es lo bastante silenciosa para un micrófono o para el ADC del capítulo 24. Los modelos del libro, que se explican en los capítulos 2, 5, 6 y 17:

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

## Ruido térmico: el de toda resistencia

Los electrones de una resistencia se mueven al azar por la agitación térmica, y en cada instante hay un pequeño desequilibrio de carga entre sus extremos: una tensión aleatoria de media cero cuyo valor eficaz depende solo de la resistencia, la temperatura y el **ancho de banda** en el que miras (Johnson y Nyquist, 1928): `vn = √(4·k·T·R·B)`. No depende del material ni de la corriente (algunas resistencias, como las de carbón, añaden además un ruido de exceso con corriente). A 27 °C, la temperatura por defecto de ngspice:

```python
import math
k, q, T = 1.380649e-23, 1.602176634e-19, 300.15        # 27 °C, como ngspice

def termico(R, B=1.0):
    """Tensión eficaz de ruido térmico de una resistencia R en un ancho de banda B."""
    return math.sqrt(4 * k * T * R * B)

print(f"{termico(10e3, 20e3) * 1e6:.2f} uV")  # => 1.82 uV
print([round(termico(R) * 1e9, 2) for R in (1e3, 10e3, 100e3, 1e6)])  # => [4.07, 12.87, 40.71, 128.75]
```

10 kΩ en la banda de audio (20 kHz) dan 1,82 µV eficaces. Parece nada, pero un amplificador de ganancia 1000 lo convierte en 1,8 mV, y un micrófono electret da pocos milivoltios. La segunda línea es la **densidad espectral**, la tensión en 1 Hz de ancho de banda, en nV/√Hz: 4 para 1 kΩ, 13 para 10 kΩ, 41 para 100 kΩ y 129 para 1 MΩ. Va con la raíz de R. Las hojas de datos de los operacionales dan su ruido en estas mismas unidades.

El térmico es **ruido blanco**: la misma densidad en todas las frecuencias, así que su valor eficaz crece con la raíz del ancho de banda. La primera regla contra el ruido no tiene nada de exótico: **no dejes más ancho de banda del que necesitas**. Un paso bajo (capítulo 22) a la frecuencia más alta de tu señal quita todo el ruido de encima.

## Ruido de disparo y ruido 1/f

El **ruido de disparo** aparece cuando una corriente cruza una barrera, como una unión PN: los portadores llegan de uno en uno y el número que cruza en cada intervalo fluctúa. Su densidad de corriente es `in = √(2·q·I)`:

```python
def disparo(I):
    return math.sqrt(2 * q * I)

print(f"{disparo(1e-3) * 1e12:.1f} pA, {disparo(1e-12) * 1e15:.2f} fA")  # => 17.9 pA, 0.57 fA
```

1 mA lleva 17,9 pA/√Hz. La segunda cifra sirve de comprobación: la corriente de polarización del MCP6002 es de 1 pA, y su hoja de datos (Microchip DS20001733L, tabla *AC Electrical Specifications*) da 0,6 fA/√Hz de corriente de ruido típica. La corriente de ruido de la entrada de un operacional es, en buena parte, el ruido de disparo de su polarización: casi nada en entradas CMOS como las del MCP6002; en entradas bipolares como las del LM358 (20 nA), unas 80 fA/√Hz por la misma fórmula (la tabla 5.7 de su hoja de datos, TI SLOS068AB, no la especifica).

El **ruido 1/f** (de parpadeo) tiene una densidad de potencia que crece al bajar la frecuencia; por encima de una **frecuencia de esquina** manda el blanco, por debajo el 1/f, que se ve como una deriva lenta a saltos. El MCP6002 lo resume en un dato: 6,1 µV pico a pico entre 0,1 y 10 Hz (misma tabla). Lo que daría solo su ruido blanco de 28 nV/√Hz en esa banda, contando unas 6,6 veces el valor eficaz como pico a pico (un convenio habitual para ruido gaussiano):

```python
blanco = 28e-9 * math.sqrt(10 - 0.1)
print(f"{blanco * 1e9:.0f} nV eficaces, unos {6.6 * blanco * 1e6:.1f} uV pico a pico")  # => 88 nV eficaces, unos 0.6 uV pico a pico
```

Diez veces menos: por debajo de 10 Hz domina el 1/f. Importa en una báscula o un termómetro, de señal casi continua (capítulos 26 a 28); en audio, poco.

## Sumar fuentes de ruido

Dos fuentes de ruido independientes unas veces se refuerzan y otras se restan; en promedio se suman las **potencias**, así que los valores eficaces (o las densidades) se suman **en cuadratura**, `√(a² + b²)`:

```python
def cuadratura(*densidades):
    return math.sqrt(sum(d * d for d in densidades))

print(round(cuadratura(28, 4.07, 4.05), 1), round(cuadratura(28, 40.72, 4.05), 1))  # => 28.6 49.6
```

Consecuencia: **manda la fuente mayor**. Un operacional de 28 nV/√Hz con 1 kΩ (4 nV/√Hz) da 28,6: la resistencia no se nota. Con 100 kΩ (41 nV/√Hz), 49,6: manda la resistencia. Reducir una fuente que no es la mayor apenas cambia nada; el trabajo es encontrar la que domina.

## El ruido de una etapa con operacional

El modelo de ruido de un operacional en su hoja de datos son una tensión `en` en serie con la entrada y una corriente `in` en cada entrada. En un no inversor de ganancia `G = 1 + RF/RG` con una fuente de resistencia `Rs`, todo se **refiere a la entrada** y se multiplica por G (la **ganancia de ruido**):

![Esquema del no inversor cuyo ruido se calcula. La fuente entra por Rs a la entrada + del operacional. La entrada − es el nodo n: RF va de la salida out a n y RG de n a mid, la masa virtual.](figures/23-noninverting-noise.svg "No inversor con resistencia de fuente Rs: RF y RG fijan la ganancia de ruido")

```text
densidad a la entrada:   √(en² + (in·Rs)² + 4kT·Rs + (in·Rp)² + 4kT·Rp)
con Rp = RF ∥ RG
```

RF y RG cuentan como su paralelo, la resistencia que ve la entrada inversora. Para el ancho de banda: el lazo cerrado corta en `GBW/G` como un primer orden, y el **ancho de banda equivalente de ruido** de un primer orden es `π/2` veces su corte (la cola de −20 dB por década deja pasar ruido). Con el MCP6002 (`en` = 28 nV/√Hz típico a 1 kHz, `in` = 0,6 fA/√Hz):

```python
def ruido_no_inversor(en, in_, Rs, RF, RG, gbw):
    """Densidad a la entrada y ruido eficaz a la salida de un no inversor."""
    G = 1 + RF / RG
    Rp = RF * RG / (RF + RG)
    entrada = cuadratura(en, in_ * Rs, termico(Rs), in_ * Rp, termico(Rp))
    benr = math.pi / 2 * gbw / G                     # ancho de banda equivalente de ruido
    return entrada, entrada * G * math.sqrt(benr)

for Rs in (1e3, 100e3, 1e6):
    d, total = ruido_no_inversor(28e-9, 0.6e-15, Rs, 100e3, 1e3, 1e6)
    print(f"Rs = {Rs:>9.0f}: {d * 1e9:5.1f} nV/√Hz a la entrada, {total * 1e3:.2f} mV eficaces a la salida")
```

```text
Rs =      1000:  28.6 nV/√Hz a la entrada, 0.36 mV eficaces a la salida
Rs =    100000:  49.6 nV/√Hz a la entrada, 0.62 mV eficaces a la salida
Rs =   1000000: 131.8 nV/√Hz a la entrada, 1.66 mV eficaces a la salida
```

Con ganancia 101 y 1 kΩ de fuente, el ruido es el del operacional; con 1 MΩ, casi cinco veces más, todo de la resistencia. La corriente de ruido del MCP6002 no pinta nada ni con 1 MΩ (0,6 nV/√Hz); la de un operacional bipolar de decenas de nanoamperios empieza a notarse con fuentes de megaohmios. El LM358 da 40 nV/√Hz típico a 1 kHz (tabla 5.7).

## El análisis `.noise` de ngspice

`.noise` suma en cuadratura, frecuencia a frecuencia, la contribución de cada fuente de ruido a la salida, y la integra: las resistencias aportan su térmico; diodos y transistores, su disparo. Pero **el macromodelo del libro no modela el ruido del operacional**: sus fuentes B no hacen ruido. Hay que añadirlo.

El truco: una resistencia en serie con la entrada no inversora, de valor `en²/(4kT)`, tiene exactamente el ruido térmico `en`, y como por esa entrada no circula corriente (picoamperios en el MCP6002), no cambia nada más. Para 28 nV/√Hz, 47,3 kΩ. El no inversor de ganancia 101 con dos resistencias de fuente, en dos copias para analizar cada una:

```spice
Ruido de un no inversor de ganancia 101 con MCP6002: fuente de 1 k y de 100 k
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
* Copia 1: fuente de 1 k. Rn1 (47,3 k) imita los 28 nV/raiz(Hz) del MCP6002.
Vs1 s1 mid dc 0 ac 1
Rs1 s1 a1 1k
Rn1 a1 p1 47.3k
X1 p1 n1 vcc 0 out1 MCP6002
RF1 out1 n1 100k
RG1 n1 mid 1k
* Copia 2: fuente de 100 k
Vs2 s2 mid dc 0 ac 1
Rs2 s2 a2 100k
Rn2 a2 p2 47.3k
X2 p2 n2 vcc 0 out2 MCP6002
RF2 out2 n2 100k
RG2 n2 mid 1k
.control
noise v(out1) Vs1 dec 20 10 1meg
noise v(out2) Vs2 dec 20 10 1meg
let f40 = noise1.frequency[40]
* densidad a 1 kHz en nV/raiz(Hz) y total en mV eficaces
let d1k_1 = noise1.onoise_spectrum[40]*1e9
let d1k_2 = noise3.onoise_spectrum[40]*1e9
let total_1 = noise2.onoise_total*1e3
let total_2 = noise4.onoise_total*1e3
print f40  $ => 1000 Hz
print d1k_1  $ => 2879 ±1 %
print d1k_2  $ => 5017 ±1 %
print total_1  $ => 0,3592 ±1 %
print total_2  $ => 0,6230 ±1 %
.endc
.end
```

A 1 kHz, 2879 nV/√Hz a la salida con 1 kΩ: los 28,5 de la entrada por 101. Los totales, 0,359 y 0,623 mV, coinciden con el cálculo. Sin la resistencia de 47,3 kΩ, ngspice da 72 µV: el ruido de las resistencias externas, porque las internas del macromodelo no llegan a notarse. El truco tiene límites: el ruido de un operacional real no es blanco (abajo sube el 1/f) y una resistencia no modela la corriente de ruido. Eso se calcula aparte, o con un modelo del fabricante que lo incluya.

## Diseñar una etapa silenciosa

- **Resistencias bajas en la entrada**: la de fuente y el paralelo de la realimentación, con menos ruido que el `en` del operacional (con 28 nV/√Hz, por debajo de unos 47 kΩ). Más bajas cargan más y gastan más: compromiso.
- **`en` bajo para fuentes de baja impedancia** (micrófonos dinámicos, galgas); **`in` bajo (entradas CMOS o JFET) para alta impedancia** (fotodiodos, piezoeléctricos).
- **La ganancia, en la primera etapa**: el ruido de las siguientes, referido a la entrada, se divide por ella.
- **Ancho de banda justo**, con un filtro tras la etapa.

La **relación señal/ruido** (SNR) es `20·log10(señal eficaz/ruido eficaz)`. La **figura de ruido**, `NF = 10·log10(1 + en²/(4kT·Rs))`, compara el ruido total con el que trae la resistencia de fuente: con el MCP6002, 16,8 dB con 1 kΩ y 1,7 dB con 100 kΩ. Trampa: con 100 kΩ la figura es mejor pero el ruido total es mayor; mide cuánto empeora el amplificador lo que ya trae la fuente, no cuánto ruido hay.

Y no confundas ruido con **interferencia**: el zumbido de 50 Hz, el pitido de un convertidor o el procesador colándose por la alimentación son señales concretas que llegan por acoplamiento, y se arreglan en el trazado de la placa (el libro previsto *Diseño de placas*). El ruido de este capítulo no lo quita ningún trazado: se gestiona con valores, ancho de banda y componentes.

## En la mesa

Monta el no inversor de ganancia 101 con el MCP6002 a 5 V: RF = 100 kΩ, RG = 1 kΩ a la masa virtual (dos resistencias de 10 kΩ y un electrolítico de 10 µF a masa), y la entrada no inversora a la masa virtual por una `Rs` de 1 kΩ y luego de 100 kΩ. Sin señal, lo que veas es ruido, más el offset (hasta 4,5 mV × 101 ≈ 0,45 V de continua: acopla el osciloscopio en alterna).

Lo esperado, del cálculo y de la simulación: unos 0,36 mV eficaces con 1 kΩ y 0,62 mV con 100 kΩ; en el osciloscopio, una banda de unas seis veces el valor eficaz de pico a pico, 2,4 y 4,1 mV. Sonda en x1 (la x10 no divide el ruido propio del osciloscopio), límite de ancho de banda de 20 MHz y 1 o 2 mV por división; si tu osciloscopio mide valor eficaz en alterna, úsalo. Espera algo más de lo calculado: el 1/f añade deriva, el `en` del cálculo es típico (no hay máximo en la hoja de datos) y el osciloscopio tiene un ruido propio comparable. Lo que debes ver con claridad es la diferencia entre 1 kΩ y 100 kΩ. Si tocas la de 100 kΩ, verás además el 50 Hz que capta tu cuerpo: eso no es ruido.

## Avería

Un preamplificador de micrófono electret (con su resistencia de carga de 2,2 kΩ) con el MCP6002 a 5 V y ganancia 101 sopla mucho y la voz suena débil. La entrada lleva un condensador de 1 µF, una resistencia de 1 MΩ en serie (copiada de un esquema que la ponía como protección) y otra de 1 MΩ de la entrada no inversora a la masa virtual. Con el micrófono tapado mides unos 7 u 8 mV pico a pico a la salida, en lugar de los 2 o 3 mV esperados; hablando, la mitad de amplitud que en un montaje de prueba.

<details class="ej" markdown="1">
<summary>¿Qué pasa?</summary>

Las dos resistencias de 1 MΩ hacen dos daños: forman un divisor que deja pasar la mitad de la señal, y la entrada ve unos 500 kΩ, cuyo ruido térmico (91 nV/√Hz) triplica el del operacional. Sin la de serie y con 100 kΩ de polarización, la entrada ve el micrófono, unos 2,2 kΩ. Para 5 mV eficaces de señal:

```python
def paralelo(a, b):
    return a * b / (a + b)

for rserie, rpol in ((0.0, 100e3), (1e6, 1e6)):
    rp = paralelo(rpol, rserie + 2.2e3)          # lo que ve la entrada
    senal = rpol / (rpol + rserie + 2.2e3)       # fracción de la señal que llega
    d = cuadratura(28e-9, termico(rp), termico(paralelo(100e3, 1e3)))
    ruido = d * 101 * math.sqrt(math.pi / 2 * 1e6 / 101)
    print(round(rp), round(senal, 2), round(ruido * 1e3, 2), round(20 * math.log10(5e-3 * senal * 101 / ruido), 1))
```

```text
2153 0.98 0.36 62.6
500549 0.5 1.2 46.4
```

1,2 mV eficaces de ruido frente a 0,36 y 16 dB menos de relación señal/ruido. Quita la resistencia en serie (para proteger la entrada bastan unos cientos de ohmios, capítulo 3) y baja la de polarización a 100 kΩ: con 1 µF corta en 1,6 Hz, muy por debajo de la voz.
</details>

## Resumen

- Toda resistencia tiene **ruido térmico** `√(4kTRB)`: 4 nV/√Hz con 1 kΩ, 129 con 1 MΩ. Una corriente que cruza una unión, **ruido de disparo** `√(2qI)`. Por debajo de la esquina, **ruido 1/f**.
- El ruido se describe con **densidades** (nV/√Hz), crece con la raíz del ancho de banda y las fuentes independientes se suman **en cuadratura**: manda la mayor.
- Un operacional tiene `en` e `in`; el ruido de la etapa se refiere a la entrada y se multiplica por la ganancia de ruido. MCP6002: 28 nV/√Hz y 0,6 fA/√Hz; LM358: 40 nV/√Hz.
- `.noise` suma las contribuciones de cada componente; al macromodelo del libro se le añade el `en` con una resistencia de `en²/(4kT)` en serie con la entrada.
- Resistencias bajas en la entrada, ganancia en la primera etapa y ancho de banda justo. La interferencia no es ruido: se arregla en la placa.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Dos amplificadores de audio iguales, uno con 20 kHz de ancho de banda y otro con 80 kHz. ¿Cuánto más ruido tiene el segundo, y lo oirías?</summary>

Con ruido blanco, el valor eficaz va con la raíz del ancho de banda: `√(80/20) = 2` veces, 6 dB más. Pero ese ruido extra está entre 20 y 80 kHz y el oído no lo oye. Sí lo vería un ADC sin filtro delante (y por *aliasing*, capítulo 24, se doblaría a la banda útil), y sí ocuparía margen en las etapas siguientes. Por eso los equipos de audio limitan el ancho de banda poco por encima de 20 kHz.
</details>

<details class="ej" markdown="1">
<summary>2. Repite el no inversor de ganancia 101 con un LM358 (40 nV/√Hz, GBW 0,7 MHz) y Rs = 10 kΩ, y compáralo con el MCP6002. ¿Qué supones sobre su corriente de ruido?</summary>

```python
d, total = ruido_no_inversor(40e-9, disparo(20e-9), 10e3, 100e3, 1e3, 0.7e6)
print(round(d * 1e9, 1), round(total * 1e3, 2))  # => 42.2 0.44
d, total = ruido_no_inversor(28e-9, 0.6e-15, 10e3, 100e3, 1e3, 1e6)
print(round(d * 1e9, 1), round(total * 1e3, 2))  # => 31.1 0.39
```

42,2 nV/√Hz a la entrada frente a 31,1, pero a la salida la diferencia es menor (0,44 frente a 0,39 mV) porque el GBW más bajo del LM358 recorta el ancho de banda. Para la corriente de ruido, que su hoja de datos no da, se ha supuesto el ruido de disparo de su polarización típica de 20 nA (80 fA/√Hz): con 10 kΩ, 0,8 nV/√Hz, despreciable; con 1 MΩ serían 80 nV/√Hz y mandarían.
</details>

<details class="ej" markdown="1">
<summary>3. Una placa de sensor barata amplifica una galga con ganancia 1000 (30 nV/√Hz a la entrada, sin filtro: el ancho de banda lo pone un operacional de 1 MHz) y la lee con el ADC de 10 bits del ATmega a 5 V. ¿Cuántos LSB de ruido ve el ADC?</summary>

El ancho de banda equivalente es `π/2 · 1 MHz/1000 ≈ 1,57 kHz`, así que el ruido a la salida es `30 nV × 1000 × √1570 ≈ 1,2 mV` eficaces, unos 8 mV pico a pico. Un LSB son 4,9 mV: las lecturas bailan un par de escalones, y eso sin contar el 1/f, que en una galga (señal casi continua) es el que manda. Remedios: un paso bajo de pocos hercios tras el amplificador (el peso cambia despacio), que reduce el blanco con la raíz del cociente de anchos de banda; promediar en el firmware (capítulo 24); y, si la deriva lenta importa, un operacional de autocero (capítulo 27).
</details>
