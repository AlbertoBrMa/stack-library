# Proyecto: un compilador mínimo

Un compilador parece magia negra hasta que escribes uno. En este proyecto vas a construir, en Python, un compilador completo para un lenguaje diminuto: expresiones enteras con `+`, `-`, `*`, paréntesis y menos unario, variables de una letra, asignaciones como `x = 3 * (y + 1)` separadas por `;`, y `print x` para sacar un valor. El destino no es x86-64, sino el ensamblador de la CPU de juguete T16 del capítulo 10, así que podrás ejecutar en tu emulador lo que genere tu compilador y comprobar que da lo mismo que un intérprete.

Vas a recorrer las fases de cualquier compilador real: el **analizador léxico** (texto a *tokens*), el **analizador sintáctico** (*tokens* a árbol), un **intérprete** del árbol que sirve de referencia, la **generación de código** con la pila de la T16 y una **optimización**, el plegado de constantes. Repasa antes los capítulos 8 a 10 (la T16), el 16 (el intérprete de árbol y la máquina de pila) y el 17 (la pila, `PUSH` y `POP`).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código.

## Qué vas a construir

Cinco funciones que se encadenan:

```py
fuente = "x = 3 * (y + 1); y = x - 50; print x; print y * y"

tokens = tokenizar(fuente)        # ['x', '=', 3, '*', '(', 'y', '+', 1, ')', ';', ...]
arbol = analizar(tokens)          # [('=', 'x', ('*', ('num', 3), ...)), ...]
print(interpretar(arbol))         # [3, 2209]   el intérprete de referencia

asm = generar(plegar(arbol))      # texto en ensamblador de la T16
print(CPU(ensamblar(asm)).ejecutar())   # [3, 2209]   lo mismo, en la T16
```

El lenguaje, con más precisión:

- Un programa es una lista de **sentencias** separadas por `;` (se admite un `;` al final; el programa vacío vale).
- Una sentencia es una asignación, `x = expresión`, o `print expresión`.
- Las variables son **una letra minúscula** (`a`–`z`). Una variable que no se ha asignado vale 0.
- Los números son enteros decimales no negativos, de cualquier tamaño (`-5` es el menos unario aplicado a 5).
- La aritmética es la de la T16: **16 bits**, módulo 2^16, y `print` saca el valor leído con signo (complemento a dos, capítulo 2). `print 200 * 200` saca `-25536`.

## La T16, en versión compacta

Este es el emulador y el ensamblador de la T16 del capítulo 10, en una versión compacta para que el capítulo sea autónomo. Si hiciste aquel proyecto, usa el tuyo: tiene la misma interfaz (`ensamblar(texto)`, `CPU(programa)`, `cpu.ejecutar()`, `desensamblar(palabra)`) y la misma sintaxis. Recuerda la codificación: 4 bits de código de operación, 2 de `ra`, 2 de `rb` y 8 de inmediato o dirección. Sigue las mismas decisiones que el capítulo 10 en lo que el contrato no fija: `PUSH` o `CALL` con la pila llena y `POP` o `RET` con la pila vacía lanzan `RuntimeError`, el `pc` da la vuelta de 255 a 0, las etiquetas distinguen mayúsculas y `.word` solo admite números.

```python
import re

MNEMONICOS = ["HALT", "LOADI", "LOAD", "STORE", "ADD", "SUB", "MUL", "MOV",
              "JMP", "JZ", "JN", "PUSH", "POP", "CALL", "RET", "OUT"]
# Operandos de cada instrucción: r = registro (ra, luego rb), i = inmediato, d = dirección, m = [dirección]
FORMATOS = {"HALT": "", "LOADI": "ri", "LOAD": "rm", "STORE": "rm", "ADD": "rr",
            "SUB": "rr", "MUL": "rr", "MOV": "rr", "JMP": "d", "JZ": "d", "JN": "d",
            "PUSH": "r", "POP": "r", "CALL": "d", "RET": "", "OUT": "r"}


def con_signo(valor):
    return valor - 0x10000 if valor & 0x8000 else valor


class CPU:
    def __init__(self, programa):
        if len(programa) > 256:
            raise ValueError("el programa no cabe en 256 palabras")
        self.memoria = [p & 0xFFFF for p in programa] + [0] * (256 - len(programa))
        self.registros = [0, 0, 0, 0]
        self.pc, self.sp = 0, 256
        self.z = self.n = False
        self.salida = []

    def _flags(self, valor):
        self.z, self.n = valor == 0, bool(valor & 0x8000)
        return valor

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
        palabra = self.memoria[self.pc]
        self.pc = (self.pc + 1) % 256
        op, ra, rb, inm = palabra >> 12, (palabra >> 10) & 3, (palabra >> 8) & 3, palabra & 0xFF
        r, mem = self.registros, self.memoria
        if op == 0x0:
            return False
        elif op == 0x1:
            r[ra] = inm
        elif op == 0x2:
            r[ra] = mem[inm]
        elif op == 0x3:
            mem[inm] = r[ra]
        elif op in (0x4, 0x5, 0x6):
            resultado = {4: r[ra] + r[rb], 5: r[ra] - r[rb], 6: r[ra] * r[rb]}[op]
            r[ra] = self._flags(resultado & 0xFFFF)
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
        return True

    def ejecutar(self, max_pasos=10_000):
        for _ in range(max_pasos):
            if not self.paso():
                return self.salida
        raise RuntimeError(f"más de {max_pasos} pasos sin llegar a HALT")


def _numero(texto, etiquetas, linea):
    if texto in etiquetas:
        return etiquetas[texto]
    try:
        return int(texto, 0)
    except ValueError:
        raise ValueError(f"línea {linea}: valor desconocido {texto!r}") from None


def _registro(texto, linea):
    if not re.fullmatch(r"[rR][0-3]", texto):
        raise ValueError(f"línea {linea}: registro no válido {texto!r}")
    return int(texto[1])


def ensamblar(texto):
    lineas, etiquetas = [], {}
    for numero, linea in enumerate(texto.splitlines(), start=1):   # primera pasada
        linea = linea.split(";")[0].strip()
        while (m := re.match(r"([A-Za-z_]\w*)\s*:", linea)):
            if m.group(1) in etiquetas:
                raise ValueError(f"línea {numero}: etiqueta repetida {m.group(1)!r}")
            etiquetas[m.group(1)] = len(lineas)
            linea = linea[m.end():].strip()
        if linea:
            lineas.append((numero, linea))
    programa = []
    for numero, linea in lineas:                                    # segunda pasada
        nombre, _, resto = linea.partition(" ")
        nombre = nombre.upper()
        operandos = [o.strip() for o in resto.split(",")] if resto.strip() else []
        if nombre == ".WORD":
            if len(operandos) != 1:
                raise ValueError(f"línea {numero}: .word necesita un valor")
            valor = _numero(operandos[0], {}, numero)       # .word solo admite números
            if not -0x8000 <= valor <= 0xFFFF:
                raise ValueError(f"línea {numero}: {valor} no cabe en 16 bits")
            programa.append(valor & 0xFFFF)
            continue
        if nombre not in FORMATOS:
            raise ValueError(f"línea {numero}: instrucción desconocida {nombre!r}")
        formato = FORMATOS[nombre]
        if len(operandos) != len(formato):
            raise ValueError(f"línea {numero}: {nombre} lleva {len(formato)} operandos")
        regs, inm = [], 0
        for tipo, op in zip(formato, operandos):
            if tipo == "r":
                regs.append(_registro(op, numero))
                continue
            if tipo == "m":
                if not (op.startswith("[") and op.endswith("]")):
                    raise ValueError(f"línea {numero}: falta [ ] en {op!r}")
                op = op[1:-1].strip()
            inm = _numero(op, etiquetas, numero)
            if not 0 <= inm <= 255:
                raise ValueError(f"línea {numero}: {inm} no cabe en 8 bits")
        ra, rb = (regs + [0, 0])[:2]
        programa.append(MNEMONICOS.index(nombre) << 12 | ra << 10 | rb << 8 | inm)
    return programa


def desensamblar(palabra):
    nombre = MNEMONICOS[palabra >> 12]
    ra, rb, inm = (palabra >> 10) & 3, (palabra >> 8) & 3, palabra & 0xFF
    partes = {"r": [f"R{ra}", f"R{rb}"], "i": str(inm), "d": str(inm), "m": f"[{inm}]"}
    formato = FORMATOS[nombre]
    operandos = [partes["r"][formato[:k].count("r")] if t == "r" else partes[t]
                 for k, t in enumerate(formato)]
    return f"{nombre} {', '.join(operandos)}".strip()
```

Una prueba rápida, con el bucle de suma del capítulo 9:

```python
suma = ensamblar("""
        LOADI R0, 0       ; total
        LOADI R1, 10      ; contador
        LOADI R2, 1
bucle:  ADD R0, R1
        SUB R1, R2        ; contador - 1: pone Z al llegar a 0
        JZ fin
        JMP bucle
fin:    OUT R0
        HALT
""")
print(CPU(suma).ejecutar())  # => [55]
print(desensamblar(suma[3]))  # => ADD R0, R1
print(hex(suma[3]))  # => 0x4100
```

## Las pruebas

Este es el banco de pruebas. Cópialo a tu archivo y llama a `comprobar(ensamblar, CPU, tokenizar, analizar, interpretar, generar, plegar)` cuando termines cada etapa; al principio fallarán las de las etapas que no has hecho, es lo normal. Mientras no tengas una función, pásale una provisional que lance `NotImplementedError`.

```python
def comprobar(ensamblar, CPU, tokenizar, analizar, interpretar, generar, plegar):
    def fuente_a_ast(fuente):
        return analizar(tokenizar(fuente))

    def en_t16(sentencias):
        return CPU(ensamblar(generar(sentencias))).ejecutar()

    # Etapa 1: analizador léxico
    assert tokenizar("x = 3*(y+1); print x") == [
        "x", "=", 3, "*", "(", "y", "+", 1, ")", ";", "print", "x"]
    assert tokenizar("  a=1000\n;b = -a ") == ["a", "=", 1000, ";", "b", "=", "-", "a"]
    for malo in ["x = 3 / 2", "total = 1", "x = 1.5"]:
        try:
            tokenizar(malo)
            raise AssertionError(f"tokenizar({malo!r}) debería lanzar ValueError")
        except ValueError:
            pass

    # Etapa 2: analizador sintáctico
    assert fuente_a_ast("x = 1 + 2 * 3") == [
        ("=", "x", ("+", ("num", 1), ("*", ("num", 2), ("num", 3))))]
    assert fuente_a_ast("print 8 - 2 - 1") == [
        ("print", ("-", ("-", ("num", 8), ("num", 2)), ("num", 1)))]
    assert fuente_a_ast("y = -x * (2 + z);") == [
        ("=", "y", ("*", ("neg", ("var", "x")), ("+", ("num", 2), ("var", "z"))))]
    assert fuente_a_ast("a = 1; print a") == [("=", "a", ("num", 1)), ("print", ("var", "a"))]
    assert fuente_a_ast("") == []
    for malo in ["x = (1", "x = 1 +", "3 = x", "print", "x = 1 print x", "x 1"]:
        try:
            fuente_a_ast(malo)
            raise AssertionError(f"analizar({malo!r}) debería lanzar ValueError")
        except ValueError:
            pass

    # Etapa 3: intérprete (aritmética de 16 bits, salida con signo)
    assert interpretar(fuente_a_ast("print 1 + 2 * 3; print (1 + 2) * 3")) == [7, 9]
    assert interpretar(fuente_a_ast("a = 5; b = a * a - 3 * a; print b; print -b")) == [10, -10]
    assert interpretar(fuente_a_ast("print 300 * 300; print 200 * 200; print 0 - 1")) == [
        24464, -25536, -1]
    assert interpretar(fuente_a_ast("print z")) == [0]

    # Etapa 4: generación de código (asignaciones; variables al final del programa)
    programa = ensamblar(generar(fuente_a_ast("x = 3 * (2 + 4) - 1")))
    cpu = CPU(programa)
    assert cpu.ejecutar() == []
    assert cpu.memoria[len(programa) - 1] == 17
    assert cpu.sp == 256, "la pila tiene que quedar vacía al terminar"

    # Etapa 5: print, y la T16 tiene que dar lo mismo que el intérprete
    programas = [
        "print 1 + 2 * 3",
        "x = 3 * (y + 1); print x",
        "a = 5; b = a * a - 3 * a; print b; print -b",
        "print 1000; print 300 * 300; print 200 * 200; print 0 - 1",
        "x = 7; x = x * x; x = x - 100; print x",
        "print (1 + 2) * (3 + 4) - -5",
        "n = 65535; print n + 1; print -(-n)",
        "a = 2; b = 3; c = a * (b + (a * (b + (a * (b + 1))))); print c",
    ]
    for fuente in programas:
        esperado = interpretar(fuente_a_ast(fuente))
        assert en_t16(fuente_a_ast(fuente)) == esperado, fuente

    # Etapa 6: plegado de constantes
    assert plegar(fuente_a_ast("x = 2 * 3 + y")) == [
        ("=", "x", ("+", ("num", 6), ("var", "y")))]
    assert plegar(fuente_a_ast("print -(2 - 5) * 4")) == [("print", ("num", 12))]
    assert plegar(fuente_a_ast("print x + 1 + 2")) == fuente_a_ast("print x + 1 + 2")
    for fuente in programas:
        plegado = plegar(fuente_a_ast(fuente))
        assert en_t16(plegado) == interpretar(fuente_a_ast(fuente)), fuente
    sin = ensamblar(generar(fuente_a_ast("print (1 + 2) * (3 + 4)")))
    con = ensamblar(generar(plegar(fuente_a_ast("print (1 + 2) * (3 + 4)"))))
    assert len(con) < len(sin)

    return "todas las pruebas superadas"
```

Fíjate en cómo se prueba un compilador: además de comprobar algunos resultados concretos, la etapa 5 ejecuta varios programas con el intérprete y con el código generado y exige que den **lo mismo**. Es la técnica de las **pruebas diferenciales**: dos implementaciones independientes de la misma semántica, una muy simple (el intérprete) y otra compleja (el compilador). Así se prueban también compiladores de verdad, como GCC o Clang.

## Etapa 1: el analizador léxico

`tokenizar(texto)` convierte el texto en una lista de ***tokens***, las «palabras» del lenguaje. Los números se convierten a `int`; todo lo demás (variables, la palabra `print` y los símbolos `+ - * ( ) = ;`) va como `str`. Los espacios y saltos de línea se descartan. Cualquier otro carácter, o una palabra de varias letras que no sea `print`, lanza `ValueError`.

Separar esta fase simplifica todo lo que viene después: el analizador sintáctico ya no tiene que pensar en espacios, ni en que `1000` son cuatro caracteres. CPython hace lo mismo: su analizador trabaja sobre los *tokens* que le da un tokenizador, no sobre caracteres.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo leo un número de varias cifras?</summary>

Recorre el texto con un índice `i` en un `while` (no un `for`, porque a veces avanzarás más de un carácter). Cuando `texto[i]` sea una cifra, avanza otro índice mientras siga habiendo cifras y convierte el trozo entero con `int(...)`. Lo mismo con las letras: lee la palabra entera y luego decide si es `print`, una variable o un error. Leer la palabra completa antes de decidir es lo que evita que `printx` se trate como `print` seguido de `x`.
</details>

## Etapa 2: el analizador sintáctico

`analizar(tokens)` construye el árbol (**AST**). Usa estas tuplas:

| Nodo | Significa |
|---|---|
| `("num", 3)` | un número |
| `("var", "x")` | una variable |
| `("neg", e)` | menos unario |
| `("+", a, b)`, `("-", a, b)`, `("*", a, b)` | operaciones |
| `("=", "x", e)` | sentencia de asignación |
| `("print", e)` | sentencia `print` |

La dificultad es la **precedencia**: en `1 + 2 * 3` la multiplicación va antes, y en `8 - 2 - 1` las restas se agrupan por la izquierda (`(8 - 2) - 1`). Ambas cosas se resuelven escribiendo la gramática por niveles, de menos a más prioridad, y una función por nivel (un analizador de **descenso recursivo**):

```text
programa  := [ sentencia { ";" sentencia } [";"] ]
sentencia := "print" expresion | variable "=" expresion
expresion := termino { ("+" | "-") termino }
termino   := factor { "*" factor }
factor    := "-" factor | numero | variable | "(" expresion ")"
```

Las llaves `{ }` significan «cero o más veces» y los corchetes, «opcional». Cualquier *token* inesperado o que falte lanza `ValueError`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo empiezo?</summary>

Guarda la lista de *tokens* y una posición, y escribe dos ayudantes: `mirar()`, que devuelve el *token* actual sin avanzar (o `None` al final), y `tomar(esperado=None)`, que lo devuelve, avanza y lanza `ValueError` si no es el esperado o no hay más. Con eso, cada regla de la gramática se traduce casi literalmente: `termino` llama a `factor`, y mientras `mirar()` sea `"*"`, toma el `*`, llama otra vez a `factor` y combina.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué así sale bien la precedencia y la asociatividad?</summary>

`expresion` nunca ve un `*` suelto: cuando le pide un operando a `termino`, este ya se ha comido todas las multiplicaciones seguidas y devuelve un subárbol completo. Por eso `*` queda más abajo en el árbol y se calcula antes. La asociatividad sale del bucle: en `8 - 2 - 1`, `expresion` construye `("-", 8, 2)` y luego lo usa como lado izquierdo del siguiente: `("-", ("-", 8, 2), 1)`. Si escribieras `expresion := termino "-" expresion` (recursión por la derecha), te saldría `8 - (2 - 1)`, que es otro número.
</details>

## Etapa 3: el intérprete de referencia

`interpretar(sentencias)` ejecuta el árbol y devuelve la lista de valores que saca `print`. Es un intérprete de árbol como el del capítulo 16, con un diccionario para las variables (las que no existen valen 0).

La pega es la aritmética de 16 bits. No hace falta truncar después de cada operación: la suma, la resta y la multiplicación **conservan los restos** (el resto de `a + b` entre 2^16 solo depende de los restos de `a` y de `b`, y lo mismo con `-` y `*`). Así que puedes calcular con los enteros de Python, que no se desbordan, y reducir solo al imprimir: quedarte con los 16 bits bajos y leerlos con signo.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo leo 16 bits con signo?</summary>

Primero `valor & 0xFFFF` (los 16 bits bajos, capítulo 5; funciona también con negativos en Python, que se comportan como si tuvieran infinitos unos a la izquierda). Si el bit 15 está a 1 (`valor & 0x8000`), el número es negativo en complemento a dos y vale `valor - 0x10000`. Es la misma función que necesita `OUT` en el emulador.
</details>

## Etapa 4: generación de código

`generar(sentencias)` devuelve el **texto** del programa en ensamblador de la T16. La idea es la máquina de pila del capítulo 16, usando la pila real de la T16 (capítulo 17). La regla que lo hace todo sencillo: **el código de cada expresión deja su valor en la cima de la pila**, y nada más.

| Nodo | Código |
|---|---|
| número `n` (0–255) | `LOADI R0, n` · `PUSH R0` |
| variable `x` | `LOAD R0, [vx]` · `PUSH R0` |
| `a op b` | código de `a` · código de `b` · `POP R1` · `POP R0` · `ADD/SUB/MUL R0, R1` · `PUSH R0` |
| `-a` | código de `a` · `POP R1` · `LOADI R0, 0` · `SUB R0, R1` · `PUSH R0` |
| `x = e` | código de `e` · `POP R0` · `STORE R0, [vx]` |

Al final, `HALT` y, **después**, una palabra `.word 0` por variable, con su etiqueta (`vx: .word 0`): las variables viven en direcciones fijas al final del programa, justo detrás del código. Las pruebas de esta etapa lo usan: ejecutan `x = 3 * (2 + 4) - 1` y miran la última palabra de la memoria del programa.

Queda un problema: `LOADI` solo tiene 8 bits de inmediato, así que `1000` no cabe. La solución es la de los compiladores de verdad con las constantes grandes (en ARM64, por ejemplo, las instrucciones también tienen un tamaño fijo y los inmediatos son cortos): guardar el número **en memoria**, en una palabra `.word` con su etiqueta (`k0: .word 1000`), y cargarlo con `LOAD R0, [k0]`. Como `.word` admite 0–65535, guarda `n & 0xFFFF`. Pon estas constantes entre el `HALT` y las variables.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>POP R1</code> antes que <code>POP R0</code>?</summary>

Porque el operando derecho se apiló el último, así que sale primero. Si sacas primero el izquierdo, `8 - 2` te dará `2 - 8`. Con `+` y `*` no lo notarías nunca (son conmutativas): por eso las pruebas tienen restas.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé qué variables existen?</summary>

Apúntalas mientras generas: cada vez que una sentencia o una expresión nombra una variable, añádela a una lista si no estaba. Al final, recorre esa lista para emitir las `.word 0`. Las etiquetas pueden usarse antes de definirse porque el ensamblador del capítulo 10 hace dos pasadas: la primera solo recoge etiquetas. Usa etiquetas de letras y cifras (`vx`, `k0`), que cualquier ensamblador de la T16 acepta.
</details>

## Etapa 5: `print` con `OUT`

`print e` es código de `e`, `POP R0` y `OUT R0`. `OUT` ya lee el registro con signo, igual que tu intérprete al imprimir. Con esto, la etapa 5 de las pruebas compara el intérprete y la T16 en ocho programas: precedencias, restas encadenadas, menos unario, variables sin asignar, constantes grandes y desbordamientos de 16 bits.

<details class="ej" markdown="1">
<summary>Pista: un programa da bien en el intérprete y mal en la T16</summary>

Imprime el ensamblador generado y ejecútalo paso a paso con `cpu.paso()`, mirando `cpu.registros`, `cpu.sp` y la pila (`cpu.memoria[cpu.sp:]`) tras cada instrucción, con `desensamblar(cpu.memoria[cpu.pc])` para saber cuál va a ejecutarse. Los fallos típicos son el orden de los `POP`, olvidar un `PUSH` (la pila queda descompensada y `cpu.sp` no vuelve a 256) y la colisión entre un literal mayor de 255 y `LOADI`. Si un programa largo da `RuntimeError` por exceso de pasos, probablemente un salto o un `RET` ha ido a parar a los datos.
</details>

## Etapa 6: plegado de constantes

El código generado es correcto, pero ingenuo: `print (1 + 2) * (3 + 4)` calcula en la T16 algo que se sabía al compilar. `plegar(sentencias)` devuelve un árbol nuevo en el que cada operación cuyos operandos son números se ha sustituido por su resultado: `(1 + 2) * (3 + 4)` pasa a `("num", 21)`, y `-(2 - 5) * 4` a `("num", 12)`. Es la misma optimización que hace CPython (capítulo 16) y que hace desaparecer el código en `-O2` (capítulo 9).

Plegar no reordena: `x + 1 + 2` es `(x + 1) + 2`, y como `x + 1` no es constante, se queda igual. Reescribirlo como `x + 3` es otra optimización (reasociar), válida aquí porque la suma módulo 2^16 es asociativa, pero no en coma flotante (capítulo 3): por eso los compiladores de C no la hacen con `double` salvo que se lo pidas con `-ffast-math`.

<details class="ej" markdown="1">
<summary>Pista: ¿en qué orden pliego?</summary>

De abajo arriba: pliega primero los hijos y luego mira si los dos han quedado convertidos en `("num", …)`. Así `(1 + 2) * 3` se pliega entero en una sola pasada. Para calcular el valor, reutiliza la función de evaluar del intérprete: si el plegado y el intérprete usan el mismo código, no pueden discrepar. Y no te preocupes por los números grandes o negativos que salgan: `generar` ya sabe guardarlos con `.word`.
</details>

## Para ir más allá

- **Optimización de mirilla** (*peephole*): el código tiene muchos `PUSH R0` seguidos de `POP R0`, que no hacen nada. Recorre la lista de instrucciones y borra esas parejas (y convierte `PUSH R0` · `POP R1` en `MOV R1, R0`). Mide cuántas instrucciones se ahorran.
- **Usa los registros**: con cuatro registros, una expresión poco profunda no necesita la pila. Genera el código para dejar cada valor en un registro libre y usa la pila solo cuando se acaben (es la **asignación de registros**).
- Añade **comparaciones y `while`** (`while x - 10 { … }` mientras no sea cero), con `JZ` y `JMP` a etiquetas generadas. Con eso tu lenguaje ya puede calcular cualquier cosa.
- Añade **funciones** con `CALL` y `RET`, pasando argumentos por la pila como en el capítulo 17.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
SIMBOLOS = set("+-*()=;")


def tokenizar(texto):
    tokens, i = [], 0
    while i < len(texto):
        c = texto[i]
        if c.isspace():
            i += 1
        elif c in SIMBOLOS:
            tokens.append(c)
            i += 1
        elif c.isdigit():
            fin = i
            while fin < len(texto) and texto[fin].isdigit():
                fin += 1
            tokens.append(int(texto[i:fin]))
            i = fin
        elif "a" <= c <= "z":
            fin = i
            while fin < len(texto) and "a" <= texto[fin] <= "z":
                fin += 1
            palabra = texto[i:fin]
            if len(palabra) > 1 and palabra != "print":
                raise ValueError(f"posición {i}: {palabra!r} no es una variable de una letra")
            tokens.append(palabra)
            i = fin
        else:
            raise ValueError(f"posición {i}: carácter inesperado {c!r}")
    return tokens


def es_variable(token):
    return isinstance(token, str) and len(token) == 1 and "a" <= token <= "z"


class Analizador:
    def __init__(self, tokens):
        self.tokens, self.pos = tokens, 0

    def mirar(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def tomar(self, esperado=None):
        token = self.mirar()
        if token is None or (esperado is not None and token != esperado):
            raise ValueError(f"token {self.pos}: se esperaba {esperado or 'algo'}, hay {token!r}")
        self.pos += 1
        return token

    def programa(self):
        sentencias = []
        while self.mirar() is not None:
            sentencias.append(self.sentencia())
            if self.mirar() is not None:
                self.tomar(";")
        return sentencias

    def sentencia(self):
        if self.mirar() == "print":
            self.tomar()
            return ("print", self.expresion())
        nombre = self.tomar()
        if not es_variable(nombre):
            raise ValueError(f"token {self.pos - 1}: {nombre!r} no es una variable")
        self.tomar("=")
        return ("=", nombre, self.expresion())

    def expresion(self):
        nodo = self.termino()
        while self.mirar() in ("+", "-"):
            op = self.tomar()
            nodo = (op, nodo, self.termino())
        return nodo

    def termino(self):
        nodo = self.factor()
        while self.mirar() == "*":
            self.tomar()
            nodo = ("*", nodo, self.factor())
        return nodo

    def factor(self):
        token = self.tomar()
        if token == "-":
            return ("neg", self.factor())
        if token == "(":
            nodo = self.expresion()
            self.tomar(")")
            return nodo
        if isinstance(token, int):
            return ("num", token)
        if es_variable(token):
            return ("var", token)
        raise ValueError(f"token {self.pos - 1}: {token!r} inesperado")


def analizar(tokens):
    return Analizador(tokens).programa()


def con_signo16(valor):
    valor &= 0xFFFF
    return valor - 0x10000 if valor & 0x8000 else valor


def evaluar(nodo, variables):
    tipo = nodo[0]
    if tipo == "num":
        return nodo[1]
    if tipo == "var":
        return variables.get(nodo[1], 0)
    if tipo == "neg":
        return -evaluar(nodo[1], variables)
    a, b = evaluar(nodo[1], variables), evaluar(nodo[2], variables)
    return {"+": a + b, "-": a - b, "*": a * b}[tipo]


def interpretar(sentencias):
    variables, salida = {}, []
    for sentencia in sentencias:
        if sentencia[0] == "print":
            salida.append(con_signo16(evaluar(sentencia[1], variables)))
        else:
            variables[sentencia[1]] = evaluar(sentencia[2], variables)
    return salida


INSTRUCCION = {"+": "ADD", "-": "SUB", "*": "MUL"}


def generar(sentencias):
    codigo, variables, constantes = [], [], {}

    def variable(nombre):
        if nombre not in variables:
            variables.append(nombre)
        return f"v{nombre}"

    def expresion(nodo):
        tipo = nodo[0]
        if tipo == "num" and 0 <= nodo[1] <= 255:
            codigo.append(f"LOADI R0, {nodo[1]}")
        elif tipo == "num":
            valor = nodo[1] & 0xFFFF
            etiqueta = constantes.setdefault(valor, f"k{len(constantes)}")
            codigo.append(f"LOAD R0, [{etiqueta}]")
        elif tipo == "var":
            codigo.append(f"LOAD R0, [{variable(nodo[1])}]")
        elif tipo == "neg":
            expresion(nodo[1])
            codigo.extend(["POP R1", "LOADI R0, 0", "SUB R0, R1"])
        else:
            expresion(nodo[1])
            expresion(nodo[2])
            codigo.extend(["POP R1", "POP R0", f"{INSTRUCCION[tipo]} R0, R1"])
        codigo.append("PUSH R0")

    for sentencia in sentencias:
        if sentencia[0] == "print":
            expresion(sentencia[1])
            codigo += ["POP R0", "OUT R0"]
        else:
            destino = variable(sentencia[1])
            expresion(sentencia[2])
            codigo += ["POP R0", f"STORE R0, [{destino}]"]
    codigo.append("HALT")
    codigo += [f"{etiqueta}: .word {valor}" for valor, etiqueta in constantes.items()]
    codigo += [f"v{nombre}: .word 0" for nombre in variables]
    return "\n".join(codigo)


def plegar_expresion(nodo):
    tipo = nodo[0]
    if tipo in ("num", "var"):
        return nodo
    if tipo == "neg":
        hijo = plegar_expresion(nodo[1])
        return ("num", -hijo[1]) if hijo[0] == "num" else ("neg", hijo)
    izq, der = plegar_expresion(nodo[1]), plegar_expresion(nodo[2])
    if izq[0] == "num" and der[0] == "num":
        return ("num", evaluar((tipo, izq, der), {}))
    return (tipo, izq, der)


def plegar(sentencias):
    resultado = []
    for sentencia in sentencias:
        if sentencia[0] == "print":
            resultado.append(("print", plegar_expresion(sentencia[1])))
        else:
            resultado.append(("=", sentencia[1], plegar_expresion(sentencia[2])))
    return resultado

print(comprobar(ensamblar, CPU, tokenizar, analizar, interpretar, generar, plegar))  # => todas las pruebas superadas
```

Para ver lo que genera:

```python
arbol = analizar(tokenizar("x = 3 * (y + 1); y = x - 50; print x; print y * y"))
print(interpretar(arbol))  # => [3, 2209]
print(CPU(ensamblar(generar(arbol))).ejecutar())  # => [3, 2209]
print(len(ensamblar(generar(arbol))))  # => 43
asm = generar(plegar(analizar(tokenizar("print 1000 - 2 * 3; print -5"))))
print(asm.split("\n")[0])  # => LOAD R0, [k0]
print(asm.split("\n")[-2:])  # => ['k0: .word 994', 'k1: .word 65531']
```

Detalles que merece la pena mirar:

- **El analizador es la gramática.** Cada regla es un método, y cada `{ … }` es un `while`. Por eso el descenso recursivo es la técnica que usan a mano muchos compiladores de producción (Clang, Go, V8): el código se lee como la especificación.
- **Un solo nodo para tres operaciones.** `("+", a, b)` y sus hermanos se tratan igual en todas las fases; solo cambia la instrucción final. Las tablas `{"+": "ADD", …}` evitan tres ramas casi iguales.
- **La pila hace el trabajo de la asignación de registros.** El generador nunca se pregunta dónde está un valor: siempre en la cima. El precio se ve en el ejemplo: 43 palabras para dos asignaciones y dos `print`, 24 de ellas `PUSH` y `POP`. Es el mismo compromiso que el *bytecode* de CPython o de la JVM, que luego un JIT convierte en código con registros.
- **Los literales grandes viajan a memoria.** `1000 - 2 * 3` se pliega a 994, que no cabe en `LOADI`, y `-5` a la constante 65531 (−5 en complemento a dos). Las constantes repetidas comparten etiqueta gracias a `setdefault`.
- **El intérprete calcula sin límite y reduce al final**, y aun así coincide con la T16, porque `+`, `-` y `*` conservan los restos módulo 2^16. Con la división no funcionaría: si añades `/`, tendrás que truncar a 16 bits en cada paso, también en el plegado.
- **`codigo.extend` y no `codigo +=`** dentro de las funciones anidadas de `generar`: `+=` sobre un nombre lo convierte en variable local de la función interna y Python lanza `UnboundLocalError` (si has leído *Python por dentro*, capítulo 10, sabes por qué).

</details>
