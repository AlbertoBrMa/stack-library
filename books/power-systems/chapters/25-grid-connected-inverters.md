# Inversores conectados a la red

Un alternador síncrono conectado a la red hace tres cosas sin que nadie se lo pida: gira a la frecuencia de los demás, da energía de su rotor cuando la frecuencia cae y suelta unas cinco veces su corriente nominal en un cortocircuito cercano. Un parque fotovoltaico, una batería o un aerogenerador moderno llegan a la red a través de un **inversor**, que no hace ninguna de esas tres cosas por su cuenta: lo que haga lo decide su software, que mide la red miles de veces por segundo y fija la corriente que inyecta.

En el capítulo 21 de *Máquinas eléctricas y accionamientos* viste el inversor trifásico por dentro y en el 23, las transformadas de Clarke y Park. Aquí lo miras desde la red: cómo sabe el inversor dónde está la tensión de la red (el PLL), cómo fija su corriente (el lazo en ejes dq), qué cambia entre un inversor que **sigue a la red** y uno que **la forma**, qué pasa con la corriente de falta y qué exigen el reglamento europeo y las normas españolas para conectarlo. Al terminar leerás los requisitos de conexión como lo que son: lo que el alternador hacía gratis, escrito como especificación de software.

## El inversor visto desde la red

Desde la red, un inversor es una **fuente de tensión controlada** (la salida promediada de sus semipuentes, capítulo 21 de *Máquinas*) detrás de un filtro: una inductancia, a veces un filtro LCL, y casi siempre un transformador que sube a media tensión. Entre la tensión que fabrica el inversor, **v**_inv, y la de la red en el punto de conexión, **v**, solo hay esa impedancia, R + jX. Es el modelo del alternador contra la red del capítulo 2, con una diferencia que lo cambia todo: el inversor mueve su tensión, en módulo y en ángulo, en una fracción de milisegundo.

Como en el motor (capítulo 23 de *Máquinas*), todo se ve desde unos **ejes que giran con la tensión de la red**. Si el eje d apunta a la tensión de la red, vd vale su amplitud y vq vale cero, y una corriente constante en d y q es una corriente senoidal a 50 Hz en las fases. En por unidad, con bases de pico para tensión y corriente y la potencia base trifásica, el 1,5 de la potencia en dq (capítulo 23 de *Máquinas*) desaparece:

```python
import math

W0 = 2 * math.pi * 50                 # rad/s


def clarke(a, b, c):
    """Clarke que conserva la amplitud (capítulo 23 de Máquinas)."""
    return (2 * a - b - c) / 3, (b - c) / math.sqrt(3)


def park(alfa, beta, theta):
    return (alfa * math.cos(theta) + beta * math.sin(theta),
            -alfa * math.sin(theta) + beta * math.cos(theta))


def potencias(vd, vq, i_d, i_q):
    """P y Q en p.u. con bases de pico: sin el 1,5."""
    return vd * i_d + vq * i_q, vq * i_d - vd * i_q


# Ejes alineados con la red (vq = 0): P solo depende de id y Q solo de iq.
print(potencias(1.0, 0.0, 0.8, 0.0))  # => (0.8, 0.0)
print(potencias(1.0, 0.0, 0.8, -0.3))  # => (0.8, 0.3)
```

Con los ejes alineados, **id fija la potencia activa e iq la reactiva**, cada una por su lado. Ojo con el signo: con esta convención de Park, una iq negativa es una corriente que adelanta a la tensión, y el inversor **entrega** reactiva (como un condensador, sube la tensión). Para no arrastrar el signo, el resto del capítulo llama **corriente reactiva** a ir = −iq: positiva cuando el inversor entrega reactiva.

Todo depende de que el eje d apunte de verdad a la tensión de la red: con un error de ángulo ε, la corriente que el control cree «activa» lleva una parte reactiva id·sen ε. Saber dónde está la red es el primer trabajo del inversor.

## El PLL: saber dónde está la red

El **lazo de enganche de fase** (PLL) da ese ángulo. Ya lo viste sacando el ángulo del rotor de la fuerza contraelectromotriz (capítulo 25 de *Máquinas*); aquí se aplica a la tensión de la red, en su forma más común, el **SRF-PLL** (*synchronous reference frame*): transforma las tensiones medidas con su ángulo estimado θ̂ y mira vq, que vale cero si θ̂ es el de la red y V·sen ε ≈ V·ε si se queda atrás un ángulo ε. Un PI convierte ese error en frecuencia, y la integral de la frecuencia es el ángulo:

ω̂ = ω0 + Kp·vq + Ki·∫vq dt  θ̂ = ∫ω̂ dt

Linealizado, es un segundo orden con ωn² = Ki·V y 2ζωn = Kp·V (capítulo 9 de *Señales y control*). Esa V importa: **un hueco de tensión baja la ganancia del PLL**. Con ωn = 100 rad/s y ζ = 0,7 (los valores del PLL del capítulo 25 de *Máquinas*), la simulación arranca el PLL con 60° de error, a los 0,2 s la red sufre un hueco al 50 % con un **salto de fase** de 30° (típico cerca de un cortocircuito) y a los 0,35 s la tensión vuelve:

```python
class Pll:
    """SRF-PLL: un PI que lleva vq a cero moviendo la frecuencia estimada."""

    def __init__(self, wn=100.0, zeta=0.7, v=1.0):
        self.kp, self.ki = 2 * zeta * wn / v, wn**2 / v
        self.theta, self.integral, self.w = 0.0, 0.0, W0

    def paso(self, va, vb, vc, ts):
        vd, vq = park(*clarke(va, vb, vc), self.theta)
        self.integral += self.ki * vq * ts
        self.w = W0 + self.kp * vq + self.integral
        self.theta += self.w * ts
        return vd, vq


def red(t, amp=1.0, salto=0.0, f=50.0):
    th = 2 * math.pi * f * t + salto
    return [amp * math.cos(th - k * 2 * math.pi / 3) for k in range(3)]


def envolver(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def ensayo_pll(ts=1e-4, pasos=4000):
    pll = Pll()
    pll.theta = math.radians(-60)
    errores, f_pico = [], 0.0
    for k in range(pasos):
        t = k * ts
        salto = math.radians(30) if t >= 0.2 else 0.0
        pll.paso(*red(t, 0.5 if 0.2 <= t < 0.35 else 1.0, salto), ts)
        errores.append(math.degrees(envolver(W0 * (t + ts) + salto - pll.theta)))
        if t >= 0.2:
            f_pico = max(f_pico, abs(pll.w / (2 * math.pi) - 50))
    return errores, f_pico


errores, f_pico = ensayo_pll()
enganche = next(k for k in range(2000) if all(abs(e) < 1 for e in errores[k:2000]))
print(round(enganche * 1e-4, 3), "s hasta error < 1°")  # => 0.05 s hasta error < 1°
print(round(max(errores[2000:]), 1), round(f_pico, 1))  # => 29.8 5.7
```

El PLL se engancha en 50 ms partiendo de 60°. El salto de 30° le cuesta más: el error llega a 29,8° (el salto es instantáneo y el PLL lo ve entero) y lo corrige más despacio de lo que se enganchó al arrancar, porque con media tensión tiene la mitad de ganancia. Y lo que más importa es el segundo número: **la frecuencia que estima el PLL se dispara 5,7 Hz**, aunque la de la red no ha cambiado: para recuperar 30° en unos 50 ms, el PLL tiene que creer que la red va a otra frecuencia.

![Dos gráficas apiladas frente al tiempo, de 0 a 0,4 s, del SRF-PLL con ωn = 100 rad/s y ζ = 0,7. Arriba, el error de ángulo en grados (ángulo de la red menos ángulo del PLL): empieza en 60°, se anula en unos 50 ms tras pasar por −12°, vale cero hasta 0,2 s, salta a casi 30° cuando la red sufre un hueco al 50 % con un salto de fase de 30°, oscila hasta −9°, vuelve a cero en unos 100 ms y no se mueve cuando la tensión vuelve a 1 p.u. a los 0,35 s. Abajo, la frecuencia que estima el PLL: 50 Hz salvo dos picos, uno al arrancar y otro de casi 6 Hz al llegar el salto de fase, aunque la frecuencia de la red es siempre 50 Hz. Una franja sombreada marca el hueco, entre 0,2 y 0,35 s.](figures/25-pll-phase-jump.svg "El PLL ve un salto de fase como unos milisegundos de frecuencia falsa")

Un inversor que regule con esa frecuencia, o una protección de derivada de frecuencia (RoCoF) que la use sin filtrar, reacciona a un cortocircuito lejano como si la red se hundiera. Por eso los requisitos españoles miden la derivada de frecuencia en una **ventana móvil de 500 ms**. Y por eso la ganancia del PLL no se sube a voluntad: un PLL rápido sigue antes los saltos, pero también los armónicos y el ruido de la tensión; los reales llevan delante un filtro o un separador de secuencias.

## El lazo de corriente

Con el ángulo, el control fija la corriente. En ejes dq, el filtro sigue la ecuación del estator del capítulo 23 de *Máquinas*, con la red en lugar de la fuerza contraelectromotriz; en p.u., con L la reactancia del filtro y el transformador:

(L/ω0)·d(id)/dt = vinv,d − vd − R·id + L·iq  (L/ω0)·d(iq)/dt = vinv,q − vq − R·iq − L·id

Los términos ±L·i acoplan los ejes. El **desacoplo** los cancela sumando a la salida de cada PI la tensión de la red medida y el término cruzado; cada PI ve entonces una R-L, y Kp = (L/ω0)·ωc, Ki = R·ωc cancelan su polo y dejan un primer orden 1/(1 + s/ωc), como en el FOC del capítulo 24 de *Máquinas*.

![Diagrama de bloques del control de un inversor que sigue a la red. Las tensiones y corrientes medidas en el punto de conexión entran en el PLL, que da el ángulo y la frecuencia, y en Clarke y Park, que con ese ángulo dan vd, vq, id e iq. En la columna principal, de arriba abajo: las consignas de corriente (id* = P*/vd, ir* = Q*/vd o K·ΔU en un hueco, limitadas a la corriente máxima), dos PI que comparan consignas y medidas, el desacoplo que suma vd, vq y los términos ±L·i, Park inversa con el ángulo del PLL adelantado medio periodo, la modulación y los semipuentes, y el filtro L con el transformador hasta el punto de conexión.](figures/25-gfl-control.svg "Seguir a la red: el PLL da el ángulo, los PI fijan la corriente y la red pone la tensión")

Sin el desacoplo, cada escalón de la consigna de activa se cuela en el eje q como reactiva no pedida durante unos milisegundos, hasta que el PI de q la corrige; lo probarás en la simulación de «Con el ordenador», donde el lazo trabaja con el PLL de la sección anterior.

El lazo de corriente hace del inversor una **fuente de corriente**: decide la corriente y deja que la tensión la ponga la red. De ahí sale lo bueno (P y Q precisas, limitación de corriente inmediata) y lo problemático.

## Seguir a la red o formarla

### Grid-following: hace falta una red que seguir

El inversor que acabas de ver es un **inversor que sigue a la red** (*grid-following*, GFL): necesita una tensión que medir para engancharse y fija la corriente sobre ella. Es lo que llevan casi todos los inversores instalados, y funciona bien mientras la red sea **fuerte**: mientras su tensión apenas cambie con la corriente inyectada. La medida es la **relación de cortocircuito** (SCR): potencia de cortocircuito en el punto de conexión entre potencia del inversor. En p.u. de la base del inversor, la reactancia de la red es X = 1/SCR.

Imagina el inversor inyectando corriente en fase con la tensión del punto de conexión (cos φ = 1), detrás de una red de tensión E = 1 y reactancia X. La corriente I, en fase con **V**, cae en X a 90°, así que E² = V² + (X·I)², y la potencia es P = V·I = I·√(1 − X²·I²). Esa función tiene un máximo en I = 1/(X·√2), que da **P_máx = 1/(2X) = SCR/2**:

```python
def tension_pcc(p, scr):
    """Tensión del punto de conexión con cos φ = 1 detrás de X = 1/SCR (E = 1); None si no hay solución."""
    x = 1 / scr
    disc = 1 - 4 * (x * p) ** 2                 # de V⁴ − V² + X²P² = 0
    return math.sqrt((1 + math.sqrt(disc)) / 2) if disc >= 0 else None


print([round(tension_pcc(1.0, scr), 3) for scr in (10, 5, 3, 2)])  # => [0.995, 0.979, 0.934, 0.707]
v = tension_pcc(1.0, 3)
print(round(abs(complex(v, (1 / 3) * 1.0 / v)), 12))  # => 1.0
print(tension_pcc(1.0, 3) > 0.9, tension_pcc(1.0, 1.5))  # => True None
```

Con SCR = 10, inyectar la potencia nominal baja la tensión medio punto; con SCR = 3, casi siete; con SCR = 2, el inversor está en la punta de la curva, a 0,707, y con 1,5 **no existe** punto de funcionamiento. Es la misma nariz de las curvas PV del capítulo 11, vista desde el generador. Si el inversor ayuda con reactiva y mantiene su tensión en 1 p.u., el límite sube a P = SCR (la curva potencia-ángulo del capítulo 2 con δ = 90°): el control de tensión de los inversores no es un lujo en las redes débiles.

![Gráfica de la tensión en el punto de conexión frente a la potencia que inyecta un inversor con cos φ = 1, de 0 a 1,6 p.u., para relaciones de cortocircuito de 10, 5, 3, 2 y 1,5. Cada curva baja desde 1 p.u., cada vez más deprisa, hasta una punta en P = SCR/2 y V = 0,707 p.u., donde se dobla hacia atrás (la rama inferior, discontinua, no es un punto de trabajo estable). Con SCR = 10 apenas baja de 1; con SCR = 2 la punta cae justo en la potencia nominal, marcada con una línea vertical; con SCR = 1,5, en 0,75 p.u.](figures/25-weak-grid.svg "Con cos φ = 1, un inversor no puede entregar más de SCR/2: en una red débil se queda sin curva")

El límite dinámico llega antes: en una red débil, la corriente del inversor mueve la tensión que mide su propio PLL, y PLL, lazo de corriente y red pueden oscilar con SCR de 2 o 3. Por eso la resolución de la CNMC de 27 de junio de 2024, que fija los criterios de capacidad de acceso, incluye un criterio de potencia de cortocircuito para los parques, con un mínimo que fija la propia CNMC; en un nudo débil, la capacidad se acaba antes que lo que cabría por los cables, una de las razones de las colas de acceso de renovables.

### Grid-forming: una fuente de tensión, como un alternador

Un **inversor que forma la red** (*grid-forming*, GFM) **fija su propia tensión** (módulo y ángulo) detrás de su impedancia, como un alternador, y deja que la corriente la decida la red. Su frecuencia no sale de un PLL sino de un **estatismo**, ω = ω0 + m·(P0 − Pf), donde Pf es la potencia que entrega, filtrada con una constante de tiempo τ. Si la red le pide más potencia, su frecuencia baja, su ángulo se retrasa y la potencia se reparte entre todos como se reparte entre alternadores (capítulo 22).

Lo interesante sale al derivar. De ω = 1 + m·(P0 − Pf) y τ·dPf/dt = P − Pf, en p.u.:

(τ/m)·dω/dt = P0 − P − (1/m)·(ω − 1)

Es la **ecuación de oscilación** del capítulo 20, 2H·dω/dt = Pm − Pe − D·Δω, con **2H = τ/m** y D = 1/m. Un inversor con un 5 % de estatismo y un filtro de 0,5 s se comporta, visto desde la red, como un alternador con H = 5 s: tiene **inercia**, aunque no gire nada. La simulación lo comprueba con un inversor GFM entregando 0,5 p.u. detrás de 0,3 p.u. de reactancia, cuando la frecuencia de la red cae con una rampa de 1 Hz/s durante medio segundo:

```python
def rk4(f, x, h):
    k1 = f(x)
    k2 = f([a + h / 2 * b for a, b in zip(x, k1)])
    k3 = f([a + h / 2 * b for a, b in zip(x, k2)])
    k4 = f([a + h * b for a, b in zip(x, k3)])
    return [a + h / 6 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip(x, k1, k2, k3, k4)]


def gfm(m=0.05, tau=0.5, x=0.3, p0=0.5, oscilacion=False, t_fin=3.0, h=1e-3):
    """Potencia de un GFM contra una red cuya frecuencia baja 1 Hz/s entre 0,5 y 1 s."""
    pe = lambda d: math.sin(d) / x
    estado = [math.asin(p0 * x), 1.0 if oscilacion else p0]
    traza = []
    for k in range(round(t_fin / h)):
        t = k * h
        w_red = 1 - min(max(t - 0.5, 0.0), 0.5) / 50
        if oscilacion:      # 2H·dω/dt = P0 − P − D·Δω, con 2H = τ/m y D = 1/m
            f = lambda s: [(s[1] - w_red) * W0, (p0 - pe(s[0]) - (s[1] - 1) / m) / (tau / m)]
        else:               # estatismo con la potencia filtrada
            f = lambda s: [(1 + m * (p0 - s[1]) - w_red) * W0, (pe(s[0]) - s[1]) / tau]
        estado = rk4(f, estado, h)
        traza.append(pe(estado[0]))
    return traza


a, b = gfm(), gfm(oscilacion=True)
print(max(abs(x - y) for x, y in zip(a, b)) < 1e-9)  # => True
print(round(a[999], 3), round(a[-1], 3))  # => 0.892 0.699
```

Las dos formas dan la misma trayectoria. Al final de la rampa, el GFM entrega 0,892 p.u.: la parte **inercial**, 2H·(df/dt)/f0 = 10·(1/50) = 0,2 p.u., más lo que ya ha dado el estatismo. Con la frecuencia quieta en 49,5 Hz, queda el estatismo: 0,5 + 0,01/0,05 = 0,7 p.u. Un GFL sigue en su consigna de 0,5; puede **emular** inercia midiendo la derivada de la frecuencia, pero entonces depende de esa medida y de sus saltos falsos.

Nada sale gratis. La energía de esa inercia sale del lado de continua: un inversor fotovoltaico a plena potencia no tiene 0,2 p.u. más que dar, y una batería sí. Y como el GFM no fija su corriente, en un cortocircuito el control tiene que limitarla (con una impedancia virtual o pasando a controlar corriente), porque los semiconductores no aguantan lo que un alternador. En España, el Real Decreto 1064/2026 (BOE de 27 de noviembre de 2026, en vigor desde el 1 de enero de 2027) permite que los módulos de almacenamiento tengan capacidad *grid forming* de forma voluntaria y encarga al operador del sistema una especificación técnica sobre ella.

## La corriente de falta

En un cortocircuito cercano, un alternador da unas 1/X''d = 5 veces su corriente nominal (capítulo 13). Un inversor da lo que le deje su limitador: sus semiconductores se destruyen en microsegundos si pasan de su límite. En este libro el modelo es **1,1 veces la nominal**, el factor k que pandapower usa para los convertidores como fuentes de corriente en el cálculo de cortocircuito (`generator_type="current_source"`, con la IEC 60909-0:2016 como referencia). La Orden TED/749/2020 exige a los parques una capacidad de corriente aparente de **al menos la nominal** durante la perturbación.

Esa corriente pequeña tiene consecuencias directas para las protecciones de sobreintensidad del capítulo 17:

- Una falta alimentada solo por inversores (una isla) da poco más que la nominal: un relé 51 ajustado por encima de la carga **no la distingue** de un pico de consumo.
- En un alimentador con fotovoltaica, la planta entre la subestación y la falta reduce la corriente que ve el relé de cabecera (se «ciega»), y una falta en un alimentador vecino hace circular corriente de la planta hacia atrás por el relé del propio. El capítulo 28 lo calcula.
- La protección de distancia (capítulo 18) ve impedancias raras: el ángulo de la corriente del inversor lo decide el control, no una reactancia.

Lo que sí exige la norma es **qué corriente** dar durante el hueco. En España, un módulo de parque eléctrico de tipo B, C o D tiene que inyectar corriente reactiva de secuencia directa proporcional a la caída de tensión, ΔI1 = K·ΔU1, con K ajustable entre 2 y 6 y **3,5 por defecto**, saturada en ±0,9 p.u., y además corriente activa hasta la nominal si el recurso primario lo permite. Debe empezar en 20 ms como mucho y alcanzar el valor pedido en menos de 50 ms (Orden TED/749/2020, anexo I, apartado 2.3.1 y figura 8). Con prioridad a la reactiva y el total limitado a la nominal:

```python
def corriente_hueco(u, k=3.5, i_lim=0.9, i_max=1.0):
    """(id, ir) en un hueco: reactiva K·ΔU saturada en i_lim; activa con lo que quede hasta i_max."""
    ir = min(max(k * (1.0 - u), -i_lim), i_lim)
    return math.sqrt(i_max**2 - ir**2), ir


print([round(corriente_hueco(u)[1], 3) for u in (0.95, 0.85, 0.7, 0.5)])  # => [0.175, 0.525, 0.9, 0.9]
i_d, ir = corriente_hueco(0.5)
print(round(i_d, 3), round(0.5 * i_d, 3))  # => 0.436 0.218
```

Con K = 3,5, la reactiva se satura en cuanto la tensión baja del 74 %; en un hueco al 50 %, la corriente activa cae a 0,436 y el inversor entrega el 22 % de su potencia. El resto se queda en el lado de continua: o el control de los paneles deja de extraerla (se aleja del punto de máxima potencia del capítulo 28 de *Electrónica de potencia*) o una resistencia de frenado la quema; si no, el bus de continua sube y el inversor se desconecta por sobretensión.

## Lo que exige la conexión

Lo que el alternador hacía gratis, más la reactiva y los huecos, está escrito en una cadena de normas. Esta sección sale de los textos oficiales (BOE y Diario Oficial de la UE), consultados en diciembre de 2026.

**El reglamento europeo.** El Reglamento (UE) 2016/631 de la Comisión, de 14 de abril de 2016, «que establece un código de red sobre requisitos de conexión de generadores a la red» (el **RfG**, *Requirements for Generators*), se aplica desde abril de 2019 a los generadores nuevos. Distingue **módulos de generación síncronos** y **módulos de parque eléctrico** (los conectados con electrónica de potencia o de forma asíncrona) y los clasifica en tipos A a D por capacidad y tensión de conexión; fija los topes de los umbrales y cada país elige los suyos:

| Tipo | Umbral en el RfG (Europa continental, como máximo) | España (Real Decreto 647/2020, art. 8) |
|---|---|---|
| A | desde 0,8 kW | de 0,8 kW a 100 kW |
| B | 1 MW | más de 100 kW y hasta 5 MW |
| C | 50 MW | más de 5 MW y hasta 50 MW |
| D | 75 MW, o conexión a 110 kV o más | más de 50 MW, o conexión a 110 kV o más |

**El desarrollo español.** El Real Decreto 647/2020 fija umbrales y procedimiento; la **Orden TED/749/2020**, de 16 de julio (BOE de 1 de agosto de 2020), los requisitos técnicos (anexo I, generadores), modificada por la Orden TED/82/2026 (que, entre otras cosas, extiende el perfil de huecos a los parques de tipo A); y la **NTS** (*Norma técnica de supervisión de la conformidad de los módulos de generación de electricidad según el Reglamento UE 2016/631*) dice cómo se demuestra cada requisito. La NTS no va en el BOE: la publica REE en su web (versión 2.1, de julio de 2021, con anexos posteriores). El RD 1064/2026 lo complementa para las instalaciones nuevas desde 2027.

Algunos valores de la Orden TED/749/2020 para el sistema peninsular:

| Requisito | Valor | Dónde |
|---|---|---|
| Frecuencia 47,5–48,5 Hz | 30 min sin desconectarse | Anexo I, tabla 1 |
| Frecuencia 48,5–51 Hz | ilimitado | Anexo I, tabla 1 |
| Frecuencia 51–51,5 Hz | 30 min | Anexo I, tabla 1 |
| Derivada de frecuencia (RoCoF) | soportar 2 Hz/s, medida en una ventana móvil de 500 ms | Anexo I, 1.2 |
| Reducción de potencia por sobrefrecuencia (MRPFL-O) | desde 50,2 Hz, con estatismo del 5 % | Anexo I, 1.3 |
| Reactiva de parques B y C de menos de 15 MW | Q/Pmax entre −0,3 y +0,3, según la tensión (0,95–1,05 p.u.) | Anexo I, 2.3.2.2 y figura 12 |
| Huecos (parques de menos de 110 kV) | seguir conectado por encima de 0,05 p.u. hasta 0,2 s y de una rampa hasta 0,85 p.u. en 1,5 s | Anexo I, 3.1.1 y figura 14 |

El MRPFL-O es un estatismo solo hacia abajo: por encima de 50,2 Hz (sobra generación), el módulo reduce su potencia en proporción al exceso de frecuencia:

```python
def mrpfl_o(f, p_ref=1.0, umbral=50.2, estatismo=0.05):
    """Potencia tras la respuesta a sobrefrecuencia (Orden TED/749/2020, anexo I, 1.3)."""
    if f <= umbral:
        return p_ref
    return max(0.0, p_ref - (f - umbral) / 50 / estatismo * p_ref)


print([round(mrpfl_o(f), 2) for f in (50.1, 50.2, 50.5, 51.0, 51.5)])  # => [1.0, 1.0, 0.88, 0.68, 0.48]
```

A 51 Hz, un parque que daba su potencia máxima baja al 68 %, sin que nadie se lo ordene: la defensa contra el exceso de generación cuando un área exportadora se separa del resto.

![Gráfica de la tensión en el punto de conexión frente al tiempo, de 0 a 2 s, con los perfiles mínimos de huecos de tensión de la Orden TED/749/2020 para conexiones por debajo de 110 kV. El perfil de los módulos de parque eléctrico (figura 14 de la Orden) baja a 0,05 p.u. en t = 0 y se queda ahí hasta 0,2 s, sube en rampa recta hasta 0,85 p.u. en 1,5 s y sigue en 0,85. El de los módulos síncronos (figura 13), en otro color, está en 0,05 p.u. hasta 0,15 s, salta a 0,7 p.u. hasta 0,5 s y sube en rampa hasta 0,85 p.u. en 1,5 s. Por encima de las curvas, el módulo tiene que seguir conectado. Un hueco de ejemplo al 50 % durante 250 ms, en trazo discontinuo, queda por encima del perfil de los parques.](figures/25-frt-profile.svg "Por encima de la curva, prohibido desconectarse: el parque tiene que aguantar casi cero voltios durante 200 ms")

El perfil de huecos da la vuelta a la lógica antigua, en la que el inversor se desconectaba ante cualquier hueco por seguridad. Con mucha generación por inversores, un cortocircuito en la red de transporte, despejado en 100 ms, desconectaría de golpe miles de megavatios repartidos por toda la zona donde se nota el hueco: una falta normal convertida en una pérdida de generación mayor que la mayor central. Ahora se exige aguantar el hueco e inyectar reactiva mientras dura.

## Con el ordenador

Junta el PLL, el lazo de corriente con su desacoplo y la consigna de hueco de la Orden. El control muestrea a 10 kHz y el filtro se integra en ejes fijos αβ con pasos de 10 µs, porque el inversor no conoce el ángulo verdadero de la red, solo el de su PLL. La red sufre un hueco al 50 % con un salto de fase de −20° entre 0,1 y 0,25 s; antes, el inversor entrega 1 p.u. La tensión calculada se aplica con el ángulo adelantado medio periodo (θ̂ + ω·Ts/2), porque el PWM la mantiene todo el periodo.

```python
def park_inv(d, q, theta):
    return d * math.cos(theta) - q * math.sin(theta), d * math.sin(theta) + q * math.cos(theta)


def inversor_en_hueco(t_fin=0.3, ts=1e-4, sub=10, l=0.15, r=0.005, wc=1000.0, signo=1.0):
    pll = Pll()
    pll.kp, pll.ki = signo * pll.kp, signo * pll.ki
    kp, ki = l / W0 * wc, r * wc
    i_al = i_be = int_d = int_q = 0.0
    activo, traza = False, []
    for k in range(round(t_fin / ts)):
        t = k * ts
        amp, salto = (0.5, math.radians(-20)) if 0.1 <= t < 0.25 else (1.0, 0.0)
        th = pll.theta
        vd, vq = pll.paso(*red(t, amp, salto), ts)
        u = math.hypot(vd, vq)
        activo = activo or u < 0.85                  # Vmin = 0,85 p.u.
        ref_d, ir = corriente_hueco(u) if activo else (1.0, 0.0)
        i_d, i_q = park(i_al, i_be, th)
        e_d, e_q = ref_d - i_d, -ir - i_q
        int_d += ki * e_d * ts
        int_q += ki * e_q * ts
        v_al, v_be = park_inv(vd + kp * e_d + int_d - l * i_q, vq + kp * e_q + int_q + l * i_d,
                              th + W0 * ts / 2)
        for j in range(sub):
            g_al, g_be = clarke(*red(t + j * ts / sub, amp, salto))
            i_al += (v_al - g_al - r * i_al) * W0 / l * ts / sub
            i_be += (v_be - g_be - r * i_be) * W0 / l * ts / sub
        theta_red = W0 * (t + ts) + salto              # P y Q en los ejes de la red verdadera
        gd, gq = park(*clarke(*red(t + ts, amp, salto)), theta_red)
        rd, rq = park(i_al, i_be, theta_red)
        traza.append((t + ts, gd * rd + gq * rq, gq * rd - gd * rq, math.hypot(rd, rq)))
    return traza


traza = inversor_en_hueco()
t90 = next(t for t, p, q, i in traza if t > 0.1 and q >= 0.9 * 0.45)
print(round((t90 - 0.1) * 1000, 1), "ms")  # => 8.4 ms
print(round(traza[1999][1], 2), round(traza[1999][2], 2))  # => 0.22 0.45
print(round(max(i for *_, i in traza), 2), round(traza[-1][1], 2))  # => 1.0 1.0
```

La reactiva llega al 90 % de su valor (0,45 p.u.: 0,9 p.u. de corriente con media tensión) en 8,4 ms, dentro de los 50 ms de la Orden; la corriente no pasa de la nominal, y al volver la tensión el inversor recupera su potencia. Prueba tú: lleva ωn del PLL a 300 y a 30 rad/s y mira cuánta activa «falsa» aparece en los primeros milisegundos del salto (la mezcla de ejes del error de ángulo); cambia K a 2 y a 6; y quita el desacoplo (los términos ∓L·i) para ver la reactiva no pedida al cambiar la consigna.

## Avería

En la puesta en servicio de un parque fotovoltaico, con la consigna de 1 p.u. de activa, el registrador del punto de conexión muestra:

| Magnitud | Valor |
|---|---|
| Tensión en el punto de conexión | 1,00 p.u., 50,00 Hz |
| Corriente del inversor | 1,00 p.u. |
| Potencia activa | **−1,00 p.u.** (absorbe) |
| Potencia reactiva | 0,00 |
| vd medida por el control | **−1,00 p.u.** |

El PLL está enganchado (frecuencia estable, vq = 0) y la corriente es la pedida, pero el inversor absorbe en lugar de entregar.

<details class="ej" markdown="1">
<summary>Solución</summary>

El dato que lo delata es vd = −1: el PLL está enganchado a **180°** de la red. Un SRF-PLL tiene dos puntos donde vq = 0: con el eje d sobre la tensión (vd = +V) y con el eje d en sentido contrario (vd = −V). Con la ganancia del PI con el signo correcto, el primero es estable y el segundo inestable; si el signo está cambiado (una fase de medida invertida o un signo mal en el código, por ejemplo al cambiar de convenio de Park), se intercambian. El control fija id = 1 en sus ejes, que apuntan al revés, y la corriente sale en contrafase: el inversor carga desde la red. Con la simulación del capítulo:

```python
traza = inversor_en_hueco(t_fin=0.5, signo=-1.0)
print(round(traza[-1][1], 2))  # => -1.0
```

En la simulación, el PLL arranca alineado con la red, justo en el equilibrio que con el signo cambiado es inestable; el hueco lo saca de ahí y acaba en el otro, con la potencia invertida. La corrección es el signo del PI (o la secuencia de las fases medidas). Los controles reales comprueban que vd sea positiva al engancharse y no dejan cerrar el contactor si no lo es, precisamente por esto.
</details>

## Resumen

- Un inversor es una fuente de tensión controlada detrás de una inductancia; su control fija la corriente en ejes dq alineados con la red: id da la activa e iq la reactiva.
- El SRF-PLL lleva vq a cero con un PI. Su ganancia es proporcional a la tensión (lento en los huecos) y un salto de fase le hace ver unos milisegundos de frecuencia falsa: por eso la RoCoF se mide en ventanas de 500 ms.
- El lazo de corriente es el de un motor: PI que cancela el polo R-L y desacoplo de los términos ±L·i.
- Un inversor que sigue a la red (GFL) necesita una red fuerte: con cos φ = 1 no entrega más de SCR/2, y su control se complica con SCR de 2 o 3.
- Un inversor que forma la red (GFM) fija su tensión con un estatismo sobre la potencia filtrada, que equivale a la ecuación de oscilación con 2H = τ/m: inercia sintética, si el lado de continua tiene la energía.
- La corriente de falta de un inversor es poco más que la nominal (1,1 en este libro), frente a unas cinco veces en un alternador.
- El RfG clasifica los generadores en tipos A a D; en España, el RD 647/2020 fija los umbrales, la Orden TED/749/2020 los requisitos (2 Hz/s, MRPFL-O desde 50,2 Hz con el 5 %, huecos de 0,05 p.u. durante 0,2 s, reactiva con K = 3,5) y la NTS cómo se comprueban.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un inversor con un PLL de ωn = 100 rad/s se conecta a un punto de la red con un 20 % de tensión durante un hueco. ¿Qué pasa con la dinámica del PLL y por qué?</summary>

La ganancia del lazo del SRF-PLL es proporcional a la amplitud de la tensión, porque el error que mide es vq ≈ V·ε. Con las ganancias calculadas para V = 1, a V = 0,2 los parámetros efectivos son ωn' = ωn·√0,2 ≈ 45 rad/s y ζ' = ζ·√0,2 ≈ 0,31: el PLL se vuelve más de dos veces más lento y mucho menos amortiguado, con oscilaciones al seguir un salto de fase. La Orden TED/749/2020 lo reconoce: por debajo de 0,2 p.u. permite bloquear la electrónica de potencia (nota de la figura 8).
</details>

<details class="ej" markdown="1">
<summary>2. Un parque de 30 MW se conecta en un punto con 75 MVA de potencia de cortocircuito. ¿Puede entregar su potencia con cos φ = 1? ¿Qué cambia si sostiene la tensión con reactiva?</summary>

SCR = 75/30 = 2,5, así que P_máx = SCR/2 = 1,25 p.u.: los 30 MW caben, pero con la tensión en

```python
print(round(tension_pcc(1.0, 2.5), 3))  # => 0.894
```

más de un 10 % por debajo, fuera de lo admisible. Si el parque mantiene su tensión en 1 p.u. con reactiva, la potencia es sen δ/X = 2,5·sen δ: 1 p.u. sale con δ = 23,6° y el límite estático sube a 2,5 p.u. La reactiva necesaria, con la cuenta del capítulo 2, es Q = (V² − V·E·cos δ)/X = 2,5·(1 − cos 23,6°) = 0,21 p.u., dentro del ±0,3·Pmax que exige la Orden. Con SCR = 2,5, lo que de verdad preocupa al gestor de red es la estabilidad del control, no este límite estático.
</details>

<details class="ej" markdown="1">
<summary>3. El operador de un sistema aislado (una isla) quiere que una batería de 20 MW aporte la inercia de un grupo diésel de H = 4 s y 20 MVA. Como GFM, con estatismo del 4 %, ¿qué constante de tiempo de filtro necesita? ¿Qué potencia extra tiene que dar ante una RoCoF de 1 Hz/s?</summary>

De 2H = τ/m: τ = 2H·m = 2·4·0,04 = 0,32 s. La potencia inercial es 2H·(df/dt)/f0 = 8·(1/50) = 0,16 p.u.: 3,2 MW mientras dure la rampa, más el estatismo, Δf/(50·m) = 0,5 p.u. por cada hercio de caída. Si la batería ya da 18 MW, solo le quedan 2: un GFM necesita **margen** de potencia y de corriente, y en una isla donde es él quien fija la frecuencia, sin margen no la sostiene nadie.
</details>
