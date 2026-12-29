# La ley de Gauss

En el capítulo 5 calculaste campos sumando trocitos: un hilo, un anillo, un disco. Funciona siempre, pero obliga a hacer una suma por cada punto donde quieras el campo, y no dice nada general. La **ley de Gauss** es la otra cara de la ley de Coulomb: en lugar de preguntar qué campo crea cada carga, pregunta cuánto campo **atraviesa** una superficie cerrada, y responde con una frase de una línea: el flujo que sale es la carga que hay dentro dividida por ε0. Con ella, los campos de las geometrías simétricas salen en dos renglones, y sobre todo se entiende por qué un conductor se comporta como se comporta.

Al terminar el capítulo sabrás qué es el **flujo** de un campo, enunciarás la ley de Gauss en forma integral y en forma diferencial (∇·**E** = ρ/ε0), la comprobarás con números sobre un cubo, y la usarás para entender los conductores en equilibrio: por qué la carga se va a la superficie, por qué el campo es perpendicular a ella, por qué se acumula en las puntas (el **efecto punta**) y por qué una caja metálica protege lo que tiene dentro (la **jaula de Faraday**), con sus límites.

## El flujo de un campo

Imagina el campo eléctrico como un viento y una superficie como una red. El **flujo** mide cuánto «viento» atraviesa la red: depende de lo fuerte que sople, del tamaño de la red y de cómo esté orientada. Si la red está perpendicular al viento, lo atraviesa todo; si está de canto, nada.

Para una superficie plana de área A en un campo uniforme, se describe la orientación con el **vector de área** **A**: perpendicular a la superficie y de módulo A. El flujo es el producto escalar (capítulo 2):

```text
Φ = E · A = E · A · cos θ
```

con θ el ángulo entre el campo y la perpendicular. En una superficie curva, o con un campo que cambia de un punto a otro, se parte la superficie en trocitos casi planos, cada uno con su vector **dA**, y se suman los flujos: es la **integral de superficie** Φ = ∫ **E**·d**A** del capítulo 2. Las unidades son V·m.

En una superficie **cerrada** (una esfera, un cubo, una patata), se elige siempre la perpendicular que apunta **hacia fuera**. Así, el flujo es positivo si sale más campo del que entra y negativo si entra más del que sale. La integral sobre una superficie cerrada se escribe con un círculo en el signo: ∮ **E**·d**A**.

```python
import math

EPS0 = 8.8541878188e-12      # F/m, CODATA 2022
K = 1 / (4 * math.pi * EPS0)

def flujo_plano(e, area, theta_grados):
    return e * area * math.cos(math.radians(theta_grados))

print([round(flujo_plano(1000, 0.01, t), 3) for t in (0, 60, 90)])  # => [10.0, 5.0, 0.0]
```

## La ley de Gauss

Toma una carga puntual q y rodéala con una esfera de radio r centrada en ella. En toda la esfera el campo vale kq/r², es perpendicular a la superficie y apunta hacia fuera, así que el flujo es el campo por el área:

```text
Φ = k·q/r² · 4π·r² = q / ε0
```

El radio se ha ido: el flujo es el mismo para una esfera de 1 mm que para una de 1 km. Es el 1/r² del campo compensando exactamente el r² del área, y es la razón del 4π de la ley de Coulomb (capítulo 5): con él, la constante que queda es solo ε0.

Lo sorprendente es que la forma de la superficie tampoco importa. Si la deformas, cada trocito de superficie está más cerca o más lejos y más o menos inclinado, pero el flujo que lo cruza depende solo del **ángulo sólido** con que se ve ese trocito desde la carga, y el ángulo sólido total de una superficie cerrada que rodea un punto es siempre 4π. Y si la carga está **fuera** de la superficie, cada línea de campo que entra por un lado sale por otro: el flujo neto es cero. Por superposición, con muchas cargas:

```text
∮ E · dA = Q_dentro / ε0
```

Es la **ley de Gauss**: el flujo del campo eléctrico que sale de una superficie cerrada cualquiera es la carga total encerrada dividida por ε0. Las cargas de fuera pueden cambiar el campo en cada punto de la superficie, pero no el flujo total.

![Corte de una superficie cerrada irregular, como una patata, dibujada en azul. Dentro hay una carga positiva q1, de la que salen líneas de campo negras que atraviesan la superficie hacia fuera, una sola vez cada una. Fuera, a la derecha, hay otra carga positiva q2, cuatro veces mayor, con líneas amarillas: las que pasan por la parte derecha de la superficie la cruzan dos veces, entrando por un punto y saliendo por otro muy cercano, y esos puntos de cruce están marcados con circulitos. Un rótulo indica que el flujo que sale de la superficie vale q1/ε0 y que cada línea de q2 que entra vuelve a salir.](figures/06-gauss-surface.svg "El flujo que sale de una superficie cerrada solo depende de la carga que encierra")

### Ley o consecuencia

Dicho así, parece que Gauss es solo Coulomb escrito de otra manera, y en electrostática lo es: de la ley de Coulomb y la superposición sale la de Gauss, y al revés, de la ley de Gauss más la simetría de una carga puntual sale la de Coulomb. Pero no son igual de generales. La ley de Coulomb vale para cargas **quietas**: si una carga se mueve, su campo ya no es kq/r² (cambia con un retardo, capítulo 26). La ley de Gauss sigue valiendo **siempre**, con cargas en movimiento y campos que cambian: es una de las cuatro ecuaciones de Maxwell (capítulo 18). Por eso es la que se toma como ley fundamental, y Coulomb como su caso particular.

## Usar la simetría

La ley de Gauss da el **flujo**, que es un número, no el campo, que es un vector en cada punto. Para despejar el campo hace falta que la simetría te diga de antemano su dirección y que su módulo es el mismo en toda una superficie: entonces el flujo es E por el área, y E sale de una división. Las tres simetrías que lo permiten son la esférica, la cilíndrica y la plana.

**Esfera con carga uniforme.** Una esfera de radio R con carga Q repartida por su volumen (densidad ρ = Q/(4πR³/3)). Por simetría, el campo es radial y depende solo de r. Fuera, una esfera gaussiana de radio r encierra toda la carga: E = kQ/r², como si toda la carga estuviera en el centro. Dentro, una esfera de radio r < R encierra solo la fracción (r/R)³:

```text
E·4πr² = Q·(r/R)³/ε0      →      E = k·Q·r / R³
```

El campo crece en línea recta desde cero en el centro hasta kQ/R² en la superficie, y a partir de ahí cae como 1/r². Compruébalo sin Gauss, por la fuerza bruta del capítulo 5: partiendo la esfera en cubitos y sumando el campo de cada uno.

```python
def esfera_fuerza_bruta(Q, R, x, n):
    """Componente x del campo en (x, 0, 0) de una esfera de carga uniforme, con n³ cubitos."""
    h = 2 * R / n
    centros = [-R + (i + 0.5) * h for i in range(n)]
    dentro = [(a, b, c) for a in centros for b in centros for c in centros
              if a * a + b * b + c * c < R * R]
    dq = Q / len(dentro)                     # la carga, repartida entre los cubitos de dentro
    return sum(K * dq * (x - a) / ((x - a) ** 2 + b * b + c * c) ** 1.5 for a, b, c in dentro)

def esfera_gauss(Q, R, r):
    return K * Q * r / R**3 if r < R else K * Q / r**2

Q, R = 1e-9, 0.05
for r in (0.025, 0.1):
    cociente = esfera_fuerza_bruta(Q, R, r, 40) / esfera_gauss(Q, R, r)
    print(r, round(esfera_gauss(Q, R, r), 1), abs(cociente - 1) < 0.01)
```

```text
0.025 1797.5 True
0.1 898.8 True
```

Con 40 cubitos por lado (33 552 caen dentro de la esfera), la suma coincide con Gauss a mejor que el 1 %, dentro y fuera. Dentro es más delicada: el punto está rodeado de cubitos y los más cercanos pesan mucho, así que el resultado depende de cómo caiga la rejilla. Con 31 cubitos por lado, el centro de uno queda a 0,8 mm del punto y la suma se equivoca en un 45 %; es el mismo problema de la carga junto a una cara de la sección «Con el ordenador». Gauss lo hace en una línea y sin error; la suma, con 67 000 evaluaciones del campo. Esa es la utilidad de la ley cuando hay simetría.

**Hilo infinito.** Una superficie gaussiana cilíndrica de radio ρ y longitud ℓ alrededor del hilo: por las tapas no sale flujo (el campo es radial, paralelo a ellas) y por el lateral sale E·2πρℓ. Encierra λℓ, así que E = λ/(2πε0ρ), la fórmula que en el capítulo 5 costó una suma y un paso al límite.

**Plano infinito.** Una «caja de pastillas» (un cilindro bajito) que atraviesa el plano: el flujo sale por las dos tapas, 2EA, y encierra σA. E = σ/(2ε0), otra vez sin integrar.

Y con eso se acaban los casos fáciles. El dipolo, el disco finito o el anillo no tienen ninguna superficie en la que el campo sea constante y perpendicular, y la ley de Gauss, aunque se sigue cumpliendo, no da el campo. Para ellos queda la suma del capítulo 5 o el método del capítulo 9.

## La forma diferencial: ∇·E = ρ/ε0

La ley de Gauss habla de superficies enteras. Se puede encoger la superficie hasta una cajita alrededor de un punto: el flujo que sale de la cajita es la carga que encierra, ρ·dV, dividida por ε0. El flujo que sale por unidad de volumen de una cajita muy pequeña es lo que el capítulo 3 llamó **divergencia**, y la ley queda, punto a punto:

```text
∇ · E = ρ / ε0
```

Dice que las líneas de campo **solo nacen o mueren donde hay carga**: en un punto sin carga, todo lo que entra en la cajita sale. Las dos formas son la misma ley; las une el teorema de la divergencia del capítulo 3, que dice que el flujo por una superficie cerrada es la suma de la divergencia en todo su interior.

Con diferencias finitas (capítulo 3) se puede medir la divergencia del campo de la esfera cargada: dentro tiene que dar ρ/ε0 y fuera, cero.

```python
def divergencia(campo, p, h=1e-6):
    """Divergencia numérica de un campo 3D en p, con diferencias centradas."""
    total = 0.0
    for eje in range(3):
        mas, menos = list(p), list(p)
        mas[eje] += h
        menos[eje] -= h
        total += (campo(mas)[eje] - campo(menos)[eje]) / (2 * h)
    return total

def campo_esfera(p):
    r = math.sqrt(sum(c * c for c in p))
    return [esfera_gauss(Q, R, r) * c / r for c in p]

rho = Q / (4 / 3 * math.pi * R**3)
print(round(divergencia(campo_esfera, (0.01, 0.02, 0.0)) / (rho / EPS0), 6))  # => 1.0
print(abs(divergencia(campo_esfera, (0.06, 0.05, 0.03))) < 1e-3)  # => True
```

## Conductores en equilibrio

En un conductor hay cargas libres (en un metal, electrones de conducción) que se mueven en cuanto notan un campo. Si metes un conductor en un campo, o le das carga, esas cargas corren y se recolocan, y no paran hasta que dejan de notar fuerza. El estado al que llegan, el **equilibrio electrostático**, tiene consecuencias que salen todas de la ley de Gauss:

1. **Dentro del conductor, E = 0.** Es la definición de equilibrio: si quedara campo, las cargas seguirían moviéndose. En un metal esto se alcanza en un tiempo minúsculo (el tiempo de relajación, capítulo 11), muy por debajo de cualquier cosa que haga un circuito.
2. **Dentro del conductor no hay carga neta.** Si E = 0 en todos sus puntos, la divergencia es cero, y por ∇·**E** = ρ/ε0, también ρ. La carga sobrante de un conductor está **toda en su superficie**, en una capa de un espesor del orden de la distancia entre átomos.
3. **Justo fuera, el campo es perpendicular a la superficie.** Si tuviera una componente a lo largo de la superficie, empujaría a las cargas de la superficie y no estarían en equilibrio.
4. **Justo fuera, E = σ/ε0.** Una caja de pastillas que atraviesa la superficie: por la tapa de dentro no sale flujo (E = 0), por el lateral tampoco (el campo es perpendicular), y por la tapa de fuera sale E·A. Encierra σA. El doble del campo de un plano aislado, porque aquí todas las líneas salen hacia un solo lado.

La consecuencia práctica de la última es que **medir el campo en la superficie de un conductor es medir su densidad de carga**, y que donde el campo es más intenso es donde se acumula la carga. Y la pregunta natural es dónde ocurre eso.

## El efecto punta

Dos esferas conductoras de radios R1 y R2, muy separadas y unidas por un cable fino. Al estar unidas forman un solo conductor, y las cargas se reparten entre ellas hasta que no haya motivo para pasar de una a otra. El capítulo 7 dará la condición en su forma general (las dos quedan al mismo **potencial**, kQ/R para una esfera); de momento, tómala tal cual:

```text
k·Q1/R1 = k·Q2/R2     →     Q1/Q2 = R1/R2
```

La esfera grande se lleva más carga, pero proporcional a su radio, no a su área. La densidad de carga es Q/(4πR²), así que va como **1/R**: la esfera pequeña tiene más carga por metro cuadrado, y el campo en su superficie, σ/ε0, es mayor en la misma proporción. Para una esfera cargada a un potencial V, el campo en la superficie es kQ/R² = V/R.

```python
V = 1000.0                        # las dos esferas, a 1 kV
for radio in (0.01, 1e-3, 1e-4):  # 1 cm, 1 mm, 0,1 mm
    print(radio, f"{V / radio:.0e}")
```

```text
0.01 1e+05
0.001 1e+06
0.0001 1e+07
```

A la misma tensión, la esfera de 1 cm tiene 100 kV/m en su superficie; una punta de 0,1 mm de radio, 10 MV/m, más que los 3 MV/m de la ruptura del aire (capítulo 13 de *Circuitos*). Un conductor con un borde afilado se comporta igual: la carga se concentra donde la curvatura es mayor, y es por ahí por donde salta la chispa o aparece el **efecto corona**, un resplandor azulado que ioniza el aire alrededor de la punta sin llegar a formar un arco. (El umbral real de la corona en radios muy pequeños es algo más alto que 3 MV/m, porque el campo cae enseguida al alejarte de la punta y el aire ionizado necesita una cierta distancia para multiplicar los electrones; la ley de Peek, que no se trata aquí, lo cuantifica.) Las dos esferas unidas son una aproximación: si están cerca, la carga de una deforma el reparto de la otra, y el capítulo 9 calcula esas geometrías.

![Dos vistas, una encima de otra. Arriba, dos esferas conductoras unidas por un cable, en corte: una grande de radio R a la izquierda y una pequeña de radio R/4 a la derecha, las dos con carga positiva. De la grande salen 24 líneas de campo y de la pequeña, 6: el número de líneas es proporcional a la carga, que va con el radio. Abajo, una gráfica del módulo del campo a lo largo de la recta que une los centros, en unidades de V/R: junto a la superficie de la esfera grande vale 1, entre las esferas baja hasta casi cero y, junto a la superficie de la pequeña, sube hasta unas 4 unidades, cuatro veces más, y cae deprisa al alejarse.](figures/06-tip-effect.svg "Dos esferas al mismo potencial (como cargas puntuales en sus centros, buena aproximación si están separadas): la pequeña tiene menos carga, pero cuatro veces más campo en su superficie")

El efecto punta está detrás de muchas decisiones de diseño:

- **Pararrayos**: una punta elevada concentra el campo de la nube y facilita que la descarga empiece allí, en un sitio preparado, y no en el tejado.
- **Alta tensión**: los conductores de las subestaciones y los electrodos de los aparatos de alta tensión tienen bordes redondeados y anillos de guarda, para que ningún punto supere la rigidez del aire.
- **Descargas electrostáticas**: el ensayo de ESD por aire usa una punta redondeada normalizada (capítulo 18 de *Diseño de placas*), porque la tensión a la que salta la chispa depende de la forma.
- **En una placa**: con las tensiones de una placa de 5 V nada de esto importa, pero en una fuente que maneja cientos de voltios los ángulos agudos de las pistas y los pads acaban en distancias de aislamiento mayores.

## La jaula de Faraday

Un conductor hueco, una caja metálica cerrada, tiene una propiedad que sale directamente de lo anterior: **en su hueco, si no hay cargas dentro, el campo es nulo**, sea cual sea el campo de fuera. Se demuestra con una superficie gaussiana metida en el metal, que rodee el hueco: en el metal E = 0, el flujo es cero, y la carga encerrada también. Podría quedar carga positiva en un lado de la pared interior y negativa en otro, pero entonces habría líneas de campo de una a otra por el hueco, y la integral de **E** a lo largo de una de ellas, cerrada por dentro del metal, no sería cero, lo que está prohibido en electrostática (capítulo 7). Así que la pared interior no tiene carga y el hueco no tiene campo. Las cargas de la superficie exterior se colocan justo como hace falta para anular el campo de fuera en todo el interior.

![Mapa de un cilindro conductor, visto en corte como un círculo, metido en un campo eléctrico uniforme que va de izquierda a derecha. Lejos del cilindro, las líneas de campo son horizontales y paralelas; cerca, se curvan y terminan perpendiculares a la superficie en la mitad izquierda, donde se ha inducido carga negativa, y vuelven a salir perpendiculares por la mitad derecha, donde hay carga positiva. Dentro del círculo no hay ninguna línea: el campo es nulo. Los signos menos en el borde izquierdo y más en el derecho marcan la carga inducida.](figures/06-faraday-cage.svg "Un conductor en un campo uniforme: la carga inducida en su superficie anula el campo de dentro")

El caso del dibujo, un cilindro conductor en un campo uniforme E0, tiene solución exacta (cumple la ecuación de Laplace del capítulo 9 y las condiciones del conductor, y por la unicidad que se demuestra allí es la única): la carga inducida es σ = 2ε0·E0·cos φ, con φ el ángulo desde la dirección del campo, y en los puntos de la superficie que miran al campo, el campo vale **2E0**, el doble que lejos. Es otra versión del efecto punta: cualquier conductor metido en un campo lo concentra en su superficie.

Al revés también funciona, pero con una condición. Si metes una carga q dentro del hueco, se induce −q en la pared interior y +q en la exterior, y por fuera se nota el campo de +q. Para que el exterior no se entere de lo que pasa dentro, la caja tiene que estar **conectada a masa**: la carga de la superficie exterior se va por el cable. Es lo que hace la malla de un coaxial o la carcasa metálica de un aparato.

Los límites de la jaula de Faraday importan tanto como la idea, porque todo lo anterior es **electrostática**:

- **Agujeros**: una jaula de malla o con ranuras funciona bien mientras los agujeros sean pequeños frente a la longitud de onda; una ranura larga en una caja se convierte en una antena (capítulo 17 de *Diseño de placas*).
- **Campos que cambian**: el metal necesita tiempo para recolocar sus cargas y sus corrientes. En alta frecuencia, lo que protege es la **profundidad de penetración** del capítulo 21; un papel de aluminio sirve, una lámina de pintura conductora, no siempre.
- **Campos magnéticos lentos**: el campo magnético de 50 Hz de un transformador atraviesa una caja de cobre o de aluminio casi como si no estuviera, porque a esa frecuencia la profundidad de penetración es de casi un centímetro en el cobre y de algo más en el aluminio. Para eso hace falta un material magnético (capítulo 21).

Un coche es una jaula aceptable frente a un rayo, aunque por otro motivo además del electrostático: la corriente prefiere la carrocería, mucho menos resistente que el cuerpo de quien está dentro. Y un ascensor de acero o un sótano son jaulas aceptables frente a la señal del móvil, que no es electrostática en absoluto: ahí manda la penetración de una onda de 1–3 GHz.

## Con el ordenador

La ley de Gauss dice que el flujo por una superficie cerrada no depende de su forma ni de dónde esté la carga, mientras esté dentro. Se comprueba con un cubo de 10 cm de lado y una carga de 1 nC en varias posiciones: cada cara se parte en n×n cuadraditos, se evalúa el campo en el centro de cada uno y se suma la componente perpendicular por el área.

```python
def campo_puntual(q, pos, p):
    d = [b - a for a, b in zip(pos, p)]
    r = math.sqrt(sum(c * c for c in d))
    return [K * q * c / r**3 for c in d]

def flujo_cubo(q, pos, lado, n):
    """Flujo saliente por un cubo centrado en el origen, sumando n×n trocitos por cara."""
    h = lado / n
    total = 0.0
    for eje in range(3):
        for signo in (1, -1):                # las dos caras perpendiculares a ese eje
            for i in range(n):
                for j in range(n):
                    p = [0.0, 0.0, 0.0]
                    p[eje] = signo * lado / 2
                    p[(eje + 1) % 3] = -lado / 2 + (i + 0.5) * h
                    p[(eje + 2) % 3] = -lado / 2 + (j + 0.5) * h
                    total += signo * campo_puntual(q, pos, p)[eje] * h * h
    return total

q = 1e-9
print(round(q / EPS0, 2))  # => 112.94
for pos in ((0, 0, 0), (0.03, 0.02, -0.01), (0.045, 0, 0), (0.08, 0, 0)):
    print(pos, [round(flujo_cubo(q, pos, 0.1, n) / (q / EPS0), 4) for n in (10, 40)])
```

```text
(0, 0, 0) [1.0025, 1.0002]
(0.03, 0.02, -0.01) [1.0026, 1.0002]
(0.045, 0, 0) [0.9387, 1.0001]
(0.08, 0, 0) [-0.0008, -0.0001]
```

Con la carga en el centro o en una posición cualquiera del interior, el flujo es q/ε0 = 112,94 V·m; con 40×40 trocitos por cara, al 0,02 %. Con la carga a 5 mm de una cara, la suma gruesa (10×10, trocitos de 1 cm) se equivoca en un 6 %: el campo cambia muy deprisa justo enfrente de la carga y los trocitos no lo siguen. La ley no ha fallado, ha fallado la suma, y se arregla con trocitos más finos. Con la carga fuera, el flujo es cero salvo por el error numérico: todo lo que entra sale.

## Resumen

- El **flujo** Φ = ∫ **E**·d**A** mide cuánto campo atraviesa una superficie; en una superficie cerrada, la perpendicular apunta hacia fuera.
- **Ley de Gauss**: ∮ **E**·d**A** = Q_dentro/ε0, para cualquier superficie cerrada. Las cargas de fuera no cambian el flujo total.
- En electrostática equivale a Coulomb más superposición, pero es más general: vale también con cargas en movimiento y es una de las ecuaciones de Maxwell.
- Solo da el campo cuando la simetría (esférica, cilíndrica o plana) dice su dirección y que su módulo es constante en la superficie: esfera kQr/R³ dentro y kQ/r² fuera, hilo λ/(2πε0ρ), plano σ/(2ε0).
- **Forma diferencial**: ∇·**E** = ρ/ε0. Las líneas de campo solo nacen o mueren donde hay carga.
- **Conductor en equilibrio**: E = 0 dentro, sin carga en su interior, toda la carga en la superficie, campo perpendicular a ella y E = σ/ε0 justo fuera.
- **Efecto punta**: en un conductor, la densidad de carga y el campo en la superficie crecen donde el radio de curvatura es pequeño (V/R en una esfera); por ahí empiezan la corona y las chispas.
- **Jaula de Faraday**: en el hueco de un conductor sin cargas dentro, E = 0. Hay que conectarla a masa para que lo de dentro no se note fuera, y en campos que cambian, sus límites son los agujeros, la profundidad de penetración y los campos magnéticos lentos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Una superficie cerrada tiene un flujo total nulo. ¿Significa eso que el campo es cero en todos sus puntos? ¿Y que no hay carga dentro?</summary>

No a lo primero: con una carga fuera de la superficie, el campo atraviesa la superficie por muchos puntos, entrando por unos y saliendo por otros, y el flujo neto es cero. Lo comprobaste con el cubo y la carga a 8 cm del centro: el campo en las caras no es cero, pero la suma sí.

Tampoco a lo segundo, estrictamente: el flujo nulo dice que la carga **neta** de dentro es cero. Puede haber +q y −q, un dipolo, dentro de la superficie. Lo que sí puedes afirmar es que, si la superficie es un conductor en equilibrio (E = 0 en todos sus puntos), la carga neta encerrada es cero, que es el argumento que demuestra que la carga de un conductor está en su superficie.
</details>

<details class="ej" markdown="1">
<summary>2. Un coaxial tiene un conductor interior de radio a con carga +λ por metro y un conductor exterior, un tubo de radio interior b, con −λ. Con la ley de Gauss, calcula el campo dentro del interior, entre los dos conductores y fuera del tubo. Pon números con el coaxial de referencia (a = 0,419 mm, b = 1,475 mm) y λ = 1 nC/m.</summary>

Cilindros gaussianos coaxiales de radio ρ, en las tres zonas:

- ρ < a: estás dentro de un conductor en equilibrio, E = 0 (o, si prefieres, la carga del conductor está en su superficie y el cilindro no encierra nada).
- a < ρ < b: el cilindro encierra λ por metro, y E = λ/(2πε0ρ), radial hacia fuera.
- ρ > b: encierra λ − λ = 0, y por la simetría el campo, que sería radial y constante en el cilindro, tiene que ser nulo. Todo el campo está entre los conductores.

```python
a, b, lam = 0.419e-3, 1.475e-3, 1e-9
def e_coax(rho):
    return lam / (2 * math.pi * EPS0 * rho) if a < rho < b else 0.0
print([round(e_coax(r)) for r in (0.2e-3, 0.419001e-3, 1.0e-3, 1.47499e-3, 2e-3)])  # => [0, 42900, 17975, 12187, 0]
```

El campo es máximo junto al conductor interior, 3,5 veces el de junto a la malla (el cociente b/a). Por eso, si un coaxial se rompe por exceso de tensión, se rompe junto al vivo: el capítulo 8 calcula qué tensión lo provoca y cuánta carga por metro (cuánta capacidad) tiene el coaxial de referencia. Que fuera del coaxial el campo sea nulo es lo que lo hace inmune a los acoplamientos capacitivos, siempre que la corriente de la malla sea la de vuelta del vivo (capítulo 9 de *Diseño de placas*).
</details>

<details class="ej" markdown="1">
<summary>3. Un amplificador con una entrada de impedancia muy alta (un electrodo de pH, un micrófono piezoeléctrico) capta un zumbido de 50 Hz cuando lo acercas a un cable de la red. Lo metes en una caja de aluminio conectada a la masa del circuito y el zumbido baja muchísimo, pero no del todo; acercando un transformador de pared a la caja, vuelve a aparecer. ¿Qué está pasando?</summary>

El zumbido que desaparece con la caja es el **acoplamiento capacitivo**: el cable de la red está a 230 V y su campo eléctrico llega hasta la entrada, que por su alta impedancia no puede descargar la poca carga inducida. La caja a masa es una jaula de Faraday para ese campo: la carga inducida aparece en la caja y se va a masa, y dentro no hay campo. A 50 Hz el campo cambia tan despacio, frente al tiempo que tarda el metal en recolocar sus cargas, que la electrostática vale de sobra.

El que vuelve con el transformador es **magnético**: su flujo de dispersión, que cambia a 50 Hz, induce una tensión en el bucle que forman los cables de entrada con su masa (capítulo 16). El aluminio casi no lo frena, porque a 50 Hz la profundidad de penetración es de más de un centímetro (capítulo 21) y el aluminio no es magnético. Las soluciones son las de los campos magnéticos: alejar el transformador, reducir el área del bucle de entrada (cables trenzados, pistas de ida y vuelta juntas) o, en casos extremos, una caja de mu-metal (capítulo 21). Que la caja de aluminio funcione con un tipo de zumbido y no con el otro es la mejor forma de distinguirlos en la mesa.
</details>
