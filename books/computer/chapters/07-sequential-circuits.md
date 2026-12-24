# Memoria con circuitos

Los circuitos del capítulo 6 no recuerdan nada: en cuanto cambian las entradas de la ALU, el resultado anterior se pierde. Con eso no se puede ejecutar un programa, una sucesión de pasos en la que cada uno usa lo que dejó el anterior: el contador de un bucle, la instrucción por la que vas, una variable.

En este capítulo vas a ver cómo un circuito **recuerda**: dos puertas que se realimentan forman un biestable que guarda un bit; con él se construyen *latches*, *flip-flops*, registros y contadores. Verás por qué todo en un procesador avanza al ritmo de un **reloj** y qué limita sus GHz, cómo se organiza la RAM y por qué las cachés usan un tipo de memoria y la memoria principal otro. Y terminarás con las **máquinas de estados finitos**, que unen el hardware con programas que escribes a diario.

## Por qué hace falta estado

Para sumar del 1 al 10 con la ALU hace falta guardar la suma parcial y el contador, y algo que diga «ahora toca el paso siguiente». Nada de eso es función de las entradas actuales: depende de **lo que pasó antes**. Eso es el **estado**.

Los circuitos con estado se llaman **secuenciales**, frente a los **combinacionales**. En ellos alguna salida vuelve a entrar en el propio circuito, y esa **realimentación** es lo que permite recordar.

Para simularlos vamos a reutilizar las puertas del capítulo 6, construidas con `nand`:

```python
from itertools import product

def nand(a, b):
    return 0 if a == 1 and b == 1 else 1

def not_(a):
    return nand(a, a)

def and_(a, b):
    return not_(nand(a, b))

def or_(a, b):
    return nand(not_(a), not_(b))

def nor(a, b):
    return not_(or_(a, b))

def xor(a, b):
    n = nand(a, b)
    return nand(nand(a, n), nand(b, n))
```

## El biestable SR: dos puertas que se sujetan

Conecta dos puertas NOR de forma que la salida de cada una sea una de las entradas de la otra:

![Esquema del biestable SR con dos puertas NOR. La NOR de arriba recibe R y la salida Q' de la de abajo, y su salida es Q. La NOR de abajo recibe Q y S, y su salida es Q'. Los dos cables de realimentación se cruzan: Q vuelve a la entrada de la NOR de abajo y Q' a la de la NOR de arriba.](figures/07-sr-latch.svg "El biestable SR: cada NOR recibe la salida de la otra")

Con `S = 0` y `R = 0`, cada NOR se comporta como un NOT de la otra salida (`NOR(0, x) = NOT x`). Dos inversores en círculo tienen dos situaciones estables: `Q = 1, Q' = 0` o `Q = 0, Q' = 1`. El circuito se queda en la que esté, indefinidamente: **guarda un bit**. Es el **biestable SR** (*SR latch*):

- `S = 1` (*set*) fuerza `Q = 1`.
- `R = 1` (*reset*) fuerza `Q = 0`.
- Con las dos a 0, **recuerda** el último valor.

Como cada puerta depende de la otra, no podemos calcular la salida de una vez. Lo simulamos como ocurre en el chip: recalculamos las dos puertas **a la vez**, paso a paso, hasta que nada cambie.

```python
def latch_sr(s, r, q, qn, max_pasos=10):
    """Recalcula las dos NOR hasta que se estabilizan. Devuelve (q, qn)."""
    for _ in range(max_pasos):
        nuevo_q, nuevo_qn = nor(r, qn), nor(s, q)
        if (nuevo_q, nuevo_qn) == (q, qn):
            return q, qn
        q, qn = nuevo_q, nuevo_qn
    raise RuntimeError("el biestable no se estabiliza")

q, qn = 0, 1                       # empieza guardando un 0
q, qn = latch_sr(1, 0, q, qn)      # set
print(q, qn)  # => 1 0
q, qn = latch_sr(0, 0, q, qn)      # sin órdenes: recuerda
print(q, qn)  # => 1 0
q, qn = latch_sr(0, 1, q, qn)      # reset
print(q, qn)  # => 0 1
q, qn = latch_sr(0, 0, q, qn)      # recuerda el 0
print(q, qn)  # => 0 1
```

Con las mismas entradas (`S = R = 0`) da salidas distintas: depende del estado. Eso define un circuito secuencial.

¿Y si activas `S` y `R` a la vez? Las dos salidas se ponen a 0 (que ya no son contrarias), y si después las sueltas **a la vez**, las dos puertas pasan a 1, luego a 0, luego a 1…

```python
q, qn = latch_sr(1, 1, q, qn)
print(q, qn)  # => 0 0
try:
    latch_sr(0, 0, q, qn)
except RuntimeError as error:
    print(error)  # => el biestable no se estabiliza
```

En la simulación, perfectamente simétrica, oscila para siempre. En un chip, una puerta acaba ganando por una diferencia minúscula, pero no se sabe cuál ni cuándo: es la **metaestabilidad**. Por eso `S = R = 1` es una combinación **prohibida**.

## El *latch* D: guardar un dato cuando se pide

El biestable SR es incómodo: dos señales de control y una combinación prohibida. Lo que queremos es un circuito con una entrada de **dato** `D` y una de **permiso** `E` (*enable*): mientras `E = 1`, la salida sigue a `D`; cuando `E` baja a 0, se queda con el último valor.

Se consigue con dos AND delante del SR: `S = D AND E` y `R = (NOT D) AND E`. Si `E = 0`, las dos son 0 y el biestable recuerda. Si `E = 1`, `S` y `R` son siempre contrarias: la combinación prohibida ya no puede darse.

![Esquema del latch D. La entrada D va a una AND junto con E; su salida es S = D AND E. D pasa también por un NOT, y NOT D va a otra AND junto con E; su salida es R = NOT D AND E. S y R entran en las entradas S y R de un biestable SR, que da las salidas Q y Q'.](figures/07-d-latch.svg "El latch D: dos AND y un NOT delante del biestable SR")

```python
class LatchD:
    def __init__(self):
        self.q, self.qn = 0, 1

    def actualizar(self, d, e):
        s, r = and_(d, e), and_(not_(d), e)
        self.q, self.qn = latch_sr(s, r, self.q, self.qn)
        return self.q

latch = LatchD()
salidas = [latch.actualizar(d, e) for d, e in [(1, 1), (0, 1), (1, 0), (0, 0), (1, 1)]]
print(salidas)  # => [1, 0, 0, 0, 1]
```

Con `E = 1` la salida copia `D` (1 y luego 0); con `E = 0` ignora los cambios de `D` y mantiene el 0; al volver a `E = 1`, copia de nuevo. Se dice que el *latch* es **transparente** mientras está activado.

Esa transparencia es un problema cuando la salida vuelve a la entrada a través de otro circuito, como en un contador (ejercicio 1). Necesitamos capturar el dato **en un instante**, no durante un intervalo.

## El reloj y el *flip-flop* D

La solución es el **reloj**: una señal que oscila entre 0 y 1 a una frecuencia fija, y que llega a todos los elementos de memoria del procesador. Cada paso de 0 a 1 es un **flanco de subida**, y todo el estado del circuito se actualiza **solo en ese instante**:

![Cronograma de la señal de reloj: una onda cuadrada que alterna entre 0 y 1 durante cuatro ciclos. Unas flechas marcan los flancos de subida, cada paso de 0 a 1. Una cota entre dos flancos de subida consecutivos indica un ciclo, cuyo periodo es 1 / frecuencia.](figures/07-clock-edges.svg "El reloj: el estado se actualiza en cada flanco de subida")

El elemento que captura en el flanco es el ***flip-flop* D**. Una forma clásica de construirlo es con **dos *latches* D en cadena**, el maestro y el esclavo, activados en fases contrarias del reloj:

- Con el reloj a 0, el maestro es transparente (sigue a `D`) y el esclavo está cerrado.
- Con el reloj a 1, el maestro se cierra (congela el valor que tenía `D` justo al subir el reloj) y el esclavo, ahora transparente, lo copia a la salida.

Nunca hay un camino transparente de `D` a la salida: la salida solo cambia en el flanco de subida.

```python
class FlipFlopD:
    def __init__(self):
        self.maestro, self.esclavo = LatchD(), LatchD()

    def actualizar(self, d, reloj):
        m = self.maestro.actualizar(d, not_(reloj))
        return self.esclavo.actualizar(m, reloj)

ff = FlipFlopD()
#                         (d, reloj)
secuencia = [(1, 0), (1, 1), (0, 1), (1, 1), (0, 0), (0, 1), (1, 1)]
print([ff.actualizar(d, reloj) for d, reloj in secuencia])  # => [0, 1, 1, 1, 1, 0, 0]
```

La salida pasa a 1 en el primer flanco. Mientras el reloj sigue alto, `D` cambia a 0 y a 1, pero la salida **no se entera**: el maestro está cerrado. El reloj baja con `D = 0`, sube, y la salida pasa a 0; el último cambio de `D`, con el reloj alto, se ignora.

El *flip-flop* D es la pieza de memoria básica de una CPU, y la regla que permite diseñar circuitos enormes es esta: **entre dos flancos, la lógica combinacional calcula; en el flanco, todos los *flip-flops* capturan a la vez**. Es el **diseño síncrono**.

## Qué limita los GHz

En mi máquina, Linux informa en `/sys` de los límites de frecuencia del primer núcleo, en kHz:

```bash
cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_min_freq /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq
```

```text
426189
5053377
```

Entre unos 0,43 y 5,05 GHz: la frecuencia cambia según la carga y la temperatura. A 5 GHz, un ciclo dura **200 picosegundos**, el tiempo en que la luz recorre 6 centímetros.

¿Por qué no 50 GHz? Porque entre dos flancos la lógica tiene que **terminar de calcular**: si la ruta crítica de la ALU necesita 300 ps y el reloj solo da 200, el *flip-flop* captura un resultado a medio hacer. En el capítulo 6 mediste esa ruta en el sumador en cascada: 4 retardos de NAND más por cada bit. **El periodo del reloj tiene que ser mayor que el retardo del camino más lento entre dos *flip-flops*** (más un margen para que el *flip-flop* capture bien y para las diferencias en la llegada del reloj a cada parte del chip).

Para ir más rápido hay tres palancas: transistores más rápidos (procesos de fabricación más finos), rutas críticas más cortas (como el acarreo anticipado) y partir el trabajo en etapas con *flip-flops* en medio, el *pipeline* del capítulo 19. Y un freno: la potencia dinámica crece con la frecuencia y con el **cuadrado** de la tensión. Por eso, hacia 2005, la frecuencia dejó de subir y empezaron a multiplicarse los núcleos (capítulo 20).

## Registros y contadores

16 *flip-flops* D en paralelo con el mismo reloj son un **registro** de 16 bits: una **variable física**. Cuando un compilador decide que tu variable `i` vive en el registro `rcx` (capítulo 9), está literalmente en *flip-flops* como estos.

Como no siempre queremos escribir el registro, se añade una entrada de **carga** (*load*): un multiplexor delante de cada *flip-flop* elige entre el valor nuevo y el que ya tenía.

```python
def mux(a, b, s):
    return or_(and_(a, not_(s)), and_(b, s))

class Registro:
    def __init__(self, bits=16):
        self.ffs = [FlipFlopD() for _ in range(bits)]

    def valor(self):
        return [ff.esclavo.q for ff in self.ffs]

    def ciclo(self, entrada, carga):
        """Un ciclo de reloj completo: fase baja y flanco de subida."""
        datos = [mux(actual, nuevo, carga) for actual, nuevo in zip(self.valor(), entrada)]
        for reloj in (0, 1):
            for ff, d in zip(self.ffs, datos):
                ff.actualizar(d, reloj)

def a_bits(x, n=16):
    return [(x >> i) & 1 for i in range(n)]

def de_bits(bits):
    return sum(bit << i for i, bit in enumerate(bits))

r = Registro()
r.ciclo(a_bits(1234), carga=1)
r.ciclo(a_bits(999), carga=0)      # sin carga: conserva el valor
print(de_bits(r.valor()))  # => 1234
```

Un **contador** es un registro cuya entrada es su propia salida más uno. Con un registro y un sumador ya tienes la pieza que, en el capítulo 8, será el **contador de programa** (PC). Para sumar 1 basta una cadena de semisumadores con el acarreo inicial a 1:

```python
def incrementar(bits):
    resultado, acarreo = [], 1
    for bit in bits:
        resultado.append(xor(bit, acarreo))
        acarreo = and_(bit, acarreo)
    return resultado

contador = Registro(bits=4)
valores = []
for _ in range(18):
    contador.ciclo(incrementar(contador.valor()), carga=1)
    valores.append(de_bits(contador.valor()))
print(valores)  # => [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2]
```

Aunque la salida vuelve a la entrada a través del sumador, el contador avanza **exactamente uno por ciclo**, porque solo captura en el flanco. Y con 4 bits, tras 15 vuelve a 0: el desbordamiento del capítulo 2.

## La RAM: una matriz de celdas

Un *flip-flop* por bit no escala a miles de millones de bits. La RAM se organiza así:

![Diagrama de una RAM de 4 por 4 celdas. A la izquierda, el decodificador recibe la dirección (2 bits) y saca cuatro líneas horizontales, una por fila (fila 0 a fila 3, las word lines), que recorren las cuatro celdas de su fila. Las celdas forman columnas 0 a 3; por cada columna baja una línea vertical (bit line) que termina en bit 0, bit 1, bit 2 y bit 3. En el ejemplo, la dirección 1 activa la fila 1, que sale resaltada.](figures/07-ram-matrix.svg "La RAM: el decodificador activa una fila y cada columna lleva un bit")

Las celdas forman una **matriz**. El **decodificador** del capítulo 6 recibe la dirección y activa **una fila** (la *word line*); las celdas de esa fila se conectan a las líneas verticales (*bit lines*), por las que se leen o escriben. Así se pasa de un número a un sitio físico.

Podemos simular una RAM diminuta de 4 palabras de 4 bits con los *latches* D de antes. La señal de escritura solo llega a la fila que activa el decodificador:

```python
def decodificador_2a4(s1, s0):
    n1, n0 = not_(s1), not_(s0)
    return [and_(n1, n0), and_(n1, s0), and_(s1, n0), and_(s1, s0)]

class RAM4x4:
    def __init__(self):
        self.filas = [[LatchD() for _ in range(4)] for _ in range(4)]

    def acceso(self, direccion, dato, escribir):
        lineas = decodificador_2a4((direccion >> 1) & 1, direccion & 1)
        for fila, activa in zip(self.filas, lineas):
            permiso = and_(activa, escribir)
            for celda, bit in zip(fila, a_bits(dato, 4)):
                celda.actualizar(bit, permiso)
        # Lectura: cada columna se queda con la celda de la fila activa
        salida = [0, 0, 0, 0]
        for fila, activa in zip(self.filas, lineas):
            salida = [or_(s, and_(celda.q, activa)) for s, celda in zip(salida, fila)]
        return de_bits(salida)

ram = RAM4x4()
ram.acceso(2, 9, escribir=1)
ram.acceso(1, 6, escribir=1)
print(ram.acceso(2, 0, escribir=0), ram.acceso(1, 0, escribir=0), ram.acceso(3, 0, escribir=0))  # => 9 6 0
```

La lectura es un multiplexor grande: AND con la fila activa y OR de las filas. En un chip se hace con amplificadores sobre las *bit lines*, pero la idea es la misma.

## SRAM y DRAM: por qué hay dos memorias

Lo que cambia entre memorias es **la celda**, y de ella dependen velocidad, tamaño y precio.

- **SRAM** (*static RAM*): cada bit es un biestable de dos inversores en círculo (4 transistores) más dos para conectarlo a las *bit lines*: **6 transistores por bit**. Con corriente, el valor se mantiene solo y se lee muy rápido.
- **DRAM** (*dynamic RAM*): cada bit es un **condensador** diminuto (cargado = 1, descargado = 0) y **un transistor** que lo conecta a la *bit line*. Es mucho más densa y barata. El precio: el condensador **se descarga solo**, así que el controlador tiene que reescribir cada fila periódicamente (el **refresco**: según los estándares JEDEC, cada 64 ms en DDR4 y cada 32 ms en DDR5, a temperatura normal). Y leer descarga el condensador, así que cada lectura reescribe lo leído.

| | SRAM | DRAM |
|---|---|---|
| Celda | 6 transistores | 1 transistor + 1 condensador |
| Velocidad | muy rápida | más lenta (lectura destructiva, refresco) |
| Densidad y coste por bit | baja densidad, cara | alta densidad, barata |
| Uso | registros, cachés L1, L2, L3 | memoria principal |

Por eso tu ordenador tiene las dos. En mi máquina, la caché más grande, la L3, son 96 MiB de SRAM (con una capa extra apilada encima del chip, la *3D V-Cache*), mientras que la RAM son 30 GiB de DRAM, más de 300 veces más. Toda de SRAM sería carísima; cachés de DRAM serían lentas. La solución es la **jerarquía de memoria** del capítulo 11: poca memoria rápida cerca de la CPU y mucha memoria lenta más lejos.

!!! nota "Rowhammer"
    Las celdas de DRAM están tan juntas que activar una fila millones de veces puede alterar la carga de las vecinas y cambiar bits que nadie escribió. Es el ataque *Rowhammer*: la abstracción «la memoria guarda lo que escribes» descansa sobre condensadores.

## Máquinas de estados finitos

Con registros y lógica combinacional se puede construir algo más general que un contador: una **máquina de estados finitos** (FSM, *finite state machine*). Tiene un número finito de **estados**, guardados en un registro, y una **función de transición** combinacional que, en cada ciclo, calcula el estado siguiente a partir del actual y de la entrada:

![Diagrama de bloques de una máquina de estados finitos. Arriba, la lógica combinacional recibe la entrada desde la izquierda y saca la salida por la derecha; calcula el estado siguiente y la salida. Una flecha lleva el estado siguiente hasta el registro de estado, abajo, hecho de flip-flops, y otra flecha devuelve el estado actual del registro a la lógica combinacional. El reloj entra en el registro, que captura el estado siguiente en cada flanco de subida.](figures/07-fsm.svg "Una máquina de estados: lógica combinacional y un registro que guarda el estado")

Un ejemplo: un detector que recibe un bit por ciclo y avisa cada vez que los tres últimos han sido `1, 0, 1`. Le bastan cuatro estados, según cuánto del patrón lleva visto:

| Estado | Significado | Entra 0 | Entra 1 |
|---|---|---|---|
| `nada` | no lleva nada útil | `nada` | `1` |
| `1` | acaba de ver un 1 | `10` | `1` |
| `10` | ha visto `1, 0` | `nada` | `101` (avisa) |
| `101` | ha visto `1, 0, 1` | `10` | `1` |

En la última fila, ese último 1 puede empezar otro patrón: un 0 lleva a `10`, no a `nada`.

```python
TRANSICIONES = {
    ("nada", 0): "nada", ("nada", 1): "1",
    ("1", 0): "10",      ("1", 1): "1",
    ("10", 0): "nada",   ("10", 1): "101",
    ("101", 0): "10",    ("101", 1): "1",
}

def detectar(bits):
    estado, avisos = "nada", []
    for i, bit in enumerate(bits):
        estado = TRANSICIONES[(estado, bit)]
        if estado == "101":
            avisos.append(i)
    return avisos

print(detectar([1, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1]))  # => [2, 4, 10]
```

En hardware, los cuatro estados caben en un registro de 2 bits y la tabla se convierte en puertas. La propia unidad de control de una CPU sencilla es una máquina de estados: «buscar instrucción», «decodificar», «ejecutar», y vuelta a empezar (capítulo 8).

Y están por todas partes en el software: un motor de expresiones regulares compila el patrón a un autómata como este, un analizador léxico (capítulo 18) decide qué *token* lee según su estado, y el ciclo de vida de un pedido en tu API es una FSM (ejercicio 3).

## Resumen

- Los circuitos **secuenciales** tienen **estado**: su salida depende de lo que pasó antes. Lo consiguen con **realimentación**.
- El **biestable SR** son dos NOR cruzadas que guardan un bit. El ***latch* D** guarda `D` cuando se activa `E`, pero es transparente mientras tanto.
- El ***flip-flop* D** (maestro y esclavo) captura el dato **solo en el flanco de subida del reloj**. Diseño síncrono: entre flancos calcula la lógica; en el flanco, todos los *flip-flops* capturan a la vez.
- El periodo del reloj tiene que superar el retardo de la **ruta crítica**. La potencia, que crece con la frecuencia y con el cuadrado de la tensión, frenó la subida de los GHz.
- Un **registro** son n *flip-flops* con el mismo reloj; un **contador**, un registro más un sumador.
- La **RAM** es una matriz de celdas con un decodificador de direcciones. La **SRAM** (6 transistores, rápida, cara) se usa en registros y cachés; la **DRAM** (1 transistor y 1 condensador, densa, con refresco) en la memoria principal.
- Una **máquina de estados finitos** es un registro de estado más una función de transición. Está en la unidad de control de la CPU y en muchos programas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un contador hecho con un <i>latch</i> D en lugar de un <i>flip-flop</i> D no funciona?</summary>

Un contador realimenta su salida a través de un sumador. Con un *latch* transparente, el valor nuevo aparece en la salida, vuelve a entrar al sumador, se suma otra vez… mientras dure el permiso: el contador avanzaría un número imprevisible de pasos, según lo que tarde el sumador y lo que dure el pulso.

El *flip-flop* rompe el bucle: su salida solo cambia en el flanco, así que el sumador tiene un ciclo entero para estabilizarse y su resultado se captura una sola vez. Por eso los registros de una CPU son *flip-flops*.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe una máquina de estados que acepte cadenas de dígitos con un punto decimal opcional (<code>"12"</code>, <code>"3.5"</code>, <code>".5"</code>), y rechace <code>"1.2.3"</code>, <code>"."</code> o <code>"abc"</code></summary>

Los estados dicen qué llevas leído: nada, dígitos de la parte entera, el punto sin dígitos detrás, o dígitos de la parte decimal. Al final se acepta si el estado es uno de los «buenos», es decir, si has leído al menos un dígito:

```python
def clase(c):
    return "dígito" if c.isdigit() else "punto" if c == "." else "otro"

NUMERO = {
    ("inicio", "dígito"): "entero", ("inicio", "punto"): "punto",
    ("entero", "dígito"): "entero", ("entero", "punto"): "decimal",
    ("punto", "dígito"): "decimal", ("decimal", "dígito"): "decimal",
}

def es_numero(texto):
    estado = "inicio"
    for c in texto:
        estado = NUMERO.get((estado, clase(c)), "error")
        if estado == "error":
            return False
    return estado in ("entero", "decimal")

print([es_numero(t) for t in ["12", "3.5", ".5", "7.", "1.2.3", ".", "abc", ""]])  # => [True, True, True, True, False, False, False, False]
```

Las transiciones que no están en la tabla llevan al estado `error`, del que no se sale. `"7."` se acepta porque `("entero", "punto")` lleva a `decimal`; para rechazarlo haría falta un estado más. Así funciona por dentro una expresión regular.
</details>

<details class="ej" markdown="1">
<summary>3. El endpoint <code>PATCH /pedidos/{id}</code> de tu API permite cambiar el estado a cualquier valor, y han aparecido pedidos enviados sin pagar. ¿Cómo lo arreglarías con lo de este capítulo?</summary>

El ciclo de vida de un pedido es una máquina de estados, pero el código la trata como un campo libre. Hazla explícita: una tabla con las transiciones permitidas y una única función que la consulte antes de guardar.

```python
PERMITIDAS = {
    "pendiente": {"pagado", "cancelado"},
    "pagado": {"enviado", "cancelado"},
    "enviado": {"entregado"},
    "entregado": set(),
    "cancelado": set(),
}

def cambiar_estado(actual, nuevo):
    if nuevo not in PERMITIDAS[actual]:
        raise ValueError(f"no se puede pasar de {actual} a {nuevo}")
    return nuevo

print(cambiar_estado("pagado", "enviado"))  # => enviado
try:
    cambiar_estado("pendiente", "enviado")
except ValueError as error:
    print(error)  # => no se puede pasar de pendiente a enviado
```

El endpoint llama a esa función y traduce el `ValueError` en un 409. Como en el hardware, el estado solo cambia por las transiciones de la tabla. Contra dos peticiones simultáneas, la escritura debería comprobar además el estado anterior (`UPDATE … WHERE estado = 'pagado'`).
</details>
