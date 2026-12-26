# Diafonía y pares diferenciales

Dos pistas que van juntas no son independientes. Cada flanco de una empuja corriente a la otra a través de la capacidad que hay entre ellas, e induce tensión en ella a través del campo magnético que comparten. A eso se le llama **diafonía** (*crosstalk*): la pista que conmuta es la **agresora** y la que recibe el ruido, la **víctima**. En una placa con un microcontrolador lento casi nunca molesta; en un bus rápido, entre una pista de reloj y la entrada de un ADC, o en un cable plano largo, puede ser la diferencia entre una placa que funciona y una que falla «de vez en cuando».

Este capítulo calcula la capacidad y la inductancia mutuas de dos microstrips del apilado de referencia con un **resolvedor de campo** de unas treinta líneas de Python, explica por qué la diafonía tiene dos caras, la del extremo cercano (**NEXT**) y la del lejano (**FEXT**), las comprueba con ngspice, y saca de ahí la regla **3W** y lo que hace la altura del plano. La segunda mitad usa lo mismo al revés: si dos pistas están acopladas, se puede aprovechar el acoplamiento para mandar una señal por las dos con signos opuestos. Es un **par diferencial**, y es como funcionan USB y RS-485.

## Dos mecanismos

Mira el corte de dos microstrips vecinas. Entre ellas hay una capacidad mutua `Cm`: cuando la tensión de la agresora sube deprisa, por `Cm` pasa una corriente `Cm·dV/dt` hacia la víctima. Y la corriente de la agresora crea un campo magnético que rodea a la pista; parte de ese flujo abraza también a la víctima y a su retorno, y eso es una inductancia mutua `Lm`: cuando la corriente de la agresora cambia, en la víctima aparece una tensión `Lm·dI/dt`.

![Corte de dos microstrips sobre el plano de masa del apilado de referencia, con el prepreg entre las pistas y el plano. A la izquierda, la pista agresora; a la derecha, la víctima. Cada pista tiene una capacidad C al plano, dibujada como un condensador vertical, y entre las dos pistas hay una capacidad mutua Cm, dibujada como un condensador horizontal. Sobre la agresora, tres semicircunferencias representan su campo magnético; las más grandes llegan hasta la víctima, y una nota dice que parte del flujo rodea a la víctima: es la inductancia mutua Lm. Al pie: el dV/dt de la agresora empuja corriente por Cm y su dI/dt induce tensión por Lm.](figures/14-coupling-section.svg "Las dos formas de acoplarse: capacidad mutua e inductancia mutua")

Los dos mecanismos actúan a la vez y a lo largo de toda la pista, y lo interesante es cómo se suman: la corriente capacitiva se reparte a partes iguales hacia los dos extremos de la víctima, mientras que la tensión inductiva empuja corriente **hacia atrás**, hacia el extremo donde está el emisor de la agresora. Hacia atrás, los dos efectos se suman; hacia delante, se restan. Para ver cuánto pesa cada uno hacen falta `Cm` y `Lm`, y no hay una fórmula sencilla para ellas: hay que resolver el campo.

## Un resolvedor de campo en treinta líneas

Las capacidades de un conjunto de conductores salen de resolver la **ecuación de Laplace** en el corte: el potencial en cada punto del dieléctrico es la media de los de alrededor, ponderada con la permitividad de cada lado. El método más sencillo es el de **diferencias finitas**: se cubre el corte con una malla de celdas cuadradas, se fija el potencial en los conductores (1 V en la pista excitada, 0 V en el plano y en las paredes de una caja lejana) y se repite el promedio hasta que deja de cambiar. Con el potencial resuelto, la energía almacenada da la capacidad: `C = 2W/V²`.

Dos trucos lo hacen manejable en Python puro. El primero es la **simetría**: con dos pistas iguales, basta con resolver media caja, con un espejo en el eje. Si en el eje se pide que el potencial no cambie al cruzarlo, se obtiene el **modo par** (las dos pistas a 1 V); si se fija a 0 V, el **modo impar** (una a +1 V y la otra a −1 V). El segundo es la **extrapolación de Richardson**: la arista de una pista sin espesor concentra el campo y el error de la malla baja más o menos en proporción al tamaño de la celda, así que con dos mallas (50 y 25 µm) se puede estimar el valor con celda nula, `2·C(25 µm) − C(50 µm)`. Y la inductancia no hace falta calcularla aparte: en un medio sin materiales magnéticos, la matriz de inductancias es la inversa de la de capacidades **sin dieléctrico**, dividida por `c²`.

```python
import math

E0, C0 = 8.854e-12, 299_792_458

def capacidad(w, gap, h, er, impar=False, celda=25e-6, ancho=2.5e-3, alto=1.5e-3):
    """Capacidad (F/m) de una pista; gap=None: pista sola. Media caja con espejo en x = 0."""
    nx, ny, nh = round(ancho / celda), round(alto / celda), round(h / celda)
    sola = gap is None
    i0, i1 = (0, round(w / 2 / celda)) if sola else (round(gap / 2 / celda), round((gap / 2 + w) / celda))
    eps = [er if j < nh else 1.0 for j in range(ny)]  # permitividad de cada fila de celdas
    v = [[0.0] * (nx + 1) for _ in range(ny + 1)]
    fijo = [[j in (0, ny) or i == nx or (impar and i == 0) for i in range(nx + 1)] for j in range(ny + 1)]
    for i in range(i0, i1 + 1):
        v[nh][i], fijo[nh][i] = 1.0, True
    for _ in range(5000):  # sobrerrelajación sucesiva
        cambio = 0.0
        for j in range(1, ny):
            ea, eb = eps[j], eps[j - 1]
            em = (ea + eb) / 2
            fila, arriba, abajo, fj = v[j], v[j + 1], v[j - 1], fijo[j]
            for i in range(nx):
                if not fj[i]:
                    izq = fila[i - 1] if i else fila[1]  # espejo: modo par
                    nuevo = (em * (izq + fila[i + 1]) + ea * arriba[i] + eb * abajo[i]) / (2 * em + ea + eb)
                    d = nuevo - fila[i]
                    fila[i] += 1.9 * d
                    cambio = max(cambio, abs(d))
        if cambio < 1e-7:
            break
    energia = 0.0  # suma de ε·(ΔV)² en cada arista de la malla
    for j in range(ny + 1):
        for i in range(nx + 1):
            if i < nx:
                e = (eps[j - 1] + eps[j]) / 2 if 0 < j < ny else eps[min(j, ny - 1)]
                energia += e * (v[j][i + 1] - v[j][i]) ** 2
            if j < ny:
                energia += eps[j] * (v[j + 1][i] - v[j][i]) ** 2 * (0.5 if i == 0 else 1)
    return E0 * energia * (2 if sola else 1)

def richardson(f):
    return 2 * f(25e-6) - f(50e-6)

def pista(w, gap, h, er, impar=False):
    """Capacidad con dieléctrico y sin él, extrapoladas a celda nula."""
    c = richardson(lambda cel: capacidad(w, gap, h, er, impar, cel))
    c_aire = richardson(lambda cel: capacidad(w, gap, h, 1.0, impar, cel))
    return c, c_aire

def impedancia(c, c_aire):
    return 1 / (C0 * math.sqrt(c * c_aire))

c, c_aire = pista(0.4e-3, None, 0.2e-3, 4.4)
print(round(impedancia(c, c_aire), 1), "ohmios;", round(c / c_aire, 2))  # => 48.1 ohmios; 3.29
```

Para una pista sola de 0,4 mm sin espesor sobre el prepreg de 0,2 mm, el resolvedor da 48,1 Ω y una permitividad efectiva de 3,29; la fórmula de Hammerstad y Jensen del capítulo 13 da 48,7 Ω y 3,34 para la misma pista. Un 1,3 % de diferencia, que viene de la malla y de la caja cerrada (sus paredes están a 2,5 mm y 1,5 mm, y acercan un poco la masa). Para calcular acoplamientos, que son cocientes entre capacidades parecidas, sobra.

Ahora, el par. Con 0,4 mm de anchura y 0,4 mm de separación entre bordes, los dos modos, y de ellos los coeficientes de acoplamiento capacitivo `kC = Cm/C` e inductivo `kL = Lm/L`:

```python
def acoplamiento(w, gap, h, er=4.4):
    c_par, a_par = pista(w, gap, h, er)
    c_imp, a_imp = pista(w, gap, h, er, impar=True)
    kc = (c_imp - c_par) / (c_imp + c_par)
    kl = (a_imp - a_par) / (a_imp + a_par)
    return impedancia(c_par, a_par), impedancia(c_imp, a_imp), kc, kl, (c_par, c_imp, a_par, a_imp)

z_par, z_imp, kc, kl, capas = acoplamiento(0.4e-3, 0.4e-3, 0.2e-3)
print(round(z_par, 1), round(z_imp, 1), round(kc, 3), round(kl, 3))  # => 50.4 45.8 0.026 0.071
```

El acoplamiento inductivo es casi tres veces el capacitivo. No es casualidad: en una microstrip, el campo eléctrico que une las dos pistas pasa en buena parte por el **aire**, donde la permitividad es baja, mientras que el campo magnético no distingue entre el aire y el FR-4. En una stripline, con todo el campo en el mismo material, los dos coeficientes son iguales.

## NEXT y FEXT

Sigue el flanco de la agresora mientras recorre la pista. En cada tramo por el que pasa, inyecta en la víctima un poco de corriente capacitiva y un poco de tensión inductiva. Lo que viaja **hacia atrás** por la víctima llega al extremo cercano en momentos sucesivos, a medida que el flanco avanza: el resultado es una meseta que dura **dos veces el retardo** de la pista (lo que tarda el flanco en llegar al final más lo que tarda lo inyectado allí en volver). Es la **NEXT** (*near-end crosstalk*), y su altura no depende de la longitud, una vez que la pista es más larga que medio flanco:

`Kb = (kC + kL)/4`

Lo que viaja **hacia delante** lo hace a la misma velocidad que el flanco que lo genera, así que todo lo inyectado a lo largo de la pista llega a la vez al extremo lejano, sumado, con la forma de la derivada del flanco. Es la **FEXT** (*far-end crosstalk*), y crece con la longitud:

`FEXT = (kC − kL)/2 · (td/tr) · V`

En una microstrip, `kL > kC` y la FEXT es **negativa**: un pulso hacia abajo cuando la agresora sube. En una stripline, `kC = kL` y la FEXT desaparece.

![Esquema en planta de dos pistas paralelas. Arriba, la agresora, excitada por un flanco a la izquierda y terminada con 50 Ω a masa a la derecha; una flecha indica que el flanco avanza hacia la derecha. Debajo, la víctima, terminada con 50 Ω a masa en los dos extremos. Bajo el extremo cercano, a la izquierda, la forma de la NEXT: una meseta positiva de altura Kb·V que dura dos veces el retardo td. Bajo el extremo lejano, a la derecha, la forma de la FEXT: un pulso estrecho, de la anchura del flanco, que llega al cabo de td y crece con la longitud; en una microstrip es negativo.](figures/14-next-fext.svg "La NEXT es una meseta de dos retardos; la FEXT, un pulso al cabo de un retardo")

Para la pareja anterior, con 10 cm de pista, un emisor de 3,3 V con 50 Ω y flancos de 1 ns (la tensión que viaja por la agresora es la mitad, unos 1,63 V):

```python
kb = (kc + kl) / 4
e_media = (capas[0] + capas[1]) / (capas[2] + capas[3])  # εeff media de los dos modos
td = 0.1 * math.sqrt(e_media) / C0
v_inc = 1.63
print(round(kb * 100, 2), "%;", round(kb * v_inc * 1000), "mV de NEXT")  # => 2.42 %; 40 mV de NEXT
print(round(td * 1e9, 2), "ns;", round((kc - kl) / 2 * td / 1e-9 * v_inc * 1000), "mV de FEXT")  # => 0.6 ns; -23 mV de FEXT
```

Para la simulación, ngspice tiene un elemento de **líneas acopladas**, `CPL`, que recibe las matrices de inductancias y capacidades por unidad de longitud. Salen de las capacidades de los dos modos: la propia es su media y la mutua, la mitad de su diferencia; la de inductancias es la inversa de la del aire entre `c²`:

```python
c_par, c_imp, a_par, a_imp = capas
c11, c12 = (c_par + c_imp) / 2, -(c_imp - c_par) / 2
a11, a12 = (a_par + a_imp) / 2, -(a_imp - a_par) / 2
det = a11**2 - a12**2
l11, l12 = a11 / (C0**2 * det), -a12 / (C0**2 * det)
print(f"L={l11:.4g} {l12:.4g} C={c11:.4g} {c12:.4g}")  # => L=2.909e-07 2.076e-08 C=1.258e-10 -3.218e-12
```

```spice
Diafonia entre dos microstrips de 10 cm del apilado de referencia
Vg g 0 pulse(0 3.3 1n 1n 1n 20n 50n)
Rg g a1 50
Rfin a2 0 50
Rcerca v1 0 50
Rlejos v2 0 50
* entradas: agresora a1, victima v1; salidas: a2 y v2
P1 a1 v1 0 a2 v2 0 par len=0.1
.model par cpl R=1m 0 1m G=0 0 0 L=2.909e-7 2.076e-8 2.909e-7 C=1.258e-10 -3.218e-12 1.258e-10 length=0.1
.control
tran 2p 8n
meas tran next max v(v1)
meas tran fext min v(v2)
print next  $ => 40 mV ±3 %
print fext  $ => -23,6 mV ±3 %
.endc
.end
```

La simulación da 40 mV de NEXT y −23,6 mV de FEXT, a un 3 % de las fórmulas. En una entrada digital de 3,3 V, 40 mV no son nada. Pero cambia el escenario: si la víctima es la entrada de un ADC de 10 bits con una referencia de 3,3 V, un escalón de su resolución son 3,2 mV y 40 mV son doce escalones; si la agresora es un bus de ocho bits que conmuta a la vez y la víctima pasa junto a todos, los acoplamientos se suman; y si la pista mide 50 cm, la FEXT pasa de −23 mV a −113 mV.

## La regla 3W y la altura del plano

La regla práctica más citada para la diafonía es la **regla 3W**: la distancia entre los **centros** de dos pistas, al menos tres veces su anchura; es decir, una separación entre bordes de dos anchuras. Con el resolvedor:

```python
for gap in (0.4e-3, 0.8e-3, 1.2e-3):
    _, _, kc_g, kl_g, _ = acoplamiento(0.4e-3, gap, 0.2e-3)
    print(round(gap * 1e3, 1), "mm:", round((kc_g + kl_g) / 4 * 100, 2), "%")
kb_3w = sum(acoplamiento(0.4e-3, 0.8e-3, 0.2e-3)[2:4]) / 4
print(round(kb_3w * 100, 2), "% con la regla 3W")  # => 0.73 % con la regla 3W
```

De 2,4 % con las pistas a una anchura a 0,73 % con la regla 3W y 0,28 % a tres anchuras: el acoplamiento cae muy deprisa con la distancia, más o menos con su cuadrado. La regla 3W no tiene nada de mágico; es el punto donde la NEXT baja de un 1 % con el plano tan cerca como en el apilado de referencia. Lo que de verdad importa no es la anchura sino la relación entre la separación y la **altura del plano**: con el plano lejos, los campos de las dos pistas se extienden más y se solapan más. El ejercicio 2 lo calcula con el prepreg del doble de grosor. Por eso una placa de dos capas, con el plano a 1,53 mm, tiene mucha más diafonía que una de cuatro con las mismas pistas, y por eso una pista que pasa sobre una ranura del plano (capítulo 9), lejos de su retorno, se acopla con todo lo que tenga cerca.

Otras medidas que ayudan, por orden de eficacia: acortar el tramo en paralelo (la FEXT es proporcional a él), poner las pistas sensibles en otra capa con un plano en medio, frenar los flancos de la agresora (con una resistencia serie, capítulo 13) y, en último lugar, las **pistas de guarda**, pistas de masa entre la agresora y la víctima, que solo funcionan bien si están unidas al plano con vías a intervalos mucho más cortos que la longitud crítica.

## Pares diferenciales

Hasta aquí, el acoplamiento ha sido el enemigo. Ahora úsalo a propósito: manda la señal por dos pistas a la vez, una con `+V/2` y otra con `−V/2`, y que el receptor mire solo la **diferencia**. Es un **par diferencial**. Cualquier ruido que llegue igual a las dos pistas (un campo externo, una diferencia de masa entre emisor y receptor, la diafonía de una agresora lejana) es **modo común**, y el receptor lo resta. La señal, en cambio, es **modo diferencial**, y es justo el modo impar del resolvedor.

![Dos cortes de un par de microstrips sobre el plano. A la izquierda, el modo diferencial o impar: una pista a +V/2 con su corriente saliendo del papel y la otra a −V/2 con la corriente entrando; las corrientes van en sentidos opuestos. A la derecha, el modo común o par: las dos pistas a +V/2 con las corrientes en el mismo sentido.](figures/14-diff-modes.svg "Modo diferencial (la señal) y modo común (lo que el receptor rechaza)")

La impedancia que ve una señal diferencial es la de las dos pistas en serie, cada una en modo impar: `Zdiff = 2·Zimpar`. La que ve el modo común, las dos en paralelo en modo par: `Zcm = Zpar/2`. Para el par de 0,4 mm con 0,4 mm de separación:

```python
print(round(2 * z_imp, 1), "ohmios diferenciales;", round(z_par / 2, 1), "en modo común")  # => 91.5 ohmios diferenciales; 25.2 en modo común
```

Unos 91 Ω diferenciales, con pistas sin espesor; con los 35 µm de cobre del apilado, uno o dos ohmios menos. Es casi exactamente lo que pide USB, como enseguida veremos. Las reglas de trazado de un par salen de que la señal es la **diferencia**:

- **Juntas todo el camino**: la impedancia diferencial depende de la separación. Si las pistas se separan para rodear una vía o un pad, la impedancia cambia en ese tramo y hay un reflejo.
- **La misma longitud**: si una pista es más larga, su mitad de la señal llega tarde, y durante ese desfase (el *skew*) la diferencia no es limpia y parte de la señal se convierte en modo común, que radia (capítulo 17). La tolerancia depende del flanco; para USB *full speed* es enorme:

```python
desfase_ps = 5 * 5.95                    # 5 mm de diferencia de longitud en la microstrip
print(round(desfase_ps), "ps frente a", 4000, "ps del flanco más rápido")  # => 30 ps frente a 4000 ps del flanco más rápido
```

- **Sobre un plano continuo**: en un par débilmente acoplado como este (`kL` de un 7 %), cada pista sigue teniendo su retorno en el plano, justo debajo. Que la corriente diferencial «vuelva por la otra pista» solo es verdad en pares muy acoplados, y aun así el modo común vuelve por el plano. Una ranura bajo un par diferencial es tan mala como bajo una pista sola.

## USB y RS-485

**USB 2.0** usa un par diferencial, D+ y D−. Según la especificación USB 2.0, el cable tiene una impedancia diferencial de 90 Ω ±15 %, con un retardo máximo de 26 ns de un extremo a otro, y en *full speed* (12 Mbit/s, la velocidad del CH340C de la placa del capítulo 15, según su hoja de datos de WCH) los flancos del emisor están entre 4 y 20 ns. Con 4 ns, la longitud crítica es de unos 11 cm (capítulo 12): las pistas desde el conector USB-C hasta el CH340C, de un par de centímetros, no son líneas de transmisión, y no hace falta pedir al fabricante impedancia controlada. Aun así se trazan como un par de unos 90 Ω, juntas y de la misma longitud, porque no cuesta nada, porque el cable sí es una línea y porque la misma placa, con un conversor *high speed* (480 Mbit/s, flancos de cientos de picosegundos), lo necesitaría de verdad. La hoja de datos del CH340C pide conectar UD+ y UD− directamente al bus, **sin** resistencias en serie: las lleva dentro, igual que la resistencia que indica al host que es un dispositivo *full speed*.

**RS-485** es el bus diferencial de la industria: muchos nodos colgados de un único par trenzado de cientos de metros. Según la guía de diseño de Texas Instruments (*The RS-485 Design Guide*, SLLA272), el estándar exige al emisor al menos 1,5 V diferenciales sobre una carga de 54 Ω, el receptor tiene que distinguir 200 mV, el modo común puede ir de −7 a +12 V, caben 32 cargas unidad (cada una, unos 12 kΩ), el cable recomendado es de 120 Ω y se termina con una resistencia de 120 Ω **en cada extremo** del tronco, porque cualquier nodo puede emitir. Los ramales hasta cada nodo tienen que ser cortos: la guía da como límite una décima parte de la distancia que recorre la señal durante el flanco del emisor:

```python
def ramal_max_m(tr, factor_velocidad=0.78):
    return tr / 10 * factor_velocidad * C0

print([round(ramal_max_m(tr), 1) for tr in (100e-9, 500e-9)])  # => [2.3, 11.7]
```

Con un emisor de flancos de 100 ns, ramales de 2 m; con uno de 500 ns, de casi 12 m. Por eso los transceptores lentos (con flancos limitados a propósito) son los preferidos cuando la velocidad no hace falta: permiten cables más largos, ramales más largos y menos emisiones. La simulación de 100 m de par trenzado (unos 427 ns de retardo con el factor de velocidad de 0,78 de la guía) con un emisor de flancos de 100 ns, modelado como una fuente de ±4 V con 30 Ω en total (una **hipótesis**: el estándar solo fija el mínimo), y tres formas de terminarlo:

```spice
RS-485: cien metros de par trenzado de 120 ohmios
.subckt BUS d params: rcerca=1meg rlejos=1meg
Rd d a 30
Rc a 0 {rcerca}
T1 a 0 b 0 Z0=120 TD=427n
Rl b 0 {rlejos}
.ends BUS
Vd d 0 pulse(-4 4 0 100n 100n 900n 2u)
X1 d BUS
X2 d BUS rlejos=120
X3 d BUS rcerca=120 rlejos=120
.control
tran 1n 4u
meas tran pico_sin max v(x1.b) from=400n to=1.5u
meas tran pico_lejos max v(x2.b) from=400n to=1.5u
meas tran pico_dos max v(x3.b) from=400n to=1.5u
print pico_sin  $ => 8,80 V
print pico_lejos  $ => 3,20 V
print pico_dos  $ => 2,67 V
.endc
.end
```

El modelo trata el par como una línea respecto a una referencia, con la señal diferencial como su tensión: el modo común no interesa aquí. Sin terminar, el receptor lejano ve un pico de 8,8 V y una escalera que tarda varios microsegundos en asentarse; terminado en el extremo lejano, 3,2 V limpios; terminado en los dos, 2,67 V limpios. Con un solo emisor en un extremo bastaría con terminar el otro, pero en un bus cada nodo emite por turnos, y cada extremo tiene que estar terminado para el que emite desde el otro lado.

## En la mesa

Necesitas un cable plano de varios hilos (de los de conectores IDC) de unos 2 m, el generador de 50 Ω, el osciloscopio de dos canales y resistencias de 100 Ω. La impedancia de dos hilos vecinos de un cable plano es del orden de 100 Ω, pero no la conocemos con precisión, y por eso las medidas de esta práctica son de **tiempos**, que sí se pueden predecir.

1. Mide primero el retardo del cable con el método del capítulo 12: un hilo como señal, el vecino como masa, extremo abierto. Anota `td`.
2. Monta la agresora: hilo 1 con el generador en un extremo y 100 Ω en el otro, hilo 2 como su masa. La víctima es el hilo 3, con 100 Ω en cada extremo hacia el hilo 2.
3. Con una onda cuadrada de 1 MHz y los flancos más rápidos del generador, mide la víctima en el extremo cercano (canal 1) y en el lejano (canal 2), disparando en el flanco de la agresora.
4. Repite usando como víctima el hilo 5, con el 4 unido a masa en los dos extremos: hay un hilo de masa entre agresora y víctima.

| Medida | Lo esperado | De dónde sale |
|---|---|---|
| Duración de la NEXT (canal 1) | 2·td: unos 20 ns si `td` es de unos 10 ns | la teoría de este capítulo |
| Llegada de la FEXT (canal 2) | al cabo de `td`, con la anchura del flanco | ídem |
| Signo de la FEXT | probablemente negativo (`kL > kC`, como en la microstrip) | ídem; depende del aislante del cable |
| Con un hilo de masa en medio | NEXT y FEXT mucho menores | el acoplamiento cae con la distancia y la masa intermedia recoge el campo |

Las amplitudes dependen de la geometría del cable y no tenemos sus `kC` y `kL`; lo que puedes hacer es calcularlos al revés: de la meseta de NEXT sale `kC + kL`, y de la FEXT, con el flanco y el retardo medidos, `kC − kL`.

## Avería

Un bus RS-485 de 100 m con transceptores de flancos rápidos funciona sin un error a 9600 baudios. Al subirlo a 1 Mbaud, el nodo del extremo lejano recibe tramas corruptas. Con el osciloscopio en modo diferencial (o restando dos canales) en ese nodo:

- Cada flanco llega con un pico de casi 9 V diferenciales.
- Después del pico, la tensión baja y vuelve a subir en escalones de unos 850 ns, que no se asientan antes del siguiente bit.
- A 9600 baudios se ven los mismos escalones, pero al cabo de unos microsegundos la tensión queda estable el resto del bit.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

El bus **no está terminado**. Los escalones de unos 850 ns son el ida y vuelta de la onda en el cable:

```python
print(round(2 * 100 / (0.78 * C0) * 1e9), "ns")  # => 855 ns
```

Es la simulación sin terminar de la sección anterior: el extremo abierto duplica la onda (el pico de 8,8 V) y el emisor, con su resistencia baja, la devuelve con el signo cambiado, una y otra vez. A 9600 baudios un bit dura unos 104 µs y la escalera se ha asentado mucho antes del instante en que el receptor muestrea; a 1 Mbaud, un bit dura 1 µs, poco más que un ida y vuelta, y el receptor muestrea en mitad de la escalera.

La solución son las dos resistencias de 120 Ω, una en cada extremo del tronco (y en ningún nodo intermedio: tres o más terminaciones bajan la carga por debajo de los 54 Ω del estándar). Es frecuente que las placas lleven la terminación con un puente o un interruptor, para activarla solo en los nodos de los extremos, y que la avería sea un puente sin poner. Lo que no hay que hacer es bajar la velocidad «porque así funciona»: el mismo bus sin terminar es también mucho más sensible al ruido de modo común y a las reflexiones de los ramales.
</details>

## Resumen

- La diafonía tiene dos mecanismos: la capacidad mutua (`Cm·dV/dt`) y la inductancia mutua (`Lm·dI/dt`), con coeficientes `kC = Cm/C` y `kL = Lm/L`.
- Se calculan resolviendo la ecuación de Laplace en el corte: con un resolvedor de diferencias finitas, simetría y extrapolación de Richardson, una microstrip sale a un 1,3 % de Hammerstad y Jensen. La inductancia sale de la capacidad sin dieléctrico.
- Hacia el extremo cercano los dos efectos se suman: la **NEXT** es una meseta de altura `(kC + kL)/4` que dura dos retardos y no crece con la longitud. Hacia el lejano se restan: la **FEXT** es un pulso de `(kC − kL)/2 · td/tr`, que crece con la longitud y en una microstrip es negativo. En una stripline, la FEXT desaparece.
- Dos microstrips de 0,4 mm separadas 0,4 mm en el apilado de referencia tienen un 2,4 % de NEXT; con la regla 3W, un 0,73 %. Lo que manda es la separación frente a la altura del plano.
- En un par diferencial, la señal es el modo impar y el ruido común se rechaza. `Zdiff = 2·Zimpar`: el par de 0,4 mm con 0,4 mm de separación da unos 90 Ω. Las pistas van juntas, de la misma longitud y sobre un plano continuo.
- USB 2.0: cable de 90 Ω ±15 %, flancos *full speed* de 4 a 20 ns; las pistas cortas de una placa no son líneas, pero se trazan como par. RS-485: 120 Ω, terminado en los dos extremos del tronco, receptores de ±200 mV y ramales cortos según el flanco del emisor.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué la NEXT no crece con la longitud de la pista y la FEXT sí?</summary>

Porque llegan al extremo de forma distinta. Lo que se inyecta hacia atrás viaja en sentido contrario al flanco: lo inyectado en el primer milímetro llega enseguida, lo del último llega dos retardos después, y en cada instante el extremo cercano solo recibe lo inyectado en un tramo de longitud fija (el que recorre el flanco en ese tiempo). Una pista más larga alarga la meseta, pero no la sube. Lo que se inyecta hacia delante viaja **con** el flanco, a su misma velocidad: todo lo inyectado a lo largo de la pista se va sumando y llega a la vez. Cuanta más pista, más se suma. Con la pareja del capítulo:

```python
for largo in (0.05, 0.1, 0.5):
    td_l = largo * math.sqrt(e_media) / C0
    print(largo, round((kc - kl) / 2 * td_l / 1e-9 * 1.63 * 1000), "mV")
print(round((kc - kl) / 2 * 5 * td / 1e-9 * 1.63 * 1000), "mV con 50 cm")  # => -113 mV con 50 cm
```

La FEXT tampoco crece sin límite: cuando se hace comparable a la señal, el modelo de acoplamiento débil deja de valer.
</details>

<details class="ej" markdown="1">
<summary>2. Calcula la NEXT del par de 0,4 mm separado 0,4 mm si el prepreg fuera de 0,4 mm en lugar de 0,2 mm.</summary>

Con el resolvedor, cambiando solo la altura:

```python
kb_alto = sum(acoplamiento(0.4e-3, 0.4e-3, 0.4e-3)[2:4]) / 4
print(round(kb_alto * 100, 1), "%")  # => 5.8 %
```

Del 2,4 % al 5,8 %: más del doble, sin tocar las pistas. Con el plano más lejos, el campo de la agresora se abre y abraza más a la víctima. (La caja del resolvedor, de 1,5 mm de alto, empieza a quedarse justa con un prepreg de 0,4 mm; el resultado es una buena estimación, no un valor de fabricación.) Es el argumento de fondo para usar un prepreg fino entre la capa de señal y su plano, como el del apilado de referencia, y para no trazar buses rápidos en una placa de dos capas sin un plano justo debajo.
</details>

<details class="ej" markdown="1">
<summary>3. Revisas el layout de una placa con un ATmega que lee un sensor analógico por ADC0. La pista del sensor, de 6 cm, va en paralelo a la de SCK del bus SPI, a 0,2 mm, en la cara superior de una placa de cuatro capas. Las lecturas del ADC tienen ruido que desaparece cuando el SPI está parado. ¿Qué cambiarías?</summary>

La pista del ADC es una víctima de alta impedancia y SCK, una agresora con flancos rápidos en cada ciclo. A 0,2 mm (media anchura de separación), el acoplamiento es mayor que el 2,4 % del ejemplo; la NEXT y la FEXT caen sobre una entrada que, si el ADC está muestreando durante un flanco de SCK, convierte ese pico en lectura. Por orden:

1. **Separar** las pistas: a la regla 3W o más, y no en paralelo; si tienen que cruzarse, en ángulo recto.
2. **No convertir mientras el SPI conmuta**: es lo que recomienda la hoja de datos del ATmega328P en sus técnicas para reducir el ruido del ADC (no conmutar las salidas digitales durante una conversión, y usar el modo de reducción de ruido del ADC).
3. Un **filtro RC** en la entrada del ADC, junto al pin (capítulo 20), que también limita el ancho de banda del sensor.

Lo que no conviene es meter una pista de guarda entre las dos sin vías a masa frecuentes: una guarda flotante o mal unida puede acoplar más de lo que protege.
</details>
