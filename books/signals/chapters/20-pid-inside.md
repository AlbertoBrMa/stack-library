# El PID por dentro

El controlador proporcional del capítulo 18 tenía dos defectos que no se arreglan con más ganancia: deja un error en régimen y, cuanto más se sube para reducirlo, peor se porta el lazo. El controlador que los resuelve es el más usado de la industria, con mucha diferencia: el **PID**, que suma una acción **proporcional** al error, otra a su **integral** y otra a su **derivada**. Está en el termostato de un horno de reflujo, en el control de vuelo de un dron, en el lazo de velocidad de un motor y, con otro nombre, en la red de compensación tipo III del capítulo 19 de *Electrónica de potencia*.

Este capítulo lo desmonta pieza a pieza sobre la planta térmica de referencia: qué hace cada acción y por qué, qué problema crea cada una (la integral se **satura**, la derivada **amplifica el ruido** y da **patadas** con los cambios de consigna) y cómo se resuelve, cómo se ve el PID en frecuencia, las **formas** en que lo escriben los fabricantes y la **ponderación de la consigna**. Termina con un PID de referencia en C, en coma flotante, que se prueba contra la planta simulada. Cómo elegir los números lo explica el capítulo 22, y cómo llevarlo a un microcontrolador con enteros y un periodo de muestreo, el 24.

## Tres acciones, tres preguntas

Un PID mira el error e(t) = r(t) − y(t) de tres maneras, y cada una responde a una pregunta:

- **Proporcional**: ¿cuánto error hay **ahora**? Empuja en proporción.
- **Integral**: ¿cuánto error se ha **acumulado**? Empuja mientras quede algo, por pequeño que sea, y no para hasta anularlo.
- **Derivada**: ¿hacia dónde **va** el error? Frena si se está cerrando deprisa, empuja si se está abriendo.

En la **forma estándar** (la de la norma ISA y la de casi todos los libros de control de procesos):

u(t) = Kp · [ e(t) + (1/Ti)·∫e dt + Td·de/dt ]

con tres parámetros: la **ganancia proporcional** Kp (en unidades de la salida por unidades del error: W/K en la planta térmica), el **tiempo integral** Ti y el **tiempo derivativo** Td, los dos en segundos. La otra forma habitual, la **paralela**, usa tres ganancias independientes, u = Kp·e + Ki·∫e + Kd·de/dt, con Ki = Kp/Ti y Kd = Kp·Td. Es la misma ecuación; los tiempos se entienden mejor, como verás enseguida.

![Diagrama de bloques del PID en forma paralela. El error e entra por la izquierda y se reparte en tres ramas. La de arriba es la proporcional, un bloque Kp. La del medio es la integral, un bloque con Kp/Ti y el símbolo de la integral. La de abajo es la derivada, un bloque Kp·Td·d/dt con un filtro de primer orden de constante Td/N. Las tres salidas entran con signo más en un sumador cuya salida es el mando u, que pasa por un bloque de saturación entre 0 y 10 W antes de llegar a la planta como la potencia P.](figures/20-pid-structure.svg "El PID: tres ramas en paralelo que se suman, y el actuador que se satura")

## Un PID para experimentar

Para ver cada acción por separado hace falta la planta en lazo cerrado y un PID completo. La planta es la del capítulo 18, con el disipador y el sensor como dos primeros órdenes y el actuador limitado entre 0 y 10 W; el PID es una clase que se llama en cada paso de simulación con la consigna, la medida y el paso de tiempo. Sus detalles (la derivada sobre la medida y filtrada, el *anti-windup*, el peso b) se explican en las secciones que vienen; de momento, basta con ver que cada término es una línea:

```python
import math

RTH, C_TH, TAU_S, T_AMB, P_LIM = 5.0, 60.0, 15.0, 25.0, 10.08   # la planta térmica (capítulo 18)

def simular(control, t_fin=3000.0, dt=0.1, ref=50.0, t0=T_AMB, ventilador=None):
    """Lazo cerrado con la planta térmica; ref, número o función del tiempo. Devuelve (t, T, Tmedida, P)."""
    t_dis = t_sen = t0
    rth = RTH
    salida = []
    for n in range(round(t_fin / dt)):
        t = n * dt
        if ventilador is not None and t >= ventilador:
            rth = 3.5                                   # se enciende un ventilador
        r = ref(t) if callable(ref) else ref
        p = min(max(control(r, t_sen, dt), 0.0), P_LIM)
        t_dis += dt * (p - (t_dis - T_AMB) / rth) / C_TH
        t_sen += dt * (t_dis - t_sen) / TAU_S
        salida.append((t + dt, t_dis, t_sen, p))
    return salida

class PID:
    """Forma estándar: u = Kp·(b·r − y) + I + D, con la derivada sobre la medida, filtrada."""

    def __init__(self, kp, ti=math.inf, td=0.0, n=10.0, b=1.0, i0=0.0, antiwindup=True):
        self.kp, self.ti, self.td, self.n, self.b = kp, ti, td, n, b
        self.antiwindup = antiwindup
        self.i, self.d, self.y_previa = i0, 0.0, None

    def __call__(self, r, y, dt):
        e = r - y
        if self.td > 0 and self.y_previa is not None:          # D: −Kp·Td·dy/dt, filtrada
            tf = self.td / self.n
            self.d = (tf * self.d - self.kp * self.td * (y - self.y_previa)) / (tf + dt)
        self.y_previa = y
        u = self.kp * (self.b * r - y) + self.i + self.d          # P + I + D
        satura = (u > P_LIM and e > 0) or (u < 0 and e < 0)
        if not (self.antiwindup and satura):                    # I: no acumula si satura
            self.i += self.kp * dt / self.ti * e
        return u
```

El experimento de referencia de este capítulo es pequeño, para que el actuador no se sature y se vea la dinámica del controlador, no la del límite. La planta parte del régimen a 48 °C (4,6 W); a los 100 s, la consigna sube a 50 °C; a los 1500 s, se enciende el ventilador del capítulo 18, que baja Rth a 3,5 K/W y es una perturbación que el lazo tiene que corregir. De cada respuesta interesan cinco números: el pico tras el escalón de consigna, el tiempo de establecimiento (cuando la medida entra para siempre en ±0,04 K, el 2 % del escalón), el valor justo antes del ventilador, el hueco que abre el ventilador y el valor final.

```python
def ensayo(control):
    """Escalón de consigna 48 → 50 °C a los 100 s y ventilador a los 1500 s, desde el régimen."""
    r = simular(control, ref=lambda t: 48.0 if t < 100 else 50.0, t0=48.0, ventilador=1500.0)
    sube = [x for x in r if 100 < x[0] < 1500]
    baja = [x for x in r if x[0] >= 1500]
    pico = max(x[2] for x in sube)
    asentado = max(x[0] for x in sube if abs(x[2] - 50) > 0.04) - 100
    hueco = min(x[2] for x in baja)
    return round(pico, 2), round(asentado), round(sube[-1][2], 2), round(hueco, 2), round(r[-1][2], 2)
```

## La acción proporcional

Con solo la acción proporcional, el PID es el controlador del capítulo 18, con un añadido: el término `i0`, una potencia fija que se suma siempre. En la jerga, el **reset manual** o *bias*: si sabes que a 48 °C hacen falta 4,6 W, se los das de partida y la acción proporcional solo corrige alrededor. Con Kp = 2 W/K:

```python
print(ensayo(PID(kp=2.0, i0=4.6)))  # => (49.9, 1400, 49.82, 48.85, 48.89)
```

El escalón de 2 K solo sube 1,82 K (con un pequeño pico de 49,9 °C por el camino): se queda en 49,82 °C, con un error de 0,18 K, que es 2 K/(1 + Kp·K) = 2/11. El reset manual solo anula el error en el punto para el que se calculó (48 °C, sin ventilador); en cualquier otro, vuelve el error del capítulo 18. Con el ventilador, la medida cae a 48,85 °C y se queda en 48,89 °C: le faltan 2,1 W que la acción proporcional solo puede sacar del error.

Se podría actualizar el reset a mano cada vez que algo cambiara, que es lo que hacía el operario de una planta química en los años treinta: mirar el error que quedaba y retocar el *bias* hasta anularlo. La acción integral automatiza exactamente eso.

## La acción integral

La integral acumula el error: I(t) = (Kp/Ti)·∫e dt. Mientras haya error positivo, crece; si el error cambia de signo, decrece. La propiedad que la hace imprescindible es de régimen permanente, y no depende de ningún modelo: **si el lazo se asienta, el error es cero**. Que se asiente significa que todo está quieto, la salida del integrador también; y la salida de un integrador solo está quieta si su entrada, el error, vale cero. Da igual que haya un ventilador, que cambie el ambiente o que la ganancia de la planta sea otra: el integrador busca solo la potencia que haga falta.

El **tiempo integral** Ti tiene una lectura sencilla: con un error constante e₀, la acción proporcional da Kp·e₀ desde el primer instante y la integral crece a razón de Kp·e₀/Ti por segundo, así que en Ti segundos ha sumado otro tanto. Ti es lo que tarda la integral en **repetir** la acción proporcional; por eso algunos controladores industriales lo dan en «repeticiones por minuto» (1/Ti, con Ti en minutos). Un Ti pequeño es una integral agresiva.

```python
print(ensayo(PID(kp=2.0, ti=120.0, i0=4.6)))  # => (50.33, 262, 50.0, 49.15, 50.0)
print(ensayo(PID(kp=2.0, ti=40.0, i0=4.6)))  # => (50.93, 303, 50.0, 49.27, 50.0)
```

Con Ti = 120 s, el PI llega a 50,00 °C, se pasa 0,33 K (un 17 % del escalón) y se asienta en unos 260 s. El ventilador abre un hueco de 0,85 K y el integrador lo cierra en unos cinco minutos: al final, 50,00 °C con Rth de 3,5 K/W, sin que nadie haya recalculado nada. Con Ti = 40 s, la integral es tres veces más rápida: el hueco del ventilador es menor (0,73 K) y se cierra antes, pero el escalón de consigna se pasa 0,93 K (un 46 %) y rebota. Es el precio de la integral, y tiene una explicación en frecuencia: un integrador retrasa 90° la fase a todas las frecuencias, y un Ti pequeño lleva ese retraso hasta la frecuencia de cruce, donde se come el margen (capítulo 21).

![Gráfica de tres respuestas de la temperatura medida frente al tiempo, de 0 a 3000 s, con el eje vertical de 48 a 51 °C. A los 100 s la consigna sube de 48 a 50 °C, y a los 1500 s se enciende un ventilador. Con solo acción proporcional, Kp de 2 W/K, la temperatura sube hasta 49,8 °C y se queda por debajo de la consigna; con el ventilador cae a 48,85 °C y no se recupera. Con el PI de Kp 2 W/K y Ti de 120 s, llega a 50 °C con una sobreoscilación de 0,33 K y se asienta; con el ventilador cae a 49,15 °C y vuelve a 50 °C en unos cinco minutos. Con el PID de Kp 4 W/K, Ti 120 s y Td 10 s, la sobreoscilación baja a 0,16 K y el hueco del ventilador es la mitad, hasta 49,57 °C.](figures/20-p-pi-pid.svg "Proporcional, PI y PID ante un escalón de consigna y un ventilador")

## La saturación del integrador

La integral tiene un vicio que el proporcional no tiene: **memoria**. Mientras el actuador está saturado, el lazo está abierto (capítulo 18), el error no baja tan deprisa como el controlador espera, y el integrador sigue acumulando. Cuando por fin la salida llega a la consigna, el integrador está cargado con todo ese error acumulado, y para descargarse necesita error del signo contrario: la salida tiene que pasarse. Es la **saturación del integrador**, *integrator windup*, la misma que daba 7,9 V en el arranque del buck del capítulo 19 de *Potencia*. Con el arranque en frío de la planta térmica, de 25 a 50 °C, y el PI de antes:

```python
sin_aw = simular(PID(kp=2.0, ti=120.0, antiwindup=False), t_fin=2500.0)
con_aw = simular(PID(kp=2.0, ti=120.0), t_fin=2500.0)
print([(round(max(x[2] for x in r), 2), round(max(x[1] for x in r), 2)) for r in (sin_aw, con_aw)])  # => [(60.8, 61.1), (50.0, 50.0)]
```

Sin protección, la medida llega a **60,8 °C** y el disipador a 61,1 °C, por encima de la consigna máxima de seguridad del libro, con una consigna de 50. Durante los primeros minutos, el controlador pedía mucho más de los 10 W que hay, y la integral se fue llenando de un error que la potencia no podía corregir. Con la protección más sencilla, la **integración condicional** (no integrar mientras el actuador esté saturado y el error empuje hacia fuera de la saturación, que es lo que hace la línea `if not (self.antiwindup and satura)`), el pico se queda en 50,0 °C.

![Gráfica de la temperatura medida frente al tiempo en el arranque en frío, de 0 a 2500 s, con la consigna en 50 °C. Las dos curvas suben juntas desde 25 °C con la potencia saturada a 10 W. La del PI sin protección se pasa de la consigna hasta 60,8 °C hacia los 400 s y vuelve despacio a 50 °C. La del PI con integración condicional llega a 50 °C sin pasarse. Debajo, la potencia: el PI con protección sale de la saturación hacia los 170 s y baja a unos 5 W; el PI sin protección sigue a 10 W hasta casi los 400 s, mucho después de cruzar la consigna, y luego cae hasta 1,5 W mientras el integrador se vacía.](figures/20-windup.svg "Saturación del integrador en el arranque en frío, con y sin integración condicional")

La integración condicional no es la única cura, ni siempre la mejor: el **cálculo hacia atrás** (*back-calculation*), que descarga el integrador en proporción a lo que el actuador se queda corto, y la **limitación de la integral** a un rango, son las otras dos clásicas. El capítulo 24 las compara en el PID digital; aquí basta con la idea: el integrador no debe acumular un error que el actuador no puede corregir.

La saturación también aparece donde no se espera. Un lazo de velocidad que tiene el motor bloqueado, un horno con la puerta abierta, un lazo apagado con el integrador vivo (el modo manual del capítulo 24): en todos, el integrador crece sin que la salida responda, y al volver la normalidad hay un golpe. Cualquier integrador necesita una regla para cuando el lazo está abierto.

## La acción derivativa

La derivada mira la tendencia: si el error está bajando deprisa, Kp·Td·de/dt es negativo y resta empuje antes de llegar. Con un desarrollo de Taylor se ve qué hace: e(t + Td) ≈ e(t) + Td·de/dt, así que Kp·(e + Td·de/dt) es la acción proporcional aplicada al error **previsto dentro de Td segundos**. Es una predicción lineal, y por eso amortigua: frena antes de llegar, y el lazo se pasa menos. Con amortiguamiento de sobra, se puede subir Kp:

```python
print(ensayo(PID(kp=4.0, ti=120.0, i0=4.6)))  # => (50.28, 140, 50.0, 49.47, 50.0)
print(ensayo(PID(kp=4.0, ti=120.0, td=10.0, i0=4.6)))  # => (50.16, 232, 50.0, 49.57, 50.0)
```

Doblar Kp con el mismo Ti ya ayuda: el PI de 4 W/K rechaza mejor el ventilador (el hueco baja de 0,85 a 0,53 K) y, con esta planta, hasta se pasa menos (0,28 K), porque la proporcional crece respecto a la integral. Añadiendo Td = 10 s, el pico baja a 0,16 K y el hueco del ventilador, a 0,43 K, la mitad que con el PI de partida. El precio, un establecimiento algo más lento en el escalón de consigna (232 s frente a 140): la derivada frena también la última parte del camino. Lo importante es que el amortiguamiento que aporta permite subir más Kp antes de que el lazo empiece a rebotar; el capítulo 22 lo aprovecha.

En la práctica, la derivada «de libro» tiene dos problemas, y los dos están resueltos en la clase de arriba.

**El primero, el ruido.** La derivada amplifica en proporción a la frecuencia: |jω·Td| crece sin límite. Las medidas tienen ruido de alta frecuencia y escalones de cuantificación, y la derivada los convierte en picos de mando. Con el NTC de la planta, una cuenta del ADC son 0,107 K (capítulo 19); si llega de golpe entre dos muestras de 1 s, una derivada pura da Kp·Td·0,107/1 = 4,3 W de pico con Kp = 4 y Td = 10 s: casi la mitad del actuador por una cuenta. La cura es **filtrar** la derivada con un primer orden de constante Td/N:

D(s) = Kp·Td·s / (1 + s·Td/N)

Así, la derivada actúa hasta unas N/Td rad/s y, por encima, su ganancia se queda en Kp·N en lugar de crecer. N vale normalmente entre 5 y 20. En discreto, con la discretización hacia atrás que usa la clase (el capítulo 24 compara las alternativas), un salto Δy en una muestra produce un pico de Kp·Td·Δy/(Td/N + Ts):

```python
def pico_derivada(kp, td, n, salto=0.107, ts=1.0):
    return kp * td * salto / (td / n + ts)

print(round(4.0 * 10.0 * 0.107 / 1.0, 2), [round(pico_derivada(4.0, 10.0, n), 2) for n in (20, 10, 5)])  # => 4.28 [2.85, 2.14, 1.43]
```

Con N = 10, el pico de una cuenta baja a la mitad, 2,1 W; con N = 5, a 1,4 W. Menos N filtra más, pero también retrasa la derivada y le quita parte de su efecto: es otro compromiso. En la planta térmica el ruido es pequeño; en un lazo de velocidad con un encoder de pocas líneas (capítulo 28), la derivada de la velocidad es tan ruidosa que a menudo no se usa.

**El segundo, la patada en la consigna.** Si la derivada actúa sobre el error, un escalón de consigna es un escalón de error, y su derivada, un impulso: el actuador recibe un golpe a fondo en el instante del cambio (*derivative kick*). Como la consigna la pones tú y no es una información sobre la planta, lo habitual es derivar **solo la medida**: D = −Kp·Td·dy/dt. Ante perturbaciones es idéntico (la consigna no cambia y de/dt = −dy/dt), y ante un cambio de consigna no da patada. Es lo que hace la línea de la derivada de la clase: usa `y − y_previa`, no el error.

## El PID en frecuencia

La función de transferencia del PID estándar con la derivada filtrada es:

C(s) = Kp · [ 1 + 1/(Ti·s) + Td·s/(1 + Td·s/N) ]

y su Bode explica de un vistazo qué hace cada parte. Con Kp = 4 W/K, Ti = 120 s, Td = 10 s y N = 10:

```python
import cmath

def pid_s(w, kp=4.0, ti=120.0, td=10.0, n=10.0):
    s = 1j * w
    return kp * (1 + 1 / (ti * s) + td * s / (1 + td * s / n))

def bode(c):
    return round(20 * math.log10(abs(c)), 1), round(math.degrees(cmath.phase(c)), 1)

print([bode(pid_s(w)) for w in (0.001, 0.03, 0.3, 10.0)])  # => [(30.5, -83.1), (12.1, 1.2), (22.4, 56.2), (32.8, 5.2)]
```

Por debajo de 1/Ti (0,008 rad/s), manda el integrador: a 0,001 rad/s, 30,5 dB y −83°; la ganancia crece al bajar la frecuencia, hacia infinito en continua (el error cero en régimen), y la fase tiende a −90°. Entre 1/Ti y 1/Td (0,1 rad/s), la ganancia se aplana cerca de Kp (12 dB) y la fase pasa por cero: es la zona proporcional. Por encima de 1/Td, la derivada sube la ganancia y adelanta la fase, 56° a 0,3 rad/s, y por encima de N/Td (1 rad/s) el filtro la aplana en Kp·(1 + N), 32,8 dB, y devuelve la fase hacia cero.

![Diagrama de Bode del PID con Kp de 4 W/K, Ti de 120 s, Td de 10 s y N de 10, de 0,0001 a 10 rad/s. Arriba, la ganancia en decibelios: baja con una pendiente de −20 dB por década desde la izquierda hasta 1/Ti, 0,0083 rad/s; se queda plana alrededor de 12 dB, la de Kp, hasta cerca de 1/Td, 0,1 rad/s; sube con +20 dB por década hasta N/Td, 1 rad/s, y se aplana en 32,8 dB. Abajo, la fase: empieza en −90°, pasa por cero entre 1/Ti y 1/Td, sube hasta unos 56° hacia 0,3 rad/s y vuelve hacia cero a alta frecuencia.](figures/20-pid-bode.svg "El PID en frecuencia: integrador abajo, proporcional en medio y derivada filtrada arriba")

Visto así, el PID es un viejo conocido. El integrador con un cero es el compensador tipo II, y el adelanto de fase de la derivada filtrada es lo que aportaba la rama R3-C3 del tipo III del capítulo 19 de *Potencia*: un tipo III es un PID con un polo más para cortar el rizado. El PID discreto del capítulo 21 de *Potencia* lo dice explícitamente: la suma es el condensador del integrador y la diferencia, la rama que adelanta fase. Lo que en electrónica se llama **compensador de adelanto y retraso** (*lead-lag*), en control se llama PID; es la misma idea con distinto vocabulario.

## Las formas del PID

Hay tres formas en circulación, y confundirlas es una fuente clásica de lazos que oscilan al copiar unos parámetros de un sitio a otro:

- **Estándar** o **ideal** (ISA): Kp·[1 + 1/(Ti·s) + Td·s]. La de este libro.
- **Paralela**: Kp + Ki/s + Kd·s, con tres ganancias que no interactúan. La de muchas bibliotecas de software y la del capítulo 21 de *Potencia*.
- **Serie** o **interactiva**: Kp′·(1 + 1/(Ti′·s))·(1 + Td′·s). La de los controladores neumáticos y muchos controladores comerciales antiguos (y de algunas reglas de sintonía): el producto de un PI y un PD. Sus ceros son siempre reales.

Pasar de una a otra es álgebra. Multiplicando la serie, Kp′·(1 + Td′/Ti′ + 1/(Ti′·s) + Td′·s), que es la estándar con:

Kp = Kp′·(1 + Td′/Ti′),  Ti = Ti′ + Td′,  Td = Ti′·Td′/(Ti′ + Td′)

```python
def serie_a_estandar(kp, ti, td):
    return kp * (1 + td / ti), ti + td, ti * td / (ti + td)

def estandar_a_paralela(kp, ti, td):
    return kp, kp / ti, kp * td

print([round(x, 3) for x in serie_a_estandar(4.0, 120.0, 10.0)])  # => [4.333, 130.0, 9.231]
print([round(x, 4) for x in estandar_a_paralela(4.0, 120.0, 10.0)])  # => [4.0, 0.0333, 40.0]
```

Los mismos tres números, 4, 120 y 10, dan controladores distintos según la forma: en serie equivalen a una estándar con Kp un 8 % más alto, un Ti un 8 % más largo y un Td un 8 % más corto. Con Td pequeño frente a Ti, las diferencias son pequeñas; con Td cerca de Ti/4 (lo que piden algunas reglas de sintonía), son grandes. Y en la paralela, Ki y Kd tienen unidades distintas (W/(K·s) y W·s/K): si una biblioteca espera Ki **por muestra** y le das Ki por segundo, el integrador queda multiplicado por la frecuencia de muestreo. Es la avería de este capítulo. Antes de copiar parámetros, lee qué forma y qué unidades usa el destino.

## Ponderación de la consigna

El PI de Kp = 4 rechazaba bien el ventilador, pero se pasaba en el escalón de consigna. ¿Se puede tener lo primero sin lo segundo? Sí, porque las perturbaciones y la consigna entran en el lazo por sitios distintos, y el controlador puede tratarlas de forma distinta. La idea es aplicar la acción proporcional a b·r − y en lugar de a r − y (y la derivada, como ya se hace, solo a −y). La integral sigue con el error completo, r − y, para que el régimen sea exacto. Con b < 1, un cambio de consigna da un empujón proporcional menor; una perturbación, que solo mueve y, se corrige igual que antes. Es un controlador de **dos grados de libertad**:

```python
print([ensayo(PID(kp=4.0, ti=120.0, td=10.0, b=b, i0=4.6)) for b in (1.0, 0.5, 0.0)])  # => [(50.16, 232, 50.0, 49.57, 50.0), (50.0, 697, 50.0, 49.57, 50.0), (50.0, 883, 50.0, 49.57, 50.0)]
```

El hueco del ventilador es idéntico con los tres valores de b: la perturbación no se entera. El pico del escalón de consigna, en cambio, pasa de 0,16 K con b = 1 a nada con b = 0,5, a cambio de una subida más lenta (697 s para entrar en la banda, frente a 232); con b = 0, la consigna solo entra por la integral, que es lenta por diseño, y tarda 883 s. Lo habitual es un valor intermedio, que la sintonía del capítulo 22 elige mirando la sobreoscilación que se tolera. Una alternativa equivalente es filtrar la consigna antes del lazo con una rampa o un primer orden: es la **rampa de consigna** del capítulo 25.

## El PID en C

Todo lo anterior, en C y en coma flotante, como referencia legible antes de pasar al PID en enteros del capítulo 24. La planta térmica también va en C, simulada igual que en Python; el programa hace el arranque en frío con y sin integración condicional y el ensayo del ventilador:

```c
#include <math.h>
#include <stdbool.h>
#include <stdio.h>

typedef struct {
    double kp, ti, td, n, b;   /* forma estándar; ti = INFINITY: sin integral */
    double u_min, u_max;       /* límites del actuador */
    bool antiwindup;
    double i, d, y_previa;
    bool primera;
} Pid;

static double pid_paso(Pid *c, double r, double y, double dt) {
    double e = r - y;
    if (c->td > 0 && !c->primera) {               /* derivada de la medida, filtrada */
        double tf = c->td / c->n;
        c->d = (tf * c->d - c->kp * c->td * (y - c->y_previa)) / (tf + dt);
    }
    c->y_previa = y;
    c->primera = false;
    double u = c->kp * (c->b * r - y) + c->i + c->d;
    bool satura = (u > c->u_max && e > 0) || (u < c->u_min && e < 0);
    if (!(c->antiwindup && satura)) {
        c->i += c->kp * dt / c->ti * e;
    }
    return u;
}

typedef struct { double t_dis, t_sen, rth; } Termica;

static double termica_paso(Termica *p, double potencia, double dt) {
    p->t_dis += dt * (potencia - (p->t_dis - 25.0) / p->rth) / 60.0;
    p->t_sen += dt * (p->t_dis - p->t_sen) / 15.0;
    return p->t_sen;
}

static double limita(double u, double lo, double hi) { return u < lo ? lo : (u > hi ? hi : u); }

/* Arranque en frío a 50 °C durante 2500 s: devuelve el pico de la medida. */
static double arranque(bool antiwindup) {
    Pid c = {2.0, 120.0, 0.0, 10.0, 1.0, 0.0, 10.08, antiwindup, 0.0, 0.0, 0.0, true};
    Termica p = {25.0, 25.0, 5.0};
    double y = p.t_sen, pico = y;
    for (int k = 0; k < 25000; k++) {
        y = termica_paso(&p, limita(pid_paso(&c, 50.0, y, 0.1), 0.0, 10.08), 0.1);
        pico = fmax(pico, y);
    }
    return pico;
}

int main(void) {
    printf("%.2f %.2f\n", arranque(false), arranque(true));  // => 60.80 50.00
    Pid c = {4.0, 120.0, 10.0, 10.0, 1.0, 0.0, 10.08, true, 5.0, 0.0, 0.0, true};
    Termica p = {50.0, 50.0, 5.0};
    double y = p.t_sen, hueco = y;
    for (int k = 0; k < 30000; k++) {
        if (k == 15000) p.rth = 3.5;                  /* el ventilador, a los 1500 s */
        y = termica_paso(&p, limita(pid_paso(&c, 50.0, y, 0.1), 0.0, 10.08), 0.1);
        hueco = fmin(hueco, y);
    }
    printf("%.2f %.2f %.2f\n", hueco, y, c.i);  // => 49.57 50.00 7.14
    return 0;
}
```

Los picos coinciden con los de Python, como debe ser con el mismo algoritmo. Con el ventilador, el integrador ha terminado en 7,14 W, que es exactamente (50 − 25)/3,5: la potencia que pide el disipador con la nueva Rth, encontrada sin conocer Rth. Es la propiedad de la integral escrita en un número.

## En la mesa

Con la planta térmica del capítulo 18 (no la toques, no la dejes sola, la fuente limitada a 1,3 A), pon en el ATmega el PID de arriba con un paso de 1 s en lugar de 0,1 (el capítulo 24 explica qué cambia; con una planta de 300 s, casi nada), leyendo el NTC sin promediar y con la potencia aplicada con el PWM lento. Envía cada segundo por la UART la consigna, la medida y la potencia.

1. Lleva la planta a 48 °C con un PI cualquiera y espera al régimen. Apunta la potencia: debería rondar los 4,6 W, un 32 % de ciclo de trabajo.
2. Cambia a solo proporcional con Kp = 2 W/K y el reset manual en esa potencia, y sube la consigna a 50 °C.
3. Vuelve al PI de Kp = 2 W/K y Ti = 120 s y repite el escalón; después, enciende un ventilador pequeño de 5 V a medio metro.
4. Repite con el PID de Kp = 4 W/K, Ti = 120 s, Td = 10 s y N = 10.

| Medida | Esperado (simulación) | Margen razonable |
|---|---|---|
| Solo P: valor final tras el escalón | 49,82 °C | ±0,1 K |
| PI: pico tras el escalón | 50,33 °C | ±0,2 K |
| PI: establecimiento (±0,04 K) | unos 260 s | de 150 a 400 s |
| PI con ventilador: mínimo | 49,15 °C | depende del ventilador |
| PID con ventilador: mínimo | 49,57 °C | depende del ventilador |
| Valor final con PI o PID y ventilador | 50,0 °C | ±0,1 K (un escalón del ADC) |

El hueco del ventilador depende de cuánto cambie tu Rth; lo que tiene que cumplirse es la proporción, el PID con la mitad de hueco que el PI de Kp = 2, y que los dos vuelvan a la consigna. Mira también la columna de la potencia: con el PID, salta una o dos décimas de vatio en cada cambio de cuenta del ADC, la huella de la derivada.

## Avería

Un compañero pasa el PI al firmware con una biblioteca de PID en forma paralela. Copia Kp = 2 y calcula Ki = Kp/Ti = 2/120 ≈ 0,0167. Con un periodo de muestreo de 1 s, el lazo funcionaba; ahora ha subido la frecuencia de muestreo a 10 Hz para «tener mejor control» y la temperatura oscila entre 48,7 y 51,4 °C con un periodo de unos dos minutos, sin asentarse nunca.

<details class="ej" markdown="1">
<summary>¿Qué ha pasado?</summary>

La biblioteca integra sumando Ki·e **en cada muestra**, sin multiplicar por el periodo: espera Ki en unidades por muestra, no por segundo. Con muestras de 1 s, Ki por muestra y Ki por segundo coinciden y el lazo funcionaba por casualidad; con 10 muestras por segundo, la integral suma diez veces más deprisa, como un Ti de 12 s en lugar de 120. Se puede simular con la clase del capítulo dando Ti = 12 s:

```python
r = simular(PID(kp=2.0, ti=12.0, i0=4.6), t_fin=3000.0, ref=50.0, t0=48.0)
cola = [x for x in r if x[0] > 2000]
print(round(min(x[2] for x in cola), 2), round(max(x[2] for x in cola), 2))  # => 48.66 51.36
```

Con Ti = 12 s, el retraso de fase del integrador cae justo en la frecuencia de cruce, el margen se agota y el lazo oscila, con un periodo de 124 s en la simulación, hasta que la saturación del actuador (la potencia va de 0 a 10 W en cada ciclo) limita la amplitud: un **ciclo límite** (capítulo 21). La solución es la correcta para cualquier biblioteca: comprobar en su código o en su documentación cómo integra, y escribir Ki·Ts (y Kd/Ts) si trabaja por muestras. Y una regla general: subir la frecuencia de muestreo no puede empeorar un lazo bien escrito; si lo empeora, alguna ganancia depende del periodo sin que el código lo diga.
</details>

## Resumen

- El **PID** suma tres acciones sobre el error: **proporcional** (el presente), **integral** (el pasado acumulado) y **derivada** (la tendencia). Forma estándar: Kp·[e + (1/Ti)∫e + Td·de/dt].
- La **proporcional** sola deja error en régimen; el **reset manual** lo anula solo en un punto.
- La **integral** garantiza error nulo en régimen si el lazo se asienta, con cualquier perturbación constante. **Ti** es lo que tarda en repetir la acción proporcional; pequeño, es agresivo y resta margen.
- Con el actuador saturado, la integral acumula y la salida se pasa: **windup**. En el arranque en frío de la planta térmica, 60,8 °C con consigna de 50. La **integración condicional** lo evita.
- La **derivada** predice el error dentro de Td segundos y amortigua, lo que permite subir Kp. Se **filtra** (Td/N, N de 5 a 20) para no amplificar el ruido y se aplica **solo a la medida** para no dar patadas con la consigna.
- En frecuencia, el PID es un integrador abajo, Kp en medio y un adelanto de fase arriba: el compensador de adelanto y retraso de la electrónica (tipo II y tipo III).
- Hay tres **formas** (estándar, paralela, serie) y los mismos números dan controladores distintos. Ojo con las unidades de Ki y Kd por muestra.
- La **ponderación de la consigna** (b) reduce la sobreoscilación ante cambios de consigna sin tocar el rechazo de perturbaciones.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un PI en régimen permanente, con error cero, ¿de dónde sale la potencia que necesita la planta? ¿Qué valor tiene la integral en la planta térmica a 50 °C sin ventilador, y por qué no depende de Kp ni de Ti?</summary>

Con error cero, la acción proporcional vale cero, así que toda la potencia sale de la integral. En régimen, la planta necesita (50 − 25)/5 = 5 W, y el integrador termina valiendo exactamente eso, con cualquier Kp y Ti que den un lazo estable: Kp y Ti deciden **cómo** llega, no **dónde** acaba. Se comprueba con dos PI distintos:

```python
a, b = PID(kp=2.0, ti=120.0), PID(kp=4.0, ti=300.0)
simular(a, t_fin=4000.0)
simular(b, t_fin=4000.0)
print(round(a.i, 3), round(b.i, 3))  # => 5.0 5.0
```

Es la razón por la que el integrador «aprende» la planta: su valor en régimen es la entrada que la planta necesita, y en el C de arriba eran los 7,14 W con el ventilador.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula, con `pid_s`, cuánto adelanta la fase el PID de Kp = 4, Ti = 120 s, Td = 10 s y N = 10 en su punto de máximo adelanto. ¿Y si N = 5?</summary>

Basta con barrer la frecuencia y quedarse con el máximo de la fase:

```python
ws = [10 ** (k / 100) for k in range(-300, 101)]
print([round(max(math.degrees(cmath.phase(pid_s(w, n=n))) for w in ws), 1) for n in (10, 5)])  # => [56.2, 44.9]
```

Con N = 10, el PID adelanta como máximo 56°; con N = 5, 45°. El filtro de la derivada pone un techo al adelanto: con N infinito sería casi 90° (la derivada pura), y cada vez que se baja N para filtrar ruido, se pierde fase. Es el mismo compromiso del tipo III del capítulo 19 de *Potencia*, donde el polo que corta el rizado (el equivalente de N) se ponía lo más lejos posible del cruce para que no robara fase.
</details>

<details class="ej" markdown="1">
<summary>3. Una IA te genera un PID para tu dron con `d = kd * (error - error_previo) / dt`, `integral += error * dt` sin límites y la salida recortada a los límites del motor. ¿Qué tres cosas le corriges antes de volar?</summary>

Primera: la derivada sobre el **error**. Cada vez que cambie la consigna (el mando del piloto da saltos), la derivada dará un pico de kd·Δr/dt, con dt de milisegundos: un golpe a fondo en los motores. Debe derivar la medida (con el signo cambiado). Segunda: la derivada **sin filtrar**. Los giróscopos y los acelerómetros de un dron tienen ruido y vibración de los motores, y la derivada los amplifica en proporción a la frecuencia; hace falta un filtro de primer orden (Td/N) o, como en muchos controladores de vuelo, un paso bajo en la medida de la derivada. Tercera: la integral **sin anti-windup**. Si un motor se queda al máximo (una ráfaga, una maniobra brusca, el dron en el suelo antes de despegar), la integral se llena y al recuperar el control da un golpe en sentido contrario; con el dron en el suelo esperando, es el clásico despegue de lado. Integración condicional o limitar la integral, y ponerla a cero mientras el dron esté desarmado.
</details>
