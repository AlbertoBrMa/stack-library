# Proyecto: una CPU de juguete

En los capítulos 8 y 9 has leído y escrito programas para la T16 a mano. Ahora vas a construirla: un **emulador** en Python que ejecuta su código máquina instrucción a instrucción, exactamente como el ciclo buscar–decodificar–ejecutar del capítulo 8, y un **ensamblador** de dos pasadas que traduce su lenguaje ensamblador a números. Al terminar podrás ejecutar los programas del capítulo 9, verás una traza de cada paso y tendrás la máquina sobre la que el capítulo 18 compilará expresiones.

Repasa antes el capítulo 8 (la tabla de instrucciones y el formato) y el capítulo 5 (desplazamientos y máscaras para empaquetar campos).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código.

## Qué vas a construir

Dos piezas que siguen al pie de la letra la especificación de la T16 del capítulo 8:

```py
programa = ensamblar("""
        LOADI R0, 3       ; contador
        LOADI R1, 1
bucle:  OUT R0
        SUB R0, R1
        JZ fin
        JMP bucle
fin:    HALT
""")
print([hex(p) for p in programa])  # ['0x1003', '0x1401', '0xf000', '0x5100', '0x9006', '0x8002', '0x0']

cpu = CPU(programa)
print(cpu.ejecutar())              # [3, 2, 1]
print(cpu.pc, cpu.sp, cpu.z)       # 7 256 True
```

- `ensamblar(texto: str) -> list[int]`: una instrucción por línea; mayúsculas o minúsculas; registros `R0`–`R3`; operandos separados por comas; direcciones de memoria entre corchetes (`[20]`); etiquetas `nombre:` en su propia línea o delante de una instrucción, utilizables donde va una dirección (`JZ fin`, `LOAD R0, [x]`, `CALL doble`); comentarios con `;`; la directiva `.word N` (de 0 a 65535, o negativo en complemento a dos); números en decimal o `0x…`. Si algo está mal, lanza `ValueError` con el número de línea en el mensaje.
- `CPU(programa)`, con los atributos `memoria` (256 enteros, con el programa cargado desde la dirección 0), `registros` (4), `pc`, `sp` (empieza en 256), `z`, `n` y `salida` (lista de enteros); el método `paso()`, que ejecuta una instrucción y devuelve `False` tras `HALT`; y `ejecutar(max_pasos=10_000)`, que ejecuta hasta `HALT` y devuelve `salida`, o lanza `RuntimeError` si se pasa de pasos.
- Al final, `desensamblar(palabra) -> str`, la operación inversa del ensamblador para una palabra, y una traza paso a paso.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(ensamblar, CPU)` cuando creas que tienes una etapa terminada. Las primeras etapas usan código máquina escrito a mano, así que puedes probar el emulador antes de tener el ensamblador (pasa una función cualquiera como `ensamblar` hasta la etapa 5).

```python
def comprobar(ensamblar, CPU):
    # Etapa 1: el estado inicial
    cpu = CPU([0x1005, 0x0000])
    assert len(cpu.memoria) == 256 and cpu.memoria[:3] == [0x1005, 0, 0]
    assert cpu.registros == [0, 0, 0, 0] and cpu.pc == 0 and cpu.sp == 256
    assert cpu.salida == [] and not cpu.z and not cpu.n

    # Etapa 2: aritmética y memoria
    # LOADI R0,5; LOADI R1,7; ADD R0,R1; STORE R0,[20]; LOAD R2,[20];
    # MUL R2,R1; MOV R3,R0; HALT
    cpu = CPU([0x1005, 0x1407, 0x4100, 0x3014, 0x2814, 0x6900, 0x7C00, 0x0000])
    assert cpu.paso() is True and cpu.registros[0] == 5 and cpu.pc == 1
    for _ in range(6):
        cpu.paso()
    assert cpu.registros == [12, 7, 84, 12] and cpu.memoria[20] == 12
    assert cpu.paso() is False
    cpu = CPU([0x1000, 0x1401, 0x5100, 0x0000])   # 0 - 1
    cpu.ejecutar()
    assert cpu.registros[0] == 65535 and cpu.n and not cpu.z

    # Etapa 3: flags y saltos
    # LOADI R0,3; LOADI R1,1; OUT R0; SUB R0,R1; JZ 6; JMP 2; HALT
    cpu = CPU([0x1003, 0x1401, 0xF000, 0x5100, 0x9006, 0x8002, 0x0000])
    assert cpu.ejecutar() == [3, 2, 1] and cpu.z
    # LOADI R0,1; LOADI R1,2; SUB R0,R1; LOADI R2,0; MOV R3,R2; JN 7; OUT R1; OUT R0; HALT
    cpu = CPU([0x1001, 0x1402, 0x5100, 0x1800, 0x7E00, 0xA007, 0xF400, 0xF000, 0x0000])
    assert cpu.ejecutar() == [-1]          # LOADI y MOV no tocan los flags
    try:
        CPU([0x8000]).ejecutar(max_pasos=50)   # JMP 0 para siempre
        raise AssertionError("debería lanzar RuntimeError")
    except RuntimeError:
        pass

    # Etapa 4: pila, CALL/RET y OUT con signo
    # LOADI R0,5; PUSH R0; POP R1; CALL 6; OUT R1; HALT; ADD R1,R1; RET
    cpu = CPU([0x1005, 0xB000, 0xC400, 0xD006, 0xF400, 0x0000, 0x4500, 0xE000])
    for _ in range(2):
        cpu.paso()
    assert cpu.sp == 255 and cpu.memoria[255] == 5
    assert cpu.ejecutar() == [10] and cpu.sp == 256
    cpu = CPU([0x1000, 0x1403, 0x5100, 0xF000, 0x0000])   # OUT de 0 - 3
    assert cpu.ejecutar() == [-3] and cpu.registros[0] == 65533

    # Etapa 5: el ensamblador
    texto = """
    inicio: LOADI R1, 0x10   ; un comentario
            load r2, [dato]
            STORE R2, [20]
    fin:
            jmp inicio
    dato:   .word -2
            .word 65535
    """
    assert ensamblar(texto) == [0x1410, 0x2804, 0x3814, 0x8000, 0xFFFE, 0xFFFF]
    malos = ["LOADI R0, 1\nFOO R1", "LOADI R0, 1\nJMP nada", "LOADI R0, 1\nLOADI R0, 300",
             "LOADI R0, 1\nADD R0", "x: HALT\nx: HALT", "LOADI R0, 1\nLOAD R0, 5"]
    for malo in malos:
        try:
            ensamblar(malo)
            raise AssertionError(f"debería fallar: {malo!r}")
        except ValueError as error:
            assert "línea 2" in str(error), str(error)

    # Programas completos: Fibonacci, multiplicar sumando, subrutinas
    fib = ensamblar("""
            LOADI R0, 0       ; a
            LOADI R1, 1       ; b
            LOADI R2, 10      ; cuántos faltan
            LOADI R3, 1
    bucle:  OUT R0
            PUSH R1           ; guarda b
            ADD R1, R0        ; b = a + b
            POP R0            ; a = b antiguo
            SUB R2, R3
            JZ fin
            JMP bucle
    fin:    HALT
    """)
    assert CPU(fib).ejecutar() == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
    multiplicar = """
            LOAD R1, [x]
            LOAD R2, [y]
            LOADI R0, 0
            LOADI R3, 1
            ADD R2, R0        ; Z = 1 si y es 0
            JZ fin
    bucle:  ADD R0, R1
            SUB R2, R3
            JZ fin
            JMP bucle
    fin:    STORE R0, [res]
            OUT R0
            HALT
    x:      .word {}
    y:      .word {}
    res:    .word 0
    """
    cpu = CPU(ensamblar(multiplicar.format(123, 45)))
    assert cpu.ejecutar() == [5535] and cpu.memoria[15] == 5535
    assert CPU(ensamblar(multiplicar.format(7, 0))).ejecutar() == [0]
    cpu = CPU(ensamblar("""
            LOADI R0, 21
            CALL doble
            OUT R0
            LOADI R0, 100
            CALL doble
            CALL doble
            OUT R0
            HALT
    doble:  ADD R0, R0
            RET
    """))
    assert cpu.ejecutar() == [42, 400] and cpu.sp == 256
    return "todas las pruebas superadas"
```

## Etapa 1: decodificar y el estado inicial

Empieza por dos funciones y el constructor:

- `decodificar(palabra)` devuelve la tupla `(opcode, ra, rb, inm)`: los 4 bits altos, los 2 siguientes, los 2 siguientes y los 8 bajos. `codificar(op, ra=0, rb=0, inm=0)` hace lo contrario (te servirá para el ensamblador).
- `CPU(programa)` copia el programa al principio de una memoria de 256 palabras y deja el resto a 0, con los registros a 0, `pc = 0`, `sp = 256`, `z` y `n` a `False` y `salida` vacía.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo saco un campo del medio de la palabra?</summary>

Con lo del capítulo 5: **desplaza** a la derecha hasta que el campo quede en los bits bajos y **enmascara** para quedarte solo con su anchura. `ra` empieza en el bit 10 y mide 2 bits: `(palabra >> 10) & 0b11`. Para el opcode no hace falta máscara, porque al desplazar 12 bits a la derecha ya no queda nada por encima. Es lo que hace la unidad de control con cables: cada campo de la instrucción va a su circuito.
</details>

## Etapa 2: `paso()` con aritmética y memoria

`paso()` es el ciclo del capítulo 8: buscar `memoria[pc]`, incrementar `pc`, decodificar y ejecutar. Implementa `HALT` (devuelve `False`; las demás devuelven `True`), `LOADI`, `LOAD`, `STORE`, `ADD`, `SUB`, `MUL` y `MOV`. Las tres operaciones aritméticas actualizan `z` y `n`. Añade también `ejecutar()`, que llama a `paso()` hasta que devuelve `False`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo consigo que 0 - 1 dé 65535?</summary>

Python no tiene enteros de 16 bits: `0 - 1` es `-1`. Pero tú decides cuántos «cables» hay: después de cada operación, quédate con los 16 bits bajos con `& 0xFFFF` (o `% 65536`, que para positivos y negativos da lo mismo en Python). `-1 & 0xFFFF` es `65535`, el patrón de bits que habría dejado el sumador del capítulo 6. Así los registros siempre guardan valores entre 0 y 65535, como dice la especificación, y el signo solo aparece al **interpretarlos**.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo calculo el flag N si los registros nunca son negativos?</summary>

N dice si el resultado, **leído con signo**, es negativo. En complemento a dos de 16 bits, eso es lo mismo que mirar el bit 15: `resultado & 0x8000`. No conviertas el número a negativo para preguntar `< 0`; mira el bit, como hace el circuito (el *flag* N de la ALU del capítulo 6 era literalmente el bit 15).
</details>

## Etapa 3: *flags* y saltos

Añade `JMP`, `JZ` y `JN`, y haz que `ejecutar(max_pasos)` lance `RuntimeError` si el programa no llega a `HALT` en ese número de pasos.

<details class="ej" markdown="1">
<summary>Pista: un salto parece no funcionar y se va una instrucción más allá</summary>

Comprueba el orden. El `pc` se incrementa **antes** de ejecutar, así que un salto solo tiene que **sobrescribirlo** con la dirección de destino; si lo incrementas después, todos los saltos caerán una posición más allá. Y recuerda que solo `ADD`, `SUB` y `MUL` cambian los *flags*: un `MOV` o un `LOADI` entre la resta y el salto no deben alterarlos (la prueba de la etapa 3 lo comprueba).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hace falta <code>max_pasos</code>?</summary>

Porque no hay forma general de saber si un programa terminará (el problema de la parada, capítulo 1). Un error como el de la multiplicación por 0 del capítulo 9 colgaría el emulador. El límite de pasos es la solución pragmática, como el *timeout* de una petición.
</details>

## Etapa 4: pila, `CALL`/`RET` y `OUT`

Añade `PUSH`, `POP`, `CALL`, `RET` y `OUT`. La pila crece hacia abajo: `PUSH` primero decrementa `sp` y luego escribe. `CALL` guarda el `pc` (que ya apunta a la instrucción siguiente) y salta. `OUT` añade el valor del registro **leído con signo** a `salida`.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>sp</code> empieza en 256, una dirección que no existe?</summary>

Porque `PUSH` decrementa **antes** de escribir: el primer valor apilado va a la dirección 255, la última de la memoria, y la pila crece hacia el programa, que está al principio. Si `sp` empezara en 255, la última palabra se quedaría sin usar. Es la misma convención que x86-64 (capítulo 9): `rsp` apunta al último elemento apilado, no al primer hueco libre. Cuando la pila está vacía, `sp` apunta justo después del final.

Piensa también qué hacer si un programa hace `POP` con la pila vacía o apila tanto que llega a su propio código: la especificación no lo dice. Lo más sencillo y honesto es lanzar `RuntimeError`, en lugar de leer o escribir fuera de la memoria.
</details>

<details class="ej" markdown="1">
<summary>Pista: convertir a con signo</summary>

Si el bit 15 está a 1, el valor con signo es el patrón menos 2^16: `valor - 0x10000 if valor & 0x8000 else valor`. Es la definición de complemento a dos del capítulo 2. Haz una función aparte: también te servirá para la traza.
</details>

## Etapa 5: el ensamblador de dos pasadas

`ensamblar(texto)` convierte el texto en una lista de palabras. El problema son las etiquetas: `JZ fin` puede aparecer **antes** de la línea `fin:`, cuando aún no sabes su dirección. Por eso se hace en dos pasadas:

1. **Primera pasada**: recorre las líneas, quita comentarios y espacios, separa etiquetas e instrucciones, y apunta en un diccionario la dirección de cada etiqueta, que es simplemente cuántas palabras llevas hasta ese punto (cada instrucción o `.word` ocupa una).
2. **Segunda pasada**: codifica cada instrucción, sustituyendo las etiquetas por sus direcciones.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo organizo la validación de operandos sin un <code>if</code> por instrucción?</summary>

Describe cada instrucción con una cadena que diga qué operandos espera: por ejemplo, `"rr"` para `ADD` (dos registros), `"ri"` para `LOADI` (registro e inmediato), `"rd"` para `LOAD` y `STORE` (registro y dirección entre corchetes), `"e"` para los saltos y `CALL` (una dirección o etiqueta), `"r"` para `PUSH`, `POP` y `OUT`, y `""` para `HALT` y `RET`. Así la segunda pasada es un bucle genérico: comprueba que el número de operandos coincide con la longitud de la cadena y procesa cada uno según su letra. Los registros van a `ra` y luego a `rb`; inmediatos y direcciones, a `inm`.
</details>

<details class="ej" markdown="1">
<summary>Pista: los números</summary>

`int(texto, 0)` entiende `"20"`, `"0x14"` y `"-2"`: la base 0 significa «deduce la base del prefijo». Comprueba los rangos: un inmediato y una dirección van de 0 a 255; un `.word`, de -32768 a 65535, y se guarda con `& 0xFFFF` (así `-2` queda como `0xFFFE`). Y lleva el número de línea a todas las funciones que puedan fallar, para ponerlo en el mensaje: un error sin línea en un programa de cien es casi inútil.
</details>

## Etapa 6: desensamblador y traza

Para depurar programas te hace falta ver qué ocurre en cada paso. Escribe `desensamblar(palabra)`, que devuelve el texto de la instrucción (`"LOAD R1, [20]"`, `"JZ 6"`, `"HALT"`), y una función `traza(cpu)` que ejecute el programa y devuelva una línea por paso con la dirección, la instrucción y el estado de los registros y los *flags* después de ejecutarla.

<details class="ej" markdown="1">
<summary>Pista: reutiliza la tabla de operandos</summary>

La misma tabla de la etapa 5 (`"rr"`, `"rd"`…) te dice cómo escribir cada instrucción: decodifica la palabra, busca el nombre por su opcode y formatea los campos que usa. Ten en cuenta que **cualquier** palabra se puede desensamblar, también un dato: `.word 7` se desensamblará como `HALT`, porque `0x0007` tiene el opcode 0. La CPU no distingue código de datos (capítulo 8) y el desensamblador tampoco.
</details>

## Para ir más allá

- Añade un *flag* **V** de desbordamiento con signo y una instrucción `JL` que salte si `N != V`, y comprueba que arregla el programa del máximo del capítulo 9 con `a = 30000` y `b = -30000`.
- Cuenta los ciclos: supón que las instrucciones que tocan memoria (`LOAD`, `STORE`, `PUSH`, `POP`, `CALL`, `RET`) tardan 3 ciclos y las demás 1, y compara programas equivalentes que usan registros o memoria.
- Haz que el emulador avise cuando un programa escriba sobre su propio código, como el bit NX a escala de páginas (capítulo 14).

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
NOMBRES = ["HALT", "LOADI", "LOAD", "STORE", "ADD", "SUB", "MUL", "MOV",
           "JMP", "JZ", "JN", "PUSH", "POP", "CALL", "RET", "OUT"]
OPCODES = {nombre: op for op, nombre in enumerate(NOMBRES)}
# Operandos: r = registro, i = inmediato, d = [dirección], e = dirección o etiqueta
FORMATOS = {"HALT": "", "LOADI": "ri", "LOAD": "rd", "STORE": "rd", "ADD": "rr",
            "SUB": "rr", "MUL": "rr", "MOV": "rr", "JMP": "e", "JZ": "e", "JN": "e",
            "PUSH": "r", "POP": "r", "CALL": "e", "RET": "", "OUT": "r"}


def codificar(op, ra=0, rb=0, inm=0):
    return (op << 12) | (ra << 10) | (rb << 8) | inm


def decodificar(palabra):
    return palabra >> 12, (palabra >> 10) & 0b11, (palabra >> 8) & 0b11, palabra & 0xFF


def con_signo(valor):
    return valor - 0x10000 if valor & 0x8000 else valor


class CPU:
    def __init__(self, programa):
        if len(programa) > 256:
            raise ValueError("el programa no cabe en la memoria")
        self.memoria = [p & 0xFFFF for p in programa] + [0] * (256 - len(programa))
        self.registros = [0, 0, 0, 0]
        self.pc, self.sp = 0, 256
        self.z = self.n = False
        self.salida = []

    def _apilar(self, valor):
        if self.sp == 0:
            raise RuntimeError("desbordamiento de pila")
        self.sp -= 1
        self.memoria[self.sp] = valor

    def _desapilar(self):
        if self.sp == 256:
            raise RuntimeError("POP o RET con la pila vacía")
        self.sp += 1
        return self.memoria[self.sp - 1]

    def paso(self):
        op, ra, rb, inm = decodificar(self.memoria[self.pc])   # buscar y decodificar
        self.pc = (self.pc + 1) % 256
        r = self.registros
        if op == 0x0:                                        # HALT
            return False
        if op == 0x1:
            r[ra] = inm
        elif op == 0x2:
            r[ra] = self.memoria[inm]
        elif op == 0x3:
            self.memoria[inm] = r[ra]
        elif op in (0x4, 0x5, 0x6):                          # ADD, SUB, MUL
            resultado = [r[ra] + r[rb], r[ra] - r[rb], r[ra] * r[rb]][op - 0x4]
            r[ra] = resultado & 0xFFFF
            self.z, self.n = r[ra] == 0, bool(r[ra] & 0x8000)
        elif op == 0x7:
            r[ra] = r[rb]
        elif op == 0x8 or (op == 0x9 and self.z) or (op == 0xA and self.n):
            self.pc = inm
        elif op == 0xB:
            self._apilar(r[ra])
        elif op == 0xC:
            r[ra] = self._desapilar()
        elif op == 0xD:
            self._apilar(self.pc)
            self.pc = inm
        elif op == 0xE:
            self.pc = self._desapilar()
        elif op == 0xF:
            self.salida.append(con_signo(r[ra]))
        return True                     # JZ y JN que no saltan también llegan aquí

    def ejecutar(self, max_pasos=10_000):
        for _ in range(max_pasos):
            if not self.paso():
                return self.salida
        raise RuntimeError(f"el programa no ha terminado en {max_pasos} pasos")
```

```python
def _numero(texto, linea, minimo, maximo):
    try:
        valor = int(texto, 0)
    except ValueError:
        raise ValueError(f"línea {linea}: número no válido: {texto!r}") from None
    if not minimo <= valor <= maximo:
        raise ValueError(f"línea {linea}: {valor} fuera de rango ({minimo} a {maximo})")
    return valor


def _registro(texto, linea):
    if len(texto) == 2 and texto[0] in "rR" and texto[1] in "0123":
        return int(texto[1])
    raise ValueError(f"línea {linea}: se esperaba un registro R0-R3: {texto!r}")


def _direccion(texto, etiquetas, linea):
    if texto in etiquetas:
        return etiquetas[texto]
    if texto[:1].isdigit():
        return _numero(texto, linea, 0, 255)
    raise ValueError(f"línea {linea}: etiqueta desconocida: {texto!r}")


def _primera_pasada(texto):
    instrucciones, etiquetas = [], {}
    for linea, contenido in enumerate(texto.splitlines(), start=1):
        contenido = contenido.split(";", 1)[0].strip()
        while ":" in contenido:                      # una o varias etiquetas delante
            nombre, contenido = (parte.strip() for parte in contenido.split(":", 1))
            if not nombre.isidentifier() or nombre in etiquetas:
                raise ValueError(f"línea {linea}: etiqueta no válida o repetida: {nombre!r}")
            etiquetas[nombre] = len(instrucciones)
        if contenido:
            mnemonico, *resto = contenido.split(None, 1)     # separa por espacio o tabulador
            operandos = [o.strip() for o in resto[0].split(",")] if resto else []
            instrucciones.append((linea, mnemonico.upper(), operandos))
    return instrucciones, etiquetas


def _codificar_linea(linea, mnemonico, operandos, etiquetas):
    if mnemonico == ".WORD":
        if len(operandos) != 1:
            raise ValueError(f"línea {linea}: .word necesita un valor")
        return _numero(operandos[0], linea, -0x8000, 0xFFFF) & 0xFFFF
    if mnemonico not in FORMATOS:
        raise ValueError(f"línea {linea}: instrucción desconocida: {mnemonico}")
    formato = FORMATOS[mnemonico]
    if len(operandos) != len(formato):
        raise ValueError(f"línea {linea}: {mnemonico} espera {len(formato)} operandos")
    registros, inm = [], 0
    for tipo, texto in zip(formato, operandos):
        if tipo == "r":
            registros.append(_registro(texto, linea))
        elif tipo == "i":
            inm = _numero(texto, linea, 0, 255)
        elif tipo == "e":
            inm = _direccion(texto, etiquetas, linea)
        elif texto.startswith("[") and texto.endswith("]"):
            inm = _direccion(texto[1:-1].strip(), etiquetas, linea)
        else:
            raise ValueError(f"línea {linea}: la dirección va entre corchetes: {texto!r}")
    return codificar(OPCODES[mnemonico], *registros, inm=inm)


def ensamblar(texto):
    instrucciones, etiquetas = _primera_pasada(texto)
    if len(instrucciones) > 256:
        raise ValueError("el programa no cabe en la memoria")
    return [_codificar_linea(*instruccion, etiquetas) for instruccion in instrucciones]


def desensamblar(palabra):
    op, ra, rb, inm = decodificar(palabra)
    nombre = NOMBRES[op]
    operandos = {"": [], "ri": [f"R{ra}", str(inm)], "rd": [f"R{ra}", f"[{inm}]"],
                 "rr": [f"R{ra}", f"R{rb}"], "r": [f"R{ra}"], "e": [str(inm)]}
    return " ".join([nombre, ", ".join(operandos[FORMATOS[nombre]])]).strip()


def traza(cpu, max_pasos=1000):
    lineas = []
    for _ in range(max_pasos):
        pc = cpu.pc
        texto = desensamblar(cpu.memoria[pc])
        sigue = cpu.paso()
        regs = " ".join(f"R{i}={con_signo(v)}" for i, v in enumerate(cpu.registros))
        lineas.append(f"{pc:02} {texto:<15} {regs} Z={cpu.z:d} N={cpu.n:d}")
        if not sigue:
            return lineas
    raise RuntimeError("demasiados pasos")


print(comprobar(ensamblar, CPU))  # => todas las pruebas superadas
print(desensamblar(0x2814), "|", desensamblar(0xA007), "|", desensamblar(0xE000))  # => LOAD R2, [20] | JN 7 | RET
lineas = traza(CPU(ensamblar("LOADI R0, 3\nLOADI R1, 5\nSUB R0, R1\nOUT R0\nHALT")))
print(lineas[2])  # => 02 SUB R0, R1      R0=-2 R1=5 R2=0 R3=0 Z=0 N=1
print(len(lineas), lineas[-1].split()[1])  # => 5 HALT
```

Y los programas del capítulo 9:

```python
suma = ensamblar("""
        LOADI R0, 0
        LOADI R1, 10
        LOADI R2, 1
bucle:  ADD R0, R1
        SUB R1, R2
        JZ fin
        JMP bucle
fin:    OUT R0
        HALT
""")
print(CPU(suma).ejecutar(), len(traza(CPU(suma))))  # => [55] 44
maximo = """
        LOAD R0, [a]
        LOAD R1, [b]
        MOV R2, R0
        SUB R2, R1
        JN b_mayor
        OUT R0
        HALT
b_mayor: OUT R1
        HALT
a:      .word {}
b:      .word {}
"""
print(CPU(ensamblar(maximo.format(7, -3))).ejecutar())  # => [7]
print(CPU(ensamblar(maximo.format(30000, -30000))).ejecutar())  # => [-30000]
```

El último resultado es el fallo del capítulo 9: `30000 - (-30000)` desborda los 16 bits, N sale a 1 y el programa elige el número equivocado.

Detalles que merece la pena mirar:

- `paso()` incrementa el `pc` **antes** de ejecutar, como en el capítulo 8. Por eso los saltos solo lo sobrescriben y `CALL` apila directamente `self.pc`, que ya es la dirección de vuelta.
- Los registros y la memoria guardan siempre valores de 0 a 65535 (`& 0xFFFF`), y el signo solo aparece al interpretar: en N (el bit 15), en `OUT` y en la traza. Es la idea del capítulo 6: el sumador no sabe de signos.
- `JZ` y `JN` comparten rama con `JMP` mediante una condición compuesta; cuando no se cumple su *flag*, no hacen nada y el `pc` ya apunta a la siguiente instrucción.
- La especificación no dice qué pasa con un `POP` sobre la pila vacía, ni si el `pc` puede salirse de la memoria: aquí la pila lanza `RuntimeError`, y el `pc` da la vuelta de 255 a 0 (`% 256`), como haría un contador de 8 bits (capítulo 7).
- Las etiquetas distinguen mayúsculas de minúsculas (`fin` y `FIN` son distintas); los mnemónicos y los registros, no.
- El ensamblador es de **dos pasadas** porque las etiquetas pueden usarse antes de definirse. La primera pasada solo necesita saber cuánto ocupa cada línea; aquí es fácil porque todo ocupa una palabra. En x86-64, con instrucciones de longitud variable (capítulo 9), la longitud de un salto depende de la distancia a su etiqueta, y los ensambladores reales tienen que iterar.
- `traza` es el embrión de un depurador: lo que hace `gdb` con `stepi` e `info registers`.
</details>
