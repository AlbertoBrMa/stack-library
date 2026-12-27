# Orden topológico y ciclos

Antes de desplegar tu API hay que instalar dependencias, pasar el linter y los tests, levantar la base de datos, aplicar las migraciones y construir la imagen, y no en cualquier orden: los tests necesitan la base de datos, la imagen necesita que todo lo anterior haya pasado. `make` resuelve el mismo problema con los ficheros de un proyecto en C; `pip` y `uv`, con los paquetes que instalan; Alembic, con las migraciones; Node, con los módulos que importa tu aplicación de React. Todos tienen delante un **grafo de dependencias** y necesitan un orden en el que cada cosa vaya después de lo que necesita. Ese orden se llama **orden topológico**, y solo existe si no hay ciclos.

En este capítulo vas a ver los dos algoritmos clásicos para obtenerlo, el de **Kahn** (por grados de entrada) y el basado en **DFS** (por instantes de salida), cómo detectar un ciclo y señalarlo, cómo agrupar los vértices que forman ciclos entre sí (las **componentes fuertemente conexas**) y qué hace por dentro `graphlib.TopologicalSorter`, el de la biblioteca estándar. Al final verás cómo lo usan `make`, `pip` y los empaquetadores de JavaScript, y por qué cada uno trata los ciclos a su manera.

## Grafos acíclicos y orden topológico

Un **grafo dirigido acíclico** (*directed acyclic graph*, DAG) es un grafo dirigido sin ciclos: sigas las flechas que sigas, nunca vuelves al punto de partida. Un **orden topológico** de un DAG es una lista de todos sus vértices en la que, para cada arista `u → v`, `u` aparece antes que `v`. Si las aristas significan «hay que hacer `u` antes que `v`», el orden topológico es un plan de trabajo válido.

Este es el pipeline de despliegue del capítulo. Cada tarea lista las que necesita hechas antes (sus **predecesoras**), que es como se escriben de forma natural las dependencias:

```python
from collections import deque

tareas = {"instalar": [], "bd": [], "lint": ["instalar"], "tipos": ["instalar"],
          "tests": ["instalar", "bd"], "migrar": ["bd"],
          "imagen": ["lint", "tipos", "tests"], "desplegar": ["imagen", "migrar"]}

def sucesores(deps):
    suc = {t: [] for t in deps}
    for t, previas in deps.items():
        for p in previas:
            suc[p].append(t)              # arista p → t: p va antes que t
    return suc

print(sucesores(tareas)["instalar"])  # => ['lint', 'tipos', 'tests']
```

![Grafo dirigido acíclico de ocho tareas de despliegue, con las flechas de cada tarea a las que dependen de ella, dispuesto en cuatro columnas por nivel. Nivel 0: instalar y bd. Nivel 1: lint, tipos y tests, que dependen de instalar (tests también de bd), y migrar, que depende de bd. Nivel 2: imagen, que depende de lint, tipos y tests. Nivel 3: desplegar, que depende de imagen y de migrar. Cada tarea lleva su duración en minutos: instalar 2, bd 1, lint 1, tipos 3, tests 6, migrar 2, imagen 4, desplegar 1. El camino crítico instalar → tests → imagen → desplegar, de 13 minutos, va destacado.](figures/22-pipeline-dag.svg "El pipeline como DAG, por niveles, con su camino crítico")

¿Por qué hace falta que no haya ciclos? Si `a → b → c → a`, `a` tendría que ir antes que `b`, `b` antes que `c` y `c` antes que `a`: imposible. Lo interesante es la otra dirección: **todo DAG tiene al menos un orden topológico**. La demostración da directamente el algoritmo de Kahn.

1. *Todo DAG con algún vértice tiene un vértice sin predecesores* (una **fuente**). Si no lo tuviera, podrías partir de cualquier vértice y retroceder por una flecha de entrada, y otra, y otra, indefinidamente. Con n vértices, tras n retrocesos habrías visitado n + 1 vértices, así que alguno se repite (es el **principio del palomar**: si metes n + 1 palomas en n agujeros, algún agujero tiene dos), y eso es un ciclo.
2. Pon esa fuente la primera y quítala del grafo. Lo que queda sigue sin ciclos, así que tiene otra fuente; ponla la segunda, y así hasta vaciarlo. Por inducción sobre n, sale un orden en el que ningún vértice aparece antes que una de sus predecesoras.

## El algoritmo de Kahn

Arthur Kahn lo publicó en 1962, en un artículo sobre cómo ordenar redes grandes. Es la demostración anterior convertida en código: guarda para cada vértice cuántas predecesoras le **faltan** (su grado de entrada pendiente), mete en una cola los que no tienen ninguna y, cada vez que sacas uno, descuenta uno a cada sucesor; el que llegue a cero entra en la cola. «Quitar la fuente del grafo» se hace sin tocar el grafo: basta con los contadores.

```python
def kahn(deps):
    suc = sucesores(deps)
    pendientes = {t: len(previas) for t, previas in deps.items()}
    cola = deque(t for t, k in pendientes.items() if k == 0)
    orden = []
    while cola:
        t = cola.popleft()
        orden.append(t)
        for s in suc[t]:
            pendientes[s] -= 1
            if pendientes[s] == 0:
                cola.append(s)
    if len(orden) < len(deps):
        bloqueadas = [t for t, k in pendientes.items() if k > 0]
        raise ValueError(f"hay un ciclo entre: {bloqueadas}")
    return orden

print(kahn(tareas))  # => ['instalar', 'bd', 'lint', 'tipos', 'tests', 'migrar', 'imagen', 'desplegar']
```

El coste es O(n + m) por el mismo recuento que el BFS del capítulo 19: cada vértice entra y sale de la cola una vez y cada arista descuenta un contador una vez. Además, detecta los ciclos gratis: los vértices de un ciclo nunca llegan a cero (cada uno espera al anterior), así que si al vaciarse la cola faltan vértices, hay un ciclo. Lo que no hace es decir **cuál**: `bloqueadas` incluye el ciclo y todo lo que depende de él.

```python
con_ciclo = tareas | {"migrar": ["bd", "tests"], "tests": ["instalar", "migrar"]}
try:
    kahn(con_ciclo)
except ValueError as error:
    print(error)  # => hay un ciclo entre: ['tests', 'migrar', 'imagen', 'desplegar']
```

El ciclo real es `tests ↔ migrar`; `imagen` y `desplegar` solo están atrapados detrás. Para señalar el ciclo exacto hará falta el DFS.

El orden topológico casi nunca es único: `bd` podría ir antes que `instalar`, y `lint` y `tipos` en cualquier orden. Kahn devuelve uno de ellos, que depende del orden en que estén los vértices en el diccionario y del tipo de cola. Si necesitas un orden reproducible (para que dos máquinas construyan igual), cambia la cola por un montículo y saldrá siempre el lexicográficamente menor; es el segundo ejercicio.

## Niveles, paralelismo y camino crítico

Kahn da algo más que una lista. Si en lugar de sacar de uno en uno procesas la cola **por oleadas** (todo lo que está listo ahora, luego todo lo que eso desbloquea…), cada oleada es un conjunto de tareas que pueden ejecutarse **en paralelo**:

```python
def niveles(deps):
    suc = sucesores(deps)
    pendientes = {t: len(previas) for t, previas in deps.items()}
    ola = [t for t, k in pendientes.items() if k == 0]
    olas = []
    while ola:
        olas.append(ola)
        siguiente = []
        for t in ola:
            for s in suc[t]:
                pendientes[s] -= 1
                if pendientes[s] == 0:
                    siguiente.append(s)
        ola = siguiente
    return olas

print(niveles(tareas))  # => [['instalar', 'bd'], ['lint', 'tipos', 'tests', 'migrar'], ['imagen'], ['desplegar']]
```

Con trabajadores de sobra, el pipeline necesita cuatro rondas. Pero las tareas no duran lo mismo, y lo que de verdad importa es el **tiempo total**. Con duraciones, la hora más temprana a la que puede terminar cada tarea es su duración más la hora a la que termina la **última** de sus predecesoras. Si recorres las tareas en orden topológico, cuando llegas a una ya conoces las horas de todas sus predecesoras: es una relajación en una sola pasada (el capítulo 20 lo adelantaba), con `max` en vez de `min`.

```python
minutos = {"instalar": 2, "bd": 1, "lint": 1, "tipos": 3, "tests": 6, "migrar": 2,
           "imagen": 4, "desplegar": 1}

def camino_critico(deps, duracion):
    fin, culpable = {}, {}
    for t in kahn(deps):
        antes = max(deps[t], key=lambda p: fin[p], default=None)
        fin[t] = duracion[t] + (fin[antes] if antes else 0)
        culpable[t] = antes                   # la predecesora que más tarda
    t = max(fin, key=fin.get)
    camino = []
    while t is not None:
        camino.append(t)
        t = culpable[t]
    return fin, camino[::-1]

fin, critico = camino_critico(tareas, minutos)
print(fin["desplegar"], sum(minutos.values()), critico)  # => 13 20 ['instalar', 'tests', 'imagen', 'desplegar']
```

El pipeline dura 13 minutos con paralelismo ilimitado (20 si se ejecutara todo en fila), y los 13 los marca el **camino crítico** `instalar → tests → imagen → desplegar`. Es el método del camino crítico de la gestión de proyectos, y tiene una consecuencia práctica inmediata: acelerar `tipos` o `migrar` no adelanta el despliegue ni un segundo; acelerar los tests, sí. Antes de optimizar un pipeline de CI, calcula su camino crítico.

## Orden topológico con DFS

La segunda forma de obtener el orden usa los instantes de salida del DFS (capítulo 19). La propiedad clave: *en un DAG, para toda arista `u → v`, `v` termina antes que `u`*. Mira qué puede pasar cuando el DFS, estando en `u`, examina la arista `u → v`:

- `v` no se ha visitado: el DFS entra en `v` y lo termina entero antes de volver a `u`. `v` sale antes.
- `v` ya ha terminado: obviamente, salió antes que `u`.
- `v` ha entrado pero **no ha terminado**: `v` está en la pila de llamadas, por debajo de `u`, así que hay un camino `v → … → u`, y con la arista `u → v` eso es un **ciclo**. En un DAG no puede ocurrir.

Así que la lista de vértices por instante de salida **decreciente** es un orden topológico. Para distinguir los tres casos se usan tres colores: **blanco** (sin visitar), **gris** (en la pila: ha entrado y no ha salido) y **negro** (terminado). Encontrar un vecino gris es encontrar un ciclo, y como los grises son exactamente el camino actual, el ciclo se lee en la pila.

```python
BLANCO, GRIS, NEGRO = 0, 1, 2

class CicloEncontrado(Exception):
    def __init__(self, ciclo):
        super().__init__(" → ".join(ciclo))
        self.ciclo = ciclo

def orden_dfs(deps):
    suc = sucesores(deps)
    color = dict.fromkeys(suc, BLANCO)
    salida, camino = [], []

    def visitar(u):
        color[u] = GRIS
        camino.append(u)
        for v in suc[u]:
            if color[v] == GRIS:
                raise CicloEncontrado(camino[camino.index(v):] + [v])
            if color[v] == BLANCO:
                visitar(v)
        camino.pop()
        color[u] = NEGRO
        salida.append(u)

    for u in suc:
        if color[u] == BLANCO:
            visitar(u)
    return salida[::-1]

print(orden_dfs(tareas))  # => ['bd', 'migrar', 'instalar', 'tests', 'tipos', 'lint', 'imagen', 'desplegar']
try:
    orden_dfs(con_ciclo)
except CicloEncontrado as error:
    print(error)  # => tests → migrar → tests
```

Otro orden válido (fíjate en que `migrar` sale pronto: no depende de nada más que `bd`) y, con el grafo roto, el ciclo exacto, listo para un mensaje de error útil: «dependencia circular: tests → migrar → tests». El coste también es O(n + m). Para grafos grandes, la recursión tiene el límite de unos 1 000 niveles que viste en el capítulo 19; la versión con pila de iteradores de aquel capítulo se adapta sin más.

¿Kahn o DFS? Kahn es iterativo por naturaleza, da los niveles y se presta a ejecutar en paralelo; el DFS da el ciclo exacto y es la base de las componentes fuertemente conexas. `graphlib` usa los dos, como verás.

![El pipeline roto, en el que tests depende de migrar y migrar de tests, con los colores del DFS en el momento de encontrar el ciclo. En negro (terminados): lint, imagen, desplegar y tipos. En gris (en la pila): instalar, tests y migrar. En blanco (sin visitar): bd. Las aristas por las que ha bajado el DFS van destacadas: instalar → lint → imagen → desplegar, instalar → tipos, instalar → tests y tests → migrar. La arista migrar → tests, que llega a un vértice gris, va resaltada en otro color: cierra el ciclo tests → migrar → tests. Al lado, la pila del camino actual, de abajo arriba: instalar, tests, migrar.](figures/22-dfs-colors.svg "Una arista hacia un vértice gris cierra un ciclo")

## graphlib.TopologicalSorter

Desde Python 3.9, la biblioteca estándar trae `graphlib.TopologicalSorter`. Recibe el grafo como el diccionario de este capítulo, **de cada vértice a sus predecesores**:

```python
from graphlib import CycleError, TopologicalSorter

print(list(TopologicalSorter(tareas).static_order()))  # => ['instalar', 'bd', 'lint', 'tipos', 'tests', 'migrar', 'imagen', 'desplegar']
```

Por dentro (Lib/graphlib.py, igual en 3.14 y 3.15 salvo comentarios) es el algoritmo de Kahn: cada vértice lleva un contador `npredecessors` y una lista de sucesores, y `static_order` va pidiendo los listos y marcándolos como hechos. La parte interesante es que expone esos dos pasos por separado, para ejecutar en paralelo de verdad:

- `prepare()` cierra el grafo y comprueba que no tenga ciclos.
- `get_ready()` devuelve todos los vértices cuyas predecesoras están hechas.
- `done(*vertices)` los marca como terminados, y eso desbloquea a sus sucesores para la siguiente llamada a `get_ready()`.
- `is_active()` dice si queda algo por hacer.

Con eso, un ejecutor de tareas en paralelo cabe en unas líneas: lanza todo lo listo, y en cuanto termina **cualquier** tarea (no hace falta esperar a la oleada entera) la marca y lanza lo que se haya desbloqueado.

```python
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

def ejecutar(deps, trabajo, hilos=4):
    ts = TopologicalSorter(deps)
    ts.prepare()
    hechas = []
    with ThreadPoolExecutor(hilos) as pool:
        en_marcha = {}
        while ts.is_active():
            for t in ts.get_ready():
                en_marcha[pool.submit(trabajo, t)] = t
            listas, _ = wait(en_marcha, return_when=FIRST_COMPLETED)
            for futuro in listas:
                t = en_marcha.pop(futuro)
                futuro.result()                    # propaga la excepción si falló
                hechas.append(t)
                ts.done(t)
    return hechas

hechas = ejecutar(tareas, lambda t: t.upper())
posicion = {t: i for i, t in enumerate(hechas)}
print(len(hechas), all(posicion[p] < posicion[t] for t in tareas for p in tareas[t]))  # => 8 True
```

El orden exacto en que terminan las tareas depende de los hilos, así que la prueba comprueba la propiedad que importa: cada tarea terminó después de todas sus predecesoras. Si hay un ciclo, `prepare()` lanza `CycleError`, una subclase de `ValueError` cuyo segundo argumento es **un** ciclo concreto, con el primer y el último vértice repetidos:

```python
try:
    TopologicalSorter(con_ciclo).prepare()
except CycleError as error:
    print(error.args[1])  # => ['tests', 'migrar', 'tests']
```

Es el mismo ciclo que encontró tu DFS, y en el mismo sentido: cada vértice es predecesor inmediato del siguiente (`tests` va antes que `migrar`, que va antes que `tests`). Para encontrarlo, `_find_cycle` hace un DFS **iterativo** con la técnica de la pila de iteradores del capítulo 19 y un diccionario `node2stacki` con la posición de cada vértice en el camino actual: un vecino que está en ese diccionario es un vértice gris. En 3.15 el fichero trae una nota nueva, «On Finding Cycles», que explica la decisión: lo ideal sería mostrar todas las componentes fuertemente conexas, «pero es mucho trabajo», y un ciclo concreto da casi todo el beneficio; y DFS en lugar de BFS porque solo necesita guardar el camino actual.

## Componentes fuertemente conexas

Cuando un grafo tiene ciclos, a veces no basta con saber que existen: quieres ver todos los grupos de vértices enredados entre sí. En un grafo dirigido, dos vértices son **fuertemente conexos** si hay camino del primero al segundo **y** del segundo al primero. Eso parte los vértices en **componentes fuertemente conexas** (SCC, por sus siglas en inglés): dentro de una, todos se alcanzan mutuamente; un vértice que no está en ningún ciclo forma una componente él solo.

Lo útil es lo que queda al contraer cada componente a un único vértice: el **grafo de componentes**, que siempre es un DAG (si dos componentes se alcanzaran en los dos sentidos, serían la misma). Así que cualquier grafo dirigido es «un DAG de nudos»: ordena los nudos topológicamente y tendrás el mejor orden posible, con los ciclos encapsulados.

El algoritmo de **Kosaraju** (que publicó Micha Sharir en 1981 y se atribuye a Kosaraju por un trabajo de 1978 sin publicar) las encuentra con dos DFS:

1. Un DFS sobre el grafo apuntando los vértices por orden de **salida**.
2. Invierte todas las aristas. Recorre los vértices por salida **decreciente** y lanza desde cada uno que no tenga componente un DFS sobre el grafo invertido: lo que alcance es su componente.

¿Por qué funciona? El vértice que sale el último pertenece a una componente **fuente** del grafo de componentes: ninguna otra componente tiene aristas hacia ella. Es el argumento de los instantes de salida de la sección anterior, aplicado a las componentes: si otra componente tuviera una arista hacia la del último vértice, alguno de sus vértices habría salido todavía más tarde. En el grafo invertido, esa componente se convierte en un **sumidero**: el DFS desde ella no puede escaparse a otras componentes, así que visita exactamente la suya. Al quitarla, el siguiente vértice por salida decreciente está en la siguiente fuente, y así.

```python
def kosaraju(suc):
    visto, salida = set(), []

    def dfs_salida(u):
        visto.add(u)
        for v in suc[u]:
            if v not in visto:
                dfs_salida(v)
        salida.append(u)

    for u in suc:
        if u not in visto:
            dfs_salida(u)
    invertido = {u: [] for u in suc}
    for u in suc:
        for v in suc[u]:
            invertido[v].append(u)
    componente = {}

    def dfs_marcar(u, raiz):
        componente[u] = raiz
        for v in invertido[u]:
            if v not in componente:
                dfs_marcar(v, raiz)

    for u in reversed(salida):
        if u not in componente:
            dfs_marcar(u, u)
    grupos = {}
    for u, raiz in componente.items():
        grupos.setdefault(raiz, []).append(u)
    return list(grupos.values())
```

Dos DFS y una inversión: O(n + m). El algoritmo de **Tarjan** (1972) consigue lo mismo con un solo DFS, guardando para cada vértice el instante de entrada más antiguo que alcanza desde su subárbol (su *low-link*); es el que suelen implementar las bibliotecas, pero Kosaraju se entiende mejor.

### Imports circulares en tu proyecto

Un uso directo: encontrar los **imports circulares** de un proyecto de Python, que dan los errores de «módulo parcialmente inicializado» del capítulo 17 de *Python por dentro*. El módulo `ast` analiza el código sin ejecutarlo; de cada `import x` y `from x import y` sale una arista. Aquí las fuentes están en un diccionario para no tocar el disco:

```python
import ast

fuentes = {
    "app": "from rutas import router\nimport config",
    "rutas": "from servicios import crear_pedido\nfrom modelos import Pedido",
    "servicios": "from modelos import Pedido\nfrom notificar import avisar",
    "modelos": "import config\nfrom servicios import validar",
    "notificar": "from servicios import plantilla",
    "config": "",
}

def grafo_imports(fuentes):
    suc = {m: [] for m in fuentes}
    for modulo, codigo in fuentes.items():
        for nodo in ast.walk(ast.parse(codigo)):
            if isinstance(nodo, ast.Import):
                nombres = [alias.name for alias in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                nombres = [nodo.module]
            else:
                continue
            suc[modulo] += [n for n in nombres if n in fuentes]
    return suc

nudos = [sorted(c) for c in kosaraju(grafo_imports(fuentes)) if len(c) > 1]
print(nudos)  # => [['modelos', 'notificar', 'servicios']]
```

Un solo nudo con tres módulos: `servicios` importa `modelos` y `notificar`, y los dos importan `servicios`. Un DFS que se para en el primer ciclo te habría dado `servicios → modelos → servicios` y te habrías puesto a arreglarlo sin saber que `notificar` también está metido. La solución típica es la de siempre: sacar lo que comparten (`validar`, `plantilla`) a un módulo del que dependan los tres sin que él dependa de ninguno, o importar dentro de la función que lo usa. Con este análisis en CI puedes impedir que aparezcan nudos nuevos.

![Grafo dirigido de los imports de seis módulos: app importa rutas y config; rutas importa servicios y modelos; servicios importa modelos y notificar; modelos importa config y servicios; notificar importa servicios. Los tres módulos servicios, modelos y notificar están rodeados por un recuadro destacado: forman una componente fuertemente conexa, con las aristas servicios → modelos, modelos → servicios, servicios → notificar y notificar → servicios. app, rutas y config son componentes de un solo módulo. Debajo, el grafo de componentes, que es un DAG: app → rutas → el nudo {servicios, modelos, notificar} → config, y además app → config.](figures/22-import-scc.svg "Un nudo de imports circulares y el DAG de componentes")

## Cómo lo usan las herramientas

**make.** Un `Makefile` es un grafo: cada regla dice que un objetivo depende de unos prerrequisitos. GNU Make construye un objetivo haciendo un DFS: primero procesa (recursivamente) cada prerrequisito, en orden, y luego el objetivo; es un recorrido en **postorden**, que es un orden topológico. Además, solo rehace un objetivo si alguno de sus prerrequisitos es más reciente que él (compara las fechas de modificación de los ficheros). Con un `Makefile` en el que `app` depende de `main.o` y `util.o`, y estos de sus `.c` y de `util.h`, GNU Make 4.4.1 ejecuta, en un directorio vacío:

```text
crear main.c
crear util.h
compilar main.o
crear util.c
compilar util.o
enlazar app
```

¿Y si hay un ciclo? No falla: lo detecta con la técnica de los grises (un objetivo que se está construyendo y vuelve a aparecer), **descarta** la arista que lo cierra, avisa y sigue. Con `a: b`, `b: c` y `c: a`, `make a` dice:

```text
make: Circular c <- a dependency dropped.
c
b
a
```

Con `-j`, Make lanza en paralelo los prerrequisitos que no dependen entre sí, con la misma idea que el ejecutor con `graphlib` de antes.

**pip.** Instalar tiene dos fases. La primera, elegir **qué versión** de cada paquete, es un problema de búsqueda con vuelta atrás que es el tema del proyecto del capítulo 23. La segunda, decidir **en qué orden** instalar los paquetes elegidos, es un orden topológico: en el código de pip 26.3, `get_installation_order` explica en su documentación que crea «una ordenación topológica del grafo de dependencias, dando más peso a los paquetes con menos dependencias o ninguna, y rompiendo los ciclos del grafo en puntos arbitrarios». Sí: los paquetes de Python **pueden** tener dependencias circulares, y pip no se niega, porque instalar un paquete casi siempre es copiar ficheros, y el ciclo solo molesta si alguno ejecuta código del otro al instalarse. La función auxiliar, `get_topological_weights`, hace primero lo de Kahn (quita las hojas una y otra vez, dándoles el peso más alto) y, con lo que queda (lo que está en ciclos o depende de ellos), un DFS que ignora las aristas que vuelven a un vértice del camino actual, limitado a 5 visitas por vértice porque, dice un comentario, el recorrido es exponencial en grafos patológicos.

**Los módulos de JavaScript.** Node y los empaquetadores como webpack construyen el **grafo de módulos** desde el punto de entrada siguiendo los `import`. La especificación de los módulos ECMAScript define la evaluación como un DFS en postorden: cada módulo se ejecuta después de los que importa, en el orden de sus `import` (capítulo 10 de *JavaScript por dentro*). Los ciclos están permitidos, con la misma técnica de los grises: un módulo que se está evaluando no se vuelve a evaluar, y el que lo importa ve sus exportaciones aún sin inicializar. Es lo que hace el empaquetador del proyecto del capítulo 24 de aquel libro, que además rechaza los ciclos con un mensaje que los nombra, como tu `CicloEncontrado`. Python hace lo mismo al importar (registra el módulo en `sys.modules` antes de ejecutarlo), y de ahí sus módulos parcialmente inicializados.

**Migraciones y CI.** Las revisiones de Alembic forman un grafo por su `down_revision` (capítulo 22 de *SQLAlchemy y Pydantic*); aplicar las migraciones es recorrerlo en orden topológico, y «hay dos cabezas» significa que el DAG tiene dos sumideros. Los *jobs* de GitHub Actions con `needs:` forman un DAG: cada *job* arranca cuando han terminado todos los que lista. En todos los casos, el algoritmo es alguno de los de este capítulo.

## Resumen

- Un **DAG** es un grafo dirigido sin ciclos. Un **orden topológico** pone cada vértice después de sus predecesores; existe **si y solo si** no hay ciclos, y casi nunca es único.
- **Kahn**: contadores de predecesores pendientes y una cola de vértices sin pendientes. O(n + m). Si faltan vértices al final, hay un ciclo (pero no dice cuál).
- Procesar Kahn por **oleadas** da los niveles de paralelismo; recorrer en orden topológico con duraciones da el **camino crítico**, lo único que merece la pena acelerar.
- **DFS**: el orden de salida decreciente es topológico. Con tres colores, una arista hacia un vértice **gris** delata un ciclo, que se lee en la pila.
- `graphlib.TopologicalSorter` es Kahn con `get_ready`/`done` para ejecutar en paralelo; `prepare` busca un ciclo con un DFS iterativo y lo devuelve en `CycleError.args[1]`.
- Las **componentes fuertemente conexas** agrupan los vértices que se alcanzan mutuamente; contraídas, forman un DAG. **Kosaraju**: dos DFS, uno sobre el grafo invertido. Sirven para encontrar todos los módulos de un nudo de imports.
- `make` construye en postorden y descarta los ciclos con un aviso; pip instala en un orden topológico que rompe los ciclos en puntos arbitrarios; los módulos ECMAScript se evalúan en postorden y admiten ciclos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cuántos órdenes topológicos distintos tiene el pipeline del capítulo? Cuéntalos por fuerza bruta. ¿Cuándo tiene un DAG un único orden topológico?</summary>

Con ocho tareas hay 8! = 40 320 permutaciones; basta con filtrar las que respetan todas las aristas:

```python
from itertools import permutations

def es_topologico(orden, deps):
    pos = {t: i for i, t in enumerate(orden)}
    return all(pos[p] < pos[t] for t in deps for p in deps[t])

validos = sum(es_topologico(p, tareas) for p in permutations(tareas))
print(validos)  # => 88
```

88 planes válidos. La fuerza bruta solo sirve para grafos diminutos (contar órdenes topológicos es, en general, un problema muy difícil), pero confirma que el orden casi nunca es único.

Un DAG tiene un **único** orden topológico si y solo si en cada paso de Kahn hay exactamente un vértice listo, es decir, si existe un camino que pasa por todos los vértices y cada par de vértices consecutivos del orden está unido por una arista. Si en algún momento hay dos listos a la vez, `a` y `b`, ninguno depende del otro (directa o indirectamente) y se pueden intercambiar.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres que tu herramienta de build produzca siempre el mismo orden, sin depender de cómo se escribió el diccionario: entre las tareas listas, la primera alfabéticamente. Modifica Kahn.</summary>

Cambia la cola por un montículo (capítulo 15): en cada paso sale la menor de las tareas listas.

```python
import heapq

def kahn_alfabetico(deps):
    suc = sucesores(deps)
    pendientes = {t: len(previas) for t, previas in deps.items()}
    listas = [t for t, k in pendientes.items() if k == 0]
    heapq.heapify(listas)
    orden = []
    while listas:
        t = heapq.heappop(listas)
        orden.append(t)
        for s in suc[t]:
            pendientes[s] -= 1
            if pendientes[s] == 0:
                heapq.heappush(listas, s)
    return orden

desordenado = dict(reversed(list(tareas.items())))
print(kahn_alfabetico(tareas) == kahn_alfabetico(desordenado))  # => True
print(kahn_alfabetico(tareas))  # => ['bd', 'instalar', 'lint', 'migrar', 'tests', 'tipos', 'imagen', 'desplegar']
```

El resultado es el orden topológico **lexicográficamente menor**, y no depende del orden de inserción. El coste sube a O(n log n + m) por el montículo. Es importante para los builds reproducibles: si dos máquinas generan los artefactos en distinto orden, los ficheros resultantes pueden diferir (marcas de tiempo, orden de entradas en un archivo comprimido) aunque el contenido sea el mismo.
</details>

<details class="ej" markdown="1">
<summary>3. Tras fusionar dos ramas, el directorio de migraciones de tu proyecto tiene estas revisiones (cada una con sus <code>down_revision</code>): <code>{"a1": [], "b2": ["a1"], "c3": ["b2"], "d4": ["b2"], "e5": ["c3"]}</code>. Escribe una comprobación para CI que diga cuáles son las cabezas, falle si hay más de una y detecte un ciclo si alguien edita mal un fichero.</summary>

Las revisiones con sus `down_revision` son el mismo diccionario «vértice → predecesores» del capítulo. Una **cabeza** es una revisión de la que no depende ninguna (un sumidero del DAG). Y `graphlib` detecta los ciclos:

```python
def comprobar_migraciones(revisiones):
    try:
        TopologicalSorter(revisiones).prepare()
    except CycleError as error:
        return "ciclo: " + " → ".join(error.args[1])
    con_hijas = {p for previas in revisiones.values() for p in previas}
    cabezas = sorted(r for r in revisiones if r not in con_hijas)
    return "ok" if len(cabezas) == 1 else f"varias cabezas: {cabezas}"

revisiones = {"a1": [], "b2": ["a1"], "c3": ["b2"], "d4": ["b2"], "e5": ["c3"]}
print(comprobar_migraciones(revisiones))  # => varias cabezas: ['d4', 'e5']
print(comprobar_migraciones(revisiones | {"f6": ["d4", "e5"]}))  # => ok
print(comprobar_migraciones(revisiones | {"a1": ["e5"]}))  # => ciclo: a1 → b2 → c3 → e5 → a1
```

Con dos cabezas, `d4` y `e5`, `upgrade head` sería ambiguo; la solución es una revisión de *merge* con dos `down_revision` (`alembic merge`), que es la `f6` de la segunda prueba. La tercera simula un `down_revision` mal editado que cierra un ciclo, y el mensaje lo nombra entero. Una comprobación así en CI evita descubrir el problema al desplegar.
</details>
