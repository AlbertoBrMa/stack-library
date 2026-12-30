# Proyecto: un resolvedor de circuitos disperso

En el capítulo 11 de *Circuitos* escribiste un simulador de continua: leía una netlist, montaba el sistema con el análisis nodal modificado (MNA) en una matriz llena y lo resolvía con eliminación gaussiana. Funciona de maravilla con diez nodos. Con diez mil no arrancaría: la matriz llena ocuparía 800 MB, la eliminación haría unas 7·10¹¹ operaciones, y casi todas serían multiplicaciones por cero, porque en un circuito cada nodo toca a dos, tres o cuatro vecinos y el resto de su fila son ceros.

En este proyecto vas a escribir la versión que usan los simuladores de verdad: una **matriz dispersa** que solo guarda lo que no es cero, el **estampado** de cada componente en ella, una **factorización LU dispersa** con pivoteo por umbral que cuenta el **relleno** (los ceros que se convierten en no ceros al eliminar) y las operaciones, una resolución que reutiliza la factorización para muchos lados derechos y una heurística de **grado mínimo** para elegir el orden de eliminación. Lo contrastarás con el puente de referencia, con una rejilla de 144 nodos y con ngspice. Repasa antes los capítulos 5 (eliminación y pivoteo), 6 (LU, PA = LU y resolver muchas veces) y 8 (condicionamiento), el capítulo 11 de *Circuitos* (el MNA y el convenio de signos de SPICE) y el capítulo 4 de *Sistemas eléctricos de potencia* (el relleno y el orden de Tinney).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA: el objetivo es que la LU dispersa salga de tus manos, con sus errores. Escribe una etapa, llama a `comprobar` y no pases a la siguiente hasta que la prueba de esa etapa no falle. Las pistas están plegadas: ábrelas solo si te atascas, y lee la solución al final, para compararla con la tuya.

## Qué vas a construir

Cinco piezas: la clase `Dispersa` y las funciones `montar_mna`, `factorizar`, `resolver` y `grado_minimo`. Los elementos se dan como tuplas `(nombre, nodo1, nodo2, valor)`, con el tipo en la primera letra del nombre, como en SPICE (sin leer la netlist: eso ya lo hiciste en *Circuitos*), y el nodo `"0"` es la masa. Así se usará al final:

```py
puente = [("V1", "p", "0", 9.0), ("Rs", "p", "t", 100.0), ("R1", "t", "a", 1000.0),
          ("R2", "a", "0", 2200.0), ("R3", "t", "b", 2200.0), ("R4", "b", "0", 1000.0),
          ("R5", "a", "b", 4700.0)]
A, b, incognitas = montar_mna(puente)
print(incognitas)        # ['V(a)', 'V(b)', 'V(p)', 'V(t)', 'I(V1)']
lu = factorizar(A, grado_minimo(A))
x = resolver(lu, b)
print(dict(zip(incognitas, (round(v, 6) for v in x))))
# {'V(a)': 5.452174, 'V(b)': 3.0, 'V(p)': 9.0, 'V(t)': 8.452174, 'I(V1)': -0.005478}
print(lu.relleno, lu.operaciones)
for pila in (6.0, 12.0):                     # la misma factorización, otro lado derecho
    print(resolver(lu, b[:-1] + [pila])[3])
```

Las incógnitas son las tensiones de los nodos, ordenadas por nombre, seguidas de las corrientes de las fuentes de tensión en el orden de la lista. La corriente de una fuente es la que **entra por su terminal positivo** (el convenio de SPICE), así que una pila que da energía tiene corriente negativa: −5,478 mA en el puente.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(Dispersa, montar_mna, factorizar, resolver, grado_minimo)` cuando tengas una etapa terminada. Van en orden: hasta que no tengas una pieza, pasa otra cualquiera en su lugar y las pruebas fallarán al llegar a ella. `rejilla(k)` construye una malla de k × k nodos unidos por resistencias de 1 kΩ, con una fuente de 1 V en una esquina y 1 kΩ a masa en la opuesta.

```python
def comprobar(Dispersa, montar_mna, factorizar, resolver, grado_minimo):
    def falla(excepcion, funcion, *args):
        try:
            funcion(*args)
        except excepcion:
            return True
        return False

    def cerca(x, y, tol):
        return len(x) == len(y) and all(abs(a - b) <= tol * max(1.0, abs(b)) for a, b in zip(x, y))

    def rejilla(k):
        def nombre(r, c):
            return f"n{r:02d}_{c:02d}"
        elementos = [("V1", nombre(0, 0), "0", 1.0), ("Rc", nombre(k - 1, k - 1), "0", 1000.0)]
        for r in range(k):
            for c in range(k):
                if c + 1 < k:
                    elementos.append((f"Rh{r}_{c}", nombre(r, c), nombre(r, c + 1), 1000.0))
                if r + 1 < k:
                    elementos.append((f"Rv{r}_{c}", nombre(r, c), nombre(r + 1, c), 1000.0))
        return elementos

    puente = [("V1", "p", "0", 9.0), ("Rs", "p", "t", 100.0), ("R1", "t", "a", 1000.0),
              ("R2", "a", "0", 2200.0), ("R3", "t", "b", 2200.0), ("R4", "b", "0", 1000.0),
              ("R5", "a", "b", 4700.0)]
    exacta = [627 / 115, 3.0, 9.0, 972 / 115, -(9 - 972 / 115) / 100]

    # Etapa 1: la matriz dispersa
    M = Dispersa(3)
    M.sumar(0, 0, 2.0)
    M.sumar(0, 0, 1.0)
    M.sumar(2, 1, -4.0)
    assert M[0, 0] == 3.0 and M[2, 1] == -4.0 and M[1, 2] == 0.0
    assert M.no_nulos() == 2 and M.filas[1] == {}
    assert M.por_vector([1.0, 2.0, 3.0]) == [3.0, 0.0, -8.0]

    # Etapa 2: estampar el MNA
    A, b, incognitas = montar_mna(puente)
    assert incognitas == ["V(a)", "V(b)", "V(p)", "V(t)", "I(V1)"]
    assert A.no_nulos() == 14 and b == [0.0, 0.0, 0.0, 0.0, 9.0]
    assert abs(A[3, 3] - (1 / 100 + 1 / 1000 + 1 / 2200)) < 1e-15 and A[4, 4] == 0.0
    assert A[2, 4] == A[4, 2] == 1.0 and A[0, 1] == A[1, 0] == -1 / 4700
    assert montar_mna([("I1", "0", "x", 2e-3), ("R1", "x", "0", 1e3)])[1] == [2e-3]
    assert falla(ValueError, montar_mna, [("R1", "a", "0", 0.0)])
    assert falla(ValueError, montar_mna, [("L1", "a", "0", 1e-3)])

    # Etapa 3: la LU dispersa con pivoteo por umbral
    lu = factorizar(A)
    assert cerca(resolver(lu, b), exacta, 1e-12)
    assert lu.relleno >= 0 and lu.operaciones > 0
    assert falla(ValueError, factorizar, montar_mna([("R1", "a", "b", 1e3)])[0])
    assert falla(ValueError, factorizar, A, [0, 1, 2, 3])

    # Etapa 4: una factorización, muchos lados derechos
    for pila in (1.0, 4.5, 12.0):
        assert cerca(resolver(lu, b[:4] + [pila]), [v * pila / 9 for v in exacta], 1e-12)
    assert b == [0.0, 0.0, 0.0, 0.0, 9.0], "resolver no puede cambiar b"
    G, i, nombres = montar_mna(rejilla(12))
    x = resolver(factorizar(G), i)
    assert max(abs(r - bi) for r, bi in zip(G.por_vector(x), i)) < 1e-15
    assert x[0] == 1.0 and 0 < x[nombres.index("V(n11_11)")] < 1

    # Etapa 5: el orden de eliminación
    orden = grado_minimo(G)
    assert sorted(orden) == list(range(G.n))
    natural, minimo = factorizar(G), factorizar(G, orden)
    assert minimo.relleno < 0.75 * natural.relleno and minimo.operaciones < natural.operaciones
    assert cerca(resolver(minimo, i), x, 1e-9)
    estrella = [("I1", "0", "c", 1e-3)] + [(f"R{k}", "c", f"h{k}", 1e3) for k in range(1, 7)]
    estrella += [(f"Rt{k}", f"h{k}", "0", 1e3) for k in range(1, 7)]
    S = montar_mna(estrella)[0]
    assert grado_minimo(S).index(0) >= 5 and factorizar(S, grado_minimo(S)).relleno == 0
    assert factorizar(S, umbral=1.0).relleno == 30 and factorizar(S).relleno < 30
    return "todas las pruebas superadas"
```

## Etapa 1: la matriz dispersa

Una matriz dispersa guarda solo las entradas distintas de cero, con su posición. Hay muchas formas de hacerlo; la más sencilla para lo que viene es **un diccionario por fila**: `filas[i]` es un `dict` que lleva cada columna j a su valor aᵢⱼ, y una fila sin nada es un diccionario vacío. Escribe la clase `Dispersa(n)` con:

- `filas`, la lista de los n diccionarios;
- `sumar(i, j, valor)`, que **suma** el valor a lo que haya en (i, j) (o lo crea): estampar componentes es acumular, porque dos resistencias que tocan el mismo nodo suman sus conductancias en la misma casilla;
- `m[i, j]`, que devuelve el valor o 0,0 si la casilla no está guardada (en Python, `__getitem__` recibe la tupla `(i, j)`);
- `no_nulos()`, cuántas casillas hay guardadas;
- `por_vector(x)`, el producto A·**x**, recorriendo solo lo guardado.

El producto cuesta una multiplicación y una suma por casilla guardada, no por casilla de la matriz: con la rejilla de 144 nodos de las pruebas, unas 1300 operaciones en lugar de las 42.000 de la matriz llena.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué un diccionario por fila y no uno solo con claves (i, j)?</summary>

Un diccionario con claves `(i, j)` sirve para guardar y consultar, pero la eliminación trabaja **por filas**: resta a una fila un múltiplo de otra, y para eso necesita recorrer las casillas de una fila sin mirar el resto de la matriz. Con un diccionario por fila, recorrer la fila i es `filas[i].items()`, y su coste es el número de casillas que tiene. Es la idea del formato **CSR** (*compressed sparse row*) de las bibliotecas, que guarda lo mismo en tres arrays (valores, columnas y dónde empieza cada fila) y es más compacto, pero no deja insertar casillas nuevas a mitad de la eliminación, que es justo lo que va a pasar con el relleno.
</details>

## Etapa 2: estampar el MNA

`montar_mna(elementos)` devuelve la matriz (una `Dispersa`), el lado derecho **b** (una lista) y los nombres de las incógnitas. Numera primero los nodos distintos de `"0"`, ordenados por nombre (`"V(a)"`, `"V(b)"`…), y después una corriente por cada fuente de tensión (`"I(V1)"`…), en el orden en que aparecen. La masa no tiene número.

Cada elemento suma a la matriz y al lado derecho un patrón fijo que solo depende de sus nodos, su **estampado**:

![Tres estampados del análisis nodal modificado. A la izquierda, una resistencia entre los nodos i y j con conductancia g = 1/R: una matriz de dos por dos en las filas y columnas i y j con +g en la diagonal y −g fuera de ella, las cuatro casillas resaltadas. En el centro, una fuente de tensión V de i (positivo) a j (negativo) con su corriente como incógnita k: una matriz de tres por tres en las filas y columnas i, j y k con +1 en (i, k) y en (k, i), −1 en (j, k) y en (k, j), la casilla (k, k) vacía, y el lado derecho b con V en la fila k; una nota avisa de que la casilla (k, k) es un cero y hay que pivotar. A la derecha, una fuente de corriente I que sale de i y entra en j: solo cambia el lado derecho, con −I en la fila i y +I en la fila j.](figures/09-mna-stamps.svg "Cada componente se estampa mirando solo sus nodos")

- **Resistencia** R entre i y j: g = 1/R suma en (i, i) y (j, j) y resta en (i, j) y (j, i). Es el patrón del capítulo 9 de *Circuitos*.
- **Fuente de corriente** I de i a j: con el convenio de SPICE, la corriente sale del nodo i, atraviesa la fuente y entra en el nodo j, así que b[i] baja I y b[j] sube I. La matriz no cambia.
- **Fuente de tensión** V de i (positivo) a j (negativo), con su corriente como incógnita k: la columna k lleva +1 en la fila i y −1 en la fila j (esa corriente entra por el positivo, así que **sale** del nodo i hacia la fuente y aparece en la ley de corrientes de i), y la fila k es la ecuación Vᵢ − Vⱼ = V, con +1 en la columna i, −1 en la j y V en b[k].

Si un nodo es la masa, su fila y su columna no existen: se salta lo que caería en ellas. Lanza `ValueError` si una resistencia no es positiva o si el tipo de elemento no es R, V ni I.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo evito un `if` para la masa en cada estampado?</summary>

Usa `indice.get(nodo)` sobre un diccionario de nombres a números que no contenga `"0"`: para la masa devuelve `None`. Luego escribe una función auxiliar `sumar(fila, columna, valor)` que no haga nada si alguno de los dos es `None`. Cada estampado se queda en cuatro llamadas siempre iguales, sin casos especiales. Fíjate también en que la fila y la columna de una fuente de tensión son la misma pareja de números: la matriz del MNA es **simétrica**, aunque no definida positiva (tiene un cero en la diagonal, que es lo que detectaba Cholesky en el capítulo 6).
</details>

## Etapa 3: la LU dispersa

`factorizar(A, orden=None, umbral=0.1)` hace la eliminación de los capítulos 5 y 6 sobre las filas dispersas y devuelve un objeto con todo lo que hará falta para resolver, más dos atributos: `relleno` y `operaciones`. `orden` es la lista de columnas en el orden en que se eliminan (por defecto, 0, 1, 2…); si no es una permutación de las columnas, `ValueError`.

En cada paso, con la columna c que toca:

1. **Candidatas**: las filas aún no usadas como pivote que tienen una casilla guardada en la columna c.
2. **Pivote por umbral**: entre las candidatas cuyo |a| es al menos `umbral` veces el mayor |a| de la columna, elige la de **menos casillas** (en un empate, la de número más bajo). Si no hay candidatas, o el mayor |a| es 0, la matriz es singular: `ValueError`.
3. **Eliminar**: a cada otra candidata i le restas m = aᵢ꜀/aₚ꜀ veces la fila pivote p, casilla a casilla de la fila p; si la fila i no tenía una casilla en esa columna, aparece: es **relleno**. Quita la casilla de la columna c de la fila i.
4. **Guardar** el paso: la fila pivote, la columna, la lista de multiplicadores (i, m) y la fila pivote tal como ha quedado (es una fila de U).

El criterio del paso 2 mezcla las dos preocupaciones de esta parte del libro. Con `umbral = 1` es el pivoteo parcial del capítulo 5: el mayor siempre, multiplicadores con |m| ≤ 1, estable. Con un umbral menor, se acepta un pivote algo más pequeño (|m| ≤ 1/umbral, 10 con el valor por defecto) a cambio de elegir la fila más corta, que es la que menos relleno crea al restarse a las demás. Un valor de 0,1 es un compromiso habitual en las bibliotecas de matrices dispersas: limita el crecimiento de los números (capítulo 8) y deja margen para elegir.

`relleno` es el número de casillas que guarda la factorización (los multiplicadores de L más las filas de U) menos las de A. `operaciones` cuenta, por cada multiplicador, una división y una multiplicación y una resta por cada casilla de la fila pivote fuera de la columna c.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo encuentro las candidatas sin recorrer todas las filas?</summary>

Recorrer las n filas en cada paso cuesta n² en total, que con una matriz dispersa es más que la propia eliminación. Mantén también un índice por columnas: `columnas[j]` es el conjunto de filas activas con una casilla en la columna j. Al crear una casilla de relleno en (i, j), añade i a `columnas[j]`; al quitar la casilla de la columna c de la fila i, quita i de `columnas[c]`; y cuando una fila pasa a ser pivote, quítala de todos los conjuntos de sus columnas, porque ya no está activa. Las candidatas de la columna c son entonces `columnas[c]`. Ordénalas (`sorted`) antes de usarlas: los conjuntos de Python no garantizan un orden, y con el orden fijado el resultado (y el relleno) es siempre el mismo.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿qué hago con una casilla que se queda en 0,0 al restar?</summary>

Déjala guardada. Una casilla que vale cero por casualidad numérica (una cancelación) sigue siendo una casilla de la **estructura**: con otros valores de los componentes no valdría cero. Las bibliotecas reales trabajan así para poder reutilizar la estructura en la siguiente factorización. Lo único que tienes que vigilar es que esa casilla no se elija como pivote (por eso el umbral compara con el mayor |a| y la matriz es singular si ese mayor es 0) y que un multiplicador nulo no haga trabajo inútil.
</details>

## Etapa 4: una factorización, muchos lados derechos

`resolver(lu, b)` devuelve **x** sin modificar **b**. Son las dos sustituciones del capítulo 6, en versión dispersa:

1. **Hacia delante**: copia **b** en **z** y, paso a paso y en el mismo orden de la factorización, aplica cada multiplicador: z[i] −= m·z[p]. Es repetir sobre **b** las restas que la eliminación hizo con las filas.
2. **Hacia atrás**: recorre los pasos al revés; la fila de U del paso que eliminó la columna c tiene casillas en c y en columnas que se eliminaron después, cuyas incógnitas ya conoces, así que x[c] = (z[p] − Σ uⱼ·x[j]) / u꜀.

El coste es de unas dos operaciones por casilla de la factorización: con la rejilla de 144 nodos, unos pocos miles, frente a las decenas de miles de factorizar. Un análisis transitorio (capítulo 6) o un barrido de la pila factorizan una vez y llaman a `resolver` en cada paso.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué z se indexa con el número de fila original y x con el de columna?</summary>

Con pivoteo, la fila que elimina la columna c no es la fila c, sino la p que se eligió en ese paso. Las restas de la eliminación mueven información entre filas (por eso **z** usa los números de fila), y cada fila pivote acaba siendo la ecuación que determina la incógnita de su columna (por eso **x** usa los números de columna). No hace falta construir ninguna permutación: la lista de pasos ya dice qué fila resolvió qué columna. Es el equivalente disperso de la lista `perm` del capítulo 6.
</details>

## Etapa 5: el orden de eliminación

El relleno depende del orden en que se eliminan las columnas (capítulo 4 de *Sistemas eléctricos de potencia*), y en una rejilla la diferencia se ve:

![Dos patrones de matrices de 36 por 36, las de una rejilla de 6 por 6 nodos, con las filas y columnas en el orden de eliminación. Los puntos azul oscuro son la diagonal, los azul claro las conexiones originales entre nodos vecinos y los amarillos el relleno que crea la factorización. A la izquierda, en orden natural (por filas de la rejilla), la matriz es una banda de anchura 6 y la factorización rellena toda la banda: 250 casillas de relleno. A la derecha, con el orden de grado mínimo, las conexiones originales quedan repartidas por toda la matriz, el relleno se concentra en la esquina de abajo a la derecha, la de los últimos nodos eliminados, y es de 142 casillas.](figures/09-mesh-fill.svg "El orden de grado mínimo deja para el final los nodos más conectados y rellena casi la mitad")

`grado_minimo(A)` devuelve un orden de columnas con la heurística de Tinney del capítulo 4 de *Sistemas eléctricos de potencia*: mira el grafo de la matriz (un nodo por fila; i y j son vecinos si aᵢⱼ o aⱼᵢ está guardada) y repite hasta vaciarlo: elige el nodo con menos vecinos (en un empate, el de número más bajo), apúntalo en el orden, une entre sí a todos sus vecinos (eso es lo que hará la eliminación) y quítalo del grafo.

El orden de las columnas y la elección de las filas pivote son dos decisiones separadas: el orden lo da `grado_minimo` antes de factorizar, mirando solo la estructura; la fila la elige `factorizar` durante la eliminación, mirando los números. En una matriz simétrica y con la diagonal dominante, el pivote casi siempre acaba siendo la diagonal y el relleno es el que predice el grafo; en el MNA, las filas de las fuentes de tensión, con su cero en la diagonal, obligan a veces a pivotar fuera de ella, y el relleno real se aparta un poco del previsto.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué en la estrella de las pruebas el centro se elimina al final, y por qué con `umbral=1` sale más relleno que con el valor por defecto?</summary>

En una estrella, cada hoja tiene un solo vecino (el centro) y el centro los tiene a todos. El grado mínimo elimina primero las hojas, y eliminar una hoja une entre sí a sus vecinos, que es solo el centro: no crea nada. Cuando quedan el centro y una hoja, empatan a un vecino y gana el de número más bajo, el centro; con eso, relleno cero.

En orden natural, el centro (que se llama `c` y va primero por orden alfabético) es la primera columna. Con `umbral=1` el pivote es la fila del centro, la de mayor valor (la suma de las seis conductancias), y restarla a las seis hojas les añade a cada una las otras cinco: 30 casillas de relleno. Con el umbral de 0,1, todas las filas de la columna son aceptables (las hojas tienen −1 mS, una sexta parte del centro) y gana la más corta, una hoja: así la fila larga del centro nunca se resta a nadie, y el relleno baja a la mitad. Es el criterio de **Markowitz** en miniatura: elegir el pivote que menos trabajo y relleno crea, dentro de lo que la estabilidad permite.
</details>

## Contrastar con ngspice

El puente de las pruebas, como netlist de ngspice, da las mismas tensiones y la misma corriente de la pila, con su signo:

```spice
Puente de referencia
V1 p 0 9
Rs p t 100
R1 t a 1k
R2 a 0 2.2k
R3 t b 2.2k
R4 b 0 1k
R5 a b 4.7k
.control
op
print v(t)  $ => 8,45217 V ±0,001 %
print v(a)  $ => 5,45217 V ±0,001 %
print v(b)  $ => 3 V ±0,001 %
print i(V1) $ => -5,47826 mA ±0,001 %
.endc
.end
```

Por dentro, ngspice hace lo mismo que tu programa: estampa cada elemento en una matriz dispersa, ordena y elige los pivotes con un criterio de Markowitz con umbral (es lo que hace Sparse 1.3, de Kenneth Kundert, su resolvedor clásico; con `option klu` usa KLU, que ordena antes y pivota con umbral), factoriza, y en un análisis transitorio o en las iteraciones de Newton de un circuito no lineal reutiliza la estructura y el orden de la primera factorización, porque los valores cambian pero las casillas no.

## Para ir más allá

- **Markowitz completo**: en lugar de elegir el orden de columnas antes y la fila durante, elige en cada paso la casilla (i, j) que minimiza (casillas de la fila − 1)·(casillas de la columna − 1) entre las que pasan el umbral. Es lo que hacen los paquetes de matrices dispersas de los simuladores; compara su relleno con el de tu `grado_minimo` en la rejilla.
- **Refactorizar con la misma estructura**: separa la factorización en una fase **simbólica** (qué casillas habrá, qué orden, qué pivotes) y una **numérica** (los valores). En un transitorio con paso variable o en las iteraciones de Newton, solo se repite la numérica, que no crea casillas ni consulta diccionarios.
- **Disección anidada**: para rejillas grandes, partir la rejilla por la mitad con una fila de nodos, eliminar las dos mitades primero (recursivamente) y la frontera al final da un relleno del orden de n·log n, mejor que el grado mínimo. Es la base de los órdenes de las bibliotecas de elementos finitos.
- **Más elementos**: condensadores con el modelo compañero del capítulo 6 (y el transitorio del puente con una sola factorización), o fuentes dependientes, que rompen la simetría de la matriz.
- **Comparar con SciPy**: en un bloque aparte, monta la misma rejilla con `scipy.sparse` y factorízala con `scipy.sparse.linalg.splu` en distintos órdenes de columnas, como hace el capítulo 4 de *Sistemas eléctricos de potencia*.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa (ábrela solo al terminar)</summary>

```python
class Dispersa:
    def __init__(self, n):
        self.n = n
        self.filas = [{} for _ in range(n)]

    def sumar(self, i, j, valor):
        fila = self.filas[i]
        fila[j] = fila.get(j, 0.0) + valor

    def __getitem__(self, posicion):
        i, j = posicion
        return self.filas[i].get(j, 0.0)

    def no_nulos(self):
        return sum(len(fila) for fila in self.filas)

    def por_vector(self, x):
        return [sum(v * x[j] for j, v in fila.items()) for fila in self.filas]


def _indices(elementos):
    nodos = sorted({n for _, a, b, _ in elementos for n in (a, b)} - {"0"})
    fuentes = [nombre for nombre, *_ in elementos if nombre[0].upper() == "V"]
    indice = {nodo: k for k, nodo in enumerate(nodos)}
    for k, nombre in enumerate(fuentes):
        indice[nombre] = len(nodos) + k
    return indice, [f"V({n})" for n in nodos] + [f"I({f})" for f in fuentes]


def montar_mna(elementos):
    indice, incognitas = _indices(elementos)
    n = len(incognitas)
    A, b = Dispersa(n), [0.0] * n

    def sumar(fila, columna, valor):
        if fila is not None and columna is not None:
            A.sumar(fila, columna, valor)

    for nombre, n1, n2, valor in elementos:
        i, j = indice.get(n1), indice.get(n2)
        tipo = nombre[0].upper()
        if tipo == "R":
            if valor <= 0:
                raise ValueError(f"{nombre}: la resistencia tiene que ser positiva")
            g = 1 / valor
            sumar(i, i, g); sumar(j, j, g); sumar(i, j, -g); sumar(j, i, -g)
        elif tipo == "I":
            if i is not None:
                b[i] -= valor
            if j is not None:
                b[j] += valor
        elif tipo == "V":
            k = indice[nombre]
            sumar(i, k, 1.0); sumar(k, i, 1.0); sumar(j, k, -1.0); sumar(k, j, -1.0)
            b[k] = valor
        else:
            raise ValueError(f"{nombre}: tipo de elemento desconocido")
    return A, b, incognitas


class LU:
    def __init__(self, n, pasos, relleno, operaciones):
        self.n, self.pasos = n, pasos
        self.relleno, self.operaciones = relleno, operaciones


def _pivote(filas, candidatas, c, umbral):
    mayor = max(abs(filas[i][c]) for i in candidatas)
    if mayor == 0:
        raise ValueError("matriz singular")
    aceptables = [i for i in candidatas if abs(filas[i][c]) >= umbral * mayor]
    return min(aceptables, key=lambda i: (len(filas[i]), i))


def _eliminar(filas, columnas, p, c, candidatas):
    multiplicadores, operaciones = [], 0
    for i in candidatas:
        if i == p:
            continue
        m = filas[i].pop(c) / filas[p][c]
        columnas[c].discard(i)
        if m == 0:
            continue
        for j, v in filas[p].items():
            if j != c:
                if j not in filas[i]:
                    filas[i][j] = 0.0
                    columnas[j].add(i)
                filas[i][j] -= m * v
        multiplicadores.append((i, m))
        operaciones += 1 + 2 * (len(filas[p]) - 1)
    return multiplicadores, operaciones


def factorizar(A, orden=None, umbral=0.1):
    n = A.n
    orden = list(range(n)) if orden is None else list(orden)
    if sorted(orden) != list(range(n)):
        raise ValueError("el orden tiene que ser una permutación de las columnas")
    filas = [dict(f) for f in A.filas]
    columnas = [set() for _ in range(n)]
    for i, fila in enumerate(filas):
        for j in fila:
            columnas[j].add(i)
    pasos, operaciones = [], 0
    for c in orden:
        candidatas = sorted(columnas[c])
        if not candidatas:
            raise ValueError("matriz singular")
        p = _pivote(filas, candidatas, c, umbral)
        multiplicadores, ops = _eliminar(filas, columnas, p, c, candidatas)
        operaciones += ops
        for j in filas[p]:
            columnas[j].discard(p)
        pasos.append((p, c, multiplicadores, filas[p]))
    guardados = sum(len(m) + len(u) for _, _, m, u in pasos)
    return LU(n, pasos, guardados - A.no_nulos(), operaciones)


def resolver(lu, b):
    z = [float(v) for v in b]
    for p, _, multiplicadores, _ in lu.pasos:
        for i, m in multiplicadores:
            z[i] -= m * z[p]
    x = [0.0] * lu.n
    for p, c, _, fila in reversed(lu.pasos):
        resto = sum(v * x[j] for j, v in fila.items() if j != c)
        x[c] = (z[p] - resto) / fila[c]
    return x


def grado_minimo(A):
    vecinos = {i: set() for i in range(A.n)}
    for i, fila in enumerate(A.filas):
        for j in fila:
            if i != j:
                vecinos[i].add(j)
                vecinos[j].add(i)
    orden = []
    while vecinos:
        v = min(vecinos, key=lambda k: (len(vecinos[k]), k))
        conectados = vecinos.pop(v)
        for a in conectados:
            vecinos[a] |= conectados - {a}
            vecinos[a].discard(v)
        orden.append(v)
    return orden


print(comprobar(Dispersa, montar_mna, factorizar, resolver, grado_minimo))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **El orden importa, y se mide.** Con la rejilla de 12 × 12 de las pruebas (145 incógnitas: 144 nodos y la corriente de la fuente), el orden natural, el de grado mínimo y uno al azar dan:

```python
import random

G, i, nombres = montar_mna([("V1", "n00_00", "0", 1.0), ("Rc", "n11_11", "0", 1000.0)]
                           + [(f"Rh{r}_{c}", f"n{r:02d}_{c:02d}", f"n{r:02d}_{c + 1:02d}", 1000.0)
                              for r in range(12) for c in range(11)]
                           + [(f"Rv{r}_{c}", f"n{r:02d}_{c:02d}", f"n{r + 1:02d}_{c:02d}", 1000.0)
                              for r in range(11) for c in range(12)])
azar = list(range(G.n))
random.Random(2026).shuffle(azar)
for nombre, orden in (("natural", None), ("grado mínimo", grado_minimo(G)), ("al azar", azar)):
    lu = factorizar(G, orden)
    print(nombre, lu.relleno, lu.operaciones)
print(G.n, G.no_nulos(), (4 * G.n**3 - 3 * G.n**2 - G.n) // 6)  # => 145 674 2021880
print(round(resolver(factorizar(G, grado_minimo(G)), i)[nombres.index("V(n11_11)")], 6))  # => 0.235681
```

```text
natural 2366 32752
grado mínimo 1340 17161
al azar 2670 54167
```

La matriz tiene 674 casillas de las 21.025 posibles (un 3 %). El orden natural rellena 2366 y hace 32.752 operaciones; el de grado mínimo, 1340 y 17.161, casi la mitad; uno al azar, 54.167. Las tres están a dos órdenes de magnitud de los 2.021.880 de la eliminación densa del capítulo 5. Y la esquina opuesta a la fuente queda a 0,2357 V.

- **Pivoteo y relleno tiran en sentidos opuestos.** El umbral de 0,1 deja elegir la fila más corta entre las aceptables; con `umbral=1` el pivoteo es el parcial de siempre y el relleno de la estrella se dobla. La fila de una fuente de tensión, con su cero en la diagonal, solo puede ser pivote de las columnas de sus nodos, y el umbral decide cuándo: es lo que hace que el MNA funcione sin tratar las fuentes aparte.
- **La estructura no se borra.** Las casillas que se anulan por cancelación se quedan, así que el relleno y las operaciones dependen solo de la estructura y del orden, no de la suerte con los valores. La prueba del nodo flotante funciona por eso: la casilla que queda en la columna del segundo nodo existe, vale exactamente 0, y `_pivote` lo detecta.
- **Cada paso guarda una referencia a la fila pivote**, no una copia: esa fila ya no cambia (deja de ser candidata), así que se puede compartir. Es la fila de U, y `resolver` la usa tal cual.
- **El grafo de `grado_minimo` mira A + Aᵀ.** En el MNA la matriz es simétrica en estructura, pero con fuentes dependientes no lo sería, y una casilla guardada en (i, j) sin su pareja (j, i) también crea relleno al eliminar.

</details>
