# Conductores y cables

Hasta aquí el libro ha hablado de potencias: cuánto va a consumir la vivienda, qué potencia se contrata, por dónde entra la energía (capítulos 3 y 4). Desde este capítulo hasta el 9 la pregunta es otra: **qué cable** lleva esa potencia de un sitio a otro. Parece la parte más aburrida de una instalación, y es la que más decide si funciona y si es segura. Un cable demasiado fino no se nota el primer día: se calienta un poco más de lo debido, su aislamiento envejece antes, la tensión llega algo baja a la lavadora, y el día del cortocircuito puede que el automático no lo vea a tiempo. Ninguna de esas cosas se ve en la funda.

Este capítulo abre el cable: de qué está hecho el conductor y por qué es de cobre o de aluminio, qué significa de verdad «2,5 mm²», por qué el aislamiento manda sobre todo lo demás, cómo se lee una designación como `ES07Z1-K (AS)` o `RZ1-K (AS) Cca-s1b,d1,a1`, y la física que hay detrás de todas las tablas de los capítulos siguientes: un cable es una resistencia que se calienta, rodeada de un material que no soporta pasar de cierta temperatura. Al terminar sabrás calcular su resistencia a cualquier temperatura y de dónde sale la constante k que el capítulo 16 usará para comprobar que un cable sobrevive a un cortocircuito.

!!! nota "Un libro para entender y calcular"
    Como en todo el libro: entender un cable no habilita para tender uno. Elegir, instalar o cambiar los cables de una instalación es trabajo de una empresa instaladora habilitada, y aquí nada propone tocar una instalación con tensión. Los números de las fichas de fabricante que se citan son de su web pública, consultada en diciembre de 2026: si los usas para algo real, vuelve a la ficha vigente.

## Qué hay dentro de un cable

Un cable de energía tiene tres capas, de dentro afuera:

- **El conductor**, que lleva la corriente: cobre o aluminio, macizo o hecho de muchos hilos.
- **El aislamiento**, un polímero que separa el conductor de todo lo demás y aguanta la tensión.
- **La cubierta**, si la hay: otra capa de polímero que protege el conjunto de golpes, humedad y rozaduras, y que reúne varios conductores aislados en un solo cable.

![Dos cortes transversales de cables, a escala aproximada. Arriba, un conductor unipolar sin cubierta, del tipo H07Z1-K de 2,5 milímetros cuadrados: un haz de hilos finos de cobre de unos 2,0 milímetros de diámetro, rodeado por un anillo de aislamiento termoplástico de 0,8 milímetros, con 3,6 milímetros de diámetro exterior; es lo que se mete en un tubo dentro de la pared. Abajo, un cable con cubierta del tipo RZ1-K de 3G2,5: tres conductores aislados con 0,7 milímetros de polietileno reticulado (fase, neutro y protección; en el cable real, marrón, azul y verde-amarillo) reunidos dentro de un relleno y una cubierta exterior de poliolefina Z1, con 11,1 milímetros de diámetro; es el que puede ir en bandeja o enterrado bajo tubo. Unas líneas de llamada señalan cada parte. Las medidas son las de las fichas de Prysmian.](figures/05-cable-anatomy.svg "Un conductor aislado y un cable: el aislamiento separa, la cubierta protege")

Lo que la gente llama «cable» en una vivienda casi nunca es un cable con cubierta: son **conductores aislados unipolares**, uno por hilo, que van dentro de un tubo empotrado. El tubo hace de cubierta. Por eso un conductor de ese tipo no se puede grapar a la pared ni enterrar: no tiene protección propia (la ficha de Prysmian del H07Z1-K lo dice expresamente: no admite bandeja ni enterramiento «por ser cable sin cubierta»). Cuando hace falta ir por una bandeja, por una fachada o bajo tierra, se usa un cable con cubierta.

La tensión de un cable se da con dos números, **U0/U**: la tensión entre conductor y tierra y la tensión entre fases para las que está diseñado su aislamiento. Los conductores de las viviendas son de **450/750 V**; los cables de las redes de distribución y de las líneas que van enterradas o deben llevar cubierta, de **0,6/1 kV**. El REBT pide unos u otros según el tramo: la línea general de alimentación, siempre unipolares de 0,6/1 kV (ITC-BT-14, apartado 3); la derivación individual, normalmente unipolares de 450/750 V, pero de 0,6/1 kV si son cables multiconductores o van en tubos enterrados (ITC-BT-15, apartado 3); y las redes subterráneas, nunca menos de 0,6/1 kV (ITC-BT-07, apartado 1). Con 230 V entre fase y tierra, los dos márgenes son amplios: el número no es la tensión de servicio, sino la del ensayo de diseño del aislamiento (la ficha del H07Z1-K lo ensaya durante cinco minutos con 2500 V de alterna).

## Cobre o aluminio

La resistividad del cobre recocido de referencia es 0,017241 Ω·mm²/m a 20 °C (el 100 % del patrón IACS); la del aluminio de los conductores, 0,028264 Ω·mm²/m (un 61 % de ese patrón). El aluminio conduce peor, pero pesa mucho menos: 2,70 g/cm³ frente a 8,89. Si quieres la misma resistencia, el conductor de aluminio tiene que ser más grueso, y aun así pesa la mitad:

```python
RHO_CU, RHO_AL = 0.017241, 0.028264      # Ω·mm²/m a 20 °C
DENS_CU, DENS_AL = 8.89, 2.70            # g/cm³

s_al = 95 * RHO_AL / RHO_CU              # aluminio con la resistencia de 95 mm² de cobre
masa_cu = 95 * DENS_CU                   # kg/km: mm² × g/cm³ = kg/km
masa_al = s_al * DENS_AL
print(round(s_al, 1), round(masa_cu), round(masa_al), round(masa_al / masa_cu, 2))  # => 155.7 845 420 0.5
```

Hacen falta 156 mm² de aluminio para igualar 95 de cobre, y pesan 420 kg por kilómetro en lugar de 845. En una red de distribución, con kilómetros de cable, esa diferencia en peso (y en precio del metal) decide: los cables de las redes subterráneas de baja tensión de las distribuidoras son de aluminio, y lo que verás en el capítulo 3 como red de baja tensión de referencia también. Dentro de una vivienda, donde las secciones son pequeñas y hay muchas conexiones, manda el cobre: el REBT exige cobre en los circuitos interiores de las viviendas (ITC-BT-25, apartado 3) y admite el aluminio en la línea general de alimentación y en la derivación individual.

El aluminio tiene dos problemas que el cobre no tiene, y los dos están en las conexiones, no en el cable. Se cubre al instante de una capa de óxido duro y aislante, que hay que romper para que el contacto sea bueno; y bajo la presión de un tornillo **fluye** poco a poco (fluencia en frío), de modo que un borne bien apretado hoy queda flojo dentro de unos años. Si además se junta con cobre en presencia de humedad, el par galvánico corroe el aluminio. Por eso el REBT, cada vez que admite aluminio, añade la misma frase: sus conexiones «deberán realizarse utilizando las técnicas apropiadas que eviten el deterioro del conductor debido a la aparición de potenciales peligrosos originados por los efectos de los pares galvánicos» (ITC-BT-14, apartado 3). En la práctica: bornes y terminales específicos para aluminio, o bimetálicos. Una conexión que se afloja es una resistencia que se calienta, y la avería del final del capítulo va de eso.

## La sección nominal no es la geométrica

«2,5 mm²» suena a medida, pero no lo es. Un conductor flexible está hecho de decenas de hilos finos, hay huecos entre ellos y cada fabricante los trenza a su manera: medir la sección real sería imposible. La norma de conductores, la UNE-EN 60228, resuelve el problema al revés: para cada **sección nominal** fija la **resistencia máxima** a 20 °C que puede tener el conductor. Si tu conductor de «2,5» no pasa de 7,98 Ω/km, es de 2,5, tenga el cobre que tenga.

La misma norma clasifica los conductores por su flexibilidad:

| Clase | Construcción | Letra en la designación (450/750 V) |
|---|---|---|
| 1 | Rígido, de un solo alambre | `-U` |
| 2 | Rígido, de varios alambres cableados | `-R` |
| 5 | Flexible: muchos hilos finos | `-K` (instalación fija), `-F` (servicio móvil) |
| 6 | Extraflexible | `-H` |

Las letras son las del sistema de designación de la UNE 20434 tal como las recoge la guía de designación de la asociación de fabricantes FACEL. En instalaciones interiores se usa casi siempre la clase 5 (`-K`), porque se pasa por los tubos con mucha más facilidad.

Las resistencias máximas de la clase 5 son algo mayores que las que daría un cilindro macizo de cobre de esa sección, porque el hilo fino y el trenzado añaden longitud y huecos. Con los valores de la ficha de Prysmian para sus conductores de clase 5:

```python
R20_CLASE5 = {1.5: 13.30, 2.5: 7.98, 4: 4.95, 6: 3.30, 10: 1.91, 16: 1.21, 25: 0.78}   # Ω/km

for s, r in R20_CLASE5.items():
    macizo = RHO_CU / s * 1000                        # Ω/km de un cilindro de cobre de s mm²
    print(f"{s:>4} mm²: {r:5.2f} Ω/km, {r / macizo:.3f} veces la del macizo")
```

```text
 1.5 mm²: 13.30 Ω/km, 1.157 veces la del macizo
 2.5 mm²:  7.98 Ω/km, 1.157 veces la del macizo
   4 mm²:  4.95 Ω/km, 1.148 veces la del macizo
   6 mm²:  3.30 Ω/km, 1.148 veces la del macizo
  10 mm²:  1.91 Ω/km, 1.108 veces la del macizo
  16 mm²:  1.21 Ω/km, 1.123 veces la del macizo
  25 mm²:  0.78 Ω/km, 1.131 veces la del macizo
```

Entre un 11 y un 16 % más. Dos consecuencias prácticas. La primera: los cálculos de caída de tensión y de cortocircuito que hagas con ρ = 0,0172 y la sección nominal quedan del lado optimista; las Guías Técnicas del Ministerio redondean hacia arriba (0,018 Ω·mm²/m a 20 °C, en la tabla 2 de la GUÍA-BT-ANEXO 2), y con eso la diferencia se reduce a un 4–8 %. La segunda: la resistencia por kilómetro de una ficha es un **máximo** garantizado; un conductor concreto suele estar algo por debajo. Para dimensionar se usa el máximo.

## La resistencia sube con la temperatura

Lo viste en el capítulo 3 de *Circuitos*: en un metal, la resistencia crece casi en línea recta con la temperatura, R(θ) = R20·[1 + α·(θ − 20)]. Para el cobre de los conductores, α = 0,00393 por grado (la GUÍA-BT-ANEXO 2 da 0,00392); para el aluminio, 0,00403, el mismo que usa pandapower en sus líneas (capítulo 5 de *Sistemas eléctricos de potencia*).

La recta tiene una forma más cómoda de escribirse. Si la prolongas hacia abajo, corta el cero en θ = −1/α + 20: −234,5 °C para el cobre y −228 °C para el aluminio. Llamando β a ese número cambiado de signo, la resistencia es proporcional a la distancia hasta él:

**R(θ)/R(θ0) = (β + θ)/(β + θ0)**, con β = 234,5 °C (cobre) y 228 °C (aluminio).

```python
BETA_CU, BETA_AL = 234.5, 228.0

def r_a(r20, theta, beta=BETA_CU):
    return r20 * (beta + theta) / (beta + 20)

r = 7.98                                         # Ω/km, 2,5 mm² de clase 5 a 20 °C
print(round(r_a(r, 70), 2), round(r_a(r, 90), 2), round(r_a(r, 160), 2))  # => 9.55 10.17 12.37
print(round(r_a(1, 70), 3), round(r_a(1, 90), 3), round(r_a(1, 160), 3))  # => 1.196 1.275 1.55
```

![Gráfica de la resistencia relativa a la de 20 grados frente a la temperatura del conductor, de 0 a 260 grados Celsius, para el cobre (línea continua) y el aluminio (línea discontinua), casi superpuestas. Marcas verticales en 20 grados (referencia, 1,00), 70 grados (límite en servicio de los aislamientos termoplásticos, 1,20), 90 grados (límite de los termoestables, 1,27), 160 grados (límite en cortocircuito de los termoplásticos, 1,55) y 250 grados (límite en cortocircuito de los termoestables, 1,90). Las dos rectas, prolongadas, cortarían el eje de resistencia cero en menos 234,5 grados el cobre y menos 228 el aluminio, fuera de la gráfica.](figures/05-resistance-temperature.svg "La resistencia de un conductor a las temperaturas que importan en una instalación")

Un conductor a 70 °C tiene un 20 % más de resistencia que en las tablas a 20 °C, y uno de XLPE a 90 °C, un 27 % más. Eso cambia todo lo que depende de R: la caída de tensión del capítulo 7 se calcula a la temperatura de servicio, y el cortocircuito del capítulo 8, en los dos extremos: el máximo con el cable frío (20 °C) y el mínimo con el cable caliente. La guía del Ministerio lo deja tabulado (tabla 2 de la GUÍA-BT-ANEXO 2):

| Material | ρ a 20 °C | ρ a 70 °C | ρ a 90 °C | α (1/°C) |
|---|---|---|---|---|
| Cobre | 0,018 | 0,021 | 0,023 | 0,00392 |
| Aluminio | 0,029 | 0,033 | 0,036 | 0,00403 |

(en Ω·mm²/m). Es la misma recta: 0,018·1,196 = 0,0215 y 0,018·1,275 = 0,0229, redondeados.

## El aislamiento manda

Si el cobre aguanta temperaturas de cientos de grados sin inmutarse, ¿qué limita la corriente de un cable? El aislamiento. Un polímero caliente envejece: se oxida, pierde los plastificantes, se vuelve quebradizo y, al final, se agrieta y deja de aislar. Y si se calienta demasiado, aunque sea poco tiempo, se ablanda y el conductor puede desplazarse dentro de él. Por eso cada aislamiento tiene dos temperaturas máximas del conductor, que la ITC-BT-07 (tabla 2) y la GUÍA-BT-ANEXO 2 recogen:

| Aislamiento | Familia | Servicio permanente | Cortocircuito (≤ 5 s) |
|---|---|---|---|
| PVC (policloruro de vinilo) | termoplástico | 70 °C | 160 °C (140 °C en más de 300 mm²) |
| Poliolefina termoplástica sin halógenos (Z1) | termoplástico | 70 °C | 160 °C |
| XLPE (polietileno reticulado) | termoestable | 90 °C | 250 °C |
| EPR (etileno-propileno) | termoestable | 90 °C | 250 °C |

La diferencia entre las dos familias es química. Un **termoplástico** es un polímero de cadenas sueltas: al calentarlo se ablanda y se puede volver a moldear (así se extruye sobre el conductor). Un **termoestable** se fabrica igual, pero después se **reticula**: se crean enlaces entre las cadenas, que dejan de poder deslizar unas sobre otras. Ya no se funde; al calentarlo se degrada, pero mucho más tarde. Por eso el XLPE aguanta 20 °C más en servicio y 90 °C más en cortocircuito que el PVC, y un cable de XLPE de la misma sección admite más corriente (el capítulo 6 lo cuantifica: entre un 25 y un 33 % más en las mismas condiciones).

A efectos de corriente admisible, las tablas tratan igual la poliolefina termoplástica (Z1) que el PVC: lo dice la nota de la tabla A de la GUÍA-BT-19. Lo que cambia entre ellos no es el calor, sino el **fuego**.

## Cuando arde: cables no propagadores y de baja emisión de humos

En un incendio, los cables son combustible repartido por todo el edificio, por dentro de las paredes y de los falsos techos. El PVC tiene dos problemas: arde soltando un humo denso y negro, que impide ver la salida, y contiene cloro, que forma cloruro de hidrógeno, un gas tóxico y corrosivo. Los cables de poliolefina sin halógenos (Z1) arden con mucho menos humo y sin gases ácidos.

Desde el 1 de julio de 2017, el comportamiento frente al fuego de un cable de instalación fija se declara con las **clases de reacción al fuego** del Reglamento (UE) 305/2011 de productos de construcción (la «CPR»), definidas en el Reglamento Delegado (UE) 2016/364 y ensayadas según la norma armonizada EN 50575. La nota aclaratoria del Ministerio de 3 de abril de 2017 traduce al nuevo sistema lo que pedía el REBT:

- Donde el REBT exige cables «no propagadores del incendio y con emisión de humos y opacidad reducida» (línea general de alimentación, ITC-BT-14; derivación individual, ITC-BT-15; centralización de contadores, ITC-BT-16; locales de pública concurrencia, ITC-BT-28; locales con riesgo de incendio o explosión, ITC-BT-29), el cable debe ser como mínimo de clase **Cca-s1b,d1,a1**.
- Donde la ITC-BT-20 permite cables directamente en los huecos de la construcción, basta la clase **Eca**.

Cada trozo de la etiqueta es un ensayo: **Cca** limita cuánto se propaga la llama y cuánto calor suelta un mazo de cables ardiendo (ensayo EN 50399); **s1b**, el humo; **d1**, las gotas inflamadas; **a1**, la acidez de los gases. **Eca** solo exige el ensayo de la llama en un cable aislado (EN 60332-1-2). La nota lo resume en una tabla de criterios; lo importante es la jerarquía: un cable Eca no se quema solo, pero en mazo propaga el fuego y puede soltar el humo que quiera.

## Cómo se lee la designación de un cable

En la funda de un cable va impresa su designación. Hay dos sistemas, y la trampa es que usan las mismas letras con significados distintos. La guía de FACEL lo advierte: «el mismo símbolo puede tener significados distintos según se trate de un cable 450/750 V o un cable 0,6/1 kV».

**Hasta 450/750 V** se sigue el sistema armonizado europeo (UNE 20434, correspondiente al documento HD 361 del CENELEC), por posiciones: correspondencia con la norma (`H`, armonizado; `ES`, tipo nacional sin norma armonizada), tensión (`05` = 300/500 V, `07` = 450/750 V), aislamiento, cubierta y, tras un guión, el tipo de conductor.

**En 0,6/1 kV** no hay sistema armonizado: cada norma de producto (la serie UNE 21123 para los cables de uso general) define sus símbolos, empezando también por el aislamiento.

![Tres designaciones de cable descompuestas en casillas. Primera, H07Z1-K: H, cable según norma armonizada; 07, tensión asignada 450/750 voltios; Z1, aislamiento de mezcla termoplástica a base de poliolefina, con baja emisión de humos y gases corrosivos; guión K, conductor flexible de clase 5 para instalaciones fijas. Segunda, RZ1-K de 0,6/1 kilovoltios: R, aislamiento de polietileno reticulado; Z1, cubierta de poliolefina termoplástica; guión K, conductor flexible de clase 5. Tercera, H07RN-F: H, armonizado; 07, 450/750 voltios; R, aislamiento de goma natural o de estireno-butadieno; N, cubierta de policloropreno; guión F, flexible para servicios móviles. Una nota une la R de la segunda y la de la tercera: la misma letra significa XLPE en un cable de 0,6/1 kilovoltios y goma en uno de 450/750 voltios.](figures/05-designation.svg "Misma letra, dos significados: la R del RZ1-K es XLPE; la del H07RN-F, goma")

Los que vas a encontrar en una instalación de vivienda, según la guía de FACEL y las fichas de fabricante:

| Designación | Qué es | Dónde aparece |
|---|---|---|
| `H07V-K` | unipolar 450/750 V, aislamiento de PVC, clase 5 | instalaciones interiores antiguas y donde no se exige baja emisión de humos |
| `H07Z1-K (AS)`, `ES07Z1-K (AS)` | unipolar 450/750 V, poliolefina termoplástica sin halógenos, clase 5 | derivaciones individuales y locales de pública concurrencia; cada vez más, en todo |
| `RZ1-K (AS)` | 0,6/1 kV, aislamiento de XLPE y cubierta de poliolefina | líneas generales, derivaciones en tubo enterrado, bandejas |
| `RV-K` | 0,6/1 kV, XLPE y cubierta de PVC | instalaciones industriales sin requisitos de humos |
| `H05VV-F` | manguera 300/500 V de PVC, flexible para servicio móvil | cables de aparatos y alargadores |

Tras la designación vienen el número de conductores y la sección: `3G2,5` son tres conductores de 2,5 mm², uno de ellos verde-amarillo (la `G`); `3x2,5`, tres sin conductor de protección. El sufijo `(AS)`, que los catálogos llaman de «alta seguridad», acompaña en las normas UNE y en las fichas a los cables no propagadores del incendio y de baja emisión de humos. Y la clase CPR va aparte, también impresa: `Cca-s1b,d1,a1`.

Los colores de los conductores los fija la ITC-BT-19 (apartado 2.2.4): azul claro el neutro, verde-amarillo el de protección, y marrón o negro las fases; la ITC-BT-26 añade el gris para cuando haya que distinguir tres fases.

## Los sistemas de instalación

El mismo cable admite corrientes muy distintas según dónde esté, porque lo que limita es cuánto calor puede soltar. La ITC-BT-20 enumera los **sistemas de instalación** permitidos: conductores aislados bajo tubo (empotrados, en superficie o enterrados), cables con cubierta fijados directamente a paredes o techos, en bandejas, en canales protectoras, en molduras, en huecos de la construcción, enterrados… y la ITC-BT-21 fija los tubos y canales (diámetros mínimos, resistencia mecánica, comportamiento frente a la llama).

Para calcular la corriente, la norma de intensidades admisibles agrupa esa variedad en unos pocos **métodos de instalación de referencia** con letra: A (en tubo dentro de una pared térmicamente aislante), B (en tubo sobre o dentro de obra de fábrica), C (directamente sobre la pared), E y F (al aire, en bandeja perforada), D (enterrado). El capítulo 6 los recorre con sus números; aquí basta la idea: **un tubo dentro de un tabique de yeso con aislante es una manta**, y una bandeja al aire es una ventana abierta.

## La física del calentamiento

Todo lo anterior converge aquí. Por un conductor de resistencia R' (Ω/m) pasa una corriente I: cada metro disipa I²·R' vatios (el efecto Joule del capítulo 4 de *Circuitos*). Ese calor calienta primero el cobre y luego atraviesa el aislamiento, la cubierta, el tubo, la pared, hasta el aire. Es el circuito térmico del capítulo 2 de *Electrónica de potencia*, con una diferencia: aquí todo va **por metro de cable**, así que las resistencias térmicas se dan en K·m/W y las capacidades térmicas en J/(K·m).

**En régimen permanente** el cable llega a una temperatura en la que todo el calor que genera sale al ambiente:

**θc = θa + n·I²·R'(θc)·Rth**

donde n es el número de conductores cargados del circuito (dos en un circuito monofásico: fase y neutro llevan la misma corriente) y Rth es la resistencia térmica total entre el conductor y el ambiente. Fíjate en dos cosas. La temperatura sube con el **cuadrado** de la corriente: con un 20 % más de corriente, un 44 % más de calentamiento. Y R' depende de θc: el cable caliente se calienta más. Es la realimentación positiva que viste en los MOSFET (capítulo 2 de *Electrónica de potencia*); en un cable no suele desbocarse, porque el aumento de R' (un 0,4 % por grado) es pequeño frente a la pendiente de la evacuación del calor, pero hay que resolver la ecuación con esa dependencia (el capítulo 6 lo programa).

**En régimen transitorio**, el cable tiene una capacidad térmica C: el cobre necesita 3,45 J por cm³ y por grado (su densidad por su calor específico: 8,96 g/cm³ × 0,385 J/(g·K)), y el aislamiento, el tubo y la pared que lo rodean añaden la suya. La temperatura no salta al valor final: se acerca a él con una constante de tiempo τ = Rth·C. Para hacerte una idea de su orden de magnitud, una cota inferior con solo el cobre de un circuito de 2,5 mm² (la resistencia térmica es la que el capítulo 6 deduce de la tabla para un tubo empotrado, unos 3,5 K·m/W para el circuito de dos conductores):

```python
C_CU = 3.45                                     # J/(cm³·K), calor específico por volumen del cobre
c_metro = 2 * 2.5 * 1e-2 * 100 * C_CU           # dos conductores: 2,5 mm² = 0,025 cm²; 100 cm
tau = 3.5 * c_metro                             # s
print(round(c_metro, 2), round(tau))  # => 17.25 60
```

Un minuto **como mínimo**: el aislamiento, el tubo y sobre todo la pared tienen mucha más masa que el cobre y alargan la constante a decenas de minutos. Esa inercia es la que aprovecha la protección contra sobrecargas: un automático no necesita disparar en milisegundos con un 45 % de sobrecarga, porque el cable tarda en calentarse (el capítulo 15 lo verá en las curvas, y el 16, en la regla I2 ≤ 1,45·Iz).

**En un cortocircuito**, el otro extremo. Pasan cientos o miles de amperios durante milisegundos o segundos: el calor no tiene tiempo de salir del cobre. Es un calentamiento **adiabático**: todo el calor se queda en el conductor. Por unidad de volumen, el balance es

**J²·ρ(θ)·dt = c·dθ**

con J = I/S la densidad de corriente y c el calor específico por volumen. Como ρ(θ) = ρ20·(β + θ)/(β + 20), se separan las variables y se integra desde la temperatura de servicio θi hasta la máxima de cortocircuito θf:

**I²·t = k²·S²**, con **k² = c·(β + 20)/ρ20 · ln[(β + θf)/(β + θi)]**

Es la fórmula que la GUÍA-BT-22 da para comprobar que el cable sobrevive al cortocircuito: la energía específica I²·t que deja pasar la protección no puede superar k²·S². La guía da k tabulada; aquí sale de la física.

![Gráfica del calentamiento adiabático de un conductor de cobre de 2,5 milímetros cuadrados con aislamiento de PVC, que parte de 70 grados, frente al tiempo en escala logarítmica de 1 milisegundo a 10 segundos. Tres curvas, para 250, 500 y 1000 amperios de cortocircuito, suben cada vez más deprisa; una línea horizontal discontinua marca el límite de 160 grados. La curva de 1000 amperios lo cruza a los 0,083 segundos, la de 500 amperios a los 0,33 segundos y la de 250 amperios a los 1,3 segundos: al doblar la corriente, el tiempo admisible se divide por cuatro.](figures/05-adiabatic-heating.svg "Un cortocircuito calienta el cobre sin dar tiempo a que el calor salga")

## Con el ordenador: la k de la GUÍA-BT-22 desde la física

La guía tabula k = 115 para el cobre con PVC (de 70 a 160 °C), 143 para el cobre con XLPE (de 90 a 250 °C), y 76 y 94 para el aluminio. Comprobémoslo con los datos físicos de los dos metales: el calor específico por volumen (densidad por calor específico: 8,96 × 0,385 = 3,45 J/(cm³·K) para el cobre y 2,70 × 0,897 = 2,42 para el aluminio), la resistividad a 20 °C y la β de antes:

```python
import math

METALES = {"Cu": (3.45e-3, 17.241e-6, BETA_CU),     # J/(mm³·K), Ω·mm, °C
           "Al": (2.42e-3, 28.264e-6, BETA_AL)}

def k_adiabatica(metal, theta_i, theta_f):
    c, rho20, beta = METALES[metal]
    return math.sqrt(c * (beta + 20) / rho20 * math.log((beta + theta_f) / (beta + theta_i)))

tabla_guia = {("Cu", 70, 160): 115, ("Cu", 90, 250): 143, ("Al", 70, 160): 76, ("Al", 90, 250): 94}
for (metal, ti, tf), k_guia in tabla_guia.items():
    print(metal, ti, tf, round(k_adiabatica(metal, ti, tf), 1), k_guia)
```

```text
Cu 70 160 114.8 115
Cu 90 250 142.9 143
Al 70 160 74.9 76
Al 90 250 93.0 94
```

El cobre sale clavado. El aluminio queda algo más de un 1 % por debajo, y la diferencia está en el dato de entrada más flojo: he tomado el calor específico del aluminio a temperatura ambiente, y crece con la temperatura, así que entre 70 y 250 °C su valor medio es algo mayor. Con 2,5 J/(cm³·K) en lugar de 2,42 sale lo de la guía, redondeado:

```python
METALES["Al"] = (2.5e-3, 28.264e-6, BETA_AL)
print(round(k_adiabatica("Al", 70, 160), 1), round(k_adiabatica("Al", 90, 250), 1))  # => 76.1 94.6
```

 La lección no es el decimal, sino que **k no es un número mágico**: es cuánta energía por mm² cabe en el cobre entre la temperatura a la que trabaja y la que su aislamiento soporta un instante.

Con k ya sabes cuánto aguanta un cable:

```python
def tiempo_admisible(k, s, i):
    return (k * s / i) ** 2                       # s

print(round(tiempo_admisible(115, 2.5, 1000), 3))  # => 0.083
print(round(tiempo_admisible(115, 2.5, 160), 2))  # => 3.23
print(round(tiempo_admisible(143, 2.5, 1000), 3))  # => 0.128
```

Un conductor de 2,5 mm² de PVC aguanta 1000 A durante 83 ms; con XLPE, 128 ms. Con 160 A (diez veces la corriente de un automático de 16 A, donde empieza a disparar su relé magnético en la curva C) aguanta 3,2 s, y el automático habrá disparado en una fracción de eso. El caso difícil no es el cortocircuito grande, que dispara el automático al instante, sino el pequeño: el que pasa por debajo del umbral magnético y deja que actúe el térmico, que tarda segundos o minutos. De ahí que el capítulo 8 calcule con tanto cuidado la corriente de cortocircuito **mínima**.

!!! nota "La fórmula vale hasta unos 5 segundos"
    El modelo adiabático supone que el calor no sale. Para tiempos de más de unos segundos sale una parte apreciable, y la fórmula queda del lado de la seguridad (el cable está más frío de lo que dice). Para tiempos muy cortos, por debajo de 0,1 s, la corriente es asimétrica y los automáticos limitadores cortan antes del primer máximo: entonces no se usa I·t con la corriente eficaz, sino la energía I²·t que el fabricante del automático declara que deja pasar. Lo dice la nota 1 de la tabla de la GUÍA-BT-22, y el capítulo 16 lo aplica.

## Avería

**Un borne ennegrecido.** Una vivienda con el circuito C4 de la ITC-BT-25 (lavadora, lavavajillas y termo: automático de 20 A y conductores de 4 mm², H07Z1-K bajo tubo empotrado). La usuaria nota olor a quemado cuando se calienta el termo, de 3000 W, y el instalador al que llama encuentra la caja de derivación de la que sale la toma del termo con el aislamiento de un conductor fundido y ennegrecido junto al borne, y el resto del cable en perfecto estado. El automático nunca ha disparado. Mide, con la instalación sin tensión, la resistencia del empalme: unos 0,1 Ω entre los dos conductores que une el borne. ¿Estaba mal elegida la sección? ¿Por qué no ha disparado el automático?

<details class="ej" markdown="1">
<summary>Diagnóstico</summary>

La sección está bien. El termo pide 3000/230 = 13,0 A, y 4 mm² bajo tubo empotrado admiten 27 A (lo verás en la tabla del capítulo 6). Lo que ha fallado es la **conexión**: un borne flojo, o mal apretado desde el principio, es una resistencia de contacto concentrada en unos milímetros.

```python
i = 3000 / 230
p_borne = i ** 2 * 0.1                           # W en el borne
p_metro = i ** 2 * 4.95e-3 * 1.196               # W por metro de conductor de 4 mm² a 70 °C
print(round(i, 1), round(p_borne, 1), round(p_metro, 2))  # => 13.0 17.0 1.01
```

El borne disipa 17 W, como un soldador pequeño, en un volumen de unos milímetros cúbicos encerrado en una caja; el metro entero de conductor disipa 1 W. El cable no tiene manera de saber que hay un punto caliente: la corriente es normal, así que **ningún automático puede ver esta avería**. La protección contra sobreintensidades protege contra corrientes excesivas, no contra conexiones malas. Y empeora sola: el calor oxida las superficies del contacto, su resistencia sube, se calienta más.

Por eso la calidad de las conexiones (el par de apriete, bornes adecuados a la sección y, con aluminio, al material) es tan importante como la sección, y por eso en una verificación periódica (capítulo 25) se buscan puntos calientes. La reparación es del instalador: rehacer la conexión con un borne adecuado, cortando el tramo de conductor dañado, y revisar las demás del circuito. No es una avería para «apretar un tornillo» uno mismo con la caja abierta.
</details>

## Resumen

- Un cable es un **conductor** (cobre o aluminio, de clase 1, 2, 5 o 6), un **aislamiento** y, si la tiene, una **cubierta**. Los conductores unipolares sin cubierta van siempre dentro de un tubo o canal; para bandejas o enterrados hace falta cubierta.
- **U0/U** es la tensión de diseño del aislamiento: 450/750 V en interiores, 0,6/1 kV en líneas generales, derivaciones enterradas y redes de distribución.
- El **aluminio** pesa la mitad que el cobre para la misma resistencia, por eso domina en las redes de distribución; sus conexiones necesitan técnicas específicas (óxido, fluencia, par galvánico). El REBT exige cobre en los circuitos interiores de las viviendas.
- La **sección nominal** se define por la resistencia máxima a 20 °C (UNE-EN 60228): un conductor de clase 5 tiene entre un 11 y un 16 % más de resistencia que el cilindro macizo de su sección.
- **R(θ) = R20·(β + θ)/(β + 20)**, con β = 234,5 °C para el cobre y 228 °C para el aluminio: un 20 % más a 70 °C y un 27 % más a 90 °C.
- Lo que limita un cable es la temperatura de su **aislamiento**: 70/160 °C los termoplásticos (PVC, Z1), 90/250 °C los termoestables (XLPE, EPR).
- Frente al fuego, el REBT pide como mínimo **Cca-s1b,d1,a1** en las instalaciones de enlace y en pública concurrencia, y **Eca** para los cables en huecos de la construcción (nota del Ministerio de 2017).
- En las designaciones, la misma letra puede significar cosas distintas: en 450/750 V, `R` es goma; en 0,6/1 kV, XLPE.
- En régimen permanente, θc = θa + n·I²·R'(θc)·Rth; en cortocircuito, el calentamiento es adiabático e **I²·t ≤ k²·S²**, con k que sale de la física del metal y de las dos temperaturas del aislamiento.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un catálogo de cables de aluminio da para su conductor de 240 mm² una resistencia de 0,125 Ω/km a 20 °C. ¿Qué resistencia tiene a 90 °C? ¿Qué sección de cobre tendría la misma resistencia a 20 °C, con la resistividad de referencia?</summary>

Con β = 228 °C para el aluminio:

```python
r90 = 0.125 * (BETA_AL + 90) / (BETA_AL + 20)
s_cu = RHO_CU / (0.125e-3)                       # mm²: ρ/R' con R' en Ω/m
print(round(r90, 4), round(s_cu))  # => 0.1603 138
```

0,160 Ω/km a 90 °C: un 28 % más. Un conductor de cobre de unos 138 mm² tendría la misma resistencia a 20 °C; como las secciones normalizadas son 120 y 150, la equivalente práctica es la de 150 mm² de cobre. Fíjate en que 0,125 Ω/km es un poco más que ρAl/S = 0,118: también aquí el conductor real tiene más resistencia que el cilindro ideal.
</details>

<details class="ej" markdown="1">
<summary>2. En un local, un instalador propone RV-K para la derivación individual porque «es de 0,6/1 kV y aguanta más». ¿Qué le falta según el REBT? ¿Qué cable propondrías?</summary>

La tensión asignada no es el problema: la ITC-BT-15 admite 0,6/1 kV (de hecho lo exige si el cable es multiconductor o va enterrado bajo tubo). Lo que falta es el comportamiento frente al fuego: la ITC-BT-15 pide cables **no propagadores del incendio y con emisión de humos y opacidad reducida**, que con la nota del Ministerio de 2017 son cables de clase **Cca-s1b,d1,a1** como mínimo. El RV-K tiene cubierta de PVC (la `V` de la cubierta): arde con humo denso y gases con cloro, y no alcanza esa clase. La alternativa con el mismo aislamiento de XLPE es el **RZ1-K (AS)**, con cubierta de poliolefina sin halógenos (la `Z1`), que se fabrica con clase Cca-s1b,d1,a1 (la ficha de Prysmian lo declara). Si fueran conductores unipolares en tubo empotrado, valdría también un H07Z1-K (AS).
</details>

<details class="ej" markdown="1">
<summary>3. Un automático deja pasar en un cortocircuito franco al final de un circuito de 1,5 mm² (cobre, PVC) una energía específica I²t de 15 000 A²·s, según la gráfica de su fabricante. ¿Sobrevive el conductor? ¿Y si el circuito fuera de 1,5 mm² de XLPE?</summary>

La condición es I²t ≤ k²·S²:

```python
for k in (115, 143):
    print(k, round((k * 1.5) ** 2))
```

```text
115 29756
143 46010
```

Con PVC, el conductor admite 29 756 A²·s: casi el doble de los 15 000 que deja pasar el automático. Sobrevive, y con XLPE con más margen todavía. Fíjate en que no ha hecho falta conocer la corriente ni el tiempo por separado: los automáticos modernos cortan los cortocircuitos grandes en milisegundos y limitan la corriente, y lo que importa es la energía que dejan pasar. Para cortocircuitos pequeños, que el automático tarda más en cortar, la comprobación se hace con la corriente mínima y el tiempo de su curva (capítulos 8 y 16).
</details>
