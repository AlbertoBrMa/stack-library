# Proyecto: un DRC de juguete en Python

Cada diseño de este libro pasa por el DRC de KiCad antes de llegar a un capítulo: el comprobador del repositorio exige cero infracciones, cero elementos sin conectar y ninguna diferencia con el esquema (capítulo 3). Hasta ahora lo has usado como una caja negra que dice «bien» o devuelve una lista de quejas con nombres como `clearance` o `annular_width`. En este proyecto vas a escribir uno pequeño, en Python y con la biblioteca estándar, que hace las mismas comprobaciones básicas con las mismas palabras: anchos de pista, taladros, anillos, distancia al borde, separación entre redes, cortocircuitos y redes sin terminar de unir.

No se trata de sustituir a KiCad, sino de saber qué hay debajo de cada línea de su informe. Cuando el DRC diga que entre dos pads hay 0,200 mm y la regla pide 0,25, sabrás que ha calculado la distancia entre dos rectángulos de cobre, no entre sus centros; cuando diga que una red está sin conectar, sabrás que ha construido las islas de cobre de esa red y ha encontrado más de una. Y, de paso, entenderás por qué las reglas que le das al DRC tienen que salir de las capacidades del fabricante (capítulo 21) y no de lo que te parezca razonable.

Repasa las pistas y su ancho (capítulo 7), las vías y el anillo (capítulo 8), las huellas y sus pads (capítulo 5) y lo que el fabricante puede hacer (capítulo 21). La geometría que necesitas es la de bachillerato: distancias entre puntos, segmentos y rectángulos. La única estructura de datos que quizá no conozcas, la **unión-búsqueda** (*union-find*), se explica en su etapa.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Cada función cabe en una pantalla y se prueba sola: escribe una, ejecuta `comprobar` y mira qué `assert` falla, que te dice en qué etapa estás. Si te atascas, despliega primero la pista de la etapa. La solución completa está al final, pero lo que se aprende aquí está en los casos frontera: dos segmentos que se cruzan, un pad que roza el borde, dos redes que se tocan en una capa y no en la otra.

## Qué vas a construir

Un módulo con siete funciones que, al final, se usan así sobre una placa de prueba de 25 × 15 mm que lleva a propósito un error de cada tipo:

```py
for f in drc(PLACA):
    print(f"{f.tipo:22} ({f.x:5.2f}, {f.y:5.2f})  {f.texto}")
```

```text
annular_width          (18.50, 10.00)  vía 1: anillo de 0.125 mm
clearance              (20.00,  6.00)  U1-1 (SIG) y U1-2 (GND): 0.200 mm en F.Cu
copper_edge_clearance  ( 1.20,  4.00)  J1-1: 0.35 mm al borde
copper_edge_clearance  ( 1.20,  6.54)  J1-2: 0.35 mm al borde
drill_out_of_range     (18.50, 10.00)  vía 1: taladro de 0.25 mm
shorting_items         (11.75,  9.00)  pista 5 tramo 0 (GND) toca pista 7 tramo 0 (SIG) en B.Cu
track_width            (20.00,  4.00)  pista 2 de SIG: 0.20 mm
unconnected_items      ( 1.20,  6.54)  la red GND está en 2 islas
```

Los nombres de los tipos son las claves que usa KiCad 10 en sus informes de DRC y en la lista de severidades del `.kicad_pro` de cada diseño (`books/pcb/designs/led-demo/led-demo.kicad_pro`, sección `rule_severities`). Las reglas por defecto también son las mismas que la API de diseños del libro pone en todas las placas: separación de 0,25 mm, ancho mínimo de 0,25 mm, taladro mínimo de 0,3 mm, anillo mínimo de 0,15 mm y 0,5 mm de cobre al borde.

![Vista en planta de la placa de prueba del proyecto, de 25 por 15 mm. A la izquierda, el conector J1 con un pad cuadrado (J1-1, VCC) y uno redondo (J1-2, GND), los dos a 0,35 mm del borde izquierdo, marcados. Una pista de VCC en la cara superior va de J1-1 a R1-1, baja y recorre la parte inferior de la placa hasta C1-2. R1-2 (SIG) sale por arriba hacia U1-1; el último tramo de esa pista, de 0,2 mm, está marcado como demasiado fino. U1-1 (SIG) y U1-2 (GND) son dos pads rectangulares de 0,6 por 1,5 mm a 0,8 mm de paso, con 0,2 mm entre ellos, marcados como falta de separación. J1-2 baja en diagonal a una vía, de la que sale una pista de masa por la cara inferior hasta una segunda vía junto a C1-1; esa vía tiene 0,5 mm de diámetro y taladro de 0,25 mm, marcada por anillo y taladro. Una pista de SIG por la cara inferior baja desde R1-2 y cruza la pista de masa de esa cara: cortocircuito marcado. U1-2 no tiene ninguna pista: la masa queda en dos islas.](figures/22-test-board.svg "La placa de prueba: un error de cada tipo, con la cara superior en amarillo y la inferior en azul")

## El modelo de la placa

El DRC necesita una descripción de la placa, y en un DRC de verdad sale del fichero `.kicad_pcb` (capítulo 3). Aquí la escribes a mano, con cuatro clases. Este bloque es parte del enunciado: cópialo tal cual al principio de tu módulo.

```python
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Pista:
    red: str
    capa: str            # "F.Cu" o "B.Cu"
    ancho: float         # mm
    puntos: tuple        # ((x, y), (x, y), ...): una polilínea, tramo a tramo


@dataclass(frozen=True)
class Pad:
    ref: str             # "R1-2": referencia y número del pad
    red: str
    x: float
    y: float
    ancho: float
    alto: float
    forma: str = "rect"  # "rect" o "circulo" (con ancho == alto)
    taladro: float = 0.0  # 0 en un pad de montaje superficial

    @property
    def capas(self):
        return ("F.Cu", "B.Cu") if self.taladro else ("F.Cu",)


@dataclass(frozen=True)
class Via:
    red: str
    x: float
    y: float
    diametro: float
    taladro: float


@dataclass(frozen=True)
class Placa:
    contorno: tuple      # (x0, y0, x1, y1): un rectángulo
    pistas: tuple = ()
    pads: tuple = ()
    vias: tuple = ()


@dataclass(frozen=True)
class Reglas:
    separacion: float = 0.25
    ancho_min: float = 0.25
    taladro_min: float = 0.3
    anillo_min: float = 0.15
    borde: float = 0.5


@dataclass(frozen=True)
class Infraccion:
    tipo: str
    texto: str
    x: float
    y: float


@dataclass(frozen=True)
class Cobre:
    capa: str
    red: str
    origen: str          # quién lo ha generado: "R1-2", "vía 0", "pista 3 tramo 1"
    tipo: str            # "capsula" o "rect"
    geo: tuple           # capsula: ((x, y), (x, y), radio); rect: (x0, y0, x1, y1)
```

Las coordenadas van en milímetros, con la Y hacia abajo, como en el editor de placas de KiCad. Hay tres simplificaciones respecto a una placa real, y conviene tenerlas presentes:

- Los pads son rectángulos alineados con los ejes o círculos. Nada de pads girados 45°, ovalados o de forma libre (todos tienen arreglo: «Para ir más allá»).
- No hay zonas de cobre (planos). Un plano es un polígono con agujeros, y la geometría de polígonos es otro proyecto.
- El contorno es un rectángulo.

La clase `Cobre` es la pieza central. Un DRC no razona con pistas y pads, sino con **formas de cobre en una capa**, cada una con su red: una pista de tres puntos son dos formas (una por tramo); un pad pasante son dos (una por cara); una vía, otras dos. Basta con dos tipos de forma:

- La **cápsula**: el conjunto de puntos a una distancia `r` o menos de un segmento. Un tramo de pista de ancho `w` es exactamente una cápsula de radio `w/2`, con los extremos redondeados como los traza KiCad. Un pad redondo o una vía son una cápsula de longitud cero: un círculo.
- El **rectángulo** alineado con los ejes, para los pads rectangulares.

![Tres esquemas de geometría. Arriba, un tramo de pista dibujado como cápsula: el segmento central de A a B y el contorno redondeado a una distancia de medio ancho; la distancia entre dos cápsulas es la distancia entre sus segmentos menos los dos radios. En medio, una cápsula frente a un pad rectangular: la distancia es la del segmento al rectángulo menos el radio, y si el segmento entra en el rectángulo es cero. Abajo, un pad pasante en corte: el diámetro del pad, el taladro en el centro y, a cada lado, el anillo de cobre, que mide la mitad de la diferencia entre el diámetro y el taladro.](figures/22-shapes.svg "Las dos formas del DRC: la cápsula y el rectángulo, y el anillo de un pad pasante")

## Las pruebas

```python
def comprobar(dist_punto_segmento, dist_segmentos, formas, distancia, reglas_simples,
              separaciones, conectividad, drc):
    cerca = math.isclose

    # Etapa 1: distancias entre puntos y segmentos.
    assert cerca(dist_punto_segmento((0, 1), (-1, 0), (1, 0)), 1.0), "la perpendicular"
    assert cerca(dist_punto_segmento((3, 4), (-1, 0), (0, 0)), 5.0), "más allá del extremo"
    assert cerca(dist_punto_segmento((2, 2), (1, 1), (1, 1)), math.sqrt(2)), "segmento de longitud cero"
    assert dist_segmentos((0, 0), (2, 2), (0, 2), (2, 0)) == 0.0, "se cruzan en X"
    assert cerca(dist_segmentos((0, 0), (4, 0), (0, 1), (4, 1)), 1.0), "paralelos"
    assert cerca(dist_segmentos((0, 0), (1, 0), (3, 0), (5, 0)), 2.0), "en la misma recta"
    assert cerca(dist_segmentos((0, 0), (2, 0), (1, 0.5), (1, 3)), 0.5), "en T sin tocarse"

    # Etapa 2: el cobre como formas y la distancia entre formas.
    mini = Placa((0, 0, 10, 10),
                 pistas=(Pista("A", "F.Cu", 0.5, ((1, 1), (5, 1), (5, 5))),),
                 pads=(Pad("P1-1", "B", 8, 1, 1.0, 2.0), Pad("P2-1", "A", 1, 8, 1.6, 1.6, "circulo", 0.8)),
                 vias=(Via("B", 8, 8, 0.8, 0.4),))
    cobres = formas(mini)
    assert len(cobres) == 7, "2 tramos + 1 pad SMD + 2 caras del pad pasante + 2 caras de la vía"
    assert [c.capa for c in cobres].count("B.Cu") == 2, "solo lo pasante está en las dos caras"
    tramo = next(c for c in cobres if c.tipo == "capsula" and c.geo[0] != c.geo[1])
    assert tramo.geo == ((1, 1), (5, 1), 0.25) and tramo.red == "A"
    smd = next(c for c in cobres if c.origen == "P1-1")
    assert smd.tipo == "rect" and smd.geo == (7.5, 0.0, 8.5, 2.0)
    assert cerca(distancia(tramo, smd), 7.5 - 5 - 0.25), "cápsula frente a rectángulo"
    via = next(c for c in cobres if c.origen.startswith("vía") and c.capa == "F.Cu")
    assert cerca(distancia(smd, via), 6.0 - 0.4), "rectángulo frente a círculo"
    otro = Cobre("F.Cu", "C", "x", "rect", (8.0, 1.5, 9.0, 2.5))
    assert distancia(smd, otro) == 0.0 and distancia(otro, smd) == 0.0, "se solapan"
    lejos = Cobre("F.Cu", "C", "x", "rect", (9.5, 4.0, 10.0, 5.0))
    assert cerca(distancia(smd, lejos), math.hypot(1.0, 2.0)), "esquina con esquina"

    # Etapa 3: reglas de un solo objeto.
    r = Reglas()
    mal = Placa((0, 0, 10, 10),
                pistas=(Pista("A", "F.Cu", 0.2, ((2, 2), (6, 2))), Pista("A", "F.Cu", 0.25, ((2, 3), (6, 3)))),
                pads=(Pad("J1-1", "A", 0.8, 5, 1.0, 1.0, "rect", 0.8),),
                vias=(Via("A", 5, 5, 0.6, 0.3), Via("A", 5, 7, 0.5, 0.2)))
    tipos = sorted(f.tipo for f in reglas_simples(mal, r))
    assert tipos.count("track_width") == 1, "0,25 mm justos cumplen la regla"
    assert tipos.count("drill_out_of_range") == 1, "la vía de 0,2 mm"
    assert tipos.count("annular_width") == 1, "J1-1 deja 0,1 mm; las vías, 0,15 mm justos"
    assert tipos.count("copper_edge_clearance") == 1, "J1-1 a 0,3 mm del borde, una sola vez aunque tenga dos caras"
    fuera = Placa((0, 0, 10, 10), pads=(Pad("X-1", "A", 12, 5, 1.0, 1.0),))
    assert [f.tipo for f in reglas_simples(fuera, r)] == ["copper_edge_clearance"], "fuera de la placa"

    # Etapa 4: separaciones entre redes distintas.
    sep = Placa((0, 0, 20, 20), pistas=(
        Pista("A", "F.Cu", 0.5, ((2, 2), (10, 2))),
        Pista("B", "F.Cu", 0.5, ((2, 2.7), (10, 2.7))),     # 0,2 mm de hueco: falta separación
        Pista("C", "F.Cu", 0.5, ((2, 3.45), (10, 3.45))),   # 0,25 mm justos de B: cumple
        Pista("A", "F.Cu", 0.5, ((2, 4.0), (10, 4.0))),     # 0,05 mm de C, misma red que la primera
        Pista("D", "B.Cu", 0.5, ((6, 0), (6, 8))),          # cruza todo, pero en la otra cara
        Pista("E", "F.Cu", 0.5, ((12, 0), (12, 8))),
        Pista("F", "F.Cu", 0.5, ((11, 5), (13, 5)))))       # cruza la de E: cortocircuito
    infr = separaciones(formas(sep), r)
    assert sorted(f.tipo for f in infr) == ["clearance", "clearance", "shorting_items"], infr
    assert any("0.200" in f.texto for f in infr), "el texto dice la distancia con tres decimales"
    assert not any("(D)" in f.texto for f in infr), "las capas distintas no se comparan"

    # Etapa 5: conectividad con unión-búsqueda.
    islas = conectividad(formas(mini))
    assert islas == {"A": 2, "B": 2}, islas
    unida = Placa(mini.contorno, pistas=mini.pistas + (
        Pista("A", "B.Cu", 0.5, ((5, 5), (1, 8))), Pista("B", "F.Cu", 0.5, ((8, 1), (8, 8)))),
        pads=mini.pads, vias=mini.vias + (Via("A", 5, 5, 0.8, 0.4),))
    assert conectividad(formas(unida)) == {"A": 1, "B": 1}, "la vía y el pad pasante unen las caras"
    corto = Placa(unida.contorno, pistas=unida.pistas + (Pista("A", "F.Cu", 0.5, ((5, 5), (8, 8))),),
                  pads=unida.pads, vias=unida.vias)
    assert conectividad(formas(corto)) == {"A": 1, "B": 1}, "un corto une las islas, no las separa"

    # Etapa 6: el informe completo, sobre la placa de prueba y sobre led-demo.
    informe = drc(PLACA)
    assert [f.tipo for f in informe] == [
        "annular_width", "clearance", "copper_edge_clearance", "copper_edge_clearance",
        "drill_out_of_range", "shorting_items", "track_width", "unconnected_items"], informe
    assert all(isinstance(f, Infraccion) for f in informe)
    laxas = Reglas(separacion=0.2, ancho_min=0.2, taladro_min=0.25, anillo_min=0.1, borde=0.3)
    assert [f.tipo for f in drc(PLACA, laxas)] == ["shorting_items", "unconnected_items"], \
        "con reglas más laxas solo quedan los dos errores que no dependen de las reglas"
    demo = drc(LED_DEMO)
    assert [f.tipo for f in demo] == ["unconnected_items"] and "GND" in demo[0].texto, \
        "sin el plano de la cara inferior, la masa de led-demo queda en dos islas"
    return "todas las pruebas superadas"
```

`comprobar` usa dos placas que tienes que copiar también: `PLACA`, la de la figura, y `LED_DEMO`, el diseño `led-demo` del capítulo 3 transcrito a mano desde su `.kicad_pcb` (pads, taladros, pistas y contorno; todo lo que este modelo sabe representar). Las dos van en la sección siguiente.

La última prueba es la más interesante. El DRC de KiCad da cero infracciones en `led-demo`; el tuyo tiene que dar exactamente una, `unconnected_items` en la masa. La diferencia es el plano de masa de la cara inferior, que une el pad 2 de J1 con el pad 1 de D1 y que tu modelo no tiene. Si tu DRC encuentra otra cosa (un anillo, una separación), hay un error en tu código, porque KiCad ya ha comprobado esa placa con las mismas reglas.

## Las placas de prueba

```python
PLACA = Placa(
    contorno=(0, 0, 25, 15),
    pads=(
        Pad("J1-1", "VCC", 1.2, 4, 1.7, 1.7, "rect", 1.0),
        Pad("J1-2", "GND", 1.2, 6.54, 1.7, 1.7, "circulo", 1.0),
        Pad("R1-1", "VCC", 8, 4, 1.6, 1.6, "circulo", 0.8),
        Pad("R1-2", "SIG", 15.62, 4, 1.6, 1.6, "circulo", 0.8),
        Pad("U1-1", "SIG", 20, 6, 0.6, 1.5),
        Pad("U1-2", "GND", 20.8, 6, 0.6, 1.5),
        Pad("C1-1", "GND", 20, 10, 0.8, 0.95),
        Pad("C1-2", "VCC", 21.65, 10, 0.8, 0.95),
    ),
    pistas=(
        Pista("VCC", "F.Cu", 0.5, ((1.2, 4), (8, 4))),
        Pista("SIG", "F.Cu", 0.5, ((15.62, 4), (20, 4))),
        Pista("SIG", "F.Cu", 0.2, ((20, 4), (20, 6))),
        Pista("VCC", "F.Cu", 0.5, ((8, 4), (8, 12), (21.65, 12), (21.65, 10))),
        Pista("GND", "F.Cu", 0.5, ((1.2, 6.54), (5, 9))),
        Pista("GND", "B.Cu", 0.5, ((5, 9), (18.5, 9), (18.5, 10))),
        Pista("GND", "F.Cu", 0.5, ((18.5, 10), (20, 10))),
        Pista("SIG", "B.Cu", 0.5, ((15.62, 4), (15.62, 9.5))),
    ),
    vias=(Via("GND", 5, 9, 0.8, 0.4), Via("GND", 18.5, 10, 0.5, 0.25)),
)

# El diseño led-demo (capítulo 3), leído de books/pcb/designs/led-demo/led-demo.kicad_pcb.
LED_DEMO = Placa(
    contorno=(100, 100, 130, 120),
    pads=(
        Pad("J1-1", "+5V", 104, 108.73, 1.7, 1.7, "rect", 1.0),
        Pad("J1-2", "GND", 104, 111.27, 1.7, 1.7, "circulo", 1.0),
        Pad("R1-1", "+5V", 109, 108.73, 1.6, 1.6, "circulo", 0.8),
        Pad("R1-2", "/LED_A", 116.62, 108.73, 1.6, 1.6, "circulo", 0.8),
        Pad("D1-1", "GND", 124, 108.73, 1.8, 1.8, "rect", 0.9),
        Pad("D1-2", "/LED_A", 121.46, 108.73, 1.8, 1.8, "circulo", 0.9),
    ),
    pistas=(
        Pista("+5V", "F.Cu", 0.5, ((104, 108.73), (109, 108.73))),
        Pista("/LED_A", "F.Cu", 0.5, ((116.62, 108.73), (121.46, 108.73))),
    ),
)
```

Los errores de `PLACA` están puestos a propósito, uno por tipo: J1 demasiado cerca del borde izquierdo; el último tramo de la pista de SIG, de 0,2 mm; U1, una huella de paso fino cuyos pads quedan a 0,2 mm entre sí, menos de lo que pide la regla general; la segunda vía, con 0,5 mm de diámetro y 0,25 mm de taladro; una pista de SIG en la cara inferior que cruza la de masa; y U1-2, que no tiene ninguna pista. Dos cosas que **no** son errores y que tu DRC no debe señalar: la pista de VCC de la cara superior cruza la de masa de la inferior (capas distintas), y la segunda vía de masa queda a 0,2 mm del pad C1-1, que es también de masa (misma red).

## Etapa 1: distancias entre segmentos

Escribe `dist_punto_segmento(p, a, b)`, la distancia del punto `p` al segmento de `a` a `b`, y `dist_segmentos(a, b, c, d)`, la distancia entre el segmento `ab` y el `cd`. Todo lo demás se apoya en estas dos.

Para el punto: proyecta `p` sobre la recta de `a` a `b` y quédate con el punto de la recta más cercano. Si cae fuera del segmento, el más cercano es el extremo. Para dos segmentos: si se cortan, la distancia es cero; si no, el punto más cercano de uno de ellos es siempre uno de sus extremos, así que basta con las cuatro distancias de cada extremo al otro segmento.

<details class="ej" markdown="1">
<summary>Pista: la proyección con el parámetro t</summary>

Un punto del segmento es `a + t·(b − a)` con `t` entre 0 y 1. La proyección de `p` sobre la recta da `t = (p − a)·(b − a) / |b − a|²` (producto escalar entre el cuadrado de la longitud). Recorta `t` al intervalo [0, 1] y calcula la distancia de `p` a ese punto con `math.hypot`. El caso de un segmento de longitud cero (un pad redondo, una vía) da una división por cero: si `|b − a|² == 0`, toma `t = 0` y el segmento es su punto `a`.
</details>

<details class="ej" markdown="1">
<summary>Pista: cuándo se cortan dos segmentos</summary>

Con la **orientación** de tres puntos, el signo del producto vectorial `(b − a) × (c − a)`: positivo si `c` está a la izquierda de la recta `ab`, negativo si a la derecha, cero si los tres están alineados. Los segmentos `ab` y `cd` se cortan si `c` y `d` están a lados distintos de `ab` **y** `a` y `b` a lados distintos de `cd`. Los casos con orientación cero (un extremo justo sobre el otro segmento, o los dos en la misma recta) no hace falta tratarlos aparte: las cuatro distancias extremo-segmento ya dan cero si se tocan. Compara la orientación con un margen pequeño (`1e-9`), no con cero exacto: en coma flotante, tres puntos alineados rara vez dan un cero exacto (capítulo 3 de *Cómo funciona un ordenador*).
</details>

## Etapa 2: el cobre como formas

`formas(placa)` recorre la placa y devuelve una lista de `Cobre`:

- Por cada pista, una cápsula por tramo, de radio `ancho/2`, con `origen` como `"pista 3 tramo 1"` (los índices de la pista en `placa.pistas` y del tramo).
- Por cada pad y cada una de sus capas (`pad.capas`), un rectángulo `(x0, y0, x1, y1)` si es `"rect"`, o una cápsula de longitud cero `((x, y), (x, y), ancho/2)` si es `"circulo"`; `origen` es `pad.ref`.
- Por cada vía, un círculo en `F.Cu` y otro en `B.Cu`, con `origen` `"vía 0"`, `"vía 1"`…

Y `distancia(f, g)`, la distancia entre dos formas de cobre, que es cero (o negativa, en las cápsulas) si se solapan. Hay tres combinaciones:

- Cápsula con cápsula: la distancia entre sus segmentos menos los dos radios.
- Cápsula con rectángulo: la del segmento al rectángulo, menos el radio. El segmento está a distancia cero si alguno de sus extremos está dentro; si no, es la menor de las distancias del segmento a los cuatro lados.
- Rectángulo con rectángulo: el hueco en X y el hueco en Y (cero si se solapan en ese eje) se combinan con Pitágoras.

<details class="ej" markdown="1">
<summary>Pista: por qué cápsulas y no rectángulos girados</summary>

Porque una pista trazada con una herramienta redonda **es** una cápsula: KiCad dibuja cada tramo con los extremos redondeados (como el Gerber, que lo traza con una apertura circular, capítulo 21), y por eso dos tramos que se unen en ángulo no dejan una muesca. Además, la cápsula convierte todas las distancias en distancias entre segmentos, que ya tienes de la etapa 1. Un pad rectangular girado no es una cápsula; para él harían falta polígonos (en «Para ir más allá»).
</details>

<details class="ej" markdown="1">
<summary>Pista: el rectángulo frente al rectángulo</summary>

En X, el hueco entre `[x0, x1]` y `[u0, u1]` es `max(0, u0 − x1, x0 − u1)`: si se solapan, los dos últimos términos son negativos y queda el cero. Igual en Y. Si los dos huecos son positivos, los rectángulos se ven por las esquinas y la distancia es `hypot(hx, hy)`; si uno es cero, es el otro. La misma fórmula cubre los tres casos.
</details>

## Etapa 3: reglas de un solo objeto

`reglas_simples(placa, reglas)` devuelve las infracciones que se ven mirando cada objeto por separado:

- `track_width`: una pista más fina que `reglas.ancho_min`. Posición: su primer punto.
- `drill_out_of_range`: un taladro (de un pad pasante o de una vía) menor que `reglas.taladro_min`.
- `annular_width`: un anillo menor que `reglas.anillo_min`. El anillo es `(d − t)/2`, con `d` el diámetro de la vía o, en un pad, su lado menor.
- `copper_edge_clearance`: una forma de cobre a menos de `reglas.borde` de alguno de los lados del contorno, o con su centro fuera de la placa. Una por objeto, aunque tenga dos caras.

Compara siempre con un margen: un valor exactamente igual a la regla la cumple. Si no, una pista de 0,25 mm justos podría salir como infracción por un error de redondeo en el último decimal.

<details class="ej" markdown="1">
<summary>Pista: la distancia al borde sin código nuevo</summary>

Cada lado del contorno es un segmento, y un segmento es una cápsula de radio cero. Construye un `Cobre` para cada lado y usa tu `distancia`. El caso «fuera de la placa» necesita la comprobación aparte, porque un pad que está entero fuera puede quedar lejos de todos los lados. Para no dar dos veces el mismo pad pasante (una por cara), guarda en un conjunto los `origen` ya señalados.
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué el anillo sale del fabricante y no de la geometría</summary>

El anillo es lo que queda de cobre alrededor del agujero **si el taladro cae en el centro**. La broca nunca cae exactamente en el centro: el fabricante tiene una tolerancia de posición del taladro respecto al cobre, y una del diámetro (el capítulo 21 da las de dos fabricantes). Si el anillo nominal es menor que ese descentrado, el agujero «rompe» el anillo por un lado. Por eso el anillo mínimo es una regla del fabricante, y el DRC solo comprueba que tu diseño deja ese margen.
</details>

## Etapa 4: separaciones entre redes

`separaciones(cobres, reglas)` compara cada pareja de formas de la **misma capa** y de **redes distintas**. Si su distancia es menor que `reglas.separacion`, es una infracción: `shorting_items` si la distancia es cero o negativa (se tocan: un cortocircuito), y `clearance` si no. El texto lleva los dos `origen`, las dos redes, la distancia con tres decimales y la capa, y la posición es el centro de la primera forma.

Con `n` formas hay `n·(n − 1)/2` parejas. La placa de prueba tiene unas treinta formas y son unos cuatrocientos cálculos, nada. Una placa real tiene decenas de miles, y eso ya son cientos de millones: «Para ir más allá» cuenta cómo lo evita un DRC de verdad.

<details class="ej" markdown="1">
<summary>Pista: la misma red no se compara</summary>

Dos formas de la misma red pueden solaparse (un tramo con el siguiente, una pista con su pad) y estar a cualquier distancia: no hay ninguna regla de separación dentro de una red. Por eso la vía de masa a 0,2 mm del pad de masa C1-1 no es una infracción. KiCad sí tiene reglas que miran objetos de la misma red (la distancia entre taladros, `hole_to_hole`, porque dos brocas muy juntas rompen el material entre ellas), pero esa es otra comprobación.
</details>

## Etapa 5: conectividad con unión-búsqueda

`conectividad(cobres)` devuelve un diccionario con el número de **islas** de cobre de cada red: `{"GND": 2, "SIG": 1, ...}`. Una isla es un conjunto de formas que se tocan entre sí, directamente o a través de otras. Una red bien rutada es una sola isla; si tiene dos o más, algo está sin unir (`unconnected_items`).

La herramienta es la **unión-búsqueda**: cada forma empieza siendo su propio grupo, representado por sí misma. `unir(i, j)` junta los grupos de `i` y de `j` haciendo que el representante de uno apunte al del otro; `raiz(i)` sigue los punteros hasta el representante. Dos formas están en la misma isla si tienen la misma raíz. Con eso:

1. Une las formas que tienen el mismo `origen`: las dos caras de un pad pasante o de una vía son el mismo trozo de cobre, unido por el metalizado del agujero.
2. Une cada pareja de formas de la misma capa que se tocan (distancia cero o negativa), **sean de la red que sean**.
3. Para cada red, cuenta las raíces distintas de sus formas.

<details class="ej" markdown="1">
<summary>Pista: por qué unir también las redes distintas</summary>

Porque el cobre no sabe de redes: si una pista de SIG toca una de GND, físicamente son un solo conductor. Si no las unieras, el DRC podría decirte que una red está entera cuando en realidad solo lo está a través del cobre de otra (o al revés). El cortocircuito ya lo ha señalado la etapa 4 como `shorting_items`; la conectividad solo cuenta islas. La última prueba de la etapa 5 comprueba justo eso: un corto entre A y B no les quita ni les pone islas, porque ya estaban enteras.
</details>

<details class="ej" markdown="1">
<summary>Pista: la compresión de caminos</summary>

Si cada `unir` cuelga una raíz de otra sin más, los caminos pueden alargarse y `raiz` volverse lenta. El remedio clásico es la **compresión de caminos**: mientras subes buscando la raíz, haz que cada nodo apunte a su abuelo (`padre[i] = padre[padre[i]]`). Es una línea y deja los árboles casi planos. Con unas decenas de formas no notarás la diferencia, pero es la versión que usan los programas de verdad.
</details>

## Etapa 6: el informe

`drc(placa, reglas=Reglas())` junta todo: las formas, las reglas simples, las separaciones y, por cada red con más de una isla, una infracción `unconnected_items` situada en el primer pad de esa red. Devuelve la lista ordenada por tipo y, dentro de cada tipo, por posición (`x` y luego `y`), para que el resultado no dependa del orden en que recorres la placa.

<details class="ej" markdown="1">
<summary>Pista: por qué ordenar</summary>

Un informe que cambia de orden de una ejecución a otra no se puede comparar con el anterior, y comparar informes es la mitad del trabajo de un DRC: lo que quieres ver después de un cambio es qué infracciones han aparecido o desaparecido. El comprobador de diseños del libro hace lo mismo con el informe de KiCad, y el CI compara los ficheros generados byte a byte (capítulo 3). Ordenar por tipo agrupa además los errores parecidos, que suelen tener la misma causa.
</details>

## Para ir más allá

- **Pads girados y ovalados.** Un pad ovalado es una cápsula (el segmento entre los centros de sus dos semicírculos). Un rectángulo girado es un polígono convexo: la distancia de un segmento a él sale de las distancias a sus cuatro lados más la prueba de «extremo dentro», que con un polígono convexo es mirar que el punto está a la izquierda de todos los lados (la orientación de la etapa 1).
- **Una rejilla espacial.** Divide la placa en celdas de, por ejemplo, 2 mm, y mete cada forma en las celdas que toca su caja envolvente ampliada con la separación. Solo hace falta comparar formas que compartan celda. Con miles de formas, pasa de cientos de millones de comparaciones a unas pocas por forma. KiCad usa un árbol R, la misma idea con celdas que se adaptan a la densidad.
- **Distancia entre taladros y al borde del agujero.** Añade `hole_to_hole` (dos taladros a menos de 0,25 mm, de borde a borde) y `hole_clearance` (cobre de otra red demasiado cerca de un agujero). Necesitas guardar los taladros como círculos aparte del cobre.
- **Leer el `.kicad_pcb`.** Con el lector de S-expressions de `tools/kicad/sexpr.py` (capítulo 3) puedes sacar `PLACA` del fichero en lugar de escribirla a mano: los `segment` son tramos, los `pad` de cada `footprint` hay que llevarlos a coordenadas de la placa con la posición y el giro de la huella, y los `via` son vías. Compara tu informe con el de `kicad-cli pcb drc` sobre la misma placa.
- **Zonas de cobre.** Un plano relleno es un polígono con agujeros. Para la conectividad basta con saber si el centro de un pad cae dentro del polígono relleno de su red (la prueba del rayo: cuenta cuántos lados cruza una semirrecta desde el punto); con eso, tu DRC daría cero infracciones en `led-demo`, como KiCad.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
EPS = 1e-9


def dist_punto_segmento(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def orientacion(a, b, c):
    v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return 0 if abs(v) < EPS else (1 if v > 0 else -1)


def dist_segmentos(a, b, c, d):
    if (orientacion(a, b, c) * orientacion(a, b, d) < 0
            and orientacion(c, d, a) * orientacion(c, d, b) < 0):
        return 0.0
    return min(dist_punto_segmento(a, c, d), dist_punto_segmento(b, c, d),
               dist_punto_segmento(c, a, b), dist_punto_segmento(d, a, b))


def lados(x0, y0, x1, y1):
    esquinas = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [(esquinas[k], esquinas[(k + 1) % 4]) for k in range(4)]


def dentro(p, rect):
    x0, y0, x1, y1 = rect
    return x0 - EPS <= p[0] <= x1 + EPS and y0 - EPS <= p[1] <= y1 + EPS


def centro(f):
    if f.tipo == "rect":
        x0, y0, x1, y1 = f.geo
        return ((x0 + x1) / 2, (y0 + y1) / 2)
    (ax, ay), (bx, by), _ = f.geo
    return ((ax + bx) / 2, (ay + by) / 2)


def distancia(f, g):
    if f.tipo == "rect" and g.tipo == "rect":
        x0, y0, x1, y1 = f.geo
        u0, v0, u1, v1 = g.geo
        return math.hypot(max(0.0, u0 - x1, x0 - u1), max(0.0, v0 - y1, y0 - v1))
    if f.tipo == "rect":
        f, g = g, f
    a, b, r = f.geo
    if g.tipo == "rect":
        if dentro(a, g.geo) or dentro(b, g.geo):
            return -r
        return min(dist_segmentos(a, b, c, d) for c, d in lados(*g.geo)) - r
    c, d, s = g.geo
    return dist_segmentos(a, b, c, d) - r - s


def formas(placa):
    cobres = []
    for i, p in enumerate(placa.pistas):
        for k, (a, b) in enumerate(zip(p.puntos, p.puntos[1:])):
            cobres.append(Cobre(p.capa, p.red, f"pista {i} tramo {k}", "capsula", (a, b, p.ancho / 2)))
    for p in placa.pads:
        if p.forma == "circulo":
            tipo, geo = "capsula", ((p.x, p.y), (p.x, p.y), p.ancho / 2)
        else:
            tipo, geo = "rect", (p.x - p.ancho / 2, p.y - p.alto / 2, p.x + p.ancho / 2, p.y + p.alto / 2)
        cobres += [Cobre(capa, p.red, p.ref, tipo, geo) for capa in p.capas]
    for i, v in enumerate(placa.vias):
        geo = ((v.x, v.y), (v.x, v.y), v.diametro / 2)
        cobres += [Cobre(capa, v.red, f"vía {i}", "capsula", geo) for capa in ("F.Cu", "B.Cu")]
    return cobres


def reglas_simples(placa, reglas):
    out = []
    for i, p in enumerate(placa.pistas):
        if p.ancho < reglas.ancho_min - EPS:
            out.append(Infraccion("track_width", f"pista {i} de {p.red}: {p.ancho:.2f} mm", *p.puntos[0]))
    agujeros = [(p.ref, p.x, p.y, min(p.ancho, p.alto), p.taladro) for p in placa.pads if p.taladro]
    agujeros += [(f"vía {i}", v.x, v.y, v.diametro, v.taladro) for i, v in enumerate(placa.vias)]
    for nombre, x, y, d, t in agujeros:
        if t < reglas.taladro_min - EPS:
            out.append(Infraccion("drill_out_of_range", f"{nombre}: taladro de {t:.2f} mm", x, y))
        if (d - t) / 2 < reglas.anillo_min - EPS:
            out.append(Infraccion("annular_width", f"{nombre}: anillo de {(d - t) / 2:.3f} mm", x, y))
    bordes = [Cobre("", "", "borde", "capsula", (a, b, 0.0)) for a, b in lados(*placa.contorno)]
    vistos = set()
    for f in formas(placa):
        d = min(distancia(f, b) for b in bordes)
        mal = d < reglas.borde - EPS or not dentro(centro(f), placa.contorno)
        if mal and f.origen not in vistos:
            vistos.add(f.origen)
            out.append(Infraccion("copper_edge_clearance", f"{f.origen}: {d:.2f} mm al borde", *centro(f)))
    return out


def separaciones(cobres, reglas):
    out = []
    for i, f in enumerate(cobres):
        for g in cobres[i + 1:]:
            if f.capa != g.capa or f.red == g.red:
                continue
            d = distancia(f, g)
            if d <= EPS:
                texto = f"{f.origen} ({f.red}) toca {g.origen} ({g.red}) en {f.capa}"
                out.append(Infraccion("shorting_items", texto, *centro(f)))
            elif d < reglas.separacion - EPS:
                texto = f"{f.origen} ({f.red}) y {g.origen} ({g.red}): {d:.3f} mm en {f.capa}"
                out.append(Infraccion("clearance", texto, *centro(f)))
    return out


class UnionBusqueda:
    def __init__(self, n):
        self.padre = list(range(n))

    def raiz(self, i):
        while self.padre[i] != i:
            self.padre[i] = self.padre[self.padre[i]]   # compresión de caminos
            i = self.padre[i]
        return i

    def unir(self, i, j):
        self.padre[self.raiz(i)] = self.raiz(j)


def conectividad(cobres):
    ub = UnionBusqueda(len(cobres))
    primero = {}
    for i, f in enumerate(cobres):
        ub.unir(i, primero.setdefault(f.origen, i))
    for i, f in enumerate(cobres):
        for j in range(i + 1, len(cobres)):
            if f.capa == cobres[j].capa and distancia(f, cobres[j]) <= EPS:
                ub.unir(i, j)
    islas = {}
    for i, f in enumerate(cobres):
        islas.setdefault(f.red, set()).add(ub.raiz(i))
    return {red: len(raices) for red, raices in sorted(islas.items())}


def drc(placa, reglas=Reglas()):
    cobres = formas(placa)
    out = reglas_simples(placa, reglas) + separaciones(cobres, reglas)
    for red, n in conectividad(cobres).items():
        if n > 1:
            pad = next(p for p in placa.pads if p.red == red)
            out.append(Infraccion("unconnected_items", f"la red {red} está en {n} islas", pad.x, pad.y))
    return sorted(out, key=lambda f: (f.tipo, f.x, f.y))


print(conectividad(formas(PLACA)))  # => {'GND': 2, 'SIG': 1, 'VCC': 1}
print(drc(LED_DEMO)[0].texto)  # => la red GND está en 2 islas
print(comprobar(dist_punto_segmento, dist_segmentos, formas, distancia, reglas_simples, separaciones, conectividad, drc))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **Todo es una distancia entre segmentos.** Pistas, pads redondos, vías y lados del contorno son cápsulas, y la distancia entre cápsulas es la de sus segmentos menos los radios. Solo los pads rectangulares necesitan el caso aparte. Escoger bien la representación ha reducido el DRC a una función de seis líneas.
- **El margen `EPS`.** Aparece en cuatro sitios: en la orientación (tres puntos casi alineados), en «dentro del rectángulo», en las comparaciones con las reglas y en «se tocan». Sin él, la pista de 0,25 mm justos o la separación de 0,25 mm justos de la etapa 4 saldrían como infracciones según cómo redondee el último bit. KiCad trabaja en enteros (nanómetros) precisamente para no tener este problema en sus coordenadas; aun así, aproxima los arcos con segmentos con un error máximo que se configura en las reglas (`max_error`, 0,005 mm en los diseños del libro).
- **Las islas y los cortos son independientes.** La etapa 4 dice qué redes se tocan; la 5, cuántos trozos tiene cada una. En la placa de prueba, el cortocircuito une SIG y GND en un solo conductor, y aun así GND tiene dos islas, porque U1-2 no toca nada. Un DRC que confundiera las dos cosas no vería la isla.
- **`led-demo` como referencia.** Que tu DRC dé exactamente `unconnected_items` en GND, y nada más, sobre una placa que KiCad ha dado por buena con las mismas reglas es una prueba fuerte: si tu cálculo de anillos, bordes o separaciones tuviera un error, aparecería ahí. La isla que falta es el plano: los dos pads de masa están unidos por la zona de la cara inferior, que el modelo no representa.
- **La huella que incumple la regla general.** U1 tiene los pads a 0,2 mm, y la regla de la placa pide 0,25. No es un error del rutado, sino de la regla: una huella de paso fino necesita una separación menor (que el fabricante pueda hacer, capítulo 21) y KiCad permite reglas por zona, por red o por huella para eso. Bajar la regla de toda la placa a 0,2 mm para que desaparezca el aviso sería renunciar al margen en todas las demás pistas.
- **Lo que falta.** Un DRC real comprueba además la serigrafía sobre los pads, la máscara entre pads (`solder_mask_bridge`), los taladros entre sí, el cobre que queda aislado sin red (`isolated_copper`), las vías y pistas que no llegan a ninguna parte (`via_dangling`, `track_dangling`) y la paridad con el esquema. Todas son variaciones de lo que has escrito: formas, distancias e islas.
</details>
