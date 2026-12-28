# Máquinas de imanes permanentes

El alternador del capítulo 17 necesita una corriente continua en el rotor para crear su campo, y esa corriente cuesta escobillas o una excitatriz, y pérdidas en el cobre del rotor que hay que evacuar. Si se sustituye el electroimán por un **imán permanente**, el campo sale gratis: no hay cobre en el rotor, no hay pérdidas en él y la máquina cabe en mucho menos sitio. Es la máquina de los coches eléctricos, de los patinetes, de los drones, de los ventiladores de un portátil, de los servos de un robot y de los aerogeneradores de accionamiento directo. A cambio, el campo ya no se puede regular: la fuerza electromotriz solo depende de la velocidad.

El capítulo 25 de *Electrónica de potencia* ya presentó el **brushless** (BLDC) desde el lado del puente: la conmutación en seis pasos, los sensores Hall, la constante Kv, el paso por cero de la fuerza contraelectromotriz y lo que hay dentro de un ESC. Este capítulo mira la máquina por dentro: qué hace el imán en el circuito magnético y por qué se le puede desmagnetizar, por qué un BLDC y un **PMSM** (*permanent magnet synchronous motor*) son la misma máquina con devanados distintos, cuánto par se pierde conmutando en seis pasos un motor de fuerza contraelectromotriz senoidal, qué son las combinaciones de ranuras y polos como «12N14P» y el par de retención, qué velocidad máxima tiene el motor con una tensión dada y por qué el **debilitamiento de campo** funciona en un coche y no en un motor de gimbal. Todo con el **PMSM de referencia del libro**, que volverá en los capítulos 24, 26 y 28. Necesitas los circuitos magnéticos (capítulo 2), el campo giratorio (capítulo 11) y el modelo del alternador (capítulo 17).

## El imán en el circuito magnético

Un imán permanente es un material ferromagnético **duro**: su ciclo de histéresis (capítulo 2) es tan ancho que, una vez magnetizado, conserva una inducción grande sin corriente. Lo que importa de él es el **segundo cuadrante** del ciclo, donde trabaja: la inducción `B` es positiva y el campo `H` dentro del imán, negativo. La hoja de datos lo resume en tres números:

- **Br**, la inducción remanente: la que tiene el imán con `H = 0`, cerrado sobre un hierro ideal sin entrehierro.
- **HcB**, la coercitividad: el campo inverso que lleva `B` a cero.
- **HcJ**, la coercitividad intrínseca: el campo inverso que destruye la magnetización del material. Pasado el **codo** de la curva, el imán pierde magnetización de forma irreversible.

Entre `Br` y el codo, la curva es casi una recta, la **recta de retroceso**: el imán se comporta como una fuente de fuerza magnetomotriz con una permeabilidad relativa algo mayor que 1. Con los números de la hoja de un neodimio-hierro-boro sinterizado de grado N48 (Arnold Magnetic Technologies: `Br` = 1,40 T, `HcB` = 963 kA/m nominales):

```python
import math

MU0 = 4e-7 * math.pi
BR, HCB = 1.40, 963e3                    # T y A/m, grado N48 (valores nominales de la hoja)
MU_REC = BR / (MU0 * HCB)                # pendiente de la recta que une los dos puntos de la hoja
print(round(MU_REC, 3))  # => 1.157
```

En un motor de **imanes superficiales**, el imán de espesor `lm` está pegado al rotor, y su flujo cruza el entrehierro `g` hasta el estátor. Si el hierro es ideal y no hay dispersión, la ley de Ampère alrededor del circuito, sin corriente, dice que `Hm·lm + Hg·g = 0`, y la continuidad del flujo, que `B` es la misma en el imán y en el entrehierro. Juntas con la recta de retroceso dan la inducción en el entrehierro:

```python
def b_entrehierro(lm, g, br=BR, mu_rec=MU_REC):
    """Inducción en el entrehierro de un imán superficial ideal (sin dispersión ni saturación)."""
    return br / (1 + mu_rec * g / lm)

print(round(b_entrehierro(2e-3, 0.5e-3), 3), "T")  # => 1.086 T
print(round(b_entrehierro(2e-3, 1.0e-3), 3), "T")  # => 0.887 T
```

Con 2 mm de imán y medio milímetro de entrehierro, 1,09 T; doblar el entrehierro cuesta un 18 %. Por eso el entrehierro de un motor de imanes se mide en décimas de milímetro, y por eso el imán es grueso: el propio imán es parte del entrehierro magnético (su permeabilidad es casi la del aire), una idea que vuelve más abajo con las inductancias. En un motor real, la dispersión entre imanes vecinos y la saturación de los dientes bajan estas cifras; el modelo es para entender de qué depende, no para diseñar.

### El calor y la desmagnetización

Los imanes de neodimio pierden inducción al calentarse, de forma reversible hasta cierto punto, y su coercitividad intrínseca cae mucho más deprisa. Con los coeficientes de la hoja del N48 (`α(Br)` = −0,12 %/°C y `α(HcJ)` = −0,62 %/°C, medidos entre 20 y 80 °C) y su `HcJ` mínima de 875 kA/m:

```python
def a_temperatura(valor_20, alfa_pct, t):
    return valor_20 * (1 + alfa_pct / 100 * (t - 20))

print(round(a_temperatura(BR, -0.12, 100), 3), "T a 100 °C")  # => 1.266 T a 100 °C
print(round(a_temperatura(875e3, -0.62, 100) / 1e3), "kA/m de HcJ a 100 °C")  # => 441 kA/m de HcJ a 100 °C
```

A 100 °C (extrapolando el coeficiente fuera de su rango de medida, así que es una estimación), el imán da un 10 % menos de flujo, y el campo inverso que lo destruye se ha reducido a la mitad. ¿Quién aplica un campo inverso al imán? El propio estátor: una corriente que crea fuerza magnetomotriz contra el imán, como la del debilitamiento de campo de más abajo o la de un cortocircuito en los bornes del motor girando. Un motor que funciona bien en frío puede desmagnetizarse en caliente con la misma corriente, y entonces su par cae para siempre. Por eso hay grados con más coercitividad (las letras H, SH, UH, EH de los grados de neodimio, que añaden disprosio o terbio, más caros) y por eso los controladores limitan la corriente en función de la temperatura del motor.

Las **ferritas**, mucho más baratas, tienen una `Br` de unas cuatro décimas de tesla y pierden inducción todavía más deprisa con la temperatura (−0,20 %/°C en la nota técnica TN 0303 de Arnold), pero su coercitividad sube con ella: se desmagnetizan en frío, no en caliente. Son los imanes de los motores de escobillas baratos, como el RS-385 del capítulo 20.

## SPM e IPM: dónde se pone el imán

Hay dos formas de poner los imanes en el rotor, y cambian la máquina más de lo que parece:

- **Imanes superficiales** (SPM, *surface permanent magnet*): pegados (y a veces zunchados con una funda de fibra) en la superficie del rotor. Es la construcción de casi todos los motores pequeños, de los gimbal y de los **outrunner** de dron, en los que el rotor es una campana exterior con los imanes por dentro.
- **Imanes interiores** (IPM, *interior permanent magnet*): metidos en ranuras dentro del hierro del rotor, a menudo en forma de V. Los imanes quedan sujetos mecánicamente (aguantan más velocidad) y protegidos del campo del estátor. Es la construcción de los motores de tracción de los coches eléctricos.

![Dos cortes de rotores de cuatro polos, uno al lado del otro, dentro de un estátor representado como un anillo. A la izquierda, el rotor de imanes superficiales: cuatro arcos de imán, alternando norte y sur, pegados en la superficie de un núcleo de hierro; el eje d apunta al centro de un imán y el eje q, 45 grados mecánicos más allá, entre dos imanes. A la derecha, el rotor de imanes interiores: cuatro pares de imanes en V enterrados en el hierro, con puentes de hierro entre ellos; el eje d atraviesa los imanes y el eje q pasa por el hierro entre dos polos.](figures/18-pm-rotors.svg "Imanes superficiales (izquierda) e interiores (derecha): en el segundo, el eje q pasa por hierro y Lq es mayor que Ld")

La diferencia magnética está en las inductancias. Como el imán tiene una permeabilidad casi como la del aire, para el campo del estátor un imán es entrehierro. En el SPM, el entrehierro magnético es el mismo en todas direcciones (el entrehierro físico más el imán), y la inductancia del eje d (alineado con el imán) es igual a la del eje q (entre imanes): `Ld = Lq`. En el IPM, el campo del eje d tiene que atravesar los imanes, pero el del eje q pasa por el hierro entre ellos: `Lq > Ld`. Esa diferencia es una **saliencia**, como la del alternador de polos salientes del capítulo 17, y da un par de reluctancia que se suma al del imán:

```text
T = 1,5 · p · (λm · iq + (Ld − Lq) · id · iq)
```

`λm` es el flujo concatenado por los imanes (el de pico de una fase), `p` los pares de polos, e `id` e `iq` las componentes de la corriente en los ejes del rotor, la descomposición que el capítulo 23 deducirá con las transformadas de Clarke y Park. Aquí basta con la idea: `iq` es la corriente que crea campo a 90° eléctricos del imán y da par con él; `id` es la que crea campo alineado con el imán, a favor o en contra. En un SPM, `id` no da par; en un IPM con `Ld < Lq`, una `id` negativa suma par de reluctancia. Por eso los coches usan IPM: el mismo motor da más par por amperio y, como se verá, alcanza más velocidad.

## El PMSM de referencia

El motor que usarán los capítulos de control vectorial es un **motor de gimbal tipo 2804**, de 12 V, con los valores típicos que fija el libro (no es el catálogo de un fabricante concreto): 7 pares de polos, en estrella, resistencia de fase `Rs` = 5,0 Ω, `Ld = Lq` = 1,5 mH (imanes superficiales), flujo de los imanes `λm` = 0,0045 V·s de pico por fase, inercia de 3·10⁻⁶ kg·m² con el disco del encoder y fricción viscosa de 1·10⁻⁵ N·m·s. Los motores de gimbal tienen mucho hilo fino en sus bobinas, para dar par a muy baja velocidad con poca corriente: están hechos para sujetar una cámara, no para girar deprisa.

```python
P_PARES, RS, LS, LAM = 7, 5.0, 1.5e-3, 0.0045
KT = 1.5 * P_PARES * LAM                 # N·m por amperio de iq (de pico)
KE_FASE = P_PARES * LAM                  # V de pico por fase por rad/s mecánico
KE_LINEA = math.sqrt(3) * KE_FASE
KV = 60 / (2 * math.pi * KE_LINEA)       # la Kv de aeromodelismo equivalente
print(round(KT, 5), round(KE_FASE, 4), round(KE_LINEA, 4), round(KV))  # => 0.04725 0.0315 0.0546 175
```

Una Kv de 175 rpm/V frente a los 920 del brushless de dron del capítulo 20: el gimbal da cinco veces más tensión, y cinco veces más par por amperio, a la misma velocidad.

### Por qué un BLDC y un PMSM son la misma máquina

La única diferencia entre los dos es la **forma de la fuerza contraelectromotriz** que el imán induce en cada fase al girar, y esa forma la deciden el reparto de las bobinas en las ranuras y la forma de los imanes. Un devanado repartido en muchas ranuras y unos imanes con los bordes perfilados dan una tensión senoidal: un PMSM, pensado para corrientes senoidales y control vectorial. Bobinas concentradas e imanes que cubren casi todo el polo dan una tensión **trapezoidal**, con una meseta de 120° eléctricos: un BLDC, pensado para los seis pasos, en los que cada fase conduce una corriente constante durante 120°.

En cada caso, el par es la potencia eléctrica que la fuerza contraelectromotriz absorbe dividida por la velocidad: `T = (ea·ia + eb·ib + ec·ic)/ω`. Si la tensión es trapezoidal y la corriente en bloques coincide con su meseta, el producto es constante. Si la tensión es senoidal y la corriente también (control vectorial), el producto de tres senos desfasados 120° también es constante. ¿Y si se conmuta en seis pasos un motor de fuerza contraelectromotriz senoidal, que es lo que hace un ESC barato con casi cualquier motor?

```python
def par_seis_pasos(theta):
    """Par (en unidades de fcem de pico por corriente) con fcem senoidal y corriente en bloques de 120°."""
    par = 0.0
    for k in range(3):
        a = math.degrees(theta - 2 * math.pi * k / 3) % 360
        i = 1 if 30 <= a < 150 else (-1 if 210 <= a < 330 else 0)
        par += math.sin(theta - 2 * math.pi * k / 3) * i
    return par

N = 3600
pares = [par_seis_pasos(2 * math.pi * (k + 0.5) / N) for k in range(N)]
medio = sum(pares) / N
print(round(min(pares), 3), round(max(pares), 3), round(medio, 3))  # => 1.501 1.732 1.654
print(round((max(pares) - min(pares)) / medio * 100, 1), "% de rizado")  # => 14.0 % de rizado
```

El par oscila entre `1,5` y `√3` veces la fuerza contraelectromotriz de pico por la corriente: un **rizado del 14 %** seis veces por ciclo eléctrico. Con 7 pares de polos, son 42 golpes de par por vuelta, que en un gimbal se ven en el vídeo y en un ventilador se oyen. Además, por el mismo valor eficaz de corriente (que es lo que calienta), da menos par que la corriente senoidal:

```python
i_eficaz_bloques = math.sqrt(2 / 3)       # corriente de 1 A durante 240° de cada 360°
i_eficaz_seno = 1 / math.sqrt(2)          # seno de 1 A de pico
par_seno = 1.5                            # 1,5 · fcem de pico · corriente de pico
print(round((medio / i_eficaz_bloques) / (par_seno / i_eficaz_seno), 3))  # => 0.955
```

Un 4,5 % menos de par por amperio eficaz, o, lo que es lo mismo, un 9 % más de pérdidas en el cobre para el mismo par. Es el motivo por el que los controladores de un coche, de un servo o de un gimbal usan control vectorial con corrientes senoidales, y los ESC baratos de dron (en los que el rizado de par no importa y el microcontrolador es pequeño) siguen con los seis pasos.

![Formas de onda a lo largo de un ciclo eléctrico de 360 grados, en dos gráficas una encima de otra. Arriba, la fuerza contraelectromotriz senoidal de la fase A y, superpuesta, la corriente de la fase A en la conmutación de seis pasos: un bloque positivo de 30 a 150 grados, cero hasta 210, un bloque negativo de 210 a 330 y cero hasta 360. Abajo, el par resultante: con fem senoidal y corriente en bloques, el par es una serie de arcos que oscilan entre 1,5 y 1,73, seis por ciclo, con un valor medio de 1,65; con fem senoidal y corriente senoidal, una línea recta en 1,5; con fem trapezoidal y corriente en bloques, una recta en 2.](figures/18-six-step-torque.svg "Par de seis pasos con fem senoidal: seis arcos por ciclo eléctrico, un 14 % de rizado")

### El ángulo eléctrico en el firmware

Para el control vectorial, el firmware necesita el **ángulo eléctrico** del rotor, que es `p` veces el mecánico. El proyecto final (capítulo 28) lo lee de un sensor magnético AS5600 de 12 bits, que da el ángulo mecánico como un número de 0 a 4095. Multiplicarlo por 7 y quedarse con el resto de dividir por 4096 da el ángulo eléctrico en las mismas unidades; como 4096 es potencia de 2, el resto es una máscara, y como `4095 · 7 = 28.665` cabe en 16 bits, no hay desbordamiento:

```c
#include <stdint.h>
#include <stdio.h>

#define PARES 7u

// Ángulo eléctrico (0-4095) a partir del mecánico del sensor (0-4095) y del desfase medido al
// alinear el rotor con la fase A (también en unidades eléctricas).
static uint16_t angulo_electrico(uint16_t mecanico, uint16_t desfase) {
    return (uint16_t)(mecanico * PARES - desfase) & 0x0FFFu;
}

int main(void) {
    printf("%u %u %u\n", angulo_electrico(0, 0), angulo_electrico(585, 0), angulo_electrico(586, 0));  // => 0 4095 6
    printf("%u\n", angulo_electrico(4095, 0));  // => 4089
    printf("%u\n", angulo_electrico(100, 1000));  // => 3796
    unsigned vueltas = 0;
    for (uint16_t m = 1; m < 4096; m++) {
        if (angulo_electrico(m, 0) < angulo_electrico(m - 1, 0)) vueltas++;
    }
    printf("vueltas electricas por vuelta mecanica: %u\n", vueltas);  // => vueltas electricas por vuelta mecanica: 6
    return 0;
}
```

En la cuenta 585 el ángulo eléctrico está a punto de completar la primera vuelta (4095) y en la 586 ya ha empezado la segunda; la última cuenta, 4095, cae 7 unidades antes del final de la séptima, que se cierra al volver a 0. Por eso el bucle cuenta 6 saltos dentro de la vuelta mecánica más el del paso de 4095 a 0. El tercer ejemplo es la resta del desfase, que da un número negativo antes de la máscara (`700 − 1000`) y que la aritmética en complemento a dos de C, convertida a 16 bits sin signo y enmascarada, deja en su sitio. Es la clase de línea que conviene probar así cuando un asistente la propone: un error en la máscara o en el tipo hace que el motor funcione en una zona del giro y vibre en otra.

## Ranuras, polos y par de retención

Un motor de dron o de gimbal no tiene un devanado repartido como el de un motor de inducción: lleva **bobinas concentradas**, una alrededor de cada diente del estátor. La referencia «12N14P» del motor de gimbal típico son 12 dientes (ranuras) y 14 polos, 7 pares; el T-Motor MN2212 del capítulo 20 es «9N12P». ¿Por qué combinaciones tan raras, con casi tantos dientes como polos?

Cada bobina ve pasar los polos con un desfase eléctrico respecto a su vecina de `p·360°/Ns`. En un 12N14P son 210°: las bobinas de dientes contiguos están casi en oposición, y conectando una al derecho y la siguiente al revés se suman casi en fase. Lo que se pierde en esa suma lo mide el **factor de devanado**: el módulo de la suma de las tensiones de las bobinas de una fase, dividido por lo que darían si estuvieran todas en fase. Se puede calcular con la «estrella de ranuras», asignando a cada fase las bobinas cuyo fasor cae en su sector de 60° (al derecho o, si cae en el opuesto, al revés):

```python
import cmath

def factor_devanado(ranuras, pares):
    alfa = pares * 2 * math.pi / ranuras            # desfase eléctrico entre dientes contiguos
    k_paso = abs(math.sin(alfa / 2))                # la bobina abarca un diente: paso acortado
    suma, n = 0, 0
    for k in range(ranuras):
        angulo = math.degrees(k * alfa) % 360
        angulo = (angulo + 180) % 360 - 180         # entre -180 y 180
        if -30 <= angulo + 1e-9 < 30:
            suma, n = suma + cmath.exp(1j * k * alfa), n + 1
        elif angulo + 1e-9 >= 150 or angulo + 1e-9 < -150:
            suma, n = suma - cmath.exp(1j * k * alfa), n + 1
    return n, round(k_paso * abs(suma) / n, 3)

for ranuras, pares in ((12, 7), (9, 6), (9, 4), (12, 5)):
    print(f"{ranuras}N{2 * pares}P", factor_devanado(ranuras, pares), math.lcm(ranuras, 2 * pares))
```

```text
12N14P (4, 0.933) 84
9N12P (3, 0.866) 36
9N8P (3, 0.945) 72
12N10P (4, 0.933) 60
```

Cada fase de un 12N14P tiene 4 bobinas y aprovecha el 93,3 % de la tensión que darían sus espiras perfectamente alineadas; un 9N12P, el 86,6 %. Son factores comparables al de un devanado repartido de un motor de inducción, con bobinas que se fabrican con una máquina que enrolla cada diente: baratas, compactas y con las cabezas de bobina cortas (menos cobre que no da par).

La tercera columna explica la elección de estas combinaciones. Un rotor de imanes sobre un estátor dentado tiene posiciones preferidas: los imanes «buscan» los dientes, porque la reluctancia es menor ahí. Es el **par de retención** (*cogging*), el que notas al girar a mano un motor brushless desconectado: unos escalones suaves. El número de esos escalones por vuelta es el mínimo común múltiplo de ranuras y polos, y cuanto mayor es, más pequeño es cada uno, porque las atracciones de los distintos imanes se compensan entre sí. Un 12N14P tiene 84 posiciones por vuelta y un par de retención casi imperceptible, que es lo que pide un gimbal: moverse suave a dos grados por segundo. Un motor de 12 ranuras y 8 polos, con mínimo común múltiplo 24, tendría un par de retención mucho mayor.

## Cuánto puede girar con 12 V

En régimen permanente, con las corrientes constantes en los ejes del rotor, las tensiones que el inversor tiene que dar en los ejes d y q son (las ecuaciones completas, con las derivadas, están en el capítulo 23):

```text
vd = Rs·id − ωe·Lq·iq
vq = Rs·iq + ωe·(Ld·id + λm)
```

`ωe` es la velocidad eléctrica, `p` veces la mecánica. El módulo de ese vector no puede pasar de lo que da el inversor: con 12 V en el bus y modulación vectorial, `12/√3` = 6,93 V de pico por fase (el capítulo 21 explica de dónde sale el `√3`). Con eso se calcula todo lo que importa del motor de referencia:

```python
V_MAX = 12 / math.sqrt(3)

def tension(we, i_d, i_q):
    vd = RS * i_d - we * LS * i_q
    vq = RS * i_q + we * (LS * i_d + LAM)
    return math.hypot(vd, vq)

def velocidad_max(i_d, i_q):
    """rpm a las que el inversor se queda sin tensión con esas corrientes (búsqueda binaria)."""
    lo, hi = 0.0, 1e5
    for _ in range(80):
        we = (lo + hi) / 2
        lo, hi = (we, hi) if tension(we, i_d, i_q) <= V_MAX else (lo, we)
    return round(lo / P_PARES * 60 / (2 * math.pi))

print(velocidad_max(0, 0), velocidad_max(0, 1.0))  # => 2100 576
print(round(V_MAX / RS, 3), "A y", round(KT * V_MAX / RS, 4), "N·m con el rotor parado")  # => 1.386 A y 0.0655 N·m con el rotor parado
```

En vacío llega a 2100 rpm, cuando su fuerza contraelectromotriz iguala la tensión del inversor. Con 1 A de `iq` (47 mN·m) solo llega a 576 rpm: la resistencia se come 5 V de los 6,93. Y con el rotor parado, toda la tensión cae en la resistencia y la corriente no puede pasar de 1,39 A. En un motor de gimbal manda la resistencia; en uno de dron, con 71 mΩ por fase (capítulo 20), mandan la fuerza contraelectromotriz y la inductancia.

### Debilitar el campo

Cuando el motor se queda sin tensión, todavía queda un truco: una `id` negativa crea un flujo contra el del imán, el término `Ld·id + λm` baja y la fuerza contraelectromotriz efectiva también. Es el **debilitamiento de campo** (*field weakening*), el equivalente en un motor de imanes a bajar la excitación de un motor de continua (capítulo 12). Pero el imán no se puede apagar: se le resta flujo gastando corriente que no da par (en un SPM), que calienta, y que, en caliente, empuja el imán hacia el codo de su curva.

¿Cuánto da en el motor de referencia?

```python
print(velocidad_max(-1.0, 0), round(LAM / LS, 1), "A de corriente característica")  # => 2181 3.0 A de corriente característica
```

Un amperio entero de `id`, sin par, sube la velocidad en vacío de 2100 a 2181 rpm: un 4 %. Hay un punto mejor, porque cada amperio de `id` resta flujo pero también gasta tensión en la resistencia:

```python
mejor = max((velocidad_max(-k / 100, 0), k / 100) for k in range(0, 101, 5))
print(mejor)  # => (2368, 0.65)
```

Con 0,65 A de `id` llega a 2368 rpm, un 13 % más, gastando más de la mitad de la corriente que aguanta el motor sin dar par. Dos razones lo limitan tanto. La **corriente característica** `λm/Ld`, la que anularía el flujo del imán, es de 3 A, el triple de la que aguanta el motor, así que solo se puede restar una parte del flujo. Y la resistencia de 5 Ω se come la tensión que el debilitamiento libera. El debilitamiento de campo es útil en máquinas de resistencia pequeña con `Ld·Imax` del orden de `λm`, como los IPM de tracción, que así mantienen la potencia hasta dos o tres veces su velocidad base. En un motor de gimbal da poco y calienta, y es bueno saberlo antes de que un firmware intente apoyarse en él.

![Gráfica del par máximo del PMSM de referencia frente a la velocidad, con 12 V en el bus y un límite de corriente de 1 A. Sin debilitamiento de campo, el par es de 47 mN·m hasta unas 576 rpm y después cae hasta cero a 2100 rpm. Con debilitamiento de campo, la curva coincide hasta unas 800 rpm, queda algo por encima a partir de ahí y llega a cero hacia 2370 rpm.](figures/18-torque-speed.svg "Par máximo frente a velocidad del motor de referencia a 12 V: el debilitamiento de campo añade poco")

## Generar con imanes

Una máquina de imanes que gira movida desde fuera es un **generador síncrono de imanes permanentes** (PMSG), y es la base de muchos aerogeneradores de accionamiento directo, sin multiplicadora: un rotor enorme, de muchos polos, que gira a la velocidad del rotor eólico, a unas pocas vueltas por minuto. Su problema es el que la práctica del capítulo 17 ya enseñó: la tensión y la frecuencia dependen de la velocidad del viento, y no hay excitación para ajustarlas. Por eso un PMSG nunca se conecta directamente a la red. Su salida se rectifica (con diodos, como en el capítulo 20, o con un inversor que funciona al revés, que además controla el par) y otro inversor la devuelve a la red a 50 Hz, con la reactiva que pida el operador. Toda la potencia pasa por los convertidores.

El otro cuidado es el que pide un motor de imanes girando sin control: su tensión está ahí aunque el inversor esté apagado. Un patinete empujado cuesta abajo con el controlador apagado sigue generando, y si la velocidad es alta, la tensión rectificada por los diodos del propio inversor puede pasar de la de la batería. Un coche eléctrico remolcado deprisa con las ruedas motrices en el suelo, igual: es una de las razones por las que se recomienda remolcarlos con esas ruedas levantadas.

## En la mesa

Vas a medir los tres parámetros eléctricos de un motor de gimbal 2804 y a compararlos con los del motor de referencia. Necesitas el motor, el multímetro, el generador de funciones, una resistencia de 10 Ω ±1 % de ¼ W como shunt y el osciloscopio de dos canales. No hace falta fuente de alimentación: nada pasa de los 10 V de pico del generador.

**Resistencia.** Mide entre cada par de cables. En estrella, cada medida es la suma de dos fases: esperas 10 Ω entre cualquier par (dos veces los 5 Ω del modelo). Resta antes la resistencia de las puntas del multímetro (júntalas y anota lo que marca).

**Inductancia.** Pon el shunt en serie con dos de las fases y alimenta el conjunto con el generador: senoidal de 1 kHz y unos 5 V de pico. El canal 1 mide la tensión total, el canal 2 la del shunt (la corriente). Con el modelo:

```python
f, r_shunt = 1000.0, 10.0
r_dos, l_dos = 2 * RS, 2 * LS                  # dos fases en serie
z_motor = complex(r_dos, 2 * math.pi * f * l_dos)
z_total = z_motor + r_shunt
v_pico = 5.0
i_pico = v_pico / abs(z_total)
print(round(abs(z_motor), 1), "ohmios del motor;", round(i_pico * 1000), "mA de pico")  # => 21.3 ohmios del motor; 182 mA de pico
print(round(i_pico * r_shunt, 2), "V de pico en el shunt")  # => 1.82 V de pico en el shunt
print(round(math.degrees(cmath.phase(z_total)), 1), "grados de retraso de la corriente")  # => 43.3 grados de retraso de la corriente
```

De la medida, calcula `|Z_total| = V_total / I` y el desfase, y despeja la inductancia de las dos fases. Si el valor cambia al girar el rotor a mano entre medidas, el motor tiene saliencia (es un IPM); en un 2804 de imanes superficiales, apenas debería moverse.

**Constante de la fuerza contraelectromotriz.** Desconecta el generador y deja el canal 1 entre dos fases, con el disparo en modo único. Haz girar el rotor con un golpe de la mano y captura unos ciclos. La amplitud y la frecuencia dependen de lo fuerte que lo hayas girado, pero su cociente no:

```python
print(round(math.sqrt(3) * 2 * math.pi * LAM, 4), "V de pico entre fases por hercio eléctrico")  # => 0.049 V de pico entre fases por hercio eléctrico
print(round(1 / 0.049 / P_PARES * 60), "rpm por cada voltio de pico entre fases")  # => 175 rpm por cada voltio de pico entre fases
```

Si mides 3,0 V de pico en un ciclo de 16 ms (62,5 Hz eléctricos), el cociente es 0,048 V/Hz: el motor coincide con el modelo. Con la medida de 0,049 V/Hz se despeja `λm`, y con él la constante de par. Es la forma de comprobar los datos de un motor sin hoja de datos, la situación normal con los motores de gimbal.

## Avería

Montas el motor de gimbal en el gimbal de tu cámara y el control vectorial lo mueve, pero con un temblor que se repite siete veces por vuelta, y el motor se calienta más de lo que debería. Desmontado, mides la resistencia entre pares de cables: entre A y B, 10,1 Ω; entre B y C, 15,2 Ω; entre A y C, 15,1 Ω. La constante de la fuerza contraelectromotriz entre A y B da 0,049 V/Hz.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

En estrella, cada medida es la suma de dos fases: `RA + RB = 10,1`, `RB + RC = 15,2` y `RA + RC = 15,1`. Resolviendo:

```python
ab, bc, ac = 10.1, 15.2, 15.1
ra = (ab + ac - bc) / 2
rb = (ab + bc - ac) / 2
rc = (bc + ac - ab) / 2
print(round(ra, 2), round(rb, 2), round(rc, 2))  # => 5.0 5.1 10.1
```

La fase C tiene 5 Ω de más: una soldadura fría en su cable, un hilo medio roto en la salida de la bobina o un conector con mal contacto. La fuerza contraelectromotriz medida entre A y B es correcta, porque los imanes y las espiras están bien. Con 5 Ω de más en una sola fase, la misma tensión del inversor da menos corriente en esa fase; las tres corrientes ya no son simétricas, el vector de corriente se deforma una vez por ciclo eléctrico (siete por vuelta) y el par tiembla. El controlador, que intenta mantener el par, sube la corriente y el motor se calienta. La solución es rehacer la soldadura o cambiar el cable; antes, mueve los cables mientras mides para ver si la resistencia baila, que confirma un contacto intermitente.
</details>

## Resumen

- Un imán trabaja en el segundo cuadrante de su ciclo: se describe con `Br`, `HcB`, `HcJ` y una recta de retroceso de permeabilidad cercana a la del aire. Para el estátor, el imán es entrehierro.
- El neodimio pierde un 0,12 % de inducción por grado y su coercitividad intrínseca cae mucho más deprisa: un campo inverso que en frío no hace nada puede desmagnetizarlo en caliente.
- En un SPM, `Ld = Lq` y el par es `1,5·p·λm·iq`. En un IPM, `Lq > Ld` y una `id` negativa añade par de reluctancia.
- BLDC y PMSM son la misma máquina con fuerza contraelectromotriz trapezoidal o senoidal. Conmutar en seis pasos un motor senoidal da un rizado de par del 14 % y un 4,5 % menos de par por amperio eficaz.
- Las combinaciones como 12N14P usan bobinas concentradas con factores de devanado del 87 al 95 %; cuanto mayor es el mínimo común múltiplo de ranuras y polos, menor es el par de retención.
- La velocidad máxima la fija la tensión del inversor contra la fuerza contraelectromotriz y la caída en la resistencia: el motor de referencia llega a 2100 rpm en vacío y a 576 rpm con 1 A a 12 V. El debilitamiento de campo solo sirve si `Ld·Imax` es comparable a `λm` y la resistencia es pequeña.
- Un generador de imanes no puede regular su tensión: siempre necesita un convertidor para conectarse a la red, y genera aunque el inversor esté apagado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un motor de imanes superficiales tiene Ld = Lq aunque los imanes estén en unas zonas del rotor y no en otras?</summary>

Porque los imanes tienen una permeabilidad casi igual a la del aire (1,16 con los datos del N48, frente a miles en el hierro). Para el campo que crean las bobinas del estátor, el imán es entrehierro: da igual que esté magnetizado o no, su efecto sobre la reluctancia es el de un hueco de su espesor. En un rotor de imanes superficiales, todo el contorno está cubierto de imanes del mismo espesor (o casi), así que el entrehierro magnético es el mismo en el eje d (centro de un imán) que en el eje q (entre dos imanes), y las inductancias son iguales. En un IPM, el eje q pasa por hierro entre los imanes enterrados y el eje d tiene que cruzarlos: ahí sí hay saliencia, con `Lq > Ld`.
</details>

<details class="ej" markdown="1">
<summary>2. Con el motor de referencia caliente, los imanes a 80 °C y el cobre a 80 °C, ¿cuánto par da con 1 A de iq y hasta qué velocidad llega con esa corriente a 12 V? El cobre aumenta su resistencia un 0,393 % por grado.</summary>

El imán pierde un 0,12 %/°C de flujo y el cobre gana un 0,393 %/°C de resistencia, los dos desde 20 °C:

```python
lam_c = LAM * (1 - 0.0012 * 60)
rs_c = RS * (1 + 0.00393 * 60)
print(round(1.5 * P_PARES * lam_c * 1.0 * 1000, 1), "mN·m")  # => 43.8 mN·m

def velocidad_caliente(i_q):
    lo, hi = 0.0, 1e5
    for _ in range(80):
        we = (lo + hi) / 2
        v = math.hypot(-we * LS * i_q, rs_c * i_q + we * lam_c)
        lo, hi = (we, hi) if v <= V_MAX else (lo, we)
    return round(lo / P_PARES * 60 / (2 * math.pi))

print(velocidad_caliente(1.0), "rpm")  # => 243 rpm
```

El par baja un 7 % (de 47,3 a 43,8 mN·m) y la velocidad con esa corriente, de 576 a 243 rpm: la resistencia ha subido a 6,18 Ω y se come 6,18 de los 6,93 V. En un motor de alta resistencia como este, el calor del cobre pesa mucho más que el de los imanes. Un control que no lo tenga en cuenta verá que el motor «se vuelve perezoso» tras un rato trabajando.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA genera el firmware del control vectorial del gimbal y, para que el motor de referencia gire a 4000 rpm con 12 V, añade debilitamiento de campo con una id de hasta −1,5 A. ¿Qué le dices?</summary>

Que no va a llegar. La velocidad en vacío con `id` = −1,5 A, sin ninguna corriente de par:

```python
print(velocidad_max(-1.5, 0), round(RS * 1.5, 1), "V solo en la resistencia")  # => 0 7.5 V solo en la resistencia
```

Cero: con 1,5 A, la caída en la resistencia (7,5 V) supera por sí sola los 6,93 V que da el inversor, así que esa corriente no se puede conseguir ni con el rotor parado. El regulador de `id` se satura, la modulación se va a sus límites y el control se vuelve impredecible. Y aunque se eligiera la mejor `id` (0,65 A, calculada más arriba), el motor no pasaría de 2368 rpm en vacío. Además, 1,5 A pasan del límite de corriente del motor y empujan los imanes, que en un gimbal cerrado se calientan, hacia la desmagnetización. Para 4000 rpm hace falta otro motor (menos espiras, una Kv mayor) o más tensión: con el mismo motor, unos 23 V solo para la fuerza contraelectromotriz en vacío, el doble de la alimentación. El debilitamiento de campo es una herramienta para motores de baja resistencia con mucha inductancia, como los IPM de tracción; en un motor de gimbal solo calienta.
</details>
