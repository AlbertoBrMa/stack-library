# Resistencia y ley de Ohm

Si conectas un cable directamente entre los bornes de una pila, la corriente es enorme y el cable se calienta: un cortocircuito. Si en medio pones una resistencia de 1 kΩ, pasan unos miliamperios tranquilos. La **resistencia** es lo que decide cuánta corriente provoca una tensión, y la **ley de Ohm** es la relación que lo cuantifica. Es la fórmula que más vas a usar en tu vida de electrónico, y también la que más se aplica donde no vale.

Verás de dónde sale la resistencia de un material, qué dice exactamente la ley de Ohm y qué es un componente «óhmico», qué hace la temperatura, y cómo son las resistencias que comprarás: código de colores, tolerancia, series E12 y E24 y montaje superficial. En la mesa leerás y medirás resistencias, y diagnosticarás una que marca lo que no debe.

## Por qué un material se resiste

Recuerda el cobre del capítulo 2: un mar de electrones libres entre iones fijos. El campo eléctrico empuja a los electrones, pero no aceleran sin fin: chocan con los iones de la red, que vibran por la temperatura, y con las imperfecciones del metal. Cada choque convierte la energía ganada en vibración de la red, es decir, en **calor**. El resultado es una velocidad media de avance proporcional al campo.

De ahí salen tres dependencias intuitivas:

- **El material**: cuantos más choques y menos electrones libres, más cuesta. Se resume en la **resistividad** ρ (en Ω·m).
- **La longitud** *L*: un cable el doble de largo tiene el doble de tramo en el que chocar. Resistencia proporcional a *L*.
- **La sección** *A*: un cable el doble de grueso son dos caminos en paralelo. Resistencia inversamente proporcional a *A*.

R = ρ · L / A

La resistencia se mide en **ohmios** (Ω). Para el cobre recocido, la norma IEC 60028 fija como referencia 1/58 Ω·mm²/m a 20 °C, unos 0,0172 Ω·mm²/m (usar mm² y metros es lo práctico para cables). Con eso puedes calcular la resistencia de cualquier cable:

```python
import math

RHO_CU = 1 / 58          # Ω·mm²/m a 20 °C (IEC 60028, cobre recocido)

def r_cable(longitud_m, seccion_mm2, rho=RHO_CU):
    return rho * longitud_m / seccion_mm2

# Prolongador de 20 m con cable de 1,5 mm²: la corriente va y vuelve (40 m)
print(round(r_cable(40, 1.5), 3), "Ω")  # => 0.46 Ω

# Cable de placa de prototipos de 20 cm, calibre 28 AWG
d = 0.127 * 92 ** ((36 - 28) / 39)      # diámetro AWG, en mm
seccion = math.pi * d ** 2 / 4
print(round(d, 3), "mm;", round(r_cable(0.2, seccion), 3), "Ω")  # => 0.321 mm; 0.043 Ω
```

En **AWG** (*American Wire Gauge*), la forma habitual de dar el grosor de los cables finos, un número **mayor** es un cable **más fino**. Cuatro centésimas de ohmio no importan con miliamperios; con amperios, sí (capítulo 4). Y un apunte de vocabulario: «resistencia» es a la vez la magnitud y el componente (en inglés, *resistance* y *resistor*).

## La ley de Ohm

Georg Ohm observó en 1827 que, en un conductor metálico a temperatura constante, la corriente es **proporcional** a la tensión aplicada. La constante de proporcionalidad es la resistencia:

V = I · R

y sus dos despejes, I = V / R y R = V / I. Es lo que hiciste en el capítulo 1 con la pila de 9 V y la resistencia de 1 kΩ: 9 mA.

Lo importante no es la fórmula, sino la palabra **proporcional**: si duplicas la tensión, se duplica la corriente; la gráfica de I frente a V es una **recta** que pasa por el origen. Puedes verlo con ngspice haciendo un **barrido en continua** (`dc`): la fuente toma los valores de 0 a 10 V de uno en uno y ngspice resuelve el circuito para cada uno.

```spice
Ley de Ohm: barrido de tension sobre 1 kOhm
V1 1 0 0
R1 1 0 1k
.control
dc V1 0 10 1
let i = -i(V1)
print i[5]  $ => 5 mA
print i[10]  $ => 10 mA
print v(1)[10] / i[10]  $ => 1 kOhm
.endc
.end
```

Tras `dc V1 0 10 1`, `i` es un **vector** con una corriente por punto, e `i[5]` es el sexto (a 5 V; se cuenta desde 0). V/I sale 1.000 Ω en cualquier punto: eso es ser óhmico.

## Qué significa «óhmico», y qué no lo es

Hay que distinguir dos afirmaciones que suelen mezclarse:

- **Definición** de resistencia: R = V / I, el cociente entre tensión y corriente en un punto de trabajo. Siempre se puede calcular para cualquier componente.
- **Ley de Ohm**: ese cociente es **constante**, no depende de la tensión ni de la corriente. Esto solo lo cumplen algunos materiales y componentes, que se llaman **óhmicos** o lineales: los metales y las resistencias, mientras su temperatura no cambie mucho.

Muchos componentes no son óhmicos. Un **diodo** casi no conduce por debajo de cierta tensión y conduce muchísimo por encima: su curva I–V es una exponencial, no una recta (capítulo 25). Un LED, igual. Aplicar V = I · R a un LED como si su «resistencia» fuera fija es el error típico que lo quema (capítulo 6).

La ley de Ohm es, pues, una ley **aproximada**, no universal como la conservación de la carga: describe bien un comportamiento concreto en un rango concreto. Y el enemigo de ese rango es la temperatura.

## La temperatura cambia la resistencia

Si los choques con la red vibrante son la causa de la resistencia, calentar el metal (más vibración) debería aumentarla. Así es: en los metales, la resistencia **sube** con la temperatura. Cerca de la temperatura ambiente, el aumento es casi lineal:

R(T) = R₂₀ · (1 + α · (T − 20 °C))

donde α es el **coeficiente de temperatura**. Para el cobre vale unos 0,00393 por grado: un cable que se calienta de 20 °C a 70 °C tiene casi un 20 % más de resistencia.

```python
ALFA_CU = 0.00393        # 1/°C, cobre cerca de 20 °C

def r_temperatura(r20, t, alfa=ALFA_CU):
    return r20 * (1 + alfa * (t - 20))

print(round(r_temperatura(1.0, 70), 2))  # => 1.2
```

El caso extremo es la **bombilla incandescente**. Su filamento de wolframio trabaja a más de 2.000 °C, y a esa temperatura su resistencia es del orden de diez veces mayor que en frío. Una bombilla de 60 W a 230 V tiene, encendida:

```python
print(round(230 ** 2 / 60), "Ω en caliente")  # => 882 Ω en caliente
```

(P = V²/R llega en el capítulo 4). En frío mide mucho menos, así que al encenderla pasa una corriente varias veces mayor que la nominal hasta que el filamento se calienta: por eso las bombillas se fundían casi siempre al encender. Su curva I–V se dobla hacia abajo: más corriente, más calor, más resistencia.

Los **termistores** aprovechan el efecto a propósito: un **NTC** (coeficiente negativo) baja su resistencia al calentarse, mucho y de forma conocida, y sirve para medir temperatura (capítulo 12).

Las resistencias, en cambio, se fabrican para que su valor cambie poco: sus hojas de datos dan el coeficiente en **ppm/K**. Con ±50 ppm/K, el valor cambia un 0,05 % cada 10 °C: despreciable para casi todo.

## Resistencias reales: el código de colores

Las resistencias de patillas (de **orificio pasante**) son cilindros de cerámica con una película de carbón o de metal, un surco en espiral que ajusta el valor y **bandas de colores**. El código lo define la norma **IEC 60062**:

| Color | Cifra | Multiplicador | Tolerancia |
|---|---|---|---|
| Negro | 0 | ×1 | |
| Marrón | 1 | ×10 | ±1 % |
| Rojo | 2 | ×100 | ±2 % |
| Naranja | 3 | ×1 k | |
| Amarillo | 4 | ×10 k | |
| Verde | 5 | ×100 k | ±0,5 % |
| Azul | 6 | ×1 M | ±0,25 % |
| Violeta | 7 | ×10 M | ±0,1 % |
| Gris | 8 | | |
| Blanco | 9 | | |
| Oro | | ×0,1 | ±5 % |
| Plata | | ×0,01 | ±10 % |

Con **cuatro bandas**: dos cifras, multiplicador y tolerancia. Con **cinco** (las de precisión): tres cifras, multiplicador y tolerancia. La banda de tolerancia suele estar algo separada de las demás, y eso te dice por qué lado empezar a leer. En Python:

```python
COLORES = ["negro", "marrón", "rojo", "naranja", "amarillo",
           "verde", "azul", "violeta", "gris", "blanco"]
MULT_ESPECIAL = {"oro": 0.1, "plata": 0.01}
TOLERANCIA = {"marrón": 1, "rojo": 2, "verde": 0.5, "azul": 0.25,
              "violeta": 0.1, "oro": 5, "plata": 10}

def leer_bandas(*bandas):
    *cifras, mult, tol = bandas
    valor = 0
    for c in cifras:
        valor = valor * 10 + COLORES.index(c)
    factor = MULT_ESPECIAL.get(mult) or 10 ** COLORES.index(mult)
    return round(valor * factor, 6), TOLERANCIA[tol]

print(leer_bandas("marrón", "negro", "rojo", "oro"))  # => (1000, 5)
print(leer_bandas("amarillo", "violeta", "naranja", "oro"))  # => (47000, 5)
print(leer_bandas("marrón", "negro", "negro", "marrón", "marrón"))  # => (1000, 1)
print(leer_bandas("amarillo", "violeta", "oro", "oro"))  # => (4.7, 5)
```

Marrón-negro-rojo es 1, 0 y «dos ceros»: **el multiplicador es el número de ceros**. Los fallos típicos: confundir marrón, rojo y naranja con luz amarilla, y leer al revés una de cinco bandas. Ante la duda, el multímetro manda.

## Tolerancia y series E12 y E24

La **tolerancia** es el margen garantizado: una de 1 kΩ al ±5 % puede valer entre 950 Ω y 1.050 Ω y estar bien fabricada.

Eso explica los valores tan raros que venden: 1,0; 1,2; 1,5; 1,8; 2,2; 2,7; 3,3; 3,9; 4,7; 5,6; 6,8; 8,2 (y sus múltiplos por 10, 100…). Es la serie **E12**, una de las **series de valores normalizados** de la norma **IEC 60063**. ¿Por qué esos números?

Si las resistencias tienen una tolerancia del ±10 %, no tiene sentido fabricar valores a menos de un 20 % unos de otros: sus márgenes se solaparían. Lo lógico es que cada valor sea el anterior **multiplicado** por una constante, de modo que en cada década (de 1 a 10) quepan 12 pasos iguales en proporción. Esa constante es la raíz duodécima de 10:

```python
E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]   # IEC 60063

razon = 10 ** (1 / 12)
print(round(razon, 4))  # => 1.2115
teorica = [round(razon ** k, 1) for k in range(12)]
print(teorica)  # => [1.0, 1.2, 1.5, 1.8, 2.2, 2.6, 3.2, 3.8, 4.6, 5.6, 6.8, 8.3]
print([(e, t) for e, t in zip(E12, teorica) if e != t])  # => [(2.7, 2.6), (3.3, 3.2), (3.9, 3.8), (4.7, 4.6), (8.2, 8.3)]
```

Es una **progresión geométrica**; los cinco valores que no coinciden son históricos, anteriores a la norma, y se conservaron. ¿Cubre la serie todo el rango con ±10 %?

```python
huecos = []
for a, b in zip(E12, E12[1:] + [10.0]):
    techo, suelo = a * 1.10, b * 0.90       # márgenes de ±10 % de dos valores vecinos
    huecos.append(round(suelo - techo, 2))
print(max(huecos))  # => 0.03
```

El mayor hueco es de 0,03 (entre 1,32 y 1,35, de 1,2 a 1,5): con resistencias al ±10 %, la serie E12 cubre prácticamente cualquier valor. La **E24** (24 valores por década, para ±5 %) añade 1,1; 1,3; 1,6; 2,0; 2,4; 3,0; 3,6; 4,3; 5,1; 6,2; 7,5; 9,1. Hay también E6, E48, E96 y E192. Hoy las resistencias al ±1 % son baratas, pero se siguen vendiendo en valores E12 o E24.

Consecuencia práctica: si calculas «necesito 1.130 Ω», elige el normalizado más cercano (1,1 kΩ o 1,2 kΩ) y comprueba que el circuito funciona con él y con su tolerancia, o combina dos (capítulo 8).

## Potencia nominal y tamaños

Una resistencia convierte en calor la energía que le llega, con un límite: la **potencia nominal**. Las más comunes son de **1/4 W** (un cuerpo de unos 6 mm) y 1/2 W; por encima, 1 W, 2 W, 5 W. El tamaño no indica los ohmios, sino cuánto calor puede soltar. El capítulo 4 explica cómo elegirla con margen.

## Resistencias de montaje superficial

En un aparato moderno las resistencias son pequeños rectángulos negros de **montaje superficial** (SMD). Su tamaño se da con cuatro cifras, en pulgadas o en milímetros: una **0603** mide 1,6 × 0,8 mm, y en métrico se llama **1608**. Las más comunes son 0402, 0603, 0805 y 1206, y su potencia típica crece con el tamaño (en la serie RC de Yageo, por ejemplo, de 1/10 W en 0603 a 1/4 W en 1206; consulta siempre la hoja de datos de la que uses).

Su valor va impreso con un código numérico, cuando cabe:

- **Tres cifras**: dos cifras y el número de ceros. `472` = 47 × 10² = 4,7 kΩ.
- **Cuatro cifras** (resistencias al 1 %): tres cifras y los ceros. `1002` = 100 × 10² = 10 kΩ.
- **R** marca la coma decimal: `4R7` = 4,7 Ω.
- El código **EIA-96** (dos cifras y una letra, como `01C`) indica un valor de la serie E96 por su posición y un multiplicador por letra; `01C` son 10 kΩ. Necesita su tabla.

```python
def smd(codigo):
    if "R" in codigo:
        return float(codigo.replace("R", "."))
    cifras, ceros = codigo[:-1], int(codigo[-1])
    return int(cifras) * 10 ** ceros

print(smd("472"), smd("1002"), smd("4R7"), smd("000"))  # => 4700 10000 4.7 0
```

`000` es un puente de 0 Ω. Las 0402 y menores no llevan marca: solo se distinguen midiendo.

## En la mesa: leer y medir resistencias

Necesitas el multímetro y un puñado de resistencias del surtido: al menos cinco del mismo valor (por ejemplo, 1 kΩ al 5 %, marrón-negro-rojo-oro) y algunas de valores distintos.

**Leer y medir.** Lee cada resistencia por sus colores y mídela en **resistencia** (Ω), fuera de cualquier circuito, con pinzas cocodrilo o apoyando las puntas, **sin tocar las dos patillas con los dedos**. Sin autorrango, elige la escala inmediatamente superior al valor esperado (2 kΩ para 1 kΩ).

Qué esperar con las de 1 kΩ al 5 %: cualquier valor entre 950 Ω y 1.050 Ω es correcto. Además, el multímetro tiene su propia incertidumbre; con una especificación típica de ±(0,8 % + 1 dígito) en la escala de 2 kΩ (consulta el manual del tuyo), el margen de lectura aceptable se abre un poco:

```python
nominal, tol = 1000, 0.05
error_rel, digito = 0.008, 1        # ±(0,8 % + 1 dígito), resolución de 1 Ω
minimo = nominal * (1 - tol) * (1 - error_rel) - digito
maximo = nominal * (1 + tol) * (1 + error_rel) + digito
print(round(minimo), round(maximo))  # => 941 1059
```

Lo normal es que las cinco salgan **parecidas entre sí** (del mismo lote) y no exactamente 1.000. Si una se sale de 941–1.059 Ω, está mal (o la has leído mal).

**El efecto de los dedos.** Ahora mide una resistencia de valor alto, de 1 MΩ (marrón-negro-verde), primero bien sujeta con pinzas y luego **apretando cada patilla contra una punta con los dedos de cada mano**. La segunda lectura será menor. Tu cuerpo es otra resistencia **en paralelo** con la que mides: el multímetro inyecta una pequeña corriente (capítulo 5), y parte se va por ti. Si tu cuerpo, entre las dos manos, presentara por ejemplo 500 kΩ, el multímetro vería:

```spice
Ohmimetro sobre 1 MOhm sujeta con los dedos
* El multimetro inyecta una corriente pequena y mide la tension
Iohm 0 1 1u
Rmedida 1 0 1meg
Rcuerpo 1 0 500k
.control
op
print v(1) / 1u  $ => 333 kOhm
.endc
.end
```

El ohmímetro se simula como lo que es por dentro: una fuente de corriente conocida (1 µA) y un voltímetro; la resistencia «medida» es V/I. Con 100 Ω tu cuerpo no se nota; con megaohmios, domina. Tu piel varía mucho con la humedad, así que tu lectura no coincidirá con este número: lo que deberías ver es que **baja**, más cuanto más aprietes.

## Avería: una resistencia que mide lo que no debe

En una placa de un aparato de juguete, una resistencia con bandas marrón-negro-naranja (10 kΩ) mide **3,2 kΩ** con el multímetro, sin desoldarla. Una segunda resistencia, en otra placa, mide `OL` (infinito) y tiene una mancha oscura en el centro del cuerpo.

<details class="ej" markdown="1">
<summary>¿Están estropeadas las dos?</summary>

**La de 3,2 kΩ probablemente está bien.** La has medido **dentro del circuito**, y el multímetro mide todo lo que hay conectado entre sus puntas. Si en la placa hay otro camino entre esos dos puntos (por ejemplo, otra resistencia de 4,7 kΩ), ve las dos en paralelo:

```spice
Medir 10k dentro del circuito con otra rama en paralelo
Iohm 0 1 1u
R10k 1 0 10k
Rotra 1 0 4.7k
.control
op
print v(1) / 1u  $ => 3,2 kOhm
.endc
.end
```

El valor medido es **menor** que el nominal, nunca mayor: un camino en paralelo solo puede añadir conducción. La regla: **para medir una resistencia de verdad, sácala del circuito**, o al menos levanta una de sus patillas. Y siempre **sin tensión**: con el circuito alimentado, el ohmímetro mide tonterías o se daña.

**La de `OL` sí está estropeada: está abierta.** Una resistencia que se calienta demasiado puede quemar su película en un punto y cortarse; la mancha oscura es la marca. Pero cambiarla no basta: **algo hizo pasar por ella más potencia de la que aguantaba**. Antes de poner una nueva, busca el porqué: un cortocircuito más allá, un valor mal elegido, una potencia insuficiente. La avería del capítulo 4 sigue exactamente este caso.
</details>

## Resumen

- La resistencia nace de los **choques** de los electrones con la red, que convierten energía en calor. R = ρ · L / A; cobre: 1/58 Ω·mm²/m a 20 °C (IEC 60028).
- **Ley de Ohm**: en un componente **óhmico**, V = I · R con R constante; su curva I–V es una recta. Diodos, LED y bombillas no son óhmicos.
- En los metales, la resistencia **sube con la temperatura** (cobre: ≈ 0,393 % por °C). Un filamento caliente tiene del orden de diez veces la resistencia que en frío. Los **NTC** bajan su resistencia al calentarse y sirven para medir temperatura.
- **Código de colores** (IEC 60062): cifras, multiplicador (= número de ceros) y tolerancia. Oro ±5 %, marrón ±1 %.
- La **tolerancia** es el margen garantizado. Las **series E12 y E24** (IEC 60063) son progresiones geométricas (10^(1/12), 10^(1/24)) con algunos valores históricos, pensadas para cubrir todo el rango con ±10 % y ±5 %.
- La **potencia nominal** (1/4 W, 1/2 W…) limita el calor que puede soltar. Las **SMD** se marcan con `472`, `1002`, `4R7` o EIA-96.
- Mide las resistencias **sin tensión y fuera del circuito**: dentro, los caminos en paralelo dan un valor menor; con los dedos en las patillas, tu cuerpo también está en paralelo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Tienes 10 m de cable de 0,5 mm² y otros 10 m de 2,5 mm², del mismo cobre. ¿Qué relación hay entre sus resistencias? ¿Y si el fino se calienta a 60 °C?</summary>

La resistencia es inversamente proporcional a la sección: el fino tiene 2,5 / 0,5 = 5 veces más resistencia. Con la fórmula, a 20 °C, 0,345 Ω frente a 0,069 Ω. Si el fino se calienta a 60 °C, su resistencia sube un 0,393 % por grado durante 40 grados, casi un 16 %:

```python
r_fino = r_cable(10, 0.5)
r_grueso = r_cable(10, 2.5)
print(round(r_fino, 3), round(r_grueso, 3), round(r_fino / r_grueso, 1))  # => 0.345 0.069 5.0
print(round(r_temperatura(r_fino, 60), 3))  # => 0.399
```

Fíjate en el bucle: más resistencia, más calor con la misma corriente (capítulo 4), y más calor, más resistencia. En un cable bien dimensionado se estabiliza; en uno demasiado fino puede fundir el aislante.
</details>

<details class="ej" markdown="1">
<summary>2. Un cálculo te dice que necesitas 3.000 Ω. Tu surtido es E12 al 5 %. ¿Qué valor eliges y cuál es el rango real que puede tener?</summary>

3.000 Ω no está en E12 (3,0 está en E24). Los vecinos E12 son 2,7 kΩ y 3,3 kΩ, a un −10 % y un +10 % respectivamente. Hay que elegir según qué sea peor en tu circuito: si la resistencia limita una corriente (como la de un LED), la mayor (3,3 kΩ) es la opción segura, porque da algo menos de corriente.

```python
for nominal in (2700, 3300):
    print(nominal, round(nominal * 0.95), round(nominal * 1.05))
print(round(3300 * 0.95), round(3300 * 1.05))  # => 3135 3465
```

Con la de 3,3 kΩ al 5 %, el valor real puede estar entre 3.135 Ω y 3.465 Ω. Si necesitas algo más exacto, puedes combinar resistencias en serie o en paralelo (capítulo 8), o comprar el valor de la E24.
</details>

<details class="ej" markdown="1">
<summary>3. Mides la bobina de un relé de 5 V con el multímetro y marca 70 Ω. Alguien concluye que, a 5 V, «consumirá 5/70 = 71 mA». ¿Se puede fiar de esa cuenta?</summary>

Bastante, con dos matices. La bobina es un hilo de cobre enrollado: en **continua** y en régimen estable se comporta como una resistencia óhmica, y la cuenta da 71 mA (por eso un pin de microcontrolador no puede moverlo directamente: capítulo 26).

Los matices: el cobre se calienta con el uso y su resistencia sube, así que en caliente la corriente será algo menor. Y durante los **cambios**, sobre todo al desconectar, la bobina se comporta como una inductancia y aparece un pico de tensión que puede destruir lo que la gobierna (capítulo 15). Ohm describe el estado estable, no el transitorio.
</details>
