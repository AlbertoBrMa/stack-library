# Rendimiento, normas y placa de características

Hasta aquí, el motor de referencia ha sido un circuito equivalente y unas ecuaciones. En una fábrica es otra cosa: una carcasa con una chapa remachada que dice 4 kW, 400 V, IE3, S1, IP55 y clase F, y detrás de cada una de esas siglas hay una pregunta concreta. ¿Cuánta energía se pierde en calor y cuánto cuesta al año? ¿Se puede vender este motor en la Unión Europea? ¿Aguanta arrancar diez veces por hora? ¿Se le puede echar agua con una manguera? ¿Cuánto se puede calentar antes de que el aislamiento empiece a envejecer deprisa? Y, si se calienta, ¿quién lo desconecta?

Este capítulo responde a esas preguntas con el motor de referencia: dónde se van sus pérdidas y cómo varía su rendimiento con la carga, qué son las clases IE y qué exige el Reglamento (UE) 2019/1781, qué significan los servicios S1 a S10, los grados IP y las clases térmicas, cómo se protege un motor contra el calor y, al final, cómo se lee su placa. Es el capítulo que necesitas cuando revisas el pliego de un variador, eliges un motor de catálogo o le preguntas a una IA si un motor «cumple», y quieres saber si la respuesta tiene sentido.

## Dónde se pierde la energía

Un motor de inducción convierte potencia eléctrica en mecánica con cinco pérdidas, que ya han ido saliendo en los capítulos 13 y 14:

- **Cobre del estátor**, 3·I1²·R1: crece con el cuadrado de la corriente.
- **Cobre del rotor** (la jaula), s·P_entrehierro: la potencia que cruza el entrehierro se reparte en mecánica, (1 − s), y calor en el rotor, s. Por eso un motor con mucho deslizamiento es un motor con mal rendimiento.
- **Hierro** (histéresis y Foucault, capítulo 2): depende de la tensión y la frecuencia, casi nada de la carga. El modelo base del libro las desprecia; aquí las añadimos con una resistencia Rfe en paralelo con la rama magnetizante.
- **Mecánicas**: rozamiento de los cojinetes y el ventilador, 60 W en el motor de referencia, casi constantes a velocidad constante.
- **Adicionales en carga** (*stray load losses*): armónicos del campo por las ranuras, corrientes en las chapas por los extremos del devanado… El circuito equivalente no las ve, y las normas de ensayo (IEC 60034-2-1) las miden o les asignan un valor. Aquí se quedan fuera, y es una de las razones por las que el rendimiento que calculamos es optimista.

Con el circuito equivalente del capítulo 13 y, como hipótesis del capítulo, Rfe = 1400 Ω por fase (unos 100 W de pérdidas en el hierro, un valor plausible para un motor de este tamaño, no un dato de catálogo), el punto de funcionamiento a 4,0 kW en el eje:

```python
import math

V = 400 / math.sqrt(3)
W = 2 * math.pi * 50
R1, R2, X1, X2, XM = 1.4, 1.1, 2.2, 2.2, 75.0
P_MEC = 60.0


def punto(s, rfe=None):
    """Punto de funcionamiento del motor de referencia, con o sin pérdidas en el hierro."""
    z2 = R2 / s + 1j * X2
    zm = 1j * XM if rfe is None else rfe * 1j * XM / (rfe + 1j * XM)
    i1 = V / (R1 + 1j * X1 + zm * z2 / (zm + z2))
    e = V - i1 * (R1 + 1j * X1)
    p_gap = 3 * abs(e / z2) ** 2 * R2 / s
    p_ent = 3 * (V * i1.conjugate()).real
    return {"s": s, "i1": abs(i1), "cos": p_ent / (3 * V * abs(i1)), "p_ent": p_ent,
            "p_sal": p_gap * (1 - s) - P_MEC, "cu1": 3 * abs(i1) ** 2 * R1, "cu2": s * p_gap,
            "fe": 0.0 if rfe is None else 3 * abs(e) ** 2 / rfe, "rpm": (1 - s) * 1500}


def a_potencia(p_sal, rfe=None):
    """Deslizamiento que da esa potencia en el eje (bisección)."""
    lo, hi = 1e-4, 0.1
    for _ in range(60):
        s = (lo + hi) / 2
        lo, hi = (s, hi) if punto(s, rfe)["p_sal"] < p_sal else (lo, s)
    return punto(lo, rfe)


base, real = a_potencia(4000), a_potencia(4000, rfe=1400)
for d in (base, real):
    print(round(d["rpm"]), round(d["i1"], 2), round(d["cos"], 3), round(100 * d["p_sal"] / d["p_ent"], 2))
print(round(real["cu1"]), round(real["cu2"]), round(real["fe"]), round(P_MEC))  # => 234 142 98 60
print(round(punto(0.035)["p_sal"]))  # => 4134
```

```text
1449 7.32 0.873 90.36
1449 7.46 0.877 88.22
```

Sin hierro, 90,4 %; con los 98 W de hierro de la hipótesis, 88,2 %. Las pérdidas totales a 4 kW son 534 W: 234 en el cobre del estátor, 142 en la jaula, 98 en el hierro y 60 mecánicas. Un detalle: con el deslizamiento nominal del libro, s = 0,035, el modelo da 4,13 kW en el eje, no 4,0. Los 4 kW de la placa son el escalón de potencia normalizado del motor, y el punto exacto a 4,0 kW cae en s = 0,0337, unas pocas revoluciones por minuto más deprisa. Es la diferencia entre el «punto nominal» redondeado de un libro y lo que mide un banco de ensayo.

## El rendimiento frente a la carga

Las pérdidas constantes (hierro y mecánicas) pesan mucho con poca carga; las de cobre, que crecen con el cuadrado de la corriente, con mucha. El rendimiento es máximo donde las dos se igualan, que en los motores reales suele caer entre el 75 % y el 100 % de la carga. Por debajo del 50 % cae deprisa, y es el caso típico de un motor **sobredimensionado**: el de 15 kW que alguien eligió «por si acaso» para una bomba que pide 5.

```python
for frac in (1.0, 0.75, 0.5, 0.25):
    d = a_potencia(4000 * frac, rfe=1400)
    print(frac, round(100 * d["p_sal"] / d["p_ent"], 1), round(d["i1"], 2), round(d["cos"], 2))
```

```text
1.0 88.2 7.46 0.88
0.75 88.7 5.88 0.83
0.5 87.6 4.5 0.73
0.25 81.7 3.47 0.51
```

El máximo está cerca del 75 % (88,7 %), al 50 % todavía da un 87,6 % y al 25 %, un 81,7 %. Fíjate también en la corriente y el cos φ: al 25 % de carga el motor sigue tomando 3,47 A, casi la mitad de la nominal, porque la corriente magnetizante no baja con la carga. Un motor medio vacío no gasta casi nada en el eje, pero carga la instalación con corriente reactiva.

![Gráfica del rendimiento del motor de referencia frente a la potencia en el eje, del 10 % al 120 % de los 4 kW. La curva del modelo sin pérdidas en el hierro sube deprisa y se mantiene por encima del 90 % entre el 30 % y el 100 % de carga, con un máximo de un 92 % hacia el 50 %. La curva con los 98 W de hierro de la hipótesis queda por debajo, con un máximo de un 88,7 % hacia el 75 % y un 81,7 % al 25 %. Tres marcas horizontales cortas al 100 % de carga dan los rendimientos mínimos de las clases para un motor de 4 kW y cuatro polos a 50 Hz: IE2 86,6 %, IE3 88,6 % e IE4 91,1 %. La curva con hierro cruza el 100 % en 88,2 %, entre IE2 e IE3.](figures/27-efficiency-load.svg "Las pérdidas constantes mandan con poca carga; las del cobre, con mucha")

## Las clases IE

La norma IEC 60034-30-1 clasifica el rendimiento de los motores de red de velocidad fija en clases: IE1 (estándar), IE2 (alto), IE3 (*premium*) e IE4 (*super premium*). Cada clase es una tabla de rendimientos mínimos según la potencia, el número de polos y la frecuencia, medidos a plena carga con los métodos de IEC 60034-2-1. La norma se compra; lo que interesa a la mayoría está en el propio Reglamento europeo, que reproduce las tablas que obliga a cumplir. Para un motor de 4 kW y cuatro polos a 50 Hz, según los cuadros 1 a 3 del anexo I del Reglamento (UE) 2019/1781: **IE2, 86,6 %; IE3, 88,6 %; IE4, 91,1 %**.

El motor de referencia con su hierro da 88,2 % a 4 kW: IE2, a cuatro décimas de IE3. Sin el hierro (el modelo base del libro), 90,4 %: IE3. Y esas décimas cuestan dinero, porque un motor industrial trabaja miles de horas al año y su factura eléctrica a lo largo de su vida es muchas veces su precio:

```python
horas = 4000                                    # un turno y medio, cinco días por semana
for clase, eta in (("IE2", 0.866), ("IE3", 0.886), ("IE4", 0.911)):
    perdidas = 4000 * (1 / eta - 1)
    print(clase, round(perdidas), round(perdidas * horas / 1000))
```

```text
IE2 619 2476
IE3 515 2059
IE4 391 1563
```

Pasar de IE2 a IE3 ahorra 104 W en pérdidas: 417 kWh al año a plena carga en este horario, y de IE3 a IE4, otros 496. Multiplica por tu precio del kilovatio-hora y por los años de vida del motor (fácilmente quince o veinte) y compara con la diferencia de precio entre los dos motores del catálogo. Esa cuenta es la que justifica el Reglamento.

¿Cómo se consigue un punto más? Con más cobre en las ranuras (menos R1), barras de jaula más gruesas o de cobre en lugar de aluminio (menos R2 y menos deslizamiento), chapa magnética de menos pérdidas y más fina, un entrehierro y un ventilador optimizados. Todo eso es más material y más caro. Por encima de IE4, las máquinas de jaula se quedan cortas, y aparecen los motores de imanes permanentes y de reluctancia síncrona (capítulos 18 y 19), que no tienen pérdidas en el rotor; pero esos necesitan variador, y la IEC 60034-30-1 trata de motores que arrancan directamente en la red.

## El Reglamento (UE) 2019/1781

El Reglamento (UE) 2019/1781 de la Comisión fija los requisitos de diseño ecológico de los motores eléctricos y los variadores de velocidad, y sustituye al anterior Reglamento (CE) 640/2009. Lo modificó el Reglamento (UE) 2021/341. Lo que sigue está comprobado en los textos de EUR-Lex (CELEX 32019R1781 y 32021R0341); lo que no está aquí (las exenciones completas, las tolerancias de verificación, la documentación técnica) está allí.

**Qué motores.** Los motores de inducción sin escobillas, para 50 Hz, 60 Hz o 50/60 Hz, con dos, cuatro, seis u ocho polos, de 0,12 kW a 1000 kW, y de servicio continuo (artículo 2). Se excluyen, entre otros, los motores totalmente integrados en un producto que no se pueden ensayar aparte, los motores con variador integrado que no se pueden ensayar aparte, los que tienen un freno que es parte esencial de su construcción interior, los diseñados para condiciones extremas, los sumergibles, los de baterías, los portátiles y guiados a mano, los de conmutador mecánico, los multivelocidad y los de tracción. Los motores de imanes permanentes y los de continua no entran, porque no son «de inducción»; un gimbal de 12 V, tampoco.

**Qué clase y desde cuándo** (anexo I, punto 1):

| Desde | Motores | Clase mínima |
|---|---|---|
| 1 de julio de 2021 | Trifásicos de 0,75 a 1000 kW, 2, 4, 6 u 8 polos (salvo Ex eb) | IE3 |
| 1 de julio de 2021 | Trifásicos de 0,12 a menos de 0,75 kW, 2, 4, 6 u 8 polos (salvo Ex eb) | IE2 |
| 1 de julio de 2023 | Motores Ex eb (seguridad aumentada) de 0,12 a 1000 kW | IE2 |
| 1 de julio de 2023 | Monofásicos de 0,12 kW o más | IE2 |
| 1 de julio de 2023 | Trifásicos de 75 a 200 kW, 2, 4 o 6 polos (sin freno, ni Ex eb, ni otras protecciones contra explosiones) | IE4 |

**Variadores.** Desde el 1 de julio de 2021, los variadores de velocidad trifásicos para motores de 0,12 a 1000 kW, con tensión de entrada de más de 100 V y hasta 1000 V de alterna, no pueden superar las pérdidas que corresponden a la clase IE2 de variadores (anexo I, punto 3). Es otra escala IE, definida para el conjunto variador, no la de los motores. Se excluyen, entre otros, los variadores regenerativos y los de corriente de entrada senoidal.

**Qué cambió en 2021.** El Reglamento (UE) 2021/341 reescribió la exención de los motores de recambio (solo los que se venden antes del 1 de julio de 2029 para sustituir un motor idéntico integrado en un producto comercializado antes de las fechas de la tabla, y marcados como tales), excluyó los variadores formados por una sola carcasa con variadores conformes dentro, añadió tablas de rendimiento a 60 Hz, admitió que la información del producto se dé con un enlace o un código QR, y precisó que los rendimientos se declaran a plena carga, al 75 % y al 50 %, redondeados a un decimal. Sus cambios al reglamento de motores se aplican desde el 1 de julio de 2021.

**Qué va en la placa.** El anexo I, punto 2, pide que el rendimiento nominal (a plena carga, al 75 % y al 50 %), el nivel de eficiencia (IE2, IE3 o IE4) y el año de fabricación figuren de forma duradera en la placa de características o cerca de ella (si la placa es demasiado pequeña, basta el rendimiento a plena carga); el resto de la información (las pérdidas en siete puntos de par y velocidad, por ejemplo) va en la documentación técnica y en la web del fabricante.

Con esa tabla, el motor de referencia con su hierro, IE2 con 4 kW, **no se podría comercializar como motor nuevo en la UE desde julio de 2021**, salvo como recambio en las condiciones de la exención. Si revisas el pliego de una máquina o la respuesta de una IA que dice que un motor «cumple», las preguntas son tres: ¿qué potencia, polos y tipo tiene (para ver si entra)?, ¿qué clase pone la placa y con qué rendimiento a plena carga?, ¿y está en alguna exención de la lista?

## Los servicios S1 a S10

La potencia de un motor no es un número absoluto: es la que puede dar **sin pasar de su temperatura admisible**, con un patrón de carga concreto. La norma IEC 60034-1 define diez patrones, los **servicios tipo**, y la placa dice para cuál vale su potencia:

| Servicio | Qué es |
|---|---|
| S1 | Continuo: carga constante el tiempo suficiente para llegar al equilibrio térmico. |
| S2 | Temporal: carga constante durante un tiempo menor que el de llegar al equilibrio, y reposo hasta volver a la temperatura del refrigerante (a 2 K). Se indica con la duración: S2 60 min. |
| S3 | Intermitente periódico: ciclos iguales de carga constante y reposo, sin que el arranque influya en el calentamiento. Se indica con el factor de marcha: S3 25 %. |
| S4 | Como S3, pero con el arranque dentro del ciclo, que sí calienta. |
| S5 | Como S4, con frenado eléctrico. |
| S6 | Continuo con carga intermitente: ciclos de carga y de marcha en vacío, sin reposo. |
| S7 | Como S6, con arranque y frenado eléctrico. |
| S8 | Continuo con cambios periódicos de carga y velocidad. |
| S9 | Variaciones no periódicas de carga y velocidad (el típico de un motor con variador). |
| S10 | Cargas constantes discretas, con una esperanza de vida térmica relativa. |

Salvo que se diga otra cosa, los ciclos de S3 a S8 duran 10 minutos y el factor de marcha es del 15, 25, 40 o 60 % (IEC 60034-1, apartado 5.2.3).

Lo que hay detrás es un modelo térmico. Si el devanado se comporta, en primera aproximación, como un cuerpo con una constante de tiempo térmica τ, su calentamiento sube con 1 − e^(−t/τ) hacia el valor de régimen, que es proporcional a las pérdidas. Con τ = 25 min (una hipótesis del orden de lo que tiene un motor de este tamaño; el fabricante la da en algunos catálogos o se mide) y 80 K de calentamiento con las 534 W de pérdidas a plena carga, ¿cuánta carga aguanta el motor en S2 10 min o en S3 25 %? Las pérdidas constantes (158 W de hierro y mecánicas) no cambian con la carga; las de cobre (376 W) crecen con su cuadrado:

```python
TAU, DT_N = 25.0, 80.0                          # minutos y kelvin (hipótesis del capítulo)
P_CTE, P_VAR = 158.0, 376.0                     # vatios a plena carga (con el hierro)


def regimen(k):
    """Calentamiento de equilibrio con la carga k (1 = nominal)."""
    return DT_N * (P_CTE + P_VAR * k * k) / (P_CTE + P_VAR)


def carga_para(regimen_maximo):
    return math.sqrt((regimen_maximo / DT_N * (P_CTE + P_VAR) - P_CTE) / P_VAR)


def pico_s3(k, marcha=2.5, reposo=7.5):
    """Calentamiento máximo en el régimen periódico de S3 (ciclo de 10 min)."""
    a, b = math.exp(-marcha / TAU), math.exp(-reposo / TAU)
    return regimen(k) * (1 - a) / (1 - a * b)


k_s2 = carga_para(DT_N / (1 - math.exp(-10 / TAU)))
k_s3 = carga_para(DT_N * (1 - math.exp(-2.5 / TAU) * math.exp(-7.5 / TAU)) / (1 - math.exp(-2.5 / TAU)))
print(round(k_s2, 2), round(k_s3, 2), round(pico_s3(k_s3), 1))  # => 1.97 2.12 80.0
```

En S2 10 min, el motor aguanta casi el doble de su carga nominal (1,97 veces): diez minutos no le dan tiempo a calentarse. En S3 25 %, 2,12 veces. En la práctica, el límite lo pone otra cosa antes: el par máximo (81,8 N·m, tres veces el nominal) y la corriente, que con el doble de carga pasa de 14 A. Y el modelo es generoso con el reposo: en un motor autoventilado, el ventilador se para con el motor y la constante de tiempo de enfriamiento es mayor que la de calentamiento, así que el pico real es más alto. Por eso el fabricante da la potencia para cada servicio en su catálogo, y por eso un motor de una grúa (S3, S4 o S5) no es intercambiable sin más con el de una bomba (S1).

![Gráfica del calentamiento del devanado frente al tiempo, de 0 a 120 minutos, con el modelo de primer orden de τ = 25 min. En S1 con la carga nominal, sube hacia 80 K: 73 K a los 60 minutos y 79 K a los 120. En S2 10 min con 1,97 veces la carga, sube deprisa hasta 80 K en el minuto 10 y luego se enfría hacia cero. En S3 25 % con 2,12 veces la carga, en ciclos de 10 minutos (2,5 de marcha y 7,5 de reposo), sube en dientes de sierra hacia un régimen periódico que, pasada una hora y media, oscila entre unos 59 y 80 K. Una línea horizontal discontinua marca los 80 K admisibles.](figures/27-duty-heating.svg "La misma temperatura máxima con tres patrones de carga: por eso la potencia depende del servicio")

El servicio S10 da una vuelta más: en lugar de un límite de temperatura, una **esperanza de vida térmica relativa**. El anexo A de IEC 60034-1 la calcula como 1/TL = Σ Δtᵢ·2^(ΔΘᵢ/k), donde Δtᵢ es la fracción del ciclo con cada carga, ΔΘᵢ cuánto se calienta el devanado por encima del calentamiento nominal con esa carga, y k el aumento de temperatura que reduce la vida del aislamiento a la mitad. La norma pide determinar k por ensayo; la regla práctica clásica es k ≈ 10 K, y con ella:

```python
def vida_relativa(cargas, k=10.0):
    """cargas: (fracción del ciclo, kelvin por encima del calentamiento nominal)."""
    return 1 / sum(f * 2 ** (d / k) for f, d in cargas)

print(vida_relativa([(0.5, 10), (0.5, -10)]))  # => 0.8
print(round(vida_relativa([(0.9, 0), (0.1, 20)]), 2))  # => 0.77
```

Medio ciclo 10 K por encima y medio 10 K por debajo no se compensan: la vida queda en el 80 %, porque el envejecimiento crece de forma exponencial con la temperatura. Y un 10 % del tiempo 20 K por encima del nominal se come casi una cuarta parte de la vida. El aislamiento es una reacción química (la de Arrhenius), y las reacciones químicas no promedian temperaturas.

## Aislamiento y temperatura

La clase térmica del aislamiento (IEC 60085) es la temperatura máxima para la que está pensado el sistema aislante: 130 (B), 155 (F) y 180 (H) son las habituales en motores. La norma IEC 60034-1 (tabla 7, en la edición de 2010) limita el **calentamiento** medio del devanado, medido por el aumento de su resistencia, con 40 °C de aire de refrigeración: para los devanados de alterna de máquinas de 200 kW o menos, **80 K en clase B, 105 K en clase F y 125 K en clase H**. Los 25 K que faltan hasta la clase (40 + 80 = 120 °C frente a 130) son el margen para el **punto caliente**: la temperatura media que da la resistencia no es la del sitio más caliente de la ranura.

Muchos fabricantes venden motores con aislamiento de clase F pero calentamiento de clase B («clase F, calentamiento B»): el devanado llega como mucho a 40 + 80 °C con un aislamiento que aguantaría 155. Esos 25 K de margen, con la regla de los 10 K, multiplican la vida térmica por más de cinco, y permiten trabajar con un 10 o 15 % de sobrecarga, a más altitud o con un variador (que calienta más por los armónicos) sin salirse de la clase.

El **método de la resistencia** es la forma normalizada de medir ese calentamiento: el cobre aumenta su resistencia con la temperatura, y (θ2 + k)/(θ1 + k) = R2/R1, con k = 235 para el cobre y 225 para el aluminio (IEC 60034-1, apartado 8.6.2.2). Basta con medir la resistencia del devanado en frío, a temperatura conocida, y en caliente, nada más parar el motor:

```python
def temperatura(r_caliente, r_frio, t_frio, k=235.0):
    return r_caliente / r_frio * (t_frio + k) - k

print(round(temperatura(1.75, 1.40, 20.0), 1))  # => 83.8
print(round(temperatura(1.75, 1.40, 20.0) - 40.0, 1))  # => 43.8
```

Si R1 = 1,40 Ω a 20 °C sube a 1,75 Ω, el devanado está a 83,8 °C: con 40 °C de aire sería un calentamiento de 43,8 K, muy por debajo de 80. Un 25 % más de resistencia son unos 64 K más: es la misma cuenta que hace que el rotor caliente desajuste el control vectorial (capítulo 25), y que la caída en R1 de un motor caliente sea un 25 % mayor que en frío.

## Grados IP

El código IP (IEC 60529, aplicada a las máquinas rotativas por IEC 60034-5) son dos cifras. La primera, de 0 a 6, dice cuánto protege la envolvente contra la entrada de sólidos y contra el contacto con partes peligrosas: 2, contra los dedos (objetos de más de 12,5 mm); 4, contra alambres de más de 1 mm; 5, protegida contra el polvo (puede entrar algo, pero no lo suficiente para afectar al funcionamiento); 6, estanca al polvo. La segunda, de 0 a 9, contra el agua: 3, lluvia fina hasta 60° de la vertical; 4, salpicaduras desde cualquier dirección; 5, chorros de agua; 6, chorros potentes; 7, inmersión temporal; 8, inmersión continua en las condiciones que se pacten; 9, chorros a alta presión y temperatura.

**IP55** es el estándar de un motor industrial cerrado: polvo y chorros de agua, con una manguera pero no con una hidrolimpiadora. **IP23**, el de los motores abiertos de gran potencia, en una sala limpia. **IP66** o más, en la industria alimentaria, donde se limpia todo a presión. Al lado suele ir el código IC (IEC 60034-6), que dice cómo se refrigera: **IC 411** es el motor cerrado con ventilador propio en el eje que sopla sobre la carcasa con aletas, el de casi todos los motores de jaula pequeños.

## Proteger el motor del calor

Un motor no muere de sobrecorriente; muere de sobretemperatura, cuando el aislamiento se degrada y aparece un cortocircuito entre espiras o contra la carcasa. La protección tiene que imitar la temperatura, y hay dos familias:

- **Por la corriente**: un relé térmico (o la función de sobrecarga de un guardamotor) calienta un bimetal con la corriente del motor, o calcula un modelo térmico I²·t, y dispara si la «temperatura» de su modelo pasa de un umbral. La **clase de disparo** dice lo deprisa que dispara con una sobrecorriente fuerte: según la tabla de IEC 60947-4-1 que reproducen los catálogos de los fabricantes (lo he comprobado en el de ABB, no en la norma), con 7,2 veces la corriente de ajuste y partiendo en frío, entre 4 y 10 s en clase 10, entre 6 y 20 s en clase 20 y entre 9 y 30 s en clase 30; con 1,05 veces no debe disparar. La clase 10 vale para arranques normales; un ventilador de gran inercia, que tarda en acelerar, necesita clase 20 o 30, o el relé disparará en cada arranque.
- **Por la temperatura**: sondas en el propio devanado. Termistores PTC, uno por fase y en serie, cuya resistencia salta bruscamente (de cientos de ohmios a varios kilohmios) al pasar de su temperatura de disparo, leídos por un relé específico; interruptores bimetálicos en el devanado; o sondas PT100 y KTY que dan la temperatura de forma continua al variador o al PLC.

La protección por corriente no ve lo que no es corriente: un ventilador atascado, una refrigeración tapada por la suciedad, una temperatura ambiente de 50 °C o un motor que arranca muchas veces seguidas (cada arranque, con 46 A en lugar de 7,5, es un pico de calor que el modelo del relé puede no tener en cuenta). La protección por temperatura sí, y por eso los motores con variador, que giran despacio (con el ventilador del eje casi parado) o con armónicos, suelen llevar PTC o KTY. Los variadores modernos tienen además su propio modelo térmico del motor, calculado con la corriente y la velocidad, que sustituye al relé térmico.

## Leer la placa

Con todo lo anterior, la placa del motor de referencia, con los valores que da el modelo con las pérdidas en el hierro de la hipótesis a 4,0 kW en el eje:

![Placa de características del motor de referencia del libro, dibujada como una chapa rectangular con filas de datos. Arriba, «3~ Mot.» y «IEC 60034-1». Fila de tensiones y corrientes: 400 V en estrella con 7,46 A y 230 V en triángulo con 12,9 A, 50 Hz. Potencia 4,0 kW, 1449 min⁻¹, cos φ 0,88. Rendimiento 88,2 % al 100 %, 88,7 % al 75 % y 87,6 % al 50 % de carga, clase IE2. Servicio S1, protección IP55, refrigeración IC 411, clase térmica 155 (F), calentamiento de clase B, año de fabricación 2026. Un recuadro aclara que es la placa del motor de referencia del libro, calculada con el modelo, no la de un motor comercial.](figures/27-nameplate.svg "Cada sigla de la placa responde a una pregunta: cuánto da, cuánto gasta, cuánto aguanta y dónde")

Se lee así:

- **400 V Y / 230 V Δ, 7,46 / 12,9 A.** Cada fase del devanado está pensada para 230 V. En una red de 400 V entre fases se conecta en estrella (cada fase recibe 400/√3 = 230 V); en una de 230 V entre fases, en triángulo. La corriente de línea en triángulo es √3 veces mayor para la misma potencia. El arranque estrella-triángulo (capítulo 14) solo es posible si el motor admite triángulo con la tensión de la red: este, en una red de 400 V, no (necesitaría la placa 690 V Y / 400 V Δ).
- **4,0 kW, 1449 min⁻¹, cos φ 0,88.** Potencia **mecánica en el eje**, no eléctrica. La velocidad dice el deslizamiento a plena carga (0,034) y, con ella, el par nominal: 4000/(1449·2π/60) = 26,4 N·m. El cos φ y el rendimiento dan la potencia eléctrica: √3·400·7,46·0,88 = 4,55 kW, que coincide con 4,0/0,882.
- **88,2 / 88,7 / 87,6 %, IE2, 2026.** Lo que pide el Reglamento en la placa; con ellos y la potencia sale la pérdida en cada punto.
- **S1, IP55, IC 411, 155 (F), ΔT clase B.** Servicio continuo; cerrado contra polvo y chorros, con ventilador propio; aislamiento clase F con calentamiento de clase B.

```python
par_nominal = 4000 / (1449 * 2 * math.pi / 60)
p_electrica = math.sqrt(3) * 400 * 7.46 * 0.877
print(round(par_nominal, 1), round(p_electrica), round(4000 / 0.8822))  # => 26.4 4533 4534
print(round(7.46 * math.sqrt(3), 1), round(1 - 1449 / 1500, 3))  # => 12.9 0.034
```

## En la mesa

La práctica es el método de la resistencia con el PMSM de referencia (el gimbal, 5,0 Ω por fase y 10 Ω entre dos terminales en estrella), sin red y sin girar: el devanado se calienta con corriente continua, que es la forma más segura de calentar un motor en la mesa, y su temperatura se sigue por su resistencia.

Fija el motor sobre una superficie que no se estropee con 60 °C (no lo pegues a la mesa con cinta, que la temperatura despega) y conecta la fuente de laboratorio entre dos terminales, con el **límite de corriente en 0,40 A** y la tensión a 12 V: la fuente trabajará en modo corriente. Mide la tensión **en los propios terminales del motor** con el multímetro (no en las bornas de la fuente: es la medida a cuatro hilos, que no incluye los cables ni los contactos) y apunta la temperatura del ambiente. Cada minuto, durante 15 minutos, apunta la tensión; luego desconecta y sigue midiendo la resistencia con el óhmetro mientras se enfría.

```python
I, R_FRIO, T_FRIO = 0.40, 10.0, 20.0            # 10 Ω entre terminales a 20 °C
print(round(I * R_FRIO, 2), round(I**2 * R_FRIO, 2))  # => 4.0 1.6
for t in (40.0, 60.0, 80.0):
    r = R_FRIO * (t + 235) / (T_FRIO + 235)
    print(t, round(r, 2), round(I * r, 2))
```

```text
40.0 10.78 4.31
60.0 11.57 4.63
80.0 12.35 4.94
```

Al conectar, 4,00 V (1,6 W en el cobre); cada 0,3 V de más son unos 20 °C. El calentamiento final no lo puedo predecir con un número, porque depende de cómo disipe el motor en tu montaje (su resistencia térmica no viene en ninguna hoja de datos de gimbal); lo que sí puedes hacer es ajustar tus medidas a una exponencial y sacar τ y el calentamiento de régimen, que es exactamente lo que hace un fabricante para dar la constante de tiempo térmica de su catálogo. Con un termopar pegado a la carcasa, comprueba que el devanado está más caliente que la superficie: la resistencia mide dentro; el termopar, fuera.

## Avería

Repites la práctica con otro gimbal igual y la cuenta da algo raro: la tensión medida con la fuente encendida empieza en 4,48 V (no en 4,0), y al calcular la temperatura sale 49 °C en el primer segundo, con el motor todavía frío al tacto. A los 15 minutos la cuenta dice 95 °C, pero el termopar de la carcasa marca solo 41 °C. Al medir el motor frío con el óhmetro entre los dos terminales, sale 10,0 Ω.

<details class="ej" markdown="1">
<summary>¿Qué está mal en la medida?</summary>

La tensión no se está midiendo en los terminales del motor, sino en las bornas de la fuente (o con las puntas del multímetro en las pinzas de cocodrilo, que es lo mismo): la medida incluye los cables y los contactos. 4,48 V con 0,40 A son 11,2 Ω, así que hay 1,2 Ω en serie con el motor: unos cables finos y largos y dos pinzas flojas. Con R_frío = 10,0 Ω, la cuenta convierte esos 1,2 Ω de más en (11,2/10)·255 − 235 = 50,6 °C, y lo que se ve es casi eso en el primer segundo.

```python
print(round(11.2 / 10.0 * 255 - 235, 1))  # => 50.6
```

Además, los contactos se calientan y cambian con el tiempo, así que el error tampoco es constante: por eso la temperatura «sube» más de lo que sube el devanado. Arreglo: la medida a cuatro hilos, con las puntas del multímetro directamente en los terminales del motor (o soldadas a ellos), de forma que por ellas no circule la corriente de la fuente. Es el mismo problema que tienen los ensayos de motores grandes, donde la resistencia de un devanado de pocos miliohmios es comparable con la de los contactos: la norma pide medirla con un método de cuatro hilos.
</details>

## Resumen

- Las pérdidas de un motor de inducción son cobre del estátor, cobre del rotor (s·P_entrehierro), hierro, mecánicas y adicionales. El motor de referencia, con unos 100 W de hierro de hipótesis, pierde 534 W a 4 kW y rinde un 88,2 %; su rendimiento es máximo cerca del 75 % de carga y cae deprisa por debajo del 50 %.
- Las clases IE de IEC 60034-30-1 fijan rendimientos mínimos por potencia y polos: a 4 kW y cuatro polos, IE2 86,6 %, IE3 88,6 % e IE4 91,1 %.
- El Reglamento (UE) 2019/1781 (modificado por el 2021/341) exige, desde el 1 de julio de 2021, IE3 a los motores trifásicos de 0,75 a 1000 kW (IE2 de 0,12 a 0,75 kW), y desde el 1 de julio de 2023, IE2 a los Ex eb y monofásicos e IE4 a los de 75 a 200 kW; a los variadores, IE2. La placa lleva el rendimiento al 100, 75 y 50 %, la clase y el año.
- La potencia de la placa vale para un servicio (S1 a S10): el mismo motor da casi el doble en S2 10 min que en S1, porque lo que manda es la temperatura del devanado.
- El aislamiento envejece de forma exponencial con la temperatura. Con 40 °C de ambiente, el calentamiento medido por resistencia se limita a 80 K en clase B, 105 K en F y 125 K en H; «clase F, calentamiento B» deja margen.
- IP dice contra qué sólidos y agua protege la envolvente (IP55: polvo y chorros); la protección térmica imita la temperatura con un modelo de la corriente (relés de clase 10, 20 o 30) o la mide con sondas en el devanado.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una bomba de 4 kW trabaja al 50 % de carga 6000 horas al año. ¿Cuánta energía pierde el motor de referencia (con hierro) en un año? ¿Y si se sustituye por uno de 2,2 kW bien dimensionado con un rendimiento del 86 % a plena carga (un dato supuesto)?</summary>

Al 50 %, el eje da 2 kW con un rendimiento del 87,6 %:

```python
p_eje, h = 2000.0, 6000
perdida_4kw = p_eje * (1 / 0.876 - 1)
perdida_2kw = p_eje * (1 / 0.86 - 1)
print(round(perdida_4kw), round(perdida_4kw * h / 1000), round(perdida_2kw), round(perdida_2kw * h / 1000))  # => 283 1699 326 1953
```

Sorpresa: el motor de 4 kW al 50 % pierde menos (283 W) que uno de 2,2 kW a plena carga con un 86 % (326 W), porque los motores grandes tienen mejor rendimiento y la curva del de referencia todavía es alta al 50 %. Sobredimensionar un poco no es un drama energético; lo que sí empeora es el cos φ (0,73 al 50 %) y la corriente reactiva. El drama empieza por debajo del 30 o 40 %, cuando el rendimiento se desploma (81,7 % al 25 %). Y si la bomba trabaja al 50 % porque se regula con una válvula medio cerrada, el ahorro de verdad no está en el motor sino en un variador que baje la velocidad: la potencia de una bomba centrífuga cae con el cubo de la velocidad (su par de carga crece con el cuadrado, como el del ventilador del capítulo 22).
</details>

<details class="ej" markdown="1">
<summary>2. Un proveedor te ofrece para una máquina nueva que se venderá en la UE un motor trifásico de 5,5 kW y cuatro polos con placa «IE2». Otro, un motor de 90 kW y cuatro polos «IE3» con freno integrado. ¿Se pueden usar?</summary>

El de 5,5 kW entra en el ámbito del Reglamento (inducción, trifásico, 4 polos, entre 0,75 y 1000 kW) y desde el 1 de julio de 2021 tiene que ser al menos IE3: un IE2 no se puede introducir en el mercado como motor nuevo, salvo como recambio con las condiciones de la exención (un motor idéntico para un producto anterior a julio de 2021, vendido antes de julio de 2029 y marcado como recambio). Para una máquina nueva, no.

El de 90 kW cae en la franja de 75 a 200 kW, que desde el 1 de julio de 2023 exige IE4, pero ese requisito excluye expresamente los «motores-freno», así que para él vale el general de IE3, y lo cumple. Hay un matiz más en el artículo 2: si el freno es «parte esencial de la construcción interior del motor» y no se puede retirar ni alimentar aparte durante el ensayo, el motor queda exento de los requisitos de eficiencia. En cualquiera de los dos casos, la respuesta correcta sale de la letra del Reglamento en EUR-Lex y de la documentación del fabricante, no de un resumen.
</details>

<details class="ej" markdown="1">
<summary>3. Un motor con placa «S1, 155 (F), ΔT B» trabaja en una nave a 50 °C. El operario dice que «como es clase F, aguanta». ¿Tiene razón? Haz la cuenta de la temperatura del devanado y de la vida relativa con la regla de los 10 K.</summary>

El calentamiento de clase B (80 K por resistencia) está pensado para 40 °C de ambiente. Si el motor da su potencia nominal a 50 °C, el calentamiento es más o menos el mismo (un poco mayor, porque el cobre caliente tiene más resistencia y el aire caliente refrigera peor), y la temperatura media del devanado sube 10 K:

```python
media_40, media_50 = 40 + 80, 50 + 80
print(media_40, media_50, 155 - media_50)  # => 120 130 25
print(round(2 ** (-10 / 10), 2))  # => 0.5
```

130 °C de media: todavía hay 25 K de margen hasta los 155 de la clase F, para el punto caliente. El operario tiene razón en que no se quema; pero con la regla de los 10 K, la vida térmica del aislamiento es la mitad que a 40 °C. Y si además el motor va sobrecargado un 10 %, o el ventilador está sucio, ese margen desaparece. Lo correcto es mirar en el catálogo la reducción de potencia que da el fabricante para 50 °C (los fabricantes publican tablas de potencia frente a temperatura ambiente y altitud), o elegir el motor con esa potencia reducida, y poner sondas PTC si el ambiente no está controlado.
</details>
