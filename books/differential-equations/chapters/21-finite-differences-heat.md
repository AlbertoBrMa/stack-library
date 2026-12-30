# Diferencias finitas para la ecuación del calor

La serie de Fourier del capítulo 20 funciona porque la aleta era perfecta: un material uniforme, una sección constante y unas condiciones de contorno que se dejaban separar. Basta con que la aleta tenga un taladro, una base más gruesa o una conductividad que cambie con la temperatura para que no haya modos que calcular a mano. Lo que hacen entonces los programas de simulación térmica, y casi todos los que resuelven EDP, es **discretizar**: sustituir la barra continua por unos pocos nodos y las derivadas por restas, y resolver lo que sale con los métodos de la parte IV.

Este capítulo lo hace en dos pasos. Primero, solo en el espacio: la EDP se convierte en un sistema de EDO, uno por nodo (el **método de líneas**), y ese sistema resulta ser **rígido**, con unos autovalores que explican todo lo que viene después. Luego, en el tiempo: el método explícito más sencillo (FTCS) con su límite de estabilidad medido, y los implícitos, Euler implícito y Crank-Nicolson, resueltos con el **algoritmo de Thomas** para sistemas tridiagonales, que cuesta un puñado de operaciones por nodo. Medirás el orden de cada uno en el espacio y en el tiempo contra la serie del capítulo 20, y al final simularás el calentamiento de la aleta y compararás con los números de aquel capítulo.

## El método de líneas

Coloca N nodos interiores en la aleta, separados Δx = L/(N + 1), y llama uᵢ(t) a la temperatura del nodo i (sobre la de los bloques, como en el capítulo 20). En cada nodo, la segunda derivada se sustituye por la diferencia centrada del capítulo 9 de *Electromagnetismo y ondas*:

```text
∂²u/∂x² ≈ (u_{i−1} − 2·u_i + u_{i+1}) / Δx²
```

y la ecuación del calor se convierte en N ecuaciones diferenciales **ordinarias**, una por nodo:

```text
du_i/dt = (α/Δx²) · (u_{i−1} − 2·u_i + u_{i+1}),      i = 1…N,      u_0 = u_{N+1} = 0
```

Es el balance de rodajas con el que el capítulo 20 dedujo la ecuación, sin hacer Δx → 0: cada nodo es una rodaja con su capacidad térmica, unida a sus vecinas por resistencias térmicas. En forma de matriz, **u**′ = A·**u**, con A tridiagonal: −2α/Δx² en la diagonal y α/Δx² a los lados. Es un sistema lineal como los del capítulo 10, solo que grande, y todo lo que se sabe de ellos vale: la solución es una suma de modos e^(λ·t) con los autovalores de A.

Esos autovalores se conocen exactamente. Los autovectores de A son senos muestreados en los nodos, vᵢ = sin(kπi/(N + 1)), los mismos modos de la aleta continua vistos solo en los nodos, y sus autovalores son

```text
λ_k = −(4α/Δx²) · sin²(k·π / (2·(N + 1))),      k = 1…N
```

No hace falta creérselo: aplica la matriz a un seno muestreado y comprueba que sale el mismo seno multiplicado por λ_k.

```python
import math

K_AL, RHO_AL, C_AL = 209.0, 2700.0, 900.0     # aluminio 6063-T5, el del capítulo 20
ALFA = K_AL / (RHO_AL * C_AL)                 # m²/s
L = 0.100                                     # m
U0 = 60.0                                     # K: la aleta sobre los bloques


def aplicar_a(u, dx):
    """A·u: la segunda derivada discreta por α, con los extremos a cero."""
    n = len(u)
    return [ALFA / dx**2 * ((u[i - 1] if i > 0 else 0.0) - 2 * u[i] + (u[i + 1] if i < n - 1 else 0.0))
            for i in range(n)]


def autovalor(k, n):
    dx = L / (n + 1)
    return -4 * ALFA / dx**2 * math.sin(k * math.pi / (2 * (n + 1))) ** 2


n = 9
dx = L / (n + 1)
for k in (1, 5, 9):
    v = [math.sin(k * math.pi * i / (n + 1)) for i in range(1, n + 1)]
    av = aplicar_a(v, dx)
    cociente = max(abs(a - autovalor(k, n) * b) for a, b in zip(av, v))
    print(k, f"{autovalor(k, n):8.4f} {-ALFA * (k * math.pi / L) ** 2:8.4f}", cociente < 1e-12)
```

```text
1  -0.0842  -0.0849 True
5  -1.7202  -2.1222 True
9  -3.3561  -6.8758 True
```

La primera columna es el autovalor del sistema de nodos; la segunda, el del modo de la aleta continua, −α·(kπ/L)², que el capítulo 20 escribía como −1/τ_k. El modo fundamental sale casi bien (un 0,8 % de error con solo 9 nodos); el 5, un 19 % más lento; el 9, a la mitad. Es lógico: un seno con 9 medias ondas muestreado en 9 nodos es un zigzag, y la diferencia centrada calcula mal la curvatura de un zigzag. Para k pequeño, sin(z) ≈ z y la fórmula discreta tiende a la continua: los modos lentos, los que importan a la larga, se resuelven bien con pocos nodos.

![Gráfica de −λ_k, de 0 a 30 1/s, frente al número de modo k, de 1 a 19. La curva negra continua es la parábola de la aleta continua, α·(kπ/L)², que llega a 30 1/s en k = 19. Los puntos azules son los autovalores del sistema de 19 nodos, (4α/Δx²)·sin²(kπ/40): coinciden con la parábola hasta k = 5 o 6, después se quedan por debajo y se aplanan, hasta unos 13,7 1/s en k = 19, menos de la mitad que la parábola.](figures/21-ode-mol-eigenvalues.svg "Los autovalores de la rejilla siguen a los de la aleta continua en los modos lentos y se quedan cortos en los rápidos")

## Un sistema rígido

Lo importante de esa tabla es la diferencia entre el primer autovalor y el último. El modo más rápido de la rejilla, el zigzag, se apaga con |λ_N| ≈ 4α/Δx², y el más lento, con |λ_1| ≈ α·π²/L². Su cociente es el cociente entre autovalores que medía la rigidez en el capítulo 16, y crece con el cuadrado del número de nodos:

```python
for n in (9, 19, 99, 999):
    print(f"{n:4} nodos  {L / (n + 1) * 1e3:5.1f} mm  {autovalor(n, n) / autovalor(1, n):12.0f}")
```

```text
   9 nodos   10.0 mm            40
  19 nodos    5.0 mm           161
  99 nodos    1.0 mm          4052
 999 nodos    0.1 mm        405284
```

Con nodos de 1 mm, el modo más rápido es 4000 veces más rápido que el más lento; con 0,1 mm, 400.000 veces. Y lo que interesa del transitorio (cuánto tarda la aleta en enfriarse) lo decide el lento, mientras que el rápido es un zigzag de un nodo de ancho que se apaga en milisegundos y que nadie quiere ver. Es exactamente la situación del capítulo 16: escalas de tiempo muy distintas en el mismo sistema, y un método explícito obligado a seguir la más rápida aunque no le interese. La discretización de **cualquier** ecuación parabólica produce un sistema rígido, y cuanto más fina la rejilla, más rígido.

## El método explícito: FTCS

Lo más directo es integrar el sistema con Euler explícito. Con un paso Δt, cada nodo se actualiza con sus vecinos del paso anterior:

```text
u_i^(n+1) = u_i^n + r·(u_{i−1}^n − 2·u_i^n + u_{i+1}^n),      r = α·Δt/Δx²
```

Se llama **FTCS** (*forward time, centered space*): diferencia hacia delante en el tiempo y centrada en el espacio. Toda la física queda en un número sin dimensiones, r, la fracción del calor de un nodo que pasa a sus vecinos en un paso.

¿Hasta dónde se puede subir el paso? El capítulo 16 da la respuesta sin hacer ninguna cuenta nueva: Euler explícito es estable para el modo λ si |1 + Δt·λ| ≤ 1, y como todos los autovalores son reales y negativos, eso pide Δt·|λ| ≤ 2 para el más rápido. Con |λ_N| = (4α/Δx²)·sin²(Nπ/(2(N + 1))), que para N grande es casi 4α/Δx²:

```text
r = α·Δt/Δx² ≤ 1 / (2·sin²(N·π/(2(N + 1))))  ≈  1/2
```

El famoso criterio r ≤ 1/2 no es más que la región de estabilidad de Euler aplicada al autovalor más grande de la rejilla. Compruébalo: la aleta a 60 K con 19 nodos (Δx = 5 mm), simulada unos 20 s con varios valores de r, comparando el centro con la serie del capítulo 20:

```python
def u_serie(x, t, terminos=200):
    """La serie del capítulo 20: aleta a 60 K con los extremos a 0 K."""
    total = 0.0
    for k in range(1, 2 * terminos, 2):
        tau = L**2 / (ALFA * (k * math.pi) ** 2)
        total += 240 / (k * math.pi) * math.sin(k * math.pi * x / L) * math.exp(-t / tau)
    return total


def ftcs(n, r, pasos):
    u = [U0] * n
    for _ in range(pasos):
        u = [u[i] + r * ((u[i - 1] if i > 0 else 0.0) - 2 * u[i] + (u[i + 1] if i < n - 1 else 0.0))
             for i in range(n)]
    return u


n = 19
dx = L / (n + 1)
print(round(1 / (2 * math.sin(n * math.pi / (2 * (n + 1))) ** 2), 4))  # => 0.5031
for r in (0.45, 0.5, 0.51, 0.52):
    dt = r * dx**2 / ALFA
    pasos = round(20 / dt)
    u = ftcs(n, r, pasos)
    print(f"r = {r}: {pasos} pasos, centro {u[n // 2]:9.3f} K, serie {u_serie(L / 2, pasos * dt):.3f} K")
```

```text
0.5031
r = 0.45: 153 pasos, centro    13.861 K, serie 13.973 K
r = 0.5: 138 pasos, centro    13.709 K, serie 13.921 K
r = 0.51: 135 pasos, centro    32.098 K, serie 13.973 K
r = 0.52: 132 pasos, centro -2511.654 K, serie 14.045 K
```

Con r = 0,45 y 0,5, el centro acierta en una o dos décimas (el error es el de la rejilla de 5 mm, que medirás luego). Con r = 0,51, solo un 1,4 % por encima del límite de 0,5031, ya va mal; con 0,52, la temperatura vale −2500 K y sigue creciendo. Lo que crece es el zigzag: el factor de amplificación del modo N es 1 − 4r·sin²(…), que con r = 0,52 vale −1,07, y su signo alternado da un zigzag que cambia de sentido en cada paso. El límite medido coincide con el que dicen los autovalores.

![Gráfica de la temperatura de la aleta sobre la de los bloques, de −10 a 50 K, frente a la posición, de 0 a 100 mm, después de unos 20 s simulados con FTCS y 19 nodos. Los puntos negros, unidos por una línea fina, son la solución con r = 0,5: una media onda suave con unos 14 K en el centro, sobre la curva continua de la serie del capítulo 20. Los puntos amarillos son la solución con r = 0,51: siguen la misma media onda, pero con un zigzag superpuesto que alterna de signo de un nodo al siguiente y llega a unos 32 K en el centro y a unos −4 K en los nodos vecinos.](figures/21-ode-ftcs-zigzag.svg "FTCS justo por encima del límite: el modo más rápido de la rejilla, un zigzag, crece en lugar de apagarse")

El precio del límite es el coste. Con nodos de 1 mm, el paso máximo es Δt = Δx²/(2α):

```python
for dx_mm in (5.0, 1.0, 0.1):
    dt = (dx_mm * 1e-3) ** 2 / (2 * ALFA)
    pasos = math.ceil(60 / dt)
    print(f"{dx_mm:4} mm: Δt ≤ {dt * 1e3:8.3f} ms, {pasos:9} pasos y {pasos * (L / (dx_mm * 1e-3) - 1) * 4:.1e} operaciones para 60 s")
```

```text
 5.0 mm: Δt ≤  145.335 ms,       413 pasos y 3.1e+04 operaciones para 60 s
 1.0 mm: Δt ≤    5.813 ms,     10321 pasos y 4.1e+06 operaciones para 60 s
 0.1 mm: Δt ≤    0.058 ms,   1032099 pasos y 4.1e+09 operaciones para 60 s
```

Cada vez que la rejilla se afina diez veces, el número de pasos se multiplica por cien y el de nodos por diez: mil veces más trabajo para simular el mismo minuto, y casi todo dedicado a no dejar crecer un zigzag que nadie quiere ver. En dos y tres dimensiones el límite es todavía más estricto (r ≤ 1/4 en 2D, como verás en el capítulo 22). Por eso FTCS solo se usa cuando el problema también necesita pasos cortos por otra razón, o en rejillas bastas.

## Euler implícito y el algoritmo de Thomas

El capítulo 16 ya sabe qué hacer con un sistema rígido: un método implícito. Euler implícito evalúa la derivada en el instante nuevo, y para la ecuación del calor eso da

```text
−r·u_{i−1}^(n+1) + (1 + 2r)·u_i^(n+1) − r·u_{i+1}^(n+1) = u_i^n
```

Ahora cada paso es un **sistema lineal** con N incógnitas. La ventaja es que es estable para cualquier r: el factor de amplificación de cada modo es 1/(1 + Δt·|λ_k|), menor que 1 siempre, y para los modos rápidos se acerca a 0, que es lo que hacen en la realidad (es L-estable, capítulo 16). El inconveniente sería resolver un sistema en cada paso, si no fuera porque la matriz es **tridiagonal**: cada ecuación solo tiene tres incógnitas.

La eliminación de Gauss (capítulo 5 de *Álgebra lineal*) aplicada a una matriz tridiagonal no crea ningún relleno: al restar la fila i − 1 a la i para anular el elemento de debajo de la diagonal, solo cambian la diagonal y el lado derecho de la fila i. La sustitución hacia atrás tampoco toca más que un vecino. El resultado es el **algoritmo de Thomas** (Llewellyn Thomas lo describió para este tipo de sistemas en un informe de 1949), una barrida hacia delante y otra hacia atrás:

```python
def thomas(abajo, diagonal, arriba, d):
    """Resuelve un sistema tridiagonal. abajo[0] y arriba[-1] no se usan. Devuelve (x, operaciones)."""
    n = len(d)
    c, e = [0.0] * n, [0.0] * n                  # arriba y lado derecho, ya eliminados
    c[0], e[0] = arriba[0] / diagonal[0], d[0] / diagonal[0]
    ops = 2
    for i in range(1, n):
        pivote = diagonal[i] - abajo[i] * c[i - 1]
        c[i] = arriba[i] / pivote if i < n - 1 else 0.0
        e[i] = (d[i] - abajo[i] * e[i - 1]) / pivote
        ops += 7
    x = [0.0] * n
    x[-1] = e[-1]
    for i in range(n - 2, -1, -1):
        x[i] = e[i] - c[i] * x[i + 1]
        ops += 2
    return x, ops
```

Unas nueve operaciones por incógnita: un sistema de 100 ecuaciones se resuelve con unas 900, frente a las (2/3)·100³ ≈ 670.000 de la eliminación de Gauss con la matriz llena. Compruébalo contra un sistema de solución conocida:

```python
n = 100
x_bueno = [math.cos(0.1 * i) for i in range(n)]
abajo, diag, arriba = [-1.0] * n, [2.5] * n, [-1.0] * n
d = [diag[i] * x_bueno[i] + (abajo[i] * x_bueno[i - 1] if i > 0 else 0.0)
     + (arriba[i] * x_bueno[i + 1] if i < n - 1 else 0.0) for i in range(n)]       # d = A·x_bueno
x, ops = thomas(abajo, diag, arriba, d)
print(max(abs(a - b) for a, b in zip(x, x_bueno)) < 1e-14, ops)  # => True 893
```

!!! nota "Sin pivotar"
    La eliminación de Gauss sin pivotar puede dividir por cero o amplificar errores (capítulo 8 de *Álgebra lineal*). El algoritmo de Thomas no pivota, y es seguro cuando la matriz es **diagonalmente dominante**: cada elemento de la diagonal es mayor, en valor absoluto, que la suma de los otros dos de su fila. Entonces todos los pivotes son mayores que cero y los coeficientes c[i] tienen módulo menor que 1, así que los errores no crecen en la barrida hacia atrás. Las matrices de la ecuación del calor implícita, con 1 + 2r en la diagonal y −r a los lados, lo son siempre. Para matrices tridiagonales sin esa propiedad hay que pivotar, como hace la rutina `gtsv` de LAPACK.

Con Thomas, un paso de Euler implícito cuesta lo mismo que unos dos de FTCS, y se puede dar con cualquier Δt.

## Crank-Nicolson y su oscilación

Euler implícito es de primer orden en el tiempo: el error baja como Δt. El **trapecio** del capítulo 16, que promedia la derivada al principio y al final del paso, es de segundo orden. Aplicado a la ecuación del calor se llama **Crank-Nicolson** (John Crank y Phyllis Nicolson lo publicaron en 1947 precisamente para problemas de conducción del calor):

```text
−(r/2)·u_{i−1}^(n+1) + (1 + r)·u_i^(n+1) − (r/2)·u_{i+1}^(n+1) = (r/2)·u_{i−1}^n + (1 − r)·u_i^n + (r/2)·u_{i+1}^n
```

También tridiagonal, y también estable para cualquier r. Los dos métodos caben en uno, el **método θ**, que pesa con θ el instante nuevo y con 1 − θ el viejo (θ = 1 es Euler implícito; θ = ½, Crank-Nicolson; θ = 0, FTCS):

```python
def paso_theta(u, r, theta):
    """Un paso del método θ para la aleta con los extremos a cero."""
    n = len(u)
    a = r * theta
    d = [u[i] + r * (1 - theta) * ((u[i - 1] if i > 0 else 0.0) - 2 * u[i] + (u[i + 1] if i < n - 1 else 0.0))
         for i in range(n)]
    x, _ = thomas([-a] * n, [1 + 2 * a] * n, [-a] * n, d)
    return x


def simular(n, dt, t_final, theta):
    dx = L / (n + 1)
    u = [U0] * n
    for _ in range(round(t_final / dt)):
        u = paso_theta(u, ALFA * dt / dx**2, theta)
    return u
```

El trapecio tiene una debilidad que el capítulo 16 ya señaló: es A-estable, pero no L-estable. Su factor de amplificación para un modo muy rápido es (1 − Δt·|λ|/2)/(1 + Δt·|λ|/2), que tiende a −1 en lugar de a 0. Un modo rápido no se apaga: cambia de signo en cada paso, casi sin perder amplitud. Con una temperatura inicial suave no se nota; con la de la aleta, que salta de 60 a 0 K en los extremos, sí. Dale un solo paso de 2 s a la aleta con 39 nodos (Δx = 2,5 mm, r ≈ 27,5) y mira los nodos junto al extremo:

```python
n, dt = 39, 2.0
dx = L / (n + 1)
r = ALFA * dt / dx**2
implicito, cn = paso_theta([U0] * n, r, 1.0), paso_theta([U0] * n, r, 0.5)
print(round(r, 1))  # => 27.5
print("x (mm)  serie  Euler impl.  Crank-Nicolson")
for i in range(4):
    x = (i + 1) * dx
    print(f"{x * 1e3:6.1f} {u_serie(x, dt):6.2f} {implicito[i]:12.2f} {cn[i]:14.2f}")
```

```text
27.5
x (mm)  serie  Euler impl.  Crank-Nicolson
   2.5   6.43        10.39         -31.72
   5.0  12.75        18.97         -10.11
   7.5  18.84        26.07           6.41
  10.0  24.61        31.93          19.04
```

Euler implícito da un perfil razonable, algo por encima de la serie (con un paso de 2 s se queda corto al enfriar). Crank-Nicolson, de segundo orden y supuestamente más preciso, da −32 K en el primer nodo y −10 K en el segundo, temperaturas por debajo de la de los bloques que no pueden existir: el salto inicial está en los modos altos, y el trapecio los devuelve invertidos en lugar de apagarlos. Con el tiempo se amortiguan (cada paso multiplica su amplitud por algo un poco menor que 1), pero durante muchos pasos el resultado tiene un zigzag sin sentido físico. Las soluciones habituales son dos: pasos más cortos al principio, o dar los primeros pasos con Euler implícito y seguir con Crank-Nicolson (el «arranque de Rannacher»). Los simuladores de circuitos tienen el mismo problema con el trapecio tras el flanco de una fuente, y lo resuelven igual: bajan a un método de orden 1 en el primer paso después de cada discontinuidad: ngspice, por ejemplo, vuelve a orden 1 en cada *breakpoint* de las fuentes.

## El orden, medido en el espacio y en el tiempo

Una solución discretizada tiene dos errores: el de la rejilla (las diferencias centradas en lugar de la segunda derivada) y el del paso de tiempo. Para medirlos por separado hace falta algo que no tenga uno de los dos, y el método de líneas lo tiene: el sistema de EDO tiene solución exacta, la suma de sus modos discretos, cada uno con su e^(λ_k·t). Repartir la temperatura inicial entre esos modos es una serie de senos discreta, con los mismos coeficientes que en el capítulo 20 cambiando la integral por una suma:

```python
def u_semidiscreta(n, t):
    """Solución exacta del sistema de EDO de n nodos (sin error de tiempo)."""
    u = [0.0] * n
    for k in range(1, n + 1):
        modo = [math.sin(k * math.pi * i / (n + 1)) for i in range(1, n + 1)]
        beta = 2 / (n + 1) * sum(U0 * m for m in modo)
        for i in range(n):
            u[i] += beta * modo[i] * math.exp(autovalor(k, n) * t)
    return u
```

El **error de la rejilla** es la diferencia entre esta solución y la serie del capítulo 20, en el centro de la aleta a los 2 s:

```python
print(" nodos  Δx (mm)  error (K)  cociente")
anterior = None
for n in (9, 19, 39, 79):
    error = u_semidiscreta(n, 2.0)[n // 2] - u_serie(L / 2, 2.0)
    cociente = "" if anterior is None else f"{anterior / error:.2f}"
    print(f"{n:5} {L / (n + 1) * 1e3:8.2f} {error:10.5f}  {cociente}")
    anterior = error
```

```text
 nodos  Δx (mm)  error (K)  cociente
    9    10.00   -0.47546  
   19     5.00   -0.12638  3.76
   39     2.50   -0.03216  3.93
   79     1.25   -0.00808  3.98
```

Cada vez que Δx se divide por dos, el error se divide por un número que tiende a cuatro: el método de líneas con la diferencia centrada es de **segundo orden en el espacio**, error ∝ Δx², como la caja de Laplace del capítulo 9 de *Electromagnetismo y ondas* y por la misma razón (el primer término que la diferencia centrada no reproduce es Δx²/12 por la cuarta derivada).

El **error del paso** es la diferencia entre lo que da cada método y la solución exacta del sistema de EDO, con la rejilla fija de 19 nodos:

```python
n = 19
exacta = u_semidiscreta(n, 2.0)[n // 2]
print("  Δt (s)  Euler impl.  cociente  Crank-Nicolson  cociente")
previo = None
for dt in (0.4, 0.2, 0.1, 0.05):
    errores = [simular(n, dt, 2.0, theta)[n // 2] - exacta for theta in (1.0, 0.5)]
    cocientes = ["", ""] if previo is None else [f"{p / e:.2f}" for p, e in zip(previo, errores)]
    print(f"{dt:7} {errores[0]:12.5f} {cocientes[0]:>9} {errores[1]:15.6f} {cocientes[1]:>9}")
    previo = errores
```

```text
  Δt (s)  Euler impl.  cociente  Crank-Nicolson  cociente
    0.4     -0.55744                  0.011003          
    0.2     -0.30503      1.83        0.003117      3.53
    0.1     -0.16064      1.90        0.000793      3.93
   0.05     -0.08262      1.94        0.000199      3.98
```

Euler implícito, de **primer orden** en el tiempo (el cociente tiende a dos); Crank-Nicolson, de **segundo** (tiende a cuatro), y con errores entre cincuenta y cuatrocientas veces más pequeños con el mismo paso. Con 19 nodos, el error de la rejilla en este punto era de 0,126 K: con Euler implícito, el error del tiempo lo supera hasta que el paso baja de 0,1 s; con Crank-Nicolson, ya con Δt = 0,4 s es diez veces menor. Como Δt ∝ Δx² equilibra los dos errores de Euler implícito pero Δt ∝ Δx basta con Crank-Nicolson, este último es el que se usa cuando la solución es suave (y con el arranque de la sección anterior cuando no lo es).

![Gráfica log-log del error en el centro de la aleta a los 2 s frente al paso de tiempo, de 0,05 a 0,4 s, con 19 nodos. Los puntos negros, Euler implícito, están casi sobre una recta de pendiente 1: de 0,56 K con Δt = 0,4 s a 0,083 K con 0,05 s. Los puntos azules, Crank-Nicolson, casi sobre una recta de pendiente 2, mucho más abajo: de 0,011 K a 0,0002 K. Una línea horizontal gris continua marca el error de la rejilla de 19 nodos, 0,126 K.](figures/21-ode-time-order.svg "El orden medido en el tiempo: Euler implícito baja como Δt y Crank-Nicolson como Δt²; la línea gris es el error de la rejilla")

## Con el ordenador: la aleta que se calienta

El transitorio del final del capítulo 20: la aleta está a la temperatura del aire, la base se pone a 60 K sobre él en t = 0, la punta está aislada y los lados pierden calor con h = 10 W/(m²·K). La serie daba, para la punta, 18,05 K a los 30 s, 33,63 K a los 60 s y 44,20 K a los 120 s, y el 63 % de su subida a los 50,1 s.

Dos cosas cambian respecto a la aleta de los bloques. La pérdida por los lados añade −α·m²·uᵢ a cada ecuación, que solo suma α·m²·Δt a la diagonal (sigue siendo tridiagonal y más dominante todavía). Y la punta aislada, ∂u/∂x = 0, se impone con un **nodo fantasma**: un nodo imaginario más allá de la punta con la misma temperatura que el nodo anterior a ella, uₙ₊₁ = uₙ₋₁, de modo que la diferencia centrada de la derivada en la punta sea cero. La ecuación del nodo de la punta queda con 2·uₙ₋₁ en lugar de uₙ₋₁ + uₙ₊₁. La base es un nodo fijo, a 60 K, que entra en el lado derecho de la primera ecuación.

```python
H_AIRE, PERIMETRO, AREA = 10.0, 2 * (20e-3 + 2e-3), 20e-3 * 2e-3
M2 = H_AIRE * PERIMETRO / (K_AL * AREA)        # m² de la ecuación de la aleta, 1/m²
BASE = 60.0                                    # K sobre el aire


def derivada_aleta(u, dx):
    """α·u″ − α·m²·u en los nodos 1…n (el n es la punta), con la base fija y nodo fantasma."""
    n = len(u)
    vecinos = [(BASE if i == 0 else u[i - 1]) + (u[i - 1] if i == n - 1 else u[i + 1]) for i in range(n)]
    return [ALFA * ((vecinos[i] - 2 * u[i]) / dx**2 - M2 * u[i]) for i in range(n)]


def aleta_cn(n, dt, t_final):
    """Crank-Nicolson para la aleta; devuelve la punta en cada paso y las operaciones de Thomas."""
    dx = L / n
    a = ALFA * dt / dx**2 / 2
    diag = [1 + 2 * a + ALFA * M2 * dt / 2] * n
    abajo = [-a] * (n - 1) + [-2 * a]           # la punta ve dos veces a su vecino
    arriba = [-a] * n
    u, punta, ops = [0.0] * n, [0.0], 0
    for _ in range(round(t_final / dt)):
        f = derivada_aleta(u, dx)
        d = [u[i] + dt / 2 * f[i] for i in range(n)]
        d[0] += a * BASE                        # la base en el instante nuevo
        u, o = thomas(abajo, diag, arriba, d)
        punta.append(u[-1])
        ops += o
    return punta, ops


punta, ops = aleta_cn(50, 1.0, 300.0)
print([round(punta[t], 2) for t in (30, 60, 120)])  # => [18.05, 33.63, 44.2]
print(ops)  # => 132900
```

Con 50 nodos (Δx = 2 mm) y pasos de un segundo, la punta coincide con la serie del capítulo 20 en las dos cifras decimales a los 30, 60 y 120 s. Trescientos pasos de Thomas, unas 133.000 operaciones en total. Con FTCS y la misma rejilla, el paso máximo sería de unos 23 ms (con el término del aire, algo menos), trece mil pasos para los mismos 300 s, y el error de la rejilla sería el mismo: los pasos cortos no compran precisión, solo estabilidad.

El 63 % de la subida final de la punta (que en el estacionario de la rejilla también es 47,06 K) se busca entre los pasos, interpolando linealmente entre los dos que lo rodean:

```python
def cruce(serie, objetivo, dt):
    for k in range(1, len(serie)):
        if serie[k] >= objetivo:
            return dt * (k - 1 + (objetivo - serie[k - 1]) / (serie[k] - serie[k - 1]))
    raise ValueError("no llega")


final = 60 / math.cosh(math.sqrt(M2) * L)
print(round(final, 2), round(cruce(punta, 0.632 * final, 1.0), 1))  # => 47.06 50.1
```

50,1 s, como la serie. Con la serie y con las diferencias finitas has llegado al mismo número por caminos completamente distintos, y esa es la mejor comprobación de que los dos están bien. Lo que la serie no podría hacer y las diferencias finitas sí: cambiar la sección a lo largo de la aleta, poner una conductividad que dependa de la temperatura o una base que se caliente con su propia constante de tiempo. Basta cambiar los coeficientes de cada fila de la matriz tridiagonal.

!!! nota "Con scipy"
    El método de líneas convierte la EDP en un sistema de EDO que cualquier integrador rígido resuelve, y es lo que se hace en la práctica cuando se quiere paso variable: se le pasa a `solve_ivp` el lado derecho, el método `BDF` o `Radau` del capítulo 16 y, para que no calcule el jacobiano lleno por diferencias, su patrón de no nulos con `jac_sparsity`. Para la aleta de 50 nodos, con las tolerancias por defecto:

    ```py
    import numpy as np
    from scipy.integrate import solve_ivp
    from scipy.sparse import diags

    n, dx = 50, L / 50
    def f(t, u):
        return np.array(derivada_aleta(list(u), dx))
    patron = diags([1.0, 1.0, 1.0], [-1, 0, 1], shape=(n, n))
    sol = solve_ivp(f, (0, 300), np.zeros(n), method="BDF", jac_sparsity=patron, t_eval=[30, 60, 120])
    print(np.round(sol.y[-1], 2), sol.nfev, sol.njev, sol.nlu)
    # [18.05 33.62 44.21] 244 2 29
    ```

    Las mismas cifras salvo una centésima (la tolerancia relativa por defecto es 10⁻³), con 244 evaluaciones del lado derecho, dos jacobianos y 29 factorizaciones, y un paso que el integrador ajusta solo.

## Resumen

- El método de líneas discretiza solo el espacio: la ecuación del calor se convierte en un sistema **u**′ = A·**u** con A tridiagonal, un nodo por ecuación. Sus autovalores son −(4α/Δx²)·sin²(kπ/(2(N + 1))): los modos lentos coinciden con los de la aleta continua y los rápidos, no.
- El cociente entre el autovalor más rápido y el más lento crece como N²: la discretización de una ecuación parabólica es un sistema **rígido**.
- FTCS (Euler explícito) es estable solo si r = α·Δt/Δx² ≤ 1/2, que es la región de estabilidad de Euler aplicada al autovalor más rápido. Por encima crece un zigzag. Afinar la rejilla diez veces multiplica el trabajo por mil.
- Euler implícito y Crank-Nicolson son estables con cualquier paso y cada paso es un sistema tridiagonal que el algoritmo de Thomas resuelve con unas nueve operaciones por incógnita, sin pivotar porque la matriz es diagonalmente dominante.
- Crank-Nicolson (el trapecio) es de segundo orden en el tiempo pero no L-estable: con datos iniciales con saltos y pasos grandes, oscila. Se arregla arrancando con Euler implícito.
- Medidos por separado con la solución exacta del sistema de EDO: el error de la rejilla baja como Δx²; el del tiempo, como Δt con Euler implícito y como Δt² con Crank-Nicolson.
- Una punta aislada se impone con un nodo fantasma, y la convección lateral solo cambia la diagonal. La aleta simulada con Crank-Nicolson reproduce la serie del capítulo 20.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica, sin hacer cuentas, por qué con FTCS el error que crece cuando r > 1/2 tiene forma de zigzag de un nodo de ancho y no, por ejemplo, de media onda.</summary>

Cada modo de la rejilla se multiplica en cada paso por su factor de amplificación, 1 + Δt·λ_k = 1 − 4r·sin²(kπ/(2(N + 1))). El seno al cuadrado va de casi 0 (modo 1, media onda) a casi 1 (modo N, zigzag). Así que el factor va de casi 1 (el modo lento apenas cambia en un paso) a casi 1 − 4r para el zigzag. Con r = 1/2, el del zigzag vale casi −1: cambia de signo en cada paso sin crecer. Con r un poco mayor, su módulo pasa de 1 y crece; los demás modos siguen con factores de módulo menor que 1. El primero en volverse inestable es el que tiene el autovalor más grande, el zigzag, y como su factor es negativo, además de crecer alterna de signo de un paso al siguiente.

Es lo que dice la región de estabilidad de Euler del capítulo 16: un círculo de radio 1 centrado en −1, que el autovalor más negativo, multiplicado por Δt, abandona por el punto −2.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula con Euler implícito y con Crank-Nicolson la temperatura del centro de la aleta de los bloques a los 2 s, con 19 nodos y un solo paso de 2 s. ¿Cuál se equivoca menos y por qué?</summary>

```python
n = 19
exacta = u_serie(L / 2, 2.0)
uno_bi = simular(n, 2.0, 2.0, 1.0)[n // 2]
uno_cn = simular(n, 2.0, 2.0, 0.5)[n // 2]
print(round(exacta, 3), round(uno_bi, 3), round(uno_cn, 3))  # => 59.157 57.289 58.835
```

Euler implícito da 57,3 K, casi dos grados por debajo; Crank-Nicolson, 58,8 K, a 0,32 K de la serie (y parte de esa diferencia es el error de la rejilla, 0,13 K). En el centro, a los 2 s, la temperatura apenas ha bajado y lo que cuenta es la precisión con que se siguen los modos lentos y medios: Crank-Nicolson es de segundo orden y los sigue bien incluso con un paso que ya es un sexto de τ₁. Euler implícito «apaga» de más cada modo en un paso grande (su factor 1/(1 + Δt·|λ|) es menor que el exacto e^(−Δt·|λ|)) y el centro baja demasiado. Lejos del centro, junto a los extremos, Crank-Nicolson tendría el zigzag de la sección de su oscilación: en un mismo paso, un método puede ganar en un sitio y perder en otro.
</details>

<details class="ej" markdown="1">
<summary>3. Un firmware estima la temperatura de la punta de un disipador a partir de la de su base con un modelo de diferencias finitas que corre cada 100 ms en un microcontrolador sin coma flotante rápida. ¿FTCS o implícito? Calcula el número de nodos máximo con el que FTCS es estable para la aleta de referencia con ese paso.</summary>

El paso lo fija el firmware (100 ms), y FTCS es estable mientras r = α·Δt/Δx² ≤ 1/2 (algo menos con el término del aire), es decir, Δx ≥ √(2·α·Δt):

```python
dt = 0.1
dx_min = math.sqrt(2 * ALFA * dt)
print(round(dx_min * 1e3, 2), "mm;", math.floor(L / dx_min), "nodos como mucho")  # => 4.15 mm; 24 nodos como mucho
```

Con nodos de 4,2 mm o más grandes, unos 24 a lo largo de la aleta, FTCS es estable a 10 Hz, y cada paso cuesta unas cuatro operaciones por nodo, menos de cien en total. El error de la rejilla con esos nodos es de unas centésimas de grado (la tabla de orden en el espacio: 0,06 K con 5 mm), muy por debajo de lo que mide un sensor. Es una elección razonable: un implícito con Thomas costaría unas nueve operaciones por nodo, con divisiones, y solo compensaría si quisieras nodos más finos o pasos más largos. Si el modelo tuviera que correr cada 10 ms, Δx mínimo bajaría a 1,3 mm, más de los nodos que hacen falta para la precisión: el paso corto lo impone el firmware, no el problema. Para la aritmética en coma fija, el factor r tiene que representarse con suficientes bits, y FTCS tiene la ventaja de que todos sus coeficientes (r y 1 − 2r) son positivos con r ≤ 1/2, así que no amplifica los errores de redondeo.
</details>
