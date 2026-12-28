# Motores monofásicos y generadores de inducción

En casa no hay trifásica, y sin embargo la nevera, la lavadora, el ventilador de techo, la bomba del pozo y el aire acondicionado antiguo llevan motores de inducción. Son **monofásicos**, y tienen un problema que el capítulo 11 ya anunció: una sola fase no crea un campo que gire, sino uno que late, y un campo que late no sabe hacia dónde empujar. Este capítulo explica cómo funcionan a pesar de ello (y por qué necesitan un condensador o una espira en cortocircuito para arrancar), qué le pasa a un motor trifásico cuando pierde una fase, y cómo hacer funcionar uno trifásico con una red monofásica.

La segunda mitad le da la vuelta a la máquina. Con deslizamiento negativo, el motor de inducción es un **generador**: el de las minicentrales hidráulicas, los aerogeneradores de primera generación y, con un convertidor en el rotor, los doblemente alimentados que hoy siguen girando en muchos parques eólicos. Verás cuánto entrega el motor de referencia como generador, por qué necesita potencia reactiva y cómo se autoexcita con condensadores cuando no hay red. En la mesa, las bobinas y la brújula del capítulo 11 harán de motor monofásico, con su fase auxiliar y una avería.

## Un campo que late son dos que giran

El capítulo 11 lo demostró con una identidad trigonométrica: una bobina con corriente alterna crea una fmm F̂·cos θ·cos ωt, que es la suma de dos ondas de amplitud F̂/2 que giran en sentidos opuestos a la velocidad de sincronismo. Esta **teoría de los dos campos giratorios** convierte el motor monofásico en dos motores trifásicos superpuestos, uno que empuja hacia delante y otro hacia atrás, cada uno con la mitad del campo.

Si el rotor gira hacia delante con deslizamiento s respecto al campo directo, respecto al campo inverso (que gira a −ω_s) su deslizamiento es:

s_inv = (−n_s − n)/(−n_s) = 1 + n/n_s = **2 − s**

Cada campo produce el par de un motor de inducción con su deslizamiento: el directo, el de la curva del capítulo 14 con deslizamiento s; el inverso, el de la misma curva con 2 − s, pero en sentido contrario. El par total es la diferencia:

- **Parado** (s = 1), los dos deslizamientos valen 1 y los dos pares son iguales: el par de arranque es **cero**. El motor zumba, se calienta y no se mueve.
- **Girando hacia delante** (s pequeño), el campo directo ve un deslizamiento pequeño y da un par grande; el inverso ve un deslizamiento cercano a 2, donde la curva da poco par. Gana el directo, y el motor sigue girando hacia donde lo empujaste.
- **Girando hacia atrás**, lo mismo con los papeles cambiados: un monofásico empujado hacia atrás sigue hacia atrás.

![Gráfica del par frente a la velocidad, de −1500 a 1500 rpm, del motor de referencia con una fase abierta, según la teoría de los dos campos giratorios. La curva del campo directo, en azul discontinuo, es positiva en todo el rango, crece despacio y tiene su máximo, de unos 37 N·m, hacia 1330 rpm, para caer a cero en 1500 rpm. La curva del campo inverso, en amarillo discontinuo, es la misma reflejada respecto al origen: negativa, con su mínimo hacia −1330 rpm. La suma, en azul continuo y más gruesa, pasa por cero en 0 rpm, marcado con un círculo y el rótulo «parado: par cero», es positiva para velocidades positivas, con un máximo de unos 35 N·m, y negativa y simétrica para velocidades negativas.](figures/15-double-field.svg "Dos campos que giran al revés: el par se anula con el rotor parado y gana el que va en el sentido del giro")

## El motor trifásico que pierde una fase

El caso más instructivo (y el más frecuente en la industria) es un motor trifásico en estrella al que se le abre una fase: un fusible fundido, un contacto del contactor quemado. Las dos fases que quedan llevan la misma corriente con signos opuestos y el motor pasa a ser monofásico, alimentado con la tensión entre fases. Las componentes simétricas del capítulo 4 lo resuelven: la corriente de secuencia directa pasa por el circuito equivalente con deslizamiento s, la inversa por el mismo circuito con 2 − s, y como las dos tienen el mismo módulo, la corriente de línea es la tensión entre fases dividida entre la suma de las dos impedancias:

I = V_ab / (Z(s) + Z(2 − s))

Con el motor de referencia:

```python
import cmath
import math

V1 = 400 / math.sqrt(3)
R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0
W_S = 2 * math.pi * 50 / 2

def fase(s):
    """Impedancia por fase y fracción de la corriente que va al rotor, con deslizamiento s."""
    z2 = complex(R2 / s, X2)
    zm = complex(0, XM)
    return complex(R1, X1) + z2 * zm / (z2 + zm), zm / (z2 + zm)

def trifasico(s, v=V1):
    z, k = fase(s)
    i = v / z
    return abs(i), 3 * abs(i * k) ** 2 * R2 / s / W_S

def fase_perdida(s, v_ab=400.0):
    """Corriente de línea y par con una fase abierta (estrella sin neutro)."""
    z_d, k_d = fase(s)
    z_i, k_i = fase(2 - s)
    i = abs(v_ab / (z_d + z_i))
    i_sec = i / math.sqrt(3)                       # módulo de cada secuencia
    par = 3 * ((i_sec * abs(k_d)) ** 2 * R2 / s - (i_sec * abs(k_i)) ** 2 * R2 / (2 - s)) / W_S
    return i, par

for s in (0.035, 0.1, 0.2, 1.0):
    i3, t3 = trifasico(s)
    i1, t1 = fase_perdida(s)
    print(f"s = {s:5.3f}: trifásico {t3:5.1f} N·m con {i3:5.1f} A; sin una fase {t1:5.1f} N·m con {i1:5.1f} A")
```

```text
s = 0.035: trifásico  27.7 N·m con   7.5 A; sin una fase  21.3 N·m con  11.6 A
s = 0.100: trifásico  61.9 N·m con  17.8 A; sin una fase  34.4 N·m con  23.7 A
s = 0.200: trifásico  80.6 N·m con  28.6 A; sin una fase  30.2 N·m con  32.1 A
s = 1.000: trifásico  42.5 N·m con  46.3 A; sin una fase   0.0 N·m con  40.1 A
```

Con el rotor parado, cero par y 40 A: un motor que pierde una fase estando parado no arranca, y si nadie lo protege se quema con la corriente de arranque. Girando, sigue funcionando, pero da mucho menos par con más corriente. El par máximo y el punto de trabajo con el ventilador del capítulo 14 lo cuantifican:

```python
t_max_1f, s_max_1f = max((fase_perdida(k / 1000)[1], k / 1000) for k in range(5, 1000))
print(f"par máximo sin una fase: {t_max_1f:.1f} N·m a s = {s_max_1f}")  # => par máximo sin una fase: 34.6 N·m a s = 0.114

def ventilador(w):
    return 26.0 * (w / (1450 * math.pi / 30)) ** 2

bajo, alto = 0.001, 0.11
for _ in range(60):
    s = (bajo + alto) / 2
    if fase_perdida(s)[1] > ventilador(W_S * (1 - s)):
        alto = s
    else:
        bajo = s
i_vent, t_vent = fase_perdida(s)
print(f"con el ventilador: {1500 * (1 - s):.0f} rpm, {t_vent:.1f} N·m, {i_vent:.1f} A")  # => con el ventilador: 1432 rpm, 25.4 N·m, 14.0 A
```

El par máximo cae a 34,6 N·m, el 42 % del trifásico. El ventilador sigue girando, casi a la misma velocidad (1432 rpm en lugar de 1451), y nadie nota nada a simple vista. Pero la corriente es de **14 A**, casi el doble de los 7,15 A con las tres fases. Las pérdidas en el cobre se multiplican por casi cuatro y, además, el campo inverso induce en el rotor corrientes de casi 100 Hz (frecuencia (2 − s)·f), que calientan las barras por efecto pelicular. El motor se quema en minutos u horas, según la carga. Por eso los relés térmicos de motor de clase moderna llevan detección de **pérdida de fase** o de desequilibrio, y por eso el capítulo 27 insiste en ellos.

## Arrancar un monofásico: la fase auxiliar

Para que un monofásico arranque solo, hace falta que el campo gire al menos durante el arranque. La receta del capítulo 11 pide dos devanados desplazados en el espacio con corrientes desfasadas en el tiempo. Los motores monofásicos llevan un **devanado principal** y un **devanado auxiliar** a 90° eléctricos en el espacio, y consiguen el desfase en el tiempo de varias formas:

- **Fase partida** (*split-phase*): el auxiliar es de hilo fino, con mucha resistencia y poca inductancia; su corriente va menos retrasada que la del principal, unos 25–30°. Poco par de arranque; un interruptor centrífugo lo desconecta al llegar a velocidad.
- **Condensador de arranque**: un condensador electrolítico en serie con el auxiliar adelanta su corriente hasta casi 90° respecto a la del principal. Mucho par de arranque (compresores, bombas); también se desconecta con un interruptor centrífugo o un relé, porque el condensador electrolítico no aguanta la alterna de forma continua.
- **Condensador permanente** (*PSC*, *permanent split capacitor*): un condensador de polipropileno, más pequeño, siempre conectado. Se elige para que el campo sea casi circular en el punto de trabajo, no en el arranque: poco par de arranque, pero marcha suave, silenciosa y con buen rendimiento. Es el de los ventiladores de techo, los extractores y muchas bombas de circulación.
- **Espira de sombra** (*shaded pole*): una espira de cobre en cortocircuito abraza una parte de cada polo; la corriente inducida en ella retrasa el flujo de esa parte, y el campo «se arrastra» de la parte sin sombra a la sombreada. Es el más barato y el peor (rendimientos muy bajos), y solo sirve para pocos vatios: ventiladores de hornos, bombas de desagüe de lavadoras, pequeños extractores.

La avería típica de un PSC o de uno con condensador de arranque se explica sola con lo anterior: si el condensador se seca o se abre, el auxiliar no lleva corriente, el motor es monofásico puro, zumba y no arranca; si lo empujas con la mano (con cuidado), arranca y gira en el sentido en que lo empujaste. Es exactamente la avería de la mesa de este capítulo.

## Un trifásico en una red monofásica

¿Y si tienes un motor trifásico y solo una red monofásica? Si sus devanados admiten la conexión en triángulo a 230 V (un motor de placa «230/400 V», como sería el de referencia si su caja de bornes da acceso a los seis extremos), se puede conectar en triángulo entre fase y neutro, con un **condensador** entre uno de los bornes de la red y el tercer borne del motor: es la **conexión Steinmetz**. El condensador hace de fase auxiliar y fabrica una tercera tensión desfasada.

¿Qué condensador? El que hace mínima la componente inversa de las tensiones del motor en el punto de trabajo. Con la red en los bornes a y b y el condensador entre a y c, la tensión del borne c es la incógnita; las componentes simétricas de las tres tensiones de los devanados dan sus corrientes, y la ley de Kirchhoff en el borne c (la corriente del condensador es la que se lleva el motor por ese borne) da una ecuación lineal:

```python
A = cmath.exp(2j * math.pi / 3)

def steinmetz(s, c, v=230.0, w=2 * math.pi * 50):
    """Desequilibrio (inversa/directa), par y corriente de red del trifásico en triángulo a 230 V
    con un condensador c (F) entre el borne a y el c."""
    z_d, k_d = fase(s)
    z_i, k_i = fase(2 - s)

    def secuencias(vc):
        vab, vbc, vca = v, -vc, vc - v
        return (vab + A * vbc + A * A * vca) / 3, (vab + A * A * vbc + A * vca) / 3

    def kirchhoff(vc):
        vd, vi = secuencias(vc)
        i_bc = A * A * vd / z_d + A * vi / z_i
        i_ca = A * vd / z_d + A * A * vi / z_i
        return (v - vc) * 1j * w * c - (i_ca - i_bc)

    r0, r1 = kirchhoff(0), kirchhoff(1)
    vc = -r0 / (r1 - r0)                      # la ecuación es lineal en vc
    vd, vi = secuencias(vc)
    par = 3 * (abs(vd / z_d * k_d) ** 2 * R2 / s - abs(vi / z_i * k_i) ** 2 * R2 / (2 - s)) / W_S
    i_ab = vd / z_d + vi / z_i
    i_ca = A * vd / z_d + A * A * vi / z_i
    i_red = i_ab - i_ca + (v - vc) * 1j * w * c
    return abs(vi) / abs(vd), par, abs(i_red)

desequilibrio, c_mejor = min((steinmetz(0.035, c * 1e-6)[0], c) for c in range(10, 300))
_, par_s, i_red = steinmetz(0.035, c_mejor * 1e-6)
print(f"C = {c_mejor} µF: inversa/directa {desequilibrio:.3f}, {par_s:.1f} N·m, {i_red:.1f} A de red")  # => C = 150 µF: inversa/directa 0.087, 26.8 N·m, 20.1 A de red
print(f"al arrancar: {steinmetz(1.0, c_mejor * 1e-6)[1]:.1f} N·m")  # => al arrancar: 1.7 N·m
```

Con 150 µF (un condensador de marcha de motor, de polipropileno, para 400 V de alterna como mínimo), el motor trabaja en su punto nominal con 26,8 N·m y una componente inversa del 8,7 %: casi equilibrado, aunque nunca del todo, porque un solo condensador no puede compensar a la vez el módulo y el ángulo. Consume 20,1 A de la red monofásica. Pero arranca con **1,7 N·m**, el 4 % de su par de arranque trifásico: solo vale para cargas que arrancan en vacío (una sierra, un esmeril), o hay que añadir un condensador de arranque en paralelo que se desconecte al coger velocidad. Un variador monofásico-trifásico (entrada a 230 V, salida trifásica a 230 V para el motor en triángulo) es hoy la solución limpia.

## El generador de inducción

Lleva el motor de referencia, conectado a la red trifásica, por encima de la velocidad de sincronismo con una turbina, un salto de agua o el viento. El deslizamiento se hace negativo, R₂′/s es negativa y el circuito equivalente dice que la potencia en el entrehierro **sale** del rotor:

```python
def balance(s, v=V1):
    z, k = fase(s)
    i1 = v / z
    potencia = 3 * v * i1.conjugate()              # P + jQ que la máquina toma de la red
    p_ag = 3 * abs(i1 * k) ** 2 * R2 / s
    return potencia, p_ag, abs(i1)

potencia, p_ag, i_gen = balance(-0.035)
print(f"{1500 * 1.035:.1f} rpm: P = {potencia.real:.0f} W, Q = {potencia.imag:.0f} var, I = {i_gen:.2f} A")  # => 1552.5 rpm: P = -4844 W, Q = 2961 var, I = 8.19 A
print(f"potencia mecánica que entra por el eje: {-(1 + 0.035) * p_ag:.0f} W")  # => potencia mecánica que entra por el eje: 5306 W
```

A 1552,5 rpm, la máquina entrega a la red **4844 W** de potencia activa (el signo negativo dice que la toma con signo contrario), y la turbina tiene que darle 5306 W por el eje (más las pérdidas mecánicas): un rendimiento de generador del 91 %. Pero, a la vez, **absorbe 2961 var de potencia reactiva** de la red. El rotor de jaula no tiene excitación propia: el flujo que necesita para funcionar lo tiene que crear la corriente de magnetización, y esa corriente (inductiva) la pone la red, sea motor o generador.

Esa es la gran ventaja y el gran límite del generador de inducción:

- **Ventaja**: no hay que sincronizarlo. Se conecta a la red girando cerca del sincronismo y entrega más o menos potencia según cuánto lo empuje la turbina; si la velocidad varía un poco, el deslizamiento se ajusta solo. Es robusto, barato y sin escobillas: por eso fue el generador de los aerogeneradores de velocidad fija de los años 80 y 90 y de muchas minicentrales hidráulicas.
- **Límite**: consume reactiva. Para no cargarla a la red se instalan **condensadores** de compensación en bornes. Los necesarios para compensar los 2961 var en el punto de trabajo, en estrella a 230,9 V por fase:

```python
c_comp = potencia.imag / (3 * 2 * math.pi * 50 * V1**2)
print(f"{c_comp * 1e6:.1f} µF por fase en estrella")  # => 58.9 µF por fase en estrella
```

La mayoría de los aerogeneradores modernos ya no usan una jaula conectada directamente: los **doblemente alimentados** (DFIG) son máquinas de rotor bobinado cuyo rotor se alimenta, a través de los anillos, con un convertidor que maneja solo una fracción de la potencia (del orden del deslizamiento máximo, ±30 %) y que controla la velocidad, la potencia activa y la reactiva; y los de **conversión total** usan máquinas síncronas de imanes (capítulo 18) con un convertidor para toda la potencia. Las dos soluciones dejan que la turbina gire a la velocidad que le conviene al viento.

## Generar sin red: la autoexcitación

Sin red, ¿de dónde sale la corriente de magnetización? De unos **condensadores** en bornes: si su reactancia es la adecuada, el magnetismo remanente del rotor induce una tensión pequeña, que hace circular corriente capacitiva, que es inductiva para la máquina y refuerza el flujo, que aumenta la tensión... Es el mismo proceso de cebado del generador de continua en derivación (capítulo 12), con la curva de vacío de la máquina y la **recta del condensador**, E = X_C·I_m, en lugar de la recta del campo.

Y como allí, hace falta la **saturación** para que la tensión se estabilice: con una X_m constante, la recta del condensador o queda por encima de la curva (no se ceba) o por debajo (la tensión crece sin límite). El modelo base del motor de referencia tiene X_m constante, así que para esta cuenta hace falta una curva de vacío; esta es **supuesta**, ilustrativa, ajustada para que pase por el punto de trabajo del capítulo 13 (2,85 A de magnetización con 214 V en el entrehierro) con una pendiente inicial algo mayor:

```python
E_MAX, K_SAT = 325.0, 90.0 / 325.0           # curva supuesta: E = E_MAX·tanh(K·Im), pendiente 90 Ω

def curva_vacio(i_m):
    return E_MAX * math.tanh(K_SAT * i_m)

print(f"{curva_vacio(2.85):.1f} V con 2,85 A")  # => 213.8 V con 2,85 A
i_m = math.atanh(V1 / E_MAX) / K_SAT         # magnetización para 230,9 V en vacío
x_c = V1 / i_m
c_auto = 1 / (2 * math.pi * 50 * x_c)
c_critico = 1 / (2 * math.pi * 50 * 90.0)
print(f"{i_m:.2f} A, X_C = {x_c:.1f} Ω, C = {c_auto * 1e6:.1f} µF; mínimo {c_critico * 1e6:.1f} µF")  # => 3.21 A, X_C = 72.0 Ω, C = 44.2 µF; mínimo 35.4 µF
```

![Gráfica de la tensión por fase frente a la corriente de magnetización, de 0 a 6 A y de 0 a 300 V. La curva de vacío supuesta, en azul, sube casi recta al principio, con una pendiente de 90 Ω, y se curva por la saturación hasta acercarse a 300 V hacia 6 A. Tres rectas salen del origen: la del condensador de 44,2 µF por fase (72 Ω), en amarillo, corta la curva en 230,9 V con 3,21 A, punto marcado con un círculo; la de 35,4 µF, discontinua, es tangente a la curva en el origen y está rotulada como límite; la de 29 µF, más empinada, queda por encima de la curva y está rotulada «no se ceba».](figures/15-self-excitation.svg "Autoexcitación: la tensión se estabiliza donde la recta del condensador corta la curva de vacío saturada")

Con 44 µF por fase en estrella, la máquina girando a 1500 rpm sin carga se ceba hasta 230,9 V por fase; por debajo de 35 µF (la pendiente inicial de la curva), no se ceba. Tres detalles que esta cuenta simplificada no recoge y que hay que saber:

- **La frecuencia la fija la velocidad**, no ninguna red: f ≈ p·n/60 (un poco por encima, porque con carga el rotor tiene deslizamiento negativo). Si la turbina se acelera, sube la frecuencia, baja X_C, sube X_m y cambia la tensión.
- **La tensión cae con la carga**, y mucho: la carga se lleva parte de la corriente de los condensadores. Con una carga inductiva (un motor), puede desexcitarse de golpe. Los generadores aislados de este tipo necesitan regular la capacidad o la carga (con una carga de lastre que disipa lo que no se consume).
- **El cebado necesita remanente**: un rotor que nunca se ha magnetizado o que ha perdido el remanente no arranca; se le da un pulso de continua en un devanado, como al de continua.

## En la mesa

Vuelve a las tres bobinas, el inversor y la brújula del capítulo 11 (estrella, 5,7 Ω por bobina, PWM del 25 % en la fase que va a 12 V). Vas a hacer con ellas dos motores monofásicos.

**El monofásico puro.** Si alternas solo entre a+b− y a−b+ (la fase c al aire), las bobinas a y b llevan la misma corriente con signos opuestos: es exactamente un motor trifásico con la fase c abierta. El campo ya no gira: late a lo largo de una dirección fija, el eje de −30° (y su opuesto, 150°). La brújula se alinea con esa dirección y, si la frecuencia es baja, oscila de un lado a otro. Empuja la aguja con el dedo para que dé vueltas a la frecuencia de la alternancia (una vuelta por cada ciclo) y verás que puede seguir girando **en cualquiera de los dos sentidos**: la aguja es un imán, un rotor síncrono, y se engancha al campo directo o al inverso según hacia dónde la empujes. Es la teoría de los dos campos en directo.

**La fase auxiliar.** El eje de la bobina c, a 240° (−120°), está justo a 90° del eje −30° de las bobinas a y b en serie. Las bobinas a y b son el devanado principal, y c el auxiliar. Si alternas los cuatro estados a+b−, c+ (a y b a masa), a−b+, c− (a y b a 12 V), el campo salta de 90° en 90°: −30°, −120°, 150°, 60°, como un motor bifásico. Calcula el vector espacial de los cuatro estados, con la corriente de cada uno:

```python
A3 = cmath.exp(2j * math.pi / 3)
R_BOB, R_DS, V_PWM = 5.69, 0.24, 12.0 * 64 / 255

def vector(ia, ib, ic):
    return 2 / 3 * (ia + A3 * ib + A3 * A3 * ic)

i_principal = V_PWM / (2 * R_BOB + 2 * R_DS)                  # a y b en serie
i_auxiliar = V_PWM / (R_BOB + R_BOB / 2 + R_DS + R_DS / 2)    # c, y a y b en paralelo
estados = (("a+ b-", (i_principal, -i_principal, 0.0)),
           ("c+", (-i_auxiliar / 2, -i_auxiliar / 2, i_auxiliar)),
           ("a- b+", (-i_principal, i_principal, 0.0)),
           ("c-", (i_auxiliar / 2, i_auxiliar / 2, -i_auxiliar)))
for nombre, corrientes in estados:
    v = vector(*corrientes)
    print(f"{nombre:>6}: {abs(v):.3f} A a {math.degrees(cmath.phase(v)):6.1f}°")
```

```text
 a+ b-: 0.293 A a  -30.0°
    c+: 0.339 A a -120.0°
 a- b+: 0.293 A a  150.0°
    c-: 0.339 A a   60.0°
```

Cuatro direcciones a 90° con módulos parecidos (0,29 y 0,34): un campo casi circular que gira a saltos. La brújula gira sola, en el sentido de −30° a −120° (el de las agujas del reloj vista desde arriba con la colocación del capítulo 11). El firmware es el del capítulo 11 con otra tabla de pasos y dos modos:

```avr
// archivo: uart.h
// La UART como salida y entrada estándar: printf y fgets viajan por el cable USB-serie.
#ifndef UART_H
#define UART_H
#include <avr/io.h>
#include <stdio.h>
#define BAUD 9600
#include <util/setbaud.h>

static int uart_escribir(char c, FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(UDRE0))) {}
    UDR0 = c;
    return 0;
}

static int uart_leer(FILE *flujo) {
    (void)flujo;
    while (!(UCSR0A & _BV(RXC0))) {}
    return UDR0;
}

static FILE uart = FDEV_SETUP_STREAM(uart_escribir, uart_leer, _FDEV_SETUP_RW);

static inline void uart_iniciar(void) {
    UBRR0H = UBRRH_VALUE;
    UBRR0L = UBRRL_VALUE;
#if USE_2X
    UCSR0A |= _BV(U2X0);
#else
    UCSR0A &= ~_BV(U2X0);
#endif
    UCSR0B = _BV(TXEN0) | _BV(RXEN0);
    stdout = stdin = &uart;
}
#endif
```

```avr
// Monofásico puro y con fase auxiliar, con las bobinas del capítulo 11.
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include <util/delay.h>
#include "uart.h"

#define CICLO 64
#define EN_TODOS (_BV(PD5) | _BV(PD6) | _BV(PD7))

static const int8_t monofasico[2][3] = {{1, -1, 0}, {-1, 1, 0}};
static const int8_t auxiliar[4][3] = {{1, -1, 0}, {-1, -1, 1}, {-1, 1, 0}, {1, 1, -1}};

static void inversor_iniciar(void) {
    DDRB |= _BV(PB1) | _BV(PB2) | _BV(PB3);
    DDRD |= _BV(PD3) | _BV(PD4) | _BV(PD5) | _BV(PD6) | _BV(PD7);
    PORTD |= _BV(PD2);                               // pull-up de nFAULT
    GTCCR = _BV(TSM) | _BV(PSRASY) | _BV(PSRSYNC);   // para los preescaladores
    TCCR1A = _BV(COM1A1) | _BV(COM1B1) | _BV(WGM10); // phase correct, 8 bits (TOP = 255)
    TCCR1B = _BV(CS10);                              // sin preescalado
    TCCR2A = _BV(COM2A1) | _BV(WGM20);               // phase correct (TOP = 255)
    TCCR2B = _BV(CS20);
    TCNT1 = 0;
    TCNT2 = 0;
    OCR1A = OCR1B = OCR2A = 0;                       // en seis pasos, todo a masa al empezar
    GTCCR = 0;                                       // arrancan a la vez
}

static void aplicar(const int8_t p[3]) {
    volatile uint8_t *const ocr[3] = {&OCR1AL, &OCR1BL, &OCR2A};
    uint8_t en = 0;
    for (uint8_t k = 0; k < 3; k++) {
        *ocr[k] = p[k] > 0 ? CICLO : 0;
        if (p[k] != 0) en |= _BV(PD5 + k);
    }
    PORTD = (PORTD & ~EN_TODOS) | en;
}

static void recorrer(const char *nombre, const int8_t (*pasos)[3], uint8_t n) {
    for (uint8_t k = 0; k < n; k++) {
        aplicar(pasos[k]);
        printf("%s %u: OCR %3u %3u %3u, EN %u%u%u\n", nombre, k, OCR1AL, OCR1BL, OCR2A,
               (PORTD >> PD5) & 1, (PORTD >> PD6) & 1, (PORTD >> PD7) & 1);
        _delay_ms(250);
    }
}

int main(void) {
    uart_iniciar();
    inversor_iniciar();
    PORTD |= _BV(PD3) | _BV(PD4);
    _delay_ms(1);
    recorrer("mono", monofasico, 2);
    recorrer("aux", auxiliar, 4);
    PORTD &= ~EN_TODOS;
    cli();
    sleep_mode();
}
```

```text
mono 0: OCR  64   0   0, EN 110
mono 1: OCR   0  64   0, EN 110
aux 0: OCR  64   0   0, EN 110
aux 1: OCR   0   0  64, EN 111
aux 2: OCR   0  64   0, EN 110
aux 3: OCR  64  64   0, EN 111
```

Esa es la salida del banco de simavr. En los estados c+ y c−, las tres salidas están activas: c troceada hacia 12 V con a y b a masa, o a y b troceadas hacia 12 V con c a masa. En el firmware real, los bucles se repiten sin fin y un pulsador elige el modo.

| Medida | Esperado (calculado) | Margen razonable |
|---|---|---|
| Monofásico: dirección en la que se alinea la aguja | eje de −30° (o 150°) | ±10° (colocación de las bobinas) |
| Monofásico: ¿arranca sola? | no; oscila, y gira hacia donde la empujes | — |
| Con fase auxiliar: saltos del campo | 90°, hacia las agujas del reloj | — |
| Corriente media de las bobinas a y b en serie | 0,25 A | ±15 % |
| Corriente media de c en los estados auxiliares | 0,34 A | ±15 % |

## Avería

Con el programa de la fase auxiliar, la brújula de un compañero no gira: se queda oscilando alrededor de la dirección de −30° y 150°, como en el modo monofásico; si la empuja con el dedo, sigue girando en cualquiera de los dos sentidos. Las bobinas miden 5,7 Ω, y en el modo de seis pasos del capítulo 11 la brújula giraba bien.

<details class="ej" markdown="1">
<summary>Solución</summary>

El síntoma es el de un monofásico al que le falla la fase auxiliar: el campo no gira, solo late en la dirección del principal, y el rotor (aquí, la aguja) gira hacia donde se le empuje. Es el condensador abierto del ventilador de techo, trasladado a la mesa. Como el modo de seis pasos funcionaba, el hardware de la fase c está bien; lo que falla es lo que este programa hace distinto: en los estados c+ y c−, la bobina c tiene que conducir. Mide con el osciloscopio la tensión de OUT3: si está siempre al aire, mira EN3 (PD7).

Lo más probable es un fallo en la tabla `auxiliar` (copiada con un 0 en lugar de ±1 en la columna de c, lo que deja c al aire) o en la máscara de EN (si `aplicar` no activase el bit de c). Con c al aire, los estados c+ y c− dejan a y b al mismo potencial, sin corriente: el campo es cero durante esos dos pasos y solo queda el principal, que late.

```python
for nombre, corrientes in (("a+ b-", (i_principal, -i_principal, 0.0)), ("c+ sin c", (0.0, 0.0, 0.0)),
                           ("a- b+", (-i_principal, i_principal, 0.0)), ("c- sin c", (0.0, 0.0, 0.0))):
    v = vector(*corrientes)
    print(f"{nombre:>8}: {abs(v):.3f} A a {math.degrees(cmath.phase(v)):6.1f}°")
```

```text
   a+ b-: 0.293 A a  -30.0°
c+ sin c: 0.000 A a    0.0°
   a- b+: 0.293 A a  150.0°
c- sin c: 0.000 A a    0.0°
```

El campo late entre −30° y 150° con pausas: monofásico puro. Corrige la tabla y comprueba con el osciloscopio que OUT3 conmuta en los estados auxiliares.
</details>

## Resumen

- Un campo pulsante son dos campos giratorios de media amplitud en sentidos opuestos; respecto al inverso, el deslizamiento es 2 − s. El par de un monofásico es la diferencia de dos pares: cero al arrancar, y del lado del sentido de giro una vez en marcha.
- Un trifásico que pierde una fase no arranca y, girando, da mucho menos par con más corriente: el motor de referencia con el ventilador pasa de 7,15 a 14 A y su par máximo cae al 42 %. Hace falta protección de pérdida de fase.
- Los monofásicos arrancan con un devanado auxiliar a 90° en el espacio y una corriente desfasada en el tiempo: fase partida, condensador de arranque, condensador permanente (PSC) o espira de sombra.
- La conexión Steinmetz hace funcionar un trifásico en triángulo con una red monofásica y un condensador: el motor de referencia, con 150 µF, da 26,8 N·m en su punto nominal, pero arranca con solo 1,7 N·m.
- Con s < 0, la máquina es un generador: el motor de referencia a 1552,5 rpm entrega 4,8 kW, pero absorbe 3 kvar de reactiva; se compensa con condensadores.
- Sin red, unos condensadores en bornes autoexcitan el generador si su recta corta la curva de vacío saturada; la frecuencia la fija la velocidad y la tensión cae con la carga.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un ventilador de techo con el condensador estropeado zumba y no arranca, pero arranca si lo empujas, y gira en el sentido en que lo empujaste? ¿Por qué no deberías dejarlo así?</summary>

Sin condensador, el devanado auxiliar no lleva corriente (o la lleva casi en fase con el principal) y el motor es monofásico puro: su campo late y equivale a dos campos giratorios iguales en sentidos opuestos. Con el rotor parado, los dos pares son iguales y se anulan. Al empujarlo, el campo que gira en el sentido del empujón ve un deslizamiento pequeño y da un par grande, y el otro ve un deslizamiento cercano a 2 y da poco: gana el del empujón. No conviene dejarlo así porque, aunque gire, lo hace con más corriente y menos par que con el condensador (como el trifásico sin una fase), el campo inverso calienta el rotor y, cada vez que se pare, volverá a quedarse zumbando con la corriente de arranque. El condensador de un PSC cuesta poco; se cambia por otro de la misma capacidad y tensión.
</details>

<details class="ej" markdown="1">
<summary>2. El motor de referencia mueve una carga de par constante de 20 N·m y pierde una fase. ¿Sigue girando? ¿Con qué corriente? ¿Y si la carga fuese de 40 N·m?</summary>

Hay que buscar el deslizamiento en el que el par con una fase abierta iguala la carga, en la zona estable (por debajo de s = 0,114, donde está el máximo):

```python
def con_fase_perdida(par_carga):
    if par_carga > t_max_1f:
        return None
    bajo, alto = 0.001, s_max_1f
    for _ in range(60):
        s = (bajo + alto) / 2
        if fase_perdida(s)[1] > par_carga:
            alto = s
        else:
            bajo = s
    return s, fase_perdida(s)[0]

s20, i20 = con_fase_perdida(20.0)
print(f"20 N·m: s = {s20:.3f}, {i20:.1f} A (con tres fases: {trifasico(0.025)[0]:.1f} A a s = 0,025)")  # => 20 N·m: s = 0.032, 10.9 A (con tres fases: 5.8 A a s = 0,025)
print(con_fase_perdida(40.0))  # => None
```

Con 20 N·m sigue girando, con s = 0,032 y 10,9 A, casi el doble de la corriente con tres fases (que daría esos 20 N·m con s ≈ 0,025 y unos 5,8 A). Con 40 N·m, por encima del par máximo con una fase (34,6 N·m), el motor se frena hasta pararse y se queda parado con 40 A: si no hay protección, se quema. Un relé térmico normal tarda en disparar con el doble de corriente; uno con detección de pérdida de fase dispara en segundos.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el programa de una minicentral hidráulica con un generador de inducción conectado a la red. Para «arrancar», el código cierra el contactor de red con la turbina parada y luego abre la compuerta. ¿Qué pasa? ¿Cuál sería la secuencia correcta?</summary>

Con la turbina parada, cerrar el contactor es un arranque directo del motor: el generador, conectado a la red, se comporta como motor con s = 1, pide la corriente de arranque (más de seis veces la nominal en el motor de referencia) y empieza a mover la turbina, gastando energía de la red y sometiendo el acoplamiento al par de arranque. Luego, al abrir la compuerta, la turbina lo lleva por encima del sincronismo y empieza a generar, pero el arranque ya ha cargado la red y la mecánica. La secuencia correcta: con el contactor abierto, abrir la compuerta y dejar que la turbina acelere el grupo hasta cerca de la velocidad de sincronismo (medida con un sensor de velocidad), y cerrar el contactor cuando el deslizamiento sea pequeño, idealmente ya ligeramente negativo. Así la conexión apenas produce corriente transitoria (solo la de magnetización) y la máquina empieza a generar de inmediato. Y, al desconectar, primero cerrar el agua y luego abrir el contactor, para que la turbina no se embale sin carga.
</details>
