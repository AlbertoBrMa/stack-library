# Proyecto: una caché LRU

Una caché guarda resultados caros de calcular (una consulta a la base de datos, una llamada a otra API, un render) para no repetirlos. Como la memoria no es infinita, cuando se llena tiene que decidir qué olvidar, y la política más usada es **LRU** (*least recently used*): expulsar lo que lleva más tiempo sin usarse, apostando a que lo usado hace poco se volverá a usar pronto. Es la política de la caché del procesador (capítulo 12 de *Cómo funciona un ordenador*, donde la simulaste con un `OrderedDict`), de `functools.lru_cache` y de muchas cachés de aplicación.

En este proyecto la construyes sin atajos, con las dos estructuras de esta parte del libro trabajando juntas: una **tabla hash** (capítulo 7) que encuentra cada entrada en O(1) y una **lista doblemente enlazada con centinela** (capítulo 6) que mantiene el orden de uso y permite mover o quitar cualquier entrada en O(1). Al final la compararás, en comportamiento y en velocidad, con `functools.lru_cache`, y leerás cómo está hecha por dentro. Repasa antes los capítulos 6 (lista doble y centinela) y 7, y el coste amortizado del capítulo 5.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si llevas más de 15 minutos atascado. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Puedes usar `dict` como tabla hash (ya programaste una en el capítulo 9 de *Python por dentro*) y `functools.wraps`; no puedes usar `OrderedDict`, `functools.lru_cache` ni `functools.cache`.

## Qué vas a construir

Una clase y un decorador:

- `CacheLRU(capacidad, al_expulsar=None)`: una caché de como mucho `capacidad` entradas (un entero mayor o igual que 1, o `None` para no poner límite; con un entero menor que 1, `ValueError`). `al_expulsar`, si se da, es una función que se llama con `(clave, valor)` cada vez que una entrada sale por falta de sitio.
  - `get(clave, defecto=None)`: el valor guardado, que pasa a ser el **más reciente**; si no está, `defecto`.
  - `put(clave, valor)`: guarda o actualiza (actualizar también cuenta como uso). Si se pasa de la capacidad, expulsa la entrada **menos reciente**.
  - `borrar(clave)`: la quita; `KeyError` si no está.
  - `len(c)`, `clave in c` (mirar **no** cuenta como uso) e `iter(c)`, que recorre las claves de la más reciente a la menos reciente.
  - `estadisticas()`: la tupla `(aciertos, fallos, expulsiones)` de `get` y `put`.
- `memoizar_lru(maxsize=128)`: un decorador como `functools.lru_cache`, con `cache_info()`, que devuelve `(hits, misses, maxsize, currsize)`, y `cache_clear()`.

Todas las operaciones, salvo recorrer, tienen que ser **O(1)**: ni una sola que recorra las entradas.

```py
c = CacheLRU(2)
c.put("ana", 1)
c.put("luis", 2)
c.get("ana")            # 1, y "ana" pasa a ser la más reciente
c.put("eva", 3)         # llena: sale "luis", la menos reciente
c.get("luis")           # None
list(c)                 # ['eva', 'ana']

@memoizar_lru(maxsize=1000)
def precio_con_impuestos(producto_id):
    return consultar_base_de_datos(producto_id) * 1.21

precio_con_impuestos.cache_info()   # InfoCache(hits=..., misses=..., maxsize=1000, currsize=...)
```

![Diagrama de la caché LRU. Arriba, una lista doblemente enlazada circular: el nodo raíz, que hace de centinela y no tiene valor, seguido de los nodos eva: 3, ana: 1 y luis: 2, con su clave y su valor. El siguiente de la raíz es eva, marcada como la más reciente; el último es luis, marcado como la menos reciente y la próxima en salir. Las flechas de siguiente van de izquierda a derecha y las de anterior, de derecha a izquierda; el siguiente de luis vuelve a la raíz por arriba y el anterior de la raíz apunta a luis por abajo. Debajo, la tabla hash, un dict con las claves 'eva', 'ana' y 'luis': de cada clave sale una flecha hacia arriba, a su nodo de la lista.](figures/08-lru-layout.svg "La caché LRU: el diccionario encuentra el nodo y la lista doble guarda el orden de uso")

## Las pruebas

Copia el banco de pruebas a tu fichero y llama a `comprobar(CacheLRU, memoizar_lru)` cada vez que termines una etapa. Las pruebas de las etapas que aún no has hecho fallarán; es lo normal. La etapa 3 cuenta cuántas veces se comparan claves con `==`: una caché que recorra sus entradas para encontrar o quitar una se delata enseguida.

```python
def comprobar(CacheLRU, memoizar_lru):
    # Etapa 1: guardar y leer, sin llegar a la capacidad
    c = CacheLRU(10)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 10)                                  # actualizar no duplica
    assert c.get("a") == 10 and c.get("b") == 2
    assert c.get("z") is None and c.get("z", 0) == 0
    assert len(c) == 2 and "a" in c and "z" not in c

    # Etapa 2: orden de uso y expulsión
    expulsadas = []
    c = CacheLRU(3, al_expulsar=lambda k, v: expulsadas.append((k, v)))
    for k in "abc":
        c.put(k, k.upper())
    assert list(c) == ["c", "b", "a"]               # de la más reciente a la menos
    c.get("a")                                      # "a" pasa a ser la más reciente
    assert "b" in c and list(c) == ["a", "c", "b"]  # mirar con `in` no cambia el orden
    c.put("d", "D")                                 # llena: sale "b"
    assert expulsadas == [("b", "B")] and list(c) == ["d", "a", "c"]
    c.put("c", "C2")                                # actualizar también es usar
    c.put("e", "E")
    assert expulsadas[-1] == ("a", "A") and list(c) == ["e", "c", "d"]
    assert len(c) == 3 and c.get("c") == "C2"

    # Etapa 3: todo en O(1), sin recorrer nada
    class Clave:
        comparaciones = 0
        def __init__(self, n):
            self.n = n
        def __hash__(self):
            return hash(self.n)
        def __eq__(self, otra):
            Clave.comparaciones += 1
            return isinstance(otra, Clave) and self.n == otra.n
    c = CacheLRU(1000)
    operaciones = 0
    for i in range(20_000):
        c.put(Clave(i % 1500), i)
        c.get(Clave((i * 7) % 1500))
        operaciones += 2
    assert len(c) == 1000
    assert Clave.comparaciones <= 2 * operaciones, Clave.comparaciones

    # Etapa 4: borrar, estadísticas y errores
    c = CacheLRU(2)
    c.put(1, "uno")
    c.put(2, "dos")
    c.borrar(1)
    assert list(c) == [2] and len(c) == 1
    try:
        c.borrar(1)
        raise AssertionError("borrar una clave que no está debería lanzar KeyError")
    except KeyError:
        pass
    c.put(3, "tres")
    c.put(4, "cuatro")                              # expulsa el 2
    c.get(3)
    c.get(2)
    c.get(9)
    assert c.estadisticas() == (1, 2, 1)            # (aciertos, fallos, expulsiones)
    try:
        CacheLRU(0)
        raise AssertionError("la capacidad tiene que ser al menos 1")
    except ValueError:
        pass

    # Etapa 5: el decorador
    llamadas = []
    @memoizar_lru(maxsize=2)
    def cuadrado(x, potencia=2):
        llamadas.append(x)
        return x ** potencia
    assert cuadrado.__name__ == "cuadrado"
    assert [cuadrado(3), cuadrado(3), cuadrado(4), cuadrado(3)] == [9, 9, 16, 9]
    cuadrado(5)                                     # expulsa el 4
    cuadrado(4)
    assert llamadas == [3, 4, 5, 4]
    assert cuadrado(2, potencia=3) == 8 and cuadrado(2, 3) == 8
    assert tuple(cuadrado.cache_info()) == (2, 6, 2, 2)
    cuadrado.cache_clear()
    assert tuple(cuadrado.cache_info()) == (0, 0, 2, 0)

    @memoizar_lru(maxsize=None)
    def fib(n):
        return n if n < 2 else fib(n - 1) + fib(n - 2)
    assert fib(200) == 280571172992510140037611932413038677189525
    assert tuple(fib.cache_info()) == (198, 201, None, 201)
    return "todas las pruebas superadas"
```

## Etapa 1: la tabla y la lista

Empieza por guardar y leer, sin preocuparte todavía de la capacidad ni del orden:

- Una clase de nodo con cuatro campos: `clave`, `valor`, `ant` y `sig`. Usa `__slots__` (capítulo 6): habrá uno por entrada.
- En `CacheLRU`, un `dict` que lleve de cada clave a **su nodo** (no a su valor) y un nodo centinela, la raíz de una lista doble circular, que al principio se apunta a sí mismo.
- `put` de una clave nueva crea el nodo, lo mete en el diccionario y lo engancha en la lista; `put` de una clave que ya está cambia el valor de su nodo. `get` busca el nodo en el diccionario y devuelve su valor o el defecto.
- `__len__` y `__contains__` le preguntan al diccionario.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el diccionario guarda el nodo y no el valor?</summary>

Porque en la etapa 2 cada `get` tendrá que **mover** la entrada al principio de la lista, y para mover un nodo en O(1) hace falta tenerlo en la mano: con sus punteros `ant` y `sig` se desengancha sin recorrer nada (capítulo 6). Si el diccionario guardara solo el valor, encontrar el nodo de una clave obligaría a recorrer la lista: O(n). El diccionario es el índice que lleva de la clave a la posición en la lista; la lista, el orden que el diccionario no sabe guardar.
</details>

<details class="ej" markdown="1">
<summary>Pista: dos funciones pequeñas que vas a usar en todas partes</summary>

Casi todo se reduce a dos operaciones sobre la lista: **desenganchar** un nodo (`nodo.ant.sig = nodo.sig` y `nodo.sig.ant = nodo.ant`) y **engancharlo al frente**, justo después de la raíz (cuatro asignaciones). Escríbelas una vez como métodos privados y úsalas en `get`, `put` y `borrar`. Con el centinela, ninguna de las dos necesita un `if`: el nodo puede ser el primero, el último o el único, y el código es el mismo.
</details>

## Etapa 2: el orden de uso y la expulsión

Ahora la lista tiene que reflejar el orden de uso:

- Cada `get` con acierto y cada `put` mueven el nodo al **frente** (justo después de la raíz). Así, el siguiente de la raíz es siempre la entrada más reciente y su anterior, la menos reciente.
- `put` de una clave nueva, si la caché se pasa de la capacidad, expulsa el nodo menos reciente: lo desengancha, lo borra del diccionario y llama a `al_expulsar(clave, valor)` si existe.
- `__iter__` recorre la lista desde `raiz.sig` hasta volver a la raíz, devolviendo claves.
- `__contains__` no toca la lista.

![Cinco filas que muestran el orden de una caché LRU de capacidad 3, de la entrada más reciente a la menos reciente, tras cada operación. Tras put a, put b y put c, el orden es c, b, a. Tras get a, la a pasa al frente: a, c, b. Tras put d, la caché está llena y sale b, la menos reciente: d, a, c, con b marcada como expulsada. Tras put c, que actualiza una clave que ya estaba, c pasa al frente: c, d, a. Tras put e sale a: e, c, d, con a marcada como expulsada. En cada fila, la entrada del frente está destacada.](figures/08-lru-steps.svg "El orden de uso de una caché LRU de capacidad 3: lo que se usa pasa al frente y sale lo del final")

<details class="ej" markdown="1">
<summary>Pista: ¿cómo sé qué clave borrar del diccionario al expulsar?</summary>

El nodo menos reciente es `raiz.ant`, pero para borrarlo del diccionario necesitas su **clave**: por eso el nodo guarda la clave además del valor. Es un detalle que se olvida a menudo: sin la clave en el nodo, la lista sabe *qué* nodo sobra pero no cómo encontrarlo en el diccionario, y habría que recorrer el diccionario entero buscando qué clave apunta a ese nodo.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿en qué orden hago las cosas al expulsar?</summary>

Deja la caché **coherente** (nodo desenganchado y borrado del diccionario) **antes** de llamar a `al_expulsar`. Esa función es código de otro: puede lanzar una excepción, o incluso llamar a tu caché (por ejemplo, para registrar algo). Si la llamas a medias, encontrará un nodo que ya no está en el diccionario pero sigue en la lista, o al revés. `functools.lru_cache` tiene el mismo cuidado con `__eq__` y con los destructores de los objetos, como verás en los detalles de la solución.
</details>

## Etapa 3: O(1) de verdad

Si has seguido las etapas anteriores, esta ya debería pasar. Comprueba que ninguna operación recorre las entradas: ni `list.remove`, ni `list.index`, ni un `for` sobre las claves, ni `min` sobre unas marcas de tiempo. La prueba hace 40 000 operaciones con claves que cuentan sus comparaciones con `==` y exige como mucho dos por operación.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué contar las llamadas a <code>__eq__</code> detecta un recorrido?</summary>

Un diccionario compara la clave buscada con `==` solo cuando encuentra en su tabla una entrada con el **mismo hash** (capítulo 7), y con claves enteras distintas eso pasa únicamente con la propia clave: una comparación por búsqueda con acierto, ninguna con fallo. En cambio, `lista.remove(clave)` o `clave in lista` comparan con cada elemento hasta dar con ella: unas 500 comparaciones de media con 1000 entradas. Es una forma de medir el coste **contando operaciones**, como en todo el libro, sin depender del reloj: la prueba falla igual en una máquina rápida que en una lenta.
</details>

<details class="ej" markdown="1">
<summary>Pista: la tentación de las marcas de tiempo</summary>

Una alternativa que se le ocurre a mucha gente (y que propone a menudo el código generado por IA) es guardar en un diccionario `clave -> (valor, último_uso)` y, al expulsar, buscar la clave con el `último_uso` mínimo. Funciona, pero expulsar es O(n): con una caché de 100 000 entradas, cada fallo recorre 100 000 entradas. La lista doble es justo la estructura que mantiene ese mínimo siempre a mano (en `raiz.ant`) a cambio de dos punteros por entrada. Un montículo (capítulo 15) daría el mínimo en O(log n), pero mover una entrada al usarla también le costaría O(log n).
</details>

## Etapa 4: borrar, estadísticas y errores

- `borrar(clave)` quita la entrada de los dos sitios y lanza `KeyError` si no está.
- Cuenta aciertos y fallos en `get`, y expulsiones en `put`, y devuélvelos en `estadisticas()`.
- El constructor lanza `ValueError` si `capacidad` es un entero menor que 1.

<details class="ej" markdown="1">
<summary>Pista: <code>borrar</code> en una sola búsqueda</summary>

`dict.pop(clave)` quita la clave y te devuelve el valor (aquí, el nodo) en una sola búsqueda, y lanza `KeyError` por ti si no está. Con el nodo en la mano, desengancharlo es la función de la etapa 1. Comprobar antes con `in` y luego hacer `del` funcionaría, pero son dos búsquedas en la tabla hash donde basta una.
</details>

## Etapa 5: el decorador

`memoizar_lru(maxsize)` devuelve un decorador que envuelve una función con una `CacheLRU(maxsize)`:

- La clave se construye con los argumentos: la tupla de posicionales y, si hay argumentos con nombre, una marca y sus parejas `(nombre, valor)`.
- Si la clave está en la caché, se devuelve el resultado guardado (un acierto); si no, se llama a la función, se guarda el resultado y se devuelve (un fallo).
- `cache_info()` devuelve `(hits, misses, maxsize, currsize)` (una `namedtuple`, si quieres que se parezca a la de `functools`); `cache_clear()` vacía la caché y pone las estadísticas a cero.
- Copia el nombre y la documentación de la función original con `functools.wraps`.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hace falta una marca entre posicionales y con nombre?</summary>

Sin ella, `f(1, ("x", 2))` y `f(1, x=2)` podrían dar la misma tupla `(1, ("x", 2))` y compartir resultado. Una marca que no pueda venir de fuera, `object()` creado una vez en el módulo, separa las dos partes. Fíjate también en que `f(2, potencia=3)` y `f(2, 3)` son claves distintas aunque la función devuelva lo mismo: `functools.lru_cache` también las trata como llamadas distintas (y `f(x=1, y=2)` y `f(y=2, x=1)` también, porque respeta el orden de los argumentos con nombre).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cómo distingo «no está en la caché» de «la función devolvió <code>None</code>»?</summary>

Si usas `get(clave)` con el defecto `None`, una función que devuelve `None` parecería siempre un fallo y se volvería a llamar cada vez. Pásale a `get` un defecto que nadie más pueda tener, otro `object()` creado para eso, y compara con `is`. Es el `sentinel = object()` que verás en `Lib/functools.py`.
</details>

## Etapa 6: compárate con `functools.lru_cache`

Con todas las pruebas en verde, pon tu decorador y el de la biblioteca estándar a hacer lo mismo y compara: primero que **se comportan igual**, luego cuánto cuestan. Una carga realista es que unos pocos productos se consulten mucho y el resto poco: el 80 % de las consultas, sobre 200 productos; el 20 %, sobre 10 000.

```py
import functools, random, timeit

azar = random.Random(8)
consultas = [azar.randrange(200) if azar.random() < 0.8 else azar.randrange(10_000)
             for _ in range(200_000)]

def precio(producto_id):
    return producto_id * 3

nuestra = memoizar_lru(maxsize=256)(precio)
suya = functools.lru_cache(maxsize=256)(precio)
for q in consultas:
    nuestra(q), suya(q)
print(tuple(nuestra.cache_info()) == tuple(suya.cache_info()))   # mismos aciertos y fallos

def correr(f):
    f.cache_clear()
    for q in consultas:
        f(q)

print(min(timeit.repeat(lambda: correr(nuestra), number=1, repeat=7)))
print(min(timeit.repeat(lambda: correr(suya), number=1, repeat=7)))
```

Las dos tienen que dar **exactamente** los mismos aciertos y fallos: es una prueba fuerte de que tu orden de expulsión es el correcto. En la máquina del autor (mejor de siete repeticiones; la solución de más abajo, frente a `functools`):

```text
memoizar_lru (este proyecto)        ~59 ms    ~290 ns por llamada
functools.lru_cache (en C)          ~12 ms     ~60 ns por llamada
functools.lru_cache (en Python)     ~75 ms    ~370 ns por llamada
la función sin caché                 ~5 ms
```

La versión en C de `functools` es unas cinco veces más rápida: hace lo mismo, pero sin el intérprete en medio. La versión en Python que trae `Lib/functools.py` como respaldo (solo se usa si no está el módulo en C) es algo más lenta que la tuya, porque protege la lista con un cerrojo. Y la última línea es la lección más útil: **cachear una función barata la hace más lenta**. Una búsqueda en la caché cuesta decenas o centenares de nanosegundos; solo compensa si la función tarda bastante más (una consulta a la base de datos tarda del orden de milisegundos).

Lee ahora `_lru_cache_wrapper` en `Lib/functools.py` (en CPython 3.14 y 3.15): es tu misma estructura, con un diccionario de clave a nodo y una lista circular doble con raíz. Los detalles en los que se diferencia están al final de la solución.

## Para ir más allá

- **Caducidad (TTL).** Añade a cada entrada un instante de caducidad y trata como fallo la que haya caducado. Para no depender del reloj en las pruebas, recibe una función `reloj` en el constructor, como el resolutor DNS del capítulo 19 de *Redes*.
- **Límite por tamaño.** Limita la suma de los tamaños de los valores (por ejemplo, bytes de las respuestas) en lugar del número de entradas: una entrada grande puede expulsar varias pequeñas.
- **Hilos.** Varias peticiones de FastAPI en un *pool* de hilos pueden usar la misma caché. Protege la lista con un `threading.Lock` y piensa qué pasa si dos hilos calculan a la vez el mismo valor que falta (mira cómo lo resuelve `functools` en los detalles).
- **Otras políticas.** LRU sufre con los recorridos: una consulta que lee una vez 10 000 claves distintas vacía la caché de las claves buenas. Las políticas como 2Q, ARC o W-TinyLFU (la de la biblioteca Caffeine de Java) separan lo visto una vez de lo visto varias veces. Y Redis ni siquiera hace LRU exacto: según su `redis.conf`, sus políticas LRU y LFU son aproximadas para ahorrar memoria y, por defecto, eligen la víctima entre una muestra de 5 claves (`maxmemory-samples`). Simula esa aproximación y compara su tasa de aciertos con la de tu caché.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
from collections import namedtuple
from functools import wraps


class _Nodo:
    __slots__ = ("clave", "valor", "ant", "sig")

    def __init__(self, clave=None, valor=None):
        self.clave, self.valor = clave, valor
        self.ant = self.sig = self


class CacheLRU:
    def __init__(self, capacidad, al_expulsar=None):
        if capacidad is not None and capacidad < 1:
            raise ValueError("la capacidad tiene que ser al menos 1")
        self.capacidad = capacidad
        self.al_expulsar = al_expulsar
        self._nodos = {}                       # clave -> nodo
        self._raiz = _Nodo()                   # centinela: raiz.sig es la más reciente
        self._aciertos = self._fallos = self._expulsiones = 0

    def _desenganchar(self, nodo):
        nodo.ant.sig = nodo.sig
        nodo.sig.ant = nodo.ant

    def _al_frente(self, nodo):
        raiz = self._raiz
        nodo.ant, nodo.sig = raiz, raiz.sig
        raiz.sig.ant = nodo
        raiz.sig = nodo

    def get(self, clave, defecto=None):
        nodo = self._nodos.get(clave)
        if nodo is None:
            self._fallos += 1
            return defecto
        self._aciertos += 1
        self._desenganchar(nodo)
        self._al_frente(nodo)
        return nodo.valor

    def put(self, clave, valor):
        nodo = self._nodos.get(clave)
        if nodo is not None:
            nodo.valor = valor
            self._desenganchar(nodo)
            self._al_frente(nodo)
            return
        nodo = _Nodo(clave, valor)
        self._nodos[clave] = nodo
        self._al_frente(nodo)
        if self.capacidad is not None and len(self._nodos) > self.capacidad:
            viejo = self._raiz.ant             # la menos reciente
            self._desenganchar(viejo)
            del self._nodos[viejo.clave]
            self._expulsiones += 1
            if self.al_expulsar is not None:
                self.al_expulsar(viejo.clave, viejo.valor)

    def borrar(self, clave):
        nodo = self._nodos.pop(clave)          # KeyError si no está
        self._desenganchar(nodo)

    def __len__(self):
        return len(self._nodos)

    def __contains__(self, clave):
        return clave in self._nodos

    def __iter__(self):
        nodo = self._raiz.sig
        while nodo is not self._raiz:
            yield nodo.clave
            nodo = nodo.sig

    def estadisticas(self):
        return self._aciertos, self._fallos, self._expulsiones


InfoCache = namedtuple("InfoCache", ["hits", "misses", "maxsize", "currsize"])
_SIN_VALOR = object()
_MARCA_KW = object()


def memoizar_lru(maxsize=128):
    def decorador(funcion):
        cache = CacheLRU(maxsize)

        @wraps(funcion)
        def envoltorio(*args, **kwargs):
            clave = args
            if kwargs:
                clave += (_MARCA_KW, *kwargs.items())
            resultado = cache.get(clave, _SIN_VALOR)
            if resultado is _SIN_VALOR:
                resultado = funcion(*args, **kwargs)
                cache.put(clave, resultado)
            return resultado

        def cache_info():
            aciertos, fallos, _ = cache.estadisticas()
            return InfoCache(aciertos, fallos, maxsize, len(cache))

        def cache_clear():
            nonlocal cache
            cache = CacheLRU(maxsize)

        envoltorio.cache_info = cache_info
        envoltorio.cache_clear = cache_clear
        return envoltorio
    return decorador


print(comprobar(CacheLRU, memoizar_lru))  # => todas las pruebas superadas
```

Y la comparación de la etapa 6, comprobada:

```python
import functools
import random

azar = random.Random(8)
consultas = [azar.randrange(200) if azar.random() < 0.8 else azar.randrange(10_000)
             for _ in range(200_000)]

def precio(producto_id):
    return producto_id * 3

nuestra = memoizar_lru(maxsize=256)(precio)
suya = functools.lru_cache(maxsize=256)(precio)
for q in consultas:
    nuestra(q), suya(q)
print(tuple(nuestra.cache_info()) == tuple(suya.cache_info()))  # => True
print(suya.cache_info())  # => CacheInfo(hits=135532, misses=64468, maxsize=256, currsize=256)
```

Con una caché de 256 entradas, dos de cada tres consultas aciertan, y las dos implementaciones coinciden en todas.

</details>

### Detalles que merece la pena mirar

- **El centinela elimina todos los casos especiales.** `_desenganchar` y `_al_frente` no tienen ni un `if`, y sirven igual para el primer nodo, el último, el único o una caché vacía. Sin centinela, cada una necesitaría actualizar a mano la cabeza o la cola en los extremos, que es donde suelen esconderse los errores (ejercicio 1 del capítulo 6).
- **`capacidad=None` sale gratis.** Basta con no expulsar nunca. `functools` va más allá: con `maxsize=None` ni siquiera mantiene la lista, solo el diccionario, porque sin expulsiones el orden de uso no sirve para nada. Con `maxsize=0` no guarda nada y solo cuenta fallos.
- **`functools` recicla la raíz.** Cuando la caché está llena, en lugar de crear un nodo nuevo y tirar el más antiguo, guarda la clave y el resultado nuevos en la raíz actual y convierte en raíz el nodo más antiguo (`root = oldroot[NEXT]`), vaciándolo. Expulsar y meter no reservan ni liberan memoria: la caché llena trabaja siempre con los mismos nodos. Sus nodos son listas de Python de cuatro casillas `[PREV, NEXT, KEY, RESULT]`, no objetos con atributos.
- **La función se llama fuera del cerrojo.** En la versión en Python, la búsqueda y la actualización van dentro de un `RLock`, pero la llamada a la función de usuario no (podría tardar segundos o ser recursiva). Por eso, después de calcular, vuelve a mirar si la clave ya está (`if key in cache`): otro hilo puede haberla calculado entre medias, y en ese caso solo devuelve el resultado.
- **Claves más baratas.** `_make_key` aplana los argumentos en una tupla y, si hay un único argumento de tipo `int` o `str`, lo usa directamente como clave, sin tupla: los dos tipos guardan o calculan su hash muy deprisa, y se ahorra crear un objeto por llamada.
- **La versión en C guarda el hash en el nodo.** El `lru_list_elem` de `Modules/_functoolsmodule.c` lleva el hash de la clave, de modo que al expulsar puede borrarla del diccionario sin volver a calcularlo (`_PyDict_Pop_KnownHash`), y la comparación es por identidad, sin llamar a `__eq__`. El comentario largo que precede a `bounded_lru_cache_get_lock_held` explica cómo evita que un `__eq__` o un destructor malintencionados dejen la caché incoherente: el mismo cuidado que la pista de la etapa 2, llevado al extremo.
