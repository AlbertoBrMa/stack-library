# Impedancia controlada y reflexiones

El capítulo 12 terminó con un receptor que veía 6,25 V en una salida de 5 V, y con una frase pendiente: la relación entre la tensión y la corriente que viajan por una pista es su **impedancia característica**, y cada vez que la onda encuentra algo con otra impedancia, una parte rebota. Este capítulo convierte esa frase en números.

Veremos de dónde sale la impedancia de una pista y cómo se calcula para una **microstrip** y una **stripline** con fórmulas publicadas, qué anchura da 50 Ω en el apilado de referencia de cuatro capas y por qué en una placa de dos capas sale absurda, cuánto se mueve con las tolerancias de fabricación, cómo se calcula lo que rebota con el **coeficiente de reflexión** y el **diagrama de rebotes**, y cómo se elige una **terminación**: serie, paralelo, Thévenin o RC, cada una con su coste. Todo comprobado con ngspice, y en la mesa, con un generador, un coaxial y unas resistencias.

## La impedancia de una pista

En el capítulo 12, la onda avanzaba cargando la capacidad de cada milímetro de pista a través de la inductancia de ese milímetro. Si la pista tiene una capacidad `C'` y una inductancia `L'` por unidad de longitud, la velocidad del frente es `1/√(L'C')` y la corriente que hace falta para mantenerlo, dividida por la tensión, es `√(C'/L')`. Su inversa es la impedancia característica:

```python
import math

C0 = 299_792_458

def z0_de(l_pul, c_pul):
    return math.sqrt(l_pul / c_pul)

# Los valores por milímetro de la microstrip del capítulo 12
print(round(z0_de(0.297e-9, 0.119e-12), 1), "ohmios")  # => 50.0 ohmios
print(round(math.sqrt(0.297e-9 * 0.119e-12) * 1e12, 2), "ps/mm")  # => 5.94 ps/mm
```

No es una resistencia: una línea sin pérdidas no disipa nada. Es la relación entre `V` e `I` **mientras la onda viaja**, y solo la ve el emisor durante el tiempo que tarda el reflejo en volver. Una pista más ancha tiene más capacidad respecto al plano y menos inductancia: menos impedancia. Un plano más cerca, lo mismo. Un dieléctrico con más permitividad, más capacidad y menos impedancia (y menos velocidad).

## La microstrip: fórmulas y su margen

Una **microstrip** es una pista en una cara exterior sobre un plano. Su campo está parte en el dieléctrico y parte en el aire, y no hay una fórmula exacta sencilla: hay aproximaciones ajustadas a cálculos de campo. La más usada en los programas de cálculo es la de **Hammerstad y Jensen** (E. Hammerstad y Ø. Jensen, «Accurate Models for Microstrip Computer-Aided Design», IEEE MTT-S, 1980), que da la impedancia y la permitividad efectiva de una pista de espesor nulo con un error que sus autores sitúan muy por debajo del 1 % frente al cálculo de campo, y añade una corrección por el espesor del cobre. Es un modelo **cuasiestático**: no tiene en cuenta la máscara de soldadura, ni que la permitividad del FR-4 baja algo con la frecuencia, ni la forma trapezoidal que deja el grabado. Esos efectos son de unos pocos por ciento, y las tolerancias de fabricación, como veremos, son mayores.

![Dos cortes de placa, uno encima de otro. Arriba, una microstrip del apilado de referencia de cuatro capas: la pista de la capa L1, de 0,353 mm de ancho para 50 Ω y 35 µm de cobre, sobre el prepreg de 0,2 mm con εr = 4,4, con el plano de masa L2 debajo y el núcleo de unos 1,1 mm, cortado, más abajo; encima de la pista hay aire, y una nota dice que parte del campo va por fuera del FR-4, con una permitividad efectiva de unos 3,18. Abajo, una stripline: una pista de 0,231 mm centrada entre dos planos separados b = 0,5 mm de FR-4 con εr = 4,4; una nota dice que todo el campo está dentro del FR-4 y la permitividad efectiva es la del material.](figures/13-cross-sections.svg "Microstrip en la capa exterior del apilado de referencia y stripline entre dos planos")

La fórmula completa, con `u = w/h` (anchura de la pista entre altura del dieléctrico):

```python
def microstrip(w, h, er, t=0.0):
    """Impedancia (Ω) y εeff de una microstrip, según Hammerstad y Jensen (1980)."""
    u = w / h
    u1 = ur = u
    if t > 0:  # corrección por el espesor del cobre
        tn = t / h
        du1 = tn / math.pi * math.log(1 + 4 * math.e / (tn / math.tanh(math.sqrt(6.517 * u)) ** 2))
        dur = 0.5 * (1 + 1 / math.cosh(math.sqrt(er - 1))) * du1
        u1, ur = u + du1, u + dur

    def z_aire(u):
        f = 6 + (2 * math.pi - 6) * math.exp(-((30.666 / u) ** 0.7528))
        return 60 * math.log(f / u + math.sqrt(1 + (2 / u) ** 2))

    def e_eff(u):
        a = 1 + math.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
        b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
        return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)

    ee = e_eff(ur) * (z_aire(u1) / z_aire(ur)) ** 2
    return z_aire(ur) / math.sqrt(e_eff(ur)), ee

def ancho_para(z, h, er, t, f=microstrip):
    """Busca por bisección la anchura que da la impedancia z."""
    lo, hi = h / 50, h * 20
    for _ in range(60):
        w = math.sqrt(lo * hi)
        lo, hi = (w, hi) if f(w, h, er, t)[0] > z else (lo, w)
    return w

w4 = ancho_para(50, 0.2e-3, 4.4, 35e-6)        # apilado de referencia: L1 sobre L2
z4, e4 = microstrip(w4, 0.2e-3, 4.4, 35e-6)
print(round(w4 * 1e3, 3), "mm;", round(e4, 2))  # => 0.353 mm; 3.18
w2 = ancho_para(50, 1.53e-3, 4.5, 35e-6)       # placa de dos capas: cara contra cara
print(round(w2 * 1e3, 2), "mm")  # => 2.84 mm
```

En el apilado de referencia, una pista de 50 Ω en la capa exterior mide unos 0,35 mm: una pista normal. En la placa de dos capas, con el plano en la otra cara, a 1,53 mm, la misma impedancia pide **2,84 mm**: más ancha que la patilla de casi cualquier chip. Es una de las razones de peso para pasar a cuatro capas en cuanto hay señales que necesitan impedancia controlada, y la otra cara de lo que contaba el capítulo 8: el prepreg fino pone el plano cerca de la pista, y eso mejora a la vez la impedancia, el lazo de retorno y la diafonía (capítulo 14).

### Otra fórmula, otra respuesta

La norma **IPC-2141** propone una fórmula mucho más sencilla para la microstrip, `87/√(εr + 1,41) · ln(5,98·h/(0,8·w + t))`, válida aproximadamente para `w/h` entre 0,1 y 2. Para la misma pista:

```python
def microstrip_ipc(w, h, er, t):
    return 87 / math.sqrt(er + 1.41) * math.log(5.98 * h / (0.8 * w + t))

print(round(microstrip_ipc(w4, 0.2e-3, 4.4, 35e-6), 1))  # => 47.9
```

Casi 2 Ω menos, un 4 %. No es que una de las dos esté «mal»: la de IPC-2141 es una aproximación de bolsillo con un error de ese orden, útil para una estimación a mano. Las calculadoras que publican los fabricantes de placas usan modelos más completos (Hammerstad y Jensen, o resolvedores de campo), y para una placa con impedancia controlada lo que manda es el cálculo del fabricante con **su** apilado, no el nuestro: cada fabricante publica sus prepregs, con sus espesores y permitividades reales, y es con esos con los que hay que diseñar.

### Lo que hacen las tolerancias

¿Cuánto se mueve la impedancia de la pista de 0,353 mm si la fábrica la graba un 10 % más estrecha, el prepreg sale un 10 % más grueso o el FR-4 tiene una permitividad algo distinta?

```python
for nombre, w, h, er in (("ancho -10 %", 0.9 * w4, 0.2e-3, 4.4), ("ancho +10 %", 1.1 * w4, 0.2e-3, 4.4),
                         ("prepreg -10 %", w4, 0.18e-3, 4.4), ("prepreg +10 %", w4, 0.22e-3, 4.4),
                         ("εr = 4,2", w4, 0.2e-3, 4.2), ("εr = 4,6", w4, 0.2e-3, 4.6)):
    print(nombre, round(microstrip(w, h, er, 35e-6)[0], 1))
z_peor = microstrip(0.9 * w4, 0.22e-3, 4.2, 35e-6)[0]
print(round(z_peor, 1), "ohmios en el peor caso")  # => 57.0 ohmios en el peor caso
```

La anchura y el espesor mueven la impedancia unos 3 Ω cada uno, la permitividad 1 Ω, y todas juntas en el mismo sentido la llevan a 57 Ω. Por eso los fabricantes que ofrecen impedancia controlada la garantizan con una tolerancia, habitualmente del ±10 % (es, por ejemplo, la que publica JLCPCB para sus placas de cuatro capas o más), y la consiguen ajustando la anchura de grabado a la medida de sus probetas. Para una placa normal, sin ese servicio, cuenta con un ±10 % largo.

## La stripline

Una **stripline** es una pista enterrada entre dos planos. Todo su campo está en el dieléctrico, así que su permitividad efectiva es la del material, su velocidad es la más baja (7 ps/mm, capítulo 12) y, al ser un medio homogéneo, tiene una propiedad que la microstrip no tiene y que el capítulo 14 aprovechará: no produce diafonía en el extremo lejano. Para una pista de espesor nulo centrada entre dos planos separados `b`, existe una fórmula **exacta** (S. B. Cohn, 1954) con integrales elípticas completas, que se calculan con la media aritmético-geométrica:

```python
def k_eliptica(k):
    a, b = 1.0, math.sqrt(1 - k * k)
    for _ in range(40):
        a, b = (a + b) / 2, math.sqrt(a * b)
    return math.pi / (2 * a)

def stripline(w, b, er):
    """Impedancia exacta de una stripline centrada de espesor nulo (Cohn, 1954)."""
    x = math.pi * w / (2 * b)
    return 30 * math.pi / math.sqrt(er) * k_eliptica(1 / math.cosh(x)) / k_eliptica(math.tanh(x))

ws = ancho_para(50, 0.5e-3, 4.4, 0, f=lambda w, b, er, t: (stripline(w, b, er), er))
print(round(ws * 1e3, 3), "mm")  # => 0.231 mm
```

El apilado de referencia no tiene striplines: sus dos capas interiores son planos. La cuenta es para una placa de seis capas hipotética con una capa de señal centrada entre dos planos separados 0,5 mm, y da una pista de 0,23 mm. El espesor del cobre, que aquí se ha ignorado, baja algo la impedancia, como en la microstrip.

## El coeficiente de reflexión

Cuando la onda llega al final de la línea, la carga impone su propia relación entre tensión y corriente. Si la carga es una resistencia `R` distinta de `Z0`, la única forma de cumplir a la vez la ley de Ohm de la carga y la de la línea es que nazca una onda que vuelve, de amplitud `Γ` veces la incidente, con el **coeficiente de reflexión**:

```python
def gamma(r, z0=50):
    return 1.0 if r == math.inf else (r - z0) / (r + z0)

print([round(gamma(r), 3) for r in (math.inf, 100, 50, 22, 0)])  # => [1.0, 0.333, 0.0, -0.389, -1.0]
```

Abierto, `Γ = +1`: la onda vuelve entera y la tensión en el extremo se duplica (el caso del capítulo 12). Igual a `Z0`, `Γ = 0`: no vuelve nada, y la línea parece infinita. En cortocircuito, `Γ = −1`: vuelve con el signo cambiado y la tensión en el extremo es cero. Una entrada CMOS es casi un circuito abierto, con unos picofaradios en paralelo; y la salida que excita la línea tiene **su propio** coeficiente, con su resistencia de salida en lugar de `R`. Los reflejos van y vienen entre los dos extremos, multiplicándose cada vez por el coeficiente del extremo donde rebotan.

### El diagrama de rebotes

La forma clásica de seguirlos es el **diagrama de rebotes** (*lattice diagram*): el espacio en horizontal, el tiempo hacia abajo, y una flecha por cada viaje de la onda. Para una salida rápida de 3,3 V con 15 Ω de resistencia de salida (una **hipótesis** típica de una salida CMOS rápida, que la hoja de datos de cada chip permite estimar con su tensión de salida a una corriente dada, como hicimos con el ATmega en el capítulo 12) y una pista de 50 Ω con el extremo abierto:

```python
vs, rs, z0 = 3.3, 15, 50
onda = vs * z0 / (rs + z0)
g_s = gamma(rs)
v_receptor, receptor = 0.0, []
for _ in range(4):
    v_receptor += 2 * onda        # llega al extremo abierto y se duplica
    receptor.append(round(v_receptor, 2))
    onda *= g_s                   # rebota en el emisor con el signo cambiado
print(round(onda / g_s**4, 3), round(g_s, 3))  # => 2.538 -0.538
print(receptor)  # => [5.08, 2.34, 3.82, 3.02]
```

![Diagrama de rebotes de una salida de 3,3 V con 15 Ω de resistencia de salida (coeficiente de reflexión −0,54) en una pista de 50 Ω con el receptor abierto (coeficiente +1). El emisor es una línea vertical a la izquierda y el receptor otra a la derecha; el tiempo crece hacia abajo. La primera flecha, azul, lleva +2,54 V del emisor al receptor, donde se refleja entera y vuelve con +2,54 V. En el emisor rebota con el signo cambiado: −1,37 V en amarillo hacia el receptor y de vuelta, y luego +0,74 V en azul. Junto al receptor, la tensión acumulada: 5,08 V a 1 td, 2,34 V a 3 td y 3,82 V a 5 td. Una nota dice que cada rebote en el emisor cambia de signo.](figures/13-lattice.svg "Diagrama de rebotes: cada viaje de la onda es una flecha; cada llegada, un escalón en el receptor")

El receptor ve 5,08 V, luego 2,34, luego 3,82, luego 3,02: una oscilación que se acerca a 3,3 V reduciéndose a la mitad en cada ida y vuelta, porque `|Γs| ≈ 0,54`. Un receptor con el umbral en la mitad de la alimentación no se equivoca con estos valores; uno con histéresis estrecha, o una línea con un emisor aún más fuerte, sí puede ver el tercer escalón como un flanco de bajada. Y el primer pico, 5,08 V en una entrada de 3,3 V, ya está fuera de los máximos absolutos.

## Terminar la línea

Para que no haya rebotes basta con que **uno** de los dos extremos absorba la onda, es decir, tenga `Γ = 0`. Hay cuatro formas clásicas de conseguirlo, con la misma salida de 15 Ω, una pista de 50 Ω de unos 15 cm (0,9 ns) y un receptor de 5 pF:

- **Serie**: una resistencia junto al emisor que, sumada a su resistencia de salida, dé `Z0`: aquí, 33 Ω (15 + 33 = 48). El emisor lanza media tensión, la onda se duplica en el extremo abierto y el reflejo muere al volver al emisor, que ya está adaptado.
- **Paralelo**: una resistencia de `Z0` a masa en el receptor. El extremo no refleja nada.
- **Thévenin**: dos resistencias en el receptor, una a VCC y otra a masa, cuyo paralelo vale `Z0` (aquí, 100 y 100 Ω).
- **RC**: una resistencia de `Z0` en serie con un condensador, a masa en el receptor. En el flanco, el condensador es un cortocircuito y la resistencia termina la línea; en continua, el condensador no deja pasar corriente.

```spice
Cinco formas de terminar la misma pista de 50 ohmios y 0,9 ns
.subckt LINEA a b
T1 a 0 b 0 Z0=50 TD=0.9n
Crx b 0 5p
.ends LINEA
Vg g 0 pulse(0 3.3 1n 1n 1n 50n 100n)
Vcc vcc 0 3.3
* 1: sin terminar
R1 g a1 15
X1 a1 b1 LINEA
* 2: serie (15 + 33 ohmios)
R2 g a2 48
X2 a2 b2 LINEA
* 3: paralelo a masa
R3 g a3 15
X3 a3 b3 LINEA
Rt3 b3 0 50
* 4: Thevenin
R4 g a4 15
X4 a4 b4 LINEA
Rt4a b4 vcc 100
Rt4b b4 0 100
* 5: RC
R5 g a5 15
X5 a5 b5 LINEA
Rt5 b5 c5 50
Ct5 c5 0 100p
.control
tran 5p 40n
meas tran pico_sin max v(b1)
meas tran valle_sin min v(b1) from=4n to=20n
meas tran pico_serie max v(b2)
meas tran pico_par max v(b3)
meas tran pico_rc max v(b5)
meas tran alto_par find v(b3) at=40n
meas tran alto_thev find v(b4) at=40n
meas tran alto_rc find v(b5) at=40n
print pico_sin  $ => 5,18 V
print valle_sin  $ => 2,27 V
print pico_serie  $ => 3,36 V
print pico_par  $ => 2,71 V
print pico_rc  $ => 3,30 V
print alto_par  $ => 2,54 V
print alto_thev  $ => 2,92 V
print alto_rc  $ => 3,30 V
.endc
.end
```

![Gráfica de la tensión en el receptor frente al tiempo, de 0 a 15 ns, con la salida de 3,3 V y 15 Ω, la pista de 50 Ω y 0,9 ns y el receptor ideal abierto, calculada con el diagrama de rebotes. En negro, sin terminar: sube a 5,1 V a los 2 ns, baja a 2,3 V, sube a 3,8 V y sigue oscilando cada vez menos alrededor de 3,3 V. En azul, con la terminación serie de 15 + 33 Ω: sube limpia a unos 3,4 V y se queda en 3,3 V. En amarillo, con la terminación paralelo de 50 Ω a masa: sube limpia, pero solo hasta 2,54 V.](figures/13-termination-waves.svg "Sin terminar, con terminación serie y con terminación paralelo: el rebote desaparece, pero no gratis")

Todas quitan el *ringing*, y cada una cobra algo distinto:

```python
v, r_salida = 3.3, 15
i_par = v / (r_salida + 50)
print(round(v * 50 / (r_salida + 50), 2), "V;", round(i_par * 1e3), "mA en alto")  # => 2.54 V; 51 mA en alto
i_thev = v / 200
print(round(i_thev * 1e3, 1), "mA siempre;", round(v * i_thev * 1e3), "mW")  # => 16.5 mA siempre; 54 mW
```

- La **paralelo** a masa deja el nivel alto en 2,54 V (el divisor entre la salida y los 50 Ω) y pide a la salida 51 mA en estado alto: más de lo que puede dar casi cualquier salida CMOS, y 130 mW en la resistencia. Solo tiene sentido con emisores diseñados para ello.
- La **Thévenin** reparte el problema: el nivel alto queda en 2,92 V y el bajo en unos 0,38 V, pero las dos resistencias consumen 16,5 mA **siempre**, aunque la línea no conmute.
- La **RC** no consume nada en continua y deja los niveles intactos, pero el condensador se carga y se descarga en cada flanco (`C·V²·f` de potencia) y redondea la señal; su constante de tiempo tiene que ser larga frente al retardo de ida y vuelta.
- La **serie** no consume nada en continua y es la que se usa casi siempre en una placa con un solo receptor. Su precio es sutil: a lo largo de la pista, durante dos veces el retardo, la tensión es la **mitad** de la final. Un receptor colocado a mitad de la línea vería un escalón a 1,65 V, justo en su umbral, durante casi 2 ns. Con varios receptores repartidos por la pista no sirve; hay que terminar en el extremo o encadenar los receptores con trozos cortos (*stubs*) por debajo de la longitud crítica.

El valor de la resistencia serie sale de la resistencia de salida del emisor, que la hoja de datos da solo de forma indirecta y que cambia entre los flancos de subida y de bajada, con la temperatura y de un chip a otro. Por eso las resistencias serie de una placa suelen ser de 22 o 33 Ω sin más refinamiento: un error de unos ohmios deja un reflejo de unos pocos por ciento, que nadie nota.

## Discontinuidades

Una línea no solo refleja en sus extremos: refleja en cualquier punto donde su impedancia cambie. Una vía, un conector, un cambio de anchura, un tramo que pasa sobre una ranura del plano (capítulo 9), un ramal que sale hacia otro chip: cada uno es una pequeña discontinuidad. La buena noticia es la regla del capítulo 12 aplicada al revés: una discontinuidad **más corta que la longitud crítica** se comporta como un componente concentrado, casi siempre una pequeña capacidad (una vía, un pad) o una pequeña inductancia (un estrechamiento), y su reflejo es un pico breve que el flanco suaviza. Con flancos de nanosegundos, una vía de 1,6 mm es invisible; con flancos de decenas de picosegundos, ya no lo es, y por eso las placas de muy alta velocidad tratan cada vía como un elemento de diseño. En una placa con un microcontrolador como la del capítulo 15, las discontinuidades que importan son las grandes: el conector, el cable y los ramales.

## En la mesa

El mismo montaje del capítulo 12: generador de 50 Ω ajustado a 1 V sobre 50 Ω (2 V en vacío), una T de BNC en su salida con el canal 1 del osciloscopio, y el coaxial de 2 m. En el extremo lejano, en lugar de dejarlo abierto, pon sucesivamente estas cargas (con un adaptador BNC a pinzas o un conector soldado): abierto, 100 Ω, 51 Ω (el valor normalizado de la serie E24 más cercano a 50), 22 Ω y un cortocircuito.

1. Para cada carga, mide en el canal 1 el primer escalón (debe ser siempre 1 V, porque el generador todavía no sabe qué hay al final) y el valor al que llega después de unos 20 ns.
2. Calcula el coeficiente de reflexión de cada carga con lo medido, `Γ = V_final/V_escalón − 1`, y compáralo con el calculado.
3. Con la carga de 51 Ω, mide en el extremo lejano: verás 1 V, no 2 V. La terminación paralelo cuesta la mitad de la tensión.

```python
for r in (math.inf, 100, 51, 22, 0):
    print(r, round(1 + gamma(r), 2))
# inf 2.0 · 100 1.33 · 51 1.01 · 22 0.61 · 0 0.0
print([round(1 + gamma(r), 2) for r in (math.inf, 100, 51, 22, 0)])  # => [2.0, 1.33, 1.01, 0.61, 0.0]
```

| Carga en el extremo | Escalón inicial | Valor tras el reflejo | Γ |
|---|---|---|---|
| Abierto | 1 V | 2 V | +1 |
| 100 Ω | 1 V | 1,33 V | +0,33 |
| 51 Ω | 1 V | 1,01 V | +0,01 |
| 22 Ω | 1 V | 0,61 V | −0,39 |
| Cortocircuito | 1 V | 0 V (un pulso de 20 ns) | −1 |

Con el cortocircuito, el canal 1 muestra un **pulso** de 1 V que dura dos veces el retardo del cable: el generador ve 50 Ω mientras la onda va y viene, y cuando vuelve el reflejo con el signo cambiado, la tensión cae a cero. Es la medida más directa del retardo de un cable que puedes hacer en la mesa.

## Avería

Un compañero ha montado la práctica con el cable de 2 m y el extremo abierto, pero en el canal 1 ve algo que no cuadra con la tabla:

- El primer escalón es de 1 V, como debe.
- A unos 10 ns del flanco, la tensión **baja**, hasta unos 0,66 V hacia los 20 ns; luego vuelve a subir y se queda en 1 V.
- En el extremo lejano, que debería llegar a 2 V, mide solo 1 V.

```spice
Averia: algo a mitad del cable
Vg g 0 pulse(0 2 0 10n 10n 500n 1u)
Rg g a 50
T1 a 0 m 0 Z0=50 TD=5.05n
Rx m 0 50
T2 m 0 b 0 Z0=50 TD=5.05n
Csonda b 0 12p
.control
tran 0.1n 100n
meas tran valle min v(a) from=10n to=40n
meas tran final_entrada find v(a) at=60n
meas tran final_lejos find v(b) at=60n
print valle  $ => 0,66 V ±2 %
print final_entrada  $ => 1 V ±2 %
print final_lejos  $ => 1 V ±2 %
.endc
.end
```

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El reflejo llega antes de tiempo y con el signo cambiado. **Antes de tiempo**: el reflejo del extremo abierto debería volver a los 20 ns (dos veces 10 ns); este vuelve a los 10, así que la discontinuidad está a medio camino, a 1 m. **Con el signo cambiado**: la tensión baja, así que allí la impedancia es **menor** que 50 Ω. Y en continua, el extremo lejano y la entrada quedan en 1 V, como si el cable estuviera cargado con 50 Ω: hay una resistencia de unos 50 Ω a masa a mitad del cable.

Es lo que pasa si el cable de 2 m son en realidad dos cables de 1 m unidos con una T de BNC, y en la tercera boca de la T alguien dejó puesto un **terminador de 50 Ω** de otra práctica. En el punto de unión, la onda ve los 50 Ω del segundo cable en paralelo con el terminador, 25 Ω:

```python
print(round(gamma(25), 3))  # => -0.333
```

Un reflejo de −1/3 que baja la entrada de 1 a unos 0,67 V; la simulación da 0,66 V porque el flanco de 10 ns se mezcla con el reflejo siguiente. Es el principio del TDR del capítulo 12 usado para localizar una avería: el **tiempo** hasta el reflejo dice **dónde** está el defecto, y el **signo y la altura**, **qué** es (impedancia menor o mayor). Así se encuentran un conector mal crimpado en un cable de red o una pista cortada en una placa.
</details>

## Resumen

- La impedancia característica de una línea, `Z0 = √(L'/C')`, es la relación entre tensión y corriente de la onda que viaja. No disipa nada y el emisor solo la ve hasta que vuelve el primer reflejo.
- La microstrip se calcula con fórmulas publicadas: Hammerstad y Jensen (cuasiestática, con corrección por espesor) o la más sencilla de IPC-2141, unos pocos por ciento distinta. En el apilado de referencia, 50 Ω son unos 0,35 mm en la capa exterior (εeff ≈ 3,18); en dos capas, 2,84 mm.
- Las tolerancias de anchura y espesor del prepreg mueven la impedancia unos 3 Ω cada una, y la de la permitividad, 1 Ω; los fabricantes que la controlan suelen garantizar un ±10 %. Se diseña con el apilado del fabricante.
- La stripline tiene una fórmula exacta para espesor nulo (Cohn) y una permitividad efectiva igual a la del material.
- En cada cambio de impedancia rebota una fracción `Γ = (R − Z0)/(R + Z0)` de la onda. El diagrama de rebotes sigue los reflejos entre los dos extremos.
- Terminar un extremo elimina el *ringing*. La **serie** (resistencia junto al emisor hasta sumar `Z0`) no consume nada y es la habitual con un receptor; la **paralelo** y la **Thévenin** cuestan corriente continua y bajan los niveles; la **RC** no consume en continua pero carga un condensador en cada flanco.
- Una discontinuidad más corta que la longitud crítica es un componente concentrado. Con un TDR, el tiempo de un reflejo dice dónde está el defecto y su signo, qué es.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sin hacer cuentas: si en una microstrip de 50 Ω cambias el prepreg por uno del doble de grosor sin tocar la pista, ¿sube o baja la impedancia? ¿Y si pones encima una máscara de soldadura más gruesa?</summary>

Con el prepreg más grueso, el plano se aleja: la capacidad por unidad de longitud baja y la inductancia del lazo sube (el lazo entre la pista y su retorno encierra más área). Las dos cosas suben la impedancia. Con la fórmula:

```python
print(round(microstrip(w4, 0.4e-3, 4.4, 35e-6)[0], 1))  # => 72.1
```

Unos 72 Ω. La máscara de soldadura hace lo contrario: es un dieléctrico con más permitividad que el aire encima de la pista, aumenta un poco la capacidad y **baja** la impedancia unos pocos ohmios. Hammerstad y Jensen no la tienen en cuenta; las calculadoras de los fabricantes, sí.
</details>

<details class="ej" markdown="1">
<summary>2. Una salida tiene, según su hoja de datos, 3,0 V a 3,3 V de alimentación cuando entrega 12 mA. Estima su resistencia de salida y elige la resistencia serie para una pista de 50 Ω.</summary>

La caída de 0,3 V con 12 mA da la resistencia de salida en estado alto:

```python
r_out = (3.3 - 3.0) / 12e-3
print(round(r_out), "ohmios;", round(50 - r_out), "de resistencia serie")  # => 25 ohmios; 25 de resistencia serie
```

Unos 25 Ω, y la resistencia serie, otros 25: en la serie E12, 22 Ω (o 27). Es una estimación: la hoja de datos suele dar un valor **mínimo** garantizado de la tensión de salida, así que la resistencia real será normalmente menor y la terminación quedará algo por encima de 50 Ω, con un reflejo pequeño en el emisor:

```python
print(round(gamma(15 + 22), 3), round(gamma(25 + 22), 3))  # => -0.149 -0.031
```

Con un emisor real de 15 Ω, el reflejo en el emisor sería de un −15 %; con el de 25 Ω, de un −3 %. Los dos son aceptables: lo que la terminación serie tiene que evitar es el −54 % de la salida sin resistencia.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas una placa con un reloj de 25 MHz que sale de un oscilador y llega, por una pista de 20 cm, a tres chips repartidos a lo largo de ella. El diseñador ha puesto una resistencia serie de 33 Ω junto al oscilador. Los tres chips arrancan, pero el del medio pierde sincronismo de vez en cuando. ¿Qué pasa?</summary>

La terminación serie solo da la tensión final **en el extremo** de la línea, donde la onda se duplica al reflejarse. A mitad de la pista, la onda lanzada tiene la **mitad** de la tensión hasta que vuelve el reflejo del extremo. El chip del medio ve un flanco que sube a la mitad, se queda allí un tiempo y luego termina de subir:

```python
retardo = 200 * 5.95e-3   # ns: 20 cm de microstrip
print(round(retardo, 2), "ns; el chip del medio espera", round(retardo, 2), "ns en la mitad")  # => 1.19 ns; el chip del medio espera 1.19 ns en la mitad
```

El chip del medio está a 10 cm: el reflejo del extremo tarda otros 10 cm en volver hasta él, 0,6 ns más 0,6 ns de vuelta, unos 1,2 ns en total con la tensión en la mitad, justo en el umbral de su entrada. Con ruido encima, unas veces ve un flanco y otras dos. Las soluciones: terminar en el **extremo** (paralelo o, mejor, RC si el oscilador no puede dar la corriente), o repartir el reloj en estrella con una salida y una terminación serie por cada chip, o usar un *buffer* de reloj con varias salidas. Lo que no hay que hacer es «arreglarlo» con un condensador en la entrada del chip del medio: frenaría su flanco y movería el problema.
</details>
