# Por qué realimentar

Hasta aquí, el libro ha mirado los sistemas desde fuera: una entrada, una salida y una función de transferencia que dice cómo se relacionan. Esta parte da la vuelta al problema. Ahora la salida es lo que importa (una temperatura, una velocidad, una posición) y la entrada es lo que tienes a mano para moverla (una potencia, una tensión). La pregunta ya no es «¿qué sale si meto esto?», sino «¿qué tengo que meter para que salga esto otro?», y hacerlo bien aunque el sistema no sea exactamente el que crees.

Este capítulo plantea el problema con la **planta térmica de referencia** del libro: una resistencia que calienta un disipador. Verás por qué calcular la potencia en lazo abierto falla en cuanto cambia el aire o la fuente, qué gana la **realimentación** (medir y corregir), con qué fórmula se cuantifica la ganancia y qué cuesta: un lazo puede oscilar, no puede corregir más allá de lo que da el actuador y nunca es mejor que su sensor. La idea es la de Harold Black en el capítulo 15 de *Electrónica analógica*; aquí se aplica a una planta lenta con un actuador que se satura, y los capítulos siguientes la convierten en un método de diseño.

## La planta térmica de referencia

Para hablar de control con números hace falta una planta concreta. La de esta parte y de la siguiente es un horno de juguete que cabe en la mesa:

- Una **resistencia de potencia de 10 Ω en cápsula TO-220**, atornillada a un **disipador pequeño de aluminio** (unos 65 g).
- Alimentada a **12 V** a través de un **MOSFET IRLZ44N** en el lado bajo, el mismo de los capítulos 7 a 11 de *Electrónica de potencia*, gobernado por un **PWM lento** del ATmega328P. Con el MOSFET siempre encendido, la resistencia disipa 12²/10 = 14,4 W; el firmware limita el ciclo de trabajo al **70 %**, unos 10 W.
- Un **NTC de 10 kΩ** pegado al disipador, en el divisor ratiométrico del capítulo 16 de *Electrónica digital* (NTC arriba, 10 kΩ abajo, B = 3977 K), leído con el ADC.

El modelo con el que trabaja el libro es deliberadamente sencillo, y es un **modelo aproximado, no una medida**. El disipador y la resistencia forman una sola masa térmica de **capacidad C = 60 J/K** (65 g de aluminio a unos 0,9 J/(g·K)), que pierde calor hacia el aire a través de una **resistencia térmica total Rth = 5 K/W**, con el **ambiente a 25 °C**. Es el circuito RC térmico del capítulo 2 de *Electrónica de potencia*: la potencia hace de corriente, la temperatura de tensión. Su constante de tiempo es τ = Rth·C = 300 s. El NTC no sigue al disipador al instante: el pegamento y su propia masa le dan un retardo de primer orden de **τs = 15 s**.

```python
RTH, C_TH, TAU_S = 5.0, 60.0, 15.0     # K/W, J/K y s: el modelo de referencia
T_AMB, V_FUENTE, R_CARGA = 25.0, 12.0, 10.0
P_MAX = V_FUENTE**2 / R_CARGA           # con el MOSFET siempre encendido
P_LIM = 0.7 * P_MAX                     # el límite del firmware: 70 % del ciclo de trabajo

print(round(P_MAX, 1), round(P_LIM, 2), RTH * C_TH)  # => 14.4 10.08 300.0
print(round(T_AMB + RTH * P_LIM, 1))  # => 75.4
```

Con el límite del firmware, el disipador nunca pasa de unos 75 °C en régimen; la consigna máxima del libro es **60 °C**, que deja margen para corregir. En el lenguaje de la parte II, la función de transferencia de la potencia a la temperatura medida es el producto de los dos primeros órdenes (capítulo 8):

G(s) = 5 / ((300·s + 1)·(15·s + 1))  K/W

!!! nota "Seguridad"
    El disipador llega a 60 °C y la resistencia, por dentro, a bastante más: **no lo toques** mientras funciona ni justo después, apóyalo sobre algo que no se derrita y **no dejes la planta sin vigilar**. El límite del 70 % va en el firmware, pero un fallo del programa puede dejar el MOSFET encendido: la fuente de laboratorio, con el límite de corriente a 1,3 A, es la última barrera. Nada de este montaje usa la red de 230 V.

## El lazo abierto: calcular y confiar

La forma más directa de llevar el disipador a 50 °C es calcularlo. En régimen, toda la potencia sale por Rth, así que T = T_amb + Rth·P. Despejando, P = (50 − 25)/5 = 5 W, que es un ciclo de trabajo de 5/14,4:

```python
def temperatura_abierto(d, rth=RTH, t_amb=T_AMB, v=V_FUENTE):
    """Régimen permanente en lazo abierto con un ciclo de trabajo fijo d."""
    return t_amb + rth * d * v**2 / R_CARGA

d_50 = (50 - T_AMB) / (RTH * P_MAX)
print(round(d_50, 3), round(temperatura_abierto(d_50), 1))  # => 0.347 50.0
```

Un 34,7 % y listo. Es **control en lazo abierto**: el controlador decide la entrada a partir de un modelo y nunca mira la salida. Funciona exactamente tan bien como el modelo, y el modelo tiene tres números que en la mesa no son constantes:

- **Rth** depende del aire. Con el disipador en vertical y el aire quieto, 5 K/W; si alguien enciende un ventilador o abre una ventana, la convección forzada la baja con facilidad un 30 % (las curvas de Rth frente a la velocidad del aire de los fabricantes de disipadores caen deprisa en cuanto el aire se mueve).
- **El ambiente** cambia de la mañana a la tarde, o de invierno a verano.
- **La tensión de la fuente**: la potencia va con V², así que un 5 % menos de tensión (un adaptador que cae con la carga) es casi un 10 % menos de potencia.

Con el mismo 34,7 %:

```python
casos = [temperatura_abierto(d_50, rth=3.5), temperatura_abierto(d_50, t_amb=18),
         temperatura_abierto(d_50, v=11.4)]
print([round(t, 1) for t in casos])  # => [42.5, 43.0, 47.6]
```

Un ventilador: 42,5 °C. Un día fresco: 43 °C. La fuente un 5 % baja: 47,6 °C. El controlador no se entera de nada, porque no mira. Y eso con un modelo que, de partida, era exacto; en la mesa, los 5 K/W y los 60 J/K son estimaciones con un 20 % de incertidumbre (el capítulo 19 los mide).

El lazo abierto no es inútil. Es lo que haces con una tostadora (tiempo fijo, sin medir el pan), con un motor paso a paso (capítulo 25 de *Potencia*: cuentas los pasos y confías en no perder ninguno) y con la prealimentación del capítulo 25 de este libro, que usa un modelo para adelantarse a una perturbación conocida. Su límite es que cualquier cosa que el modelo no recoja llega entera a la salida.

## Cerrar el lazo

La alternativa es la que harías tú con un fogón: mirar la temperatura y corregir. Si está fría, más potencia; si se pasa, menos. Es la **realimentación** (*feedback*): la salida se mide, se compara con la **consigna** (lo que quieres, *setpoint*) y la diferencia, el **error** e = r − y, decide la entrada. El esquema es el de la figura, y es el mismo para todos los lazos de este libro:

![Diagrama de bloques del lazo de realimentación de la planta térmica. La consigna entra con signo más en un sumador; la temperatura medida entra en el mismo sumador con signo menos, y su salida es el error e. El error entra en el controlador, que es el ATmega, y su salida es la potencia P. La potencia entra en la planta térmica, la resistencia y el disipador con Rth de 5 K/W y C de 60 J/K. A la salida de la planta, un segundo sumador añade con signo más la perturbación (el ambiente, una corriente de aire); su salida es la temperatura T del disipador. T se reparte: sigue hacia la derecha como salida y baja por la rama de realimentación hasta el sensor, el NTC con el ADC y su retardo τs de 15 s, cuya salida, la temperatura medida, vuelve al primer sumador con signo menos.](figures/18-thermal-loop.svg "El lazo de la planta térmica: consigna, controlador, planta, perturbación y sensor")

Cinco piezas con nombre propio, que se repiten en cualquier lazo:

- La **planta**: lo que quieres controlar, con su dinámica. Aquí, el disipador.
- El **actuador**: lo que mueve la planta. Aquí, el MOSFET y la resistencia; su salida, la potencia, está limitada entre 0 y 10 W.
- El **sensor**: lo que mide la salida. Aquí, el NTC, el divisor y el ADC, con su retardo y su error.
- El **controlador**: la regla que convierte el error en una orden. Aquí, unas líneas de C en el ATmega.
- Las **perturbaciones**: todo lo que mueve la salida sin pasar por el actuador. El ambiente, el aire, la fuente.

La regla más sencilla que tiene sentido es la **proporcional**: P = Kp·e, más potencia cuanto más lejos estés. Kp tiene unidades (W/K: vatios por cada grado de error). ¿Dónde se queda la temperatura? En régimen, T = T_amb + Rth·P y P = Kp·(r − T). Despejando T:

T = (T_amb + Rth·Kp·r) / (1 + Rth·Kp)

```python
def temperatura_p(kp, ref=50.0, k=RTH, t_amb=T_AMB):
    """Régimen con P = kp·(ref − T), sin saturar: T = T_amb + k·kp·(ref − T)."""
    return (t_amb + k * kp * ref) / (1 + k * kp)

print([round(temperatura_p(kp), 2) for kp in (1, 5, 20)])  # => [45.83, 49.04, 49.75]
```

Con Kp = 1 W/K, 45,8 °C: un error de 4,2 K. Con 5 W/K, 49,0 °C. Con 20 W/K, 49,75 °C. No se llega nunca del todo, y la razón es lógica: para que la resistencia dé los 5 W que hacen falta, tiene que haber error, porque la potencia sale de él. Ese **error en régimen permanente** del control proporcional vale (r − T_amb)/(1 + Rth·Kp), y baja tanto como subas Kp. El capítulo 20 lo anula con un integrador; aquí lo importante es otra cosa.

## Lo que gana la realimentación: dividir por 1 + L

Repite las tres perturbaciones de antes, ahora con el lazo cerrado y Kp = 20 W/K. La fuente baja entra como una ganancia de la planta más pequeña (la misma orden da un 0,95² de la potencia):

```python
kp = 20
abierto = [42.5, 43.0, 47.6]
cerrado = [temperatura_p(kp, k=3.5), temperatura_p(kp, t_amb=18), temperatura_p(kp, k=5 * 0.95**2)]
print([round(t, 2) for t in cerrado])  # => [49.65, 49.68, 49.73]
print([round(50 - t, 2) for t in abierto], [round(49.75 - t, 2) for t in cerrado])  # => [7.5, 7.0, 2.4] [0.1, 0.07, 0.02]
```

En lazo abierto, el ventilador movía la temperatura 7,5 K; en lazo cerrado, una décima. El día fresco, 7 K frente a 7 centésimas; la fuente, 2,4 K frente a 2 centésimas. Es la fórmula de Black: el producto **L = Kp·Rth** (aquí, 100) es la **ganancia de lazo** en continua, lo que se amplifica una señal que da la vuelta entera, y todo lo que entra en el lazo después del controlador se divide por **1 + L**:

```python
L0 = kp * RTH
print(L0, round(7.0 / (1 + L0), 3))  # => 100.0 0.069
```

Los 7 K del ambiente, divididos por 101, dan las 7 centésimas. En el capítulo 15 de *Electrónica analógica* era la distorsión de un amplificador o la deriva de su ganancia; aquí es el aire. Es la misma cuenta, y por eso se le pone nombre a 1/(1 + L): la **función de sensibilidad**, S. Mide cuánto de una perturbación en la salida sobrevive al lazo. Su complemento, L/(1 + L), es la **función de transferencia en lazo cerrado** de la consigna a la salida, T (sin confundirla con la temperatura); con L = 100, vale 0,990, y de ahí que la temperatura se quede en el 99 % del camino de 25 a 50 °C. Siempre se cumple S + T = 1: lo que el lazo no rechaza, lo sigue.

Hay una segunda ganancia, más sutil. La ganancia de la planta, Rth, ha cambiado un 30 % con el ventilador, y la temperatura en lazo cerrado lo ha notado en una décima. La salida depende cada vez menos de la planta y cada vez más de la consigna y del sensor. Esto, en electrónica, es lo que permite hacer un amplificador preciso con un transistor impreciso; en control, es lo que permite gobernar con un modelo malo.

Todo esto, de momento, en continua. L depende de la frecuencia: a una perturbación lenta (el ambiente que cambia en horas) el lazo la ve con toda su ganancia, y a una rápida (un soplo de aire de unos segundos), con mucha menos, porque la planta y el sensor la atenúan y la retrasan. El capítulo 21 hace el análisis completo con L(jω); aquí basta ver qué pasa en el tiempo.

## Lo que cuesta: el lazo tiene dinámica

Si dividir por 1 + L es tan bueno, ¿por qué no poner Kp = 1000? Porque la planta y el sensor tardan. La orden que da el controlador ahora tiene efecto en la temperatura medida varias decenas de segundos después; mientras, el controlador sigue viendo error y sigue empujando. Cuando la medida por fin llega a la consigna, el disipador ya está por encima y aún llega calor de camino. Con más ganancia, más empuje y más se pasa.

Con la planta de dos polos, el lazo cerrado con un proporcional es un sistema de segundo orden, y su amortiguamiento se calcula a mano. El denominador de T es 1 + L(s), con L(s) = Kp·G(s):

(300·s + 1)·(15·s + 1) + 5·Kp = 4500·s² + 315·s + 1 + 5·Kp

y la sobreoscilación ante un escalón pequeño, la del segundo orden del capítulo 9:

```python
import math

def zeta_p(kp, k=RTH, t1=300.0, t2=TAU_S):
    """Amortiguamiento de t1·t2·s² + (t1 + t2)·s + 1 + k·kp."""
    return (t1 + t2) / (2 * math.sqrt(t1 * t2 * (1 + k * kp)))

def sobreoscilacion(z):
    """En %, para un segundo orden sin ceros (capítulo 9)."""
    return 100 * math.exp(-math.pi * z / math.sqrt(1 - z * z)) if z < 1 else 0.0

print([(kp, round(zeta_p(kp), 3), round(sobreoscilacion(zeta_p(kp)), 1)) for kp in (1, 5, 20, 100)])  # => [(1, 0.959, 0.0), (5, 0.46, 19.6), (20, 0.234, 47.0), (100, 0.105, 71.8)]
```

Con Kp = 1, ζ = 0,96: casi crítico, sin sobreoscilación. Con 5 W/K, un 20 %. Con 20, un 47 %; con 100, un 72 % y unos cuantos rebotes antes de asentarse. El error en régimen mejora con Kp, la dinámica empeora: es el compromiso central del control, y la mayor parte de lo que queda de esta parte es aprender a negociarlo. Con esta planta de dos polos, el lazo nunca llega a oscilar de forma mantenida (ζ baja pero no se anula); con el retardo que la planta real tiene y este modelo no (el capítulo 19 lo mide), sí, y el capítulo 21 explica cuándo.

## Lo que cuesta: el actuador se satura

Las cuentas anteriores suponen que el actuador da lo que se le pide. Con Kp = 20 W/K y el disipador frío, a 25 °C, el error es de 25 K y el controlador pide 500 W. La resistencia da como mucho 10: el actuador se **satura**, y mientras está saturado el lazo está, a efectos prácticos, abierto. Para verlo hay que simular en el tiempo, con el límite. El modelo de dos estados (el disipador y el sensor) se integra con pasos de Euler de 0,1 s, mucho más cortos que τs:

```python
def simular(control, t_fin=3000.0, dt=0.1, rth=RTH, t_amb=T_AMB, tau_s=TAU_S, cambio=None):
    """Planta térmica con el actuador limitado entre 0 y P_LIM. Devuelve (t, T, T medida, P)."""
    t_dis = t_sen = t_amb
    memoria = {}
    salida = []
    for n in range(round(t_fin / dt)):
        t = n * dt
        if cambio is not None and t >= cambio[0]:
            rth = cambio[1]                      # p. ej., se enciende un ventilador
        p = min(max(control(t_sen, memoria), 0.0), P_LIM)
        t_dis += dt * (p - (t_dis - t_amb) / rth) / C_TH
        t_sen += dt * (t_dis - t_sen) / tau_s
        salida.append((t + dt, t_dis, t_sen, p))
    return salida

def proporcional(kp, ref=50.0):
    return lambda medida, memoria: kp * (ref - medida)

res = {kp: simular(proporcional(kp)) for kp in (5, 20)}
print([(kp, round(max(x[1] for x in r), 2), round(max(x[2] for x in r), 2), round(r[-1][2], 2)) for kp, r in res.items()])  # => [(5, 49.87, 49.45, 49.04), (20, 50.91, 50.15, 49.75)]
```

Con Kp = 20 W/K, el lineal prometía un 47 % de sobreoscilación: unos 12 K de más en un escalón de 25 K. La simulación da un pico de solo 50,15 °C en la medida (50,91 °C en el disipador); con Kp = 5, ni siquiera llega a la consigna: se queda en 49,04 °C, el error de régimen de antes. La saturación lo ha cambiado todo: durante los primeros minutos la resistencia da sus 10 W al máximo, el disipador sube despacio (con τ = 300 s, a 0,17 K/s al principio), y el controlador solo sale de la saturación cuando el error baja de 10/20 = 0,5 K. La subida la ha decidido el actuador, no el controlador. Es otra lección general: en un escalón grande, la velocidad la pone el límite del actuador; la sintonía decide cómo se llega al final.

![Gráfica de la temperatura frente al tiempo, de 0 a 3000 s, con el eje vertical de 20 a 55 °C. Tres curvas parten de 25 °C. La de lazo abierto con un 34,7 % de ciclo de trabajo sube con forma exponencial hacia 50 °C; a los 1500 s se enciende un ventilador que baja Rth de 5 a 3,5 K/W y la curva cae hacia 42,5 °C. La de lazo cerrado con control proporcional de 20 W/K sube más deprisa al principio, en una recta casi, porque la potencia está saturada a 10 W, llega a la consigna hacia los 200 s, se pasa hasta 50,9 °C con un par de rizos, se queda en 49,75 °C y apenas se mueve cuando se enciende el ventilador: baja a 49,65 °C. Una línea discontinua marca la consigna de 50 °C.](figures/18-open-vs-closed.svg "Lazo abierto frente a lazo cerrado, con un ventilador que se enciende a los 1500 s")

La saturación tiene otra cara: el lazo es **asimétrico**. La resistencia puede calentar con 10 W, pero no puede enfriar; si el disipador se pasa, solo puede apagarse y esperar a que el aire se lleve el calor, con τ = 300 s. Cualquier sobreoscilación se corrige mucho más despacio de lo que se produjo. En el capítulo 20 verás que un integrador, mientras el actuador está saturado, sigue acumulando error y lo empeora (*windup*); el capítulo 24 lo cura.

## El control todo o nada

Antes del proporcional, el controlador más antiguo y más usado: **todo o nada** (*on-off*, *bang-bang*). El termostato de una casa, el de una nevera, el proyecto 18 de *Electrónica digital*: si la temperatura está por debajo de la consigna, potencia máxima; si está por encima, nada. Para que no conmute mil veces por segundo cuando la medida ronda la consigna, lleva **histéresis**: enciende por debajo de r − h y apaga por encima de r + h. Con h = 1 K, la del proyecto de *Digital*:

```python
def todo_o_nada(ref=50.0, h=1.0):
    def control(medida, memoria):
        if medida > ref + h:
            memoria["on"] = False
        elif medida < ref - h:
            memoria["on"] = True
        return P_LIM if memoria.get("on", True) else 0.0
    return control

def ciclo(r, desde=2500.0):
    """Extremos de T, de la medida y periodo, una vez asentado."""
    cola = [x for x in r if x[0] > desde]
    encendidos = [b[0] for a, b in zip(cola, cola[1:]) if a[3] == 0 and b[3] > 0]
    return (round(min(x[1] for x in cola), 2), round(max(x[1] for x in cola), 2),
            round(min(x[2] for x in cola), 2), round(max(x[2] for x in cola), 2),
            round(encendidos[-1] - encendidos[-2]))

print(ciclo(simular(todo_o_nada(), t_fin=4000)))  # => (47.88, 52.13, 48.69, 51.31, 101)
```

La medida oscila entre 48,7 y 51,3 °C: más de la histéresis, porque el sensor llega tarde a los dos umbrales y, mientras tanto, la potencia sigue como estaba. El disipador, que es lo que importa, oscila más aún. Y nadie lo ve si solo mira la medida.

![Gráfica de dos curvas frente al tiempo, de 2500 a 2800 s, con el control todo o nada y una histéresis de 1 K alrededor de 50 °C. La temperatura del disipador oscila con forma de diente de sierra suavizado entre unos 47,9 y 52,1 °C; la temperatura medida por el NTC oscila con menos amplitud, entre unos 48,7 y 51,3 °C, y retrasada. Dos líneas discontinuas marcan los umbrales de 49 y 51 °C. Debajo, una franja indica cuándo la potencia está a 10 W y cuándo a 0, con un periodo de unos 100 s.](figures/18-on-off-cycle.svg "Todo o nada con histéresis: la medida se pasa de los umbrales y el disipador, aún más")

El todo o nada tiene virtudes reales: no hay nada que sintonizar, el actuador trabaja siempre en sus extremos (sin pérdidas de conmutación lenta, si es un relé) y la temperatura media es razonable. Para una nevera, perfecto. Su precio es una **oscilación permanente** cuya amplitud no decides tú: la deciden la histéresis, la velocidad de la planta y, sobre todo, el retardo del sensor. Un horno de reflujo o una incubadora necesitan algo mejor, y eso empieza con el proporcional.

## Lo que cuesta: el lazo es tan bueno como su sensor

La realimentación divide por 1 + L lo que entra **después** del controlador. Lo que entra en la medida, no: el lazo trabaja para que la *medida* valga la consigna. Si el sensor dice 1 K de menos, el lazo deja el disipador 1 K por encima y lo hace con toda precisión. El NTC del capítulo 16 de *Digital* tiene una tolerancia del ±5 % en su resistencia a 25 °C. ¿Cuántos grados son a 50 °C? Con la ecuación beta, un factor 1,05 en la resistencia equivale a un cambio de temperatura de ln(1,05)/(B/T²):

```python
B_NTC = 3977.0

def r_ntc(t, r25=10e3, b=B_NTC):
    """Ecuación beta (Circuitos, proyecto 12)."""
    return r25 * math.exp(b * (1 / (t + 273.15) - 1 / 298.15))

def t_ntc(r, r25=10e3, b=B_NTC):
    """La inversa: temperatura en °C a partir de la resistencia."""
    return 1 / (1 / 298.15 + math.log(r / r25) / b) - 273.15

print(round(t_ntc(r_ntc(50.0) * 1.05) - 50, 2))  # => -1.28
```

Un NTC un 5 % «alto» lee 1,28 K de menos a 50 °C, y el lazo deja el disipador 1,28 K por encima, con Kp = 1 o con Kp = 1000. Lo mismo vale para el ruido del ADC: el lazo lo trata como si fuera real y mueve el actuador para corregirlo. Cuanta más ganancia, más se ve el ruido del sensor en la potencia. La realimentación hace la salida insensible a la planta y **dependiente del sensor**: por eso el dinero de un buen lazo de control se gasta en el sensor, y por eso el capítulo 27 calibra el NTC antes de sintonizar nada.

## Más allá de la temperatura

Todo lo anterior vale igual para el motor de referencia, el de los capítulos 9 a 11 de *Potencia*. En lazo abierto, con una tensión fija, la velocidad depende de la carga: la caída en R crece con la corriente y el par de carga la frena. Con un encoder que mida la velocidad y un controlador que suba la tensión cuando la velocidad baja, la carga se divide por 1 + L. Cambian las escalas (la constante mecánica es de 14 ms, no de 300 s) y los límites (el puente H da ±12 V, y la reductora no admite más de 0,54 A de forma continua), pero las preguntas son las mismas: cuánta ganancia, cuánto retardo, qué se satura, qué mide el sensor. El capítulo 19 identifica el motor igual que la planta térmica, y el 28 cierra su lazo.

La misma estructura está, además, en sitios que ya conoces. El amplificador operacional con realimentación negativa del capítulo 15 de *Electrónica analógica*, con L = Aβ. El buck del capítulo 19 de *Potencia*, con un amplificador de error y una red de compensación. El PLL que genera el reloj de un microcontrolador. Lo que cambia es la planta; el lazo, el análisis y sus límites son los de esta parte.

## En la mesa

Monta la planta térmica: la resistencia de 10 Ω en TO-220, de una potencia nominal (con disipador) de 20 W o más según su hoja de datos, o una de chasis de aluminio de 10 Ω, atornillada con pasta térmica al disipador, el IRLZ44N en el lado bajo con una resistencia de 100 Ω en serie con la puerta y 100 kΩ de puerta a masa, y el diodo 1N4007 en antiparalelo con la resistencia (su inductancia es pequeña, pero los cables no). El NTC, pegado al disipador con una gota de pasta térmica y un trozo de cinta de aluminio encima, a unos centímetros de la resistencia, y su divisor con 10 kΩ hacia A0. El PWM, con el Timer1 a 1 Hz o con un contador en el bucle principal: la planta tarda cientos de segundos, así que un PWM lento basta y no hay pérdidas de conmutación que preocupen. Fuente de 12 V con el límite en 1,3 A.

Programa el todo o nada con h = 1 K y consigna 50 °C (el firmware del proyecto 18 de *Digital* sirve casi tal cual, con la carga sustituida por el MOSFET y la salida limitada al 70 % con el PWM lento) y que imprima por la UART, cada segundo, la temperatura y el estado. Con un termopar del multímetro sujeto con cinta al disipador, junto al NTC, mide también la temperatura «real».

Los valores esperados, de la simulación del modelo (no son medidas):

| Medida | Esperado | Margen razonable |
|---|---|---|
| Medida del NTC, mínimo y máximo | 48,7 y 51,3 °C | ±0,5 K |
| Periodo de la oscilación | unos 100 s | de 70 a 140 s |
| Disipador (termopar), extremos | 47,9 y 52,1 °C | ±1 K |

El periodo y la amplitud dependen de Rth, C y τs, que en tu montaje no serán exactamente los del modelo: si salen un 30 % distintos, el modelo es aproximado, no que el montaje esté mal. El capítulo 19 los medirá.

## Avería

El mismo montaje, otro día: la oscilación de la medida es parecida, de 48,3 a 51,7 °C, pero el periodo ha pasado de 100 a unos 210 s, y el termopar en el disipador marca extremos de 45,7 y 54,3 °C. El firmware y la consigna no han cambiado.

<details class="ej" markdown="1">
<summary>¿Qué ha pasado?</summary>

El sensor va más lento: un periodo mucho más largo con una oscilación de la medida casi igual, pero con el disipador oscilando más del doble, es la firma de un retardo mayor en la rama de medida. Lo más probable es que el NTC se haya despegado del disipador (la cinta se ha levantado con el calor, o la pasta se ha secado) y ahora siga a la temperatura a través de una capa de aire. Con τs = 60 s en lugar de 15:

```python
print(ciclo(simular(todo_o_nada(), t_fin=6000, tau_s=60.0), desde=4000.0))  # => (45.69, 54.34, 48.3, 51.72, 208)
```

La medida apenas cambia porque es la propia medida la que dispara los umbrales; lo que cambia es cuánto tiempo pasa la potencia en el estado equivocado. El controlador no puede saberlo: solo ve el NTC. Pega bien el sensor, y como regla general, en cualquier lazo, mide la salida lo más cerca y lo más deprisa que puedas: el retardo del sensor es retardo del lazo.
</details>

## Resumen

- En **lazo abierto**, el controlador calcula la entrada con un modelo y no mira la salida: todo lo que el modelo no recoge (aire, ambiente, fuente) llega entero. En la planta térmica, un ventilador baja la temperatura de 50 a 42,5 °C.
- En **lazo cerrado**, se mide la salida, se compara con la consigna y el error decide la entrada. Las piezas: planta, actuador, sensor, controlador y perturbaciones.
- La **ganancia de lazo** L divide por **1 + L** las perturbaciones y los cambios de la planta (la **sensibilidad** S = 1/(1 + L)); la salida sigue a la consigna con T = L/(1 + L), y S + T = 1. Con Kp = 20 W/K, L = 100 y el ventilador mueve la temperatura una décima.
- El **control proporcional** deja un error en régimen de (r − T_amb)/(1 + L): la potencia sale del error.
- Más ganancia es menos error y peor dinámica: con la planta térmica, la sobreoscilación lineal pasa del 0 % con Kp = 1 al 47 % con Kp = 20.
- El **actuador se satura**: en un escalón grande, la velocidad la decide su límite, y mientras está saturado, el lazo está abierto. La planta térmica, además, no puede enfriar.
- El **todo o nada** con histéresis oscila siempre, con una amplitud mayor que la histéresis por el retardo del sensor.
- El lazo es **tan bueno como su sensor**: un NTC un 5 % alto deja el disipador 1,28 K por encima, con cualquier ganancia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con control proporcional y Kp = 5 W/K, ¿cuánto se mueve la temperatura de régimen si se enciende el ventilador (Rth de 5 a 3,5 K/W)? ¿Y cuánto se movería con Kp = 50? Compáralo con los 7,5 K del lazo abierto.</summary>

Con la fórmula de régimen:

```python
print(round(temperatura_p(5) - temperatura_p(5, k=3.5), 2), round(temperatura_p(50) - temperatura_p(50, k=3.5), 3))  # => 0.39 0.042
```

Con Kp = 5, 0,39 K: L pasa de 25 a 17,5 y el error, de 25/26 a 25/18,5. Con Kp = 50, 0,042 K. El cambio se divide aproximadamente por 1 + L, como en la fórmula de Black: 7,5 K entre 26 serían 0,29 K y entre 251, 0,03 K; no coincide exactamente porque el ventilador no es una perturbación aditiva pequeña, sino un cambio de la ganancia de la propia planta (un 30 %), y la fórmula exacta es la de régimen. La idea se mantiene: diez veces más ganancia, diez veces menos efecto.
</details>

<details class="ej" markdown="1">
<summary>2. Con el control todo o nada, ¿qué pasa con la amplitud y el periodo de la oscilación del disipador si reduces la histéresis de 1 K a 0,2 K? ¿Se puede hacer la oscilación tan pequeña como quieras bajando h?</summary>

```python
print(ciclo(simular(todo_o_nada(h=0.2), t_fin=4000)))  # => (48.95, 51.06, 49.6, 50.4, 50)
```

El periodo baja de 101 a 50 s y la medida oscila entre 49,6 y 50,4 °C, cerca de los umbrales de 49,8 y 50,2. Pero el disipador sigue oscilando 2,1 K de pico a pico (antes, 4,25 K): la histéresis se ha dividido por cinco y la oscilación del disipador, solo por dos. El motivo: aunque el umbral fuera cero, el sensor tarda en ver el cambio, y durante ese tiempo la potencia sigue en el estado anterior. Con h = 0 el lazo oscilaría igualmente, a la frecuencia que fijan la planta y el retardo, y con el actuador conmutando cada vez más deprisa (lo que en un relé es desgaste). La amplitud mínima la pone el retardo del sensor, no la histéresis; para reducirla hay que acelerar el sensor o pasar a un controlador continuo.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te propone, para que tu horno de reflujo «no se quede corto», subir la ganancia proporcional de 5 a 500 W/K, porque «así el error se divide por 2500». ¿Qué le contestas?</summary>

Que el error en régimen, efectivamente, baja de casi 1 K a una centésima, pero eso es lo único que mejora. Con 500 W/K, cualquier error de más de 0,02 K satura el actuador: el controlador se comporta como un todo o nada sin histéresis, con la oscilación que fijen la planta y el retardo del sensor. El ruido del ADC (un escalón son unos 0,1 K en esa zona del NTC) se convierte en saltos de toda la potencia. Y el modelo lineal da ζ ≈ 0,05: aun sin saturar, rebotaría durante mucho tiempo. Para un error en régimen nulo sin pagar todo eso, lo que hace falta es una acción integral (capítulo 20), sintonizada con criterio (capítulo 22), no más ganancia proporcional.
</details>
