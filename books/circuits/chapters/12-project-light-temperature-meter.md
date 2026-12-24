# Proyecto de mesa: un medidor de luz y temperatura

Casi todos los sensores baratos hacen lo mismo: cambian su resistencia con algo del mundo físico. Un **termistor NTC** baja su resistencia cuando se calienta; una **LDR** (fotorresistencia) la baja cuando le da la luz. El multímetro y el microcontrolador no miden resistencias sobre la marcha: miden tensiones. El puente entre las dos cosas es el **divisor de tensión** del capítulo 8, y diseñarlo bien es el tema de este proyecto.

Vas a montar dos divisores alimentados con dos pilas AA, leerlos con el multímetro y convertir la tensión en temperatura y en luz. Por el camino elegirás la resistencia fija que da la máxima sensibilidad, usarás la ecuación beta del NTC con los datos de una hoja de datos real, calibrarás con dos puntos (agua con hielo y el ambiente), calcularás el efecto de carga del multímetro y del ADC de un microcontrolador (con el equivalente de Thévenin del capítulo 10) y verás el **autocalentamiento**: el sensor que se calienta con su propia corriente. Repasa los capítulos 8 y 10 antes de empezar.

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**: cada etapa tiene pistas plegadas; ábrelas solo si te atascas. Todo funciona con dos pilas AA (3 V) o, en la etapa 5, con una pila de 9 V. No hay nada peligroso, pero ten en cuenta que el recubrimiento del termistor no está pensado para mojarse: para meterlo en agua, protégelo en una bolsa de plástico fina o con cinta, y mantén las patas y las conexiones secas. Los valores esperados están **calculados y simulados**, no medidos: tus medidas se parecerán dentro de los márgenes que explica cada etapa.

## Lo que necesitas

- **Un termistor NTC de 10 kΩ**. Las cuentas usan el Vishay NTCLE100E3103JB0, cuya hoja de datos da: R25 = 10 kΩ ± 5 % (la `J` de la referencia), B25/85 = 3977 K ± 0,75 %, constante de disipación δ = 7 mW/K y constante de tiempo térmica de 15 s (estas dos, «solo como información»), y una tabla de resistencia frente a temperatura. Si tienes otro (muchos se venden como «10 kΩ, B 3950»), usa los datos de su hoja.
- **Una LDR de tipo GL5528**. Según su hoja de datos (hay varias versiones del fabricante, Senba, con valores algo distintos): de 8 a 20 kΩ (o de 10 a 20 kΩ, según la versión) a 10 lux, al menos 1 MΩ en oscuridad, un coeficiente γ = 0,7 entre 10 y 100 lux, y 100 mW de potencia máxima. Lleva sulfuro de cadmio, una sustancia restringida por la directiva europea RoHS; en productos nuevos se usan fotodiodos o fototransistores, pero para aprender la LDR es perfecta.
- Resistencias de 10 kΩ y 2,2 kΩ al 1 % (si son del 5 %, los márgenes crecen), y una de 1 kΩ para la etapa 5.
- Portapilas de 2 × AA, una pila de 9 V con su conector, placa de prototipos y cables.
- El multímetro, un vaso con agua y mucho hielo picado, un termómetro de referencia (uno de cocina o de ambiente) y la linterna del móvil.

## Las medidas esperadas

Con la alimentación a 3,00 V exactos (si tus pilas dan otra tensión, multiplica los valores de tensión por `Vcc/3`; mejor aún, trabaja con el cociente `Vout/Vcc`, como se explica en la etapa 2):

| Medida | Esperado | Margen razonable | De dónde sale |
|---|---|---|---|
| R del NTC con el óhmetro a 25 °C | 10,0 kΩ | 9,5–10,5 kΩ, y un 4,4 % menos por cada grado más | Hoja de datos |
| Vout del NTC a 0 °C (agua con hielo) | 0,705 V | 0,669–0,744 V | Etapa 2 |
| Vout del NTC a 25 °C | 1,500 V | 1,456–1,546 V | Etapa 2 |
| Vout del NTC a 40 °C (agua tibia) | 1,957 V | 1,913–2,001 V | Etapa 2 |
| Error de la ecuación beta a 0 °C | +0,8 °C | — | Etapa 2 |
| Vout de la LDR tapada | menos de 7 mV | — | Etapa 4 |
| Vout de la LDR a 10 / 100 / 1000 lux | 0,45 / 1,40 / 2,44 V | 0,30–0,65 / 0,91–1,90 / 1,91–2,75 V | Etapa 4 |
| Autocalentamiento con 9 V y 1 kΩ | +1,0 °C, Vout sube unos 33 mV | según la corriente de aire | Etapa 5 |
| Error por el voltímetro de 10 MΩ | −0,75 mV a 25 °C | despreciable | Etapa 3 |

La tabla de la LDR es la menos precisa con diferencia: esos márgenes tan anchos son honestos, y son la razón de que una LDR sirva para saber «si hay luz», no para medir lux.

## Etapa 1: medir los componentes sueltos

Antes de montar, mide con el óhmetro la resistencia de 10 kΩ (apunta su valor real, lo usarás en las cuentas) y el NTC, sujetándolo por los cables y no por la cabeza: tus dedos están a más de 30 °C y lo calentarían. Apunta también la temperatura del termómetro de referencia. Luego coge el NTC entre los dedos y mira cómo baja la resistencia durante unos segundos.

La hoja de datos da el **coeficiente de temperatura** a 25 °C: −4,38 %/K. Por eso la columna del margen dice «un 4,4 % menos por cada grado más»: si tu habitación está a 22 °C, el NTC debería dar unos 11,5 kΩ, no 10 kΩ. Y por eso la tolerancia del ±5 % en R25 equivale a algo más de **un grado** de error si no calibras:

```python
import math

T0 = 273.15

def r_ntc(t, r25=10e3, b=3977):
    """Ecuación beta: resistencia del NTC a t grados Celsius."""
    return r25 * math.exp(b * (1 / (t + T0) - 1 / (25 + T0)))

print(round(r_ntc(22)))  # => 11452
print(round(math.log(1.05) / (3977 / (25 + T0) ** 2), 2))  # => 1.09
```

<details class="ej" markdown="1">
<summary>Pista: ¿por qué el óhmetro no calienta el termistor y el divisor puede que sí?</summary>

El óhmetro mide inyectando una corriente pequeña y fija (capítulo 5), elegida para no calentar lo que mide; la potencia en el NTC es minúscula. En un divisor, la corriente la decide tu circuito: con tensiones altas y resistencias bajas puede ser de miliamperios. Lo verás en la etapa 5.
</details>

## Etapa 2: el divisor del termistor y la ecuación beta

Monta el NTC arriba y la resistencia fija abajo:

![Esquema del divisor del termistor: una pila de 3 V pone a +3 V un extremo del NTC; el otro extremo del NTC es Vout, que baja a masa por Rf de 10 kΩ. Vout va a la punta (+) del multímetro y la masa a la punta (−).](figures/12-ntc-divider.svg "El NTC arriba y Rf de 10 kΩ abajo: Vout sube con la temperatura")

Así `Vout = Vcc · Rf / (Rf + R_NTC)` **sube** con la temperatura, que es lo intuitivo. ¿Por qué Rf = 10 kΩ? La sensibilidad (cuántos milivoltios cambia Vout por grado) depende de Rf: con Rf muy pequeña, Vout es casi cero y cambia poco; con Rf muy grande, Vout es casi Vcc y también cambia poco. Un barrido con valores normalizados:

```python
def vout(t, rf=10e3, vcc=3.0, **ntc):
    return vcc * rf / (rf + r_ntc(t, **ntc))

def sensibilidad(rf, t=25):
    return (vout(t + 0.5, rf) - vout(t - 0.5, rf)) * 1000   # mV por grado

print([round(sensibilidad(rf), 1) for rf in (1e3, 4.7e3, 10e3, 22e3, 100e3)])  # => [11.1, 29.2, 33.6, 28.8, 11.1]
```

El máximo está en **Rf = R_NTC a la temperatura que más te interesa**: 10 kΩ para 25 °C. Se demuestra igual que la máxima transferencia de potencia del capítulo 10 (de hecho, la sensibilidad tiene la misma forma, `Rf·R/(Rf + R)²`, y es máxima con las dos iguales). Fíjate en la simetría del barrido: 1 kΩ y 100 kΩ dan lo mismo, porque están a un factor 10 por debajo y por encima. Si te interesa un rango (por ejemplo, de 0 a 50 °C), un buen compromiso es la media geométrica de las resistencias en los extremos, `√(R0 · R50) = √(32 554 · 3605) ≈ 10,8 kΩ`: otra vez 10 kΩ.

Para pasar de tensión a temperatura, despeja la resistencia del divisor y luego la temperatura de la ecuación beta:

```text
 R_NTC = Rf · (Vcc/Vout − 1)
 T = 1 / (1/T25 + ln(R_NTC/R25) / B)     (en kelvin)
```

```python
def temperatura(r, r25=10e3, b=3977):
    return 1 / (1 / (25 + T0) + math.log(r / r25) / b) - T0

def leer(vcc, v, rf=10e3, **ntc):
    return temperatura(rf * (vcc / v - 1), **ntc)

print(round(leer(3.0, 1.5), 2), round(leer(3.21, 1.605), 2))  # => 25.0 25.0
tabla = {0: 32554, 25: 10000, 40: 5330}     # hoja de datos de Vishay
print({t: round(temperatura(r), 2) for t, r in tabla.items()})  # => {0: 0.76, 25: 25.0, 40: 39.76}
print({t: round(3 * 10e3 / (10e3 + r), 3) for t, r in tabla.items()})  # => {0: 0.705, 25: 1.5, 40: 1.957}
```

Tres cosas que sacar de aquí:

- **La medida es proporcional (ratiométrica).** `leer` solo usa el cociente `Vout/Vcc`: con 3,21 V de pilas nuevas y 1,605 V de salida, la temperatura es la misma. Mide siempre las dos tensiones; así la tensión de las pilas deja de importar. Un microcontrolador hace lo mismo si usa su alimentación como referencia del ADC.
- **La ecuación beta es una aproximación.** El fabricante ajusta B entre 25 y 85 °C, así que a 0 °C, con la resistencia exacta de su tabla, la ecuación da 0,76 °C. Si quieres más precisión fuera de ese rango, interpola en la tabla o usa la ecuación de Steinhart-Hart (con tres coeficientes en lugar de dos).
- **Los valores esperados** de la tabla de medidas salen de la tabla de Vishay, con sus márgenes: R25 ± 5 %, B ± 0,75 % (que la hoja de datos traduce en un ±0,92 % de resistencia a 0 °C y un ±0,48 % a 40 °C) y Rf ± 1 %:

```python
from itertools import product

def margen(r, tol_b):
    vs = [3 * 10e3 * (1 + a) / (10e3 * (1 + a) + r * (1 + b) * (1 + c * tol_b))
          for a, b, c in product((-0.01, 0.01), (-0.05, 0.05), (-1, 1))]
    return round(min(vs), 3), round(max(vs), 3)

print(margen(32554, 0.0092), margen(10000, 0), margen(5330, 0.0048))  # => (0.669, 0.744) (1.456, 1.546) (1.913, 2.001)
```

Mide la tensión de las pilas y Vout a temperatura ambiente, calcula la temperatura con `leer` y compárala con el termómetro de referencia. Una diferencia de un grado es normal antes de calibrar.

<details class="ej" markdown="1">
<summary>Pista: la lectura cambia sola durante el primer minuto</summary>

Si acabas de tocar el NTC o acabas de sacarlo de otra parte, está volviendo a la temperatura del aire. La hoja de datos da una constante de tiempo térmica de unos 15 s en aire: tras 15 s ha recorrido el 63 % del camino, y tras un minuto (cuatro constantes) casi todo. Es la misma exponencial que verás en los condensadores (capítulo 14). Espera a que la lectura se estabilice antes de apuntarla.
</details>

## Etapa 3: el efecto de carga del instrumento

El multímetro tiene una resistencia de entrada de unos 10 MΩ (mira su manual). Conectado a Vout, queda en paralelo con Rf y altera el divisor. ¿Cuánto? El capítulo 10 da la herramienta: visto desde Vout, el divisor es un Thévenin con `Rth = Rf ∥ R_NTC`, que a 25 °C son 5 kΩ. Frente a 10 MΩ, el error relativo es de `5 kΩ / 10 MΩ = 0,05 %`. Simulado con el multímetro como una resistencia de 10 MΩ:

```spice
divisor del NTC con la carga del multimetro (10 Mohm)
V1 vcc 0 3
Rntc vcc out 10k
Rf out 0 10k
Rm out 0 10meg
.control
op
print v(out)  $ => 1,49925 V ±0,01 %
print 1.5 - v(out)  $ => 0,75 mV ±2 %
alter Rntc 32554
op
print v(out)  $ => 0,70445 V ±0,01 %
alter Rntc 5330
op
print v(out)  $ => 1,95627 V ±0,01 %
.endc
.end
```

Tres cuartos de milivoltio a 25 °C, es decir, unos 0,02 °C con 33,6 mV/K de sensibilidad: despreciable.

Con el **ADC de un microcontrolador** la cosa cambia. La entrada de un ADC no es una resistencia fija: en cada lectura conecta un condensador pequeño (el de muestreo y retención) que tiene que cargarse a través de la resistencia de lo que le conectes, en un tiempo muy corto. Por eso los fabricantes piden una resistencia de fuente máxima; la hoja de datos del ATmega328P (el de Arduino Uno), en su apartado *Analog Input Circuitry*, dice que su ADC está optimizado para señales con una impedancia de salida de unos 10 kΩ o menos. Este divisor, con 5 kΩ a 25 °C y `10 kΩ ∥ 32,6 kΩ = 7,7 kΩ` a 0 °C, cumple. Un NTC de 100 kΩ con Rf de 100 kΩ daría 50 kΩ y no: habría que poner un condensador en la entrada o un amplificador intermedio. Lo verás en *Electrónica digital y microcontroladores*.

```python
def paralelo(a, b):
    return a * b / (a + b)

print(round(paralelo(10e3, 32554)), round(paralelo(10e3, 10e3) / 10e6 * 100, 3))  # => 7650 0.05
```

## Etapa 4: el divisor de la LDR

Cambia el NTC por la LDR. Su resistencia sigue, aproximadamente, una ley de potencias: `R = R10 · (E/10)^(−γ)`, donde `E` es la iluminación en lux y `R10` la resistencia a 10 lux. Con γ = 0,7, cada vez que la luz se multiplica por 10, la resistencia se divide por `10^0,7 ≈ 5`. Entre la penumbra (10 lux) y una mesa bien iluminada (la norma EN 12464-1 pide 500 lux para leer, escribir y trabajar con el ordenador en una oficina; con 1000 lux tienes margen), la resistencia baja unas 25 veces.

Para elegir Rf, el criterio ahora es aprovechar el rango: que la tensión cambie lo más posible entre 10 y 1000 lux. Con `R10` en el centro geométrico de su tolerancia (√(8 · 20) ≈ 12,6 kΩ):

```python
def r_ldr(lux, r10=12.6e3, gamma=0.7):
    return r10 * (lux / 10) ** (-gamma)

def v_ldr(lux, rf=2.2e3, vcc=3.0, **ldr):
    return vcc * rf / (rf + r_ldr(lux, **ldr))

print([round(v_ldr(1000, rf) - v_ldr(10, rf), 2) for rf in (1e3, 2.2e3, 3.3e3, 4.7e3, 10e3)])  # => [1.78, 2.0, 1.98, 1.9, 1.53]
print(round(math.sqrt(r_ldr(10) * r_ldr(1000))))  # => 2514
```

El máximo está cerca de 2,2–3,3 kΩ, y la media geométrica de las resistencias en los extremos, 2,5 kΩ, lo predice otra vez. Elige **2,2 kΩ**. Con la LDR arriba, más luz da más tensión:

```python
print([round(v_ldr(lux), 2) for lux in (10, 100, 1000)])  # => [0.45, 1.4, 2.44]
extremos = {lux: [v_ldr(lux, r10=r10, gamma=g) for r10 in (8e3, 20e3) for g in (0.6, 0.8)]
            for lux in (10, 100, 1000)}
print({lux: (round(min(v), 2), round(max(v), 2)) for lux, v in extremos.items()})  # => {10: (0.3, 0.65), 100: (0.91, 1.9), 1000: (1.91, 2.75)}
print(round(3 * 2.2e3 / (2.2e3 + 1e6) * 1000, 1))  # => 6.6
```

Mide tapándola por completo con el dedo o con cinta negra (menos de 7 mV: al menos 1 MΩ de la hoja de datos), con la luz de la habitación y con la linterna del móvil a distintas distancias. Fíjate en que la LDR **tarda** en responder, sobre todo al pasar de luz a oscuridad: la hoja de datos define la resistencia en oscuridad diez segundos después de apagar la luz.

Puedes estimar los lux al revés, despejando `E` de la ley de potencias, pero con un margen de fabricación de 8 a 20 kΩ y γ entre 0,6 y 0,8 el resultado puede estar fuera por un factor 2 o más. Para eso, la LDR no sirve sin calibrar contra un luxómetro; para encender una luz al anochecer, es perfecta.

<details class="ej" markdown="1">
<summary>Pista: la lectura parpadea con la luz de la habitación</summary>

Muchas lámparas LED y fluorescentes parpadean al doble de la frecuencia de la red (100 Hz) o a la frecuencia de su electrónica, y la LDR, aunque es lenta, puede seguir en parte ese parpadeo. El multímetro, que promedia durante unas décimas de segundo, enseña una lectura que baila en las últimas cifras. Con luz del día o con la linterna del móvil suele desaparecer. Es un ejemplo de algo que verás a fondo con el osciloscopio (capítulo 20).
</details>

## Etapa 5: el autocalentamiento

Un termistor es una resistencia, y la corriente que lo atraviesa lo calienta. La hoja de datos da la **constante de disipación** δ = 7 mW/K: por cada 7 mW que disipe, su temperatura sube un grado por encima del aire. El autocalentamiento es un error **sistemático**: siempre lee de más. Como al calentarse baja su resistencia y cambia su potencia, se calcula iterando:

```python
def autocalentamiento(vcc, rf, t_aire=25, delta=7e-3):
    t = t_aire
    for _ in range(50):
        r = r_ntc(t)
        p = (vcc / (rf + r)) ** 2 * r
        t = t_aire + p / delta
    return round(t - t_aire, 3), round(p * 1000, 2)

print(autocalentamiento(3, 10e3), autocalentamiento(9, 1e3))  # => (0.032, 0.22) (0.991, 6.94)
print(round((vout(25.5, 1e3, 9) - vout(24.5, 1e3, 9)) * 1000, 1))  # => 33.3
```

Con el montaje de la etapa 2 (3 V y 10 kΩ), el NTC disipa 0,22 mW y se calienta 0,03 °C: nada. Para verlo, monta el divisor con la **pila de 9 V** y **Rf = 1 kΩ**: ahora disipa casi 7 mW y se calienta casi un grado. Con esa alimentación y esa Rf, la sensibilidad a 25 °C también es de unos 33 mV por grado, así que deberías ver que Vout **sube unos 30 mV** en el primer minuto tras conectar (con la constante de tiempo térmica de 15 s) y luego se queda quieta. Sopla suavemente o abanica el NTC: la lectura baja, porque el aire en movimiento se lleva el calor mejor y δ aumenta. La δ de la hoja de datos es un valor orientativo para unas condiciones concretas de aire quieto: por eso tu deriva puede ser algo distinta.

La regla práctica es diseñar para que la potencia en el NTC sea mucho menor que δ por el error que aceptes: para menos de 0,1 °C, menos de 0,7 mW.

## Avería

**Avería 1.** Un compañero monta el divisor del termistor, mide con el multímetro en la escala de 20 V y dice que «no hace nada»: lee 0,03 V en el ambiente y, con el NTC entre los dedos, 0,03 o 0,04 V. La pila mide 3,0 V. El NTC suelto mide 11 kΩ con el óhmetro.

**Avería 2.** Otro compañero ha hecho el medidor con una pila de 9 V para «tener más señal». Lo deja sobre la mesa y la temperatura calculada empieza en 25,0 °C y sube durante un minuto hasta unos 26 °C, aunque el termómetro de referencia no se mueve. Al meter el NTC (protegido) en un vaso de agua a temperatura ambiente, la lectura coincide con el termómetro.

<details class="ej" markdown="1">
<summary>Diagnóstico de las dos averías</summary>

**Avería 1.** El sensor está bien (11 kΩ es razonable para unos 23 °C) y la alimentación también. Si Vout es tan pequeña, la resistencia fija es mucho menor que el NTC. Un valor típico de equivocación es leer marrón-negro-marrón (100 Ω) en lugar de marrón-negro-naranja (10 kΩ):

```python
print(round(3 * 100 / (100 + r_ntc(23)), 4), round(3 * 100 / (100 + r_ntc(32)), 4))  # => 0.0272 0.0402
```

Con 100 Ω, Vout pasa de 27 a 40 mV al calentar el NTC de 23 a 32 °C: cambia, pero en la escala de 20 V (resolución de 10 mV) apenas se nota. Es el barrido de la etapa 2: una Rf cien veces menor que el NTC da una sensibilidad diminuta. Comprueba el valor de Rf con el óhmetro (fuera del circuito) y cámbiala por la de 10 kΩ. La otra causa clásica de «no cambia» es un sensor suelto o en una fila equivocada de la placa: entonces Vout sería 0 V exactos (Rf lleva la salida a masa sin nada arriba) y el NTC no mostraría nada aunque lo calientes.

**Avería 2.** Lo que sube no es el aire, es el propio termistor: es el **autocalentamiento** de la etapa 5. La pista decisiva es el agua: el agua se lleva el calor muchísimo mejor que el aire (δ mucho mayor), así que en el agua el autocalentamiento desaparece y la lectura coincide. La subida durante un minuto encaja con la constante de tiempo térmica del NTC. Con 9 V y una Rf baja, el NTC disipa varios milivatios. Solución: alimentar con 3 V (o menos) y Rf = R_NTC, y no confundir «más tensión» con «más señal»: lo que importa es la sensibilidad en mV/K y la potencia en el sensor.
</details>

## Para ir más allá

- **Calibra con dos puntos.** Mete el NTC protegido en el vaso con agua y mucho hielo picado, removiendo (una mezcla de hielo y agua está a 0 °C), y apunta su resistencia calculada `R1`. Luego, en el aire, junto al termómetro de referencia, `R2` a la temperatura `T2`. Con dos puntos se pueden despejar los dos parámetros de la ecuación beta: `B = ln(R1/R2) / (1/T1 − 1/T2)` y `R25 = R1 · exp(−B·(1/T1 − 1/T25))`. Usa tus B y R25 en `leer` en lugar de los de la hoja de datos: quitarás casi todo el error de tolerancia. La función está en la solución.
- **Un detector de oscuridad**: con un transistor (capítulo 26), el divisor de la LDR puede encender un LED cuando baja la luz.
- **Llévalo a un microcontrolador**: en *Electrónica digital y microcontroladores* leerás los dos divisores con el ADC, haciendo exactamente la cuenta ratiométrica de la etapa 2.

## Solución

<details class="ej" markdown="1">
<summary>Cálculos de la calibración, la simulación de la LDR y el porqué de cada valor</summary>

**La calibración con dos puntos.** Supón que en el agua con hielo, con 3,00 V de pilas y una Rf que mide 9,98 kΩ, lees 0,689 V, y en el aire a 22,0 °C, 1,388 V. (Son números de ejemplo: un NTC con R25 algo por encima de lo nominal.)

```python
def calibrar(r1, t1, r2, t2):
    b = math.log(r1 / r2) / (1 / (t1 + T0) - 1 / (t2 + T0))
    r25 = r1 * math.exp(-b * (1 / (t1 + T0) - 1 / (25 + T0)))
    return r25, b

rf_real = 9.98e3
r_hielo = rf_real * (3.00 / 0.689 - 1)
r_aire = rf_real * (3.00 / 1.388 - 1)
r25, b = calibrar(r_hielo, 0, r_aire, 22.0)
print(round(r_hielo), round(r_aire), round(r25), round(b))  # => 33474 11591 10152 3887
print(round(leer(3.00, 1.388, rf_real), 2), round(leer(3.00, 1.388, rf_real, r25=r25, b=b), 2))  # => 21.74 22.0
```

Con los datos nominales, la lectura en el aire sale 21,74 °C; con los calibrados, 22,0 °C, que es lo que marcaba la referencia. La B calibrada (3887 K) es menor que la de la hoja de datos porque se ha ajustado entre 0 y 22 °C, no entre 25 y 85: absorbe a la vez la tolerancia del componente y la imperfección de la ecuación beta en ese rango. Por eso conviene calibrar en los extremos del rango que vas a usar. La exactitud final no puede ser mejor que la del termómetro de referencia.

**La LDR en ngspice**, a 100 lux nominales (`r_ldr(100)`, 2,51 kΩ) y en oscuridad (1 MΩ), con el multímetro conectado:

```python
print(round(r_ldr(100)))  # => 2514
```

```spice
divisor de la LDR con Rf = 2,2k
V1 vcc 0 3
Rldr vcc out 2514
Rf out 0 2.2k
Rm out 0 10meg
.control
op
print v(out)  $ => 1,400 V
alter Rldr 1meg
op
print v(out)  $ => 6,58 mV
.endc
.end
```

**Por qué cada valor de la tabla.** Las tensiones del NTC salen de la tabla de resistencias de Vishay con Rf = 10 kΩ y 3 V; los márgenes, de combinar los extremos de R25 (±5 %), de la tolerancia de B convertida en resistencia (±0,92 % a 0 °C, ±0,48 % a 40 °C, de la misma tabla) y de Rf (±1 %), y no incluyen el error del multímetro (unos milivoltios con una precisión típica de ±(0,5 % + 2 dígitos) en la escala de 2 V, capítulo 5) ni lo lejos que estés de la temperatura de la tabla. El error de la ecuación beta a 0 °C es la diferencia entre la tabla y la fórmula. Los valores de la LDR salen de la ley de potencias con los datos de la hoja del GL5528 y su margen, de combinar R10 entre 8 y 20 kΩ con γ entre 0,6 y 0,8 (la hoja da 0,7 ± 0,1), así que asumen que tu iluminación es exactamente la indicada: en la práctica, la incertidumbre de los lux reales de tu habitación es mayor que la del componente. El autocalentamiento usa la δ de la hoja de datos, que el fabricante da solo como información, y la iteración de la etapa 5. El error del voltímetro es la simulación de la etapa 3.
</details>
