# Gradiente, divergencia y rotacional

Las integrales del capítulo 2 responden a preguntas sobre regiones enteras: el trabajo a lo largo de un camino, el flujo a través de una superficie, la carga dentro de un volumen. Las leyes del electromagnetismo, en cambio, se pueden escribir también **punto a punto**: qué pasa aquí, en este milímetro cúbico, sin mirar el resto. Para eso hacen falta tres operaciones que convierten un campo en otro campo midiendo cómo cambia alrededor de cada punto. El **gradiente** dice hacia dónde sube más deprisa una magnitud escalar, como el potencial. La **divergencia** dice cuánto campo nace o muere en un punto: dónde hay fuentes. El **rotacional** dice cuánto gira el campo alrededor de un punto.

Con ellas, las cuatro ecuaciones de Maxwell caben en cuatro líneas (capítulo 18). Al terminar este capítulo sabrás qué mide cada operador, calcularlo con diferencias finitas y con su fórmula, y comprobar con números los dos teoremas que unen lo local con lo global: el de la **divergencia** (o de Gauss) y el de **Stokes**. También conocerás el **laplaciano**, que es la pieza de las ecuaciones de Laplace y de onda, y tres identidades que el libro usará muchas veces. En la mesa dibujarás el mapa de potencial de una hoja de grafito y calcularás su campo.

## Derivadas parciales

La temperatura de una habitación es un campo escalar: un número T(x, y, z) en cada punto. ¿Cuánto cambia si te mueves un poco? Depende de hacia dónde: sube hacia el radiador y baja hacia la ventana. La **derivada parcial** respecto de x, ∂T/∂x, mide el ritmo de cambio al moverte solo a lo largo de x, con y y z fijos. La ∂ («de redonda») solo avisa de que la función depende de más de una variable y de que las demás se quedan quietas.

Con números es la diferencia centrada del capítulo 2, moviendo una sola coordenada. Con fórmulas, se deriva con las reglas de siempre tratando las otras variables como constantes: la parcial respecto de x de x²·y es 2x·y, porque y es un número fijo que multiplica.

```python
import math


def parcial(f, p, eje, h=1e-5):
    """Derivada parcial de f(x, y, z) en el punto p a lo largo del eje 0, 1 o 2."""
    a, b = list(p), list(p)
    a[eje] += h
    b[eje] -= h
    return (f(*a) - f(*b)) / (2 * h)


f = lambda x, y, z: x ** 2 * y + math.sin(y)
p = (1.5, 0.5, 0.0)
print(round(parcial(f, p, 0), 6), 2 * 1.5 * 0.5)  # => 1.5 1.5
print(round(parcial(f, p, 1), 6), round(1.5 ** 2 + math.cos(0.5), 6))  # => 3.127583 3.127583
print(round(parcial(f, p, 2), 6))  # => 0.0
```

La función no depende de z, y su parcial respecto de z es cero. La parcial respecto de y lleva los dos términos: x² (de x²·y, con x fija) y cos y.

## El gradiente

Mira un mapa topográfico: las curvas de nivel unen los puntos de la misma altura. En cada punto hay una dirección en la que el terreno sube más deprisa, la de máxima pendiente, y es siempre perpendicular a las curvas de nivel (moverse a lo largo de una curva de nivel no cambia la altura). Una bola soltada en la ladera rueda justo en sentido contrario. El **gradiente** de un campo escalar f es el vector que apunta en esa dirección y mide esa pendiente:

∇f = (∂f/∂x, ∂f/∂y, ∂f/∂z)

El símbolo ∇ («nabla») es una especie de vector de derivadas, (∂/∂x, ∂/∂y, ∂/∂z), que «se aplica» a f. Sus tres propiedades:

- **Apunta hacia donde f crece más deprisa**, y su módulo es ese ritmo de crecimiento (en unidades de f por metro).
- Es **perpendicular a las superficies de nivel** de f (las curvas de nivel, en el plano).
- El ritmo de cambio de f en cualquier otra dirección **û** es la proyección del gradiente sobre ella: ∇f·**û**, la **derivada direccional**. Con el producto escalar del capítulo 2: máximo a lo largo del gradiente, cero en perpendicular, negativo en contra.

![Mapa de curvas de nivel de una función con forma de dos colinas, una grande centrada a la izquierda y otra más pequeña a la derecha y arriba, sobre una rejilla de flechas azules. Las curvas de nivel son líneas finas cerradas alrededor de cada cima. Las flechas, que representan el gradiente, apuntan cuesta arriba hacia la cima más cercana, son perpendiculares a las curvas de nivel en cada punto y son más largas donde las curvas están más juntas, es decir, donde la pendiente es mayor; cerca de las cimas y del collado entre las dos colinas son cortas, y lejos de las colinas, donde el terreno es casi llano, no se dibujan.](figures/03-gradient-contours.svg "El gradiente apunta cuesta arriba, perpendicular a las curvas de nivel, y es más largo donde están más juntas")

Con números: mide la pendiente en 360 direcciones alrededor de un punto y busca la máxima.

```python
def gradiente(f, p, h=1e-5):
    return tuple(parcial(f, p, eje, h) for eje in range(3))


def punto(a, b):
    return sum(x * y for x, y in zip(a, b))


colina = lambda x, y, z: math.exp(-(x ** 2 + 2 * y ** 2))
p = (0.4, 0.3, 0.0)
g = gradiente(colina, p)
mejor = max(range(360), key=lambda d: punto(g, (math.cos(math.radians(d)), math.sin(math.radians(d)), 0.0)))
print(mejor, round(math.degrees(math.atan2(g[1], g[0]))) % 360)  # => 236 236
paso = 1e-6
u = (math.cos(math.radians(100)), math.sin(math.radians(100)), 0.0)
directa = (colina(*(c + paso * d for c, d in zip(p, u))) - colina(*p)) / paso
print(round(directa, 4), round(punto(g, u), 4))  # => -0.7423 -0.7423
```

La búsqueda encuentra la máxima subida a 236°, hacia la cima (en el origen), que es la dirección del gradiente; y la pendiente en otra dirección (100°) coincide con ∇f·**û**.

En electromagnetismo, el gradiente que más vas a ver es el del potencial: el campo eléctrico estático es **E** = −∇V (capítulo 7). El signo menos dice que el campo apunta «cuesta abajo» en potencial, hacia donde V baja, y la perpendicularidad dice que **E** es perpendicular a las **equipotenciales**. Compruébalo con el potencial de una carga puntual, V = k·Q/r:

```python
EPS0 = 8.8541878188e-12      # F/m, CODATA 2022
K = 1 / (4 * math.pi * EPS0)
Q = 1e-9


def modulo(a):
    return math.sqrt(punto(a, a))


v_carga = lambda x, y, z: K * Q / modulo((x, y, z))
p = (0.03, 0.0, 0.04)                      # a 5 cm de la carga
e_numerico = [-c for c in gradiente(v_carga, p, 1e-7)]
e_coulomb = [K * Q / 0.05 ** 2 * c / 0.05 for c in p]
print([round(c, 2) + 0.0 for c in e_numerico], [round(c, 2) for c in e_coulomb])  # => [2157.01, 0.0, 2876.02] [2157.01, 0.0, 2876.02]
```

Menos el gradiente del potencial es el campo de Coulomb: 3595 V/m a 5 cm de 1 nC, a lo largo de **r̂**. El gradiente de unos voltios es voltios **por metro**, las unidades del campo.

En coordenadas cilíndricas y esféricas el gradiente lleva los factores del capítulo 2, porque moverse dφ no es moverse dφ metros sino ρ·dφ:

- Cilíndricas: ∇f = ∂f/∂ρ·**ρ̂** + (1/ρ)·∂f/∂φ·**φ̂** + ∂f/∂z·**ẑ**
- Esféricas: ∇f = ∂f/∂r·**r̂** + (1/r)·∂f/∂θ·**θ̂** + (1/(r·sen θ))·∂f/∂φ·**φ̂**

Para una función que solo depende de r, como el potencial de la carga, solo queda el primer término: ∇(k·Q/r) = −k·Q/r²·**r̂**.

## La divergencia

Imagina el campo como un fluido. Donde hay un grifo (una **fuente**), de una cajita a su alrededor sale más de lo que entra; donde hay un desagüe (un **sumidero**), menos; en los demás puntos, lo que entra sale. La **divergencia** de un campo **F** en un punto mide eso: el flujo neto hacia fuera de una cajita alrededor del punto, por unidad de volumen, cuando la cajita se hace muy pequeña:

∇·**F** = lim (∮ **F**·d**S**) / ΔV

En cartesianas tiene una fórmula sencilla. Toma un cubito de lado 2h centrado en el punto. Por las dos caras perpendiculares a x, solo cuenta Fx: sale Fx(x + h)·(2h)² por la de la derecha y entra Fx(x − h)·(2h)² por la de la izquierda. El neto, dividido entre el volumen (2h)³, es (Fx(x + h) − Fx(x − h))/(2h): la diferencia centrada de Fx a lo largo de x. Sumando las tres parejas de caras,

∇·**F** = ∂Fx/∂x + ∂Fy/∂y + ∂Fz/∂z

El nombre ∇· viene de que parece un producto escalar de nabla con **F**. El resultado es un **escalar**: cuánto nace en cada punto, no hacia dónde.

```python
def divergencia(F, p, h=1e-4):
    """Flujo hacia fuera de un cubito de lado 2h (un punto por cara) entre su volumen."""
    total = 0.0
    for eje in range(3):
        a, b = list(p), list(p)
        a[eje] += h
        b[eje] -= h
        total += (F(*a)[eje] - F(*b)[eje]) / (2 * h)
    return total


radial = lambda x, y, z: (x, y, z)
coulomb = lambda x, y, z: tuple(c / modulo((x, y, z)) ** 3 for c in (x, y, z))   # r̂/r²
giro = lambda x, y, z: (-y, x, 0.0)
for nombre, F in (("radial", radial), ("coulomb", coulomb), ("giro", giro)):
    print(nombre, [round(divergencia(F, p), 4) + 0.0 for p in ((1.0, 2.0, 0.5), (-0.3, 0.1, 0.2))])
```

```text
radial [3.0, 3.0]
coulomb [0.0, 0.0]
giro [0.0, 0.0]
```

El campo radial **r** = (x, y, z) tiene divergencia 3 en todas partes: cada punto es una pequeña fuente. El campo de Coulomb, **r̂**/r², también apunta hacia fuera, pero tiene divergencia **cero** fuera del origen: sus líneas se separan, pero el campo se debilita justo lo necesario para que por la cara de fuera de cada cajita salga lo mismo que entra por la de dentro. Es la cuenta del flujo a través de las esferas del capítulo 2, ahora en cada punto. Y un campo que solo gira, como el f2 de aquel capítulo, no tiene fuentes.

![Tres rejillas de flechas, una al lado de otra. A la izquierda, el campo radial r, con flechas que salen del centro en todas direcciones y crecen al alejarse: tiene divergencia positiva y rotacional nulo. En el centro, el campo de giro, con flechas que dan vueltas en sentido antihorario alrededor del centro y crecen al alejarse: divergencia nula y rotacional hacia fuera del papel. A la derecha, el campo de cizalla, con flechas horizontales que apuntan a la derecha en la mitad de arriba y a la izquierda en la de abajo, más largas cuanto más lejos del eje horizontal: aunque las líneas son rectas, tiene rotacional, hacia dentro del papel, y divergencia nula.](figures/03-div-curl-fields.svg "Tres campos: el radial tiene fuentes y no gira; el de giro y el de cizalla giran sin tener fuentes")

La divergencia aparece en tres ecuaciones del libro: ∇·**E** = ρ/ε0, la ley de Gauss en un punto (las cargas son las fuentes del campo eléctrico, capítulo 6); ∇·**B** = 0, que dice que el campo magnético no tiene fuentes ni sumideros, que no existen «cargas magnéticas» (capítulo 13); y ∇·**J** = −∂ρ/∂t, la conservación de la carga: si de una cajita sale corriente, la carga de dentro tiene que bajar (capítulo 11).

En coordenadas curvas, para los dos casos con simetría que más se usan:

- Campo radial esférico F(r)·**r̂**: ∇·**F** = (1/r²)·d(r²·F)/dr
- Campo radial cilíndrico F(ρ)·**ρ̂**: ∇·**F** = (1/ρ)·d(ρ·F)/dρ

Con F = 1/r², r²·F = 1 es constante, su derivada es cero y la divergencia también: la misma conclusión, sin diferencias finitas.

## El teorema de la divergencia

Ahora une lo local con lo global. Parte una región en cubitos y suma los flujos que salen de todos. Cada cara interior la comparten dos vecinos, y lo que sale de uno entra en el otro: se cancelan, y solo queda el flujo por la superficie exterior. Como el flujo de cada cubito es su divergencia por su volumen:

∮_S **F**·d**S** = ∫_V ∇·**F** dV

Es el **teorema de la divergencia** (o de Gauss, u Ostrogradski): el flujo que sale de una superficie cerrada es la suma de las fuentes de dentro. Compruébalo con un campo sin simetría, **F** = (x², y·z, x·z²), en la caja [0, 1] × [0, 2] × [0, 1]; su divergencia, 2x + z + 2x·z, integrada en la caja da 4:

```python
F = lambda x, y, z: (x ** 2, y * z, x * z ** 2)


def flujo_caja(F, minimo, maximo, n=100):
    """Flujo hacia fuera a través de las seis caras de una caja alineada con los ejes."""
    total = 0.0
    for eje in range(3):
        u, w = [k for k in range(3) if k != eje]
        du, dw = (maximo[u] - minimo[u]) / n, (maximo[w] - minimo[w]) / n
        for cara, signo in ((maximo[eje], 1.0), (minimo[eje], -1.0)):
            for j in range(n):
                for k in range(n):
                    q = [0.0, 0.0, 0.0]
                    q[eje], q[u], q[w] = cara, minimo[u] + (j + 0.5) * du, minimo[w] + (k + 0.5) * dw
                    total += signo * F(*q)[eje] * du * dw
    return total


def integral_caja(f, minimo, maximo, n=40):
    d = [(b - a) / n for a, b in zip(minimo, maximo)]
    return sum(f(*(minimo[e] + (i + 0.5) * d[e] for e, i in enumerate((a, b, c))))
               for a in range(n) for b in range(n) for c in range(n)) * d[0] * d[1] * d[2]


caja = ((0.0, 0.0, 0.0), (1.0, 2.0, 1.0))
print(round(flujo_caja(F, *caja), 4), round(integral_caja(lambda x, y, z: divergencia(F, (x, y, z)), *caja), 4))  # => 4.0 4.0
```

Coinciden, y la primera cuenta solo mira la superficie; la segunda, solo el interior.

¿Y la carga puntual? Su campo tiene divergencia cero salvo en el origen, y sin embargo su flujo por cualquier superficie que la encierre es 4π (capítulo 2): toda la «fuente» está en un punto. Se entiende mejor con una bola de radio a con carga uniforme. Fuera, el campo es **r̂**/r²; dentro, como verás en el capítulo 6, crece en línea recta, **r**/a³, con divergencia uniforme 3/a³, cuya integral en la bola es (3/a³)·(4/3)πa³ = 4π, sea cual sea a:

```python
A_BOLA = 0.2


def bola(x, y, z):
    r = modulo((x, y, z))
    escala_campo = 1 / A_BOLA ** 3 if r < A_BOLA else 1 / r ** 3
    return (x * escala_campo, y * escala_campo, z * escala_campo)


print(round(divergencia(bola, (0.05, 0.1, 0.0)) * A_BOLA ** 3, 6))  # => 3.0
print(round(divergencia(bola, (0.5, 0.1, 0.3)), 6) + 0.0)  # => 0.0
print(round(flujo_caja(bola, (-1.0, -1.0, -1.0), (1.0, 1.0, 1.0)) / (4 * math.pi), 4))  # => 1.0
```

Al encoger la bola, la divergencia crece como 1/a³ y el volumen encoge como a³. La carga puntual es el límite: una fuente infinitamente intensa en un volumen nulo (la «delta de Dirac»). Es la ley de Gauss, ∇·**E** = ρ/ε0, vista desde las dos escalas.

## El rotacional

Pon una pequeña rueda de paletas en un río. Si el agua va más deprisa por un lado de la rueda que por el otro, la rueda gira, aunque el río vaya recto. Si el agua describe un remolino, también. El **rotacional** mide ese giro en cada punto. Su componente a lo largo de una dirección **n̂** es la circulación (capítulo 2) alrededor de un lazo pequeño perpendicular a **n̂**, por unidad de área:

(∇×**F**)·**n̂** = lim (∮ **F**·d**l**) / ΔS

En cartesianas, con un cuadrado de lado 2h en el plano xy, recorrido en sentido antihorario (con **n̂** = **ẑ**, por la regla de la mano derecha): por los lados de abajo y de arriba solo cuenta Fx, que suma abajo y resta arriba; por los de la derecha y la izquierda solo cuenta Fy, que suma a la derecha y resta a la izquierda. Dividido entre el área, queda ∂Fy/∂x − ∂Fx/∂y. Con los otros dos planos:

∇×**F** = (∂Fz/∂y − ∂Fy/∂z, ∂Fx/∂z − ∂Fz/∂x, ∂Fy/∂x − ∂Fx/∂y)

Se escribe ∇× porque tiene la misma forma que el producto vectorial de nabla con **F**, y el resultado es un **vector**: el eje alrededor del cual gira el campo, con la regla de la mano derecha, y su intensidad.

```python
def rotacional(F, p, h=1e-4):
    def d(i, eje):        # ∂Fi/∂(eje), por diferencia centrada
        a, b = list(p), list(p)
        a[eje] += h
        b[eje] -= h
        return (F(*a)[i] - F(*b)[i]) / (2 * h)

    return (d(2, 1) - d(1, 2), d(0, 2) - d(2, 0), d(1, 0) - d(0, 1))


cizalla = lambda x, y, z: (y, 0.0, 0.0)
cable = lambda x, y, z: (-y / (x * x + y * y), x / (x * x + y * y), 0.0)        # φ̂/ρ
for nombre, F in (("radial", radial), ("giro", giro), ("cizalla", cizalla), ("cable", cable)):
    print(nombre, [round(c, 6) + 0.0 for c in rotacional(F, (0.7, -0.4, 0.2))])
```

```text
radial [0.0, 0.0, 0.0]
giro [0.0, 0.0, 2.0]
cizalla [0.0, 0.0, -1.0]
cable [0.0, 0.0, 0.0]
```

Los cuatro resultados enseñan algo:

- El campo radial no gira: su rotacional es cero.
- El de giro, (−y, x, 0), tiene rotacional 2**ẑ** en todas partes: gira como un disco rígido, igual en el centro que en el borde.
- El de **cizalla**, (y, 0, 0), tiene líneas de campo rectas y sin embargo rotacional −**ẑ**: una rueda de paletas giraría en sentido horario, porque el «agua» va más deprisa por arriba que por abajo. Un campo puede girar sin que sus líneas den vueltas.
- El del cable, **φ̂**/ρ (la forma del campo magnético de un hilo recto), tiene líneas circulares y rotacional **cero** fuera del eje. La rueda no gira: el campo es más débil por fuera, y el camino más largo por fuera compensa exactamente lo que el campo pierde. Es el caso contrario al anterior, y el más importante: el «giro» del campo magnético de un cable está solo **dentro del cable**, donde hay corriente.

El rotacional aparece en las otras dos ecuaciones de Maxwell. ∇×**E** = −∂**B**/∂t es la ley de Faraday en un punto (capítulo 16): un campo magnético que cambia crea un campo eléctrico que gira. En electrostática, ∂**B**/∂t = 0, el campo eléctrico no gira y por eso es conservativo. Y ∇×**H** = **J** + ∂**D**/∂t, la ley de Ampère-Maxwell (capítulos 13 y 18): la corriente hace girar el campo magnético, ahí donde está. Para el caso con simetría que más se usa, un campo azimutal F(ρ)·**φ̂**:

∇×(F·**φ̂**) = (1/ρ)·d(ρ·F)/dρ·**ẑ**

Con F = 1/ρ, ρ·F = 1 y el rotacional es cero: la conclusión del cable sin diferencias finitas.

## El teorema de Stokes

La misma idea, una dimensión más abajo. Parte una superficie cuyo borde es un camino cerrado C en cuadraditos y suma sus circulaciones, cada uno en el sentido que da la mano derecha con la normal. Cada lado interior lo recorren dos vecinos en sentidos opuestos y se cancela; solo queda el borde. Como la circulación de cada cuadradito es su rotacional normal por su área:

∮_C **F**·d**l** = ∫_S (∇×**F**)·d**S**

Es el **teorema de Stokes**: la circulación alrededor de un camino cerrado es el flujo del rotacional a través de cualquier superficie que tenga ese camino por borde. Compruébalo con **F** = (−y·x², x·y², 0), cuyo rotacional es (x² + y²)·**ẑ**, alrededor de la circunferencia de radio 1 y a través del círculo que encierra:

```python
def integral_linea(F, camino, n=4000):
    total = 0.0
    a = camino(0.0)
    for k in range(n):
        b = camino((k + 1) / n)
        medio = tuple((u + v) / 2 for u, v in zip(a, b))
        total += punto(F(*medio), tuple(v - u for u, v in zip(a, b)))
        a = b
    return total


F = lambda x, y, z: (-y * x * x, x * y * y, 0.0)
circulo = lambda t: (math.cos(2 * math.pi * t), math.sin(2 * math.pi * t), 0.0)
n = 200
d_rho, d_phi = 1.0 / n, 2 * math.pi / n
flujo_rot = 0.0
for j in range(n):
    rho = (j + 0.5) * d_rho
    for k in range(n):
        phi = (k + 0.5) * d_phi
        flujo_rot += rotacional(F, (rho * math.cos(phi), rho * math.sin(phi), 0.0))[2] * rho * d_rho * d_phi
print(round(integral_linea(F, circulo), 4), round(flujo_rot, 4), round(math.pi / 2, 4))  # => 1.5708 1.5708 1.5708
```

Los dos lados dan π/2. La integral de superficie se ha hecho en cilíndricas, con dS = ρ·dρ·dφ (capítulo 2).

Dos consecuencias que el libro usará. La primera: como el teorema vale para **cualquier** superficie con ese borde, el flujo del rotacional a través de un disco plano y a través de una «bolsa» con el mismo borde es el mismo. Cuando Maxwell aplicó la ley de Ampère a un condensador que se carga, con una superficie que atravesaba el cable y otra que pasaba entre las placas, sin cable, las cuentas no cuadraban; ese desacuerdo le llevó a la corriente de desplazamiento (capítulo 18). La segunda: el campo del cable tiene rotacional cero fuera del eje, pero su circulación alrededor del eje es 2π para cualquier camino que lo rodee (capítulo 2). Por Stokes, el rotacional tiene que estar concentrado en el eje, como la divergencia de la carga puntual en el origen. Con un cable de verdad, de radio a y corriente uniforme, el campo crece en línea recta dentro (capítulo 13) y su rotacional dentro es uniforme: es la corriente. La ley de Ampère, ∇×**B** = μ0·**J**, dice exactamente eso.

## El laplaciano

Encadena dos operadores: la divergencia del gradiente de un campo escalar. Es el **laplaciano**:

∇²f = ∇·(∇f) = ∂²f/∂x² + ∂²f/∂y² + ∂²f/∂z²

la suma de las tres segundas derivadas. Su significado se ve con diferencias finitas. La segunda derivada a lo largo de x, con la fórmula del capítulo 2, es (f(x + h) − 2f(x) + f(x − h))/h². Sumando los tres ejes, en el numerador aparecen los seis vecinos del punto menos seis veces el propio punto:

∇²f ≈ (6/h²)·(media de los seis vecinos − f en el punto)

El laplaciano compara el valor de un campo en un punto con la **media de los de su alrededor**. Si es positivo, el punto está por debajo de sus vecinos (un valle); si es negativo, por encima (una cima). Y si es cero en todas partes, el valor en cada punto es la media de los de alrededor: no puede haber cimas ni valles en el interior, solo en los bordes.

```python
def laplaciano(f, p, h=1e-3):
    vecinos = 0.0
    for eje in range(3):
        for signo in (1, -1):
            q = list(p)
            q[eje] += signo * h
            vecinos += f(*q)
    return (vecinos - 6 * f(*p)) / h ** 2


p = (0.3, 0.4, -0.2)
print(round(laplaciano(lambda x, y, z: x ** 2, p), 4))  # => 2.0
print(round(laplaciano(lambda x, y, z: x * x + y * y - 2 * z * z, p), 4) + 0.0)  # => 0.0
print(round(laplaciano(lambda x, y, z: 1 / modulo((x, y, z)), p), 4) + 0.0)  # => 0.0
```

x² tiene laplaciano 2 (es un valle en la dirección x); x² + y² − 2z², cero (es una «silla», valle en x e y y cima en z, que se compensan); y 1/r, el potencial de una carga, también cero fuera de la carga. Para una función que solo depende de r, ∇²f = (1/r²)·d(r²·df/dr)/dr, y con f = 1/r, r²·df/dr = −1 es constante: cero otra vez.

Esta propiedad es la base de tres capítulos. En una región sin carga, el potencial cumple la **ecuación de Laplace**, ∇²V = 0, y por tanto en cada punto vale la media de su alrededor: el capítulo 9 la resuelve en una rejilla repitiendo justo eso, sustituir cada punto por la media de sus vecinos hasta que nada cambie. Con carga, la **ecuación de Poisson**, ∇²V = −ρ/ε0. Y como el potencial no puede tener mínimos en el vacío, no hay ninguna forma de atrapar una carga en equilibrio estable solo con campos electrostáticos (el teorema de Earnshaw, capítulo 9). La **ecuación de onda** del capítulo 20, ∇²**E** = (1/c²)·∂²**E**/∂t², lleva el laplaciano de un vector, que en cartesianas es el laplaciano de cada componente.

## Identidades que se usarán

Tres combinaciones de operadores dan siempre lo mismo, sea cual sea el campo, y cada una tiene una consecuencia física:

1. **∇×(∇f) = 0**: un gradiente nunca gira. Por eso, si un campo es el gradiente de algo (**E** = −∇V), su rotacional es cero y su circulación también; y al revés, un campo sin rotacional en una región sin agujeros es el gradiente de un potencial.
2. **∇·(∇×**F**) = 0**: un rotacional no tiene fuentes. Como ∇·**B** = 0, el campo magnético siempre se puede escribir como el rotacional de otro campo, **B** = ∇×**A**, el potencial vector (capítulo 13). Y aplicada a la ley de Ampère-Maxwell da la conservación de la carga (capítulo 18).
3. **∇×(∇×**F**) = ∇(∇·**F**) − ∇²**F**: el rotacional del rotacional. Es el paso que lleva de las ecuaciones de Maxwell a la ecuación de onda (capítulo 20).

Las dos primeras salen de que en las segundas derivadas el orden no importa: ∂²f/∂x∂y = ∂²f/∂y∂x, y los términos se cancelan por parejas. Con números, anidando los operadores de este capítulo:

```python
def campo_gradiente(f, h):
    return lambda x, y, z: gradiente(f, (x, y, z), h)


def campo_rotacional(F, h):
    return lambda x, y, z: rotacional(F, (x, y, z), h)


f = lambda x, y, z: math.sin(x) * y * y + math.exp(z) * x
G = lambda x, y, z: (y * z * z, math.cos(x * y), x ** 3 + z)
p = (0.3, -0.7, 0.4)
print(max(abs(c) for c in rotacional(campo_gradiente(f, 1e-3), p, 1e-3)) < 1e-6)  # => True
print(abs(divergencia(campo_rotacional(G, 1e-3), p, 1e-3)) < 1e-6)  # => True
```

La tercera se comprueba en el ejercicio 2.

## Con el ordenador: del mapa de tensiones al campo

En la mesa medirás tensiones en una rejilla de puntos de una hoja de grafito. Prepara antes el cálculo: sacar el campo de una tabla de tensiones con diferencias centradas, **E** = −∇V, sin ninguna fórmula. La hoja es una tira de 10 × 6 cm con un electrodo a 0 V en x = 0 y otro a 3 V en x = 10 cm. Si el grafito es uniforme, V = 3·x/0,1, sin depender de y. Genera la tabla con esa fórmula, redondeada a centésimas como la daría el multímetro:

```python
L, ANCHO, V0, PASO = 0.10, 0.06, 3.0, 0.01


def tabla(v):
    """Tensiones en los puntos de la rejilla de 1 cm, redondeadas como en un multímetro."""
    nx, ny = round(L / PASO) + 1, round(ANCHO / PASO) + 1
    return [[round(v(i * PASO, j * PASO), 2) for j in range(ny)] for i in range(nx)]


def campo(t, i, j):
    """−∇V en el punto interior (i, j) de la tabla, en V/m."""
    ex = -(t[i + 1][j] - t[i - 1][j]) / (2 * PASO)
    ey = -(t[i][j + 1] - t[i][j - 1]) / (2 * PASO)
    return ex, ey


sana = tabla(lambda x, y: V0 * x / L)
print([round(c, 6) + 0.0 for c in campo(sana, 5, 3)], [round(c, 6) + 0.0 for c in campo(sana, 2, 1)])  # => [-30.0, 0.0] [-30.0, 0.0]
```

El campo vale 30 V/m en todas partes, apunta hacia −x (cuesta abajo en potencial) y no tiene componente en y. La corriente del grafito sigue esas líneas: es la ley de Ohm en un punto, **J** = σ·**E** (capítulo 11), con σ la conductividad.

Ahora con un defecto: entre x = 5 y 6 cm el grafito está más claro y su resistencia de lámina es cinco veces mayor. Es una resistencia en serie: 9 cm sanos más una franja que equivale a 5, 14 en total. Por toda la tira pasa la misma corriente, así que en cada centímetro sano caen 3/14 V y en la franja, cinco veces más:

```python
def v_defecto(x, y):
    unidad = V0 / 14                       # tensión de 1 cm de tira sana
    if x <= 0.05:
        return unidad * x / PASO
    if x <= 0.06:
        return unidad * (5 + 5 * (x - 0.05) / PASO)
    return unidad * (10 + (x - 0.06) / PASO)


rota = tabla(v_defecto)
print([rota[i][3] for i in range(11)])  # => [0.0, 0.21, 0.43, 0.64, 0.86, 1.07, 2.14, 2.36, 2.57, 2.79, 3.0]
print(round(-campo(rota, 2, 3)[0], 1), round((rota[6][3] - rota[5][3]) / PASO, 1))  # => 21.5 107.0
```

Fuera de la franja, el campo baja a unos 21 V/m (3/14 V por centímetro; el redondeo a centésimas de la tabla da 21,5); dentro, sube a 107 V/m (la diferencia entre los dos puntos que la limitan, entre 1 cm). La corriente no cambia: σ es cinco veces menor en la franja y **E**, cinco veces mayor. Es ∇·**J** = 0: en régimen permanente, lo que entra en la franja tiene que salir. (Para eso, en sus fronteras se acumula una capa de carga, que es la que hace saltar el campo.)

## En la mesa: el mapa de potencial de una hoja de grafito

!!! nota "Seguridad"
    Dos pilas AA (3 V) y una hoja de papel: no hay ningún riesgo eléctrico. No uses una fuente de laboratorio sin limitar la corriente: si el grafito tiene una zona muy gruesa, la corriente puede calentarla.

Material: una hoja de papel blanco de buen gramaje, un lápiz muy blando (8B o 9B, o una barra de grafito de dibujo), papel de aluminio o cinta de cobre adhesiva para los electrodos, dos pinzas, un portapilas de dos AA y el multímetro en tensión continua, con su punta roja como sonda.

1. Dibuja con una regla un rectángulo de 10 × 6 cm y rellénalo de grafito, con varias pasadas cruzadas hasta que brille de forma uniforme. Marca una rejilla de puntos cada centímetro con un lápiz duro, sin rayar el grafito.
2. Pon una tira de aluminio doblada (o cinta de cobre) sobre cada lado corto, bien apretada con una pinza, y conecta las pilas: el negativo al electrodo de x = 0 y el positivo al de x = 10 cm. La punta negra del multímetro va al negativo.
3. Antes de medir, mide la resistencia entre los dos electrodos con las pilas desconectadas. Si pasa de 1 MΩ, el grafito es demasiado fino: la entrada del multímetro (unos 10 MΩ en la mayoría de los digitales) empezaría a cargar el mapa. Repasa hasta que baje.
4. Toca cada punto de la rejilla con la punta roja (sin apretar, para no levantar el grafito) y apunta la tensión en una tabla de 11 × 7.

Lo que debes esperar, de la sección anterior: tensiones que suben en línea recta, unos 0,3 V por centímetro, iguales en cada columna, y un campo de unos 30 V/m a lo largo de la tira. Son fracciones de la tensión de las pilas y no dependen de cuánto grafito haya si es uniforme: divide tu tabla por la tensión entre electrodos y compárala con x/L. El trazo del lápiz nunca es uniforme y los electrodos no hacen un contacto perfecto (el primer y el último centímetro suelen salirse algo de la recta): unas centésimas de voltio de diferencia entre columnas son normales. Pasa tu tabla por `campo` y mira dónde se separa de 30 V/m.

Después, corta con unas tijeras una muesca de 2 cm desde el centro de un lado largo hacia dentro. La corriente tiene que rodearla, y la equipotencial de 1,5 V (búscala con la sonda) se dobla: como por un borde aislado no puede salir corriente, el campo va paralelo al borde y las equipotenciales llegan perpendiculares a él. Los valores exactos ya no salen de una fórmula sencilla; el capítulo 11 calcula un caso parecido, el codo de una pista, resolviendo la ecuación de Laplace con la relajación del capítulo 9.

## Avería

Repites el mapa con otra hoja y, a lo largo de la línea central (y = 3 cm), mides con 3,00 V entre electrodos:

| x (cm) | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V (V) | 0,00 | 0,21 | 0,43 | 0,64 | 0,86 | 1,07 | 2,14 | 2,36 | 2,57 | 2,79 | 3,00 |

Las demás líneas (y = 1, 2, 4, 5 cm) dan lo mismo con una diferencia de una centésima. ¿Qué le pasa a la hoja?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Fuera del tramo de 5 a 6 cm, la tensión sube 0,21–0,22 V por centímetro (21 V/m, menos de los 30 de una tira sana); en ese tramo, 1,07 V de golpe (107 V/m, cinco veces más). Como la corriente es la misma en toda la tira (∇·**J** = 0), un campo cinco veces mayor quiere decir una conductividad cinco veces menor: una **franja con menos grafito** de lado a lado (por eso todas las líneas dan lo mismo), como la de «Con el ordenador». Una pasada de lápiz que faltó, un borrón de goma o una arruga que ha levantado el grafito.

Si la franja no llegara de un lado a otro, la corriente la rodearía y cada línea daría algo distinto. Si fuera un corte completo, toda la tensión caería en él: 0 V a un lado y 3 V al otro. Repasa la franja y vuelve a medir: tienes que recuperar los 0,3 V por centímetro.
</details>

## Resumen

- La **derivada parcial** ∂f/∂x es el ritmo de cambio de f moviendo solo x; se calcula con las reglas de siempre tratando las otras variables como constantes.
- El **gradiente** ∇f apunta hacia donde f crece más deprisa, mide ese ritmo, es perpendicular a las superficies de nivel y da la derivada en cualquier dirección como ∇f·**û**. El campo eléctrico estático es **E** = −∇V.
- La **divergencia** ∇·**F** es el flujo neto que sale de una cajita por unidad de volumen: las fuentes del campo. ∇·**E** = ρ/ε0, ∇·**B** = 0, ∇·**J** = −∂ρ/∂t.
- El **teorema de la divergencia**: el flujo por una superficie cerrada es la integral de la divergencia en su interior. Una carga puntual es una divergencia concentrada en un punto.
- El **rotacional** ∇×**F** es la circulación por unidad de área alrededor de un lazo pequeño: el giro del campo. Un campo de líneas rectas puede tenerlo (la cizalla) y uno de líneas circulares puede no tenerlo (el del cable, fuera del cable).
- El **teorema de Stokes**: la circulación alrededor de un camino es el flujo del rotacional por cualquier superficie con ese borde.
- El **laplaciano** ∇²f compara f con la media de sus vecinos; si es cero (Laplace), no hay cimas ni valles en el interior.
- Identidades: ∇×(∇f) = 0, ∇·(∇×**F**) = 0 y ∇×(∇×**F**) = ∇(∇·**F**) − ∇²**F**.
- Con una tabla de tensiones medidas, el campo sale con diferencias centradas; donde la conductividad baja, el campo sube para que la corriente se conserve.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin hacer cuentas, di qué signo tiene la divergencia y hacia dónde apunta el rotacional en el punto (1, 1, 0) de: a) el agua que se va por un desagüe girando en sentido antihorario, **F** = (−x − y, x − y, 0); b) **F** = (0, x, 0). Compruébalo luego con `divergencia` y `rotacional`.</summary>

a) El agua se acerca al centro: en cualquier cajita entra más de lo que sale, un **sumidero**, divergencia negativa; y gira en sentido antihorario visto desde arriba, rotacional hacia +**ẑ**. b) Flechas a lo largo de y, más largas cuanto mayor es x: una cizalla girada. La rueda de paletas gira en sentido antihorario (el lado con más x va más deprisa hacia +y), rotacional +**ẑ**; y Fy no depende de y, divergencia cero.

```python
desague = lambda x, y, z: (-x - y, x - y, 0.0)
print(round(divergencia(desague, (1.0, 1.0, 0.0)), 6), [round(c, 6) + 0.0 for c in rotacional(desague, (1.0, 1.0, 0.0))])  # => -2.0 [0.0, 0.0, 2.0]
print(round(divergencia(lambda x, y, z: (0.0, x, 0.0), (1.0, 1.0, 0.0)), 6) + 0.0, [round(c, 6) + 0.0 for c in rotacional(lambda x, y, z: (0.0, x, 0.0), (1.0, 1.0, 0.0))])  # => 0.0 [0.0, 0.0, 1.0]
```

El desagüe es la suma de un sumidero, (−x, −y, 0), con divergencia −2, y de un giro, (−y, x, 0), con rotacional 2**ẑ**: los operadores son lineales, y cada parte aporta lo suyo.
</details>

<details class="ej" markdown="1">
<summary>2. Comprueba la tercera identidad, ∇×(∇×F) = ∇(∇·F) − ∇²F, en un punto, con F = (x·y², y·z, z²·x), usando solo los operadores numéricos del capítulo (el laplaciano de un vector es el de cada componente).</summary>

Hay que anidar dos derivadas en cada lado, con h = 10⁻³ en las dos (error de truncamiento del orden de h² ≈ 10⁻⁶, de redondeo del orden de 10⁻¹⁶/h² ≈ 10⁻¹⁰).

```python
G = lambda x, y, z: (x * y * y, y * z, z * z * x)
p = (0.5, -1.2, 0.8)
h = 1e-3
izquierda = rotacional(campo_rotacional(G, h), p, h)
grad_div = gradiente(lambda x, y, z: divergencia(G, (x, y, z), h), p, h)
lap = [laplaciano(lambda x, y, z, i=i: G(x, y, z)[i], p, h) for i in range(3)]
derecha = [a - b for a, b in zip(grad_div, lap)]
print([round(c, 5) + 0.0 for c in izquierda], [round(c, 5) + 0.0 for c in derecha])  # => [0.6, -2.4, 1.0] [0.6, -2.4, 1.0]
```

A mano, para comprobar los números: ∇×**G** = (−y, −z², −2x·y), y su rotacional es (2z − 2x, 2y, 1) = (0,6; −2,4; 1). Por el otro lado, ∇·**G** = y² + z + 2x·z, cuyo gradiente es (2z, 2y, 1 + 2x) = (1,6; −2,4; 2), y el laplaciano de cada componente es (2x, 0, 2x) = (1, 0, 1); la diferencia, (0,6; −2,4; 1). Las tres cuentas coinciden. Si una cuenta a mano y una numérica no coinciden, no te fíes de ninguna hasta encontrar el error: lo más habitual es una derivada parcial olvidada a mano o un paso h mal elegido en los números.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: el plano de masa de una placa (capítulo 9 de *Diseño de placas*) es una lámina de cobre de 35 µm. Si entra una corriente I por una vía, en una lámina muy grande de resistencia de lámina Rs (capítulo 7 de *Diseño de placas*) el potencial alrededor es V(ρ) = −(I·Rs/2π)·ln ρ + constante. Con 1 A, calcula con `gradiente` el campo a 1 cm de la vía y comprueba que la corriente que cruza una circunferencia de 1 cm es 1 A.</summary>

Con la resistividad del cobre recocido del estándar IACS, 1,7241·10⁻⁸ Ω·m, Rs = ρ/espesor = 0,49 mΩ. La corriente por metro de anchura es **K** = **E**/Rs (la ley de Ohm en la lámina), y la que cruza la circunferencia es la suma de **K**·**ρ̂** por cada trocito de arco: el flujo en dos dimensiones.

```python
RS = 1.7241e-8 / 35e-6
v_lamina = lambda x, y, z: -RS / (2 * math.pi) * math.log(math.hypot(x, y))


def e_lamina(phi, rho=0.01):
    u = (math.cos(phi), math.sin(phi), 0.0)
    return [-c for c in gradiente(v_lamina, tuple(rho * c for c in u), 1e-6)], u


print(round(RS * 1e3, 3), round(e_lamina(0.0)[0][0] * 1e3, 3))  # => 0.493 7.84
n = 360
corriente = sum(punto(*e_lamina(2 * math.pi * k / n)) / RS * 2 * math.pi * 0.01 / n for k in range(n))
print(round(corriente, 6))  # => 1.0
```

A 1 cm de la vía, el campo en el cobre es de 7,8 mV/m: 7,8 µV por milímetro. Parece nada, pero es la tensión de masa que ve un preamplificador cuando un motor devuelve su corriente por el mismo plano, y crece como 1/ρ al acercarse a la vía. La corriente que cruza la circunferencia es 1 A: en dos dimensiones, el campo decae como 1/ρ justo para que el flujo a través de cualquier circunferencia sea el mismo (la divergencia en el plano de **ρ̂**/ρ es cero, como la de **r̂**/r² en el espacio).
</details>
