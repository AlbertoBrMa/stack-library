# Motores en las instalaciones

Un motor de inducción es, para la instalación que lo alimenta, una carga con tres manías. Al arrancar pide seis veces su corriente durante medio segundo, con un factor de potencia bajo, y la tensión de todo lo que cuelga del mismo cuadro lo nota. Si le falta una fase, sigue girando con más corriente en las otras dos y se calienta sin que nada parezca ir mal. Y si vuelve la tensión después de un corte, arranca solo, con lo que tenga enganchado al eje. Los capítulos 13 a 15 de *Máquinas eléctricas y accionamientos* explican el porqué dentro del motor; este capítulo lo mira desde el cuadro: la sección de su línea y el 125 % de la ITC-BT-47, qué aparato lo protege de qué, por qué un C10 puede disparar al arrancar, qué pasa cuando se funde un fusible, cuánto hunde la tensión cada forma de arrancar y qué añade un variador.

El ejemplo es el ventilador de extracción M1 del local comercial de referencia (capítulo 19), movido por el motor de inducción de referencia de *Máquinas*: 400 V en estrella, 4 kW, arranque directo con 46,3 A y 42,5 N·m. Cuelga del cuadro secundario de climatización y fuerza (CS1), en el almacén. Como en todo el libro, esto es para entender y calcular una instalación ya diseñada: elegir y montar los aparatos de un motor es trabajo de una empresa instaladora habilitada, con el proyecto que exija la ITC-BT-04.

## Lo que pide la ITC-BT-47

La ITC-BT-47 del Reglamento Electrotécnico para Baja Tensión (REBT), «Instalación de receptores. Motores», es corta y no ha cambiado desde 2002 (texto consolidado del BOE, comprobado en diciembre de 2026). El Ministerio no ha publicado Guía Técnica de Aplicación para ella (ni para la 44 y la 48 del capítulo 21), así que lo que sigue sale del texto del REBT, de las guías de la 19 y la 22 y de catálogos de fabricantes, y se dice en cada caso. Sus apartados, resumidos:

- **Condiciones generales (2).** Instalación según la norma UNE 20460 (hoy, la serie UNE-HD 60364), sin que se pueda tocar lo que gira y lejos de materiales combustibles.
- **Conductores (3).** Un solo motor: sección para el **125 %** de la intensidad a plena carga. Varios motores: el 125 % de la del mayor más el 100 % de las demás. Motores y otros receptores (**carga combinada**): la suma de los receptores más la de los motores calculada así.
- **Sobreintensidades (4).** Protección contra cortocircuitos y contra sobrecargas «en todas sus fases», y la de sobrecarga tiene que cubrir, en los trifásicos, **la falta de tensión en una de sus fases**. Con estrella-triángulo, protegido en las dos conexiones.
- **Falta de tensión (5).** Un dispositivo que corte la alimentación cuando el rearranque espontáneo al volver la tensión pueda provocar accidentes o dañar el motor. Puede proteger a varios motores de un mismo local si entre todos no pasan de 10 kW o si cada uno vuelve solo a su estado inicial de arranque.
- **Intensidad de arranque (6).** Limitarla cuando perjudique a la instalación o a otros receptores; conformidad de la distribuidora para motores de gran inercia, arranque lento, arranques frecuentes, frenado o inversión de marcha; y la tabla 1, que limita la relación entre la corriente de arranque y la de plena carga de los motores de más de 0,75 kW.

| Motores de alterna: potencia | Relación máxima arranque / plena carga |
|---|---|
| De 0,75 a 1,5 kW | 4,5 |
| De 1,5 a 5,0 kW | 3,0 |
| De 5,0 a 15,0 kW | 2,0 |
| Más de 15,0 kW | 1,5 |

La misma tabla da 2,5, 2,0 y 1,5 para los de continua, y el último párrafo del apartado deja a las distribuidoras prescindir de los límites «cuando las corrientes de arranque no perturben el funcionamiento de sus redes». Con el motor de referencia la cuenta es inmediata: 46,3/7,46 = 6,2, el doble de lo que admite la tabla para su potencia. Volveremos a ello con los números de la red.

## La sección: el 125 % y por qué

La intensidad a plena carga es la de la **placa**: 7,46 A para el motor de referencia con sus pérdidas en el hierro (capítulo 27 de *Máquinas*). El modelo sin hierro de los capítulos 13 y 14 de *Máquinas* da 7,32 A a 4 kW justos, la cifra que usa la tabla de cargas del local del capítulo 19; la diferencia, un 2 %, no cambia ninguna sección. La línea del motor es una manguera multiconductora RZ1-K (aislamiento XLPE), en tubo sobre la pared del almacén, 15 m desde el CS1. Las intensidades admisibles salen de la tabla A de la Guía Técnica de la ITC-BT-19 (edición de febrero de 2009, revisión 2), que reproduce la tabla A.52-1 bis de la UNE 20460-5-523 para cobre al aire a 40 °C:

```python
import cmath
import math

U, U0 = 400.0, 400 / math.sqrt(3)
I_PLACA = 7.46          # A, placa del motor de referencia (capítulo 27 de Máquinas)
I_ARRANQUE = 46.3       # A, arranque directo (capítulo 14 de Máquinas)

# Guía BT-19, tabla A: cobre, 40 °C, tres conductores cargados, XLPE
IZ_B2 = {1.5: 16, 2.5: 22, 4: 30, 6: 37}     # método B2: multiconductor en tubo (columna 7)
IZ_E = {1.5: 20, 2.5: 26.5, 4: 36, 6: 46}    # método E: sobre bandeja perforada (columna 10)

i_calculo = 1.25 * I_PLACA
print(f"{i_calculo:.2f} A")  # => 9.32 A
print(min(s for s, iz in IZ_B2.items() if iz >= i_calculo))  # => 1.5
```

Por calentamiento bastaría 1,5 mm². La pregunta interesante es de dónde sale el 125 %, porque no es el arranque. Medio segundo con 46,3 A es un pulso de calor que el cable, con una constante de tiempo térmica de varios minutos (capítulo 6), casi no ve:

```python
T_ARRANQUE = 0.58                  # s, el ventilador del capítulo 14 de Máquinas
arranques_por_hora = 10
i2t = arranques_por_hora * I_ARRANQUE**2 * T_ARRANQUE + I_PLACA**2 * 3600
print(f"{math.sqrt(i2t / 3600):.2f} A eficaces en una hora")  # => 7.69 A eficaces en una hora
```

Diez arranques por hora suben el calentamiento equivalente un 3 %. Lo que el 125 % cubre es **cómo se protege la línea contra sobrecargas**. En la línea de un motor, el automático de cabecera tiene que dejarlo arrancar, y quien vigila la sobrecarga no son las condiciones del capítulo 16 sino el **relé térmico**, ajustado a la placa. Según la tabla de la IEC 60947-4-1 que reproducen los catálogos de ABB y de Schneider Electric, no debe disparar con 1,05 veces su ajuste en dos horas, y debe disparar con 1,2 veces en menos de dos horas. Es decir: el cable puede llevar durante horas un 20 % más que la placa sin que nada abra:

```python
print(f"{1.20 * I_PLACA:.2f} A sin disparo durante horas, frente al 125 %: {i_calculo:.2f} A")  # => 8.95 A sin disparo durante horas, frente al 125 %: 9.32 A
```

Ese 20 %, más la tolerancia de la tensión y un pequeño desequilibrio entre fases, es lo que la regla redondea al 125 %: la condición para que el relé del motor proteja también el cable.

Aun así, la línea de M1 se hace de 2,5 mm²: con 1,5 mm², los 15 m de línea hunden la tensión en bornes del motor durante el arranque casi un 4 %, frente al 3 % con 2,5 mm² (apartado del arranque). Es una decisión de diseño, no una exigencia del REBT.

**Varios motores y carga combinada.** La línea que alimenta el CS1 desde el cuadro general lleva la bomba de calor *rooftop* C1 (15 kW, cos φ = 0,92), la unidad condensadora de la cámara R4 (3 kW, 0,85) y M1. El 3.3 de la ITC-BT-47 suma las otras cargas y el motor con su 125 %. La duda es qué cuenta como motor: los compresores de C1 y de R4 lo son, aunque vayan dentro de un equipo:

```python
def i_trifasica(p_kw, cos_phi):
    return p_kw * 1000 / (math.sqrt(3) * U * cos_phi)

i_c1, i_r4 = i_trifasica(15.0, 0.92), i_trifasica(3.0, 0.85)
print(f"C1 {i_c1:.2f} A, R4 {i_r4:.2f} A")  # => C1 23.53 A, R4 5.09 A
print(f"M1 como el mayor motor: {i_c1 + i_r4 + 1.25 * I_PLACA:.2f} A")  # => M1 como el mayor motor: 37.95 A
print(f"C1 como un solo motor: {1.25 * i_c1 + i_r4 + I_PLACA:.2f} A")  # => C1 como un solo motor: 41.97 A
```

Con 40 A de automático en la cabecera del CS1, la primera lectura cabe y la segunda no. La salida está en la hoja de datos: un *rooftop* con dos compresores de la mitad de potencia no tiene un «motor de 15 kW», y el fabricante da la intensidad máxima de funcionamiento del conjunto, que es la que se usa. Es el detalle que una hoja de cálculo generada por IA resuelve en silencio con un cos φ inventado: si revisas una, busca de dónde sale cada corriente de motor.

## Tres funciones de protección y tres formas de cumplirlas

La ITC-BT-47 pide tres cosas distintas, que pueden estar en uno, dos o tres aparatos:

1. **Cortocircuito**: cortar en milisegundos miles de amperios, sin disparar con los 46 A del arranque. Lo hace un disparador magnético o un fusible.
2. **Sobrecarga**: imitar el calentamiento del motor y abrir con un 20 % de exceso sostenido, pero no con un arranque de medio segundo. Lo hace un relé térmico (un bimetal por fase) o un modelo electrónico I²t.
3. **Falta de fase**: disparar deprisa si una fase desaparece, aunque la corriente de las otras dos no sea muy alta. Lo hace el mismo relé térmico, si tiene **sensibilidad a la falta de fase** (un mecanismo diferencial que compara los tres bimetales).

A eso se suma la **maniobra**, que en un motor que arranca y para muchas veces es un **contactor**: un interruptor con bobina, pensado para cientos de miles de maniobras. Su bobina cae si falta la tensión, y eso, con un pulsador de marcha que hay que volver a apretar, cumple de paso el apartado 5 de la ITC-BT-47. Las tres soluciones habituales:

![Esquema unifilar con tres salidas de motor que cuelgan de la barra del cuadro CS1, a 400 V. A la izquierda, guardamotor (interruptor automático con disparo magnético y térmico regulable, sensible a la falta de fase) seguido de contactor y del motor M de 4 kW. En el centro, interruptor automático de curva D, contactor, relé térmico y motor. A la derecha, fusibles aM, contactor, relé térmico y motor. Debajo de cada salida, qué aparato hace cada función: cortocircuito, sobrecarga y falta de fase, y maniobra.](figures/20-motor-feeders.svg "Las mismas tres funciones en tres combinaciones de aparatos")

- **Guardamotor y contactor.** El guardamotor es un interruptor automático para motores (UNE-EN 60947-2 y 60947-4-1) con el disparo térmico regulable y sensible a la falta de fase, y el magnético fijo a unas 13 veces el extremo superior de su rango. Un modelo de catálogo de 6 a 10 A, el TeSys GV2ME14 de Schneider Electric, dispara en magnético a 138 A según su hoja de datos.
- **Automático, contactor y relé térmico.** El automático, de curva D o de uso para motores, solo hace de protección contra cortocircuitos; el relé térmico, montado debajo del contactor, hace la sobrecarga y la falta de fase y abre el contactor.
- **Fusibles aM, contactor y relé térmico.** Los fusibles de **acompañamiento de motor** (aM; capítulo 16) solo cortan desde unas cuantas veces su intensidad asignada, así que dejan pasar el arranque y necesitan el relé térmico para las sobrecargas. Su punto débil es que se funden de uno en uno: precisamente la falta de fase.

Lo que un cortocircuito le haga al contactor y al relé lo fija la **coordinación** de la IEC 60947-4-1, en tablas de asociaciones probadas del fabricante: en la de **tipo 1** el arrancador puede quedar inservible (sin peligro para nadie); en la de **tipo 2** debe seguir funcionando.

## Por qué el automático salta al arrancar

Los 46,3 A eficaces durante 0,58 s los ve el térmico; los primeros milisegundos, el magnético, y ahí la corriente no es simétrica: aparece una componente continua que decae con la constante X/R del motor parado, como en un cortocircuito (capítulo 13 de *Sistemas eléctricos de potencia*). Con el circuito equivalente del motor de referencia y el factor κ de la IEC 60909 (capítulo 16 de *Sistemas eléctricos de potencia*), que vale igual para cualquier circuito RL:

```python
R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0      # motor de referencia, Ω por fase


def z_motor(s):
    z2, zm = complex(R2 / s, X2), complex(0, XM)
    return complex(R1, X1) + z2 * zm / (z2 + zm)


z_arr = z_motor(1.0)
cos_arr = math.cos(cmath.phase(z_arr))
x_r = z_arr.imag / z_arr.real
kappa = 1.02 + 0.98 * math.exp(-3 / x_r)
pico = kappa * math.sqrt(2) * abs(U0 / z_arr)
print(f"cos φ = {cos_arr:.3f}, X/R = {x_r:.2f}, κ = {kappa:.3f}, pico = {pico:.1f} A")  # => cos φ = 0.489, X/R = 1.79, κ = 1.203, pico = 78.7 A
```

Un pico de 78,7 A en el primer semiciclo, como cota baja: el circuito equivalente de régimen permanente no recoge el transitorio del flujo del rotor, que puede añadir algo más (capítulo 14 de *Máquinas*). Los disparadores magnéticos de los automáticos modulares tienen sus bandas en la Guía Técnica de la ITC-BT-22: curva B, de 3 a 5 veces In; C, de 5 a 10; D, de 10 a 20. Comparando el pico con el de una senoidal del límite inferior de la banda (el magnético responde al valor instantáneo):

```python
BANDAS = {"B": 3, "C": 5, "D": 10}           # límite inferior del magnético, en veces In
for curva, k in BANDAS.items():
    for i_n in (10, 16):
        umbral = math.sqrt(2) * k * i_n
        veredicto = "puede disparar" if pico > umbral else "aguanta"
        print(f"{curva}{i_n}: umbral de pico {umbral:5.1f} A -> {veredicto}")
print(f"guardamotor 138 A: umbral de pico {math.sqrt(2) * 138:.0f} A")  # => guardamotor 138 A: umbral de pico 195 A
```

```text
B10: umbral de pico  42.4 A -> puede disparar
B16: umbral de pico  67.9 A -> puede disparar
C10: umbral de pico  70.7 A -> puede disparar
C16: umbral de pico 113.1 A -> aguanta
D10: umbral de pico 141.4 A -> aguanta
D16: umbral de pico 226.3 A -> aguanta
```

El C10, el más habitual, cae en la zona de disparo: es el «salta a veces al arrancar» de tantos compresores, que depende del instante de la onda en que cierra el contactor y por eso parece aleatorio. La solución no es subir el calibre, sino separar funciones: curva D o guardamotor para el cortocircuito y relé térmico para la sobrecarga.

La figura pone todo en el plano tiempo-corriente: la trayectoria del arranque (la corriente baja a medida que el motor coge velocidad), la curva de un relé térmico de clase 10 ajustado a 7,46 A, el magnético del guardamotor y la banda de un C10:

![Gráfica doble logarítmica del tiempo, de 0,01 a 10.000 s, frente a la corriente, de 5 a 1000 A. Una curva gris descendente es el relé térmico de clase 10 ajustado a 7,46 A, en su forma ilustrativa: asíntota vertical cerca de 7,8 A, unos 220 s con 1,5 veces el ajuste y unos 7 s con 7,2 veces. A 138 A cae verticalmente hasta 0,01 s: el magnético del guardamotor. En azul, la trayectoria del arranque directo del motor de referencia con el ventilador: arranca en 46,3 A, se mantiene por encima de 40 A casi medio segundo y baja hacia 7,3 A al llegar a la velocidad de régimen hacia 0,6 s; queda a la izquierda y por debajo de la curva del térmico. Una franja amarilla vertical entre 50 y 100 A marca la banda magnética de un automático de curva C de 10 A, que la trayectoria del arranque casi toca.](figures/20-start-trip.svg "El arranque tiene que pasar por debajo del térmico y a la izquierda del magnético")

La curva del térmico es un modelo ilustrativo de clase 10 (cada fabricante publica la suya). Si el ventilador tardara 8 s en arrancar, la clase 10 dispararía: haría falta clase 20 o 30 (capítulo 27 de *Máquinas*).

**El magnético tiene que ver la falta mínima**: dos fases en bornes del motor, red en su mínimo y cables calientes. Con la red de baja tensión de referencia (capítulo 3: el centro de transformación de 630 kVA y 150 m de cable de aluminio de 240 mm² hasta la caja de seccionamiento), con la derivación individual del local (25 mm², 20 m) y la línea del CS1 (10 mm², 25 m) que dimensiona el capítulo 19, todo a 90 °C:

```python
GAMMA_90 = {"Cu": 44.0}                        # m/(Ω·mm²), Guía BT anexo 2, tabla 3
X_CABLE = 0.08e-3                              # Ω/m, valor típico de un cable de BT


def tramo(longitud, seccion):
    return complex(longitud / (GAMMA_90["Cu"] * seccion), X_CABLE * longitud)


Z_RED = complex(0.003809, 0.012660) + 0.150 * complex(0.160, 0.085)   # CT y red de BT (90 °C)
Z_CS1 = Z_RED + tramo(20, 25) + tramo(25, 10)
z_bornes = Z_CS1 + tramo(15, 2.5)
ik2_min = 0.95 * U / (2 * abs(z_bornes))
print(f"Ik2 mínima en bornes: {ik2_min:.0f} A")  # => Ik2 mínima en bornes: 788 A
```

788 A frente a 138 A: sobra (la longitud máxima protegida del capítulo 16 no limita aquí).

## La falta de fase

Un fusible fundido, un borne flojo, un polo del contactor quemado: el motor que pierde una fase girando sigue girando, monofásico, con más corriente en las dos fases que quedan (capítulo 15 de *Máquinas*, que lo resuelve con componentes simétricas). La pregunta de la instalación es si la protección se entera. Con el ventilador, el par de la carga baja con el cuadrado de la velocidad, pero el motor puede estar trabajando a cualquier fracción de su par nominal; el mismo cálculo del capítulo 15 de *Máquinas*, buscando el deslizamiento en el que el motor da el par de la carga con tres fases y con dos:

```python
W_S = 2 * math.pi * 50 / 2


def fase(s):
    z2, zm = complex(R2 / s, X2), complex(0, XM)
    return z_motor(s), zm / (z2 + zm)


def trifasico(s):
    z, k = fase(s)
    i = U0 / z
    return abs(i), 3 * abs(i * k) ** 2 * R2 / s / W_S


def sin_una_fase(s):
    z_d, k_d = fase(s)
    z_i, k_i = fase(2 - s)
    i = abs(U / (z_d + z_i))
    i_sec = i / math.sqrt(3)
    par = 3 * ((i_sec * abs(k_d)) ** 2 * R2 / s - (i_sec * abs(k_i)) ** 2 * R2 / (2 - s)) / W_S
    return i, par


def deslizamiento(modelo, par_carga):
    bajo, alto = 1e-4, 0.2
    for _ in range(60):
        s = (bajo + alto) / 2
        bajo, alto = (bajo, s) if modelo(s)[1] > par_carga else (s, alto)
    return s


I_NOMINAL, PAR_NOMINAL = trifasico(0.0337)
for carga in (1.0, 0.8, 0.6, 0.5, 0.4):
    i3 = trifasico(deslizamiento(trifasico, carga * PAR_NOMINAL))[0]
    i2 = sin_una_fase(deslizamiento(sin_una_fase, carga * PAR_NOMINAL))[0]
    print(f"carga {carga:.0%}: {i3:4.2f} A con tres fases, {i2:5.2f} A con dos "
          f"({i2 / I_PLACA:.2f} veces el ajuste); cobre de esos devanados ×{(i2 / I_NOMINAL) ** 2:.2f}")
```

```text
carga 100%: 7.32 A con tres fases, 14.96 A con dos (2.01 veces el ajuste); cobre de esos devanados ×4.17
carga 80%: 6.06 A con tres fases, 11.64 A con dos (1.56 veces el ajuste); cobre de esos devanados ×2.53
carga 60%: 4.92 A con tres fases,  8.97 A con dos (1.20 veces el ajuste); cobre de esos devanados ×1.50
carga 50%: 4.40 A con tres fases,  7.84 A con dos (1.05 veces el ajuste); cobre de esos devanados ×1.15
carga 40%: 3.94 A con tres fases,  6.85 A con dos (0.92 veces el ajuste); cobre de esos devanados ×0.88
```

A plena carga, la corriente se duplica y cualquier relé dispara en un par de minutos. El problema está en medio: al 60 % de carga, las fases sanas llevan 1,2 veces el ajuste, donde el relé **puede tardar hasta dos horas**, mientras los devanados que conducen se calientan un 50 % más que a plena carga y el rotor recibe la corriente de secuencia inversa. Al 50 %, 1,05 veces: no dispara nunca, y el motor se degrada durante semanas. El relé con **sensibilidad a la falta de fase** compara las tres corrientes y, si una cae a cero, dispara con mucha menos corriente. Por eso la ITC-BT-47 pide que la protección contra sobrecargas «cubra» la falta de fase: un relé que solo mide corriente no la cubre en todo el rango de cargas.

En triángulo el reparto es peor: el devanado que queda entre las dos fases sanas lleva unos dos tercios de la corriente de línea, y el relé, que mide la de línea, no lo ve.

## Cuando vuelve la tensión

El apartado 5 se cumple casi siempre con el contactor: su bobina, alimentada con un pulsador de marcha y un contacto de autorretención, suelta si falta la tensión, y al volver el motor no arranca hasta que alguien apriete el pulsador. Un guardamotor sin contactor se queda cerrado; necesita una **bobina de mínima tensión**.

Un ventilador gobernado por un termostato o un PLC, o un variador con **rearranque automático**, arranca solo. La ITC-BT-47 lo admite siempre que quede «excluida la posibilidad de un accidente»: un extractor en el techo de un almacén, probablemente sí; una máquina con partes accesibles, no (y ahí entran las normas de seguridad de máquinas, fuera de este libro). La pregunta para cada motor es literal: ¿qué pasa si vuelve la luz a las tres de la madrugada?

## El arranque visto desde la instalación

Con la tabla 1, el motor de referencia (6,2 veces) no podría arrancar en directo. La distribuidora puede prescindir del límite si el arranque no perturba su red, y el criterio físico es la **caída de tensión** donde hay otros receptores; con un cos φ de 0,49, la reactancia cuenta. La caída en un punto de impedancia Z = R + jX aguas arriba, con la fórmula aproximada del capítulo 7:

```python
def caida(z, i, cos_phi):
    """Caída de tensión trifásica en %, con la corriente i y su cos φ por la impedancia z."""
    sen_phi = math.sqrt(1 - cos_phi**2)
    return 100 * math.sqrt(3) * i * (z.real * cos_phi + z.imag * sen_phi) / U


Z_CGMP = Z_RED + tramo(20, 16)
puntos = {"cuadro general": Z_CGMP, "CS1": Z_CS1, "bornes 2,5 mm²": z_bornes,
          "bornes 1,5 mm²": Z_CS1 + tramo(15, 1.5)}
arranques = {"directo": (I_ARRANQUE, cos_arr), "arrancador suave a 3·In": (3 * I_PLACA, cos_arr),
             "variador": (I_PLACA, 0.95)}
for nombre, (i, cos_phi) in arranques.items():
    print(f"{nombre:>24}: " + ", ".join(f"{p} {caida(z, i, cos_phi):.2f} %" for p, z in puntos.items()))
```

```text
                 directo: cuadro general 1.02 %, CS1 1.61 %, bornes 2,5 mm² 2.97 %, bornes 1,5 mm² 3.86 %
 arrancador suave a 3·In: cuadro general 0.49 %, CS1 0.78 %, bornes 2,5 mm² 1.44 %, bornes 1,5 mm² 1.87 %
                variador: cuadro general 0.20 %, CS1 0.38 %, bornes 2,5 mm² 0.80 %, bornes 1,5 mm² 1.07 %
```

Con un transformador de 630 kVA a 150 m, el arranque directo hunde el cuadro general un 1 %: un parpadeo de las luces (flicker si se repite a menudo; capítulo 26 de *Sistemas eléctricos de potencia*), sin perturbar a nadie más. Es el caso en que la distribuidora puede aceptar el arranque directo. Con una red débil o un grupo electrógeno, la caída crece en proporción (el ejercicio 3).

- **Estrella-triángulo**: no se puede con este motor, que es de 400 V en estrella; haría falta un devanado de 400 V en triángulo (placa 690 V Y / 400 V Δ; capítulos 14 y 27 de *Máquinas*).
- **Arrancador suave**: limita la corriente a 3·In recortando la tensión con tiristores; cumple la tabla, pero el par baja con el cuadrado de la tensión (al 23 % del de arranque directo), así que solo vale para cargas que piden poco par al principio, como el ventilador.
- **Variador de frecuencia**: arranca con la corriente nominal y todo el par (capítulo 22 de *Máquinas*) y regula el caudal, que es donde está el ahorro. Del lado de la red, en cambio, es un rectificador.

## El variador, visto desde la red

Un variador tiene un rectificador de seis diodos que carga el bus de continua y un inversor (capítulo 21 de *Máquinas*). El capítulo 26 de *Sistemas eléctricos de potencia* calcula los armónicos de un rectificador de seis pulsos ideal, con una bobina tan grande que la corriente de cada fase son bloques de 120°: THD del 31 %. Un variador pequeño real no tiene esa bobina; tiene solo el condensador, y la corriente sale a dos picos estrechos por semiciclo. La simulación del puente con un bus de 470 µF y una carga de unos 4,5 kW, alimentado desde la impedancia de la red del CS1, sin reactancia y con una reactancia de línea de 3 mH por fase (alrededor del 3 % para este variador):

```spice
Rectificador de un variador de 4 kW: sin reactancia y con 3 mH por fase
.model DREC D(IS=7n N=1.9 RS=10m CJO=60p M=0.33 VJ=0.5 BV=1600 IBV=5u)
.subckt PUENTE a b c params: l=1u rl=1m
La a a1 {l}
Ra1 a1 a2 {rl}
Lb b b1 {l}
Rb1 b1 b2 {rl}
Lc c c1 {l}
Rc1 c1 c2 {rl}
D1 a2 p DREC
D2 b2 p DREC
D3 c2 p DREC
D4 m a2 DREC
D5 m b2 DREC
D6 m c2 DREC
Cdc p m 470u
Rcarga p m 65
Rp p 0 10meg
Rm m 0 10meg
Rfa a2 0 100k
Rfb b2 0 100k
Rfc c2 0 100k
.ends
.options method=gear
.ic v(x1.p)=270 v(x1.m)=-270 v(x2.p)=270 v(x2.m)=-270
Va a 0 sin(0 325.3 50 0 0 0)
Vb b 0 sin(0 325.3 50 0 0 -120)
Vc c 0 sin(0 325.3 50 0 0 120)
Ra a a3 0.11
Rb b b3 0.11
Rc c c3 0.11
Vs1 a3 s1 0
Vs2 a3 s2 0
X1 s1 b3 c3 PUENTE l=20u
X2 s2 b3 c3 PUENTE l=3m rl=0.1
.control
set nfreqs=14
tran 20u 1 0.8 20u
meas tran i_sin rms i(Vs1) from=0.9 to=1
meas tran i_con rms i(Vs2) from=0.9 to=1
meas tran pico_sin max i(Vs1) from=0.9 to=1
meas tran pico_con max i(Vs2) from=0.9 to=1
fourier 50 i(Vs1)
let h = fourier11[1]
let thd_sin = 100*sqrt(h[5]^2+h[7]^2+h[11]^2+h[13]^2)/h[1]
let i1_sin = h[1]/sqrt(2)
fourier 50 i(Vs2)
let g = fourier21[1]
let thd_con = 100*sqrt(g[5]^2+g[7]^2+g[11]^2+g[13]^2)/g[1]
let i1_con = g[1]/sqrt(2)
print i_sin  $ => 12,0 A ±3 %
print i1_sin  $ => 6,8 A ±3 %
print pico_sin  $ => 38,7 A ±5 %
print thd_sin  $ => 136 ±5 %
print i_con  $ => 7,0 A ±3 %
print i1_con  $ => 6,35 A ±3 %
print pico_con  $ => 11,9 A ±5 %
print thd_con  $ => 45,5 ±5 %
.endc
.end
```

Sin reactancia, 12,0 A eficaces para 6,8 A de fundamental: una distorsión (del 5.º al 13.º) del 136 % y picos de 39 A. Con la reactancia, 7,0 A para 6,35 A (también baja un poco la tensión del bus, y con ella la potencia de esta carga resistiva), un 45 % y picos de 12 A. Tres consecuencias:

- La línea del variador se dimensiona con la **corriente de entrada** de su hoja de datos, que ya incluye los armónicos; el 125 % vale para la línea entre el variador y el motor.
- Sin reactancia, buena parte de la corriente eficaz son armónicos 5 y 7: no suben el neutro, pero calientan el transformador y, con condensadores cerca, pueden resonar (capítulo 21).
- El **diferencial** ve dos cosas nuevas: una falta a tierra en el bus de continua produce una corriente de defecto **continua lisa**, que ciega a uno de tipo AC o A (un variador trifásico pide tipo B; capítulo 12), y los condensadores del filtro EMC y la capacidad del cable del motor dejan pasar fugas que pueden disparar uno de 30 mA sin defecto. El manual del variador da la fuga y el diferencial que admite; el capítulo 19 elige el del CS1.

## Con el ordenador

La tabla 1 de la ITC-BT-47 no dice nada de la red; la caída de tensión sí. Calcula cuánta impedancia de red, en el cuadro general del local, haría que el arranque directo de M1 hundiera esa barra un 3 %, y a qué potencia de cortocircuito trifásica corresponde. Supón que la red mantiene la proporción X/R de la de referencia en el cuadro general.

```python
def escala_para_caida(objetivo):
    """Factor por el que hay que multiplicar Z_CGMP para que el arranque directo dé `objetivo` %."""
    return objetivo / caida(Z_CGMP, I_ARRANQUE, cos_arr)


k = escala_para_caida(3.0)
z_debil = Z_CGMP * k
s_cc = U**2 / abs(z_debil) / 1e6
print(f"×{k:.2f}: |Z| = {abs(z_debil) * 1000:.0f} mΩ, Scc = {s_cc:.2f} MVA")  # => ×2.93: |Z| = 183 mΩ, Scc = 0.88 MVA
print(f"en el punto de referencia: Scc = {U**2 / abs(Z_CGMP) / 1e6:.2f} MVA")  # => en el punto de referencia: Scc = 2.57 MVA
```

Con unas tres veces la impedancia de referencia, menos de 1 MVA de cortocircuito, el arranque de 4 kW ya hunde un 3 % la barra de las luces: es el orden de un transformador rural pequeño con una línea aérea larga, o de un grupo electrógeno. Ahí la tabla 1 tiene todo el sentido. Lo que manda, como en el capítulo 26 de *Sistemas eléctricos de potencia*, es la potencia de cortocircuito frente a la de arranque del motor (√3·400·46,3 = 32 kVA).

## Avería

Una tienda tiene un extractor de 4 kW como M1, alimentado con fusibles aM de 16 A, contactor y un relé térmico antiguo, sin sensibilidad a la falta de fase, ajustado a 9 A «porque a 7,5 saltaba en verano». Una tarde de tormenta se funde un fusible. El extractor sigue sonando, algo más fuerte; en la ficha de mantenimiento, el ventilador trabaja en invierno a media velocidad, con compuertas que lo dejan al 50 o 60 % del par nominal. Tres semanas después, el motor se quema. ¿Por qué no actuó ninguna protección?

<details class="ej" markdown="1">
<summary>Solución</summary>

La tabla de la falta de fase lo explica. Con dos fases y el 60 % del par, las fases sanas llevan 8,97 A; con el 50 %, 7,84 A. El relé está ajustado a 9 A: en el primer caso, justo en su ajuste (0,997 veces), y en el segundo por debajo. No dispara nunca. Mientras, los devanados que conducen tienen 1,5 y 1,15 veces las pérdidas en el cobre de plena carga y el rotor recibe la secuencia inversa: el aislamiento envejece deprisa (cada 10 K de más, la mitad de vida; capítulo 27 de *Máquinas*) y acaba en un cortocircuito entre espiras.

Hay tres errores encadenados: el ajuste a 9 A, un 21 % sobre la placa (había que averiguar por qué saltaba en verano: cuadro caliente, tensión baja, ventilador sucio); un relé sin sensibilidad a la falta de fase, que no cumple el apartado 4 en todo el rango de cargas; y unos fusibles aM, que se funden de uno en uno. Lo que tendría que decir la memoria técnica: relé con sensibilidad a la falta de fase ajustado a la placa, o un guardamotor.
</details>

## Resumen

- La ITC-BT-47 pide sección para el 125 % de la corriente de placa (el 125 % del mayor motor más el resto en varios motores), protección contra cortocircuitos y sobrecargas en todas las fases que cubra la falta de fase, protección contra el rearranque al volver la tensión y, para motores de más de 0,75 kW, limitar la relación arranque/plena carga (3,0 entre 1,5 y 5 kW), salvo que la distribuidora lo dispense.
- El 125 % no es por el calor del arranque: es el margen que necesita el cable porque lo protege contra sobrecargas el relé del motor, que tolera un 20 % de exceso durante horas.
- Las funciones de cortocircuito, sobrecarga, falta de fase y maniobra se reparten entre guardamotor, automático o fusibles aM, relé térmico y contactor; la coordinación de tipo 1 o 2 de la IEC 60947-4-1 sale de las tablas del fabricante.
- El primer semiciclo del arranque tiene un pico asimétrico (78,7 A con el motor de referencia): un automático de curva B o un C10 pueden disparar; curva D o guardamotor para el cortocircuito y térmico para la sobrecarga.
- Con una fase perdida y carga parcial, la corriente de las fases sanas puede quedar por debajo del ajuste del relé mientras los devanados se calientan: hace falta sensibilidad a la falta de fase.
- La caída del arranque depende de la potencia de cortocircuito: un 1 % en el local de referencia, un 3 % con un tercio de esa potencia. El arrancador suave limita la corriente a costa del par; el variador no, pero es un rectificador (hasta 1,8 veces la fundamental en eficaz) que pide diferencial de tipo B.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice que el 125 % de la ITC-BT-47 sirve para que el cable aguante el arranque. ¿Qué le contestas, con números?</summary>

Que el arranque casi no calienta el cable: 46,3 A durante 0,58 s son 1243 A²s, y repartidos en una hora con diez arranques suben la corriente eficaz equivalente de 7,46 a 7,69 A, un 3 %. Lo que el 125 % cubre es la protección contra sobrecargas: la hace el relé térmico ajustado a la placa, que la IEC 60947-4-1 (según los catálogos) deja sin disparar hasta 1,2 veces el ajuste durante dos horas. El cable tiene que aguantar esos 8,95 A indefinidamente, más la tolerancia de tensión y el desequilibrio: la regla lo redondea a 9,32 A.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula el pico del primer semiciclo de un motor de 4 kW cuyo cos φ de arranque fuese 0,30 en lugar de 0,49, con la misma corriente eficaz de arranque. ¿Aguantaría un C16?</summary>

```python
x_r_2 = math.tan(math.acos(0.30))
kappa_2 = 1.02 + 0.98 * math.exp(-3 / x_r_2)
pico_2 = kappa_2 * math.sqrt(2) * I_ARRANQUE
print(f"X/R = {x_r_2:.2f}, κ = {kappa_2:.3f}, pico = {pico_2:.1f} A")  # => X/R = 3.18, κ = 1.401, pico = 91.8 A
```

Un X/R mayor alarga la componente continua: κ sube de 1,20 a 1,40 y el pico, de 78,7 a 91,8 A. El C16, con su umbral de pico en √2·80 = 113 A, aguanta con menos margen. Los motores de alto rendimiento (IE3, IE4), con menos resistencia, arrancan más asimétricos: por eso, al cambiar un motor viejo por uno eficiente, a veces salta un automático que nunca saltaba.
</details>

<details class="ej" markdown="1">
<summary>3. El local tiene un grupo electrógeno de emergencia cuya impedancia, vista desde el cuadro general, es de 0,5 Ω con X/R = 5 (un valor de ejemplo para un grupo de unos 30 kVA en el instante del arranque). ¿Cuánto hundiría el arranque directo de M1 la tensión de ese cuadro? ¿Y con un arrancador suave a 3·In?</summary>

```python
z_grupo = 0.5 * complex(1, 5) / abs(complex(1, 5))
print(f"directo: {caida(z_grupo, I_ARRANQUE, cos_arr):.1f} %")  # => directo: 9.5 %
print(f"suave: {caida(z_grupo, 3 * I_PLACA, cos_arr):.1f} %")  # => suave: 4.6 %
```

Un 9,5 % con el arranque directo: las luminarias parpadean, algún equipo puede reiniciarse y el par de arranque baja un 18 %. Con el arrancador suave, menos de la mitad. Es el caso que la tabla 1 tiene en mente: con grupo electrógeno, arrancador suave o variador, o un grupo dimensionado para el arranque.
</details>
