# Proyecto: un resolutor de dependencias

Cuando escribes `fastapi>=0.115` en tu `pyproject.toml` y ejecutas `uv lock` o `pip install`, la herramienta tiene que elegir una versión concreta de FastAPI, de Starlette, de Pydantic y de todo lo que estos piden, de forma que **todas** las restricciones se cumplan a la vez. Si la versión más nueva de un paquete exige algo incompatible con lo que pide otro, hay que probar con una anterior, y quizá deshacer una elección hecha varios pasos atrás. Y cuando no hay solución, la herramienta tiene que explicarte por qué, en lugar de decir «error». Después, con las versiones elegidas, falta decidir en qué orden instalarlas.

En este proyecto construyes ese resolutor en pequeño: versiones y restricciones simples, una búsqueda con **vuelta atrás** (*backtracking*) que prefiere las versiones más nuevas, mensajes de conflicto que dicen quién pidió qué, y el **orden de instalación** con el algoritmo de Kahn. Repasa antes el capítulo 22 (orden topológico, ciclos y lo que hacen pip y uv), el 19 (recorridos) y el 4 (recursión).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si llevas más de 15 minutos atascado. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo con la biblioteca estándar: nada de `packaging`, `resolvelib` ni `graphlib` (este último sí puedes usarlo para comprobar tu orden de instalación, cuando lo tengas).

## Qué vas a construir

Cuatro funciones y dos excepciones:

- `parsear_version(texto) -> tuple[int, ...]`: convierte `"1.10.2"` en `(1, 10, 2)`, sin los ceros finales (`"2.0"` y `"2"` son la misma versión). Si el texto no son números separados por puntos, `ValueError`.
- `cumple(version, restriccion) -> bool`: si una versión cumple una restricción como `">=1.2,<2"`: cláusulas separadas por comas con los operadores `==`, `!=`, `>=`, `<=`, `>` y `<`; `"*"` o la cadena vacía no restringen nada. Un operador desconocido da `ValueError`.
- `resolver(indice, peticiones) -> dict[str, str]`: elige una versión de cada paquete necesario. El índice es un diccionario `paquete → versión → {dependencia: restricción}`, y las peticiones, `paquete → restricción`. Si no hay solución, lanza `ConflictoError` con una explicación.
- `orden_instalacion(indice, solucion) -> list[str]`: los paquetes de la solución, cada uno después de sus dependencias y, entre los que estén listos a la vez, por orden alfabético. Si hay un ciclo, lanza `CicloError`, con el ciclo en el atributo `ciclo`.

```py
>>> indice = {"web": {"1.0": {"http": ">=1.0"}, "2.0": {"http": ">=2.0"}},
...           "http": {"1.0": {}, "2.0": {}}}
>>> resolver(indice, {"web": "*"})
{'web': '2.0', 'http': '2.0'}
>>> resolver(indice, {"web": "*", "http": "<2"})
{'web': '1.0', 'http': '1.0'}
>>> resolver(indice, {"web": ">=2", "http": "<2"})
Traceback (most recent call last):
  ...
ConflictoError: no hay ninguna versión de http que cumpla a la vez: <2 (de tu proyecto), >=2.0 (de web 2.0)
>>> orden_instalacion(indice, {"web": "2.0", "http": "2.0"})
['http', 'web']
```

El formato de la explicación forma parte del contrato, porque las pruebas lo buscan: cada restricción va seguida de quién la puso, `(de paquete versión)` o `(de tu proyecto)` si es una petición directa. Y un paquete que no está en el índice se explica como `fantasma no existe en el índice (lo pide tu proyecto)`.

## Las pruebas

Copia el bloque y llama a `comprobar(parsear_version, cumple, resolver, orden_instalacion, ConflictoError, CicloError)`. El índice principal de las pruebas, con sus versiones y lo que pide cada una, es este:

![Grafo de dependencias del índice principal de las pruebas. Cada paquete es una caja con sus versiones; la versión que elige el resolutor va destacada. web tiene las versiones 1.0, 2.0 y 2.1 (elegida); http, 1.0, 2.0, 2.5 (elegida) y 3.0; tls, 1.0, 1.2 y 2.0 (elegida); plantillas, 1.0, 1.1 y 1.2 (elegida); marcas, 1.0 y 2.0 (elegida); json, 1.0 y 1.1 (elegida). Las flechas, rotuladas con la restricción de la versión elegida, van de cada paquete a sus dependencias: web 2.1 pide http >=2.0,<3, plantillas >=1.1 y json >=1; http 2.5 pide tls >=1.2; plantillas 1.2 pide marcas >=2.](figures/23-dependency-index.svg "El índice principal y las versiones que elige el resolutor")

Fíjate en `http`: la versión más nueva es la 3.0, pero `web 2.1` pide `<3`, así que la buena es la 2.5. Las pruebas están ordenadas por etapas:

```python
def comprobar(parsear_version, cumple, resolver, orden_instalacion, ConflictoError, CicloError):
    # Etapa 1: versiones y restricciones
    assert parsear_version("1.10.2") == (1, 10, 2)
    assert parsear_version("1.10") > parsear_version("1.9"), "se compara por números, no por texto"
    assert parsear_version("2.0") == parsear_version("2") == parsear_version("2.0.0")
    for mala in ("", "1..2", "v1", "1.a"):
        try:
            parsear_version(mala)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{mala!r} debería dar ValueError")
    assert cumple("1.4", ">=1.2,<2") and not cumple("2.0", ">=1.2,<2")
    assert cumple("1.5", " >= 1.2 , < 2 "), "los espacios no importan"
    assert cumple("1.0", "==1.0.0") and not cumple("1.3", "!=1.3")
    assert cumple("3", "*") and cumple("3", "")
    assert cumple("2.0", ">1.9.9") and cumple("1.9", "<=1.9") and not cumple("1.9", ">1.9")
    try:
        cumple("1.0", "~=1.0")
    except ValueError:
        pass
    else:
        raise AssertionError("un operador desconocido debería dar ValueError")

    # Etapa 2: resolver sin conflictos, con las versiones más nuevas
    indice = {
        "web": {"1.0": {"http": ">=1.0", "plantillas": "*"},
                "2.0": {"http": ">=2.0", "plantillas": ">=1.1"},
                "2.1": {"http": ">=2.0,<3", "plantillas": ">=1.1", "json": ">=1"}},
        "http": {"1.0": {}, "2.0": {"tls": ">=1"}, "2.5": {"tls": ">=1.2"},
                 "3.0": {"tls": ">=2"}},
        "tls": {"1.0": {}, "1.2": {}, "2.0": {}},
        "plantillas": {"1.0": {}, "1.1": {"marcas": "*"}, "1.2": {"marcas": ">=2"}},
        "marcas": {"1.0": {}, "2.0": {}},
        "json": {"1.0": {}, "1.1": {}},
    }
    solucion = resolver(indice, {"web": "*"})
    assert solucion == {"web": "2.1", "http": "2.5", "tls": "2.0", "plantillas": "1.2",
                        "marcas": "2.0", "json": "1.1"}, solucion
    viejo = resolver(indice, {"web": "<2"})
    assert viejo == {"web": "1.0", "http": "3.0", "tls": "2.0", "plantillas": "1.2",
                     "marcas": "2.0"}, f"solo lo necesario: {viejo}"
    assert resolver(indice, {"tls": "<2", "json": "==1.0"}) == {"tls": "1.2", "json": "1.0"}

    # Etapa 3: vuelta atrás
    atras = {"a": {"1.0": {"d": ">=1"}, "2.0": {"d": "==1.0"}},
             "c": {"1.0": {"d": ">=2"}},
             "d": {"1.0": {}, "2.0": {}}}
    assert resolver(atras, {"a": "*", "c": "*"}) == {"a": "1.0", "c": "1.0", "d": "2.0"}
    ya_elegido = {"z": {"1.0": {}, "2.0": {}}, "y": {"1.0": {"z": "<2"}}}
    assert resolver(ya_elegido, {"z": "*", "y": "*"}) == {"z": "1.0", "y": "1.0"}, \
        "hay que deshacer también una elección que ya estaba hecha"
    evitable = {"p": {"1.0": {}, "2.0": {"roto": "*"}}}
    assert resolver(evitable, {"p": "*"}) == {"p": "1.0"}, "una dependencia inexistente descarta esa versión"

    # Etapa 4: conflictos con explicación
    choque = {"a": {"1.0": {"c": ">=2"}}, "b": {"1.0": {"c": "<2"}},
              "c": {"1.0": {}, "2.0": {}}}
    for peticiones, trozos in [
        ({"a": "*", "b": "*"}, ["c", ">=2 (de a 1.0)", "<2 (de b 1.0)"]),
        ({"c": ">=3"}, ["c", ">=3 (de tu proyecto)"]),
        ({"web": "*", "fantasma": "*"}, ["fantasma no existe en el índice (lo pide tu proyecto)"]),
    ]:
        try:
            resolver(choque | indice, peticiones)
        except ConflictoError as error:
            for trozo in trozos:
                assert trozo in str(error), f"falta {trozo!r} en: {error}"
        else:
            raise AssertionError(f"{peticiones} debería dar ConflictoError")

    # Etapa 5: orden de instalación
    assert orden_instalacion(indice, solucion) == ["json", "marcas", "plantillas", "tls",
                                                    "http", "web"]
    assert orden_instalacion(indice, viejo)[-1] == "web"
    gallinero = {"huevo": {"1.0": {"gallina": "*"}}, "gallina": {"1.0": {"huevo": "*"}}}
    circular = resolver(gallinero, {"huevo": "*"})
    assert circular == {"huevo": "1.0", "gallina": "1.0"}, "un ciclo no impide resolver"
    try:
        orden_instalacion(gallinero, circular)
    except CicloError as error:
        assert error.ciclo[0] == error.ciclo[-1] and set(error.ciclo) == {"huevo", "gallina"}
    else:
        raise AssertionError("un ciclo debería dar CicloError")
    return "todas las pruebas superadas"
```

## Etapa 1: versiones y restricciones

Escribe `parsear_version` y `cumple`. La trampa clásica es comparar versiones como texto: `"1.10" < "1.9"` es `True` en Python, porque compara carácter a carácter y `"1" < "9"`. Como tuplas de enteros, `(1, 10) > (1, 9)`, que es lo correcto: Python compara las tuplas elemento a elemento, como un diccionario ordena palabras (*orden lexicográfico*).

Quitar los ceros finales hace que `1.0`, `1` y `1.0.0` sean la misma versión, que es lo que dice la especificación de versiones de Python (PEP 440: al comparar, el segmento más corto se rellena con ceros). Las versiones reales tienen mucho más (`1.0rc1`, `2.0.post1`, `1!3.0`, comodines como `==1.*` y el operador `~=`); aquí basta con números y los seis operadores.

<details class="ej" markdown="1">
<summary>Pista: cómo partir una cláusula</summary>

Separa por comas, quita espacios y mira con qué operador empieza cada cláusula. El orden en que pruebas los operadores importa: si compruebas `>` antes que `>=`, la cláusula `>=1.2` empieza por `>` y te quedaría `=1.2` como versión. Prueba primero los de dos caracteres. Para no escribir seis `if`, guarda cada operador con su comparación en un diccionario (el módulo `operator` tiene `ge`, `lt`… ya hechos, o usa `lambda`).
</details>

## Etapa 2: resolver sin conflictos

Escribe una primera versión de `resolver` que funcione cuando la primera elección siempre es la buena. La idea:

1. Mantén una **cola de pendientes** (los paquetes que hay que decidir, en el orden en que aparecen por primera vez), un diccionario de **elegidos** y, para cada paquete, la lista de **requisitos** que le han puesto: pares `(restricción, quién)`.
2. Saca el primer pendiente. Sus **candidatas** son las versiones que cumplen **todos** sus requisitos conocidos, de la más nueva a la más vieja (ordena con `parsear_version`, no con el texto). Elige la primera.
3. Añade los requisitos de esa versión a sus dependencias; las que no estén elegidas ni pendientes, al final de la cola.

Solo deben aparecer en la solución los paquetes necesarios: con `{"web": "<2"}` no hace falta `json`, porque solo lo pide `web 2.1`.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué una cola y no recursión directa por dependencias?</summary>

Si al elegir `web` bajaras enseguida a decidir `http` y sus dependencias, decidirías `tls` antes de saber qué piden los demás de `tls`. Con la cola, procesas los paquetes por orden de aparición, más o menos por capas como un BFS (capítulo 19), y cuando le toca a un paquete ya has recogido los requisitos de quienes lo piden desde más arriba. Es el criterio que usa uv para desempatar entre paquetes de la misma prioridad: el orden en que los vio por primera vez. No elimina la necesidad de volver atrás, pero la reduce.
</details>

## Etapa 3: vuelta atrás

Ahora haz que funcione cuando la primera elección no es la buena. En el índice `atras` de las pruebas, `a 2.0` pide `d==1.0` y `c 1.0` pide `d>=2`: con `a 2.0` no hay versión de `d` que valga, y hay que **deshacer** la elección de `a` y probar `a 1.0`.

![Árbol de búsqueda de la vuelta atrás con el índice atras. La raíz es el estado inicial, con a y c pendientes. Primera rama: elegir a 2.0, que pide d==1.0; luego c 1.0, que pide d>=2; luego d no tiene candidatas (==1.0 y >=2 no se cumplen a la vez): la hoja está marcada como fallo. Se vuelve atrás hasta a. Segunda rama: elegir a 1.0, que pide d>=1; luego c 1.0, que pide d>=2; luego d 2.0, que cumple las dos: la hoja está marcada como solución, con a 1.0, c 1.0 y d 2.0.](figures/23-backtracking-tree.svg "La búsqueda prueba a 2.0, falla en d y vuelve atrás hasta a")

La forma natural es una función recursiva `buscar(elegidos, requisitos, pendientes)` que devuelve la solución o `None`: para cada candidata del primer pendiente, prueba a elegirla y se llama a sí misma con el resto; si la llamada devuelve `None`, prueba la siguiente candidata; si se acaban, devuelve `None` para que la llamada de arriba pruebe otra cosa. Hay dos formas de fallar que tienes que detectar:

- un paquete pendiente sin candidatas (lo de `d` en la figura);
- una versión que pide algo que **ya está elegido** y no lo cumple: en `ya_elegido`, `z 2.0` está elegido cuando llega `y 1.0` pidiendo `z<2`. Hay que deshacer `z`, aunque se eligió antes.

Y una tercera, que es fácil olvidar: una versión que depende de un paquete que **no existe** en el índice no se puede instalar, pero quizá otra versión del mismo paquete sí (`evitable` en las pruebas).

<details class="ej" markdown="1">
<summary>Pista: no compartas el estado entre ramas</summary>

Si `buscar` modifica `elegidos` o `requisitos` en su sitio, al volver atrás tendrás que deshacer cada cambio a mano, y es muy fácil dejarse uno. Lo más sencillo es que cada rama trabaje con **copias**: `elegidos | {nombre: version}` crea un diccionario nuevo, y `dict(requisitos)` copia el de requisitos (como sus valores son tuplas, que no cambian, basta con la copia superficial). Cuesta memoria y tiempo proporcionales al número de paquetes en cada paso, pero el código queda correcto por construcción. Los resolutores reales guardan una pila de cambios y la deshacen, que es más rápido y bastante más delicado.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿cuánto puede tardar esto?</summary>

En el peor caso, muchísimo: si hay k paquetes con dos versiones cada uno y el conflicto aparece al final, la búsqueda puede probar las 2ᵏ combinaciones. La solución lo mide en «Detalles que merece la pena mirar». Para el proyecto no importa: los índices de las pruebas son pequeños. Pero es la razón por la que los resolutores reales hacen algo más listo que volver al último paso.
</details>

## Etapa 4: conflictos con explicación

Cuando no hay solución, lanza `ConflictoError` con un mensaje que explique el **último** conflicto encontrado: el paquete, y cada restricción que tenía con quién la puso, en el formato del contrato. Para eso, cada requisito tiene que viajar con su origen desde que se añade.

Con el índice `choque`, `a 1.0` pide `c>=2` y `b 1.0` pide `c<2`, y no hay más versiones de `a` ni de `b` que probar. El mensaje tiene que decir `no hay ninguna versión de c que cumpla a la vez: >=2 (de a 1.0), <2 (de b 1.0)`, que es lo que necesitas para arreglarlo: o cambias `a`, o cambias `b`.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el último conflicto?</summary>

Durante la búsqueda aparecen muchos conflictos, y la mayoría se resuelven volviendo atrás. Cuando la búsqueda se rinde, el último que encontró suele ser el de las elecciones más antiguas y menos preferidas, las que ya no tienen alternativa, y casi siempre es el que de verdad importa. No es infalible: en índices grandes, el conflicto que de verdad bloquea puede ser una combinación de varios. Ahí está la diferencia con PubGrub, el algoritmo de uv, que **aprende** de cada conflicto una «incompatibilidad» (un conjunto de elecciones que no pueden darse juntas) y al final construye el mensaje encadenando las incompatibilidades que llevaron al fracaso.
</details>

## Etapa 5: el orden de instalación

Escribe `orden_instalacion` con el algoritmo de Kahn del capítulo 22: cada paquete de la solución depende de las dependencias **de la versión elegida** (las que estén en la solución), y se instala cuando todas ellas lo están. Entre los listos, el primero alfabéticamente, para que el orden sea reproducible: un montículo, como en el segundo ejercicio de aquel capítulo.

Un ciclo no impide resolver (en `gallinero`, `huevo` pide `gallina` y `gallina` pide `huevo`, y las dos versiones se eligen sin problema), pero sí ordenar. Aquí lanzarás `CicloError` con el ciclo; pip, como viste, lo rompe en un punto arbitrario y sigue.

<details class="ej" markdown="1">
<summary>Pista: encontrar el ciclo con lo que deja Kahn</summary>

Cuando la cola de Kahn se vacía antes de tiempo, los paquetes que quedan tienen todos alguna dependencia pendiente, que también está entre los que quedan (si no, ya se habría instalado). Así que puedes partir de cualquiera de ellos y seguir una dependencia pendiente, y otra, y otra: como son finitos, acabarás repitiendo uno, y desde la primera vez que apareció hasta la segunda tienes un ciclo. Es el principio del palomar del capítulo 22, convertido en algoritmo. Si en cada paso eliges el menor alfabéticamente, el ciclo será siempre el mismo.
</details>

## Para ir más allá

- **Aprender de los conflictos.** En la vuelta atrás cronológica, un conflicto que no tiene nada que ver con las últimas elecciones obliga a deshacerlas todas una a una. *Backjumping*: al fallar, salta directamente a la elección más reciente que **participa** en el conflicto. Es lo que hace resolvelib, el resolutor de pip (la copia que lleva pip 26.3 es la 1.2.1, con un modo de *backjumping* «optimista» que guarda el estado por si tiene que deshacerlo). Un paso más es PubGrub, el algoritmo de uv: registra cada conflicto como una incompatibilidad y no vuelve a explorar ninguna combinación que la contenga.
- **Limitar el trabajo.** pip corta la resolución tras 200 000 rondas (`limit_how_complex_resolution_can_be` en su código) y lanza `ResolutionTooDeep`. Añade un límite a tu `resolver` y una excepción propia.
- **Preferir lo que ya hay.** Un *lockfile* o los paquetes ya instalados son pistas: prueba primero esas versiones, aunque no sean las más nuevas. uv prefiere las versiones del *lockfile*; así, añadir una dependencia no sube todas las demás.
- **Prioridades.** El orden en que decides los paquetes cambia mucho el trabajo. uv decide antes los paquetes con URL y los fijados con `==`, que tienen menos candidatas. Prueba a decidir primero el pendiente con **menos candidatas** y compara las llamadas a `buscar` en el caso patológico de la solución.
- **Extras y marcadores.** `fastapi[standard]` y `; python_version < "3.12"` hacen que las dependencias dependan de opciones y del entorno. uv resuelve para todos los entornos a la vez, partiendo la resolución en ramas cuando un paquete tiene requisitos distintos según el marcador.
- **Es un problema difícil.** Elegir versiones con restricciones arbitrarias es NP-completo: se puede reducir a él el problema SAT (capítulo 28). Por eso algunos gestores de paquetes (conda, con libmamba, o los de algunas distribuciones de Linux) usan directamente un *solver* SAT.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import heapq

OPERADORES = {
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
    ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b, "<": lambda a, b: a < b,
}

def parsear_version(texto):
    partes = texto.strip().split(".")
    if not all(p.isdigit() for p in partes):
        raise ValueError(f"versión mal formada: {texto!r}")
    numeros = [int(p) for p in partes]
    while len(numeros) > 1 and numeros[-1] == 0:
        numeros.pop()
    return tuple(numeros)

def cumple(version, restriccion):
    v = parsear_version(version)
    for clausula in restriccion.split(","):
        clausula = clausula.strip()
        if clausula in ("", "*"):
            continue
        for simbolo in ("==", "!=", ">=", "<=", ">", "<"):
            if clausula.startswith(simbolo):
                limite = parsear_version(clausula[len(simbolo):])
                if not OPERADORES[simbolo](v, limite):
                    return False
                break
        else:
            raise ValueError(f"restricción no válida: {clausula!r}")
    return True

class ConflictoError(Exception):
    pass

class CicloError(Exception):
    def __init__(self, ciclo):
        super().__init__("dependencia circular: " + " -> ".join(ciclo))
        self.ciclo = ciclo

contador = {"llamadas": 0}             # solo para medir la búsqueda (ver los detalles)

def resolver(indice, peticiones):
    ultimo_conflicto = ["no se pudo resolver"]

    def explicar(nombre, requisitos):
        detalle = ", ".join(f"{r} (de {origen})" for r, origen in requisitos)
        return f"no hay ninguna versión de {nombre} que cumpla a la vez: {detalle}"

    def buscar(elegidos, requisitos, pendientes):
        contador["llamadas"] += 1
        if not pendientes:
            return elegidos
        nombre, resto = pendientes[0], pendientes[1:]
        if nombre not in indice:
            ultimo_conflicto[0] = (f"{nombre} no existe en el índice "
                                   f"(lo pide {requisitos[nombre][0][1]})")
            return None
        candidatas = sorted(
            (v for v in indice[nombre]
             if all(cumple(v, r) for r, _ in requisitos[nombre])),
            key=parsear_version, reverse=True)
        if not candidatas:
            ultimo_conflicto[0] = explicar(nombre, requisitos[nombre])
            return None
        for version in candidatas:
            nuevos, cola, valida = dict(requisitos), list(resto), True
            for dep, r in indice[nombre][version].items():
                nuevos[dep] = nuevos.get(dep, ()) + ((r, f"{nombre} {version}"),)
                if dep in elegidos or dep == nombre:
                    actual = elegidos.get(dep, version)
                    if not cumple(actual, r):
                        ultimo_conflicto[0] = explicar(dep, nuevos[dep])
                        valida = False
                        break
                elif dep not in cola:
                    cola.append(dep)
            if valida:
                solucion = buscar(elegidos | {nombre: version}, nuevos, tuple(cola))
                if solucion is not None:
                    return solucion
        return None

    requisitos = {n: ((r, "tu proyecto"),) for n, r in peticiones.items()}
    solucion = buscar({}, requisitos, tuple(peticiones))
    if solucion is None:
        raise ConflictoError(ultimo_conflicto[0])
    return solucion

def orden_instalacion(indice, solucion):
    deps = {n: sorted(d for d in indice[n][v] if d in solucion) for n, v in solucion.items()}
    usuarios = {n: [] for n in solucion}
    for n, ds in deps.items():
        for d in ds:
            usuarios[d].append(n)
    faltan = {n: len(ds) for n, ds in deps.items()}
    listos = [n for n, k in faltan.items() if k == 0]
    heapq.heapify(listos)
    orden = []
    while listos:
        n = heapq.heappop(listos)
        orden.append(n)
        for u in usuarios[n]:
            faltan[u] -= 1
            if faltan[u] == 0:
                heapq.heappush(listos, u)
    if len(orden) == len(solucion):
        return orden
    # Un ciclo: DFS por los que quedan, siguiendo dependencias, hasta repetir uno.
    camino, inicio = [], min(n for n in solucion if faltan[n] > 0)
    while inicio not in camino:
        camino.append(inicio)
        inicio = min(d for d in deps[inicio] if faltan[d] > 0)
    raise CicloError(camino[camino.index(inicio):] + [inicio])

print(comprobar(parsear_version, cumple, resolver, orden_instalacion, ConflictoError, CicloError))  # => todas las pruebas superadas
```

</details>

### Detalles que merece la pena mirar

- **Cada rama tiene su propio estado.** `elegidos | {nombre: version}` y `dict(requisitos)` crean diccionarios nuevos en cada paso, así que volver atrás es simplemente volver de la llamada: no hay nada que deshacer. El precio es copiar O(número de paquetes) por paso, aceptable a esta escala.
- **Las candidatas se recalculan con todos los requisitos.** Cuando le toca a un paquete, sus candidatas ya excluyen lo que piden quienes lo nombraron antes. Así, el caso `http` (la 3.0 descartada por el `<3` de `web 2.1`) no necesita volver atrás. Y cuando un paquete ya elegido recibe un requisito nuevo que no cumple, la rama falla en el acto en lugar de seguir hasta el final.
- **El orden de los pendientes es por primera aparición.** Es una cola, no una pila: los paquetes se deciden más o menos por capas desde las peticiones, que es lo que hace que los requisitos de arriba lleguen antes de decidir lo de abajo.
- **La vuelta atrás cronológica es exponencial.** Con k paquetes de dos versiones que no tienen nada que ver con el conflicto, y un conflicto inevitable al final, la búsqueda prueba todas sus combinaciones antes de rendirse:

```python
def patologico(k):
    indice = {f"p{i}": {"1.0": {}, "2.0": {}} for i in range(k)}
    indice["final"] = {"1.0": {"imposible": ">=5"}}
    indice["imposible"] = {"1.0": {}}
    return indice, {f"p{i}": "*" for i in range(k)} | {"final": "*"}

def llamadas(k):
    contador["llamadas"] = 0
    try:
        resolver(*patologico(k))
    except ConflictoError as error:
        mensaje = str(error)
    return contador["llamadas"], mensaje

print(llamadas(10)[1])  # => no hay ninguna versión de imposible que cumpla a la vez: >=5 (de final 1.0)
print([llamadas(k)[0] for k in (5, 10, 15)])  # => [95, 3071, 98303]
```

Las llamadas son 3 × 2ᵏ − 1: 95 con k = 5, 3 071 con k = 10 y 98 303 con k = 15. Cada `p` que añades dobla el trabajo, aunque el mensaje final es siempre el mismo y no menciona ninguna `p`: el conflicto está entre `final 1.0` e `imposible`, y depende solo de la petición de `final`. Un resolutor con *backjumping* saltaría de `imposible` directamente a la elección de `final` (la única que participa) y, sin más versiones de `final`, se rendiría a la primera; PubGrub aprendería «`final` es incompatible con tu proyecto» y terminaría igual de rápido. Es exactamente la diferencia entre este resolutor y los de pip y uv.
- **El orden de instalación no es la resolución.** Resolver es una búsqueda con vuelta atrás que puede ser exponencial; ordenar es Kahn, lineal. Son dos problemas distintos que las herramientas encadenan, y un ciclo molesta en el segundo, no en el primero.
