# Proyecto: un alimentador con fotovoltaica

Una empresa pide conectar una planta fotovoltaica al final del alimentador de 20 kV de referencia, en B6. La distribuidora tiene que contestar cuánta potencia admite el punto y con qué condiciones, y la respuesta no sale de una sola cuenta: depende de cuánto sube la tensión con poca carga, de cuánta corriente aguanta cada tramo, de cuánto salta la tensión si la planta se desconecta de golpe y de qué les pasa a las protecciones con una fuente nueva aguas abajo. Ese estudio de **capacidad de acogida** es el que hay detrás de cada solicitud de acceso y conexión de las colas que salen en las noticias, y en este proyecto lo haces entero.

Al terminar tendrás unas 120 líneas de Python con la biblioteca estándar: un flujo de cargas por **barrido directo-inverso**, el método propio de las redes radiales, que reproduce a pandapower en la cuarta cifra; un estudio de un día con perfiles horarios; la capacidad de acogida por cuatro criterios; el efecto de la planta en las corrientes de falta, a la vista con la IEC 60909, y dos medidas para acoger más. Repasa el modelo del transformador con tomas (capítulo 7), el flujo de cargas (capítulos 8 y 9), la caída de tensión y la reactiva (capítulos 2 y 11), la IEC 60909 (capítulo 16), los relés del alimentador (capítulo 17) y los inversores y su corriente de falta (capítulo 25). Los criterios de la CNMC y del RD 1955/2000 están en el capítulo 26.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Las pruebas comparan cada etapa con pandapower; si una falla, imprime tu número y el suyo en el caso más sencillo (sin fotovoltaica) y busca la diferencia en un solo elemento: el transformador, un tramo o la carga. Las pistas plegadas explican el porqué, no dan el código. Y no copies `alimentador()` del capítulo 26 en tu solución: el barrido tiene que construir el modelo a partir de los datos, no de pandapower.

## Qué vas a construir

Cuatro funciones. `barrido` resuelve el flujo de cargas del alimentador con una planta de `p_fv` MW (y `q_fv` Mvar) en un nudo, la carga escalada y la toma del transformador que se le diga. `dia` lo repite con los perfiles de un día. `acogida` busca, para cada criterio, la potencia máxima que admite B6. `falta` calcula la corriente de cortocircuito trifásico con la planta y la que pasa por la cabecera. Así se usan:

```py
v, perdidas_kw, i_ka = barrido(4.0)              # 4 MW en B6, carga al 100 %, toma 0
print(round(v[6], 4))                            # 1.0184
v_max, v_min, energia_kwh = dia(4.0)             # un día con 4 MW de pico
print(acogida())                                 # {'tension': 8.06, 'termica': 11.47, ...}
print(acogida(q_por_p=0.3))                      # la planta absorbe reactiva
i_falta, i_cabecera = falta(4.0, 3, 6)           # 4 MW en B3, falta trifásica en B6
```

![Esquema unifilar vertical del alimentador del proyecto. Arriba, la red de 132 kV y el transformador de 132/20 kV y 40 MVA, con tomas en el lado de 132 kV de ±10 escalones del 1 %; debajo, la barra B0, de la que sale el alimentador por el relé R1. Siguen los nudos B1 a B6, separados por tramos de 2 km, cada uno con su carga. En B3 cuelga un inversor fotovoltaico rotulado «FV en B3 (etapa 4)», y a la derecha de B3 una nota dice que R2 está a la salida hacia B4. En B6, resaltado, cuelga otro inversor rotulado «FV en B6: P y Q = −0,3·P», con la nota «punto de conexión: ΔV ≤ 3 % y U ≤ 1,07».](figures/28-feeder-pv.svg "El alimentador del proyecto: la planta en B6 para la capacidad de acogida y en B3 para las protecciones")

## Las pruebas

Las pruebas construyen el alimentador de referencia en pandapower (con el neutro de 20 kV a tierra por 25,4 Ω del capítulo 15 y `tap_changer_type="Ratio"`, sin el que las tomas no hacen nada: es la avería del capítulo 7) y comparan con él cada etapa. La planta es un generador estático con factor de potencia unidad salvo que se dé `q_fv`, con `k=1.1`: aporta a las faltas 1,1 veces su corriente nominal, como fuente de corriente (capítulo 25). También definen los perfiles del día, que son **sintéticos**: la carga es el 50 % de la máxima por la noche, sube algo a mediodía y tiene la punta a las 20:30; la fotovoltaica sigue una campana entre las 7:00 y las 20:00, de un día de verano despejado. Valen para el ejercicio, no como datos de una red real.

```python
import math
import warnings
warnings.filterwarnings("ignore")
import pandapower as pp
import pandapower.shortcircuit as sc

HORAS = [h + 0.5 for h in range(24)]          # el centro de cada hora


def carga(h):
    """Fracción de la carga máxima a la hora h (perfil sintético)."""
    return min(1.0, 0.5 + 0.2 * math.exp(-((h - 13) / 3) ** 2) + 0.45 * math.exp(-((h - 20.5) / 2) ** 2))


def sol(h):
    """Fracción del pico de la fotovoltaica a la hora h (perfil sintético)."""
    return max(0.0, math.sin(math.pi * (h - 7) / 13)) ** 1.5 if 7 < h < 20 else 0.0


def comprobar(barrido, dia, acogida, falta):
    def red(p_fv=0.0, escala=1.0, toma=0, q_fv=0.0, nudo_fv=6):
        net = pp.create_empty_network(sn_mva=10, f_hz=50)
        at = pp.create_bus(net, 132, name="AT")
        b = [pp.create_bus(net, 20, name=f"B{k}") for k in range(7)]
        pp.create_ext_grid(net, at, vm_pu=1.0, s_sc_max_mva=3000, rx_max=0.1, s_sc_min_mva=2000,
                           rx_min=0.1, x0x_max=1.0, r0x0_max=0.1, x0x_min=1.0, r0x0_min=0.1)
        pp.create_transformer_from_parameters(
            net, at, b[0], sn_mva=40, vn_hv_kv=132, vn_lv_kv=20, vk_percent=12, vkr_percent=0.4,
            pfe_kw=20, i0_percent=0.1, shift_degree=330, vector_group="Dyn", tap_side="hv",
            tap_changer_type="Ratio", tap_neutral=0, tap_min=-10, tap_max=10, tap_step_percent=1.0,
            tap_pos=toma, vk0_percent=12, vkr0_percent=0.4, mag0_percent=100, mag0_rx=0,
            si0_hv_partial=0.9, xn_ohm=25.4)
        for k in range(1, 7):
            pp.create_line_from_parameters(net, b[k - 1], b[k], 2.0, r_ohm_per_km=0.35,
                                           x_ohm_per_km=0.38, c_nf_per_km=10, max_i_ka=0.3,
                                           r0_ohm_per_km=0.5, x0_ohm_per_km=1.5, c0_nf_per_km=5,
                                           endtemp_degree=80)
            pp.create_load(net, b[k], p_mw=0.4 * escala, q_mvar=0.13 * escala)
        if p_fv:
            pp.create_sgen(net, b[nudo_fv], p_mw=p_fv, q_mvar=q_fv, sn_mva=p_fv, k=1.1,
                           generator_type="current_source")
        return net

    def flujo(**datos):
        net = red(**datos)
        pp.runpp(net, numba=False)
        return net

    # Etapa 1: el barrido reproduce el flujo de cargas
    casos = [{}, {"p_fv": 4.0}, {"p_fv": 4.0, "escala": 0.2}, {"p_fv": 4.0, "toma": 2},
             {"p_fv": 4.0, "q_fv": -1.2}, {"p_fv": 3.0, "nudo_fv": 3}]
    for datos in casos:
        v, perdidas, i_ka = barrido(**datos)
        net = flujo(**datos)
        assert len(v) == 7 and len(i_ka) == 6, datos
        assert all(abs(a - b) < 2e-4 for a, b in zip(v, net.res_bus.vm_pu.iloc[1:])), datos
        total = 1000 * (net.res_line.pl_mw.sum() + net.res_trafo.pl_mw.sum())
        assert abs(perdidas - total) < 0.5, datos
        assert all(abs(a - b) < 1e-3 for a, b in zip(i_ka, net.res_line.i_ka)), datos

    # Etapa 2: un día con perfiles
    for pico in (0.0, 4.0):
        horas = [flujo(p_fv=pico * sol(h), escala=carga(h)) for h in HORAS]
        v_max, v_min, energia = dia(pico)
        assert abs(v_max - max(n.res_bus.vm_pu.iloc[1:].max() for n in horas)) < 2e-4
        assert abs(v_min - min(n.res_bus.vm_pu.iloc[1:].min() for n in horas)) < 2e-4
        reales = sum(n.res_line.pl_mw.sum() + n.res_trafo.pl_mw.sum() for n in horas) * 1000
        assert abs(energia - reales) < 5, pico

    # Etapa 3: capacidad de acogida en B6, con la carga mínima (20 %) y la máxima
    lim = acogida()
    assert set(lim) == {"tension", "termica", "cabecera", "variacion"}
    net = flujo(p_fv=lim["tension"], escala=0.2)
    assert abs(net.res_bus.vm_pu.iloc[1:].max() - 1.07) < 5e-4
    net = flujo(p_fv=lim["termica"], escala=0.2)
    assert abs(net.res_line.i_ka.max() - 0.3) < 1e-3
    net = flujo(p_fv=lim["cabecera"], escala=0.2)
    assert abs(net.res_line.i_ka.iloc[0] - 0.7 * 0.3) < 1e-3
    saltos = []
    for escala in (0.2, 1.0):
        con = flujo(p_fv=lim["variacion"], escala=escala).res_bus.vm_pu.iloc[7]
        sin = flujo(escala=escala).res_bus.vm_pu.iloc[7]
        saltos.append(abs(con - sin) / sin)
    assert abs(max(saltos) - 0.03) < 5e-4
    assert min(lim.values()) == lim["variacion"]

    # Etapa 4: corrientes de falta con la planta, frente a la IEC 60909 de pandapower
    for p_fv, nudo_fv, nudo_falta in [(4.0, 3, 6), (4.0, 2, 5), (4.0, 6, 4), (0.0, 6, 6)]:
        i_falta, i_cabecera = falta(p_fv, nudo_fv, nudo_falta)
        net = red(p_fv=p_fv, nudo_fv=nudo_fv)
        sc.calc_sc(net, case="max", bus=nudo_falta + 1, branch_results=True)
        assert abs(i_falta / net.res_bus_sc.ikss_ka.iloc[0] - 1) < 0.01, (nudo_fv, nudo_falta)
        assert abs(i_cabecera / net.res_line_sc.ikss_ka.iloc[0] - 1) < 0.01, (nudo_fv, nudo_falta)

    # Etapa 5: las medidas suben la capacidad de acogida
    con_q, con_toma = acogida(q_por_p=0.3), acogida(toma=2)
    assert min(con_q.values()) > 1.5 * min(lim.values())
    assert con_toma["tension"] > lim["tension"] + 1
    assert con_q["cabecera"] < lim["cabecera"]
    return "todas las pruebas superadas"
```

## Etapa 1: el flujo de cargas por barrido

Escribe `barrido(p_fv=0.0, escala=1.0, toma=0, q_fv=0.0, nudo_fv=6)`, que devuelve tres cosas: la lista de las siete tensiones de B0 a B6, en p.u. de 20 kV; las pérdidas totales en kW (tramos y transformador, incluido el hierro), y la lista de las seis corrientes de los tramos, en kA, de B0–B1 a B5–B6.

Newton-Raphson (capítulo 9) sirve para cualquier red, pero en una red **radial** hay un método más sencillo: el **barrido directo-inverso**. Supón unas tensiones (todas iguales a la de la fuente, para empezar). Con ellas calcula la corriente que cada nudo inyecta o consume. Recorre la red **hacia arriba**, de B6 a B0, sumando corrientes: la del tramo que llega a Bk es la de Bk más la de todos los nudos de aguas abajo. Luego recorre la red **hacia abajo** restando caídas de tensión: Bk vale lo que Bk−1 menos la impedancia del tramo por su corriente. Con las tensiones nuevas, repite hasta que no cambien.

Los datos son los del alimentador de referencia (capítulo 17): red de 132 kV a 1 p.u. (en el flujo de cargas, pandapower la trata como fuente ideal: su potencia de cortocircuito solo cuenta en las faltas); transformador de 40 MVA con vk 12 %, vkr 0,4 %, 20 kW de pérdidas en el hierro e i0 0,1 %, tomas del 1 % en el lado de 132 kV; seis tramos de 2 km con r = 0,35 Ω/km, x = 0,38 Ω/km y c = 10 nF/km; 0,4 MW y 0,13 Mvar de carga en cada nudo de B1 a B6, de potencia constante.

<details class="ej" markdown="1">
<summary>Pista: el modelo en p.u.</summary>

Trabaja en p.u. con 10 MVA y 20 kV de base (la impedancia base es 40 Ω). La impedancia del transformador, referida a 20 kV, es vk·20²/40 Ω, con la parte resistiva de vkr; la rama del hierro es una admitancia en paralelo con g = pfe/S_base y |y| = i0·S_n/S_base, inductiva. pandapower la reparte a los dos lados de la impedancia (modelo en T); ponerla entera en B0 cambia las tensiones en menos de una diezmilésima, que es lo que pide la prueba. La capacidad de cada tramo, como en el modelo en π (capítulo 6): la mitad en cada extremo. Así, B0 lleva la mitad de la del primer tramo, B1 a B5 la de un tramo entero, y B6 la mitad.
</details>

<details class="ej" markdown="1">
<summary>Pista: las tomas</summary>

Con la toma en el lado de alta, la relación de transformación pasa a ser (132·(1 + 0,01·toma))/20: subir la toma pone más espiras en alta y **baja** la tensión de 20 kV. En el barrido basta con empezar el recorrido hacia abajo en 1/(1 + 0,01·toma) en lugar de en 1, antes de restar la caída en el transformador. Es la convención de pandapower con `tap_side="hv"`; si la tuya va al revés, la prueba con `toma=2` falla por unos 0,04 p.u.
</details>

<details class="ej" markdown="1">
<summary>Pista: el signo de las corrientes</summary>

Elige una convención y no la cambies: por ejemplo, la corriente del tramo que llega a Bk, positiva hacia abajo. Un nudo con carga consume conj(S/V) y su capacidad inyecta (la corriente de un condensador adelanta), así que el nudo pide al tramo conj(S_carga/V) − y·V. Con la planta, S del nudo es la carga menos la generación. Si la planta es mayor que la carga de aguas abajo, la corriente del tramo sale negativa (en fase, al revés): el módulo es la corriente que hay que comparar con 0,3 kA, sea cual sea su sentido.
</details>

## Etapa 2: un día de perfiles

Escribe `dia(pico_mw)`, que resuelve el alimentador en cada una de las 24 horas de `HORAS`, con la fotovoltaica en B6 a `pico_mw · sol(h)` y la carga escalada por `carga(h)`, y devuelve la tensión máxima y la mínima de todos los nudos y horas, y la energía perdida en el día, en kWh.

Es el **flujo de cargas con perfiles** (en inglés, *quasi-static time series*), la forma habitual de estudiar una red con renovables: un caso de punta y otro de valle esconden lo que pasa en las horas intermedias. En la práctica se hace con un año entero, cuarto de hora a cuarto de hora, y con perfiles medidos; aquí basta un día sintético para ver el mecanismo.

![Gráfica de la tensión en B6 a lo largo de un día, de 0 a 24 h, entre 0,96 y 1,04 p.u., con las horas de sol sombreadas de 7 a 20 h. Sin fotovoltaica, la curva negra está en 0,989 de madrugada, baja suave hasta 0,984 a mediodía y tiene un mínimo de 0,978 hacia las 20:30, en la punta de la carga. Con 4 MW de pico en B6, la curva azul coincide con la negra de noche y sube durante el día hasta un máximo de 1,025 hacia las 13:30, para volver a juntarse con la negra al ponerse el sol. Un rótulo recuerda que la carga es del 50 % de noche, con la punta a las 20:30.](figures/28-daily-profile.svg "Un día del alimentador: la fotovoltaica sube la tensión justo cuando la carga no la baja")

<details class="ej" markdown="1">
<summary>Pista: energía con pasos de una hora</summary>

Si las pérdidas de cada hora se calculan en el centro de la hora y se suponen constantes durante ella, la energía del día es la suma de las 24 potencias en kW, multiplicada por una hora: el resultado ya está en kWh. Es la regla del punto medio; con perfiles de cuarto de hora, la suma se multiplica por 0,25.
</details>

## Etapa 3: la capacidad de acogida

Escribe `acogida(q_por_p=0.0, toma=0)`, que devuelve un diccionario con la potencia máxima que admite B6 según cada criterio, en MW, con la planta absorbiendo `q_por_p` veces su potencia activa en reactiva (q_fv = −q_por_p·p_fv) y la toma dada:

- `"tension"`: ningún nudo por encima de 1,07 p.u. con la carga mínima, el 20 % de la máxima. El ±7 % de la tensión declarada del RD 1955/2000 (capítulo 26), aplicado aquí, por simplificar, en la media tensión.
- `"termica"`: ningún tramo por encima de su corriente máxima, 0,3 kA, con la carga mínima.
- `"cabecera"`: la corriente del primer tramo, por debajo del 70 % de la máxima con la carga mínima: el criterio de la CNMC para la red de menos de 36 kV (capítulo 26).
- `"variacion"`: si la planta se desconecta de golpe, la tensión de B6 no cambia más del 3 %, ni con la carga mínima ni con la máxima: el otro criterio de la CNMC para menos de 36 kV.

La capacidad de acogida del nudo es el mínimo de los cuatro, y la prueba exige que sea el de la variación brusca.

![Gráfica de la fracción de cada límite que consume la fotovoltaica en B6 frente a su potencia, de 0 a 12 MW. Una línea horizontal discontinua en 1 marca cada límite. La curva de la variación brusca de tensión, en azul, es la más empinada: corta el 1 en 2,76 MW y llega a 2 hacia los 6 MW. Las de la tensión máxima (1,07 p.u.) y de la corriente de cabecera (70 % de 0,3 kA) van casi juntas y cortan el 1 en 8,06 y 8,28 MW. La del tramo B5–B6 (0,3 kA) es la más plana y corta el 1 en 11,47 MW. Las curvas de corriente no empiezan en cero: sin planta, los tramos ya llevan la corriente de la carga, que la planta primero anula y luego invierte.](figures/28-hosting.svg "La capacidad de acogida es el primer límite que se cruza: aquí, la variación brusca de tensión")

<details class="ej" markdown="1">
<summary>Pista: bisección sobre la potencia</summary>

Cada criterio es una pregunta de sí o no para una potencia dada («¿cumple con p MW?»), y la respuesta pasa de sí a no una sola vez al subir p. Es lo que necesita la bisección (la del capítulo 27 buscaba λ): parte de 0 MW, que cumple, y de un valor que no cumpla, como 15 MW, y parte el intervalo por la mitad 40 veces. Escribe una función `biseccion(cumple)` y pásale cada criterio como una función de p. Si un criterio no se incumple ni con 15 MW, la bisección devuelve 15: quiere decir «no limita en el rango estudiado».
</details>

<details class="ej" markdown="1">
<summary>Pista: por qué la variación brusca es la más restrictiva</summary>

Con la aproximación del capítulo 2, el salto de tensión al perder la planta es ΔV ≈ (R·P + X·Q)/V², con R y X las de todo el camino desde la fuente. Aquí R y X son parecidas (0,35 y 0,38 Ω/km en los tramos), así que la potencia activa pesa tanto como la reactiva, y 12 km de línea son mucha resistencia. La subida de tensión con poca carga es la misma cuenta, pero contra un margen de un 7 % (menos lo que la carga ya baja), no de un 3 %. Por eso las redes rurales largas se llenan antes por la variación brusca que por la tensión estacionaria.
</details>

## Etapa 4: la fotovoltaica y las protecciones

Escribe `falta(p_fv, nudo_fv, nudo_falta, k=1.1)`, que devuelve la corriente de cortocircuito trifásico inicial en `nudo_falta`, en kA, con una planta de `p_fv` MW en `nudo_fv` que aporta k veces su corriente nominal, y la corriente que pasa por el primer tramo, el del relé R1 de cabecera. Hazlo a la vista con el método de la IEC 60909 del capítulo 16: caso máximo, c = 1,1; la red de 132 kV como una impedancia de c·Un²/S''k con R/X = 0,1 (referida a 20 kV); el transformador con su factor de corrección KT; los tramos con su resistencia a 20 °C.

Los relés del capítulo 17 se ajustaron sin generación en el alimentador. Con la planta aparecen dos efectos. Una planta **entre** el relé y la falta aporta corriente a la falta, pero esa corriente no pasa por el relé, y además le **quita** parte de la suya: es el **cegado** de la protección (en inglés, *blinding*). Y una planta **detrás** de una falta alimenta la falta en sentido contrario por los relés que haya entre las dos; si esa corriente supera el arranque de un relé no direccional, este dispara por una falta que no es suya (**disparo por simpatía**).

<details class="ej" markdown="1">
<summary>Pista: superposición con una fuente de corriente</summary>

La IEC 60909 trata el inversor como una fuente de corriente de valor k·I_n, y pandapower la suma en fase con la corriente que da la red sola. Resuelve dos circuitos y súmalos. Con la red sola: I_red = c·Un/(√3·|Z_f|), con Z_f la impedancia desde la fuente hasta la falta. Con la planta sola (la fuente de tensión en cortocircuito y el punto de falta a tierra), la corriente de la planta se reparte entre dos caminos: hacia la falta y hacia la fuente, en proporción inversa a sus impedancias. Si la planta está en el nudo m, antes de la falta, la fracción que vuelve por la cabecera es (Z_f − Z_m)/Z_f, y la falta recibe I_red + I_fv·Z_m/Z_f. Si está después de la falta, toda su corriente va a la falta y la cabecera no se entera. Los cocientes de impedancias son complejos: haz la suma con complejos y toma el módulo al final.
</details>

<details class="ej" markdown="1">
<summary>Pista: el factor KT</summary>

La IEC 60909 corrige la impedancia de los transformadores de red con KT = 0,95·c_max/(1 + 0,6·x_T), con x_T la reactancia relativa del transformador (capítulo 16). Sin él, las corrientes salen alrededor de un 1 % más bajas que las de pandapower, justo en el límite de la prueba. La impedancia de la red de 132 kV, referida a 20 kV, es c·20²/3000 Ω: el cuadrado de la relación de transformación se simplifica.
</details>

## Etapa 5: medidas para acoger más

Con las funciones de la etapa 3, prueba dos medidas y compara:

- **La planta absorbe reactiva**: `acogida(q_por_p=0.3)`. Es el límite del diagrama de capacidad de la Orden TED/749/2020 para parques de menos de 15 MW, Q/Pmax entre −0,3 y +0,3 (capítulo 25). Absorber reactiva baja la tensión, porque X·Q va en contra de R·P, y también reduce el salto al desconectarse, porque la planta se lleva las dos cosas a la vez.
- **Bajar la tensión de la subestación con las tomas**: `acogida(toma=2)`. La tensión de B0 baja un 2 % y deja más margen hasta 1,07.

La prueba exige que la reactiva suba la capacidad de acogida al menos un 50 %, que la toma suba más de 1 MW el criterio de tensión y que el de cabecera **baje** con la reactiva.

<details class="ej" markdown="1">
<summary>Pista: por qué cada medida ataca un límite distinto</summary>

Las tomas mueven toda la curva de tensión hacia abajo, con y sin planta, así que no cambian el **salto** que da la tensión al perderla: no sirven para el criterio de la variación brusca, solo para el de tensión máxima. Y bajar la tensión tiene un coste: la carga de la noche, sin sol, sigue necesitando que el final del alimentador no baje de lo admisible. La reactiva sí reduce el salto, pero aumenta la corriente aparente (la planta mueve S = P·√(1 + 0,3²)), y por eso el criterio de cabecera empeora un poco.
</details>

## Para ir más allá

- **Control Q(V)**: en lugar de un Q fijo, que la planta absorba reactiva solo cuando la tensión de su nudo pase de un umbral (una recta con banda muerta, como las que pueden pedir los gestores de red). Es un lazo: el Q depende de la V que resulta del barrido con ese Q. Resuélvelo iterando y compara la energía de reactiva absorbida en el día con la del Q fijo.
- **Varias plantas**: la capacidad de acogida de un nudo depende de lo que ya hay conectado en los demás. Reparte 3 MW en B3 y busca la nueva capacidad de B6.
- **Limitación de vertidos**: con un sistema que recorte la producción en las pocas horas en que se incumpliría un límite, la planta puede ser mayor. Calcula cuánta energía se perdería en el día con 5 MW y un recorte a lo que admita la tensión.
- **Faltas bifásicas**: la sensibilidad de los relés del capítulo 17 se ajustó con la falta bifásica mínima. Rehaz la etapa 4 con ella y con el caso mínimo de la red.
- **Un año**: sustituye los perfiles sintéticos por perfiles de cuarto de hora de todo un año (por ejemplo, curvas de carga tipo y de producción publicadas) y cuenta las horas en que se incumple cada criterio.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
SB, VB = 10.0, 20.0                                     # MVA y kV de base
ZB = VB**2 / SB
Z_TRAFO = complex(0.004, math.sqrt(0.12**2 - 0.004**2)) * VB**2 / 40 / ZB
Y_HIERRO = complex(0.020, -math.sqrt((0.001 * 40) ** 2 - 0.020**2)) / SB
Z_TRAMO = complex(0.35, 0.38) * 2 / ZB
Y_TRAMO = 2j * math.pi * 50 * 10e-9 * 2 * ZB
CARGA = complex(0.4, 0.13)                              # MVA por nudo, de B1 a B6
I_MAX = 0.3                                             # kA de cada tramo


def barrido(p_fv=0.0, escala=1.0, toma=0, q_fv=0.0, nudo_fv=6):
    s = [0j] + [-CARGA * escala / SB] * 6
    s[nudo_fv] += complex(p_fv, q_fv) / SB
    y = [Y_HIERRO + Y_TRAMO / 2] + [Y_TRAMO] * 5 + [Y_TRAMO / 2]
    e = 1 / (1 + 0.01 * toma)                           # B0 en vacío, con la toma en alta
    v = [complex(e)] * 7
    for _ in range(100):
        i_rama, suma = [0j] * 7, 0j                     # i_rama[k]: corriente que llega a Bk
        for k in reversed(range(7)):
            suma += y[k] * v[k] - (s[k] / v[k]).conjugate()
            i_rama[k] = suma
        nueva = [e - Z_TRAFO * i_rama[0]]
        for k in range(1, 7):
            nueva.append(nueva[-1] - Z_TRAMO * i_rama[k])
        cambio, v = max(abs(a - b) for a, b in zip(nueva, v)), nueva
        if cambio < 1e-10:
            break
    perdidas = (sum(abs(i) ** 2 for i in i_rama[1:]) * Z_TRAMO.real
                + abs(i_rama[0]) ** 2 * Z_TRAFO.real + abs(v[0]) ** 2 * Y_HIERRO.real)
    i_ka = [abs(i) * SB / (math.sqrt(3) * VB) for i in i_rama[1:]]
    return [abs(x) for x in v], perdidas * SB * 1000, i_ka


def dia(pico_mw):
    horas = [barrido(pico_mw * sol(h), escala=carga(h)) for h in HORAS]
    return (max(max(v) for v, _, _ in horas), min(min(v) for v, _, _ in horas),
            sum(perdidas for _, perdidas, _ in horas))


def biseccion(cumple, hasta=15.0):
    bajo, alto = 0.0, hasta
    for _ in range(40):
        medio = (bajo + alto) / 2
        bajo, alto = (medio, alto) if cumple(medio) else (bajo, medio)
    return bajo


def acogida(q_por_p=0.0, toma=0):
    def red(p, escala=0.2):
        return barrido(p, escala, toma, -q_por_p * p)

    def salto(p, escala):
        con, sin = red(p, escala)[0][6], barrido(0.0, escala, toma)[0][6]
        return abs(con - sin) / sin

    return {
        "tension": biseccion(lambda p: max(red(p)[0]) <= 1.07),
        "termica": biseccion(lambda p: max(red(p)[2]) <= I_MAX),
        "cabecera": biseccion(lambda p: red(p)[2][0] <= 0.7 * I_MAX),
        "variacion": biseccion(lambda p: max(salto(p, 0.2), salto(p, 1.0)) <= 0.03),
    }


C_MAX = 1.1
X_RED = C_MAX * 20**2 / 3000 / math.sqrt(1.01)          # red de 132 kV vista en 20 kV, Ω
X_T = math.sqrt(0.12**2 - 0.004**2)
K_T = 0.95 * C_MAX / (1 + 0.6 * X_T)                    # corrección de la IEC 60909
Z_FUENTE = complex(0.1 * X_RED, X_RED) + complex(0.004, X_T) * 20**2 / 40 * K_T
Z_TRAMO_OHM = complex(0.35, 0.38) * 2


def falta(p_fv, nudo_fv, nudo_falta, k=1.1):
    def z(n):
        return Z_FUENTE + n * Z_TRAMO_OHM

    i_red = C_MAX * 20 / (math.sqrt(3) * abs(z(nudo_falta)))
    i_fv = k * p_fv / (math.sqrt(3) * 20)
    reparto = z(min(nudo_fv, nudo_falta)) / z(nudo_falta)
    return abs(i_red + i_fv * reparto), abs(i_red - i_fv * (1 - reparto))


print(comprobar(barrido, dia, acogida, falta))  # => todas las pruebas superadas
```

Los resultados del estudio:

```python
v, perdidas, _ = barrido(0.0)
print(round(v[6], 4), round(barrido(4.0)[0][6], 4), round(perdidas, 1))  # => 0.977 1.0184 49.8
print([round(x, 3) for x in dia(0.0)[:2]], round(dia(0.0)[2], 1), [round(x, 3) for x in dia(4.0)[:2]], round(dia(4.0)[2], 1))  # => [0.999, 0.978] 752.5 [1.025, 0.978] 1117.4
print({c: round(p, 2) for c, p in acogida().items()})  # => {'tension': 8.06, 'termica': 11.47, 'cabecera': 8.28, 'variacion': 2.76}
print({c: round(p, 2) for c, p in acogida(q_por_p=0.3).items()})  # => {'tension': 15.0, 'termica': 10.45, 'cabecera': 7.59, 'variacion': 5.07}
print({c: round(p, 2) for c, p in acogida(toma=2).items()})  # => {'tension': 10.47, 'termica': 11.26, 'cabecera': 8.14, 'variacion': 2.64}
print([round(x, 3) for x in falta(0.0, 3, 6)], [round(x, 3) for x in falta(4.0, 3, 6)])  # => [1.751, 1.751] [1.824, 1.697]
print([round(x, 3) for x in falta(4.0, 3, 6, k=5)], round(1.1 * 4 / (math.sqrt(3) * 20), 3), round(5 * 4 / (math.sqrt(3) * 20), 3))  # => [2.084, 1.506] 0.127 0.577
```

Detalles que merece la pena mirar:

- **El barrido converge en siete u ocho vueltas** y no necesita jacobiano ni resolver sistemas: en una red radial, cada corriente de tramo es una suma y cada tensión una resta. Por eso es el método de los programas de distribución, con redes de miles de nudos en árbol. Con mallas (un anillo cerrado) deja de servir tal cual.
- **Las pérdidas de 49,8 kW** sin planta son 29,2 kW en los tramos y el resto en el transformador, casi todo en el hierro (20 kW, haya carga o no). Con 4 MW de pico, las pérdidas del día suben de 752 a 1117 kWh: la planta está al final, produce a mediodía más de lo que consume todo el alimentador y esa energía recorre los 12 km de vuelta a la subestación. Una planta pequeña reduce pérdidas; una grande, lejos de la carga, las aumenta.
- **La capacidad de acogida es de 2,76 MW** y la marca la variación brusca, no la tensión (8,06 MW) ni la corriente (8,28 y 11,47 MW). Absorbiendo reactiva sube a 5,07 MW, y el límite de tensión deja de estar en el rango (el 15 es el tope de la bisección). Pasar de 5 MW tiene otra consecuencia: la planta pasa de ser de tipo B a tipo C según el RD 647/2020 (capítulo 25), con más requisitos técnicos.
- **Las tomas no ayudan al criterio que manda**: con la toma +2, el de tensión sube de 8,06 a 10,47 MW, pero el de variación baja de 2,76 a 2,64 MW (con la tensión más baja, la misma potencia mueve un poco más de corriente). Una medida que mejora el criterio que no limita no aumenta la capacidad de acogida. Revisar qué criterio manda antes de proponer una solución es lo primero que hay que pedirle a cualquier estudio, también a uno generado con IA.
- **El cegado de R1 con inversores es pequeño**: con 4 MW en B3 y una falta en B6, la falta recibe 1,824 kA, pero la cabecera solo ve 1,697, un 3 % menos que sin planta (1,751). Con una fuente que aportara 5 veces su nominal, del orden de un generador síncrono, la cabecera vería 1,506 kA, un 14 % menos: ahí sí habría que revisar la sensibilidad de R1 como respaldo de R2 (capítulo 17).
- **El disparo por simpatía, tampoco**: con la planta en B6 y una falta antes de R2, la corriente que la planta empuja hacia atrás por R2 es como mucho la suya, 0,127 kA con k = 1,1, por debajo de los 200 A de arranque de R2. Con k = 5 serían 0,577 kA y R2, que no es direccional, dispararía. La corriente de falta limitada de los inversores, que el capítulo 25 presentaba como un problema para las protecciones, aquí juega a favor. El límite sería una planta de unos 6,3 MW en B6, con k = 1,1: por encima, su aporte superaría el arranque de R2.
- **Lo que no hace**: supone las cargas de potencia constante y equilibradas, no tiene en cuenta que la corriente de falta del inversor depende de la tensión que vea (capítulo 25), ni el tiempo que tarda en inyectarla, y aplica el límite del 7 % en media tensión cuando el RD 1955/2000 lo aplica a la tensión que recibe el consumidor, que depende también del transformador de distribución y de la red de baja tensión.
</details>
