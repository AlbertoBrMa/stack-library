# Cargadores

Cargar una batería parece lo contrario de descargarla: empujar corriente al revés. Lo es, pero con una diferencia que lo cambia todo: al descargar, la propia celda limita lo que pasa (cuando se vacía, la tensión cae y el aparato se apaga); al cargar, es el cargador el que tiene que saber **cuándo parar**. Si no para, la energía que sigue entrando ya no se guarda: calienta, descompone el electrolito y, en una celda de litio, puede acabar en la fuga térmica del capítulo 23.

En este capítulo verás el método con que se carga casi todo el litio del mundo, corriente constante y luego tensión constante (**CC/CV**), simulado con el modelo de celda del capítulo 23; qué hace por dentro el TP4056, el chip de los módulos de carga baratos; cómo se detecta el final en cada química (la NiMH, con un truco de la propia curva); por qué una batería de varias celdas en serie necesita **balanceo**; y qué corriente puede pedir un cargador a un puerto USB sin que nadie se queme. El cargador del proyecto final (capítulo 28) usa todo esto con el ATmega.

## Corriente constante y luego tensión constante

Si conectaras una celda de ion de litio descargada (3,3 V) directamente a una fuente de 4,2 V, la corriente sería `(4,2 − 3,3) / R_interna`: decenas de amperios, limitados solo por unos pocos miliohmios. Así que la primera fase **limita la corriente**: el cargador da una corriente fija (la que la hoja admite, 0,5C para la NCR18650B) y deja que la tensión suba sola mientras la celda se llena. Esa es la fase **CC**.

Cuando la tensión en bornes llega al máximo de la química (4,20 V para el ion de litio, 3,6 V para la LFP de A123), el cargador cambia de papel: **mantiene la tensión** y deja que la corriente baje. ¿Por qué baja? Porque la tensión en bornes durante la carga es la tensión en vacío **más** la caída en la resistencia interna y en la polarización (capítulo 23). Cuando la tensión en bornes llega a 4,20 V con 1,6 A, la tensión en vacío todavía está por debajo; la celda no está llena. En la fase **CV**, la corriente cae a medida que la tensión en vacío se acerca a 4,20 V, y el cargador termina cuando la corriente baja de un umbral (65 mA para la NCR18650B según su hoja; la décima parte de la corriente de carga en muchos chips, el «C/10»).

![Gráfica de una carga CC/CV del modelo de ion de litio frente al tiempo, de 0 a 150 minutos. En la fase CC, la corriente se mantiene en 1,625 A y la tensión en bornes sube desde unos 3,4 V hasta 4,20 V, a la que llega hacia los 110 minutos. En la fase CV, la tensión se queda fija en 4,20 V y la corriente baja de forma exponencial hasta los 65 mA, donde termina la carga. Una tercera curva, el estado de carga, sube casi en línea recta durante la fase CC hasta alrededor del 93 % y se curva hasta el 100 % durante la fase CV, que termina hacia los 135 minutos.](figures/24-cc-cv.svg "Carga CC/CV con el modelo del capítulo 23: la corriente manda hasta 4,2 V; luego manda la tensión y la corriente se apaga sola")

El modelo del capítulo 23, repetido aquí (los ejemplos de cada capítulo se ejecutan por separado), con un cargador CC/CV ideal: en CC, la corriente es fija; en CV, es la que deja los bornes exactamente a la tensión de consigna.

```python
SOC = [0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1]
OCV = {
    "nimh": [1.00, 1.15, 1.20, 1.23, 1.25, 1.26, 1.27, 1.28, 1.29, 1.31, 1.34, 1.37, 1.42],
    "liion": [2.50, 3.30, 3.45, 3.55, 3.62, 3.68, 3.74, 3.82, 3.90, 3.98, 4.07, 4.12, 4.20],
    "lfp": [2.50, 3.00, 3.15, 3.22, 3.26, 3.28, 3.29, 3.30, 3.31, 3.32, 3.34, 3.37, 3.60],
}

def ocv(quimica, soc):
    tabla = OCV[quimica]
    soc = min(max(soc, 0.0), 1.0)
    for i in range(len(SOC) - 1):
        if soc <= SOC[i + 1]:
            t = (soc - SOC[i]) / (SOC[i + 1] - SOC[i])
            return tabla[i] + t * (tabla[i + 1] - tabla[i])
    return tabla[-1]

class Celda:
    def __init__(self, quimica, cap_ah, r0, r1, c1, soc=1.0):
        self.quimica, self.cap = quimica, cap_ah * 3600
        self.r0, self.r1, self.c1 = r0, r1, c1
        self.soc, self.v1 = soc, 0.0

    def paso(self, i, dt):
        """Corriente i positiva = descarga; negativa = carga. Devuelve la tensión en bornes."""
        self.soc -= i * dt / self.cap
        self.v1 += dt * (i - self.v1 / self.r1) / self.c1
        return ocv(self.quimica, self.soc) - i * self.r0 - self.v1

    def corriente_para(self, v):
        """La corriente que deja los bornes a la tensión v en este instante."""
        return (ocv(self.quimica, self.soc) - self.v1 - v) / self.r0

def cargar(celda, i_cc, v_cv, i_fin, dt=1.0):
    """Carga CC/CV; devuelve minutos en CC, minutos totales, carga al pasar a CV y al final."""
    t, t_cc, soc_cv = 0.0, None, None
    while True:
        i = max(-i_cc, celda.corriente_para(v_cv))   # la que limite más
        if i > -i_cc and t_cc is None:
            t_cc, soc_cv = t, celda.soc
        if t_cc is not None and -i < i_fin:
            return round(t_cc / 60), round(t / 60), round(soc_cv, 2), round(celda.soc, 3)
        celda.paso(i, dt)
        t += dt

liion = Celda("liion", 3.35, r0=0.035, r1=0.025, c1=1200, soc=0.05)
print(cargar(liion, i_cc=1.625, v_cv=4.20, i_fin=0.065))  # => (109, 135, 0.93, 0.997)
```

Con las condiciones de la hoja de la NCR18650B (0,5C hasta 4,20 V, corte a 65 mA), el modelo pasa 109 minutos en CC y llega al 93 %; la fase CV añade 26 minutos para el último 7 %, a una corriente cada vez menor. Es la forma de todas las cargas de litio: el último tramo es lento, y por eso los fabricantes de móviles anuncian «del 0 al 80 % en media hora» y no hasta el 100 %. La hoja de la NCR18650B da 4,0 horas para su carga estándar de 1625 mA; el modelo, con parámetros ilustrativos, da 2,25. Una celda real tiene más polarización al final de la carga, que el modelo de primer orden no recoge. La forma, en cambio, es la correcta.

El mismo cargador en ngspice, con la celda como subcircuito. El cargador ideal es una fuente de corriente controlada que da `min(I_CC, G · (V_CV − V_bat))`: lejos de la consigna, el mínimo es la corriente de carga; cerca, una ganancia grande (1000 A/V) convierte la fuente en una de tensión con un error de menos de dos milivoltios. Es un regulador lineal de los del capítulo 5 con un límite de corriente.

```spice
Carga CC/CV de la celda de ion de litio del modelo del libro
.subckt CELDA p n params: cap=3.35 soc0=0.05 r0=35m r1=25m c1=1200
Vs p c 0
Csoc soc 0 {cap*3600} IC={soc0}
Bsoc 0 soc I=i(Vs)
Rfuga soc 0 1e12
Bocv a n V=pwl(v(soc), 0,2.50, 0.05,3.30, 0.1,3.45, 0.2,3.55, 0.3,3.62, 0.4,3.68,
+ 0.5,3.74, 0.6,3.82, 0.7,3.90, 0.8,3.98, 0.9,4.07, 0.95,4.12, 1,4.20)
R0 c b {r0}
R1 b a {r1}
C1 b a {c1}
.ends CELDA
X1 celda 0 CELDA
Vmed bat celda 0
Bcargador 0 bat I=min(1.625, max(0, 1000*(4.2-v(bat))))
.control
tran 1 10000 0 1 uic
let icarga = i(Vmed)
meas tran tcv when v(bat)=4.198 rise=1
meas tran tfin when icarga=0.065 fall=1
let min_cv = tcv / 60
let min_fin = tfin / 60
print min_cv  $ => 109 ±2 %
print min_fin  $ => 135 ±2 %
.endc
.end
```

Los dos modelos dan lo mismo. La fase CV no la «programa» nadie: sale sola de un regulador de tensión con límite de corriente. Esa es la idea que hay dentro de cualquier cargador de litio, del chip de un euro al del coche eléctrico.

## Por qué la tensión final es sagrada

En la fase CV, la consigna es el parámetro más delicado de todo el cargador. Unas décimas de voltio de más reducen mucho la vida de una celda de ion de litio y la acercan a la zona en que el positivo se degrada; unas décimas de menos solo le quitan capacidad. La relación es tan fuerte que muchos aparatos que priorizan la vida de la batería (portátiles siempre enchufados, coches) cargan **a propósito** por debajo de 4,20 V, y el modelo enseña el precio:

```python
for v in (4.20, 4.10, 4.00):
    c = Celda("liion", 3.35, r0=0.035, r1=0.025, c1=1200, soc=0.05)
    print(v, cargar(c, 1.625, v, 0.065)[3])
```

```text
4.2 0.997
4.1 0.926
4.0 0.818
```

Con 4,10 V, el modelo llega al 93 %; con 4,00 V, al 82 %. Por eso un cargador de litio regula la tensión con una precisión del 1 % o mejor, y por eso la tolerancia de la tensión final es la primera línea de la hoja de cualquier chip cargador. Y por eso un cargador de una química nunca vale para otra: 4,2 V sobre una LFP (que A123 carga a 3,6 V) la sobrecarga sin remedio.

## El TP4056 por dentro

El TP4056 de NanJing Top Power es el chip de los módulos de carga de una celda de litio más baratos del mercado. Su hoja de datos, breve, describe un cargador **lineal** completo: un MOSFET de canal P integrado entre la entrada y la batería, que hace a la vez de interruptor y de resistencia variable, con dos lazos que lo gobiernan, uno de corriente y uno de tensión, como el cargador ideal de la sección anterior.

![Esquema de la aplicación típica del TP4056. La entrada de 5 V llega a la patilla 4, VCC, con el condensador C1 a masa, y a la patilla 8, CE, que lo habilita. La patilla 1, TEMP, va a masa para desactivar la entrada del termistor. La patilla 2, PROG, lleva la resistencia RPROG de 1,2 kΩ a masa, la patilla 3 es GND. La patilla 5, BAT, va al positivo de la celda, con el condensador C2 a masa. Las patillas 7, CHRG negada, y 6, STDBY negada, son salidas de drenador abierto que encienden cada una un LED, rojo y verde, desde VCC a través de resistencias de 1 kΩ.](figures/24-tp4056.svg "El TP4056: la resistencia de PROG fija la corriente; la tensión final, 4,2 V, va dentro del chip")

Lo que dice su hoja de datos:

- **Tensión final** fija de 4,2 V, con una tolerancia de ±1,5 % (de 4,137 a 4,263 V entre 0 y 85 °C).
- **Corriente de carga** programada con la resistencia de la patilla PROG: `I_BAT = (V_PROG / R_PROG) · 1200`, con V_PROG = 1 V en la fase de corriente constante. 1,2 kΩ dan 1000 mA (entre 950 y 1050 mA) y 2,4 kΩ, 500 mA. La tensión de PROG es proporcional a la corriente en todo momento, así que **medir PROG es medir la corriente de carga** sin resistencia en serie.
- **Precarga**: si la batería está por debajo de 2,9 V, carga con una corriente reducida (130 mA con 1,2 kΩ) hasta que sube. Una celda muy descargada tiene la química alterada, y meterle la corriente completa de golpe es mala idea.
- **Fin de carga** cuando la corriente baja a la décima parte de la programada, después de llegar a la tensión final (C/10). Entonces se apaga y vigila; si la batería baja, vuelve a cargar.
- **Regulación térmica**: si el chip llega a unos 145 °C, reduce la corriente en vez de quemarse.
- **Entrada TEMP** para el termistor de la batería: si su tensión sale del 45–80 % de la de entrada durante más de 0,15 s, suspende la carga. En los módulos suele ir a masa, desactivada.
- Entrada de 4,0 a 8,0 V, y entra en reposo si la entrada baja a menos de 30 mV por encima de la batería, así que no la descarga hacia atrás.

Con la fórmula de PROG:

```python
def i_carga(r_prog, v_prog=1.0):
    return round(v_prog / r_prog * 1200, 3)

print(i_carga(1200))  # => 1.0
print(i_carga(2400))  # => 0.5
print(i_carga(1200, v_prog=0.1))  # => 0.1
```

La última línea es el fin de carga: con 1,2 kΩ, la carga termina cuando PROG baja de 0,1 V, 100 mA.

### Lineal significa calor

Un cargador lineal es un regulador lineal (capítulo 5): la diferencia entre la entrada y la batería, por la corriente, se queda en el MOSFET del chip como calor. Con 5 V de USB y 1 A:

```python
def calor_chip(v_ent, v_bat, i):
    return round((v_ent - v_bat) * i, 2)

print(calor_chip(5.0, 3.0, 1.0))  # => 2.0
print(calor_chip(5.0, 3.7, 1.0))  # => 1.3
print(calor_chip(5.0, 4.1, 0.3))  # => 0.27
```

Al principio de la carga, con la batería a 3 V, el chip disipa 2 W en un encapsulado SOP-8 con una almohadilla térmica debajo. Con lo que viste en el capítulo 2 sobre encapsulados pequeños, eso solo es posible si la placa saca bien el calor, y en un módulo de dos centímetros no lo hace: el chip llega a su límite térmico y **reduce la corriente**. Por eso un módulo «de 1 A» carga en la práctica a bastante menos al principio y se pone caliente al tacto (cuidado al tocarlo). No es una avería; es la protección térmica haciendo su trabajo. Un cargador **conmutado** (un buck como el del capítulo 12, con los mismos dos lazos) no tiene ese problema, y es lo que usan los cargadores de más de un amperio y el del capítulo 28.

### Los módulos con protección

La versión más vendida del módulo lleva, además del TP4056, un DW01A y un par de MOSFET: la protección del capítulo 23, entre la batería y la salida. El TP4056 limita la tensión a 4,2 V al cargar; el DW01A corta la descarga a 2,4 V y la sobrecorriente. Son dos funciones distintas y conviene saber si tu módulo tiene las dos: el que solo lleva el TP4056 no protege la celda cuando la usas.

## El final de la carga en cada química

**Ion de litio**: CC/CV y corte por corriente. Una vez llena, **nada de carga de mantenimiento**: tener una celda de litio a 4,2 V con corriente indefinidamente la degrada. Por eso el TP4056 apaga y solo vuelve a cargar si la tensión baja.

**LFP**: lo mismo con su tensión, 3,6 V según A123 («2,5 A hasta 3,6 V CCCV, 60 minutos» es su carga estándar). Su meseta plana tiene una consecuencia práctica: la tensión casi no sube hasta muy al final, así que casi toda la carga es CC y la CV es corta. Con el modelo del libro:

```python
lfp = Celda("lfp", 2.5, r0=0.008, r1=0.006, c1=5000, soc=0.05)
print(cargar(lfp, i_cc=2.5, v_cv=3.6, i_fin=0.125))  # => (57, 58, 0.99, 0.999)
```

El modelo llega al 99 % en CC y termina en 58 minutos, cerca de los 60 de la hoja: la fase CV dura un minuto.

**NiMH**: aquí no hay CV que valga. La tensión de una NiMH al cargar sube despacio hasta que está llena; entonces la energía que sigue entrando se convierte en calor (el manual de Energizer describe que la temperatura sube bruscamente en la sobrecarga y la presión interna también) y, al calentarse, la tensión **baja** un poco. Los cargadores rápidos detectan ese pico:

- **−ΔV**: la tensión ha caído unos pocos milivoltios por celda desde su máximo.
- **dT/dt**: la temperatura sube demasiado deprisa, medida con un termistor pegado a la pila.
- Un **temporizador** de seguridad por si los dos anteriores fallan, y un límite de temperatura absoluto.

Los cargadores lentos no detectan nada: el manual de Energizer considera adecuado cargar a 0,1C durante 12 a 14 horas, y para el mantenimiento recomienda menos de 0,025C (C/40), porque a esas corrientes la NiMH aguanta la sobrecarga recombinando el gas que genera.

El detector de −ΔV es un buen ejemplo de firmware de verdad: la señal es una caída de milivoltios sobre una tensión de 1,4 V, con ruido. Este programa simula una carga a 1C con una curva sintética (sube, tiene su pico a los 60 minutos y baja 12 mV en los 6 minutos siguientes), le suma ruido de ±3 mV y prueba el detector: media de 16 muestras, máximo de la media y corte cuando la media cae 5 mV por debajo del máximo, más un temporizador de seguridad de 90 minutos.

```c
#include <stdint.h>
#include <stdio.h>

// Una NiMH a 1C (curva sintética): sube hasta un pico a los 60 min y luego cae.
static double tension_mv(double min) {
    if (min < 60.0) return 1380.0 + 70.0 * min / 60.0;
    return 1450.0 - 2.0 * (min - 60.0);
}

static uint32_t semilla = 12345;
static int ruido_mv(void) {                 // ±3 mV, pseudoaleatorio y repetible
    semilla = semilla * 1103515245u + 12345u;
    return (int)((semilla >> 16) % 7) - 3;
}

typedef struct {
    int32_t suma, maximo;
    uint8_t n;
} DeltaV;

// Devuelve 1 cuando la media de 16 muestras cae 5 mV por debajo de su máximo.
static int delta_v(DeltaV *d, int mv) {
    d->suma += mv;
    if (++d->n < 16) return 0;
    int32_t media = d->suma / 16;
    d->suma = 0;
    d->n = 0;
    if (media > d->maximo) d->maximo = media;
    return media <= d->maximo - 5;
}

int main(void) {
    DeltaV d = {0, 0, 0};
    double paso = 1.0 / 60.0;               // una muestra por segundo
    double t = 0.0;
    while (!delta_v(&d, (int)tension_mv(t) + ruido_mv()) && t < 90.0) t += paso;
    printf("fin a los %.1f min, pico de %d mV\n", t, (int)d.maximo);  // => fin a los 62.4 min, pico de 1449 mV
    return 0;
}
```

El detector corta 2,4 minutos después del pico: lo que tarda la tensión en caer 5 mV y la media en notarlo. Sin la media, una sola muestra con −3 mV de ruido junto a otra con +3 mV daría una caída falsa de 6 mV y cortaría la carga a la mitad. La media cuesta un retraso de 16 segundos y salva el detector. Es el mismo compromiso entre ruido y retraso del filtrado del capítulo 16 de *Electrónica digital*.

## Balanceo: varias celdas en serie

Una batería de 3 celdas de ion de litio en serie (una «3S», 11,1 V nominales) se carga a 12,6 V, 4,2 V por celda. El cargador ve la suma, no cada celda. Si las tres están igual de cargadas, cada una llega a 4,2 V. Si no, la más cargada llega antes y el cargador, que solo ve 12,6 V en total, **sigue empujando** hasta que la suma llega: la adelantada se pasa de 4,2 V y las otras se quedan cortas. Para verlo con el modelo hay que ampliar su tabla por encima del 100 %, porque `ocv` se queda en 4,20 V y una celda real pasada de carga sigue subiendo; la ampliación sigue la pendiente del último tramo:

```python
def ocv_sobrecarga(soc):
    if soc <= 1.0:
        return ocv("liion", soc)
    return 4.20 + (soc - 1.0) * (4.20 - 4.12) / 0.05     # sigue la pendiente final

def cargar_serie(socs, v_total, dq=0.001):
    socs = list(socs)
    while sum(ocv_sobrecarga(s) for s in socs) < v_total:
        socs = [s + dq for s in socs]
    return [round(ocv_sobrecarga(s), 3) for s in socs], [round(s, 2) for s in socs]

print(cargar_serie([0.25, 0.20, 0.20], 12.6))  # => ([4.254, 4.174, 4.174], [1.03, 0.98, 0.98])
```

Con solo un 5 % de diferencia, la primera celda termina a 4,25 V (sobrecargada) y las otras a 4,17 V (sin llenar). En la descarga pasa lo simétrico: la más débil llega a su corte antes, y si la protección mira el total, se descarga de más. Cada ciclo agranda la diferencia: la celda que sufre se degrada más deprisa y se aleja todavía más. Es la NiMH de la avería del capítulo 23 con otra química.

El remedio es el **balanceo**. El más común es el **pasivo**: una resistencia con un MOSFET en paralelo con cada celda, y un chip que vigila las tensiones y quema la carga de las adelantadas mientras las otras alcanzan. Es sencillo y tira energía, pero poca: solo se balancea la diferencia. Con 50 mA de purga, cuánto tarda en corregir ese 5 % de una celda de 3,35 Ah:

```python
def horas_balanceo(diferencia_soc, cap_ah, i_purga):
    return round(diferencia_soc * cap_ah / i_purga, 1)

print(horas_balanceo(0.05, 3.35, 0.050))  # => 3.4
```

Más de tres horas, por eso los balanceadores pasivos trabajan en cada carga, poco a poco, y no se espera que corrijan una batería muy desequilibrada de una vez. El balanceo **activo** mueve la carga de una celda a otra con un convertidor (condensadores conmutados como los del capítulo 16, o bobinas): no la quema, pero es más caro y complejo, y solo compensa en baterías grandes. Las baterías de una celda, como las del proyecto final, no necesitan nada de esto.

## Cargar desde USB

Un puerto USB no es una fuente ilimitada: da 5 V y una corriente máxima que depende de lo que el aparato haya **negociado**. Un cargador que pide más de lo que el puerto ofrece lo hace caer (en el mejor de los casos, el puerto desconecta; en el peor, se calienta un cable fino).

- **USB 2.0** sin negociar: 100 mA; tras la enumeración del aparato, hasta 500 mA. USB 3.x: 900 mA.
- **Cargadores dedicados** (la especificación *Battery Charging* 1.2): un adaptador que une D+ y D− se anuncia como cargador y admite hasta 1,5 A sin enumeración.
- **USB-C**: el adaptador anuncia su corriente con una resistencia de *pull-up*, **Rp**, en la línea CC, y el aparato pone una resistencia de *pull-down*, **Rd**, de 5,1 kΩ. Con Rp a 5 V: 56 kΩ para la corriente USB por defecto, 22 kΩ para 1,5 A y 10 kΩ para 3,0 A. El aparato lee la tensión del divisor y sabe cuánto puede pedir. Por encima de 5 V y 3 A se negocia con mensajes digitales (USB Power Delivery).

```python
def tension_cc(rp, rd=5.1e3, v=5.0):
    return round(v * rd / (rp + rd), 3)

print(tension_cc(56e3))  # => 0.417
print(tension_cc(22e3))  # => 0.941
print(tension_cc(10e3))  # => 1.689
```

Hay un detalle de USB-C que explica una queja frecuente: los adaptadores y cables USB-C a USB-C **no dan tensión** hasta que ven una Rd en la línea CC. Muchos módulos de carga baratos con conector USB-C no llevan las dos resistencias de 5,1 kΩ (una en cada línea CC, por la orientación del conector), y funcionan con un cable USB-A a USB-C, que da 5 V siempre, pero no con un cargador USB-C moderno. Es un fallo de diseño de 2 céntimos.

El TP4056 a 1 A pide 1 A de USB: más de lo que un puerto USB 2.0 de ordenador da en teoría. Un cargador bien hecho para un puerto de ordenador programa 500 mA (2,4 kΩ en PROG) o detecta qué tipo de puerto tiene.

## En la mesa

Vas a seguir una carga completa con un módulo TP4056 **con protección** (TP4056 más DW01A) y una celda 18650 de ion de litio **protegida** en un portapilas, alimentado con una fuente de 5 V o un cargador USB de al menos 1,5 A. Normas: la celda, en buen estado (sin golpes, sin el envoltorio roto, a temperatura ambiente); todo sobre una superficie no inflamable; **no te separes** durante la carga; y si la celda se calienta más que el chip, desconecta. El chip sí se calienta: no lo toques con el dedo.

Antes de empezar, mira el valor de la resistencia de PROG de tu módulo (el código impreso junto al chip, o mídela sin alimentación): muchos traen 1,2 kΩ, 1 A. Mide con el multímetro:

1. La tensión de la celda antes de conectar (en vacío).
2. Cada diez minutos: la tensión de la celda (en sus bornes) y la de la patilla PROG respecto a masa. De PROG sale la corriente: `I = V_PROG · 1200 / R_PROG`.
3. El momento en que el LED rojo se apaga y se enciende el verde.

Lo esperado: durante la fase CC, PROG en torno a 1,0 V (menos si el chip se calienta y limita) y la tensión de la celda subiendo despacio; cuando llega a 4,2 V (entre 4,14 y 4,26 según la tolerancia del chip), PROG empieza a bajar; la carga termina cuando PROG baja de 0,1 V. Con 1 A y la celda del modelo partiendo del 20 %:

```python
c = Celda("liion", 3.35, r0=0.035, r1=0.025, c1=1200, soc=0.20)
print(cargar(c, i_cc=1.0, v_cv=4.20, i_fin=0.100))  # => (153, 171, 0.96, 0.996)
```

Unas dos horas y media de CC y un cuarto de hora de CV, con un modelo de parámetros ilustrativos. Tu celda puede tardar bastante más (las celdas reales tienen más polarización al final) y la fase CC puede alargarse si el chip limita por temperatura: verás PROG por debajo de 1 V al principio, cuando la diferencia entre la entrada y la batería es mayor, y subir hacia 1 V a medida que la celda sube y el chip se enfría. Esa es la firma de la regulación térmica.

## Avería

Un detector de movimiento alimentado por una 18650 lleva un módulo TP4056 para cargarla por USB. El aparato **queda conectado** a la batería mientras carga. El LED rojo del módulo no se apaga nunca, aunque lo dejes enchufado toda la noche. Mides, ya por la mañana:

- Tensión de la batería: 4,19 V.
- Tensión en PROG: 0,14 V, con R_PROG de 1,2 kΩ.
- Corriente que consume el aparato (medida en su cable): 120 mA, estable.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La corriente que sale del chip es la de PROG:

```python
i_chip = 0.14 * 1200 / 1200
i_celda = i_chip - 0.120
print(round(i_chip, 3), round(i_celda, 3))  # => 0.14 0.02
```

El TP4056 da 140 mA, pero 120 mA se los lleva el aparato: a la celda le llegan 20 mA. El chip no puede saberlo; solo mide su propia corriente, y termina cuando baja de la décima parte de la programada (100 mA). Mientras el aparato consuma más de 100 mA, **nunca** verá el final: la celda está llena, a 4,19 V, y el chip la mantiene ahí indefinidamente, con la pequeña corriente de flotación que es justo lo que una celda de ion de litio no debe recibir de forma permanente (los 20 mA son la diferencia que la sostiene en 4,19 V frente a su polarización y el error de las medidas).

No es un fallo del chip, es un fallo de diseño. Las soluciones: separar la carga de la alimentación del aparato con un circuito de **reparto de carga** (*power path*: el aparato se alimenta del USB cuando está conectado y de la batería cuando no, con un MOSFET o un diodo Schottky que conmuta), que es lo que hacen los chips cargadores más completos; o, al menos, programar una corriente de carga cuya décima parte quede claramente por encima del consumo del aparato.
</details>

## Resumen

- El litio se carga en dos fases: **corriente constante** hasta la tensión máxima de la química y **tensión constante** mientras la corriente baja, con fin de carga por corriente. La fase CV sale sola de un regulador de tensión con límite de corriente.
- La tensión final manda sobre la vida y la seguridad de la celda: 4,20 V para el ion de litio, 3,6 V para la LFP de A123. Cargar algo por debajo alarga la vida a cambio de capacidad; por encima, nunca.
- El TP4056 es un cargador lineal: 4,2 V ± 1,5 %, corriente programada con R_PROG (`1200 · V_PROG / R_PROG`), precarga por debajo de 2,9 V, fin a C/10 y regulación térmica a 145 °C. La tensión de PROG mide la corriente. Disipa `(V_ent − V_bat) · I`, y por eso limita.
- La NiMH no se carga a tensión constante: se detecta el final por la caída de tensión (−ΔV), la subida de temperatura (dT/dt) y un temporizador, o se carga lento (0,1C) sabiendo que aguanta la sobrecarga pequeña.
- En serie, las celdas se desequilibran y la más cargada se sobrecarga; el balanceo pasivo quema el exceso de las adelantadas, el activo lo mueve.
- USB da lo negociado: 500 mA en USB 2.0, hasta 1,5 A con BC 1.2 y 1,5 o 3 A anunciados con Rp en la línea CC de USB-C, que necesita las Rd de 5,1 kΩ en el aparato.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué un cargador de ion de litio no puede ser una simple fuente de 4,2 V?</summary>

Porque al principio de la carga la tensión en vacío de la celda está muy por debajo de 4,2 V, y la única resistencia que limitaría la corriente sería la interna, de decenas de miliohmios:

```python
print(round((4.2 - 3.4) / 0.035, 1))  # => 22.9
```

Casi 23 A con el modelo de la 18650: siete veces más de lo que admite (0,5C, 1,6 A), con su calor dentro de la celda. La fuente de laboratorio con el límite de corriente bien puesto **sí** es un cargador CC/CV (es exactamente lo mismo), y por eso se puede cargar una celda con ella si se ajusta la tensión con precisión y se vigila el final. Lo que no tiene es el fin de carga: hay que quitarla a mano cuando la corriente baje.
</details>

<details class="ej" markdown="1">
<summary>2. Quieres cargar con un TP4056 desde el puerto USB 2.0 de un ordenador. ¿Qué resistencia pones en PROG y cuánto tarda la carga de una 18650 de 3,35 Ah?</summary>

USB 2.0 da como mucho 500 mA tras enumerar, y el TP4056 no enumera, así que lo prudente es quedarse en 500 mA o menos: `R_PROG = 1200 · 1 V / 0,5 A = 2,4 kΩ`, un valor que la hoja da en su tabla. Con el modelo:

```python
c = Celda("liion", 3.35, r0=0.035, r1=0.025, c1=1200, soc=0.05)
print(cargar(c, i_cc=0.5, v_cv=4.20, i_fin=0.050))  # => (374, 392, 0.98, 0.998)
```

Unas seis horas y media. A mitad de corriente, la caída en la resistencia interna es la mitad, así que la celda llega más llena al final de la fase CC (98 % frente al 93 % a 1,6 A) y la CV es más corta. La carga lenta es más completa por la fase CC, pero dura más en total. Que la corriente de fin también sea la mitad (50 mA) ayuda a llenar algo más.
</details>

<details class="ej" markdown="1">
<summary>3. Un patinete eléctrico con una batería de 10 celdas en serie empieza a apagarse con la batería al «40 %». ¿Qué crees que pasa y qué medirías?</summary>

Lo más probable es un **desequilibrio**: una celda (o un grupo en paralelo) ha perdido capacidad o tiene más resistencia que las demás, y llega a su tensión de corte mucho antes. El indicador mira la tensión total o cuenta la carga del conjunto, y dice 40 %; la protección mira cada celda y corta cuando la débil baja de su mínimo.

Para comprobarlo se miden las tensiones de cada celda (o grupo) en el conector de balanceo, primero en reposo y luego con carga: la débil estará algo más baja en reposo y bastante más baja con carga, como la pila 4 de la avería del capítulo 23. Si el BMS tiene balanceo pasivo, una carga larga con el cargador conectado toda la noche puede igualarlas un poco; si una celda está degradada, no hay balanceo que la arregle, y la batería se repara cambiando ese grupo por otro de celdas iguales (mismo modelo, mismo estado) o se sustituye. Es un trabajo para quien sepa manejar baterías de esa energía con seguridad.
</details>
