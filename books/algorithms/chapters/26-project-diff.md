# Proyecto: un diff como el de git

Cada vez que haces `git diff`, revisas un *pull request* o aceptas el cambio que te propone un asistente de código, estás leyendo la salida de un algoritmo de programación dinámica disfrazado de búsqueda en un grafo. En el capítulo 25 viste que las líneas que no cambian entre dos versiones de un fichero son su subsecuencia común más larga, y que la tabla completa cuesta O(n·m): cien millones de casillas para dos ficheros de 10 000 líneas. Git no puede permitírselo. Usa el algoritmo que Eugene Myers publicó en 1986, «An O(ND) Difference Algorithm and Its Variations», que tarda en proporción al tamaño de los ficheros **por el número de diferencias**: si cambias tres líneas de un fichero enorme, el trabajo es casi lineal.

En este proyecto lo escribes tú: la búsqueda de Myers sobre el grafo de edición, la reconstrucción del guion de cambios, el formato *unified* que lee `git apply` y un `parchear` que aplica un parche, todo en Python y solo con la biblioteca estándar. Al final lo comparas con `difflib`, que hace otra cosa. Repasa antes la distancia de edición y la LCS (capítulo 25), el recorrido en anchura (capítulo 19) y los caminos mínimos (capítulo 20), porque Myers es, en el fondo, un BFS muy bien aprovechado.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si llevas más de 15 minutos atascado. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Prohibido usar `difflib` en tu solución: las pruebas lo usan como referencia, y la gracia es entender qué hace distinto.

## Qué vas a construir

Cuatro funciones. Las secuencias son listas de líneas sin el salto de línea final, pero el algoritmo vale para cualquier lista de elementos que se puedan comparar con `==`:

- `distancia(a, b) -> int`: el mínimo de líneas borradas más añadidas para convertir `a` en `b`, calculado con el algoritmo de Myers.
- `diff(a, b) -> list[tuple[str, str]]`: un guion de edición mínimo, como lista de pares `(tipo, línea)` con `tipo` igual a `" "` (se mantiene), `"-"` (se borra de `a`) o `"+"` (se añade de `b`). En cada bloque de cambios, primero los borrados y luego las inserciones, como hace git.
- `unified(a, b, desde="a", hasta="b", contexto=3) -> list[str]`: el diff en formato *unified*, con las cabeceras `---` y `+++` y un trozo `@@ … @@` por cada grupo de cambios, idéntico al de `difflib.unified_diff(..., lineterm="")` cuando los dos eligen el mismo guion.
- `parchear(a, parche) -> list[str]`: aplica un parche *unified* (tuyo o de `difflib`) a `a`; si el contexto no coincide o el parche está roto, lanza `ValueError`.

```py
>>> v1 = ["import os", "def main():", "    print('hola')", "main()"]
>>> v2 = ["import os", "import sys", "def main():", "    print('adiós')", "main()"]
>>> distancia(v1, v2)
3
>>> print("\n".join(unified(v1, v2, "a/app.py", "b/app.py")))
--- a/app.py
+++ b/app.py
@@ -1,4 +1,5 @@
 import os
+import sys
 def main():
-    print('hola')
+    print('adiós')
 main()
>>> parchear(v1, unified(v1, v2)) == v2
True
```

## Las pruebas

Las pruebas comparan tu `distancia` con la LCS calculada con la tabla del capítulo 25 en cientos de casos aleatorios, y además **cuentan comparaciones**: la clase `Linea` suma uno cada vez que se compara con otra. Con dos ficheros de 2000 líneas y cuatro cambios, la tabla haría cuatro millones de comparaciones; Myers tiene que bastar con menos de diez mil. Para el formato *unified*, la referencia es `difflib` en casos sencillos en los que los dos algoritmos coinciden, y para `parchear`, que el parche de ida y vuelta reconstruya `b`, también con parches generados por `difflib`.

Copia el bloque y llama a `comprobar(distancia, diff, unified, parchear)`.

```python
import difflib
import random


class Linea:
    """Una línea que cuenta cuántas veces la comparan con otra."""

    comparaciones = 0

    def __init__(self, texto):
        self.texto = texto

    def __eq__(self, otra):
        Linea.comparaciones += 1
        return self.texto == otra.texto

    __hash__ = None


def lcs_referencia(a, b):
    """Longitud de la LCS con la tabla del capítulo 25, en dos filas."""
    previa = [0] * (len(b) + 1)
    for x in a:
        fila = [0]
        for j, y in enumerate(b):
            fila.append(previa[j] + 1 if x == y else max(previa[j + 1], fila[j]))
        previa = fila
    return previa[-1]


def editar_al_azar(rng, lineas, cambios):
    nuevas = list(lineas)
    for _ in range(cambios):
        k = rng.randrange(len(nuevas) + 1)
        accion = rng.choice("ibc")
        if accion == "i" or not nuevas:
            nuevas.insert(k, f"nueva {rng.randrange(10**6)}")
        elif accion == "b":
            del nuevas[min(k, len(nuevas) - 1)]
        else:
            nuevas[min(k, len(nuevas) - 1)] = f"cambiada {rng.randrange(10**6)}"
    return nuevas


def comprobar(distancia, diff, unified, parchear):
    rng = random.Random(26)

    # Etapa 1: la distancia de Myers
    assert distancia([], []) == 0
    assert distancia(list("abc"), list("abc")) == 0
    assert distancia([], list("abc")) == 3
    assert distancia(list("abc"), []) == 3
    assert distancia(list("ABCABBA"), list("CBABAC")) == 5
    for _ in range(300):
        a = [rng.choice("abc") for _ in range(rng.randint(0, 12))]
        b = [rng.choice("abc") for _ in range(rng.randint(0, 12))]
        assert distancia(a, b) == len(a) + len(b) - 2 * lcs_referencia(a, b), (a, b)
    original = [Linea(f"línea {k}") for k in range(2000)]
    editado = list(original)
    del editado[1500]
    editado.insert(700, Linea("nueva"))
    editado[100] = Linea("cambiada")
    Linea.comparaciones = 0
    assert distancia(original, editado) == 4
    assert Linea.comparaciones < 10_000, Linea.comparaciones  # la tabla haría 4 millones

    # Etapa 2: el guion de edición
    assert diff([], []) == []
    assert diff(["x"], ["y"]) == [("-", "x"), ("+", "y")]
    for _ in range(300):
        a = [rng.choice("abc") for _ in range(rng.randint(0, 12))]
        b = [rng.choice("abc") for _ in range(rng.randint(0, 12))]
        ops = diff(a, b)
        assert all(t in (" ", "-", "+") for t, _ in ops), ops
        assert [x for t, x in ops if t != "+"] == a, ops
        assert [x for t, x in ops if t != "-"] == b, ops
        assert sum(t != " " for t, _ in ops) == distancia(a, b), ops
        assert "+-" not in "".join(t for t, _ in ops), ops  # en cada bloque, - antes que +
    Linea.comparaciones = 0
    assert sum(t != " " for t, _ in diff(original, editado)) == 4
    assert Linea.comparaciones < 10_000, Linea.comparaciones

    # Etapa 3: el formato unified
    base = [f"línea {k}" for k in range(1, 31)]
    casos = [list(base), ["cabecera", *base], base[:-2], list(base), list(base)]
    casos[0][14] = "línea 15 cambiada"
    casos[3][2], casos[3][25] = "x", "y"
    casos[4][10], casos[4][15] = "x", "y"
    for v in casos:
        for n in (0, 1, 3):
            esperado = list(difflib.unified_diff(base, v, "a/app.py", "b/app.py",
                                                 n=n, lineterm=""))
            assert unified(base, v, "a/app.py", "b/app.py", contexto=n) == esperado, v
    assert unified([], ["uno", "dos"]) == ["--- a", "+++ b", "@@ -0,0 +1,2 @@", "+uno", "+dos"]
    assert unified(["uno"], []) == ["--- a", "+++ b", "@@ -1 +0,0 @@", "-uno"]
    assert unified(base, base) == []

    # Etapa 4: aplicar un parche
    for _ in range(200):
        a = [f"l{rng.randint(0, 9)}" for _ in range(rng.randint(0, 40))]
        b = editar_al_azar(rng, a, rng.randint(0, 5))
        for n in (0, 1, 3):
            assert parchear(a, unified(a, b, contexto=n)) == b, (a, b, n)
            assert parchear(a, list(difflib.unified_diff(a, b, n=n, lineterm=""))) == b
    parche = unified(base, casos[0])
    tocado = list(base)
    tocado[13] = "línea 14 tocada"
    for malo, roto in ((tocado, parche), (base, parche[:-1]), (base[:10], parche)):
        try:
            parchear(malo, roto)
        except ValueError:
            pass
        else:
            raise AssertionError("un parche que no encaja debe lanzar ValueError")
    return "todas las pruebas superadas"
```

## Etapa 1: el grafo de edición y la distancia

Dibuja una cuadrícula con `a` en horizontal y `b` en vertical. Cada punto `(x, y)` significa «ya he consumido los `x` primeros elementos de `a` y los `y` primeros de `b`». Desde cada punto puedes moverte:

- a la **derecha**, `(x + 1, y)`: borras `a[x]`, coste 1;
- hacia **abajo**, `(x, y + 1)`: insertas `b[y]`, coste 1;
- en **diagonal**, `(x + 1, y + 1)`, solo si `a[x] == b[y]`: la línea se mantiene, coste 0.

Un guion de edición es un camino de `(0, 0)` a `(n, m)`, y el mínimo es el camino de menos pasos no diagonales: un camino mínimo en un grafo con pesos 0 y 1 (capítulo 20). Su coste `D` es la distancia, y la LCS son sus diagonales: `D = n + m − 2·LCS`.

![Grafo de edición de a = ABCABBA (en horizontal, 7 columnas) y b = CBABAC (en vertical, 6 filas). Es una cuadrícula de 8 por 7 puntos; en cada casilla donde la letra de la columna coincide con la de la fila hay una diagonal. Está destacado el camino mínimo de coste 5 que encuentra Myers: desde (0, 0) dos pasos a la derecha (borrar A y B) hasta (2, 0); diagonal por C hasta (3, 1); un paso abajo (insertar B) hasta (3, 2); dos diagonales por A y B hasta (5, 4); un paso a la derecha (borrar B) hasta (6, 4); diagonal por A hasta (7, 5); y un paso abajo (insertar C) hasta (7, 6).](figures/26-edit-graph.svg "El grafo de edición de ABCABBA y CBABAC: las diagonales son gratis y el camino destacado tiene coste 5")

El truco de Myers está en cómo recorre ese grafo. Llama **diagonal k** a la recta de puntos con `x − y = k`: la diagonal 0 sale de la esquina, y la meta está en la diagonal `n − m`. Un paso a la derecha te lleva a la diagonal `k + 1`; uno hacia abajo, a la `k − 1`; las diagonales gratis no te cambian de diagonal. Así que con `d` pasos de coste 1 solo puedes estar en las diagonales `−d, −d + 2, …, d`.

El algoritmo avanza por niveles, como un BFS: para cada `d = 0, 1, 2…` calcula, en cada diagonal alcanzable, el punto **más lejano** al que se llega con exactamente `d` pasos de coste 1. Lo guarda en `v[k]` (basta la `x`, porque `y = x − k`). Para el nivel `d`, en la diagonal `k`:

1. Llegas desde el nivel `d − 1` bajando desde la diagonal `k + 1` (desde `v[k + 1]`, misma `x`) o avanzando desde la `k − 1` (desde `v[k − 1]`, `x + 1`). Elige la que te deje más lejos; en los bordes, `k = −d` solo puede venir de `k + 1` y `k = d` solo de `k − 1`.
2. Desde ahí, sigue la **serpiente**: mientras `a[x] == b[y]`, avanza en diagonal gratis.
3. Si llegas a `(n, m)`, `d` es la distancia.

¿Por qué basta con el más lejano? Porque dos caminos con el mismo coste en la misma diagonal están en la misma recta, y el que está más adelante puede hacer todo lo que haga el otro. Con el BFS normal visitarías todos los puntos de coste `d`; Myers se queda con uno por diagonal. Cada nivel cuesta O(d) más las serpientes, y las serpientes, sumadas, no pueden recorrer más de n + m pasos por nivel: el total es O((n + m)·D). Con pocos cambios, casi lineal.

<details class="ej" markdown="1">
<summary>Pista: el arranque y el diccionario</summary>

Usa un diccionario para `v`, porque `k` es negativo la mitad de las veces (una lista de tamaño `2·(n + m) + 1` con desplazamiento también vale). El caso `d = 0` sale gratis con un truco de Myers: inicializa `v[1] = 0`. Así, en la diagonal 0 del nivel 0, la regla «k = −d viene de k + 1» toma `x = v[1] = 0`, y la serpiente hace el resto. Comprueba que tu código da 5 para `ABCABBA` y `CBABAC`, el ejemplo del artículo.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué no se pisan los valores del nivel anterior?</summary>

En el nivel `d` solo escribes diagonales con la paridad de `d` (pares si `d` es par), y solo lees las `k ± 1`, que tienen la otra paridad y por tanto siguen con el valor del nivel `d − 1`. Por eso un único diccionario basta para la distancia: no hace falta copiarlo en cada nivel. Para la etapa 2, sí.
</details>

## Etapa 2: reconstruir el guion

La distancia sola no sirve para mostrar un diff: hay que saber **por dónde** fue el camino. La forma más sencilla es guardar una copia de `v` al terminar cada nivel. Luego recorres los niveles al revés desde `(n, m)`: en el nivel `d`, con la diagonal `k = x − y`, aplicas la misma regla de la etapa 1 con los valores del nivel `d − 1` para saber si llegaste bajando (una inserción) o avanzando (un borrado), deshaces la serpiente hasta el punto donde acabó ese paso y retrocedes ese paso. Al llegar al nivel 0, lo que queda hasta `(0, 0)` es la serpiente inicial.

La tabla siguiente es el frente de cada nivel para el ejemplo del artículo: en cada diagonal `k`, el punto `(x, y)` más lejano. El camino de la figura se lee de abajo arriba: `(7, 6)` en el nivel 5 viene de `(7, 5)` en la diagonal 2 del nivel 4, que viene de `(5, 4)` en la diagonal 1 del nivel 3, y así hasta `(0, 0)`.

| d | k = −3 | k = −2 | k = −1 | k = 0 | k = 1 | k = 2 | k = 3 | k = 4 |
|---|---|---|---|---|---|---|---|---|
| 0 | | | | (0, 0) | | | | |
| 1 | | | (0, 1) | | (1, 0) | | | |
| 2 | | (2, 4) | | (2, 2) | | (3, 1) | | |
| 3 | (3, 6) | | (4, 5) | | (5, 4) | | (5, 2) | |
| 4 | | (4, 6) | | (5, 5) | | (7, 5) | | (7, 3) |
| 5 | | | (5, 6) | | (7, 6) ✔ | | | |

![El mismo grafo de edición de ABCABBA y CBABAC con las diagonales k dibujadas como líneas discontinuas desde k = −5 hasta k = 6, rotuladas en el borde derecho e inferior. Sobre ellas, los puntos más lejanos de cada nivel, numerados con su d: el 0 en (0, 0); el 1 en (0, 1) y (1, 0); el 2 en (2, 4), (2, 2) y (3, 1); el 3 en (3, 6), (4, 5), (5, 4) y (5, 2); el 4 en (4, 6), (5, 5), (7, 5) y (7, 3); y el 5 en (5, 6) y en (7, 6), la meta, en la diagonal k = 1. Los puntos del camino final están destacados en azul.](figures/26-myers-frontier.svg "Los frentes de Myers: con d pasos de coste 1 solo se alcanzan las diagonales de −d a d, y en cada una basta el punto más lejano")

Faltan algunos puntos que el algoritmo calcula pero caen fuera de la cuadrícula (en el nivel 4, la diagonal −4 llega a (3, 7), y `b` solo tiene 6 elementos): no molestan, porque la serpiente se para en el borde y nunca llevan a la meta. Y en el nivel 5 el algoritmo se detiene en cuanto la diagonal 1 alcanza (7, 6).

Guardar una copia de `v` por nivel cuesta O(D²) de memoria. Para un diff de un fichero con pocos cambios es nada; para dos ficheros totalmente distintos, no (lo verás en la solución). Myers describe en el mismo artículo una variante de **espacio lineal** que busca el punto medio del camino desde los dos extremos a la vez y divide en dos, y es la que usan GNU diff y git. Queda para «Para ir más allá».

<details class="ej" markdown="1">
<summary>Pista: cuidado con el orden al reconstruir</summary>

Vas de la meta al origen, así que las operaciones salen al revés: añádelas a una lista y dale la vuelta al final. Y lleva bien la cuenta de las coordenadas: un borrado retrocede `x` (y la línea borrada es `a[x]` después de decrementar), una inserción retrocede `y` (la línea es `b[y]`), y cada paso de la serpiente retrocede los dos y mantiene `a[x]`.
</details>

<details class="ej" markdown="1">
<summary>Pista: borrados antes que inserciones</summary>

Las pruebas exigen que dentro de cada bloque de cambios no haya un `+` seguido de un `-`. Con la regla de desempate de Myers (`v[k − 1] < v[k + 1]` para bajar, y avanzar en caso de empate), la reconstrucción ya sale así en la práctica. Si tu variante no lo hace, no cambies el algoritmo: recorre el guion y, en cada tramo seguido de operaciones `-` y `+`, pon primero los `-`. El guion sigue siendo válido y mínimo, porque dentro de un bloque sin líneas comunes el orden de borrar y añadir no cambia el resultado.
</details>

## Etapa 3: el formato unified

El formato *unified* (nació a principios de los noventa, lo popularizó GNU diff y hoy lo recoge POSIX en `diff -u`) es lo que ves en git. Tras dos cabeceras con los nombres de los ficheros, `--- origen` y `+++ destino`, vienen **trozos** (*hunks*). Cada trozo empieza con `@@ -l,s +l,s @@`, donde `l` es la primera línea del trozo en cada fichero (contando desde 1) y `s` cuántas líneas abarca, y sigue con las líneas del guion: espacio para las comunes, `-` para las borradas y `+` para las añadidas.

Las reglas finas son las que hacen fallar las pruebas:

- Alrededor de cada cambio se muestran hasta `contexto` líneas comunes (3 por defecto, como `git diff -U3`).
- Si dos cambios están separados por **más de** `2·contexto` líneas comunes, van en trozos distintos; si no, en el mismo trozo, con todas las líneas comunes de en medio.
- En la cabecera, si `s` es 1 se omite (`@@ -15 +15 @@`). Si `s` es 0 (el trozo no tiene líneas de ese fichero), `l` es la línea **anterior** al trozo: un fichero vacío que pasa a tener dos líneas da `@@ -0,0 +1,2 @@`.

<details class="ej" markdown="1">
<summary>Pista: de guion a posiciones</summary>

Recorre el guion una vez llevando dos contadores, `i` para `a` y `j` para `b`, y guarda las posiciones `(i, j)` antes de cada operación (y una más al final). Una operación `" "` incrementa los dos, una `"-"` solo `i` y una `"+"` solo `j`. Con eso, un trozo que va de la operación `lo` a la `hi` (sin incluir) abarca `a[i_lo:i_hi]` y `b[j_lo:j_hi]`, y la cabecera sale directa.
</details>

<details class="ej" markdown="1">
<summary>Pista: agrupar los cambios</summary>

Haz una lista con los índices de las operaciones que no son `" "`. Recórrela: si entre un cambio y el siguiente hay más de `2·contexto` operaciones comunes, cierra el grupo y abre otro. Cada grupo se amplía `contexto` operaciones por cada lado, sin salirse del guion. Así es como lo hace `get_grouped_opcodes` en `Lib/difflib.py`, y es fácil comprobar que dos grupos ampliados nunca se solapan: entre ellos quedan más de `2·contexto` líneas comunes.
</details>

## Etapa 4: aplicar un parche

Un parche es el diff visto desde el otro lado: con `a` y las líneas *unified*, reconstruye `b`. Es lo que hacen `patch` y `git apply`. Copia las líneas de `a` hasta el principio de cada trozo, procesa el trozo (las líneas `" "` y `"-"` tienen que coincidir con las de `a`; las `" "` y `"+"` van a la salida) y, al final, copia el resto de `a`.

Un parche es una entrada que viene de fuera (un correo, un PR, la respuesta de una IA), así que valida: si una línea de contexto o de borrado no coincide con `a`, si el trozo no tiene las líneas que dice su cabecera, si una cabecera está mal formada o si un trozo cae antes de donde acabó el anterior, lanza `ValueError`. Aplicar un parche que no encaja «lo mejor posible» es la forma más rápida de meter un error en producción.

<details class="ej" markdown="1">
<summary>Pista: dónde empieza un trozo</summary>

Con la cabecera `@@ -l,s +…`, el trozo empieza en el índice `l − 1` de `a`… salvo que `s` sea 0: entonces `l` es la línea **anterior** a la inserción y el trozo empieza en el índice `l`. Es la regla de la etapa 3 vista al revés, y la que se usa con `contexto=0`, el caso en que las pruebas te pillarán si la olvidas. Las cabeceras se leen bien con una expresión regular: `@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@`, con el tamaño 1 cuando falta.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hacen falta las líneas de contexto?</summary>

Sin contexto (`-U0`), un parche dice «borra la línea 15 y pon esto», y si alguien ha añadido una línea al principio del fichero, borrarás la que no era. Con contexto, el parche dice «donde estén estas tres líneas, cambia la de en medio», y `patch` puede comprobarlo o incluso buscar el sitio unas líneas más arriba o más abajo (el *fuzz*). Tu `parchear` no busca: exige que el contexto esté exactamente donde dice la cabecera. Es lo que hace `git apply` por defecto, y es lo prudente.
</details>

## Para ir más allá

- **Espacio lineal**: implementa la variante del artículo de Myers que busca la **serpiente del medio**, corriendo el algoritmo a la vez desde `(0, 0)` hacia delante y desde `(n, m)` hacia atrás hasta que los frentes se solapan, y divide el problema en dos por ese punto. Memoria O(n + m) y el mismo O((n + m)·D) de tiempo.
- **Patience diff**: empareja primero las líneas que aparecen **una sola vez** en cada fichero (con la subsecuencia creciente más larga, como en el solitario del mismo nombre) y aplica Myers entre ellas. Los diffs de código salen más legibles, porque no se emparejan llaves sueltas ni líneas en blanco. Git lo ofrece con `--patience`, y `--histogram` es una variante que admite también líneas poco repetidas.
- **Palabras**: aplica tu `diff` a las palabras de dos líneas cambiadas para resaltar dentro de cada línea qué cambió, como `git diff --word-diff`.
- **Fin de fichero sin salto de línea**: soporta la marca `\ No newline at end of file` que escriben diff y git, en `unified` y en `parchear`.
- **Fusión a tres bandas**: con un antepasado común `o` y dos versiones `a` y `b`, calcula `diff(o, a)` y `diff(o, b)`, aplica los cambios que no se tocan y marca como conflicto los que sí, con los `<<<<<<<` de git.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import re


# Etapa 1 ---------------------------------------------------------------
def frentes(a, b):
    """Recorre el grafo de edición por niveles d y devuelve los frentes de cada nivel.

    v[k] es la x más lejana alcanzada en la diagonal k = x - y con d pasos no diagonales.
    """
    n, m = len(a), len(b)
    v = {1: 0}                      # truco de Myers: la diagonal 1 «antes» del nivel 0
    historia = []
    for d in range(n + m + 1):
        for k in range(-d, d + 1, 2):
            if k == -d or (k != d and v[k - 1] < v[k + 1]):
                x = v[k + 1]        # baja desde la diagonal k + 1: inserción
            else:
                x = v[k - 1] + 1    # avanza desde la diagonal k - 1: borrado
            y = x - k
            while x < n and y < m and a[x] == b[y]:
                x, y = x + 1, y + 1  # la serpiente: diagonales gratis
            v[k] = x
            if x >= n and y >= m:
                historia.append(dict(v))
                return d, historia
        historia.append(dict(v))
    raise AssertionError("inalcanzable: con n + m pasos siempre se llega")


def distancia(a, b):
    return frentes(a, b)[0]


# Etapa 2 ---------------------------------------------------------------
def diff(a, b):
    d_final, historia = frentes(a, b)
    x, y = len(a), len(b)
    ops = []
    for d in range(d_final, 0, -1):
        previo = historia[d - 1]
        k = x - y
        if k == -d or (k != d and previo[k - 1] < previo[k + 1]):
            k_previo = k + 1        # llegamos bajando: una inserción
        else:
            k_previo = k - 1        # llegamos avanzando: un borrado
        x_previo = previo[k_previo]
        y_previo = x_previo - k_previo
        while x > x_previo and y > y_previo:      # deshace la serpiente
            x, y = x - 1, y - 1
            ops.append((" ", a[x]))
        if k_previo == k + 1:
            y -= 1
            ops.append(("+", b[y]))
        else:
            x -= 1
            ops.append(("-", a[x]))
    while x > 0:                    # la serpiente inicial, del nivel 0
        x -= 1
        ops.append((" ", a[x]))
    ops.reverse()
    return ops


# Etapa 3 ---------------------------------------------------------------
def rango(inicio, fin):
    largo = fin - inicio
    if largo == 1:
        return str(inicio + 1)
    return f"{inicio + 1 if largo else inicio},{largo}"


def unified(a, b, desde="a", hasta="b", contexto=3):
    ops = diff(a, b)
    cambios = [k for k, (t, _) in enumerate(ops) if t != " "]
    if not cambios:
        return []
    posiciones, i, j = [], 0, 0     # (i, j) antes de cada operación
    for t, _ in ops:
        posiciones.append((i, j))
        i += t != "+"
        j += t != "-"
    posiciones.append((i, j))
    grupos, primero, ultimo = [], cambios[0], cambios[0]
    for k in cambios[1:]:
        if k - ultimo - 1 > 2 * contexto:       # demasiadas iguales: otro trozo
            grupos.append((primero, ultimo))
            primero = k
        ultimo = k
    grupos.append((primero, ultimo))
    salida = [f"--- {desde}", f"+++ {hasta}"]
    for primero, ultimo in grupos:
        lo = max(0, primero - contexto)
        hi = min(len(ops), ultimo + 1 + contexto)
        (i1, j1), (i2, j2) = posiciones[lo], posiciones[hi]
        salida.append(f"@@ -{rango(i1, i2)} +{rango(j1, j2)} @@")
        salida += [t + linea for t, linea in ops[lo:hi]]
    return salida


# Etapa 4 ---------------------------------------------------------------
CABECERA = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def parchear(a, parche):
    resultado, i, k = [], 0, 0
    while k < len(parche) and not parche[k].startswith("@@"):
        k += 1                      # las líneas --- y +++ no dicen nada del contenido
    while k < len(parche):
        cabecera = CABECERA.fullmatch(parche[k])
        if cabecera is None:
            raise ValueError(f"cabecera de trozo mal formada: {parche[k]!r}")
        inicio, largo_a = int(cabecera[1]), int(cabecera[2] or 1)
        largo_b = int(cabecera[4] or 1)
        donde = inicio - 1 if largo_a else inicio  # un rango vacío nombra la línea anterior
        if donde < i or donde > len(a):
            raise ValueError(f"trozo fuera de sitio: {parche[k]!r}")
        resultado += a[i:donde]
        i = donde
        vistas_a = vistas_b = 0
        k += 1
        while k < len(parche) and not parche[k].startswith("@@"):
            tipo, linea = parche[k][:1], parche[k][1:]
            if tipo not in (" ", "-", "+"):
                raise ValueError(f"línea de parche desconocida: {parche[k]!r}")
            if tipo in (" ", "-"):
                if i >= len(a) or a[i] != linea:
                    raise ValueError(f"el contexto no coincide en la línea {i + 1}")
                i += 1
                vistas_a += 1
            if tipo in (" ", "+"):
                resultado.append(linea)
                vistas_b += 1
            k += 1
        if (vistas_a, vistas_b) != (largo_a, largo_b):
            raise ValueError("el trozo no tiene las líneas que anuncia su cabecera")
    return resultado + a[i:]

print(comprobar(distancia, diff, unified, parchear))  # => todas las pruebas superadas
```

</details>

### Detalles que merece la pena mirar

**`difflib` no es Myers.** Su `SequenceMatcher`, según el propio `Lib/difflib.py`, es una variante del «*gestalt pattern matching*» de Ratcliff y Obershelp: busca el **bloque contiguo** común más largo, lo empareja y repite la idea a su izquierda y a su derecha. No busca el guion mínimo, sino uno que «parezca correcto a las personas». Con tres líneas se ve la diferencia:

```python
import difflib

a, b = ["a", "b", "a"], ["b", "c", "a"]
print(list(difflib.unified_diff(a, b, lineterm=""))[2:])  # => ['@@ -1,3 +1,3 @@', '+b', '+c', ' a', '-b', '-a']
print(unified(a, b)[2:])  # => ['@@ -1,3 +1,3 @@', '-a', ' b', '+c', ' a']
```

Todos los bloques comunes miden una línea, y en el empate `find_longest_match` se queda con el que empieza antes en `a`: la `a` inicial, emparejada con la `a` final de `b`. Eso deja todo lo demás fuera del emparejamiento: cuatro cambios donde bastaban dos.

**El *autojunk* de `difflib`.** Si la segunda secuencia tiene 200 elementos o más, `SequenceMatcher` considera «basura» y no empareja ninguna línea que aparezca en más del 1 % de las posiciones (más de `n // 100 + 1` veces), salvo que pases `autojunk=False`. La idea es no sincronizar sobre líneas en blanco o llaves de cierre, y en ficheros de código suele acertar. Pero con datos repetitivos se lleva por delante todo: con dos listas de 1000 líneas aleatorias sacadas de 50 valores distintos, en la máquina del autor (CPython 3.14, la mejor de tres ejecuciones, máquina cargada):

```text
                             cambios    tiempo
diff de este proyecto          1514     216 ms   (y unos 100 MB de pico, por guardar los frentes)
difflib, autojunk=False        1868     6,6 ms
difflib, por defecto           2000     0,14 ms  (todas las líneas son "populares": ningún emparejamiento)
```

Ahí se ve el precio de cada diseño. Myers garantiza el mínimo, pero su O((n + m)·D) se dispara cuando D es grande, y esta versión, además, guarda O(D²) de frentes. `difflib` es cuadrático en el peor caso, aunque con atajos, y no garantiza el mínimo. En el caso para el que existen los diffs, dos versiones de un mismo fichero con pocos cambios, Myers gana: con 20 000 líneas y 20 cambios, `unified` de este proyecto tarda unos 4 ms y `difflib.unified_diff`, unos 15 ms.

**Git tampoco es Myers puro.** Su documentación (`git help diff`) describe `myers` como «el algoritmo voraz básico», el que usa por defecto, y ofrece `--minimal` para «gastar tiempo extra en asegurarse de que se produce el diff más pequeño posible»: la implementación de git (xdiff) corta la búsqueda con heurísticas cuando el coste se dispara, a cambio de no garantizar el mínimo en esos casos. Además ofrece `--patience` y `--histogram`, y por defecto aplica la heurística de sangrado (`--indent-heuristic`), que desliza los trozos ambiguos para que empiecen y acaben donde una persona lo haría (por ejemplo, que una función añadida empiece en su `def` y no en la línea en blanco de antes). Un diff mínimo no es necesariamente el más legible, y por eso existen todas estas opciones.

**Por qué importa al revisar código.** Cuando un asistente de IA te devuelve un fichero entero reescrito, el diff es tu única forma razonable de saber qué ha tocado. Si el diff te parece enorme para un cambio pequeño, suele ser por espacios o finales de línea cambiados (prueba `git diff -w`) o porque ha movido bloques: un diff línea a línea ve un bloque movido como un borrado y una inserción, y `git diff --color-moved` existe precisamente para eso.
