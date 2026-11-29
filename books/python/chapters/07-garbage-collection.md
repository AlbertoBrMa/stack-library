# Quién libera la memoria

En C liberas la memoria a mano con `free`. En Python nunca lo haces, y aun así la memoria se libera. Este capítulo explica los dos mecanismos que lo consiguen: el **conteo de referencias**, que hace casi todo el trabajo, y el **recolector de ciclos**, que limpia lo que el primero no puede.

## Conteo de referencias

Recuerda que cada objeto lleva en su cabecera un contador, `ob_refcnt`. La regla es sencilla:

- Cuando algo empieza a apuntar al objeto (un nombre, una posición de una lista, un atributo, un argumento…), el contador **sube**.
- Cuando deja de apuntar, el contador **baja**.
- Cuando llega a **cero**, el objeto se destruye **inmediatamente**: se liberan sus referencias a otros objetos (lo que puede provocar más destrucciones en cadena) y su memoria vuelve a pymalloc.

Puedes ver el contador con `sys.getrefcount`. Ojo: el propio hecho de pasar el objeto como argumento añade una referencia temporal, así que el número siempre sale uno más alto de lo que esperas. Por eso es mejor mirar **diferencias**:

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

Así que divide los objetos en **generaciones**. Los nuevos entran en la generación joven, que se revisa a menudo; los que sobreviven pasan a generaciones más viejas, que se revisan con menos frecuencia. Los umbrales se consultan así:

```python
import gc

print(len(gc.get_threshold()))  # => 3
print(gc.get_threshold()[0])  # => 2000
```

Los detalles internos del recolector han cambiado en las últimas versiones (se ha trabajado en hacerlo incremental, para repartir el trabajo y evitar pausas largas), pero la idea de "revisar mucho lo joven y poco lo viejo" se mantiene.

Puedes desactivarlo con `gc.disable()`. Algunas empresas lo hacen en servicios muy concretos para evitar pausas, asumiendo que el código no crea ciclos o reiniciando procesos a menudo. Es una optimización avanzada; no la hagas sin medir.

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

## Fugas de memoria en Python

Si hay recolector, ¿puede haber fugas? Sí, pero casi nunca son "memoria perdida": son **objetos que sigues referenciando sin darte cuenta**. Las causas típicas:

- Una caché o un diccionario global que solo crece (`cache[clave] = resultado` sin límite ni caducidad).
- `functools.lru_cache` sin `maxsize` en una función que recibe muchos argumentos distintos.
- Listas de *listeners* o *callbacks* a las que añades y nunca quitas.
- Variables de clase mutables que acumulan datos de todas las instancias.

```python
from functools import lru_cache

@lru_cache(maxsize=1000)  # con límite: como mucho 1000 resultados
def precio_con_iva(precio):
    return round(precio * 1.21, 2)

for p in range(5000):
    precio_con_iva(p)
print(precio_con_iva.cache_info().currsize)  # => 1000
```

Para encontrar fugas, la herramienta es `tracemalloc` comparando *snapshots* (capítulo 6). Y si quieres saber quién mantiene vivo a un objeto, `gc.get_referrers(obj)` te devuelve los objetos que lo referencian.

## Resumen

- El conteo de referencias libera cada objeto en el instante en que nadie lo referencia.
- Los ciclos de referencias no llegan nunca a cero; los recoge el recolector de `gc`.
- El recolector usa generaciones: revisa mucho lo nuevo y poco lo viejo.
- `weakref` permite apuntar a algo sin mantenerlo vivo: útil para cachés y para romper ciclos.
- Las "fugas" en Python suelen ser referencias que olvidaste que tenías, como cachés sin límite.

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
3. Buscar en esas líneas cachés globales, listas que solo crecen, `lru_cache` sin `maxsize`, callbacks que no se desregistran.
4. Si sospechas de un objeto concreto, `gc.get_referrers` te dice quién lo retiene.
</details>
