# Qué es una ecuación diferencial

En el capítulo 25 de *Cálculo* viste la idea con el RC de referencia: la ley del condensador no dice cuánto vale la tensión en cada instante, sino **cómo cambia**, y encontrar la tensión a partir de esa ley es resolver una ecuación diferencial. Allí la resolviste de tres maneras (leyendo el campo de pendientes, separando variables y con el método de Euler) y viste los primeros avisos: una ecuación con dos soluciones desde el mismo punto, un paso demasiado grande que hace explotar la simulación, un método de orden 2 que gana por mucho al de orden 1. Este libro parte de ahí.

Las leyes que gobiernan casi todo lo que diseña un ingeniero tienen esa misma forma. Un disipador se enfría más deprisa cuanto más caliente está; una batería se vacía al ritmo que le pide la carga; una población crece en proporción a los individuos que ya hay. En este capítulo vas a escribir esas cuatro leyes, a clasificarlas (orden, linealidad, si dependen del tiempo), a comprobar con números qué significa que una función sea **solución** y a ver por qué, en cuanto el modelo se parece a la realidad, casi nunca hay fórmula y hay que simular. Al final tienes el mapa del libro.

## Cuatro leyes del cambio

### El RC

El RC de referencia (R = 10 kΩ, C = 100 µF, τ = R·C = 1 s, fuente de 5 V) cumple C·dv/dt = (5 − v)/R, es decir:

```text
dv/dt = (5 − v)/τ
```

La corriente que carga el condensador es proporcional a lo que le falta para llegar a la fuente (capítulo 14 de *Circuitos*). La solución que empieza descargado es v(t) = 5·(1 − e^(−t/τ)), y ya la comprobaste en *Cálculo*.

### Un disipador que se enfría

La planta térmica de referencia (capítulo 18 de *Señales y control*) es una resistencia de 10 Ω atornillada a un disipador de aluminio. En su primera aproximación, el disipador y la resistencia son una sola masa térmica de C = 60 J/K que pierde calor hacia el aire a través de una resistencia térmica Rth = 5 K/W, con el ambiente a 25 °C. Es el circuito térmico del capítulo 2 de *Electrónica de potencia*: la potencia hace de corriente y la temperatura de tensión. El balance de energía dice que el calor que entra por segundo (la potencia P de la resistencia) menos el que sale hacia el aire, (T − 25)/Rth, es lo que se queda calentando la masa, C·dT/dt:

```text
C·dT/dt = P − (T − 25)/Rth        ⟹        dT/dt = (P·Rth − (T − 25))/τ,   τ = Rth·C = 300 s
```

Con la resistencia apagada (P = 0) es la **ley del enfriamiento de Newton**: el ritmo al que se enfría un cuerpo es proporcional a la diferencia de temperatura con el ambiente. Con P constante, la temperatura se va hacia 25 + P·Rth: con 10 W, a 75 °C.

Fíjate en que es la misma ecuación que la del RC con otros nombres: 25 °C hace de masa, P·Rth de tensión de la fuente y 300 s de constante de tiempo. Dos sistemas físicos que no se parecen en nada se describen con la misma ecuación, y todo lo que aprendas de una vale para la otra. Esto pasa continuamente, y es una de las razones de estudiar las ecuaciones en sí mismas.

### Una batería con una carga de potencia constante

Una celda 18650 de iones de litio de 3,35 Ah alimenta un convertidor que entrega una potencia constante: una lámpara LED, un router, la placa de un sensor. Un convertidor que mantiene su salida pide a la batería la misma **potencia**, no la misma corriente: cuando la tensión de la celda baja, la corriente sube. Con el modelo de celda del capítulo 23 de *Electrónica de potencia* (el mismo que usaste en el capítulo 14 de *Cálculo*: una tabla de tensión en vacío E según el estado de carga s, entre 0 y 1, y una resistencia interna R = 60 mΩ), la potencia en bornes es (E(s) − R·i)·i, y la corriente que hace falta para que valga P sale de una ecuación de segundo grado:

```text
R·i² − E(s)·i + P = 0        ⟹        i(s) = (E(s) − √(E(s)² − 4·R·P)) / (2·R)
```

(La otra raíz, con el signo +, pide una corriente enorme, casi toda perdida en la resistencia interna: no es la que elige un convertidor que arranca desde corriente cero.) El estado de carga baja al ritmo de la corriente, dividida por la capacidad en culombios:

```text
ds/dt = −i(s) / (3600·Q),   Q = 3,35 Ah
```

Esta ecuación no tiene la forma tan limpia de las dos anteriores: la derecha es una función de s sacada de una tabla y de una raíz cuadrada.

### Una población

Una colonia de bacterias en un medio con comida de sobra se reproduce por división: cada bacteria se divide en dos al cabo de un tiempo, así que el número de divisiones por minuto es proporcional al número de bacterias. Si N es el tamaño de la población y r la tasa de crecimiento por individuo:

```text
dN/dt = r·N
```

La solución es N(t) = N0·e^(r·t), el crecimiento exponencial del capítulo 3 de *Cálculo*: cada intervalo de ln 2/r se duplica. En un medio rico, *E. coli* se duplica en unos 20 minutos, el dato de libro de texto; con ese ritmo, una sola bacteria daría unos 69.000 millones en doce horas (36 duplicaciones: 2³⁶). No pasa porque la comida y el espacio se acaban, y el modelo hay que corregirlo: el capítulo 4 lo hace con la ecuación logística, en la que el crecimiento se frena al acercarse a la capacidad del medio. La misma ecuación sirve para cualquier cosa que crezca en proporción a lo que ya hay: el dinero con interés compuesto, los usuarios de un servicio que se recomienda boca a boca en sus primeras semanas, o un gusano informático que infecta máquinas desde las que ya tiene.

## El vocabulario

Las cuatro leyes son **ecuaciones diferenciales ordinarias** (EDO): la incógnita es una función de una sola variable, el tiempo, y en la ecuación aparecen sus derivadas. Las de una función de varias variables con derivadas parciales, como la del calor en una barra, son **ecuaciones en derivadas parciales** (EDP), y tienen su propia parte al final del libro. Tres propiedades deciden cómo se resuelve cada una.

**Orden.** Es el de la derivada más alta. Las cuatro son de **primer orden**. El RLC del capítulo 16 de *Circuitos* es de segundo orden si se escribe para la tensión del condensador sola, L·C·v″ + R·C·v′ + v = V, y el péndulo, θ″ = −(g/L)·sen θ, también. Una ecuación de orden n siempre se puede escribir como un sistema de n ecuaciones de primer orden (el RLC con la corriente y la tensión, como en el capítulo 23 de *Álgebra lineal*), y así es como las resuelven todos los programas; el capítulo 6 lo hace en general.

**Linealidad.** Una ecuación es **lineal** si la incógnita y sus derivadas aparecen solo multiplicadas por funciones del tiempo y sumadas, sin elevarse a potencias, multiplicarse entre sí ni meterse dentro de otras funciones. En primer orden, la forma general es

```text
y′ = a(t)·y + b(t)
```

con a y b funciones cualesquiera del tiempo. Si b = 0 es **homogénea**. El RC y el disipador son lineales (con a constante); la población exponencial también. La batería no: i(s) es una función no lineal de s (una tabla y una raíz cuadrada). El péndulo tampoco, por el sen θ. La diferencia importa muchísimo: las lineales se resuelven con una receta general (capítulo 3) y cumplen el **principio de superposición**, que dice que la respuesta a la suma de dos entradas es la suma de las respuestas; las no lineales no tienen ni receta ni superposición, y pueden hacer cosas que las lineales no hacen nunca, como explotar en un tiempo finito (capítulo 2) o tener varios equilibrios (capítulo 4).

**Autonomía.** Una ecuación y′ = f(t, y) es **autónoma** si f no depende de t de forma explícita: la ley es la misma a las tres de la tarde que a las cinco. Las cuatro lo son mientras la fuente, la potencia de la resistencia o la de la carga sean constantes. El RC alimentado con una senoide, dv/dt = (5·sen(ω·t) − v)/τ, ya no lo es, ni el disipador de un motor que trabaja a ratos. En una autónoma, si y(t) es solución, y(t − t0) también: la ley no sabe qué hora es, así que retrasar el experimento retrasa el resultado sin cambiarlo.

Con una tabla y unas cuantas comprobaciones numéricas se ve todo. La autonomía se comprueba evaluando la derecha en dos instantes distintos con el mismo estado; la linealidad, mirando si f(t, y1 + y2) − f(t, 0) es la suma de f(t, y1) − f(t, 0) y f(t, y2) − f(t, 0), que es lo que significa que y entre en f solo multiplicada por algo:

```python
import math

TAU_RC, VS = 1.0, 5.0                   # s, V: el RC de referencia
C_TERMICA, RTH, T_AMB = 60.0, 5.0, 25.0  # J/K, K/W, °C: la planta térmica


def rc(t, v):
    return (VS - v) / TAU_RC


def disipador(t, temperatura, potencia=10.0):
    return (potencia - (temperatura - T_AMB) / RTH) / C_TERMICA


def rc_senoidal(t, v):
    return (VS * math.sin(2 * math.pi * t) - v) / TAU_RC


def pendulo(t, theta):
    return -9.81 * math.sin(theta)       # θ″ en función de θ, con L = 1 m


def autonoma(f):
    return all(f(0.0, y) == f(0.37, y) for y in (0.0, 1.5, 40.0))


def lineal(f, t=0.37):
    def sin_constante(y):
        return f(t, y) - f(t, 0.0)
    return all(abs(sin_constante(a + b) - sin_constante(a) - sin_constante(b)) < 1e-12
               for a, b in ((0.5, 1.25), (2.0, -0.75)))


for nombre, f in (("RC", rc), ("disipador", disipador), ("RC senoidal", rc_senoidal),
                  ("péndulo", pendulo)):
    print(f"{nombre:12} autónoma: {autonoma(f)!s:5}  lineal: {lineal(f)}")
```

```text
RC           autónoma: True   lineal: True
disipador    autónoma: True   lineal: True
RC senoidal  autónoma: False  lineal: True
péndulo      autónoma: True   lineal: False
```

Una prueba con unos pocos números no demuestra nada (una función podría ser lineal en esos puntos por casualidad), pero en cuanto falla, la propiedad es falsa. Para demostrarla hay que mirar la fórmula: en el disipador, f(t, T) = (P + 25/Rth)/C − T/(Rth·C), que es una constante más T multiplicada por una constante.

## Qué es una solución

**Definición.** Una **solución** de y′ = f(t, y) en un intervalo I es una función y(t) derivable en I que cumple y′(t) = f(t, y(t)) para todo t de I. Un **problema de valor inicial** añade una **condición inicial** y(t0) = y0, con t0 en I.

Una solución es una función, no un número, y se comprueba como cualquier identidad: se evalúan los dos lados en muchos puntos. Para el disipador que se enfría desde 75 °C con la resistencia apagada, una candidata es T(t) = 25 + 50·e^(−t/300). La derivada se aproxima con la diferencia centrada de *Cálculo* (capítulo 5), cuyo error es del orden de h²:

```python
def derivada(g, t, h=1e-3):
    return (g(t + h) - g(t - h)) / (2 * h)


def residuo(g, f, instantes):
    """Máximo de |g′(t) − f(t, g(t))|: cero (salvo redondeo) si g es solución."""
    return max(abs(derivada(g, t) - f(t, g(t))) for t in instantes)


enfriar = lambda t, temperatura: disipador(t, temperatura, potencia=0.0)
candidata = lambda t: T_AMB + 50 * math.exp(-t / 300)
recta = lambda t: 75 - t / 6                    # baja a 50/300 K/s, la pendiente inicial
instantes = [0.0, 60.0, 300.0, 900.0]
print(residuo(candidata, enfriar, instantes) < 1e-9)  # => True
print(round(residuo(recta, enfriar, instantes[:3]), 4))  # => 0.1667
print(candidata(0.0))  # => 75.0
```

La exponencial cumple la ecuación en todos los instantes probados, con un residuo del tamaño del redondeo. La recta, que arranca con la pendiente correcta, se equivoca enseguida: a los 300 s ha llegado a 25 °C y sigue bajando a 1/6 K/s, cuando la ecuación pide que a temperatura ambiente el disipador deje de enfriarse (más allá sería aún peor: a los 900 s la recta está a −75 °C). Arrancar bien no basta: una solución tiene que cumplir la ley **en todo momento**.

### Muchas soluciones, una condición inicial

T(t) = 25 + 50·e^(−t/300) no es la única solución del enfriamiento. Cualquier T(t) = 25 + A·e^(−t/300), con A una constante, también lo es: su derivada es −A·e^(−t/300)/300, y −(T − 25)/300 da lo mismo. Hay una **familia** de soluciones con un parámetro libre, y la condición inicial lo fija: T(0) = 75 da A = 50. Es lo que esperas de una ecuación de primer orden: la ley dice cómo cambia el estado, pero no de dónde parte. En una de orden n hacen falta n condiciones: el RLC necesita la tensión y la corriente iniciales.

![Gráfica de la temperatura del disipador frente al tiempo, de 0 a 1500 s, con el eje vertical de 0 a 110 °C, para la planta térmica con 10 W. Cuatro soluciones de la misma ecuación, con una leyenda, parten de distintas temperaturas iniciales y se acercan a 75 °C, el equilibrio 25 + P·Rth: en azul, la que empieza a 25 °C sube con forma exponencial; en negro, la que empieza a 50 °C sube más despacio; en amarillo, la que empieza a 100 °C baja; y la recta horizontal discontinua de 75 °C es la solución que ya empieza en equilibrio. A los 300 s (una constante de tiempo) cada curva ha recorrido el 63 % de su distancia al equilibrio. Ninguna cruza a otra.](figures/01-ode-heatsink-family.svg "Una ley y muchas soluciones: la condición inicial elige la curva")

La figura enseña la familia del disipador con la resistencia encendida a 10 W: T(t) = 75 + (T0 − 75)·e^(−t/300). Dos propiedades que se ven en el dibujo y que el capítulo 2 demostrará: las curvas **no se cruzan** (si dos soluciones coincidieran en un instante, como la ley solo mira el estado actual, coincidirían para siempre) y por cada punto pasa exactamente una. Que esto sea cierto no es gratis: hace falta una condición sobre f que el capítulo 2 explica, y hay ecuaciones razonables que no la cumplen.

### El intervalo importa

La definición habla de un intervalo, y no es un formalismo. La ecuación y′ = y² con y(0) = 1 tiene la solución y(t) = 1/(1 − t): su derivada es 1/(1 − t)², que es y². Pero solo vale para t < 1: en t = 1 la solución se va a infinito, y no hay forma de continuarla. La ecuación parece inocente (la derecha es un polinomio), y aun así la solución deja de existir en un tiempo finito. Con números:

```python
explota = lambda t: 1 / (1 - t)
print(residuo(explota, lambda t, y: y * y, [0.0, 0.5, 0.8]) < 1e-3)  # => True
print([round(explota(t)) for t in (0.9, 0.99, 0.999)])  # => [10, 100, 1000]
```

El capítulo 2 vuelve sobre esto: es lo que puede pasar cuando el crecimiento es más rápido que proporcional. Las ecuaciones lineales nunca lo hacen.

## Por qué casi nunca hay fórmula

Las dos primeras leyes tienen solución con fórmula porque son lineales con coeficientes constantes; el capítulo 3 da la receta para cualquier lineal de primer orden. Pero en cuanto el modelo se acerca a la realidad, la fórmula desaparece, por tres razones que conviene distinguir.

**La ley sale de una tabla.** La tensión en vacío de la celda es una tabla medida (capítulo 23 de *Electrónica de potencia*), no una fórmula. No hay nada que integrar a mano.

**La primitiva existe, pero no se puede despejar.** Toda ecuación autónoma de primer orden, y′ = f(y), se puede separar: dt = dy/f(y), así que el tiempo que tarda la solución en ir de y0 a y es la integral de 1/f entre esos valores. Es una fórmula para t en función de y, no para y en función de t, y casi nunca se puede invertir. Si el disipador pierde calor también por radiación, con un término proporcional a T⁴ − Ta⁴ (en kelvin), la integral de 1/f lleva logaritmos y arcotangentes de T mezclados, y despejar T es imposible.

**No hay primitiva elemental.** La ecuación y′ = t² + y² parece más sencilla que la de la batería, y no se puede resolver con primitivas de funciones elementales: Joseph Liouville lo demostró en 1841. Sus soluciones se escriben con funciones especiales (las de Bessel), lo que es una forma de decir que hay que calcularlas numéricamente de todos modos.

Y sin embargo, en los tres casos la ley dice en cada instante cómo cambia el estado, y eso es lo único que necesita el método de Euler del capítulo 25 de *Cálculo*: avanzar un paso h siguiendo la pendiente, y_(k+1) = y_k + h·f(t_k, y_k). Es lento (orden 1), y la Parte IV del libro construye métodos mucho mejores, pero ya sirve para lo que sigue.

```python
def euler(f, t0, y0, h, pasos):
    """Lista de puntos (t, y) del método de Euler (capítulo 25 de Cálculo)."""
    puntos = [(t0, y0)]
    t, y = t0, y0
    for k in range(pasos):
        y = y + h * f(t, y)
        t = t0 + (k + 1) * h
        puntos.append((t, y))
    return puntos


final = euler(enfriar, 0.0, 75.0, 10.0, 90)[-1]
print(final[0], round(final[1], 3), round(candidata(900.0), 3))  # => 900.0 27.365 27.489
```

Con pasos de 10 s, Euler llega a los 900 s con 27,37 °C frente a los 27,49 °C de la fórmula: Euler se adelanta un poco (en un enfriamiento usa siempre la pendiente del principio del paso, que es la más empinada, y se enfría de más), pero con un paso treinta veces menor que τ el error es de doce centésimas de grado.

## Con el ordenador: cuánto dura la batería

¿Cuánto aguanta la celda de 3,35 Ah dando 5 W a la lámpara, hasta que la tensión en bornes baja de los 2,5 V del corte? La cuenta de etiqueta es capacidad por tensión nominal entre potencia: 3,35·3,6/5 ≈ 2,41 h. Pero la tensión no es constante, la corriente sube al final y una parte de la energía se queda en la resistencia interna. La ecuación de la batería lo tiene todo en cuenta, y Euler la resuelve sin fórmula:

```python
SOC = (0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1)
OCV = (2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20)
Q_AH, R_INT, CORTE, POTENCIA = 3.35, 0.06, 2.5, 5.0


def tension_vacio(s):
    for k in range(len(SOC) - 1):
        if s <= SOC[k + 1]:
            u = (s - SOC[k]) / (SOC[k + 1] - SOC[k])
            return OCV[k] + u * (OCV[k + 1] - OCV[k])
    return OCV[-1]


def corriente(s):
    e = tension_vacio(s)
    return (e - math.sqrt(e * e - 4 * R_INT * POTENCIA)) / (2 * R_INT)


def bateria(t, s):
    return -corriente(s) / (3600 * Q_AH)


def autonomia(h):
    """Horas hasta que la tensión en bornes baja del corte, con pasos de Euler de h segundos."""
    t, s = 0.0, 1.0
    while tension_vacio(s) - R_INT * corriente(s) >= CORTE:
        s = s + h * bateria(t, s)
        t = t + h
    return t / 3600


print([round(autonomia(h), 3) for h in (60.0, 10.0, 1.0)])  # => [2.45, 2.433, 2.433]
print(round(corriente(1.0), 3), round(corriente(0.05), 3))  # => 1.211 1.559
```

Con pasos de un minuto, Euler da 2,45 h; con 10 s y con 1 s, 2,433 h: el resultado ya no cambia al afinar el paso, que es la forma práctica de saber que la simulación ha convergido (el capítulo 5 lo convierte en un método, la extrapolación de Richardson). La corriente sube de 1,21 A con la celda llena a 1,56 A cuando le queda un 5 %: a potencia constante, la celda se vacía cada vez más deprisa.

![Dos gráficas, una encima de otra, de la descarga de una celda de iones de litio de 3,35 Ah con una carga de 5 W constantes, frente al tiempo de 0 a 2,5 horas. Arriba, la tensión en bornes, de 2,4 a 4,3 V: empieza en 4,13 V, baja casi en línea recta hasta unos 3,4 V hacia las 2,2 horas y cae en vertical hasta el corte de 2,5 V, marcado con una línea discontinua, a las 2,43 horas. Abajo, la corriente, de 1 a 2,2 A: empieza en 1,21 A, sube despacio hasta unos 1,5 A a las 2,3 horas y al final se dispara hasta 2 A, a la vez que se desploma la tensión.](figures/01-ode-battery-power.svg "A potencia constante, la corriente sube cuando baja la tensión, y la celda se vacía cada vez más deprisa")

El resultado, 2,43 h, se parece mucho a la cuenta de etiqueta, y no por casualidad: la tensión media en bornes durante la descarga sale de unos 3,66 V, muy cerca de los 3,6 V nominales, y la energía que llega a la lámpara, 5 W por 2,43 h, unos 12,2 Wh, es casi la de la etiqueta, 12,1 Wh. Pero la simulación da además lo que la cuenta no puede dar: la corriente de pico que tiene que aguantar el convertidor, la tensión en cada instante para el indicador de batería y lo que pasa si la potencia cambia con el tiempo (una lámpara que se atenúa, un router que transmite a ráfagas), que sería cambiar una línea. Es el patrón de todo el libro: escribir la ley, comprobarla con números y simularla.

## Mapa del libro

El libro tiene cinco partes:

![Diagrama de bloques del libro con cinco cajas. Arriba, «I. Primer orden», capítulos 1 a 5. De ella bajan dos flechas a dos cajas en paralelo: «II. Segundo orden», capítulos 6 a 9, oscilaciones y Laplace, a la izquierda, y «III. Sistemas», capítulos 10 a 14, plano de fases, a la derecha; una flecha va de la II a la III, porque una ecuación de segundo orden es un sistema de dos de primer orden. Las dos llevan a «IV. Métodos numéricos», capítulos 15 a 19, paso adaptativo y rigidez, debajo, y de ella baja una flecha a «V. Derivadas parciales», capítulos 20 a 24, calor, ondas y problemas de contorno, abajo del todo.](figures/01-ode-book-map.svg "Las cinco partes del libro y de qué depende cada una")

- **I. Primer orden** (capítulos 1–5). 1 Qué es una ecuación diferencial; 2 Campos de pendientes, existencia y unicidad; 3 Separables y lineales de primer orden; 4 Ecuaciones autónomas y estabilidad; 5 **Proyecto:** una biblioteca de Runge-Kutta.
- **II. Segundo orden y oscilaciones** (6–9). 6 Ecuaciones de segundo orden con coeficientes constantes; 7 Oscilaciones forzadas y resonancia; 8 La transformada de Laplace para resolver ecuaciones; 9 Convolución y respuesta al impulso.
- **III. Sistemas de ecuaciones** (10–14). 10 Sistemas lineales y el plano de fases; 11 Sistemas no lineales y linealización; 12 Ciclos límite y osciladores; 13 Depredadores, presas y epidemias; 14 **Proyecto:** una herramienta de retratos de fase.
- **IV. Métodos numéricos de verdad** (15–19). 15 Paso adaptativo; 16 Ecuaciones rígidas; 17 Métodos que conservan la energía; 18 Caos; 19 **Proyecto:** un integrador para ecuaciones rígidas.
- **V. Ecuaciones en derivadas parciales** (20–24). 20 La ecuación del calor; 21 Diferencias finitas para la ecuación del calor; 22 Ondas, Laplace y las tres familias de EDP; 23 Problemas de contorno; 24 **Proyecto final:** simulación térmica de una placa.

Los capítulos 5, 14, 19 y 24 son **proyectos**: construyes algo completo sin ayuda, con unas pruebas que te dicen cuándo está terminado. Después de este libro viene *Probabilidad y procesos aleatorios*, y *Electromagnetismo y ondas*, que ya existe, usa a fondo la Parte V.

## Cómo leer este libro

Cada idea sigue el orden de *Cálculo* y *Álgebra lineal*: un problema real (un circuito, un disipador, un motor, un péndulo, una población), unos números calculados en Python que enseñan lo que pasa, y después la notación y el razonamiento. Se distingue siempre entre lo que es un **teorema** (cierto con sus hipótesis, que se dicen), una **definición**, una **intuición** y un **resultado numérico** (cierto para esos números, con el error que se mida). Los métodos numéricos llevan su orden medido, no solo prometido, y su coste contado en **evaluaciones de f**, que es lo que de verdad cuesta cuando f es un circuito de mil nudos.

Sobre el código: solo usa la biblioteca estándar de Python (probado con CPython 3.14 y 3.15), y cada capítulo programa a la vista lo que usa, aunque lo copie de un capítulo anterior. Los bloques de un capítulo se ejecutan en orden, como un solo programa. Las salidas anotadas con `# =>` están comprobadas; cuando una cifra depende del último bit de la coma flotante (capítulo 3 de *Cómo funciona un ordenador* y capítulo 8 de *Álgebra lineal*), se redondea antes de imprimirla o se compara con una tolerancia. Cuando una biblioteca como SciPy lo haría en una línea, se dice en una nota, con su salida real, para que sepas qué hay detrás.

## Resumen

- Una **ecuación diferencial ordinaria** relaciona una función de una variable con sus derivadas. El RC, el disipador (enfriamiento de Newton), la batería a potencia constante y la población exponencial son de **primer orden**.
- Es **lineal** si la incógnita y sus derivadas solo aparecen multiplicadas por funciones del tiempo y sumadas: y′ = a(t)·y + b(t). Las lineales cumplen la **superposición** y tienen receta general; las no lineales, no.
- Es **autónoma** si la derecha no depende del tiempo de forma explícita; entonces una solución retrasada sigue siendo solución.
- Una **solución** es una función que cumple la ecuación en todo un intervalo; se comprueba evaluando el residuo y′ − f(t, y) en muchos puntos. Hay una familia de soluciones y la **condición inicial** elige una.
- Una solución puede dejar de existir en un tiempo finito: y′ = y² desde y(0) = 1 explota en t = 1.
- Casi nunca hay fórmula: la ley sale de una tabla, la primitiva no se puede despejar o no existe en funciones elementales (y′ = t² + y², Liouville). Pero la ley dice cómo cambia el estado, y con eso se simula.
- Afinar el paso hasta que el resultado no cambie es la comprobación práctica de una simulación: la batería de 3,35 Ah a 5 W dura 2,43 h.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Clasifica por orden, linealidad y autonomía: (a) y′ = −2·y + sen t; (b) y′ = y·(1 − y); (c) y″ + t·y = 0; (d) y′ = e^(−y); (e) el disipador con una potencia que se enciende y se apaga cada minuto.</summary>

(a) Primer orden, lineal (a(t) = −2, b(t) = sen t) y no autónoma: la derecha cambia con t aunque y no cambie. (b) Primer orden, no lineal por el y² escondido, autónoma: es la logística del capítulo 4. (c) Segundo orden, lineal (el coeficiente t multiplica a y, y eso está permitido: lo que no se permite es y² o sen y) y no autónoma. Es la ecuación de Airy, que aparece en óptica y en mecánica cuántica. (d) Primer orden, no lineal (y dentro de una exponencial) y autónoma. (e) Primer orden y lineal en T, pero no autónoma, porque P(t) depende del tiempo: es lineal no homogénea con un término b(t) a trozos, y el capítulo 3 la resuelve.

Con las funciones de prueba del capítulo:

```python
for nombre, f in (("(a)", lambda t, y: -2 * y + math.sin(t)), ("(b)", lambda t, y: y * (1 - y)),
                  ("(d)", lambda t, y: math.exp(-y))):
    print(nombre, autonoma(f), lineal(f))
```

```text
(a) False True
(b) True False
(d) True False
```

La (c) no cabe en la prueba porque es de segundo orden: habría que escribirla como sistema de dos ecuaciones.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba con el residuo que T(t) = 75 − 50·e^(−t/300) es la solución del disipador que se calienta con 10 W desde 25 °C. ¿Cuánto tarda en llegar a 70 °C? ¿Y si la potencia fuera de 12 W?</summary>

Con 10 W, el equilibrio es 25 + 10·5 = 75 °C y la familia es 75 + A·e^(−t/300); con T(0) = 25, A = −50. Para llegar a 70 °C, 50·e^(−t/300) = 5, t = 300·ln 10 ≈ 691 s: once minutos y medio. Con 12 W el equilibrio sube a 85 °C, y la solución es 85 − 60·e^(−t/300); llega a 70 °C cuando 60·e^(−t/300) = 15, t = 300·ln 4 ≈ 416 s.

```python
calentar = lambda t: 75 - 50 * math.exp(-t / 300)
print(residuo(calentar, disipador, [0.0, 100.0, 1000.0]) < 1e-9)  # => True
print(round(300 * math.log(10)), round(300 * math.log(4)))  # => 691 416
```

Fíjate en que el tiempo hasta 70 °C no es proporcional a la potencia: con un 20 % más de potencia se tarda un 40 % menos, porque 70 °C está muy cerca del equilibrio de 10 W (donde la subida se hace lentísima) y lejos del de 12 W.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: el convertidor de la lámpara no es perfecto. Su rendimiento es del 90 %, así que pide a la batería 5/0,9 W. ¿Cuánto dura ahora? ¿Y si además la lámpara se atenúa a 3 W cuando la tensión en bornes baja de 3,3 V, para alargar la autonomía?</summary>

Solo cambia la potencia que ve la batería. Para la atenuación, la potencia depende del estado de carga a través de la tensión en bornes, y lo más sencillo es elegirla con la tensión en vacío y la corriente del paso anterior; como cambia en un solo punto de la descarga, basta con un paso pequeño:

```python
def autonomia_con(potencia_de, h=1.0):
    t, s, p = 0.0, 1.0, potencia_de(4.2)
    while True:
        e = tension_vacio(s)
        i = (e - math.sqrt(e * e - 4 * R_INT * p)) / (2 * R_INT)
        v = e - R_INT * i
        if v < CORTE:
            return t / 3600
        p = potencia_de(v)
        s, t = s - h * i / (3600 * Q_AH), t + h


print(round(autonomia_con(lambda v: 5.0 / 0.9), 3))  # => 2.183
print(round(autonomia_con(lambda v: (5.0 if v >= 3.3 else 3.0) / 0.9), 3))  # => 2.274
```

Con el rendimiento real, la autonomía baja a 2,18 h: el 10 % de potencia de más le cuesta un 10 % de tiempo. La atenuación gana unos cinco minutos y medio, poco, porque por debajo de 3,3 V a la celda le queda muy poca carga (la tabla cae en vertical al final). Si el objetivo es alargar la autonomía de verdad, hay que atenuar antes; el modelo te deja probar cualquier política en segundos, y eso es lo que hace un ingeniero de producto antes de fijar el umbral en el firmware.
</details>
