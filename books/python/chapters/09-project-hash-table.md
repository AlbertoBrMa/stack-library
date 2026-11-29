# Proyecto: tu propia tabla hash

Leer cómo funciona un diccionario está bien; construir uno te obliga a entenderlo de verdad. En este proyecto vas a programar, paso a paso, una tabla hash con la misma idea que usa CPython: direccionamiento abierto, redimensionado al llegar a dos tercios, marcas de borrado y orden de inserción con el diseño compacto. Al terminar, la vas a comparar con `dict`.

Repasa antes el capítulo 8 (sobre todo "Tablas hash: la idea" y "Diccionarios: compactos y ordenados").

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código.

## Qué vas a construir

Una clase `TablaHash` que se use como un diccionario:

```py
t = TablaHash()
t["ana"] = 30
t["luis"] = 25
print(t["ana"])        # 30
print("luis" in t)     # True
del t["ana"]
print(len(t))          # 1
print(list(t))         # ['luis'], en orden de inserción
```

Sin usar `dict` ni `set` por dentro (sí puedes usar listas). Para el hash de cada clave, usa la función `hash()` de Python.

## Las pruebas

Este es el banco de pruebas que tu clase tiene que superar. Cópialo a tu archivo y llama a `comprobar(TablaHash)` cuando creas que tienes una etapa terminada. Al principio fallarán las pruebas de las etapas que aún no has hecho; es lo normal.

```python
def comprobar(Clase):
    # Etapa 1: guardar y leer
    t = Clase()
    t["a"] = 1
    t["b"] = 2
    t["a"] = 10  # sobrescribir
    assert t["a"] == 10 and t["b"] == 2
    try:
        t["z"]
        raise AssertionError("debería lanzar KeyError")
    except KeyError:
        pass

    # Etapa 2: len, in y crecimiento
    t = Clase()
    for i in range(1000):
        t[f"clave{i}"] = i
    assert len(t) == 1000
    assert "clave500" in t and "nada" not in t
    assert all(t[f"clave{i}"] == i for i in range(1000))

    # Etapa 3: borrar
    for i in range(0, 1000, 2):
        del t[f"clave{i}"]
    assert len(t) == 500
    assert "clave2" not in t and t["clave3"] == 3
    t["clave2"] = "de nuevo"
    assert t["clave2"] == "de nuevo"

    # Etapa 4: orden de inserción
    t = Clase()
    for k in ["z", "a", "m", "b"]:
        t[k] = 0
    del t["a"]
    t["a"] = 1
    assert list(t) == ["z", "m", "b", "a"]

    # Colisiones: claves distintas con el mismo hash
    class Choca:
        def __init__(self, n):
            self.n = n
        def __hash__(self):
            return 42
        def __eq__(self, otro):
            return isinstance(otro, Choca) and self.n == otro.n
    t = Clase()
    for i in range(50):
        t[Choca(i)] = i
    assert all(t[Choca(i)] == i for i in range(50))
    return "todas las pruebas superadas"
```

## Etapa 1: guardar y leer

Empieza con lo mínimo:

- Un array (una lista de Python) de **8 huecos**, todos a `None`.
- `__setitem__(clave, valor)`: calcula `hash(clave)`, obtén una posición con `h % tamaño` y, si el hueco está libre o contiene la misma clave, guarda ahí `(h, clave, valor)`. Si está ocupado por otra clave, prueba la **siguiente posición** (`+1`, dando la vuelta al final). Esto es *sondeo lineal* (*linear probing*): CPython usa una secuencia más elaborada, pero la idea es la misma.
- `__getitem__(clave)`: recorre la misma secuencia de posiciones hasta encontrar la clave (devuelve el valor) o un hueco vacío (lanza `KeyError`).

De momento, no te preocupes de que la tabla se llene.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo comparo si un hueco tiene "la misma clave"?</summary>

Compara primero el hash guardado y, solo si coincide, la clave con `==`: `h_guardado == h and k_guardada == clave`. Comparar enteros es rapidísimo; `==` puede ser caro (piensa en cadenas largas). CPython hace lo mismo, con un paso previo todavía más barato: antes de nada, mira si la clave guardada es el mismo objeto (`is`) que la buscada (capítulo 8). Y fíjate en que necesitas los dos: dos claves distintas pueden tener el mismo hash (colisión).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué paro al encontrar un hueco vacío al buscar?</summary>

Porque si la clave estuviera en la tabla, al insertarla se habría colocado en ese hueco vacío o antes. Cuando insertaste, recorriste la misma secuencia y te paraste en el primer hueco libre. Si al buscar llegas a un hueco libre sin haberla encontrado, es que no está.
</details>

## Etapa 2: `len`, `in` y crecer

- Lleva la cuenta de cuántos elementos hay y devuélvela en `__len__`.
- Implementa `__contains__` (lo usa el operador `in`).
- Antes de insertar una clave **nueva**, si la tabla ya está llena a dos tercios, **redimensiona**: crea un array el doble de grande y vuelve a insertar todos los elementos.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no puedo copiar cada elemento a la misma posición en el array nuevo?</summary>

Porque la posición depende del tamaño: `h % 8` y `h % 16` dan resultados distintos. Hay que volver a calcular la posición de cada elemento en la tabla nueva. Por eso guardamos el hash junto a la clave: al redimensionar no hace falta volver a llamar a `hash()`, que puede ser caro.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué dos tercios y no llenarla del todo?</summary>

Con sondeo, cuanto más llena está la tabla, más largas son las secuencias de huecos ocupados y más posiciones hay que probar en cada búsqueda. Con la tabla casi llena, la búsqueda tiende a O(n). Mantenerla por debajo de 2/3 garantiza que, de media, se encuentra todo en muy pocos intentos. Y si la tabla estuviera llena del todo, buscar una clave que no existe no terminaría nunca: no habría ningún hueco vacío donde parar.
</details>

## Etapa 3: borrar

Implementa `__delitem__`. Aquí hay una trampa: **no puedes simplemente vaciar el hueco**.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no puedo poner el hueco a None?</summary>

Imagina que `a` y `b` colisionan: `a` está en la posición 3 y `b`, que también quería la 3, acabó en la 4. Si borras `a` poniendo `None` en la 3, al buscar `b` empiezas en la 3, encuentras un hueco vacío y concluyes que `b` no existe. Has roto la cadena.

La solución es una **lápida** (*tombstone*): un valor especial (por ejemplo, `_BORRADO = object()`) que significa "aquí hubo algo". Al **buscar**, una lápida se salta (no se para). Al **insertar**, se puede reutilizar. Y al redimensionar, las lápidas desaparecen porque solo se reinsertan los elementos vivos.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿las lápidas cuentan para el límite de dos tercios?</summary>

Deberían. Si no cuentan, una tabla en la que insertas y borras mucho se va llenando de lápidas, y las búsquedas de claves inexistentes se alargan sin fin. Lleva un contador de huecos usados (vivos + lápidas) y úsalo para decidir cuándo redimensionar.
</details>

## Etapa 4: orden de inserción con el diseño compacto

Ahora mismo, `list(t)` (cuando implementes `__iter__`) recorrería las claves en el orden del array, que depende de los hashes. `dict` las devuelve en orden de inserción. Para conseguirlo, cambia el diseño al de CPython (capítulo 8):

- Una lista `entradas` con `(hash, clave, valor)` **en orden de inserción**, que solo crece por el final.
- Un array `indices` (la tabla hash de verdad) que en cada hueco guarda `None` (vacío), la lápida, o **el número de la entrada** en `entradas`.

Buscar es: sondear `indices`; en cada hueco con un número `i`, mirar `entradas[i]`. Insertar una clave nueva es: añadirla al final de `entradas` y guardar su número en el hueco libre de `indices`. Y `__iter__` solo tiene que recorrer `entradas`.

<details class="ej" markdown="1">
<summary>Pista: ¿qué hago con la entrada al borrar?</summary>

Pon una lápida en `indices` y marca la entrada como borrada (por ejemplo, sustitúyela por `None` en `entradas`). `__iter__` se salta las entradas borradas. Al redimensionar, reconstruye `entradas` sin los huecos y recalcula `indices` desde cero. Así se "compacta" la lista.
</details>

## Etapa 5: medir

Cuando pasen todas las pruebas, compara tu tabla con `dict` y con una lista de pares `(clave, valor)` en la que buscas recorriéndola:

```py
import timeit

claves = [f"usuario{i}" for i in range(10_000)]
t = TablaHash()
d = {}
pares = []
for i, k in enumerate(claves):
    t[k] = i
    d[k] = i
    pares.append((k, i))

def busca_en_pares(clave):
    for k, v in pares:
        if k == clave:
            return v

print(timeit.timeit(lambda: t["usuario9999"], number=10_000))
print(timeit.timeit(lambda: d["usuario9999"], number=10_000))
print(timeit.timeit(lambda: busca_en_pares("usuario9999"), number=100) * 100)
```

Lo que deberías ver: tu tabla es **mucho** más rápida que la lista de pares (O(1) frente a O(n)), pero bastante más lenta que `dict` (en mis pruebas con 3.14 y 3.15, unas 10–15 veces), porque la tuya ejecuta bytecode de Python en cada paso y la de CPython está escrita en C. La complejidad es la misma; la constante, no. Es una buena lección sobre qué significa la notación O.

Y prueba una cosa más: inserta 1 000 objetos de la clase `Choca` de las pruebas (todos con el mismo hash) y mide cuánto tarda. Acabas de reproducir, a pequeña escala, el efecto de un ataque de colisiones: cada inserción recorre todas las anteriores y el total se vuelve O(n²). `Choca` lo consigue con un `__hash__` constante; un atacante no puede cambiar el `__hash__` de tus cadenas, pero sí podría **precalcular** miles de cadenas distintas que caigan en las mismas posiciones si supiera de antemano cómo se calcula su hash. Eso es justo lo que impide la semilla aleatoria del hash de las cadenas (capítulo 8): sin conocerla, no puede preparar las colisiones.

## Para ir más allá

- Cambia el sondeo lineal por la secuencia de CPython: `i = (5 * i + 1 + perturbacion) % tamaño`, desplazando `perturbacion` 5 bits a la derecha en cada paso. Mide si hay menos colisiones con claves enteras consecutivas.
- Añade `get`, `items`, `keys`, `values` y `__repr__`.
- Haz que `indices` use un `array.array` con el tipo de entero más pequeño posible según el tamaño (`'b'`, `'h'`, `'i'`, `'q'`), como CPython, y mide el ahorro de memoria con `sys.getsizeof`.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
_BORRADO = object()  # lápida


class TablaHash:
    def __init__(self):
        self._crear(8)

    def _crear(self, tamaño):
        self._indices = [None] * tamaño  # None, _BORRADO o nº de entrada
        self._entradas = []              # (hash, clave, valor) o None si se borró
        self._vivos = 0
        self._usados = 0                 # vivos + lápidas en _indices

    def _sondear(self, h):
        """Genera las posiciones a probar para un hash."""
        tamaño = len(self._indices)
        pos = h % tamaño
        while True:
            yield pos
            pos = (pos + 1) % tamaño

    def _buscar(self, clave, h):
        """Devuelve (posición en _indices, nº de entrada o None, primer hueco reutilizable)."""
        reutilizable = None
        for pos in self._sondear(h):
            idx = self._indices[pos]
            if idx is None:
                return pos, None, reutilizable if reutilizable is not None else pos
            if idx is _BORRADO:
                if reutilizable is None:
                    reutilizable = pos
                continue
            h2, k2, _ = self._entradas[idx]
            if h2 == h and (k2 is clave or k2 == clave):
                return pos, idx, None

    def _redimensionar(self):
        vivas = [e for e in self._entradas if e is not None]
        nuevo = len(self._indices) * 2
        while len(vivas) * 3 >= nuevo * 2:
            nuevo *= 2
        self._crear(nuevo)
        for h, k, v in vivas:
            self._insertar_nueva(h, k, v)

    def _insertar_nueva(self, h, clave, valor):
        _, _, hueco = self._buscar(clave, h)
        if self._indices[hueco] is None:
            self._usados += 1
        self._indices[hueco] = len(self._entradas)
        self._entradas.append((h, clave, valor))
        self._vivos += 1

    def __setitem__(self, clave, valor):
        h = hash(clave)
        _, idx, _ = self._buscar(clave, h)
        if idx is not None:  # ya existe: sobrescribir
            self._entradas[idx] = (h, clave, valor)
            return
        if (self._usados + 1) * 3 > len(self._indices) * 2:
            self._redimensionar()
        self._insertar_nueva(h, clave, valor)

    def __getitem__(self, clave):
        _, idx, _ = self._buscar(clave, hash(clave))
        if idx is None:
            raise KeyError(clave)
        return self._entradas[idx][2]

    def __delitem__(self, clave):
        pos, idx, _ = self._buscar(clave, hash(clave))
        if idx is None:
            raise KeyError(clave)
        self._indices[pos] = _BORRADO  # sigue contando en _usados
        self._entradas[idx] = None
        self._vivos -= 1

    def __contains__(self, clave):
        return self._buscar(clave, hash(clave))[1] is not None

    def __len__(self):
        return self._vivos

    def __iter__(self):
        for e in self._entradas:
            if e is not None:
                yield e[1]

    def __repr__(self):
        pares = ", ".join(f"{k!r}: {self[k]!r}" for k in self)
        return f"TablaHash({{{pares}}})"


print(comprobar(TablaHash))  # => todas las pruebas superadas
t = TablaHash()
t["ana"] = 30
t["luis"] = 25
print(t)  # => TablaHash({'ana': 30, 'luis': 25})
```

Detalles que merece la pena mirar:

- `_buscar` devuelve el **primer hueco reutilizable** (una lápida si la hubo antes, o el hueco vacío final) para que las inserciones aprovechen las lápidas.
- La comparación `k2 is clave or k2 == clave` es la misma optimización que hace CPython: si es el mismo objeto, ni siquiera llama a `__eq__`. (CPython la hace incluso antes de comparar los hashes; con claves internadas, como los nombres de atributos, casi todas las búsquedas acaban ahí.)
- Al borrar, la tabla no encoge, igual que `dict` (capítulo 8): las entradas borradas siguen ocupando `_entradas` hasta el siguiente redimensionado.
- `_usados` cuenta también las lápidas, para que una tabla con muchos borrados acabe redimensionándose y se limpie.
- `__iter__` es un generador (capítulo 14) que recorre las entradas en orden de inserción.
- Ojo: igual que `dict`, si modificas la tabla mientras la recorres, el comportamiento no está definido. `dict` lo detecta y lanza `RuntimeError`; añadir esa comprobación (con un contador de versión) es otro buen ejercicio.
</details>
