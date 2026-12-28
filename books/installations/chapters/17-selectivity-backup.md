# Selectividad y filiación

Un cortocircuito en una toma de la sala de ventas del local comercial de referencia no debería dejar a oscuras toda la tienda, parar la cámara frigorífica y apagar la caja. Si lo hace, la instalación está protegida (nadie se ha electrocutado y ningún cable ha ardido), pero mal coordinada: ha saltado un aparato que no tenía por qué. Que salte solo el más cercano a la falta se llama **selectividad**, y en un local de pública concurrencia es la diferencia entre una incidencia en un enchufe y un cierre con el público dentro.

Vas a ver los tres mecanismos con los que dos protecciones en serie se reparten el trabajo (corriente, tiempo y energía), por qué entre automáticos modulares la selectividad casi nunca es total, qué es la **filiación** y cómo se escalonan los diferenciales, con los modelos de los capítulos 15 y 16 y las corrientes de cortocircuito del local que calcula el capítulo 19.

## Para qué sirve la selectividad

Entre la falta y la red hay varios aparatos en serie: en el local, los fusibles de la caja de protección y medida (CPM), el interruptor general automático (IGA) del cuadro general, el automático de la línea del cuadro secundario y el del circuito. Todos ven la misma corriente. Si cada uno se elige solo para proteger su cable (capítulo 16), nada garantiza el orden en que actúan. La selectividad es justo eso: que ante una sobreintensidad en un punto dispare **solo** el aparato inmediatamente aguas arriba.

El REBT lo pide de forma general. La ITC-BT-19 (apartado 2.4) manda subdividir las instalaciones para que una avería en un punto afecte solo a una parte, «para lo cual los dispositivos de protección de cada circuito estarán adecuadamente coordinados y serán selectivos con los dispositivos generales de protección que les precedan». La ITC-BT-17 (apartado 1.2) añade que, si hay más de un diferencial en serie, «existirá una selectividad entre ellos». Y la Guía Técnica de la ITC-BT-22 recomienda proteger los circuitos secundarios contra cortocircuitos precisamente para garantizar la continuidad de servicio de los que no tienen la falta, lo que exige «la coordinación y selectividad de las protecciones».

Dos definiciones:

- **Selectividad total**: dispara solo el aparato de abajo para cualquier sobreintensidad posible en su punto, hasta la corriente de cortocircuito máxima que puede haber allí.
- **Selectividad parcial**: dispara solo el de abajo hasta cierta corriente, el **límite de selectividad** `Is`; por encima pueden disparar los dos. Si `Is` supera la corriente de cortocircuito máxima del punto, en la práctica es total.

!!! nota "Selectividad no es seguridad"
    Una instalación sin selectividad puede ser perfectamente segura: el aparato de arriba corta la falta y protege el cable. La selectividad es una cuestión de **continuidad de servicio**. Por eso el REBT la pide en términos generales y deja a quien proyecta la forma de conseguirla, y por eso a veces se sacrifica a cambio de otra cosa (lo verás con la filiación).

## Selectividad amperimétrica

La forma más sencilla de separar dos protecciones es por **corriente**: si el aparato de arriba tiene una corriente asignada mayor, sus umbrales también lo son, y una sobreintensidad pequeña solo hace actuar al de abajo. Gráficamente, en papel tiempo-corriente, la banda del de abajo tiene que quedar **entera a la izquierda y por debajo** de la del de arriba hasta la corriente de cortocircuito de su punto. Para comprobarlo hay que enfrentar el caso peor de cada uno: el **borde lento** del de abajo (lo más tarde que puede disparar) con el **borde rápido** del de arriba (lo antes que puede hacerlo).

Con el modelo de bimetal del capítulo 15 (banda rápida con `k = 1,15` y `τ = 60 s`, lenta con `k = 1,40` y `τ = 140 s`) y los umbrales magnéticos de la UNE-EN 60898-1, el tiempo de cada borde es:

```python
import math

BANDA = {"rapido": (1.15, 60.0), "lento": (1.40, 140.0)}   # (k, τ) del bimetal (capítulo 15)
MAGNETICO = {"B": (3, 5), "C": (5, 10), "D": (10, 20)}     # umbrales, en múltiplos de In
INSTANTANEO = 0.01                                            # s: «dentro del primer semiciclo»


def t_disparo(i, i_n, curva, borde):
    """Tiempo de disparo (s) del borde «rapido» o «lento» de la banda de un automático."""
    m = i / i_n
    bajo, alto = MAGNETICO[curva]
    if m >= (bajo if borde == "rapido" else alto):
        return INSTANTANEO
    k, tau = BANDA[borde]
    if m <= k:
        return math.inf
    return tau * math.log(m * m / (m * m - k * k))


print(round(t_disparo(100, 16, "C", "lento"), 2))   # => 7.21
print(round(t_disparo(100, 63, "C", "rapido"), 1))  # => 44.7
```

Con 100 A, el C16 puede tardar hasta 7,2 s (su magnético no garantiza nada por debajo de 10·In = 160 A) y el C63 puede disparar, como muy pronto, a los 45 s. El de abajo va antes. Para encontrar el límite de selectividad basta recorrer las corrientes desde la asignada del de abajo hasta la de cortocircuito de su punto y buscar la primera en la que el de arriba **puede** ir antes. Un barrido logarítmico la encuentra y una bisección la afina:

```python
def antes_arriba(i, arriba, abajo):
    (in1, c1), (in2, c2) = arriba, abajo
    t1 = t_disparo(i, in1, c1, "rapido")
    return t1 < math.inf and t1 <= t_disparo(i, in2, c2, "lento")


def limite_selectividad(arriba, abajo, i_max, pasos=400):
    """Primera corriente (A) a la que el de arriba puede disparar antes que el de abajo, o None."""
    in2 = abajo[0]
    anterior = in2
    for n in range(1, pasos + 1):
        i = in2 * (i_max / in2) ** (n / pasos)
        if antes_arriba(i, arriba, abajo):
            lo, hi = anterior, i
            for _ in range(60):
                medio = (lo + hi) / 2
                lo, hi = (lo, medio) if antes_arriba(medio, arriba, abajo) else (medio, hi)
            return hi
        anterior = i
    return None
```

El IGA del local es un C63 y en su cuadro hay circuitos de tomas con C16 y uno de alumbrado con B10. El capítulo 19 calcula en ese cuadro unos 2,4 kA de cortocircuito fase-neutro y 4,9 kA trifásico, y alimenta el cuadro secundario con un C50:

```python
print(round(limite_selectividad((63, "C"), (16, "C"), 2440)))   # => 315
print(round(limite_selectividad((63, "C"), (10, "B"), 2440)))   # => 315
print(round(limite_selectividad((63, "C"), (50, "C"), 4919)))   # => 73
print(round(limite_selectividad((32, "C"), (16, "C"), 2440)))   # => 160
print(limite_selectividad((63, "C"), (16, "C"), 300))           # => None
```

Cuatro lecturas:

1. **C63 sobre C16**: selectividad hasta 315 A, que es 5·63, el umbral magnético bajo del IGA. Por debajo, los bimetales están bien separados; por encima, el IGA puede disparar en el primer semiciclo, igual que el C16. Con 2,4 kA en el cuadro, un cortocircuito franco en una toma cercana deja a oscuras toda la tienda: selectividad **parcial**.
2. **C63 sobre B10**: el mismo límite. Da igual lo sensible que sea el de abajo: en un cortocircuito los dos son instantáneos y manda el umbral del de arriba.
3. **C63 sobre C50** (la línea del cuadro secundario): falla a 73 A, en plena zona térmica. Una relación de corrientes asignadas de 63/50 = 1,26 no basta, ni tampoco una de 1,6 (un C63 sobre un C40 falla a 84 A) para separar las bandas de bimetal; con el modelo del libro hace falta llegar a 2. Por eso las guías de los fabricantes hablan de una relación «de al menos 1,6 a 2» según la dispersión de sus aparatos: es un dato de cada familia, no una ley.
4. **Hasta 300 A**, C63 y C16 son selectivos: si el cortocircuito está al final de un circuito largo, donde la corriente es pequeña, la selectividad amperimétrica basta.

![Gráfica tiempo-corriente en escala doble logarítmica, corriente de 10 A a 5000 A y tiempo de 0,005 s a 10 000 s. Dos bandas de disparo rellenas: la de un automático C16, a la izquierda, con su zona térmica desde unos 18 A y su caída vertical entre 80 y 160 A; y la de un C63, a la derecha, con su zona térmica desde unos 72 A y su caída vertical entre 315 y 630 A. Las dos bandas no se tocan hasta 315 A. Una línea vertical discontinua en 315 A lleva el rótulo «límite de selectividad» y otra en 2440 A, «Ik en el cuadro: 2440 A» (el cortocircuito fase-neutro en el cuadro general). Entre las dos, por debajo de 0,01 s, las dos bandas se solapan en la franja de disparo instantáneo.](figures/17-breaker-selectivity.svg "Selectividad amperimétrica entre el IGA C63 y un circuito C16: total hasta 315 A, parcial por encima")

!!! nota "El modelo del libro no es un aparato"
    Los bordes que usa `t_disparo` son el sobre que cumple la UNE-EN 60898-1, no la curva de un fabricante. Las hojas reales tienen bandas más estrechas y algunos fabricantes garantizan selectividad algo por encima del umbral magnético de arriba. Lo que nunca puedes hacer es sacar una selectividad mayor de las curvas que de las tablas del fabricante.

## Por encima del magnético: las tablas

En la zona instantánea las dos curvas caen a la vez al suelo de la gráfica y el papel tiempo-corriente ya no sirve: los tiempos son de milisegundos y lo que decide es la dinámica del corte, el arco y la limitación del capítulo 15. Aun así, hay combinaciones que son selectivas muy por encima del umbral de arriba, por dos efectos que el papel no muestra:

- el de abajo **limita** la corriente: la cresta real queda muy por debajo de la presunta, y si no llega al umbral del magnético de arriba, este ni se entera;
- el magnético de arriba necesita **tiempo** y energía para mover su percutor; si el de abajo corta antes, el de arriba puede no completar su disparo aunque la corriente haya superado el umbral un instante.

Ninguna de las dos cosas se puede calcular con la norma: dependen de la construcción de los dos aparatos. Por eso los fabricantes publican **tablas de selectividad** ensayadas para parejas concretas, siguiendo el anexo A de la IEC 60947-2. Un ejemplo público: en el *Manual técnico de instalaciones eléctricas* de ABB (2.ª edición en español, 2007), la tabla MCB-MCB a 415 V para un S200 de curva C de 16 A aguas abajo da estos límites de selectividad según el aparato de arriba (todos de curva D):

| Aguas arriba | S500 D32 | S500 D40 | S500 D50 | S500 D63 | S290 D80 | S290 D100 |
|---|---|---|---|---|---|---|
| Límite de selectividad con un S200 C16 | — | — | 2 kA | 3 kA | 4,5 kA | 7 kA |

Un guion quiere decir que la tabla no garantiza nada más allá de la selectividad amperimétrica. Fíjate en lo que dice la tabla: con un D63 de arriba, el umbral magnético está entre 630 y 1260 A, pero la pareja es selectiva hasta 3 kA. La diferencia la ponen la limitación del S200 y la inercia del S500. Y fíjate en lo que no dice: esa cifra vale **para esa pareja** de esa marca, no para «un D63 y un C16» cualesquiera.

En el local, con un C63 de arriba y 2,4 kA, la conclusión honrada es que la selectividad es parcial; si se quiere total hay que cambiar algo (un IGA de curva D, otra gama, un escalón intermedio). El capítulo 19 decide.

## Selectividad cronométrica

La segunda forma de separar dos aparatos es por **tiempo**: dar al de arriba un **retardo intencionado** en la zona de cortocircuito, para que el de abajo tenga tiempo de cortar. Es como se escalonan los relés de una red de distribución (capítulo 17 de *Sistemas eléctricos de potencia*) y, en baja tensión, lo hacen los interruptores de caja moldeada y los de bastidor abierto con relé electrónico: tienen una protección de **corto retardo** que se ajusta en corriente y en tiempo (escalones típicos de 0,1 a 0,4 s).

Un automático que espera 0,3 s con 20 kA tiene que **aguantar** esa corriente cerrado sin soldar ni abrir sus contactos. La IEC 60947-2 lo recoge en su **categoría de utilización**:

- **Categoría A**: sin retardo intencionado en cortocircuito; no está pensado para ser selectivo por tiempo (los automáticos modulares y la mayoría de los de caja moldeada).
- **Categoría B**: admite retardo y tiene declarada una **intensidad admisible de corta duración** `Icw`, la corriente que aguanta cerrado durante un tiempo dado (la norma usa valores entre 0,05 y 1 s).

El retardo tiene un precio que paga **el cable**: durante ese tiempo, el conductor de la línea que sale del aparato recibe `Ik²·t`. La condición adiabática del capítulo 16 da la sección mínima que lo aguanta:

```python
def seccion_minima(ik, t, k):
    """Sección (mm²) que aguanta Ik (A) durante t (s) sin pasar de su temperatura de cortocircuito."""
    return ik * math.sqrt(t) / k


print(round(seccion_minima(20000, 0.4, 143), 1))   # => 88.5
print(round(seccion_minima(20000, 0.1, 143), 1))   # => 44.2
```

Con 20 kA y 0,4 s de retardo, un cable de cobre con XLPE necesita al menos 88,5 mm² (95 mm² normalizados) solo para sobrevivir al tiempo de espera, aunque la carga pida mucho menos. Con 0,1 s, la mitad. Por eso la selectividad cronométrica es propia de los cuadros generales de las instalaciones grandes, con barras y cables gruesos, y no de un local como el de referencia, donde todos los aparatos son de categoría A. El ejemplo del manual de ABB citado arriba es justo ese: entre un interruptor de bastidor abierto de 1250 A y uno de caja moldeada de 400 A la selectividad es cronométrica.

## Selectividad energética

La tercera forma compara **energías**. Cuando el aparato de abajo es muy limitador, corta en pocos milisegundos y deja pasar una `I²t` pequeña. Si esa `I²t` no basta para que el de arriba actúe, son selectivos aunque los dos estén en su zona instantánea. Es el mecanismo que explica las tablas de los automáticos y, sobre todo, la selectividad entre fusibles.

### Fusible sobre fusible

Un fusible no se dispara: se funde, y para fundirse necesita una `I²t` de **prearco**. Si la `I²t` **total** que deja pasar el fusible de abajo (prearco más arco) es menor que la `I²t` de prearco del de arriba, el de arriba no llega a fundirse. Los fabricantes lo resumen en una relación de calibres. La especificación GSCL004 de Enel, que copia los criterios de la IEC 60269, da como selectivos dos fusibles gG cuyas corrientes asignadas estén en la relación **1:1,6** (por ejemplo, 100 A sobre 63 A o 160 A sobre 100 A). Es la razón de que la serie de calibres normalizados (25, 40, 63, 100, 160…) avance más o menos en ese factor.

### Fusible sobre automático

Es el caso de la CPM del local: fusibles gG de 100 A encima del IGA C63 y de todos los automáticos del cuadro. El de arriba (el fusible) se funde si recibe su `I²t` de prearco; el de abajo (el automático) deja pasar su `I²t` de corte. Para esta comparación la GSCL004 publica la `I²t` de prearco **mínima** de cada calibre gG: para el de 100 A, 16.000 A²s (con 4 kA). Del automático, lo único que la norma garantiza es su clase de limitación (capítulo 15):

```python
PREARCO_MIN_GG = {63: 6300, 80: 10000, 100: 16000, 125: 24000, 160: 42500}   # A²s, GSCL004
CLASE3_C_6KA = {16: 40000, 32: 52000, 40: 63000, 63: 75000}                  # A²s, clase 3


print(CLASE3_C_6KA[16] < PREARCO_MIN_GG[100])   # => False
print(CLASE3_C_6KA[63] < PREARCO_MIN_GG[100])   # => False
print(CLASE3_C_6KA[16] < PREARCO_MIN_GG[160])   # => True
```

Con las cifras de la norma, ni el C16 ni el C63 son selectivos con el gG 100 A: la clase 3 les permite dejar pasar 40.000 y 75.000 A²s a su poder de corte, y el fusible puede empezar a fundir con 16.000. Pero la clase es un techo, no un valor: la `I²t` real depende de la corriente de cortocircuito de verdad, que en el local es menor que el poder de corte. La sección «Con el ordenador» lo estima con el automático de juguete del capítulo 15; la respuesta firme la da, otra vez, la tabla de selectividad fusible-automático del fabricante.

Un fusible fundido en la CPM no es una molestia menor: está precintado por la distribuidora y su reposición no la hace el titular del local. Por eso, aunque la CPM no sea parte de la instalación interior, la selectividad del IGA con esos fusibles merece una línea en la memoria.

## Filiación: la protección de acompañamiento

La filiación es lo contrario de la selectividad, y a veces es justo lo que se necesita. El problema que resuelve es este: en un punto la corriente de cortocircuito presunta es mayor que el poder de corte del aparato que se quiere poner allí. El capítulo 3 tenía el ejemplo de una cafetería con 8,4 kA en un cuadro y un IGA de 4,5 kA.

La solución obvia es un aparato de más poder de corte. La otra es que **un aparato limitador aguas arriba ayude a cortar**: con una falta grande abre a la vez que el de abajo, limita la cresta y la energía, y la pareja corta más de lo que podría el de abajo solo. Es la **protección de acompañamiento** (*back-up*) que la Guía Técnica de la ITC-BT-22 llama protección «serie o de acompañamiento», y que el REBT admite porque la ITC-BT-22 exige que la falta se corte, no que la corte un aparato determinado.

Igual que la selectividad por encima del magnético, la filiación **solo** vale con tablas del fabricante, ensayadas para cada pareja. En el manual de ABB citado, la tabla MCB-MCB a 415 V da para un S200L (6 kA) aguas abajo:

| Aguas arriba | S200 (10 kA) | S200M (15 kA) | S200P (25 kA) | S500 (50 kA) |
|---|---|---|---|---|
| Poder de corte de la pareja | 10 kA | 15 kA | 25 kA | 50 kA |

Un aparato de 6 kA, acompañado por otro de 15 kA, corta hasta 15 kA. Lo que cuesta se ve en la palabra «acompañamiento»: para ayudar, **el de arriba tiene que abrir**, de modo que con faltas grandes la filiación renuncia a la selectividad. La decisión de quien proyecta es elegir, punto a punto, qué le importa más: el coste de los aparatos de abajo o la continuidad de servicio.

En el local de referencia no hace falta: con unos 4,9 kA trifásicos en el cuadro general, un IGA y unos automáticos de 6 kA cortan solos. En el capítulo 19 comprobarás que también en el cuadro secundario la corriente queda por debajo.

## Diferenciales en cascada

Los diferenciales tienen el mismo problema y dos herramientas parecidas. En el local habrá diferenciales de 30 mA en los grupos de tomas y alumbrado (la ITC-BT-24 reconoce los de 30 mA o menos como protección complementaria contra contactos directos, y en circuitos que usa el público son lo razonable) y uno de más corriente aguas arriba en la cabecera de cada grupo. Si un defecto a tierra en una toma dispara también el de arriba, se va media tienda. El REBT lo prevé en la ITC-BT-24: «con miras a la selectividad pueden instalarse dispositivos de corriente diferencial-residual temporizada (por ejemplo del tipo "S") en serie con dispositivos de protección diferencial-residual de tipo general», y en esquema TT con un tiempo de funcionamiento de 1 s como máximo.

### Por sensibilidad: selectividad parcial

Un diferencial de corriente asignada `IΔn` no debe disparar por debajo de `IΔn/2` y debe disparar a `IΔn`. Si el de arriba tiene `IΔ1 > 2·IΔ2`, una corriente de defecto entre `IΔ2` y `IΔ1/2` dispara el de abajo y es demasiado pequeña para el de arriba. Es la regla que publican los fabricantes (la guía de ABB, por ejemplo) y es **parcial**: un defecto franco, de amperios, supera las dos sensibilidades y los dos diferenciales instantáneos disparan a la vez.

### Por tiempo: el tipo S

Para que la selectividad sea **total**, el de arriba tiene que ser de tipo **S** (selectivo, con retardo) y además cumplir la regla de sensibilidad. Las normas de los diferenciales (UNE-EN 61008 y 61009) fijan unas ventanas de tiempo para cada múltiplo de `IΔn` que hacen posible el escalonamiento: el general tiene un tiempo **máximo** de corte; el S, además, un tiempo **mínimo** de no actuación. El catálogo de ABB citado las resume así:

| Tipo | 1·IΔn | 2·IΔn | 5·IΔn | 500 A |
|---|---|---|---|---|
| General (corta como mucho en) | 0,3 s | 0,15 s | 0,04 s | 0,04 s |
| S (no dispara antes de – corta como mucho en) | 0,13–0,5 s | 0,06–0,2 s | 0,05–0,15 s | 0,04–0,15 s |

La condición de selectividad es que el general de abajo **haya cortado** antes de que el S de arriba **pueda** empezar a disparar. Como los dos ven la misma corriente pero en múltiplos distintos de su `IΔn`, hay que comparar cada uno en su columna:

```python
CORTE_GENERAL = [(1, 0.3), (2, 0.15), (5, 0.04)]     # (múltiplo de IΔn, corta como mucho en s)
NO_DISPARO_S = [(1, 0.13), (2, 0.06), (5, 0.05)]     # (múltiplo de IΔn, no dispara antes de s)
NO_DISPARO_S_500A = 0.04                              # columna de 500 A


def corte_maximo(m):
    """Tiempo máximo de corte de un diferencial general a m veces su IΔn (m ≥ 1)."""
    return next(t for multiplo, t in reversed(CORTE_GENERAL) if m >= multiplo)


def no_disparo_minimo(m, selectivo):
    """Lo antes que puede disparar el diferencial de arriba a m veces su IΔn."""
    if m < 0.5:
        return math.inf                     # por debajo de IΔn/2 no puede disparar
    if not selectivo:
        return 0.0                          # un general puede disparar enseguida
    return next((t for multiplo, t in NO_DISPARO_S if m <= multiplo), NO_DISPARO_S_500A)


def selectivos_rcd(i_defecto, arriba, abajo):
    (idn1, s1), idn2 = arriba, abajo
    return no_disparo_minimo(i_defecto / idn1, s1) > corte_maximo(i_defecto / idn2)
```

Con 300 mA tipo S arriba y 30 mA general abajo:

```python
for i_defecto in (0.1, 0.5, 1.5):
    print(i_defecto, selectivos_rcd(i_defecto, (0.3, True), 0.03))
```

```text
0.1 True
0.5 True
1.5 True
```

Y con dos generales, uno de 100 mA y otro de 30 mA:

```python
print(selectivos_rcd(0.04, (0.1, False), 0.03))    # => True
print(selectivos_rcd(0.06, (0.1, False), 0.03))    # => False
```

Hasta 50 mA (la mitad de 100 mA), selectivos; por encima, no. Falta el caso que importa en un esquema TT: un defecto franco entre una fase y una masa. La corriente la limita el bucle de tierra (capítulo 11): con la tierra del local (`RA = 6,7 Ω`) y la del centro de transformación (`RB = 20 Ω`):

```python
i_franco = 230 / (6.7 + 20)
print(round(i_franco, 2), round(i_franco / 0.3, 1))       # => 8.61 28.7
print(selectivos_rcd(i_franco, (0.3, True), 0.03))         # => False
```

8,6 A son casi 29 veces la sensibilidad del S de 300 mA: más allá de 5·IΔn, donde la norma ya solo fija la columna de 500 A, y en ella el mínimo del S (0,04 s) coincide con el máximo del general (0,04 s). La norma sola no separa los dos aparatos con defectos grandes; lo que lo garantiza son, otra vez, las tablas del fabricante. La de ABB da selectividad **total** para un 300 mA tipo S sobre un 30 mA instantáneo de su gama. Es la combinación que usa el local: S de 300 mA en la cabecera de cada grupo y 30 mA instantáneos en los circuitos.

![Gráfica tiempo-corriente diferencial en escala doble logarítmica, corriente de defecto de 10 mA a 10 A y tiempo de 0,01 s a 1 s. Una línea escalonada, la del diferencial general de 30 mA, marca su tiempo máximo de corte: 0,3 s desde 30 mA, 0,15 s desde 60 mA y 0,04 s desde 150 mA hasta el final. Una banda rellena, la del diferencial de tipo S de 300 mA, va entre su tiempo mínimo de no actuación (0,13 s hasta 300 mA, 0,06 s hasta 600 mA, 0,05 s hasta 1,5 A y 0,04 s después) y su tiempo máximo de corte (0,5, 0,2 y 0,15 s), y empieza en 150 mA, la mitad de su sensibilidad. La línea del general queda siempre por debajo de la banda del S hasta 1,5 A; por encima, las dos tocan 0,04 s. Una línea vertical discontinua en 8,6 A marca el defecto franco del local en esquema TT.](figures/17-rcd-selectivity.svg "Diferencial S de 300 mA sobre uno general de 30 mA: la norma los separa hasta 5·IΔn; más allá, manda el fabricante")

Dos detalles más. El retardo del S no compromete la seguridad en el TT del local: con 300 mA y 6,7 Ω, la tensión de contacto en la masa del defecto es de 2 V, muy lejos de 50 V, y el S corta como mucho en 0,5 s, por debajo del segundo que permite la ITC-BT-24. Y la regla del doble de sensibilidad no es un adorno: con un S de 100 mA sobre un general de 100 mA, a 1·IΔn el S puede disparar a los 0,13 s y el general tardar hasta 0,3 s, así que con corrientes de defecto pequeñas no son selectivos.

## Con el ordenador

Simula con ngspice el automático de juguete del capítulo 15 (un arco que aparece al milisegundo, sube a 500 V en otro milisegundo y se opone a la corriente) con las dos faltas que interesan en el cuadro general del local: la fase-neutro de un circuito de tomas, de 2,4 kA presuntos, y la trifásica, de 4,9 kA. Las impedancias de cada bucle conservan su relación X/R real (0,46 y 0,65, la de cables más que la de transformador) y están ajustadas para dar esas corrientes con 230 V:

```spice
Automatico de juguete con las faltas del cuadro general del local
* Red de 230 V eficaces que empieza en su pico
Vred red 0 SIN(0 325.27 50 0 0 90)
* Falta fase-neutro de 2,4 kA presuntos (X/R = 0,46)
R1 red a1 85.65m
L1 a1 b1 124.4u
Vm1 b1 c1 0
B1 c1 0 V = 500*min(1, max(0, (time-1m)/1m))*tanh(i(Vm1))
* Falta trifasica de 4,9 kA presuntos (X/R = 0,65), por fase
R3 red a3 39.19m
L3 a3 b3 81.18u
Vm3 b3 c3 0
B3 c3 0 V = 500*min(1, max(0, (time-1m)/1m))*tanh(i(Vm3))
.control
tran 1u 10m 0 1u uic
meas tran pico1 max i(Vm1)
meas tran pico3 max i(Vm3)
let e1 = i(Vm1)*i(Vm1)
let e3 = i(Vm3)*i(Vm3)
meas tran i2t1 integ e1 from=0 to=10m
meas tran i2t3 integ e3 from=0 to=10m
meas tran sube when i(Vm1)=630 rise=1
meas tran baja when i(Vm1)=630 fall=1
let encima = baja - sube
print pico1  $ => 2,00 kA
print i2t1  $ => 4,57 kA ±1 %
print encima  $ => 1,87 ms
print pico3  $ => 3,48 kA
print i2t3  $ => 14,4 kA ±1 %
.endc
.end
```

Las `I²t` salen en A²s (ngspice las imprime con prefijo: 4,57 k son 4.570 A²s). Tres conclusiones:

- **Con el IGA C63**: la falta fase-neutro, aun limitada, sube hasta 2,0 kA y pasa 1,9 ms por encima de 630 A, el umbral alto del magnético del IGA. Es imposible que el IGA no se entere: con dos automáticos modulares de curva C, la selectividad en el cuadro general se queda en los 315 A amperimétricos (o en lo que diga la tabla del fabricante, que para parejas de curva C suele ser poco más).
- **Con el fusible gG 100 A**: el automático de juguete deja pasar unos 4.600 A²s en la falta fase-neutro y 14.400 en la trifásica, por debajo de los 16.000 de prearco mínimo del fusible. Si el aparato real se pareciera al juguete, la pareja sería selectiva. Pero el margen en la trifásica es del 10 %, el juguete no es un aparato y la clase 3 permite mucho más: es exactamente el caso en el que hay que ir a la tabla.
- **El juguete enseña el mecanismo**, no el dato. Cambia el arco a 400 V o la separación de los contactos a 1,5 ms y mira cómo se mueven la cresta y la `I²t`: eso es lo que separa una gama de otra.

## Avería

Un estudio sobre papel. Una cafetería pequeña tiene un cuadro con un IGA C40 bipolar, un diferencial general de 30 mA instantáneo justo debajo y, más abajo, un diferencial de 30 mA por grupo de circuitos (alumbrado, tomas, cocina). Los circuitos van con automáticos C10 a C25. En una semana pasan dos cosas: un día, un defecto de aislamiento en la cafetera (fase a la carcasa metálica, unido a tierra) deja sin luz todo el local; otro día, un cortocircuito en la clavija de una tostadora, en una toma a pocos metros del cuadro, también lo apaga todo, y además se encuentra disparado el IGA. El titular pregunta por qué una avería en un aparato apaga el local entero, si cada grupo tiene «su» diferencial y cada circuito «su» automático. El cálculo de cortocircuito de la memoria da unos 1,2 kA fase-neutro en esa toma.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

Son dos fallos de coordinación distintos.

**El defecto a tierra.** El diferencial general y el del grupo son los dos de 30 mA e instantáneos. No hay selectividad posible: ni por sensibilidad (hace falta `IΔ1 > 2·IΔ2`) ni por tiempo (hace falta que el de arriba sea S). Con un defecto franco, los dos ven muchas veces su sensibilidad y disparan a la vez; cuál abre antes es cuestión de suerte, y casi siempre se ven los dos disparados. Además, la ITC-BT-17 permite prescindir del diferencial general si cada circuito o grupo tiene el suyo. Las soluciones las decide quien proyecta: quitar el general (si todos los circuitos quedan protegidos por los de grupo) o sustituirlo por uno de tipo S de 300 mA.

**El cortocircuito.** Con 1,2 kA, el automático del circuito y el IGA están los dos en su zona instantánea:

```python
print(round(limite_selectividad((40, "C"), (16, "C"), 1200)))   # => 200
```

Selectividad solo hasta 200 A (5·40). Con un IGA de 40 A y automáticos modulares de curva C, cualquier cortocircuito franco cerca del cuadro puede disparar el IGA. No es un defecto del IGA: es una cuestión de diseño. Para mejorarla habría que consultar las tablas del fabricante (un IGA de curva D o de otra gama puede dar más) o aceptar la selectividad parcial y explicarlo. Lo que no vale es subir el IGA por encima de lo que permiten la derivación individual o la potencia contratada para «ganar selectividad».
</details>

## Resumen

- Selectividad es que dispare solo el aparato inmediatamente aguas arriba de la falta. El REBT la pide en general (ITC-BT-19, 2.4) y entre diferenciales en serie (ITC-BT-17, 1.2). Es continuidad de servicio, no seguridad.
- **Amperimétrica**: el borde lento de la banda de abajo debe quedar a la izquierda del borde rápido de la de arriba. Entre automáticos modulares, el límite de selectividad es como mucho el umbral magnético bajo del de arriba (315 A para un C63) y en la zona térmica hace falta una relación de corrientes asignadas de 1,6 a 2.
- Por encima del magnético solo valen las **tablas del fabricante** (IEC 60947-2, anexo A), que recogen la limitación del de abajo y la inercia del de arriba para parejas concretas.
- **Cronométrica**: retardo intencionado en aparatos de categoría B (con `Icw`); el cable aguas abajo tiene que aguantar `Ik²·t` durante el retardo.
- **Energética**: la `I²t` que deja pasar el de abajo, menor que la que dispara o funde el de arriba. Entre fusibles gG, relación de calibres 1:1,6; entre fusible y automático, la `I²t` de prearco mínima del fusible frente a la del automático (la clase 3 es solo un techo).
- **Filiación**: un aparato limitador aguas arriba ayuda a cortar a uno de menor poder de corte; solo con tablas del fabricante y a costa de la selectividad.
- **Diferenciales**: parcial con `IΔ1 > 2·IΔ2`; total con el de arriba de tipo S y la misma regla. Con defectos de varios amperios la norma deja de separarlos y manda la tabla del fabricante. En TT, el S corta en menos de 1 s.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero dice: «Si el IGA es de 63 A y los circuitos de 16 A, la relación es de casi 4, así que son selectivos de sobra». ¿En qué tiene razón y en qué no?</summary>

Tiene razón en la zona de sobrecargas: con una relación de 4, las bandas térmicas están muy separadas y un circuito sobrecargado disparará siempre antes que el IGA. No la tiene en cortocircuito. La relación de corrientes asignadas no dice nada sobre lo que pasa por encima de 5·63 = 315 A, donde el magnético del IGA puede actuar en el primer semiciclo, igual que el del circuito. Con los 2,4 kA del cuadro del local, un cortocircuito franco cerca del cuadro está casi ocho veces por encima de ese límite. La selectividad es total solo si la corriente de cortocircuito máxima en el punto del aparato de abajo queda por debajo del límite de selectividad, y eso exige mirar la corriente de cortocircuito, no la relación de calibres.
</details>

<details class="ej" markdown="1">
<summary>2. Con `limite_selectividad`, ¿qué corriente asignada mínima necesita un automático de curva C aguas arriba de un C25 para que la selectividad sea total con 400 A de cortocircuito en el punto del C25? ¿Y si el de arriba fuera de curva D?</summary>

Basta probar los calibres normalizados por orden:

```python
calibres = (32, 40, 50, 63, 80, 100)
print([c for c in calibres if limite_selectividad((c, "C"), (25, "C"), 400) is None])
# [100]
print([c for c in calibres if limite_selectividad((c, "D"), (25, "C"), 400) is None])
# [50, 63, 80, 100]
```

Con curva C hace falta un C100. Un C63 no basta porque su umbral magnético bajo es de 315 A, y un C80 se queda justo en el límite: su umbral bajo son exactamente 400 A, y en el límite la bisección lo da, con razón, por no selectivo (con 400 A el C80 ya puede disparar en el primer semiciclo). Con curva D basta un D50, cuyo magnético no actúa por debajo de 500 A; un D40 (400 A) tiene el mismo problema que el C80. Esa es la razón por la que los aparatos de cabecera de curva D son habituales cuando se busca selectividad: suben el umbral sin subir la corriente asignada, y con ella la sección del cable que protegen. El precio es que su longitud máxima protegida (capítulo 16) es la mitad que la de un C del mismo calibre.
</details>

<details class="ej" markdown="1">
<summary>3. En la memoria técnica de una tienda de ropa se lee: «Selectividad total garantizada entre el diferencial general de 300 mA y los diferenciales de 30 mA de los circuitos». El esquema unifilar muestra un 300 mA de tipo AC, sin la marca S. ¿Es cierta la frase? ¿Qué pedirías?</summary>

No es cierta tal como está. Sin la marca S, el de 300 mA es un diferencial general, instantáneo. La regla de sensibilidad (`300 > 2·30`) le da selectividad **parcial**: hasta 150 mA (la mitad de su sensibilidad) solo puede disparar el de 30 mA. Por encima, los dos pueden disparar a la vez:

```python
print(selectivos_rcd(0.12, (0.3, False), 0.03))    # => True
print(selectivos_rcd(0.5, (0.3, False), 0.03))     # => False
```

Un defecto franco en esquema TT da varios amperios, así que en el caso más habitual la selectividad no existe. Para que la frase fuera cierta haría falta un 300 mA de tipo S y, para los defectos francos, la tabla de selectividad del fabricante para esa pareja. Pedirías que la memoria cite el tipo exacto del aparato de cabecera y la tabla en la que se apoya, o que corrija la frase a «selectividad parcial hasta 150 mA».
</details>
