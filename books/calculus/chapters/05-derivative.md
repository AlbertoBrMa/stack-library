# La derivada

Conectas el RC de referencia (R = 10 kΩ, C = 100 µF, τ = 1 s) a una fuente de 5 V y miras el voltímetro. La aguja sube deprisa al principio y cada vez más despacio. Ya sabes calcular cuánto marca en cada instante: v(t) = 5·(1 − e^(−t)) V (capítulo 3). Pero la pregunta que importa para el circuito es otra: **¿a qué ritmo sube?** Porque la corriente que entra en el condensador no depende de la tensión que tiene, sino de lo deprisa que cambia. Ese ritmo de cambio en un instante concreto, no en un intervalo, es la **derivada**, y es la primera de las dos grandes ideas del cálculo.

En este capítulo vas a construirla con números antes que con símbolos: velocidades medias en intervalos cada vez más cortos, secantes que se convierten en tangentes y un límite (el del capítulo 4) que lo formaliza. Luego la usarás para sacar la corriente del RC, i = C·dv/dt, y la calcularás con el ordenador, que es como se calcula casi siempre en la práctica. Ahí aparece el problema más instructivo del capítulo: la derivada numérica tiene dos errores que tiran en sentidos opuestos, y hay un paso óptimo que se puede medir y predecir.

## De la velocidad media a la velocidad en un instante

Empieza por algo que se ve: una piedra que cae. Despreciando el aire, la distancia que ha caído en t segundos es s(t) = 4,9·t² metros (la mitad de la gravedad, 9,8 m/s², por t²). ¿Qué velocidad lleva a los 2 segundos?

Lo único que sabes medir directamente es la **velocidad media** en un intervalo: lo que ha avanzado dividido por el tiempo que ha tardado. Entre t = 2 s y t = 3 s cae de 19,6 m a 44,1 m: 24,5 m en 1 s, 24,5 m/s de media. Pero eso mezcla lo que pasa a los 2 segundos con lo que pasa a los 3, cuando ya va más rápido. Para acercarte al instante t = 2, acorta el intervalo:

```python
def s(t):
    return 4.9 * t ** 2


for dt in (1, 0.1, 0.01, 0.001, 0.0001):
    media = (s(2 + dt) - s(2)) / dt
    print(dt, round(media, 6))
print(round((s(2.0001) - s(2)) / 0.0001, 4))  # => 19.6005
```

```text
1 24.5
0.1 20.09
0.01 19.649
0.001 19.6049
0.0001 19.60049
```

Las medias se acercan a 19,6 m/s, y cada vez que el intervalo se divide entre 10, lo que sobra (4,9; 0,49; 0,049…) también. Con un poco de álgebra se ve por qué. La velocidad media entre 2 y 2 + Δt es

(s(2 + Δt) − s(2))/Δt = (4,9·(4 + 4·Δt + Δt²) − 4,9·4)/Δt = (19,6·Δt + 4,9·Δt²)/Δt = 19,6 + 4,9·Δt

La división por Δt solo es válida si Δt no es cero (no puedes medir una media en un intervalo de duración nula), pero una vez hecha queda una expresión que tiende a 19,6 cuando Δt se hace tan pequeño como quieras. Ese **límite** (capítulo 4) es la **velocidad instantánea**: 19,6 m/s a los 2 segundos. No es ninguna de las medias de la tabla; es el número al que se acercan todas.

Fíjate en el truco: el cociente Δs/Δt, evaluado directamente en Δt = 0, da 0/0, que no significa nada. Lo que tiene significado es su comportamiento **cerca** de 0. Es exactamente el tipo de límite del capítulo 4, en el que la función no está definida en el punto pero sí alrededor.

## La pendiente: de la secante a la tangente

La misma idea tiene una imagen. Dibuja s(t) y marca dos puntos de la curva, el de t = 2 y el de t = 2 + Δt. La recta que pasa por los dos se llama **secante**, y su pendiente (lo que sube dividido por lo que avanza) es justo la velocidad media en ese intervalo. Al acercar el segundo punto al primero, la secante gira y se acerca a una recta que solo **roza** la curva en t = 2: la **tangente**. Su pendiente es la velocidad instantánea.

![Gráfica de la distancia recorrida por una piedra que cae, s(t) = 4,9·t² metros, para t entre 0 y 3,2 segundos: una parábola que empieza plana en el origen y se empina. En t = 2 s hay un punto azul a 19,6 m. Desde él salen tres secantes discontinuas hacia puntos huecos de la curva en t = 3 s (gris, pendiente 24,5 m/s), t = 2,5 s (amarilla, 22,05 m/s) y t = 2,2 s (amarilla, 20,58 m/s). Cada secante es menos empinada que la anterior y se acerca a la tangente azul continua, que toca la curva solo en t = 2 s y tiene pendiente 19,6 m/s.](figures/05-secant-to-tangent.svg "Al acortar el intervalo, la secante gira hasta la tangente")

Así que la derivada tiene dos lecturas que son la misma cuenta:

- **Física**: el ritmo de cambio instantáneo de una magnitud respecto de otra (metros por segundo, voltios por segundo, euros por unidad producida).
- **Geométrica**: la pendiente de la recta tangente a la gráfica en ese punto.

La lectura geométrica avisa de algo importante: si haces zoom sobre una curva suave alrededor de un punto, cada vez se parece más a una recta, la tangente. La derivada es la pendiente de esa recta que ves «con lupa». Esa idea de que de cerca casi todo es una recta es la base del capítulo 8.

## La definición

Con cualquier función f y cualquier punto a, el **cociente incremental** (f(a + h) − f(a))/h es la pendiente de la secante entre a y a + h. La **derivada de f en a** es su límite:

f′(a) = lim (h → 0) de (f(a + h) − f(a))/h

**Definición**: si ese límite existe (y es un número finito), se dice que f es **derivable** en a, y el límite se llama f′(a). Si no existe, f no es derivable en a. Nada más: no hay que añadir ninguna condición, y por eso todas las propiedades de la derivada se demuestran a partir de esta línea.

Haciendo la cuenta en cada punto x se obtiene una **función** nueva, la **función derivada** f′, que a cada x le asigna la pendiente de f en x. Con s(t) = 4,9·t², la misma álgebra de antes con un t cualquiera en lugar de 2 da (s(t + h) − s(t))/h = 9,8·t + 4,9·h, que tiende a 9,8·t: la velocidad es s′(t) = 9,8·t m/s, que en t = 2 vale 19,6.

### Dos notaciones

Hay dos formas de escribir la derivada, y conviene manejar las dos:

- **La de Lagrange**: f′(x), «f prima de x». Es compacta y deja claro que la derivada es otra función, que se puede evaluar en un punto: f′(2).
- **La de Leibniz**: dy/dx, o df/dx, «de y de x». Recuerda de dónde sale: es el límite de Δy/Δx, un cociente de incrementos (la Δ es un incremento finito; la d, uno «infinitesimal», que solo tiene sentido dentro del límite). Lleva escrita la variable respecto a la que se deriva, y por eso es la habitual en física e ingeniería: dv/dt son voltios por segundo, dq/dt son culombios por segundo (amperios), y las unidades se leen solas. Para indicar el punto se escribe dy/dx en x = 2, o dy/dx|ₓ₌₂.

Usa f′ cuando hables de funciones y de sus propiedades, y la de Leibniz cuando haya magnitudes físicas con unidades o varias variables a la vista. dy/dx no es una división de dos números, pero se comporta como si lo fuera en muchas cuentas (lo verás en la regla de la cadena del capítulo 6), y esa es su gran ventaja.

### Tres derivadas desde la definición

**f(x) = x²**. El cociente es ((x + h)² − x²)/h = (2xh + h²)/h = 2x + h, que tiende a 2x. Así que (x²)′ = 2x.

**f(x) = x³**. Con (x + h)³ = x³ + 3x²h + 3xh² + h³, el cociente queda 3x² + 3xh + h², que tiende a 3x². El patrón (xⁿ)′ = n·xⁿ⁻¹ se demuestra en general en el capítulo 6.

**f(x) = 1/x** (con x ≠ 0). Restando las fracciones, 1/(x + h) − 1/x = −h/(x·(x + h)); dividido entre h, −1/(x·(x + h)), que tiende a −1/x². Es negativa: 1/x baja siempre, y baja más deprisa cerca de 0.

Puedes comprobarlas con el ordenador evaluando el cociente con un h pequeño. No es una demostración (el límite habla de h tan pequeños como quieras, y el ordenador solo prueba unos pocos), pero cazaría un error de signo o de factor:

```python
def cociente(f, x, h):
    return (f(x + h) - f(x)) / h


for f, df, nombre in ((lambda x: x ** 2, lambda x: 2 * x, "x²"),
                      (lambda x: x ** 3, lambda x: 3 * x ** 2, "x³"),
                      (lambda x: 1 / x, lambda x: -1 / x ** 2, "1/x")):
    print(nombre, round(cociente(f, 1.5, 1e-6), 5), df(1.5))
print(round(cociente(lambda x: 1 / x, 1.5, 1e-6), 5))  # => -0.44444
```

```text
x² 3.0 3.0
x³ 6.75 6.75
1/x -0.44444 -0.4444444444444444
```

### Cuándo no hay derivada

La definición pide que el límite **exista**, y no siempre existe. El ejemplo clásico es el valor absoluto, f(x) = |x|, en x = 0. A la derecha de 0, |x| = x y el cociente vale (h − 0)/h = 1; a la izquierda, |x| = −x y vale −h/h = −1. Los límites laterales (capítulo 4) son 1 y −1: distintos, así que no hay límite y |x| **no es derivable en 0**. En la gráfica se ve un pico: ninguna recta lo roza, porque la pendiente salta de −1 a 1.

```python
f = abs
for h in (0.1, 0.001, -0.001, -0.1):
    print(h, (f(0 + h) - f(0)) / h)
print((abs(1e-9) - abs(0)) / 1e-9, (abs(-1e-9) - abs(0)) / -1e-9)  # => 1.0 -1.0
```

```text
0.1 1.0
0.001 1.0
-0.001 -1.0
-0.1 -1.0
```

Esos picos no son una rareza de libro. El diodo ideal, la onda triangular de un generador de funciones, una función definida a trozos en un programa (`max(0, x)`, la ReLU de las redes neuronales) tienen exactamente ese tipo de punto. La derivada existe a cada lado, pero no en la esquina, y un algoritmo que la necesite tiene que decidir qué hacer allí (PyTorch, por ejemplo, toma 0 como derivada de la ReLU en la esquina: un convenio, no un cálculo).

Hay otras dos formas de no ser derivable. Con un **salto** (una función escalón que pasa de 0 a 1 en x = 0), el cociente a la derecha vale (1 − 0)/h = 1/h, que crece sin límite. Y con una **tangente vertical**, como la raíz cúbica en 0: la curva es suave, pero la pendiente es infinita, ∛h/h = 1/h^(2/3).

La relación entre continuidad y derivabilidad es un **teorema** con una demostración de una línea: **si f es derivable en a, es continua en a**. Escribe f(a + h) − f(a) = h·(f(a + h) − f(a))/h. Cuando h tiende a 0, el primer factor tiende a 0 y el segundo, a f′(a), un número finito; el producto tiende a 0·f′(a) = 0, así que f(a + h) tiende a f(a), que es la definición de continuidad del capítulo 4. El recíproco es **falso**, y |x| es el contraejemplo: continua en 0 (no hay salto) y no derivable. Ser derivable es pedir más que ser continua: no solo que la curva no se rompa, sino que no tenga esquinas.

## La derivada en el RC: i = C·dv/dt

Vuelve al condensador. La carga que guarda es proporcional a su tensión, q = C·v (capítulo 13 de *Circuitos*), y la corriente es el ritmo al que entra la carga: i = dq/dt, culombios por segundo. Si en un intervalo corto Δt la tensión sube Δv, la carga sube C·Δv, y la corriente media en ese intervalo es C·Δv/Δt. Al acortar el intervalo:

i = C·dv/dt

Es la ley del condensador, la que el capítulo 14 de *Circuitos* usa para deducir la curva de carga. Léela con la idea de este capítulo: la corriente es la **pendiente** de la curva de tensión, multiplicada por C. Con tensión constante (pendiente cero) no pasa corriente, que es la razón de que un condensador cargado se comporta en continua como un circuito abierto. Cuanto más empinada la curva, más corriente.

Para el RC de referencia, v(t) = 5·(1 − e^(−t)). Todavía no tienes las reglas para derivar la exponencial (capítulo 6), pero puedes medir la pendiente con un intervalo pequeño y multiplicar por C. La corriente que predice la ley de Ohm sobre la resistencia es i = (5 − v)/R = 0,5·e^(−t) mA:

```python
import math

R, C = 10e3, 100e-6


def v(t):
    return 5 * (1 - math.exp(-t / (R * C)))


dt = 1e-6
for t in (0.0, 0.5, 1.0, 2.0, 5.0):
    pendiente = (v(t + dt) - v(t)) / dt
    print(t, round(pendiente, 4), "V/s ->", round(C * pendiente * 1e3, 4), "mA;",
          "Ohm:", round((5 - v(t)) / R * 1e3, 4), "mA")
print(round(C * (v(1e-6) - v(0)) / 1e-6 * 1e3, 4))  # => 0.5
```

```text
0.0 5.0 V/s -> 0.5 mA; Ohm: 0.5 mA
0.5 3.0327 V/s -> 0.3033 mA; Ohm: 0.3033 mA
1.0 1.8394 V/s -> 0.1839 mA; Ohm: 0.1839 mA
2.0 0.6767 V/s -> 0.0677 mA; Ohm: 0.0677 mA
5.0 0.0337 V/s -> 0.0034 mA; Ohm: 0.0034 mA
```

Las dos columnas coinciden: la pendiente de la tensión por C da la misma corriente que la resistencia. Y los números de la pendiente sugieren una regla: en t = 0 vale 5, en t = 1 vale 1,84 = 5·e^(−1), en t = 2 vale 0,68 = 5·e^(−2). La pendiente de 5·(1 − e^(−t)) parece ser 5·e^(−t). Es cierto, y en el capítulo 6 lo demostrarás: la exponencial es la función cuya derivada es ella misma (con el signo y el factor que pone la cadena).

![Gráfica de la carga del RC de referencia: la tensión v(t) = 5·(1 − e^(−t)) voltios para t de 0 a 5 segundos, que sube desde 0 y se acerca a la línea discontinua de 5 V. En tres puntos de la curva hay una recta tangente. En t = 0, la tangente azul tiene pendiente 5 V/s y corta la línea de 5 V justo en t = τ = 1 s. En t = 1 s, donde la tensión vale 3,16 V, la tangente amarilla tiene pendiente 1,84 V/s. En t = 2,5 s, a 4,59 V, la tangente amarilla es casi horizontal, con 0,41 V/s.](figures/05-rc-tangents.svg "La pendiente de la carga es la corriente dividida entre C: grande al principio, casi nula al final")

La figura enseña de dónde sale una regla de taller de *Circuitos*: si el condensador siguiera cargándose al ritmo inicial, 5 V/s, llegaría a los 5 V en un segundo, justo τ. Eso es lo que significa la constante de tiempo: lo que tardaría en cargarse a su ritmo de salida. En la práctica la pendiente va bajando y en τ solo llega al 63 %.

## La derivada numérica

Casi nunca tendrás la fórmula de la derivada. Tienes una función en un programa (un simulador, un modelo, una red neuronal) o una tabla de medidas, y necesitas su pendiente. La salida obvia es la que has usado hasta aquí: evaluar el cociente con un h pequeño pero no nulo. Hay dos versiones:

- **Diferencia hacia delante**: (f(x + h) − f(x))/h. La pendiente de la secante entre x y x + h.
- **Diferencia centrada**: (f(x + h) − f(x − h))/(2h). La secante entre x − h y x + h, un punto a cada lado.

Las dos tienden a f′(x) cuando h tiende a 0, pero no igual de deprisa. Mídelo con la carga del RC en t = 0,5 s, donde la pendiente exacta es 5·e^(−0,5):

```python
exacta = 5 * math.exp(-0.5)


def delante(f, x, h):
    return (f(x + h) - f(x)) / h


def centrada(f, x, h):
    return (f(x + h) - f(x - h)) / (2 * h)


for h in (0.1, 0.05, 0.025, 0.0125):
    e1 = delante(v, 0.5, h) - exacta
    e2 = centrada(v, 0.5, h) - exacta
    print(h, f"{e1:.3e}", f"{e2:.3e}")
cociente_d = (delante(v, 0.5, 0.05) - exacta) / (delante(v, 0.5, 0.025) - exacta)
cociente_c = (centrada(v, 0.5, 0.05) - exacta) / (centrada(v, 0.5, 0.025) - exacta)
print(round(cociente_d, 2), round(cociente_c, 2))  # => 1.98 4.0
```

```text
0.1 -1.467e-01 5.057e-03
0.05 -7.457e-02 1.264e-03
0.025 -3.759e-02 3.159e-04
0.0125 -1.888e-02 7.898e-05
```

Al dividir h entre 2, el error hacia delante se divide entre 2 (1,98 en la última línea) y el centrado, entre 4. Se dice que la diferencia hacia delante es de **orden 1** (error proporcional a h) y la centrada de **orden 2** (proporcional a h²). Con h = 0,0125, la centrada ya es 240 veces más precisa con el mismo número de evaluaciones de la función.

La razón se ve con x², donde todo es exacto. Hacia delante, ((x + h)² − x²)/h = 2x + h: el error es h, de orden 1. Centrada, ((x + h)² − (x − h)²)/(2h) = 4xh/(2h) = 2x: exacta. El término h que estropeaba la primera aparece con signo contrario a cada lado y se cancela. Con x³ queda 3x² + h², de orden 2. En general, el error hacia delante es aproximadamente h·f″(x)/2 y el centrado h²·f‴(x)/6, donde f″ y f‴ son la segunda y la tercera derivada (la derivada de la derivada, capítulo 6). La demostración es una cuenta con el polinomio de Taylor del capítulo 18: escribes f(x + h) y f(x − h) con sus primeros términos y restas, y de ahí salen justo esos números. Este error, el que comete la fórmula aunque la aritmética fuera perfecta, se llama **error de truncamiento**, porque es lo que se pierde al cortar el límite en un h finito.

!!! nota "Orden de un método"
    «Orden p» quiere decir que el error se comporta como una constante por hᵖ cuando h es pequeño. Es una afirmación sobre la **tendencia**, no sobre un h concreto: con h grande, un método de orden 2 puede ser peor que uno de orden 1. El orden se mide como acabas de hacer, dividiendo el paso entre 2 y mirando entre cuánto se divide el error (2ᵖ). Lo usarás otra vez con las integrales numéricas del capítulo 13.

## El otro error: el redondeo

Con el orden 2 a mano, la tentación es elegir un h minúsculo, 10⁻¹⁵, y tener la derivada casi exacta. Prueba. Para que el experimento dé lo mismo en cualquier ordenador, usa una función que solo necesite una división, f(x) = 1/x, en x = 3: la norma IEEE 754 obliga a redondear las cuatro operaciones básicas siempre igual, mientras que `math.exp` puede diferir en la última cifra entre bibliotecas. La derivada exacta es −1/9.

```python
def f(x):
    return 1 / x


exacta = -1 / 9
for k in range(1, 16, 2):
    h = 10.0 ** -k
    e1 = abs(delante(f, 3, h) - exacta) / abs(exacta)
    e2 = abs(centrada(f, 3, h) - exacta) / abs(exacta)
    print(f"h = 1e-{k:02d}   delante {e1:.1e}   centrada {e2:.1e}")
print(f"{abs(centrada(f, 3, 1e-5) - exacta) / abs(exacta):.1e}")  # => 3.2e-11
```

```text
h = 1e-01   delante 3.2e-02   centrada 1.1e-03
h = 1e-03   delante 3.3e-04   centrada 1.1e-07
h = 1e-05   delante 3.3e-06   centrada 3.2e-11
h = 1e-07   delante 3.7e-08   centrada 2.2e-09
h = 1e-09   delante 8.3e-08   centrada 8.3e-08
h = 1e-11   delante 8.3e-08   centrada 8.3e-08
h = 1e-13   delante 8.0e-04   centrada 8.0e-04
h = 1e-15   delante 5.0e-01   centrada 2.5e-01
```

El error baja hasta un mínimo y luego **vuelve a subir**: con h = 10⁻¹⁵ la derivada tiene un error del 50 %. La culpa es de la coma flotante (capítulo 3 de *Cómo funciona un ordenador*). Un `float` guarda unas 16 cifras significativas; su precisión relativa es ε = 2,2·10⁻¹⁶ (`sys.float_info.epsilon`), así que f(x + h) y f(x) llevan cada uno un error de redondeo de hasta ε·|f(x)|. Cuando h es diminuto, f(x + h) y f(x) son casi iguales, y al restarlos las cifras que coinciden se anulan y quedan solo las últimas, que son precisamente las que llevan el error: es la **cancelación** del capítulo 4. Ese error, de unos 2ε·|f|, se divide después entre h, así que crece como ε/h.

El error total es la suma de los dos, que tiran en sentidos opuestos:

- **Truncamiento**: crece con h (como h o como h²).
- **Redondeo**: crece al bajar h, como ε/h.

Para la diferencia hacia delante, el modelo es E(h) ≈ h·|f″|/2 + 2ε·|f|/h. El primer término quiere h pequeño y el segundo, grande. El mínimo está donde los dos se equilibran, y se encuentra con la derivada (es un problema del capítulo 7: el ejercicio 2 de allí lo resuelve), pero ya puedes ver el resultado: h* = 2·√(ε·|f|/|f″|), del orden de √ε ≈ 1,5·10⁻⁸ si f y f″ son de tamaño parecido. Para la centrada, E(h) ≈ h²·|f‴|/6 + ε·|f|/h, con el óptimo en h* = ∛(3ε·|f|/|f‴|), del orden de ∛ε ≈ 6·10⁻⁶. Compruébalo contra la medida:

```python
import sys

eps = sys.float_info.epsilon
x = 3.0
f0, f2, f3 = 1 / x, 2 / x ** 3, 6 / x ** 4         # |f|, |f″|, |f‴| de 1/x
print(f"{2 * math.sqrt(eps * f0 / f2):.1e}", f"{(3 * eps * f0 / f3) ** (1 / 3):.1e}")  # => 6.3e-08 1.4e-05

pasos = [10 ** (-k / 8) for k in range(8, 121)]
mejor_d = min(pasos, key=lambda h: abs(delante(f, x, h) - exacta))
mejor_c = min(pasos, key=lambda h: abs(centrada(f, x, h) - exacta))
print(f"{mejor_d:.0e}", f"{mejor_c:.0e}")  # => 6e-09 1e-05
```

El paso óptimo de la centrada que predice el modelo, 1,4·10⁻⁵, está muy cerca del que se mide, 10⁻⁵. El de la diferencia hacia delante sale a 6·10⁻⁹ en lugar de 6·10⁻⁸; la figura enseña por qué no conviene leer demasiado en esa discrepancia: cerca del óptimo, el error de redondeo es irregular (a veces los redondeos se compensan por suerte) y el mínimo medido cae en el valle que toque. Lo que sí es robusto es el **tamaño** del mejor error: unos 10⁻⁸ hacia delante (√ε) y unos 10⁻¹¹ centrada (ε^(2/3)).

![Gráfica en escala logarítmica en los dos ejes del error relativo de la derivada numérica de 1/x en x = 3 frente al paso h, de 10⁻¹⁵ a 10⁻¹. La curva amarilla es la diferencia hacia delante y la azul, la centrada. A la derecha, las dos bajan en línea recta al reducir h: la amarilla una década por década (error proporcional a h) y la azul dos décadas por década (proporcional a h²). La amarilla llega a su mínimo, cerca de 10⁻⁸, con h entre 10⁻⁸ y 10⁻⁷; la azul, a su mínimo, cerca de 10⁻¹¹, con h de unos 10⁻⁵. A la izquierda de sus mínimos, las dos suben juntas en una franja dentada, el error de redondeo, proporcional a ε/h, que llega casi al 100 % con h = 10⁻¹⁵. Dos curvas grises discontinuas, en forma de V, dibujan el modelo del texto, que acota por encima a las medidas.](figures/05-step-error.svg "El error de la derivada numérica: truncamiento a la derecha, redondeo a la izquierda y un paso óptimo en medio")

De aquí salen las reglas prácticas de cualquier biblioteca de derivadas numéricas:

- Usa la **centrada** cuando puedas: con las mismas dos evaluaciones, mucha más precisión.
- El paso no es «lo más pequeño posible»: h ≈ √ε·max(|x|, 1) hacia delante y h ≈ ∛ε·max(|x|, 1) centrada. El factor |x| hace falta porque el redondeo de x + h es relativo a x: con x = 10⁶, un h de 10⁻⁸ ni siquiera cambia x.
- Ni la mejor elección da más de unas 10–11 cifras correctas. Si necesitas derivadas exactas hasta la última cifra, la diferencia finita no sirve: hace falta la derivada exacta, a mano (capítulo 6) o **automática**, que es el proyecto del capítulo 9 y la que usan las bibliotecas de aprendizaje automático.

## Con el ordenador

En la práctica, la tensión del RC no se conoce como fórmula: llega como muestras de un convertidor analógico-digital. Supón un ATmega con su ADC de 10 bits y referencia de 5 V (capítulo 16 de *Electrónica digital*): cada lectura es un entero de 0 a 1023, y el escalón entre dos lecturas, el LSB, vale 5/1024 = 4,9 mV. Muestreas la carga cada 10 ms y quieres la corriente, i = C·dv/dt, sin tocar el circuito. Con diferencias centradas sobre las muestras:

```python
LSB = 5 / 1024
fs = 100                                     # muestras por segundo
muestras = [round(v(n / fs) / LSB) for n in range(301)]   # 3 s de lecturas del ADC
print(muestras[:6], muestras[100])  # => [0, 10, 20, 30, 40, 50] 647


def corriente_ma(lecturas, n, paso):
    dv = (lecturas[n + paso] - lecturas[n - paso]) * LSB
    return C * dv / (2 * paso / fs) * 1e3


real = lambda t: 0.5 * math.exp(-t)
for paso in (1, 5, 20):
    peor = max(abs(corriente_ma(muestras, n, paso) - real(n / fs)) for n in range(50, 251))
    print(paso, round(peor * 1e3, 1), "µA de error máximo")
print(round(max(abs(corriente_ma(muestras, n, 1) - real(n / fs)) for n in range(50, 251)) * 1e3, 1))  # => 22.7
```

```text
1 22.7 µA de error máximo
5 4.9 µA de error máximo
20 3.0 µA de error máximo
```

Con paso de una muestra (h = 10 ms), el error llega a 23 µA sobre corrientes de entre 0,04 y 0,3 mA: inservible al final de la carga. El problema no es el truncamiento, que con h = 10 ms es diminuto, sino el mismo de la sección anterior con otro nombre. Cada lectura tiene un error de redondeo de hasta medio LSB (el ADC redondea la tensión al escalón más cercano), así que la diferencia de dos lecturas puede equivocarse en un LSB entero, y la fórmula lo divide entre 2h = 0,02 s: 4,9 mV/0,02 s ≈ 0,24 V/s, que por C = 100 µF son 24 µA. Es el error de redondeo de la coma flotante, ε/h, solo que el «ε» del ADC (1/1024 de la escala) es unas 10¹² veces mayor. Al abrir el paso a 5 muestras, el ruido se divide entre 5. Con 20 muestras (h = 0,2 s) el ruido baja a 1,2 µA, pero el truncamiento, h²·v‴/6 por C, ya suma unos 2 µA: es la misma V de la figura anterior, con el fondo del valle en un h mucho mayor.

La lección vale para cualquier medida: **derivar amplifica el ruido**, tanto más cuanto más pequeño es el intervalo. Por eso un medidor de velocidad que deriva la posición de un encoder promedia varias cuentas, y por eso el término derivativo de un PID se filtra (capítulo 20 de *Señales y control*).

## Resumen

- La **velocidad media** en un intervalo es Δs/Δt; la **instantánea** es su límite cuando el intervalo tiende a cero. Geométricamente, la pendiente de la secante tiende a la de la **tangente**.
- **Definición**: f′(a) = lim (h → 0) (f(a + h) − f(a))/h, si el límite existe. Lagrange (f′) para hablar de funciones; Leibniz (dy/dx) para magnitudes con unidades: las unidades de la derivada son las de y entre las de x.
- Desde la definición: (x²)′ = 2x, (x³)′ = 3x², (1/x)′ = −1/x².
- Sin derivada: esquinas (|x| en 0, la ReLU), saltos y tangentes verticales. **Teorema**: derivable implica continua; el recíproco es falso (|x|).
- En el condensador, **i = C·dv/dt**: la corriente es la pendiente de la tensión por C. En el RC de referencia, la pendiente inicial es 5 V/s (0,5 mA) y, si se mantuviera, cargaría en τ.
- Derivada numérica: **hacia delante** (orden 1, error ≈ h·f″/2) y **centrada** (orden 2, error ≈ h²·f‴/6). El orden se mide dividiendo h entre 2.
- El **redondeo** añade un error que crece como ε/h por cancelación. El paso óptimo es h ≈ √ε·max(|x|, 1) hacia delante (unas 8 cifras buenas) y h ≈ ∛ε·max(|x|, 1) centrada (unas 11).
- Derivar medidas amplifica su ruido de la misma forma: el error de cuantificación de un ADC dividido entre 2h.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La piedra de la primera sección cae durante 3 segundos. ¿Cuál es su velocidad media en esos 3 segundos y en qué instante su velocidad instantánea es igual a esa media?</summary>

La velocidad media es s(3)/3 = 4,9·9/3 = 14,7 m/s. La instantánea es s′(t) = 9,8·t, que vale 14,7 m/s en t = 14,7/9,8 = 1,5 s, justo a mitad del recorrido en el tiempo (no en la distancia: a los 1,5 s solo ha caído 11 m de los 44,1).

Que exista ese instante no es casualidad: es el **teorema del valor medio** del capítulo 7. Para una función derivable en un intervalo, siempre hay al menos un punto en el que la tangente es paralela a la secante entre los extremos. Que caiga justo en el centro es propio de las parábolas: con una curva cualquiera estará en otro sitio.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la derivada de √x en x = 4 con diferencias centradas y h = 10⁻⁵, y deduce después la fórmula de (√x)′ desde la definición. Pista: multiplica arriba y abajo por √(x + h) + √x.</summary>

Con números:

```python
def raiz(x):
    return math.sqrt(x)


print(round(centrada(raiz, 4.0, 1e-5), 9))  # => 0.25
```

Desde la definición, el cociente es (√(x + h) − √x)/h. Multiplicando arriba y abajo por √(x + h) + √x, el numerador se convierte en (x + h) − x = h, por la suma por diferencia (a − b)(a + b) = a² − b²:

(√(x + h) − √x)/h = h/(h·(√(x + h) + √x)) = 1/(√(x + h) + √x)

Ahora ya se puede hacer h → 0 sin dividir por cero: tiende a 1/(2√x). En x = 4, 1/(2·2) = 0,25, como dio el ordenador. Fíjate en que en x = 0 la fórmula da 1/0: √x tiene una tangente vertical en 0 y no es derivable allí (por la derecha, que es por donde está definida). La multiplicación por el conjugado tiene la misma idea que la cuenta del ordenador no puede hacer: reescribir el cociente para que la cancelación desaparezca antes de acercarse al límite.
</details>

<details class="ej" markdown="1">
<summary>3. Un programa de control lee la posición de un motor cada milisegundo con un encoder de 2000 cuentas por vuelta, y calcula la velocidad como (cuenta[n] − cuenta[n − 1])/1 ms. ¿Qué resolución tiene esa medida de velocidad, en revoluciones por minuto? ¿Y si usa la diferencia entre cuenta[n] y cuenta[n − 10]?</summary>

Una cuenta es 1/2000 de vuelta. Si en 1 ms la diferencia solo puede ser un número entero de cuentas, la velocidad medida va a saltos de 1/2000 de vuelta por milisegundo: 0,5 vueltas por segundo, **30 rpm**. A 300 rpm, el motor avanza 10 cuentas por milisegundo, y la medida oscila entre 9, 10 y 11 cuentas: un 10 % de ruido.

```python
cuentas_vuelta = 2000
for ventana_ms in (1, 10):
    resolucion = 1 / cuentas_vuelta / (ventana_ms / 1000) * 60     # rpm por cuenta
    print(ventana_ms, resolucion)
print(1 / 2000 / 0.010 * 60)  # => 3.0
```

Con una ventana de 10 ms, la resolución es 3 rpm, diez veces mejor, a cambio de que la medida sea la media de los últimos 10 ms, es decir, de un retraso de unos 5 ms (la diferencia hacia atrás estima la pendiente en el centro de su intervalo). Es el mismo compromiso del ADC de la sección anterior: el error de cuantificación dividido entre el intervalo frente al error (aquí, el retraso) que crece con el intervalo. En control de motores se resuelve con ventanas ajustadas a la velocidad, o midiendo el tiempo entre flancos en lugar de contar flancos en un tiempo fijo cuando la velocidad es baja.
</details>
