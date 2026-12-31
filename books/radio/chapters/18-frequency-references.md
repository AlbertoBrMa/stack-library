# Referencias de frecuencia: cristales, TCXO y jitter

Todo el capítulo anterior dependía de una referencia: el PLL solo es tan bueno como el oscilador que compara fases. Si la referencia se va, la frecuencia de salida se va con ella, multiplicada por $N$. En radiofrecuencia, la precisión de la frecuencia se da casi siempre en **ppm** (partes por millón): un error de 20 ppm es $20 \cdot 10^{-6}$ de la frecuencia, y a 433,92 MHz son casi 9 kHz.

Este capítulo trata de dónde sale esa precisión. Un **cristal de cuarzo** es un resonador mecánico con un factor de calidad altísimo, y por eso es la referencia habitual. Su frecuencia cambia con la temperatura, con la carga del circuito y con el tiempo; el **TCXO** lo compensa con un circuito de temperatura, y el **OCXO**, con un horno. Por último, el ruido de fase de la referencia se traduce en **jitter**, el error de tiempo de cada flanco, que es lo que limita la calidad de cualquier muestreo. Usa para ello las ideas de oscilaciones y resonancia de *Circuitos* (capítulos 16 y 22–23) y el ruido de fase de *Probabilidad y procesos aleatorios* (capítulo 18, en su versión de densidad espectral).

## Cuántos hercios son las ppm

El error de frecuencia de una referencia en ppm se convierte en hercios multiplicando por la frecuencia:

```python
def error_hz(f_hz, ppm):
    return f_hz * ppm * 1e-6

print(round(error_hz(433.92e6, 20) / 1e3, 2), "kHz")  # => 8.68 kHz
print(round(error_hz(868.3e6, 2.5) / 1e3, 2), "kHz")  # => 2.17 kHz
```

Esas dos cifras explican el diseño. Un cristal de 20 ppm en la banda de 433 MHz se desvía casi 9 kHz, y eso es mucho para un canal de 12,5 kHz, o incluso de 25 kHz. Un TCXO de 2,5 ppm a 868 MHz se queda en 2,2 kHz, que cabe en los canales LoRa de 125 kHz con mucho margen. El receptor puede tolerar el error del transmisor, pero solo hasta cierto punto: el error se suma al de la referencia del receptor, y un canal estrecho con dos referencias de 20 ppm no funciona.

## El cristal por dentro

Un cristal de cuarzo se corta de modo que, al aplicarle tensión, se deforma, y al deformarse genera tensión (el efecto piezoeléctrico). Su comportamiento eléctrico se parece a un circuito RLC de pérdidas muy bajas en serie con una capacidad en paralelo: una rama con la inductancia motriz $L_m$, la capacidad motriz $C_m$ y la resistencia $R_m$, y una capacidad $C_0$ en paralelo con todo, de la montura y los electrodos. La resonancia en serie de la rama motriz da la frecuencia del cristal, y el factor de calidad $Q = 2\pi f L_m / R_m$ es de decenas de miles o más. Ese $Q$ es el secreto: un circuito LC normal, con condensadores de cerámica y bobinas, tiene un $Q$ de decenas, y su frecuencia se mueve cientos de veces más por la temperatura y por las tolerancias.

Un cristal de los que se montan en una placa como la del ATmega328P (16 MHz) es un **cristal de paralelo**: el circuito oscilador lo ve como una impedancia que se comporta como una inductancia justo por encima de la resonancia en serie, y se diseña para una **carga** $C_L$ concreta, que la hoja de datos da en pF. Esa carga viene de los dos condensadores del circuito y de los parásitos de la placa:

$$C_L = \frac{C_1 C_2}{C_1 + C_2} + C_{par}$$

Con dos condensadores de 15 pF y un parásito de 4,5 pF, la carga es la que pide un cristal de 12 pF:

```python
C1 = C2 = 15.0  # pF
C_PAR = 4.5     # pF, estimado (pistas, pines y el propio chip)
print(round(C1 * C2 / (C1 + C2) + C_PAR, 1), "pF")  # => 12.0 pF
```

El diseño de la placa del libro usa esos valores (*Diseño de placas*, capítulo 15). Si la carga no coincide con la de la hoja del cristal, la frecuencia se desvía: el cristal está calibrado para una carga, y con otra oscila a otra frecuencia. Ese es el **tiro** o *pulling* del cristal, y se corrige eligiendo bien la carga, no con el software.

## Temperatura, tolerancia y envejecimiento

Un cristal se da con tres tipos de error. La **tolerancia** inicial es la desviación de fábrica, de unos ±10 a ±50 ppm en cristales comunes, y se calibra si hace falta. La **dependencia con la temperatura** es la más importante: en un corte AT, la curva de frecuencia frente a la temperatura es una parábola que tiene su vértice cerca de 25 °C. La figura 18-crystal-temp muestra la forma (es ilustrativa, no la hoja de un cristal concreto): a 25 °C el error es nulo, y a 70 °C o a −20 °C se aleja de forma cuadrática. Por último, el **envejecimiento** es el cambio lento de la frecuencia con los años, por la masa de contaminación en la superficie y la tensión mecánica de la montura.

![Gráfica del error de frecuencia de un cristal AT, en ppm, frente a la temperatura entre −20 y 70 grados. La curva es una parábola que pasa por 0 ppm a 25 grados, su máximo, y baja hacia los extremos hasta unos −70 ppm a −20 y a 70 grados. Dos líneas discontinuas marcan más y menos 2,5 ppm: la banda de un TCXO, que la curva solo cruza cerca de 25 grados. Un rótulo junto a la curva dice «cristal AT sin compensar»; otro, junto a la banda, «TCXO: ±2,5 ppm»](figures/18-crystal-temp.svg "Un cristal AT se aleja de su frecuencia nominal con la temperatura; un TCXO la mantiene en una banda de ±2,5 ppm")

El **TCXO** (*temperature-compensated crystal oscillator*) mide la temperatura con un termistor o un sensor y aplica una corrección a la carga del cristal o a la tensión del oscilador, de modo que la curva de la figura queda aplanada. Un TCXO típico mantiene el error dentro de unas pocas ppm en todo el rango de temperatura de uso, y es la elección cuando el enlace necesita precisión y el consumo no es lo primero. El **OCXO** (*oven-controlled*) mantiene el cristal en un horno a temperatura constante, con un consumo mucho mayor y un error de décimas de ppm, y es el de los laboratorios o de las estaciones base. El cristal sin compensar sirve cuando el enlace tolera decenas de ppm, como una referencia de un receptor de FSK con canal ancho.

Los módulos baratos de 433 MHz no suelen llevar cristal como referencia de frecuencia de la señal de RF; el oscilador es de su propio diseño (muchos usan un resonador SAW u otro dispositivo). Eso es algo que solo sabe la hoja del módulo, y en el proyecto del capítulo 16 no tomas ninguna referencia de RF: la temporización de los bits la da el reloj del ATmega, que tiene su propio cristal de 16 MHz.

## Jitter: el ruido de fase en el tiempo

El **ruido de fase** es la versión espectral del problema: el oscilador no produce una senoidal perfecta, sino una con una pequeña fluctuación de fase $\varphi(t)$. Si la fluctuación de fase tiene un valor eficaz $\sigma_\varphi$ en radianes, equivale a un error de tiempo en los flancos, el **jitter**, que se calcula así:

$$\sigma_t = \frac{\sigma_\varphi}{2\pi f}$$

Un error de fase de 1° eficaz a 433,92 MHz son unos 6 ps de jitter. Parece poco, pero a esa frecuencia un periodo dura 2,3 ns, y el error de tiempo es casi un 0,3 % del periodo:

```python
import math

sigma_phi = math.radians(1.0)  # rad eficaces
f = 433.92e6                   # Hz
print(round(sigma_phi / (2 * math.pi * f) * 1e12, 1), "ps")  # => 6.4 ps
```

El jitter importa por dos motivos. En un transmisor, el ruido de fase del oscilador se suma al de la señal modulada y empuja los símbolos de su constelación (capítulo 13) hacia sus vecinos: un ruido de fase grande hace que una QPSK o una QAM se confundan aunque la relación señal-ruido sea buena. En un receptor que muestrea, el jitter del reloj de muestreo añade un error a cada muestra, que se suma al ruido del capítulo 15 y limita la relación señal-ruido máxima que se puede medir. Con 6,4 ps de jitter a 433 MHz, la relación señal-ruido que impone el reloj es de unos 35 dB, es decir, unos 5,5 bits efectivos, aunque el convertidor sea de 8 bits. Es un límite de los receptores de muestreo directo, como el RTL-SDR del capítulo 19. La fórmula que relaciona el ruido del ADC con sus bits efectivos está en *Electrónica analógica* (capítulo 24).

## Qué elegir

- Para un enlace de juguete con modulación ASK o FSK de canal ancho, una referencia de 20 ppm basta, y la tolerancia la absorbe el filtro del receptor.
- Para un enlace con canal estrecho o con modulación de muchos estados, un TCXO de 2,5 ppm es el mínimo razonable, y el jitter debe estar en el presupuesto.
- Para medir frecuencias o hacer un generador de referencia, un OCXO o una referencia GPS se justifican; no hacen falta para la mayoría de los enlaces de baja potencia.
- En cualquier caso, mide la frecuencia de la salida con el analizador antes de dar el enlace por bueno, y no fíes solo de la hoja.

## Resumen

- El error de frecuencia en ppm se convierte en hercios multiplicando: 20 ppm a 433,92 MHz son 8,7 kHz.
- Un cristal tiene un factor de calidad de decenas de miles; su frecuencia depende de la carga $C_L$ y de la temperatura.
- La carga $C_L = C_1 C_2 / (C_1 + C_2) + C_{par}$: con 15 pF, 15 pF y 4,5 pF de parásito, da 12 pF.
- La curva con la temperatura es una parábola en un corte AT; el TCXO la aplana con una corrección, y el OCXO la sustituye por un horno.
- El ruido de fase se convierte en jitter con $\sigma_t = \sigma_\varphi / (2\pi f)$: 1° a 433,92 MHz son 6,4 ps.
- El jitter empuja los símbolos de la constelación y limita la relación señal-ruido de un ADC de muestreo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un cristal de 10 ppm se usa a 868 MHz y otro de 20 ppm, a 433 MHz. ¿Cuál de los dos desvía más hercios?</summary>

El de 10 ppm a 868 MHz: $868 \cdot 10^6 \cdot 10 \cdot 10^{-6} = 8{,}68$ kHz, frente a $433 \cdot 10^6 \cdot 20 \cdot 10^{-6} = 8{,}66$ kHz del otro. Son casi iguales. La lección es que el error en hercios depende de la frecuencia y de las ppm a la vez, y una referencia más precisa en ppm no siempre da menos error en hercios si la frecuencia es más alta.

</details>

<details class="ej" markdown="1">
<summary>2. Un cristal de 12 pF se monta con dos condensadores de 22 pF y un parásito de 3 pF. ¿Qué carga ve realmente y qué le pasa a la frecuencia?</summary>

$C_L = 22 \cdot 22 / (22 + 22) + 3 = 11 + 3 = 14$ pF. El cristal ve 14 pF en vez de 12 pF. Como está calibrado para 12 pF, oscila a una frecuencia algo más baja: el tiro de carga. Con los condensadores de 15 pF del ejemplo del capítulo, la carga es la correcta. La corrección se hace cambiando los condensadores, no el código.

</details>

<details class="ej" markdown="1">
<summary>3. Un oscilador tiene un jitter de 10 ps a 868 MHz. ¿Qué error de fase eficaz corresponde?</summary>

Despeja de $\sigma_t = \sigma_\varphi / (2\pi f)$: $\sigma_\varphi = 2\pi \cdot 868 \cdot 10^6 \cdot 10 \cdot 10^{-12} = 0{,}0545$ rad, unos $3{,}1°$. Compruébalo con el bloque del capítulo: el jitter de 6,4 ps que sale a 433,92 MHz para 1° escala con la frecuencia. Un mismo jitter en el tiempo es más error de fase cuanto más alta es la frecuencia.

</details>
