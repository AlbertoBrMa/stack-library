# Proyecto: simulador de un accionamiento

Este proyecto junta la parte de accionamientos en un programa que puedas leer de arriba abajo: las transformadas de Clarke y Park, el PMSM de referencia en ejes dq, un inversor trifásico promediado con su límite de tensión, los lazos PI de corriente con su desacoplo y el lazo de velocidad por encima. Al terminar tendrás un banco de pruebas en Python donde ver qué hace un FOC cuando la tensión se acaba, cuando le cuelgas una carga o cuando el integrador de un PI se dispara; y, al final, el lazo de corriente reescrito en C con aritmética entera, la forma que tiene dentro de un microcontrolador, comprobado contra el de Python.

Repasa el inversor y su modulación (capítulo 21), las transformadas (capítulo 23) y el FOC del PMSM (capítulo 24); del lado del control, el PI y el anti-windup (capítulos 20 y 24 de *Señales y control*) y la cascada (capítulo 25 de *Señales y control*).

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Escribe cada pieza, pasa las pruebas de su etapa y no sigas hasta que estén en verde: las etapas se apoyan unas en otras y un signo mal en la etapa 1 aparece como un motor que gira al revés en la 6. Las pistas plegadas dan el porqué, no el código. Cuando una prueba falle, imprime los números y compáralos con la cuenta a mano antes de tocar el código.

## Qué vas a construir

Un módulo con ocho piezas: las cuatro transformadas (`clarke`, `clarke_inv`, `park`, `park_inv`), la clase `Pmsm` (el motor), `Inversor`, `PI` y `Accionamiento` (los lazos), y la función `simular`, que lo une todo en el tiempo. Así se pide al gimbal de referencia que vaya a 100 rad/s y se le cuelga una carga a mitad del ensayo:

```py
motor = Pmsm()                                  # el PMSM de referencia: 5 Ω, 1,5 mH, 0,0045 V·s, p = 7
control = Accionamiento(motor, vdc=12.0, ts=1e-4, wc_i=2000.0, wc_w=200.0, iq_max=1.0)
traza = simular(motor, control, 0.2, w_ref=lambda t: 100.0,
                carga=lambda t: 0.02 if t >= 0.1 else 0.0)
print(max(traza["w"]), min(traza["w"][1000:]), traza["iq"][-1])
```

`simular` devuelve un diccionario de listas, una entrada por periodo de control: el tiempo `t`, la velocidad mecánica `w`, las corrientes `id` e `iq` del motor y `sat`, si el inversor estaba saturado.

![Diagrama de bloques del simulador. Arriba, el objeto Accionamiento: el PI de velocidad, que se ejecuta cada 10 periodos (1 kHz), compara la consigna w_ref con la velocidad y da iq_ref, limitada a ±1 A; los PI de corriente d y q, cada periodo de 100 µs, comparan las consignas id_ref = 0 e iq_ref con las corrientes medidas y, con el desacoplo, dan vd y vq; Park inversa con el ángulo eléctrico da vα y vβ. Esas tensiones entran en el Inversor promediado, con 12 V de bus, que las limita al hexágono y devuelve las tensiones de fase va, vb y vc. Abajo, el objeto Pmsm: Clarke y Park con el ángulo real convierten las tensiones de fase en vd y vq, y el modelo dq, integrado con Runge-Kutta en 10 subpasos de 10 µs, da id, iq, la velocidad w y el ángulo θ. Las corrientes de fase ia, ib e ic, el ángulo eléctrico p·θ y la velocidad vuelven al Accionamiento, como los mediría el firmware.](figures/26-simulator-structure.svg "El controlador solo ve lo que vería el firmware: corrientes de fase, ángulo y velocidad")

El reparto entre las piezas es el de un accionamiento real. El controlador no toca el estado interno del motor: recibe las tres corrientes de fase, el ángulo y la velocidad (lo que darían los sensores de corriente y el encoder) y devuelve tres tensiones de fase. Y el motor no sabe nada del controlador: recibe tensiones de fase y las proyecta él mismo en sus ejes con su ángulo real. Si las transformadas del controlador tienen un signo cambiado, el motor lo nota, como lo notaría el de verdad.

## Las pruebas

```python
import math
import random


def cerca(valor, referencia, tolerancia):
    return abs(valor - referencia) <= tolerancia


def comprobar(clarke, clarke_inv, park, park_inv, Pmsm, Inversor, PI, Accionamiento, simular):
    # Etapa 1: las transformadas (Clarke con el factor 2/3, que conserva la amplitud).
    assert all(cerca(x, y, 1e-12) for x, y in zip(clarke(1.0, -0.5, -0.5), (1.0, 0.0)))
    assert all(cerca(x, 0.0, 1e-12) for x in clarke(1.0, 1.0, 1.0)), "homopolar fuera"
    for th in (0.0, 0.7, 2.0, -2.5):
        fases = [math.cos(th - k * 2 * math.pi / 3) for k in range(3)]
        alfa, beta = clarke(*fases)
        assert cerca(alfa, math.cos(th), 1e-12) and cerca(beta, math.sin(th), 1e-12)
        d, q = park(alfa, beta, th)
        assert cerca(d, 1.0, 1e-12) and cerca(q, 0.0, 1e-12), "girando con el vector: quieto"
        assert all(cerca(x, y, 1e-12) for x, y in zip(clarke_inv(alfa, beta), fases))
        assert all(cerca(x, y, 1e-12) for x, y in zip(park_inv(d, q, th), (alfa, beta)))
    rng = random.Random(26)
    for _ in range(5):
        th, a, b = rng.uniform(-3, 3), rng.uniform(-1, 1), rng.uniform(-1, 1)
        v = clarke_inv(a, b)
        i = clarke_inv(rng.uniform(-1, 1), rng.uniform(-1, 1))
        vd, vq = park(*clarke(*v), th)
        i_d, i_q = park(*clarke(*i), th)
        assert cerca(1.5 * (vd * i_d + vq * i_q), sum(x * y for x, y in zip(v, i)), 1e-12)

    # Etapa 2: el PMSM de referencia en ejes dq.
    m = Pmsm()
    m.iq = 0.5
    assert cerca(m.par(), 0.023625, 1e-12), "1,5·p·λm·iq"
    m = Pmsm(j=1e9)                                       # rotor bloqueado
    for _ in range(300):
        m.paso(0.0, 2.0, 0.0, 1e-6)
    assert cerca(m.iq, 0.4 * (1 - math.exp(-1)), 1e-3), "63,2 % en L/R = 0,3 ms"
    m = Pmsm(j=1e9)
    m.w = 100.0                                           # girando, en cortocircuito
    for _ in range(5000):
        m.paso(0.0, 0.0, 0.0, 1e-6)
    assert cerca(m.id, -0.1267, 1e-4) and cerca(m.iq, -0.6034, 1e-4), "frena con la fcem"
    m = Pmsm()
    for _ in range(400000):
        m.paso(0.0, 6.0, 0.0, 5e-6)
    assert cerca(m.w, 183.40, 0.2), "6 V en q: la fcem y la caída en Ls limitan la velocidad"
    assert cerca(m.theta, 364.94, 0.5), "θ es la integral de ω"
    assert cerca(m.theta_e(), 7 * m.theta, 1e-9)
    ia, ib, ic = m.corrientes()
    assert cerca(ia + ib + ic, 0.0, 1e-12) and cerca(park(*clarke(ia, ib, ic), m.theta_e())[1], m.iq, 1e-12)

    # Etapa 3: el inversor promediado.
    inv = Inversor(12.0)
    assert all(cerca(x, y, 1e-12) for x, y in zip(inv.aplicar(3.0, 0.0), (3.0, -1.5, -1.5)))
    assert not inv.saturado and all(cerca(x, y, 1e-12) for x, y in zip(inv.ciclos, (0.6875, 0.3125, 0.3125)))
    for angulo, limite in ((0.0, 8.0), (math.pi / 6, 12 / math.sqrt(3))):
        v = inv.aplicar(10 * math.cos(angulo), 10 * math.sin(angulo))
        alfa, beta = clarke(*v)
        assert inv.saturado and cerca(math.hypot(alfa, beta), limite, 1e-9), "el hexágono"
        assert cerca(math.atan2(beta, alfa), angulo, 1e-9), "satura sin girar el vector"
        assert cerca(sum(v), 0.0, 1e-12) and min(inv.ciclos) >= 0.0 and max(inv.ciclos) <= 1.0

    # Etapa 4: el PI con anti-windup.
    pi = PI(2.0, 10.0, -1.0, 1.0)
    assert cerca(pi.paso(0.1, 0.01), 0.21, 1e-12)
    us = [pi.paso(1.0, 0.01) for _ in range(100)]
    assert max(us) == 1.0 and pi.integral <= 1.0, "satura y no integra hacia fuera"
    assert pi.paso(-0.3, 0.01) < 0.5, "sale de la saturación en cuanto cambia el error"

    # Etapa 5: los lazos de corriente (ωc = 2000 rad/s, Ts = 100 µs).
    m = Pmsm(j=1e9)
    tr = simular(m, Accionamiento(m), 0.003, None, iq_ref=lambda t: 0.5)
    assert len(tr["t"]) == 30 and cerca(tr["t"][-1], 0.0029, 1e-9)
    assert 0.30 <= tr["iq"][5] <= 0.38 and tr["iq"][15] >= 0.46, "un primer orden de 0,5 ms"
    assert max(tr["iq"]) <= 0.505 and cerca(tr["iq"][-1], 0.5, 0.005), "sin sobrepico"
    assert max(abs(x) for x in tr["id"]) < 1e-3
    m = Pmsm()
    tr = simular(m, Accionamiento(m), 0.1, None, iq_ref=lambda t: 0.1)
    assert max(abs(x) for x in tr["id"]) < 0.005, "el desacoplo mantiene id en cero girando"
    assert cerca(tr["iq"][-1], 0.1, 1e-3) and cerca(tr["w"][-1], 133.35, 1.0)

    # Etapa 6: el lazo de velocidad (ωc = 200 rad/s, Ti = 20 ms, a 1 kHz).
    m = Pmsm()
    tr = simular(m, Accionamiento(m), 0.1, lambda t: 100.0)
    t90 = tr["t"][next(k for k, w in enumerate(tr["w"]) if w >= 90.0)]
    assert 0.006 <= t90 <= 0.012 and max(tr["w"]) < 112.0 and cerca(tr["w"][-1], 100.0, 0.5)
    assert max(tr["iq"]) <= 1.01, "iq_ref limitada a 1 A"
    m = Pmsm()
    tr = simular(m, Accionamiento(m), 0.4, lambda t: 300.0 if t < 0.2 else 100.0)
    assert cerca(tr["w"][1999], 223.0, 2.0) and all(tr["sat"][1000:2000]), "se acaba la tensión"
    vuelta = next(k for k in range(2000, 4000) if abs(tr["w"][k] - 100.0) < 2.0)
    assert tr["t"][vuelta] - 0.2 < 0.03 and min(tr["w"][2000:]) > 80.0, "sin windup"
    m = Pmsm()
    tr = simular(m, Accionamiento(m), 0.2, lambda t: 100.0, carga=lambda t: 0.02 if t >= 0.1 else 0.0)
    assert 65.0 <= min(tr["w"][1000:]) <= 85.0 and cerca(tr["w"][-1], 100.0, 0.5)
    assert cerca(tr["iq"][-1], (0.02 + 1e-5 * 100.0) / 0.04725, 0.005), "la carga, en corriente"
    return "todas las pruebas superadas"
```

`comprobar` recibe tus nueve piezas. Las tolerancias son estrechas donde hay una respuesta exacta (las transformadas, el primer orden del rotor bloqueado, el inversor en la zona lineal) y más anchas donde el número depende de detalles legítimos de cómo integres. Las firmas que esperan las pruebas: `Pmsm(rs=5.0, ls=1.5e-3, lam=0.0045, p=7, j=3e-6, b=1e-5)` con los atributos `id`, `iq`, `w` (rad/s mecánicos) y `theta` (rad mecánicos) y los métodos `paso(vd, vq, carga, dt)`, `par()`, `theta_e()` y `corrientes()`; `Inversor(vdc)` con `aplicar(alfa, beta)` y los atributos `saturado` y `ciclos`; `PI(kp, ki, minimo, maximo)` con `paso(error, dt)` y el atributo `integral`; `Accionamiento(motor, vdc=12.0, ts=1e-4, wc_i=2000.0, wc_w=200.0, iq_max=1.0, n_vel=10)` con `corriente(id_ref, iq_ref, ia, ib, ic, theta_e, w)` y `paso(w_ref, ia, ib, ic, theta_e, w)`; y `simular(motor, control, t_fin, w_ref, carga=lambda t: 0.0, sub=10, iq_ref=None)`.

## Etapa 1: las transformadas

Escribe las cuatro funciones del capítulo 23 en la forma que conserva la amplitud: un sistema trifásico equilibrado de amplitud 1 da un vector αβ de módulo 1. Clarke pasa de tres fases a dos componentes en ejes fijos; Park las gira un ángulo θ para verlas desde unos ejes que giran con el rotor. Las inversas deshacen el camino. La última prueba de la etapa es la que más se olvida: con el factor 2/3, la potencia en ejes dq lleva un 1,5 delante, p = 1,5·(vd·id + vq·iq). Si te sale 1 en lugar de 1,5, tu Clarke es la que conserva la potencia (factor √(2/3)), que también existe, pero no es la del libro.

<details class="ej" markdown="1">
<summary>Pista: el signo de q</summary>

Park es una rotación de −θ: si el vector αβ forma un ángulo θ con el eje α, después de girarlo −θ queda sobre el eje d. Escrito con senos y cosenos, d = α·cos θ + β·sin θ y q = −α·sin θ + β·cos θ. Si pones el signo menos en la otra fila, el eje q te queda 90° por detrás de d en lugar de por delante, y todo lo que sigue funciona «casi»: la fcem aparece en −q, el par sale negativo con iq positiva y el motor gira al revés de lo pedido. La prueba del vector que gira con θ (d = 1 y q = 0) no detecta ese error; la de la potencia tampoco. Lo detecta la etapa 2, cuando la fcem tiene que frenar.
</details>

## Etapa 2: el motor en ejes dq

El PMSM de polos lisos en ejes dq son dos circuitos R-L acoplados por la velocidad, la fcem en el eje q y la ecuación mecánica (capítulos 18 y 24):

- Ls·did/dt = vd − Rs·id + ωe·Ls·iq
- Ls·diq/dt = vq − Rs·iq − ωe·Ls·id − ωe·λm
- J·dω/dt = 1,5·p·λm·iq − B·ω − T_carga, con ωe = p·ω, y dθ/dt = ω.

Integra los cuatro estados con Runge-Kutta de cuarto orden (el de *Señales y control*). `corrientes()` devuelve las corrientes de fase que mediría el firmware, con Park y Clarke inversas y el ángulo eléctrico real.

Las pruebas de la etapa son tres ensayos con solución conocida. Con el rotor bloqueado (J enorme), un escalón de tensión en q da un primer orden con L/R = 0,3 ms hacia V/R. Con el rotor girando a 100 rad/s y las fases en cortocircuito, el motor es un generador sobre su propia impedancia y frena: id e iq salen de resolver las dos ecuaciones eléctricas en régimen con vd = vq = 0. Y con 6 V en el eje q y sin carga, el motor acelera hasta que la fcem más las caídas igualan la tensión: 183,4 rad/s, no los 190,5 que da 6/(p·λm), porque a esa velocidad hay una id negativa que circula por Ls.

```python
R, L, LAM, WE = 5.0, 1.5e-3, 0.0045, 700.0        # el rotor a 100 rad/s: ωe = 700 rad/s
den = R**2 + (WE * L) ** 2
id_cc, iq_cc = -WE**2 * L * LAM / den, -WE * LAM * R / den
print(round(id_cc, 4), round(iq_cc, 4), round(1.5 * 7 * LAM * iq_cc * 1000, 1))  # => -0.1267 -0.6034 -28.5
print(round(6.0 / (7 * LAM), 1))  # => 190.5
```

En cortocircuito, el motor frena con 28,5 mN·m a 100 rad/s. Es el **frenado por cortocircuito** de los gimbal y de los patinetes cuando el controlador cierra los tres transistores de abajo: un freno gratis, que se debilita al bajar la velocidad.

<details class="ej" markdown="1">
<summary>Pista: Runge-Kutta con cuatro estados sin numpy</summary>

Escribe una función que, dado el estado como tupla (id, iq, ω, θ) y las entradas, devuelva la tupla de derivadas. Runge-Kutta la evalúa cuatro veces: en el estado actual, dos veces a medio paso (con las pendientes k1 y k2) y una al final (con k3), y combina las cuatro pendientes con pesos 1, 2, 2, 1 entre 6. Con `zip` y comprensiones de listas se escribe en cuatro líneas. Las tensiones se mantienen constantes durante el paso: es lo que hace el inversor entre dos actualizaciones del PWM.
</details>

## Etapa 3: el inversor promediado

El inversor real conmuta a 30 kHz o más; promediado sobre un periodo de PWM, cada rama da una tensión igual a su ciclo de trabajo por la tensión del bus (capítulo 21). El modelo promediado es lo que se usa para simular lazos de control: los detalles de la conmutación se pierden, pero el límite de tensión se conserva.

`aplicar(alfa, beta)` convierte el vector pedido en tres tensiones de fase, les suma una tensión común que centra la mayor y la menor (la inyección de mínimo y máximo, equivalente a la modulación vectorial SVPWM del capítulo 21), calcula los ciclos de trabajo (entre 0 y 1) y devuelve las tensiones fase-neutro del motor en estrella, que no ven la tensión común. Si la diferencia entre la fase mayor y la menor supera la tensión del bus, el vector no cabe: escala las tres fases por el mismo factor (así satura sin girar) y marca `saturado`.

![Gráfica del plano αβ con el hexágono de tensiones del inversor con 12 V de bus. Los seis vértices del hexágono, a 8 V del centro, están en 0°, 60°, 120°, 180°, 240° y 300°; el círculo inscrito tiene 6,93 V de radio, el máximo que se puede girar sin deformar la onda. Dos vectores pedidos de 10 V, uno a 0° y otro a 30°, quedan fuera; sus versiones saturadas, en la misma dirección, terminan en el borde del hexágono: 8 V a 0°, en un vértice, y 6,93 V a 30°, en el centro de un lado. Un vector de 3 V a 0°, dentro, pasa sin cambios.](figures/26-voltage-hexagon.svg "Lo que cabe en el inversor: un hexágono de 8 V de vértice con un círculo de 6,93 V dentro")

<details class="ej" markdown="1">
<summary>Pista: por qué la tensión común no cambia nada en el motor</summary>

Las tres fases van a un motor en estrella sin neutro conectado: la corriente de cada fase depende de las diferencias de tensión entre fases, y sumar lo mismo a las tres no cambia ninguna diferencia. El punto de estrella sube o baja con la tensión común y ya está. Por eso el inversor puede elegirla libremente para aprovechar mejor el bus: con la inyección que centra la mayor y la menor, cabe cualquier vector hasta el hexágono, un 15,5 % más que con la senoidal pura (6,93 V frente a 6 V de amplitud de fase). Las tensiones que devuelves son las que ve el motor: la tensión de cada rama menos la media de las tres.
</details>

## Etapa 4: el PI con anti-windup

Un PI en forma paralela, u = kp·e + ∫ki·e·dt, con un tope en la salida. Cuando la salida choca con el tope, la integral no debe seguir creciendo: si lo hiciera, al cambiar el error tardaría en «descargarse» y el lazo se pasaría de largo (el *windup* del capítulo 20 de *Señales y control*). Usa la pinza: calcula la integral candidata, y solo la aceptas si la salida con ella queda dentro de los topes; si no, la integral se queda como estaba.

<details class="ej" markdown="1">
<summary>Pista: la pinza y el error que cambia de signo</summary>

La regla «no integrar si la salida satura» es la más sencilla y la que piden las pruebas. Tiene un caso fino: si la salida está en el tope superior y el error se vuelve negativo, la integral candidata baja y la salida con ella queda dentro, así que se acepta: el PI empieza a salir de la saturación en el mismo paso. La prueba lo comprueba: tras 100 pasos saturado con error 1, un error de −0,3 da una salida por debajo de 0,5 (kp·e = −0,6 más una integral que nunca pasó de 1).
</details>

## Etapa 5: los lazos de corriente

`Accionamiento.corriente(...)` es un periodo del FOC del capítulo 24: Clarke y Park de las corrientes medidas con el ángulo eléctrico, los dos PI y la Park inversa hacia el inversor. Ajusta los PI con la cancelación del polo eléctrico: kp = Ls·ωc y ki = Rs·ωc. El cero del PI (en ki/kp = Rs/Ls) cae justo sobre el polo del motor, y la corriente responde como un primer orden de constante de tiempo 1/ωc: con ωc = 2000 rad/s, 0,5 ms. Topes de los PI: ±vdc/√3, el radio del círculo inscrito.

```python
wc = 2000.0
kp, ki = L * wc, R * wc
print(kp, ki, round(1000 / wc, 2), round(wc / (2 * math.pi)))  # => 3.0 10000.0 0.5 318
print(round(2 * math.pi / wc / 1e-4, 1))  # => 31.4
```

Tres voltios por amperio y 10.000 V/(A·s); el lazo tiene un ancho de banda de 318 Hz, y su periodo característico es 31 veces el de muestreo, suficiente para que la regla de cancelación funcione sin que el retardo de una muestra lo estropee. El capítulo 24 cruza más arriba, en 500 Hz (Kp = 4,71 V/A), con el retardo del muestreo dentro de la cuenta del margen; aquí el simulador aplica la tensión en el mismo periodo en que mide, sin ese retardo, y un cruce algo más bajo deja las pruebas lejos del límite. El método es el mismo: cambia `wc_i` y lo verás.

Además de los PI, el **desacoplo**: con el motor girando, la ecuación del eje d tiene un término ωe·Ls·iq que viene del eje q y la del q tiene ωe·Ls·id + ωe·λm. Si el controlador no los resta él, los PI tienen que descubrirlos como perturbaciones, con error mientras tanto. Súmale a vd el término −ωe·Ls·iq y a vq el +ωe·(Ls·id + λm), con las corrientes medidas y la velocidad medida: es una prealimentación (capítulo 25 de *Señales y control*), y con ella id no se mueve de cero aunque el motor acelere.

Después escribe `simular`: en cada periodo de control lee las corrientes de fase del motor, llama al controlador (con `corriente` si te dan `iq_ref`, con `paso` si no), guarda la traza, convierte las tensiones de fase a dq con el ángulo real y avanza el motor `sub` subpasos con esas tensiones.

<details class="ej" markdown="1">
<summary>Pista: por qué la corriente llega al 69 % a los 0,5 ms y no al 63,2 %</summary>

Porque el controlador es discreto: calcula una tensión cada 100 µs y la mantiene. En el primer periodo, el error es 0,5 A entero y la tensión es kp·0,5 + ki·0,5·Ts = 1,5 + 0,5 = 2 V, más que lo que daría el primer orden continuo en el instante inicial. El resultado es un primer orden «adelantado» medio periodo de muestreo. La prueba acepta entre 0,30 y 0,38 A: lo que importa es que no haya sobrepico (sin cancelación, o con kp demasiado alta, aparece) y que a los 1,5 ms esté por encima del 92 %.
</details>

## Etapa 6: el lazo de velocidad

`Accionamiento.paso(...)` añade el lazo de velocidad: cada `n_vel` periodos (1 kHz con los valores por defecto), un PI con la velocidad medida da `iq_ref`, limitada a ±`iq_max`. La planta que ve, con el lazo de corriente diez veces más rápido, es casi un integrador: ω/iq = Kt/(J·s), con Kt = 1,5·p·λm = 0,04725 N·m/A. Para un cruce en ωc,w = 200 rad/s, kp = J·ωc,w/Kt, y el cero del PI una octava por debajo del cruce, en ωc,w/4 (Ti = 20 ms):

```python
J, KT, WC_W = 3e-6, 1.5 * 7 * 0.0045, 200.0
kp_w = J * WC_W / KT
print(round(kp_w, 4), round(kp_w * WC_W / 4, 3), round(1 / (WC_W / 4) * 1000))  # => 0.0127 0.635 20
print(round(KT * 1.0 / J))  # => 15750
```

Con 1 A, el rotor acelera a 15.750 rad/s²: de 0 a 100 rad/s en 6,3 ms si la corriente estuviera en el tope todo el rato. Las pruebas de esta etapa son tres ensayos con sus números:

- Un escalón a 100 rad/s: llega al 90 % en unos 9 ms con un sobrepico de un 7 %, con la corriente en el tope durante la aceleración.
- La consigna a 300 rad/s, que el inversor no puede dar: la velocidad se queda en unos 223 rad/s, el inversor saturado; luego la consigna baja a 100 y el lazo tiene que volver sin un bajón grande. Aquí se ve si el anti-windup funciona en los tres PI.
- Una carga de 0,02 N·m a 100 rad/s: la velocidad cae y vuelve; en régimen, la corriente es la que da el par de la carga más el de la fricción.

![Dos gráficas frente al tiempo, de 0 a 0,4 s, del ensayo de saturación simulado. Arriba, la velocidad: la consigna, discontinua, está en 300 rad/s hasta 0,2 s y luego en 100; la velocidad sube hasta 191 rad/s en 20 ms y se acerca a 223 rad/s, el límite de tensión, sin alcanzar la consigna; al bajar la consigna, cae a 100 rad/s en unos 11 ms con un bajón hasta 89 rad/s. Abajo, la corriente iq, promediada en cada milisegundo: toca el tope de 1 A al arrancar, baja enseguida, porque la fcem se come la tensión disponible, hasta unos 0,05 A, va a −1 A en la frenada y vuelve a unos 0,02 A. Una franja sombreada marca el intervalo con el inversor saturado, de los 4 ms a los 200 ms.](figures/26-saturation-run.svg "Sin tensión no hay corriente: el lazo de velocidad satura, y el anti-windup decide cómo sale")

<details class="ej" markdown="1">
<summary>Pista: por qué satura a 223 rad/s y no a 190</summary>

A 223 rad/s, la fcem es p·λm·ω = 7·0,0045·223 = 7,0 V, más que los 6,93 V del círculo inscrito: el motor va más deprisa de lo que permitiría la tensión con id = 0. Lo que pasa es que el PI del eje q está en su tope y el inversor recorta el vector hacia el hexágono (8 V en las direcciones de los vértices), y además el desacoplo pide vd = −ωe·Ls·iq, que con iq pequeña es poco. A esa velocidad el vector de tensión ya no apunta solo en q y aparece una pequeña id que debilita el campo, igual que en la etapa 2. Los PI de corriente están saturados, los de velocidad también, y ninguno debe acumular integral mientras tanto: es la prueba del bajón al volver a 100 rad/s.
</details>

## Para ir más allá

- **Debilitamiento de campo**: cuando el inversor satura, pide id negativa (con un PI que mire cuánto se sale el vector del círculo) y mira hasta dónde sube ahora la velocidad máxima con 12 V, y cuánta corriente cuesta.
- **El retardo real**: el firmware mide en un instante y aplica la tensión en el periodo siguiente. Añade un periodo de retardo en `simular` y mira cuánto tienes que bajar ωc para que la corriente no oscile.
- **El inversor conmutado**: sustituye el promedio por las tres ramas conmutando a 31,37 kHz, con un subpaso de 1 µs, y mira el rizado de la corriente. Añade tiempos muertos de 1 µs y mira la distorsión cerca de los pasos por cero de cada fase.
- **El motor de inducción**: escribe una clase `Induccion` con los cuatro estados eléctricos del capítulo 25 y el IFOC, y repite el ensayo de τr mal estimada.
- **Sin sensor**: quita el ángulo del encoder y pásale al controlador el que estima el observador del capítulo 25.

## Solución

<details class="ej" markdown="1">
<summary>La solución completa, en Python y el lazo de corriente en C</summary>

```python
RAIZ3 = math.sqrt(3)


def clarke(a, b, c):
    return (2 * a - b - c) / 3, (b - c) / RAIZ3


def clarke_inv(alfa, beta):
    return alfa, -alfa / 2 + RAIZ3 / 2 * beta, -alfa / 2 - RAIZ3 / 2 * beta


def park(alfa, beta, theta):
    co, si = math.cos(theta), math.sin(theta)
    return alfa * co + beta * si, -alfa * si + beta * co


def park_inv(d, q, theta):
    co, si = math.cos(theta), math.sin(theta)
    return d * co - q * si, d * si + q * co


class Pmsm:
    """El PMSM de polos lisos en ejes dq; ω y θ mecánicos."""

    def __init__(self, rs=5.0, ls=1.5e-3, lam=0.0045, p=7, j=3e-6, b=1e-5):
        self.rs, self.ls, self.lam, self.p, self.j, self.b = rs, ls, lam, p, j, b
        self.id = self.iq = self.w = self.theta = 0.0

    def par(self):
        return 1.5 * self.p * self.lam * self.iq

    def theta_e(self):
        return self.p * self.theta

    def corrientes(self):
        return clarke_inv(*park_inv(self.id, self.iq, self.theta_e()))

    def _derivadas(self, x, vd, vq, carga):
        i_d, i_q, w, _ = x
        we = self.p * w
        return ((vd - self.rs * i_d + we * self.ls * i_q) / self.ls,
                (vq - self.rs * i_q - we * self.ls * i_d - we * self.lam) / self.ls,
                (1.5 * self.p * self.lam * i_q - self.b * w - carga) / self.j,
                w)

    def paso(self, vd, vq, carga, dt):
        x = (self.id, self.iq, self.w, self.theta)
        k1 = self._derivadas(x, vd, vq, carga)
        k2 = self._derivadas([a + dt / 2 * k for a, k in zip(x, k1)], vd, vq, carga)
        k3 = self._derivadas([a + dt / 2 * k for a, k in zip(x, k2)], vd, vq, carga)
        k4 = self._derivadas([a + dt * k for a, k in zip(x, k3)], vd, vq, carga)
        self.id, self.iq, self.w, self.theta = (a + dt / 6 * (r1 + 2 * r2 + 2 * r3 + r4)
                                                for a, r1, r2, r3, r4 in zip(x, k1, k2, k3, k4))


class Inversor:
    """Inversor trifásico promediado con inyección de mínimo y máximo (equivale a SVPWM)."""

    def __init__(self, vdc):
        self.vdc = vdc
        self.saturado = False
        self.ciclos = (0.5, 0.5, 0.5)

    def aplicar(self, alfa, beta):
        fases = clarke_inv(alfa, beta)
        amplitud = max(fases) - min(fases)
        self.saturado = amplitud > self.vdc
        if self.saturado:                              # escala las tres: no gira el vector
            fases = [v * self.vdc / amplitud for v in fases]
        comun = -(max(fases) + min(fases)) / 2
        self.ciclos = tuple(0.5 + (v + comun) / self.vdc for v in fases)
        media = sum(self.ciclos) / 3
        return tuple(self.vdc * (d - media) for d in self.ciclos)


class PI:
    """PI paralelo con tope y pinza: la integral solo avanza si la salida queda dentro."""

    def __init__(self, kp, ki, minimo, maximo):
        self.kp, self.ki, self.minimo, self.maximo = kp, ki, minimo, maximo
        self.integral = 0.0

    def paso(self, error, dt):
        candidata = self.integral + self.ki * error * dt
        u = self.kp * error + candidata
        if self.minimo <= u <= self.maximo:
            self.integral = candidata
            return u
        return min(max(self.kp * error + self.integral, self.minimo), self.maximo)


class Accionamiento:
    """FOC del PMSM: corriente cada ts y velocidad cada n_vel periodos."""

    def __init__(self, motor, vdc=12.0, ts=1e-4, wc_i=2000.0, wc_w=200.0, iq_max=1.0, n_vel=10):
        self.m, self.ts, self.n_vel = motor, ts, n_vel
        self.inversor = Inversor(vdc)
        vmax = vdc / RAIZ3
        self.pi_d = PI(motor.ls * wc_i, motor.rs * wc_i, -vmax, vmax)
        self.pi_q = PI(motor.ls * wc_i, motor.rs * wc_i, -vmax, vmax)
        kp_w = motor.j * wc_w / (1.5 * motor.p * motor.lam)
        self.pi_w = PI(kp_w, kp_w * wc_w / 4, -iq_max, iq_max)
        self.iq_ref = 0.0
        self.k = 0

    def corriente(self, id_ref, iq_ref, ia, ib, ic, theta_e, w):
        i_d, i_q = park(*clarke(ia, ib, ic), theta_e)
        we = self.m.p * w
        vd = self.pi_d.paso(id_ref - i_d, self.ts) - we * self.m.ls * i_q
        vq = self.pi_q.paso(iq_ref - i_q, self.ts) + we * (self.m.ls * i_d + self.m.lam)
        return self.inversor.aplicar(*park_inv(vd, vq, theta_e))

    def paso(self, w_ref, ia, ib, ic, theta_e, w):
        if self.k % self.n_vel == 0:
            self.iq_ref = self.pi_w.paso(w_ref - w, self.ts * self.n_vel)
        self.k += 1
        return self.corriente(0.0, self.iq_ref, ia, ib, ic, theta_e, w)


def simular(motor, control, t_fin, w_ref, carga=lambda t: 0.0, sub=10, iq_ref=None):
    traza = {"t": [], "w": [], "id": [], "iq": [], "sat": []}
    dt = control.ts / sub
    for n in range(round(t_fin / control.ts)):
        t = n * control.ts
        medidas = (*motor.corrientes(), motor.theta_e(), motor.w)
        if iq_ref is None:
            fases = control.paso(w_ref(t), *medidas)
        else:
            fases = control.corriente(0.0, iq_ref(t), *medidas)
        for clave, valor in (("t", t), ("w", motor.w), ("id", motor.id), ("iq", motor.iq),
                             ("sat", control.inversor.saturado)):
            traza[clave].append(valor)
        vd, vq = park(*clarke(*fases), motor.theta_e())
        for _ in range(sub):
            motor.paso(vd, vq, carga(t), dt)
    return traza


print(comprobar(clarke, clarke_inv, park, park_inv, Pmsm, Inversor, PI, Accionamiento, simular))  # => todas las pruebas superadas
```

Los números de los ensayos que las pruebas dan por buenos, para que compares los tuyos:

```python
m = Pmsm(j=1e9)
tr = simular(m, Accionamiento(m), 0.003, None, iq_ref=lambda t: 0.5)
print(round(tr["iq"][5], 4), round(tr["iq"][15], 4), round(tr["iq"][-1], 4))  # => 0.3454 0.4772 0.4982
m = Pmsm()
tr = simular(m, Accionamiento(m), 0.1, lambda t: 100.0)
t90 = tr["t"][next(k for k, w in enumerate(tr["w"]) if w >= 90.0)]
print(round(t90 * 1000, 1), round(max(tr["w"]), 1), round(tr["w"][-1], 2))  # => 8.6 107.0 100.04
m = Pmsm()
tr = simular(m, Accionamiento(m), 0.4, lambda t: 300.0 if t < 0.2 else 100.0)
print(round(tr["w"][1999], 1), round(min(tr["w"][2000:]), 1))  # => 223.0 88.9
m = Pmsm()
tr = simular(m, Accionamiento(m), 0.2, lambda t: 100.0, carga=lambda t: 0.02 if t >= 0.1 else 0.0)
print(round(min(tr["w"][1000:]), 1), round(tr["iq"][-1], 4))  # => 74.3 0.4447
```

Detalles que merece la pena mirar:

- **El controlador solo ve fases.** `simular` le pasa al controlador las tres corrientes de fase y el ángulo, no `motor.id` ni `motor.iq`. Así, un error en `clarke` o en `park` del controlador no queda escondido por una simplificación: el motor proyecta las tensiones con sus propias transformadas y con el ángulo real.
- **El 69 % y no el 63,2 %.** El primer periodo del PI aplica la tensión entera de kp·e + ki·e·Ts. Un controlador discreto con cancelación de polo se comporta como un primer orden adelantado medio periodo; si ωc fuera una fracción mayor de la frecuencia de muestreo, aparecería sobrepico.
- **El bajón de la carga.** Con 0,02 N·m, la velocidad cae 26 rad/s. Parece mucho para un lazo de 200 rad/s, pero la inercia del gimbal es diminuta: la carga sola lo frena a 6700 rad/s², y en los 5 ms que tarda el PI en reaccionar ya ha perdido 30 rad/s. Más ancho de banda del lazo de velocidad exige más ancho de banda del de corriente y una medida de velocidad mejor: es la cascada del capítulo 25 de *Señales y control* con sus números.
- **La saturación, en dos sitios.** Los PI de corriente tienen tope en ±vdc/√3 por eje, y el inversor recorta el vector al hexágono. Con el vector saturado, el inversor aplica menos de lo que el PI cree, y el PI, si no tuviera la pinza, acumularía integral. Un tope por eje es una simplificación: un firmware cuidadoso limita el módulo del vector (dando prioridad a vd, que controla id) y le pasa al PI el valor realmente aplicado.

### El lazo de corriente en C

El mismo lazo, en la forma que tendría en un microcontrolador sin coma flotante: corrientes y tensiones en Q15 (32.768 son 2 A o 12 V), el ángulo en 16 bits (65.536, una vuelta eléctrica, que se desborda solo al dar la vuelta), senos con una tabla de 256 entradas y los PI con las ganancias en Q12. El motor, simulado en `double` con pasos de 1 µs, con el rotor bloqueado en 1 rad eléctrico y luego girando a 700 rad/s eléctricos, con y sin desacoplo:

```c
#include <math.h>
#include <stdint.h>
#include <stdio.h>

#define PI_ 3.14159265358979323846
// Escalas Q15: 32768 = 2 A en las corrientes y 12 V en las tensiones; ángulo eléctrico en
// 16 bits (65536 = una vuelta); senos en Q15 con una tabla de 256 entradas.
#define I_FS 2.0
#define V_FS 12.0
#define KP_Q12 2048            // Ls·ωc = 3 V/A, por I_FS/V_FS: 0,5 en Q12
#define KI_Q12 683             // Rs·ωc·Ts = 1 V/A por muestra, por I_FS/V_FS: 0,1667 en Q12
#define V_MAX 18919            // 12/√3 V en Q15
#define INV_RAIZ3 18919        // 1/√3 en Q15
#define L_Q20 262              // Ls·I_FS/V_FS en Q20, por rad/s
#define LAM_Q10 12583          // λm/V_FS·32768 en Q10, por rad/s

static int16_t SENO[256];

static int16_t seno(uint16_t a) { return SENO[a >> 8]; }
static int16_t coseno(uint16_t a) { return SENO[(uint16_t)(a + 16384) >> 8]; }
static int32_t acotar(int32_t x, int32_t lo, int32_t hi) { return x < lo ? lo : (x > hi ? hi : x); }

typedef struct { int32_t integral; } pi_t;

// PI en Q15 con la integral pinzada: no integra si la salida queda fuera de los topes.
static int16_t pi_paso(pi_t *pi, int16_t error) {
    int32_t p = ((int32_t)KP_Q12 * error) >> 12;
    int32_t candidata = pi->integral + (((int32_t)KI_Q12 * error) >> 12);
    if (p + candidata > V_MAX || p + candidata < -V_MAX)
        return (int16_t)acotar(p + pi->integral, -V_MAX, V_MAX);
    pi->integral = candidata;
    return (int16_t)(p + candidata);
}

typedef struct { pi_t d, q; int desacoplo; } lazo_t;

// Un periodo del lazo: ia e ib medidas (Q15), ángulo y velocidad eléctricos; devuelve vα y vβ.
static void lazo_corriente(lazo_t *c, int16_t iq_ref, int16_t ia, int16_t ib, uint16_t th,
                           int16_t we, int16_t *va, int16_t *vb) {
    int32_t alfa = ia, beta = (((int32_t)ia + 2 * (int32_t)ib) * INV_RAIZ3) >> 15;
    int32_t co = coseno(th), si = seno(th);
    int16_t id = (int16_t)((alfa * co + beta * si) >> 15);
    int16_t iq = (int16_t)((-alfa * si + beta * co) >> 15);
    int32_t vd = pi_paso(&c->d, (int16_t)(0 - id));
    int32_t vq = pi_paso(&c->q, (int16_t)(iq_ref - iq));
    if (c->desacoplo) {
        vd -= ((((int32_t)we * iq) >> 10) * L_Q20) >> 10;
        vq += ((((int32_t)we * id) >> 10) * L_Q20 >> 10) + (((int32_t)we * LAM_Q10) >> 10);
    }
    vd = acotar(vd, -V_MAX, V_MAX);
    vq = acotar(vq, -V_MAX, V_MAX);
    *va = (int16_t)((vd * co - vq * si) >> 15);
    *vb = (int16_t)((vd * si + vq * co) >> 15);
}

// 3 ms de ensayo con iq_ref = 0,5 A y el rotor a we rad/s eléctricos (arrastrado: no acelera).
static void ensayo(double we, int desacoplo, double iq_en[31], double *id_peor) {
    const double RS = 5.0, LS = 1.5e-3, LAM = 0.0045;
    double id = 0, iq = 0, th = 1.0;
    lazo_t c = {{0}, {0}, desacoplo};
    *id_peor = 0;
    for (int n = 0; n <= 30; n++) {
        iq_en[n] = iq;
        if (fabs(id) > *id_peor) *id_peor = fabs(id);
        double ia = id * cos(th) - iq * sin(th);                   // Park y Clarke inversas
        double ib = -ia / 2 + sqrt(3) / 2 * (id * sin(th) + iq * cos(th));
        int16_t va, vb;
        lazo_corriente(&c, (int16_t)lround(0.5 / I_FS * 32768),
                       (int16_t)lround(ia / I_FS * 32768), (int16_t)lround(ib / I_FS * 32768),
                       (uint16_t)lround(fmod(th, 2 * PI_) / (2 * PI_) * 65536), (int16_t)we, &va, &vb);
        double alfa = va * V_FS / 32768, beta = vb * V_FS / 32768;
        for (int k = 0; k < 100; k++) {                           // 100 µs en pasos de 1 µs
            double vd = alfa * cos(th) + beta * sin(th), vq = -alfa * sin(th) + beta * cos(th);
            double did = (vd - RS * id + we * LS * iq) / LS;
            double diq = (vq - RS * iq - we * LS * id - we * LAM) / LS;
            id += did * 1e-6;
            iq += diq * 1e-6;
            th += we * 1e-6;
        }
    }
}

int main(void) {
    for (int k = 0; k < 256; k++) SENO[k] = (int16_t)lround(32767.0 * sin(2 * PI_ * k / 256));
    double iq[31], id_peor;
    ensayo(0.0, 1, iq, &id_peor);
    printf("bloqueado: %.1f %.1f %.1f mA\n", 1000 * iq[5], 1000 * iq[15], 1000 * iq[30]);  // => bloqueado: 345.4 477.1 498.2 mA
    ensayo(700.0, 1, iq, &id_peor);
    printf("con desacoplo: iq %.1f %.1f mA, |id| hasta %.1f mA\n", 1000 * iq[5], 1000 * iq[30], 1000 * id_peor);  // => con desacoplo: iq 346.9 498.4 mA, |id| hasta 29.4 mA
    ensayo(700.0, 0, iq, &id_peor);
    printf("sin desacoplo: iq %.1f %.1f mA, |id| hasta %.1f mA\n", 1000 * iq[5], 1000 * iq[30], 1000 * id_peor);  // => sin desacoplo: iq 61.1 495.6 mA, |id| hasta 48.8 mA
    return 0;
}
```

Con el rotor bloqueado, el lazo en enteros da 345,4, 477,1 y 498,2 mA, lo mismo que el de Python (0,3454, 0,4772 y 0,4982 A) salvo una décima de miliamperio en el segundo: la cuantificación de los Q15 y del ángulo de la tabla apenas se nota. Girando a 700 rad/s eléctricos (100 rad/s en el eje), con el desacoplo la corriente de par responde igual que parado (346,9 mA a los 0,5 ms) y id no pasa de 29 mA; esos 29 mA vienen de que la tensión se mantiene fija en αβ durante 100 µs mientras el rotor gira 4° eléctricos, y un firmware fino los quita adelantando el ángulo de la Park inversa medio periodo. Sin desacoplo, los PI tienen que encontrar solos los 3,15 V de la fcem a base de integral: a los 0,5 ms la corriente de par va por 61 mA en lugar de 347, y solo a los 3 ms se recupera. Para el lazo de velocidad de encima, eso es un retardo de un par de milisegundos que no estaba en el diseño.

Tres detalles del código entero. Los productos de dos Q15 dan un Q30 que cabe en 32 bits con signo; el de la velocidad por la corriente por la inductancia no cabría (700·16.000·262 son unos 3·10⁹), y por eso se desplaza en dos veces. La tabla de senos se indexa con los 8 bits altos del ángulo, y el coseno es el mismo seno con un cuarto de vuelta sumado: un `uint16_t` que da la vuelta solo. Y la pinza del PI compara la salida antes de recortarla, como en Python: copiar el anti-windup «a ojo» de un PI de coma flotante a uno entero es donde más fallos se cuelan, porque cualquier desbordamiento silencioso en la integral lo convierte en un PI que, en lugar de saturar, cambia de signo.
</details>
