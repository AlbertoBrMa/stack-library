# El cortocircuito en baja tensión

Un cortocircuito en un enchufe de casa no es una avería de la red: la red lo ve como una carga de unos pocos centésimos de ohmio y entrega, durante unos milisegundos, cientos o miles de amperios. Lo que pase en esos milisegundos depende de dos números que hay que conocer en cada punto de la instalación. El **máximo** dice si el aparato que tiene que cortar la corriente puede hacerlo sin reventar. El **mínimo** dice si llega a enterarse de que tiene que cortarla: un automático cuyo disparo magnético necesita 100 A no hace nada rápido con 80.

El capítulo 3 calculó la corriente de cortocircuito en la caja de protección y medida de la vivienda de referencia: 3,40 kA como máximo y 2,45 kA como mínimo. Este capítulo la sigue hacia dentro: al cuadro general y al final de cada circuito. Verás por qué la falta que importa en una vivienda es la fase-neutro, cómo se calcula el máximo y el mínimo según la IEC 60909 que presentó el capítulo 16 de *Sistemas eléctricos de potencia*, por qué el método simplificado de la guía técnica del Ministerio da el doble en el cuadro de la vivienda, y comprobarás todo con pandapower. Al final calcularás la temperatura del cable durante la falta, que es lo que justifica las hipótesis del mínimo.

## Dos corrientes para cada punto

La ITC-BT-22 pide dos cosas a la protección contra cortocircuitos, y cada una se mira con una corriente distinta:

- **Poder de corte.** El aparato tiene que poder cortar la corriente de cortocircuito **máxima** que pueda presentarse en el punto donde está instalado. Si no puede, el arco no se apaga y el aparato se destruye. La ITC-BT-17 añade un mínimo para el interruptor general automático de cualquier instalación: 4.500 A.
- **Proteger el cable.** El cortocircuito tiene que cortarse antes de que el conductor pase de su temperatura límite (160 °C los termoplásticos, 250 °C los termoestables; capítulo 5). La condición, **I²t ≤ k²S²**, se comprueba en los dos extremos: con la corriente máxima, porque es la que más energía mete en poco tiempo, y con la **mínima**, porque es la que puede no hacer disparar el magnético y dejar el corte al térmico, que tarda segundos. La GUÍA-BT-22 la convierte en una regla más fácil de aplicar y, en general, más exigente para los automáticos: **Icc mín > Im**, la corriente que asegura el disparo magnético (10·In en la curva C).

Así que en cada punto hacen falta dos cálculos con hipótesis opuestas. Son las de la IEC 60909 (UNE-EN 60909-0), que el libro de sistemas de potencia aplicó a la red de media y alta tensión:

| | Máximo | Mínimo |
|---|---|---|
| Red aguas arriba | potencia de cortocircuito máxima | mínima |
| Factor de tensión c en baja tensión | 1,10 (tolerancia del 10 %) | 0,95 |
| Temperatura de los conductores | 20 °C | la del final del cortocircuito |
| Tipo de falta | la que dé más corriente | la que dé menos |

El factor c resume que la tensión real antes de la falta puede estar por encima o por debajo de la nominal. La temperatura es la del conductor: frío, su resistencia es mínima y la corriente máxima; caliente, al contrario. El capítulo 3 tomó el mínimo con los conductores a 90 °C, su temperatura máxima de servicio, como la norma particular de la distribuidora (NRZ002). La IEC pide la del final del cortocircuito, que es más alta. Cuánto más es una pregunta interesante, que responde la sección «Con el ordenador».

## El bucle de la falta

En una vivienda monofásica la falta fase-neutro recorre un bucle: la fuente (el transformador y la red de media tensión detrás), la fase de la línea de la calle, la acometida, la derivación individual y el circuito hasta el punto de la falta, y vuelta por el neutro de todos esos tramos. La corriente es c·U0 dividida por el módulo de la impedancia de ese bucle, con U0 = 400/√3 V la tensión fase-neutro.

![Esquema del bucle de una falta fase-neutro al final del circuito C1 de la vivienda de referencia. A la izquierda, la fuente: el transformador del centro de transformación, con la impedancia de bucle de la red (2 Z1 más Z0) partido por 3, 3,5 más j 12,1 miliohmios. Hacia la derecha, por arriba, la fase atraviesa cuatro tramos de cable dibujados como cajas, con su resistencia a 20 grados: línea de la calle de 240 milímetros cuadrados de aluminio y 150 metros, 18,8 miliohmios; acometida de 50 milímetros cuadrados y 8 metros, 5,1; derivación individual de 16 milímetros cuadrados de cobre y 20 metros, 24,2; y circuito C1 de 1,5 milímetros cuadrados y 22 metros, 292,6. Al final, una flecha en zigzag marca la falta entre fase y neutro. Por abajo, el neutro vuelve por los mismos tramos: 30,9, 5,1, 24,2 y 292,6 miliohmios. Las cajas de los dos tramos de cobre, la derivación y el circuito, van en otro color que las de aluminio de la red. Bajo cada nudo, la corriente de cortocircuito máxima: 20,1 kiloamperios en el centro de transformación, 3,89 en la caja de seccionamiento, 3,40 en la caja de protección y medida, 2,12 en el cuadro general y 0,36 al final del C1.](figures/08-fault-loop.svg "El bucle de una falta fase-neutro: la corriente cae a medida que se suman metros de cable")

Del capítulo 3 tienes el bucle hasta la caja de protección y medida, máximo y mínimo. A partir de ahí, la derivación individual es de cobre de 16 mm² (capítulo 7) y los circuitos, de H07Z1-K con las secciones y longitudes del capítulo 7. Para la resistencia uso la máxima a 20 °C de los conductores de clase 5 (la de las fichas) corregida con la temperatura, y para la reactancia, a falta de datos del fabricante, el valor de 0,1 Ω/km por conductor que propone la GUÍA-BT-ANEXO 2:

```python
import math

U0 = 400 / math.sqrt(3)
C = {"max": 1.10, "min": 0.95}
Z_CPM = {"max": complex(0.06340, 0.03945), "min": complex(0.08039, 0.03925)}  # capítulo 3
R20 = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.78}  # Ω/km
X_KM = 0.1                                                                       # Ω/km

def bucle_cobre(s, metros, theta):
    """Fase + neutro de un tramo de cobre de sección s, en Ω, a theta °C."""
    r = R20[s] / 1000 * metros * (1 + 0.00393 * (theta - 20))
    return complex(2 * r, 2 * X_KM / 1000 * metros)

def icc(z, caso):
    return C[caso] * U0 / abs(z)

Z_CUADRO = {"max": Z_CPM["max"] + bucle_cobre(16, 20, 20),
            "min": Z_CPM["min"] + bucle_cobre(16, 20, 90)}
print(round(icc(Z_CPM["max"], "max")), round(icc(Z_CUADRO["max"], "max")))  # => 3402 2118
print(round(icc(Z_CUADRO["min"], "min")))  # => 1477
```

En el cuadro general, 2,12 kA como máximo y 1,48 kA como mínimo. Los 20 m de derivación individual se comen un 38 % de la corriente máxima de la caja de protección y medida: su bucle (48 mΩ de resistencia a 20 °C) es casi tan grande como todo lo que hay aguas arriba (63 mΩ). Por eso el interruptor general automático de 4,5 kA que pide la ITC-BT-17 va sobrado en esta vivienda, y por eso un cuadro pegado a la caja (o, peor, un edificio con el centro de transformación en el sótano) puede necesitar 6 o 10 kA.

## Trifásica, fase-neutro, fase-tierra

En una red trifásica hay más faltas posibles, y no siempre la mayor es la misma:

- La **trifásica** solo recorre la impedancia de secuencia directa de cada fase: Ik3 = c·U0/|Z1|. No ve el neutro.
- La **fase-neutro** recorre la fase y el neutro, que en la fuente se combinan como (2·Z1 + Z0)/3 (componentes simétricas, capítulo 15 de *Sistemas eléctricos de potencia*). En bornes de un transformador Dyn, con Z0 parecida a Z1, sale **mayor** que la trifásica: los 20,12 kA frente a 19,21 kA en las barras del centro de transformación. Pero en cuanto hay cable de por medio, el bucle suma fase **y** neutro, casi el doble de impedancia que la trifásica, y sale **menor**: en la caja de protección y medida, 3,40 kA frente a 6,67 kA.
- La **fase-tierra** en un esquema TT vuelve por el terreno: por la tierra de la instalación y la del neutro del transformador. Con las de la vivienda de referencia (RA = 10 Ω y RB = 20 Ω), son unos 7,7 A. No es un cortocircuito para un automático: es un defecto de aislamiento, y de él se ocupa el diferencial (capítulos 11 y 12).

En la vivienda, monofásica, la falta trifásica no existe más allá de la caja de seccionamiento, la máxima es la fase-neutro en el punto, y la mínima, la fase-neutro al final de cada circuito. Es lo que dice la GUÍA-BT-22: «la Icc mín para un sistema TT corresponde a un cortocircuito fase-neutro».

En el local comercial de referencia, trifásico, con la misma red, la máxima en su cuadro general es la trifásica. Con una derivación individual de 20 m de cobre de 25 mm² (la que justifica el capítulo 19):

```python
Z1_CPM = complex(0.003809, 0.012660) + complex(0.125, 0.085) * 0.150 + complex(0.641, 0.095) * 0.008
z1_cuadro = Z1_CPM + complex(R20[25], X_KM) * 0.020
print(round(icc(Z1_CPM, "max")), round(icc(z1_cuadro, "max")))  # => 6668 4919
```

4,92 kA en el cuadro general del local: por encima de los 4,5 kA del mínimo reglamentario. El capítulo 15 discute qué aparato cortaría eso y el 17 cómo se apoyan unos aparatos en otros (la filiación).

## El mínimo, circuito por circuito

Para el mínimo, los conductores de cada circuito se suponen a su temperatura máxima de servicio, 70 °C en el H07Z1-K, como en la NRZ002 (la sección «Con el ordenador» comprueba si es suficiente). El máximo de cada circuito es el del cuadro, a su origen, y el mínimo, al final. Y la condición de la guía, con los automáticos de curva C del capítulo 4:

```python
CIRCUITOS = {   # nombre: (automático en A, sección en mm², longitud en m), capítulo 7
    "C1": (10, 1.5, 22), "C2": (16, 2.5, 24), "C3": (25, 6, 12), "C4": (20, 4, 16),
    "C5": (16, 2.5, 18), "C6": (10, 1.5, 28), "C7": (16, 4, 30), "C8": (25, 6, 24),
    "C9": (25, 6, 30), "C10": (16, 2.5, 12),
}

def icc_final(nombre, caso, theta=70):
    i_n, s, l = CIRCUITOS[nombre]
    return icc(Z_CUADRO[caso] + bucle_cobre(s, l, 20 if caso == "max" else theta), caso)

for nombre, (i_n, s, l) in CIRCUITOS.items():
    i_max, i_min = icc_final(nombre, "max"), icc_final(nombre, "min")
    print(f"{nombre:4} final máx. {i_max:5.0f} A  mín. {i_min:4.0f} A  Icc mín/10·In = {i_min / (10 * i_n):.2f}")
```

```text
C1   final máx.   364 A  mín.  260 A  Icc mín/10·In = 2.60
C2   final máx.   511 A  mín.  364 A  Icc mín/10·In = 2.28
C3   final máx.  1293 A  mín.  909 A  Icc mín/10·In = 3.64
C4   final máx.   926 A  mín.  655 A  Icc mín/10·In = 3.28
C5   final máx.   632 A  mín.  449 A  Icc mín/10·In = 2.81
C6   final máx.   296 A  mín.  212 A  Icc mín/10·In = 2.12
C7   final máx.   617 A  mín.  439 A  Icc mín/10·In = 2.74
C8   final máx.   926 A  mín.  655 A  Icc mín/10·In = 2.62
C9   final máx.   810 A  mín.  574 A  Icc mín/10·In = 2.30
C10  final máx.   828 A  mín.  587 A  Icc mín/10·In = 3.67
```

Todos los circuitos disparan en magnético en cualquier punto, con un margen de al menos el doble. El más justo es el C6, el más largo de 1,5 mm²: 212 A al final frente a los 100 A que necesita su C10. Fíjate en el orden de magnitud: al final de un circuito de alumbrado, un cortocircuito franco no son miles de amperios, sino unos cientos. Esa es la cifra que a veces sorprende cuando se viene de la media tensión.

![Barras horizontales, una por circuito de la vivienda de referencia, que comparan la corriente que necesita el disparo magnético de su automático de curva C, diez veces la intensidad nominal, con la corriente de cortocircuito mínima al final del circuito. Cada caja representa la corriente mínima y el relleno, la del disparo magnético: C1, 100 de 260 amperios; C2, 160 de 364; C3, 250 de 909; C4, 200 de 655; C5, 160 de 449; C6, 100 de 212, la más llena; C7, 160 de 439; C8, 250 de 655; C9, 250 de 574; C10, 160 de 587. Ninguna barra llega al final de su caja: todos los circuitos disparan en magnético con la falta más desfavorable.](figures/08-magnetic-margin.svg "Cuánto de la corriente mínima necesita el magnético de cada circuito")

## El método simplificado de la guía

Para el máximo, la GUÍA-BT-ANEXO 3 propone una fórmula que no necesita saber nada de la red: como «generalmente se desconoce la impedancia del circuito de alimentación a la red», supone que durante la falta la tensión al principio de la instalación del usuario cae al 80 % y desprecia la reactancia de los cables:

**Icc = 0,8·U/R**

con U = 230 V y R la resistencia, a 20 °C, de los conductores desde la caja general de protección hasta el punto. La guía dice «resistencia del conductor de fase», pero en su propio ejemplo (una derivación individual de 10 mm² y 15 m) cuenta la ida y la vuelta, «15 · 2 m». Con la de la vivienda:

```python
r_di = 0.018 * 2 * 20 / 16                       # Ω, ρ del cobre a 20 °C de la guía
print(round(0.8 * 230 / r_di), round(icc(Z_CUADRO["max"], "max")))  # => 4089 2118
```

El método de la guía da 4,09 kA en el cuadro; el cálculo con la red real, 2,12 kA. El simplificado no ve los 63 mΩ de bucle que hay entre el transformador y la caja de protección y medida; los sustituye por el 20 % de caída de tensión, que equivale a suponer la red mucho más fuerte de lo que es. Para el **poder de corte** se equivoca del lado seguro: si eliges el aparato con 4,09 kA, sobra. La guía avisa de cuándo deja de valer: el 0,8 es aceptable «cuando el Centro de Transformación, origen de la alimentación, está situado fuera del edificio», porque si está en el sótano la red aguas arriba casi no limita y la caída en el origen de la instalación del usuario es menor que ese 20 %.

Lo que **no** se puede hacer es usarlo para el **mínimo**. Un método pensado para dar corrientes altas da mínimos optimistas: un circuito largo que parece disparar en magnético con el 0,8 puede no hacerlo con la impedancia real de la red. La longitud máxima protegida de la GUÍA-BT-22 (capítulo 16) también usa el 0,8, y por eso conviene comprobarla, como hace este capítulo, con la impedancia de bucle real cuando la instalación está al final de una línea larga.

## Comprobación con pandapower

El cálculo de bucle a mano y el de pandapower deberían coincidir si se les da la misma red. La red de media tensión y el transformador son los de *Sistemas eléctricos de potencia* (`red_ct()`); le añado la línea de la calle, la acometida y la derivación individual como líneas de baja tensión.

Hay un detalle que hay que resolver: pandapower calcula una falta fase-tierra con componentes simétricas, y no tiene un «conductor neutro» en sus líneas. Pero la falta fase-neutro se puede representar como una fase-tierra si la secuencia homopolar de cada tramo de cable describe la vuelta por el neutro. En un cable de cuatro conductores, la corriente homopolar de las tres fases (3·I0) vuelve por el neutro, así que, despreciando las impedancias mutuas, **Z0 = Zfase + 3·Zneutro**. Con eso, el bucle de la falta (2·Z1 + Z0)/3 queda en Zfase + Zneutro, exactamente lo que se ha sumado a mano.

```python
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.shortcircuit as sc


def red_ct():
    n = pp.create_empty_network(sn_mva=10, f_hz=50)
    at = pp.create_bus(n, 132)
    b0 = pp.create_bus(n, 20)
    pp.create_ext_grid(n, at, vm_pu=1.0, s_sc_max_mva=3000, rx_max=0.1, s_sc_min_mva=2000, rx_min=0.1,
                       x0x_max=1.0, r0x0_max=0.1, x0x_min=1.0, r0x0_min=0.1)
    pp.create_transformer_from_parameters(
        n, at, b0, sn_mva=40, vn_hv_kv=132, vn_lv_kv=20, vk_percent=12, vkr_percent=0.4, pfe_kw=20,
        i0_percent=0.1, shift_degree=330, vector_group="Dyn", vk0_percent=12, vkr0_percent=0.4,
        mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9, xn_ohm=25.4)
    anterior, nudos = b0, [b0]
    for _ in range(6):
        nudo = pp.create_bus(n, 20)
        pp.create_line_from_parameters(n, anterior, nudo, 2.0, r_ohm_per_km=0.35, x_ohm_per_km=0.38,
                                       c_nf_per_km=10, max_i_ka=0.3, r0_ohm_per_km=0.5,
                                       x0_ohm_per_km=1.5, c0_nf_per_km=5, endtemp_degree=80)
        pp.create_load(n, nudo, p_mw=0.4, q_mvar=0.13)
        anterior = nudo
        nudos.append(nudo)
    bt = pp.create_bus(n, 0.4, name="BT del CT")
    pp.create_transformer_from_parameters(
        n, nudos[3], bt, sn_mva=0.63, vn_hv_kv=20, vn_lv_kv=0.42, vk_percent=4, vkr_percent=1.0,
        pfe_kw=1.0, i0_percent=0.3, shift_degree=330, vector_group="Dyn", vk0_percent=4,
        vkr0_percent=1.0, mag0_percent=100, mag0_rx=0, si0_hv_partial=0.9)
    return n, bt


def tramo_bt(n, a, b, km, fase, neutro):
    """Línea de BT con Z0 = Zfase + 3·Zneutro: la vuelta por el neutro (Ω/km a 20 °C)."""
    pp.create_line_from_parameters(
        n, a, b, km, r_ohm_per_km=fase.real, x_ohm_per_km=fase.imag, c_nf_per_km=0, max_i_ka=0.4,
        r0_ohm_per_km=fase.real + 3 * neutro.real, x0_ohm_per_km=fase.imag + 3 * neutro.imag,
        c0_nf_per_km=0, endtemp_degree=90)


n, bt = red_ct()
cs, cpm, cuadro = (pp.create_bus(n, 0.4) for _ in range(3))
tramo_bt(n, bt, cs, 0.150, complex(0.125, 0.085), complex(0.206, 0.087))   # Al 240 + neutro 150
tramo_bt(n, cs, cpm, 0.008, complex(0.641, 0.095), complex(0.641, 0.095))  # Al 2×50
tramo_bt(n, cpm, cuadro, 0.020, complex(1.21, 0.1), complex(1.21, 0.1))    # Cu 16 mm²
resultado = {}
for caso in ("max", "min"):
    sc.calc_sc(n, case=caso, fault="1ph", lv_tol_percent=10)
    resultado[caso] = [round(n.res_bus_sc.ikss_ka.at[b] * 1000) for b in (bt, cpm, cuadro)]
print(resultado["max"])  # => [20122, 3402, 2118]
print(resultado["min"])  # => [16691, 2326, 1398]
```

Los máximos coinciden al amperio: 3402 A en la caja de protección y medida y 2118 A en el cuadro. Los mínimos de pandapower son un 5 % más bajos (2326 frente a 2452 A en la caja, 1398 frente a 1477 A en el cuadro), y es por la razón que ya contó el capítulo 3: con una tolerancia del 10 % en baja tensión, pandapower toma cmin = 0,90 y la NRZ002, 0,95. Con el mismo factor, salen los mismos números:

```python
print(round(1477 * 0.90 / 0.95), round(2452 * 0.90 / 0.95))  # => 1399 2323
```

(La diferencia de tres amperios en la caja viene del coeficiente de temperatura: pandapower calienta las líneas con α = 0,004 y la NRZ002, con el del aluminio, 0,00403.) Cuál de los dos factores usar es una decisión de criterio, no de cálculo: el libro sigue a la distribuidora (0,95), que es quien fija los datos de su red; si una herramienta te da números algo distintos, mira primero c y la temperatura.

## Con el ordenador: la temperatura al final de la falta

Queda una hipótesis por justificar: ¿basta con suponer los conductores a 70 °C para el mínimo? La IEC pide la resistencia a la temperatura del **final** del cortocircuito, y la GUÍA-BT-22, en su fórmula de la longitud máxima, propone 145 °C («las normas de cálculo de cortocircuitos consideran una temperatura del conductor en cortocircuito de 145ºC»), aunque añade que «se pueden justificar otros valores si se calcula la temperatura máxima probable de conductor teniendo en cuenta el tiempo de actuación de las protecciones».

Hagamos esa cuenta. Durante un cortocircuito corto, el conductor se calienta de forma adiabática (capítulo 5): I²t = K²·S²·ln[(β + θf)/(β + θi)], con β = 234,5 °C para el cobre y K² la constante del material, que sale de la k de la guía (115 para el PVC entre 70 y 160 °C). Despejando θf:

```python
BETA = 234.5
K2 = 115**2 / math.log((BETA + 160) / (BETA + 70))      # A²·s/mm⁴, cobre

def temperatura_final(i, t, s, theta_i=70):
    return (BETA + theta_i) * math.exp(i**2 * t / (K2 * s**2)) - BETA

i_c6 = icc_final("C6", "min")
for t in (0.01, 0.1, 0.5, 1.0):
    print(t, round(temperatura_final(i_c6, t, 1.5), 1))
```

```text
0.01 71.2
0.1 82.2
0.5 135.8
1.0 215.9
```

Con los 212 A del final del C6, un automático que dispara en magnético corta en unos 10 ms (los automáticos modulares limitadores, en menos), y el conductor pasa de 70 a 71 °C. Recalcular el mínimo con 71 °C en lugar de 70 cambia la corriente en menos de un 0,5 %. Los 145 °C de la guía corresponden a una falta que durase más de medio segundo:

```python
t_145 = K2 * 1.5**2 * math.log((BETA + 145) / (BETA + 70)) / i_c6**2
print(round(t_145, 2), round(icc_final("C6", "min", theta=145)))  # => 0.56 175
```

0,56 s, que solo se dan si el magnético no actúa. Con 145 °C el mínimo del C6 baja a 175 A, todavía por encima de los 100 A de su magnético. La conclusión es la que la guía deja abierta: si el magnético dispara (y eso es lo que estás comprobando), la temperatura del final de la falta apenas difiere de la inicial, y la hipótesis de 70 °C es suficiente; los 145 °C son un margen de seguridad razonable para un cálculo rápido.

![Gráfica de la temperatura del conductor de 1,5 milímetros cuadrados del circuito C6 al final de un cortocircuito de 212 amperios, en función de la duración de la falta, con el tiempo de 1 milisegundo a 3 segundos en escala logarítmica y la temperatura de 60 a 260 grados. La curva parte de 70 grados, sigue casi plana hasta 0,1 segundos (82 grados) y sube después con rapidez: cruza la línea discontinua de 145 grados de la guía a 0,56 segundos y la de 160 grados, el límite del PVC, a 0,66 segundos, y pasa de 260 grados antes de los 1,5 segundos. Una banda sombreada entre 5 y 20 milisegundos marca el disparo magnético, donde el conductor se queda en unos 72 grados.](figures/08-end-temperature.svg "Lo que se calienta el cable durante la falta depende de cuánto tarde en cortarse")

## Avería

**El jardín.** El anterior propietario de una vivienda igual que la de referencia alargó el C1 (alumbrado, C10, 1,5 mm²) con 60 m más de cable de 1,5 mm² para unas farolas del jardín, por un tubo enterrado. Una noche, una farola inundada hace un cortocircuito franco entre fase y neutro dentro de su caja de conexiones. El automático del C1 salta, pero no al instante: los vecinos dicen que la farola chisporroteó «unos segundos». La empresa instaladora que la revisa encuentra el aislamiento de los conductores blando y deformado cerca de la farola y en algún tramo del tubo. ¿Por qué tardó? ¿Estaba el cable protegido?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con 82 m de 1,5 mm² hasta la farola, la corriente mínima ya no llega al disparo magnético:

```python
z_farola = Z_CUADRO["min"] + bucle_cobre(1.5, 22 + 60, 70)
i_farola = icc(z_farola, "min")
m = i_farola / 10                                    # múltiplo de In
t_disparo = 140 * math.log(m**2 / (m**2 - 1.40**2))  # bimetal, borde lento (capítulo 15)
print(round(i_farola), round(t_disparo, 1), round(temperatura_final(i_farola, t_disparo, 1.5)))  # => 80 4.4 154
```

80 A, por debajo de los 100 A que aseguran el disparo magnético de un C10 (en un aparato concreto puede disparar antes, en algún punto entre 5 y 10·In, pero no está garantizado). Tuvo que actuar el **térmico**: con el modelo del bimetal del capítulo 15, en su borde más lento, unos 4,4 s. En ese tiempo el conductor llegó a unos 154 °C, a las puertas de los 160 °C del límite de cortocircuito del PVC: el cable aguantó, pero su aislamiento se ablandó. Es el caso para el que la GUÍA-BT-22 da su regla «Icc mín > Im», «más restrictiva», precisamente porque el térmico de un automático deja pasar mucha energía con corrientes de este orden. (Con la vieja regla I²t ≤ k²S² el circuito cumpliría por poco: 4,4 s con 80 A son unos 28.000 A²s frente a los 29.756 que aguanta el conductor; el capítulo 16 explica por qué el bimetal de un automático, con corrientes muy por encima de su intensidad nominal, deja pasar una energía casi constante.)

Además, el alargue rompe otras reglas: la caída de tensión del C1 con 82 m supera con mucho el 3 % (capítulo 7), y el alumbrado exterior enterrado tiene sus propias exigencias (ITC-BT-09 para el alumbrado exterior y ITC-BT-07 para los cables enterrados, que deben ser de 0,6/1 kV). La solución es un circuito propio para el jardín, con su sección calculada por caída de tensión (que también le dará más corriente de cortocircuito) o un automático de curva B, cuyo magnético necesita solo 5·In = 50 A. Lo hace una empresa instaladora.
</details>

## Resumen

- En cada punto hacen falta dos corrientes: la **máxima** (red fuerte, c = 1,10, conductores a 20 °C), para el poder de corte y la I²t que deja pasar el aparato, y la **mínima** (red débil, c = 0,95, conductores calientes, al final del circuito), para comprobar que el disparo magnético actúa: **Icc mín > Im** (10·In en la curva C).
- En una vivienda monofásica en TT la falta que manda es la **fase-neutro**; su bucle suma la fuente, (2·Z1 + Z0)/3, y la fase y el neutro de cada tramo. La fase-tierra en TT son pocos amperios y es cosa del diferencial.
- Vivienda de referencia: caja de protección y medida 3,40/2,45 kA; cuadro general **2,12/1,48 kA**; final de los circuitos, de 296 A (C6) a 1,29 kA (C3) como máximo y de 212 A (C6) a 909 A (C3) como mínimo. Todos los circuitos disparan en magnético con al menos el doble de margen. Local comercial: 4,92 kA trifásica en el cuadro general.
- El método de la GUÍA-BT-ANEXO 3, **0,8·U/R**, da 4,09 kA en el cuadro, casi el doble: vale para el poder de corte si el centro de transformación está fuera del edificio y nunca para el mínimo.
- pandapower reproduce el cálculo si cada tramo de baja tensión lleva **Z0 = Zfase + 3·Zneutro**; sus mínimos son un 5 % menores porque usa cmin = 0,90.
- Si el magnético dispara, el conductor apenas se calienta durante la falta (de 70 a 71 °C en el C6); los 145 °C de la guía equivalen a una falta de medio segundo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué en las barras del centro de transformación la falta fase-tierra da más corriente que la trifásica, y en la caja de protección y medida de la vivienda, menos de la mitad?</summary>

En barras, la falta fase-tierra ve (2·Z1 + Z0)/3 y la trifásica, Z1. En un transformador Dyn, la impedancia homopolar vista desde el lado de baja es la de cortocircuito del propio transformador, ligeramente menor que la directa total (que incluye además la red de media tensión, que el triángulo no deja pasar a la secuencia homopolar). Con Z0 algo menor que Z1, el bucle fase-tierra es algo menor que Z1 y la corriente, algo mayor: 20,12 frente a 19,21 kA.

En cuanto se suma cable, la falta fase-neutro añade la fase **y** el neutro de cada tramo, mientras que la trifásica solo una fase. A 158 m del centro de transformación el cable domina el bucle, y su contribución es casi el doble en la falta fase-neutro (más aún porque el neutro de la línea de la calle es de 150 mm², más fino que las fases de 240):

```python
z_lineas = complex(0.125, 0.085) * 0.150 + complex(0.641, 0.095) * 0.008
z_vuelta = complex(0.206, 0.087) * 0.150 + complex(0.641, 0.095) * 0.008
print(round(abs(z_vuelta) / abs(z_lineas), 2), round(3402 / 6668, 2))  # => 1.41 0.51
```

El camino de vuelta tiene un 41 % más de impedancia que el de ida y, con la fuente, deja la corriente fase-neutro en la mitad de la trifásica.
</details>

<details class="ej" markdown="1">
<summary>2. Un edificio tiene el centro de transformación en el sótano, a 15 m de la caja general de protección, y la derivación individual de un piso es de 10 mm² y 25 m. Calcula la corriente máxima fase-neutro en el cuadro con el método de la guía y con la impedancia real (mismo transformador, la misma fuente que la vivienda de referencia y 15 m de la línea de 240/150 mm²). ¿Basta un interruptor general de 4,5 kA?</summary>

```python
fuente = (2 * complex(0.003809, 0.012660) + complex(0.002860, 0.011075)) / 3
z_cgp = fuente + complex(0.125 + 0.206, 0.085 + 0.087) * 0.015
z_cuadro = z_cgp + bucle_cobre(10, 25, 20)
guia = 0.8 * 230 / (0.018 * 2 * 25 / 10)
print(round(icc(z_cgp, "max")), round(icc(z_cuadro, "max")), round(guia))  # => 14970 2401 2044
```

En la caja general de protección hay 15,0 kA, y en el cuadro, 2,40 kA: un interruptor general de 4,5 kA basta. Pero fíjate en el método de la guía: 2,04 kA, **menos** que el real. Con el centro de transformación dentro del edificio, la red aguas arriba casi no limita, el 80 % de tensión en el origen se queda corto y el método simplificado deja de estar del lado seguro. Es justo el caso que la guía excluye («habría que considerar todas las impedancias»). Y en la caja general de protección, con 15 kA, sus fusibles y cualquier aparato que se monte allí necesitan un poder de corte muy superior al de una vivienda en una calle.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas una memoria que comprueba «Icc mín > 10·In» en los circuitos de una vivienda con Icc mín = 0,8·230/R y R a 20 °C, con la resistencia de la derivación y del circuito. Para un C1 de 1,5 mm² y 40 m sale «cumple». ¿Por qué no te fías, y cómo lo rehaces?</summary>

Tiene tres errores, los tres del lado peligroso para un mínimo: usa la fórmula del máximo de la guía, que supone la red aguas arriba mucho más fuerte de lo que es; toma los conductores fríos, a 20 °C, en lugar de calientes; y no aplica el factor c = 0,95.

```python
r = 0.018 * 2 * (20 / 16 + 40 / 1.5)
memoria = 0.8 * 230 / r
z_real = Z_CUADRO["min"] + bucle_cobre(1.5, 40, 70)
print(round(memoria), round(icc(z_real, "min")))  # => 183 155
```

La memoria da 183 A; el cálculo con la red real, la temperatura de servicio y c = 0,95 da 155 A. Para el C10 del C1 los dos cumplen (100 A), pero el margen real es de un 55 %, no de un 83 %, y con un automático de 16 A en ese mismo circuito el cálculo correcto **no** cumpliría (155 < 160) mientras la memoria diría que sí. Rehazlo con la impedancia de bucle desde la caja de protección y medida (que da la distribuidora o se calcula como en el capítulo 3), los conductores calientes y el factor c mínimo.
</details>
