# Proyecto: un autocompletado

Escribes «pyd» en un buscador y, antes de terminar, te ofrece «pydantic», «pydantic settings» y «pydantic v2», ordenados por lo que más busca la gente. Detrás hay dos estructuras de esta parte del libro trabajando juntas: un **trie** (capítulo 17), que encuentra en un paso por letra todo lo que empieza por un prefijo, y un **montículo** (capítulo 15), que saca las *k* mejores sugerencias sin mirar las demás. En este proyecto vas a construir ese motor en Python puro: un trie con pesos que suma las veces que se ha buscado cada consulta, que sugiere las *k* más populares para un prefijo con una búsqueda «primero el mejor», que permite borrar y que se carga desde un log de búsquedas.

La clave del proyecto es que un autocompletado no puede permitirse recorrer todo lo que cuelga de un prefijo. Con el prefijo vacío o de una letra, eso es casi todo el vocabulario, y la sugerencia tiene que llegar mientras el usuario teclea. Al terminar sabrás cómo se consigue que el coste dependa de cuántas sugerencias pides y no de cuántas palabras hay, y verás que el truco es un **árbol aumentado**, como el árbol de intervalos del capítulo 17. Repasa antes los capítulos 13 (recorridos con pila), 15 (`heapq`, tuplas como prioridades y desempates) y 17 (el trie).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Las pruebas miran los nodos por dentro, así que respeta los nombres de los atributos que pide cada etapa.

## Qué vas a construir

Una clase `Autocompletado`:

```py
a = Autocompletado()
a.insertar("python", 120)        # suma 120 al peso de "python" (crea la palabra si no estaba)
a.insertar("pydantic", 80)
a.insertar("pytest", 80)
a.insertar("python", 5)          # ahora pesa 125; devuelve el peso nuevo

a.peso("python"), a.peso("py")   # (125, 0)    0: "py" no es una palabra, solo un prefijo
len(a), "pytest" in a            # (3, True)
a.nodos                          # nodos del trie, contando la raíz

a.sugerir("py", k=2)             # [('python', 125), ('pydantic', 80)]
a.visitados                      # nodos del trie que ha expandido esa llamada
a.borrar("pytest")               # True; False si no estaba

b = Autocompletado.desde_log(["Python", "pytest ", "python"])   # cuenta las búsquedas
b.sugerir("py")                  # [('python', 2), ('pytest', 1)]
```

La especificación, que las pruebas comprueban al pie de la letra:

- **Pesos.** `insertar(palabra, peso=1)` suma `peso` al peso de la palabra y devuelve el peso resultante. La palabra tiene que ser una cadena no vacía y el peso, un entero positivo; si no, lanza `ValueError` sin cambiar nada. `peso(palabra)` devuelve 0 si la palabra no está (aunque sea prefijo de otras). `len` es el número de palabras distintas, e `in` dice si una palabra está.
- **Sugerencias.** `sugerir(prefijo, k=5)` devuelve una lista de como mucho *k* parejas `(palabra, peso)` con las palabras que empiezan por `prefijo` (el propio prefijo incluido, si es una palabra), de mayor a menor peso y, a igual peso, por orden alfabético. Con un prefijo que no existe o con `k <= 0`, una lista vacía.
- **Eficiencia.** `sugerir` deja en `visitados` cuántos nodos del trie ha sacado del montículo para mirar sus hijos. Tiene que ser pequeño aunque el prefijo tenga miles de palabras debajo: las pruebas exigen como mucho 4*k* + 2·len(prefijo) + 4.
- **Borrar.** `borrar(palabra)` quita la palabra y devuelve `True`, o devuelve `False` si no estaba. Los nodos que se quedan sin palabra y sin hijos desaparecen del trie (y de `nodos`).
- **Cargar.** `Autocompletado.desde_log(lineas)` crea un autocompletado a partir de un iterable de consultas: cada línea se limpia con `strip()` y `lower()`, las vacías se ignoran, y cada aparición suma 1.

Los nodos del trie tienen tres atributos: `hijos` (un diccionario de carácter a nodo), `peso` (0 si ahí no termina ninguna palabra) y `mejor`, el mayor peso de todas las palabras de su subárbol, él incluido. La raíz está en `raiz`. Así queda el trie con las palabras del ejemplo de las pruebas:

![Trie con las palabras col (peso 2), cola (6), colas (6), como (9), con (1) y sal (4). Cada nodo muestra su valor de mejor, el mayor peso de su subárbol. La raíz tiene mejor 9 y dos hijos por las aristas c y s. Por c se baja a un nodo con mejor 9 y por o al nodo co, con mejor 9. De co salen tres aristas: l, hacia el nodo col (peso 2, mejor 6), que tiene debajo cola (peso 6, mejor 6) y colas (peso 6, mejor 6); m, hacia un nodo con mejor 9 del que cuelga como (peso 9); y n, hacia con (peso 1, mejor 1). Por s se baja por una cadena de nodos con mejor 4 hasta sal (peso 4). Los nodos donde termina una palabra están en azul, y el peso de cada palabra aparece junto a la arista que llega a su nodo.](figures/18-weighted-trie.svg "Cada nodo guarda el mayor peso de su subárbol: el valor que guía la búsqueda")

## Las pruebas

Las pruebas reciben tu clase y van por etapas: si una falla, el mensaje dice cuál. La etapa 4 construye un vocabulario de unas nueve mil palabras con pesos aleatorios (algunos muy grandes, como pasa con las búsquedas reales), compara tus sugerencias con las de una búsqueda por fuerza bruta y comprueba que no visitas más nodos de la cuenta.

```python
import random


def comprobar(clase):
    # Etapa 1: un trie con pesos
    a = clase()
    assert len(a) == 0 and a.nodos == 1, "un autocompletado nuevo solo tiene la raíz"
    a.insertar("cola", 5)
    a.insertar("col", 2)
    a.insertar("cola", 1)
    assert a.peso("cola") == 6, "insertar otra vez suma el peso"
    assert (a.peso("col"), a.peso("co"), a.peso("x")) == (2, 0, 0)
    assert len(a) == 2 and "cola" in a and "co" not in a
    assert a.nodos == 5, "raíz, c, co, col y cola"
    for palabra, peso in [("", 1), (None, 1), ("sal", 0), ("sal", -3), ("sal", 1.5)]:
        try:
            a.insertar(palabra, peso)
        except ValueError:
            pass
        else:
            raise AssertionError(f"insertar({palabra!r}, {peso!r}) debería lanzar ValueError")
    assert len(a) == 2 and a.nodos == 5, "una inserción rechazada no deja rastro"

    # Etapa 2: sugerir, de mayor a menor peso y, en empate, por orden alfabético
    b = clase()
    for palabra, peso in [("cola", 6), ("col", 2), ("colas", 6), ("como", 9), ("con", 1),
                          ("sal", 4)]:
        b.insertar(palabra, peso)
    assert b.sugerir("co") == [("como", 9), ("cola", 6), ("colas", 6), ("col", 2), ("con", 1)]
    assert b.sugerir("co", 2) == [("como", 9), ("cola", 6)]
    assert b.sugerir("cola") == [("cola", 6), ("colas", 6)], "el prefijo también cuenta"
    assert b.sugerir("") == [("como", 9), ("cola", 6), ("colas", 6), ("sal", 4), ("col", 2)]
    assert b.sugerir("x") == [] and b.sugerir("co", 0) == []

    # Etapa 3: cada nodo sabe el mayor peso de su subárbol
    co = b.raiz.hijos["c"].hijos["o"]
    assert (b.raiz.mejor, co.mejor, co.hijos["l"].mejor, b.raiz.hijos["s"].mejor) == (9, 9, 6, 4)
    assert co.hijos["l"].peso == 2 and co.peso == 0
    b.insertar("colas", 10)
    assert (b.raiz.mejor, co.mejor, co.hijos["l"].mejor, co.hijos["m"].mejor) == (16, 16, 16, 9)

    # Etapa 4: el montículo encuentra las mejores sin recorrer todo el subárbol
    rnd = random.Random(18)
    silabas = ["ca", "co", "la", "lo", "ma", "me", "mo", "pa", "pe", "ra", "re", "sa", "to"]
    grande, referencia = clase(), {}
    for _ in range(30_000):
        palabra = "".join(rnd.choice(silabas) for _ in range(rnd.randint(1, 4)))
        peso = rnd.randint(1, 50) if rnd.random() < 0.9 else rnd.randint(1, 5000)
        grande.insertar(palabra, peso)
        referencia[palabra] = referencia.get(palabra, 0) + peso

    def bruto(prefijo, k):
        candidatas = [(p, w) for p, w in referencia.items() if p.startswith(prefijo)]
        return sorted(candidatas, key=lambda e: (-e[1], e[0]))[:k]

    assert len(grande) == len(referencia)
    for prefijo in ["", "c", "ca", "mo", "pera", "zz", "tolo", "masa"]:
        for k in (1, 5, 10):
            assert grande.sugerir(prefijo, k) == bruto(prefijo, k), f"sugerir({prefijo!r}, {k})"
            assert grande.visitados <= 4 * k + 2 * len(prefijo) + 4, (
                f"sugerir({prefijo!r}, {k}) ha sacado {grande.visitados} nodos del montículo")

    # Etapa 5: borrar, recalculando los pesos máximos y quitando los nodos que sobran
    nodos_antes = b.nodos
    assert b.borrar("colas") is True and b.borrar("colas") is False
    assert b.borrar("co") is False and b.borrar("xyz") is False
    assert "colas" not in b and len(b) == 5 and b.nodos == nodos_antes - 1
    assert (co.hijos["l"].mejor, b.raiz.mejor) == (6, 9)
    assert b.borrar("como") is True and b.nodos == nodos_antes - 3
    assert b.raiz.mejor == 6 and b.sugerir("co") == [("cola", 6), ("col", 2), ("con", 1)]
    for palabra in ["cola", "col", "con", "sal"]:
        b.borrar(palabra)
    assert (len(b), b.nodos, b.raiz.mejor, b.sugerir("")) == (0, 1, 0, [])
    for palabra in rnd.sample(sorted(referencia), 3000):
        assert grande.borrar(palabra)
        del referencia[palabra]
    for prefijo in ["", "ca", "re", "lomo"]:
        assert grande.sugerir(prefijo, 10) == bruto(prefijo, 10), f"tras borrar: {prefijo!r}"

    # Etapa 6: cargar desde un log de búsquedas
    log = ["Python\n", "pydantic", "python ", "", "   ", "PYTHON", "pytest", "pydantic"]
    d = clase.desde_log(log)
    assert isinstance(d, clase)
    assert d.sugerir("py") == [("python", 3), ("pydantic", 2), ("pytest", 1)]
    assert len(d) == 3
    return "todas las pruebas superadas"
```

## Etapa 1: un trie con pesos

Escribe la clase `Nodo` (con `hijos`, `peso` y `mejor`, que por ahora puede quedarse a 0) y, en `Autocompletado`, `raiz`, `nodos`, `insertar`, `peso`, `__len__` y `__contains__`. Insertar es bajar por el trie creando los nodos que falten y sumar el peso en el último; `peso` es bajar sin crear nada.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo cuento las palabras distintas?</summary>

Una palabra «existe» si su nodo tiene peso positivo. Al insertar, si el peso del último nodo era 0 antes de sumar, es una palabra nueva y `len` sube uno. No cuentes los nodos creados: insertar `colas` cuando ya existe `cola` crea un nodo, pero insertar `col` después no crea ninguno y sí es una palabra nueva.
</details>

<details class="ej" markdown="1">
<summary>Pista: una inserción rechazada no deja rastro</summary>

Valida la palabra y el peso **antes** de tocar el trie. Si validaras el peso al final, después de bajar creando nodos, una llamada con `peso=0` dejaría nodos huérfanos sin palabra, y `nodos` ya no cuadraría. Cuidado con `1.5`: `isinstance(peso, int)` lo rechaza, que es lo que se quiere.
</details>

## Etapa 2: sugerir sin pensar en el coste

Antes de optimizar, que funcione. Escribe `sugerir` de la forma más directa: baja hasta el nodo del prefijo, recorre todo su subárbol recogiendo `(palabra, peso)` y quédate con las *k* primeras según el orden pedido. Esta versión pasa las etapas 1 a 3, pero no la 4.

<details class="ej" markdown="1">
<summary>Pista: el orden «mayor peso primero y, en empate, alfabético»</summary>

`sorted(candidatas, key=lambda e: (-e[1], e[0]))` ordena por peso descendente (el signo menos lo invierte) y, a igual peso, por la palabra ascendente. Con `heapq.nsmallest(k, candidatas, key=...)` obtienes lo mismo sin ordenar todo (capítulo 15), aunque el recorrido sigue siendo de todo el subárbol. Para recorrerlo, una pila con parejas `(nodo, texto)` evita la recursión (capítulo 13).
</details>

## Etapa 3: el peso máximo de cada subárbol

Mantén en cada nodo `mejor`: el mayor peso de las palabras de su subárbol. Es un dato **aumentado** (capítulo 17): se puede mantener al insertar sin recorrer nada más que el camino.

<details class="ej" markdown="1">
<summary>Pista: solo cambia el camino</summary>

Insertar solo cambia el peso de una palabra, y solo los nodos del camino de la raíz a esa palabra la tienen en su subárbol. Guarda el camino mientras bajas y, al final, para cada nodo del camino, `mejor = max(mejor, peso_nuevo)`. Funciona porque al insertar los pesos solo crecen. Al borrar (etapa 5) no será tan fácil.
</details>

## Etapa 4: las mejores primero, con un montículo

Ahora, `sugerir` sin recorrer el subárbol entero. La idea es una **búsqueda primero el mejor**: un montículo con dos tipos de entradas, nodos del trie (que prometen palabras de como mucho su `mejor`) y palabras ya encontradas (que valen su `peso`). Saca siempre la entrada más prometedora: si es una palabra, es la siguiente sugerencia; si es un nodo, mete en el montículo su propia palabra (si la tiene) y sus hijos. Para en cuanto tengas *k*.

![El subárbol del prefijo co del trie de las pruebas, con el orden en que sugerir("co", 2) saca sus nodos del montículo. Cada nodo muestra su valor de mejor. El nodo co (mejor 9) se abre el primero. Después se abren, por este orden, el nodo com (mejor 9, por la arista m), el nodo como (mejor 9, por la arista o), que da la primera sugerencia, el nodo col (mejor 6, por la arista l) y el nodo cola (mejor 6, por la arista a), que da la segunda. Los nodos colas (por la arista s) y con (mejor 1, por la arista n) quedan sin abrir, en gris. Los nodos de las dos palabras sugeridas, como y cola, están en azul.](figures/18-best-first.svg "Primero el mejor: cinco nodos abiertos para dos sugerencias; colas y con ni se miran")

<details class="ej" markdown="1">
<summary>Pista: ¿por qué es correcto parar en cuanto salen k palabras?</summary>

El `mejor` de un nodo es una cota: ninguna palabra de su subárbol pesa más. Cuando sale del montículo una palabra con peso *w*, todo lo que queda dentro (palabras o nodos) tiene peso o cota ≤ *w*, así que nada de lo que no has mirado puede superarla. Es el mismo argumento que hace correcto a Dijkstra (capítulo 20), y la razón de que la cota tenga que ser exacta o, al menos, no quedarse corta: si un `mejor` fuera menor que el peso real de alguna palabra de su subárbol, esa palabra podría salir tarde o no salir.
</details>

<details class="ej" markdown="1">
<summary>Pista: los empates y la tupla del montículo</summary>

Usa tuplas `(-prioridad, texto, tipo, nodo)`: para un nodo, `-mejor` y el texto de su prefijo; para una palabra, `-peso` y la palabra. Con el texto como segundo campo, los empates salen en orden alfabético, y funciona también entre un nodo y una palabra: cualquier palabra del subárbol de un nodo empieza por el prefijo del nodo, así que, a igual peso, nunca es alfabéticamente menor que él. El campo `tipo` (0 para palabras, 1 para nodos) desempata el único caso que queda, un nodo y su propia palabra, y garantiza que nunca se compare el campo `nodo` (los nodos no se pueden comparar con `<`).
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué visita tan pocos nodos?</summary>

Cada nodo que sacas del montículo es «el más prometedor que queda». Para encontrar la mejor palabra, la búsqueda baja por el camino de los `mejor` más altos, un nodo por letra; las siguientes salen de caminos cercanos. Lo que nunca hace es entrar en un subárbol cuyo `mejor` no supere a las *k* palabras ya encontradas. Por eso el coste depende de *k* y de la longitud de las palabras, y casi nada del tamaño del vocabulario.
</details>

## Etapa 5: borrar

`borrar(palabra)` pone a 0 el peso de la palabra, recalcula `mejor` en su camino y quita los nodos que se quedan vacíos.

<details class="ej" markdown="1">
<summary>Pista: recalcular de abajo arriba</summary>

Al borrar, el `mejor` de los nodos del camino puede bajar, y el nuevo valor no se puede deducir del viejo: hay que mirar a los hijos. Recorre el camino **de abajo arriba**: para cada nodo, `mejor = max(peso, mejor de cada hijo)`. Como vas de abajo arriba, cuando llegas a un nodo, los de debajo ya están recalculados. Cuesta O(L · Σ), donde Σ es el número de hijos por nodo: poco.
</details>

<details class="ej" markdown="1">
<summary>Pista: quitar los nodos vacíos</summary>

En el mismo recorrido de abajo arriba, si un nodo (que no sea la raíz) tiene peso 0 y no tiene hijos, bórralo del diccionario de su padre: la letra es la de la palabra en esa posición. Al borrar `como` desaparecen dos nodos (`com` y `como`), pero al borrar `cola` no desaparece ninguno, porque `colas` sigue colgando de él.
</details>

## Etapa 6: cargar desde un log

`desde_log` es un método de clase (`@classmethod`) que crea una instancia y llama a `insertar(consulta)` por cada línea limpia. Hazlo con `cls()` y no con `Autocompletado()`, para que funcione también en las subclases: la prueba comprueba el tipo.

<details class="ej" markdown="1">
<summary>Pista: lo que de verdad pasa con los logs</summary>

En un log real verás `"Python"`, `"python "` y `"PYTHON"` como búsquedas distintas, y quieres sumarlas. `strip().lower()` es la normalización mínima; en producción también se quitan las tildes (o no: «cómo» y «como» pueden ser búsquedas distintas), se colapsan los espacios, se filtran consultas con datos personales y se aplican umbrales mínimos de frecuencia antes de sugerir nada a otros usuarios.
</details>

## Para ir más allá

- **Medir.** Construye un vocabulario grande y compara la versión de la etapa 2 con la del montículo. En la máquina del autor, con 87 000 palabras (230 000 nodos) y *k* = 5, la versión que recorre todo tarda unos 40 ms con el prefijo vacío y 3 ms con `"ca"`; la del montículo, unos 6 µs en los dos casos, visitando 9 o 10 nodos (mejor de cinco repeticiones con `timeit.repeat`, con la máquina cargada: los cocientes importan más que las cifras).
- **Sugerencias precalculadas.** Si las consultas superan con mucho a las inserciones, guarda en cada nodo su lista de las *k* mejores y responde en O(L). Cada inserción tiene que actualizar las listas de todo el camino. Es lo que hacen muchos sistemas en producción, que recalculan el índice por lotes cada cierto tiempo.
- **Tolerancia a errores.** Que «pyhton» sugiera «python». Recorre el trie con una fila de la tabla de distancia de edición (capítulo 25) por nodo, podando las ramas cuya distancia mínima ya supere 1 o 2.
- **Árbol radix.** Comprime el trie (capítulo 17) y mide cuántos nodos te ahorras con un vocabulario real. Cuidado con `mejor` y con `borrar`, que ahora tienen que partir y fusionar aristas.
- **Un endpoint.** Ponlo detrás de un `GET /sugerencias?q=py&k=5` de FastAPI. Con un trie en memoria por proceso, piensa en qué pasa con varios *workers* (cada uno tiene su copia), cómo lo recargas sin cortar el servicio y cuánta memoria ocupa por *worker*.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import heapq


class Nodo:
    __slots__ = ("hijos", "peso", "mejor")

    def __init__(self):
        self.hijos, self.peso, self.mejor = {}, 0, 0


class Autocompletado:
    def __init__(self):
        self.raiz, self.nodos, self.n, self.visitados = Nodo(), 1, 0, 0

    def __len__(self):
        return self.n

    def _nodo(self, texto):
        n = self.raiz
        for c in texto:
            n = n.hijos.get(c)
            if n is None:
                return None
        return n

    def peso(self, palabra):
        n = self._nodo(palabra)
        return 0 if n is None else n.peso

    def __contains__(self, palabra):
        return self.peso(palabra) > 0

    def insertar(self, palabra, peso=1):
        if not isinstance(palabra, str) or not palabra:
            raise ValueError("la palabra no puede estar vacía")
        if not isinstance(peso, int) or peso <= 0:
            raise ValueError("el peso tiene que ser un entero positivo")
        camino, n = [self.raiz], self.raiz
        for c in palabra:
            if c not in n.hijos:
                n.hijos[c] = Nodo()
                self.nodos += 1
            n = n.hijos[c]
            camino.append(n)
        if n.peso == 0:
            self.n += 1
        n.peso += peso
        for nodo in camino:
            nodo.mejor = max(nodo.mejor, n.peso)
        return n.peso

    def sugerir(self, prefijo, k=5):
        self.visitados = 0
        n = self._nodo(prefijo)
        if n is None or k <= 0:
            return []
        monton, salida = [(-n.mejor, prefijo, 1, n)], []
        while monton and len(salida) < k:
            menos, texto, tipo, nodo = heapq.heappop(monton)
            if tipo == 0:
                salida.append((texto, -menos))
                continue
            self.visitados += 1
            if nodo.peso:
                heapq.heappush(monton, (-nodo.peso, texto, 0, None))
            for c, hijo in nodo.hijos.items():
                heapq.heappush(monton, (-hijo.mejor, texto + c, 1, hijo))
        return salida

    def borrar(self, palabra):
        camino, n = [self.raiz], self.raiz
        for c in palabra:
            n = n.hijos.get(c)
            if n is None:
                return False
            camino.append(n)
        if n.peso == 0:
            return False
        n.peso = 0
        self.n -= 1
        for i in range(len(camino) - 1, -1, -1):
            nodo = camino[i]
            nodo.mejor = max([nodo.peso, *(h.mejor for h in nodo.hijos.values())])
            if i and nodo.peso == 0 and not nodo.hijos:
                del camino[i - 1].hijos[palabra[i - 1]]
                self.nodos -= 1
        return True

    @classmethod
    def desde_log(cls, lineas):
        a = cls()
        for linea in lineas:
            consulta = linea.strip().lower()
            if consulta:
                a.insertar(consulta)
        return a

print(comprobar(Autocompletado))  # => todas las pruebas superadas
```

</details>

Detalles que merece la pena mirar:

- **El dato aumentado lo es todo.** Sin `mejor`, el montículo no sabría qué subárbol promete más y tendría que abrirlos todos. Con él, la búsqueda es una poda: un subárbol cuyo `mejor` no alcanza a las *k* encontradas no se abre nunca. Es la misma idea que el `max_fin` del árbol de intervalos (capítulo 17) y la misma que, con otra cota, hace funcionar a A* (capítulo 20).
- **Las tuplas del montículo hacen el trabajo de los empates.** `(-prioridad, texto, tipo, nodo)` resuelve tres cosas a la vez: peso descendente, orden alfabético en los empates y que nunca se comparen nodos. El argumento de que un nodo nunca es «peor» que sus palabras a igual peso (su prefijo es alfabéticamente menor o igual) es el que hace que el orden de salida sea exactamente el que pide la especificación.
- **Insertar y borrar son asimétricos.** Al insertar, `mejor` solo puede subir y basta con un `max` por nodo del camino; al borrar, puede bajar, y hay que recalcularlo mirando a los hijos. Pasa lo mismo con cualquier dato aumentado que sea un máximo: añadir es barato, quitar obliga a recalcular.
- **`borrar` recorre el camino de abajo arriba** para tener recalculados los hijos antes que el padre, y aprovecha el mismo recorrido para podar los nodos vacíos. La raíz nunca se borra (`if i and ...`).
- **`desde_log` usa `cls()`**, de modo que una subclase obtiene instancias de sí misma; es lo que se espera de un constructor alternativo en Python.
- **La memoria es el talón de Aquiles.** Cada nodo tiene un `dict` y tres atributos: con cientos de miles de palabras son decenas de MB por proceso. Un sistema real comprime el trie (radix), lo guarda en arrays contiguos o usa estructuras compactas como los autómatas de estados finitos (la biblioteca `fst` de Rust, que usa Tantivy, o los FST de Lucene, en los que se apoyan las sugerencias de Elasticsearch).
