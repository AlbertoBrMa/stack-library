# Proyecto: un simulador de transitorios

En el capítulo 11 escribiste un simulador de continua: lee una netlist, monta el sistema del análisis nodal modificado (MNA) y lo resuelve. Sabe de resistencias y fuentes, pero no del tiempo. En este proyecto le vas a enseñar condensadores y bobinas, y con ellos podrá dibujar la carga de un RC (capítulo 14) y la oscilación de un RLC (capítulo 16) paso a paso, como hace ngspice con `.tran`.

La idea central: en cada instante, un condensador o una bobina equivalen a **una resistencia y una fuente de corriente**, su *modelo compañero*, y el circuito vuelve a ser de continua. Escribirás dos formas de hacerlo, **Euler implícito** y el **trapezoidal**, y verás por qué la primera se come las oscilaciones y la segunda, a veces, se las inventa. Repasa los capítulos 11 (MNA), 14 (el RC) y 16 (el RLC subamortiguado).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Cada etapa tiene pistas plegadas: ábrelas solo si te atascas más de 15 minutos. La solución completa está al final, también plegada. Escribe tú el código. Si no terminaste el capítulo 11, la solución trae al principio, compactas, las piezas que hacen falta de él (números con prefijo y eliminación gaussiana con pivoteo): cópialas.

## Qué vas a construir

Una función que simula una netlist en el tiempo y devuelve los vectores de resultados con los mismos nombres que usa ngspice:

```py
rlc = """RLC libre: C cargado a 1 V que se descarga por R y L
C1 c 0 1u IC=1
R1 c m 1
L1 m 0 1m IC=0
"""
res = simular(rlc, t_fin=2e-3, h=1e-6, metodo="trap")
print(res["t"][:3])         # [0.0, 1e-06, 2e-06]
print(res["v(c)"][1000])    # 0.5964...  (a t = 1 ms; ngspice da 0,5960)
print(res["i(L1)"][1000])   # 0.003816...

h = elegir_paso(rlc, 2e-3, "v(c)", tol=1e-2, metodo="trap")
print(h)                    # 1.25e-06
```

- La netlist es la del capítulo 11 con tres novedades: condensadores `C` y bobinas `L`, con condición inicial opcional `IC=` (0 si no se da), y fuentes `V` o `I` que pueden ser `STEP(v0 v1 td)` (`v1` desde `td`) o `PULSE(v0 v1 td ancho periodo)`, con flancos instantáneos.
- `simular` devuelve los tiempos `"t"` (de 0 a `t_fin` con paso fijo `h`), una lista `"v(nodo)"` por nodo y una `"i(nombre)"` por condensador y bobina, del primer nodo al segundo. `metodo` es `"euler"` o `"trap"`.
- `elegir_paso` busca un paso con el que el error en ese nodo quede por debajo de `tol`, sin conocer la solución exacta.

## Las pruebas

Comparan con las **soluciones exactas** de los capítulos 14 y 16 y con dos valores de ngspice (etapa 5). Llama a `comprobar(simular, elegir_paso)` al terminar cada etapa (hasta la 6, pasa cualquier función como `elegir_paso`).

```python
import math


def comprobar(simular, elegir_paso):
    def error_max(res, nodo, exacta):
        return max(abs(v - exacta(t)) for t, v in zip(res["t"][1:], res[nodo][1:]))

    # Etapa 1: lo del capítulo 11 sigue funcionando y Euler implícito carga un RC
    divisor = """divisor
V1 a 0 9
R1 a b 2k
R2 b 0 1k
I1 0 b 1m
"""
    res = simular(divisor, 1e-3, 1e-4, "euler")
    assert len(res["t"]) == 11 and abs(res["t"][-1] - 1e-3) < 1e-12
    assert all(abs(v - 11 / 3) < 1e-9 for v in res["v(b)"][1:])    # superposición: 3 V + 2/3 V
    rc = """carga RC
V1 in 0 STEP(0 1 0)
R1 in out 1k
C1 out 0 1u IC=0
"""
    def carga(t):
        return 1 - math.exp(-t / 1e-3)
    assert error_max(simular(rc, 5e-3, 1e-5, "euler"), "v(out)", carga) < 2e-3
    rl = """RL
V1 in 0 STEP(0 10 0)
R1 in m 100
L1 m 0 10m
"""
    def corriente_rl(t):
        return 0.1 * (1 - math.exp(-t / 1e-4))
    res = simular(rl, 5e-4, 1e-6, "euler")
    assert error_max(res, "i(L1)", corriente_rl) < 2e-4
    assert abs(res["i(L1)"][0]) < 1e-15                 # la bobina empieza sin corriente

    # Etapa 2: el trapezoidal es mucho más preciso con el mismo paso
    assert error_max(simular(rc, 5e-3, 1e-5, "trap"), "v(out)", carga) < 1e-4
    assert error_max(simular(rl, 5e-4, 1e-6, "trap"), "i(L1)", corriente_rl) < 1e-5

    # Etapa 3: escalones y pulsos
    pulso = """pulso
V1 in 0 PULSE(0 5 1m 2m 5m)
R1 in 0 1k
"""
    res = simular(pulso, 10e-3, 0.5e-3, "trap")
    valores = dict(zip((round(t * 1e4) for t in res["t"]), res["v(in)"]))
    assert [valores[k] for k in (5, 10, 25, 30, 35, 60, 85)] == [0, 5, 5, 0, 0, 5, 0]
    rc_pulso = rc.replace("STEP(0 1 0)", "PULSE(0 1 0 2m 10m)")
    def carga_y_descarga(t):
        return carga(t) if t < 2e-3 else carga(2e-3) * math.exp(-(t - 2e-3) / 1e-3)
    assert error_max(simular(rc_pulso, 6e-3, 1e-5, "trap"), "v(out)", carga_y_descarga) < 0.02

    # Etapa 4: el orden de cada método (el error al dividir el paso entre dos)
    e1 = [error_max(simular(rc, 5e-3, h, "euler"), "v(out)", carga) for h in (1e-5, 5e-6)]
    e2 = [error_max(simular(rc, 5e-3, h, "trap"), "v(out)", carga) for h in (1e-5, 5e-6)]
    assert 1.8 < e1[0] / e1[1] < 2.2           # primer orden: la mitad de paso, la mitad de error
    assert 3.6 < e2[0] / e2[1] < 4.4           # segundo orden: la mitad de paso, un cuarto

    # Etapa 5: el RLC subamortiguado (R = 1 ohmio, L = 1 mH, C = 1 uF, C cargado a 1 V)
    rlc = """RLC libre
C1 c 0 1u IC=1
R1 c m 1
L1 m 0 1m IC=0
"""
    alfa, w0 = 500, 1 / math.sqrt(1e-3 * 1e-6)
    wd = math.sqrt(w0**2 - alfa**2)
    def v_rlc(t):
        return math.exp(-alfa * t) * (math.cos(wd * t) + alfa / wd * math.sin(wd * t))
    def amplitud(res, desde):
        return max(abs(v) for t, v in zip(res["t"], res["v(c)"]) if t >= desde)
    exacta = max(abs(v_rlc(k * 1e-7)) for k in range(18000, 20001))
    euler = simular(rlc, 2e-3, 1e-6, "euler")
    trap = simular(rlc, 2e-3, 1e-6, "trap")
    assert amplitud(euler, 1.8e-3) < 0.5 * exacta        # Euler se come la oscilación
    assert abs(amplitud(trap, 1.8e-3) / exacta - 1) < 0.01
    assert error_max(trap, "v(c)", v_rlc) < 0.005
    fino = simular(rlc, 1e-3, 2e-7, "trap")
    assert abs(fino["v(c)"][-1] - 0.5960) < 2e-4          # ngspice: 0,5960 V
    assert abs(fino["i(L1)"][-1] - 3.865e-3) < 1e-5       # ngspice: 3,865 mA
    salto = """escalón con paso grande
V1 in 0 STEP(0 1 20m)
R1 in out 1k
C1 out 0 1u IC=0
"""
    v_trap = simular(salto, 0.1, 10e-3, "trap")["v(out)"]
    v_euler = simular(salto, 0.1, 10e-3, "euler")["v(out)"]
    assert max(v_trap[1:]) > 1.1 and max(v_euler[1:]) <= 1 + 1e-9
    signos = [v > 1 for v in v_trap[3:]]
    assert all(a != b for a, b in zip(signos, signos[1:]))   # oscila alrededor de 1 V

    # Etapa 6: elegir el paso sin conocer la solución exacta
    h = elegir_paso(rc, 5e-3, "v(out)", 1e-3, "trap")
    assert error_max(simular(rc, 5e-3, h, "trap"), "v(out)", carga) < 1e-3
    h_euler = elegir_paso(rlc, 2e-3, "v(c)", 1e-2, "euler")
    h_trap = elegir_paso(rlc, 2e-3, "v(c)", 1e-2, "trap")
    assert error_max(simular(rlc, 2e-3, h_trap, "trap"), "v(c)", v_rlc) < 1e-2
    assert h_euler < h_trap / 10
    return "todas las pruebas superadas"
```

## Etapa 1: Euler implícito y el modelo compañero

El simulador del capítulo 11 resuelve `G·x = z` una vez. Para seguir un circuito en el tiempo lo resolverás **una vez por paso**, en los instantes `0, h, 2h…`. El obstáculo es el condensador, cuya ley `i = C·dv/dt` (capítulo 14) habla de una derivada, algo que una matriz de números no sabe representar.

El truco es cambiar la derivada por una diferencia. Si `v` es la tensión del paso anterior y `v'` la que buscas, la aproximación que usa el **final** del intervalo es:

```text
i' = C · (v' - v) / h  =  (C/h) · v'  -  (C/h) · v
     \______________/     \_________/    \________/
     corriente nueva      conductancia   fuente de corriente
                          g = C/h        conocida
```

Una parte proporcional a la tensión nueva (una **conductancia**, una resistencia de `h/C` ohmios) y otra que solo depende del pasado (una **fuente de corriente** fija durante el paso). Eso es el **modelo compañero**: durante un paso, el condensador *es* una resistencia en paralelo con una fuente, dos cosas que el MNA ya sabe estampar. Se llama **Euler implícito** (o hacia atrás) porque la derivada usa el valor que aún no conoces, `v'`, y por eso hay que resolver un sistema en cada paso.

La bobina es la dual: `v = L·di/dt` da `i' = i + (h/L)·v'`, una conductancia `h/L` en paralelo con una fuente igual a la corriente que ya llevaba. La física cuadra: con un paso diminuto, `h/L` es casi cero y la bobina se comporta como una fuente de corriente (no deja que su corriente salte, capítulo 15), y el condensador, con `C/h` enorme, como una pila de su tensión anterior.

Haz que `simular` funcione con `metodo="euler"`: guarda la tensión y la corriente de cada C y L (empezando por las condiciones iniciales) y, en cada paso, monta el MNA con los compañeros, resuelve y actualiza el estado.

<details class="ej" markdown="1">
<summary>Pista: los signos y el estado</summary>

Fija un convenio: la corriente de un elemento va del primer nodo (`a`) al segundo (`b`) por dentro del elemento. Una fuente de corriente `I` en ese sentido saca `I` del nodo `a` y la mete en `b`: en el vector de la derecha del MNA resta `I` en la fila de `a` y la suma en la de `b`. Así, el compañero de Euler para C es `g = C/h` con `I = -g·v`, y para L, `g = h/L` con `I = i`. Tras resolver, calcula la corriente nueva con **la misma fórmula que estampaste**, `i' = g·v' + I`, no de otra forma: el estado tiene que ser coherente con el sistema resuelto, o el error se acumula.
</details>

## Etapa 2: el método trapezoidal

Euler comete en cada unidad de tiempo un error proporcional a `h`: es de **primer orden**. La mejora natural es usar la **media de las pendientes** del principio y del final, la regla del trapecio de las integrales (capítulo 14):

```text
v' = v + (h / 2C) · (i + i')     =>     i' = (2C/h) · (v' - v) - i
```

Otra vez forma de compañero: conductancia `2C/h` y fuente `-(2C/h)·v - i`, ahora con **la corriente anterior** dentro. Para la bobina, `i' = i + (h/2L)·(v + v')`: conductancia `h/2L` y fuente `i + (h/2L)·v`. Es de **segundo orden**: con la mitad de paso, un cuarto de error.

Necesitar la corriente anterior trae un problema en `t = 0`: el condensador empieza con su tensión inicial, pero su corriente depende del resto del circuito. Para averiguarla, resuelve el circuito en `t = 0` con **cada condensador como una fuente de tensión** de valor su tensión inicial y **cada bobina como una fuente de corriente** de valor su corriente inicial, las dos magnitudes que no pueden saltar. De ahí salen la corriente inicial de cada C (la de su fuente en el MNA) y la tensión inicial de cada L. ngspice parte también de las condiciones iniciales que le das cuando pones `uic` en `.tran`.

<details class="ej" markdown="1">
<summary>Pista: el instante inicial con el mismo MNA</summary>

Tu MNA ya trata las fuentes de tensión (una fila y una columna más por fuente). Para `t = 0` mete los condensadores en esa lista, con su `IC` como valor, y trata las bobinas como compañeros de «conductancia 0 y fuente `i`». Basta un parámetro booleano. Si un condensador está en paralelo directo con una fuente de tensión, el sistema será singular: aquí basta con el error de la eliminación gaussiana. Si el trapecio te da un 1 % de error donde esperabas un 0,01 %, casi seguro has arrancado con corriente cero (en el RC con escalón en `t = 0` es 1 V / 1 kΩ = 1 mA): ese error no desaparece nunca, el trapecio lo arrastra cambiándole el signo en cada paso.
</details>

## Etapa 3: fuentes de escalón y de pulso

Haz que el valor de las fuentes `V` e `I` sea una **función del tiempo** que el MNA evalúa en el instante del paso que resuelve: `STEP(v0 v1 td)` vale `v1` desde `td` incluido; `PULSE(v0 v1 td ancho periodo)` vale `v1` durante `ancho` en cada periodo. Una constante sigue siendo válida.

Un flanco instantáneo dentro de un paso mezcla dos circuitos, el de antes y el de después, y en ese paso el método comete un error de orden `h`, no `h²`; por eso la prueba del pulso es más permisiva. ngspice fuerza un instante de cálculo justo en cada flanco (*breakpoints*) y reduce el paso alrededor.

<details class="ej" markdown="1">
<summary>Pista: una función que devuelve funciones</summary>

Al leer la netlist, convierte el texto de la fuente en una función `f(t)` y guárdala como valor del elemento. Para el pulso: `t >= td and (t - td) % periodo < ancho`. Como `PULSE(0 5 1m 2m 5m)` tiene espacios, divide la línea en cuatro trozos como mucho: nombre, nodo, nodo y el resto.
</details>

## Etapa 4: el RC frente a la exponencial exacta

Compara la carga de un RC de τ = 1 ms con `1 - e^(-t/τ)`. Los dos métodos cuadran, y se ve por qué sin el simulador: en un RC sin fuente, `dv/dt = -v/τ`, y cada método convierte un paso en una multiplicación por un **factor de amplificación**: el exacto, `e^(-h/τ)`; Euler, `1/(1 + h/τ)`; el trapecio, `(1 - h/2τ)/(1 + h/2τ)`.

```python
import math


def factores(x):        # x = h/τ
    return math.exp(-x), 1 / (1 + x), (1 - x / 2) / (1 + x / 2)


for x in (0.01, 1, 10):
    print(x, [round(f, 5) for f in factores(x)])
print([round(f, 5) for f in factores(10)])  # => [5e-05, 0.09091, -0.66667]
```

```text
0.01 [0.99005, 0.9901, 0.99005]
1 [0.36788, 0.5, 0.33333]
10 [5e-05, 0.09091, -0.66667]
```

Con pasos pequeños el trapecio está mucho más cerca. Con `h = 10τ`, su factor es **negativo**: no es inestable (decae), pero el resultado cambia de signo en cada paso. Guárdalo para la etapa 5.

Las pruebas miden el **orden**: con `h` y `h/2`, el error de Euler se divide entre 2 y el del trapecio entre 4. ngspice resuelve el mismo RC; `meas` busca el cruce del 63,2 %, que debe estar en τ:

```spice
Carga de un RC de 1 ms
V1 in 0 pulse(0 1 0 1n 1n 1 2)
R1 in out 1k
C1 out 0 1u ic=0
.tran 1u 5m uic
.control
run
meas tran t63 when v(out)=0.63212 rise=1
print t63  $ => 1 ms
.endc
.end
```

## Etapa 5: el RLC, o cómo un método se come una oscilación

El circuito que separa a los dos métodos: RLC serie con R = 1 Ω, L = 1 mH y C = 1 µF, el condensador cargado a 1 V y sin fuente. Es el subamortiguado del capítulo 16: α = R/2L = 500 s⁻¹, ω₀ = 1/√(LC) ≈ 31 623 rad/s (unos 5 kHz), y

```text
v(t) = e^(-αt) · ( cos(ωd·t) + (α/ωd)·sin(ωd·t) ),   ωd = √(ω₀² - α²)
```

Simula 2 ms con `h = 1 µs` (unos 200 pasos por periodo, que parece de sobra) y compara la amplitud del último tramo con la exacta. **Euler** deja menos de la mitad: el circuito pierde energía que no se disipa en ninguna resistencia, la pierde el método. **El trapecio** la conserva con un error menor del 1 %.

La razón está en los factores de amplificación para una oscilación pura, `dy/dt = jω·y` (los complejos del capítulo 16; el 21 los desarrolla). El exacto es `e^(jωh)`, de módulo 1. El de Euler, `1/(1 - jωh)`, tiene módulo `1/√(1 + (ωh)²)`, **siempre menor que 1**; el del trapecio, `(1 + jωh/2)/(1 - jωh/2)`, es un cociente de complejos conjugados, de **módulo 1 exacto**:

```python
import cmath

w, h = 1 / math.sqrt(1e-3 * 1e-6), 1e-6
euler = 1 / (1 - 1j * w * h)
trapecio = (1 + 1j * w * h / 2) / (1 - 1j * w * h / 2)
print(round(abs(euler), 6), round(abs(trapecio), 12))  # => 0.9995 1.0
alfa_ficticio = -math.log(abs(euler)) / h
print(round(alfa_ficticio), round(w**2 * h / 2))  # => 500 500
print(round(cmath.phase(trapecio) / (w * h), 6))  # => 0.999917
```

Un 0,05 % por paso, en 2000 pasos, equivale a un amortiguamiento ficticio de unos `ω²h/2` = 500 s⁻¹, **el mismo que el real**: con este paso, Euler simula el circuito con el doble de resistencia. Analizar la estabilidad de un circuito así puede convencerte de que una oscilación se apaga sola cuando en la mesa no lo hará. El trapecio paga de otra forma: su fase avanza un poco más despacio (el 0,999917), sin tocar la amplitud.

### El defecto del trapezoidal: el *ringing* numérico

El trapecio no amortigua nada, tampoco lo que **debería** amortiguarse. Vuelve al factor negativo de la etapa 4: un RC de τ = 1 ms con un escalón a los 20 ms, simulado con `h = 10 ms`. Euler llega a 1 V de forma monótona (0,909, 0,992…); el trapecio da 0,833, 1,111, 0,926, 1,049…: oscila alrededor del valor final y lo **sobrepasa**, en un circuito que no puede pasar de 1 V. Es el *ringing* numérico (*trap ringing*): aparece cuando hay constantes de tiempo mucho más cortas que el paso, algo habitual (un desacoplo pequeño junto a un condensador enorme), y se delata por una magnitud que cambia de signo **en cada paso**.

Las pruebas comprueban ese zigzag y comparan con lo que da ngspice para el mismo RLC a 1 ms:

```spice
RLC libre: C cargado a 1 V que se descarga por R y L
C1 c 0 1u ic=1
R1 c m 1
L1 m 0 1m ic=0
.tran 0.1u 2m uic
.control
run
meas tran vc1 find v(c) at=1m
meas tran il1 find i(L1) at=1m
print vc1  $ => 0,5960 V
print il1  $ => 3,865 mA
.endc
.end
```

<details class="ej" markdown="1">
<summary>Pista: medir la amplitud de forma justa</summary>

El máximo de `e^(-αt)·(cos + (α/ωd)·sin)` en un tramo no coincide con la envolvente `e^(-αt)`. Compara máximos con máximos: el de `|v|` de tu simulación en el tramo y el de la fórmula exacta en el mismo tramo, evaluada con un paso fino.
</details>

## Etapa 6: elegir el paso

En un circuito de verdad no tienes la solución exacta. La técnica clásica es **comparar el resultado consigo mismo**: simula con `h` y con `h/2`; si las curvas casi coinciden en los instantes comunes, el paso basta; si no, divide entre dos y repite. Cuando el método ya converge, esa diferencia es del orden del error de `h/2` (igual para Euler, unas tres veces mayor para el trapecio): una estimación prudente.

Escribe `elegir_paso` empezando por `h = t_fin/50` (ngspice, si no le dices nada, limita el paso a `tstop/50` o `tstep`, lo menor) y lanza un error si el paso se hace absurdamente pequeño. Las pruebas comprueban lo que resume el proyecto: para un 1 % en el RLC, Euler necesita un paso **más de diez veces** menor que el trapecio (con la solución de abajo, 64 veces: 20 ns frente a 1,25 µs).

<details class="ej" markdown="1">
<summary>Pista: los instantes comunes</summary>

Con paso fijo, el instante `k` de la simulación gruesa es el `2k` de la fina: `zip(gruesa, fina[::2])`. Reutiliza la fina como gruesa de la vuelta siguiente.
</details>

## Qué hace ngspice de verdad

Según la sección de opciones del análisis transitorio de su manual (`.options`):

- **El método por defecto es el trapezoidal** (`METHOD=trap`). La alternativa, `METHOD=gear`, son los métodos de Gear, que amortiguan como Euler pero con orden de 2 a 6 (`MAXORD`); con el trapezoidal, `MAXORD=1` da Euler implícito.
- **El paso es variable**: ngspice estima el error de truncamiento de cada paso y agranda o encoge `h` para controlarlo (`TRTOL`, 7 por defecto, corrige su propia sobreestimación de ese error). El `tstep` de `.tran` es una sugerencia, y el cuarto argumento, `tmax`, el paso máximo.
- **Contra el *trap ringing*** está `XMU`, un factor de amortiguamiento del trapezoidal (0,5 por defecto, trapecio puro). El manual dice que bajarlo a 0,495 puede bastar para suprimirlo, y avisa: amortiguar de más puede hacerte creer estable un circuito que oscila.

## Para ir más allá

- **Breakpoints**: ajusta el paso para caer justo en cada flanco de las fuentes y comprueba que la prueba del pulso pasa con una tolerancia diez veces menor.
- **Gear de orden 2**: `i' = (C/h)·(1,5·v' - 2·v + 0,5·v_anterior)`. Comprueba que amortigua el RLC mucho menos que Euler y no tiene *ringing*.

## Solución

<details class="ej" markdown="1">
<summary>Ver una solución completa (intenta antes hacerlo tú)</summary>

```python
import math

# --- Del capítulo 11, compacto: números con prefijo y eliminación gaussiana ---
PREFIJOS = {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "m": 1e-3,
            "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}


def numero(texto):
    t = texto.lower()
    for prefijo in sorted(PREFIJOS, key=len, reverse=True):   # "meg" antes que "m"
        if t.endswith(prefijo):
            return float(t[: -len(prefijo)]) * PREFIJOS[prefijo]
    return float(t)


def resolver(A, b):
    """Eliminación gaussiana con pivoteo parcial (capítulos 9 y 11)."""
    n = len(b)
    M = [fila[:] + [b[i]] for i, fila in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda f: abs(M[f][col]))
        if abs(M[piv][col]) < 1e-15:
            raise ValueError("matriz singular: ¿nodo flotante o fuentes en conflicto?")
        M[col], M[piv] = M[piv], M[col]
        for f in range(col + 1, n):
            k = M[f][col] / M[col][col]
            for c in range(col, n + 1):
                M[f][c] -= k * M[col][c]
    x = [0.0] * n
    for f in range(n - 1, -1, -1):
        x[f] = (M[f][n] - sum(M[f][c] * x[c] for c in range(f + 1, n))) / M[f][f]
    return x


# --- Etapa 3: fuentes que dependen del tiempo ---
def fuente(texto):
    """'5', 'STEP(v0 v1 td)' o 'PULSE(v0 v1 td ancho periodo)' -> función f(t)."""
    if "(" not in texto:
        valor = numero(texto)
        return lambda t: valor
    tipo, args = texto.split("(", 1)
    a = [numero(x) for x in args.rstrip(") ").replace(",", " ").split()]
    tipo = tipo.strip().upper()
    if tipo == "STEP":
        v0, v1, td = a
        return lambda t: v1 if t >= td else v0
    if tipo == "PULSE":
        v0, v1, td, ancho, periodo = a
        return lambda t: v1 if t >= td and (t - td) % periodo < ancho else v0
    raise ValueError(f"fuente desconocida: {texto}")


def leer(texto):
    elementos = []
    for linea in texto.strip().splitlines()[1:]:      # la primera línea es el título
        linea = linea.strip()
        if not linea or linea.startswith("*"):
            continue
        nombre, a, b, resto = linea.split(None, 3)
        tipo, ic = nombre[0].upper(), 0.0
        if tipo in "CL" and "ic=" in resto.lower():
            resto, ic_texto = resto.lower().split("ic=")
            ic = numero(ic_texto.strip())
        valor = fuente(resto.strip()) if tipo in "VI" else numero(resto.strip())
        elementos.append({"nombre": nombre, "tipo": tipo, "a": a, "b": b,
                          "valor": valor, "ic": ic})
    return elementos


# --- El MNA del capítulo 11, con los modelos compañeros dentro ---
def resolver_circuito(elementos, nodos, t, companeros, c_como_fuente=False):
    """companeros: nombre -> (g, i_eq). Con c_como_fuente, cada C es una fuente de tensión."""
    idx = {n: i for i, n in enumerate(nodos)}
    fuentes = [e for e in elementos
               if e["tipo"] == "V" or (c_como_fuente and e["tipo"] == "C")]
    n = len(nodos) + len(fuentes)
    A = [[0.0] * n for _ in range(n)]
    z = [0.0] * n

    def conductancia(a, b, g):
        for p, q, s in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)):
            if p != "0" and q != "0":
                A[idx[p]][idx[q]] += s * g

    def corriente(a, b, i):          # una corriente i que va de a a b por el elemento
        if a != "0":
            z[idx[a]] -= i
        if b != "0":
            z[idx[b]] += i

    for e in elementos:
        if e["tipo"] == "R":
            conductancia(e["a"], e["b"], 1 / e["valor"])
        elif e["tipo"] == "I":
            corriente(e["a"], e["b"], e["valor"](t))
        elif e["nombre"] in companeros:
            g, i_eq = companeros[e["nombre"]]
            conductancia(e["a"], e["b"], g)
            corriente(e["a"], e["b"], i_eq)
    for k, e in enumerate(fuentes):
        fila = len(nodos) + k
        for nodo, s in ((e["a"], 1), (e["b"], -1)):
            if nodo != "0":
                A[idx[nodo]][fila] += s
                A[fila][idx[nodo]] += s
        z[fila] = e["valor"](t) if e["tipo"] == "V" else e["v"]
    x = resolver(A, z)
    tensiones = {"0": 0.0} | {nodo: x[idx[nodo]] for nodo in nodos}
    corrientes = {e["nombre"]: x[len(nodos) + k] for k, e in enumerate(fuentes)}
    return tensiones, corrientes


# --- Etapas 1 y 2: un paso de Euler implícito o trapezoidal ---
def companero(e, h, metodo):
    """Conductancia y fuente de corriente equivalentes de C o L para el paso siguiente."""
    C_o_L, v, i = e["valor"], e["v"], e["i"]
    if e["tipo"] == "C":
        if metodo == "euler":                  # i = C/h · (v' - v)
            return C_o_L / h, -C_o_L / h * v
        g = 2 * C_o_L / h                      # i' = 2C/h · (v' - v) - i
        return g, -g * v - i
    if metodo == "euler":                      # i' = i + h/L · v'
        return h / C_o_L, i
    g = h / (2 * C_o_L)                        # i' = i + h/(2L) · (v + v')
    return g, i + g * v


def simular(texto, t_fin, h, metodo="trap"):
    elementos = leer(texto)
    nodos = sorted({e[k] for e in elementos for k in "ab"} - {"0"})
    reactivos = [e for e in elementos if e["tipo"] in "CL"]
    for e in reactivos:                        # estado: tensión y corriente de cada C y L
        e["v"], e["i"] = (e["ic"], 0.0) if e["tipo"] == "C" else (0.0, e["ic"])

    # Instante inicial: C como fuente de tensión y L como fuente de corriente.
    fijas = {e["nombre"]: (0.0, e["i"]) for e in reactivos if e["tipo"] == "L"}
    tensiones, corrientes = resolver_circuito(elementos, nodos, 0.0, fijas, True)
    for e in reactivos:
        if e["tipo"] == "C":
            e["i"] = corrientes[e["nombre"]]
        else:
            e["v"] = tensiones[e["a"]] - tensiones[e["b"]]

    res = {"t": [0.0]} | {f"v({n})": [tensiones[n]] for n in nodos}
    res |= {f"i({e['nombre']})": [e["i"]] for e in reactivos}
    for k in range(1, round(t_fin / h) + 1):
        t = k * h
        companeros = {e["nombre"]: companero(e, h, metodo) for e in reactivos}
        tensiones, _ = resolver_circuito(elementos, nodos, t, companeros)
        for e in reactivos:
            g, i_eq = companeros[e["nombre"]]
            e["v"] = tensiones[e["a"]] - tensiones[e["b"]]
            e["i"] = g * e["v"] + i_eq          # la corriente del modelo compañero
        res["t"].append(t)
        for n in nodos:
            res[f"v({n})"].append(tensiones[n])
        for e in reactivos:
            res[f"i({e['nombre']})"].append(e["i"])
    return res


# --- Etapa 6: elegir el paso comparando h con h/2 ---
def elegir_paso(texto, t_fin, nodo, tol, metodo="trap"):
    h = t_fin / 50
    gruesa = simular(texto, t_fin, h, metodo)[nodo]
    while h > t_fin * 1e-6:
        fina = simular(texto, t_fin, h / 2, metodo)[nodo]
        diferencia = max(abs(a - b) for a, b in zip(gruesa, fina[::2]))
        if diferencia < tol:
            return h / 2
        h, gruesa = h / 2, fina
    raise ValueError("no encuentro un paso suficientemente pequeño")


print(comprobar(simular, elegir_paso))  # => todas las pruebas superadas
```

Y el experimento que resume el proyecto: qué fracción de la amplitud exacta queda en el RLC tras 1,8 ms según el método y el paso.

```python
rlc = "RLC libre\nC1 c 0 1u IC=1\nR1 c m 1\nL1 m 0 1m IC=0\n"
alfa, w0 = 500, 1 / math.sqrt(1e-9)
wd = math.sqrt(w0**2 - alfa**2)
exacta = max(abs(math.exp(-alfa * t) * (math.cos(wd * t) + alfa / wd * math.sin(wd * t)))
             for t in (k * 1e-7 for k in range(18000, 20001)))
fila = []
for metodo in ("euler", "trap"):
    for h in (2e-6, 1e-6, 0.5e-6):
        res = simular(rlc, 2e-3, h, metodo)
        amp = max(abs(v) for t, v in zip(res["t"], res["v(c)"]) if t >= 1.8e-3)
        fila.append(round(amp / exacta, 2))
print(fila)  # => [0.17, 0.41, 0.63, 1.0, 1.0, 1.0]
```

Euler conserva el 17 %, el 41 % y el 63 % según el paso, justo lo que predice el amortiguamiento ficticio: con `h = 1 µs`, `e^(-500·1,8e-3) = e^(-0,9) ≈ 0,41`. El trapecio conserva el 100 % con los tres pasos.

Detalles que merece la pena mirar:

- `companero()` es todo el método numérico: devuelve una conductancia y una fuente. El resto es el MNA del capítulo 11, y añadir Gear es añadir otra rama ahí.
- El instante inicial se resuelve con los condensadores como fuentes de tensión y las bobinas como fuentes de corriente. En el RLC, la bobina arranca con toda la tensión del condensador (1 V) y corriente cero, lo que dice el capítulo 16.
- Las fuentes se evalúan en el **final** de cada paso. En el escalón con `td = 0`, la fuente ya vale 1 V en `t = 0`, la corriente inicial del RC sale 1 mA y el trapecio conserva su segundo orden.
- `resolver()` rehace un sistema denso en cada paso, con un coste que crece con el cubo del número de nodos. Los simuladores reales usan resolvedores para matrices dispersas (este ngspice está compilado con KLU) y, en un circuito lineal con paso fijo, factorizan la matriz una sola vez: solo cambia el vector de la derecha.
</details>

## Resumen

- En cada paso, un condensador o una bobina se sustituyen por un **modelo compañero** (una conductancia y una fuente de corriente que resumen el pasado), y el MNA de continua resuelve el transitorio paso a paso.
- **Euler implícito** es de primer orden y muy robusto, pero **amortigua las oscilaciones de forma artificial**, con un amortiguamiento ficticio de unos ω²h/2.
- **El trapezoidal** es de segundo orden y **conserva la amplitud**; necesita la corriente inicial de los condensadores, que sale de resolver `t = 0` con ellos como fuentes de tensión.
- Su defecto es el ***ringing* numérico**: con pasos mayores que alguna constante de tiempo, el resultado zigzaguea de paso en paso, incluso por encima de lo físicamente posible.
- Sin solución exacta, el paso se elige comparando la simulación con `h` y con `h/2`.
- ngspice usa por defecto el **trapezoidal con paso variable**; `METHOD=gear`, `MAXORD` y `XMU` cambian o amortiguan el método.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con el compañero de Euler, ¿qué es un condensador cuando el paso es muy pequeño? ¿Y cuando es enorme?</summary>

La conductancia es `C/h`. Con `h` muy pequeño es enorme y el condensador equivale a una pila de su tensión anterior: en un instante muy corto su tensión no puede cambiar (capítulo 14). Con `h` enorme, `C/h` y la fuente `(C/h)·v` tienden a cero: el condensador es un circuito abierto, como en el régimen permanente de continua. Euler con un paso gigante da directamente ese régimen, algo físicamente razonable aunque impreciso; por eso es tan robusto.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula a mano los tres primeros valores del trapecio en el RC de τ = 1 ms con el escalón a los 20 ms y <code>h = 10 ms</code>.</summary>

Antes del escalón la corriente del condensador es 0. En el paso del flanco, `v' = v + (h/2C)·(i + i')` con `v = 0`, `i = 0` e `i' = (1 - v')/R` da `v' = (h/2τ)·(1 - v') = 5·(1 - v')`, es decir, `v' = 5/6 ≈ 0,833 V`. Después, el error respecto a 1 V se multiplica en cada paso por `(1 - 5)/(1 + 5) = -2/3`: pasa de `-1/6` a `+1/9` (1,111 V) y a `-2/27` (0,926 V), lo mismo que el simulador. Es la firma del *ringing*: un error que cambia de signo en cada paso, cuando el circuito real llega a 1 V en unos 5 ms, la mitad de un paso.
</details>

<details class="ej" markdown="1">
<summary>3. En ngspice, la tensión de un nodo zigzaguea arriba y abajo en cada punto justo después de que un transistor corte la corriente de un relé. ¿Es real?</summary>

El zigzag punto a punto es la firma del *ringing* del trapezoidal, el método por defecto, y al cortar la corriente de una bobina (capítulo 15) hay cambios bruscos y constantes de tiempo muy cortas. Pero la bobina del relé con su capacidad parásita también forma un RLC real que puede oscilar. Repite la simulación con `.options method=gear`, con `xmu=0.495` y con un `tmax` diez veces menor: si la oscilación cambia con el paso o desaparece con Gear, era numérica; si se mantiene con la misma frecuencia en todos los casos, es del circuito, y su frecuencia debería cuadrar con `1/(2π√(LC))`. En la mesa decide el osciloscopio (capítulo 20).
</details>
