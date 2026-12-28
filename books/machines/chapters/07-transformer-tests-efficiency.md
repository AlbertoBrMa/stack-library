# Ensayos y rendimiento del transformador

El circuito equivalente del capítulo 6 tiene cuatro componentes que importan (Rfe y Xm en la rama magnetizante; Rcc y Xcc en serie) y ninguno se puede medir con un óhmetro: Rfe no es una resistencia que exista, sino la forma de representar las pérdidas del hierro, y Xm depende de cuánto se sature el núcleo. Lo que sí se puede hacer es poner el transformador en dos situaciones extremas en las que cada mitad del circuito se vuelva despreciable frente a la otra, y medir tensión, corriente y potencia. Son el **ensayo de vacío** y el **ensayo de cortocircuito**, los que hace el fabricante con cada transformador antes de que salga de fábrica y cuyos resultados vienen en su protocolo de ensayos.

En este capítulo harás esos ensayos con números de un **transformador de distribución** real (los de los centros de transformación que alimentan un barrio), los convertirás en el circuito equivalente, y con él calcularás el rendimiento, la caída de tensión y la corriente de cortocircuito. Verás también por qué el reglamento europeo de diseño ecológico vigila sobre todo las pérdidas en vacío, y harás el ensayo de cortocircuito del transformador de referencia en la mesa, desde el generador de funciones.

## El transformador de distribución del ejemplo

Los centros de transformación que bajan la media tensión (en España, típicamente 15 o 20 kV) a los 400 V de la baja tensión usan transformadores de unos cientos de kilovoltamperios. El del ejemplo es de **400 kVA, 20 kV / 400 V, conexión Dyn11** (triángulo en media, estrella con neutro en baja; el capítulo 8 explica qué significa el 11), sumergido en aceite. Sus datos:

| Dato | Valor | De dónde sale |
|---|---|---|
| Potencia y tensiones | 400 kVA, 20 kV / 400 V, 50 Hz | placa |
| Pérdidas en vacío P0 | 387 W | máximo del Reglamento (UE) 548/2014 desde julio de 2021 (nivel 2) |
| Pérdidas en carga Pk (a 75 °C) | 3.250 W | máximo del mismo reglamento, nivel 2 |
| Tensión de cortocircuito uk | 4 % | mínimo recomendado por la IEC 60076-5 hasta 630 kVA, y valor habitual |
| Corriente de vacío I0 | 1 % de la nominal | **hipótesis del ejemplo**: cada fabricante da la suya |

Las pérdidas son las máximas que el Reglamento (UE) 548/2014 permite desde el 1 de julio de 2021 a un transformador de 400 kVA sumergido en líquido con un devanado de hasta 24 kV y el otro de hasta 1,1 kV (su tabla I.1: nivel Ak para las pérdidas en carga y A0 − 10 % para las de vacío). Un transformador real que se instale hoy en la UE tiene esas o menos.

Como es trifásico y equilibrado, todo se calcula **por fase**, con el equivalente en estrella (capítulo 4): tensión de fase la de línea entre √3, y la potencia de una fase, un tercio de la total. Las corrientes nominales:

```python
import math, cmath

S_n = 400e3                     # VA
U_at, U_bt = 20e3, 400.0        # tensiones de línea, V
P0, Pk, uk, i0 = 387.0, 3250.0, 0.04, 0.01

I_at = S_n / (math.sqrt(3) * U_at)
I_bt = S_n / (math.sqrt(3) * U_bt)
print(round(I_at, 2), round(I_bt, 1))  # => 11.55 577.4
```

11,5 A en media tensión y 577 A en baja: la misma potencia, con corrientes en la proporción inversa a las tensiones.

## El ensayo de vacío

**Qué se hace.** Se alimenta un devanado a su tensión nominal y frecuencia nominal, con el otro abierto, y se miden la tensión, la corriente y la potencia activa (con un vatímetro, o hoy con un analizador de potencia que hace lo mismo con muestras). En los transformadores de distribución se alimenta el lado de **baja**, porque es más fácil tener una fuente de 400 V que una de 20 kV; el lado de media queda en vacío, **a 20 kV**, y por eso este ensayo se hace en un laboratorio con las medidas de seguridad de la alta tensión. Es exactamente lo que tú **no** harás con el transformador de referencia: alimentarlo por el lado de pocas espiras levanta la tensión nominal del otro.

![Esquema eléctrico de los dos ensayos de un transformador, uno encima del otro. Arriba, el ensayo de vacío: una fuente alterna de tensión nominal alimenta el devanado de baja tensión a través de un amperímetro A que mide I0 y de la bobina de corriente de un vatímetro W que mide P0; un voltímetro V mide la tensión aplicada; el devanado de alta tensión queda abierto. Abajo, el ensayo de cortocircuito: una fuente alterna regulable alimenta el devanado de alta tensión a través del amperímetro y el vatímetro, con el voltímetro midiendo la tensión aplicada Vcc, y el devanado de baja tensión está unido en cortocircuito por un conductor grueso.](figures/07-tests.svg "Los dos ensayos: en vacío, alimentando un devanado a su tensión nominal; en cortocircuito, el otro devanado puenteado y la corriente nominal")

**Por qué mide la rama magnetizante.** Sin carga, por el devanado solo circula la corriente de vacío, el 1 % de la nominal. La caída en R1 y Xd1 con esa corriente es despreciable, y las pérdidas en el cobre, I0²·R1, son una diezmilésima de las de plena carga. Así que **casi toda la potencia que entra son pérdidas en el hierro**, y la tensión aplicada está entera sobre la rama magnetizante. De la potencia sale Rfe, y de la corriente que no está en fase con la tensión, Xm:

```python
U_f = U_bt / math.sqrt(3)        # tensión de fase en baja (estrella), V
I0 = i0 * I_bt                   # corriente de vacío, A
P0_f = P0 / 3                    # pérdidas en vacío de una fase, W

R_fe = U_f ** 2 / P0_f
I_fe = U_f / R_fe                # componente en fase con la tensión
I_m = math.sqrt(I0 ** 2 - I_fe ** 2)
X_m = U_f / I_m
print(round(U_f, 1), round(I0, 2), round(P0_f))  # => 230.9 5.77 129
print(round(R_fe), round(X_m, 1))  # => 413 40.2
print(round(P0_f / (U_f * I0), 3))  # => 0.097
```

Vistos desde el lado de baja, en estrella, Rfe = 413 Ω y Xm = 40,2 Ω por fase. El factor de potencia en vacío es 0,097: la corriente de vacío es casi toda magnetizante, como en el capítulo 6. Y la comprobación de que las pérdidas en el cobre no estropean la medida: I0²·R1 con la resistencia del devanado de baja (que sale del ensayo siguiente, la mitad de la de cortocircuito, unos 1,6 mΩ por fase) son 0,05 W de 129 W.

!!! nota "La corriente de vacío no es senoidal"
    Los amperímetros y analizadores de verdad miden el valor eficaz de una corriente con mucho tercer armónico (capítulo 6). La potencia activa no se ve afectada, porque la tensión es senoidal y los armónicos de corriente no hacen potencia media con ella, pero Xm calculada así representa la corriente eficaz total, no solo la fundamental. Para este modelo, con un núcleo que trabaja cerca del codo, no hay una Xm «exacta»: es la mejor línea recta que pasa por el punto de trabajo.

## El ensayo de cortocircuito

**Qué se hace.** Se puentea un devanado con un conductor grueso (en los de distribución, el de baja) y se alimenta el otro con una tensión que se va subiendo desde cero hasta que circula la **corriente nominal**. Esa tensión es pequeña: el 4 % de la nominal, 800 V en un devanado de 20 kV. Se miden tensión, corriente y potencia.

**Por qué mide la rama serie.** Con el 4 % de la tensión, el flujo del núcleo es el 4 % del nominal (capítulo 6: la tensión fija el flujo), y las pérdidas en el hierro, que van aproximadamente con el cuadrado de la inducción, son unas seiscientas veces menores que en vacío. La corriente magnetizante también es despreciable. Así que **toda la potencia que entra son pérdidas en el cobre** con la corriente nominal, y toda la tensión cae en Zcc:

```python
U_f_at = U_at / math.sqrt(3)            # tensión de fase en media (estrella equivalente), V
Z_cc = uk * U_f_at / I_at
R_cc = (Pk / 3) / I_at ** 2
X_cc = math.sqrt(Z_cc ** 2 - R_cc ** 2)
print(round(uk * U_at), round(Z_cc, 1))  # => 800 40.0
print(round(R_cc, 2), round(X_cc, 2))  # => 8.12 39.17
print(round(Pk / S_n * 100, 4), round(X_cc / Z_cc * uk * 100, 2))  # => 0.8125 3.92
```

Vista desde media tensión, en estrella equivalente, Zcc = 40 Ω, de los que 8,1 Ω son resistencia y 39,2 Ω reactancia. En porcentaje: **εR = 0,81 % y εX = 3,92 %**, los números que el capítulo 6 usaba para la caída de tensión. En un transformador de este tamaño la reactancia de dispersión es casi cinco veces la resistencia.

El ensayo separa la resistencia total, no la de cada devanado. Para el circuito equivalente completo (no el aproximado) se suele repartir a partes iguales entre los dos, referidas al mismo lado, o se miden las dos resistencias en continua con un puente o un microóhmetro y se reparten en esa proporción. La reactancia de dispersión se reparte a medias, sin más.

**La temperatura.** La resistencia del cobre sube un 0,39 % por grado, y el transformador trabaja caliente. Por eso las pérdidas en carga se dan referidas a una **temperatura de referencia** (75 °C para los transformadores en aceite, según la IEC 60076-1), aunque el ensayo se haga a temperatura ambiente. La corrección usa la temperatura a la que la resistencia del cobre se anularía extrapolando la recta, −235 °C:

```python
def r_a_temperatura(R, t_desde, t_hasta, T0=235):
    """Resistencia de un devanado de cobre a otra temperatura (recta que pasa por −235 °C)."""
    return R * (T0 + t_hasta) / (T0 + t_desde)

print(round(r_a_temperatura(1.0, 20, 75), 3))  # => 1.216
```

Medida a 20 °C, la resistencia es un 21,6 % mayor a 75 °C. En rigor, la norma solo corrige la parte de las pérdidas en carga que es I²·R en continua; las pérdidas adicionales por corrientes parásitas en los conductores, que bajan con la temperatura, se corrigen al revés. Para este capítulo basta con saber que un dato de pérdidas sin temperatura no está completo.

## El sistema por unidad

Has visto que εX = 3,92 % sale igual se mire desde 20 kV o desde 400 V. Es la gracia de expresar las magnitudes **por unidad** (pu): cada una dividida por un valor base. Se eligen como bases la potencia nominal y la tensión nominal de cada lado; de ellas salen la corriente base (la nominal) y la impedancia base, Zb = U²/S. Entonces:

- la impedancia de cortocircuito en pu es la misma desde los dos lados (el transformador ideal la multiplica por a², y la impedancia base también);
- la tensión de cortocircuito uk, en tanto por uno, **es** Zcc en pu: con la corriente nominal (1 pu) cae una tensión de uk pu;
- transformadores de tamaños muy distintos se parecen mucho en pu, y eso permite detectar un dato raro de un vistazo.

```python
Zb_at = U_at ** 2 / S_n
Zb_bt = U_bt ** 2 / S_n
R_cc_bt = R_cc * (U_bt / U_at) ** 2          # la misma resistencia, referida a baja
print(round(Zb_at), round(Zb_bt, 2))  # => 1000 0.4
print(round(R_cc / Zb_at, 5), round(R_cc_bt / Zb_bt, 5))  # => 0.00813 0.00813
print(round(R_cc_bt * 1000, 2))  # => 3.25
```

En baja tensión, la resistencia de cortocircuito por fase son 3,25 mΩ: dos tramos de un milímetro de cobre... o una conexión mal apretada. Por eso en los cuadros de baja tensión de gran potencia las conexiones se aprietan con llave dinamométrica.

## Las pérdidas y el rendimiento

Con los dos ensayos ya se conoce todo lo que el transformador pierde:

- las **pérdidas en el hierro**, P0, que dependen de la tensión y no de la carga: mientras esté conectado, las paga;
- las **pérdidas en el cobre**, Pk·x², donde x es el **índice de carga** (la corriente partida por la nominal, o la potencia aparente partida por la nominal).

El rendimiento con una carga de potencia aparente x·Sn y factor de potencia cos φ es

η = x·Sn·cos φ / (x·Sn·cos φ + P0 + x²·Pk)

y tiene un máximo donde las dos pérdidas son iguales: P0 = x²·Pk, es decir, **x = √(P0/Pk)**. Derivar es fácil, pero se ve sin cuentas: las pérdidas fijas por unidad de potencia bajan con la carga y las variables suben con ella, y su suma es mínima donde se cruzan.

```python
def rendimiento(x, fp, Sn=S_n, P0=P0, Pk=Pk):
    P = x * Sn * fp
    return P / (P + P0 + x ** 2 * Pk)

x_opt = math.sqrt(P0 / Pk)
print(round(x_opt, 3))  # => 0.345
print(round(rendimiento(x_opt, 1) * 100, 3), round(rendimiento(1, 1) * 100, 3))  # => 99.442 99.099
print(round(rendimiento(1, 0.8) * 100, 3), round(rendimiento(0.1, 1) * 100, 3))  # => 98.876 98.962
```

Un 99,44 % de rendimiento máximo, al 34,5 % de carga. El transformador de distribución está diseñado así a propósito: casi nunca trabaja a plena carga. Un barrio pide su máximo unas pocas horas al día y de madrugada casi nada, y el transformador está conectado las 8.760 horas del año.

![Gráfica del rendimiento del transformador de distribución de 400 kVA frente al índice de carga, de 0 a 1,2. Hay dos curvas: con factor de potencia 1, que sube deprisa desde las cargas pequeñas (a un 6 % de carga ya está por encima del 98,4 %), llega al máximo de 99,44 % en x = 0,345, marcado con un punto, y baja despacio hasta 99,1 % a plena carga; y con factor de potencia 0,8, del mismo dibujo pero un poco más baja, 98,9 % a plena carga. El eje vertical va de 98,0 % a 99,6 %.](figures/07-efficiency.svg "El rendimiento del transformador de distribución es máximo hacia un tercio de la carga nominal, donde las pérdidas en el cobre igualan a las del hierro")

## Lo que vigila el reglamento: la energía de todo el año

Un 99 % suena a que no hay nada que mejorar. Pero en la UE hay millones de transformadores de distribución conectados permanentemente, y el 1 % de lo que pasa por todos ellos es mucha energía. La cuenta interesante no es el rendimiento en un punto, sino la **energía perdida en un año**, que depende de cómo se cargue el transformador. Con una carga que varía, las pérdidas en el cobre se calculan con el valor eficaz del índice de carga a lo largo del año (porque van con x²). Suponiendo, como hipótesis del ejemplo, una carga eficaz de 0,4:

```python
horas = 8760
def energia_perdida(P0, Pk, x_ef):
    """kWh perdidos en un año con carga de índice eficaz x_ef."""
    return (P0 + Pk * x_ef ** 2) * horas / 1000

nivel1 = energia_perdida(430, 4600, 0.4)      # máximos de 2015
nivel2 = energia_perdida(387, 3250, 0.4)      # máximos de 2021
print(round(nivel1), round(nivel2), round(nivel1 - nivel2))  # => 10214 7945 2269
print(round(387 * horas / 1000), round(3250 * 0.16 * horas / 1000))  # => 3390 4555
```

Entre el nivel 1 del reglamento (julio de 2015: 430 W y 4.600 W para 400 kVA) y el nivel 2 (julio de 2021: 387 W y 3.250 W), un solo transformador ahorra unos 2.270 kWh al año, lo que consumen en electricidad varias viviendas. Y fíjate en el reparto: con esa carga, las pérdidas en vacío son 3.390 kWh, del mismo orden que las de carga, aunque P0 sea ocho veces menor que Pk. Por eso los transformadores de distribución modernos usan chapa de grano orientado de muy buena calidad, o incluso núcleos de **metal amorfo**, con pérdidas en el hierro mucho menores (a cambio de un núcleo más caro y más voluminoso).

## Caída de tensión y corriente de cortocircuito

Con εR y εX, la caída de tensión a plena carga es la fórmula de Kapp del capítulo 6, en porcentaje:

```python
def caida(x, fp, eR=Pk / S_n, eX=X_cc / Z_cc * uk):
    fi = math.acos(fp)
    return x * (eR * fp + eX * math.sin(fi)) * 100

print(round(caida(1, 1), 2), round(caida(1, 0.8), 2))  # => 0.81 3.0
```

A plena carga con cos φ = 0,8, un 3 %: los 400 V de vacío se quedan en 388 V. Para compensar esto y las caídas de la línea de media tensión, el transformador tiene un **cambiador de tomas**: unas cuantas espiras del devanado de media que se pueden añadir o quitar, con el transformador desconectado, para ajustar la relación unos pocos por ciento arriba o abajo (las tomas de ±2,5 % y ±5 % son habituales).

Y el dato más importante para la seguridad de la instalación que va detrás: si hay un cortocircuito justo en los bornes de baja, la corriente solo la limita Zcc. Con la tensión nominal y una impedancia de uk en pu, la corriente es **1/uk veces la nominal**:

```python
I_cc = I_bt / uk
print(round(I_cc / 1000, 1))  # => 14.4
```

Unos 14,4 kA eficaces (más, en el primer pico, por la componente continua del transitorio, como en la corriente de conexión del capítulo 6). Es lo que tiene que ser capaz de cortar el interruptor general del cuadro de baja tensión que va detrás: su **poder de corte** tiene que superar la corriente de cortocircuito prevista en ese punto. Y aquí se ve por qué la impedancia de cortocircuito se diseña a propósito: con uk = 2 % sería el doble, y los esfuerzos mecánicos entre los devanados (que van con I²) cuatro veces mayores. La IEC 60076-5, que trata de la resistencia del transformador al cortocircuito, recoge como mínimos habituales un 4 % hasta 630 kVA y un 5 % de 631 a 1.250 kVA.

## El calor y la vida del transformador

Las pérdidas se convierten en calor, y el calor envejece el aislamiento de papel impregnado en aceite de los devanados: el papel se vuelve quebradizo, y un papel quebradizo se rompe con las vibraciones de un cortocircuito. La guía de carga de los transformadores en aceite (IEC 60076-7) da una regla que se usa para estimar la vida: con papel normal, cada **6 K** más en el punto más caliente del devanado duplican aproximadamente la velocidad de envejecimiento. Sobrecargar un transformador unas horas en invierno, cuando el aceite está frío, no es grave; tenerlo sobrecargado todo el verano le quita años.

Es la misma idea que la vida de los condensadores electrolíticos del capítulo 4 de *Electrónica de potencia* (cada 10 °C, la mitad de vida) y la de la fiabilidad de *Fiabilidad y reparación*: el calor es el reloj de casi todo lo que envejece en electrónica.

## Los ensayos del transformador de referencia

Con el transformador pequeño de la parte II, el ensayo de vacío **a tensión nominal** exigiría conectarlo a la red: queda en simulación. El ensayo de **cortocircuito**, en cambio, se puede hacer en la mesa sin ningún riesgo, alimentándolo por el devanado de 230 V desde el generador de funciones, con los dos secundarios en cortocircuito. Si el cortocircuito se soltara, en el secundario aparecería la tensión del generador entre 15,97, menos de medio voltio.

La simulación hace las dos cosas. Arriba, el vacío a 230 V con la Rfe del capítulo 6; abajo, el cortocircuito con el generador (10 V de pico, 7,07 V eficaces, con su resistencia interna de 50 Ω) y una resistencia de 100 Ω en serie para medir la corriente con el osciloscopio:

```spice
Ensayos del transformador de referencia
* Vacio a 230 V (solo en simulacion: es la red)
V1 p 0 sin(0 325.27 50)
Rp p a 612
Rfe a 0 130k
L1 a 0 36.6
L2 s 0 0.1435
K1 L1 L2 0.999
Rs s 0 1g
* Cortocircuito desde el generador, con una resistencia de medida de 100 ohmios
Vg g 0 sin(0 10 50)
Rg g g1 50
Rsh g1 p2 100
Rp2 p2 a2 612
Rfe2 a2 0 130k
L3 a2 0 36.6
L4 s2 0 0.1435
K2 L3 L4 0.999
Rs2 s2 0 2.4
.control
tran 20u 600m
let pin = v(p)*(-i(V1))
meas tran pvac avg pin from=500m to=600m
meas tran ivac rms i(V1) from=500m to=600m
let icc_t = (v(g1)-v(p2))/100
let pcc_t = v(p2)*icc_t
meas tran pcc avg pcc_t from=500m to=600m
meas tran vcc rms v(p2) from=500m to=600m
meas tran icc rms icc_t from=500m to=600m
print pvac  $ => 646 mW
print ivac  $ => 19,96 mA
print pcc  $ => 32,49 mW
print vcc  $ => 6,297 V
print icc  $ => 5,163 mA
.endc
.end
```

En vacío a 230 V gasta 0,65 W: los 0,41 W del hierro y otros 0,24 W de la corriente magnetizante calentando R1, que en un transformador tan pequeño **no** es despreciable (el ensayo de vacío del pequeño mide hierro y algo de cobre mezclados). Y del cortocircuito se saca la rama serie como con el grande:

```python
V_cc, I_cc_ref, P_cc = 6.297, 5.163e-3, 32.49e-3
Z_cc_ref = V_cc / I_cc_ref
R_cc_ref = P_cc / I_cc_ref ** 2
print(round(Z_cc_ref, 1), round(R_cc_ref, 1))  # => 1219.6 1218.8
print(round(math.degrees(math.acos(R_cc_ref / Z_cc_ref)), 1))  # => 2.1
I1_nom = 6 / 230
print(round(Z_cc_ref * I1_nom / 230 * 100, 1))  # => 13.8
```

Rcc ≈ 1.219 Ω, muy cerca de los 1.224 Ω de R1 + a²·R2 (la diferencia es la poca corriente que se va por la rama magnetizante). La tensión de cortocircuito sería un 13,8 %, más de tres veces la del transformador de distribución, y casi toda resistiva: el ángulo de Zcc es de 2°. Eso tiene una consecuencia de medida que conviene ver antes de llegar a la mesa: Xcc sale de √(Zcc² − Rcc²), la diferencia de dos números casi iguales, y un error del 1 % en la potencia la cambia por completo.

```python
reactancias = []
for error in (-0.01, 0.0, 0.01):
    R_e = P_cc * (1 + error) / I_cc_ref ** 2
    reactancias.append(round(math.sqrt(max(Z_cc_ref ** 2 - R_e ** 2, 0.0))))
print(reactancias)  # => [178, 44, 0]
```

Con un 1 % de error en la potencia, la reactancia de cortocircuito sale de 0 a 178 Ω. En un transformador pequeño, Xcc no se mide así; se mide con un medidor LCR a una frecuencia más alta, donde la reactancia pesa más, o simplemente se ignora, porque no influye en nada.

## En la mesa

Esta práctica es el ensayo de cortocircuito del transformador de referencia. Necesitas el transformador, el generador de funciones, el osciloscopio de dos canales, el multímetro, una resistencia de 100 Ω y 1 % para medir corriente y dos cables cortos y gruesos para los cortocircuitos.

1. Mide en continua con el multímetro la resistencia de cada devanado y anota la temperatura de la habitación. Calcula Rcc en continua referida al primario: R1 + a²·(R2a ∥ R2b), con a = 15,97 o la que midas en el capítulo 6.
2. Puentea cada secundario con su cable. Generador en senoide de 50 Hz y amplitud máxima, a través de la resistencia de 100 Ω, al devanado de 230 V.
3. Canal 1 en el devanado de 230 V, canal 2 en la resistencia de 100 Ω (los dos referidos a la masa del generador, que es el lado de abajo de todo). Con la función matemática del osciloscopio, multiplica la corriente (canal 2 entre 100) por la tensión del devanado (canal 1 menos canal 2) y pide la media: es la potencia. Si tu osciloscopio no hace esa cuenta, usa los eficaces y el desfase con los cursores.
4. Calcula Zcc y Rcc como en la simulación.

Lo esperado, del modelo: unos 6,3 V en el devanado, 5,2 mA y 32 mW; Rcc ≈ 1.219 Ω, igual a la de continua (con hilos tan finos, a 50 Hz no hay efecto pelicular apreciable). Tu transformador dará otros números, pero las dos resistencias, la de continua y la del ensayo, deben coincidir con un margen de pocos por ciento.

## Avería

Otro transformador del mismo modelo, nuevo, se calienta en vacío más que los demás. Haces el ensayo de vacío desde el generador, como el del capítulo 10: generador de 7,07 V eficaces y resistencia de medida de 1 kΩ hasta el devanado de 230 V, con los secundarios abiertos. Uno sano da 0,60 mA y 0,6 mW. Este da 0,89 mA y 4,7 mW, y en el osciloscopio la corriente está casi en fase con la tensión.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La rama magnetizante no explica esas medidas: una Xm menor daría más corriente, pero **retrasada** 90°, y casi sin potencia. Una corriente que crece y se pone en fase con la tensión es la de una **carga resistiva** en el otro lado del transformador, aunque los secundarios estén abiertos. Es una **espira en cortocircuito**: un fallo del barniz entre capas que une unas cuantas espiras de un devanado y forma un secundario extra cerrado sobre sí mismo. La simulación, con diez espiras de un secundario en cortocircuito a través de 90 mΩ:

```spice
Vacio desde el generador: sano y con diez espiras en cortocircuito
Vg g 0 sin(0 10 50)
Rg g g1 50
Rsh g1 p 1k
Rp p a 612
Rfe a 0 130k
L1 a 0 36.6
L2 s 0 0.1435
K1 L1 L2 0.999
Rs s 0 1g
Vg2 h 0 sin(0 10 50)
Rg2 h h1 50
Rsh2 h1 q 1k
Rq q b 612
Rfe2 b 0 130k
L3 b 0 36.6
L4 s2 0 0.1435
L5 c 0 0.3896m
K2 L3 L4 0.999
K3 L3 L5 0.99
K4 L4 L5 0.99
Rs2 s2 0 1g
Rc c 0 90m
.control
tran 20u 600m
let ia = (v(g1)-v(p))/1k
let ib = (v(h1)-v(q))/1k
meas tran isano rms ia from=500m to=600m
meas tran iaver rms ib from=500m to=600m
let pa = v(p)*ia
let pb = v(q)*ib
meas tran psano avg pa from=500m to=600m
meas tran paver avg pb from=500m to=600m
print isano  $ => 0,603 mA
print iaver  $ => 0,890 mA
print psano  $ => 0,590 mW
print paver  $ => 4,67 mW
.endc
.end
```

Las diez espiras tienen L5 = 36,6 H × (10/3.065)², y con la red, cada espira tendría 75 mV: 0,75 V sobre 90 mΩ son más de 8 A circulando en ese anillo y unos 6 W de calor concentrados en un punto del devanado, que irán quemando el barniz de las espiras vecinas. A tensión reducida la potencia baja con el cuadrado de la tensión, pero la **firma** es la misma: la potencia de vacío se multiplica por ocho y el factor de potencia pasa de 0,14 a 0,84.

```python
print(round(0.590e-3 / (6.954 * 0.603e-3), 2), round(4.67e-3 / (6.270 * 0.890e-3), 2))  # => 0.14 0.84
```

(6,95 V y 6,27 V son las tensiones del devanado en cada caso, de la misma simulación.) Un transformador con espiras en cortocircuito no tiene arreglo: se cambia. Y no se prueba a tensión nominal «para ver si se calienta»: el punto caliente puede acabar en un cortocircuito entre primario y secundario, que es precisamente el fallo contra el que protege un transformador de seguridad.
</details>

## Resumen

- Dos ensayos dan el circuito equivalente aproximado. En **vacío** (tensión nominal, otro devanado abierto), la potencia son las pérdidas en el hierro: salen Rfe y Xm. En **cortocircuito** (corriente nominal, otro devanado puenteado, unos pocos por ciento de tensión), la potencia son las pérdidas en el cobre: salen Rcc y Xcc.
- Los de distribución se ensayan en vacío por baja y en cortocircuito por alta. El de referencia, solo **por el devanado de 230 V con el generador**.
- La tensión de cortocircuito **uk es Zcc en pu**. En pu, la impedancia es la misma desde los dos lados.
- Las pérdidas en carga se dan a **75 °C** (aceite): la resistencia del cobre sube un 0,39 % por grado.
- **η máximo donde P0 = x²·Pk**: x = 0,345 y 99,44 % en el de 400 kVA. Como están conectados siempre y casi nunca a plena carga, el reglamento europeo limita P0 y Pk (nivel 2 desde 2021: 387 W y 3.250 W para 400 kVA).
- La caída a plena carga es de unos pocos por ciento (3 % con cos φ 0,8) y se corrige con tomas; la corriente de cortocircuito es **In/uk** (14,4 kA en baja).
- En un transformador pequeño, Zcc es casi pura resistencia y Xcc no se puede sacar de un ensayo a 50 Hz. Una espira en cortocircuito se delata en vacío: más potencia y corriente en fase con la tensión.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué en el ensayo de cortocircuito se pueden despreciar las pérdidas en el hierro, si el núcleo es el mismo que en vacío?</summary>

Porque las pérdidas en el hierro dependen de la inducción, y la inducción la fija la tensión (capítulo 6). En cortocircuito, la tensión es el 4 % de la nominal, y además solo la mitad (aproximadamente) cae antes de la rama magnetizante. Con pérdidas proporcionales a B² (una aproximación que vale para las de Foucault y, más o menos, para las de histéresis):

```python
print(round(387 * 0.04 ** 2, 2), round(387 * 0.02 ** 2, 2))  # => 0.62 0.15
```

Menos de un vatio frente a los 3.250 W que se miden: un 0,02 %. La aproximación es excelente.
</details>

<details class="ej" markdown="1">
<summary>2. Un transformador de 630 kVA, 20 kV / 400 V, tiene P0 = 540 W, Pk = 4.600 W y uk = 4 %. ¿A qué índice de carga tiene el rendimiento máximo y cuánto vale con cos φ = 1? ¿Qué corriente de cortocircuito da en bornes de baja?</summary>

Son los máximos del nivel 2 del Reglamento (UE) 548/2014 para 630 kVA:

```python
x630 = math.sqrt(540 / 4600)
print(round(x630, 3), round(rendimiento(x630, 1, 630e3, 540, 4600) * 100, 3))  # => 0.343 99.502
I_bt630 = 630e3 / (math.sqrt(3) * 400)
print(round(I_bt630 / 0.04 / 1000, 1))  # => 22.7
```

Máximo al 34,3 % de carga, con un 99,5 %: casi en el mismo punto que el de 400 kVA, porque el reglamento mantiene parecida la proporción P0/Pk. La corriente de cortocircuito sube a 22,7 kA, y el interruptor general tiene que poder cortarla: al cambiar un transformador por otro más grande, hay que revisar el poder de corte de lo que hay detrás.
</details>

<details class="ej" markdown="1">
<summary>3. Caso real: una nave industrial tiene un transformador de 400 kVA propio que, desde que la empresa redujo turnos, trabaja con una carga eficaz del 10 %. El responsable de mantenimiento propone cambiarlo por uno de 160 kVA del mismo nivel de pérdidas «porque está sobredimensionado». ¿Tiene sentido energéticamente? Para 160 kVA, el nivel 2 da P0 = 189 W y Pk = 1.750 W.</summary>

Hay que comparar la energía perdida en un año con la misma carga en kVA: 40 kVA eficaces son x = 0,1 en el de 400 y x = 0,25 en el de 160.

```python
e400 = energia_perdida(387, 3250, 0.1)
e160 = energia_perdida(189, 1750, 0.25)
print(round(e400), round(e160), round(e400 - e160))  # => 3675 2614 1061
```

El pequeño pierde unos 1.060 kWh menos al año, casi todo por las pérdidas en vacío (189 W frente a 387 W, que en un transformador poco cargado son la mayor parte). La propuesta tiene sentido energético, pero no es la única cuenta: hay que comprobar los picos de carga (un arranque de motores grande puede pedir más de 160 kVA unos segundos, y la caída de tensión crecería), que la corriente de cortocircuito baja (y con ella cambian las protecciones selectivas de la instalación) y el coste del cambio frente a unos 1.060 kWh al año. Y si la nave vuelve a crecer, el de 160 kVA se quedará corto.
</details>
