# Separables y lineales de primer orden

El capítulo 1 terminó con una advertencia: casi nunca hay fórmula. Este capítulo trata de las dos familias en las que sí la hay, y que por eso aparecen en todas partes: las ecuaciones **separables**, que ya resolviste en el capítulo 25 de *Cálculo*, y las **lineales de primer orden**, y′ = a(t)·y + b(t), que tienen una receta general, el **factor integrante**, para cualquier par de funciones a y b.

Las lineales merecen la mayor parte del capítulo por tres razones. Describen el RC y el disipador con **cualquier** entrada, no solo con una constante: una senoide, una potencia que se enciende y se apaga, un PWM. Su solución tiene una estructura que se repite en todo el libro: una parte que recuerda el estado inicial y se apaga (el **transitorio**, la respuesta libre) y otra que sigue a la entrada (el **régimen permanente**, la respuesta forzada). Y cumplen la **superposición**: la respuesta a la suma de dos entradas es la suma de las respuestas, que es la idea sobre la que están construidos *Señales y control* y la transformada de Laplace del capítulo 8. Al final calcularás el rizado exacto de un PWM filtrado y el de un disipador que trabaja a ratos con la misma fórmula, a ocho órdenes de magnitud de distancia.

## Separables, en un repaso

Una ecuación es **separable** si la derecha es el producto de una función de t por una función de y: y′ = g(t)·h(y). El capítulo 25 de *Cálculo* explicó por qué se puede «pasar» dt al otro lado: es un cambio de variable escrito en corto. Se integra dy/h(y) = g(t)·dt y se despeja y, si se puede. Dos detalles que no conviene olvidar:

- Las soluciones constantes y = c con h(c) = 0 se pierden al dividir entre h(y), y hay que buscarlas aparte.
- La constante de integración se fija con la condición inicial, y a veces el despeje solo vale en un intervalo (y′ = y² del capítulo 2 explota).

Un ejemplo nuevo: el depósito de Torricelli del capítulo 2. Un cilindro de radio 15 cm, con agua hasta h0 = 50 cm, se vacía por un agujero de 5 mm de diámetro en el fondo. La velocidad de salida es √(2·g·h) (Torricelli), así que el caudal es a·√(2·g·h), con a el área del agujero, y la altura baja a ese caudal dividido por el área A del depósito:

```text
dh/dt = −k·√h,   k = (a/A)·√(2·g)
```

Separando, dh/√h = −k·dt, 2·√h = −k·t + C, y con h(0) = h0, √h = √h0 − k·t/2. El depósito se vacía cuando √h llega a 0: en T = 2·√h0/k. (A partir de ahí la solución es h = 0, la solución constante que la división perdió; es la pieza de la que hablaba el capítulo 2.)

```python
import math

G = 9.81                                              # m/s²
RADIO, AGUJERO, H0 = 0.15, 0.005, 0.5                 # m
k = (AGUJERO / (2 * RADIO)) ** 2 * math.sqrt(2 * G)   # (a/A)·√(2g), en m^(1/2)/s
T_VACIO = 2 * math.sqrt(H0) / k
print(round(T_VACIO), round(T_VACIO / 60, 1))  # => 1149 19.2


def euler(f, t0, y0, h, pasos):
    t, y = t0, y0
    for n in range(pasos):
        y, t = y + h * f(t, y), t0 + (n + 1) * h
    return y


torricelli = lambda t, h: -k * math.sqrt(max(h, 0.0))
print(round(euler(torricelli, 0.0, H0, 0.1, 6000) * 100, 2))  # => 11.42
print(round((math.sqrt(H0) - k * 600 / 2) ** 2 * 100, 2))  # => 11.42
```

Diecinueve minutos, en un depósito ideal: un agujero real descarga menos que √(2·g·h)·a, porque el chorro se contrae al salir, y el tiempo real es más largo (el factor de corrección, el coeficiente de descarga, depende de la forma del agujero y se mide). A los diez minutos queda un 23 % de la altura (11,4 cm), no la mitad: el depósito se vacía cada vez más despacio, porque la presión baja con la altura. Euler, con pasos de 0,1 s, coincide con la fórmula en una décima de milímetro.

## Lineales de primer orden: el factor integrante

Una ecuación lineal de primer orden se escribe

```text
y′ = a(t)·y + b(t)
```

con a y b funciones continuas del tiempo. Solo es separable si b = 0 o si a y b son constantes, y en general no lo es: el disipador con una potencia P(t) que cambia, dT/dt = −(T − 25)/τ + P(t)/C, no lo es. La idea para resolverla es fabricar una derivada de un producto.

Si a es constante, a = −1/τ, la ecuación es y′ + y/τ = b(t). El lado izquierdo se parece a la derivada de un producto, y lo es si se multiplica por e^(t/τ):

```text
(e^(t/τ)·y)′ = e^(t/τ)·y′ + e^(t/τ)·y/τ = e^(t/τ)·(y′ + y/τ) = e^(t/τ)·b(t)
```

Y la derivada de algo igualada a una función conocida se resuelve integrando. En general, con a(t) cualquiera, llama A(t) a la primitiva de a que se anula en t0, A(t) = ∫ de t0 a t de a(s) ds, y multiplica la ecuación por el **factor integrante** μ(t) = e^(−A(t)):

```text
μ·y′ − μ·a·y = μ·b        y el lado izquierdo es (μ·y)′, porque μ′ = −a·μ
```

Integrando de t0 a t, con μ(t0) = 1:

```text
y(t) = e^(A(t))·( y0 + ∫ de t0 a t de e^(−A(s))·b(s) ds )
```

**Teorema.** Si a y b son continuas en un intervalo I que contiene a t0, la fórmula anterior es la única solución de y′ = a(t)·y + b(t), y(t0) = y0, y existe en **todo** I.

Que es solución lo acabas de ver: cada paso es reversible. Que es la única lo dice el teorema de Picard del capítulo 2 (la constante de Lipschitz es el máximo de |a| en cada intervalo cerrado), y que no explota, la continuación del mismo capítulo: la fórmula da un valor finito para cada t de I.

Con a constante, la fórmula tiene una forma que merece la pena mirar despacio:

```text
y(t) = y0·e^(−(t − t0)/τ)  +  ∫ de t0 a t de e^(−(t − s)/τ)·b(s) ds
```

El primer término es la **respuesta libre**: lo que haría el sistema con la entrada apagada, olvidando el estado inicial al ritmo de τ. El segundo es la **respuesta forzada**: la suma de lo que aportó la entrada en cada instante pasado s, pesado por e^(−(t − s)/τ), que es lo que queda hoy de un empujón de hace t − s segundos. El sistema tiene **memoria** que se desvanece exponencialmente. Esa integral es una **convolución**, y el capítulo 9 la generaliza a cualquier sistema lineal (y *Señales y control*, en su capítulo 3, la usa para todo).

La fórmula se puede programar tal cual, con las dos integrales hechas por trapecios sobre una rejilla (capítulo 13 de *Cálculo*). No es la forma más eficiente de resolver una lineal, pero sirve para cualquier a(t) y b(t) y es una buena referencia para comprobar otras:

```python
def lineal(a, b, t0, y0, t_final, pasos=2000):
    """Solución de y′ = a(t)·y + b(t) en t_final con la fórmula del factor integrante."""
    h = (t_final - t0) / pasos
    A, integral = 0.0, 0.0
    t_ant, mu_b_ant = t0, b(t0)                 # μ(t0) = 1
    for n in range(1, pasos + 1):
        t = t0 + n * h
        A += h * (a(t_ant) + a(t)) / 2
        mu_b = math.exp(-A) * b(t)
        integral += h * (mu_b_ant + mu_b) / 2
        t_ant, mu_b_ant = t, mu_b
    return math.exp(A) * (y0 + integral)


TAU = 1.0                                      # s: el RC de referencia
carga = lineal(lambda t: -1 / TAU, lambda t: 5 / TAU, 0.0, 0.0, 2.0)
print(round(carga, 6), round(5 * (1 - math.exp(-2.0)), 6))  # => 4.323324 4.323324
```

Con la fuente de 5 V vuelve la carga de siempre, 5·(1 − e^(−t)), ahora sin haber separado nada.

## La superposición

La solución de una lineal tiene siempre la misma estructura. Si y_p es **una** solución cualquiera de la ecuación completa (una **solución particular**) e y es otra, su diferencia cumple la ecuación **homogénea** asociada: (y − y_p)′ = a(t)·(y − y_p), porque las b se cancelan. Y las soluciones de la homogénea son C·e^(A(t)). Así que **todas** las soluciones son

```text
y = y_p + C·e^(A(t))
```

una particular más la familia de la homogénea. En el RC con fuente constante, y_p = 5 (el condensador cargado) y la homogénea da C·e^(−t/τ). Encontrar las soluciones de una lineal se reduce a encontrar una, la que sea, y sumarle la familia de la homogénea; la condición inicial fija C.

La segunda consecuencia de la linealidad es la **superposición en la entrada**: si y1 es la solución con la entrada b1 e y2 la solución con b2 (las dos desde y(t0) = 0), la solución con b1 + b2 es y1 + y2, y con c·b1 es c·y1. Se ve en la fórmula, porque la integral es lineal en b. Y de las dos juntas sale la descomposición de cualquier respuesta: **total = libre + forzada**, el estado inicial con la entrada apagada más la entrada con el estado inicial a cero.

```python
seno = lambda t: 5 * math.sin(2 * t) / TAU
fija = lambda t: 2.0 / TAU
menos = lambda t: -1 / TAU
total = lineal(menos, lambda t: seno(t) + fija(t), 0.0, 1.0, 3.0)
libre = lineal(menos, lambda t: 0.0, 0.0, 1.0, 3.0)
forzada_seno = lineal(menos, seno, 0.0, 0.0, 3.0)
forzada_fija = lineal(menos, fija, 0.0, 0.0, 3.0)
print(abs(total - (libre + forzada_seno + forzada_fija)) < 1e-12)  # => True
```

Una advertencia que se olvida a menudo: la superposición vale para las **entradas** con el estado inicial a cero, no para sumar condiciones iniciales y entradas a la vez de cualquier manera. La respuesta con estado inicial 1 y entrada b1 + b2 no es la suma de las respuestas con estado inicial 1 y b1 y con estado inicial 1 y b2: eso contaría el estado inicial dos veces. Y nada de esto vale para la batería del capítulo 1, ni para cualquier otra ecuación no lineal: el doble de potencia no vacía la celda en la mitad de tiempo exactamente, porque la corriente crece más que la potencia.

## El RC con una fuente senoidal

Alimenta el RC de referencia con una senoide de 5 V de pico y ω = 2 rad/s (unos 0,32 Hz, lento a propósito, para que τ = 1 s se note):

```text
dv/dt = (5·sen(ω·t) − v)/τ,   v(0) = 0
```

Lo esperable es que, pasado el transitorio, la tensión del condensador sea una senoide de la misma frecuencia, más pequeña y retrasada: un circuito lineal no inventa frecuencias. Así que se busca una particular de la forma v_p = A·sen(ω·t) + B·cos(ω·t) y se sustituye. Igualando los coeficientes de seno y de coseno a los dos lados sale un sistema de dos ecuaciones:

```text
−ω·B = (5 − A)/τ   (senos)        ω·A = −B/τ   (cosenos)
⟹   A = 5/(1 + (ωτ)²),   B = −5·ωτ/(1 + (ωτ)²)
```

Es el método de los **coeficientes indeterminados**, que el capítulo 7 desarrolla para segundo orden. Escrita como una sola senoide, v_p = V·sen(ω·t + φ) con amplitud V = 5/√(1 + (ωτ)²) y fase φ = −arctan(ωτ): con ωτ = 2, 2,24 V de pico y 63,4° de retraso. Es exactamente lo que da el filtro paso bajo RC con impedancias (capítulo 23 de *Circuitos*): el módulo y la fase de 1/(1 + j·ωτ). Las impedancias son el atajo que se salta la ecuación diferencial cuando solo interesa el régimen permanente.

La solución completa es la particular más la familia de la homogénea, v = V·sen(ω·t + φ) + C·e^(−t/τ), y v(0) = 0 fija C = −V·sen φ = 2 V:

```python
VM, W = 5.0, 2.0
V = VM / math.sqrt(1 + (W * TAU) ** 2)
FASE = -math.atan(W * TAU)
C = -V * math.sin(FASE)
print(round(V, 4), round(math.degrees(FASE), 1), round(C, 6))  # => 2.2361 -63.4 2.0


def rc_seno(t):
    return V * math.sin(W * t + FASE) + C * math.exp(-t / TAU)


numerica = lineal(menos, lambda t: VM * math.sin(W * t) / TAU, 0.0, 0.0, 4.0, pasos=4000)
print(round(numerica, 5), round(rc_seno(4.0), 5))  # => 1.31699 1.31699
```

![Gráfica de tensión frente al tiempo, de 0 a 10 s, con el eje vertical de −5 a 5 V, del RC de referencia con τ = 1 s alimentado con una senoide de 5 V de pico y 2 rad/s desde el condensador descargado. La senoide de la fuente, en gris fino, oscila entre −5 y 5 V. La respuesta total, en azul grueso, empieza en 0 V y, tras un primer ciclo deformado, se convierte en una senoide de 2,24 V de pico retrasada respecto a la fuente. En negro discontinuo, el régimen permanente, la senoide de 2,24 V y 63,4° de retraso que la respuesta total alcanza. En amarillo, el transitorio, la diferencia entre las dos: empieza en 2 V y se apaga como 2·e^(−t), casi a cero a los 4 s.](figures/03-ode-rc-sine.svg "La respuesta del RC a una senoide es el régimen permanente (la senoide filtrada) más un transitorio que se apaga con τ")

La figura enseña la descomposición. El transitorio arranca en 2 V porque el régimen permanente, en t = 0, vale V·sen φ = −2 V, y la tensión real tiene que empezar en 0: el transitorio es lo que corrige la diferencia entre dónde está el condensador y dónde «debería» estar, y se apaga en unas pocas τ. Después, solo queda la senoide. Es la justificación de lo que haces sin pensar al analizar un filtro con impedancias: suponer que el transitorio ya ha pasado. Con un filtro de τ = 1 ms, a los 5 ms es cierto; con el disipador de τ = 300 s, tardaría 25 minutos.

## El disipador con potencia variable

La resistencia del disipador de referencia (C = 60 J/K, Rth = 5 K/W, τ = 300 s) disipa 10 W durante 10 minutos y se apaga. La ecuación es lineal con una entrada a trozos:

```text
dT/dt = −(T − 25)/τ + P(t)/C,   P(t) = 10 W si t < 600 s, 0 después
```

La fórmula del factor integrante funciona aunque la entrada salte (basta con que sea integrable; la solución sigue siendo continua, y es la derivada la que salta). En la práctica se resuelve **a trozos**, encadenando: en cada tramo, P es constante y la solución es la exponencial hacia su equilibrio, que empieza donde terminó el tramo anterior. Hasta los 600 s, T va hacia 75 °C desde 25; después, hacia 25 °C desde donde se quedó.

```python
C_TERMICA, RTH, T_AMB, TAU_T = 60.0, 5.0, 25.0, 300.0


def tramo(t, inicio, final):
    """Exponencial que va de `inicio` hacia `final` con la constante de tiempo del disipador."""
    return final + (inicio - final) * math.exp(-t / TAU_T)


T_600 = tramo(600, T_AMB, T_AMB + 10 * RTH)
T_1200 = tramo(600, T_600, T_AMB)
print(round(T_600, 2), round(T_1200, 2))  # => 68.23 30.85

potencia = lambda t: 10.0 if t < 600 else 0.0
disipador = lambda t, temperatura: -(temperatura - T_AMB) / TAU_T + potencia(t) / C_TERMICA
print(round(euler(disipador, 0.0, T_AMB, 0.5, 2400), 2))  # => 30.84
```

A los 10 minutos el disipador llega a 68,2 °C, sin haber alcanzado los 75 °C del equilibrio (le faltaba un 14 %: e^(−2)), y diez minutos después de apagarse sigue a 30,9 °C. Euler, con pasos de medio segundo, da 30,84 °C: una centésima por debajo. Que un componente se pueda sobrecargar durante un rato sin pasar de su temperatura máxima, porque la masa térmica no le deja calentarse del todo, es la idea de las **especificaciones de servicio intermitente** de motores y transformadores, y la de las curvas de impedancia térmica transitoria del capítulo 2 de *Electrónica de potencia*.

## La mezcla en un depósito

Hasta ahora a(t) era constante. Un caso en el que no lo es: un depósito con 100 L de agua limpia empieza a recibir 4 L/min de una disolución con 50 g/L de una sal (un abono en un fertirrigador, un producto en un baño químico) y, bien removido, desagua 2 L/min. El volumen crece, V(t) = 100 + 2·t litros, y la sal que sale por minuto es el caudal de salida por la concentración en ese momento, 2·m/V(t). La masa de sal m(t), en gramos, cumple

```text
dm/dt = 4·50 − 2·m/(100 + 2·t)
```

Es lineal con a(t) = −2/(100 + 2t), que no es constante: la misma sal se diluye en un volumen cada vez mayor. La primitiva de a es A(t) = −ln((100 + 2t)/100), así que el factor integrante es μ = e^(−A) = (100 + 2t)/100. Con m(0) = 0:

```text
(100 + 2t)·m = ∫ de 0 a t de 200·(100 + 2s) ds = 200·(100·t + t²)   ⟹   m(t) = 200·t·(100 + t)/(100 + 2t)
```

El depósito llega a 300 L a los 100 minutos, con m = 200·100·200/300 ≈ 13.333 g: una concentración de 44,4 g/L, por debajo de los 50 g/L de la entrada, porque el agua limpia inicial sigue diluyendo y lo que sale se lleva sal. La fórmula general, programada, lo confirma sin haber hecho la primitiva a mano:

```python
sal = lineal(lambda t: -2 / (100 + 2 * t), lambda t: 4 * 50.0, 0.0, 0.0, 100.0)
print(round(sal), round(200 * 100 * 200 / 300), round(sal / 300, 1))  # => 13333 13333 44.4
```

## Con el ordenador: el rizado de un PWM filtrado y de un disipador a ratos

El capítulo 17 de *Electrónica digital y microcontroladores* fabrica una salida analógica filtrando un PWM con un RC, y usa una fórmula aproximada para el rizado: Vpp ≈ Vcc·D·(1 − D)/(f·τ), válida si el periodo es mucho menor que τ. Con la solución de las lineales se puede calcular el rizado **exacto** para cualquier frecuencia, y ver cuándo deja de valer la aproximación.

En régimen periódico, la tensión del condensador sube durante el tiempo en alto, D·T, hacia Vcc, y baja durante el tiempo en bajo, (1 − D)·T, hacia 0, cada tramo con una exponencial. Llama v_min a la tensión al empezar el tramo alto y v_max al terminarlo. Con a = e^(−D·T/τ) y b = e^(−(1 − D)·T/τ), los dos tramos dicen

```text
v_max = Vcc + (v_min − Vcc)·a        v_min = 0 + (v_max − 0)·b
```

dos ecuaciones lineales con dos incógnitas. Su solución da el régimen periódico sin simular ni un solo periodo. La función siguiente lo resuelve para dos niveles cualesquiera (alto y bajo), así que vale para el PWM y para cualquier sistema de primer orden con una entrada que conmuta:

```python
def periodico(alto, bajo, t_alto, t_bajo, tau):
    """(mínimo, máximo) del régimen periódico de un primer orden con entrada cuadrada."""
    a, b = math.exp(-t_alto / tau), math.exp(-t_bajo / tau)
    minimo = (bajo * (1 - b) + alto * (1 - a) * b) / (1 - a * b)
    return minimo, alto + (minimo - alto) * a


T_PWM, TAU_RC = 1 / 62500, 10e3 * 100e-9          # temporizador 0 y el RC de 10 kΩ y 100 nF
lo, hi = periodico(5.0, 0.0, 0.25 * T_PWM, 0.75 * T_PWM, TAU_RC)
print(round((hi - lo) * 1000, 2), round((lo + hi) / 2, 3))  # => 15.0 1.25
```

El rizado sale de 15,0 mV alrededor de 1,25 V, lo mismo que la simulación con ngspice del capítulo 17 de *Electrónica digital y microcontroladores* y que la fórmula aproximada. Con D = 0,5 la solución se simplifica (por simetría v_min + v_max = Vcc) y queda Vpp = Vcc·tanh(T/(4τ)); la aproximación es Vcc·T/(4τ), el primer término de la serie de tanh. Así que la aproximación vale mientras T/(4τ) sea pequeño, y siempre exagera el rizado (tanh x < x):

```python
for f in (62500, 6250, 1000, 100):
    lo, hi = periodico(5.0, 0.0, 0.5 / f, 0.5 / f, TAU_RC)
    aproximada = 5.0 * 0.25 / (f * TAU_RC)
    print(f"{f:6} Hz  exacto {(hi - lo) * 1000:8.1f} mV   aproximado {aproximada * 1000:8.1f} mV")
```

```text
 62500 Hz  exacto     20.0 mV   aproximado     20.0 mV
  6250 Hz  exacto    199.9 mV   aproximado    200.0 mV
  1000 Hz  exacto   1224.6 mV   aproximado   1250.0 mV
   100 Hz  exacto   4933.1 mV   aproximado  12500.0 mV
```

A 1 kHz (T = τ) la aproximación se equivoca un 2 %; a 100 Hz, da un rizado de 12,5 V, imposible con una fuente de 5 V, porque supone que el condensador sube en rampa cuando en realidad tiene tiempo de cargarse del todo.

La misma función sirve para el disipador de referencia con la resistencia encendida 2 minutos (10 W, hacia 75 °C) y apagada otros 2 (hacia 25 °C). El periodo, 240 s, es comparable a τ = 300 s: el rizado es grande y la aproximación no sirve.

```python
lo, hi = periodico(75.0, 25.0, 120.0, 120.0, 300.0)
print(round(lo, 2), round(hi, 2), round(50 + 25 * math.tanh(120 / (2 * 300)), 2))  # => 45.07 54.93 54.93
```

![Gráfica de la temperatura del disipador frente al tiempo, de 0 a 3600 s, con el eje vertical de 20 a 60 °C. La resistencia se enciende 120 s con 10 W y se apaga 120 s, una y otra vez, desde 25 °C. La curva azul sube en dientes de sierra curvados: cada tramo encendido es un trozo de exponencial hacia 75 °C y cada tramo apagado, un trozo hacia 25 °C. La envolvente crece durante los primeros 20 minutos y se estabiliza entre las dos líneas discontinuas del régimen periódico, 45,07 y 54,93 °C, alrededor de la temperatura media de 50 °C, que es la de una potencia constante de 5 W.](figures/03-ode-heatsink-duty.svg "Un disipador que trabaja a ratos: la temperatura oscila alrededor de la que daría la potencia media, con un rizado que depende del periodo frente a τ")

En régimen, el disipador oscila entre 45,1 y 54,9 °C: alrededor de los 50 °C que daría la potencia media de 5 W, con ±4,9 °C de rizado, que sale de nuevo con una tangente hiperbólica. Un PWM de 62,5 kHz en un filtro de 1 ms y un disipador de 300 s que se enciende cada cuatro minutos son el mismo problema: una lineal de primer orden con una entrada cuadrada. Si el periodo es corto frente a τ, el sistema solo ve la media; si es comparable, sigue a la entrada. Es la razón por la que la temperatura de un MOSFET conmutando a 20 kHz es la de su potencia media (capítulo 2 de *Electrónica de potencia*), y la de un motor que arranca y para cada pocos minutos, no.

## Resumen

- Una ecuación **separable**, y′ = g(t)·h(y), se resuelve integrando dy/h(y) = g(t)·dt; las soluciones constantes h(y) = 0 se buscan aparte. El depósito de Torricelli se vacía en T = 2·√h0/k.
- Una **lineal** de primer orden, y′ = a(t)·y + b(t), se resuelve multiplicando por el **factor integrante** e^(−A(t)), con A la primitiva de a: y = e^(A)·(y0 + ∫ e^(−A)·b). La solución existe y es única en todo el intervalo donde a y b son continuas.
- Con a = −1/τ, la solución es la **respuesta libre**, y0·e^(−t/τ), más la **respuesta forzada**, una convolución con e^(−(t − s)/τ): memoria que se desvanece con τ.
- Todas las soluciones son una particular más la familia de la homogénea. La **superposición** vale para las entradas con estado inicial cero: total = libre + forzada. Nada de esto vale en las no lineales.
- El RC con una senoide da una senoide de amplitud V/√(1 + (ωτ)²) y fase −arctan(ωτ), lo mismo que las impedancias, más un transitorio que se apaga en unas τ.
- Con entradas a trozos, la solución se encadena tramo a tramo y es continua. Con una entrada cuadrada, el régimen periódico sale de un sistema de dos ecuaciones; con D = 0,5, el rizado es Vcc·tanh(T/(4τ)), que la fórmula Vcc·T/(4τ) aproxima solo si T ≪ τ.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Di si cada ecuación es separable, lineal, las dos cosas o ninguna: (a) y′ = t·y; (b) y′ = y + t; (c) y′ = t·y²; (d) y′ = sen(t·y); (e) y′ = (1 − y)/τ.</summary>

(a) Las dos: es t·y, el producto de una función de t por una de y, y es lineal con a(t) = t, b = 0. (b) Lineal (a = 1, b = t), pero no separable: y + t no se puede escribir como g(t)·h(y). (c) Separable (g = t, h = y²), no lineal. (d) Ninguna: ni es un producto ni es lineal; hay que simularla. (e) Las dos: lineal con coeficientes constantes y separable porque no depende de t (toda autónoma es separable). Las que son las dos cosas se pueden resolver por cualquiera de los dos caminos, y deben dar lo mismo: en (a), separando, ln|y| = t²/2 + C; con el factor integrante, A(t) = t²/2 y y = y0·e^(t²/2).

```python
print(round(lineal(lambda t: t, lambda t: 0.0, 0.0, 1.0, 1.0), 5), round(math.exp(0.5), 5))  # => 1.64872 1.64872
```
</details>

<details class="ej" markdown="1">
<summary>2. Resuelve y′ + 2·t·y = t con y(0) = 0 con el factor integrante, y comprueba el resultado con `lineal`. ¿A qué valor tiende la solución?</summary>

Aquí a(t) = −2t, A(t) = −t², y el factor integrante es e^(t²): (e^(t²)·y)′ = t·e^(t²). La primitiva de t·e^(t²) es e^(t²)/2, así que e^(t²)·y = e^(t²)/2 + C, y = 1/2 + C·e^(−t²), y con y(0) = 0, C = −1/2: y = (1 − e^(−t²))/2. Tiende a 1/2, el valor que hace y′ = 0 cuando t es grande: 2·t·y = t.

```python
y_ej = lineal(lambda t: -2 * t, lambda t: t, 0.0, 0.0, 1.5)
print(round(y_ej, 5), round((1 - math.exp(-1.5 ** 2)) / 2, 5))  # => 0.4473 0.4473
```
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: el NTC de la planta térmica (capítulo 18 de *Señales y control*) no sigue al disipador al instante: su lectura T_s cumple T_s′ = (T − T_s)/τs con τs = 15 s. Si el disipador se calienta en rampa a 0,1 K/s, ¿cuánto se retrasa la lectura en régimen? ¿Qué error de temperatura supone?</summary>

Es el RC con rampa del capítulo 2 con otros nombres. Con T(t) = 25 + 0,1·t y T_s(0) = 25, la solución (por el factor integrante, o por la particular T_s = 25 + 0,1·(t − τs) más la homogénea) es T_s = 25 + 0,1·(t − τs) + 0,1·τs·e^(−t/τs). En régimen, la lectura es la temperatura de hace τs = 15 s: va 0,1·15 = 1,5 K por debajo de la real.

```python
TS = 15.0
lectura = lineal(lambda t: -1 / TS, lambda t: (25 + 0.1 * t) / TS, 0.0, 25.0, 300.0)
print(round((25 + 0.1 * 300) - lectura, 3))  # => 1.5
```

A los 300 s (20τs) la diferencia es 1,5 K con tres decimales; a los 120 s ya le faltaba solo medio milikelvin. Un controlador que cortara la potencia al leer 60 °C dejaría llegar el disipador a 61,5 °C en el mejor caso, y más si también tarda en reaccionar: es una de las razones por las que el capítulo 18 de *Señales y control* modela el retraso del sensor como parte de la planta.
</details>
