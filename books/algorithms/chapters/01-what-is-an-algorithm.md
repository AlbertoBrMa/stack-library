# Qué es un algoritmo

Un endpoint que devolvía los pedidos de un cliente tardaba 3 ms en desarrollo y 2,5 segundos en producción. No había ninguna consulta lenta ni ningún bloqueo: el culpable era una línea de Python inocente, `if p not in bloqueados`, dentro de un bucle. Con cien pedidos de prueba no se notaba; con treinta mil, el programa hacía cientos de millones de comparaciones. Ninguna máquina más rápida lo habría arreglado. Cambiar una lista por un conjunto, sí: mil veces más rápido.

Este libro va de eso: de cómo se organizan los datos (las **estructuras de datos**) y de los procedimientos que trabajan con ellos (los **algoritmos**), y de cómo prever cuánto van a costar antes de que lo descubra un cliente. En este primer capítulo vas a ver qué es exactamente un algoritmo, qué significa que sea correcto, cómo se mide su coste sin cronómetro y por qué un algoritmo mejor le gana a cualquier mejora de hardware. Los capítulos 2 y 3 convierten esas ideas en herramientas precisas.

El libro sigue a *Cómo funciona un ordenador*, *Sistemas operativos* y *Redes*, y los cita cuando hace falta, pero no da nada por sabido: tampoco las matemáticas. Los logaritmos, los sumatorios o la inducción se explican cuando aparecen, con un ejemplo numérico.

## El problema antes que el código

Antes de escribir un algoritmo hay que saber **qué problema resuelve**, y decirlo con precisión. Esa descripción es la **especificación**, y tiene tres partes:

- **La entrada**: qué datos recibe y de qué tipo.
- **La precondición**: qué tiene que cumplir la entrada para que el algoritmo esté obligado a funcionar («la lista está ordenada», «`b` no es cero»).
- **La postcondición**: qué relación tiene que haber entre la entrada y la salida cuando termina.

![Diagrama de bloques de una especificación. A la izquierda, una caja «entrada» con el rótulo «precondición: lo que el algoritmo puede suponer». En el centro, una caja destacada «algoritmo», con «pasos finitos que terminan». A la derecha, una caja «salida» con «postcondición: lo que el algoritmo promete». Las flechas van de la entrada al algoritmo y del algoritmo a la salida. Debajo, dos flechas discontinuas bajan desde la entrada y desde la salida y llegan a una caja amarilla «comprobar», con el rótulo «la postcondición relaciona entrada y salida».](figures/01-specification.svg "Una especificación: lo que el algoritmo puede suponer y lo que promete")

Un ejemplo cotidiano: «quitar los correos repetidos de una lista». Parece claro hasta que intentas escribirlo. ¿`Ana@x.com` y `ana@x.com` son el mismo correo? ¿Hay que conservar el orden original? ¿Cuál de los repetidos se queda, el primero o el último? Cada respuesta es un problema distinto. Una especificación posible:

- Entrada: una lista de cadenas.
- Precondición: ninguna (vale cualquier lista, también la vacía).
- Postcondición: la salida contiene cada cadena de la entrada exactamente una vez, en el orden de su **primera** aparición, distinguiendo mayúsculas.

La postcondición se puede escribir como código. No hace falta que sea rápido: tiene que ser **obviamente correcto**, porque servirá para juzgar a los demás:

```python
def cumple(entrada, salida):
    """¿Es `salida` la lista sin repetidos de `entrada`, en orden de primera aparición?"""
    primeras = [x for i, x in enumerate(entrada) if x not in entrada[:i]]
    return salida == primeras

print(cumple(["b", "a", "b", "c", "a"], ["b", "a", "c"]))  # => True
print(cumple(["b", "a", "b", "c", "a"], ["a", "b", "c"]))  # => False
```

La segunda salida tiene los elementos correctos, pero en otro orden: según *esta* especificación, está mal. Escribir la especificación antes que el código obliga a tomar esas decisiones a propósito y no por accidente. Y cuando revises código ajeno (o generado por una IA), la primera pregunta es siempre la misma: ¿qué promete exactamente esta función?

## Qué es (y qué no es) un algoritmo

Un **algoritmo** es una secuencia finita de pasos, cada uno definido sin ambigüedad y realizable mecánicamente, que para cada entrada que cumpla la precondición **termina** y produce una salida que cumple la postcondición. Las palabras importan:

- **Finita y definida**: «ordena la lista» no es un paso de un algoritmo de ordenación; «compara los dos primeros y, si están al revés, intercámbialos» sí.
- **Termina**: un programa que se queda en un bucle infinito con alguna entrada no es un algoritmo para ese problema. (Un servidor web no termina nunca, pero cada petición que atiende sí debería.)
- **Independiente del lenguaje**: el algoritmo es la idea; el programa en Python o en C es una forma de escribirlo. Por eso el mismo algoritmo puede tener programas rápidos y lentos.

El ejemplo más antiguo que se conoce con nombre propio es el de Euclides, de hace unos 2 300 años, para el máximo común divisor (`mcd`): el mayor número que divide a dos enteros a la vez. Hay una forma evidente de calcularlo, probar candidatos de mayor a menor, y otra ingeniosa:

```python
def mcd_ingenuo(a, b):
    pasos = 0
    for d in range(min(a, b), 0, -1):
        pasos += 1
        if a % d == 0 and b % d == 0:
            return d, pasos

def mcd_euclides(a, b):
    pasos = 0
    while b != 0:
        a, b = b, a % b
        pasos += 1
    return a, pasos

print(mcd_ingenuo(1_071, 462))  # => (21, 442)
print(mcd_euclides(1_071, 462))  # => (21, 3)
```

Los dos son algoritmos correctos para el mismo problema (con enteros positivos: esa es su precondición), pero el primero prueba 442 candidatos y el segundo da tres vueltas. Euclides se basa en una propiedad: los divisores comunes de `a` y `b` son los mismos que los de `b` y `a % b` (si `d` divide a `a` y a `b`, divide a `a - q·b`, que es el resto). Cada vuelta cambia el par por otro más pequeño con el mismo `mcd`, hasta que el resto es cero.

La diferencia crece con los números. Con cifras de doce dígitos:

```python
print(mcd_euclides(600_851_475_143, 9_999_999_967))  # => (1, 23)
print(mcd_euclides(956_722_026_041, 591_286_729_879))  # => (1, 57)
```

El ingenuo tendría que probar del orden de diez mil millones de candidatos: horas en Python. Euclides, 23 vueltas. El segundo par es el peor caso posible con doce cifras: dos números de Fibonacci consecutivos (cada uno es la suma de los dos anteriores: 1, 1, 2, 3, 5, 8…), con los que cada resto es el número anterior de la serie y el par baja lo más despacio posible. Aun así, 57 vueltas. Está demostrado (teorema de Lamé, de 1844) que el número de vueltas nunca pasa de cinco veces el número de cifras decimales del menor de los dos: aquí, 60.

## Correcto: para todas las entradas

Un algoritmo es **correcto** si, para **toda** entrada que cumpla la precondición, termina y su salida cumple la postcondición. «Toda» es la palabra difícil: los tests prueban unas cuantas entradas, y la corrección habla de infinitas.

Hay dos herramientas, complementarias:

1. **El razonamiento**: un argumento de por qué funciona siempre, como la propiedad de los divisores de Euclides. El capítulo 4 lo convierte en una técnica (los invariantes de bucle) y el capítulo 2 presenta la inducción, que es la forma de demostrar algo para infinitos casos.
2. **La comparación masiva**: generar miles de entradas al azar y comparar la salida con la de una versión lenta pero evidente (el **oráculo**), o con la postcondición escrita como código.

La segunda es barata y encuentra muchísimos fallos. Mira estas tres formas de quitar repetidos:

```python
import random

def sin_repetidos_dict(xs):
    return list(dict.fromkeys(xs))       # dict conserva el orden de inserción

def sin_repetidos_set(xs):
    return list(set(xs))                 # set no promete ningún orden

def sin_repetidos_sorted(xs):
    vistos = set()
    return [x for x in sorted(xs) if not (x in vistos or vistos.add(x))]

azar = random.Random(7)
for f in (sin_repetidos_dict, sin_repetidos_set, sin_repetidos_sorted):
    fallos = 0
    for _ in range(1_000):
        xs = [azar.randrange(10) for _ in range(azar.randrange(8))]
        fallos += not cumple(xs, f(xs))
    print(f.__name__, fallos > 0)
```

```text
sin_repetidos_dict False
sin_repetidos_set True
sin_repetidos_sorted True
```

Solo la primera es correcta para nuestra especificación. `dict.fromkeys` funciona porque los diccionarios conservan el orden de inserción, y eso es una **garantía del lenguaje** desde Python 3.7, no un accidente de CPython (el capítulo 8 de *Python por dentro* explica cómo lo consigue la tabla compacta). La segunda devuelve los elementos correctos en el orden que le dé la tabla hash del conjunto; con enteros pequeños a veces coincide, y por eso un test con un solo caso podría pasar. La tercera ordena antes de quitar repetidos: cumple otra especificación («sin repetidos y ordenada»), no la nuestra.

(La salida de ese bloque va como texto porque el número exacto de fallos depende del orden en que `set` coloca los enteros, que es un detalle de implementación.)

Esta técnica tiene nombre, **pruebas basadas en propiedades**, y una biblioteca muy usada en Python, Hypothesis, que además reduce el contraejemplo al más pequeño posible. La usarás a lo largo del libro en su versión casera: un bucle, una semilla fija y un oráculo.

## El coste: contar en vez de cronometrar

Un algoritmo correcto puede ser inútil si tarda demasiado. ¿Cómo se mide lo que «tarda»? El cronómetro es la respuesta obvia y la peor para comparar algoritmos, porque el tiempo depende de todo a la vez: la máquina, el lenguaje, el compilador, lo que estuviera haciendo el sistema operativo en ese momento, si los datos estaban en la caché. Medir `mcd_ingenuo` en un portátil viejo y `mcd_euclides` en un servidor no dice nada de los algoritmos.

Por eso este libro mide el coste **contando operaciones**: cuántas comparaciones, cuántos accesos a un array, cuántas vueltas de bucle, cuántas llamadas. Es lo que has hecho con la variable `pasos`. Contar tiene tres ventajas:

- **No depende de la máquina**: 442 vueltas son 442 vueltas en cualquier ordenador.
- **Es reproducible**: el mismo programa con la misma entrada da siempre el mismo número, así que se puede comprobar (los ejemplos del libro llevan anotado el recuento con `# =>`, y un programa verifica que coincide).
- **Predice**: si cuentas cómo crece el número de operaciones con el tamaño de la entrada, sabes qué pasará con datos diez veces mayores sin tener que probarlo.

Contar no lo explica todo: dos operaciones no cuestan lo mismo si una encuentra el dato en la caché y la otra tiene que ir a la memoria principal. Ese es el tema del capítulo 3, donde sí se mide el tiempo, con cuidado. Pero el primer filtro, el que separa lo que escala de lo que no, es el recuento. El capítulo 2 fija con precisión qué operaciones se cuentan y cómo se resume el resultado (la notación O).

## El bucle cuadrático que se cuela en una API

Vuelve al endpoint del principio. Recibe los pedidos del día y debe quitar los de clientes bloqueados, que vienen de otra consulta como una lista de identificadores:

```py
@app.get("/pedidos")
def pedidos_validos(db: Session = Depends(get_db)):
    pedidos = cargar_pedidos(db)                 # unos 30.000
    bloqueados = cargar_bloqueados(db)           # una lista de ids
    return [p for p in pedidos if p.cliente_id not in bloqueados]
```

El código es correcto y legible. El problema es `not in` sobre una **lista**: la referencia del lenguaje define `x in y`, para listas, como equivalente a `any(x is e or x == e for e in y)`. Es decir, recorre la lista desde el principio hasta encontrarlo o llegar al final. Si el cliente no está bloqueado (el caso normal), compara con **todos**.

Para ver cuántas comparaciones hace, basta con un identificador que cuente las veces que se le compara:

```python
class Id:
    comparaciones = 0

    def __init__(self, valor):
        self.valor = valor

    def __eq__(self, otro):
        Id.comparaciones += 1
        return self.valor == otro.valor

    def __hash__(self):
        return hash(self.valor)

def comparaciones_al_filtrar(n, bloqueados_como):
    pedidos = [Id(2 * i) for i in range(n)]             # clientes pares
    bloqueados = bloqueados_como(Id(2 * i + 1) for i in range(n))  # impares: ninguno coincide
    Id.comparaciones = 0
    validos = [p for p in pedidos if p not in bloqueados]
    return len(validos), Id.comparaciones

print(comparaciones_al_filtrar(1_000, list))  # => (1000, 1000000)
print(comparaciones_al_filtrar(2_000, list))  # => (2000, 4000000)
```

Mil pedidos contra mil bloqueados: un millón de comparaciones. Con el doble de datos, el **cuádruple**. Es un coste **cuadrático**: con `n` pedidos y `n` bloqueados, `n · n = n²` comparaciones. Con los 30 000 de producción, 900 millones.

El arreglo es una línea: convertir la lista en un conjunto (`set`). Un conjunto es una **tabla hash** (capítulo 7): calcula el hash del identificador, que dice en qué casilla de la tabla mirar, y solo compara con lo que haya allí:

```python
print(comparaciones_al_filtrar(1_000, set))  # => (1000, 0)
print(comparaciones_al_filtrar(2_000, set))  # => (2000, 0)
```

¿Cero comparaciones? Con estos identificadores, sí: ningún pedido coincide con un bloqueado, y la tabla guarda junto a cada elemento su hash, así que descarta la casilla comparando dos enteros sin llamar a `__eq__`. Lo que sí hace es calcular un hash por pedido (más uno por bloqueado al construir el conjunto): el coste pasa a crecer **en proporción a `n`**. Doble de datos, doble de trabajo.

![Dos formas de buscar el id 42 entre los bloqueados. Arriba, una lista de siete casillas, con índices de 0 a 6, que guarda los ids 17, 60, 88, 51, 31, 70 y 13; una flecha recorre todas las casillas de izquierda a derecha y el rótulo dice «busca 42: compara con las 7 casillas y no está». Abajo, una tabla hash de ocho casillas, con índices de 0 a 7, donde cada id está en la casilla de su resto entre 8: 88 en la 0, 17 en la 1, la 2 vacía y destacada, 51 en la 3, 60 en la 4, 13 en la 5, 70 en la 6 y 31 en la 7. Una flecha sube a la casilla 2 con el rótulo «42 % 8 = casilla 2: vacía; 0 comparaciones».](figures/01-list-vs-set.svg "Buscar en una lista recorre todas las casillas; buscar en un conjunto va directo a una")

¿Cuánto se nota en el reloj? En la máquina del autor (Ryzen 7 7800X3D, CPython 3.14), con `n` pedidos y `n` bloqueados enteros al azar y la mejor de cinco repeticiones medidas con `timeit` (el capítulo 3 explica cómo medir sin engañarse):

```text
     n      con lista    con set   cociente
  1000        2,8 ms    0,025 ms      ×110
  4000         43 ms     0,13 ms      ×320
 16000        630 ms     0,63 ms     ×1000
 32000       2500 ms      1,3 ms     ×2000
```

Fíjate en la forma, no en las cifras exactas (otra máquina dará otras): la columna de la lista se multiplica por cuatro cada vez que `n` se duplica; la del conjunto, por dos. El cociente entre las dos **no es una constante**: crece con `n`. Por eso «optimizar» el bucle de la lista (escribirlo en C, paralelizarlo) no sirve: ganarías un factor fijo, y el factor que pierdes crece sin límite.

## Un algoritmo mejor gana a una máquina más rápida

Esa última frase es la idea central del libro, y merece una cuenta. Supón una máquina que hace mil millones (10⁹) de operaciones por segundo y otra cien veces más rápida. ¿Qué tamaño de problema resuelve cada una en un segundo con un algoritmo cuadrático (`n²` operaciones) y con uno que haga `n · log₂ n` operaciones (como una buena ordenación; el logaritmo se explica en el capítulo 2: aquí basta saber que `log₂` de un millón es casi 20)?

```python
import math

def mayor_n(operaciones, presupuesto):
    """El mayor n cuyo coste cabe en el presupuesto (búsqueda binaria, capítulo 9)."""
    lo, hi = 1, 10**15
    while lo < hi:
        medio = (lo + hi + 1) // 2
        if operaciones(medio) <= presupuesto:
            lo = medio
        else:
            hi = medio - 1
    return lo

cuadratico = lambda n: n * n
casi_lineal = lambda n: n * math.log2(n)

print(f"{mayor_n(cuadratico, 10**9):,}")  # => 31,622
print(f"{mayor_n(cuadratico, 10**11):,}")  # => 316,227
print(f"{mayor_n(casi_lineal, 10**9):,}")  # => 39,620,077
```

La máquina cien veces más rápida, con el algoritmo cuadrático, pasa de 31 622 elementos a 316 227: **diez veces más**, no cien, porque si `n²` se multiplica por 100, `n` solo se multiplica por √100 = 10. La máquina lenta con el algoritmo `n log n` llega a casi cuarenta millones: más de cien veces lo que consigue la rápida. Y cuanto más presupuesto, más se separan.

![Gráfica con los dos ejes logarítmicos: en horizontal, el tamaño de la entrada n, de 10³ a 10⁹; en vertical, el tiempo, de 1 µs a 1 día. Hay tres rectas. La amarilla, n² en la máquina lenta (10⁹ operaciones por segundo), cruza la línea de 1 segundo, el presupuesto, en n = 31 622. La negra, n² en la máquina cien veces más rápida, es paralela a la amarilla, desplazada a la derecha, y cruza el segundo en n = 316 227: solo diez veces más. La azul, n log₂ n en la máquina lenta, tiene mucha menos pendiente y cruza el segundo en unos 39,6 millones. Las tres empiezan cerca de 1 µs o 1 ms con n = 1000; las dos de n² llegan a un día antes de 10⁸, mientras que la azul sigue por debajo del minuto en 10⁹.](figures/01-machine-race.svg "Una máquina cien veces más rápida retrasa el muro del algoritmo cuadrático, pero no lo quita")

Por eso las preguntas de este libro son siempre dos, en este orden: ¿cómo crece el coste con el tamaño? (capítulo 2), y solo después, ¿cuánto cuesta cada operación en una máquina real? (capítulo 3).

## Dónde se esconden los bucles

El bucle cuadrático de la API no tenía dos `for` anidados a la vista: uno era un `in`. Es lo típico. Muchas operaciones de Python que parecen una sola instrucción recorren por dentro toda una estructura, y dentro de un bucle multiplican. Estas son las que más aparecen al revisar código, propio, de un compañero o generado por una IA:

| Dentro de un bucle de `n` vueltas | Cada vez recorre | Total | Alternativa |
|---|---|---|---|
| `x in lista`, `lista.index(x)`, `lista.count(x)` | la lista | `n · m` | un `set` o un `dict` construido una vez |
| `lista.remove(x)` | busca y desplaza lo que va detrás | `n · m` | construir una lista nueva con lo que se queda |
| `lista.pop(0)`, `lista.insert(0, x)` | desplaza todos los elementos | `n²` | `collections.deque` (capítulo 6) |
| `resultado = resultado + [x]` | copia la lista entera | `n²` | `resultado.append(x)` |
| `sum(listas, [])` | copia lo acumulado en cada suma | `n²` | `itertools.chain.from_iterable` |
| `texto += trozo` | puede copiar la cadena entera | hasta `n²` | `"".join(trozos)` |
| `sorted(...)` o `max(...)` sobre lo mismo | toda la colección | `n²` o más | calcularlo una vez fuera del bucle |
| una consulta a la base de datos por elemento | un viaje de red | `n` viajes | una consulta con `IN` o un `JOIN` |

El caso de `texto += trozo` merece una nota: CPython tiene una optimización que, cuando la cadena no tiene otras referencias, la amplía en su sitio en vez de copiarla, y muchas veces el bucle sale lineal. Pero es un detalle de implementación frágil: la guía de estilo PEP 8 pide expresamente no depender de él, porque otras implementaciones de Python no lo tienen y la propia CPython lo pierde en cuanto la cadena tiene otra referencia. `"".join` es lineal siempre.

El último caso de la tabla no cuesta comparaciones sino viajes de red (el famoso problema «N+1» de los ORM): cada consulta paga al menos un viaje de ida y vuelta por la red aunque la base de datos responda al instante, y eso va de décimas de milisegundo dentro de un centro de datos a decenas entre ciudades (capítulo 1 de *Redes*). La idea es la misma: identifica qué operación se repite y cuántas veces.

Una regla práctica para revisar: por cada bucle, pregúntate qué hace **cada vuelta** y si eso depende del tamaño de los datos. Si depende, el bucle entero es un producto.

## Resumen

- Un problema se define con una **especificación**: entrada, **precondición** (lo que se puede suponer) y **postcondición** (lo que se promete). La postcondición se puede escribir como código evidente y usarse para juzgar implementaciones.
- Un **algoritmo** es una secuencia finita de pasos definidos que **termina** y cumple la especificación. Es una idea independiente del lenguaje: Euclides calcula el `mcd` en un puñado de vueltas donde la prueba de candidatos necesita miles de millones.
- **Correcto** significa para todas las entradas válidas. Se razona (invariantes, inducción) y se contrasta con muchas entradas al azar frente a un **oráculo**.
- El coste se mide **contando operaciones**, no con el cronómetro: el recuento no depende de la máquina, es reproducible y permite predecir.
- `x in lista` recorre la lista; dentro de un bucle, el coste es **cuadrático**. Con un `set` (una tabla hash) pasa a crecer en proporción a `n`: medido, de 2,5 s a 1,3 ms con 32 000 elementos.
- Una máquina cien veces más rápida solo multiplica por diez el tamaño que resuelve un algoritmo cuadrático; un algoritmo mejor puede multiplicarlo por miles.
- Los bucles se esconden en `in`, `remove`, `pop(0)`, `+` de listas, `sum(listas, [])` y consultas por elemento.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Escribe la especificación (entrada, precondición y postcondición) de «buscar la posición de un valor en una lista ordenada». ¿Qué debe devolver si el valor no está? ¿Y si aparece varias veces?</summary>

Una especificación posible, la del módulo `bisect` de Python (capítulo 9):

- Entrada: una lista `a` y un valor `x`.
- Precondición: `a` está ordenada de menor a mayor (sus elementos se pueden comparar con `x`).
- Postcondición: devuelve un índice `i` entre `0` y `len(a)` tal que todos los elementos de `a[:i]` son menores que `x` y todos los de `a[i:]` son mayores o iguales.

Así, si `x` está, `i` es su **primera** aparición; si no está, `i` es la posición donde habría que insertarlo para que la lista siguiera ordenada. No hace falta un valor especial como `-1`: el que llama comprueba `i < len(a) and a[i] == x`.

```python
import bisect

a = [10, 20, 20, 20, 30]
print(bisect.bisect_left(a, 20), bisect.bisect_left(a, 25))  # => 1 4
```

Otras especificaciones son igual de válidas («devuelve cualquier posición donde esté, o `-1`»), pero son problemas distintos. Lo importante es haber decidido. Y fíjate en la precondición: si la lista no está ordenada, el algoritmo no promete nada, y no es culpa suya.
</details>

<details class="ej" markdown="1">
<summary>2. Esta función de un compañero devuelve los productos que aparecen en las dos listas, sin repetir. Cuenta cuántas comparaciones hace con dos listas de 1 000 elementos sin ninguno en común y reescríbela para que el coste crezca en proporción al tamaño.</summary>

```py
def comunes(a, b):
    resultado = []
    for x in a:
        if x in b and x not in resultado:
            resultado.append(x)
    return resultado
```

Cada `x in b` recorre `b` entera si `x` no está. Con la clase `Id` del capítulo:

```python
def comunes(a, b):
    resultado = []
    for x in a:
        if x in b and x not in resultado:
            resultado.append(x)
    return resultado

a = [Id(2 * i) for i in range(1_000)]
b = [Id(2 * i + 1) for i in range(1_000)]
Id.comparaciones = 0
comunes(a, b)
print(Id.comparaciones)  # => 1000000
```

Un millón: `1000 × 1000`. El `x not in resultado` no llega a ejecutarse porque el `and` se corta antes, pero si hubiera muchos comunes también sería cuadrático. Versión lineal, conservando el orden de `a`:

```python
def comunes_rapido(a, b):
    en_b = set(b)
    return list(dict.fromkeys(x for x in a if x in en_b))

Id.comparaciones = 0
comunes_rapido(a, b)
print(Id.comparaciones)  # => 0
```

Un `set` para preguntar «¿está en `b`?» y `dict.fromkeys` para quitar repetidos manteniendo el orden (la garantía del lenguaje de la sección de corrección). Si el orden no importara, `set(a) & set(b)` bastaría.
</details>

<details class="ej" markdown="1">
<summary>3. Un servicio procesa una cola de tareas guardada en una lista: en cada vuelta hace <code>tarea = cola.pop(0)</code> y, a veces, añade tareas nuevas con <code>cola.append(...)</code>. Con 200 000 tareas pendientes va muy lento. Explica por qué y propón el cambio.</summary>

Una `list` de Python es un array de punteros contiguo (capítulo 5, y capítulo 8 de *Python por dentro*). Quitar el primer elemento obliga a desplazar una posición todos los que van detrás para que el array siga empezando en el índice 0: `pop(0)` con `m` elementos mueve `m - 1` punteros. Vaciar una cola de `n` tareas mueve `(n-1) + (n-2) + … + 1` punteros, unos `n²/2` (el capítulo 2 explica esa suma). Con 200 000 tareas, unos 20 000 millones de movimientos: aunque cada uno sea muy barato (es un `memmove` en C), se nota.

```python
cola = list(range(5))
movidos = 0
while cola:
    movidos += len(cola) - 1     # lo que pop(0) tiene que desplazar
    cola.pop(0)
print(movidos)  # => 10
```

El cambio es `collections.deque`, una cola de doble extremo que quita y añade por los dos lados sin desplazar nada (`popleft()` y `append()`); el capítulo 6 explica cómo está hecha. Si además las tareas tienen prioridades, lo que hace falta es un montículo (`heapq`, capítulo 15). Y si la cola la comparten varios procesos o máquinas, no debería estar en una lista en memoria, sino en un sistema de colas (Redis, RabbitMQ, la propia base de datos).
</details>
