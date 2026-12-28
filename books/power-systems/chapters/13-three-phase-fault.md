# El cortocircuito trifásico

Hasta ahora la red funcionaba bien: el flujo de cargas reparte la potencia, las tensiones están cerca de 1 p.u. y las corrientes por debajo de sus límites. Pero una línea de 220 kV recorre decenas de kilómetros a la intemperie: un rayo, una rama, una grúa o un aislador sucio pueden unir un conductor con otro o con tierra. En ese instante la impedancia que limitaba la corriente, la de las cargas, desaparece, y lo único que queda entre las fuentes y el punto de falta son las reactancias de los generadores, los transformadores y las líneas. La corriente sube diez o veinte veces por encima de la normal en unos milisegundos, y tiene que ser interrumpida en décimas de segundo.

Este capítulo calcula esa corriente para la falta más sencilla de analizar, la trifásica, que es simétrica y se resuelve con una sola fase, como el flujo de cargas. Al terminar entenderás de dónde sale la componente continua de la corriente de falta y el **factor de cresta** κ, por qué un alternador tiene tres reactancias distintas (X''d, X'd y Xd) y cuál usar en cada cálculo, cómo se obtiene la corriente de falta en cualquier nudo con una columna de la matriz **Zbus**, qué es la **potencia de cortocircuito** y por qué sirve para mucho más que para elegir interruptores. Lo programarás a la vista, lo contrastarás con pandapower y simularás el transitorio en ngspice. Necesitas el sistema por unidad (capítulo 3), las matrices de la red (capítulo 4) y el alternador síncrono del capítulo 17 de *Máquinas eléctricas y accionamientos*.

## Qué es una falta y por qué se calcula

Una **falta** es cualquier contacto anómalo entre conductores, o entre un conductor y tierra, que deja pasar una corriente que no debería existir. Según los conductores que une, se habla de falta **trifásica** (las tres fases entre sí, con tierra o sin ella), **fase-tierra** (una fase con tierra), **fase-fase** y **fase-fase-tierra**. En las líneas aéreas, la mayoría de las faltas son fase-tierra y muchas son pasajeras: el arco que deja un rayo se apaga en cuanto se corta la tensión, y por eso las líneas se reenganchan (capítulo 17). La trifásica es la menos frecuente, pero es la única **simétrica**: las tres fases siguen llevando corrientes iguales desfasadas 120°, y se puede resolver con el equivalente monofásico de siempre. Las otras tres rompen la simetría y necesitan las componentes simétricas de los capítulos 14 y 15.

¿Para qué se calcula la corriente de falta? Casi todo el diseño de una red depende de ella:

- **Los interruptores** tienen que poder abrir la corriente máxima de falta en su punto de la red: es su **poder de corte**. Una red que crece aumenta sus corrientes de falta, y un interruptor que valía puede dejar de valer.
- **Las barras, los soportes y los transformadores** tienen que aguantar las fuerzas electrodinámicas del primer pico de corriente, que son proporcionales a su cuadrado, y el calentamiento que produce durante el tiempo que tarda en despejarse.
- **Las protecciones** tienen que distinguir una falta de una carga grande. Para eso hace falta la corriente **mínima** de falta en el punto más lejano que protegen, no solo la máxima (capítulos 16 y 17).
- **Las tensiones durante la falta** dicen qué parte de la red ve un hueco de tensión, y qué cargas o generadores pueden desconectarse por él: una cuestión central desde que buena parte de la generación llega por inversores (capítulo 25).

Las distribuidoras publican estas cifras para que los proyectistas diseñen con ellas. La especificación particular de e-distribución para sus instalaciones de hasta 36 kV (NRZ001, 2.ª edición, octubre de 2020) fija, por ejemplo, una intensidad de corta duración de 16 kA durante un segundo como valor general para su red de media tensión, y 20 kA donde la red lo requiera, con 40 o 50 kA de cresta. Este capítulo y el 16 explican de dónde salen números así.

## El transitorio de un circuito RL

Empieza por lo más sencillo: una fuente senoidal ideal que se cierra de golpe sobre una resistencia R y una inductancia L en serie. Es el equivalente de Thévenin de una red vista desde el punto de falta, si la red es pasiva y la falta aparece en un instante t = 0 en el que no circulaba corriente. La ecuación es la de siempre, L·di/dt + R·i = √2·U·sen(ωt + α), donde α es el ángulo de la tensión en el instante de la falta. Su solución tiene dos partes:

- la **componente alterna**, la de régimen permanente que darían los fasores: amplitud √2·U/|Z| y retrasada el ángulo φ de la impedancia;
- una **componente continua** que decae con la constante de tiempo τ = L/R = X/(ω·R), y cuyo valor inicial es justo el necesario para que la corriente empiece en cero, porque la corriente de una inductancia no puede saltar.

**i(t) = √2·U/|Z| · [sen(ωt + α − φ) − sen(α − φ)·e^(−t/τ)]**

La componente continua depende del instante de la falta: si la falta llega cuando sen(α − φ) = 0, no hay continua; si llega cuando vale ±1, la continua es tan grande como la amplitud de la alterna y la corriente casi duplica su primer pico. En una red de alta tensión, donde X es 10 o 20 veces R, φ está cerca de 90° y el peor caso es que la falta llegue cuando la tensión pasa por cero. Con los números del nudo N1 de la red de referencia, que tiene una impedancia de Thévenin de 1,316 + j22,239 Ω (la calcula pandapower; la recalcularás enseguida):

```python
import cmath
import math

F = 50
W = 2 * math.pi * F

def corriente_rl(t, u_fase, r, x, alfa):
    """Corriente tras cerrar en t = 0 una fuente √2·U·sen(ωt + α) sobre R + jX, sin corriente previa."""
    z = complex(r, x)
    fi, tau = cmath.phase(z), x / (W * r)
    amplitud = math.sqrt(2) * u_fase / abs(z)
    return amplitud * (math.sin(W * t + alfa - fi) - math.sin(alfa - fi) * math.exp(-t / tau))

U_FASE = 220e3 / math.sqrt(3)
R_N1, X_N1 = 1.316, 22.239
ik = U_FASE / abs(complex(R_N1, X_N1))           # valor eficaz de la componente alterna
tau = X_N1 / (W * R_N1)

def pico(alfa, pasos=2000, dt=1e-5):
    """Mayor valor absoluto de la corriente en los primeros 20 ms."""
    return max(abs(corriente_rl(k * dt, U_FASE, R_N1, X_N1, alfa)) for k in range(pasos + 1))

print(round(ik), round(tau * 1000, 1))  # => 5701 53.8
fi_n1 = cmath.phase(complex(R_N1, X_N1))
print(round(math.degrees(fi_n1), 1))  # => 86.6
print(round(pico(0.0)), round(pico(fi_n1)))  # => 14780 8063
print(round(pico(0.0) / (math.sqrt(2) * ik), 3))  # => 1.833
```

Si la falta llega en el cero de tensión (α = 0), el primer pico llega a 14,8 kA; si llega con α = φ = 86,6°, muy cerca del máximo de tensión, la corriente arranca ya en su régimen permanente, no hay continua y el pico es el de la alterna, √2 · 5,70 = 8,06 kA. El cociente entre el pico máximo y el pico de la alterna es el **factor de cresta** κ, y depende solo de R/X: cuanto más inductiva es la red, más despacio decae la continua y más cerca de 2 queda κ.

![Gráfica de la corriente de una falta trifásica en el nudo N1 durante los primeros 100 milisegundos, para la falta que llega en el cero de tensión. La corriente total, en azul, empieza en cero y alcanza en el primer semiciclo un pico de 14,8 kA; después sus picos positivos bajan y los negativos suben hasta quedar simétricos alrededor de cero. La componente continua, en amarillo y discontinua, arranca en unos 8 kA y decae con una constante de tiempo de 54 milisegundos. Dos líneas grises discontinuas marcan la envolvente de la componente alterna, más y menos 8,06 kA.](figures/13-rl-offset.svg "Falta en el cero de tensión en N1: la componente continua desplaza la corriente y el primer pico casi la duplica")

La IEC 60909 no exige buscar el peor instante cada vez: da una fórmula para κ en función de R/X del punto de falta, **κ = 1,02 + 0,98·e^(−3R/X)** (la recoge la documentación de pandapower, que la usa). La comparación con el pico exacto, buscando el peor α para cada R/X, muestra que es una aproximación muy buena:

```python
def kappa_exacto(rx):
    """Pico máximo (con el peor ángulo) entre el pico de la alterna, para R/X dado."""
    z = complex(rx, 1.0)
    picos = []
    for grados in range(0, 180, 2):
        alfa = math.radians(grados)
        picos.append(max(abs(corriente_rl(k * 2e-5, 1.0, rx, 1.0, alfa)) for k in range(1001)))
    return max(picos) / (math.sqrt(2) / abs(z))

def kappa_iec(rx):
    return 1.02 + 0.98 * math.exp(-3 * rx)

for rx in (0.05, 0.2, 1.0):
    print(rx, round(kappa_exacto(rx), 3), round(kappa_iec(rx), 3))
# La salida, en la tabla de abajo
print(round(kappa_iec(R_N1 / X_N1), 3))  # => 1.841
```

| R/X | κ exacto | κ de la IEC |
|---|---|---|
| 0,05 | 1,857 | 1,864 |
| 0,2 | 1,550 | 1,558 |
| 1,0 | 1,069 | 1,069 |

La corriente de cresta **ip = κ·√2·Ik''** es la que fija los esfuerzos mecánicos: en N1, 1,841 · √2 · 5,70 = 14,8 kA. La componente continua tiene además dos consecuencias prácticas que volverán más adelante. Un interruptor solo puede abrir cuando la corriente pasa por cero, y con mucha continua los pasos por cero se retrasan y el arco que tiene que apagar es más energético. Y la continua satura el núcleo de los transformadores de intensidad que alimentan los relés, que entonces ven una corriente deformada justo cuando más falta les hace verla bien (capítulo 17).

## El alternador en cortocircuito: X''d, X'd y Xd

La fuente ideal de antes mantiene su tensión pase lo que pase. Un alternador, no. En el capítulo 17 de *Máquinas eléctricas y accionamientos* viste su modelo de régimen permanente, una fuerza electromotriz detrás de la reactancia síncrona Xd, y que en los fenómenos rápidos se comporta en cambio con una reactancia **transitoria** X'd mucho menor. En un cortocircuito hace falta un escalón más.

La razón: el flujo que abraza un circuito cerrado no puede cambiar de golpe. Cuando la corriente del estátor sube bruscamente, los circuitos cerrados del rotor reaccionan con corrientes que expulsan ese flujo hacia caminos de aire, de mucha reluctancia. Para el estátor, eso es una inductancia pequeña. Hay dos circuitos del rotor que hacen esto, con constantes de tiempo muy distintas:

- los **devanados amortiguadores** (barras en las caras polares o el propio hierro macizo de un turboalternador), con poca inductancia y bastante resistencia: sus corrientes se extinguen en unas decenas de milisegundos. Mientras duran, el alternador se comporta con la **reactancia subtransitoria X''d**;
- el **devanado de campo**, con mucha inductancia: sus corrientes inducidas duran del orden de un segundo. Mientras duran, la reactancia es la **transitoria X'd**;
- cuando las dos se han extinguido, el flujo del rotor vuelve a ser el que impone la excitación, y el alternador recupera su **reactancia síncrona Xd**.

Con el alternador en vacío a tensión E = 1 p.u., la envolvente de la componente alterna de la corriente de una falta en bornes es la suma de tres términos, uno por cada régimen:

**I(t) = E·[1/Xd + (1/X'd − 1/Xd)·e^(−t/T'd) + (1/X''d − 1/X'd)·e^(−t/T''d)]**

G1, el generador de 500 MVA de la red de referencia, tiene X''d = 0,20 p.u. en su base. Sus otros datos no forman parte de la red de referencia, porque el cálculo de faltas de la IEC 60909 solo usa X''d; para ver la forma de la curva tomo X'd = 0,30 y Xd = 2,0, los del alternador de ejemplo de *Máquinas* (que tiene la misma potencia y tensión), y unas constantes de tiempo de cortocircuito T''d = 30 ms y T'd = 1,0 s. Son valores **de ejemplo**, del orden de los de un turboalternador grande, no los de una máquina concreta.

```python
XDS, XDT, XD = 0.20, 0.30, 2.0                   # X''d, X'd y Xd de G1, p.u. en su base
TDS, TDT = 0.030, 1.0                            # T''d y T'd, en segundos (de ejemplo)
I_BASE_G1 = 500e6 / (math.sqrt(3) * 20e3)        # A

def envolvente(t, e=1.0):
    """Valor eficaz de la componente alterna de una falta en bornes, en p.u."""
    return e * (1 / XD + (1 / XDT - 1 / XD) * math.exp(-t / TDT)
                + (1 / XDS - 1 / XDT) * math.exp(-t / TDS))

for t in (0.0, 0.1, 1.0, 5.0):
    print(t, round(envolvente(t), 2), round(envolvente(t) * I_BASE_G1 / 1000, 1))
# La salida, en la tabla de abajo
print(round(I_BASE_G1 / 1000, 2))  # => 14.43
```

| t | I en p.u. | I en kA |
|---|---|---|
| 0 | 5,00 | 72,2 |
| 0,1 s | 3,12 | 45,1 |
| 1 s | 1,54 | 22,3 |
| 5 s | 0,52 | 7,5 |

![Gráfica de la envolvente de la componente alterna de la corriente de una falta en bornes de G1, en por unidad, frente al tiempo de 0 a 3 segundos. La curva empieza en 5 p.u., cae deprisa en las primeras decenas de milisegundos hasta unos 3,3 p.u., luego decae despacio durante el segundo siguiente y tiende a 0,5 p.u. Tres líneas discontinuas horizontales marcan los tres niveles: 1/X''d = 5 p.u. (subtransitorio), 1/X'd = 3,3 p.u. (transitorio) y 1/Xd = 0,5 p.u. (régimen permanente).](figures/13-decrement.svg "La corriente de falta de un alternador decae en dos escalones: el subtransitorio dura decenas de milisegundos y el transitorio, del orden de un segundo")

Fíjate en la última fila. En régimen permanente, con la excitación de vacío, la corriente de falta es **la mitad de la nominal** del alternador. Es la reactancia síncrona de 2 p.u.: la reacción del inducido anula casi todo el flujo del rotor. El regulador de tensión sube la excitación y la corriente permanente acaba en unas pocas veces la nominal, pero un relé lento no puede contar con ella.

¿Qué reactancia se usa en cada cálculo?

- **X''d** para la corriente inicial Ik'' y la de cresta ip: fijan el poder de corte de los interruptores y los esfuerzos. Es la de la IEC 60909 y la de este capítulo.
- **X'd** para la estabilidad transitoria, donde importa lo que pasa en el primer segundo (capítulo 20).
- **Xd**, con el regulador, para las protecciones lentas y los cortocircuitos mantenidos.

La componente continua también existe en el alternador, y decae con su propia constante, la del inducido (unas décimas de segundo en las máquinas grandes). Cerca de una central, la corriente puede tardar varios ciclos en pasar por cero: un caso difícil para los interruptores de generador.

## La red en cortocircuito: Thévenin y Zbus

Para una red entera, el truco es la **superposición**. La red durante la falta es la red antes de la falta (el flujo de cargas) más una red «de falta» en la que todas las fuentes están apagadas y la única fuente es una tensión igual y opuesta a la de prefalta del nudo k, colocada en el punto de falta. En la red de falta, los generadores quedan como su impedancia X''d a tierra, y desde el nudo k la red entera es una impedancia de Thévenin: el elemento **Zkk** de la matriz Zbus (capítulo 4).

![Esquema de la superposición para una falta trifásica en el nudo k, en dos filas. Arriba a la izquierda, la red de prefalta: un generador con su fuerza electromotriz E'' detrás de la reactancia X''d, conectado a tierra, alimenta una caja de líneas y transformadores que llega a la barra k, con su tensión de prefalta Vk y sin falta. Un signo más la une, a la derecha, con la red de falta: el generador ya no tiene fuente y queda como su X''d a tierra, y en la barra k hay una única fuente de valor menos Vk conectada a tierra, por la que circula la corriente de falta, en azul. Abajo, la red de falta vista desde el nudo k se reduce a una fuente Vk en serie con la impedancia de Thévenin Zkk, el elemento diagonal de la matriz Zbus, que cierra a tierra por la falta; la corriente Ik vale Vk entre Zkk. Una nota dice que la red durante la falta es la suma de las dos de arriba.](figures/13-superposition.svg "La red en falta es la de prefalta más una red pasiva con una sola fuente en el punto de falta")

De ahí salen las dos fórmulas del cálculo de faltas trifásicas:

- la corriente de falta en el nudo k: **Ik = Vk / Zkk**;
- la tensión de cualquier otro nudo i durante la falta: **Vi(falta) = Vi(prefalta) − Zik·Ik**, porque Zik es la tensión que aparece en i cuando se inyecta 1 p.u. de corriente en k.

Las dos solo necesitan la **columna k** de Zbus, no la matriz entera. Y una columna de Zbus es la solución de **Ybus·z = ek**, donde ek es un vector de ceros con un 1 en la posición k: se resuelve con la factorización LU de la Ybus, como en el capítulo 4, sin invertir nada. Con miles de nudos y la Ybus dispersa, es la diferencia entre milisegundos y minutos.

Monta la Ybus de la red de referencia en p.u. sobre 100 MVA, con los cinco nudos de 220 kV. Los nudos de 20 kV de los generadores no hacen falta: cada generador, con su transformador elevador en serie, es una impedancia a tierra (X''d en la red de falta) colgada de N1 y de N3. Las impedancias se pasan a la base del sistema como en el capítulo 3:

```python
S_BASE = 100.0                                   # MVA
Z_BASE_220 = 220.0 ** 2 / S_BASE                 # Ω
I_BASE_220 = S_BASE / (math.sqrt(3) * 220.0)     # kA
LINEAS = [(1, 2, 60), (1, 3, 80), (2, 4, 50), (3, 4, 40), (3, 5, 70), (4, 5, 30)]

def resolver(y, b):
    """Resuelve y·x = b por eliminación de Gauss con pivote parcial (la LU del capítulo 4)."""
    n = len(y)
    m = [list(y[i]) + [b[i]] for i in range(n)]
    for k in range(n):
        p = max(range(k, n), key=lambda r: abs(m[r][k]))
        m[k], m[p] = m[p], m[k]
        for r in range(k + 1, n):
            f = m[r][k] / m[k][k]
            for c in range(k, n + 1):
                m[r][c] -= f * m[k][c]
    x = [0j] * n
    for k in reversed(range(n)):
        x[k] = (m[k][n] - sum(m[k][c] * x[c] for c in range(k + 1, n))) / m[k][k]
    return x

def columna_zbus(y, k):
    return resolver(y, [1.0 if i == k else 0.0 for i in range(len(y))])

def ybus_lineas(z_km):
    """Ybus de las seis líneas (sin capacidades: la IEC 60909 las desprecia)."""
    y = [[0j] * 5 for _ in range(5)]
    for i, j, km in LINEAS:
        yl = 1 / (z_km * km / Z_BASE_220)
        i, j = i - 1, j - 1
        y[i][i] += yl
        y[j][j] += yl
        y[i][j] -= yl
        y[j][i] -= yl
    return y

def rama_generador(s_mva, r_ohm, xds=0.20):
    """Generador (X''d en su base, R en ohmios a 20 kV) más su transformador, en p.u. del sistema."""
    z_gen = complex(r_ohm / (20.0 ** 2 / S_BASE), xds * S_BASE / s_mva)
    z_trafo = complex(0.003, math.sqrt(0.12 ** 2 - 0.003 ** 2)) * S_BASE / s_mva
    return z_gen + z_trafo

y1 = ybus_lineas(complex(0.06, 0.40))
y1[0][0] += 1 / rama_generador(500, 0.011)       # G1 + T1 en N1
y1[2][2] += 1 / rama_generador(250, 0.022)       # G3 + T3 en N3
zbus = [columna_zbus(y1, k) for k in range(5)]   # columnas: zbus[k][i] = Zik
zkk = [zbus[k][k] for k in range(5)]
print(round(zkk[0].real, 5), round(zkk[0].imag, 5))  # => 0.00274 0.04649
print(round(abs(zkk[0]) * Z_BASE_220, 2))  # => 22.54
```

La impedancia de Thévenin en N1 es 0,00274 + j0,04649 p.u., unos 22,5 Ω a 220 kV. Con la tensión de prefalta a 1 p.u. en todos los nudos, la corriente de falta es la inversa:

```python
ik_1pu = [I_BASE_220 / abs(z) for z in zkk]
print([round(i, 3) for i in ik_1pu])  # => [5.635, 3.675, 4.515, 3.805, 3.324]
```

¿Qué hace pandapower con la misma red? Su `calc_sc` da 6,271 kA en N1 y 3,682 kA en N5: un 10 % más. No es un error de ninguno de los dos. pandapower sigue la IEC 60909, que no usa la tensión de prefalta real sino una **fuente equivalente** c·Un/√3 con c = 1,1 en el caso de corriente máxima, y además corrige las impedancias de generadores y transformadores con unos factores KG y KT (capítulo 16). Multiplicando por 1,1 queda la parte que viene de las correcciones:

```python
ik_pp = [6.271, 4.072, 5.015, 4.219, 3.682]      # pandapower, caso máximo
ik_c11 = [1.1 * i for i in ik_1pu]
print([round(i, 3) for i in ik_c11])  # => [6.199, 4.042, 4.966, 4.185, 3.656]
print([round(100 * (a / b - 1), 1) for a, b in zip(ik_c11, ik_pp)])  # => [-1.2, -0.7, -1.0, -0.8, -0.7]
```

Con c = 1,1, lo programado a la vista se queda entre un 0,7 y un 1,2 % por debajo de pandapower; esa diferencia es la de KG y KT, que en el capítulo 16 se añaden hasta coincidir con pandapower en todas las cifras.

¿Y la tensión de prefalta real? El flujo de cargas del capítulo 9 deja N1 a 1,0225 p.u. y N5 a 0,9728 p.u. Por superposición, la corriente exacta con esas tensiones (despreciando lo que cambian las cargas durante la falta) es Vk/Zkk:

```python
v_pre = [cmath.rect(v, math.radians(a)) for v, a in
         [(1.0225, -3.904), (0.9696, -9.677), (1.0011, -7.228), (0.9736, -9.978), (0.9728, -10.126)]]
ik_pre = [abs(v / z) * I_BASE_220 for v, z in zip(v_pre, zkk)]
print([round(i, 3) for i in ik_pre])  # => [5.762, 3.563, 4.52, 3.704, 3.233]
```

Las corrientes con la prefalta real quedan a ±3 % de las de 1 p.u., y todas por debajo de las de c = 1,1. Es exactamente la idea de la IEC: en lugar de exigir un flujo de cargas para cada escenario de operación, que nadie conoce de antemano, usa una tensión que cubre con margen las prefaltas posibles.

### Las tensiones durante la falta

La misma columna de Zbus da las tensiones del resto de la red. Para una falta en N3, el nudo donde está G3:

```python
k = 2                                            # N3
i_falta = v_pre[k] / zkk[k]
v_falta = [v_pre[i] - zbus[k][i] * i_falta for i in range(5)]
print([round(abs(v), 3) for v in v_falta])  # => [0.42, 0.201, 0.0, 0.074, 0.06]
```

Durante la falta en N3, N1 conserva el 42 % de su tensión porque G1 la sostiene a través de 80 km de línea, y N4 y N5 se quedan por debajo del 8 %. Ese hueco, mientras las protecciones despejan la falta, lo ve todo lo conectado: motores que se frenan, contactores que se abren e inversores que deben seguir conectados según su código de red (capítulo 25).

Las aportaciones de cada generador salen de esas tensiones. En la red de falta, la corriente que entra en el nudo i desde su generador es −ΔVi/Zg, con ΔVi = −Zik·Ik:

```python
z_g1, z_g3 = rama_generador(500, 0.011), rama_generador(250, 0.022)
i_g1 = zbus[k][0] * i_falta / z_g1
i_g3 = zbus[k][2] * i_falta / z_g3
print(round(abs(i_g1) * I_BASE_220, 3), round(abs(i_g3) * I_BASE_220, 3))  # => 2.47 2.05
print(abs(i_g1 + i_g3 - i_falta) < 1e-9)  # => True
```

De los 4,52 kA de la falta en N3, 2,05 llegan por T3 desde G3, que está al lado, y 2,47 por las líneas desde G1: G1 está a 80 km, pero es el doble de grande y su rama (generador más transformador) tiene la mitad de impedancia que la de G3. Que sumen exactamente la corriente de falta es la comprobación de que no se ha perdido ninguna rama. Son estas corrientes por rama las que ven los relés (capítulo 17).

## La potencia de cortocircuito

La corriente de falta trifásica en un nudo, multiplicada por √3 y por la tensión nominal, es la **potencia de cortocircuito**: **Scc = √3·Un·Ik''**. No es una potencia que se entregue a nada (durante la falta la tensión del nudo es cero); es una forma de expresar la impedancia de Thévenin del nudo en MVA, que no depende del nivel de tensión: **Zth = Un²/Scc**, o en p.u., Scc = Sbase/|Zkk|.

```python
scc = [S_BASE / abs(z) for z in zkk]             # MVA, con prefalta de 1 p.u.
print([round(s) for s in scc])  # => [2147, 1400, 1720, 1450, 1267]
```

Es el número con el que se describe la fortaleza de una red en un punto. Una red «fuerte» (mucha Scc) tiene poca impedancia: su tensión apenas se mueve cuando cambia una carga. Por eso es el dato que se da para un punto de conexión, y por eso basta para modelar toda la red aguas arriba: el alimentador de media tensión de los capítulos 17 y 28 representa la red de 132 kV que lo alimenta con solo su Scc (3000 MVA en el caso máximo y 2000 MVA en el mínimo) y su R/X de 0,1. En el capítulo 16 verás que la IEC 60909 lo traduce a impedancia con el factor c.

Tres usos cotidianos de la Scc:

- **Caídas de tensión por un escalón de carga.** Conectar o desconectar una potencia reactiva Q cambia la tensión del nudo en ΔV/V ≈ Q/Scc (el capítulo 2 dio la razón: la reactiva va con la tensión). En N2, con 1400 MVA, un escalón de 100 Mvar mueve la tensión un 7 %. Un centro de datos de cientos de megavatios que se desconecta de golpe por un hueco es un escalón así.
- **La relación de cortocircuito (SCR)** de una planta renovable, Scc del punto de conexión entre la potencia de la planta. Con una SCR baja, la tensión del punto de conexión depende tanto de lo que inyecta la planta que el control de sus inversores puede volverse inestable (capítulo 25).
- **El poder de corte** de los interruptores, y la respuesta a la pregunta de si una ampliación de la red obliga a cambiarlos: cada generador o línea nueva baja las impedancias de Thévenin y sube la Scc de los nudos cercanos.

## Con el ordenador: el transitorio en ngspice

El cálculo de la componente continua de antes era analítico. ngspice lo integra paso a paso, con las tres fases a la vez, y permite ver lo que la fórmula de una fase no cuenta: cada fase recibe la falta en un ángulo distinto de su tensión, así que cada una tiene su propia componente continua. La netlist pone tres fuentes de 220 kV entre fases (179,6 kV de pico por fase) con la impedancia de Thévenin de N1 en serie, 1,316 Ω y 22,239/(2π·50) = 70,79 mH, y las une en un punto: la falta trifásica franca. Las fuentes arrancan en t = 0 con la fase a en su cero de tensión, y las inductancias, sin corriente (`uic`):

```spice
Cortocircuito trifasico en N1: tres fases R-L que se cierran en t = 0
VA a 0 SIN(0 179629 50 0 0 0)
VB b 0 SIN(0 179629 50 0 0 -120)
VC c 0 SIN(0 179629 50 0 0 120)
RA a xa 1.316
LA xa sa 70.79m IC=0
RB b xb 1.316
LB xb sb 70.79m IC=0
RC c xc 1.316
LC xc sc 70.79m IC=0
VIA sa 0 0
VIB sb 0 0
VIC sc 0 0
.tran 20u 0.6 0 20u uic
.control
run
let ia = abs(i(VIA))
let ib = abs(i(VIB))
let ic = abs(i(VIC))
meas tran pico_a max ia from=0 to=20m
meas tran pico_b max ib from=0 to=20m
meas tran pico_c max ic from=0 to=20m
meas tran cresta max ia from=0.58 to=0.6
print pico_a  $ => 14,78 kA
print pico_b  $ => 11,27 kA
print pico_c  $ => 11,54 kA
print cresta  $ => 8,063 kA
.endc
.end
```

La fase a, que recibe la falta en su cero de tensión, llega a 14,78 kA, lo mismo que la fórmula. Las otras dos la reciben 120° antes y después, con menos continua, y se quedan en 11,3 y 11,5 kA. Medio segundo después la continua ha desaparecido y queda la cresta de la alterna, 8,06 kA = √2·5,70. En una falta trifásica real no se elige el instante, así que siempre hay una fase con mucha continua; por eso la ip de la IEC se refiere a la peor fase y al peor instante.

Prueba tú a cambiar la fase de las fuentes (el último parámetro de `SIN`) y a multiplicar la resistencia por cinco, que es lo que pasa en una red de media tensión con mucho cable: el pico de la peor fase baja hacia κ ≈ 1,5 y la continua desaparece en un par de ciclos.

## Avería

Un compañero ha preparado un estudio de faltas de la red de referencia con un script propio y te pasa el resultado para N1: 2,08 kA con prefalta de 1 p.u., poco más de un tercio de lo que esperabas. La Ybus de las líneas está bien (la ha comparado con la de pandapower) y sus impedancias de rama de los generadores son:

```python
z_g1_mal = complex(0.011 / 4.0, 0.20) + complex(0.003, math.sqrt(0.12 ** 2 - 0.003 ** 2)) * 100 / 500
z_g3_mal = complex(0.022 / 4.0, 0.20) + complex(0.003, math.sqrt(0.12 ** 2 - 0.003 ** 2)) * 100 / 250
y_mal = ybus_lineas(complex(0.06, 0.40))
y_mal[0][0] += 1 / z_g1_mal
y_mal[2][2] += 1 / z_g3_mal
print(round(I_BASE_220 / abs(columna_zbus(y_mal, 0)[0]), 3))  # => 2.076
```

¿Qué está mal?

<details class="ej" markdown="1">
<summary>Solución</summary>

La X''d de los generadores entra tal cual, 0,20, en la base del sistema de 100 MVA. Pero 0,20 p.u. es en la base de cada máquina: 500 MVA para G1 y 250 MVA para G3. Al pasarla a 100 MVA hay que multiplicar por 100/500 y por 100/250 (capítulo 3): queda 0,04 para G1 y 0,08 para G3. El script hace bien el cambio de base del transformador, que tiene el mismo problema, y lo olvida en el generador. Con 0,20 en lugar de 0,04, la reactancia de G1 es cinco veces mayor y la corriente de falta en N1 baja de 5,64 a 2,08 kA.

Es el error más típico de cualquier estudio en p.u., y uno que un script generado por IA comete con facilidad, porque el dato «X''d = 0,20 p.u.» parece listo para usar. La comprobación que lo detecta: la potencia de cortocircuito que aporta un generador en sus bornes no puede ser mayor que Sn/X''d (2500 MVA para G1). Si la aportación de G1 que calcula el estudio es, con sus 500 MVA, la de una máquina cinco veces más pequeña, hay un cambio de base olvidado.
</details>

## Resumen

- Una falta deja como única limitación de la corriente las reactancias de generadores, transformadores y líneas. La trifásica es la única simétrica y se calcula con una sola fase.
- La corriente de un circuito RL que entra en falta tiene una componente alterna y una continua que decae con τ = X/(ωR). Si la falta llega en el cero de tensión de una red muy inductiva, el primer pico casi duplica el de la alterna.
- El factor de cresta κ = 1,02 + 0,98·e^(−3R/X) de la IEC 60909 aproxima muy bien el pico exacto; ip = κ·√2·Ik'' fija los esfuerzos mecánicos.
- Un alternador en falta pasa por tres regímenes: subtransitorio (X''d, decenas de milisegundos, por los amortiguadores), transitorio (X'd, del orden de un segundo, por el campo) y permanente (Xd). Para Ik'' e ip se usa X''d.
- En una red, la falta trifásica en k se calcula por superposición: Ik = Vk/Zkk, y las tensiones del resto, Vi − Zik·Ik. Basta una columna de Zbus, que sale de resolver Ybus·z = ek con la LU, sin invertir la Ybus.
- La IEC 60909 sustituye la prefalta real por c·Un/√3 (c = 1,1 en el caso máximo) y corrige generadores y transformadores con KG y KT: en la red de referencia, eso pone a pandapower un 10 % por encima del cálculo con 1 p.u.
- La potencia de cortocircuito Scc = √3·Un·Ik'' mide la fortaleza de la red en un punto: sirve para modelar la red aguas arriba, estimar caídas de tensión (ΔV/V ≈ Q/Scc) y valorar la conexión de una planta de inversores.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Con la excitación de vacío, la corriente permanente de una falta en bornes de G1 es la mitad de su corriente nominal. ¿Quiere decir eso que una falta mantenida no daña el alternador? ¿Por qué un relé de sobreintensidad lento colocado en sus bornes es mala idea?</summary>

No. Los primeros ciclos llevan 5 veces la corriente nominal en valor eficaz (1/X''d), más la componente continua: los esfuerzos sobre las cabezas de bobina y el calentamiento de los amortiguadores son máximos al principio. Además, una falta asimétrica hace circular corriente inversa, que induce en el rotor corrientes del doble de frecuencia y lo calienta (capítulo 14).

El relé lento es mala idea por el escalón que baja: al cabo de un segundo la corriente de falta ya está en el orden de la nominal y, sin el regulador de tensión forzando la excitación, puede quedar por debajo del ajuste de un relé de sobreintensidad pensado para no disparar con la carga. La falta seguiría ahí y el relé no la vería. Por eso los generadores llevan protecciones que no dependen de que la corriente sea grande: diferencial (capítulo 18), sobreintensidad con control de tensión e impedancia mínima.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la corriente de cresta ip en N3 con la Zkk de este capítulo, el κ de la IEC y c = 1,1, y compárala con los 12,967 kA de pandapower. ¿De dónde sale la diferencia?</summary>

```python
rx_n3 = zkk[2].real / zkk[2].imag
kappa_n3 = kappa_iec(rx_n3)
ip_n3 = kappa_n3 * math.sqrt(2) * 1.1 * ik_1pu[2]
print(round(rx_n3, 4), round(kappa_n3, 3), round(ip_n3, 2))  # => 0.0734 1.806 12.69
```

Sale 12,69 kA, un 2 % menos que pandapower. Hay dos causas, las dos del capítulo 16. Primera, la corriente inicial: pandapower usa KG y KT, y su Ik'' en N3 es 5,015 kA, no 4,966. Segunda, κ: en una red mallada, la IEC no deja usar sin más el R/X de Zkk, porque las ramas en paralelo con R/X distintos dan una continua que no decae con una sola constante de tiempo. pandapower usa el método C de la norma (una frecuencia equivalente de 20 Hz) y, para el pico, pone en los generadores grandes una resistencia ficticia del 5 % de X''d en lugar de su resistencia real. Las dos cosas suben κ.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: una promotora quiere conectar un parque eólico de 250 MW y pregunta si es mejor hacerlo en N1 o en N5. El operador le pide una SCR de al menos 5 con la red en su estado normal. ¿Qué nudos la cumplen?</summary>

La SCR es la Scc del punto de conexión entre la potencia de la planta. Con las Scc de este capítulo (prefalta de 1 p.u., sin la planta):

```python
p_parque = 250.0
print([round(s / p_parque, 1) for s in scc])  # => [8.6, 5.6, 6.9, 5.8, 5.1]
```

En la red de referencia, todos los nudos de 220 kV pasan de 5, pero N5 por poco: 5,1. N1, junto a la central más grande, es el nudo más fuerte (8,6). Ese margen escaso desaparece con un elemento fuera de servicio (el análisis N-1 del capítulo 10): sin L45, N5 queda alimentado solo por L35 y su Scc baja. El umbral de 5 es un ejemplo; los requisitos reales, en el capítulo 25. Lo que el ejercicio muestra es que el sitio de conexión de una planta de inversores se elige también por la fortaleza de la red, no solo por la capacidad térmica de las líneas.
</details>
