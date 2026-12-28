# Transformadores especiales

Hasta aquí, el transformador servía para cambiar de tensión una potencia y, de paso, aislar. Con la misma física se hacen aparatos que buscan otra cosa. El **autotransformador** renuncia al aislamiento para ahorrar cobre y hierro. Los **transformadores de medida** no transportan potencia: el de intensidad trabaja en cortocircuito permanente para que un amperímetro de 5 A mida 2.000 A, y el de tensión, casi en vacío, para que un voltímetro de 110 V mida 20 kV. Y los transformadores de **alta frecuencia** de las fuentes conmutadas son tan pequeños porque la ecuación de Faraday del capítulo 6 deja cambiar frecuencia por hierro.

Cada uno lleva su peligro propio, y conviene conocerlo antes que su uso: el autotransformador no aísla, el transformador de intensidad no se deja nunca con el secundario abierto y el de tensión no se cortocircuita. La práctica mide una corriente con un transformador de intensidad real, de los de núcleo partido que se usan para monitorizar el consumo de una casa, a corriente baja y desde el generador de funciones.

## El autotransformador

Un transformador de 230 V a 200 V cambia la tensión solo un 13 %. Con dos devanados separados, los dos tienen que estar dimensionados para toda la potencia. Pero si el devanado de 200 V es **parte** del de 230 V (una toma intermedia de un único devanado), por el tramo común circula solo la **diferencia** entre la corriente de entrada y la de salida, y el tramo de 30 V que queda por encima lleva la corriente de entrada. Eso es un **autotransformador**.

![Esquema eléctrico de un autotransformador reductor. Un único devanado tiene N1 espiras entre sus extremos; la entrada, V1 con la corriente I1, se conecta a todo el devanado, y la salida, V2 con la corriente I2 hacia la carga, sale de una toma intermedia a N2 espiras del extremo común. Por el tramo de arriba, el devanado serie de N1 − N2 espiras, circula I1. Por el tramo común, de N2 espiras, circula la diferencia I2 − I1, hacia arriba: es la parte de la corriente de vuelta de la carga que no regresa a la entrada. El extremo común une la entrada y la salida: no hay aislamiento.](figures/09-autotransformer.svg "Autotransformador: un solo devanado con una toma; el tramo común solo lleva la diferencia de corrientes")

La potencia que pasa de la entrada a la salida, la **potencia de paso**, es V2·I2. Pero el núcleo y los devanados solo «ven» la potencia que se transforma de verdad por inducción, la **potencia propia**: la del devanado serie, (V1 − V2)·I1. Con la relación a = V1/V2:

S_propia = S_paso · (1 − 1/a)

```python
import math, cmath

def potencia_propia(S_paso, V1, V2):
    """Potencia que de verdad pasa por el núcleo de un autotransformador."""
    return S_paso * (1 - V2 / V1)

print(round(potencia_propia(1000, 230, 200)))  # => 130
print(round(potencia_propia(500e6, 400e3, 220e3) / 1e6))  # => 225
print(round(potencia_propia(1000, 230, 23)))  # => 900
```

Para pasar 1 kVA de 230 a 200 V basta un núcleo de 130 VA: unas ocho veces más pequeño que un transformador de dos devanados. Por eso la red de transporte une sus niveles de 400 kV y 220 kV con autotransformadores: uno de 500 MVA se construye con el tamaño de uno de 225 MVA. La ventaja desaparece cuando la relación es grande: de 230 a 23 V, el ahorro es solo del 10 %.

El precio es doble:

- **No hay aislamiento.** La entrada y la salida comparten el extremo común y, por la toma, están unidas eléctricamente. Si el tramo común se abre (un hilo roto), la salida recibe la tensión de entrada entera a través del devanado serie.
- **La impedancia de cortocircuito es menor**, en la misma proporción (1 − 1/a), porque la dispersión solo la pone el devanado serie. Un autotransformador con una relación cercana a 1 deja pasar corrientes de cortocircuito mucho mayores que un transformador de la misma potencia de paso.

```python
def zcc_auto(uk_propia, V1, V2):
    """Tensión de cortocircuito referida a la potencia de paso."""
    return uk_propia * (1 - V2 / V1)

print(round(zcc_auto(0.10, 400e3, 220e3), 3))  # => 0.045
```

Un 10 % referido a su potencia propia se queda en un 4,5 % referido a la potencia de paso, y la corriente de cortocircuito es más del doble que la de un transformador de dos devanados del 10 %.

El autotransformador que más verás es el **variable** (con un contacto de carbón que recorre las espiras de un toroide), que en los laboratorios se usa para subir despacio la tensión de red de un aparato en reparación. Por lo dicho arriba, su salida **no está aislada de la red**: un variac a 20 V no es una fuente de 20 V segura. Uno de sus bornes está unido directamente a la fase o al neutro, según cómo se enchufe. Si alguna vez lo usas en un taller, va siempre detrás de un transformador de aislamiento, y no es material de este libro.

## Transformadores de intensidad

Un cuadro de distribución con una salida de 2.000 A necesita medir esa corriente: para la factura, para las protecciones que disparan si sube demasiado y para saber qué pasa. No se puede pasar un cable de 2.000 A por un amperímetro. Un **transformador de intensidad** (TI) es un transformador cuyo primario es el propio conductor de la línea, que atraviesa un núcleo toroidal (una sola espira, N1 = 1), y cuyo secundario tiene muchas espiras: con 400, por el secundario circulan 2.000/400 = 5 A, que ya se pueden llevar al equipo de medida. Los valores normalizados de secundario son 5 A y 1 A.

![Esquema de un transformador de intensidad. El conductor de la línea, por el que circula la corriente primaria I1, atraviesa el centro de un núcleo toroidal visto de frente (el conductor se dibuja como un círculo con un punto: la corriente sale del papel): es una espira primaria. Alrededor del núcleo está el devanado secundario de N2 espiras, cerrado sobre una carga de muy baja impedancia, la carga o burden Zb, que es la entrada del amperímetro o del relé de protección. Por el secundario circula I2 = I1/N2, menos la pequeña corriente magnetizante. Un recuadro avisa: nunca con el secundario abierto.](figures/09-current-transformer.svg "Transformador de intensidad: el conductor es el primario de una espira y el secundario trabaja casi en cortocircuito")

La diferencia con un transformador de potencia está en **qué se impone**. En el de potencia, la red impone la tensión del primario, y la tensión fija el flujo (capítulo 6). En el TI, la línea impone la **corriente** del primario, haya lo que haya en el secundario. El secundario está casi en cortocircuito (un amperímetro tiene una impedancia de décimas de ohmio), así que sus amperios-vuelta compensan casi exactamente los del primario, el flujo neto es pequeño y la tensión del secundario también: justo la que hace falta para empujar la corriente por la carga, que en estos aparatos se llama **burden**.

### El error del transformador de intensidad

La pequeña diferencia entre los amperios-vuelta del primario y los del secundario es la corriente magnetizante, y es el error del TI: lo que se queda magnetizando el núcleo no llega al amperímetro. Cuanto mayor es la carga del secundario, más tensión necesita, más flujo, más corriente magnetizante y más error. Con el circuito equivalente referido al secundario, el TI es una fuente de corriente I1/N2 con la rama magnetizante en paralelo y la carga más la resistencia del devanado en serie:

```python
def error_ti(I1, N2, Rs, Zb, Xm):
    """Error de relación y de fase de un TI con rama magnetizante Xm (referida al secundario)."""
    I_ideal = I1 / N2
    Zm = 1j * Xm
    Zrama = Rs + Zb
    I2 = I_ideal * Zm / (Zm + Zrama)          # divisor de corriente
    return (abs(I2) / I_ideal - 1) * 100, math.degrees(cmath.phase(I2)) * 60

# TI de 100/5 A con rama magnetizante de 40 Ω vista desde el secundario (hipótesis del ejemplo).
errores = [round(error_ti(100, 20, 0.1, b, 40)[0], 2) for b in (0.2, 1.0, 4.0)]
print(errores)  # => [-0.0, -0.04, -0.52]
```

Con 0,2 Ω de carga, el error es inapreciable; con 4 Ω, el TI ya marca un 0,52 % menos y la corriente se adelanta. Las normas de los transformadores de medida (la serie IEC 61869) definen **clases de precisión**: para medida, 0,2, 0,5 o 1 (el error máximo en tanto por ciento a la corriente nominal, con la carga nominal), y para protección, clases como 5P o 10P, que lo que garantizan es que el error no pase del 5 % o el 10 % hasta varias veces la corriente nominal, cuando hay un cortocircuito y es cuando más importa que el relé vea bien la corriente. Un TI de medida se satura a propósito poco por encima de la nominal (así protege al contador de los cortocircuitos); uno de protección, no.

### Nunca con el secundario abierto

Ahora quita la carga: secundario abierto. La corriente del primario sigue siendo la de la línea (la impone ella), pero ya no hay amperios-vuelta del secundario que la compensen. **Toda** la corriente primaria se convierte en corriente magnetizante: el núcleo se satura en cada semiciclo, y en los cruces por cero, cuando el flujo salta de saturación positiva a negativa en un instante, la tensión inducida en las N2 espiras del secundario, N2·dΦ/dt, son picos de miles de voltios.

Un orden de magnitud con un TI de 100/5 A hipotético (secciones y materiales típicos, no de un catálogo): núcleo de 5 cm² y 1,5 T de saturación, y una fuerza magnetomotriz de saturación de 1 A·vuelta. El flujo pasa de −Bsat a +Bsat mientras la corriente primaria cruza la franja de ±1 A alrededor de cero:

```python
I1_pico = 100 * math.sqrt(2)
w = 2 * math.pi * 50
dt = 2 * 1.0 / (I1_pico * w)                 # tiempo en cruzar ±1 A
v_pico = 20 * 5e-4 * 2 * 1.5 / dt             # N2·A·ΔB/Δt
print(round(dt * 1e6), round(v_pico))  # => 45 666
```

Unos 670 V de pico en un TI de solo 20 espiras y 100 A; en uno de 2.000/5 A, con 400 espiras, sería veinte veces más. Esos picos perforan el aislamiento del secundario y son mortales para quien esté tocando los bornes. Por eso las borneras de los TI tienen **puentes cortocircuitadores**: antes de desconectar un amperímetro o un relé, se cortocircuita el secundario del TI. Los TI de núcleo partido para monitorizar el consumo, como el de la práctica, suelen llevar un supresor de tensión dentro que limita esos picos; los de una celda de media tensión no lo llevan.

## Transformadores de tensión

El **transformador de tensión** (TT) es el caso opuesto: un transformador normal, de precisión, que baja la media o alta tensión a un valor normalizado de **100 o 110 V** (entre fases, o 110/√3 entre fase y tierra) para voltímetros, contadores y relés. Como su carga son entradas de alta impedancia, trabaja casi **en vacío**, y su error viene de la caída en sus devanados con esa poca corriente. Su peligro es el contrario al del TI: un **cortocircuito** en el secundario es un cortocircuito de un transformador de tensión, con la corriente limitada solo por su impedancia. Por eso los secundarios de los TT llevan fusibles o interruptores automáticos y los de los TI no llevan nunca (un fusible fundido en un TI es un secundario abierto).

```python
relacion_TT = (20e3 / math.sqrt(3)) / (110 / math.sqrt(3))
print(round(relacion_TT, 2), round(63.2 * relacion_TT / 1000, 2))  # => 181.82 11.49
```

Un TT de 20.000/√3 : 110/√3 V tiene una relación de 181,8: si el voltímetro de su secundario marca 63,2 V, la tensión de fase en media es de 11,49 kV, la que corresponde a 19,9 kV entre fases. En tensiones muy altas (220 y 400 kV), los TT inductivos se hacen enormes, y se usan **transformadores de tensión capacitivos**: un divisor de condensadores baja la tensión a unas decenas de kilovoltios y un transformador inductivo pequeño hace el resto.

## Transformadores de alta frecuencia

El capítulo 15 de *Electrónica de potencia* explicaba por qué un cargador moderno es tan pequeño: el transformador trabaja a cientos de kilohercios. La razón está en la ecuación del capítulo 6, V = 4,44·f·N·B·A. Para una tensión dada, el producto N·B·A baja en proporción a la frecuencia. Con una onda cuadrada, como la de un convertidor, el factor 4,44 de la senoide pasa a ser 4 (el flujo sube y baja en rampas):

```python
def area_necesaria(V, f, N, B, forma=4.44):
    """Sección de núcleo (cm²) para V eficaces a f con N espiras y B de pico."""
    return V / (forma * f * N * B) * 1e4

print(round(area_necesaria(230, 50, 3065, 1.3), 2))  # => 2.6
print(round(area_necesaria(230, 100e3, 3065, 1.3), 5))  # => 0.0013
print(round(area_necesaria(230, 50, 100, 1.3), 1), round(area_necesaria(230, 100e3, 100, 0.15), 2))  # => 79.7 0.35
```

La primera línea es el transformador de referencia: 2,6 cm² a 50 Hz. A 100 kHz, con las mismas espiras y la misma inducción, bastaría una sección dos mil veces menor. No se aprovecha tanto, por dos razones:

- **Las pérdidas en el hierro crecen con la frecuencia.** Con la ley de Steinmetz del capítulo 2, P = k·f^α·B^β, la chapa de silicio sería un horno a 100 kHz. Los núcleos de alta frecuencia son de **ferrita**, un cerámico magnético de resistividad altísima (sin corrientes de Foucault apreciables), que satura hacia 0,3–0,4 T, y se usan a 0,1–0,2 T de pico para que las pérdidas no se coman el rendimiento.
- **Las espiras.** Pocas espiras ahorran cobre y pérdidas, y la frecuencia lo permite. La última línea compara un devanado de 230 V con solo 100 espiras: con chapa a 50 Hz necesitaría casi 80 cm² de sección (un núcleo de un transformador de cientos de vatios), y con ferrita a 0,15 T y 100 kHz, 0,35 cm², un núcleo de un par de centímetros de lado.

La alta frecuencia trae su propio problema en el cobre: el **efecto pelicular**. La corriente alterna se concentra cerca de la superficie del conductor, en una profundidad que baja con la raíz de la frecuencia:

```python
def profundidad_pelicular(f, rho=1.72e-8, mu0=4e-7 * math.pi):
    """Profundidad pelicular del cobre en mm."""
    return math.sqrt(rho / (math.pi * f * mu0)) * 1000

print(round(profundidad_pelicular(50), 1), round(profundidad_pelicular(100e3), 3))  # => 9.3 0.209
```

A 50 Hz, 9,3 mm: un hilo de un milímetro conduce por toda su sección y el efecto solo importa en las pletinas gruesas de los transformadores grandes. A 100 kHz, 0,21 mm: un hilo de 1 mm de diámetro desperdicia el centro. Por eso los transformadores de alta frecuencia usan **hilo de Litz** (muchos hilos finos aislados y trenzados) o lámina de cobre, y cuidan la disposición de los devanados para reducir el **efecto de proximidad** (las corrientes de una capa empujan a las de la capa vecina hacia un lado del conductor).

![Gráfica en escala logarítmica de la sección de núcleo necesaria para 230 V eficaces con 100 espiras, frente a la frecuencia, de 50 Hz a 1 MHz. Una línea, para chapa de silicio a 1,3 T, solo tiene sentido hasta unos pocos kilohercios; otra, para ferrita a 0,15 T, empieza en 10 kHz. Las dos bajan una década por cada década de frecuencia: a 50 Hz hacen falta unos 80 cm² con chapa, y a 100 kHz con ferrita unos 0,35 cm². Una franja marca la zona de 50 kHz a 500 kHz como la de las fuentes conmutadas.](figures/09-core-area-frequency.svg "La sección de núcleo baja en proporción a la frecuencia; la ferrita permite subir la frecuencia, a cambio de trabajar con menos inducción")

Por encima de unos cientos de kilohercios, las pérdidas de la ferrita y del cobre crecen tanto que ya no compensa subir más; los convertidores con transistores de nitruro de galio (GaN) llegan al megahercio con núcleos planos impresos en la propia placa. Y el aislamiento entre devanados (hilo triple aislado, distancias) no se encoge con la frecuencia: es lo que fija el tamaño mínimo de un cargador de red, como explicaba el capítulo 27 de *Electrónica de potencia*.

## Transformadores de aislamiento y de seguridad

Un **transformador de aislamiento** tiene relación 1:1 (230 V a 230 V) y sirve para lo que dice: el secundario no tiene referencia a tierra, así que tocar uno de sus bornes no cierra circuito (capítulo 24 de *Circuitos*). Se usa en talleres de reparación de equipos de red y en quirófanos. Un **transformador de seguridad**, como el de referencia de este libro, es además de muy baja tensión, y se construye según una norma de producto (la EN 61558-2-6 para los transformadores de seguridad para uso general) que exige un aislamiento doble o reforzado entre primario y secundario, ensayado en fábrica, y un comportamiento seguro si se sobrecarga o se cortocircuita: los **inherentemente resistentes al cortocircuito** limitan la corriente con su propia impedancia (los transformadores pequeños de tanta resistencia del capítulo 6 son así), y los no resistentes llevan una protección térmica o un fusible.

## En la mesa

La práctica mide una corriente pequeña con un transformador de intensidad de núcleo partido real, el **YHDC SCT-013-000**, muy usado en proyectos de monitorización del consumo doméstico: está marcado como 100 A : 50 mA (2.000 espiras), da corriente (no lleva resistencia de carga dentro) y lleva un supresor de tensiones. Según el informe de pruebas de OpenEnergyMonitor, su error de relación está dentro del ±3 % entre 10 A y 120 A, con 22 Ω de carga; a corrientes mucho menores, como las de esta práctica, no hay especificación, y el ruido pesa más.

Necesitas el TI, el generador de funciones, una resistencia de 22 Ω de ¼ W para el primario, una de 100 Ω y 1 % como carga del secundario, unos dos metros de hilo de conexión y el osciloscopio.

1. Da 20 vueltas con el hilo a través del núcleo del TI: un primario de 20 espiras.
2. Generador en senoide de 50 Hz y amplitud máxima, en serie con la resistencia de 22 Ω y el primario de 20 espiras. Canal 1 en la resistencia de 22 Ω: da la corriente primaria.
3. Secundario del TI cerrado sobre la resistencia de 100 Ω. Canal 2 en ella.
4. Compara: la corriente del secundario debe ser la primaria por 20 y entre 2.000.

```python
V_gen, R_gen, R_prim = 7.07, 50, 22
I_prim = V_gen / (R_gen + R_prim)             # despreciando el hilo y lo que refleja el TI
N_prim, N_ti = 20, 2000
I_sec = I_prim * N_prim / N_ti
print(round(I_prim * 1000, 1), round(I_prim * N_prim, 2))  # => 98.2 1.96
print(round(I_sec * 1000, 3), round(I_sec * 100 * 1000, 1))  # => 0.982 98.2
```

Unos 98 mA en el primario, que con 20 vueltas son 1,96 A·vuelta, el 2 % de la nominal del TI: en el secundario, 0,98 mA, y 98 mV eficaces en la resistencia de 100 Ω. A esta corriente tan baja, espera un error de unos pocos por ciento y la corriente secundaria algo adelantada (el informe de OpenEnergyMonitor mide casi 8° con 120 Ω de carga). Cambia la carga a 22 Ω y luego a 1 kΩ y observa el error: crece con la carga, como en el cálculo de arriba.

Con 1,96 A·vuelta y el secundario abierto no pasa nada (es lo que daría cualquier amperímetro desenchufado del TI a esa corriente), pero haz el gesto correcto: para cambiar la carga del secundario, **quita antes el primario** o apaga el generador.

## Avería

Un compañero ha montado un monitor de consumo con un SCT-013-000 conectado a una entrada analógica de un microcontrolador a través de una resistencia de 22 Ω, como en la práctica. Funciona, pero lee siempre un 3 % menos que un analizador de referencia con cargas resistivas, y con un motor lee más o menos según el día. Revisas el firmware y la resistencia es de 220 Ω, no de 22 Ω: alguien la cambió para tener más señal.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con 220 Ω, la tensión del secundario es diez veces mayor, el flujo del núcleo también, y con él la corriente magnetizante: el error de relación crece y la corriente secundaria se adelanta varios grados. El informe de OpenEnergyMonitor mide un error de fase de casi 8° con 120 Ω y más con 220 Ω, frente a unos 4° con 22 Ω. Con una carga resistiva, el error de fase casi no afecta a la potencia (cos de unos grados es casi 1), y lo que se ve es el error de relación. Con un motor, con un factor de potencia de 0,8 o menos, unos grados de desfase cambian mucho la potencia activa calculada:

```python
def error_potencia(fp, desfase_grados):
    """Error relativo de la potencia activa por un desfase del TI (en %)."""
    fi = math.acos(fp)
    return (math.cos(fi - math.radians(desfase_grados)) / fp - 1) * 100

print(round(error_potencia(1.0, 8), 2), round(error_potencia(0.8, 8), 2))  # => -0.97 9.46
```

Con 8° de desfase, la potencia de una carga resistiva sale un 1 % baja, pero la de un motor con cos φ = 0,8 sale un 9 % alta, y varía con la carga del motor (que cambia su factor de potencia). La solución es volver a la carga de 22 Ω que recomienda el informe y conseguir más señal con ganancia en el amplificador o con el rango del ADC, no con más burden. Y si el firmware corrige el desfase del TI (como hacen las bibliotecas de monitorización con una calibración de fase), hay que calibrarlo con la carga que de verdad lleva el montaje.
</details>

## Resumen

- El **autotransformador** es un solo devanado con una toma: la potencia propia es S·(1 − 1/a), mucho menor que la de paso si la relación es cercana a 1. Su uk referida a la potencia de paso baja en la misma proporción. **No aísla**: un variac no es una fuente segura.
- El **transformador de intensidad** tiene la corriente primaria impuesta y trabaja casi en cortocircuito. Su error es la corriente magnetizante, que crece con la carga (burden). Clases 0,2–1 para medida, 5P y 10P para protección.
- **Nunca se abre el secundario de un TI con corriente**: toda la corriente primaria magnetiza, el núcleo satura y aparecen picos de cientos o miles de voltios. Se cortocircuita antes de desconectar.
- El **transformador de tensión** trabaja casi en vacío y da 100 o 110 V; su peligro es el cortocircuito del secundario, que lleva fusible (el del TI, nunca).
- A alta frecuencia, la sección de núcleo baja en proporción a f: ferrita a 0,1–0,2 T, hilo de Litz contra el efecto pelicular (0,21 mm en cobre a 100 kHz).
- Los transformadores de aislamiento y de seguridad (EN 61558-2-6) separan el secundario de la red con aislamiento doble o reforzado y se comportan de forma segura al cortocircuitarlos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un autotransformador eleva de 230 V a 250 V para compensar la caída de una línea larga, con 5 kVA de paso. ¿Qué potencia propia tiene? ¿Qué corriente lleva cada tramo del devanado?</summary>

Es un elevador: la entrada va a la toma y la salida a todo el devanado, así que la relación es a = 250/230 y la potencia propia es la del tramo serie, 20 V por la corriente de salida:

```python
S, V_ent, V_sal = 5000, 230, 250
I_sal, I_ent = S / V_sal, S / V_ent
print(round(S * (1 - V_ent / V_sal)), round(I_sal, 2), round(I_ent - I_sal, 2))  # => 400 20.0 1.74
```

400 VA de potencia propia, un transformador de tamaño modesto para mover 5 kVA. El tramo serie (20 V) lleva la corriente de salida, 20 A; el tramo común (230 V), solo la diferencia entre la de entrada y la de salida, 1,74 A, y por eso puede ser de hilo fino.
</details>

<details class="ej" markdown="1">
<summary>2. Con el modelo del error de un TI de este capítulo (100/5 A, Rs = 0,1 Ω, Xm = 40 Ω), ¿qué carga máxima admite para no pasar de un 0,5 % de error de relación?</summary>

Se prueba con cargas crecientes hasta que el error supera el 0,5 %:

```python
carga = 0.0
while error_ti(100, 20, 0.1, carga, 40)[0] > -0.5:
    carga += 0.01
print(round(carga, 2))  # => 3.92
```

Unos 3,9 Ω. Para un secundario de 5 A son casi 100 VA de carga (I²·Z), muchísimo: el TI del ejemplo es generoso. En la práctica, la carga incluye los cables entre el TI y el equipo, y con cables largos y un secundario de 5 A, su resistencia pesa; es una razón para elegir secundarios de 1 A cuando el equipo está lejos (veinticinco veces menos potencia en los mismos cables).
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: en un diseño de un cargador de patinete generado por IA, el transformador del convertidor aislado (100 kHz, ferrita) tiene el primario hecho con un solo hilo de cobre esmaltado de 1,2 mm de diámetro. ¿Qué le dirías al revisarlo?</summary>

A 100 kHz, la corriente solo usa una corona de unos 0,21 mm de espesor, como has visto en este capítulo. La resistencia en alterna del hilo es la de esa corona, no la de toda la sección:

```python
d, delta = 1.2, profundidad_pelicular(100e3)
seccion_total = math.pi * (d / 2) ** 2
seccion_util = math.pi * ((d / 2) ** 2 - (d / 2 - delta) ** 2)
print(round(seccion_total / seccion_util, 2))  # => 1.74
```

La resistencia en alterna es unas 1,7 veces la de continua (y más, si hay varias capas, por el efecto de proximidad). Las pérdidas en el cobre del primario serían casi el doble de lo que dice un cálculo en continua. La recomendación: hilo de Litz o varios hilos finos en paralelo (de diámetro del orden del doble de la profundidad pelicular, unos 0,4 mm), y revisar si el diseño calculó las pérdidas en el cobre con la resistencia en continua, que es el error típico. Y comprobar el hilo triple aislado del secundario y las distancias, que en un cargador de red son lo que manda.
</details>
