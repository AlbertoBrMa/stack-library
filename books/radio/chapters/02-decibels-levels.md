# Decibelios y niveles

En una hoja de datos de un módulo de radio vas a leer «+14 dBm», «−120 dBm», «ganancia de 2 dBi» y «figura de ruido de 6 dB», y ninguna de esas cifras se parece a una potencia que puedas imaginar. Un receptor que capta −120 dBm está recibiendo una billonésima de vatio (10⁻¹⁵ W): intentar sumar, restar y comparar esas cantidades en vatios es una pesadilla. El **decibelio** existe para que las cuentas de un enlace se hagan con sumas y restas.

Este capítulo define el decibelio, los niveles absolutos como dBm, y cómo se combinan las etapas de una cadena de radio. Terminará con la fórmula de Friis, que dice cuánto ruido añade una cadena de etapas, y que decide qué va primero: el amplificador de bajo ruido o el filtro. Todo lo que hagas después en el libro (presupuesto de enlace, sensibilidad del receptor, ruido de fase) se apoya en estas cuentas.

## Por qué logaritmos

Una cadena de radio multiplica ganancias: un amplificador de 100 veces y otro de 10 veces dan 1000 veces. Para seguir la cuenta sin manejar números enormes o diminutos, tomamos logaritmos. El logaritmo convierte multiplicaciones en sumas, y el factor 10 de la definición hace que el resultado sea un número corto:

**Relación de potencias en decibelios:** G (dB) = 10 · log₁₀(P₂ / P₁)

Con esa definición, las cifras más útiles para memorizar son estas:

| Relación lineal de potencia | En dB |
|---|---|
| 2 | 3 dB |
| 10 | 10 dB |
| 100 | 20 dB |
| 1000 | 30 dB |
| 1/2 | −3 dB |

Hay que fijarse en una cosa: un decibelio es siempre una **relación**, un cociente entre dos potencias. No mide nada por sí mismo, igual que «el doble» no mide nada. Para medir hace falta una referencia.

```python
from math import log10

def db(relacion):
    return 10 * log10(relacion)

print(round(db(2), 2))  # => 3.01
print(round(db(100), 2))  # => 20.0
```

Un detalle que confunde a todo el mundo: cuando la magnitud es una **tensión** o una **corriente**, la relación se toma con 20 · log₁₀ porque la potencia es proporcional al cuadrado de la tensión (con la misma impedancia). Así, duplicar la tensión son 6 dB, y no 3. Si mezclas las dos fórmulas en un mismo cálculo, te saldrá un error de 6 dB, que es justo el error que se nota en un presupuesto.

## Niveles absolutos: dBm y dBW

Un decibelio relativo se queda corto cuando necesitas decir cuánta potencia hay en un punto. Para eso se toma una referencia fija. En radio, la habitual es el milivatio:

**Nivel en dBm:** P (dBm) = 10 · log₁₀(P / 1 mW)

Así, 1 mW son 0 dBm, 1 W son +30 dBm y 1 µW son −30 dBm. El dBm tiene la ventaja de que puedes sumar y restar niveles y ganancias sin cambiar de unidad: un transmisor de +14 dBm con una antena de +2 dBi emite unos +16 dBm hacia la dirección de máxima radiación, y una pérdida de 6 dB en un cable deja +10 dBm a la entrada de la antena.

```python
from math import log10

def dbm(watios):
    return 10 * log10(watios / 1e-3)

def watios(nivel_dbm):
    return 1e-3 * 10 ** (nivel_dbm / 10)

print(round(dbm(1), 1))  # => 30.0
print(round(watios(14) * 1000, 2))  # => 25.12
```

Fíjate en que +14 dBm son 25 mW, no 14 mW. Es un error típico leer el dBm como si fuese lineal. Los módulos de bajo coste suelen trabajar en el rango de milivatios, y por eso su potencia se da en dBm; la potencia máxima que permite la normativa de cada banda se verá en el capítulo 22.

Para la potencia de ruido el dBm también es el lenguaje natural. En el capítulo 1 vimos que el suelo de ruido térmico es de −174 dBm por hercio a 290 K. Un receptor que mide 10 kHz tiene suelo de −134 dBm, y eso sale de sumar 40 dB a −174 dBm sin hacer ninguna multiplicación.

## Cuentas de cascada: ganancia y pérdida

Un enlace es una cadena: transmisor, cable, antena, aire, antena, cable, filtro, amplificador, mezclador. Cada eslabón tiene una **ganancia** (positiva, si amplifica) o una **pérdida** (negativa, o una ganancia negativa en dB). El nivel a la salida de cada bloque es el de la entrada más la suma de lo que se gana y lo que se pierde hasta ese punto.

Para un enlace de referencia de este libro, a 868 MHz, con 14 dBm a la salida del transmisor, antenas de 2 dBi en los dos extremos y una distancia de 1 km en campo libre, la pérdida de espacio libre es

FSPL (dB) = 32,44 + 20 · log₁₀(d en km) + 20 · log₁₀(f en MHz)

Con d = 1 km y f = 868 MHz, FSPL = 32,44 + 0 + 58,77 ≈ 91,2 dB. El nivel en el receptor es entonces

P_rx = 14 + 2 + 2 − 91,2 = −73,2 dBm

```python
from math import log10

def fspl_db(d_km, f_mhz):
    return 32.44 + 20 * log10(d_km) + 20 * log10(f_mhz)

p_rx = 14 + 2 + 2 - fspl_db(1, 868)
print(round(fspl_db(1, 868), 1))  # => 91.2
print(round(p_rx, 1))  # => -73.2
```

La fórmula de FSPL (*free space path loss*) se deduce en *Electromagnetismo y ondas* (capítulo 27, sobre enlaces y antenas); aquí solo la usamos. Cuando mires un presupuesto real, recuerda que 91 dB de pérdida es un factor de 10⁹ en potencia: por eso con 14 dBm de transmisión el receptor ve un nivel de milivatio por diez millones.

## Ruido en cascada: la fórmula de Friis

La cadena también añade ruido. Cada etapa tiene una **figura de ruido** *F*: la relación entre la relación señal/ruido a la entrada y la que hay a la salida, medida con la entrada a 290 K. Un amplificador ideal, sin ruido propio, tiene *F* = 1 (0 dB). Un amplificador real siempre tiene *F* > 1. Se da en dB como **NF** = 10 · log₁₀(F).

La cuestión importante es que el ruido de la primera etapa cuenta casi entero, y el de las siguientes, cada vez menos, porque se divide entre la ganancia que llevan delante. La **fórmula de Friis** lo expresa así para dos etapas (y se extiende a cualquier número):

F_total = F₁ + (F₂ − 1) / G₁

Con *F* y *G* en veces, no en dB. El segundo término es el ruido de la segunda etapa, y está dividido por *G₁*: un amplificador de ganancia grande delante de un mezclador ruidoso casi se come el ruido de este.

```python
from math import log10

def db_a_veces(db):
    return 10 ** (db / 10)

def veces_a_db(veces):
    return 10 * log10(veces)

f1 = db_a_veces(1.0)    # LNA: NF 1 dB
g1 = db_a_veces(15.0)   # LNA: ganancia 15 dB
f2 = db_a_veces(8.0)    # mezclador: NF 8 dB, después del LNA

f_con_lna = f1 + (f2 - 1) / g1
print(round(veces_a_db(f_con_lna), 2))  # => 1.54
print(round(veces_a_db(f2), 2))  # => 8.0
```

Con el amplificador de bajo ruido delante, la cadena entera tiene una figura de 1,54 dB. Sin él, el mezclador es lo primero que ve la señal y la cadena tiene 8 dB. Son 6,5 dB de diferencia en la sensibilidad, que se traducen en alcance. Esa es la regla práctica de todo receptor: **el primer bloque decide casi todo el ruido**, así que el amplificador de entrada tiene que ser silencioso y con ganancia suficiente para que las etapas siguientes no le añadan ruido apreciable.

La figura muestra cómo cambia la figura total según la ganancia del primer bloque, para tres valores de NF del segundo: mientras la ganancia sea baja, la segunda etapa domina; a partir de unos 15 dB, la curva se aplana.

![Gráfica de la figura de ruido total de dos etapas en función de la ganancia de la primera, para tres figuras de ruido de la segunda etapa (5, 8 y 12 dB). La primera etapa tiene 1 dB de figura de ruido. Las tres curvas bajan con la ganancia y se aplanan hacia 15 dB, y la curva de la segunda etapa más ruidosa queda arriba.](figures/02-rf-cascade-nf.svg "La ganancia del primer bloque reduce el ruido de la segunda etapa")

## Sensibilidad: el ruido pone el límite

Juntando las piezas del capítulo 1 y de este, la potencia mínima que un receptor puede recibir para que la señal sea útil es

S_min (dBm) = −174 + 10 · log₁₀(B) + NF + (S/N)_min

El primer término es el ruido térmico por hercio, el segundo el ancho de banda que mide el receptor, el tercero la figura de ruido de la cadena y el último la relación señal/ruido mínima que el demodulador necesita para entregar datos sin errores. Cada término tiene su capítulo: el ancho de banda lo fija el tipo de modulación (capítulos 12 y 13), la NF la cadena (capítulo 15) y la relación S/N mínima es la que mide la tasa de error (capítulo 15 y el 20 con LoRa).

```python
from math import log10

def sensibilidad_dbm(b_hz, nf_db, snr_min_db):
    return -174 + 10 * log10(b_hz) + nf_db + snr_min_db

# Ejemplo ilustrativo: 125 kHz de ancho de banda, NF 6 dB, S/N mínimo de 10 dB
print(round(sensibilidad_dbm(125e3, 6, 10), 1))  # => -107.0
```

El resultado, −107 dBm, es un ejemplo de cálculo y no una cifra de ningún módulo. Para un módulo real, la sensibilidad es la que dé su hoja de datos, y nunca se calcula a ojo, porque depende de detalles de la demodulación que la hoja mide. Cuando veas una sensibilidad en un datasheet, compara su forma con esta fórmula: si un fabricante dice −120 dBm con un ancho de banda de 500 kHz, puedes calcular cuánta NF y cuánta S/N está usando por debajo de la cifra.

## Resumen

- El **decibelio** es un cociente: 10 · log₁₀ para potencias y 20 · log₁₀ para tensiones y corrientes. Duplicar la potencia son 3 dB; duplicar la tensión, 6 dB.
- El **dBm** es un nivel absoluto respecto a 1 mW. Sumar ganancias y pérdidas en dB es sumar y restar en la cadena.
- La **pérdida de espacio libre** a 1 km y 868 MHz es de unos 91,2 dB; con 14 dBm y dos antenas de 2 dBi, el receptor recibe unos −73 dBm en campo libre.
- La **figura de ruido** de una cadena sale de la fórmula de Friis: lo que pone la primera etapa domina, y un amplificador de bajo ruido con buena ganancia delante protege la cadena.
- La **sensibilidad** es −174 dBm + 10 log₁₀(B) + NF + (S/N)_min, y mide el suelo que el receptor no puede bajar.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Sumar y restar en dB</summary>

Un transmisor entrega +10 dBm a un cable que tiene 3 dB de pérdida. La antena tiene +2 dBi. ¿Qué potencia radia, en dBm y en milivatios?

Solución: a la entrada de la antena llegan 10 − 3 = +7 dBm. La antena añade +2 dBi, así que radia +9 dBm en la dirección de máxima ganancia. Pasado a milivatios: 10^(9/10) ≈ 7,9 mW. Compruébalo con `print(round(10 ** (9 / 10), 1))`, que da 7.9. Fíjate en que no hemos multiplicado nada: solo sumado en dB.

</details>

<details class="ej" markdown="1">
<summary>2. ¿Qué pasa si el amplificador de entrada tiene menos ganancia?</summary>

Repite el cálculo de Friis con la misma cadena (LNA de NF 1 dB, mezclador de NF 8 dB), pero con una ganancia de 6 dB en el LNA en lugar de 15 dB. ¿Cuánto empeora la figura total?

Solución: g₁ = 10^(6/10) ≈ 3,98 y F_total = 1,259 + (6,31 − 1)/3,98 ≈ 1,259 + 1,335 = 2,594, es decir, NF ≈ 4,14 dB. Con 15 dB daba 1,54 dB; con 6 dB, 4,14 dB. Empeora unos 2,6 dB, y la mitad de esa diferencia viene del mezclador, que ahora pesa más. Compruébalo con `print(round(10 * log10(1.2589 + 5.31 / 10 ** 0.6), 2))`, que da 4.14. Conclusión práctica: el amplificador de entrada necesita ganancia para tapar el ruido del resto.

</details>

<details class="ej" markdown="1">
<summary>3. Un enlace a 2,4 GHz, a 300 m</summary>

Calcula la pérdida de espacio libre a 300 m y 2400 MHz. Si la potencia de salida es +13 dBm y las antenas son de 2 dBi cada una, ¿qué nivel llega al receptor?

Solución: d = 0,3 km, f = 2400 MHz. FSPL = 32,44 + 20 · log₁₀(0,3) + 20 · log₁₀(2400) = 32,44 − 10,46 + 67,60 ≈ 89,58 dB. Nivel: 13 + 2 + 2 − 89,6 ≈ −72,6 dBm. Llama la atención que, a casi el triple de frecuencia y a un tercio de distancia, la pérdida es parecida a la del caso de 1 km y 868 MHz: la frecuencia cuenta igual que la distancia en la fórmula, y por eso el 2,4 GHz pierde más a igualdad de distancia. Compruébalo con `print(round(32.44 + 20 * log10(0.3) + 20 * log10(2400), 1))`, que da 89.6.

</details>
