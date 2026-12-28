# FOC del motor de inducción y control sin sensores

El control vectorial del PMSM (capítulo 24) se apoya en un regalo: el flujo lo ponen los imanes, va pegado al rotor y un encoder dice dónde está. Basta con girar los ejes d y q con el ángulo medido, mandar id = 0 y regular iq, y el par sale proporcional a la corriente desde el primer microsegundo. El motor de inducción no tiene ese regalo. Su flujo lo crea la propia corriente del estátor, tarda en establecerse lo que marca una constante de tiempo de un cuarto de segundo, y además **resbala** respecto al rotor, a la velocidad del deslizamiento: medir la posición del eje no dice dónde está el flujo. Y aun así, los variadores de las grúas, los ascensores, las bobinadoras y la tracción de muchos coches eléctricos con motor asíncrono controlan el par de un motor de jaula tan deprisa como el de un servo.

En este capítulo verás cómo: el modelo dinámico del motor de inducción en ejes dq, la orientación por el flujo del rotor que lo convierte en un motor de continua con excitación independiente, el FOC indirecto que calcula el ángulo del flujo a partir del deslizamiento, lo que pasa cuando el rotor se calienta y el modelo se equivoca, y los estimadores de flujo del FOC directo. La segunda mitad cambia de máquina y de problema: quitar el encoder del PMSM y sacar el ángulo de la fuerza contraelectromotriz con un observador, como el del capítulo 26 de *Señales y control*, y entender por qué todo eso se viene abajo cerca de velocidad cero. Al terminar sabrás leer el diagrama de bloques de cualquier variador vectorial y qué parámetros del motor le preocupan de verdad.

## Por qué el motor de inducción es más difícil

Recuerda el circuito equivalente del motor de referencia (capítulo 13): la tensión del estátor crea, a través de la reactancia magnetizante, el flujo del entrehierro; ese flujo induce corrientes en la jaula a la frecuencia del deslizamiento, y esas corrientes, junto con el flujo, dan el par. En régimen permanente todo es un fasor y basta con la aritmética compleja del capítulo 14. Pero el control vectorial no vive en régimen permanente: quiere cambiar el par en milisegundos, y entonces aparecen dos cosas que el circuito equivalente esconde.

La primera es que el **flujo del rotor tiene inercia magnética**. La jaula es un conjunto de espiras en cortocircuito: cualquier cambio del flujo que las atraviesa induce en ellas una corriente que se opone al cambio (ley de Lenz). El flujo del rotor solo puede variar con la constante de tiempo de esas espiras, τr = Lr/Rr', que en el motor de referencia es de unos 223 ms. Un motor de inducción recién conectado tarda casi un segundo en «magnetizarse» del todo.

La segunda es que el flujo **no está pegado a nada que se pueda medir**. Gira a la velocidad de sincronismo eléctrica, ωe, y el rotor gira algo más despacio, p·ωm; la diferencia es la pulsación de deslizamiento, ωsl = ωe − p·ωm. Un encoder en el eje da ωm y la posición del rotor, pero el ángulo del flujo es la integral de ωe, que depende del deslizamiento, que depende de la carga y de la temperatura del rotor.

## El modelo dinámico en ejes dq

Las transformadas de Clarke y Park del capítulo 23 (en la forma que conserva la amplitud, con el factor 2/3, la del resto del libro) convierten las tres fases en dos componentes sobre unos ejes que giran a la velocidad que elijas. Para el motor de inducción, el modelo en esos ejes sale de escribir el flujo concatenado del estátor y del rotor como suma de lo propio y lo mutuo:

- ψs = Ls·is + Lm·ir y ψr = Lm·is + Lr·ir, con vectores de dos componentes (d y q);
- Ls = Lls + Lm y Lr = Llr + Lm: inductancia de dispersión más magnetizante, cada una por fase.

Las tensiones son las de dos bobinas con resistencia vistas desde unos ejes que giran a ωk: la derivada del flujo más un término de rotación, ωk·J·ψ, donde J gira 90° un vector (J·(x, y) = (−y, x)). En el rotor, que está en cortocircuito, la tensión es cero, y los ejes giran respecto a él a ωk − p·ωm:

- vs = Rs·is + dψs/dt + ωk·J·ψs
- 0 = Rr·ir + dψr/dt + (ωk − p·ωm)·J·ψr

Los parámetros salen directamente del circuito equivalente por fase del capítulo 13: cada reactancia a 50 Hz, dividida entre 2π·50, es una inductancia.

```python
import math

W_RED = 2 * math.pi * 50
P = 2                                         # pares de polos
R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0 # el motor de referencia, por fase y a 50 Hz
LM = XM / W_RED
LS, LR = LM + X1 / W_RED, LM + X2 / W_RED
TR = LR / R2                                  # constante de tiempo del rotor
SIGMA = 1 - LM**2 / (LS * LR)                 # coeficiente de dispersión
print(round(LM * 1000, 1), round(LS * 1000, 1), round(TR * 1000), round(SIGMA, 4))  # => 238.7 245.7 223 0.0562
```

Lm = 238,7 mH, Ls = Lr = 245,7 mH, τr = 223 ms y σ = 0,056: el flujo de dispersión es poco más de un 5 % del total. Ese σ fija la inductancia que ve un cambio rápido de corriente, σ·Ls = 13,8 mH, y con ella el lazo de corriente: es al motor de inducción lo que Ld y Lq son al PMSM.

## Orientar los ejes con el flujo del rotor

En el PMSM se elige el eje d alineado con el imán. En el motor de inducción, la elección que lo simplifica todo es alinear el eje d con el **flujo del rotor**, ψr: entonces ψrq = 0 por construcción, y despejando la corriente del rotor de ψr = Lm·is + Lr·ir y sustituyéndola en la ecuación del rotor salen tres relaciones:

1. **El flujo**, en el eje d: τr·dψr/dt + ψr = Lm·isd. Un primer orden. isd fija el flujo, con el retraso de τr, como la corriente de excitación de un motor de continua fija el suyo con la constante de tiempo del devanado de campo.
2. **El deslizamiento**, en el eje q: para que ψrq siga valiendo cero, los ejes tienen que girar respecto al rotor a ωsl = Lm·isq/(τr·ψr).
3. **El par**: T = 1,5·p·(Lm/Lr)·ψr·isq. Con el flujo constante, el par es proporcional a isq y responde tan deprisa como responda isq, igual que el par de un motor de continua es proporcional a la corriente de inducido (capítulo 12).

Es la idea de Felix Blaschke (Siemens, 1971): un motor de jaula, visto desde los ejes del flujo del rotor, es un motor de continua de excitación independiente con la excitación en isd y el inducido en isq. Con el circuito equivalente puedes comprobarlo en el punto nominal: calcula la corriente del estátor y la del rotor con fasores, el flujo del rotor que crean entre las dos, y proyecta la corriente del estátor sobre ese flujo. Los valores de pico (√2 por el eficaz) son los que usan los ejes dq con la transformada que conserva la amplitud.

```python
import cmath

V_FASE = 400 / math.sqrt(3)

def punto(s):
    """Corriente del estátor, corriente del rotor (hacia el rotor) y par, del circuito equivalente."""
    z2 = R2 / s + 1j * X2
    zp = 1j * XM * z2 / (1j * XM + z2)
    i1 = V_FASE / (R1 + 1j * X1 + zp)
    i2 = (V_FASE - i1 * (R1 + 1j * X1)) / z2
    par = 3 * abs(i2) ** 2 * R2 / s / (W_RED / P)
    return i1, i2, par

i1, i2, par = punto(0.035)
psi_r = LM * (i1 - i2) - (LR - LM) * i2      # flujo del rotor: magnetizante menos dispersión
giro = cmath.exp(-1j * cmath.phase(psi_r))
ISD, ISQ = (math.sqrt(2) * i1 * giro).real, (math.sqrt(2) * i1 * giro).imag
PSI_R = math.sqrt(2) * abs(psi_r)
print(round(par, 2), round(ISD, 2), round(ISQ, 2), round(PSI_R, 3))  # => 27.67 4.02 9.88 0.961
print(round(1.5 * P * LM / LR * PSI_R * ISQ, 2), round(PSI_R / LM, 2))  # => 27.67 4.02
print(round(LM * ISQ / (TR * PSI_R), 2), round(0.035 * W_RED, 2))  # => 11.0 11.0
```

Todo encaja: el par de la fórmula dq coincide con el del circuito equivalente (27,67 N·m), el flujo es Lm·isd (en régimen, la derivada es cero), y la pulsación de deslizamiento de la relación 2, 11,0 rad/s, es exactamente s·ωe. Los 7,55 A eficaces del punto nominal son 10,67 A de pico repartidos en 4,02 A que magnetizan y 9,88 A que hacen par. La corriente que magnetiza es casi la mitad de la que el motor toma en vacío: es lo que el motor de inducción paga por no tener imanes, y la razón de su cos φ de 0,88.

![Diagrama vectorial en los ejes d y q orientados con el flujo del rotor, en el punto nominal del motor de referencia. El eje d, horizontal, lleva el flujo del rotor ψr de 0,961 V·s. El vector de la corriente del estátor, de 10,67 A de pico, forma 67,9° con el eje d; su proyección sobre d es isd = 4,02 A, la que magnetiza, y sobre q, isq = 9,88 A, la que da par. La corriente del rotor, referida al estátor, apunta en sentido contrario a q, con 9,60 A de pico: compensa casi entera la componente q del estátor, porque el rotor no deja que isq cambie su flujo. Los ejes d y q giran a ωe = 314 rad/s; el rotor, a p·ωm = 303 rad/s; la diferencia es el deslizamiento, 11,0 rad/s.](figures/25-rotor-flux-vectors.svg "Desde el flujo del rotor, isd magnetiza y isq da par, como en un motor de continua")

Fíjate en la corriente del rotor del diagrama: apunta justo contra isq. De ψrq = 0 sale irq = −(Lm/Lr)·isq: el rotor responde a cada cambio de isq con una corriente que anula su efecto sobre el flujo. Por eso isq puede cambiar en un instante sin tocar ψr, y el par responde de inmediato.

```python
irq = -LM / LR * ISQ
print(round(irq, 2), round(math.sqrt(2) * abs(i2), 2))  # => -9.6 9.6
```

## FOC indirecto: el ángulo a partir del deslizamiento

Si el flujo no se puede medir, se puede **calcular su ángulo**: θe = ∫(p·ωm + ωsl)·dt, con ωm del encoder y ωsl de la relación 2 con las consignas, ωsl* = Lm·isq*/(τr·ψr*). Es el **FOC indirecto** (*indirect field-oriented control*, IFOC), el que usa casi todo variador con encoder. El controlador manda isd* para tener el flujo nominal, isq* según el par que pide el lazo de velocidad, y los dos lazos PI de corriente del capítulo 24 hacen el resto, girando sus ejes con el θe calculado.

![Diagrama de bloques del control vectorial indirecto del motor de inducción. El lazo de velocidad compara la consigna ωm* con la velocidad del encoder y da el par T*, que dividido entre 1,5·p·(Lm/Lr)·ψr* da la consigna isq*. La consigna de flujo ψr* da isd* = ψr*/Lm. Las dos consignas entran en los lazos PI de corriente en ejes d y q, que dan vd y vq; una transformada de Park inversa con el ángulo θe las lleva a vα y vβ, y el modulador y el inversor alimentan el motor. Las corrientes medidas de las fases pasan por Clarke y Park, con el mismo θe, y vuelven a los PI. El bloque del ángulo calcula el deslizamiento ωsl* = isq*/(τr·isd*), le suma p·ωm del encoder e integra para dar θe. El único parámetro del motor en ese bloque es τr, marcado en amarillo.](figures/25-ifoc-blocks.svg "El ángulo del flujo sale de integrar la velocidad medida más el deslizamiento calculado")

La simulación más sencilla que enseña lo que hace el IFOC supone que los lazos de corriente son perfectos (el motor recibe isd* e isq* en los ejes que el controlador cree que son los del flujo) y deja solo la dinámica del rotor. En esos ejes, el flujo del rotor cumple dψr/dt = (Lm·is − ψr)/τr − ωsl*·J·ψr: la velocidad del eje desaparece, porque los ejes giran a p·ωm más el deslizamiento calculado. Dos estados, ψrd y ψrq, integrados con Runge-Kutta de cuarto orden, y τr real distinto del que cree el controlador si se quiere:

```python
def ifoc(k_rr, t_par=1.2, t_fin=2.0, dt=1e-3):
    """Magnetiza con isd* desde t = 0 y aplica isq* en t_par. k_rr: Rr real / Rr del modelo."""
    tr_real = LR / (k_rr * R2)

    def f(psd, psq, isq, wsl):
        return ((LM * ISD - psd) / tr_real + wsl * psq,
                (LM * isq - psq) / tr_real - wsl * psd)

    psd = psq = 0.0
    salida = []
    for n in range(round(t_fin / dt) + 1):
        isq = ISQ if n * dt >= t_par else 0.0
        wsl = isq / (TR * ISD)                    # el deslizamiento que calcula el controlador
        salida.append((n * dt, 1.5 * P * LM / LR * (psd * isq - psq * ISD), math.hypot(psd, psq)))
        k1 = f(psd, psq, isq, wsl)
        k2 = f(psd + dt / 2 * k1[0], psq + dt / 2 * k1[1], isq, wsl)
        k3 = f(psd + dt / 2 * k2[0], psq + dt / 2 * k2[1], isq, wsl)
        k4 = f(psd + dt * k3[0], psq + dt * k3[1], isq, wsl)
        psd += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        psq += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
    return salida

bien = ifoc(1.0)
print(round(bien[223][2] / PSI_R, 3), round(bien[1199][2] / PSI_R, 3))  # => 0.631 0.995
print(round(bien[1201][1], 2), round(bien[-1][1], 2))  # => 27.54 27.67
```

A los 223 ms (una τr) el flujo va por el 63 %; a los 1,2 s, por el 99,5 %. Un milisegundo después de aplicar isq*, el par ya es de 27,5 N·m, y se queda en 27,67. Esa es la promesa del control vectorial: par instantáneo, siempre que el motor esté magnetizado antes. Por eso un variador vectorial **premagnetiza** el motor antes de soltar el freno de una grúa o de un ascensor: los 200 o 300 ms que tarda son τr. Y por eso no se arranca un ascensor con el flujo a cero: el par sería proporcional a un flujo que todavía no existe.

## Cuando el modelo se equivoca: la temperatura del rotor

El IFOC depende de un parámetro: τr = Lr/Rr. Y Rr cambia con la temperatura. La jaula es de aluminio (o de cobre), con un coeficiente de temperatura de un 0,4 % por kelvin, aproximadamente; entre el motor frío y el motor caliente tras horas de trabajo hay fácilmente 80 K, un 30 % de resistencia. Si el controlador sigue usando el valor de la puesta en marcha, calcula mal el deslizamiento, sus ejes dejan de estar alineados con el flujo, y la corriente que cree que hace par magnetiza en parte, o al revés.

```python
caliente, frio = ifoc(1.3), ifoc(1 / 1.3)
print(round(caliente[1201][1], 2), round(caliente[-1][1], 2), round(caliente[-1][2], 3))  # => 27.61 32.76 1.193
print(round(frio[1201][1], 2), round(frio[-1][1], 2), round(frio[-1][2], 3))  # => 27.25 22.51 0.755
```

Con el rotor un 30 % más resistente de lo que cree el modelo, el par empieza bien (27,6 N·m) y en unos cientos de milisegundos se va, con una oscilación amortiguada que llega a 33,8 N·m, hasta 32,8 N·m, un 18 % de más, con el flujo un 24 % por encima del nominal. Con el rotor más frío que el modelo, se queda en 22,5 N·m, un 19 % de menos, y con el flujo bajo. Ni el error de par ni el de flujo son pequeños, y aparecen despacio, con la propia τr, que es lo que hace a esta avería difícil de ver: en el banco, durante el escalón, todo parece correcto.

![Gráfica del par frente al tiempo, de 1,1 a 2,0 s, tras aplicar la consigna de par nominal en 1,2 s con el motor ya magnetizado, en tres casos. Con el modelo correcto, el par salta a 27,7 N·m y se queda. Con el rotor un 30 % más resistente que el modelo, salta a 27,6 N·m, sube con una oscilación lenta hasta 33,8 N·m hacia 1,52 s y se asienta en 32,8 N·m. Con el rotor un 30 % menos resistente, salta a 27,3 N·m, baja hasta 20,7 N·m hacia 1,52 s y se asienta en 22,5 N·m. Una línea discontinua marca el par nominal.](figures/25-rotor-detuning.svg "Un error en τr no se ve en el escalón: aparece después, con la propia constante de tiempo del rotor")

Tres matices sobre estos números. Son de un modelo lineal: en un motor real, el flujo un 24 % por encima del nominal satura el hierro (capítulo 2), la inductancia magnetizante baja y el error de par es menor que el calculado, a cambio de más corriente magnetizante y más pérdidas. Lo que sí es real es el sentido del error y su lentitud. Y no importa en un ventilador con lazo de velocidad, porque el lazo corrige el par sin que nadie se entere; importa donde se controla el **par** en sí: la tracción de un vehículo (el pedal pide par), una bobinadora que controla la tensión del material, un banco de ensayo.

Por eso los variadores de gama alta **adaptan τr en marcha**: estiman la temperatura del rotor con un modelo térmico, o comparan dos estimaciones del flujo que dependen de Rr de manera distinta (el sistema de referencia con modelo adaptativo, MRAS, que también sirve para estimar la velocidad sin encoder), y corrigen. Y en la puesta en marcha, el variador mide el motor (el *autotuning*: un ensayo de continua para R1, uno con el rotor parado para las dispersiones y uno girando en vacío para Lm), que son los ensayos del capítulo 13 hechos por el propio inversor.

## FOC directo: estimar el flujo

La alternativa es no calcular el ángulo con el deslizamiento, sino **estimar el flujo** a partir de lo que se mide: es el FOC directo. Hay dos estimadores clásicos, y cada uno falla en un sitio distinto.

El **modelo de tensión** integra la fuerza contraelectromotriz en ejes fijos: ψs = ∫(vs − Rs·is)·dt, y de ahí ψr = (Lr/Lm)·(ψs − σ·Ls·is). No necesita ni Rr ni la velocidad, pero integra en lazo abierto, así que cualquier desplazamiento de continua en la medida (el *offset* de un sensor de corriente, un error de la tensión) crece sin límite, y en la práctica se sustituye el integrador por un filtro paso bajo de frecuencia muy baja. Y a baja frecuencia, la caída en Rs se come la tensión: el término que integra es la diferencia entre dos números casi iguales.

```python
def error_modelo_tension(we, error_rs=0.2):
    """Ángulo (grados) entre el flujo del estátor real y el estimado con Rs un 20 % mal."""
    i_s = complex(ISD, ISQ)                            # en los ejes del flujo del rotor, de pico
    psi_s = LM / LR * PSI_R + SIGMA * LS * i_s
    v = R1 * i_s + 1j * we * psi_s                     # régimen permanente
    estimado = (v - (1 + error_rs) * R1 * i_s) / (1j * we)
    return math.degrees(cmath.phase(estimado / psi_s)), abs(R1 * i_s) / abs(we * psi_s)

angulo, cociente = error_modelo_tension(W_RED)
print(round(angulo, 1), round(cociente, 3))  # => 0.3 0.048
angulo, cociente = error_modelo_tension(11.0)
print(round(angulo, 1), round(cociente, 3))  # => 10.1 1.361
```

A 50 Hz, la caída resistiva es un 5 % de la tensión inducida y un error del 20 % en Rs desvía el flujo estimado 0,3°. Con el motor parado y el par nominal, la frecuencia del estátor es solo el deslizamiento, 11 rad/s (1,75 Hz); la caída resistiva es 1,36 veces la tensión inducida y el mismo error desvía el flujo 10,1°. El modelo de tensión sirve a velocidad media y alta; cerca de cero no.

El **modelo de corriente** es la relación 1 en ejes fijos: dψr/dt = (Lm·is − ψr)/τr + p·ωm·J·ψr. Funciona a cualquier velocidad, incluida la cero, pero necesita la velocidad medida y τr: tiene exactamente la debilidad del IFOC. Los variadores buenos combinan los dos: el de corriente a baja velocidad, el de tensión por encima de unos pocos hercios, con una transición suave, que es lo que se ve como «control vectorial en lazo cerrado» en sus catálogos.

Por encima de la velocidad base, la tensión del inversor se acaba (la fuerza contraelectromotriz es proporcional a ωe·ψ), y el controlador reduce la consigna de flujo como 1/ω: es el **debilitamiento de campo**, la zona de potencia constante del capítulo 22. En el motor de inducción es gratis, basta con bajar isd*; en el PMSM hay que meter id negativa para oponerse a los imanes (capítulo 24).

## Sin sensor de posición en el PMSM

Quitemos ahora el encoder del PMSM. No es solo un ahorro: el encoder es el componente más frágil de un accionamiento (un cable, un conector, un disco que se ensucia), y en un compresor de frigorífico o de aire acondicionado, con el motor dentro de un recipiente sellado con refrigerante, no hay dónde ponerlo. El ángulo tiene que salir de las tensiones y corrientes que el controlador ya conoce.

En ejes fijos αβ, el PMSM de polos lisos es una resistencia y una inductancia en serie con una fuerza contraelectromotriz que gira con el rotor:

- vαβ = Rs·iαβ + Ls·diαβ/dt + eαβ, con eα = −λm·ωe·sin θe y eβ = λm·ωe·cos θe.

La fcem apunta en la dirección del eje q: su ángulo es θe + 90°. Despejarla directamente, e = v − Rs·i − Ls·di/dt, obliga a derivar una corriente medida con ruido, que es mala idea (capítulo 26 de *Señales y control*). Lo que se hace es un **observador**: un modelo de la corriente que corre en el firmware con las mismas tensiones, corregido con la diferencia entre la corriente medida y la estimada, en el que la fcem es un estado más que el observador estima:

- dî/dt = (v − Rs·î − ê)/Ls + k1·(i − î)
- dê/dt = ω̂e·J·ê − k2·(i − î)

El primer término de la segunda ecuación dice que la fcem gira a ω̂e (con eso, el observador no se retrasa a velocidad constante); el segundo la corrige con la innovación. El error de estimación de la corriente y de la fcem tiene el polinomio característico s² + (Rs/Ls + k1)·s + k2/Ls, así que con k1 y k2 se colocan sus polos donde se quiera, como en el capítulo 26 de *Señales y control*. Y de ê sale el ángulo con un **lazo de enganche de fase** (PLL): el producto vectorial entre ê y la dirección que el PLL cree que tiene el eje q es λm·ωe·sin(θe − θ̂e), un error que un PI lleva a cero ajustando ω̂e, cuya integral es θ̂e. El PLL da a la vez el ángulo y una velocidad filtrada.

La simulación siguiente pone el PMSM de referencia (5,0 Ω, 1,5 mH, λm = 0,0045 V·s) a velocidad constante con iq = 0,3 A, calcula las tensiones exactas que lo producirían y le da al observador lo mismo que tendría el firmware, muestreando a 20 kHz. Polos del observador en −2000 rad/s, PLL con ωn = 100 rad/s y ζ = 0,7. Se mide el peor error de ángulo en el último ciclo eléctrico, con tres medidas: perfectas, con 10 mA de desplazamiento en el sensor de corriente de la fase α, y con el error de tensión que meten los tiempos muertos del inversor (capítulo 21), 0,1 V por fase con el signo de su corriente.

```python
RS, LQ, LAM = 5.0, 1.5e-3, 0.0045                 # el PMSM de referencia
TS = 50e-6                                        # observador a 20 kHz

def signo(x):
    return (x > 0) - (x < 0)

def observar(we, iq=0.3, offset=0.0, dv=0.0):
    """Peor error de ángulo (grados) del observador con PLL en el último ciclo eléctrico."""
    wo = 2000.0
    k1, k2 = 2 * wo - RS / LQ, LQ * wo * wo       # dos polos en −wo
    kp, ki = 2 * 0.7 * 100.0, 100.0**2            # PLL: ωn = 100 rad/s, ζ = 0,7
    ia_e = ib_e = ea = eb = th_e = 0.0
    w_e = integral = we                           # el PLL ya enganchado a la velocidad
    t_fin = max(0.4, 6 * 2 * math.pi / we + 0.3)
    n_fin, peor = round(t_fin / TS), 0.0
    for k in range(n_fin):
        th = we * k * TS
        ia, ib = -iq * math.sin(th), iq * math.cos(th)
        va = RS * ia - LQ * iq * we * math.cos(th) - LAM * we * math.sin(th)
        vb = RS * ib - LQ * iq * we * math.sin(th) + LAM * we * math.cos(th)
        if dv:                                    # el firmware cree que aplicó v + error
            f3 = [dv * signo(x) for x in (ia, -ia / 2 + 0.866025 * ib, -ia / 2 - 0.866025 * ib)]
            va += (2 * f3[0] - f3[1] - f3[2]) / 3
            vb += (f3[1] - f3[2]) / math.sqrt(3)
        xa, xb = ia + offset - ia_e, ib - ib_e    # innovación
        ia_e += TS * ((va - RS * ia_e - ea) / LQ + k1 * xa)
        ib_e += TS * ((vb - RS * ib_e - eb) / LQ + k1 * xb)
        c, s = math.cos(w_e * TS), math.sin(w_e * TS)
        ea, eb = c * ea - s * eb - TS * k2 * xa, s * ea + c * eb - TS * k2 * xb
        error = (-ea * math.cos(th_e) - eb * math.sin(th_e)) / (math.hypot(ea, eb) or 1e-9)
        integral += ki * error * TS
        w_e = kp * error + integral
        th_e += w_e * TS
        if k * TS > t_fin - 2 * math.pi / we:     # θ̂ predice dos muestras por delante
            peor = max(peor, abs(math.remainder(th + 2 * we * TS - th_e, 2 * math.pi)))
    return round(math.degrees(peor), 1)

print(observar(1000), observar(1000, offset=0.01), observar(1000, dv=0.1))  # => 0.0 0.1 0.0
print(observar(200), observar(200, offset=0.01), observar(200, dv=0.1))  # => 0.0 2.7 0.3
print(observar(50), observar(50, offset=0.01), observar(50, dv=0.1))  # => 0.0 16.1 5.5
print(observar(20), observar(20, offset=0.01), observar(20, dv=0.1))  # => 0.0 37.0 18.3
```

Con medidas perfectas, el observador clava el ángulo a cualquier velocidad (el único detalle es que θ̂ sale dos periodos de muestreo por delante, por cómo encadena el código el observador y el PLL; viene bien, porque la tensión calculada se aplica en el ciclo siguiente). Con medidas reales, el error crece al bajar la velocidad. La razón es una división: los 10 mA de desplazamiento por 5 Ω son 0,05 V de una fcem falsa, quieta en los ejes fijos, que se suma a la verdadera, de λm·ωe voltios. A ωe = 20 rad/s la verdadera vale 0,09 V, y el ángulo del vector suma oscila hasta arcsen(0,05/0,09) = 34° (el PLL lo deja en 37°). A ωe = 1000 rad/s la verdadera vale 4,5 V y el error es una décima de grado.

![Gráfica del peor error de ángulo del observador con PLL frente a la velocidad eléctrica, de 5 a 1300 rad/s en escala logarítmica, para el PMSM de referencia con iq = 0,3 A. Con 10 mA de desplazamiento en un sensor de corriente, el error vale 0,1° a 1000 rad/s, 2,7° a 200, 16° a 50 y 37° a 20, y por debajo de unos 12 rad/s se sale de la gráfica: el PLL pierde el enganche. Con 0,1 V de error de tensión por los tiempos muertos, vale 0,3° a 200 rad/s, 5,5° a 50 y 18° a 20. Una curva discontinua da la estimación arcsen(0,05 V / (λm·ωe)). Una franja sombreada a la izquierda, por debajo de unos 30 rad/s eléctricos, marca la zona donde se arranca a ciegas.](figures/25-sensorless-error.svg "La fcem es proporcional a la velocidad: cualquier error de tensión fijo acaba dominando cerca de cero")

A 37° el par ya ha caído un 20 % (cos 37° = 0,80), y en cuanto el error pasa de 90° el par cambia de signo y el PLL pierde el enganche: por debajo de unos 12 rad/s eléctricos, el observador de la simulación se desengancha. En el gimbal, con siete pares de polos, 20 rad/s eléctricos son 2,9 rad/s en el eje: 27 rpm. El control sin sensor por fcem **no funciona parado**, y nada lo arregla del todo, porque parado no hay fcem que medir. Las salidas que se usan:

- **Arrancar a ciegas**: en corriente (*I-f*), se impone una corriente de amplitud fija en unos ejes que giran a una velocidad creciente, como un paso a paso, y el rotor la sigue con el error de ángulo que necesite para dar el par de la carga; por encima de un umbral (la franja de la figura), el controlador pasa al observador. Es lo que hacen los compresores, los ventiladores y los ESC de dron con FOC. El precio: el arranque no tiene control de par, y con una carga desconocida puede fallar.
- **Inyectar alta frecuencia**: si el motor tiene saliencia (Ld ≠ Lq, los motores de imanes interiores del capítulo 18), una tensión de alta frecuencia superpuesta produce una corriente que depende del ángulo del rotor, también parado. Es la técnica de los motores de tracción y de los servos sin encoder; necesita saliencia y mete ruido acústico. El PMSM de referencia, de polos lisos (Ld = Lq), no la permite.
- **En el motor de inducción** pasa lo mismo, con otra forma: el MRAS o los observadores de flujo estiman la velocidad, y a frecuencia del estátor cero (que en un motor de inducción con carga puede ser a cualquier velocidad del eje, cuando ωe = 0 y el rotor gira a −ωsl) la información desaparece. Los variadores «sin sensor» de catálogo dan par nominal hasta unos pocos hercios y una precisión de velocidad que depende del deslizamiento; para el par a velocidad cero sostenido, ponen un encoder.

Si revisas firmware de FOC sin sensor generado por IA, son tres preguntas: ¿cómo arranca (dónde está la secuencia a ciegas y su umbral de transición)?, ¿qué pasa si la velocidad baja de ese umbral con el motor en marcha (una carga que frena el ventilador)?, y ¿con qué resistencia del estátor trabaja el observador (fría, o compensada con la temperatura)?

## En la mesa

La práctica enseña el arranque a ciegas y la fcem del PMSM de referencia, que es la señal de la que vive el control sin sensor. Monta el gimbal sujeto a la mesa con el inversor de referencia del capítulo 21 (el ATmega con el DRV8313 a 12 V, fuente con el límite en 0,5 A) y graba un programa que gire el vector de tensión en lazo abierto: amplitud de 1,5 V por fase y una frecuencia eléctrica que sube en rampa de 0 a 30 Hz en 2 s y se queda ahí. El rotor engancha y gira a 30/7 = 4,3 vueltas por segundo. Después, el programa pone a 0 las tres entradas EN del DRV8313: las salidas quedan en alta impedancia y el motor sigue girando por inercia, ahora como generador.

Con el osciloscopio entre las fases A y B (sonda normal: no hay nada de más de 12 V) verás, durante la marcha, el PWM troceado, y al soltar, una senoide limpia que se apaga en unas décimas de segundo, con la frecuencia y la amplitud bajando a la vez: amplitud proporcional a la velocidad, la fcem. Del pico entre fases justo al soltar y de su frecuencia sale λm:

```python
f_e = 30.0                                     # Hz eléctricos de la rampa
we = 2 * math.pi * f_e
rpm = f_e / 7 * 60
pico_fase = LAM * we                           # fcem de pico por fase
pico_ab = math.sqrt(3) * pico_fase             # entre dos terminales, en estrella
print(round(rpm), round(pico_fase, 3), round(pico_ab, 3))  # => 257 0.848 1.469
z = complex(RS, we * LQ)
# Sin carga, iq ≈ 0: |(Rs + jωL)·id + j·λm·ωe| = 1,5 V da la corriente que solo magnetiza.
a, b, c = abs(z) ** 2, 2 * we * LQ * pico_fase, pico_fase**2 - 1.5**2
i_vacio = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
iq_max = max(((1.5 * cmath.exp(1j * k / 1000) - 1j * pico_fase) / z).imag for k in range(6283))
print(round(i_vacio, 3), round(1.5 * RS * i_vacio**2, 2))  # => 0.238 0.42
print(round(iq_max, 3), round(1.5 * 7 * LAM * iq_max * 1000, 2))  # => 0.13 6.16
lam_medida = lambda pico_v, f_hz: pico_v / (math.sqrt(3) * 2 * math.pi * f_hz)
print(round(lam_medida(1.469, 30.0), 5))  # => 0.0045
```

Espera unos 1,47 V de pico entre A y B a 30 Hz al soltar, y λm = pico/(√3·2π·f). Las otras dos líneas dicen lo que cuesta girar a ciegas: sin carga, el motor toma unos 0,24 A de pico por fase que casi solo magnetizan (0,42 W en el cobre para no hacer nada), y el par máximo antes de perder el paso, con 1,5 V a 30 Hz, es de 6,2 mN·m (iq = 0,13 A). Mide también el periodo de la senoide unas décimas de segundo después: frecuencia y amplitud tienen que mantener la misma proporción, porque λm no cambia con la velocidad. Esa proporción constante es lo que usa el observador. Y lo que lo hunde: a 2 Hz eléctricos (17 rpm), la misma cuenta da 0,1 V de pico, comparables con el ruido de la sonda.

En marcha a ciegas, el motor gira, pero sin saber cuánto par tiene. Frena el rotor con suavidad apoyando la goma de borrar de un lápiz contra su lateral (nunca los dedos): con poco roce, el motor sigue; con más de esos 6 mN·m, el rotor se queda atrás del vector, pierde el paso y vibra en el sitio. Es lo que el capítulo llama arranque sin control de par. Y toca el motor tras un minuto girando en vacío: está templado, por esos 0,42 W que no hacen par.

## Avería

Montas la práctica, la rampa de arranque termina y el motor, en lugar de girar a 4,3 vueltas por segundo, vibra en el sitio y apenas avanza a tirones. Con el motor parado y el inversor desconectado, mides la resistencia entre terminales: A-B 10,1 Ω, B-C circuito abierto, A-C circuito abierto. Al girar el rotor con la mano, en el osciloscopio entre A y B ves una senoide normal; entre B y C, nada estable.

<details class="ej" markdown="1">
<summary>¿Qué está roto y por qué el motor no gira?</summary>

La fase C está abierta: un hilo del bobinado roto o, mucho más probable en un gimbal, el cable de la fase C despegado de su soldadura en la placa del motor. En estrella, la resistencia entre dos terminales es la de dos fases en serie, 2·5,0 = 10 Ω, que es lo que da A-B; cualquier medida que pase por C sale abierta. Al girar a mano, A-B ve la fcem de dos fases sanas, y C, colgada de un devanado cortado, no está unida a nada.

Con solo A y B conectadas, el motor es **monofásico**: la corriente va por un único camino y el campo que crea solo pulsa a lo largo de un eje, no gira (capítulo 11; es el mismo problema del motor de inducción monofásico del capítulo 15). Un campo pulsante es la suma de dos campos que giran en sentidos contrarios: el motor no tiene par de arranque definido y vibra. Arreglo: resoldar la fase C y repetir la medida (tres pares de terminales iguales, 10 Ω cada uno).
</details>

## Resumen

- El motor de inducción no tiene imanes: el flujo lo crea la corriente del estátor, a través del rotor, con la constante de tiempo τr = Lr/Rr' (223 ms en el motor de referencia), y gira respecto al rotor a la velocidad del deslizamiento.
- Con el eje d alineado con el flujo del rotor, el motor se comporta como uno de continua de excitación independiente: isd fija el flujo (τr·dψr/dt + ψr = Lm·isd), isq da el par (T = 1,5·p·(Lm/Lr)·ψr·isq) y el deslizamiento es ωsl = Lm·isq/(τr·ψr). En el punto nominal, 4,02 A de pico magnetizan y 9,88 A dan los 27,7 N·m.
- El FOC indirecto calcula el ángulo del flujo integrando p·ωm del encoder más el deslizamiento calculado. Da par instantáneo con el motor premagnetizado, pero depende de τr: un error del 30 % en Rr (la diferencia entre el rotor frío y caliente) da en torno a un 18 % de error de par que aparece despacio.
- El FOC directo estima el flujo: el modelo de tensión no necesita Rr ni la velocidad pero falla a baja frecuencia; el de corriente funciona parado pero necesita τr y la velocidad. Se combinan.
- El PMSM sin sensor saca el ángulo de la fcem con un observador de corriente y fcem y un PLL. Funciona muy bien a velocidad media y alta; como la fcem es λm·ωe, cualquier error de tensión fijo domina cerca de cero, y el arranque se hace a ciegas o, con saliencia, inyectando alta frecuencia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En el punto nominal, el motor de referencia toma 10,67 A de pico. Si el controlador pidiera el mismo par con el flujo al 70 % del nominal, ¿cuánta corriente tomaría? ¿Por qué no se hace siempre?</summary>

Con el flujo al 70 %, isd baja al 70 % y, para el mismo par, isq sube en la proporción inversa:

```python
isd_70 = 0.7 * ISD
isq_70 = ISQ / 0.7
print(round(isd_70, 2), round(isq_70, 2), round(math.hypot(isd_70, isq_70), 2))  # => 2.82 14.12 14.4
optimo = math.sqrt(2 * ISD * ISQ)               # isd = isq: el mínimo de |is| para un par dado
print(round(optimo / math.sqrt(2), 2), round(optimo, 2))  # => 6.31 8.92
```

Toma más corriente: 14,4 A de pico en lugar de 10,67. El par es proporcional al producto isd·isq, y para un producto fijo el módulo √(isd² + isq²) es mínimo cuando los dos son iguales: 6,31 A cada uno, 8,92 A de pico. En el punto nominal el motor ya trabaja con más isq que isd; bajar el flujo lo aleja del mínimo. ¿Y por qué no se iguala isd con isq, subiendo el flujo? Porque isd = 6,31 A daría un flujo un 57 % por encima del nominal: el hierro se satura mucho antes y las pérdidas en él crecen con el cuadrado del flujo. Lo que sí hacen los variadores es **bajar** el flujo con poca carga (con poco par, isq es pequeña y sobra flujo): ahorra pérdidas en el hierro y corriente magnetizante, a cambio de una respuesta de par más lenta, porque recuperar el flujo cuesta τr.
</details>

<details class="ej" markdown="1">
<summary>2. Tu variador con IFOC lleva horas moviendo una bobinadora y el operario se queja de que, en caliente, el material sale más tenso que por la mañana. ¿Qué parámetro sospechas, en qué sentido está mal y cómo lo compruebas sin desmontar nada?</summary>

La tensión del material la fija el par. Más tensión en caliente es **más par** del pedido, y con la simulación del capítulo eso es el rotor más resistente de lo que cree el controlador (k = 1,3 daba 32,8 N·m para una consigna de 27,7). La τr del variador es la de la puesta en marcha, con el motor frío; en caliente la τr real es menor.

Para comprobarlo: la mayoría de los variadores muestran el flujo estimado o la corriente magnetizante y la de par. Con el motor caliente, isd e isq no cambian (las consignas son las mismas), pero el deslizamiento real sí: mide la velocidad del eje con un tacómetro y compárala con la frecuencia que da el variador, y verás un deslizamiento mayor del que el controlador calcula (ωsl real = isq/(τr real·isd), un 30 % mayor). La solución es activar la adaptación térmica de τr del variador (o un sensor de temperatura del bobinado con su compensación), o repetir el *autotuning* en caliente y aceptar el error en frío; en una bobinadora, además, se cierra un lazo de tensión con una célula de carga, que corrige cualquier error de par.
</details>

<details class="ej" markdown="1">
<summary>3. Un ventilador de techo con PMSM sin sensor arranca bien, pero si alguien lo frena con la mano hasta casi pararlo, se queda vibrando y no vuelve a girar hasta que se apaga y se enciende. Explica qué pasa en el firmware y propón el arreglo.</summary>

Al frenarlo, la velocidad baja por debajo del umbral en el que el observador de fcem es fiable. La fcem es λm·ωe: casi parado, el error de tensión fijo del inversor y de los sensores domina, el error de ángulo pasa de 90°, el par cambia de signo y el PLL se desengancha (en la simulación del capítulo, por debajo de unos 12 rad/s eléctricos). El controlador sigue aplicando tensión en unos ejes que ya no tienen nada que ver con el rotor: el campo da tirones al rotor hacia un lado y hacia otro, y vibra. El firmware solo pasa por la secuencia de arranque a ciegas al encender, y nunca vuelve a ella.

El arreglo es detectar la pérdida de enganche y volver a arrancar: si |ê| baja de lo que corresponde a la velocidad mínima de trabajo (λm·ωe,min), si la velocidad estimada baja de ese umbral, o si la innovación del observador crece, el firmware apaga, espera a que el rotor se pare (o lo frena con una corriente continua), y repite el arranque a ciegas. Los controladores comerciales de ventilador lo hacen así, con un número máximo de intentos antes de dar fallo. Y conviene que el umbral de vuelta al arranque esté por debajo del de transición al observador, con histéresis, para que no oscile entre los dos modos.
</details>
