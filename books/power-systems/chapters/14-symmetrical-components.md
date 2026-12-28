# Componentes simétricas

La falta trifásica del capítulo 13 se dejaba resolver con una sola fase porque las tres seguían siendo iguales. Una falta fase-tierra, la más frecuente en las líneas aéreas, rompe esa simetría: una fase lleva miles de amperios y las otras dos casi nada. Se podría plantear la red entera con las tres fases y sus acoplamientos, con matrices tres veces más grandes y llenas de términos cruzados, pero hay un camino mucho más limpio. En 1918, Charles Fortescue demostró que cualquier terna de fasores es la suma de tres ternas simétricas, y que en una red cuyos elementos son simétricos esas tres ternas no se mezclan: cada una tiene su propia red, que se resuelve por separado con las herramientas de siempre.

En el capítulo 4 de *Máquinas eléctricas y accionamientos* viste la descomposición, sus fórmulas con el operador a y por qué la secuencia inversa calienta los motores. Aquí vas a ver el aparato completo: la matriz de Fortescue y su inversa, por qué esa transformación desacopla precisamente los elementos de una red trifásica, y cómo es cada elemento en cada secuencia: líneas, generadores y, sobre todo, transformadores, cuyo comportamiento homopolar depende de su grupo de conexión y de cómo están sus neutros. Con eso montarás las tres redes de secuencia de la red de referencia, que el capítulo 15 conectará entre sí para calcular las faltas asimétricas. Necesitas el capítulo 13, las matrices de la red del capítulo 4 y los grupos de conexión del capítulo 8 de *Máquinas*.

## La matriz de Fortescue

Las tres componentes de una terna de fasores (Va, Vb, Vc) son:

- la **homopolar** V0: tres fasores iguales y en fase;
- la **directa** V1: tres fasores iguales a 120° en el orden abc, como una red sana;
- la **inversa** V2: tres fasores iguales a 120° en el orden acb.

Cada terna queda definida por su fasor de la fase a, porque los de b y c salen de girarlo con el operador a = 1∠120°. Escrito en forma matricial, con el vector de fases y el de secuencias:

**[Va, Vb, Vc] = A · [V0, V1, V2]**, con **A = [[1, 1, 1], [1, a², a], [1, a, a²]]**

La segunda fila dice que Vb = V0 + a²·V1 + a·V2: la componente directa de b va 120° por detrás de la de a, la inversa 120° por delante y la homopolar igual. La inversa de A tiene una forma casi igual, con el factor 1/3:

**A⁻¹ = (1/3) · [[1, 1, 1], [1, a, a²], [1, a², a]]**

Son las fórmulas que ya conocías, V1 = (Va + a·Vb + a²·Vc)/3 y las otras dos, puestas en una matriz. En Python, con listas de complejos y unas pocas funciones de álgebra de 3×3:

```python
import cmath
import math

A = cmath.rect(1, 2 * math.pi / 3)               # el operador a
MAT_A = [[1, 1, 1], [1, A ** 2, A], [1, A, A ** 2]]
MAT_AI = [[x / 3 for x in fila] for fila in [[1, 1, 1], [1, A, A ** 2], [1, A ** 2, A]]]

def mat_vec(m, v):
    return [sum(m[i][j] * v[j] for j in range(3)) for i in range(3)]

def mat_mat(m, n):
    return [[sum(m[i][k] * n[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

def a_secuencias(fases):
    return mat_vec(MAT_AI, fases)

def a_fases(secuencias):
    return mat_vec(MAT_A, secuencias)

def polar(z, digitos=3):
    if abs(z) < 1e-9:
        return 0.0, 0.0
    return round(abs(z), digitos), round(math.degrees(cmath.phase(z)), 1) + 0.0

identidad = mat_mat(MAT_A, MAT_AI)
print([[round(abs(x), 12) for x in fila] for fila in identidad])  # => [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
```

Un ejemplo que va a reaparecer en el capítulo 15: una corriente que solo circula por la fase a, Ia = 3 kA con −80° e Ib = Ic = 0. Sus tres componentes son iguales, de 1 kA cada una:

```python
i_fases = [cmath.rect(3.0, math.radians(-80)), 0j, 0j]
i0, i1, i2 = a_secuencias(i_fases)
print(polar(i0), polar(i1), polar(i2))  # => (1.0, -80.0) (1.0, -80.0) (1.0, -80.0)
print([polar(i) for i in a_fases([i0, i1, i2])])  # => [(3.0, -80.0), (0.0, 0.0), (0.0, 0.0)]
```

![Cuatro diagramas fasoriales en fila. El primero, secuencia directa: tres fasores de 1 kA, el de la fase a a menos 80 grados, el de b a menos 200 grados y el de c a 40 grados. El segundo, secuencia inversa: tres fasores de 1 kA, a a menos 80 grados, b a 40 grados y c a menos 200 grados. El tercero, secuencia homopolar: los tres fasores iguales, de 1 kA a menos 80 grados, superpuestos. El cuarto, la suma fase a fase: la fase a vale 3 kA a menos 80 grados y las fases b y c se anulan y valen cero.](figures/14-sequence-sets.svg "Una corriente de 3 kA por una sola fase es la suma de tres ternas simétricas de 1 kA: en b y en c se anulan, en a se suman")

En las fases b y c, las tres componentes se anulan entre sí; en la a se suman. La lectura al revés es la que importa: una falta fase-tierra hace circular corriente de las tres secuencias a la vez, y por eso, como verás en el capítulo 15, las tres redes de secuencia acaban conectadas en serie.

Una advertencia sobre la potencia. Con esta definición de A (la de casi todos los libros y de pandapower), la potencia compleja no se conserva tal cual, sino multiplicada por tres: **S = Va·Ia\* + Vb·Ib\* + Vc·Ic\* = 3·(V0·I0\* + V1·I1\* + V2·I2\*)**, porque cada componente es la de una sola fase de su terna.

```python
v_fases = [cmath.rect(1.0, 0.1), cmath.rect(0.8, -2.2), cmath.rect(1.1, 2.0)]
i_fases_b = [cmath.rect(0.5, -0.3), cmath.rect(0.7, -2.5), cmath.rect(0.4, 1.9)]
s_fases = sum(v * i.conjugate() for v, i in zip(v_fases, i_fases_b))
s_sec = 3 * sum(v * i.conjugate() for v, i in zip(a_secuencias(v_fases), a_secuencias(i_fases_b)))
print(abs(s_fases - s_sec) < 1e-12)  # => True
```

Algunos textos definen A con 1/√3 para que la potencia se conserve sin el 3; los resultados en fases son los mismos, pero no mezcles fórmulas de dos fuentes con convenios distintos.

## Por qué las secuencias no se mezclan

La descomposición vale para cualquier terna, pero su utilidad está en otra parte: en que **desacopla** las ecuaciones de los elementos de una red trifásica. Piensa en un tramo de línea. Cada fase tiene su impedancia propia Zs, y entre cada par de fases hay una impedancia mutua Zm (el flujo de una corriente abraza los otros conductores). Si la línea es **simétrica** (transpuesta, capítulo 5), todas las propias son iguales y todas las mutuas también, y la caída de tensión en las tres fases es:

**[ΔVa, ΔVb, ΔVc] = Zabc · [Ia, Ib, Ic]**, con **Zabc = [[Zs, Zm, Zm], [Zm, Zs, Zm], [Zm, Zm, Zs]]**

Al pasar a secuencias, ΔV012 = A⁻¹·Zabc·A·I012, y esa matriz Z012 = A⁻¹·Zabc·A sale **diagonal**: la caída de la secuencia directa solo depende de la corriente directa, y así con las otras dos. Con los datos de la línea de referencia, que tiene z1 = 0,06 + j0,40 Ω/km y z0 = 0,18 + j1,20 Ω/km, las impedancias propia y mutua por kilómetro salen de invertir las relaciones Z0 = Zs + 2·Zm y Z1 = Zs − Zm:

```python
z1_km, z0_km = complex(0.06, 0.40), complex(0.18, 1.20)
zs = (z0_km + 2 * z1_km) / 3
zm = (z0_km - z1_km) / 3
print(round(zs.real, 4), round(zs.imag, 4), round(zm.real, 4), round(zm.imag, 4))  # => 0.1 0.6667 0.04 0.2667
z_abc = [[zs if i == j else zm for j in range(3)] for i in range(3)]
z_012 = mat_mat(mat_mat(MAT_AI, z_abc), MAT_A)
print([f"{z_012[i][i].real:.2f}{z_012[i][i].imag:+.2f}j" for i in range(3)])  # => ['0.18+1.20j', '0.06+0.40j', '0.06+0.40j']
fuera = max(abs(z_012[i][j]) for i in range(3) for j in range(3) if i != j)
print(fuera < 1e-12)  # => True
```

La razón es de álgebra lineal: las columnas de A son los **vectores propios** de cualquier matriz de 3×3 que no cambie al girar las fases (a→b→c→a), y las tres secuencias son los modos propios de esa simetría. Todos los elementos de una red trifásica bien construida tienen esa simetría de giro, y por eso todos se diagonalizan con la misma A. No hace falta que la matriz sea además simétrica (Zab = Zba): en una máquina rotativa no lo es, porque el rotor gira en un sentido, y entonces Z1 y Z2 salen distintas, pero la matriz sigue siendo diagonal.

```python
z_maquina_012 = [[0.05j, 0, 0], [0, 0.20j, 0], [0, 0, 0.15j]]   # Z0, Z1, Z2 distintas
z_maquina_abc = mat_mat(mat_mat(MAT_A, z_maquina_012), MAT_AI)
zab, zba = z_maquina_abc[0][1], z_maquina_abc[1][0]
print(polar(zab, 4), polar(zba, 4))  # => (0.0441, -109.1) (0.0441, -70.9)
```

Una impedancia mutua de a hacia b distinta de la de b hacia a es lo que hace una máquina que gira: el campo de la fase a «llega» antes a b que a c. En secuencias, todo eso se reduce a tres números.

## Líneas: la tierra como cuarto conductor

En la secuencia directa y en la inversa, las tres corrientes de una línea suman cero: lo que va por una fase vuelve por las otras dos, y la impedancia es la del capítulo 5, Z1 = Z2 = Zs − Zm. En la **homopolar**, las tres corrientes son iguales y van en el mismo sentido: tienen que volver por otro camino, que es la **tierra** (y los cables de tierra que cuelgan sobre las torres, si los hay). La corriente de vuelta, 3·I0, recorre un camino largo y disperso, y su flujo abraza un área mucho mayor que el de una espira entre dos fases. Por eso la impedancia homopolar es varias veces la directa:

```python
print(round(abs(z0_km) / abs(z1_km), 2), round(math.degrees(cmath.phase(z0_km)), 1))  # => 3.0 81.5
```

En la línea de referencia, Z0 = 3·Z1. El cociente real depende del terreno (su resistividad), de la geometría y de los cables de tierra; las fórmulas de Carson, de 1926, lo calculan para una tierra homogénea, y los programas de parámetros de líneas las aplican. En los cables subterráneos, cuya pantalla lleva buena parte de la corriente de vuelta, la relación es muy distinta y depende de cómo estén conectadas las pantallas a tierra: ahí no vale ninguna regla de la línea aérea. Dos detalles que se olvidan:

- la **resistencia** homopolar también sube (0,18 frente a 0,06 Ω/km), porque la corriente de vuelta atraviesa la tierra, que tiene resistencia: la mutua tiene parte real, cosa que no pasa con un acoplamiento puramente magnético;
- la **capacidad** homopolar es **menor** que la directa (5,0 frente a 9,0 nF/km en la línea de referencia). En la secuencia directa cada conductor tiene capacidad hacia tierra y hacia los otros dos, que están a otra tensión; en la homopolar los tres están a la misma tensión, la capacidad entre ellos no carga nada y solo cuenta la que tienen hacia tierra.

El sitio donde la impedancia homopolar se separa más de la directa es también donde menos se conoce: el terreno cambia a lo largo de la línea y con la humedad. Por eso la protección de distancia (capítulo 18) necesita un factor de compensación de tierra que depende de Z0/Z1, y por eso un error en ese dato es una fuente clásica de disparos mal medidos.

## Generadores: Z1, Z2 y Z0 distintas

Un alternador es una máquina simétrica de giro, así que se diagonaliza, pero sus tres impedancias son distintas:

- **Directa**: la del capítulo 13, X''d para la corriente inicial de falta. Detrás de ella está la única fuente de todo el problema, porque los generadores producen tensiones de secuencia directa. Las redes inversa y homopolar no tienen fuentes.
- **Inversa**: el campo de una corriente inversa gira al revés que el rotor, a dos veces la velocidad de sincronismo respecto a él. Barre por igual los ejes d y q, y los amortiguadores lo expulsan del rotor como en el régimen subtransitorio: X2 ≈ (X''d + X''q)/2, muy cerca de X''d en los turboalternadores. Para los cálculos de faltas se toma X2 = X''d, que es lo que hacen la IEC 60909 y pandapower.
- **Homopolar**: tres corrientes iguales y en fase no crean campo giratorio; en un devanado de paso acortado casi se anulan. X0 es una fracción de X''d, solo la dispersión de las ranuras y las cabezas de bobina. Pero para que circule hace falta que el neutro de la estrella del generador esté conectado a tierra. En los generadores grandes nunca lo está directamente: se pone a tierra a través de una impedancia alta que limita la corriente de una falta a tierra en el estátor a unos pocos amperios, para no quemar el hierro. Esa impedancia de neutro Zn aparece en la red homopolar multiplicada por tres, 3·Zn, porque por ella pasan las tres corrientes homopolares juntas.

En la red de referencia nada de esto importa para la secuencia homopolar, por la razón de la siguiente sección: G1 y G3 están detrás de un triángulo.

## Transformadores: el grupo de conexión decide

En la secuencia directa, un transformador es su impedancia de cortocircuito con la relación de transformación, como en el capítulo 7. Un grupo con desfase (Yd11, Dyn11) gira 30° los fasores de un lado respecto al otro: en la directa, el lado de baja va 30° por delante en un Dyn11 (capítulo 8 de *Máquinas*), y en la inversa, 30° por detrás, porque el orden de las fases está cambiado. En un cálculo de faltas en el que solo importan los módulos y la falta está en el mismo lado que todas las fuentes, el desfase no cambia nada; si la falta está al otro lado de un transformador, hay que aplicarlo bien para obtener las corrientes de fase.

La secuencia homopolar es otra historia. Tres corrientes iguales y en fase solo pueden entrar por un devanado en **estrella con neutro a tierra** (YN), y solo pueden pasar al otro lado si allí hay otro devanado que las acepte. Un **triángulo** no deja que salgan corrientes homopolares a sus líneas (sumarían 3·I0 en un nudo sin salida), pero sí las deja circular **dentro**: si el otro devanado lleva corriente homopolar, el triángulo la compensa con una corriente que da vueltas por él. Con esas dos reglas sale la tabla, que en el circuito equivalente se dibuja como interruptores que conectan cada lado a la impedancia de cortocircuito o a tierra:

| Grupo | Desde el lado 1 (el primero) | Desde el lado 2 | Paso de uno a otro |
|---|---|---|---|
| YNyn | Z0 hacia el lado 2 | Z0 hacia el lado 1 | sí, en serie |
| YNd | Z0 a tierra | abierto | no |
| Dyn | abierto | Z0 a tierra | no |
| YNy | casi abierto (solo la magnetizante) | abierto | no |
| Yy, Yd, Dy, Dd | abierto | abierto | no |

![Tabla de circuitos equivalentes homopolares de un transformador según su grupo de conexión, una fila por grupo. YNyn: los bornes P del lado 1 y Q del lado 2 están unidos a través de la impedancia homopolar Z0, en serie. YNd: el borne P va a tierra a través de Z0 y el borne Q queda abierto. Dyn: el borne P queda abierto y el borne Q va a tierra a través de Z0. YNy: P va a tierra a través de la impedancia magnetizante homopolar, muy grande, y Q queda abierto. Yy, Yd, Dy y Dd: los dos bornes abiertos. Una nota indica que una impedancia de neutro Zn aparece como 3·Zn en serie con Z0 en el lado de la estrella con neutro.](figures/14-transformer-zero.svg "El circuito homopolar de un transformador: solo pasa de un lado a otro con estrella con neutro en los dos")

Tres consecuencias que se usan todos los días:

- Un **YNd** es una **fuente de corriente homopolar** para el lado de la estrella: una falta a tierra en la red de 220 kV hace circular corriente por el neutro de T1 aunque G1 no pueda dar homopolar, porque el triángulo de 20 kV la cierra. Al revés, una falta a tierra en el lado de 20 kV no ve la red de 220 kV en homopolar: el triángulo **aísla** las dos redes de tierra.
- Un **Dyn** en distribución hace lo mismo hacia abajo: la estrella de 20 kV, o de 400 V en un centro de transformación, tiene su propio camino de tierra, que no depende de la red de arriba. El neutro de esa estrella puede ir a tierra directamente o a través de una impedancia, y eso decide la corriente de las faltas a tierra de toda la red que alimenta: es el **régimen de neutro** del capítulo 15.
- Con un **YNy** (o un Yyn con carga monofásica), la corriente homopolar de un lado no tiene con qué compensarse en el otro, y solo la limita la impedancia magnetizante: es el desastre del banco Yyn del capítulo 8 de *Máquinas*, ahora con su explicación en secuencias. Los núcleos de tres columnas lo suavizan, porque el flujo homopolar se cierra por el aire y la cuba; pandapower lo modela con el parámetro `mag0_percent`.

Una impedancia de neutro Zn en la estrella aparece como **3·Zn** en serie con Z0, por la misma razón que en el generador: por ella pasan las tres corrientes de fase juntas, 3·I0, pero la red homopolar se escribe por fase, con I0.

## Las redes de secuencia de la red de referencia

Con las piezas anteriores, la red de referencia tiene tres redes de secuencia sobre los mismos cinco nudos de 220 kV:

- **Directa**: la del capítulo 13. Líneas con z1, cada generador con su transformador como rama a tierra en N1 y en N3, y las fuentes detrás.
- **Inversa**: igual que la directa, sin fuentes. Como X2 = X''d y las líneas y los transformadores son estáticos, la matriz es la misma: Z2 = Z1.
- **Homopolar**: líneas con z0. T1 y T3 son YNd con la estrella en 220 kV: cada uno es su impedancia de cortocircuito a tierra, colgada de N1 y de N3. Los generadores no aparecen, porque están detrás del triángulo.

![Esquema unifilar de la red homopolar de la red de referencia. Los cinco nudos de 220 kV, N1 a N5, están unidos por las seis líneas, L12, L13, L24, L34, L35 y L45, con su impedancia homopolar. De N1 cuelga la impedancia homopolar de T1 a tierra, y de N3 la de T3. Una nota indica que las líneas tienen z0 = 0,18 + j1,20 ohmios por kilómetro y que los generadores G1 y G3 quedan detrás del triángulo de 20 kV de los transformadores, sin conexión con la red homopolar.](figures/14-zero-network.svg "La red homopolar de la red de referencia: los transformadores YNd son caminos a tierra y los generadores desaparecen")

El código reutiliza las piezas del capítulo 13 (resolver por LU, montar la Ybus de las líneas). Las impedancias de Thévenin homopolares, en ohmios a 220 kV:

```python
S_BASE = 100.0
Z_BASE_220 = 220.0 ** 2 / S_BASE
LINEAS = [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]

def resolver(y, b):
    """Eliminación de Gauss con pivote parcial (la LU del capítulo 4)."""
    n = len(y)
    m = [list(y[i]) + [b[i]] for i in range(n)]
    for k in range(n):
        p = max(range(k, n), key=lambda r: abs(m[r][k]))
        m[k], m[p] = m[p], m[k]
        for r in range(k + 1, n):
            f = m[r][k] / m[k][k]
            for c in range(k, n + 1):
                m[r][c] -= f * m[k][c]
    x = [0j] * n
    for k in reversed(range(n)):
        x[k] = (m[k][n] - sum(m[k][c] * x[c] for c in range(k + 1, n))) / m[k][k]
    return x

def diagonal_zbus(y):
    return [resolver(y, [1.0 if i == k else 0.0 for i in range(len(y))])[k] for k in range(len(y))]

def ybus_lineas(z_km):
    y = [[0j] * 5 for _ in range(5)]
    for i, j, km in LINEAS:
        yl = 1 / (z_km * km / Z_BASE_220)
        i, j = i - 1, j - 1
        y[i][i] += yl
        y[j][j] += yl
        y[i][j] -= yl
        y[j][i] -= yl
    return y

def z_trafo(s_mva):
    return complex(0.003, math.sqrt(0.12 ** 2 - 0.003 ** 2)) * S_BASE / s_mva

def z_generador(s_mva, r_ohm):
    return complex(r_ohm / (20.0 ** 2 / S_BASE), 0.20 * S_BASE / s_mva)

y_dir = ybus_lineas(z1_km)
y_dir[0][0] += 1 / (z_generador(500, 0.011) + z_trafo(500))
y_dir[2][2] += 1 / (z_generador(250, 0.022) + z_trafo(250))
y_hom = ybus_lineas(z0_km)
y_hom[0][0] += 1 / z_trafo(500)                  # T1, YNd: a tierra desde N1
y_hom[2][2] += 1 / z_trafo(250)                  # T3, YNd: a tierra desde N3

z1_th = diagonal_zbus(y_dir)
z0_th = diagonal_zbus(y_hom)
print([round(z.imag * Z_BASE_220, 2) for z in z1_th])  # => [22.5, 34.42, 28.06, 33.26, 38.04]
print([round(z.imag * Z_BASE_220, 2) for z in z0_th])  # => [10.21, 48.79, 17.62, 39.67, 52.34]
```

Fíjate en lo distintas que son las dos. En N1 y N3, la impedancia homopolar es **menor** que la directa: el transformador, solo con su reactancia de cortocircuito, es un camino a tierra muy directo, mientras que en la directa a esa misma reactancia se le suma la del generador. En N2 y N5, lejos de los transformadores, es al revés, porque el camino homopolar pasa por kilómetros de línea con tres veces más impedancia. Ese contraste decidirá en el capítulo 15 que una falta fase-tierra en N1 dé **más** corriente que una trifásica, y en N5 menos.

pandapower da para estos mismos nudos unas reactancias homopolares de 10,00, 48,89, 17,36, 39,71 y 52,43 Ω (`xk0_ohm` en `res_bus_sc`). Las pequeñas diferencias tienen dos causas que el capítulo 16 añade: el factor de corrección KT de los transformadores, que baja su impedancia un 2,5 %, y la capacidad homopolar de las líneas, que pandapower incluye en la secuencia homopolar y aquí se ha despreciado.

## Con el ordenador: Z1 y Z0 de una línea en ngspice

Las fórmulas Z0 = Zs + 2·Zm y Z1 = Zs − Zm se pueden comprobar con un circuito. Un modelo de línea con retorno por tierra: tres conductores de fase, cada uno con su resistencia Rp y su inductancia Lp, acoplados entre sí con una inductancia mutua de reactancia Xpm, y un cuarto conductor de retorno (la tierra) con su propia Re y Le, por el que vuelve la suma de las tres corrientes. Para 100 km de la línea de referencia (Z1 = 6 + j40 Ω, Z0 = 18 + j120 Ω) valen Rp = 6 Ω, Re = 4 Ω, Xp = 55 Ω, Xpm = 15 Ω y Xe = 11,67 Ω: en la directa no pasa nada por el retorno y queda Rp + j(Xp − Xpm); en la homopolar, por el retorno pasa 3·I0 y queda Rp + 3·Re + j(Xp + 2·Xpm + 3·Xe).

```python
xp, xpm, xe = 55.0, 15.0, 35.0 / 3
f = 50
print(round(xp / (2 * math.pi * f) * 1000, 2), round(xe / (2 * math.pi * f) * 1000, 2), round(xpm / xp, 5))  # => 175.07 37.14 0.27273
```

La netlist tiene dos copias del circuito: una alimentada con tensiones de secuencia directa y otra con las tres tensiones en fase. La impedancia vista por la fase a es −V/I de su fuente, con el extremo lejano de las fases unido al retorno (una falta franca a 100 km):

```spice
Impedancias directa y homopolar de 100 km de linea con retorno por tierra
* Copia 1: tensiones de secuencia directa
VA a 0 ac 1 0
VB b 0 ac 1 -120
VC c 0 ac 1 120
RA a xa 6
LA xa f 175.07m
RB b xb 6
LB xb f 175.07m
RC c xc 6
LC xc f 175.07m
LE f xe 37.14m
RE xe 0 4
KAB LA LB 0.27273
KBC LB LC 0.27273
KCA LC LA 0.27273
* Copia 2: tensiones de secuencia homopolar (las tres en fase)
VA0 a0 0 ac 1 0
VB0 b0 0 ac 1 0
VC0 c0 0 ac 1 0
RA0 a0 ya 6
LA0 ya g 175.07m
RB0 b0 yb 6
LB0 yb g 175.07m
RC0 c0 yc 6
LC0 yc g 175.07m
LE0 g ye 37.14m
RE0 ye 0 4
KAB0 LA0 LB0 0.27273
KBC0 LB0 LC0 0.27273
KCA0 LC0 LA0 0.27273
.control
ac lin 1 50 50
let z1 = -v(a)/i(VA)
let z0 = -v(a0)/i(VA0)
let r1 = real(z1)
let x1 = imag(z1)
let r0 = real(z0)
let x0 = imag(z0)
let vf = mag(v(f))
let vg = mag(v(g))
print r1  $ => 6 Ω
print x1  $ => 40 Ω
print r0  $ => 18 Ω
print x0  $ => 120 Ω
print vf  $ => 0 V ±1e-9
print vg  $ => 0,305 V
.endc
.end
```

Salen exactamente 6 + j40 y 18 + j120 Ω. Las dos últimas líneas cuentan la física: con tensiones directas, el extremo lejano f, donde se unen las tres fases y el retorno, está a 0 V, porque no vuelve nada por tierra; con homopolares, el mismo punto g está a 0,305 V de cada voltio aplicado: es la caída en el retorno, la **elevación del potencial de tierra** que aparece en el punto de una falta a tierra y que obliga a diseñar las tomas de tierra de las subestaciones y los centros de transformación.

## Avería

Durante una falta a tierra en una línea de 220 kV, un relé registra las tres corrientes de fase. Un ingeniero las pasa por su script de componentes simétricas, obtiene I0 = 1,49 kA y escribe en el informe que «la corriente por el neutro del transformador de cabecera fue de 1,49 kA». El registro del propio transformador, de un transformador de intensidad colocado en el cable que une su neutro a tierra, dice 4,46 kA, y el ingeniero concluye que ese transformador de intensidad está mal calibrado. Las corrientes del relé:

```python
ia_reg = cmath.rect(4.62, math.radians(-82))
ib_reg = cmath.rect(0.31, math.radians(-150))
ic_reg = cmath.rect(0.28, math.radians(95))
i0_reg = a_secuencias([ia_reg, ib_reg, ic_reg])[0]
print(round(abs(i0_reg), 2), round(abs(ia_reg + ib_reg + ic_reg), 2))  # => 1.49 4.46
```

¿Tiene razón?

<details class="ej" markdown="1">
<summary>Solución</summary>

No: el transformador de intensidad del neutro mide bien. Por el neutro de una estrella pasan las tres corrientes de fase juntas: **3·I0**, no I0. La componente homopolar es, por definición, la de una sola fase de su terna (un tercio de la suma), y la corriente de tierra es la suma. Con los números del registro, 3 · 1,49 = 4,46 kA, justo lo que mide el neutro.

Es la confusión más frecuente al leer informes de protecciones, porque los relés llaman a las dos cosas de formas parecidas: «I0», «IN», «IE», «3I0» o «corriente residual» (la suma de los tres transformadores de intensidad de fase, que es 3·I0). Antes de comparar dos números, hay que saber cuál de los dos es cada uno. El mismo factor 3 aparece en la impedancia de neutro (3·Zn en la red homopolar) y en el ajuste de los relés de tierra del capítulo 17.
</details>

## Resumen

- Cualquier terna de fasores es la suma de una homopolar, una directa y una inversa: [Va, Vb, Vc] = A·[V0, V1, V2], con A⁻¹ = (1/3)·[[1, 1, 1], [1, a, a²], [1, a², a]]. Con esta A, la potencia es 3·(V0·I0\* + V1·I1\* + V2·I2\*).
- Las columnas de A son los vectores propios de cualquier matriz trifásica con simetría de giro: por eso cada elemento de la red se diagonaliza y las tres secuencias no se mezclan. Si además la matriz es simétrica (elementos estáticos), Z1 = Z2.
- En una línea, Z1 = Zs − Zm y Z0 = Zs + 2·Zm. La homopolar vuelve por la tierra: Z0 es unas tres veces Z1 en las líneas aéreas (la de referencia, justo 3) y la capacidad homopolar es menor que la directa.
- Un generador tiene la única fuente (de secuencia directa) detrás de X''d; X2 ≈ X''d; X0 es pequeña, pero solo cuenta si su neutro está a tierra, y entonces con 3·Zn.
- La homopolar de un transformador depende del grupo: solo pasa de un lado a otro con YN en los dos; un YNd es un camino a tierra desde la estrella y aísla en homopolar la red del triángulo; un Dyn hace lo mismo hacia el lado de la estrella. Una impedancia de neutro aparece como 3·Zn.
- En la red de referencia, la homopolar es menor que la directa junto a los transformadores (N1, N3) y mayor lejos de ellos (N2, N5).
- La corriente de neutro, la de tierra y la residual son 3·I0, no I0.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una línea de 220 kV se pasa de un trazado con terreno seco (alta resistividad) a uno con terreno húmedo. ¿Cambia su impedancia directa? ¿Y la homopolar? ¿A qué cálculo de los capítulos 15 a 18 le afecta?</summary>

La directa, casi nada: en la directa no vuelve corriente por tierra, y Z1 depende solo de los conductores y de las distancias entre ellos (capítulo 5). La homopolar, sí: la corriente de vuelta, 3·I0, se reparte por el terreno, y la profundidad a la que vuelve depende del terreno: en el modelo de Carson, el retorno equivale a un conductor ficticio enterrado a una profundidad que crece con la raíz cuadrada de la resistividad. Con un terreno más conductor, esa espira es menos profunda, su inductancia baja y X0 baja con ella (la resistencia del retorno, en cambio, apenas depende del terreno en esa aproximación).

Afecta a todo lo que usa Z0: la corriente de las faltas a tierra (capítulo 15), su cálculo normalizado (capítulo 16) y, sobre todo, la protección de distancia (capítulo 18), que necesita el factor de compensación de tierra k0 = (Z0 − Z1)/(3·Z1) para medir bien la distancia a una falta fase-tierra. Un k0 calculado con un Z0 que no es el real hace que el relé vea la falta más cerca o más lejos de lo que está. Por eso, en las líneas importantes, Z0 se mide con la línea desconectada en lugar de fiarse del cálculo.
</details>

<details class="ej" markdown="1">
<summary>2. En un nudo de 20 kV se miden estas tensiones de fase durante un hueco: Va = 0,55 p.u. con 0°, Vb = 0,98 p.u. con −121° y Vc = 0,97 p.u. con 118°. Calcula las componentes simétricas y el desequilibrio V2/V1. ¿Qué tipo de falta sugieren?</summary>

```python
v_hueco = [cmath.rect(0.55, 0.0), cmath.rect(0.98, math.radians(-121)),
           cmath.rect(0.97, math.radians(118))]
v0, v1, v2 = a_secuencias(v_hueco)
print(polar(v0), polar(v1), polar(v2))  # => (0.137, 177.7) (0.833, -1.2) (0.147, 175.5)
print(round(abs(v2) / abs(v1), 3))  # => 0.176
```

La directa baja a 0,83 p.u. y aparecen una inversa y una homopolar casi iguales, de 0,15 y 0,14 p.u., con un desequilibrio del 17,6 %. Una sola fase hundida, con las otras dos casi intactas, y las tres componentes presentes: es la huella de una falta fase-tierra en la fase a, en algún punto de la red con el neutro a tierra (si no hubiera camino homopolar, V0 sería cero en la red y no se vería). En el capítulo 15 verás que en una falta fase-tierra las tres corrientes de secuencia son iguales; las tensiones no, porque cada una cae en su propia red.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un transformador de cabecera 132/20 kV es Dyn11, con el neutro de 20 kV a tierra. Durante una falta fase-tierra en la red de 20 kV, ¿circula corriente homopolar por la red de 132 kV? ¿Y corriente de falta? Si el relé de la línea de 132 kV que alimenta la subestación tiene una protección de tierra, ¿la verá disparar?</summary>

Por la red de 132 kV no circula corriente **homopolar**: el triángulo del lado de 132 kV no deja salir corrientes homopolares a sus líneas, y en la tabla, desde el lado 1 (el triángulo) el Dyn está abierto en homopolar. La corriente homopolar de la falta circula entre la falta, la tierra, el neutro de 20 kV y el devanado de 20 kV, y el triángulo la compensa por dentro.

Pero por la red de 132 kV sí circula corriente de **falta**, de secuencia directa e inversa: las redes directa e inversa atraviesan el transformador. En las fases de 132 kV aparecen corrientes en dos fases, iguales y opuestas (la falta a tierra en estrella se ve en el triángulo como una falta entre dos fases). Una protección de tierra de la línea de 132 kV, que mide la corriente residual (3·I0), no ve nada: la suma de las tres corrientes es cero. Es una buena noticia, porque así las faltas a tierra de la media tensión no disparan la alta tensión, y es otra de las razones por las que la distribución usa transformadores Dyn.
</details>
