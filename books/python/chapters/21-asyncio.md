# asyncio por dentro

Si trabajas con FastAPI, escribes `async def` y `await` constantemente. Este capítulo explica qué hacen de verdad, por qué un solo hilo puede atender miles de peticiones y por qué una sola línea mal puesta puede congelar toda tu API.

## La idea: un solo hilo que nunca espera

En el capítulo 20 viste que los hilos sirven para trabajo de E/S: mientras uno espera, otro avanza. `asyncio` consigue lo mismo **con un único hilo**. La idea:

- Hay un **bucle de eventos** (*event loop*) que gestiona muchas tareas.
- Cada tarea se ejecuta hasta que tiene que esperar algo (una respuesta de red, un temporizador…). En ese momento, **cede el control voluntariamente** al bucle, diciéndole "despiértame cuando llegue esto".
- El bucle ejecuta otra tarea que esté lista.
- Cuando llega lo que la primera esperaba, el bucle la reanuda justo donde se quedó.

Es la imagen del camarero del capítulo anterior: uno solo, que nunca se queda parado delante de la cocina.

La diferencia con los hilos es **quién decide cuándo cambiar**. Con hilos, el sistema (y el GIL) puede cambiar de hilo en cualquier momento: es multitarea *preventiva*. Con `asyncio`, solo se cambia de tarea en los `await`: es multitarea *cooperativa*. Esto tiene una ventaja enorme (entre dos `await`, tu código no puede ser interrumpido, así que muchas condiciones de carrera desaparecen) y un riesgo enorme (si una tarea no cede, nadie más avanza).

## Corrutinas: funciones que se pausan

Una función definida con `async def` es una **función corrutina**. Igual que con los generadores (capítulo 14), llamarla **no ejecuta su código**: devuelve un objeto **corrutina**.

```python
import asyncio

async def saluda():
    return "hola"

c = saluda()
print(type(c).__name__)  # => coroutine
print(asyncio.run(c))  # => hola
```

Para ejecutarla hace falta un bucle de eventos. `asyncio.run()` crea uno, ejecuta la corrutina hasta que termina y lo cierra. En FastAPI no lo ves porque Uvicorn ya tiene el bucle en marcha y llama a tus endpoints dentro de él.

Si llamas a una corrutina y olvidas el `await`, no se ejecuta nunca, y Python te avisa: `RuntimeWarning: coroutine '...' was never awaited`. Es uno de los errores más comunes.

## Qué hace `await`

`await algo` significa: "ejecuta `algo` y, si tiene que esperar, **suspende esta corrutina y devuelve el control al bucle** hasta que esté listo".

Por dentro, las corrutinas están construidas sobre la misma maquinaria que los generadores: un marco que se aparca y se reanuda. Cuando, al fondo de una cadena de `await`, algo tiene que esperar de verdad (por ejemplo, un socket sin datos), la corrutina **cede hacia arriba** un objeto *future* hasta el bucle. El bucle apunta "esta tarea está esperando a este future" y pasa a otra cosa. Cuando el future se resuelve, el bucle reanuda la tarea.

¿Y cómo sabe el bucle que han llegado datos al socket? Pregunta al sistema operativo con un mecanismo de notificación (`epoll` en Linux, `kqueue` en macOS) a través del módulo `selectors`: "de estos 5 000 sockets, avísame cuando cualquiera tenga datos". Una sola llamada vigila miles de conexiones. Esa es la razón por la que un proceso asíncrono puede manejar tantas conexiones simultáneas.

## Concurrencia con `gather` y `TaskGroup`

Si haces `await` de una corrutina detrás de otra, se ejecutan **una tras otra**:

```python
import asyncio
import time

async def consulta(nombre, segundos):
    await asyncio.sleep(segundos)  # simula esperar a una API
    return nombre

async def secuencial():
    a = await consulta("usuarios", 0.2)
    b = await consulta("pedidos", 0.2)
    return [a, b]

inicio = time.perf_counter()
print(asyncio.run(secuencial()))  # => ['usuarios', 'pedidos']
print(time.perf_counter() - inicio >= 0.4)  # => True
```

Para que avancen **a la vez**, hay que convertirlas en **tareas**. Una tarea (`asyncio.Task`) es una corrutina registrada en el bucle, que avanza por su cuenta. `asyncio.gather` lo hace por ti:

```python
import asyncio
import time

async def consulta(nombre, segundos):
    await asyncio.sleep(segundos)
    return nombre

async def concurrente():
    return await asyncio.gather(
        consulta("usuarios", 0.2),
        consulta("pedidos", 0.2),
        consulta("stock", 0.2),
    )

inicio = time.perf_counter()
print(asyncio.run(concurrente()))  # => ['usuarios', 'pedidos', 'stock']
print(time.perf_counter() - inicio < 0.35)  # => True
```

Tres esperas de 0,2 s en unos 0,2 s. Desde la 3.11, la forma recomendada es `asyncio.TaskGroup`, que además gestiona bien los errores: si una tarea falla, cancela las demás y lanza un `ExceptionGroup` (capítulo 15).

```python
import asyncio

async def consulta(nombre):
    await asyncio.sleep(0.01)
    return nombre.upper()

async def main():
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(consulta("a"))
        t2 = tg.create_task(consulta("b"))
    return t1.result(), t2.result()

print(asyncio.run(main()))  # => ('A', 'B')
```

## El pecado capital: bloquear el bucle

Como todo corre en un solo hilo, **si una tarea hace algo que bloquea sin `await`, el bucle entero se para**. Ninguna otra petición avanza hasta que termine. Mira la diferencia:

```python
import asyncio
import time

async def mala():
    time.sleep(0.2)  # bloquea el hilo: el bucle no puede hacer nada más

async def buena():
    await asyncio.sleep(0.2)  # cede el control mientras espera

async def mide(func):
    inicio = time.perf_counter()
    await asyncio.gather(*(func() for _ in range(3)))
    return time.perf_counter() - inicio

print(asyncio.run(mide(mala)) >= 0.6)  # => True
print(asyncio.run(mide(buena)) < 0.35)  # => True
```

Con `time.sleep`, las tres tareas se ejecutan una detrás de otra: 0,6 s. En una API real, eso significa que **una petición lenta congela a todos los usuarios**.

Cosas que bloquean el bucle y que verás en código real (también en código generado por IA):

- `time.sleep()` en lugar de `await asyncio.sleep()`.
- `requests.get()` en lugar de un cliente asíncrono como `httpx.AsyncClient`.
- Drivers de base de datos síncronos (`psycopg2`, el `Session` síncrono de SQLAlchemy) dentro de `async def`.
- Leer ficheros grandes o hacer cálculos pesados (procesar una imagen, generar un PDF) dentro de `async def`.

Si tienes que llamar a algo bloqueante desde código asíncrono, mándalo a un hilo con `asyncio.to_thread`, que devuelve algo que sí puedes esperar con `await`:

```python
import asyncio
import time

def informe_lento():
    time.sleep(0.2)  # código síncrono que no podemos cambiar
    return "informe listo"

async def main():
    return await asyncio.gather(
        asyncio.to_thread(informe_lento),
        asyncio.to_thread(informe_lento),
    )

inicio = time.perf_counter()
print(asyncio.run(main()))  # => ['informe listo', 'informe listo']
print(time.perf_counter() - inicio < 0.35)  # => True
```

## `def` frente a `async def` en FastAPI

Esto es importante y muy poca gente lo sabe:

- Si declaras un endpoint con **`async def`**, FastAPI lo ejecuta **directamente en el bucle de eventos**. Todo lo que haga tiene que ser asíncrono; cualquier llamada bloqueante congela el servidor.
- Si lo declaras con **`def`** normal, FastAPI lo ejecuta **en un pool de hilos**, precisamente para que no bloquee el bucle.

Así que un endpoint con `def` que usa `requests` y un driver síncrono está **bien**. Un endpoint con `async def` que hace lo mismo está **mal**, y es peor que si no fuera asíncrono. La regla práctica:

- ¿Todo lo que llamas es asíncrono (tiene `await`)? → `async def`.
- ¿Usas alguna biblioteca síncrona? → `def`, o `async def` con `asyncio.to_thread` para la parte bloqueante.

## Timeouts y cancelación

Una tarea se puede **cancelar**: el bucle lanza una excepción `CancelledError` dentro de ella, en el `await` en el que esté parada. Así funcionan los timeouts:

```python
import asyncio

async def api_lenta():
    await asyncio.sleep(10)
    return "nunca llega"

async def main():
    try:
        async with asyncio.timeout(0.1):
            return await api_lenta()
    except TimeoutError:
        return "timeout"

print(asyncio.run(main()))  # => timeout
```

Pon siempre timeouts a las llamadas externas. Sin ellos, un servicio caído puede dejar tareas esperando para siempre. Y si capturas excepciones de forma genérica, cuidado con no "tragarte" `CancelledError` (hereda de `BaseException` precisamente para que `except Exception:` no la capture).

## Resumen

- `asyncio` usa un solo hilo y un bucle de eventos; las tareas ceden el control en cada `await`.
- `async def` devuelve una corrutina; no se ejecuta hasta que se espera con `await` o se convierte en tarea.
- El bucle usa `epoll`/`kqueue` para vigilar miles de sockets a la vez.
- `gather` y `TaskGroup` ejecutan corrutinas concurrentemente.
- Una llamada bloqueante dentro de `async def` congela todo; usa bibliotecas asíncronas o `asyncio.to_thread`.
- En FastAPI, `def` va a un pool de hilos y `async def` al bucle de eventos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Revisa este endpoint. ¿Qué problema tiene?</summary>

```py
@app.get("/clima/{ciudad}")
async def clima(ciudad: str):
    r = requests.get(f"https://api.clima.example/{ciudad}", timeout=5)
    return r.json()
```

`requests.get` es bloqueante y está dentro de `async def`, así que mientras espera la respuesta (hasta 5 s), el bucle de eventos no atiende ninguna otra petición. Soluciones: usar `httpx.AsyncClient` con `await`, o declarar el endpoint con `def` para que FastAPI lo ejecute en el pool de hilos.
</details>

<details class="ej" markdown="1">
<summary>2. Tienes que llamar a 3 APIs independientes y combinar los resultados. Escríbelo para que tarde lo que la más lenta, no la suma.</summary>

```python
import asyncio

async def api(nombre, retraso):
    await asyncio.sleep(retraso)
    return {nombre: "ok"}

async def combina():
    async with asyncio.TaskGroup() as tg:
        tareas = [tg.create_task(api(n, 0.05)) for n in ("pagos", "envios", "stock")]
    resultado = {}
    for t in tareas:
        resultado |= t.result()
    return resultado

print(asyncio.run(combina()))  # => {'pagos': 'ok', 'envios': 'ok', 'stock': 'ok'}
```
</details>

<details class="ej" markdown="1">
<summary>3. ¿Por qué hay menos condiciones de carrera en asyncio que con hilos, pero no ninguna?</summary>

Con asyncio solo se cambia de tarea en un `await`, así que un bloque de código sin `await` se ejecuta de una vez, sin interrupciones. Pero si entre leer un dato y escribirlo hay un `await` (por ejemplo, leer el saldo, `await` una consulta, escribir el saldo nuevo), otra tarea puede ejecutarse en medio y modificar el mismo dato. Para esos casos existe `asyncio.Lock`, y en bases de datos, las transacciones y los bloqueos de fila.
</details>
