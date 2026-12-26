# Estabilidad y márgenes

En el capítulo 18, subir la ganancia empeoraba la sobreoscilación; en la avería del 20, un tiempo integral diez veces más corto convertía un lazo tranquilo en una oscilación permanente. Entre «se porta bien» y «oscila» hay una frontera, y un lazo de control tiene que estar lejos de ella, con margen para lo que el modelo no sabe: un ventilador, un NTC peor pegado, una ganancia que cambia con la temperatura.

Este capítulo explica dónde está esa frontera y cómo se mide la distancia. Empieza por los **polos del lazo cerrado** y cómo se mueven con la ganancia (el **lugar de las raíces**), sigue con el **criterio de Nyquist** aplicado a un lazo con retardo, y llega a las medidas que se usan en la práctica: **margen de ganancia**, **margen de fase**, **margen de retardo** y **sensibilidad máxima**. Los márgenes ya salieron en el capítulo 18 de *Electrónica analógica* para un amplificador; allí se medían en una simulación y se relacionaban con la sobreoscilación. Aquí se calculan sobre la planta térmica identificada en el capítulo 19, con su retardo, que es lo que de verdad limita a un lazo de control.

## Cuándo es inestable un lazo

Con un controlador C(s) y una planta G(s) (con el sensor incluido), la **ganancia de lazo** es L(s) = C(s)·G(s), y la función de transferencia de la consigna a la salida, la del capítulo 18:

T(s) = L(s) / (1 + L(s))

Sus polos son los valores de s que anulan el denominador: las raíces de la **ecuación característica**

1 + L(s) = 0

y el capítulo 8 dejó claro qué significa cada posición: un polo en el semiplano izquierdo da una exponencial que se apaga; uno en el derecho, una que crece; un par sobre el eje imaginario, una oscilación que ni crece ni se apaga. El lazo cerrado es estable si **todos** sus polos están a la izquierda. Fíjate en que son los polos del lazo **cerrado**, los de 1 + L, no los de la planta: una planta estable puede dar un lazo inestable, y al revés (un péndulo invertido es inestable en lazo abierto y se estabiliza con realimentación).

Con L racional (cociente de polinomios N(s)/D(s)), la ecuación es un polinomio: D(s) + N(s) = 0. Para la planta térmica de dos polos con un PI, C(s) = Kp·(Ti·s + 1)/(Ti·s):

Ti·s·(300·s + 1)·(15·s + 1) + 5·Kp·(Ti·s + 1) = 0

un polinomio de tercer grado. Sus raíces se calculan con un método numérico; el de **Durand y Kerner** cabe en diez líneas: parte de n valores complejos cualesquiera (distintos) y los corrige a la vez, cada uno con el cociente entre el valor del polinomio y el producto de las distancias a los demás, como un Newton que se aparta de las raíces que ya han encontrado otros:

```python
import cmath
import math

def raices(coefs, vueltas=400):
    """Raíces de un polinomio (coeficientes de mayor a menor grado), por Durand-Kerner."""
    a = [c / coefs[0] for c in coefs]
    n = len(a) - 1
    z = [(0.4 + 0.9j) ** k for k in range(n)]
    for _ in range(vueltas):
        nuevas = []
        for i in range(n):
            valor = sum(c * z[i] ** (n - k) for k, c in enumerate(a))
            producto = math.prod(z[i] - z[j] for j in range(n) if j != i)
            nuevas.append(z[i] - valor / producto)
        z = nuevas
    return sorted(z, key=lambda r: (round(r.real, 9), r.imag))

def multiplica(p, q):
    r = [0.0] * (len(p) + len(q) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(q):
            r[i + j] += x * y
    return r

def suma(p, q):
    """Suma de polinomios de distinto grado (alineados por el término independiente)."""
    n = max(len(p), len(q))
    p, q = [0.0] * (n - len(p)) + list(p), [0.0] * (n - len(q)) + list(q)
    return [x + y for x, y in zip(p, q)]

def polos_pi(kp, ti):
    d = multiplica([ti, 0.0], multiplica([300.0, 1.0], [15.0, 1.0]))
    return raices(suma(d, [5 * kp * ti, 5 * kp]))

print([complex(round(r.real, 4), round(r.imag, 4)) for r in polos_pi(2.0, 120.0)])  # => [(-0.03-0.0307j), (-0.03+0.0307j), (-0.0101-0j)]
print([complex(round(r.real, 4), round(r.imag, 4)) for r in polos_pi(2.0, 12.0)])  # => [(-0.0719+0j), (0.0009-0.0508j), (0.0009+0.0508j)]
```

Con Ti = 120 s, los tres polos están a la izquierda: un par complejo y uno real lento, cerca del cero del PI en −1/120. Con Ti = 12 s, el par complejo ha cruzado al semiplano derecho, con una parte imaginaria de unos 0,05 rad/s, un periodo de unos 2 minutos: la oscilación de la avería del capítulo 20, que crece hasta que la saturación del actuador la frena.

## El lugar de las raíces

¿Cómo se pasa de un caso al otro? Si se calcula dónde están los polos del lazo cerrado para cada valor de un parámetro (normalmente, la ganancia) y se dibujan todos, salen unas curvas que enseñan de un vistazo cómo se mueven: el **lugar de las raíces** (*root locus*), que Walter Evans propuso en 1948 con unas reglas para trazarlo a mano. Con un ordenador basta con barrer la ganancia y llamar a `raices`, pero las reglas siguen sirviendo para entender lo que sale:

- Con ganancia cero, los polos del lazo cerrado son los del lazo abierto (1 + 0·L = 0 se cumple donde D(s) = 0).
- Con ganancia infinita, van a los ceros de L, y los que sobran se van al infinito por unas asíntotas.
- Un trozo del eje real es parte del lugar si a su derecha hay un número impar de polos y ceros reales.

El problema de la planta térmica es el retardo. e^(−θ·s) no es un cociente de polinomios, y la ecuación característica tiene infinitas raíces. Para el lugar de las raíces se sustituye por una **aproximación de Padé**, un cociente de polinomios que coincide con la exponencial en los primeros términos de su desarrollo. La de primer orden es

e^(−θ·s) ≈ (1 − θ·s/2) / (1 + θ·s/2)

con ganancia 1 a todas las frecuencias, como el retardo, y una fase que va de 0 a −180° (el retardo sigue cayendo sin límite). La de segundo orden, (1 − θs/2 + θ²s²/12)/(1 + θs/2 + θ²s²/12), llega a −360° y se parece más hasta frecuencias más altas. Las dos ponen **ceros en el semiplano derecho**, la huella algebraica de un retardo: la salida empieza a responder «hacia el lado equivocado» o, en el caso del retardo puro, no responde.

Con el FOPDT identificado en el capítulo 19 (K = 5 K/W, τ = 300 s, θ = 15 s) y un controlador proporcional, ¿a partir de qué Kp cruza el eje imaginario? Se busca por bisección el Kp con el que la parte real del polo más a la derecha pasa por cero:

```python
K_P, TAU_P, THETA_P = 5.0, 300.0, 15.0      # la planta térmica identificada (capítulo 19)

def pade(theta, orden):
    """Numerador y denominador de la aproximación de Padé de e^(−θs)."""
    if orden == 1:
        return [-theta / 2, 1.0], [theta / 2, 1.0]
    return [theta**2 / 12, -theta / 2, 1.0], [theta**2 / 12, theta / 2, 1.0]

def polos_p(kp, orden):
    num, den = pade(THETA_P, orden)
    return raices(suma(multiplica([TAU_P, 1.0], den), [K_P * kp * c for c in num]))

def ganancia_critica(polos, lo=0.1, hi=100.0):
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if max(r.real for r in polos(mid)) < 0 else (lo, mid)
    return lo

print([round(ganancia_critica(lambda k, o=o: polos_p(k, o)), 2) for o in (1, 2)])  # => [8.2, 6.46]
```

Con Padé de primer orden, el lazo se vuelve inestable con Kp = 8,2 W/K; con el de segundo orden, con 6,46 W/K. ¿Cuál es el bueno? Ninguno de los dos es el retardo, así que hace falta un método que trabaje con e^(−θ·s) tal cual. Es el de la sección siguiente, y da 6,41: la aproximación de segundo orden se queda a un 1 %, la de primero se equivoca en un 28 %, y además hacia el lado peligroso (promete más ganancia de la que hay).

![Lugar de las raíces del control proporcional sobre la planta térmica identificada, con el retardo aproximado por Padé de segundo orden. Eje horizontal, parte real de −0,25 a 0,25 rad/s; eje vertical, parte imaginaria de −0,3 a 0,3 rad/s. Los polos de lazo abierto, marcados con cruces, están en −0,0033 (el de la planta, 1/300) y en el par complejo −0,2 ± 0,115j (los del Padé). Los ceros, marcados con círculos, son el par 0,2 ± 0,115j, en el semiplano derecho. Al subir Kp, los dos polos del Padé bajan hasta el eje real cerca de −0,2; uno se va por él hacia la izquierda, hacia el infinito, y el otro avanza hacia la derecha hasta encontrarse, hacia −0,07, con el polo de la planta, que venía desde el origen. Ahí los dos se separan del eje en una rama compleja que se curva hacia la derecha y cruza el eje imaginario cerca de ±0,107j con Kp de 6,46 W/K, y termina en los ceros del semiplano derecho.](figures/21-root-locus.svg "Lugar de las raíces del control proporcional de la planta térmica con retardo")

El lugar enseña algo más que la frontera. Con Kp pequeño, el polo dominante (el de la planta, en −1/300) se desplaza a la izquierda: el lazo es más rápido que la planta. Al seguir subiendo, se encuentra con los polos del retardo, se vuelven complejos y aparecen las oscilaciones amortiguadas; y la rama que se va hacia los ceros del semiplano derecho acaba cruzando. Los ceros del retardo **atraen** a los polos hacia la inestabilidad: por eso no hay ganancia ilimitada en un lazo con retardo.

## El criterio de Nyquist, aplicado a un lazo

El capítulo 10 presentó el diagrama de Nyquist: la curva que dibuja L(jω) en el plano complejo al barrer ω de 0 a infinito, y el criterio que la acompaña. Para un lazo cuya L es estable en lazo abierto (como la planta térmica con un P, o con un PI, cuyo polo en el origen se rodea con un semicírculo pequeño), el criterio se reduce a una frase: **el lazo cerrado es estable si la curva de L(jω) no rodea el punto −1**. El −1 es la frontera porque ahí L = −1 y 1 + L = 0: una señal que da la vuelta vuelve igual de grande e invertida, y la realimentación negativa se ha convertido en positiva.

La gran ventaja sobre el lugar de las raíces es que solo necesita evaluar L(jω), y eso se hace con el retardo exacto, sin Padé: e^(−jωθ) es un número complejo de módulo 1 y fase −ωθ. La ganancia crítica de un P sale de buscar la frecuencia en la que la fase de G vale −180° (para el FOPDT, arctan(ωτ) + ωθ = π) y ver cuánto hay que multiplicar |G| para que llegue a 1:

```python
def g_planta(w, theta=THETA_P):
    s = 1j * w
    return K_P * cmath.exp(-theta * s) / (TAU_P * s + 1)

lo, hi = 1e-4, 1.0
for _ in range(80):
    w = math.sqrt(lo * hi)
    lo, hi = (w, hi) if math.atan(w * TAU_P) + w * THETA_P < math.pi else (lo, w)
W_U = lo
K_U = 1 / abs(g_planta(W_U))
print(round(W_U, 4), round(2 * math.pi / W_U, 1), round(K_U, 2))  # => 0.1068 58.8 6.41
```

La **ganancia última** Ku = 6,41 W/K y el **periodo último** Tu = 58,8 s: con un proporcional de 6,41 W/K, la planta térmica oscilaría de forma mantenida con un periodo de casi un minuto. Son los dos números del método de sintonía de Ziegler y Nichols en lazo cerrado del capítulo 22.

## Márgenes de ganancia y de fase

Saber dónde está la frontera es la mitad. La otra es medir a qué distancia estás, y para eso se usan los dos márgenes del capítulo 18 de *Electrónica analógica*, ahora sobre la curva de Nyquist:

- El **margen de ganancia** (MG) es cuánto puede multiplicarse L antes de que la curva pase por −1: 1/|L| en la frecuencia en que la fase de L vale −180°. En decibelios, −20·log₁₀|L|.
- El **margen de fase** (MF) es cuánto retraso de fase puede añadirse antes de lo mismo: 180° más la fase de L en la frecuencia de **cruce** ωc, donde |L| = 1.

Los dos se calculan barriendo la frecuencia. El de la fase necesita «desenrollar» la fase, porque `cmath.phase` la da entre −180° y 180°, y con el retardo da muchas vueltas; el truco es el del capítulo 21 de *Potencia*: restar las vueltas que hagan falta para que no salte de un punto al siguiente:

```python
def pi_s(w, kp, ti):
    return kp * (1 + 1 / (ti * 1j * w))

def margenes(lazo, w_min=1e-5, w_max=10.0, puntos=8000):
    """Cruce ωc, margen de fase (°), margen de ganancia (dB) y sensibilidad máxima Ms."""
    ws = [w_min * (w_max / w_min) ** (k / puntos) for k in range(puntos + 1)]
    fases, previa = [], None
    for w in ws:
        p = math.degrees(cmath.phase(lazo(w)))
        if previa is not None:
            p -= 360 * round((p - previa) / 360)
        fases.append(p)
        previa = p
    modulos = [abs(lazo(w)) for w in ws]
    ic = next(i for i in range(1, len(ws)) if modulos[i - 1] >= 1 > modulos[i])
    ig = next((i for i in range(1, len(ws)) if fases[i - 1] > -180 >= fases[i]), None)
    mg = math.inf if ig is None else -20 * math.log10(modulos[ig])   # la fase nunca llega a −180°
    ms = max(1 / abs(1 + lazo(w)) for w in ws)
    return ws[ic], 180 + fases[ic], mg, ms

wc, mf, mg, ms = margenes(lambda w: pi_s(w, 2.0, 120.0) * g_planta(w))
print(round(wc, 4), round(mf, 1), round(mg, 1), round(ms, 2))  # => 0.0342 52.5 9.6 1.65
```

El PI de Kp = 2 W/K y Ti = 120 s, el de referencia del capítulo 20, cruza a 0,034 rad/s con **52,5° de margen de fase** y **9,6 dB de margen de ganancia**: la ganancia podría multiplicarse por 3 (por ejemplo, si Rth fuera tres veces mayor) antes de oscilar. Dentro de lo recomendable: entre 45° y 60° de fase, y de 6 a 10 dB de ganancia, son los valores habituales en un lazo de control.

![Diagrama de Nyquist de la ganancia de lazo del PI de Kp 2 W/K y Ti 120 s con la planta térmica identificada, ampliado alrededor del origen, con los dos ejes de −2 a 1. La curva llega desde abajo, desde muy lejos (el integrador hace que la ganancia sea enorme a baja frecuencia, con fase de −90°), cruza el círculo de radio 1 con fase de −127,5°, que deja un margen de fase de 52,5° respecto al semieje negativo, corta el semieje real negativo en −0,33, que es un margen de ganancia de 9,6 dB, y se enrosca en espiral hacia el origen por el retardo. Se marcan el punto −1, el círculo unidad discontinuo y un círculo centrado en −1 de radio 1/Ms, 0,61, al que la curva toca sin entrar.](figures/21-nyquist-margins.svg "Nyquist del PI de referencia: márgenes de fase y de ganancia y el círculo de la sensibilidad máxima")

¿Qué significan en el tiempo? Para un lazo dominado por un par de polos, el capítulo 18 de *Electrónica analógica* relacionó el margen de fase con el amortiguamiento y la sobreoscilación: 45° dan algo más de un 20 %, 60° menos de un 10 %. Es una guía, no una ley: el PI de referencia, con 52,5°, se pasó un 17 % en el escalón del capítulo 20 (sobre la planta de dos polos, que tiene algo más de margen que su FOPDT, como verás).

## El margen de retardo

En un lazo con retardo hay un tercer margen que se lee mejor que los otros dos. Un retardo extra Δθ no cambia |L| y resta ωc·Δθ radianes de fase en el cruce. Cuando lo que resta iguala al margen de fase, el lazo oscila:

Δθ_máx = MF (en radianes) / ωc

```python
print(round(math.radians(mf) / wc, 1))  # => 26.8
```

El PI de referencia aguanta **26,8 s de retardo extra**. Es un número muy concreto: si el firmware promedia 32 lecturas de 1 s (15,5 s de retardo, capítulo 19), el lazo sigue estable, con menos margen; si el NTC se despega y su constante pasa de 15 a 45 s, está al borde. Se comprueba simulando el FOPDT con un retardo de verdad, una cola de muestras:

```python
from collections import deque

def simular_fopdt(kp, ti, retardo_extra=0.0, t_fin=3000.0, dt=0.5):
    """Escalón unitario de consigna sobre el FOPDT con un PI; devuelve [(t, y)]."""
    cola = deque([0.0] * round((THETA_P + retardo_extra) / dt))
    y = integral = 0.0
    salida = []
    for k in range(round(t_fin / dt)):
        e = 1.0 - y
        cola.append(kp * e + integral)
        integral += kp * dt / ti * e
        y += dt * (K_P * cola.popleft() - y) / TAU_P
        salida.append((k * dt, y))
    return salida

def oscilacion_final(datos, desde=2000.0):
    cola = [y for t, y in datos if t > desde]
    return round(max(cola) - min(cola), 3)

print([oscilacion_final(simular_fopdt(2.0, 120.0, extra)) for extra in (0.0, 20.0, 25.0, 27.0, 30.0)])  # => [0.0, 0.001, 0.526, 3.897, 107.387]
```

Sin retardo extra, al cabo de 2000 s no queda nada de oscilación. Con 20 s, apenas un milésimo; con 25 s, todavía se está apagando; con 27 s, crece; con 30 s, crece deprisa. La frontera, entre 25 y 27 s, es la que predecía el margen.

El margen de retardo explica también la regla más importante del control de procesos: **el retardo limita el ancho de banda**. Para tener un margen de fase razonable, ωc·θ no puede pasar de unas décimas de radián: si el controlador ya consume 90° (un integrador) y quieres 45° de margen, el retardo solo puede gastar 45°, π/4, y ωc ≤ π/(4θ). Con θ = 15 s, ωc ≤ 0,052 rad/s, una constante de tiempo de lazo cerrado de unos 19 s como poco. Da igual lo que haga el controlador: un lazo no puede corregir más deprisa que lo que tarda en enterarse.

![Respuesta al escalón unitario de consigna del FOPDT de la planta térmica con el PI de referencia, de 0 a 1500 s, para tres retardos extra: sin retardo extra, la salida se pasa hasta 1,18 y se asienta en unos 400 s; con 20 s, se pasa hasta casi 2 y oscila varias veces antes de asentarse; con 27 s, la oscilación crece. El eje vertical va de 0 a 3.](figures/21-delay-margin.svg "El margen de retardo: con 27 s de retardo extra, el PI de referencia oscila")

## La sensibilidad máxima

Los dos márgenes clásicos miden la distancia de la curva de Nyquist a −1 en dos puntos concretos, y una curva puede pasar cerca de −1 entre ellos con los dos márgenes holgados. La medida que no se deja engañar es la **distancia mínima** de la curva al −1. Como |1 + L(jω)| es precisamente esa distancia, su inverso es el máximo de la **función de sensibilidad** del capítulo 18:

Ms = máx |S(jω)| = máx 1/|1 + L(jω)| = 1 / (distancia mínima a −1)

Ms es, además, cuánto **amplifica** el lazo una perturbación en la peor frecuencia: con Ms = 2, una perturbación a esa frecuencia sale con el doble de amplitud que sin lazo. Los valores recomendados van de 1,2 (muy robusto, lento) a 2 (agresivo). Y Ms acota los otros dos márgenes por debajo: si la curva no entra en el círculo de radio 1/Ms alrededor de −1, no puede cortar el semieje negativo más cerca de −1 que 1 − 1/Ms, ni cruzar el círculo unidad con menos fase que la que da la geometría:

MG ≥ Ms/(Ms − 1)  y  MF ≥ 2·arcsen(1/(2·Ms))

```python
cota_mg = 20 * math.log10(ms / (ms - 1))
cota_mf = math.degrees(2 * math.asin(1 / (2 * ms)))
print(round(cota_mg, 1), round(cota_mf, 1))  # => 8.1 35.3
```

Con Ms = 1,65, el MG tiene que ser de al menos 8,1 dB y el MF de al menos 35,3°: los 9,6 dB y 52,5° reales cumplen. Ms es el número que usan los métodos de sintonía modernos (el capítulo 22 lo usa para comparar) porque resume la robustez en uno solo.

Hay una consecuencia incómoda de que S + T = 1, que demostró Hendrik Bode en 1945: para una planta estable con algo de retardo o un exceso de polos sobre ceros de al menos dos, el área bajo log|S(jω)| es cero. Si el lazo atenúa las perturbaciones lentas (|S| < 1, el área negativa), por fuerza las **amplifica** en alguna banda más alta (|S| > 1). Es el **efecto colchón de agua** (*waterbed effect*): puedes empujar la sensibilidad hacia abajo en una zona, pero sale por otra. Lo único que puedes elegir es dónde y cuánto, y Ms dice cuánto.

## Lo que los márgenes no dicen

Un margen está calculado sobre un modelo, y conviene saber qué del mundo real no recoge:

- **El modelo es aproximado.** El FOPDT de la planta térmica es pesimista respecto a la planta de dos polos de la que salió: un polo retrasa como mucho 90°, un retardo sigue retrasando sin límite. Con la planta de dos polos, el mismo PI tiene 56° de margen y un margen de ganancia infinito (su fase nunca llega a −180°). Pero la planta real tiene más retrasos que el modelo de dos polos (el muestreo, el cálculo, la conducción del calor por el aluminio) y el FOPDT, al agruparlos en θ, se acerca más a lo que verás en la mesa. Para un lazo de control, un modelo que miente a favor de la estabilidad es peor que uno que miente en contra.
- **La planta cambia.** Un margen de ganancia de 9,6 dB cubre un cambio de K de hasta 3 veces; un margen de retardo de 27 s cubre que el sensor vaya bastante más lento. Pregúntate cuánto puede cambiar tu planta y comprueba los márgenes en el peor caso, como hacía el capítulo 19 de *Potencia* con la carga.
- **Las no linealidades.** La saturación del actuador no cambia la estabilidad en pequeña señal, pero un lazo inestable con un actuador limitado no explota: oscila con una amplitud fija, un **ciclo límite** (la avería del capítulo 20). Y al revés, un lazo estable puede entrar en ciclo límite por la cuantificación del ADC y del PWM (capítulo 21 de *Potencia*) o por una zona muerta (la fricción seca del motor, capítulo 19).
- **El muestreo.** Un controlador digital añade medio periodo de retardo por el retenedor y otro periodo si aplica la acción en la muestra siguiente. Con la planta térmica, a 1 s por muestra, es 1,5 s: un 6 % del margen de retardo. Con el motor, a 1 kHz, 1,5 ms es mucho, como se ve enseguida.

## El motor: un lazo de velocidad

El motor de referencia identificado en el capítulo 19 es mucho más rápido: G(s) = 45,3·e^(−0,565·10⁻³·s)/(0,0138·s + 1) rad/s por voltio. Un controlador digital a 1 kHz añade 1,5 ms de retardo (medio periodo del retenedor y uno de cálculo), casi tres veces el de la planta. Un PI que cancele el polo de la planta (Ti = τ = 13,8 ms, una receta que el capítulo 22 justifica) deja L(s) = Kp·45,3·e^(−θs)/(Ti·s): un integrador con retardo, cuyo cruce está en ωc = Kp·45,3/Ti y cuyo margen de fase es 90° − ωc·θ:

```python
THETA_MOT = 0.565e-3 + 1.5e-3                         # planta más muestreo a 1 kHz

def lazo_motor(w, kp, ti=13.8e-3):
    s = 1j * w
    return kp * (1 + 1 / (ti * s)) * 45.3 * cmath.exp(-THETA_MOT * s) / (13.8e-3 * s + 1)

print([tuple(round(x, 1) for x in margenes(lambda w, k=k: lazo_motor(w, k), 1, 1e5)) for k in (0.02, 0.05, 0.1)])  # => [(65.7, 82.2, 21.3, 1.1), (164.3, 70.6, 13.3, 1.4), (328.3, 51.2, 7.3, 1.9)]
```

Con Kp = 0,05 V por rad/s, el lazo cruza a 164 rad/s (26 Hz) con 70,6° de margen de fase y 13,3 dB de margen de ganancia; duplicando Kp, el cruce se duplica y el margen de fase baja a 51°. El margen de retardo con Kp = 0,05, unos 7,5 ms, explica por qué el lazo de velocidad de un motor se cierra a 1 kHz o más y el de la planta térmica cabe en una muestra por segundo: lo que importa es el retardo **relativo** a la velocidad del lazo.

## En la mesa

El margen de retardo se puede medir en la planta térmica sin tocar el montaje: basta con retrasar la medida en el firmware. Con la planta del capítulo 18 (no la toques, no la dejes sola, la fuente limitada a 1,3 A), programa el PI de referencia (Kp = 2 W/K, Ti = 120 s, integración condicional, una muestra por segundo) y añade una **cola circular** de N muestras entre la lectura del NTC y el controlador: el PID recibe la lectura de hace N segundos. Con la consigna en 45 °C y la planta asentada, sube la consigna a 47 °C y registra la respuesta. Repite con N = 0, 10, 20 y 25.

Lo esperado, del FOPDT simulado (la planta real tiene algo más de margen si su retardo es menor de 15 s):

| Retardo añadido | Esperado (FOPDT) | Qué mirar |
|---|---|---|
| 0 s | sobreoscilación de un 17 %, sin rebotes | — |
| 10 s | sobreoscilación mayor, un par de rebotes | el periodo de los rebotes |
| 20 s | varios rebotes que se apagan despacio | periodo cercano a 2π/ωc ≈ 3 min |
| 25 s | casi una oscilación mantenida | si crece, tu θ real es mayor de 15 s |

Si con 20 s ya oscila de forma mantenida, tu planta tiene más retardo que el modelo: tu θ más el añadido ya supera los 15 + 26,8 s. Es una forma barata de medir θ sin otro escalón. **Vigila la temperatura**: si la oscilación crece, corta (la integración condicional y el límite del 70 % la contienen, pero no te fíes).

## Avería

El lazo de la planta térmica, que tenía la sobreoscilación esperada, empieza a rebotar varias veces tras cada cambio de consigna después de una actualización del firmware. Comparando las versiones, el único cambio es que la lectura del NTC ahora pasa por una media móvil de 32 muestras «para quitar ruido».

<details class="ej" markdown="1">
<summary>¿Por qué ha perdido margen, y cuánto?</summary>

Una media móvil de N muestras es un filtro FIR (capítulo 14) con un retardo de grupo de (N − 1)/2 muestras: 15,5 s con N = 32 y una muestra por segundo. Eso es más de la mitad del margen de retardo del PI de referencia. Con el margen de fase de antes y el cruce de antes (la media apenas cambia |L| a 0,034 rad/s), el nuevo margen de fase es:

```python
print(round(mf - math.degrees(wc * 15.5), 1))  # => 22.1
```

Unos 22° de margen, la mitad: la sobreoscilación pasa del 17 % a más del 40 %, con varios rebotes. Calculado con el filtro de verdad (la media de 32 muestras no es exactamente un retardo puro; atenúa algo) da casi lo mismo. Soluciones, de mejor a peor: quitar la media y, si el ruido molesta, usar una de 4 muestras (1,5 s de retardo); filtrar con un primer orden de constante pequeña; o resintonizar el PI con el retardo nuevo incluido en θ (capítulo 22), aceptando un lazo más lento. La regla del capítulo 19: el retardo que metes en el firmware se suma al de la planta.
</details>

## Resumen

- El lazo cerrado es estable si todas las raíces de **1 + L(s) = 0** están en el semiplano izquierdo. Son los polos del lazo cerrado, no los de la planta.
- El **lugar de las raíces** dibuja cómo se mueven esos polos con la ganancia. Un retardo se aproxima con **Padé**, que pone ceros en el semiplano derecho; el de primer orden da Ku = 8,2 W/K para la planta térmica, el de segundo, 6,46 (el valor exacto, 6,41).
- **Nyquist** trabaja con el retardo exacto: el lazo es estable si L(jω) no rodea el −1. Para la planta térmica con un P, **Ku = 6,41 W/K** y **Tu = 58,8 s**.
- **Margen de ganancia**: 1/|L| donde la fase vale −180°. **Margen de fase**: 180° más la fase en el cruce. Objetivos: 45°–60° y 6–10 dB. El PI de referencia: 52,5° y 9,6 dB, con ωc = 0,034 rad/s.
- **Margen de retardo** = MF/ωc: 26,8 s para el PI de referencia, comprobado en simulación. El retardo limita el ancho de banda: ωc ≤ π/(4θ) para 45° con un integrador.
- **Sensibilidad máxima** Ms = 1/(distancia mínima a −1), de 1,2 a 2. Acota los dos márgenes; 1,65 para el PI de referencia. Por el **efecto colchón de agua**, atenuar unas frecuencias amplifica otras.
- Los márgenes valen para el modelo: compruébalos en el peor caso de la planta, cuenta los retardos del muestreo y recuerda que la saturación convierte la inestabilidad en un **ciclo límite**.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Calcula los márgenes del PI de Kp = 4 W/K y Ti = 120 s con el FOPDT y con la planta de dos polos. ¿Por qué son tan distintos, y en cuál confiarías?</summary>

```python
def g_dos_polos(w):
    s = 1j * w
    return 5.0 / ((300 * s + 1) * (15 * s + 1))

print([round(x, 1) for x in margenes(lambda w: pi_s(w, 4.0, 120.0) * g_planta(w))])  # => [0.1, 28.0, 3.6, 3.4]
print([round(x, 2) for x in margenes(lambda w: pi_s(w, 4.0, 120.0) * g_dos_polos(w))])  # => [0.05, 46.25, inf, 1.55]
```

Con el FOPDT, 28° de margen de fase y 3,6 dB de margen de ganancia: muy justo. Con la planta de dos polos, 46° y un margen de ganancia infinito, porque la fase de dos polos y un integrador nunca llega a −180°. La diferencia está a alta frecuencia: el polo del sensor retrasa como mucho 90° y el retardo equivalente, sin límite. En el capítulo 20, este PI se portó bien sobre la planta de dos polos (un 14 % de sobreoscilación); en la mesa, con los retrasos que el modelo de dos polos no tiene, estaría bastante peor. Para diseñar, el FOPDT es la opción prudente.
</details>

<details class="ej" markdown="1">
<summary>2. Con un controlador proporcional y el FOPDT de la planta térmica, ¿qué Kp da un margen de ganancia de 6 dB? ¿Qué error en régimen deja y qué margen de fase tiene?</summary>

Un margen de 6 dB es la mitad de la ganancia crítica (6 dB ≈ factor 2): Kp = Ku/2 ≈ 3,2 W/K, que es exactamente lo que proponía la regla proporcional de Ziegler y Nichols (capítulo 22), Kp = 0,5·Ku.

```python
kp6 = K_U / 2
_, mf6, mg6, ms6 = margenes(lambda w: kp6 * g_planta(w), w_max=1.0)
print(round(kp6, 2), round(1 / (1 + K_P * kp6), 3), round(mf6, 1), round(mg6, 1), round(ms6, 2))  # => 3.21 0.059 47.7 6.0 2.21
```

Con 3,2 W/K, el error en régimen es un 5,9 % del escalón (1/(1 + 16)), con 47,7° de margen de fase. Pero la sensibilidad máxima sube a 2,2, por encima de lo recomendable: la curva de Nyquist pasa cerca de −1 entre los dos puntos de los márgenes clásicos. Y un aumento de K al doble lo llevaría a oscilar. Es el dilema del proporcional del capítulo 18 en forma de márgenes: para reducir el error hay que subir Kp, y Ku pone el techo. El integrador del capítulo 20 resuelve el error sin necesitar tanto Kp.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA, para «hacer más rápido» el lazo de temperatura, propone muestrear cada 5 s en lugar de cada segundo, porque «así la medida es más estable» y «la planta es lenta de todos modos». ¿Es buena idea?</summary>

La planta es lenta, pero el lazo no tiene margen de sobra para regalar. Muestrear cada 5 s añade medio periodo de retenedor y, si la acción se aplica en la muestra siguiente, un periodo entero: 7,5 s de retardo en lugar de 1,5. Son 6 s más, que con ωc = 0,034 rad/s cuestan unos 12° de los 52,5° de margen de fase:

```python
print(round(math.degrees(wc * 6.0), 1))  # => 11.8
```

El lazo sigue siendo estable, pero con unos 41°, la sobreoscilación sube al 25 %. Y la medida no es «más estable» por muestrear menos: muestrear despacio no filtra el ruido, lo **repliega** (capítulo 12); para quitar ruido hay que promediar varias lecturas dentro del periodo. Lo razonable con esta planta es muestrear cada segundo o más deprisa y, si hace falta, filtrar poco (capítulo 19). La regla práctica: el periodo de muestreo, entre una décima y una vigésima parte de la constante de tiempo del lazo cerrado, o de 1/ωc.
</details>
