# La CPU

Ya tienes todas las piezas: puertas que calculan (capítulo 6), registros que recuerdan y un reloj que marca el paso (capítulo 7), y una memoria que guarda palabras por dirección. Falta lo más importante: juntarlas para que la máquina **siga un programa** sola, instrucción tras instrucción, sin que nadie le diga qué hacer en cada ciclo.

En este capítulo verás cómo se organiza una CPU y el ciclo que repite miles de millones de veces por segundo: **buscar, decodificar, ejecutar**. Lo verás sobre la **T16**, una CPU de juguete de 16 bits que construirás en el capítulo 10. Con ella entenderás cómo se hace un `if` o un bucle con saltos, por qué las instrucciones son números y qué significan ISA, x86-64, ARM64, RISC y micro-operaciones.

## Las piezas de una CPU

Una CPU sencilla tiene cinco partes:

- **Registros**: unos pocos registros de propósito general (en la T16, cuatro, de `R0` a `R3`) donde están los datos con los que se opera. Son *flip-flops* (capítulo 7): lo más rápido de toda la máquina.
- **ALU**: el circuito del capítulo 6 que suma, resta y compara, y actualiza los ***flags***.
- **Contador de programa** (PC, *program counter*): un registro con la dirección de la **siguiente instrucción**. En x86-64 se llama `rip` (*instruction pointer*).
- **Unidad de control**: la parte que lee cada instrucción y genera las señales que dicen a las demás qué hacer: qué registro se lee, qué operación hace la ALU, si se escribe en memoria.
- **Bus a memoria**: los cables por los que la CPU envía una dirección y recibe o envía un dato.

![Diagrama de bloques de la CPU T16 y su memoria. Dentro de la CPU están el PC (contador de programa), los registros R0 a R3, la ALU (suma, resta, compara y actualiza los flags Z y N) y la unidad de control, que decodifica y genera las señales. Los registros envían los operandos a la ALU y la ALU devuelve el resultado a los registros. El PC da a la unidad de control la dirección de la instrucción, la unidad de control y los registros se comunican en los dos sentidos, y los flags de la ALU llegan a la unidad de control. Debajo, fuera de la CPU, la memoria de 256 palabras guarda programa y datos; la CPU le envía direcciones y los datos van en los dos sentidos.](figures/08-cpu-parts.svg "Las piezas de la CPU T16 y su conexión con la memoria")

Es el modelo de **von Neumann** del capítulo 1: una CPU y una única memoria que guarda **a la vez** el programa y los datos, conectadas por un bus.

## La T16: una CPU para mirar por dentro

Una CPU real tiene cientos de instrucciones; para entender el principio basta algo mucho más pequeño. La **T16** es una CPU inventada para este libro:

- **Palabras de 16 bits** sin signo: toda la aritmética es módulo 2^16. Cuando un valor se lee con signo, es en complemento a dos (capítulo 2).
- **Memoria** de 256 palabras (direcciones 0 a 255). El programa se carga a partir de la dirección 0.
- **Registros**: `R0`–`R3` de 16 bits, el `PC`, un puntero de pila `SP` que empieza en 256 (la pila la verás en el capítulo 17) y dos *flags*: **Z** (el último resultado fue 0) y **N** (el último resultado, leído con signo, fue negativo). Solo `ADD`, `SUB` y `MUL` cambian los *flags*.

Y estas 16 instrucciones, cada una con su **código de operación** (*opcode*), de 0 a F en hexadecimal:

| Op | Ensamblador | Efecto |
|---|---|---|
| 0 | `HALT` | para la máquina |
| 1 | `LOADI ra, inm` | `ra = inm` (0–255) |
| 2 | `LOAD ra, [dir]` | `ra = mem[dir]` |
| 3 | `STORE ra, [dir]` | `mem[dir] = ra` |
| 4 | `ADD ra, rb` | `ra = ra + rb` (*flags*) |
| 5 | `SUB ra, rb` | `ra = ra - rb` (*flags*) |
| 6 | `MUL ra, rb` | `ra = ra * rb` (*flags*; 16 bits bajos) |
| 7 | `MOV ra, rb` | `ra = rb` |
| 8 | `JMP dir` | `PC = dir` |
| 9 | `JZ dir` | si `Z`, `PC = dir` |
| A | `JN dir` | si `N`, `PC = dir` |
| B | `PUSH ra` | `SP = SP - 1; mem[SP] = ra` |
| C | `POP ra` | `ra = mem[SP]; SP = SP + 1` |
| D | `CALL dir` | `SP = SP - 1; mem[SP] = PC; PC = dir` |
| E | `RET` | `PC = mem[SP]; SP = SP + 1` |
| F | `OUT ra` | añade `ra`, leído con signo, a la salida |

`ra` y `rb` son registros; `inm` es un número **inmediato** (va dentro de la propia instrucción); `[dir]` es una dirección de memoria (los corchetes significan «lo que hay en esa dirección»). `OUT` simplifica la entrada/salida (la de verdad, en el capítulo 21). Es poco, pero con sumas, memoria y saltos condicionales se puede calcular cualquier cosa calculable: es la máquina de propósito general del capítulo 1.

## Instrucciones como números

La T16 guarda cada instrucción en **una palabra de 16 bits**, dividida en cuatro campos:

![Formato de una instrucción de 16 bits de la T16, del bit 15 (izquierda) al 0 (derecha): opcode en los bits 15 a 12 (4 bits), ra en los bits 11 y 10 (2 bits), rb en los bits 9 y 8 (2 bits) e inm (o dir) en los bits 7 a 0 (8 bits).](figures/08-t16-format.svg "Los cuatro campos de una instrucción de la T16")

Cuatro bits dan 16 opcodes; dos bits eligen uno de los cuatro registros; ocho bits dan un número de 0 a 255, justo lo que hace falta para una dirección de una memoria de 256 palabras. Los campos que una instrucción no usa valen 0. Empaquetar los campos es lo que viste en el capítulo 5: desplazar y combinar con OR.

```python
def codificar(op, ra=0, rb=0, inm=0):
    return (op << 12) | (ra << 10) | (rb << 8) | inm

def decodificar(palabra):
    return palabra >> 12, (palabra >> 10) & 0b11, (palabra >> 8) & 0b11, palabra & 0xFF

add = codificar(0x4, ra=0, rb=1)        # ADD R0, R1
loadi = codificar(0x1, ra=2, inm=200)   # LOADI R2, 200
print(hex(add), hex(loadi))  # => 0x4100 0x18c8
print(decodificar(0x18C8))  # => (1, 2, 0, 200)
print(f"{loadi:016b}")  # => 0001100011001000
```

En binario se ven los campos: `0001` (LOADI), `10` (R2), `00` (rb), `11001000` (200). La **unidad de control** hace lo de `decodificar` con cables: los 4 bits altos van a un decodificador de 4 a 16 (capítulo 6), los de `ra`, al selector de registros…

Como escribir números es tedioso, los programas se escriben en **lenguaje ensamblador** (`ADD R0, R1`) y un programa, el **ensamblador**, los traduce. Verás el de x86-64 en el capítulo 9 y escribirás el de la T16 en el 10.

## El ciclo buscar–decodificar–ejecutar

Toda CPU repite el mismo ciclo, una y otra vez, desde que se enciende hasta que se apaga:

1. **Buscar** (*fetch*): leer de la memoria la palabra que hay en la dirección del `PC`.
2. **Incrementar el PC**: `PC = PC + 1`, para que apunte a la instrucción siguiente.
3. **Decodificar** (*decode*): separar los campos y averiguar qué instrucción es.
4. **Ejecutar** (*execute*): hacer lo que dice (operar en la ALU, leer o escribir memoria, cambiar el `PC` si es un salto).

Fíjate en el orden: el `PC` se incrementa **antes** de ejecutar. Por eso un salto solo tiene que sobrescribirlo, y por eso `CALL` guarda en la pila un `PC` que ya apunta a la instrucción de después: la dirección a la que hay que volver.

Sigamos a mano este programa, que suma 5 y 7 y saca el resultado:

| Dirección | Palabra | Ensamblador |
|---|---|---|
| 0 | `0x1005` | `LOADI R0, 5` |
| 1 | `0x1407` | `LOADI R1, 7` |
| 2 | `0x4100` | `ADD R0, R1` |
| 3 | `0xF000` | `OUT R0` |
| 4 | `0x0000` | `HALT` |

```text
ciclo  PC  busca   decodifica     ejecuta                 PC después
  1     0  0x1005  LOADI R0, 5    R0 = 5                      1
  2     1  0x1407  LOADI R1, 7    R1 = 7                      2
  3     2  0x4100  ADD R0, R1     R0 = 12, Z = 0, N = 0       3
  4     3  0xF000  OUT R0         salida = [12]               4
  5     4  0x0000  HALT           para                        5
```

Nadie le dice a la CPU dónde acaba el programa: solo sigue el `PC`. Sin el `HALT`, ejecutaría lo que hubiera en la dirección 5. En una CPU sencilla, la unidad de control es una máquina de estados (capítulo 7) que pasa por las fases; en una moderna, las fases de varias instrucciones se solapan (el *pipeline* del capítulo 19).

## La ruta de datos de un `ADD` y de un `LOAD`

La **ruta de datos** (*datapath*) es el camino que siguen los bits durante la ejecución, y la unidad de control lo configura activando multiplexores y señales de escritura. Para `ADD R0, R1`:

![Ruta de datos de ADD R0, R1. De los cuatro registros, R0 y R1 están resaltados: R0 va a la entrada A de la ALU y R1 a la entrada B. La ALU hace la operación suma. Su resultado vuelve a los registros y se escribe en R0 en el flanco de reloj, y la ALU actualiza también los flags Z y N.](figures/08-add-datapath.svg "La ruta de datos de ADD R0, R1")

Todo ocurre dentro de la CPU, en un ciclo: se leen los dos registros a la vez, la ALU suma y, en el flanco de reloj, se guardan el resultado y los *flags* (el diseño síncrono del capítulo 7).

Para `LOAD R2, [20]` el camino es otro:

![Ruta de datos de LOAD R2, [20]. Dentro de la CPU, la instrucción aporta su campo inm = 20, que sale por el bus de direcciones hacia la memoria. La memoria devuelve mem[20] por el bus de datos, y el dato se guarda en el registro R2.](figures/08-load-datapath.svg "La ruta de datos de LOAD R2, [20]: la CPU sale a la memoria")

Aquí la CPU sale a la memoria y espera. En la T16 la memoria responde en un ciclo, pero en una máquina real, si el dato no está en la caché, la espera puede ser de **cientos de ciclos**. Por eso existen los registros y las cachés (capítulos 11 y 12), y por eso la localidad de los datos importa tanto.

Muchas arquitecturas (como la T16, ARM64 o RISC-V) separan estrictamente las instrucciones que operan (solo con registros) de las que tocan memoria (`LOAD` y `STORE`): son arquitecturas ***load/store***. x86-64, en cambio, permite que una suma tome un operando directamente de memoria, como verás en el capítulo 9.

## *Flags* y saltos: un `if` y un bucle sin `if`

La T16 no tiene `if`, ni `while`, ni `for`. Tiene `JZ` y `JN`, saltos **condicionales** que cambian el `PC` solo si un *flag* está activo. Con eso basta. Recuerda del capítulo 6: comparar es restar y mirar los *flags*.

Un `if a == b:` se traduce a «resta y salta si da cero»:

```text
        ; si R0 == R1, saca 1; si no, saca 0
        MOV R2, R0
        SUB R2, R1        ; R2 = R0 - R1; Z = 1 si son iguales
        JZ iguales
        LOADI R3, 0       ; rama "else"
        JMP fin
iguales: LOADI R3, 1      ; rama "then"
fin:    OUT R3
        HALT
```

Los dos bloques sangrados de Python son aquí dos trozos de código y dos saltos: uno condicional a la rama *then* y uno incondicional para que la *else* se salte la *then*. Restamos en una copia (`R2`) para no perder `R0`. `iguales` y `fin` son **etiquetas**: nombres de direcciones que el ensamblador sustituye por números.

Y un bucle es un salto **hacia atrás**. Esta cuenta atrás saca 3, 2 y 1:

```text
        LOADI R0, 3       ; contador
        LOADI R1, 1       ; la constante 1
bucle:  OUT R0
        SUB R0, R1        ; R0 = R0 - 1; Z = 1 cuando llega a 0
        JZ fin
        JMP bucle
fin:    HALT
```

Todo `while` o `for` acaba así: una condición calculada con la ALU, un salto condicional y un salto hacia atrás.

Para comprobarlo, aquí tienes un ciclo buscar–decodificar–ejecutar en Python con solo las instrucciones que usa este programa. En el capítulo 10 lo completarás con todas y le añadirás un ensamblador:

```python
def ejecutar_mini(memoria, max_pasos=1000):
    r, pc, z, salida = [0, 0, 0, 0], 0, False, []
    for _ in range(max_pasos):
        op, ra, rb, inm = decodificar(memoria[pc])   # buscar y decodificar
        pc += 1
        if op == 0x0:                                # HALT
            return salida
        elif op == 0x1:                              # LOADI
            r[ra] = inm
        elif op == 0x5:                              # SUB (cambia Z)
            r[ra] = (r[ra] - r[rb]) % 65536
            z = r[ra] == 0
        elif op == 0x8 or (op == 0x9 and z):         # JMP, o JZ con Z activo
            pc = inm
        elif op == 0xF:                              # OUT
            salida.append(r[ra])
    raise RuntimeError("demasiados pasos")

cuenta_atras = [
    codificar(0x1, ra=0, inm=3),   # 0: LOADI R0, 3
    codificar(0x1, ra=1, inm=1),   # 1: LOADI R1, 1
    codificar(0xF, ra=0),          # 2: bucle: OUT R0
    codificar(0x5, ra=0, rb=1),    # 3: SUB R0, R1
    codificar(0x9, inm=6),         # 4: JZ fin
    codificar(0x8, inm=2),         # 5: JMP bucle
    codificar(0x0),                # 6: fin: HALT
]
print(ejecutar_mini(cuenta_atras))  # => [3, 2, 1]
```

El emulador es un bucle con una cadena de `if` sobre el opcode, el *dispatch*: lo mismo que hace el bucle principal de CPython con su *bytecode* (*Python por dentro*, capítulo 1) y lo que hace la unidad de control con puertas.

## Código y datos en la misma memoria

En la tabla del ciclo, la memoria contenía números, y que `0x4100` fuera una instrucción y no un dato lo decidía **solo** el `PC`: si el `PC` pasa por ahí, es código; si un `LOAD` lo lee, es un dato. Esa es la idea del **programa almacenado** del capítulo 1, que ahora puedes ver entera: el programa es un dato más, y la CPU no distingue.

```python
# El mismo número, visto como dato y como instrucción
palabra = 0x4100
print(palabra, decodificar(palabra))  # => 16640 (4, 0, 1, 0)
```

Esto tiene consecuencias enormes:

- **Lo bueno**: un programa puede crear otros. Un compilador escribe código máquina, un cargador lo copia a memoria y salta a él, y un JIT como el de V8 lo genera y lo ejecuta al momento (capítulo 16).
- **Lo malo**: si un atacante escribe datos en memoria y consigue que el `PC` llegue hasta ellos, la CPU los ejecutará. Es la base de los ataques de desbordamiento de *buffer* (capítulo 17). La defensa viene del hardware: las páginas de memoria se marcan como ejecutables o no (el bit NX, capítulo 14).

## ISA frente a microarquitectura

La tabla de instrucciones de la T16, su formato y sus registros forman su **ISA** (*Instruction Set Architecture*, arquitectura del juego de instrucciones): el **contrato** entre el hardware y el software. Dice qué instrucciones existen, cómo se codifican y qué efecto tienen, pero **no cómo se implementan**. Cómo se construye por dentro una CPU que cumple esa ISA (cuántas ALU tiene, cuánto ocupa su caché, cuántas instrucciones ejecuta a la vez) es la **microarquitectura**.

| ISA (el contrato) | Microarquitecturas (implementaciones) |
|---|---|
| x86-64 | AMD Zen 4 (mi Ryzen 7 7800X3D), Intel Raptor Cove… |
| ARM64 (AArch64) | Apple M4, AWS Graviton, Qualcomm Oryon… |
| RISC-V | núcleos de SiFive, T-Head y muchos otros |

La distinción explica cosas que ves a diario:

- Un binario compilado para x86-64 funciona en un Intel y en un AMD de distintas generaciones: todos cumplen la misma ISA. El mismo binario **no** funciona en un Mac con Apple Silicon (ARM64) sin traducción (Rosetta 2), y por eso las imágenes Docker se publican para `linux/amd64` y `linux/arm64`, y los *wheels* de Python llevan la arquitectura en el nombre (`x86_64`, `aarch64`).
- Las ISA crecen con **extensiones**: x86-64 ha ido añadiendo instrucciones vectoriales (SSE, AVX2, AVX-512). Un programa que usa AVX-512 no funcionará en una CPU que no la tenga, aunque sea x86-64. En Linux, los *flags* de `/proc/cpuinfo` dicen qué extensiones tiene tu CPU (capítulo 19).

Python te dice la ISA en la que corre:

```py
import platform
print(platform.machine())   # en mi máquina: x86_64; en un Mac con Apple Silicon: arm64
```

## CISC frente a RISC hoy

En los años ochenta se enfrentaron dos filosofías de ISA:

- **CISC** (*Complex Instruction Set Computer*), como x86: muchas instrucciones, algunas muy potentes, de longitud variable, de una época en que la memoria era cara y se programaba a mano.
- **RISC** (*Reduced Instruction Set Computer*), como ARM o RISC-V: instrucciones sencillas, de longitud fija, *load/store* y muchos registros, que se decodifican rápido y se encadenan bien en un *pipeline*.

La T16 es claramente RISC: todas sus instrucciones miden una palabra, solo `LOAD` y `STORE` tocan memoria y cada una hace una cosa.

Hoy la frontera está difuminada. Los x86-64 modernos **traducen** internamente cada instrucción x86 en una o varias **micro-operaciones** (µops) sencillas, de estilo RISC, y es eso lo que ejecuta su núcleo. Zen 4 incluso guarda las instrucciones ya traducidas en una caché de micro-operaciones para no decodificarlas otra vez. Por fuera es CISC (por compatibilidad); por dentro, se parece a un RISC. Lo que sí sigue costando a x86-64 es la decodificación: con instrucciones de 1 a 15 bytes, saber dónde empieza cada una es más difícil que con las de 4 bytes de ARM64 (lo verás en el capítulo 9).

## Por qué ARM y RISC-V llegan a los servidores

x86 dominaba los servidores y ARM los móviles. Eso ha cambiado por la economía, no por la ISA:

- **Eficiencia**: en un centro de datos, la luz y la refrigeración pesan tanto como el hardware, y los diseños ARM, nacidos en el bajo consumo, dan mucho rendimiento por vatio.
- **Licencias**: prácticamente solo Intel y AMD fabrican x86-64. ARM licencia su ISA a quien pague, así que los proveedores de nube diseñan sus propios chips (AWS con Graviton), igual que Apple con sus portátiles.
- **RISC-V** es una ISA **abierta**, sin licencia, que cualquiera puede implementar y ampliar. Domina en microcontroladores y chips especializados y avanza hacia procesadores mayores.

Tu código ya se ejecuta en varias ISA: el portátil con Apple Silicon, el servidor x86-64, una instancia ARM en la nube. Python o Java ocultan la diferencia, pero las extensiones en C, las imágenes Docker y los binarios precompilados tienen que existir para tu arquitectura (ejercicio 3).

## Resumen

- Una CPU tiene **registros**, **ALU**, **contador de programa**, **unidad de control** y un **bus a memoria**.
- La **T16** es la CPU de juguete del libro: palabras de 16 bits, 256 de memoria, cuatro registros, *flags* Z y N y 16 instrucciones de una palabra (`opcode` de 4 bits, `ra`, `rb` e `inm` de 8 bits).
- Las **instrucciones son números**; el ensamblador es su forma legible, y la unidad de control las decodifica con cables.
- El **ciclo buscar–decodificar–ejecutar**: leer `mem[PC]`, `PC = PC + 1`, decodificar y ejecutar. Los saltos solo sobrescriben el `PC`.
- La **ruta de datos** de un `ADD` se queda dentro de la CPU; la de un `LOAD` sale a memoria, que es lo lento.
- Un `if` es restar y un **salto condicional** según los *flags*; un bucle, un salto hacia atrás.
- Código y datos son lo mismo para la CPU: eso permite compiladores y JIT, y también ataques (de ahí el bit NX).
- La **ISA** es el contrato (x86-64, ARM64, RISC-V); la **microarquitectura**, la implementación (Zen 4, Apple M4).
- Los x86-64 modernos traducen sus instrucciones CISC a **micro-operaciones** de estilo RISC. ARM y RISC-V crecen en servidores por eficiencia y por licencias.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué el <code>PC</code> se incrementa antes de ejecutar la instrucción y no después?</summary>

Porque así los saltos son sencillos. Si el `PC` se incrementara después, un `JMP 2` pondría el `PC` a 2 y luego el incremento lo dejaría en 3: habría que compensarlo restando uno o saltándose el incremento en los saltos. Con el incremento antes, la instrucción normal no toca el `PC` y el salto solo lo sobrescribe.

Además, durante la ejecución el `PC` ya apunta a la siguiente instrucción, justo lo que `CALL` guarda como dirección de vuelta. En x86-64, `rip` también apunta a la siguiente, y los saltos se codifican como distancias relativas a ella (capítulo 9).
</details>

<details class="ej" markdown="1">
<summary>2. Codifica a mano <code>STORE R3, [100]</code> y <code>JN 7</code> y comprueba el resultado con <code>codificar</code></summary>

`STORE` tiene opcode 3, `ra = 3` y la dirección 100 va en `inm`; `rb` no se usa y vale 0. En binario: `0011 11 00 01100100`, que agrupado de cuatro en cuatro es `0011 1100 0110 0100`, es decir, `0x3C64`. `JN` tiene opcode `A` y solo usa `inm = 7`: `1010 00 00 00000111` = `0xA007`.

```python
print(hex(codificar(0x3, ra=3, inm=100)), hex(codificar(0xA, inm=7)))  # => 0x3c64 0xa007
```

El primer dígito hexadecimal es siempre el opcode: un volcado de la T16 se lee a simple vista, algo imposible con las instrucciones de longitud variable de x86-64.
</details>

<details class="ej" markdown="1">
<summary>3. Vas a desplegar tu API de FastAPI en instancias ARM (Graviton) para ahorrar costes. Tu imagen Docker se construye en un portátil x86-64. ¿Qué puede fallar y por qué?</summary>

El código Python no es el problema: es *bytecode* que interpreta CPython, y CPython existe para ARM64. Lo que depende de la **ISA** es todo lo que contiene código máquina:

- La **imagen base** y el propio intérprete: una imagen construida para `linux/amd64` contiene binarios x86-64 que una CPU ARM64 no sabe ejecutar. Al arrancarla en ARM verás un error tipo `exec format error`. Hay que construirla para `linux/arm64` (por ejemplo, `docker buildx build --platform linux/arm64`) o publicar una imagen multiarquitectura.
- Las **dependencias con extensiones en C** (pydantic-core, que está en Rust, psycopg, cryptography, NumPy…): `pip` descarga *wheels* compilados para una ISA concreta (fíjate en `x86_64` o `aarch64` en el nombre del fichero). Si alguna no publica *wheel* para `aarch64`, `pip` intentará compilarla y necesitarás un compilador en la imagen.
- Los **binarios descargados a mano** en el `Dockerfile` tienen versiones por arquitectura.

La ISA es el contrato entre el código máquina y el hardware, y x86-64 y ARM64 son contratos distintos: lo que interpreta una máquina virtual es portable; lo compilado, no.
</details>
