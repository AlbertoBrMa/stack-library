# Función de transferencia, polos y ceros

En el capítulo 7 resolviste la escalera RC y el arranque del motor transformando, despejando y partiendo en fracciones. Cada vez apareció lo mismo: un cociente de dos polinomios en s que dependía solo del circuito, multiplicado por la transformada de lo que se le aplicaba (1/s para un escalón). Ese cociente tiene nombre, **función de transferencia**, y es la descripción más compacta que existe de un sistema lineal: con ella se calcula la respuesta a cualquier entrada, se lee la respuesta en frecuencia y se predice si un lazo de control será estable sin simular nada.

En este capítulo aprenderás a sacar la función de transferencia de un circuito sin escribir ecuaciones diferenciales, a encontrar sus **polos** y sus **ceros** (con un buscador de raíces escrito a la vista), a leer en la posición de cada polo cómo se moverá el sistema, y a conectar bloques en serie, en paralelo y en realimentación. Los ejemplos son los tres sistemas de referencia de esta parte: la escalera RC del capítulo 7, el filtro Sallen-Key del capítulo 22 de *Electrónica analógica* y el motor de referencia.

## Salida entre entrada, con todo a cero

Con todas las condiciones iniciales a cero (condensadores descargados, bobinas sin corriente, motor parado), la transformada de la salida de un sistema lineal e invariante es siempre la de la entrada multiplicada por una misma función:

```text
Y(s) = H(s) · X(s)        H(s) = Y(s) / X(s)
```

H(s) es la **función de transferencia**. No depende de la entrada: es una propiedad del sistema, igual que la respuesta al impulso del capítulo 3. De hecho, son lo mismo visto desde dos lados: si la entrada es un impulso, X(s) = 1 y Y(s) = H(s), así que **H(s) es la transformada de Laplace de la respuesta al impulso**. Y lo que en el tiempo era una convolución (la salida es la entrada convolucionada con la respuesta al impulso, capítulo 3), en Laplace es un producto. Es la misma propiedad que convertía la convolución en producto en Fourier (capítulo 5), y por la misma razón: las exponenciales e^(st) son las señales que un sistema lineal e invariante solo escala, sin deformarlas. H(s) es ese factor de escala para cada s.

Para los circuitos de componentes concentrados (resistencias, condensadores, bobinas, operacionales ideales) y para los sistemas mecánicos que se modelan igual, H(s) es siempre un **cociente de polinomios** con coeficientes reales:

```text
         b_m·s^m + … + b_1·s + b_0
H(s) = ─────────────────────────────
         a_n·s^n + … + a_1·s + a_0
```

El grado del denominador, n, es el **orden** del sistema: el número de elementos que guardan energía de forma independiente (la escalera RC tiene dos condensadores y es de orden 2; el motor, una bobina y una inercia, también). Un sistema físico tiene m ≤ n: la salida no puede reaccionar más que la entrada a frecuencias infinitas, y por eso H(s) no crece cuando s crece. Se dice que es **propio**.

La condición «todo a cero» no es una limitación: por linealidad, la respuesta real es la suma de la respuesta a la entrada con todo a cero (la que da H) y la respuesta libre del estado inicial, que tiene los mismos polos. La primera es la que interesa para diseñar.

## Del circuito a H(s), sin ecuaciones diferenciales

El atajo del capítulo 7 (cada componente, su impedancia en s) da H(s) directamente. Para la escalera RC, la salida es un divisor entre R2 y C2, que a su vez cuelga del nudo v1; con análisis nodal en v1 y en v2 sale, como allí:

```text
         1
H(s) = ──────────────────────────────────────
       R1C1R2C2·s² + (R1C1 + R2C2 + R1C2)·s + 1
```

El Sallen-Key paso bajo de ganancia 1 del capítulo 22 de *Electrónica analógica* se trata igual: el operacional es un seguidor ideal (salida igual a la entrada no inversora), y el análisis nodal en los nudos x y p da:

```text
                    1
H(s) = ───────────────────────────────
       R1R2C1C2·s² + C2·(R1 + R2)·s + 1
```

Aquel capítulo escribía el mismo denominador como s² + s·ω0/Q + ω0², con ω0 = 1/√(R1R2C1C2) y Q = √(R1R2C1C2)/(C2·(R1 + R2)); es la misma función dividida por R1R2C1C2. En Python, un polinomio es una lista de coeficientes de mayor a menor grado, y H(s) un par de listas que se evalúan con la regla de Horner del capítulo 7:

```python
import cmath
import math

def evalua(coef, s):
    """Polinomio con coeficientes de mayor a menor grado, por Horner."""
    acc = 0
    for a in coef:
        acc = acc * s + a
    return acc

def transferencia(num, den):
    return lambda s: evalua(num, s) / evalua(den, s)

R1, R2, C1, C2 = 7.5e3, 15e3, 22e-9, 10e-9          # el Sallen-Key de 1 kHz
den_sk = [R1 * R2 * C1 * C2, C2 * (R1 + R2), 1.0]
H_sk = transferencia([1.0], den_sk)
w0 = 1 / math.sqrt(den_sk[0])
print(round(w0 / (2 * math.pi), 1), round(math.sqrt(den_sk[0]) / den_sk[1], 4))  # => 1011.7 0.6992
print(round(abs(H_sk(0)), 3), round(abs(H_sk(1j * w0)), 4))  # => 1.0 0.6992
```

En continua (s = 0), H vale 1: el seguidor pasa la continua tal cual. En s = jω0, el módulo vale Q: a la frecuencia natural, la ganancia de un segundo orden es su factor de calidad. Evaluar H(s) en el eje imaginario es lo que el capítulo 10 hará de forma sistemática para dibujar el Bode.

## Polos y ceros

Un polinomio queda determinado, salvo un factor constante, por sus raíces. Así que H(s) se puede escribir factorizada:

```text
              (s − z1)(s − z2)…(s − zm)
H(s) = k · ─────────────────────────────
              (s − p1)(s − p2)…(s − pn)
```

Las raíces del numerador, zi, son los **ceros**: los valores de s en que H se anula. Las del denominador, pi, son los **polos**: donde H se hace infinita. Con los polos, los ceros y la constante k, la función queda entera, y por eso se dibujan en el **plano s**: cada polo es una cruz y cada cero un círculo, en la posición de su parte real (horizontal) y su parte imaginaria (vertical). Como los coeficientes son reales, los polos y ceros complejos van siempre en parejas conjugadas, simétricas respecto al eje real.

Para un polinomio de segundo grado basta la fórmula de toda la vida. Para uno mayor hace falta un algoritmo. El de **Durand-Kerner** es corto y se entiende: si z1, …, zn fuesen las raíces exactas, el polinomio (dividido por su primer coeficiente) sería (s − z1)…(s − zn). Se parte de n números complejos cualesquiera y se corrige cada uno con un paso de Newton en el que la derivada se aproxima por el producto de las distancias a los demás:

```python
def raices(coef, iteraciones=200):
    """Raíces de un polinomio por Durand-Kerner (todas a la vez, complejas)."""
    c = [a / coef[0] for a in coef]                  # mónico: primer coeficiente 1
    n = len(c) - 1
    z = [(0.4 + 0.9j) ** k for k in range(n)]        # puntos de partida distintos, no simétricos
    for _ in range(iteraciones):
        nuevas = []
        for i, zi in enumerate(z):
            producto = 1
            for j, zj in enumerate(z):
                if j != i:
                    producto *= zi - zj
            nuevas.append(zi - evalua(c, zi) / producto)
        z = nuevas
    return sorted(z, key=lambda r: (round(r.real, 6), round(r.imag, 6)))

def redondea(z, cifras=1):
    return complex(round(z.real, cifras), round(z.imag, cifras))

print([redondea(r) for r in raices([1, 6, 11, 6])])  # => [(-3+0j), (-2+0j), (-1+0j)]
print([redondea(p) for p in raices(den_sk)])  # => [(-4545.5-4443.3j), (-4545.5+4443.3j)]
```

La primera línea comprueba el algoritmo con un polinomio de raíces conocidas, (s + 1)(s + 2)(s + 3). La segunda da los polos del Sallen-Key: una pareja compleja en **−4545 ± 4443j** rad/s. Su distancia al origen es ω0 (6356 rad/s, los 1012 Hz de siempre) y el ángulo que forman con el eje real negativo dice el amortiguamiento, como verás en la sección siguiente.

!!! nota "Por qué no numpy.roots"
    `numpy.roots` hace lo mismo con un método más robusto (los valores propios de la matriz compañera) y es lo que usarías en un proyecto. Aquí se escribe a mano para ver que no hay magia: encontrar raíces es iterar hasta que el polinomio se anula. Durand-Kerner converge bien con raíces distintas; con raíces múltiples converge despacio, y con polinomios de grado alto y coeficientes muy dispares puede perder precisión. Para los grados de este libro (hasta 4 o 5) va sobrado.

## Lo que dice la posición de un polo

Las fracciones simples del capítulo 7 dicen que la respuesta de un sistema es una suma de términos r·e^(pt), uno por polo. Cada polo es un **modo** del sistema, una manera de moverse que tiene por sí mismo, y su posición en el plano s dice cómo es ese movimiento:

- **Parte real negativa**: el modo decae. Cuanto más a la izquierda, más deprisa: un polo en −σ se apaga con constante de tiempo 1/σ.
- **Parte real positiva**: el modo crece sin límite. Un solo polo en el semiplano derecho hace el sistema **inestable**, da igual cuántos otros tenga a la izquierda.
- **Parte imaginaria distinta de cero** (una pareja conjugada): el modo oscila a ωd = |parte imaginaria| rad/s, con una envolvente que decae o crece según la parte real.
- **Sobre el eje imaginario**: oscila sin apagarse ni crecer (un LC ideal). En el origen, el modo es una constante: un integrador.

![Arriba, el plano s con el eje real en horizontal, de −5 a 2, y el imaginario en vertical, de −6 a 6, con cinco polos o parejas de polos marcados con cruces y una letra: A, un polo real en −0,5; B, un polo real en −3; C, una pareja en −1 ± 4j; D, una pareja sobre el eje imaginario en ±5j; y E, un polo real en +0,4, en el semiplano derecho, sombreado como inestable. Debajo, cinco gráficas pequeñas con la respuesta al impulso de cada uno durante 6 s: A decae despacio; B decae deprisa; C oscila dentro de una envolvente que se apaga; D oscila con amplitud constante; E crece sin límite.](figures/08-pole-modes.svg "La posición de un polo dice cómo se mueve su modo: a la izquierda decae, arriba oscila, a la derecha crece")

Para una pareja compleja p = −σ ± jωd hay una segunda lectura, en coordenadas polares, que es la que se usa en control. La distancia al origen es la **frecuencia natural** ωn = √(σ² + ωd²), y el coseno del ángulo con el eje real negativo es el **factor de amortiguamiento** ζ = σ/ωn. Con ellos, el denominador de segundo orden se escribe s² + 2ζωn·s + ωn², que es el de *Circuitos* (capítulo 16) y el de *Analógica* (capítulo 18), con Q = 1/(2ζ). Los polos del Sallen-Key:

```python
p = raices(den_sk)[1]
wn = abs(p)
zeta = -p.real / wn
print(round(wn), round(zeta, 4), round(1 / (2 * zeta), 4))  # => 6356 0.7151 0.6992
print(round(math.degrees(math.acos(zeta)), 1))  # => 44.3
```

ζ = 0,715, a 44,3° del eje real: casi en la diagonal de 45° que corresponde a Butterworth (Q = 0,707). En el capítulo 9 verás que esta posición da una sobreoscilación del 4 % ante un escalón; un polo con el mismo ωn más cerca del eje imaginario oscilaría más y uno sobre el eje real no oscilaría.

## El motor como función de transferencia

El motor de referencia tiene dos ecuaciones, eléctrica y mecánica (capítulo 7). Con la fricción seca aparte (es un par constante mientras gire en un sentido, que solo desplaza el punto de trabajo), la función de transferencia de la tensión a la velocidad sale de eliminar la corriente:

```text
         Ω(s)                    k
G(s) = ─────── = ──────────────────────────
         V(s)      (Ls + R)·(Js + B) + k²
```

Dos polos y ningún cero. El denominador es el polinomio característico del capítulo 7, con sus raíces en −72,3 y −1779 rad/s. La ganancia en continua, G(0) = k/(R·B + k²), son los radianes por segundo que gana el motor por cada voltio de más:

```python
R_M, L_M, K, J, B = 4.33, 2.34e-3, 0.0218, 1.6e-6, 1.4e-6
car = [L_M * J, R_M * J + L_M * B, R_M * B + K**2]
G = transferencia([K], car)
print([redondea(p) for p in raices(car)])  # => [(-1779+0j), (-72.3+0j)]
print(round(G(0).real, 2), round(12 * G(0).real, 1))  # => 45.29 543.5
print(round(12 * G(0).real * 60 / (2 * math.pi) / 187.7, 1))  # => 27.7
```

45,3 rad/s por voltio. Con el puente H del capítulo 11 de *Potencia* en signo y magnitud, la tensión media en el motor es d·12 V (d, el ciclo de trabajo de 0 a 1), así que la planta que ve el firmware, del ciclo de trabajo a la velocidad, es 12·G(s): 543,5 rad/s por unidad de ciclo de trabajo, o 27,7 rpm en el eje de salida de la reductora. Sobre esa ganancia hay que restar la fricción seca, que en régimen quita lo mismo a cualquier tensión (unos 23 rad/s: el 521 del capítulo 7 frente a 543,5).

La función de la tensión a la **corriente** sale de la misma eliminación, despejando I en lugar de Ω:

```text
I(s)/V(s) = (Js + B) / ((Ls + R)·(Js + B) + k²)
```

Los mismos polos, y además un **cero** en s = −B/J:

```python
print(round(-B / J, 3))  # => -0.875
I_V = transferencia([J, B], car)
print(round(I_V(0).real * 1000, 2), round(abs(I_V(1j * 1000)) * 1000, 1))  # => 2.91 208.9
```

El cero, en −0,875 rad/s, casi en el origen, hace que la corriente responda a la tensión casi como un derivador a baja frecuencia: un escalón de tensión da un pico de corriente que vuelve a casi cero (2,9 mA por voltio en continua, lo que cuesta vencer la viscosa). Es el pico de arranque del capítulo 7 visto desde la función de transferencia. La lección general: **los polos son del sistema, los ceros dependen de dónde se mire**. La velocidad y la corriente del mismo motor comparten polos, pero no ceros.

## Qué hacen los ceros

Un polo es un modo; un cero no es nada que el sistema haga por sí mismo, sino una forma de combinar los modos. En s = z, la salida a una entrada e^(zt) es exactamente cero: el sistema **bloquea** esa exponencial. El cero del motor, en −0,875 rad/s, dice que a una tensión que decae como e^(−0,875t) le corresponde una corriente que es pura respuesta libre: el par motor gasta exactamente lo que la inercia devuelve.

En la respuesta temporal, el efecto de un cero se ve mejor con un ejemplo. Toma un segundo orden con dos polos reales, en −1 y −5, y añádele un cero, una vez en el semiplano izquierdo y otra en el derecho, con la ganancia en continua igual a 1:

```text
Ha(s) = 5·(1 + s/2) / ((s + 1)(s + 5))       cero en −2
Hb(s) = 5·(1 − s/2) / ((s + 1)(s + 5))       cero en +2
```

Las dos tienen el mismo módulo a cualquier frecuencia (|1 + jω/2| = |1 − jω/2|), pero responden al escalón de forma muy distinta:

```python
def residuos(num, den, polos):
    """Heaviside, como en el capítulo 7: r = N(p)/D′(p)."""
    n = len(den) - 1
    dden = [a * (n - k) for k, a in enumerate(den[:-1])]
    return [evalua(num, p) / evalua(dden, p) for p in polos]

def escalon(num, den_sin_s, t):
    """Respuesta a un escalón unidad: los polos de den_sin_s más el del origen."""
    den = den_sin_s + [0.0]
    polos = [0.0] + raices(den_sin_s)
    return sum(r * cmath.exp(p * t) for r, p in zip(residuos(num, den, polos), polos)).real

den = [1.0, 6.0, 5.0]                                 # (s + 1)(s + 5)
num_a, num_b = [2.5, 5.0], [-2.5, 5.0]
print([round(escalon(num_a, den, t), 3) for t in (0.01, 0.2, 1, 5)])  # => [0.025, 0.35, 0.768, 0.996]
print([round(escalon(num_b, den, t), 3) for t in (0.01, 0.2, 1, 5)])  # => [-0.024, -0.213, 0.316, 0.987]
```

Con el cero en −2, la salida sale disparada (el cero acelera, añade algo de derivada). Con el cero en +2, la salida **empieza yendo al revés**: a los 0,2 s vale −0,21 cuando acabará en +1. Un cero en el semiplano derecho se llama de **fase no mínima**, y el nombre viene de su Bode (capítulo 10): el mismo módulo con más retraso de fase. Aparece en sistemas reales: el boost (el ejercicio 2 del capítulo 18 de *Potencia*: al alargar el ciclo de trabajo, la salida baja antes de subir), un avión que, para subir, primero baja la cola y con ella el centro de gravedad, o el nivel de una caldera de vapor que sube un instante al pedir más vapor. Un controlador no puede ir más deprisa de lo que permite un cero así sin volverse inestable, y no se puede «cancelar» con un polo, porque ese polo estaría en el semiplano derecho.

![Gráfica de la respuesta a un escalón unidad de dos sistemas con polos en −1 y −5, durante 5 s. La curva con el cero en −2 sube deprisa y llega a 1 sin pasarse. La curva con el cero en +2 empieza bajando, hasta unos −0,21 hacia los 0,21 s, cruza el cero hacia los 0,58 s y después sube hasta 1, más tarde que la otra. Una tercera curva discontinua, sin cero, queda entre las dos.](figures/08-zero-step.svg "Un cero en el semiplano derecho hace que la respuesta empiece al revés")

## Cancelar un polo con un cero

Si un cero cae exactamente encima de un polo, los dos factores se tachan y el modo desaparece de la salida. Es una tentación de diseño: ¿no se podría quitar el polo lento del motor poniendo delante un bloque con un cero en −72,3? Funciona a medias, por dos razones:

- **El modo sigue ahí**, solo que la salida no lo ve. Si el polo cancelado es lento, cualquier perturbación que entre por otro sitio (un par de carga que llegue a la inercia sin pasar por el bloque) lo excita y tarda lo que tarde en apagarse. Y si estuviese en el semiplano derecho, el sistema seguiría siendo inestable por dentro mientras la salida parece tranquila, hasta que algo se satura.
- **La cancelación nunca es exacta.** Los componentes tienen tolerancias y el motor cambia con la temperatura. Un cero en −72 y un polo en −75 dejan un modo lento con un residuo pequeño: una cola larga en la respuesta, que el capítulo 9 enseña a reconocer.

Los compensadores del capítulo 19 de *Potencia* colocan ceros cerca de los polos LC del buck justo para eso, y funcionan porque esos polos están en el semiplano izquierdo y la cancelación aproximada solo deja colas cortas. En el capítulo 22 verás que el método IMC de sintonía de un PID se basa en lo mismo, con el mismo cuidado.

## Conectar bloques

Un sistema se suele describir como bloques conectados, cada uno con su función de transferencia. Tres reglas bastan para reducir cualquier diagrama:

- **En serie**, la salida de uno es la entrada del siguiente: las funciones se **multiplican**. Ojo: solo si el segundo no carga al primero. Dos RC sueltos en serie no son el producto de sus funciones (la escalera tiene el 3 en el término central, capítulo 7); dos RC separados por un seguidor sí.
- **En paralelo**, la misma entrada a los dos y las salidas sumadas: se **suman**.
- **En realimentación**, la salida vuelve a la entrada a través de un bloque H y se resta: la función de transferencia en lazo cerrado es **G/(1 + G·H)**. Es la fórmula de Black del capítulo 15 de *Electrónica analógica*, con funciones de s en lugar de números.

![Diagrama de bloques de un lazo de velocidad del motor. La consigna de velocidad entra en un sumador; a él llega, restando, la velocidad medida. La diferencia, el error, pasa por un bloque de ganancia Kp en voltios por rad/s que da la tensión del motor; esta entra en el bloque del motor, G(s) = k/((Ls + R)(Js + B) + k²), cuya salida es la velocidad. Una flecha lleva la velocidad de vuelta al sumador.](figures/08-speed-loop.svg "Un lazo de velocidad proporcional: el error, multiplicado por Kp, es la tensión del motor")

La realimentación es la regla que importa en control, porque **mueve los polos**. Con el motor y un controlador proporcional que aplica una tensión Kp veces el error de velocidad (V = Kp·(ω_ref − ω)), el lazo cerrado es Kp·G/(1 + Kp·G). Si G = k/D(s), queda Kp·k/(D(s) + Kp·k): el denominador nuevo es el polinomio característico con Kp·k sumado al término constante, y sus raíces se desplazan:

```python
for kp in (0.0, 0.05, 0.1, 0.125, 0.2, 0.5):
    den_lc = [car[0], car[1], car[2] + kp * K]
    polos = raices(den_lc)
    ganancia = kp * K / den_lc[2]                     # de la consigna a la velocidad, en continua
    print(kp, [redondea(p, 0) for p in polos], round(ganancia, 3))
```

```text
0.0 [(-1779+0j), (-72+0j)] 0.0
0.05 [(-1587+0j), (-264+0j)] 0.694
0.1 [(-1308+0j), (-544+0j)] 0.819
0.125 [(-947+0j), (-905+0j)] 0.85
0.2 [(-926-660j), (-926+660j)] 0.901
0.5 [(-926-1478j), (-926+1478j)] 0.958
```

![Plano s con el eje real de −2000 a 100 rad/s y el imaginario de −1800 a 1800 rad/s. Las cruces de los polos del motor en lazo abierto están en −1779 y −72 rad/s. Al aumentar Kp, los dos polos se acercan por el eje real (marcados para Kp = 0,05 en −1587 y −264, y para Kp = 0,1 en −1308 y −544), se juntan en −926 con Kp ≈ 0,125 y a partir de ahí suben y bajan en vertical, como pareja compleja con parte real −926: con Kp = 0,2 en −926 ± 660j y con Kp = 0,5 en −926 ± 1478j.](figures/08-closed-loop-poles.svg "Al subir la ganancia del lazo, los polos del motor se juntan y se separan en vertical: el lazo se acelera y empieza a oscilar")

Tres cosas se ven en la tabla. La primera, que **el polo lento se acelera**: de −72 a −544 rad/s con Kp = 0,1, siete veces más rápido; es para lo que sirve realimentar (capítulo 18). La segunda, que la ganancia en continua de la consigna a la velocidad nunca llega a 1: con un controlador solo proporcional queda un **error permanente** (con Kp = 0,1, la velocidad se queda en el 82 % de la consigna), que el término integral del PID elimina (capítulo 20). La tercera, que a partir de Kp ≈ 0,1251 (con 0,125 justo, los polos aún son reales, −947 y −905, casi juntos) los polos se vuelven complejos y el lazo **oscila** al responder, cada vez con menos amortiguamiento. Con este modelo de dos polos nunca llegaría a ser inestable (la parte real se queda en −926), pero el motor real tiene más retrasos (el muestreo del firmware, el filtro del encoder, el PWM) y con ellos sí lo es. El dibujo del camino de los polos al variar la ganancia es el **lugar de las raíces**, y el capítulo 21 lo construye en serio.

## Polos en ngspice: el análisis pz

ngspice calcula polos y ceros directamente con el análisis `pz`, que linealiza el circuito en su punto de trabajo y busca las raíces del determinante. Para el Sallen-Key con el MCP6002 de *Electrónica analógica* (el bloque de modelos es el de aquel libro, idéntico):

```spice
* archivo: modelos.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DZ5V1 D(IS=1n N=1.8 RS=1 CJO=200p VJ=0.75 M=0.33 BV=5.1 IBV=5m NBV=1.5)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
.model MBS170 NMOS(LEVEL=1 VTO=2.1 KP=0.07 LAMBDA=0.01 RD=0.1 RS=0.1 CGSO=200n CGDO=40n CBD=20p)
.model DCLAMP D(IS=1e-15 N=0.01)
* Operacional genérico: entradas inp inn, alimentación vcc vee, salida out.
.subckt OPAMP inp inn vcc vee out params: avol=100k gbw=1meg sr=0.5meg fp2=2meg vos=0 ib=0
+ rin=10meg rout=50 vhi=0.05 vlo=0.05 iq=0.5m
.param cc=1n gm={6.283185307*gbw*cc} imax={sr*cc} ro1={avol/gm}
Rin inp inn {rin}
Iinp inp 0 {ib}
Iinn inn 0 {ib}
Iq vcc vee {iq}
Bmid mid 0 V=(v(vcc)+v(vee))/2
Bg mid n1 I={imax}*tanh({gm}*(v(inp)-v(inn)+{vos})/{imax})
C1 n1 mid {cc}
R1 n1 mid {ro1}
Bhi rh 0 V=v(vcc)-{vhi}
Blo rl 0 V=v(vee)+{vlo}
Dh n1 rh DCLAMP
Dl rl n1 DCLAMP
E2 n2a 0 n1 0 1
R2 n2a n2 1k
C2 n2 0 {1/(6.283185307*1k*fp2)}
Eo no 0 n2 0 1
Ro no out {rout}
.ends OPAMP
* Valores típicos de las hojas de datos (un amplificador del encapsulado doble).
.subckt LM358 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=100k gbw=0.7meg sr=0.3meg fp2=1.4meg vos=3m ib=-20n
+ vhi=1.5 vlo=0.005 iq=0.35m
.ends LM358
.subckt MCP6002 inp inn vcc vee out
X1 inp inn vcc vee out OPAMP avol=400k gbw=1meg sr=0.6meg fp2=2meg vos=0 ib=1p
+ vhi=0.025 vlo=0.025 iq=0.1m
.ends MCP6002
```

```spice
Sallen-Key de 1 kHz: polos y ceros con el MCP6002
.include modelos.lib
Vcc vcc 0 5
Vmid mid 0 2.5
Vin in 0 dc 2.5 ac 1
R1 in x 7.5k
R2 x p 15k
C1 x out 22n
C2 p mid 10n
X1 p out vcc 0 out MCP6002
.control
pz in 0 out 0 vol pz
let sigma = real(pole(3))
let wd = imag(pole(3))
let polo_rapido = real(pole(1))
let cero_dcho = real(zero(3))
print sigma  $ => -4541
print wd  $ => 4443
print polo_rapido  $ => -6,286e6
print cero_dcho  $ => 1,674e5
.endc
.end
```

La pareja dominante, en −4541 ± 4443j, es casi la ideal (−4545 ± 4443j): el operacional real apenas la mueve. Pero aparecen más cosas. Una pareja de polos muy rápida, hacia −6,3·10⁶ rad/s (1 MHz), que es la del propio operacional: su producto ganancia-ancho de banda. Y ceros, que el modelo ideal no tenía, uno de ellos en el semiplano derecho, hacia 1,7·10⁵ rad/s (27 kHz) de parte real. Esos ceros son el camino que el capítulo 22 de *Analógica* describía a 100 kHz: la señal que pasa por R1 y C1 directamente a una salida que ya no es una fuente ideal. Por encima de unos 30 kHz, el filtro deja de comportarse como un segundo orden. Es la regla general de los modelos: **la función de transferencia ideal vale en una banda**, y fuera de ella aparecen los polos y ceros de lo que el modelo simplificó.

!!! nota "El análisis pz no siempre se lleva bien con las fuentes B"
    Con el subcircuito del motor (`motor.inc`, cuya fuente de par lee la corriente de un amperímetro con `i(Vi)`), el análisis `pz` de ngspice 47 da polos que no coinciden con los del análisis `ac` ni con la cuenta, mientras que el `ac` sí coincide (capítulo 10). Si un `pz` da algo raro, compáralo con el Bode del `ac`: la frecuencia en la que la fase cruza un valor conocido delata dónde están los polos.

## En la mesa

La práctica muestra la regla de las conexiones en serie: dos RC solo se multiplican si el segundo no carga al primero. Monta la escalera RC del capítulo 7 (10 kΩ y 100 nF en cada sección) y, al lado, la misma escalera con un **seguidor** entre las dos secciones: un MCP6002 alimentado a 5 V (con 100 nF entre alimentación y masa junto al chip), con su entrada + en v1, la salida unida a la entrada −, y R2 tomada de la salida. Del generador, la cuadrada de 0 a 1 V a 25 Hz del capítulo 7. Como el MCP6002 es *rail-to-rail* de entrada y salida, puede seguir una señal de 0 a 1 V con alimentación única; su hoja garantiza una salida a menos de 25 mV de cada raíl con cargas de kilohmios, así que justo en 0 V la salida se quedará unos milivoltios por encima.

Con el seguidor, H(s) = 1/(τs + 1)², con dos polos iguales en −1000 rad/s; sin él, los polos de la escalera, −382 y −2618. Las cuentas de lo que vas a medir:

```python
def cruce(nivel, f, t_max=0.05):
    lo, hi = 0.0, t_max
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < nivel else (lo, m)
    return lo

tau = 1e-3
escalera = lambda t: escalon([1.0], [tau**2, 3 * tau, 1.0], t)
separadas = lambda t: 1 - (1 + t / tau) * math.exp(-t / tau)     # polo doble
for nombre, f in (("escalera", escalera), ("con seguidor", separadas)):
    print(nombre, round(f(1e-3), 3), round(cruce(0.5, f) * 1e3, 3), round(cruce(0.9, f) * 1e3, 2))
```

```text
escalera 0.213 2.225 6.44
con seguidor 0.264 1.678 3.89
```

| Medida en v2 | Escalera | Con seguidor | Margen |
|---|---|---|---|
| Tensión a 1 ms del flanco | 0,213 V | 0,264 V | ±0,03 V |
| Paso por 0,5 V | 2,23 ms | 1,68 ms | ±0,15 ms |
| Paso por 0,9 V | 6,44 ms | 3,89 ms | ±0,3 ms |

Con el seguidor, la misma pareja de resistencias y condensadores responde más deprisa, porque la primera sección ya no pierde corriente hacia la segunda. El polo doble tiene además una firma: su respuesta (1 − (1 + t/τ)·e^(−t/τ)) no es una suma de dos exponenciales distintas, sino una exponencial multiplicada por t, el término de los polos repetidos del capítulo 7.

## Avería

En el montaje con seguidor, v2 pasa por 0,5 V a los 0,8 ms y por 0,9 V hacia los 2,4 ms: bastante más deprisa de lo esperado. La forma sigue siendo de S, sin pico. Las resistencias miden bien con el óhmetro.

<details class="ej" markdown="1">
<summary>¿Qué componente falla y cómo sabes cuál, si v2 no lo dice?</summary>

Más rápido y sin oscilación: algún polo real se ha ido hacia la izquierda, es decir, alguna constante de tiempo es menor. Lo más probable, un condensador de 10 nF (código 103) en lugar de 100 nF (104). Con el seguidor, cada sección es independiente y cada polo es de una sola sección: H(s) = 1/((τ1·s + 1)(τ2·s + 1)), con polos en −1/τ1 y −1/τ2. Con uno de los dos a 0,1 ms:

```python
def dos_polos(t1, t2):
    """Escalón de 1/((t1·s + 1)(t2·s + 1)) con t1 ≠ t2."""
    return lambda t: 1 - (t1 * math.exp(-t / t1) - t2 * math.exp(-t / t2)) / (t1 - t2)

f = dos_polos(1e-3, 0.1e-3)
print(round(cruce(0.5, f) * 1e3, 3), round(cruce(0.9, f) * 1e3, 2))  # => 0.798 2.41
```

Coincide con la medida. Pero el producto (τ1·s + 1)(τ2·s + 1) es el mismo si el condensador pequeño es C1 o C2: **en v2, las dos averías son idénticas**. Para distinguirlas hay que mirar dentro, en v1 (o en la salida del seguidor, que es lo mismo): si C1 es el de 10 nF, v1 es una exponencial que llega al 63 % en 0,1 ms; si es C2, v1 llega al 63 % en 1 ms, como debe, y lo rápido pasa después. La lección vale para cualquier sistema: la función de transferencia de la entrada a la salida no dice qué hay dentro, solo cómo se comporta de punta a punta. Dos sistemas distintos pueden tener la misma H(s), y para saber cuál tienes delante hace falta medir más de una señal. En control, esa idea tiene nombre, **observabilidad**, y vuelve en el capítulo 26.

Sin seguidor, en la escalera del capítulo 7, las dos averías sí se distinguían desde v2 (8,6 y 14,7 ms para el paso por 0,5 V con un condensador de 1 µF), precisamente porque las secciones se cargan entre sí y cada componente mueve los dos polos.
</details>

## Resumen

- La **función de transferencia** H(s) = Y(s)/X(s), con todo a cero en t = 0, es la transformada de la respuesta al impulso. La convolución en el tiempo es un producto en s.
- Se saca del circuito con impedancias en s (R, sL, 1/(sC)) y análisis nodal, sin escribir ecuaciones diferenciales. Para circuitos y mecanismos lineales es un cociente de polinomios de coeficientes reales; el grado del denominador es el **orden**.
- **Polos**, raíces del denominador; **ceros**, del numerador. Se dibujan en el plano s. Los polos se encuentran con la fórmula de segundo grado o con un algoritmo iterativo como Durand-Kerner.
- La posición de un polo dice cómo es su modo: a la izquierda decae, a la derecha crece (inestable), con parte imaginaria oscila. Para una pareja compleja, la distancia al origen es ωn y el coseno del ángulo, ζ = 1/(2Q).
- El motor de referencia, de la tensión a la velocidad: G(s) = k/((Ls + R)(Js + B) + k²), con polos en −72,3 y −1779 rad/s y **45,3 rad/s por voltio** en continua (543,5 por unidad de ciclo de trabajo con el puente a 12 V). De la tensión a la corriente, los mismos polos y un cero en −0,875 rad/s.
- Un cero en el semiplano derecho (**fase no mínima**) hace que la respuesta empiece al revés. Cancelar un polo con un cero quita el modo de la salida, no del sistema.
- En serie se multiplica (si no hay carga), en paralelo se suma y en realimentación queda **G/(1 + GH)**, que **mueve los polos**: el lazo proporcional del motor los junta en −926 rad/s con Kp ≈ 0,125 y los vuelve complejos a partir de ahí.
- El análisis `pz` de ngspice da los polos del circuito real, con los que añade el operacional por encima de la banda útil.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un sistema tiene polos en −2 ± 10j y en −50, y un cero en −100. ¿Qué modo dominará su respuesta, cuánto tardará en apagarse y a qué frecuencia oscilará?</summary>

El polo real en −50 da un modo que decae con constante de tiempo 1/50 = 20 ms: desaparece en una décima de segundo. La pareja en −2 ± 10j decae con constante 1/2 = 0,5 s y oscila a 10 rad/s (1,6 Hz). Domina la pareja, por estar mucho más cerca del eje imaginario: es la que tarda en apagarse. Su ωn = √(4 + 100) ≈ 10,2 rad/s y ζ = 2/10,2 ≈ 0,196, poco amortiguada: el capítulo 9 dirá que eso es más de un 50 % de sobreoscilación. El cero en −100 está tan lejos que apenas pesa en la respuesta (su efecto es como el del polo en −50: rápido y pequeño). Con la regla del 2 % (capítulo 9), el modo dominante se apaga en unos 4/ζωn = 4/2 = 2 s.

```python
p = complex(-2, 10)
print(round(abs(p), 2), round(-p.real / abs(p), 3), round(4 / -p.real, 1))  # => 10.2 0.196 2.0
```
</details>

<details class="ej" markdown="1">
<summary>2. Calcula los polos de un filtro Sallen-Key de ganancia 1 con R1 = R2 = 10 kΩ y C1 = C2 = 10 nF. ¿Puede un Sallen-Key de ganancia 1 con condensadores iguales tener los polos complejos?</summary>

Con todo igual, el denominador es R²C²·s² + 2RC·s + 1 = (RCs + 1)²: un **polo doble** real en −1/RC = −10 000 rad/s. Q = √(R²C²)/(C·2R) = 0,5 exacto. Para que los polos sean complejos, el discriminante del denominador, (C2·(R1 + R2))² − 4·R1R2C1C2, tiene que ser negativo, y con C1 = C2 = C eso es C²·((R1 + R2)² − 4R1R2) = C²·(R1 − R2)² < 0, imposible. Con condensadores iguales, el Sallen-Key de ganancia 1 tiene siempre los polos reales (Q ≤ 0,5): por eso el capítulo 22 de *Analógica* pedía C1 ≥ 4Q²·C2, y por eso el Butterworth usa 22 nF y 10 nF.

```python
r, c = 10e3, 10e-9
print([redondea(p) for p in raices([r * r * c * c, 2 * r * c, 1.0])])
```

```text
[(-10000+0j), (-10000-0j)]
```

(Durand-Kerner converge a una raíz doble más despacio, pero con 200 iteraciones llega).
</details>

<details class="ej" markdown="1">
<summary>3. Una IA propone «quitar el polo lento del motor» poniendo en el firmware, antes del puente, un filtro con un cero en −72,3 rad/s y un polo en −1000 rad/s, para que el motor responda diez veces más deprisa sin realimentación. ¿Qué pasa de verdad?</summary>

En la teoría, la cancelación funciona: G(s)·(s + 72,3)/(s + 1000) deja polos en −1000 y −1779, y la velocidad respondería a la consigna con constante de tiempo de 1 ms. Pero tiene tres problemas. Primero, el bloque (s + 72,3)/(s + 1000) amplifica las variaciones rápidas casi catorce veces (1000/72,3): ante un escalón de consigna pide una tensión 14 veces mayor durante unos milisegundos, que el puente no puede dar (no pasa de 12 V), así que el sistema se satura y la cancelación desaparece justo cuando hace falta. Segundo, el polo del motor no está exactamente en −72,3: cambia con la temperatura (R del cobre sube un 0,4 % por grado), con la carga y la reductora (que añaden inercia), y entre ejemplares; cualquier diferencia deja una cola lenta. Tercero, y más importante, una perturbación de par (una carga que frena el eje) entra después del filtro y ve el polo lento intacto: el motor sigue tardando 14 ms en recuperarse. Para acelerar el sistema **ante todo**, no solo ante la consigna, hay que realimentar (capítulo 18), y eso mueve los polos de verdad.
</details>
