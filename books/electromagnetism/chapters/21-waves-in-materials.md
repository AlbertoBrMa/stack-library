# Ondas en materiales

El capítulo 20 dejó una onda plana que viaja por el vacío sin perder nada, a c, con E/H = η0. Casi nunca trabajas en el vacío: las señales de una placa viajan por FR-4, las de un cable por polietileno, la radio de un submarino por agua salada, y las corrientes de un transformador por cobre. En cada material, la onda va más despacio, tiene otra impedancia y, si el material conduce o absorbe, se va apagando por el camino.

Este capítulo empieza por los dieléctricos sin pérdidas (lo único que cambia es ε), sigue con la **permitividad compleja**, que reúne en un solo número las pérdidas del dieléctrico y las de la conducción, y llega al extremo opuesto: el conductor, donde la onda muere en unas pocas **profundidades de penetración**. De ahí salen dos cosas que los otros libros usaron como dato: el **efecto pelicular** (capítulo 7 de *Diseño de placas* y capítulo 4 de *Electrónica de potencia*) y el **apantallamiento** por absorción y por reflexión, que el capítulo 17 de *Diseño de placas* solo nombra. Al final calcularás con funciones de Bessel, programadas desde cero, cómo se reparte la corriente en un hilo.

## Un dieléctrico sin pérdidas

En un material lineal, las ecuaciones de Maxwell son las mismas que en el vacío cambiando ε0 por ε = εr·ε0 y μ0 por μ = μr·μ0 (capítulos 8 y 14: la polarización y la magnetización del material quedan dentro de **D** = ε**E** y **B** = μ**H**). Repite la deducción del capítulo 20 con esos valores y sale la misma ecuación de onda con otra velocidad y otra impedancia:

- v = 1/√(μ·ε) = c/√(εr·μr)
- η = √(μ/ε) = η0·√(μr/εr)

Casi todos los dieléctricos tienen μr = 1 con muy buena aproximación, así que la velocidad baja con la raíz de εr y la impedancia, también. El cociente c/v es el **índice de refracción**, n = √(εr·μr), que la óptica usa en lugar de εr. Y como la frecuencia la impone la fuente, que no sabe nada del material, lo que se acorta es la longitud de onda: λ = λ0/n.

```python
import cmath
import math

C0 = 299_792_458.0
MU0 = 1.25663706127e-6
EPS0 = 8.8541878188e-12
ETA0 = math.sqrt(MU0 / EPS0)

def dielectrico(er, f, mur=1.0):
    """Velocidad (fracción de c), impedancia (Ω) y longitud de onda (m) en un medio sin pérdidas."""
    n = math.sqrt(er * mur)
    return 1 / n, ETA0 * math.sqrt(mur / er), C0 / n / f

for nombre, er in [("aire", 1.0006), ("polietileno", 2.25), ("FR-4 a 1 GHz", 4.17), ("agua", 80)]:
    v, eta, lam = dielectrico(er, 1e9)
    print(f"{nombre:>13}: v = {v:.3f} c, η = {eta:5.1f} Ω, λ = {lam * 100:5.2f} cm a 1 GHz")
print(round(dielectrico(2.25, 1e9)[0], 3))  # => 0.667
```

```text
         aire: v = 1.000 c, η = 376.6 Ω, λ = 29.97 cm a 1 GHz
  polietileno: v = 0.667 c, η = 251.2 Ω, λ = 19.99 cm a 1 GHz
 FR-4 a 1 GHz: v = 0.490 c, η = 184.5 Ω, λ = 14.68 cm a 1 GHz
         agua: v = 0.112 c, η =  42.1 Ω, λ =  3.35 cm a 1 GHz
```

El 0,667 del polietileno es el **factor de velocidad** del coaxial de referencia del libro, el RG-58 Belden 8240 (capítulo 8: su hoja de datos dice 66 %; el capítulo 23 cuenta por qué sus nominales no cuadran del todo entre sí). El aire, con εr = 1,0006 a nivel del mar, es vacío a efectos prácticos. El FR-4 viene de la hoja de datos de un laminado concreto, el Isola 370HR, que da εr = 4,17 a 1 GHz y 3,92 a 10 GHz (*Diseño de placas* usa valores redondos, 4,5 en la placa de dos capas y 4,4 en el prepreg de la de cuatro): la permitividad de un material real **depende de la frecuencia**, y eso es la dispersión que el capítulo 20 anunció. Con el agua, que tiene una permitividad de unos 80 a temperatura ambiente y frecuencias bajas, la dependencia es mucho más fuerte: a frecuencias de microondas sus moléculas ya no siguen al campo, εr baja y aparecen pérdidas, que es justo lo que aprovecha un horno de microondas. Para el agua, la cifra de la tabla solo vale como orden de magnitud.

## Las pérdidas: la permitividad compleja

Un material real pierde energía por dos caminos. Si tiene cargas libres, conduce: el campo de la onda mueve electrones o iones, que chocan y calientan el material (efecto Joule, capítulo 11). Y aunque no conduzca, sus dipolos se orientan con el campo con cierto retraso y rozan con su entorno: es la pérdida del dieléctrico. Las dos se tratan igual con fasores.

Escribe la ley de Ampère-Maxwell con la corriente de conducción **J** = σ**E** (capítulo 11) y en fasores (∂/∂t es jω):

∇×**H** = σ**E** + jωε**E** = jω·(ε − jσ/ω)·**E**

La corriente de conducción y la de desplazamiento se pueden juntar en una sola **permitividad compleja**, εc = ε − jσ/ω. La pérdida del dieléctrico se añade igual, como una parte imaginaria de ε, y las hojas de datos la dan con la **tangente de pérdidas**, tan δ, el cociente entre la parte imaginaria y la real: εc = ε′·(1 − j·tan δ). En un conductor, tan δ = σ/(ωε). Es el mismo número que *Circuitos* llamaría el inverso del factor de calidad de un condensador: cuánta corriente se va por la resistencia frente a la que circula por la capacidad.

Con εc en lugar de ε, todo lo del capítulo 20 sigue valiendo, pero el número de onda sale complejo. Se escribe como la **constante de propagación** γ = jω·√(μ·εc) = α + jβ, de modo que la onda es E0·e^(−γz) = E0·e^(−αz)·e^(−jβz): β hace girar la fase como hacía k, y α la **atenúa** exponencialmente, en nepers por metro. Un neper son 8,686 dB (20·log10(e)), porque la amplitud cae un factor e:

```python
NP_A_DB = 20 * math.log10(math.e)

def propagacion(f, er=1.0, tand=0.0, sigma=0.0, mur=1.0):
    """Constante de propagación γ = α + jβ e impedancia η (compleja) de un medio."""
    w = 2 * math.pi * f
    eps_c = er * EPS0 * (1 - 1j * tand) - 1j * sigma / w
    mu = mur * MU0
    gamma = 1j * w * cmath.sqrt(mu * eps_c)
    return gamma, cmath.sqrt(mu / eps_c)

for f, er, tand in [(1e9, 4.17, 0.0161), (10e9, 3.92, 0.025)]:
    gamma, _ = propagacion(f, er, tand)
    print(f"{f / 1e9:4.0f} GHz: α = {gamma.real * NP_A_DB:5.1f} dB/m, β = {gamma.imag:5.1f} rad/m")
gamma_1g, _ = propagacion(1e9, 4.17, 0.0161)
print(round(gamma_1g.real * NP_A_DB, 2))  # => 2.99
print(round(gamma_1g.real / (gamma_1g.imag * 0.0161 / 2), 3))  # => 1.0
```

```text
   1 GHz: α =   3.0 dB/m, β =  42.8 rad/m
  10 GHz: α =  45.0 dB/m, β = 415.0 rad/m
```

Una onda que atravesara FR-4 macizo perdería 3 dB por metro a 1 GHz y 45 a 10 GHz. La última línea comprueba la aproximación que conviene recordar: con pérdidas pequeñas, α ≈ β·tan δ/2. Como β crece con la frecuencia y tan δ también crece algo, las pérdidas del dieléctrico suben con la frecuencia un poco más que proporcionalmente, más deprisa que las del cobre, que crecen con √f (capítulo 23); por eso, a varios gigahercios, en una línea de FR-4 acaban mandando ellas.

## Buen dieléctrico o buen conductor

El cociente σ/(ωε) decide qué es un material **a una frecuencia dada**. Si es mucho menor que 1, la corriente de desplazamiento domina y el material se comporta como un dieléctrico con pocas pérdidas; si es mucho mayor que 1, la de conducción domina y el material es un conductor. No es una propiedad del material, sino del material y de la frecuencia: el agua de mar es un conductor para la radio de onda larga y un dieléctrico con pérdidas para el radar.

```python
SIGMA_CU = 5.80e7             # S/m: cobre recocido del patrón internacional (1/1,7241e-8 Ω·m)
MATERIALES = {                # σ (S/m) y εr
    "cobre": (SIGMA_CU, 1.0),
    "agua de mar": (4.0, 81),
    "FR-4 a 1 GHz": (2 * math.pi * 1e9 * 4.17 * EPS0 * 0.0161, 4.17),
}
for nombre, (sigma, er) in MATERIALES.items():
    cocientes = [sigma / (2 * math.pi * f * er * EPS0) for f in (50, 1e6, 1e9)]
    print(f"{nombre:>13}:", "  ".join(f"{q:8.2g}" for q in cocientes))
sigma_mar, er_mar = MATERIALES["agua de mar"]
print(round(sigma_mar / (2 * math.pi * er_mar * EPS0) / 1e6), "MHz")  # => 888 MHz
```

```text
        cobre:  2.1e+16   1e+12   1e+09
  agua de mar:  1.8e+07   8.9e+02     0.89
 FR-4 a 1 GHz:  3.2e+05      16    0.016
```

La tabla, para 50 Hz, 1 MHz y 1 GHz. El cobre es conductor a cualquier frecuencia que vaya a usar un ingeniero electrónico (hasta la luz visible no deja de serlo). El agua de mar (σ ≈ 4 S/m y εr ≈ 81 son los valores típicos de los textos; cambian con la salinidad y la temperatura) pasa de conductor a dieléctrico hacia 888 MHz. La fila del FR-4 es un artificio: su «σ» equivalente se ha sacado de la tan δ a 1 GHz, y por eso sale 0,016 justo ahí; a otras frecuencias la tan δ de un dieléctrico no sigue la ley 1/f de un conductor, así que las otras dos columnas no significan nada. Para un dieléctrico se usa tan δ; para un conductor, σ.

## Dentro de un conductor

Cuando σ/(ωε) ≫ 1, la permitividad compleja es casi solo −jσ/ω, y γ = jω·√(μ·(−jσ/ω)) = √(jωμσ). La raíz de j es (1 + j)/√2, así que α y β salen **iguales**:

α = β = √(π·f·μ·σ) = 1/δ

La distancia δ = 1/√(π·f·μ·σ) es la **profundidad de penetración** (o pelicular): en cada δ que avanza dentro del conductor, la onda pierde un factor e de amplitud (8,7 dB) y gira un radián de fase. En tres δ queda el 5 %; en cinco, el 0,7 %. Para el cobre, con μ = μ0:

```python
def piel(f, sigma=SIGMA_CU, mur=1.0):
    return 1 / math.sqrt(math.pi * f * mur * MU0 * sigma)

for f in (50, 1e6, 1e9):
    print(f"{f:8.0e} Hz: δ = {piel(f) * 1e6:9.2f} µm")
print(round(piel(50) * 1e3, 2), round(piel(1e6) * 1e6, 1), round(piel(1e9) * 1e6, 2))  # => 9.35 66.1 2.09
gamma_cu, _ = propagacion(1e6, sigma=SIGMA_CU)
print(round(gamma_cu.real * piel(1e6), 6), round(gamma_cu.imag * piel(1e6), 6))  # => 1.0 1.0
```

```text
   5e+01 Hz: δ =   9345.90 µm
   1e+06 Hz: δ =     66.09 µm
   1e+09 Hz: δ =      2.09 µm
```

Nueve milímetros a 50 Hz, 66 µm a 1 MHz y 2 µm a 1 GHz: los mismos números que *Electrónica de potencia* (capítulo 4: 66/√f mm) y *Diseño de placas* (capítulo 7, con 1,72·10⁻⁸ Ω·m, el mismo cobre) usaron como fórmula hecha. La última línea comprueba con la fórmula general, la de cualquier medio, que en el cobre α y β coinciden con 1/δ hasta la sexta cifra: la aproximación de buen conductor es excelente.

Dos consecuencias poco intuitivas. La primera: dentro del cobre, la onda va lentísima. Su velocidad de fase es ω/β = ω·δ:

```python
print(round(2 * math.pi * 1e6 * piel(1e6)), "m/s a 1 MHz en el cobre")  # => 415 m/s a 1 MHz en el cobre
```

Unos 415 m/s, más o menos la velocidad del sonido en el aire. Pero no llega lejos: en 0,3 mm ya se ha apagado. La segunda: la impedancia del conductor es diminuta. Con εc ≈ −jσ/ω, η = √(jωμ/σ) = (1 + j)/(σ·δ), un número con fase de 45°:

```python
_, eta_cu = propagacion(1e9, sigma=SIGMA_CU)
print(round(abs(eta_cu) * 1e3, 1), "mΩ;", round(math.degrees(cmath.phase(eta_cu)), 1), "grados")  # => 11.7 mΩ; 45.0 grados
print(round(1 / (SIGMA_CU * piel(1e9)) * 1e3, 2), "mΩ")  # => 8.25 mΩ
```

Unos 12 mΩ frente a los 377 Ω del aire. Cuando una onda que viaja por el aire llega a un metal, encuentra una impedancia treinta mil veces menor y casi toda rebota: es la reflexión que el capítulo 22 calcula con detalle, y la razón de que un metal sea un espejo. La parte real de η, 1/(σ·δ) = 8,25 mΩ a 1 GHz, se llama **resistencia superficial** Rs: es la resistencia de un cuadrado de conductor de espesor δ, y es lo que hace falta para calcular las pérdidas de cualquier conductor a alta frecuencia (el capítulo 23 la usará para el coaxial y el 24 para la guía de onda).

!!! nota "Por qué los submarinos usan frecuencias muy bajas"
    En el agua de mar, a 10 kHz, δ = 1/√(π·10⁴·μ0·4) ≈ 2,5 m; a 1 MHz, 25 cm. Una señal de onda media no pasa de unos pocos metros de profundidad, y por eso las comunicaciones con submarinos sumergidos usan VLF (de 3 a 30 kHz) y, a costa de antenas gigantescas y velocidades de pocos bits por segundo, frecuencias todavía más bajas. Es la misma fórmula que da los micrómetros del cobre, con una σ diez millones de veces menor.

## El efecto pelicular en un hilo

Un hilo que lleva corriente alterna es un conductor en el que entra, desde fuera, la onda que viaja por el aire o el dieléctrico que lo rodea (el capítulo 18 vio con el vector de Poynting que la energía de un cable viaja por fuera del cobre y entra por su superficie). Esa onda se apaga al penetrar, así que la corriente se concentra en una capa de espesor del orden de δ junto a la superficie: es el **efecto pelicular**. Si el radio a del hilo es mucho mayor que δ, la corriente circula por una corona de área 2π·a·δ en lugar de π·a², y la resistencia sube en la proporción:

R_ca/R_cc ≈ (π·a²)/(2π·a·δ) = a/(2δ)

Esa es la aproximación de alta frecuencia. Con el hilo de 1 mm de diámetro, a 1 MHz, sería 0,5/(2·0,066) ≈ 3,8. ¿Cuánto vale de verdad, y desde qué frecuencia empieza a contar? Para un hilo redondo y recto, lejos de otros conductores, el problema tiene solución exacta: la densidad de corriente dentro del hilo cumple una ecuación (la de difusión, que sale de Faraday y de la ley de Ohm puntual) cuya solución en coordenadas cilíndricas es una **función de Bessel**. La sección «Con el ordenador» la programa desde cero; aquí está el resultado, comparado con las dos aproximaciones clásicas (la de baja frecuencia, 1 + (a/δ)⁴/48, y la de alta, a/(2δ) + 1/4):

![Gráfica de la densidad de corriente dentro de un hilo redondo frente a la distancia al centro, de 0 en el eje a 1 en la superficie, normalizada al valor en la superficie. Cuatro curvas para cuatro relaciones entre el radio y la profundidad de penetración: con a/δ = 1, la densidad es casi uniforme, un 94 % en el centro; con a/δ = 2, baja al 56 % en el centro; con a/δ = 5, es menor del 12 % en toda la mitad interior y sube deprisa en el último quinto del radio; con a/δ = 10, toda la corriente va en una capa estrecha junto a la superficie. Para un hilo de cobre de 1 mm de diámetro, a/δ = 1 corresponde a unos 17 kHz, 2 a 70 kHz, 5 a 440 kHz y 10 a 1,75 MHz.](figures/21-skin-current.svg "Cómo se reparte la corriente en un hilo redondo según la relación entre su radio y la profundidad de penetración")

## Apantallar: absorción y reflexión

Un **blindaje** (una caja metálica, una lámina de cobre en una placa, la malla de un cable) protege de dos maneras que se suman en decibelios. Cuando la onda llega a la superficie del metal, casi toda **rebota**, por el salto de impedancia que acabas de calcular. Lo poco que entra se **atenúa** al atravesar el espesor t, un factor e por cada δ. Y lo que llega a la otra cara rebota otra vez en parte, en el salto del metal al aire. Es el modelo de Schelkunoff, el que usan los textos de compatibilidad electromagnética (Henry W. Ott, *Electromagnetic Compatibility Engineering*, Wiley, 2009, capítulo 6), con la **eficacia de apantallamiento** SE en decibelios repartida en tres términos:

- **Absorción**, A = 8,686·t/δ dB. No depende del tipo de onda, solo del espesor en profundidades de penetración.
- **Reflexión**, R = 20·log10(|Zw|/(4·|ηm|)) dB, con Zw la impedancia de la onda que llega y ηm la del metal. Es la pérdida de dos saltos de impedancia, al entrar y al salir, cuando el salto es grande.
- **Rebotes múltiples**, B, una corrección negativa que solo importa cuando la lámina es más fina que δ: lo que rebota en la cara de salida vuelve a la de entrada, rebota otra vez y se suma a lo que sale. Con A por encima de unos 10 dB se desprecia.

Los tres salen de tratar la lámina como un tramo de línea de transmisión con la impedancia y la γ del metal entre dos tramos con la impedancia de la onda, que es exactamente lo que es (capítulo 22). Ese cálculo exacto no necesita separar A, R y B:

```python
def blindaje_db(f, t, sigma, mur=1.0, zw=ETA0):
    """Eficacia de una lámina de espesor t con onda de impedancia zw a los dos lados (exacta)."""
    gamma, eta_m = propagacion(f, sigma=sigma, mur=mur)
    q = (zw - eta_m) / (zw + eta_m)
    paso = 4 * zw * eta_m / (zw + eta_m) ** 2 * cmath.exp(-gamma * t)
    transmision = paso / (1 - q**2 * cmath.exp(-2 * gamma * t))
    return -20 * math.log10(abs(transmision))

def partes_db(f, t, sigma, mur=1.0, zw=ETA0):
    _, eta_m = propagacion(f, sigma=sigma, mur=mur)
    absorcion = NP_A_DB * t / piel(f, sigma, mur)
    reflexion = 20 * math.log10(abs(zw) / (4 * abs(eta_m)))
    return absorcion, reflexion

SIGMA_AL = 3.77e7             # S/m, aluminio puro (2,65e-8 Ω·m)
for f in (50, 10e3, 1e6, 100e6):
    a, r = partes_db(f, 0.5e-3, SIGMA_AL)
    print(f"{f:8.0e} Hz: A = {a:6.1f}, R = {r:6.1f}, total exacto = {blindaje_db(f, 0.5e-3, SIGMA_AL):6.1f} dB")
print(round(blindaje_db(1e6, 0.5e-3, SIGMA_AL)))  # => 159
```

```text
   5e+01 Hz: A =    0.4, R =  149.3, total exacto =  131.0 dB
   1e+04 Hz: A =    5.3, R =  126.3, total exacto =  131.0 dB
   1e+06 Hz: A =   53.0, R =  106.3, total exacto =  159.3 dB
   1e+08 Hz: A =  529.8, R =   86.3, total exacto =  616.1 dB
```

Una caja de aluminio de 0,5 mm frente a una onda plana: más de 130 dB a cualquier frecuencia. A 50 Hz casi no absorbe (la lámina mide una vigésima parte de δ), pero refleja tanto que da igual; la corrección B es la diferencia entre A + R y el total exacto, unos −19 dB a 50 Hz y nada a partir del megahercio. Esas cifras son tan grandes que en la práctica nunca se alcanzan, y la razón está en dos cosas que la onda plana no tiene.

### El campo magnético cercano

Cerca de su fuente, a menos de λ/(2π), un campo no es una onda plana y su impedancia Zw = E/H no es η0. Cerca de una espira o de una bobina, donde manda el campo magnético, Zw es mucho menor que η0; cerca de un hilo con tensión y poca corriente, mucho mayor (el capítulo 26 deduce los dos casos con el dipolo elemental: Zw ≈ η0·2π·r/λ junto a una espira pequeña). Con Zw pequeña, el salto de impedancia hasta el metal es pequeño y la reflexión casi desaparece; solo queda la absorción, que a frecuencias bajas es nula. Con la fuente magnética a 10 cm del blindaje:

```python
def zw_magnetica(f, r):
    return ETA0 * 2 * math.pi * r / (C0 / f)

for f in (50, 10e3, 1e6):
    print(f"{f:8.0e} Hz: {blindaje_db(f, 0.5e-3, SIGMA_AL, zw=zw_magnetica(f, 0.1)):5.1f} dB")
print(round(blindaje_db(50, 0.5e-3, SIGMA_AL, zw=zw_magnetica(50, 0.1)), 1))  # => 2.7
```

```text
   5e+01 Hz:   2.7 dB
   1e+04 Hz:  37.6 dB
   1e+06 Hz: 105.7 dB
```

Frente al campo magnético de un transformador de 50 Hz, la misma caja de aluminio no hace **casi nada**: 2,7 dB, una reducción del campo de un 27 %. Es el porqué de un problema clásico: el zumbido de red que un transformador induce en un amplificador no se arregla con una caja de aluminio. Se arregla alejando la fuente, girándola, o con un material de μr alta (acero, mu-metal) que, en lugar de reflejar el campo, le ofrece un camino de baja reluctancia por dentro del blindaje (el circuito magnético del capítulo 2 de *Máquinas eléctricas y accionamientos*) y además lo absorbe mejor, porque δ baja con la raíz de μr. El modelo de Schelkunoff con Zw real es una aproximación (la impedancia del campo cercano es reactiva, no resistiva), pero el orden de magnitud y la tendencia son los que dan los textos y los que se miden.

![Gráfica de la eficacia de apantallamiento en decibelios frente a la frecuencia, de 10 Hz a 1 GHz en escala logarítmica, para una lámina de aluminio de 0,5 mm. En azul, frente a una onda plana: entre 130 y 160 dB hasta 1 MHz, y subiendo muy deprisa por encima. En amarillo, frente al campo magnético de una fuente a 10 cm: unos 3 dB a 50 Hz, 38 dB a 10 kHz y 106 dB a 1 MHz, uniéndose a la curva azul hacia los 10 MHz. En gris discontinuo, solo la absorción, que es despreciable por debajo de 10 kHz y crece con la raíz de la frecuencia. La escala vertical se corta en 200 dB. En negro discontinuo, lo que deja una ranura de 10 cm según la regla de Ott: 163 dB a 10 Hz, bajando 20 dB por década hasta 23,5 dB a 100 MHz y 3,5 dB a 1 GHz; queda por debajo de la curva de la onda plana a partir de unos 500 Hz y de la del campo magnético a partir de unos 300 kHz.](figures/21-shielding.svg "Una lámina de aluminio de 0,5 mm: excelente frente a ondas planas, inútil frente al campo magnético de baja frecuencia")

### Las ranuras

La segunda cosa es que una caja tiene juntas, tapas, agujeros para los cables y para ventilar. Una ranura en una superficie metálica interrumpe las corrientes que el campo induce en ella (son esas corrientes las que crean la onda reflejada), y se convierte en una antena que deja pasar el campo: radia como una antena de ranura, que resuena cuando su longitud L llega a media longitud de onda. Por debajo de eso, la regla de Ott (en la obra citada) para una ranura es:

SE ≈ 20·log10(λ/(2·L)) dB

```python
def ranura_db(f, longitud):
    return max(0.0, 20 * math.log10(C0 / f / (2 * longitud)))

print([round(ranura_db(f, 0.10), 1) for f in (30e6, 100e6, 1e9, 2e9)])  # => [34.0, 23.5, 3.5, 0.0]
```

Una ranura de 10 cm deja la caja en 23,5 dB a 100 MHz, por mucho que el aluminio dé más de 600. Y a 1,5 GHz, donde la ranura mide λ/2, en nada. Por eso el capítulo 17 de *Diseño de placas* insiste en que un blindaje bien cerrado funciona y uno mal cerrado no: lo que manda en una caja real es la **ranura más larga**, no el espesor ni el metal. Es mejor una fila de agujeros pequeños que una ranura larga del mismo área, y una tapa atornillada cada pocos centímetros que una tapa apoyada. Lo mismo pasa con un cable apantallado cuya malla llega a la caja por un «rabito»: la malla deja de ser una superficie continua justo donde tenía que cerrar el blindaje.

### Un plano de cobre en una placa

Un plano de 35 µm de una placa también apantalla. Frente a una onda plana, a 100 MHz, tiene más de cinco profundidades de penetración:

```python
print(round(35e-6 / piel(100e6), 2), "profundidades;", round(blindaje_db(100e6, 35e-6, SIGMA_CU)), "dB")  # => 5.3 profundidades; 134 dB
```

134 dB con una onda plana, que no es lo que se encuentra en una placa: allí los campos son cercanos, el plano tiene agujeros, vías, cortes y bordes, y el campo da la vuelta por los bordes. Lo que hace un plano de masa en una placa no es apantallar como una caja, sino dar a la corriente de retorno un camino justo debajo de la pista, que encierra el campo en el dieléctrico entre los dos (capítulo 9 de *Diseño de placas*): el efecto pelicular, de nuevo, hace que a alta frecuencia la corriente del plano vaya por su cara superior, la que mira a la pista.

## Con el ordenador

Vamos a calcular el efecto pelicular exacto de un hilo redondo. Dentro del conductor, la densidad de corriente cumple ∇²J = jωμσ·J (sale de combinar Faraday, ∇×**E** = −jωμ**H**, la ley de Ohm puntual **J** = σ**E** y Ampère sin la corriente de desplazamiento, despreciable dentro del cobre). Con la simetría de un hilo, J solo depende de ρ, y la solución que no se hace infinita en el eje es J(ρ) = J0(k·ρ), con k² = −jωμσ, es decir, k = (1 − j)/δ, y J0 la **función de Bessel** de orden cero. No hace falta saber más de ella que su serie de potencias, que vale para cualquier número complejo:

J0(x) = Σ (−1)ᵐ·(x/2)²ᵐ/(m!)²   y   J1(x) = Σ (−1)ᵐ·(x/2)²ᵐ⁺¹/(m!·(m + 1)!)

La serie converge para cualquier x; en el hilo de 1 mm a 1 MHz, |k·a| ≈ 11, y con 80 términos sobra:

```python
def bessel(orden, x, terminos=80):
    """J0 o J1 de un argumento complejo por su serie de potencias."""
    suma, termino = 0j, (x / 2) ** orden / math.factorial(orden)
    for m in range(terminos):
        suma += termino
        termino *= -(x / 2) ** 2 / ((m + 1) * (m + 1 + orden))
    return suma

print(round(bessel(0, 2.404825557695773).real, 12) == 0)  # => True
print(round(bessel(1, 1.0).real, 6))  # => 0.440051
```

Dos comprobaciones con valores de tabla: el primer cero de J0 está en 2,4048…, y J1(1) = 0,440051. La impedancia interna del hilo por unidad de longitud (la caída de tensión en la superficie entre la corriente total) sale de integrar J en la sección y del campo en la superficie:

Zi = k·J0(k·a)/(2π·a·σ·J1(k·a))

Su parte real es la resistencia en alterna y su parte imaginaria, ω por la inductancia interna. Para el hilo de 1 mm, a varias frecuencias, frente a las dos aproximaciones:

```python
def impedancia_interna(f, radio, sigma=SIGMA_CU):
    k = (1 - 1j) / piel(f, sigma)
    return k * bessel(0, k * radio) / (2 * math.pi * radio * sigma * bessel(1, k * radio))

def resistencia_cc(radio, sigma=SIGMA_CU):
    return 1 / (sigma * math.pi * radio**2)

A_HILO = 0.5e-3
for f in (50, 10e3, 100e3, 1e6):
    x = A_HILO / piel(f)
    exacto = impedancia_interna(f, A_HILO).real / resistencia_cc(A_HILO)
    print(f"{f:8.0e} Hz: a/δ = {x:5.2f}, exacto {exacto:6.3f},"
          f" baja f {1 + x**4 / 48:7.3f}, alta f {x / 2 + 0.25:6.3f}")
r_1mhz = impedancia_interna(1e6, A_HILO).real / resistencia_cc(A_HILO)
print(round(r_1mhz, 2))  # => 4.05
```

```text
   5e+01 Hz: a/δ =  0.05, exacto  1.000, baja f   1.000, alta f  0.277
   1e+04 Hz: a/δ =  0.76, exacto  1.007, baja f   1.007, alta f  0.628
   1e+05 Hz: a/δ =  2.39, exacto  1.450, baja f   1.683, alta f  1.446
   1e+06 Hz: a/δ =  7.57, exacto  4.045, baja f  69.268, alta f  4.033
```

A 50 Hz y a 10 kHz, el hilo de 1 mm trabaja entero. A 100 kHz, la frecuencia del buck de *Electrónica de potencia*, su resistencia ya es un 45 % mayor; la aproximación de baja frecuencia se pasa (1,68) y la de alta, gracias a su +1/4, acierta mucho mejor de lo que cabría esperar con a/δ = 2,4. A 1 MHz es cuatro veces la de continua y la de alta frecuencia acierta en un 0,3 %. Con a/δ por debajo de 1, la de baja frecuencia; por encima de 2, la de alta; entre medias, la exacta.

Falta una comprobación independiente: la potencia que disipa el hilo tiene que ser la misma calculada con Zi que integrando la pérdida de Joule punto a punto, |J|²/(2σ) en cada corona de radio ρ y área 2π·ρ·dρ (capítulo 11), con la corriente normalizada a 1 A de pico. La integral se hace sumando coronas finas, por el punto medio de cada una (capítulo 2):

```python
def potencia_por_metro(f, radio, coronas=2000, sigma=SIGMA_CU):
    """Pérdida de Joule integrada en la sección, con 1 A de pico."""
    k = (1 - 1j) / piel(f, sigma)
    paso = radio / coronas
    centros = [(n + 0.5) * paso for n in range(coronas)]
    j_rel = [bessel(0, k * r) for r in centros]
    corriente = sum(j * 2 * math.pi * r * paso for j, r in zip(j_rel, centros))
    return sum(abs(j / corriente) ** 2 / (2 * sigma) * 2 * math.pi * r * paso
               for j, r in zip(j_rel, centros))

p_joule = potencia_por_metro(1e6, A_HILO)
p_zi = impedancia_interna(1e6, A_HILO).real / 2
print(round(p_joule / p_zi, 4))  # => 1.0
```

Las dos coinciden. Con la misma función `bessel` se dibuja la figura de la densidad de corriente: el cociente |J0(k·ρ)/J0(k·a)| para cada ρ.

El efecto pelicular no es lo único que sube la resistencia de un hilo en alterna. Si hay otros conductores cerca con corriente (las otras espiras de una bobina, el otro hilo de un par), sus campos empujan la corriente hacia un lado del hilo: es el **efecto de proximidad**, que en una bobina de varias capas puede ser mucho mayor que el pelicular, y que no tiene solución sencilla. Por eso un transformador de alta frecuencia usa hilo de Litz (capítulo 4 de *Electrónica de potencia*): muchos hilos finos, cada uno más delgado que δ, aislados y trenzados para que todos recorran por igual el interior y el exterior del haz.

## Resumen

- En un dieléctrico lineal sin pérdidas, la onda va a c/√(εr·μr) y su impedancia es η0·√(μr/εr). El índice de refracción es n = √(εr·μr) y la longitud de onda se acorta a λ0/n. La permitividad de los materiales reales depende de la frecuencia (dispersión).
- Las pérdidas se reúnen en la **permitividad compleja**, εc = ε′·(1 − j·tan δ) − jσ/ω. La constante de propagación γ = α + jβ = jω·√(μ·εc) da la atenuación α (en Np/m; 1 Np = 8,686 dB) y la fase β. Con pocas pérdidas, α ≈ β·tan δ/2.
- El cociente σ/(ωε) decide si un material es dieléctrico o conductor a una frecuencia dada; el agua de mar cambia hacia los 900 MHz.
- En un buen conductor, α = β = 1/δ, con δ = 1/√(π·f·μ·σ): 9,3 mm a 50 Hz, 66 µm a 1 MHz y 2,1 µm a 1 GHz en el cobre. La impedancia del metal es (1 + j)/(σ·δ), de miliohmios, y su parte real es la **resistencia superficial**.
- En un hilo redondo, la corriente se concentra junto a la superficie; la solución exacta es una función de Bessel, y R_ca/R_cc tiende a a/(2δ) + 1/4 cuando el radio supera unas pocas δ.
- Un blindaje atenúa por **reflexión** (el salto de impedancia) y por **absorción** (8,7 dB por cada δ de espesor). Frente a ondas planas, cualquier lámina metálica da más de 100 dB; frente al campo magnético cercano de baja frecuencia, la reflexión desaparece y una lámina de aluminio no hace casi nada.
- En una caja real mandan las **ranuras**: SE ≈ 20·log10(λ/(2L)) con L la ranura más larga.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Explica con tus palabras por qué la corriente alterna va por la superficie de un conductor y no por el centro, sin usar la palabra «onda».</summary>

Imagina el hilo como un haz de filamentos concéntricos. Cada filamento está rodeado por el campo magnético de toda la corriente que va por dentro de él, y abraza todo el campo que hay fuera de él. Un filamento del centro abraza todo el flujo magnético del hilo; uno de la superficie, solo el de fuera. Por eso el filamento del centro tiene más inductancia que el de la superficie. En continua da igual, porque la inductancia no cuenta y la corriente se reparte por resistencia, a partes iguales por unidad de área. En alterna, cada filamento tiene una impedancia R + jωL, y la corriente prefiere los de menos impedancia: los de fuera. Cuanto más alta la frecuencia, más pesa la diferencia de inductancias y más se concentra la corriente. La profundidad δ es la distancia a la que la reactancia de esa diferencia de flujo iguala a la resistencia: por eso depende de la raíz de f·μ·σ. La descripción con una onda que entra desde fuera y se apaga es la misma física contada desde los campos.
</details>

<details class="ej" markdown="1">
<summary>2. Una bobina de un buck de 500 kHz va a llevar 3 A eficaces de rizado. ¿Qué diámetro de hilo de cobre tiene sentido usar? Calcula la resistencia en alterna de un hilo de 1 mm y de cuatro hilos de 0,5 mm en paralelo (sin efecto de proximidad).</summary>

```python
def r_ca_por_metro(f, radio, hilos=1):
    return impedancia_interna(f, radio).real / hilos

r_uno = r_ca_por_metro(500e3, 0.5e-3)
r_cuatro = r_ca_por_metro(500e3, 0.25e-3, hilos=4)
print(round(piel(500e3) * 1e3, 3), "mm de piel")  # => 0.093 mm de piel
print(round(r_uno * 1e3, 1), round(r_cuatro * 1e3, 1), "mΩ/m")  # => 64.6 35.1 mΩ/m
print(round(resistencia_cc(0.5e-3) * 1e3, 1), "mΩ/m en continua")  # => 22.0 mΩ/m en continua
```

A 500 kHz la piel mide 0,093 mm, y un hilo de 1 mm (radio de 5,4 δ) tiene casi el triple de su resistencia en continua: 65 frente a 22 mΩ/m. Cuatro hilos de 0,5 mm tienen la misma sección de cobre, pero cada uno con un radio de 2,7 δ, así que la corriente aprovecha más área: 35 mΩ/m, casi la mitad. Con más hilos más finos se acercaría a los 22 mΩ/m de continua; es la idea del hilo de Litz. La advertencia del ejercicio es seria: en una bobina real, el efecto de proximidad entre capas puede deshacer parte de la ganancia si los hilos no están trenzados para intercambiar su posición.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero quiere quitar el zumbido de 50 Hz que capta la entrada de un amplificador de micrófono, a 5 cm de un transformador de red, poniendo entre los dos una chapa de cobre de 1 mm. ¿Funcionará? ¿Y una de acero de 1 mm con μr = 500 y σ = 10⁷ S/m (valores orientativos: los dos varían mucho de un acero a otro)?</summary>

```python
for nombre, sigma, mur in [("cobre", SIGMA_CU, 1.0), ("acero", 1e7, 500)]:
    se = blindaje_db(50, 1e-3, sigma, mur, zw=zw_magnetica(50, 0.05))
    print(nombre, round(piel(50, sigma, mur) * 1e3, 2), "mm de piel,", round(se, 1), "dB")
# cobre 9.35 mm de piel, 3.9 dB · acero 1.01 mm de piel, 15.4 dB
print(round(blindaje_db(50, 1e-3, 1e7, 500, zw=zw_magnetica(50, 0.05)), 1))  # => 15.4
```

El cobre hace muy poco, unos 4 dB: 1 mm es una décima parte de su δ a 50 Hz y, frente a un campo magnético cercano, la reflexión es pequeña. El acero, con δ de 1 mm gracias a su μr, absorbe un neper y da unos 15 dB, algo menos de una quinta parte del campo: se nota, pero no lo elimina. En la práctica, frente al campo de un transformador, lo que de verdad funciona es lo que no depende del blindaje: alejar el transformador (el campo de un dipolo magnético cae con el cubo de la distancia, capítulo 14), girarlo para que su flujo de dispersión no atraviese el lazo de la entrada, reducir el área de ese lazo con un par trenzado, o usar un transformador toroidal, que dispersa mucho menos. Y si hace falta blindar, mu-metal, con μr de decenas de miles, envolviendo la fuente o el circuito sensible. El modelo de Schelkunoff es aproximado en campo cercano, pero la conclusión (cobre casi inútil, acero algo mejor) no cambia.
</details>
