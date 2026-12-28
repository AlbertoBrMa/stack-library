# Qué es una máquina eléctrica

Cada vez que un ascensor arranca, un compresor de nevera se pone en marcha, un patinete sube una cuesta o un dron se queda quieto en el aire, una máquina eléctrica está convirtiendo energía eléctrica en mecánica. Y al revés: casi toda la electricidad que llega a un enchufe la produjo otra máquina eléctrica, un generador movido por una turbina o por las palas de un aerogenerador. Las máquinas eléctricas son el punto donde la electrónica toca el mundo físico con fuerza de verdad: kilovatios y newton-metro, no milivatios.

En *Electrónica de potencia* ya gobernaste un motor de continua con un puente H (capítulo 9) y un brushless con su ESC (capítulo 25), y en *Señales y control* lo identificaste y lo controlaste (capítulos 19 y 28). Allí el motor era una caja con tres o cuatro parámetros: resistencia, inductancia, constante k e inercia. Este libro abre la caja. Al terminar este capítulo sabrás qué tienen en común todas las máquinas eléctricas, por qué todas usan campos magnéticos y no eléctricos, cómo se relacionan par, velocidad y potencia, adónde se va la energía que no llega al eje y qué camino sigue el resto del libro.

## Más de la mitad de la electricidad mueve algo

Es fácil subestimar cuántos motores hay. En una casa hay uno en la nevera, otro en la lavadora, otro en cada ventilador, en la campana, en el secador, en la bomba de la caldera y en el disco duro que te quede. En una fábrica, bombas, ventiladores, compresores, cintas transportadoras y robots. En un edificio de oficinas, la climatización y los ascensores.

La Comisión Europea lo cuantifica en la página de su política de diseño ecológico para motores eléctricos: en 2020 había en uso en la UE-27 unos **380 millones** de motores dentro del ámbito del Reglamento (UE) 2019/1781, que consumían **1326 TWh** de electricidad al año. Eso es más de la mitad de toda la electricidad que se consume en la Unión: la misma página da un 53 % (según el informe de contabilidad de impacto del diseño ecológico de 2024) o un 56 % (comparando con el consumo final de electricidad de 2020 de Eurostat, 2384 TWh), según con qué total se compare. La Comisión estima que las exigencias de rendimiento de ese reglamento ahorran 52 TWh al año en 2020 y ahorrarán 106 TWh en 2030. El capítulo 27 trata ese reglamento y las clases de rendimiento IE; por ahora basta con la idea: **subir un punto el rendimiento de los motores ahorra más energía que casi cualquier otra mejora técnica**, porque se multiplica por la mitad del consumo eléctrico.

Para un desarrollador, la consecuencia práctica es que detrás de muchas cosas que programas hay una máquina eléctrica: el variador de frecuencia de una bomba que tu sistema SCADA arranca y para, el control de tracción de un coche eléctrico, el firmware de un ESC de dron o la lógica de un ascensor. Entender la máquina es entender por qué el código que la gobierna tiene la forma que tiene.

## La conversión electromecánica

Una máquina eléctrica convierte energía eléctrica en mecánica (motor) o mecánica en eléctrica (generador). El transformador, que también está en este libro, es el caso especial en que no hay movimiento: convierte energía eléctrica en eléctrica, con otra tensión y otra corriente, a través del mismo intermediario que las demás.

Ese intermediario es siempre un **campo magnético**. La energía eléctrica entra por los devanados (bobinas de cobre), se guarda un instante en el campo magnético, sobre todo en el **entrehierro** (el hueco de aire entre la parte fija y la móvil), y sale como trabajo mecánico en el eje. El balance, en cualquier intervalo de tiempo, es la conservación de la energía:

```text
energía eléctrica que entra = energía mecánica que sale
                            + aumento de la energía guardada en el campo magnético
                            + pérdidas (calor)
```

En régimen permanente, la energía del campo sube y baja en cada ciclo, pero en promedio no cambia, y el balance se reduce a «entra = sale + pérdidas». El capítulo 3 usa este mismo balance, pero para un desplazamiento infinitesimal, y de ahí sale la fuerza de cualquier dispositivo electromagnético.

![Diagrama de bloques del flujo de energía en el motor de inducción de referencia en su punto nominal. Tres cajas en fila unidas por flechas: energía eléctrica, 4586 W desde la red; campo magnético en el entrehierro, que cruzan 4347 W; energía mecánica, 4134 W en el eje. De cada caja baja una flecha discontinua a una caja de pérdidas, que se convierten en calor: cobre del estátor, 239 W; cobre del rotor, 152 W; rozamiento y aire, 60 W. Debajo, el rendimiento: 4134 entre 4586, un 90,2 %.](figures/01-energy-flow.svg "El balance de energía del motor de referencia: lo que entra, lo que cruza el entrehierro, lo que llega al eje y lo que se pierde por el camino")

La conversión es **reversible**. El mismo motor de continua que gira al darle tensión genera tensión si lo haces girar: eso es la fuerza contraelectromotriz del capítulo 9 de *Electrónica de potencia*, la que limita la velocidad de un motor sin carga. Un motor de inducción conectado a la red y empujado por encima de su velocidad de sincronismo devuelve energía a la red (capítulo 15). El motor de un coche eléctrico frena el coche cargando la batería. La máquina no «sabe» si es motor o generador: lo decide el signo del par respecto a la velocidad. Con par y velocidad del mismo signo entra energía eléctrica y sale mecánica; con signos opuestos, al revés. Por eso los accionamientos se describen con cuatro **cuadrantes** (motor y freno, en cada sentido de giro), y por eso un ascensor que baja cargado o un tren que frena en una pendiente necesitan un variador capaz de absorber energía o una resistencia donde quemarla.

## Por qué magnético y no eléctrico

Con un campo eléctrico también se pueden hacer fuerzas: los micromotores electrostáticos de los MEMS lo hacen. ¿Por qué ninguna máquina grande lo usa? Por la cantidad de energía que cada campo puede guardar en un metro cúbico de aire, que es la que se puede convertir en cada ciclo.

La densidad de energía de un campo magnético en el aire es B²/(2µ0), y la de un campo eléctrico, ε0·E²/2. Los límites prácticos los pone la materia: el hierro de una máquina se satura hacia 1,5–2 T (capítulo 2), así que en el entrehierro se trabaja con densidades de flujo del orden de 1 T; el aire seco a presión normal se perfora con unos 3 MV/m en huecos de milímetros (el valor clásico de la rigidez dieléctrica del aire; baja en huecos más grandes y con humedad o polvo).

```python
import math

MU0 = 4e-7 * math.pi        # permeabilidad del vacío, H/m (valor clásico, error < 1e-9)
EPS0 = 8.854e-12            # permitividad del vacío, F/m

def energia_magnetica(b):
    """Densidad de energía de un campo magnético en el aire, J/m³."""
    return b ** 2 / (2 * MU0)

def energia_electrica(e):
    """Densidad de energía de un campo eléctrico en el aire, J/m³."""
    return EPS0 * e ** 2 / 2

print(round(energia_magnetica(1.0)))  # => 397887
print(round(energia_electrica(3e6), 1))  # => 39.8
print(round(energia_magnetica(1.0) / energia_electrica(3e6)))  # => 9986
```

Con 1 T, el aire guarda casi 400 kJ/m³; con el campo eléctrico más intenso que aguanta sin chispa, 40 J/m³. **Diez mil veces menos**. Por eso las máquinas eléctricas son magnéticas: con campos eléctricos, un motor de 4 kW tendría el tamaño de una habitación. En un MEMS la cuenta cambia, porque en huecos de micras el aire aguanta campos mucho mayores y las fuerzas que importan son minúsculas.

Ese factor explica además dónde se guarda la energía. Dentro del hierro, con la misma B, la densidad es B²/(2µ), cientos o miles de veces menor que en el aire porque µ es cientos o miles de veces mayor. **La energía de una máquina se guarda en el entrehierro**, y el hierro está para conducir el flujo hasta allí con poca fuerza magnetomotriz. Es la idea central del capítulo 2, y la razón de que los entrehierros de los motores sean de décimas de milímetro.

## Par, velocidad y potencia

Un motor se describe en el eje con dos números: el **par** T, en newton-metro (N·m), que es la fuerza de giro (una fuerza de 1 N a 1 m del eje), y la **velocidad angular** ω, en radianes por segundo. La potencia mecánica es su producto:

**P = T·ω**

Las placas de los motores dan la velocidad en revoluciones por minuto (rpm). Una vuelta son 2π radianes y un minuto, 60 segundos, así que ω = 2π·n/60. Conviene hacer siempre las cuentas en rad/s y convertir solo al final: es la fuente más común de errores de un factor 9,55 (60/2π) en los cálculos de motores, y en el código que generan las IA para ellos.

```python
def rad_s(rpm):
    return 2 * math.pi * rpm / 60

def rpm(w):
    return w * 60 / (2 * math.pi)

def par(potencia, w):
    return potencia / w

w_nominal = rad_s(1447.5)              # motor de inducción de referencia
print(round(w_nominal, 2))  # => 151.58
print(round(par(4134, w_nominal), 1))  # => 27.3
print(round(rpm(521.0)))  # => 4975
```

El **motor de inducción de referencia** del libro es un motor trifásico de 4 kW, 400 V y 4 polos, con parámetros típicos de un motor de ese tamaño (los capítulos 13 a 15 lo construyen y lo calculan entero). En su punto nominal gira a unas 1448 rpm y entrega 4134 W en el eje: 27,3 N·m. Compáralo con el motor de continua de referencia de *Electrónica de potencia* (el Pittman GM8224S026), que sin carga y a 12 V gira a unos 521 rad/s, casi 5000 rpm, con unos pocos mN·m. El par, y no la potencia, es lo que decide el tamaño de un motor: la fuerza en el entrehierro por unidad de superficie está limitada por la saturación del hierro y por el calor del cobre, así que el par crece con el volumen del rotor. Para la misma potencia, un motor lento es más grande y más pesado que uno rápido; por eso los motorreductores combinan un motor pequeño y rápido con una reductora, y por eso los motores de los coches eléctricos giran a más de 10.000 rpm.

## Las piezas de una máquina rotativa

Casi todas las máquinas rotativas comparten la misma anatomía.

![Corte perpendicular al eje de una máquina rotativa, no a escala. De fuera hacia dentro: el estátor, un anillo de chapas de hierro apiladas con doce ranuras repartidas por su cara interior que alojan el devanado del estátor; el entrehierro, una corona fina de aire; el rotor, un cilindro de chapas con sus propias ranuras y su devanado; y en el centro, el eje. Cada parte lleva una línea a su rótulo.](figures/01-machine-section.svg "Corte de una máquina rotativa: estátor, entrehierro, rotor y eje")

- El **estátor** es la parte fija. En casi todas las máquinas de alterna es un paquete de **chapas** de acero al silicio, de unas décimas de milímetro de grosor y aisladas entre sí, con **ranuras** en las que va el **devanado del estátor**. Las chapas están para frenar las corrientes que el flujo variable induce en el propio hierro (capítulo 2).
- El **rotor** es la parte que gira. Según la máquina, lleva un devanado alimentado por escobillas (máquina de continua, síncrona clásica), barras de aluminio o cobre en cortocircuito (la jaula de ardilla del motor de inducción), imanes permanentes (brushless, PMSM) o nada más que hierro con forma (máquina de reluctancia).
- El **entrehierro** es el hueco entre los dos, de unas décimas de milímetro en un motor pequeño a pocos milímetros en uno grande. Es donde se guarda la energía y donde se produce el par; se hace tan pequeño como lo permitan la fabricación y las tolerancias de los rodamientos, porque cada décima de milímetro de aire pide fuerza magnetomotriz (capítulo 2).
- El **eje**, los **rodamientos**, la carcasa con sus aletas y el ventilador completan la máquina. Los rodamientos son la pieza que más se estropea en un motor industrial, y el ventilador del propio eje, la razón de que un motor que gira despacio durante mucho tiempo se caliente: su ventilador apenas sopla.

Los devanados se nombran por su función: el **devanado de excitación** o inductor crea el campo principal, y el **inducido** es en el que se induce la tensión que convierte la energía. En la máquina de continua el inducido está en el rotor; en las de alterna, normalmente en el estátor.

## Las familias de máquinas

Todas las máquinas convierten energía de la misma forma, pero se diferencian en cómo crean el campo y cómo consiguen que el par no cambie de signo al girar:

| Máquina | Cómo es | Dónde la encuentras | Capítulos |
|---|---|---|---|
| Transformador | sin movimiento: dos devanados en un núcleo | la red, los cargadores, las fuentes conmutadas | 6–10 |
| De continua con escobillas | inducido en el rotor; el colector conmuta la corriente | juguetes, retrovisores, herramientas baratas, arranque de coches | 12 |
| De inducción (asíncrona) | estátor trifásico; rotor de jaula sin conexiones | bombas, ventiladores, compresores, cintas, la industria | 13–16, 22, 25 |
| Síncrona de rotor bobinado | rotor con excitación en continua | alternadores de centrales y de coches | 17 |
| De imanes permanentes (PMSM y BLDC) | imanes en el rotor; estátor trifásico | coches eléctricos, drones, patinetes, discos duros, gimbals | 18, 20, 24, 28 |
| De reluctancia (síncrona y conmutada) | rotor de hierro con forma, sin imanes ni devanado | bombas, aspiradoras, algunos vehículos | 19 |
| Paso a paso | de imanes o de reluctancia, para posicionar | impresoras 3D, CNC | Potencia 25 |

El **motor de inducción** de jaula es el caballo de batalla de la industria: robusto, barato, sin escobillas y sin imanes. Los de **imanes permanentes** dominan donde importan el rendimiento y el tamaño (coches eléctricos, drones) a cambio de imanes de tierras raras. Las de reluctancia aparecen cada vez más precisamente porque no necesitan esos imanes. Y la de continua con escobillas sobrevive en lo barato y en lo pequeño, aunque los brushless la van desplazando.

## Dónde se pierde la energía

Ninguna conversión es perfecta. Las pérdidas de una máquina se agrupan en cuatro familias:

- **Pérdidas en el cobre**: I²R en los devanados. Crecen con el cuadrado de la corriente, así que dominan a plena carga.
- **Pérdidas en el hierro**: histéresis y corrientes de Foucault en las chapas, por el flujo variable. Dependen de la tensión y la frecuencia, casi no de la carga (capítulo 2).
- **Pérdidas mecánicas**: rozamiento de los rodamientos y de las escobillas, y la potencia que se lleva el ventilador. Dependen sobre todo de la velocidad.
- **Pérdidas adicionales**: lo que no cabe en las anteriores (corrientes parásitas por los armónicos, flujos de dispersión en piezas metálicas). Las normas las estiman como un porcentaje de la potencia.

El motor de referencia en su punto nominal reparte así sus pérdidas. Los números salen del circuito equivalente que construirás en el capítulo 13; aquí basta con aceptar la corriente y la potencia que da:

```python
p_entrada = 4585.7        # W: lo que toma de la red (capítulo 13)
p_cobre_estator = 239.1   # 3·I1²·R1 con I1 = 7,55 A y R1 = 1,4 Ω
p_cobre_rotor = 152.1     # s·Pentrehierro, con s = 0,035
p_mecanicas = 60.0
p_eje = p_entrada - p_cobre_estator - p_cobre_rotor - p_mecanicas
print(round(p_eje, 1), f"{p_eje / p_entrada:.1%}")  # => 4134.5 90.2%
print(round(p_entrada - p_cobre_estator, 1))  # => 4346.6
```

Un 90 % de rendimiento: típico de un motor de 4 kW. Los 451 W restantes calientan el motor, y su temperatura es lo que limita cuánto par puede dar de forma continua: el aislamiento de los devanados envejece deprisa si se pasa de su clase térmica (capítulo 27). El rendimiento de una máquina pequeña es mucho peor, como vas a medir enseguida: las pérdidas mecánicas y en el cobre no bajan en proporción al tamaño.

## Modelo ideal, modelo real y dato de catálogo

A lo largo del libro vas a encontrar tres clases de números, y conviene no mezclarlos:

- El **modelo ideal**: sin pérdidas, con hierro de permeabilidad infinita, sin saturación. Sirve para entender el mecanismo y para la primera cuenta («el transformador ideal multiplica la tensión por la relación de espiras»).
- El **modelo real**: el circuito equivalente con sus resistencias, sus inductancias de dispersión y su rama magnetizante, con saturación si hace falta. Sirve para predecir con un error de unos pocos por ciento, siempre que sus parámetros sean buenos.
- El **dato de catálogo**: lo que garantiza el fabricante en la placa o en la hoja de datos, medido en unas condiciones definidas por una norma. Un valor nominal no es un valor exacto: la norma IEC 60034-1 admite tolerancias sobre el rendimiento, el factor de potencia o el deslizamiento que da la placa (capítulo 27).

Y hay una cuarta categoría que este libro separa siempre: lo **medido**. Todos los valores esperados de las prácticas están calculados o simulados con modelos y datos de hojas, y así se dice; tu medida es la que manda, y si no coincide, la discrepancia es información.

## Qué camino sigue este libro

El libro va del campo magnético a los accionamientos modernos con control vectorial:

1. **Magnetismo y energía** (capítulos 1–5): circuitos magnéticos, fuerza y par a partir de la energía, y la trifásica, que alimenta casi todas las máquinas grandes. El proyecto: medir la fuerza de un electroimán y compararla con el cálculo.
2. **El transformador** (6–10): la máquina sin movimiento, que introduce el circuito equivalente y los ensayos que se repiten en las demás.
3. **Principios de las máquinas rotativas** (11–12): el campo giratorio, la idea que hace funcionar los motores de alterna, y la máquina de continua por dentro.
4. **La máquina de inducción** (13–16): el motor de la industria, su par, su arranque y su versión monofásica y como generador.
5. **La máquina síncrona** (17–20): el alternador, los imanes permanentes y la reluctancia.
6. **Accionamientos** (21–28): el inversor trifásico, el control V/f, las transformadas de Clarke y Park y el control vectorial (FOC), con un proyecto final que hace FOC de un motor de gimbal con el ATmega.

Las máquinas industriales de 400 V se estudian solo con cálculo y simulación. Las prácticas son de mesa y de baja tensión: fuente de laboratorio de 12 a 24 V limitada en corriente, generador de funciones, osciloscopio y el ATmega328P de *Electrónica digital*.

## En la mesa: subir un peso con un motorreductor

La primera práctica mide la conversión electromecánica de verdad: un motorreductor sube una masa conocida, mides la potencia eléctrica que entra y la mecánica que sale, y comparas con lo que predice el modelo del motor. Usa el motor de referencia de *Electrónica de potencia* (el motorreductor Pittman GM8224S026 de su capítulo 9; si tienes otro, adapta los parámetros con el método de su nota «Si tu motor es otro»).

!!! nota "Seguridad"
    Fuente de laboratorio a 12 V con la corriente limitada a 0,5 A. Sujeta el motorreductor a la mesa con una mordaza: con 2 kg colgando, un motor suelto se va al suelo. Cuelga la masa sobre algo blando, no pongas los pies ni las manos debajo y para antes de que la masa llegue al carrete. Usa como masa botellas de agua cerradas (1 L son 1 kg con suficiente precisión para esta práctica) y una cuerda que aguante varias veces el peso.

Monta un carrete de 10 mm de radio en el eje de salida de la reductora (un tubo o una pieza impresa; mide el radio con el calibre, contando la mitad del grosor de la cuerda), y conecta el motor como en la figura: amperímetro en serie y voltímetro en los bornes del propio motor, no en los de la fuente, para que la caída de los cables no cuente.

![Esquema eléctrico de la práctica. Una fuente de 12 V alimenta, a través de un amperímetro A en serie, el motor M; un voltímetro V está conectado en paralelo con el motor, directamente en sus bornes. M es el motorreductor GM8224S026 con un carrete de 10 mm de radio en el eje de salida.](figures/01-lift-test.svg "El banco: la potencia eléctrica se mide en los bornes del motor; la mecánica, con la masa, la altura y el tiempo")

Mide tres cosas con cada masa (sin masa, 1 kg y 2 kg): la tensión en bornes, la corriente con la masa subiendo a velocidad constante (no en el arranque) y el tiempo que tarda en subir 1 m, marcado con cinta en una regla o una pared. La potencia mecánica es m·g·v, con v = 1 m entre el tiempo.

Los valores esperados salen del modelo del capítulo 9 de *Electrónica de potencia*: en régimen permanente, la tensión se reparte entre la resistencia y la fuerza contraelectromotriz, y el par del motor iguala al de fricción, al viscoso y al de la carga, que llega reducido por la relación de la reductora y dividido por su rendimiento:

```python
R, K, TF, D = 4.33, 0.0218, 2.5e-3, 1.4e-6     # hoja del motor (Potencia, capítulo 9)
N, ETA, RADIO, G = 187.7, 0.72, 0.010, 9.81    # reductora, carrete y gravedad

def subir(v, masa):
    """Corriente, velocidad del motor, velocidad de la masa y potencias, en régimen permanente."""
    t_carga = masa * G * RADIO / (N * ETA)       # par de la masa visto desde el eje del motor
    # k·i = TF + D·w + t_carga  y  v = R·i + k·w: dos ecuaciones lineales en i y w
    i = (TF + t_carga + D * v / K) / (K + D * R / K)
    w = (v - R * i) / K
    vel = w / N * RADIO
    return i, w, vel, masa * G * vel, v * i

for masa in (0, 1, 2):
    i, w, vel, p_mec, p_el = subir(12.0, masa)
    print(f"{masa} kg: {i * 1000:.0f} mA, {vel * 1000:.1f} mm/s, 1 m en {1 / vel:.1f} s,"
          f" {p_el:.2f} W -> {p_mec:.3f} W")
```

```text
0 kg: 148 mA, 27.8 mm/s, 1 m en 36.0 s, 1.78 W -> 0.000 W
1 kg: 181 mA, 27.4 mm/s, 1 m en 36.5 s, 2.17 W -> 0.269 W
2 kg: 214 mA, 27.1 mm/s, 1 m en 37.0 s, 2.57 W -> 0.531 W
```

```python
i, w, vel, p_mec, p_el = subir(12.0, 2)
print(f"{p_mec / p_el:.1%}")  # => 20.7%
```

Lo que deberías ver: la velocidad casi no cambia con la carga (el motor de continua con imanes mantiene la velocidad; la corriente es la que sube, unos 33 mA por cada kilo), y el rendimiento del conjunto es de un **12 % con 1 kg y un 21 % con 2 kg**. La mayor parte de la energía se va en el rozamiento del propio motor (2,5 mN·m de fricción seca y 0,7 mN·m de viscosa a esa velocidad, frente a 1,45 mN·m que pide la masa de 2 kg) y en la reductora, que se queda con el 28 % de lo que le llega. Los parámetros de la hoja son típicos y tu motor tendrá los suyos: da por buena una corriente dentro de ±20 % del cálculo y un tiempo dentro de ±10 %. Lo que importa es la pendiente: **cada kilo añade la misma corriente**, porque el par de la carga es proporcional a la masa y el par del motor, a la corriente.

Compara con el 90 % del motor de 4 kW. Es la misma física, a otra escala: en un motor pequeño, el rozamiento y las pérdidas fijas pesan muchísimo frente a la potencia útil, y por eso un motorreductor pequeño trabajando muy por debajo de su par nominal tiene rendimientos tan bajos.

## Avería

Un compañero monta la práctica con 2 kg y obtiene estas medidas: 12,0 V en bornes, **0,36 A** con la masa subiendo, y 1 m en **39,2 s**. Sin la masa, la corriente es de 0,15 A. La cuerda baja desde el carrete, pasa rozando el borde de la mesa y luego cuelga.

<details class="ej" markdown="1">
<summary>¿Qué le pasa al montaje y cómo lo demuestran sus medidas?</summary>

Primero, el motor está sano. Su velocidad cuadra con el modelo eléctrico: con la corriente medida, la fuerza contraelectromotriz da la velocidad, y con ella el tiempo para subir 1 m:

```python
i_medida = 0.36
w_medida = (12.0 - R * i_medida) / K
print(round(w_medida, 1), round(1 / (w_medida / N * RADIO), 1))  # => 479.0 39.2
t_motor = K * i_medida - TF - D * w_medida      # par que el motor entrega a la reductora
t_salida = t_motor * N * ETA                    # lo que llega al carrete
print(round(t_motor * 1000, 2), round(t_salida, 3), round(2 * G * RADIO, 3))  # => 4.68 0.632 0.196
```

Coincide con los 39,2 s medidos: la resistencia y la k del motor son las de la hoja. Y la corriente sin carga (0,15 A) es la esperada, así que el motor y la reductora no tienen más rozamiento del normal. Pero con la masa, el motor entrega a la reductora 4,68 mN·m (lo que queda de su par tras la fricción seca y la viscosa), que en el carrete son 0,63 N·m, cuando la masa solo pide 0,196 N·m. Sobran más de 0,4 N·m: el equivalente a otros 4,4 kg colgando.

Ese par extra está **entre el carrete y la masa**: es el rozamiento de la cuerda con el borde de la mesa (en una esquina viva, el rozamiento de una cuerda tensa crece muy deprisa con el ángulo que abraza). La prueba: deja que la cuerda cuelgue libre, sin tocar nada, y la corriente debe volver a unos 0,21 A.

La lección de diagnóstico es el balance de energía: con una sola medida eléctrica (V e I) y una mecánica (el tiempo) se separa la máquina de su carga. Si la corriente sin carga hubiera sido alta, el problema estaría en el motor o en la reductora; si la velocidad no hubiera cuadrado con la corriente, en el motor o en sus conexiones.
</details>

## Resumen

- Una máquina eléctrica convierte energía eléctrica en mecánica o al revés, siempre a través de un **campo magnético**; el transformador es el caso sin movimiento. Según la Comisión Europea, los motores consumen más de la mitad de la electricidad de la UE.
- El balance de energía (entra = sale + energía guardada en el campo + pérdidas) es la base de todo el libro. La conversión es reversible: el signo del par respecto a la velocidad decide si es motor o generador.
- Las máquinas son magnéticas porque el aire guarda unas **10.000 veces más energía** por metro cúbico con 1 T que con el campo eléctrico máximo antes de la chispa. La energía se guarda en el **entrehierro**.
- **P = T·ω**, con ω en rad/s (ω = 2π·n/60). El par decide el tamaño de la máquina.
- Anatomía común: estátor y rotor de chapas, devanados en ranuras, entrehierro, eje y rodamientos. Familias: continua, inducción, síncrona, imanes permanentes, reluctancia.
- Pérdidas en el cobre, en el hierro, mecánicas y adicionales. El motor de referencia de 4 kW rinde un 90 %; un motorreductor pequeño, un 12–21 %.
- Separa siempre modelo ideal, modelo real, dato de catálogo y medida.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un motor indica en su placa 1,5 kW a 2880 rpm. ¿Qué par nominal da? ¿Y uno de 1,5 kW a 720 rpm? ¿Cuál será más grande?</summary>

Par = potencia entre velocidad angular, con la velocidad en rad/s:

```python
print(round(par(1500, rad_s(2880)), 2), round(par(1500, rad_s(720)), 2))  # => 4.97 19.89
```

El de 720 rpm da cuatro veces más par para la misma potencia (19,9 frente a 5 N·m). Como el par lo limita la fuerza por unidad de superficie del entrehierro, el par crece con el volumen del rotor: el motor lento será bastante más grande y pesado. Es la razón de que un ventilador de techo, que gira despacio y sin reductora, tenga un motor plano y ancho, y de que las aplicaciones lentas usen motores rápidos con reductora.
</details>

<details class="ej" markdown="1">
<summary>2. En la práctica, ¿cuánta corriente esperarías con 3 kg? ¿Y cuántos vatios disipa la resistencia del motor en ese caso?</summary>

Con el mismo modelo, cada kilo añade el mismo par y, por tanto, la misma corriente:

```python
i3, w3, vel3, pm3, pe3 = subir(12.0, 3)
print(round(i3 * 1000), round(R * i3 ** 2, 3), f"{pm3 / pe3:.1%}")  # => 247 0.264 26.6%
```

Unos 247 mA (33 mA más por cada kilo), 0,26 W en la resistencia del devanado, y el rendimiento sube a casi el 27 %: cuanto más cargado está el motor, menos pesan sus pérdidas fijas (la fricción). Si siguieras subiendo la masa, el rendimiento pasaría por un máximo y volvería a bajar, porque las pérdidas en el cobre crecen con el cuadrado de la corriente. Ese máximo de rendimiento lo dan las hojas de los motores pequeños; el capítulo 27 explica cómo se mide el rendimiento de los grandes.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: un asistente de IA te propone este cálculo para el par de un motor de 7,5 kW a 1460 rpm: «T = P / n = 7500 / 1460 = 5,1 N·m». ¿Qué está mal y cuál es el valor correcto?</summary>

Ha dividido la potencia entre la velocidad en rpm en lugar de en rad/s. Las unidades no cuadran: W entre rpm no es N·m. El factor que falta es 2π/60 (o, dicho al revés, el par correcto es 9,55 veces mayor):

```python
print(round(par(7500, rad_s(1460)), 1), round(60 / (2 * math.pi), 2))  # => 49.1 9.55
```

El par correcto es 49,1 N·m. Un error así no es inocente: si con ese par se dimensiona un acoplamiento, una reductora o el límite de par de un variador, el sistema queda casi diez veces por debajo de lo necesario. Al revisar código o cálculos de motores, busca siempre dónde se convierten las rpm y comprueba las unidades de cada fórmula; una costumbre sana es usar rad/s en todo el código y convertir solo en la interfaz con el usuario.
</details>
