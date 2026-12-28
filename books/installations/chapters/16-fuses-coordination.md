# Fusibles y coordinación con el cable

Un cable no sabe qué aparato lo protege. Solo sabe cuánto calor recibe y cuánto puede evacuar, y si la temperatura de su aislamiento pasa de cierto valor durante el tiempo suficiente, envejece, se ablanda o arde. Proteger un cable es, por tanto, un problema de tiempos: el aparato tiene que cortar antes de que el conductor llegue a su temperatura límite, tanto en una sobrecarga que dura minutos como en un cortocircuito que dura milisegundos. El capítulo 15 explicó cómo responde un automático; este cuenta cómo responde el otro protector clásico, el **fusible**, y cómo se casan los dos con el cable.

Verás el fusible por dentro y sus clases (gG y aM, UNE-EN 60269), las **puertas** de tiempo-corriente que la norma impone y una curva del libro que pasa por ellas, las dos condiciones de sobrecarga (`IB ≤ In ≤ Iz` e `I2 ≤ 1,45·Iz`) y de dónde sale el 1,45, la condición de cortocircuito `I²t ≤ k²·S²` con su `k` calculado desde la física del cobre, y la **longitud máxima protegida** del método de la Guía Técnica de la ITC-BT-22. Necesitas las intensidades admisibles del capítulo 6, las corrientes de cortocircuito del capítulo 8 y el automático del capítulo 15. La calculadora del capítulo 9 hace con estas reglas las cuentas de toda la vivienda; aquí se explica de dónde salen.

## El fusible por dentro

Un cartucho fusible de baja tensión es un tubo de cerámica con dos contactos (casquillos o cuchillas) unidos por uno o varios **elementos fusibles**: tiras finas de plata o cobre con estrechamientos calibrados, rodeadas de **arena de sílice** compactada. Con la corriente nominal, la tira se calienta poco y el calor sale por los contactos y la arena. Con una sobreintensidad, los estrechamientos (donde la sección es menor y la densidad de corriente mayor) llegan a la temperatura de fusión, el metal se funde en varios puntos a la vez y aparecen varios arcos en serie. La arena los enfría, absorbe su energía fundiéndose a su vez (deja dentro unas piezas vítreas, las fulguritas) y los apaga.

El funcionamiento tiene dos fases con nombre propio. El **prearco** va desde que empieza la sobreintensidad hasta que el elemento se funde; el **arco**, desde ahí hasta que la corriente se anula. Con corrientes grandes, el prearco dura menos de un milisegundo, la tensión de los arcos en serie supera enseguida a la de la red y el fusible **limita** la corriente antes de su primera cresta, como el automático limitador del capítulo 15, y a menudo mejor. Por eso los fusibles tienen poderes de corte de 50 a 120 kA con un tamaño pequeño, y por eso siguen en las cajas generales de protección y en las cajas de protección y medida de las distribuidoras.

Con sobrecargas moderadas, el problema es el contrario: la tira tendría que llegar a la temperatura de fusión del cobre o la plata (más de 900 °C) sin que nada alrededor sufra. El truco es el **efecto M** (por Metcalf): una gota de estaño o de una aleación de bajo punto de fusión depositada en la tira. Al llegar a unos 230 °C, el estaño se funde y se difunde en la plata o el cobre, formando una aleación de mucha más resistencia y menor punto de fusión justo en ese punto, que se rompe allí. Así el fusible corta las sobrecargas a temperaturas que no dañan el portafusibles.

Un fusible tiene virtudes que el automático no tiene: no envejece mecánicamente, limita mucho y es barato. Y tiene inconvenientes: hay que sustituirlo (con un cartucho idéntico, y aquí está la tentación de poner «uno más gordo»), funde solo la fase afectada (un motor trifásico puede quedarse a dos fases) y su curva no se ajusta. La Guía Técnica de la ITC-BT-22 recomienda automáticos en lugar de fusibles en las instalaciones análogas a las domésticas, también en los locales de pública concurrencia, para restablecer el servicio cuanto antes.

## Las clases: gG y aM

La Guía Técnica de la ITC-BT-22 recoge cómo se nombran los cartuchos de la serie UNE-EN 60269: dos letras. La primera dice en qué zona corta: **g** (*general*), cualquier corriente desde la que lo funde hasta su poder de corte, sobrecargas incluidas; **a** (*acompañamiento*), solo desde un múltiplo de su corriente asignada, así que no protege contra sobrecargas y tiene que ir con otro aparato que lo haga. La segunda dice para qué: **G**, uso general (cables); **M**, motores; **Tr**, transformadores; **B**, líneas largas; **R**, semiconductores; **D**, retardados.

Las dos que verás en una instalación son el **gG** (antes gL), el fusible de los cables, el de la caja general de protección y el de la caja de protección y medida, y el **aM**, el de los motores: aguanta sin fundir los arranques (varias veces la nominal durante segundos) y deja la sobrecarga al relé térmico del arrancador (capítulo 20). La guía de formación de Mersen sobre la IEC 60269 da sus puertas: un aM no debe fundir en menos de 60 s a 4 veces su corriente asignada, y tiene que fundir en menos de 60 s a 6,3 veces.

Para los gG, la norma fija dos **corrientes convencionales** y un tiempo convencional. Con la **corriente convencional de no fusión** `Inf = 1,25·In`, el fusible no debe fundir en el tiempo convencional; con la **de fusión** `If`, tiene que fundir antes. La Guía de la ITC-BT-22 da `If`:

| Corriente asignada | If | Tiempo convencional |
|---|---|---|
| In ≤ 4 A | 2,1·In | — |
| 4 A < In < 16 A | 1,9·In | — |
| 16 A ≤ In ≤ 63 A | 1,6·In | 1 h |
| 63 A < In ≤ 160 A | 1,6·In | 2 h |

(los tiempos convencionales, de la tabla 6 de la especificación GSCL004 de Enel, que reproduce la IEC 60269). Fíjate en el 1,6: es mayor que el 1,45 de los automáticos de la UNE-EN 60898-1. Un fusible gG necesita más sobrecarga para garantizar el corte, y eso se paga en la elección del calibre.

## Las puertas de la norma

Una curva de fusión no se fija punto a punto: la norma no puede obligar a todos los fabricantes a fabricar la misma tira. Lo que impone son **puertas**: para cada calibre, una corriente por debajo de la cual el fusible no puede fundir en menos de cierto tiempo y otra por encima de la cual tiene que haber fundido. Así cualquier gG de 63 A se puede cambiar por otro gG de 63 A de otro fabricante y la coordinación sigue valiendo. La especificación GSCL004 de Enel (pública) reproduce las de la IEC 60269:

| In (A) | Imin a 10 s | Imax a 5 s | Imin a 0,1 s | Imax a 0,1 s |
|---|---|---|---|---|
| 25 | 52 | 110 | 150 | 260 |
| 40 | 95 | 190 | 260 | 450 |
| 50 | 125 | 250 | 350 | 610 |
| 63 | 160 | 320 | 450 | 820 |
| 80 | 215 | 425 | 610 | 1100 |
| 100 | 290 | 580 | 820 | 1450 |
| 125 | 355 | 715 | 1100 | 1910 |
| 160 | 460 | 950 | 1450 | 2590 |

Se leen así: un gG de 63 A con 160 A tarda al menos 10 s en fundir (no salta con un arranque); con 320 A funde en 5 s como mucho; con 450 A tarda al menos 0,1 s, y con 820 A, como mucho 0,1 s.

Para hacer cuentas hace falta una curva continua. La del libro tiene la forma de la del bimetal del capítulo 15, con una asíntota (no funde nunca) en 1,4·In, entre `Inf` e `If`, y un exponente que se ajusta para pasar por el centro geométrico de la puerta de 5 a 10 s y de la de 0,1 s:

```python
import math

PUERTAS = {25: (52, 110, 150, 260), 63: (160, 320, 450, 820), 100: (290, 580, 820, 1450)}


def fusible_gg(calibre):
    """Curva de fusión del libro, t(I) = A / ((I/Ia)^n − 1), ajustada a las puertas."""
    i10, i5, i01_min, i01_max = PUERTAS[calibre]
    ia = 1.4 * calibre
    x1, t1 = math.sqrt(i10 * i5) / ia, math.sqrt(10 * 5)
    x2, t2 = math.sqrt(i01_min * i01_max) / ia, 0.1
    lo, hi = 0.5, 10.0
    for _ in range(80):                  # el cociente crece con n: bisección
        n = (lo + hi) / 2
        lo, hi = (n, hi) if (x2**n - 1) / (x1**n - 1) < t1 / t2 else (lo, n)
    a = t1 * (x1**n - 1)
    return lambda i: math.inf if i <= ia else a / ((i / ia) ** n - 1)


for calibre, (i10, i5, i01_min, i01_max) in PUERTAS.items():
    t = fusible_gg(calibre)
    dentro = t(i10) >= 10 and t(i5) <= 5 and t(i01_min) >= 0.1 and t(i01_max) <= 0.1
    print(calibre, dentro, round(t(1.6 * calibre)), t(1.25 * calibre))
```

```text
25 True 254 inf
63 True 513 inf
100 True 951 inf
```

Las tres curvas pasan por todas sus puertas, funden a 1,6·In en unos minutos (muy por debajo del tiempo convencional) y no funden nunca a 1,25·In. No son la curva de ningún fabricante, pero cumplen lo que cualquiera de ellos tiene que cumplir, que es lo que importa para coordinar.

![Gráfica tiempo-corriente en escala doble logarítmica, corriente de 20 A a 5000 A y tiempo de 0,005 s a 10 000 s. Tres curvas de fusión del libro, para fusibles gG de 25, 100 y 250 A, bajan desde una asíntota vertical en 1,4 veces su corriente asignada (35, 140 y 350 A). Sobre cada curva hay tres barras gruesas del color de la curva con las puertas de la IEC 60269: dos segmentos horizontales a 10 s y 5 s (de 52 a 110 A para 25 A, de 290 a 580 A para 100 A, de 750 a 1650 A para 250 A) y un segmento horizontal a 0,1 s (de 150 a 260 A, de 820 a 1450 A y de 2590 a 4500 A). Las tres curvas cruzan sus segmentos por dentro.](figures/16-fuse-gates.svg "Las curvas de fusión del libro para tres fusibles gG pasan por las puertas de la IEC 60269 (barras gruesas)")

## Coordinar con el cable: la sobrecarga

La Guía Técnica de la ITC-BT-22, siguiendo la UNE 20460-4-43, pide que el aparato que protege un cable contra sobrecargas cumpla dos condiciones:

```text
1)  IB ≤ In ≤ Iz
2)  I2 ≤ 1,45 · Iz
```

`IB` es la corriente de diseño del circuito (de la previsión de cargas, capítulo 4), `Iz` la intensidad admisible del cable en su forma de instalación (capítulo 6), `In` la corriente asignada del aparato (o la regulada, si es regulable) e `I2` la que asegura su actuación en el tiempo convencional: 1,45·In en los automáticos de la UNE-EN 60898-1 y en los diferenciales con protección magnetotérmica de la UNE-EN 61009, 1,30·In en los de la UNE-EN 60947-2 y `If` en los fusibles.

La primera condición dice algo obvio: el aparato no debe saltar con la carga normal y no debe dejar pasar más que lo que el cable aguanta. La segunda es la interesante. Un aparato no dispara en `In` exacto: entre `In` y `I2` hay una franja en la que puede tardar hasta una hora o no disparar. La segunda condición acota lo que el cable sufre en esa franja. ¿Por qué 1,45? Porque con 1,45 veces su intensidad admisible un cable no se quema: se calienta por encima de su temperatura de servicio, y eso, durante el tiempo convencional y pocas veces en su vida, se admite. Con el balance térmico del capítulo 6 (el calentamiento crece con `I²`), un cable al aire a 40 °C que llega a su máximo de servicio con `Iz`:

```python
for aislamiento, t_ambiente, t_servicio in (("PVC", 40, 70), ("XLPE", 40, 90)):
    t_145 = t_ambiente + (t_servicio - t_ambiente) * 1.45**2
    print(aislamiento, round(t_145, 1))
```

```text
PVC 103.1
XLPE 145.1
```

Un PVC a unos 100 °C o un XLPE a unos 145 °C durante una hora envejecen más deprisa, pero no fallan; con eso se diseñó la regla. La consecuencia práctica es que el tipo de aparato cambia el calibre que se puede usar con el mismo cable. Con un automático modular, `I2 = 1,45·In` y la segunda condición se cumple sola si se cumple la primera. Con un fusible gG, `I2 = 1,6·In`, y hay que pedir `In ≤ 1,45/1,6·Iz ≈ 0,9·Iz`:

```python
I2_SOBRE_IN = {"automatico_60898": 1.45, "automatico_60947": 1.30, "fusible_gg": 1.60}


def protege_sobrecarga(ib, i_n, iz, aparato):
    """Las dos condiciones de la Guía de la ITC-BT-22 (In ≥ 16 A en los fusibles)."""
    return ib <= i_n <= iz and I2_SOBRE_IN[aparato] * i_n <= 1.45 * iz


iz = 21.0        # A: Cu 2,5 mm², PVC, dos cargados, método B1 (Guía de la ITC-BT-19, tabla A)
print(protege_sobrecarga(14, 20, iz, "automatico_60898"))   # => True
print(protege_sobrecarga(14, 20, iz, "fusible_gg"))         # => False
print(protege_sobrecarga(14, 16, iz, "fusible_gg"))         # => True
print(round(1.45 / 1.6, 3))                                 # => 0.906
```

El 21 A es la intensidad admisible de un circuito monofásico de cobre de 2,5 mm² con aislamiento de PVC (o termoplástico Z1, que la Guía equipara) en tubo empotrado (método B1), de la tabla A de la Guía Técnica de la ITC-BT-19, a 40 °C. Un automático de 20 A lo protege; un fusible de 20 A, no. La figura lo pone en una recta.

![Dos rectas de corriente, de 10 A a 35 A, una encima de otra, para un cable de cobre de 2,5 mm² con Iz = 21 A y 1,45·Iz = 30,45 A, marcados con líneas verticales que cruzan las dos. En la de arriba, un automático de 20 A de la UNE-EN 60898-1: IB = 14 A, In = 20 A e I2 = 29 A, que queda a la izquierda de 1,45·Iz; un rótulo dice «cumple». En la de abajo, un fusible gG de 20 A: IB = 14 A, In = 20 A e If = 32 A, a la derecha de 1,45·Iz; un rótulo dice «no cumple: hace falta In ≤ 18,9 A».](figures/16-coordination.svg "Con el mismo cable, un automático de 20 A cumple la regla del 1,45 y un fusible gG de 20 A no")

Dos detalles del texto de la Guía que suelen olvidarse. El primero: el aparato contra sobrecargas va donde la intensidad admisible del cable baja (cambia la sección, el tipo de cable o la forma de instalación), salvo que el tramo entre el cambio y el aparato no tenga derivaciones ni tomas y esté protegido contra cortocircuitos, o no pase de 3 m y se haya instalado minimizando el riesgo. El segundo: se puede omitir la protección contra sobrecargas en circuitos donde un corte imprevisto sería peligroso (la excitación de una máquina, el electroimán de una grúa, los equipos contra incendios) y en canalizaciones que no pueden sobrecargarse (un termo o una luminaria con su propio consumo fijo, por debajo de la `Iz` del cable). En los dos casos, la protección contra cortocircuitos sigue siendo obligatoria.

## Coordinar con el cable: el cortocircuito

Un cortocircuito dura tan poco que el cable no tiene tiempo de evacuar calor: todo el que se produce se queda en el cobre. Es un calentamiento **adiabático**, y con él la temperatura final depende solo de la integral `∫i²·dt`. El calor que produce un tramo de longitud `l` es `ρ(θ)·l/S·i²·dt`, y el que hace falta para subir su temperatura `dθ` es `c_v·S·l·dθ`, con `c_v` la capacidad calorífica por unidad de volumen. La resistividad del cobre crece linealmente con la temperatura, `ρ(θ) = ρ20·(β + θ)/(β + 20)` con β = 234,5 °C. Igualando y separando variables:

```text
∫ i²·dt = S² · c_v·(β + 20)/ρ20 · ln((β + θf)/(β + θi)) = k² · S²
```

La constante `k` agrupa las propiedades del conductor y las dos temperaturas: la inicial `θi`, la máxima de servicio del aislamiento (70 °C el PVC, 90 °C el XLPE), y la final `θf`, la máxima admisible en cortocircuito (160 °C el PVC, 250 °C el XLPE). Con las propiedades físicas del cobre (densidad 8,96 g/cm³ por calor específico 0,385 J/(g·K), unos 3,45 J/(cm³·K); resistividad a 20 °C de 1/58 Ω·mm²/m), la fórmula reproduce los valores de la tabla de la Guía de la ITC-BT-22:

```python
CV_CU = 3.45e-3          # J/(°C·mm³), capacidad calorífica del cobre por volumen
RHO20_CU = 1 / 58 / 1000  # Ω·mm, resistividad a 20 °C
BETA_CU = 234.5          # °C


def k_cobre(t_inicial, t_final):
    return math.sqrt(CV_CU * (BETA_CU + 20) / RHO20_CU
                     * math.log((BETA_CU + t_final) / (BETA_CU + t_inicial)))


print(round(k_cobre(70, 160)))     # => 115
print(round(k_cobre(90, 250)))     # => 143
```

115 para el PVC y 143 para el XLPE, los de la tabla (que da también 103 y 86 para el PVC de más de 300 mm², y 76 y 94 para el aluminio). La Guía exige `(I²t) ≤ k²·S²` tanto con la corriente de cortocircuito **máxima** como con la **mínima** del circuito, y las dos comprobaciones fallan por razones distintas:

- Con la **máxima**, el aparato es rápido, pero la corriente es enorme. Aquí no sirve leer un tiempo en la curva: cuenta la `I²t` que el aparato deja pasar, la de las curvas de limitación del fabricante o, como cota, la clase de limitación del capítulo 15. Para conductores pequeños es la comprobación difícil.
- Con la **mínima** (fase-neutro al final del circuito, con los conductores calientes: capítulo 8), la corriente es moderada, pero el aparato puede tardar mucho. Si un automático no llega a su umbral magnético, la falta la despeja el bimetal en segundos, y entonces `t ≤ (k·S/I)²` puede no cumplirse.

Para un cable de 1,5 mm² de PVC, `k²·S² = 29.756 A²s`. Con la corriente mínima de una falta lejana, de 100 A, eso son 3 s; con 300 A, 0,33 s:

```python
def t_admisible(k, s, i):
    """Tiempo (s) que un cortocircuito de I amperios tarda en llevar el cable a su límite."""
    return (k * s / i) ** 2


print(round(t_admisible(115, 1.5, 100), 2))     # => 2.98
print(round(t_admisible(115, 1.5, 300), 2))     # => 0.33
```

Por eso la Guía propone, para los automáticos, sustituir la comprobación con la corriente mínima por otra más fácil y casi siempre más exigente: que la corriente de cortocircuito mínima al final del circuito supere el umbral magnético, `Icc mín > Im`, tomando el valor alto de la franja (10·In en un C). Así la falta siempre la despeja el disparador magnético, en milisegundos, y el cable no se entera. Además reduce el riesgo de incendio: una falta que el bimetal tarda segundos en despejar es una falta que está segundos soltando calor dentro de una pared.

## La longitud máxima protegida

La condición `Icc mín > Im` se convierte en una **longitud máxima**: cuanto más largo es el circuito, más impedancia de bucle y menos corriente de falta al final. La Guía de la ITC-BT-22 da una fórmula práctica para circuitos monofásicos o trifásicos con neutro, con la falta fase-neutro (la mínima en un esquema TT):

```text
L = 0,8 · U · SF · γ / (Im · (1 + m))       m = SF/SN
```

`U` es la tensión fase-neutro (230 V), `SF` y `SN` las secciones de fase y de neutro, `γ` la conductividad del conductor caliente y `Im` la corriente que garantiza el disparo en 5 s (para los automáticos, el umbral magnético alto). El 0,8 supone que, durante la falta, la tensión en el origen del circuito cae al 80 % por la impedancia de la red de aguas arriba. Y `γ` es la del cobre a 20 °C, 56 m/(Ω·mm²), dividida por 1,5 para la temperatura de 145 °C que suponen las normas de cálculo en cortocircuito. Con eso, la Guía resuelve su propio ejemplo, un circuito de alumbrado de 2,5 mm² con un C16 y derivaciones de 1,5 mm²:

```python
GAMMA_CU = 56 / 1.5          # m/(Ω·mm²), cobre caliente (Guía de la ITC-BT-22)


def l_maxima(s_fase, i_m, m=1.0, u=230.0, gamma=GAMMA_CU):
    """Longitud máxima (m) protegida contra cortocircuitos, método de la Guía."""
    return 0.8 * u * s_fase * gamma / (i_m * (1 + m))


print(round(l_maxima(2.5, 10 * 16), 1))     # => 53.7
print(round(l_maxima(1.5, 10 * 16), 1))     # => 32.2
```

53,7 m y 32,2 m, como en la Guía. La figura de la Guía las combina en un triángulo: una derivación de 1,5 mm² que sale a `d` metros del cuadro solo puede medir `(L − d)·L'/L`, porque la impedancia del tramo principal ya ha consumido parte del margen. Con derivaciones cada 10 m, la quinta, a 50 m, solo puede tener 2,2 m.

![Esquema del método gráfico de la Guía de la ITC-BT-22. Una línea horizontal representa el circuito principal de 2,5 mm², que sale del origen O, a la izquierda, y mide como mucho L = 53,7 m; desde O baja una línea vertical de longitud L' = 32,2 m, la derivación de 1,5 mm² más larga posible si saliera del propio origen. La hipotenusa une el extremo de L' con el de L. A 10, 20, 30, 40 y 50 m de O salen derivaciones verticales hasta la hipotenusa, rotuladas con sus longitudes máximas: 26,2, 20,2, 14,2, 8,2 y 2,2 m.](figures/16-max-length.svg "El triángulo de la Guía: cada derivación puede ser tanto más larga cuanto más cerca del cuadro sale")

Aplicado a los circuitos de la vivienda de referencia (capítulo 4), con curva C y el valor alto de la franja, y con las otras dos curvas para comparar:

```python
circuitos = (("C1 iluminación", 10, 1.5), ("C2 tomas", 16, 2.5),
             ("C4 lavadora", 20, 4), ("C3 cocina", 25, 6))
for nombre, i_n, s in circuitos:
    largos = [round(l_maxima(s, f * i_n), 1) for f in (5, 10, 20)]
    print(nombre, largos)
```

```text
C1 iluminación [103.0, 51.5, 25.8]
C2 tomas [107.3, 53.7, 26.8]
C4 lavadora [137.4, 68.7, 34.3]
C3 cocina [164.9, 82.4, 41.2]
```

En una vivienda como la de referencia (unos 165 m² útiles), ningún circuito pasa de 30 o 40 m: con curva C sobra margen. Con curva D, la longitud se divide por dos, y un circuito de tomas de 2,5 mm² con un D16 solo estaría protegido hasta 27 m. Ese es el precio de la curva D del capítulo 15.

El método vale también para fusibles, usando como `Im` la corriente que los funde en 5 s, y ahí la puerta de la norma da el número sin más cuentas: un gG de 25 A funde en 5 s como mucho con 110 A. Un circuito de 4 mm² protegido por él:

```python
print(round(l_maxima(4, PUERTAS[25][1]), 1))     # => 124.9
```

Es una fórmula de bolsillo, con dos simplificaciones a la vista: el 0,8 fijo para la red de aguas arriba (que en una vivienda al final de una línea larga puede quedarse corto) y la reactancia del cable despreciada (razonable hasta unos 25 mm²). El capítulo 9 hace la cuenta con la impedancia de bucle real, desde el transformador.

## Con el ordenador

Escribe una función que, para un circuito, compruebe las tres cosas de este capítulo y diga cuál falla: la sobrecarga (las dos condiciones), el cortocircuito máximo (la `I²t` que deja pasar el aparato frente a `k²·S²`) y el mínimo (`Icc mín > Im` o, si no, el tiempo del bimetal frente a `t_admisible`). Para el bimetal usa el borde lento del capítulo 15 (`k = 1,40`, `τ = 140 s`), que es el caso peor dentro de la norma, y para la `I²t` máxima, la clase 3 de la tabla del capítulo 15.

```python
CLASE3_C = {4500: (28000, 37000, 45000, 55000), 6000: (40000, 52000, 63000, 75000)}


def i2t_clase3(i_n, icn):
    grupo = 0 if i_n <= 16 else 1 if i_n <= 32 else 2 if i_n <= 40 else 3
    return CLASE3_C[icn][grupo]


def t_bimetal_lento(m, k=1.40, tau=140.0):
    return math.inf if m <= k else tau * math.log(m * m / (m * m - k * k))


def revisa(ib, i_n, iz, s, k, icc_max, icn, icc_min):
    """Fallos de un circuito protegido por un automático C de la UNE-EN 60898-1."""
    fallos = []
    if not protege_sobrecarga(ib, i_n, iz, "automatico_60898"):
        fallos.append("sobrecarga")
    if icc_max > icn:
        fallos.append("poder de corte")
    elif i2t_clase3(i_n, icn) > (k * s) ** 2:
        fallos.append("I2t máxima: pedir la curva del fabricante")
    if icc_min <= 10 * i_n:
        t = t_bimetal_lento(icc_min / i_n)
        fallos.append(f"Icc mín < Im: el bimetal tarda {t:.1f} s "
                      f"(el cable aguanta {t_admisible(k, s, icc_min):.1f} s)")
    return fallos or ["correcto"]


print(revisa(ib=8, i_n=16, iz=21, s=2.5, k=115, icc_max=3400, icn=4500, icc_min=420))
print(revisa(ib=8, i_n=10, iz=15, s=1.5, k=115, icc_max=3400, icn=6000, icc_min=420))
```

```text
['correcto']
['I2t máxima: pedir la curva del fabricante']
```

El segundo caso es el del capítulo 15: un C10 de 6 kA puede dejar pasar, según su clase, hasta 40.000 A²s, por encima de los 29.756 A²s del 1,5 mm². No significa que el cable no esté protegido; significa que la marca de la clase no basta y hay que ir a la curva de `I²t` del fabricante para la corriente real (3,4 kA, no 6 kA). Prueba el tercer fallo con la avería de abajo.

## Avería

Un estudio sobre papel. Un cobertizo al fondo de una parcela se alimenta desde el cuadro de la vivienda con un circuito de alumbrado de cobre de 1,5 mm² (PVC) protegido por un C10, de 70 m porque la caseta está lejos. Un día, un portalámparas mal apretado provoca un cortocircuito franco fase-neutro en el cobertizo. El automático salta, pero después se ve que el aislamiento del cable está ennegrecido en algunos tramos y blando en otros. La hoja de cálculo con la que se hizo la instalación solo comprobaba la caída de tensión del circuito con la carga, y daba por buena la protección «porque hay un automático».

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Con el método de la Guía, la longitud máxima protegida de un 1,5 mm² con C10 es 51,5 m; el circuito mide 70. La corriente de falta al final, con la misma aproximación (80 % de la tensión, conductor caliente):

```python
i_falta = 0.8 * 230 / (2 * 70 / (GAMMA_CU * 1.5))
m = i_falta / 10
t = t_bimetal_lento(m)
print(round(i_falta, 1), round(m, 2))                       # => 73.6 7.36
print(round(t, 2), round(i_falta**2 * t), round((115 * 1.5) ** 2))   # => 5.16 27949 29756
```

73,6 A son 7,4 veces la nominal: dentro de la franja magnética de un C10 (de 5 a 10·In), así que el magnético puede no actuar. Si no actúa, dispara el bimetal, y en el borde lento de la norma tarda unos 5 s. En ese tiempo el cable recibe unos 27.950 A²s, el 94 % de lo que admite su aislamiento antes de pasar de 160 °C. Cumple por los pelos la condición de la `I²t`, que es justo lo que se ve: un cable que ha llegado cerca de su temperatura límite y se ha dañado sin arder. Con una falta no del todo franca (un arco, una conexión resistiva), la corriente habría sido menor, el bimetal más lento y el cable habría pasado del límite.

La causa no es el automático, sino la longitud. Las soluciones, que decide y ejecuta una empresa instaladora: subir la sección (con 2,5 mm² la longitud máxima con C10 sube a 85,9 m), proteger con curva B (umbral alto 5·In: 103 m con 1,5 mm²) si no hay arranques que lo impidan, o llevar al cobertizo un subcuadro con su propia protección alimentado por una línea de más sección. Y la hoja de cálculo tiene que comprobar la corriente de cortocircuito mínima de cada circuito, no solo la caída de tensión.
</details>

## Resumen

- El fusible es una tira calibrada con estrechamientos en arena de sílice: funde en los estrechamientos, los arcos en serie se apagan en la arena y, con corrientes grandes, limita antes de la primera cresta. El efecto M (estaño) le permite cortar sobrecargas a baja temperatura.
- gG protege cables contra sobrecargas y cortocircuitos; aM protege motores solo contra cortocircuitos y necesita un relé térmico. En los gG, `Inf = 1,25·In` e `If = 1,6·In` (In ≥ 16 A); la IEC 60269 fija además puertas de tiempo-corriente que hacen intercambiables los cartuchos de distintos fabricantes.
- Contra sobrecargas: `IB ≤ In ≤ Iz` e `I2 ≤ 1,45·Iz`. El 1,45 es el exceso que el cable admite durante el tiempo convencional (un PVC a unos 100 °C). Con automáticos de la UNE-EN 60898-1 la segunda condición sale sola; con fusibles gG obliga a `In ≤ 0,9·Iz`.
- Contra cortocircuitos: `I²t ≤ k²·S²`, con `k` (115 para Cu-PVC, 143 para Cu-XLPE) deducido del calentamiento adiabático, comprobado con la corriente máxima (la `I²t` que deja pasar el aparato) y con la mínima (el tiempo que tarda en cortar).
- Para automáticos, la Guía propone `Icc mín > Im` (umbral magnético alto), que equivale a una longitud máxima protegida: `L = 0,8·U·S·γ/(Im·(1 + m))`. Con curva C sobra en una vivienda; con curva D, la longitud se reduce a la mitad.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un fusible gG de 25 A no puede proteger contra sobrecargas un cable con Iz = 26 A, y un automático C25 sí? ¿Qué calibre de fusible usarías?</summary>

Con el automático, `I2 = 1,45·25 = 36,25 A ≤ 1,45·26 = 37,7 A`: cumple. Con el fusible, `If = 1,6·25 = 40 A`, por encima de 37,7 A: no cumple. El fusible necesita `In ≤ 1,45·26/1,6 = 23,6 A`, así que el calibre normalizado que vale es el de 20 A:

```python
print(protege_sobrecarga(18, 25, 26, "automatico_60898"))   # => True
print(protege_sobrecarga(18, 25, 26, "fusible_gg"))         # => False
print(round(1.45 * 26 / 1.6, 1))                             # => 23.6
print(protege_sobrecarga(18, 20, 26, "fusible_gg"))         # => True
```

La razón de fondo es que el fusible es más «perezoso» en la franja de sobrecarga: su corriente de fusión garantizada está más lejos de su nominal (1,6 frente a 1,45). A cambio, con cortocircuitos suele limitar más que un automático.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la longitud máxima del circuito de cocina y horno (C3, 6 mm², C25) con curva C y curva B, y di si cambiaría algo si el neutro fuera de la mitad de sección.</summary>

```python
print(round(l_maxima(6, 10 * 25), 1))          # => 82.4
print(round(l_maxima(6, 5 * 25), 1))           # => 164.9
print(round(l_maxima(6, 10 * 25, m=2), 1))     # => 55.0
```

Con curva C, 82,4 m; con curva B, el doble, 164,9 m, porque el umbral magnético alto baja de 10 a 5 veces In. Con un neutro de la mitad de sección (`m = 2`), la resistencia del bucle pasa de `2R` a `3R` y la longitud baja en ese mismo factor: 55 m. En la vivienda no hay neutros reducidos (en monofásico el neutro siempre tiene la sección de la fase), pero en líneas trifásicas grandes sí puede haberlos, y es un error clásico de hojas de cálculo aplicar `m = 1` sin mirar.
</details>

<details class="ej" markdown="1">
<summary>3. En una nave, una línea de 25 mm² de cobre XLPE alimenta un cuadro de máquinas protegida solo con fusibles aM de 63 A, «porque los motores arrancan fuerte». ¿Qué falta y qué preguntarías?</summary>

Falta la protección contra sobrecargas del cable. Un aM solo corta desde unas 4 a 6,3 veces su corriente asignada (por encima de 250 A en uno de 63 A, según las puertas de Mersen), así que una sobrecarga moderada y mantenida (cuatro máquinas en marcha a la vez donde se previeron dos) puede calentar el cable durante horas sin que el fusible haga nada. La Guía de la ITC-BT-22 lo dice expresamente: los fusibles de tipo «a» deben ir acompañados por un elemento de protección contra sobrecargas.

Las preguntas: ¿hay un relé térmico o un automático en cabecera del cuadro que proteja la línea contra sobrecargas, con `I2 ≤ 1,45·Iz`? ¿Está cubierta la protección contra sobrecargas de cada motor (capítulo 20)? ¿Se ha comprobado `I²t ≤ k²·S²` con la corriente mínima al final de la línea, donde el aM tarda más? Lo habitual es lo contrario: gG o automático en cabecera de la línea, y los aM (o guardamotores) en cada salida de motor, cada uno con su relé térmico.
</details>
