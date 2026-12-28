# Máquinas de reluctancia

Un trozo de hierro cerca de un electroimán se mueve hasta cerrar el camino del flujo: es el par de reluctancia del capítulo 3, el que aparecía como un término extra en la curva potencia-ángulo del alternador de polos salientes (capítulo 17) y en el motor de imanes interiores (capítulo 18). Las máquinas de este capítulo viven solo de él. Su rotor es un paquete de chapas de acero con una forma estudiada, sin imanes, sin jaula y sin devanados: lo más barato, robusto y resistente al calor que se puede poner a girar. Con la escasez y el precio de las tierras raras, y con inversores baratos que hacen el trabajo duro, han dejado de ser una curiosidad.

Hay dos familias muy distintas. El **motor de reluctancia conmutada** (SRM, *switched reluctance motor*) tiene polos salientes en el estátor y en el rotor, y se alimenta fase a fase con impulsos de corriente: es el pariente grande del paso a paso de reluctancia variable. El **motor síncrono de reluctancia** (SynRM) tiene un estátor como el de un motor de inducción, con su campo giratorio senoidal, y un rotor con barreras de aire que le dan saliencia. Al terminar entenderás cómo se elige la secuencia de fases de un SRM a partir de su perfil de inductancia, por qué su convertidor es un **semipuente asimétrico** y no un inversor, por qué trabaja saturado, de dónde sale su rizado de par, qué relación tiene con los paso a paso del capítulo 25 de *Electrónica de potencia* y por qué el factor de potencia de un SynRM depende del cociente de sus inductancias. Necesitas la energía y la coenergía (capítulo 3), el campo giratorio (capítulo 11) y los ejes d y q del capítulo 18.

## Par sin imanes

El capítulo 3 dedujo, con la coenergía, el par sobre una pieza de hierro cuando la inductancia de la bobina depende de su posición. Si el hierro no se satura:

```text
T = ½ · i² · dL/dθ
```

Tres consecuencias que lo deciden todo en estas máquinas:

1. El par depende de `i²`: **el signo de la corriente no importa**. Una corriente positiva y una negativa tiran igual. El convertidor no necesita invertir la corriente, solo darla y quitarla.
2. El par tiene el signo de `dL/dθ`. Si la fase conduce mientras la inductancia **crece** (el rotor se acerca a la alineación), el par empuja el rotor hacia delante: motor. Si conduce mientras la inductancia **baja**, lo frena: generador o freno. Todo el control consiste en encender y apagar cada fase en los ángulos adecuados.
3. Donde la inductancia es constante (rotor alineado o completamente desalineado), no hay par, por mucha corriente que haya. Una máquina de una sola fase tendría ángulos muertos: hacen falta varias fases desfasadas para que siempre haya alguna en la zona útil.

## El motor de reluctancia conmutada

Un SRM tiene `Ns` polos en el estátor, cada uno con su bobina concentrada, y `Nr` polos en el rotor, con `Ns ≠ Nr` para que, cuando un par de polos del rotor está alineado con una fase, los demás estén a medio camino de la siguiente. Las combinaciones clásicas son **6/4** (tres fases) y **8/6** (cuatro fases). Las bobinas de polos opuestos se conectan en serie y forman una fase.

![Corte de un motor de reluctancia conmutada 6/4 de tres fases. El estátor es un anillo con seis polos salientes hacia dentro, etiquetados A, B, C, A, B, C alrededor del contorno; los dos polos de la fase A, arriba y abajo, están resaltados. El rotor, en el centro, tiene cuatro polos salientes. Uno de sus pares de polos está alineado con los polos de la fase A; los otros dos polos del rotor quedan a medio camino entre los polos de las fases B y C.](figures/19-srm-section.svg "Un SRM 6/4: con la fase A alineada, los otros polos del rotor están desalineados 30° respecto a la fase siguiente")

Al alimentar la fase B en la figura, los polos del rotor más cercanos a ella giran hasta alinearse; luego la C, luego la A otra vez. Cada cambio de fase avanza el rotor un **paso**:

```python
def paso_grados(polos_estator, polos_rotor):
    fases = polos_estator // 2
    return 360 / (fases * polos_rotor), fases

print(paso_grados(6, 4), paso_grados(8, 6))  # => (30.0, 3) (15.0, 4)
```

Treinta grados por paso en un 6/4, doce pasos por vuelta. Para que el rotor gire en sentido contrario basta con cambiar el orden de las fases (A, C, B). Igual que en el paso a paso, la frecuencia de conmutación fija la velocidad; la diferencia es que un SRM no se gobierna en lazo abierto, a impulsos ciegos, sino con un sensor de posición (o una estimación a partir de la propia corriente), encendiendo cada fase en el ángulo justo.

### El perfil de inductancia

Para los números del capítulo uso un **SRM de ejemplo** 6/4, con valores ilustrativos de un motor pequeño: inductancia de fase de 2 mH desalineado y 12 mH alineado (sin saturación), 1 Ω de resistencia y un bus de 24 V. Los polos del estátor abarcan 30° y los del rotor, 32°. Con el rotor girando, la inductancia de una fase se repite cada 90° mecánicos (`360°/Nr`): plana y baja mientras ningún polo del rotor solapa con los de la fase, sube durante los 30° en que el solape crece, se queda arriba los 2° en que los 32° del polo del rotor cubren del todo los 30° del estátor, y baja simétricamente.

```python
import math

L_MIN, L_MAX, R_FASE, V_BUS = 2e-3, 12e-3, 1.0, 24.0

def inductancia(g):
    """L de una fase (H) frente al ángulo del rotor en grados (periodo de 90°)."""
    g %= 90
    if g < 28:
        return L_MIN
    if g < 58:
        return L_MIN + (L_MAX - L_MIN) * (g - 28) / 30
    if g < 60:
        return L_MAX
    return L_MAX - (L_MAX - L_MIN) * (g - 60) / 30

dl = (L_MAX - L_MIN) / math.radians(30)      # dL/dθ en la subida, H/rad
print(round(dl, 4), "H/rad;", round(0.5 * 5**2 * dl, 3), "N·m con 5 A")  # => 0.0191 H/rad; 0.239 N·m con 5 A
```

Con 5 A constantes durante la subida, cada fase da 0,239 N·m. Y como la subida dura 30° de cada 90° y hay tres fases desfasadas 30°, una fase toma el relevo justo cuando la anterior llega a la alineación: en el modelo ideal, con la corriente apareciendo y desapareciendo de golpe, el par sería constante.

![Tres gráficas apiladas con el ángulo del rotor en el eje horizontal, de 0 a 90 grados mecánicos, para la fase A del SRM de ejemplo a 1000 rpm. Arriba, la inductancia: 2 mH hasta 28 grados, subida lineal hasta 12 mH en 58 grados, meseta hasta 60 y bajada hasta 2 mH en 90. En medio, la corriente: la fase se enciende en 26 grados, la corriente sube deprisa mientras la inductancia es baja, el troceo la mantiene alrededor de 5 A durante la subida de la inductancia y en 54 grados se apaga y cae, pero no llega a cero hasta unos 66 grados, ya con la inductancia bajando. Abajo, el par de la fase A: cero hasta 28 grados, entre 0,22 y 0,26 N·m mientras la corriente está troceada en la subida, cae al apagar, es cero en la meseta de 58 a 60 grados y se vuelve ligeramente negativo, unas centésimas de N·m, de 60 a 66 grados.](figures/19-srm-profile.svg "Una fase del SRM a 1000 rpm: encender antes de la subida y apagar antes de la alineación, y aun así queda una cola de par negativo")

### Encender antes, apagar antes

La corriente no aparece de golpe: la bobina tiene inductancia y el bus, una tensión finita. Por eso la fase se enciende un poco **antes** de que empiece la subida, cuando la inductancia aún es baja y la corriente crece deprisa, y se apaga **antes** de la alineación, para que tenga tiempo de caer a cero antes de que la inductancia empiece a bajar y el par se vuelva negativo. Entre los dos ángulos, un troceador mantiene la corriente, como el del paso a paso.

Además, al girar aparece una tensión que se opone a la corriente: derivando el flujo `ψ = L(θ)·i`, la tensión de la fase es `v = R·i + L·di/dt + i·ω·dL/dθ`. El último término es la **fuerza contraelectromotriz** del SRM: proporcional a la corriente y a la velocidad. Con 5 A y 1000 rpm:

```python
w = 1000 * 2 * math.pi / 60
print(round(5 * w * dl, 1), "V de fuerza contraelectromotriz a 1000 rpm")  # => 10.0 V de fuerza contraelectromotriz a 1000 rpm
print(round(V_BUS / (5 * dl) * 60 / (2 * math.pi)), "rpm en las que se come todo el bus")  # => 2400 rpm en las que se come todo el bus
```

A partir de unas 2400 rpm, el bus de 24 V ya no puede mantener 5 A durante la subida: el troceador deja de trocear, la fase recibe un solo impulso de tensión por paso (**modo de pulso único**) y el par cae. La única forma de recuperar algo es encender antes, cuando la inductancia aún es baja y la corriente sube fácil.

La simulación en C de las tres fases, a velocidad constante, con el perfil de inductancia, el troceador con histéresis de ±0,25 A alrededor de 5 A y la desmagnetización contra el bus, lo confirma. Es la misma integración de Euler de las plantas simuladas de *Señales y control*, con un paso de 0,1 µs:

```c
#include <math.h>
#include <stdio.h>

#define PI 3.14159265358979323846
#define LMIN 2e-3
#define LMAX 12e-3
#define R 1.0
#define VBUS 24.0
#define FASES 3

// Inductancia de una fase frente al ángulo del rotor (grados mecánicos, periodo de 90°).
static double inductancia(double g) {
    g = fmod(g, 90.0);
    if (g < 0) g += 90.0;
    if (g < 28.0) return LMIN;
    if (g < 58.0) return LMIN + (LMAX - LMIN) * (g - 28.0) / 30.0;
    if (g < 60.0) return LMAX;
    return LMAX - (LMAX - LMIN) * (g - 60.0) / 30.0;
}

static double pendiente(double g) {  // dL/dθ en H/rad
    double h = 1e-3;
    return (inductancia(g + h) - inductancia(g - h)) / (2 * h) * 180.0 / PI;
}

// Par medio a velocidad constante; en *rizado, (máximo − mínimo) / medio.
static double simular(double rpm, double i_ref, double on, double off, double *rizado) {
    double dt = 1e-7, w = rpm * 2 * PI / 60, i[FASES] = {0}, suma = 0, tmin = 1e9, tmax = -1e9;
    long pasos = (long)(4 * 90.0 / (rpm * 6.0) / dt);  // cuatro periodos de 90°
    int arriba[FASES] = {0};
    for (long n = 0; n < pasos; n++) {
        double g = rpm * 6.0 * n * dt, par = 0;
        for (int k = 0; k < FASES; k++) {
            double gk = fmod(g - 30.0 * k, 90.0), v;
            if (gk < 0) gk += 90.0;
            if (gk >= on && gk < off) {                    // troceo con decaimiento lento
                if (i[k] > i_ref + 0.25) arriba[k] = 0;
                if (i[k] < i_ref - 0.25) arriba[k] = 1;
                v = arriba[k] ? VBUS : 0.0;
            } else {
                v = i[k] > 0 ? -VBUS : 0.0;                // desmagnetiza contra el bus
            }
            double dl = pendiente(gk);
            i[k] += (v - R * i[k] - i[k] * dl * w) / inductancia(gk) * dt;
            if (i[k] < 0) i[k] = 0;                        // los diodos no dejan invertirla
            par += 0.5 * i[k] * i[k] * dl;
        }
        if (n > pasos / 2) {                               // los dos últimos periodos
            suma += par;
            if (par < tmin) tmin = par;
            if (par > tmax) tmax = par;
        }
    }
    double medio = suma / (double)(pasos - pasos / 2 - 1);
    *rizado = (tmax - tmin) / medio;
    return medio;
}

int main(void) {
    double riz, t;
    t = simular(300, 5.0, 26.0, 54.0, &riz);
    printf("300 rpm: %.3f N·m, rizado %.0f %%\n", t, riz * 100);  // => 300 rpm: 0.217 N·m, rizado 122 %
    t = simular(1000, 5.0, 26.0, 54.0, &riz);
    printf("1000 rpm: %.3f N·m, rizado %.0f %%\n", t, riz * 100);  // => 1000 rpm: 0.221 N·m, rizado 82 %
    t = simular(2000, 5.0, 26.0, 54.0, &riz);
    printf("2000 rpm: %.3f N·m\n", t);  // => 2000 rpm: 0.130 N·m
    t = simular(2000, 5.0, 22.0, 54.0, &riz);
    printf("2000 rpm encendiendo 4 grados antes: %.3f N·m\n", t);  // => 2000 rpm encendiendo 4 grados antes: 0.188 N·m
    return 0;
}
```

A baja velocidad, el par medio se queda en 0,22 N·m, un 9 % por debajo del ideal: la corriente tarda en subir al principio y hay que apagar antes del final. Pero el **rizado** es enorme: más del 100 % del par medio a 300 rpm. En el relevo entre fases, una corriente está cayendo y la siguiente aún no ha llegado, y el par se hunde. A 2000 rpm, con los mismos ángulos, el par medio baja a 0,13 N·m porque la fuerza contraelectromotriz no deja subir la corriente; adelantando el encendido 4° (de 26° a 22°), sube a 0,19 N·m. La figura de la fase A a 1000 rpm muestra otro detalle: aun apagando en 54°, la corriente tarda hasta unos 66° en extinguirse contra los 24 V del bus, y entre 60° y 66° da par negativo. En un controlador real, los ángulos de encendido y apagado son tablas que dependen de la velocidad y del par pedido.

## El semipuente asimétrico

Como la corriente nunca cambia de signo, un SRM no necesita un inversor: cada fase lleva un **semipuente asimétrico**, con un interruptor arriba y otro abajo de la bobina, y dos diodos cruzados. Con los dos interruptores cerrados, la bobina ve `+V`: la corriente sube. Con uno solo abierto, la corriente recircula por el otro interruptor y un diodo, la bobina ve casi 0 V y la corriente cae despacio (es el **decaimiento lento** del troceo). Con los dos abiertos, la corriente solo puede seguir por los dos diodos, de vuelta al bus: la bobina ve `−V` y la corriente cae deprisa, devolviendo al condensador del bus la energía que quedaba en el campo.

![Esquema eléctrico de una fase de un semipuente asimétrico. Entre el bus positivo V y masa hay dos ramas verticales unidas en medio por la bobina de la fase, horizontal. En la rama izquierda, el interruptor S1 baja del bus al extremo izquierdo de la bobina y el diodo D2 sube de masa a ese mismo extremo, con el cátodo hacia la bobina. En la rama derecha, el diodo D1 sube del extremo derecho de la bobina al bus, con el cátodo hacia el bus, y el interruptor S2 baja de ese extremo a masa. Una nota indica los tres estados: S1 y S2 cerrados, la bobina ve +V; uno solo cerrado, casi 0 V; los dos abiertos, la corriente vuelve al bus por D1 y D2 y la bobina ve −V.](figures/19-asymmetric-bridge.svg "Semipuente asimétrico: +V, 0 o −V en la bobina, con la corriente siempre en el mismo sentido")

Frente al inversor trifásico de un motor de inducción o de imanes (capítulo 21), el semipuente asimétrico tiene dos ventajas de fiabilidad: no hay dos interruptores en serie entre el bus y masa sin la bobina en medio, así que no existe el cortocircuito de rama (*shoot-through*) del capítulo 8 de *Electrónica de potencia*; y una fase que falla no arrastra a las demás, porque son independientes. A cambio, necesita dos interruptores por fase y una conexión de dos cables por fase al motor.

La comprobación en ngspice de una fase con una bobina fija de 1 mH y 0,5 Ω, los dos interruptores cerrados durante 0,15 ms con 12 V y luego abiertos, con los modelos del libro de *Electrónica de potencia* (el interruptor ideal SWIDEAL y el Schottky DSS34 como diodos):

```spice
* archivo: potencia.lib
* Modelos del libro: aproximados, ajustados a valores típicos de las hojas de datos.
.model MIRLZ44N VDMOS(Vto=1.6 Kp=35 Lambda=0.003 Rd=7m Rs=5m Rg=2 Ksubthres=0.1
+ Cgdmax=1.4n Cgdmin=80p A=0.5 Cgs=1.5n Cjo=0.9n M=0.5 Vj=0.8 Is=2p N=1.05 Rb=6m Tt=60n BV=55 trd1=12m)
.model MIRF9540N VDMOS(pchan Vto=-3.1 Kp=8 Lambda=0.003 Rd=55m Rs=20m Rg=3 Ksubthres=0.1
+ Cgdmax=1n Cgdmin=100p A=0.5 Cgs=1.2n Cjo=0.7n M=0.5 Vj=0.8 Is=5p N=1.05 Rb=20m Tt=100n BV=100)
.model D1N4007 D(IS=7n N=1.9 RS=40m CJO=15p M=0.33 VJ=0.5 TT=4u BV=1000 IBV=5u)
.model DSS34 D(IS=5u N=1.1 RS=25m CJO=250p M=0.5 VJ=0.4 BV=40 IBV=0.5m)
.model D1N4148 D(IS=1.2n N=1.75 RS=0.6 CJO=4p VJ=0.6 M=0.4 TT=6n BV=100 IBV=100n)
.model DSMAJ15A D(IS=1p N=1.2 RS=0.4 CJO=600p BV=16.7 IBV=1m NBV=1.3)
.model DLEDR D(IS=1e-19 N=1.9 RS=8 CJO=20p)
.model Q2N3904 NPN(IS=10f BF=250 VAF=100 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=4.5p CJC=3.5p TF=300p TR=200n)
.model Q2N3906 PNP(IS=10f BF=200 VAF=60 IKF=80m ISE=20f NE=1.5 BR=1 RB=10 RC=1 RE=0.2
+ CJE=6p CJC=4.5p TF=400p TR=200n)
* Interruptor ideal controlado por tensión: cerrado por encima de 2,5 V.
.model SWIDEAL SW(Ron=10m Roff=100meg Vt=2.5 Vh=0.1)
```

```spice
Semipuente asimetrico: magnetizar 0,15 ms y desmagnetizar contra el bus
.include potencia.lib
Vb vb 0 12
S1 vb a c1 0 SWIDEAL
S2 b 0 c2 0 SWIDEAL
Vc1 c1 0 PULSE(0 5 0 1n 1n 0.15m 10m)
Vc2 c2 0 PULSE(0 5 0 1n 1n 0.15m 10m)
D1 b vb DSS34
D2 0 a DSS34
Rl a x 0.5
Ll x y 1m
Vs y b 0
.control
tran 0.1u 1.5m 0 0.1u uic
meas tran ipico max i(Vs) from=0 to=0.16m
meas tran tcero when i(Vs)=0.01 fall=1
meas tran qin integ i(Vb) from=0 to=0.15m
meas tran qret integ i(Vb) from=0.15m to=1.5m
let tdesm = tcero - 0.15m
let eent = -12 * qin
let edev = 12 * qret
print ipico  $ => 1,73 A
print tdesm  $ => 131 µs
print eent  $ => 1,58 mJ
print edev  $ => 1,35 mJ
.endc
.end
```

La corriente llega a 1,73 A y, con los dos interruptores abiertos, cae a cero en 131 µs, casi lo mismo que tardó en subir: la bobina ve los 12 V del bus más las caídas de los dos diodos, al revés. De los 1,58 mJ que entregó el bus, 1,35 mJ vuelven a él; el resto se ha quedado en la resistencia y los diodos. En un motor, esa energía devuelta es la que no se ha convertido en trabajo, y el condensador del bus tiene que poder absorberla en cada paso de cada fase.

## Por qué un SRM trabaja saturado

La fórmula `½·i²·dL/dθ` supone hierro lineal, y un SRM de verdad no lo es: en la posición alineada, con la corriente nominal, los polos están profundamente saturados. No es un descuido del diseño; es lo que lo hace viable. Para verlo hay que mirar el ciclo de energía de un paso en el plano flujo-corriente (capítulo 3): la fase se magnetiza en la posición desalineada, el rotor gira hasta la alineada con la corriente constante y la fase se desmagnetiza. El área encerrada es el trabajo mecánico `W`; la energía que se devuelve al bus al desmagnetizar es `R`. El cociente `W/(W + R)` (la **razón de energía**) dice qué parte de lo que el inversor mueve en cada paso se convierte en trabajo: los voltamperios del inversor que se pagan por cada julio útil.

```python
I_PICO = 5.0

def ciclo(psi_alineado, n=10000):
    """Trabajo por paso y energía devuelta con la corriente constante durante la carrera."""
    di = I_PICO / n
    trabajo = sum((psi_alineado((k + 0.5) * di) - L_MIN * (k + 0.5) * di) * di for k in range(n))
    devuelta = sum((k + 0.5) * di * (psi_alineado((k + 1) * di) - psi_alineado(k * di)) for k in range(n))
    return round(trabajo, 4), round(devuelta, 4), round(trabajo / (trabajo + devuelta), 3)

lineal = lambda i: L_MAX * i
I_SAT = I_PICO / 3
saturado = lambda i: L_MAX * i if i < I_SAT else L_MAX * I_SAT + L_MIN * (i - I_SAT)
print(ciclo(lineal))  # => (0.125, 0.15, 0.455)
print(ciclo(saturado))  # => (0.0694, 0.0389, 0.641)
```

Con el hierro lineal, la razón de energía no puede pasar del 50 %: por cada julio de trabajo, el inversor tiene que meter y sacar del motor más de un julio de energía magnética que no hace nada útil. Con la curva alineada saturándose a un tercio de la corriente de pico (una forma idealizada, con pendiente `L_MIN` por encima del codo), la máquina convierte algo menos de trabajo por paso con la misma corriente, pero devuelve muchísimo menos, y la razón de energía sube al 64 %. Para el mismo trabajo, el inversor es más pequeño. Por eso los SRM se diseñan con entrehierros muy pequeños (décimas de milímetro) y para trabajar en el codo de la curva B-H, y por eso los modelos de simulación serios no usan una inductancia, sino tablas de flujo frente a corriente y ángulo medidas o calculadas por elementos finitos.

## Rizado, ruido y dónde se usan

El defecto del SRM es el que dio la simulación: un **rizado de par** grande, que se puede reducir repartiendo el par entre las dos fases que se solapan en el relevo (las técnicas de reparto de par, *torque sharing*), pero no eliminar. Y un segundo problema, menos obvio: la fuerza entre los polos del estátor y del rotor es sobre todo **radial**, mucho mayor que la tangencial que da el par. Cada vez que una fase se enciende y se apaga, el anillo del estátor se ovaliza un poco, y a la frecuencia de los pasos eso suena. Un SRM mal controlado es ruidoso.

A cambio, tiene lo que ninguna otra máquina: un rotor de acero macizo sin nada que se despegue, se desmagnetice o se queme, capaz de girar muy deprisa y de aguantar temperaturas altas; tolerancia a fallos, porque las fases son independientes; y un coste de materiales bajo, sin tierras raras. Se usa donde eso pesa más que el ruido: en ventiladores y compresores de muy alta velocidad, en aspiradoras, en máquinas para entornos calientes o sucios, y se investiga para tracción.

## El pariente pequeño: el paso a paso

Un **paso a paso de reluctancia variable** es un SRM gobernado en lazo abierto: se alimenta cada fase por turno y el rotor salta al siguiente equilibrio, como en la figura del corte. El híbrido de las impresoras 3D (capítulo 25 de *Electrónica de potencia*) añade un imán axial al rotor y dientes finos en los polos, y su número de pasos sale de la misma cuenta. Un híbrido de dos fases con 50 dientes en el rotor da 200 pasos por vuelta en paso completo:

```python
def pasos_hibrido(dientes_rotor, fases=2):
    return 2 * fases * dientes_rotor, round(360 / (2 * fases * dientes_rotor), 2)

print(pasos_hibrido(50))  # => (200, 1.8)
```

La diferencia entre los dos no está en la máquina sino en cómo se gobierna. El paso a paso no tiene sensor: confía en que el rotor siga los impulsos, y para eso necesita trabajar lejos de su par máximo (si no, pierde pasos, como contaba el capítulo 25 de *Electrónica de potencia*). El SRM mide dónde está el rotor y enciende cada fase en el ángulo que da más par: puede trabajar cerca de su límite y no pierde nunca un paso, porque no los da a ciegas. Es la misma diferencia que hay entre un motor síncrono alimentado a frecuencia fija y uno con control vectorial.

## El motor síncrono de reluctancia

El SynRM coge la idea por el otro lado. Su estátor es el de un motor de inducción trifásico: devanado repartido, campo giratorio senoidal (capítulo 11), alimentado por un inversor normal. Su rotor no tiene jaula ni imanes: es un paquete de chapas con **barreras de flujo**, varias capas de huecos en arco que dejan pasar el flujo con facilidad a lo largo de un eje (el eje d, en la convención del SynRM) y lo dificultan en el perpendicular (el eje q). El rotor se alinea con el campo giratorio y gira a la velocidad de sincronismo, como el rotor de un alternador de polos salientes sin excitación.

Con las componentes de la corriente en los ejes del rotor, el par es el término de reluctancia del capítulo 18, sin imán:

```text
T = 1,5 · p · (Ld − Lq) · id · iq
```

Con un módulo de corriente fijo `I` a un ángulo `γ` del eje d (`id = I·cos γ`, `iq = I·sen γ`), el par es proporcional a `sen 2γ`: el máximo por amperio, sin saturación, está a 45°. Lo que decide si la máquina es buena es la **razón de saliencia** `ξ = Ld/Lq`. Además del par, fija el factor de potencia: el SynRM no tiene imán que aporte flujo, así que todo su flujo sale de la corriente del estátor, y el mejor factor de potencia posible, eligiendo el ángulo para ello, es:

```python
def fp_maximo(xi):
    return round((xi - 1) / (xi + 1), 3)

print(fp_maximo(5), fp_maximo(10))  # => 0.667 0.818
```

Con una saliencia de 5, el factor de potencia no puede pasar de 0,67; con 10, de 0,82. El motor de inducción de referencia del libro tiene 0,877 en su punto nominal (capítulo 13). Un factor de potencia bajo significa más corriente para la misma potencia y, por tanto, un inversor más grande y más pérdidas en él. Por eso los diseños buscan saliencias altas con muchas capas de barreras, y por eso existe una variante con una pequeña cantidad de imanes (de ferrita, baratos) metidos en las barreras: el **SynRM asistido por imanes**, cuyo imán anula el flujo del eje q y sube el factor de potencia. Desde ahí hasta el IPM del capítulo 18 hay un continuo: más imán y menos saliencia.

¿Qué gana un SynRM frente a un motor de inducción? Su rotor no tiene jaula, así que no tiene las pérdidas en el cobre del rotor que un motor de inducción paga para crear su corriente rotórica (capítulo 13): el rotor trabaja frío y el rendimiento sube. Por eso algunos fabricantes venden conjuntos de SynRM y variador como alternativa de más rendimiento a los motores de inducción en bombas y ventiladores. A cambio, necesita un inversor siempre: sin jaula, no puede arrancar conectado directamente a la red.

## En la mesa

Vas a ver en el osciloscopio lo que hace un semipuente asimétrico con una bobina: magnetizar, desmagnetizar contra el bus y decaer despacio. En lugar de construir el semipuente, usa dos de los tres semipuentes del **inversor de referencia** (el DRV8313 con el ATmega, del capítulo 21) alimentado a 12 V: la bobina va entre OUT1 y OUT2. Con IN1 a 1 e IN2 a 0, y las dos salidas habilitadas, la bobina ve +12 V. Con las dos salidas deshabilitadas (EN1 y EN2 a 0), quedan en alta impedancia y la corriente sigue por los diodos de cuerpo de los MOSFET de vuelta al bus: −12 V, el estado de los dos interruptores abiertos. Con las dos habilitadas e IN1 = IN2 = 0, la bobina queda cortocircuitada por los dos MOSFET de abajo: el decaimiento lento. Consulta en el capítulo 21 los límites de corriente del DRV8313 y su tabla de entradas antes de conectar nada.

Material: una bobina de potencia de 1 mH que aguante al menos 2 A (mide su resistencia: el cálculo supone 0,5 Ω; si la tuya tiene otra, cambia `Rl` en la netlist y vuelve a simular), una resistencia de 0,1 Ω ±1 % de 1 W como shunt en serie con la bobina, el osciloscopio y la fuente de 12 V con el límite de corriente a 1 A (la corriente de la bobina sale del condensador del bus en cada impulso; la media es pequeña).

1. Programa el ATmega para dar, cada 10 ms, un impulso de 0,15 ms con las dos salidas habilitadas e IN1 = 1, IN2 = 0, y después deshabilitarlas. En la tensión del shunt (100 mV por amperio), esperas una rampa hasta unos 173 mV y una caída a cero en unos 130 µs.
2. Mide con la otra sonda la tensión de OUT1 respecto a masa: durante la desmagnetización, OUT1 baja un poco por debajo de 0 V (el diodo de cuerpo del MOSFET de abajo conduce) y OUT2 sube un poco por encima de 12 V (el de arriba conduce): la bobina ve el bus al revés.
3. Cambia el programa para que, al terminar el impulso, deje las dos salidas habilitadas con IN1 = IN2 = 0. Ahora la corriente cae despacio:

```spice
Semipuente asimetrico: decaimiento lento con S2 cerrado
.include potencia.lib
Vb vb 0 12
S1 vb a c1 0 SWIDEAL
S2 b 0 c2 0 SWIDEAL
Vc1 c1 0 PULSE(0 5 0 1n 1n 0.15m 10m)
Vc2 c2 0 PULSE(0 5 0 1n 1n 1.5m 10m)
D1 b vb DSS34
D2 0 a DSS34
Rl a x 0.5
Ll x y 1m
Vs y b 0
.control
tran 0.1u 1.5m 0 0.1u uic
meas tran i1 find i(Vs) at=0.35m
meas tran i2 find i(Vs) at=1.15m
print i1  $ => 1,49 A
print i2  $ => 743 mA
.endc
.end
```

0,2 ms después de apagar, la corriente aún vale 1,49 A, y un milisegundo después, 0,74 A: la bobina solo ve la caída de un diodo y de un MOSFET, y es su resistencia la que la frena, con una constante de tiempo de `L/R` = 2 ms. El simulador usa el interruptor ideal y el diodo Schottky del libro en lugar de los MOSFET y los diodos de cuerpo del DRV8313, así que los tiempos medidos pueden diferir algo; el contraste entre los dos decaimientos (unos 130 µs frente a varios milisegundos) es lo que tienes que ver.

## Avería

Montas la práctica y el impulso sube como esperabas, hasta 173 mV en el shunt, pero después la corriente no cae a cero en 130 µs: baja en una curva suave y sigue en unos 150 mV dos décimas de milisegundo después de apagar. El programa, según tú, deshabilita las dos salidas al terminar el impulso.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Lo que ves es el **decaimiento lento** de la segunda simulación (1,49 A a los 0,2 ms son 149 mV en el shunt): la bobina está cortocircuitada por dos MOSFET del mismo lado, no devolviendo la energía al bus. El programa no está dejando las salidas en alta impedancia. Las causas típicas, por orden:

1. El programa pone IN1 = IN2 = 0 en vez de EN1 = EN2 = 0 (las dos órdenes parecen «apagar», pero una deja los MOSFET de abajo conduciendo).
2. Las patillas EN del módulo están puenteadas a nivel alto en la placa (mira su esquema: hay módulos que las dejan así para usarlos solo con las IN) y lo que escribe el ATmega en ellas no llega.
3. Los pines que el programa usa como EN no son los que van al módulo.

Para distinguirlas, mide la tensión de OUT1 y OUT2 durante el decaimiento: si las dos están cerca de 0 V, conducen los MOSFET de abajo (causas 1 o 2); si mides la tensión de las patillas EN del módulo y no siguen al programa, es la 2 o la 3. En un SRM de verdad, este fallo sería grave: la corriente seguiría en la fase cuando la inductancia empieza a bajar, el par se volvería negativo y el motor perdería par y se calentaría.
</details>

## Resumen

- Las máquinas de reluctancia dan par sin imanes ni devanados en el rotor: `T = ½·i²·dL/dθ` en hierro lineal. El signo de la corriente no importa; el de `dL/dθ` decide si la máquina empuja o frena.
- Un SRM tiene polos salientes en el estátor y en el rotor (6/4, 8/6). Cada fase se enciende un poco antes de que su inductancia empiece a subir y se apaga antes de la alineación; el paso de un 6/4 es de 30°.
- Su fuerza contraelectromotriz, `i·ω·dL/dθ`, crece con la velocidad: por encima de cierta velocidad, el troceo deja paso al pulso único y hay que adelantar el encendido.
- El convertidor es un semipuente asimétrico por fase: +V, 0 o −V en la bobina, sin cortocircuito de rama posible y con las fases independientes. Desmagnetizar contra el bus devuelve la energía del campo al condensador.
- Un SRM trabaja saturado porque así sube su razón de energía (del 45 % lineal al 64 % del ejemplo) y el inversor necesario baja. Sus defectos son el rizado de par y el ruido de las fuerzas radiales.
- El paso a paso es un SRM en lazo abierto; el híbrido añade un imán y dientes finos (200 pasos con 50 dientes).
- El SynRM tiene un estátor de inducción y un rotor con barreras de flujo: `T = 1,5·p·(Ld − Lq)·id·iq`, máximo por amperio a 45°, y un factor de potencia limitado a `(ξ − 1)/(ξ + 1)` por su razón de saliencia.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. En un SRM, ¿qué pasa si la corriente de una fase no ha llegado a cero cuando el rotor pasa la alineación? ¿Y si se enciende la fase cuando su inductancia está bajando?</summary>

Pasada la alineación, la inductancia baja (`dL/dθ < 0`), así que cualquier corriente que quede da par **negativo**, que frena el rotor. Una cola de corriente tras la alineación resta par y además calienta el motor sin provecho; por eso se apaga antes de la alineación, más antes cuanto mayor es la velocidad (la corriente tarda lo mismo en caer, pero el rotor recorre más grados en ese tiempo).

Encender a propósito mientras la inductancia baja es el modo **generador** (o freno regenerativo): el rotor, movido desde fuera, se aleja de la alineación contra la atracción de la fase, y ese trabajo mecánico vuelve como energía al bus en la desmagnetización. Es el mismo convertidor; solo cambian los ángulos.
</details>

<details class="ej" markdown="1">
<summary>2. Un SRM 8/6 gira a 1500 rpm. ¿A qué frecuencia se conmuta cada fase y con qué frecuencia golpea el rizado de par? ¿Por qué importa para el ruido?</summary>

Cada fase se enciende una vez por cada polo del rotor que pasa (`Nr` veces por vuelta), y los golpes de par aparecen en cada relevo entre fases, `fases × Nr` veces por vuelta:

```python
rps = 1500 / 60
print(rps * 6, "Hz por fase;", rps * 6 * 4, "Hz de rizado")  # => 150.0 Hz por fase; 600.0 Hz de rizado
```

150 Hz por fase y 600 Hz de rizado de par, en plena zona en la que el oído es sensible. Si alguna de esas frecuencias, o sus armónicos, coincide con un modo de vibración del anillo del estátor (su ovalización), el motor suena mucho más. Por eso el diseño acústico de un SRM mira las frecuencias de los modos del estátor y el control intenta suavizar el encendido y el apagado de las fases, aunque cueste algo de par.
</details>

<details class="ej" markdown="1">
<summary>3. Un asistente de IA propone, para una bomba de 7,5 kW que hoy usa un motor de inducción con variador, cambiar a un SynRM «porque no tiene pérdidas en el rotor y tiene mejor factor de potencia». ¿Qué parte es cierta?</summary>

La primera parte es cierta en lo esencial: sin jaula no hay pérdidas en el cobre del rotor, que en un motor de inducción son el deslizamiento por la potencia del entrehierro (capítulo 13), y el rendimiento de un buen SynRM puede ser mayor. La segunda, no: el factor de potencia de un SynRM está limitado por su saliencia,

```python
print(fp_maximo(6), fp_maximo(8))  # => 0.714 0.778
```

y con saliencias realistas sale por debajo del de un motor de inducción comparable (0,877 en el de referencia del libro). Lo que el asistente no dice es que eso obliga a un variador algo mayor (más corriente para la misma potencia), y que el SynRM no puede funcionar sin variador. Como la bomba ya tiene uno, el cambio puede tener sentido por rendimiento, pero hay que comprobar que el variador admite el control de un SynRM y tiene margen de corriente, o elegir una versión asistida por imanes.
</details>
