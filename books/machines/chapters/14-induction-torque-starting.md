# Par, velocidad y arranque del motor de inducción

El circuito equivalente del capítulo 13 da el par para un deslizamiento cualquiera. Si lo recorres de s = 1 (rotor parado) a s = 0 (sincronismo) sale la **curva par-velocidad**, la tarjeta de identidad de un motor de inducción: dice con cuánto par arranca, cuál es el máximo que puede dar antes de calarse, dónde se queda trabajando con cada carga y cuánto tarda en llegar. Y explica el problema práctico más viejo de estos motores: al arrancar piden seis veces su corriente nominal, y la red, el cuadro eléctrico o el generador del que cuelgan no siempre lo aguantan.

En este capítulo sacarás la curva con el equivalente de Thévenin, la fórmula del par máximo y su aproximación de Kloss; verás las tres zonas de la curva (motor, generador y freno), el punto de trabajo con una carga y su estabilidad, el tiempo de arranque con la inercia y la energía que se queda en el rotor; compararás los métodos de arranque (directo, estrella-triángulo, autotransformador, arrancador suave, rotor bobinado) y cómo el diseño de la jaula cambia la curva. Todo con el motor de referencia del capítulo 13. En la mesa, la maqueta del circuito equivalente te dará la curva punto a punto.

## La curva par-velocidad

El par es la potencia en el entrehierro dividida entre la velocidad de sincronismo, T = 3·I₂′²·(R₂′/s)/ω_s. Para tener una fórmula cerrada, sustituye todo lo que hay a la izquierda del rotor (la fuente, R₁, X₁ y X_m) por su **equivalente de Thévenin** visto desde la rama del rotor (capítulo 10 de *Circuitos*): una tensión V_th y una impedancia R_th + j·X_th. Entonces:

**T = 3·V_th²·(R₂′/s) / (ω_s·[(R_th + R₂′/s)² + (X_th + X₂′)²])**

```python
import cmath
import math

V1 = 400 / math.sqrt(3)
R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0
W_S = 2 * math.pi * 50 / 2
N_S = 1500.0

z_th = complex(R1, X1) * complex(0, XM) / complex(R1, X1 + XM)
v_th = abs(V1 * complex(0, XM) / complex(R1, X1 + XM))
R_TH, X_TH = z_th.real, z_th.imag
print(f"V_th = {v_th:.1f} V, Z_th = {R_TH:.3f} + j{X_TH:.3f} Ω")  # => V_th = 224.3 V, Z_th = 1.321 + j2.161 Ω

def par(s, v=v_th, r2=R2):
    return 3 * v**2 * (r2 / s) / (W_S * ((R_TH + r2 / s) ** 2 + (X_TH + X2) ** 2))

def corriente(s, v=V1, r2=R2):
    z2 = complex(r2 / s, X2)
    return abs(v / (complex(R1, X1) + z2 * complex(0, XM) / (z2 + complex(0, XM))))

for s in (1.0, 0.5, 0.241, 0.1, 0.035, 0.01):
    print(f"s = {s:5.3f} ({N_S * (1 - s):6.1f} rpm): {par(s):5.1f} N·m, {corriente(s):5.1f} A")
```

```text
s = 1.000 (   0.0 rpm):  42.5 N·m,  46.3 A
s = 0.500 ( 750.0 rpm):  67.3 N·m,  41.2 A
s = 0.241 (1138.5 rpm):  81.8 N·m,  31.6 A
s = 0.100 (1350.0 rpm):  61.9 N·m,  17.8 A
s = 0.035 (1447.5 rpm):  27.7 N·m,   7.5 A
s = 0.010 (1485.0 rpm):   8.5 N·m,   3.6 A
```

La curva tiene tres tramos con nombre propio:

- **Arranque** (s = 1): 42,5 N·m, 1,5 veces el nominal, con 46,3 A, más de seis veces la corriente nominal.
- **Par máximo** o **par de vuelco**: 81,8 N·m, casi tres veces el nominal, hacia s = 0,24 (unas 1140 rpm).
- **Zona de trabajo**, entre el par máximo y el sincronismo: casi una recta, en la que el par crece en proporción al deslizamiento. El punto nominal, 27,7 N·m a 1447,5 rpm, está ahí.

Fíjate en la corriente: entre el arranque y el par máximo baja poco (de 46 a 32 A). Durante casi todo el arranque, el motor consume varias veces su corriente nominal y solo cae cuando entra en la zona de trabajo.

![Gráfica del par, de 0 a 90 N·m, y de la corriente, de 0 a 50 A, frente a la velocidad, de 0 a 1500 rpm, del motor de referencia. La curva de par, en azul, sale de 42,5 N·m a 0 rpm, sube hasta el par máximo de 81,8 N·m a unas 1140 rpm (s = 0,24) y cae casi en línea recta hasta cero en 1500 rpm. La curva de corriente, en gris, sale de 46,3 A, baja despacio hasta unos 32 A en el par máximo y luego cae deprisa hasta unos 3 A cerca del sincronismo. La curva del par de un ventilador, en amarillo, crece con el cuadrado de la velocidad y corta la del motor en 26 N·m y 1451 rpm, el punto de trabajo, marcado con un círculo. Una línea horizontal discontinua marca el par nominal de 27,7 N·m.](figures/14-torque-speed.svg "El par de arranque, el par máximo y el punto de trabajo con un ventilador")

## El par máximo y la fórmula de Kloss

El par es máximo cuando la potencia que consume R₂′/s es máxima, es decir (teorema de máxima transferencia de potencia), cuando R₂′/s iguala el módulo de la impedancia que tiene en serie:

s_max = R₂′ / √(R_th² + (X_th + X₂′)²), T_max = 3·V_th² / (2·ω_s·[R_th + √(R_th² + (X_th + X₂′)²)])

```python
z_serie = math.hypot(R_TH, X_TH + X2)
s_max = R2 / z_serie
t_max = 3 * v_th**2 / (2 * W_S * (R_TH + z_serie))
print(f"s_max = {s_max:.4f}, T_max = {t_max:.2f} N·m")  # => s_max = 0.2414, T_max = 81.75 N·m
```

Dos consecuencias de estas fórmulas guían todo el capítulo:

1. **T_max no depende de R₂′.** La resistencia del rotor solo cambia *dónde* está el máximo (s_max es proporcional a R₂′), no cuánto vale. Un rotor con más resistencia tiene el máximo más cerca del arranque: más par al arrancar, a costa de más deslizamiento y más pérdidas en marcha.
2. **T_max va con el cuadrado de la tensión.** Una caída del 10 % en la red baja el par máximo un 19 %. Un motor que trabaja cerca de su límite se cala si la tensión cae (por un arranque de otro motor en la misma línea, por ejemplo).

Cuando R_th es pequeña frente a la reactancia, el cociente entre el par y el máximo se aproxima por la **fórmula de Kloss**, que solo necesita s_max:

T/T_max ≈ 2 / (s/s_max + s_max/s)

```python
def kloss(s):
    return t_max * 2 / (s / s_max + s_max / s)

for s in (1.0, 0.241, 0.035):
    print(f"s = {s:5.3f}: circuito {par(s):5.1f} N·m, Kloss {kloss(s):5.1f} N·m")
```

```text
s = 1.000: circuito  42.5 N·m, Kloss  37.3 N·m
s = 0.241: circuito  81.8 N·m, Kloss  81.8 N·m
s = 0.035: circuito  27.7 N·m, Kloss  23.2 N·m
```

Un 16 % de error en el punto nominal: en un motor pequeño, con una R₁ comparable a sus reactancias, Kloss es demasiado gruesa. Su uso es otro: con solo tres datos de catálogo (par nominal, par máximo y velocidad nominal) da una curva razonable para un primer cálculo de arranque, cuando no tienes el circuito equivalente. En este libro se usa el circuito completo.

## Motor, generador y freno

La fórmula del par vale para cualquier deslizamiento, no solo entre 0 y 1:

- **0 < s < 1: motor.** El rotor va más despacio que el campo y el par lo arrastra.
- **s < 0: generador.** Si algo externo (un descenso de un ascensor cargado, una turbina, el viento) lleva el rotor *por encima* del sincronismo, el deslizamiento es negativo, R₂′/s también, y la potencia en el entrehierro sale del rotor hacia el estátor y la red. El par se opone al giro: la máquina frena devolviendo energía. Es el generador de inducción del capítulo 15.
- **s > 1: freno.** Si el rotor gira en sentido contrario al campo (por ejemplo, tras invertir dos fases con el motor en marcha), el deslizamiento pasa de 1. El par sigue empujando en el sentido del campo y frena el rotor, pero la energía no vuelve a la red: tanto la que entra por los bornes como la cinética del rotor se queman en las barras. Es el **frenado a contracorriente** (*plugging*), rápido y brutal, con corrientes por encima de las de arranque.

```python
for s in (-0.035, 1.9):
    print(f"s = {s:6.3f} ({N_S * (1 - s):7.1f} rpm): {par(s):6.1f} N·m, {corriente(s):5.1f} A")
```

```text
s = -0.035 ( 1552.5 rpm):  -32.6 N·m,   8.2 A
s =  1.900 (-1350.0 rpm):   24.6 N·m,  48.5 A
```

A 1552,5 rpm, la máquina frena con 32,6 N·m, algo más de lo que empujaba como motor con el deslizamiento opuesto (27,7 N·m): con s negativo, R₂′/s resta de R_th en el denominador. A −1350 rpm, con la secuencia invertida, pide 48,5 A y da solo 24,6 N·m de frenado: mucha corriente para poco par, porque casi toda la potencia se va en calor.

## El punto de trabajo y su estabilidad

Con una carga, el motor se queda donde su par iguala el de la carga. Un ventilador o una bomba centrífuga piden un par que crece con el cuadrado de la velocidad; una cinta transportadora o un compresor de pistón, un par casi constante. Con un ventilador que pide 26 N·m a 1450 rpm:

```python
def ventilador(w):
    return 26.0 * (w / (1450 * math.pi / 30)) ** 2

bajo, alto = 0.001, 0.2
for _ in range(60):
    s = (bajo + alto) / 2
    if par(s) > ventilador(W_S * (1 - s)):
        alto = s
    else:
        bajo = s
print(f"{N_S * (1 - s):.0f} rpm, {par(s):.1f} N·m, {corriente(s):.2f} A")  # => 1451 rpm, 26.0 N·m, 7.15 A
```

¿Por qué el motor no se queda en otro cruce posible? El punto de trabajo es **estable** si, cuando la velocidad sube un poco, el par del motor baja más que el de la carga (y el exceso de par de la carga lo frena de vuelta). En la zona de trabajo, a la derecha del par máximo, el par del motor cae muy deprisa con la velocidad: estable con cualquier carga razonable. A la izquierda del máximo, el par del motor *sube* con la velocidad: con una carga de par constante, un cruce ahí es inestable, y un motor sobrecargado que pasa del par máximo se frena hasta pararse (**se cala**). Las protecciones térmicas lo detectan porque la corriente se dispara.

## El arranque: tiempo y calor

Mientras arranca, la diferencia entre el par del motor y el de la carga acelera la inercia total: J·dω/dt = T_motor − T_carga. Con el rotor del motor de referencia (0,012 kg·m²) y un ventilador grande de 0,20 kg·m² (una hipótesis del ejemplo), integrando con el método de Euler a la vista y apuntando de paso la energía que se queda en el rotor, s·P_ag en cada instante:

```python
J_ROTOR, J_VENT = 0.012, 0.20

def arranque(carga, j=J_ROTOR + J_VENT, rpm_final=1400, v=v_th, dt=1e-4):
    """Tiempo hasta rpm_final y energía disipada en el rotor durante el arranque."""
    w, t, energia = 0.0, 0.0, 0.0
    while w < rpm_final * math.pi / 30:
        s = 1 - w / W_S
        t_m = par(s, v)
        energia += s * t_m * W_S * dt
        w += (t_m - carga(w)) / j * dt
        t += dt
        if t > 20:
            return math.inf, energia
    return t, energia

t_v, e_v = arranque(ventilador)
t_0, e_0 = arranque(lambda w: 0.0)
print(f"con el ventilador: {t_v:.2f} s, {e_v:.0f} J en el rotor")  # => con el ventilador: 0.58 s, 2809 J en el rotor
print(f"sin carga: {t_0:.2f} s, {e_0:.0f} J; ½·J·ω_s² = {(J_ROTOR + J_VENT) * W_S**2 / 2:.0f} J")  # => sin carga: 0.51 s, 2604 J; ½·J·ω_s² = 2615 J
```

Medio segundo largo con 46 A, y 2,8 kJ en las barras del rotor. El resultado sin carga es una ley general, y elegante: en un arranque en vacío, **la energía que se disipa en el rotor es igual a la energía cinética que acaba teniendo la inercia**, ½·J·ω_s², sea cual sea la forma de la curva de par (sale de integrar s·P_ag = s·T·ω_s con T = J·dω/dt). Para una inercia grande (un volante, una centrifugadora, un ventilador industrial), esa energía puede bastar para fundir la jaula; por eso los fabricantes limitan el número de arranques por hora y la inercia de la carga.

El mismo arranque en ngspice, con la mecánica como un condensador de J faradios (como el motor de continua del capítulo 9 de *Electrónica de potencia*) y el par como una fuente de corriente que calcula la fórmula de Thévenin con el deslizamiento:

```spice
Arranque directo del motor de referencia con un ventilador
.param ws=157.0796 vth=224.322 rth=1.32091 xth=2.16126 r2=1.1 x2=2.2
.param k={3*vth*vth*r2/ws} xt={xth+x2}
Bs s 0 V=1-v(w)/{ws}
Bt 0 w I={k}*v(s)/(({rth}*v(s)+{r2})^2+({xt}*v(s))^2) - 26*(v(w)/151.85)^2
Cj w 0 0.212
.ic v(w)=0
.control
tran 1m 2 uic
meas tran t1400 when v(w)=146.6
meas tran w_final find v(w) at=2
let n_final = w_final*30/pi
print t1400  $ => 583 ms
print n_final  $ => 1451
.endc
.end
```

El par se escribe multiplicando arriba y abajo por s para que la fórmula no divida entre cero en el sincronismo. Los dos cálculos coinciden: 0,58 s hasta 1400 rpm y 1451 rpm finales. Es el modelo **de régimen permanente**: supone que las corrientes siguen al instante a la velocidad, lo que no es verdad en los primeros ciclos de un arranque directo, donde aparecen transitorios de par de varias veces el nominal (el modelo dinámico en ejes dq del capítulo 25 puede reproducirlos). Para el tiempo de arranque y el calor, el régimen permanente basta.

## Arrancar con menos corriente

Los 46 A de arranque, más de seis veces los 7,5 nominales, son un problema para la instalación: una caída de tensión que nota todo lo conectado a la misma línea (y que, con el par yendo con V², puede impedir arrancar al propio motor), protecciones que disparan, y un generador diésel que se cala. El Reglamento Electrotécnico para Baja Tensión (ITC-BT-47) limita en España la relación entre la corriente de arranque y la de plena carga de los motores de más de 0,75 kW según su potencia: para un motor de alterna de entre 1,5 y 5 kW, como el de referencia, su tabla admite como mucho 3 veces, y el arranque directo da más de 6. Los métodos clásicos para reducirla bajan la tensión al arrancar:

```python
def equilibrio(k_v, carga=ventilador):
    """Velocidad (rpm) a la que se queda el motor con la tensión reducida a k_v, en la zona estable."""
    bajo, alto = 0.001, s_max
    for _ in range(60):
        s = (bajo + alto) / 2
        if par(s, v_th * k_v) > carga(W_S * (1 - s)):
            alto = s
        else:
            bajo = s
    return N_S * (1 - s), s

for nombre, k_v, k_linea in (("directo", 1.0, 1.0), ("estrella-triángulo", 1 / math.sqrt(3), 1.0),
                             ("autotransformador 65 %", 0.65, 0.65)):
    n, s = equilibrio(k_v)
    i_arranque = corriente(1.0, V1 * k_v) * k_linea
    print(f"{nombre:>23}: {i_arranque:4.1f} A, {par(1.0, v_th * k_v):4.1f} N·m; "
          f"llega a {n:4.0f} rpm; al conmutar, {corriente(s):4.1f} A")
```

```text
                directo: 46.3 A, 42.5 N·m; llega a 1451 rpm; al conmutar,  7.1 A
     estrella-triángulo: 26.7 A, 14.2 N·m; llega a 1332 rpm; al conmutar, 19.4 A
 autotransformador 65 %: 19.6 A, 18.0 N·m; llega a 1375 rpm; al conmutar, 15.5 A
```

- **Estrella-triángulo.** Un motor cuyos devanados aguantan la tensión entre fases (un motor de 400 V en **triángulo**) arranca conectado en **estrella**, con 1/√3 de la tensión en cada devanado, y un temporizador lo pasa a triángulo cuando ha cogido velocidad. La corriente de línea y el par bajan a la tercera parte respecto al arranque directo en triángulo. El motor de referencia es de 400 V en estrella y no se puede arrancar así: la cuenta supone su equivalente de 400 V en triángulo, con los mismos parámetros por fase de estrella equivalente, alimentado con 1/√3 de la tensión (26,7 A es la corriente de línea en estrella, un tercio de los 80 A que pediría en triángulo, que son √3 veces 46,3). Lo importante está en las otras dos columnas: con el par máximo en estrella reducido a 81,8/3 = 27,3 N·m, el ventilador se queda en 1332 rpm, y al pasar a triángulo hay un segundo pico de 19,4 A en la cuenta de estrella equivalente (más del doble de la nominal). Si el temporizador conmuta antes de que el motor llegue a esa velocidad, el pico es mayor. La estrella-triángulo solo vale con cargas que piden poco par a baja velocidad.
- **Autotransformador.** Con una toma del 65 %, el motor ve el 65 % de la tensión y su corriente baja al 65 %; la de la línea, al 65 % de esa (la relación del autotransformador, capítulo 9): 19,6 A, un 42 % del arranque directo. El par baja en la misma proporción, al 42 %. El ventilador llega a 1375 rpm y el salto al conmutar es de 15,5 A.
- **Arrancador suave.** Tres pares de tiristores en antiparalelo recortan la tensión (como un regulador de luz) y la suben en rampa. El efecto es el mismo (corriente proporcional a V, par a V²), sin escalones y con la rampa ajustable. Muy usado en bombas, porque la misma rampa al parar evita el golpe de ariete.
- **Variador de frecuencia.** El único método que reduce la corriente *sin* reducir el par: arrancando a baja frecuencia con V/f constante, el motor trabaja siempre en la zona de deslizamiento pequeño de su curva, con la corriente nominal y el par que haga falta (capítulo 22). Hoy es la solución por defecto si además se quiere regular la velocidad.

## Rotor bobinado y jaulas especiales

La otra forma de arrancar con poca corriente y mucho par es cambiar la **resistencia del rotor**. En un rotor bobinado, unas resistencias exteriores conectadas a los anillos suben R₂′ durante el arranque. Como s_max es proporcional a R₂′, se puede llevar el par máximo al arranque:

```python
r2_arranque = z_serie                # R2'/1 igual al módulo de la impedancia en serie
print(f"R2' total = {r2_arranque:.3f} Ω, exterior {r2_arranque - R2:.3f} Ω")  # => R2' total = 4.557 Ω, exterior 3.457 Ω
print(f"{par(1.0, r2=r2_arranque):.1f} N·m con {corriente(1.0, r2=r2_arranque):.1f} A")  # => 81.8 N·m con 31.6 A
```

![Gráfica del par, de 0 a 90 N·m, frente a la velocidad, de 0 a 1500 rpm, del motor de referencia con tres resistencias de rotor. Con la jaula, R2′ = 1,1 Ω, en azul, la curva sale de 42,5 N·m, sube hasta el máximo de unos 82 N·m hacia 1140 rpm y cae a cero en 1500 rpm. Con 2,2 Ω, en gris, sale de unos 67 N·m y tiene el mismo máximo hacia 780 rpm. Con 4,56 Ω, en amarillo, el máximo de unos 82 N·m está en el arranque y la curva baja desde ahí hasta cero en 1500 rpm. Las tres alcanzan el mismo par máximo.](figures/14-rotor-resistance.svg "Más resistencia en el rotor desplaza el par máximo hacia el arranque sin cambiar su valor")

El par de arranque pasa de 42,5 a 81,8 N·m (el máximo) y la corriente baja de 46,3 a 31,6 A. A medida que el motor acelera, se van quitando resistencias por escalones, y al final se cortocircuitan los anillos. El precio: anillos y escobillas, y la energía del arranque se quema en las resistencias exteriores en lugar de en el rotor, que es justo lo que se busca con cargas de mucha inercia.

En las jaulas, el mismo efecto se consigue con la forma de las barras y el **efecto pelicular**. Al arrancar, la corriente del rotor tiene 50 Hz y se concentra en la parte de la barra más cercana al entrehierro (la profundidad de penetración del aluminio a 50 Hz es de unos 12 mm); en marcha, a 1,75 Hz, ocupa toda la sección. Una barra **profunda** y estrecha, o una **doble jaula** (una exterior de barras finas y resistivas y otra interior de barras gruesas), tiene así una resistencia alta al arrancar y baja en marcha. Si al arrancar la resistencia del rotor del motor de referencia subiera un 80 % (un valor ilustrativo de barra profunda, no de un motor concreto):

```python
r2_pelicular = 1.8 * R2
print(f"{par(1.0, r2=r2_pelicular):.1f} N·m y {corriente(1.0, r2=r2_pelicular):.1f} A al arrancar")  # => 63.6 N·m y 42.2 A al arrancar
```

Un 50 % más de par de arranque con un 9 % menos de corriente, sin perder nada en marcha. Es la razón de las distintas «clases de diseño» de las normas de motores, que fijan mínimos de par de arranque y de par máximo y máximos de corriente de arranque para cada aplicación.

## En la mesa

Vuelve a la maqueta del capítulo 13 (impedancias multiplicadas por 10, a 5 kHz) y saca ahora la curva de par completa, punto a punto. Para cada valor de R₂′/s mide la tensión de entrada de la maqueta V_in y la de R₂′/s, V_R, con el osciloscopio. La potencia en el entrehierro de la maqueta es V_R²/R; para que no dependa de cuánta tensión llegue en cada caso (el generador tiene 50 Ω de salida y la impedancia de la maqueta cambia con R₂′/s), **normalízala con V_in²**: el par relativo es (V_R²/R)/V_in². Con las resistencias de la serie E24 cerca de cada deslizamiento:

```python
def maqueta(r_rotor, f=5e3, l1=680e-6, lm=22e-3, r1=13.9, r_gen=0.0):
    """Tensión en R2'/s por voltio de generador, y la de entrada, en la maqueta del capítulo 13."""
    w = 2 * math.pi * f
    z2 = complex(r_rotor, w * l1)
    zm = complex(0, w * lm)
    z_par = z2 * zm / (z2 + zm)
    z_in = complex(r1, w * l1) + z_par
    v_in = z_in / (z_in + r_gen)
    v_r = v_in * z_par / z_in * r_rotor / z2
    return abs(v_r), abs(v_in)

resistencias = (11, 15, 22, 33, 47, 68, 110, 220, 330)
base = None
for r in resistencias:
    v_r, v_in = maqueta(r)
    p_rel = v_r**2 / r / v_in**2
    base = base or p_rel
    print(f"{r:3d} Ω (s = {11 / r:5.3f}): par relativo {p_rel / base:.2f}, motor {par(11 / r) / par(1.0):.2f}")
```

```text
 11 Ω (s = 1.000): par relativo 1.00, motor 1.00
 15 Ω (s = 0.733): par relativo 1.25, motor 1.26
 22 Ω (s = 0.500): par relativo 1.57, motor 1.58
 33 Ω (s = 0.333): par relativo 1.82, motor 1.85
 47 Ω (s = 0.234): par relativo 1.88, motor 1.92
 68 Ω (s = 0.162): par relativo 1.75, motor 1.81
110 Ω (s = 0.100): par relativo 1.40, motor 1.46
220 Ω (s = 0.050): par relativo 0.85, motor 0.88
330 Ω (s = 0.033): par relativo 0.60, motor 0.62
```

| Medida | Esperado (calculado) | Margen razonable |
|---|---|---|
| Par relativo máximo (respecto a s = 1) | 1,88, con 47 Ω (s ≈ 0,23) | de 1,6 a 2,1; el máximo entre 33 y 68 Ω |
| Par relativo con 110 Ω (s = 0,1) | 1,40 | ±15 % |
| Par relativo con 330 Ω (casi nominal) | 0,60 | ±15 % |

La forma de la curva tiene que ser la del motor: sube de s = 1 a un máximo hacia s = 0,23 y cae casi en línea recta hasta el punto nominal. Las diferencias con el motor (un 2–5 %) son las de las bobinas normalizadas; con las reales añade su tolerancia y su resistencia.

## Avería

Un compañero ha hecho las mismas medidas, pero su curva sale distinta: el máximo cae hacia 110 Ω (s = 0,1), con un par relativo de 2,3, y con 330 Ω le da 1,4 en lugar de 0,6. Ha calculado el par relativo como V_R²/R dividido entre el de 11 Ω, «porque el generador estaba siempre en 2 V».

<details class="ej" markdown="1">
<summary>Solución</summary>

No ha normalizado con la tensión de entrada. El generador tiene 50 Ω de resistencia interna, y con 11 Ω de rotor la maqueta presenta solo 49 Ω: la mitad de la tensión se queda dentro del generador. Con 330 Ω, la maqueta sube a 314 Ω y le llega casi toda. Sin normalizar, lo que mide es la curva de un motor con **50 Ω más de resistencia de estátor** (en la escala de la maqueta): una fuente débil.

```python
base_g = None
for r in (11, 47, 110, 330):
    v_r, _ = maqueta(r, r_gen=50.0)
    p_rel = v_r**2 / r
    base_g = base_g or p_rel
    print(f"{r:3d} Ω: par relativo sin normalizar {p_rel / base_g:.2f}")
```

```text
 11 Ω: par relativo sin normalizar 1.00
 47 Ω: par relativo sin normalizar 2.27
110 Ω: par relativo sin normalizar 2.33
330 Ω: par relativo sin normalizar 1.41
```

Es lo que ha medido. Con V_in medida en cada punto y la normalización, la curva vuelve a ser la del motor.

La avería es de medida, pero el fenómeno es real: un motor conectado a una red débil (un transformador pequeño, una línea larga o un generador diésel justo) ve caer su tensión precisamente cuando más corriente pide, al arrancar. Su par de arranque baja mucho más que su par en marcha, como en esta curva, y puede no arrancar una carga que en una red fuerte arrancaría sin problemas.
</details>

## Resumen

- La curva par-velocidad sale del equivalente de Thévenin: T = 3·V_th²·(R₂′/s)/(ω_s·[(R_th + R₂′/s)² + (X_th + X₂′)²]). El motor de referencia arranca con 42,5 N·m y 46,3 A, tiene un par máximo de 81,8 N·m a s = 0,24 y trabaja a 27,7 N·m con s = 0,035.
- s_max es proporcional a R₂′, pero T_max no depende de ella; T_max va con V². La fórmula de Kloss aproxima la curva con s_max y T_max, con errores grandes en motores pequeños.
- Con s < 0 la máquina genera; con s > 1 frena a contracorriente quemando toda la energía en el rotor.
- El punto de trabajo es estable a la derecha del par máximo; a la izquierda, el motor se cala.
- Un arranque en vacío disipa en el rotor tanta energía como la cinética final, ½·J·ω_s².
- Los arranques a tensión reducida (estrella-triángulo, autotransformador, arrancador suave) bajan la corriente y el par en proporción a V y V²: hay que comprobar que el par basta. El variador baja la corriente sin bajar el par.
- Más resistencia en el rotor (rotor bobinado, barras profundas, doble jaula) da más par de arranque con menos corriente.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. La tensión de la red baja un 10 % mientras el motor de referencia mueve el ventilador del capítulo. ¿Cómo cambian la velocidad, la corriente y el par máximo disponible? ¿Y si la carga fuese de par constante?</summary>

Con el 90 % de la tensión, V_th baja al 90 % y el par al 81 % para el mismo deslizamiento. Con el ventilador, el nuevo punto de trabajo:

```python
def punto(carga, k_v):
    bajo, alto = 0.001, 0.2
    for _ in range(60):
        s = (bajo + alto) / 2
        if par(s, v_th * k_v) > carga(W_S * (1 - s)):
            alto = s
        else:
            bajo = s
    return N_S * (1 - s), corriente(s, V1 * k_v)

for k_v in (1.0, 0.9):
    n, i = punto(ventilador, k_v)
    print(f"{k_v:.0%}: ventilador {n:.0f} rpm, {i:.2f} A; T_max {t_max * k_v**2:.1f} N·m")
n, i = punto(lambda w: 26.0, 0.9)
print(f"par constante al 90 %: {n:.0f} rpm, {i:.2f} A")  # => par constante al 90 %: 1438 rpm, 7.80 A
```

```text
100%: ventilador 1451 rpm, 7.15 A; T_max 81.8 N·m
90%: ventilador 1439 rpm, 7.68 A; T_max 66.2 N·m
```

Con el ventilador, la velocidad baja algo (1439 rpm), el ventilador pide algo menos de par, y la corriente *sube* un 7 %: para dar casi el mismo par con menos flujo, el rotor necesita más corriente. Con par constante, sube algo más. Y el par máximo cae a 66 N·m, un 19 % menos. Un motor de inducción con la tensión baja se calienta más, no menos: lo contrario de lo que pasa con una resistencia.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuánta energía se disipa en el rotor si el motor de referencia, girando en vacío a casi 1500 rpm con el ventilador desacoplado (solo su rotor), se frena a contracorriente hasta pararse? Compáralo con la de un arranque.</summary>

Durante el frenado a contracorriente, el deslizamiento va de 2 a 1. La energía en el rotor es la integral de s·P_ag = s·T·ω_s, con T = −J·dω/dt (el par frena el rotor). Cambiando la variable a s, ω = (1 − s)·ω_s y dω = −ω_s·ds:

E = ∫ s·J·ω_s²·ds, de s = 1 a 2 = J·ω_s²·(4 − 1)/2 = 3·(½·J·ω_s²)

El triple de la energía de un arranque en vacío: una vez la energía cinética del rotor, y dos veces más que entran desde la red. Con el rotor del motor de referencia:

```python
print(f"arranque: {J_ROTOR * W_S**2 / 2:.0f} J, contracorriente: {3 * J_ROTOR * W_S**2 / 2:.0f} J")  # => arranque: 148 J, contracorriente: 444 J
```

Y si después lo dejas arrancar en sentido contrario, se suma otro arranque: cuatro veces la energía cinética en un cambio de sentido. Por eso una inversión de giro brusca calienta un motor tanto como varios arranques seguidos.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas la configuración de un arrancador suave generada por una IA para una cinta transportadora cargada (par constante de 26 N·m) movida por el motor de referencia. Propone «tensión inicial del 40 %, rampa de 10 s». ¿Arrancará? ¿Qué tensión inicial mínima propondrías?</summary>

Con el 40 % de la tensión, el par de arranque es 0,4² · 42,5 = 6,8 N·m, mucho menos que los 26 N·m de la cinta: al principio de la rampa el motor está parado, consumiendo corriente y calentándose sin moverse. Arrancará cuando la tensión suba lo suficiente, pero la tensión inicial debe dar ya un par de arranque por encima del de la carga, con margen:

```python
k_min = math.sqrt(26.0 / par(1.0))
print(f"tensión mínima para arrancar: {k_min:.0%}; con un 20 % de margen de par: {math.sqrt(1.2 * 26.0 / par(1.0)):.0%}")  # => tensión mínima para arrancar: 78%; con un 20 % de margen de par: 86%
```

Un 78 % solo para despegar, y un 86 % con algo de margen. Con un arrancador suave, una carga de par constante cerca del par de arranque del motor apenas permite reducir la corriente (al 86 % de tensión, la corriente es el 86 % de la de arranque directo). Para esta aplicación tiene más sentido un variador, que arranca con el par nominal y la corriente nominal. Revisa siempre la curva de la carga contra la del motor a tensión reducida, no solo la corriente.
</details>
