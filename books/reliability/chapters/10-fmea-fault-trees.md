# FMEA y árboles de fallos

Los capítulos anteriores de esta parte miran el diseño pieza a pieza: si esta resistencia aguanta la potencia, si aquel diodo protege de la polaridad inversa, si el firmware vuelve a un estado seguro. Falta la pregunta de conjunto: **¿qué puede salir mal en este aparato, cómo de grave sería y qué lo impide?** Responderla de memoria no funciona. Siempre se olvida algo, y lo que se olvida suele ser lo que no falla en la mesa: el sensor que se despega al cabo de un año, la protección que lleva meses rota sin que nadie lo sepa.

Hay dos herramientas clásicas para responderla con método, y van en sentidos opuestos. El **FMEA** (*Failure Modes and Effects Analysis*, análisis de modos de fallo y sus efectos) va **de abajo arriba**: toma cada pieza, se pregunta de qué maneras puede fallar y sigue cada fallo hasta su efecto. El **árbol de fallos** (FTA, *Fault Tree Analysis*) va **de arriba abajo**: parte de un suceso que no debe ocurrir y lo descompone en las combinaciones de causas que lo producen, con puertas lógicas y probabilidades. En este capítulo aplicarás los dos a la planta térmica de *Señales y control* (capítulos 18, 19 y 27), entenderás por qué el número más famoso del FMEA, el RPN, engaña, calcularás con Python la probabilidad del peor suceso antes y después de cada protección, y verás por qué dos protecciones «independientes» a veces no lo son.

## La planta que vamos a analizar

La planta térmica de referencia: una resistencia de 10 Ω en encapsulado TO-220 atornillada a un disipador de unos 5 K/W, alimentada a 12 V a través de un IRLZ44N de lado bajo que el ATmega328P gobierna con un PWM lento de 1 Hz. Un NTC de 10 kΩ pegado al disipador, en un divisor hacia A0, cierra el lazo con un PI. En el capítulo 27 de *Señales y control* el diseño acabó con cuatro capas de protección:

- el firmware **limita el ciclo de trabajo al 70 %**, unos 10 W;
- tres alarmas de firmware: **sensor** (código del ADC fuera de la tabla), **temperatura** (por encima de 75 °C) y **modelo** (la innovación del observador fuera de ±0,5 K durante un minuto);
- el **perro guardián** a 2 s, que reinicia el chip si el programa se cuelga; al reiniciarse, los pines vuelven a ser entradas y la puerta del MOSFET cae a masa por su resistencia de 100 kΩ;
- un **termostato bimetálico** normalmente cerrado, de 70–80 °C, en serie con la resistencia.

Las temperaturas que importan salen del modelo estático: el disipador sube 5 K por cada vatio sobre el ambiente.

```python
import math

R_TH, T_AMB = 5.0, 25.0                # K/W del disipador y ambiente, en °C
P_PLENA = 12**2 / 10                   # W con el MOSFET siempre conduciendo

def reposo(potencia):
    return T_AMB + R_TH * potencia

print(round(P_PLENA, 1), round(reposo(P_PLENA), 1))  # => 14.4 97.0
print(round(0.7 * P_PLENA, 2), round(reposo(0.7 * P_PLENA), 1))  # => 10.08 75.4
```

Con la resistencia recibiendo toda la potencia, el disipador acaba a 97 °C: quema la mano, ablanda el plástico de alrededor y lleva la resistencia mucho más arriba. Con el tope del 70 %, se queda en 75 °C, caliente pero lejos de eso. Esa diferencia va a ser decisiva más adelante. Para el análisis, el suceso que no debe ocurrir será **el disipador por encima de 90 °C**.

## El FMEA: de cada pieza a su efecto

Un FMEA es una tabla. Cada fila es un **modo de fallo** de una pieza o una función (no «el NTC falla», sino «el NTC se despega», «el NTC queda abierto», «el NTC queda en corto»: cada uno tiene efectos distintos), y las columnas siguen siempre la misma cadena:

1. **Función** de la pieza y **modo de fallo**: cómo deja de cumplirla.
2. **Efecto**: qué nota el usuario o qué daño causa. Se sigue hasta el final: «el ADC lee 0 V» es una consecuencia intermedia; «el calefactor se queda al máximo» es el efecto.
3. **Causa**: por qué ocurriría (calor, montaje, vibración, un error de código).
4. **Controles**: lo que ya hay en el diseño para **prevenir** la causa o **detectar** el fallo antes de que llegue al efecto.
5. Tres puntuaciones de 1 a 10: **severidad** (S) del efecto, **ocurrencia** (O) de la causa y **detección** (D), que es la puntuación al revés de lo que uno esperaría: **1 es detección casi segura y 10, que nada lo detecta**.
6. **Acciones** recomendadas, con su responsable, y las puntuaciones que quedarían después.

La norma genérica es la IEC 60812:2018 (*Failure modes and effects analysis (FMEA and FMECA)*), que vale para hardware, software y procesos, y en automoción manda el manual conjunto de AIAG y VDA (2019). Las escalas exactas cambian de una organización a otra; lo que no cambia es la idea: cada número tiene que estar justificado con un criterio escrito, porque si no, la tabla se convierte en una votación.

Un aviso sobre la detección: en un FMEA de **diseño** de automoción, D puntúa lo bien que las **pruebas de desarrollo** encontrarían el problema antes de fabricar; en un FMEA de **funcionamiento** (el que interesa aquí, y el que la IEC 60812 permite), D puntúa si el propio aparato **detecta el fallo en marcha** a tiempo de evitar el efecto. Decide cuál usas y escríbelo en la cabecera de la tabla.

Este es el FMEA de la planta con las protecciones del capítulo 27:

| N.º | Modo de fallo | Efecto | Causa | Controles | S | O | D |
|---|---|---|---|---|---|---|---|
| 1 | MOSFET en corto D-S | 14,4 W sin control, el disipador hacia 97 °C | sobretensión, calor | alarma «modelo» (avisa, no corta); bimetálico | 9 | 3 | 7 |
| 2 | MOSFET abierto | no calienta | fatiga térmica, soldadura | alarma «modelo» a los 81 s | 3 | 3 | 2 |
| 3 | NTC despegado | lee frío, el PI va al tope del 70 %: 75 °C | pasta seca, cinta floja | alarma «modelo» | 6 | 5 | 4 |
| 4 | NTC abierto o cable roto | ADC a 0 V: «muy frío» | conector, cable | alarma «sensor» en 1 s | 6 | 4 | 1 |
| 5 | NTC en corto | ADC a 5 V: «muy caliente», apaga | cable pellizcado | alarma «sensor» en 1 s | 3 | 2 | 1 |
| 6 | Firmware colgado | el Timer1 sigue con el último ciclo (≤ 70 %) | error de código, ruido | perro guardián a 2 s | 5 | 4 | 2 |
| 7 | Bimetálico pegado | ninguno… hasta que haga falta | contactos soldados | ninguno: es un fallo latente | 9 | 2 | 8 |
| 8 | Bimetálico abre en falso | el horno se apaga en marcha | deriva del umbral | alarma «modelo» | 3 | 3 | 2 |
| 9 | Fuente baja (10,5 V) | calienta más despacio | fuente mal ajustada | ninguno (el PI compensa) | 2 | 4 | 6 |
| 10 | Resistencia abierta | no calienta | sobrecarga, vibración | alarma «modelo» | 3 | 2 | 2 |

Fíjate en tres cosas antes de hacer cuentas. La fila 6 tiene un efecto suave **gracias al diseño**: el PWM lo genera el Timer1 por hardware, así que un cuelgue del programa no lleva la salida al 100 %, sino que la deja en el último valor que escribió el PI, que nunca pasa del tope. La fila 1 tiene una detección mala aunque la alarma «modelo» **sí** detecta el corto en 79 s: detectar no sirve si no hay con qué actuar, y con el MOSFET en corto la puerta ya no manda. Y la fila 7 es la más traicionera de la tabla: un bimetálico pegado no produce ningún síntoma. Solo se descubre el día que tenía que abrir.

## El RPN y por qué engaña

La costumbre de décadas es multiplicar las tres puntuaciones: el **número de prioridad de riesgo**, RPN = S · O · D, entre 1 y 1000, y atacar las filas de RPN más alto.

```python
fmea = [
    ("MOSFET en corto", 9, 3, 7),
    ("MOSFET abierto", 3, 3, 2),
    ("NTC despegado", 6, 5, 4),
    ("NTC abierto", 6, 4, 1),
    ("NTC en corto", 3, 2, 1),
    ("firmware colgado", 5, 4, 2),
    ("bimetálico pegado", 9, 2, 8),
    ("bimetálico abre en falso", 3, 3, 2),
    ("fuente baja", 2, 4, 6),
    ("resistencia abierta", 3, 2, 2),
]

def rpn(fila):
    _, s, o, d = fila
    return s * o * d

orden = sorted(fmea, key=rpn, reverse=True)
print([(f[0], rpn(f)) for f in orden[:3]])  # => [('MOSFET en corto', 189), ('bimetálico pegado', 144), ('NTC despegado', 120)]
print([(f[0], rpn(f)) for f in orden[3:5]])  # => [('fuente baja', 48), ('firmware colgado', 40)]
```

Las tres primeras tienen sentido. La cuarta ya no: una fuente baja, que solo hace que el horno tarde un poco más, queda por delante de un firmware colgado. Y si añadieras una fila con S = 10 (un fallo que pudiera quemar algo), O = 2 y D = 2, su RPN sería 40, también por debajo de la fuente baja. El problema no es esta tabla; es la aritmética:

```python
productos = [s * o * d for s in range(1, 11) for o in range(1, 11) for d in range(1, 11)]
distintos = sorted(set(productos))
print(len(productos), len(distintos))  # => 1000 120
print(productos.count(60), productos.count(120), productos.count(1000))  # => 24 24 1
print([n for n in range(1, 50) if n not in distintos][:8])  # => [11, 13, 17, 19, 22, 23, 26, 29]
print(sum(1 for n in productos if n > 500), sum(1 for n in distintos if n > 500))  # => 60 17
print(10 * 2 * 2, 2 * 4 * 6)  # => 40 48
```

Lo que dicen esos números:

- **Las puntuaciones son ordinales, no medidas.** Una ocurrencia de 4 no es «el doble» que una de 2; solo es «más probable». Multiplicar números de orden es como multiplicar posiciones en una clasificación: el resultado no significa nada físico.
- **Huecos y empates.** De las 1000 combinaciones solo salen 120 valores distintos; ningún RPN vale 11, 13 o 17 (no hay forma de obtener un primo mayor que 10), y 24 combinaciones diferentes dan exactamente 60. Solo 60 de las 1000 combinaciones (17 valores distintos) pasan de 500, así que la escala está muy apretada abajo y vacía arriba: un umbral del tipo «actuar si RPN > 100» corta en un sitio arbitrario.
- **Las tres pesan igual.** Una detección buena compensa una severidad catastrófica: 10 · 2 · 2 = 40 pesa menos que 2 · 4 · 6 = 48. Pero una alarma que avisa no hace menos grave el efecto si nadie puede actuar, como pasa con el MOSFET en corto.
- **Bajar el RPN se puede hacer «con papel».** Mejorar la puntuación de detección añadiendo una inspección baja el número sin cambiar nada del diseño, y es la acción más barata, así que es la que se elige.

Por eso el manual de AIAG y VDA de 2019 sustituyó el RPN por la **prioridad de acción** (AP, *Action Priority*): una tabla que asigna a cada una de las 1000 combinaciones de S, O y D una prioridad alta, media o baja, construida dando más peso a la severidad, después a la ocurrencia y por último a la detección. Alta significa que el equipo tiene que actuar o justificar por escrito por qué no; baja, que puede hacerlo. No reproduzco la tabla porque solo la he visto citada a trozos en fuentes secundarias, no en el manual; la IEC 60812:2018 también propone, como alternativa al RPN, la **matriz de criticidad**, severidad frente a ocurrencia, que es lo que dibuja la figura con unas zonas de ejemplo que dan más peso a la severidad.

![Matriz de criticidad de diez por diez casillas, con la severidad S de 1 a 10 en el eje horizontal y la ocurrencia O de 1 a 10 en el vertical. Las casillas tienen tres colores según unas zonas de ejemplo: prioridad baja (claras) abajo a la izquierda, media (amarillas) en una franja diagonal, y alta (azules) arriba a la derecha; la zona alta empieza en severidad 9 con ocurrencia 2, en severidad 7 con ocurrencia 4 y en severidad 5 con ocurrencia 7, de modo que con severidad alta basta una ocurrencia baja. Sobre la matriz, círculos con el número de fila del FMEA: la fila 1 (MOSFET en corto) en S 9, O 3, y la fila 7 (bimetálico pegado) en S 9, O 2, las dos en zona alta; la fila 3 (NTC despegado) en S 6, O 5, la 4 en S 6, O 4 y la 6 en S 5, O 4, en zona media; las filas 2 y 8 juntas en S 3, O 3, las filas 5 y 10 en S 3, O 2 y la fila 9 (fuente baja) en S 2, O 4, en zona baja.](figures/10-criticality-matrix.svg "Matriz de criticidad del FMEA de la planta: la severidad manda, y la fuente baja cae donde debe")

En la matriz, la fuente baja vuelve a su sitio (abajo a la izquierda) y lo que queda en la zona alta son las dos filas con severidad 9: el MOSFET en corto y el bimetálico pegado. Que estén **las dos** no es casualidad: una es el fallo peligroso y la otra, la protección contra él. Esa relación (un fallo solo es peligroso si además falla otra cosa) es justo lo que el FMEA, fila a fila, no sabe expresar. Para eso está el árbol de fallos.

## El árbol de fallos: puertas Y y O

Un árbol de fallos empieza por arriba, con el **suceso no deseado** («disipador por encima de 90 °C»), y se pregunta: ¿qué tiene que pasar inmediatamente debajo para que ocurra? Si basta con que pase cualquiera de varias cosas, se unen con una **puerta O**; si tienen que pasar todas a la vez, con una **puerta Y**. Se baja así hasta los **sucesos básicos**, los que ya no se descomponen y de los que se conoce (o se estima) la probabilidad: un componente que falla de un modo concreto, un error humano, una condición externa. Se dibujan en círculos; los intermedios, en rectángulos. La norma de referencia es la IEC 61025.

Si los sucesos son **independientes**, las cuentas son las de la probabilidad elemental:

- Puerta Y: P = p₁ · p₂ · … (tienen que ocurrir todos).
- Puerta O: P = 1 − (1 − p₁)(1 − p₂)… (no ocurre solo si no ocurre ninguno). Cuando todas son pequeñas, se parece mucho a la suma p₁ + p₂ + …, la **aproximación de sucesos raros**, que siempre da un poco más (es una cota prudente).

```python
def y(*ps):
    return math.prod(ps)

def o(*ps):
    return 1 - math.prod(1 - p for p in ps)

print(round(y(0.01, 0.02), 6), round(o(0.01, 0.02), 6), round(0.01 + 0.02, 6))  # => 0.0002 0.0298 0.03
print(round(o(0.3, 0.4), 2), round(0.3 + 0.4, 2))  # => 0.58 0.7
```

Con 1 % y 2 % la suma casi acierta; con 30 % y 40 % se equivoca mucho, porque cuenta dos veces los casos en que ocurren los dos. La aproximación vale para sucesos raros y para nada más.

## De la tasa de fallos a la probabilidad en una misión

Las probabilidades del árbol se refieren a un **periodo concreto**, la misión. Lo que dan los datos, en cambio, son **tasas**: fallos por hora, normalmente en FIT (fallos por cada 10⁹ horas, capítulo 1). Con tasa constante (la parte plana de la bañera del capítulo 1, la exponencial del capítulo 2), la probabilidad de fallar antes de t horas es 1 − e^(−λt), que para λt pequeño vale casi λt.

Los valores que siguen **son supuestos de ejemplo**, no datos de un fabricante: para un análisis real se sacan de las hojas de fiabilidad del propio fabricante o de los manuales de tasas de referencia (la SN 29500 de Siemens, la IEC 61709 o el antiguo MIL-HDBK-217F), y para el montaje casero de un NTC con cinta no hay manual que valga: se estima con la experiencia y se dice. La misión: el horno funciona 1000 horas al año durante 5 años.

```python
T_MISION = 5 * 1000                    # horas de funcionamiento

def p_mision(fit, t=T_MISION):
    return 1 - math.exp(-fit * 1e-9 * t)

FIT = {                                # supuestos de ejemplo, no datos de fabricante
    "MOSFET en corto": 50,
    "NTC despegado": 5000,             # montaje con cinta y pasta, hecho a mano
    "NTC abierto": 1000,               # cable y conector
    "firmware colgado": 100_000,       # un cuelgue cada 10 000 h
}
for nombre, fit in FIT.items():
    print(f"{nombre:18s} {p_mision(fit):.2g}")
print(round(p_mision(100_000), 4), round(100_000e-9 * T_MISION, 4))  # => 0.3935 0.5
```

```text
MOSFET en corto    0.00025
NTC despegado      0.025
NTC abierto        0.005
firmware colgado   0.39
```

La última línea es el aviso: con λt = 0,5, la aproximación λt ya se equivoca un 27 %. Un cuelgue cada 10 000 horas parece poco, pero en 5000 horas de funcionamiento hay un 39 % de probabilidad de ver al menos uno. Lo que importa es cuántos de esos cuelgues dejan el calefactor al máximo: sin el tope del 70 %, el PI satura al 100 % durante cada arranque en frío, y supondremos que uno de cada diez cuelgues le pilla así.

## El árbol sin protecciones

Imagina la planta **sin** ninguna de las cuatro capas: sin tope, sin alarmas, sin perro guardián y sin bimetálico. El disipador pasa de 90 °C si el MOSFET queda en corto, **o** si el NTC lee frío (despegado **o** abierto: el PI calienta al 100 % sin parar), **o** si el firmware se cuelga con la salida al máximo.

![Árbol de fallos de la planta térmica sin protecciones. Arriba, el suceso no deseado «Disipador por encima de 90 °C», con probabilidad 0,077 en la misión. Debajo, una puerta O con tres entradas: el suceso básico E1, MOSFET en corto, con probabilidad 2,5·10⁻⁴; el suceso intermedio «Lectura falsamente fría», con probabilidad 0,030, que a su vez es una puerta O de dos sucesos básicos, E2 NTC despegado (0,025) y E3 NTC abierto (0,005); y el suceso básico E4, firmware colgado con la salida al 100 %, con probabilidad 0,049.](figures/10-fault-tree-before.svg "Sin protecciones, cualquiera de los cuatro sucesos básicos basta")

Para calcular un árbol con un programa se buscan sus **cortes mínimos**: los conjuntos más pequeños de sucesos básicos que, ocurriendo juntos, producen el suceso de arriba. Una puerta O reparte (cada entrada da sus propios cortes) y una Y combina (cada corte de una entrada con cada corte de la otra). Después se quitan los que contienen a otro más pequeño, porque sobran. Con los cortes, la probabilidad exacta sale por **inclusión-exclusión** (sumar los cortes, restar las parejas, sumar los tríos…), y la de sucesos raros, sumando solo los cortes:

```python
import itertools

def cortes(arbol, nodo):
    """Cortes mínimos de un nodo: arbol[nodo] = ("O" o "Y", [hijos]); las hojas son básicos."""
    if nodo not in arbol:
        return [frozenset([nodo])]
    tipo, hijos = arbol[nodo]
    listas = [cortes(arbol, h) for h in hijos]
    if tipo == "O":
        todos = {c for lista in listas for c in lista}
    else:
        todos = {frozenset().union(*combo) for combo in itertools.product(*listas)}
    minimos = [c for c in todos if not any(otro < c for otro in todos)]
    return sorted(minimos, key=lambda c: (len(c), sorted(c)))

def exacta(conjuntos, p):
    total = 0.0
    for k in range(1, len(conjuntos) + 1):
        for grupo in itertools.combinations(conjuntos, k):
            total += (-1) ** (k + 1) * math.prod(p[e] for e in frozenset().union(*grupo))
    return total

def sucesos_raros(conjuntos, p):
    return sum(math.prod(p[e] for e in c) for c in conjuntos)

sin_protecciones = {
    "sobrecalentamiento": ("O", ["MOSFET en corto", "lectura fría", "firmware al 100 %"]),
    "lectura fría": ("O", ["NTC despegado", "NTC abierto"]),
}
p = {nombre: p_mision(fit) for nombre, fit in FIT.items()}
p["firmware al 100 %"] = p_mision(FIT["firmware colgado"] * 0.1)
c_antes = cortes(sin_protecciones, "sobrecalentamiento")
print([sorted(c) for c in c_antes])  # => [['MOSFET en corto'], ['NTC abierto'], ['NTC despegado'], ['firmware al 100 %']]
riesgo_antes = exacta(c_antes, p)
print(round(riesgo_antes, 4), round(sucesos_raros(c_antes, p), 4))  # => 0.0771 0.0787
```

Cuatro cortes de un solo suceso: cada uno basta por sí mismo, y eso es lo que dice un diseño sin protecciones. Casi un 8 % de probabilidad de sobrecalentarse en cinco años, dominada por el firmware y el NTC, no por el MOSFET, que es la pieza que todos miran primero. Un corte de un solo suceso es un **punto único de fallo**, y lo primero que se busca en un árbol.

## Las mitigaciones cambian la forma del árbol

Cada protección actúa sobre el árbol de una manera distinta, y conviene verlo antes de calcular:

- **El tope del 70 %** no hace menos probable ningún fallo: cambia su **efecto**. Con el NTC despegado o abierto, el PI pide el máximo, pero el máximo son 10 W y 75 °C, por debajo del suceso de arriba. Las dos ramas del NTC **desaparecen** del árbol. Y el firmware colgado solo deja la salida por encima del tope si el cuelgue corrompe el propio registro del temporizador o el puerto, mucho más raro: supondremos uno de cada cien cuelgues en lugar de uno de cada diez.
- **El perro guardián** convierte la rama del firmware en una puerta **Y**: hace falta que el firmware deje la salida al máximo **y** que el perro guardián no actúe (porque se alimenta en una interrupción, que es el error del ejercicio 3 del capítulo 26 de *Electrónica digital*, o porque el código lo desactivó).
- **El bimetálico** pone una puerta **Y** justo debajo del suceso de arriba: haga lo que haga el resto, la resistencia solo llega a 90 °C si además el bimetálico no abre.
- **Las alarmas de firmware** convierten la rama del NTC en «lectura fría **y** alarmas que no actúan». Pero no tocan el MOSFET en corto: detectan, no cortan.

El bimetálico tiene una particularidad que hay que tratar aparte: es un **fallo latente**. Si sus contactos se sueldan, nada lo delata hasta que hace falta. Su probabilidad de no actuar en el momento de la demanda depende de cuánto tiempo lleva sin comprobarse. Si se prueba cada τ horas (calentándolo y viendo que abre) y falla con tasa λ, la probabilidad de encontrarlo roto en un instante al azar es la media de 1 − e^(−λt) entre 0 y τ, que para λτ pequeño vale λτ/2:

```python
def pfd_media(fit, tau, pasos=10_000):
    lam = fit * 1e-9
    return sum(1 - math.exp(-lam * tau * (k + 0.5) / pasos) for k in range(pasos)) / pasos

print(f"{pfd_media(1000, 1000):.4g} {1000e-9 * 1000 / 2:.4g}")  # => 0.0004998 0.0005
print(f"{pfd_media(1000, T_MISION):.3g}")  # => 0.0025
```

Con un supuesto de 1000 FIT para el modo «contactos pegados», probarlo cada 1000 horas (una vez al año en este horno) deja su probabilidad de fallo en la demanda en 5·10⁻⁴; no probarlo nunca en los cinco años, cinco veces peor. La **prueba periódica** de una protección latente es parte del diseño, no un detalle de mantenimiento: sin ella, el número del árbol no es verdad.

Ahora el árbol con las cuatro capas:

```python
p.update({
    "firmware al 100 %": p_mision(FIT["firmware colgado"] * 0.01),
    "perro guardián no actúa": 0.01,
    "bimetálico no abre": pfd_media(1000, 1000),
})
con_protecciones = {
    "sobrecalentamiento": ("Y", ["potencia plena", "bimetálico no abre"]),
    "potencia plena": ("O", ["MOSFET en corto", "firmware sin vigilancia"]),
    "firmware sin vigilancia": ("Y", ["firmware al 100 %", "perro guardián no actúa"]),
}
c_despues = cortes(con_protecciones, "sobrecalentamiento")
print([sorted(c) for c in c_despues])  # => [['MOSFET en corto', 'bimetálico no abre'], ['bimetálico no abre', 'firmware al 100 %', 'perro guardián no actúa']]
print(f"{exacta(c_despues, p):.2g} {sucesos_raros(c_despues, p):.2g}")  # => 1.5e-07 1.5e-07
print(f"{riesgo_antes / exacta(c_despues, p):.2g}")  # => 5.1e+05
```

![Árbol de fallos de la planta térmica con sus protecciones. Arriba, «Disipador por encima de 90 °C», con probabilidad 1,5·10⁻⁷. Debajo, una puerta Y con dos entradas: el suceso intermedio «Potencia plena sin control», con probabilidad 3,0·10⁻⁴, y el suceso básico E5, bimetálico no abre, con probabilidad media en la demanda de 5·10⁻⁴. «Potencia plena sin control» es una puerta O de dos entradas: E1, MOSFET en corto (2,5·10⁻⁴), y el suceso intermedio «Firmware sin vigilancia» (5·10⁻⁵), que es una puerta Y de E4, firmware al 100 % (5·10⁻³), y E6, perro guardián no actúa (0,01). Un recuadro discontinuo al lado dice que E2, NTC despegado, y E3, NTC abierto, quedan fuera del árbol con el tope del 70 %, porque como mucho llevan el disipador a 75 °C.](figures/10-fault-tree-after.svg "Con las protecciones, ningún suceso básico basta solo: cada corte mínimo tiene dos o tres")

Ya no queda ningún punto único de fallo: el corte más pequeño tiene dos sucesos. La probabilidad baja de 0,077 a 1,5·10⁻⁷, unas 500 000 veces. Con sucesos tan raros, la aproximación y la cuenta exacta coinciden en las dos cifras.

Un detalle de método: multiplicar la probabilidad de que el MOSFET falle **alguna vez** en la misión por la probabilidad **media** de que el bimetálico esté roto en ese momento es una aproximación (supone que la demanda cae en un instante cualquiera del intervalo de prueba). Para dos sucesos raros e independientes es buena; los programas profesionales de árboles de fallos lo hacen con más cuidado, con la indisponibilidad de cada suceso en función del tiempo.

## Qué protección vale más

El árbol permite preguntar qué aporta cada capa por separado. La función siguiente construye el árbol para cualquier combinación y lo calcula:

```python
P_BASE = {**p, "alarmas no actúan": 0.01}

def riesgo(tope=False, perro=False, alarmas=False, bimetalico=False):
    q = dict(P_BASE)
    q["firmware al 100 %"] = p_mision(FIT["firmware colgado"] * (0.01 if tope else 0.1))
    arbol = {}
    ramas = ["MOSFET en corto", "firmware sin vigilancia" if perro else "firmware al 100 %"]
    if perro:
        arbol["firmware sin vigilancia"] = ("Y", ["firmware al 100 %", "perro guardián no actúa"])
    if not tope:
        arbol["lectura fría"] = ("O", ["NTC despegado", "NTC abierto"])
        if alarmas:
            arbol["fría sin alarma"] = ("Y", ["lectura fría", "alarmas no actúan"])
        ramas.append("fría sin alarma" if alarmas else "lectura fría")
    arbol["potencia plena"] = ("O", ramas)
    arriba = ["potencia plena", "bimetálico no abre"] if bimetalico else ["potencia plena"]
    arbol["sobrecalentamiento"] = ("Y", arriba)
    return exacta(cortes(arbol, "sobrecalentamiento"), q)

casos = {
    "nada": {}, "alarmas": {"alarmas": True}, "perro": {"perro": True}, "tope": {"tope": True},
    "tope y perro": {"tope": True, "perro": True}, "bimetálico": {"bimetalico": True},
    "todo": {"tope": True, "perro": True, "alarmas": True, "bimetalico": True},
}
for nombre, opciones in casos.items():
    print(f"{nombre:13s} {riesgo(**opciones):.2g}")
print(f"{riesgo(tope=True, perro=True):.2g} {P_BASE['MOSFET en corto']:.2g}")  # => 0.0003 0.00025
```

```text
nada          0.077
alarmas       0.049
perro         0.03
tope          0.0052
tope y perro  0.0003
bimetálico    3.9e-05
todo          1.5e-07
```

La tabla cuenta la historia del diseño entero:

- **Las alarmas solas casi no sirven** contra este suceso (de 0,077 a 0,049): eliminan la rama del NTC, pero el firmware colgado, que es el mismo firmware que tendría que dar la alarma, sigue intacto.
- **El tope del 70 % es la mejor medida de software**, quince veces mejor que nada, porque no detecta nada: hace que los fallos del NTC dejen de ser peligrosos. Cambiar el efecto suele valer más que vigilar la causa.
- **Tope y perro guardián juntos** llegan a 3·10⁻⁴, y de ahí no pasa ningún firmware: lo que queda es el MOSFET en corto (2,5·10⁻⁴), y contra él el firmware no puede hacer nada. Es la conclusión del capítulo 27 de *Señales y control*, ahora con números.
- **El bimetálico solo** es mejor que todo el software junto, porque es la única capa que está en el camino de la energía y no depende del MOSFET ni del programa.
- **Todo junto** es lo que se hace: cada capa tapa los huecos de las otras.

Para saber qué suceso básico pesa más en el resultado final se usa la **importancia de Fussell-Vesely**: la fracción de la probabilidad que viene de los cortes que contienen ese suceso. Dice dónde merece la pena gastar el siguiente euro:

```python
def fussell_vesely(conjuntos, p, suceso):
    return sucesos_raros([c for c in conjuntos if suceso in c], p) / sucesos_raros(conjuntos, p)

for suceso in ("bimetálico no abre", "MOSFET en corto", "perro guardián no actúa"):
    print(f"{suceso:24s} {fussell_vesely(c_despues, p, suceso):.2f}")
```

```text
bimetálico no abre       1.00
MOSFET en corto          0.83
perro guardián no actúa  0.17
```

El bimetálico está en todos los cortes: cualquier mejora en él (un modelo con más margen de corte en continua, probarlo más a menudo, uno segundo en serie) mejora todo el resultado en proporción. El perro guardián pesa un 17 %: mejorarlo es útil pero no es lo primero.

## El fallo de causa común

Todo lo anterior supone **independencia**: que el MOSFET y el bimetálico fallen por causas que no tienen nada que ver. Si una misma causa puede tumbar los dos, la puerta Y deja de multiplicar, y las cifras de 10⁻⁷ se vuelven fantasía. Ejemplos en esta planta:

- Alguien ajusta por error la fuente a 24 V. La resistencia recibiría 57,6 W, el MOSFET sufre, y el bimetálico, elegido para cortar 1,5 A a 12 V **en continua**, tiene que abrir 2,4 A a 24 V: en continua el arco no se apaga solo en el paso por cero, como en alterna, y los contactos pueden soldarse justo cuando deben abrir.
- Las alarmas de sensor, temperatura y modelo son tres protecciones, pero corren en el **mismo** programa, en el mismo chip, con la misma alimentación. Un cuelgue o una tensión baja las desactiva a la vez.
- Dos sensores del mismo lote, pegados con la misma cinta: se despegan juntos.

El modelo más sencillo para cuantificarlo es el **factor β**: de los fallos de cada elemento redundante, una fracción β tiene una causa común que se lleva por delante a todos. Con dos protecciones que fallan cada una con probabilidad q:

```python
def dos_protecciones(q, beta):
    independiente = (1 - beta) * q
    return independiente**2 + beta * q

print(f"{dos_protecciones(0.01, 0):.2g} {dos_protecciones(0.01, 0.1):.2g}")  # => 0.0001 0.0011
print(f"{dos_protecciones(0.01, 0.1) / dos_protecciones(0.01, 0):.1f}")  # => 10.8
```

Con solo un 10 % de causa común, la pareja es once veces peor de lo que prometía la independencia, y el término de causa común (10⁻³) domina por completo. Por eso las protecciones redundantes de verdad se hacen **diversas**: una de firmware y otra electromecánica, con principios físicos distintos, sin compartir alimentación ni montaje. El bimetálico no es la mejor protección por ser bueno, sino por ser **distinto** de todo lo demás.

## Cuándo usar cada herramienta

| | FMEA | Árbol de fallos |
|---|---|---|
| Sentido | de cada pieza a sus efectos | del suceso no deseado a sus causas |
| Encuentra | modos de fallo olvidados, efectos inesperados | combinaciones, puntos únicos de fallo, causas comunes |
| Resultado | lista priorizada de acciones | probabilidad del suceso e importancia de cada causa |
| Punto débil | no ve combinaciones de fallos | solo analiza el suceso que eliges |

Se usan juntos: el FMEA descubre qué sucesos básicos existen y cuáles tienen efectos graves; el árbol, para esos efectos graves, dice qué combinaciones los producen y cuánto ayuda cada protección. Y los dos son documentos vivos: cada avería del campo que no estaba en la tabla es una fila nueva, y cada fila nueva puede cambiar el árbol.

## En la mesa

Si montaste la planta térmica del capítulo 27 de *Señales y control*, comprueba **sin calentar nada** tres de las suposiciones de tu FMEA y tu árbol (las precauciones de aquel capítulo siguen valiendo: fuente de 12 V con el límite en 1,3 A y nada de la red de 230 V):

1. **El estado seguro del perro guardián**: con el firmware en marcha, fuerza el 70 % fijo y mide la corriente media de la fuente; luego mantén pulsado el botón de reset de la placa (lo mismo que hace el perro guardián, con los pines en entrada) y mide otra vez. La puerta del IRLZ44N debe caer a 0 V por su resistencia de 100 kΩ.
2. **La detección de la fila 4**: desconecta un extremo del NTC con la planta fría y la fuente apagada: la alarma «sensor» debe aparecer en el segundo siguiente.
3. **El bimetálico, en frío**: con el multímetro en continuidad, debe estar cerrado. Esto **no** prueba que abra: para eso hace falta calentarlo por encima de su umbral, fuera del circuito, con un secador o una placa a temperatura controlada y vigilándolo, que es justo la prueba periódica que pide el árbol.

```python
i_pico = 12 / 10                       # A con el MOSFET conduciendo
print(round(i_pico, 2), round(0.7 * i_pico, 2))  # => 1.2 0.84
```

Lo esperado, calculado y no medido: 1,2 A en los tramos de conducción y unos 0,84 A de media con el 70 % (±5 % con la resistencia al 5 %; un multímetro lento a 1 Hz oscilará alrededor de ese valor), y **0 A** con el reset pulsado. Si con el reset pulsado sigue pasando corriente, falta la resistencia de puerta a masa o el MOSFET está en corto: en los dos casos, tu árbol de fallos estaba suponiendo algo que tu montaje no cumple. Después haz el FMEA de otro montaje de los libros anteriores, por ejemplo la fuente regulada de 5 V del capítulo 6 de *Electrónica de potencia*: diez filas, con S, O y D justificadas por escrito.

## Avería

Un horno como el de la planta, en uso desde hace un año, se ha encontrado con el disipador a más de 95 °C y el plástico de alrededor deformado. El MOSFET está en corto (el polímetro da unos ohmios entre drenador y fuente con la puerta a masa), y la alarma «modelo» había saltado, según el registro. Lo que nadie entiende es el bimetálico: sacado del aparato, mide cerrado en frío, y calentado en el banco con aire caliente y un termopar pegado abre a 77 °C, dentro de su especificación. En el aparato estaba atornillado a una escuadra de aluminio fijada al disipador con un tornillo y una arandela de nailon.

<details class="ej" markdown="1">
<summary>¿Por qué no abrió un bimetálico que funciona?</summary>

Porque no estaba a la temperatura del disipador. La arandela de nailon y la escuadra ponen una resistencia térmica entre el disipador y el bimetálico comparable a la que hay entre el bimetálico y el aire, y el bimetálico se queda a medio camino entre los dos:

```python
def bimetalico(t_disipador, fraccion=0.5, t_aire=T_AMB):
    """Temperatura del bimetálico como divisor térmico: fraccion = R_aire / (R_disipador + R_aire)."""
    return t_aire + (t_disipador - t_aire) * fraccion

print(bimetalico(97.0))  # => 61.0
print(round(T_AMB + (77 - T_AMB) / 0.5, 1))  # => 129.0
```

Con el disipador en los 97 °C del MOSFET en corto, el bimetálico se queda en unos 61 °C, por debajo de su umbral de 70–80 °C; para que llegara a 77 °C, el disipador tendría que subir a 129 °C. El componente funciona; lo que falla es una **suposición del análisis**: el FMEA y el árbol daban por hecho que el bimetálico ve la temperatura del disipador, y la prueba periódica (calentarlo en el banco) comprobaba el componente, no el montaje.

La reparación: MOSFET nuevo y bimetálico atornillado directamente al disipador, con pasta térmica, junto a la resistencia. Y dos cambios en el análisis: una fila nueva en el FMEA («bimetálico mal acoplado térmicamente», con detección 10 si nadie lo comprueba) y una prueba periódica que pruebe **el sistema**, no la pieza: con el bimetálico en su sitio, calentar el disipador entero y comprobar a qué temperatura del disipador abre.
</details>

## Resumen

- El FMEA va de cada modo de fallo a su efecto, con severidad, ocurrencia y detección (1 = se detecta seguro); el árbol de fallos va del suceso no deseado a las combinaciones de causas.
- El RPN = S·O·D engaña: escalas ordinales, solo 120 valores distintos entre 1000 combinaciones, huecos, empates y una detección buena que tapa una severidad catastrófica. AIAG-VDA (2019) lo sustituyó por la prioridad de acción y la IEC 60812:2018 propone la matriz de criticidad.
- En el árbol, con sucesos independientes, la Y multiplica y la O es 1 − Π(1 − p); la suma solo vale para sucesos raros. Las tasas se convierten en probabilidad de la misión con 1 − e^(−λt).
- Los cortes mínimos dicen qué combinaciones bastan; un corte de un solo suceso es un punto único de fallo.
- En la planta térmica, sin protecciones, P ≈ 0,077 en cinco años; con el tope, el perro guardián y el bimetálico, 1,5·10⁻⁷. El tope vale más que las alarmas porque cambia el efecto; ningún firmware arregla un MOSFET en corto.
- Una protección latente solo vale lo que su prueba periódica: probabilidad media en la demanda ≈ λτ/2.
- La causa común rompe la independencia: con β = 0,1, dos protecciones son once veces peores. Las protecciones redundantes tienen que ser diversas.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero propone bajar la detección del MOSFET en corto de 7 a 2 «porque la alarma modelo lo detecta en 79 s». El RPN baja de 189 a 54 y la fila sale de la lista de acciones. ¿Qué le contestas?</summary>

Que la detección solo cuenta si permite **evitar el efecto**. La alarma detecta el corto, pero con el MOSFET en corto la puerta ya no manda y el firmware no tiene ningún otro camino para cortar la energía: el disipador llega a 97 °C igual. Puntuar D = 2 es precisamente el «arreglo con papel» del RPN: baja el número sin cambiar el riesgo. La severidad sigue siendo 9 y la ocurrencia 3, y con cualquier criterio que pese primero la severidad (la prioridad de acción de AIAG-VDA o la matriz de criticidad del capítulo) la fila sigue en zona alta. Si quiere bajar de verdad la detección, que añada con qué actuar: un MOSFET de canal P en el lado alto, gobernado por el firmware, que abra cuando salte la alarma (es la ampliación del capítulo 27 de *Señales y control*). Entonces sí: la detección sirve, y el árbol gana una puerta Y más.
</details>

<details class="ej" markdown="1">
<summary>2. Añade al árbol con protecciones ese segundo MOSFET de lado alto, que abre cuando salta la alarma «modelo». Supón que el segundo MOSFET falla en corto con 50 FIT y que la alarma no actúa con probabilidad 0,01. ¿Cuánto mejora? ¿Y si el segundo MOSFET es del mismo modelo y lote que el primero, con un β de 0,1 entre los dos?</summary>

El MOSFET en corto deja de ser una rama directa de «potencia plena»: ahora hace falta el corto del primero **y** que el segundo camino no corte (la alarma no actúa **o** el segundo MOSFET también está en corto):

```python
p["alarma no actúa"] = 0.01
p["MOSFET alto en corto"] = p_mision(50)
dos_mosfet = {
    "sobrecalentamiento": ("Y", ["potencia plena", "bimetálico no abre"]),
    "potencia plena": ("O", ["MOSFETs sin corte", "firmware sin vigilancia"]),
    "MOSFETs sin corte": ("Y", ["MOSFET en corto", "segundo camino falla"]),
    "segundo camino falla": ("O", ["alarma no actúa", "MOSFET alto en corto"]),
    "firmware sin vigilancia": ("Y", ["firmware al 100 %", "perro guardián no actúa"]),
}
c_dos = cortes(dos_mosfet, "sobrecalentamiento")
print(f"{exacta(c_dos, p):.2g} {exacta(c_despues, p) / exacta(c_dos, p):.1f}")  # => 2.6e-08 5.7
```

Mejora unas seis veces, no cien: en cuanto el MOSFET deja de dominar, lo que queda es la rama del firmware sin vigilancia (2,5·10⁻⁸), que el segundo MOSFET no toca, porque si el firmware está colgado tampoco abrirá el segundo camino. Con causa común entre los dos MOSFET, una fracción β = 0,1 de los cortos del primero se lleva también al segundo: ese término, 0,1 · 2,5·10⁻⁴ · 5·10⁻⁴ ≈ 1,3·10⁻⁸, es la mitad del resultado anterior por sí solo. La diversidad vuelve a aparecer: mejor un segundo camino de otra tecnología (un relé, un MOSFET de otro fabricante y otra tensión) que dos piezas iguales.
</details>

<details class="ej" markdown="1">
<summary>3. Le pides a una IA un FMEA de un cargador de baterías de litio de una celda y te devuelve cuarenta filas ordenadas por RPN, con el «cortocircuito en la celda» en el puesto 31 porque tiene O = 1 y D = 3. ¿Qué revisas antes de fiarte de la tabla?</summary>

Primero, el criterio de ordenación: un cortocircuito en una celda de litio puede acabar en fuego (severidad 10), y ordenar por RPN lo hunde por tener ocurrencia y detección bajas; con una prioridad que pese primero la severidad, o simplemente separando todas las filas de S ≥ 9 para revisarlas una a una, vuelve arriba. Segundo, las puntuaciones: ¿de dónde sale O = 1? ¿Hay un criterio escrito, una tasa del fabricante de la celda, o es un número que suena bien? Y D = 3: ¿qué detecta el corto, y puede actuar a tiempo (un circuito de protección de la celda, un fusible), o solo lo registra? Tercero, lo que falta: una tabla generada sin conocer el circuito suele tener filas genéricas y olvidar los modos propios del diseño (el MOSFET de protección en corto, el NTC de la batería desconectado que deja cargar sin límite de temperatura, la causa común entre el cargador y su propia protección si comparten chip). Y por último, que un FMEA no sustituye al árbol: para el suceso «fuego en la celda», haz el árbol y busca los cortes de un solo suceso. Las precauciones con el litio del capítulo 18 valen también al probar cualquiera de esas detecciones.
</details>
