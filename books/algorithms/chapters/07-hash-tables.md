# Tablas hash

Una tabla hash promete lo que parece imposible: buscar una clave entre millones en un tiempo que no depende de cuántas haya. Es lo que hay detrás de `dict` y `set`, de la caché de tu API, de los índices hash de PostgreSQL y de la deduplicación de eventos. Su idea básica ya la conoces del capítulo 8 de *Python por dentro*, y en su capítulo 9 programaste una con sondeo lineal, lápidas y el diseño compacto de CPython. Este capítulo va por debajo de esa promesa: **por qué** funciona, cuánto cuesta exactamente según lo llena que esté, qué alternativas hay al sondeo lineal y por qué un atacante puede convertirla en una lista y tumbarte el servidor.

Al terminar sabrás calcular con probabilidades sencillas cuántas colisiones esperar, por qué la tabla de un `dict` no se llena más de dos tercios, cuándo conviene borrar sin lápidas y qué es SipHash y por qué Python lo usa para las cadenas, pero no para los enteros.

Como el hash de las cadenas cambia en cada ejecución de Python (lo verás al final), los ejemplos usan claves enteras, cuyo hash es fijo.

## De la clave a la casilla

Una tabla hash es un array de m **casillas** (o cubetas) y una **función hash** h que convierte cada clave en un número. La clave k va a la casilla `h(k) mod m`. Buscar es calcular la casilla y mirar allí: si la función reparte bien las claves, cada casilla tiene muy pocas y la búsqueda es O(1).

Lo que se le pide a una función hash:

- **Determinista y coherente con la igualdad**: si `a == b`, `h(a) == h(b)`. Es el contrato de `__hash__` y `__eq__` del capítulo 8 de *Python por dentro*.
- **Que reparta**: claves parecidas (`"usuario1"`, `"usuario2"`) deben ir a casillas sin relación. Cada bit del resultado debería depender de todos los bits de la clave.
- **Rápida**: se calcula en cada operación.

El reparto no depende solo de h, también de cómo se reduce a m casillas. Con m potencia de dos, `mod m` se queda con los bits bajos del hash, y si los datos tienen estructura en esos bits, colisionan todos. En CPython, el hash de un entero pequeño es el propio entero, así que esto se ve sin trucos:

```python
def ocupacion(claves, m):
    """Casillas distintas que se usan y cuántas claves caen en la más llena."""
    cuenta = {}
    for k in claves:
        cuenta[k % m] = cuenta.get(k % m, 0) + 1
    return len(cuenta), max(cuenta.values())

alineadas = [16 * i for i in range(100)]   # direcciones de memoria, ids que avanzan de 16 en 16
print(ocupacion(alineadas, 16))  # => (1, 100)
print(ocupacion(alineadas, 17))  # => (17, 6)
```

Cien claves múltiplos de 16 en una tabla de 16: todas a la casilla 0. Con 17 casillas, un número primo, se reparten por todas, porque un primo no comparte factores con el paso de los datos. Por eso muchas tablas de libro usan tamaños primos. Las implementaciones reales prefieren potencias de dos (calcular `h & (m − 1)` es mucho más barato que dividir) y lo compensan mezclando bien los bits del hash o, como CPython, usando también los bits altos al buscar (lo verás más abajo).

El hash de los enteros en CPython es el resto de dividir entre un primo de Mersenne, 2⁶¹ − 1, con un caso raro: −1 está reservado en C para señalar errores, así que `hash(-1)` vale −2.

```python
import sys

print(hash(42), hash(-1), hash(2**61 - 1), hash(2**61))  # => 42 -2 0 1
print(sys.hash_info.modulus == 2**61 - 1)  # => True
```

Para las cadenas, CPython usa SipHash con una clave secreta aleatoria; lo verás al final del capítulo.

## Las colisiones son inevitables

Si hay más claves posibles que casillas (siempre: hay infinitas cadenas), dos claves distintas tienen que acabar en la misma casilla alguna vez: es el **principio del palomar**. Lo sorprendente es lo **pronto** que aparecen, mucho antes de que la tabla esté llena.

Para medirlo hace falta un poco de probabilidad. La probabilidad de un suceso es un número entre 0 (imposible) y 1 (seguro); si dos sucesos son independientes, la probabilidad de que pasen los dos es el producto. Supón que la función hash reparte como el azar: cada clave cae en cualquiera de las m casillas con probabilidad 1/m, sin depender de las demás. La primera clave no puede chocar con nadie. La segunda evita a la primera con probabilidad (m − 1)/m. La tercera evita a las dos anteriores con probabilidad (m − 2)/m. Y así: la probabilidad de que n claves no choquen **nunca** es el producto

(m − 1)/m × (m − 2)/m × … × (m − n + 1)/m

```python
def prob_sin_colision(n, m):
    p = 1.0
    for i in range(n):
        p *= (m - i) / m
    return p

print(round(1 - prob_sin_colision(23, 365), 3))  # => 0.507
print(round(1 - prob_sin_colision(1000, 1_000_000), 3))  # => 0.393
```

Es la **paradoja del cumpleaños**: con solo 23 personas, ya es más probable que no que dos cumplan años el mismo día. Y con mil claves en un millón de casillas (la tabla al 0,1 %), hay un 39 % de probabilidad de al menos una colisión. Las colisiones no son un accidente que una buena función evite: son seguras, y el diseño de la tabla tiene que contar con ellas.

Más útil que «¿habrá alguna?» es «¿cuántas habrá?». Aquí entra la **esperanza** (o valor esperado): la media de un valor aleatorio si repitieras el experimento muchísimas veces. Su propiedad más útil es que **la esperanza de una suma es la suma de las esperanzas**, aunque los sumandos no sean independientes. Hay n(n − 1)/2 parejas de claves (la suma del capítulo 2), y cada pareja choca con probabilidad 1/m, así que el número esperado de parejas que chocan es **n(n − 1)/(2m)**. Con 23 personas, 23 × 22 / 730 ≈ 0,69 parejas; con mil claves en un millón de casillas, unas 0,5.

## Encadenamiento: una lista por casilla

La forma más directa de convivir con las colisiones es que cada casilla guarde una **lista** de las claves que caen en ella. Es el **encadenamiento** (*separate chaining*). Insertar es añadir a la lista de su casilla; buscar es recorrer esa lista comparando.

![Diagrama de una tabla hash con encadenamiento de 8 casillas, numeradas de 0 a 7 en vertical. Cada casilla apunta a una cadena de nodos o está vacía. La casilla 0 tiene la cadena 16, 40; la casilla 1, el nodo 9; la casilla 2 está vacía; la casilla 3, la cadena 3, 27, 11; la casilla 4 está vacía; la casilla 5, el nodo 21; la casilla 6, el nodo 30; la casilla 7 está vacía. Cada clave está en la casilla de su resto al dividir entre 8.](figures/07-chaining.svg "Encadenamiento: cada casilla guarda la lista de las claves que caen en ella")

El coste depende del **factor de carga** α = n/m: claves por casilla. Si el hash reparte como el azar, la longitud esperada de cada cadena es exactamente α (cada una de las n claves cae en una casilla concreta con probabilidad 1/m; sumando, n/m). Por tanto:

- Una búsqueda **sin éxito** recorre una cadena entera: α comparaciones de media.
- Una búsqueda **con éxito** recorre, de media, la mitad de las claves que se insertaron antes que la buscada en su cadena, más ella misma: unas 1 + α/2.

Con m proporcional a n (redimensionando como en el capítulo 5 para mantener α acotado), las dos son O(1) de media. Una tabla instrumentada para contar comparaciones:

```python
import random

class TablaEncadenada:
    def __init__(self, m):
        self.cubetas = [[] for _ in range(m)]
        self.comparaciones = 0

    def _cubeta(self, clave):
        return self.cubetas[hash(clave) % len(self.cubetas)]

    def meter(self, clave, valor):
        cubeta = self._cubeta(clave)
        for i, (k, _) in enumerate(cubeta):
            if k == clave:
                cubeta[i] = (clave, valor)
                return
        cubeta.append((clave, valor))

    def buscar(self, clave):
        for k, v in self._cubeta(clave):
            self.comparaciones += 1
            if k == clave:
                return v
        raise KeyError(clave)

def medir_encadenada(alfa, m=1000, semilla=1):
    azar = random.Random(semilla)
    n = int(alfa * m)
    claves = azar.sample(range(10**12), 2 * n)       # n dentro y n que no están
    tabla = TablaEncadenada(m)
    for k in claves[:n]:
        tabla.meter(k, True)
    for k in claves[:n]:
        tabla.buscar(k)
    exito, tabla.comparaciones = tabla.comparaciones / n, 0
    for k in claves[n:]:
        try:
            tabla.buscar(k)
        except KeyError:
            pass
    fracaso = tabla.comparaciones / n
    return round(exito, 2), round(fracaso, 2), max(len(c) for c in tabla.cubetas)

print([medir_encadenada(a) for a in (0.5, 1, 2)])  # => [(1.24, 0.46, 5), (1.47, 0.94, 6), (1.95, 2.03, 7)]
```

Las medidas siguen a la teoría: con α = 1, 1,47 comparaciones con éxito (teoría: 1,5) y 0,94 sin éxito (teoría: 1). El tercer número es la cadena más larga: con mil claves en mil casillas, la peor tiene 6, aunque la media sea 1. Se puede demostrar que la más larga crece como log n / log log n, muy despacio; pero existe, y una función hash mala o un atacante pueden hacer que todas las claves vayan a la misma, con O(n) por búsqueda.

El encadenamiento es lo que usa `HashMap` de Java (factor de carga máximo 0,75 por defecto), con un refinamiento defensivo: si una cadena llega a 8 nodos (`TREEIFY_THRESHOLD` en el código de OpenJDK) y la tabla tiene al menos 64 casillas, la convierte en un árbol rojo-negro (capítulo 14), de modo que el peor caso de esa casilla pasa de O(n) a O(log n). Su punto débil es la memoria y la caché: cada clave es un nodo aparte con su puntero, el mismo problema de la lista enlazada del capítulo 6.

## Direccionamiento abierto: lineal, cuadrático y doble

La alternativa es guardar las claves **en el propio array**: si la casilla está ocupada, se prueba otra, siguiendo una secuencia fija para cada clave, hasta encontrar la clave o un hueco. Es el **direccionamiento abierto**, el que usa CPython. Cada casilla mirada es un **sondeo**. La secuencia la decide la estrategia:

- **Lineal**: h, h + 1, h + 2… Es la que programaste en el capítulo 9 de *Python por dentro*. Recorre memoria seguida (buena para la caché), pero forma **racimos**: un grupo de casillas ocupadas seguidas atrae más claves (cualquiera que caiga en el racimo acaba al final de él), y el racimo crece. Es el *clustering* primario.
- **Cuadrática**: h, h + 1, h + 3, h + 6… (sumando 1, 2, 3…, los números triangulares i(i + 1)/2). Salta cada vez más lejos y deshace los racimos, pero dos claves que empiezan en la misma casilla siguen la misma secuencia: *clustering* secundario.
- **Doble hash**: h₁, h₁ + h₂, h₁ + 2h₂… con un paso h₂ que sale de **otra** función hash. Dos claves que empiezan igual casi nunca tienen el mismo paso: se comporta casi como si cada clave probara casillas al azar.

![Tres filas de 16 casillas, numeradas de 0 a 15, que muestran el orden en que cada estrategia prueba casillas para una clave cuya casilla inicial es la 3; las casillas 3, 4, 5, 6, 8 y 13 ya están ocupadas por otras claves. Sondeo lineal: prueba 3, 4, 5, 6 y 7, y se queda en la 7, en el quinto intento. Sondeo cuadrático: prueba 3, 4, 6 y 9, y se queda en la 9, en el cuarto intento. Doble hash con paso 5: prueba 3, 8 y 13, todas ocupadas, y se queda en la 2, en el cuarto intento. Las casillas ocupadas van en amarillo, la casilla donde se queda la clave en azul, y el número dentro de cada casilla probada indica el orden del sondeo.](figures/07-probe-sequences.svg "Las tres secuencias de sondeo a partir de la misma casilla, con las mismas casillas ocupadas")

Hay una condición que no puede fallar: la secuencia tiene que visitar **todas** las casillas, o una inserción podría no encontrar hueco aunque lo haya. Con m potencia de dos, los números triangulares la cumplen y los cuadrados i² no; y en el doble hash, el paso tiene que ser primo con m (con m potencia de dos, basta con que sea impar):

```python
print(sorted({i * (i + 1) // 2 % 16 for i in range(16)}) == list(range(16)))  # => True
print(sorted({i * i % 16 for i in range(16)}))  # => [0, 1, 4, 9]
print(sorted({5 * i % 16 for i in range(16)}) == list(range(16)))  # => True
```

Con i², una clave que empieza en la casilla 0 de una tabla de 16 solo puede probar 4 casillas. Una tabla instrumentada con las tres estrategias:

```python
def secuencia(estrategia, clave, m):
    h1 = clave % m
    h2 = (clave // m) % m | 1                  # otra parte de la clave, forzada a impar
    for i in range(m):
        if estrategia == "lineal":
            yield (h1 + i) % m
        elif estrategia == "cuadrático":
            yield (h1 + i * (i + 1) // 2) % m
        else:
            yield (h1 + i * h2) % m

class TablaAbierta:
    def __init__(self, m, estrategia):
        self.casillas = [None] * m
        self.estrategia = estrategia
        self.sondeos = 0

    def meter(self, clave):
        for i in secuencia(self.estrategia, clave, len(self.casillas)):
            if self.casillas[i] is None or self.casillas[i] == clave:
                self.casillas[i] = clave
                return
        raise RuntimeError("tabla llena")

    def contiene(self, clave):
        for i in secuencia(self.estrategia, clave, len(self.casillas)):
            self.sondeos += 1
            if self.casillas[i] is None:
                return False
            if self.casillas[i] == clave:
                return True
        return False

def medir_abierta(estrategia, alfa, m=4096, semilla=1):
    azar = random.Random(semilla)
    n = int(alfa * m)
    claves = azar.sample(range(10**12), 2 * n)
    tabla = TablaAbierta(m, estrategia)
    for k in claves[:n]:
        tabla.meter(k)
    medias = []
    for grupo in (claves[:n], claves[n:]):       # con éxito y sin éxito
        tabla.sondeos = 0
        for k in grupo:
            tabla.contiene(k)
        medias.append(round(tabla.sondeos / n, 1))
    return tuple(medias)

print([medir_abierta("lineal", a) for a in (0.5, 0.75, 0.9)])  # => [(1.5, 2.7), (2.4, 7.9), (5.9, 50.8)]
print([medir_abierta("cuadrático", a) for a in (0.5, 0.75, 0.9)])  # => [(1.4, 2.2), (2.0, 4.7), (2.9, 12.3)]
print([medir_abierta("doble", a) for a in (0.5, 0.75, 0.9)])  # => [(1.4, 2.1), (1.9, 4.0), (2.6, 10.1)]
```

Cada pareja es (sondeos con éxito, sondeos sin éxito) de media. Donald Knuth calculó en los años sesenta las fórmulas para tablas grandes. Con sondeo lineal, ½(1 + 1/(1 − α)) con éxito y ½(1 + 1/(1 − α)²) sin éxito; con una secuencia que se comporte como el azar (a lo que se acerca el doble hash), (1/α)·ln(1/(1 − α)) y 1/(1 − α):

| α | Lineal (éxito / fracaso) | Azar ideal (éxito / fracaso) |
|---|---|---|
| 0,5 | 1,5 / 2,5 | 1,4 / 2,0 |
| 0,75 | 2,5 / 8,5 | 1,8 / 4,0 |
| 0,9 | 5,5 / 50,5 | 2,6 / 10,0 |

El doble hash clava la columna ideal; el lineal sigue la suya, y el cuadrático queda entre los dos. Lo importante está en la forma de las fórmulas: todas tienen 1 − α en el denominador, y **explotan cuando la tabla se acerca a llena**. La del fracaso lineal va con el cuadrado: a 0,9, unos 50 sondeos por cada búsqueda de una clave que no está. Y a esa carga el resultado baila mucho de una ejecución a otra (con otras semillas he visto entre 4 y 9 sondeos con éxito): los racimos grandes dependen de la suerte.

![Gráfica del número medio de sondeos frente al factor de carga, de 0 a 0,95. Cuatro curvas teóricas: sondeo lineal sin éxito, que sube muy deprisa y se sale de la gráfica, por encima de 12 sondeos, hacia α igual a 0,8; azar ideal sin éxito, 1/(1 − α), que llega a 10 en α igual a 0,9; sondeo lineal con éxito, que llega a 5,5 en 0,9; y azar ideal con éxito, la más baja, que llega a 2,6 en 0,9. Las curvas del sondeo lineal van en azul y las del azar ideal en amarillo; las de búsquedas sin éxito, discontinuas. Puntos con las medidas del capítulo en 0,5, 0,75 y 0,9, sobre sus curvas o muy cerca (la medida lineal sin éxito en 0,9, 50,8, queda fuera de la gráfica). Una línea vertical discontinua marca α igual a 2/3, el límite de dict en CPython.](figures/07-probes-load-factor.svg "Sondeos medios según el factor de carga: todo explota al acercarse a la tabla llena")

Por eso ninguna tabla con direccionamiento abierto se llena del todo: se redimensiona antes, y el coste se amortiza como en el capítulo 5. `dict` crece cuando se agota su capacidad útil, dos tercios de las casillas (`USABLE_FRACTION` en `Objects/dictobject.c`); la tabla nueva se dimensiona para el triple de las claves vivas (`GROWTH_RATE`, que según el propio comentario del código fue el cuádruple hasta la 3.2 y el doble en la 3.3.0). Sin borrados, eso es duplicar; con muchos borrados, la tabla nueva puede incluso ser más pequeña.

## Lo que hace CPython: la recurrencia 5i + 1 y la perturbación

La secuencia de sondeo de `dict` no es ninguna de las tres. Si la tabla tiene m = 2^k casillas, empieza en `i = hash & (m − 1)` y sigue con

i = (5·i + 1 + perturb) mod m, y en cada paso perturb se desplaza 5 bits a la derecha

Sin `perturb`, la recurrencia 5i + 1 módulo una potencia de dos recorre **todas** las casillas antes de repetir (es un generador congruencial de periodo completo):

```python
def ciclo_5i_mas_1(m, i=0):
    visitadas = []
    for _ in range(m):
        visitadas.append(i)
        i = (5 * i + 1) % m
    return visitadas

print(ciclo_5i_mas_1(8))  # => [0, 1, 6, 7, 4, 5, 2, 3]
```

`perturb` empieza valiendo el hash entero y va metiendo en la secuencia sus bits altos, cinco cada vez. Así, dos claves que coinciden en los bits bajos (las que van a la misma casilla inicial, como los múltiplos de 16 del principio) se separan enseguida, porque sus bits altos difieren: arregla el *clustering* secundario que tendría la recurrencia sola. Cuando `perturb` llega a 0, queda la recurrencia pura, que garantiza visitar todo. Los `set` hacen algo más: antes de saltar, prueban hasta 9 casillas contiguas (`LINEAR_PROBES` en `Objects/setobject.c`), para aprovechar la línea de caché, como cuenta el capítulo 8 de *Python por dentro*.

## Borrar: lápidas o desplazar hacia atrás

En direccionamiento abierto no se puede vaciar sin más la casilla de una clave borrada: rompería la secuencia de las claves que pasaron por ella al insertarse. La solución del capítulo 9 de *Python por dentro* es la **lápida**, una marca de «aquí hubo algo» que la búsqueda se salta. Tiene un problema que ese proyecto apuntaba: las lápidas **se acumulan**. Una búsqueda sin éxito solo para en una casilla vacía, y las lápidas no lo son.

Con sondeo lineal hay una alternativa sin lápidas: **desplazar hacia atrás** (el algoritmo R del volumen 3 de Knuth). Al vaciar la casilla `hueco`, se recorre el racimo que la sigue; cada clave del racimo que pueda ocupar el hueco sin quedar «antes» de su casilla de origen se mueve a él, y el hueco pasa a su sitio. La condición es que la casilla de origen de la clave **no** esté en el tramo circular entre el hueco (excluido) y la posición actual de la clave (incluida): si estuviera, moverla la dejaría antes de su origen y la búsqueda no la encontraría.

```python
LAPIDA = object()

def entre(a, x, b):
    """¿Está x en el tramo circular (a, b]?"""
    return a < x <= b if a <= b else x > a or x <= b

class TablaLineal:
    def __init__(self, m):
        self.casillas = [None] * m
        self.sondeos = 0

    def casa(self, clave):
        return clave % len(self.casillas)

    def _buscar(self, clave):
        i = self.casa(clave)
        for _ in range(len(self.casillas)):
            self.sondeos += 1
            c = self.casillas[i]
            if c is None:
                return None
            if c is not LAPIDA and c == clave:
                return i
            i = (i + 1) % len(self.casillas)
        return None

    def meter(self, clave):
        i, hueco = self.casa(clave), None
        for _ in range(len(self.casillas)):
            c = self.casillas[i]
            if c is None:
                break
            if c is LAPIDA:
                hueco = i if hueco is None else hueco   # se reutiliza la primera lápida
            elif c == clave:
                return
            i = (i + 1) % len(self.casillas)
        self.casillas[i if hueco is None else hueco] = clave

    def borrar_con_lapida(self, clave):
        self.casillas[self._buscar(clave)] = LAPIDA

    def borrar_desplazando(self, clave):
        m = len(self.casillas)
        hueco = j = self._buscar(clave)
        self.casillas[hueco] = None
        while self.casillas[j := (j + 1) % m] is not None:
            if not entre(hueco, self.casa(self.casillas[j]), j):
                self.casillas[hueco], self.casillas[j] = self.casillas[j], None
                hueco = j
```

Ahora el experimento: una tabla de 1024 casillas con 512 claves (α = 0,5) que se usa como una caché, borrando una clave y metiendo otra nueva en cada ronda. El número de claves vivas no cambia nunca; mide los sondeos medios de las búsquedas sin éxito y las lápidas que quedan:

```python
def experimento(borrar, rondas, m=1024, semilla=5):
    azar = random.Random(semilla)
    tabla, vivas = TablaLineal(m), []
    for k in azar.sample(range(10**12), m // 2):
        tabla.meter(k)
        vivas.append(k)
    for _ in range(rondas):
        borrar(tabla, vivas.pop(azar.randrange(len(vivas))))
        nueva = azar.randrange(10**12)
        tabla.meter(nueva)
        vivas.append(nueva)
    tabla.sondeos = 0
    for _ in range(2000):
        tabla._buscar(azar.randrange(10**12))      # claves que no están
    media = round(tabla.sondeos / 2000, 1)
    lapidas = sum(c is LAPIDA for c in tabla.casillas)
    intactas = all(tabla._buscar(k) is not None for k in vivas)
    return media, lapidas, intactas

rondas = (0, 500, 2000, 8000)
con_lapidas = [experimento(TablaLineal.borrar_con_lapida, r) for r in rondas]
desplazando = [experimento(TablaLineal.borrar_desplazando, r) for r in rondas]
print(con_lapidas)  # => [(2.3, 0, True), (7.3, 308, True), (62.1, 499, True), (1024.0, 512, True)]
print(desplazando)  # => [(2.3, 0, True), (2.5, 0, True), (2.3, 0, True), (2.5, 0, True)]
```

Cada terna es (sondeos medios sin éxito, lápidas, si se siguen encontrando todas las claves vivas), tras 0, 500, 2000 y 8000 rondas. Con lápidas, la tabla tiene siempre 512 claves vivas, pero cada borrado deja una marca y las búsquedas sin éxito pasan de unos 2 sondeos a 62 y, tras 8000 rondas, a 1024: las 512 casillas libres son lápidas, no queda ninguna vacía y cada búsqueda fallida recorre la tabla entera. Desplazando hacia atrás, la tabla no envejece: entre 2 y 3 sondeos, lo que predice la fórmula para α = 0,5 (2,5). Las dos versiones encuentran siempre todas las claves vivas (el `True`).

Las tablas reales con lápidas evitan el desastre **contándolas como ocupadas**: cuando vivas más lápidas superan el límite, reconstruyen la tabla y las lápidas desaparecen. CPython hace eso; además, en su diseño compacto la entrada borrada del array de entradas no se reutiliza, así que una caché que mete y borra sin parar provoca una reconstrucción cada cierto número de inserciones, aunque el tamaño no cambie. Desplazar hacia atrás solo funciona con sondeo lineal (con las otras secuencias no hay un «racimo siguiente» que recorrer), y es una de las razones por las que muchas tablas modernas muy rápidas usan sondeo lineal o variantes suyas (Robin Hood, grupos de casillas contiguas) pese a los racimos: lo combinan con la caché, buenas funciones hash y cargas moderadas.

## Ataques por colisiones y la aleatorización del hash

Todo lo anterior supone que el hash reparte «como el azar». Pero una función hash es determinista: quien la conozca puede **elegir** claves que caigan todas en la misma casilla. Entonces cada inserción recorre todas las anteriores, y meter n claves cuesta n²/2 comparaciones. En diciembre de 2011 se presentó este ataque contra los servidores web de casi todos los lenguajes (el aviso oCERT-2011-003): un único POST con unos miles de parámetros elegidos, que el *framework* metía en una tabla hash, ocupaba la CPU durante minutos. El atacante envía unos kilobytes y el servidor trabaja de forma cuadrática.

Con enteros en CPython lo puedes reproducir, porque su hash es fijo: todos los múltiplos de 2⁶¹ − 1 tienen hash 0.

```python
M = sys.hash_info.modulus
malas = [i * M for i in range(1, 6)]
print([hash(k) for k in malas])  # => [0, 0, 0, 0, 0]
```

Construir un `set` con n claves así, en la máquina del autor (mejor de tres repeticiones):

```text
  5000 claves: normales 0,04 ms, colisionando   68 ms
 10000 claves: normales 0,06 ms, colisionando  247 ms
 20000 claves: normales 0,15 ms, colisionando 1154 ms
```

Duplicar las claves cuadruplica el tiempo: O(n²). Veinte mil enteros de 19 cifras (unos 400 KB de JSON) cuestan más de un segundo de CPU en lugar de una fracción de milisegundo. Si un *endpoint* hace `set(ids)` o construye un `dict` con enteros que manda el cliente, sin acotar su tamaño ni su número, es vulnerable. La defensa es validar: los enteros no negativos menores que 2⁶¹ − 1 tienen hash distinto (su hash es el propio número), así que acotar el rango (`Field(ge=0, lt=2**61 - 1)` en Pydantic, o algo más estrecho que tenga sentido para tus ids) elimina la colisión total, y limitar cuántos elementos aceptas limita el daño de cualquier otra.

Las cadenas sí están protegidas, porque su hash es **secreto**. Python 3.3 activó por defecto la aleatorización del hash, y la 3.4 adoptó SipHash (PEP 456), porque se demostró que la primera aleatorización no bastaba. SipHash es una función con **clave**: al arrancar, el intérprete genera 128 bits aleatorios (`sys.hash_info.seed_bits`) y los mezcla con los bytes de la cadena. Sin conocer esa clave no se pueden fabricar colisiones. Desde la 3.11 se usa la variante SipHash-1-3 (menos rondas, algo más rápida en entradas largas) en lugar de SipHash-2-4:

```python
print(sys.hash_info.algorithm, sys.hash_info.seed_bits)  # => siphash13 128
```

La variable de entorno `PYTHONHASHSEED` fija la clave (con `0` desactiva la aleatorización), lo que permite comprobar que el hash de una cadena solo se repite entre procesos con la misma semilla:

```python
import subprocess

def hash_en_otro_proceso(texto, semilla):
    entorno = {"PYTHONHASHSEED": semilla} if semilla else {}
    salida = subprocess.run([sys.executable, "-c", f"print(hash({texto!r}))"],
                            env=entorno, capture_output=True, text=True, check=True)
    return int(salida.stdout)

print(hash_en_otro_proceso("usuario", "42") == hash_en_otro_proceso("usuario", "42"))  # => True
print(hash_en_otro_proceso("usuario", "") == hash_en_otro_proceso("usuario", ""))  # => False
```

Con la misma semilla, el mismo hash; sin fijarla, cada proceso tiene el suyo (que coincidan tendría una probabilidad de 1 entre 2⁶⁴). Consecuencias prácticas: nunca guardes `hash()` de una cadena en disco ni lo compares entre procesos, y no dependas del orden de un `set` de cadenas, que cambia de una ejecución a otra. Otros lenguajes llegaron a la misma solución: el `HashMap` de Rust usa por defecto SipHash-1-3 con una clave aleatoria, y su documentación lo justifica con la resistencia a los ataques HashDoS.

La idea de fondo tiene nombre: **hashing universal**. En lugar de una función fija, se elige **al azar**, al arrancar, una de una familia de funciones. La familia clásica es h(x) = ((a·x + b) mod p) mod m, con p primo mayor que cualquier clave y a, b sorteados: para dos claves distintas cualesquiera, la probabilidad (sobre el sorteo) de que choquen es como mucho 1/m, elija el atacante las claves que elija. Ojo con lo que garantiza: acota la **media** sobre los sorteos, no cada sorteo; con funciones tan sencillas, algunos sorteos concretos reparten mal ciertos patrones de claves. SipHash no es exactamente una familia universal, pero cumple el mismo papel con una mezcla de bits mucho más fuerte: una función elegida por una clave secreta que el atacante no conoce.

## Resumen

- Una tabla hash lleva cada clave a la casilla `h(k) mod m`. La función tiene que ser coherente con la igualdad y repartir bien; con m potencia de dos, los bits bajos del hash mandan, y los datos con estructura (múltiplos de 16) chocan.
- Las colisiones son seguras y tempranas (paradoja del cumpleaños): n claves en m casillas dan unas n(n − 1)/(2m) parejas que chocan. La esperanza de una suma es la suma de las esperanzas.
- Con **encadenamiento**, cada cadena mide de media α = n/m: búsquedas en 1 + α/2 (con éxito) y α (sin éxito). Java convierte en árbol las cadenas de 8 nodos.
- Con **direccionamiento abierto**, los sondeos crecen como 1/(1 − α) (azar ideal, doble hash) o 1/(1 − α)² (lineal, sin éxito): todo explota cerca de la tabla llena. Por eso `dict` no pasa de dos tercios y se reconstruye para el triple de claves vivas.
- CPython sondea con i = 5i + 1 + perturb, que mete los bits altos del hash y luego garantiza visitar todas las casillas.
- Las **lápidas** se acumulan y degradan las búsquedas sin éxito hasta reconstruir la tabla; con sondeo lineal se puede borrar **desplazando hacia atrás**, sin lápidas.
- Una función hash conocida permite ataques de colisión que vuelven cuadrática la tabla. Python protege las cadenas con SipHash-1-3 y una clave aleatoria de 128 bits; los enteros no están aleatorizados, así que hay que validar su rango y su número en las entradas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una tabla con sondeo lineal está al 50 % y otra al 90 %. ¿Cuántas veces más sondeos esperas en una búsqueda sin éxito en la segunda? ¿Y si las dos usaran doble hash?</summary>

Con sondeo lineal, los sondeos esperados sin éxito son ½(1 + 1/(1 − α)²):

- α = 0,5: ½(1 + 1/0,25) = ½ × 5 = 2,5.
- α = 0,9: ½(1 + 1/0,01) = ½ × 101 = 50,5.

Unas **20 veces más**, por pasar de la mitad a nueve décimas: el término 1/(1 − α)² se multiplica por 25. Con doble hash, que se comporta casi como el azar ideal, 1/(1 − α): 2 frente a 10, cinco veces más. La lección es que la carga máxima de una tabla no es un detalle de ajuste fino: entre 0,5 y 0,9 hay un orden de magnitud. Es también por qué las búsquedas **sin éxito** son las que hay que vigilar: en una caché, la mayoría de las consultas de claves nuevas lo son.
</details>

<details class="ej" markdown="1">
<summary>2. En el doble hash de <code>TablaAbierta</code>, el paso se fuerza a impar con <code>| 1</code>. Comprueba qué pasa sin esa línea con una tabla de 16 casillas y un paso de 4.</summary>

Con m = 16 y paso 4, la secuencia desde la casilla 3 es 3, 7, 11, 15, 3, 7… y nunca sale de esas cuatro:

```python
def visitadas(inicio, paso, m):
    return sorted({(inicio + i * paso) % m for i in range(m)})

print(visitadas(3, 4, 16))  # => [3, 7, 11, 15]
print(len(visitadas(3, 5, 16)))  # => 16
```

La secuencia `inicio + i·paso` módulo m vuelve al principio en cuanto `i·paso` es múltiplo de m, y eso ocurre tras m / mcd(paso, m) pasos (mcd es el máximo común divisor). Con paso 4 y m = 16, el mcd es 4 y solo hay 4 casillas alcanzables: si esas cuatro están ocupadas, `meter` lanza «tabla llena» con la tabla a un cuarto. Con un paso impar, el mcd con una potencia de dos es 1 y se visitan las 16. Con m primo, cualquier paso entre 1 y m − 1 sirve, que es otra razón por la que los libros usan tamaños primos.
</details>

<details class="ej" markdown="1">
<summary>3. Un <em>endpoint</em> recibe <code>{"ids": [...]}</code> y hace <code>pedidos = {i: buscar(i) for i in set(datos["ids"])}</code>. En una auditoría te dicen que es vulnerable a una denegación de servicio. ¿Por qué, si Python aleatoriza el hash? ¿Cómo lo arreglas?</summary>

Python aleatoriza el hash de `str`, `bytes` y similares, pero **no** el de los enteros: `hash(k)` es k módulo 2⁶¹ − 1, el mismo en todos los procesos y todas las máquinas. Un atacante puede mandar miles de ids que sean múltiplos de 2⁶¹ − 1 (números de 19 cifras o más, que el JSON admite sin problema): todos tienen hash 0, el `set` hace del orden de n²/2 comparaciones para construirse y el `dict` otras tantas. Con 20 000 ids, más de un segundo de CPU por petición; unas pocas peticiones por segundo bloquean el *worker*.

El arreglo es validar la entrada antes de meterla en una tabla hash, que es buena práctica de todos modos:

```py
from pydantic import BaseModel, Field

class Consulta(BaseModel):
    ids: list[int] = Field(max_length=500)        # cuántos
    # y cada id dentro de un rango con sentido para tu base de datos:
    # list[Annotated[int, Field(ge=1, le=2**53)]]
```

Con los ids acotados por debajo de 2⁶¹ − 1, dos ids distintos nunca tienen el mismo hash, y la perturbación de CPython reparte bien los que coinciden en los bits bajos. Y con un máximo de elementos, el peor caso queda acotado pase lo que pase. Hay una tercera defensa, más general: un límite al tamaño del cuerpo de la petición en el servidor o el *proxy* (capítulo 24 de *Redes*), que protege también de lo que no se te haya ocurrido. Si las claves fueran cadenas (por ejemplo, las claves de un objeto JSON), SipHash con su clave secreta ya haría el trabajo.
</details>
