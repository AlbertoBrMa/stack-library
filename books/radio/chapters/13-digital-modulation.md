# Modulaciones digitales

En el capítulo 12 vimos cómo se mete una señal analógica en una portadora cambiando su amplitud o su frecuencia. Con datos el cambio es otro: la portadora no varía de forma continua, sino que adopta, cada cierto tiempo, uno de un conjunto finito de estados. Cada uno de esos intervalos es un **símbolo**, y el conjunto de estados posibles define la modulación.

Este capítulo recorre las tres familias básicas: **ASK** (cambiar la amplitud), **FSK** (cambiar la frecuencia) y **PSK** (cambiar la fase). Después presentamos la **constelación**, el dibujo que resume todos los estados de una modulación, y la idea que más pesa en el diseño: con más estados por símbolo se envían más bits por segundo en el mismo ancho de banda, pero cada estado queda más cerca de sus vecinos y el receptor necesita más relación señal-ruido para no equivocarse.

## Por qué no enviar los bits tal cual

Un 1 y un 0 en banda base, es decir, una tensión que sube y baja, tiene su energía en frecuencias bajas y ocupa mucho espectro. Además, una antena no radia bien una frecuencia baja: su longitud tiene que estar cerca de un cuarto de onda. Para 1 kHz, eso son casi 75 km:

```python
C = 299_792_458  # m/s
print(round(C / 4 / 1e3 / 1e3, 1), "km")  # => 74.9 km
```

Para 433,92 MHz, en cambio, el cuarto de onda mide 17 cm. Por eso se traslada la información a una portadora de alta frecuencia y se modula esa portadora. El receptor hace el camino inverso: detecta cuál de los estados posibles se ha enviado en cada símbolo.

## ASK: encender y apagar la portadora

La forma más simple es **ASK** (*amplitude-shift keying*). En su versión más común, OOK (*on-off keying*), un 1 es la portadora encendida y un 0 es silencio. Es lo que hacen la mayoría de los mandos de garaje y los módulos de 433 MHz baratos, y es fácil de generar con un microcontrolador: basta con conectar o desconectar el oscilador o el amplificador.

Su debilidad es que la información está solo en la presencia o ausencia de energía. Cualquier ruido o interferencia en la banda se parece a un 1, y el receptor tiene que decidir un umbral que cambia con el nivel del ruido. Los módulos baratos usan un receptor de superheterodino (capítulo 14) con un control automático de ganancia que sube cuando no hay señal, así que el ruido de fondo del silencio puede parecer un 1 durante un momento. El módulo de 433,92 MHz del libro es de este tipo, y sus cifras de sensibilidad dependen del módulo concreto: si no tienes su hoja de datos, no puedes dar ninguna.

## FSK: cambiar la frecuencia

En **FSK** (*frequency-shift keying*) la portadora cambia entre dos frecuencias: una es $f_c - \Delta f$ para un 0 y otra $f_c + \Delta f$ para un 1. La separación entre ellas, $2\Delta f$, es la desviación. Es la misma idea que la FM del capítulo 12, pero con dos valores fijos en lugar de una señal continua.

Frente al ASK, el FSK es más robusto: un ruido de amplitud no cambia la frecuencia, así que el receptor puede limitar la amplitud y decidir solo por cuál de las dos frecuencias está activa. El precio es el ancho de banda. Una regla práctica (la de Carson, capítulo 12, aplicada a una señal de bits con tasa $R_b$) da:

$$B \approx 2\left(\Delta f + \frac{R_b}{2}\right)$$

Con 2400 bit/s y una desviación de 1200 Hz, $B \approx 4,8$ kHz. Cuanto más separas las dos frecuencias para que el receptor las distinga mejor, más banda ocupas.

## PSK: cambiar la fase

En **PSK** (*phase-shift keying*) la amplitud y la frecuencia son constantes y lo que cambia es la fase. En la versión más simple, BPSK, un 1 es la portadora con fase 0 y un 0 es la misma portadora con fase 180°. Como la fase es relativa, el receptor necesita una referencia: tiene que recuperar la portadora de la propia señal, lo que complica el receptor, pero a cambio la PSK aprovecha mejor la energía que el ASK y el FSK para la misma distancia entre estados.

La figura 13-keying muestra el mismo mensaje, 1 0 1 1 0 0 1 0, con los tres métodos. En la fila de ASK la portadora aparece y desaparece; en la de FSK cambia de ritmo; en la de PSK no se apaga nunca, pero su onda se invierte cada vez que el bit cambia.

![Tres filas de ondas senoidales que codifican los bits 1 0 1 1 0 0 1 0. En la primera (ASK) la portadora aparece con los 1 y desaparece con los 0. En la segunda (FSK) la portadora oscila más despacio con los 1 y más deprisa con los 0. En la tercera (PSK) la amplitud es siempre la misma y la onda cambia de fase, invirtiéndose, en cada bit que vale 0.](figures/13-keying.svg "El mismo mensaje con ASK, FSK y PSK: lo que cambia en la portadora es la amplitud, la frecuencia o la fase")

## Símbolos, bits y constelaciones

Con $M$ estados posibles, cada símbolo transporta $k = \log_2 M$ bits. Si la tasa de bits es $R_b$, la tasa de símbolos (en baudios) es $R_s = R_b / k$. Con BPSK, $k = 1$; con QPSK, $k = 2$; con 16-QAM, $k = 4$.

La **constelación** dibuja cada estado como un punto en el plano I/Q: la coordenada I es la parte de la portadora en fase y la Q, la parte en cuadratura (desfasada 90°). Un punto a distancia $r$ del origen y con ángulo $\varphi$ es la misma señal que $r \cos\varphi$ en I y $r \sin\varphi$ en Q. Así, una modulación de fase pura pone sus puntos en una circunferencia, y una modulación de amplitud y fase, como la QAM, los reparte en una rejilla.

![Dos constelaciones en el plano I/Q, lado a lado. A la izquierda, QPSK: cuatro puntos en las esquinas de un cuadrado, con los códigos 00, 01, 11 y 10 en sus vértices. A la derecha, 16-QAM: una rejilla de 4 por 4 puntos en la que cada eje tiene los niveles menos 3, menos 1, 1 y 3; cada punto lleva sus cuatro bits, y los cuatro puntos de las esquinas, en amarillo, son los de mayor potencia.](figures/13-constellations.svg "QPSK y 16-QAM: cada punto es un símbolo, y la distancia entre vecinos decide cuánto ruido aguanta")

Fíjate en la codificación. Los bits de cada punto no se asignan al azar: en la figura, los niveles de cada eje siguen un código **Gray**, en el que dos niveles vecinos difieren en un solo bit. Así, cuando el ruido empuja un símbolo al vecino más próximo, solo se equivoca un bit, no dos o tres. El siguiente ejemplo lo comprueba para los cuatro niveles de un eje de 16-QAM:

```python
GRAY = {-3: "00", -1: "01", 1: "11", 3: "10"}
niveles = [-3, -1, 1, 3]
cambios = [sum(a != b for a, b in zip(GRAY[x], GRAY[y])) for x, y in zip(niveles, niveles[1:])]
print(cambios)  # => [1, 1, 1]
```

## Más estados, más bits, menos margen

Aquí está el compromiso. Con $M$ estados, en un mismo símbolo caben más bits, así que a igual tasa de símbolos se envían más bits por segundo, y a igual tasa de bits la modulación ocupa menos banda. Un filtro de coseno alzado (que es lo que se usa para que los símbolos no se solapen) ocupa aproximadamente $R_s$ en banda base, o $(1+\alpha)R_s$ con un factor de caída $\alpha$. Esa relación entre bits y banda es la eficiencia espectral: $k$ bits por segundo y hercio.

Lo que se paga es distancia entre estados. Si la energía media por símbolo es la misma, los puntos se apretujan y el ruido los confunde antes. El siguiente código calcula la distancia mínima entre puntos de QPSK y de 16-QAM, ambas con energía media igual a 1:

```python
import itertools
import math

def d_min(puntos):
    return min(math.dist(a, b) for a, b in itertools.combinations(puntos, 2))

qpsk = [(i / math.sqrt(2), q / math.sqrt(2)) for i in (-1, 1) for q in (-1, 1)]
qam = [(i / math.sqrt(10), q / math.sqrt(10)) for i in (-3, -1, 1, 3) for q in (-3, -1, 1, 3)]
print(round(d_min(qpsk) ** 2, 3), round(d_min(qam) ** 2, 3))  # => 2.0 0.4
```

Como en QPSK hay 2 bits por símbolo y en 16-QAM hay 4, a igual energía por bit la comparación cambia. Para QPSK, $d^2 / E_b = 2 / 0{,}5 = 4$; para 16-QAM, $0{,}4 / 0{,}25 = 1{,}6$. La diferencia en decibelios es:

```python
ventaja = 10 * math.log10((2 / 0.5) / (0.4 / 0.25))
print(round(ventaja, 2), "dB")  # => 3.98 dB
```

Es el origen de la regla que usarás en el capítulo 15: pasar de QPSK a 16-QAM duplica los bits por símbolo, pero exige unos 4 dB más de relación $E_b/N_0$ para el mismo error. Por eso los enlaces de baja potencia y larga distancia prefieren modulaciones de pocos estados, y los de corta distancia con mucha señal, como el Wi-Fi, usan constelaciones grandes.

## Qué significa esto para un enlace de juguete

Un enlace de 2400 bit/s con QPSK transmite 1200 símbolos por segundo. Con pulsos rectangulares, el lóbulo principal del espectro ocupa unos $2R_s$, es decir 2,4 kHz, y con un filtro de coseno alzado se reduce a unos 1,2 kHz. Con OOK, a la misma tasa de bits, cada bit es un símbolo y dura 417 µs. Con pulsos rectangulares, su lóbulo principal ocupa unos $2R_b$, es decir 4,8 kHz, el doble que el QPSK de antes con la misma forma de pulso. Dicho de otra forma: el OOK transporta un bit por hercio, y el QPSK filtrado, dos. Pero el receptor del OOK es mucho más sencillo y barato, y esa es la compensación que aceptan los módulos de 433 MHz.

## Resumen

- ASK cambia la amplitud de la portadora (OOK la apaga y la enciende); es sencillo y barato, pero sensible al ruido y a los controles de ganancia del receptor.
- FSK cambia la frecuencia entre dos valores; ocupa más banda que el ASK, pero es robusto frente a la amplitud.
- PSK cambia la fase; el receptor necesita recuperar la referencia de la portadora, y a cambio aprovecha mejor la energía.
- Un símbolo transporta $k = \log_2 M$ bits, y la tasa de símbolos es $R_s = R_b / k$.
- La constelación en el plano I/Q muestra los estados; el código Gray hace que un error de vecino cueste un solo bit.
- Más estados dan más bits por hercio, pero menos distancia entre puntos: 16-QAM necesita unos 4 dB más de $E_b/N_0$ que QPSK.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuántos bits por símbolo y qué tasa de símbolos necesita un enlace de 9600 bit/s con 16-QAM?</summary>

Con $M = 16$, $k = \log_2 16 = 4$ bits por símbolo. La tasa de símbolos es $R_s = R_b / k = 9600 / 4 = 2400$ baudios. Con filtro de coseno alzado de $\alpha = 0{,}2$, el ancho aproximado es $(1 + 0{,}2) \cdot 2400 = 2880$ Hz. Comprueba que has usado $\log_2$ y no el número de estados directamente: con 16 estados, no 4.

</details>

<details class="ej" markdown="1">
<summary>2. Un receptor de ASK ve ruido de fondo de amplitud parecida a la señal. ¿Qué modulación le conviene más y por qué?</summary>

Una modulación de frecuencia, como FSK, porque el ruido de amplitud no cambia la frecuencia que el receptor mide: el receptor puede limitar la amplitud antes de decidir. Con PSK tampoco afecta tanto la amplitud, pero necesita recuperar la portadora, que con ruido fuerte es más difícil. El coste es ocupar más banda en FSK.

</details>

<details class="ej" markdown="1">
<summary>3. Si cambias la codificación Gray de un eje de 16-QAM por una codificación binaria directa (00, 01, 10, 11 en orden de nivel), ¿cuántos bits pueden fallar al equivocarse de vecino?</summary>

Con la binaria, los niveles 01 y 10 (vecinos) difieren en dos bits, 01 → 10. Un error al vecino puede costar dos bits, y el paso de 01 a 10 en la figura sería el peor caso. Con Gray, cada paso entre vecinos cambia solo un bit (la función del ejemplo del capítulo), así que el error típico de un símbolo equivale a un solo bit erróneo.

</details>
