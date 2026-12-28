# El alternador síncrono

Casi toda la energía eléctrica que llega a un enchufe ha salido de una máquina síncrona: el alternador de una central de ciclo combinado, de una nuclear, de un embalse. Las tres giran a una velocidad clavada a la frecuencia de la red, 50 Hz en Europa, y todas las de un mismo sistema giran en sincronía, como engranajes invisibles unidos por las líneas de alta tensión. Si una turbina empuja más, su alternador no acelera: adelanta un poco su rotor respecto a los demás y entrega más potencia. Si la excitación del rotor sube, la potencia activa no cambia, pero la máquina empieza a entregar reactiva a la red. Entender esas dos palancas, el par de la turbina y la corriente de campo, es entender cómo se opera una central.

Al terminar sabrás por qué la frecuencia fija la velocidad, cómo se modela el alternador con una fuerza electromotriz detrás de una reactancia, qué cuatro condiciones hay que cumplir para conectarlo a la red, de dónde sale la **curva potencia-ángulo** y su límite de estabilidad, cómo se dibujan las **curvas V** de la corriente frente a la excitación y por qué un cortocircuito en la red tiene que despejarse en unas décimas de segundo. Todo con un alternador de ejemplo de 500 MVA, solo en cálculo y simulación: nada de lo que sale aquí se monta. La práctica de mesa, al final, sincroniza a mano un generador de imanes de 7 V con el generador de funciones. Necesitas el campo giratorio (capítulo 11), los sistemas trifásicos (capítulo 4) y los fasores y la potencia en alterna de *Circuitos* (capítulos 21 y 24).

## La velocidad la fija la red

El estátor de un alternador es el mismo que el de un motor de inducción (capítulo 11): tres devanados repartidos a 120° que, recorridos por corrientes trifásicas, crean un campo que gira a la velocidad de sincronismo. El rotor lleva un electroimán, el **devanado de campo** (o de excitación), alimentado en continua, que crea `p` pares de polos. Cuando una turbina hace girar el rotor, ese campo barre los conductores del estátor e induce en ellos una tensión senoidal; cada par de polos que pasa es un ciclo eléctrico. De ahí la relación que lo gobierna todo:

```python
def velocidad_rpm(f, p):
    """Velocidad de sincronismo de una máquina de p pares de polos en una red de f hercios."""
    return 60 * f / p

for p in (1, 2, 20, 48):
    print(p, velocidad_rpm(50, p))
```

```text
1 3000.0
2 1500.0
20 150.0
48 62.5
```

Una turbina de vapor o de gas es eficiente girando muy deprisa, así que su alternador tiene un solo par de polos y gira a 3000 rpm en una red de 50 Hz (muchas centrales nucleares usan dos pares y 1500 rpm, porque sus turbinas de vapor saturado son enormes y más lentas). Una turbina hidráulica gira despacio, a la velocidad que le conviene al salto y al caudal, y su alternador necesita muchos pares de polos: con 20 pares, 150 rpm.

Esa diferencia de velocidad cambia la forma del rotor:

- **Rotor liso** (turboalternador): un cilindro macizo de acero forjado, largo y estrecho, con el devanado de campo metido en ranuras. A 3000 rpm, la fuerza centrífuga no deja que sobresalga nada. El entrehierro es uniforme y la reluctancia es la misma en todas direcciones.
- **Polos salientes** (hidroalternador): una rueda ancha y corta con los polos atornillados al contorno, cada uno con su bobina. El entrehierro es pequeño frente a los polos y grande entre ellos, así que la reluctancia depende de la dirección: aparece el par de reluctancia del capítulo 3.

La corriente continua del campo llega al rotor por dos **anillos rozantes** con escobillas, o sin escobillas: una pequeña máquina en el mismo eje, la **excitatriz**, genera alterna que unos diodos que giran con el rotor rectifican allí mismo. En cualquiera de los dos casos, un regulador automático de tensión (AVR, *automatic voltage regulator*) ajusta esa corriente de campo continuamente. Es la segunda palanca de la introducción.

## Una fuerza electromotriz detrás de una reactancia

Con el alternador en vacío, la tensión en sus bornes es la **fuerza electromotriz** `E` que induce el campo del rotor. Es proporcional a la velocidad (fija, la de sincronismo) y al flujo, que crece con la corriente de campo `If`: en línea recta mientras el hierro no se satura y cada vez menos después (capítulo 2). Esa curva `E(If)` a velocidad nominal es la **curva de vacío**, la característica de la máquina que se mide primero en un ensayo.

Cuando el estátor entrega corriente, esa corriente crea su propio campo giratorio, que gira a la misma velocidad que el rotor y se suma al suyo: es la **reacción de inducido**, la misma idea que en la máquina de continua (capítulo 12), pero aquí sin colector. El efecto de ese campo sobre la tensión de cada fase es el de una inductancia: una caída proporcional a la corriente y adelantada 90°. Se le suma la inductancia de dispersión del propio devanado, y las dos juntas forman la **reactancia síncrona** `Xs`. El circuito equivalente por fase, para el rotor liso y en régimen permanente, es una fuente `E` detrás de `Xs` y de la resistencia del devanado `Ra`, que en las máquinas grandes es tan pequeña frente a `Xs` que se desprecia:

```text
E = V + (Ra + j·Xs)·I   ≈   V + j·Xs·I
```

`V` es la tensión en bornes, la de la red. El ángulo entre `E` y `V` se llama **ángulo de carga** `δ`, y no es una abstracción: es el ángulo eléctrico que el rotor va adelantado respecto a donde estaría en vacío. Si la máquina tiene `p` pares de polos, el rotor está adelantado `δ/p` grados mecánicos.

![Diagrama fasorial de un alternador sobreexcitado que entrega potencia. El fasor V, de la tensión de la red, es horizontal, de longitud 1. El fasor I de la corriente está retrasado 31,8 grados respecto a V. Desde la punta de V sale la caída j·Xs·I, perpendicular a I y adelantada 90 grados, que termina en la punta del fasor E, de longitud 2,67 y adelantado un ángulo δ de 39,6 grados respecto a V. El ángulo φ entre V e I y el ángulo δ entre V y E están marcados con arcos.](figures/17-sync-phasor.svg "El alternador del ejemplo en su punto nominal: E adelanta a V el ángulo de carga δ")

### El alternador de ejemplo

Para los números del capítulo uso un **alternador de ejemplo**: 500 MVA, 20 kV entre fases, 50 Hz, un par de polos, factor de potencia nominal 0,85 y reactancia síncrona de 2,0 en **por unidad**. No es el catálogo de ninguna máquina: sus reactancias y su inercia son del orden de las de los ejemplos de los cursos de sistemas eléctricos (por ejemplo, el de las clases de T. Overbye en Texas A&M, con `Xd` = 2,1, `X'd` = 0,3 y una constante de inercia de 3 s sobre su base).

**Por unidad** quiere decir que cada magnitud se divide por una base: la potencia por los 500 MVA, la tensión por los 20 kV y la impedancia por la que resulta de esas dos, `U²/S`. Así, una reactancia de 2,0 por unidad significa lo mismo en una máquina de 5 MVA que en una de 500, y los números de máquinas muy distintas se pueden comparar. Volver a ohmios y amperios es multiplicar por la base:

```python
import cmath
import math

S_BASE, U_BASE = 500e6, 20e3            # VA y V entre fases
Z_BASE = U_BASE**2 / S_BASE              # ohmios
I_BASE = S_BASE / (math.sqrt(3) * U_BASE)
XS = 2.0                                 # por unidad

print(round(Z_BASE, 3), "ohmios de base;", round(XS * Z_BASE, 2), "ohmios de Xs")  # => 0.8 ohmios de base; 1.6 ohmios de Xs
print(round(I_BASE), "A de corriente nominal")  # => 14434 A de corriente nominal
```

Catorce mil amperios por fase: por eso los alternadores grandes se refrigeran con hidrógeno o con agua que circula por dentro de los conductores huecos del estátor, y por eso la tensión de generación (unas decenas de kilovoltios) se eleva enseguida, en el transformador de la central (capítulo 8), para transportar con menos corriente.

En el punto nominal la máquina entrega 0,85 por unidad de potencia activa con factor de potencia 0,85 inductivo, y su tensión en bornes es la nominal. La fuerza electromotriz y el ángulo de carga salen de sumar fasores:

```python
V = 1.0
P, FP = 0.85, 0.85
Q = P * math.tan(math.acos(FP))
I = complex(P, -Q) / V                   # S = V·I*, así que I = (P - jQ)/V con V real
E = V + 1j * XS * I
print(round(Q, 3), round(abs(I), 3))  # => 0.527 1.0
print(round(abs(E), 3), round(math.degrees(cmath.phase(E)), 1))  # => 2.666 39.6
```

`E` vale 2,67 por unidad: la tensión interna equivalente sería de 53 kV entre fases si el hierro no se saturase. No es una tensión que se pueda medir (en vacío, con esa corriente de campo, el hierro saturado daría bastante menos); es lo que el modelo lineal necesita para explicar la caída en `Xs`. Es la primera de las distinciones del libro entre modelo y máquina: el modelo de reactancia síncrona constante es bueno para entender y para operar cerca del punto nominal, y los estudios serios usan reactancias distintas en los ejes d y q, con saturación.

## La curva potencia-ángulo

¿Cuánta potencia activa entrega el alternador para un ángulo de carga dado? Con `Ra` despreciable, toda la potencia que cruza la reactancia es la que entrega `E` y la que recibe `V`. Proyectando el diagrama fasorial sale una expresión sencilla, por fase o en por unidad:

```text
P = E·V·sen δ / Xs          Q = (E·V·cos δ − V²) / Xs
```

La potencia es máxima con `δ = 90°`. Eso es el **límite de estabilidad estática**: si la turbina pide más que `E·V/Xs`, no hay ángulo que equilibre el par, el rotor sigue adelantándose y la máquina **pierde el sincronismo** (se «desengancha»), con oscilaciones violentas de corriente y de par hasta que las protecciones la desconectan. La única forma de subir ese techo sin cambiar la máquina es subir `E`, es decir, la excitación.

```python
def potencia(e, v, xs, delta_grados):
    return e * v * math.sin(math.radians(delta_grados)) / xs

e_nom = abs(E)
print(round(potencia(e_nom, V, XS, 39.6), 3))  # => 0.85
print(round(e_nom * V / XS, 3), "por unidad de potencia máxima")  # => 1.333 por unidad de potencia máxima
print(round(math.degrees(math.asin(0.85 * XS / (0.7 * e_nom))), 1), "grados con E al 70 %")  # => 65.6 grados con E al 70 %
```

Con la excitación nominal, el alternador trabaja a 39,6° y tiene un margen hasta los 90°. Si el regulador bajase `E` al 70 % para la misma potencia, el ángulo subiría a 65,6°: más cerca del borde. Por eso la protección de **mínima excitación** existe, y por eso un alternador que absorbe mucha reactiva (subexcitado) está más cerca de perder el sincronismo.

![Gráfica de la potencia activa en por unidad frente al ángulo de carga δ, de 0 a 180 grados. La curva del rotor liso es un seno de amplitud 1,33 con el máximo en 90 grados. Una línea horizontal en 0,85 por unidad, la potencia de la turbina, la corta en 39,6 grados, el punto de trabajo estable, y en 140,4 grados, un equilibrio inestable. Una segunda curva, la de polos salientes con Xq igual a 1,2 por unidad, es más alta y tiene su máximo antes de 90 grados, en 77 grados, porque suma el par de reluctancia.](figures/17-power-angle.svg "Potencia frente a ángulo de carga: el seno del rotor liso y la curva de polos salientes, con su máximo antes de 90°")

La curva tiene dos cortes con la potencia de la turbina. El de 39,6° es estable: si el rotor se adelanta un poco, la potencia eléctrica sube por encima de la mecánica y lo frena. El de 140,4° es inestable: un pequeño adelanto baja la potencia eléctrica, la turbina gana y el rotor se adelanta más.

En una máquina de **polos salientes**, la reactancia del eje d (el de los polos, entrehierro pequeño) es mayor que la del eje q (entre polos, entrehierro grande), y la potencia gana un término de **reluctancia** que no necesita excitación:

```text
P = E·V·sen δ / Xd + V²·(1/Xq − 1/Xd)·sen 2δ / 2
```

Ese término es el par de reluctancia del capítulo 3 visto desde la red, y es la idea con la que el capítulo 19 construirá un motor sin imanes ni excitación. Con `Xd` = 2,0 y `Xq` = 1,2 (valores de ejemplo, con la misma `E`), el máximo sube y se adelanta:

```python
def potencia_saliente(e, v, xd, xq, delta):
    return e * v * math.sin(delta) / xd + v**2 * (1 / xq - 1 / xd) * math.sin(2 * delta) / 2

angulos = [math.radians(g / 10) for g in range(0, 1801)]
pmax, dmax = max((potencia_saliente(e_nom, V, 2.0, 1.2, d), d) for d in angulos)
print(round(pmax, 3), round(math.degrees(dmax), 1))  # => 1.372 77.0
```

1,372 por unidad a 77° en vez de 1,333 a 90°: el término de reluctancia aporta poco en el máximo, pero adelanta el punto de pérdida del sincronismo, y en una máquina con poca excitación pesa mucho más.

### La comprobación en ngspice

Los fasores se pueden comprobar con un análisis de alterna en ngspice: una fuente de 30,78 kV a 39,6° (la `E` por fase del punto nominal, 2,666 × 20 kV / √3) que alimenta, a través de la reactancia síncrona de 1,6 Ω (5,093 mH a 50 Hz), una fuente de 11,547 kV a 0° que hace de **red infinita**: una red tan grande que su tensión y su frecuencia no cambian hagas lo que hagas en ella.

```spice
Alternador de ejemplo contra una red infinita, por fase
Vg e 0 ac 30780 39.6
Ls e v 5.093m
Vr v 0 ac 11547 0
.control
ac lin 1 50 50
* i(Vr) entra por el borne positivo de la red: es la corriente que entrega el alternador.
let s = v(v) * conj(i(Vr))
let p = 3 * real(s) / 1e6
let q = 3 * imag(s) / 1e6
let imod = mag(i(Vr))
print p  $ => 424,8
print q  $ => 263,5
print imod  $ => 14430 ±0,5 %
.endc
.end
```

425 MW y 263 Mvar: 0,85 y 0,527 por unidad de 500 MVA, con la corriente nominal de 14,4 kA. El modelo de la red infinita es el que usaré el resto del capítulo; la realidad es una red finita con muchas máquinas, y por eso su frecuencia sí se mueve un poco, como se verá al final.

## Conectar el alternador a la red

Un alternador que arranca gira en vacío, con su interruptor abierto. Para cerrarlo sin un golpe de corriente, la tensión de sus bornes tiene que ser, en el instante de cerrar, **la misma** que la de la red en cada fase. Eso son cuatro condiciones:

1. **La misma secuencia de fases** (A, B, C en el mismo orden). Se comprueba una vez, al poner la central en servicio, con un indicador de secuencia; una secuencia invertida es un cortocircuito trifásico que gira.
2. **La misma tensión**: la ajusta la excitación.
3. **La misma frecuencia**: la ajusta la turbina (su regulador de velocidad). En la práctica se deja el alternador un poco más rápido que la red, para que en cuanto cierre entregue algo de potencia en vez de absorberla y funcionar como motor.
4. **La misma fase**: con una diferencia de frecuencia pequeña, la fase de la máquina resbala lentamente respecto a la de la red. Hay que cerrar cuando pasan juntas.

El instrumento clásico es el **sincronoscopio**: una aguja que gira tanto más deprisa cuanto mayor es la diferencia de frecuencia, en un sentido si la máquina va rápida y en el otro si va lenta, y que marca las doce cuando las fases coinciden. El método aún más antiguo usa tres lámparas entre las fases de la máquina y las de la red: brillan con la diferencia de tensión y se apagan a la vez cuando las fases coinciden. Hoy lo hace un relé de sincronismo que mide las tres diferencias y da la orden de cierre adelantándose el tiempo que tarda el interruptor en cerrar sus contactos.

¿Qué pasa si se cierra mal? En el primer instante, la máquina se comporta con su **reactancia transitoria** `X'd`, mucho menor que `Xs`, porque el flujo del rotor no puede cambiar de golpe. Con los 0,3 por unidad del ejemplo y 0,2 más del transformador y la línea, un error de fase de solo 10° da una corriente y un tirón de par apreciables:

```python
X_TRANS = 0.3 + 0.2                       # X'd del alternador más transformador y línea

def golpe(error_grados):
    dv = 2 * math.sin(math.radians(error_grados) / 2)     # |1∠θ − 1∠0|
    i = dv / X_TRANS
    p = math.sin(math.radians(error_grados)) / X_TRANS  # potencia instantánea, por unidad
    return round(i, 3), round(p, 3)

print(golpe(10))  # => (0.349, 0.347)
print(golpe(120))  # => (3.464, 1.732)
```

Diez grados de error son un 35 % de la corriente nominal y un tirón de un tercio de la potencia nominal, de golpe, sobre el eje y el acoplamiento de una turbina de cientos de toneladas. Cerrar con 120° (por ejemplo, con la secuencia de fases mal en una de las conexiones) son 3,5 veces la corriente nominal y un par que puede dañar el eje y los devanados.

## La reactiva y las curvas V

Una vez conectado, el alternador tiene dos mandos independientes, y conviene ver qué hace cada uno:

- **Par de la turbina** (más vapor, más agua): sube la potencia activa. El rotor se adelanta, `δ` crece y `E·sen δ` sube. La frecuencia no cambia, porque la impone la red.
- **Corriente de campo**: sube `E` sin cambiar la potencia (la turbina no ha cambiado su par). Para que `E·sen δ` siga igual, `δ` baja; y la proyección `E·cos δ` crece, así que crece la **reactiva** entregada.

Con la excitación alta, la máquina está **sobreexcitada**: entrega reactiva a la red, como un condensador visto desde ella, y sostiene la tensión. Con la excitación baja está **subexcitada**: absorbe reactiva, como una bobina. Entre las dos hay una excitación que da factor de potencia 1 y la corriente mínima para esa potencia. Si se dibuja el módulo de la corriente del estátor frente a la corriente de campo, con la potencia activa fija, sale una curva con forma de V: las **curvas V** de la máquina síncrona.

```python
def corriente(e, p, v=V, xs=XS):
    """Módulo de la corriente para una E y una P dadas; None si no hay equilibrio (δ > 90°)."""
    s = p * xs / (e * v)
    if s > 1:
        return None
    delta = math.asin(s)
    return abs((e * cmath.exp(1j * delta) - v) / (1j * xs))

for e in (1.0, 1.5, math.hypot(1, 0.85 * XS), 2.666, 3.0):
    i85 = corriente(e, 0.85)
    print(round(e, 3), round(corriente(e, 0.0), 3), "sin equilibrio" if i85 is None else round(i85, 3))
```

```text
1.0 0.0 sin equilibrio
1.5 0.25 sin equilibrio
1.972 0.486 0.85
2.666 0.833 1.0
3.0 1.0 1.124
```

Con potencia nula (P = 0), la corriente es puramente reactiva y vale `|E − V|/Xs`: cero cuando `E = V`, creciendo hacia los dos lados. Con P = 0,85, por debajo de `E = P·Xs/V` = 1,7 no hay ningún ángulo que equilibre la turbina; el mínimo de la corriente es 0,85, la corriente puramente activa, con `E = √(V² + (P·Xs)²)` = 1,97. Con la excitación nominal (2,67) la corriente vuelve a ser la nominal, porque además de la potencia activa la máquina entrega los 0,527 de reactiva.

![Curvas V del alternador de ejemplo: módulo de la corriente del estátor en por unidad frente a la fuerza electromotriz E en por unidad, proporcional a la corriente de campo si no hay saturación. Hay tres curvas, para potencias activas de 0, 0,5 y 0,85 por unidad, cada una con forma de V con el mínimo más alto cuanto mayor es la potencia. Los mínimos, con factor de potencia 1, están unidos por una línea discontinua; a su izquierda la máquina está subexcitada y absorbe reactiva, a su derecha está sobreexcitada y la entrega. Las curvas de 0,5 y 0,85 empiezan en un límite de estabilidad, a la izquierda, donde δ llega a 90 grados.](figures/17-v-curves.svg "Curvas V: la misma potencia activa con distinta excitación; el mínimo de cada V es el factor de potencia 1")

Las curvas de potencia no nula no llegan hasta `E = 0`: empiezan en `E = P·Xs/V`, donde el ángulo de carga llega a 90°. Es el límite de estabilidad de antes, visto desde aquí.

### Por qué la reactiva importa

En una red, la tensión de cada nudo depende sobre todo del balance de reactiva: las líneas largas y los motores de inducción consumen reactiva (capítulo 13) y hunden la tensión; los cables subterráneos y las líneas poco cargadas la generan y la suben. Los alternadores síncronos, ajustando su excitación, son los que la mantienen en su sitio: el operador del sistema les pide que entreguen o absorban reactiva según la tensión de su nudo. Antes de los inversores de las renovables (capítulo 21), no había otra cosa que lo hiciera con esa rapidez y esa potencia; incluso hay **compensadores síncronos**, máquinas síncronas sin turbina que giran en vacío conectadas a la red solo para regular reactiva (y aportar inercia).

Los límites de lo que puede entregar una máquina se dibujan en su **diagrama de capacidad** (P en un eje y Q en el otro): un círculo de corriente del estátor (el calentamiento del devanado del estátor, 1 por unidad), un arco de corriente de campo máxima (el calentamiento del rotor; con el ejemplo, centro en `−V²/Xs` = −0,5 y radio `E_max·V/Xs`), el límite de la turbina y, del lado subexcitado, el límite de estabilidad y el de calentamiento de los extremos del estátor. El punto nominal de un alternador es la esquina en la que el círculo del estátor y el arco del rotor se cruzan:

```python
s_nom = complex(P, Q)
centro = complex(0, -V**2 / XS)
print(round(abs(s_nom), 3), round(abs(s_nom - centro), 3), round(e_nom * V / XS, 3))  # => 1.0 1.333 1.333
```

El punto (0,85; 0,527) está a 1 por unidad del origen (en el círculo del estátor) y a 1,333 del centro del arco del rotor, que es justo su radio con la excitación nominal.

## Cuando algo se mueve deprisa: la ecuación de oscilación

Hasta aquí todo era régimen permanente. Pero el rotor es una masa enorme que gira, y si la potencia eléctrica y la mecánica dejan de ser iguales, el rotor acelera o frena. Escrito con el ángulo de carga y en por unidad, es la **ecuación de oscilación** (*swing equation*):

```text
(2H / ωs) · d²δ/dt² = Pm − Pe
```

`H` es la **constante de inercia**: la energía cinética del rotor a la velocidad nominal dividida por la potencia nominal, en segundos. Dice cuántos segundos podría la máquina entregar su potencia nominal solo con la energía de su rotor (unos pocos segundos en las máquinas grandes: 3 s en el ejemplo). `ωs` es la velocidad eléctrica de sincronismo, 2π·50 rad/s.

Para los fenómenos rápidos (décimas de segundo a un par de segundos), el modelo de régimen permanente ya no sirve: se usa el **modelo clásico**, con una fuerza electromotriz `E'` constante detrás de la reactancia transitoria. Con los 0,5 por unidad de `X'd` más la red, en el punto nominal:

```python
H, WS = 3.0, 2 * math.pi * 50
Xt = 0.5
E1 = V + 1j * Xt * I
e1, d0 = abs(E1), cmath.phase(E1)
pmax_t = e1 * V / Xt
print(round(e1, 3), round(math.degrees(d0), 1), round(pmax_t, 3))  # => 1.333 18.6 2.666
ks = pmax_t * math.cos(d0)                # dPe/dδ en el punto de trabajo
fn = math.sqrt(WS * ks / (2 * H)) / (2 * math.pi)
print(round(fn, 2), "Hz")  # => 1.83 Hz
```

Linealizando alrededor del punto de trabajo, la ecuación es la de una masa y un muelle (capítulo 9 de *Señales y control*): el rotor oscila a 1,8 Hz alrededor de su ángulo de equilibrio. Esas oscilaciones electromecánicas de 1 a 2 Hz se ven en cualquier registro de una central después de una maniobra, y en una red grande hay además modos más lentos, de décimas de hercio, en los que zonas enteras oscilan unas contra otras. Los amortiguan los devanados amortiguadores del rotor (una jaula como la del motor de inducción, que solo trabaja cuando el rotor se sale del sincronismo) y, sobre todo, los **estabilizadores de potencia** (PSS) que añaden una señal al regulador de tensión.

### El tiempo crítico de despeje

El caso peor es un cortocircuito trifásico cerca de la central: la tensión cae a cero, la potencia eléctrica también, y toda la potencia de la turbina acelera el rotor. Cuando las protecciones despejan la falta, la potencia eléctrica vuelve, pero el ángulo ya ha crecido. Si ha crecido demasiado, el rotor no se recupera. El **criterio de las áreas iguales** dice cuánto: la energía ganada durante la falta (el área entre `Pm` y `Pe = 0` hasta el ángulo de despeje) tiene que poder devolverse antes del equilibrio inestable de `180° − δ0`. Si la red queda igual después de la falta:

```python
dmax = math.pi - d0
cos_dc = (P / pmax_t) * (dmax - d0) + math.cos(dmax)
dc = math.acos(cos_dc)
tc = math.sqrt(4 * H * (dc - d0) / (WS * P))   # durante la falta, δ crece como una parábola
print(round(math.degrees(dc), 1), "grados;", round(tc * 1000), "ms")  # => 98.8 grados; 251 ms
```

Doscientos cincuenta milisegundos. Una simulación de la ecuación de oscilación con Runge-Kutta de cuarto orden (el método del capítulo 9 de *Señales y control*) lo confirma: despejando a 240 ms, el ángulo oscila y vuelve; despejando a 260 ms, se dispara.

```python
def oscilacion(t_despeje, t_final=2.0, dt=1e-4):
    """Ángulo máximo (grados) tras un cortocircuito despejado en t_despeje; sin amortiguamiento."""
    delta, w = d0, 0.0                    # ángulo (rad) y velocidad relativa (rad/s eléctricos)
    def f(t, d, w):
        pe = 0.0 if t < t_despeje else pmax_t * math.sin(d)
        return w, WS / (2 * H) * (P - pe)
    t, peor = 0.0, delta
    while t < t_final and delta < math.pi:
        k1 = f(t, delta, w)
        k2 = f(t + dt / 2, delta + dt / 2 * k1[0], w + dt / 2 * k1[1])
        k3 = f(t + dt / 2, delta + dt / 2 * k2[0], w + dt / 2 * k2[1])
        k4 = f(t + dt, delta + dt * k3[0], w + dt * k3[1])
        delta += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        w += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        t += dt
        peor = max(peor, delta)
    return round(math.degrees(peor))

print(oscilacion(0.240), oscilacion(0.260))  # => 132 180
```

Con 240 ms el ángulo llega a 132°, por encima de los 90° de la curva estática pero por debajo de los 161° del equilibrio inestable, y vuelve. Con 260 ms pasa de 180° y el alternador pierde el sincronismo. Por eso las protecciones de las líneas de alta tensión despejan las faltas en unas décimas de segundo o menos, y por eso la estabilidad transitoria es un tema central en el diseño de cualquier red: es un tiempo que no da margen para la duda.

## La frecuencia de la red

Una red real no es infinita: es la suma de todos los alternadores conectados, que giran todos a la misma frecuencia eléctrica. Si en un instante se consume más potencia de la que entregan las turbinas, la diferencia sale de la energía cinética de todos los rotores a la vez, y la frecuencia baja. Con la ecuación de oscilación de todo el sistema (`H` del conjunto, sobre su potencia total), la pendiente inicial es:

```python
def rocof(desequilibrio_pu, h_sistema, f0=50.0):
    """Derivada inicial de la frecuencia (Hz/s) tras perder una fracción de la generación."""
    return -desequilibrio_pu * f0 / (2 * h_sistema)

print(rocof(0.03, 5.0), rocof(0.03, 2.0))  # => -0.15 -0.375
```

Perder el 3 % de la generación en un sistema con una inercia media de 5 s hace caer la frecuencia a 0,15 Hz por segundo al principio; con 2 s, a 0,375 Hz/s. Esa derivada (el **RoCoF**, *rate of change of frequency*) es la que miran los operadores: los parques eólicos y solares se conectan con inversores, no tienen rotores síncronos que aporten esa energía instantánea, y a medida que sustituyen a las centrales clásicas la inercia del sistema baja. Por eso hay inversores que emulan inercia y por eso vuelven los compensadores síncronos.

Después de esos primeros segundos, el **regulador de velocidad** de cada turbina reacciona con un **estatismo**: abre la admisión en proporción a la caída de frecuencia. Con un estatismo del 5 % (un valor de ejemplo), una caída del 5 % de la frecuencia llevaría la turbina del 0 al 100 % de su potencia. Como todas tienen estatismo, se reparten el desequilibrio en proporción a su tamaño sin comunicarse entre ellas, y la frecuencia se queda un poco por debajo de 50 Hz hasta que un control más lento, centralizado, la devuelve a su sitio. Es un control proporcional (capítulo 20 de *Señales y control*) repartido por todo un continente.

## En la mesa

No hay alternador de central en una mesa, pero la sincronización sí se puede practicar: vas a hacer girar un motor brushless de dron como generador y lo vas a «sincronizar» con el generador de funciones, mirando la figura de Lissajous en el osciloscopio, igual que el operador de una central mira el sincronoscopio. El montaje mecánico es el del proyecto del capítulo 20 (léete su apartado «Lo que necesitas» y su nota de seguridad antes de empezar): un motor de continua Mabuchi **RS-385PH-2465** alimentado por la fuente de laboratorio hace girar, con un acoplamiento flexible, un **T-Motor MN2212 V2.0 de 920 Kv** (9 ranuras y 12 polos: `p` = 6). El brushless está **en vacío**: sus tres cables, sueltos y aislados, salvo dos que van al osciloscopio.

Antes de girar, calcula lo que vas a ver. La constante de un motor de aeromodelismo, Kv, son rpm por voltio; su inversa en el SI, `60/(2π·Kv)`, es la tensión de pico entre fases por radián por segundo (capítulo 25 de *Electrónica de potencia*). Para una frecuencia eléctrica de 600 Hz:

```python
KV, P_PARES = 920, 6
f_e = 600.0
n = 60 * f_e / P_PARES
ke = 60 / (2 * math.pi * KV)                  # V de pico entre fases por rad/s
v_pico = ke * n * 2 * math.pi / 60
print(n, "rpm;", round(v_pico, 2), "V de pico entre fases")  # => 6000.0 rpm; 6.52 V de pico entre fases
```

Y la tensión de la fuente que hace falta para llegar a esas rpm, con el modelo del motor de continua que saca el capítulo 20 de la hoja de Mabuchi (2,36 Ω y 13,9 mV·s/rad) y el par de arrastre del brushless en vacío que estima a partir de su corriente en vacío (5,2 mN·m):

```python
R_DC, K_DC, I0_DC = 12 / 5.08, 0.013902, 0.15
t_arrastre = 0.5 * ke                           # 0,5 A en vacío por la constante de par
i_dc = I0_DC + t_arrastre / K_DC
v_fuente = K_DC * n * 2 * math.pi / 60 + R_DC * i_dc
print(round(i_dc, 2), "A;", round(v_fuente, 1), "V")  # => 0.52 A; 10.0 V
```

1. Con la fuente apagada, conecta la sonda ×10 del canal 1 entre dos fases del brushless (A y B) y la salida del generador de funciones al canal 2. Generador: senoidal de 600 Hz y 13 V de pico a pico si los da en circuito abierto (si no, el máximo que dé; la figura solo será más estrecha).
2. Pon el osciloscopio en modo XY. Sube la fuente despacio, con el límite de corriente a 1 A, hasta unos 10 V.
3. La figura es una elipse que gira, se aplana en una recta, se abre y vuelve a girar. Cada vuelta completa es un ciclo de diferencia: si da dos vueltas por segundo, las frecuencias se diferencian en 2 Hz. Ajusta la fuente en décimas de voltio hasta que gire muy despacio. La frecuencia del brushless es ahora 600 Hz y su velocidad, 6000 rpm, sin tacómetro.
4. Cuando la elipse se cierra en una **recta inclinada hacia la derecha**, las dos tensiones están en fase: es el instante en que el operador cerraría el interruptor. Una recta hacia la izquierda es la oposición de fase, el peor instante.
5. Compara la amplitud: el canal 1 debería dar unos 6,5 V de pico; si la recta no está a 45°, las amplitudes no son iguales (la segunda condición de sincronismo), y la corriges con la ganancia del generador, como la excitación de un alternador.

Con los imanes no hay excitación que ajustar: la tensión del brushless solo depende de la velocidad. Es la limitación que el capítulo 18 explica y la razón por la que un generador de imanes no puede regular su reactiva sin un convertidor.

## Avería

Haces la práctica con el generador de funciones a 1200 Hz, porque calculaste la frecuencia con 12 pares de polos. Subes la fuente a 10 V, como decía el cálculo, y en vez de una elipse ves un **ocho** tumbado que se deforma lentamente; por mucho que ajustes la fuente entre 9 y 11 V, nunca se convierte en una recta. El multímetro en alterna entre A y B da unos 4,6 V eficaces.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Un ocho en una figura de Lissajous es una relación de frecuencias de 2 a 1: una señal hace dos ciclos mientras la otra hace uno. Los 4,6 V eficaces son los 6,5 V de pico divididos por √2: el brushless está girando a las 6000 rpm previstas y da sus 600 Hz. El generador de funciones, a 1200 Hz, va justo al doble.

El error está en el cálculo: «12P» en la referencia del motor son 12 **polos**, que son 6 **pares** de polos. Con `p` = 12, la frecuencia esperada a 6000 rpm sería 1200 Hz, y para llegar a ella el motor tendría que girar a 12.000 rpm, más de lo que el RS-385 da a 12 V en vacío (8000 rpm). Con el generador a 600 Hz, la recta aparece. Es la misma confusión que hace que un variador mal configurado (capítulo 22) calcule una velocidad doble o mitad de la real: el número de polos de una placa de características es el total, no el de pares.
</details>

## Resumen

- El alternador síncrono gira a `n = 60·f/p`: 3000 rpm con un par de polos en un turboalternador, decenas o cientos de rpm con muchos polos en un hidroalternador de polos salientes.
- En régimen permanente se modela por fase como una fuerza electromotriz `E`, proporcional a la corriente de campo y a la velocidad, detrás de la reactancia síncrona `Xs` (reacción de inducido más dispersión). El ángulo de carga `δ` entre `E` y `V` es el adelanto eléctrico del rotor.
- Para conectarlo a la red hacen falta la misma secuencia, tensión, frecuencia y fase. Cerrar con error da un golpe de corriente y de par limitado solo por la reactancia transitoria.
- `P = E·V·sen δ / Xs`: el máximo, con 90°, es el límite de estabilidad estática. Los polos salientes suman un término de reluctancia en `sen 2δ`.
- El par de la turbina mueve la potencia activa; la corriente de campo mueve la reactiva. Sobreexcitado entrega reactiva y sostiene la tensión; subexcitado la absorbe y se acerca al límite de estabilidad. Las curvas V lo resumen.
- La ecuación de oscilación con la constante de inercia `H` da oscilaciones de 1 a 2 Hz y un tiempo crítico de despeje de faltas de unas décimas de segundo (251 ms en el ejemplo).
- La frecuencia de la red cae al principio según la inercia de todos los rotores (RoCoF) y después según el estatismo de los reguladores de velocidad.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un alternador de rotor liso conectado a una red infinita entrega 0,6 por unidad de potencia activa. Sin tocar la turbina, el regulador de tensión sube la corriente de campo un 20 %. ¿Qué pasa con la potencia activa, el ángulo de carga y la reactiva? Usa el alternador de ejemplo partiendo de E = 2,0.</summary>

La potencia activa no cambia: la impone el par de la turbina, que no se ha tocado. Para que `E·sen δ` siga igual con más `E`, el ángulo baja; y como `E·cos δ` sube, la reactiva entregada crece:

```python
def punto(e, p=0.6, v=1.0, xs=2.0):
    d = math.asin(p * xs / (e * v))
    q = (e * v * math.cos(d) - v**2) / xs
    return round(math.degrees(d), 1), round(q, 3)

print(punto(2.0), punto(2.4))  # => (36.9, 0.3) (30.0, 0.539)
```

El ángulo baja de 36,9° a 30° (más margen de estabilidad) y la reactiva entregada sube de 0,30 a 0,54 por unidad. Es lo que hace un regulador de tensión cuando la red pide sostener la tensión: subir la excitación entrega reactiva sin tocar la potencia, y de paso aleja la máquina del límite de estabilidad.
</details>

<details class="ej" markdown="1">
<summary>2. ¿Cuántos pares de polos necesita el alternador de una central hidráulica cuya turbina gira a 214,3 rpm en una red de 50 Hz? ¿Y si la red fuera de 60 Hz, a qué velocidad tendría que girar la misma máquina?</summary>

La frecuencia es `f = p·n/60`, así que `p = 60·f/n`, que tiene que salir entero (el número de polos lo es):

```python
p = round(60 * 50 / 214.3)
print(p, round(60 * 50 / p, 1), round(60 * 60 / p, 1))  # => 14 214.3 257.1
```

Catorce pares (28 polos). Con 60 Hz, la misma máquina tendría que girar a 257,1 rpm, un 20 % más deprisa, y la turbina no está diseñada para eso: por eso las máquinas de una red de 50 Hz y las de una de 60 Hz no son intercambiables, y por eso la velocidad de una turbina hidráulica se elige entre las que dan un número entero de pares de polos para la frecuencia de su red.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone, para el sistema de control de una pequeña central hidráulica con alternador síncrono, cerrar el interruptor de acoplamiento en cuanto la tensión eficaz de la máquina y la de la red coincidan dentro de un 2 % y la frecuencia dentro de 0,1 Hz. ¿Qué le falta?</summary>

Le falta la **fase**. Con tensiones y frecuencias casi iguales, la fase de la máquina resbala lentamente respecto a la de la red: con 0,1 Hz de diferencia, da una vuelta completa cada 10 s. Si el programa cierra en cuanto se cumplen las dos condiciones, cerrará con una diferencia de fase cualquiera entre 0° y 180°. Con la reactancia transitoria más la red de 0,5 por unidad del capítulo:

```python
print(golpe(180))  # => (4.0, 0.0)
```

En oposición de fase, cuatro veces la corriente nominal (la potencia instantánea es cero, pero el par oscila con violencia en los instantes siguientes). Un relé de sincronismo de verdad comprueba además que el ángulo esté dentro de unos pocos grados, se adelanta el tiempo de cierre del interruptor y exige que la máquina vaya algo más rápida que la red para no entrar absorbiendo potencia. También le falta comprobar la secuencia de fases, al menos en la puesta en servicio.
</details>
