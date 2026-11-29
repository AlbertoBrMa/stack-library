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

Para que `append` no sea O(n) a menudo, la lista **reserva de más**: cuando se llena, crece bastante más de lo que necesita en ese momento. Lo puedes ver:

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

La lista solo cambió de tamaño al meter los elementos 1, 5, 9 y 17. Entre medias, los `append` usan hueco ya reservado. Gracias a esto, el coste **amortizado** de `append` es O(1): aunque alguno sea caro, la media es constante.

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

Para que haya pocas colisiones, la tabla **nunca se llena más de dos tercios**. Cuando se acerca a ese límite, se crea una tabla mayor y se recolocan todas las claves. Igual que con las listas, ese coste se amortiza.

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

Además, las instancias de una misma clase suelen **compartir** el array de claves de su `__dict__` (*key-sharing dictionaries*), así que mil objetos `Usuario` no guardan mil veces las cadenas `"nombre"` y `"email"`. Por eso conviene asignar todos los atributos en `__init__`, siempre en el mismo orden.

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

- 1 byte por carácter si todos son Latin-1 (incluye `ñ` y `é`),
- 2 bytes si alguno está en el plano básico (como `€`),
- 4 bytes si hay algún carácter fuera de él (como los emoji).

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
</details>
