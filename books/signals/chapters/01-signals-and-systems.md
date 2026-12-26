# Qué es una señal y qué es un sistema

En los libros anteriores de la serie has medido tensiones, filtrado ruido con un RC, leído un sensor con el ADC del ATmega y movido un motor con un puente H. Cada uno de esos problemas se resolvió con sus propias cuentas: el divisor con la ley de Ohm, el filtro con impedancias complejas, el motor con su modelo eléctrico y mecánico. Este libro da un paso atrás y mira lo que tienen en común. En todos hay algo que cambia con el tiempo (una tensión, una temperatura, una velocidad) y algo que lo transforma en otra cosa que también cambia con el tiempo. Lo primero es una **señal**; lo segundo, un **sistema**.

Parece una forma pomposa de decir lo obvio, pero tiene una consecuencia práctica enorme: si un sistema cumple dos propiedades concretas, la **linealidad** y la **invariancia en el tiempo**, todo lo que hace se puede predecir a partir de una sola medida, y las herramientas de este libro (Fourier, Laplace, la transformada Z, la teoría del control) funcionan con él. Si no las cumple, esas herramientas fallan de formas que conviene reconocer. Al terminar este capítulo sabrás describir las señales básicas que usa todo el libro, comprobar con un programa si un sistema es lineal, invariante, causal y estable, y escribir el mismo RC como ecuación diferencial y como un bucle de dos líneas que podría correr en un microcontrolador.

## Una señal es una función del tiempo

Una **señal** es una magnitud que varía con el tiempo y lleva información: la tensión de un micrófono, la temperatura del disipador del horno de juguete que controlarás en la parte V, la velocidad del motor de referencia, la corriente por una bobina. Matemáticamente, es una función: a cada instante t le corresponde un valor x(t).

Hay dos maneras de definir esa función, y el libro usa las dos:

- En una señal de **tiempo continuo**, x(t) existe en cada instante, por pequeño que sea el intervalo entre dos de ellos. Las tensiones de un circuito, las temperaturas y las velocidades son así. Se escriben con paréntesis: x(t).
- En una señal de **tiempo discreto**, solo hay valores en instantes separados, casi siempre a intervalos iguales: x[0], x[1], x[2]… Es lo que tiene un microcontrolador después de leer el ADC cada milisegundo. Se escriben con corchetes, x[n], donde n es el número de muestra. Si las muestras se toman cada T segundos, x[n] = x(n·T), y fs = 1/T es la **frecuencia de muestreo**.

Ortogonal a eso está la amplitud. Una señal **analógica** puede tomar cualquier valor dentro de su rango; una **digital** solo valores de un conjunto finito, como los 1024 códigos del ADC de 10 bits del ATmega (capítulo 16 de *Electrónica digital*). Lo que sale de un ADC es discreto en el tiempo **y** en la amplitud; la parte III del libro estudia qué se pierde en cada una de esas dos operaciones (el muestreo en el capítulo 12, la cuantificación en el 16).

En Python, una señal continua es una función de t, y una discreta, una lista:

```python
import math

def ntc(t):
    """Tensión de un divisor con NTC que se calienta: de 2,5 V hacia 1,8 V con τ = 300 s."""
    return 1.8 + 0.7 * math.exp(-t / 300)

def adc(v, vref=5.0):
    """Código del ADC de 10 bits del ATmega (sin errores de offset ni de ganancia)."""
    return max(0, min(1023, int(v * 1024 / vref)))

T = 60.0                                     # una muestra por minuto
muestras = [adc(ntc(n * T)) for n in range(6)]
print([round(ntc(n * T), 3) for n in range(6)])  # => [2.5, 2.373, 2.269, 2.184, 2.115, 2.058]
print(muestras)  # => [512, 486, 464, 447, 433, 421]
```

La función `ntc` es la señal continua (un modelo: la temperatura sube y la tensión del divisor baja con una exponencial, como verás en el capítulo 19); la lista `muestras` es lo que ve el firmware. Entre la una y la otra se han perdido dos cosas: lo que pasó entre dos minutos y los milivoltios por debajo de un escalón de 4,88 mV. Que eso importe o no depende de lo deprisa que cambie la señal y de lo fino que haya que medirla, y responder a esa pregunta con números es buena parte de este libro.

## Las señales básicas

Igual que en un laboratorio se prueba un circuito con unas pocas formas de onda de un generador, el análisis de sistemas usa un puñado de señales sencillas. No porque las señales reales se parezcan a ellas, sino porque la respuesta a cada una cuenta algo concreto del sistema:

![Seis gráficas pequeñas de señales frente al tiempo, en dos columnas, con el instante 0 marcado en el eje horizontal. Escalón u(t): vale 0 antes de t = 0 y 1 después. Impulso: un pulso rectangular estrecho que empieza en 0, de ancho Δ y altura 1/Δ, con una flecha que indica que Δ tiende a cero. Rampa r(t) = t·u(t): 0 antes de t = 0 y una recta que sube después. Exponencial e^(−t/τ)·u(t): salta a 1 en t = 0 y cae suavemente hacia cero. Senoide A·sin(2πft + φ): una onda que oscila alrededor de cero, ya desplazada en t = 0. Cuadrada o PWM con D = 0,3: pulsos que valen 1 durante el 30 % de cada periodo y 0 el resto.](figures/01-basic-signals.svg "Las señales básicas del libro")

- **El escalón**, u(t), vale 0 antes de t = 0 y 1 desde ahí. Es lo que hace un interruptor al cerrarse, una consigna que cambia de 25 a 60 °C o un motor que recibe de golpe su tensión. La **respuesta al escalón** de un sistema es la medida más fácil de hacer en la mesa, y la base de la identificación de plantas del capítulo 19.
- **El impulso**, δ(t), es un golpe infinitamente breve. Como un instante no dura nada, se define como el límite de un pulso de ancho Δ y altura 1/Δ cuando Δ tiende a cero: lo que se mantiene es el **área**, que vale 1. Una pelota que rebota en una raqueta, una descarga electrostática o un martillazo a una viga se parecen a un impulso. Su respuesta, la **respuesta al impulso** h(t), es la protagonista del capítulo 3.
- **La rampa**, r(t) = t·u(t), crece a ritmo constante. Es una consigna que sube a tantos grados por minuto (capítulo 25) o la posición de un motor que gira a velocidad constante.
- **La exponencial**, e^(−t/τ)·u(t), es la forma natural de casi todo lo que se descarga, se enfría o se asienta: el condensador del capítulo 14 de *Circuitos* o el horno al apagarse.
- **La senoide**, A·sin(2πft + φ), es la única forma que un sistema lineal no deforma, como viste en el capítulo 19 de *Circuitos*; los capítulos 4 y 5 descompondrán cualquier señal en senoides.
- **La cuadrada** y su generalización, el **PWM** con ciclo de trabajo D, son lo que sale de un pin del ATmega (capítulo 14 de *Electrónica digital*) y lo que gobierna el puente H del motor y el MOSFET del horno.

En código, para el resto del capítulo:

```python
def escalon(t):
    return 1.0 if t >= 0 else 0.0

def rampa(t):
    return t if t >= 0 else 0.0

def pulso(t, ancho):
    """Aproximación del impulso: área 1 sea cual sea el ancho."""
    return 1 / ancho if 0 <= t < ancho else 0.0

def senoide(t, f, amplitud=1.0, fase=0.0):
    return amplitud * math.sin(2 * math.pi * f * t + fase)

def pwm(t, f, d, amplitud=5.0):
    return amplitud if (t * f) % 1 < d else 0.0

def integral(x, t0, t1, pasos=100_000):
    """Regla del punto medio: el área bajo x(t) entre t0 y t1."""
    h = (t1 - t0) / pasos
    return sum(x(t0 + (k + 0.5) * h) for k in range(pasos)) * h

print(round(integral(lambda t: pulso(t, 1e-3), -1e-3, 3e-3), 6))  # => 1.0
print(round(integral(lambda t: pulso(t, 1e-5), -1e-3, 3e-3), 6))  # => 1.0
print(round(integral(lambda t: pwm(t, 1000, 0.25), 0, 1e-3) / 1e-3, 6))  # => 1.25
```

El pulso tiene área 1 tanto si dura un milisegundo como diez microsegundos: eso es lo que lo convierte en una buena aproximación del impulso cuando es mucho más corto que todo lo que pasa en el sistema. La última línea es la media de un periodo de PWM con D = 0,25: 1,25 V, el 25 % de 5 V. La media, el valor eficaz y la potencia de una señal son el tema del capítulo 2.

## Operaciones con señales

Casi todo lo que se hace con una señal se reduce a unas pocas operaciones con su eje de tiempo o con sus valores, y conviene tenerlas claras porque aparecen en todas las definiciones del libro:

- **Retrasar**: x(t − t₀) es la misma señal llegando t₀ segundos más tarde. El signo engaña: restar en el argumento desplaza la gráfica **hacia la derecha**. Lo que valía x(0) en t = 0 ahora pasa en t = t₀.
- **Escalar el tiempo**: x(2t) es la señal reproducida al doble de velocidad (la mitad de duración, el doble de frecuencia); x(t/2), a la mitad.
- **Invertir el tiempo**: x(−t) es la señal reflejada alrededor de t = 0, reproducida hacia atrás. Parece una rareza, pero es el primer paso de la convolución del capítulo 3.
- **Escalar la amplitud y sumar**: a·x(t) + b·y(t), muestra a muestra o instante a instante.
- **Multiplicar dos señales**: x(t)·y(t). Un PWM aplicado a una carga es la tensión de alimentación multiplicada por una cuadrada de 0 y 1; el muestreo es la señal multiplicada por un tren de impulsos (capítulo 12).

En Python, las tres primeras son funciones que devuelven funciones:

```python
def retrasar(x, t0):
    return lambda t: x(t - t0)

def acelerar(x, k):
    return lambda t: x(k * t)

def invertir(x):
    return lambda t: x(-t)

e = lambda t: math.exp(-t) * escalon(t)          # exponencial con τ = 1
r = retrasar(e, 2)
print(r(1.9), round(r(2.0), 3), round(r(3.0), 3))  # => 0.0 1.0 0.368
print(round(acelerar(e, 2)(1), 3), invertir(e)(1), round(invertir(e)(-1), 3))  # => 0.135 0.0 0.368
```

La exponencial retrasada 2 s vale 0 hasta t = 2 y salta a 1 justo ahí. Acelerada al doble, en t = 1 ya ha caído lo que la original caía en t = 2 (e^(−2) = 0,135). Invertida, vale 0 para t positivos y lo que valía la original en t = 1 aparece en t = −1.

Dos clasificaciones más, que saldrán una y otra vez. Una señal es **periódica** si se repite, x(t + T) = x(t), con periodo T: la senoide y el PWM lo son; el escalón y la exponencial, no. Y una señal es **causal** si vale cero antes de t = 0, como el escalón, la rampa o la exponencial con su u(t): describe algo que empieza en un momento dado, que es lo que pasa con todo lo que se enciende en la mesa.

## Qué es un sistema

Un **sistema** es cualquier cosa que recibe una señal de entrada x y produce una señal de salida y. Se dibuja como una caja con una flecha que entra y otra que sale, y lo de dentro puede ser un circuito, una máquina, un trozo de código o una mezcla:

![Diagrama de bloques con cuatro sistemas, uno por fila, cada uno con una flecha de entrada a la izquierda y una de salida a la derecha. Primero, el RC de referencia de 1 kΩ y 100 nF: entra la tensión del generador y sale la tensión del condensador. Segundo, el motor con su puente H, del capítulo 9 de Potencia: entra la tensión media del PWM y sale la velocidad. Tercero, el horno de juguete, una resistencia con su disipador: entra la potencia en vatios y sale la temperatura medida. Cuarto, una media móvil programada en el ATmega: entran las muestras x[n] del ADC y salen las muestras y[n].](figures/01-systems.svg "Cuatro sistemas del libro: dos circuitos, una máquina térmica y un trozo de código")

Los cuatro son sistemas del libro:

- El **RC de referencia** (1 kΩ y 100 nF, τ = 100 µs, corte en 1592 Hz: el mismo paso bajo del capítulo 23 de *Circuitos*) transforma la tensión del generador en la del condensador. Es el sistema de prueba de toda la parte I.
- El **motor de referencia** de *Electrónica de potencia* transforma la tensión media que le da el puente H en una velocidad, con una dinámica eléctrica (la bobina) y otra mecánica (la inercia).
- El **horno de juguete** (una resistencia de potencia atornillada a un disipador, la planta térmica de la parte V) transforma una potencia eléctrica en una temperatura, que el sensor NTC mide con retraso.
- Una **media móvil** en el firmware transforma una lista de lecturas del ADC en otra más suave. No tiene ni un componente: es un sistema discreto hecho de código.

El enfoque de sistemas consiste en describir cada caja **solo por la relación entre su entrada y su salida**, sin importar si dentro hay electrones, calor o instrucciones de un procesador. A cambio de olvidar los detalles, se gana algo valioso: las mismas herramientas sirven para todos, y los sistemas se pueden encadenar. El RC entre el PWM y el ADC, el motor dentro de un lazo con un controlador, el horno con su sensor: cada flecha es una señal y cada caja, un sistema.

En Python, un sistema discreto es una función que recibe una lista y devuelve otra. Unos cuantos que usarás en el resto del capítulo:

```python
def ganancia(x, k=3.0):
    return [k * v for v in x]

def retardo(x, d=2):
    return [0.0] * d + x[:len(x) - d]

def media_movil(x, longitud=4):
    return [sum(x[max(0, n - longitud + 1):n + 1]) / longitud for n in range(len(x))]

def rc(x, a=0.1):
    """El RC discretizado (lo verás más abajo): cada salida se acerca a la entrada una fracción a."""
    y, salida = 0.0, []
    for v in x:
        y = (1 - a) * y + a * v
        salida.append(y)
    return salida

def cuadrado(x):
    return [v * v for v in x]

def satura(x, limite=1.0):
    return [max(-limite, min(limite, v)) for v in x]

def con_offset(x):
    """Un amplificador con un desplazamiento de continua: y = 2·x + 0,1."""
    return [2 * v + 0.1 for v in x]

def modulador(x):
    """Multiplica la entrada por una senoide fija: la ganancia cambia con el tiempo."""
    return [v * math.cos(0.5 * n) for n, v in enumerate(x)]

def acumulador(x):
    total, salida = 0.0, []
    for v in x:
        total += v
        salida.append(total)
    return salida

print(media_movil([0, 0, 4, 4, 4, 4]))  # => [0.0, 0.0, 1.0, 2.0, 3.0, 4.0]
print(retardo([1.0, 2.0, 3.0, 4.0]))  # => [0.0, 0.0, 1.0, 2.0]
```

## Propiedades de un sistema

Cinco preguntas clasifican un sistema, y cada respuesta decide qué herramientas se le pueden aplicar.

### Memoria

Un sistema **sin memoria** calcula la salida de cada instante solo con la entrada de ese instante: una resistencia (la corriente depende de la tensión de ahora), la ganancia, el cuadrado, la saturación. Uno **con memoria** depende también del pasado: el condensador recuerda su carga, el disipador su calor, la media móvil sus últimas lecturas. Todos los sistemas interesantes de este libro tienen memoria, y es precisamente esa memoria la que hace que respondan tarde, que filtren o que oscilen.

### Causalidad

Un sistema es **causal** si la salida de cada instante depende solo de la entrada de ese instante y de los anteriores, nunca de los futuros. Todo sistema físico que funcione en tiempo real es causal: un circuito no puede reaccionar a una tensión que aún no ha llegado. Pero en un programa que procesa una grabación ya completa no hay tal límite: una media centrada, que promedia dos muestras anteriores y dos posteriores, es perfectamente calculable sobre un fichero y no se puede hacer en un microcontrolador que recibe las muestras de una en una (salvo esperando dos muestras, que es lo mismo que retrasar la salida). La comprobación es directa: cambia el futuro de la entrada y mira si el pasado de la salida se entera.

```python
def es_causal(sistema, n=40, corte=20):
    x1 = [math.sin(0.3 * k) for k in range(n)]
    x2 = x1[:corte] + [5.0] * (n - corte)        # mismo pasado, futuro distinto
    y1, y2 = sistema(x1), sistema(x2)
    return all(abs(a - b) < 1e-12 for a, b in zip(y1[:corte], y2[:corte]))

def media_centrada(x):
    return [sum(x[max(0, k - 2):k + 3]) / 5 for k in range(len(x))]

print(es_causal(media_movil), es_causal(rc), es_causal(media_centrada))  # => True True False
```

### Linealidad

Un sistema es **lineal** si cumple el **principio de superposición**: la respuesta a una suma de entradas es la suma de las respuestas, y escalar la entrada escala la salida. En una sola ecuación: si x₁ da y₁ y x₂ da y₂, entonces a·x₁ + b·x₂ da a·y₁ + b·y₂, para cualquier par de números a y b.

Ya lo usaste en el capítulo 7 de *Circuitos* para resolver un circuito con dos fuentes sumando lo que hace cada una por separado. Aquí es una propiedad de la caja entera, y su consecuencia es la que justifica todo el libro: si un sistema es lineal, basta saber cómo responde a unas pocas señales sencillas (impulsos, senoides) para saber cómo responde a cualquier otra que se pueda escribir como suma de ellas.

La comprobación numérica prueba la superposición con señales aleatorias (con semilla fija, para que el resultado se repita):

```python
import random

def es_lineal(sistema, n=50, intentos=20):
    rng = random.Random(1)
    for _ in range(intentos):
        x1 = [rng.uniform(-1, 1) for _ in range(n)]
        x2 = [rng.uniform(-1, 1) for _ in range(n)]
        a, b = rng.uniform(-3, 3), rng.uniform(-3, 3)
        mezcla = [a * p + b * q for p, q in zip(x1, x2)]
        esperado = [a * p + b * q for p, q in zip(sistema(x1), sistema(x2))]
        if any(abs(p - q) > 1e-9 for p, q in zip(sistema(mezcla), esperado)):
            return False
    return True
```

Falta el ADC, que trabaja con tensiones de 0 a 5 V y devuelve códigos; para compararlo con los demás, se usa la versión que devuelve la tensión del código:

```python
def adc_lista(x):
    """Cuantificador del ADC: 2,5 V + la entrada, y de vuelta a voltios (escalón de 4,88 mV)."""
    return [adc(2.5 + v) * 5 / 1024 - 2.5 for v in x]

todos = (ganancia, retardo, media_movil, rc, cuadrado, satura, con_offset, adc_lista)
print([s.__name__ for s in todos if es_lineal(s)])  # => ['ganancia', 'retardo', 'media_movil', 'rc']
print([s.__name__ for s in todos if not es_lineal(s)])  # => ['cuadrado', 'satura', 'con_offset', 'adc_lista']
```

Las cuatro primeras son lineales; las otras cuatro, no, y cada una por un motivo que verás a menudo:

- **El cuadrado** (como la potencia en una resistencia, P = V²/R) es no lineal por naturaleza: el doble de tensión da cuatro veces la potencia. Por eso la potencia de dos señales no siempre es la suma de sus potencias (capítulo 2).
- **La saturación** es lineal mientras la señal es pequeña y deja de serlo al llegar al límite. Es lo que hace un operacional que llega a la alimentación, un PWM que llega al 100 % o un actuador que no da más: el origen del *windup* de los PID (capítulo 24).
- **El offset** es la trampa: y = 2x + 0,1 es una recta y, sin embargo, no es lineal en este sentido, porque con entrada cero la salida no es cero y escalar la entrada no escala la salida (dos veces x da 4x + 0,1, no 4x + 0,2). Se llama **afín**, o incrementalmente lineal: es lineal en las **variaciones** alrededor de un punto de trabajo. Así se tratan casi todos los sistemas reales: el amplificador del capítulo 9 de *Electrónica analógica* con su punto de polarización, el horno alrededor de la temperatura ambiente, el buck alrededor de su ciclo de trabajo (capítulo 18 de *Electrónica de potencia*).
- **El cuantificador** del ADC es una escalera: casi lineal vista desde lejos, no lineal de cerca. Su error, la diferencia entre la escalera y la recta, se trata como un ruido añadido (capítulo 2).

Fíjate en la prueba: un sistema lineal la pasa siempre, pero un sistema no lineal podría pasarla con algunas señales concretas por casualidad. Una prueba numérica solo puede demostrar que algo **no** es lineal; que lo sea se demuestra con la ecuación. Para los sistemas de esta lista, la ecuación es tan simple que basta mirarla.

### Invariancia en el tiempo

Un sistema es **invariante en el tiempo** si su comportamiento no cambia con el reloj: la misma entrada aplicada una hora más tarde da la misma salida una hora más tarde. En la ecuación: si x(t) da y(t), entonces x(t − t₀) da y(t − t₀). Un RC con componentes fijos lo es; un RC cuyo condensador se calienta y pierde capacidad, no del todo; un sistema que multiplica la entrada por una senoide fija, en absoluto.

```python
def es_invariante(sistema, n=60, d=7):
    rng = random.Random(2)
    x = [rng.uniform(-1, 1) for _ in range(n)] + [0.0] * d
    retrasada_antes = sistema(retardo(x, d))     # retraso y luego paso por el sistema
    retrasada_despues = retardo(sistema(x), d)   # paso por el sistema y luego retraso
    return all(abs(p - q) < 1e-9 for p, q in zip(retrasada_antes, retrasada_despues))

probados = (ganancia, media_movil, rc, cuadrado, satura, con_offset, modulador)
print([s.__name__ for s in probados if es_invariante(s)])  # => ['ganancia', 'media_movil', 'rc', 'cuadrado', 'satura']
print([s.__name__ for s in probados if not es_invariante(s)])  # => ['con_offset', 'modulador']
```

El modulador es lineal (multiplica cada muestra por un número; el doble de entrada da el doble de salida) pero no invariante: el número por el que multiplica depende del instante. Es lo que hace un mezclador de radio o, de forma menos obvia, un ADC que muestrea: la parte III verá que el muestreo es lineal y no invariante, y que de ahí sale el *aliasing*. El `con_offset` falla aquí por un detalle de la prueba: el retardo mete ceros al principio, y el offset convierte esos ceros en 0,1. El cuadrado y la saturación, en cambio, son invariantes aunque no sean lineales: las dos propiedades son independientes.

Un sistema que cumple las dos, lineal e invariante, es un **sistema LTI** (del inglés *linear time-invariant*). Para ellos existe la respuesta al impulso, la convolución y la función de transferencia, y el capítulo 3 empieza exactamente aquí.

### Estabilidad

La última pregunta es si el sistema se puede desbocar. La definición que usa el libro es la **estabilidad BIBO** (*bounded input, bounded output*): un sistema es estable si toda entrada acotada (que nunca pasa de cierto valor) da una salida acotada. El RC es estable: con 5 V a la entrada, el condensador nunca pasa de 5 V. El acumulador no lo es: con una entrada constante de 1, la salida crece sin límite.

```python
escalon_discreto = [1.0] * 1000
print(max(rc(escalon_discreto)) <= 1.0, acumulador(escalon_discreto)[-1])  # => True 1000.0
```

Un acumulador no es un caso raro. El ángulo del motor es la integral de su velocidad: con una tensión constante, el motor gira y el ángulo crece sin fin. El término integral de un PID es un acumulador. Y lo más importante: sistemas estables por separado pueden formar uno inestable cuando se cierran en un lazo de realimentación, que es el gran tema de las partes II y IV. La estabilidad de un sistema LTI se lee en su respuesta al impulso (capítulo 3) y en sus polos (capítulo 8).

## El RC en continuo y en discreto

El RC es un sistema de tiempo continuo, y su descripción natural es una ecuación diferencial. La corriente que carga el condensador es la que pasa por la resistencia: C·dy/dt = (x − y)/R, donde x es la tensión de entrada e y la del condensador. Con τ = R·C:

τ·dy/dt + y = x

Es lineal (derivar y sumar son operaciones lineales) e invariante (τ no depende del tiempo): un sistema LTI. Para un escalón de amplitud 1 y el condensador descargado, su solución es la del capítulo 14 de *Circuitos*: y(t) = 1 − e^(−t/τ), que llega al 63,2 % en t = τ.

Un microcontrolador no sabe derivar; sabe repetir un bucle cada T segundos. La forma más sencilla de pasar la ecuación a ese bucle es sustituir la derivada por la diferencia entre dos muestras consecutivas dividida por el paso, dy/dt ≈ (y[n] − y[n − 1])/T, y evaluar el lado derecho con la entrada nueva y la salida anterior:

τ·(y[n] − y[n − 1])/T = x[n] − y[n − 1]

Despejando, con a = T/τ:

y[n] = y[n − 1] + a·(x[n] − y[n − 1]) = (1 − a)·y[n − 1] + a·x[n]

Es una variante sencilla del **método de Euler**, y es el `rc` que usaste arriba: cada muestra nueva se acerca a la entrada una fracción a de lo que le falta. Esta clase de ecuación, en la que la salida de ahora se calcula con salidas y entradas anteriores, es una **ecuación en diferencias**, el equivalente discreto de la ecuación diferencial. En el firmware también tiene otro nombre: **media móvil exponencial**, el filtro de una línea que suaviza las lecturas del ADC.

¿Cuánto se parece al RC de verdad? Depende del paso:

```python
def escalon_rc(a, pasos):
    y = 0.0
    for _ in range(pasos):
        y = (1 - a) * y + a * 1.0
    return y

exacta = 1 - math.exp(-1)                        # en t = τ
print(round(exacta, 4))  # => 0.6321
print(round(escalon_rc(0.1, 10), 4), round(escalon_rc(0.01, 100), 4))  # => 0.6513 0.634
print(round(escalon_rc(0.5, 2), 4))  # => 0.75
```

Con T = τ/10 (a = 0,1), en t = τ la recursión da 0,651 frente a 0,632: un error de 2 puntos. Con T = τ/100 baja a 0,2 puntos. Con T = τ/2, el error es grande:

![Gráfica de la respuesta del RC a un escalón de 1 V frente al tiempo en constantes de tiempo, de 0 a 5. La curva continua exacta, 1 − e^(−t/τ), pasa por 0,632 en t/τ = 1 y se acerca a 1. Encima, en escalera con puntos, la recursión de Euler con a = 0,1: un punto cada décima de τ, muy pegados a la curva exacta, un poco por encima al principio. La recursión con a = 0,5, con un punto cada media τ, va por delante de la exacta: 0,5 en t/τ = 0,5 y 0,75 en t/τ = 1, y se junta con ella hacia t/τ = 4.](figures/01-rc-euler.svg "El mismo RC calculado con un bucle: con un paso pequeño se parece mucho; con uno grande, poco")

Las dos recursiones llegan al mismo valor final, 1, porque en régimen permanente y[n] = y[n − 1] y la ecuación da y = x. Lo que cambia es el camino. Y si el paso crece más allá de 2τ, pasa algo peor: con a > 2, el factor (1 − a) es menor que −1 y cada muestra corrige el error dándole la vuelta y haciéndolo más grande.

```python
def primeras(a, n=6):
    y, salida = 0.0, []
    for _ in range(n):
        y = (1 - a) * y + a
        salida.append(round(y, 3))
    return salida

print(primeras(1.5))  # => [1.5, 0.75, 1.125, 0.938, 1.031, 0.984]
print(primeras(2.5))  # => [2.5, -1.25, 4.375, -4.062, 8.594, -10.391]
```

Con a = 1,5 oscila y se calma; con a = 2,5 oscila y se desboca. El RC no puede hacer eso, nunca: es un sistema estable y sin oscilaciones. Pero su versión discreta, con un paso demasiado grande, es inestable. Es la primera lección de la parte III, que el capítulo 13 explica con la transformada Z: **discretizar no es gratis**, y la elección del periodo de muestreo cambia el comportamiento del sistema, incluso su estabilidad. Cuando programes un PID en el ATmega (capítulo 24), el periodo del lazo será una decisión de diseño con consecuencias, no un detalle de implementación.

## El mapa del libro

Las herramientas de este libro miran un sistema LTI desde dos lados. **En el tiempo**, con la respuesta al impulso y la convolución (capítulo 3) y la respuesta al escalón (capítulo 9): lo que se ve en el osciloscopio. **En la frecuencia**, con cómo responde el sistema a cada senoide: Fourier descompone las señales (capítulos 4 a 6), Laplace convierte las ecuaciones diferenciales en álgebra y da la función de transferencia con sus polos y ceros (capítulos 7 y 8), y Bode y Nyquist la dibujan (capítulo 10). La parte III repite el camino en discreto, porque un microcontrolador solo ve muestras: muestreo, transformada Z y filtros digitales en el ATmega (capítulos 12 a 17). Las partes IV y V cierran el círculo con la **realimentación**: medir la salida, compararla con lo que se quiere y corregir la entrada, hasta que el horno de juguete mantenga su temperatura y el motor vaya a la velocidad y a la posición que le pidas.

## En la mesa

La práctica comprueba en un circuito real las dos propiedades que definen un sistema LTI, y su contraria. Necesitas el RC de referencia (1 kΩ al 1 % y 100 nF de película, al 5 %), un diodo 1N4148, una resistencia de 1 kΩ más, la placa de prototipos, el generador de funciones y el osciloscopio de dos canales del capítulo 20 de *Circuitos*: el canal 1 en la salida del generador y el canal 2 en la salida del circuito.

**Linealidad del RC.** Pon el generador en onda cuadrada de 500 Hz entre 0 y 1 V (1 V de pico a pico con 0,5 V de offset) y mira la tensión del condensador. Cada semiperiodo dura 1 ms, diez constantes de tiempo: el condensador tiene tiempo de cargarse del todo. Con los cursores, mide la tensión 100 µs después del flanco de subida. Después, sube la cuadrada a 0–2 V. Un sistema lineal da exactamente el doble:

```spice
RC de referencia con una cuadrada de 0 a 1 V y otra de 0 a 2 V
V1 in1 0 pulse(0 1 0 1n 1n 1m 2m)
R1 in1 out1 1k
C1 out1 0 100n
V2 in2 0 pulse(0 2 0 1n 1n 1m 2m)
R2 in2 out2 1k
C2 out2 0 100n
.control
tran 0.5u 10m
meas tran v1tau find v(out1) at=8.1m
meas tran v2tau find v(out2) at=8.1m
meas tran v1max max v(out1) from=8m to=9m
let cociente = v2tau/v1tau
print v1tau  $ => 632 mV
print v2tau  $ => 1,264 V
print cociente  $ => 2,000 ±0,1 %
print v1max  $ => 1,000 V
.endc
.end
```

0,632 V y 1,264 V: el cociente es 2. La medida se toma en el quinto periodo (el flanco de 8 ms) para que la simulación ya esté en régimen, como harás tú en el osciloscopio. Con las tolerancias de los componentes, τ puede estar entre 94 y 106 µs y la medida a 100 µs, entre unos 0,62 y 0,65 V, pero el **cociente** entre las dos medidas sigue siendo 2: la linealidad no depende del valor exacto de los componentes.

**Invariancia.** Dispara el osciloscopio en el flanco de subida y cambia la frecuencia del generador a 400 Hz: los flancos llegan en otros instantes, pero la curva de carga, vista desde su flanco, es la misma. El RC no sabe qué hora es.

**Un sistema no lineal.** Sustituye el condensador por el diodo, con el ánodo en la salida y el cátodo a masa, y pon el generador en senoide de 1 kHz. Con 1 V de amplitud y después con 4 V, mide el pico positivo y el negativo de la salida:

```spice
Recortador con diodo: el doble de entrada no da el doble de salida
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
V1 in1 0 sin(0 1 1k)
R1 in1 out1 1k
D1 out1 0 D1N4148
V2 in2 0 sin(0 4 1k)
R2 in2 out2 1k
D2 out2 0 D1N4148
.control
tran 1u 3m
meas tran p1 max v(out1) from=1m to=3m
meas tran n1 min v(out1) from=1m to=3m
meas tran p2 max v(out2) from=1m to=3m
meas tran n2 min v(out2) from=1m to=3m
print p1  $ => 578 mV ±2 %
print p2  $ => 673 mV ±2 %
print n1  $ => -1,000 V
print n2  $ => -4,000 V
.endc
.end
```

El semiciclo negativo pasa entero (el diodo no conduce y no cae nada en la resistencia, porque el osciloscopio apenas consume corriente), y el positivo se queda en 0,58 V con 1 V de entrada y en solo 0,67 V con 4 V: cuatro veces más entrada, un 16 % más de salida. El modelo del diodo es el de los libros anteriores, aproximado; el tuyo puede recortar unas decenas de milivoltios más arriba o más abajo, pero nunca va a dar el cuádruple. Este circuito no es lineal, y ninguna de las herramientas de los próximos capítulos (convolución, Fourier, función de transferencia) predice bien su salida; lo que sí hará el capítulo 4 es medir cuánto deforma la senoide, con los armónicos que aparecen.

## Avería

Repites la prueba de linealidad del RC, pero en lugar del osciloscopio usas la tarjeta de sonido del ordenador como en el capítulo 20 de *Circuitos*: el generador (o la salida de auriculares) en senoide de 1 kHz y la entrada de línea en la salida del RC. Con 0,2 V de amplitud, la salida mide 0,169 V de amplitud, lo esperado (el RC atenúa a 1 kHz hasta 1/√(1 + (1000/1592)²) = 0,847). Con 0,4 V, 0,339 V: el doble. Pero con 2 V de amplitud, la grabación muestra una senoide con la parte de arriba y la de abajo planas, y la amplitud medida se queda en algo más de 1 V. Has cambiado el condensador por otro de 100 nF y pasa lo mismo. ¿Qué no es lineal?

<details class="ej" markdown="1">
<summary>Solución</summary>

Lo que satura no es el RC, sino **el instrumento**. La entrada de línea de una tarjeta de sonido admite una tensión máxima del orden de 1 V de pico (depende de la tarjeta y de su control de ganancia: mira la tuya), y por encima su ADC llega al último código y recorta. Desde el punto de vista del enfoque de sistemas, lo que mides no es la salida del RC, sino la salida de **RC + tarjeta**, dos sistemas en cadena, y el segundo es el `satura` de este capítulo: lineal mientras la señal es pequeña y no lineal al llegar al límite.

Se diagnostica cambiando una sola cosa cada vez: si la forma aplanada aparece igual con el RC quitado (la entrada de la tarjeta conectada directamente al generador), el culpable es la tarjeta. Las soluciones: bajar la amplitud, bajar la ganancia de grabación o poner un divisor resistivo delante de la entrada y deshacerlo en el cálculo. La lección vale para todo el libro: **el instrumento forma parte del sistema que mides**, y lo que valen las conclusiones depende de que trabaje en su zona lineal (o de que se sepa corregir lo que añade, como la impedancia de 50 Ω del generador en el capítulo 3).
</details>

## Resumen

- Una **señal** es una magnitud que cambia con el tiempo: continua, x(t), o discreta, x[n] = x(n·T); analógica o digital según su amplitud.
- Las señales básicas del libro son el escalón, el impulso (un pulso de área 1 cada vez más estrecho), la rampa, la exponencial, la senoide y el PWM. La respuesta a cada una cuenta algo del sistema.
- Retrasar es x(t − t₀) (la gráfica va a la derecha), escalar el tiempo es x(k·t) e invertirlo, x(−t).
- Un **sistema** transforma una señal de entrada en una de salida; se describe solo por esa relación, sea un circuito, una máquina o código.
- Propiedades: **memoria**, **causalidad** (no depende del futuro), **linealidad** (superposición), **invariancia en el tiempo** y **estabilidad BIBO** (entrada acotada, salida acotada). Lineal e invariante es **LTI**, y para esos sistemas funciona todo el libro.
- Un sistema con **offset** no es lineal en sentido estricto, sino afín: es lineal en las variaciones alrededor de un punto de trabajo.
- Una prueba numérica puede demostrar que un sistema **no** es lineal, pero no que lo sea.
- El RC es τ·dy/dt + y = x en continuo y y[n] = (1 − a)·y[n − 1] + a·x[n], con a = T/τ, en discreto. Con un paso grande, la versión discreta se separa de la continua y, con a > 2, es inestable.
- El instrumento forma parte del sistema que mides.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Clasifica estos sistemas: un rectificador de media onda ideal, y(t) = máx(x(t), 0); un retraso de 1 ms, y(t) = x(t − 1 ms); un amplificador cuya ganancia baja con la temperatura del día; y la media de las últimas 10 lecturas del ADC.</summary>

- **Rectificador**: sin memoria, causal, estable (la salida nunca supera la entrada en valor absoluto), invariante (no depende del reloj) y **no lineal**: con x = 1 da 1 y con x = −1 da 0; si fuera lineal, −1 tendría que dar −1. Es el caso del diodo de la mesa, idealizado.
- **Retraso de 1 ms**: con memoria (necesita recordar el último milisegundo), causal (usa el pasado), lineal, invariante y estable. Es LTI; su respuesta al impulso es un impulso desplazado 1 ms, y el capítulo 21 verá que un retraso es lo más difícil de controlar.
- **Amplificador que cambia con la temperatura**: lineal en cada instante (el doble de entrada da el doble de salida), pero **no invariante**: la misma entrada a las 6 de la mañana y a las 3 de la tarde da salidas distintas. En la práctica se trata como invariante si la ganancia cambia mucho más despacio que la señal; si no, el controlador tiene que aguantar esa variación (lo verás con los márgenes de estabilidad del capítulo 21).
- **Media de 10 lecturas**: con memoria, causal, lineal, invariante y estable: LTI. Es la `media_movil` del capítulo con longitud 10.
</details>

<details class="ej" markdown="1">
<summary>2. El firmware filtra las lecturas del ADC con la recursión del RC, y[n] = (1 − a)·y[n − 1] + a·x[n], leyendo cada 10 ms. ¿Qué valor de a imita un RC de τ = 0,5 s? ¿Cuánto tarda en llegar al 95 % de un escalón? ¿Y si por error se pone a = 2,2?</summary>

Con a = T/τ = 0,01/0,5 = 0,02. El 95 % de un escalón se alcanza cuando (1 − a)ⁿ = 0,05:

```python
a = 0.01 / 0.5
n95 = math.ceil(math.log(0.05) / math.log(1 - a))
print(a, n95, round(n95 * 0.01, 2))  # => 0.02 149 1.49
print(round(3 * 0.5, 2))  # => 1.5
```

149 lecturas, 1,49 s: casi exactamente las 3τ = 1,5 s que tarda el RC continuo en llegar al 95 % (e^(−3) ≈ 0,0498), porque con T = τ/50 la recursión se parece mucho al original.

Con a = 2,2, el factor 1 − a = −1,2 tiene valor absoluto mayor que 1: cada lectura invierte el signo del error y lo multiplica por 1,2. La salida oscila con amplitud creciente hasta que el tipo de dato desborda. Un filtro de suavizado no debería poder hacer eso, y es la prueba de que un error de unidades (a en lugar de 1/a, o el periodo en milisegundos en lugar de segundos) en una recursión no da un filtro peor, sino un sistema inestable. Para que la recursión se comporte como un RC, a tiene que estar entre 0 y 1; entre 1 y 2 oscila aunque converja.
</details>

<details class="ej" markdown="1">
<summary>3. Un sensor de presión da 0,5 V a 0 bar y 4,5 V a 10 bar, con una recta entre medias. Un compañero dice que es un sistema lineal y que, por tanto, el doble de presión da el doble de tensión. ¿Tiene razón? ¿Cómo lo convertirías en un sistema lineal para el resto del análisis?</summary>

No del todo: la relación es v = 0,5 + 0,4·p (en voltios con p en bares), una recta que no pasa por el origen. Es **afín**, como el `con_offset` del capítulo: con 2 bar da 1,3 V y con 4 bar, 2,1 V, que no es el doble. La superposición falla porque el término constante se cuenta una vez en cada sumando.

Se arregla trabajando con **variaciones** alrededor de un punto: si se define la entrada como p y la salida como v − 0,5 V, la relación es v − 0,5 = 0,4·p, lineal de verdad. En el firmware eso es restar el offset antes de cualquier filtro o cálculo de control:

```python
def sensor(p):
    return 0.5 + 0.4 * p

print(round(sensor(2), 2), round(sensor(4), 2))  # => 1.3 2.1
print(round(sensor(4) - 0.5, 2) == round(2 * (sensor(2) - 0.5), 2))  # => True
```

Es la misma idea que la pequeña señal del capítulo 9 de *Electrónica analógica* o el modelo promediado del capítulo 18 de *Electrónica de potencia*, solo que aquí el sistema ya es una recta y la «linealización» es exacta. En un sistema curvo (el NTC, por ejemplo), restar el punto de trabajo deja una relación que solo es lineal para variaciones pequeñas.
</details>
