# Quién libera la memoria

En C liberas la memoria a mano con `free`. En Python nunca lo haces, y aun así la memoria se libera. Este capítulo explica los dos mecanismos que lo consiguen: el **conteo de referencias**, que hace casi todo el trabajo, y el **recolector de ciclos**, que limpia lo que el primero no puede.

## Conteo de referencias

Recuerda que cada objeto lleva en su cabecera un contador, `ob_refcnt`. La regla es sencilla:

- Cuando algo empieza a apuntar al objeto (un nombre, una posición de una lista, un atributo, un argumento…), el contador **sube**. (Salvo cuando el intérprete puede demostrar que no hace falta, como verás ahora.)
- Cuando deja de apuntar, el contador **baja**.
- Cuando llega a **cero**, el objeto se destruye **inmediatamente**: se liberan sus referencias a otros objetos (lo que puede provocar más destrucciones en cadena) y su memoria vuelve a pymalloc.

Puedes ver el contador con `sys.getrefcount`, pero el número absoluto engaña. Tradicionalmente salía uno más alto de lo esperado, porque pasar el objeto como argumento añadía una referencia temporal. Desde la 3.14 ni siquiera eso es fijo: el intérprete **toma prestadas** referencias cuando puede demostrar que es seguro (el `LOAD_FAST_BORROW` del capítulo 1), sin tocar el contador. En mis pruebas con 3.14 y 3.15, `sys.getrefcount` de una lista recién creada da 2 a nivel de módulo, pero **1** dentro de una función. Las notas de la 3.14 lo advierten: los valores pueden ser distintos de los de versiones anteriores. Por eso es mejor mirar **diferencias**:

```python
import sys

datos = []
base = sys.getrefcount(datos)

otro_nombre = datos
contenedor = [datos, datos]
print(sys.getrefcount(datos) - base)  # => 3

del otro_nombre
contenedor.clear()
print(sys.getrefcount(datos) - base)  # => 0
```

## La destrucción es inmediata (y eso es útil)

Como el objeto muere en el instante en que su contador llega a cero, CPython es muy predecible. Puedes verlo con `__del__`, el método que se llama justo antes de destruir un objeto:

```python
class Recurso:
    def __init__(self, nombre):
        self.nombre = nombre
    def __del__(self):
        print(f"liberando {self.nombre}")

def usa():
    r = Recurso("temporal")
    print("dentro de la función")

usa()
print("después")
```

Salida:

```text
dentro de la función
liberando temporal
después
```

Al terminar `usa()`, su marco se descarta, `r` suelta la referencia, el contador llega a cero y se libera en ese momento, antes del siguiente `print`.

Ahora bien: **no confíes en `__del__` para cerrar recursos** (ficheros, conexiones, locks). Que la destrucción sea inmediata es un detalle de CPython; en PyPy no lo es. Y en cuanto hay ciclos (lo vemos ahora), deja de ser inmediata. Para recursos, usa `with` (capítulo 15).

## El problema: los ciclos

El conteo de referencias tiene un punto ciego. Mira esto:

```python
class Nodo:
    def __init__(self):
        self.otro = None

a = Nodo()
b = Nodo()
a.otro = b
b.otro = a
del a, b
```

Después del `del`, ningún nombre apunta a los nodos, así que deberían morir. Pero `a` apunta a `b` y `b` apunta a `a`: los dos contadores siguen en 1. Nunca llegan a cero. Si solo existiera el conteo de referencias, esta memoria se perdería para siempre.

Los ciclos son más frecuentes de lo que parece:

- Un árbol donde cada hijo guarda una referencia a su padre.
- Un objeto que se guarda a sí mismo en una lista suya.
- Una excepción capturada que guardas en una variable local: la excepción tiene el *traceback*, el traceback tiene el marco, y el marco tiene la variable que apunta a la excepción. Por eso Python borra automáticamente la variable al salir de un `except ... as e:`.

## El recolector de ciclos

Para eso existe el módulo `gc` y su **recolector de ciclos**. No sustituye al conteo de referencias: lo complementa. Solo vigila objetos **contenedores** (los que pueden apuntar a otros: listas, diccionarios, instancias de clases…); un entero o una cadena no pueden formar ciclos y no se rastrean.

La idea del algoritmo, simplificada:

1. Toma un grupo de objetos contenedores.
2. Para cada uno, copia su contador de referencias.
3. Recorre las referencias **entre objetos del grupo** y resta 1 a la copia del destino por cada una.
4. Lo que quede con la copia por encima de cero tiene referencias desde **fuera** del grupo: está vivo, y también todo lo que alcanza.
5. El resto solo se referencia a sí mismo: es basura en ciclo. Se libera.

```python
import gc

class Nodo:
    def __init__(self):
        self.otro = None

gc.collect()  # partimos de cero

a, b = Nodo(), Nodo()
a.otro, b.otro = b, a
del a, b

encontrados = gc.collect()
print(encontrados >= 2)  # => True
```

`gc.collect()` fuerza una recolección y devuelve cuántos objetos inalcanzables encontró.

## Generaciones: por qué no cuesta tanto

Recorrer todos los objetos del programa cada poco sería carísimo. El recolector se apoya en una observación empírica: **la mayoría de los objetos mueren jóvenes** (variables temporales, resultados intermedios…). Los que sobreviven un rato suelen vivir mucho (configuración, cachés, módulos).

Así que divide los objetos en tres **generaciones** (0, 1 y 2). Los nuevos entran en la 0, que se revisa a menudo; los que sobreviven a una revisión pasan a la siguiente, que se revisa con menos frecuencia. Los umbrales se consultan así:

```python
import gc

print(gc.get_threshold())  # => (2000, 10, 10)
```

Se leen así: la generación 0 se revisa cuando el número de contenedores creados menos los destruidos desde la última revisión supera 2000; la 1, cada 10 revisiones de la 0; y la 2 (la completa, la cara), cada 10 de la 1, y solo si los objetos pendientes de revisar son al menos un 25 % de los que ya viven en ella, para que un programa con muchos objetos longevos no pague recorridos completos constantes.

### Una historia de versiones que conviene conocer

El recolector es un buen ejemplo de "detalle de implementación que cambia":

- La 3.14.0 trajo un **recolector incremental**, con solo dos generaciones (joven y vieja), que revisaba la vieja a trozos para recortar las pausas largas en un orden de magnitud. En él, `gc.collect(1)` hacía "un incremento" en lugar de revisar la generación 1.
- Por informes de **mucha más presión de memoria en producción**, se revirtió: desde la **3.14.5**, y en la 3.15, vuelve el recolector generacional de la 3.13.

Así que, si ves comportamientos de memoria distintos entre un servicio en 3.14.2 y otro en 3.14.6, no es tu imaginación. Y si alguna vez lees que "Python tiene un GC incremental", comprueba de qué versión habla.

!!! nota "Free-threaded"
    En la compilación sin GIL, el recolector no es generacional: cada recolección detiene todos los hilos y revisa todos los objetos contenedores. Lo verás en el capítulo 20.

## El recolector en producción

En la mayoría de servicios no necesitas tocar nada del recolector. Pero hay cuatro herramientas que conviene conocer para cuando sí.

### Medir las pausas: `gc.callbacks`

Antes de cambiar nada, mide. `gc.callbacks` es una lista de funciones a las que CPython llama al empezar (`"start"`) y al terminar (`"stop"`) cada recolección, con información sobre la generación y lo recogido:

```python
import gc
import time

pausas = []

def medir(fase, info):
    if fase == "start":
        medir.inicio = time.perf_counter()
    else:
        pausas.append((info["generation"], time.perf_counter() - medir.inicio))

gc.callbacks.append(medir)
gc.collect()
gc.callbacks.remove(medir)
print(pausas[-1][0])  # => 2
```

En un servicio real, enviarías esas duraciones a tus métricas. Si las recolecciones de la generación 2 tardan cientos de milisegundos, tienes un problema de latencia; si tardan microsegundos, olvídate del GC y busca en otro sitio.

### `gc.freeze()` y los workers con `fork`

Gunicorn con `--preload` (o cualquier servidor que cargue la aplicación y luego haga `fork` para crear los workers) se apoya en el *copy-on-write*: los workers comparten la memoria del proceso padre hasta que alguien escribe en ella. El recolector rompe eso: cuando recorre la generación 2, **escribe** en la cabecera de cada objeto (para sus cálculos), y el sistema tiene que copiar página tras página a cada worker.

`gc.freeze()` (3.7+) mueve todos los objetos que existen en ese momento a una generación permanente que el recolector ignora. Llamado en el padre justo antes del `fork`, después de importar todo, evita esas copias:

```python
import gc

gc.freeze()
print(gc.get_freeze_count() > 0)  # => True
gc.unfreeze()
```

En Gunicorn se suele poner en el *hook* `pre_fork` o al final del módulo que se precarga. Este mismo problema llevó a Instagram a desactivar el recolector en sus servidores (y de ahí salió `gc.freeze()`), y es uno de los motivos de los inmortales del capítulo 2.

### Desactivar o ajustar

Puedes desactivarlo con `gc.disable()`. Algunas empresas lo hacen en servicios muy concretos para evitar pausas, asumiendo que el código no crea ciclos o reiniciando procesos a menudo. Un término medio es subir el primer umbral (`gc.set_threshold(10_000, 10, 10)`) para que las revisiones sean menos frecuentes. Las dos son optimizaciones avanzadas; no las hagas sin las mediciones del apartado anterior.

### Excepciones guardadas que retienen memoria

Una excepción guarda su *traceback*, el *traceback* guarda los marcos, y los marcos guardan **todas sus variables locales**. Si guardas excepciones en una lista (para un informe de errores, un reintento, un log en memoria), mantienes vivos todos los datos que había en esas funciones:

```python
errores = []

def procesa(datos):
    grande = [0] * 1_000_000
    try:
        datos["falta"]
    except KeyError as e:
        errores.append(e)

procesa({})
marco = errores[0].__traceback__.tb_frame
print("grande" in marco.f_locals)  # => True
```

La lista de un millón de elementos sigue viva mientras `errores` exista. Si solo necesitas el texto, guarda `traceback.format_exc()` o `repr(e)`; si necesitas la excepción, quítale el *traceback* con `e.with_traceback(None)`.

## Referencias débiles

A veces quieres apuntar a un objeto **sin mantenerlo vivo**. El caso típico es una caché: quieres recordar objetos mientras alguien los use, pero no ser tú quien impida que se liberen. Para eso existen las **referencias débiles**, en el módulo `weakref`: no suben el contador.

```python
import weakref

class Imagen:
    def __init__(self, nombre):
        self.nombre = nombre

img = Imagen("logo.png")
debil = weakref.ref(img)
print(debil().nombre)  # => logo.png

del img
print(debil())  # => None
```

Para llamar a la referencia débil la invocas como función: devuelve el objeto si sigue vivo, o `None` si ya murió.

`weakref.WeakValueDictionary` es un diccionario cuyas entradas desaparecen solas cuando el valor muere. Es perfecto para cachés de objetos:

```python
import weakref

class Usuario:
    def __init__(self, uid):
        self.uid = uid

cache = weakref.WeakValueDictionary()
u = Usuario(1)
cache[1] = u
print(len(cache))  # => 1
del u
print(len(cache))  # => 0
```

También son la forma correcta de romper ciclos padre-hijo: el hijo guarda una referencia **débil** al padre, así el ciclo no existe.

### `weakref.finalize`: la alternativa a `__del__`

Si de verdad necesitas una red de seguridad que libere algo cuando un objeto muera (un fichero temporal, un recurso de una librería en C), `weakref.finalize` es mejor que `__del__`: registra una función que se llama cuando el objeto muere **o** al salir del programa, lo que ocurra antes, y nunca más de una vez. Como la función no recibe el objeto (solo los argumentos que le das), no puede "resucitarlo" ni crear ciclos con él.

```python
import weakref

class Temporal:
    pass

def borrar(ruta):
    print(f"borrando {ruta}")

t = Temporal()
fin = weakref.finalize(t, borrar, "/tmp/informe.csv")
print(fin.alive)  # => True
del t  # imprime "borrando /tmp/informe.csv"
print(fin.alive)  # => False
```

Sigue sin sustituir a `with`: es la red, no el mecanismo principal. Pero si escribes una clase que envuelve un recurso, el patrón habitual es `with` para el uso normal y `finalize` por si alguien se olvida.

## Fugas de memoria en Python

Si hay recolector, ¿puede haber fugas? Sí, pero casi nunca son "memoria perdida": son **objetos que sigues referenciando sin darte cuenta**. Las causas típicas:

- Una caché o un diccionario global que solo crece (`cache[clave] = resultado` sin límite ni caducidad).
- `functools.cache`, o `lru_cache(maxsize=None)`, en una función que recibe muchos argumentos distintos: no tienen límite. (Ojo: `@lru_cache` a secas **sí** tiene límite, 128 entradas por defecto.) Y `lru_cache` sobre un **método** guarda `self` en sus claves y mantiene vivas las instancias; lo verás en el capítulo 11.
- Listas de *listeners* o *callbacks* a las que añades y nunca quitas.
- Variables de clase mutables que acumulan datos de todas las instancias.
- Excepciones guardadas con su *traceback*, como viste en el apartado anterior.

```python
from functools import cache, lru_cache

@lru_cache  # sin argumentos: límite por defecto de 128
def total_con_iva(centimos):
    return centimos * 121 // 100

@cache  # sin límite: crece con cada argumento distinto
def total_con_iva_sin_limite(centimos):
    return centimos * 121 // 100

for c in range(5000):
    total_con_iva(c)
    total_con_iva_sin_limite(c)
print(total_con_iva.cache_info().currsize)  # => 128
print(total_con_iva_sin_limite.cache_info().currsize)  # => 5000
```

(Los importes van en céntimos enteros, como viste en el capítulo 5. El `// 100` trunca; en un caso real, el redondeo lo decide el negocio.)

Para encontrar fugas, la herramienta es `tracemalloc` comparando *snapshots* (capítulo 6). Y si quieres saber quién mantiene vivo a un objeto, `gc.get_referrers(obj)` te devuelve los objetos que lo referencian.

## Resumen

- El conteo de referencias libera cada objeto en el instante en que nadie lo referencia.
- Los ciclos de referencias no llegan nunca a cero; los recoge el recolector de `gc`.
- `sys.getrefcount` da valores orientativos: desde la 3.14, el intérprete toma prestadas referencias sin tocar el contador. Mira diferencias.
- El recolector usa generaciones: revisa mucho lo nuevo y poco lo viejo. El incremental de la 3.14.0–3.14.4 se revirtió; la 3.14.5+ y la 3.15 usan el generacional.
- En producción: mide las pausas con `gc.callbacks`, usa `gc.freeze()` antes de hacer `fork` de los workers y no guardes excepciones con su *traceback*.
- `weakref` permite apuntar a algo sin mantenerlo vivo: útil para cachés y para romper ciclos. `weakref.finalize` es la red de seguridad correcta, no `__del__`.
- Las "fugas" en Python suelen ser referencias que olvidaste que tenías, como cachés sin límite (`@cache`, no `@lru_cache`, que limita a 128 por defecto).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué es mala idea cerrar una conexión a base de datos en <code>__del__</code>?</summary>

Porque no controlas cuándo se llama: si el objeto está en un ciclo, se llamará cuando pase el recolector, que puede ser mucho después; en otros intérpretes, no hay garantía de que se llame pronto; y al cerrar el programa puede que no se llame nunca. Las conexiones se cierran explícitamente o con un gestor de contexto (`with`).
</details>

<details class="ej" markdown="1">
<summary>2. Tienes un árbol de categorías donde cada hija guarda <code>self.padre</code>. ¿Cómo evitas el ciclo?</summary>

Guarda el padre como referencia débil y exponlo con una propiedad:

```python
import weakref

class Categoria:
    def __init__(self, nombre, padre=None):
        self.nombre = nombre
        self.hijas = []
        self._padre = weakref.ref(padre) if padre else None
        if padre:
            padre.hijas.append(self)

    @property
    def padre(self):
        return self._padre() if self._padre else None

raiz = Categoria("Electrónica")
movil = Categoria("Móviles", raiz)
print(movil.padre.nombre)  # => Electrónica
```

El padre mantiene vivas a las hijas (referencia fuerte), pero las hijas no mantienen vivo al padre.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio sube de memoria poco a poco durante días. ¿Qué pasos sigues?</summary>

1. Confirmar que crece sin límite (no es fragmentación que se estabiliza).
2. Activar `tracemalloc`, tomar un snapshot, dejar pasar tráfico, tomar otro y comparar con `compare_to`: las líneas que más crecen son las sospechosas.
3. Buscar en esas líneas cachés globales, listas que solo crecen, `@cache` o `lru_cache(maxsize=None)`, callbacks que no se desregistran, excepciones guardadas en listas.
4. Si sospechas de un objeto concreto, `gc.get_referrers` te dice quién lo retiene.
</details>

<details class="ej" markdown="1">
<summary>4. Despliegas una API con Gunicorn, <code>--preload</code> y 8 workers. Justo tras arrancar, los workers comparten casi toda la memoria con el padre, pero a los pocos minutos cada uno ocupa cientos de MB propios, aunque no hayan cargado nada nuevo. ¿Qué está pasando y qué pruebas?</summary>

Con `--preload`, el padre importa la aplicación (modelos, configuración, librerías) y después hace `fork`. Los workers empiezan compartiendo esas páginas gracias al *copy-on-write*. Pero cada vez que el recolector de un worker recorre la generación 2, escribe en la cabecera de recolección de cada objeto heredado, y el sistema copia esas páginas al worker. Lo mismo pasa, en menor medida, al cambiar contadores de referencias de objetos no inmortales.

La prueba es llamar a `gc.freeze()` en el padre justo antes del `fork` (por ejemplo, en el *hook* `pre_fork` de Gunicorn o al final del módulo precargado). Los objetos importados pasan a la generación permanente y el recolector no los vuelve a tocar. Mide la memoria **compartida** de cada worker (por ejemplo, la columna PSS de `smem`, o `Pss` en `/proc/<pid>/smaps_rollup`) antes y después del cambio, no solo el RSS, que cuenta las páginas compartidas en cada worker como si fueran suyas.
</details>
