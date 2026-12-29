# La carga, la ley de Coulomb y el campo eléctrico

En *Circuitos* la carga era lo que circula por un cable (capítulo 2 de *Circuitos*) y lo que se acumula en las placas de un condensador (capítulo 13 de *Circuitos*), y el campo eléctrico salía «lo justo»: E = V/d entre dos placas. Bastaba para calcular cualquier circuito, pero deja sin responder la pregunta de fondo: ¿cómo empuja una carga a otra que está a un centímetro, sin tocarla? Y de esa respuesta sale todo lo demás: por qué un condensador tiene la capacidad que tiene, por qué una punta suelta chispas, por qué una pista radia.

Este capítulo empieza la electrostática, la física de las cargas quietas. Vas a ver qué se sabe de la carga (que está **cuantizada** y que se **conserva**), la **ley de Coulomb**, el principio de **superposición** y la idea de **campo eléctrico** como algo que existe en cada punto del espacio. Después sumarás el campo de cargas repartidas por un hilo, un anillo, un disco y un plano, primero con números (sumando trocitos, como en el capítulo 2) y luego con su fórmula, y terminarás con el **dipolo**, el modelo de una molécula, de una antena corta y de una pista con su retorno.

## La carga eléctrica

Hay dos clases de carga, que por una convención de Benjamin Franklin se llaman **positiva** y **negativa**: las del mismo signo se repelen y las de signo contrario se atraen. El electrón quedó con la negativa por esa misma convención, que es anterior a su descubrimiento. La unidad es el **culombio** (C), y de la carga se saben dos cosas que ninguna medida ha contradicho:

- **Está cuantizada.** Toda carga libre que se ha medido es un múltiplo entero de la **carga elemental** e, la del protón (el electrón tiene −e). Desde la redefinición del SI de 2019, e no se mide: es exacta por definición, e = 1,602176634·10⁻¹⁹ C, y es el culombio el que se define a partir de ella. Los quarks tienen cargas de ±e/3 y ±2e/3, pero nunca se han observado sueltos. Esto es un hecho experimental, no una consecuencia de las ecuaciones de Maxwell, que admitirían cualquier valor.
- **Se conserva.** La carga total de un sistema aislado no cambia: puede moverse de un sitio a otro, y pueden crearse un electrón y un positrón a la vez (carga total cero), pero nunca aparece ni desaparece carga neta. Esto sí es una **ley** en el sentido fuerte: está escrita dentro de las ecuaciones de Maxwell (capítulo 18), y su versión local, la ecuación de continuidad, llega en el capítulo 11. Es la razón última de la ley de nudos de Kirchhoff (capítulo 7 de *Circuitos*).

¿Cuántos electrones son un culombio, y cuántos mueve un circuito de verdad?

```python
E_CHARGE = 1.602176634e-19   # C, exacta desde 2019

print(f"{1 / E_CHARGE:.4e}")  # => 6.2415e+18
q_desacoplo = 100e-9 * 5.0          # un cerámico de 100 nF cargado a 5 V
print(f"{q_desacoplo / E_CHARGE:.3e}")  # => 3.121e+12
q_dram = 10e-15 * 1.0               # una celda de DRAM de unos 10 fF a 1 V
print(round(q_dram / E_CHARGE))  # => 62415
```

Tres billones de electrones en un condensador de desacoplo: a la escala de un circuito, la carga se comporta como un fluido continuo y el «grano» no se nota. Pero el grano existe, y asoma en dos sitios que ya conoces: el **ruido de disparo** (o de granalla) de un diodo o un transistor, que es justamente el de la llegada de electrones de uno en uno (capítulo 23 de *Electrónica analógica*), y las celdas de memoria, donde unas decenas de miles de electrones separan un 0 de un 1 y unos pocos miles perdidos por fugas obligan a refrescarlas.

## La ley de Coulomb

En 1785 Charles-Augustin de Coulomb midió con una balanza de torsión la fuerza entre dos esferas cargadas y encontró lo que hoy lleva su nombre: dos cargas puntuales q1 y q2 separadas una distancia r se empujan (o se atraen) a lo largo de la recta que las une con una fuerza

```text
F = k · q1 · q2 / r²        k = 1 / (4π·ε0) ≈ 8,988·10⁹ N·m²/C²
```

donde ε0 = 8,8541878188·10⁻¹² F/m es la **permitividad del vacío** (valor CODATA 2022; desde 2019 se mide, como se explica en el capítulo 1). El 4π parece un adorno caprichoso, pero está puesto a propósito: es el área de una esfera de radio unidad, y con él la ley de Gauss del capítulo 6, que es la forma que se usa de verdad, queda sin constantes raras.

Lo que importa de la fórmula es el **cuadrado** de la distancia. No es una aproximación: los experimentos que comprueban que el campo dentro de una esfera conductora cargada es nulo (que es una consecuencia exacta del 1/r², capítulo 6) midieron ya en 1971 una diferencia entre el exponente y 2 de (2,7 ± 3,1)·10⁻¹⁶, compatible con cero (Williams, Faller y Hill, *Physical Review Letters* 26, 721): por debajo de unas 6·10⁻¹⁶. Pocas leyes de la física se han medido así de bien.

Para trabajar con direcciones, la ley se escribe con vectores (capítulo 2). La fuerza que q1, en el punto **r**1, hace sobre q2, en **r**2:

```text
F12 = k · q1 · q2 · (r2 − r1) / |r2 − r1|³
```

El vector **r**2 − **r**1 va de q1 a q2; dividido por su módulo da la dirección (un vector unitario), y dividido otra vez por el módulo al cuadrado da el 1/r². Si las dos cargas tienen el mismo signo, la fuerza sobre q2 apunta hacia fuera de q1: se repelen. Con números, en tres dimensiones:

```python
import math

EPS0 = 8.8541878188e-12      # F/m, CODATA 2022
K = 1 / (4 * math.pi * EPS0)

def coulomb(q1, r1, q2, r2):
    """Fuerza (N) que la carga q1 en r1 hace sobre la carga q2 en r2."""
    d = [b - a for a, b in zip(r1, r2)]
    dist = math.sqrt(sum(c * c for c in d))
    return [K * q1 * q2 * c / dist**3 for c in d]

print(f"{K:.4e}")  # => 8.9876e+09
f = coulomb(1e-6, (0, 0, 0), 1e-6, (0.1, 0, 0))   # dos cargas de 1 µC a 10 cm
print([round(c, 4) for c in f])  # => [0.8988, 0.0, 0.0]
```

Casi un newton, el peso de unos 90 gramos, con solo un microculombio en cada esfera. La fuerza eléctrica es enormemente más fuerte que la gravedad: entre un protón y un electrón, el cociente no depende de la distancia (las dos caen con 1/r²) y es gigantesco.

```python
G = 6.67430e-11              # N·m²/kg², CODATA 2022
M_E = 9.1093837139e-31       # kg, electrón
M_P = 1.67262192595e-27      # kg, protón
print(f"{K * E_CHARGE**2 / (G * M_E * M_P):.3e}")  # => 2.269e+39
```

Si no notas fuerzas eléctricas a todas horas es porque la materia es neutra con una precisión asombrosa: cada electrón tiene su protón cerca, y sus fuerzas se cancelan casi del todo. Basta con desequilibrar una fracción minúscula, frotando un globo, para que el globo se quede pegado al techo contra el peso de la Tierra entera.

## Superposición

Con tres cargas o más, la fuerza sobre una de ellas es la **suma vectorial** de las fuerzas que le hace cada una de las otras, calculadas como si estuvieran solas. Es el **principio de superposición**, y conviene saber de qué tipo es: en el vacío es exacto, porque las ecuaciones de Maxwell son **lineales** (doblar las fuentes dobla los campos). En un material deja de ser una ley y pasa a depender de que el material responda de forma lineal, que es un modelo que se cumple muy bien en el aire o en el polietileno y muy mal en la cerámica de un MLCC (capítulo 8).

![Diagrama vectorial en el plano. Una carga positiva q1 a la izquierda y una carga negativa q2 a la derecha, a la misma altura. Arriba, entre las dos y algo más cerca de q1, un punto P. Desde P salen tres flechas: E1, que apunta alejándose de q1 (hacia arriba y a la derecha), E2, que apunta hacia q2 (hacia abajo y a la derecha), y la resultante E = E1 + E2, más gruesa, que es la diagonal del paralelogramo formado por las dos y apunta hacia la derecha y algo hacia arriba. Líneas discontinuas completan el paralelogramo.](figures/05-charge-superposition.svg "Superposición: el campo en P es la suma de los vectores que crea cada carga por separado")

En la práctica, superponer es un bucle. La función que sigue suma la contribución de una lista de cargas puntuales en un punto; la vas a reutilizar en este capítulo y en los dos siguientes:

```python
def fuerza_total(cargas, q, p):
    """Fuerza sobre la carga q en p, suma de la que le hace cada (qi, ri) de la lista."""
    total = [0.0, 0.0, 0.0]
    for qi, ri in cargas:
        f = coulomb(qi, ri, q, p)
        total = [a + b for a, b in zip(total, f)]
    return total

# Triángulo equilátero de 10 cm de lado, con 1 µC en cada vértice
lado = 0.1
vertices = [(0, 0, 0), (lado, 0, 0), (lado / 2, lado * math.sqrt(3) / 2, 0)]
otras = [(1e-6, vertices[0]), (1e-6, vertices[1])]
f = fuerza_total(otras, 1e-6, vertices[2])
print([round(c, 4) for c in f])  # => [0.0, 1.5567, 0.0]
print(round(math.sqrt(3) * K * 1e-12 / lado**2, 4))  # => 1.5567
```

Las componentes horizontales de las dos fuerzas se cancelan por simetría y las verticales se suman: el total es √3 veces la fuerza entre dos cargas. Fíjate en el razonamiento: antes de calcular nada, la simetría ya decía que la resultante tenía que ser vertical. Ese truco, mirar la simetría antes de integrar, es el que hace útil la ley de Gauss del capítulo 6.

## El campo eléctrico

La ley de Coulomb dice cuánto se empujan dos cargas, pero no cómo se entera una de que la otra está ahí. La respuesta de Faraday y Maxwell es el **campo**: cada carga modifica el espacio que la rodea, y otra carga situada en un punto nota una fuerza que depende solo de lo que hay **en ese punto**. El campo eléctrico **E** se define como la fuerza por unidad de carga que notaría una carga de prueba q0 colocada allí:

```text
E = F / q0        (en N/C, que es lo mismo que V/m)
```

La carga de prueba tiene que ser pequeña, en el límite q0 → 0, para que no desplace las cargas que crean el campo (en un conductor, las movería). Con esa definición, una carga puntual q crea a su alrededor un campo radial:

```text
E = k · q / r² · r̂
```

que apunta hacia fuera si q es positiva y hacia dentro si es negativa. Y por superposición, el campo de muchas cargas es la suma de los campos de cada una.

¿Es el campo algo real, o una forma cómoda de escribir Coulomb? En electrostática las dos cosas dan los mismos números. La diferencia aparece cuando las cargas se mueven: si mueves una carga, la otra no se entera al instante, sino un tiempo r/c después (capítulos 20 y 26), y mientras tanto la energía y el momento que se han puesto en marcha tienen que estar en algún sitio. Están en el campo. Por eso, desde el capítulo 7, la energía de un condensador se guarda **en el campo** entre las placas, y desde el capítulo 18 viaja por el campo que rodea a un cable, no por el cobre.

Unos órdenes de magnitud, para calibrar la intuición. El de la ruptura del aire es la cifra de referencia de *Circuitos* (capítulo 13 de *Circuitos*); el de la atmósfera en un día despejado es el valor de los libros de física, del orden de 100 V/m; el del óxido de puerta es un cálculo con un grosor ilustrativo de 10 nm:

```python
print(f"{K * E_CHARGE / 0.53e-10**2:.2e}")  # => 5.13e+11
print(f"{5.0 / 10e-9:.0e}")  # => 5e+08
print(f"{3e6:.0e}", f"{100:.0e}")  # => 3e+06 1e+02
```

El primero es el campo que nota el electrón del átomo de hidrógeno a su distancia típica del núcleo (0,53·10⁻¹⁰ m, el radio de Bohr): medio billón de voltios por metro. El segundo, el de una puerta de MOSFET con 5 V sobre 10 nm de óxido: los aislantes de un chip aguantan campos cien veces mayores que el aire, y aun así se rompen si los fuerzas (es lo que hace una descarga electrostática, capítulo 18 de *Diseño de placas*).

### Las líneas de campo

Un campo vectorial es una flecha en cada punto del espacio, y dibujarlas todas no deja ver nada. Faraday inventó las **líneas de campo**: curvas que en cada punto son tangentes a **E**. Tienen tres reglas:

1. Salen de las cargas positivas y terminan en las negativas (o en el infinito).
2. Nunca se cruzan: en cada punto el campo tiene una sola dirección.
3. El número de líneas que sale de una carga es proporcional a su valor, y donde están más juntas el campo es más intenso.

La tercera regla es más profunda de lo que parece: que las líneas no aparezcan ni desaparezcan en el espacio vacío, y que su densidad mida el campo, solo funciona porque el campo cae exactamente como 1/r² (el área de la esfera que atraviesan crece como r²). Es la ley de Gauss dicha con dibujos (capítulo 6).

![Dos mapas de líneas de campo, uno encima de otro. Arriba, un dipolo: una carga positiva a la izquierda y una negativa del mismo valor a la derecha; las líneas salen de la positiva y se curvan hacia la negativa, muy juntas entre las dos cargas y en arcos cada vez más amplios; las que salen hacia la izquierda abandonan el recuadro y, simétricas, otras entran por la derecha hacia la negativa, como si volvieran después de un rodeo largo. Abajo, dos cargas positivas iguales: las líneas salen de las dos y se repelen; entre ellas hay un punto, en el centro, donde el campo es nulo, y las líneas se doblan hacia arriba y hacia abajo sin cruzarse. Flechas en cada línea indican el sentido del campo, de las positivas hacia fuera o hacia la negativa.](figures/05-field-lines.svg "Líneas de campo de un dipolo (arriba) y de dos cargas positivas iguales (abajo)")

Las líneas cuentan el sentido y la intensidad, pero no son trayectorias: una carga suelta no las sigue, salvo que parta del reposo y se mueva muy despacio en un medio viscoso. Su aceleración apunta a lo largo de la línea; su velocidad, no necesariamente.

## Distribuciones continuas de carga

Las cargas de un circuito no son puntos: están repartidas por la superficie de una placa, a lo largo de un cable o por el volumen de un semiconductor. Se describen con una **densidad**: λ (C/m) en una línea, σ (C/m²) en una superficie y ρ (C/m³) en un volumen. Para sumar su campo, se parte la distribución en trocitos tan pequeños que cada uno sea una carga puntual dq = λ·dl (o σ·dA, o ρ·dV) y se suman sus campos. La suma de trocitos cada vez más pequeños es lo que el capítulo 2 llamó **integral**:

```text
E(r) = ∫ k · dq · (r − r′) / |r − r′|³
```

donde **r**′ recorre la distribución. El ordenador no necesita la notación: hace la suma con muchos trocitos y ya está. Lo interesante es comparar su resultado con la fórmula exacta cuando la hay, para ver cuántos trocitos hacen falta.

### El hilo

Un hilo recto de longitud L con carga uniforme λ, y un punto a una distancia ρ de su centro, en la perpendicular. Por simetría, las componentes a lo largo del hilo se cancelan por parejas (un trocito a +z y otro a −z) y solo queda la componente perpendicular. Se suma con la regla del punto medio: cada trocito, en el centro de su tramo.

```python
def hilo_numerico(lam, L, rho, n):
    """Campo (V/m) en la mediatriz de un hilo de longitud L, a distancia rho, con n trozos."""
    dz = L / n
    total = 0.0
    for i in range(n):
        z = -L / 2 + (i + 0.5) * dz
        r = math.hypot(rho, z)
        total += K * lam * dz * rho / r**3     # solo la componente perpendicular
    return total

def hilo_exacto(lam, L, rho):
    return lam / (2 * math.pi * EPS0 * rho) * (L / 2) / math.hypot(L / 2, rho)

lam, L, rho = 1e-9, 0.1, 0.01      # 1 nC/m, 10 cm de hilo, punto a 1 cm
exacto = hilo_exacto(lam, L, rho)
print(round(exacto, 3))  # => 1762.604
for n in (100, 1000, 10000):
    print(n, f"{abs(hilo_numerico(lam, L, rho, n) / exacto - 1):.1e}")
```

```text
100 1.8e-06
1000 1.8e-08
10000 1.8e-10
```

Cada vez que multiplicas por 10 los trocitos, el error se divide por 100: la regla del punto medio converge con el cuadrado del tamaño del trocito (capítulo 2). Con cien trozos de 1 mm ya tienes cinco cifras, más de lo que dará nunca un componente real. (Con trozos del tamaño de la distancia ρ, en cambio, el error es grande: la suma solo converge bien cuando los trocitos son pequeños frente a la distancia a la que miras.)

Si el hilo es muy largo frente a ρ, el cociente (L/2)/√((L/2)² + ρ²) tiende a 1 y queda la fórmula del **hilo infinito**:

```text
E = λ / (2π·ε0·ρ)
```

que cae como 1/ρ, no como 1/r²: al alejarte, cada trocito está más lejos, pero ves más hilo. Es el campo alrededor del conductor interior de un coaxial (capítulo 8) y de un cable de alimentación, y la sección «Con el ordenador» calcula cuándo un hilo de verdad es lo bastante largo para tratarlo como infinito.

### El anillo y el disco

Un anillo de radio R con carga total Q, y un punto en su eje a una altura z. Todos los trocitos están a la misma distancia √(z² + R²), y sus componentes radiales se cancelan por simetría; queda la del eje:

```text
E = k · Q · z / (z² + R²)^(3/2)
```

En z = 0, el centro del anillo, el campo es nulo (los trocitos tiran en todas direcciones por igual); muy lejos, z ≫ R, la fórmula tiende a kQ/z², la de una carga puntual. Un disco de radio R con densidad σ es un montón de anillos concéntricos: se suman los anillos, cada uno con su carga dQ = σ·2πr·dr.

```python
def anillo(Q, R, z):
    return K * Q * z / (z * z + R * R) ** 1.5

def disco_numerico(sigma, R, z, n):
    dr = R / n
    return sum(anillo(sigma * 2 * math.pi * r * dr, r, z)
               for r in ((i + 0.5) * dr for i in range(n)))

def disco_exacto(sigma, R, z):
    return sigma / (2 * EPS0) * (1 - z / math.hypot(z, R))

sigma, R = 1e-6, 0.05              # 1 µC/m² en un disco de 5 cm de radio
for z in (0.001, 0.01, 0.05, 0.5):
    num, ex = disco_numerico(sigma, R, z, 1000), disco_exacto(sigma, R, z)
    print(z, round(ex), f"{abs(num / ex - 1):.0e}")
```

```text
0.001 55341 1e-04
0.01 45396 1e-06
0.05 16540 2e-07
0.5 280 4e-09
```

Mira los números de arriba abajo. Muy cerca del disco, a 1 mm, el campo es 55 341 V/m, casi σ/(2ε0) = 56 471 V/m; a medida que te alejas, cae, y a 50 cm (diez radios) da 280 V/m, casi los 282 V/m de una carga puntual con toda la carga del disco (σ·πR² = 7,85 nC). El error de la suma es mayor cuanto más cerca miras, por lo mismo que en el hilo: a 1 mm, los anillos de 0,05 mm de ancho ya no son tan pequeños frente a la distancia.

![Gráfica del campo en el eje de un disco cargado, dividido por σ/(2ε0), frente a la distancia z dividida por el radio R, de 0 a 3. La curva del disco, en azul, sale de 1 en z = 0 y cae suavemente hasta unos 0,05 en z = 3R. Una recta horizontal discontinua en 1 es el plano infinito. Una curva amarilla, la de una carga puntual con la misma carga total, kQ/z², se dispara hacia arriba cerca del disco y se junta con la del disco a partir de unas dos o tres veces el radio. Puntos sobre la curva azul marcan los resultados de la suma numérica de anillos, que caen encima de la fórmula.](figures/05-disk-axis.svg "Campo en el eje de un disco: cerca parece un plano infinito y lejos, una carga puntual")

### El plano

Si el disco crece hasta ser infinito (R → ∞), el cociente z/√(z² + R²) se anula y queda

```text
E = σ / (2·ε0)
```

**sin z**: el campo de un plano infinito no depende de la distancia. Suena raro, pero la gráfica lo explica: al alejarte, cada trocito está más lejos, pero ves más plano bajo el mismo ángulo, y las dos cosas se compensan exactamente. El plano infinito no existe, claro, y el disco dice cuánto vale la aproximación: mientras z sea pequeña frente a R, el error es z/R (a z = R/100, un 1 %).

Dos planos paralelos con +σ y −σ suman sus campos entre ellos (los dos apuntan de la placa positiva a la negativa) y los restan fuera (apuntan en sentidos contrarios): dentro queda σ/ε0 y fuera, nada. Es el condensador de placas paralelas, y de ahí sale el E = V/d de *Circuitos*. El capítulo 8 calcula su capacidad y cuánto se equivoca la fórmula en los bordes.

## El dipolo

Dos cargas iguales y opuestas, +q y −q, separadas una distancia d, forman un **dipolo**, y su **momento dipolar** es el vector **p** = q·**d**, que va de la negativa a la positiva (en C·m). Es la configuración más importante después de la carga puntual, por tres razones:

- La materia neutra está llena de dipolos: una molécula de agua tiene uno permanente, de unos 6,2·10⁻³⁰ C·m (1,85 debyes, con 1 D = 3,336·10⁻³⁰ C·m), y cualquier átomo se convierte en uno cuando un campo separa un poco su nube de electrones de su núcleo. De eso trata la polarización de un dieléctrico (capítulo 8).
- Una pista con su corriente de retorno, vista de lejos, es un dipolo, y así radia (capítulo 17 de *Diseño de placas*).
- La antena más simple, el dipolo elemental del capítulo 26, es un dipolo cuyas cargas oscilan.

Lejos del dipolo, a una distancia r ≫ d, las dos cargas casi se cancelan y el campo cae más deprisa que el de una carga suelta: como **1/r³**. En el eje del dipolo vale 2kp/r³ y en el plano perpendicular que pasa por su centro, kp/r³, apuntando en sentido contrario a **p**. Lo compruebas con la superposición exacta de las dos cargas:

```python
def campo(cargas, p):
    """Campo eléctrico (V/m) en p, suma del de cada carga (qi, ri)."""
    return fuerza_total(cargas, 1.0, p)      # fuerza sobre una carga de 1 C

q, d = 1e-9, 1e-3                  # 1 nC separadas 1 mm: p = 1e-12 C·m
dipolo = [(q, (d / 2, 0, 0)), (-q, (-d / 2, 0, 0))]
p_mom = q * d
for r in (2e-3, 5e-3, 2e-2):
    eje = campo(dipolo, (r, 0, 0))[0]
    perp = campo(dipolo, (0, r, 0))[0]
    print(r, round(eje / (2 * K * p_mom / r**3), 4), round(perp / (-K * p_mom / r**3), 4))
```

```text
0.002 1.1378 0.9131
0.005 1.0203 0.9852
0.02 1.0013 0.9991
```

A dos veces la separación, la aproximación se equivoca en un 14 % en el eje y en un 9 % en el plano perpendicular; a cinco veces, en un 2 %; a veinte, en una décima. El error cae como (d/r)²: es la siguiente corrección, la del cuadrupolo, que solo importa de cerca.

En un campo uniforme, un dipolo no nota fuerza neta (las fuerzas sobre +q y −q son iguales y opuestas), pero sí un **par** que tiende a alinearlo con el campo: **τ** = **p** × **E**. Es lo que hacen las moléculas de agua en un horno de microondas, solo que el campo da la vuelta 4900 millones de veces por segundo (2,45 GHz), las moléculas no consiguen seguirlo del todo, y lo que se queda por el camino es calor. Esa idea, que un material polar absorbe energía cuando el campo cambia demasiado deprisa para él, reaparece en las pérdidas de un dieléctrico (capítulo 21) y en la tangente de pérdidas del FR-4, que el mismo capítulo 21 calcula.

## Con el ordenador

La pregunta práctica de las fórmulas del hilo y del plano es siempre la misma: **¿cuándo vale la versión infinita?** Para el hilo, el cociente entre el campo del hilo finito y el del infinito, en la mediatriz, es (L/2)/√((L/2)² + ρ²), y depende solo de ρ/L. Se busca, por bisección, la distancia a la que el error llega al 1 %:

```python
def error_hilo(rho_L):
    """Error relativo de usar la fórmula del hilo infinito, en la mediatriz."""
    return 1 - 0.5 / math.hypot(0.5, rho_L)

lo, hi = 0.0, 1.0
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if error_hilo(mid) < 0.01 else (lo, mid)
print(round(lo, 4))  # => 0.0712
print(round(error_hilo(0.0712), 4))  # => 0.01
```

Cerca del centro de un hilo de 10 cm, la fórmula del hilo infinito vale con un 1 % hasta unos 7 mm. Pero eso es en la mediatriz: frente a un extremo, el hilo solo sigue por un lado y el campo baja casi a la mitad. Se ve sumando trocitos en un punto cualquiera, ya sin simetría, con la función `campo` de la sección anterior:

```python
def hilo_cargas(lam, L, n):
    dz = L / n
    return [(lam * dz, (0, 0, -L / 2 + (i + 0.5) * dz)) for i in range(n)]

hilo = hilo_cargas(1e-9, 0.1, 400)
infinito = 1e-9 / (2 * math.pi * EPS0 * 0.005)
for z in (0.0, 0.03, 0.05):
    e = campo(hilo, (0.005, 0, z))
    print(z, round(e[0] / infinito, 3), round(e[2] / infinito, 3) + 0.0)
```

```text
0.0 0.995 0.0
0.03 0.984 0.09
0.05 0.499 0.475
```

A 5 mm del hilo, en el centro, el campo es el del hilo infinito con un 0,5 % de error. A 2 cm del extremo, un 1,6 % menos y una componente a lo largo del hilo del 9 %. Justo frente al extremo, la componente perpendicular es la mitad (solo hay hilo por un lado) y aparece otra casi igual a lo largo del hilo: allí el campo ya no es radial. La lección sirve para todo el libro: las fórmulas cerradas valen lejos de los bordes, y en los bordes manda la geometría. El capítulo 8 lo verá en las placas de un condensador, y el capítulo 9 dará la herramienta para calcular cualquier geometría.

## Resumen

- La carga está **cuantizada** (múltiplos de e = 1,602176634·10⁻¹⁹ C, exacta desde 2019) y se **conserva**; lo segundo es una ley que está dentro de las ecuaciones de Maxwell y es el origen de la ley de nudos.
- **Coulomb**: F = k·q1·q2/r², con k = 1/(4πε0); el exponente 2 se ha comprobado hasta unas 3·10⁻¹⁶.
- **Superposición**: el campo de varias cargas es la suma vectorial de los campos de cada una. Es exacta en el vacío y un modelo (lineal) en los materiales.
- El **campo eléctrico** **E** = **F**/q0 existe en cada punto; una carga puntual crea kq/r²·r̂. Las **líneas de campo** salen de las positivas, entran en las negativas, no se cruzan y su densidad mide el campo.
- Distribuciones continuas: se suman trocitos dq = λdl, σdA o ρdV. Con la regla del punto medio, el error cae con el cuadrado del trocito.
- Fórmulas de referencia: hilo infinito λ/(2πε0ρ) (cae como 1/ρ), plano infinito σ/(2ε0) (no depende de la distancia), dos planos opuestos σ/ε0 dentro y 0 fuera.
- **Dipolo**: **p** = q**d**; lejos, el campo cae como 1/r³ (2kp/r³ en el eje); en un campo uniforme nota un par **p** × **E**.
- Las fórmulas infinitas valen lejos de los bordes: un hilo es «infinito» con un 1 % hasta ρ ≈ 0,07·L, cerca de su centro.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. El campo de un plano infinito no cambia con la distancia, pero el de una carga puntual cae como 1/r². ¿Cómo puede ser, si el plano está hecho de cargas puntuales?</summary>

Cada trocito del plano sí da un campo que cae como 1/r², pero al alejarte entran en juego más trocitos. Si estás a una altura z, las cargas que contribuyen de forma importante son las de un círculo de radio del orden de z bajo tus pies (las de más lejos llegan casi horizontales y su componente vertical es pequeña). Ese círculo tiene un área proporcional a z², y por tanto una carga proporcional a z², que está a una distancia del orden de z: el campo va como z²/z², constante. Alejarte por un factor 2 cuadruplica la carga que cuenta y divide por 4 el campo de cada trocito.

En un plano finito, de radio R, la compensación dura mientras el círculo que cuenta cabe en el plano, es decir, mientras z ≪ R. Cuando z se acerca a R ya no hay más plano que añadir y el campo empieza a caer, hasta acabar como el de una carga puntual (lo ves en la gráfica del disco).
</details>

<details class="ej" markdown="1">
<summary>2. Cuatro cargas en los vértices de un cuadrado de 2 cm de lado: +1 nC en dos vértices opuestos y −1 nC en los otros dos. Calcula el campo en el centro y en el punto medio de un lado. Antes de programarlo, ¿qué dice la simetría?</summary>

En el centro, cada carga tiene enfrente, a la misma distancia, otra del mismo signo; sus campos son iguales y opuestos, y el total es **cero**, sin hacer cuentas. En el punto medio de un lado, las dos cargas de ese lado son de signo contrario y sus campos (a 1 cm) se suman a lo largo del lado; las del lado opuesto, más lejos, añaden algo con componentes que hay que calcular:

```python
a = 0.02
cuadrado = [(1e-9, (0, 0, 0)), (-1e-9, (a, 0, 0)),
            (1e-9, (a, a, 0)), (-1e-9, (0, a, 0))]
centro = campo(cuadrado, (a / 2, a / 2, 0))
print([round(c, 6) for c in centro])  # => [0.0, 0.0, 0.0]
medio = campo(cuadrado, (a / 2, 0, 0))
print([round(c) for c in medio])  # => [163674, 0, 0]
print(round(2 * K * 1e-9 / (a / 2) ** 2))  # => 179751
```

Las dos cargas del lado darían 179 751 V/m; las del lado opuesto (a √5 cm) restan una parte, porque su par también es de signos alternos pero colocado al revés, y el total es 163 674 V/m a lo largo del lado, de la positiva a la negativa. La componente vertical se cancela por la simetría respecto a la mediatriz del lado. Comprobar con la simetría antes de fiarte de un programa detecta la mitad de los errores de signo.
</details>

<details class="ej" markdown="1">
<summary>3. El modelo de cuerpo humano de las descargas electrostáticas (capítulo 18 de *Diseño de placas*) es un condensador de 150 pF cargado a 8 kV. ¿Cuántos electrones de más o de menos lleva esa persona? Si esa carga estuviera concentrada en un punto, ¿qué campo habría a 30 cm? ¿Y si estuviera en la yema de un dedo, una esfera de 5 mm de radio?</summary>

La carga es Q = C·V = 1,2 µC, unos siete billones y medio de electrones, una parte ínfima de los que tiene el cuerpo:

```python
Q = 150e-12 * 8000
print(round(Q * 1e6, 2), f"{Q / E_CHARGE:.2e}")  # => 1.2 7.49e+12
print(f"{K * Q / 0.30**2:.2e}")  # => 1.20e+05
print(f"{K * Q / 0.005**2:.2e}")  # => 4.31e+08
```

A 30 cm, 120 kV/m: mucho, pero 25 veces menos que la ruptura del aire, y no salta nada. El tercer número es engañoso a propósito: la carga no está toda en la yema del dedo, sino repartida por todo el cuerpo, que es un conductor, y lo que decide si salta la chispa es el campo en la superficie del dedo cuando se acerca a otro conductor, no el de toda la carga metida en 5 mm. Ese reparto de la carga por la superficie de un conductor, y por qué se acumula en las puntas, es el tema del capítulo 6; la tensión de la que depende, la del capítulo 7. Aquí la lección es otra: el modelo de carga puntual solo vale lejos de la carga, a distancias grandes frente a su tamaño.
</details>
