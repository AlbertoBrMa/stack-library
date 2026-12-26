# Calor, humedad y vibración

Casi todos los mecanismos del capítulo 3 tienen un acelerador común: el **calor**. El electrolito se evapora más deprisa, los átomos del metal migran más deprisa, la corrosión avanza más deprisa. Por eso un aparato dentro de una caja cerrada al sol dura menos que el mismo aparato en una estantería, y por eso los fabricantes ensayan a 125 °C para predecir lo que pasará a 40. La humedad es el segundo acelerador, y no actúa sola: necesita contaminación y tensión para corroer, y temperatura para entrar. La vibración y los ciclos de temperatura atacan por otro lado, con fatiga mecánica.

Este capítulo pone números a cada acelerador. La **ecuación de Arrhenius** y lo que de verdad significa la famosa **regla de los 10 °C** (con una comprobación numérica de cuándo vale y cuándo no); los **ensayos acelerados** (HALT, HASS) y qué se puede y qué no se puede concluir de ellos; la fatiga de las soldaduras con **Coffin-Manson** y su versión de **Norris-Landzberg**; la humedad con el modelo de **Peck**; la **corrosión**, el **polvo higroscópico** y los **whiskers** de estaño que aparecieron con la directiva RoHS; y la vibración. Todas las ecuaciones de este capítulo son **empíricas**: ajustes a datos de ensayos, con parámetros que cambian de un material y un mecanismo a otro. Sirven para comparar y para extrapolar con prudencia, no para predecir con decimales.

## Arrhenius: por qué el calor lo acelera casi todo

Muchos mecanismos de fallo son, en el fondo, reacciones químicas o procesos de difusión: átomos que tienen que saltar una barrera de energía para moverse o reaccionar. La fracción de átomos con energía suficiente para saltarla crece exponencialmente con la temperatura, y eso lo describe la ecuación que Svante Arrhenius propuso en 1889 para la velocidad de las reacciones químicas:

velocidad ∝ exp(−Ea / kT)

donde **Ea** es la **energía de activación** (la altura de la barrera, en electronvoltios), **k** la constante de Boltzmann (8,617·10⁻⁵ eV/K) y **T** la temperatura absoluta, en kelvin. Si la velocidad del daño sigue esa ley, el tiempo hasta el fallo es inversamente proporcional a ella, y el cociente entre la vida a dos temperaturas es el **factor de aceleración**:

AF = exp[(Ea/k)·(1/T_uso − 1/T_ensayo)]

Lo importante de la fórmula es que **todo depende de Ea**, y Ea depende del mecanismo. La nota de Renesas que usó el capítulo 2 da una tabla para semiconductores: defectos del óxido y del silicio, de 0,3 a 0,5 eV; corrosión, 0,45 eV; defectos de montaje, de 0,5 a 0,7 eV; electromigración, 0,6 eV en pistas de aluminio y 0,9 eV en contactos; contaminación, 1,0 eV; inyección de carga, 1,3 eV. Y propone 0,7 eV «para un mecanismo desconocido». Con esas cifras, el mismo ensayo de 125 °C acelera de forma muy distinta cada mecanismo:

```python
import math

K = 8.617e-5   # eV/K

def af_arrhenius(ea, t_uso_c, t_ensayo_c):
    t_uso, t_ensayo = t_uso_c + 273.15, t_ensayo_c + 273.15
    return math.exp(ea / K * (1 / t_uso - 1 / t_ensayo))

for nombre, ea in (("óxido", 0.4), ("corrosión", 0.45), ("Al, electromigración", 0.6),
                   ("desconocido", 0.7), ("contactos y vías", 0.9), ("contaminación", 1.0)):
    print(f"{nombre:22s} Ea = {ea:4.2f} eV  AF(40 → 125 °C) = {af_arrhenius(ea, 40, 125):7.0f}")
print(round(af_arrhenius(0.7, 40, 125)))  # => 254
```

```text
óxido                  Ea = 0.40 eV  AF(40 → 125 °C) =      24
corrosión              Ea = 0.45 eV  AF(40 → 125 °C) =      35
Al, electromigración   Ea = 0.60 eV  AF(40 → 125 °C) =     115
desconocido            Ea = 0.70 eV  AF(40 → 125 °C) =     254
contactos y vías       Ea = 0.90 eV  AF(40 → 125 °C) =    1237
contaminación          Ea = 1.00 eV  AF(40 → 125 °C) =    2729
```

Mil horas a 125 °C equivalen a 24 000 horas a 40 °C para un defecto del óxido, y a 2,7 millones de horas para uno de contaminación. Si un ensayo acelerado se analiza con una Ea que no es la del mecanismo que de verdad domina, la extrapolación puede equivocarse en un factor diez o cien. Y fíjate en la consecuencia de diseño: **los mecanismos de Ea baja son los que menos se aceleran con el ensayo, y por tanto los que más se escapan de él.**

## La regla de los 10 °C, comprobada

«Cada 10 °C de más, la vida se divide por dos.» Es la regla más citada de la fiabilidad electrónica, y los fabricantes de electrolíticos la usan en sus fórmulas (capítulo 3). ¿De dónde sale? De Arrhenius, para una Ea concreta. Si AF = 2 entre T y T + 10 °C, despejando:

Ea = k·ln 2 / (1/T − 1/(T + 10))

Y aquí está la sorpresa: como el término 1/T − 1/(T + 10) cambia con T, **la Ea que hace cierta la regla depende de la temperatura**. Y al revés: con una Ea fija, el factor por cada 10 °C no es siempre 2.

```python
def ea_para_doblar(t_c):
    """Energía de activación que hace que la vida se divida por 2 entre t y t + 10 °C."""
    t = t_c + 273.15
    return K * math.log(2) / (1 / t - 1 / (t + 10))

def factor_cada_10(ea, t_c):
    return af_arrhenius(ea, t_c, t_c + 10)

print(" T      Ea que dobla   factor con 0,5 eV   0,7 eV   1,0 eV")
for t in (25, 45, 65, 85, 105, 125):
    fila = "   ".join(f"{factor_cada_10(ea, t):5.2f}" for ea in (0.5, 0.7, 1.0))
    print(f"{t:3d} °C   {ea_para_doblar(t):5.2f} eV         {fila}")
print(round(ea_para_doblar(25), 2), round(factor_cada_10(0.7, 25), 2))  # => 0.55 2.42
```

```text
 T      Ea que dobla   factor con 0,5 eV   0,7 eV   1,0 eV
 25 °C    0.55 eV          1.88    2.42    3.54
 45 °C    0.62 eV          1.74    2.18    3.04
 65 °C    0.70 eV          1.64    1.99    2.68
 85 °C    0.79 eV          1.55    1.85    2.41
105 °C    0.88 eV          1.48    1.74    2.20
125 °C    0.97 eV          1.43    1.65    2.04
```

Lo que dice la tabla:

- La regla de los 10 °C equivale a **Ea ≈ 0,55 eV cerca de la temperatura ambiente** y a **0,7 eV hacia los 65 °C**. Con la Ea «por defecto» de 0,7 eV, la vida se divide por 2,4 por cada 10 °C a 25 °C, pero solo por 1,65 a 125 °C.
- Por eso la nota de Chemi-Con dice que su factor B vale **aproximadamente 2 entre 60 y 95 °C**, y no fuera de ese rango: es justo la zona en la que la regla y Arrhenius, con las energías típicas del secado de un electrolítico, coinciden.
- Para un mecanismo de Ea alta (1 eV), cada 10 °C a temperatura ambiente valen un factor 3,5. Para uno de Ea baja (0,5 eV), menos de 2.

La regla es una buena **primera aproximación** para el rango de temperaturas habitual dentro de un aparato (40 a 90 °C) y mecanismos de Ea media. Fuera de ahí, o cuando el mecanismo es conocido, usa Arrhenius con su Ea. Y, sobre todo, no la uses para extrapolar a temperaturas muy bajas: a 0 °C la mayoría de los electrolíticos no viven «32 veces más» que a 50 °C, porque otros mecanismos (la goma que envejece, los ciclos térmicos) toman el relevo. Por eso los fabricantes ponen un tope (15 años en la nota de Chemi-Con).

![Gráfica con la temperatura en el eje horizontal, de 20 a 130 °C, y en el vertical el factor por el que se divide la vida al subir 10 °C, de 1 a 4. Tres curvas, todas decrecientes con la temperatura: la de Ea igual a 1,0 eV va de 3,5 a 25 °C a 2,0 a 125 °C; la de 0,7 eV, de 2,4 a 1,65; la de 0,5 eV, de 1,9 a 1,4. Una línea horizontal discontinua en 2 representa la regla de los 10 °C; la cruza la curva de 0,7 eV hacia los 65 °C. Una banda sombreada entre 60 y 95 °C marca el rango en el que la nota de un fabricante de electrolíticos da la regla por buena.](figures/04-ten-degree-rule.svg "La regla de los 10 °C es Arrhenius con una Ea que depende de la temperatura: con 0,7 eV solo se cumple hacia los 65 °C")

## Ensayos acelerados: HALT, HASS y quemado

Un ensayo acelerado comprime años de uso en días aumentando un esfuerzo. Hay tres familias, con objetivos muy distintos, y confundirlas lleva a conclusiones falsas:

- **Ensayos de vida acelerada** (ALT): se aplica un esfuerzo constante y elevado (temperatura, humedad, tensión) a una muestra y se miden los tiempos de fallo, para **estimar la vida** en uso con un modelo de aceleración (Arrhenius, Peck, Coffin-Manson). El HTOL del capítulo 2 es uno. Para que sea válido, el mecanismo acelerado tiene que ser **el mismo** que en el uso: si a 150 °C aparece un mecanismo que a 40 °C no existe (un plástico que se reblandece por encima de su temperatura de transición vítrea, una soldadura que se acerca a su punto de fusión), los fallos del ensayo no dicen nada del uso.
- **HALT** (*highly accelerated life test*): se aplican esfuerzos **escalonados** (frío, calor, cambios rápidos de temperatura, vibración en todas direcciones, y combinados) a unas pocas unidades, subiendo hasta que fallan, para **encontrar los puntos débiles del diseño**: el componente que se suelta, la soldadura que se agrieta primero, el oscilador que deja de arrancar en frío. Se repara, se refuerza y se sigue subiendo. HALT **no predice la vida**: no da horas ni MTBF. Da una lista de debilidades y los **márgenes** entre los límites de especificación, los de funcionamiento y los de destrucción.
- **HASS** (*highly accelerated stress screening*): un cribado en producción, con esfuerzos por debajo de los límites de destrucción encontrados en el HALT, para que las unidades **defectuosas** fallen en la fábrica. El **quemado** (*burn-in*) del capítulo 1 es su versión clásica, con temperatura constante. Elimina la mortalidad infantil a cambio de gastar un poco de la vida de todas.

Cuando hay fallos a dos temperaturas del mismo mecanismo, la Ea se puede **medir** en lugar de suponer: es la misma ecuación de Arrhenius, despejada, que da la nota de Renesas. Con dos ensayos de muestra (los tiempos medianos son inventados para el ejemplo):

```python
def ea_de_dos_ensayos(t50_1, temp1_c, t50_2, temp2_c):
    """Ea a partir de la vida mediana medida a dos temperaturas (mismo mecanismo)."""
    t1, t2 = temp1_c + 273.15, temp2_c + 273.15
    return K * math.log(t50_1 / t50_2) / (1 / t1 - 1 / t2)

ea = ea_de_dos_ensayos(4200, 125, 1150, 150)
print(round(ea, 2), "eV")  # => 0.75 eV
print(round(af_arrhenius(ea, 55, 125)))  # => 107
```

Con esa Ea medida, la extrapolación a 55 °C ya no depende de una suposición; depende de que el modelo de Arrhenius siga valiendo en ese rango, que es otra suposición, pero más pequeña. Y ojo con la incertidumbre: con pocos fallos en cada ensayo, cada mediana tiene su intervalo (capítulo 2), y la Ea hereda los dos.

## Ciclos térmicos: Coffin-Manson y Norris-Landzberg

La fatiga de las soldaduras del capítulo 3 no depende de la temperatura media, sino de **cuánto** sube y baja, **cuántas veces** y **hasta dónde**. Cada ciclo de temperatura deforma la soldadura porque el componente, la aleación y la placa se dilatan de forma distinta; la deformación plástica de cada ciclo deja daño, y la relación entre la deformación y los ciclos hasta el fallo es la **ley de Coffin-Manson**, propuesta en los años cincuenta para la fatiga de metales: N_f ∝ (Δε_p)^(−c). Como la deformación es proporcional al salto de temperatura ΔT, en la práctica se usa N_f ∝ ΔT^(−n).

Para las soldaduras, la versión más usada es la de **Norris y Landzberg** (IBM, 1969), que añade la frecuencia de los ciclos (a ciclos más lentos, la soldadura tiene más tiempo para fluir y se daña más) y la temperatura máxima. El factor de aceleración entre el ensayo y el uso es:

AF = (f_uso/f_ensayo)^(−m) · (ΔT_uso/ΔT_ensayo)^(−n) · exp[(Ea/k)·(1/Tmax_uso − 1/Tmax_ensayo)]

Los parámetros originales para la soldadura de estaño y plomo eutéctica son m = 1/3, n = 1,9 y Ea/k = 1414 K. Para las soldaduras sin plomo (SAC, estaño-plata-cobre) no hay un modelo único aceptado: el artículo de Vasudevan y Fan (ECTC 2008), que repasa varios, cita el ajuste de Pan y colaboradores, m = 0,136, n = 2,65 y Ea/k = 2185 K, y propone el suyo propio, con coeficientes muy parecidos a los originales. Un ensayo típico de −40 a 125 °C con dos ciclos por hora, frente a un aparato que se enciende una vez al día y pasa de 25 a 55 °C:

```python
def af_norris_landzberg(uso, ensayo, m, n, ea_k):
    """uso y ensayo: (ciclos por día, ΔT en K, temperatura máxima en °C)."""
    (f_u, dt_u, tmax_u), (f_e, dt_e, tmax_e) = uso, ensayo
    return ((f_u / f_e) ** -m * (dt_u / dt_e) ** -n
            * math.exp(ea_k * (1 / (tmax_u + 273.15) - 1 / (tmax_e + 273.15))))

USO = (1, 30, 55)          # un ciclo al día, de 25 a 55 °C
ENSAYO = (48, 165, 125)    # dos ciclos por hora, de -40 a 125 °C
SNPB = dict(m=1 / 3, n=1.9, ea_k=1414)
SAC = dict(m=0.136, n=2.65, ea_k=2185)

for nombre, p in (("SnPb", SNPB), ("SAC (Pan)", SAC)):
    af = af_norris_landzberg(USO, ENSAYO, **p)
    ciclos_10_años = 10 * 365
    print(f"{nombre:10s} AF = {af:6.1f}: diez años de uso = {ciclos_10_años / af:4.0f} ciclos de ensayo")
print(round(af_norris_landzberg(USO, ENSAYO, **SNPB), 1))  # => 197.7
```

```text
SnPb       AF =  197.7: diez años de uso =   18 ciclos de ensayo
SAC (Pan)  AF =  500.1: diez años de uso =    7 ciclos de ensayo
```

Diez años de encendidos diarios equivalen a un puñado de ciclos de cámara, entre 7 y 18: un ensayo de 1000 ciclos (unos veinte días) da muchísimo margen, y por eso esos ensayos se usan para comparar diseños y encontrar el eslabón débil más que para demostrar diez años. Pero mira la diferencia entre las dos aleaciones: con los mismos ciclos, el modelo de SAC da dos veces y media la aceleración del de SnPb. Elegir el modelo equivocado cambia la conclusión, y los autores insisten en que las constantes dependen del encapsulado y de la placa. El exponente n es el que más pesa: **el salto de temperatura cuenta mucho más que el número de ciclos**. Un aparato que se calienta 60 °C en cada uso envejece sus soldaduras unas 3,7 veces más deprisa por ciclo que uno que se calienta 30 °C (con n = 1,9, 2^1,9).

![Gráfica con el salto de temperatura de cada ciclo en el eje horizontal, de 10 a 200 K, en escala logarítmica, y en el vertical los ciclos hasta el fallo relativos a los de un ciclo de 165 K, también logarítmico, de 1 a 10 000. Dos rectas que bajan hacia la derecha: la de la soldadura de estaño y plomo, con pendiente 1,9, y la de la soldadura sin plomo según el ajuste de Pan, con pendiente 2,65 y más inclinada. Las dos valen 1 en 165 K; a 30 K, la primera vale unos 25 y la segunda unos 92. Solo se representa el término del salto de temperatura del modelo de Norris-Landzberg.](figures/04-thermal-cycling.svg "Ciclos hasta el fallo frente al salto de temperatura: es una recta en escala logarítmica cuya pendiente es el exponente n")

## Humedad: el modelo de Peck

La humedad acelera sobre todo la **corrosión** y las **fugas**: el agua que se adsorbe en las superficies (o entra en los plásticos del encapsulado) disuelve los restos iónicos y forma un electrolito. El modelo más usado para combinar humedad y temperatura es el de **Peck** (1986), ajustado a decenas de ensayos de encapsulados plásticos:

TTF ∝ RH^(−n) · exp(Ea / kT)

con la humedad relativa RH en %. En el ajuste original, n ≈ 2,7 y Ea ≈ 0,79 eV, aunque cada mecanismo tiene los suyos. El ensayo clásico de humedad es el **85/85**: 85 °C y 85 % de humedad relativa, con tensión aplicada, durante 1000 horas (es el de la norma JESD22-A101 de JEDEC). ¿Cuánto representa?

```python
def af_peck(uso, ensayo, n=2.7, ea=0.79):
    """uso y ensayo: (temperatura en °C, humedad relativa en %)."""
    (t_u, rh_u), (t_e, rh_e) = uso, ensayo
    return (rh_u / rh_e) ** -n * af_arrhenius(ea, t_u, t_e)

for uso in ((25, 50), (30, 70), (35, 85)):
    af = af_peck(uso, (85, 85))
    print(f"{uso[0]} °C y {uso[1]} %: AF = {af:6.0f}  → 1000 h de 85/85 = {1000 * af / 8766:5.1f} años")
print(round(af_peck((30, 70), (85, 85))))  # => 176
```

```text
25 °C y 50 %: AF =    723  → 1000 h de 85/85 =  82.5 años
30 °C y 70 %: AF =    176  → 1000 h de 85/85 =  20.0 años
35 °C y 85 %: AF =     64  → 1000 h de 85/85 =   7.3 años
```

En una oficina, mil horas de 85/85 representan décadas; en un clima tropical, unos años. El modelo supone que la humedad está **en equilibrio** con el aparato. No cubre la **condensación**, que es otra cosa: agua líquida sobre la placa cuando su temperatura baja por debajo del **punto de rocío** del aire. Pasa al entrar un aparato frío en una habitación caliente y húmeda, o en un garaje o un invernadero de madrugada. El punto de rocío se calcula con la fórmula de Magnus, con las constantes de Sonntag (17,62 y 243,12 °C):

```python
def punto_de_rocio(t_c, rh):
    a, b = 17.62, 243.12
    g = math.log(rh / 100) + a * t_c / (b + t_c)
    return b * g / (a - g)

print(round(punto_de_rocio(25, 60), 1))  # => 16.7
print(round(punto_de_rocio(20, 85), 1))  # => 17.4
```

Con el aire a 25 °C y un 60 % de humedad, cualquier superficie por debajo de 16,7 °C se moja. Una placa que ha pasado la noche a 10 °C en un garaje y recibe el aire templado y húmedo de la mañana queda cubierta de una película de agua durante los minutos que tarda en calentarse. Esa película, sobre restos de flux, es la avería de este capítulo.

## Corrosión, polvo y migración

La corrosión de la electrónica rara vez es la oxidación lenta de una superficie a la vista. Lo que falla es casi siempre una de estas tres cosas:

- **Fugas superficiales**: una película de humedad sobre restos iónicos (flux «sin limpieza» mal activado, sudor de los dedos, sales del ambiente) conduce un poco. Unos megaohmios entre dos pistas no se notan en un circuito digital, pero sí en un nudo de alta impedancia: un divisor de 1 MΩ, una entrada de un amplificador de un sensor, un integrador, la puerta de un MOSFET con su resistencia de *pull-down* de 1 MΩ.
- **Migración electroquímica**: con humedad, contaminación y **tensión continua** entre dos conductores cercanos, el metal del ánodo se disuelve, viaja por la película de agua y se deposita en el cátodo en forma de **dendritas** (arbolitos metálicos) que crecen hacia el ánodo hasta tocarlo. El resultado es un cortocircuito intermitente (la dendrita se funde con la corriente y vuelve a crecer). Las condiciones son las tres a la vez; quita una (limpia la contaminación, mantén la placa seca con barniz, separa más los conductores con tensión entre ellos) y no hay migración.
- **Polvo higroscópico**: el polvo no es inerte. Lleva sales que absorben agua del aire por encima de cierta humedad relativa (la sal común, por encima de un 75 %): una capa de polvo en una fuente que lleva años en un taller o una cocina es una película conductora en cuanto sube la humedad. Por eso un aparato que «funcionaba bien» empieza a fallar los días de lluvia, y por eso limpiar con alcohol isopropílico es parte de una reparación (capítulo 23).

Cuánto mueve una fuga un divisor de alta impedancia, en números:

```python
def divisor_con_fuga(v, r_alta, r_baja, r_fuga, v_fuga):
    """Tensión en el punto medio con una fuga r_fuga hacia una tensión v_fuga (superposición)."""
    g = 1 / r_alta + 1 / r_baja + 1 / r_fuga
    return (v / r_alta + v_fuga / r_fuga) / g

limpio = divisor_con_fuga(5, 1e6, 1e6, 1e15, 0)
for r_fuga in (1e9, 100e6, 10e6):
    v = divisor_con_fuga(5, 1e6, 1e6, r_fuga, 5)
    print(f"fuga de {r_fuga / 1e6:6.0f} MΩ a 5 V: {v:.3f} V ({(v - limpio) * 1e3:+.0f} mV)")
print(round(divisor_con_fuga(5, 1e6, 1e6, 10e6, 5), 3))  # => 2.619
```

```text
fuga de   1000 MΩ a 5 V: 2.501 V (+1 mV)
fuga de    100 MΩ a 5 V: 2.512 V (+12 mV)
fuga de     10 MΩ a 5 V: 2.619 V (+119 mV)
```

Una fuga de 10 MΩ desde la pista de 5 V (una película de agua sobre flux entre dos pistas a medio milímetro puede llegar a eso) mueve 119 mV el punto medio: 24 escalones de un ADC de 10 bits con 5 V de referencia. Con un divisor de 10 kΩ y 10 kΩ, la misma fuga movería poco más de 1 mV. **Las impedancias altas son sensibles a la humedad**; si tienes que usarlas, limpia la placa y protégela.

## Whiskers: el estaño que crece

Hasta 2006, los terminales de los componentes y las soldaduras llevaban estaño con plomo. La Directiva 2002/95/CE (RoHS) prohibió el plomo en los aparatos eléctricos y electrónicos que se pusieran en el mercado desde el 1 de julio de 2006, y la industria pasó en masa a acabados de **estaño puro**. Y reapareció un problema conocido desde los años cuarenta y que el plomo había mantenido a raya: los **whiskers** (bigotes) de estaño.

Un whisker es un filamento monocristalino de estaño, de unas micras de grosor, que **crece espontáneamente** desde una superficie estañada, sin tensión eléctrica ni humedad. Su causa son las **tensiones de compresión** en la capa de estaño (por el crecimiento de compuestos intermetálicos con el cobre de debajo, por deformaciones mecánicas, por ciclos térmicos), que el metal alivia extruyendo un filamento. Pueden tardar meses o años en aparecer y llegar a milímetros de longitud. Cuando uno toca un conductor vecino, cortocircuita: si la corriente disponible es alta, el whisker se funde y el fallo desaparece (un fallo intermitente imposible de reproducir); si es baja, el corto se queda. Los fallos atribuidos a whiskers van desde relés y satélites hasta equipos médicos; la NASA mantiene una página con una recopilación.

Las defensas son de materiales y de proceso: acabados de estaño mate (menos tensión que el brillante), una capa de níquel entre el cobre y el estaño (frena los intermetálicos), recocido después del estañado, aleaciones con un poco de bismuto, y barnices de protección (*conformal coating*) que frenan o atrapan los whiskers. Las aplicaciones aeroespaciales, médicas y militares tienen exenciones o requisitos propios. En reparación, un fallo intermitente en una placa sin plomo de hace años, entre terminales muy juntos, merece una mirada con lupa y luz rasante.

## Vibración

La vibración daña por **fatiga**, como los ciclos térmicos, pero mucho más deprisa: una vibración de 50 Hz produce 180 000 ciclos por hora. Lo vulnerable son las **masas en voladizo**: un electrolítico alto o una bobina pesada sujetos solo por sus patillas, un conector con un cable que tira, un disipador grande sobre un transistor, un cristal de cuarzo. Cada patilla es un muelle con una masa encima, con su **frecuencia de resonancia**; si la vibración del entorno la excita, la amplitud se multiplica y las patillas o las soldaduras se rompen en horas.

Los síntomas son los de la fatiga: fallos intermitentes, patillas rotas a ras de la soldadura, grietas en anillo. Las defensas: sujetar las masas (adhesivo o silicona en la base de los electrolíticos altos y las bobinas, bridas para los cables), tumbar los componentes altos, fijar la placa en más puntos para subir su frecuencia de resonancia, y no apoyar disipadores pesados en las patillas de un transistor. En un aparato de bolsillo o de coche, la vibración y los golpes suelen matar antes que el calor.

## En la mesa

Calienta un componente con un secador de pelo y mide su deriva, para ver la diferencia entre un efecto **reversible** (un parámetro que cambia con la temperatura y vuelve) y uno **irreversible** (el envejecimiento que acelera Arrhenius, que no vuelve). Monta un diodo 1N4148 en directa desde 5 V con una resistencia de 4,7 kΩ (casi 1 mA) y mide su tensión con el multímetro. Pega junto al diodo la sonda de temperatura del multímetro, o un termómetro de termopar, con un poco de cinta de papel. Calienta con el secador desde unos 20 cm, sin acercarlo tanto que funda el plástico de la placa de prototipos, hasta unos 60 °C, y apunta pares de valores (temperatura, tensión) mientras sube y mientras baja.

!!! nota "Con cuidado"
    Un secador da aire de 60 a 100 °C: suficiente para este ensayo y sin riesgo para el diodo, pero no lo dejes apuntando a la placa de prototipos: su plástico se deforma. Trabaja solo con la alimentación de 5 V. No uses una pistola de aire caliente: sus 300 °C o más funden la placa y los cables.

Lo que esperar, calculado con el modelo `D1N4148` de *Electrónica de potencia* (corriente de saturación de 1,2 nA, coeficiente de emisión 1,75, 0,6 Ω en serie) y la dependencia de la corriente de saturación con la temperatura que usa SPICE (con su anchura de banda prohibida de 1,11 eV y su exponente de 3, los valores por defecto del silicio):

```python
Q_K = 11604.5           # q/k, en K/V
IS0, N_D, RS_D, EG, XTI = 1.2e-9, 1.75, 0.6, 1.11, 3.0
T_NOM = 300.15          # 27 °C, la temperatura nominal de SPICE

def is_temp(t_k):
    vt = t_k / Q_K
    return IS0 * (t_k / T_NOM) ** (XTI / N_D) * math.exp(EG / (N_D * vt) * (t_k / T_NOM - 1))

def vf(t_c, v=5.0, r=4700):
    """Tensión del diodo con su resistencia en serie, por bisección sobre la corriente."""
    t_k = t_c + 273.15
    vt = t_k / Q_K
    lo, hi = 0.0, v / r
    for _ in range(100):
        i = (lo + hi) / 2
        vd = N_D * vt * math.log1p(i / is_temp(t_k)) + i * RS_D
        lo, hi = (i, hi) if vd + i * r < v else (lo, i)
    return vd

for t in (20, 40, 60):
    print(f"{t} °C: {vf(t) * 1e3:.0f} mV")
print(round((vf(60) - vf(20)) / 40 * 1e3, 2), "mV/°C")  # => -1.9 mV/°C
```

```text
20 °C: 628 mV
40 °C: 590 mV
60 °C: 552 mV
```

Unos −1,9 mV por grado: de 20 a 60 °C, la tensión baja unos 76 mV, y al enfriarse vuelve al valor de partida. Tu diodo no tendrá exactamente esos valores (el modelo es aproximado y tu corriente depende de tu fuente y tu resistencia), pero la pendiente estará cerca de −2 mV/°C. Es deriva, no daño: **un componente puede cambiar mucho con la temperatura sin envejecer nada**. El envejecimiento acelerado por el calor es lo contrario: un cambio pequeño cada hora que no vuelve. Si en una reparación un circuito falla en caliente y funciona en frío, la primera pregunta es cuál de las dos cosas está pasando: un parámetro que se sale del margen del diseño con la temperatura (un fallo de diseño, capítulo 6) o un componente dañado que se abre al dilatarse (una soldadura agrietada, capítulo 3).

## Avería

Una placa con un ATmega mide la tensión de una batería de 12 V en un garaje con un divisor de 1 MΩ y 330 kΩ hacia el ADC, y lo registra cada minuto. La placa se montó con flux «sin limpieza» y no se limpió. En verano funciona bien. En invierno, los registros muestran que la lectura de la batería sube entre 0,3 y 0,5 V cada mañana entre las 7 y las 9, y vuelve a su valor hacia las 10. La batería, medida con el multímetro en esos momentos, no cambia. Los datos de una estación meteorológica cercana: de madrugada, 4 °C y 95 % de humedad; a las 8, 12 °C y 80 %.

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La lectura falsa aparece solo con una combinación concreta: placa fría, aire más templado y húmedo, y un nudo de alta impedancia. Con 12 °C y un 80 % de humedad, el punto de rocío es de unos 8,7 °C (`punto_de_rocio(12, 80)`): la placa, que ha pasado la noche a 4 °C, está por debajo, y se cubre de una película de agua hasta que se calienta. Esa película, sobre los restos de flux, forma una **fuga** entre la pista de 5 V (o la entrada de 12 V) y el nudo del divisor, que tiene una resistencia de Thévenin de unos 250 kΩ. Con las cuentas de la sección de corrosión, una fuga de unos pocos megaohmios basta para mover el nudo varias decenas de milivoltios, que con la relación del divisor (4,03) son varias décimas de voltio de batería. Cuando la placa se calienta por encima del punto de rocío, el agua se evapora y la lectura vuelve.

Para confirmarlo: limpia la zona del divisor con alcohol isopropílico y un cepillo (con la placa sin alimentar y ventilando, capítulo 23) y comprueba que el efecto desaparece o se reduce mucho. La corrección completa es triple: limpiar los restos de flux, proteger la placa con un barniz (*conformal coating*) y bajar la impedancia del divisor (100 kΩ y 33 kΩ siguen consumiendo poco, unos 90 µA, y son diez veces menos sensibles), con un condensador de 100 nF en la entrada del ADC para que su muestreo no lo note. Si el aparato va a vivir en un garaje, una caja con un poco de ventilación evita que el aire húmedo se quede atrapado dentro.
</details>

## Resumen

- Arrhenius: AF = exp[(Ea/k)(1/T_uso − 1/T_ensayo)]. Todo depende de la energía de activación, que depende del mecanismo (de 0,3 a 1,3 eV en la tabla de Renesas); 0,7 eV es una suposición, no un dato.
- La regla de los 10 °C es Arrhenius con Ea ≈ 0,55 eV a 25 °C y ≈ 0,7 eV hacia 65 °C. Con 0,7 eV, a 25 °C cada 10 °C valen un factor 2,4. Úsala solo como aproximación en el rango habitual, y con tope a temperaturas bajas.
- Ensayos de vida acelerada (estiman la vida si el mecanismo es el mismo), HALT (encuentra debilidades, no predice vida) y HASS o quemado (criban defectuosos en producción).
- Ciclos térmicos: N_f ∝ ΔT^(−n); Norris-Landzberg añade frecuencia y temperatura máxima (SnPb: m = 1/3, n = 1,9, Ea/k = 1414 K). El salto de temperatura pesa más que el número de ciclos.
- Humedad: Peck, TTF ∝ RH^(−n)·exp(Ea/kT) (n ≈ 2,7, Ea ≈ 0,79 eV en el ajuste original). La condensación por debajo del punto de rocío es otro régimen, y más peligroso.
- Corrosión: fugas superficiales, migración electroquímica (humedad + contaminación + tensión) y polvo higroscópico; los nudos de alta impedancia son los primeros en notarlo.
- Whiskers: filamentos de estaño puro que crecen solos por tensiones de compresión; reaparecieron con la RoHS (plomo prohibido desde el 1 de julio de 2006).
- Vibración: fatiga de las masas en voladizo; sujétalas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un fabricante da para un chip una tasa de 10 FIT a 55 °C, calculada con Ea = 0,7 eV. Tu aparato lo hace trabajar con la unión a 85 °C. ¿Qué tasa esperas? ¿Y si el mecanismo dominante tuviera Ea = 0,45 eV?</summary>

La tasa se multiplica por el factor de aceleración de 55 a 85 °C:

```python
for ea_ej in (0.7, 0.45):
    print(ea_ej, "eV:", round(10 * af_arrhenius(ea_ej, 55, 85), 1), "FIT")
print(round(af_arrhenius(0.7, 55, 85), 2))  # => 7.95
```

Con 0,7 eV, unos 80 FIT (un factor 8); con 0,45 eV, unos 38. Treinta grados más de unión multiplican la tasa por entre 4 y 8 según el mecanismo. Por eso el capítulo 7 insiste en bajar la temperatura de unión: es la palanca más barata para la fiabilidad.
</details>

<details class="ej" markdown="1">
<summary>2. La regla de los 10 °C aplicada de 25 a 85 °C da un factor 2⁶ = 64. ¿Qué da Arrhenius con 0,7 eV? ¿Qué Ea haría falta para que coincidieran?</summary>

```python
print(round(af_arrhenius(0.7, 25, 85), 1))  # => 96.0
ea_64 = K * math.log(64) / (1 / 298.15 - 1 / 358.15)
print(round(ea_64, 3))  # => 0.638
```

Arrhenius con 0,7 eV da 96, un 50 % más que la regla. Para que coincidieran haría falta una Ea de 0,638 eV en ese intervalo. Las dos cifras son del mismo orden, y en la práctica la incertidumbre de Ea es mayor que esa diferencia; pero si alguien te da un factor de aceleración con tres cifras significativas sacado de la regla de los 10 °C, ya sabes cuánta precisión tiene.
</details>

<details class="ej" markdown="1">
<summary>3. Un controlador de un horno se calienta de 25 a 85 °C cada vez que se usa, dos veces al día. Otro, en una vitrina refrigerada, va de 5 a 25 °C y vuelve cada media hora, con los ciclos del compresor. ¿Cuál envejece antes sus soldaduras, según Norris-Landzberg con los parámetros del SnPb?</summary>

Compara los dos usos con el mismo ensayo y mira cuál tiene el factor de aceleración menor (es decir, cuál se parece más al ensayo y envejece antes por día):

```python
ENSAYO_EJ = (48, 165, 125)
horno = (2, 60, 85)
vitrina = (48, 20, 25)
for nombre, uso in (("horno", horno), ("vitrina", vitrina)):
    af = af_norris_landzberg(uso, ENSAYO_EJ, **SNPB)
    print(f"{nombre:8s} AF = {af:6.1f}  ciclos de ensayo por año de uso = {365 * uso[0] / af:5.1f}")
print(round(af_norris_landzberg(horno, ENSAYO_EJ, **SNPB), 1))  # => 29.3
```

```text
horno    AF =   29.3  ciclos de ensayo por año de uso =  24.9
vitrina  AF =  181.4  ciclos de ensayo por año de uso =  96.6
```

Sorpresa: la vitrina envejece sus soldaduras más deprisa, unos 97 ciclos de ensayo por año frente a 25 del horno. Cada ciclo de la vitrina es suave (20 K) y frío, pero hay 48 al día. El horno tiene ciclos mucho más duros (60 K y más calientes), pero solo dos. Con n = 1,9, el salto pesa mucho, pero veinticuatro veces más ciclos pesan más. Cambia los parámetros a los del SAC y comprueba que la conclusión depende del modelo: con n = 2,65 el salto pesa tanto que **se invierte** (unos 18 ciclos de ensayo por año el horno y 10 la vitrina). Con dos modelos publicados que dan respuestas opuestas, la única salida honesta es ensayar los dos perfiles.
</details>
