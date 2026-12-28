# El transformador real

El capítulo 24 de *Circuitos* presentó el transformador en dos pasos: el ideal, que multiplica la tensión por la relación de espiras y divide la corriente por lo mismo, y una lista de las cuatro cosas en que se aleja de él un transformador de verdad (pérdidas en el cobre, corriente de vacío, pérdidas en el hierro y flujo de dispersión), con un modelo en ngspice hecho con dos bobinas acopladas. Ese modelo daba los números, pero no decía de dónde salen, ni por qué un transformador zumba más al conectarlo que en marcha, ni por qué la corriente que pide en vacío tiene picos aunque la tensión sea una senoide perfecta.

Este capítulo construye el **circuito equivalente** del transformador desde la física del capítulo 2: qué fija el flujo del núcleo, por qué la corriente magnetizante se deforma al saturar, cómo se representan las pérdidas en el hierro y la dispersión, cómo se pasa todo a un mismo lado y qué dice el diagrama fasorial sobre la caída de tensión al cargarlo. Al final verás la **corriente de conexión**, el pico que hace saltar a veces el magnetotérmico al encender un equipo con transformador. El capítulo 7 mide los parámetros del circuito con dos ensayos; este los explica.

!!! nota "Seguridad: los transformadores de este libro no se enchufan a la red"
    El transformador de referencia es de red (230 V en el primario), pero **en este libro nunca se conecta a la red**. Las prácticas lo alimentan desde el generador de funciones por el devanado de 230 V, el de muchas espiras, con unos pocos voltios: así, en el otro lado siempre aparece menos tensión que la del generador. Lo contrario, alimentar un devanado de 12 V y dejar libre el de 230 V, lo convierte en un elevador: 1 V en el de 12 V son 16 V en el de 230 V, y 2 V ya pasan del límite de 25 V AC por encima del cual, según la ITC-BT-36 del Reglamento Electrotécnico para Baja Tensión, un circuito de muy baja tensión de seguridad necesita protección contra los contactos directos. Calcula siempre la tensión del otro devanado **antes** de conectar nada.

## El transformador de referencia

Para no hablar en abstracto, la parte II usa siempre el mismo transformador: uno pequeño **de red para circuito impreso, de 230 V a 2 × 12 V y 6 VA**, de los que encapsulan en plástico para fuentes lineales, temporizadores y termostatos. Tiene dos secundarios iguales de 12 V y 0,25 A que se pueden usar por separado, en serie (24 V, 0,25 A) o en paralelo (12 V, 0,5 A). Sus parámetros son los **del libro**, con valores típicos de esa clase de transformador, no los de un catálogo concreto, y coinciden con el adaptador simulado en el capítulo 24 de *Circuitos* cuando sus dos secundarios van en paralelo:

| Parámetro | Valor | De dónde sale |
|---|---|---|
| Primario | 230 V, 50 Hz | placa del transformador |
| Secundarios | 2 × 12 V a 0,25 A, a plena carga | placa del transformador |
| Resistencia del primario R1 | 612 Ω | modelo del libro |
| Resistencia de cada secundario | 4,8 Ω (2,4 Ω los dos en paralelo) | modelo del libro |
| Inductancia magnetizante (vista desde el primario) | 36,6 H con el flujo nominal | modelo del libro |
| Coeficiente de acoplamiento | 0,999 | modelo del libro |
| Relación de espiras N1/N2 | 15,97 (230 V / 14,4 V) | sale de las inductancias |
| Pérdidas en el hierro a 230 V | 0,41 W (Rfe = 130 kΩ) | modelo del libro |

Dos rarezas de los transformadores pequeños que verás repetidas: en vacío dan bastante más que su tensión nominal (14,4 V en lugar de 12 V), porque el fabricante da la tensión **a plena carga** y sus devanados tienen mucha resistencia; y su corriente de vacío es una fracción grande de la nominal. En uno de distribución de cientos de kilovoltamperios, las dos cosas son mucho menores (capítulo 7).

## Faraday: la tensión fija el flujo

Empieza por el primario solo, sin secundario, con una tensión senoidal en bornes. La ley de Faraday dice que la tensión inducida en una bobina de N espiras es la derivada de su **flujo concatenado** λ = N·Φ (capítulo 2):

v = N · dΦ/dt

Si la resistencia del devanado es pequeña frente a su reactancia (lo es: 612 Ω frente a 11,5 kΩ), la tensión aplicada es casi toda inducida, y la ecuación se lee al revés: **la tensión decide el flujo**. Con v = √2·V·cos(ωt), integrando, Φ = √2·V/(N·ω)·sin(ωt). El valor de pico es

Φmax = √2·V / (2π·f·N), es decir, **V = 4,44 · f · N · Φmax**

donde 4,44 es 2π/√2. Es la ecuación del diseño de todo transformador: fijadas la tensión y la frecuencia, el producto N·Φmax queda decidido. Con más espiras, menos flujo; con menos espiras, más flujo, y el hierro solo admite cierta inducción antes de saturar. Para el transformador de referencia, suponiendo una sección de núcleo de 2,6 cm² (la columna central de un núcleo EI pequeño) y una inducción de pico de 1,3 T, típica de la chapa de grano no orientado de estos transformadores:

```python
import math, cmath

f = 50
V1 = 230
A_nucleo = 2.6e-4          # m², hipótesis del libro
B_max = 1.3                # T, hipótesis del libro

N1 = V1 / (4.44 * f * B_max * A_nucleo)
a = math.sqrt(36.6 / 0.1435)        # relación de espiras, de las inductancias
print(round(N1), round(N1 / a))  # => 3065 192
print(round(a, 2), round(V1 / a, 1))  # => 15.97 14.4
```

Unas 3.065 espiras de hilo muy fino en el primario y 192 en cada secundario. Ahora mira lo que **no** aparece en la ecuación: la carga. El flujo depende de la tensión aplicada, la frecuencia y las espiras, y no de si el secundario alimenta una bombilla o está al aire. Cuando conectas carga, la corriente del secundario crea una fuerza magnetomotriz N2·I2 que tiende a cambiar el flujo; en cuanto lo cambia un poco, la tensión inducida en el primario deja de igualar la aplicada, y el primario pide la corriente justa para compensar: N1·I1' = N2·I2. Ese equilibrio de amperios-vuelta es la ley de corrientes del transformador ideal, vista desde el núcleo.

Una consecuencia práctica, que repetirá el capítulo 22 con los motores: lo que importa para no saturar es el cociente **V/f**. Alimentar el transformador de 50 Hz a 60 Hz con la misma tensión le baja el flujo un 17 %; alimentarlo a 25 Hz con 230 V lo saturaría sin remedio. Y en continua (f = 0) no hay flujo que la tensión pueda sostener: solo queda la resistencia del devanado.

```python
def flujo_relativo(V, f_red, V_nom=230, f_nom=50):
    """Flujo de pico respecto al nominal: proporcional a V/f."""
    return (V / f_red) / (V_nom / f_nom)

print(round(flujo_relativo(230, 60), 3))  # => 0.833
print(round(flujo_relativo(230, 25), 1))  # => 2.0
print(round(flujo_relativo(7, 50), 3), round(flujo_relativo(7, 1.5), 2))  # => 0.03 1.01
```

La última línea anticipa el proyecto del capítulo 10: con los 7 V eficaces de un generador de funciones, el núcleo trabaja al 3 % de su flujo nominal a 50 Hz, pero a 1,5 Hz llegaría a él. La resistencia del devanado lo complica, como verás allí.

![Esquema de un núcleo de transformador de dos columnas visto de frente. En la columna izquierda está el devanado primario, N1 = 3.065 espiras, alimentado con v1 e i1; en la derecha, el secundario, N2 = 192 espiras, con v2 e i2 hacia una carga. Una línea gruesa azul con flechas recorre el núcleo en sentido horario: es el flujo principal Φ, común a los dos devanados. Junto a cada devanado, una línea discontinua amarilla se cierra por el aire alrededor de ese devanado sin pasar por el otro: son los flujos de dispersión Φd1 y Φd2.](figures/06-core-flux.svg "El flujo principal recorre el núcleo y abraza los dos devanados; cada devanado tiene además un poco de flujo propio que se cierra por el aire")

## La corriente magnetizante no es senoidal

Para que exista el flujo hay que crearlo: el primario necesita una fuerza magnetomotriz N1·i, y la corriente que la da es la **corriente magnetizante**. Si el núcleo fuera lineal, sería una senoide retrasada 90° respecto a la tensión, de valor V/(ω·Lm): con 36,6 H, 20 mA. Pero la curva B-H del hierro se dobla al acercarse a la saturación (capítulo 2): por encima de cierta inducción, cada tesla más cuesta muchos más amperios-vuelta. Como la tensión impone un flujo senoidal, es la corriente la que se deforma: en los picos del flujo, cuando el hierro entra en el codo, la corriente se dispara.

Para verlo con números hace falta una curva λ-i. El libro usa una sencilla, con una parte lineal y un término que crece muy deprisa:

i(λ) = (λ / L0) · (1 + (λ/λk)⁸)

con L0 = 55 H y λk igual al flujo concatenado de pico nominal. Con el flujo nominal, en el pico la corriente es el doble de la que daría la parte lineal. Recorriendo un periodo con el flujo senoidal que impone la red y descomponiendo la corriente en armónicos (las series de Fourier del capítulo 4 de *Señales y control*, aquí con una suma directa):

```python
w = 2 * math.pi * f
lam_max = math.sqrt(2) * V1 / w          # flujo concatenado de pico, V·s
L0, lam_k = 55.0, lam_max

def i_mag(lam):
    return lam / L0 * (1 + (lam / lam_k) ** 8)

def armonicos(funcion, n_max=7, N=4000):
    """Valor eficaz de cada armónico de una señal periódica de frecuencia f."""
    a = [0.0] * (n_max + 1)
    b = [0.0] * (n_max + 1)
    for k in range(N):
        t = k / (N * f)
        y = funcion(t)
        for h in range(1, n_max + 1):
            a[h] += 2 * y * math.cos(h * w * t) / N
            b[h] += 2 * y * math.sin(h * w * t) / N
    return [math.hypot(a[h], b[h]) / math.sqrt(2) for h in range(n_max + 1)]

h = armonicos(lambda t: i_mag(lam_max * math.sin(w * t)))
print(round(h[1] * 1000, 1), round(h[3] / h[1] * 100), round(h[5] / h[1] * 100))  # => 19.9 22 9
print(round(i_mag(lam_max) * 1000, 1), round(math.sqrt(2) * h[1] * 1000, 1))  # => 37.6 28.1
```

La fundamental es de 19,9 mA, prácticamente la del modelo lineal (por eso se eligió L0), pero la corriente lleva además un **22 % de tercer armónico** y un 9 % de quinto, y su pico es de 37,6 mA en lugar de los 28,1 mA de una senoide con la misma fundamental. Solo hay armónicos impares porque la curva es simétrica: el semiciclo negativo es el positivo con el signo cambiado.

![Gráfica de un periodo de 20 ms. La curva discontinua gris es el flujo concatenado del primario, dibujado a escala, una senoide de 1,04 V·s de pico, que la tensión impone. La curva continua es la corriente magnetizante calculada con la curva del libro: casi plana cerca de cero y con picos estrechos de 37,6 mA justo donde el flujo es máximo, en 5 y 15 ms. La curva discontinua negra, para comparar, es la senoide de 28,3 mA de pico que daría un núcleo lineal con la misma fundamental.](figures/06-magnetizing-current.svg "Con flujo senoidal, la saturación deforma la corriente: picos en los máximos del flujo y mucho tercer armónico")

Dos consecuencias que verás más adelante. Ese tercer armónico tiene que poder circular: en los transformadores trifásicos, según cómo se conecten los devanados, encuentra camino o deforma el flujo (capítulo 8). Y si la tensión sube un 10 % por encima de la nominal, el núcleo se mete más en el codo y la corriente de vacío crece mucho más de un 10 %:

```python
def i_vacio(factor):
    """Fundamental (mA eficaces) de la corriente magnetizante con la tensión multiplicada por factor."""
    return round(armonicos(lambda t: i_mag(factor * lam_max * math.sin(w * t)), n_max=1)[1] * 1000, 1)

print([i_vacio(x) for x in (0.9, 1.0, 1.1)])  # => [14.5, 19.9, 30.1]
```

Un 10 % más de tensión, un 51 % más de corriente magnetizante; un 10 % menos, un 27 % menos. Es la razón de que los transformadores se diseñen con el flujo justo por debajo del codo, y de que un transformador americano de 120 V y 60 Hz se queme enchufado a 230 V y 50 Hz: casi el doble de tensión y un 17 % menos de frecuencia.

## Las pérdidas en el hierro, como una resistencia

El núcleo también se calienta. El capítulo 2 explicó por qué: la **histéresis** (cada ciclo de magnetización recorre un lazo cuya área es energía perdida, proporcional a la frecuencia) y las **corrientes de Foucault** (las tensiones inducidas dentro del propio hierro hacen circular corrientes en cada chapa, con pérdidas proporcionales a f² y al cuadrado del espesor de la chapa). Las dos dependen de la inducción de pico, y la inducción la fija la tensión. Así que, con frecuencia fija, las pérdidas en el hierro dependen **de la tensión aplicada y no de la carga**: son las mismas en vacío que a plena carga.

Lo que se comporta así, en un circuito, es una resistencia en paralelo con la tensión inducida: Rfe, que disipa E²/Rfe. Para el transformador de referencia, 130 kΩ:

```python
Rfe = 130e3
print(round(V1 ** 2 / Rfe, 2))  # => 0.41
print(round(V1 / Rfe * 1000, 2))  # => 1.77
```

0,41 W y 1,77 mA, una corriente **en fase** con la tensión. Junto a los 20 mA magnetizantes, retrasados 90°, forma la **corriente de vacío** I0. Es un modelo, con sus límites: Rfe representa bien las pérdidas a una tensión y frecuencia dadas, pero si cambias la frecuencia (como en los ensayos a frecuencia baja del capítulo 10), la parte de Foucault baja con f² y la de histéresis con f, y Rfe deja de ser constante.

## El flujo de dispersión

No todo el flujo que crea el primario atraviesa el secundario. Una parte se cierra por el aire, entre el devanado y el núcleo o entre los dos devanados: es el **flujo de dispersión**, el que en la figura de arriba abraza un solo devanado. Como se cierra por aire, que no satura, es proporcional a la corriente de su devanado, y en el circuito equivalente es una inductancia pequeña en serie con cada devanado: la **inductancia de dispersión**, con su reactancia Xd1 = ω·Ld1 (y Xd2 en el secundario).

La dispersión crece con la separación entre devanados. En el transformador de referencia, primario y secundario van en dos cámaras separadas del carrete de plástico (es lo que exige el aislamiento de seguridad), y aun así, con tanta resistencia, la dispersión pesa poco. En los transformadores grandes es al revés: la resistencia es pequeña y la reactancia de dispersión domina, y el fabricante la diseña a propósito, porque es lo que limita la corriente de cortocircuito (capítulo 7). El capítulo 15 de *Electrónica de potencia* mostró el otro lado de la dispersión: en un flyback es energía que no llega al secundario y que hay que tirar en un clamp.

Las dos bobinas acopladas de ngspice, con su coeficiente `K`, guardan esa información: para dos devanados L1 y L2 con acoplamiento k, la dispersión vista desde el primario es (1 − k)·L1 en cada lado y la inductancia magnetizante es k·L1:

```python
L1, k_acop = 36.6, 0.999
Ld = (1 - k_acop) * L1
print(round(Ld * 1000, 1), round(w * Ld, 1))  # => 36.6 11.5
print(round(k_acop * L1, 4), round(w * k_acop * L1))  # => 36.5634 11487
```

## El circuito equivalente

Con las cuatro imperfecciones colocadas, el transformador real es un transformador **ideal** rodeado de componentes que representan lo que el ideal no tiene: R1 y Xd1 en serie con el primario, la rama magnetizante (Rfe en paralelo con Xm) a continuación, y R2 y Xd2 en serie con el secundario. El transformador ideal del centro solo cambia la escala de tensiones y corrientes.

![Esquema eléctrico del circuito equivalente de un transformador. A la izquierda, la tensión del primario v1 entra por R1 y la reactancia de dispersión Xd1 hasta el nodo de la tensión inducida e1. De ese nodo baja la rama magnetizante: la resistencia de pérdidas en el hierro Rfe en paralelo con la reactancia magnetizante Xm, por las que circulan las corrientes iFe e im, que juntas forman la corriente de vacío i0. A continuación, un transformador ideal de relación N1:N2, y tras él Xd2 y R2 en serie hasta la tensión del secundario v2 y la carga Z.](figures/06-equivalent-circuit.svg "El circuito equivalente: un transformador ideal con la resistencia y la dispersión de cada devanado y la rama magnetizante")

Calcular con un transformador ideal en medio es incómodo. El truco es **referir** todo a un lado: como el ideal multiplica las impedancias por a² al verlas desde el primario (capítulo 24 de *Circuitos*), se puede sustituir el secundario por uno equivalente con R2' = a²·R2, Xd2' = a²·Xd2, V2' = a·V2, I2' = I2/a y la carga Z' = a²·Z, y quitar el ideal. Para el transformador de referencia, con los dos secundarios en paralelo:

```python
R1 = 612.0
R2 = 2.4                   # los dos secundarios en paralelo
print(round(a ** 2 * R2))  # => 612
print(round(a ** 2 * 24))  # => 6121
```

Los 2,4 Ω del secundario valen 612 Ω vistos desde el primario: lo mismo que R1. No es casualidad: un transformador bien diseñado reparte las pérdidas en el cobre a partes iguales entre los dos devanados, porque así se aprovecha mejor la ventana del núcleo.

¿Es el circuito equivalente lo mismo que las dos bobinas acopladas de *Circuitos*? Compruébalo en ngspice: arriba, el modelo con `K`; abajo, el circuito equivalente referido al primario, con el transformador ideal hecho con una fuente de tensión controlada por tensión (`E`, que pone en el secundario la tensión del primario dividida por a) y una de corriente controlada por corriente (`F`, que hace que el primario pida la corriente del secundario dividida por a). La carga, 24 Ω: los 0,5 A nominales de los dos secundarios en paralelo. Sin Rfe, para que la comparación sea exacta:

```spice
Transformador de referencia: bobinas acopladas frente a circuito equivalente
V1 p 0 sin(0 325.27 50)
Rp p a 612
L1 a 0 36.6
L2 s 0 0.1435
K1 L1 L2 0.999
Rs s o 2.4
Rc o 0 24
V2 p2 0 sin(0 325.27 50)
R1 p2 b 612
Ld1 b m 36.6m
Lm m 0 36.5634
Ld2 m x 36.6m
Ex y 0 x 0 0.0626162
Vsen y y2 0
F1 x 0 Vsen 0.0626162
R2 y2 o2 2.4
Rc2 o2 0 24
.control
tran 50u 400m
meas tran vk rms v(o) from=300m to=400m
meas tran vt rms v(o2) from=300m to=400m
meas tran ik rms i(V1) from=300m to=400m
meas tran it rms i(V2) from=300m to=400m
print vk  $ => 11,98 V
print vt  $ => 11,98 V
print ik  $ => 36,26 mA
print it  $ => 36,26 mA
.endc
.end
```

Los dos dan lo mismo hasta la cuarta cifra: 11,98 V en la carga y 36,3 mA en el primario. El coeficiente `K` de SPICE y el circuito equivalente son dos formas de escribir el mismo transformador lineal. La ventaja del equivalente es que cada componente tiene un significado físico y se puede medir por separado, que es lo que hace el capítulo 7; además, en él se puede cambiar Lm por una inductancia no lineal o añadir Rfe donde le corresponde.

## El circuito aproximado y el diagrama fasorial

En un transformador de distribución, la corriente de vacío es menos del 1 % o 2 % de la nominal y la caída en R1 y Xd1 es de unos pocos por ciento. Mover la rama magnetizante a la entrada, antes de R1 y Xd1, cambia muy poco los resultados y simplifica mucho las cuentas: queda una impedancia en serie, Zcc = (R1 + R2') + j(Xd1 + Xd2'), la **impedancia de cortocircuito**, y la rama magnetizante colgada de la tensión de entrada. Es el **circuito equivalente aproximado**, y es el que se usa casi siempre para calcular caídas de tensión, rendimientos y corrientes de cortocircuito.

Con él, la tensión del primario es la del secundario referida más la caída en Zcc:

V1 = V2' + (Rcc + j·Xcc) · I2'

Dibujado como fasores, con V2' de referencia horizontal y una carga inductiva (I2' retrasada un ángulo φ), la caída en Rcc va en fase con la corriente y la caída en Xcc, 90° por delante. Su suma, el **triángulo de Kapp**, une la punta de V2' con la de V1.

```python
def caida_exacta(V2, I2, fi, Rcc, Xcc):
    """V1 necesaria para dar V2 con la corriente I2 retrasada fi (inductiva)."""
    I = cmath.rect(I2, -fi)
    return abs(V2 + complex(Rcc, Xcc) * I)

def caida_kapp(I2, fi, Rcc, Xcc):
    """Caída aproximada: la proyección del triángulo de Kapp sobre V2."""
    return I2 * (Rcc * math.cos(fi) + Xcc * math.sin(fi))

# Un transformador de distribución, por unidad: Rcc = 0,8 %, Xcc = 3,9 % (capítulo 7).
for fp in (1.0, 0.8):
    fi = math.acos(fp)
    print(fp, round((caida_exacta(1, 1, fi, 0.008, 0.039) - 1) * 100, 2),
          round(caida_kapp(1, fi, 0.008, 0.039) * 100, 2))
fi08 = math.acos(0.8)
print(round((caida_exacta(1, 1, fi08, 0.008, 0.039) - 1) * 100, 2))  # => 3.01
print(round(caida_kapp(1, fi08, 0.008, 0.039) * 100, 2))  # => 2.98
```

La fórmula de Kapp, ΔV ≈ I·(Rcc·cos φ + Xcc·sin φ), es la proyección del triángulo sobre la dirección de V2, y se equivoca en unas centésimas de punto (2,98 % frente a 3,01 %). El triángulo en la figura está exagerado unas diez veces para que se vea.

![Diagrama fasorial de un transformador con carga inductiva, con las caídas exageradas. El fasor V2', horizontal, es la tensión del secundario referida al primario. La corriente I2' sale del origen retrasada un ángulo φ por debajo de V2'. Desde la punta de V2' sale la caída Rcc·I2', paralela a la corriente, y desde su punta, la caída jXcc·I2', perpendicular a la corriente, 90° por delante. El fasor V1, desde el origen hasta el final de las dos caídas, es más largo que V2' y está un poco adelantado. Rcc·I2' y jXcc·I2' forman el triángulo de Kapp.](figures/06-phasor-diagram.svg "Diagrama fasorial con carga inductiva: la tensión del primario es la del secundario más el triángulo de Kapp (caídas exageradas)")

## La caída de tensión con carga

La **caída de tensión** (o regulación) es cuánto baja la tensión del secundario al pasar de vacío a plena carga, en porcentaje de la nominal. Con la fórmula de Kapp se ve de qué depende: de cuánto pesen Rcc y Xcc y del factor de potencia de la carga. Compara los dos transformadores del libro:

- En el **de referencia**, Rcc referida al secundario son 4,8 Ω (2,4 + 612/a²) y la reactancia es despreciable al lado. Con 0,5 A resistivos, 2,4 V de caída: de 14,4 V en vacío a 12 V. Una caída del 20 %, típica de los transformadores pequeños, y casi independiente del factor de potencia, porque no hay reactancia que proyectar.
- En el **de distribución**, la reactancia manda: con factor de potencia 1, la caída es solo del 0,8 % más un poco; con 0,8 inductivo, del 3 %.

```python
Rcc2 = R2 + R1 / a ** 2
print(round(Rcc2, 2), round(caida_kapp(0.5, 0, Rcc2, 0), 2))  # => 4.8 2.4
print(round(14.4 - caida_kapp(0.5, 0, Rcc2, 0), 1))  # => 12.0
# Carga capacitiva (corriente adelantada 37°) en el de distribución:
print(round((caida_exacta(1, 1, -fi08, 0.008, 0.039) - 1) * 100, 2))  # => -1.63
```

La última línea es la sorpresa: con una carga **capacitiva**, la caída es negativa, y la tensión del secundario **sube** al cargar el transformador. La caída en la reactancia, girada 90°, se suma en lugar de restarse. Pasa en la práctica cuando una instalación deja conectada una batería de condensadores para corregir el factor de potencia (capítulo 24 de *Circuitos*) y se queda sin la carga inductiva que la justificaba: de noche, en una nave parada, la tensión sube. Por eso las baterías automáticas desconectan escalones según la reactiva que mide su regulador.

## La corriente de conexión

Vuelve a Faraday. En régimen, el flujo es una senoide centrada en cero, de pico Φmax. Pero el flujo es la **integral** de la tensión, y una integral necesita un valor inicial. Si conectas el transformador en el instante en que la tensión pasa por cero, el flujo empieza en el valor que tuviera (el **remanente** que dejó la última desconexión, por la histéresis del capítulo 2) y sube durante medio ciclo entero: el área de medio semiciclo de tensión son 2·Φmax. Con el remanente a favor, el núcleo tendría que llegar a casi 3 veces el flujo nominal, y saturado del todo, el devanado es poco más que una bobina con núcleo de aire: la corriente se dispara.

La simulación integra la ecuación del primario, dλ/dt = v − R1·i(λ), con el método de Runge-Kutta de cuarto orden (el RK4 del capítulo 9 de *Señales y control*) y la curva del libro:

```python
def conexion(lam_rem, fase, ciclos=10, pasos=2000):
    """Integra el primario en vacío desde la conexión; devuelve el pico de corriente de cada ciclo."""
    Vm = math.sqrt(2) * V1
    dt = 1 / (f * pasos)
    lam, t, picos = lam_rem, 0.0, []
    def d(l, t):
        return Vm * math.sin(w * t + fase) - R1 * i_mag(l)
    for _ in range(ciclos):
        pico = 0.0
        for _ in range(pasos):
            k1 = d(lam, t)
            k2 = d(lam + dt / 2 * k1, t + dt / 2)
            k3 = d(lam + dt / 2 * k2, t + dt / 2)
            k4 = d(lam + dt * k3, t + dt)
            lam += dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            t += dt
            pico = max(pico, i_mag(lam))
        picos.append(pico)
    return picos

peor = conexion(0.8 * lam_max, 0)            # en el cero de tensión, con remanente del 80 %
mejor = conexion(0.0, math.pi / 2)           # en el pico de tensión, sin remanente
print([round(x * 1000) for x in peor[:5]])  # => [509, 67, 48, 42, 39]
print(round(mejor[0] * 1000, 1), round(mejor[-1] * 1000, 1))  # => 30.6 37.3
print(round(peor[0] / mejor[-1]))  # => 14
```

Conectado en el peor momento, el primer pico es de 509 mA: **14 veces** el pico de la corriente de vacío en régimen y unas 14 veces también el pico de la corriente nominal del primario (26 mA eficaces, 37 mA de pico). Conectado en el pico de tensión y sin remanente, no hay transitorio: el flujo empieza justo donde le toca, el primer ciclo ni siquiera llega al pico de régimen (30,6 mA frente a 37,3 mA) y en pocos ciclos se queda en él. Como el instante de conexión es aleatorio, a veces un transformador arranca en silencio y a veces da un golpe seco y un zumbido fuerte que se apaga enseguida.

![Gráfica de los diez primeros ciclos, 200 ms, de la corriente del primario del transformador de referencia al conectarlo en el cero de tensión con un flujo remanente del 80 %. El primer pico llega a 509 mA; los siguientes bajan deprisa, 67, 48 y 42 mA, hasta quedarse en los 37 mA de pico de la corriente de vacío de régimen, que se marca con una línea discontinua. Los primeros picos son todos positivos y los negativos casi no existen: la corriente de conexión tiene una componente continua que se va amortiguando hasta que la onda queda simétrica.](figures/06-inrush.svg "Corriente de conexión del transformador de referencia en el peor caso: un primer pico de 0,5 A que se apaga en pocos ciclos")

Aquí se amortigua en tres o cuatro ciclos porque R1 es enorme: el término R1·i resta flujo muy deprisa mientras la corriente es alta. En un transformador grande, con una resistencia relativa cien veces menor, la corriente de conexión dura segundos, y las protecciones de la subestación tienen que distinguirla de un cortocircuito: la reconocen porque tiene mucho segundo armónico (los picos van todos hacia el mismo lado, y eso es lo que los armónicos pares miden). Es el mismo problema que el de un amplificador de audio con un transformador toroidal grande, que a veces hace saltar el magnetotérmico de casa al encenderlo y por eso lleva un circuito de arranque suave: una resistencia o un termistor NTC en serie durante el primer instante.

## En la mesa

Esta práctica comprueba la relación de espiras y la **polaridad** de los devanados del transformador de referencia, alimentándolo **por el devanado de 230 V** desde el generador de funciones. Necesitas el transformador (sin conectar a nada más), el generador, el osciloscopio de dos canales y el multímetro.

1. Con el multímetro en ohmios y el transformador desconectado, mide la resistencia de cada devanado. Lo esperado: del orden de 600 Ω el de 230 V y de unos 5 Ω cada uno de 12 V; los tuyos darán otros números, y son los que usarás.
2. Generador en senoide de 50 Hz y su máxima amplitud (unos 20 V de pico a pico en vacío, 7 V eficaces), al devanado de 230 V. Canal 1 en ese devanado.
3. Canal 2 en un secundario. Esperas unos 0,44 V eficaces (7 V entre 15,97) y la onda en fase o en contrafase con el canal 1, según cómo hayas puesto la pinza. El extremo del secundario que va en fase con el extremo del primario que tienes en el canal 1 es el **punto** de polaridad.
4. Repite con el otro secundario y marca sus puntos. Une los dos secundarios en serie, punto con no punto, y mide: el doble, 0,88 V. Únelos punto con punto: casi cero.

La tensión del secundario sale de una cuenta y conviene hacerla siempre **antes**:

```python
V_gen = 7.0                # V eficaces del generador, en vacío
print(round(V_gen / a, 3), round(2 * V_gen / a, 3))  # => 0.438 0.877
```

Lo que nunca hay que hacer en esta práctica es lo contrario: el generador en un devanado de 12 V. Con los mismos 7 V, en el de 230 V aparecerían 7 × 15,97 ≈ 112 V. El generador no podría dar la corriente magnetizante y la tensión real sería menor, pero no cuentes con ello.

## Avería

Montas una fuente lineal con el transformador de referencia y los dos secundarios en serie para tener 24 V, pero a la salida del puente rectificador solo hay unos milivoltios, y el transformador no se calienta. Con el generador en el primario, como en la práctica, cada secundario por separado da sus 0,44 V.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Cada devanado está sano (cada uno da su tensión), así que el fallo está en cómo se han unido: en serie **punto con punto**. Las dos tensiones son iguales y en contrafase, y se restan: queda solo la pequeña diferencia entre los dos devanados, que no son idénticos al milivoltio. El transformador no se calienta porque sin tensión no hay corriente de carga; solo circula la corriente de vacío por el primario.

La comprobación con el osciloscopio es la del paso 4: en serie, la tensión total debe ser la suma (0,88 V con el generador); si es casi cero, intercambia los extremos de uno de los dos devanados. La lección vale para cualquier transformador con varios devanados: la hoja de datos marca los puntos (o numera las patillas de forma que el principio de cada devanado tenga el mismo sentido), y si no los ves claros, se miden con una tensión baja **por el devanado de más espiras** antes de montar nada. En paralelo, el mismo error es peor: dos devanados en contrafase en paralelo son un cortocircuito, y la corriente solo la limita la resistencia de los devanados.
</details>

## Resumen

- La tensión aplicada fija el flujo: **V = 4,44·f·N·Φmax**. El flujo no depende de la carga; lo que importa para no saturar es **V/f**.
- La carga se compensa con amperios-vuelta: N1·I1' = N2·I2, y la corriente del primario es la reflejada más la **corriente de vacío**.
- La corriente magnetizante **se deforma** al saturar: picos estrechos y mucho tercer armónico (un 22 % con la curva del libro). Un 10 % más de tensión puede dar un 30 % más de corriente de vacío.
- Las pérdidas en el hierro dependen de la tensión y la frecuencia, no de la carga: en el circuito son una **Rfe** en paralelo con la **Xm** magnetizante.
- La dispersión es una inductancia en serie con cada devanado. El `K` de SPICE es el mismo modelo: dispersión (1 − k)·L1 y magnetizante k·L1.
- **Referir** al primario multiplica impedancias por a². En el circuito **aproximado** queda una impedancia de cortocircuito en serie, y la caída es ΔV ≈ I·(Rcc·cos φ + Xcc·sin φ) (Kapp). Con carga capacitiva, la tensión sube.
- Al conectar en el cero de tensión con remanente, el flujo pide hasta casi 3 veces el nominal y la **corriente de conexión** se dispara: 14 veces el pico de vacío en el transformador de referencia.
- Las pruebas de polaridad y relación se hacen siempre **alimentando el devanado de más espiras** con tensión baja, y calculando antes la del otro lado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un transformador de 230 V y 50 Hz tiene 2.300 espiras en el primario y un núcleo de 4 cm² de sección. ¿Qué inducción de pico tiene el núcleo? ¿Y si lo alimentas a 230 V y 60 Hz?</summary>

De V = 4,44·f·N·B·A se despeja B = V/(4,44·f·N·A):

```python
def b_pico(V, f_red, N, A):
    return V / (4.44 * f_red * N * A)

print(round(b_pico(230, 50, 2300, 4e-4), 2), round(b_pico(230, 60, 2300, 4e-4), 2))  # => 1.13 0.94
```

1,13 T a 50 Hz, razonable para chapa de grano no orientado. A 60 Hz baja a 0,94 T: el flujo baja en la proporción 50/60, y el transformador trabaja más desahogado (menos corriente magnetizante, menos pérdidas por histéresis por ciclo). Por eso un transformador de 50 Hz funciona bien a 60 Hz, pero uno de 60 Hz a 50 Hz trabaja un 20 % más cerca de la saturación.
</details>

<details class="ej" markdown="1">
<summary>2. Con el modelo aproximado del transformador de referencia (Rcc = 4,8 Ω referida al secundario, reactancia despreciable y 14,4 V en vacío), ¿qué tensión da con los dos secundarios en paralelo y una carga de 48 Ω? ¿Y con 12 Ω?</summary>

Es un divisor de tensión entre Rcc y la carga, como la pila con resistencia interna del capítulo 10 de *Circuitos*:

```python
def v_carga(R_carga, V0=14.4, Rcc=4.8):
    return V0 * R_carga / (R_carga + Rcc)

print(round(v_carga(48), 2), round(v_carga(12), 2))  # => 13.09 10.29
```

Con 48 Ω (la mitad de la carga nominal), 13,1 V; con 12 Ω (el doble de la nominal), 10,3 V, y el transformador se calentaría: las pérdidas en el cobre van con el cuadrado de la corriente, que es casi el doble. La gran caída de los transformadores pequeños es la razón de que los reguladores lineales que van detrás (capítulo 5 de *Electrónica de potencia*) tengan que aguantar una entrada que varía mucho con la carga.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: en una revisión de un diseño generado por IA, la fuente de un equipo industrial alimenta un transformador de 230 V / 24 V de 50 Hz desde un variador de frecuencia ajustado a 20 Hz «para reducir el ruido», con la tensión de salida del variador fija en 230 V. ¿Qué le pasa al transformador?</summary>

El flujo es proporcional a V/f: a 20 Hz con la misma tensión, 2,5 veces el nominal.

```python
print(round(flujo_relativo(230, 20), 2))  # => 2.5
```

Con 2,5 veces el flujo, el núcleo está saturado durante buena parte de cada semiciclo, y la corriente solo la limitan la resistencia del primario y su inductancia con el hierro saturado, que es casi la del aire: decenas de veces la corriente de vacío. El transformador se calentaría hasta quemarse, o el variador dispararía por sobrecorriente. Para alimentarlo a 20 Hz habría que bajar la tensión en la misma proporción, a 92 V, manteniendo V/f, y entonces el secundario daría 9,6 V y no 24. La revisión debe rechazar el diseño: un transformador de red no se alimenta a frecuencia más baja que la de su placa sin bajar la tensión. (Además, la salida de un variador es PWM, no senoidal, con flancos que someten el aislamiento a esfuerzos que un transformador de red no espera.)
</details>
