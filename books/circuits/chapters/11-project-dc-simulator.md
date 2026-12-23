# Proyecto: tu propio simulador de continua

Llevas dos capítulos resolviendo circuitos a mano y comprobándolos con ngspice. Ahora vas a construir la pieza que hay dentro de ngspice para el análisis `op`: un **simulador de continua** en Python que lee una netlist con resistencias, fuentes de tensión y fuentes de corriente, monta el sistema de ecuaciones con el **análisis nodal modificado** (MNA), lo resuelve con **eliminación gaussiana con pivoteo** y devuelve las tensiones de nodo, las corrientes y la potencia de cada elemento. Al terminar entenderás qué significa el mensaje `singular matrix` de SPICE y por qué la suma de todas las potencias de un circuito da exactamente cero.

Repasa antes el capítulo 9 (análisis nodal, el patrón de «estampar» cada resistencia en la matriz, la idea del MNA y la eliminación gaussiana), el capítulo 10 (fuentes de corriente) y la notación de netlist del capítulo 5. El capítulo 17 ampliará este simulador con condensadores y bobinas, y el 28 con alterna.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Puedes preguntar dudas de conceptos con el botón de cada sección, pero escribe tú el código. Solo necesitas la biblioteca estándar.

## Qué vas a construir

Cuatro funciones públicas:

```py
r = simular("""circuito de la mesa del capítulo 9
V1 p9 0 9
V2 p3 0 3
R1 p9 A 1k
R2 A 0 1k
R3 A B 2.2k
R4 B p3 1k      ; los comentarios van tras un punto y coma
R5 B 0 1k
.end
""")
print(r.tensiones["a"], r.tensiones["b"])   # ≈ 4.03125 1.96875
print(r.corrientes["V1"])                   # ≈ -0.00496875  (convenio de SPICE)
print(r.potencias["R1"])                    # ≈ 0.0246885
print(sum(r.potencias.values()))            # 0.0 (o algo del orden de 1e-17)
```

- `valor(texto) -> float`: convierte un valor de SPICE en número. Admite enteros, decimales y notación científica (`10`, `2.2`, `.5`, `1e3`), un prefijo opcional sin distinguir mayúsculas (`t g meg k m u n p f`, y también `µ`) y letras de unidad detrás, que se ignoran (`10uF`, `4.7kohm`). **Ojo**: como en SPICE, `m` y `M` son mili; mega es `meg`. Si no lo entiende, lanza `ValueError`.
- `leer_netlist(texto) -> list[Elemento]`: la primera línea es el **título** y se ignora; las líneas vacías y las que empiezan por `*` también; lo que va detrás de `;` es un comentario; `.end` termina la lectura. Cada elemento es `nombre nodo1 nodo2 valor`, con la primera letra del nombre `R`, `V` o `I`. Los nombres de los elementos se guardan en mayúsculas y los de los nodos en minúsculas (SPICE no distingue), y `0` y `gnd` son la masa, que se guarda como `"0"`. `Elemento` tiene los atributos `nombre`, `tipo` (`"R"`, `"V"` o `"I"`), `n1`, `n2` y `valor`. Errores con `ValueError` y el número de línea: tipo desconocido, número de campos incorrecto, nombre repetido, resistencia no positiva.
- `resolver(A, b) -> list[float]`: eliminación gaussiana con pivoteo parcial; si la matriz es singular, `ValueError`.
- `simular(texto) -> Resultado`, con tres diccionarios: `tensiones` (cada nodo, incluido `"0"`), `corrientes` (cada elemento: la que lo atraviesa de `n1` a `n2`) y `potencias` (cada elemento: la que **absorbe**, `(V(n1) − V(n2))·I`; negativa si la entrega). Antes de resolver, comprueba el circuito y lanza `ValueError` con un mensaje claro si hay **nodos sin camino de continua a masa** o un **lazo de fuentes de tensión**.

Los convenios de signo son los de SPICE, para que puedas comparar con ngspice: `V1 a b 9` significa `V(a) − V(b) = 9`, y su corriente es la que entra por `a` (por eso una pila que da energía tiene corriente negativa, como `i(V1)` en ngspice); `I1 a b 1m` hace pasar 1 mA **a través de la fuente** de `a` a `b`, es decir, saca corriente del nodo `a` y la mete en el `b`.

## Las pruebas

Cópialas a tu archivo y llama a `comprobar(valor, leer_netlist, resolver, simular)` cuando creas que tienes una etapa terminada. Las etapas van en orden: hasta que no tengas una función, pasa una cualquiera en su lugar y las pruebas fallarán al llegar a ella. Los valores del circuito de la etapa 5 salen de la simulación con ngspice que hay justo después.

```python
def comprobar(valor, leer_netlist, resolver, simular):
    def cerca(a, b, rel=1e-9, abs_=1e-12):
        return abs(a - b) <= max(rel * abs(b), abs_)

    def falla(funcion, *args, contiene=""):
        try:
            funcion(*args)
        except ValueError as e:
            return contiene.lower() in str(e).lower()
        return False

    # Etapa 1: valores y netlist
    assert valor("10") == 10 and valor("2.2k") == 2200 and valor(".5") == 0.5
    assert valor("1e3") == 1000 and cerca(valor("47u"), 47e-6) and cerca(valor("10uF"), 1e-5)
    assert valor("1meg") == 1e6 and valor("1MEG") == 1e6 and valor("4.7kohm") == 4700
    assert cerca(valor("1M"), 1e-3) and cerca(valor("3m"), 3e-3) and cerca(valor("100p"), 1e-10)
    assert falla(valor, "k10") and falla(valor, "")
    els = leer_netlist("título que se ignora\n* comentario\n\nr1 A gnd 1k ; carga\nV1 a 0 5\n.end\nR9 x y 1")
    assert [(e.nombre, e.tipo, e.n1, e.n2, e.valor) for e in els] == [
        ("R1", "R", "a", "0", 1000.0), ("V1", "V", "a", "0", 5.0)]
    assert falla(leer_netlist, "t\nR1 a 0 1k\nC1 a 0 1u", contiene="línea 3")
    assert falla(leer_netlist, "t\nR1 a 0", contiene="línea 2")
    assert falla(leer_netlist, "t\nR1 a 0 1k\nr1 b 0 2k", contiene="repetido")
    assert falla(leer_netlist, "t\nR1 a 0 0", contiene="línea 2")

    # Etapa 2: resistencias y fuentes de corriente
    r = simular("t\nI1 0 a 1m\nR1 a 0 1k\nR2 a b 1k\nR3 b 0 1k")
    assert cerca(r.tensiones["a"], 2 / 3) and cerca(r.tensiones["b"], 1 / 3)
    assert r.tensiones["0"] == 0
    r = simular("t\nI1 a 0 2m\nR1 a 0 500")       # saca 2 mA del nodo a
    assert cerca(r.tensiones["a"], -1.0)

    # Etapa 3: fuentes de tensión con MNA
    r = simular("divisor\nV1 1 0 9\nR1 1 2 10k\nR2 2 0 4.7k")
    assert cerca(r.tensiones["2"], 9 * 4.7 / 14.7)
    assert cerca(r.corrientes["V1"], -9 / 14.7e3)
    r = simular("mesa\nV1 p9 0 9\nV2 p3 0 3\nR1 p9 A 1k\nR2 A 0 1k\n"
                "R3 A B 2.2k\nR4 B p3 1k\nR5 B 0 1k")
    assert cerca(r.tensiones["a"], 129 / 32) and cerca(r.tensiones["b"], 63 / 32)
    assert cerca(r.corrientes["V2"], -33 / 32000)
    r = simular("supernodo\nV1 p 0 9\nR1 p a 1k\nR3 a 0 1k\nVf b a 1.5\nR2 b 0 2.2k")
    assert cerca(r.tensiones["a"], 61 / 18) and cerca(r.tensiones["b"], 88 / 18)
    assert cerca(r.corrientes["VF"], -88 / 18 / 2200)

    # Etapa 4: el resolvedor con pivoteo
    assert resolver([[0.0, 1.0], [1.0, 0.0]], [2.0, 3.0]) == [3.0, 2.0]
    x = resolver([[1e-20, 1.0], [1.0, 1.0]], [1.0, 2.0])
    assert cerca(x[0], 1.0) and cerca(x[1], 1.0)
    assert falla(resolver, [[1.0, 2.0], [2.0, 4.0]], [1.0, 2.0], contiene="singular")
    r = simular("rangos\nV1 a 0 1\nR1 a b 1m\nR2 b 0 1G")
    assert cerca(r.tensiones["b"], 1.0) and cerca(r.corrientes["R2"], 1e-9, rel=1e-6)

    # Etapa 5: corrientes, potencias y Tellegen (valores de ngspice)
    r = simular("circuito de prueba\nV1 alim 0 12\nR1 alim a 1k\nR2 a 0 2.2k\n"
                "R3 alim b 2.2k\nR4 b 0 1k\nR5 a b 4.7k\nI1 0 b 1m\nV2 c a 1.5\nR6 c 0 3.3k")
    for nodo, v in (("a", 6.365367), ("b", 4.683515), ("c", 7.865367)):
        assert cerca(r.tensiones[nodo], v, rel=1e-6)
    assert cerca(r.corrientes["V1"], -8.96031e-3, rel=1e-5)
    assert cerca(r.corrientes["V2"], -2.38344e-3, rel=1e-5)
    assert cerca(r.corrientes["I1"], 1e-3) and cerca(r.potencias["I1"], -4.683515e-3, rel=1e-6)
    assert cerca(r.corrientes["R5"], (6.365367 - 4.683515) / 4700, rel=1e-5)
    assert cerca(r.potencias["V1"], -12 * 8.96031e-3, rel=1e-5)
    assert all(p > 0 for nombre, p in r.potencias.items() if nombre.startswith("R"))
    assert abs(sum(r.potencias.values())) < 1e-12
    assert set(r.corrientes) == set(r.potencias) == {"V1", "R1", "R2", "R3", "R4",
                                                     "R5", "I1", "V2", "R6"}

    # Etapa 6: errores claros
    assert falla(simular, "t\nV1 1 0 9\nR1 1 0 1k\nR2 a b 1k", contiene="a, b")
    assert falla(simular, "t\nV1 1 0 9\nR1 1 0 1k\nI1 0 x 1m", contiene="x")
    assert falla(simular, "t\nV1 1 0 9\nV2 1 0 5\nR1 1 0 1k", contiene="lazo")
    assert falla(simular, "t\nV1 a b 1\nV2 b c 1\nV3 c a 1\nR1 a 0 1", contiene="V3")
    assert falla(simular, "t\nV1 1 0 9\nR1 1 0 1k\nV2 a b 0\nR2 a b 1k", contiene="masa")
    return "todas las pruebas superadas"
```

La simulación de referencia para la etapa 5: un puente alimentado a 12 V, con una fuente de corriente que inyecta 1 mA en `b` y una pila de 1,5 V flotante entre `a` y `c`.

```spice
circuito de prueba
V1 alim 0 12
R1 alim a 1k
R2 a 0 2.2k
R3 alim b 2.2k
R4 b 0 1k
R5 a b 4.7k
I1 0 b 1m
V2 c a 1.5
R6 c 0 3.3k
.control
op
print v(a)  $ => 6,365367 V ±0,01 %
print v(b)  $ => 4,683515 V ±0,01 %
print v(c)  $ => 7,865367 V ±0,01 %
print i(V1)  $ => -8,96031 mA ±0,01 %
print i(V2)  $ => -2,38344 mA ±0,01 %
.endc
.end
```

## Etapa 1: leer valores y netlists

Empieza por `valor`. Una expresión regular con tres grupos resuelve casi todo: el número (con signo, decimales y exponente opcionales), el prefijo y el resto de letras, que se descartan. Después, `leer_netlist`: recorre las líneas desde la segunda (la primera es el título), limpia comentarios, para en `.end` y convierte cada línea en un `Elemento`. Una `dataclass` congelada viene muy bien para `Elemento`.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>1meg</code> y <code>1m</code> se confunden?</summary>

Si tu expresión regular prueba los prefijos en el orden `m|meg`, con `1meg` encontrará `m` primero, y el resto (`eg`) lo tragará el grupo de «letras de unidad»: te saldrá 0,001 en lugar de un millón. Pon `meg` antes que las letras sueltas en la alternativa. Es el mismo problema que tiene SPICE, y por eso su convenio es raro: históricamente las netlists se escribían en mayúsculas, así que no se podía distinguir `M` de `m` y se reservó `MEG` para mega.
</details>

<details class="ej" markdown="1">
<summary>Pista: ¿por qué la primera línea se ignora siempre?</summary>

Porque en SPICE la primera línea es el título, sea lo que sea. Si alguien escribe un componente en la primera línea, ngspice lo toma como título y no lo simula: es un error clásico. Reproducir ese comportamiento hace que las mismas netlists funcionen igual en tu simulador y en ngspice. Las pruebas lo comprueban: el título del ejemplo no es un elemento válido y no debe dar error.
</details>

## Etapa 2: resistencias y fuentes de corriente

Sin fuentes de tensión, el sistema es el del capítulo 9: una incógnita por nodo (salvo la masa), una fila por nodo. Asigna a cada nodo distinto de `"0"` un índice de fila, crea una matriz de ceros y **estampa** cada elemento:

- Una resistencia entre los nodos `a` y `b` suma `G = 1/R` en `[a][a]` y `[b][b]` y resta `G` en `[a][b]` y `[b][a]`. Si uno de los dos es la masa, sus términos simplemente no se escriben.
- Una fuente de corriente `I a b` solo toca el vector de la derecha: resta su valor en la fila de `a` (sale de `a`) y lo suma en la fila de `b`.

<details class="ej" markdown="1">
<summary>Pista: ¿cómo evito un <code>if</code> por cada combinación de masa?</summary>

Haz que el índice de la masa sea `None` (por ejemplo, con `indice.get(nodo)` sobre un diccionario que no tiene `"0"`) y escribe una función auxiliar `sumar(fila, columna, valor)` que no haga nada si alguno de los dos índices es `None`. Así, el estampado de una resistencia son cuatro llamadas siempre iguales. Es exactamente lo que hacen los simuladores reales: cada tipo de componente sabe estamparse en la matriz mirando solo sus nodos, y el bucle principal no conoce los detalles.
</details>

## Etapa 3: fuentes de tensión con MNA

Cada fuente de tensión añade una incógnita, su corriente, y una ecuación, la de su tensión. Si hay `n` nodos y `m` fuentes, la matriz es de `(n + m) × (n + m)`. Para la fuente número `k`, entre `a` (positivo) y `b`, con fila extra `n + k`:

```text
 columna n+k:  +1 en la fila de a, −1 en la fila de b   (su corriente en la KCL)
 fila n+k:     +1 en la columna de a, −1 en la de b     (V(a) − V(b) = valor)
 derecha:       valor en la fila n+k
```

La corriente de la fuente es la que entra por `a` y recorre la fuente hasta `b`: en la KCL del nodo `a` (corrientes que salen) aparece con `+1`, y en la de `b` con `−1`. Las incógnitas extra del vector solución son directamente las corrientes de las fuentes.

<details class="ej" markdown="1">
<summary>Pista: el resultado sale con el signo cambiado</summary>

Comprueba el convenio con el divisor de las pruebas: la pila da corriente al circuito, así que la corriente sale por su positivo hacia la resistencia y, según el convenio de SPICE (corriente que entra por el positivo), tiene que ser **negativa**. Si te sale positiva, has puesto los `+1` y `−1` de la columna al revés. La fila de la ecuación de tensión y la columna de la corriente son la misma pareja de números (la submatriz es simétrica), así que basta con estampar los dos a la vez con las mismas cuatro llamadas a `sumar`.
</details>

## Etapa 4: eliminación gaussiana con pivoteo

La versión del capítulo 9 usaba fracciones exactas y elegía el primer pivote distinto de cero. Con flotantes hace falta algo mejor, por dos razones que las pruebas comprueban:

1. En MNA, la fila de cada fuente de tensión tiene un **cero en la diagonal** (la incógnita de la fila es una corriente, y su ecuación no la contiene). Sin intercambiar filas, dividirías entre cero.
2. Un pivote diminuto pero distinto de cero (el `1e-20` de la prueba) amplifica los errores de redondeo hasta destrozar el resultado. El **pivoteo parcial** escoge en cada columna la fila con el coeficiente de **mayor valor absoluto** y la sube a la diagonal.

Para detectar una matriz singular con flotantes no sirve comparar con cero exacto: después de restar filas, un coeficiente que debería ser cero puede quedar en `1e-17`. Compara el pivote con una tolerancia relativa al tamaño de los coeficientes de la matriz.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué falla el ejemplo <code>[[1e-20, 1], [1, 1]]</code> sin pivoteo?</summary>

Sin pivoteo, el primer paso resta a la fila 2 la fila 1 multiplicada por `1/1e-20 = 1e20`. El coeficiente de la segunda fila pasa a ser `1 − 1e20`, que en coma flotante es exactamente `−1e20`: el `1` se ha perdido (un `float` tiene unas 16 cifras significativas; *Cómo funciona un ordenador*, capítulo 3). Al sustituir hacia atrás, `x[1]` sale bien, pero `x[0] = (1 − x[1])/1e-20` divide un error de redondeo entre un número diminuto: sale 0 en lugar de 1. Con pivoteo, la fila `[1, 1]` sube primero, el factor es `1e-20` y no se pierde nada.
</details>

## Etapa 5: corrientes, potencias y Tellegen

Con las tensiones de nodo, la corriente de cada elemento de `n1` a `n2` es: `(V(n1) − V(n2))/R` en una resistencia, su valor en una fuente de corriente y la incógnita correspondiente en una fuente de tensión. La potencia absorbida es `(V(n1) − V(n2))·I` para todos: es el **convenio de signos pasivo**, y con él las resistencias salen siempre positivas y las fuentes que entregan energía, negativas.

La suma de todas las potencias tiene que ser **cero**: la energía que entregan las fuentes es la que disipan las resistencias. Es el **teorema de Tellegen**, y es más profundo que la conservación de la energía: se deduce solo de las leyes de Kirchhoff, sin saber nada de los componentes. Las tensiones de rama salen de diferencias de tensiones de nodo (KVL) y las corrientes cumplen KCL en cada nodo; con eso, la suma de `V·I` sobre todas las ramas se reordena en una suma, nodo a nodo, de tensión por corrientes que salen, y cada una de esas sumas de corrientes es cero.

<details class="ej" markdown="1">
<summary>Pista: la suma no da cero exacto</summary>

Con flotantes, la suma de potencias saldrá del orden de `1e-17` o `1e-18`, no cero: son redondeos. Por eso la prueba usa `abs(...) < 1e-12`. Si te sale algo del orden de milivatios, hay un error de signo: lo típico es haber calculado la potencia de la fuente de tensión con su corriente cambiada de signo, o la de la fuente de corriente con las tensiones al revés. Imprime la potencia de cada elemento: las resistencias deben ser todas positivas.
</details>

## Etapa 6: errores claros

Una matriz singular es un mensaje inútil para quien ha escrito la netlist. Antes de montar la matriz, busca las dos causas típicas y explícalas:

1. **Nodos sin camino de continua a masa**: agrupa los nodos que están unidos por resistencias o fuentes de tensión (las de corriente **no** cuentan: imponen una corriente, no fijan ninguna tensión). Cualquier nodo que no quede en el grupo de la masa está flotando; lista sus nombres en el mensaje.
2. **Lazo de fuentes de tensión**: dos fuentes en paralelo o tres en triángulo imponen tensiones que, o se contradicen, o sobran (KVL dice que la tercera es redundante). Si al ir uniendo los nodos de las fuentes de tensión una de ellas une dos nodos que **ya estaban unidos por otras fuentes**, ha cerrado un lazo: nómbrala en el mensaje.

La estructura de datos ideal para «agrupar nodos y preguntar si dos están en el mismo grupo» es la **unión de conjuntos disjuntos** (*union-find*): cada nodo apunta a un «padre» y el representante del grupo es el que se apunta a sí mismo.

<details class="ej" markdown="1">
<summary>Pista: ¿qué hace ngspice con un nodo flotante?</summary>

ngspice detecta la matriz singular, pero en lugar de rendirse prueba trucos para encontrar *alguna* solución: añade una conductancia diminuta (`gmin`, 10⁻¹² S por defecto) de cada nodo a masa, sube las fuentes poco a poco y, si todo falla, simula un transitorio hasta que el circuito se asienta. Con el nodo `a` flotante del ejemplo de la etapa 6, la salida real de ngspice 47 (recortada) es:

```text
Warning: singular matrix:  check node a
Note: Starting dynamic gmin stepping
Warning: Dynamic gmin stepping failed
Note: Starting true gmin stepping
Warning: True gmin stepping failed
Note: Starting source stepping
Warning: source stepping failed
Note: Transient op started
Note: Transient op finished successfully
v(a) = 0.000000e+00
```

Al final da `v(a) = 0`, un valor que el circuito no determina: la conductancia ficticia lo ha decidido. Es útil en circuitos grandes con problemas de convergencia, pero en uno pequeño es mejor un error claro. Con el lazo de dos fuentes en paralelo de 9 V y 5 V, en cambio, ngspice no consigue nada y termina con `Error: The operating point could not be simulated successfully`.
</details>

## Para ir más allá

- **Análisis `.dc`**: barre el valor de una fuente y devuelve una tabla de tensiones de un nodo. Úsalo para dibujar (en texto) la tensión de salida de un divisor con carga frente a la carga.
- **Thévenin automático**: dado un par de nodos, calcula `Vth` con el circuito abierto y `Rth` inyectando 1 A con una fuente de corriente y con las demás fuentes apagadas (V → 0, I → 0). Compáralo con `tf` de ngspice (capítulo 10).
- **Fuentes dependientes**: SPICE tiene fuentes controladas (`E`, `G`, `F`, `H`), como una fuente de tensión cuyo valor es 100 veces la tensión entre otros dos nodos. Se estampan con términos fuera de la diagonal y son la base de los modelos de amplificadores del libro previsto *Electrónica analógica*.
- **Fracciones exactas**: haz que `simular` acepte un parámetro para usar `Fraction` en lugar de `float`; con resistencias y fuentes con valores decimales exactos, la suma de potencias dará cero de verdad.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import re
from dataclasses import dataclass

PREFIJOS = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3,
            "u": 1e-6, "µ": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
NUMERO = re.compile(r"([-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(meg|[tgkmuµnpf])?[a-zµ]*",
                    re.IGNORECASE)


def valor(texto):
    m = NUMERO.fullmatch(texto.strip())
    if m is None:
        raise ValueError(f"valor ilegible: {texto!r}")
    numero, prefijo = m.groups()
    return float(numero) * PREFIJOS.get((prefijo or "").lower(), 1.0)


@dataclass(frozen=True)
class Elemento:
    nombre: str
    tipo: str
    n1: str
    n2: str
    valor: float


def nodo(nombre):
    nombre = nombre.lower()
    return "0" if nombre in ("0", "gnd") else nombre


def leer_netlist(texto):
    elementos, vistos = [], set()
    for num, linea in enumerate(texto.splitlines()[1:], start=2):
        linea = linea.split(";")[0].strip()
        if not linea or linea.startswith("*"):
            continue
        if linea.lower() == ".end":
            break
        partes = linea.split()
        tipo = partes[0][0].upper()
        if tipo not in "RVI" or len(partes) != 4:
            raise ValueError(f"línea {num}: no entiendo {linea!r}")
        nombre = partes[0].upper()
        if nombre in vistos:
            raise ValueError(f"línea {num}: {nombre} repetido")
        vistos.add(nombre)
        v = valor(partes[3])
        if tipo == "R" and v <= 0:
            raise ValueError(f"línea {num}: la resistencia {nombre} debe ser positiva")
        elementos.append(Elemento(nombre, tipo, nodo(partes[1]), nodo(partes[2]), v))
    return elementos


def resolver(A, b, eps=1e-12):
    n = len(A)
    M = [list(fila) + [bi] for fila, bi in zip(A, b)]
    escala = max((abs(x) for fila in A for x in fila), default=1.0) or 1.0
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(M[i][k]))
        if abs(M[p][k]) <= eps * escala:
            raise ValueError("matriz singular: el sistema no tiene solución única")
        M[k], M[p] = M[p], M[k]
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            if f:
                for j in range(k, n + 1):
                    M[i][j] -= f * M[k][j]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


class Conjuntos:
    """Unión de conjuntos disjuntos (union-find) con compresión de caminos."""

    def __init__(self):
        self.padre = {}

    def raiz(self, x):
        self.padre.setdefault(x, x)
        while self.padre[x] != x:
            self.padre[x] = self.padre[self.padre[x]]
            x = self.padre[x]
        return x

    def unir(self, a, b):
        ra, rb = self.raiz(a), self.raiz(b)
        if ra == rb:
            return False
        self.padre[ra] = rb
        return True


def revisar(elementos):
    fuentes = Conjuntos()
    for e in elementos:
        if e.tipo == "V" and not fuentes.unir(e.n1, e.n2):
            raise ValueError(f"lazo de fuentes de tensión cerrado por {e.nombre}")
    caminos = Conjuntos()
    caminos.raiz("0")
    for e in elementos:
        caminos.raiz(e.n1)
        caminos.raiz(e.n2)
        if e.tipo != "I":
            caminos.unir(e.n1, e.n2)
    flotantes = sorted(n for n in caminos.padre if caminos.raiz(n) != caminos.raiz("0"))
    if flotantes:
        raise ValueError(f"nodos sin camino de continua a masa: {', '.join(flotantes)}")


@dataclass
class Resultado:
    tensiones: dict
    corrientes: dict
    potencias: dict


def simular(texto):
    elementos = leer_netlist(texto)
    revisar(elementos)
    nodos = sorted({n for e in elementos for n in (e.n1, e.n2)} - {"0"})
    indice = {n: i for i, n in enumerate(nodos)}
    fuentes = [e for e in elementos if e.tipo == "V"]
    n = len(nodos) + len(fuentes)
    A = [[0.0] * n for _ in range(n)]
    b = [0.0] * n

    def sumar(fila, col, v):
        if fila is not None and col is not None:
            A[fila][col] += v

    for e in elementos:
        a, c = indice.get(e.n1), indice.get(e.n2)
        if e.tipo == "R":
            g = 1 / e.valor
            sumar(a, a, g); sumar(c, c, g); sumar(a, c, -g); sumar(c, a, -g)
        elif e.tipo == "I":
            if a is not None:
                b[a] -= e.valor
            if c is not None:
                b[c] += e.valor
    for k, e in enumerate(fuentes):
        fila = len(nodos) + k
        a, c = indice.get(e.n1), indice.get(e.n2)
        sumar(a, fila, 1); sumar(fila, a, 1)
        sumar(c, fila, -1); sumar(fila, c, -1)
        b[fila] = e.valor
    x = resolver(A, b)

    tensiones = {"0": 0.0} | {nd: x[i] for nd, i in indice.items()}
    corriente_fuente = {e.nombre: x[len(nodos) + k] for k, e in enumerate(fuentes)}
    corrientes, potencias = {}, {}
    for e in elementos:
        v = tensiones[e.n1] - tensiones[e.n2]
        if e.tipo == "R":
            i = v / e.valor
        elif e.tipo == "I":
            i = e.valor
        else:
            i = corriente_fuente[e.nombre]
        corrientes[e.nombre] = i
        potencias[e.nombre] = v * i
    return Resultado(tensiones, corrientes, potencias)


print(comprobar(valor, leer_netlist, resolver, simular))  # => todas las pruebas superadas
```

Y el ejemplo de «Qué vas a construir», con los números redondeados:

```python
r = simular("mesa\nV1 p9 0 9\nV2 p3 0 3\nR1 p9 A 1k\nR2 A 0 1k\n"
            "R3 A B 2.2k\nR4 B p3 1k ; comentario\nR5 B 0 1k\n.end")
print(round(r.tensiones["a"], 6), round(r.tensiones["b"], 6))  # => 4.03125 1.96875
print(round(r.corrientes["V1"] * 1000, 5), round(r.potencias["R1"] * 1000, 4))  # => -4.96875 24.6885
print(abs(sum(r.potencias.values())) < 1e-15)  # => True
```

Detalles que merece la pena mirar:

- **El estampado es local.** Cada elemento escribe en la matriz mirando solo sus dos nodos, y `sumar` se traga los índices de la masa. Añadir un componente nuevo (las fuentes dependientes, o los condensadores del capítulo 17) es añadir una rama al bucle, sin tocar el resto. Así está organizado SPICE por dentro: cada modelo de dispositivo tiene su función de «carga» en la matriz.
- **El orden de las incógnitas.** Primero los nodos (ordenados por nombre, para que el resultado no dependa del orden de la netlist) y después las corrientes de las fuentes. Esas filas del final tienen ceros en la diagonal, y por eso el pivoteo no es un lujo en MNA: sin él, `resolver` dividiría entre cero en cuanto hubiera una fuente de tensión.
- **La tolerancia de `resolver` es relativa.** Un umbral absoluto como `1e-12` fallaría con circuitos de megaohmios (conductancias de `1e-6` cuyos pivotes legítimos pueden ser pequeños) o dejaría pasar matrices singulares con conductancias grandes. Escalarlo con el mayor coeficiente de la matriz es una solución sencilla; los simuladores reales usan criterios más finos.
- **`revisar` antes de resolver.** La comprobación de lazos de fuentes usa un *union-find* solo con fuentes de tensión; la de nodos flotantes, otro con resistencias y fuentes de tensión. Con elementos de valores razonables, esas dos son las únicas causas de matriz singular en un circuito de R, V e I, así que el `ValueError` de `resolver` queda como red de seguridad.
- **Tellegen como prueba.** Comprobar que la suma de potencias es cero no demuestra que el resultado sea correcto (un circuito mal leído también cumple Kirchhoff), pero detecta casi cualquier error de signo en el estampado o en el cálculo de corrientes. Es un buen invariante para cualquier simulador.
- **El coste.** La eliminación gaussiana hace del orden de `n³/3` operaciones: con 10 nodos, unas 300; con 10.000, más de 300.000 millones. Las matrices de circuitos reales están casi vacías (cada nodo toca a unos pocos), y SPICE usa una eliminación para matrices dispersas (*sparse*) que solo opera con los coeficientes distintos de cero. Para los circuitos de este libro, la versión densa sobra.
</details>
