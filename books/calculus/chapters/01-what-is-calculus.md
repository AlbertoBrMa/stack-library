# Qué es el cálculo

Cierra un interruptor y un condensador empieza a cargarse a través de una resistencia. En *Circuitos* (capítulo 14) lo viste con su fórmula: la tensión sube deprisa al principio y cada vez más despacio, hasta quedarse en la de la fuente. Ante esa curva caben dos preguntas que parecen distintas. La primera: **¿a qué ritmo sube la tensión justo ahora**, en este instante? La segunda: **¿cuánta carga ha entrado hasta ahora**, sumando todo lo que ha pasado por el cable desde que cerraste el interruptor? La primera mide un cambio en un instante; la segunda, una acumulación a lo largo de un tiempo.

El cálculo es la matemática de esas dos preguntas. La primera se responde con la **derivada** y la segunda con la **integral**, y el resultado más importante del cálculo es que una deshace la otra. Este capítulo no define nada con rigor (eso empieza en el capítulo 4): te enseña las dos preguntas con números, en el circuito que acompañará todo el libro, y te dice para qué te van a servir como programador. Al terminar sabrás calcular, con un bucle de Python, el ritmo de cambio y la acumulación de cualquier magnitud que tengas en una tabla o en una fórmula, y entenderás por qué los dos cálculos están unidos.

## El circuito de referencia

Todo el libro vuelve a un mismo circuito, para que los números se reconozcan de un capítulo a otro: una fuente de 5 V que carga un condensador de C = 100 µF a través de una resistencia de R = 10 kΩ. El producto τ = R·C = 10.000 Ω · 0,0001 F = 1 s es la **constante de tiempo**, y con ella la tensión del condensador, si estaba descargado, es

v(t) = 5·(1 − e^(−t)) V, con t en segundos.

No hace falta que entiendas todavía la e ni el exponente negativo: el capítulo 3 los explica desde cero. De momento basta con que Python sabe calcularlo (`math.exp(-t)` es e^(−t)) y con mirar los números:

```python
import math

TAU = 1.0       # s: 10 kΩ · 100 µF
V_FUENTE = 5.0  # V
C = 100e-6      # F


def v(t):
    """Tensión del condensador del RC de referencia, en voltios, t segundos después de conectarlo."""
    return V_FUENTE * (1 - math.exp(-t / TAU))


for t in (0, 0.5, 1, 2, 3, 5):
    print(f"t = {t:>3} s   v = {v(t):.4f} V")
```

```text
t =   0 s   v = 0.0000 V
t = 0.5 s   v = 1.9673 V
t =   1 s   v = 3.1606 V
t =   2 s   v = 4.3233 V
t =   3 s   v = 4.7511 V
t =   5 s   v = 4.9663 V
```

En el primer medio segundo sube casi 2 V; entre el segundo 3 y el 5, apenas 0,2 V. La tensión cambia a un ritmo que también cambia: eso es lo que hace interesante la primera pregunta.

![Dos gráficas, una encima de otra, con el tiempo de 0 a 5 segundos en el eje horizontal. Arriba, la tensión del condensador del RC de referencia, que sube desde 0 V curvándose hacia 5 V; en t = 1 s, donde vale 3,16 V, hay un punto azul y una recta azul que toca la curva solo en ese punto, la tangente, con pendiente 1,84 V/s. Abajo, la corriente de carga, que empieza en 0,5 mA y baja curvándose hacia cero; el área bajo esa curva entre t = 0 y t = 2 s está sombreada en azul y vale 0,432 mC, la carga que ha entrado en el condensador en esos dos segundos.](figures/01-rc-two-questions.svg "Las dos preguntas del cálculo en el RC de referencia: la pendiente de la tensión en un instante y el área bajo la corriente en un intervalo")

## La primera pregunta: cuánto cambia

Piensa en un coche. El cuentakilómetros dice cuánto has recorrido; el velocímetro, a qué ritmo lo estás recorriendo ahora mismo. Si en una hora has hecho 90 km, tu velocidad **media** ha sido 90 km/h, pero eso no dice a qué velocidad ibas al pasar por un radar: quizá estabas parado en un semáforo, quizá ibas a 120.

Con la tensión del condensador pasa igual. Entre t = 1 s y t = 2 s ha subido 4,3233 − 3,1606 = 1,1627 V en un segundo: un **ritmo medio** de 1,16 V/s. Pero dentro de ese segundo el ritmo no es constante, porque la curva se va aplanando. Para saber cómo de deprisa sube la tensión **justo en t = 1 s**, toma intervalos cada vez más cortos que empiecen ahí y mira hacia dónde van los ritmos medios. Si llamas h a la duración del intervalo:

```python
def ritmo_medio(f, t, h):
    """Cambio de f entre t y t + h, dividido entre lo que ha durado: unidades de f por segundo."""
    return (f(t + h) - f(t)) / h


for h in (1, 0.5, 0.1, 0.01, 0.001, 0.0001):
    print(f"h = {h:<7} ritmo medio = {ritmo_medio(v, 1.0, h):.6f} V/s")
```

```text
h = 1       ritmo medio = 1.162721 V/s
h = 0.5     ritmo medio = 1.447493 V/s
h = 0.1     ritmo medio = 1.750418 V/s
h = 0.01    ritmo medio = 1.830231 V/s
h = 0.001   ritmo medio = 1.838478 V/s
h = 0.0001  ritmo medio = 1.839305 V/s
```

Los números se acercan a un valor, 1,8394 V/s, y cada vez cambian menos. Ese valor al que tienden es el **ritmo instantáneo** de cambio, la **derivada** de v en t = 1 s. Aquí se puede calcular exactamente (el capítulo 6 enseña cómo), y sale 5·e^(−1):

```python
print(round(5 * math.exp(-1), 6))  # => 1.839397
```

Fíjate en lo que acaba de pasar. No has calculado el ritmo en un instante dividiendo «cero voltios entre cero segundos», que no tiene sentido: has calculado ritmos medios, que sí lo tienen, y has visto **a qué se acercan** cuando el intervalo se encoge. Esa idea de «a qué se acerca» se llama **límite**, es la base de todo el cálculo y la estudiarás en el capítulo 4. Con ella, el capítulo 5 define la derivada así:

f′(t) = lo que vale (f(t + h) − f(t))/h cuando h se acerca a 0.

Gráficamente, cada ritmo medio es la pendiente de la recta que une dos puntos de la curva, y la derivada es la pendiente de la recta **tangente**: la que toca la curva en un punto y sale en su misma dirección (la azul de la figura).

¿Y para qué sirve saber lo deprisa que sube la tensión? En un condensador, la corriente que entra es proporcional a ese ritmo: i = C·(ritmo de cambio de v). Es la ecuación que define un condensador (capítulo 13 de *Circuitos*), y dice que no circula corriente si la tensión no cambia. Con el ritmo que acabas de medir:

```python
derivada = ritmo_medio(v, 1.0, 1e-6)
print(round(C * derivada * 1000, 4), "mA")  # => 0.1839 mA
```

En t = 1 s entran 0,184 mA. Lo puedes comprobar con la ley de Ohm: la resistencia tiene 5 − 3,1606 = 1,8394 V entre sus extremos, y 1,8394 V / 10 kΩ = 0,184 mA. Las dos cuentas coinciden porque son la misma física vista desde los dos componentes.

## La segunda pregunta: cuánto se acumula

Ahora al revés. Supón que no sabes la tensión, sino solo la corriente que entra en el condensador, que es i(t) = 0,5·e^(−t) mA: 0,5 mA al cerrar el interruptor (los 5 V enteros caen en la resistencia) y cada vez menos. ¿Cuánta carga ha entrado en los dos primeros segundos?

Si la corriente fuera constante, sería corriente por tiempo: 0,5 mA durante 2 s son 1 mC (un miliculombio es un miliamperio durante un segundo). Pero no es constante. El truco es trocear el tiempo en intervalos tan cortos que, dentro de cada uno, la corriente **casi** no cambie: en cada trocito, la carga es aproximadamente corriente por duración, y la carga total es la suma de todos los trocitos.

```python
def corriente_ma(t):
    """Corriente de carga del RC de referencia, en mA."""
    return 0.5 * math.exp(-t / TAU)


def suma_trocitos(f, a, b, n):
    """Suma de f(t)·Δt en n trocitos iguales de a a b, tomando f en el centro de cada uno."""
    dt = (b - a) / n
    return sum(f(a + (k + 0.5) * dt) * dt for k in range(n))


for n in (4, 20, 200, 2000):
    print(f"{n:>5} trocitos: {suma_trocitos(corriente_ma, 0, 2, n):.7f} mC")
```

```text
    4 trocitos: 0.4278615 mC
   20 trocitos: 0.4321523 mC
  200 trocitos: 0.4323306 mC
 2000 trocitos: 0.4323323 mC
```

Otra vez una sucesión de números que se acerca a un valor, 0,43233 mC, cada vez con más cifras quietas. Ese valor al que tiende la suma cuando los trocitos se hacen infinitamente finos es la **integral** de la corriente entre 0 y 2 s, y se escribe

∫₀² i(t) dt

La ∫ es una S alargada, de «suma»; el dt recuerda los trocitos de tiempo que se suman, y los números de abajo y de arriba dicen desde dónde y hasta dónde. Cada producto i·Δt es el área de un rectángulo estrecho bajo la curva de la corriente, así que la integral es el **área bajo la curva** (la sombreada de la figura). El capítulo 10 la define con cuidado y el 13 enseña a calcularla con muchas menos evaluaciones que esta suma.

Hay una forma de comprobar el resultado sin sumar nada: la carga de un condensador es q = C·v, así que la carga que ha entrado en dos segundos es la que tiene en t = 2 s:

```python
print(round(C * v(2) * 1000, 7), "mC")  # => 0.4323324 mC
```

Coincide. Que coincida no es casualidad, y es la clave de este capítulo: lo explica la sección siguiente.

## Energía: la misma pregunta en una batería

La segunda pregunta aparece cada vez que algo se acumula a un ritmo que cambia. Una batería es el ejemplo de cada día: entrega una potencia p = v·i, en vatios (julios por segundo), y la energía que ha entregado es la acumulación de esa potencia en el tiempo. Si la tensión y la corriente fueran constantes, energía sería potencia por tiempo; como la tensión de una celda de litio baja mientras se descarga, hace falta sumar trocitos.

Para verlo con números, toma una celda de 2 Ah descargada a 1 A constante durante 2 horas, con una curva de tensión **de juguete** (una fórmula que se inventa aquí para tener la forma típica, no una medida): empieza en 4,2 V, cae un poco al principio, baja despacio durante casi toda la descarga y se desploma al final, hasta 3,0 V. El capítulo 14 trabaja la descarga con un modelo de celda más realista.

```python
def v_celda(t_h):
    """Tensión de juguete de una celda de litio descargada a 1 A, t_h horas después de empezar."""
    u = t_h / 2                     # fracción de la descarga (dura 2 h)
    return 4.2 - 0.25 * (1 - math.exp(-u / 0.05)) - 0.45 * u - 0.5 * u ** 12


I_DESCARGA = 1.0                    # A
for n in (4, 12, 1200):
    print(n, round(suma_trocitos(lambda t: v_celda(t) * I_DESCARGA, 0, 2, n), 3), "Wh")
```

```text
4 7.409 Wh
12 7.399 Wh
1200 7.398 Wh
```

Como el tiempo va en horas y la potencia en vatios, la energía sale en vatios-hora: unos 7,4 Wh, que son 7,4 · 3600 = 26.600 J. Las cifras de las etiquetas (2 Ah, 3,7 V nominales, 7,4 Wh) hacen la misma cuenta al revés: 3,7 V · 2 Ah = 7,4 Wh. La **tensión nominal** de la etiqueta es, en el fondo, la tensión media de la descarga, la que da la misma área si fuera constante. Con solo cuatro trocitos ya sale 7,41 Wh, porque la curva es casi recta durante casi todo el tiempo; el desplome del final pesa poco en el área.

![Gráfica de la tensión de juguete de una celda de litio frente al tiempo, de 0 a 2 horas, con el eje vertical de 0 a 4,5 V. La curva empieza en 4,2 V, baja rápido hasta unos 3,95 V, desciende casi en línea recta hasta 3,6 V a la hora y media y cae en picado hasta 3,0 V a las 2 horas. El área bajo la curva está sombreada en azul: con 1 A constante, es la energía entregada, 7,4 Wh. Una línea discontinua horizontal en 3,7 V, la tensión nominal, encierra un rectángulo de la misma área.](figures/01-battery-energy.svg "Energía de una descarga a corriente constante: el área bajo la tensión, por la corriente; la tensión nominal es la altura del rectángulo de la misma área")

## Las dos preguntas son una

Vuelve al condensador. Tienes dos curvas, la tensión (o la carga, q = C·v) y la corriente, y dos operaciones:

- Del ritmo de cambio de la **carga** sale la **corriente**: es la primera pregunta (derivar).
- De la acumulación de la **corriente** sale la **carga**: es la segunda (integrar).

Una operación va de la carga a la corriente y la otra vuelve. Compruébalo dando la vuelta completa con números: acumula la corriente hasta un instante t para obtener la carga, y después mide el ritmo al que cambia esa carga acumulada.

```python
def carga_acumulada(t):
    """Carga (mC) que ha entrado hasta t, sumando trocitos de la corriente."""
    return suma_trocitos(corriente_ma, 0, t, 4000)


h = 1e-3
for t in (0.5, 1.0, 2.0):
    ritmo = (carga_acumulada(t + h) - carga_acumulada(t - h)) / (2 * h)
    print(t, round(ritmo, 5), round(corriente_ma(t), 5))
```

```text
0.5 0.30327 0.30327
1.0 0.18394 0.18394
2.0 0.06767 0.06767
```

El ritmo de cambio de lo acumulado es lo que se iba acumulando. Aquí se ha usado un ritmo **centrado**, entre t − h y t + h, que se equivoca mucho menos que el de la sección anterior (el capítulo 5 explica por qué). Dicho con palabras: si la carga crece a razón de 0,18 mC por segundo en t = 1 s, es porque en t = 1 s entran 0,18 mA. Parece una obviedad, y lo es para el condensador; lo sorprendente es que vale para **cualquier** función continua, y que convierte el problema difícil de sumar infinitos trocitos en el problema mucho más sencillo de buscar una función cuya derivada sea la que te dan. Es el **teorema fundamental del cálculo**, del capítulo 11.

En la segunda mitad del siglo XVII, Newton y Leibniz lo descubrieron por separado, cada uno con su notación. De Newton viene la idea de ritmo de cambio (lo pensaba como velocidad de una magnitud que «fluye» en el tiempo); de Leibniz, la notación que se sigue usando: dy/dx para la derivada y ∫ para la integral. El libro usa las dos y el capítulo 5 explica cuándo conviene cada una.

## Por qué lo necesita un programador

Si escribes software y no calculas trayectorias de cohetes, ¿para qué quieres esto? Porque el cálculo está debajo de muchas cosas que usas como cajas negras:

- **Optimizar.** Buscar el parámetro que hace mínima una función de coste (el tamaño de una caché, la resistencia que saca la máxima potencia, la configuración más barata de una red) es buscar el punto donde la derivada vale cero: en una cima o en un valle, la curva no sube ni baja. Capítulo 7.
- **Entrenar modelos.** Una red neuronal aprende ajustando millones de pesos en la dirección en la que el error baja más deprisa: el **gradiente** (capítulo 22), que se calcula con la regla de la cadena aplicada de forma automática (*backpropagation*). En el capítulo 9 programarás la diferenciación automática que usan PyTorch y JAX, y en el 26 la usarás para ajustar un modelo a medidas con ruido.
- **Simular.** Las leyes de la física dicen cómo cambian las cosas (la tensión de un condensador, la velocidad de un motor, la temperatura de un disipador), no cómo son. Simular es ir acumulando esos cambios paso a paso: integrar. El capítulo 25 lo hace con el RC, y *Ecuaciones diferenciales* lo continúa.
- **Señales.** La transformada de Fourier, el corazón del procesado de señales y del audio, es una integral (capítulos 4 y 5 de *Señales y control*); el valor eficaz de una tensión, también (capítulo 14).
- **Métodos numéricos.** `math.sin`, `math.exp` y `math.sqrt` no hacen magia: son polinomios y sumas elegidos con cálculo (series de Taylor, capítulo 18), y en el capítulo 20 programarás los tuyos midiendo el error en la última cifra.
- **Leer y revisar.** Cuando un asistente de IA te propone una fórmula de amortiguación, un integrador o un descenso de gradiente, saber de dónde sale cada término es la diferencia entre revisarlo y creértelo.

Un ejemplo pequeño de la tercera: simular la carga del condensador sin conocer su fórmula, solo con la ley que dice cómo cambia. Por la ley de Ohm, la corriente es (5 − v)/R, y con i = C·(ritmo de v), el ritmo de v es (5 − v)/(R·C) = (5 − v)/τ. Si conoces v ahora, sabes cuánto sube en un paso corto Δt: aproximadamente su ritmo por Δt. Repite el paso:

```python
def simular(dt, t_final=1.0):
    """Carga del RC paso a paso (método de Euler): cada paso suma ritmo · dt."""
    tension = 0.0
    for _ in range(round(t_final / dt)):
        tension += (V_FUENTE - tension) / TAU * dt
    return tension


for dt in (0.1, 0.01, 0.001):
    print(dt, round(simular(dt), 4), round(simular(dt) - v(1), 4))
```

```text
0.1 3.2566 0.096
0.01 3.1698 0.0092
0.001 3.1615 0.0009
```

Con pasos de 1 ms, la simulación se equivoca en menos de un milivoltio en t = 1 s; y el error se divide entre diez cuando el paso se divide entre diez. Saber **por qué** pasa eso, y cómo conseguir que baje mucho más deprisa, es lo que separa una simulación fiable de una que da números bonitos: lo verás en el capítulo 25.

## Mapa del libro

El libro tiene cinco partes, y cada una se apoya en las anteriores:

![Diagrama de bloques del libro con cinco cajas. Arriba, la parte I, «Funciones y límites», capítulos 1 a 4. De ella salen dos flechas a dos cajas en paralelo: la parte II, «Derivadas», capítulos 5 a 9, que pregunta cuánto cambia, y la parte III, «Integrales», capítulos 10 a 16, que pregunta cuánto se acumula; una flecha de doble sentido entre las dos recuerda que una deshace la otra (teorema fundamental, capítulo 11). Las dos llevan a la parte IV, «Series y complejos», capítulos 17 a 20, y esta a la parte V, «Varias variables», capítulos 21 a 26, que extiende todo a funciones de varias variables y acaba con el ajuste de un modelo.](figures/01-book-map.svg "Las cinco partes del libro y de qué depende cada una")

- **I. Funciones y límites** (capítulos 1–4). El repaso de lo que hace falta de la ESO (capítulo 2), las funciones que más aparecen en ingeniería, la exponencial, el logaritmo y el seno (capítulo 3), y la idea de límite, que lo sostiene todo (capítulo 4).
- **II. Derivadas** (5–9). La primera pregunta, con sus reglas, sus usos (optimizar, aproximar, el método de Newton) y la diferenciación automática.
- **III. Integrales** (10–16). La segunda pregunta, el teorema fundamental, las técnicas para calcular integrales a mano, los métodos numéricos con su error medido y las aplicaciones: valor eficaz, energía, longitudes y volúmenes.
- **IV. Series y complejos** (17–20). Sumas infinitas, la aproximación de funciones con polinomios (Taylor), los números complejos y la fórmula de Euler, que está detrás de los fasores de *Circuitos*.
- **V. Varias variables** (21–26). Funciones que dependen de varias cosas a la vez, el gradiente y el descenso de gradiente, las integrales en el plano y el espacio, el cálculo vectorial y un primer vistazo a las ecuaciones diferenciales.

Hay cuatro capítulos de **proyecto** (9, 16, 20 y 26) en los que construyes algo de verdad sin ayuda: diferenciación automática, un integrador adaptativo, tu propia biblioteca matemática y el ajuste de un modelo. *Electromagnetismo y ondas* va después de este libro y usa sobre todo las partes II, III y V.

## Cómo leer este libro

Cada idea sigue el mismo orden: un problema real, unos números calculados en Python que enseñan lo que pasa, y después la notación y el razonamiento que lo explican. Los bloques de código son pequeños y se ejecutan en orden dentro de cada capítulo (un bloque puede usar lo que definió otro anterior); cuando una línea termina en `# => valor`, ese es el resultado exacto que imprime, comprobado con CPython 3.14 y 3.15. Solo se usa la biblioteca estándar: nada de NumPy ni de SymPy, para que cada cálculo esté a la vista.

Tres avisos sobre la forma de escribir:

- **Las fórmulas van en texto plano**: x² es x al cuadrado, √x la raíz, e^(−t) la exponencial de −t, ≈ «aproximadamente igual». En el texto, los decimales llevan coma (3,16 V); en el código, punto (`3.16`).
- **Teorema, definición, intuición y aproximación numérica no son lo mismo**, y el libro dice siempre cuál es cuál. Una tabla de números que se acercan a 1,8394 es una pista muy buena, no una demostración: el capítulo 4 enseña casos en los que la tabla engaña.
- **Los ordenadores no calculan con números reales**, sino con coma flotante, que tiene unas 16 cifras significativas (capítulo 3 de *Cómo funciona un ordenador*). Casi siempre da igual; cerca de un límite, no (capítulo 4).

## Con el ordenador: la energía que se pierde al cargar un condensador

Cargar el condensador de referencia de 0 a 5 V, ¿cuánta energía saca de la fuente y cuánta acaba guardada? Es una pregunta de acumulación, así que se responde sumando trocitos de potencia:

- La fuente entrega p = 5 V · i(t).
- La resistencia convierte en calor p = R·i(t)² (capítulo 4 de *Circuitos*).
- El condensador guarda la diferencia.

La corriente cae a la mitad cada 0,69 s, así que tras 20 constantes de tiempo es despreciable (e^(−20) ≈ 2·10⁻⁹): sumar hasta t = 20 s es sumar «hasta el final».

```python
def energias(r, c, n=20000):
    """Energía de la fuente, de la resistencia y lo que queda en el condensador, en mJ."""
    tau = r * c
    i = lambda t: V_FUENTE / r * math.exp(-t / tau)
    fuente = suma_trocitos(lambda t: V_FUENTE * i(t), 0, 20 * tau, n) * 1000
    resistencia = suma_trocitos(lambda t: r * i(t) ** 2, 0, 20 * tau, n) * 1000
    return fuente, resistencia, fuente - resistencia


fuente, resistencia, condensador = energias(10e3, 100e-6)
print(round(fuente, 4), round(resistencia, 4), round(condensador, 4))  # => 2.5 1.25 1.25
print(round(0.5 * C * V_FUENTE ** 2 * 1000, 4))  # => 1.25
print([round(e, 4) for e in energias(100.0, 100e-6)])  # => [2.5, 1.25, 1.25]
```

La fuente entrega 2,5 mJ; la resistencia se queda la mitad, y el condensador guarda la otra mitad, 1,25 mJ, que coincide con la energía de un condensador cargado, ½·C·V² (capítulo 13 de *Circuitos*; el capítulo 14 de este libro la deduce con una integral). Lo llamativo está en la última línea: con una resistencia cien veces más pequeña, la carga es cien veces más rápida, la corriente es cien veces mayor, y **la energía perdida es exactamente la misma**. No depende de R. Cargar un condensador desde cero con una fuente de tensión fija tira siempre la mitad de la energía, y ese es uno de los motivos por los que las bombas de carga y los circuitos de alimentación con condensadores conmutados pierden rendimiento (capítulo 16 de *Electrónica de potencia*). La suma de trocitos lo enseña; el capítulo 14 lo demuestra con una integral.

## Resumen

- El cálculo responde a dos preguntas: **cuánto cambia** algo en un instante (la **derivada**) y **cuánto se acumula** a lo largo de un intervalo (la **integral**).
- El ritmo instantáneo no se calcula dividiendo cero entre cero: es el valor al que se acercan los ritmos medios cuando el intervalo se encoge. Esa idea de «a qué se acerca» es el **límite** (capítulo 4).
- Gráficamente, la derivada es la pendiente de la **tangente** y la integral es el **área bajo la curva**.
- La integral es el valor al que tiende una suma de trocitos f(t)·Δt cuando se hacen infinitamente finos.
- En un condensador, la corriente es C por el ritmo de cambio de la tensión, y la carga es la acumulación de la corriente; en una batería, la energía es la acumulación de la potencia.
- Derivar e integrar son operaciones inversas: el ritmo de cambio de lo acumulado es lo que se acumulaba (**teorema fundamental**, capítulo 11).
- Detrás de optimizar, entrenar modelos, simular, procesar señales y calcular funciones matemáticas hay derivadas e integrales.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En la tabla de ritmos medios de la tensión en t = 1 s, todos los valores son menores que 1,8394 V/s. ¿Por qué? ¿Qué pasaría si tomaras el intervalo hacia atrás, de t − h a t?</summary>

La tensión se va aplanando: su ritmo de cambio es cada vez menor. Un intervalo de t a t + h mira un tramo en el que la curva sube **más despacio** que en t, así que su ritmo medio se queda por debajo del instantáneo. Hacia atrás pasa lo contrario: el tramo de t − h a t sube más deprisa que en t, y el ritmo medio se pasa por arriba.

```python
for h in (0.1, 0.01, 0.001):
    adelante = (v(1 + h) - v(1)) / h
    atras = (v(1) - v(1 - h)) / h
    print(h, round(adelante, 5), round(atras, 5), round((adelante + atras) / 2, 5))
```

```text
0.1 1.75042 1.93451 1.84246
0.01 1.83023 1.84862 1.83943
0.001 1.83848 1.84032 1.8394
```

Los dos se acercan a 1,8394, uno desde abajo y otro desde arriba, y su media (que es el ritmo centrado de la sección «Las dos preguntas son una») se acerca mucho antes, porque los dos errores casi se cancelan. El capítulo 5 explica cuánto se equivoca cada uno.
</details>

<details class="ej" markdown="1">
<summary>2. Un sensor registra la velocidad de un motor cada 0,1 s mientras arranca: 0, 120, 210, 275, 320, 350, 368, 378, 383, 386 y 387 rad/s. Estima cuántas vueltas ha dado en ese segundo y cuál era su aceleración (el ritmo de cambio de la velocidad) en t = 0,5 s.</summary>

El ángulo girado es la acumulación de la velocidad, y la aceleración, su ritmo de cambio. Con datos en una tabla no hay fórmula: se suman trocitos y se dividen diferencias. Para sumar, cada trocito de 0,1 s se toma con la media de sus dos extremos (un trapecio, capítulo 13), porque no hay medida en el centro.

```python
w = [0, 120, 210, 275, 320, 350, 368, 378, 383, 386, 387]   # rad/s, cada 0,1 s
DT = 0.1
angulo = sum((a + b) / 2 * DT for a, b in zip(w, w[1:]))
print(round(angulo, 1), round(angulo / (2 * math.pi), 1))  # => 298.4 47.5
print(round((w[6] - w[4]) / (2 * DT)))  # => 240
```

Unos 298 radianes, 47,5 vueltas. La aceleración en t = 0,5 s, con el ritmo centrado entre las muestras de 0,4 y 0,6 s, es de unos 240 rad/s². Con medidas reales, el ritmo de cambio es la parte delicada: el ruido del sensor se divide entre 2Δt, y si tomas Δt muy pequeño, la estimación se llena de ruido. Acumular, en cambio, promedia el ruido. Es una asimetría que verás muchas veces: integrar suaviza, derivar amplifica.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un servidor recibe peticiones a un ritmo que cambia a lo largo del día, r(t) = 200 + 150·sin(π·(t − 6)/12) peticiones por segundo, con t en horas (mínimo a las 0 h, máximo a las 12 h). ¿Cuántas peticiones recibe en un día? ¿Y entre las 9 y las 15 h?</summary>

El número de peticiones es la acumulación del ritmo. Como el ritmo va en peticiones por segundo y el tiempo en horas, cada trocito se multiplica por 3600 s/h:

```python
r = lambda t: 200 + 150 * math.sin(math.pi * (t - 6) / 12)
dia = suma_trocitos(lambda t: r(t) * 3600, 0, 24, 2400)
punta = suma_trocitos(lambda t: r(t) * 3600, 9, 15, 600)
print(round(dia), round(punta))  # => 17280000 7237026
print(round(punta / dia * 100, 1))  # => 41.9
```

En un día, 17,28 millones: exactamente 200 peticiones por segundo durante 86.400 s, porque la parte del seno sube y baja lo mismo y su acumulación en un día completo es cero. Entre las 9 y las 15 h llegan 7,24 millones, el 41,9 % del tráfico en una cuarta parte del día. Para dimensionar el servidor importa el **ritmo** máximo (350 por segundo a las 12); para el coste de una factura por petición o el tamaño de los registros, la **acumulación**. Son las dos preguntas del capítulo.
</details>
