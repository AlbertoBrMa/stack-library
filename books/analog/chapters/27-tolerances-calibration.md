# Tolerancias, deriva y calibración

Montas la báscula del capítulo 28, pones un paquete de 500 g y lee 517. ¿Está mal? Depende de qué prometiera el diseño. Cada componente llega con su tolerancia, cada uno cambia con la temperatura y con los años, y el ADC tiene sus propios errores. Si no sabes cuánto suma todo, no sabes si 17 g es una avería, una calibración pendiente o lo normal. Y al revés: si no lo calculas antes, puedes pagar resistencias al 0,1 % para arreglar un error que la calibración ya quitaba gratis.

Este capítulo enseña a hacer esa cuenta: el **peor caso** frente a la **estadística**, el **presupuesto de error** de la etapa de la báscula partida a partida, qué errores se corrigen con un ajuste en el hardware y cuáles en el **firmware** con una calibración, y por qué una báscula deriva unos gramos los primeros minutos. Usa la etapa de los capítulos 26 y 28: célula de 1 kg a 1 mV/V con 5 V, amplificador de instrumentación de ganancia 779 con dos MCP6002, ADC de 10 bits del ATmega con AVCC como referencia.

## Peor caso frente a estadística

La ganancia del amplificador de instrumentación es G = (1 + (R5 + R6)/RG)·R9/R7. Con resistencias al 1 %, ¿cuánto puede variar? Hay tres formas de responder, y dan cifras distintas:

- **Peor caso**: cada resistencia en el extremo que más empuja en la misma dirección. Garantiza que ningún montaje se sale, pero supone una conspiración de las cinco resistencias que casi nunca ocurre.
- **Suma en cuadratura** (RSS): si los errores son independientes, sus desviaciones típicas se suman como los catetos de un triángulo, √(σ₁² + σ₂² + …). Cada resistencia pesa según su **sensibilidad**, cuánto cambia G en tanto por uno cuando ella cambia un 1: 0,495 para R5 y R6, 0,989 para RG y 1 para R7 y R9.
- **Monte Carlo** (capítulo 8): montar en el ordenador cientos de amplificadores con valores al azar y mirar cómo se reparten.

```python
import math
import random

def ganancia(r5, r6, rg, r7, r9):
    return (1 + (r5 + r6) / rg) * r9 / r7

NOM = dict(r5=47e3, r6=47e3, rg=1e3, r7=10e3, r9=82e3)
g_nom = ganancia(**NOM)
print(round(g_nom, 1))  # => 779.0

alto = ganancia(r5=47e3 * 1.01, r6=47e3 * 1.01, rg=1e3 * 0.99, r7=10e3 * 0.99, r9=82e3 * 1.01)
bajo = ganancia(r5=47e3 * 0.99, r6=47e3 * 0.99, rg=1e3 * 1.01, r7=10e3 * 1.01, r9=82e3 * 0.99)
print(round(100 * (alto / g_nom - 1), 2), round(100 * (bajo / g_nom - 1), 2))  # => 4.06 -3.9

# Una resistencia uniforme en ±1 % tiene σ = 1 %/√3
k = 94 / 95
sensibilidades = [k / 2, k / 2, k, 1, 1]
sigma = 0.01 / math.sqrt(3) * math.sqrt(sum(s * s for s in sensibilidades))
print(round(100 * sigma, 2), round(100 * 3 * sigma, 2))  # => 1.08 3.23

random.seed(27)
muestras = []
for _ in range(500):
    valores = {n: v * random.uniform(0.99, 1.01) for n, v in NOM.items()}
    muestras.append(ganancia(**valores) / g_nom - 1)
muestras.sort()
print(round(100 * muestras[5], 2), round(100 * muestras[-6], 2))  # => -2.36 2.4
```

Peor caso, ±4 %; tres desviaciones típicas, ±3,2 %; el 98 % de los montajes simulados, ±2,4 %. El peor caso, cuando un fallo sale caro o el instrumento tiene que cumplir sin calibrar; la estadística, cuando aceptas que uno de cada mil se salga o la calibración va a corregir el error de todas formas.

Dos avisos. «Al 1 %» es un límite, no una distribución: el bloque usa la uniforme, la suposición prudente. Y la cuadratura exige **independencia**: resistencias del mismo rollo derivan juntas, lo que a veces ayuda (una red de resistencias mantiene sus cocientes) y a veces no.

## Las fuentes de error de una cadena de medida

Una cadena ideal es una recta por el origen: lectura = k·magnitud. Los errores se clasifican por su forma, porque de ella depende cómo se corrigen:

- **Offset** (la recta no pasa por cero): operacionales, desequilibrio del puente, ADC.
- **Ganancia** (otra pendiente): célula (±15 %), resistencias, ADC.
- **No linealidad**: la de la célula (0,05 % del fondo de escala, capítulo 26) y la INL del ADC.
- **Ruido** y **cuantificación** (escalones de 5/1024 V).
- **Referencia**: aquí no cuenta, porque la medida es ratiométrica (capítulo 26).
- **Deriva térmica**, **envejecimiento** y **fluencia** (*creep*: la célula cede bajo carga mantenida, ±0,05 % del fondo de escala en 3 minutos en la hoja de la TAL221 de HT Sensor Technology, ±0,1 % en 30 minutos en la de la TAL220F).

Offset y ganancia son errores de la recta, y **una calibración de dos puntos los quita del todo**, sean del tamaño que sean. La no linealidad, el ruido y la cuantificación no se calibran con dos puntos. Las derivas se calibran solo en el momento de calibrar: luego vuelven.

## El presupuesto de error de la báscula

Un **presupuesto de error** pone cada fuente en las mismas unidades (gramos, aquí) para una situación concreta: leyendo 500 g, 10 °C por encima de la temperatura a la que se calibró. Las cifras de los operacionales son de la hoja de datos del MCP6002 (DS20001733L): deriva del offset de ±2 µV/°C típica y ruido de 6,1 µV pico a pico entre 0,1 y 10 Hz, también típico (tablas de continua y de alterna). Las del ADC, de la tabla 29-15 de la del ATmega328P, que cita el capítulo 16 de *Electrónica digital*: INL de 0,5 LSB típica. Para las resistencias de película metálica supongo un coeficiente de ±100 ppm/°C (mira el de las tuyas en su ficha), y para la masa de calibración, que la conoces con ±0,5 g.

```python
S_IN = 5e-6                  # V por gramo a la entrada (1 mV/V, 5 V, 1 kg)
G = 779
LSB = 5 / 1024
G_LSB = LSB / (G * S_IN)     # gramos por escalón del ADC
W, DT = 500, 10              # leyendo 500 g, 10 °C después de calibrar
print(round(G_LSB, 3))  # => 1.254

partidas = [
    # (fuente, error en gramos, ¿lo quita la tara?)
    ("cuantificación, ±1/2 LSB", 0.5 * G_LSB, False),
    ("no linealidad del ADC, ±1/2 LSB", 0.5 * G_LSB, False),
    ("no linealidad de la célula, 0,05 % FE", 0.0005 * 1000, False),
    ("masa de calibración, ±0,5 g en 500 g", 0.5 * W / 500, False),
    ("ruido 0,1-10 Hz, 6,1 µVpp por operacional", 6.1e-6 * math.sqrt(2) / 2 / S_IN, False),
    ("ganancia de la 1.ª etapa, 2 × 100 ppm/°C", 2 * 100e-6 * DT * W, False),
    ("ganancia del diferencial, 2 × 100 ppm/°C", 2 * 100e-6 * DT * W, False),
    ("fluencia de la célula, 0,05 % FE", 0.0005 * 1000, False),
    ("deriva del offset, 2 µV/°C × √2", 2e-6 * math.sqrt(2) * DT / S_IN, True),
    ("deriva del ajuste de cero", 3e-3 * 100e-6 * DT / S_IN, True),
]
for nombre, error, tara in partidas:
    print(f"{nombre:44s} {error:5.2f} g  {'sí' if tara else 'no'}")

def totales(errores):
    return round(sum(errores), 1), round(math.sqrt(sum(e * e for e in errores)), 1)

print(totales([e for _, e, _ in partidas]))  # => (11.9, 6.1)
print(totales([e for _, e, t in partidas if not t]))  # => (5.6, 2.1)
```

```text
cuantificación, ±1/2 LSB                      0.63 g  no
no linealidad del ADC, ±1/2 LSB               0.63 g  no
no linealidad de la célula, 0,05 % FE         0.50 g  no
masa de calibración, ±0,5 g en 500 g          0.50 g  no
ruido 0,1-10 Hz, 6,1 µVpp por operacional     0.86 g  no
ganancia de la 1.ª etapa, 2 × 100 ppm/°C      1.00 g  no
ganancia del diferencial, 2 × 100 ppm/°C      1.00 g  no
fluencia de la célula, 0,05 % FE              0.50 g  no
deriva del offset, 2 µV/°C × √2               5.66 g  sí
deriva del ajuste de cero                     0.60 g  sí
```

Lo que dice la tabla:

- **Una partida domina**: la deriva del offset de los operacionales de entrada. 2 µV/°C parece nada, pero la célula da 5 µV por gramo: 0,57 g por grado. Y fíjate en lo que falta: el offset (hasta 4,5 mV, ¡900 g!), la sensibilidad de la célula (±75 g a 500 g), la ganancia del amplificador (±4 %) y los errores del ADC. Son enormes, pero son errores de la recta: la calibración los quitó.
- **La tara quita las derivas de offset**, porque mide el cero a la temperatura de ahora: de ±12 g en el peor caso (±6 g en cuadratura) a ±5,6 g (±2,1 g).
- **Lo que queda está repartido**: ninguna partida pasa de 1 g, y quitar del todo el ruido solo baja el total de 2,1 a 1,9 g. El diseño está equilibrado para su precio.
- La **deriva del ajuste de cero** aparece por arreglar otra cosa: la resistencia de 100 kΩ que inyecta corriente en el puente (capítulo 28) deriva, y con ella los 3 mV que compensa.

## Monte Carlo de la cadena completa

El presupuesto suma partidas una a una; un Monte Carlo monta básculas enteras. Cada una recibe una célula, una ganancia, una deriva y unos errores de ADC al azar; se calibra con una «pesa de 500 g» que en realidad pesa entre 499,5 y 500,5 g; y se lee un kilo 10 °C después, sin tarar y tarando antes. Es la misma aritmética que hará el firmware del capítulo 28 (suma de 16 lecturas y regla de tres), con el redondeo hacia abajo del ADC:

```python
random.seed(2027)

def bascula_al_azar():
    u = random.uniform
    return {
        "s": 5e-6 * u(0.85, 1.15),                        # V/g: 1 ± 0,15 mV/V
        "g": 779 * (1 + random.gauss(0, 0.0108)),         # ganancia, resistencias al 1 %
        "tc_g": u(-400e-6, 400e-6),                       # deriva de ganancia, 1/°C
        "deriva": random.gauss(0, 2e-6) * math.sqrt(2),   # V/°C a la entrada
        "adc_off": u(-2, 2), "adc_gan": u(-2, 2),         # LSB (típicos)
        "inl": u(-0.5, 0.5), "nl": u(-0.0005, 0.0005),    # curvatura del ADC y de la célula
    }

def suma16(b, gramos, dt):
    """Lo que leería el firmware: 16 conversiones con ruido, sumadas."""
    x = gramos / 1000
    v_in = b["s"] * gramos + b["nl"] * 5e-3 * 4 * x * (1 - x) + b["deriva"] * dt
    v = 0.495 + b["g"] * (1 + b["tc_g"] * dt) * v_in
    total = 0
    for _ in range(16):
        ruido = random.gauss(0, 1.3e-6) * b["g"]          # 1/f del par de entrada
        codigo = (v + ruido) / LSB
        codigo = codigo * (1 + b["adc_gan"] / 1024) + b["adc_off"]
        codigo += b["inl"] * math.sin(math.pi * codigo / 1024)
        total += min(1023, max(0, math.floor(codigo)))
    return total

def ensayo():
    b = bascula_al_azar()
    cero = suma16(b, 0, 0)
    escala = suma16(b, 500 + random.uniform(-0.5, 0.5), 0) - cero
    def gramos(suma, c):
        return (suma - c) * 500 / escala
    sin_tara = gramos(suma16(b, 1000, 10), cero) - 1000
    con_tara = gramos(suma16(b, 1000, 10), suma16(b, 0, 10)) - 1000
    return abs(sin_tara), abs(con_tara)

resultados = [ensayo() for _ in range(400)]
sin_tara = sorted(r[0] for r in resultados)
con_tara = sorted(r[1] for r in resultados)
print(round(sin_tara[200], 1), round(sin_tara[380], 1))  # => 4.1 11.1
print(round(con_tara[200], 1), round(con_tara[380], 1))  # => 2.0 4.7
```

Leyendo un kilo, la mitad de las básculas se equivoca menos de 4,1 g sin tarar y menos de 2,0 g tarando; el 95 %, menos de 11,1 y 4,7 g. Cuadra con el presupuesto (a 1000 g las derivas de ganancia pesan el doble). El ruido, 1,3 µV eficaces por la pareja, sale de 6,1 µV pico a pico entre 6,6 (la regla habitual en ruido gaussiano) por √2. Un Monte Carlo no es mejor que sus suposiciones: la hoja de datos no da máximo para la deriva del offset.

## Qué se corrige en el hardware

- **Componentes mejores**: lo que importa es el **coeficiente de temperatura**, no la tolerancia inicial, que la calibración quita. Pagar el 0,1 % por la tolerancia es tirar el dinero.
- **Redes de resistencias**: si la ganancia depende de un cociente (R9/R7), una red con cocientes estables hace desaparecer la partida aunque cada resistencia derive.
- **Operacionales con autocero** (*chopper*): miden y restan su propio offset continuamente; derivas de centésimas de µV/°C y sin ruido 1/f. Es la cura de verdad para la partida dominante; el MCP6002 se elige aquí porque lo tienes y porque enseña el problema.
- **Recorte**: el ajuste de cero del capítulo 28 no mejora la exactitud, solo mete el offset en el rango del ADC. Se ajusta una vez, con un trimmer multivuelta, y se deja.

## Qué se corrige en el firmware

**Calibración de un punto: el offset.** Con el plato vacío, la suma de lecturas S₀ es el cero. Restarlo quita todos los offsets de la cadena a la vez. Es la **tara**.

**Calibración de dos puntos: la ganancia.** Con una masa conocida W encima, la suma S₁ da la escala: gramos = (S − S₀)·W/(S₁ − S₀). Esa regla de tres quita a la vez la sensibilidad de la célula, la ganancia del amplificador y la del ADC, el error de 1023 frente a 1024 del simulador (capítulo 16 de *Electrónica digital*) y cualquier otra cosa que multiplique. Dos detalles importan:

- La masa de calibración, cuanto más cerca del fondo de escala, mejor. Su error relativo pasa tal cual a la ganancia: 0,5 g sobre 500 g es un 0,1 %, que a 1 kg son 1 g; los mismos 0,5 g sobre 100 g serían un 0,5 %, 5 g a 1 kg. Y lo mismo con el ruido de la lectura de calibración: un escalón de error al calibrar con poco peso se multiplica al pesar mucho.
- La ganancia se guarda en la EEPROM; la tara se hace cada vez.

**Tabla de corrección.** Para la no linealidad hacen falta más puntos e interpolar, como la tabla de la NTC del capítulo 16 de *Electrónica digital*. Con un 0,05 %, aquí no merece la pena.

## Deriva térmica y autocero

Al encender, los 25 mW del puente calientan las galgas, y como sus coeficientes de temperatura nunca son idénticos, el cero se mueve hasta el equilibrio térmico, en unos minutos (la avería lo muestra). Las básculas comerciales esperan o lo corrigen con el **seguimiento del cero** o **autocero**: si la lectura lleva unos segundos quieta y muy cerca de cero (por ejemplo, ±0,5 g), el firmware asume el plato vacío y mueve el cero hacia ella, poco a poco. Dos límites: solo cerca de cero (si no, se comería una cucharada de harina echada despacio, o confundiría la fluencia con deriva) y nunca más rápido que la deriva que sigue.

## Repetibilidad frente a exactitud

Pesa el mismo paquete diez veces. Si sale 517 ± 1 g, la báscula es **repetible** pero no **exacta**: un error sistemático que la calibración quita. Si sale entre 495 y 505, ninguna calibración lo arregla: hay que buscar la causa. Distinguirlo solo exige repetir la medida (ejercicio 3).

## En la mesa

Calibra el propio ADC del ATmega con dos puntos, como si fueran dos pesos conocidos. Desde AVCC, monta tres divisores con resistencias al 1 %: A (10 kΩ arriba, 1 kΩ abajo), B (1 kΩ arriba, 10 kΩ abajo) y C (10 kΩ y 10 kΩ). Con el programa de lectura del capítulo 16 de *Electrónica digital*, lee los tres canales (suma o promedia 16 lecturas de cada uno). Calibra con A y B, suponiendo que sus cocientes son los nominales (1/11 y 10/11), y usa la recta para predecir el cociente de C. Compáralo con el de C medido con el multímetro (V_C dividida entre AVCC, en la misma escala).

```python
random.seed(5)

def cociente(arriba, abajo):
    return abajo / (arriba + abajo)

A, B, C = (10e3, 1e3), (1e3, 10e3), (10e3, 10e3)
print([round(1024 * cociente(*p), 1) for p in (A, B, C)])  # => [93.1, 930.9, 512.0]

con_cal, sin_cal = [], []
for _ in range(500):
    tol = lambda r: r * random.uniform(0.99, 1.01)
    xa, xb, xc = (cociente(tol(a), tol(b)) for a, b in (A, B, C))
    off, gan = random.uniform(-2, 2), random.uniform(-2, 2)     # LSB, típicos del ADC
    def adc(x):
        return off + 1024 * x * (1 + gan / 1024)
    pendiente = (adc(xb) - adc(xa)) / (cociente(*B) - cociente(*A))
    xc_estimado = cociente(*A) + (adc(xc) - adc(xa)) / pendiente
    con_cal.append(1024 * (xc_estimado - xc))
    sin_cal.append(adc(xc) - 1024 * xc)
con_cal.sort()
sin_cal.sort()
print(round(con_cal[5], 1), round(con_cal[-6], 1))  # => -1.1 1.1
print(round(sin_cal[5], 1), round(sin_cal[-6], 1))  # => -2.7 2.6
```

Sin calibrar, el ADC con sus errores típicos de offset y ganancia se separa hasta 2,7 escalones del cociente verdadero de C; calibrado, 1,1. No baja a cero porque los cocientes de A y B tampoco son exactos: los supusiste nominales y tienen el 1 %. **Una calibración no es mejor que su patrón.** Si mides A y B con el multímetro y usas sus cocientes medidos en lugar de los nominales, la mejora depende de tu multímetro. Las lecturas que esperas, ±2 escalones: unos 93, 931 y 512 (con la referencia del ADC a la tensión real de AVCC, sea cual sea: la medida es ratiométrica).

## Avería

Tu báscula, recién encendida y tarada con el plato vacío, marca 0 g. Al minuto marca 2 g; a los tres, 4 g; a los diez, 5 g, y ahí se queda. Si la taras entonces, ya no se mueve. Pruebas dos cosas:

- Cambias la célula por un puente de cuatro resistencias de 1 kΩ al 1 % y repites desde frío: la lectura no se mueve más de 0,5 g en diez minutos.
- Con la célula, dejas el puente alimentado diez minutos con el ATmega apagado, enciendes y taras: ya no deriva.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Cinco gramos son 25 µV en la entrada. Para que fuera el amplificador (2,8 µV/°C la pareja de entrada), tendría que calentarse 9 °C, y cuatro MCP6002 consumen unos 2 mW: aun con 200 °C/W de encapsulado, unas décimas de grado. La primera prueba lo confirma: sin la célula no hay deriva. La segunda señala la célula: si ya está caliente al tarar, no deriva. Es el **calentamiento del puente**: los 25 mW llevan las galgas a su temperatura de trabajo en unos minutos, y como sus coeficientes de temperatura no son idénticos, el cero se mueve mientras tanto.

No es una avería, es física; la cura es de diseño: esperar unos minutos antes de tarar, dejar el puente siempre alimentado o el autocero. Bajar la excitación a 2,5 V reduce el calentamiento a la cuarta parte, pero también la señal a la mitad. Y se distingue de la fluencia porque aparece con el plato vacío.
</details>

## Resumen

- Peor caso, cuadratura (con sensibilidades) y Monte Carlo dan cifras distintas: ±4 %, ±3,2 % (3σ) y ±2,4 % (98 %) para la ganancia del amplificador con resistencias al 1 %.
- Offset y ganancia los quita una calibración de dos puntos; no linealidad, ruido y cuantificación, no; las derivas vuelven tras calibrar.
- En la báscula domina la deriva del offset de los operacionales de entrada (0,57 g/°C). La tara la quita: de ±6 g a ±2 g en cuadratura.
- En el hardware importa el coeficiente de temperatura, no la tolerancia inicial: redes de resistencias y operacionales con autocero.
- En el firmware: tara (un punto), ganancia con una masa cerca del fondo de escala (dos puntos, en EEPROM), tabla si hace falta.
- El calentamiento del puente mueve el cero los primeros minutos: espera, alimentación continua o autocero.
- Repetible no es exacto, y una calibración no es mejor que su patrón.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la sensibilidad de la ganancia a R5 es 0,495 y a RG es 0,989?</summary>

G1 = 1 + (R5 + R6)/RG. Si R5 sube un 1 %, el término (R5 + R6)/RG sube 0,47/1 = 0,47 sobre un total de 95: un 0,495 %. Si RG sube un 1 %, todo el término 94 baja un 1 %: 0,94 sobre 95, un 0,989 %. El «1 +» del principio diluye un poco las dos. R7 y R9 entran en un cociente puro y pesan 1. Por eso, si solo puedes comprar una resistencia buena para la primera etapa, que sea RG: pesa el doble que cada una de las otras dos, y como es una sola, no tiene compañera con la que compensarse.
</details>

<details class="ej" markdown="1">
<summary>2. Rehaz el presupuesto para una cocina a 30 °C con la báscula calibrada a 20 °C y un operacional con autocero de 0,05 µV/°C</summary>

En el código, cambia la deriva del offset a 0.05e-6 · √2: la partida baja de 5,66 g a 0,14 g, y sin tarar el total en cuadratura pasa de 6,1 g a unos 2,2 g, casi lo mismo que tarando con el MCP6002. El autocero hace innecesaria la tara para corregir la temperatura (se sigue usando para el cuenco). Lo que queda son las derivas de ganancia (1 g cada una) y la cuantificación y la INL del ADC (0,63 g): el siguiente paso sería una red de resistencias para la ganancia y un ADC con más bits. Haz el cálculo: `totales` con la lista nueva.
</details>

<details class="ej" markdown="1">
<summary>3. Una báscula barata comprada en línea marca 503, 497, 501, 499 y 502 g con un paquete de 500 g. Otra marca 512, 512, 513, 512 y 512 g. ¿Cuál es mejor y qué le harías a cada una?</summary>

La primera es exacta en promedio (500,4 g) pero poco repetible: ±3 g de dispersión. La segunda es muy repetible (±0,5 g) pero tiene un error sistemático de 12 g, un 2,4 %: un error de ganancia. La segunda es la mejor báscula: basta calibrarla con una masa conocida, y su error desaparece. A la primera no la arregla ninguna calibración: hay que buscar el origen de la dispersión (ruido eléctrico, un plato que roza, la fluencia, una tara que se hizo con algo encima). Con un instrumento que «mide mal», lo primero es repetir la medida y separar lo sistemático de lo aleatorio.
</details>
