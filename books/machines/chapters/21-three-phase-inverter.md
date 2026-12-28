# El inversor trifásico

Todas las máquinas de corriente alterna de este libro giran a una velocidad atada a la frecuencia de lo que las alimenta: el campo giratorio da 60·f/p vueltas por minuto (capítulo 11), el síncrono va pegado a él (capítulo 17) y el de inducción se queda unas décimas por debajo (capítulo 13). Conectado a la red, un motor de 4 polos gira siempre a unas 1450 rpm, y regularlo con una válvula o una compuerta es tirar energía. Para gobernar la velocidad hay que gobernar la frecuencia, y el aparato que fabrica una tensión trifásica de frecuencia y amplitud a la carta a partir de una continua es el **inversor**: el corazón de un variador de fábrica, del ascensor, del coche eléctrico, del patinete y del ESC de un dron.

El capítulo 9 de *Electrónica de potencia* construyó un puente H para un motor de continua y el capítulo 25 del mismo libro le añadió un tercer brazo para mover un brushless en seis pasos. Aquí ese puente de tres brazos se mira como lo que es: una máquina de ocho estados que hay que combinar para que, en promedio, las tres fases vean tres senoides. Al terminar entenderás los ocho estados y los seis **vectores** activos, la onda de **seis pulsos**, el **PWM senoidal** (SPWM), por qué sumar la misma señal a las tres fases no cambia nada para el motor y cómo eso da un 15 % más de tensión, la **modulación vectorial** (SVPWM), la **sobremodulación** y los **tiempos muertos**. Y montarás el **inversor de referencia** del libro: un ATmega328P con un DRV8313, la base de los capítulos 16, 22 y 28.

## Tres semipuentes y ocho estados

Un inversor trifásico de dos niveles son tres semipuentes, uno por fase, colgados del mismo bus de continua Vdc. Cada semipuente tiene dos interruptores que nunca conducen a la vez (sería un cortocircuito del bus, el *shoot-through* del capítulo 8 de *Potencia*), así que cada fase solo puede estar en dos sitios: conectada al positivo del bus (S = 1) o al negativo (S = 0). Tres fases con dos posiciones son 2³ = **ocho estados**.

![Esquema eléctrico de un inversor trifásico de dos niveles. A la izquierda, el bus de continua Vdc partido por dos condensadores iguales en serie, cuyo punto medio se llama O. Del positivo y del negativo del bus cuelgan tres semipuentes, cada uno con un interruptor arriba y otro abajo: Sa+ y Sa− para la fase a, Sb+ y Sb− para la b, Sc+ y Sc− para la c. El punto medio de cada semipuente sale hacia una fase del motor, cuyas tres bobinas se unen en estrella en el neutro N, que no está conectado a O.](figures/21-inverter-bridge.svg "Tres semipuentes y un motor en estrella con el neutro al aire")

El motor está en estrella (capítulo 4) con el neutro N **al aire**, sin conectar a nada. Lo que ve cada bobina es la tensión de su fase respecto a N, no respecto al negativo del bus. Con tres impedancias iguales, el neutro se coloca en la media de las tres tensiones de fase respecto al negativo, y la tensión de cada bobina queda:

v_aN = Vdc·(2·Sa − Sb − Sc)/3

y las otras dos, igual con las letras rotadas. Los ocho estados en un inversor de 12 V:

```python
import cmath
import math

VDC = 12.0
A = cmath.exp(2j * math.pi / 3)               # el operador que gira 120°

def estado(sa, sb, sc, vdc=VDC):
    """Tensiones de fase respecto al neutro de una carga equilibrada en estrella."""
    va = vdc * (2 * sa - sb - sc) / 3
    vb = vdc * (2 * sb - sa - sc) / 3
    vc = vdc * (2 * sc - sa - sb) / 3
    return va, vb, vc

def vector_espacial(va, vb, vc):
    return 2 / 3 * (va + A * vb + A * A * vc)

ACTIVOS = ("100", "110", "010", "011", "001", "101")
vectores = [vector_espacial(*estado(*(int(b) for b in s))) for s in ACTIVOS]
print(estado(1, 0, 0), estado(1, 1, 0))  # => (8.0, -4.0, -4.0) (4.0, 4.0, -8.0)
print([round(abs(u), 2) for u in vectores])  # => [8.0, 8.0, 8.0, 8.0, 8.0, 8.0]
print([round(math.degrees(cmath.phase(u))) for u in vectores])  # => [0, 60, 120, 180, -120, -60]
print(estado(0, 0, 0), estado(1, 1, 1))  # => (0.0, 0.0, 0.0) (0.0, 0.0, 0.0)
```

Cada bobina solo puede ver cinco tensiones: ±2/3·Vdc, ±1/3·Vdc y 0. La última columna adelanta una herramienta del capítulo 23: el **vector espacial**, que resume las tres tensiones en un solo número complejo. Los seis estados con alguna fase distinta de las otras dan seis vectores de módulo 2/3·Vdc (8 V con 12 V de bus) separados 60°; los dos estados con las tres fases iguales (000 y 111) dan el vector cero: el motor no ve tensión, aunque las fases estén a 0 V o a 12 V del negativo. Todo lo que sabe hacer un inversor es elegir uno de estos ocho vectores en cada instante.

## Seis pulsos: la onda más sencilla

La secuencia más sencilla recorre los seis vectores activos en orden, cada uno durante una sexta parte del periodo: 100, 110, 010, 011, 001, 101. Cada semipuente pasa medio periodo arriba y medio abajo, desfasado 120° del siguiente (es la conducción a 180°; la de 120° del capítulo 25 de *Potencia*, con una fase al aire, es la del BLDC con sensores Hall). La tensión de cada fase respecto al punto medio del bus, v_aO, es una onda cuadrada de ±Vdc/2; respecto al neutro, v_aN, es una escalera de seis peldaños.

![Gráfica de un periodo de la onda de seis pulsos con un bus de 12 V. Arriba, la tensión de la fase a respecto al punto medio del bus, una onda cuadrada de más y menos 6 V. Debajo, la tensión de la fase a respecto al neutro del motor, una escalera de seis peldaños de 60° cada uno con los valores 4, 8, 4, −4, −8 y −4 V, y superpuesta en trazo discontinuo su componente fundamental, una senoide de 7,64 V de pico.](figures/21-six-step.svg "Seis pulsos: una escalera de seis peldaños con una fundamental de 2·Vdc/π de pico")

¿Cuánta senoide hay en esa escalera? Los coeficientes de Fourier (capítulo 4 de *Señales y control*) de una función escalonada se calculan exactos, tramo a tramo: con la escalera centrada en el peldaño de 2/3·Vdc, es par y solo tiene cosenos, y cada tramo de valor v entre θ₁ y θ₂ aporta v·(sin nθ₂ − sin nθ₁)/(nπ) al armónico n.

```python
PELDANOS = [2 / 3, 1 / 3, -1 / 3, -2 / 3, -1 / 3, 1 / 3]   # × Vdc, centrados en 0°, 60°…

def armonico_seis_pulsos(n, vdc=VDC):
    total = 0.0
    for k, v in enumerate(PELDANOS):
        t1, t2 = math.radians(60 * k - 30), math.radians(60 * k + 30)
        total += v * vdc * (math.sin(n * t2) - math.sin(n * t1)) / (n * math.pi)
    return total

print([round(armonico_seis_pulsos(n), 3) for n in (1, 3, 5, 7, 9, 11, 13)])  # => [7.639, 0.0, 1.528, -1.091, 0.0, -0.694, 0.588]
print(round(2 * VDC / math.pi, 3), round(armonico_seis_pulsos(1) / armonico_seis_pulsos(5), 3))  # => 7.639 5.0
```

La fundamental vale **2·Vdc/π** de pico (7,64 V con 12 V), y es lo máximo que un inversor puede dar: ninguna otra forma de conmutar saca más fundamental del mismo bus. Los múltiplos de 3 no existen (en la tensión respecto al neutro se cancelan, porque son iguales en las tres fases) y los pares tampoco, por simetría. Quedan el 5.º, el 7.º, el 11.º, el 13.º…, con amplitud 1/n de la fundamental. En un motor, esos armónicos dan corrientes que calientan sin dar par útil y un par que vibra a seis veces la frecuencia. Además, la amplitud de la fundamental es fija: solo se puede cambiar la frecuencia. Por eso los primeros variadores ajustaban la tensión del bus con un rectificador controlado, y por eso hoy todos usan PWM.

## PWM senoidal

La solución es la del capítulo 9 de *Potencia*, aplicada a tres brazos: conmutar cada semipuente mucho más deprisa que la senoide que se quiere y variar su ciclo de trabajo. Si la fase a pasa una fracción d_a del periodo de PWM arriba, su tensión media respecto al negativo del bus es d_a·Vdc; respecto al punto medio, (d_a − 1/2)·Vdc. Para que esa media siga una senoide de pico m·Vdc/2:

d_a = 1/2 + (m/2)·cos θ, d_b = 1/2 + (m/2)·cos(θ − 120°), d_c = 1/2 + (m/2)·cos(θ + 120°)

donde m es el **índice de modulación** (de 0 a 1) y θ = ω·t avanza con la frecuencia que se quiere. La forma clásica de generarlo en hardware es comparar cada referencia con una **portadora triangular**: la salida está arriba mientras la referencia supera a la triangular. Es el **SPWM**, y el contador en modo *phase correct* de un microcontrolador es exactamente esa triangular, como verás en el inversor de referencia.

La tensión entre dos fases, que es lo que mide un voltímetro entre bornes del motor, es la diferencia de dos senoides de pico m·Vdc/2 desfasadas 120°: √3 veces más, con el valor eficaz dividido por √2.

```python
def linea_eficaz_spwm(m, vdc=VDC):
    return math.sqrt(3) / (2 * math.sqrt(2)) * m * vdc

print(round(linea_eficaz_spwm(1.0), 2), round(linea_eficaz_spwm(1.0) / VDC, 3))  # => 7.35 0.612
print(round(linea_eficaz_spwm(1.0, 565)))  # => 346
```

Con m = 1, la tensión de línea eficaz es 0,612·Vdc: 7,35 V con 12 V de bus. La segunda línea es el problema de un variador industrial: la red de 400 V rectificada da un bus de unos 565 V (el pico de 400 V eficaces, 400·√2), y con SPWM solo se sacan 346 V de línea. El motor de 400 V del capítulo 13 no llegaría a su tensión nominal. Hace falta aprovechar mejor el bus, y la idea está en el neutro que nadie mira.

## La secuencia cero: lo que el motor no ve

Vuelve a la fórmula de v_aN. Si a los tres ciclos de trabajo les sumas la **misma** cantidad, las tres tensiones respecto al negativo suben lo mismo, el neutro N sube con ellas y las tensiones de las bobinas no cambian: la suma se cancela en (2·Sa − Sb − Sc)/3. Esa señal común es la **secuencia cero** (la componente homopolar del capítulo 4), y con el neutro al aire no puede hacer circular corriente. El motor solo ve las diferencias.

Eso da libertad. Con SPWM, el techo llega cuando la fase más alta toca el 100 % y la más baja el 0 %, pero en ese instante la tercera está a mitad de camino y las tensiones de línea no han llegado a su máximo posible. Si en cada instante se suma a las tres fases la secuencia cero que centra la mayor y la menor en el bus,

v₀ = −(máx(va, vb, vc) + mín(va, vb, vc))/2

las tres referencias se encogen hacia el centro y caben con un m mayor. Es la **inyección min-max**. El techo nuevo:

```python
def ciclos_minmax(m, theta):
    """Ciclos de trabajo (0 a 1) con la secuencia cero min-max inyectada."""
    refs = [m * math.cos(theta - 2 * math.pi * k / 3) for k in range(3)]
    cero = -(max(refs) + min(refs)) / 2
    return [0.5 + 0.5 * (r + cero) for r in refs]

def m_maximo(ciclos, pasos=3600):
    """Mayor m (por bisección) con el que los ciclos no salen de [0, 1] en ningún ángulo."""
    lo, hi = 0.5, 2.0
    for _ in range(60):
        m = (lo + hi) / 2
        dentro = all(0 <= d <= 1 for k in range(pasos)
                     for d in ciclos(m, 2 * math.pi * k / pasos))
        lo, hi = (m, hi) if dentro else (lo, m)
    return lo

m_max = m_maximo(ciclos_minmax)
print(round(m_max, 4), round(2 / math.sqrt(3), 4))  # => 1.1547 1.1547
print(round(linea_eficaz_spwm(m_max), 2), round(VDC / math.sqrt(2), 2), round(linea_eficaz_spwm(m_max, 565)))  # => 8.49 8.49 400
```

El índice llega a **2/√3 = 1,1547**: un 15,5 % más de tensión con el mismo bus y los mismos transistores. La tensión de línea eficaz máxima pasa a ser Vdc/√2 (8,49 V con 12 V), y con el bus de 565 V salen justo los 400 V del motor. Por eso ningún variador moderno usa SPWM puro.

![Gráfica de un periodo de las referencias de una fase normalizadas al bus, con m = 1,15. En trazo discontinuo, la referencia senoidal pura, que se sale de la franja de 0 a 1 por arriba y por abajo. En trazo continuo, la misma referencia con la secuencia cero min-max sumada: una curva con forma de silla de montar, de joroba doble, que cabe justo entre 0 y 1. Debajo, la secuencia cero inyectada, una onda casi triangular de tres veces la frecuencia. Dos líneas horizontales marcan los límites 0 y 1.](figures/21-zero-sequence.svg "La secuencia cero min-max: la referencia de cada fase se convierte en una silla de montar que cabe en el bus")

La forma de silla de montar es lo que verás en el osciloscopio si mides una fase filtrada **respecto a masa**. Entre dos fases, en cambio, la tensión es una senoide limpia: la secuencia cero se resta. Es un buen ejemplo de una medida que asusta sin motivo: la tensión de fase a masa de un variador no es senoidal, y no tiene por qué.

## SVPWM: pensar en el vector

La misma idea se puede ver desde el hexágono de los seis vectores. La tensión que se quiere en el motor es un vector espacial de módulo V y ángulo θ que gira. En cada periodo de PWM, Ts, el inversor solo puede dar los ocho vectores fijos, pero puede **promediar**: si el vector de referencia cae entre V1 (100) y V2 (110), basta con aplicar V1 un tiempo T1, V2 un tiempo T2 y los vectores cero el resto, T0 = Ts − T1 − T2, de forma que

T1·V1 + T2·V2 = Ts·V_ref

![Diagrama del hexágono de los vectores espaciales del inversor. Seis flechas desde el centro, de 2/3 de Vdc de módulo, separadas 60°: V1 (100) a 0°, V2 (110) a 60°, V3 (010) a 120°, V4 (011) a 180°, V5 (001) a 240° y V6 (101) a 300°; los vectores cero V0 (000) y V7 (111) en el centro. Las puntas se unen formando un hexágono. Dentro, dos circunferencias: la de radio Vdc/2, límite del PWM senoidal, y la inscrita en el hexágono, de radio Vdc/√3, límite lineal de la modulación vectorial. En el primer sector, un vector de referencia V_ref a 25° se descompone en un tramo a lo largo de V1, de longitud T1/Ts por V1, y otro paralelo a V2, de longitud T2/Ts por V2.](figures/21-space-hexagon.svg "El hexágono: cualquier vector de dentro se promedia con los dos vectores activos vecinos y los ceros")

Resolver esa ecuación de dos vectores da, para un ángulo θ dentro del sector (de 0° a 60°):

T1 = √3·(V/Vdc)·Ts·sin(60° − θ), T2 = √3·(V/Vdc)·Ts·sin θ

El vector de referencia puede crecer mientras T1 + T2 ≤ Ts en todos los ángulos: hasta la circunferencia inscrita en el hexágono, de radio Vdc/√3. Con el convenio de este capítulo, V = m·Vdc/2, así que el límite es m = 2/√3: el mismo de la inyección min-max. No es casualidad. Si los tiempos cero se reparten a partes iguales entre 000 y 111 (la **SVPWM** clásica, centrada), los ciclos de trabajo de las tres fases que salen del hexágono son exactamente los de la inyección min-max:

```python
def ciclos_svpwm(m, theta):
    """Ciclos de trabajo por los tiempos de los dos vectores vecinos y T0 repartido a medias."""
    v = m / 2                                      # módulo de la referencia en unidades de Vdc
    sector = int(theta // (math.pi / 3)) % 6
    t = theta - sector * math.pi / 3               # ángulo dentro del sector
    t1 = math.sqrt(3) * v * math.sin(math.pi / 3 - t)
    t2 = math.sqrt(3) * v * math.sin(t)
    t0 = 1 - t1 - t2
    vecinos = ["100", "110", "010", "011", "001", "101", "100"]
    va, vb = vecinos[sector], vecinos[sector + 1]
    return [t0 / 2 + t1 * int(va[f]) + t2 * int(vb[f]) for f in range(3)]

peor = max(abs(x - y)
           for k in range(3600)
           for x, y in zip(ciclos_svpwm(1.1, 2 * math.pi * k / 3600),
                           ciclos_minmax(1.1, 2 * math.pi * k / 3600)))
print(peor < 1e-12)  # => True
print([round(d, 4) for d in ciclos_svpwm(1.1, math.radians(25))])  # => [0.9745, 0.4281, 0.0255]
```

Las dos formas dan los mismos ciclos hasta el último decimal. La diferencia es de implementación: la SVPWM por sectores necesita un seno por cada tiempo y una tabla de qué fase conmuta en cada sector; la inyección min-max solo necesita las tres referencias senoidales, un máximo y un mínimo. En un microcontrolador de 8 bits, la segunda es mucho más barata, y es la que usa el inversor de referencia. La SVPWM por sectores sigue teniendo su sitio: deja elegir libremente cómo repartir T0 (por ejemplo, todo en 000 para que una fase no conmute durante 60° y se pierda un tercio menos en conmutaciones, la **modulación discontinua**) y es la forma natural de pensar cuando el control trabaja con vectores, como el FOC del capítulo 24.

## Sobremodulación

¿Y si se pide más de m = 2/√3? Los ciclos de trabajo se saldrían de [0, 1] y el inversor los recorta: la fase se queda clavada arriba o abajo durante una parte del periodo. La relación entre lo que se pide y lo que sale deja de ser lineal, y aparecen armónicos de baja frecuencia (el 5.º y el 7.º de la onda de seis pulsos). En el límite, con m enorme, las fases están siempre arriba o abajo y la salida es la onda de seis pulsos, con su fundamental de 2·Vdc/π. Entre medias, la **zona de sobremodulación**:

```python
def fundamental(ciclos, m, pasos=3600):
    """Pico de la fundamental de v_aN (en unidades de Vdc/2) con los ciclos recortados a [0, 1]."""
    total = 0.0
    for k in range(pasos):
        th = 2 * math.pi * k / pasos
        d = [min(1.0, max(0.0, x)) for x in ciclos(m, th)]
        van = (2 * d[0] - d[1] - d[2]) / 3          # en unidades de Vdc
        total += van * math.cos(th)
    return 2 * total / pasos * 2

def ciclos_spwm(m, theta):
    return [0.5 + 0.5 * m * math.cos(theta - 2 * math.pi * k / 3) for k in range(3)]

MS = (1.0, 1.1547, 1.3, 2.0, 4.0, 50.0)
print([round(fundamental(ciclos_spwm, m), 3) for m in MS])  # => [1.0, 1.088, 1.133, 1.218, 1.26, 1.273]
print([round(fundamental(ciclos_minmax, m), 3) for m in MS])  # => [1.0, 1.155, 1.214, 1.249, 1.267, 1.273]
print(round(4 / math.pi, 3))  # => 1.273
```

![Gráfica de la amplitud de la fundamental de la tensión de fase, en unidades de Vdc/2, frente al índice de modulación pedido, de 0 a 3. La recta de 45° de la zona lineal llega hasta m = 1 para el PWM senoidal y hasta m = 1,155 para el que lleva la secuencia cero min-max. A partir de ahí, las dos curvas se doblan y se acercan despacio a una línea horizontal discontinua en 4/π = 1,273, la fundamental de la onda de seis pulsos.](figures/21-overmodulation.svg "Pasado el límite lineal, la fundamental crece cada vez menos y se acerca a la de seis pulsos")

La onda de seis pulsos da 4/π = 1,273 veces Vdc/2: un 10 % más que el límite lineal de la SVPWM. Ese 10 % se usa en los coches eléctricos y en los trenes a alta velocidad, donde cada voltio de más es velocidad punta, a cambio de armónicos de corriente y de que el control pierda precisión (la tensión que sale ya no es la que se pide). En un variador de fábrica, la sobremodulación se usa sobre todo como colchón cuando el bus baja. Lo que importa para el firmware: **si el control pide más tensión de la que hay, alguien tiene que recortar, y el lazo de control tiene que saberlo** (el *anti-windup* del capítulo 24 de *Señales y control*); lo verás en el FOC del capítulo 24.

## Tiempos muertos

Un transistor no se apaga al instante. Si el de arriba recibe la orden de apagarse en el mismo momento en que el de abajo recibe la de encenderse, durante unas decenas o centenas de nanosegundos conducen los dos y el bus se cortocircuita. Por eso entre apagar uno y encender el otro se deja un **tiempo muerto** t_d en el que los dos están apagados (capítulo 8 de *Potencia*).

Durante ese tiempo, la fase no la controla nadie: la corriente de la bobina sigue circulando por uno de los diodos, y cuál depende de su **signo**. Si la corriente sale del semipuente hacia el motor, conduce el diodo de abajo y la fase cae al negativo; si entra, conduce el de arriba y la fase sube al positivo. En cada periodo de PWM se pierde (o se gana) un pulso de anchura t_d, y la tensión media cambia en

ΔV = Vdc·t_d·f_pwm, con el signo contrario al de la corriente.

```python
def error_tiempo_muerto(vdc, td, fpwm):
    return vdc * td * fpwm

drv = error_tiempo_muerto(12, 90e-9, 16e6 / 510)       # el DRV8313 del inversor de referencia
industrial = error_tiempo_muerto(565, 2e-6, 8e3)       # un variador de 400 V típico
print(round(drv * 1000, 1), round(industrial, 1))  # => 33.9 9.0
print(round(100 * drv / (6 * 5 / 50), 1), round(100 * industrial / (565 / 2 * 5 / 50), 1))  # => 5.6 32.0
```

En el inversor de referencia, el tiempo muerto interno del DRV8313 (90 ns según su hoja) cuesta 34 mV. Parece nada, pero a 5 Hz con una ley V/f (capítulo 22) la fase pide solo 0,6 V de pico, y 34 mV son un 5,6 %. En un variador de 400 V con IGBT, que necesitan del orden de 2 µs de tiempo muerto (un valor típico; depende del módulo), el error es de 9 V: un tercio de la tensión que se pide a 5 Hz. Ese error es una onda cuadrada que sigue al signo de la corriente: distorsiona la corriente cerca de los pasos por cero (la deja plana un momento) y hace que el par a baja velocidad sea irregular. Los variadores lo **compensan** sumando ±ΔV a la referencia según el signo de la corriente medida; el capítulo 25 vuelve a encontrarse ese error de tensión en el control sin sensor a baja velocidad.

## El inversor de referencia

El inversor de las prácticas del libro tiene que mover motores pequeños a 12 V: el de gimbal del capítulo 18 (unos 5 Ω por fase), las bobinas del motor de juguete del capítulo 16 y las cargas RL de las prácticas. Tres semipuentes discretos con sus drivers de lado alto serían la placa del capítulo 11 de *Potencia* multiplicada por tres; para corrientes de uno o dos amperios hay chips que lo llevan todo dentro. El elegido es el **DRV8313** de Texas Instruments. Según su hoja de datos (SLVSBA5D, revisión de abril de 2016):

- Tres semipuentes con MOSFET de canal N y bomba de carga para el lado alto, alimentados de **8 a 60 V** (el bloqueo por subtensión salta, como mucho, a 8 V: con 12 V hay margen). Resistencia típica de cada transistor, 0,24 Ω a 25 °C.
- **2,5 A de pico** de corriente (la portada) y una protección de sobrecorriente que salta a partir de 3 A, tras 5 µs de filtro, desconecta el semipuente afectado y **se queda así** hasta que se pulsa nRESET o se quita la alimentación. La de temperatura (a partir de 150 °C) se rearma sola al enfriarse.
- Por fase, una entrada **INx** que dice si la salida va arriba o abajo y una **ENx** que la habilita: con ENx = 0, la salida queda en alta impedancia, al aire. Es lo que necesita la conmutación en seis pasos, con una fase flotante.
- **nSLEEP** (a 0 duerme el chip; al despertar hay que esperar alrededor de 1 ms) y **nRESET** (a 0 borra los fallos y apaga las salidas). Las dos llevan resistencia de *pull-down* interna de unos 100 kΩ, igual que INx y ENx: si el microcontrolador no las pone a 1, el chip está apagado, que es lo seguro durante el arranque.
- **nFAULT**, salida en drenador abierto que se pone a 0 ante cualquier fallo (subtensión, temperatura, sobrecorriente). Necesita una resistencia de *pull-up*.
- Entradas lógicas que ven un 1 a partir de 2,2 V y aguantan hasta 5,25 V en funcionamiento: valen igual con un microcontrolador de 3,3 V que con el ATmega a 5 V. PWM hasta 250 kHz. Tiempo muerto interno de 90 ns: el firmware no tiene que generarlo.
- Cada semipuente tiene su propia patilla de masa (PGND1–PGND3) para poner una resistencia de medida de corriente por fase; la hoja limita su tensión a ±500 mV.

| Patilla del DRV8313 | ATmega328P | Para qué |
|---|---|---|
| IN1 (fase a) | PB1, OC1A | PWM del Timer1, canal A |
| IN2 (fase b) | PB2, OC1B | PWM del Timer1, canal B |
| IN3 (fase c) | PB3, OC2A | PWM del Timer2, canal A |
| EN1, EN2, EN3 | PD5, PD6, PD7 | habilitar cada semipuente (a 1 en PWM; por separado en seis pasos) |
| nSLEEP | PD4 | a 1 para funcionar |
| nRESET | PD3 | a 1 para funcionar; un pulso a 0 rearma tras una sobrecorriente |
| nFAULT | PD2, INT0 | fallo, activo a 0, con el *pull-up* interno del ATmega |
| VM | 12 V de la fuente de laboratorio | con condensadores de bus junto al chip |

Quedan libres PC4 y PC5 para el I2C del sensor de posición del capítulo 28, PD0 y PD1 para la UART y ADC0–ADC2 para medir corriente si se ponen resistencias en PGND1–PGND3.

### Tres PWM sincronizados

El ATmega328P tiene tres temporizadores con dos salidas de comparación cada uno, pero solo el Timer1 y el Timer2 sirven aquí sin tocar el Timer0, que se reserva para medir el tiempo. El Timer1 da dos fases (OC1A y OC1B) y el Timer2 la tercera (OC2A). Los dos van en modo **phase correct** de 8 bits, sin preescalado:

- El contador sube de 0 a 255 y baja de 255 a 0, un paso por ciclo de reloj: es la **portadora triangular** del SPWM, de 2·255 = 510 ciclos. A 16 MHz, **16 MHz / 510 = 31,37 kHz**: por encima de lo audible y muy por debajo de los 250 kHz del DRV8313.
- En modo no invertido, la salida baja cuando el contador alcanza OCR subiendo y sube cuando lo alcanza bajando: está a 1 los 2·OCR ciclos centrados en el fondo de la triangular. El ciclo de trabajo es **OCR/255**, y el pulso está **centrado**: los flancos de las tres fases son simétricos respecto al fondo, lo que reduce los armónicos y deja un instante fijo, el fondo, en el que las tres fases están arriba a la vez (o abajo, en el pico). Ese instante es donde se mide la corriente sin el ruido de las conmutaciones.
- Los registros OCR tienen **doble búfer** en este modo: lo que escribe el programa se carga al llegar el contador a 255. Una actualización a medias nunca llega a la salida.
- El desbordamiento (TOV1) salta al llegar a 0: una interrupción cada 510 ciclos, justo medio periodo antes de que se carguen los OCR nuevos. Es el sitio para calcular los ciclos del periodo siguiente.

Que las dos portadoras estén **en fase** importa: si el Timer2 fuera desplazado respecto al Timer1, los pulsos de la fase c no estarían centrados con los de las otras dos y el instante de medida ya no sería común. El registro **GTCCR** lo resuelve: con TSM = 1 y los bits PSRSYNC y PSRASY, los preescaladores de los dos temporizadores se quedan en reset y los contadores parados; se configuran, se ponen a cero, y al escribir GTCCR = 0 arrancan en el mismo ciclo.

Antes de fiarse del firmware conviene comprobar las cuentas del modo con un modelo del contador escrito a partir de la hoja del ATmega, ciclo a ciclo. Hay un motivo más: el simulador que usa el libro, simavr, no reproduce este modo. En mis pruebas con su versión actual (commit 56ceb63), trata el *phase correct* como si fuera un contador normal (desborda cada 256 ciclos, no cada 510), no mueve los pines OC en ese modo e ignora el bit TSM. Así que el contador se comprueba aquí, y en simavr solo los registros, la tabla y el coste de la interrupción:

```c
#include <stdio.h>

// Contador en phase correct de 8 bits, según la hoja del ATmega328P, sin preescalado: un paso por
// ciclo, de 0 a 255 y de vuelta. Salida no invertida: baja al coincidir subiendo y sube al
// coincidir bajando. OCR se carga del búfer en TOP.
typedef struct {
    int tcnt, sube, salida, ocr, bufer;
} Contador;

static void ciclo(Contador *t) {
    if (t->sube) {
        if (++t->tcnt == 255) { t->sube = 0; t->ocr = t->bufer; }
        if (t->tcnt == t->ocr) t->salida = 0;
    } else {
        if (--t->tcnt == 0) t->sube = 1;
        if (t->tcnt == t->ocr) t->salida = 1;
    }
}

int main(void) {
    Contador a = {0, 1, 1, 64, 64}, c = {0, 1, 1, 64, 64};
    int periodo = 0, ultimo_fondo = -1, altos = 0, distintos = 0;
    for (int n = 0; n < 510 * 20; n++) {
        ciclo(&a);
        ciclo(&c);
        if (a.tcnt != c.tcnt) distintos++;
        if (n >= 510 * 10) altos += a.salida;
        if (a.tcnt == 0) {
            if (ultimo_fondo >= 0) periodo = n - ultimo_fondo;
            ultimo_fondo = n;
        }
    }
    printf("periodo: %d ciclos, %.2f Hz\n", periodo, 16e6 / periodo);  // => periodo: 510 ciclos, 31372.55 Hz
    printf("OCR = 64: %.4f de ciclo, 64/255 = %.4f\n", altos / 5100.0, 64 / 255.0);  // => OCR = 64: 0.2510 de ciclo, 64/255 = 0.2510
    printf("ciclos con los contadores distintos: %d\n", distintos);  // => ciclos con los contadores distintos: 0
    printf("1 y 2 ciclos tarde: %.1f y %.1f grados de portadora\n", 360.0 / 510, 720.0 / 510);  // => 1 y 2 ciclos tarde: 0.7 y 1.4 grados de portadora
    return 0;
}
```

Periodo de 510 ciclos, ciclo de trabajo OCR/255 y, arrancados a la vez, los dos contadores van idénticos. Sin GTCCR, arrancar el Timer2 una o dos instrucciones después del Timer1 los desfasa entre 1 y 2 ciclos: un grado de la portadora. Para la tensión media es inapreciable; para muestrear corriente en el fondo de la triangular, un grado son 22 ns de desajuste, y lo correcto cuesta tres escrituras.

### La tabla, la amplitud y la secuencia cero en enteros

Las tres referencias salen de una **tabla senoidal** de 256 entradas en la flash (`seno[k] = round(127·sin(2πk/256))`) y de un **oscilador digital** (DDS): un acumulador de fase de 32 bits al que cada interrupción le suma un paso; su byte alto es el índice de la tabla. La frecuencia que sale es paso·31.372,5/2³², en saltos de 7,3 µHz. Es el mismo acumulador que la versión mínima del capítulo 8, con el mismo paso para 50 Hz; lo que cambia es la tabla, que aquí va con signo para poder escalarla con la amplitud y sumarle la secuencia cero. La fase b va 120° por detrás (índice + 171, que es −85) y la c 120° por delante (índice + 85). Como 256 no es múltiplo de 3, el desfase real es de 85/256 de vuelta, 119,53°: un error de 0,47° que el motor no nota. La amplitud va en Q7 (128 es m = 1) y la secuencia cero min-max se suma en enteros:

```python
PWM = 16e6 / 510
tabla = [round(127 * math.sin(2 * math.pi * k / 256)) for k in range(256)]
print(sum(tabla), max(tabla), tabla[64], tabla[85], tabla[171])  # => 0 127 127 111 -111

def paso_dds(f):
    return round(f * 2**32 / PWM)

print([paso_dds(f) for f in (50, 5, 1)])  # => [6845104, 684510, 136902]
print([round(paso_dds(f) * PWM / 2**32, 5) for f in (50, 5, 1)])  # => [50.0, 5.0, 1.0]
print(round(85 / 256 * 360, 2), round(2 / math.sqrt(3) * 128, 1))  # => 119.53 147.8
```

Con 16 bits bastaría para un motor (el paso de 50 Hz sería 104 y saldrían 49,79 Hz), pero los 32 bits dan la frecuencia exacta por unos pocos ciclos más por interrupción. Un detalle de 8 bits: el paso ocupa cuatro bytes y la interrupción puede llegar en medio de su escritura, así que `main` lo cambia con las interrupciones apagadas (`inv_frecuencia`). La amplitud máxima con la secuencia cero es 2/√3·128 ≈ 147,8; el firmware la limita a 147.

El firmware del inversor, que reutilizan los capítulos 16, 22 y 28: primero el `uart.h` de los demás libros y la tabla, después `inversor.h`.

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
// archivo: seno.h
// round(127·sin(2πk/256)) para k = 0…255, en la flash.
#ifndef SENO_H
#define SENO_H
#include <avr/pgmspace.h>
#include <stdint.h>
static const int8_t seno[256] PROGMEM = {
    0, 3, 6, 9, 12, 16, 19, 22, 25, 28, 31, 34, 37, 40, 43, 46,
    49, 51, 54, 57, 60, 63, 65, 68, 71, 73, 76, 78, 81, 83, 85, 88,
    90, 92, 94, 96, 98, 100, 102, 104, 106, 107, 109, 111, 112, 113, 115, 116,
    117, 118, 120, 121, 122, 122, 123, 124, 125, 125, 126, 126, 126, 127, 127, 127,
    127, 127, 127, 127, 126, 126, 126, 125, 125, 124, 123, 122, 122, 121, 120, 118,
    117, 116, 115, 113, 112, 111, 109, 107, 106, 104, 102, 100, 98, 96, 94, 92,
    90, 88, 85, 83, 81, 78, 76, 73, 71, 68, 65, 63, 60, 57, 54, 51,
    49, 46, 43, 40, 37, 34, 31, 28, 25, 22, 19, 16, 12, 9, 6, 3,
    0, -3, -6, -9, -12, -16, -19, -22, -25, -28, -31, -34, -37, -40, -43, -46,
    -49, -51, -54, -57, -60, -63, -65, -68, -71, -73, -76, -78, -81, -83, -85, -88,
    -90, -92, -94, -96, -98, -100, -102, -104, -106, -107, -109, -111, -112, -113, -115, -116,
    -117, -118, -120, -121, -122, -122, -123, -124, -125, -125, -126, -126, -126, -127, -127, -127,
    -127, -127, -127, -127, -126, -126, -126, -125, -125, -124, -123, -122, -122, -121, -120, -118,
    -117, -116, -115, -113, -112, -111, -109, -107, -106, -104, -102, -100, -98, -96, -94, -92,
    -90, -88, -85, -83, -81, -78, -76, -73, -71, -68, -65, -63, -60, -57, -54, -51,
    -49, -46, -43, -40, -37, -34, -31, -28, -25, -22, -19, -16, -12, -9, -6, -3,
};
#endif
```

```avr
// archivo: inversor.h
// Inversor de referencia: DRV8313 con IN1-IN3 en OC1A, OC1B y OC2A (phase correct, 31,37 kHz),
// EN1-EN3 en PD5-PD7, nSLEEP en PD4, nRESET en PD3 y nFAULT en PD2 (INT0).
#ifndef INVERSOR_H
#define INVERSOR_H
#include <avr/interrupt.h>
#include <avr/io.h>
#include <util/delay.h>
#include "seno.h"

#define INV_EN (_BV(PD5) | _BV(PD6) | _BV(PD7))
#define INV_AMP_MAX 147                    // 2/√3 · 128: el límite lineal con secuencia cero

static volatile uint32_t inv_paso;         // f = paso · 31 372,5 / 2³² Hz (50 Hz: 6 845 104)
static volatile uint8_t inv_amp;           // amplitud en Q7: 128 es m = 1
static volatile uint8_t inv_fallo;
static uint32_t inv_fase;

static inline int16_t inv_escala(uint8_t i, uint8_t amp) {
    return ((int16_t)(int8_t)pgm_read_byte(&seno[i]) * amp) >> 7;
}

// Ciclos del periodo siguiente: tres senoides más la secuencia cero min-max.
static inline void inv_actualizar(void) {
    inv_fase += inv_paso;
    uint8_t i = inv_fase >> 24, amp = inv_amp;
    int16_t a = inv_escala(i, amp);
    int16_t b = inv_escala((uint8_t)(i + 171), amp);
    int16_t c = inv_escala((uint8_t)(i + 85), amp);
    int16_t mx = a > b ? a : b, mn = a < b ? a : b;
    if (c > mx) mx = c;
    if (c < mn) mn = c;
    int16_t cero = -(mx + mn) / 2;
    OCR1A = (uint8_t)(128 + a + cero);
    OCR1B = (uint8_t)(128 + b + cero);
    OCR2A = (uint8_t)(128 + c + cero);
}

static inline void inv_frecuencia(uint32_t paso) {
    uint8_t sreg = SREG;                   // cuatro bytes: sin interrupciones a medias
    cli();
    inv_paso = paso;
    SREG = sreg;
}

static inline void inv_amplitud(uint8_t amp) {
    inv_amp = amp > INV_AMP_MAX ? INV_AMP_MAX : amp;
}

static inline void inversor_iniciar(void) {
    DDRB |= _BV(PB1) | _BV(PB2) | _BV(PB3);
    DDRD |= _BV(PD3) | _BV(PD4) | INV_EN;  // nRESET, nSLEEP y EN a 0: puente apagado
    PORTD |= _BV(PD2);                     // pull-up de nFAULT
    GTCCR = _BV(TSM) | _BV(PSRASY) | _BV(PSRSYNC);   // preescaladores parados
    TCCR1A = _BV(COM1A1) | _BV(COM1B1) | _BV(WGM10); // phase correct de 8 bits, no invertido
    TCCR1B = _BV(CS10);                              // sin preescalado
    TCCR2A = _BV(COM2A1) | _BV(WGM20);
    TCCR2B = _BV(CS20);
    TCNT1 = 0;
    TCNT2 = 0;
    OCR1A = OCR1B = OCR2A = 128;
    GTCCR = 0;                                       // arrancan en el mismo ciclo
    EICRA = _BV(ISC01);                              // INT0 en flanco de bajada: nFAULT
    EIMSK = _BV(INT0);
    TIMSK1 = _BV(TOIE1);                             // una interrupción en cada fondo
}

static inline void inversor_habilitar(void) {
    PORTD |= _BV(PD3) | _BV(PD4);          // nRESET y nSLEEP a 1
    _delay_ms(1);                          // el DRV8313 tarda alrededor de 1 ms en despertar
    if (PIND & _BV(PD2)) PORTD |= INV_EN;  // solo si nFAULT no avisa de un fallo
}

ISR(TIMER1_OVF_vect) { inv_actualizar(); }

ISR(INT0_vect) {                           // fallo del puente: todo apagado hasta rearmar
    PORTD &= ~INV_EN;
    inv_fallo = 1;
}
#endif
```

La prueba en simavr comprueba lo que el simulador sí reproduce: los registros, la tabla, los ciclos de trabajo en tres ángulos y lo que cuesta cada actualización, medido con el Timer0 contando ciclos de reloj (en modo normal sí lo simula bien):

```avr
// Comprueba la configuración del inversor, la tabla y el coste de una actualización.
#include <avr/sleep.h>
#include "uart.h"
#include "inversor.h"

int main(void) {
    uart_iniciar();
    inversor_iniciar();
    TIMSK1 = 0;                            // aquí se llama a mano a inv_actualizar
    printf("TCCR1A=%02X TCCR1B=%02X TCCR2A=%02X TCCR2B=%02X GTCCR=%02X\n",
           TCCR1A, TCCR1B, TCCR2A, TCCR2B, GTCCR);  // => TCCR1A=A1 TCCR1B=01 TCCR2A=81 TCCR2B=01 GTCCR=00
    int16_t suma = 0;
    for (uint16_t k = 0; k < 256; k++) suma += (int8_t)pgm_read_byte(&seno[k]);
    printf("suma de la tabla: %d, pico: %d\n", suma, (int8_t)pgm_read_byte(&seno[64]));  // => suma de la tabla: 0, pico: 127
    inv_frecuencia(0);
    inv_amplitud(200);                     // se pide de más: se queda en 147
    uint8_t angulos[3] = {0, 21, 43};      // índices: 0°, 29,5° y 60,5°
    uint8_t ocr[3][3];
    for (uint8_t k = 0; k < 3; k++) {
        inv_fase = (uint32_t)angulos[k] << 24;
        inv_actualizar();
        ocr[k][0] = OCR1A;
        ocr[k][1] = OCR1B;
        ocr[k][2] = OCR2A;
    }
    printf("amp %u\n", inv_amp);  // => amp 147
    printf("0 grados: %u %u %u\n", ocr[0][0], ocr[0][1], ocr[0][2]);  // => 0 grados: 128 0 255
    printf("29,5 grados: %u %u %u\n", ocr[1][0], ocr[1][1], ocr[1][2]);  // => 29,5 grados: 236 18 238
    printf("60,5 grados: %u %u %u\n", ocr[2][0], ocr[2][1], ocr[2][2]);  // => 60,5 grados: 255 2 128
    TCCR0B = _BV(CS00);                    // Timer0 a 16 MHz: cuenta ciclos
    inv_frecuencia(6845104);               // 50 Hz
    uint8_t peor = 0;
    for (uint16_t n = 0; n < 1000; n++) {  // el peor caso de mil actualizaciones
        uint8_t t0 = TCNT0;
        inv_actualizar();
        uint8_t t1 = TCNT0;
        if ((uint8_t)(t1 - t0) > peor) peor = t1 - t0;
    }
    uint8_t t0 = TCNT0, t1 = TCNT0;        // lo que cuesta leer TCNT0 dos veces
    printf("ciclos por actualizacion: %u de 510\n", peor - (uint8_t)(t1 - t0));  // => ciclos por actualizacion: 141 de 510
    cli();
    sleep_mode();
}
```

A 0° la fase a está en el centro (128) y las otras dos tocan los raíles, 0 y 255: con la amplitud en su máximo de 147, el inversor está justo en el límite lineal y en ese instante dos de los pulsos ocupan el periodo entero o desaparecen. A 29,5° y 60,5°, las fases a y c casi se igualan (la de arriba) y la b se queda abajo; las tres sumadas no dan 384 (3·128) porque la secuencia cero las desplaza, pero las diferencias entre fases son las de tres senoides. Y cada actualización cuesta 141 ciclos de los 510 del periodo (13 más que con un acumulador de 16 bits), a los que hay que sumar los de entrar y salir de la interrupción: alrededor de un tercio del procesador. Es mucho, pero deja sitio para un lazo de control a una frecuencia menor, que es lo que harán los capítulos 22 y 28. Si hiciera falta liberar tiempo, la forma habitual es actualizar los ciclos cada dos periodos de PWM, con la frecuencia de muestreo a la mitad.

## En la mesa

Monta el inversor de referencia y comprueba que fabrica tres fases equilibradas, de momento sin motor: cada salida del DRV8313 va a un filtro RC de 1 kΩ y 1 µF (corte en 159 Hz) que se queda con la media de los pulsos, y el osciloscopio mira las tensiones filtradas.

- El DRV8313, en un módulo o en tu propia placa siguiendo la aplicación típica de su hoja: en VM, 0,1 µF cerámicos junto a cada patilla y un electrolítico de 100 µF; 0,01 µF entre CPL y CPH; 0,1 µF de VCP a VM; 0,47 µF en V3P3; y 10 kΩ de *pull-up* en nFAULT (el del ATmega también vale). PGND1–PGND3 a masa.
- Placa con el ATmega328P a 16 MHz, cableada como la tabla del apartado anterior, y masa común con el DRV8313.
- Fuente de laboratorio a **12 V con el límite de corriente en 0,2 A**: sin motor, el consumo es el del chip (unos pocos miliamperios según la hoja) más el de los filtros.
- Tres resistencias de 1 kΩ y tres condensadores de 1 µF (cerámicos o de película) para los filtros, y el osciloscopio de dos canales.

El firmware: `inversor_iniciar()`, `inv_paso = 104` (49,79 Hz), `inv_amplitud(128)` (m = 1), `sei()` e `inversor_habilitar()`. Lo esperado sale de la simulación del inversor con sus filtros (la referencia es una senoide ideal, no la tabla de 256 pasos, y los semipuentes, interruptores perfectos):

```spice
Inversor de referencia con secuencia cero min-max: salidas filtradas con 1 kOhm y 1 uF
.param f=49.786 m=1 vdc=12
* La portadora triangular del phase correct y las tres referencias con la secuencia cero.
Vtri tri 0 PULSE(-1 1 0 15.9375u 15.9375u 0 31.875u)
Bra ra 0 V=m*sin(2*pi*f*time)
Brb rb 0 V=m*sin(2*pi*f*time-2*pi/3)
Brc rc 0 V=m*sin(2*pi*f*time+2*pi/3)
Bz z 0 V=-(max(max(v(ra),v(rb)),v(rc))+min(min(v(ra),v(rb)),v(rc)))/2
Ba a 0 V=vdc*u(v(ra)+v(z)-v(tri))
Bb b 0 V=vdc*u(v(rb)+v(z)-v(tri))
Bc c 0 V=vdc*u(v(rc)+v(z)-v(tri))
Ra a fa 1k
Ca fa 0 1u
Rb b fb 1k
Cb fb 0 1u
Rc c fc 1k
Cc fc 0 1u
.control
tran 0.2u 60.17m 20m 0.2u
let vab = v(fa) - v(fb)
meas tran linea rms vab from=20m to=60.17m
meas tran fmax max v(fa) from=20m to=60.17m
meas tran fmin min v(fa) from=20m to=60.17m
meas tran fmed avg v(fa) from=20m to=60.17m
print linea  $ => 7,01 V
print fmax  $ => 11,09 V
print fmin  $ => 0,912 V
print fmed  $ => 6,00 V
.endc
.end
```

La tensión de línea filtrada coincide con la cuenta a mano: 0,612·12 V = 7,35 V, por la atenuación del filtro a 49,8 Hz:

```python
def atenuacion_rc(f, r=1e3, c=1e-6):
    return 1 / math.sqrt(1 + (2 * math.pi * f * r * c) ** 2)

print(round(linea_eficaz_spwm(1.0) * atenuacion_rc(49.786), 2))  # => 7.01
print(round(100 * atenuacion_rc(16e6 / 510), 2))  # => 0.51
```

El filtro deja pasar el 95 % de la fundamental y el 0,5 % de la portadora: lo que se ve en pantalla es la media.

| Medida | Dónde | Valor esperado | Margen razonable |
|---|---|---|---|
| Frecuencia del PWM | PB1 o la salida OUT1, respecto a masa | 31,37 kHz | ±0,5 % (el cristal) |
| Desfase entre los pulsos de OUT1 y OUT3 | los dos canales, disparo en OUT1 | centrados en el mismo instante | — |
| Frecuencia de la fundamental | salida filtrada de la fase a | 49,79 Hz | ±0,5 % |
| Tensión de línea filtrada, eficaz | canal 1 en la fase a, canal 2 en la b, función A − B | 7,01 V | ±5 % (resistencias, condensadores y la caída en los transistores) |
| Tensión de fase filtrada respecto a masa | fase a | de 0,91 a 11,09 V, media 6,00 V, con forma de silla | ±5 % |

Dos observaciones más. Con el canal en una fase filtrada respecto a masa verás la silla de montar de la figura de la secuencia cero; con la función A − B, una senoide limpia. Y si cambias `inv_amplitud(64)`, todo lo que oscila se reduce a la mitad mientras la media sigue en 6 V: la amplitud y la frecuencia se gobiernan por separado, que es lo que un variador necesita.

## Avería

Con el firmware nuevo, que alguien ha «ordenado», las tres salidas filtradas tienen 49,79 Hz y la misma amplitud, pero las medidas de línea salen así: V_AB = 7,0 V, V_CA = 7,0 V y V_BC = 0,0 V. Conectado al motor de gimbal, zumba y vibra sin arrancar hacia ningún lado. nFAULT está a 1 y el consumo es normal.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Una tensión de línea nula dice que dos fases son **iguales**: b y c van en fase. Las otras dos tensiones de línea son normales porque la diferencia entre a y c (o entre a y b) sigue siendo la de dos senoides desfasadas 120°:

```python
def lineas(desfase_b, desfase_c, m=1.0, pasos=3600):
    """Valores eficaces de las tres tensiones de línea (en voltios con 12 V de bus)."""
    acum = [0.0, 0.0, 0.0]
    for k in range(pasos):
        th = 2 * math.pi * k / pasos
        va = 6 * m * math.sin(th)
        vb = 6 * m * math.sin(th + desfase_b)
        vc = 6 * m * math.sin(th + desfase_c)
        for n, v in enumerate((va - vb, vb - vc, vc - va)):
            acum[n] += v * v / pasos
    return [round(math.sqrt(x) * atenuacion_rc(49.786), 2) for x in acum]

print(lineas(-2 * math.pi / 3, 2 * math.pi / 3))  # => [7.01, 7.01, 7.01]
print(lineas(2 * math.pi / 3, 2 * math.pi / 3))  # => [7.01, 0.0, 7.01]
```

En el código, la fase b usa el índice `i + 85`, el mismo que la c, en lugar de `i + 171`. Al motor le llegan dos fases iguales y una distinta: una tensión monofásica, que crea un campo que pulsa pero no gira (capítulo 15); el rotor no sabe hacia qué lado ir. La lección para revisar firmware: los desfases entre fases son números mágicos que no producen ningún error de compilación ni ningún fallo evidente en una sola fase. Comprueba siempre las tres tensiones de línea, no las de fase.
</details>

## Resumen

- Un inversor de dos niveles tiene **ocho estados**: seis dan vectores espaciales de módulo 2/3·Vdc separados 60° y dos dan el vector cero. Todo lo demás se consigue promediando.
- La onda de **seis pulsos** da la máxima fundamental posible, 2·Vdc/π de pico, pero con armónicos 5.º, 7.º, 11.º… de amplitud 1/n y sin poder regular la amplitud.
- El **SPWM** compara tres senoides con una portadora triangular; es lineal hasta m = 1, con una tensión de línea eficaz de 0,612·Vdc.
- Sumar la misma señal a las tres fases (la **secuencia cero**) no cambia nada para un motor con el neutro al aire. La inyección **min-max** amplía el límite lineal a m = 2/√3 (un 15,5 % más), y es equivalente a la **SVPWM** con los tiempos cero repartidos a partes iguales.
- Pasado ese límite, la **sobremodulación** recorta los ciclos: la fundamental crece cada vez menos hasta la de seis pulsos (4/π veces Vdc/2) y aparecen armónicos bajos.
- El **tiempo muerto** resta o suma Vdc·t_d·f_pwm según el signo de la corriente: despreciable a alta tensión de salida, importante a baja velocidad.
- El **inversor de referencia**: ATmega328P a 16 MHz y DRV8313 a 12 V; Timer1 y Timer2 en *phase correct* de 8 bits sin preescalado (31,37 kHz, pulsos centrados, OCR con doble búfer), arrancados a la vez con GTCCR; tabla senoidal de 256 entradas, DDS de 32 bits (6.845.104 para 50 Hz, como en el capítulo 8) y secuencia cero min-max en enteros, en 141 ciclos por actualización. simavr no simula el modo *phase correct*: el contador se comprueba con un modelo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un motor conectado en triángulo no tiene neutro. ¿Sigue valiendo la inyección de secuencia cero?</summary>

Sí. En triángulo, cada bobina está entre dos fases, así que ve una tensión de línea: v_a − v_b, v_b − v_c o v_c − v_a. Si a las tres tensiones de fase se les suma la misma señal v₀, en cada diferencia se cancela. La conclusión es la misma que en estrella, aunque por otro camino: lo que importa es que el motor solo responde a las **diferencias** entre fases. Lo que sí cambia en triángulo es que, si el propio motor tiene una fuerza contraelectromotriz con tercer armónico (los de imanes con fcem trapezoidal), puede circular una corriente por dentro del triángulo que el inversor no controla; es una de las razones por las que los motores de los accionamientos suelen ir en estrella.
</details>

<details class="ej" markdown="1">
<summary>2. Con Vdc = 12 V, se pide un vector de 6 V a 40°. Calcula T1, T2 y T0 en un periodo de PWM del inversor de referencia y los ciclos de trabajo de las tres fases.</summary>

El vector está en el sector 1 (entre V1, 100, y V2, 110). Los tiempos salen de las fórmulas del capítulo, con Ts = 510/16 MHz = 31,875 µs; los ciclos, de la función `ciclos_svpwm` con m = V/(Vdc/2) = 1:

```python
TS = 510 / 16e6
t1 = math.sqrt(3) * 6 / 12 * TS * math.sin(math.radians(20))
t2 = math.sqrt(3) * 6 / 12 * TS * math.sin(math.radians(40))
print(round(t1 * 1e6, 2), round(t2 * 1e6, 2), round((TS - t1 - t2) * 1e6, 2))  # => 9.44 17.74 4.69
print([round(d, 3) for d in ciclos_svpwm(1.0, math.radians(40))])  # => [0.926, 0.63, 0.074]
```

T1 = 9,44 µs, T2 = 17,74 µs y T0 = 4,69 µs, repartido en 2,35 µs de 000 y otros tantos de 111. La fase a está arriba en V1 y en V2, más la mitad de T0: (9,44 + 17,74 + 2,35)/31,875 = 0,926. La b solo en V2 más la mitad de T0: (17,74 + 2,35)/31,875 = 0,630. La c solo durante el 111: 0,074. Comprueba que coinciden con los de la inyección min-max: `ciclos_minmax(1.0, math.radians(40))` da lo mismo. Con m = 1 se está por debajo del límite (1,155) y T0 todavía es positivo.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA te propone este arranque: Timer1 en fast PWM de 8 bits (WGM10 y WGM12) y Timer2 en phase correct, «porque así la fase a y la b van más finas». ¿Qué pasa?</summary>

Los dos temporizadores dejan de tener la misma portadora. El Timer1 en *fast PWM* sin preescalado cuenta de 0 a 255 y vuelve a 0 de golpe: 256 ciclos, 62,5 kHz, con pulsos alineados al principio del periodo y un ciclo de trabajo de (OCR + 1)/256. El Timer2 sigue a 31,37 kHz con pulsos centrados y OCR/255. Las tensiones medias casi coinciden (el motor giraría), pero:

- las tres fases ya no conmutan en instantes relacionados: no hay un momento común con las tres abajo para medir la corriente, y el rizado de corriente aumenta porque los pulsos de una fase no están alineados con los de las otras;
- la fase a y la b conmutan el doble de veces que la c: el doble de pérdidas de conmutación en esos dos semipuentes, y un desequilibrio térmico en el chip;
- los dos modos interpretan el mismo OCR de forma distinta (OCR = 0 en *fast PWM* da un pulso de un ciclo; en *phase correct*, ninguno), así que las tres fases ya no tienen exactamente la misma ganancia ni el mismo cero.

No hay nada «más fino»: la resolución es la misma (8 bits) en los dos modos. La regla para revisar este código: las tres fases de un inversor tienen que tener la **misma portadora, el mismo modo y el mismo origen de tiempos**.
</details>
