# Vectores, coordenadas, derivadas e integrales

En *Circuitos* cada magnitud era un número: la tensión entre dos nudos, la corriente de una rama. Un campo es otra cosa: es un valor **en cada punto del espacio**, y casi siempre con una dirección. El campo eléctrico junto a un cable no es «3 V/m», sino «3 V/m apuntando hacia fuera del cable, aquí; 1,5 V/m, el doble de lejos». Para hablar de eso con precisión hacen falta cuatro herramientas: los **vectores** (para la dirección), las **coordenadas** (para decir dónde), las **derivadas** (para medir lo deprisa que cambia algo) y las **integrales** (para sumar lo que pasa en muchos sitios a la vez).

Este capítulo las construye desde cero, sin suponer que has estudiado cálculo: cada idea empieza por el problema que resuelve, se calcula con números en Python troceándolo en pedazos pequeños y solo al final se escribe con su notación. Al terminar sabrás operar con vectores, cambiar de coordenadas, derivar e integrar, y calcular las tres integrales de todo el libro: la de línea (el trabajo y la tensión), la de superficie (el flujo) y la de volumen (la carga total). El capítulo 3 las usa para definir el gradiente, la divergencia y el rotacional.

## Escalares y vectores

Una magnitud que se describe con un solo número es un **escalar**: la temperatura de una habitación, la carga de un condensador, el potencial de un punto. Una que necesita también una dirección es un **vector**: una velocidad, una fuerza, un campo eléctrico. En este libro los vectores van en negrita (**E**, **F**, **v**) y su tamaño, el **módulo**, sin negrita (E, F, v).

En el espacio, un vector se describe con sus tres **componentes** a lo largo de los ejes x, y, z: **v** = (vx, vy, vz), o con los **vectores unitarios** de los ejes, flechas de tamaño 1, **x̂**, **ŷ** y **ẑ** (el acento circunflejo marca siempre un unitario):

**v** = vx·**x̂** + vy·**ŷ** + vz·**ẑ**

El módulo sale de Pitágoras: v = √(vx² + vy² + vz²). Dividir un vector entre su módulo da un vector unitario que solo dice «hacia dónde». Sumar vectores es sumar componente a componente (así se suman las fuerzas de dos cargas sobre una tercera: la **superposición** del capítulo 5), y multiplicar por un número es multiplicar cada componente.

La posición de un punto también es un vector, **r** = (x, y, z), la flecha del origen al punto. Si una carga (la *fuente*) está en **r′** y quieres su campo en **r**, la distancia y la dirección que importan son las de **R** = **r** − **r′**, de la fuente al punto.

En Python, un vector es una tupla de tres números y cada operación, una función de una línea:

```python
import math


def suma(a, b):
    return tuple(x + y for x, y in zip(a, b))


def resta(a, b):
    return tuple(x - y for x, y in zip(a, b))


def escala(k, a):
    return tuple(k * x for x in a)


def modulo(a):
    return math.sqrt(sum(x * x for x in a))


def unitario(a):
    return escala(1 / modulo(a), a)


carga = (1.0, 2.0, 0.0)       # posición de la fuente, r'
donde = (4.0, 6.0, 12.0)      # dónde quiero el campo, r
R = resta(donde, carga)
print(R, modulo(R))  # => (3.0, 4.0, 12.0) 13.0
print([round(c, 12) for c in unitario((3.0, 0.0, 4.0))])  # => [0.6, 0.0, 0.8]
```

Las fórmulas de Coulomb (capítulo 5) y de Biot-Savart (capítulo 12) se escriben con **R** y su unitario **R̂** = **R**/R. (El redondeo esconde que 3/5 no es exacto en coma flotante: sin él saldría `0.6000000000000001`.)

## El producto escalar

Hay dos formas de multiplicar vectores, y cada una responde a una pregunta. La primera: **¿cuánto de un vector va en la dirección del otro?** Si empujas un carro con una fuerza inclinada, solo trabaja la parte que va en la dirección del movimiento. El **producto escalar** mide eso:

**a**·**b** = ax·bx + ay·by + az·bz = a·b·cos α

donde α es el ángulo entre los dos. El resultado es un número (un escalar, de ahí el nombre): el módulo de uno por la **proyección** del otro sobre él. Con vectores paralelos es a·b; con vectores **perpendiculares**, **cero**, por grandes que sean; con sentidos opuestos, negativo.

Multiplicar escalarmente por un unitario **û** da la **componente** en esa dirección: **v**·**x̂** = vx. Con eso se pregunta «¿cuánto campo atraviesa esta superficie?» (el flujo) o «¿cuánto va a lo largo de este camino?» (la tensión, capítulo 7).

```python
def punto(a, b):
    return sum(x * y for x, y in zip(a, b))


fuerza = (10 * math.cos(math.radians(60)), -10 * math.sin(math.radians(60)), 0.0)  # 10 N a 60°
desplazamiento = (2.0, 0.0, 0.0)                                                    # 2 m en x
print(round(punto(fuerza, desplazamiento), 9))  # => 10.0
print(punto((0.0, 3.0, 0.0), (5.0, 0.0, 0.0)))  # => 0.0
```

Una fuerza de 10 N a 60° de la horizontal, a lo largo de 2 m, hace 10 J y no 20: solo cuenta la mitad que va en la dirección del movimiento (cos 60° = 0,5).

## El producto vectorial

La segunda pregunta: **¿cuánto «giro» hay entre dos vectores, y alrededor de qué eje?** Con una llave, el efecto depende de su longitud (**r**), de la fuerza (**F**) y de lo perpendiculares que sean: empujando a lo largo de la llave no gira nada. El resultado tiene dirección propia, la del eje de giro. El **producto vectorial** lo mide:

**a** × **b** = (ay·bz − az·by, az·bx − ax·bz, ax·by − ay·bx)

Más que las componentes (el código las tiene), importan sus propiedades:

- El resultado es un vector **perpendicular a los dos**. Su sentido lo da la **regla de la mano derecha**: los dedos van de **a** hacia **b** por el camino corto y el pulgar apunta a **a** × **b**. Así, **x̂** × **ŷ** = **ẑ**.
- Su módulo es a·b·sen α: máximo con vectores perpendiculares, cero con vectores paralelos. Geométricamente, es el **área del paralelogramo** que forman los dos.
- **No es conmutativo**: **b** × **a** = −(**a** × **b**). El orden importa, y equivocarse de orden cambia el signo del resultado (el error más típico en magnetismo).

![Dos diagramas, uno encima de otro. Arriba, el producto escalar en el plano: dos flechas que salen del mismo punto, a horizontal y b inclinada un ángulo α; una línea discontinua baja desde la punta de b hasta a, y el tramo de a que queda hasta el pie, resaltado, es la proyección de b sobre a, de longitud b·cos α; a·b es a por esa proyección. Abajo, el producto vectorial en perspectiva: a y b en un plano horizontal, el paralelogramo que forman sombreado, y una flecha vertical, perpendicular a los dos, que es a × b, con módulo igual al área del paralelogramo, a·b·sen α. Una flecha curva de a hacia b indica el giro de la regla de la mano derecha.](figures/02-vector-products.svg "El producto escalar proyecta un vector sobre otro; el vectorial da un vector perpendicular a los dos, tan largo como el área del paralelogramo")

Aparece cada vez que hay magnetismo: la fuerza sobre una carga en movimiento es q·**v** × **B** (capítulo 12), el par de un motor es **r** × **F** y el campo de un trozo de cable se calcula con d**l** × **R̂**. Un electrón a un millón de metros por segundo a lo largo de x, en 1 mT a lo largo de z:

```python
E_CHARGE = 1.602176634e-19   # C, exacta desde 2019


def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


print(cruz((1, 0, 0), (0, 1, 0)), cruz((0, 1, 0), (1, 0, 0)))  # => (0, 0, 1) (0, 0, -1)
v = (1e6, 0.0, 0.0)          # m/s
B = (0.0, 0.0, 1e-3)         # T
F = escala(-E_CHARGE, cruz(v, B))      # la carga del electrón es −e
print([f"{c:.4g}" for c in F])  # => ['-0', '1.602e-16', '-0']
print(punto(F, v), punto(F, B))  # => 0.0 0.0
```

La fuerza apunta a +y (la carga negativa da la vuelta a **x̂** × **ẑ** = −**ŷ**) y es perpendicular a la velocidad y al campo: sus productos escalares son cero. Una fuerza siempre perpendicular a la velocidad solo cambia su dirección: el electrón gira en círculos (capítulo 12). El `-0` es el cero con signo de la coma flotante.

## Coordenadas cilíndricas y esféricas

Las **coordenadas cartesianas** (x, y, z) sirven para todo, pero no siempre son cómodas. El campo de un cable recto solo depende de la distancia al cable, y el de una carga, de la distancia a la carga; en cartesianas, esa sencillez se esconde detrás de raíces como √(x² + y²). Conviene usar coordenadas con la simetría del problema.

Las **cilíndricas** (ρ, φ, z) dan la distancia al eje z, ρ, el ángulo φ de la proyección en el plano xy medido desde el eje x (el **azimut**) y la altura z. Son las del cable, el coaxial y el solenoide:

x = ρ·cos φ,  y = ρ·sen φ,  z = z

Las **esféricas** (r, θ, φ) dan la distancia al origen r, el ángulo θ con el **eje z** (0 en el «polo norte», π/2 en el «ecuador», π en el «sur») y el mismo azimut φ. Son las de la carga puntual, el dipolo y las antenas:

x = r·sen θ·cos φ,  y = r·sen θ·sen φ,  z = r·cos θ

φ es el mismo ángulo en las dos. Ojo con ρ: aquí es una distancia, y más abajo y en el capítulo 5, también la densidad de carga; el contexto las distingue.

![Dos dibujos en perspectiva, uno encima de otro, con los ejes x, y, z. Arriba, coordenadas cilíndricas: un punto P sobre la superficie de un cilindro de eje z; ρ es la distancia horizontal del eje al punto, φ el ángulo en el plano xy desde el eje x hasta la proyección del punto, y z su altura. En P salen tres flechas perpendiculares: ρ̂ hacia fuera del eje, φ̂ tangente a la circunferencia y ẑ hacia arriba. Abajo, coordenadas esféricas: un punto P a distancia r del origen; θ es el ángulo desde el eje z hasta la recta que une el origen con P y φ el ángulo en el plano xy de su proyección. En P salen r̂ hacia fuera del origen, θ̂ hacia el sur a lo largo del meridiano y φ̂ tangente al paralelo.](figures/02-cylindrical-spherical.svg "Coordenadas cilíndricas y esféricas, con sus vectores unitarios en el punto P: cambian de dirección de un punto a otro")

```python
def a_cilindricas(p):
    x, y, z = p
    return math.hypot(x, y), math.atan2(y, x), z


def a_esfericas(p):
    x, y, z = p
    r = modulo(p)
    return r, math.acos(z / r), math.atan2(y, x)


p = (1.0, 1.0, math.sqrt(2.0))
rho, phi, z = a_cilindricas(p)
print(round(rho, 6), round(math.degrees(phi), 6), round(z, 6))  # => 1.414214 45.0 1.414214
r, theta, phi = a_esfericas(p)
print(round(r, 6), round(math.degrees(theta), 6), round(math.degrees(phi), 6))  # => 2.0 45.0 45.0
```

`math.atan2(y, x)` da el ángulo correcto en los cuatro cuadrantes (`atan(y / x)` confundiría el punto (−1, −1) con el (1, 1)).

Lo nuevo de estas coordenadas son sus **vectores unitarios**. **x̂** apunta igual en todas partes; **ρ̂** apunta «hacia fuera del eje» y **φ̂** «alrededor del eje», que es una dirección distinta en cada punto: en (1, 0, 0), **ρ̂** = **x̂**; en (0, 1, 0), **ρ̂** = **ŷ**. En esféricas, **r̂** apunta hacia fuera del origen, **θ̂** hacia el «sur» por el meridiano y **φ̂** hacia el «este» por el paralelo. En cada punto, los tres son perpendiculares entre sí y forman un trío «a derechas», como los cartesianos:

```python
def unitarios_esfericos(theta, phi):
    st, ct, sp, cp = math.sin(theta), math.cos(theta), math.sin(phi), math.cos(phi)
    return (st * cp, st * sp, ct), (ct * cp, ct * sp, -st), (-sp, cp, 0.0)


r_u, theta_u, phi_u = unitarios_esfericos(math.radians(30), math.radians(200))
print(round(punto(r_u, theta_u), 12) + 0.0, [round(c - d, 12) + 0.0 for c, d in zip(cruz(r_u, theta_u), phi_u)])  # => 0.0 [0.0, 0.0, 0.0]
```

(El `+ 0.0` convierte los posibles `-0.0` en `0.0`.) Con ellos, los campos con simetría se escriben en una línea: el de una carga puntual es E(r)·**r̂**; el campo magnético de un cable recto, B(ρ)·**φ̂**, en círculos alrededor del cable (capítulo 2 de *Máquinas eléctricas y accionamientos*). Para sumarlos con otros campos se pasan a cartesianas: cada componente, por su unitario en ese punto (el proyecto del capítulo 4 lo hace con el cable).

## La derivada: el ritmo de cambio

La corriente es la carga que pasa por segundo (capítulo 2 de *Circuitos*). Pero ¿y si el ritmo cambia de un instante a otro, como al cargar un condensador? En un segundo el ritmo ya ha cambiado. La salida es medir en un intervalo tan corto que no tenga tiempo de cambiar.

Toma la carga de un condensador de 100 µF que se carga a 5 V a través de 1 kΩ: q(t) = Q·(1 − e^(−t/τ)), con Q = C·V = 0,5 mC y τ = R·C = 0,1 s (capítulo 14 de *Circuitos*). ¿Cuál es la corriente en t = 0,1 s? Mide cuánta carga entra entre 0,1 s y 0,1 s + h, y divide entre h, cada vez con un h más pequeño:

```python
Q, TAU = 0.5e-3, 0.1


def q(t):
    return Q * (1 - math.exp(-t / TAU))


t = 0.1
for h in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6):
    print(f"h = {h:.0e} s   i ≈ {(q(t + h) - q(t)) / h * 1e3:.6f} mA")
print(f"{Q / TAU * math.exp(-t / TAU) * 1e3:.6f}")  # => 1.839397
```

```text
h = 1e-02 s   i ≈ 1.750418 mA
h = 1e-03 s   i ≈ 1.830231 mA
h = 1e-04 s   i ≈ 1.838478 mA
h = 1e-05 s   i ≈ 1.839305 mA
h = 1e-06 s   i ≈ 1.839388 mA
```

Las cuentas se acercan a 1,839397 mA, la corriente **en ese instante**. Ese límite del cociente (q(t + h) − q(t))/h cuando h se hace tan pequeño como se quiera es la **derivada** de q respecto de t:

i = dq/dt

La notación es la receta: un cambio pequeñísimo de q (dq) entre el cambio pequeñísimo de t (dt) que lo produce. En la gráfica, es la **pendiente** de la recta tangente: grande donde la curva sube deprisa, cero donde está plana, negativa donde baja.

![Dos gráficas, una encima de otra, frente al tiempo t de 0 a 0,4 s. Arriba, la carga de un condensador q, una curva que sube deprisa al principio y se aplana al acercarse a 0,5 mC, y la derivada: en el punto t igual a 0,1 s, una recta tangente toca la curva; dos rectas secantes que unen ese punto con otros a la derecha, a h igual a 0,1 s y a 0,05 s, son menos inclinadas y se acercan a la tangente al acortar h. Abajo, la integral de la corriente i(t), una curva que baja desde 5 mA: debajo de ella, entre 0 y 0,1 s, diez rectángulos de anchura Δt cuya altura es el valor de la curva en el centro de cada uno; la suma de sus áreas aproxima la carga que ha entrado.](figures/02-derivative-integral.svg "La derivada es la pendiente de la tangente, a la que se acercan las secantes al acortar h; la integral es el área bajo la curva, a la que se acercan los rectángulos al estrecharlos")

Se puede hacer mejor con el mismo esfuerzo. El cociente «hacia delante» mide la pendiente media entre t y t + h, que no está centrada en t. La **diferencia centrada** (q(t + h) − q(t − h))/(2h) mira a los dos lados, y sus errores se compensan:

```python
exacta = Q / TAU * math.exp(-t / TAU)
for h in (1e-2, 1e-3, 1e-4, 1e-6, 1e-9, 1e-12):
    adelante = (q(t + h) - q(t)) / h
    centrada = (q(t + h) - q(t - h)) / (2 * h)
    print(f"h = {h:.0e}   error adelante {abs(adelante / exacta - 1):.1e}   centrada {abs(centrada / exacta - 1):.1e}")
```

```text
h = 1e-02   error adelante 4.8e-02   centrada 1.7e-03
h = 1e-03   error adelante 5.0e-03   centrada 1.7e-05
h = 1e-04   error adelante 5.0e-04   centrada 1.7e-07
h = 1e-06   error adelante 5.0e-06   centrada 1.9e-11
h = 1e-09   error adelante 1.5e-08   centrada 1.5e-08
h = 1e-12   error adelante 3.3e-06   centrada 3.3e-06
```

Al dividir h entre 10, el error hacia delante baja 10 veces (es proporcional a h) y el de la centrada, 100 (proporcional a h²): por eso los operadores de los capítulos 3 y 4 usan diferencias centradas. Pero h no se puede encoger sin límite: con 10⁻¹² s, q(t + h) y q(t − h) coinciden en casi todas sus cifras y la resta se queda con el ruido de redondeo de la coma flotante (capítulo 3 de *Cómo funciona un ordenador*). Para la diferencia centrada, el mejor h es del orden de 10⁻⁵ veces la escala de tiempo en que cambia la función (aquí τ = 0,1 s, así que h ≈ 10⁻⁶ s).

Para muchas funciones, el límite se calcula de una vez para siempre y queda una fórmula. Estas son las que usa el libro (a y n son constantes):

| Función | Derivada |
|---|---|
| a (una constante) | 0 |
| tⁿ | n·tⁿ⁻¹ |
| e^(a·t) | a·e^(a·t) |
| sen(a·t) | a·cos(a·t) |
| cos(a·t) | −a·sen(a·t) |
| ln t | 1/t |

Y tres reglas para combinarlas: la derivada de una suma es la suma de las derivadas; una constante que multiplica sale fuera; y la **regla de la cadena**: la derivada de f(g(t)) es f′(g(t))·g′(t), la de fuera evaluada en la de dentro, por la de dentro (sen(a·t) es el seno de g(t) = a·t, cuya derivada es a). La fila del seno es la más útil en electrónica. Si un condensador de 1 µF tiene v(t) = 10·sen(ωt) a 1 kHz, su corriente es i = C·dv/dt = C·10·ω·cos(ωt):

```python
C, W = 1e-6, 2 * math.pi * 1000


def derivada(f, t, h=1e-7):
    return (f(t + h) - f(t - h)) / (2 * h)


i_pico = C * derivada(lambda t: 10 * math.sin(W * t), 0.0)
print(round(i_pico * 1e3, 3), round(C * 10 * W * 1e3, 3))  # => 62.832 62.832
print(round(10 / i_pico, 2))  # => 159.15
```

El cociente de picos V/I es 1/(ωC) = 159 Ω a 1 kHz: la reactancia del condensador del capítulo 22 de *Circuitos* no es más que la derivada de un seno.

La **segunda derivada** es la derivada de la derivada: d²f/dt², el ritmo al que cambia el ritmo. Si x(t) es una posición, dx/dt es la velocidad y d²x/dt², la aceleración. Con diferencias, (f(t + h) − 2f(t) + f(t − h))/h²; la verás en el laplaciano (capítulo 3) y en la ecuación de onda (capítulo 20).

## La integral: sumar trocitos

El problema contrario: conoces la corriente y quieres la carga. En un intervalo muy corto la corriente **casi** no cambia: parte el tiempo en trocitos Δt, multiplica en cada uno la corriente por Δt y suma. Cuanto más finos, mejor.

Con el mismo condensador, i(t) = (V/R)·e^(−t/τ) empieza en 5 mA y cae. ¿Cuánta carga entra en los primeros 0,1 s? Toma la corriente en el **centro** de cada trocito (la **regla del punto medio**, más precisa por la misma razón que la diferencia centrada):

```python
def i(t):
    return 5e-3 * math.exp(-t / TAU)


def integral(f, a, b, n=1000):
    """Suma de f en el centro de n trocitos iguales de [a, b], por su anchura."""
    dt = (b - a) / n
    return sum(f(a + (k + 0.5) * dt) for k in range(n)) * dt


for n in (10, 100, 1000):
    print(n, f"{integral(i, 0.0, 0.1, n) * 1e3:.8f} mC")
print(f"{q(0.1) * 1e3:.8f}")  # => 0.31606028
```

```text
10 0.31592863 mC
100 0.31605896 mC
1000 0.31606027 mC
```

La suma se acerca a 0,31606 mC, justo q(0,1) − q(0). Ese límite es la **integral** de i entre 0 y 0,1 s:

q(b) − q(a) = ∫ₐᵇ i(t) dt

La ∫ es una S alargada de «suma», i(t)·dt es cada trocito y los números de abajo y arriba dicen entre qué instantes se suma. En una gráfica, la integral es el **área bajo la curva**; donde la curva va por debajo del eje, el área cuenta negativa (la carga que sale).

Integrar la corriente ha devuelto la carga, y la corriente era la derivada de la carga. Es el **teorema fundamental del cálculo**: integrar deshace lo que hace derivar. Si F es una función cuya derivada es f,

∫ₐᵇ f(t) dt = F(b) − F(a)

y la tabla de derivadas, leída al revés, es una tabla de integrales: la integral de cos(a·t) es sen(a·t)/a; la de tⁿ, tⁿ⁺¹/(n + 1); la de 1/t, ln t. Esa última aparece en el coaxial (capítulo 8): la tensión entre los dos conductores es la integral de un campo que decae como 1/ρ, y por eso su capacidad lleva un logaritmo.

## Integrales de línea

Ahora en el espacio. Mueves una carga de A a B por un camino curvo, a través de un campo que empuja distinto en cada sitio. ¿Cuánto trabajo hace el campo? Parte el camino en trocitos d**l** (flechitas que siguen el camino), calcula en cada uno **F**·d**l** (solo cuenta la parte de la fuerza a lo largo del trocito) y suma. Es la **integral de línea** a lo largo del camino C:

W = ∫_C **F**·d**l**

Con números, el camino es una función **r**(t) que da un punto para cada t entre 0 (A) y 1 (B), una **parametrización**, y cada trocito es la flecha entre dos puntos consecutivos, con el campo en su punto medio:

```python
def integral_linea(campo, camino, n=2000):
    total = 0.0
    a = camino(0.0)
    for k in range(n):
        b = camino((k + 1) / n)
        medio = escala(0.5, suma(a, b))
        total += punto(campo(*medio), resta(b, a))
        a = b
    return total


def recta(p, q):
    return lambda t: suma(p, escala(t, resta(q, p)))


def quebrado(p, esquina, q):
    """De p a la esquina en la primera mitad de t y de la esquina a q en la segunda."""
    return lambda t: recta(p, esquina)(2 * t) if t <= 0.5 else recta(esquina, q)(2 * t - 1)


f1 = lambda x, y, z: (y, x, 0.0)          # un campo que «no gira»
f2 = lambda x, y, z: (-y, x, 0.0)         # un campo que gira alrededor del eje z
A, B, ESQUINA = (0.0, 0.0, 0.0), (1.0, 1.0, 0.0), (1.0, 0.0, 0.0)
for nombre, f in (("f1", f1), ("f2", f2)):
    directo = integral_linea(f, recta(A, B))
    rodeo = integral_linea(f, quebrado(A, ESQUINA, B))
    print(nombre, round(directo, 9) + 0.0, round(rodeo, 9) + 0.0)
```

```text
f1 1.0 1.0
f2 0.0 1.0
```

Con el campo f1, los dos caminos de A a B dan lo mismo. Con f2, no: por la diagonal, el campo es siempre perpendicular al camino y no hace trabajo; por el rodeo, en el tramo vertical empuja a favor.

![Rejilla de flechas del campo f2, que gira en sentido antihorario alrededor del origen, más largas cuanto más lejos del centro. Dos caminos van del punto A, en el origen, al punto B, en (1, 1): el directo, una diagonal azul a lo largo de la cual las flechas son perpendiculares al camino; y el rodeo, en amarillo, que va primero a lo largo del eje x hasta (1, 0) y luego sube en vertical hasta B, donde las flechas apuntan hacia arriba, a favor del camino. Los rótulos dan el resultado de cada integral: directo, 0; rodeo, 1.](figures/02-line-integral-paths.svg "Dos caminos de A a B en el campo que gira: por la diagonal el campo no trabaja; por el rodeo, sí")

Es una de las ideas más importantes del libro. Los campos cuya integral de línea **solo depende de los extremos** se llaman **conservativos**, y para ellos existe una función, el **potencial**, cuya diferencia entre A y B es la integral (para f1, x·y). El campo eléctrico de cargas quietas es conservativo, y por eso existe la «tensión entre dos puntos» de *Circuitos* (capítulo 7). Los que giran, como f2, no lo son: el campo eléctrico que induce un imán en movimiento es de esos, y entonces la tensión depende del camino por el que pongas los cables del voltímetro (capítulo 16).

Si el camino es **cerrado**, la integral se escribe ∮ y se llama **circulación**. La de un campo conservativo es cero en cualquier camino cerrado. Para f2, alrededor de una circunferencia de radio 1:

```python
circulo = lambda t: (math.cos(2 * math.pi * t), math.sin(2 * math.pi * t), 0.0)
print(round(integral_linea(f2, circulo), 5), round(2 * math.pi, 5))  # => 6.28317 6.28319
print(round(integral_linea(f1, circulo), 9) + 0.0)  # => 0.0
```

La de f2 es 2π (el polígono de 2000 lados queda un poco por dentro de la circunferencia y se pierden las dos últimas cifras). La ley de Ampère es esto: la circulación del campo magnético alrededor de un camino cerrado es la corriente que lo atraviesa (capítulo 13; ya la usó el capítulo 2 de *Máquinas*). El capítulo 3 mide cuánto gira un campo en cada punto: el rotacional.

## Elementos de línea, superficie y volumen

En cartesianas, d**l** = (dx, dy, dz), un trocito de plano horizontal tiene área dS = dx·dy y uno de volumen, dV = dx·dy·dz. En cilíndricas y esféricas hay que pensar un poco más, porque **los ángulos no son longitudes**: girar dφ a una distancia ρ del eje recorre un arco ρ·dφ. Moviendo cada coordenada un poco:

- **Cilíndricas**: d**l** = dρ·**ρ̂** + ρ·dφ·**φ̂** + dz·**ẑ**; dV = ρ·dρ·dφ·dz (una cuña de lados dρ, ρ·dφ y dz); en la superficie lateral de un cilindro, dS = ρ·dφ·dz.
- **Esféricas**: d**l** = dr·**r̂** + r·dθ·**θ̂** + r·sen θ·dφ·**φ̂**, con sen θ porque el paralelo que recorre φ tiene radio r·sen θ (pequeño cerca de los polos). En una esfera, dS = r²·sen θ·dθ·dφ; dV = r²·sen θ·dr·dθ·dφ.

Comprobarlo es sumar trocitos y ver si sale lo que ya sabes:

```python
def suma_2d(f, a0, a1, b0, b1, n=400):
    """Suma por el punto medio de f(a, b)·da·db en el rectángulo [a0, a1] × [b0, b1]."""
    da, db = (a1 - a0) / n, (b1 - b0) / n
    return sum(f(a0 + (j + 0.5) * da, b0 + (k + 0.5) * db)
               for j in range(n) for k in range(n)) * da * db


R_ESFERA = 0.5
longitud = integral(lambda phi: R_ESFERA, 0.0, 2 * math.pi)                      # ρ·dφ
area = suma_2d(lambda th, ph: R_ESFERA ** 2 * math.sin(th), 0, math.pi, 0, 2 * math.pi)
volumen = suma_2d(lambda r, th: r ** 2 * math.sin(th) * 2 * math.pi, 0, R_ESFERA, 0, math.pi)
print(round(longitud / (2 * math.pi * R_ESFERA), 9))  # => 1.0
print(round(area / (4 * math.pi * R_ESFERA ** 2), 5))  # => 1.0
print(round(volumen / (4 / 3 * math.pi * R_ESFERA ** 3), 5))  # => 1.0
```

En el volumen, la suma en φ se ha hecho a mano: el integrando no depende de φ, así que sumar en φ es multiplicar por 2π. Sin el sen θ, el «área de la esfera» saldría 2π²r² en lugar de 4πr², un 23 % de más: los trocitos de cerca de los polos contarían como los del ecuador.

Una superficie tiene además **orientación**, que se describe con el **elemento de superficie vectorial** d**S** = **n̂**·dS, con **n̂** la **normal** (el unitario perpendicular a la superficie). En una superficie cerrada, por convenio, **n̂** apunta hacia fuera. En una abierta (la cara de una espira) se ata al sentido en que se recorre su borde con la regla de la mano derecha: si los dedos siguen el borde, el pulgar da **n̂**. De ahí salen muchos signos de las leyes de Faraday y de Ampère.

## Flujo: integrales de superficie

¿Cuánta agua atraviesa una red puesta en un río? De cara a la corriente pasa mucha; de canto, nada. Si el agua va con velocidad **v** y la red, plana, tiene área S y normal **n̂**, el caudal es **v**·**n̂**·S: el producto escalar se queda con la parte de la velocidad que atraviesa la red. Si la superficie es curva o el campo cambia, se trocea la superficie y se suma. Es el **flujo** de **F** a través de S:

Φ = ∫_S **F**·d**S**

Con el campo eléctrico no pasa nada material, pero la cuenta es idéntica y es la protagonista de la ley de Gauss (capítulo 6). Con **B**, el flujo es el Φ de las bobinas, en webers, el de la ley de Faraday.

Un caso que contiene la parte II del libro. El campo de una carga puntual en el origen tiene la forma **r̂**/r² (por una constante que ahora no importa). A través de una esfera de radio R centrada en la carga, campo y normal son radiales, **F**·**n̂** = 1/R², y el área es 4πR²: el flujo es 4π **sea cual sea R**. El campo se debilita como 1/R² y la esfera crece como R². ¿Y a través de un cubo, donde el campo ya no es perpendicular a las caras ni igual en toda ella? Suma las seis caras, cada una con su normal (**x̂**, −**x̂**, **ŷ**…):

```python
def campo_carga(p):
    r = modulo(p)
    return escala(1 / r ** 3, p)        # r̂/r² = r/r³


def flujo_caja(campo, centro, lado, n=200):
    """Flujo hacia fuera a través de las seis caras de un cubo, por el punto medio."""
    h, d = lado / 2, lado / n
    total = 0.0
    for eje in range(3):
        u, w = [k for k in range(3) if k != eje]
        for signo in (1.0, -1.0):
            for j in range(n):
                for k in range(n):
                    p = list(centro)
                    p[eje] += signo * h
                    p[u] += -h + (j + 0.5) * d
                    p[w] += -h + (k + 0.5) * d
                    total += signo * campo(tuple(p))[eje] * d * d
    return total


print(round(flujo_caja(campo_carga, (0.0, 0.0, 0.0), 2.0) / (4 * math.pi), 4))  # => 1.0
print(round(flujo_caja(campo_carga, (0.3, -0.2, 0.1), 1.5) / (4 * math.pi), 4))  # => 1.0
print(round(flujo_caja(campo_carga, (3.0, 0.0, 0.0), 2.0), 4) + 0.0)  # => 0.0
```

El cubo centrado da 4π; uno más pequeño y descentrado que siga encerrando la carga, también; uno que la deja fuera da **cero**: lo que entra por un lado sale por otro. El flujo a través de una superficie cerrada solo depende de si la carga está dentro. Es la **ley de Gauss** (capítulo 6), y funciona porque el campo decae exactamente como 1/r² (ejercicio 1).

## Integrales de volumen

La última suma es la más intuitiva: una nube de carga tiene una densidad ρ (culombios por metro cúbico) que cambia de un punto a otro, y quieres la carga total. Trocea el volumen, multiplica la densidad de cada trocito por su volumen y suma:

Q = ∫_V ρ dV

Toma una esfera de radio R con ρ(r) = ρ0·(1 − r/R): ρ0 en el centro, cero en el borde. Como solo depende de r, se trocea en **capas esféricas** de radio r y grosor dr, de volumen 4πr²·dr. Con la tabla: Q = 4πρ0·∫₀ᴿ (r² − r³/R) dr = 4πρ0·(R³/3 − R³/4) = πρ0R³/3. Con números, en capas; y, para comparar, una esfera de carga uniforme troceada en cubitos cartesianos:

```python
RHO0, R_NUBE = 1e-6, 0.1                                   # 1 µC/m³, 10 cm
exacta = math.pi * RHO0 * R_NUBE ** 3 / 3
capas = integral(lambda r: RHO0 * (1 - r / R_NUBE) * 4 * math.pi * r ** 2, 0.0, R_NUBE, 1000)


def cubitos(densidad, n):
    """Suma de densidad(r)·dV en los n³ cubitos de la caja que envuelve la esfera."""
    d = 2 * R_NUBE / n
    total = 0.0
    for a in range(n):
        for b in range(n):
            for c in range(n):
                r = modulo([-R_NUBE + (k + 0.5) * d for k in (a, b, c)])
                if r < R_NUBE:
                    total += densidad(r) * d ** 3
    return total


print(f"{exacta:.6e}  {capas:.6e}")  # => 1.047198e-09  1.047198e-09
uniforme = lambda r: RHO0
q_uniforme = 4 / 3 * math.pi * RHO0 * R_NUBE ** 3
print([f"{cubitos(uniforme, n) / q_uniforme - 1:+.4f}" for n in (10, 20, 40)])  # => ['+0.0542', '+0.0084', '+0.0012']
```

Las 1000 capas dan seis cifras buenas. Los cubitos, con sus escalones en el borde (un cubito cuenta entero o no cuenta), un 5 % de error con 1000, casi un 1 % con 8000 y una milésima con 64.000. La moraleja vale para todo el libro: **elige las coordenadas que tengan la simetría del problema**, y la integral en tres dimensiones se convierte en una de una dimensión.

## Con el ordenador: el trabajo en el campo de una carga

Ahora con unidades de verdad. Una carga Q = 1 nC en el origen crea un campo **E** = k·Q·**r̂**/r², con k = 1/(4πε0) (capítulo 5). Una carga de prueba q = 1 pC va de A, a 2 cm de Q, a B, a 5 cm, en línea recta o dando un rodeo por el otro lado de Q (quebrado en (−3; 3; 0) cm). Si el campo es conservativo, el trabajo, la integral de línea de q·**E**, tiene que ser el mismo por los dos caminos e igual a lo que da el potencial del capítulo 7, W = q·(V(A) − V(B)) = k·Q·q·(1/rA − 1/rB).

```python
EPS0 = 8.8541878188e-12      # F/m, CODATA 2022
K = 1 / (4 * math.pi * EPS0)
Q_FUENTE, Q_PRUEBA = 1e-9, 1e-12


def e_carga(x, y, z):
    p = (x, y, z)
    return escala(K * Q_FUENTE / modulo(p) ** 3, p)


def fuerza(x, y, z):
    return escala(Q_PRUEBA, e_carga(x, y, z))


A_P, B_P = (0.02, 0.0, 0.0), (0.0, 0.03, 0.04)          # rA = 2 cm, rB = 5 cm
RODEO = (-0.03, 0.03, 0.0)                                # un desvío por el otro lado de Q

w_formula = K * Q_FUENTE * Q_PRUEBA * (1 / 0.02 - 1 / 0.05)
w_recta = integral_linea(fuerza, recta(A_P, B_P), 4000)
w_rodeo = integral_linea(fuerza, quebrado(A_P, RODEO, B_P), 4000)
print(f"{w_formula:.5e} {w_recta:.5e} {w_rodeo:.5e}")  # => 2.69627e-10 2.69627e-10 2.69627e-10


def ida_y_vuelta(t):
    """Camino cerrado: ida por el rodeo, vuelta por la recta."""
    return quebrado(A_P, RODEO, B_P)(2 * t) if t <= 0.5 else recta(B_P, A_P)(2 * t - 1)


circulacion = integral_linea(fuerza, ida_y_vuelta, 8000)
print(abs(circulacion) < 1e-6 * w_formula)  # => True
```

Los dos caminos dan 2,70·10⁻¹⁰ J, como la fórmula, y el camino cerrado, menos de una millonésima de eso. El potencial que esto define, V = k·Q/r, lo construye el capítulo 7.

## Resumen

- Un **vector** tiene módulo y dirección y tres componentes; **R** = **r** − **r′** va de la fuente al punto donde se mide.
- El **producto escalar** **a**·**b** = a·b·cos α mide cuánto de un vector va en la dirección del otro (trabajo, flujo, componente); es cero entre perpendiculares.
- El **producto vectorial** **a** × **b** es perpendicular a los dos (mano derecha), mide a·b·sen α y cambia de signo al cambiar el orden.
- Las coordenadas **cilíndricas** (ρ, φ, z) y **esféricas** (r, θ, φ, con θ desde el eje z) siguen la simetría del cable y de la carga; sus unitarios cambian de un punto a otro.
- La **derivada** es el ritmo de cambio en un instante; la **diferencia centrada** se equivoca en proporción a h², pero h no puede encogerse sin límite por el redondeo.
- La **integral** es el límite de una suma de trocitos, el área bajo la curva; integrar deshace derivar.
- La **integral de línea** ∫ **F**·d**l** suma el campo a lo largo de un camino; si solo depende de los extremos, el campo es **conservativo**, tiene potencial y su circulación ∮ es cero.
- Los elementos de línea, superficie y volumen llevan los factores de las coordenadas curvas (ρ, r, r²·sen θ): un ángulo no es una longitud.
- El **flujo** ∫ **F**·d**S** suma lo que atraviesa una superficie; el de **r̂**/r² por una superficie cerrada es 4π si encierra el origen y 0 si no.
- Con simetría, las integrales de volumen se hacen en capas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. El flujo de r̂/r² a través de un cubo que encierra el origen es 4π, sea cual sea el cubo. ¿Pasa lo mismo con un campo r̂/r³? Compruébalo con `flujo_caja` para cubos de lado 1 y 2 centrados en el origen, y explica la diferencia.</summary>

```python
campo_r3 = lambda p: escala(1 / modulo(p) ** 4, p)      # r̂/r³ = r/r⁴
f1_r3 = flujo_caja(campo_r3, (0.0, 0.0, 0.0), 1.0, 100)
f2_r3 = flujo_caja(campo_r3, (0.0, 0.0, 0.0), 2.0, 100)
print(round(f2_r3 / f1_r3, 3))  # => 0.5
```

Con una esfera se ve sin cuentas: el campo en la superficie vale 1/R³ y el área es 4πR², así que el flujo es 4π/R, la mitad al doblar el tamaño. Solo con 1/r² se compensan el debilitamiento del campo y el crecimiento de la superficie: la ley de Gauss es otra forma de decir que la fuerza de Coulomb decae **exactamente** con el cuadrado de la distancia. Los experimentos que lo comprueban buscan campo dentro de una esfera conductora cargada; el de Williams, Faller y Hill (1971) midió una desviación del exponente 2 de (2,7 ± 3,1)·10⁻¹⁶, compatible con cero (capítulo 5).
</details>

<details class="ej" markdown="1">
<summary>2. Una bobina de 50 espiras de radio 1 cm, devanada en hélice a lo largo de 5 cm. ¿Cuánto hilo lleva? Calcula la longitud como una integral de línea (suma de los módulos de los trocitos) y compárala con la cuenta de «desenrollar» cada espira en un triángulo.</summary>

Con φ = 2π·50·t: x = R·cos φ, y = R·sen φ, z = 0,05·t. La longitud suma |d**l**| en lugar de **F**·d**l**:

```python
def longitud_camino(camino, n=20000):
    puntos = [camino(k / n) for k in range(n + 1)]
    return sum(modulo(resta(b, a)) for a, b in zip(puntos, puntos[1:]))


helice = lambda t: (0.01 * math.cos(2 * math.pi * 50 * t), 0.01 * math.sin(2 * math.pi * 50 * t), 0.05 * t)
paso = 0.05 / 50
print(round(longitud_camino(helice, 2000), 5), round(longitud_camino(helice), 5))  # => 3.13876 3.14196
print(round(50 * math.hypot(2 * math.pi * 0.01, paso), 5), round(50 * 2 * math.pi * 0.01, 5))  # => 3.14199 3.14159
```

Una espira desenrollada es la hipotenusa de un triángulo de catetos 2πR y el paso (1 mm): 50 veces eso son 3,14199 m. La suma con 2000 trocitos (40 por espira) se queda 3 mm corta, porque cada trocito recto «recorta» la curva; con 20.000, solo 0,03 mm (el error baja con el cuadrado del número de trocitos). El paso apenas cuenta: la longitud es casi N·2πR. Es la cuenta de la resistencia del hilo de las bobinas de los capítulos 15 y 19.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un cargador de una celda de litio carga a 1 A constante durante 70 minutos y luego, a tensión constante, la corriente cae como e^(−t/τ) con τ = 20 min hasta que baja de 0,1 A, donde se corta. ¿Cuántos mAh ha metido? ¿Cuánto supone la fase de tensión constante?</summary>

La carga es la integral de la corriente (en mA y horas, para que salga en mAh). La fase de tensión constante termina cuando e^(−t/τ) = 0,1: a t = τ·ln 10 ≈ 46 min.

```python
TAU_CV = 20 / 60                                  # h
t_cv = TAU_CV * math.log(10)
cc = 1000 * 70 / 60
cv = integral(lambda t: 1000 * math.exp(-t / TAU_CV), 0.0, t_cv)
print(round(cc), round(cv), round(cv / (cc + cv) * 100))  # => 1167 300 20
```

La corriente constante mete 1167 mAh y la tensión constante, 300 más: un 20 % de la carga en el 40 % del tiempo. Por eso «del 0 al 80 %» va mucho más deprisa que «del 80 al 100 %». La integral de la exponencial da lo mismo sin sumar: 1000·τ·(1 − 0,1) = 300 mAh. (El perfil es un ejemplo para la cuenta; el de un cargador real lo da su hoja de datos y lo explica el capítulo 24 de *Electrónica de potencia*.)
</details>
