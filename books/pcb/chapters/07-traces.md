# Pistas

En el esquema, una línea entre dos componentes es un cable perfecto: cero ohmios, cero voltios de caída, cero grados de más. En la placa, esa línea se convierte en una tira de cobre de unas decenas de micras de grueso, y el cobre tiene resistencia. Por la pista que alimenta un motor que arranca con casi 3 A cae tensión, la pista se calienta y, al calentarse, su resistencia sube. Por la pista de masa que comparten la potencia y la medida de un sensor aparece una tensión que el ADC toma por señal. Nada de eso sale en el esquema, y todo sale en la placa.

Este capítulo trata la pista como lo que es: **un componente más**, con su resistencia, su caída de tensión y su calentamiento. Calcularás la resistencia de cualquier pista contando cuadrados, verás por qué una medida de corriente necesita una conexión Kelvin, elegirás anchos con la fórmula de IPC-2221 y entenderás qué cambió con IPC-2152, la norma que la sustituye. Las corrientes de ejemplo son las de los libros anteriores: el LED de 20 mA, la fuente regulada de 1 A (capítulo 6 de *Electrónica de potencia*), el buck de referencia y los 2,77 A de arranque del motor de referencia (capítulo 9 de ese libro). La pista como bobina y el camino de vuelta de la corriente se quedan para los capítulos 8 y 9.

## Una pista es una resistencia

Una pista es un prisma de cobre de longitud `L`, ancho `w` y grueso `t`, y su resistencia es la de cualquier conductor (capítulo 3 de *Circuitos*): `R = ρ·L/(w·t)`. El libro usa para el cobre una resistividad de 1,72·10⁻⁸ Ω·m a 20 °C (la del cobre recocido del patrón internacional), y un grueso de 35 µm en las capas exteriores:

```python
RHO = 1.72e-8      # Ω·m, cobre a 20 °C
ALFA = 0.00393     # 1/°C, coeficiente de temperatura del cobre

def r_pista(largo, ancho, grueso=35e-6, temp=20.0):
    """Resistencia de una pista recta (todo en metros) a la temperatura dada."""
    return RHO * (1 + ALFA * (temp - 20)) * largo / (ancho * grueso)

print(round(r_pista(50e-3, 0.25e-3) * 1000, 1), "mΩ")  # => 98.3 mΩ
print(round(r_pista(50e-3, 2e-3) * 1000, 2), "mΩ")  # => 12.29 mΩ
```

Una pista fina de señal, de 0,25 mm y 5 cm, tiene casi una décima de ohmio; una de 2 mm, ocho veces menos. Para una señal digital que lleva microamperios, 98 mΩ no son nada. Para una alimentación que lleva un amperio, son 98 mV perdidos y 98 mW de calor repartidos por la pista.

### Contar cuadrados

Hay una forma de pensar la resistencia de una pista que no necesita calculadora. Fíjate en que `L/w` no tiene unidades: es el número de **cuadrados** de lado `w` que caben a lo largo de la pista. Y un cuadrado de cobre tiene la misma resistencia sea del tamaño que sea, porque si lo haces el doble de largo también lo haces el doble de ancho. Esa resistencia de un cuadrado es la **resistencia de lámina**, `ρ/t`, en ohmios por cuadrado (Ω/□):

```python
def r_cuadro(grueso):
    return RHO / grueso

print(round(r_cuadro(35e-6) * 1000, 3), "mΩ/□")    # => 0.491 mΩ/□
print(round(r_cuadro(17.5e-6) * 1000, 3), "mΩ/□")  # => 0.983 mΩ/□
print(50e-3 / 0.25e-3, "cuadrados")  # => 200.0 cuadrados
```

Medio miliohmio por cuadrado en el cobre de 35 µm, uno en el de 17,5 µm de las capas interiores del apilado de referencia (capítulo 8). La pista de 0,25 mm por 5 cm son 200 cuadrados en fila: 200 · 0,49 mΩ ≈ 98 mΩ, el mismo número de antes, sin divisiones. Con esta idea se estiman de cabeza pistas con codos (cada esquina de 90° cuenta como algo más de medio cuadrado, porque la corriente recorta por dentro) y zonas de cobre irregulares.

![Dos vistas de una pista. Arriba, la vista en planta: una pista de ancho w y largo L dividida en cuadrados de lado w, numerados 1, 2, 3 y así hasta n, con la corriente I entrando por la izquierda; una nota dice que cada cuadrado vale ρ/t, unos 0,49 mΩ con cobre de 35 µm, y que la pista entera vale n veces eso. Abajo, el corte de la pista: un rectángulo de cobre de ancho w y grueso t, apoyado sobre el FR-4, con el grueso de 35 µm acotado.](figures/07-trace-squares.svg "La resistencia de una pista es su número de cuadrados por la resistencia de un cuadrado, ρ/t")

## La onza de cobre

Los fabricantes no dan el grueso del cobre en micras, sino en **onzas**: una onza es el cobre que pesa una onza (28,35 g) repartido en un pie cuadrado (929 cm²). Con la densidad del cobre, 8,96 g/cm³:

```python
ONZA, PIE2, DENSIDAD = 28.349523, 929.0304, 8.96   # g, cm², g/cm³
grueso_um = ONZA / (PIE2 * DENSIDAD) * 1e4
print(round(grueso_um, 1), "µm")  # => 34.1 µm
```

Unas 34 µm, que todo el mundo redondea a 35. Media onza son 17,5 µm y dos onzas, 70. Hay dos matices que importan al calcular:

- En las capas **exteriores**, el fabricante parte de una lámina más fina o de la nominal y añade cobre al metalizar los taladros (capítulo 8), así que el grueso final no es exactamente el de partida. Lo que cuenta es el grueso **acabado** que publica el fabricante para su proceso.
- El grueso tiene tolerancia, y el ancho también: el grabado se come algo de los bordes y una pista de 0,25 mm en el diseño sale algo más estrecha y con sección de trapecio. Para potencia, deja margen; para medir corriente con una pista (se hace, como «shunt» gratuito), calibra.

## La caída de tensión

La resistencia de la pista está en serie con la carga, y su caída se resta de la tensión que llega. En la fuente regulada de 5 V y 1 A, con el regulador a 3 cm del conector de salida por una pista de 0,5 mm, ida y vuelta:

```python
def caida(corriente, largo, ancho, grueso=35e-6, temp=20.0):
    return corriente * r_pista(largo, ancho, grueso, temp)

ida_y_vuelta = 2 * 30e-3
print(round(caida(1.0, ida_y_vuelta, 0.5e-3) * 1000), "mV")  # => 59 mV
print(round(caida(1.0, ida_y_vuelta, 2.0e-3) * 1000), "mV")  # => 15 mV
```

Casi 60 mV: más de un 1 % de los 5 V, solo en 3 cm de pista. Con 2 mm de ancho queda en 15 mV. La vuelta cuenta igual que la ida, y en una placa de dos caras con un plano de masa la vuelta tiene mucha menos resistencia (son miles de cuadrados en paralelo), así que casi toda la caída queda en la pista de ida.

En una alimentación, la caída importa por el margen: el regulador da su tensión con una tolerancia, el chip admite un intervalo de alimentación (en el ATmega328P, más estrecho cuanto más alto el reloj, según la figura de frecuencia máxima de su hoja de datos) y cada milivoltio perdido en el cobre sale de la diferencia entre los dos. Pero hay un caso en que una caída mucho menor ya es un error grave: cuando la pista está **dentro de una medida**.

### La conexión Kelvin

El controlador de motor del capítulo 11 de *Electrónica de potencia* mide la corriente con una resistencia de 0,22 Ω y el ADC del ATmega. Si la masa del ADC se toma en el conector de alimentación, y entre el extremo de la resistencia y el conector hay 2 cm de pista de 1 mm, el ADC mide la caída de la resistencia **más** la de esa pista. Y por la pista no pasa solo la corriente del motor: pasa la de todo lo que comparta esa masa, por ejemplo un ventilador de 0,5 A:

```python
r_masa = r_pista(20e-3, 1e-3)
print(round(r_masa * 1000, 2), "mΩ")  # => 9.83 mΩ
```

```spice
Medida de corriente con un shunt: masa compartida frente a conexión Kelvin
* 1 A del motor entra por la resistencia de medida; 0,5 A de otra carga vuelven por la misma pista.
Imotor 0 arriba 1
Rshunt arriba abajo 0.22
Iotra 0 abajo 0.5
Rpista abajo 0 9.83m
.control
op
let compartida = v(arriba)
let kelvin = v(arriba) - v(abajo)
print compartida  $ => 234,7 mV
print kelvin  $ => 220 mV
.endc
.end
```

Con la masa compartida, el ADC lee 234,7 mV en lugar de 220: un 6,7 % de error, y lo peor es que **depende de la otra carga**. Si el ventilador se apaga, el error baja a un 4,5 %. Ninguna calibración lo arregla. La solución es la **conexión Kelvin** (de cuatro hilos): dos pistas finas que salen de los extremos de la propia resistencia, por las que no pasa corriente, y que llevan su tensión al ADC. La corriente grande va por sus pistas anchas y la medida por las suyas, y solo se tocan en las almohadillas de la resistencia. Las resistencias de medida de muy poco valor se venden con cuatro terminales para eso.

![Dos vistas en planta de una resistencia de medida en una placa. En la mala, arriba, la pista ancha de la corriente del motor llega a la resistencia Rshunt por la izquierda y sale por la derecha hacia el conector de masa; la otra carga también devuelve su corriente por ese tramo; la pista fina de la entrada del ADC sale de la almohadilla del lado del motor y la masa del ADC se toma en el conector, de modo que la medida incluye el tramo de pista compartido. En la buena, abajo, las pistas anchas son iguales, pero dos pistas finas salen cada una de una almohadilla de la resistencia y bajan hasta el ADC, sin que por ellas pase la corriente del motor ni la de la otra carga.](figures/07-kelvin-shunt.svg "Masa compartida frente a conexión Kelvin: las pistas de medida salen de las almohadillas de la resistencia")

## La resistencia sube con la temperatura

El cobre tiene un coeficiente de temperatura positivo de 0,00393 por grado: cada 10 °C, un 3,9 % más de resistencia. Una pista de alimentación que se calienta 30 °C sobre un ambiente de 40 °C trabaja a 70 °C:

```python
print(round(r_pista(50e-3, 2e-3, temp=70) / r_pista(50e-3, 2e-3), 3))  # => 1.196
```

Un 20 % más de resistencia, de caída y de calor: el efecto se realimenta, aunque en una pista razonable converge enseguida. Este coeficiente sirve además como termómetro: la resistencia de una pista medida en frío y en caliente dice cuánto se ha calentado, y así se hicieron precisamente las medidas que acabaron en IPC-2152.

## Por qué se calienta una pista

Una pista que lleva una corriente `I` genera `I²·R` vatios, repartidos por su longitud. Ese calor sale de tres maneras: por convección y radiación desde su superficie, hacia el aire; por conducción a lo largo de la propia pista, hacia los componentes y las zonas de cobre de sus extremos; y por conducción a través del FR-4, hacia la otra cara y hacia cualquier plano de cobre cercano, que lo esparce. La pista llega a la temperatura en la que lo que sale iguala lo que entra (el circuito térmico del capítulo 2 de *Electrónica de potencia*).

El cálculo exacto es un problema de conducción en tres dimensiones con un material, el FR-4, que conduce el calor unas mil veces peor que el cobre. Por eso, para elegir el ancho de una pista nadie lo resuelve: se usan curvas medidas. Fíjate en lo que dicen las cuentas de la potencia por unidad de longitud: si doblas el ancho, la resistencia por milímetro se divide por dos y además la superficie que evacúa calor se dobla. Por eso la corriente admisible crece más deprisa que la raíz del área, como se ve enseguida en el exponente de la fórmula.

## IPC-2221: la fórmula de siempre

La norma de diseño genérico de placas, **IPC-2221**, trae unas gráficas de corriente frente a sección de la pista para varias subidas de temperatura. Esas gráficas vienen de ensayos de los años cincuenta, y la fórmula que las resume es la que usan casi todas las calculadoras (también la de KiCad, que según su documentación aplica las fórmulas de IPC-2221):

`I = k · ΔT^0,44 · A^0,725`

con `I` en amperios, `ΔT` la subida de temperatura en °C, `A` la **sección** de la pista en **mil²** (milésimas de pulgada al cuadrado: 1 mil = 25,4 µm) y `k = 0,048` para las capas exteriores o `0,024` para las interiores. La sección, no el ancho: una pista de cobre de 70 µm lleva lo mismo que una de 35 µm con el doble de ancho. Despejando el área y pasando al ancho en milímetros:

```python
MIL = 25.4e-6   # m

def ancho_ipc2221(corriente, subida, grueso=35e-6, exterior=True):
    """Ancho en mm para que la pista no suba más de `subida` °C, según IPC-2221."""
    k = 0.048 if exterior else 0.024
    area_mil2 = (corriente / (k * subida**0.44)) ** (1 / 0.725)
    return area_mil2 / (grueso / MIL) * MIL * 1000

print(round(ancho_ipc2221(1.0, 10), 2), "mm")  # => 0.3 mm
print(round(ancho_ipc2221(1.0, 10, 17.5e-6, exterior=False), 2), "mm")  # => 1.56 mm
```

Para un amperio, en una capa exterior de 35 µm y con 10 °C de subida, 0,30 mm. En una capa interior de 17,5 µm, cinco veces más: la mitad de cobre y la mitad de `k`. Las corrientes de los libros anteriores, con 10 y 20 °C de subida:

```python
casos = {"LED": 0.02, "fuente regulada": 1.0, "arranque del motor": 2.77,
         "contramarcha del motor": 4.86}
for nombre, i in casos.items():
    ext = [round(ancho_ipc2221(i, dt), 3) for dt in (10, 20)]
    print(f"{nombre:>24}: {i:5.2f} A  exterior {ext} mm")
print(round(ancho_ipc2221(2.77, 10, 17.5e-6, exterior=False), 1), "mm")  # => 6.4 mm
```

```text
                     LED:  0.02 A  exterior [0.001, 0.001] mm
         fuente regulada:  1.00 A  exterior [0.3, 0.197] mm
      arranque del motor:  2.77 A  exterior [1.225, 0.804] mm
  contramarcha del motor:  4.86 A  exterior [2.659, 1.746] mm
```

Tres lecturas:

- El LED no necesita nada: cualquier pista que el fabricante sepa grabar le sobra. Para corrientes de señal, el ancho lo deciden la fabricación, la impedancia (capítulo 13) y la resistencia a los golpes y a la soldadura, no el calor.
- El arranque del motor dura milisegundos (capítulo 9 de *Electrónica de potencia*). La fórmula es para corriente **continua** y temperatura estable; una pista tarda segundos en calentarse, así que un pico breve no la calienta como su valor de pico. Lo que cuenta es el valor eficaz en el tiempo que tarda en calentarse. Aun así, el bloqueo del motor (que da esa corriente de forma continua hasta que salta la protección) sí es un caso térmico.
- En la capa interior, 2,77 A pedirían una pista de 6,4 mm. Esto choca con la experiencia de cualquiera que haya medido una placa multicapa, y es el primer motivo por el que se revisó la norma.

![Gráfica del ancho de pista que da la fórmula de IPC-2221 frente a la corriente, de 0 a 5 A. La curva de una capa exterior de 35 µm con 10 °C de subida llega a unos 2,7 mm a 5 A; la de 20 °C de subida, más baja, a unos 1,8 mm. La curva de una capa interior de 17,5 µm con 10 °C de subida sube mucho más deprisa y se sale de la escala de 8 mm hacia los 3 A. Unas marcas verticales señalan las corrientes del libro: 1 A de la fuente, 2,77 A del arranque del motor y 4,86 A de la contramarcha.](figures/07-ipc2221-width.svg "Ancho de pista según IPC-2221: exterior con 10 y 20 °C de subida e interior con 10 °C")

## IPC-2152: lo que cambió

En 2009, IPC publicó **IPC-2152**, una norma dedicada solo a la capacidad de corriente de los conductores, con ensayos nuevos y mucho más completos. La norma es de pago y sus gráficas no se reproducen aquí, pero sus conclusiones de fondo están en la propia norma y en los artículos de quienes hicieron los ensayos, y se pueden resumir sin cifras:

- **Las pistas interiores no son peores que las exteriores**; en las mismas condiciones, suelen calentarse algo menos, porque el FR-4 que las rodea las conduce hacia toda la placa y el aire quieto evacúa poco calor. La curva interior de IPC-2221, la mitad que la exterior, no salía de medidas propias de pistas interiores, y es muy conservadora.
- **Lo que hay alrededor importa más que la capa**: el grueso de la placa, su material y, sobre todo, la presencia de **planos de cobre** cerca. Un plano a unas décimas de milímetro esparce el calor de la pista por toda la placa y baja mucho su temperatura. La curva básica de IPC-2152 es para una pista aislada, sin planos, y la norma da factores de corrección para añadirlos.
- El caso peor ya no es «capa exterior»: es una pista sola en una placa delgada, sin cobre cerca, en el aire quieto.

Para la práctica, la conclusión es sencilla. Para una capa exterior, la fórmula de IPC-2221 da anchos razonables y algo conservadores en placas con planos. Para una interior, sobredimensiona tanto que la mejor fuente es la calculadora de IPC-2152 que publican muchos fabricantes, o la propia norma, y no la mitad de la curva exterior. Y en cualquier caso, las pistas de potencia cortas que acaban en zonas de cobre grandes se calientan menos que la pista larga y aislada de la norma.

## El efecto pelicular: cuándo el grueso deja de contar

Todo lo anterior supone que la corriente llena la sección entera. En alterna, la corriente tiende a ir por la superficie del conductor: es el **efecto pelicular** (*skin effect*). La profundidad a la que la densidad de corriente cae a 1/e, `δ = √(ρ/(π·f·µ0))`:

```python
import math

MU0 = 4e-7 * math.pi

def piel_um(f):
    return math.sqrt(RHO / (math.pi * f * MU0)) * 1e6

print([round(piel_um(f), 1) for f in (100e3, 1e6, 10e6, 100e6)])  # => [208.7, 66.0, 20.9, 6.6]
```

A los 100 kHz del buck de referencia, la piel mide 0,2 mm: mucho más que las 35 µm de la pista, que trabaja entera. A 10 MHz ya es comparable al grueso, y a 100 MHz la corriente va por una película de 6,6 µm, sobre todo en la cara de la pista que mira al plano de masa (capítulo 9). Para la potencia de este libro el efecto pelicular no cuenta; para los armónicos de los flancos rápidos (capítulo 12) sí, y es una de las razones de que las pérdidas de una línea de transmisión crezcan con la frecuencia.

## Elegir anchos en la práctica

Con todo esto, la elección de anchos se hace por **clases de red** (KiCad las llama *net classes* y les asigna un ancho por defecto a cada una), no pista por pista:

1. **Señal**: el ancho más cómodo de fabricar con margen, típicamente entre 0,2 y 0,3 mm en una placa sin exigencias. Si la señal es rápida, el ancho lo decide la impedancia (capítulo 13).
2. **Alimentación de la lógica**: unas décimas de milímetro más de lo que pida el calor, porque aquí manda la caída de tensión y, sobre todo, la inductancia (capítulo 10). Muchas veces ni siquiera es una pista, sino un plano.
3. **Potencia**: el ancho que pida IPC-2221 o IPC-2152 para la corriente eficaz con la subida que aceptes (10 °C es prudente, 20 °C es habitual), comprobando después la caída. Para varios amperios, mejor una zona de cobre que una pista.
4. **Medida**: finas y Kelvin, lejos de las pistas de potencia.

Dos detalles más. Un **cuello** corto (la pista se estrecha unos milímetros para llegar a una almohadilla pequeña) se calienta mucho menos que una pista entera de ese ancho, porque el calor escapa por los dos tramos anchos que lo rodean; pero cuenta igual en la caída de tensión, y si se abusa de ellos acaban siendo el fusible de la placa. Y la corriente de una pista de potencia no acaba en la pista: pasa por almohadillas, vías (capítulo 8) y conectores, cada uno con su propia limitación, que a menudo es más estricta que la del cobre.

## En la mesa

Necesitas un trozo de placa virgen de una cara (cobre de 35 µm; compruébalo en la etiqueta), un cúter y una regla metálica, la fuente de laboratorio con límite de corriente, el multímetro con escala de 200 mV y cuatro cables con pinzas. Sin red de 230 V: la fuente trabaja a menos de 1 V.

1. Con el cúter, aísla una tira de 100 mm de largo y 2 mm de ancho rayando el cobre dos veces a cada lado, hasta ver el FR-4. Mide el ancho real con un calibre en tres sitios y apunta la media.
2. **Medida a cuatro hilos**: conecta la fuente (límite en 1 A, tensión en 1 V) a los extremos de la tira con dos pinzas; la fuente entregará 1 A con unas decenas de milivoltios. Con otras dos pinzas, 10 mm hacia dentro de cada extremo, mide la caída con el multímetro: es la de 80 mm de pista, sin las pinzas de corriente ni sus contactos.
3. Mide también la caída entre las pinzas de corriente (dos hilos): será mayor, porque incluye los contactos.
4. Corta un cuello de 0,5 mm de ancho y 5 mm de largo a mitad de la tira y repite la medida a cuatro hilos.

Los valores esperados, calculados con el ancho nominal a 20 °C (corrige con tu ancho real y la temperatura del taller):

```python
tira = 1.0 * r_pista(80e-3, 2e-3)
cuello = 1.0 * (r_pista(75e-3, 2e-3) + r_pista(5e-3, 0.5e-3))
print(round(tira * 1000, 1), round(cuello * 1000, 1), "mV")  # => 19.7 23.3 mV
```

| Medida | Lo esperado | Margen razonable |
|---|---|---|
| Caída a cuatro hilos, 80 mm de tira de 2 mm a 1 A | 19,7 mV | ±15 % (grueso y ancho reales) |
| Caída con el cuello de 0,5 × 5 mm | 23,3 mV | ±15 % |
| Caída a dos hilos | mayor que la de cuatro, variable | depende de los contactos |

Si sale bastante más alta que lo esperado y la tira no está dañada, lo más probable es que tu placa tenga menos cobre (las hay de 18 µm). La medida a dos hilos varía cada vez que mueves una pinza: esa es la lección.

## Avería

Montas la fuente regulada de 5 V y 1 A del capítulo 6 de *Electrónica de potencia* en una placa de dos caras hecha por ti. Con la carga de 5 Ω, mides:

- En las patillas del regulador, entre OUT y GND: 5,00 V.
- En el conector de salida, a 8 cm del regulador: 4,79 V.
- La pista de salida tiene 0,4 mm de ancho y 8 cm; la de masa, igual, por la misma cara. Tras unos minutos, la pista de salida está templada al tacto (unos 45 °C con el termopar; el taller está a 22 °C).

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La caída de 0,21 V está en el cobre. Ida y vuelta son 160 mm de pista de 0,4 mm, 400 cuadrados, y la pista está caliente:

```python
for temp in (20, 45):
    print(temp, round(1.0 * r_pista(160e-3, 0.4e-3, temp=temp), 3), "V")
```

```text
20 0.197 V
45 0.216 V
```

A 45 °C, 0,22 V: justo lo medido. Y la temperatura cuadra con IPC-2221: una pista de 0,4 mm lleva 1 A con unos 6 °C de subida según la fórmula, pero aquí son 23 °C, porque la pista es larga, no tiene cobre cerca que esparza el calor y la de masa, paralela y también caliente, está al lado. El regulador regula bien: regula en sus patillas, no en el conector.

Arreglos, de mejor a peor: masa como plano en la cara de abajo (la vuelta deja de contar) y pista de salida de 2 mm, que dejan la caída en unos 25 mV; o bien llevar la carga cerca del regulador. En reguladores ajustables se puede tomar la realimentación en el punto de carga, con su propia pista (una conexión Kelvin para la tensión, como la de la sección de la medida de corriente).
</details>

## Resumen

- Una pista es una resistencia: `R = ρ·L/(w·t)`. Con cobre de 35 µm, cada cuadrado de pista vale unos 0,49 mΩ (0,98 mΩ con 17,5 µm), y la resistencia es el número de cuadrados por ese valor.
- Una onza de cobre por pie cuadrado son unas 34 µm (35 nominales). Grueso y ancho tienen tolerancia; el exterior acaba con el metalizado.
- La caída de tensión en las pistas de alimentación se come el margen del regulador; cuenta la ida y la vuelta.
- Una pista compartida dentro de una medida añade un error que depende de otras corrientes: la medida se toma con **conexión Kelvin**, desde las almohadillas de la resistencia.
- La resistencia del cobre sube un 0,393 % por grado: un 20 % a 70 °C.
- IPC-2221 da `I = k·ΔT^0,44·A^0,725` (A en mil², k = 0,048 exterior, 0,024 interior), de ensayos antiguos. IPC-2152 corrige: las capas internas no son peores y los planos cercanos enfrían mucho. Para capas internas, IPC-2221 es muy conservadora.
- El efecto pelicular no cuenta a 100 kHz en cobre de 35 µm, pero a 100 MHz la corriente va por 6,6 µm.
- Los anchos se eligen por clases de red: señal, alimentación, potencia y medida.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una zona de cobre tiene forma de L: un tramo de 10 × 2 mm y otro de 6 × 2 mm, unidos en ángulo recto. Estima su resistencia contando cuadrados, con cobre de 35 µm.</summary>

El primer tramo son 10/2 = 5 cuadrados y el segundo, 6/2 = 3. La esquina es un cuadrado compartido por los dos tramos, en el que la corriente recorta por la parte interior: cuenta como algo más de medio cuadrado (un valor habitual es 0,56). Si medimos los tramos hasta el borde exterior, la esquina está contada dos veces, así que hay que restar uno y sumar 0,56:

```python
cuadros = 5 + 3 - 1 + 0.56
print(round(cuadros * r_cuadro(35e-6) * 1000, 2), "mΩ")  # => 3.72 mΩ
```

Unos 3,7 mΩ. El método sirve para cualquier forma que se pueda partir en rectángulos: los cuadrados en serie se suman y los tramos en paralelo se combinan como resistencias en paralelo.
</details>

<details class="ej" markdown="1">
<summary>2. El buck de referencia entrega 1 A a 5 V. Su bobina lleva 1 A de media con un rizado de 0,30 A pico a pico (capítulo 12 de *Electrónica de potencia*). ¿Qué ancho de pista exterior pide entre la bobina y el condensador de salida para 10 °C de subida? ¿Cambia algo el rizado?</summary>

El calor depende del valor eficaz. Una corriente continua con un rizado triangular de amplitud pico a pico ΔI tiene un valor eficaz `√(I² + ΔI²/12)`:

```python
i_ef = math.sqrt(1.0**2 + 0.30**2 / 12)
print(round(i_ef, 4), round(ancho_ipc2221(i_ef, 10), 2))  # => 1.0037 0.3
```

El rizado sube el valor eficaz menos de un 0,4 %: no cambia nada, 0,30 mm. Para la caída y para no tener la pista de potencia más estrecha que las almohadillas de la bobina se pondría bastante más ancha (1 mm o una zona de cobre). La pista que sí ve una corriente muy distinta de su media es la del lazo de entrada (capítulo 26 de *Electrónica de potencia*): pulsos de 1 A durante el 43 % del periodo, con un valor eficaz de 0,66 A y una media de 0,43 A; para el calor, cuenta el valor eficaz.
</details>

<details class="ej" markdown="1">
<summary>3. Una herramienta de diseño con IA te propone una placa de 4 capas en la que la alimentación del motor (hasta 3 A continuos con el rotor bloqueado) va por una capa interior en una pista de 7 mm, «según IPC-2221». ¿Qué le dirías?</summary>

Que la cuenta es correcta con IPC-2221, pero que esa norma es la que sobredimensiona las capas internas: su curva interna es la mitad de la externa y no sale de ensayos propios. Con la fórmula:

```python
print(round(ancho_ipc2221(3.0, 10, 17.5e-6, exterior=False), 1), "mm")  # => 7.1 mm
```

IPC-2152 dice que una pista interior no se calienta más que una exterior en las mismas condiciones, y que tener los planos de masa y alimentación a unas décimas de milímetro la enfría más todavía. Lo razonable: comprobar con una calculadora de IPC-2152 (o con la norma), o llevar los 3 A por las capas exteriores, donde hay 35 µm de cobre en lugar de 17,5, con una pista o una zona de 1,5–2 mm, y revisar la caída de tensión, las vías del cambio de capa (capítulo 8) y los conectores. Y recordar que lo que dura milisegundos (el arranque) no calienta la pista: el caso térmico es el bloqueo mantenido, que la protección del firmware debería cortar.
</details>
