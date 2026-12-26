# La transformada Z

Un filtro digital es, en el fondo, una línea de C: `y = y + (x - y) / 16`. Se ejecuta una vez por muestra y en cada vuelta mezcla la entrada nueva con lo que ya tenía. Es fácil escribirla y fácil probarla con un escalón, pero las preguntas de verdad son otras. ¿Qué frecuencia de corte tiene? ¿Qué le hace a una senoide de 1 kHz? ¿Qué pasa si cambias el 16 por un 2? ¿Puede volverse inestable? Para un circuito RC, esas preguntas las respondía la transformada de Laplace (capítulos 7 y 8): la función de transferencia, sus polos y su respuesta en frecuencia. Para una ecuación que avanza a saltos, la herramienta equivalente es la **transformada Z**.

Verás que no es un invento nuevo: es Laplace con el tiempo contado en muestras. Una sola sustitución, z = e^{sTs}, conecta los dos mundos, y con ella el círculo unidad pasa a ocupar el papel del eje imaginario: dentro, estable; en el borde, la respuesta en frecuencia. El ejemplo que acompaña todo el capítulo es la **media exponencial** de arriba, el filtro de una línea, que acabarás programando en el ATmega en enteros y sin divisiones. Los filtros FIR e IIR de los capítulos 14 y 15 son generalizaciones suyas, y el PID digital del capítulo 24, otra.

## De la ecuación en diferencias al sistema

Un circuito se describe con una ecuación diferencial: la tensión del condensador cambia a un ritmo que depende de la corriente. Un filtro digital se describe con una **ecuación en diferencias**: la salida de esta muestra depende de la entrada de esta muestra y de entradas y salidas anteriores. La media exponencial:

y[n] = y[n−1] + α·(x[n] − y[n−1]) = α·x[n] + (1 − α)·y[n−1]

Con α = 1/16: en cada muestra, la salida recorre un dieciseisavo de la distancia que la separa de la entrada. Es un sistema lineal e invariante en el tiempo (capítulo 3): doble entrada, doble salida; la misma entrada mañana, la misma salida mañana. Su respuesta a un escalón unidad, empezando en reposo:

```python
import cmath
import math

alfa = 1 / 16
y, salida = 0.0, []
for n in range(5):
    y = y + alfa * (1 - y)
    salida.append(round(y, 4))
print(salida)  # => [0.0625, 0.1211, 0.176, 0.2275, 0.2758]
```

Cada paso añade un 6,25 % de lo que falta: la distancia al valor final se multiplica por 15/16 en cada muestra, y tras n muestras queda (15/16)ⁿ. Es la curva exponencial de la carga de un condensador (capítulo 14 de *Circuitos*), muestreada.

## La respuesta al impulso y la convolución

El capítulo 3 enseñó que un sistema lineal e invariante queda descrito por completo por su **respuesta al impulso**: lo que sale cuando entra un único 1 seguido de ceros. En discreto, el impulso es la secuencia δ[n] = 1, 0, 0, 0… y no tiene nada de idealizado: es una lista de números. Para la media exponencial, el 1 entra multiplicado por α y luego se va multiplicando por (1 − α) en cada vuelta:

h[n] = α·(1 − α)ⁿ,  n ≥ 0

```python
print([round(alfa * (1 - alfa) ** n, 5) for n in range(5)])  # => [0.0625, 0.05859, 0.05493, 0.0515, 0.04828]
```

La respuesta a cualquier otra entrada es la **convolución** de la entrada con h (capítulo 3), que en discreto es una suma: y[n] = Σ h[k]·x[n − k]. Una respuesta al impulso infinita, como esta (nunca llega a cero, solo se hace pequeña), es la marca de un filtro **IIR** (*infinite impulse response*): la salida se realimenta. Si la respuesta al impulso acaba tras un número finito de muestras, el filtro es **FIR** y se calcula directamente con la suma (capítulo 14).

Convolucionar a mano funciona, pero no responde a las preguntas de la introducción. Para eso hace falta pasar a un dominio donde convolucionar sea multiplicar.

## La transformada Z: una serie de potencias

La transformada Z de una secuencia x[n] es la serie:

X(z) = Σ x[n]·z⁻ⁿ  (n de 0 a infinito)

z es un número complejo cualquiera, y la serie es una forma ordenada de «empaquetar» la secuencia: el coeficiente de z⁻ⁿ es la muestra n. La secuencia 3, 1, 4 se escribe 3 + 1·z⁻¹ + 4·z⁻². No hay misterio: z⁻¹ marca «una muestra más tarde».

Para secuencias infinitas, la serie se suma cuando converge. La más importante es la geométrica, aⁿ:

Σ aⁿ·z⁻ⁿ = Σ (a·z⁻¹)ⁿ = 1 / (1 − a·z⁻¹),  si |z| > |a|

Es la suma de una progresión geométrica de razón a/z, que converge cuando esa razón tiene módulo menor que 1. Esa condición, |z| > |a|, es la **región de convergencia**: la transformada solo vale fuera de un círculo de radio |a|. Comprobado sumando dos mil términos en un z cualquiera fuera del círculo:

```python
a, z = 0.9375, 1.2 + 0.3j
serie = sum(a**n * z**-n for n in range(2000))
print(abs(serie - 1 / (1 - a / z)) < 1e-12)  # => True
```

Con eso y dos propiedades se hace casi todo:

| Secuencia | Transformada | Comentario |
|---|---|---|
| δ[n] (impulso) | 1 | un 1 en n = 0 |
| escalón u[n] | 1 / (1 − z⁻¹) | la geométrica con a = 1 |
| aⁿ·u[n] | 1 / (1 − a·z⁻¹) | |
| x[n − 1] | z⁻¹·X(z) | **retrasar una muestra es multiplicar por z⁻¹** |
| convolución h ∗ x | H(z)·X(z) | convolucionar es multiplicar |

La cuarta fila es la clave: retrasar una secuencia una muestra desplaza todos sus coeficientes una potencia de z⁻¹. Por eso en los diagramas de bloques de filtros digitales aparece una caja «z⁻¹»: es una memoria de una muestra, una variable que guarda el valor anterior. La quinta fila es la que buscábamos: igual que en Laplace (capítulo 7), la convolución se convierte en un producto.

## La función de transferencia H(z)

Transforma los dos lados de la ecuación de la media exponencial, usando la propiedad del retraso:

Y(z) = α·X(z) + (1 − α)·z⁻¹·Y(z)

y despeja el cociente:

H(z) = Y(z)/X(z) = α / (1 − (1 − α)·z⁻¹)

Es la transformada de la respuesta al impulso α·(1 − α)ⁿ: la tercera fila de la tabla, multiplicada por α. La **función de transferencia** de un sistema discreto es la transformada Z de su respuesta al impulso, y se lee directamente de la ecuación en diferencias: los coeficientes que multiplican a las entradas van al numerador y los que multiplican a las salidas anteriores, cambiados de signo, al denominador. En general, con la convención que usa toda esta parte del libro:

H(z) = (b0 + b1·z⁻¹ + b2·z⁻² + …) / (1 + a1·z⁻¹ + a2·z⁻² + …)

y[n] = b0·x[n] + b1·x[n−1] + … − a1·y[n−1] − a2·y[n−2] − …

Para la media exponencial, b0 = α y a1 = −(1 − α). El diagrama de bloques dibuja la ecuación tal cual: una resta, una multiplicación por α, una suma y una memoria de una muestra.

![Diagrama de bloques de la media exponencial. La entrada x[n] llega a un sumador que le resta y[n−1]; la diferencia pasa por un bloque que multiplica por α = 1/16 y llega a un segundo sumador, que le suma y[n−1] y da la salida y[n]. La salida vuelve por un bloque z⁻¹, una memoria de una muestra, que entrega y[n−1] a los dos sumadores.](figures/13-ema-blocks.svg "La media exponencial: una resta, un producto por α, una suma y una memoria de una muestra")

Igual que en el capítulo 8, los valores de z que anulan el denominador son los **polos** y los que anulan el numerador, los **ceros**. Para verlos conviene multiplicar arriba y abajo por z hasta quitar las potencias negativas: H(z) = α·z / (z − (1 − α)). Un cero en z = 0 y un polo en z = 1 − α = 15/16 = 0,9375.

## Polos dentro del círculo

¿Qué significa un polo en 0,9375? Lo mismo que en Laplace: un polo en p aporta a la respuesta al impulso un término pⁿ. Lo has visto ya: h[n] = α·0,9375ⁿ. De ahí sale la regla de estabilidad del mundo discreto, que se deduce sin más que mirar pⁿ:

- **|p| < 1**: pⁿ decae a cero. Estable. Cuanto más cerca de 1, más lento.
- **|p| > 1**: pⁿ crece sin límite. Inestable.
- **|p| = 1**: ni crece ni decae. En el límite: un integrador puro (polo en 1) o un oscilador.

La frontera de la estabilidad es la **circunferencia unidad**, el papel que en Laplace hacía el eje imaginario. Y el signo también cuenta: un polo real negativo, por ejemplo −0,7, da (−0,7)ⁿ, una respuesta que cambia de signo en cada muestra. No tiene equivalente en un circuito RC: es una oscilación a fs/2, la frecuencia más alta que admite el muestreo (capítulo 12).

Los polos complejos van en parejas conjugadas, r·e^{±jθ}, y dan una respuesta rⁿ·cos(θ·n + φ): una oscilación de θ radianes por muestra, θ·fs/(2π) en hercios, que decae con rⁿ. Una pareja así sale de un denominador de segundo grado:

(1 − r·e^{jθ}·z⁻¹)·(1 − r·e^{−jθ}·z⁻¹) = 1 − 2r·cos θ·z⁻¹ + r²·z⁻²

Con r = 0,9 y θ correspondiente a 1 kHz con fs = 10 kHz:

```python
fs = 10_000
r, theta = 0.9, 2 * math.pi * 1000 / fs
a1, a2 = -2 * r * math.cos(theta), r * r
print(round(a1, 4), round(a2, 4))  # => -1.4562 0.81

h, y1, y2 = [], 0.0, 0.0
for n in range(30):
    y = (1.0 if n == 0 else 0.0) - a1 * y1 - a2 * y2       # respuesta al impulso
    h.append(y)
    y1, y2 = y, y1
cerrada = [r**n * math.sin(theta * (n + 1)) / math.sin(theta) for n in range(30)]
print(max(abs(p - q) for p, q in zip(h, cerrada)) < 1e-12)  # => True
```

La respuesta al impulso calculada con la ecuación en diferencias coincide con la fórmula cerrada rⁿ·sin(θ(n+1))/sin θ: una senoide de 10 muestras de periodo (1 kHz) que se apaga multiplicándose por 0,9 en cada muestra.

![A la izquierda, el plano z con la circunferencia unidad y cinco polos marcados con aspas y letras: A en 0,5, B en 0,9, C en −0,7, la pareja D en 0,9 con ángulos de ±36 grados, y E en 1,05, fuera del círculo. A la derecha, la respuesta al impulso de cada uno durante 20 muestras: A cae a cero en pocas muestras; B decae despacio; C alterna de signo en cada muestra mientras decae; D oscila con unas diez muestras de periodo y se apaga; E crece sin límite.](figures/13-pole-map.svg "Dónde está el polo decide la respuesta: dentro del círculo, decae; fuera, crece; en el lado negativo, alterna")

## De s a z: z = e^{sTs}

¿Por qué el círculo unidad hace el papel del eje imaginario? Porque los dos están unidos por una sola fórmula. Un circuito con un polo en s = −1/τ tiene una respuesta al impulso proporcional a e^{−t/τ}. Muestreada cada Ts, esa exponencial es e^{−n·Ts/τ} = (e^{−Ts/τ})ⁿ: una geométrica de razón e^{−Ts/τ}. El polo en s se ha convertido en un polo en:

z = e^{s·Ts}

Esta relación es la que se usó en el capítulo 21 de *Electrónica de potencia* para evaluar el PID discreto con las mismas herramientas que el analógico. Ahora puedes leer lo que hace:

- El **semiplano izquierdo** de s (Re s < 0, estable) va al **interior** del círculo: |e^{sTs}| = e^{Re(s)·Ts} < 1.
- El **eje imaginario** s = jω va a la **circunferencia**: |e^{jωTs}| = 1, con ángulo ω·Ts, que es la frecuencia digital Ω del capítulo 12.
- El **semiplano derecho**, inestable, va fuera.
- s = 0 (continua) va a z = 1; ω = π·fs (es decir, fs/2) va a z = −1.

Y una consecuencia que ya conoces: ω y ω + 2π·fs dan el mismo z, porque e^{j2π} = 1. Toda una franja de altura 2π·fs del plano s se enrolla sobre el plano z entero, y las franjas de encima y de debajo caen sobre la misma. Es el *aliasing* del capítulo 12, dicho con polos: dos sistemas continuos distintos pueden tener la misma versión muestreada.

Al revés, dado el polo de la media exponencial, la constante de tiempo del RC equivalente sale de despejar:

```python
Ts = 1 / fs
tau = -Ts / math.log(1 - alfa)
print(round(tau * 1e3, 3), round(1 / (2 * math.pi * tau), 1))  # => 1.549 102.7
```

La media exponencial con α = 1/16 a 10 kHz se comporta como un RC de 1,55 ms: un paso bajo con el corte en 102,7 Hz. Si cambias fs y no α, el polo sigue en 15/16 y la constante de tiempo, medida en muestras, también; en segundos, cambia: el mismo código a 1 kHz es un filtro diez veces más lento. Es la avería clásica de copiar un filtro de un proyecto a otro.

## La respuesta en frecuencia: dar la vuelta al círculo

En Laplace, la respuesta en frecuencia era H(s) evaluada en el eje imaginario, s = jω (capítulo 10). En discreto, el eje imaginario se ha convertido en la circunferencia unidad, así que la respuesta en frecuencia es H(z) evaluada en z = e^{jΩ}, con Ω = 2π·f/fs. El razonamiento directo da lo mismo: si entra la senoide compleja x[n] = e^{jΩn}, sale y[n] = Σ h[k]·e^{jΩ(n−k)} = e^{jΩn}·Σ h[k]·e^{−jΩk} = x[n]·H(e^{jΩ}). La senoide sale con la misma frecuencia, multiplicada por un número complejo: su módulo es la ganancia y su argumento, el desfase.

Para la media exponencial, comparada con el RC de la misma constante de tiempo:

```python
def ema(f):
    zinv = cmath.exp(-2j * math.pi * f / fs)
    return alfa / (1 - (1 - alfa) * zinv)

fc = 1 / (2 * math.pi * tau)

def rc(f):
    return 1 / complex(1, f / fc)

def db(h):
    return 20 * math.log10(abs(h))

print([(f, round(db(ema(f)), 2), round(db(rc(f)), 2)) for f in (10, 100, 1000, 5000)])  # => [(10, -0.04, -0.04), (100, -2.89, -2.9), (1000, -19.67, -19.81), (5000, -29.83, -33.75)]
print(round(db(alfa / (2 - alfa)), 2), abs(ema(0)))  # => -29.83 1.0
```

Hasta 1 kHz, los dos son casi el mismo filtro: −3 dB hacia 103 Hz y 20 dB por década después. Cerca de fs/2 se separan: el RC sigue cayendo y la media exponencial se aplana en −29,8 dB. En fs/2, z = −1 y H(−1) = α/(2 − α), un valor fijo. Lo explica la geometría del plano z: el módulo de H(e^{jΩ}) es el producto de las distancias del punto e^{jΩ} a los ceros dividido por el de las distancias a los polos. Al dar la vuelta al círculo desde z = 1 hasta z = −1, el punto se aleja del polo en 0,9375 hasta una distancia máxima de 1,9375, y ahí se queda: no hay más camino. Además, la respuesta es **periódica**: dar una vuelta completa al círculo es sumar fs a la frecuencia, y la ganancia a 10,1 kHz es la de 100 Hz. El filtro digital no puede hacer nada con lo que ya se plegó al muestrear: por eso el antialias del capítulo 12 tiene que ser analógico.

![Gráfica de módulo en decibelios frente a frecuencia, en escala logarítmica de 10 Hz a 5 kHz. La curva del RC de 1,55 ms, a trazos, cae −3 dB en 103 Hz y sigue bajando 20 dB por década hasta −33,8 dB en 5 kHz. La curva de la media exponencial, en azul, coincide con ella hasta cerca de 1 kHz y después se aplana hasta −29,8 dB en 5 kHz, donde una línea vertical marca fs/2.](figures/13-ema-response.svg "La media exponencial y el RC de la misma constante de tiempo: iguales en la banda baja, distintos cerca de fs/2")

La ganancia en continua se lee en z = 1: H(1) = α/(1 − (1 − α)) = 1. Es la comprobación más rápida de cualquier filtro paso bajo: suma los coeficientes del numerador, suma los del denominador y divide (el capítulo 15 la usará para ajustar los coeficientes en coma fija).

## Discretizar un sistema continuo

Muchas veces el filtro o el controlador se diseña en continuo (un RC, un PI, la red de compensación de los capítulos 19 y 20 de *Potencia*) y hay que pasarlo a una ecuación en diferencias. Hay varias recetas, y no dan lo mismo. Para el RC, H(s) = 1/(1 + s·τ):

- **Polo exacto** (o retenedor de orden cero): z = e^{−Ts/τ}. Es el muestreo exacto del sistema cuando la entrada se mantiene constante entre muestras (capítulo 12), que es justo lo que pasa a la salida de un DAC o de un PWM. Da y[n] = e^{−Ts/τ}·y[n−1] + (1 − e^{−Ts/τ})·x[n−1]; la media exponencial es la misma ecuación usando x[n] en lugar de x[n−1], una muestra antes.
- **Euler hacia delante**: aproximar la derivada por (y[n+1] − y[n])/Ts, que equivale a sustituir s por (z − 1)/Ts. Para el RC, z = 1 − Ts/τ.
- **Euler hacia atrás**: (y[n] − y[n−1])/Ts, s → (1 − z⁻¹)/Ts. Para el RC, z = 1/(1 + Ts/τ).
- **Tustin** (bilineal): s → (2/Ts)·(1 − z⁻¹)/(1 + z⁻¹). Para el RC, z = (1 − Ts/2τ)/(1 + Ts/2τ). Lleva todo el semiplano izquierdo al interior del círculo y el eje imaginario entero a la circunferencia, a cambio de deformar las frecuencias; el capítulo 15 la desarrolla, porque es la receta estándar para diseñar filtros IIR.

Con el RC de 1,55 ms a 10 kHz (Ts mucho menor que τ), las cuatro recetas dan casi el mismo polo. Con Ts = 4 ms, mayor que 2τ:

```python
def polos(Ts, tau):
    exacto = math.exp(-Ts / tau)
    adelante = 1 - Ts / tau
    atras = 1 / (1 + Ts / tau)
    tustin = (1 - Ts / (2 * tau)) / (1 + Ts / (2 * tau))
    return [round(p, 4) for p in (exacto, adelante, atras, tustin)]

print(polos(1e-4, tau))  # => [0.9375, 0.9355, 0.9394, 0.9375]
print(polos(4e-3, tau))  # => [0.0757, -1.5815, 0.2792, -0.1269]
```

Con el periodo largo, Euler hacia delante pone el polo en −1,58, **fuera del círculo**: un RC, que no puede oscilar ni crecer, se ha convertido en un filtro inestable que alterna de signo y crece. Ocurre siempre que Ts > 2τ: la recta z = 1 − Ts·(1/τ) se sale por −1. Tustin, en cambio, da un polo negativo pero dentro (una respuesta que alterna mientras se apaga) y Euler hacia atrás, uno positivo y lento. Ninguno se parece al exacto, 0,076: con un periodo de muestreo mayor que la constante de tiempo, ninguna aproximación es buena, y la única salida razonable es muestrear más deprisa.

![Respuesta a un escalón unidad del RC de 1,55 ms discretizado con Ts = 4 ms, durante 6 muestras. La versión exacta, en azul, vale 0 en la muestra 0, salta a 0,92 en la primera y se queda en 1. La de Tustin, a trazos, empieza en 0,56, se pasa un poco de 1 y se queda en 1 enseguida. La de Euler hacia delante, en amarillo, alterna con amplitud creciente: 2,6, −1,5, 5,0, −5,3 y 10,9.](figures/13-euler-unstable.svg "Con Ts mayor que 2τ, Euler hacia delante convierte un RC en un sistema inestable")

La regla práctica: **muestrea al menos diez veces más deprisa que la dinámica más rápida que quieras reproducir**, y con eso cualquier receta sirve para una primera versión. El capítulo 24 volverá a esto con el PID digital, donde la derivada y la integral se discretizan cada una a su manera.

## La media exponencial en enteros

En el ATmega, `y = y + (x - y) / 16` con enteros tiene una trampa. Cuando la diferencia x − y es menor que 16, la división da 0 y la salida deja de moverse: se queda hasta 15 códigos por debajo (o por encima) de la entrada. Con el desplazamiento `>> 4`, que redondea hacia menos infinito, el error solo aparece al subir. Es una **zona muerta**, el caso más simple de los efectos de la coma fija que el capítulo 15 estudia a fondo. El remedio es guardar el estado con bits de fracción: llevar s = 16·y en lugar de y, de modo que el resto que la división tiraba se acumula en los cuatro bits bajos de s:

s ← s + x − s/16,  y = s/16

```c
#include <stdio.h>
#include <stdint.h>

static int16_t ema_ingenua(int16_t y, int16_t x) {
    return y + ((x - y) >> 4);
}

static int16_t ema_division(int16_t y, int16_t x) {
    return y + (x - y) / 16;
}

static int16_t ema_estado(int16_t *s, int16_t x) {   // *s = 16·y: cuatro bits de fracción
    *s += x - (*s >> 4);
    return *s >> 4;
}

int main(void) {
    int16_t a = 0, b = 0, s = 0, c = 0;
    for (int n = 0; n < 300; n++) {                  // escalón de 0 a 1000
        a = ema_ingenua(a, 1000);
        b = ema_division(b, 1000);
        c = ema_estado(&s, 1000);
    }
    printf("sube: %d %d %d\n", a, b, c);  // => sube: 985 985 1000
    for (int n = 0; n < 300; n++) {                  // y de vuelta a 0
        a = ema_ingenua(a, 0);
        b = ema_division(b, 0);
        c = ema_estado(&s, 0);
    }
    printf("baja: %d %d %d\n", a, b, c);  // => baja: 0 15 0
}
```

Trescientas muestras son 19 constantes de tiempo: de sobra para llegar. La versión ingenua se queda en 985 al subir; la de la división, en 985 al subir y en 15 al bajar; la que guarda el estado escalado llega a 1000 y a 0. El precio son cuatro bits de margen: con el ADC de 10 bits, s llega como mucho a 16·1023 + 15 = 16 383, que cabe holgado en un `int16_t`. (El desplazamiento a la derecha de un número negativo depende de la implementación en C17; GCC, Clang y avr-gcc lo hacen aritmético, que es lo que se supone aquí.)

En el ATmega, con el muestreo a 10 kHz de esta parte del libro (Timer1 en CTC con OCR1A = 1599, y la conversión arrancada a mano en la interrupción, como se explicó en el capítulo 12), y un escalón de 1 V a 3 V en ADC0 a los 5 ms. El fichero común de la UART, el del capítulo 16 de *Electrónica digital*:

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
// adc: ADC0 = 1 V; ADC0 = 3 V @ 5 ms
#include "uart.h"
#include <avr/interrupt.h>

#define N 200
static volatile uint16_t salida[N];   // y[n], una por muestra
static volatile uint16_t entrada[N];  // x[n]
static volatile uint8_t n;
static int16_t estado;                // 16·y: cuatro bits de fracción
static volatile uint16_t ciclos;

ISR(TIMER1_COMPA_vect) {
    uint16_t t0 = TCNT1;
    int16_t x = ADC;                  // la conversión que arrancó la interrupción anterior
    ADCSRA |= _BV(ADSC);              // la siguiente
    estado += x - (estado >> 4);      // y += (x - y)/16, con el estado escalado
    if (n < N) {
        entrada[n] = x;
        salida[n++] = estado >> 4;
    }
    ciclos = TCNT1 - t0;
}

int main(void) {
    uart_iniciar();
    ADMUX = _BV(REFS0);
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1);        // 250 kHz
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    estado = ADC << 4;                                   // arranca ya en la entrada
    ADCSRA |= _BV(ADSC);
    OCR1A = 1599;                                        // fs = 10 kHz
    TCCR1B = _BV(WGM12) | _BV(CS10);
    TIMSK1 = _BV(OCIE1A);
    sei();
    while (n < N) {}
    cli();
    uint8_t k0 = 0;
    while (entrada[k0] < 400) {
        k0++;                                            // la primera muestra que ve los 3 V
    }
    printf("x: %u -> %u, en la muestra %u\n", entrada[0], entrada[k0], k0);  // => x: 204 -> 613, en la muestra 45
    printf("y: %u %u %u %u %u\n", salida[k0 - 1], salida[k0], salida[k0 + 15], salida[k0 + 31], salida[k0 + 140]);  // => y: 204 229 467 561 613
    printf("ISR: %u ciclos\n", ciclos);  // => ISR: 92 ciclos
}
```

El escalón llega en la muestra 45 (la primera muestra se toma a los 0,18 ms, como en el capítulo 12) y pasa de 204 a 613 códigos (1 V y 3 V con la escala de 1023 de simavr). La salida, en la muestra del escalón y 15, 31 y 140 muestras después, es la exponencial de la teoría, truncada:

```python
print([round(613 - 409 * (15 / 16) ** (k + 1), 1) for k in (0, 15, 31, 140)], round(1 - (15 / 16) ** 16, 3))  # => [229.6, 467.4, 561.1, 613.0] 0.644
```

A las 16 muestras (1,6 ms, una constante de tiempo) la salida ha recorrido el 64 % del escalón, y a las 141 ha llegado al valor exacto, sin zona muerta. El cuerpo de la interrupción, desde la lectura de TCNT1 hasta el final, cuesta 92 ciclos de los 1600 disponibles; la mayor parte es guardar las muestras para imprimirlas. El capítulo 16 mide con cuidado lo que cuesta un filtro de verdad.

## En la mesa

Con el mismo montaje del capítulo 12 (generador en ADC0 con 2,5 V de *offset* y 1 kΩ en serie, PWM del Timer2 en OC2A y el filtro RC doble de 1,6 kHz), graba un firmware que muestree a 10 kHz, pase cada muestra por la media exponencial con el estado escalado y escriba `estado >> 6` (la salida reducida a 8 bits) en OCR2A. Es el programa de arriba sin el registro de muestras, con `OCR2A = estado >> 6;` en la interrupción y el bucle principal vacío.

Lo que esperas medir, de los cálculos de este capítulo:

- **Escalón**: una cuadrada de 20 Hz entre 1,5 y 3,5 V. La salida sube y baja como la carga de un condensador, con una constante de tiempo de **1,55 ms**: a 1,55 ms del flanco ha recorrido el 63 % (en la pantalla, unos 1,26 V de los 2 V del escalón). La escalera del ZOH a 10 kHz no se ve: el RC doble la alisa.
- **Senoide de 100 Hz** (1 V pico a pico): la salida, 0,72 V pico a pico (−2,9 dB) y retrasada unos 42° (1,2 ms).
- **Senoide de 1 kHz**: unos 0,10 V pico a pico (−19,7 dB, a lo que el RC doble de 1,6 kHz quita algo más de 1 dB).
- **Cerca de 10 kHz**: el *aliasing* del capítulo 12. A 9,9 kHz, la salida es una senoide de 100 Hz con la amplitud de la fila de 100 Hz: el filtro digital no puede distinguirla.

```python
print(round(abs(ema(100)), 3), round(math.degrees(-cmath.phase(ema(100))), 1), round(abs(ema(1000)), 3))  # => 0.717 42.5 0.104
```

## Avería

Para que el filtro sea más suave, cambias el 16 por un 64 (α = 1/64, un corte de unos 25 Hz) y escribes `estado += x - (estado >> 6)` y `OCR2A = estado >> 8`, con el estado escalado por 64. Con la entrada en 1,5 V todo va bien. Al subir el *offset* del generador por encima de unos 2,5 V, la salida, en lugar de seguirlo, se convierte en un diente de sierra que recorre toda la escala, y al bajar de 2,5 V vuelve a la normalidad.

<details class="ej" markdown="1">
<summary>¿Qué está pasando y cómo lo arreglas?</summary>

El estado escalado por 64 necesita seis bits más que la muestra: con 10 bits de ADC, hasta 64·1023 = 65 472, que no cabe en un `int16_t` (máximo 32 767). En cuanto la entrada pasa de la mitad de la escala (código 512, 2,5 V), el estado se desborda y da la vuelta a negativo (en GCC y avr-gcc, la conversión a `int16_t` se queda con los 16 bits bajos), el término `- (estado >> 6)` se vuelve positivo y grande, el estado sube deprisa hasta desbordarse otra vez… El resultado es un diente de sierra que recorre todos los valores posibles. En el PC:

```c
#include <stdio.h>
#include <stdint.h>

int main(void) {
    int16_t s16 = 0;
    int32_t s32 = 0;
    int minimo = 32767, maximo = -32768;
    for (int n = 0; n < 3000; n++) {                 // entrada fija de 600 códigos
        s16 += 600 - (s16 >> 6);
        s32 += 600 - (s32 >> 6);
        int y = s16 >> 6;
        if (n >= 2000 && y < minimo) minimo = y;
        if (n >= 2000 && y > maximo) maximo = y;
    }
    printf("int16: de %d a %d; int32: %ld\n", minimo, maximo, (long)(s32 >> 6));  // => int16: de -512 a 511; int32: 600
}
```

Con `int16_t`, la salida recorre de −512 a 511 una y otra vez; con `int32_t`, se queda en 600. El arreglo es dar al estado los bits que necesita: `int32_t` (o `uint16_t`, que llega justo a 65 535, sin margen; mejor no). Cuesta unos ciclos más en el ATmega, que hace la aritmética de 32 bits en cuatro bytes, y a 10 kHz sobra tiempo. La lección general, que el capítulo 15 formaliza: **cada bit de fracción que añades para quitar la zona muerta es un bit menos de margen**, y hay que contar los bits de cada variable con el peor caso de la entrada.
</details>

## Resumen

- Un filtro digital es una **ecuación en diferencias**: la salida depende de la entrada actual y de entradas y salidas anteriores. Su **respuesta al impulso** lo describe por completo; si es infinita, el filtro es IIR, y si acaba, FIR.
- La **transformada Z**, X(z) = Σ x[n]·z⁻ⁿ, empaqueta una secuencia en una serie. **Retrasar una muestra es multiplicar por z⁻¹** y convolucionar es multiplicar.
- La **función de transferencia** H(z) se lee directamente de la ecuación: entradas al numerador, salidas anteriores (con el signo cambiado) al denominador. La media exponencial: H(z) = α/(1 − (1 − α)·z⁻¹), con un polo en 1 − α.
- Un polo en p aporta pⁿ a la respuesta: **estable si está dentro de la circunferencia unidad**. Un polo negativo alterna de signo; una pareja compleja r·e^{±jθ} oscila a θ·fs/(2π) y decae con rⁿ.
- **z = e^{sTs}** lleva el semiplano izquierdo al interior del círculo y el eje imaginario a la circunferencia; las frecuencias separadas por fs caen en el mismo punto (el *aliasing*, otra vez).
- La **respuesta en frecuencia** es H(e^{jΩ}), H evaluada en la circunferencia: es periódica en fs. La media exponencial con α = 1/16 a 10 kHz equivale a un RC de 1,55 ms (corte en 102,7 Hz) hasta cerca de fs/2, donde se aplana en −29,8 dB.
- Para discretizar, el polo exacto, Euler y Tustin coinciden si Ts ≪ τ. Con **Ts > 2τ, Euler hacia delante es inestable**. Muestrea al menos diez veces más deprisa que la dinámica que quieras reproducir.
- En enteros, la media exponencial tiene **zona muerta**; guardar el estado escalado (16·y) la elimina a cambio de bits de margen que hay que contar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin calcular nada, ordena por rapidez y describe la respuesta al impulso de estos filtros: polo en 0,99; polo en 0,5; polo en −0,9; pareja de polos en 0,95·e^{±j·π/2}. ¿Cuál tiene más «memoria»?</summary>

El más rápido es el de 0,5: cada muestra se queda en la mitad, y en diez muestras ha bajado a una milésima. El de −0,9 decae a la misma velocidad que uno de 0,9 (el módulo es lo que cuenta: unas 22 muestras para caer a la décima parte) pero alterna de signo en cada muestra: es una oscilación a fs/2. La pareja en 0,95·e^{±jπ/2} oscila a θ = π/2 radianes por muestra, un cuarto de fs (periodo de cuatro muestras), y decae con 0,95ⁿ (unas 45 muestras para la décima parte). El de 0,99 es el más lento: 229 muestras para caer a la décima parte. La «memoria» es la distancia a la circunferencia: cuanto más cerca de |z| = 1, más muestras recuerda.

```python
print([round(math.log(0.1) / math.log(abs(p))) for p in (0.5, 0.9, 0.95, 0.99)])  # => [3, 22, 45, 229]
```
</details>

<details class="ej" markdown="1">
<summary>2. Un filtro hace y[n] = (x[n] + x[n−1])/2 + 0,5·y[n−1]. Escribe H(z), sus polos y ceros, su ganancia en continua y en fs/2, y comprueba la respuesta al impulso con Python.</summary>

Entradas al numerador y salidas anteriores, con el signo cambiado, al denominador: H(z) = (0,5 + 0,5·z⁻¹)/(1 − 0,5·z⁻¹). Multiplicando por z: 0,5·(z + 1)/(z − 0,5). Un cero en z = −1 y un polo en 0,5: estable. En continua, z = 1: H(1) = 1/0,5 = 2. En fs/2, z = −1: el cero anula la salida. Es un paso bajo con ganancia 2 y un cero exacto en fs/2. Su respuesta al impulso: 0,5 en n = 0 y después, por la tabla (la geométrica de razón 0,5 aplicada a 0,5 + 0,5·z⁻¹), 0,5·0,5ⁿ + 0,5·0,5ⁿ⁻¹ = 1,5·0,5ⁿ para n ≥ 1:

```python
h, x1, y1 = [], 0.0, 0.0
for n in range(6):
    x = 1.0 if n == 0 else 0.0
    y = (x + x1) / 2 + 0.5 * y1
    h.append(y)
    x1, y1 = x, y
print(h, [1.5 * 0.5**n for n in range(1, 6)] == h[1:])  # => [0.5, 0.75, 0.375, 0.1875, 0.09375, 0.046875] True
print(abs(0.5 * (1 + 1) / (1 - 0.5)), abs(0.5 * (1 - 1) / (1 + 0.5)))  # => 2.0 0.0
```
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone discretizar el modelo térmico de la planta de referencia (un polo de 300 s y otro de 15 s, capítulo 19) con Euler hacia delante, ejecutándolo una vez por segundo «porque la temperatura cambia despacio». Y para ahorrar CPU, propone muestrear cada 40 s. ¿Qué responderías?</summary>

Con Ts = 1 s, los dos polos discretos de Euler son 1 − 1/300 y 1 − 1/15: dentro del círculo y muy cerca de los exactos, e^{−1/300} y e^{−1/15}. Bien. Con Ts = 40 s, el polo de 15 s se va a 1 − 40/15 = −1,67: **fuera del círculo**. El modelo, que debería ser una curva suave, alternaría y crecería sin límite, porque Ts > 2·15 s. Por despacio que cambie la temperatura, el polo rápido (el del sensor) manda en la elección de Ts. Con el polo exacto no habría inestabilidad (e^{−40/15} = 0,07), pero un muestreo de 40 s no ve la dinámica del sensor ni sirve para controlarla: la regla de diez veces más rápido pide Ts ≤ 1,5 s.

```python
print([round(1 - T / tau, 3) for T in (1, 40) for tau in (300, 15)], round(math.exp(-40 / 15), 3))  # => [0.997, 0.933, 0.867, -1.667] 0.069
```
</details>
