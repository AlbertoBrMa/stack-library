# El problema del flujo de cargas

En el centro de control de un operador de red, un programa resuelve cada pocos minutos el mismo problema: con lo que consume cada nudo y lo que produce cada central, ¿qué tensión hay en cada barra y qué potencia pasa por cada línea? Es el **flujo de cargas** (*load flow* o *power flow*), el cálculo más usado de la ingeniería eléctrica de potencia. Lo usan la operación en tiempo real, la planificación de la red a diez años, los estudios de acceso que deciden si un parque solar o un centro de datos se puede conectar, y es la base de todo lo que viene después en este libro: las faltas parten de las tensiones previas, la estabilidad parte del punto de equilibrio y el despacho económico lo usa como restricción.

Este capítulo plantea el problema sin resolverlo todavía en general: qué se conoce y qué se busca en cada tipo de nudo, de dónde salen las ecuaciones de potencia, por qué no son lineales y qué consecuencias tiene eso (soluciones dobles, puntos sin solución). Resolverás a mano, con una fórmula cerrada, la red más pequeña posible, un generador y una carga unidos por una línea, y comprobarás que la solución que da pandapower para la red de referencia cumple las ecuaciones nudo a nudo. Los métodos generales de resolución (Gauss-Seidel y Newton-Raphson) son el capítulo 9. Necesitas la matriz de admitancias (capítulo 4), los modelos de los capítulos 5 a 7 y el sistema por unidad (capítulo 3).

## Qué se conoce y qué se busca

Si conocieras la tensión compleja de todos los nudos, el problema estaría resuelto: la matriz de admitancias da las corrientes, `I = Ybus·V`, y de ahí salen todas las potencias y todos los flujos. Pero nadie te da las tensiones. Lo que se conoce de cada nudo es otra cosa, y depende de lo que haya conectado.

En cada nudo hay cuatro magnitudes: el módulo de la tensión `V`, su ángulo `θ`, y la potencia activa `P` y reactiva `Q` **inyectadas** en el nudo (generación menos consumo). Se conocen dos y se buscan las otras dos:

| Tipo de nudo | Qué hay conectado | Se conoce | Se busca |
|---|---|---|---|
| **PQ** (de carga) | cargas, o nada | `P`, `Q` | `V`, `θ` |
| **PV** (de generación) | un generador con regulador de tensión | `P`, `V` | `Q`, `θ` |
| **De referencia** (*slack*) | el generador que cierra el balance | `V`, `θ` | `P`, `Q` |

Un nudo sin nada conectado, como N1 y N3 en la red de referencia, es un nudo PQ con `P = Q = 0`: no inyecta nada, pero su tensión hay que calcularla. Un nudo PV es el modelo del generador del capítulo 7: su turbina fija la activa y su regulador, la tensión en bornes; la reactiva es la que haga falta, dentro de sus límites.

¿Por qué hace falta un nudo de referencia? Por dos razones distintas. La primera es de balance: las **pérdidas** de la red dependen de las corrientes, que dependen de la solución, así que no se pueden repartir de antemano. Si fijaras la potencia de todos los generadores, la suma de inyecciones tendría que ser exactamente igual a las pérdidas, que no conoces. Un generador tiene que quedar libre para absorber lo que falte. La segunda es de referencia: las ecuaciones solo dependen de las **diferencias** de ángulo entre nudos. Si giras todos los fasores el mismo ángulo, nada cambia, así que hay que fijar el ángulo de un nudo. El nudo de referencia hace las dos cosas a la vez: tensión y ángulo fijos, potencia libre.

En la red real, el papel del nudo de referencia lo hacen entre todos los generadores que regulan la frecuencia (capítulo 22): cuando las pérdidas o la demanda cambian, la frecuencia se mueve y todos ajustan su potencia según su estatismo. El nudo de referencia único es una simplificación del cálculo, y es la razón por la que un flujo de cargas no dice nada de la frecuencia.

![Esquema unifilar de la red de referencia con el tipo de cada nudo. El generador G1, en el nudo G1 de 20 kV, es el nudo de referencia (V = 1,05 p.u., ángulo 0), y se une por el transformador T1 al nudo N1 de 220 kV. El generador G3, en el nudo G3 de 20 kV, es un nudo PV (150 MW, 1,04 p.u.), y se une por el T3 al nudo N3. Los nudos N1 a N5 son de 220 kV y son PQ: N2 con la carga C2 de 200 MW y 80 Mvar, N4 con la C4 de 150 MW y 50 Mvar, N5 con la C5 de 100 MW y 40 Mvar, y N1 y N3 sin carga (P = Q = 0). Las líneas unen N1 con N2 y N3, N2 con N4, N3 con N4 y N5, y N4 con N5.](figures/08-bus-types.svg "La red de referencia: un nudo de referencia, uno PV y cinco PQ")

## Las ecuaciones de potencia

La potencia compleja inyectada en el nudo `i` es su tensión por el conjugado de la corriente que entra en la red por él: `Si = Vi·Ii*`. La corriente sale de la fila `i` de la matriz de admitancias:

```text
Si = Pi + j·Qi = Vi · ( Σk Yik·Vk )*
```

Con las tensiones en polar (`Vi∠θi`) y la matriz en binómica (`Yik = Gik + j·Bik`), separando parte real e imaginaria quedan las dos **ecuaciones de potencia** de cada nudo:

```text
Pi = Vi · Σk Vk · ( Gik·cos θik + Bik·sen θik )
Qi = Vi · Σk Vk · ( Gik·sen θik − Bik·cos θik )         con θik = θi − θk
```

Cada nudo aporta las ecuaciones de lo que se conoce de él. Un nudo PQ aporta las dos (su `P` y su `Q` son datos). Un nudo PV, solo la de `P` (su `Q` es incógnita). El de referencia, ninguna: su `P` y su `Q` se calculan después, sustituyendo la solución. Las incógnitas son `θ` de todos los nudos menos el de referencia y `V` de los nudos PQ. Las cuentas cuadran: el mismo número de ecuaciones que de incógnitas.

```python
import cmath
import math

TIPOS = {"N1": "PQ", "N2": "PQ", "N3": "PQ", "N4": "PQ", "N5": "PQ", "G1": "slack", "G3": "PV"}

n_pq = sum(t == "PQ" for t in TIPOS.values())
n_pv = sum(t == "PV" for t in TIPOS.values())
print(n_pq, n_pv, "->", 2 * n_pq + n_pv, "ecuaciones y", 2 * n_pq + n_pv, "incógnitas")  # => 5 1 -> 11 ecuaciones y 11 incógnitas
```

Once ecuaciones con once incógnitas para la red de referencia. El modelo de una red de transporte real tiene miles de nudos. El número de ecuaciones crece con el de nudos, pero cada ecuación solo tiene los términos de los nudos vecinos, porque la matriz de admitancias es **dispersa** (capítulo 4). Eso es lo que hace el problema resoluble en segundos.

## Por qué no es lineal

La red es un circuito lineal: si duplicas todas las tensiones, se duplican todas las corrientes. Y sin embargo el flujo de cargas no es un problema lineal. La razón está en los datos: no se conocen las corrientes de los nudos, sino sus **potencias**, y la potencia es el producto de una tensión por una corriente. En las ecuaciones de arriba aparecen productos de módulos de tensión (`Vi·Vk`) y senos y cosenos de ángulos. Si la carga de un nudo se duplica, la caída de tensión no se duplica: crece más, porque al bajar la tensión, la misma potencia necesita más corriente.

La no linealidad tiene tres consecuencias prácticas que vas a ver con la red más pequeña posible:

- No hay una fórmula general: el problema se resuelve **iterando** (capítulo 9), con una estimación inicial que se va corrigiendo.
- Puede haber **más de una solución**. Una de ellas es la que se observa en la red; las otras son matemáticamente correctas y físicamente inútiles, y un método iterativo mal arrancado puede acabar en una de ellas.
- Puede **no haber solución**: si se pide más potencia de la que la red puede llevar, no hay tensiones que cumplan las ecuaciones. El método iterativo no converge, y eso es la respuesta.

## Dos nudos, a mano

La red más pequeña: el nudo 1, de referencia, con su tensión fija `V1` = 1 p.u. y ángulo 0, unido por una impedancia `Z = R + jX` al nudo 2, con una carga `S = P + jQ`. Para tener números, la línea L12 de la red de referencia (60 km, sin su capacidad) y la carga C2 de N2, 200 MW y 80 Mvar, en la base de 100 MVA y 220 kV:

![Esquema de la red de dos nudos. A la izquierda, el borne del nudo 1, de referencia, con V1 = 1 con ángulo 0. En medio, una caja en serie con la impedancia Z = R + jX, que vale 0,00744 + j0,04959 por unidad (la línea L12 sin su capacidad). A la derecha, el borne del nudo 2, de tipo PQ, con la tensión V2 desconocida, y una flecha hacia abajo que representa la carga S = P + jQ, de 2,0 + j0,8 por unidad (la carga C2).](figures/08-two-bus.svg "La red más pequeña: un nudo de referencia, una línea y una carga")

```python
Z_BASE = 220**2 / 100
R, X = 0.06 * 60 / Z_BASE, 0.40 * 60 / Z_BASE
P, Q = 2.0, 0.8
print(round(R, 5), round(X, 5))  # => 0.00744 0.04959
```

La potencia que consume la carga es la tensión de su nudo por el conjugado de la corriente que le llega por la línea, `S = V2·((V1 − V2)/Z)*`. Multiplicando por `Z*` y llamando `V2 = x + jy`, con `V1` real:

```text
x·V1 − (x² + y²) = R·P + X·Q          (parte real)
y·V1 = R·Q − X·P                      (parte imaginaria)
```

La segunda da directamente la parte imaginaria de `V2`. Si se elimina `x` entre las dos y se llama `U = |V2|²`, sale una ecuación de **segundo grado** en `U`:

```text
U² + ( 2·(R·P + X·Q) − V1² )·U + (R² + X²)·(P² + Q²) = 0
```

Tiene dos raíces, y cada una da un módulo de tensión. Es la expresión más clara de que el problema no es lineal: la tensión del nudo 2 es una solución de una ecuación de segundo grado en su cuadrado.

```python
def dos_nudos(p, q, r=R, x=X, v1=1.0):
    """Las dos tensiones del nudo 2 (alta, baja), o None si no hay solución."""
    b = 2 * (r * p + x * q) - v1**2
    c = (r**2 + x**2) * (p**2 + q**2)
    disc = b**2 - 4 * c
    if disc < 0:
        return None
    return math.sqrt((-b + math.sqrt(disc)) / 2), math.sqrt((-b - math.sqrt(disc)) / 2)

alta, baja = dos_nudos(P, Q)
print(round(alta, 4), round(baja, 4))  # => 0.9368 0.1153
```

Dos soluciones: 0,9368 p.u., que es la que verías en la red, y 0,1153 p.u., con la misma potencia consumida pero ocho veces menos tensión y, por tanto, unas ocho veces más corriente. Las dos cumplen las ecuaciones. La segunda no es estable (capítulo 23): si la carga consume esa potencia con una tensión tan baja, cualquier perturbación la aleja de ahí.

La parte imaginaria de `V2` da el ángulo:

```python
y2 = (R * Q - X * P) / 1.0
theta = math.degrees(math.asin(y2 / alta))
print(round(theta, 3), "grados")  # => -5.711 grados
```

### El punto sin solución

Sube la carga sin cambiar su factor de potencia, multiplicando `P` y `Q` por un factor λ. Las dos soluciones se acercan hasta que se juntan, y a partir de ahí el discriminante es negativo: no hay solución.

```python
lam = 1.0
while dos_nudos(lam * P, lam * Q) is not None:
    lam += 0.001
lam -= 0.001
print(round(lam, 3), round(lam * P * 100), "MW;", round(dos_nudos(lam * P, lam * Q)[0], 3), "p.u.")  # => 3.075 615 MW; 0.585 p.u.
```

La línea de 60 km puede alimentar como mucho unos 615 MW con ese factor de potencia, y en ese punto la tensión del nudo 2 está en 0,58 p.u. Nadie operaría ahí, pero el punto existe y marca el límite físico de la transferencia. Si dibujas la tensión frente a la potencia, las dos soluciones forman una curva con forma de nariz: la **curva PV** del capítulo 11, que el capítulo 23 usará para medir el margen de estabilidad de tensión.

![Gráfica de la tensión del nudo 2 frente a la potencia activa de la carga, con un factor de potencia constante de 200 a 80, para la línea de 60 km de la red de referencia sin capacidad. La curva tiene forma de nariz tumbada: la rama superior, en azul, empieza en 1 por unidad con carga nula y baja despacio; la rama inferior, en amarillo, empieza cerca de cero y sube; las dos se juntan en la punta de la nariz, unos 615 MW y 0,58 por unidad. Marcados con puntos, los dos valores para 200 MW: 0,937 en la rama superior y 0,115 en la inferior. A la derecha de la punta, sin curva, la zona sin solución.](figures/08-two-bus-nose.svg "Dos soluciones para cada carga, hasta que se juntan: más allá no hay tensión que la alimente")

### Una iteración ingenua

¿Y sin fórmula cerrada? La ecuación del nudo 2 se puede reescribir como `V2 = V1 − Z·(S/V2)*`: la tensión es la de origen menos la caída que produce la corriente de la carga, y la corriente depende de la propia tensión. Empezando con `V2 = 1` (el arranque plano, *flat start*) y repitiendo:

```python
def iterar(p, q, tolerancia=1e-8, maximo=100):
    z, s, v = complex(R, X), complex(p, q), 1 + 0j
    for k in range(1, maximo + 1):
        nueva = 1 - z * (s / v).conjugate()
        if abs(nueva - v) < tolerancia:
            return k, nueva
        v = nueva
    return maximo, None

k, v2 = iterar(P, Q)
print(k, round(abs(v2), 4), abs(abs(v2) - alta) < 1e-7)  # => 9 0.9368 True
print(iterar(6.0, 2.4)[0], iterar(6.3, 2.52))  # => 57 (100, None)
```

Con la carga de C2, la iteración converge en 9 pasos a la solución alta: el arranque plano está cerca de ella. Con 600 MW, cerca de la punta de la nariz, necesita 57 pasos: cada paso corrige menos que el anterior. Con 630 MW no llega en 100, porque no hay solución que encontrar. Esta iteración es el método de Gauss en un solo nudo: el capítulo 9 la generaliza a muchos nudos (Gauss-Seidel), muestra por qué se arrastra cerca del límite y la sustituye por Newton-Raphson, que converge en tres o cuatro pasos casi siempre.

## Con el ordenador

El experimento tiene dos partes. Primero, la red de dos nudos en pandapower, para contrastar la fórmula cerrada. Después, la red de referencia: construir su matriz de admitancias a la vista, compararla con la de pandapower y comprobar que la solución que da pandapower cumple las once ecuaciones.

```python
import warnings

warnings.filterwarnings("ignore")
import pandapower as pp

net = pp.create_empty_network(sn_mva=100, f_hz=50)
a, b = pp.create_bus(net, 220), pp.create_bus(net, 220)
pp.create_ext_grid(net, a, vm_pu=1.0)
pp.create_line_from_parameters(net, a, b, 60, r_ohm_per_km=0.06, x_ohm_per_km=0.40, c_nf_per_km=0,
                               max_i_ka=1.0)
pp.create_load(net, b, p_mw=200, q_mvar=80)
pp.runpp(net, numba=False)
print(abs(net.res_bus.vm_pu[1] - alta) < 1e-6, round(float(net.res_bus.va_degree[1]), 3))  # => True -5.711
```

pandapower da la solución alta, la misma que la fórmula, con el mismo ángulo. Ahora la red de referencia. La matriz de admitancias se monta con los modelos de los capítulos 6 y 7 (π nominal para las líneas, impedancia serie para los transformadores con la toma en su sitio):

```python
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

NUDOS = ["N1", "N2", "N3", "N4", "N5", "G1", "G3"]
LINEAS = [("N1", "N2", 60), ("N1", "N3", 80), ("N2", "N4", 50), ("N3", "N4", 40),
          ("N3", "N5", 70), ("N4", "N5", 30)]
TRAFOS = [("N1", "G1", 500), ("N3", "G3", 250)]
W = 2 * math.pi * 50

def ybus():
    idx = {nombre: k for k, nombre in enumerate(NUDOS)}
    y = [[0j] * len(NUDOS) for _ in NUDOS]

    def rama(i, k, serie, paralelo_mitad=0j):
        i, k = idx[i], idx[k]
        y[i][i] += serie + paralelo_mitad
        y[k][k] += serie + paralelo_mitad
        y[i][k] -= serie
        y[k][i] -= serie

    for i, k, km in LINEAS:
        z = complex(0.06, 0.40) * km / Z_BASE
        rama(i, k, 1 / z, 1j * W * 9e-9 * km * Z_BASE / 2)
    for i, k, s in TRAFOS:
        r = 0.003
        rama(i, k, 1 / (complex(r, math.sqrt(0.12**2 - r**2)) * 100 / s))
    return y

Y = ybus()
ref = red_referencia()
pp.runpp(ref, numba=False)
y_pp = ref._ppc["internal"]["Ybus"].toarray()
print(max(abs(Y[i][k] - y_pp[i][k]) for i in range(7) for k in range(7)) < 1e-9)  # => True
```

Las dos matrices coinciden en sus 49 términos (pandapower numera los nudos en el orden en que se crean, el mismo que `NUDOS`). Con la matriz, la comprobación de la solución es directa: se toman las tensiones que da pandapower, se calculan las inyecciones con las ecuaciones de potencia y se comparan con los datos.

```python
V = [cmath.rect(float(ref.res_bus.vm_pu[k]), math.radians(float(ref.res_bus.va_degree[k])))
     for k in range(7)]
S = [V[i] * sum(Y[i][k] * V[k] for k in range(7)).conjugate() * 100 for i in range(7)]   # MVA

DATOS = {"N1": 0, "N2": complex(-200, -80), "N3": 0, "N4": complex(-150, -50),
         "N5": complex(-100, -40), "G3": complex(150, 0)}
desajuste = 0.0
for nombre, s_dato in DATOS.items():
    i = NUDOS.index(nombre)
    desajuste = max(desajuste, abs(S[i].real - s_dato.real))
    if TIPOS[nombre] == "PQ":
        desajuste = max(desajuste, abs(S[i].imag - s_dato.imag))
print(desajuste < 1e-8)  # => True
print(round(S[5].real, 2), round(S[5].imag, 2), round(S[6].imag, 2))  # => 307.78 122.88 85.57
print(round(sum(s.real for s in S), 2), "MW de pérdidas")  # => 7.78 MW de pérdidas
```

Las once ecuaciones se cumplen con un desajuste de menos de 10⁻⁸ MW, una centésima de vatio (pandapower para cuando el desajuste baja de su tolerancia, `tolerance_mva`, que por defecto es justo 10⁻⁸ MVA). Las incógnitas que el planteamiento dejaba para después salen de sustituir: el G1 genera 307,78 MW y 122,88 Mvar, y el G3, 85,57 Mvar. La suma de todas las inyecciones activas son las **pérdidas** de la red, 7,78 MW, que nadie conocía antes de resolver: por eso hacía falta el nudo de referencia. Los flujos por las ramas salen de las tensiones de sus extremos con el modelo en π:

```python
def flujo(i, k, km):
    i, k = NUDOS.index(i), NUDOS.index(k)
    serie = 1 / (complex(0.06, 0.40) * km / Z_BASE)
    mitad = 1j * W * 9e-9 * km * Z_BASE / 2
    return V[i] * ((V[i] - V[k]) * serie + V[i] * mitad).conjugate() * 100

s12 = flujo("N1", "N2", 60)
print(round(s12.real, 2), round(s12.imag, 2))  # => 214.17 82.92
```

214,17 MW por la L12 desde N1, el valor de la red de referencia. Todo lo que el flujo de cargas «sabe» está en las siete tensiones complejas; el resto son cuentas.

## Avería

Un script de un estudio, generado con ayuda de una IA, monta la red de referencia en pandapower y da estos resultados: todas las tensiones de 220 kV por encima de 1,05 p.u., el G1 **absorbiendo** unos 580 MW y las líneas cargadas como en el caso base. El flujo converge sin avisos. El autor del script dice que los datos de las cargas están bien: «200, 80; 150, 50; 100, 40, como en la tabla». ¿Qué ha pasado?

<details class="ej" markdown="1">
<summary>Solución</summary>

El balance lo dice todo. En la red de referencia, la generación es la carga (450 MW) más las pérdidas (7,78 MW). Si el nudo de referencia **absorbe** unos 580 MW, la red tiene unos 600 MW de inyección (los 150 MW del G3 más 450 de algún sitio), ningún consumo y unas pérdidas de unos 17 MW. Las cargas están entrando como **generación**: con los valores de la tabla, pero con el signo cambiado. En pandapower, `create_load` usa el convenio de consumidor (potencia positiva = consumo); si el script usó `create_sgen` (generador estático, convenio de generador) o puso las cargas con signo negativo, las cargas inyectan:

```python
mal = red_referencia()
mal.load[["p_mw", "q_mvar"]] *= -1
pp.runpp(mal, numba=False)
print(round(float(mal.res_gen.p_mw[0]), 1), round(float(mal.res_bus.vm_pu[:5].min()), 3))  # => -582.9 1.051
```

El G1 absorbe 582,9 MW y la tensión más baja de la red de 220 kV es 1,051 p.u.: las «cargas» generan reactiva y suben las tensiones. Las líneas llevan aproximadamente las mismas potencias que en el caso base, pero en sentido contrario.

La forma de detectarlo sin leer el código es la primera comprobación que se hace en cualquier flujo de cargas: el **balance**. La suma de la generación tiene que ser la suma de la carga más unas pérdidas pequeñas y positivas (en transporte, del 1 al 3 % de la demanda). Un nudo de referencia que absorbe potencia, o unas pérdidas negativas, indican un signo cambiado o un dato en la unidad equivocada. Los convenios de signo (consumidor o generador) son la fuente más corriente de errores al pasar datos de un programa a otro, también entre pandapower, PSS/E y los formatos de intercambio de los operadores.
</details>

## Resumen

- Cada nudo tiene cuatro magnitudes (`V`, `θ`, `P`, `Q`); se conocen dos según su tipo: **PQ** (cargas y nudos de paso), **PV** (generadores que regulan su tensión) y **de referencia** (tensión y ángulo fijos).
- El nudo de referencia hace falta porque las pérdidas no se conocen antes de resolver y porque solo importan las diferencias de ángulo.
- Las **ecuaciones de potencia** salen de `Si = Vi·(Σ Yik·Vk)*`: dos por nudo PQ, una por nudo PV. En la red de referencia, 11 ecuaciones y 11 incógnitas.
- El problema **no es lineal** porque los datos son potencias, no corrientes: no hay fórmula general, puede haber **dos soluciones** y puede **no haber ninguna**.
- Con dos nudos hay fórmula cerrada: una ecuación de segundo grado en `|V2|²`. Para la línea de 60 km con la carga de C2, 0,9368 p.u. y una segunda solución de 0,1153; el límite está en unos 615 MW, con 0,58 p.u.
- La iteración `V2 = V1 − Z·(S/V2)*` converge en pocos pasos lejos del límite y se arrastra cerca de él: el capítulo 9 la generaliza y la mejora.
- La solución de pandapower para la red de referencia cumple las ecuaciones con un desajuste de menos de una centésima de vatio; las pérdidas, 7,78 MW, son la suma de todas las inyecciones. La primera comprobación de cualquier flujo de cargas es ese **balance**.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Podría haber dos nudos de referencia en un flujo de cargas? ¿Y ninguno? ¿Qué pasaría con las ecuaciones en cada caso?</summary>

**Ninguno**: las ecuaciones tendrían una incógnita de más (todos los ángulos) y una ecuación de más (la `P` de todos los nudos). Pero esas ecuaciones no son independientes del modo correcto: girar todos los ángulos no cambia nada, así que el sistema tiene infinitas soluciones o ninguna, según si los datos de `P` suman exactamente las pérdidas. En la práctica, el jacobiano del capítulo 9 sería singular y el método fallaría.

**Dos**: se fijarían dos ángulos y dos tensiones, y se quitarían las ecuaciones de `P` y `Q` de los dos. Las cuentas cuadran, y el problema tiene solución, pero la diferencia de ángulo entre los dos nudos de referencia la impone quien escribe los datos, y con ella el flujo de activa entre ellos (capítulo 2). El reparto de las pérdidas entre los dos generadores sería arbitrario. Es lo que hacen los programas con **islas** eléctricas separadas: cada isla necesita su propio nudo de referencia, porque no hay ninguna línea que relacione sus ángulos. Y es lo que modela pandapower con `distributed_slack`: el desbalance se reparte entre varios generadores con unos pesos, como hace la regulación de frecuencia real (capítulo 22).
</details>

<details class="ej" markdown="1">
<summary>2. Con la línea de 60 km, ¿cuánta potencia activa máxima puede llevar el nudo 2 con factor de potencia 1? ¿Y si la carga generase reactiva, con factor de potencia 0,95 capacitivo?</summary>

Basta cambiar la relación entre `Q` y `P` y repetir la búsqueda del límite:

```python
def limite(tan_phi):
    lam = 0.0
    while dos_nudos(lam, lam * tan_phi) is not None:
        lam += 0.001
    lam -= 0.001
    return round(lam * 100), round(dos_nudos(lam, lam * tan_phi)[0], 3)

tan_095 = math.tan(math.acos(0.95))
print(limite(0.4), limite(0.0), limite(-tan_095))  # => (615, 0.582) (868, 0.664) (1138, 0.778)
```

Con factor de potencia 1, el límite sube de 615 a 868 MW; con carga capacitiva, a 1138 MW, y la tensión de la punta de la nariz sube de 0,58 a 0,78 p.u. La reactiva que la carga deja de pedir (o aporta) es capacidad de transporte de activa que se libera. Es el fundamento de la compensación de reactiva (capítulo 11) y un aviso: con mucha compensación, la tensión del límite está cerca de la normal, y la tensión deja de ser un buen indicador de lo cerca que está el colapso (capítulo 23).
</details>

<details class="ej" markdown="1">
<summary>3. Te pasan el resultado de un flujo de cargas de la red de referencia que alguien calculó con su propio programa: las tensiones son las de pandapower salvo N5, que da 0,9800 p.u. con el mismo ángulo. ¿Cómo compruebas, sin resolver nada, si ese resultado es correcto?</summary>

Con las ecuaciones de potencia: se sustituyen las tensiones propuestas, se calculan las inyecciones y se comparan con los datos. Si alguna no cuadra, el resultado no es una solución.

```python
V_prop = list(V)
V_prop[4] = cmath.rect(0.98, cmath.phase(V[4]))
S_prop = [V_prop[i] * sum(Y[i][k] * V_prop[k] for k in range(7)).conjugate() * 100 for i in range(7)]
for nombre in ("N3", "N4", "N5"):
    i = NUDOS.index(nombre)
    print(nombre, round(S_prop[i].real, 1), round(S_prop[i].imag, 1))
```

```text
N3 -1.2 -12.2
N4 -154.1 -77.5
N5 -94.8 -0.8
```

En N5, la reactiva inyectada sale −0,8 Mvar cuando el dato es −40: la carga de N5 no recibiría su reactiva con esa tensión. Sus vecinos también se descuadran: N3, que no tiene carga, aparece consumiendo 12,2 Mvar, y N4, con 50 Mvar de carga, 77,5. La activa se desajusta mucho menos (unos 5 MW en N4 y en N5), como corresponde a un error en el módulo de una tensión (capítulo 2). El resultado es incorrecto, y el desajuste dice dónde. Es exactamente lo que hace un método de resolución en cada iteración: calcular estos desajustes y corregir las tensiones hasta que sean cero (capítulo 9). Y es la mejor forma de revisar un resultado de un programa que no conoces, o generado por una IA: no hace falta fiarse del método si la solución cumple las ecuaciones.
</details>
