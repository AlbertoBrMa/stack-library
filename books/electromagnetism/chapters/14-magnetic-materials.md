# Materiales magnéticos

Hasta aquí, las corrientes estaban en el vacío. Pero las bobinas tienen núcleos de ferrita, los motores, chapas de acero, y un imán de neodimio pega una nota a la nevera sin ningún cable. *Máquinas eléctricas* (capítulo 2) trató todo eso con dos datos de la hoja del material: una permeabilidad relativa μr de miles y una curva B-H que se tumba al saturarse. Funcionaba, pero quedaban preguntas en el aire. ¿Por qué el hierro multiplica el campo por miles y el aluminio no? ¿Qué es **H**, y por qué hace falta además de **B**? ¿Por qué el flujo sigue al núcleo como la corriente sigue a un cable, y por qué en el entrehierro sale perpendicular a las caras del polo? ¿Qué hay dentro de un imán?

La respuesta corta es que la materia está llena de corrientes diminutas, las de los electrones de cada átomo, y que cada átomo es un pequeño imán: un **dipolo magnético**. En la mayoría de los materiales esos dipolos están desordenados o son muy débiles y apenas se nota; en unos pocos, el hierro, el níquel, el cobalto y sus aleaciones, se alinean entre sí por un efecto cuántico y el material entero se convierte en un imán, permanente o inducido. Este capítulo va del dipolo de una espira al dipolo de un átomo, de ahí a la magnetización y a **H**, y termina en las condiciones de frontera, que explican el comportamiento del flujo en un núcleo, y en el campo de un imán, que medirás con el sensor Hall del capítulo 12.

## La espira vista de lejos: el dipolo magnético

En el capítulo 12 viste que el campo de una espira en su eje cae como 1/z³ lejos de ella. Lo mismo pasa en cualquier dirección: lejos, una espira de corriente I y área S tiene el campo de un **dipolo magnético** de momento **m** = I·S·**n̂**, donde **n̂** es la normal a la espira según la regla de la mano derecha:

**B** = (μ0/4π)·(3(**m**·**r̂**)**r̂** − **m**)/r³

Es la misma forma que el campo de un dipolo eléctrico (capítulo 5), con **m** en el lugar de **p** y μ0 en el de 1/ε0. Y es la misma para cualquier forma de la espira: lejos, solo cuenta el producto I·S, no si es redonda o cuadrada. Compruébalo con la suma de Biot-Savart del capítulo 12 en un punto a diez radios, a 60° del eje:

```python
import math

MU0 = 1.25663706127e-6

def cruz(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

def biot_savart(camino, i, p):
    bx = by = bz = 0.0
    for a, b in zip(camino, camino[1:]):
        dl = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        medio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
        r = (p[0] - medio[0], p[1] - medio[1], p[2] - medio[2])
        r3 = math.dist(p, medio) ** 3
        cx, cy, cz = cruz(dl, r)
        bx, by, bz = bx + cx / r3, by + cy / r3, bz + cz / r3
    k = MU0 * i / (4 * math.pi)
    return k * bx, k * by, k * bz

def dipolo(m, p):
    """B de un dipolo magnético m (vector) en el origen, visto desde p."""
    r = math.hypot(*p)
    u = tuple(c / r for c in p)
    m_u = sum(a * b for a, b in zip(m, u))
    return tuple(MU0 / (4 * math.pi) * (3 * m_u * uk - mk) / r**3 for uk, mk in zip(u, m))

R = 0.075
anillo = [(R * math.cos(2 * math.pi * k / 720), R * math.sin(2 * math.pi * k / 720), 0.0) for k in range(721)]
m = (0.0, 0.0, 1.0 * math.pi * R**2)
p = (10 * R * math.sin(math.radians(60)), 0.0, 10 * R * math.cos(math.radians(60)))
bx, _, bz = biot_savart(anillo, 1.0, p)
print(round(bx * 1e9, 3), round(bz * 1e9, 3))  # => 5.484 -1.01
bx, _, bz = dipolo(m, p)
print(round(bx * 1e9, 3), round(bz * 1e9, 3))  # => 5.441 -1.047
```

A diez radios, la componente grande coincide a un 0,8 % y la pequeña a un 3,5 % (las dos en nanoteslas; la componente y es nula por simetría); a cien radios no se distinguirían. Una espira de 1 A y 75 mm de radio tiene un momento de 0,018 A·m².

Un dipolo en un campo **B** uniforme no siente fuerza neta (lo que tira de un lado empuja del otro), pero sí un **par** **τ** = **m** × **B**, que lo gira hasta alinear **m** con **B**: su energía es U = −**m**·**B**, mínima cuando están alineados. Es lo que hace una brújula, cuya aguja imantada es un dipolo, y lo que hace un motor, que no deja que las espiras del rotor lleguen nunca a alinearse (*Máquinas*, capítulo 3). En un campo que **no** es uniforme aparece además una fuerza, que empuja al dipolo hacia donde **B** es más intenso si está alineado con él: por eso un imán atrae un clip.

## Los átomos son dipolos

Cada electrón de un átomo aporta dos momentos magnéticos. Uno es **orbital**: un electrón que gira es una corriente circular. Otro es de **espín**, una propiedad intrínseca del electrón, sin imagen clásica, que se comporta como si girase sobre sí mismo. La escala natural de los dos es el **magnetón de Bohr**, el momento de un electrón con el mínimo momento angular que permite la mecánica cuántica:

```python
E_CHARGE = 1.602176634e-19
M_E = 9.1093837139e-31
H_BAR = 6.62607015e-34 / (2 * math.pi)
MU_B = E_CHARGE * H_BAR / (2 * M_E)
print(f"{MU_B:.6e} J/T")  # => 9.274010e-24 J/T
```

En la mayoría de los átomos con todas las capas llenas, los momentos de los electrones se cancelan por parejas. Los que tienen electrones desapareados, como el hierro, el cobalto o el níquel, conservan un momento neto de unos pocos magnetones. Si en un trozo de hierro **todos** los momentos atómicos apuntasen igual, la imanación sería enorme. Una medida clásica da 2,2 magnetones por átomo en el hierro a baja temperatura; con la densidad del hierro sale el momento por metro cúbico, la **magnetización de saturación**, y con ella la B máxima que puede aportar el material:

```python
N_A = 6.02214076e23
n_fe = 7874 / 0.055845 * N_A                 # átomos por m³ (densidad 7874 kg/m³)
m_sat = n_fe * 2.2 * MU_B                    # A/m: momento por metro cúbico
print(f"{n_fe:.3g} átomos/m³, Ms = {m_sat:.3g} A/m, μ0·Ms = {MU0 * m_sat:.2f} T")  # => 8.49e+28 átomos/m³, Ms = 1.73e+06 A/m, μ0·Ms = 2.18 T
```

2,2 T: es la saturación del hierro puro, y la razón de que ningún acero eléctrico pase de unos 2 T. Un dato de la hoja de datos sale de contar átomos.

## Magnetización y corrientes ligadas

Para no seguir cada átomo, se describe el material con su **magnetización M**: el momento dipolar por unidad de volumen, en A/m. Un trozo de volumen dV tiene un momento **M**·dV. ¿Qué campo crea un material imanado? La respuesta es elegante: un material con **M** uniforme crea exactamente el mismo campo que una **corriente superficial** que lo rodea, de densidad **K**b = **M** × **n̂** (amperios por metro de borde), y si **M** no es uniforme, además una corriente de volumen **J**b = ∇×**M**.

La idea se ve en el corte de un cilindro imanado a lo largo de su eje. Cada átomo es una espirita que gira en el mismo sentido. Dentro del material, la corriente de cada espirita se cancela con la de su vecina, que va en sentido contrario en el lado que comparten; en el borde no hay vecina, y queda una corriente que da la vuelta al cilindro. Un cilindro imanado es, magnéticamente, **un solenoide** con N·I/l = M amperios-vuelta por metro. Estas corrientes se llaman **ligadas** porque no se pueden sacar del material con un cable: son de los átomos.

![Dos vistas de un imán cilíndrico imanado a lo largo de su eje, en corte, una encima de otra. Arriba, el imán es un rectángulo con el rótulo M y una flecha hacia la derecha dentro (la magnetización), y en su borde superior e inferior una fila de marcas de corriente superficial, que sale del papel arriba y entra abajo, como en un solenoide. Las líneas de B, en azul, atraviesan el imán de izquierda a derecha, salen por la cara derecha (el polo norte), dan la vuelta por fuera y entran por la cara izquierda (el polo sur), cerradas. Abajo, el mismo imán con las líneas de H, en amarillo: fuera coinciden con las de B, pero dentro van de derecha a izquierda, contra M: todas nacen en la cara norte, unas hacia fuera y otras hacia dentro, y terminan en la cara sur (algunas de las de dentro salen por el lateral y rodean el borde).](figures/14-magnet-b-and-h.svg "Un imán es un solenoide de corrientes ligadas: B se cierra sobre sí mismo; H nace en un polo y muere en el otro, y dentro va contra M")

## La intensidad de campo H

Con materiales, la ley de Ampère del capítulo 13 tiene que contar todas las corrientes: las **libres**, las de los cables, que controlas tú, y las ligadas, que dependen de cómo se imane el material, que a su vez depende del campo. Es un problema circular. La salida es separar las dos: como **J**b = ∇×**M**, en ∇×**B** = μ0·(**J**libre + ∇×**M**) se puede pasar la segunda al otro lado:

∇×(**B**/μ0 − **M**) = **J**libre

Al campo de dentro del paréntesis se le llama **intensidad de campo magnético**:

**H** = **B**/μ0 − **M**, es decir, **B** = μ0·(**H** + **M**)

y cumple ∮**H**·d**l** = Ilibre: su circulación solo ve las corrientes de los cables. Esa es la ley de Ampère que usó *Máquinas* en el capítulo 2, y la razón por la que allí se decía que **H** «es lo que empujan las corrientes»: con N·I amperios-vuelta y una longitud de camino, **H** sale sin saber nada del material. Después, el material decide cuánto **B** da con ese **H**: esa relación es su curva B-H.

En los materiales **lineales**, **M** es proporcional a **H**: **M** = χm·**H**, con la **susceptibilidad** χm, y entonces **B** = μ0·(1 + χm)·**H** = μ0·μr·**H**. La permeabilidad relativa es μr = 1 + χm. **H** no es «el campo de verdad» y **B** «el inducido» ni al revés; los dos son útiles. **B** es el que hace fuerza y el que induce tensión (Lorentz, Faraday); **H** es el que se calcula fácil a partir de los amperios-vuelta.

!!! nota "Ley o modelo"
    **B** = μ0·(**H** + **M**) es una definición y ∮**H**·d**l** = Ilibre es una ley (la de Ampère, reescrita). **M** = χm·**H** es un **modelo**: vale en los materiales lineales e isótropos, y en un ferromagnético solo como aproximación a pequeña señal, porque μr cambia con **H**, con la temperatura, con la frecuencia y con la historia del material (la histéresis).

## Diamagnéticos, paramagnéticos y ferromagnéticos

Según cómo responden sus átomos, los materiales se reparten en tres familias:

- **Diamagnéticos** (χm < 0, del orden de −10⁻⁵: el agua, el cobre, la plata, el bismuto, que es de los más fuertes, con unos −1,7·10⁻⁴). Sus átomos no tienen momento propio. Un campo aplicado modifica un poco las órbitas y, por la ley de Lenz (capítulo 16) aplicada a cada átomo, crea un momento **opuesto** al campo. Todos los materiales lo tienen, pero en los demás queda tapado. Un diamagnético es repelido, muy débilmente, por un imán; con imanes muy fuertes se puede hacer levitar una gota de agua o una rana.
- **Paramagnéticos** (χm > 0, de 10⁻⁵ a 10⁻³: el aluminio, el platino, el oxígeno). Sus átomos tienen momento, pero la agitación térmica los desordena; un campo los alinea un poco, más cuanto más frío está el material (la ley de Curie, χm ∝ 1/T).
- **Ferromagnéticos** (χm de cientos a cientos de miles: hierro, níquel, cobalto, sus aleaciones y las **ferritas**, que técnicamente son *ferrimagnéticas*). Sus momentos se alinean **entre sí** sin necesidad de campo exterior, por la **interacción de canje**, un efecto cuántico que hace que a dos electrones vecinos les cueste menos energía tener el espín paralelo. Por encima de la **temperatura de Curie** (770 °C en el hierro) la agitación térmica gana y el material se vuelve paramagnético.

Para la ingeniería, la consecuencia es simple: **todo lo que no es ferromagnético tiene μr = 1** con cinco cifras. El cobre, el aluminio, el FR-4 de una placa, el aire y el plástico son vacío para el campo magnético. Por eso un apantallamiento magnético a baja frecuencia solo se puede hacer con hierro o aleaciones de níquel, y por eso el aluminio de una carcasa no desvía el campo de un imán quieto (sí el de uno que se mueve, por las corrientes inducidas: capítulo 16).

### Dominios y por qué el hierro no es siempre un imán

Si el canje alinea todos los momentos, ¿por qué un clavo no es un imán? Porque un material alineado de punta a punta crearía un campo enorme fuera, con mucha energía. El material la reduce partiéndose en **dominios**, regiones de micras a milímetros dentro de las cuales todo está alineado, pero cada una en una dirección, de modo que por fuera se cancelan. Entre dominios hay **paredes**, de unos cien átomos, donde el momento gira gradualmente.

Imanar un ferromagnético es mover esas paredes: con un **H** pequeño, los dominios que apuntan a favor crecen a costa de los demás (ese desplazamiento es la μr enorme de un material blando); con más **H**, los últimos dominios giran su dirección entera, y cuando todo está alineado el material está **saturado**: **M** ya no puede crecer y **B** solo sube como μ0·**H**, igual que en el aire. Las paredes se enganchan en las impurezas, los bordes de grano y las tensiones del material, y por eso no vuelven por el mismo camino: es la **histéresis**, con su remanencia, su campo coercitivo y su energía perdida por ciclo, que *Máquinas* (capítulo 2) ya explicó con la curva de la ferrita N27. Un material **blando** tiene paredes que se mueven fácil (pocos defectos, granos grandes, tratado para eso); uno **duro**, paredes muy enganchadas o granos tan pequeños que cada uno es un solo dominio que hay que girar entero: es un imán permanente.

## Las condiciones de frontera

¿Qué le pasa a **B** al cruzar de un material a otro, por ejemplo de un núcleo de ferrita al aire del entrehierro? Salen dos reglas de las dos leyes de la magnetostática, aplicadas a formas muy pequeñas pegadas a la frontera:

- **La componente normal de B es continua**: B1n = B2n. Una lata plana que atraviesa la frontera tiene flujo neto cero (∇·**B** = 0, capítulo 13), y si es muy plana, su lateral no cuenta: lo que entra por una tapa sale por la otra.
- **La componente tangencial de H es continua** (si no hay una corriente libre superficial en la frontera): H1t = H2t. Un rectángulo muy estrecho que cruza la frontera no encierra corriente libre, y su circulación de **H** es cero: lo que suma en un lado largo lo resta en el otro.

Juntándolas, en dos materiales lineales con μ1 y μ2, la tangente del ángulo de las líneas con la normal cambia en la proporción de las permeabilidades: tan θ2/tan θ1 = μ2/μ1. Las líneas se «refractan». Con un núcleo de ferrita de μr = 2000 y el aire:

```python
def angulo_salida(theta_dentro_grados, mu_r_dentro, mu_r_fuera=1.0):
    """Ángulo con la normal fuera, a partir del de dentro (tan θ2/tan θ1 = μ2/μ1)."""
    t = math.tan(math.radians(theta_dentro_grados)) * mu_r_fuera / mu_r_dentro
    return math.degrees(math.atan(t))

for theta in (45.0, 80.0, 89.0, 89.9):
    print(f"{theta}° en la ferrita -> {angulo_salida(theta, 2000):.3f}° en el aire")
```

```text
45.0° en la ferrita -> 0.029° en el aire
80.0° en la ferrita -> 0.162° en el aire
89.0° en la ferrita -> 1.641° en el aire
89.9° en la ferrita -> 15.986° en el aire
```

Aunque dentro de la ferrita las líneas vayan casi paralelas a la superficie, en el aire salen **casi perpendiculares**. Esto explica dos cosas que *Máquinas* usó sin demostrar: el campo del entrehierro es perpendicular a las caras de los polos, y la superficie de un material de μr grande se comporta para el aire casi como un «equipotencial magnético». Y explica la refracción contraria: una línea que llega desde el aire con cualquier ángulo se tumba dentro del hierro y lo recorre a lo largo. El flujo **se mete** en el material de μr alto y lo sigue.

![Corte de la frontera horizontal entre una ferrita, abajo, con μr igual a 2000, y el aire, arriba. Tres líneas de campo azules recorren la ferrita casi paralelas a la frontera, inclinadas 89 grados respecto a la normal, y al cruzar al aire se doblan bruscamente y salen casi verticales, a menos de 2 grados de la normal. Un rótulo indica que B normal es igual a ambos lados y H tangencial también, y que tangente de theta 2 entre tangente de theta 1 es igual a mu 2 entre mu 1.](figures/14-field-refraction.svg "Las líneas de B se refractan en la frontera: salen de la ferrita casi perpendiculares a su superficie")

### Por qué el flujo sigue al núcleo, pero no tanto como la corriente a un cable

El circuito magnético es una analogía con un circuito eléctrico: el flujo hace de corriente y μ de conductividad. La analogía tiene un límite que conviene conocer, y que estas condiciones de frontera explican con números. En un cable de cobre rodeado de aire, el cociente de conductividades es de unos 10²⁰ (la del aire es tan baja que casi no se puede medir): la corriente no se sale del cable, ni un poco. En una ferrita rodeada de aire, el cociente de permeabilidades es de unos pocos miles: una parte del flujo **se escapa** por el aire, el **flujo de dispersión**, y lo hace más cuanto más largo es el camino por el núcleo comparado con el atajo por el aire.

Por eso un circuito magnético con un entrehierro da resultados razonables con la cuenta de reluctancias (la del aire manda, y está bien localizada) y por eso la cuenta empeora cuando el entrehierro es grande y el flujo se abomba por los bordes: es la corrección del borde del capítulo 3 de *Máquinas*. Un circuito eléctrico no necesita esas correcciones; uno magnético, siempre.

## Imanes permanentes

Un imán permanente es un material duro imanado hasta la saturación y luego dejado solo. Lo que queda en él es una magnetización **M** casi fija, que no depende del campo exterior (mientras no lo empujen demasiado en contra): Br/μ0, con su **remanencia** Br. *Máquinas* (capítulo 18) dio los datos de un neodimio-hierro-boro sinterizado de grado N48: Br = 1,40 T y una coercitividad de 963 kA/m.

Con la equivalencia del apartado anterior, el campo de un imán cilíndrico es el de un solenoide de corriente superficial K = M = Br/μ0 por metro de longitud. En el eje, fuera, a una distancia z de la cara de un cilindro de radio a y longitud L, es la fórmula del solenoide del capítulo 12 con μ0·n·I = Br:

B(z) = (Br/2)·[(z + L)/√(a² + (z + L)²) − z/√(a² + z²)]

Y **dentro** del imán, en su centro, el solenoide de corrientes ligadas da B = Br·(L/2)/√(a² + (L/2)²), que es **menos** que Br. Con **B** = μ0·(**H** + **M**) y **M** = Br/μ0 fija, eso significa que **H** dentro del imán es **negativo**: apunta contra **M**. Es el **campo desmagnetizante**, la H del dibujo de las dos vistas, que nace en el polo norte y acaba en el sur. Un imán corto y ancho (un disco) tiene mucho campo desmagnetizante y trabaja lejos de Br; uno largo y fino, poco. El punto de trabajo, en el segundo cuadrante de la curva B-H, depende de la geometría: *Máquinas* (capítulo 18) lo sacaba cortando la recta de retroceso del imán con la ley de Ampère del circuito, Hm·lm + Hg·g = 0. Para un imán solo en el aire, lo da el solenoide de corrientes ligadas:

```python
BR = 1.40                                     # T, N48
def b_centro_imán(a, largo):
    return BR * (largo / 2) / math.sqrt(a**2 + (largo / 2) ** 2)

for largo in (2e-3, 5e-3, 20e-3):
    b = b_centro_imán(5e-3, largo)
    h = b / MU0 - BR / MU0
    print(f"L = {largo * 1e3:2.0f} mm: B = {b:.3f} T, H = {h / 1e3:5.0f} kA/m")
```

```text
L =  2 mm: B = 0.275 T, H =  -896 kA/m
L =  5 mm: B = 0.626 T, H =  -616 kA/m
L = 20 mm: B = 1.252 T, H =  -118 kA/m
```

Un disco de 10 mm de diámetro y 2 mm de grosor tiene dentro un H de −896 kA/m, casi la coercitividad intrínseca del N48 (875 kA/m mínima a 20 °C, según *Máquinas*): con un poco de calor se desimanaría en parte, y por eso los imanes finos se fabrican en grados de más coercitividad. (Es una estimación en el centro: el campo desmagnetizante de un cilindro no es uniforme, y es más fuerte en los bordes de las caras.)

## Con el ordenador

¿Hasta dónde llega el campo de un imán, y cuándo vale ya la aproximación del dipolo? Para el disco de 10 × 5 mm de N48 que usarás en la mesa, el momento es m = M·V = (Br/μ0)·π·a²·L, y lejos, en el eje, el dipolo da B = μ0·m/(2π·z³) contando z desde el **centro** del imán. Comparado con la fórmula del solenoide de corrientes ligadas:

```python
A_IMAN, L_IMAN = 5e-3, 5e-3

def b_eje_imán(z):
    """B en el eje a una distancia z de la cara del imán (fórmula del solenoide de corrientes ligadas)."""
    return BR / 2 * ((z + L_IMAN) / math.hypot(A_IMAN, z + L_IMAN) - z / math.hypot(A_IMAN, z))

momento = BR / MU0 * math.pi * A_IMAN**2 * L_IMAN
print(round(momento, 3), "A·m²")  # => 0.438 A·m²
for z_mm in (0, 5, 10, 20, 40):
    z = z_mm * 1e-3
    dip = MU0 * momento / (2 * math.pi * (z + L_IMAN / 2) ** 3)
    print(f"{z_mm:2d} mm: {b_eje_imán(z) * 1e3:7.2f} mT, dipolo {dip * 1e3:7.2f} mT")
```

```text
 0 mm:  494.97 mT, dipolo 5600.00 mT
 5 mm:  131.12 mT, dipolo  207.41 mT
10 mm:   37.98 mT, dipolo   44.80 mT
20 mm:    7.31 mT, dipolo    7.68 mT
40 mm:    1.12 mT, dipolo    1.14 mT
```

En la cara, medio tesla (y la mitad de Br: es la boca del «solenoide»). El dipolo es absurdo pegado al imán y bueno a partir de unas cuatro veces su tamaño: a 20 mm se equivoca un 5 %, a 40 mm un 2 %. La caída es feroz: de 495 mT en la cara a 1,1 mT a 4 cm. Un sensor DRV5055A1, con su rango lineal de ±21 mT, se satura más cerca de unos 13 mm:

```python
lo, hi = 1e-3, 0.1
for _ in range(60):                          # bisección: B(z) baja al alejarse
    medio = (lo + hi) / 2
    lo, hi = (medio, hi) if b_eje_imán(medio) > 0.021 else (lo, medio)
print(round(lo * 1e3, 1), "mm")  # => 13.0 mm
```

## En la mesa: el campo de un imán con un sensor Hall

Mide B en el eje del imán y compáralo con la fórmula. Necesitas un sensor **DRV5055A1** en TO-92, un condensador de 100 nF, una fuente de 5 V (el USB de la placa del ATmega o un regulador), un multímetro, una regla o un calibre, un disco de neodimio de 10 mm de diámetro y 5 mm de grosor (el cálculo usa N48; con un grado menor, Br baja y todo escala con ella), y un soporte de plástico o madera para mantener alineados el imán y el sensor (un listón con una ranura sirve).

!!! nota "Seguridad con los imanes de neodimio"
    Dos imanes de neodimio, o un imán y una pieza de acero, se juntan de golpe desde varios centímetros: pellizcan la piel y pueden romperse en esquirlas. Trabaja con un solo imán, lejos de herramientas. Mantenlos lejos de marcapasos y otros implantes (los fabricantes recomiendan decenas de centímetros), de tarjetas de banda magnética y de discos duros, y fuera del alcance de niños: tragados, dos imanes se atraen a través del intestino.

El sensor mide la componente de **B** perpendicular a su cara marcada (la plana, con la referencia), y da 2,5 V sin campo y 100 mV por cada mT a 5 V, positivo cuando el polo sur del imán mira a la cara marcada (hoja SBAS640C, sección 6.3.1). Conecta VCC a 5 V con el condensador de 100 nF pegado a sus patas, GND a masa y mide OUT con el multímetro.

1. Sin el imán cerca, apunta la tensión: es V0, el reposo de tu sensor (entre 2,43 y 2,57 V según la hoja), más lo que aporte el campo de la Tierra (unos ±4 mV según cómo lo orientes).
2. Coloca el imán con su eje en la línea del sensor y su cara a 15, 20, 25, 30, 40 y 50 mm del elemento Hall. Ojo: el elemento está **1 mm por dentro** de la cara marcada (1,03 ± 0,115 mm, figura 6-5 de la hoja), así que mide hasta la cara del sensor y suma 1 mm.
3. En cada distancia, apunta V − V0 y conviértelo en mT dividiendo entre 0,1 V/mT.

Lo esperado, con la sensibilidad típica:

```python
for z_mm in (15, 20, 25, 30, 40, 50):
    b_mT = b_eje_imán(z_mm * 1e-3) * 1e3
    print(f"{z_mm} mm: {b_mT:5.2f} mT -> V - V0 = {b_mT * 0.100 * 1e3:6.1f} mV")
```

```text
15 mm: 15.02 mT -> V - V0 = 1502.1 mV
20 mm:  7.31 mT -> V - V0 =  730.7 mV
25 mm:  4.07 mT -> V - V0 =  406.9 mV
30 mm:  2.49 mT -> V - V0 =  248.9 mV
40 mm:  1.12 mT -> V - V0 =  112.4 mV
50 mm:  0.60 mT -> V - V0 =   59.9 mV
```

El margen: la sensibilidad tiene ±5 % y la remanencia del imán otro tanto (y más si el grado no es el que crees); un milímetro de error en la distancia, a 20 mm, es un 13 % de campo (la pendiente es pronunciada). Da por buenas medidas a un ±20 %, y mira sobre todo la **forma**: en un gráfico logarítmico, de 25 a 50 mm la pendiente se acerca a −3, la del dipolo.

## Avería

Un compañero hace la práctica y saca, contando la distancia desde la cara marcada del sensor hasta el imán:

- a 15 mm: 1,19 V por encima de V0;
- a 20 mm: 0,59 V;
- a 40 mm: 0,10 V.

Todas por debajo de la tabla, más cuanto más cerca. Su imán es un N48 de 10 × 5 mm, comprobado con el calibre.

<details class="ej" markdown="1">
<summary>¿Qué ha olvidado, y cómo lo demuestran sus números?</summary>

Un error que crece al acercarse no es de sensibilidad (que multiplicaría todo por lo mismo), sino de **distancia**: ha medido desde la cara del encapsulado, sin sumar el milímetro hasta el elemento Hall. Sus distancias reales son 16, 21 y 41 mm:

```python
for z_mm, medido in ((15, 1.19), (20, 0.59), (40, 0.10)):
    sin_corregir = b_eje_imán(z_mm * 1e-3) * 0.100 * 1e3
    corregido = b_eje_imán((z_mm + 1.03) * 1e-3) * 0.100 * 1e3
    print(f"{z_mm} mm: medido {medido:.2f}, tabla {sin_corregir:.2f}, con 1 mm más {corregido:.2f} V")
```

```text
15 mm: medido 1.19, tabla 1.50, con 1 mm más 1.28 V
20 mm: medido 0.59, tabla 0.73, con 1 mm más 0.64 V
40 mm: medido 0.10, tabla 0.11, con 1 mm más 0.10 V
```

Con el milímetro, sus medidas caen dentro del ±10 % del cálculo (el resto es la sensibilidad, la remanencia y la alineación); sin él, a 15 mm, la diferencia es de un 21 %. Un milímetro importa porque el campo de un imán pequeño cae como 1/z³ cerca de él: el error relativo de B es unas tres veces el de la distancia. La lección sirve para cualquier sensor de campo: lo que cuenta es dónde está el elemento sensible, no dónde está el plástico, y la hoja de datos lo dice (aquí, en la figura 6-5).
</details>

## Resumen

- Lejos, cualquier espira es un **dipolo magnético** **m** = I·S·**n̂**, con un campo como el del dipolo eléctrico. En un campo uniforme siente un par **m** × **B** y su energía es −**m**·**B**; en uno no uniforme, una fuerza hacia donde B es mayor.
- Los átomos son dipolos (órbita y espín, en magnetones de Bohr, 9,274·10⁻²⁴ J/T). Contar 2,2 magnetones por átomo de hierro da su saturación, 2,2 T.
- La **magnetización M** (momento por volumen) equivale a corrientes ligadas: **J**b = ∇×**M** y **K**b = **M** × **n̂**. Un cilindro imanado es un solenoide.
- **H** = **B**/μ0 − **M** solo ve las corrientes libres: ∮**H**·d**l** = Ilibre. En un material lineal, **B** = μ0·μr·**H**, con μr = 1 + χm; en un ferromagnético, μr depende de H, de la temperatura y de la historia.
- **Diamagnéticos** (χm ≈ −10⁻⁵), **paramagnéticos** (+10⁻⁵ a 10⁻³) y **ferromagnéticos** (μr de cientos a cientos de miles, por la interacción de canje, hasta la temperatura de Curie). Todo lo que no es ferromagnético tiene μr = 1 a efectos prácticos.
- Los **dominios** explican la μr enorme (paredes que se mueven), la saturación (todo alineado) y la histéresis (paredes que se enganchan).
- En una frontera, **B** normal y **H** tangencial son continuos; las líneas se refractan con tan θ2/tan θ1 = μ2/μ1 y salen de un material de μr alto casi perpendiculares. Con μr de miles, una parte del flujo se dispersa: la analogía con los circuitos eléctricos es aproximada.
- Un imán permanente es un solenoide de corrientes ligadas con K = Br/μ0. Dentro, H es negativo (campo desmagnetizante), más cuanto más corto y ancho es el imán. Su campo cae como 1/z³ a partir de unas cuatro veces su tamaño.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una barra de hierro dulce y un imán de neodimio tienen la misma forma. Con la bobina de un electroimán alrededor apagada, ¿qué B hay dentro de cada uno? ¿Y al encenderla con un H de 1000 A/m?</summary>

Apagada, el hierro dulce está desimanado: sus dominios se cancelan y B ≈ 0 (salvo una pequeña remanencia si se imanó antes; un hierro dulce tiene muy poca). El imán tiene su magnetización fija, y B dentro es la del punto de trabajo, algo menos que Br por el campo desmagnetizante (un tesla largo en un N48 alargado).

Con 1000 A/m, el hierro, con un μr de miles, mueve sus paredes y B sube a más de un tesla: casi toda esa B es **M** de los dominios, no μ0·H (que serían 1,26 mT). El imán apenas cambia: su μr de retroceso es casi 1 (*Máquinas*, capítulo 18), así que 1000 A/m le suman unos 1,3 mT a su tesla y pico. El mismo H hace cosas muy distintas porque el hierro es **blando** (sus dominios están libres para alinearse) y el imán **duro** (ya están alineados y enganchados). Es la diferencia entre un núcleo y un imán.
</details>

<details class="ej" markdown="1">
<summary>2. Un núcleo de ferrita de μr = 2000 con un entrehierro de 1 mm lleva 0,3 T. ¿Cuánto vale H en la ferrita y en el entrehierro, y cuánta fmm se «gasta» en cada uno si el camino por la ferrita es de 86 mm?</summary>

B normal es continuo al cruzar el entrehierro (las caras son perpendiculares al flujo), así que B = 0,3 T en los dos. H = B/(μ0·μr):

```python
b = 0.3
h_ferrita, h_aire = b / (MU0 * 2000), b / MU0
print(round(h_ferrita), round(h_aire), "A/m")  # => 119 238732 A/m
print(round(h_ferrita * 0.086, 1), round(h_aire * 0.001, 1), "A")  # => 10.3 238.7 A
```

119 A/m en la ferrita y 239 kA/m en el aire: dos mil veces más. Los amperios-vuelta que hacen falta son la suma de H·l en cada tramo (Ampère con H): 10 A en los 86 mm de ferrita y 239 A en el milímetro de aire. El entrehierro, con un 1 % de la longitud, se lleva el 96 % de la fmm. Es «el entrehierro manda» de *Máquinas* (capítulo 2), visto desde las condiciones de frontera: B pasa igual, pero H se multiplica por μr al salir del material.
</details>

<details class="ej" markdown="1">
<summary>3. Un sensor de corriente de efecto Hall de lazo abierto rodea un cable con un núcleo de ferrita en forma de anillo, con una ranura donde va el chip Hall. ¿Por qué lleva núcleo y ranura en vez de poner el sensor junto al cable, y qué limita su linealidad?</summary>

Junto al cable, a 5 mm, 10 A dan 0,4 mT (μ0·I/(2πρ), capítulo 13), y el campo depende de la posición exacta del cable y del de todos los cables vecinos. Con un anillo de ferrita alrededor, la ley de Ampère con **H** da ∮**H**·d**l** = I sea donde sea que pase el cable dentro del anillo, y casi toda la fmm se gasta en la ranura, como en el ejercicio 2: B en la ranura ≈ μ0·I/g, con g el ancho de la ranura.

```python
g = 1.5e-3
print(round(MU0 * 10 / g * 1e3, 2), "mT")  # => 8.38 mT
```

Con una ranura de 1,5 mm, 8,4 mT con 10 A: veinte veces más que sin núcleo, y sin depender de dónde esté el cable ni (casi) de los cables de fuera, cuyo campo tiene circulación cero alrededor del anillo. Lo que limita la linealidad es la ferrita: con mucha corriente se satura y su μr cae, y entonces la fmm ya no se gasta solo en la ranura; y su histéresis deja un pequeño offset después de un pico de corriente (la remanencia). Los sensores de **lazo cerrado** lo evitan con una bobina que inyecta la corriente que anula el campo en la ranura: la ferrita trabaja siempre cerca de B = 0 y la medida es la corriente de esa bobina.
</details>
