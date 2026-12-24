# Qué es un ordenador

Llevas años programando sobre una máquina que, en el fondo, no sabe hacer casi nada: sumar dos números, comparar si uno es cero, copiar unos bytes de un sitio a otro, saltar a otra instrucción. Todo lo demás (tu API, el navegador, la base de datos) son capas construidas encima de esas pocas operaciones. Este libro recorre esas capas de abajo arriba: de un bit a un programa que se ejecuta.

Este primer capítulo es el mapa. Vas a ver qué idea hace que una sola máquina sirva para cualquier cosa (el **programa almacenado**), qué piezas tiene un ordenador real, qué capas hay entre el transistor y tu código Python y qué órdenes de magnitud se manejan. Al final harás un primer viaje, a vista de pájaro, por lo que ocurre cuando escribes `python hola.py` y pulsas Enter. Cada parada de ese viaje es un capítulo posterior.

## Una máquina que sigue instrucciones

Una calculadora de bolsillo hace operaciones, pero no es un ordenador: cada operación la decides tú, pulsando teclas. Lo que convierte una máquina en un ordenador es que puede **seguir una lista de instrucciones por sí sola**: lee una, la ejecuta, pasa a la siguiente, y alguna de esas instrucciones le dice que salte a otro punto de la lista según un resultado. Con eso hay bucles y decisiones, y con bucles y decisiones se puede programar cualquier cosa.

Los primeros ordenadores electrónicos de los años cuarenta, como el ENIAC, se «programaban» recableando: el programa estaba en los cables, y cambiarlo llevaba días. La idea que lo cambió todo, descrita en 1945 en un informe de John von Neumann sobre el EDVAC (con aportaciones de Eckert, Mauchly y otros), es sencilla y profunda:

> Las instrucciones del programa son números, y se guardan en la misma memoria que los datos.

Es el **programa almacenado**, y sus consecuencias se notan en todo lo que haces:

- Cambiar de programa es cargar otros números en memoria. Instalar una aplicación es copiar bytes.
- Un programa puede **leer y escribir otros programas**, porque solo son datos. Un compilador escribe programas; CPython lee el tuyo y lo ejecuta; el JIT de V8 genera código máquina mientras tu JavaScript corre.
- Tiene su lado oscuro: si un atacante consigue que la máquina ejecute como instrucciones unos datos que él controla, ejecuta su código. Buena parte de la seguridad moderna consiste en impedirlo (permisos de página en el capítulo 14, desbordamientos de pila en el 17).

Puedes verlo con una máquina de juguete en Python. La «memoria» es una lista de números; unos son instrucciones y otros datos, y nada en la lista dice cuál es cuál: lo decide el recorrido de la máquina.

```python
# Cada instrucción ocupa dos casillas: operación y dirección.
# 1 = acc = mem[dir], 2 = acc += mem[dir], 3 = mem[dir] = acc, 0 = parar
memoria = [1, 8, 2, 9, 3, 10, 0, 0,   # programa (direcciones 0 a 7)
           40, 2, 0]                  # datos (direcciones 8, 9 y 10)

def ejecuta(mem):
    pc, acc = 0, 0          # pc: dónde está la siguiente instrucción
    while True:
        op, dir = mem[pc], mem[pc + 1]
        pc += 2
        if op == 0:
            return mem
        elif op == 1:
            acc = mem[dir]
        elif op == 2:
            acc = acc + mem[dir]
        elif op == 3:
            mem[dir] = acc

print(ejecuta(memoria)[10])  # => 42
```

Esas líneas ya contienen el esquema de cualquier CPU: un **contador de programa** (`pc`) que dice dónde está la siguiente instrucción y un bucle que la **busca**, la **decodifica** (mira qué operación es) y la **ejecuta**. En el capítulo 8 verás ese ciclo hecho con circuitos, y en el 10 construirás una CPU de juguete completa, la T16.

Y como las instrucciones son números, cambiar la casilla 2 de 2 a 1 convierte la suma en una carga: un programa podría modificarse a sí mismo. Hoy los sistemas operativos casi siempre lo impiden, pero la máquina, en sí, no distingue.

## El modelo de von Neumann

El mismo informe describía cómo organizar la máquina, y ochenta años después la estructura sigue siendo esa. Se conoce como **arquitectura de von Neumann**:

![Diagrama de bloques de la arquitectura de von Neumann. Arriba, la CPU, que contiene tres bloques: la unidad de control (lleva el contador de programa, PC), la ALU (suma, compara y opera con bits) y los registros (R0, R1…). Debajo, una barra horizontal es el bus, por el que viajan direcciones, datos y señales de control. La CPU se une al bus con una flecha de doble sentido, y del bus bajan otras dos flechas de doble sentido: a la memoria (programa y datos, en casillas numeradas por su dirección) y a la entrada y salida (disco, red, teclado, pantalla).](figures/01-von-neumann.svg "La arquitectura de von Neumann: CPU, memoria y E/S unidas por un bus")

- La **CPU** (*central processing unit*) ejecuta las instrucciones. Tiene una **unidad de control**, que lleva el contador de programa y decide qué hacer en cada paso; una **ALU** (*arithmetic logic unit*), que suma, resta, compara y opera con bits; y unos pocos **registros**, casillas diminutas y rapidísimas con los operandos del momento.
- La **memoria** guarda programa y datos: una fila enorme de casillas numeradas. El número de cada casilla es su **dirección**, y se puede leer cualquiera en cualquier orden (por eso se llama RAM, *random access memory*).
- La **entrada y salida** (E/S) conecta con el mundo: disco, red, teclado, pantalla.
- El **bus** une todo: por unas líneas viaja la dirección, por otras el dato y por otras las señales de control («lee», «escribe»).

Este diseño tiene un problema que lo acompaña desde el principio: todo pasa por el bus entre CPU y memoria, y la CPU es mucho más rápida que la memoria. Es el **cuello de botella de von Neumann**, y buena parte de la complejidad de una CPU moderna (las cachés del capítulo 12, la ejecución fuera de orden del 19) existe para disimularlo. Las CPU actuales, además, separan en su primer nivel de caché las instrucciones y los datos (verás «L1i» y «L1d» en `lscpu`), una idea de la variante **Harvard**.

## Una sola máquina para todo: la intuición de Turing

¿Por qué el mismo ordenador sirve para editar vídeo, servir una API y jugar al ajedrez? En 1936, antes de que existiera ningún ordenador electrónico, Alan Turing describió una máquina abstracta mínima (una cinta de casillas, un cabezal que lee y escribe símbolos y una tabla de reglas) y demostró dos cosas que conviene conocer de forma intuitiva:

1. Existe una **máquina universal**: una que, si le das la descripción de cualquier otra máquina y su entrada, la simula. Es el programa almacenado en estado puro: el programa es un dato más.
2. Hay problemas que **ninguna** máquina puede resolver. El más famoso, el problema de la parada: no puede existir un programa que diga siempre, para cualquier programa y entrada, si terminará. Por eso ningún *linter* puede garantizar que tu código termina, y los sistemas que ejecutan código ajeno ponen límites de tiempo en vez de analizarlo.

Una máquina o un lenguaje capaz de simular la máquina universal es **Turing completo**; basta con memoria, aritmética sencilla y un salto condicional. Python, C, el ensamblador de x86-64 y la T16 lo son: calculan lo mismo y se diferencian en comodidad y velocidad. Por eso un intérprete de Python puede estar escrito en C.

## Qué hay dentro de tu ordenador

Bajemos a la caja. Esto es lo que hay en un portátil o un servidor, y su papel en el modelo:

| Pieza | Qué es | Papel |
|---|---|---|
| CPU | Chip de silicio con miles de millones de transistores y varios **núcleos** (cada uno, una CPU completa) | Ejecuta instrucciones |
| RAM | Módulos de memoria DRAM | Memoria principal; se borra al apagar |
| SSD | Memoria flash NAND con su propio controlador | Almacenamiento persistente; es E/S |
| Placa base | Circuito que conecta todo | El «bus»: pistas, conectores, controladores |
| GPU | Procesador con miles de unidades de cálculo sencillas | Gráficos y cálculo paralelo (redes neuronales) |

La distinción que más te va a servir es **memoria frente a almacenamiento**. La RAM es la memoria de trabajo de la CPU: se accede byte a byte, con instrucciones normales, en decenas de nanosegundos, y se borra al cortar la corriente. El SSD es un dispositivo de E/S: se le piden bloques enteros a través de un controlador, tarda microsegundos (mil veces más) y conserva los datos. Un contenedor que «se queda sin memoria» se ha quedado sin RAM; uno que «se queda sin disco», sin almacenamiento. Son problemas distintos.

En un servidor de la nube cambian las cantidades, no las piezas; tus «4 vCPU» son cuatro hilos de hardware de un procesador compartido con otros clientes.

## La máquina de referencia

A lo largo del libro verás cifras medidas en una máquina concreta, la del autor. Cuando un dato dependa de ella lo diré («en mi máquina…»), porque en la tuya serán distintos:

| Pieza | Modelo y datos |
|---|---|
| CPU | AMD Ryzen 7 7800X3D (microarquitectura Zen 4), x86-64: 8 núcleos, 16 hilos, hasta unos 5,05 GHz según `lscpu` |
| Cachés | L1 de datos e instrucciones: 32 KiB cada una por núcleo; L2: 1 MiB por núcleo; L3: 96 MiB compartida |
| RAM | 30 GiB útiles |
| Almacenamiento | Dos SSD NVMe Samsung 990 PRO de 2 TB |
| GPU | NVIDIA GeForce RTX 5070 Ti, y una gráfica integrada en la CPU |
| Software | Linux (CachyOS, kernel 7.3), GCC 16.2, Clang 23.1, Python 3.14 y 3.15 |

Un extracto de `lscpu` en ella:

```text
Arquitectura:                    x86_64
Orden de los bytes:              Little Endian
CPU(s):                          16
Nombre del modelo:               AMD Ryzen 7 7800X3D 8-Core Processor
CPU MHz máx.:                    5053,3770
Caché L3:                        96 MiB (1 instancia)
```

«CPU(s): 16» no son dieciséis procesadores, sino ocho núcleos con dos hilos de hardware cada uno (SMT, capítulo 20): por eso `os.cpu_count()` devuelve 16. «Little Endian» es el orden de los bytes de un número (capítulo 2). Y las cachés son copias pequeñas y rápidas de trozos de la RAM dentro del chip (capítulos 11 y 12).

## Las capas de abstracción

Nadie piensa en miles de millones de transistores a la vez. La informática se construye en **capas**: cada una ofrece a la de arriba unas pocas operaciones con reglas claras y esconde cómo las hace. Este es el mapa del libro:

```text
  tu programa (Python, JavaScript, SQL)
  intérprete / máquina virtual / JIT        <- cap. 16
  sistema operativo                         <- libro previsto
  ejecutable y llamadas a función           <- cap. 15, 17
  lenguaje máquina: la ISA                  <- cap. 9
  CPU: registros, ALU, control              <- cap. 8, 10
  memoria, cachés, memoria virtual          <- cap. 11-14
  circuitos con memoria (biestables, RAM)   <- cap. 7
  puertas lógicas y transistores            <- cap. 6
  bits: números, texto, todo                <- cap. 2-5
```

La frontera entre hardware y software es la **arquitectura del juego de instrucciones** (ISA, *instruction set architecture*): las instrucciones que entiende un procesador, sus registros y cómo se codifican en bytes. x86-64 es una ISA; ARM64 (la de los Mac con Apple Silicon y muchos servidores) es otra. Un programa compilado para una no funciona en la otra: por eso Docker distingue imágenes `linux/amd64` y `linux/arm64`. Por debajo, cada fabricante implementa la ISA como quiere: un Zen 4 de AMD y un Core de Intel ejecutan el mismo código x86-64 con circuitos muy distintos. Esa separación entre la ISA (el contrato) y la **microarquitectura** (la implementación) es la misma que hay entre «Python, el lenguaje» y «CPython, el programa que lo implementa».

Las abstracciones te permiten escribir `usuarios.sort()` sin pensar en transistores, pero a veces una capa baja se cuela hacia arriba (Joel Spolsky las llamó **abstracciones con fugas**):

- `0.1 + 0.2 == 0.3` es `False` en casi cualquier lenguaje, porque los decimales se guardan en binario con bits limitados (capítulo 3).
- Una tilde se convierte en `Ã©` al abrir un CSV porque alguien leyó los bytes con la codificación equivocada (capítulo 4).
- Recorrer una matriz por filas puede ser varias veces más rápido que por columnas, con las mismas operaciones, por la caché (capítulo 12).

Entender la capa de abajo te permite diagnosticarlas.

## Órdenes de magnitud

Para razonar sobre rendimiento necesitas tener en la cabeza unos cuantos órdenes de magnitud.

**Tiempo.** La CPU avanza al ritmo de un **reloj** (capítulo 7). A 5 GHz hay 5.000 millones de ciclos por segundo: un ciclo dura 0,2 nanosegundos, y en ese tiempo la luz recorre apenas seis centímetros:

```python
velocidad_luz = 299_792_458         # metros por segundo
ciclo = 1 / 5e9                     # segundos que dura un ciclo a 5 GHz
print(round(ciclo * 1e9, 2))  # => 0.2
print(round(velocidad_luz * ciclo * 100, 1))  # => 6.0
```

Por eso la memoria no puede estar «lejos» de la CPU y las cachés están dentro del chip.

Un programa en Python hace mucho menos de lo que sugiere esa cifra, porque cada operación de Python son decenas o cientos de instrucciones de la máquina. En mi máquina, un bucle `for` que suma enteros dentro de una función tarda unos 25–30 ns por vuelta, del orden de cien ciclos o más:

```text
$ .venv/bin/python bucle.py        # Python 3.14
10_000_000 vueltas: 0.297 s, 29.7 ns por vuelta
$ .venv-315/bin/python bucle.py    # Python 3.15
10_000_000 vueltas: 0.243 s, 24.3 ns por vuelta
```

El capítulo 16 explica de dónde salen esos ciclos y por qué el mismo bucle en C es casi gratis.

**Espacio.** La unidad es el **byte** (8 bits). Ojo con una ambigüedad diaria: los prefijos del sistema internacional son potencias de 10 (1 kB = 1000 bytes, 1 GB = 10⁹) y los binarios, potencias de 2 (1 KiB = 1024 bytes, 1 GiB = 2³⁰). Los fabricantes de discos usan los decimales; la memoria y casi todo el software, los binarios, aunque a menudo escriban «GB» queriendo decir GiB. Por eso un SSD de «2 TB» aparece como 1,8 T en `lsblk`:

```python
print(round(2 * 10**12 / 2**40, 2))  # => 1.82
```

En la máquina de referencia, de menor a mayor: línea de caché de 64 bytes (capítulo 12), página de memoria de 4096 bytes (capítulo 14), 32 KiB de L1 por núcleo, 1 MiB de L2, 96 MiB de L3, 30 GiB de RAM y casi 4 TB de SSD. Cada escalón es más grande y más lento; el capítulo 11 mide cuánto.

## Todo son números

Dentro del ordenador **no hay más que bits**. Tu código fuente es un fichero de bytes, y cada carácter es un número:

```python
fuente = 'print("hola")'
print(list(fuente.encode()))  # => [112, 114, 105, 110, 116, 40, 34, 104, 111, 108, 97, 34, 41]
```

Que 104 signifique «la letra h» es una convención (ASCII y UTF-8, capítulo 4). Que unos bits sean un entero, un número con decimales, un carácter o una instrucción depende solo de quién los interprete. El módulo `struct` de Python, que usarás mucho en los próximos capítulos, reinterpreta los mismos bytes de formas distintas:

```python
import struct

cuatro_bytes = b"hola"
print(struct.unpack("<I", cuatro_bytes)[0])  # => 1634496360
print(struct.unpack("<f", cuatro_bytes)[0])  # => 2.7259120423320263e+20
```

Los mismos cuatro bytes son el texto `hola`, el entero 1.634.496.360 y el número 2,7·10²⁰. Ninguna interpretación es «la verdadera». Los capítulos 2 al 5 te enseñan a leer los bits de cada forma: enteros (2), números reales (3), texto (4) y bits sueltos (5).

## Un primer viaje: `python hola.py`

Para cerrar el mapa, sigamos a vista de pájaro lo que ocurre cuando escribes `python hola.py` y pulsas Enter:

1. **Teclado y terminal.** Cada tecla llega a la CPU con una interrupción (capítulo 21) y el sistema operativo la pasa a la terminal y a tu *shell*.
2. **Buscar el programa.** La *shell* busca `python` en los directorios de `PATH` y encuentra un **ejecutable**: un fichero ELF con código máquina x86-64 (capítulo 15). En la máquina de referencia, `file` lo confirma: `ELF 64-bit LSB pie executable, x86-64, dynamically linked, interpreter /lib64/ld-linux-x86-64.so.2`.
3. **Crear un proceso.** La *shell* pide al sistema operativo, con llamadas al sistema, un proceso nuevo con ese ejecutable cargado. El proceso recibe un espacio de memoria propio en el que cree estar solo (memoria virtual, capítulo 14). Los procesos son tema del libro previsto *Sistemas operativos*.
4. **El cargador dinámico.** El ejecutable `python` es diminuto (unos 14 KB aquí): casi todo CPython está en una biblioteca compartida, `libpython3.14.so`, que depende de la biblioteca de C del sistema. Antes de llegar al `main` de CPython, el cargador `ld-linux` carga y enlaza esas bibliotecas (capítulo 15).
5. **CPython arranca.** Inicializa el intérprete, importa unas decenas de módulos, lee `hola.py` como bytes, los decodifica como UTF-8 (capítulo 4) y lo compila a *bytecode* (capítulo 16; *Python por dentro*, capítulo 1).
6. **El bucle del intérprete.** Un bucle en C ejecuta el *bytecode*; cada instrucción son muchas de x86-64, que la CPU busca a través de las cachés, decodifica y ejecuta (capítulos 8, 12 y 17).
7. **Escribir en pantalla.** `print("hola")` convierte la cadena a bytes (`b"hola\n"`) y pide al sistema operativo, con la llamada al sistema `write`, que los envíe a la salida estándar.
8. **Terminar.** CPython devuelve un código de salida (0, «todo bien»); el sistema operativo destruye el proceso y recupera su memoria.

En mi máquina, todo esto tarda unos 7 milisegundos (medido lanzando `python hola.py` veinte veces con `subprocess` y quedándome con el mínimo). Son unos 35 millones de ciclos de reloj para imprimir cuatro letras, y casi todo es el arranque del intérprete. Por eso importa tanto el «arranque en frío» de una función *serverless*, y por eso lanzar `python` dentro de un bucle de *shell* es mucho más lento que hacer el bucle en Python.

## Resumen

- Un ordenador sigue una lista de instrucciones por sí solo, con saltos condicionales que permiten bucles y decisiones.
- **Programa almacenado**: las instrucciones son números en la misma memoria que los datos. Por eso existen compiladores, intérpretes y JIT, y por eso ejecutar datos inyectados es un ataque clásico.
- **Modelo de von Neumann**: CPU (control, ALU, registros), memoria, E/S y un bus. El bus entre CPU y memoria es el cuello de botella que justifica las cachés.
- Los lenguajes Turing completos calculan lo mismo; cambian la comodidad y la velocidad.
- **RAM frente a SSD**: la RAM es rápida, direccionable byte a byte y volátil; el SSD es E/S por bloques, mil veces más lento y persistente.
- El software se construye en capas; la **ISA** (x86-64, ARM64) es el contrato entre hardware y software, y la **microarquitectura** (Zen 4) una implementación.
- A 5 GHz un ciclo dura 0,2 ns; una vuelta de un bucle de Python, cien ciclos o más. KiB, MiB y GiB son potencias de 2; kB, MB y GB, de 10.
- Dentro del ordenador solo hay bits; su significado depende de quién los interprete.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el programa almacenado hace posible que exista un compilador? ¿Y un virus?</summary>

Un compilador **escribe** otro programa: produce bytes que luego se ejecutarán como instrucciones. Solo es posible porque las instrucciones son números, como cualquier dato. En una máquina programada por cableado, un programa no podía fabricar otro.

Un virus explota lo mismo desde el lado malo: son datos (bytes en un fichero, en un paquete de red, en un formulario) que acaban ejecutándose como instrucciones. La memoria no distingue por sí sola entre instrucción y dato; por eso los sistemas actuales añaden esa distinción por encima, marcando qué zonas de memoria se pueden ejecutar (el bit NX del capítulo 14).
</details>

<details class="ej" markdown="1">
<summary>2. Amplía la máquina de juguete con un salto condicional y úsala para multiplicar 6 por 7 sumando en un bucle.</summary>

Añade dos instrucciones: `4` resta `mem[dir]` al acumulador y `5` salta a `dir` si el acumulador **no** es cero. El programa suma 6 al resultado y resta 1 a un contador hasta que llega a cero:

```python
def ejecuta2(mem):
    pc, acc = 0, 0
    while True:
        op, dir = mem[pc], mem[pc + 1]
        pc += 2
        if op == 0:
            return mem
        elif op == 1:
            acc = mem[dir]
        elif op == 2:
            acc += mem[dir]
        elif op == 3:
            mem[dir] = acc
        elif op == 4:
            acc -= mem[dir]
        elif op == 5 and acc != 0:
            pc = dir

programa = [1, 16, 2, 17, 3, 16,    # resultado += 6
            1, 18, 4, 19, 3, 18,    # contador -= 1
            5, 0, 0, 0,             # si contador != 0, vuelve a 0; si no, para
            0, 6, 7, 1]             # resultado, sumando, contador, uno
print(ejecuta2(programa)[16])  # => 42
```

El «bucle» no existe como tal: solo hay un salto hacia atrás que se toma mientras el contador no sea cero. Así se compilan todos los `for` y `while` (capítulo 9).
</details>

<details class="ej" markdown="1">
<summary>3. Contratas una máquina virtual con «8 GB de RAM y 100 GB de disco». Tu aplicación carga en memoria un fichero de 7,5 GiB. ¿Cabe? ¿Y caben 100 GiB de datos en el disco?</summary>

Depende de qué signifique «GB» para el proveedor. Si son 8 GiB (8.589.934.592 bytes), el fichero (8.053.063.680) cabría muy justo, pero el sistema operativo y el resto de tu aplicación también necesitan memoria: en la práctica, el proceso moriría por falta de memoria (capítulo 14). Si fueran 8 × 10⁹ bytes, ni siquiera el fichero cabría.

En disco, los proveedores suelen usar potencias de 10: 100 GB son 10¹¹ bytes, unos 93,1 GiB, así que 100 GiB no caben. La lección: cuando un límite importa (memoria de un contenedor, tamaño de un volumen), mira si la documentación habla de GB o GiB y deja margen.
</details>
