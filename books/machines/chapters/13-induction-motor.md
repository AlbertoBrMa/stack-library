# El motor de inducción

Si entras en una fábrica, en una depuradora o en el cuarto de máquinas de un edificio, casi todo lo que gira lo mueve un **motor de inducción** trifásico de jaula de ardilla: bombas, ventiladores, compresores, cintas, ascensores antiguos, el husillo de una fresadora. No tiene escobillas, ni imanes, ni ningún contacto con el rotor; se fabrica con chapa, aluminio inyectado y cobre, dura décadas y arranca enchufándolo a la red. Su truco es el que dejó planteado el capítulo 11: el campo giratorio del estátor **induce** corrientes en el rotor, y esas corrientes, empujadas por el mismo campo, lo hacen girar.

En este capítulo entenderás por qué el rotor nunca alcanza al campo (el **deslizamiento**), cómo el rotor se comporta como el secundario de un transformador cuya frecuencia depende de la velocidad, y cómo eso lleva al **circuito equivalente por fase**, la herramienta con la que se calcula todo lo demás: corriente, factor de potencia, par, pérdidas y rendimiento. Lo aplicarás al **motor de referencia** del libro, que se usa también en los capítulos 14, 15, 22 y 25 a 27, y verás cómo se sacan sus parámetros de dos ensayos. En la mesa construirás una maqueta del circuito equivalente con resistencias y bobinas.

## Por qué gira y por qué no alcanza al campo

El rotor más común es una **jaula de ardilla**: barras de aluminio (o de cobre, en los motores de alto rendimiento) metidas en las ranuras de un cilindro de chapas y unidas en cortocircuito por dos anillos en los extremos. En los motores pequeños y medianos, barras y anillos se inyectan de una pieza.

Coloca esa jaula dentro del campo giratorio de un estátor de p pares de polos, que gira a la velocidad de sincronismo n_s = 60·f/p. Si el rotor está parado, las barras ven pasar el campo a n_s y en cada una se induce una tensión, e = B·l·v (capítulo 3). Como las barras están en cortocircuito, circulan corrientes; y una corriente en un campo sufre una fuerza, F = B·I·l, que (ley de Lenz) tiende a reducir la causa que la produce: el movimiento relativo entre el campo y las barras. El rotor es arrastrado en el sentido del campo.

A medida que el rotor se acelera, las barras ven pasar el campo más despacio, las tensiones inducidas bajan, las corrientes bajan y el par baja. Si el rotor llegara a la velocidad de sincronismo, el campo estaría quieto respecto a las barras: no habría tensión inducida, ni corriente, ni par. Por eso un motor de inducción nunca llega a n_s por sí solo; se queda a una velocidad n algo menor, donde el par que produce iguala el que pide la carga más su propio rozamiento. La diferencia relativa es el **deslizamiento**:

**s = (n_s − n)/n_s**

```python
import cmath
import math

F, P = 50.0, 2                       # el motor de referencia: 50 Hz, 4 polos
N_S = 60 * F / P

def deslizamiento(n, n_s=N_S):
    return (n_s - n) / n_s

s_nom = deslizamiento(1447.5)
print(f"s = {s_nom:.3f}, frecuencia del rotor: {s_nom * F:.2f} Hz")  # => s = 0.035, frecuencia del rotor: 1.75 Hz
```

Con el deslizamiento nominal del motor de referencia, s = 0,035, el campo adelanta a las barras 52,5 rpm, y las corrientes del rotor tienen una frecuencia de s·f = 1,75 Hz. Esa frecuencia pequeña es clave: el rotor «vive» a 1,75 Hz, aunque el estátor esté a 50.

Lo que ve el estátor, sin embargo, es otra cosa. Las corrientes del rotor, a s·f, forman su propia onda de fmm, que gira respecto al rotor a s·n_s. Como el rotor gira a n = (1 − s)·n_s, esa onda gira respecto al estátor a n + s·n_s = n_s: exactamente a la velocidad del campo del estátor. Es la condición de par medio del capítulo 11, y se cumple a cualquier velocidad del rotor. El motor de inducción no necesita sincronizar nada: lo hace la física.

## El rotor es el secundario de un transformador

Visto desde los devanados, un motor de inducción parado es un **transformador** (capítulo 6): el estátor es el primario, el rotor un secundario en cortocircuito, y el entrehierro hace el circuito magnético peor (con mucha más corriente de magnetización que un transformador, porque el aire del entrehierro tiene una reluctancia enorme comparada con el hierro).

Con el rotor girando, la diferencia es la frecuencia. Si E₂ es la tensión que se induciría en el rotor parado (por fase, a la frecuencia f), con deslizamiento s se induce:

- una tensión **s·E₂**, porque el campo pasa s veces más despacio por las barras (la tensión inducida es proporcional a la frecuencia, capítulo 11);
- en un circuito de resistencia R₂ (que no depende de la frecuencia, salvo el efecto pelicular del capítulo 14) y reactancia de dispersión **s·X₂** (la reactancia es ω·L, y la frecuencia del rotor es s·f).

La corriente del rotor es entonces:

I₂ = s·E₂ / (R₂ + j·s·X₂) = **E₂ / (R₂/s + j·X₂)**

La segunda forma, dividiendo arriba y abajo entre s, es el truco del circuito equivalente: un circuito a la frecuencia **f** del estátor, con la reactancia X₂ del rotor parado y una resistencia que **depende del deslizamiento**, R₂/s. La corriente es la misma (en módulo y en su ángulo respecto a E₂), y la máquina se puede tratar como un transformador con una carga resistiva variable.

## El circuito equivalente por fase

Juntando el estátor (con su resistencia R₁ y su reactancia de dispersión X₁), la rama de magnetización (la reactancia X_m, que lleva la corriente que crea el flujo del entrehierro) y el rotor referido al estátor (R₂′ y X₂′, con la relación de espiras del capítulo 6 aplicada como en el transformador), queda el **circuito equivalente por fase**:

![Esquema eléctrico del circuito equivalente por fase del motor de inducción, en estrella. Entre el borne de fase y el neutro se aplica la tensión de fase V1 de 230,9 V. En serie desde el borne: la resistencia del estátor R1 de 1,4 ohmios y su reactancia de dispersión X1 de 2,2 ohmios, hasta un nudo. Del nudo al neutro baja la rama de magnetización, la reactancia Xm de 75 ohmios, por la que circula Im; la tensión de ese nudo es E1. Del nudo sigue, en serie, la reactancia de dispersión del rotor X2' de 2,2 ohmios y la resistencia R2'/s, con R2' de 1,1 ohmios, que vuelve al neutro; por ella circula I2'. La resistencia R2'/s está dibujada partida en dos: R2', que representa las pérdidas en el cobre del rotor, y R2'·(1−s)/s, cuya potencia es la mecánica.](figures/13-equivalent-circuit.svg "El motor de inducción por fase: un transformador cuya carga es una resistencia que depende del deslizamiento")

El motor de referencia del libro es un motor trifásico de jaula de ardilla de 4 kW, 400 V entre fases en estrella, 50 Hz y 4 polos, con parámetros típicos de un motor de ese tamaño (no es un catálogo): R₁ = 1,4 Ω, R₂′ = 1,1 Ω, X₁ = X₂′ = 2,2 Ω y X_m = 75 Ω, a 50 Hz; pérdidas mecánicas de 60 W; inercia del rotor de 0,012 kg·m²; pérdidas en el hierro despreciadas en este modelo base (el ejercicio 2 las añade). Su punto nominal está en s = 0,035.

```python
V_LINEA = 400.0
V1 = V_LINEA / math.sqrt(3)          # tensión de fase en estrella
R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0
P_MEC = 60.0                         # pérdidas mecánicas, W
W_S = 2 * math.pi * F / P            # velocidad de sincronismo, rad/s

def motor(s, v1=V1, r2=R2):
    """Corrientes de estátor y de rotor (fasores) y potencia en el entrehierro con deslizamiento s."""
    z2 = complex(r2 / s, X2)
    zm = complex(0, XM)
    z = complex(R1, X1) + z2 * zm / (z2 + zm)
    i1 = v1 / z
    i2 = i1 * zm / (z2 + zm)
    p_ag = 3 * abs(i2) ** 2 * r2 / s
    return i1, i2, p_ag

i1, i2, p_ag = motor(s_nom)
print(f"I1 = {abs(i1):.2f} A, I2' = {abs(i2):.2f} A, cos φ = {math.cos(cmath.phase(i1)):.3f}")  # => I1 = 7.55 A, I2' = 6.79 A, cos φ = 0.877
print(f"par = {p_ag / W_S:.1f} N·m")  # => par = 27.7 N·m
```

En el punto nominal: 7,55 A por fase con un factor de potencia de 0,877 inductivo y 27,7 N·m de par electromagnético. Fíjate en que I₁ es mayor que I₂′: la diferencia (vectorial) es la corriente de magnetización, que el motor necesita para mantener su flujo y que no hace trabajo.

## A dónde va la potencia

La potencia que entra por los tres bornes, P₁ = 3·V₁·I₁·cos φ, recorre el circuito equivalente de izquierda a derecha:

1. **Pérdidas en el cobre del estátor**: 3·R₁·I₁².
2. **Pérdidas en el hierro** del estátor, que este modelo base desprecia (el ejercicio 2 las incluye con una resistencia en paralelo con X_m). Las del rotor son casi nulas: su hierro trabaja a s·f, una frecuencia muy baja.
3. Lo que cruza el entrehierro es la **potencia en el entrehierro**, P_ag = 3·I₂′²·R₂′/s. Es la potencia que el campo giratorio transmite al rotor, y como el campo gira a ω_s y empuja al rotor con un par T, **P_ag = T·ω_s**. De ahí sale el par sin pasar por ninguna fuerza: T = P_ag/ω_s.
4. De P_ag, una parte se quema en las barras: las **pérdidas en el cobre del rotor**, 3·I₂′²·R₂′ = **s·P_ag**.
5. El resto, **(1 − s)·P_ag**, es la potencia mecánica interna, T·ω (con ω = (1 − s)·ω_s, la velocidad del rotor). Es la potencia de la resistencia R₂′·(1 − s)/s de la figura.
6. De la potencia mecánica, las pérdidas mecánicas (rozamiento de los rodamientos y el ventilador de refrigeración, 60 W) se quedan dentro, y lo que llega al eje es la potencia útil.

```python
p1 = 3 * V1 * abs(i1) * math.cos(cmath.phase(i1))
p_cu1 = 3 * R1 * abs(i1) ** 2
p_cu2 = s_nom * p_ag
p_mi = (1 - s_nom) * p_ag
p_util = p_mi - P_MEC
for nombre, valor in (("entrada", p1), ("cobre estátor", p_cu1), ("entrehierro", p_ag),
                      ("cobre rotor", p_cu2), ("mecánica interna", p_mi), ("útil", p_util)):
    print(f"{nombre:>17}: {valor:6.0f} W")
print(f"rendimiento: {p_util / p1:.3f}, par en el eje: {p_util / (W_S * (1 - s_nom)):.2f} N·m")  # => rendimiento: 0.902, par en el eje: 27.28 N·m
```

```text
          entrada:   4586 W
    cobre estátor:    239 W
      entrehierro:   4347 W
      cobre rotor:    152 W
 mecánica interna:   4194 W
             útil:   4134 W
```

![Diagrama de flujo de potencia del motor de referencia en su punto nominal, con s igual a 0,035, como una cadena de cajas de izquierda a derecha. La potencia de entrada, 4586 W, pierde 239 W en el cobre del estátor y llega al entrehierro con 4347 W. De ahí, 152 W, el deslizamiento por la potencia en el entrehierro, se pierden en el cobre del rotor, y quedan 4194 W de potencia mecánica interna. Las pérdidas mecánicas de 60 W dejan 4134 W útiles en el eje. Las pérdidas salen hacia abajo de cada paso, en cajas amarillas.](figures/13-power-flow.svg "De los bornes al eje: lo que se pierde en cada paso del circuito equivalente")

El rendimiento sale del 90,2 %, algo optimista porque faltan las pérdidas en el hierro y las adicionales (las que la norma de ensayos llama pérdidas adicionales en carga, por los armónicos y las corrientes parásitas que el modelo no ve); el capítulo 27 compara con las clases de rendimiento de la IEC 60034-30-1. Y la potencia útil sale de 4,13 kW, algo por encima de los 4 kW «nominales»: en este modelo, los 4 kW justos se dan con s ≈ 0,034. Las placas redondean a la potencia normalizada inmediatamente inferior.

La relación **P_cu2 = s·P_ag** merece una pausa, porque es la ley más útil del motor de inducción: **el deslizamiento es la fracción de la potencia que cruza el entrehierro que se quema en el rotor**. Un motor que trabaja con un 3,5 % de deslizamiento pierde un 3,5 % en sus barras; uno que trabaja al 50 % (frenado por una carga demasiado grande, o arrancando) quema la mitad. Por eso un motor de inducción se calienta mucho durante un arranque largo y por eso la regulación de velocidad «a base de deslizamiento» (subiendo la resistencia del rotor, como en los rotores bobinados del capítulo 14) es tan ineficiente.

## El diagrama fasorial

Los mismos números, dibujados. Con la tensión de fase como referencia, la corriente del estátor va retrasada 28,7° (arccos 0,877); la del rotor, casi en fase con la tensión del entrehierro E₁, porque a deslizamientos pequeños R₂′/s = 31,4 Ω domina sobre X₂′ = 2,2 Ω; y la de magnetización, 90° por detrás de E₁:

```python
zm = complex(0, XM)
e1 = V1 - complex(R1, X1) * i1
im = e1 / zm
for nombre, fasor in (("V1", V1 + 0j), ("E1", e1), ("I1", i1), ("I2'", i2), ("Im", im)):
    print(f"{nombre:>3}: {abs(fasor):7.2f} ∠ {math.degrees(cmath.phase(fasor)):6.1f}°")
```

```text
 V1:  230.94 ∠    0.0°
 E1:  213.91 ∠   -2.5°
 I1:    7.55 ∠  -28.7°
I2':    6.79 ∠   -6.5°
 Im:    2.85 ∠  -92.5°
```

![Diagrama fasorial del motor de referencia en su punto nominal. Sobre el eje horizontal, la tensión de fase V1 de 230,9 V. Un poco por debajo, a −2,5 grados, la tensión del entrehierro E1 de 213,9 V. Las corrientes, a otra escala: la del estátor I1, de 7,55 A, a −28,7 grados; la del rotor referida I2', de 6,79 A, a −6,5 grados, casi en fase con E1; y la de magnetización Im, de 2,85 A, a −92,5 grados, perpendicular a E1. I1 es la suma de I2' y de Im.](figures/13-phasor.svg "Tensiones y corrientes por fase en el punto nominal: la corriente de magnetización explica el factor de potencia")

E₁ es un 7 % menor que V₁: la caída en R₁ y X₁ con la corriente nominal. Y la corriente de magnetización, casi 2,9 A, es el 38 % de la nominal. En un transformador de potencia sería del orden del 1 %; aquí la impone el entrehierro, por estrecho que sea. Ese es el origen del factor de potencia de los motores de inducción, siempre inductivo y que empeora mucho cuando trabajan con poca carga (la corriente de magnetización no baja con la carga, y la activa sí): un motor sobredimensionado tiene peor factor de potencia que uno bien elegido.

```python
for s in (0.035, 0.015, 0.005):
    i1_s, _, _ = motor(s)
    print(f"s = {s:.3f}: {abs(i1_s):5.2f} A, cos φ = {math.cos(cmath.phase(i1_s)):.3f}")
```

```text
s = 0.035:  7.55 A, cos φ = 0.877
s = 0.015:  4.26 A, cos φ = 0.697
s = 0.005:  3.15 A, cos φ = 0.330
```

## El circuito aproximado

Para cuentas rápidas se usa a menudo el **circuito aproximado**, que lleva la rama de magnetización a los bornes, delante de R₁ y X₁. Así la corriente del rotor sale de una sola división:

```python
def motor_aproximado(s):
    i2 = V1 / complex(R1 + R2 / s, X1 + X2)
    return i2, 3 * abs(i2) ** 2 * R2 / s / W_S

i2_a, par_a = motor_aproximado(s_nom)
print(f"I2' = {abs(i2_a):.2f} A, par = {par_a:.1f} N·m")  # => I2' = 6.97 A, par = 29.2 N·m
```

Un 5 % de error en el par a deslizamiento nominal, porque el circuito aproximado aplica toda la tensión de la red al rotor, sin la caída en R₁ y X₁. Para motores grandes (en los que X_m es enorme frente a X₁) el error es menor; para los pequeños, como el de referencia, conviene el circuito completo. En este libro, todos los cálculos usan el completo; el aproximado sirve para estimar de cabeza.

## Sacar los parámetros: dos ensayos

¿De dónde salen R₁, R₂′, X₁, X₂′ y X_m de un motor real? El fabricante no los suele publicar, pero se miden con tres ensayos sencillos (la norma IEC 60034-28 describe cómo obtener de ensayos los parámetros del circuito equivalente de los motores de jaula de baja tensión):

1. **Resistencia en continua.** Con un óhmetro de cuatro hilos entre dos bornes de un motor en estrella: 2·R₁. Con la temperatura del ensayo anotada, porque el cobre sube un 0,39 % por grado.
2. **Ensayo en vacío.** A tensión nominal y sin carga, el motor gira casi en sincronismo: R₂′/s es enorme y la rama del rotor casi no lleva corriente. Lo que se mide es la corriente de magnetización (y, en un motor real, las pérdidas en el hierro y mecánicas). La reactancia que se ve es X₁ + X_m.
3. **Ensayo con el rotor bloqueado.** Con el eje sujeto (s = 1) y una tensión reducida, la que hace circular la corriente nominal. R₂′ es ahora pequeña frente a X_m, y casi toda la corriente va por el rotor: se ve R₁ + R₂′ y X₁ + X₂′.

Simula los dos ensayos sobre el modelo y comprueba que la identificación devuelve los parámetros. En vacío, el deslizamiento es el que hace que el par cubra los 60 W de pérdidas mecánicas:

```python
# Ensayo en vacío: buscar el deslizamiento con el que la potencia mecánica son las pérdidas.
bajo, alto = 1e-6, 0.01
for _ in range(80):
    s0 = (bajo + alto) / 2
    if motor(s0)[2] * (1 - s0) < P_MEC:
        bajo = s0
    else:
        alto = s0
i0, _, _ = motor(s0)
p0 = 3 * V1 * abs(i0) * math.cos(cmath.phase(i0))
q0 = 3 * V1 * abs(i0) * math.sin(-cmath.phase(i0))
print(f"vacío: {N_S * (1 - s0):.1f} rpm, {abs(i0):.2f} A, {p0:.0f} W")  # => vacío: 1499.3 rpm, 2.99 A, 98 W

# Ensayo con el rotor bloqueado a la corriente nominal.
z_cc = V1 / motor(1.0)[0]
v_cc = 7.55 * abs(z_cc)
p_cc = 3 * 7.55**2 * z_cc.real
print(f"rotor bloqueado: {v_cc * math.sqrt(3):.1f} V entre fases, {p_cc:.0f} W")  # => rotor bloqueado: 65.2 V entre fases, 417 W
```

Ahora, haz como si solo tuvieras las medidas (tensión, corriente y potencia de cada ensayo, y R₁ del óhmetro):

```python
r1_medida = 1.4
r_cc = p_cc / (3 * 7.55**2)
x_cc = math.sqrt((v_cc / 7.55) ** 2 - r_cc**2)
x1_est = x2_est = x_cc / 2                         # reparto a partes iguales, motores de clase A
r2_est = r_cc - r1_medida
xm_est = q0 / (3 * abs(i0) ** 2) - x1_est
r2_corr = r2_est * ((x2_est + xm_est) / xm_est) ** 2   # corrección por la rama de magnetización
print(f"X1 = X2' = {x1_est:.2f} Ω, Xm = {xm_est:.1f} Ω, R2' = {r2_est:.3f} Ω, corregida {r2_corr:.3f} Ω")  # => X1 = X2' = 2.18 Ω, Xm = 75.0 Ω, R2' = 1.038 Ω, corregida 1.099 Ω
```

Las reactancias salen casi exactas. R₂′ sale un 6 % baja en la primera estimación, porque con el rotor bloqueado una pequeña parte de la corriente se va por X_m; la corrección, que tiene en cuenta ese reparto, la deja en 1,099 Ω. Tres cosas que el ensayo real añade y este no: las pérdidas en el hierro (aparecen como potencia activa en vacío, más allá de las mecánicas), la saturación (X_m cambia con la tensión: hay que medir a la tensión nominal) y el **efecto pelicular** del rotor: con el rotor bloqueado a 50 Hz, la corriente se concentra en la parte exterior de las barras y R₂′ sale mayor que la que tendrá a 1,75 Hz en marcha. Por eso el ensayo de rotor bloqueado se hace, cuando se puede, a una frecuencia reducida, más cercana a la que verá el rotor en marcha; la edición de 2012 de la IEC 60034-28 añade como alternativa un ensayo con varios puntos de carga (el capítulo 14 vuelve sobre el efecto pelicular).

## Rotor bobinado y otras jaulas

La jaula no es la única forma de hacer el rotor. El **rotor bobinado** lleva un devanado trifásico como el del estátor, con sus extremos en tres **anillos rozantes** que, a través de escobillas, permiten conectar resistencias exteriores. Subir la resistencia del rotor cambia la curva de par (capítulo 14): era la forma de arrancar con mucho par y poca corriente antes de los variadores, y todavía se usa en grúas, molinos y, con un convertidor en lugar de las resistencias, en los aerogeneradores doblemente alimentados (capítulo 15).

En la jaula, la forma de las barras importa: barras profundas o dobles jaulas aprovechan el efecto pelicular para tener más resistencia al arrancar y menos en marcha. Y casi todas las jaulas tienen las barras **inclinadas** respecto al eje, alrededor de un paso de ranura: así cada barra ve el campo de varias ranuras a la vez, y se reducen los pares parásitos y el ruido que producen los armónicos de ranura. Si alguna vez desmontas un motor, lo verás en la superficie del rotor.

## En la mesa

Un motor de 400 V no se toca en este libro. Lo que sí puedes montar es el **circuito equivalente** del motor de referencia, a escala, con resistencias y bobinas, y comprobar con el generador de funciones y el osciloscopio que se comporta como dicen las cuentas: cómo cambian la corriente, el desfase y la potencia «mecánica» con el deslizamiento.

Para que las piezas sean razonables, escala las impedancias por 10 y súbelo todo a 5 kHz: una reactancia de 22 Ω a 5 kHz es una bobina de 0,70 mH (usa la de 680 µH, valor normalizado), y la de 750 Ω es una de 23,9 mH (usa la de 22 mH). La resistencia del estátor, 14 Ω, la forman una resistencia de 10 Ω que hace de **shunt** para medir la corriente (el osciloscopio entre sus bornes, en modo diferencial o con las dos sondas y la resta) más una de 3,9 Ω. La resistencia R₂′/s = 11 Ω/s la eliges tú según el deslizamiento que quieras representar: 11 Ω es el rotor parado (s = 1), 22 Ω es s = 0,5, 47 Ω es s ≈ 0,234, 110 Ω es s = 0,1 y 330 Ω es s ≈ 0,033, cerca del nominal.

Mide en cada caso, con el generador a 5 kHz y unos 2 V de amplitud: la tensión a la entrada (después del generador, para no depender de sus 50 Ω de salida), la del shunt (la corriente) y la de R₂′/s. La impedancia de entrada es la división; el desfase entre tensión y corriente se lee en el osciloscopio; y la potencia en R₂′/s, |V_R|²/R, es la potencia en el entrehierro de la maqueta, proporcional al par. La simulación:

```spice
Maqueta del circuito equivalente: impedancias x10 a 5 kHz
V1 in 0 ac 1
Rsh in a 10
R1 a b 3.9
L1 b m 680u
Lm m 0 22m
L2 m c 680u
R2 c 0 11
.control
ac lin 1 5k 5k
let const.p1 = mag(v(c))^2/11
let zin = mag(v(in)/i(V1))
let fase = 180/pi*ph(-v(in)/i(V1))
print zin  $ => 48,7 Ohm
print fase  $ => 60,1
alter R2 = 47
ac lin 1 5k 5k
let zin = mag(v(in)/i(V1))
let par = mag(v(c))^2/47/const.p1
print zin  $ => 73,4 Ohm
print par  $ => 1,876
alter R2 = 330
ac lin 1 5k 5k
let zin = mag(v(in)/i(V1))
let fase = 180/pi*ph(-v(in)/i(V1))
let par = mag(v(c))^2/330/const.p1
print zin  $ => 314 Ohm
print fase  $ => 30,8
print par  $ => 0,596
.endc
.end
```

Y lo que daría el motor de referencia en los mismos puntos, con sus impedancias reales multiplicadas por 10:

```python
for r in (11, 22, 47, 110, 330):
    s = 11 / r
    i1_s, _, p_s = motor(s)
    z = V1 / i1_s
    print(f"{r:3d} Ω (s = {s:.3f}): |Z| = {10 * abs(z):5.1f} Ω, φ = {math.degrees(cmath.phase(z)):4.1f}°, "
          f"par relativo {p_s / motor(1.0)[2]:.3f}")
```

```text
 11 Ω (s = 1.000): |Z| =  49.9 Ω, φ = 60.7°, par relativo 1.000
 22 Ω (s = 0.500): |Z| =  56.0 Ω, φ = 51.7°, par relativo 1.584
 47 Ω (s = 0.234): |Z| =  74.2 Ω, φ = 38.4°, par relativo 1.923
110 Ω (s = 0.100): |Z| = 129.4 Ω, φ = 26.6°, par relativo 1.457
330 Ω (s = 0.033): |Z| = 318.2 Ω, φ = 29.3°, par relativo 0.624
```

La maqueta simulada (con las bobinas normalizadas de 680 µH y 22 mH, que son un 3 y un 8 % menores que las exactas) sigue al motor con un error de pocos por ciento. Lo que tienes que ver en la mesa:

| Medida (generador a 5 kHz) | Esperado (simulado) | Margen razonable |
|---|---|---|
| Impedancia de entrada con 11 Ω (rotor parado) | 48,7 Ω, corriente retrasada 60° | ±10 % y ±5° |
| Impedancia de entrada con 47 Ω (cerca del par máximo) | 73,4 Ω | ±10 % |
| Potencia en R₂′/s con 47 Ω, relativa a la de 11 Ω | 1,88 | de 1,6 a 2,1 |
| Impedancia de entrada con 330 Ω (casi nominal) | 314 Ω, retrasada 31° | ±10 % y ±5° |
| Potencia en R₂′/s con 330 Ω, relativa a la de 11 Ω | 0,60 | de 0,5 a 0,7 |

El margen sale de las tolerancias de las bobinas (±10 % es lo habitual) y de su resistencia interna. La de 22 mH tiene una resistencia de hilo de decenas de ohmios (mídela con el óhmetro): en la maqueta hace el papel de las pérdidas en el hierro, que el motor de referencia no tiene, y explica que en vacío la corriente salga algo menos retrasada que en la simulación. La de 680 µH, de algún ohmio, se puede descontar de los 3,9 Ω del estátor.

## Avería

Un compañero monta la maqueta y le salen unos números rarísimos: la impedancia de entrada es de unos 14 Ω tanto con 330 Ω (casi el punto nominal) como con 11 Ω (rotor parado), y la corriente va retrasada solo unos 4°, casi en fase con la tensión. La potencia en R₂′/s es minúscula en todos los casos. Ha comprobado las resistencias con el óhmetro y están bien. Las bobinas pequeñas son unas de 680 µH como las tuyas.

<details class="ej" markdown="1">
<summary>Solución</summary>

La impedancia de entrada casi no cambia con R₂′/s y se queda en poco más que los 14 Ω de la resistencia del estátor: casi toda la corriente se va por la **rama de magnetización**, que debe tener una reactancia pequeñísima. Lo más probable es que haya puesto una bobina de **22 µH** en lugar de 22 mH (el código de colores o la serigrafía «220» se confunden con facilidad: 22·10⁰ µH). A 5 kHz, 22 µH son 0,69 Ω: la rama de magnetización cortocircuita al rotor.

```python
z_lm = complex(0, 2 * math.pi * 5e3 * 22e-6)
for r in (330, 11):
    z_rotor = complex(r, 2 * math.pi * 5e3 * 680e-6)
    z_in = 13.9 + 1j * 2 * math.pi * 5e3 * 680e-6 + z_lm * z_rotor / (z_lm + z_rotor)
    print(f"{r} Ω: |Z| = {abs(z_in):.1f} Ω, φ = {math.degrees(cmath.phase(z_in)):.1f}°")
```

```text
330 Ω: |Z| = 26.1 Ω, φ = 57.8°
11 Ω: |Z| = 26.1 Ω, φ = 57.7°
```

Con 22 µH, la cuenta da unos 26 Ω y 58°, no los 14 Ω casi resistivos que mide: la serie de 680 µH tendría que estar también mal. Si además la bobina del estátor es la equivocada (una de 6,8 µH, la misma confusión con «6R8»), la reactancia en serie desaparece:

```python
for r in (330, 11):
    z_rotor = complex(r, 2 * math.pi * 5e3 * 680e-6)
    z_in = 13.9 + 1j * 2 * math.pi * 5e3 * 6.8e-6 + z_lm * z_rotor / (z_lm + z_rotor)
    print(f"{r} Ω: |Z| = {abs(z_in):.1f} Ω, φ = {math.degrees(cmath.phase(z_in)):.1f}°")
```

```text
330 Ω: |Z| = 13.9 Ω, φ = 3.7°
11 Ω: |Z| = 13.9 Ω, φ = 3.7°
```

Esto ya se parece mucho a lo que mide (las pequeñas diferencias son la resistencia interna de las bobinas). La lección del montaje vale para el motor de verdad: **la rama de magnetización tiene que tener una reactancia grande** frente a la del rotor. Un motor con el entrehierro demasiado grande (por un rodamiento gastado que obliga a rebajar el rotor, o un rotor equivocado) tiene una X_m pequeña: consume mucha corriente en vacío, tiene un factor de potencia malísimo y da menos par con la misma corriente. Comprueba los valores de las bobinas con un medidor LCR antes de montar.
</details>

## Resumen

- El campo giratorio induce corrientes en la jaula del rotor, y la fuerza sobre ellas arrastra al rotor; nunca alcanza la velocidad de sincronismo, porque entonces no habría inducción. El deslizamiento s = (n_s − n)/n_s es pequeño en marcha (0,035 en el motor de referencia).
- Las corrientes del rotor tienen frecuencia s·f, y su onda de fmm gira respecto al estátor a la velocidad de sincronismo, sea cual sea la del rotor.
- El rotor es un secundario de transformador con tensión s·E₂ y reactancia s·X₂; dividiendo entre s, un circuito a la frecuencia del estátor con una resistencia R₂′/s.
- Circuito equivalente por fase: R₁, X₁, X_m en paralelo, X₂′ y R₂′/s. Con el motor de referencia (R₁ = 1,4 Ω, R₂′ = 1,1 Ω, X₁ = X₂′ = 2,2 Ω, X_m = 75 Ω) a s = 0,035: 7,55 A, cos φ = 0,877, 27,7 N·m.
- P_ag = T·ω_s; las pérdidas en el cobre del rotor son s·P_ag y la potencia mecánica interna, (1 − s)·P_ag.
- La corriente de magnetización es grande (un 38 % de la nominal en el motor de referencia) por el entrehierro: los motores de inducción tienen un factor de potencia inductivo que empeora mucho con poca carga.
- Los parámetros se identifican con la resistencia en continua, el ensayo en vacío (X₁ + X_m) y el de rotor bloqueado (R₁ + R₂′, X₁ + X₂′), con la corrección de la rama de magnetización.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un motor de inducción de 4 polos a 50 Hz gira a 1470 rpm y la potencia que cruza su entrehierro es de 10 kW. ¿Cuánto se pierde en el rotor? ¿Qué par da? Si el mismo motor, frenado por una carga mayor, girase a 1200 rpm con el mismo par, ¿cuánto perdería?</summary>

El deslizamiento es (1500 − 1470)/1500 = 0,02, así que el rotor pierde s·P_ag = 200 W. El par sale de la potencia en el entrehierro y la velocidad del campo, T = 10.000/(2π · 1500/60) = 63,7 N·m; la potencia mecánica interna es 9,8 kW. A 1200 rpm, con el mismo par, P_ag sigue siendo 10 kW (el par fija P_ag porque ω_s no cambia), pero s = 0,2 y el rotor quemaría **2 kW**, diez veces más, mientras la potencia mecánica baja a 8 kW. Un motor no puede trabajar mucho tiempo así: su rotor está pensado para disipar el 2–4 % de la potencia, no el 20 %.
</details>

<details class="ej" markdown="1">
<summary>2. Añade al motor de referencia unas pérdidas en el hierro de 120 W a tensión nominal, con una resistencia R_fe en paralelo con X_m. ¿Cuánto vale R_fe? ¿Cómo cambian la corriente, el factor de potencia y el rendimiento en el punto nominal?</summary>

Con R_fe en paralelo con X_m, las pérdidas son 3·E₁²/R_fe. Con E₁ ≈ 214 V (del diagrama fasorial), R_fe ≈ 3 · 214²/120 ≈ 1144 Ω. Como E₁ cambia un poco al añadir la rama, conviene calcularlo con el circuito completo:

```python
def motor_fe(s, r_fe):
    z2 = complex(R2 / s, X2)
    zm = 1 / (1 / complex(0, XM) + 1 / r_fe)
    i1 = V1 / (complex(R1, X1) + z2 * zm / (z2 + zm))
    e1 = V1 - complex(R1, X1) * i1
    i2 = e1 / z2
    return i1, 3 * abs(i2) ** 2 * R2 / s, 3 * abs(e1) ** 2 / r_fe

r_fe = 3 * abs(e1) ** 2 / 120
i1f, p_agf, p_fe = motor_fe(s_nom, r_fe)
p1f = 3 * V1 * abs(i1f) * math.cos(cmath.phase(i1f))
eta_f = ((1 - s_nom) * p_agf - P_MEC) / p1f
print(f"R_fe = {r_fe:.0f} Ω: {abs(i1f):.2f} A, cos φ = {math.cos(cmath.phase(i1f)):.3f}, η = {eta_f:.3f}")  # => R_fe = 1144 Ω: 7.70 A, cos φ = 0.881, η = 0.877
print(f"P_fe = {p_fe:.0f} W")  # => P_fe = 120 W
```

La corriente sube un poco (la rama del hierro lleva su propia corriente activa) y el factor de potencia mejora ligeramente (esa corriente está en fase con la tensión), pero el rendimiento baja de 90,2 a 87,7 %: 120 W que entran y no salen por el eje. En el ensayo en vacío, estas pérdidas aparecerían junto con las mecánicas; se separan midiendo en vacío a varias tensiones (las mecánicas no dependen de la tensión, las del hierro van casi con su cuadrado).
</details>

<details class="ej" markdown="1">
<summary>3. Una herramienta de mantenimiento predictivo, escrita con ayuda de una IA, estima el par de los motores de una planta con la fórmula T = P₁/ω, donde P₁ es la potencia eléctrica medida y ω la velocidad del eje. ¿Qué error comete con el motor de referencia en el punto nominal? ¿Qué propondrías?</summary>

La fórmula supone que toda la potencia eléctrica sale por el eje: ignora las pérdidas en el cobre, en el hierro y mecánicas. En el punto nominal del motor de referencia:

```python
w_eje = W_S * (1 - s_nom)
print(f"estimado {p1 / w_eje:.1f} N·m, real en el eje {p_util / w_eje:.1f} N·m")  # => estimado 30.3 N·m, real en el eje 27.3 N·m
```

Un 11 % de más, y el error crece con poca carga, donde las pérdidas fijas (magnetización, hierro, rozamiento) pesan más. Para estimar el par en el eje con medidas eléctricas hay que restar las pérdidas: con el circuito equivalente identificado del motor (por los ensayos de este capítulo, o los de la placa y los datos del fabricante), T = (P_ag − pérdidas mecánicas/(1 − s))/ω_s, con P_ag = P₁ − pérdidas en el cobre del estátor − pérdidas en el hierro, y el deslizamiento medido con la velocidad. Es lo que hacen los variadores modernos que muestran el par estimado.
</details>
