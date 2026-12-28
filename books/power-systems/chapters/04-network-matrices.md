# Las matrices de la red

Una red de transporte de verdad tiene cientos o miles de nudos, y un modelo de toda Europa como los que intercambian los operadores para sus estudios, decenas de miles. Ningún programa la resuelve con dibujos: la describe con una matriz. En el capítulo 9 de *Circuitos* viste el análisis nodal, que escribe las leyes de Kirchhoff de un circuito como un sistema de ecuaciones lineales. Este capítulo hace lo mismo con una red eléctrica: la **matriz de admitancias nodales** (Ybus) que relaciona las corrientes inyectadas en cada nudo con sus tensiones, su inversa, la **matriz de impedancias nodales** (Zbus), y la razón por la que ningún programa serio invierte la primera para obtener la segunda.

Al terminar sabrás construir la Ybus de la red de referencia de dos formas (por inspección y con la matriz de incidencia), comprobarla contra la que usa pandapower, almacenarla como lo hacen las bibliotecas de matrices dispersas, resolverla con una factorización LU escrita a mano y entender qué dice cada elemento de la Zbus. Son las piezas sobre las que se construyen el flujo de cargas (capítulos 8–12) y el cálculo de cortocircuitos (capítulos 13–16).

## De Kirchhoff a I = Y·V

Toma la red de referencia en p.u. (capítulo 3). Cada rama (línea o transformador) es un modelo en π: una admitancia serie ys = 1/z entre sus dos nudos y, en cada extremo, la mitad de su susceptancia, j·b/2, hacia tierra. Llama **Ik** a la corriente que se inyecta en el nudo k desde fuera de la red (un generador la mete; una carga la saca, con signo negativo). La primera ley de Kirchhoff en el nudo k dice que esa corriente sale por las ramas:

**Ik = Σ (ramas k–m) [ ys·(Vk − Vm) + j·(b/2)·Vk ]**

Agrupando por tensiones, queda una ecuación lineal por nudo, y todas juntas son **I = Ybus·V**, con:

- **Ykk** (diagonal) = suma de las admitancias serie de las ramas que llegan a k, más todas sus admitancias a tierra (las mitades de las susceptancias de las líneas y, si los hay, condensadores o reactancias en el nudo).
- **Ykm** (fuera de la diagonal) = −(admitancia serie de la rama entre k y m), o 0 si no hay rama.

Es la construcción **por inspección**: se recorre la lista de ramas y cada una suma cuatro términos. En Python, con listas de complejos:

```python
import cmath
import math

SB, ZB, F = 100.0, 220 ** 2 / 100, 50.0
NUDOS = ["N1", "N2", "N3", "N4", "N5", "G1", "G3"]          # el orden decide filas y columnas

def linea_pu(km):
    """Impedancia serie y susceptancia total de una línea de 220 kV de la red de referencia (p.u.)."""
    return complex(0.06 * km, 0.40 * km) / ZB, 2 * math.pi * F * 9.0e-9 * km * ZB

def trafo_pu(s_mva, vk=0.12, vkr=0.003):
    """Impedancia de cortocircuito de un transformador en la base del sistema (capítulo 3)."""
    z, r = vk * SB / s_mva, vkr * SB / s_mva
    return complex(r, math.sqrt(z ** 2 - r ** 2))

# Ramas: (nudo de origen, nudo de destino, z serie, b total), con índices de NUDOS.
RAMAS = [(i, j, *linea_pu(km)) for i, j, km in
         [(0, 1, 60), (0, 2, 80), (1, 3, 50), (2, 3, 40), (2, 4, 70), (3, 4, 30)]]
RAMAS += [(0, 5, trafo_pu(500), 0.0), (2, 6, trafo_pu(250), 0.0)]

def ybus(n, ramas):
    """Matriz de admitancias nodales por inspección, como lista de listas de complejos."""
    y = [[0j] * n for _ in range(n)]
    for i, j, z, b in ramas:
        ys = 1 / z
        y[i][i] += ys + 1j * b / 2
        y[j][j] += ys + 1j * b / 2
        y[i][j] -= ys
        y[j][i] -= ys
    return y

Y = ybus(len(NUDOS), RAMAS)
print(round(Y[0][0].real, 3), round(Y[0][0].imag, 3))  # => 6.219 -76.073
print(round(Y[0][1].real, 3), round(Y[0][1].imag, 3))  # => -2.958 19.723
print(sum(1 for fila in Y for y in fila if y != 0))  # => 23
```

La matriz tiene 49 elementos y solo 23 son distintos de cero: los 7 de la diagonal y 2 por cada una de las 8 ramas. Además es **simétrica** (Ykm = Ymk), porque ninguna rama de esta red tiene desfase (capítulo 7: un transformador desfasador la rompe; uno con tomas la conserva, aunque cambia los elementos de su rama). Y su diagonal es **dominante**: cada Ykk es, en módulo, casi la suma de los módulos de su fila, porque las admitancias a tierra son pequeñas.

![A la izquierda, el grafo de la red de referencia: siete círculos para los nudos N1 a N5, G1 y G3, unidos por ocho aristas que son las seis líneas y los dos transformadores; G1 cuelga de N1 y G3 de N3. A la derecha, el patrón de la matriz de admitancias nodales de siete filas por siete columnas, en el mismo orden de nudos: las casillas de la diagonal están rellenas en azul, las casillas de cada par de nudos unidos por una rama están rellenas en gris, y el resto, 26 casillas, está vacío. Debajo, el recuento: 23 elementos no nulos de 49.](figures/04-ybus-pattern.svg "El grafo de la red y el patrón de su Ybus: cada rama pone dos casillas fuera de la diagonal")

## La matriz de incidencia

La construcción por inspección es la que usan los programas, pero hay una forma más algebraica de decir lo mismo, útil para razonar y para escribir métodos generales. La **matriz de incidencia** A tiene una fila por rama y una columna por nudo: en la fila de la rama i→j, un +1 en la columna i, un −1 en la j y ceros en el resto. Con ella:

- **A·V** da la diferencia de tensión en cada rama (Vi − Vj): es la segunda ley de Kirchhoff.
- **Aᵀ·Irama** da la corriente neta que las ramas sacan de cada nudo: es la primera.

Si Yprim es la matriz diagonal con la admitancia serie de cada rama, la corriente de las ramas es Yprim·A·V, y la que sacan de los nudos, Aᵀ·Yprim·A·V. Sumando las admitancias a tierra (una matriz diagonal Ysh):

**Ybus = Aᵀ·Yprim·A + Ysh**

```python
def incidencia(n, ramas):
    a = [[0] * n for _ in ramas]
    for fila, (i, j, *_) in enumerate(ramas):
        a[fila][i], a[fila][j] = 1, -1
    return a

def ybus_incidencia(n, ramas):
    a = incidencia(n, ramas)
    yprim = [1 / z for _, _, z, _ in ramas]
    ysh = [0j] * n
    for i, j, _, b in ramas:
        ysh[i] += 1j * b / 2
        ysh[j] += 1j * b / 2
    # (Aᵀ·Yprim·A)[k][m] = Σ_ramas A[r][k] · yprim[r] · A[r][m]
    return [[sum(a[r][k] * yprim[r] * a[r][m] for r in range(len(ramas))) + (ysh[k] if k == m else 0)
             for m in range(n)] for k in range(n)]

Y2 = ybus_incidencia(len(NUDOS), RAMAS)
print(max(abs(Y[k][m] - Y2[k][m]) for k in range(7) for m in range(7)) < 1e-12)  # => True
print(incidencia(7, RAMAS)[0])  # => [1, -1, 0, 0, 0, 0, 0]
```

La matriz A es tan dispersa como la Ybus (dos elementos por fila) y depende solo de la **topología**: qué rama une qué nudos. Es la forma de separar en el código lo que cambia con la topología (abrir un interruptor quita una fila de A) de lo que cambia con los parámetros (Yprim). Los análisis de contingencias (capítulo 10) la usan para calcular qué pasa al quitar una rama sin reconstruir todo.

Una propiedad que conviene recordar, porque sirve para depurar: como cada fila de A suma cero, **cada fila de Aᵀ·Yprim·A suma cero**, y por tanto la suma de cada fila de la Ybus es la admitancia a tierra de ese nudo. Si en tu red no hubiera nada a tierra, la Ybus sería **singular**: las tensiones solo estarían definidas salvo una constante, como en un circuito sin nudo de referencia.

```python
sumas = [sum(fila) for fila in Y]
print(round(sumas[0].imag, 4), round(sumas[5].imag, 4))  # => 0.0958 0.0
```

La fila de N1 suma 0,0958j (la mitad de la susceptancia de L12 más la de L13); la de G1 suma cero: de G1 no sale nada a tierra.

## Contrastar con pandapower

pandapower construye la misma matriz para su flujo de cargas y la guarda, tras resolver, en `net._ppc["internal"]["Ybus"]`, como matriz dispersa de SciPy. Sus filas siguen el orden interno de nudos, que se lee en `net._pd2ppc_lookups["bus"]` (para cada índice de `net.bus`, su fila interna); en la red de referencia coincide con el orden de creación.

```python
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp

def red_referencia():
    net = pp.create_empty_network(sn_mva=100, f_hz=50)
    n = [pp.create_bus(net, 220, name=f"N{i}") for i in range(1, 6)]
    g1 = pp.create_bus(net, 20, name="G1")
    g3 = pp.create_bus(net, 20, name="G3")
    linea = dict(r_ohm_per_km=0.06, x_ohm_per_km=0.40, c_nf_per_km=9.0, max_i_ka=1.0,
                 r0_ohm_per_km=0.18, x0_ohm_per_km=1.20, c0_nf_per_km=5.0)
    for i, j, km in [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]:
        pp.create_line_from_parameters(net, n[i - 1], n[j - 1], km, **linea, name=f"L{i}{j}")
    for lado_bt, lado_at, s in [(g1, n[0], 500), (g3, n[2], 250)]:
        pp.create_transformer_from_parameters(
            net, lado_at, lado_bt, sn_mva=s, vn_hv_kv=220, vn_lv_kv=20, vk_percent=12, vkr_percent=0.3,
            pfe_kw=0, i0_percent=0, shift_degree=0, vector_group="YNd", vk0_percent=12, vkr0_percent=0.3,
            mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9)
    pp.create_gen(net, g1, p_mw=0, vm_pu=1.05, slack=True, sn_mva=500, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.011, cos_phi=0.85, name="G1")
    pp.create_gen(net, g3, p_mw=150, vm_pu=1.04, sn_mva=250, vn_kv=20, xdss_pu=0.20,
                  rdss_ohm=0.022, cos_phi=0.85, name="G3")
    for k, p, q in [(2, 200, 80), (4, 150, 50), (5, 100, 40)]:
        pp.create_load(net, n[k - 1], p_mw=p, q_mvar=q, name=f"C{k}")
    return net

net = red_referencia()
pp.runpp(net, numba=False)
y_pp = net._ppc["internal"]["Ybus"]
orden = [int(net._pd2ppc_lookups["bus"][b]) for b in net.bus.index]
print(orden)  # => [0, 1, 2, 3, 4, 5, 6]
diferencia = max(abs(y_pp[orden[k], orden[m]] - Y[k][m]) for k in range(7) for m in range(7))
print(diferencia < 1e-9, y_pp.nnz)  # => True 23
```

Las dos matrices coinciden hasta la novena cifra y pandapower guarda exactamente los 23 elementos no nulos. Este contraste es la mejor forma de comprobar que entiendes los datos de un modelo: si tu Ybus a mano no coincide con la de la herramienta, o la herramienta interpreta un dato distinto de como crees (una longitud, una base, una toma), o tú lo has entendido mal.

## Dispersión: guardar solo lo que no es cero

En una red, cada nudo está unido a pocos más: de media, entre 1,5 y 3 ramas por nudo, haya diez nudos o diez mil. Así que el número de elementos no nulos de la Ybus crece como n, mientras que el tamaño de la matriz crece como n².

```python
def densidad(n_nudos, ramas_por_nudo=1.5):
    no_nulos = n_nudos + round(2 * ramas_por_nudo * n_nudos)
    return no_nulos, no_nulos / n_nudos ** 2

print(round(densidad(7, 8 / 7)[1], 3))  # => 0.469
for n in (100, 1000, 10_000, 50_000):
    nnz, d = densidad(n)
    print(n, nnz, f"{100 * d:.4f} %")
print(densidad(10_000)[0] * 16 / 1e6, 10_000 ** 2 * 16 / 1e9)  # => 0.64 1.6
```

```text
100 400 4.0000 %
1000 4000 0.4000 %
10000 40000 0.0400 %
50000 200000 0.0080 %
```

La red de referencia, con siete nudos, es casi media matriz llena (47 %); una red de 10.000 nudos, el 0,04 %. Guardada entera, con 16 bytes por complejo, la de 10.000 nudos ocuparía 1,6 GB; guardando solo los no nulos, 0,64 MB (más los índices). Por eso las matrices de las redes se guardan en formatos **dispersos**.

El formato que usa pandapower (y SciPy por defecto en estas operaciones) es **CSR** (*compressed sparse row*): tres listas, los valores no nulos fila a fila (`data`), la columna de cada uno (`indices`) y, para cada fila, dónde empieza en las otras dos (`indptr`, con un elemento más que filas). Escribirlo a mano lo desmitifica:

```python
def a_csr(y):
    data, indices, indptr = [], [], [0]
    for fila in y:
        for col, valor in enumerate(fila):
            if valor != 0:
                data.append(valor)
                indices.append(col)
        indptr.append(len(data))
    return data, indices, indptr

data, indices, indptr = a_csr(Y)
print(indptr)  # => [0, 4, 7, 12, 16, 19, 21, 23]
print(indices[indptr[2]:indptr[3]])  # => [0, 2, 3, 4, 6]
print([int(v) for v in y_pp.indptr] == indptr, [int(v) for v in y_pp.indices] == indices)  # => True True
```

La fila de N3 (índice 2) ocupa las posiciones 7 a 11, y tiene no nulos en las columnas de N1, N3, N4, N5 y G3: sus vecinos y ella misma. Recorrer una fila cuesta lo que tiene de no nulos, no n. pandapower almacena exactamente estas tres listas.

## Resolver I = Y·V sin invertir: la factorización LU

Muchos cálculos de redes son, en el fondo, resolver Ybus·V = I: el cortocircuito (dada una inyección, qué tensiones salen), cada iteración de Newton-Raphson (capítulo 9, con el jacobiano en lugar de la Ybus) o el flujo en continua (capítulo 10). La tentación es calcular Y⁻¹ una vez y multiplicar. No se hace, y no por manía.

La alternativa es la **factorización LU**: escribir la matriz como el producto de una triangular inferior L (con unos en la diagonal) y una superior U. Es la eliminación de Gauss de toda la vida, guardando los multiplicadores. Con Y = L·U, resolver Y·V = I son dos sustituciones baratas: L·w = I hacia delante y U·V = w hacia atrás.

```python
def factorizar_lu(a):
    """LU sin pivotar, en el sitio: debajo de la diagonal L (sin sus unos), encima y en ella U."""
    n = len(a)
    f = [fila[:] for fila in a]
    for k in range(n):
        for i in range(k + 1, n):
            if f[i][k] != 0:
                f[i][k] /= f[k][k]
                for j in range(k + 1, n):
                    f[i][j] -= f[i][k] * f[k][j]
    return f

def resolver_lu(f, b):
    n = len(f)
    x = list(b)
    for i in range(n):                         # L·w = b
        for j in range(i):
            x[i] -= f[i][j] * x[j]
    for i in reversed(range(n)):               # U·x = w
        for j in range(i + 1, n):
            x[i] -= f[i][j] * x[j]
        x[i] /= f[i][i]
    return x
```

No pivota porque no le hace falta: con la diagonal dominante de la Ybus, los pivotes nunca se acercan a cero. Los programas reales sí pivotan, por seguridad y para el jacobiano, que no tiene esa propiedad.

Para resolver algo con la Ybus de la red de referencia hace falta que no sea singular, y casi lo es: solo las susceptancias de las líneas van a tierra. En un estudio de cortocircuito, los generadores se representan por su reactancia subtransitoria **a tierra** (detrás de ella está su fuerza electromotriz, capítulo 13), y eso da a la matriz una referencia firme. Con X″d en la base del sistema (0,04 p.u. para G1 y 0,08 para G3, capítulo 3):

```python
y_cc = [fila[:] for fila in Y]
y_cc[5][5] += 1 / 0.04j                        # G1 a tierra por su X″d
y_cc[6][6] += 1 / 0.08j                        # G3
lu_cc = factorizar_lu(y_cc)

# Inyectar 1 p.u. de corriente en N1 y ver las tensiones de todos los nudos:
v = resolver_lu(lu_cc, [1, 0, 0, 0, 0, 0, 0])
print(round(abs(v[0]), 5), round(abs(v[5]), 5))  # => 0.04722 0.02952
residuo = max(abs(sum(y_cc[k][m] * v[m] for m in range(7)) - (1 if k == 0 else 0)) for k in range(7))
print(residuo < 1e-12)  # => True
```

## La Zbus y lo que significa

La solución de antes, la tensión de cada nudo cuando se inyecta 1 p.u. en N1, es la primera columna de **Zbus = Ybus⁻¹**. Su significado físico es lo que hace útil a la Zbus: **Zkm es la tensión que aparece en el nudo k cuando se inyecta una corriente unidad en el nudo m**, con el resto de la red pasiva. Y el elemento diagonal **Zkk es la impedancia de Thévenin** de la red vista desde el nudo k.

```python
def columna_zbus(f, m, n=7):
    return resolver_lu(f, [1 if k == m else 0 for k in range(n)])

zbus = [columna_zbus(lu_cc, m) for m in range(7)]       # zbus[m] es la columna m
for k in range(5):
    zkk = zbus[k][k]
    print(NUDOS[k], round(zkk.real, 5), round(zkk.imag, 5))
print(round(abs(zbus[0][0]), 5))  # => 0.04722
print(abs(zbus[0][1] - zbus[1][0]) < 1e-15)  # => True
print(sum(1 for col in zbus for z in col if abs(z) > 1e-12))  # => 49
```

```text
N1 0.00088 0.04721
N2 0.00475 0.07238
N3 0.00237 0.05917
N4 0.00424 0.07015
N5 0.00569 0.08012
```

Tres cosas que leer aquí:

- **La Zbus es simétrica** (como la Ybus) y **llena**: sus 49 elementos son distintos de cero. Una corriente inyectada en cualquier nudo cambia la tensión de todos. Es la diferencia esencial entre las dos matrices: la Ybus es local (cada nudo solo ve a sus vecinos) y la Zbus es global.
- **N1 es el nudo «más fuerte»**: tiene la menor impedancia de Thévenin, porque está pegado a G1 y T1. N5, al final de la red, la mayor.
- **Zkk da el cortocircuito.** Con 1 p.u. de tensión antes de la falta, una falta trifásica franca en k hace pasar 1/|Zkk| p.u. de corriente. Es el método de cálculo de cortocircuitos con la Zbus del capítulo 13:

```python
ib_220 = SB / (math.sqrt(3) * 220)                       # kA
ik_n1 = 1 / abs(zbus[0][0]) * ib_220
print(round(ik_n1, 2), round(1.1 * ik_n1, 2))  # => 5.56 6.11
```

Con 1 p.u. de tensión previa salen 5,56 kA en N1, y con el factor 1,1 que la IEC 60909 aplica al caso máximo, 6,11 kA; pandapower, con el método completo de la norma (que además corrige las impedancias de generadores y transformadores y no cuenta la capacidad de las líneas), da 6,27 kA. Los capítulos 13 y 16 explican la diferencia; lo que importa aquí es que la Zbus contiene la información.

## Por qué no se invierte la Ybus

Con siete nudos da igual, pero con miles hay tres razones, todas de peso:

1. **Memoria.** La inversa es llena: n² complejos. Con 10.000 nudos, 1,6 GB, frente a menos de un megabyte de la Ybus dispersa.
2. **Tiempo.** Invertir una matriz llena cuesta del orden de n³ operaciones; la LU dispersa de una red, con un buen orden de eliminación, del orden de n con un factor pequeño. Para 10.000 nudos, la diferencia es de muchos órdenes de magnitud.
3. **Casi nunca hace falta la inversa entera.** Para un cortocircuito en un nudo basta una columna de la Zbus (una resolución con la LU); para cada iteración de Newton-Raphson, una resolución con el jacobiano.

La clave de la segunda razón es el **relleno** (*fill-in*). Al eliminar un nudo en la LU, sus vecinos quedan unidos entre sí: donde había un cero aparece un no nulo. Cuántos aparecen depende del **orden** en que se eliminan los nudos. El caso extremo es una estrella: un nudo central unido a cinco.

![Dos matrices de seis por seis de una red en estrella con un nudo central unido a otros cinco. Arriba, eliminando primero el nudo central: la matriz original tiene la diagonal, la primera fila y la primera columna rellenas; tras la eliminación, todas las casillas que estaban vacías se rellenan, marcadas en amarillo como relleno: veinte casillas nuevas. Abajo, eliminando el nudo central el último: la matriz tiene la diagonal, la última fila y la última columna rellenas, y la eliminación no crea ninguna casilla nueva.](figures/04-fill-in.svg "El orden de eliminación decide el relleno: el nudo central, el último")

```python
def relleno(n, aristas, orden):
    """Elementos nuevos que aparecen al eliminar los nudos en ese orden (cuenta los dos triángulos)."""
    pos = {nudo: k for k, nudo in enumerate(orden)}
    lleno = {(pos[i], pos[j]) for i, j in aristas} | {(pos[j], pos[i]) for i, j in aristas}
    nuevos = 0
    for k in range(n):
        vecinos = [i for i in range(k + 1, n) if (i, k) in lleno]
        for i in vecinos:
            for j in vecinos:
                if i != j and (i, j) not in lleno:
                    lleno.add((i, j))
                    nuevos += 1
    return nuevos

estrella = [(0, k) for k in range(1, 6)]
print(relleno(6, estrella, [0, 1, 2, 3, 4, 5]))  # => 20
print(relleno(6, estrella, [1, 2, 3, 4, 5, 0]))  # => 0
ramas_ref = [(i, j) for i, j, *_ in RAMAS]
print(relleno(7, ramas_ref, list(range(7))), relleno(7, ramas_ref, [5, 6, 1, 4, 0, 2, 3]))  # => 16 2
```

Eliminar primero el centro de la estrella llena la matriz (20 elementos nuevos); eliminarlo el último no crea ninguno. En la red de referencia, el orden natural crea 16 elementos (8 parejas simétricas) y un orden que empieza por los nudos con menos vecinos (G1 y G3, luego N2 y N5), solo 2. La heurística de empezar por los nudos de **menor grado** (el **grado mínimo**, de Tinney, propuesta precisamente para redes eléctricas en los años sesenta) es la base de los órdenes que usan las bibliotecas actuales.

## Con el ordenador

Para ver el efecto a una escala con sentido, usa SciPy (viene con pandapower), que factoriza con SuperLU y deja elegir el orden de las columnas. La red será una malla cuadrada de 30 × 30 nudos (900 nudos, todas las ramas iguales a 0,01 + j0,05 p.u., una pequeña admitancia a tierra en cada nudo para que no sea singular y un generador en una esquina): no es una red real, pero tiene su grado medio y su dispersión.

```python
import scipy.sparse as sp
import scipy.sparse.linalg as spla

def malla(lado, z=0.01 + 0.05j):
    n = lado * lado
    filas, cols, vals = [], [], []
    diag = [0.001j] * n
    for r in range(lado):
        for c in range(lado):
            for r2, c2 in ((r, c + 1), (r + 1, c)):
                if r2 < lado and c2 < lado:
                    i, j = r * lado + c, r2 * lado + c2
                    filas += [i, j]
                    cols += [j, i]
                    vals += [-1 / z, -1 / z]
                    diag[i] += 1 / z
                    diag[j] += 1 / z
    diag[0] += 1 / 0.04j
    return (sp.csc_matrix((vals, (filas, cols)), shape=(n, n)) + sp.diags(diag)).tocsc()

y_malla = malla(30)
no_nulos = {}
for orden_col in ("NATURAL", "COLAMD", "MMD_AT_PLUS_A"):
    lu = spla.splu(y_malla, permc_spec=orden_col)
    no_nulos[orden_col] = lu.L.nnz + lu.U.nnz
    print(orden_col, no_nulos[orden_col])
print(y_malla.shape[0], y_malla.nnz)  # => 900 4380
print(no_nulos["MMD_AT_PLUS_A"] < no_nulos["COLAMD"] < no_nulos["NATURAL"] < 900 ** 2 / 10)  # => True
```

```text
NATURAL 54058
COLAMD 30338
MMD_AT_PLUS_A 20196
```

La matriz de 900 nudos tiene 4380 no nulos (un 0,5 %). Su LU con el orden natural (fila a fila de la malla) tiene unos 54.000; con COLAMD, unos 30.000, y con un grado mínimo sobre A + Aᵀ (el más parecido al de Tinney para una matriz simétrica), unos 20.000. La inversa tendría 810.000. Los números exactos de la LU pueden variar algo entre versiones de SuperLU, pero el orden de magnitud no: con un buen orden, los factores ocupan unas cuarenta veces menos que la inversa, y la ventaja crece con el tamaño de la red. Si quieres, prueba con `malla(60)` (3600 nudos): la LU sigue siendo pequeña y la inversa ya ocuparía 200 MB.

## Avería

Un script que construye la Ybus a partir de un fichero de ramas produce un flujo de cargas que converge, pero las tensiones de N3 y N4 salen algo más altas que las de pandapower y la potencia que da G1 es distinta. Al revisar la matriz, estas son las partes imaginarias de las sumas de cada fila (las reales son cero en todas las filas salvo en N3 y N4, donde valen 4,44):

| Fila | N1 | N2 | N3 | N4 | N5 | G1 | G3 |
|---|---|---|---|---|---|---|---|
| Suma (j·) | 0,0958 | 0,0753 | −29,5 | −29,5 | 0,0684 | 0 | 0 |

¿Qué le pasa a la matriz?

<details class="ej" markdown="1">
<summary>Solución</summary>

La suma de cada fila de una Ybus bien hecha es la admitancia a tierra del nudo: para N3 y N4, la mitad de las susceptancias de sus líneas, unos 0,1 p.u. en positivo. Las filas de N3 y N4 suman, en cambio, 4,44 − j29,5: la Ybus tiene un elemento serie de más en la diagonal de N3 y de N4 que no tiene su pareja fuera de la diagonal. Una admitancia serie de L34 es 1/(0,00496 + j0,0331) ≈ 4,44 − j29,58 p.u.: eso es lo que sobra en cada fila, y por eso la suma queda en 4,44 − j29,5 (los −29,58 más los +0,1 de las susceptancias). La causa típica es un bucle que suma a la diagonal dos veces la misma rama, por ejemplo porque el fichero tiene L34 repetida y el código descarta los duplicados al rellenar los elementos de fuera de la diagonal (con un diccionario) pero no al acumular la diagonal.

```python
mala = ybus(7, RAMAS)
ys34 = 1 / RAMAS[3][2]
mala[2][2] += ys34
mala[3][3] += ys34
print([round(sum(fila).imag, 1) for fila in mala])  # => [0.1, 0.1, -29.5, -29.5, 0.1, 0.0, 0.0]
print(round(ys34.real, 2), round(ys34.imag, 2))  # => 4.44 -29.58
```

Para la matriz, es como si N3 y N4 tuvieran cada uno una admitancia a tierra enorme (una carga pasiva de 4,4 p.u. de conductancia y una reactancia a tierra): el flujo de cargas sigue convergiendo, pero a otra red. La comprobación de las sumas por filas es barata y conviene dejarla como prueba automática en cualquier código que construya una Ybus: cada fila tiene que sumar exactamente sus elementos a tierra.
</details>

## Resumen

- La **Ybus** escribe la primera ley de Kirchhoff de toda la red: **I = Ybus·V**. Por inspección: la diagonal suma las admitancias de las ramas que llegan al nudo y las de tierra; fuera de la diagonal va la admitancia serie de la rama, cambiada de signo.
- Con la **matriz de incidencia** A (topología) y la diagonal de admitancias de rama, **Ybus = Aᵀ·Yprim·A + Ysh**. Cada fila de la Ybus suma su admitancia a tierra: una prueba sencilla para cualquier código.
- La Ybus de la red de referencia coincide con la de pandapower (`net._ppc["internal"]["Ybus"]`), que la guarda en formato **CSR**: valores, columnas y punteros de fila.
- La Ybus es **dispersa** (los no nulos crecen como n) y la **Zbus**, su inversa, **llena**: cada elemento es la tensión en un nudo por corriente unidad inyectada en otro, y **Zkk es la impedancia de Thévenin** del nudo k, la base del cálculo de cortocircuitos.
- No se invierte la Ybus: se factoriza en **LU** y se resuelve con sustituciones. El **orden de eliminación** decide el relleno; empezar por los nudos de menor grado lo minimiza.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Cómo cambia la Ybus de la red de referencia si se abre la línea L45? ¿Y si se añade un condensador de 50 Mvar en N5? Di qué elementos cambian sin calcular, y compruébalo.</summary>

Abrir L45 quita su contribución: cambian Y44, Y55 (pierden la admitancia serie y la mitad de la susceptancia de L45) y Y45 = Y54, que pasan a cero. Un condensador de 50 Mvar en N5 es una admitancia a tierra de j0,5 p.u. (50 Mvar a 1 p.u. de tensión, con Q = −V²·B y el convenio de carga): solo cambia Y55.

```python
sin_l45 = ybus(7, [r for r in RAMAS if (r[0], r[1]) != (3, 4)])
cambios = [(k, m) for k in range(7) for m in range(7) if abs(sin_l45[k][m] - Y[k][m]) > 1e-12]
print(cambios)  # => [(3, 3), (3, 4), (4, 3), (4, 4)]
con_c = ybus(7, RAMAS)
con_c[4][4] += 0.5j
print(round((con_c[4][4] - Y[4][4]).imag, 3))  # => 0.5
```

Esta es la gran ventaja práctica de la Ybus: un cambio local de la red es un cambio local de la matriz. La Zbus, en cambio, cambia entera con cualquier modificación. Por eso los programas de contingencias actualizan la factorización (o usan fórmulas de modificación de rango pequeño, capítulo 10) en vez de recalcularla desde cero.
</details>

<details class="ej" markdown="1">
<summary>2. Con la Zbus de la red de referencia, ¿cuánto baja la tensión de N2 si en N5 se inyecta una corriente de −0,5 p.u. (una carga de corriente constante que aparece de golpe), con todo lo demás pasivo? ¿Qué nudo nota más el cambio?</summary>

Por superposición, el cambio de tensión en cada nudo es ΔVk = Zk5·ΔI5:

```python
delta_i = -0.5
dv = [zbus[4][k] * delta_i for k in range(7)]            # columna 5 de la Zbus (índice 4)
print([round(abs(d), 4) for d in dv])
print(round(abs(dv[1]), 4), round(abs(dv[4]), 4))  # => 0.0265 0.0402
```

N2 baja unos 2,7 puntos y N5, el propio nudo, 4,0: la tensión del nudo donde aparece la carga es la que más cae (su Z55 es el mayor elemento de su columna), y los nudos lejanos caen menos. Es un cálculo de sensibilidad lineal: con la Zbus sabes al instante cómo afecta una inyección en un nudo a toda la red, que es lo que usan muchos estudios rápidos de capacidad de conexión antes de lanzar un flujo de cargas completo.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero propone acelerar un programa de análisis de contingencias calculando una sola vez la inversa de la Ybus de una red de 20.000 nudos y guardándola. ¿Qué le dirías? Haz las cuentas de memoria.</summary>

```python
n = 20_000
inversa_gb = n ** 2 * 16 / 1e9
dispersa_mb = (n + 2 * 1.5 * n) * (16 + 4) / 1e6        # valor complejo y su índice de columna
print(round(inversa_gb, 1), round(dispersa_mb, 1))  # => 6.4 1.6
```

La inversa ocuparía 6,4 GB, frente a 1,6 MB de la Ybus dispersa (los factores LU con un buen orden, unas decenas de veces más, todavía decenas de megabytes). Además, la inversa no sirve para las contingencias tal cual: al quitar una línea, la Ybus cambia y la inversa guardada deja de valer entera. Lo que hacen los programas es factorizar una vez la matriz del caso base y, para cada contingencia, corregir la solución con fórmulas de rango pequeño (la de Sherman-Morrison, en la que se basan los factores de distribución del capítulo 10), que solo necesitan unas pocas columnas de la Zbus, calculadas con la LU. Lo que tu compañero quiere acelerar se acelera, pero sin invertir nada.
</details>
