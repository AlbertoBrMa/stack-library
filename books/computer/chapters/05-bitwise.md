# Operaciones con bits

Hasta ahora has visto los bits agrupados en números: enteros, reales, caracteres. Pero a veces lo que interesa es cada bit por separado. Los permisos `0o755` de un fichero son nueve interruptores de sí/no; `re.IGNORECASE | re.MULTILINE` combina dos opciones en un solo entero; una dirección IPv4 son cuatro números metidos en 32 bits; una instrucción de la CPU de juguete del capítulo 10 son cuatro campos dentro de una palabra de 16 bits. Para trabajar con eso existen las **operaciones con bits**, que la CPU hace en un ciclo y que Python, C y JavaScript exponen con los mismos operadores.

Vas a ver las operaciones, las **máscaras**, los *flags*, unos trucos clásicos con su porqué, XOR, cómo empaquetar campos en un entero, los *bitsets* y por qué las tablas hash usan `& (n - 1)`.

## AND, OR, XOR y NOT

Las operaciones con bits trabajan **bit a bit**: el bit i del resultado depende solo del bit i de cada operando. Son las mismas operaciones lógicas de las puertas del capítulo 6, aplicadas a todos los bits a la vez:

```text
 a b | a AND b | a OR b | a XOR b        a | NOT a
 0 0 |    0    |   0    |    0           0 |   1
 0 1 |    0    |   1    |    1           1 |   0
 1 0 |    0    |   1    |    1
 1 1 |    1    |   1    |    0
```

- **AND** (`&`) da 1 solo si los dos bits son 1: sirve para **quedarse** con ciertos bits.
- **OR** (`|`) da 1 si alguno es 1: sirve para **poner** bits a 1.
- **XOR** (`^`, «o exclusivo») da 1 si son distintos: sirve para **invertir** bits y para detectar diferencias.
- **NOT** (`~`) invierte todos los bits.

```python
a, b = 0b1100_1010, 0b0000_1111
print(format(a & b, "08b"), format(a | b, "08b"), format(a ^ b, "08b"))  # => 00001010 11001111 11000101
print(~5, ~5 & 0xFF)  # => -6 250
```

El `_` solo separa cifras. El resultado de `~5` merece explicación: los enteros de Python no tienen tamaño fijo y se comportan como si tuvieran infinitos bits en complemento a dos (capítulo 2). Invertir los bits de 5 (`…000101`) da `…111010`, que es −6: en general, `~x == -x - 1`. Para ver el NOT de un byte, recorta con la máscara `& 0xFF`. En C, con un tipo sin signo de tamaño fijo, `~` hace exactamente lo esperado:

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t a = 0xCA, b = 0x0F;
    printf("%02x %02x %02x %02x\n", a & b, a | b, a ^ b, (uint8_t)~a);  // => 0a cf c5 35
    return 0;
}
```

El *cast* `(uint8_t)` hace falta porque C opera como mínimo en `int`: sin recortar saldría `ffffff35`. No los confundas con los operadores lógicos (`&&`, `||`, `!` en C; `and`, `or`, `not` en Python), que trabajan con valores de verdad y cortocircuitan.

## Desplazamientos

Desplazar a la izquierda (`<<`) mueve todos los bits k posiciones hacia los bits de más peso y rellena con ceros por la derecha: **multiplica por 2ᵏ**, igual que añadir un cero a la derecha multiplica por 10 en decimal. Desplazar a la derecha (`>>`) los mueve hacia abajo y tira los que salen: **divide por 2ᵏ** redondeando hacia abajo.

```python
print(5 << 3, 1 << 10, 200 >> 3, 0b1011 >> 1)  # => 40 1024 25 5
print(-8 >> 1, -7 >> 1)  # => -4 -4
```

¿Con qué se rellena por la izquierda al desplazar a la derecha? Hay dos opciones:

- **Desplazamiento lógico**: con ceros. Es lo correcto para números sin signo.
- **Desplazamiento aritmético**: con copias del bit de signo. Así un negativo sigue siendo negativo, y el resultado es la división entre 2ᵏ redondeada hacia −∞ (−7 >> 1 = −4, no −3).

Las CPU tienen las dos (en x86-64, `shr` y `sar`). Python usa siempre el aritmético; JavaScript tiene `>>` (aritmético) y `>>>` (lógico). En C, para tipos sin signo es lógico; para negativos con signo es **definido por la implementación**, y GCC y Clang usan el aritmético:

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint8_t x = 0xF0;
    int8_t y = -16;
    printf("%d %d\n", x >> 2, y >> 2);  // => 60 -4
    return 0;
}
```

C tiene dos trampas más, y estas son **comportamiento indefinido**: desplazar a la izquierda un número negativo, y desplazar una cantidad mayor o igual que el ancho del tipo. `1u << 32` sobre un `unsigned` de 32 bits no da 0, como podrías esperar:

```c
// solo-compilar
#include <stdio.h>

int main(void) {
    volatile unsigned int d = 32;
    printf("%u\n", 1u << d);
    return 0;
}
```

`volatile` obliga a leer `d` en tiempo de ejecución, para que el compilador no calcule el resultado. En mi máquina, con GCC y Clang, imprime `1`: el desplazamiento de x86-64 solo mira los 5 bits bajos de la cantidad, así que desplazar 32 es desplazar 0. Otras CPU dan 0. Guardado como `w.c`, `-fsanitize=undefined` lo detecta:

```text
w.c:5:23: runtime error: shift exponent 32 is too large for 32-bit type 'unsigned int'
1
```

En C, desplaza solo tipos sin signo y menos que su ancho.

## Máscaras: poner, quitar, alternar y comprobar bits

Una **máscara** es un número cuyos bits a 1 marcan las posiciones que te interesan. `1 << n` es la máscara del bit n. Con ella y las operaciones anteriores tienes las cuatro operaciones básicas sobre un bit:

| Operación | Expresión | Por qué funciona |
|---|---|---|
| Poner el bit n a 1 | `x \| (1 << n)` | OR con 1 da 1; con 0 deja el bit igual |
| Ponerlo a 0 | `x & ~(1 << n)` | la máscara invertida tiene un 0 solo en n; AND con 0 da 0 |
| Alternarlo | `x ^ (1 << n)` | XOR con 1 invierte; con 0 deja igual |
| Comprobarlo | `x & (1 << n) != 0`, o `(x >> n) & 1` | AND aísla ese bit |

```python
x = 0b1010
print(format(x | 1 << 0, "04b"), format(x & ~(1 << 3), "04b"), format(x ^ 1 << 1, "04b"))  # => 1011 0010 1000
print((x >> 3) & 1, (x >> 2) & 1)  # => 1 0
```

En Python, `<<` tiene más prioridad que `|`, `&` y `^`, así que `x | 1 << 0` es `x | (1 << 0)`. Pero `&` tiene **menos** prioridad que `==` y `!=` en C (no en Python): en C, `x & 1 == 0` significa `x & (1 == 0)`. Pon siempre paréntesis.

Las máscaras de varios bits extraen **campos**: `(x >> 8) & 0xFF` es el segundo byte. Así sacaste el exponente de un `double` (capítulo 3) y reconociste los bytes de continuación de UTF-8 (capítulo 4). Y como mayúscula y minúscula ASCII difieren en el bit 5, `ord(c) ^ 0x20` cambia de una a otra.

## *Flags* combinables

Muchas API representan un conjunto de opciones de sí/no como un entero en el que cada opción es un bit. Combinarlas es un OR; comprobar una, un AND. Ocupa poco, se pasa como un solo argumento y cabe en un registro.

El ejemplo más conocido son los **permisos de Unix**: nueve bits, tres para el propietario, tres para el grupo y tres para el resto, cada trío con lectura (4), escritura (2) y ejecución (1). Por eso se escriben en **octal**, donde cada cifra son exactamente 3 bits: `0o755` es `111 101 101`, `rwxr-xr-x`. El módulo `stat` tiene las máscaras con nombre:

```python
import stat

modo = 0o755
print(stat.filemode(stat.S_IFREG | modo))  # => -rwxr-xr-x
print(bool(modo & stat.S_IWGRP), bool(modo & stat.S_IXOTH))  # => False True
print(oct(modo & ~stat.S_IWUSR))  # => 0o555
```

`S_IFREG` marca «fichero normal» en otros bits del mismo entero. `re.IGNORECASE | re.MULTILINE` es otro OR de dos *flags*. Para los tuyos, `enum.IntFlag` les da nombre sin perder la aritmética de bits:

```python
import enum

class Permiso(enum.IntFlag):
    LEER = 4
    ESCRIBIR = 2
    EJECUTAR = 1

p = Permiso.LEER | Permiso.ESCRIBIR
print(repr(p), int(p))  # => <Permiso.LEER|ESCRIBIR: 6> 6
print(Permiso.ESCRIBIR in p, Permiso.EJECUTAR in p)  # => True False
```

La misma idea aparece en `os.open(ruta, os.O_WRONLY | os.O_CREAT)`, en los *flags* de la CPU (capítulo 8) y en las cabeceras de TCP.

## Trucos útiles y su porqué

**¿Es potencia de dos?** Una potencia de dos tiene un solo bit a 1: `01000`. Al restarle 1, ese bit pasa a 0 y todos los de debajo a 1: `00111`. No comparten ningún bit, así que `x & (x - 1) == 0`. Para cualquier otro número, el bit más alto sobrevive. En general, `x & (x - 1)` **borra el bit a 1 más bajo**.

**Módulo por potencia de dos**: si n es potencia de dos, `x % n == x & (n - 1)` para x no negativo. `n - 1` es la máscara de los bits bajos, y quedarse con ellos es justo el resto de dividir entre n. Una AND es mucho más barata que una división; por eso búferes y tablas suelen tener tamaños potencia de dos (y los compiladores hacen el cambio solos si n es constante).

**Contar bits a 1** (*popcount*): `int.bit_count()` (Python 3.10+). La CPU tiene una instrucción para ello (`popcnt` en x86-64); en C, GCC y Clang la exponen como `__builtin_popcount` (una extensión de los compiladores; C23 añade `stdc_count_ones` en `<stdbit.h>`).

```python
def es_potencia_de_dos(x):
    return x > 0 and x & (x - 1) == 0

print([n for n in range(1, 70) if es_potencia_de_dos(n)])  # => [1, 2, 4, 8, 16, 32, 64]
print(format(0b101100 & 0b101011, "06b"))  # => 101000
print(1234 % 64 == 1234 & 63, (0b1011_0110).bit_count())  # => True 5
```

```c
#include <stdio.h>

int main(void) {
    unsigned int x = 0xF0F0;
    printf("%d %u\n", __builtin_popcount(x), x & (x - 1));  // => 8 61664
    return 0;
}
```

0xF0F0 (61.680) tiene ocho bits a 1; `x & (x - 1)` borra el más bajo, el bit 4, que vale 16: queda 61.664.

## XOR: la operación reversible

XOR tiene propiedades algebraicas que lo hacen especial: `a ^ 0 == a`, `a ^ a == 0`, y es conmutativo y asociativo. De ahí sale que **aplicar dos veces el mismo XOR deshace la operación**: `(a ^ k) ^ k == a`. De ahí salen sus usos.

El intercambio sin variable auxiliar (`a ^= b; b ^= a; a ^= b`) es una curiosidad clásica que no conviene usar: se lee peor y los compiladores ya intercambian sin coste.

**Paridad**: el XOR de todos los bits es 1 si hay un número impar de unos; un **bit de paridad** detecta cualquier error de un solo bit. Los CRC generalizan la idea: son divisiones de polinomios en las que restar es hacer XOR.

**Reconstruir datos perdidos**: si guardas `p = a ^ b ^ c` y pierdes `b`, la recuperas con `a ^ c ^ p`. Así funciona RAID 5: un disco de paridad permite reconstruir cualquier otro disco que falle.

```python
a, b, c = 0b1011, 0b0110, 0b1110
paridad = a ^ b ^ c
print(a ^ c ^ paridad == b)  # => True
bloques = [b"hola", b"mund", b"o!!!"]
p = bytes(x ^ y ^ z for x, y, z in zip(*bloques))
print(bytes(x ^ z ^ q for x, z, q in zip(bloques[0], bloques[2], p)))  # => b'mund'
```

**Cifrado**: un cifrado de flujo hace XOR del mensaje con una secuencia pseudoaleatoria (la clave de flujo), y descifrar es repetir el XOR. ChaCha20 y AES en modo CTR (dentro de GCM, en HTTPS) acaban así. Por eso reutilizar la clave de flujo es grave: `(m1 ^ k) ^ (m2 ^ k) == m1 ^ m2`, y la clave desaparece.

## Empaquetar campos en un entero

Con desplazamientos y máscaras puedes meter varios valores pequeños en un solo entero y sacarlos después. Para empaquetar, desplaza cada campo a su posición y combínalos con OR; para desempaquetar, desplaza hacia abajo y aplica la máscara del ancho del campo.

Una **dirección IPv4** son cuatro bytes: `192.168.1.10` es el entero de 32 bits `0xC0A8010A`. Así la guardan los sistemas operativos, y por eso una **máscara de red** es literalmente una máscara de bits: `/24` son 24 unos seguidos de 8 ceros, y `ip & mascara` da la dirección de la red.

```python
import ipaddress

def ip_a_entero(texto):
    a, b, c, d = (int(x) for x in texto.split("."))
    return a << 24 | b << 16 | c << 8 | d

ip = ip_a_entero("192.168.1.10")
print(hex(ip), ip == int(ipaddress.IPv4Address("192.168.1.10")))  # => 0xc0a8010a True
mascara = (0xFFFFFFFF << (32 - 24)) & 0xFFFFFFFF
print(ipaddress.IPv4Address(ip & mascara))  # => 192.168.1.0
```

Un **color RGB** (`#FF8800`) son tres bytes: `(color >> 16) & 0xFF` es el rojo. Y una **instrucción de la T16**, la CPU de juguete de los capítulos 8 y 10, es una palabra de 16 bits con cuatro campos:

![Formato de una instrucción de 16 bits de la T16, del bit 15 (izquierda) al 0 (derecha): opcode en los bits 15 a 12 (4 bits), ra en los bits 11 y 10 (2 bits), rb en los bits 9 y 8 (2 bits) e inm (o dir) en los bits 7 a 0 (8 bits).](figures/08-t16-format.svg "Los cuatro campos de una instrucción de la T16")

```python
def codifica(opcode, ra=0, rb=0, inm=0):
    return opcode << 12 | ra << 10 | rb << 8 | inm

def decodifica(palabra):
    return palabra >> 12, (palabra >> 10) & 0b11, (palabra >> 8) & 0b11, palabra & 0xFF

loadi = codifica(0x1, ra=1, inm=42)        # LOADI R1, 42
add = codifica(0x4, ra=2, rb=3)            # ADD R2, R3
print(hex(loadi), hex(add))  # => 0x142a 0x4b00
print(decodifica(0x4B00))  # => (4, 2, 3, 0)
```

Es, en miniatura, la tarea de la unidad de decodificación de una CPU (capítulo 8).

## *Bitmaps* y *bitsets*

Un **bitset** representa un conjunto de enteros pequeños con un bit por elemento posible: el bit i a 1 significa «i está en el conjunto». La unión es un OR, la intersección un AND, la diferencia simétrica un XOR y el tamaño, un *popcount*. Para un universo de un millón de elementos, el bitset ocupa 125.000 bytes, y unir dos conjuntos procesa 64 elementos por instrucción. En Python, un `int` sirve como bitset de tamaño arbitrario:

```python
pares = sum(1 << i for i in range(0, 20, 2))
multiplos_3 = sum(1 << i for i in range(0, 20, 3))
ambos = pares & multiplos_3
print([i for i in range(20) if ambos >> i & 1], ambos.bit_count())  # => [0, 6, 12, 18] 4
```

Las bases de datos lo usan a lo grande: un **índice de mapa de bits** guarda un bitmap con un bit por fila para cada valor de una columna con pocos valores (estado, país), y `WHERE estado = 'enviado' AND pais = 'ES'` es un AND de dos bitmaps. PostgreSQL construye bitmaps al vuelo para combinar varios índices (el *Bitmap Heap Scan*).

Un **filtro de Bloom** responde «¿he visto este elemento?» con poca memoria, admitiendo falsos positivos pero nunca falsos negativos: un bitset de m bits y k funciones hash. Al añadir, pones a 1 los k bits de sus hashes; al consultar, si alguno es 0, seguro que no está. Así evitan muchas bases de datos buscar en disco claves que no existen:

```python
import hashlib

def posiciones(elemento, m=1024, k=3):
    h = hashlib.sha256(elemento.encode()).digest()
    return [int.from_bytes(h[4 * i:4 * i + 4], "little") % m for i in range(k)]

filtro = 0
for palabra in ("python", "cpu", "cache"):
    for pos in posiciones(palabra):
        filtro |= 1 << pos

def quizas_esta(palabra):
    return all(filtro >> pos & 1 for pos in posiciones(palabra))

print(quizas_esta("cpu"), quizas_esta("java"))  # => True False
```

Se usa `hashlib` porque `hash()` de una cadena cambia entre ejecuciones de Python (por seguridad).

## `hash` y mezcla de bits: por qué `& (n - 1)`

Una tabla hash (el `dict` de Python, un `Map` de JavaScript) guarda cada clave en la casilla «hash módulo n». Si n es potencia de dos, el módulo es `hash & (n - 1)`: una AND en lugar de una división. Por eso los diccionarios de CPython crecen en potencias de dos.

El precio: `& (n - 1)` solo mira los **bits bajos** del hash. Si las claves difieren solo en los bits altos, colisionan. Y en CPython el hash de un entero pequeño es el propio entero, así que mil múltiplos de 8 en una tabla de 1024 casillas ocupan solo 128 (los tres bits bajos son siempre 0):

```python
claves = range(0, 8000, 8)
print([hash(i) & 7 for i in range(0, 64, 8)])  # => [0, 0, 0, 0, 0, 0, 0, 0]
print(len({hash(k) & 1023 for k in claves}))  # => 128

def mezcla(z):                       # finalizador de SplitMix64
    m = 0xFFFFFFFFFFFFFFFF
    z = ((z ^ z >> 30) * 0xBF58476D1CE4E5B9) & m
    z = ((z ^ z >> 27) * 0x94D049BB133111EB) & m
    return z ^ z >> 31

print(len({mezcla(k) & 1023 for k in claves}))  # => 613
```

El remedio es **mezclar** los bits: combinar desplazamientos, XOR y multiplicaciones por constantes impares para que cada bit de la entrada afecte a muchos de la salida. Tras mezclar, las mil claves ocupan 613 casillas, lo esperable si estuvieran repartidas al azar. CPython elige otro camino: al colisionar, la secuencia de casillas que prueba va incorporando los bits altos del hash (la «perturbación»; *Python por dentro*, capítulos 8 y 9). Por lo mismo, si defines `__hash__` en una clase, devuelve `hash((self.a, self.b))`: el hash de una tupla ya mezcla bien sus componentes.

## Resumen

- AND (`&`) se queda con bits, OR (`|`) los pone, XOR (`^`) los invierte o detecta diferencias, NOT (`~`) los invierte todos. En Python, `~x == -x - 1`.
- `<<` multiplica por 2ᵏ; `>>` divide. El desplazamiento lógico rellena con ceros y el aritmético con el signo. En C, desplazar a la derecha un negativo es definido por la implementación; a la izquierda un negativo, o una cantidad ≥ el ancho, es UB.
- Máscaras: `x | m` pone, `x & ~m` quita, `x ^ m` alterna, `x & m` comprueba. Pon paréntesis.
- Los *flags* son bits de un entero: permisos `0o755`, `re.I | re.M`, `enum.IntFlag`.
- Trucos: `x & (x - 1)` borra el bit más bajo (potencia de dos si da 0); `x & (n - 1)` es `x % n` si n es potencia de dos; `bit_count()` cuenta unos.
- XOR es reversible: paridad, RAID 5, CRC, cifrado de flujo (no reutilices la clave).
- Desplazamientos y máscaras empaquetan campos: IPv4, colores, instrucciones de la T16.
- Bitsets y mapas de bits representan conjuntos; un filtro de Bloom responde «quizá sí» o «seguro que no».
- Las tablas hash usan `& (n - 1)` y necesitan hashes bien mezclados.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Qué hacen <code>x & 1</code>, <code>x | 0xFF</code> y <code>x ^ x</code>? ¿Por qué <code>(x + 7) & ~7</code> redondea x hacia arriba al múltiplo de 8?</summary>

`x & 1` es 1 si x es impar. `x | 0xFF` pone a 1 los 8 bits bajos. `x ^ x` es siempre 0 (en x86, `xor eax, eax` es la forma habitual de poner un registro a cero: ocupa menos que `mov eax, 0`).

`~7` es la máscara con todos los bits a 1 salvo los 3 bajos: AND con ella redondea **hacia abajo** al múltiplo de 8. Sumar 7 antes hace que cualquier número que no sea ya múltiplo pase al siguiente múltiplo, y el que lo es se queda igual. Es la fórmula que usan los asignadores de memoria para **alinear** tamaños y direcciones (capítulo 13):

```python
print([(x + 7) & ~7 for x in (0, 1, 8, 9, 15, 16)])  # => [0, 8, 8, 16, 16, 16]
```
</details>

<details class="ej" markdown="1">
<summary>2. Escribe <code>es_subred(ip, red, prefijo)</code>, que diga si una IPv4 pertenece a una red como 10.0.0.0/8, usando <code>ip_a_entero</code> y máscaras.</summary>

La máscara de un prefijo p son p unos seguidos de 32 − p ceros. Una IP pertenece a la red si, al aplicar la máscara a la IP y a la red, sale lo mismo:

```python
def es_subred(ip, red, prefijo):
    mascara = (0xFFFFFFFF << (32 - prefijo)) & 0xFFFFFFFF
    return ip_a_entero(ip) & mascara == ip_a_entero(red) & mascara

print(es_subred("10.20.30.40", "10.0.0.0", 8), es_subred("192.168.2.1", "192.168.1.0", 24))  # => True False
print(es_subred("1.2.3.4", "0.0.0.0", 0))  # => True
```

El `& 0xFFFFFFFF` recorta a 32 bits, porque en Python `<<` nunca pierde bits. Con prefijo 0 la máscara es 0 y todo pertenece a la red, que es justo lo que significa 0.0.0.0/0. En código real, usa `ipaddress.ip_address(ip) in ipaddress.ip_network(red)`, que hace esto mismo y valida la entrada.
</details>

<details class="ej" markdown="1">
<summary>3. Tu API guarda en una columna <code>INTEGER</code> las preferencias de notificación de cada usuario como <i>flags</i> (1 = email, 2 = SMS, 4 = push). ¿Cómo buscas con SQL los usuarios con SMS activado y cómo activas push a todos sin tocar lo demás? ¿Qué inconvenientes tiene este diseño?</summary>

Con los mismos operadores, que PostgreSQL también tiene: `SELECT … WHERE preferencias & 2 <> 0` para el SMS, y `UPDATE usuarios SET preferencias = preferencias | 4` para activar push conservando lo demás (quitarlo sería `preferencias & ~4`). En Python, un `enum.IntFlag` le da nombre a cada bit al leer y escribir.

Inconvenientes: ese `WHERE` no puede usar un índice normal, la columna no se explica sola (`6` no dice nada sin el código) y cambiar opciones exige coordinar los valores entre todos los programas. Ahorra unos bytes por fila, lo que rara vez importa: si las opciones van a crecer o consultarse mucho, columnas `BOOLEAN` separadas suelen ser mejor diseño.
</details>
