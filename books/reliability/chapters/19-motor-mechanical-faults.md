# Motores y mecánica

Un aparato con un motor tiene dos clases de averías que se parecen mucho desde fuera: las **eléctricas** (un bobinado abierto, unas escobillas gastadas, un transistor del puente quemado) y las **mecánicas** (un rodamiento seco, un engranaje con un diente roto, una carga que se ha endurecido). Las dos dan el mismo síntoma, «no tiene fuerza» o «hace ruido y se para», y las dos acaban a menudo juntas: un rodamiento duro obliga al motor a pedir más corriente, la corriente calienta el bobinado y quema el transistor que lo gobierna. Quien cambia el transistor sin mirar el rodamiento lo vuelve a quemar en una semana.

Este capítulo enseña a separarlas con medidas sencillas y con el motor como instrumento: la corriente en vacío dice cuánto rozamiento hay, la resistencia del bobinado medida girando el eje dice cómo están el rotor y las escobillas, y el motor usado como generador dice si sus imanes y su mecánica están sanos. Los números salen del **motor de referencia** de *Electrónica de potencia*, el motorreductor Pittman GM8224S026 (capítulos 9–11), con su modelo eléctrico y mecánico. El puente H y sus protecciones son los de los capítulos 9 y 10 de *Potencia*; los motores paso a paso y sin escobillas, los del 25, cuya avería típica (las bobinas cruzadas) se trató allí.

## Eléctrico o mecánico: la primera pregunta

El motor de continua con escobillas tiene una propiedad que lo convierte en un buen sensor de sí mismo: su corriente es su par (`T = k·i`) y su tensión interna es su velocidad (`E = k·ω`), con la misma constante `k`, 0,0218 V·s/rad en el motor de referencia. Midiendo tensión y corriente se sabe qué par está haciendo y a qué velocidad gira, sin tocar el eje. Las ecuaciones de régimen del capítulo 9 de *Potencia*, con los datos de la hoja:

```python
import math

R, L = 4.33, 2.34e-3          # ohmios, henrios
K = 0.0218                    # V·s/rad = N·m/A
J = 1.6e-6                    # kg·m², solo el rotor
T_F, B_V = 2.5e-3, 1.4e-6     # fricción seca (N·m) y viscosa (N·m·s/rad)
RED, REND = 187.7, 0.72       # reductora del GM8224S026

def regimen(v, par_carga=0.0, friccion=T_F):
    """Corriente (A) y velocidad del motor (rpm) en régimen con tensión v y un par de carga."""
    w = 0.0
    for _ in range(100):
        i = (friccion + B_V * w + par_carga) / K
        w = (v - R * i) / K
    return round(i, 3), round(w * 60 / (2 * math.pi))

print(regimen(12.0))  # => (0.148, 4976)
```

En vacío, 0,148 A y unas 5000 rpm. Esa corriente en vacío es la que necesita el motor para vencer **su propio rozamiento** (el de las escobillas, los cojinetes y el aire), y por eso es la primera medida del diagnóstico: si el rozamiento se triplica, porque un cojinete se ha quedado sin aceite, la corriente en vacío se dispara y la velocidad baja:

```python
print(regimen(12.0, friccion=3 * T_F))  # => (0.375, 4546)
```

0,375 A en lugar de 0,148: dos veces y media. La velocidad baja menos, un 9 %, porque el motor compensa el par de más con corriente, y es fácil no notarlo a simple vista. Un multímetro en serie, en cambio, lo ve al instante.

El método para separar eléctrico de mecánico tiene cuatro medidas, de la más barata a la más fina:

1. **Corriente en vacío**, con el motor separado de su carga (o con la carga en vacío) y a su tensión nominal. Comparada con la de la hoja o con la de un motor gemelo.
2. **Resistencia del bobinado girando el eje**, sin alimentar: dice si el rotor tiene una bobina abierta o en cortocircuito y si las escobillas hacen buen contacto.
3. **El motor como generador**: la tensión que da al girar dice si los imanes están sanos (`k`), y lo que tarda en pararse por sí solo, cuánto rozamiento hay.
4. **Corriente con carga**, comparada con la que debería pedir esa carga: si es mucho mayor, la carga (o la reductora) se ha endurecido.

![Escalera de diagnóstico de un motor de continua con escobillas. Arriba, el síntoma: no tiene fuerza, hace ruido o se para. Primer peldaño: ¿le llega la tensión prevista en los bornes, medida con el motor conectado? Si no le llega, el problema está en el driver o la alimentación: se comprueba el puente H y su fusible. Segundo peldaño: ¿la corriente en vacío es mucho mayor que la de la hoja, con el motor suelto de su carga? Si lo es, el rozamiento es alto: rodamientos o casquillos secos. Tercer peldaño: ¿la resistencia girando el eje salta o se abre, medida con el óhmetro y el motor sin alimentar? Si salta, hay una bobina abierta o en cortocircuito, o escobillas gastadas. Cuarto peldaño: ¿la tensión como generador es baja, medida a una velocidad conocida? Si lo es, los imanes se han debilitado. Quinto peldaño: ¿la corriente con carga es alta pero el motor suelto está bien? Si es así, la carga o la reductora se han endurecido. Si nada de eso aparece, el motor está sano y se revisa el control y su medida de corriente.](figures/19-motor-ladder.svg "La escalera de un motor: primero lo que le llega, después el motor suelto y por último la carga")

## Rodamientos y casquillos

Los motores pequeños no suelen llevar rodamientos de bolas sino **casquillos sinterizados**: cilindros de bronce poroso empapados en aceite, que lo sueltan poco a poco al calentarse con el giro y lo reabsorben al enfriarse. Con los años, el aceite se evapora o se oxida y se convierte en barniz, el polvo entra, y el eje empieza a rozar metal con metal. Los rodamientos de bolas de los motores más grandes fallan de otra manera: la grasa se seca, una bola se marca, entra suciedad o una corriente que no debería cruzarlos los pica (en los motores alimentados con convertidores, un problema que aquí no aparece).

Los síntomas, de menos a más avanzado:

- **Corriente en vacío alta**, como en la sección anterior, y el motor que se calienta en vacío.
- **Ruido**: un silbido o chirrido en los casquillos secos; un ronroneo áspero que cambia con la velocidad en un rodamiento de bolas dañado.
- **Arranque difícil**: el motor necesita más tensión de la normal para empezar a girar, porque el rozamiento estático de un casquillo seco es mayor que el dinámico. Con PWM, el ciclo de trabajo mínimo para que arranque sube.
- **Holgura**: el eje se mueve en sentido radial si lo empujas con el dedo (un casquillo gastado). Un poco de holgura axial es normal en muchos motores; la radial no.

La prueba más reveladora es la **parada libre**. Si el motor gira en vacío y le quitas la alimentación dejando los bornes al aire, se para solo por su rozamiento, y lo que tarda depende directamente de él. Con los bornes al aire no pasa corriente, así que no hay par eléctrico: la tensión en bornes es la fuerza contraelectromotriz pura, `E = k·ω`, y el osciloscopio enseña la velocidad del motor mientras se frena. Simulado con el modelo del motor de referencia del capítulo 9 de *Potencia*, sano y con el rozamiento triplicado (el parámetro `tl` del subcircuito suma un par de 5 mN·m a los 2,5 de la fricción seca):

```spice
* archivo: motor.inc
* Motor de continua de referencia (Pittman GM8224S026): bornes a y b, velocidad en w (1 V = 1 rad/s).
.subckt MOTOR a b w params: tl=0
R1 a x 4.33
L1 x y 2.34m
Vi y z 0
Be z b V=0.0218*v(w)
Bt 0 w I=0.0218*i(Vi) - (2.5m + {tl})*tanh(v(w)/2) - 1.4u*v(w)
Cj w 0 1.6u
.ends MOTOR
```

```spice
Motor en vacio: corriente a 12 V, sano y con el rozamiento triplicado
.include motor.inc
V1 a 0 12
X1 a 0 w MOTOR
V2 b 0 12
X2 b 0 w2 MOTOR tl=5m
.control
tran 10u 200m
meas tran i_sano find i(V1) at=200m
meas tran i_duro find i(V2) at=200m
let ia = -i_sano
let ib = -i_duro
print ia  $ => 0,148 A
print ib  $ => 0,375 A
.endc
.end
```

```spice
Parada libre con los bornes al aire: la tension en bornes es k por omega
.include motor.inc
Rv a 0 10meg
X1 a 0 w MOTOR
Rv2 b 0 10meg
X2 b 0 w2 MOTOR tl=5m
.ic v(w)=521 v(w2)=521
.control
tran 100u 400m uic
meas tran e0 find v(a) at=1m
meas tran t_mitad when v(a)=5.68 fall=1
meas tran t_mitad_duro when v(b)=5.68 fall=1
meas tran t_para when v(a)=1 fall=1
meas tran t_para_duro when v(b)=1 fall=1
print e0  $ => 11,3 V
print t_mitad  $ => 137 ms
print t_mitad_duro  $ => 51,8 ms
print t_para  $ => 264 ms
print t_para_duro  $ => 96,3 ms
.endc
.end
```

Los 10 MΩ en bornes son el osciloscopio. Al soltar la alimentación, la tensión arranca en 11,3 V (`0,0218 · 521 rad/s`: los 12 V menos lo que caía en la resistencia) y baja a la mitad en 137 ms con el motor sano; con el rozamiento triplicado, en 52 ms. La curva entera, en la figura: una caída casi recta, porque la fricción seca da un par constante y por tanto una deceleración constante (`(T_F + tl)/J`), con un final redondeado donde la fricción viscosa y el `tanh` del modelo toman el relevo.

![Gráfica de la tensión en bornes de un motor de continua que se para solo con los bornes al aire, durante 300 ms. La tensión es la fuerza contraelectromotriz, proporcional a la velocidad. Las dos curvas empiezan en 11,3 V. La del motor sano baja casi en línea recta y llega a la mitad, 5,68 V, a los 137 ms y a cero hacia los 290 ms. La del motor con el rozamiento triplicado baja casi tres veces más deprisa: la mitad a los 52 ms y cero hacia los 105 ms. Una nota indica que la pendiente es el par de rozamiento dividido por la inercia, y el valor inicial, k por la velocidad.](figures/19-coast-down.svg "La parada libre: el valor inicial da k·ω y la pendiente, el rozamiento")

Con la pendiente se calcula el par de rozamiento sin desmontar nada. En la parte recta, `dω/dt ≈ −T/J`, y como `E = k·ω`, la pendiente de la tensión es `k·T/J`:

```python
def rozamiento_por_pendiente(v0, t_mitad, j=J, k=K):
    """Par de rozamiento (N·m) a partir de lo que tarda E en bajar a la mitad."""
    pendiente = (v0 / 2) / t_mitad          # V/s
    return pendiente * j / k

print(round(rozamiento_por_pendiente(11.31, 0.137) * 1000, 2))  # => 3.03
print(round(rozamiento_por_pendiente(11.31, 0.0518) * 1000, 2))  # => 8.01
```

Salen 3,0 y 8,0 mN·m, frente a los 2,5 y 7,5 mN·m de fricción seca del modelo: el medio mN·m de más es la parte viscosa (1,4 µN·m·s/rad por unos 400 rad/s de media en la primera mitad). La medida necesita la inercia del rotor, que da la hoja (o la de un motor gemelo); comparando dos motores iguales, ni eso hace falta: el que se para tres veces antes tiene tres veces más rozamiento.

Una salvedad importante: en un motorreductor, la parada libre mide el motor **más** la reductora y lo que cuelgue de ella. Para separar, se repite con el motor desacoplado si se puede.

La reparación de un casquillo seco, en los motores que se pueden abrir sin romperlos, es limpiar y volver a impregnar con un aceite fino adecuado; en la mayoría de los motores pequeños sellados, el motor se sustituye. Antes, conviene preguntarse por qué se secó: un motor que trabajaba caliente (sobrecargado, junto a una fuente de calor) se secará otra vez.

## Escobillas, conmutador y bobinado

En un motor con escobillas, la corriente entra al rotor por dos piezas de carbón (o de metal precioso en los motores pequeños) que rozan contra el **conmutador**, un cilindro partido en **delgas** de cobre, cada una unida a los extremos de las bobinas del rotor. Al girar, las escobillas pasan de una delga a la siguiente e invierten la corriente en cada bobina en el momento justo. Es un contacto deslizante que conmuta corriente miles de veces por minuto, y por eso es lo que más se desgasta:

- **Escobillas gastadas**: el carbón se consume con el roce; el muelle que lo empuja pierde recorrido y fuerza, el contacto se vuelve intermitente. Síntomas: el motor arranca solo en ciertas posiciones, funciona a tirones o se para si lo golpeas, y produce **chispas** visibles por las ranuras de ventilación (un poco de chisporroteo azulado es normal en motores de carbón; un anillo de fuego alrededor del conmutador, no).
- **Conmutador sucio o marcado**: el polvo de carbón se acumula entre delgas y las une (un cortocircuito parcial entre delgas), o las chispas las queman y las dejan rugosas.
- **Bobina abierta**: un hilo roto o una soldadura a la delga suelta. El motor tiene «puntos muertos»: posiciones en que no arranca.
- **Bobina en cortocircuito**: el barniz entre espiras se ha quemado por un sobrecalentamiento. El motor consume más, se calienta en vacío y tiene menos par.

Todo eso se ve con una medida que no necesita más que el óhmetro: la **resistencia entre bornes girando el eje despacio**. A medida que las escobillas pasan por las delgas, la resistencia cambia un poco porque cambia cómo se reparten las bobinas entre los dos caminos de corriente del rotor. En un rotor sano el dibujo se repite igual en cada delga; una bobina abierta o en cortocircuito lo rompe en posiciones concretas.

Un modelo lo enseña. El rotor es un anillo de bobinas unidas por sus delgas; las dos escobillas tocan delgas opuestas y dividen el anillo en dos caminos en paralelo; y cuando una escobilla toca dos delgas a la vez, la bobina que hay entre ellas queda en cortocircuito y no cuenta. La hoja del motor de referencia no dice cuántas delgas tiene, así que el modelo usa un rotor de ejemplo de 7 bobinas de 2,6 Ω, con 0,1 Ω por escobilla, que da en promedio la resistencia en bornes de la hoja:

```python
def r_bornes(bobinas, a, ancho=0.3, r_esc=0.1):
    """R entre bornes con la escobilla A en la posición a (en delgas) y la B enfrente.

    La bobina k une las delgas k y k + 1 de un anillo. Una escobilla toca las delgas que caen
    bajo su ancho, y la bobina entre dos delgas que toca la misma escobilla no cuenta."""
    n = len(bobinas)

    def delgas(x):
        return {k % n for k in range(math.floor(x) - 1, math.floor(x) + 3)
                if abs(x - k) < 0.5 + ancho / 2}

    ta, tb = delgas(a), delgas(a + n / 2)

    def camino(paso):                    # de A a B por un lado del anillo
        k = next(s for s in ta if (s + paso) % n not in ta)
        r = 0.0
        while k not in tb:
            r += bobinas[k if paso == 1 else (k - 1) % n]
            k = (k + paso) % n
        return r

    r1, r2 = camino(1), camino(-1)
    r_par = r2 if r1 == math.inf else r1 if r2 == math.inf else r1 * r2 / (r1 + r2)
    return round(r_par + 2 * r_esc, 2)

def girar(bobinas, pasos=28):
    """Lecturas del óhmetro en una vuelta, con `pasos` posiciones."""
    n = len(bobinas)
    return [r_bornes(bobinas, k * n / pasos) for k in range(pasos)]

sano = girar([2.6] * 7)
abierta = girar([2.6] * 6 + [math.inf])
corto = girar([2.6] * 6 + [0.2])
for nombre, lecturas in (("sano", sano), ("abierta", abierta), ("corto", corto)):
    print(nombre, min(lecturas), max(lecturas), round(sum(lecturas) / len(lecturas), 2))
```

```text
sano 4.1 4.66 4.38
abierta 4.1 10.6 8.28
corto 3.39 4.15 3.73
```

El rotor sano alterna entre 4,10 y 4,66 Ω (dos lecturas que se repiten en cada delga, con una media de 4,38 Ω, cerca de los 4,33 de la hoja). Con una bobina abierta, en las posiciones en que esa bobina está en uno de los dos caminos (casi todas), ese camino entero se abre y la resistencia salta a 8,0–10,6 Ω; solo en las dos posiciones en que una escobilla la cortocircuita vuelve a 4,1 Ω. Con una bobina en cortocircuito, la resistencia baja en casi todas las posiciones (de 3,39 a 4,15 Ω, con una media de 3,73) y el patrón deja de repetirse igual en cada delga. La figura muestra las tres vueltas.

![Gráfica de la resistencia entre bornes de un motor de 7 delgas, medida en 28 posiciones de una vuelta del eje. El rotor sano alterna de forma regular entre 4,10 y 4,66 Ω. Con una bobina abierta, la resistencia salta a 8,0 Ω en la mayoría de las posiciones y a 10,6 Ω en algunas, y solo vuelve a 4,1 Ω en las dos posiciones en que una escobilla cortocircuita la bobina rota. Con una bobina en cortocircuito, la resistencia baja en casi todas las posiciones, con valores de 3,39, 3,75 y 4,15 Ω que se alternan de forma irregular, y solo vuelve a 4,1 Ω en las dos posiciones en que la bobina dañada queda cortocircuitada por una escobilla.](figures/19-commutator-resistance.svg "La resistencia girando el eje: un patrón regular en el rotor sano, saltos con una bobina abierta, valores bajos e irregulares con una en cortocircuito")

En la mesa, la lectura de un óhmetro de 3½ dígitos a esa escala (con 0,1 Ω de resolución y una incertidumbre de varias décimas en las puntas) ve sin problemas el salto de una bobina abierta; el valle de una en cortocircuito, a veces; y las escobillas gastadas se notan como lecturas que **bailan** en la misma posición o que se abren por momentos al girar, porque el contacto no es estable. Un detalle práctico: el óhmetro inyecta muy poca corriente y una capa de óxido o de carbón en el conmutador puede dar lecturas altas que desaparecen con corriente. Si las lecturas son raras, repite con la fuente de laboratorio limitada a 0,5 A y midiendo la tensión en bornes (resistencia por caída de tensión, como la medida a cuatro hilos del capítulo 22), con el motor sujeto para que no gire.

Las escobillas se pueden cambiar en los motores que las tienen en portaescobillas accesibles (herramientas, aspiradoras pequeñas, motores industriales), por otras del mismo tamaño y grado de carbón; en los motores pequeños de escobillas metálicas soldadas, se cambia el motor. Un conmutador sucio se limpia con alcohol isopropílico y un palillo de madera entre las delgas (sin metal, que las raya), con el motor sin alimentar y el alcohol evaporado del todo antes de probarlo: es inflamable, y las chispas del conmutador lo encenderían.

## El motor como generador

Un motor de continua es reversible: si se hace girar su eje, da una tensión `E = k·ω` en sus bornes. Esa tensión dice directamente si `k` sigue siendo el de la hoja, y `k` depende del campo de los imanes. Los imanes de ferrita (los cerámicos del motor de referencia) pueden **desimanarse** en parte si el motor se calienta mucho o si una corriente muy grande (un bloqueo largo, una contramarcha sin límite) crea un campo opuesto suficiente. Un motor con los imanes debilitados tiene menos `k`: en vacío gira **más deprisa** (necesita más velocidad para generar la misma E), pide más corriente para el mismo par y se calienta más con carga. Es un fallo engañoso porque a primera vista el motor «va bien», incluso mejor.

La prueba del generador necesita conocer la velocidad. En un motor con encoder (el GM8224 se vende con el E30A de 500 líneas, capítulo 19 de *Señales y control*), el propio encoder la da. Sin él, sirve la parada libre de la sección anterior: el valor inicial de la tensión en bornes es `k·ω0`, y `ω0` se puede medir con un tacómetro óptico o contando los pulsos de una marca en el eje con un fototransistor. Con los números del motor de referencia:

```python
def k_medida(e, rpm):
    return e / (rpm * 2 * math.pi / 60)

print(round(k_medida(11.31, 4976), 4))  # => 0.0217
print(round(k_medida(11.31, 5600), 4))  # => 0.0193
```

Si el motor sano da 11,31 V a 4976 rpm, `k` es 0,0217 V·s/rad, la de la hoja. Si un motor gemelo da la misma tensión pero girando a 5600 rpm, su `k` ha caído un 11 %: sus imanes han perdido campo. No tiene reparación práctica en un motor pequeño: se sustituye.

## La reductora

La mayoría de los motores pequeños llevan una reductora de engranajes que convierte miles de revoluciones con poco par en decenas con mucho. La del motor de referencia reduce 187,7 veces con un rendimiento del 72 %, y admite 1,24 N·m en el eje de salida, cuando el motor bloqueado podría dar unos 6,4 N·m (capítulo 9 de *Potencia*). Ese dato explica la avería más frecuente: **dientes rotos** por un bloqueo sin limitación de corriente. El motor empuja, la carga no se mueve, y el diente más cargado de la última etapa cede.

Los síntomas de una reductora dañada:

- **Holgura** (*backlash*): el eje de salida gira un ángulo libre antes de arrastrar al motor. Todas las reductoras tienen algo; una que antes no tenía y ahora tiene mucho tiene dientes gastados.
- **Saltos**: el motor gira, el eje de salida se mueve a tirones o se para en un punto concreto de cada vuelta y luego sigue (un diente roto).
- **El motor gira y el eje no**: un engranaje partido o desacoplado del eje. La corriente es la de vacío, o menos.
- **Ruido periódico**: un golpe en cada vuelta de un engranaje concreto.

La frecuencia del golpe dice qué engranaje es, porque cada etapa gira a una velocidad distinta. Con el osciloscopio midiendo la corriente del motor (la caída en un shunt de 0,22 Ω, como en el capítulo 11 de *Potencia*), un diente roto en el eje de salida da un pico de corriente por cada vuelta de ese eje; uno en el piñón del motor, uno por cada vuelta del motor. Con 12 V, en vacío:

```python
rpm_motor = regimen(12.0)[1]
rpm_salida = rpm_motor / RED
print(round(rpm_motor / 60, 1), round(rpm_salida, 1), round(60 / rpm_salida, 2))  # => 82.9 26.5 2.26
```

Un pico cada 12 ms (83 por segundo) es el motor o su piñón; uno cada 2,26 s, el eje de salida. Las etapas intermedias caen entre medias, y sus relaciones (si la hoja las da, o contando dientes) dicen cuál es.

La otra cara de la reductora es la carga que se endurece: un mecanismo sucio, una guía sin grasa, un retrovisor helado. El motor pide más corriente para el mismo trabajo. Con la reductora del motor de referencia, un par de 0,5 N·m en el eje de salida, sumado al rozamiento triplicado de antes:

```python
par_motor = 0.5 / (RED * REND)              # 0,5 N·m en la salida, visto desde el motor
print(regimen(12.0, par_carga=par_motor))  # => (0.316, 4658)
print(regimen(12.0, par_carga=par_motor, friccion=3 * T_F))  # => (0.542, 4228)
```

Con el motor sano, 0,316 A; con los casquillos secos, 0,542 A: justo el límite de 0,54 A a partir del cual el par en la salida pasa del que admite la reductora, según el capítulo 9 de *Potencia* (el rozamiento extra está en el motor y no llega a la reductora, pero el control que limita a 540 mA ya no distingue). Es el camino por el que un rodamiento seco acaba disparando la protección de corriente del capítulo 11 de *Potencia* o, si no la hay, quemando el driver.

## El puente H quemado

El puente H del capítulo 9 de *Potencia* tiene cuatro MOSFET, y su fallo típico es uno de ellos en cortocircuito entre drenador y fuente. Las causas son las que ese capítulo y el 10 enseñaron a evitar: el **shoot-through** (los dos transistores de una rama a la vez, por un cambio de sentido sin pausa o un tiempo muerto insuficiente), el pico de la carga inductiva sin camino de libre circulación, la **contramarcha** sin límite (4,86 A de pico frente a 2,77 de arranque en el motor de referencia) y el **motor bloqueado** sin protección, que mantiene la corriente de arranque hasta que algo se calienta de más.

Los síntomas dependen de cuál muera:

- Un transistor de **abajo** en cortocircuito: con el motor en el sentido que usa ese transistor, gira normal (el transistor ya conduce de todos modos, y el PWM deja de regular: siempre a tope); en el otro sentido, el transistor de arriba de esa rama cortocircuita la fuente. Salta el fusible o la fuente entra en límite.
- Un transistor **abierto**: el motor gira en un sentido y en el otro no hace nada.
- La puerta en cortocircuito con la fuente o el drenador: el driver se carga, la señal de puerta no llega a sus niveles y el transistor se calienta en zona lineal.

El diagnóstico se hace **sin alimentar y sin el motor**, con el multímetro en prueba de diodo, aprovechando los diodos internos de los MOSFET. En el puente del capítulo 9 de *Potencia* (canal P arriba con la fuente a Vin, canal N abajo con la fuente a masa), entre cada punto medio (A o B) y los raíles:

| Puntas (roja → negra) | Sano | Un MOSFET en cortocircuito |
|---|---|---|
| masa → A | unos 0,5 V (diodo del N de abajo) | casi 0 V en los dos sentidos si es el de abajo |
| A → masa | abierto | casi 0 V |
| A → Vin | unos 0,5 V (diodo del P de arriba) | casi 0 V en los dos sentidos si es el de arriba |
| Vin → A | abierto | casi 0 V |

Un transistor abierto no se ve así (el diodo interno sigue ahí); se ve con el puente alimentado desde una fuente con límite de corriente, una carga resistiva en lugar del motor (una lámpara de 12 V o una resistencia de potencia) y midiendo la tensión en A y B con cada combinación de entradas.

Cambiar el transistor quemado es la mitad de la reparación. La otra mitad es encontrar por qué murió: medir la corriente en vacío y con carga del motor (¿se endureció la mecánica?), revisar los diodos de libre circulación y los TVS (capítulo 10 de *Potencia*), comprobar que el firmware hace la pausa antes de invertir y, si el puente no tenía protección de corriente, añadirla o limitarla en la fuente. Y cambiar los dos transistores de la rama, no solo el muerto: el compañero ha sufrido el mismo pico y puede estar dañado sin que se note.

## En la mesa

Vas a hacer las tres pruebas del motor suelto con el motor de referencia o con cualquier motor de continua de escobillas de 6–12 V (un motor de juguete o de un ventilador de ordenador antiguo de escobillas sirve; uno sin escobillas, no). Material: la fuente de laboratorio con límite de corriente, el multímetro, el osciloscopio y una pinza de cocodrilo para sujetar el cable. Sujeta el motor a la mesa con una brida o una mordaza: al arrancar, el par de reacción lo hace saltar.

1. **Resistencia girando el eje.** Sin alimentar, mide la resistencia entre bornes en varias posiciones del eje (si tu motor tiene reductora y no se puede girar a mano sin forzarla, da un toque de tensión entre medida y medida para que se mueva un poco). Anota el mínimo y el máximo.
2. **Corriente en vacío.** Alimenta a la tensión nominal con el límite en 1 A y mide la corriente en régimen. Compárala con la de la hoja o con la de un motor gemelo.
3. **Parada libre.** Con el osciloscopio en los bornes (sonda ×10, 2 V/div, 50 ms/div, disparo en flanco de bajada), desconecta un cable de la fuente con el motor girando. La traza es la fuerza contraelectromotriz cayendo.

Lo esperado con el motor de referencia (simulado con su modelo, sin la reductora: con ella, la parada es más rápida y la corriente en vacío mayor, porque se suman sus pérdidas):

| Medida | Esperado | Margen razonable |
|---|---|---|
| Resistencia girando el eje | entre 4,1 y 4,7 Ω, patrón regular | la hoja da 4,33 Ω; ±10 % y las puntas |
| Corriente en vacío a 12 V | 0,148 A | la hoja da 0,18 A a 24 V; con la reductora, más |
| Tensión al soltar | 11,3 V | ±5 %: `k` y la velocidad real |
| Tiempo a la mitad | 137 ms | ±30 %: el rozamiento real y la reductora |

Si tienes dos motores iguales, haz las tres pruebas en los dos: la comparación entre gemelos vale más que cualquier cifra de hoja, porque elimina las tolerancias de fabricación de tu lote.

## Avería

Una persiana motorizada de un modelo de maqueta, con un motorreductor como el de referencia y su puente H con limitación de corriente a 540 mA (el control del capítulo 11 de *Potencia*), se para a media subida y el informe del firmware dice FALLO: motor bloqueado. Bajando, funciona. Desmontas el motor de la persiana y mides con el motor suelto, sin la reductora (se separa con dos tornillos):

- Resistencia girando el eje: entre 4,1 y 4,7 Ω, patrón regular.
- Corriente en vacío a 12 V: 0,38 A.
- Parada libre: la tensión arranca en 10,4 V y baja a la mitad en 50 ms.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La resistencia está bien: el bobinado, las escobillas y el conmutador están sanos, y la avería no es eléctrica. La corriente en vacío es dos veces y media la esperada (0,38 frente a 0,148 A) y la parada libre, casi tres veces más rápida: el **rozamiento** del motor se ha triplicado. Con las cuentas del capítulo:

```python
v0, t_mitad = 10.4, 0.050
print(round(rozamiento_por_pendiente(v0, t_mitad) * 1000, 1))  # => 7.6
print(round(K * 0.38 * 1000, 1))  # => 8.3
```

Dos estimaciones independientes del par de rozamiento coinciden: unos 7,6 mN·m por la parada libre y unos 8,3 mN·m por la corriente en vacío (`k·I`, que incluye también la parte viscosa), frente a 2,5–3 mN·m del motor sano. La tensión al soltar, 10,4 V en lugar de 11,3, también encaja: el motor gira más despacio en vacío porque gasta más corriente en el rozamiento y cae más tensión en su resistencia (`12 − 4,33 · 0,38 ≈ 10,4 V`). No hay indicio de imanes débiles, que darían lo contrario: más velocidad.

¿Por qué se para subiendo y no bajando? Subir la persiana pide par contra su peso; bajar, casi ninguno (el peso ayuda). Con el rozamiento triplicado, la corriente al subir pasa de los 540 mA del límite (la cuenta del capítulo daba 0,542 A con 0,5 N·m en la salida), y el control hace lo que debe: lo interpreta como un bloqueo y corta. El control y el driver están bien.

La causa es un casquillo seco: se nota al girar el eje con los dedos (más duro que el de un motor gemelo) y suele chirriar. Si el motor se puede abrir, limpieza y aceite; si no, motor nuevo. Antes de cerrar, la reductora suelta también se prueba a mano: debe girar suave y sin puntos duros. Y una pregunta para el dueño: si la persiana sube atascada por una guía sucia, el motor nuevo durará poco.
</details>

## Resumen

- En un motor de continua, la corriente es el par y la tensión interna es la velocidad, con la misma `k` (0,0218 V·s/rad en el motor de referencia). Midiendo tensión y corriente se sabe qué hace el motor sin tocarlo.
- La corriente en vacío mide el rozamiento propio: 0,148 A en el motor de referencia sano, 0,375 A con el rozamiento triplicado, con solo un 9 % menos de velocidad.
- La parada libre con los bornes al aire enseña `E = k·ω` cayendo: el valor inicial da `k·ω0` y la pendiente, el rozamiento (137 ms a la mitad en el motor sano, 52 ms con el triple). De la pendiente sale el par: 3,0 frente a 8,0 mN·m.
- La resistencia girando el eje revela el rotor: un patrón regular si está sano (4,10–4,66 Ω en el modelo de 7 delgas), saltos a 8–10,6 Ω con una bobina abierta, valores más bajos e irregulares con una en cortocircuito y lecturas que bailan con escobillas gastadas.
- Imanes debilitados: menos `k`, más velocidad en vacío y más corriente con carga. Se ven como generador a velocidad conocida.
- La reductora se rompe por bloqueos sin límite de corriente; la frecuencia del golpe en la corriente dice qué engranaje es (83 Hz el motor, uno cada 2,26 s el eje de salida a 12 V).
- Un MOSFET del puente en cortocircuito se ve sin alimentar con la prueba de diodo entre cada punto medio y los raíles; uno abierto, con una carga resistiva y la fuente limitada. Se cambia la rama entera y se busca por qué murió.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un ventilador de escobillas de 12 V consume 0,30 A en lugar de los 0,15 A de su gemelo, gira a casi la misma velocidad y está más caliente. ¿Qué dos causas son posibles y qué medida las separa?</summary>

Más corriente con casi la misma velocidad significa más par: o el motor tiene **más rozamiento** (cojinetes secos, una aspa que roza la carcasa, polvo), o tiene una **bobina en cortocircuito**, que hace circular corriente dentro del rotor sin producir par útil y lo calienta. Un tercer candidato, las aspas con más carga aerodinámica (un filtro obstruido delante), solo vale si el gemelo no trabaja en las mismas condiciones.

Las separa la **resistencia girando el eje**, sin alimentar: con una bobina en cortocircuito, el patrón tiene valles en ciertas posiciones que el gemelo no tiene. Si el patrón es igual que el del gemelo, la avería es mecánica, y lo confirma la parada libre (se para antes que el gemelo) y el tacto del eje al girarlo con la mano (más duro, o con un punto donde roza). En un ventilador hay una prueba más rápida aún: quitar las aspas o mirar si rozan.
</details>

<details class="ej" markdown="1">
<summary>2. Con el modelo del capítulo, ¿qué resistencia mínima y máxima medirías girando el eje de un rotor de 7 bobinas en el que dos delgas vecinas están unidas por polvo de carbón (una bobina en cortocircuito casi total, 0,05 Ω)? ¿Y si son dos bobinas no vecinas?</summary>

```python
una = girar([2.6] * 6 + [0.05])
dos = girar([2.6, 0.05, 2.6, 2.6, 0.05, 2.6, 2.6])
print(min(una), max(una))  # => 3.34 4.11
print(min(dos), max(dos))  # => 2.83 3.36
```

Con una bobina puenteada, la resistencia baja hasta 3,34 Ω y no pasa de 4,11 Ω (el rotor sano va de 4,10 a 4,66 Ω); con dos, se queda entre 2,83 y 3,36 Ω en todas las posiciones. Con una sola, en las dos posiciones en que la bobina dañada queda cortocircuitada por una escobilla, la lectura es la de un rotor sano. Por eso la medida se hace en muchas posiciones y se compara el patrón, no una lectura: con una sola podrías caer justo donde todo parece normal, y con un rotor sano de referencia (un motor gemelo) la diferencia salta a la vista.

El arreglo de un puente de carbón entre delgas es la limpieza del conmutador con alcohol isopropílico y un palillo de madera, sin alimentar, dejando evaporar el alcohol antes de probar. Después se repite la medida: si los valles desaparecen, era suciedad; si siguen, el aislamiento de la bobina está dañado.
</details>

<details class="ej" markdown="1">
<summary>3. En el puente H de un robot, la rueda izquierda solo gira hacia delante; hacia atrás, la fuente del robot (una batería con un fusible de 3 A) funde el fusible. Con el robot apagado y el motor desconectado, mides en prueba de diodo entre el punto medio B de ese puente y masa: 0,02 V en los dos sentidos. ¿Qué componente está mal, por qué funde hacia atrás y no hacia delante, y qué compruebas antes de dar la reparación por terminada?</summary>

0,02 V en los dos sentidos entre B y masa es un cortocircuito: el MOSFET de **abajo de la rama B** (QD en el puente del capítulo 9 de *Potencia*) está en cortocircuito entre drenador y fuente.

Hacia delante, el puente enciende QA arriba a la izquierda y hace PWM en QD: QD ya conduce siempre, así que el motor gira (a plena tensión, sin regulación de velocidad, lo que el usuario quizá no haya notado). Hacia atrás, el puente enciende QB arriba a la derecha y QC abajo a la izquierda: QB queda en serie con el QD muerto, directamente entre la batería y masa, y el fusible se funde.

Antes de dar la reparación por terminada: cambiar QD y también QB, que ha recibido el cortocircuito (o al menos medirlo, con la prueba de diodo y con la fuente limitada y una carga resistiva); medir el motor suelto (corriente en vacío y resistencia girando el eje) para descartar que un motor endurecido o con una bobina en cortocircuito haya provocado la sobrecarga; revisar los diodos de libre circulación o TVS del puente; y comprobar en el firmware la pausa antes de invertir el sentido y el límite de corriente. Por último, probar el puente reparado con la fuente de laboratorio limitada antes de devolverle la batería.
</details>
