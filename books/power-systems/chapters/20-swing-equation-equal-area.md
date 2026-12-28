# La ecuación de oscilación y el criterio de las áreas iguales

Hasta ahora la red ha estado quieta: el flujo de cargas (capítulos 8 a 12) busca un punto de equilibrio y los cortocircuitos (capítulos 13 a 16) calculan corrientes en el primer instante, como si los rotores no se movieran. Pero los rotores se mueven. Cuando una falta hunde la tensión durante unas décimas de segundo, los alternadores dejan de poder entregar su potencia, la turbina sigue empujando y el rotor acelera. Si las protecciones del capítulo 18 despejan a tiempo, el rotor vuelve; si tardan demasiado, el alternador pierde el sincronismo y su propia protección lo desconecta, con lo que la red pierde de golpe su generación. Esa pregunta, ¿vuelve o no vuelve?, es la **estabilidad transitoria**, y es la que dicta cuánto pueden tardar las protecciones y cuánta potencia puede llevar una línea.

El capítulo 17 de *Máquinas eléctricas y accionamientos* presentó la ecuación de oscilación y calculó un tiempo crítico de despeje en el caso más sencillo: falta en bornes, potencia eléctrica nula durante la falta y la red igual antes y después. Aquí vas a deducir la ecuación con cuidado (sobre todo, con qué base está `H`), a plantear el criterio de las áreas iguales cuando la red cambia al despejar, a ver por qué en el caso general no hay fórmula para el tiempo y a integrar la ecuación con Runge-Kutta, comprobando el integrador contra la energía que debe conservar. Es la base de los tres capítulos siguientes: la red de nueve nudos del 21, la frecuencia del 22 y las oscilaciones del 23.

## Del par en el eje a la ecuación de oscilación

El rotor de un alternador y la turbina que lo mueve forman un sólido que gira. Su ecuación es la de cualquier eje (capítulo 9 de *Electrónica de potencia*, con el motor de continua):

```text
J · dωm/dt = Tm − Te
```

con `J` el momento de inercia del conjunto (kg·m²), `ωm` la velocidad mecánica (rad/s), `Tm` el par de la turbina y `Te` el par electromagnético que hace el alternador. Para la red, esta forma es incómoda: los pares se miden en N·m, la velocidad en rad/s mecánicos y cada máquina tiene su tamaño. Se hacen tres cambios.

El primero, pasar de pares a potencias. Multiplicando por la velocidad, `ωm·Tm = Pm` y `ωm·Te = Pe`. Como la velocidad apenas se separa de la de sincronismo durante un transitorio (unas décimas de hercio sobre 50), se aproxima `ωm ≈ ωsm` en el factor que multiplica.

El segundo, medir el rotor por su **ángulo de carga** δ respecto a una referencia que gira a la velocidad de sincronismo. Si el rotor va un poco más deprisa, δ crece; la derivada de δ es la diferencia de velocidad, en radianes eléctricos (los de la tensión: un alternador con `p` pares de polos recorre `p` radianes eléctricos por cada radián mecánico).

El tercero, por unidad. La energía cinética del rotor a la velocidad nominal, dividida por la potencia nominal de la máquina, es la **constante de inercia** `H`, en segundos:

```text
H = ½ · J · ωsm² / Sn
```

Con todo ello queda la **ecuación de oscilación** (*swing equation*):

```text
(2H / ωs) · d²δ/dt² = Pm − Pe          (Pm y Pe en p.u., ωs = 2π·f en rad/s eléctricos)
```

Que `H` esté en segundos tiene una lectura física: es el tiempo que la máquina podría entregar su potencia nominal solo con la energía de su rotor. Un turboalternador grande anda por unos pocos segundos; uno hidráulico, más lento y con un rotor más ancho, puede tener menos. Para fijar órdenes de magnitud, una máquina de ejemplo de 500 MVA a 3000 rpm con `H` = 4 s:

```python
import cmath
import math

S_N, H_EJ, RPM = 500e6, 4.0, 3000
w_m = RPM * 2 * math.pi / 60                 # rad/s mecánicos
J = 2 * H_EJ * S_N / w_m**2
print(round(J), "kg·m²;", round(H_EJ * S_N / 1e9, 1), "GJ")  # => 40528 kg·m²; 2.0 GJ
```

Dos gigajulios en un eje que gira a 3000 rpm: la energía de un camión de 40 t a más de 1100 km/h. Es lo que la red tiene almacenado en cada máquina grande y lo que sale en el primer segundo de cualquier desequilibrio (capítulo 22).

### La base de H: el error más frecuente

`H` es energía dividida por potencia, así que depende de la potencia que se tome como base. En la ficha de una máquina viene en su propia base (`Sn`); en un estudio de red, todas las ecuaciones están en la base del sistema (100 MVA en este libro), y entonces `H` tiene que cambiar de base igual que una impedancia (capítulo 3), pero al revés: la energía es la misma y la base de potencia cambia.

```text
H(sistema) = H(máquina) · Sn / Sbase
```

La red de nueve nudos del capítulo 21 da sus constantes de inercia ya en base de 100 MVA. El generador 1 de esa red, de 247,5 MVA, tiene `H` = 23,64 s en base de 100 MVA. Parece una barbaridad, pero en su base son 9,55 s:

```python
H_SIS, S_G1 = 23.64, 247.5
print(round(H_SIS * 100 / S_G1, 2))  # => 9.55
```

Un valor alto para una máquina, pero no absurdo: lo que parecía enorme era la base. Mezclar una `H` en base de la máquina con potencias en base del sistema es un error silencioso: el programa corre, da curvas razonables y un tiempo crítico equivocado en un factor `Sn/Sbase`.

## La máquina contra el nudo infinito

El caso que se estudia primero, porque deja ver todo con una sola ecuación, es una máquina conectada a una red tan grande que su tensión y su frecuencia no se mueven: el **nudo infinito**. Es una idealización razonable para una central conectada a una red mallada fuerte, y es lo que hace también el capítulo 17 de *Máquinas eléctricas y accionamientos*. Aquí la conexión tiene algo más de detalle: el alternador sale por su transformador elevador a una barra A y de ahí por **dos líneas en paralelo** hasta la barra B, que es el nudo infinito.

![Esquema unifilar de la máquina contra el nudo infinito. Abajo, el generador G con reactancia transitoria X'd de 0,30 p.u. cuelga de su transformador elevador T de 0,15 p.u., que llega a la barra A. De la barra A salen hacia arriba dos líneas iguales de 0,50 p.u., L1 y L2, cada una con un interruptor en cada extremo, que llegan a la barra B. Encima de la barra B está la red exterior, el nudo infinito, con 1,0 p.u. y 0 grados. Un rayo marca una falta trifásica en el punto medio de la línea L2.](figures/20-smib-oneline.svg "La máquina contra el nudo infinito del capítulo, con la falta en el punto medio de la línea L2")

Los datos, en por unidad sobre la base del sistema y a 50 Hz: `X'd` = 0,30 (el modelo clásico, que se explica enseguida), transformador de 0,15, cada línea de 0,50 y `H` = 4 s. El alternador entrega 0,8 p.u. con 1,0 p.u. en sus bornes, y el nudo infinito está a 1,0 p.u. y 0°.

Para los fenómenos que duran un segundo o dos, el alternador se representa con el **modelo clásico**: una fuerza electromotriz `E'` constante en módulo detrás de su reactancia transitoria `X'd`, con el ángulo de `E'` como ángulo del rotor. Es una aproximación: supone que el flujo del rotor no cambia en ese tiempo (las constantes de tiempo transitorias del capítulo 17 de *Máquinas eléctricas y accionamientos* son de varios segundos), que el regulador de tensión todavía no ha hecho nada útil y que la turbina mantiene `Pm` constante. Para la primera oscilación, que es la que decide casi siempre, funciona bien; más allá, el capítulo 23 dirá qué se pierde.

`E'` sale del punto de funcionamiento previo a la falta: primero el ángulo de la tensión en bornes a partir de la potencia que pasa por la reactancia exterior (transformador más las dos líneas en paralelo), después la corriente y, por último, la caída en `X'd`.

```python
F0 = 50.0
WS = 2 * math.pi * F0
H, XD, XT, XL = 4.0, 0.30, 0.15, 0.50
P, VT, VINF = 0.8, 1.0, 1.0

xe = XT + XL / 2                              # transformador y dos líneas en paralelo
th = math.asin(P * xe / (VT * VINF))          # ángulo de la tensión en bornes
Vt = cmath.rect(VT, th)
I = (Vt - VINF) / (1j * xe)
E = Vt + 1j * XD * I
e, d0 = abs(E), cmath.phase(E)
print(round(e, 4), round(math.degrees(d0), 2))  # => 1.0668 31.66
```

`E'` = 1,067 p.u. con 31,66° de adelanto sobre el nudo infinito. Entre `E'` y el nudo infinito solo hay reactancias, así que la potencia eléctrica es la curva de siempre, `Pe = E'·V·sen δ / X`, con la reactancia de transferencia `X` que haya en cada momento. Y en un transitorio hay tres momentos con tres redes distintas:

1. **Antes de la falta**: `X'd` + transformador + las dos líneas en paralelo, 0,70 p.u.
2. **Durante la falta**, trifásica en el punto medio de L2: ese punto queda a tierra. La red entre `E'` y el nudo infinito es una estrella con centro en la barra A: una rama de 0,45 hacia `E'`, otra de 0,50 hacia B por L1 y otra de 0,25 hacia la falta. Al pasar la estrella a triángulo (la reducción de Kron del capítulo 4 aplicada a un nudo), la rama que une `E'` con B vale `(x1·x2 + x2·x3 + x3·x1)/x3`. La potencia no cae a cero: una parte sigue pasando por L1, pero la falta se lleva casi toda la tensión de la barra A.
3. **Después del despeje**: las protecciones abren L2 por sus dos extremos y queda una sola línea, 0,95 p.u.

```python
def x_falta(a):
    """Reactancia de transferencia con una falta trifásica a una fracción a de L2 (desde A)."""
    x1, x2, x3 = XD + XT, XL, a * XL
    return (x1 * x2 + x2 * x3 + x3 * x1) / x3

p_pre = e * VINF / (XD + xe)
p_fal = e * VINF / x_falta(0.5)
p_pos = e * VINF / (XD + XT + XL)
print(round(p_pre, 3), round(p_fal, 3), round(p_pos, 3))  # => 1.524 0.577 1.123
```

Tres sinusoides de 1,52, 0,58 y 1,12 p.u. de pico. Con 0,8 p.u. de turbina, la máquina está a 31,7° antes de la falta; durante la falta, la potencia eléctrica en ese ángulo es solo `0,577·sen 31,7° ≈ 0,30`, y el medio punto por unidad que sobra acelera el rotor.

## El criterio de las áreas iguales

La ecuación de oscilación no lineal no tiene una solución en forma cerrada, pero tiene una cantidad que se conserva, y eso basta para saber si el rotor vuelve sin resolverla. Multiplica los dos lados por `2·dδ/dt`:

```text
(2H/ωs) · 2·(dδ/dt)·(d²δ/dt²) = 2·(Pm − Pe)·dδ/dt
d/dt [ (2H/ωs)·(dδ/dt)² ] = 2·(Pm − Pe)·dδ/dt
```

e integra desde el instante inicial, en que la velocidad relativa es cero:

```text
(H/ωs) · (dδ/dt)² = ∫ (Pm − Pe) dδ          (de δ0 a δ)
```

La izquierda es la energía cinética que el rotor lleva de más (en por unidad por segundo de base). La derecha es un área en el plano potencia-ángulo. Mientras la turbina empuja más de lo que la red se lleva (`Pm > Pe`), el área es positiva y el rotor acelera: es el **área de aceleración**, A1. Al despejar, la potencia eléctrica salta a la curva posterior, que queda por encima de `Pm`, el área se va restando y el rotor frena: **área de frenado**, A2. El rotor se para (velocidad relativa cero, máximo del ángulo) cuando las dos áreas son iguales. Si eso ocurre antes de llegar a `δmax`, el ángulo donde la curva posterior vuelve a cortar `Pm` por el otro lado, el rotor vuelve. Si al llegar a `δmax` todavía le sobra velocidad, a partir de ahí `Pe < Pm` otra vez, el rotor vuelve a acelerar y ya no para: ha perdido el sincronismo.

![Gráfica de potencia frente a ángulo de carga, de 0 a 180 grados y de 0 a 1,6 p.u. Tres sinusoides: antes de la falta, con pico de 1,52 p.u.; durante la falta, con pico de 0,58 p.u.; y después del despeje, con pico de 1,12 p.u. Una recta horizontal marca la potencia mecánica, 0,8 p.u. Verticales discontinuas en δ0 = 31,7 grados, en el ángulo crítico de despeje δc = 73,2 grados y en δmax = 134,6 grados. El área de aceleración A1, sombreada en azul, queda entre la recta de 0,8 y la curva durante la falta, de δ0 a δc. El área de frenado A2, sombreada en amarillo, queda entre la curva después del despeje y la recta de 0,8, de δc a δmax. Las dos áreas son iguales.](figures/20-equal-area.svg "El criterio de las áreas iguales en el ángulo crítico: el área de aceleración A1 iguala al área de frenado A2 disponible")

El **ángulo crítico de despeje** `δc` es el que deja las dos áreas exactamente iguales cuando el frenado usa todo el margen, hasta `δmax`. Con las tres curvas `P1·sen δ` (antes, solo para fijar `δ0`), `P2·sen δ` (durante) y `P3·sen δ` (después), las integrales son de senos y la igualdad se despeja a mano:

```text
A1 = Pm·(δc − δ0) + P2·(cos δc − cos δ0)
A2 = P3·(cos δc − cos δmax) − Pm·(δmax − δc)
A1 = A2  ⇒  cos δc = [Pm·(δmax − δ0) + P3·cos δmax − P2·cos δ0] / (P3 − P2)
```

```python
dmax = math.pi - math.asin(P / p_pos)

def delta_critico(p_durante, p_despues):
    dm = math.pi - math.asin(P / p_despues)
    c = (P * (dm - d0) + p_despues * math.cos(dm) - p_durante * math.cos(d0)) / (p_despues - p_durante)
    return math.acos(c)

dc_borne = delta_critico(0.0, p_pos)          # falta junto a la barra A: Pe = 0
dc = delta_critico(p_fal, p_pos)              # falta en el punto medio de L2
print(round(math.degrees(dmax), 2), round(math.degrees(dc_borne), 2), round(math.degrees(dc), 2))  # => 134.57 54.71 73.19
```

Con la falta en mitad de la línea, el rotor puede llegar hasta 73,2° antes de que se despeje; con la falta junto a la barra A, solo hasta 54,7°. Comprobación de que la fórmula hace lo que dice: con `δc` las dos áreas valen lo mismo.

```python
a1 = P * (dc - d0) + p_fal * (math.cos(dc) - math.cos(d0))
a2 = p_pos * (math.cos(dc) - math.cos(dmax)) - P * (dmax - dc)
print(round(a1, 4), round(a2, 4))  # => 0.2558 0.2558
```

### Del ángulo al tiempo

El criterio da un ángulo, pero las protecciones se ajustan en milisegundos. Cuando la potencia durante la falta es cero, la aceleración es constante (`ωs·Pm/2H`), el ángulo crece como una parábola y el tiempo sale directo, como en el capítulo 17 de *Máquinas eléctricas y accionamientos*:

```python
tc_borne = math.sqrt(4 * H * (dc_borne - d0) / (WS * P))
print(round(tc_borne * 1000, 1), "ms")  # => 160.0 ms
```

Con la falta en el punto medio de la línea, la aceleración depende de `sen δ` y la ecuación ya no tiene solución elemental: hay que integrarla. Es lo normal. En una red real, con varias máquinas, ni siquiera hay un ángulo crítico que calcular a mano: el criterio de las áreas iguales es una herramienta para entender, y lo que se usa en la práctica es la integración numérica (capítulos 21 y 24).

## Integrar la ecuación con Runge-Kutta

La ecuación de oscilación es de segundo orden; se escribe como dos de primer orden, con el ángulo y la velocidad relativa (en rad/s eléctricos) como estados:

```text
dδ/dt = Δω
dΔω/dt = (ωs / 2H) · (Pm − Pe(δ, t))
```

y se integra con Runge-Kutta de cuarto orden, el mismo del capítulo 23 de *Señales y control*. La única sutileza es el despeje: `Pe` cambia de curva de golpe en `tc`. Si un paso de integración cruza `tc`, las cuatro evaluaciones de RK4 mezclan las dos curvas y el error del paso deja de ser de cuarto orden. Con pasos de 1 ms y tiempos de despeje que son múltiplos de 1 ms no pasa; en un programa general se parte el paso justo en el evento (lo hará el simulador del capítulo 24).

```python
def simular(tc, p_falta, t_fin=3.0, dt=1e-3, d_amort=0.0):
    """Trayectoria [(t, δ)] tras una falta despejada en tc. d_amort en p.u. de potencia por p.u. de velocidad."""
    def f(t, d, w):
        pe = (p_falta if t < tc else p_pos) * math.sin(d)
        return w, WS / (2 * H) * (P - pe - d_amort * w / WS)
    t, d, w = 0.0, d0, 0.0
    tray = [(t, d)]
    for _ in range(round(t_fin / dt)):
        k1 = f(t, d, w)
        k2 = f(t + dt / 2, d + dt / 2 * k1[0], w + dt / 2 * k1[1])
        k3 = f(t + dt / 2, d + dt / 2 * k2[0], w + dt / 2 * k2[1])
        k4 = f(t + dt, d + dt * k3[0], w + dt * k3[1])
        d += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        w += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        t += dt
        tray.append((t, d))
        if d > 1.5 * math.pi:                 # ya ha perdido el sincronismo
            break
    return tray

def pico(tray):
    return round(max(math.degrees(d) for _, d in tray), 1)

print(pico(simular(0.280, p_fal)), pico(simular(0.300, p_fal)))  # => 120.4 270.6
```

Despejando a 280 ms, el ángulo llega a 120,4° y vuelve; a 300 ms, se dispara (el 270° es solo donde se corta la simulación). Entre medias está el **tiempo crítico de despeje**, y como «estable» o «inestable» es una respuesta de sí o no, se encuentra por bisección: veinte divisiones del intervalo de 0 a 1 s dejan un error de un microsegundo.

```python
def estable(tc, p_falta):
    return max(d for _, d in simular(tc, p_falta, t_fin=8.0)) < math.pi

def tiempo_critico(p_falta, lo=0.0, hi=1.0):
    for _ in range(20):
        medio = (lo + hi) / 2
        if estable(medio, p_falta):
            lo = medio
        else:
            hi = medio
    return lo

tcc_borne, tcc = tiempo_critico(0.0), tiempo_critico(p_fal)
print(round(tcc_borne * 1000, 1), round(tcc * 1000, 1))  # => 160.0 289.5
```

`estable` simula 8 s y no 3 porque un caso al borde se queda mucho tiempo casi parado cerca de `δmax` antes de decidirse; con un horizonte corto, un caso que acabará perdiendo el sincronismo pasaría por estable.

Dos comprobaciones cruzadas. Con la falta junto a la barra A, la simulación da los mismos 160,0 ms que la fórmula de la parábola. Y con la falta en mitad de la línea, el ángulo que alcanza el rotor en los 289,5 ms es el ángulo crítico que dio el criterio de las áreas iguales:

```python
tray = simular(tcc, p_fal)
d_en_tcc = [d for t, d in tray if t <= tcc + 1e-9][-1]
print(round(math.degrees(d_en_tcc), 1), round(math.degrees(dc), 1))  # => 73.1 73.2
```

La décima de diferencia es la resolución de 1 ms del paso alrededor de `tcc`. Cuando dos métodos independientes, uno analítico y otro numérico, dan el mismo número, es difícil que los dos estén mal de la misma forma.

![Gráfica del ángulo de carga frente al tiempo, de 0 a 2 segundos y de 0 a 200 grados, para la falta en el punto medio de L2. Con el despeje a 280 milisegundos, el ángulo sube de 31,7 grados a un máximo de 120,4 grados, baja hasta unos 0 grados y vuelve a subir: oscila sin amortiguarse. Con el despeje a 300 milisegundos, el ángulo sube sin parar y pasa de 200 grados hacia 1,1 segundos. Una recta horizontal discontinua marca δmax = 134,6 grados, el ángulo a partir del cual la máquina ya no puede frenar.](figures/20-swing-traces.svg "El ángulo del rotor con el despeje a 280 ms (vuelve) y a 300 ms (pierde el sincronismo)")

### Comprobar el integrador con la energía

Hay una forma de saber si un integrador es fiable sin conocer la solución: el sistema sin amortiguamiento conserva una energía. Después del despeje, con la red ya fija, la cantidad

```text
W = (H/ωs)·Δω² − Pm·δ − P3·cos δ
```

es constante (es la integral de antes, con los dos términos pasados al mismo lado). Un buen integrador la mantiene; uno malo la hace derivar, y una energía que crece numéricamente puede convertir un caso estable en inestable. Con el método de Euler, que en el capítulo 1 de *Señales y control* bastaba para un circuito RC, se nota enseguida:

```python
def deriva(metodo, dt, t_fin=5.0):
    """Variación relativa de W tras el despeje a 200 ms, entre el despeje y t_fin."""
    def f(d, w):
        return w, WS / (2 * H) * (P - p_pos * math.sin(d))
    def energia(d, w):
        return H / WS * w**2 - P * d - p_pos * math.cos(d)
    d, w = d0, 0.0                              # durante la falta: integración fina aparte
    for _ in range(2000):
        a = WS / (2 * H) * (P - p_fal * math.sin(d))
        w += a * 1e-4
        d += w * 1e-4
    w0 = energia(d, w)
    for _ in range(round(t_fin / dt)):
        if metodo == "euler":
            k = f(d, w)
            d, w = d + dt * k[0], w + dt * k[1]
        else:
            k1 = f(d, w)
            k2 = f(d + dt / 2 * k1[0], w + dt / 2 * k1[1])
            k3 = f(d + dt / 2 * k2[0], w + dt / 2 * k2[1])
            k4 = f(d + dt * k3[0], w + dt * k3[1])
            d += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            w += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
    return abs(energia(d, w) - w0) / abs(w0)

print(deriva("euler", 1e-3) > 1e-2, deriva("rk4", 1e-2) < 1e-6)  # => True True
```

Euler con pasos de 1 ms se desvía más de un 1 % en cinco segundos; RK4 con pasos diez veces más largos, menos de una millonésima. Euler explícito añade energía en cada vuelta a un oscilador sin amortiguar (el capítulo 13 de *Señales y control* vio cómo Euler hacia delante puede sacar un polo fuera del círculo unidad), y en un estudio de estabilidad eso es justo lo que no se puede permitir: el resultado se inclinaría hacia «inestable» por culpa del método.

## Lo que el modelo clásico deja fuera

Sin amortiguamiento, el rotor oscila para siempre: despejando a 200 ms, entre 12° y 89°. Un alternador real no hace eso: las oscilaciones se amortiguan en unos segundos. El amortiguamiento viene de los devanados amortiguadores del rotor (la jaula que solo trabaja cuando el rotor no va a la velocidad de sincronismo), de las cargas que dependen de la frecuencia y, sobre todo, de los estabilizadores de los reguladores de tensión (capítulo 23). En la ecuación se suele añadir como un término `D·Δω` proporcional a la velocidad relativa:

```python
for d_amort in (0.0, 3.0, 10.0):
    tray = simular(0.200, p_fal, t_fin=6.0, d_amort=d_amort)
    finales = [math.degrees(d) for t, d in tray if t > 5.0]
    print(d_amort, round(max(finales) - min(finales), 1))
```

```text
0.0 72.4
3.0 27.1
10.0 2.7
```

Con `D` = 3 p.u. (una potencia de amortiguamiento de 0,03 p.u. por cada 1 % de diferencia de velocidad), lo que queda de oscilación entre los segundos 5 y 6 es menos de la mitad; con `D` = 10, menos de 3°. Pero fíjate en lo que el amortiguamiento apenas cambia: la primera subida. Durante los primeros cientos de milisegundos la velocidad relativa es pequeña y el término `D·Δω` también. Por eso el modelo clásico sin amortiguamiento es la herramienta estándar para la **primera oscilación** (*first swing*), y es algo conservador: con amortiguamiento el tiempo crítico sale un poco mayor.

Lo que el modelo clásico no puede contar son los fenómenos de más de un segundo: el **regulador de tensión**, que sube `E'` al ver la tensión hundida (mejora la primera oscilación, pero el capítulo 23 verá que puede empeorar las siguientes); el **regulador de velocidad**, que cierra la admisión de la turbina en segundos y en la primera oscilación casi no llega; los cambios de flujo del rotor, por los que `X'd` deja de ser buena aproximación tras uno o dos segundos; y las **cargas**, que en el modelo clásico son impedancias constantes y en la red real se recuperan (capítulo 23). Los programas de estabilidad comerciales (PSS/E, PowerFactory) y abiertos (ANDES, Dynawo) hacen por dentro lo de este capítulo con más estados por máquina.

## Con el ordenador

Antes de seguir, usa las funciones del capítulo para responder a dos preguntas de un operador: ¿cuánto margen de tiempo da cargar menos la máquina? y ¿importa dónde esté la falta? Calcula el tiempo crítico para 0,6, 0,8 y 0,9 p.u. de potencia (recalculando `E'`, `δ0` y las tres curvas con 1,0 p.u. en bornes) y, con 0,8 p.u., para faltas al 10 %, 50 % y 90 % de la línea L2.

<details class="ej" markdown="1">
<summary>Resultado esperado</summary>

Para que las funciones sirvan con otra potencia, todo lo que depende del punto de funcionamiento se recalcula; lo más limpio es una función que devuelva el tiempo crítico para una potencia y una posición de falta:

```python
def tcc_caso(p_turbina, a):
    global P, e, d0, p_pos, p_fal
    P = p_turbina
    th_ = math.asin(P * xe / (VT * VINF))
    vt_ = cmath.rect(VT, th_)
    E_ = vt_ + 1j * XD * (vt_ - VINF) / (1j * xe)
    e, d0 = abs(E_), cmath.phase(E_)
    p_pos = e * VINF / (XD + XT + XL)
    p_fal = e * VINF / x_falta(a)
    return round(tiempo_critico(p_fal) * 1000)

print([tcc_caso(p, 0.5) for p in (0.6, 0.8, 0.9)])  # => [532, 289, 205]
print([tcc_caso(0.8, a) for a in (0.1, 0.5, 0.9)])  # => [188, 289, 393]
tcc_caso(0.8, 0.5)                                 # deja los datos como estaban
```

Bajar la potencia de 0,8 a 0,6 p.u. casi duplica el tiempo crítico (de 289 a 532 ms); subirla a 0,9 lo deja en 205 ms. Por eso, cuando una línea de evacuación está en descargo, el operador limita la producción de la central: con menos potencia, la misma falta deja más margen. Y la posición importa mucho: la falta cerca de la central (10 %) solo deja 188 ms; lejos (90 %), 393 ms. El caso de diseño es la falta cercana, y por eso la protección de distancia del capítulo 18 dispara sin retardo en su zona 1 y la teleprotección acelera el disparo del extremo remoto.
</details>

## Avería

Un compañero ha escrito un estudio para comprobar el tiempo crítico de esta misma máquina, falta en mitad de L2, y su informe dice 5,1 s. Las curvas que adjunta tienen buena pinta: el ángulo sube, baja y oscila, solo que todo es muchísimo más lento, con un periodo de oscilación de unos 20 s en vez de algo más de un segundo. Esta es la parte del código que integra:

```py
def f(t, d, w):
    pe = (p_falta if t < tc else p_pos) * math.sin(d)
    return w, (P - pe) / (2 * H)
```

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Falta `ωs` en la aceleración. En la ecuación de oscilación, `(2H/ωs)·d²δ/dt² = Pm − Pe`, el factor `ωs` convierte la potencia en por unidad en aceleración en radianes eléctricos por segundo al cuadrado. Sin él, la aceleración es 2π·50 ≈ 314 veces menor, y como el tiempo para recorrer un ángulo con aceleración `a` va como `1/√a`, todos los tiempos salen √314 ≈ 17,7 veces más largos:

```python
print(round(tcc * math.sqrt(WS), 2), "s")  # => 5.13 s
```

Los 289,5 ms multiplicados por 17,7 son los 5,1 s del informe, y el periodo de oscilación también es 17,7 veces el real. Es un error que no se ve en la forma de las curvas, solo en la escala del tiempo, así que la comprobación que lo caza es de orden de magnitud: la frecuencia de oscilación de una máquina contra la red está entre 1 y 2 Hz (capítulo 17 de *Máquinas eléctricas y accionamientos*, y capítulo 23), no en 0,05 Hz. Otra variante del mismo error es usar `ωs = 1` porque «todo está en por unidad»: algunos libros escriben la ecuación con el tiempo en radianes (`t·ωs`) y, si se mezcla esa forma con el tiempo en segundos, pasa lo mismo.
</details>

## Resumen

- La ecuación de oscilación, `(2H/ωs)·d²δ/dt² = Pm − Pe`, es la ecuación del eje escrita en potencias por unidad y con el ángulo de carga en radianes eléctricos; `ωs` = 2π·f.
- `H` es la energía cinética a velocidad nominal entre la potencia de base. Cambia de base al revés que una impedancia: `H(sistema) = H(máquina)·Sn/Sbase`. Los 23,64 s del generador 1 de la red de nueve nudos son 9,55 s en su base.
- El modelo clásico (`E'` constante detrás de `X'd`, `Pm` constante, sin amortiguamiento) vale para la primera oscilación. En una máquina contra el nudo infinito, `Pe = E'·V·sen δ / X`, con una `X` distinta antes, durante y después de la falta.
- El criterio de las áreas iguales: el rotor vuelve si el área de frenado disponible hasta `δmax` es al menos el área de aceleración. Da el ángulo crítico de despeje; el tiempo solo sale directo si `Pe` = 0 durante la falta.
- En el caso general se integra con RK4 y el tiempo crítico se busca por bisección. En el ejemplo, 160 ms con la falta junto a la barra A y 289,5 ms con la falta en mitad de la línea, que coinciden con el criterio de las áreas iguales.
- La energía que se conserva sin amortiguamiento sirve para validar el integrador: Euler la hace derivar y puede convertir un caso estable en inestable.
- Menos potencia y faltas más lejanas dan más margen. El caso de diseño es la falta cercana con la máquina a plena carga.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la falta junto a la barra A (potencia nula durante la falta), ¿por qué se puede calcular el tiempo crítico con una fórmula y con la falta en el punto medio de la línea no? ¿Qué tendría que pasar para que el criterio de las áreas iguales diera también un tiempo en el segundo caso?</summary>

Con `Pe` = 0 durante la falta, la ecuación de oscilación es `d²δ/dt² = ωs·Pm/(2H)`, una aceleración constante: el ángulo es una parábola en el tiempo, `δ = δ0 + ωs·Pm·t²/(4H)`, y se despeja `t` para `δ = δc`. Con la falta lejana, `Pe = P2·sen δ` y la aceleración depende del ángulo: es la ecuación del péndulo, cuya solución exacta usa integrales elípticas, no funciones elementales. El criterio de las áreas iguales no necesita el tiempo porque trabaja con energías (áreas en el plano P-δ), que solo dependen del ángulo.

Para sacar el tiempo habría que integrar `dt = dδ / Δω(δ)`, con `Δω(δ)` sacado de la conservación de la energía durante la falta:

```python
def t_por_cuadratura(p_falta, d_c, n=200000):
    """Tiempo para ir de d0 a d_c durante la falta, integrando dt = dδ/Δω (punto medio)."""
    total, h = 0.0, (d_c - d0) / n
    for k in range(n):
        d = d0 + (k + 0.5) * h
        area = P * (d - d0) + p_falta * (math.cos(d) - math.cos(d0))
        total += h / math.sqrt(WS / H * area)
    return total

print(round(t_por_cuadratura(p_fal, dc) * 1000, 1))  # => 289.2
```

Sale el mismo tiempo que la bisección con RK4 (289,5 ms; la diferencia es la resolución del paso de 1 ms y que la integral es impropia en `δ0`, donde la velocidad es cero). Es otra forma de integrar, no una fórmula: el caso general siempre acaba en un cálculo numérico.
</details>

<details class="ej" markdown="1">
<summary>2. El fabricante de la máquina del capítulo da H = 4 s en su base de 500 MVA, pero el estudio está en base de 100 MVA, y alguien mete H = 4 s con las potencias en la base del sistema. Las potencias de la máquina son 0,8 p.u. en la base del sistema, es decir, 80 MW. ¿Sale el tiempo crítico más largo o más corto que el real, y cuánto?</summary>

En base de 100 MVA, la `H` correcta sería `4·500/100 = 20 s`. Con 4 s se está diciendo que el rotor tiene cinco veces menos energía de la que tiene, así que acelera cinco veces más deprisa y el tiempo crítico sale √5 veces más corto. Comprobado con la misma función, cambiando `H` y volviendo a dejarla como estaba:

```python
H = 20.0
tcc_bien = tiempo_critico(p_fal)
H = 4.0
print(round(tcc_bien * 1000, 1), round(tcc * 1000, 1), round(tcc_bien / tcc, 3))  # => 647.0 289.5 2.235
```

El cociente es √5 = 2,236, salvo la resolución del paso de integración. Aquí el error es conservador (el estudio cree que hay menos margen del real), pero el contrario, una `H` en base del sistema usada con potencias en base de la máquina, haría creer que el rotor es más pesado de lo que es, y daría tiempos críticos optimistas. La lección práctica: en cualquier tabla de datos dinámicos, la primera pregunta es en qué base está `H`.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone, para mejorar la estabilidad transitoria de la central del capítulo, instalar condensadores en serie en las dos líneas que compensen el 40 % de su reactancia. Con los datos del capítulo y la falta en mitad de L2, ¿cuánto cambia el tiempo crítico? ¿Hay algo en la propuesta que debas comprobar antes de aceptarla?</summary>

Compensar el 40 % deja cada línea en 0,30 p.u. Todo lo que depende de `XL` cambia: el ángulo previo, `E'` y las tres curvas. Con la función `tcc_caso` del apartado «Con el ordenador», basta con cambiar `XL` (y la reactancia exterior `xe`) y volver a dejarlos como estaban:

```python
def tcc_compensada(k):
    global XL, xe
    XL, xe = 0.5 * (1 - k), XT + 0.5 * (1 - k) / 2
    r = tcc_caso(0.8, 0.5)
    XL, xe = 0.5, XT + 0.25
    tcc_caso(0.8, 0.5)
    return r

print(tcc_compensada(0.0), tcc_compensada(0.4))  # => 289 389
```

El tiempo crítico pasa de 289 a 389 ms: compensar la reactancia sube las tres curvas potencia-ángulo, baja el ángulo de funcionamiento y deja más área de frenado. La compensación serie es, de hecho, una técnica clásica para eso en líneas largas.

Lo que hay que comprobar es lo que este modelo no ve. Un condensador en serie con la inductancia de la red forma un circuito resonante a una frecuencia por debajo de 50 Hz, y si esa frecuencia coincide con un modo de torsión del eje turbina-alternador aparece la **resonancia subsíncrona**, que puede dañar el eje (el caso que se cita siempre es el de la central de Mohave, en Estados Unidos, a principios de los años setenta). Además, el condensador cambia la impedancia que ven las protecciones de distancia del capítulo 18. La propuesta no está mal, pero está incompleta: una mejora en un modelo de dos estados puede ser un problema en un modelo con el eje y las protecciones.
</details>
