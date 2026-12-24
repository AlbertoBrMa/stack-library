# Impedancia

En continua, la ley de Ohm (capítulo 3) lo resuelve casi todo: tensión entre corriente da un número, la resistencia, y con ella, Kirchhoff y el análisis nodal (capítulo 9) sacas cualquier circuito. En alterna, ese número deja de bastar. Si pones una senoide en un condensador, la corriente también es una senoide, pero su amplitud depende de la frecuencia y además va **adelantada** un cuarto de ciclo respecto a la tensión. Un solo número real no puede contar las dos cosas.

Un número complejo sí (capítulo 21). Con fasores, cada componente se describe con un complejo, su **impedancia**, y con ella vuelve a funcionar la ley de Ohm: V = Z·I. Las derivadas de los capítulos 14 y 15 se convierten en multiplicaciones por jω, y divisores y análisis nodal se hacen igual que en continua, con complejos, comprobados en Python y con el análisis `.ac` de ngspice. Al final medirás un RC y verás algo que parece un error y no lo es: la tensión de la resistencia más la del condensador suman **más** que la de la fuente.

## El problema: un condensador ante una senoide

En el condensador, la corriente es proporcional al **ritmo de cambio** de la tensión, i = C·dv/dt (capítulo 14). Una senoide cambia más deprisa al cruzar el cero y se detiene un instante en los picos, así que la corriente es máxima en los cruces y nula en los picos: va un cuarto de ciclo **por delante**. Y a más frecuencia, cambios más rápidos y más corriente, con la misma amplitud de tensión.

Compruébalo derivando numéricamente 1 V de pico a 1 kHz sobre 100 nF:

```python
import math, cmath

C = 100e-9
f = 1000
w = 2 * math.pi * f
T = 1 / f
dt = 1e-9

def v(t):
    return math.cos(w * t)          # 1 V de pico, fasor 1∠0°

def i(t):
    return C * (v(t + dt) - v(t - dt)) / (2 * dt)

muestras = [k * T / 10_000 for k in range(10_000)]
corrientes = [i(t) for t in muestras]
pico = max(corrientes)
t_pico = muestras[corrientes.index(pico)]
print(f"{pico * 1000:.4f} mA")  # => 0.6283 mA
print(round(-360 * t_pico / T + 360, 1))  # => 90.0
```

La corriente tiene 0,6283 mA de pico y su máximo llega 90° antes que el de la tensión (el pico cae en t = 3T/4, que equivale a un desfase de +90°). Y 0,6283 mA es exactamente ω·C·1 V = 2π·1000·100·10⁻⁹. La relación entre las amplitudes es ωC, y el desfase, +90°: un escalado y un giro, es decir, una multiplicación por un complejo.

## De la derivada a jω

La razón general sale de la fórmula de Euler. Una senoide es la parte real de V·e^(jωt) (capítulo 21), y la exponencial tiene una propiedad que la hace especial: **derivarla es multiplicarla por el número del exponente**.

d/dt (V·e^(jωt)) = jω · V·e^(jωt)

Es decir, **derivar una senoide es multiplicar su fasor por jω**: ω escala y j gira 90°, justo lo que acabas de ver. Las ecuaciones de los tres componentes pasivos se vuelven algebraicas:

| Componente | En el tiempo | Con fasores | Impedancia Z = V/I |
|---|---|---|---|
| Resistencia | v = R·i | V = R·I | Z_R = R |
| Condensador | i = C·dv/dt | I = jωC·V | Z_C = 1/(jωC) |
| Bobina | v = L·di/dt | V = jωL·I | Z_L = jωL |

La **impedancia** Z es el cociente entre los fasores de tensión y de corriente, y se mide en ohmios. Es la ley de Ohm de la alterna: **V = Z·I**, con V, I y Z complejos. Su módulo dice cuántos voltios de pico hacen falta por cada amperio de pico, y su ángulo, cuánto se adelanta la tensión a la corriente.

```python
def Z_R(R, f):
    return complex(R)

def Z_C(C, f):
    return 1 / (1j * 2 * math.pi * f * C)

def Z_L(L, f):
    return 1j * 2 * math.pi * f * L

Z = Z_C(100e-9, 1000)
print(round(abs(Z), 1), round(math.degrees(cmath.phase(Z)), 1))  # => 1591.5 -90.0
I = 1 / Z                        # V = 1∠0°
print(f"{abs(I) * 1000:.4f} mA", round(math.degrees(cmath.phase(I)), 1))  # => 0.6283 mA 90.0
```

La misma corriente que la derivada numérica, con una división. Fíjate en el signo: Z_C tiene ángulo −90° (la tensión va **retrasada** respecto a la corriente) y Z_L tendrá +90° (la tensión va adelantada). Y valen las condiciones del capítulo 21: régimen permanente senoidal y circuitos lineales.

## Reactancia: lo que cambia con la frecuencia

La parte imaginaria de una impedancia se llama **reactancia** (X). Para un condensador y una bobina ideales, la impedancia es pura reactancia:

- condensador: X_C = 1/(ωC), que **baja** al subir la frecuencia;
- bobina: X_L = ωL, que **sube** con la frecuencia.

Mira una tabla con valores corrientes, un condensador de 100 nF y una bobina de 10 mH:

```python
frecuencias = (50, 500, 5_000, 100_000)
print([round(abs(Z_C(100e-9, f)), 1) for f in frecuencias])  # => [31831.0, 3183.1, 318.3, 15.9]
print([round(abs(Z_L(10e-3, f)), 1) for f in frecuencias])  # => [3.1, 31.4, 314.2, 6283.2]
```

Es la clave del capítulo 23: **el condensador deja pasar las altas frecuencias y frena las bajas; la bobina, al revés**. Encaja con la continua, el caso f = 0: el condensador no deja pasar corriente (capítulo 14) y la bobina es un cable (capítulo 15). Por eso el **condensador de desacoplo** de 100 nF junto a un chip (capítulo 13) es casi un cortocircuito para el ruido de megahercios (1,6 Ω a 1 MHz) sin tocar la continua, y el **condensador de acoplo** de la tarjeta de sonido (capítulo 20) bloquea la continua y deja pasar el audio.

## Módulo, fase y componentes reales

Una impedancia general es **Z = R + jX**: la parte real es **resistencia** (disipa energía en calor) y la imaginaria, **reactancia** (almacena energía y la devuelve cada ciclo, capítulo 24). Los componentes reales nunca son puros: un electrolítico tiene su **ESR** (capítulo 13) y una bobina, la resistencia de su hilo, en serie con la parte ideal. Por eso el óhmetro, que mide en continua, de una bobina solo ve el hilo (lo calcularás en el ejercicio 2).

## Impedancias en serie y en paralelo

Como V = Z·I tiene la misma forma que la ley de Ohm, todo lo que dedujiste de ella vale tal cual con complejos (capítulo 8): en serie, las impedancias se suman; en paralelo, se suman sus inversas.

```python
def serie(*zs):
    return sum(zs)

def paralelo(*zs):
    return 1 / sum(1 / z for z in zs)

Z = serie(Z_R(1000, 1000), Z_C(100e-9, 1000))
print(round(abs(Z), 1), round(math.degrees(cmath.phase(Z)), 1))  # => 1879.6 -57.9
Z = paralelo(Z_R(1000, 1000), Z_C(100e-9, 1000))
print(round(abs(Z), 1), round(math.degrees(cmath.phase(Z)), 1))  # => 846.7 -32.1
```

1 kΩ en serie con 1.591,5 Ω de reactancia no suman 2.591,5 Ω, sino 1.879,6 Ω: las flechas forman un ángulo recto y se suman como vectores, √(1000² + 1591,5²). Como con las senoides del capítulo 21, los módulos solo se suman si tienen la misma fase.

## El divisor de tensión en alterna

El divisor del capítulo 8, Vsal = Vent · Z₂/(Z₁ + Z₂), funciona con impedancias. Con una resistencia arriba y un condensador abajo, el resultado depende de la frecuencia: a frecuencias bajas, el condensador tiene mucha reactancia y se queda casi toda la tensión; a frecuencias altas, casi nada.

![Esquema del divisor RC: del terminal ent, R1 de 1 kΩ llega al terminal sal; del mismo nodo, el condensador C1 de 100 nF baja a la línea de abajo, que une el terminal 0.](figures/22-rc-lowpass.svg "El divisor en alterna: R1 de 1 kΩ arriba y C1 de 100 nF abajo")

```python
def divisor(z1, z2):
    return z2 / (z1 + z2)

H = divisor(Z_R(1000, 1000), Z_C(100e-9, 1000))
print(round(abs(H), 4), round(math.degrees(cmath.phase(H)), 1))  # => 0.8467 -32.1
```

A 100 Hz el mismo cálculo da 0,998 y a 10 kHz, 0,157. El cociente H = Vsal/Vent se llama **función de transferencia**, y este circuito es un **filtro paso bajo**: deja pasar los graves y atenúa los agudos. El capítulo 23 le dedica todo su espacio.

## Análisis nodal en alterna

El análisis nodal del capítulo 9 no sabe si sus números son reales o complejos: una ecuación de corrientes por nodo, cada corriente escrita como diferencia de tensiones dividida por una impedancia, y un sistema lineal que resolver. Toma este circuito a 1 kHz:

![Esquema: del terminal ent, R1 de 1 kΩ llega al nodo a; de a, la bobina L1 de 10 mH llega al nodo b. Del nodo a baja el condensador C1 de 100 nF a la línea de 0, y del nodo b baja R2 de 470 Ω a la misma línea.](figures/22-ac-nodal.svg "El circuito del análisis nodal en alterna, con los nodos a y b")

Las ecuaciones de Kirchhoff en los nodos `a` y `b` (corrientes que salen, igual a cero), con Vent = 1∠0°:

- nodo a: (Va − Vent)/Z_R1 + Va/Z_C1 + (Va − Vb)/Z_L1 = 0
- nodo b: (Vb − Va)/Z_L1 + Vb/Z_R2 = 0

La función `resolver` del capítulo 9 vale con dos cambios: sin `Fraction` (un complejo no cabe en una fracción) y eligiendo como pivote el elemento de mayor **módulo** de la columna, para no amplificar los redondeos.

```python
def resolver(A, b):
    """Eliminación gaussiana con pivoteo parcial; vale para reales y complejos."""
    n = len(b)
    M = [fila[:] + [b[k]] for k, fila in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        for r in range(col + 1, n):
            factor = M[r][col] / M[col][col]
            M[r] = [x - factor * y for x, y in zip(M[r], M[col])]
    x = [0] * n
    for r in reversed(range(n)):
        resto = sum(M[r][c] * x[c] for c in range(r + 1, n))
        x[r] = (M[r][n] - resto) / M[r][r]
    return x

f = 1000
y1, yc = 1 / Z_R(1000, f), 1 / Z_C(100e-9, f)
yl, y2 = 1 / Z_L(10e-3, f), 1 / Z_R(470, f)
A = [[y1 + yc + yl, -yl],
     [-yl, yl + y2]]
b = [y1 * 1, 0]                  # lo que aporta la fuente al nodo a
Va, Vb = resolver(A, b)
print(round(abs(Va), 4), round(math.degrees(cmath.phase(Va)), 2))  # => 0.3216 -6.44
print(round(abs(Vb), 4), round(math.degrees(cmath.phase(Vb)), 2))  # => 0.3187 -14.06
```

Y ngspice, que por dentro hace lo mismo (análisis nodal modificado, capítulos 11 y 28). Como en el capítulo 21, `ac <amplitud>` es el fasor de la fuente, `vm()` el módulo y `vp()` la fase en radianes:

```spice
Analisis nodal en alterna
V1 ent 0 dc 0 ac 1
R1 ent a 1k
C1 a 0 100n
L1 a b 10m
R2 b 0 470
.control
ac lin 1 1k 1k
let ma = vm(a)
let fa = vp(a)*180/pi
let mb = vm(b)
let fb = vp(b)*180/pi
print ma  $ => 0,3216
print fa  $ => -6,44
print mb  $ => 0,3187
print fb  $ => -14,06
.endc
.end
```

Coinciden las cuatro cifras. Es el método general: cualquier circuito lineal a una frecuencia se resuelve con el análisis nodal de continua cambiando R por Z.

## Impedancia de entrada y de salida

Todo aparato que conectas a un circuito se ve, desde sus bornes, como una impedancia: su **impedancia de entrada**. Y todo aparato que entrega una señal se ve como una fuente con una impedancia en serie, su **impedancia de salida** (el Thévenin del capítulo 10, con complejos). Con las dos sabes si al conectar algo cambiarás lo que mides: el efecto de carga del capítulo 8, ahora dependiente de la frecuencia.

- **Un altavoz de 8 Ω.** Es la impedancia **nominal**, no una resistencia fija: la bobina y la mecánica del altavoz hacen que el módulo cambie con la frecuencia (con un pico en la resonancia de los graves y una subida en los agudos), y el fabricante la da como una curva.
- **La entrada de un osciloscopio.** Suele ser 1 MΩ en paralelo con una capacidad de unos pocos pF a unas decenas de pF (mira el valor en el panel o el manual del tuyo). A frecuencias bajas domina el megaohmio; a frecuencias altas, el condensador:

```python
def entrada_osc(f):
    return abs(paralelo(Z_R(1e6, f), Z_C(15e-12, f))) / 1e3   # 1 MΩ ∥ 15 pF, en kΩ

print([round(entrada_osc(f), 1) for f in (1e3, 1e5, 1e6)])  # => [995.6, 105.5, 10.6]
```

A 1 MHz, ese «megaohmio» se ha quedado en 10,6 kΩ. Por eso la sonda ×10 (capítulo 20) existe: multiplica la impedancia de entrada y, bien compensada, divide la capacidad. La avería de este capítulo va de esto.

- **La tarjeta de sonido.** Su salida de auriculares tiene una impedancia baja (mueve auriculares de pocas decenas de ohmios) y su entrada de línea, del orden de kilohmios (mira las especificaciones de la tuya). La regla práctica: la impedancia de entrada del que recibe, al menos diez veces la de salida del que entrega.

## En la mesa: un RC con la tarjeta de sonido

Vas a comprobar que en alterna las tensiones se suman como flechas. Material:

- una resistencia de 1 kΩ (±5 %) y un condensador **de película** de 1 µF (±10 %); no uses un electrolítico, que la senoide polarizaría al revés medio ciclo;
- la salida de auriculares del PC o un generador de funciones (capítulo 20), y un cable con clavija partido o un adaptador a pinzas;
- el multímetro en tensión alterna (V~).

Con la resistencia y el condensador de 1 µF, la frecuencia en la que las dos reactancias igualan la resistencia es 1/(2π·1000·1·10⁻⁶) ≈ 159 Hz. Medirás a 100, 159 y 400 Hz. Son bajas a propósito: muchos multímetros solo garantizan su precisión en alterna hasta unos cientos de hercios (mira la tabla «ACV» de su manual). Genera los tonos de 10 segundos con el programa de Python que escribe ficheros WAV del capítulo 20, con una amplitud de la mitad de la escala.

Monta la resistencia y el condensador en serie, con el canal izquierdo de la salida en la resistencia y la masa de la clavija en el condensador, y el volumen a media escala. Con cada tono, mide con el multímetro tres tensiones: la de la fuente (con el circuito conectado), la de la resistencia y la del condensador. El multímetro va con pila y está aislado, así que puedes medir entre los extremos de la resistencia. Con un **osciloscopio** no: su pinza de masa está unida a la masa de la tarjeta a través del PC, y ponerla en el punto medio cortocircuitaría el condensador; con él, mide la fuente y el condensador respecto a masa.

La tensión de tu tarjeta depende del modelo y del volumen, así que compara **cocientes** con la de la fuente:

```python
def cocientes(f, R=1000, Cm=1e-6):
    zc = Z_C(Cm, f)
    return round(abs(R / (R + zc)), 3), round(abs(zc / (R + zc)), 3)   # VR/Vent, VC/Vent

print(cocientes(100))  # => (0.532, 0.847)
print(cocientes(159.15))  # => (0.707, 0.707)
print(cocientes(400))  # => (0.929, 0.37)
```

La simulación con ngspice a 159 Hz, con la fuente de 1 V:

```spice
RC serie a 159 Hz
V1 ent 0 dc 0 ac 1
R1 ent m 1k
C1 m 0 1u
.control
ac lin 1 159.15 159.15
let vc = vm(m)
let vr = vm(ent,m)
let suma = vr + vc
print vc  $ => 0,707
print vr  $ => 0,707
print suma  $ => 1,414
.endc
.end
```

Lo que deberías ver: a 159 Hz, la resistencia y el condensador tienen cada uno unos 0,71 veces la tensión de la fuente, y **suman 1,41 veces** (a 100 Hz, 1,38; a 400 Hz, 1,30). No sobra nada: las dos tensiones están desfasadas 90° y se suman como los catetos de un triángulo rectángulo, √(0,707² + 0,707²) = 1. Comprueba que VR² + VC² ≈ Vent² en las tres frecuencias.

Las diferencias razonables salen de las tolerancias: con el condensador al ±10 % y la resistencia al ±5 %, la frecuencia de igualdad se mueve entre unos 138 y 186 Hz, y a 159 Hz los cocientes pueden ir de unos 0,66 a 0,76:

```python
extremos = [cocientes(159.15, r, c)[1] for r in (950, 1050) for c in (0.9e-6, 1.1e-6)]
print(min(extremos), max(extremos))  # => 0.655 0.76
print(round(1 / (2 * math.pi * 1050 * 1.1e-6)), round(1 / (2 * math.pi * 950 * 0.9e-6)))  # => 138 186
```

A eso suma la precisión del multímetro en alterna (la de la tabla de su manual, peor fuera de su banda). En cambio, √(VR² + VC²) debería cuadrar con Vent dentro de unos pocos por ciento, porque no depende de los valores exactos de R y C.

## Avería: un divisor que no divide en agudos

Alguien quiere ver en el osciloscopio una señal de un generador reducida a la mitad y monta un divisor con dos resistencias de 100 kΩ (valores altos «para no cargar al generador»). Mira la salida con una sonda en ×1. Con 1 V de pico a la entrada, la salida mide unos 0,48 V de pico a 100 Hz, 0,46 V a 10 kHz y 0,26 V a 50 kHz, con la salida visiblemente retrasada. Con dos resistencias de 1 kΩ, el divisor da 0,50 V a todas esas frecuencias, y las de 100 kΩ miden bien con el óhmetro. ¿Qué pasa?

<details class="ej" markdown="1">
<summary>Diagnóstico y solución</summary>

La pista es que el fallo **depende de la frecuencia** y desaparece con resistencias bajas: hay una impedancia que baja al subir la frecuencia y solo pesa frente a resistencias altas. Es la capacidad de la entrada del osciloscopio más la del cable de la sonda ×1, en paralelo con la resistencia de abajo. Supongamos unos 100 pF en total, junto al megaohmio del osciloscopio:

```python
def divisor_con_sonda(f, r1=100e3, r2=100e3, c_entrada=100e-12):
    abajo = paralelo(Z_R(r2, f), Z_R(1e6, f), Z_C(c_entrada, f))
    return abs(divisor(Z_R(r1, f), abajo))

print([round(divisor_con_sonda(f), 2) for f in (100, 1e4, 5e4)])  # => [0.48, 0.46, 0.26]
print(round(divisor_con_sonda(5e4, 1e3, 1e3), 2))  # => 0.5
```

A 100 Hz, los 100 pF son 16 MΩ y solo pesa el megaohmio, que deja el divisor en 0,476 (el efecto de carga del capítulo 8). A 50 kHz son 32 kΩ en paralelo con los 100 kΩ de abajo, y el divisor se desploma; frente a 1 kΩ, apenas pesan.

Arreglos: usar la sonda en ×10 (mucha más impedancia y mucha menos capacidad); bajar las resistencias del divisor si el generador lo aguanta; o **compensar** el divisor con un condensador en paralelo con la resistencia de arriba, tal que R1·C1 = R2'·C2, para que arriba y abajo tengan la misma «forma» de impedancia y dividan igual a cualquier frecuencia. Es lo que haces al girar el tornillo de compensación de una sonda ×10 (capítulo 20).

```spice
Divisor compensado
V1 ent 0 dc 0 ac 1
R1 ent sal 100k
C1 ent sal 90.9p
R2 sal 0 100k
Rosc sal 0 1meg
Cosc sal 0 100p
.control
ac lin 3 100 100k
meas ac g100 find vm(sal) at=100
meas ac g100k find vm(sal) at=100k
print g100  $ => 0,4762
print g100k  $ => 0,4762
.endc
.end
```

Los 90,9 pF salen de R2'·C2/R1, con R2' = 100 kΩ ∥ 1 MΩ = 90,9 kΩ, y la salida queda plana. La lección: si un divisor funciona en continua y no en alterna, busca capacidades en paralelo (cables, entradas de instrumentos) y compara su reactancia con las resistencias a la frecuencia del problema.
</details>

## Resumen

- Con fasores, derivar es multiplicar por jω. Por eso cada componente tiene una **impedancia** compleja: Z_R = R, Z_C = 1/(jωC), Z_L = jωL, y vale la ley de Ohm en alterna, V = Z·I.
- La **reactancia** del condensador, 1/(ωC), baja con la frecuencia; la de la bobina, ωL, sube. En continua, el condensador es un circuito abierto y la bobina un cable.
- Serie, paralelo, divisores, Thévenin y análisis nodal funcionan igual que en continua, con complejos; es lo que resuelve el `.ac` de ngspice.
- Los módulos no se suman: en un RC, VR + VC medidos con el multímetro dan más que la fuente; lo que se cumple es la suma de fasores.
- Todo instrumento tiene una impedancia de entrada que depende de la frecuencia (1 MΩ en paralelo con unos pF en un osciloscopio); con resistencias altas y frecuencias altas, carga el circuito.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿A qué frecuencia tienen la misma reactancia un condensador de 10 µF y una bobina de 1 mH?</summary>

Igualando 1/(ωC) = ωL sale ω = 1/√(LC), la **frecuencia de resonancia** del capítulo 23. Como las reactancias tienen signos opuestos, en serie se anulan.

```python
L, Cx = 1e-3, 10e-6
f0 = 1 / (2 * math.pi * math.sqrt(L * Cx))
print(round(f0), round(abs(Z_L(L, f0)), 2), round(abs(Z_C(Cx, f0)), 2))  # => 1592 10.0 10.0
print(round(abs(Z_L(L, f0) + Z_C(Cx, f0)), 6))  # => 0.0
```

A unos 1.592 Hz, los dos tienen 10 Ω de reactancia, pero la suma en serie es cero: +j10 y −j10.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la corriente (módulo y fase) que pide una bobina de 100 mH con 30 Ω de resistencia de hilo a una fuente de 12 V de pico y 50 Hz. ¿Qué diría alguien que solo mire el óhmetro?</summary>

La impedancia es 30 + j·2π·50·0,1 = 30 + j31,4 Ω: módulo de unos 43,4 Ω, con la corriente retrasada unos 46°.

```python
Zb = 30 + Z_L(0.1, 50)
I = 12 / Zb
print(round(abs(I), 3), round(math.degrees(cmath.phase(I)), 1))  # => 0.276 -46.3
print(round(12 / 30, 3))  # => 0.4
```

Con el óhmetro (30 Ω) alguien calcularía 0,4 A de pico; en alterna solo pasan 0,276 A. El óhmetro mide en continua, donde la inductancia no se ve.
</details>

<details class="ej" markdown="1">
<summary>3. Avería: un sensor entrega su señal con una resistencia de salida de 10 kΩ por un cable de 10 m (unos 100 pF por metro). Se lee bien a 50 Hz, pero las variaciones de 5 kHz llegan a la mitad. ¿Es culpa del cable?</summary>

El cable añade 1 nF en paralelo con la entrada, que con los 10 kΩ forma un paso bajo como el divisor RC de este capítulo.

```python
def atenuacion(f):
    return abs(divisor(Z_R(10e3, f), Z_C(1e-9, f)))

print(round(atenuacion(50), 3), round(atenuacion(5_000), 3))  # => 1.0 0.954
```

A 5 kHz el cable solo quita un 5 %: no explica la mitad. Descartar con números ahorra tiempo: busca una resistencia de salida mayor (hoja de datos del sensor) o un problema en el circuito que lo lee, y prueba con un cable corto para confirmarlo.
</details>
