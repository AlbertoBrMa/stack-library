# Faltas asimétricas y puesta a tierra del neutro

Con las tres redes de secuencia del capítulo 14 ya se puede calcular cualquier falta. La idea es siempre la misma: en el punto de falta, las tres fases cumplen unas condiciones sencillas (una corriente que vale cero, una tensión que vale cero, dos tensiones iguales), esas condiciones se traducen a secuencias con la matriz de Fortescue, y lo que sale es una forma de **conectar entre sí** las redes de secuencia en el punto de falta. Una falta fase-tierra conecta las tres redes en serie; una fase-fase, la directa con la inversa en paralelo; una fase-fase-tierra, las tres en paralelo. Resuelto el circuito, se vuelve a fases y se tienen las corrientes y las tensiones de las tres.

La segunda mitad del capítulo va de la red homopolar de la media tensión, que no la fija la física sino una decisión de diseño: cómo se conecta a tierra el neutro de la estrella de 20 kV. Con el neutro rígido, una falta a tierra da miles de amperios; aislado, unos pocos, pero las fases sanas suben a la tensión entre fases; con una resistencia, una reactancia o una bobina de Petersen hay términos medios, cada uno con sus consecuencias para las protecciones, las sobretensiones y la seguridad de las personas. Verás qué hacen en España las distribuidoras, con sus propios documentos, y fijarás el neutro del alimentador de referencia que usan los capítulos 17, 19 y 25 a 28. Necesitas los capítulos 13 y 14.

## La falta fase-tierra: las tres redes en serie

Una falta franca entre la fase a y tierra, en el nudo k, impone tres condiciones a las magnitudes de ese punto: la tensión de la fase a es cero y no sale corriente de falta por las fases b y c, **Va = 0, Ib = Ic = 0**. Con la corriente solo por la fase a, el capítulo 14 ya dio la consecuencia: las tres componentes son iguales, **I0 = I1 = I2 = Ia/3**. Y Va = 0 en secuencias es **V0 + V1 + V2 = 0**.

En el nudo k, cada red de secuencia es su equivalente de Thévenin: la directa, la fuente de prefalta Vf detrás de Z1; la inversa y la homopolar, solo sus impedancias Z2 y Z0 (no tienen fuentes). Con las tensiones de secuencia V1 = Vf − Z1·I1, V2 = −Z2·I2 y V0 = −Z0·I0, y la misma corriente por las tres, la condición de que sumen cero es la de un circuito con las tres redes **en serie**:

**I0 = I1 = I2 = Vf / (Z1 + Z2 + Z0 + 3·Zf)**, y la corriente de falta, **Ia = 3·I0**.

![Esquema de la conexión de las redes de secuencia para una falta fase-tierra. Tres cajas, una encima de otra: la red directa, con la fuente Vf y la impedancia Z1; la red inversa, con Z2; y la red homopolar, con Z0. Cada caja tiene arriba su borne de falta F y abajo su borne de referencia N. El borne N1 de la directa se une al F2 de la inversa, el N2 de la inversa al F0 de la homopolar y el N0 de la homopolar, a través de una impedancia 3·Zf, vuelve al F1 de la directa: las tres redes en serie, recorridas por la misma corriente I0 = I1 = I2, en azul.](figures/15-slg-connection.svg "Falta fase-tierra: las tres redes en serie, con la misma corriente")

Zf es la impedancia de la falta: la resistencia del arco y de la toma de tierra de la torre, que en las faltas a tierra reales rara vez es cero. Aparece multiplicada por 3 por la misma razón que la impedancia de neutro del capítulo 14: por ella pasa 3·I0, pero la red se escribe con I0.

Antes de programarlo, recupera las piezas de los capítulos 13 y 14: la matriz de Fortescue, la resolución por LU y las redes directa y homopolar de la red de referencia.

```python
import cmath
import math

A = cmath.rect(1, 2 * math.pi / 3)

def a_fases(v0, v1, v2):
    return v0 + v1 + v2, v0 + A ** 2 * v1 + A * v2, v0 + A * v1 + A ** 2 * v2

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

S_BASE = 100.0
Z_BASE_220 = 220.0 ** 2 / S_BASE
I_BASE_220 = S_BASE / (math.sqrt(3) * 220.0)     # kA
LINEAS = [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]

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

y_dir = ybus_lineas(complex(0.06, 0.40))
y_dir[0][0] += 1 / (z_generador(500, 0.011) + z_trafo(500))
y_dir[2][2] += 1 / (z_generador(250, 0.022) + z_trafo(250))
y_hom = ybus_lineas(complex(0.18, 1.20))
y_hom[0][0] += 1 / z_trafo(500)
y_hom[2][2] += 1 / z_trafo(250)
Z1 = diagonal_zbus(y_dir)                        # Z2 = Z1 en esta red
Z0 = diagonal_zbus(y_hom)
```

La falta fase-tierra es una función de cuatro líneas, que devuelve las corrientes de secuencia y las tensiones de fase en el punto de falta:

```python
def falta_fase_tierra(z1, z2, z0, zf=0.0, vf=1.0):
    i0 = vf / (z1 + z2 + z0 + 3 * zf)
    v1, v2, v0 = vf - z1 * i0, -z2 * i0, -z0 * i0
    return (i0, i0, i0), a_fases(v0, v1, v2)

ik_1f = [3 * abs(falta_fase_tierra(Z1[k], Z1[k], Z0[k])[0][0]) * I_BASE_220 for k in range(5)]
ik_3f = [I_BASE_220 / abs(z) for z in Z1]
print([round(i, 3) for i in ik_1f])  # => [6.891, 3.221, 5.155, 3.571, 2.95]
print([round(a / b, 3) for a, b in zip(ik_1f, ik_3f)])  # => [1.223, 0.877, 1.142, 0.939, 0.888]
```

Es lo que anunciaba el capítulo 14: en N1 y N3, junto a los transformadores YNd, la falta a tierra da **más corriente que la trifásica** (un 22 y un 14 % más), porque allí Z0 es menor que Z1. En N2, N4 y N5, más lejos, da menos. Que una falta fase-tierra supere a la trifásica no es raro cerca de transformadores con la estrella a tierra, y por eso el poder de corte de un interruptor se comprueba con las dos.

Con pandapower (`calc_sc(net, fault="1ph", case="max")`) salen 7,683, 3,555, 5,734, 3,947 y 3,257 kA. Con c = 1,1, lo de aquí se queda entre un 0,3 y un 1,3 % por debajo: es la misma diferencia del capítulo 13 (KG y KT), más la capacidad homopolar de las líneas, que pandapower incluye.

```python
ik_1f_pp = [7.683, 3.555, 5.734, 3.947, 3.257]
print([round(100 * (1.1 * a / b - 1), 1) for a, b in zip(ik_1f, ik_1f_pp)])  # => [-1.3, -0.3, -1.1, -0.5, -0.4]
```

### Las tensiones de las fases sanas

La falta a tierra hunde la fase a hasta cero, pero ¿qué pasa con b y c?

```python
for k in (0, 4):
    _, (va, vb, vc) = falta_fase_tierra(Z1[k], Z1[k], Z0[k])
    print(f"N{k + 1}", round(abs(va), 3), round(abs(vb), 3), round(abs(vc), 3))
# La salida: N1 0.0 0.914 0.904 y N5 0.0 1.053 1.069
```

En N1 las fases sanas **bajan** un poco (0,91 p.u.); en N5 **suben** (1,07 p.u.). La regla sale de las fórmulas: si Z0 es menor que Z1, las fases sanas bajan; si es mayor, suben, y cuanto mayor es Z0/Z1, más suben, hasta un límite de √3 (la tensión entre fases) cuando Z0 es infinita, que es el neutro aislado. Si Z0 es resistiva (un neutro a tierra con resistencia), la subida es aún mayor en la zona intermedia y pasa de √3. El cociente entre la tensión de la fase sana durante la falta y la de antes se llama **factor de falta a tierra**, y es el dato con el que se eligen los pararrayos y el aislamiento de una red: un pararrayos que tiene que soportar 1,07 p.u. durante el tiempo de despeje de una falta no es el mismo que uno que tiene que soportar 1,73 p.u. durante horas.

![Gráfica del factor de falta a tierra, la mayor tensión de las fases sanas durante una falta fase-tierra franca en por unidad de la tensión de fase, frente al cociente entre la impedancia homopolar y la directa, en escala logarítmica de 0,1 a 1000, con Z1 reactiva pura. Dos curvas. Con Z0 reactiva, en azul, el factor vale 0,87 en Z0/Z1 = 0,1, pasa por 1 en Z0/Z1 = 1, llega a 1,25 en 3 y tiende a raíz de 3, 1,73, cuando Z0/Z1 crece. Con Z0 resistiva, en amarillo, sube antes: 1,5 en Z0/Z1 = 1, un máximo de 1,90 hacia Z0/Z1 = 4,4, y después baja hacia 1,73. Una línea discontinua marca raíz de 3, el neutro aislado. Dos puntos sobre la curva azul marcan N1 (Z0/Z1 = 0,45, factor 0,91) y N5 (Z0/Z1 = 1,38, factor 1,06) de la red de referencia.](figures/15-earth-fault-factor.svg "Cuanto mayor es la impedancia homopolar frente a la directa, más suben las fases sanas en una falta a tierra")

## Fase-fase y fase-fase-tierra

Una falta franca entre las fases b y c, sin tierra, impone **Ia = 0, Ib = −Ic y Vb = Vc**. La primera condición con la segunda dejan I0 = 0 e I2 = −I1; la tercera, V1 = V2. Es la red directa con la inversa **en paralelo**, borne con borne, y la homopolar fuera: **I1 = −I2 = Vf/(Z1 + Z2)**. La corriente de las fases en falta, Ib = (a² − a)·I1, vale √3·|I1|. Con Z2 = Z1, la fase-fase es siempre **√3/2 = 0,866** veces la trifásica, y por eso la IEC 60909 la usa para la corriente **mínima**: es la falta que menos corriente da en casi cualquier red sin neutro rígido.

![Esquema de la conexión de las redes de secuencia para una falta fase-fase. La red directa, con la fuente Vf y Z1, y la red inversa, con Z2, están una al lado de la otra; sus bornes de falta F1 y F2 se unen arriba y sus bornes de referencia N1 y N2 se unen abajo: las dos redes en paralelo. La red homopolar, con Z0, queda aparte, sin conectar. La corriente I1 sale de la directa y entra en la inversa como menos I2, en azul.](figures/15-ll-connection.svg "Falta fase-fase: la directa y la inversa en paralelo, la homopolar fuera")

```python
def falta_fase_fase(z1, z2, vf=1.0):
    i1 = vf / (z1 + z2)
    return a_fases(0, i1, -i1)

ik_2f = [abs(falta_fase_fase(Z1[k], Z1[k])[1]) * I_BASE_220 for k in range(5)]
print([round(i, 3) for i in ik_2f])  # => [4.88, 3.182, 3.91, 3.295, 2.879]
print(round(ik_2f[0] / ik_3f[0], 4), round(math.sqrt(3) / 2, 4))  # => 0.866 0.866
```

La falta **fase-fase-tierra** (b y c con tierra) impone Ia = 0 y Vb = Vc = 0. Las dos últimas dan V0 = V1 = V2: las **tres redes en paralelo**. La corriente directa es Vf/(Z1 + Z2∥Z0), y se reparte entre la inversa y la homopolar en proporción inversa a sus impedancias:

![Esquema de la conexión de las redes de secuencia para una falta fase-fase-tierra. Las redes directa, con Vf y Z1, inversa, con Z2, y homopolar, con Z0, están una al lado de la otra, con sus tres bornes de falta F1, F2 y F0 unidos arriba y sus tres bornes de referencia N1, N2 y N0 unidos abajo: las tres en paralelo. La corriente I1 sale de la directa y se reparte entre la inversa y la homopolar, en azul.](figures/15-llg-connection.svg "Falta fase-fase-tierra: las tres redes en paralelo")

```python
def falta_fase_fase_tierra(z1, z2, z0, vf=1.0):
    i1 = vf / (z1 + z2 * z0 / (z2 + z0))
    i2 = -i1 * z0 / (z2 + z0)
    i0 = -i1 * z2 / (z2 + z0)
    return i0, a_fases(i0, i1, i2)

for k in (0, 4):
    i0, (ia, ib, ic) = falta_fase_fase_tierra(Z1[k], Z1[k], Z0[k])
    print(f"N{k + 1}", round(abs(ia), 9), round(abs(ib) * I_BASE_220, 3),
          round(abs(ic) * I_BASE_220, 3), round(3 * abs(i0) * I_BASE_220, 3))
# La salida: N1 0.0 6.557 6.629 8.867 y N5 0.0 3.193 3.145 2.652
```

En N1, la corriente que vuelve por tierra en la fase-fase-tierra (8,87 kA) es la mayor de todas las faltas de este capítulo: con Z0 pequeña, la homopolar se lleva la mayor parte de la corriente. Es el caso que dimensiona la toma de tierra de una subestación junto a un transformador con la estrella a tierra.

| Falta | Conexión de las redes | Corriente de falta |
|---|---|---|
| Trifásica | solo la directa | Vf/Z1 |
| Fase-tierra | las tres en serie | 3·Vf/(Z1 + Z2 + Z0 + 3·Zf) |
| Fase-fase | directa ∥ inversa | √3·Vf/(Z1 + Z2) |
| Fase-fase-tierra | las tres en paralelo | depende del reparto entre Z2 y Z0 |

## El régimen de neutro

En la red de transporte, el neutro de las estrellas de los transformadores va directamente a tierra (como T1 y T3 en la red de referencia), y nadie se plantea otra cosa: las faltas a tierra dan mucha corriente, pero las protecciones las despejan en décimas de segundo y las fases sanas apenas suben, lo que permite un aislamiento más barato en tensiones donde el aislamiento es caro. En la **media tensión** la decisión no es tan obvia. Allí, el neutro de la estrella de 20 kV del transformador de la subestación (el Dyn11 del alimentador de referencia) puede conectarse a tierra de cinco formas, y cada una pone en la red homopolar una impedancia 3·Zn distinta.

Para compararlas hace falta la red homopolar entera de la media tensión, que tiene una pieza que en la alta tensión se despreciaba: la **capacidad de las líneas y los cables a tierra**. En la red directa es despreciable frente a todo lo demás; en la homopolar está en paralelo con 3·Zn, y si Zn es muy grande (neutro aislado), es lo único que queda. El alimentador de referencia tiene 12 km de línea aérea con 5 nF/km de capacidad homopolar: 60 nF por fase. Una subestación real alimenta varias líneas, a menudo con tramos de cable, cuya capacidad por kilómetro es mucho mayor; para los números de esta sección supón que la red de 20 kV de la subestación suma **2 µF por fase** a tierra (un valor de ejemplo, no de una subestación concreta).

La impedancia directa en la barra de 20 kV es la de la red de 132 kV (3000 MVA) más la del transformador (40 MVA, vk 12 %, vkr 0,4 %), referidas a 20 kV. En la homopolar, el triángulo de 132 kV aísla la red de arriba (capítulo 14), y queda la impedancia del transformador más 3·Zn, en paralelo con la capacidad:

```python
W = 2 * math.pi * 50
U_MT = 20e3
VF_MT = U_MT / math.sqrt(3)                      # V, tensión de fase
z_red = 20.0 ** 2 / 3000 * complex(0.1, 1) / abs(complex(0.1, 1))
z_tr = complex(0.004, math.sqrt(0.12 ** 2 - 0.004 ** 2)) * 20.0 ** 2 / 40
z1_mt = z_red + z_tr
print(round(z1_mt.real, 4), round(z1_mt.imag, 4))  # => 0.0533 1.332

def falta_tierra_mt(zn, c0, zf=0.0):
    """Corriente de falta (A) y factor de falta a tierra en la barra de 20 kV."""
    z0 = z_tr + 3 * zn
    if c0:
        zc = 1 / (1j * W * c0)
        z0 = zc if abs(z0) > 1e12 else z0 * zc / (z0 + zc)
    (i0, _, _), (_, vb, vc) = falta_fase_tierra(z1_mt, z1_mt, z0, zf, VF_MT)
    return 3 * abs(i0), max(abs(vb), abs(vc)) / VF_MT
```

Con ella, las cinco opciones con los 2 µF de ejemplo. Los valores de Zn de las opciones intermedias son los que limitan la corriente a unos 500 A, como verás que hacen las distribuidoras españolas; la bobina de Petersen está sintonizada con la capacidad y tiene un 2 % de pérdidas (su resistencia es la cincuentava parte de su reactancia, otro valor de ejemplo):

```python
C0_SUB = 2e-6
x_petersen = 1 / (3 * W * C0_SUB)                # 3·Xn = Xc: resonancia
regimenes = {
    "rígido": 0.0,
    "resistencia de 23,1 Ω": 23.09,
    "reactancia de 25,4 Ω": 25.4j,
    "Petersen": complex(x_petersen / 50, x_petersen),
    "aislado": 1e15,
}
for nombre, zn in regimenes.items():
    i_falta, factor = falta_tierra_mt(zn, C0_SUB)
    print(f"{nombre}: {i_falta:.1f} A, {factor:.2f}")
# La salida, en la tabla de abajo
print(round(x_petersen, 1), round(x_petersen / W, 3))  # => 530.5 1.689
print(round(falta_tierra_mt(1e15, 60e-9)[0], 2))  # => 0.65
```

| Régimen | Corriente de falta | Fases sanas (p.u.) |
|---|---|---|
| Rígido | 8958 A | 0,99 |
| Resistencia de 23,1 Ω | 499 A | 1,76 |
| Reactancia de 25,4 Ω | 412 A | 1,69 |
| Petersen (bobina de 1,69 H) | 0,4 A | 1,73 |
| Aislado | 21,8 A | 1,73 |

Lo que dice cada fila:

- **Rígido**: casi 9 kA, la falta a tierra es tan severa como una trifásica. Las fases sanas no suben. La protección la ve sin esfuerzo, pero la corriente que vuelve por tierra eleva el potencial de las tomas de tierra de los centros de transformación cercanos (el 0,305 V por voltio del ngspice del capítulo 14), y las **tensiones de paso y de contacto** que puede sufrir una persona crecen con ella.
- **Resistencia** y **reactancia**: limitan la corriente a cientos de amperios, suficiente para que un relé de tierra la detecte con claridad, y reducen las tensiones de paso y de contacto. El precio es que las fases sanas suben casi a √3 durante la falta, porque 3·Zn es enorme frente a Z1, así que el aislamiento y los pararrayos tienen que soportarlo. La resistencia amortigua además las sobretensiones transitorias de los arcos intermitentes, y la reactancia es más barata y robusta.
- **Aislado**: la corriente es solo la capacitiva, **3·ω·C0·Vf**, unos 22 A con los 2 µF de ejemplo y 0,65 A con los 60 nF del alimentador de referencia solo. Con tan poca corriente, muchas faltas se autoextinguen y la red puede seguir funcionando con una fase a tierra, pero las fases sanas están a la tensión entre fases durante todo ese tiempo, y detectar y localizar la falta exige relés direccionales de tierra o vatimétricos. Con mucha capacidad (redes de cable grandes), la corriente capacitiva deja de ser pequeña y un arco intermitente puede generar sobretensiones de varias veces la de fase.
- **Petersen** (bobina de compensación): una reactancia sintonizada con la capacidad de la red cancela la corriente capacitiva, y en el punto de falta solo queda la parte resistiva, de menos de un amperio en el ejemplo. Los arcos se apagan solos, y la red puede seguir en servicio con la falta. Pero la sintonía cambia cada vez que se conecta o se desconecta una línea, y la bobina tiene que ajustarse; y la detección de la falta es la más difícil de todas.

### El neutro de la media tensión en España

En España no hay una única práctica: cada distribuidora decide el régimen de sus subestaciones y lo publica en sus especificaciones particulares, aprobadas por la Administración, para que los proyectistas diseñen las tomas de tierra de sus instalaciones con la corriente de defecto que van a tener. Dos ejemplos públicos:

- La especificación de **e-distribución** (del grupo Endesa) para instalaciones de hasta 36 kV, NRZ001 (2.ª edición, octubre de 2020), dice que los neutros de los transformadores de AT/MT «se conectarán a tierra en MT a través de resistencia limitadora, impedancia limitadora (reactancia Zig-Zag o conjunto reactancia Zig-Zag en serie con resistencia) o se dejarán aislados», según la tensión, la práctica de la zona y el tipo de transformador, con una limitación por transformador de «un máximo de 300, 500 ó 1.000 A».
- El manual técnico de **i-DE** (del grupo Iberdrola) MT 2.03.20 (edición 11, mayo de 2019) da una tabla por tensión: en sus redes de 20 kV, puesta a tierra con **zigzag de 500 A** (impedancia equivalente de 25,4 Ω), zigzag de 1000 A (12,7 Ω) o reactancia de 5,2 Ω (2228 A), y en las de 13,2 y 15 kV también neutro rígido, con hasta 4500 A. Las protecciones de esas redes de hasta 20 kV despejan las faltas a tierra en un tiempo t tal que I·t ≤ 400 A·s.

La **reactancia en zigzag** es un pequeño transformador sin secundario que se conecta a la barra de 20 kV cuando el transformador de la subestación no tiene un neutro accesible en media tensión (por ejemplo, porque su lado de 20 kV es un triángulo): su devanado en zigzag presenta una impedancia muy baja a las secuencias directa e inversa (apenas consume nada en funcionamiento normal) y una impedancia homopolar elegida a propósito, que fija la corriente de falta a tierra. Un estudio del Instituto de Investigación Tecnológica de la Universidad Pontificia Comillas sobre una subestación de 20 kV real (Rouco y otros, informe IIT-16-104A) describe justo eso: una reactancia zigzag en barras que limita la falta monofásica a 500 A, con una reactancia homopolar de 76 Ω.

Los números encajan: 76 Ω de reactancia homopolar son 3 · 25,4 Ω, y 25,4 Ω es la impedancia que da 500 A con la tensión de fase de 22 kV, la máxima de la red de 20 kV (c·Un con c = 1,1, capítulo 16):

```python
print(round(22e3 / math.sqrt(3) / 500, 1), round(3 * 22e3 / math.sqrt(3) / 500, 1))  # => 25.4 76.2
```

**El alimentador de referencia** de este libro sigue esa práctica: su neutro de 20 kV va a tierra a través de una **reactancia de 25,4 Ω** (3·Xn = 76,2 Ω en la red homopolar), que limita una falta fase-tierra franca en barras a unos 500 A. En el modelo se pone en el neutro de la estrella de 20 kV del transformador Dyn11, que es equivalente a un zigzag en barras salvo por la pequeña impedancia de fugas del transformador; en pandapower es el parámetro `xn_ohm=25.4` del transformador. Con la capacidad del alimentador solo (60 nF), la corriente de falta en B0 con la prefalta de 1 p.u.:

```python
print(round(falta_tierra_mt(25.4j, 60e-9)[0], 1))  # => 432.1
```

Salen 432 A; con la tensión máxima de la IEC (c = 1,1) son unos 475 A, y el capítulo 16 los calcula en cada nudo del alimentador junto con las demás faltas. Son los números con los que el capítulo 17 ajusta los relés de tierra de la cabecera.

## Con el ordenador: tres neutros en ngspice

La red de 20 kV de la subestación, con los 2 µF por fase de ejemplo, cabe en una netlist: tres fuentes de 11 547 V en estrella, cada una con la impedancia directa de la barra en serie (0,0533 Ω y 1,332/(2π·50) = 4,240 mH), tres condensadores a tierra y el neutro de la estrella a tierra a través de una resistencia y una inductancia en serie, RN y LN. La falta es una resistencia de 1 mΩ de la fase a a tierra, con una fuente de 0 V en serie para medir su corriente. Con `alter` se cambia el neutro entre tres análisis: la reactancia de 25,4 Ω (80,85 mH), el neutro aislado (RN de 10¹² Ω) y la bobina de Petersen (1,6887 H con 10,61 Ω).

Una simplificación respecto al código de Python: aquí la impedancia de la red de 132 kV está también en la secuencia homopolar, cosa que el triángulo del Dyn evita. Son 0,13 Ω al lado de los 76 Ω de 3·Xn, y las corrientes cambian menos del 0,2 %.

```spice
Falta fase-tierra en la barra de 20 kV con tres regimenes de neutro
VA xa n ac 11547 0
VB xb n ac 11547 -120
VC xc n ac 11547 120
RA xa ya 0.05327
LA ya a 4.2399m
RB xb yb 0.05327
LB yb b 4.2399m
RC xc yc 0.05327
LC yc c 4.2399m
CA a 0 2u
CB b 0 2u
CC c 0 2u
RN n m 1m
LN m 0 80.85m
RF a f 1m
VFLT f 0 0
.control
ac lin 1 50 50
let i_reac = mag(i(VFLT))
let vb_reac = mag(v(b))/11547
print i_reac  $ => 411,9 A
print vb_reac  $ => 1,693
alter RN 1e12
ac lin 1 50 50
let i_aisl = mag(i(VFLT))
let vb_aisl = mag(v(b))/11547
print i_aisl  $ => 21,82 A
print vb_aisl  $ => 1,736
alter RN 10.61
alter LN 1.6887
ac lin 1 50 50
let i_pet = mag(i(VFLT))
let vn_pet = mag(v(n))
print i_pet  $ => 0,436 A
print vn_pet  $ => 11,547 kV
.endc
.end
```

Las corrientes coinciden con la tabla. La última línea muestra lo que pasa con la bobina de Petersen: el punto neutro de la estrella sube a la tensión de fase entera, 11,5 kV respecto a tierra, porque la fase a está en tierra y el neutro está «colgado» de ella. Ese **desplazamiento del neutro** (la tensión homopolar) es lo que miden los relés para detectar una falta a tierra en las redes aisladas o compensadas, donde la corriente es demasiado pequeña para un relé de sobreintensidad.

## Avería

Un estudio de protecciones de una red de 20 kV calcula la corriente mínima de una falta fase-tierra al final de una línea de 6 km y obtiene 1,83 kA. Con ese valor se ajusta el relé de tierra de la cabecera para disparar por encima de 1 kA. En la primera falta a tierra real, el relé no dispara y la falta acaba despejándola, mucho más tarde, la protección de la subestación aguas arriba. El estudio modela el transformador de la subestación así:

```python
z0_estudio = z_tr                                # el transformador, sin nada más
z1_linea, z0_linea = complex(0.35, 0.38) * 6, complex(0.5, 1.5) * 6   # 6 km de línea
i_estudio = 3 * abs(falta_fase_tierra(z1_mt + z1_linea, z1_mt + z1_linea,
                                     z0_estudio + z0_linea, vf=VF_MT)[0][0])
print(round(i_estudio / 1000, 2))  # => 1.83
```

¿Qué ha olvidado?

<details class="ej" markdown="1">
<summary>Solución</summary>

El régimen de neutro. El estudio pone en la red homopolar solo el transformador, como si su neutro de 20 kV estuviera rígido a tierra. Si la subestación tiene una reactancia (o un zigzag) de 25,4 Ω, en la homopolar hay que sumar 3·Xn = 76,2 Ω, y la corriente cae a cientos de amperios:

```python
i_real = 3 * abs(falta_fase_tierra(z1_mt + z1_linea, z1_mt + z1_linea,
                                   z_tr + 3 * 25.4j + z0_linea, vf=VF_MT)[0][0])
print(round(i_real))  # => 369
```

369 A: por debajo del ajuste de 1 kA, y por eso el relé no veía la falta. Con el neutro limitado, la corriente de una falta a tierra casi no depende de dónde esté la falta (76 Ω dominan sobre la línea), y los relés de tierra de media tensión se ajustan a decenas de amperios, no a kiloamperios. El dato del régimen de neutro no está en los parámetros del transformador: es la distribuidora quien lo da (la NRZ001 lo dice expresamente: e-distribución proporciona la intensidad máxima de defecto a tierra y el tiempo de despeje en las barras de la subestación). Un estudio que no lo pide, o un script que toma el grupo «Dyn» y supone el neutro rígido, falla así.
</details>

## Resumen

- Cada falta asimétrica es una forma de conectar las redes de secuencia en el punto de falta: fase-tierra, las tres en serie (I0 = I1 = I2 = Vf/(Z1 + Z2 + Z0 + 3·Zf), e Ia = 3·I0); fase-fase, directa e inversa en paralelo (√3/2 de la trifásica si Z2 = Z1); fase-fase-tierra, las tres en paralelo.
- Una falta fase-tierra da más corriente que la trifásica donde Z0 < Z1, junto a transformadores con la estrella a tierra: en la red de referencia, un 22 % más en N1.
- En una falta a tierra, las fases sanas bajan si Z0 < Z1 y suben si Z0 > Z1, hasta √3 con el neutro aislado. Ese factor de falta a tierra fija el aislamiento y los pararrayos.
- El régimen de neutro de la media tensión es una decisión: rígido (miles de amperios, sin sobretensión), resistencia o reactancia (cientos de amperios, fases sanas a casi √3), aislado (solo la corriente capacitiva, 3·ω·C0·Vf) o Petersen (la capacitiva compensada, casi nada).
- En España, e-distribución usa resistencia, reactancia zigzag o neutro aislado, con límites de 300, 500 o 1000 A por transformador (NRZ001), e i-DE usa en 20 kV zigzag de 500 o 1000 A o reactancia (MT 2.03.20).
- El alimentador de referencia tiene el neutro de 20 kV a tierra con una reactancia de 25,4 Ω (3·Xn = 76,2 Ω), que limita la falta a tierra en barras a unos 500 A con c = 1,1.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En una red con neutro aislado, ¿por qué la corriente de una falta a tierra casi no depende de dónde esté la falta? ¿Y por qué sí depende de cuántas líneas tiene conectadas la subestación?</summary>

Porque la corriente solo puede volver por las capacidades de las fases sanas a tierra, que están repartidas por toda la red galvánicamente unida a la barra de la subestación. La impedancia de esas capacidades (miles de ohmios: con 2 µF por fase, 1/(3·ω·C0) son 530 Ω en la homopolar) es enorme frente a la de unos kilómetros de línea, así que el punto de la falta apenas cambia nada. En cambio, cada línea que se conecta añade su capacidad, y la corriente de falta crece en proporción: con el alimentador de referencia solo, 0,65 A; con 2 µF, 22 A. Por eso, en las redes aisladas que crecen con cable, la corriente capacitiva llega a ser tan grande que hay que pasar a otro régimen (una bobina de Petersen o una impedancia limitadora): es lo que discute el informe del IIT citado en el capítulo, al revés, para el paso de reactancia a neutro aislado.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la corriente de una falta fase-tierra en N5 con una resistencia de falta de 20 Ω (el arco y la toma de tierra de la torre). ¿Cuánto baja respecto a la falta franca? ¿Y si la falta fuera en una red de 20 kV con el neutro de 25,4 Ω?</summary>

La resistencia de falta se pasa a p.u. de 220 kV y entra multiplicada por 3:

```python
zf = 20.0 / Z_BASE_220
i_20 = 3 * abs(falta_fase_tierra(Z1[4], Z1[4], Z0[4], zf)[0][0]) * I_BASE_220
print(round(i_20, 3), round(100 * (1 - i_20 / ik_1f[4]), 1))  # => 2.574 12.8
i_mt_franca = falta_tierra_mt(25.4j, 60e-9)[0]
i_mt_20 = falta_tierra_mt(25.4j, 60e-9, zf=20.0)[0]
print(round(i_mt_franca), round(i_mt_20), round(100 * (1 - i_mt_20 / i_mt_franca), 1))  # => 432 346 20.0
```

En N5 baja un 13 %, de 2,95 a 2,57 kA: los 3·20 = 60 Ω resistivos se suman a una impedancia de secuencias de unos 130 Ω casi reactiva, y al sumarse en cuadratura pesan poco. En la red de 20 kV con neutro limitado baja un 20 %, de 432 a 346 A: la reactancia limitadora es grande, pero 60 Ω resistivos todavía pesan. Por eso los relés de tierra de media tensión se ajustan bajos: tienen que ver faltas resistentes, como un conductor caído sobre terreno seco, que pueden dar bastante menos que la franca.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un centro de transformación de cliente se alimenta de la red de 20 kV de i-DE con neutro de zigzag de 500 A. Su toma de tierra tiene una resistencia de 20 Ω. ¿Qué corriente circula por ella en una falta a tierra en el propio centro, y en qué tiempo tiene que despejarla la protección según la tabla del MT 2.03.20?</summary>

La corriente de falta la fija la impedancia equivalente que da la distribuidora, 25,4 Ω (la de la tabla, que ya incluye la tensión de 22 kV), en serie con la resistencia de la toma de tierra. Como la reactancia es inductiva y la resistencia, resistiva, se suman como complejos:

```python
z_equivalente = 25.4j
i_defecto = 22e3 / math.sqrt(3) / abs(z_equivalente + 20.0)
print(round(i_defecto), round(400 / i_defecto, 2))  # => 393 1.02
```

Circulan unos 393 A por la toma de tierra, que se eleva 393 · 20 ≈ 7,9 kV respecto a la tierra lejana; con I·t ≤ 400 A·s, la protección de i-DE tiene que despejarla en 1,02 s como mucho. Con esa corriente y ese tiempo, el proyectista calcula las tensiones de paso y de contacto del centro y las compara con las admisibles del reglamento de alta tensión. Es exactamente el uso para el que la distribuidora publica la tabla. (Es una estimación de libro: el cálculo del proyecto sigue el método de la distribuidora, que puede incluir otros términos.)
</details>
