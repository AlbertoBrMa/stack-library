# Contrastes de hipótesis

Llega un lote nuevo de resistencias de 10 kΩ y mides veinte: la media sale 10,025 kΩ. ¿Está desplazado el lote, o es la variación normal entre resistencias? Cambias el texto de un botón de la web y la conversión pasa del 3,9 % al 4,7 %. ¿Ha funcionado el cambio, o ha sido una semana con suerte? Las dos preguntas tienen la misma forma: hay una diferencia en los datos, y quieres saber si es más grande de lo que el azar suele producir. El **contraste de hipótesis** es la herramienta para contestarla, y el **p-valor**, su número, es la cifra estadística más citada y peor interpretada de la ciencia y de la industria.

En este capítulo vas a ver el contraste como una reducción al absurdo, el p-valor calculado con la t de Student y simulado, lo que el p-valor **no** es (con una simulación que provoca la mala lectura), los errores de tipo I y II y la **potencia**, un test A/B de una web, la **prueba de permutaciones**, que no supone ninguna distribución, la prueba **χ²** de bondad de ajuste, y cómo las **comparaciones múltiples** y mirar los resultados antes de tiempo fabrican descubrimientos falsos. Al final, la pregunta de todos los despliegues: ¿ha empeorado la latencia?

## Un contraste es una reducción al absurdo

En matemáticas, una reducción al absurdo supone lo contrario de lo que quieres demostrar y llega a una contradicción. Un contraste hace lo mismo con una contradicción probabilística: supone que **no hay efecto** y calcula lo raro que sería, en ese caso, ver unos datos como los tuyos. Si es muy raro, la suposición queda en entredicho.

La suposición de «no hay efecto» es la **hipótesis nula**, H₀; la alternativa, H₁. Para el lote de resistencias, H₀: la media del lote es μ₀ = 10,000 kΩ, y H₁: no lo es. Mides veinte resistencias (sintéticas: un lote cuya media real es 10,03 kΩ, un 0,3 % alta, con una dispersión de 40 Ω):

```python
import itertools
import math
import random
from statistics import NormalDist, fmean, stdev

azar = random.Random(2026)
MU0 = 10.000                                   # kΩ, lo que promete el proveedor
lote = [azar.gauss(10.03, 0.04) for _ in range(20)]
media, s = fmean(lote), stdev(lote)
t_obs = (media - MU0) / (s / math.sqrt(len(lote)))
print(round(media, 4), round(s, 4), round(t_obs, 3))  # => 10.0249 0.0431 2.582
```

Si H₀ fuera cierta y las resistencias fueran normales e independientes, el estadístico T = (x̄ − μ₀)/(s/√n) seguiría la t de Student con n − 1 = 19 grados de libertad (capítulo 13). El **p-valor** es la probabilidad, calculada suponiendo H₀, de obtener un estadístico al menos tan extremo como el observado. «Extremo» en los dos sentidos, porque H₁ admite desviaciones hacia arriba y hacia abajo (contraste **bilateral**): p = P(|T| ≥ 2,582). Con la distribución de la t del capítulo 13, copiada aquí:

```python
def t_densidad(t, nu):
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * (1 + t * t / nu) ** (-(nu + 1) / 2)


def t_distribucion(t, nu, pasos=2000):
    if t < 0:
        return 1 - t_distribucion(-t, nu, pasos)
    h = t / pasos
    suma = t_densidad(0, nu) + t_densidad(t, nu)
    suma += sum((4 if k % 2 else 2) * t_densidad(k * h, nu) for k in range(1, pasos))
    return 0.5 + suma * h / 3


def p_valor_t(t, nu):
    return 2 * (1 - t_distribucion(abs(t), nu))


print(round(p_valor_t(t_obs, 19), 4))  # => 0.0183
```

p = 0,018: si el lote fuera de 10,000 kΩ de media, solo un 1,8 % de las muestras de veinte resistencias darían una media tan alejada. O el proveedor dice la verdad y has tenido una mala suerte del 1,8 %, o el lote está desplazado. La costumbre es fijar de antemano un **nivel de significación** α (casi siempre 0,05) y **rechazar** H₀ si p < α. Aquí se rechaza: el lote está desplazado, y el intervalo de confianza del capítulo 13 dice cuánto (de 10,005 a 10,045 kΩ).

Fíjate en la asimetría. Rechazar H₀ es una conclusión: los datos son difíciles de explicar sin un efecto. No rechazarla no es la conclusión contraria: solo dice que los datos no bastan para descartar que no haya efecto. «No significativo» no significa «no hay diferencia», igual que una absolución por falta de pruebas no demuestra la inocencia.

## El p-valor, simulado

La definición del p-valor es una frecuencia en experimentos imaginarios, así que se puede comprobar como todo en este libro: genera muchos lotes **con H₀ cierta** (media 10,000 kΩ, la misma dispersión) y cuenta cuántos dan un |T| al menos tan grande como el observado.

```python
N = 20000
extremos = 0
for _ in range(N):
    nulo = [azar.gauss(MU0, 0.04) for _ in range(20)]
    t = (fmean(nulo) - MU0) / (stdev(nulo) / math.sqrt(20))
    extremos += abs(t) >= abs(t_obs)
print(extremos / N, abs(extremos / N - 0.0183) < 3 * math.sqrt(0.0183 / N))  # => 0.01785 True
```

La simulación da 1,8 %, igual que la t (la diferencia es menor que tres errores típicos de la simulación, que es lo que comprueba el `True`). Este procedimiento (simular el mundo de H₀ y ver dónde caen tus datos) es la idea de todos los contrastes; las fórmulas son atajos para casos en que la **distribución nula** del estadístico se conoce.

![Densidad de la t de Student con 19 grados de libertad, una campana centrada en cero, con el eje horizontal de −4 a 4. Las dos colas más allá de ±2,582 están sombreadas en amarillo claro, y una línea vertical azul marca el estadístico observado, 2,582. Un rótulo indica que el área de las dos colas, el p-valor, es 0,018. Debajo de la curva, en azul claro, el histograma de 20.000 estadísticos simulados con la hipótesis nula cierta, que la sigue de cerca.](figures/14-prob-null-distribution.svg "El p-valor es el área de las colas de la distribución nula más allá del estadístico observado")

## Lo que el p-valor no es

El p-valor se calcula **suponiendo H₀**. No es la probabilidad de que H₀ sea cierta, ni la de que el resultado sea casualidad, ni 1 − p es la probabilidad de que el efecto sea real. Esas lecturas confunden P(datos | H₀) con P(H₀ | datos), la misma confusión que el capítulo 3 llamó **falacia del fiscal** con la prueba de las placas. Una simulación lo hace evidente.

Imagina un equipo que prueba muchas ideas, de las que solo un 10 % tienen efecto real (un tamaño de efecto de medio σ), con experimentos de 30 medidas por grupo. Para cada experimento basta simular el estadístico: con σ conocida, la diferencia de medias entre dos grupos de n es normal, y z = diferencia/(σ·√(2/n)) es una N(0, 1) si no hay efecto y una N(d·√(n/2), 1) si lo hay. Entre los experimentos con p < 0,05, ¿qué fracción eran ideas sin efecto?

```python
normal = NormalDist()


def p_valor_z(z):
    return 2 * (1 - normal.cdf(abs(z)))


ideas = random.Random(2027)
EFECTO, POR_GRUPO, REALES = 0.5, 30, 0.10
significativos = falsos = 0
for _ in range(N):
    real = ideas.random() < REALES
    z = ideas.gauss(EFECTO * math.sqrt(POR_GRUPO / 2) if real else 0.0, 1.0)
    if p_valor_z(z) < 0.05:
        significativos += 1
        falsos += not real
print(significativos, round(falsos / significativos, 2))  # => 1930 0.49
```

De 1930 resultados significativos, el 49 % son ideas sin ningún efecto. Cada uno de ellos tiene un p-valor por debajo de 0,05, y aun así casi la mitad son falsos. La cuenta es la de Bayes del capítulo 3: con un 90 % de ideas nulas, el 5 % de ellas da un falso positivo (4,5 % del total), y con una potencia del 49 % las reales dan un 4,9 %; los falsos son 4,5/(4,5 + 4,9) ≈ 48 %, lo que da la simulación salvo su error. El p-valor no lo puede saber, porque no sabe qué fracción de ideas son buenas ni qué potencia tiene el experimento. Por eso un resultado sorprendente con p = 0,04 en un campo donde casi nada funciona merece mucho escepticismo.

Otra forma de verlo es mirar cómo se reparten los p-valores. Si H₀ es cierta, el p-valor de un estadístico continuo es **uniforme** entre 0 y 1: un 5 % caen por debajo de 0,05, un 10 % por debajo de 0,1, etcétera (es la transformada inversa del capítulo 6 al revés: F(X) es uniforme si F es la distribución de X). Si hay efecto, se amontonan cerca de cero, tanto más cuanto mayor es la potencia.

![Dos histogramas de p-valores, uno encima de otro, con el eje horizontal de 0 a 1 en clases de 0,05 y el vertical en densidad, de 0 a 10. Arriba, 18.007 experimentos sin efecto: las barras son planas, todas alrededor de 1, la densidad de una uniforme. Abajo, 1993 experimentos con un efecto de medio σ y 30 medidas por grupo: la primera barra, de 0 a 0,05, llega a casi 10 (la mitad de los p-valores, la potencia) y las siguientes caen deprisa, con una cola larga y baja hasta 1. Una línea vertical discontinua marca 0,05 en los dos.](figures/14-prob-p-values.svg "Sin efecto, los p-valores son uniformes; con efecto, se amontonan cerca de cero")

## Errores de tipo I y II, y potencia

Un contraste puede equivocarse de dos maneras. Un **error de tipo I** es rechazar H₀ cuando es cierta: un falso positivo, cuya probabilidad es α por construcción. Un **error de tipo II** es no rechazarla cuando es falsa: un falso negativo, de probabilidad β. La **potencia**, 1 − β, es la probabilidad de detectar un efecto que existe, y depende del tamaño del efecto, del ruido, de n y de α. Para la t de una muestra, con un desplazamiento δ y una dispersión σ, lo que cuenta es el **tamaño del efecto** d = δ/σ, y la potencia es aproximadamente

1 − β ≈ Φ(d·√n − z₁₋α/₂)

(despreciando la cola del lado contrario y la diferencia entre la t y la normal). Con el lote de resistencias, d = 0,03/0,04 = 0,75: ¿qué potencia tenían veinte medidas? Simula lotes con el desplazamiento real y cuenta cuántos rechazan H₀. Para no integrar la t en cada uno, compara |T| con el cuantil crítico, que se calcula una vez:

```python
def t_cuantil(p, nu):
    a, b = 0.0, 100.0
    for _ in range(60):
        m = (a + b) / 2
        a, b = (m, b) if t_distribucion(m, nu) < p else (a, m)
    return (a + b) / 2


def potencia_simulada(desplazamiento, sigma, tam, repeticiones, azar):
    critico = t_cuantil(0.975, tam - 1)
    rechazos = 0
    for _ in range(repeticiones):
        xs = [azar.gauss(MU0 + desplazamiento, sigma) for _ in range(tam)]
        rechazos += abs((fmean(xs) - MU0) / (stdev(xs) / math.sqrt(tam))) > critico
    return rechazos / repeticiones


z975 = normal.inv_cdf(0.975)
for tam in (10, 20, 40):
    aprox = normal.cdf(0.75 * math.sqrt(tam) - z975)
    print(tam, potencia_simulada(0.03, 0.04, tam, 5000, azar), round(aprox, 3))
```

```text
10 0.5706 0.66
20 0.8974 0.918
40 0.9958 0.997
```

Con veinte resistencias, la potencia era del 90 %: este experimento tenía muchas papeletas de detectar el desplazamiento. Con diez, más de cuatro veces de cada diez habrías concluido «no significativo» con el lote desplazado. La aproximación normal es algo optimista con muestras pequeñas (no cuenta la incertidumbre de s), y vale para planificar. Despejando n de la fórmula, para una potencia 1 − β:

n ≈ ((z₁₋α/₂ + z₁₋β)/d)²

Con α = 0,05 y una potencia del 80 %, z₁₋α/₂ + z₁₋β = 1,96 + 0,84 = 2,80, y n ≈ 7,84/d². Para d = 0,75, unos 14 (redondeando hacia arriba y sumando uno o dos por la t); para un efecto pequeño, d = 0,2, 196. Un experimento sin cálculo de potencia previo suele ser un experimento demasiado pequeño, y uno demasiado pequeño que sale significativo exagera el efecto, como vas a ver en el test A/B.

![Potencia del contraste t bilateral con α = 0,05 frente al tamaño del efecto d, de 0 a 1,5 en horizontal; el eje vertical va de 0 a 1. Tres curvas en forma de S, de la aproximación normal, que empiezan en 0,05 con d = 0: la de n = 10, en amarillo, la más tendida, llega al 80 % hacia d = 0,89; la de n = 20, en azul, hacia d = 0,63; la de n = 40, en tinta, hacia d = 0,44. Sobre cada curva, puntos de una simulación de 2000 lotes por punto en d = 0,25, 0,5, 0,75, 1 y 1,25: con n = 40 caen sobre la curva; con n = 10 se quedan claramente por debajo (0,57 frente a 0,66 en d = 0,75), porque la aproximación no cuenta la incertidumbre de s. Una línea horizontal discontinua marca 0,8.](figures/14-prob-power.svg "Potencia de la t de una muestra: con diez medidas, un efecto de 0,75σ se detecta la mitad de las veces")

## Un test A/B

Una web muestra a la mitad de sus visitantes la versión A de una página y a la otra mitad la versión B, al azar, y cuenta cuántos compran. Con 5000 visitas por versión (sintéticas: la conversión real es del 4,0 % en A y del 4,6 % en B, un 15 % relativo de mejora):

```python
ab = random.Random(2028)
VISITAS = 5000
compras_a = sum(ab.random() < 0.040 for _ in range(VISITAS))
compras_b = sum(ab.random() < 0.046 for _ in range(VISITAS))
pa, pb = compras_a / VISITAS, compras_b / VISITAS
conjunta = (compras_a + compras_b) / (2 * VISITAS)
z_ab = (pb - pa) / math.sqrt(conjunta * (1 - conjunta) * 2 / VISITAS)
print(compras_a, compras_b, round(z_ab, 2), round(p_valor_z(z_ab), 4))  # => 196 233 1.83 0.0679
```

El contraste de dos proporciones usa que, con H₀ (las dos conversiones son iguales), la diferencia p̂_B − p̂_A es aproximadamente normal con media cero y varianza p·(1 − p)·(1/n_A + 1/n_B), con p estimado juntando los dos grupos. La diferencia observada es de 0,74 puntos (3,92 % frente a 4,66 %), sale z = 1,83 y p = 0,068: no significativo, aunque aquí sabes que B es mejor de verdad.

El experimento era demasiado pequeño. Con 5000 visitas por versión, la potencia para detectar 0,6 puntos es baja, y eso tiene una consecuencia menos conocida: cuando un experimento así **sí** sale significativo, es porque el azar ha empujado a favor de B, y la diferencia observada exagera la real. Si repites el test muchas veces y te quedas con los significativos:

```python
def test_ab(azar, p_a, p_b, visitas):
    ca = azar.binomialvariate(visitas, p_a)
    cb = azar.binomialvariate(visitas, p_b)
    p = (ca + cb) / (2 * visitas)
    z = (cb - ca) / visitas / math.sqrt(p * (1 - p) * 2 / visitas)
    return (cb - ca) / visitas, p_valor_z(z)


resultados = [test_ab(ab, 0.040, 0.046, VISITAS) for _ in range(N)]
ganadores = [dif for dif, p in resultados if p < 0.05]
print(round(len(ganadores) / N, 3), round(100 * fmean(ganadores), 2))  # => 0.31 1.06
```

(`binomialvariate`, de Python 3.12 en adelante, saca directamente el número de éxitos de una binomial, capítulo 4: es lo mismo que sumar 5000 comparaciones, pero más rápido.) La potencia es del 31 %, y entre los tests que salen significativos la diferencia media es de 1,06 puntos, un 77 % más que la verdadera. Es la **maldición del ganador**: un experimento con poca potencia, filtrado por la significación, sobrestima el efecto, y la mejora «se desinfla» cuando se pone en producción. El remedio es el de la sección anterior: calcular el tamaño de la muestra para una potencia alta antes de empezar. Para detectar 0,6 puntos sobre un 4 % con un 80 % de potencia hacen falta unas 18.000 visitas por versión:

```python
p_media = 0.043
n_ab = (z975 + normal.inv_cdf(0.80)) ** 2 * 2 * p_media * (1 - p_media) / 0.006**2
print(math.ceil(n_ab))  # => 17944
```

## La prueba de permutaciones

La t supone datos normales; el contraste de proporciones, muestras grandes. La **prueba de permutaciones** no supone ninguna distribución, solo que, con H₀, las etiquetas de los grupos son intercambiables. Dos proveedores de condensadores, ocho unidades de cada uno, y la resistencia serie equivalente (ESR) medida en mΩ:

```python
esr_a = [41.1, 37.5, 47.9, 39.0, 49.8, 41.7, 37.1, 41.4]
esr_b = [45.8, 57.0, 39.0, 46.2, 49.5, 44.2, 45.1, 48.0]
dif_obs = fmean(esr_b) - fmean(esr_a)
print(round(dif_obs, 4))  # => 4.9125
```

Si los dos proveedores fueran iguales (H₀), la etiqueta «A» o «B» de cada medida sería arbitraria, y cualquier reparto de las dieciséis medidas en dos grupos de ocho sería igual de probable que el que ha salido. Hay C(16, 8) = 12.870 repartos; para cada uno se calcula la diferencia de medias, y el p-valor es la fracción de repartos con una diferencia al menos tan grande como la observada (en valor absoluto). Con tan pocos se pueden recorrer todos, y el resultado es **exacto**:

```python
todas = esr_a + esr_b
total = sum(todas)
al_menos = repartos = 0
for grupo_b in itertools.combinations(range(16), 8):
    suma_b = sum(todas[i] for i in grupo_b)
    dif = suma_b / 8 - (total - suma_b) / 8
    repartos += 1
    al_menos += abs(dif) >= abs(dif_obs) - 1e-9
print(repartos, al_menos, round(al_menos / repartos, 4))  # => 12870 804 0.0625
```

(El −1e-9 evita que el redondeo deje fuera el propio reparto observado, cuya diferencia, sumada en otro orden, puede salir distinta en el último bit.) p = 0,0625. Con la t de dos muestras, que supone normalidad y la misma varianza en los dos grupos, el resultado es parecido:

```python
var_conjunta = ((8 - 1) * stdev(esr_a) ** 2 + (8 - 1) * stdev(esr_b) ** 2) / (16 - 2)
t_dos = dif_obs / math.sqrt(var_conjunta * (1 / 8 + 1 / 8))
print(round(t_dos, 3), round(p_valor_t(t_dos, 14), 4))  # => 2.009 0.0642
```

¿Es diferente el proveedor B? Con α = 0,05, no se rechaza H₀, y sería un error leer eso como «son iguales»: la diferencia observada, casi 5 mΩ, es grande, y con ocho unidades la prueba tiene poca potencia. Tampoco tiene sentido tratar 0,05 como un acantilado, en el que 0,049 es un descubrimiento y 0,063 nada. Lo honesto es dar la diferencia con su intervalo y decir que hacen falta más unidades. Cuando no se pueden recorrer todos los repartos (con 50 y 50 hay 10²⁹), se sacan unos miles al azar barajando las etiquetas: es lo que hace la sección «Con el ordenador».

## Bondad de ajuste: la χ²

A veces la pregunta no es por un parámetro, sino por la forma entera de la distribución. Un balanceador reparte peticiones entre seis servidores y debería hacerlo a partes iguales. La prueba de **χ² de Pearson** compara los recuentos observados O_k con los esperados E_k según H₀:

χ² = Σ (O_k − E_k)²/E_k

Si H₀ es cierta y los esperados no son pequeños (la regla habitual: al menos 5 en cada casilla), este estadístico sigue aproximadamente una distribución χ² con k − 1 grados de libertad (uno menos que casillas, porque los recuentos suman el total), y uno menos por cada parámetro estimado con los mismos datos. La probabilidad de la cola de una χ² se calcula con la **función gamma incompleta**, que tiene una serie sencilla; *Fiabilidad y reparación* usó, en su capítulo 2, el caso particular de grados de libertad pares:

```python
def chi2_cola(x, gl):
    """P(χ² ≥ x) con gl grados de libertad, por la serie de la gamma incompleta inferior."""
    s, mitad = gl / 2, x / 2
    termino = suma = 1 / s
    k = 1
    while termino > 1e-16 * suma:
        termino *= mitad / (s + k)
        suma += termino
        k += 1
    return 1 - suma * math.exp(-mitad + s * math.log(mitad) - math.lgamma(s))


def chi2_estadistico(observados, esperados):
    return sum((o - e) ** 2 / e for o, e in zip(observados, esperados))


print(round(chi2_cola(11.0705, 5), 4), round(chi2_cola(3.8415, 1), 4))  # => 0.05 0.05
```

Los dos valores de comprobación son los críticos del 5 % de cualquier tabla. Ahora, seis mil peticiones con un balanceador bueno y con uno que, por un fallo en la función de reparto, manda un 25 % más al último servidor:

```python
balanceo = random.Random(2029)


def repartir(pesos, peticiones):
    recuento = [0] * len(pesos)
    for servidor in balanceo.choices(range(len(pesos)), weights=pesos, k=peticiones):
        recuento[servidor] += 1
    return recuento


for pesos in ([1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, 1.25]):
    obs = repartir(pesos, 6000)
    x2 = chi2_estadistico(obs, [1000] * 6)
    print(obs, round(x2, 2), round(chi2_cola(x2, 5), 4))
```

```text
[988, 1017, 965, 1030, 990, 1010] 2.76 0.7372
[931, 925, 1007, 956, 977, 1204] 54.52 0.0
```

El balanceador bueno da un χ² de 2,8, que con cinco grados de libertad es de lo más normal (p = 0,74); el defectuoso, 54,5, con un p-valor por debajo de una cienmilésima. La prueba sirve igual con una distribución teórica. ¿Siguen las llegadas al servidor de referencia (capítulo 20) una Poisson? Cuenta las llegadas en 600 intervalos de 100 ms (con 80 peticiones por segundo, la media es 8 por intervalo), agrupa las colas para que ningún esperado baje de 5 y compara con la Poisson de la media estimada (un grado de libertad menos):

```python
def llegadas(tasa, azar):
    k, t = 0, azar.expovariate(tasa)
    while t < 1.0:
        k, t = k + 1, t + azar.expovariate(tasa)
    return k


def prueba_poisson(recuentos, bajo=3, alto=13):
    tam, lam = len(recuentos), fmean(recuentos)
    pmf = [math.exp(-lam) * lam**k / math.factorial(k) for k in range(alto)]
    esperados = [tam * sum(pmf[:bajo + 1])] + [tam * pmf[k] for k in range(bajo + 1, alto)]
    esperados.append(tam - sum(esperados))
    obs = [sum(r <= bajo for r in recuentos)] + [recuentos.count(k) for k in range(bajo + 1, alto)]
    obs.append(sum(r >= alto for r in recuentos))
    x2 = chi2_estadistico(obs, esperados)
    return round(lam, 2), round(x2, 1), round(chi2_cola(x2, len(obs) - 2), 4)


poisson = [llegadas(8.0, balanceo) for _ in range(600)]
rafagas = [llegadas(4.0 if (k // 100) % 2 else 12.0, balanceo) for k in range(600)]
print(prueba_poisson(poisson), prueba_poisson(rafagas))  # => (8.12, 7.1, 0.6276) (7.87, 671.1, 0.0)
```

Las llegadas de Poisson pasan la prueba (p = 0,63). Las otras tienen la misma media teórica, 8, pero llegan en tramos de diez segundos alternando entre 4 y 12 por intervalo, como un tráfico con ráfagas: el χ² es de 671 y la Poisson queda descartada sin discusión. El capítulo 22 explica por qué esa diferencia importa tanto: una cola dimensionada para llegadas de Poisson se desborda con ráfagas de la misma media.

## Muchas comparaciones y p-hacking

Un test con α = 0,05 da un falso positivo una vez de cada veinte cuando no hay efecto. Si haces veinte tests, lo raro es **no** tener ninguno. Un test A/A (las dos versiones son la misma página) con veinte métricas independientes (conversión, tiempo en la página, clics en cada botón…):

```python
aa = random.Random(2030)
METRICAS = 20
alguna = alguna_bonferroni = 0
for _ in range(N):
    ps = [p_valor_z(aa.gauss(0.0, 1.0)) for _ in range(METRICAS)]
    alguna += min(ps) < 0.05
    alguna_bonferroni += min(ps) < 0.05 / METRICAS
print(alguna / N, round(1 - 0.95**METRICAS, 3), alguna_bonferroni / N)  # => 0.63615 0.642 0.0476
```

En el 64 % de los tests A/A, alguna métrica sale «significativa»: 1 − 0,95²⁰ = 0,642. Quien busca en los datos hasta encontrar algo significativo y lo presenta como si hubiera sido la única pregunta está haciendo **p-hacking**, a veces sin saberlo. La corrección más simple es la de **Bonferroni**: con m comparaciones, exigir p < α/m a cada una, lo que devuelve la probabilidad de algún falso positivo al 5 % (4,8 % en la simulación). Es conservadora (pierde potencia); la de **Holm**, que ordena los p-valores y compara el i-ésimo más pequeño con α/(m − i + 1), controla lo mismo con algo más de potencia.

Hay una forma de p-hacking más sutil y muy común en los tests A/B: **mirar antes de tiempo**. El equipo consulta el panel cada día y para el test en cuanto p < 0,05. Cada consulta es otra oportunidad de un falso positivo. Un test A/A con conversión del 5 %, mirado tras cada tanda de 250 visitas por versión, hasta 20 tandas:

```python
def tasa_falsos(miradas, tanda, experimentos, azar, p=0.05):
    detenidos = al_final = 0
    for _ in range(experimentos):
        ca = cb = 0
        para = False
        for k in range(1, miradas + 1):
            ca += azar.binomialvariate(tanda, p)
            cb += azar.binomialvariate(tanda, p)
            visitas = k * tanda
            conj = (ca + cb) / (2 * visitas)
            z = (cb - ca) / visitas / math.sqrt(conj * (1 - conj) * 2 / visitas)
            para = para or p_valor_z(z) < 0.05
        detenidos += para
        al_final += p_valor_z(z) < 0.05
    return al_final / experimentos, detenidos / experimentos


print(tasa_falsos(20, 250, 2000, aa))  # => (0.055, 0.2555)
```

Mirando solo al final, la tasa de falsos positivos es del 5,5 %, el 5 % que debe salvo el error de la simulación (±0,5 %). Mirando veinte veces y parando en la primera que sale significativa, del **26 %**: uno de cada cuatro tests A/A «encuentra» un ganador. Las soluciones son fijar el tamaño de antemano y no mirar, o usar métodos diseñados para mirar (los contrastes secuenciales, que reparten α entre las miradas, como hace Bonferroni entre métricas).

![Proporción de tests A/A que dan un falso positivo frente al número de veces que se mira el resultado, de 1 a 20, parando en la primera mirada con p menor que 0,05. El eje vertical va de 0 a 0,3. Los puntos azules, de 2000 tests simulados, suben desde 0,048 con una mirada hasta 0,256 con veinte, cada vez más despacio. Una línea horizontal discontinua marca 0,05, la tasa que promete el contraste si se mira una sola vez.](figures/14-prob-peeking.svg "Mirar el test A/B antes de tiempo: con veinte miradas, uno de cada cuatro tests sin efecto encuentra un ganador")

## Tamaño del efecto

El p-valor mezcla dos cosas: lo grande que es el efecto y lo grande que es la muestra. Con datos suficientes, cualquier diferencia, por irrelevante que sea, sale significativa. Un fabricante mide cien mil resistencias de un lote y obtiene una media de 10,002 kΩ, con s = 40 Ω:

```python
n_grande, media_g, s_g = 100_000, 10.002, 0.040
z_g = (media_g - MU0) / (s_g / math.sqrt(n_grande))
semi = z975 * s_g / math.sqrt(n_grande)
print(round(z_g, 2), p_valor_z(z_g) < 1e-50, round(media_g - semi, 4), round(media_g + semi, 4))  # => 15.81 True 10.0018 10.0022
```

z = 15,8 y un p-valor por debajo de 10⁻⁵⁰: «el lote está muy significativamente desplazado». Pero el desplazamiento es de 2 Ω en 10 kΩ, un 0,02 %, diez veces menos que la tolerancia del 1 % de las propias resistencias. Estadísticamente significativo no es lo mismo que **importante**. Lo que hay que mirar es el **tamaño del efecto**: la diferencia en sus unidades (2 Ω, con su intervalo de 1,8 a 2,2 Ω) o relativa a la dispersión (la d de Cohen, δ/σ = 0,05, un efecto minúsculo; la convención habitual llama pequeño a 0,2, mediano a 0,5 y grande a 0,8, pero el umbral que importa lo pone el problema, no la convención). La práctica recomendable es dar siempre la diferencia con su intervalo de confianza, que contiene la misma información que el p-valor (el intervalo del 95 % excluye el cero si y solo si p < 0,05) y además dice cuánto.

## Con el ordenador: ¿ha empeorado la latencia?

Tras un despliegue, comparas 1000 latencias de antes con 1000 de después (sintéticas: lognormales con mediana de 20 ms antes y 23 ms después, un 15 % más lento, y la cola larga de siempre). La media es mala medida de una latencia con cola larga (unas pocas peticiones muy lentas la mueven mucho), así que comparas las **medianas**. No hay una fórmula sencilla para la distribución de la diferencia de medianas, pero la prueba de permutaciones no la necesita: con H₀ (el despliegue no ha cambiado nada), las 2000 latencias son intercambiables. Como no se pueden recorrer los C(2000, 1000) repartos, se barajan las etiquetas 2000 veces al azar:

```python
def mediana(xs):
    s = sorted(xs)
    k = len(s) // 2
    return s[k] if len(s) % 2 else (s[k - 1] + s[k]) / 2


latencias = random.Random(2033)
TAM = 1000
antes = [latencias.lognormvariate(math.log(20.0), 0.8) for _ in range(TAM)]
despues = [latencias.lognormvariate(math.log(23.0), 0.8) for _ in range(TAM)]
dif_med = mediana(despues) - mediana(antes)
juntas = antes + despues
al_menos = 0
PERMUTACIONES = 2000
for _ in range(PERMUTACIONES):
    latencias.shuffle(juntas)
    al_menos += abs(mediana(juntas[TAM:]) - mediana(juntas[:TAM])) >= abs(dif_med)
p_perm = (al_menos + 1) / (PERMUTACIONES + 1)
print(round(mediana(antes), 2), round(mediana(despues), 2), al_menos, round(p_perm, 4))  # => 19.79 23.25 0 0.0005
```

La mediana pasa de 19,8 a 23,3 ms, y ninguno de los 2000 repartos al azar da una diferencia tan grande: p < 0,0005, y el despliegue ha empeorado la latencia. (El +1 en el numerador y el denominador cuenta el reparto observado, que también es uno de los posibles; así el p-valor estimado nunca es cero, y con 2000 permutaciones no puede bajar de 1/2001.) Compara con lo que diría una t de las medias:

```python
var_c = (stdev(antes) ** 2 + stdev(despues) ** 2) / 2
t_med = (fmean(despues) - fmean(antes)) / math.sqrt(var_c * 2 / TAM)
print(round(fmean(antes), 2), round(fmean(despues), 2), p_valor_t(t_med, 2 * TAM - 2) < 0.0005)  # => 27.54 32.79 True
```

En este caso los dos contrastes coinciden; con una cola más pesada o un par de peticiones de varios segundos (un *timeout* en uno de los grupos), la media y su t se irían con ellas, y la mediana con su permutación no. Lo que queda por hacer es lo de la sección anterior: el tamaño del efecto. Un 17 % más de mediana es motivo para revertir el despliegue; un 1 % con un p-valor diminuto en un millón de peticiones probablemente no.

## Resumen

- Un **contraste** supone H₀ (no hay efecto) y calcula lo raro que serían los datos en ese caso. El **p-valor** es P(estadístico al menos tan extremo | H₀); se rechaza H₀ si p < α. No rechazar no demuestra H₀.
- El p-valor se puede **simular**: generar datos con H₀ y contar. Las fórmulas (t, z, χ²) son atajos cuando la distribución nula se conoce.
- El p-valor **no** es P(H₀ | datos): con un 10 % de ideas buenas y una potencia del 49 %, casi la mitad de los resultados significativos son falsos. Con H₀ cierta, los p-valores son uniformes.
- **Tipo I** (falso positivo, α) y **tipo II** (falso negativo, β); **potencia** 1 − β ≈ Φ(d·√n − 1,96). Para un 80 %, n ≈ 7,84/d². Un test A/B con poca potencia suele salir no significativo aunque haya efecto, y cuando sale significativo **exagera** el efecto (la maldición del ganador: 1,06 puntos de media frente a 0,6 reales).
- La **prueba de permutaciones** solo supone que las etiquetas son intercambiables con H₀; exacta si se recorren todos los repartos, aproximada barajando al azar.
- **χ² de Pearson** para la bondad de ajuste: k − 1 grados de libertad, menos uno por parámetro estimado; esperados de al menos 5.
- Veinte comparaciones dan algún falso positivo el 64 % de las veces; **Bonferroni** (α/m) o Holm lo corrigen. Mirar un test A/B veinte veces y parar al primer p < 0,05 sube los falsos positivos al 26 %.
- Significativo no es importante: da el **tamaño del efecto** con su intervalo.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un informe dice: «p = 0,03, así que hay un 97 % de probabilidad de que el nuevo firmware reduzca el consumo». Explica qué está mal y qué haría falta para dar una probabilidad así.</summary>

p = 0,03 significa que, si el firmware no cambiara el consumo, solo un 3 % de los experimentos como este darían una diferencia tan grande o mayor. Es P(datos tan extremos | H₀), no P(H₀ | datos), y desde luego 1 − p no es P(H₁ | datos). Para pasar de una a otra hace falta el teorema de Bayes, y para usarlo hacen falta dos cosas que el contraste no tiene: la probabilidad previa de que un cambio de firmware así reduzca el consumo, y la distribución de los datos si lo reduce (cuánto lo reduce), que determina la potencia. La simulación de «Lo que el p-valor no es» muestra que, con un 10 % de ideas buenas y potencia del 49 %, un resultado significativo es falso casi la mitad de las veces. La estadística bayesiana del capítulo 16 da exactamente la probabilidad que el informe quería dar, a cambio de declarar la distribución previa. Lo correcto con lo que hay es: «la reducción observada es de X mA, con un intervalo del 95 % de [a, b] mA; p = 0,03».
</details>

<details class="ej" markdown="1">
<summary>2. Con veinte métricas de un test A/A, aplica la corrección de Holm y comprueba por simulación que la probabilidad de algún falso positivo queda por debajo del 5 %. ¿Qué ventaja tiene sobre Bonferroni?</summary>

Holm ordena los p-valores de menor a mayor, p₍₁₎ ≤ … ≤ p₍ₘ₎, y los compara uno tras otro con α/m, α/(m − 1), …, α/1, parando en el primero que no pasa: se rechazan todos los anteriores. Con H₀ cierta en todas las métricas, el primer rechazo exige p₍₁₎ < α/m, lo mismo que Bonferroni, así que la probabilidad de algún falso positivo es la misma:

```python
def holm(ps, alfa=0.05):
    rechazadas = 0
    for i, p in enumerate(sorted(ps)):
        if p >= alfa / (len(ps) - i):
            break
        rechazadas += 1
    return rechazadas


falsos_holm = sum(holm([p_valor_z(aa.gauss(0.0, 1.0)) for _ in range(METRICAS)]) > 0 for _ in range(N))
print(falsos_holm / N < 0.05 + 3 * math.sqrt(0.05 * 0.95 / N))  # => True
```

La ventaja aparece cuando algunas métricas tienen efecto de verdad: una vez rechazada la primera, la segunda se compara con α/(m − 1), que es más permisivo que α/m, y así sucesivamente. Holm rechaza siempre al menos lo mismo que Bonferroni, con la misma garantía sobre los falsos positivos, así que no hay razón para usar Bonferroni salvo la sencillez de explicarlo.
</details>

<details class="ej" markdown="1">
<summary>3. Un lote de 200 placas de la línea, en la que el 2 % salen defectuosas, tiene 8 defectuosas. El jefe de producción pregunta si la línea ha empeorado. Plantea el contraste con la binomial exacta (unilateral: solo importa si ha empeorado) y calcula el p-valor. ¿Qué cambiaría si en vez de un lote hubieras mirado los últimos 30 lotes y elegido el peor?</summary>

H₀: la tasa sigue siendo del 2 %; H₁: es mayor. Con H₀, el número de defectuosas en 200 es binomial(200; 0,02), de media 4. El p-valor unilateral es P(X ≥ 8):

```python
p_lote = sum(math.comb(200, k) * 0.02**k * 0.98 ** (200 - k) for k in range(8, 201))
peor_de_30 = 1 - (1 - p_lote) ** 30
print(round(p_lote, 4), round(peor_de_30, 2))  # => 0.0493 0.78
```

p = 0,049: justo por debajo del 5 %, una señal débil de que algo ha cambiado. Pero si ese lote es el peor de los últimos treinta, la pregunta correcta es otra: ¿qué probabilidad hay de que **el peor** de treinta lotes tenga 8 o más defectuosas con la línea igual que siempre? Es 1 − (1 − 0,049)³⁰ = 0,78: lo normal es que alguno lo tenga. Elegir el dato después de verlo es la misma trampa de las comparaciones múltiples. Para vigilar una línea de forma continua, la herramienta son las cartas de control (con límites que tienen en cuenta que se mira cada lote) o, mejor, un contraste sobre todos los lotes recientes juntos.
</details>
