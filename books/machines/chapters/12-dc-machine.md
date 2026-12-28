# La máquina de continua

El capítulo 9 de *Electrónica de potencia* trató el motor de continua desde fuera: una resistencia, una bobina y una fuerza contraelectromotriz E = k·ω, con k sacada de la hoja de datos del motor Pittman de referencia. Con eso se diseña un puente H y un lazo de velocidad, pero quedan preguntas abiertas que aparecen en cuanto sales de los motores de imanes pequeños: ¿de dónde sale k y por qué vale lo mismo como constante de par que como constante de tensión? ¿Qué pasa en una máquina cuyo campo no es de imanes sino de un devanado, como las de los trenes antiguos, las grúas o los motores universales de un taladro? ¿Por qué un motor serie no se puede arrancar en vacío? ¿Y cómo arranca un generador de continua sin nada que lo excite?

En este capítulo abrirás la máquina: el colector y el devanado del inducido, la fórmula de la tensión inducida, los cuatro tipos de excitación y sus curvas de par y velocidad, la **reacción de inducido**, el problema de la **conmutación** y el generador autoexcitado. Al final, en la mesa, harás trabajar el motor de referencia como generador con un ensayo de deceleración. La máquina de continua es además el modelo mental del resto del libro: el control vectorial (capítulos 24 y 25) consiste en conseguir que una máquina de alterna se comporte como esta.

## Por dentro: inductor, inducido y colector

Una máquina de continua tiene dos partes con nombres propios:

- El **inductor**, en el estátor: los polos que crean el campo. En las máquinas pequeñas son imanes; en las grandes, piezas polares de hierro con un **devanado de excitación** por el que circula una corriente continua I_f.
- El **inducido**, en el rotor: un cilindro de chapas con ranuras y un devanado cerrado sobre sí mismo, cuyas bobinas terminan en las **delgas** del **colector**, un anillo de segmentos de cobre aislados entre sí. Dos o más **escobillas** de grafito, fijas al estátor, rozan el colector y llevan la corriente al devanado.

El colector es un rectificador mecánico. Cada conductor del inducido, al girar, pasa alternativamente bajo un polo norte y un polo sur, así que la tensión que se induce en él es alterna. Las escobillas están colocadas de modo que, justo cuando un conductor cruza la **línea neutra** (el punto medio entre polos, donde el campo es nulo), su bobina cambia de lado del circuito. Entre las escobillas, los conductores que están bajo el polo norte siempre llevan la corriente en un sentido y los que están bajo el sur, en el otro. El resultado es lo que decía el capítulo 11 sobre el par: el campo del inducido queda **quieto en el espacio**, a 90° eléctricos del campo del inductor, por mucho que gire el rotor.

## De dónde sale k

Cada conductor activo, de longitud l, se mueve a la velocidad tangencial v = ω·r bajo una densidad de flujo B, y en él se induce e = B·l·v (capítulo 3). La densidad no es uniforme bajo el polo, pero lo que importa es su valor medio: si el flujo por polo es Φ y la superficie de un paso polar es 2π·r·l/(2p), la densidad media es B̄ = 2p·Φ/(2π·r·l). La tensión media por conductor sale entonces e = B̄·l·ω·r = p·Φ·ω/π.

El devanado tiene Z conductores activos repartidos en 2a **ramas en paralelo** entre las escobillas (a depende del tipo de devanado: a = 1 en un devanado ondulado; a = p en uno imbricado). Cada rama suma en serie Z/(2a) conductores, así que:

**E = (p·Z/(2π·a))·Φ·ω = K·Φ·ω**

La constante constructiva K = p·Z/(2π·a) solo depende de cómo está bobinado el rotor. Lo que el capítulo 9 de *Potencia* llamaba k es el producto **K·Φ**: con imanes, Φ es fijo y k es una constante de catálogo; con un devanado de excitación, Φ depende de I_f, y k pasa a ser una variable que se puede manejar.

El par sale de la fuerza sobre cada conductor, F = B·l·I_c, con I_c = I_a/(2a) la corriente de cada rama. Repitiendo la cuenta con F en lugar de e se llega a T = K·Φ·I_a, con la misma K. No es casualidad: la potencia que pasa de eléctrica a mecánica es E·I_a = K·Φ·ω·I_a = T·ω, y el balance obliga a que la constante sea la misma. Para el motor de referencia:

```python
import math

K_PITTMAN = 0.0218                   # V·s/rad = N·m/A, hoja del GM8224S026
R_PITTMAN = 4.33                     # ohmios

def rpm(w):
    return w * 60 / (2 * math.pi)

def constante(p, z, a, phi):
    """K·Φ de una máquina de p pares de polos, Z conductores, 2a ramas y flujo Φ por polo."""
    return p * z / (2 * math.pi * a) * phi

# Un ejemplo de juguete: ¿qué flujo por polo daría la k del Pittman con 2 polos y 300 conductores?
phi = K_PITTMAN / constante(1, 300, 1, 1.0)
print(f"{phi * 1e6:.0f} µWb por polo")  # => 457 µWb por polo
print(f"E a 5000 rpm: {K_PITTMAN * 5000 * 2 * math.pi / 60:.2f} V")  # => E a 5000 rpm: 11.41 V
```

La hoja del Pittman no da el número de conductores ni el de delgas, así que la primera cuenta solo dice el orden de magnitud: unos cientos de microwebers por polo, lo que cabe en un imán cerámico del tamaño de ese motor.

## Cuatro formas de excitar el campo

Cuando el campo es un devanado, la pregunta es de dónde sale su corriente. Hay cuatro respuestas clásicas:

![Cuatro esquemas eléctricos de una máquina de continua, en una cuadrícula de dos por dos. Independiente: el inducido, dibujado como un círculo con el rótulo A y su resistencia Ra, se alimenta con la tensión V; el devanado de excitación F, una bobina, tiene su propia fuente Vf. Derivación: el inducido y el devanado de excitación, con su resistencia Rf, están en paralelo con la misma fuente V. Serie: el devanado de excitación S, de pocas espiras de hilo grueso, está en serie con el inducido, y los dos con la fuente V. Compuesta: un devanado en derivación en paralelo con el inducido y otro en serie con el conjunto.](figures/12-excitation.svg "Independiente, derivación, serie y compuesta: de dónde sale la corriente del campo")

- **Independiente** (o separada): el campo tiene su propia fuente. Es la que más se parece a una máquina de imanes, con la ventaja de poder cambiar el flujo.
- **Derivación** (*shunt*): el campo, de muchas espiras de hilo fino, va en paralelo con el inducido. Con la tensión de alimentación fija, el flujo también lo es, y el comportamiento es casi el de la independiente.
- **Serie**: el campo, de pocas espiras de hilo grueso, va en serie con el inducido y lleva su misma corriente. El flujo crece con la carga.
- **Compuesta**: los dos devanados, uno en derivación y otro en serie, sumando sus fmm (compuesta aditiva) o restándolas.

La relación entre la corriente de excitación y el flujo no es lineal: el hierro se satura (capítulo 2). Lo que se mide es la **curva de vacío** o de magnetización: la tensión inducida E₀ en función de I_f, con la máquina girando a una velocidad fija y sin carga. Para las cuentas de este capítulo, una **máquina de ejemplo** de 220 V, 1500 rpm y unos 8 kW, con números típicos de ese tamaño (no es un catálogo): resistencia del inducido R_a = 0,5 Ω, devanado en derivación de R_f = 220 Ω y una curva de vacío a 1500 rpm aproximada con la fórmula de Frölich más un pequeño magnetismo remanente:

```python
W0 = 2 * math.pi * 1500 / 60         # rad/s de la curva de vacío
E_REM, A_F, B_F = 6.0, 300.0, 0.5    # remanente (V) y coeficientes de Frölich (V, A)
V_RED, R_A, R_F = 220.0, 0.5, 220.0

def e_vacio(i_f, n=1500):
    """Tensión en vacío (V) con excitación i_f (A) a n rpm: Frölich más remanente."""
    return (E_REM + A_F * i_f / (B_F + i_f)) * n / 1500

def k_phi(i_f):
    return e_vacio(i_f) / W0         # V·s/rad, igual a N·m/A

print(f"{e_vacio(1.0):.0f} V con 1 A; {e_vacio(2.0):.0f} V con 2 A")  # => 206 V con 1 A; 246 V con 2 A
print(f"K·Φ = {k_phi(1.0):.4f} V·s/rad")  # => K·Φ = 1.3114 V·s/rad
```

Doblar la excitación de 1 a 2 A solo sube la tensión un 19 %: por encima de 1 A el hierro ya está saturado.

## El motor en derivación y el motor serie

Con la tensión fija, las dos ecuaciones de siempre (V = E + R_a·I_a y T = K·Φ·I_a) dan la velocidad en función del par:

ω = V/(K·Φ) − R_a·T/(K·Φ)²

En **derivación** (o independiente), K·Φ es constante: una recta casi horizontal. La velocidad cae poco con la carga, solo lo que se lleva R_a:

```python
def derivacion(par, i_f=V_RED / R_F):
    k = k_phi(i_f)
    i_a = par / k
    return rpm((V_RED - R_A * i_a) / k), i_a

for par in (0.0, 26.2, 52.5):
    n, i_a = derivacion(par)
    print(f"{par:5.1f} N·m: {n:5.0f} rpm, {i_a:5.1f} A, {par * n * 2 * math.pi / 60 / 1000:.1f} kW")
```

```text
  0.0 N·m:  1602 rpm,   0.0 A, 0.0 kW
 26.2 N·m:  1529 rpm,  20.0 A, 4.2 kW
 52.5 N·m:  1456 rpm,  40.0 A, 8.0 kW
```

Un 9 % de caída de velocidad entre vacío y plena carga: es el motor de las máquinas herramienta y las cintas transportadoras de antes de los variadores.

En el **motor serie**, el devanado de campo lleva la corriente del inducido. Con 40 veces menos espiras que el de derivación, 40 A en serie dan la misma fmm que 1 A en derivación; su resistencia es R_s = 0,2 Ω:

```python
R_S, ESPIRAS = 0.2, 40               # devanado serie: 1/40 de las espiras del de derivación

def serie(i_a):
    k = k_phi(i_a / ESPIRAS)
    return rpm((V_RED - (R_A + R_S) * i_a) / k), k * i_a

for i_a in (10, 20, 40, 80):
    n, par = serie(i_a)
    print(f"{i_a:3d} A: {n:5.0f} rpm, {par:6.1f} N·m")
```

```text
 10 A:  3014 rpm,    6.7 N·m
 20 A:  1981 rpm,   19.9 N·m
 40 A:  1398 rpm,   52.5 N·m
 80 A:  1000 rpm,  125.3 N·m
```

Aquí la velocidad cambia muchísimo con la carga y el par crece casi con el cuadrado de la corriente (mientras el hierro no se sature, Φ ∝ I_a y T ∝ I_a²). Con el doble de corriente, 80 A, el par se multiplica por 2,4: un par de arranque enorme para una corriente razonable. Por eso el motor serie movió durante un siglo tranvías, trenes, grúas y motores de arranque de coche. Y por eso tiene un peligro que no tiene el de derivación: **en vacío se embala**. Con poca carga, poca corriente, poco flujo, y la velocidad tiene que subir mucho para que la fcem iguale la tensión. Con 10 A ya va al doble de su velocidad nominal; sin carga, solo el rozamiento y el magnetismo remanente lo frenan. Un motor serie se acopla siempre a su carga directamente, nunca con correas que puedan saltar.

![Gráfica de la velocidad, de 0 a 3200 rpm, frente al par, de 0 a 130 N·m, de la máquina de ejemplo. La recta azul del motor en derivación baja muy poco, de 1602 rpm en vacío a 1456 rpm con 52,5 N·m. La curva amarilla del motor serie es una hipérbola: 3014 rpm con 6,7 N·m, 1398 rpm con 52,5 N·m, donde cruza la del derivación, y 1000 rpm con 125 N·m. Una recta gris discontinua, la del derivación con la excitación reducida a la mitad (0,5 A), arranca en 2115 rpm y cae más deprisa. Una línea vertical discontinua marca el par nominal de 52,5 N·m.](figures/12-speed-torque.svg "Derivación: velocidad casi constante. Serie: mucho par a poca velocidad, y se embala en vacío")

!!! nota "El motor universal"
    Si inviertes la tensión de un motor serie, se invierten a la vez la corriente del inducido y la del campo, y el par conserva su signo. Un motor serie funciona, por tanto, con corriente alterna: es el **motor universal** de los taladros, las amoladoras, las aspiradoras y las batidoras. Con sus chapas laminadas para soportar el flujo alterno, gira a 20.000–30.000 rpm, da mucho par por kilo y se regula con un simple triac; a cambio, sus escobillas se gastan y hace ruido eléctrico. Tiene las mismas curvas que el serie, y su mismo vicio de embalarse en vacío (en las herramientas, lo frenan la reductora y el ventilador).

## Regular la velocidad: tensión y debilitamiento de campo

La ecuación de la velocidad en vacío, ω₀ = V/(K·Φ), da los dos mandos de una máquina de continua:

1. **La tensión del inducido.** Con el flujo nominal, bajar V baja la velocidad en proporción sin cambiar el par disponible (la corriente máxima es la misma): es la **zona de par constante**, lo que hace el PWM del capítulo 9 de *Potencia*.
2. **El flujo.** Por encima de la tensión nominal no se puede subir V, pero sí se puede **debilitar el campo**: con menos flujo, la máquina gira más deprisa con la misma tensión. A cambio, con la corriente del inducido limitada, el par máximo baja en proporción al flujo y la potencia máxima se queda constante: es la **zona de potencia constante**.

```python
for i_f in (1.0, 0.5, 0.25):
    print(f"I_f = {i_f:4.2f} A: {rpm(V_RED / k_phi(i_f)):5.0f} rpm en vacío, "
          f"{k_phi(i_f) * 40:4.1f} N·m con 40 A")
```

```text
I_f = 1.00 A:  1602 rpm en vacío, 52.5 N·m con 40 A
I_f = 0.50 A:  2115 rpm en vacío, 39.7 N·m con 40 A
I_f = 0.25 A:  3113 rpm en vacío, 27.0 N·m con 40 A
```

Estas dos zonas volverán con otro nombre en el control de los motores de alterna: el debilitamiento de campo de un PMSM (capítulo 24) es exactamente esto, con una corriente del eje d negativa en lugar de un reóstato de campo.

Y el caso extremo es un peligro real. Si el circuito de excitación de un motor en derivación se abre con la máquina en marcha (un cable suelto, un contacto quemado), el flujo cae al remanente:

```python
print(f"{rpm(V_RED / k_phi(0.0)):.0f} rpm en vacío solo con el remanente")  # => 55000 rpm en vacío solo con el remanente
```

En teoría, 55.000 rpm; en la práctica, la corriente del inducido se dispara al intentarlo (con tan poco flujo, para dar el par de la carga hace falta muchísima corriente) y, si la protección no actúa, el motor se embala hasta destruirse. Por eso los accionamientos de continua con excitación llevan un **relé de pérdida de campo** que corta el inducido si I_f cae por debajo de un umbral. Revisando un esquema o un firmware de un accionamiento de este tipo, es lo primero que hay que buscar.

## La reacción de inducido

Hasta aquí, el flujo dependía solo de la excitación. Pero la corriente del inducido también crea su propio campo, a 90° eléctricos del principal (en eso consiste la máquina). Ese campo **transversal** no suma ni resta flujo por polo en una máquina ideal: refuerza una mitad de cada polo y debilita la otra. Tiene dos efectos, y los dos empeoran con la carga:

- **Desplaza la línea neutra.** El punto donde el campo total se anula ya no está a mitad de camino entre polos, sino girado en el sentido de giro (en el generador) o en el contrario (en el motor). Las escobillas, que siguen en la neutra geométrica, conmutan bobinas que aún tienen tensión inducida: chispas.
- **Reduce el flujo si el hierro está saturado.** La mitad del polo que se refuerza no puede subir tanto como baja la otra mitad, porque se satura. La suma es menor que el flujo de vacío: es la **reacción de inducido desmagnetizante**, que hace caer la tensión de un generador con la carga más de lo que explica R_a.

Este cálculo lo pone en números con un modelo sencillo: bajo el polo, el campo principal vale 1 (en unidades de la densidad de vacío) y el del inducido crece linealmente de −0,5 a +0,5 de un extremo a otro del polo; el hierro limita la densidad con una curva de saturación suave:

```python
def saturar(b, b_sat=1.25):
    return b_sat * math.tanh(b / b_sat)

def flujo_polo(reaccion, puntos=1000):
    """Flujo bajo un polo (en unidades del de vacío) con una reacción transversal dada."""
    total = 0.0
    for k in range(puntos):
        x = -0.5 + (k + 0.5) / puntos         # posición bajo el polo, de -0,5 a 0,5
        total += saturar(1.0 + reaccion * 2 * x) / puntos
    return total / saturar(1.0)

print(f"{flujo_polo(0.5):.3f}")  # => 0.971
```

Con la reacción del ejemplo, el flujo baja casi un 3 % con respecto al de vacío, sin que haya cambiado la excitación. La figura enseña de dónde sale:

![Gráfica de la densidad de flujo en el entrehierro frente a la posición, de 0 a 360 grados eléctricos, para un polo norte entre 27 y 153 grados y un polo sur entre 207 y 333. En gris discontinuo, el campo principal en vacío: una meseta de valor 1 bajo cada polo y cero entre polos. En azul, el campo con carga: bajo cada polo es una rampa inclinada, más baja en un extremo y más alta en el otro, aplanada por la saturación en el extremo alto. Las líneas neutras geométricas, a 90 y 270 grados, están marcadas con líneas verticales; el campo con carga ya no cruza por cero en ellas, sino desplazado.](figures/12-armature-reaction.svg "El campo del inducido inclina la meseta bajo cada polo; la saturación recorta el lado alto y el flujo total baja")

Las máquinas medianas y grandes lo corrigen con dos devanados más, ambos en serie con el inducido para que su efecto siga a la carga: los **polos auxiliares** o **interpolos**, unos polos estrechos en las líneas neutras que anulan allí el campo del inducido (y ayudan a la conmutación, como verás ahora), y el **devanado de compensación**, alojado en ranuras de las propias piezas polares, que anula la reacción en toda la cara del polo. Las máquinas pequeñas de imanes, como el Pittman, no llevan ninguno: tienen poca corriente, entrehierros proporcionalmente grandes e imanes de baja permeabilidad, que se dejan atravesar mal por el campo transversal.

## La conmutación

Cada bobina del inducido lleva +I_a/(2a) mientras está en una rama y −I_a/(2a) en la siguiente. El cambio se produce durante el tiempo de conmutación t_c, el que tarda la delga en pasar bajo la escobilla, y en ese tiempo la bobina está cortocircuitada por la propia escobilla. Como la bobina tiene inductancia L, invertir su corriente exige una tensión, la **tensión de reactancia**:

e_r = L·Δi/t_c = L·2·(I_a/(2a))/t_c

Si nadie la compensa, la corriente no termina de invertirse cuando la delga abandona la escobilla, y el resto se va en un arco: las chispas del colector. Una cuenta de órdenes de magnitud con números de ejemplo (no de una máquina concreta):

```python
def tension_reactancia(l_bobina, i_a, ramas, d_colector, n, ancho_escobilla):
    v_periferica = math.pi * d_colector * n / 60          # m/s en la superficie del colector
    t_c = ancho_escobilla / v_periferica
    return l_bobina * 2 * (i_a / ramas) / t_c, t_c

e_r, t_c = tension_reactancia(20e-6, 40, 2, 0.10, 1500, 6e-3)
print(f"t_c = {t_c * 1e3:.2f} ms, e_r = {e_r:.2f} V")  # => t_c = 0.76 ms, e_r = 1.05 V
```

Un voltio parece poco, pero se aplica a un circuito de miliohmios a través del contacto de la escobilla. Las soluciones son tres: escobillas de grafito con una resistencia de contacto alta, que fuerzan la inversión de la corriente (**conmutación resistiva**); desplazar las escobillas para que la bobina, durante la conmutación, esté bajo un campo que induzca la tensión opuesta (solo vale para una carga y un sentido); o los **interpolos**, que crean ese campo exactamente donde hace falta, proporcional a I_a, para cualquier carga. La tensión de reactancia crece con la corriente y con la velocidad: la conmutación es lo que limita la velocidad y la sobrecarga de una máquina de continua, y la razón de que las escobillas sean su pieza más delicada.

## El generador de continua

Una máquina de continua girada por un motor externo es un generador, y en vacío da la tensión de su curva de magnetización. Con excitación **independiente**, la tensión en bornes con carga es V = E − R_a·I_a, algo menos por la reacción de inducido. Lo interesante es el generador **en derivación**: el que se excita con su propia tensión. ¿Cómo arranca, si para tener tensión necesita corriente de campo y para tener corriente de campo necesita tensión?

La respuesta es el **magnetismo remanente**. El hierro de los polos conserva algo de flujo de la última vez que funcionó (capítulo 2), y al girar la máquina induce una tensión pequeña, aquí 6 V. Esa tensión hace circular una corriente por el campo, que aumenta el flujo, que aumenta la tensión... El proceso se detiene donde la curva de vacío corta la **recta del campo**, E = (R_f + R_a)·I_f:

```python
def equilibrio(r_campo, n=1500):
    """Corriente de campo y tensión en vacío del generador en derivación, por bisección."""
    bajo, alto = 0.0, 5.0
    for _ in range(60):
        medio = (bajo + alto) / 2
        if e_vacio(medio, n) > r_campo * medio:
            bajo = medio
        else:
            alto = medio
    return medio, e_vacio(medio, n)

for r_campo in (220.5, 400.0, 700.0):
    i_f, e = equilibrio(r_campo)
    print(f"R = {r_campo:5.1f} Ω: I_f = {i_f:.3f} A, E = {e:5.1f} V")
```

```text
R = 220.5 Ω: I_f = 0.903 A, E = 199.1 V
R = 400.0 Ω: I_f = 0.291 A, E = 116.3 V
R = 700.0 Ω: I_f = 0.041 A, E =  28.8 V
```

Con 220 Ω, la tensión sube hasta 199 V. Con 700 Ω, se queda en 29 V, poco más que el remanente: la recta del campo es más empinada que el tramo inicial de la curva y el proceso no despega. El valor frontera es la **resistencia crítica**, la pendiente de la curva en el origen, A_F/B_F = 600 Ω a 1500 rpm. Como la curva es proporcional a la velocidad, también hay una **velocidad crítica** por debajo de la cual un campo dado no se excita: con 220,5 Ω, 1500 · 220,5/600 ≈ 550 rpm.

![Gráfica de la tensión en vacío, de 0 a 260 V, frente a la corriente de campo, de 0 a 1,6 A. La curva de vacío a 1500 rpm, en azul, sale de 6 V (el remanente), sube con una pendiente inicial de 600 Ω y se curva por la saturación hacia 240 V. Tres rectas desde el origen: la del campo de 220,5 Ω, en amarillo, corta la curva en 0,90 A y 199 V; la de 400 Ω, en gris, en 0,29 A y 116 V; y la de 700 Ω, en gris discontinuo, la corta casi enseguida, en 0,04 A y 29 V. Unos escalones finos entre la recta de 220,5 Ω y la curva, desde el remanente hasta el punto de corte, enseñan cómo sube la tensión.](figures/12-self-excitation.svg "La tensión sube por escalones entre la curva y la recta del campo hasta que se cortan")

El tiempo que tarda en subir lo fija la inductancia del campo, que en una máquina de este tamaño es de decenas de henrios. Con L_f = 50 H (un valor supuesto) y la ecuación del circuito de campo, L_f·di_f/dt = E(i_f) − (R_f + R_a)·i_f, integrada con el método de Euler a la vista:

```python
def cebado(r_campo, l_campo=50.0, dt=1e-3, t_final=10.0):
    """Tiempo en llegar al 90 % de la tensión final del generador en derivación."""
    _, e_final = equilibrio(r_campo)
    i_f, t = 0.0, 0.0
    while e_vacio(i_f) < 0.9 * e_final and t < t_final:
        i_f += dt * (e_vacio(i_f) - r_campo * i_f) / l_campo
        t += dt
    return t

print(f"{cebado(220.5):.2f} s hasta el 90 %")  # => 0.95 s hasta el 90 %
```

Casi un segundo: el arranque al principio es lento (la tensión remanente empuja poco) y se acelera cuando la curva se separa de la recta. Tres averías clásicas de un generador que «no se ceba» salen de esta sección: el campo conectado al revés (su fmm resta el remanente y lo destruye), la resistencia del campo por encima de la crítica (un reóstato mal ajustado o una conexión floja) y la pérdida del remanente (una máquina que lleva años parada o que se ha desmagnetizado; se «remagnetiza» con un pulso de una batería en el campo).

## Cuatro cuadrantes

Una máquina de continua es reversible sin cambiar nada: si la fcem es mayor que la tensión aplicada, la corriente se invierte, el par se opone al giro y la energía vuelve a la fuente. Con el signo de la velocidad y el del par, hay cuatro cuadrantes: motor hacia delante, freno hacia delante (generador), motor hacia atrás y freno hacia atrás. El puente H del capítulo 9 de *Potencia* trabaja en los cuatro; un troceador de un solo transistor, solo en el primero.

```python
def corriente(v, w, k=K_PITTMAN, r=R_PITTMAN):
    """Corriente del inducido en régimen: positiva si la máquina es motor."""
    return (v - k * w) / r

w_vacio = 521.0
for v in (12.0, 10.0, 0.0):
    i = corriente(v, w_vacio)
    papel = "motor" if i > 0 else "generador"
    print(f"V = {v:4.1f} V a 521 rad/s: {i * 1000:6.0f} mA, {papel}, {v * i + 0.0:6.2f} W de la fuente")
```

```text
V = 12.0 V a 521 rad/s:    148 mA, motor,   1.78 W de la fuente
V = 10.0 V a 521 rad/s:   -314 mA, generador,  -3.14 W de la fuente
V =  0.0 V a 521 rad/s:  -2623 mA, generador,   0.00 W de la fuente
```

Si bajas la tensión de 12 a 10 V con el motor girando a su velocidad de vacío, la corriente se invierte durante la frenada y la máquina devuelve 3 W a la fuente (que tiene que poder absorberlos: es el problema de la tensión del bus del capítulo 10 de *Potencia*). Con 0 V, el motor en cortocircuito, toda la potencia se quema en su propia resistencia: el frenado dinámico.

## En la mesa

Vas a hacer trabajar el motor de referencia como generador en un **ensayo de deceleración**, uno de los métodos clásicos para medir las pérdidas mecánicas de una máquina: se lleva a su velocidad, se desconecta y se mira cómo se frena. La tensión de sus bornes, mientras se para, es su propia fcem: un tacómetro gratis.

Monta el motor como en el capítulo 9 de *Potencia*, pero alimentado directamente desde la fuente de 12 V (límite de corriente en 1 A, súbelo a 3 A si no arranca) a través de un interruptor, y con el osciloscopio entre sus bornes, en disparo único por flanco de bajada a 11 V. Primero con los bornes al aire (solo la sonda del osciloscopio, 1 MΩ), después con una resistencia de 10 Ω y 2 W en paralelo con el motor, conectada solo cuando abres el interruptor (un conmutador de dos posiciones hace las dos cosas a la vez).

!!! nota "Seguridad"
    La tensión que genera el motor a 12 V de alimentación no pasa de unos 11,4 V: no hay riesgo eléctrico. El eje de salida de la reductora sí hace fuerza: sujeta el motor a la mesa con una brida y no toques la reductora mientras gira.

Simulado con el modelo del motor (el subcircuito del capítulo 9 de *Potencia*, sin cambiar nada):

```spice
* archivo: motor.inc
* Motor de continua de referencia (Pittman GM8224S026): bornes a y b, velocidad en w (1 V = 1 rad/s).
.subckt MOTOR a b w params: tl=0
R1 a x 4.33
L1 x y 2.34m
Vi y z 0
Be z b V=0.0218*v(w)
Bt 0 w I=0.0218*i(Vi) - (2.5m + {tl})*tanh(v(w)/2) - 1.4u*v(w)
Cj w 0 1.6u
.ends MOTOR
```

```spice
Ensayo de deceleracion del motor de referencia: en vacio y sobre 10 ohmios
.include motor.inc
RL a 0 1meg
X1 a 0 w MOTOR
.ic v(w)=521 v(a)=11.36
.control
tran 100u 600m uic
meas tran v0 find v(a) at=1m
meas tran v100 find v(a) at=100m
meas tran t_paro when v(w)=5 fall=1
print v0  $ => 11,31 V
print v100  $ => 7,14 V
print t_paro  $ => 289 ms
alter RL = 10
tran 100u 300m uic
meas tran v0r find v(a) at=1m
meas tran t_mitad when v(w)=260.5 fall=1
meas tran t_paro_r when v(w)=5 fall=1
print v0r  $ => 7,78 V
print t_mitad  $ => 26,8 ms
print t_paro_r  $ => 94,2 ms
.endc
.end
```

En vacío, la tensión arranca en 11,3 V (es k·ω, la velocidad de vacío en voltios) y cae casi en línea recta hasta cero en unos 290 ms: lo que frena al motor es sobre todo la fricción seca, un par constante, y un par constante da una deceleración constante. La pendiente inicial es la medida interesante:

```python
J_PITTMAN, T_F, B_V = 1.6e-6, 2.5e-3, 1.4e-6

dw_dt = -(T_F + B_V * w_vacio) / J_PITTMAN
print(f"{dw_dt:.0f} rad/s², {K_PITTMAN * dw_dt:.1f} mV por milisegundo")  # => -2018 rad/s², -44.0 mV por milisegundo
# Al revés: de la pendiente medida y la inercia de la hoja, el par de pérdidas.
pendiente = -44.0                    # V/s, leída en el osciloscopio
print(f"{-J_PITTMAN * pendiente / K_PITTMAN * 1e3:.2f} mN·m de pérdidas")  # => 3.23 mN·m de pérdidas
```

Con la inercia de la hoja y la pendiente de la tensión, sale el par de pérdidas mecánicas a esa velocidad: 3,2 mN·m en el modelo (2,5 de fricción seca más 0,73 de viscosa). El tuyo dará algo más, porque en el motorreductor real la reductora también roza y su inercia se suma a la del rotor.

Con la resistencia de 10 Ω, la tensión inicial baja a 7,8 V: la corriente, unos 0,78 A, circula por la resistencia interna de 4,33 Ω y por la carga, y el motor se frena con un par proporcional a la velocidad (frenado dinámico sobre una resistencia, que es como frenan los ascensores y los trenes cuando no pueden devolver la energía a la red). La velocidad cae a la mitad en 27 ms y el motor se para en 94 ms, tres veces antes que en vacío.

| Medida | Esperado (simulado) | Margen razonable |
|---|---|---|
| Tensión justo al abrir, en vacío | 11,3 V | de 10,5 a 11,8 V |
| Pendiente inicial de la tensión, en vacío | −44 mV/ms | de −30 a −90 mV/ms: la reductora roza y añade inercia |
| Tiempo hasta pararse, en vacío | 290 ms | de 120 a 400 ms |
| Tensión justo al abrir, con 10 Ω | 7,8 V | ±10 % |
| Tiempo hasta pararse, con 10 Ω | 94 ms | de 50 a 130 ms |

## Avería

Repites el ensayo con otro motor igual que llevaba años en un cajón. En marcha, a 12 V, la corriente que marca la fuente salta entre 0,1 y 0,4 A y el motor hace un ruido áspero. En el osciloscopio, la curva de deceleración en vacío ya no es una rampa limpia: tiene caídas bruscas a casi 0 V, de una fracción de milisegundo, repetidas de forma irregular, y cada vez que la tensión vuelve aparece un pico de unos voltios por encima de la rampa. Con el motor parado, el óhmetro entre los bornes marca unas veces 4,4 Ω y otras circuito abierto según la posición del eje.

<details class="ej" markdown="1">
<summary>Solución</summary>

Las caídas a cero dicen que, durante instantes, el circuito entre los bornes y el inducido se abre: la fcem sigue ahí (el rotor gira), pero los bornes dejan de verla. El óhmetro lo confirma con el motor parado: según la posición del eje, hay contacto o no. Es un fallo de **contacto entre escobillas y colector**: escobillas gastadas que ya no llegan a apretar contra el colector, o un colector sucio u oxidado tras años parado. Los picos al volver el contacto son la conmutación interrumpida: la bobina que estaba conduciendo corriente (en marcha) o la capacidad de la sonda (en el ensayo) ve un cambio brusco, y la inductancia del devanado responde con un pico de L·di/dt.

La reparación, en un motor con escobillas accesibles, es cambiarlas (y limpiar el colector con una goma de borrar de tinta o papel de lija muy fino, nunca de esmeril, que deja partículas conductoras entre las delgas); en un motor sellado como el Pittman, es sustituir el motor. Lo que no hay que hacer es «arreglarlo» subiendo la tensión para que arranque: el arco entre la escobilla y el colector come el cobre de las delgas y el motor acaba peor.
</details>

## Resumen

- El inductor crea el campo; el inducido, con su colector, hace que el campo del rotor se quede quieto a 90° del del estátor aunque el rotor gire.
- E = K·Φ·ω y T = K·Φ·I_a, con la misma constante constructiva K = p·Z/(2π·a). La k de un motor de imanes es K·Φ con Φ fijo.
- Excitaciones: independiente y en derivación (velocidad casi constante con la carga), serie (mucho par al arrancar, T ∝ I_a² sin saturación, se embala en vacío) y compuesta. El motor universal es un serie que funciona en alterna.
- La velocidad se regula con la tensión del inducido (par constante) y, por encima de la nominal, debilitando el campo (potencia constante). Perder el campo de un motor en derivación lo embala: hace falta un relé de pérdida de campo.
- La reacción de inducido desplaza la línea neutra y, con saturación, reduce el flujo; los interpolos y el devanado de compensación la anulan.
- La conmutación invierte la corriente de cada bobina en un tiempo corto; la tensión de reactancia L·Δi/t_c causa chispas si no la compensan los interpolos o la resistencia de contacto de las escobillas.
- Un generador en derivación se ceba gracias al magnetismo remanente, si la resistencia de su campo está por debajo de la crítica y gira por encima de la velocidad crítica.
- Un ensayo de deceleración, con la fcem como tacómetro, mide las pérdidas mecánicas de la máquina.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un motor serie de continua no se puede probar en vacío y un motor en derivación sí? Explícalo con las dos ecuaciones de la máquina.</summary>

En los dos, la velocidad es la que hace que la fcem iguale casi la tensión aplicada: ω ≈ V/(K·Φ). En el de derivación, Φ lo fija la corriente de campo, que depende de V y no de la carga: en vacío, ω₀ = V/(K·Φ) es un valor finito, solo un 10 % por encima de la velocidad nominal en la máquina de ejemplo. En el serie, Φ depende de la corriente del inducido, y en vacío la corriente es la mínima necesaria para vencer el rozamiento: el flujo es pequeñísimo y la velocidad que hace falta para que K·Φ·ω llegue a V es enorme. Con la máquina de ejemplo, 10 A (una carga de 6,7 N·m) ya dan 3014 rpm, el doble de la nominal; con menos carga, la velocidad sube hasta que la fuerza centrífuga destruye el bobinado del rotor o el colector.
</details>

<details class="ej" markdown="1">
<summary>2. Con la máquina de ejemplo en derivación, ¿qué corriente de campo hace falta para que gire a 1800 rpm en vacío? ¿Qué par máximo dará entonces con los 40 A nominales?</summary>

En vacío, K·Φ = V/ω = 220/(1800 · 2π/60) y hay que buscar el I_f que da ese K·Φ en la curva de vacío. Por bisección:

```python
objetivo = V_RED / (1800 * 2 * math.pi / 60)
bajo, alto = 0.0, 2.0
for _ in range(50):
    medio = (bajo + alto) / 2
    if k_phi(medio) > objetivo:
        alto = medio
    else:
        bajo = medio
print(f"I_f = {medio:.3f} A, K·Φ = {k_phi(medio):.3f}, par con 40 A: {k_phi(medio) * 40:.1f} N·m")  # => I_f = 0.723 A, K·Φ = 1.167, par con 40 A: 46.7 N·m
```

Unos 0,72 A, un 28 % menos que la excitación nominal, para un 12 % más de velocidad: la curva de vacío está saturada y hay que quitar mucha corriente para quitar poco flujo. Con el flujo reducido, el par con la corriente nominal baja a 46,7 N·m: la potencia en el eje se mantiene más o menos, que es lo que se espera del debilitamiento de campo.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el firmware de una carretilla eléctrica antigua con motor de continua de excitación independiente. Para ir más deprisa en llano, el código reduce la corriente de campo a la mitad «porque así el motor gira más rápido». Para subir rampas, la deja como estaba. ¿Es correcto? ¿Qué comprobación echarías de menos?</summary>

La idea es correcta: debilitar el campo sube la velocidad con la misma tensión de batería, a costa de reducir el par máximo por amperio (zona de potencia constante). En llano, con poco par, tiene sentido; en una rampa hace falta par y hay que volver al flujo nominal. Pero hay que comprobar tres cosas. La primera, la **corriente del inducido**: con medio flujo, el mismo par pide el doble de corriente; si la carretilla se encuentra una rampa con el campo debilitado, la corriente se dispara antes de que el código vuelva a subir el campo, así que el límite de corriente del inducido tiene que actuar siempre, con cualquier flujo. La segunda, la **pérdida de campo**: si la corriente de campo medida cae por debajo de un umbral (cable roto, fallo del troceador del campo), hay que cortar el inducido de inmediato, por el riesgo de embalamiento. La tercera, el **orden de los cambios**: al volver a subir el campo con la carretilla rápida, la fcem crece de golpe y puede superar la tensión de la batería; la máquina pasaría a frenar regenerando, con un pico de corriente. Hay que subir el campo con una rampa o bajar antes la tensión del inducido.
</details>
