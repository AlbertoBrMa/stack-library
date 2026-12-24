# Puertas lógicas

En la primera parte has visto que todo lo que guarda un ordenador son bits. Pero un bit guardado no hace nada: alguien tiene que **sumar** dos enteros, comparar dos caracteres o decidir si se salta a otra instrucción. Ese alguien es un circuito hecho de piezas diminutas que solo saben dejar pasar la corriente o cortarla.

En este capítulo vas a subir desde ese interruptor hasta una ALU de 16 bits, la parte de la CPU que hace las cuentas. Verás que basta **un único tipo de puerta**, la NAND, para construir todas las demás, cómo se suma con puertas, por qué un sumador sencillo es lento y cómo se resta con el mismo circuito gracias al complemento a dos (capítulo 2). Todo lo simularás en Python con funciones que solo usan `nand`, comprobadas con tablas de verdad completas.

## El transistor como interruptor

El problema de partida es físico: necesitamos algo que represente un 0 o un 1 y que **un bit pueda controlar a otro bit**. Un interruptor de la luz guarda un estado, pero lo mueve tu dedo. Queremos uno que se accione con una señal eléctrica, para que la salida de uno pueda mover el siguiente.

Eso es un **transistor**. El de los chips actuales es el **MOSFET**, y para este libro basta con verlo como un interruptor con tres patas:

![Símbolo de un transistor nMOS con sus tres patas: el drenador arriba, la fuente abajo y la puerta (control) a un lado. La puerta decide si la corriente puede pasar entre fuente y drenador.](figures/06-mosfet-switch.svg "El MOSFET, un interruptor de tres patas")

Con tensión alta en la **puerta** (*gate*), conduce: el interruptor está cerrado; con tensión baja, no. Hay dos sabores complementarios: el **nMOS** conduce con la puerta alta y el **pMOS** con la puerta baja. Los chips combinan los dos (tecnología **CMOS**) de forma que, en reposo, casi no pasa corriente: el procesador gasta energía sobre todo **al conmutar**, y por eso consume más cuanto más rápido va (capítulo 20).

¿Por qué dos estados y no diez? Porque la tensión real nunca es exacta: hay ruido y variaciones. Con dos niveles, «cerca de 0 V» y «cerca de la alimentación», hay mucho margen entre ambos, y cada puerta **regenera** la señal: aunque le llegue un 1 algo degradado, produce un 1 limpio. 

## De interruptores a puertas

Una **puerta lógica** es un circuito de unos pocos transistores que calcula una función de uno o dos bits. Se describe con su **tabla de verdad**: la salida para cada combinación de entradas.

Dos transistores en **serie** solo dejan pasar la corriente si conducen los dos: eso es un **Y**. En **paralelo**, basta con que conduzca uno: eso es un **O**. Con esa idea se construyen las puertas básicas:

```text
 a b | NOT a | AND | OR | NAND | NOR | XOR
-----+-------+-----+----+------+-----+-----
 0 0 |   1   |  0  |  0 |   1  |  1  |  0
 0 1 |   1   |  0  |  1 |   1  |  0  |  1
 1 0 |   0   |  0  |  1 |   1  |  0  |  1
 1 1 |   0   |  1  |  1 |   0  |  0  |  0
```

- **NOT** invierte. En CMOS son dos transistores: un pMOS hacia la alimentación y un nMOS hacia tierra; la entrada cierra uno y abre el otro.
- **NAND** («no Y») vale 0 solo si las dos entradas son 1. En CMOS son cuatro transistores: dos nMOS en serie y dos pMOS en paralelo. La **AND** es una NAND seguida de una NOT (seis transistores): en CMOS, la inversión sale gratis y la puerta natural es la NAND.
- **OR**, **NOR** y **XOR** («o exclusivo»: 1 si las entradas son distintas) completan la familia.

Son las operaciones `&`, `|`, `^` y `~` del capítulo 5. Allí operaban sobre los 64 bits de un entero a la vez; aquí verás que cada bit pasa por su propia puerta, todas a la vez.

## NAND es universal

Sorprendente: **con NAND, y solo con NAND, se puede construir cualquier otra puerta**, y por tanto cualquier circuito digital. Fabricar con un único bloque repetido millones de veces es más sencillo, y a nosotros nos permite simular todo a partir de una sola función primitiva:

```python
from itertools import product

def nand(a, b):
    return 0 if a == 1 and b == 1 else 1

def tabla(puerta, entradas=2):
    """Salida de la puerta para todas las combinaciones de entradas."""
    return [puerta(*bits) for bits in product((0, 1), repeat=entradas)]

print(tabla(nand))  # => [1, 1, 1, 0]
```

`product((0, 1), repeat=2)` genera `(0, 0)`, `(0, 1)`, `(1, 0)` y `(1, 1)`, las filas de la tabla en orden. A partir de aquí, **ninguna puerta usa operadores de Python**: solo llaman a `nand`.

```python
def not_(a):
    return nand(a, a)              # NAND(a, a) = NOT a

def and_(a, b):
    return not_(nand(a, b))        # negar la negación

def or_(a, b):
    return nand(not_(a), not_(b))  # De Morgan (ahora lo vemos)

def nor(a, b):
    return not_(or_(a, b))

def xor(a, b):
    n = nand(a, b)
    return nand(nand(a, n), nand(b, n))

print(tabla(not_, 1))  # => [1, 0]
print(tabla(and_), tabla(or_))  # => [0, 0, 0, 1] [0, 1, 1, 1]
print(tabla(nor), tabla(xor))  # => [1, 0, 0, 0] [0, 1, 1, 0]
```

El guion bajo final evita chocar con las palabras reservadas de Python. Estas tablas son **pruebas exhaustivas**: con cuatro casos, comprobarlos todos demuestra que la puerta es correcta, un lujo que casi nunca tienes con el software. (NOR también es universal: el ordenador de guiado del Apolo estaba hecho casi solo de puertas NOR.)

## Álgebra de Boole, lo justo

Para razonar sobre circuitos (y sobre las condiciones de tu código) hay un álgebra de dos valores, debida a George Boole. Además de reglas evidentes como `a AND 1 = a`, `a OR 1 = 1` o `NOT (NOT a) = a`, las dos más útiles son las **leyes de De Morgan**:

```text
NOT (a AND b) = (NOT a) OR (NOT b)
NOT (a OR b)  = (NOT a) AND (NOT b)
```

Para negar un «y», niega cada parte y cámbialo por un «o», y al revés. Es lo que hicimos en `or_`: `NOT ((NOT a) AND (NOT b))` es, por De Morgan, `a OR b`. Las tablas lo confirman:

```python
def de_morgan_1(a, b):
    return not_(and_(a, b)) == or_(not_(a), not_(b))

def de_morgan_2(a, b):
    return not_(or_(a, b)) == and_(not_(a), not_(b))

print(all(tabla(de_morgan_1)), all(tabla(de_morgan_2)))  # => True True
```

La consecuencia práctica está en las condiciones que escribes y revisas a diario. Estas dos son equivalentes:

```py
if not (usuario is None or usuario.bloqueado):
    ...
if usuario is not None and not usuario.bloqueado:
    ...
```

Cuando alguien «simplifica» una condición negada, De Morgan te dice si es correcta (ejercicio 3).

## Elegir y dirigir: multiplexor y decodificador

Con puertas se forman **circuitos combinacionales**: su salida depende solo de las entradas de ese momento, sin memoria. Dos aparecen por todas partes en una CPU.

El **multiplexor** (*mux*) es un selector: si la entrada de selección `s` es 0, la salida es `a`; si es 1, es `b`. Un `b if s else a` con puertas:

```python
def mux(a, b, s):
    return or_(and_(a, not_(s)), and_(b, s))

casos = list(product((0, 1), repeat=2))
print(all(mux(a, b, 0) == a and mux(a, b, 1) == b for a, b in casos))  # => True
```

Con multiplexores en árbol se elige entre 2^n entradas con n bits de selección. Así elige una CPU qué registro lee una instrucción o qué resultado de la ALU se queda.

El **decodificador** hace lo contrario: recibe un número de n bits y activa **una sola** de sus 2^n salidas. Cada salida es una AND que reconoce un patrón:

```python
def decodificador_2a4(s1, s0):
    n1, n0 = not_(s1), not_(s0)
    return [and_(n1, n0), and_(n1, s0), and_(s1, n0), and_(s1, s0)]

print([decodificador_2a4(s1, s0) for s1, s0 in casos])  # => [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
```

La RAM usa uno para activar la fila de la dirección pedida (capítulo 7), y la unidad de control, para convertir el código de operación de una instrucción en señales (capítulo 8).

## Sumar con puertas: semisumador y sumador completo

Ahora el plato fuerte: **sumar**. Empieza por dos bits:

```text
 a b | acarreo suma
-----+-------------
 0 0 |    0     0
 0 1 |    0     1
 1 0 |    0     1
 1 1 |    1     0      (1 + 1 = 10 en binario)
```

La **suma** es exactamente la XOR y el **acarreo**, la AND. Ese circuito es el **semisumador** (*half adder*). Pero para números de varios bits cada columna recibe además el acarreo de la anterior (el «me llevo una»), así que hay que sumar **tres** bits. Un **sumador completo** (*full adder*) se hace con dos semisumadores y una OR:

```python
def semisumador(a, b):
    return xor(a, b), and_(a, b)   # (suma, acarreo)

def sumador_completo(a, b, acarreo_entrada):
    s1, c1 = semisumador(a, b)
    suma, c2 = semisumador(s1, acarreo_entrada)
    return suma, or_(c1, c2)

# Prueba exhaustiva: las 8 combinaciones, contra la suma de Python
casos3 = list(product((0, 1), repeat=3))
print(all(sumador_completo(a, b, c) == ((a + b + c) % 2, (a + b + c) // 2) for a, b, c in casos3))  # => True
```

Los dos acarreos intermedios nunca valen 1 a la vez (si `a` y `b` son 1, `s1` es 0 y el segundo semisumador no se lleva nada), así que una OR basta para combinarlos.

![Esquema del sumador completo con puertas. Las entradas a y b van a una XOR, cuya salida es s1, y a una AND, cuya salida es c1. s1 y el acarreo_entrada van a una segunda XOR, cuya salida es la suma, y a una segunda AND, cuya salida es c2. Una OR combina c1 y c2 y da el acarreo de salida. Cada pareja XOR y AND es un semisumador.](figures/06-full-adder.svg "El sumador completo: dos semisumadores y una OR")

## Un sumador de 16 bits en cascada

Para sumar dos números de 16 bits, pon 16 sumadores completos en fila y conecta el acarreo de salida de cada uno al de entrada del siguiente. El acarreo avanza como una ola de derecha a izquierda; de ahí su nombre, ***ripple carry adder***:

![Diagrama de bloques del sumador en cascada: tres sumadores completos (SC) en fila, el del bit 15 a la izquierda, el del bit 1 en el centro y el del bit 0 a la derecha; entre el del bit 1 y el del 15 hay una flecha discontinua que representa los sumadores 2 a 14. Cada SC recibe desde arriba sus dos bits (a15 y b15, a1 y b1, a0 y b0) y saca por abajo su bit de suma (s15, s1, s0). El acarreo de entrada entra por la derecha en el SC del bit 0, el acarreo de salida de cada SC va al de su izquierda, y el del SC del bit 15 sale por la izquierda como acarreo de salida: el acarreo avanza de derecha a izquierda.](figures/06-ripple-adder.svg "El sumador de 16 bits en cascada: el acarreo pasa de un sumador al siguiente")

Para pasar de un entero a su lista de bits y al revés usamos operadores de Python: eso **no es parte del circuito**, es el cableado. El bit 0 va en la posición 0:

```python
def a_bits(x, n=16):
    return [(x >> i) & 1 for i in range(n)]

def de_bits(bits):
    return sum(bit << i for i, bit in enumerate(bits))

def sumador(a, b, acarreo=0):
    """Suma dos listas de bits del mismo tamaño. Devuelve (bits, acarreo final)."""
    resultado = []
    for bit_a, bit_b in zip(a, b):
        s, acarreo = sumador_completo(bit_a, bit_b, acarreo)
        resultado.append(s)
    return resultado, acarreo

bits, acarreo = sumador(a_bits(1234), a_bits(4321))
print(de_bits(bits), acarreo)  # => 5555 0
bits, acarreo = sumador(a_bits(65535), a_bits(1))
print(de_bits(bits), acarreo)  # => 0 1
```

La segunda suma es el desbordamiento del capítulo 2 visto desde dentro: `65535 + 1` necesita 17 bits, el sumador solo tiene 16 salidas y el bit que sobra sale por el **acarreo final**. La aritmética de una CPU es módulo 2^16 (o 2^64) porque no hay más cables. Ese acarreo se guarda en un *flag* (el *carry flag* de x86-64) que el código puede consultar.

Con 16 bits no podemos probarlo todo (2^32 casos); probamos **todas** las combinaciones con 4 bits y una muestra aleatoria con 16.

```python
import random

exhaustivo_4 = all(
    sumador(a_bits(a, 4), a_bits(b, 4), c) == (a_bits((a + b + c) % 16, 4), (a + b + c) // 16)
    for a in range(16) for b in range(16) for c in (0, 1))
rng = random.Random(6)
pares = [(rng.randrange(65536), rng.randrange(65536)) for _ in range(2000)]
muestra_16 = all(de_bits(sumador(a_bits(a), a_bits(b))[0]) == (a + b) % 65536 for a, b in pares)
print(exhaustivo_4, muestra_16)  # => True True
```

## Por qué el sumador en cascada es lento

En un chip, cada puerta tarda un poco en cambiar su salida desde que cambian sus entradas: su **retardo de propagación**, de unos pocos picosegundos en un proceso moderno. Lo que importa no es cuántas puertas hay, sino cuántas hay **en fila** en el camino más largo de la entrada a la salida: la **ruta crítica**.

Podemos medirla sin tocar ninguna puerta. Todas llaman a `nand` por su nombre global, así que si la sustituimos por una versión que trabaja con parejas `(valor, instante)`, cada puerta calculará también cuándo está lista su salida: el instante de su entrada más tardía, más uno.

```python
nand_logica = nand

def nand(a, b):
    (va, ta), (vb, tb) = a, b
    return nand_logica(va, vb), max(ta, tb) + 1

def retardo_sumador(n):
    cero = [(0, 0)] * n                     # todas las entradas listas en t = 0
    bits, acarreo = sumador(cero, cero, (0, 0))
    return max(t for _, t in bits + [acarreo])

print([retardo_sumador(n) for n in (1, 4, 8, 16, 32, 64)])  # => [7, 19, 35, 67, 131, 259]

nand = nand_logica   # volvemos a la NAND normal
```

Cada bit añade 4 retardos de NAND: el acarreo atraviesa los sumadores uno tras otro. Para 64 bits son 259. Con unos 10 picosegundos por puerta (un orden de magnitud razonable, no la cifra de un chip concreto), serían unos 2,6 nanosegundos, más de diez ciclos a 5 GHz. Y una CPU moderna suma dos enteros de 64 bits en **un ciclo**.

La solución es calcular el acarreo **por adelantado**. Cada bit sabe, sin mirar el acarreo que le llega, si va a **generarlo** por sí solo (`g = a AND b`) o a **propagar** el que le llegue (`p = a XOR b`). Entonces:

```text
c1 = g0 OR (p0 AND c0)
c2 = g1 OR (p1 AND g0) OR (p1 AND p0 AND c0)
```

Cada acarreo depende solo de las entradas, así que todos se calculan a la vez: es el **sumador con acarreo anticipado** (*carry lookahead*). Agrupado en bloques y en árbol, su retardo crece con el **logaritmo** de los bits. Es un intercambio que verás a menudo: **más transistores a cambio de menos tiempo**. La ruta crítica decide a cuántos GHz puede ir un procesador (capítulo 7).

## Restar con el mismo sumador

No hace falta un restador. En complemento a dos (capítulo 2), `-b` es `NOT b + 1`, así que `a - b = a + (NOT b) + 1`. El `+ 1` sale gratis: es el **acarreo de entrada** del primer sumador, que al sumar vale 0. Y una XOR sirve de «inversor controlado»: `xor(b, 0)` es `b` y `xor(b, 1)` es `NOT b`. Con una sola señal `restar`, el sumador se convierte en sumador-restador:

```python
def sumador_restador(a, b, restar):
    b_preparado = [xor(bit, restar) for bit in b]
    return sumador(a, b_preparado, restar)

bits, _ = sumador_restador(a_bits(5000), a_bits(1234), 1)
print(de_bits(bits))  # => 3766
bits, _ = sumador_restador(a_bits(3), a_bits(5), 1)
print(de_bits(bits), de_bits(bits) - 65536)  # => 65534 -2
```

El circuito no sabe nada de signos: `3 - 5` produce el patrón `65534`, que leído con signo es `-2`. Por eso ganó el complemento a dos: **un solo circuito** suma y resta, con y sin signo.

## La ALU: calcular todo y elegir

La **ALU** (*Arithmetic Logic Unit*) es el bloque de la CPU que hace las operaciones. Recibe dos operandos y un código de operación, y devuelve el resultado y unos ***flags*** que lo describen. Su diseño más sencillo es sorprendente: **calcula todas las operaciones a la vez** y un multiplexor elige cuál sale. Calcular de más no cuesta tiempo, porque los circuitos trabajan en paralelo.

La nuestra tendrá 16 bits y cuatro operaciones, elegidas con dos bits: `00` suma, `01` resta, `10` AND y `11` XOR.

```python
def mux4(e0, e1, e2, e3, s1, s0):
    return mux(mux(e0, e1, s0), mux(e2, e3, s0), s1)

def alu(a, b, op1, op0):
    suma, _ = sumador_restador(a, b, op0)          # op0 = 1: resta
    y = [and_(x, w) for x, w in zip(a, b)]
    ox = [xor(x, w) for x, w in zip(a, b)]
    resultado = [mux4(s, s, w, x, op1, op0) for s, w, x in zip(suma, y, ox)]
    alguno = 0
    for bit in resultado:
        alguno = or_(alguno, bit)
    return resultado, not_(alguno), resultado[-1]  # resultado, Z, N
```

Los *flags* son los que tendrá la CPU de los capítulos 8 y 10: **Z** (*zero*) vale 1 si el resultado es 0 (una OR de todos los bits, negada) y **N** (*negative*) es el bit 15, que dice si el resultado es negativo leído con signo. La comprobamos contra Python:

```python
def prueba_alu(a, b, op):
    bits, z, n = alu(a_bits(a), a_bits(b), op >> 1, op & 1)
    esperado = [(a + b) % 65536, (a - b) % 65536, a & b, a ^ b][op]
    return de_bits(bits) == esperado and z == (esperado == 0) and n == (esperado >> 15)

operandos = pares[:300] + [(7, 7), (0, 0)]
print(all(prueba_alu(a, b, op) for a, b in operandos for op in range(4)))  # => True
bits, z, n = alu(a_bits(7), a_bits(7), 0, 1)   # 7 - 7
print(de_bits(bits), z, n)  # => 0 1 0
bits, z, n = alu(a_bits(3), a_bits(5), 0, 1)   # 3 - 5
print(de_bits(bits), z, n)  # => 65534 0 1
```

Restar y mirar Z dice si dos números son iguales; mirar N, si `3 < 5`. **Comparar es restar y mirar los *flags***. En el capítulo 8 verás que así se hacen los `if` y los bucles, y en el 9 que la instrucción `cmp` de x86-64 es una resta que tira el resultado y se queda con los *flags*.

La multiplicación va en un circuito aparte, un árbol de sumadores que suma el multiplicando desplazado por cada bit 1 del multiplicador y tarda unos pocos ciclos.

Como todo está hecho de una sola pieza, podemos contar cuántas hacen falta sustituyendo otra vez `nand`, ahora por una versión que cuenta sus llamadas:

```python
cuenta = 0

def nand(a, b):
    global cuenta
    cuenta += 1
    return nand_logica(a, b)

def coste(funcion, *args):
    global cuenta
    cuenta = 0
    funcion(*args)
    return cuenta

print(coste(sumador_completo, 0, 1, 1), coste(sumador, a_bits(0), a_bits(0)))  # => 15 240
print(coste(alu, a_bits(0), a_bits(0), 1, 0))  # => 833

nand = nand_logica
```

La ALU entera son 833 NAND, unos 3.300 transistores. Una CPU moderna tiene miles de millones, casi todos en cachés (capítulos 11 y 12) y en la maquinaria para ejecutar muchas instrucciones a la vez (capítulo 19): la ALU es la parte pequeña.

## Resumen

- Un **transistor MOSFET** es un interruptor controlado por tensión. Dos estados con mucho margen hacen el circuito robusto.
- Las **puertas** (NOT, AND, OR, NAND, NOR, XOR) se describen con tablas de verdad. **NAND es universal**: con ella sola se construye cualquier circuito.
- Las **leyes de De Morgan** sirven tanto para diseñar circuitos como para revisar condiciones en el código.
- El **multiplexor** elige una entrada; el **decodificador** activa una de 2^n salidas.
- El **semisumador** es una XOR y una AND; el **sumador completo** suma tres bits; en cascada suman números de n bits, y el acarreo final es el desbordamiento.
- La **ruta crítica** del sumador en cascada crece con los bits; el **acarreo anticipado** la acorta a costa de más puertas.
- **Restar** es sumar `NOT b` con acarreo de entrada 1: un circuito para sumar y restar, con y sin signo.
- La **ALU** calcula todas sus operaciones a la vez y un multiplexor elige. Sus *flags* **Z** y **N** permiten comparar restando.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>nand(a, a)</code> es un NOT y por qué la XOR no se puede hacer con una sola puerta básica?</summary>

Mira la tabla de NAND solo en las filas con entradas iguales: `NAND(0, 0) = 1` y `NAND(1, 1) = 0`. Si conectas la misma señal a las dos entradas, la salida es la contraria: un NOT.

La XOR vale 1 cuando las entradas son **distintas**, y eso exige combinar dos condiciones («`a` y no `b`» o «`b` y no `a`»). Con cuatro NAND: `n = NAND(a, b)`; `NAND(a, n)` vale 0 solo si `a = 1` y `b = 0`; `NAND(b, n)` vale 0 solo si `b = 1` y `a = 0`; y la NAND final vale 1 si cualquiera de las dos es 0, es decir, si las entradas son distintas.
</details>

<details class="ej" markdown="1">
<summary>2. Construye un comparador de igualdad de 16 bits con las puertas del capítulo y pruébalo</summary>

Dos números son iguales si **todos** sus bits coinciden, y un bit coincide cuando la XOR vale 0. Basta con hacer la XOR bit a bit, una OR de los resultados (¿hay alguna diferencia?) y negar:

```python
def iguales(a, b):
    diferente = 0
    for x, w in zip(a, b):
        diferente = or_(diferente, xor(x, w))
    return not_(diferente)

print(iguales(a_bits(1234), a_bits(1234)), iguales(a_bits(1234), a_bits(1235)))  # => 1 0
print(all(iguales(a_bits(a, 4), a_bits(b, 4)) == (a == b) for a in range(16) for b in range(16)))  # => True
```

Es el *flag* Z de una resta: por eso las CPU no necesitan un comparador aparte. La OR en cadena tiene 16 niveles; en árbol bastarían 4.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero «simplifica» <code>if not (pedido.pagado and pedido.enviado):</code> por <code>if not pedido.pagado and not pedido.enviado:</code> en una tarea que avisa de pedidos pendientes. ¿Es correcto?</summary>

No. Por De Morgan, `not (pagado and enviado)` es `(not pagado) or (not enviado)`: el pedido está pendiente si **le falta cualquiera** de las dos cosas. La versión «simplificada» usa `and`, así que solo avisa si le faltan **las dos**: un pedido pagado y sin enviar desaparecería del aviso.

Una tabla de verdad de cuatro filas lo demuestra:

```python
for pagado, enviado in product((False, True), repeat=2):
    original = not (pagado and enviado)
    simplificada = not pagado and not enviado
    if original != simplificada:
        print(pagado, enviado)
```

```text
False True
True False
```

Difieren justo en los pedidos a medias. Ante una condición negada y reescrita, aplica De Morgan.
</details>
