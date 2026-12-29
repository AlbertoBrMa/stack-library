# El potencial eléctrico

La tensión es la magnitud más usada de toda la electrónica: la mides con el multímetro, la escribes en cada nudo de un esquema y la sumas alrededor de cada malla con la ley de Kirchhoff. En *Circuitos* se definió como energía por unidad de carga (capítulo 2 de *Circuitos*) y desde entonces se ha dado por supuesto que entre dos puntos hay **una** tensión, la misma la midas como la midas. Este capítulo explica de dónde sale esa idea, por qué funciona tan bien y cuándo deja de ser verdad.

La herramienta es el **potencial eléctrico** V: un número en cada punto del espacio, en lugar de una flecha, del que el campo sale por derivación (**E** = −∇V). Vas a ver por qué el campo electrostático permite definirlo (el trabajo no depende del camino), el potencial de una carga y de un dipolo, las **superficies equipotenciales**, la energía de un sistema de cargas y dónde está guardada (en el campo, con ½ε0E² julios por metro cúbico) y qué es exactamente la «tensión» de los circuitos. En la mesa dibujarás las equipotenciales de una hoja conductora con el multímetro.

## Trabajo y campo conservativo

Lleva una carga q de un punto A a un punto B en un campo eléctrico. El campo le hace una fuerza q**E** en cada punto del camino, y el trabajo que hace es la suma, a lo largo del camino, de la fuerza por cada trocito de desplazamiento d**l** (solo cuenta la componente de la fuerza a lo largo del camino, de ahí el producto escalar). Es la **integral de línea** del capítulo 2:

```text
W = ∫ q·E · dl     (de A a B, por un camino dado)
```

En general, el resultado depende del camino: el trabajo del rozamiento para llevar una caja de una esquina a otra de una habitación es mayor si das un rodeo. Pero el campo de una carga puntual tiene una propiedad especial: es **radial** y su módulo solo depende de la distancia. En cualquier trocito del camino, solo cuenta la parte del desplazamiento que te acerca o te aleja de la carga (la que va de lado es perpendicular al campo y no hace trabajo), y lo que suma esa parte entre A y B solo depende de a qué distancia empiezas y a qué distancia terminas. Por superposición, lo mismo vale para el campo de cualquier distribución de cargas quietas:

**En electrostática, el trabajo del campo entre dos puntos no depende del camino.** Y su corolario, a lo largo de cualquier camino cerrado:

```text
∮ E · dl = 0
```

Un campo con esa propiedad se llama **conservativo**. En la forma local, con el rotacional del capítulo 3 (la circulación por unidad de área de un caminito muy pequeño), se escribe ∇ × **E** = 0. Esto es una ley de la electrostática, pero no del electromagnetismo: cuando hay campos magnéticos que cambian, ∇ × **E** = −∂**B**/∂t (capítulo 16) y todo lo de este capítulo deja de valer tal cual. La última sección vuelve sobre eso.

En el capítulo 2 lo comprobaste con el campo de una carga. Con un dipolo, donde el campo ya no es radial, sigue valiendo: dos caminos distintos entre los mismos puntos, sumando **E**·d**l** en muchos trocitos.

```python
import math

EPS0 = 8.8541878188e-12      # F/m, CODATA 2022
K = 1 / (4 * math.pi * EPS0)

def campo(cargas, x, y):
    """Campo (Ex, Ey) en el plano z = 0 de cargas puntuales (q, x, y) del mismo plano."""
    ex = ey = 0.0
    for q, xq, yq in cargas:
        dx, dy = x - xq, y - yq
        r3 = math.hypot(dx, dy) ** 3
        ex += K * q * dx / r3
        ey += K * q * dy / r3
    return ex, ey

def integral_de_linea(cargas, camino, n):
    """Suma de E·dl a lo largo de camino(t), t de 0 a 1, con n trocitos (punto medio)."""
    total = 0.0
    for i in range(n):
        x0, y0 = camino(i / n)
        x1, y1 = camino((i + 1) / n)
        ex, ey = campo(cargas, (x0 + x1) / 2, (y0 + y1) / 2)
        total += ex * (x1 - x0) + ey * (y1 - y0)
    return total

dipolo = [(1e-9, 0.005, 0.0), (-1e-9, -0.005, 0.0)]     # ±1 nC separadas 1 cm
A, B = (0.02, 0.01), (-0.01, 0.02)
recto = lambda t: (A[0] + t * (B[0] - A[0]), A[1] + t * (B[1] - A[1]))
rodeo = lambda t: (A[0] + t * (B[0] - A[0]) + 0.05 * math.sin(math.pi * t),
                   A[1] + t * (B[1] - A[1]) + 0.04 * math.sin(math.pi * t))
w1 = integral_de_linea(dipolo, recto, 2000)
w2 = integral_de_linea(dipolo, rodeo, 2000)
print(round(w1, 2), round(w2, 2))  # => 241.21 241.21
```

El rodeo pasa por puntos donde el campo es muy distinto y es varias veces más largo, y la suma da lo mismo hasta la última cifra mostrada. Esos 241 V son la **diferencia de potencial** entre A y B: el trabajo que hace el campo por cada culombio que lleva de A a B.

## El potencial

Si el trabajo no depende del camino, se puede asignar a cada punto un número, el **potencial** V, de modo que la diferencia entre dos puntos sea el trabajo por unidad de carga:

```text
V(B) − V(A) = −∫ E · dl     (de A a B, por cualquier camino)
```

El signo menos dice que el potencial **baja** en el sentido del campo, como la altura baja en el sentido en que cae una pelota. Se mide en voltios (V = J/C). Solo las diferencias tienen sentido físico, así que hay que elegir un punto de referencia donde V = 0: en problemas de cargas aisladas se elige el infinito; en un circuito, el nudo que llamas masa (capítulo 2 de *Circuitos*).

Para una carga puntual, con el cero en el infinito, la integral sale de un paseo radial desde el infinito hasta r:

```text
V(r) = k·q / r
```

Cae como 1/r, más despacio que el campo. Y como el potencial es un número y no un vector, la superposición es una suma de números sin componentes: el potencial de muchas cargas es Σ k·qi/ri. Es una de sus grandes ventajas.

```python
def potencial(cargas, x, y):
    return sum(K * q / math.hypot(x - xq, y - yq) for q, xq, yq in cargas)

print(round(potencial(dipolo, *A) - potencial(dipolo, *B), 2))  # => 241.21
```

El mismo número que las dos integrales de línea, ahora sin integrar: A está 241 V por encima de B (está más cerca de la carga positiva). Una unidad de energía que sale de aquí y que aparece en todos los libros de semiconductores es el **electronvoltio**: la energía que gana un electrón al bajar 1 V de potencial (o que pierde al subirlo), 1 eV = 1,602176634·10⁻¹⁹ J. La energía térmica típica de una partícula a temperatura ambiente, kB·T, expresada así, es la **tensión térmica** de los diodos y los transistores (capítulo 2 de *Electrónica analógica*):

```python
E_CHARGE = 1.602176634e-19   # C, exacta
K_B = 1.380649e-23           # J/K, exacta
print(round(K_B * 300 / E_CHARGE * 1000, 2), "mV")  # => 25.85 mV
```

### El potencial de un dipolo

Para el dipolo del capítulo 5, lejos de las cargas (r ≫ d), los dos términos kq/r casi se cancelan y queda

```text
V = k · p · cos θ / r²
```

con θ el ángulo desde el eje del dipolo. Cae como 1/r², un orden más deprisa que el de una carga, igual que el campo caía como 1/r³ en lugar de 1/r². El plano perpendicular al dipolo que pasa por su centro (θ = 90°) está entero a potencial cero: cada punto está a la misma distancia de +q que de −q.

## E = −∇V y las equipotenciales

El potencial se obtiene del campo integrando; el campo, del potencial, derivando. Si das un paso pequeño d**l**, el potencial cambia dV = −**E**·d**l**: cambia más deprisa si caminas a lo largo del campo y nada si caminas de lado. La dirección en la que un campo escalar crece más deprisa, con módulo igual a ese ritmo, es el **gradiente** del capítulo 3, y la relación queda:

```text
E = −∇V
```

El campo apunta hacia donde el potencial baja más deprisa, con un módulo igual a la pendiente. Con diferencias finitas:

```python
def gradiente_menos(f, x, y, h=1e-7):
    return (-(f(x + h, y) - f(x - h, y)) / (2 * h),
            -(f(x, y + h) - f(x, y - h)) / (2 * h))

v_dipolo = lambda x, y: potencial(dipolo, x, y)
print([round(c, 1) for c in gradiente_menos(v_dipolo, *A)])  # => [11499.5, 10735.7]
print([round(c, 1) for c in campo(dipolo, *A)])  # => [11499.5, 10735.7]
```

Esta es la razón práctica para usar el potencial: es **una** función escalar en lugar de tres componentes, se suma sin preocuparse por las direcciones, y el campo sale de ella cuando hace falta. El capítulo 9 da un paso más y resuelve directamente la ecuación que cumple V.

Las superficies donde V es constante son las **equipotenciales** (en un corte plano, curvas de nivel, como las de un mapa topográfico). Moverse por una equipotencial no cuesta trabajo, así que el campo no tiene componente a lo largo de ella: **las líneas de campo cortan las equipotenciales en ángulo recto**. Donde las equipotenciales están juntas, el potencial cambia deprisa y el campo es intenso.

![Mapa de un dipolo en el plano: una carga positiva a la derecha y una negativa a la izquierda. Curvas cerradas alrededor de cada carga, en trazo fino, son las equipotenciales: muy juntas cerca de las cargas y cada vez más espaciadas al alejarse; las de la carga positiva, a potencial positivo, y las de la negativa, a potencial negativo. La mediatriz vertical entre las dos cargas, discontinua, es la equipotencial de 0 V. Líneas de campo más gruesas salen de la positiva y entran en la negativa, cruzando cada equipotencial en ángulo recto.](figures/07-dipole-potential.svg "Equipotenciales (finas) y líneas de campo (gruesas) de un dipolo: se cortan en ángulo recto")

Un conductor en equilibrio es una equipotencial entera, por dentro y por su superficie, porque dentro E = 0 y moverse por él no cuesta trabajo (capítulo 6). Es la condición que se usó para repartir la carga entre dos esferas unidas por un cable en el efecto punta: las dos son el mismo conductor, y por tanto están al mismo potencial, kQ1/R1 = kQ2/R2. Y es la que hace funcionar la idea de «nudo» de un circuito: todo un trozo de cobre, con lo que tenga soldado, está a un solo potencial, mientras su resistencia sea despreciable.

## La energía de un sistema de cargas

¿Cuánto trabajo cuesta reunir un grupo de cargas que al principio estaban infinitamente separadas? Trae la primera: no cuesta nada, porque aún no hay campo. Trae la segunda: hay que vencer el campo de la primera, y cuesta q2·V1(r12) = k·q1·q2/r12. La tercera nota el campo de las dos anteriores, y así sucesivamente. El total es la suma sobre todas las parejas:

```text
W = Σ k · qi · qj / rij     (cada pareja una vez)
```

Positiva si las cargas se repelen (has tenido que empujar) y negativa si se atraen (el sistema te ha devuelto energía, y para separarlas tendrías que dársela de nuevo: es la energía de enlace). Se puede escribir también como W = ½ Σ qi·Vi, con Vi el potencial que crean en la carga i todas las demás; el ½ evita contar cada pareja dos veces.

```python
def energia(cargas3d):
    total = 0.0
    for i, (qi, pi) in enumerate(cargas3d):
        for qj, pj in cargas3d[i + 1:]:
            total += K * qi * qj / math.dist(pi, pj)
    return total

lado = 0.1
triangulo = [(1e-6, (0, 0, 0)), (1e-6, (lado, 0, 0)), (1e-6, (lado / 2, lado * math.sqrt(3) / 2, 0))]
print(round(energia(triangulo), 4), "J")  # => 0.2696 J
```

En un conductor la carga se reparte en una superficie y la suma se convierte en una integral, W = ½∫V·dq, pero como todo el conductor está a un solo potencial, sale fuera: **W = ½·Q·V**. Para un condensador, con Q = C·V, es el ½CV² de *Circuitos* (capítulo 13 de *Circuitos*): el ½ es el mismo de aquí, porque la primera carga que llevas a las placas no encuentra tensión y la última encuentra la tensión final.

## La energía está en el campo

Hay otra forma de contar la misma energía que cambia la manera de pensar en ella. Se puede demostrar, con la ley de Gauss y algo de cálculo vectorial, que el trabajo de reunir cualquier distribución de cargas es igual a la integral, en todo el espacio, de una **densidad de energía** del campo:

```text
w = ½ · ε0 · E²      (J/m³)       W = ∫ w dV
```

Las dos cuentas dan siempre el mismo número. La diferencia es dónde ponen la energía: la primera, en las cargas; la segunda, repartida por el espacio, allí donde hay campo. En electrostática no hay forma de distinguirlas, pero cuando las cargas se mueven, la segunda es la correcta: una onda de radio lleva energía por un espacio donde no hay ninguna carga (capítulo 20), y la energía de un cable viaja por el campo de alrededor del cobre (capítulo 18).

Para una esfera conductora de radio R con carga Q, el campo es kQ/r² fuera y nulo dentro. Integrando la densidad de energía en capas esféricas de área 4πr² y grosor dr, desde R hasta un radio grande:

```python
def energia_en_el_campo(Q, R, r_max, n):
    """Integral de ½ε0E² fuera de una esfera de radio R, hasta r_max, en capas logarítmicas."""
    total = 0.0
    paso = (r_max / R) ** (1 / n)
    r = R
    for _ in range(n):
        r2 = r * paso
        rm = math.sqrt(r * r2)                     # radio medio de la capa (geométrico)
        e = K * Q / rm**2
        total += 0.5 * EPS0 * e * e * 4 * math.pi * rm * rm * (r2 - r)
        r = r2
    return total

Q, R = 1e-9, 0.05
V = K * Q / R
print(round(0.5 * Q * V * 1e9, 2), "nJ")  # => 89.88 nJ
for r_max in (2 * R, 10 * R, 1000 * R):
    print(r_max, round(energia_en_el_campo(Q, R, r_max, 2000) / (0.5 * Q * V), 4))
```

```text
0.1 0.5
0.5 0.9
50.0 0.999
```

La mitad de la energía está en la capa entre R y 2R; el 90 %, dentro de 10R. La fracción que queda más allá de un radio r es exactamente R/r, y la suma hasta el infinito da ½QV. La energía de una carga está **cerca** de ella, que es otra forma de ver por qué las fórmulas de carga puntual funcionan bien lejos.

Y una advertencia sobre los límites del modelo: si encoges la esfera, R → 0, la energía kQ²/(2R) crece sin límite. Una carga puntual de verdad tendría energía infinita. Si se pregunta qué radio debería tener un electrón para que la energía de su campo fuera su energía en reposo, mc², sale el **radio clásico del electrón**:

```python
M_E = 9.1093837139e-31       # kg, CODATA 2022
C0 = 299_792_458.0           # m/s, exacta
print(f"{K * E_CHARGE**2 / (M_E * C0**2):.4e} m")  # => 2.8179e-15 m
```

Unos 3·10⁻¹⁵ m, el tamaño de un núcleo atómico. A esa escala la electrostática clásica deja de ser la teoría correcta y hace falta la electrodinámica cuántica; para cualquier cosa que haga un circuito, faltan muchos órdenes de magnitud para llegar ahí.

## Qué es la tensión de *Circuitos*

Con todo lo anterior, la «tensión» entre dos nudos de un circuito es la **diferencia de potencial** entre ellos, y la **ley de mallas** de Kirchhoff (capítulo 7 de *Circuitos*) es ∮**E**·d**l** = 0 recorrido por la malla: sumas las caídas de potencial de cada componente y vuelves al punto de partida con el mismo potencial con el que saliste. Cada componente pone su parte:

- En un **cable**, casi nada: el cobre es casi un conductor perfecto y apenas hay campo dentro.
- En una **resistencia**, el campo de dentro empuja a los electrones contra los choques con la red cristalina; la integral de ese campo a lo largo de la resistencia es su caída de tensión, I·R (la versión local, **J** = σ**E**, es la del capítulo 11).
- En una **pila**, ocurre lo contrario: dentro, una fuerza que no es eléctrica (la química de los electrodos) empuja a las cargas **contra** el campo, del polo negativo al positivo, y así mantiene la separación de carga. Esa fuerza no electrostática por unidad de carga, integrada por dentro de la pila, es la **fuerza electromotriz**. La de una dinamo es magnética; la de una célula solar, la de los fotones que separan pares electrón-hueco.

¿Cuándo deja de valer? Cuando ∮**E**·d**l** ya no es cero, que según la ley de Faraday (capítulo 16) ocurre siempre que cambia el flujo magnético que atraviesa el camino. Entonces el campo deja de ser conservativo, el potencial deja de estar bien definido, y la «tensión entre dos puntos» depende de por dónde pasen los cables del voltímetro: dos voltímetros conectados a los mismos dos puntos, con sus cables por lados distintos de un flujo que cambia, marcan cosas distintas, y los dos tienen razón. La teoría de circuitos lo arregla metiendo ese efecto en un componente, la **bobina**, y suponiendo que fuera de ellas no hay flujo que cambie. Es la aproximación **cuasiestática**: funciona mientras el circuito sea pequeño frente a la longitud de onda (capítulo 1) y los flujos magnéticos estén donde se dice que están. Cuando el bucle que forman una pista y su retorno encierra el flujo de un convertidor conmutado cercano, el osciloscopio enseña una «tensión» que depende de cómo pongas la sonda (capítulo 9 de *Diseño de placas*), y es exactamente esto.

## Con el ordenador

La práctica de la mesa usa una hoja conductora con dos electrodos. Para calcular lo que vas a medir hace falta el potencial de un electrodo en un **plano**: es el de un hilo infinito perpendicular a la hoja, porque cada punto de la hoja es una rodaja de ese problema en tres dimensiones. Integrando el campo λ/(2πε0ρ) del capítulo 5 desde un radio de referencia hasta ρ sale un logaritmo:

```text
V(ρ) = −λ / (2π·ε0) · ln ρ + constante
```

Por qué una hoja por la que circula corriente obedece la misma ecuación que el vacío alrededor de unas cargas es la historia del capítulo 11 (una corriente estacionaria en un material uniforme no acumula carga, y el potencial cumple la misma ecuación de Laplace que en un hueco sin cargas, capítulo 9); aquí basta con aceptarlo. Dos electrodos circulares de radio a, con sus centros a una distancia s, se comportan como dos hilos de signo contrario colocados un poco más adentro, a ±c con c = √((s/2)² − a²): con esa colocación, los dos círculos son equipotenciales exactas.

```python
S, A_E, V0 = 0.08, 0.005, 5.0        # centros a 8 cm, electrodos de 1 cm de diámetro, 5 V
C_HILO = math.sqrt((S / 2) ** 2 - A_E**2)

def fraccion_infinita(x, y):
    """Potencial dividido por V0 en una hoja infinita: el electrodo a V0 está en x = -S/2."""
    u = lambda px, py: math.log(math.hypot(px - C_HILO, py) / math.hypot(px + C_HILO, py))
    return 0.5 + 0.5 * u(x, y) / u(-S / 2 + A_E, 0.0)

print(round(fraccion_infinita(-S / 2 + A_E, 0) * V0, 3))  # => 5.0
print(round(fraccion_infinita(0.0, 0.03) * V0, 3))  # => 2.5
puntos = (-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03, 0.06)
print([round(fraccion_infinita(x, 0) * V0, 3) for x in puntos])  # => [4.282, 3.502, 2.965, 2.5, 2.035, 1.498, 0.718, 1.064]
```

La hoja de verdad es una A4, no un plano infinito, y la corriente no puede salir por sus bordes. Un borde así se comporta como un espejo para la corriente: se cumple la condición de que el campo no tenga componente perpendicular al borde si se añade, al otro lado, una imagen del electrodo **del mismo signo**. Con cuatro bordes, las imágenes se repiten en una red infinita, que se corta cuando dejan de cambiar las cifras (cortando de forma simétrica, porque la suma de los logaritmos de muchos hilos lejanos depende del orden en que se sumen; el capítulo 9 explica el método de las imágenes con conductores):

```python
ANCHO, ALTO = 0.297, 0.21           # A4 apaisada, electrodos en el centro

def imagenes(p0, lado, m):
    return [p0 + 2 * k * lado for k in range(-m, m + 1)] + \
           [-p0 + (2 * k + 1) * lado for k in range(-m, m)]

def u_hoja(x, y, m=10):
    total = 0.0
    for signo, x0 in ((1, -C_HILO), (-1, C_HILO)):
        for xi in imagenes(x0, ANCHO, m):
            for yi in imagenes(0.0, ALTO, m):
                total -= signo * math.log(math.hypot(x - xi, y - yi))
    return total

def fraccion_a4(x, y):
    return 0.5 + 0.5 * u_hoja(x, y) / u_hoja(-S / 2 + A_E, 0.0)

print([round(fraccion_a4(x, 0) * V0, 3) for x in puntos])  # => [4.307, 3.531, 2.982, 2.5, 2.018, 1.469, 0.693, 0.881]
print(round(fraccion_a4(-0.02, 0.05) * V0, 3), round(fraccion_infinita(-0.02, 0.05) * V0, 3))  # => 2.919 2.835
```

Entre los electrodos, la hoja finita y la infinita difieren en menos de 0,03 V: los bordes están lejos. Detrás de un electrodo (x = 6 cm) o lejos del eje, la diferencia llega a 0,2 V, porque allí la corriente se ve obligada a doblar para no salirse de la hoja. Esa es la tabla de valores esperados de la práctica.

![Vista de la hoja A4 apaisada, de 29,7 por 21 cm, con dos electrodos circulares de 1 cm de diámetro separados 8 cm en el centro: el de la izquierda a 5 V y el de la derecha a 0 V. Curvas de nivel calculadas cada 0,5 V: las de 4,5 y 4 V son óvalos pequeños alrededor del electrodo de 5 V, y las de 0,5 y 1 V, alrededor del de 0 V; las de 3,5 y 1,5 V son lazos grandes que llegan a los bordes laterales; las de 3 y 2 V van de arriba abajo de la hoja, curvadas hacia los electrodos, y la de 2,5 V es la recta vertical que pasa por el centro. Las equipotenciales llegan perpendiculares a los bordes. Puntos amarillos sobre el eje que une los electrodos, cada centímetro de −3 a 3 cm, y uno a 6 cm, son los puntos de medida de la práctica.](figures/07-sheet-equipotentials.svg "Equipotenciales esperadas en la hoja conductora A4, calculadas con las imágenes de los bordes")

## En la mesa

En el capítulo 3 mediste el mapa de potencial de una tira de grafito con dos electrodos rectos, donde el potencial cae en línea recta. Ahora vas a repetirlo con dos electrodos pequeños, donde el patrón es el de dos hilos con signo contrario (sección anterior), y a dibujar sus equipotenciales con el multímetro. Funciona porque la hoja cumple la misma ecuación que el campo electrostático.

Material:

- Una hoja conductora de tamaño A4: lo mejor es **papel conductor** de carbono, el que venden las tiendas de material de laboratorio para esta práctica; sirve también una hoja de **espuma conductora negra** (la de los envíos de circuitos integrados) o una cartulina **sombreada a fondo con un lápiz 8B**, como la del capítulo 3, aunque ahí la resistencia no será uniforme y los valores se desviarán más.
- **Electrodos**: dos círculos de 1 cm de diámetro de **cinta de cobre con adhesivo conductor** (la de adhesivo normal no hace contacto, y es la avería de abajo), o pintura de plata, apretados con un peso.
- Una fuente de **5 V**: un cargador USB con un cable cortado (cables rojo y negro) o tres pilas AA (4,5 V; entonces todo escala por 0,9). El multímetro en tensión continua, una regla y un lápiz.

Pega los dos círculos a 8 cm entre centros, en el centro de la hoja, y conéctalos a 5 V (el izquierdo) y a 0 V. Antes, mide la resistencia entre los electrodos con la fuente desconectada: si pasa de 1 MΩ, el propio voltímetro (10 MΩ de entrada, capítulo 5 de *Circuitos*) cargará la hoja y los valores saldrán algo bajos; el error es del orden del cociente entre las dos resistencias. Con la punta negra en el electrodo de 0 V, mide con la roja sobre el eje que los une los puntos de la tabla (cada centímetro de −3 a 3 cm desde el centro, y a 6 cm, detrás del de 0 V). Mide también sobre el cobre de cada electrodo y en el papel, a 1 mm de su borde. Después, busca con la punta roja los puntos de 1, 2, 3 y 4 V a lo largo de rectas perpendiculares al eje, márcalos y únelos: tendrías que reproducir la figura anterior. La tabla de valores esperados, sacada del cálculo de la sección anterior (no es una medida):

| Posición sobre el eje | −3 cm | −2 cm | −1 cm | 0 | 1 cm | 2 cm | 3 cm | 6 cm |
|---|---|---|---|---|---|---|---|---|
| V esperado (hoja A4) | 4,31 V | 3,53 V | 2,98 V | 2,50 V | 2,02 V | 1,47 V | 0,69 V | 0,88 V |

Margen razonable: unos ±0,1 V por la colocación de la punta (el potencial cambia 0,5 V por centímetro cerca del centro y mucho más junto a los electrodos), y más si la hoja no es uniforme; la línea de 2,5 V tiene que salir recta y en el centro, porque la simetría no depende de lo uniforme que sea la hoja si lo es igual a los dos lados. Si una de las dos mitades sale desplazada, la hoja tiene más resistencia por un lado.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué detrás del electrodo de 0 V no se miden 0 V?</summary>

Porque detrás del electrodo de 0 V no hay nada que fije el potencial a cero: el electrodo es solo un círculo de 1 cm, y la corriente que llega a él lo hace también por detrás, rodeándolo. El punto a 6 cm está a 2 cm del centro del electrodo, por el lado de fuera, y su potencial es un promedio de lo que le rodea. En la hoja infinita, muy lejos, el potencial tendería a 2,5 V (el de la mediatriz), no a 0. En la A4, el borde cercano cambia el valor: 0,88 V frente a 1,06 V.
</details>

## Avería

Montas la etapa 2 con cinta de cobre de adhesivo normal, sin apretarla. Con la punta roja sobre el cobre del electrodo izquierdo, el multímetro marca 5,00 V. Pero en la hoja, justo al lado de la cinta, solo 4,0 V, y todos los valores de la tabla salen más bajos: 2,0 V en el centro y 3,45 V a −3 cm. La línea de 2,5 V no está en el centro, sino desplazada hacia el electrodo izquierdo.

<details class="ej" markdown="1">
<summary>¿Dónde se pierde el voltio que falta?</summary>

En el **contacto** entre la cinta y la hoja. El adhesivo de la cinta es aislante, así que la corriente solo entra por los bordes y por los puntos donde el cobre toca el papel, a través de una resistencia de contacto Rc en serie con la hoja. Las dos resistencias forman un divisor (capítulo 8 de *Circuitos*): el multímetro ve 5 V en el cobre, pero la hoja solo recibe la parte que le toca. Que todos los valores estén multiplicados por el mismo factor lo confirma:

```python
factor = 4.0 / 5.0
print([round(factor * fraccion_a4(x, 0) * V0, 2) for x in (-0.03, 0.0)])  # => [3.45, 2.0]
rc_sobre_rhoja = 1 / factor - 1
print(rc_sobre_rhoja)  # => 0.25
```

Un factor de 0,8 en toda la hoja es una resistencia de contacto de un cuarto de la de la hoja. Lo diagnostica la medida que hiciste al principio: en el cobre, 5,00 V; en el papel, a 1 mm del cobre, 4,0 V. Un salto de tensión en un milímetro, donde no hay casi resistencia de hoja, es un contacto. La solución es cinta de adhesivo conductor, pintura de plata o un peso encima. Lo de que la línea de 2,5 V se desplace es la otra pista: el electrodo de 0 V sigue bien conectado y la hoja ya no es simétrica.

En una placa, este diagnóstico es el de cualquier conexión dudosa: medir la tensión a los dos lados del contacto (la pata del componente y el pad, el terminal y el cable). Si cae tensión donde solo hay un milímetro de metal, ese milímetro es la avería.
</details>

## Resumen

- En electrostática, el trabajo del campo entre dos puntos **no depende del camino**: ∮ **E**·d**l** = 0, o ∇ × **E** = 0. El campo es conservativo.
- Por eso existe el **potencial**: V(B) − V(A) = −∫ **E**·d**l**. Carga puntual: V = kq/r. Se suma como un número.
- **E = −∇V**: el campo apunta hacia donde el potencial baja más deprisa. Las **equipotenciales** cortan las líneas de campo en ángulo recto; un conductor en equilibrio es una equipotencial.
- **Dipolo**: V = kp·cos θ/r², con el plano perpendicular a 0 V.
- **Energía de un sistema de cargas**: Σ kqiqj/rij; en un conductor, ½QV; en un condensador, ½CV².
- **La energía está en el campo**: w = ½ε0E². Para una esfera, la fracción que hay más allá de r es R/r. Una carga puntual tendría energía infinita: el modelo clásico se acaba en el radio clásico del electrón, 2,8·10⁻¹⁵ m.
- La **tensión** de un circuito es una diferencia de potencial y la **ley de mallas** es ∮ **E**·d**l** = 0. Deja de valer cuando cambia un flujo magnético (capítulo 16): entonces la tensión depende del camino, y la teoría de circuitos lo esconde en las bobinas.
- En una hoja conductora, el potencial cumple la misma ecuación que en el vacío: dos electrodos dan el patrón de dos hilos con logaritmos, y los bordes se tratan con imágenes del mismo signo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un punto, el potencial es cero. ¿Tiene que ser cero también el campo? Y si en una región el campo es cero, ¿qué le pasa al potencial?</summary>

No: el campo depende de cómo **cambia** el potencial, no de su valor. En el centro de un dipolo, V = 0 (el plano perpendicular entero está a 0 V), pero el campo es intenso, de la positiva a la negativa: el potencial pasa por cero con mucha pendiente. Y como el cero de potencial lo elige uno, un mismo punto puede estar a 0 V o a 1000 V según la referencia, sin que cambie nada físico.

Al revés, si el campo es cero en toda una región, el potencial no cambia en ella: es **constante**, no necesariamente cero. Es lo que pasa dentro de un conductor en equilibrio o en el hueco de una jaula de Faraday (capítulo 6): todo el interior está al potencial de la jaula, sea el que sea. Un pájaro en un cable de alta tensión está a cientos de kilovoltios y no le pasa nada, porque todo su cuerpo está al mismo potencial y no hay campo que mueva cargas por él.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula el potencial en el centro de un cuadrado de 2 cm de lado con +1 nC en cada vértice, y la energía necesaria para reunir esas cuatro cargas. ¿Cuánto trabajo cuesta traer una quinta carga de +1 nC desde el infinito hasta el centro?</summary>

Las cuatro cargas están a la misma distancia del centro, a/√2, así que el potencial es 4·kq/(a/√2). El trabajo para traer la quinta carga es q·V, y la energía de las cuatro, la suma de sus seis parejas (cuatro lados y dos diagonales):

```python
a, q = 0.02, 1e-9
cuatro = [(q, (0, 0, 0)), (q, (a, 0, 0)), (q, (a, a, 0)), (q, (0, a, 0))]
v_centro = sum(K * q / math.dist(p, (a / 2, a / 2, 0)) for _, p in cuatro)
print(round(v_centro, 1), "V")  # => 2542.1 V
print(round(energia(cuatro) * 1e6, 3), "µJ")  # => 2.433 µJ
print(round(q * v_centro * 1e6, 3), "µJ")  # => 2.542 µJ
print(round((energia(cuatro + [(q, (a / 2, a / 2, 0))]) - energia(cuatro)) * 1e6, 3))  # => 2.542
```

La última línea lo comprueba de la otra manera: la energía de las cinco cargas menos la de las cuatro es exactamente el trabajo de traer la quinta. Observa que el centro **no** es un punto de equilibrio estable para la quinta carga, aunque las fuerzas se cancelen allí: en el plano del cuadrado se ve empujada hacia el centro, pero en la perpendicular la empujan hacia fuera. Ninguna configuración de cargas quietas puede atrapar a otra de forma estable (es el teorema de Earnshaw, que sale de que el potencial no tiene mínimos en el vacío, capítulo 9).
</details>

<details class="ej" markdown="1">
<summary>3. Mides con el osciloscopio la tensión entre la masa y la salida de un regulador conmutado, y ves picos de 300 mV en cada flanco. Cambias el cable de masa largo de la sonda por el muelle corto que viene en su bolsa, apoyado junto al condensador de salida, y los picos bajan a 40 mV. ¿Cuál de las dos medidas es «la tensión de verdad»?</summary>

Ninguna de las dos es «la» tensión, porque a esas velocidades la tensión entre dos puntos depende del camino. Los flancos del conmutador hacen cambiar muy deprisa la corriente y, con ella, el flujo magnético alrededor de la placa. El cable de masa largo forma con la punta de la sonda un bucle de varios centímetros cuadrados, y la integral de **E** a lo largo de ese bucle ya no es cero: lo que lees es la diferencia de potencial más la fuerza electromotriz inducida en el bucle (capítulo 16). El muelle reduce el bucle a unos milímetros cuadrados, y con él el flujo que lo atraviesa: los 40 mV se parecen mucho más a lo que ve un chip conectado justo en ese condensador, que también tiene un bucle pequeño.

Por eso se mide así (capítulo 9 de *Diseño de placas*), y por eso la pregunta útil no es cuál es la tensión, sino cuál es la tensión **que ve el circuito que te importa**, entre sus patillas y por su camino. En los circuitos lentos, donde los flujos que cambian son despreciables, todas las medidas coinciden y se puede hablar de «la» tensión sin apellido.
</details>
