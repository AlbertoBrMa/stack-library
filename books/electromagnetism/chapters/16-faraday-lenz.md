# La ley de Faraday y la ley de Lenz

Hasta aquí los campos no cambiaban con el tiempo: cargas quietas en la parte II, corrientes constantes en la III. En ese mundo, el campo eléctrico y el magnético van cada uno por su lado, y **E** tiene una propiedad muy cómoda: su integral entre dos puntos no depende del camino, así que existe un potencial y existe «la tensión entre A y B» (capítulo 7). Es la base de toda la teoría de circuitos.

Este capítulo rompe esa comodidad. En cuanto un campo magnético cambia, aparece un campo eléctrico que da vueltas, cuya integral alrededor de un camino cerrado no es cero, y con él la tensión pasa a depender del camino por el que la midas. Es el principio del transformador, del alternador, de la carga inalámbrica y del freno magnético, y también de la sonda del osciloscopio que «ve» señales que no están en el circuito. Al terminar sabrás calcular la fuerza electromotriz inducida por movimiento y por cambio del campo, por qué el signo menos de Faraday es la conservación de la energía, qué dice **∇×E** = −∂**B**/∂t y por qué dos voltímetros en los mismos dos puntos pueden marcar cosas distintas sin que ninguno esté roto. En la mesa verás la ley de Lenz frenar un imán que cae por un tubo de cobre y medirás el pulso que deja al atravesar una bobina.

## El experimento de Faraday

En 1831 Michael Faraday enrolló dos bobinas sobre un mismo anillo de hierro, conectó una a una pila y la otra a un galvanómetro. Con la corriente constante, el galvanómetro no se movía. Pero al **conectar** la pila la aguja daba un golpe hacia un lado, y al **desconectarla**, hacia el otro. Lo mismo con un imán: la aguja solo se movía mientras el imán se movía. La conclusión, que ya viste en el capítulo 15 de *Circuitos*: lo que induce una tensión no es el campo magnético, sino su **cambio**.

Lo que allí quedaba como regla (v = L·di/dt) aquí se puede decir con precisión. La magnitud que cuenta es el **flujo magnético** Φ que atraviesa el circuito, y la **fuerza electromotriz** (fem) inducida en el circuito es el ritmo al que cambia, con el signo cambiado:

```text
fem = −dΦ/dt          Φ = ∫∫_S B·dA    (en webers, Wb = T·m² = V·s)
```

El flujo es una integral de superficie como las del capítulo 2: partes una superficie S que tenga el circuito por borde en trocitos de área dA, multiplicas escalarmente **B** por el vector **dA** de cada trocito (su área, en la dirección perpendicular) y sumas. La derivada dΦ/dt es el ritmo de cambio del capítulo 2: lo que cambia Φ en un intervalo muy corto dividido por ese intervalo.

Dos aclaraciones que evitan casi todos los líos:

- **La fem no es una tensión entre dos puntos.** Es la integral del campo que empuja a las cargas **alrededor del circuito completo**, ∮ (**E** + **v**×**B**)·d**l**: el trabajo por unidad de carga en una vuelta. En un circuito con una resistencia, la fem hace circular una corriente I = fem/R. Que además puedas medir algo entre dos puntos con un voltímetro es otra historia, que llega en la sección de los dos voltímetros.
- **Da igual qué superficie elijas**, mientras tenga el circuito por borde. Como **B** no tiene fuentes (∇·**B** = 0, capítulo 13), el flujo que entra por una superficie sale por cualquier otra con el mismo borde.

Para practicar la integral, el flujo de un hilo recto con 10 A a través de una espira rectangular de 20 × 30 mm cuyo lado más cercano está a 5 mm del hilo. El campo del hilo (capítulo 12) es B = µ0·I/(2πρ), perpendicular al plano de la espira, y solo cambia con la distancia ρ, así que basta con partir la espira en tiras paralelas al hilo:

![Vista desde arriba de un hilo recto vertical por el que sube una corriente I y, a su derecha, una espira rectangular en el mismo plano. El lado izquierdo de la espira está a una distancia d del hilo; la espira mide w de ancho (en la dirección que se aleja del hilo) y L de alto. Dentro de la espira hay cruces que representan el campo B entrando en el papel, más apretadas cerca del hilo y más espaciadas lejos. Una tira vertical sombreada de anchura dρ, a la distancia ρ, representa un trocito de la integral. Una flecha v hacia la derecha indica que la espira se aleja del hilo.](figures/16-wire-loop.svg "El flujo del hilo a través de la espira: se suma tira a tira, porque B solo depende de la distancia al hilo")

```python
import math

MU0 = 1.25663706127e-6

def b_hilo(i, rho):
    return MU0 * i / (2 * math.pi * rho)

def flujo_espira(i, d, ancho, alto, tiras=2000):
    paso = ancho / tiras
    return sum(b_hilo(i, d + (k + 0.5) * paso) * alto * paso for k in range(tiras))

phi = flujo_espira(10.0, 5e-3, 20e-3, 30e-3)
exacto = MU0 * 10.0 * 30e-3 / (2 * math.pi) * math.log((5e-3 + 20e-3) / 5e-3)
print(f"{phi * 1e9:.3f} nWb  {exacto * 1e9:.3f} nWb")  # => 96.566 nWb  96.566 nWb
```

Unos 97 nWb. La suma con 2000 tiras y la fórmula exacta, (µ0·I·L/2π)·ln((d + w)/d), coinciden en todas las cifras que imprimimos. Si la corriente del hilo cambia, el flujo cambia en proporción, y aparece una fem. Una corriente que sube 1 A en 10 ns (el flanco de un transistor de un convertidor, por ejemplo) induce en esa espira:

```python
dphi_di = flujo_espira(1.0, 5e-3, 20e-3, 30e-3)   # Wb por amperio: la inductancia mutua
fem = dphi_di * 1.0 / 10e-9
print(f"{dphi_di * 1e9:.2f} nH  {fem:.2f} V")  # => 9.66 nH  0.97 V
```

Casi un voltio en una espira de dos por tres centímetros que ni siquiera toca el circuito. Ese cociente Φ/I, en henrios, es la **inductancia mutua** entre el hilo y la espira, que el capítulo 17 estudia a fondo. Es lo que le pasa al lazo de la punta del osciloscopio y su pinza de masa junto a un convertidor, y el porqué de que el área de un lazo sea su inductancia (capítulo 9 de *Diseño de placas*).

## El signo menos: la ley de Lenz

El signo menos de Faraday tiene nombre propio. Heinrich Lenz lo enunció en 1834: **la corriente inducida circula en el sentido que se opone al cambio que la produce**. Si acercas el polo norte de un imán a una espira, el flujo hacia dentro de la espira crece; la corriente inducida crea su propio campo, que apunta hacia fuera de la espira y frena el aumento, y la espira se comporta como un imán que presenta un polo norte al imán que llega: lo repele. Si alejas el imán, la corriente cambia de sentido y lo atrae: la espira intenta que no se vaya.

El sentido de la fem se fija con la **regla de la mano derecha** que relaciona la superficie y su borde (la misma del teorema de Stokes, capítulo 3): si el pulgar apunta en la dirección de **dA**, los dedos dan el sentido positivo de recorrido del circuito. Una fem positiva empuja la corriente en ese sentido.

¿Por qué tiene que ser así? Porque lo contrario violaría la conservación de la energía. Si la corriente inducida **atrajera** al imán que se acerca, el imán se aceleraría, el flujo crecería más deprisa, la corriente sería mayor, la atracción más fuerte… y sacarías energía de la nada. Con el signo de Lenz, mover el imán cuesta trabajo, y ese trabajo es justo la energía que la corriente inducida disipa en la resistencia de la espira. La siguiente sección lo comprueba con números.

## La fem de movimiento

Hay dos maneras de cambiar el flujo a través de un circuito: mover el circuito (o parte de él) en un campo que no cambia, o dejarlo quieto y cambiar el campo. La primera se entiende con la fuerza de Lorentz del capítulo 12, sin nada nuevo.

Imagina una barra de cobre de longitud l que desliza con velocidad v sobre dos raíles, cerrados por una resistencia R, en un campo B uniforme perpendicular al plano de los raíles. Cada electrón de la barra se mueve con ella, así que siente una fuerza q·**v**×**B**, a lo largo de la barra: la barra es una pila cuya «fuerza» es magnética. El trabajo por unidad de carga a lo largo de la barra es v·B·l, y eso es la fem. Con Faraday sale lo mismo: el área del circuito crece l·v metros cuadrados por segundo, así que el flujo crece B·l·v webers por segundo.

```python
B, l, v, R = 0.5, 0.10, 2.0, 0.10     # T, m, m/s, Ω
fem = v * B * l
i = fem / R
fuerza = B * i * l                    # la fuerza sobre la barra con corriente (capítulo 12)
print(round(fem, 3), round(i, 3), round(fuerza, 3))  # => 0.1 1.0 0.05
print(round(fuerza * v, 3), round(i ** 2 * R, 3))  # => 0.1 0.1
```

Una fem de 0,1 V, 1 A por el circuito y una fuerza de 0,05 N sobre la barra, que por la regla de la mano derecha apunta **contra** la velocidad: para que la barra siga a 2 m/s hay que empujarla con 0,05 N, y la potencia que pones, F·v = 0,1 W, es la que disipa la resistencia, I²R = 0,1 W. Fíjate en la forma de esa fuerza: F = B²·l²·v/R, **proporcional a la velocidad**. Es un rozamiento viscoso sin contacto, y es el principio de todos los frenos magnéticos: los de camiones y bicicletas estáticas y el del imán que cae por un tubo, que verás en la mesa.

La misma cuenta explica el alternador y la fuerza contraelectromotriz del motor de continua (capítulo 9 de *Electrónica de potencia* y capítulo 12 de *Máquinas*): la máquina eléctrica es esta barra, enrollada y repetida.

!!! nota "¿Quién hace el trabajo?"
    La fuerza magnética q·**v**×**B** es perpendicular a la velocidad de la carga y **nunca** hace trabajo. La energía la pones tú al empujar la barra: el campo solo redirige, empujando los electrones a lo largo de la barra (la fem) y, como también avanzan con ella, empujándolos hacia atrás, y la barra que los contiene se lleva ese empujón.

## La fem de transformador

Ahora deja el circuito quieto y cambia el campo: un solenoide largo cuya corriente crece, con una espira alrededor. Las cargas de la espira están quietas, así que **v**×**B** no puede empujarlas, y sin embargo la corriente aparece. Lo que la empuja es un **campo eléctrico** que da vueltas alrededor del flujo que cambia.

Esta es la segunda cara de Faraday, y la más profunda: **un campo magnético que cambia crea un campo eléctrico**, haya o no un cable para notarlo. La ley, en forma integral:

```text
∮_C E·dl = − d/dt ∫∫_S B·dA
```

Para un solenoide largo, por simetría, el campo inducido es tangente a las circunferencias centradas en el eje (dirección **φ̂**, en coordenadas cilíndricas), y su tamaño solo depende del radio ρ. Dentro, el campo magnético es uniforme, B = µ0·n·I (capítulo 13); fuera, casi cero. Aplicando la ley a una circunferencia de radio ρ:

- Dentro (ρ < a): E·2πρ = −π·ρ²·dB/dt, así que E = −(ρ/2)·dB/dt, que crece desde cero en el eje.
- Fuera (ρ > a): E·2πρ = −π·a²·dB/dt, así que E = −(a²/2ρ)·dB/dt. **Hay campo eléctrico fuera, donde no hay campo magnético.**

![Corte de un solenoide largo, visto desde su eje: un círculo de radio a en el centro, con puntos que indican que el campo B sale del papel y crece con el tiempo. Alrededor, una rejilla de flechas del campo eléctrico inducido E, todas tangentes a circunferencias centradas en el eje y girando en el sentido de las agujas del reloj. Dentro del círculo las flechas crecen con la distancia al centro; fuera, decrecen con la distancia. Una circunferencia discontinua de radio mayor que a marca un camino de integración, que encierra todo el flujo.](figures/16-induced-e.svg "El campo eléctrico inducido por un B que crece dentro de un solenoide: da vueltas, y llega donde B ya es cero")

Compruébalo con números, sumando **E**·d**l** a lo largo de dos caminos que encierran el solenoide: una circunferencia y un cuadrado descentrado. Si es cierto que la integral solo depende del flujo encerrado, los dos tienen que dar lo mismo:

```python
A_SOL = 0.01          # radio del solenoide, m
DBDT = 100.0          # T/s: 0,1 T en 1 ms

def e_inducido(x, y):
    rho = math.hypot(x, y)
    tamaño = -(rho / 2 if rho < A_SOL else A_SOL ** 2 / (2 * rho)) * DBDT
    return -tamaño * y / rho, tamaño * x / rho          # dirección φ̂ = (−y, x)/ρ

def circulacion(camino, n=4000):
    total = 0.0
    for k in range(n):
        (x0, y0), (x1, y1) = camino(k / n), camino((k + 1) / n)
        ex, ey = e_inducido((x0 + x1) / 2, (y0 + y1) / 2)
        total += ex * (x1 - x0) + ey * (y1 - y0)
    return total

def circunferencia(t, r=0.03):
    return r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t)

def cuadrado(t, cx=0.01, cy=-0.005, lado=0.06):
    t = t % 1                      # t = 1 es otra vez la esquina de partida
    s, h = 4 * t % 1, lado / 2
    lados = [(cx - h + s * lado, cy - h), (cx + h, cy - h + s * lado),
             (cx + h - s * lado, cy + h), (cx - h, cy + h - s * lado)]
    return lados[int(4 * t)]

flujo_ritmo = -math.pi * A_SOL ** 2 * DBDT
resultados = [circulacion(circunferencia), circulacion(cuadrado), flujo_ritmo]
print([round(x * 1e3, 4) for x in resultados], "mV")  # => [-31.4159, -31.4159, -31.4159] mV
```

Las dos circulaciones dan −31,4 mV, que es −dΦ/dt. La forma del camino no importa, y el cuadrado, que pasa a distintas distancias del eje, recoge en los lados cercanos lo que pierde en los lejanos. Ahora prueba un camino que **no** rodee el solenoide:

```python
def circulo_fuera(t, r=0.01, cx=0.04):
    return cx + r * math.cos(2 * math.pi * t), r * math.sin(2 * math.pi * t)

print(abs(circulacion(circulo_fuera)) < 1e-9)  # => True
```

Cero: el campo existe en ese círculo, pero lo que suma por un lado lo resta por el otro, porque no encierra flujo que cambie.

## La forma diferencial: ∇×E = −∂B/∂t

El teorema de Stokes del capítulo 3 dice que la circulación de un campo alrededor de un camino pequeño es el rotacional por el área: ∮**E**·d**l** = ∫∫(∇×**E**)·d**A**. Si eso tiene que ser igual a −∫∫(∂**B**/∂t)·d**A** para **cualquier** superficie, por pequeña que sea, lo de dentro de las integrales tiene que ser igual punto a punto:

```text
∇×E = −∂B/∂t
```

Es la tercera ecuación de Maxwell (la ley de Faraday en forma local). Dice que el rotacional del campo eléctrico, que mide cuánto «da vueltas» alrededor de un punto (capítulo 3), es el ritmo de cambio de **B** en ese mismo punto. Lo que ocurre a un metro no influye: la ley es local. Comprueba con diferencias finitas que, en el campo del solenoide, la componente z del rotacional, ∂Ey/∂x − ∂Ex/∂y, vale −dB/dt dentro y cero fuera:

```python
def rot_z(campo, x, y, h=1e-6):
    dey_dx = (campo(x + h, y)[1] - campo(x - h, y)[1]) / (2 * h)
    dex_dy = (campo(x, y + h)[0] - campo(x, y - h)[0]) / (2 * h)
    return dey_dx - dex_dy

print(round(rot_z(e_inducido, 0.004, 0.003), 3), abs(rot_z(e_inducido, 0.02, -0.01)) < 1e-6)  # => -100.0 True
```

Dentro, −100 T/s, que es −dB/dt. Fuera, cero, aunque el campo eléctrico no sea cero. Esta ecuación tiene una consecuencia que pesa sobre todo lo que viste en electrostática: en electrostática ∇×**E** = 0, y por eso existía un potencial V con **E** = −∇V (capítulo 7). Con un **B** que cambia, el rotacional no es cero y **no existe ningún V** cuyo gradiente dé el campo inducido. La teoría completa (capítulo 26, con el potencial vector del 13) lo resuelve con el potencial vector: **E** = −∇V − ∂**A**/∂t. La parte −∂**A**/∂t es la inducida, y es la que no tiene potencial.

!!! nota "Ley y aproximación"
    ∇×**E** = −∂**B**/∂t es una ley: vale en cualquier medio y a cualquier frecuencia. Lo aproximado son las simplificaciones para calcular con ella: el solenoide «infinito», la espira filiforme y, sobre todo, un circuito mucho menor que la longitud de onda (si no, entra la radiación del capítulo 26).

## La tensión depende del camino

Aquí está la consecuencia que más choca con la intuición de *Circuitos*. Toma un anillo formado por dos resistencias, R1 = 100 Ω y R2 = 900 Ω, unidas por sus extremos en los puntos A y B, y haz pasar por dentro del anillo un flujo que cambia, de modo que la fem alrededor del anillo sea de 1 V (por ejemplo, con un solenoide largo que lo atraviese, como el de antes). La corriente es I = 1 V / 1000 Ω = 1 mA, la misma en las dos resistencias. Ahora conecta dos voltímetros a A y B: uno con los cables tendidos por el lado de R1 y el otro por el lado de R2, sin rodear el solenoide.

![Esquema de un anillo con dos resistencias: R1 de 100 Ω en el lado izquierdo y R2 de 900 Ω en el lado derecho, unidas por arriba en el punto A y por abajo en el punto B. En el centro del anillo, un círculo con cruces representa el flujo que entra en el papel y crece, que induce 1 V alrededor del anillo; una flecha junto a A indica la corriente de 1 mA, que recorre el anillo en sentido antihorario: baja por R1 de A a B y sube por R2 de B a A. A la izquierda, un voltímetro V1 conectado a A y B con cables que pasan por fuera del lado de R1 marca +0,1 V; a la derecha, un voltímetro V2 conectado a los mismos A y B con cables que pasan por fuera del lado de R2 marca −0,9 V.](figures/16-two-voltmeters.svg "Dos voltímetros en los mismos dos puntos, con los cables por lados distintos del flujo: marcan cosas distintas, y los dos tienen razón")

El voltímetro de la izquierda forma, con R1, un circuito cerrado que **no** encierra el flujo: en ese circuito no hay fem, y la suma de tensiones da cero, así que marca lo mismo que hay en R1: I·R1 = +0,1 V (con A más positivo). El de la derecha forma, con R2, otro circuito que tampoco encierra flujo, y marca lo que hay en R2… pero con la corriente circulando de B a A por R2, es decir, −0,9 V. **Los dos están conectados a los mismos dos puntos y marcan cosas distintas, y ninguno se equivoca.** Lo que está mal es la pregunta «¿cuánto vale la tensión entre A y B?»: con un flujo que cambia de por medio, la integral de **E** entre A y B depende del camino, y cada voltímetro mide la del camino que siguen sus cables.

```python
R1, R2, FEM = 100.0, 900.0, 1.0
i = FEM / (R1 + R2)
v1, v2 = i * R1, -i * R2
print(round(i * 1e3, 3), round(v1, 3), round(v2, 3), round(v1 - v2, 3))  # => 1.0 0.1 -0.9 1.0
```

La diferencia entre las dos lecturas es exactamente la fem: 1 V, el flujo que cambia encerrado entre los dos caminos. Walter Lewin hizo famoso este experimento en sus clases del MIT. La ley de mallas de Kirchhoff **es** la circulación de **E** igual a cero, y solo vale cuando ningún flujo que cambie atraviesa la malla.

Entonces, ¿por qué funciona la teoría de circuitos con bobinas y transformadores? Porque mete el flujo que cambia **dentro de los componentes**. Una bobina se dibuja como un elemento con dos terminales y v = L·di/dt; se da por hecho que todo su flujo está dentro de ella y que los cables que la unen al resto del circuito no encierran flujo que cambie. Así, la integral de **E** de un terminal a otro **por fuera** de la bobina sí está bien definida, y es esa «tensión de la bobina». Mientras el resto del circuito no tenga lazos atravesados por flujos que cambian, Kirchhoff vale. Cuando los tiene (un cable de masa largo junto a un transformador, la pinza de masa de la sonda junto a un convertidor), la teoría de circuitos solo funciona si dibujas esos acoplamientos como inductancias mutuas, que es lo que hacen los modelos de parásitos de *Diseño de placas*.

En la mesa, la versión práctica es que **la lectura de un osciloscopio depende de por dónde pasan los cables de la sonda**: con corrientes que conmutan cerca, la pinza de masa de 15 cm y el muelle corto dan señales distintas, y la del muelle es la que se parece a la de tu circuito (ejercicio 3).

## Corrientes de Foucault

Un trozo de metal macizo en un campo que cambia es un montón de espiras a la vez: cualquier camino cerrado dentro del metal encierra flujo y tiene su fem, y como el metal conduce, por cada camino circula corriente. Son las **corrientes de Foucault** (en inglés, *eddy currents*, corrientes de remolino). Dos efectos:

- **Calientan.** La potencia que disipan crece con el cuadrado de la frecuencia y del grosor del metal. Es la razón de que los núcleos de los transformadores de red sean de chapas aisladas y los de alta frecuencia de ferrita (capítulo 2 de *Máquinas*), y es el principio de la cocina de inducción, que las provoca a propósito en el fondo de la sartén.
- **Frenan y apantallan.** Por Lenz, se oponen al cambio de flujo que las crea. Un disco de aluminio que gira entre los polos de un imán se frena (los contadores de energía de disco usaban uno para que su velocidad fuera proporcional a la potencia); una placa de cobre delante de una bobina de alta frecuencia reduce el campo detrás de ella (el apantallamiento del capítulo 21).

Para que una corriente de Foucault circule, necesita un camino cerrado dentro del metal. Si lo cortas, desaparece: un tubo de cobre con una ranura a lo largo frena muy poco a un imán, porque las corrientes tendrían que dar la vuelta al tubo y la ranura se lo impide. Es el mismo truco que las chapas de un transformador, y la base de la avería de este capítulo.

## Con el ordenador

Un imán de neodimio que cae por un tubo de cobre baja despacio, como si cayera por miel. La explicación es todo lo de este capítulo junto: al caer, el imán cambia el flujo que atraviesa cada anillo del tubo; cada anillo tiene una fem y, como es de cobre, una corriente; esas corrientes frenan al imán (Lenz) con una fuerza proporcional a su velocidad (la de la barra sobre raíles). El imán acelera hasta que la fuerza de freno iguala su peso y sigue a esa **velocidad límite**.

Vamos a calcularla. El imán es un cilindro de 12 mm de diámetro y 10 mm de alto, de grado N42, con una **remanencia** Br de unos 1,3 T (las tablas de los fabricantes dan de 1,28 a 1,32 T para ese grado). Un imán uniformemente magnetizado se puede modelar por sus dos caras como dos «polos» puntuales de signo contrario (es la imagen clásica de los polos; el capítulo 14 describe el imán con corrientes ligadas, y lejos de él los dos modelos dan el mismo campo); cada polo manda un flujo q = Br·(área de la cara) que se reparte por igual en todas las direcciones. El flujo que atraviesa un anillo de radio a, a una distancia u por encima de un polo, es la fracción de esa esfera que ve el anillo: (q/2)·(1 − u/√(u² + a²)). Sumando los dos polos y derivando respecto de la posición del imán, sale cuánto cambia el flujo de cada anillo por milímetro que baja el imán:

```python
BR = 1.3                        # T, remanencia típica de un N42
R_IMAN, H_IMAN = 6e-3, 10e-3    # radio y altura del imán, m
DENSIDAD_NDFEB = 7.5e3          # kg/m³
q_polo = BR * math.pi * R_IMAN ** 2      # Wb que salen de cada cara

def dflujo_dz(z, a):
    """Cambio del flujo de un anillo de radio a por metro de desplazamiento del imán (Wb/m)."""
    arriba, abajo = z - H_IMAN / 2, z + H_IMAN / 2
    return q_polo / 2 * a ** 2 * (1 / (abajo ** 2 + a ** 2) ** 1.5 - 1 / (arriba ** 2 + a ** 2) ** 1.5)
```

Cada anillo del tubo, de altura dz, tiene una resistencia 2πa/(σ·w·dz) (w es el grosor de la pared y σ la conductividad), y una fem v·dΦ/dz si el imán baja a velocidad v. La potencia que disipa el tubo entero es la suma de fem²/R de todos los anillos, y la fuerza de freno es esa potencia dividida por v:

```python
SIGMA_TUBO = 45e6               # S/m: cobre de fontanería (Cu-DHP), valor aproximado
A_TUBO, W_TUBO = 7e-3, 1e-3     # radio medio y pared de un tubo de 15 × 1 mm

def freno_por_velocidad(a=A_TUBO, w=W_TUBO, sigma=SIGMA_TUBO, paso=2e-5, alcance=0.2):
    """Fuerza de freno dividida por la velocidad (N·s/m): suma de fem²/R de los anillos."""
    n = int(2 * alcance / paso)
    suma = sum(dflujo_dz(-alcance + k * paso, a) ** 2 for k in range(n)) * paso
    return sigma * w / (2 * math.pi * a) * suma

masa = DENSIDAD_NDFEB * math.pi * R_IMAN ** 2 * H_IMAN
k_freno = freno_por_velocidad()
v_limite = masa * 9.81 / k_freno
print(round(masa * 1e3, 2), "g", round(k_freno, 3), "N·s/m")  # => 8.48 g 0.996 N·s/m
print(round(v_limite * 100, 2), "cm/s", round(1 / v_limite, 1), "s por metro")  # => 8.35 cm/s 12.0 s por metro
```

Unos 8 cm/s: un metro de tubo en **12 segundos**, frente a los 0,45 s de una caída libre. ¿Cuánto tarda en alcanzar esa velocidad? La ecuación del movimiento es m·dv/dt = m·g − k·v, la misma que la de un circuito RC (capítulo 14 de *Circuitos*), con constante de tiempo m/k:

```python
tau = masa / k_freno
print(round(tau * 1e3, 1), "ms")  # => 8.5 ms
```

Ocho milisegundos: en cuanto entra en el tubo, el imán ya va a su velocidad límite, y la caída es un movimiento uniforme. La estimación tiene tres puntos flojos: la conductividad del tubo (el cobre de fontanería conduce menos que el de los cables, y 45 MS/m es aproximado), el modelo de dos polos puntuales (las caras del imán miden casi lo que el tubo) y la pared gruesa (1 mm frente a 7 mm de radio). Con un dipolo puntual, el modelo más simple, el freno saldría casi el doble (la fórmula cerrada de los cursos de física, 45·µ0²·m²·σ·w/(1024·a⁴), da 1,78 N·s/m), porque de cerca el imán no se parece a un dipolo. Lo que no cambia con el modelo es la forma: la fuerza va con σ, con el grosor de la pared y con el cuadrado de la fuerza del imán, y cae muy deprisa con el radio del tubo. Por eso un imán con holgura en el tubo cae mucho más deprisa.

## En la mesa

Dos prácticas con un imán de neodimio de 12 × 10 mm (N42), sin más electrónica que el osciloscopio.

!!! nota "Seguridad con imanes de neodimio"
    Dos imanes de neodimio que se atraen se juntan de golpe y pellizcan la piel con fuerza; pueden astillarse y lanzar esquirlas (usa gafas). Mantenlos lejos de marcapasos y otros implantes, de tarjetas con banda magnética y de discos duros. Guárdalos con un separador entre ellos.

**1. El freno de Lenz.** Sujeta en vertical un tubo de cobre de fontanería de 15 × 1 mm y 1 m de largo (sin costuras ni cortes), suelta el imán por arriba y cronometra lo que tarda en salir por abajo. Repite con un tubo de PVC del mismo diámetro interior (cae libre: unos 0,45 s) y, si tienes, con uno de aluminio. Con el modelo de la sección anterior, el cobre debería tardar del orden de **12 s**; el margen es amplio (de 6 a 15 s, por la conductividad del tubo y lo burdo del modelo de dos polos), así que lo interesante es comparar tubos: el tiempo es proporcional a σ·w, así que un tubo de aluminio de la misma pared, que conduce menos que el cobre (y las aleaciones de los tubos, menos que el aluminio puro), debería tardar menos que el de cobre, pero mucho más que el de PVC.

```python
caida_libre = math.sqrt(2 * 1.0 / 9.81)
print(round(caida_libre, 2), "s")  # => 0.45 s
```

**2. El pulso de una bobina.** Coloca horizontal una de las bobinas de Helmholtz del capítulo 15 (150 espiras de radio medio 75 mm) y conéctala directamente al osciloscopio (1 MΩ, 20 mV/div, 10 ms/div, disparo en flanco de bajada con umbral de unos −10 mV). Deja caer el imán desde 30 cm por encima del plano de la bobina, de modo que pase por su centro, con el polo norte hacia abajo (sobre un cojín). Con el imán en caída libre y el modelo de dos polos, la fem es N·v(t)·dΦ/dz en la posición del imán:

```python
N_BOBINA, A_BOBINA = 150, 0.075
ALTURA = 0.30

def fem_bobina(t):
    """Fem (V) en la bobina cuando el imán lleva t segundos cayendo desde ALTURA."""
    z = ALTURA - 9.81 * t ** 2 / 2          # posición del imán sobre el plano de la bobina
    v = 9.81 * t
    return N_BOBINA * v * dflujo_dz(z, A_BOBINA)

pasos = [k * 1e-5 for k in range(40000)]
fems = [fem_bobina(t) for t in pasos]
t_max, t_min = pasos[fems.index(max(fems))], pasos[fems.index(min(fems))]
print(round(min(fems) * 1e3, 1), round(max(fems) * 1e3, 1), "mV")  # => -38.1 43.2 mV
print(round((t_max - t_min) * 1e3, 1), "ms entre picos")  # => 31.0 ms entre picos
lobulo = sum(e for e in fems if e > 0) * 1e-5            # área del lóbulo positivo, V·s
print(abs(sum(fems) * 1e-5) / lobulo < 0.05)  # => True
```

Dos lóbulos de signo contrario: unos **−38 mV** al acercarse el imán (el flujo hacia abajo crece) y unos **+43 mV** al alejarse (el flujo decrece), con los picos separados unos **31 ms**, el tiempo que tarda el imán en ir de medio radio por encima del plano de la bobina a medio radio por debajo, que es donde el flujo cambia más deprisa por milímetro. El segundo pico es mayor porque el imán va más deprisa al salir. El signo de cada lóbulo depende de cómo conectes la bobina y de qué polo vaya delante; al dar la vuelta al imán, se invierten los dos. Y la última línea comprueba una consecuencia de Faraday que puedes ver en la pantalla: las áreas de los dos lóbulos casi se cancelan, porque la integral de la fem es −N·ΔΦ, y el flujo es casi el mismo (casi cero) antes y después del paso; no es exactamente cero porque a 30 cm la bobina aún ve algo del imán. Si tu osciloscopio integra (la función matemática *Integral*), lo verás alejarse de cero y volver.

| Medida | Valor esperado | Margen razonable |
|---|---|---|
| Caída por el tubo de PVC de 1 m | 0,45 s | 0,4–0,5 s (al cronómetro, a mano) |
| Caída por el tubo de cobre de 15 × 1 mm y 1 m | ~12 s | 6–15 s: σ del tubo y modelo burdo |
| Primer pico en la bobina (caída desde 30 cm) | −38 mV | ±20 %: posición del imán y Br |
| Segundo pico | +43 mV | ±20 % |
| Tiempo entre los dos picos | 31 ms | ±10 % |

## Avería

Un compañero repite la práctica 1 con un tubo de 15 mm que compró como «tubo de cobre» en una tienda de bricolaje. El imán sale por abajo en 1,2 s, diez veces antes de lo esperado. Un tubo de PVC da 0,45 s. Con un imán pequeño de nevera, el tubo no atrae. Mirándolo a contraluz, el tubo tiene una línea fina a lo largo, como una costura, y su pared mide 0,6 mm.

<details class="ej" markdown="1">
<summary>¿Qué le pasa al tubo?</summary>

El freno depende de que las corrientes inducidas puedan dar la vuelta completa al tubo: cada anillo es una espira cerrada. La línea a lo largo es la pista: es una chapa enrollada con una costura que conduce mal. Si la costura no conduce, las corrientes de Foucault no pueden circular alrededor y el freno desaparece casi del todo; solo quedan pequeños remolinos dentro de la pared, que frenan muy poco. Que no atraiga al imán descarta el acero cobreado.

Las cuentas lo confirman: con una pared de 0,6 mm en lugar de 1 mm, el tubo sin costura ya tardaría solo un 60 % del tiempo (unos 7 s), no 1,2 s. Para llegar a 1,2 s hace falta que el anillo esté abierto: corta un anillo de 1 cm y mide con el multímetro si es una espira cerrada.
</details>

## Resumen

- La **fem** inducida en un circuito es menos el ritmo de cambio del flujo magnético que lo atraviesa: fem = −dΦ/dt, con Φ = ∫∫**B**·d**A** sobre cualquier superficie que tenga el circuito por borde.
- La fem es la circulación de la fuerza por unidad de carga alrededor del circuito, no una tensión entre dos puntos.
- El **signo menos** es la **ley de Lenz**: la corriente inducida se opone al cambio que la produce. Es la conservación de la energía: lo contrario sacaría energía de la nada.
- **Fem de movimiento**: un conductor que se mueve en un campo tiene una fem v·B·l (fuerza de Lorentz). Si circula corriente, la fuerza se opone al movimiento y es proporcional a la velocidad: el principio del freno magnético, del generador y de la fuerza contraelectromotriz.
- **Fem de transformador**: un **B** que cambia crea un campo eléctrico que da vueltas, incluso donde **B** es cero. En forma local, **∇×E** = −∂**B**/∂t: es una ley de Maxwell.
- Con un flujo que cambia, **E** no deriva de un potencial y **la tensión entre dos puntos depende del camino**. Dos voltímetros en los mismos puntos pueden marcar distinto. La teoría de circuitos funciona porque encierra los flujos que cambian dentro de las bobinas y los transformadores, y los acoplamientos entre lazos se dibujan como inductancias mutuas.
- Las **corrientes de Foucault** circulan dentro de los metales en un campo que cambia: calientan (chapas, ferritas, cocinas de inducción), frenan y apantallan. Cortar su camino las elimina.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una espira circular de 5 cm de radio está en un campo uniforme perpendicular a ella que baja de 0,2 T a cero en 10 ms, de forma lineal. ¿Cuánto vale la fem? Si la espira es de cobre de 1 mm² de sección, ¿qué corriente circula y hacia dónde, mirando la espira con el campo apuntándote?</summary>

El flujo inicial es B·π·r² = 0,2·π·0,05² = 1,571 mWb, y baja a cero en 10 ms, así que dΦ/dt = −0,157 Wb/s y la fem vale +0,157 V (el signo depende del sentido de recorrido elegido; lo importante es el sentido de la corriente).

```python
r, s_hilo = 0.05, 1e-6
fem_espira = 0.2 * math.pi * r ** 2 / 10e-3
r_espira = 2 * math.pi * r / (58e6 * s_hilo)
print(round(fem_espira, 3), "V", round(r_espira * 1e3, 2), "mΩ", round(fem_espira / r_espira, 1), "A")  # => 0.157 V 5.42 mΩ 29.0 A
```

Con 5,4 mΩ de resistencia, circulan 29 A. El sentido, por Lenz: el flujo hacia ti está desapareciendo, así que la corriente intenta mantenerlo y crea un campo hacia ti. Por la regla de la mano derecha (pulgar hacia ti), la corriente gira en sentido **antihorario** visto desde donde estás.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la fem en la espira rectangular de la primera sección (20 × 30 mm, a 5 mm de un hilo con 10 A constantes) cuando se aleja del hilo a 1 m/s, de dos formas: derivando el flujo con diferencias finitas y con la fem de movimiento de sus dos lados paralelos al hilo. ¿Coinciden?</summary>

Con Faraday, la fem es −dΦ/dt, y el flujo solo cambia porque cambia d: dΦ/dt = (dΦ/dd)·v. Con la fem de movimiento, los dos lados paralelos al hilo se mueven en campos distintos, B(d) y B(d + w), y tienen fem v·B·L que se oponen en el circuito; los lados perpendiculares al hilo no tienen fem, porque **v**×**B** es perpendicular a ellos.

```python
v_espira, h = 1.0, 1e-7
d0, w0, L0 = 5e-3, 20e-3, 30e-3
derivada = (flujo_espira(10.0, d0 + h, w0, L0) - flujo_espira(10.0, d0 - h, w0, L0)) / (2 * h)
fem_faraday = -derivada * v_espira
fem_lados = v_espira * L0 * (b_hilo(10.0, d0) - b_hilo(10.0, d0 + w0))
print(round(fem_faraday * 1e6, 3), round(fem_lados * 1e6, 3), "µV")  # => 9.6 9.6 µV
```

Las dos dan 9,6 µV. Son la misma ley vista desde dos sitios: la fem de movimiento es lo que la ley de Faraday da cuando lo que cambia es la forma o la posición del circuito.
</details>

<details class="ej" markdown="1">
<summary>3. Mides con el osciloscopio la tensión de la salida de un convertidor buck que conmuta 1 A en 20 ns. Con la pinza de masa de 15 cm ves picos de 2 V en cada conmutación; con el muelle de masa de 1 cm, picos de 0,2 V. ¿Cuál es real? Estima qué inductancia mutua hace falta entre el lazo de la sonda y el lazo de conmutación del convertidor para explicar la diferencia.</summary>

Ninguna está «rota»: cada una es la integral de **E** por el camino de sus cables, como los dos voltímetros. El lazo grande de la pinza encierra el flujo que cambia del lazo de conmutación, que no forma parte de la tensión de salida; el muelle reduce esa área casi a nada, así que su lectura es la que se parece a la salida del convertidor.

La diferencia, 1,8 V, es la fem M·di/dt en el lazo de la pinza:

```python
di_dt = 1.0 / 20e-9
m_necesaria = 1.8 / di_dt
print(round(m_necesaria * 1e9, 1), "nH")  # => 36.0 nH
```

36 nH de mutua: la espira de 20 × 30 mm a 5 mm de un hilo daba 9,7 nH, y el lazo de una pinza de 15 cm tiene varias veces más área, así que es plausible. El capítulo 9 de *Diseño de placas* mide la diferencia entre la pinza larga y el muelle de masa.
</details>
