# Modelar una planta

Para diseñar un lazo hace falta saber cómo responde la planta: cuánto se mueve la salida por cada unidad de entrada, con qué rapidez y con qué retraso. El capítulo 18 usó el modelo de la planta térmica como si fuera un dato. No lo es: los 5 K/W y los 60 J/K salen de una estimación con un 20 % de incertidumbre, el NTC está pegado como está y el aire de tu mesa no es el de la hoja de un fabricante. Antes de sintonizar nada, hay que **medir** la planta.

Este capítulo explica cómo se hace con el experimento más sencillo que existe, un **escalón**: aplicar un cambio de golpe a la entrada, registrar la salida y ajustar un modelo de **primer orden con retardo** con el **método de los dos puntos**. Lo aplicarás a la planta térmica de referencia y al motor de referencia, verás qué hacer cuando la planta es **integradora** (la posición de un motor), de dónde salen los **retardos** y qué puede estropear la medida. Los números que salgan aquí son los que usan los capítulos 22 a 24 y 27 para sintonizar.

## Dos formas de tener un modelo

Hay dos caminos, y en la práctica se usan los dos a la vez.

El primero es **desde la física**: escribir las ecuaciones de lo que pasa dentro. Para la planta térmica, el balance de energía del disipador (la potencia que entra menos la que sale por Rth calienta la capacidad C) y el del sensor (el NTC se acerca a la temperatura del disipador con su propia constante de tiempo):

C·dT/dt = P − (T − T_amb)/Rth  y  τs·dTs/dt = T − Ts

Para el motor, las dos ecuaciones del capítulo 9 de *Electrónica de potencia*: la eléctrica (la tensión se reparte entre R, L y la fuerza contraelectromotriz k·ω) y la mecánica (el par k·i acelera la inercia contra las fricciones). La ventaja es que el modelo explica: si cambias el disipador por uno el doble de grande, sabes que C se duplica. El inconveniente es que los parámetros hay que sacarlos de algún sitio, y los de un montaje real (la Rth de un disipador en tu mesa, la inercia de la carga que cuelga del motor) no vienen en ninguna hoja de datos.

El segundo es **desde el experimento**, de **caja negra**: aplicar una entrada conocida, medir la salida y ajustar un modelo sencillo que se comporte igual, sin preguntar qué hay dentro. Es lo que hace un técnico de control de procesos ante una planta que no ha diseñado él. La entrada más sencilla es un escalón, y el modelo más útil, el de primer orden con retardo.

Lo habitual es combinar: la física dice **qué forma** tiene el modelo (dos polos reales, un integrador, un retardo) y el experimento dice **cuánto** vale cada número.

## La prueba del escalón

El procedimiento, el mismo para cualquier planta estable:

1. Lleva la planta a un **régimen permanente** cerca de donde va a trabajar, y espera a que esté quieta de verdad.
2. Aplica un **escalón** en la entrada: un cambio brusco, de tamaño conocido, ni tan pequeño que el ruido lo tape ni tan grande que la planta salga de la zona donde se comporta de forma lineal (o de la segura).
3. **Registra** la salida con una frecuencia de muestreo holgada (al menos veinte muestras por constante de tiempo) hasta que se asiente: cinco constantes de tiempo como mínimo.
4. Trabaja con **incrementos**: Δy = y − y₀ y Δu = u − u₀. El modelo describe cómo responde la planta a cambios alrededor del punto de partida, no los valores absolutos.

Para la planta térmica, el experimento es: planta apagada a temperatura ambiente (25 °C), y a t = 0, un ciclo de trabajo del **40 %**, 5,76 W. El modelo de referencia predice una subida de 5 K/W · 5,76 W = 28,8 K, hasta 53,8 °C, por debajo de los 60 °C de seguridad. Con τ = 300 s, el registro tiene que durar media hora larga. El ATmega imprime por la UART la lectura del ADC cada segundo.

Como aquí no hay planta física, el registro se fabrica con el modelo: la respuesta exacta del sistema de dos polos, leída con el ADC de 10 bits a través del divisor del NTC (el del capítulo 16 de *Electrónica digital*: NTC de 10 kΩ y B = 3977 K arriba, 10 kΩ abajo, ratiométrico) y vuelta a convertir a grados. La respuesta al escalón de dos primeros órdenes en serie, con τ1 ≠ τ2, es la del capítulo 9:

Δy(t) = K·Δu·[1 − (τ1·e^(−t/τ1) − τ2·e^(−t/τ2)) / (τ1 − τ2)]

```python
import math

K_TH, TAU1, TAU2, T_AMB = 5.0, 300.0, 15.0, 25.0   # el modelo de referencia (capítulo 18)
DP = 0.4 * 14.4                                    # el escalón: 40 % de 14,4 W

def respuesta(t, k=K_TH, t1=TAU1, t2=TAU2, du=DP):
    """Respuesta exacta de k/((t1·s + 1)(t2·s + 1)) a un escalón de tamaño du."""
    if t <= 0:
        return 0.0
    return k * du * (1 - (t1 * math.exp(-t / t1) - t2 * math.exp(-t / t2)) / (t1 - t2))

def r_ntc(t, r25=10e3, b=3977.0):
    return r25 * math.exp(b * (1 / (t + 273.15) - 1 / 298.15))

def adc(t):
    """Lectura de 10 bits del divisor NTC arriba, 10 kΩ abajo (capítulo 16 de Digital)."""
    return int(1024 * 10e3 / (10e3 + r_ntc(t)))

def grados(codigo, b=3977.0):
    """De vuelta a grados, con el centro del escalón del ADC."""
    r = 10e3 * (1024 / (codigo + 0.5) - 1)
    return 1 / (1 / 298.15 + math.log(r / 10e3) / b) - 273.15

registro = [(t, grados(adc(T_AMB + respuesta(t)))) for t in range(0, 2101)]
print(round(DP, 2), round(K_TH * DP, 1), adc(25.0), adc(53.8))  # => 5.76 28.8 512 782
print(round(registro[0][1], 2), [round(x, 2) for _, x in registro[-3:]])  # => 25.04 [53.82, 53.82, 53.82]
```

El ADC pasa de 512 a 782 cuentas: 270 cuentas para 28,8 K, algo más de 0,1 K por cuenta. La temperatura reconstruida no es exactamente la del modelo: lleva el error de cuantificación del ADC, como un registro real (al que, además, se sumaría el ruido).

## El modelo de primer orden con retardo

El modelo que se ajusta tiene solo tres números:

G(s) = K·e^(−θ·s) / (τ·s + 1)

- **K**, la **ganancia estática**: cuánto cambia la salida en régimen por cada unidad de entrada. Aquí, kelvin por vatio.
- **τ**, la **constante de tiempo**: lo lenta que es la planta.
- **θ**, el **retardo** (*dead time*): cuánto tarda la salida en empezar a moverse.

Se le llama FOPDT (*first order plus dead time*) y es, con diferencia, el modelo más usado para sintonizar. ¿Por qué tan pocos parámetros sirven para tantas plantas? Porque casi todas las plantas estables sin oscilaciones tienen un **polo dominante**, mucho más lento que los demás, y el resto (el sensor, el actuador, la conducción del calor hasta el NTC) solo retrasan un poco el arranque de la respuesta. Un polo rápido 1/(τ2·s + 1) y un retardo e^(−τ2·s) coinciden en sus dos primeros términos de Taylor, 1 − τ2·s + …: vistos desde las frecuencias bajas, donde trabaja el lazo, son casi lo mismo. El FOPDT agrupa todos los retrasos pequeños en θ.

La respuesta del FOPDT a un escalón es nula hasta θ y después, la exponencial del capítulo 9:

Δy(t) = K·Δu·(1 − e^(−(t − θ)/τ))  para t ≥ θ

![Gráfica de la respuesta al escalón de la planta térmica, de 0 a 1500 s, con el incremento de temperatura de 0 a 30 K en el eje vertical. La curva del modelo de dos polos sale de cero con tangente horizontal, en forma de S suave, y sube hacia 28,8 K. Superpuesta, la curva del modelo de primer orden con retardo ajustado: plana en cero hasta los 15 s y después una exponencial que casi coincide con la anterior; la mayor diferencia, de medio kelvin, está al principio. Dos puntos marcados sobre la curva: el del 28,3 %, 8,15 K a los 115 s, y el del 63,2 %, 18,2 K a los 315 s. Una línea discontinua horizontal marca el valor final, 28,8 K. Debajo, una segunda gráfica, con el eje vertical de −0,6 a 0,6 K, muestra la diferencia entre la planta y el ajuste: es un pico de +0,5 K hacia los 15 s, que cae a cero antes de los 60 s; a partir de ahí, las dos curvas difieren en menos de dos centésimas.](figures/19-two-point-fit.svg "La respuesta de la planta térmica y el primer orden con retardo ajustado con dos puntos")

## El método de los dos puntos

Con el registro en la mano, K es lo fácil: el incremento final dividido por el del escalón. Para τ y θ hacen falta dos instantes de la subida, y los más cómodos son aquellos en los que la exponencial vale fracciones redondas. En el FOPDT, la salida pasa por el 63,2 % (1 − e⁻¹) cuando t − θ = τ, y por el 28,3 % (1 − e^(−1/3)) cuando t − θ = τ/3:

t₆₃ = θ + τ  y  t₂₈ = θ + τ/3

Dos ecuaciones con dos incógnitas. Restando, t₆₃ − t₂₈ = 2τ/3:

τ = 1,5·(t₆₃ − t₂₈)  y  θ = t₆₃ − τ

```python
print(round(1 - math.exp(-1 / 3), 3), round(1 - math.exp(-1), 3))  # => 0.283 0.632

def instante(datos, nivel):
    """Primer instante en el que la salida alcanza el nivel, interpolando entre muestras."""
    for (t0, y0), (t1, y1) in zip(datos, datos[1:]):
        if y0 < nivel <= y1:
            return t0 + (nivel - y0) * (t1 - t0) / (y1 - y0)
    raise ValueError("la salida no llega a ese nivel")

def dos_puntos(datos, du):
    """Ajuste FOPDT (K, τ, θ) de un registro de incrementos [(t, Δy)] con escalón du."""
    final = sum(y for _, y in datos[-20:]) / 20           # el final, promediado
    t28 = instante(datos, 0.283 * final)
    t63 = instante(datos, 0.632 * final)
    tau = 1.5 * (t63 - t28)
    return final / du, tau, t63 - tau

exacto = [(t / 10, respuesta(t / 10)) for t in range(0, 30001)]
print([round(x, 1) for x in dos_puntos(exacto, DP)])  # => [5.0, 300.1, 15.1]
```

Con la respuesta exacta, muestreada cada décima de segundo y 3000 s de registro: **K = 5,0 K/W, τ = 300 s y θ = 15 s**. La constante de tiempo dominante se recupera casi intacta, y el polo del sensor, de 15 s, se ha convertido en un retardo de 15 s, como anunciaba el desarrollo de Taylor. Con el registro de la mesa, cada segundo, cuantificado por el ADC y solo 2100 s:

```python
medido = [(t, y - T_AMB) for t, y in registro]
K_ID, TAU_ID, THETA_ID = dos_puntos(medido, DP)
print(round(K_ID, 2), round(TAU_ID, 1), round(THETA_ID, 1))  # => 5.0 299.2 15.7
```

Casi lo mismo: la ganancia sale igual (2100 s son siete constantes de tiempo, y a la curva le falta un 0,1 % para llegar), y la cuantificación del ADC, que redondea la temperatura en escalones de 0,1 K, mueve los dos instantes lo bastante para que θ salga 0,6 s mayor y τ, 1 s menor. Para el resto del libro, los números son estos:

!!! nota "La planta térmica de referencia, identificada"
    **G(s) ≈ 5,0·e^(−15·s) / (300·s + 1)  K/W**, de la potencia de la resistencia a la temperatura medida por el NTC: K = 5,0 K/W, τ = 300 s y θ = 15 s (el ajuste exacto da 300,2 s y 15,1 s). Es la identificación del modelo de referencia con el método de los dos puntos; en tu montaje, repítela con tu registro. La usan los capítulos 22 (sintonía), 23 (simulador), 24 (PID digital) y 27 (proyecto de temperatura).

## ¿Cuánto se parece?

Un ajuste hay que comprobarlo: superponer el modelo y el registro, y mirar la diferencia. El FOPDT sale plano hasta θ y después sube con la pendiente máxima de golpe, mientras que la planta real (aquí, el modelo de dos polos) arranca con tangente horizontal y una S suave. La mayor diferencia está al principio:

```python
def fopdt(t, k, tau, theta, du=DP):
    return k * du * (1 - math.exp(-(t - theta) / tau)) if t > theta else 0.0

errores = [abs(y - fopdt(t, K_ID, TAU_ID, THETA_ID)) for t, y in medido]
peor = max(range(len(errores)), key=errores.__getitem__)
print(round(max(errores), 2), medido[peor][0], round(100 * max(errores) / (K_ID * DP), 1))  # => 0.54 16 1.9
```

Medio kelvin de error como mucho (0,54 K a los 16 s, justo cuando el FOPDT arranca), un 1,9 % del escalón. Para sintonizar un lazo, sobra. El método de dos puntos es uno entre varios, y se elige por cómo reparte el error:

- El **método de la tangente** (el de Ziegler y Nichols, de 1942) traza la recta tangente a la curva en su punto de pendiente máxima; θ es donde corta el valor inicial y θ + τ, donde corta el final. Exige derivar un registro con ruido, lo que lo hace frágil, y con esta planta da un θ más pequeño y un τ más grande, como verás en el ejercicio 1.
- El de **Smith** es el de dos puntos de este capítulo (el 28,3 % y el 63,2 %), y el más usado por su sencillez: solo hay que leer dos instantes.
- Un **ajuste por mínimos cuadrados** busca los tres números que minimizan el error en todo el registro. Es el mejor ajuste global, pero necesita un programa y puede repartir el error donde menos importa para el lazo.

Lo importante del método de dos puntos es que el 28,3 % cae al principio de la subida, donde se nota el retardo, y el 63,2 % en la zona de la constante de tiempo: ajusta bien las dos cosas que más afectan a la sintonía.

## El motor de referencia

El motor de los capítulos 9 a 11 de *Potencia* tiene un modelo físico completo, con dos constantes de tiempo: la eléctrica, τe = L/R = 0,54 ms, y la mecánica, τm = R·J/k² = 14,6 ms. ¿Qué da un escalón? La prueba se hace con el motor **ya girando**: a 6 V de tensión media en bornes, en régimen, y a t = 0 se pasa a 9 V. Partir de 6 V y no de cero tiene una razón que se ve enseguida.

La simulación usa el modelo del capítulo 9 de *Potencia* tal cual, con la fricción seca como un par constante que se opone al giro (2,5 mN·m) y la viscosa, con pasos de Euler de 2 µs (cien veces menos que τe):

```python
R_M, L_M, K_M, J_M = 4.33, 2.34e-3, 0.0218, 1.6e-6   # el motor de referencia
T_F, B_V = 2.5e-3, 1.4e-6                            # fricción seca y viscosa

def regimen_motor(v):
    """Velocidad (rad/s) en régimen con tensión media v, girando hacia delante."""
    return (v - R_M * T_F / K_M) / (K_M + R_M * B_V / K_M)

def escalon_motor(v0, v1, t_fin=0.1, dt=2e-6, cada=10):
    """Del régimen a v0, escalón a v1 en t = 0. Devuelve [(t, Δω)] cada `cada` pasos."""
    w = regimen_motor(v0)
    i = (T_F + B_V * w) / K_M
    w0, salida = w, [(0.0, 0.0)]
    for n in range(1, round(t_fin / dt) + 1):
        di = (v1 - R_M * i - K_M * w) / L_M
        dw = (K_M * i - T_F * math.tanh(w / 2) - B_V * w) / J_M
        i, w = i + di * dt, w + dw * dt
        if n % cada == 0:
            salida.append((n * dt, w - w0))
    return salida

print(round(regimen_motor(6.0), 1), round(regimen_motor(9.0), 1), round(regimen_motor(12.0), 1))  # => 249.3 385.2 521.0
K_MOT, TAU_MOT, THETA_MOT = dos_puntos(escalon_motor(6.0, 9.0), 3.0)
print(round(K_MOT, 1), round(TAU_MOT * 1e3, 1), round(THETA_MOT * 1e3, 3))  # => 45.3 13.8 0.565
```

El motor pasa de 249 a 385 rad/s (unas 2380 a 3680 rpm), y el ajuste da **K = 45,3 rad/s por voltio, τ = 13,8 ms y θ = 0,57 ms**. Otra vez, la constante lenta es casi la mecánica (un poco menor, porque la eléctrica le «roba» algo al repartirse los polos) y la rápida se ha convertido en un retardo de su mismo tamaño. La ganancia coincide con la que da el modelo físico linealizado, k/(R·b + k²):

```python
print(round(K_M / (R_M * B_V + K_M**2), 2))  # => 45.29
```

![Gráfica de la respuesta del motor de referencia a un escalón de tensión de 6 a 9 V, de 0 a 80 ms, con el incremento de velocidad de 0 a 150 rad/s. La curva simulada sube desde cero con una S muy corta al principio y se acerca a 136 rad/s. Superpuesta, el primer orden con retardo ajustado, con K de 45,3 rad/s por voltio, τ de 13,8 ms y θ de 0,57 ms, prácticamente indistinguible. Los puntos del 28,3 % a los 5,2 ms y del 63,2 % a los 14,4 ms, marcados.](figures/19-motor-step.svg "El escalón de velocidad del motor de referencia y su primer orden con retardo")

¿Por qué no partir de cero? Por la **fricción seca**. Con el motor parado, la tensión tiene que vencer el par de fricción antes de que el rotor se mueva: hasta R·T_F/k = 0,50 V en bornes, no gira. Es una **zona muerta**, y un escalón desde cero la mezclaría con la dinámica: la ganancia aparente saldría más baja. El modelo lineal solo vale con el motor girando, y la identificación se hace alrededor del punto de trabajo. Un lazo de velocidad que tenga que pasar por cero (invertir el giro) se encuentra con esa zona muerta cada vez, y el integrador del capítulo 20 es quien la cruza.

!!! nota "El motor de referencia, identificado"
    **G(s) ≈ 45,3·e^(−0,57·10⁻³·s) / (0,0138·s + 1)**, en rad/s de velocidad del eje del motor por voltio de tensión media en bornes, identificado con un escalón de 6 a 9 V girando hacia delante. Zona muerta por la fricción seca: unos **0,50 V**. Para la posición, el mismo modelo con un integrador más (en rad del eje del motor por voltio): G(s)/s. La reductora divide la velocidad y la posición del eje de salida entre 187,7.

## Plantas integradoras

La posición del motor no tiene régimen permanente: con una tensión fija, el eje gira y la posición crece sin parar. Es una planta **integradora**, con un polo en el origen: la posición es la integral de la velocidad. Su respuesta a un escalón no se asienta, sino que acaba en una **rampa**. Lo mismo le pasa al nivel de un depósito con un caudal de entrada y otro de salida fijos, o a la carga de una batería con una corriente constante.

El método de dos puntos no sirve (no hay valor final), pero el modelo es igual de sencillo:

G(s) = Kv·e^(−θ·s) / (s·(τ·s + 1))

y se identifica con la rampa final: la **pendiente** dividida por el escalón da Kv, y donde la prolongación de la rampa corta el eje de tiempos, el retraso total θ + τ. En la práctica, para la posición del motor, se identifica la velocidad (que sí se asienta) y se añade el integrador a mano: es lo que hace la nota de arriba.

Hay un caso que conviene reconocer: una planta **muy lenta** se comporta como integradora durante el tiempo que dura el experimento. Al principio del escalón de la planta térmica, el disipador todavía no pierde casi nada por Rth, y toda la potencia va a calentar la capacidad: la temperatura sube con una pendiente de ΔP/C. La relación entre esa pendiente y el retardo es todo lo que necesita el método de sintonía de Ziegler y Nichols del capítulo 22, que no espera al valor final:

```python
pendiente = max((y1 - y0) / (t1 - t0) for (t0, y0), (t1, y1) in zip(exacto, exacto[1:]))
print(round(pendiente, 4), round(DP / 60.0, 4))  # => 0.082 0.096
```

La pendiente máxima del registro, 0,082 K/s, es algo menor que la ideal ΔP/C = 0,096 K/s, porque cuando el NTC por fin la ve, el disipador ya ha empezado a perder calor.

## De dónde salen los retardos

En el modelo de la planta térmica, el retardo θ es un polo del sensor disfrazado. En otras plantas hay **retardos puros** de verdad, en los que la salida no se mueve en absoluto durante un tiempo: el agua caliente de la ducha que tarda en llegar por la tubería, una cinta transportadora con el sensor al final, un horno de reflujo donde la placa avanza. Su función de transferencia es exactamente e^(−θ·s): ganancia 1 a todas las frecuencias y una fase que cae sin límite, −ω·θ radianes. Ningún polo hace eso (cada uno retrasa como mucho 90°), y por eso los retardos son el peor enemigo de un lazo: el capítulo 21 lo cuantifica.

En un lazo digital, además, el retardo aparece aunque la planta no lo tenga. Cada uno de estos suma:

- El **muestreo**: el retenedor de orden cero (capítulo 12) equivale a medio periodo de retardo, Ts/2.
- El **cálculo**: si la acción se aplica en la muestra siguiente, otro periodo entero (en el capítulo 21 de *Potencia*, con muestras de 50 µs, eso costaba 15° de fase a 570 Hz).
- Los **filtros** del sensor: una media de N muestras retrasa (N − 1)/2 muestras. Si el firmware promedia 16 lecturas del NTC tomadas cada segundo, añade 7,5 s de retardo, la mitad del que ya tiene la planta.

```python
TS = 1.0
print(TS / 2, (16 - 1) / 2 * TS, round(THETA_ID + TS / 2 + 7.5 * TS, 1))  # => 0.5 7.5 23.7
```

Un lazo térmico muestreado cada segundo, con la media de 16, tiene un retardo efectivo de unos 24 s en lugar de 15 (o de 16, el que ha salido del registro). Para el capítulo 22, eso cambia la sintonía. La regla práctica: el retardo que metes tú en el firmware se suma al de la planta, así que identifica la planta **con el mismo firmware de medida** que vas a usar en el lazo, o súmalo después a θ.

## Lo que puede estropear la identificación

La prueba del escalón es sencilla, pero tiene trampas conocidas:

- **No partir del reposo.** Si la planta aún se movía al aplicar el escalón (el disipador se estaba enfriando de la prueba anterior), el registro mezcla las dos respuestas. La avería de este capítulo enseña cuánto se nota.
- **Perturbaciones durante la prueba.** Un cambio de ambiente o una corriente de aire en mitad de la media hora se confunde con la dinámica de la planta. Repite la prueba y compara.
- **No linealidades.** La resistencia térmica de un disipador en convección natural **baja** al subir la diferencia de temperatura (el aire se mueve más deprisa cuanto más caliente está la superficie), así que K depende de dónde trabajes. La fricción seca del motor, la saturación de un actuador o la holgura de una reductora, lo mismo. Identifica cerca del punto de trabajo, con escalones moderados, y si puedes, con uno hacia arriba y otro hacia abajo: si dan K distintos, la planta no es lineal en ese rango, y el lazo tiene que funcionar con los dos.
- **Ruido.** Con un registro ruidoso, los instantes del 28,3 % y del 63,2 % saltan. Filtrar el registro **después** (una media centrada, que no retrasa) ayuda; el escalón más grande que permita la seguridad, también.
- **Escalón demasiado largo o demasiado corto.** Si cortas antes de cinco constantes de tiempo, el valor final sale bajo y con él K y los dos instantes. Si la prueba dura horas, el ambiente cambia por el camino.

## En la mesa

Con la planta térmica del capítulo 18 montada (las mismas precauciones: no toques el disipador, no la dejes sola, límite de la fuente a 1,3 A), programa el ATmega para que espere una orden por la UART, aplique un 40 % de ciclo de trabajo con el PWM lento y envíe cada segundo el tiempo y la lectura del ADC (sin promediar, para no añadir retardo). Empieza con la planta fría, a temperatura ambiente, después de al menos media hora apagada. Guarda la salida del terminal en un fichero, conviértela a grados con la función `grados` de arriba y aplícale `dos_puntos`.

| Medida | Esperado (modelo) | Margen razonable |
|---|---|---|
| Lectura del ADC al empezar (25 °C) | 512 | ±25 (tolerancia del NTC y ambiente) |
| Incremento final de temperatura | 28,8 K | ±6 K (Rth del 20 %) |
| t₂₈ | 115 s | ±30 % |
| t₆₃ | 315 s | ±30 % |
| K, τ y θ | 5,0 K/W, 300 s y 15 s | ±20 %, ±30 % y del doble a la mitad |

El retardo θ es el número más sensible al montaje: depende de cómo esté pegado el NTC. Si sale mucho mayor de 15 s, revisa el contacto antes de seguir; el capítulo 21 explica por qué es el número que más limita el lazo.

Repite la prueba con el motor si tienes el puente H del capítulo 11 de *Potencia* y un encoder: 50 % de ciclo de trabajo (6 V de tensión media con 12 V) durante medio segundo y después 75 % (9 V), registrando la velocidad cada milisegundo. Con las manos lejos de la reductora y el motor sujeto a la mesa.

## Avería

Repites la prueba térmica una tarde, justo después de otra, y obtienes K = 3,3 K/W, τ = 300 s y θ = 15 s. Ni el montaje ni el firmware han cambiado. Antes del escalón, la lectura marcaba 35 °C.

<details class="ej" markdown="1">
<summary>¿Qué ha fallado?</summary>

La planta no estaba en reposo: el disipador seguía enfriándose de la prueba anterior. Partía de 35 °C, 10 K por encima del ambiente, y esa diferencia se apaga con su propia exponencial de τ = 300 s mientras la respuesta al escalón sube. Si se calculan los incrementos respecto al primer valor (35 °C), el enfriamiento se resta de la subida: el final parece más bajo (sale 25 + 28,8 = 53,8 °C, pero el incremento respecto a 35 es solo 18,8 K) y los dos instantes se adelantan. Con el modelo, sumando las dos respuestas:

```python
def enfriamiento(t, exceso=10.0):
    """Lo que queda del exceso de 10 K, que se apaga con los dos polos (empezando en reposo)."""
    return exceso * (TAU1 * math.exp(-t / TAU1) - TAU2 * math.exp(-t / TAU2)) / (TAU1 - TAU2)

mal = [(t, respuesta(t) + enfriamiento(t) - 10.0) for t in range(0, 2101)]
print([round(x, 1) for x in dos_puntos(mal, DP)])  # => [3.3, 299.6, 15.2]
```

Un error del 35 % en la ganancia, y τ y θ bien por pura casualidad: en este modelo lineal, el enfriamiento tiene exactamente la misma forma que la subida, así que el registro es una respuesta al escalón perfecta, pero de 18,8 K en lugar de 28,8. Nada en la forma de la curva avisa; solo el valor inicial. Un lazo sintonizado con K = 3,3 sería un 50 % más agresivo de lo previsto. La solución es esperar al reposo (cinco τ, 25 minutos), o, si no hay tiempo, partir de un régimen conocido y estable, con la planta ya caliente a un ciclo de trabajo fijo, y aplicar el escalón desde ahí. Y apuntar siempre el valor inicial y comprobar que el registro está plano antes del escalón.
</details>

## Resumen

- Un modelo **desde la física** explica la forma (polos, integradores, retardos); uno **de caja negra** da los números. Lo habitual es combinarlos.
- La **prueba del escalón**: régimen permanente, escalón moderado, registro hasta cinco constantes de tiempo, trabajo con incrementos.
- El modelo de **primer orden con retardo** (K, τ, θ) describe casi cualquier planta estable sin oscilaciones: un polo dominante y todos los retrasos pequeños agrupados en θ.
- **Método de los dos puntos**: t₂₈ = θ + τ/3 y t₆₃ = θ + τ, así que **τ = 1,5·(t₆₃ − t₂₈)** y **θ = t₆₃ − τ**; K es el incremento final entre el escalón.
- **Planta térmica**: K = 5,0 K/W, τ = 300 s, θ = 15 s. **Motor** (velocidad): K = 45,3 rad/s/V, τ = 13,8 ms, θ = 0,57 ms, con una zona muerta de 0,50 V por la fricción seca.
- Las **plantas integradoras** (la posición) acaban en rampa: se identifican por la pendiente o identificando la velocidad y añadiendo el integrador.
- Los **retardos** salen de la física (transporte), del sensor y del firmware (muestreo, cálculo, medias). El que metes tú en el firmware se suma a θ.
- La identificación se estropea si la planta no parte del **reposo**, si hay perturbaciones, por las **no linealidades** y por el ruido.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Aplica el método de la tangente a la respuesta exacta de la planta térmica: busca el punto de pendiente máxima, traza la tangente y calcula dónde corta el 0 y el valor final. Compara θ y τ con los del método de dos puntos.</summary>

La pendiente máxima ya la tienes; falta el instante en que ocurre y el valor de la salida en ese punto. La tangente corta el cero en θ = t* − y*/m y el final en θ + τ = t* + (y_final − y*)/m:

```python
i_max = max(range(1, len(exacto)), key=lambda i: exacto[i][1] - exacto[i - 1][1])
t_star, y_star = exacto[i_max]
m = (exacto[i_max][1] - exacto[i_max - 1][1]) / 0.1
theta_tg = t_star - y_star / m
tau_tg = (K_TH * DP - y_star) / m + t_star - theta_tg
print(round(t_star, 1), round(theta_tg, 1), round(tau_tg, 1))  # => 47.4 11.1 351.2
```

El método de la tangente da un retardo menor (11,1 s frente a 15,1) y una constante de tiempo mayor (351 s frente a 300): la tangente en el punto de pendiente máxima, a los 47 s, corta el cero antes de lo que arranca de verdad la curva, y como la exponencial real se curva antes de llegar al final, la recta tarda más en alcanzarlo. El cociente τ/θ pasa de 20 a 32, y las reglas de sintonía que dependen de él (capítulo 22) darían un lazo bastante más agresivo. El ajuste de la tangente no reproduce el 63,2 %: es un modelo pensado para la pendiente y el retardo, no para la curva entera. Y con un registro real, la derivada del ruido haría que t* saltara de un sitio a otro.
</details>

<details class="ej" markdown="1">
<summary>2. Identifica el motor con un escalón desde cero (de 0 a 3 V, partiendo del reposo). ¿Qué ganancia aparente sale y por qué?</summary>

Con el motor parado, `regimen_motor(0)` daría una velocidad negativa (la fórmula supone que gira hacia delante), así que hay que empezar con ω = 0 e i = 0:

```python
def escalon_desde_cero(v1, t_fin=0.1, dt=2e-6, cada=10):
    i = w = 0.0
    salida = [(0.0, 0.0)]
    for n in range(1, round(t_fin / dt) + 1):
        di = (v1 - R_M * i - K_M * w) / L_M
        dw = (K_M * i - T_F * math.tanh(w / 2) - B_V * w) / J_M
        i, w = i + di * dt, w + dw * dt
        if n % cada == 0:
            salida.append((n * dt, w))
    return salida

print([round(x * f, 2) for x, f in zip(dos_puntos(escalon_desde_cero(3.0), 3.0), (1, 1e3, 1e3))])  # => [37.77, 13.82, 0.58]
```

La ganancia aparente sale de 37,8 rad/s/V, más baja que 45,3, porque de los 3 V, unos 0,5 se van en vencer la fricción seca: la velocidad final es la de 2,5 V «útiles». Un modelo identificado así subestima la ganancia de la planta (un 17 %) y el lazo sintonizado con él sería más agresivo de lo previsto. La regla: identifica alrededor del punto de trabajo, con la planta ya en marcha.
</details>

<details class="ej" markdown="1">
<summary>3. Un compañero identifica la planta térmica con el firmware definitivo, que promedia 16 lecturas del NTC tomadas cada segundo, y le sale θ ≈ 24 s. Otro la identifica leyendo el ADC sin promediar y le sale θ ≈ 15 s. ¿Cuál tiene razón para sintonizar el lazo?</summary>

Los dos han medido bien cosas distintas. La planta física tiene θ ≈ 15 s; el lazo, con la media de 16 muestras, ve unos 7,5 s más (más el medio periodo del muestreo), porque la media es un filtro que retrasa (N − 1)/2 muestras. Para sintonizar, lo que importa es el retardo **que ve el controlador**: el de 24 s, si el firmware final va a promediar. Si se sintoniza con 15 s y luego se promedia, el lazo tendrá un 50 % más de retardo del previsto y menos margen (capítulo 21). La alternativa mejor, en general, es no promediar tanto: con 4 muestras, el retardo añadido es de 1,5 s y el ruido baja a la mitad (capítulo 16 de *Digital*).
</details>
