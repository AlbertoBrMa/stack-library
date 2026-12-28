# El campo giratorio

Un motor de continua gira porque unas escobillas cambian el sentido de la corriente en el rotor justo cuando el par iba a invertirse (capítulo 9 de *Electrónica de potencia*). Funciona, pero las escobillas rozan, se gastan, echan chispas y limitan la velocidad. A finales del siglo XIX, Galileo Ferraris y Nikola Tesla dieron con la alternativa que hoy mueve casi todos los motores industriales: si tres bobinas quietas, repartidas alrededor de un círculo, llevan tres corrientes alternas desfasadas, el campo magnético que crean juntas **gira**, con módulo constante, sin que nada se mueva. Ese campo arrastra lo que pongas dentro: un imán (máquina síncrona), un trozo de hierro con forma (máquina de reluctancia) o una jaula de aluminio en la que induce corrientes (máquina de inducción).

En este capítulo construirás ese campo pieza a pieza: la fuerza magnetomotriz que una bobina reparte por el entrehierro, por qué una sola fase da un campo que late y tres dan uno que gira, el **vector espacial** que lo resume en un número complejo, la velocidad de sincronismo y los pares de polos, la tensión que el campo giratorio induce en un devanado y el principio de par que comparten todas las máquinas rotativas. En la mesa, tres bobinas y el inversor del libro harán girar la aguja de una brújula. Necesitas los circuitos magnéticos (capítulo 2), la fuerza y el par (capítulo 3) y los sistemas trifásicos (capítulo 4).

## Dos campos que quieren alinearse

Antes de cualquier cuenta, la idea que lo explica todo. Un imán en un campo magnético sufre un par que tiende a alinearlo con el campo, como la aguja de una brújula con el campo terrestre: el par es máximo cuando el imán está a 90° del campo y nulo cuando están alineados (capítulo 3). Si el campo se queda quieto, el imán se alinea y se para. Para que gire sin pararse, el campo tiene que ir **siempre por delante**, como la zanahoria delante del burro.

Hay dos maneras de conseguirlo:

- **Mover la corriente del rotor**: el campo del estátor está quieto y un conmutador mecánico (o electrónico) cambia qué conductores del rotor llevan corriente, de modo que el campo del rotor se queda siempre a 90° del del estátor aunque el rotor gire. Es la máquina de continua (capítulo 12) y, con conmutación electrónica, el brushless de seis pasos (capítulo 25 de *Electrónica de potencia*).
- **Hacer girar el campo del estátor**: el rotor no necesita contactos; es el campo quien da vueltas. Es lo que hacen las máquinas de alterna, y es el tema de este capítulo y de los diez siguientes.

## La fuerza magnetomotriz de una bobina en el entrehierro

Un motor de alterna tiene un **estátor**, un cilindro hueco de chapas de hierro con ranuras en su cara interior, y dentro un **rotor**, otro cilindro de chapas, separados por un **entrehierro** de unas décimas de milímetro. Los conductores del devanado van por las ranuras.

Empieza por lo más sencillo: una bobina de N espiras cuyos dos lados están en ranuras diametralmente opuestas (una bobina **de paso diametral**), con una corriente i. El hierro tiene una permeabilidad tan alta que casi toda la reluctancia del circuito magnético está en el entrehierro (capítulo 2). Aplica la ley de Ampère a un camino que sale del rotor, cruza el entrehierro en un ángulo θ, recorre el estátor, vuelve a cruzar el entrehierro en θ + 180° y se cierra por el rotor: abraza las N espiras, así que la fuerza magnetomotriz (fmm) total del camino es N·i. Por simetría, la mitad se gasta en cada cruce: la fmm que «empuja» el flujo a través del entrehierro vale **+N·i/2** en una mitad de la circunferencia y **−N·i/2** en la otra. Es una onda cuadrada en el ángulo θ.

Una onda cuadrada no es lo que quieres: tiene armónicos que producen pares parásitos, ruido y pérdidas. Su serie de Fourier (capítulo 4 de *Señales y control*) dice cuánto hay de cada uno:

```python
import math

def fmm_cuadrada(theta, n_espiras=1, i=1.0):
    """Fmm de una bobina de paso diametral en el entrehierro, en el ángulo theta (rad)."""
    return n_espiras * i / 2 * (1 if math.cos(theta) >= 0 else -1)

def armonico(n, puntos=3600):
    """Amplitud del armónico n de la fmm, por integración numérica en una vuelta."""
    suma = sum(fmm_cuadrada(2 * math.pi * k / puntos) * math.cos(n * 2 * math.pi * k / puntos)
               for k in range(puntos))
    return 2 * suma / puntos

for n in (1, 3, 5, 7):
    print(n, round(armonico(n), 4), round(4 / math.pi / 2 / n, 4))
```

```text
1 0.6366 0.6366
3 -0.2122 0.2122
5 0.1273 0.1273
7 -0.0909 0.0909
```

La fundamental tiene una amplitud de (4/π)·(N·i/2) ≈ 0,637·N·i, un 27 % más que la altura del escalón, y el armónico n vale 1/n de ella, con signo alterno. Los pares (2, 4…) no existen por la simetría de media onda.

## Repartir el devanado

Un estátor real no tiene una bobina por fase, sino varias, repartidas en ranuras contiguas. El reparto suaviza la onda: cada bobina da su escalón un poco desplazado, y la suma se parece a una escalera que se acerca a una senoide.

![Gráfica de la fuerza magnetomotriz en el entrehierro frente al ángulo, de 0 a 360 grados, con el eje vertical de −1 a 1 en múltiplos de N·i. En gris discontinuo, la onda cuadrada de una sola bobina de paso diametral, que vale +0,5 entre −90 y 90 grados y −0,5 en el resto. En azul, la escalera de un devanado con tres bobinas por polo y fase en ranuras separadas 20 grados, con escalones de un tercio, que se acerca a una senoide. En amarillo, la fundamental de la onda cuadrada, una senoide de amplitud 0,637.](figures/11-coil-mmf.svg "Una bobina da una onda cuadrada; repartirla en varias ranuras da una escalera mucho más parecida a su fundamental")

El precio es pequeño: las fmm de las bobinas desplazadas no suman en fase, y la fundamental total es algo menor que la suma aritmética. Esa fracción es el **factor de distribución** k_d. Con q ranuras por polo y por fase, separadas un ángulo γ (en un devanado trifásico, las q ranuras ocupan 60° eléctricos, así que γ = 60°/q), la suma de q fasores iguales desplazados γ da:

```python
def k_distribucion(q, n=1):
    """Factor de distribución del armónico n con q ranuras por polo y fase (franja de 60°)."""
    gamma = math.radians(60 / q)
    return math.sin(n * q * gamma / 2) / (q * math.sin(n * gamma / 2))

for q in (1, 2, 3, 4):
    print(q, [round(k_distribucion(q, n), 3) for n in (1, 5, 7)])
```

```text
1 [1.0, 1.0, 1.0]
2 [0.966, 0.259, -0.259]
3 [0.96, 0.218, -0.177]
4 [0.958, 0.205, -0.158]
```

Con tres ranuras por polo y fase, la fundamental pierde un 4 % y los armónicos 5.º y 7.º se quedan en una quinta parte. El otro truco es el **acortamiento del paso**: bobinas que abarcan algo menos de 180°, por ejemplo 5/6 del paso polar. Su factor de paso es k_p = sen(n·(paso/paso polar)·90°):

```python
def k_paso(acortamiento, n=1):
    return math.sin(n * acortamiento * math.pi / 2)

print([round(k_paso(5 / 6, n), 3) for n in (1, 5, 7)])  # => [0.966, 0.259, 0.259]
print(round(k_distribucion(3) * k_paso(5 / 6), 3))  # => 0.927
```

El producto k_d·k_p es el **factor de devanado** k_w, que verás en todas las fórmulas de tensión inducida y de fmm: un devanado de N espiras por fase se comporta, para la fundamental, como uno de k_w·N espiras concentradas. Con 0,93 de factor, el 5.º armónico queda en 0,218 · 0,259 ≈ 6 % de lo que sería con una bobina concentrada. Desde aquí, el libro trabaja solo con la fundamental: una fmm **senoidal en el espacio**, F(θ) = F̂·cos θ, cuya amplitud es proporcional a la corriente.

!!! nota "Ángulos eléctricos y mecánicos"
    En una máquina de dos polos, una vuelta de la onda de fmm es una vuelta del estátor. Con p pares de polos, la onda se repite p veces por vuelta, y 360° «eléctricos» son 360°/p mecánicos. Todas las fórmulas de este capítulo usan ángulos eléctricos; la velocidad mecánica sale al final dividiendo entre p.

## Un campo que late: una sola fase

Alimenta esa bobina con una corriente alterna, i(t) = Î·cos ωt. La fmm en cada punto del entrehierro es el producto de la forma en el espacio por el valor en el tiempo:

F(θ, t) = F̂·cos θ · cos ωt

Es una onda **estacionaria**: el máximo está siempre en θ = 0 y su valor sube y baja con la corriente, como una cuerda de guitarra que vibra sin desplazarse. Un rotor dentro no sabe hacia dónde girar: el campo empuja igual hacia un lado que hacia el otro.

La identidad trigonométrica cos A·cos B = ½·cos(A − B) + ½·cos(A + B) dice algo que sorprende:

F(θ, t) = ½F̂·cos(θ − ωt) + ½F̂·cos(θ + ωt)

El primer término es una onda de amplitud F̂/2 cuyo máximo está donde θ = ωt: **gira** en sentido positivo a ω rad/s eléctricos. El segundo gira igual de deprisa en sentido contrario. Un campo que late es la suma de dos campos giratorios de media amplitud que dan vueltas en sentidos opuestos:

```python
def una_fase(theta, t, w=2 * math.pi * 50):
    return math.cos(theta) * math.cos(w * t)

def dos_giratorios(theta, t, w=2 * math.pi * 50):
    return 0.5 * math.cos(theta - w * t) + 0.5 * math.cos(theta + w * t)

errores = [abs(una_fase(th / 10, t / 1e4) - dos_giratorios(th / 10, t / 1e4))
           for th in range(63) for t in range(200)]
print(max(errores) < 1e-12)  # => True
```

Esta descomposición no es un truco matemático sin más: explica por qué un motor monofásico no arranca solo y por qué, una vez girando en un sentido, sigue en ese sentido (capítulo 15).

## Tres fases: el campo que gira

Ahora coloca **tres** bobinas iguales con sus ejes desplazados 120° eléctricos en el espacio (fases a, b y c) y aliméntalas con tres corrientes desfasadas 120° en el tiempo, un sistema trifásico equilibrado de secuencia directa (capítulo 4):

i_a = Î·cos ωt, i_b = Î·cos(ωt − 120°), i_c = Î·cos(ωt − 240°)

La fmm total es la suma de tres ondas estacionarias:

F(θ, t) = F̂·[cos θ·cos ωt + cos(θ − 120°)·cos(ωt − 120°) + cos(θ − 240°)·cos(ωt − 240°)]

Descompón cada término en sus dos giratorios. Los tres que giran hacia delante son iguales, ½F̂·cos(θ − ωt), y se suman. Los tres que giran hacia atrás quedan desfasados 0°, 240° y 480°, es decir, 0°, 120° y 240°: suman cero, como las tres tensiones de un sistema equilibrado. Queda:

F(θ, t) = (3/2)·F̂·cos(θ − ωt)

Una onda senoidal de amplitud **constante**, 1,5 veces la de una fase, cuyo máximo da vueltas a la velocidad angular ω. Compruébalo sin álgebra, buscando el máximo de la suma en varios instantes:

```python
def fmm_trifasica(theta, wt):
    return sum(math.cos(theta - k * 2 * math.pi / 3) * math.cos(wt - k * 2 * math.pi / 3)
               for k in range(3))

def maximo(wt, puntos=3600):
    """Ángulo (grados) y valor del máximo de la fmm en el entrehierro en el instante wt."""
    valor, k = max((fmm_trifasica(2 * math.pi * k / puntos, wt), k) for k in range(puntos))
    return round(360 * k / puntos, 1), round(valor, 4)

for grados in (0, 30, 90, 200):
    print(grados, maximo(math.radians(grados)))
```

```text
0 (0.0, 1.5)
30 (30.0, 1.5)
90 (90.0, 1.5)
200 (200.0, 1.5)
```

El máximo está siempre en θ = ωt y vale siempre 1,5. El campo gira como si hubiera un imán dando vueltas dentro del estátor.

![Tres diagramas vectoriales, uno encima de otro, en los instantes ωt = 0, 60 y 120 grados. En cada uno, tres ejes discontinuos en gris marcan las fases a, b y c a 0, 120 y 240 grados, y una circunferencia gris de radio 1,5 es el lugar que recorre la punta del vector suma. Sobre cada eje, una flecha negra de longitud proporcional a la corriente de esa fase en ese instante (negativa si apunta al lado contrario). La flecha azul es la suma, de longitud 1,5. En ωt = 0: a vale 1 a lo largo de su eje, b y c valen −0,5 y apuntan al lado opuesto de sus ejes, y la suma apunta a 0 grados. En ωt = 60: a vale 0,5, b vale 0,5 y c vale −1, y la suma apunta a 60 grados. En ωt = 120: a vale −0,5, b vale 1 y c vale −0,5, y la suma apunta a 120 grados.](figures/11-rotating-snapshots.svg "La fmm de cada fase solo late a lo largo de su eje; la suma tiene siempre el mismo módulo y gira")

## El vector espacial

La figura sugiere una forma más cómoda de hacer la cuenta. Si la fmm en el entrehierro es una senoide en el espacio, basta dar dos números para describirla: su amplitud y el ángulo de su máximo. Un número complejo hace exactamente eso: módulo y argumento. Cada fase aporta un complejo de módulo proporcional a su corriente y argumento igual al ángulo de su eje: i_a en 0°, i_b en 120°, i_c en 240°. Con el operador a = e^(j·120°) (el mismo de las componentes simétricas del capítulo 4), la suma es i_a + a·i_b + a²·i_c.

Por convenio, se multiplica por 2/3 para que el módulo coincida con la amplitud de las corrientes de fase. Es el **vector espacial** de la corriente:

**i⃗ = (2/3)·(i_a + a·i_b + a²·i_c)**

Fíjate en que sus entradas son valores **instantáneos**, no fasores: el vector espacial vale en cualquier instante, con corrientes senoidales o no. Con un sistema equilibrado:

```python
import cmath

a = cmath.exp(2j * math.pi / 3)

def vector_espacial(xa, xb, xc):
    return 2 / 3 * (xa + a * xb + a * a * xc)

def corrientes(wt, amplitud=1.0, secuencia=1):
    """Tres corrientes equilibradas; secuencia=-1 intercambia b y c."""
    return [amplitud * math.cos(wt - secuencia * k * 2 * math.pi / 3) for k in range(3)]

for grados in (0, 45, 135):
    v = vector_espacial(*corrientes(math.radians(grados)))
    print(grados, round(abs(v), 6), round(math.degrees(cmath.phase(v)), 1))
```

```text
0 1.0 0.0
45 1.0 45.0
135 1.0 135.0
```

El vector tiene módulo 1 (la amplitud) y su argumento es ωt: **i⃗ = Î·e^(jωt)**. Es la misma rotación del plano que conoces de los fasores (capítulo 21 de *Circuitos*), con una diferencia de lectura importante: un fasor es una forma compacta de escribir una senoide en el tiempo; el vector espacial es una magnitud que apunta de verdad hacia un sitio del entrehierro, la dirección del máximo del campo.

Multiplicar por e^(jφ) gira un vector un ángulo φ sin cambiar su módulo; en componentes, x' = x·cos φ − y·sen φ e y' = x·sen φ + y·cos φ, la matriz de rotación de dos dimensiones. Esa operación será la base del control vectorial: girar el vector espacial con el rotor para verlo quieto (la transformada de Park, capítulo 23).

```python
def girar(x, y, phi):
    return x * math.cos(phi) - y * math.sin(phi), x * math.sin(phi) + y * math.cos(phi)

z = complex(1.0, 0.5) * cmath.exp(1j * math.radians(30))
print([round(c, 6) for c in girar(1.0, 0.5, math.radians(30))] == [round(z.real, 6), round(z.imag, 6)])  # => True
```

## Pares de polos y velocidad de sincronismo

Con una bobina por fase cuyos lados están a 180° mecánicos, la onda de fmm tiene un polo norte y un polo sur: la máquina es de **dos polos** (p = 1) y el campo da una vuelta mecánica por cada periodo de la corriente. Si cada fase tiene dos grupos de bobinas, repartidos de modo que la onda se repite dos veces en la circunferencia (cuatro polos, p = 2), un periodo eléctrico solo avanza el campo media vuelta. En general, el campo gira a la **velocidad de sincronismo**:

n_s = 60·f/p (rpm), ω_s = 2π·f/p (rad/s)

```python
def sincronismo(f, p):
    return 60 * f / p

for p in (1, 2, 3, 4):
    print(f"p = {p}: {sincronismo(50, p):.0f} rpm a 50 Hz, {sincronismo(60, p):.0f} rpm a 60 Hz")
```

```text
p = 1: 3000 rpm a 50 Hz, 3600 rpm a 60 Hz
p = 2: 1500 rpm a 50 Hz, 1800 rpm a 60 Hz
p = 3: 1000 rpm a 50 Hz, 1200 rpm a 60 Hz
p = 4: 750 rpm a 50 Hz, 900 rpm a 60 Hz
```

Esta tabla está detrás de los números de las placas de características: un motor de inducción de 4 polos a 50 Hz pone «1450 rpm» porque gira algo por debajo de 1500 (el deslizamiento, capítulo 13), y el motor de referencia del libro, de 4 polos, va a 1448 rpm en su punto nominal. Las velocidades intermedias solo se consiguen cambiando la frecuencia: es lo que hace un variador (capítulo 22). Y los motores de gimbal y de dron, de muchos pares de polos (el PMSM de referencia tiene p = 7), giran despacio a frecuencias eléctricas altas: con 7 pares de polos, 1000 rpm piden 117 Hz.

## Invertir el giro y lo que pasa si falta una fase

El campo gira en el sentido en que las corrientes alcanzan su máximo, de la fase a hacia la b y hacia la c. Intercambiar dos fases cualesquiera (b por c) convierte la secuencia directa en inversa, y el vector espacial pasa a ser Î·e^(−jωt): gira al revés.

```python
for grados in (0, 45, 135):
    v = vector_espacial(*corrientes(math.radians(grados), secuencia=-1))
    print(grados, round(abs(v), 6), round(math.degrees(cmath.phase(v)), 1))
```

```text
0 1.0 0.0
45 1.0 -45.0
135 1.0 -135.0
```

Es la razón por la que, cuando un electricista conecta un motor trifásico y gira al revés, cambia dos cables de sitio y listo. Es también una razón para no fiarse de una conexión hecha «por colores» en una bomba o un ventilador cuyo sentido importa.

¿Y si una fase se abre, por un fusible fundido o un contacto quemado? En un motor en estrella con la fase c abierta, i_c = 0 y, por la ley de Kirchhoff en el neutro, i_b = −i_a. Las dos bobinas que quedan llevan la misma corriente con signos opuestos, y sus fmm suman una onda estacionaria a lo largo de una dirección fija: el campo late. Las componentes simétricas del capítulo 4 lo dicen con números: la secuencia directa y la inversa salen iguales.

```python
def secuencias(xa, xb, xc):
    """Componentes directa e inversa (fasores) de tres fasores de fase."""
    return (xa + a * xb + a * a * xc) / 3, (xa + a * a * xb + a * xc) / 3

directa, inversa = secuencias(1, -1, 0)
print(round(abs(directa), 4), round(abs(inversa), 4))  # => 0.5774 0.5774
```

Un motor parado con una fase abierta no arranca: los dos campos giratorios tiran igual en sentidos opuestos, y el motor zumba mientras su corriente sube y lo calienta. Si ya estaba girando, sigue haciéndolo, pero con una corriente mayor (capítulo 15 hace la cuenta). Por eso los relés de protección de los motores vigilan la pérdida de fase (capítulo 27).

## La tensión que induce el campo giratorio

El campo giratorio también trabaja en sentido contrario: al barrer las espiras del propio estátor, induce en ellas una tensión. Es la **fuerza contraelectromotriz** de las máquinas de alterna, y su valor sale de la ley de Faraday (capítulo 3).

Sea Φ el flujo de un polo: la integral de la densidad de flujo del entrehierro bajo medio periodo de la onda. Cuando el máximo del campo pasa por el eje de una bobina de paso diametral, el flujo que esta abraza es +Φ; medio periodo eléctrico después, −Φ. El flujo concatenado por la bobina varía como λ(t) = N·Φ·cos ωt, y la tensión inducida es e = −dλ/dt = ω·N·Φ·sen ωt. Su valor eficaz, con el factor de devanado del reparto:

**E = (2π/√2)·f·k_w·N·Φ ≈ 4,44·f·k_w·N·Φ**

La misma fórmula del transformador (capítulo 6), y no por casualidad: un transformador es un circuito magnético con un flujo alterno que no se mueve, y aquí el flujo es constante en módulo pero gira; para cada bobina, lo que cuenta es el flujo que la atraviesa, que en los dos casos es senoidal.

Un ejemplo con números: un devanado de 230 V por fase a 50 Hz, con 200 espiras por fase en serie y el factor de devanado de antes. ¿Qué flujo por polo necesita?

```python
def flujo_por_polo(e_eficaz, f, n_espiras, k_w):
    return e_eficaz / (2 * math.pi / math.sqrt(2) * f * k_w * n_espiras)

phi = flujo_por_polo(230, 50, 200, k_distribucion(3) * k_paso(5 / 6))
print(f"{phi * 1e3:.2f} mWb")  # => 5.58 mWb
```

Dos consecuencias que verás una y otra vez. La primera: el flujo es proporcional a **E/f**. Si un variador baja la frecuencia sin bajar la tensión, el flujo sube, el hierro se satura y la corriente de magnetización se dispara: por eso se mantiene la relación V/f (capítulo 22). La segunda: a frecuencia y tensión fijas, el flujo de una máquina conectada a la red está prácticamente fijado por la red, por mucho que cambie la carga; lo que cambia con la carga son las corrientes.

## El par: dos campos que quieren alinearse

Vuelve a la primera sección con las herramientas nuevas. Si el estátor crea una onda de fmm F⃗_s y el rotor otra, F⃗_r, y las dos giran a la misma velocidad, el par entre ellas depende del ángulo δ que las separa. Por trabajos virtuales sobre la energía del entrehierro (capítulo 3) se llega, para ondas senoidales y un entrehierro uniforme, a:

**T = k·F_s·F_r·sen δ**

donde k depende de la geometría (el radio, la longitud y el entrehierro) y del número de pares de polos. Tres lecturas de esta expresión:

- **El par medio solo existe si las dos ondas giran a la misma velocidad.** Si giran a velocidades distintas, δ cambia sin parar, sen δ va de +1 a −1 y el par medio es cero: la máquina vibra, pero no empuja.
- **El par es máximo a 90°.** Por eso todos los controles buscan esa situación: el conmutador de la máquina de continua la fuerza mecánicamente, la conmutación de seis pasos la aproxima a ±30° y el control vectorial (capítulos 24 y 25) la mantiene exacta, calculando el ángulo en cada ciclo de PWM.
- **Cada tipo de máquina resuelve a su manera lo de «la misma velocidad».**

| Máquina | Campo del estátor | Campo del rotor | Cómo giran juntos |
|---|---|---|---|
| Continua (capítulo 12) | quieto, de los polos | quieto en el espacio, gracias al conmutador | los dos están quietos |
| Síncrona e imanes permanentes (capítulos 17 y 18) | giratorio, a ω_s | de imanes o de un devanado de continua, fijo al rotor | el rotor gira a ω_s exactamente |
| Inducción (capítulos 13 a 15) | giratorio, a ω_s | de corrientes inducidas a la frecuencia s·f | las corrientes del rotor giran respecto a él a s·ω_s; sumado al giro del rotor, dan ω_s |
| Reluctancia (capítulo 19) | giratorio o conmutado | ninguno: el rotor de hierro busca la reluctancia mínima | el rotor gira con el campo |

La tercera fila es la ingeniosa, y es la parte IV entera: el rotor de un motor de inducción no gira a la velocidad del campo, pero sus corrientes inducidas forman una onda que, vista desde el estátor, sí lo hace.

## En la mesa

Vas a ver girar un campo con tres bobinas en estrella, el inversor de referencia del libro (el ATmega328P a 16 MHz con un DRV8313 a 12 V, el mismo de los capítulos 16, 21 y 22) y una brújula en el centro. Este montaje es la base del proyecto del capítulo 16, que cambiará la brújula por una lata de aluminio: haz las bobinas con cuidado, porque se quedan.

**Las bobinas.** Tres bobinas iguales de hilo de cobre esmaltado de 0,30 mm, de 600 espiras cada una, sobre un carrete de 30 mm de largo y 10 mm de diámetro interior (un tubo de plástico sobre un tornillo M8 de acero de 40 mm, que hace de núcleo). Con una taladradora a pocas vueltas se enrollan en un rato. La resistencia esperada:

```python
RHO_CU = 1.724e-8                    # ohmios·metro, cobre recocido a 20 °C

def bobina(espiras, d_hilo, d_esmalte, largo, d_interior):
    """Capas, diámetro exterior y resistencia de una bobina enrollada a capas ordenadas."""
    por_capa = int(largo / d_esmalte)
    capas = math.ceil(espiras / por_capa)
    d_exterior = d_interior + 2 * capas * d_esmalte
    longitud = espiras * math.pi * (d_interior + d_exterior) / 2
    r = RHO_CU * longitud / (math.pi * d_hilo**2 / 4)
    return capas, d_exterior, longitud, r

capas, d_ext, largo_hilo, r_bobina = bobina(600, 0.30e-3, 0.34e-3, 30e-3, 10e-3)
print(f"{capas} capas, Ø {d_ext * 1e3:.1f} mm, {largo_hilo:.1f} m de hilo, {r_bobina:.2f} Ω")  # => 7 capas, Ø 14.8 mm, 23.3 m de hilo, 5.69 Ω
```

Unos 5,7 Ω por bobina (el diámetro con esmalte, 0,34 mm, es típico del grado 1; el tuyo puede variar: mide la resistencia de cada bobina con el multímetro y apúntala). Coloca las tres bobinas sobre una tabla con sus ejes radiales a 120° y los extremos de los núcleos a 40 mm del centro. Une los finales de las tres en un punto (la estrella) y lleva los principios a las salidas OUT1, OUT2 y OUT3 del DRV8313. **Todas enrolladas en el mismo sentido y conectadas igual**: es lo que permite que las fmm se sumen como en la teoría.

![Vista desde arriba del montaje de la mesa. Tres bobinas con núcleo de tornillo, dibujadas como rectángulos, colocadas con sus ejes radiales a 0, 120 y 240 grados alrededor de un centro, con los extremos de los núcleos a 40 mm de él. La bobina a está a la derecha, la b arriba a la izquierda y la c abajo a la izquierda. En el centro, una brújula. Los finales de las tres bobinas se unen en el punto de estrella N; los principios van a OUT1, OUT2 y OUT3 del DRV8313. A la izquierda, un recuadro con el ATmega328P, cuyas salidas PB1, PB2 y PB3 van a las entradas IN1, IN2 e IN3 del DRV8313, PD5, PD6 y PD7 a EN1, EN2 y EN3, y PD4 a nSLEEP. El DRV8313 se alimenta con 12 V.](figures/11-three-coils.svg "Tres bobinas a 120°, en estrella, gobernadas por el inversor del libro: el campo del centro gira")

**El conexionado del inversor.** Las entradas IN1, IN2 e IN3 del DRV8313 van a PB1 (OC1A), PB2 (OC1B) y PB3 (OC2A), las salidas de PWM de la configuración del capítulo 21; EN1, EN2 y EN3 van a PD5, PD6 y PD7, nSLEEP a PD4 y nRESET a PD3. Según la hoja de datos del DRV8313 (revisión SLVSBA5D de Texas Instruments), cada salida es un semipuente de MOSFET de canal N que funciona entre 8 y 60 V, admite 2,5 A de pico y tiene unos 0,24 Ω por transistor a 25 °C; con ENx a 0 la salida queda al aire, y con ENx a 1 sigue a INx. Sus entradas aceptan como 1 cualquier tensión por encima de 2,2 V, así que el ATmega a 5 V las gobierna directamente. nSLEEP y nRESET tienen una resistencia interna a masa: el chip duerme hasta que el ATmega los pone a 1, y hay que esperar 1 ms a que despierte. nFAULT (de drenador abierto) va a PD2, con el *pull-up* interno del ATmega.

**Un campo que salta: seis pasos.** Antes de generar senoides (eso es el proyecto), una versión sencilla: en cada paso, una fase a 12 V con PWM, otra a masa y la tercera al aire, como en la conmutación de seis pasos de un brushless (capítulo 25 de *Electrónica de potencia*). El vector espacial no gira suave, sino a saltos de 60°, y la brújula salta con él. Con dos bobinas en serie (11,4 Ω) más dos transistores (0,48 Ω), 12 V darían 1 A; con un PWM del 25 %, la corriente media es unos 0,25 A, suficiente para mover la aguja sin calentar las bobinas:

```python
def corriente_seis_pasos(v=12.0, ciclo=64 / 255, r=r_bobina, r_ds=0.24):
    return ciclo * v / (2 * r + 2 * r_ds)

print(f"{corriente_seis_pasos():.2f} A")  # => 0.25 A
for paso in ((1, -1, 0), (1, 0, -1), (0, 1, -1)):
    v = vector_espacial(*paso)
    print(paso, round(abs(v), 3), round(math.degrees(cmath.phase(v))))
```

```text
(1, -1, 0) 1.155 -30
(1, 0, -1) 1.155 30
(0, 1, -1) 1.155 90
```

El firmware configura los temporizadores como el inversor de referencia (Timer1 en *phase correct* de 8 bits y Timer2 en *phase correct*, sin preescalado, arrancados a la vez con GTCCR: 31,37 kHz) y recorre los seis pasos, uno cada 250 ms. El `uart.h` es el común de los libros:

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
// Seis pasos con el inversor de referencia: IN1-IN3 en PB1, PB2 y PB3; EN1-EN3 en PD5-PD7.
#include <avr/interrupt.h>
#include <avr/io.h>
#include <avr/sleep.h>
#include <util/delay.h>
#include "uart.h"

#define CICLO 64                      // 64/255: un 25 % en la fase que va a 12 V
#define EN_TODOS (_BV(PD5) | _BV(PD6) | _BV(PD7))

static const int8_t pasos[6][3] = {   // +1: PWM hacia 12 V; -1: a masa; 0: al aire
    {1, -1, 0}, {1, 0, -1}, {0, 1, -1}, {-1, 1, 0}, {-1, 0, 1}, {0, -1, 1},
};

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
    volatile uint8_t *const ocr[3] = {&OCR1AL, &OCR1BL, &OCR2A};   // bytes bajos: 8 bits
    uint8_t en = 0;
    for (uint8_t k = 0; k < 3; k++) {
        *ocr[k] = p[k] > 0 ? CICLO : 0;
        if (p[k] != 0) en |= _BV(PD5 + k);
    }
    PORTD = (PORTD & ~EN_TODOS) | en;
}

int main(void) {
    uart_iniciar();
    inversor_iniciar();
    PORTD |= _BV(PD3) | _BV(PD4);                    // nRESET y nSLEEP a 1: el DRV8313 despierta
    _delay_ms(1);
    for (uint8_t k = 0; k < 6; k++) {
        aplicar(pasos[k]);
        printf("paso %u: OCR %3u %3u %3u, EN %u%u%u\n", k, OCR1A, OCR1B, OCR2A,
               (PORTD >> PD5) & 1, (PORTD >> PD6) & 1, (PORTD >> PD7) & 1);
        _delay_ms(250);
    }
    PORTD &= ~EN_TODOS;                              // todo al aire
    printf("TCCR1A %02X TCCR1B %02X TCCR2A %02X TCCR2B %02X\n", TCCR1A, TCCR1B, TCCR2A, TCCR2B);
    cli();
    sleep_mode();
}
```

```text
paso 0: OCR  64   0   0, EN 110
paso 1: OCR  64   0   0, EN 101
paso 2: OCR   0  64   0, EN 011
paso 3: OCR   0  64   0, EN 110
paso 4: OCR   0   0  64, EN 101
paso 5: OCR   0   0  64, EN 011
TCCR1A A1 TCCR1B 01 TCCR2A 81 TCCR2B 01
```

La salida del banco de simavr es esta (sin anotaciones, porque la imprime siempre la misma línea). Fíjate en el paso 0: OCR1A a 64 con EN1 a 1 (la fase a, troceada hacia 12 V), OCR1B a 0 con EN2 a 1 (la fase b, a masa) y EN3 a 0 (la c, al aire). Cuando la fase a se apaga dentro de cada periodo del PWM, su transistor de abajo conduce y la corriente de las bobinas recircula por los dos de abajo: la recirculación lenta del capítulo 9 de *Electrónica de potencia*.

Graba el programa con el `_delay_ms` en un bucle sin fin y mira la brújula: salta 60° cada cuarto de segundo, en el sentido de a hacia b y hacia c, y da una vuelta cada 1,5 s. Intercambia dos de los cables OUT y debe girar al revés. Con el multímetro en continua, la corriente que sale de la fuente debe rondar los 64 mA: los 0,25 A medios de las bobinas solo pasan por la fuente durante el 25 % del tiempo en que la fase está a 12 V (en la recirculación, no).

```python
print(f"{0.25 * 64 / 255 * 1000:.0f} mA de la fuente")  # => 63 mA de la fuente
```

| Medida | Esperado (calculado) | Margen razonable |
|---|---|---|
| Resistencia de cada bobina | 5,69 Ω | ±10 %: diámetro real del hilo, número de espiras |
| Corriente media de las bobinas activas | 0,25 A | ±15 % |
| Corriente media de la fuente | 63 mA | de 50 a 80 mA (añade el consumo del DRV8313) |
| Giro de la brújula | 60° por paso, una vuelta en 1,5 s | — |

## Avería

Un compañero ha montado las tres bobinas y su brújula gira, pero mal: **al revés** de lo esperado y a tirones, dos saltos cortos y uno largo, y en los saltos largos la aguja se pasa y vuelve. Ha comprobado con el multímetro que las tres bobinas miden 5,7 Ω y que los cables OUT1, OUT2 y OUT3 van a a, b y c en orden.

<details class="ej" markdown="1">
<summary>Solución</summary>

Una de las bobinas está **conectada al revés** (sus dos extremos intercambiados, o enrollada en sentido contrario). Con la bobina b invertida, la fmm de b apunta a 120° + 180° = 300° cuando su corriente es positiva. Repite la cuenta de los seis pasos con el signo de b cambiado:

```python
for paso in ((1, -1, 0), (1, 0, -1), (0, 1, -1), (-1, 1, 0), (-1, 0, 1), (0, -1, 1)):
    xa, xb, xc = paso
    v = vector_espacial(xa, -xb, xc)
    print(paso, round(abs(v), 3), round(math.degrees(cmath.phase(v))))
```

```text
(1, -1, 0) 0.667 60
(1, 0, -1) 1.155 30
(0, 1, -1) 0.667 0
(-1, 1, 0) 0.667 -120
(-1, 0, 1) 1.155 -150
(0, -1, 1) 0.667 180
```

El campo va de 60° a 30°, a 0°, salta a −120°, sigue a −150° y a 180°, y vuelve a 60°: saltos de −30°, −30° y −120°. Gira **al revés** y a tirones, y el módulo cambia de paso a paso (0,667 frente a 1,155), así que la fuerza sobre la aguja también. Es lo que ve el compañero. En términos de componentes simétricas, invertir una bobina mete una gran componente inversa en el campo.

Para encontrar la bobina invertida sin desmontar nada, alimenta cada bobina sola con continua (una fase a 12 V con el 25 % y la otra fase a masa, por la bobina y la estrella) y mira hacia dónde apunta la aguja: las tres tienen que dar el mismo polo hacia el centro. La que dé el contrario es la que hay que dar la vuelta (intercambia sus dos cables).
</details>

## Resumen

- Todas las máquinas rotativas dan par porque dos campos tienden a alinearse: T = k·F_s·F_r·sen δ, con par medio solo si los dos giran a la misma velocidad y máximo a 90°.
- Una bobina de paso diametral crea en el entrehierro una fmm cuadrada de ±N·i/2, cuya fundamental vale (4/π)·N·i/2. Repartir el devanado y acortar el paso dejan casi solo la fundamental, a cambio de un factor de devanado k_w = k_d·k_p algo menor que 1 (0,93 con q = 3 y paso de 5/6).
- Una fase con corriente alterna da un campo que **late**: la suma de dos campos giratorios de media amplitud en sentidos opuestos.
- Tres fases desplazadas 120° en el espacio y en el tiempo dan un campo que **gira** con amplitud constante, 3/2 la de una fase, a ω eléctricos: a la velocidad de sincronismo n_s = 60·f/p.
- El **vector espacial** i⃗ = (2/3)·(i_a + a·i_b + a²·i_c) resume el campo en un complejo cuyo argumento es la dirección del máximo; con un sistema equilibrado, Î·e^(jωt). Girar un vector es multiplicarlo por e^(jφ).
- Intercambiar dos fases invierte el giro; perder una fase convierte el campo en pulsante (directa e inversa iguales) y un motor parado no arranca.
- El campo giratorio induce en cada fase E = 4,44·f·k_w·N·Φ: el flujo es proporcional a E/f.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un motor de inducción tiene en su placa «50 Hz, 960 rpm». ¿Cuántos polos tiene? ¿A qué velocidad giraría su campo si un variador lo alimenta a 35 Hz?</summary>

Un motor de inducción gira algo por debajo de su velocidad de sincronismo, así que hay que buscar la velocidad de sincronismo inmediatamente superior a 960 rpm en la tabla de 50 Hz: 1000 rpm, que corresponde a p = 3, **seis polos**. A 35 Hz, el campo gira a 60 · 35 / 3 = 700 rpm, y el rotor algo por debajo. Los pares de polos son una propiedad constructiva del devanado: el variador cambia la frecuencia, no los polos.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula el vector espacial de tres corrientes equilibradas con un 5 % de tercer armónico en cada fase. ¿Aparece el armónico en el campo? ¿Y uno del 5.º?</summary>

El tercer armónico de las tres fases está en fase: cos(3(ωt − 120°)) = cos(3ωt − 360°) = cos 3ωt. Es una componente **homopolar**, y 1 + a + a² = 0, así que desaparece del vector espacial:

```python
def con_armonico(wt, n, k=0.05):
    return [math.cos(wt - j * 2 * math.pi / 3) + k * math.cos(n * (wt - j * 2 * math.pi / 3))
            for j in range(3)]

modulos3 = [abs(vector_espacial(*con_armonico(math.radians(g), 3))) for g in range(360)]
modulos5 = [abs(vector_espacial(*con_armonico(math.radians(g), 5))) for g in range(360)]
print(round(min(modulos3), 4), round(max(modulos3), 4))  # => 1.0 1.0
print(round(min(modulos5), 4), round(max(modulos5), 4))  # => 0.95 1.05
```

Con el 3.º, el vector espacial no cambia (y en una estrella sin neutro esa corriente ni siquiera puede circular). El 5.º, en cambio, forma un sistema de secuencia **inversa** (5 · 120° = 600° = 240°): un vector de 0,05 que gira a −5ω y que, sumado al principal, hace que el módulo oscile entre 0,95 y 1,05 seis veces por periodo. Esa oscilación es un rizado de par de 6·f: la firma de un inversor de seis pasos o de una red con armónicos.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el firmware de un variador escrito con ayuda de una IA. Para invertir el sentido del motor, cambia el signo de la frecuencia del generador senoidal. Otro compañero propone en su lugar intercambiar las tablas de las fases b y c. ¿Son equivalentes? ¿Hay algún caso en que uno de los dos métodos sea peligroso?</summary>

Las dos soluciones invierten la secuencia y, por tanto, el sentido de giro del campo: cos(−ωt − k·120°) = cos(ωt + k·120°), que es la secuencia a, c, b. Son equivalentes **en régimen**. La diferencia está en la transición. Cambiar el signo de la frecuencia de forma gradual (pasando por cero con una rampa) mantiene la continuidad de las tensiones: el ángulo del vector se frena, se para y vuelve, y las corrientes no saltan. Intercambiar las tablas de golpe con el motor girando cambia en un instante la fase de las tensiones b y c: el vector de tensión salta y el motor, que tiene su propia fcem girando hacia delante, ve de repente la tensión al revés: es un frenado a contracorriente (capítulo 14), con un pico de corriente de varias veces la nominal que puede disparar la protección del inversor. La versión segura: rampa de frecuencia hasta cero, y solo entonces cambiar el sentido (que en ese punto da igual cómo se haga).
</details>
