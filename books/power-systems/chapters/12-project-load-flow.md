# Proyecto: un flujo de cargas completo

En los capítulos 9, 10 y 11 has escrito las piezas de un flujo de cargas por separado, cada una con los datos de la red de referencia metidos a mano en el código. Este proyecto las junta en un programa de verdad: lee una red descrita en un fichero de texto, construye la matriz de admitancias con líneas, transformadores con tomas y condensadores, la resuelve con Newton-Raphson, respeta los límites de reactiva de los generadores y calcula los flujos, las cargas y las pérdidas de cada rama. Al terminar tendrás unas 200 líneas de Python, sin más dependencias que la biblioteca estándar, que reproducen a pandapower hasta la cuarta cifra decimal en todas las magnitudes que imprime.

Es lo mismo que hace por dentro cualquier herramienta de flujo de cargas. La diferencia con las profesionales está en la escala (matrices dispersas, miles de nudos), en los modelos (más tipos de elementos, cargas que dependen de la tensión) y en los detalles de robustez, no en el algoritmo. Repasa el sistema por unidad (capítulo 3), la matriz de admitancias (capítulo 4), el modelo del transformador con tomas (capítulo 7), el planteamiento del capítulo 8 y el Newton-Raphson y los límites de reactiva del capítulo 9.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Las pruebas comparan cada etapa con pandapower, que tiene que estar instalado; si una falla, no sigas: imprime tu número y el de pandapower, y busca la diferencia con una cuenta a mano sobre una sola rama. Las pistas plegadas explican el porqué, no dan el código. Y resiste la tentación de copiar los bloques de los capítulos 9 a 11: reescribirlos con una estructura de datos general es justo lo que enseña el proyecto.

## Qué vas a construir

Cuatro funciones: `leer` convierte el texto de una red en un diccionario con todo en p.u.; `matriz_admitancias` construye la `Y`; `newton_raphson` resuelve el flujo con los tipos de nudo que se le den; y `resolver` lo une todo, con los límites de reactiva, y devuelve los resultados en unidades físicas. Así se usa:

```py
red = leer(open("referencia.red").read())       # el formato está en las pruebas
r = resolver(red)
print(r["v"]["N2"], r["angulo"]["N2"])          # 0.9696 p.u., -9.677°
print(r["pgen"]["G1"], r["qgen"]["G3"])         # 307.78 MW, 85.57 Mvar
for f in r["flujos"]:
    print(f["nombre"], f["p_de"], f["q_de"], f["perdidas"], f["carga"])
print(r["perdidas"])                            # 7.78 MW
```

![Diagrama de bloques del programa, de arriba abajo. El texto de la red entra en leer, que devuelve un diccionario con los nudos, las ramas (impedancia serie, susceptancia, toma e intensidad máxima, en p.u.), los tipos de nudo, las potencias especificadas y los límites de reactiva. Ese diccionario pasa a matriz_admitancias, que devuelve Y. Y y los datos entran en resolver, que llama a newton_raphson con los tipos de nudo actuales; newton_raphson devuelve tensiones, ángulos y la traza del desajuste. resolver comprueba la reactiva de cada generador PV: si alguno se sale de sus límites, lo pasa a PQ con la reactiva en el límite y vuelve a llamar a newton_raphson (flecha de vuelta). Cuando ninguno se sale, calcula los flujos de cada rama y devuelve el resultado: tensiones, ángulos, generación, flujos, cargas y pérdidas.](figures/12-program-structure.svg "Cuatro funciones y un bucle: el de los límites de reactiva")

La estructura de datos de la red es un diccionario de diccionarios, sin clases, para que se pueda imprimir y comparar con facilidad:

| Clave | Contenido |
|---|---|
| `base`, `nudos`, `kv` | potencia base (MVA), lista ordenada de nudos y tensión nominal de cada uno (kV) |
| `ramas` | lista de diccionarios con `nombre`, `de`, `a`, `z` (complejo, p.u.), `b` (susceptancia total, p.u.), `t` (relación de la toma, en el lado `de`) e `imax` (p.u.) |
| `tipo` | `"slack"` o `"pv"` para los nudos con generador; los demás son PQ y no aparecen |
| `p`, `q` | potencia inyectada especificada (p.u.): generación menos consumo |
| `v`, `pg`, `qmin`, `qmax` | consigna de tensión, potencia activa del generador y límites de reactiva (p.u.) |
| `derivaciones` | susceptancia en derivación por nudo (p.u., positiva si es capacitiva) |

## Las pruebas

Las pruebas leen la red de referencia en el formato del proyecto, que es una línea por elemento con los mismos datos que el capítulo 1, y comparan con pandapower. La toma de los transformadores se da en porcentaje, en el lado de alta, que es el primer nudo de la línea `trafo`.

```python
import math
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp

RED = """
# Red de transporte de referencia (base 100 MVA, 50 Hz)
base 100
nudo N1 220
nudo N2 220
nudo N3 220
nudo N4 220
nudo N5 220
nudo G1 20
nudo G3 20
# linea nombre de a km r(ohm/km) x(ohm/km) c(nF/km) Imax(kA)
linea L12 N1 N2 60 0.06 0.40 9.0 1.0
linea L13 N1 N3 80 0.06 0.40 9.0 1.0
linea L24 N2 N4 50 0.06 0.40 9.0 1.0
linea L34 N3 N4 40 0.06 0.40 9.0 1.0
linea L35 N3 N5 70 0.06 0.40 9.0 1.0
linea L45 N4 N5 30 0.06 0.40 9.0 1.0
# trafo nombre alta baja S(MVA) vk(%) vkr(%) toma(%, en el lado de alta)
trafo T1 N1 G1 500 12 0.3 0
trafo T3 N3 G3 250 12 0.3 0
# generador nudo tipo P(MW) V(p.u.) Qmin(Mvar) Qmax(Mvar)
generador G1 slack 0 1.05 -200 1000
generador G3 pv 150 1.04 -100 131.7
# carga nudo P(MW) Q(Mvar)
carga N2 200 80
carga N4 150 50
carga N5 100 40
"""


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


def cerca(a, b, tol):
    return abs(a - b) <= tol


def ybus_pandapower(net):
    pp.runpp(net, numba=False)
    return net._ppc["internal"]["Ybus"].toarray()


def comprobar(leer, matriz_admitancias, newton_raphson, resolver):
    # Etapa 1: los datos, en p.u. de la base del fichero.
    red = leer(RED)
    assert red["nudos"] == ["N1", "N2", "N3", "N4", "N5", "G1", "G3"]
    assert red["tipo"] == {"G1": "slack", "G3": "pv"}, "los nudos PQ no aparecen en tipo"
    assert cerca(red["p"]["N2"], -2.0, 1e-12) and cerca(red["q"]["N2"], -0.8, 1e-12)
    assert cerca(red["p"]["G3"], 1.5, 1e-12) and cerca(red["v"]["G1"], 1.05, 1e-12)
    assert cerca(red["qmax"]["G3"], 1.317, 1e-12) and red.get("p", {}).get("N1", 0.0) == 0.0
    nombres = [r["nombre"] for r in red["ramas"]]
    assert nombres == ["L12", "L13", "L24", "L34", "L35", "L45", "T1", "T3"]
    l12, t3 = red["ramas"][0], red["ramas"][7]
    assert cerca(abs(l12["z"] - complex(0.06, 0.40) * 60 / 484), 0.0, 1e-15)
    assert cerca(l12["b"], 2 * math.pi * 50 * 9e-9 * 60 * 484, 1e-15)
    assert cerca(l12["imax"], 1.0 / (100 / (math.sqrt(3) * 220)), 1e-12), "en p.u."
    assert cerca(t3["z"].real, 0.0012, 1e-15) and cerca(abs(t3["z"]), 0.048, 1e-15)
    assert (t3["de"], t3["a"], t3["b"], t3["t"]) == ("N3", "G3", 0.0, 1.0)
    otra = leer(RED + "derivacion N2 63\ntrafo T9 N4 N5 100 10 1 -2.5\n")
    assert cerca(otra["derivaciones"]["N2"], 0.63, 1e-12)
    assert cerca(otra["ramas"][-1]["t"], 0.975, 1e-12)

    # Etapa 2: la matriz de admitancias, contra la de pandapower.
    ypp = ybus_pandapower(red_referencia())
    Y = matriz_admitancias(red)
    assert max(abs(Y[i][k] - ypp[i][k]) for i in range(7) for k in range(7)) < 1e-9
    net = red_referencia()
    net.trafo["tap_side"], net.trafo["tap_neutral"], net.trafo["tap_step_percent"] = "hv", 0, 1.0
    net.trafo["tap_min"], net.trafo["tap_max"], net.trafo["tap_changer_type"] = -10, 10, "Ratio"
    net.trafo.at[1, "tap_pos"] = -2
    pp.create_shunt(net, 1, q_mvar=-63.0)
    ypp = ybus_pandapower(net)
    Y = matriz_admitancias(leer(RED.replace("T3 N3 G3 250 12 0.3 0", "T3 N3 G3 250 12 0.3 -2") + "derivacion N2 63\n"))
    assert max(abs(Y[i][k] - ypp[i][k]) for i in range(7) for k in range(7)) < 1e-9, "tomas"

    # Etapa 3: Newton-Raphson, sin límites de reactiva.
    V, th, traza = newton_raphson(red, matriz_admitancias(red))
    esperado = [(1.0225, -3.904), (0.9696, -9.677), (1.0011, -7.228), (0.9736, -9.978),
                (0.9728, -10.126), (1.05, 0.0), (1.04, -3.320)]
    for v, t, (ve, te) in zip(V, th, esperado):
        assert cerca(v, ve, 5e-5) and cerca(math.degrees(t), te, 5e-4)
    assert len(traza) <= 6 and traza[-1] < 1e-8, "como mucho cinco iteraciones"
    assert all(traza[k + 1] < 0.1 * traza[k] ** 2 for k in (1, 2)), "convergencia cuadrática"

    # Etapa 4: límites de reactiva (todas las cargas al 140 %).
    alta = (RED.replace("carga N2 200 80", "carga N2 280 112")
            .replace("carga N4 150 50", "carga N4 210 70").replace("carga N5 100 40", "carga N5 140 56"))
    r = resolver(leer(alta))
    assert r["tipo"]["G3"] == "pq" and cerca(r["qgen"]["G3"], 131.7, 1e-6)
    assert cerca(r["v"]["G3"], 1.0056, 5e-5) and cerca(r["v"]["N2"], 0.8981, 5e-5)
    r = resolver(leer(alta.replace("-100 131.7", "-100 200")))
    assert r["tipo"]["G3"] == "pv" and cerca(r["qgen"]["G3"], 161.5, 0.05)

    # Etapa 5: generación, flujos y pérdidas, contra pandapower.
    r = resolver(red)
    net = red_referencia()
    pp.runpp(net, numba=False)
    assert cerca(r["pgen"]["G1"], 307.78, 0.005) and cerca(r["qgen"]["G1"], 122.88, 0.005)
    assert cerca(r["perdidas"], 7.78, 0.005)
    for (_, fila), f in zip(net.res_line.iterrows(), r["flujos"]):
        assert cerca(f["p_de"], fila.p_from_mw, 1e-4) and cerca(f["q_de"], fila.q_from_mvar, 1e-4)
        assert cerca(f["p_a"], fila.p_to_mw, 1e-4) and cerca(f["carga"], fila.loading_percent, 1e-3)
    t1 = r["flujos"][6]
    assert t1["nombre"] == "T1" and cerca(t1["p_de"], net.res_trafo.p_hv_mw[0], 1e-4)
    assert cerca(t1["perdidas"], net.res_trafo.pl_mw[0], 1e-5)
    return "todas las pruebas superadas"
```

`comprobar` recibe tus cuatro funciones. Las firmas que esperan las pruebas: `leer(texto)` devuelve el diccionario de la tabla; `matriz_admitancias(red)`, una lista de listas de complejos en el orden de `red["nudos"]`; `newton_raphson(red, Y, tipo=None, q_esp=None, tol=1e-8, max_iter=20)` devuelve `(V, th, traza)`, con los ángulos en radianes y en `traza` el desajuste máximo de cada iteración, incluida la última (la que ya está por debajo de la tolerancia); y `resolver(red)` devuelve un diccionario con `tipo` (los tipos finales, en minúsculas, `"pq"` para un generador que se ha salido de sus límites), `v`, `angulo` (en grados), `pgen` y `qgen` (MW y Mvar de cada generador), `perdidas` (MW) y `flujos`, una lista con un diccionario por rama, en el orden del fichero: `nombre`, `p_de`, `q_de`, `p_a`, `q_a` (MW y Mvar que **entran** en la rama por cada extremo), `perdidas` (MW) y `carga` (% de la intensidad máxima, con la mayor de las dos corrientes).

## Etapa 1: leer los datos

Escribe `leer`. Cada línea empieza por una palabra clave; lo que sigue a `#` es un comentario. La función pasa todo a p.u. en el momento de leerlo, para que el resto del programa no vuelva a ver un kilovoltio: las impedancias de las líneas, con la impedancia base de su nudo de origen; las de los transformadores, de `vk` y `vkr` en su propia potencia a la base común (capítulo 3); las potencias, divididas por la base; la intensidad máxima, dividida por la intensidad base. Las cargas y los generadores se suman en la potencia inyectada del nudo con su signo.

<details class="ej" markdown="1">
<summary>Pista: la intensidad base y el nudo de origen</summary>

La intensidad base de un nivel de tensión es `Ib = Sb/(√3·Ub)`: con 100 MVA y 220 kV, 262,4 A. Una línea de 1 kA tiene, por tanto, una intensidad máxima de 3,81 p.u. Las pruebas esperan ese número porque así la carga de una rama sale de comparar dos corrientes en p.u., sin volver a pasar por kilovoltios. Para un transformador, la «intensidad máxima» natural es la nominal, `S/Sb` en p.u. (en el lado que sea, porque en p.u. es la misma): así su carga sale en el mismo porcentaje que da pandapower.

La impedancia base se calcula con la tensión del nudo `de` porque una línea une dos nudos de la misma tensión. Si alguna vez una línea une nudos de tensiones nominales distintas, el fichero está mal: un buen lector lo comprobaría y avisaría, en vez de elegir una de las dos en silencio.
</details>

## Etapa 2: la matriz de admitancias

Escribe `matriz_admitancias`. Las líneas entran con su modelo en π; los transformadores, con la toma. Un transformador con relación `t:1` en el lado `de` y admitancia serie `y` del lado `a` (capítulo 7) aporta:

- `y/t²` a la diagonal del nudo `de`;
- `y` a la diagonal del nudo `a`;
- `−y/t` a los dos elementos fuera de la diagonal.

Con `t = 1` es una rama normal. Las derivaciones suman su susceptancia a la diagonal de su nudo. La segunda prueba compara con la matriz que pandapower construye para un transformador con la toma en −2 y un condensador de 63 Mvar en N2.

<details class="ej" markdown="1">
<summary>Pista: por qué la matriz deja de ser simétrica… y por qué esta no</summary>

El modelo de la toma como relación ideal `t:1` seguida de la admitancia da una matriz **simétrica** mientras `t` sea real: los dos elementos fuera de la diagonal valen `−y/t`. Lo que rompe la simetría es un transformador **desfasador**, con `t` complejo: entonces uno vale `−y/t*` y el otro `−y/t`, y la potencia activa que pasa por él depende del desfase. Por eso es útil escribir la aportación de cada rama como cuatro números `(yde_de, yde_a, ya_de, ya_a)` en una función aparte: la usarás también en la etapa 5 para calcular las corrientes de cada extremo, y el día que añadas desfasadores solo tendrás que tocarla a ella.

Si tu matriz se separa de la de pandapower solo en las filas del transformador con toma, prueba a poner la toma en el otro lado: con `t` en el lado equivocado, esos elementos se separan unos puntos porcentuales, del orden de la toma.
</details>

## Etapa 3: Newton-Raphson

Escribe `newton_raphson` con el jacobiano analítico en coordenadas polares del capítulo 9. Los tipos de nudo y la reactiva especificada pueden llegar como argumentos (`tipo`, `q_esp`) porque la etapa 4 los cambia; si no llegan, se toman de la red. El arranque es plano: 1 p.u. y ángulo cero, salvo en los nudos con consigna de tensión. La prueba pide convergencia en cinco iteraciones como mucho y que el error de la tercera y la cuarta sea menor que una décima parte del cuadrado del anterior: la firma de la convergencia cuadrática.

<details class="ej" markdown="1">
<summary>Pista: el jacobiano en un bucle</summary>

El jacobiano tiene cuatro bloques, pero todos sus elementos salen de los mismos dos números por pareja de nudos: `c = Gik·cos θik + Bik·sin θik` y `s = Gik·sin θik − Bik·cos θik`. Fuera de la diagonal, ∂P/∂θ = `Vi·Vk·s`, ∂P/∂V = `Vi·c`, ∂Q/∂θ = `−Vi·Vk·c` y ∂Q/∂V = `Vi·s`. En la diagonal se usan las potencias ya calculadas. Un único bucle doble que recorra «filas de P y luego de Q» por «columnas de θ y luego de V» lo construye entero sin cuatro funciones casi iguales.

Si las pruebas de tensión pasan pero la de convergencia cuadrática no, el jacobiano está mal: converge, pero en línea recta. Compáralo con derivadas numéricas, como en el capítulo 9: la columna que no coincida te dice qué derivada revisar.
</details>

## Etapa 4: límites de reactiva

Escribe `resolver`, de momento sin los flujos. Tras cada solución, calcula la reactiva de cada generador PV (la inyectada en su nudo menos la que consuman las cargas de ese nudo). Si alguno se sale de `[qmin, qmax]`, conviértelo en PQ con la reactiva en el límite que haya pasado y repite. La prueba usa el caso del capítulo 9, con todas las cargas al 140 %: G3 tiene que pasar a PQ con 131,7 Mvar y su tensión caer a 1,0056 p.u.; y si su límite fuera de 200 Mvar, tiene que seguir siendo PV con 161,5.

<details class="ej" markdown="1">
<summary>Pista: la reactiva especificada de un generador que se ha quedado sin ella</summary>

Cuando un nudo PV pasa a PQ, su ecuación de reactiva entra en el jacobiano, y su `Q` especificada tiene que ser la **inyección total** del nudo: la reactiva del generador en su límite **más** la de las cargas del mismo nudo (que es negativa). En la red de referencia ningún generador tiene carga en su nudo y da igual, pero en una red con una central y un consumo propio en el mismo nudo, olvidar la carga deja al generador por encima de su límite sin que ninguna prueba lo vea.

Ojo también al bucle: un generador que se ha pasado a PQ no vuelve a comprobarse como PV. Las herramientas completas lo vuelven a pasar a PV si su tensión acaba por encima de la consigna con la reactiva en el límite máximo (o por debajo con el mínimo); es la primera ampliación de «Para ir más allá».
</details>

## Etapa 5: flujos y pérdidas

Completa `resolver` con los resultados en unidades físicas: la potencia de cada generador, las pérdidas totales (la suma de todas las inyecciones activas) y los flujos de cada rama. Para cada rama, con las tensiones complejas de sus dos extremos y sus cuatro admitancias, la corriente que entra por cada extremo es `Ide = yde_de·Vde + yde_a·Va` (y la simétrica), y la potencia, `S = V·I*`. Las pérdidas de la rama son la suma de las dos potencias activas que entran. Las pruebas comparan las seis líneas y el transformador T1 con `net.res_line` y `net.res_trafo` de pandapower.

<details class="ej" markdown="1">
<summary>Pista: por qué la potencia «que entra» por el extremo de llegada es negativa</summary>

Con el convenio de «potencia que entra en la rama por cada extremo», una línea que lleva 214 MW de N1 a N2 tiene `p_de` = 214,17 y `p_a` = −210,36: por el extremo de N2 la potencia **sale**. La suma, 3,80 MW, son las pérdidas de la línea. Es el convenio de pandapower (`p_from_mw`, `p_to_mw`) y el de casi todas las herramientas, y tiene la ventaja de que las pérdidas son una suma y no una resta con un signo que recordar.

La reactiva funciona igual, pero su «pérdida» puede ser negativa: una línea poco cargada genera más reactiva con su capacidad de la que consume en su reactancia. Mira L45 en tus resultados: lleva 10 MW y su reactiva es negativa en los dos extremos (−0,3 y −3,6 Mvar), es decir, **sale** por los dos: la línea genera unos 3,9 Mvar.
</details>

## Para ir más allá

- **Vuelta de PQ a PV.** Añade la comprobación de que un generador que pasó a PQ no tenga la tensión al otro lado de su consigna, y devuélvelo a PV si la tiene. Pruébalo con una red en la que un generador limitado esté junto a un condensador que se conecta.
- **Matrices dispersas.** Guarda `Y` como un diccionario de filas con solo los elementos distintos de cero y cambia la eliminación de Gauss por una que recorra solo esos elementos. Mide cómo crece el tiempo con una red sintética de 100, 1000 y 5000 nudos en malla (por ejemplo, una cuadrícula).
- **Cargas que dependen de la tensión.** Implementa el modelo ZIP del capítulo 7: la potencia especificada pasa a depender de `V`, y el jacobiano gana términos en la diagonal de N y L.
- **Un fichero de MATPOWER.** El formato `case` de MATPOWER es el estándar de facto de los casos de prueba académicos (pandapower los lee con `pandapower.converter`). Escribe un lector para un caso pequeño, como el de 9 nudos, y compara con pandapower.
- **Contingencias.** Envuelve `resolver` en un análisis N-1 como el del capítulo 10, abriendo cada rama de la lista en una copia de la red.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import cmath
import math


def leer(texto):
    red = {"base": 100.0, "nudos": [], "kv": {}, "ramas": [], "tipo": {}, "p": {}, "q": {},
           "v": {}, "pg": {}, "qmin": {}, "qmax": {}, "derivaciones": {}}
    for linea in texto.splitlines():
        campos = linea.split("#")[0].split()
        if not campos:
            continue
        clave, datos = campos[0], campos[1:]
        base = red["base"]
        if clave == "base":
            red["base"] = float(datos[0])
        elif clave == "nudo":
            red["nudos"].append(datos[0])
            red["kv"][datos[0]] = float(datos[1])
        elif clave == "linea":
            nombre, de, a = datos[:3]
            km, r, x, c, imax = map(float, datos[3:])
            zb = red["kv"][de] ** 2 / base
            ib = base / (math.sqrt(3) * red["kv"][de])                 # kA
            red["ramas"].append({"nombre": nombre, "de": de, "a": a, "t": 1.0,
                                 "z": complex(r, x) * km / zb,
                                 "b": 2 * math.pi * 50 * c * 1e-9 * km * zb, "imax": imax / ib})
        elif clave == "trafo":
            nombre, de, a = datos[:3]
            s, vk, vkr, toma = map(float, datos[3:])
            zk, rk = vk / 100 * base / s, vkr / 100 * base / s
            red["ramas"].append({"nombre": nombre, "de": de, "a": a, "t": 1 + toma / 100,
                                 "z": complex(rk, math.sqrt(zk**2 - rk**2)), "b": 0.0,
                                 "imax": s / base})
        elif clave == "generador":
            nudo, tipo = datos[:2]
            p, v, qmin, qmax = map(float, datos[2:])
            red["tipo"][nudo], red["pg"][nudo] = tipo, p / base
            red["p"][nudo] = red["p"].get(nudo, 0.0) + p / base
            red["v"][nudo] = v
            red["qmin"][nudo], red["qmax"][nudo] = qmin / base, qmax / base
        elif clave == "carga":
            nudo, p, q = datos[0], float(datos[1]), float(datos[2])
            red["p"][nudo] = red["p"].get(nudo, 0.0) - p / base
            red["q"][nudo] = red["q"].get(nudo, 0.0) - q / base
        elif clave == "derivacion":
            red["derivaciones"][datos[0]] = float(datos[1]) / base
        else:
            raise ValueError(f"línea desconocida: {linea!r}")
    return red


def admitancias_rama(rama):
    """(yde_de, yde_a, ya_de, ya_a): la toma t está en el nudo «de»."""
    y, t, b = 1 / rama["z"], rama["t"], rama["b"]
    return (y + 0.5j * b) / t**2, -y / t, -y / t, y + 0.5j * b


def matriz_admitancias(red):
    pos = {k: i for i, k in enumerate(red["nudos"])}
    Y = [[0j] * len(pos) for _ in pos]
    for rama in red["ramas"]:
        i, k = pos[rama["de"]], pos[rama["a"]]
        yii, yik, yki, ykk = admitancias_rama(rama)
        Y[i][i] += yii
        Y[i][k] += yik
        Y[k][i] += yki
        Y[k][k] += ykk
    for nudo, b in red["derivaciones"].items():
        Y[pos[nudo]][pos[nudo]] += 1j * b
    return Y


def potencias(Y, V, th):
    P, Q = [0.0] * len(V), [0.0] * len(V)
    for i in range(len(V)):
        for k in range(len(V)):
            if Y[i][k]:
                g, b, a = Y[i][k].real, Y[i][k].imag, th[i] - th[k]
                P[i] += V[i] * V[k] * (g * math.cos(a) + b * math.sin(a))
                Q[i] += V[i] * V[k] * (g * math.sin(a) - b * math.cos(a))
    return P, Q


def resolver_lineal(A, b):
    n = len(b)
    M = [fila[:] + [b[i]] for i, fila in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(c + 1, n):
            f = M[r][c] / M[c][c]
            if f:
                for k in range(c, n + 1):
                    M[r][k] -= f * M[c][k]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (M[r][n] - sum(M[r][k] * x[k] for k in range(r + 1, n))) / M[r][r]
    return x


def jacobiano(Y, V, th, P, Q, ang, mod):
    J = []
    for activa, filas in ((True, ang), (False, mod)):
        for i in filas:
            fila = []
            for es_angulo, columnas in ((True, ang), (False, mod)):
                for k in columnas:
                    g, b, a = Y[i][k].real, Y[i][k].imag, th[i] - th[k]
                    c, s = g * math.cos(a) + b * math.sin(a), g * math.sin(a) - b * math.cos(a)
                    if i == k:
                        gii, bii = Y[i][i].real, Y[i][i].imag
                        d = ((-Q[i] - bii * V[i] ** 2, P[i] / V[i] + gii * V[i]) if activa
                             else (P[i] - gii * V[i] ** 2, Q[i] / V[i] - bii * V[i]))
                    else:
                        d = ((V[i] * V[k] * s, V[i] * c) if activa
                             else (-V[i] * V[k] * c, V[i] * s))
                    fila.append(d[0] if es_angulo else d[1])
            J.append(fila)
    return J


def newton_raphson(red, Y, tipo=None, q_esp=None, tol=1e-8, max_iter=20):
    tipo = red["tipo"] if tipo is None else tipo
    q_esp = red["q"] if q_esp is None else q_esp
    nudos = red["nudos"]
    V = [red["v"].get(k, 1.0) for k in nudos]
    th = [0.0] * len(nudos)
    ang = [i for i, k in enumerate(nudos) if tipo.get(k) != "slack"]
    mod = [i for i, k in enumerate(nudos) if tipo.get(k) not in ("slack", "pv")]
    traza = []
    for _ in range(max_iter):
        P, Q = potencias(Y, V, th)
        f = ([red["p"].get(nudos[i], 0.0) - P[i] for i in ang]
             + [q_esp.get(nudos[i], 0.0) - Q[i] for i in mod])
        traza.append(max(abs(x) for x in f))
        if traza[-1] < tol:
            return V, th, traza
        dx = resolver_lineal(jacobiano(Y, V, th, P, Q, ang, mod), f)
        for j, i in enumerate(ang):
            th[i] += dx[j]
        for j, i in enumerate(mod):
            V[i] += dx[len(ang) + j]
    raise RuntimeError("Newton-Raphson no converge")


def flujos(red, V, th):
    pos = {k: i for i, k in enumerate(red["nudos"])}
    base, salida = red["base"], []
    for rama in red["ramas"]:
        i, k = pos[rama["de"]], pos[rama["a"]]
        vi, vk = cmath.rect(V[i], th[i]), cmath.rect(V[k], th[k])
        yii, yik, yki, ykk = admitancias_rama(rama)
        ii, ik = yii * vi + yik * vk, yki * vi + ykk * vk
        sde, sa = vi * ii.conjugate() * base, vk * ik.conjugate() * base
        salida.append({"nombre": rama["nombre"], "p_de": sde.real, "q_de": sde.imag,
                       "p_a": sa.real, "q_a": sa.imag, "perdidas": sde.real + sa.real,
                       "carga": max(abs(ii), abs(ik)) / rama["imax"] * 100})
    return salida


def resolver(red):
    Y = matriz_admitancias(red)
    tipo, q_esp = dict(red["tipo"]), dict(red["q"])
    while True:
        V, th, _ = newton_raphson(red, Y, tipo, q_esp)
        P, Q = potencias(Y, V, th)
        gen = {k: (Q[red["nudos"].index(k)] - red["q"].get(k, 0.0)) for k in red["tipo"]}
        fuera = [k for k, t in tipo.items() if t == "pv"
                 and not red["qmin"][k] - 1e-9 <= gen[k] <= red["qmax"][k] + 1e-9]
        if not fuera:
            break
        for k in fuera:
            tipo[k] = "pq"
            limite = red["qmax"][k] if gen[k] > red["qmax"][k] else red["qmin"][k]
            q_esp[k] = red["q"].get(k, 0.0) + limite
    base, pos = red["base"], {k: i for i, k in enumerate(red["nudos"])}
    return {"tipo": tipo,
            "v": {k: V[i] for k, i in pos.items()},
            "angulo": {k: math.degrees(th[i]) for k, i in pos.items()},
            "pgen": {k: (P[pos[k]] - red["p"][k] + red["pg"][k]) * base for k in red["tipo"]},
            "qgen": {k: gen[k] * base for k in red["tipo"]},
            "perdidas": sum(P) * base,
            "flujos": flujos(red, V, th)}


print(comprobar(leer, matriz_admitancias, newton_raphson, resolver))  # => todas las pruebas superadas
```

Con la red de referencia, los flujos que devuelve `resolver`:

```python
r = resolver(leer(RED))
for f in r["flujos"]:
    print(f"{f['nombre']}  {f['p_de']:7.1f} MW {f['q_de']:6.1f} Mvar  "
          f"pérdidas {f['perdidas']:.3f} MW  carga {f['carga']:.1f} %")
```

```text
L12    214.2 MW   82.9 Mvar  pérdidas 3.804 MW  carga 59.7 %
L13     93.0 MW   16.1 Mvar  pérdidas 0.866 MW  carga 24.8 %
L24     10.4 MW  -14.3 Mvar  pérdidas 0.015 MW  carga 4.8 %
L34    151.1 MW   61.2 Mvar  pérdidas 1.331 MW  carga 43.2 %
L35     90.7 MW   32.7 Mvar  pérdidas 0.834 MW  carga 26.2 %
L45     10.1 MW   -0.3 Mvar  pérdidas 0.004 MW  carga 2.9 %
T1   -307.2 MW  -99.0 Mvar  pérdidas 0.598 MW  carga 63.1 %
T3   -149.7 MW  -72.3 Mvar  pérdidas 0.331 MW  carga 66.4 %
```

![Unifilar de la red de referencia con los resultados del programa. Junto a cada nudo de 220 kV, su tensión: N1 1,023 p.u., N2 0,970, N3 1,001, N4 0,974 y N5 0,973. Junto a cada línea, la potencia activa que entra por su origen y su carga: L12 214,2 MW y 59,7 %, de N1 a N2; L13 93,0 MW y 24,8 %, de N1 a N3; L24 10,4 MW y 4,8 %, de N2 a N4; L34 151,1 MW y 43,2 %, de N3 a N4; L35 90,7 MW y 26,2 %, de N3 a N5; L45 10,1 MW y 2,9 %, de N4 a N5. Las flechas indican el sentido de la potencia activa. N2, el nudo de tensión más baja, y L12, la línea más cargada, están resaltados.](figures/12-results-network.svg "Los resultados del proyecto sobre la red: L12 lleva casi la mitad de la potencia de G1")

Detalles que merece la pena mirar:

- **Todo en p.u. desde la lectura.** `leer` es el único sitio del programa que conoce kilovoltios, megavatios y ohmios; `resolver` vuelve a unidades físicas al final. Un error de base queda así encerrado en una función de veinte líneas que las pruebas de la etapa 1 comprueban número a número.
- **`admitancias_rama` se usa dos veces.** La matriz de admitancias y los flujos de las ramas salen de las mismas cuatro admitancias. Si un modelo de rama está mal, lo está en los dos sitios a la vez y las tensiones no cuadran con pandapower: el error no puede esconderse en los flujos.
- **Los transformadores salen con potencia negativa** porque el fichero los da de alta (`N1`) a baja (`G1`) y la potencia va de G1 a N1: entra por el extremo `a`. La carga del 63,1 % de T1 es la de pandapower, porque `imax` de un transformador es su potencia nominal en p.u.
- **La generación del nudo de referencia** sale de su potencia calculada menos la de las cargas del nudo: `P[i] − p[i] + pg[i]`. Para un generador PV devuelve exactamente su consigna, 150 MW salvo el redondeo de la coma flotante.
- **La tolerancia del límite de reactiva** (`1e-9` en la comparación) evita que un generador que acaba justo en su límite, por redondeo, se dé por fuera en la vuelta siguiente y el bucle no termine.
- **Lo que no hace**: no comprueba que la red esté conectada (un nudo aislado da un jacobiano singular y un `ZeroDivisionError` poco explicativo), no tiene modelo de desfasadores ni de cargas dependientes de la tensión, y factoriza una matriz densa en cada iteración. Para la red de referencia sobra; para una red real, cada una de esas cosas es una ampliación de «Para ir más allá».
</details>
