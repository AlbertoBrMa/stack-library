# Proyecto: simulador lógico por eventos

Antes de soldar un circuito digital, los ingenieros lo simulan. Las herramientas profesionales (los simuladores de Verilog y VHDL, o el propio simavr con el que se comprueba el código de este libro) son enormes, pero su corazón es una idea pequeña: un circuito es una lista de puertas con retardo, y simularlo es procesar **eventos** («el cable `x` pasa a 1 en el instante 103») en orden de tiempo, y solo cuando algo cambia. En este proyecto vas a escribir ese corazón en Python, en unas 60 líneas, y con él vas a ver cosas que en el papel no se ven: el retardo de un sumador, el *glitch* de un multiplexor y el momento exacto en que un contador deja de funcionar porque el reloj va demasiado deprisa.

Repasa antes las puertas y el sumador completo (capítulo 6 de *Cómo funciona un ordenador*), el retardo de propagación y los *glitches* (capítulo 3), los biestables D y los tiempos de *setup* (capítulo 4) y las máquinas de estados (capítulo 5). Del lado de Python, solo necesitas clases, diccionarios, funciones anidadas (*closures*) y el módulo `heapq` de la biblioteca estándar.

!!! nota "Cómo hacer este proyecto"
    Hazlo sin IA. Lee el enunciado de cada etapa, intenta resolverla y ejecuta las pruebas; abre las pistas solo si te atascas. La solución está al final, pero el valor del proyecto está en pelearte con los detalles: en qué orden se procesan dos eventos del mismo instante, qué pasa con un cable que «cambia» al valor que ya tenía, cuándo muestrea un biestable.

## Qué vas a construir

Una clase `Circuito` con esta interfaz. Los tiempos son enteros (piensa en nanosegundos) y los valores, 0 o 1; un cable que nadie ha fijado vale 0:

```py
c = Circuito()
c.puerta("XOR", ["a", "b"], "s", retardo=3)       # tipos: NOT, AND, OR, NAND, NOR, XOR
c.puerta("AND", ["a", "b"], "acarreo", retardo=2)
c.fijar("a", 1, t=10)                              # evento: a pasa a 1 en t = 10
c.fijar("b", 1, t=20)
c.ejecutar(hasta=100)                              # procesa los eventos hasta t = 100
print(c.valor("s"), c.valor("acarreo"))            # 0 1
print(c.traza("s"))                                # [(13, 1), (23, 0)]: los cambios de s
print(c.cambios)                                   # cuántos cambios ha habido en total

c.biestable_d("d", "clk", "q", t_cq=3, t_setup=2)  # biestable D por flanco de subida
c.reloj("clk", periodo=20, hasta=200)              # flancos de subida en 20, 40, ...
print(c.violaciones)                               # [(t, "q"), ...]: setup no respetado
```

Las puertas AND, OR, NAND y NOR admiten cualquier número de entradas; NOT, una; XOR, dos. Una puerta recién creada se evalúa en el acto con los valores que haya, como un chip al recibir alimentación.

## Las pruebas

`comprobar` recibe tu clase y la ejercita etapa por etapa. Si falla un `assert`, el número de línea te dice qué etapa revisar.

```python
def comprobar(Circuito):
    # Etapa 1: puertas lógicas
    def estable(tipo, valores):
        c = Circuito()
        entradas = [f"e{i}" for i in range(len(valores))]
        c.puerta(tipo, entradas, "y", retardo=1)
        for nombre, v in zip(entradas, valores):
            c.fijar(nombre, v, t=0)
        c.ejecutar(hasta=10)
        return c.valor("y")

    esperado = {
        "AND": lambda a, b: a & b, "OR": lambda a, b: a | b,
        "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b),
        "XOR": lambda a, b: a ^ b,
    }
    for tipo, f in esperado.items():
        for a in (0, 1):
            for b in (0, 1):
                assert estable(tipo, [a, b]) == f(a, b), (tipo, a, b)
    assert estable("NOT", [0]) == 1 and estable("NOT", [1]) == 0
    assert estable("AND", [1, 1, 1]) == 1 and estable("AND", [1, 0, 1]) == 0
    assert estable("OR", [0, 0, 1]) == 1

    # Etapa 2: la cola de eventos, en orden de tiempo
    c = Circuito()
    for t, v in [(30, 1), (50, 0), (10, 1), (20, 0)]:
        c.fijar("a", v, t=t)
    c.ejecutar(hasta=25)
    assert c.traza("a") == [(10, 1), (20, 0)] and c.ahora == 25
    c.ejecutar(hasta=100)
    assert c.traza("a") == [(10, 1), (20, 0), (30, 1), (50, 0)]
    c.fijar("b", 1, t=200)
    c.fijar("b", 0, t=200)
    c.ejecutar(hasta=300)
    assert c.valor("b") == 0

    # Etapa 3: solo se propaga lo que cambia
    c = Circuito()
    c.puerta("AND", ["a", "b"], "y", retardo=2)
    for t in range(10, 110, 10):
        c.fijar("a", (t // 10) % 2, t=t)
    c.ejecutar(hasta=200)
    assert c.traza("y") == [] and c.cambios == 10
    c = Circuito()
    for entrada, salida in [("x", "n1"), ("n1", "n2"), ("n2", "n3")]:
        c.puerta("NOT", [entrada], salida, retardo=1)
    c.fijar("x", 1, t=10)
    c.ejecutar(hasta=50)
    assert c.traza("n3")[-1] == (13, 0) and c.valor("n3") == 0

    # Etapa 4: sumador completo con retardos
    def sumador():
        c = Circuito()
        c.puerta("XOR", ["a", "b"], "x", retardo=3)
        c.puerta("XOR", ["x", "cin"], "s", retardo=3)
        c.puerta("AND", ["a", "b"], "g", retardo=2)
        c.puerta("AND", ["x", "cin"], "p", retardo=2)
        c.puerta("OR", ["g", "p"], "cout", retardo=2)
        return c
    for n in range(8):
        a, b, cin = n >> 2 & 1, n >> 1 & 1, n & 1
        c = sumador()
        for nombre, v in (("a", a), ("b", b), ("cin", cin)):
            c.fijar(nombre, v, t=0)
        c.ejecutar(hasta=50)
        assert 2 * c.valor("cout") + c.valor("s") == a + b + cin, (a, b, cin)
    c = sumador()
    c.fijar("a", 1, t=0)
    c.fijar("cin", 1, t=0)
    c.fijar("a", 0, t=100)
    c.ejecutar(hasta=200)
    assert [e for e in c.traza("s") if e[0] >= 100] == [(106, 1)]
    assert [e for e in c.traza("cout") if e[0] >= 100] == [(107, 0)]

    # Etapa 5: el glitch del multiplexor y el término de consenso
    def multiplexor(consenso):
        c = Circuito()
        c.puerta("NOT", ["sel"], "nsel", retardo=1)
        c.puerta("AND", ["a", "nsel"], "t1", retardo=2)
        c.puerta("AND", ["b", "sel"], "t2", retardo=2)
        if consenso:
            c.puerta("AND", ["a", "b"], "t3", retardo=2)
            c.puerta("OR", ["t1", "t2", "t3"], "y", retardo=2)
        else:
            c.puerta("OR", ["t1", "t2"], "y", retardo=2)
        for nombre in ("a", "b", "sel"):
            c.fijar(nombre, 1, t=0)
        c.fijar("sel", 0, t=100)
        c.fijar("sel", 1, t=200)
        c.ejecutar(hasta=300)
        return [e for e in c.traza("y") if e[0] >= 100]
    assert multiplexor(consenso=False) == [(104, 0), (105, 1)]
    assert multiplexor(consenso=True) == []

    # Etapa 6: biestables D y un contador de 2 bits
    def contador(periodo):
        c = Circuito()
        c.puerta("NOT", ["q0"], "d0", retardo=1)
        c.puerta("XOR", ["q1", "q0"], "d1", retardo=3)
        c.biestable_d("d0", "clk", "q0", t_cq=3, t_setup=2)
        c.biestable_d("d1", "clk", "q1", t_cq=3, t_setup=2)
        c.reloj("clk", periodo, hasta=10 * periodo)
        return c
    c = contador(20)
    cuentas = []
    for flanco in range(20, 220, 20):
        c.ejecutar(hasta=flanco + 10)
        cuentas.append(2 * c.valor("q1") + c.valor("q0"))
    assert cuentas == [1, 2, 3, 0, 1, 2, 3, 0, 1, 2]
    assert c.traza("q0")[:3] == [(23, 1), (43, 0), (63, 1)]
    assert c.violaciones == []

    # Etapa 7: violaciones de setup al subir la frecuencia
    c = contador(8)
    c.ejecutar(hasta=100)
    assert c.violaciones == []
    c = contador(7)
    c.ejecutar(hasta=100)
    assert c.violaciones[0] == (14, "q1")
    return "todas las pruebas superadas"
```

## Etapa 1: puertas con retardo

Una puerta es una función lógica, una lista de cables de entrada, un cable de salida y un retardo. Cuando cambia cualquiera de sus entradas, calcula la salida con los valores actuales y **programa** el cambio de la salida para dentro de `retardo` unidades de tiempo; no lo aplica en el acto. Esa es toda la física que vas a modelar: el retardo de propagación de la hoja de datos (capítulo 3) como un número fijo por puerta.

Guarda los valores de los cables en un diccionario y las funciones lógicas en otro (`"AND": lambda v: int(all(v))`…). Para esta etapa todavía no necesitas la cola de eventos completa, pero sí la idea: `puerta()` registra la puerta y la evalúa una vez.

<details class="ej" markdown="1">
<summary>Pista: cómo sabe una puerta que su entrada ha cambiado</summary>

Invierte la relación: en lugar de que la puerta pregunte, que el cable avise. Guarda para cada cable una lista de **oyentes**, funciones que se llaman cuando el cable cambia. `puerta()` crea una función `evaluar(t)` (una *closure* que recuerda sus entradas, su salida y su retardo) y la añade como oyente de cada entrada. Así, propagar un cambio es recorrer la lista de oyentes de ese cable. Los biestables de la etapa 6 serán otro tipo de oyente.
</details>

## Etapa 2: la cola de eventos

Un **evento** es «el cable C pasa al valor V en el instante T». `fijar()` lo mete en una cola; `ejecutar(hasta)` saca los eventos **en orden de tiempo** hasta llegar a `hasta`, aplica cada uno y deja `ahora` en `hasta`. Los eventos posteriores se quedan en la cola para la siguiente llamada.

La cola tiene que dar siempre el evento más temprano, aunque se hayan añadido desordenados y mientras se añaden otros nuevos (cada puerta que reacciona programa eventos futuros). Es una **cola de prioridad**, y `heapq` la implementa sobre una lista con un montículo binario: meter y sacar cuestan O(log n).

<details class="ej" markdown="1">
<summary>Pista: dos eventos en el mismo instante</summary>

`heapq` compara tuplas elemento a elemento. Si guardas `(t, cable, valor)`, dos eventos del mismo instante se ordenan por nombre de cable, un orden arbitrario que no tiene nada que ver con cuál se programó antes. Añade un contador creciente como segundo elemento, `(t, orden, cable, valor)`, con `itertools.count()`: a igual tiempo, sale primero el que se programó antes, y la tupla nunca llega a comparar el cable. La prueba de `b` (dos `fijar` en t = 200) depende de eso: gana el último.
</details>

## Etapa 3: propagar solo lo que cambia

Cuando sale un evento cuyo valor es el que el cable **ya tiene**, no ha pasado nada: no se apunta en la traza, no cuenta en `cambios` y no se avisa a los oyentes. Esta regla es lo que hace eficiente a un simulador por eventos: en un circuito grande, la mayoría de las puertas no cambian en cada instante, y el trabajo es proporcional a la **actividad**, no al tamaño. En la prueba, la entrada `a` de una AND con `b = 0` cambia diez veces y la salida ni se entera: diez cambios en total, todos de `a`.

<details class="ej" markdown="1">
<summary>Pista: por qué no comprobar el cambio al programar el evento</summary>

Es tentador no programar el evento si el valor calculado es igual al actual de la salida. Pero puede haber eventos pendientes en la cola para ese cable que lo cambien antes de que llegue este. Si la salida vale 0, hay un 1 programado para t = 5 y ahora calculas un 0 para t = 7, ese 0 es imprescindible: sin él, la salida se quedaría en 1. La comprobación correcta se hace al **sacar** el evento, comparando con el valor que el cable tiene en ese momento.
</details>

En la prueba de los tres inversores en cadena verás también un detalle realista: al crearse, cada inversor se evalúa con su entrada a 0 y programa un 1, y la cadena tarda unos instantes en asentarse, con algún cambio de ida y vuelta. Es lo que hace un circuito real al encenderse, y la razón de que los sistemas digitales tengan un *reset*.

## Etapa 4: un sumador completo y su retardo

Monta el sumador completo con dos XOR (retardo 3), dos AND y una OR (retardo 2), como en el capítulo 6 de *Cómo funciona un ordenador*: `x = a ⊕ b`, `s = x ⊕ cin`, `cout = a·b + x·cin`. Si las etapas anteriores están bien, no necesitas tocar la clase: la prueba comprueba las ocho combinaciones y luego un caso concreto de tiempos.

Con `a = 1, b = 0, cin = 1` (suma 2: `s = 0`, `cout = 1`), `a` baja a 0 en t = 100. `x` cambia en 103; `s`, en 106; `x·cin` baja en 105, y `cout` en **107**. Es el camino más largo del circuito, la **ruta crítica** (capítulo 3): XOR + AND + OR = 7. Un sumador de 8 bits en cascada encadena ocho acarreos, y ese número decide a qué frecuencia puede ir el circuito.

<details class="ej" markdown="1">
<summary>Pista: si los tiempos te salen distintos</summary>

Revisa que cada puerta programe su salida en `t + retardo`, con el `t` del evento que la despertó, y no con `self.ahora` de otro momento ni con el `hasta` de `ejecutar`. Y que `ejecutar` actualice `ahora` antes de llamar a los oyentes. Si te salen tiempos menores, quizá una puerta lee la entrada que todavía no ha cambiado: el valor del cable hay que actualizarlo antes de avisar.
</details>

## Etapa 5: el *glitch* del multiplexor

Ahora, el *glitch* del capítulo 3. El circuito es un multiplexor de 2 entradas hecho con puertas: `y = a·sel' + b·sel`, con un inversor para `sel'`. Con `a = b = 1`, la salida debería ser 1 siempre, valga lo que valga `sel`. Pero cuando `sel` baja de 1 a 0:

```text
 t = 100  sel baja                          t1 = a·sel'   t2 = b·sel
 t = 101  sel' sube (NOT, 1)
 t = 102  t2 baja (AND, 2)  ............... t1 = 0, t2 = 0
 t = 103  t1 sube (AND, 2 desde 101)
 t = 104  y baja (OR, 2 desde 102)          <- el glitch
 t = 105  y sube (OR, 2 desde 103)
```

Durante un instante, el término que se apaga ya se ha apagado y el que se enciende aún no ha llegado, porque su camino pasa por el inversor. Al revés (`sel` de 0 a 1) no hay *glitch*: el término nuevo llega antes de que se vaya el viejo. La prueba espera `[(104, 0), (105, 1)]` en la primera transición y nada en la segunda.

El remedio de manual es el **término de consenso**: `a·b`, redundante en el álgebra (no cambia la tabla de verdad) pero que vale 1 durante toda la transición cuando `a = b = 1`, y tapa el hueco. Añade `t3 = a·b` como tercera entrada de la OR y comprueba que la salida no se mueve.

<details class="ej" markdown="1">
<summary>Pista: por qué tu simulador ve un glitch de 1 ns y un chip quizá no</summary>

Tu modelo es de **retardo de transporte**: todo pulso, por corto que sea, atraviesa la puerta. Las puertas reales tienen algo de **retardo inercial**: un pulso de entrada más corto que su propio tiempo de respuesta se queda por el camino. Con 74HC reales, un hueco de 1 ns en la entrada de la OR quizá no llegue a la salida, y uno de 10 ns sí. Para el diseño, la conclusión es la misma: si el circuito *puede* dar un *glitch*, no debes contar con que no lo dé (capítulo 3). El retardo inercial es una ampliación de «Para ir más allá».
</details>

## Etapa 6: biestables D y un contador

Un biestable D por flanco de subida es otro oyente, esta vez del cable de reloj: cuando el reloj **pasa a 1**, lee el valor actual de `d` y programa `q = d` para `t + t_cq` (el retardo reloj–salida del capítulo 4). Si el reloj pasa a 0, no hace nada. `reloj(cable, periodo, hasta)` programa un 1 en cada múltiplo del periodo (empezando en `periodo`) y un 0 medio periodo después.

Con dos biestables, un inversor y una XOR montas un contador de 2 bits: `d0 = q0'` y `d1 = q1 ⊕ q0`. Es la máquina de estados más sencilla que hay (capítulo 5), con la codificación binaria. Con el reloj de periodo 20, la prueba lee la cuenta 10 unidades después de cada flanco: 1, 2, 3, 0, 1…; y `q0` cambia en 23, 43, 63 (flanco + `t_cq`).

<details class="ej" markdown="1">
<summary>Pista: el biestable no debe mirar el valor de q, sino el de d en el flanco</summary>

El error típico es programar `q = d` leyendo `d` cuando el evento de `q` se aplica (en `t + t_cq`), y no cuando llega el flanco. Para entonces, `d` puede haber cambiado ya (en este contador, `d0` cambia en cuanto cambia `q0`), y el contador haría cosas raras. El biestable **muestrea** en el flanco: lee `d` en ese instante y guarda ese valor en el evento. Es exactamente lo que hace el silicio, y lo que permite que la salida de un biestable alimente, a través de lógica, la entrada de otro con el mismo reloj.
</details>

## Etapa 7: violaciones de *setup*

Un biestable real necesita que `d` esté quieto un tiempo **antes** del flanco, el *setup* (capítulo 4). Apunta para cada cable el instante de su último cambio, y en cada flanco comprueba si `d` cambió hace menos de `t_setup`; si es así, añade `(t, q)` a `violaciones` (y, en este modelo, muestrea igualmente; en un chip el resultado sería impredecible, la metaestabilidad del capítulo 4).

¿Hasta qué frecuencia funciona el contador? El camino más lento empieza en el flanco: `q0` cambia a los 3 (t_cq), `d1` cambia 3 después (la XOR), y tiene que estar quieto 2 antes del siguiente flanco. Periodo mínimo = t_cq + t_XOR + t_setup = 3 + 3 + 2 = **8**. La prueba comprueba que con periodo 8 no hay violaciones y que con periodo 7 la primera llega en el segundo flanco, t = 14, en `q1`: `d1` cambió en 13, solo 1 antes.

<details class="ej" markdown="1">
<summary>Pista: el primer flanco y los valores por defecto</summary>

Al principio ningún cable ha cambiado nunca, y el diccionario de últimos cambios no tiene entrada para `d`. Si usas `get(d, 0)`, un flanco en t = 1 vería un cambio «en t = 0» y daría una violación falsa. Usa un valor por defecto que nunca dé violación, por ejemplo `-t_setup`, o comprueba primero si el cable ha cambiado alguna vez. Y fíjate en la desigualdad: con `t_setup = 2`, un cambio exactamente 2 antes del flanco cumple; 1 antes, no.
</details>

## Para ir más allá

- **Retardo inercial**: cuando una puerta programa un cambio, anula los cambios pendientes de su salida que aún no hayan ocurrido si el pulso resultante sería más corto que su retardo. Repite la etapa 5 y mira cuándo desaparece el *glitch*.
- **Valores desconocidos**: añade un tercer valor, `X`, para los cables sin inicializar y para la salida de un biestable con violación de *setup*. Las puertas propagan X según su lógica (AND con un 0 da 0 aunque la otra entrada sea X). Verás el contador «envenenado» por una sola violación.
- ***Hold***: comprueba también que `d` no cambie demasiado pronto **después** del flanco (el 74HC161 pide 0 ns, capítulo 4; prueba con 2).
- **Volcar un VCD**: escribe las trazas en el formato *Value Change Dump*, el mismo que saca `run_avr` (capítulo 19), y ábrelo con un visor de ondas como GTKWave.
- **Ciclos delta**: tu contador produce pulsos de anchura cero en `d1` cuando `q0` y `q1` cambian en el mismo instante (lo verás en la traza). Los simuladores de VHDL los evitan evaluando las puertas solo cuando se han aplicado todos los eventos de un instante. Impleméntalo y compara las trazas.

## Solución

<details class="ej" markdown="1">
<summary>Solución completa</summary>

```python
import heapq
from itertools import count

FUNCIONES = {
    "NOT": lambda v: 1 - v[0],
    "AND": lambda v: int(all(v)),
    "OR": lambda v: int(any(v)),
    "NAND": lambda v: 1 - int(all(v)),
    "NOR": lambda v: 1 - int(any(v)),
    "XOR": lambda v: v[0] ^ v[1],
}


class Circuito:
    def __init__(self):
        self.ahora = 0
        self.valores = {}          # cable -> 0 o 1
        self.trazas = {}           # cable -> [(t, valor), ...]
        self.oyentes = {}          # cable -> funciones que reaccionan a sus cambios
        self.ultimo_cambio = {}    # cable -> instante del último cambio
        self.cola = []             # (t, orden, cable, valor)
        self.orden = count()
        self.cambios = 0
        self.violaciones = []

    def valor(self, cable):
        return self.valores.get(cable, 0)

    def traza(self, cable):
        return self.trazas.get(cable, [])

    def fijar(self, cable, valor, t):
        heapq.heappush(self.cola, (t, next(self.orden), cable, valor))

    def _escuchar(self, cable, funcion):
        self.oyentes.setdefault(cable, []).append(funcion)

    def puerta(self, tipo, entradas, salida, retardo):
        funcion = FUNCIONES[tipo]

        def evaluar(t):
            nuevo = funcion([self.valor(e) for e in entradas])
            self.fijar(salida, nuevo, t + retardo)

        for e in entradas:
            self._escuchar(e, evaluar)
        evaluar(self.ahora)

    def biestable_d(self, d, reloj, q, t_cq, t_setup):
        def flanco(t):
            if self.valor(reloj) != 1:
                return
            if t - self.ultimo_cambio.get(d, -t_setup) < t_setup:
                self.violaciones.append((t, q))
            self.fijar(q, self.valor(d), t + t_cq)

        self._escuchar(reloj, flanco)

    def reloj(self, cable, periodo, hasta):
        for t in range(periodo, hasta + 1, periodo):
            self.fijar(cable, 1, t)
            self.fijar(cable, 0, t + periodo // 2)

    def ejecutar(self, hasta):
        while self.cola and self.cola[0][0] <= hasta:
            t, _, cable, valor = heapq.heappop(self.cola)
            self.ahora = t
            if self.valor(cable) == valor:
                continue
            self.valores[cable] = valor
            self.trazas.setdefault(cable, []).append((t, valor))
            self.ultimo_cambio[cable] = t
            self.cambios += 1
            for funcion in self.oyentes.get(cable, []):
                funcion(t)
        self.ahora = hasta

print(comprobar(Circuito))  # => todas las pruebas superadas
```

### Detalles que merece la pena mirar

- **El contador de la tupla** hace dos cosas: desempata los eventos del mismo instante por orden de programación y evita que `heapq` llegue a comparar nombres de cable (o funciones, si algún día los eventos llevan una). Sin él, el orden de dos eventos simultáneos dependería del alfabeto.
- **`evaluar` es una *closure***: recuerda `funcion`, `entradas`, `salida` y `retardo` sin necesidad de una clase `Puerta`. Una clase sería igual de válida; la *closure* deja el código en un sitio.
- **La comprobación de cambio está en `ejecutar`, no en `evaluar`**, por lo que explica la pista de la etapa 3. Es la diferencia entre un simulador correcto y uno que falla solo a veces.
- **Los pulsos de anchura cero**: en la traza de `d1` del contador aparecen pares como `(46, 0), (46, 1)`. En t = 43 cambian a la vez `q0` y `q1`; la XOR se evalúa tras el primer cambio (con un valor intermedio) y otra vez tras el segundo. En un chip, los dos biestables nunca conmutan exactamente a la vez y ese *glitch* existe de verdad, unos nanosegundos. No importa, y es la gran ventaja del diseño síncrono: los *glitches* de la lógica entre biestables son inofensivos mientras se apaguen antes del *setup* del siguiente flanco. Lo que no se puede hacer es usar una de esas señales como reloj o como *reset* asíncrono (lo verás en el proyecto del capítulo 8).
- **`biestable_d` comprueba `self.valor(reloj) != 1`** porque el oyente se llama en cada cambio del reloj, en las dos direcciones; solo el de subida es un flanco activo.
- **El *setup* mínimo sale de la simulación**: la fórmula t_cq + t_lógica + t_setup del capítulo 4, que en papel parece obvia, la has visto aparecer por sí sola al bajar el periodo de 8 a 7.
</details>
