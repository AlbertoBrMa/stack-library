# La corriente en los materiales

En la electrostática de los capítulos 5 a 10, las cargas estaban quietas y dentro de un conductor no había campo. Pero una pista que lleva un amperio no está en equilibrio: dentro del cobre hay un campo pequeño que empuja a los electrones. Antes del campo magnético de esas corrientes (capítulo 12), hace falta describir la corriente como algo que fluye por un volumen, con una densidad que cambia de un punto a otro.

Este capítulo es el puente. Vas a ver la **densidad de corriente J**, la **ley de Ohm en cada punto**, **J** = σ**E**, y de dónde sale la conductividad; la **ecuación de continuidad**, que es la conservación de la carga punto a punto y el porqué de la ley de nudos; el **tiempo de relajación**, que dice por qué un conductor no guarda carga dentro y un aislante la guarda horas; y cómo se calcula la resistencia de una forma que no es un hilo con la calculadora del capítulo 10, cambiando condensadores por resistencias. En la mesa medirás a cuatro hilos lo que cuenta el codo de una pista.

## La densidad de corriente

La corriente I de *Circuitos* (capítulo 2) es la carga que atraviesa por segundo la sección de un cable, pero no tiene por qué repartirse por igual: en una pista que gira se arrima a la esquina interior; a alta frecuencia, se va a la superficie (capítulo 21). Hace falta un vector en cada punto: la **densidad de corriente J**, en A/m², con la dirección del movimiento de la carga positiva y con un módulo igual a la corriente por unidad de área perpendicular.

La corriente que atraviesa una superficie es el **flujo** de **J** a través de ella, la integral de superficie del capítulo 2: se parte la superficie en trocitos de área dA con su normal **n̂**, se multiplica en cada uno **J**·**n̂** por dA y se suma.

I = ∫ **J**·**n̂** dA

Si **J** es uniforme y perpendicular a una sección A, queda I = J·A. Si los portadores tienen carga q, hay n por metro cúbico y se mueven con una velocidad media **v**, la carga que cruza por segundo un área A perpendicular es la de los que caben en un cilindro de base A y longitud v: **J** = n·q·**v**.

### Lo despacio que van los electrones

Esa fórmula da una sorpresa. En el cobre hay más o menos un electrón libre por átomo, y los átomos se cuentan con la densidad, la masa molar y el número de Avogadro:

```python
import math

E_CHARGE = 1.602176634e-19       # C
N_AVOGADRO = 6.02214076e23       # 1/mol, exacta
DENSIDAD_CU, MOLAR_CU = 8960.0, 63.546e-3     # kg/m³ y kg/mol
RHO_CU = 1.72e-8                 # ohm·m a 20 °C, la de Diseño de placas

n_cu = DENSIDAD_CU / MOLAR_CU * N_AVOGADRO
print(f"{n_cu:.3e} electrones/m³")  # => 8.491e+28 electrones/m³
j = 1.0 / 1e-6                   # 1 A por un hilo de 1 mm²
v_deriva = j / (n_cu * E_CHARGE)
print(round(v_deriva * 1e3, 4), "mm/s")  # => 0.0735 mm/s
print(round(1 / v_deriva / 3600, 1), "horas para recorrer un metro")  # => 3.8 horas para recorrer un metro
print(round(j * RHO_CU * 1e3, 1), "mV/m de campo dentro del cobre")  # => 17.2 mV/m de campo dentro del cobre
```

Con un amperio por milímetro cuadrado, los electrones avanzan a unas siete centésimas de milímetro por segundo: casi cuatro horas por metro de cable. Y sin embargo la lámpara se enciende al instante, porque lo que viaja deprisa no son los electrones, sino el **campo** que los empuja, que recorre el cable casi a la velocidad de la luz (capítulo 23); en cuanto llega, todos empiezan a moverse a la vez, como el agua de una manguera llena. La energía ni siquiera viaja por dentro del cobre, sino por el espacio de alrededor (capítulo 18).

La última línea es el campo que hace falta dentro del cobre para mover ese amperio: 17 mV por metro. Es pequeño, pero no cero: la electrostática decía que dentro de un conductor el campo es nulo, y eso vale en equilibrio, cuando no circula corriente.

## La ley de Ohm en cada punto

¿Qué relación hay entre el campo y la corriente que provoca? En la mayoría de los conductores, a temperatura constante y con campos no muy grandes, es de proporcionalidad:

**J** = σ**E**

con σ la **conductividad**, en siemens por metro (S/m), la inversa de la resistividad. Es la **ley de Ohm local**: integrándola en un hilo de longitud L y sección A, la tensión es E·L, la corriente σ·E·A y su cociente R = L/(σ·A), la fórmula del capítulo 3 de *Circuitos*.

Es **un modelo del material, no una ley** como la de Gauss. Lo cumplen muy bien los metales y las disoluciones; no, los semiconductores a campos intensos (la velocidad de los portadores se satura), un gas ionizado o un diodo. En un material anisótropo, σ depende de la dirección y **J** ni siquiera es paralela a **E**.

### De dónde sale la conductividad

El modelo más sencillo que la explica es el de **Drude** (Paul Drude, 1900). Un electrón libre se acelera con el campo, F = −e·E, durante un tiempo medio τ, hasta que choca con una imperfección de la red (un átomo que vibra, una impureza, un borde de grano) y pierde su velocidad dirigida. Su velocidad media es la aceleración por el tiempo entre choques, e·E·τ/m, y con **J** = n·e·**v**:

σ = n·e²·τ/m

Con la conductividad medida y la densidad de electrones de antes, sale cuánto dura ese vuelo libre:

```python
M_ELECTRON = 9.1093837139e-31    # kg, CODATA 2022
sigma_cu = 1 / RHO_CU
tau = sigma_cu * M_ELECTRON / (n_cu * E_CHARGE**2)
print(round(sigma_cu / 1e7, 2), "·10⁷ S/m;", round(tau * 1e15, 1), "fs entre choques")  # => 5.81 ·10⁷ S/m; 24.3 fs entre choques
movilidad = E_CHARGE * tau / M_ELECTRON
print(round(movilidad * 1e4, 1), "cm²/(V·s)")  # => 42.7 cm²/(V·s)
recorrido = 1.57e6 * tau         # con la velocidad de Fermi del cobre, unos 1,57·10⁶ m/s
print(round(recorrido * 1e9), "nm")  # => 38 nm
```

Unos 24 femtosegundos entre choque y choque. La **movilidad**, la velocidad por unidad de campo, sale en 43 cm²/(V·s), treinta veces menos que la de los electrones en el silicio: el cobre conduce bien porque tiene muchísimos electrones, no porque se muevan con facilidad. Entre choques, un electrón recorre unos 40 nm (a la velocidad de Fermi, la de su movimiento cuántico, no a la de deriva), y por eso las pistas de los chips, de pocas decenas de nanómetros, tienen más resistividad que el cobre macizo: los electrones chocan con las paredes. El modelo de Drude es clásico y acierta en parte por suerte (la física correcta es cuántica), pero σ = n·e²·τ/m sobrevive en la teoría buena.

La temperatura entra por τ: cuanto más vibra la red, más choques. De ahí el coeficiente positivo del cobre, un 0,393 % por grado, que usaba el capítulo 7 de *Diseño de placas*.

## La conservación de la carga: la ecuación de continuidad

La carga ni se crea ni se destruye (capítulo 5). Escrito para un volumen cualquiera: la corriente que sale por su superficie es lo que disminuye la carga de dentro.

∮ **J**·**n̂** dA = −dQ_dentro/dt

Y como en el capítulo 3, el teorema de la divergencia convierte el flujo por una superficie cerrada en la integral de la divergencia por el volumen. Para un volumen pequeñísimo alrededor de un punto queda la versión local, la **ecuación de continuidad**:

∇·**J** = −∂ρ/∂t

En palabras: donde la corriente «brota» (∇·**J** > 0) la carga disminuye, y donde converge, se acumula. Es una **ley** en el sentido fuerte, y de hecho está dentro de las ecuaciones de Maxwell (capítulo 18).

Si nada cambia con el tiempo (corriente continua), ∂ρ/∂t = 0 y queda ∇·**J** = 0: la corriente no brota ni desaparece en ningún punto. Aplícalo a una superficie cerrada que rodee un nudo de un circuito: el flujo total de **J** es cero, es decir, la suma de las corrientes que salen por los cables es cero. **Es la ley de nudos de Kirchhoff** (capítulo 7 de *Circuitos*), que no es un postulado de la teoría de circuitos, sino la conservación de la carga en régimen estacionario.

Si las corrientes cambian, Kirchhoff solo vale si dentro de la superficie no se acumula carga. Rodea una placa de un condensador que se carga: entra corriente y no sale ninguna. La teoría de circuitos lo esquiva rodeando el condensador entero (sus dos placas tienen cargas opuestas) y tratándolo como un componente con i = C·dv/dt; el capítulo 18 resuelve el fondo del problema con la **corriente de desplazamiento**.

## El tiempo de relajación: por qué un conductor no guarda carga dentro

Junta la continuidad, la ley de Ohm y la ley de Gauss en un material de conductividad σ y permitividad ε. Si en un punto hay una carga ρ, la ley de Gauss dice que el campo brota de ella, ∇·**E** = ρ/ε; la ley de Ohm, que la corriente brota igual, ∇·**J** = σ·∇·**E** = σρ/ε; y la continuidad, que esa corriente se lleva la carga:

∂ρ/∂t = −(σ/ε)·ρ  →  ρ(t) = ρ(0)·e^(−t/τ),  τ = ε/σ

La carga que metas dentro de un material **se va a su superficie** (no desaparece: se mueve hasta allí) con una constante de tiempo, el **tiempo de relajación**, que solo depende del material:

```python
EPS0 = 8.8541878188e-12
materiales = [                              # (nombre, εr, σ en S/m)
    ("cobre", 1.0, sigma_cu),
    ("agua de mar", 80.0, 5.0),             # σ de unos 5 S/m: depende de la sal y de la temperatura
    ("agua ultrapura", 78.0, 1 / 1.82e5),   # 18,2 MΩ·cm, el límite del agua sin iones
    ("aislante de 1e14 Ω·m", 4.0, 1e-14),   # hipótesis de orden de magnitud
]
for nombre, er, sigma in materiales:
    print(f"{nombre:22} {er * EPS0 / sigma:.2e} s")
```

```text
cobre                  1.52e-19 s
agua de mar            1.42e-10 s
agua ultrapura         1.26e-04 s
aislante de 1e14 Ω·m   3.54e+03 s
```

El número del cobre no hay que tomarlo al pie de la letra: es mucho menos que los 24 fs entre choques, y a esas escalas una σ constante ya no vale; en realidad los electrones se reorganizan en femtosegundos, oscilando y amortiguándose. La conclusión es la misma: dentro de un metal no hay carga neta (lo que el capítulo 6 daba por hecho). El agua de mar es un conductor a frecuencias de radio; el agua pura, un dieléctrico por encima de unos pocos kilohercios.

Y en un buen aislante, **una hora**. Es la física de la electricidad estática: la carga de un plástico frotado no tiene por dónde irse, y cuando encuentra un camino (tu dedo, la patilla de un chip), sale de golpe: la descarga del capítulo 18 de *Diseño de placas*. Por eso las bolsas antiestáticas no son de un aislante perfecto, sino de un material **disipativo**, que deja escapar la carga en fracciones de segundo sin dejar pasar una corriente peligrosa.

## La resistencia de lo que no es un hilo

La fórmula R = ρ·L/A supone que la corriente es uniforme en toda la sección. En un codo, en un ensanchamiento o entre dos vías de un plano de masa no lo es, y hace falta calcular cómo se reparte. Con corriente continua, ∇·**J** = 0 y **J** = σ**E** = −σ∇V, así que

∇·(σ∇V) = 0

Es **la misma ecuación** que la de los dieléctricos del capítulo 10, ∇·(ε∇V) = 0, con σ en lugar de ε, y los contornos se corresponden: los electrodos son conductores a tensión fija, y el borde de un conductor rodeado de aislante es un borde sin corriente, ∂V/∂n = 0. La calculadora del capítulo 10 sirve tal cual, leyendo «conductancia» donde ponía «condensador»: el SOR hace el análisis nodal de una red de resistencias, y la corriente de un electrodo es la carga que calculaba allí.

La analogía tiene una consecuencia exacta y bonita. Si llenas el espacio entre dos electrodos con un material de permitividad ε y conductividad σ, su capacidad C es proporcional a ε y su conductancia G a σ, con el **mismo** factor geométrico, porque resuelven la misma ecuación. Así que

R·C = ε/σ

sea cual sea la forma de los electrodos: un condensador se descarga a través de su dieléctrico con la constante de tiempo de relajación del material. Por eso muchas hojas de condensadores dan la resistencia de aislamiento como un producto R·C en MΩ·µF (segundos): es una propiedad del dieléctrico, no del tamaño. Y del coaxial del capítulo 8 sale sin otra cuenta su conductancia de fugas, G′ = 2πσ/ln(b/a).

### La lámina de cobre y los cuadrados

Una pista es una lámina, muy fina (35 µm) frente a su anchura: el problema es de dos dimensiones. Un cuadrado de lámina de lado a y grueso t vale ρ·a/(a·t) = ρ/t, sea cual sea a: es la **resistencia de lámina** R□ del capítulo 7 de *Diseño de placas*, unos 0,49 mΩ con 35 µm, y una pista recta de L por w son L/w cuadrados en serie.

Para la lámina, la red se simplifica: celdas cuadradas iguales, de cobre o de nada, y cada tramo conduce medio cuadrado por cada celda de cobre que toca (su cara es media celda a cada lado). Esta versión lo lleva todo en diccionarios, sin la precomputación del capítulo 10, para que se lea de un vistazo; es más lenta, pero basta para unos miles de nodos:

```python
def resolver_lamina(nx, ny, cobre, fijos, omega=1.9, tol=1e-9, max_iter=100_000):
    """Lámina de nx x ny celdas cuadradas; cobre(i, j) dice si la celda (i, j) es de cobre.

    Los nodos están en las esquinas de las celdas. Devuelve los potenciales de los nodos y,
    para cada nodo, sus vecinos con la conductancia que los une, en unidades de 1/R□.
    """
    def conductancia(a, b):
        (i, j), (k, l) = a, b
        if j == l:                                  # tramo horizontal: celdas de abajo y de arriba
            celdas = [(min(i, k), j - 1), (min(i, k), j)]
        else:                                       # tramo vertical: celdas de la izquierda y la derecha
            celdas = [(i - 1, min(j, l)), (i, min(j, l))]
        return sum(0.5 for c in celdas if 0 <= c[0] < nx and 0 <= c[1] < ny and cobre(*c))

    v = {(i, j): 0.0 for i in range(nx + 1) for j in range(ny + 1)}
    v.update(fijos)
    red = {}
    for nodo in v:
        i, j = nodo
        cerca = [b for b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)) if b in v]
        red[nodo] = [(b, g) for b in cerca if (g := conductancia(nodo, b)) > 0]
    libres = [(n, [(b, g / sum(c for _, c in red[n])) for b, g in red[n]])
              for n in v if n not in fijos and red[n]]
    for pasada in range(1, max_iter + 1):
        cambio = 0.0
        for n, pesos in libres:
            paso = omega * (sum(v[b] * p for b, p in pesos) - v[n])
            v[n] += paso
            cambio = max(cambio, abs(paso))
        if cambio < tol:
            return v, red, pasada
    raise RuntimeError("no converge")


def corriente(v, red, electrodo):
    """Corriente que sale de los nodos del electrodo (en tensión/R□): Kirchhoff en su borde."""
    dentro = set(electrodo)
    return sum(g * (v[n] - v[b]) for n in dentro for b, g in red[n] if b not in dentro)


def recta(largo, ancho):
    entrada = {(0, j): 1.0 for j in range(ancho + 1)}
    salida = {(largo, j): 0.0 for j in range(ancho + 1)}
    v, red, _ = resolver_lamina(largo, ancho, lambda i, j: True, entrada | salida)
    return 1 / corriente(v, red, entrada)               # en cuadrados, con 1 V aplicado


print(round(recta(10, 2), 6), round(recta(30, 3), 6))  # => 5.0 10.0
```

Una pista de 10 × 2 celdas son 5 cuadrados y una de 30 × 3, diez, como debe ser: la lámina recta no tiene sorpresas, y el resultado no depende de cuántas celdas uses por cuadrado. Las sorpresas están en las esquinas.

## Con el ordenador: cuántos cuadrados vale una esquina

El capítulo 7 de *Diseño de placas* decía que una esquina de 90° vale «algo más de medio cuadrado, un valor habitual es 0,56». Ahora puedes calcularlo con una pista en L de anchura w y brazos de 5w medidos por fuera: lejos del codo la corriente es uniforme y cada brazo aporta sus 4 cuadrados entre el extremo y la esquina, así que lo que sobre de 8 es lo que vale el cuadrado de la esquina. La esquina interior es singular (el campo, en una esquina afilada, no tiene límite), y el error baja más despacio que en la caja del capítulo 9:

La esquina interior es un punto singular: la corriente gira alrededor de él y el campo, en una esquina perfectamente afilada, crece sin límite. Así que la rejilla tiene que ser cada vez más fina para seguirla, y el error baja más despacio que en la caja del capítulo 9:

```python
def ele(w, brazo):
    """Pista en L: brazo horizontal abajo, vertical a la derecha; brazos de 'brazo' celdas por fuera."""
    def cobre(i, j):
        return (j < w or i >= brazo - w) and i < brazo and j < brazo
    entrada = {(0, j): 1.0 for j in range(w + 1)}
    salida = {(i, brazo): 0.0 for i in range(brazo - w, brazo + 1)}
    omega = 2 / (1 + math.sin(math.pi / (2 * brazo)))     # el camino mide unas 2·brazo celdas
    v, red, _ = resolver_lamina(brazo, brazo, cobre, entrada | salida, omega)
    return v, red, 1 / corriente(v, red, entrada)


esquinas = {}
for w in (8, 16, 24):
    esquinas[w] = ele(w, 5 * w)[2] - 8
    print(w, round(esquinas[w], 4))
p = 4 / 3                         # el error de la esquina baja como h^(4/3)
a = (esquinas[24] - esquinas[16]) / (16**-p - 24**-p)
print(round(esquinas[24] + a * 24**-p, 3))  # => 0.559
```

```text
8 0.5386
16 0.5506
24 0.554
```

Con 8 celdas por anchura, 0,539; con 24, 0,554; extrapolando, **0,559**, el 0,56 de *Diseño de placas*. El exponente no es un capricho: cerca de una esquina interior de 90°, el potencial crece como r^(2/3), el campo como r^(−1/3), y con esa singularidad el error de la resistencia baja como h^(4/3) (las diferencias, 0,0120 y 0,0034, están en esa proporción).

![Pista de cobre en forma de L vista desde arriba: un brazo horizontal abajo, por cuyo extremo izquierdo entra la corriente, y un brazo vertical a la derecha, por cuyo extremo de arriba sale. Dentro de la pista hay equipotenciales grises que cruzan los brazos de lado a lado, rectas y equidistantes lejos del codo, y que en el codo se abren en abanico desde la esquina interior. Las líneas de corriente, azules y con flechas, siguen los brazos paralelas a los bordes y en el codo giran apretándose contra la esquina interior, mientras la esquina exterior queda casi sin corriente. La esquina interior está marcada como el punto más caliente, y la exterior como una zona muerta.](figures/11-l-bend-current.svg "La corriente en un codo de 90°: se aprieta en la esquina interior y deja muerta la exterior")

La figura explica por qué la esquina vale **menos** de un cuadrado entero: la corriente atajaría por la esquina interior, y el cobre de la esquina exterior apenas trabaja. Si contaras el cuadrado de la esquina como uno normal en uno de los brazos, te pasarías un 44 % en ese cuadrado.

### Dónde se calienta

La potencia por unidad de volumen en un conductor es **J**·**E**; con la ley de Ohm, p = σE² = J²/σ, en W/m³: la **ley de Joule** en cada punto, cuya integral es I²R. Compara la celda de la esquina interior con una del brazo, y comprueba que la potencia de todos los tramos de la red es V·I:

```python
def potencia_celdas(v, nx, ny, cobre):
    """Potencia de cada celda de cobre, en V²/R□, con el campo medio de sus cuatro esquinas."""
    p = {}
    for i in range(nx):
        for j in range(ny):
            if cobre(i, j):
                ex = (v[(i + 1, j)] - v[(i, j)] + v[(i + 1, j + 1)] - v[(i, j + 1)]) / 2
                ey = (v[(i, j + 1)] - v[(i, j)] + v[(i + 1, j + 1)] - v[(i + 1, j)]) / 2
                p[(i, j)] = ex * ex + ey * ey
    return p


for w in (8, 16):
    v, red, cuadrados = ele(w, 5 * w)
    p = potencia_celdas(v, 5 * w, 5 * w, lambda i, j: j < w or i >= 4 * w)
    caliente = max(p, key=p.get)
    total = sum(g * (v[n] - v[b]) ** 2 for n in red for b, g in red[n]) / 2   # cada tramo, una vez
    print(w, caliente == (4 * w - 1, w - 1), round(p[caliente] / p[(w, w // 2)], 2),
          abs(total * cuadrados - 1) < 1e-6)
```

```text
8 True 3.3 True
16 True 5.21 True
```

La celda más caliente es la de la esquina interior: tres veces la potencia de una del brazo con 8 celdas por anchura y cinco con 16. La cifra crece al afinar, porque σE² va como r^(−2/3) y en una esquina afilada es infinita, aunque la potencia total es finita (el `True` del final: I²R calculado de dos maneras). En la realidad el grabado redondea las esquinas y el calor se reparte, así que un codo no se quema en un uso normal; pero es donde empieza a fallar una pista sobrecargada y donde la **electromigración** (el arrastre de átomos de metal por los electrones) abre grietas en las pistas de un chip.

## En la mesa: el codo de una pista, a cuatro hilos

Vas a medir cuántos cuadrados vale una esquina. Son miliohmios, así que el ohmímetro no sirve (mide sus puntas y contactos, cien veces más); hace falta la **medida a cuatro hilos** (Kelvin) del capítulo 7 de *Diseño de placas*: la corriente entra por los extremos y el voltímetro mide entre dos puntos interiores, por los que no circula corriente apreciable.

**Material**: un trozo de placa virgen de FR-4 de una cara con cobre de 35 µm (una onza), de unos 7 × 7 cm; un cúter y una regla metálica para recortar la pista (o una placa grabada con ese dibujo); una fuente de laboratorio con límite de corriente; un multímetro con escala de 200 mV, mejor de 4½ dígitos (10 µV de resolución); cables y un soldador.

**Montaje**: recorta en el cobre una pista en L de 5 mm de anchura, con brazos de 60 mm medidos por fuera, aislándola del resto con cortes que lleguen al FR-4. Suelda los cables de corriente a todo el ancho de cada extremo, para que la corriente entre repartida, y tres hilos finos de tensión en el eje de la pista: **A**, en el brazo horizontal a 10 mm de su extremo; **C**, en el mismo brazo a 35 mm, y **B**, en el brazo vertical a 10 mm de su extremo.

![Vista en planta del montaje de cuatro hilos. Una pista de cobre en L de 5 mm de ancho, con dos brazos de 60 mm medidos por fuera: uno horizontal abajo y otro vertical a la derecha. Una fuente de laboratorio en modo de corriente constante, a 2 A, se conecta con dos cables gruesos a los extremos de los brazos, soldados a todo su ancho: entra por el extremo izquierdo del brazo horizontal y sale por el extremo de arriba del vertical. Sobre el eje de la pista hay tres puntos de medida soldados con hilos finos: A, en el brazo horizontal a 10 mm del extremo; C, en el mismo brazo a 35 mm del extremo; y B, en el brazo vertical a 10 mm del extremo. Un voltímetro se conecta entre A y C, y otra vez entre A y B. Las cotas indican que entre A y C hay 25 mm de pista recta, cinco cuadrados, y entre A y B, nueve cuadrados de cada brazo y la esquina.](figures/11-four-wire.svg "La medida a cuatro hilos: la corriente entra por los extremos y el voltímetro mide entre puntos interiores")

**Medida**: fuente en corriente constante a 2,00 A, con el límite de tensión a 1 V (la pista tiene unos 11 mΩ), y mide V_AC y V_AB. La pista se calienta unas décimas de grado (IPC-2221, capítulo 7 de *Diseño de placas*), pero mide enseguida y sin tocar el cobre con los dedos.

**Valores esperados**: entre A y C hay 25 mm de pista recta, cinco cuadrados; entre A y B, 45 mm de cada brazo hasta el cuadrado de la esquina (nueve cuadrados cada uno) más la esquina. La red con celdas de 0,5 mm (diez por anchura) da:

```python
R_CUADRADO = RHO_CU / 35e-6           # ohmios por cuadrado del cobre de 35 µm
ANCHO, BRAZO = 10, 120                # en celdas de 0,5 mm: 5 mm y 60 mm
A, C, B = (20, 5), (70, 5), (115, 100)


def pista(corte=frozenset()):
    def cobre(i, j):
        return (i, j) not in corte and (j < ANCHO or i >= BRAZO - ANCHO) and i < BRAZO and j < BRAZO
    entrada = {(0, j): 1.0 for j in range(ANCHO + 1)}
    salida = {(i, BRAZO): 0.0 for i in range(BRAZO - ANCHO, BRAZO + 1)}
    omega = 2 / (1 + math.sin(math.pi / (2 * BRAZO)))
    v, red, _ = resolver_lamina(BRAZO, BRAZO, cobre, entrada | salida, omega)
    amperios_por_voltio = corriente(v, red, entrada) / R_CUADRADO
    escala = 2.0 / amperios_por_voltio                     # tensión de entrada para 2 A
    return {p: v[p] * escala for p in (A, B, C)}, 1 / corriente(v, red, entrada)


tension, cuadrados = pista()
v_ac, v_ab = tension[A] - tension[C], tension[A] - tension[B]
print(round(R_CUADRADO * 1e3, 3), "mΩ/□;", round(cuadrados, 2), "cuadrados en total")  # => 0.491 mΩ/□; 22.54 cuadrados en total
print(round(v_ac * 1e3, 2), "mV;", round(v_ab * 1e3, 2), "mV")  # => 4.91 mV; 18.23 mV
print(round(5 * v_ab / v_ac - 18, 2), "cuadrados en la esquina")  # => 0.54 cuadrados en la esquina
```

Unos 4,9 mV entre A y C y 18,2 mV entre A y B. Con diez celdas por anchura, la red da 0,54 cuadrados en la esquina en lugar de 0,559: un 0,1 % de V_AB. No esperes esos milivoltios exactos: el grueso del cobre puede variar un 10 %, el ancho recortado a mano tendrá unas décimas de milímetro de error, y la resistividad sube un 0,39 % por grado sobre los 20 °C. Un ±15 % es razonable.

Lo que sí se mide bien es el **cociente** V_AB/V_AC: el grueso, la temperatura y la resistividad se cancelan. V_AC calibra la R□ de **tu** placa (R□ = V_AC/(5·I)) y 5·V_AB/V_AC es el número de cuadrados entre A y B; restando los 18 de los brazos sale la esquina. Lo que limita es la posición de los puntos: medio milímetro de error en uno es una décima de cuadrado. Si mides la esquina entre 0,4 y 0,7, el montaje está bien.

## Avería

Una compañera ha hecho el montaje y mide, a 2,00 A, V_AC = 4,92 mV, como se esperaba, pero V_AB = 20,3 mV, un 11 % más de lo previsto. Ha repetido la medida, con el mismo resultado; con el multímetro en ohmios, entre los extremos de la pista lee lo mismo que con las puntas juntas. Mira la pista y no ve nada raro.

<details class="ej" markdown="1">
<summary>¿Qué le pasa a la pista y cómo lo localizas?</summary>

Que V_AC salga bien descarta todo lo que afecta a la pista entera: el grueso del cobre, la temperatura, la calibración de la fuente y del multímetro. El exceso está **entre C y B**, en el tramo que incluye el codo: unos 2 mV de más, que a 2 A con 0,49 mΩ/□ son unos dos cuadrados extra. Algo estrecha la pista en ese tramo.

Para encontrarlo, deja una punta del voltímetro en A y recorre el eje de la pista con la otra cada 5 mm: la tensión debe subir en escalones de casi 1 mV (uno por cuadrado), algo menor en la esquina. Donde haya un salto de más está el defecto: aquí, justo antes del codo. Con una lupa se ve un corte del cúter que entró al recortar la esquina interior y dejó un puente de 1 mm. La red lo confirma, con un corte de 0,5 mm de ancho y 4 mm de profundidad desde el borde interior:

```python
corte = frozenset((108, j) for j in range(2, ANCHO))     # deja 1 mm de cobre junto al borde exterior
tension, cuadrados = pista(corte)
print(round((tension[A] - tension[C]) * 1e3, 2), "mV;", round((tension[A] - tension[B]) * 1e3, 1), "mV")  # => 4.91 mV; 20.3 mV
print(round(cuadrados - 22.54, 1), "cuadrados de más")  # => 2.1 cuadrados de más
```

Un corte de medio milímetro que deja 1 mm añade unos dos cuadrados: el puente en sí es medio cuadrado, y el resto es lo que le cuesta a la corriente apretarse para entrar y salir de él. Ese puente es, además, el punto más caliente de la pista.

El ohmímetro no lo vio porque la pista vale unos 11 mΩ y 1 mΩ más es invisible al lado de las décimas de ohmio de las puntas: a dos hilos solo se detecta una pista **rota**, no una **dañada**. Es el defecto (una pista mordida por el grabado, una grieta por flexión) que pasa la prueba de continuidad y luego se calienta o falla con la corriente de trabajo.
</details>

## Resumen

- La **densidad de corriente J** (A/m²) describe cómo se reparte la corriente en un volumen; la corriente por una superficie es su flujo. **J** = n·q·**v**: en el cobre, 1 A/mm² son 0,07 mm/s de deriva. Lo rápido es el campo, no los electrones.
- **J** = σ**E** es la ley de Ohm en cada punto: un modelo del material (lineal, isótropo), no una ley. En el modelo de Drude, σ = n·e²·τ/m: en el cobre, 24 fs entre choques y unos 40 nm de recorrido libre.
- La **continuidad**, ∇·**J** = −∂ρ/∂t, es la conservación de la carga punto a punto. En régimen estacionario, ∇·**J** = 0 es la ley de nudos de Kirchhoff; con cargas que se acumulan (un condensador) hace falta la corriente de desplazamiento (capítulo 18).
- La carga dentro de un material se va a su superficie con el **tiempo de relajación** τ = ε/σ: instantáneo en un metal, 0,1 ns en el agua de mar, una hora en un buen aislante (la electricidad estática).
- Con corriente continua, ∇·(σ∇V) = 0: la misma ecuación que la de los dieléctricos, así que la calculadora del capítulo 10 sirve con conductancias en lugar de capacidades. Para los mismos electrodos, R·C = ε/σ.
- Una lámina de cobre se mide en **cuadrados** (R□ = ρ/t, 0,49 mΩ con 35 µm). Una esquina de 90° vale **0,56 cuadrados**: la corriente se aprieta en la esquina interior, donde el campo y la potencia σE² se disparan.
- Los miliohmios se miden **a cuatro hilos**; el cociente entre dos tramos de la misma pista no depende del grueso ni de la temperatura.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un nudo de una placa se unen tres pistas. Por dos entran 1,0 A y 0,5 A, en continua. ¿Cuánto sale por la tercera? Y si el nudo es una isla de cobre grande, de 1 cm², a 1,6 mm del plano de masa, y la corriente de las dos que entran sube de golpe, ¿sigue valiendo la respuesta en cada instante?</summary>

En continua, ∇·**J** = 0 y la corriente total que sale de cualquier superficie cerrada que rodee el nudo es cero: salen 1,5 A por la tercera. Es Kirchhoff.

Cuando las corrientes cambian, la continuidad dice que la diferencia entre lo que entra y lo que sale es lo que se acumula dentro: i_entra − i_sale = dQ/dt. La isla de cobre es la placa de un condensador con el plano de masa; con el FR-4 de la placa de dos capas de *Diseño de placas* (εr = 4,5 y 1,53 mm), ε0·εr·A/d:

```python
c_isla = EPS0 * 4.5 * 1e-4 / 1.53e-3
print(round(c_isla * 1e12, 2), "pF")  # => 2.6 pF
```

Unos 2,6 pF. Para que la isla cambie 1 V en 1 ns, tiene que quedarse 2,6 pC en ese nanosegundo: una diferencia de 2,6 mA entre lo que entra y lo que sale. Frente a 1,5 A, una parte en seiscientas: Kirchhoff sigue valiendo muy bien porque la capacidad del nudo es pequeña. Es la hipótesis de la teoría de circuitos (capítulo 1): las capacidades parásitas se desprecian, o se dibujan aparte, y cada nudo vuelve a cumplir la ley de nudos.
</details>

<details class="ej" markdown="1">
<summary>2. Con `resolver_lamina`, calcula cuántos cuadrados vale una pista que pasa de 4w a w de anchura de golpe (un escalón centrado, como la salida de un pad hacia una pista estrecha). Usa w = 4 celdas, 6w de pista ancha y 6w de estrecha.</summary>

Lejos del escalón, la corriente es uniforme: la parte ancha aporta su longitud entre su anchura, y la estrecha lo mismo. Lo que sobre es lo que añade la transición:

```python
def escalon(w):
    ancho, largo = 4 * w, 12 * w
    def cobre(i, j):
        return i < 6 * w or 3 * w // 2 <= j < 3 * w // 2 + w      # ancho a la izquierda, estrecho centrado
    entrada = {(0, j): 1.0 for j in range(ancho + 1)}
    salida = {(largo, j): 0.0 for j in range(3 * w // 2, 3 * w // 2 + w + 1)}
    v, red, _ = resolver_lamina(largo, ancho, cobre, entrada | salida, 1.9)
    return 1 / corriente(v, red, entrada) - (6 * w / ancho + 6 * w / w)


print(round(escalon(4), 2), round(escalon(8), 2))  # => 0.29 0.31
```

Unos 0,3 cuadrados de más (0,29 con 4 celdas por anchura y 0,31 con 8: sube un poco al afinar, por las dos esquinas afiladas del escalón, igual que en el codo). La corriente, que en la parte ancha va repartida, tiene que concentrarse para entrar en la estrecha, y lo empieza a hacer antes del escalón: es casi un tercio de cuadrado de pista estrecha de más. En una pista larga es despreciable, pero en una conexión corta de potencia con varios cambios de anchura (pad, pista, vía, pad) cada transición suma, y las dos esquinas del escalón son, como la del codo, los puntos más calientes.
</details>

<details class="ej" markdown="1">
<summary>3. Un condensador cerámico de 100 nF tiene en su hoja una resistencia de aislamiento de «500 MΩ·µF». Lo cargas a 5 V y lo dejas desconectado. ¿Cuánto tarda en perder la mitad de su tensión por sus propias fugas? ¿Y uno de 10 µF de la misma serie?</summary>

El producto R·C es una constante de tiempo: 500 MΩ·µF = 500·10⁶ Ω · 10⁻⁶ F = 500 s, para cualquier capacidad de la serie, porque R·C = ε/σ depende solo del dieléctrico. La tensión cae como e^(−t/RC), y la mitad se pierde en RC·ln 2:

```python
rc = 500e6 * 1e-6
print(round(rc * math.log(2)), "s")  # => 347 s
print(round(rc / 100e-9 / 1e9), "GΩ para 100 nF;", round(rc / 10e-6 / 1e6), "MΩ para 10 µF")  # => 5 GΩ para 100 nF; 50 MΩ para 10 µF
```

Unos seis minutos para los dos: el de 10 µF tiene cien veces menos resistencia de aislamiento (50 MΩ frente a 5 GΩ), pero también cien veces más carga que perder. En la práctica, las hojas suelen dar el aislamiento como «el menor de» un valor en ohmios y un producto R·C, porque en los condensadores pequeños la fuga por la superficie y el encapsulado (que no escala con la capacidad) acaba mandando sobre la del dieléctrico. Y si mides la tensión con un multímetro de 10 MΩ de entrada, la constante de tiempo pasa a ser la de esos 10 MΩ: con 100 nF, un segundo. La medida descarga el condensador mucho más deprisa que sus fugas.
</details>
