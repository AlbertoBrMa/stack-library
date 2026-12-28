# Sobretensiones

Los capítulos anteriores protegían de corrientes excesivas: el cable se calienta, el automático o el fusible corta. Una sobretensión es otro problema. La corriente puede ser normal y, sin embargo, durante unos microsegundos la tensión entre dos conductores llega a varios kilovoltios y perfora un aislamiento, o durante horas se queda en 380 V donde tendría que haber 230 V y quema todo lo que se conectó pensando en 230 V. Ni el automático ni el diferencial ven nada de eso.

En este capítulo vas a distinguir las sobretensiones **transitorias** (rayo, maniobras) de las **permanentes** (el neutro cortado), entender qué es una categoría de sobretensión, cuándo exige el REBT un protector, cómo funciona por dentro el varistor de un protector, qué significan `Uc`, `Up` e `In` en su placa, por qué medio metro de cable de conexión cambia el resultado y por qué un protector de transitorias no sirve de nada frente a un neutro cortado. Simularás con ngspice el impulso normalizado de 8/20 µs y un varistor de ejemplo, y elegirás el protector del local de referencia.

## Transitorias y permanentes

Las dos familias se parecen en el nombre y en nada más:

- **Sobretensiones transitorias**: duran de microsegundos a pocos milisegundos y llegan a kilovoltios. Las provocan un rayo que cae en una línea o cerca de ella (la tensión inducida en los cables por el campo del rayo), la maniobra de interruptores en la red o en la propia instalación (cortar la corriente de una carga inductiva) y los defectos en la red de distribución. Dañan perforando aislamientos y destruyendo la electrónica de entrada de los aparatos.
- **Sobretensiones permanentes** (o temporales, a frecuencia de red): duran de segundos a horas y su valor es de cientos de voltios, a 50 Hz. La causa típica en baja tensión es la pérdida del neutro aguas arriba (una conexión rota o un neutro cortado en la acometida), que deja la estrella de cargas sin centro, y algunos defectos de la red de media tensión. Dañan por calentamiento: fuentes de alimentación, condensadores y motores trabajan horas a un 50 o 70 % por encima de su tensión.

El REBT, con carácter general, trata solo las primeras (la excepción es la recarga del vehículo eléctrico, al final del capítulo). La ITC-BT-23 se titula «Protección contra sobretensiones», pero su objeto son «las sobretensiones transitorias que se transmiten por las redes de distribución y que se originan, fundamentalmente, como consecuencia de las descargas atmosféricas, conmutaciones de redes y defectos en las mismas». Ni siquiera trata la descarga directa del rayo sobre el edificio, que es asunto del Código Técnico de la Edificación (el pararrayos). Las permanentes las verás al final del capítulo, con su propia protección.

## Las categorías: cuánto aguanta cada aparato

La idea de la ITC-BT-23 es la **coordinación del aislamiento**: no se trata de impedir que haya sobretensiones, sino de garantizar que, en cada punto de la instalación, lo que llega no supera lo que aguanta lo que hay allí. Para eso clasifica los equipos en cuatro **categorías de sobretensión** según su **tensión soportada a impulsos** (con la onda de tensión normalizada de 1,2/50 µs) y su lugar en la instalación. Para 230/400 V, su tabla 1 fija:

| Categoría | Tensión soportada a impulsos | Dónde está | Ejemplos de la ITC-BT-23 |
|---|---|---|---|
| IV | 6 kV | En el origen, aguas arriba del cuadro | Contadores, equipos principales de protección contra sobreintensidades |
| III | 4 kV | Instalación fija | Cuadros, embarrados, aparamenta, tomas, cables, motores con conexión fija |
| II | 2,5 kV | Equipos que se conectan a la instalación | Electrodomésticos, herramientas portátiles |
| I | 1,5 kV | Equipos muy sensibles, protegidos fuera de ellos | Ordenadores, electrónica muy sensible |

La tabla es una escalera: una sobretensión que entra por la acometida tiene que encontrarse con aparatos cada vez más débiles a medida que avanza, y en cada escalón alguien tiene que haberla rebajado. Si no se hace nada, la instalación confía en que lo que llega no pase de lo que aguanta la categoría más débil conectada; si se pone un protector, su **nivel de protección** `Up` tiene que quedar por debajo de la tensión soportada de lo que protege. La propia instrucción lo describe como una protección «en cascada» de tres niveles: basta, media y fina.

## Cuándo hay que protegerse

La ITC-BT-23 distingue dos situaciones:

- **Situación natural**: la instalación se alimenta por una red **enteramente subterránea**. El riesgo se considera bajo y basta con que los equipos cumplan su categoría; no se exige protector. (Una línea aérea de conductores aislados con pantalla puesta a tierra en los dos extremos cuenta como subterránea).
- **Situación controlada**: la instalación se alimenta por una **línea aérea** con conductores desnudos o aislados, o la incluye. Hace falta protección contra sobretensiones de origen atmosférico en el origen de la instalación. También es situación controlada la natural en la que «es conveniente» proteger por continuidad de servicio, valor de los equipos o pérdidas irreparables.

La Guía Técnica de la ITC-BT-23 (revisión de noviembre de 2019) concreta esa conveniencia con dos tablas. La tabla A recoge los casos en los que es **obligatorio**: alimentación por línea aérea, riesgo para la vida humana (soporte vital, por ejemplo), servicios públicos, locales de pública concurrencia con servicios de seguridad no autónomos, edificios con pararrayos según el CTE (con protector de tipo 1) y los puntos de recarga de vehículos eléctricos de la ITC-BT-52. La tabla B, los casos en los que es **recomendable**: entre otros, los locales de pública concurrencia sin servicios de seguridad no autónomos, las instalaciones en provincias con al menos 20 días de tormenta al año y las de comercios e industrias con equipos sensibles o caros.

El local de referencia se alimenta por la línea subterránea del capítulo 3: situación natural. Es de pública concurrencia (capítulo 19), pero su alumbrado de emergencia es de aparatos autónomos, así que cae en la tabla B: recomendado. Con una caja registradora, un rack con SAI, los controladores de la cámara frigorífica y la electrónica de la bomba de calor, la decisión razonable es ponerlo. El REBT, de hecho, lo prevé en el cuadro: la ITC-BT-17 incluye entre los dispositivos generales de mando y protección el «dispositivo de protección contra sobretensiones, según ITC-BT-23, si fuese necesario».

## La forma del rayo: 8/20 y 10/350

Para ensayar un protector hay que inyectarle una corriente de forma conocida. Las normas usan impulsos definidos por dos tiempos: el **tiempo de frente** `T1` (1,25 veces lo que tarda en subir del 10 % al 90 % de la cresta, medido desde un origen virtual) y el **tiempo hasta el semivalor** `T2` (desde ese origen hasta que baja a la mitad en la cola). Dos impulsos de corriente importan aquí:

- **8/20 µs**: el que representa las corrientes inducidas y las que llegan por la red tras repartirse. Con él se ensayan los protectores de **tipo 2**.
- **10/350 µs**: el que representa una parte de la corriente directa del rayo, con mucha más carga y energía. Con él se ensayan los de **tipo 1**.

Una forma cómoda de escribir el 8/20 es `i = Ip·(t/3τ)³·e^(3 − t/τ)`, que tiene su cresta `Ip` en `t = 3τ`; con `τ = 3,9 µs` da un 8/20 casi exacto. El 10/350 se escribe bien como diferencia de dos exponenciales:

```python
import cmath
import math

TAU_8_20 = 3.9e-6                     # s
T_COLA, T_FRENTE = 470e-6, 4.06e-6    # s, doble exponencial del 10/350
T_PICO = math.log(T_COLA / T_FRENTE) * T_COLA * T_FRENTE / (T_COLA - T_FRENTE)
K_10_350 = 1 / (math.exp(-T_PICO / T_COLA) - math.exp(-T_PICO / T_FRENTE))


def onda_8_20(t, i_pico):
    return 0.0 if t <= 0 else i_pico * (t / (3 * TAU_8_20)) ** 3 * math.exp(3 - t / TAU_8_20)


def onda_10_350(t, i_pico):
    if t <= 0:
        return 0.0
    return i_pico * K_10_350 * (math.exp(-t / T_COLA) - math.exp(-t / T_FRENTE))


def muestras(onda, i_pico, fin=3e-3, dt=1e-8):
    return [(n * dt, onda(n * dt, i_pico)) for n in range(int(fin / dt))]


def frente_y_cola(onda):
    """T1 y T2 en µs, con el origen virtual de la norma."""
    s = muestras(onda, 1.0)
    t10 = next(t for t, i in s if i >= 0.1)
    t90 = next(t for t, i in s if i >= 0.9)
    k = max(range(len(s)), key=lambda n: s[n][1])
    t50 = next(t for t, i in s[k:] if i <= 0.5)
    t1 = 1.25 * (t90 - t10)
    origen = t10 - 0.1 * t1
    return round(t1 * 1e6, 1), round((t50 - origen) * 1e6, 1)


print(frente_y_cola(onda_8_20))      # => (8.0, 19.9)
print(frente_y_cola(onda_10_350))    # => (10.0, 349.9)
```

Lo que distingue a los dos no es la cresta, sino lo que hay debajo de la curva: la **carga** `Q = ∫i·dt`, que decide cuánto se calienta un explosor o cuánto se funde un electrodo, y la **energía específica** `W/R = ∫i²·dt`, que es la `I²t` del capítulo 15 aplicada a un impulso y decide cuánto se calienta un varistor o un conductor. Compara el impulso mínimo de un tipo 2 (5 kA de 8/20) con el de un tipo 1 (12,5 kA de 10/350), los mínimos que da la Guía de la ITC-BT-23:

```python
def carga_y_energia(onda, i_pico, dt=1e-8):
    s = muestras(onda, i_pico, dt=dt)
    return sum(i for _, i in s) * dt, sum(i * i for _, i in s) * dt


q2, w2 = carga_y_energia(onda_8_20, 5000)
q1, w1 = carga_y_energia(onda_10_350, 12500)
print(round(q2, 3), round(w2))      # => 0.087 304
print(round(q1, 2), round(w1))      # => 6.11 39547
print(round(q1 / q2), round(w1 / w2))   # => 70 130
```

Con solo 2,5 veces más cresta, el 10/350 lleva 70 veces más carga y 130 veces más energía específica. Un varistor de tipo 2 que aguanta sin despeinarse una y otra vez su impulso de 5 kA de 8/20 revienta con el de un rayo directo. Por eso los de tipo 1 son otro aparato (normalmente un explosor) y por eso, cuando hay pararrayos, la Guía pide tipo 1 en el origen.

![Gráfica de dos impulsos de corriente frente al tiempo, de 0 a 600 µs, con la corriente en kA de 0 a 14. El impulso 8/20 µs de 5 kA es una aguja estrecha pegada al eje vertical, que sube en 8 µs y ha bajado a la mitad a los 20 µs. El impulso 10/350 µs de 12,5 kA sube casi igual de deprisa pero baja muy despacio: a los 350 µs aún vale 6,25 kA y a los 600 µs, unos 3,7 kA. Rótulos: carga 0,087 C y energía específica 304 J/Ω para el 8/20; carga 6,1 C y 39 547 J/Ω para el 10/350.](figures/18-surge-waveforms.svg "El impulso de ensayo de un tipo 2 (8/20) y el de un tipo 1 (10/350): la diferencia está en el área")

Para usar la misma onda en ngspice, una fuente de corriente de comportamiento con la misma fórmula. La netlist mide los dos tiempos con `meas` sobre una resistencia de 1 Ω (la tensión en voltios es la corriente en amperios) y comprueba la carga:

```spice
Onda de corriente 8/20 de 5 kA sobre una resistencia de 1 ohmio
B1 0 a I = 5k*pow(time/11.7u, 3)*exp(3 - time/3.9u)
R1 a 0 1
.control
tran 10n 80u 0 10n
meas tran ipico max v(a)
meas tran t10 when v(a)=500 rise=1
meas tran t90 when v(a)=4500 rise=1
meas tran t50 when v(a)=2500 fall=1
let frente = 1.25*(t90 - t10)
let origen = t10 - 0.1*frente
let cola = t50 - origen
meas tran carga integ v(a) from=0 to=80u
print ipico  $ => 5 kV
print frente  $ => 8,00 µs
print cola  $ => 19,9 µs
print carga  $ => 87,0 mV ±1 %
.endc
.end
```

(La «carga» sale en V·s porque se integra una tensión; con 1 Ω son 0,087 C. Los 80 µs no recogen toda la cola, pero sí más del 99,9 % del área).

## El protector por dentro

Un protector contra sobretensiones (en las normas, *SPD*; en las guías del Ministerio, «dispositivo de protección contra sobretensiones transitorias») es un elemento **muy no lineal** conectado entre los conductores y tierra: casi aislante a la tensión de red y casi un cortocircuito por encima de cierta tensión. Mientras dura el impulso deriva la corriente a tierra y deja entre sus bornes una tensión limitada; cuando el impulso pasa, vuelve a aislar.

El componente de los tipos 2 y 3 es el **varistor de óxido de zinc**: una pastilla de granos de ZnO cuyas fronteras se comportan como uniones semiconductoras en serie y en paralelo. Su curva tensión-corriente se aproxima con una ley de potencias `I = I_ref·(U/U_ref)^α`, con exponentes de 20 a 50 en la zona útil, y a corrientes muy altas aparece la resistencia de los propios granos en serie. Este libro usa un **varistor de ejemplo**, no el de un fabricante: 1 mA a 430 V, `α = 25` y 0,1 Ω en serie. Son valores del orden de los de un varistor para 275 V eficaces, elegidos para que el modelo dé unos 1,3 kV con 5 kA; para un cálculo real se usa la curva del fabricante.

```python
def u_varistor(i):
    """Tensión (V) del varistor de ejemplo con una corriente i (A)."""
    return 430 * (i / 1e-3) ** (1 / 25) + 0.1 * i


def i_varistor(u):
    """Corriente (A) del varistor de ejemplo a una tensión u (V), sin la resistencia en serie."""
    return 1e-3 * (abs(u) / 430) ** 25


print(round(u_varistor(1e-3)), round(u_varistor(5000)), round(u_varistor(10000)))   # => 430 1297 1819
print(f"{i_varistor(230 * math.sqrt(2)):.1e}")   # => 9.3e-07
```

Con 5 kA, 1.297 V; con el doble de corriente, solo un 40 % más de tensión: eso es «limitar». Y en la cresta de la red (325 V), menos de 1 µA: nada.

![Curva tensión-corriente del varistor de ejemplo, con la corriente en escala logarítmica de 1 µA a 10 kA y la tensión de 0 a 2,5 kV. La curva es casi horizontal: 325 V a menos de 1 µA, 430 V a 1 mA, unos 700 V hacia 100 A, 1,3 kV a 5 kA y 1,8 kV a 10 kA, donde se curva hacia arriba por la resistencia en serie. Líneas horizontales discontinuas marcan 389 V (la cresta de 275 V eficaces, la tensión máxima de servicio permanente) y 2,5 kV (la tensión soportada de la categoría II). Un punto marca el nivel de protección: 1,30 kV con la corriente nominal de 5 kA.](figures/18-varistor-curve.svg "Varistor de ejemplo: casi aislante a la tensión de red y casi un cortocircuito con un impulso")

Los datos de la placa de un protector salen de esa curva:

- **Tensión máxima de servicio permanente** `Uc`: la tensión eficaz que aguanta indefinidamente sin conducir apreciablemente. La Guía de la ITC-BT-23 pide, para una red TT de 230/400 V, más de 230·1,1 = 253 V; el valor comercial habitual es 275 V.
- **Corriente nominal de descarga** `In`: la cresta de 8/20 µs que aguanta repetidamente sin degradarse. La Guía, con la UNE-HD 60364-5-534, pide al menos 5 kA en los de tipo 2.
- **Corriente máxima de descarga** `Imax`: la cresta de 8/20 que aguanta una vez. Se ensaya con ella, pero no se diseña con ella.
- **Corriente de impulso** `Iimp`: en los de tipo 1, la cresta de 10/350 que aguantan; al menos 12,5 kA según la Guía.
- **Nivel de protección** `Up`: la tensión máxima entre sus bornes durante el ensayo con `In`. Es la cifra que se compara con la categoría.

Dos piezas más completan el aparato. Un **desconectador térmico** separa el varistor de la red si se calienta (un varistor envejecido conduce cada vez más a la tensión de red, y uno que ha recibido más de lo que aguanta puede quedar en cortocircuito); un indicador cambia de color para avisar de que hay que sustituirlo. Y un **dispositivo de respaldo** aguas arriba (el fusible o el automático que indica el fabricante) despeja el cortocircuito si el varistor falla así; la Guía pide instalarlo cuando el protector no lo lleva incorporado, para que su fallo no dispare el general.

Los protectores de **tipo 1** suelen llevar un **explosor**: dos electrodos con un hueco que ceban un arco por encima de cierta tensión. Aguantan mucha carga, pero una vez cebados mantienen el arco con la propia tensión de la red (la **corriente subsiguiente**) hasta el paso por cero, y su tensión de cebado es alta. Por eso se combinan en cascada con varistores aguas abajo.

## Elegir el protector del local

Con todo lo anterior, la elección para el cuadro general del local de referencia es casi una lista de comprobación:

- **Tipo 2**: no hay pararrayos ni línea aérea, así que no hace falta tipo 1.
- `Uc ≥ 253 V`: uno de 275 V.
- `In ≥ 5 kA` de 8/20.
- `Up` por debajo de la tensión soportada de lo que protege. Si lo más débil fuera categoría II, 2,5 kV; los fabricantes ofrecen tipos 2 con `Up` de 1,5 kV o menos, y conviene ir por ahí porque los cables de conexión suman (lo verás enseguida).
- **Conexión en TT**: entre cada conductor, incluido el neutro, y la tierra de la instalación (ITC-BT-23, apartado 3.2). En TT puede ir aguas arriba del diferencial o aguas abajo si este es de tipo S; en el local va justo después del IGA, antes de los diferenciales de grupo, para que una descarga a tierra a través del protector no dispare ninguno.
- **Conductor de tierra**: de cobre de al menos 4 mm² desde el protector hasta el borne de tierra de la instalación (Guía, apartado D).
- **Respaldo**: el que indique el fabricante.
- **Cascada**: la Guía recomienda tipos 2 adicionales en instalaciones largas con cuadros secundarios, «cada 10 m aproximadamente» según la UNE-CLC/TS 61643-12. El cuadro secundario de climatización del local está a 25 m del general y alimenta la electrónica de la bomba de calor y del compresor de la cámara: lleva otro tipo 2. La coordinación entre los dos (la longitud mínima de cable entre ellos o una inductancia de desacoplo) la da el fabricante.

## Los cables del protector también cuentan

El protector limita la tensión **entre sus bornes**. Lo que ve el aparato protegido es la tensión entre el punto donde se conecta el protector a la barra y la tierra, y entre medias están los cables de conexión: el que va de la barra al protector y el que va del protector al borne de tierra. Por esos cables pasa la corriente del impulso, y un cable tiene inductancia: del orden de 1 µH por metro de bucle. Con un frente de microsegundos, eso es una tensión enorme:

```python
dt = 1e-9
didt = max((onda_8_20((n + 1) * dt, 5000) - onda_8_20(n * dt, 5000)) / dt for n in range(20000))
print(round(didt / 1e9, 2))                         # => 0.75
for metros in (0.5, 1.5):
    print(metros, round(metros * 1e-6 * didt))
```

```text
0.5 374
1.5 1121
```

Un impulso de 5 kA de 8/20 sube a 0,75 kA/µs en su frente. Cada metro de cable añade unos 750 V en ese instante, que se suman a lo que deja el varistor. El máximo de la suma no es exactamente la suma de los máximos (la pendiente máxima llega antes que la cresta), y la sección «Con el ordenador» lo simula. La consecuencia práctica es una regla de montaje que repiten todas las guías de los fabricantes: conexiones **lo más cortas y rectas posible**, con el protector pegado a la barra y su borne de tierra cerca del borne principal, y sin bucles. Un `Up` de 1,3 kV montado con metro y medio de cable trenzado por el cuadro se convierte en 2,1 kV en la barra.

## Sobretensiones permanentes: el neutro cortado

Ahora el otro problema. En una red trifásica de cuatro hilos, las cargas monofásicas se reparten entre las tres fases y el neutro las une en el centro de la estrella. Mientras el neutro está conectado, cada carga ve 230 V aunque las tres fases estén desequilibradas: el neutro lleva la diferencia. Si el neutro se corta aguas arriba del cuadro (un borne flojo en la caja de protección, un neutro roto en la acometida), el centro de la estrella queda **flotando** y se va a donde lo llevan las cargas: hacia la fase más cargada. Las fases poco cargadas suben hacia los 400 V entre fases.

El cálculo es el del nudo de Millman. Con las cargas modeladas como resistencias (una simplificación: motores y fuentes no lo son), la tensión del centro flotante es la media de las tensiones de fase ponderada por las admitancias:

```python
A = cmath.exp(2j * math.pi / 3)
FASES = (230, 230 * A**2, 230 * A)       # L1, L2 (−120°) y L3 (+120°), en V


def sin_neutro(p1, p2, p3):
    """Tensiones (V) en las cargas monofásicas, de potencias en W a 230 V, si se corta el neutro."""
    y = [p / 230**2 for p in (p1, p2, p3)]
    centro = sum(u * yk for u, yk in zip(FASES, y)) / sum(y)
    return [round(abs(u - centro)) for u in FASES]


print(sin_neutro(1500, 1500, 1500))     # => [230, 230, 230]
print(sin_neutro(1500, 2100, 200))      # => [231, 169, 328]
```

Con cargas iguales no pasa nada. La segunda línea es el local por la noche, cerrado: en L1 un mural refrigerado (1,5 kW), en L2 otro y el rótulo del escaparate (2,1 kW) y en L3 solo el rack de la caja y el alumbrado de emergencia (200 W). Sin neutro, el rack y las emergencias ven **328 V** durante horas, y el escaparate, 169 V. Las cargas trifásicas (compresor, bomba de calor) no usan el neutro y siguen bien.

![Diagrama fasorial de tensiones. Desde el centro de la red N salen tres fasores de 230 V hacia L1, L2 y L3, separados 120 grados. Un punto N', el centro flotante de las cargas, está desplazado unos 102 V desde N hacia L1 y L2, las fases más cargadas. Tres flechas desde N' hasta L1, L2 y L3 representan las tensiones que ven las cargas; una leyenda da sus valores: la carga de L1, de 1500 W, ve 231 V; la de L2, de 2100 W, 169 V, y la de L3, de solo 200 W, 328 V, con la flecha más larga, resaltada.](figures/18-floating-neutral.svg "Con el neutro cortado, el centro de la estrella se va hacia las fases más cargadas")

¿Y el protector de transitorias? Su varistor está pensado para 275 V permanentes; a 328 V eficaces su cresta es de 464 V, por encima del codo de 430 V. Calcula la potencia media que disipa a varias tensiones eficaces:

```python
def potencia_varistor(u_eficaz, n=2000):
    total = 0.0
    for k in range(n):
        u = u_eficaz * math.sqrt(2) * math.sin(2 * math.pi * k / n)
        total += abs(u) * i_varistor(u)
    return total / n


for u in (230, 275, 328, 400):
    print(u, f"{potencia_varistor(u):.2g} W")
```

```text
230 4.7e-05 W
275 0.0049 W
328 0.48 W
400 83 W
```

A 328 V el varistor de ejemplo disipa medio vatio de forma continua, que ya lo calienta y lo envejece, y a 400 V, más de 80 W: se calienta hasta que su desconectador térmico lo saca de servicio (en el mejor caso) o se destruye. **Un protector de transitorias no protege contra sobretensiones permanentes**; al contrario, es una de sus víctimas.

La protección contra las permanentes es otro aparato: un relé de máxima tensión que vigila cada fase y, si la tensión pasa de un umbral durante un tiempo, abre el interruptor general mediante una bobina de disparo o un módulo acoplado. Su norma de producto es la UNE-EN 50550 (dispositivos de protección contra sobretensiones a frecuencia industrial, POP). El REBT vigente no la exige con carácter general, con una excepción: la ITC-BT-52 (apartado 6.4) pide que todos los circuitos de recarga del vehículo eléctrico estén protegidos contra sobretensiones temporales, con aparatos previstos para hasta 440 V entre fase y neutro (capítulo 23). Hay una reforma del reglamento en trámite, notificada a la Comisión Europea en 2025, pero a fecha de cierre de este libro su texto no está publicado en el BOE: si ves que una guía o un catálogo la cita como obligatoria, comprueba primero en el BOE qué está en vigor.

## Con el ordenador

Simula el protector del local con ngspice: el impulso de 5 kA de 8/20 entra en la barra, el varistor de ejemplo cuelga de ella a través de sus cables de conexión y se compara lo que ve la barra con 0,5 m y con 1,5 m de cable (0,5 y 1,5 µH). El varistor es una fuente de corriente de comportamiento con la ley de potencias, la resistencia de 0,1 Ω en serie y una de 10 MΩ en paralelo para que el punto de trabajo inicial no sea singular. La red de 230 V no se dibuja: durante 60 µs apenas cambia.

```spice
Protector de tipo 2 con cables de conexion de 0,5 m y de 1,5 m
* Impulso 8/20 de 5 kA en cada barra
B1 0 b1 I = 5k*pow(time/11.7u, 3)*exp(3 - time/3.9u)
B2 0 b2 I = 5k*pow(time/11.7u, 3)*exp(3 - time/3.9u)
* Cables de conexion (1 uH por metro), resistencia de los granos y varistor
L1 b1 m1 0.5u
R1 m1 v1 0.1
BV1 v1 0 I = 1m*sgn(v(v1))*pow(abs(v(v1))/430, 25)
Rf1 v1 0 10meg
L2 b2 m2 1.5u
R2 m2 v2 0.1
BV2 v2 0 I = 1m*sgn(v(v2))*pow(abs(v(v2))/430, 25)
Rf2 v2 0 10meg
.control
tran 10n 60u 0 10n
meas tran up max v(m1)
meas tran barra1 max v(b1)
meas tran barra2 max v(b2)
print up  $ => 1,30 kV
print barra1  $ => 1,45 kV
print barra2  $ => 2,14 kV
.endc
.end
```

En bornes del varistor, 1,30 kV: su `Up` con 5 kA. En la barra, con medio metro de cable, 1,45 kV; con metro y medio, 2,14 kV, a solo 360 V de los 2,5 kV de la categoría II. Y la cresta en la barra llega antes que la del varistor (busca `at=` en la salida de `meas`): la pone la pendiente del frente, no la cresta de la corriente. Prueba a cambiar `5k` por `10k` en las dos fuentes: el varistor apenas sube, pero los cables doblan su aportación.

## Avería

Un estudio sobre papel. Un lunes por la mañana, en una tienda parecida al local de referencia, la caja registradora no arranca, la fuente del rack está quemada, el alumbrado de emergencia de la sala tiene varias unidades muertas y el indicador del protector de sobretensiones del cuadro está en rojo. Los murales refrigerados y la cámara funcionan. La distribuidora confirma que el domingo por la noche se reparó un neutro suelto en la caja de seccionamiento de la calle, y no hubo tormentas en toda la semana. El titular está convencido de que el protector «no ha funcionado» y pide cambiarlo por uno «más gordo».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

No fue un rayo ni una maniobra: fue una **sobretensión permanente** por el neutro suelto. El patrón de daños lo delata. Lo que se ha roto cuelga de la fase con poca carga (el rack, la caja y las emergencias), lo que sigue funcionando está en las fases cargadas (los murales) o es trifásico (la cámara). Con las cargas de la noche, la cuenta de la sección anterior da del orden de 330 V en esa fase durante horas:

```python
print(sin_neutro(1500, 2100, 200))      # => [231, 169, 328]
print(sin_neutro(1500, 2100, 50))       # => [232, 167, 342]
```

Si además alguna emergencia había fallado antes y la carga de L3 era aún menor, la tensión subió más. Las fuentes de alimentación de 230 V no están hechas para eso.

El protector **sí ha funcionado**, pero como víctima: su varistor, de 275 V, ha disipado vatios durante horas y su desconectador térmico lo ha separado (el indicador en rojo). Cambiarlo por uno «más gordo» de transitorias no evitaría nada la próxima vez. Lo que protege contra esto es un relé de máxima tensión (UNE-EN 50550) que abra el general. Las decisiones, que toma quien proyecta o mantiene: sustituir el protector de transitorias (está fuera de servicio y deja la instalación sin protección contra rayos), valorar un protector contra sobretensiones permanentes y repartir las cargas que se quedan encendidas por la noche entre las tres fases, que reduce el desequilibrio aunque no lo elimina. La reclamación a la distribuidora es otro asunto, con el parte de la avería de la red.
</details>

## Resumen

- **Transitorias** (rayo, maniobras): microsegundos y kilovoltios; las trata la ITC-BT-23. **Permanentes** (neutro cortado): horas a 50 Hz y cientos de voltios; la ITC-BT-23 no las trata.
- Las **categorías** I a IV (1,5, 2,5, 4 y 6 kV a 230/400 V) ordenan la tensión soportada a impulsos de cada parte de la instalación; el `Up` del protector tiene que quedar por debajo de lo que protege.
- **Situación natural** (red subterránea): sin protector obligatorio. **Controlada** (línea aérea, o natural con razones para proteger): protector en el origen. La Guía de la ITC-BT-23 lo hace obligatorio o recomendado según sus tablas A y B; en un local de pública concurrencia sin servicios de seguridad no autónomos, recomendado.
- **8/20** (tipo 2) y **10/350** (tipo 1): con 2,5 veces más cresta, el 10/350 lleva 70 veces más carga y 130 veces más energía específica.
- El varistor de ZnO es casi aislante a la tensión de red y limita a `Up` con su corriente nominal. Placa: `Uc` > 253 V en TT 230/400 V (275 V), `In` ≥ 5 kA de 8/20, `Iimp` ≥ 12,5 kA de 10/350 en tipo 1, `Up` según la categoría.
- En TT, entre cada conductor (neutro incluido) y tierra, aguas arriba del diferencial o aguas abajo de uno S, con 4 mm² de cobre a tierra (16 mm² en tipo 1) y su respaldo. Tipos 2 adicionales en cuadros secundarios alejados.
- **Cada metro de cable de conexión** añade del orden de 750 V a un 8/20 de 5 kA: conexiones cortas y rectas.
- Con el neutro cortado, las fases poco cargadas suben hacia 400 V. El protector de transitorias no protege y se calienta; hace falta un relé de máxima tensión (UNE-EN 50550), que hoy el REBT solo exige en los circuitos de recarga del vehículo eléctrico (ITC-BT-52, 6.4).

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un catálogo anuncia un protector de tipo 2 «con Imax de 40 kA». Otro, uno con «In de 20 kA e Imax de 40 kA». ¿Qué cifra comparas con lo que pide la Guía y qué significa cada una?</summary>

La que se compara con la Guía es `In`, la corriente nominal de descarga: la cresta de 8/20 que el protector aguanta **repetidamente** sin degradarse, y la que define su `Up`. La Guía pide al menos 5 kA. `Imax` es la cresta de 8/20 que aguanta **una vez** en ensayo; dice cuánto margen tiene antes de destruirse, no cómo se comporta en servicio. El primer catálogo no da `In`, así que no sabes si cumple: hay que pedir la hoja técnica. El segundo cumple de sobra. Fíjate también en que un `Up` que no diga con qué corriente se midió no se puede comparar: el `Up` de la placa es el que corresponde a `In`.
</details>

<details class="ej" markdown="1">
<summary>2. Con `sin_neutro`, busca el reparto de 3 kW de cargas monofásicas entre las tres fases que da la tensión más alta en alguna carga, si las potencias van de 100 W en 100 W y ninguna fase queda vacía. ¿Por qué no llega a 400 V?</summary>

Basta recorrer todos los repartos:

```python
repartos = [(p1, p2, 3000 - p1 - p2) for p1 in range(100, 2801, 100)
            for p2 in range(100, 2901 - p1, 100)]
peor = max(repartos, key=lambda p: max(sin_neutro(*p)))
print(peor, sin_neutro(*peor))      # => (100, 100, 2800) [379, 379, 23]
```

El peor caso es una fase muy cargada y dos casi vacías: 379 V en las dos ligeras. La fase cargada, de impedancia mucho menor, arrastra el centro de la estrella casi hasta ella (su carga solo ve 23 V), y las cargas ligeras quedan casi entre fases, a 400 V. No llegan del todo porque sus propias admitancias tiran un poco del centro hacia ellas: con 100 W frente a 2.800 W, ese tirón es de unos 20 V. Si las dos fases ligeras estuvieran vacías del todo, la tensión no importaría (no habría nada que quemar); el caso dañino real es justo el del ejercicio: lo poco que queda encendido en las fases ligeras (una fuente, un router, un piloto) recibe casi 400 V.
</details>

<details class="ej" markdown="1">
<summary>3. En la memoria de una vivienda con un único diferencial general instantáneo, el protector de sobretensiones aparece dibujado aguas abajo del diferencial, «para que también quede protegido por él». ¿Qué le dirías a quien la firma?</summary>

Que la Guía de la ITC-BT-23 dice lo contrario y explica por qué. Cuando el protector actúa, deriva a tierra la corriente del impulso; si está aguas abajo de un diferencial, esa corriente pasa por el diferencial como corriente diferencial y puede dispararlo: la vivienda se queda sin luz en cada tormenta aunque no haya ningún defecto. Por eso, en TT, el protector puede ir aguas abajo solo si el diferencial es de tipo S (que no reacciona a impulsos tan breves), y en viviendas con un único diferencial debe ir **aguas arriba**, entre el interruptor general y el diferencial. Que el protector quede «sin protección diferencial» no es un problema: su envolvente no es accesible, su fallo en cortocircuito lo despeja el dispositivo de respaldo del fabricante y la corriente que deriva a tierra es la del impulso, no una corriente de defecto con la que alguien pueda tocar una masa.
</details>
