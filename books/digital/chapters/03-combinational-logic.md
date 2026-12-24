# Lógica combinacional con chips reales

Una función lógica en el papel es instantánea. Montada con chips tarda decenas de nanosegundos, cada camino tarda distinto y, mientras tanto, la salida puede valer algo que la tabla de verdad no permite. Casi siempre da igual; la vez que no, un contador cuenta de más o un periférico recibe una orden que nadie le dio.

Este capítulo va de la tabla de verdad al circuito montado (mapas de Karnaugh, todo con NAND, las patillas de los chips 74HC, el decodificador 74HC138 y el multiplexor 74HC151) y luego al tiempo: el retardo de propagación, la ruta crítica y los *glitches*, pulsos espurios de un circuito correcto en el papel.

## Del álgebra a la placa

El álgebra de Boole (AND ·, OR +, NOT A', De Morgan) la viste en *Cómo funciona un ordenador* (capítulo 6). Aquí la pregunta es práctica: ¿qué chips compro, cómo los cableo y cuánto tarda? Un circuito **combinacional** depende solo de sus entradas *ahora*, sin memoria, y se diseña en tres pasos: **tabla de verdad**, **expresión** simplificada y **montaje**. El ejemplo: un dígito BCD (0 a 9 en 4 bits, A el más significativo) entra por cuatro cables y un LED debe encenderse si es primo.

## Tabla de verdad y suma de productos

De las 16 combinaciones, 10 a 15 no son BCD válidos y no llegan nunca: en ellas la salida **no importa** (*don't care*, X) y podemos elegirla como convenga.

```python
primos = {2, 3, 5, 7}
tabla = {n: int(n in primos) for n in range(10)}

def bits(n):
    return tuple(int(c) for c in f"{n:04b}")  # (A, B, C, D)

print([n for n, f in tabla.items() if f])  # => [2, 3, 5, 7]
```

La forma directa es la **suma de productos**: un AND por cada fila con salida 1 y un OR de todos:

```text
F = A'B'CD' + A'B'CD + A'BC'D + A'BCD
```

Correcta, pero son tres o cuatro chips. Simplificar ahorra chips, cables y retardo.

## Mapas de Karnaugh

Un **mapa de Karnaugh** es la tabla dibujada para que dos casillas vecinas difieran en un solo bit: filas y columnas en **código Gray** (00, 01, 11, 10), con el mapa enrollado (la primera columna es vecina de la última). Dos unos vecinos se agrupan porque el bit que cambia no importa (X·Y + X·Y' = X); los grupos son rectángulos de 1, 2, 4 u 8 casillas, y cuanto más grandes, menos variables quedan.

![Mapa de Karnaugh de 4 por 4 con las filas AB y las columnas CD en código Gray (00, 01, 11, 10). Cada casilla lleva su número de fila de la tabla: fila AB = 00, casillas 0, 1, 3 y 2 con valores 0, 0, 1, 1; fila 01, casillas 4, 5, 7 y 6 con 0, 1, 1, 0; fila 11, casillas 12, 13, 15 y 14, todas X (no importan); fila 10, casillas 8, 9, 11 y 10 con 0, 0, X, X. Un recuadro azul agrupa las casillas 5, 7, 13 y 15 (B = 1 y D = 1): término BD. Un grupo amarillo, partido en dos trozos abiertos hacia el borde porque el mapa se enrolla, agrupa las casillas 2 y 3 de la fila de arriba con las 11 y 10 de la de abajo (B = 0 y C = 1): término B'C. Resultado: F = B'C + BD.](figures/03-karnaugh-primes.svg "El mapa de «dígito primo» con sus dos grupos")

Usando las X como unos donde convenga:

- Las casillas 2, 3, 10 y 11 (columnas CD = 11 y 10 de las filas AB = 00 y 10) forman un cuadrado de 4: ahí B = 0 y C = 1, y A y D cambian. Término: **B'C**.
- Las casillas 5, 7, 13 y 15 (columnas CD = 01 y 11 de las filas AB = 01 y 11): ahí B = 1 y D = 1. Término: **BD**.

```text
F = B'C + BD
```

Dos términos de dos variables, y A ha desaparecido gracias a las X. Un mapa a mano se equivoca con facilidad: se comprueba contra la tabla.

```python
def f_min(a, b, c, d):
    return int((not b and c) or (b and d))

print(all(f_min(*bits(n)) == tabla[n] for n in range(10)))  # => True
```

Con más de cinco o seis variables se usan programas (Quine–McCluskey, los sintetizadores de los FPGA), con la misma idea: agrupar términos que difieren en un bit.

## Todo con NAND

Con NAND se construye cualquier función, y en la práctica importa por las compras: un 74HC00 (cuatro NAND) basta para la función entera. Por De Morgan, AND seguido de OR equivale a NAND seguido de NAND (X·Y + Z·W = ((X·Y)'·(Z·W)')'), y B' es un NAND con las entradas unidas:

```python
from itertools import product

def nand(x, y):
    return int(not (x and y))

def f_nand(a, b, c, d):
    nb = nand(b, b)                         # B'
    return nand(nand(nb, c), nand(b, d))    # (B'C + BD) con NAND

print(all(f_nand(*v) == f_min(*v) for v in product((0, 1), repeat=4)))  # => True
```

Cuatro NAND, un 74HC00, y la misma función en las 16 combinaciones.

## Los chips y sus patillas

Los 74HC de cuatro puertas de dos entradas comparten patillaje en DIP de 14 (hojas de TI del 74HC00, 08, 32 y 86):

![Patillaje de un chip DIP-14 visto desde arriba, con la muesca arriba. Lado izquierdo, de la patilla 1 a la 7: 1A, 1B, 1Y, 2A, 2B, 2Y y GND. Lado derecho, de la 14 arriba a la 8 abajo: VCC, 4B, 4A, 4Y, 3B, 3A y 3Y. A la derecha, los chips que lo comparten: 74HC00 (NAND), 74HC08 (AND), 74HC32 (OR) y 74HC86 (XOR).](figures/03-quad-gate-dip14.svg "Patillaje común de los 74HC00, 08, 32 y 86")

El 74HC02 (NOR) es la excepción, con salidas y entradas en otro orden, y el 74HC04 tiene seis inversores: mira siempre la hoja del chip concreto.

**74HC138, decodificador de 3 a 8.** Selección A (patilla 1, bit bajo), B (2) y C (3); ocho salidas Y0–Y7 **activas a nivel bajo**; habilitaciones G1 (activa alta, patilla 6), G2A y G2B (activas bajas, 4 y 5): si no se cumplen las tres, todas las salidas quedan a 1 (TI SCLS107G). Sirve para **seleccionar periféricos**: tres bits de dirección eligen cuál de ocho chips atiende el bus por su *chip select* activo bajo (capítulo 21).

```python
def hc138(c, b, a, g1=1, g2a=0, g2b=0):
    salidas = [1] * 8
    if g1 and not g2a and not g2b:
        salidas[4 * c + 2 * b + a] = 0
    return salidas

print(hc138(1, 0, 1))  # => [1, 1, 1, 1, 1, 0, 1, 1]
print(hc138(1, 0, 1, g2a=1))  # => [1, 1, 1, 1, 1, 1, 1, 1]
```

**74HC151, multiplexor de 8 a 1.** Datos D0–D7, selección A, B, C (A el bit bajo), salida Y y su complemento W; G (*strobe*, patilla 7) alto lo desactiva (TI SCLS110F). Un multiplexor **implementa cualquier función** de sus variables de selección: las variables a la selección y cada entrada de datos a 0 o a 1 según la tabla. La nuestra solo depende de B, C y D:

```python
def hc151(datos, c, b, a, g=0):
    return 0 if g else datos[4 * c + 2 * b + a]

datos = [f_min(0, b, c, d) for b, c, d in product((0, 1), repeat=3)]
print(datos)  # => [0, 0, 1, 1, 0, 1, 0, 1]
print(all(hc151(datos, *bits(n)[1:]) == tabla[n] for n in range(10)))  # => True
```

D2, D3, D5 y D7 a VCC, las demás a masa: sin mapas ni puertas. Así funcionan las LUT (tablas de consulta) de un FPGA.

## El retardo de propagación

La hoja de datos da el **t_pd**: del cruce del 50 % en la entrada al cruce del 50 % en la salida, con 50 pF de carga. A 4,5 V (TI, tablas de *switching characteristics*):

| Chip | Camino | t_pd típico | máx. 25 °C | máx. −40…85 °C |
|---|---|---|---|---|
| 74HC00 (NAND) | A o B → Y | 9 ns | 18 ns | 23 ns |
| 74HC04 (NOT) | A → Y | 9 ns | 19 ns | 24 ns |
| 74HC08 (AND) | A o B → Y | 10 ns | 20 ns | 25 ns |
| 74HC32 (OR) | A o B → Y | 10 ns | 20 ns | 25 ns |
| 74HC86 (XOR) | A o B → Y | 12 ns | 20 ns | 25 ns |
| 74HC138 | A, B, C → Y | 18 ns | 36 ns | 45 ns |
| 74HC151 | A, B, C → Y | 30 ns | 50 ns | 63 ns |

El **típico** es lo que verás casi siempre, sin garantía; el **máximo** es lo garantizado, y con él se diseña. Crece con la temperatura y baja con la tensión (a 2 V, el 74HC00 llega a 90 ns). En serie, **se suman**: el detector con el 74HC00 atraviesa tres NAND en el peor camino, hasta 3 × 18 = 54 ns a 25 °C; el 74HC151, hasta 50 ns.

## La ruta crítica

El camino más lento manda: es la **ruta crítica**, que fija cuándo es válida la salida (y, en el capítulo 4, la velocidad del reloj). La llegada a una puerta es la de su entrada más tardía más su retardo. Un sumador completo con 74HC86, 08 y 32 (S = A ⊕ B ⊕ Cin, Cout = A·B + Cin·(A ⊕ B)), con los máximos a 25 °C:

```python
retardo = {"xor": 20, "and": 20, "or": 20}
circuito = {  # salida: (tipo de puerta, entradas)
    "p": ("xor", ["a", "b"]),
    "s": ("xor", ["p", "cin"]),
    "g": ("and", ["a", "b"]),
    "t": ("and", ["p", "cin"]),
    "cout": ("or", ["g", "t"]),
}

def llegada(senal):
    if senal not in circuito:
        return 0, [senal]
    tipo, entradas = circuito[senal]
    t, ruta = max((llegada(e) for e in entradas), key=lambda x: x[0])
    return t + retardo[tipo], ruta + [senal]

print(llegada("s"))  # => (40, ['a', 'p', 's'])
print(llegada("cout"))  # => (60, ['a', 'p', 't', 'cout'])
```

El acarreo tarda 60 ns; en cascada, cada bit espera al anterior y la ruta crece con los bits: el sumador lento de *Cómo funciona un ordenador* (capítulo 6) con nanosegundos de verdad.

## *Glitches*: el pulso que no está en la tabla

Un multiplexor de 2 a 1 con puertas: F = A·B + A'·C. Con B = C = 1 debería dar siempre 1. Pero al bajar A, el término A·B se apaga en 10 ns y A'·C se enciende en 9 + 10 ns (inversor y AND): unos nanosegundos con los dos a 0, y la salida cae. Es un **glitch** o **azar estático**. En un modelo sencillo, cada puerta copia a su salida lo que veían sus entradas hace su retardo (típico); el capítulo 7 construye un simulador por eventos de verdad:

```python
def simula(fin, entradas, puertas):
    s = {n: [v(t) for t in range(fin)] for n, v in entradas.items()}
    for nombre, f, ins, d in puertas:  # en orden: cada puerta usa señales ya calculadas
        s[nombre] = [f(*(s[i][max(t - d, 0)] for i in ins)) for t in range(fin)]
    return s

def cambios(onda):  # (instante en ns, nuevo valor)
    return [(0, onda[0])] + [(t, v) for t, v in enumerate(onda) if t and v != onda[t - 1]]

entradas = {"a": lambda t: 1 if t < 20 else 0, "b": lambda t: 1, "c": lambda t: 1}
mux = [
    ("na", lambda x: 1 - x, ["a"], 9),            # 74HC04
    ("x", lambda x, y: x & y, ["a", "b"], 10),     # 74HC08
    ("y", lambda x, y: x & y, ["na", "c"], 10),    # 74HC08
    ("f", lambda x, y: x | y, ["x", "y"], 10),     # 74HC32
]
print(cambios(simula(80, entradas, mux)["f"]))  # => [(0, 1), (40, 0), (49, 1)]
```

A cambia en t = 20 ns y la salida cae de t = 40 a t = 49: un pulso de 9 ns, la diferencia entre los dos caminos (el inversor). A un LED le da igual; a algo que reacciona a **flancos** (el reloj de un contador, una interrupción, el *chip select* de una memoria), no. No es teórico: TI documenta que la salida RCO de su 74HC161 en cascada produce un pulso espurio de 7 a 12 ns por una carrera interna, «común a todos los fabricantes de HC evaluados», y por eso limita esa cascada a 18 MHz (SCLS297D, «Application information»; capítulo 4).

## Cómo se evitan

**Con el término de consenso.** El glitch nace en la frontera entre dos grupos del mapa que no se solapan. El **término de consenso** B·C la cubre: vale 1 con B = C = 1, valga lo que valga A, y sujeta la salida mientras los otros se relevan. Redundante en lógica, necesario en eléctrica:

```python
con_consenso = mux + [
    ("z", lambda x, y: x & y, ["b", "c"], 10),
    ("f2", lambda x, y, z: x | y | z, ["x", "y", "z"], 10),
]
print(cambios(simula(80, entradas, con_consenso)["f2"]))  # => [(0, 1)]
```

Ni un cambio (el OR de tres entradas son dos OR en cadena). El inconveniente: hay que encontrar cada frontera, y solo cubre cambios de una entrada a la vez.

**Mirando la salida solo cuando está quieta.** Un **reloj** marca cuándo se lee, y entre flancos la lógica tiene tiempo de terminar de dar tumbos: el **diseño síncrono** del capítulo 4, por el que funciona una CPU llena de glitches. Un microcontrolador muestrea igual sus entradas (capítulo 12).

## En la mesa

Vas a montar un **semisumador**: S = A ⊕ B con un 74HC86 y C = A·B con un 74HC08, con dos interruptores de entrada y dos LED. Alimentación: 5 V de la placa Arduino. Material: los dos chips, dos interruptores (o pulsadores), dos resistencias de 10 kΩ, dos de 1 kΩ, dos LED y dos condensadores de 100 nF.

![Esquema eléctrico del semisumador. Dos entradas iguales, A y B: +5 V, un interruptor y el nodo de la entrada, con una resistencia de pull-down de 10 kΩ a masa (sin pulsar, la entrada lee 0). A va a la patilla 1 (1A) y B a la 2 (1B) de un 74HC86 y también de un 74HC08. En cada chip, la patilla 3 (1Y) va a una resistencia de 1 kΩ y a un LED con el cátodo a masa: el del 74HC86 es S y el del 74HC08 es C. Los dos chips tienen la patilla 14 (VCC) a +5 V con un condensador de 100 nF a masa, la 7 (GND) a masa y las entradas sin usar, patillas 4, 5, 9, 10, 12 y 13, a masa.](figures/03-half-adder-bench.svg "Semisumador: S con un 74HC86 y C con un 74HC08")

Recorre las cuatro combinaciones: S luce con una sola entrada a 1, C con las dos. Con la V_OH del 74HC86 a 4,5 V (de 3,98 V con 4 mA a 4,4 V con 20 µA, SCLS100F) y un LED rojo de unos 2 V, cada LED encendido lleva entre 2 y 2,4 mA (como en el capítulo 2), lejos de los ±25 mA por salida; la salida baja queda por debajo de 0,26 V.

Con el analizador lógico en S y C, intenta cambiar las dos entradas a la vez: nunca lo conseguirás del todo (los interruptores se mueven con milisegundos de diferencia, y rebotan: capítulo 4), y verás estados intermedios en S. También las entradas cambian en momentos distintos.

## Avería

Alguien monta el multiplexor de la sección de *glitches* (F = A·B + A'·C con 74HC04, 08 y 32) y lleva F al reloj de un contador 74HC161, que avanza cuando F sube. Con B = C = 1, al mover A de 1 a 0 el contador avanza a veces; de 0 a 1, nunca. El LED de F siempre está encendido, y el analizador, a 24 MHz, unas veces enseña un pulso a 0 de una muestra y otras nada.

<details class="ej" markdown="1">
<summary>¿Qué pasa, por qué solo en un sentido y por qué el analizador no siempre lo ve?</summary>

Es el **azar estático**: al bajar A, A·B se apaga antes de que A'·C se encienda (tiene el inversor en su camino), y F cae unos nanosegundos (9 con los retardos típicos). Ese flanco de subida de vuelta es el que cuenta el 161. **Solo al bajar A**, porque al subir A·B se enciende a los 10 ns y A'·C se apaga a los 19: un rato con los dos a 1, sin hueco.

**A veces sí y a veces no**, porque el 74HC161 garantiza capturar un reloj alto o bajo de al menos 16 ns (t_w a 4,5 V y 25 °C, SCLS297D): uno de 9 ns puede contar o no según el chip, la temperatura y la tensión. Y el analizador mira cada 41,7 ns: un pulso de 9 ns cae entre dos muestras unas cuatro de cada cinco veces. Que el analizador no vea nada no prueba que no haya nada (capítulo 19).

Arreglo: el **término de consenso** B·C (otra AND y otra OR) o, mejor, no usar una salida combinacional como reloj: muestrear F con un biestable y un reloj de verdad (capítulo 4).
</details>

## Resumen

- La **suma de productos** sale directa de la tabla de verdad; un **mapa de Karnaugh** (en código Gray) agrupa unos vecinos para simplificarla, y las combinaciones que **no importan** ayudan. Comprueba siempre contra la tabla completa.
- Con NAND se hace cualquier función: AND seguido de OR equivale a NAND seguido de NAND. Un multiplexor implementa cualquier función de sus variables de selección.
- El 74HC138 elige una de ocho salidas activas bajas (selección de periféricos); el 74HC151 elige una de ocho entradas.
- El **retardo de propagación** (t_pd) se diseña con el **máximo** de la hoja de datos, crece con la temperatura y la carga y baja con la tensión; en serie, se suma. El camino más lento es la **ruta crítica**.
- Dos caminos de distinto retardo hasta una salida producen **glitches**: pulsos que no están en la tabla. Se eliminan con el **término de consenso** o se ignoran leyendo la salida solo en el flanco de un reloj.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué en un mapa de Karnaugh las columnas van en el orden 00, 01, 11, 10 y no 00, 01, 10, 11?</summary>

Porque la simplificación exige que dos casillas **vecinas** difieran en un solo bit (X·Y + X·Y' = X). En orden binario, 01 y 10 quedarían juntas y difieren en dos bits. El código Gray cambia un bit en cada paso, incluido el salto 10 → 00: por eso el mapa está enrollado.
</details>

<details class="ej" markdown="1">
<summary>2. Con el 74HC151, implementa la función «mayoría de tres» (vale 1 si al menos dos de A, B y C valen 1) y comprueba qué entradas de datos van a VCC.</summary>

Las tres variables van a la selección (C del chip = A, B = B, A del chip = C) y cada entrada de datos Dn copia la fila n de la tabla:

```python
def mayoria(a, b, c):
    return int(a + b + c >= 2)

datos_m = [mayoria(a, b, c) for a, b, c in product((0, 1), repeat=3)]
print(datos_m)  # => [0, 0, 0, 1, 0, 1, 1, 1]
print(all(hc151(datos_m, *v) == mayoria(*v) for v in product((0, 1), repeat=3)))  # => True
```

D3, D5, D6 y D7 a VCC; el resto y G, a masa. La tabla *es* el circuito. El precio: hasta 50 ns de retardo, frente a 40 ns de un AND-OR de dos niveles.
</details>

<details class="ej" markdown="1">
<summary>3. Un 74HC138 genera el chip select (activo bajo) de una memoria a partir de tres líneas de dirección de un microcontrolador. La memoria a veces recibe escrituras que nadie ha hecho. ¿Qué sospechas y cómo lo arreglas?</summary>

Al cambiar de dirección, las tres líneas no cambian a la vez y los caminos del 138 tardan distinto: durante unos nanosegundos puede bajar la salida de *otro* dispositivo. Un glitch en un *chip select*, y si coincide con la escritura activa, esa memoria acepta el dato.

El arreglo es una habilitación: la señal de escritura (o de «dirección válida») a G2A o G2B, para que el 138 solo active salidas con las direcciones ya quietas. Es la idea del diseño síncrono, y para eso (y para encadenar 138) tiene tres habilitaciones.
</details>
