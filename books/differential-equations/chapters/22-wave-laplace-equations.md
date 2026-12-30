# Ondas, Laplace y las tres familias de EDP

La ecuación del calor tiene una forma muy concreta: una derivada primera en el tiempo y una segunda en el espacio. Cambiar una sola cosa cambia por completo el comportamiento. Con una derivada **segunda** en el tiempo, la ecuación ya no alisa ni olvida: transporta formas a una velocidad fija y las devuelve rebotadas, como una cuerda de guitarra o una línea de transmisión. Sin derivada en el tiempo, no hay evolución: hay un equilibrio, y cada punto depende a la vez de todo el contorno, como el potencial de la caja del capítulo 9 de *Electromagnetismo y ondas* o la temperatura final de una placa.

Este capítulo recorre las dos que faltan. Primero la **ecuación de ondas** en una cuerda: sus modos y por qué una cuerda suena afinada, la solución de d'Alembert (que el capítulo 20 de *Electromagnetismo y ondas* dedujo para la luz y aquí se usa para entender los rebotes), el esquema explícito con su **condición CFL** medida y la **dispersión numérica**, el error que no destruye la solución pero la desafina. Después, la clasificación que separa las EDP de segundo orden en **parabólicas, hiperbólicas y elípticas**, y lo que eso dice del método numérico que toca. Y por último **Laplace y Poisson**, vistos desde la ecuación del calor: la relajación de Jacobi resulta ser la ecuación del calor con el paso más grande posible. Al final programarás una cuerda digital y verás por qué las notas agudas se desafinan.

## La cuerda vibrante

Una cuerda tensa, fija en los dos extremos, de longitud L, con una tensión T₀ (en newtons) y una masa por unidad de longitud μ (en kg/m). Llama u(x, t) al desplazamiento vertical de cada punto. Como con el calor, el modelo sale de cortarla en trozos de longitud Δx y aplicar una ley conocida a cada uno, ahora la segunda de Newton.

Sobre un trozo tiran sus dos vecinos con la tensión T₀, cada uno en la dirección de la cuerda en ese extremo. Si la cuerda está inclinada un ángulo pequeño, la componente vertical de esa fuerza es T₀ por la pendiente, T₀·∂u/∂x. La fuerza neta es la diferencia entre la del extremo derecho y la del izquierdo, y la masa del trozo, μ·Δx, por su aceleración:

```text
μ·Δx · ∂²u/∂t² = T₀·∂u/∂x(x + Δx) − T₀·∂u/∂x(x)
```

Dividiendo entre Δx y haciendo Δx → 0, la diferencia de pendientes entre Δx es la segunda derivada:

```text
∂²u/∂t² = c² · ∂²u/∂x²,      c = √(T₀/μ)
```

Es la **ecuación de ondas**, la misma que el capítulo 20 de *Electromagnetismo y ondas* sacó de las ecuaciones de Maxwell con c = 1/√(μ₀·ε₀), y la misma que gobierna una línea de transmisión sin pérdidas (capítulo 23 de *Electromagnetismo y ondas*) con c = 1/√(L′·C′).

La diferencia con el calor está en el orden de la derivada temporal. Allí, la curvatura daba la **velocidad** de cambio: un punto en una colina se enfriaba hasta que la colina desaparecía. Aquí, la curvatura da la **aceleración**: el punto se acelera hacia abajo, gana velocidad, se pasa del equilibrio y sigue. Lo que en el calor era decaimiento, aquí es oscilación.

Hay dos hipótesis escondidas: ángulos pequeños (la pendiente aproxima al seno y la tensión no cambia) y ni rozamiento ni rigidez de flexión. La rigidez de una cuerda real añade un término con la cuarta derivada que sube un poco los armónicos altos (la **inarmonicidad** de las cuerdas de piano).

La cuerda de referencia del capítulo es la de una guitarra afinada en La₂, 110 Hz, con 650 mm de longitud vibrante (la escala habitual de una guitarra clásica). No hace falta conocer su tensión ni su masa por separado: como verás enseguida, la frecuencia fija la velocidad de las ondas.

## Modos: por qué una cuerda suena afinada

La separación de variables del capítulo 20 funciona igual. Con u = X(x)·G(t) y los extremos fijos, X″ = −λ·X con X(0) = X(L) = 0 da los mismos senos, X_k = sin(kπx/L), y la parte temporal cumple ahora una ecuación de segundo orden:

```text
G″ = −c²·λ_k·G   ⟹   G(t) = a_k·cos(ω_k·t) + b_k·sin(ω_k·t),      ω_k = k·π·c/L
```

Es un oscilador armónico sin rozamiento, el del capítulo 6, con su propia frecuencia. Cada modo **oscila** en lugar de apagarse, y las frecuencias son f_k = k·c/(2L): múltiplos exactos de la fundamental, f₁ = c/(2L). Una cuerda ideal produce una **serie armónica**, la razón física de que suene a una nota definida. Con f₁ = 110 Hz y L = 0,65 m:

```python
import math

L = 0.65                     # m, longitud vibrante
F1 = 110.0                   # Hz, La2
C = 2 * L * F1               # m/s, velocidad de las ondas en la cuerda
print(C, "m/s")  # => 143.0 m/s
print([round(k * C / (2 * L)) for k in range(1, 7)])  # => [110, 220, 330, 440, 550, 660]
```

143 m/s: una perturbación cruza los 65 cm de cuerda en 4,5 ms, ida y vuelta en 9,1 ms, que es el periodo de la fundamental. Sin rozamiento, la energía de la cuerda, ½·∫(μ·u_t² + T₀·u_x²) dx (la cinética más la elástica), se conserva; lo demuestra una integración por partes como la de la unicidad del capítulo 20, con la diferencia de que ahora sale cero en lugar de algo negativo. La ecuación de ondas no tiene la flecha del tiempo de la del calor: corrida hacia atrás es igual de buena.

¿Qué armónicos suenan? Depende de cómo se excite la cuerda, y eso lo dicen los coeficientes de la serie de Fourier de la forma inicial. Si se pulsa en un punto p, desplazándola una altura h y soltándola sin velocidad, la forma inicial es un triángulo con el vértice en p, los b_k son cero (no hay velocidad inicial) y los a_k salen de la integral del capítulo 20, que para un triángulo se hace a mano:

```text
a_k = 2·h·L² / (π²·k²·p·(L − p)) · sin(k·π·p/L)
```

Pulsando a un quinto de la longitud (cerca del puente, donde se suele tocar) con 2 mm de desplazamiento:

```python
H = 2.0                      # mm, desplazamiento del punto pulsado
P = L / 5                    # punto pulsado, a un quinto de la cuerda


def a_k(k):
    return 2 * H * L**2 / (math.pi**2 * k**2 * P * (L - P)) * math.sin(k * math.pi * P / L)


def triangulo(x):
    return H * x / P if x <= P else H * (L - x) / (L - P)


def coef_numerico(k, n=4000):
    dx = L / n
    return 2 / L * sum(triangulo((j + 0.5) * dx) * math.sin(k * math.pi * (j + 0.5) * dx / L) for j in range(n)) * dx


print(all(abs(a_k(k) - coef_numerico(k)) < 1e-6 for k in range(1, 11)))  # => True
print([round(a_k(k), 3) + 0.0 for k in range(1, 11)])  # => [1.489, 0.602, 0.268, 0.093, 0.0, -0.041, -0.049, -0.038, -0.018, 0.0]
```

Los armónicos 5 y 10 faltan: el seno sin(kπ/5) se anula, porque esos modos tienen un nodo justo en el punto pulsado y no se les puede dar energía tirando de él. Por eso un guitarrista cambia el timbre pulsando más cerca o más lejos del puente, y un sensor en un nodo de un modo no lo ve. Los coeficientes caen como 1/k², más deprisa que los del escalón térmico (1/k), porque el triángulo es continuo y solo tiene esquinas, no saltos.

## d'Alembert y las reflexiones

La serie no es la única forma de escribir la solución. El capítulo 20 de *Electromagnetismo y ondas* comprobó que cualquier forma f(x − c·t) cumple la ecuación de ondas, y que la solución general es la suma de una forma que viaja a la derecha y otra a la izquierda (Jean le Rond d'Alembert, 1747, precisamente para la cuerda vibrante). Con velocidad inicial cero, la forma inicial se parte en dos mitades iguales que se separan:

```text
u(x, t) = ½·[F(x − c·t) + F(x + c·t)]
```

Lo nuevo aquí son los extremos fijos. F tiene que estar definida para cualquier x, no solo entre 0 y L, y la forma de conseguirlo es la misma que convertía la temperatura inicial en una serie de senos: extender la forma inicial de manera **impar** respecto a cada extremo (F(−x) = −F(x)) y periódica con periodo 2L. Así, en x = 0, las dos mitades valen siempre lo mismo con signo contrario y suman cero. La lectura física es una **reflexión con inversión**: cuando la mitad que va hacia la izquierda llega al extremo fijo, la «imagen» invertida que venía desde fuera entra en la cuerda y sale hacia la derecha boca abajo. Es la reflexión con Γ = −1 en un cortocircuito del capítulo 22 de *Electromagnetismo y ondas*.

```python
def extension(x):
    """La forma inicial extendida de forma impar y con periodo 2L."""
    x = x % (2 * L)
    return triangulo(x) if x <= L else -triangulo(2 * L - x)


def dalembert(x, t):
    return 0.5 * (extension(x - C * t) + extension(x + C * t))


def serie(x, t, terminos=4000):
    return sum(a_k(k) * math.sin(k * math.pi * x / L) * math.cos(k * math.pi * C * t / L) for k in range(1, terminos))


for x, t in ((0.1, 0.0), (0.3, 0.001), (0.5, 0.0037)):
    print(round(dalembert(x, t), 5), round(serie(x, t), 5))
```

```text
1.53846 1.53846
1.34615 1.34615
-0.95288 -0.95288
```

Las dos fórmulas coinciden: la cuerda como suma de **ondas estacionarias** o como formas que viajan y rebotan. Para calcular, d'Alembert es mucho más barato; para saber qué frecuencias suenan, la serie.

![Seis instantáneas de la cuerda pulsada a un quinto de su longitud, una debajo de otra, con la posición de 0 a 650 mm en horizontal y el desplazamiento de −2 a 2 mm en vertical. En t = 0, un triángulo con el vértice de 2 mm a 130 mm. A 0,5 ms, el vértice se ha partido en dos esquinas que se separan, una hacia cada lado, y la forma ha bajado a unos 1,7 mm. A 1,5 ms, la esquina que iba a la izquierda ya ha rebotado en el extremo y vuelve invertida, un poco por debajo del eje, mientras la otra, a algo más de 1 mm, sigue hacia la derecha. A 2,5 ms, la parte invertida baja a unos −0,9 mm hacia los 230 mm y la positiva, de unos 0,6 mm, está hacia los 480 mm. A 4,5 ms, medio periodo, la cuerda es el triángulo inicial reflejado y boca abajo, con el vértice de −2 mm a 520 mm. A 9,1 ms, un periodo completo, vuelve a ser el triángulo inicial.](figures/22-ode-plucked-string.svg "La cuerda pulsada según d'Alembert: la forma se parte en dos, rebota invertida en los extremos y se recompone cada periodo")

## El esquema explícito y la condición CFL

Para resolver la ecuación de ondas en una rejilla, lo natural es la diferencia centrada en el espacio y también en el tiempo, la misma que la segunda derivada del capítulo 21 aplicada a t. Con nodos separados Δx y pasos Δt, y uᵢⁿ el desplazamiento del nodo i en el paso n:

```text
u_i^(n+1) = 2·u_i^n − u_i^(n−1) + r²·(u_{i−1}^n − 2·u_i^n + u_{i+1}^n),      r = c·Δt/Δx
```

Cada paso necesita los dos anteriores (la ecuación es de segundo orden en el tiempo). Para el primero, con velocidad inicial cero, el valor «anterior» se elimina con una expansión de Taylor: uᵢ¹ = uᵢ⁰ + (r²/2)·(uᵢ₋₁⁰ − 2uᵢ⁰ + uᵢ₊₁⁰). Es el **salto de rana** (*leapfrog*), y es el mismo esquema que el FDTD del capítulo 25 de *Electromagnetismo y ondas*, que avanzaba Ez y Hy alternados medio paso: eliminando Hy de aquellas dos reglas sale exactamente esta. Allí se vio que el número de Courant no puede pasar de 1; aquí se puede ver por qué.

```python
def onda(n, r, pasos, forma):
    """Cuerda de n intervalos con los extremos fijos; devuelve u tras `pasos` pasos de salto de rana."""
    dx = L / n
    previo = [forma(i * dx) for i in range(n + 1)]
    actual = [0.0] + [previo[i] + r**2 / 2 * (previo[i - 1] - 2 * previo[i] + previo[i + 1])
                      for i in range(1, n)] + [0.0]
    for _ in range(pasos - 1):
        siguiente = [0.0] + [2 * actual[i] - previo[i] + r**2 * (actual[i - 1] - 2 * actual[i] + actual[i + 1])
                             for i in range(1, n)] + [0.0]
        previo, actual = actual, siguiente
    return actual


n = 50
for r in (1.0, 0.9, 1.02):
    dt = r * (L / n) / C
    pasos = round(0.0037 / dt)
    u = onda(n, r, pasos, triangulo)
    error = max(abs(u[i] - dalembert(i * L / n, pasos * dt)) for i in range(n + 1))
    print(f"r = {r}: {pasos} pasos, error máximo {error:.1e} mm")
```

```text
r = 1.0: 41 pasos, error máximo 1.0e-15 mm
r = 0.9: 45 pasos, error máximo 4.6e-02 mm
r = 1.02: 40 pasos, error máximo 9.3e+03 mm
```

Tres resultados muy distintos. Con r = 1, el error es el del redondeo: el esquema es **exacto**. Con r = 0,9, un error del 2 % de la amplitud, el normal de una discretización. Con r = 1,02, la cuerda se ha desplazado nueve metros en 40 pasos: el esquema ha explotado.

La explicación es geométrica y vale para cualquier ecuación hiperbólica. En la solución de d'Alembert, el valor en (x, t) solo depende de la forma inicial entre x − c·t y x + c·t: es su **dominio de dependencia**, un triángulo en el plano (x, t) cuyos lados son las rectas x ± c·t, las **características**. El esquema numérico también tiene uno: cada paso mira un nodo a cada lado, así que tras n pasos solo ha visto n nodos a cada lado, un triángulo de pendiente Δx/Δt. Si ese triángulo numérico es más estrecho que el físico (c·Δt > Δx, es decir, r > 1), la solución verdadera depende de datos que el esquema no ha mirado nunca, y no puede converger a ella. Es la condición de **Courant-Friedrichs-Lewy** (CFL), que Richard Courant, Kurt Friedrichs y Hans Lewy publicaron en 1928: el dominio de dependencia numérico tiene que contener al físico. Que además explote es cosa de este esquema: el factor de amplificación de los modos rápidos pasa de módulo 1, como el zigzag de FTCS en el capítulo 21.

Con r = 1 justo, los dos triángulos coinciden, y en una dimensión pasa algo especial: la rejilla transporta cada forma exactamente un nodo por paso, como la frontera de Mur con S = 1 del capítulo 25 de *Electromagnetismo y ondas*. Es una coincidencia de la ecuación en 1D con c constante; en 2D, o con c variable, ningún r es exacto en todas partes.

![Dos rejillas de nodos en el plano espacio-tiempo, una encima de otra, con la posición en horizontal y cinco filas de pasos, de n = 0 abajo a n = 4 arriba, donde está el punto P. En las dos, dos rectas azules continuas bajan desde P, las características x ± c·t, y delimitan sobre la fila de abajo el dominio de dependencia físico, sombreado en azul claro. Las líneas discontinuas bajan desde P un nodo por paso y encierran los nodos que el esquema usa para llegar a P, rellenos de color. Arriba, con r = 0,5, el triángulo del esquema (negro, de 9 nodos de base) es más ancho que el físico (de 5 nodos) y lo contiene. Abajo, con r = 1,5, el triángulo del esquema (amarillo, los mismos 9 nodos) es más estrecho que el físico (13 nodos), y una flecha amarilla rotulada «sin ver» señala el extremo del tramo azul que queda fuera del esquema.](figures/22-ode-cfl-cones.svg "La condición CFL: el dominio de dependencia del esquema tiene que contener al de la ecuación")

Compara con el calor. Allí el límite era Δt ≤ Δx²/(2α): afinar la rejilla diez veces obligaba a pasos cien veces más cortos. Aquí es Δt ≤ Δx/c: diez veces más fina, pasos diez veces más cortos. Por eso las ecuaciones hiperbólicas se resuelven casi siempre con métodos **explícitos**: el límite de estabilidad está en la escala de la precisión que se quiere, y un paso explícito es mucho más barato. Las parabólicas, al revés, piden implícitos.

## La dispersión numérica

Con r < 1 el esquema es estable, pero no exacto: ¿qué error comete? No es que la amplitud se pierda (el salto de rana no tiene disipación: los modos ni crecen ni se apagan); es que cada modo oscila a una frecuencia un poco distinta de la buena. Sustituyendo un modo uᵢⁿ = cos(ω·n·Δt)·sin(k·i·Δx) en el esquema y usando las identidades del coseno de una suma, sale una relación exacta entre ω y k, la **relación de dispersión** del esquema:

```text
sin(ω·Δt/2) = r · sin(k·Δx/2)
```

Para kΔx pequeño, los dos senos se confunden con sus argumentos y queda ω = c·k, la de la ecuación continua: todas las frecuencias viajan a c. Para kΔx grande (pocos nodos por longitud de onda), ω se queda corta, cada modo viaja más despacio que c, y más despacio cuanto más corto es. Un pulso, que es una suma de muchos modos, se deforma: sus componentes de alta frecuencia se quedan atrás y forman una cola de oscilaciones. Es la **dispersión numérica**, y no tiene nada que ver con la dispersión física de los materiales del capítulo 21 de *Electromagnetismo y ondas*: es un artefacto de la rejilla. Con r = 1 los dos lados son iguales para todo k (la relación se queda en ω·Δt/2 = k·Δx/2), y la dispersión desaparece; por eso ese caso era exacto.

La velocidad de fase de la rejilla, ω/k, comparada con c, depende solo de r y del número de nodos por longitud de onda, N_λ = 2π/(k·Δx):

```python
def velocidad_relativa(nodos_por_onda, r):
    kdx = 2 * math.pi / nodos_por_onda
    return 2 * math.asin(r * math.sin(kdx / 2)) / (r * kdx)


print(" nodos por onda   r = 0,5   r = 0,9")
for nl in (4, 8, 16, 32):
    print(f"{nl:15} {velocidad_relativa(nl, 0.5):9.4f} {velocidad_relativa(nl, 0.9):9.4f}")
```

```text
 nodos por onda   r = 0,5   r = 0,9
              4    0.9202    0.9759
              8    0.9805    0.9949
             16    0.9952    0.9988
             32    0.9988    0.9997
```

Con 4 nodos por longitud de onda, la onda va un 8 % más despacio que c con r = 0,5 (un 2,4 % con r = 0,9); con 16, un 0,5 %. El error baja como 1/N_λ², segundo orden, y es menor cuanto más cerca de 1 está r. La regla práctica de los simuladores de ondas (de sonido, de luz, sísmicos) es pedir entre 10 y 20 nodos por la longitud de onda más corta que interese, y lo que se pierde en el resto aparece como un desfase que se acumula con el camino recorrido: un pulso que cruza mil longitudes de onda con un error de fase del 0,1 % llega con un desfase de una longitud de onda entera.

## Tres familias de EDP

Calor, ondas y Laplace son los tres representantes de las EDP lineales de segundo orden en dos variables. Si se escribe la parte de segundo orden como

```text
a·u_xx + 2b·u_xy + c·u_yy + (términos de orden menor) = 0
```

el signo de b² − a·c decide el tipo, con los nombres de las cónicas a·x² + 2b·x·y + c·y² = 1: **elíptica** si es negativo, **parabólica** si es cero e **hiperbólica** si es positivo. En las variables (x, t), la ecuación del calor tiene a = α y nada más (la derivada en t es de primer orden): b² − ac = 0, parabólica. La de ondas, u_tt − c²·u_xx = 0, tiene a = −c² y c = 1: positivo, hiperbólica. La de Laplace, u_xx + u_yy = 0: negativo, elíptica. Con coeficientes que dependen del punto, el tipo puede cambiar: el flujo de aire alrededor de un ala es elíptico donde es subsónico e hiperbólico donde es supersónico.

El nombre importa porque dice cómo viaja la información, y de ahí sale el método:

| | Hiperbólica (ondas) | Parabólica (calor) | Elíptica (Laplace) |
|---|---|---|---|
| Información | a velocidad finita, por las características | a velocidad infinita, pero amortiguada | todo el contorno influye en cada punto a la vez |
| Datos | estado inicial (posición y velocidad) y contorno | estado inicial y contorno | solo el contorno |
| Comportamiento | conserva y transporta formas; las discontinuidades viajan | alisa; olvida los detalles | la solución más suave compatible con el contorno |
| Paso explícito | Δt ≤ Δx/c (CFL) | Δt ≤ Δx²/(2α) | no hay tiempo |
| Método habitual | explícito, con r cerca del límite | implícito (Crank-Nicolson, BDF) | un sistema lineal grande: iterativo o directo disperso |

La elíptica es el **estado final** de la parabólica: una placa con los bordes fijos evoluciona con la ecuación del calor y termina en la solución de Laplace (o de Poisson, si hay fuentes dentro). Esa relación explica, en la sección siguiente, por qué la relajación es tan lenta.

## Laplace y Poisson: el calor sin tiempo

El capítulo 9 de *Electromagnetismo y ondas* resolvió la ecuación de Laplace en una caja cuadrada con la tapa a 1 V por **relajación**: sustituir cada nodo por la media de sus cuatro vecinos, una y otra vez (Jacobi), usar los valores nuevos en cuanto se tienen (Gauss-Seidel) o pasarse un poco con un factor ω (SOR). El capítulo 24 de *Álgebra lineal* miró lo mismo desde la matriz, explicó por qué Jacobi necesita del orden de n² pasadas con n intervalos por lado (su radio espectral es cos(π/n)) y lo comparó con el gradiente conjugado, que necesita del orden de n. No lo repito. Lo que añade la ecuación del calor es **por qué**.

Escribe FTCS en dos dimensiones para la placa, con nodos a la misma distancia h en x y en y y r = α·Δt/h²:

```text
u_ij^(n+1) = u_ij^n + r·(u_{i−1,j} + u_{i+1,j} + u_{i,j−1} + u_{i,j+1} − 4·u_ij)^n
```

Su límite de estabilidad es r ≤ 1/4 (la cuenta del capítulo 21 con un autovalor que ahora es la suma de dos, uno por dirección). Y con r = 1/4 justo, el término −4r·uᵢⱼ cancela al propio uᵢⱼ y queda

```text
u_ij^(n+1) = (u_{i−1,j} + u_{i+1,j} + u_{i,j−1} + u_{i,j+1})^n / 4
```

la media de los cuatro vecinos: **una pasada de Jacobi es un paso de la ecuación del calor con el paso más grande que permite FTCS**. Compruébalo con la caja del capítulo 9 de *Electromagnetismo y ondas*:

```python
def caja(n):
    v = [[0.0] * (n + 1) for _ in range(n + 1)]
    for i in range(1, n):
        v[i][n] = 1.0                            # la tapa a 1 V
    return v


def jacobi(v):
    n = len(v) - 1
    nuevo = [fila[:] for fila in v]
    for i in range(1, n):
        for j in range(1, n):
            nuevo[i][j] = (v[i - 1][j] + v[i + 1][j] + v[i][j - 1] + v[i][j + 1]) / 4
    return nuevo


def ftcs_2d(v, r):
    n = len(v) - 1
    nuevo = [fila[:] for fila in v]
    for i in range(1, n):
        for j in range(1, n):
            nuevo[i][j] = v[i][j] + r * (v[i - 1][j] + v[i + 1][j] + v[i][j - 1] + v[i][j + 1] - 4 * v[i][j])
    return nuevo


a, b = caja(16), caja(16)
for _ in range(30):
    a, b = jacobi(a), ftcs_2d(b, 0.25)
print(max(abs(x - y) for fa, fb in zip(a, b) for x, y in zip(fa, fb)) == 0.0)  # => True
```

Idénticos, bit a bit. Y ahora la lentitud de Jacobi tiene una lectura física: relajar la rejilla es esperar a que se enfríe una placa, y la placa tarda lo que tarda su modo más lento. El factor por el que se multiplica ese modo en cada paso es 1 − 4r·(sin²(π/(2n)) + sin²(π/(2n))), que con r = 1/4 vale 1 − 2·sin²(π/(2n)) = cos(π/n): el radio espectral de Jacobi del capítulo 24 de *Álgebra lineal* es el factor de amplificación del modo fundamental de la placa. El número de pasadas para reducir el error un factor 10⁶ es el número de pasos de tiempo que tarda el modo lento en apagarse, del orden del tiempo de difusión L²/α dividido por el paso máximo h²/(4α), es decir, proporcional a n²:

```python
for n in (16, 32, 64):
    pasadas = math.log(1e-6) / math.log(math.cos(math.pi / n))
    print(n, round(pasadas), round(pasadas / n**2, 3))
```

```text
16 712 2.782
32 2862 2.795
64 11463 2.798
```

El cociente se estabiliza en 2·ln(10⁶)/π² ≈ 2,80: las pasadas crecen exactamente como n². Los métodos mejores son mejores porque no imitan la difusión. Gauss-Seidel la acelera un factor 2. SOR, al pasarse, es como dar pasos de tiempo mayores que el límite de estabilidad en los modos lentos sin que exploten los rápidos, y baja a n pasadas. El gradiente conjugado elige en cada paso la mejor combinación de todo lo calculado. Y el **multimalla** (*multigrid*) le da la vuelta a la observación: los modos que Jacobi apaga despacio son los suaves, de longitud de onda larga, pero en una rejilla el doble de basta esos mismos modos son el doble de finos y se apagan cuatro veces más deprisa. Relajando un poco en la rejilla fina (que se come los zigzags), pasando el error a una rejilla más basta, relajando allí, y así sucesivamente, se consigue un número de pasadas que no crece con n. El proyecto del capítulo 24 usará el gradiente conjugado.

La ecuación de **Poisson**, ∇²u = −f, es Laplace con fuentes: en una placa que genera calor por unidad de área q (en W/m²) y que solo lo saca por los bordes, k·t·∇²T = −q, con t el grosor. En la rejilla, cada ecuación gana un término fijo, 4uᵢⱼ − (vecinos) = h²·fᵢⱼ, y los métodos no cambian.

## Con el ordenador: afinar una cuerda digital

La **síntesis por modelado físico** de instrumentos simula la cuerda en lugar de grabarla: es el principio del algoritmo de Karplus-Strong (1983) y de las guías de onda digitales de los sintetizadores. La versión más directa es el esquema de este capítulo, con un paso por muestra de audio (Δt = 1/44.100 s) y la salida en un nodo. El problema es afinarla.

Con r = 1 el esquema es exacto, así que parece la elección obvia. Pero r = 1 obliga a Δx = c·Δt, y la cuerda tiene que medir un número entero de intervalos: n = L/(c·Δt) = f_m/(2·f₁), con f_m la frecuencia de muestreo. Redondeando n, la fundamental que sale es f_m/(2n), no la que se quería. El error se mide en **cents** (centésimas de semitono, 1200·log₂ del cociente de frecuencias; el oído distingue unos 5 en notas seguidas):

```python
FS = 44100.0                                   # Hz, frecuencia de muestreo


def cents(f, f_ref):
    return 1200 * math.log2(f / f_ref)


for nombre, f in (("La2", 110.0), ("La4", 440.0), ("Do7", 440 * 2 ** (27 / 12))):
    n = round(FS / (2 * f))
    print(f"{nombre}: {n:3} intervalos, {FS / (2 * n):8.2f} Hz frente a {f:7.2f}, {cents(FS / (2 * n), f):+6.1f} cents")
```

```text
La2: 200 intervalos,   110.25 Hz frente a  110.00,   +3.9 cents
La4:  50 intervalos,   441.00 Hz frente a  440.00,   +3.9 cents
Do7:  11 intervalos,  2004.55 Hz frente a 2093.00,  -74.8 cents
```

Las notas graves salen casi afinadas; el Do₇ (2093 Hz, una octava por debajo de la nota más aguda del piano) sale tres cuartos de semitono bajo: inaceptable. Con tan pocos intervalos, el redondeo pesa mucho.

La alternativa es usar r < 1: con n = 10 intervalos (el máximo que permite r ≤ 1 para esa nota), se elige r para que la fundamental del **esquema**, la de la relación de dispersión, caiga justo en 2093 Hz. Despejando de sin(ω·Δt/2) = r·sin(k·Δx/2) con k = π/L y Δx = L/n:

```python
f_do7 = 440 * 2 ** (27 / 12)
n = math.floor(FS / (2 * f_do7))
r = math.sin(math.pi * f_do7 / FS) / math.sin(math.pi / (2 * n))
print(n, round(r, 5))  # => 10 0.9496


def f_esquema(k, n, r):
    """Frecuencia del modo k de la cuerda digital, según la relación de dispersión."""
    return FS / math.pi * math.asin(r * math.sin(k * math.pi / (2 * n)))


for k in (1, 2, 3, 5, 9):
    print(k, round(f_esquema(k, n, r), 1), f"{cents(f_esquema(k, n, r), k * f_do7):+.1f} cents")
```

```text
1 2093.0 +0.0 cents
2 4180.7 -2.2 cents
3 6256.8 -6.1 cents
5 10334.2 -21.8 cents
9 17077.1 -169.8 cents
```

La fundamental, afinada. Pero los armónicos ya no son múltiplos de ella: el segundo sale 2 cents bajo, el tercero 6, el quinto 22 y el noveno casi dos semitonos. La dispersión numérica hace la cuerda **inarmónica**, al revés que una cuerda de piano real (cuyos armónicos suben por la rigidez). Comprueba con la simulación que la relación de dispersión dice la verdad, midiendo la frecuencia de los modos 1 y 3 por sus pasos por cero durante 200 periodos:

```python
def frecuencia_medida(n, r, k, periodos=200):
    forma = lambda x: math.sin(k * math.pi * x / L)
    dx = L / n
    previo = [forma(i * dx) for i in range(n + 1)]
    actual = [0.0] + [previo[i] + r**2 / 2 * (previo[i - 1] - 2 * previo[i] + previo[i + 1])
                      for i in range(1, n)] + [0.0]
    nodo = max(1, n // (2 * k))                # un vientre del modo k
    senal = [previo[nodo], actual[nodo]]
    for _ in range(int(periodos * FS / (k * f_do7))):
        previo, actual = actual, [0.0] + [2 * actual[i] - previo[i] + r**2 * (actual[i - 1] - 2 * actual[i] + actual[i + 1])
                                          for i in range(1, n)] + [0.0]
        senal.append(actual[nodo])
    cruces = [m + senal[m] / (senal[m] - senal[m + 1]) for m in range(len(senal) - 1) if senal[m] > 0 >= senal[m + 1]]
    return FS * (len(cruces) - 1) / (cruces[-1] - cruces[0])


print(all(abs(cents(frecuencia_medida(n, r, k), f_esquema(k, n, r))) < 0.1 for k in (1, 3)))  # => True
```

Las dos frecuencias medidas coinciden con la fórmula a menos de una décima de cent. Los sintetizadores lo resuelven con retardos fraccionarios, pero el diagnóstico es este: con pocos nodos por longitud de onda, la rejilla desafina.

## Resumen

- La ecuación de ondas, u_tt = c²·u_xx, sale de Newton aplicado a los trozos de una cuerda (c = √(T₀/μ)) y es la misma de la luz y de las líneas de transmisión. La curvatura da la aceleración, no la velocidad: los modos oscilan en lugar de apagarse, y la energía se conserva.
- Con los extremos fijos, los modos tienen frecuencias f_k = k·c/(2L), una serie armónica. La forma inicial decide qué armónicos suenan: pulsando en un nodo de un modo, ese modo no se excita.
- d'Alembert escribe la solución como dos formas que viajan; los extremos fijos se tienen en cuenta extendiendo la forma de manera impar, y son reflexiones con inversión.
- El salto de rana es estable si r = c·Δt/Δx ≤ 1, la condición CFL: el dominio de dependencia del esquema tiene que contener al de la ecuación. Con r = 1 en 1D es exacto; con r < 1 tiene dispersión numérica, sin pérdida de amplitud, que baja como 1/N_λ².
- Las EDP de segundo orden son hiperbólicas, parabólicas o elípticas según el signo de b² − ac. El tipo dice cómo viaja la información y qué método toca: explícito, implícito o un sistema lineal grande.
- Laplace es el estado final del calor. Una pasada de Jacobi es un paso de FTCS en 2D con r = 1/4, y su radio espectral, cos(π/n), es el factor del modo lento de la placa: por eso las pasadas crecen como n². SOR, el gradiente conjugado y el multimalla rompen esa ley.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una cuerda se pulsa exactamente en su centro. ¿Qué armónicos faltan? ¿Y si en lugar de pulsarla se le da un golpe en el centro (velocidad inicial en un tramo pequeño, desplazamiento inicial cero)?</summary>

Pulsada en p = L/2, los coeficientes llevan sin(kπ/2), que se anula para todos los k pares: faltan el segundo, el cuarto, el sexto… La cuerda solo tiene armónicos impares, y suena hueca, como una onda triangular (que también tiene solo armónicos impares, capítulo 4 de *Señales y control*). La razón es la simetría: los modos pares son antisimétricos respecto al centro y tienen un nodo en él.

Con un golpe, los a_k son cero y los b_k salen de la serie de la velocidad inicial g dividida entre ω_k. La simetría es la misma, así que tampoco hay modos pares. Lo que cambia es el reparto: un pulso estrecho tiene coeficientes casi iguales hasta k del orden de L entre su anchura, y divididos solo entre ω_k (∝ k) caen más despacio que el 1/k² del triángulo. Por eso un martillo estrecho y duro da un sonido más brillante que uno ancho y blando.
</details>

<details class="ej" markdown="1">
<summary>2. Con el esquema de salto de rana y la cuerda de referencia de 50 intervalos, ¿cuál es el paso de tiempo máximo? Comprueba con la simulación que con un 1 % más el esquema explota y con un 1 % menos no, simulando 2000 pasos.</summary>

El paso máximo es Δt = Δx/c, con Δx = 0,65/50 = 13 mm:

```python
dx = L / 50
print(round(dx / C * 1e6, 2), "µs")  # => 90.91 µs
estable = max(abs(v) for v in onda(50, 0.99, 2000, triangulo))
inestable = max(abs(v) for v in onda(50, 1.01, 2000, triangulo))
print(estable < 2.5, inestable > 1e6)  # => True True
```

Con r = 0,99, tras 2000 pasos (unos 20 periodos) la cuerda sigue por debajo de 2,5 mm (la amplitud inicial era 2 mm; el exceso es la dispersión, que deforma el triángulo pero no le da energía). Con r = 1,01, más de un kilómetro: el modo de zigzag, el más rápido de la rejilla, crece un poco en cada paso, y 2000 pasos bastan para que un error de redondeo se convierta en eso. Como con FTCS, un 1 % por encima del límite no da «un 1 % de error», sino un resultado sin sentido.
</details>

<details class="ej" markdown="1">
<summary>3. Un simulador de campos 2D para placas resuelve la ecuación de Laplace con Jacobi en una rejilla de 256 × 256 nodos y tarda demasiado. ¿Cuántas pasadas necesita para reducir el error un factor 10⁶? ¿Cuántas, aproximadamente, con SOR óptimo? ¿Qué le dirías a quien propone «iterar Jacobi en la GPU, que es mucho más rápida»?</summary>

Con n = 255 intervalos, el radio espectral de Jacobi es cos(π/255) y el de SOR óptimo, ω − 1 con ω = 2/(1 + sin(π/n)) (capítulo 9 de *Electromagnetismo y ondas*):

```python
n = 255
jacobi_pasadas = math.log(1e-6) / math.log(math.cos(math.pi / n))
w = 2 / (1 + math.sin(math.pi / n))
sor_pasadas = math.log(1e-6) / math.log(w - 1)
print(round(jacobi_pasadas), round(sor_pasadas))  # => 182040 561
```

Unas 182.000 pasadas de Jacobi frente a unas 560 de SOR: trescientas veces menos, y la diferencia crece con la rejilla. Una GPU puede hacer cada pasada de Jacobi decenas de veces más deprisa (Jacobi es perfectamente paralelo; SOR se paraleliza coloreando los nodos como un tablero de ajedrez), pero la ley n² sigue ahí: al doblar la resolución, cuatro veces más pasadas de cuatro veces más nodos. La respuesta de fondo es cambiar de algoritmo, no de máquina: gradiente conjugado con un buen precondicionador o multimalla, que además también se paralelizan bien. Es la lección del capítulo: Jacobi es la ecuación del calor con el paso máximo, y esperar a que se enfríe una placa grande lleva mucho tiempo, en cualquier máquina.
</details>
