# Proyecto: una FFT desde cero

La DFT del capítulo 5 es una doble suma: para cada uno de los N bins, N productos. Con 4096 muestras son casi 17 millones de productos complejos, y en Python puro tarda más de un segundo; con el millón de puntos que maneja un osciloscopio moderno, sería un billón. Sin embargo, el botón FFT del osciloscopio responde al instante y el microcontrolador de un afinador de guitarra calcula espectros varias veces por segundo. La diferencia es la **transformada rápida de Fourier** (FFT): no es otra transformada, sino otra forma de calcular **exactamente la misma** DFT, reaprovechando cuentas. La versión que vas a programar, la *radix-2* por diezmado en el tiempo, la publicaron Cooley y Tukey en 1965 en *Mathematics of Computation*, y convierte N² productos en (N/2)·log₂N: para 4096 puntos, 24.576 en lugar de 16,8 millones.

Vas a escribir la DFT directa como referencia, la FFT **recursiva** (la idea, en diez líneas), la FFT **iterativa** (la que llevan los instrumentos y las bibliotecas, con la inversión de bits y las mariposas calculadas en el sitio), la **inversa**, la **ventana de Hann** y una función `espectro` que devuelve amplitudes listas para leer, con la escala y la corrección de la ventana del capítulo 5. Repasa antes ese capítulo (la DFT, los bins, la escala A·N/2, las ventanas y su ganancia coherente) y los números complejos del capítulo 21 de *Circuitos*. La FFT que escribas aquí te servirá en la parte III para mirar espectros de señales muestreadas y respuestas de filtros.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar (`cmath`, `math`).

## Qué vas a construir

Seis funciones públicas. El uso final:

```py
fs = 8000
x = [math.sin(2 * math.pi * 1000 * n / fs) + 0.01 * math.sin(2 * math.pi * 2500 * n / fs)
     for n in range(1024)]
f, a = espectro(x, fs)                  # ventana de Hann por defecto
pico = max(range(len(a)), key=a.__getitem__)
print(f[pico], round(a[pico], 3))       # 1000.0 1.0
print(f[320], round(a[320], 4))         # 2500.0 0.01
print(ifft(fft_iterativa(x))[5])        # ≈ x[5], con una parte imaginaria de 1e-17
```

- `dft(x) -> list[complex]`: la DFT directa del capítulo 5, X[k] = Σ x[n]·e^(−j2πkn/N), para cualquier N (también 0 y 1). Acepta listas de números reales o complejos.
- `fft_recursiva(x) -> list[complex]`: el mismo resultado, por divide y vencerás. Solo admite N potencia de dos (1, 2, 4, 8…); con cualquier otro N, incluido 0, lanza `ValueError`.
- `fft_iterativa(x) -> list[complex]`: el mismo resultado otra vez, sin recursión: reordena la entrada por **inversión de bits** y aplica log₂N etapas de **mariposas** sobre una sola lista. No modifica la lista que recibe. Mismos errores que la recursiva.
- `ifft(X) -> list[complex]`: la transformada inversa, x[n] = (1/N)·Σ X[k]·e^(j2πkn/N), con N potencia de dos, usando `fft_iterativa`.
- `ventana_hann(n) -> list[float]`: la ventana de Hann **periódica** del capítulo 5, w[i] = 0,5 − 0,5·cos(2πi/n); `ValueError` si n < 1.
- `espectro(x, fs, ventana="hann") -> (frecuencias, amplitudes)`: aplica la ventana (`"hann"` o `"rect"`), calcula la FFT y devuelve dos listas de N/2 + 1 elementos: la frecuencia de cada bin, k·fs/N, y la **amplitud de pico** del espectro de una cara, corregida por la ganancia coherente de la ventana. N tiene que ser potencia de dos; una ventana desconocida es un `ValueError`.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(dft, fft_recursiva, fft_iterativa, ifft, ventana_hann, espectro)` cuando creas que tienes una etapa terminada. Van en orden: hasta que no tengas una función, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella. Comparan siempre contra la DFT directa (que, al ser la definición, no tiene más error que el de la coma flotante) con una tolerancia relativa de 10⁻⁹.

```python
import cmath
import math
import random


def comprobar(dft, fft_recursiva, fft_iterativa, ifft, ventana_hann, espectro):
    def cerca(a, b, tol=1e-9):
        return all(abs(p - q) <= tol * max(1.0, abs(q)) for p, q in zip(a, b)) and len(a) == len(b)

    def falla(funcion, *args):
        try:
            funcion(*args)
        except ValueError:
            return True
        return False

    random.seed(2026)
    aleatorio = {n: [complex(random.uniform(-1, 1), random.uniform(-1, 1)) for _ in range(n)]
                 for n in (1, 2, 4, 8, 16, 64, 256)}

    # Etapa 1: la DFT directa
    assert cerca(dft([1, 0, 0, 0]), [1, 1, 1, 1])
    assert cerca(dft([1, 2, 3, 4]), [10, -2 + 2j, -2, -2 - 2j])
    assert cerca(dft([1.0] * 8), [8, 0, 0, 0, 0, 0, 0, 0])
    giro = [cmath.exp(2j * math.pi * 3 * n / 16) for n in range(16)]
    assert cerca(dft(giro), [16 if k == 3 else 0 for k in range(16)])
    coseno = [math.cos(2 * math.pi * 2 * n / 8) for n in range(8)]
    assert cerca(dft(coseno), [0, 0, 4, 0, 0, 0, 4, 0])
    assert cerca(dft([5.0]), [5]) and dft([]) == []

    # Etapa 2: la FFT recursiva
    for n, x in aleatorio.items():
        assert cerca(fft_recursiva(x), dft(x)), f"fft_recursiva falla con N = {n}"
    assert falla(fft_recursiva, [1, 2, 3]) and falla(fft_recursiva, [1.0] * 12)
    assert falla(fft_recursiva, [])

    # Etapa 3: la FFT iterativa, en el sitio
    for n, x in aleatorio.items():
        copia = list(x)
        assert cerca(fft_iterativa(x), dft(x)), f"fft_iterativa falla con N = {n}"
        assert x == copia, "fft_iterativa no debe cambiar su argumento"
    grande = [math.sin(0.01 * n * n) for n in range(4096)]
    assert cerca(fft_iterativa(grande), fft_recursiva(grande), tol=1e-9)
    assert falla(fft_iterativa, [1.0] * 6) and falla(fft_iterativa, [])

    # Etapa 4: la inversa y Parseval
    for n, x in aleatorio.items():
        assert cerca(ifft(fft_iterativa(x)), x)
        energia_t = sum(abs(v) ** 2 for v in x)
        energia_f = sum(abs(v) ** 2 for v in fft_iterativa(x)) / n
        assert abs(energia_t - energia_f) < 1e-9 * energia_t
    assert cerca(ifft([4, 0, 0, 0]), [1, 1, 1, 1])
    assert falla(ifft, [1.0] * 5)

    # Etapa 5: la ventana de Hann
    w = ventana_hann(8)
    assert len(w) == 8 and w[0] == 0 and abs(w[4] - 1) < 1e-15
    assert all(abs(w[k] - w[8 - k]) < 1e-15 for k in range(1, 8))
    assert abs(sum(ventana_hann(1024)) - 512) < 1e-9
    assert falla(ventana_hann, 0)

    # Etapa 6: el espectro
    fs, n = 1024.0, 1024
    x = [0.7 + 2 * math.sin(2 * math.pi * 100 * i / fs) + 0.5 * math.cos(2 * math.pi * 300 * i / fs)
         for i in range(n)]
    f, a = espectro(x, fs, "rect")
    assert len(f) == len(a) == n // 2 + 1 and f[1] == 1.0 and f[-1] == 512.0
    assert abs(a[0] - 0.7) < 1e-9 and abs(a[100] - 2) < 1e-9 and abs(a[300] - 0.5) < 1e-9
    assert max(a[k] for k in range(len(a)) if k not in (0, 100, 300)) < 1e-9
    f, a = espectro(x, fs)                                   # Hann por defecto
    assert abs(a[100] - 2) < 1e-9 and abs(a[99] - 1) < 1e-9 and a[97] < 1e-9
    tono = [math.sin(2 * math.pi * 100.5 * i / fs) for i in range(n)]
    pico = max(espectro(tono, fs)[1])
    assert abs(20 * math.log10(pico) + 1.42) < 0.01        # el festoneo de la Hann
    nyquist = [(-1) ** i for i in range(8)]
    assert abs(espectro(nyquist, 8.0, "rect")[1][4] - 1) < 1e-12
    assert falla(espectro, [1.0] * 100, 100.0) and falla(espectro, [1.0] * 8, 8.0, "kaiser")
    return "todas las pruebas superadas"
```

Algunas pruebas merecen una explicación. En la etapa 1, un giro complejo de 3 ciclos en 16 muestras da 16 en el bin 3 y nada más; un coseno real de 2 ciclos en 8 muestras se reparte entre el bin 2 y el 6 (que es el −2), con N/2 = 4 en cada uno. En la etapa 4, **Parseval** dice que la energía de la señal, Σ|x|², es la de su espectro dividida entre N: si la escala de tu FFT está mal, falla aquí. En la etapa 6, el tono de 2 V con la Hann deja 1 V en los bins vecinos (la Hann reparte un tono en un bin entre tres bins con pesos ½, 1, ½) y nada a partir del segundo; el tono a medio bin pierde los 1,42 dB de festoneo de la tabla del capítulo 5; y una señal que alterna +1 y −1 está justo en fs/2, en el último bin, que como el 0 no se duplica.

## Etapa 1: la DFT directa

Es la del capítulo 5, y la vas a necesitar como referencia en todas las demás: cuando una FFT falle, la comparación bin a bin con la DFT te dirá dónde. Escríbela de forma que funcione con N cualquiera, incluido 0 (una lista vacía), y con entradas reales o complejas.

Merece la pena contar sus operaciones: N bins, N productos complejos por bin, N² en total. Duplicar N cuadruplica el tiempo. Para el millón de muestras de una captura larga de osciloscopio, 10¹² productos: horas en un ordenador, imposible en un instrumento.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué precalcular los giros?</summary>

e^(−j2πkn/N) solo depende de k·n módulo N, porque el giro da la vuelta completa cada N pasos. Hay, por tanto, solo N valores distintos: calcúlalos una vez en una lista y usa `giro[k * n % N]`. Llamar a `cmath.exp` N² veces es mucho más lento y, además, acumula más error de redondeo cuando el ángulo 2πkn/N es grande, porque el seno y el coseno de un ángulo enorme pierden precisión al reducirlo a una vuelta.
</details>

## Etapa 2: dividir en pares e impares

La idea de la FFT cabe en una línea de álgebra. Separa la suma de la DFT en las muestras pares (n = 2m) y las impares (n = 2m + 1):

X[k] = Σ x[2m]·e^(−j2πk(2m)/N) + Σ x[2m+1]·e^(−j2πk(2m+1)/N)

En la primera suma, e^(−j2πk·2m/N) = e^(−j2πkm/(N/2)): es la DFT de N/2 puntos de las muestras pares, E[k]. En la segunda, sacando un factor e^(−j2πk/N) fuera, queda la DFT de N/2 puntos de las impares, O[k]. Con W = e^(−j2π/N), el **factor de giro** (*twiddle factor*):

X[k] = E[k] + W^k·O[k]

Y como E y O son DFT de N/2 puntos, se repiten cada N/2 bins, mientras que W^(k+N/2) = −W^k (media vuelta). Así que la segunda mitad de los bins sale **gratis** de las mismas cuentas:

X[k + N/2] = E[k] − W^k·O[k],  para k de 0 a N/2 − 1

Ese par de operaciones, una suma y una resta con un solo producto por W^k, es la **mariposa**, por la forma del dibujo. Una DFT de N puntos se convierte en dos de N/2 más N/2 mariposas; cada una de las de N/2, en dos de N/4… hasta llegar a DFT de un punto, que son la propia muestra. Con N = 2^p hay p = log₂N niveles, y en cada nivel N/2 productos:

```python
def productos_dft(n):
    return n * n


def productos_fft(n):
    return n // 2 * (n.bit_length() - 1)


for n in (8, 1024, 4096, 1 << 20):
    print(n, productos_dft(n), productos_fft(n), round(productos_dft(n) / productos_fft(n)))
print(productos_fft(4096), round(productos_dft(4096) / productos_fft(4096)))  # => 24576 683
```

```text
8 64 12 5
1024 1048576 5120 205
4096 16777216 24576 683
1048576 1099511627776 10485760 104858
```

Con 4096 puntos, 683 veces menos productos; con un millón, cien mil veces menos. En mis pruebas con CPython 3.14, la DFT directa de 4096 puntos tardó 1,4 s y la FFT, unos 6 ms: la mejora real es menor que la del recuento (unas 230 veces), porque la FFT tiene más trabajo de gestión por producto, pero el orden de magnitud manda. (Son tiempos de mi máquina, no los compares con los tuyos.)

![Gráfica en escala logarítmica en los dos ejes. El eje horizontal es el número de muestras N, de 2 a 65.536, en potencias de dos; el vertical, el número de productos complejos, de 1 a 10.000 millones. Dos rectas: en gris, la DFT directa, N², que sube dos décadas por cada década de N y llega a unos 4.300 millones con 65.536 muestras; en azul, la FFT, (N/2)·log₂N, casi paralela a la diagonal, que llega a unos 524.000. Con 4096 muestras, marcadas con un círculo, la DFT necesita 16,8 millones y la FFT 24.576.](figures/06-operation-count.svg "Productos complejos de la DFT directa y de la FFT: la distancia crece con N")

Escribe `fft_recursiva` siguiendo la fórmula literalmente: divide la lista en pares e impares (los *slices* `x[0::2]` y `x[1::2]` vienen al pelo), llámate con cada mitad y combina con las mariposas. Comprueba antes que N es una potencia de dos.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé si N es una potencia de dos?</summary>

Una potencia de dos tiene un solo bit a 1 en binario: 8 es `1000`, 1024 es `10000000000`. Restarle 1 pone a 1 todos los bits de debajo y a 0 ese (`0111`), así que `n & (n - 1)` vale 0 solo para las potencias de dos… y para el 0, que hay que rechazar aparte. Es el mismo truco de bits del capítulo 5 de *Cómo funciona un ordenador*.
</details>

<details class="ej" markdown="1">
<summary>Pista: mis resultados están bien en la primera mitad y mal en la segunda</summary>

Revisa el signo de la mariposa: la primera mitad lleva `E[k] + W^k·O[k]` y la segunda `E[k] − W^k·O[k]`, con el **mismo** W^k (el de k, no el de k + N/2). Y revisa el exponente: W^k = e^(−j2πk/N) con la N de este nivel de la recursión, no con la del principio. Si usas la N original, solo el nivel de arriba sale bien.
</details>

## Etapa 3: la FFT iterativa

La versión recursiva es clara pero derrocha: cada nivel crea listas nuevas y la recursión tiene su coste. Los instrumentos y las bibliotecas hacen lo mismo de abajo arriba, sobre una sola lista. Fíjate en el orden en que la recursión acaba visitando las muestras con N = 8. El primer reparto separa pares (0, 2, 4, 6) e impares (1, 3, 5, 7); el segundo, dentro de los pares, deja (0, 4) y (2, 6), y dentro de los impares (1, 5) y (3, 7). Las hojas, en orden, son 0, 4, 2, 6, 1, 5, 3, 7. En binario, con tres bits: 000, 100, 010, 110, 001, 101, 011, 111. Son los números del 0 al 7 **con los bits al revés**: 4 = `100` está en la posición 1 = `001`; 6 = `110`, en la 3 = `011`.

Así que la FFT iterativa tiene dos fases:

1. **Reordenar** la entrada por inversión de bits: la muestra de índice i va a la posición cuyo índice es i con sus log₂N bits invertidos.
2. **Mariposas por etapas**: en la etapa de tamaño 2, combina cada par vecino; en la de tamaño 4, cada bloque de cuatro (el elemento k con el k + 2); en la de tamaño 8, los de ocho… hasta el tamaño N. En la etapa de tamaño `tam`, el giro del elemento k del bloque es e^(−j2πk/tam), que es el giro k·(N/tam) de la tabla de N/2 giros de la etapa más grande: una sola tabla sirve para todas.

![Diagrama de flujo de la FFT de 8 puntos. A la izquierda, las entradas en orden de bits invertidos, de arriba abajo: x[0], x[4], x[2], x[6], x[1], x[5], x[3], x[7]. Tres columnas de mariposas las combinan. En la etapa 1, cada par vecino (filas 0 y 1, 2 y 3, 4 y 5, 6 y 7) se cruza con el giro W₈⁰. En la etapa 2, se cruzan las filas a distancia 2 dentro de cada bloque de cuatro, con los giros W₈⁰ y W₈². En la etapa 3, las filas a distancia 4, con los giros W₈⁰, W₈¹, W₈² y W₈³. En cada mariposa, la salida de arriba es la suma y la de abajo la resta, marcada con −1, del producto por el giro. A la derecha salen X[0] a X[7] en orden natural.](figures/06-butterfly-8.svg "Las tres etapas de mariposas de la FFT de 8 puntos, con la entrada en orden de bits invertidos")

Cada mariposa lee dos posiciones y escribe en las mismas dos: por eso se puede hacer **en el sitio**, sin memoria extra, y por eso la reordenación tiene que ir al principio. Trabaja sobre una copia de la entrada, para no modificar la lista del que llama.

<details class="ej" markdown="1">
<summary>Pista: invertir los bits de un número</summary>

Con un bucle de log₂N vueltas: en cada una, desplaza el resultado un bit a la izquierda y métele el bit más bajo del número (`r = (r << 1) | (i & 1)`), y luego desplaza el número a la derecha. Ojo con el número de bits: tiene que ser log₂N, no el que necesite i. Con N = 8, el 1 es `001` y su inverso `100` = 4; si usas solo los bits de i (`1`), te sale 1. `n.bit_length() - 1` da log₂N cuando n es potencia de dos.
</details>

<details class="ej" markdown="1">
<summary>Pista: el orden de las dos asignaciones de la mariposa</summary>

Si escribes `a[i] = a[i] + t` y luego `a[j] = a[i] - t`, la segunda usa el `a[i]` ya modificado y obtienes `a[i]` original, no la resta. Calcula `t = W·a[j]` primero y actualiza en el orden correcto: `a[j] = a[i] - t` y después `a[i] += t`. O usa la asignación múltiple de Python, `a[i], a[j] = a[i] + t, a[i] - t`, que evalúa la derecha entera antes de asignar.
</details>

## Etapa 4: la inversa

La transformada inversa es la DFT con el giro en el otro sentido y dividida entre N. No hace falta otra FFT: hay un truco con conjugados. Conjugar invierte el sentido de giro de cada exponencial, así que

x = (1/N) · conj( FFT( conj(X) ) )

Conjuga la entrada, aplica tu `fft_iterativa`, conjuga el resultado y divide entre N. Las pruebas comprueban que `ifft(fft(x))` devuelve x y el **teorema de Parseval**: la energía de la señal es la de su espectro entre N.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué Parseval es una buena prueba?</summary>

Porque detecta errores de **escala** que otras pruebas no ven. Una FFT que devuelva el resultado multiplicado por 2 pasa la prueba de «el pico está en el bin correcto» y la de forma, pero falla Parseval. Y una `ifft` que olvide dividir entre N devuelve la señal multiplicada por N: la prueba de ida y vuelta lo caza enseguida. Parseval es la misma idea de los capítulos 2 y 4 (la potencia es la suma de las potencias de cada componente) aplicada a la DFT.
</details>

## Etapa 5: la ventana de Hann

La del capítulo 5, en su versión **periódica**: w[i] = 0,5 − 0,5·cos(2πi/n) para i de 0 a n − 1. La versión simétrica (con n − 1 en el denominador) se usa para diseñar filtros (capítulo 14); para espectros se quiere la periódica, porque la DFT supone que la captura se repite y la ventana tiene que empalmar consigo misma. La prueba de la suma lo distingue: la periódica suma exactamente n/2.

<details class="ej" markdown="1">
<summary>Pista: la prueba de la simetría falla por un elemento</summary>

La ventana periódica es simétrica alrededor de n/2, no de (n − 1)/2: w[k] = w[n − k] para k de 1 a n − 1, y w[0] = 0 no tiene pareja (su pareja sería w[n], que no está en la lista). Si tu ventana es simétrica en el sentido de que w[k] = w[n − 1 − k], has escrito la versión simétrica.
</details>

## Etapa 6: el espectro

La función que se usará en el resto del libro: ventana, FFT y escala, para que el resultado se lea directamente en voltios de pico.

- Multiplica la señal por la ventana y calcula la FFT.
- Las frecuencias de los bins son k·fs/N para k de 0 a N/2.
- Las amplitudes: |X[k]|·2/Σw para los bins intermedios (la mitad de la energía estaba en la frecuencia negativa) y |X[k]|/Σw para el bin 0 y el N/2, que no tienen pareja. Dividir entre Σw en vez de entre N ya incluye la corrección de la ganancia coherente: con la rectangular, Σw = N, y con la Hann, N/2.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el bin N/2 no se duplica?</summary>

El bin N/2 está en fs/2, y la frecuencia −fs/2 cae en el mismo bin: e^(jπn) = e^(−jπn) = (−1)^n. Un coseno de amplitud A a fs/2 no se reparte entre dos bins, sino que deja A·N entero en el N/2, como la continua en el 0. Por eso la prueba con la señal +1, −1, +1… espera amplitud 1 sin duplicar. (Un **seno** a fs/2 sería sin(πn) = 0 en todas las muestras: invisible. Es la primera pista del teorema del muestreo del capítulo 12.)
</details>

<details class="ej" markdown="1">
<summary>Pista: un tono en un bin me sale con la mitad de amplitud con la Hann</summary>

Te falta corregir la ganancia coherente: la media de la Hann es 0,5, así que todo tono sale a la mitad. Dividir entre Σw (que con la Hann vale N/2) en lugar de entre N lo arregla de paso. No corrijas «a mano» con un 2 fijo: así la función funciona con cualquier ventana que añadas en el futuro.
</details>

## Para ir más allá

- **Señales reales a mitad de precio**: con una señal real de N puntos, junta las muestras pares como parte real y las impares como parte imaginaria de una señal compleja de N/2 puntos, calcula una sola FFT de N/2 y separa después los dos espectros con la simetría conjugada. Es lo que hacen las funciones `rfft` de las bibliotecas.
- **N cualquiera**: la DFT de N puntos se puede escribir como una convolución (el algoritmo de Bluestein) y calcularse con FFT de una potencia de dos mayor. O, más sencillo, rellena con ceros hasta la potencia de dos siguiente, recordando lo que dice el capítulo 5: interpola, no da resolución.
- **Convolución rápida**: la convolución del capítulo 3 de dos señales de longitud N cuesta N² productos; con la FFT, transformar las dos (rellenas con ceros hasta 2N), multiplicar bin a bin y antitransformar cuesta del orden de N·log N. Compruébalo contra la convolución directa del capítulo 3 con una respuesta al impulso larga: es la base de los filtros FIR largos del capítulo 14.
- **Espectrograma**: trocea una señal larga en capturas de 256 muestras que se solapen a la mitad, calcula el espectro de cada una y dibuja (en texto, con caracteres de distinta densidad) la amplitud frente al tiempo y la frecuencia. Con un barrido de frecuencia (un *chirp*) verás una diagonal.
- **Radix-4 y coma fija**: la FFT de un microcontrolador trabaja en enteros (Q15, capítulo 16) y escala cada etapa para no desbordar. Prueba a escribir tu FFT iterativa con enteros de 16 bits y mide el error frente a la de coma flotante.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
def dft(x):
    n = len(x)
    giro = [cmath.exp(-2j * math.pi * m / n) for m in range(n)]
    return [sum(x[i] * giro[k * i % n] for i in range(n)) for k in range(n)]


def _revisar(x):
    """Devuelve N si es una potencia de dos; si no, ValueError."""
    n = len(x)
    if n == 0 or n & (n - 1):
        raise ValueError(f"la FFT radix-2 necesita una potencia de dos, no {n} muestras")
    return n


def fft_recursiva(x):
    n = _revisar(x)
    if n == 1:
        return [complex(x[0])]
    pares = fft_recursiva(x[0::2])
    impares = fft_recursiva(x[1::2])
    salida = [0j] * n
    for k in range(n // 2):
        t = cmath.exp(-2j * math.pi * k / n) * impares[k]
        salida[k] = pares[k] + t
        salida[k + n // 2] = pares[k] - t
    return salida


def invertir_bits(i, bits):
    r = 0
    for _ in range(bits):
        r = (r << 1) | (i & 1)
        i >>= 1
    return r


def fft_iterativa(x):
    n = _revisar(x)
    bits = n.bit_length() - 1
    a = [complex(x[invertir_bits(i, bits)]) for i in range(n)]
    giro = [cmath.exp(-2j * math.pi * k / n) for k in range(n // 2)]
    tam = 2
    while tam <= n:
        mitad, paso = tam // 2, n // tam
        for inicio in range(0, n, tam):
            for k in range(mitad):
                t = giro[k * paso] * a[inicio + k + mitad]
                a[inicio + k + mitad] = a[inicio + k] - t
                a[inicio + k] += t
        tam *= 2
    return a


def ifft(xk):
    n = _revisar(xk)
    return [v.conjugate() / n for v in fft_iterativa([complex(v).conjugate() for v in xk])]


def ventana_hann(n):
    if n < 1:
        raise ValueError("la ventana necesita al menos una muestra")
    return [0.5 - 0.5 * math.cos(2 * math.pi * i / n) for i in range(n)]


VENTANAS = {"rect": lambda n: [1.0] * n, "hann": ventana_hann}


def espectro(x, fs, ventana="hann"):
    if ventana not in VENTANAS:
        raise ValueError(f"ventana desconocida: {ventana!r}")
    n = _revisar(x)
    w = VENTANAS[ventana](n)
    escala = sum(w)
    xk = fft_iterativa([xi * wi for xi, wi in zip(x, w)])
    frecuencias = [k * fs / n for k in range(n // 2 + 1)]
    amplitudes = [abs(xk[k]) * (1 if k in (0, n // 2) else 2) / escala for k in range(n // 2 + 1)]
    return frecuencias, amplitudes


print(comprobar(dft, fft_recursiva, fft_iterativa, ifft, ventana_hann, espectro))  # => todas las pruebas superadas
```

Y el ejemplo de «Qué vas a construir»:

```python
fs = 8000
x = [math.sin(2 * math.pi * 1000 * n / fs) + 0.01 * math.sin(2 * math.pi * 2500 * n / fs)
     for n in range(1024)]
f, a = espectro(x, fs)
pico = max(range(len(a)), key=a.__getitem__)
print(f[pico], round(a[pico], 3))  # => 1000.0 1.0
print(f[320], round(a[320], 4))  # => 2500.0 0.01
vuelta = ifft(fft_iterativa(x))
print(abs(vuelta[5] - x[5]) < 1e-15, abs(vuelta[5].imag) < 1e-15)  # => True True
```

Con fs = 8 kHz y 1024 muestras, Δf = 7,8125 Hz: 1000 Hz cae en el bin 128 y 2500 Hz en el 320, los dos exactos. El tono débil, 40 dB por debajo, se lee sin problemas porque la Hann deja la falda del grande muy por debajo.

Detalles que merece la pena mirar:

- **La misma DFT, no una aproximación.** Las pruebas comparan con una tolerancia de 10⁻⁹, pero la diferencia real entre la DFT directa y la FFT es del orden de 10⁻¹³ con 4096 puntos: solo redondeo. De hecho, la FFT suele tener **menos** error que la directa, porque cada resultado pasa por log₂N sumas en lugar de N, y los errores de redondeo crecen con el número de operaciones encadenadas.
- **Dónde se ahorra.** El ahorro no está en las mariposas (cada una hace las mismas cuentas que una pareja de términos de la DFT), sino en que cada producto por un giro se aprovecha para **dos** salidas, y cada resultado intermedio de un nivel lo usan los dos del nivel siguiente. La DFT directa recalcula N veces lo que la FFT calcula una.
- **La tabla de giros.** La recursiva llama a `cmath.exp` en cada nivel; la iterativa calcula N/2 giros una vez y los reutiliza en todas las etapas saltando de `paso` en `paso`. En un microcontrolador, esa tabla va en la memoria de programa y se calcula al compilar.
- **El orden de bits.** La inversión de bits es la única parte «rara» de la FFT iterativa, y es la que traduce la recursión a bucles. Algunas FFT (las de diezmado en frecuencia) hacen las mariposas primero y reordenan la **salida** al final; el número de operaciones es el mismo.
- **`_revisar` en un solo sitio.** Las cuatro funciones que exigen potencia de dos comparten la comprobación y el mensaje. Rechazar N = 0 explícitamente evita un error mucho más críptico más adelante (un índice fuera de rango o un `bit_length` que da −1).
- **La escala de `espectro`.** Dividir entre Σw y duplicar los bins intermedios hace que el resultado no dependa ni de N ni de la ventana: un tono de 1 V sale a 1 V (si cae en un bin), con 256 o con 65.536 muestras, con la rectangular o con la Hann. Es la convención de amplitud de pico del capítulo 5; un osciloscopio que muestre dBV eficaces dividirá además entre √2.
</details>
