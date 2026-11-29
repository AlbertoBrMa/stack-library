# Las estructuras de datos por dentro

Usas listas y diccionarios cientos de veces al día. Saber cómo están hechas por dentro te permite predecir qué operaciones son baratas y cuáles caras, que es justo lo que necesitas para revisar código (tuyo o generado) y detectar un problema de rendimiento antes de que llegue a producción.

## Notación O en dos minutos

La notación O describe **cómo crece el coste de una operación cuando crecen los datos**:

- **O(1)**, constante: tarda lo mismo con 10 elementos que con 10 millones. Ejemplo: acceder a `lista[5]`.
- **O(n)**, lineal: si duplicas los datos, duplicas el tiempo. Ejemplo: buscar con `x in lista`.
- **O(n log n)**: ordenar con `sorted()`.
- **O(n²)**, cuadrática: un bucle dentro de otro sobre los mismos datos. Con 1 000 elementos va bien; con 100 000 tu API se cae.

No mide segundos, sino tendencias. Un O(1) puede ser más lento que un O(n) con tres elementos. Pero con datos reales, la diferencia entre O(n) y O(1) dentro de un bucle es la diferencia entre 2 segundos y 2 horas.

## Listas: un array de punteros que crece

Una lista de CPython es un **array dinámico**: un bloque contiguo de memoria con punteros a los objetos, más dos números: cuántos elementos tiene (`len`) y cuántos caben (capacidad).

- `lista[i]` es O(1): la posición `i` está en `inicio + i × 8 bytes`, una simple suma.
- `lista.append(x)`: si queda hueco, O(1). Si no, hay que reservar un bloque más grande y copiar todos los punteros: O(n).

Para que `append` no sea O(n) a menudo, la lista **reserva de más**: cuando se llena, no crece en uno, sino en proporción a su tamaño. En CPython, la capacidad nueva es aproximadamente el tamaño necesario más un 12,5 % (un octavo) y unos pocos huecos extra, redondeado a múltiplo de 4. Parece poco, pero basta con que el crecimiento sea **proporcional** para que el coste se reparta. Lo puedes ver:

```python
import sys

lista = []
tamaños = []
anterior = sys.getsizeof(lista)
for i in range(20):
    lista.append(i)
    actual = sys.getsizeof(lista)
    if actual != anterior:
        tamaños.append(len(lista))
        anterior = actual

print(tamaños)  # => [1, 5, 9, 17]
```

La lista solo cambió de tamaño al meter los elementos 1, 5, 9 y 17. Entre medias, los `append` usan hueco ya reservado. Gracias a esto, el coste **amortizado** de `append` es O(1): aunque alguno sea caro, la media es constante. (Con listas más grandes, los saltos se notan más: en mis pruebas, al pasar de 1789 elementos la capacidad sube a 2016.)

Lo que sí es caro en una lista:

- `lista.insert(0, x)` y `lista.pop(0)`: O(n), porque hay que desplazar todos los punteros una posición.
- `x in lista`, `lista.index(x)`, `lista.remove(x)`: O(n), porque recorre la lista comparando.

Si necesitas meter y sacar por los dos extremos (una cola), usa `collections.deque`, que es O(1) por ambos lados:

```python
from collections import deque

cola = deque(["tarea1", "tarea2"])
cola.append("tarea3")  # por la derecha
siguiente = cola.popleft()  # por la izquierda, O(1)
print(siguiente, list(cola))  # => tarea1 ['tarea2', 'tarea3']
```

## Tablas hash: la idea

Diccionarios y conjuntos son **tablas hash**. La idea es brillante:

1. Calcula un número a partir de la clave: su **hash**. `hash("ana")` da un entero grande.
2. Usa ese número para decidir en qué posición de un array va la clave (por ejemplo, `hash % tamaño_del_array`).
3. Para buscar, calcula el hash otra vez y ve directamente a esa posición. Sin recorrer nada: **O(1) de media**.

¿Y si dos claves caen en la misma posición? Es una **colisión**. CPython usa *direccionamiento abierto*: prueba otras posiciones siguiendo una secuencia pseudoaleatoria que depende del hash, hasta encontrar la clave o un hueco vacío. Como en cada posición comprueba si es la clave buscada con `==`, el resultado es correcto aunque haya colisiones; solo tarda algo más.

Para que haya pocas colisiones, la tabla de un diccionario **nunca se llena más de dos tercios** (la de un `set`, algo menos: en torno al 60 %, y además prueba primero unas cuantas posiciones contiguas antes de saltar). Cuando se acerca a ese límite, se crea una tabla mayor y se recolocan todas las claves. Igual que con las listas, ese coste se amortiza.

## El contrato de `__hash__` y `__eq__`

Para que todo esto funcione, las claves tienen que cumplir una regla: **si `a == b`, entonces `hash(a) == hash(b)`**. Y el hash de un objeto no puede cambiar mientras está en el diccionario (por eso las claves son inmutables).

```python
print(hash(1) == hash(1.0))  # => True
d = {1: "uno"}
print(d[1.0])  # => uno
```

Como `1 == 1.0`, tienen que tener el mismo hash, y por eso `1.0` encuentra la clave `1`.

Si defines `__eq__` en tu clase, Python pone `__hash__ = None` automáticamente, porque el hash heredado (basado en la identidad) ya no sería coherente con tu igualdad. Si quieres usar las instancias como claves, define los dos:

```python
class Coordenada:
    def __init__(self, lat, lon):
        self.lat, self.lon = lat, lon
    def __eq__(self, otra):
        return (self.lat, self.lon) == (otra.lat, otra.lon)
    def __hash__(self):
        return hash((self.lat, self.lon))

visitadas = {Coordenada(40.4, -3.7)}
print(Coordenada(40.4, -3.7) in visitadas)  # => True
```

Más fácil: `@dataclass(frozen=True)` genera los dos métodos por ti.

!!! nota "Hash aleatorio"
    El hash de las cadenas cambia cada vez que arrancas Python (se usa una semilla aleatoria). Es una medida de seguridad: sin ella, un atacante podría enviar a tu API miles de claves que colisionen a propósito y convertir cada búsqueda en O(n). Por eso nunca debes guardar en disco ni comparar entre procesos el resultado de `hash()` de una cadena.

## Diccionarios: compactos y ordenados

Desde Python 3.6, CPython guarda los diccionarios en **dos arrays**:

- Un array de **entradas**, en orden de inserción, con `(hash, clave, valor)`.
- Un array de **índices**, más pequeño, que es la tabla hash propiamente dicha: en cada posición guarda el número de entrada (o "vacío").

Este diseño ahorra mucha memoria (el array de índices usa enteros de 1, 2, 4 u 8 bytes según el tamaño) y tiene un efecto secundario: **recorrer el diccionario sigue el orden de inserción**. Desde Python 3.7 es una garantía del lenguaje, no un detalle.

```python
d = {}
d["z"] = 1
d["a"] = 2
d["m"] = 3
print(list(d))  # => ['z', 'a', 'm']
```

Dos refinamientos más de las últimas versiones:

- Si **todas** las claves son cadenas (lo más habitual: JSON, `**kwargs`, atributos), desde la 3.11 las entradas no guardan el hash, porque cada cadena ya lleva el suyo dentro (lo verás en el apartado de cadenas). Por eso `sys.getsizeof({"a": 1})` da 184 bytes y `sys.getsizeof({1: 1})`, 224, en mis pruebas con 3.14 y 3.15.
- Las instancias de una misma clase **comparten** el array de claves de sus atributos (*key-sharing dictionaries*), y desde la 3.11–3.13 guardan los valores en línea, sin crear un `__dict__` (capítulo 6). Así, mil objetos `Usuario` no guardan mil veces las cadenas `"nombre"` y `"email"`. Por eso conviene asignar todos los atributos en `__init__`, siempre en el mismo orden.

### Un diccionario no encoge al borrar

Al borrar una clave, CPython marca su hueco en el array de índices como "borrado" (la lápida que programarás en el capítulo 9) y deja la entrada vacía. La tabla **no se reduce**: solo se reorganiza cuando, al insertar, se agota el espacio, y entonces calcula el tamaño nuevo a partir de las claves vivas.

```python
import sys

d = {i: i for i in range(100_000)}
antes = sys.getsizeof(d)
for i in range(99_990):
    del d[i]
print(len(d), sys.getsizeof(d) == antes)  # => 10 True
print(sys.getsizeof(dict(d)) < 1000)  # => True
```

Diez claves ocupando más de 5 MB. En una caché de proceso que se llena en un pico de tráfico y luego se vacía borrando claves, esa memoria se queda reservada. Si te importa, reconstruye el diccionario (`d = dict(d)`, que crea uno del tamaño justo) o vacíalo con `d.clear()`, que sí libera la tabla.

## Conjuntos

Un `set` es una tabla hash solo con claves, sin valores. Lo que lo hace valioso es que `in` es O(1):

```python
import time

ids_lista = list(range(100_000))
ids_set = set(ids_lista)
buscados = range(99_000, 100_000)

t = time.perf_counter()
encontrados = sum(1 for x in buscados if x in ids_lista)
lento = time.perf_counter() - t

t = time.perf_counter()
encontrados = sum(1 for x in buscados if x in ids_set)
rapido = time.perf_counter() - t

print(lento > rapido * 50)  # => True
```

Este es probablemente el cambio de rendimiento más habitual y más fácil que encontrarás revisando código: un `if x in lista` dentro de un bucle, que se arregla convirtiendo la lista en un `set` una sola vez, antes del bucle.

## Cadenas: tres anchos de carácter

Las cadenas de Python son Unicode y son inmutables. Por dentro, desde Python 3.3 (PEP 393), CPython elige el **ancho mínimo** que necesita la cadena entera:

- 1 byte por carácter si todos están por debajo de U+0100, es decir, en Latin-1 (incluye `ñ` y `é`),
- 2 bytes si alguno pasa de U+00FF pero no de U+FFFF, el plano básico (como `€`),
- 4 bytes si hay algún carácter por encima de U+FFFF (como los emoji).

Dentro del primer grupo hay además un caso especial: las cadenas **solo ASCII** usan una cabecera más pequeña, porque su UTF-8 coincide byte a byte con su contenido y no hace falta guardarlo aparte. En mis pruebas con 3.14 y 3.15, `sys.getsizeof("a")` da 42 bytes y `sys.getsizeof("ñ")`, 61.

```python
import sys

base = sys.getsizeof("")
print(sys.getsizeof("a" * 100) - base)  # => 100
print(sys.getsizeof("€" * 100) - sys.getsizeof("€") > 190)  # => True
print(sys.getsizeof("a" * 99 + "😀") > 400)  # => True
```

Un solo emoji en un texto largo cuadruplica su memoria. Y como las cadenas son inmutables, concatenar en un bucle crea una cadena nueva cada vez:

```python
partes = [str(i) for i in range(1000)]

# Mal: puede ser O(n²) porque cada += crea una cadena nueva
texto = ""
for p in partes:
    texto += p

# Bien: join calcula el tamaño total y copia una sola vez
texto2 = "".join(partes)
print(texto == texto2)  # => True
```

(CPython tiene una optimización que a veces hace rápido el `+=`, pero no está garantizada. Usa `join`.)

## Cadenas como claves: hash cacheado e internado

Casi todas las claves de diccionario de un programa real son cadenas: nombres de atributos, campos de JSON, cabeceras HTTP. CPython tiene dos trucos para que buscarlas sea barato.

**El hash se calcula una sola vez.** Como una cadena es inmutable, su hash no puede cambiar, así que CPython lo guarda dentro del propio objeto la primera vez que lo calcula. Calcular el hash de una cadena de 10 MB cuesta milisegundos; la segunda vez, nada:

```python
import time

s = "x" * 10_000_000
t = time.perf_counter()
hash(s)
primera = time.perf_counter() - t
t = time.perf_counter()
hash(s)
segunda = time.perf_counter() - t
print(segunda < primera / 10)  # => True
```

**Algunas cadenas están internadas.** *Internar* una cadena es guardar una única copia en una tabla global y reutilizarla siempre. CPython interna automáticamente los nombres que aparecen en tu código (variables, atributos, funciones, claves literales con aspecto de identificador). Las cadenas que creas en tiempo de ejecución (leídas de un JSON, construidas con `join`) no se internan, salvo que lo pidas con `sys.intern`:

```python
import sys

a = "".join(["usu", "ario"])
b = "usuario"
print(a == b, a is b)  # => True False
print(sys.intern(a) is b)  # => True
```

¿Para qué sirve? Al buscar una clave, la tabla hash mira primero si la clave guardada es **el mismo objeto** (`is`) que la buscada; solo si no lo es compara los hashes y, si coinciden, llama a `==`. Si la clave buscada es el mismo objeto que la guardada, la comparación es inmediata, sin recorrer caracteres. Es lo que pasa en cada `obj.atributo`: el nombre del código y la clave del atributo son la misma cadena internada.

Tú casi nunca necesitarás `sys.intern`. Tiene sentido cuando cargas millones de registros con muy pocos valores distintos repetidos (códigos de país, estados, nombres de columna): internarlos ahorra memoria (una copia en lugar de millones) y acelera las comparaciones. Como siempre que hay identidad de por medio, **nunca uses `is` para comparar cadenas**: el internado es un detalle de implementación (capítulo 2).

## Ordenar: Timsort, estabilidad y `key`

`sorted()` y `list.sort()` usan **Timsort**: un algoritmo que busca tramos ya ordenados en los datos (*runs*) y los fusiona. Por eso es O(n log n) en general, pero casi O(n) con datos que ya vienen casi ordenados, algo muy habitual en la práctica (una lista ordenada a la que añades unos pocos elementos al final). Desde la 3.11, la estrategia para decidir qué tramos fusionar es *Powersort*, más eficiente en algunos casos; para ti no cambia nada.

Lo que sí es una **garantía del lenguaje** es que la ordenación es **estable**: dos elementos que comparan igual conservan su orden relativo. Eso permite ordenar por varios criterios en pasadas sucesivas, o confiar en que el orden previo se respeta:

```python
pedidos = [("ana", 3), ("luis", 1), ("eva", 3), ("bea", 1)]
por_prioridad = sorted(pedidos, key=lambda p: p[1])
print(por_prioridad)  # => [('luis', 1), ('bea', 1), ('ana', 3), ('eva', 3)]
```

`luis` sigue antes que `bea`, y `ana` antes que `eva`, como estaban. Y `key=` se calcula **una vez por elemento** (no una vez por comparación), así que una clave cara solo se paga n veces.

## `bisect`, `heapq` y `deque`: cuándo una lista no basta

Tres módulos de la biblioteca estándar cubren los casos en los que una lista o un diccionario hacen el trabajo mal.

**`bisect`: buscar en una lista ordenada.** Búsqueda binaria, O(log n). Sirve para mantener una lista ordenada al insertar (`bisect.insort`) o para clasificar un valor en tramos:

```python
import bisect

umbrales = [0, 18, 65]
categorias = ["menor", "adulto", "senior"]
print(categorias[bisect.bisect_right(umbrales, 30) - 1])  # => adulto
```

Ojo: `insort` encuentra la posición en O(log n), pero insertar en una lista sigue siendo O(n) por el desplazamiento. Para muchísimas inserciones, otra estructura es mejor.

**`heapq`: sacar siempre el menor.** Mantiene una lista como un **montículo binario**: un árbol guardado en el array donde cada padre es menor que sus hijos (el hijo de la posición `i` está en `2i + 1` y `2i + 2`). Meter y sacar el mínimo es O(log n); convertir una lista entera con `heapify`, O(n). Es lo que necesitas para colas de prioridad o para quedarte con "los 10 mayores" sin ordenarlo todo:

```python
import heapq

print(heapq.nlargest(2, [5, 1, 9, 3]))  # => [9, 5]
```

Desde la 3.14, además, hay versiones para montículos de máximos (`heapq.heappush_max`, `heapq.heappop_max`…); antes había que guardar los valores con el signo cambiado.

**`deque`: una cola de verdad.** Por dentro no es un array, sino una **lista doblemente enlazada de bloques** de 64 elementos. Por eso añadir y quitar por los dos extremos es O(1), pero acceder a `cola[i]` en medio es O(n). Con `maxlen`, descarta automáticamente por el otro lado, perfecto para "los últimos N eventos":

```python
from collections import deque

ultimos = deque(maxlen=3)
for evento in range(5):
    ultimos.append(evento)
print(list(ultimos))  # => [2, 3, 4]
```

## Tabla de costes

| Operación | `list` | `dict` / `set` |
|---|---|---|
| Acceso por índice / clave | O(1) | O(1) de media |
| `x in ...` | O(n) | O(1) de media |
| Añadir al final / insertar | `append` O(1) amortizado | O(1) amortizado |
| Insertar o borrar al principio | O(n) | — |
| Borrar un elemento por valor | O(n) | O(1) de media |
| Recorrer | O(n) | O(n) |

## Resumen

- Una lista es un array de punteros que reserva de más: `append` y el acceso por índice son baratos; insertar al principio y buscar, caros.
- Diccionarios y conjuntos son tablas hash: buscar es O(1) de media.
- Las claves deben ser hashables y cumplir que objetos iguales tengan el mismo hash.
- Los diccionarios mantienen el orden de inserción (garantizado desde 3.7).
- Las cadenas usan 1, 2 o 4 bytes por carácter según su contenido; concatena con `join`.
- Un diccionario no encoge al borrar claves: reconstrúyelo con `dict(d)` si importa la memoria.
- Las cadenas guardan su hash tras calcularlo una vez, y los nombres del código están internados: buscar atributos y claves de texto es barato.
- La ordenación (Timsort) es estable y aprovecha los tramos ya ordenados. `bisect` busca en listas ordenadas, `heapq` da el mínimo en O(log n) y `deque` es O(1) por los dos extremos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Este código tarda minutos con 50 000 pedidos. ¿Por qué y cómo lo arreglas?</summary>

```py
clientes_vip = obtener_vips()  # lista de ids
for pedido in pedidos:
    if pedido.cliente_id in clientes_vip:
        aplicar_descuento(pedido)
```

`in` sobre una lista es O(n), y está dentro de un bucle sobre los pedidos: O(pedidos × vips). La solución es `clientes_vip = set(obtener_vips())` una vez antes del bucle, y cada comprobación pasa a O(1).
</details>

<details class="ej" markdown="1">
<summary>2. ¿Qué pasa si metes un objeto mutable con <code>__hash__</code> basado en sus atributos en un set y luego cambias un atributo?</summary>

El objeto se queda en la posición calculada con el hash antiguo. Al buscarlo, Python calcula el hash nuevo, mira en otra posición y no lo encuentra: `obj in conjunto` da `False` aunque esté dentro. Por eso los objetos usados como claves deben ser inmutables, al menos en los atributos que participan en el hash.
</details>

<details class="ej" markdown="1">
<summary>3. Implementa una cola de tareas con prioridad donde sacar la más urgente sea rápido.</summary>

Usa `heapq`, que mantiene una lista como un montículo binario: meter y sacar el mínimo son O(log n).

```python
import heapq

tareas = []
heapq.heappush(tareas, (2, "enviar emails"))
heapq.heappush(tareas, (1, "cobrar pedido"))
heapq.heappush(tareas, (3, "generar informe"))
print(heapq.heappop(tareas))  # => (1, 'cobrar pedido')
```

Las tuplas se comparan elemento a elemento, así que la prioridad decide. Si dos tareas empatan en prioridad, se compararía el segundo elemento; si fueran objetos sin orden definido, fallaría. El truco habitual es meter un contador creciente en medio, `(prioridad, n, tarea)`, que además hace la cola estable (a igual prioridad, sale antes la que entró antes).
</details>

<details class="ej" markdown="1">
<summary>4. Un proveedor de pagos reenvía a veces el mismo webhook. Quieres ignorar los eventos repetidos, pero el proceso vive semanas y no puedes guardar todos los ids. ¿Qué estructura usas?</summary>

Necesitas dos cosas: comprobar "¿lo he visto?" en O(1), que es un `set`, y olvidar los más antiguos, que es una cola con límite, una `deque` con `maxlen`. Juntas: el `set` para buscar y la `deque` para saber cuál sacar del `set` cuando se llena.

```python
from collections import deque

class Deduplicador:
    def __init__(self, capacidad):
        self.vistos = set()
        self.orden = deque()
        self.capacidad = capacidad

    def es_nuevo(self, evento_id):
        if evento_id in self.vistos:
            return False
        self.vistos.add(evento_id)
        self.orden.append(evento_id)
        if len(self.orden) > self.capacidad:
            self.vistos.discard(self.orden.popleft())
        return True

d = Deduplicador(capacidad=2)
print([d.es_nuevo(e) for e in ["a", "b", "a", "c", "a"]])  # => [True, True, False, True, True]
```

El último `"a"` vuelve a ser "nuevo" porque ya se olvidó: la capacidad es el compromiso entre memoria y ventana de deduplicación. En producción, con varios procesos, esta estructura vive en cada proceso por separado; para deduplicar entre todos necesitas algo compartido (una restricción única en la base de datos o Redis).
</details>
