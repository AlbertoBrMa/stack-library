# Proyecto final: una aplicación completa

Este proyecto junta el libro entero en una aplicación pequeña pero completa: un gestor de incidencias. Hay proyectos, incidencias y comentarios; un admin para el equipo que las gestiona; una página pública por proyecto con las incidencias abiertas; una API con Django Ninja para crearlas y consultarlas, y un aviso por correo al responsable del proyecto, enviado con una tarea de `django.tasks` cuando la incidencia queda guardada de verdad. Las pruebas no se conforman con que funcione: también miden cuántas consultas hace cada página.

El dominio es sencillo a propósito, para que el esfuerzo vaya a las decisiones que importan en un proyecto real: qué genera la migración y dónde la escribe, por qué el admin necesita su propio `get_queryset`, dónde se escapa el HTML, qué ve la API de cada objeto, por qué la tarea se encola con `on_commit` y no directamente, y cómo se demuestra que una página no tiene N+1.

Repasa antes estos capítulos: el arranque (capítulo 2), URLs y vistas (capítulos 4 y 5), modelos (capítulo 7), consultas, relaciones y carga (capítulos 9 y 10), transacciones y `on_commit` (capítulo 11), migraciones (capítulo 13), plantillas (capítulo 15), el admin (capítulo 17), autenticación (capítulo 18), Django Ninja (capítulo 21), tareas (capítulo 23) y testing (capítulo 25).

!!! nota "Cómo hacer este proyecto"
    Hazlo **sin IA**. Pide ayuda solo para entender conceptos (con el botón de cada sección), no para escribir el código. Es el proyecto más parecido a un encargo real: si escribes tú cada pieza, sabrás explicar en una revisión por qué la columna de comentarios del admin lleva una anotación o por qué el correo no sale si la transacción se deshace. Las pistas están plegadas y la solución, al final.

## Qué vas a construir

Todo vive en **un solo script**, como los ejemplos del libro. En un proyecto real, cada pieza iría en su fichero (`models.py`, `admin.py`, `views.py`, `api.py`, `tasks.py`); aquí, el código está en el script y el paquete `incidencias/` en disco solo tiene lo que Django tiene que encontrar en disco: las migraciones y las plantillas. Las pruebas usan estas piezas por su nombre:

| Etapa | Piezas |
|---|---|
| 1. Modelos y migración | el paquete `incidencias/`, los ajustes, `Proyecto`, `Incidencia`, `Comentario` |
| 2. Admin | `ProyectoAdmin`, `IncidenciaAdmin` (con comentarios en línea y la acción `cerrar`) |
| 3. Vista con plantilla | la vista de `/proyectos/<slug>/` y `incidencias/proyecto.html` |
| 4. API | `api` (un `NinjaAPI` montado en `/api/`) |
| 5. Tarea | `notificar_incidencia` (una `Task`) y `crear_incidencia(proyecto, autor, titulo, descripcion="")` |
| 6. Presupuestos de consultas | lo anterior, sin N+1 |

Las rutas que esperan las pruebas:

| Método y ruta | Qué hace | Respuestas |
|---|---|---|
| `GET /admin/…` | El admin de Django | 302 al *login* sin sesión |
| `GET /proyectos/<slug>/` | Página del proyecto con sus incidencias abiertas | 200, 404 |
| `GET /api/proyectos/{slug}/incidencias` | Incidencias del proyecto; filtro opcional `?estado=` | 200, 404 |
| `POST /api/proyectos/{slug}/incidencias` | Crea una incidencia (usuario con sesión) y avisa por correo | 201, 401, 404, 422 |
| `GET /api/incidencias/{id}` | Una incidencia | 200, 404 |

Al terminar, un cliente de la API ve esto:

```py
>>> autora.post("/api/proyectos/web/incidencias",
...             {"titulo": "Falla el pago", "descripcion": "Error 502 al pagar"},
...             content_type="application/json").json()
{'id': 4, 'titulo': 'Falla el pago', 'estado': 'abierta', 'proyecto': 'web',
 'autor': 'ana', 'num_comentarios': 0}                                         ← 201
>>> mail.outbox[0].subject, mail.outbox[0].to
('[web] Nueva incidencia: Falla el pago', ['web@example.com'])
```

## Las pruebas

`comprobar` recibe **el módulo** con tu aplicación (`comprobar(sys.modules[__name__])`) y la recorre etapa por etapa. Da por hecho que ya has configurado Django y llamado a `django.setup()`, pero no que la base de datos exista: la etapa 1 genera tu migración con `makemigrations` y la aplica con `migrate`. Así que ejecútala en una carpeta vacía. Al empezar llama a `setup_test_environment()`, como el ejecutor de tests (capítulo 25): las plantillas quedan instrumentadas, para ver `templates` y `context` en las respuestas, y el correo se queda en `mail.outbox`. Para contar consultas usa `CaptureQueriesContext`, que funciona con `DEBUG=False`:

```python
def comprobar(app):
    import io
    from pathlib import Path

    from django.contrib.auth import get_user_model
    from django.core import mail
    from django.core.management import call_command
    from django.db import IntegrityError, connection, transaction
    from django.tasks import Task, TaskResultStatus, task_backends
    from django.test import Client, TestCase
    from django.test.utils import CaptureQueriesContext, setup_test_environment, teardown_test_environment

    def consultas(funcion):
        with CaptureQueriesContext(connection) as ctx:
            funcion()
        return len(ctx)

    setup_test_environment()  # plantillas instrumentadas y correo en memoria (mail.outbox)
    try:
        # Etapa 1: modelos y migración
        call_command("makemigrations", "incidencias", verbosity=0)
        migracion = Path("incidencias/migrations/0001_initial.py")
        assert migracion.exists(), "makemigrations no ha escrito la migración en el paquete"
        assert migracion.read_text().count("migrations.CreateModel(") == 3
        assert "incidencia_proyecto_estado_idx" in call_command("sqlmigrate", "incidencias", "0001", stdout=io.StringIO())
        call_command("migrate", verbosity=0)
        tablas = set(connection.introspection.table_names())
        assert {"incidencias_proyecto", "incidencias_incidencia", "incidencias_comentario"} <= tablas
        try:
            call_command("makemigrations", "incidencias", check=True, dry_run=True, verbosity=0)
        except SystemExit:
            raise AssertionError("los modelos tienen cambios sin migración")
        User = get_user_model()
        ana = User.objects.create_user("ana", password="clave-de-ana")
        jefa = User.objects.create_superuser("jefa", "jefa@example.com", "clave-de-jefa")
        web = app.Proyecto.objects.create(nombre="Web", slug="web", responsable_email="web@example.com")
        app.Proyecto.objects.create(nombre="Móvil", slug="movil", responsable_email="movil@example.com")
        try:
            with transaction.atomic():
                app.Proyecto.objects.create(nombre="Otra", slug="web", responsable_email="x@example.com")
            raise AssertionError("el slug debe ser único")
        except IntegrityError:
            pass
        assert app.Incidencia._meta.get_field("estado").default == "abierta"

        # Etapa 2: el admin
        anonimo = Client()
        r = anonimo.get("/admin/incidencias/incidencia/")
        assert r.status_code == 302 and "/admin/login/" in r["Location"], "el admin exige iniciar sesión"
        gestor = Client()
        gestor.force_login(jefa)
        caida = app.Incidencia.objects.create(proyecto=web, autor=ana, titulo="La portada no carga")
        lenta = app.Incidencia.objects.create(proyecto=web, autor=ana, titulo="El buscador va lento")
        app.Comentario.objects.create(incidencia=caida, autor=jefa, texto="Lo miro hoy")
        r = gestor.get("/admin/incidencias/incidencia/", {"q": "portada"})
        assert r.status_code == 200
        assert "La portada no carga" in r.text and "El buscador va lento" not in r.text, "search_fields"
        assert "Comentarios" in r.text, "columna de comentarios en list_display"
        r = gestor.get(f"/admin/incidencias/incidencia/{caida.pk}/change/")
        assert r.status_code == 200 and "Lo miro hoy" in r.text, "los comentarios van en línea"
        assert gestor.get("/admin/incidencias/proyecto/").status_code == 200
        r = gestor.post("/admin/incidencias/incidencia/",
                        {"action": "cerrar", "_selected_action": [lenta.pk]}, follow=True)
        assert r.status_code == 200
        lenta.refresh_from_db()
        assert lenta.estado == "cerrada", "la acción cerrar"

        # Etapa 3: la vista con plantilla
        app.Incidencia.objects.create(proyecto=web, autor=ana, titulo="<script>alert(1)</script>")
        r = anonimo.get("/proyectos/web/")
        assert r.status_code == 200
        assert "incidencias/proyecto.html" in [t.name for t in r.templates]
        assert r.context["proyecto"] == web
        abiertas = list(r.context["incidencias"])
        assert [i.titulo for i in abiertas] == ["La portada no carga", "<script>alert(1)</script>"]
        assert abiertas[0].num_comentarios == 1
        assert "El buscador va lento" not in r.text, "solo las abiertas"
        assert "&lt;script&gt;" in r.text and "<script>" not in r.text, "autoescapado"
        assert "(1 comentarios)" in r.text and "ana" in r.text
        assert anonimo.get("/proyectos/no-existe/").status_code == 404

        # Etapa 4: la API con Ninja
        r = anonimo.get("/api/proyectos/web/incidencias")
        assert r.status_code == 200
        assert r.json()[0] == {"id": caida.pk, "titulo": "La portada no carga", "estado": "abierta",
                               "proyecto": "web", "autor": "ana", "num_comentarios": 1}
        assert len(r.json()) == 3
        assert [i["titulo"] for i in anonimo.get("/api/proyectos/web/incidencias?estado=cerrada").json()] == [
            "El buscador va lento"]
        assert anonimo.get("/api/proyectos/no-existe/incidencias").status_code == 404
        assert anonimo.get(f"/api/incidencias/{caida.pk}").json()["num_comentarios"] == 1
        assert anonimo.get("/api/incidencias/99999").status_code == 404
        nueva = {"titulo": "Falla el pago", "descripcion": "Error 502 al pagar"}
        assert anonimo.post("/api/proyectos/web/incidencias", nueva, content_type="application/json").status_code == 401
        autora = Client()
        autora.force_login(ana)
        r = autora.post("/api/proyectos/web/incidencias", {"titulo": "x"}, content_type="application/json")
        assert r.status_code == 422, "titulo demasiado corto"
        mail.outbox.clear()
        r = autora.post("/api/proyectos/web/incidencias", nueva, content_type="application/json")
        assert r.status_code == 201, r.text
        creada = r.json()
        assert creada["autor"] == "ana" and creada["estado"] == "abierta" and creada["num_comentarios"] == 0
        assert app.Incidencia.objects.get(pk=creada["id"]).descripcion == "Error 502 al pagar"

        # Etapa 5: la tarea
        assert isinstance(app.notificar_incidencia, Task)
        assert type(task_backends["default"]).__name__ == "ImmediateBackend"
        assert len(mail.outbox) == 1, "crear por la API envía un aviso"
        assert mail.outbox[0].to == ["web@example.com"]
        assert mail.outbox[0].subject == "[web] Nueva incidencia: Falla el pago"
        resultado = app.notificar_incidencia.enqueue(caida.pk)
        assert resultado.status == TaskResultStatus.SUCCESSFUL and resultado.return_value == 1
        assert len(mail.outbox) == 2
        mail.outbox.clear()
        try:
            with transaction.atomic():
                with TestCase.captureOnCommitCallbacks() as callbacks:
                    app.crear_incidencia(web, ana, "Se deshace")
                assert len(callbacks) == 1, "la tarea se encola con on_commit"
                assert mail.outbox == [], "nada se envía antes del commit"
                raise RuntimeError("deshacer")
        except RuntimeError:
            pass
        assert mail.outbox == [] and not app.Incidencia.objects.filter(titulo="Se deshace").exists()
        app.crear_incidencia(web, ana, "Se confirma")
        assert [m.subject for m in mail.outbox] == ["[web] Nueva incidencia: Se confirma"]

        # Etapa 6: presupuestos de consultas
        movil = app.Proyecto.objects.get(slug="movil")
        def crear_en_movil(n):
            for i in range(n):
                inc = app.Incidencia.objects.create(proyecto=movil, autor=ana, titulo=f"Móvil {i}")
                app.Comentario.objects.create(incidencia=inc, autor=jefa, texto="visto")
        crear_en_movil(2)
        pagina = consultas(lambda: anonimo.get("/proyectos/movil/"))
        api = consultas(lambda: anonimo.get("/api/proyectos/movil/incidencias"))
        listado_admin = consultas(lambda: gestor.get("/admin/incidencias/incidencia/"))
        crear_en_movil(10)
        assert consultas(lambda: anonimo.get("/proyectos/movil/")) == pagina <= 2, f"vista: {pagina}"
        assert consultas(lambda: anonimo.get("/api/proyectos/movil/incidencias")) == api <= 2, f"API: {api}"
        assert consultas(lambda: gestor.get("/admin/incidencias/incidencia/")) == listado_admin, "N+1 en el admin"
        assert consultas(lambda: anonimo.get(f"/api/incidencias/{caida.pk}")) == 1
        mail.outbox.clear()
        crear = consultas(lambda: autora.post("/api/proyectos/web/incidencias", nueva,
                                              content_type="application/json"))
        assert len(mail.outbox) == 1 and crear <= 9, f"crear: {crear} consultas"
    finally:
        teardown_test_environment()
    return "todas las pruebas superadas"
```

## Etapa 1: el paquete, los ajustes, los modelos y la migración

Antes de `settings.configure()`, crea en el directorio actual el paquete `incidencias/` con `__init__.py`, `migrations/__init__.py` y la carpeta `templates/incidencias/`, y añade el directorio actual a `sys.path`. Después, los ajustes:

- `INSTALLED_APPS` con `admin`, `auth`, `contenttypes`, `sessions`, `messages` e `incidencias`, y el middleware que necesita el admin (sesiones, CSRF, autenticación y mensajes).
- SQLite en memoria, `ROOT_URLCONF=__name__` y plantillas de Django con `APP_DIRS=True` y los procesadores de contexto `request`, `auth` y `messages`.
- `TASKS` con `ImmediateBackend` (es el de por defecto, pero que se vea) y un *hasher* rápido.

Los modelos, con `app_label = "incidencias"`:

- **`Proyecto`**: `nombre`, `slug` (único) y `responsable_email`.
- **`Incidencia`**: `proyecto` (clave ajena con `related_name="incidencias"`), `autor` (clave ajena a `settings.AUTH_USER_MODEL`), `titulo` (200 caracteres), `descripcion` (puede estar vacía), `estado` (`"abierta"` o `"cerrada"`, abierta por defecto) y `creada`. Ordenadas por `id`, con un índice sobre `(proyecto, estado)` llamado `incidencia_proyecto_estado_idx`.
- **`Comentario`**: `incidencia` (con `related_name="comentarios"`), `autor`, `texto` y `creado`.

No llames a `makemigrations`: lo hacen las pruebas.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué hace falta un paquete en disco si los modelos están en el script?</summary>

`makemigrations` escribe el fichero en el módulo de migraciones de la app, que `MigrationLoader.migrations_module` calcula como `incidencias.migrations`: tiene que poder importarlo y saber en qué carpeta está (capítulo 13). Con un módulo de mentira en `sys.modules`, como en los ejemplos del libro, no hay carpeta donde escribir. Por eso el paquete es real y el directorio actual va en `sys.path` (el comprobador ejecuta Python con `-I`, que no lo añade). Lo mismo con las plantillas: el cargador `app_directories` busca en `<ruta de la app>/templates`, y la ruta de la app sale del paquete. Los modelos, en cambio, pueden estar en el script: lo que lee el autodetector es el registro de apps (capítulo 2), y un modelo con `app_label = "incidencias"` se registra en esa app esté donde esté.
</details>

<details class="ej" markdown="1">
<summary>Pista: el estado con <code>TextChoices</code></summary>

Una clase `Estado(models.TextChoices)` dentro de `Incidencia`, con `ABIERTA = "abierta", "Abierta"` y `CERRADA = "cerrada", "Cerrada"`, y el campo `models.CharField(max_length=10, choices=Estado.choices, default=Estado.ABIERTA)`. El serializador de migraciones guarda el valor (`'abierta'`), no la referencia a tu clase, así que la migración no importa tu script. Y en el código escribes `Incidencia.Estado.CERRADA` en lugar de una cadena suelta que nadie comprueba.
</details>

<details class="ej" markdown="1">
<summary>Pista: el índice compuesto</summary>

La consulta más frecuente de la aplicación es «las incidencias abiertas de este proyecto», un `WHERE proyecto_id = ? AND estado = ?`. Un índice sobre `(proyecto, estado)` la resuelve, y su prefijo `proyecto_id` sirve también para filtrar solo por proyecto. Se declara en `Meta.indexes` con `models.Index(fields=["proyecto", "estado"], name=...)`; el nombre explícito hace que la migración sea estable y legible (capítulo 13). Las pruebas lo buscan en el SQL de `sqlmigrate`.
</details>

## Etapa 2: el admin

- `Proyecto`, con `slug` rellenado a partir del nombre (`prepopulated_fields`).
- `Incidencia`, con `list_display` que incluya `titulo`, `proyecto`, `autor`, `estado` y una columna **Comentarios** con el número de comentarios; filtros por estado y proyecto; búsqueda por título; los comentarios editables en línea en la página de la incidencia, y una **acción `cerrar`** que cierre las seleccionadas.

<details class="ej" markdown="1">
<summary>Pista: la columna de comentarios sin N+1</summary>

La versión ingenua es un método `def comentarios(self, obj): return obj.comentarios.count()`: una consulta `COUNT` por fila del listado, cien por página (capítulo 17). La buena sobrescribe `get_queryset` para anotar `num_comentarios=Count("comentarios")` y el método solo devuelve `obj.num_comentarios`; con `@admin.display(description="Comentarios", ordering="num_comentarios")`, la columna además se puede ordenar. Las claves ajenas de `list_display` (`proyecto`, `autor`) no dan N+1 aunque no hagas nada: con `list_select_related = False`, `ChangeList.apply_select_related` hace `select_related` de las que encuentra en `list_display`. Lo que no ve son los métodos, y ahí está el N+1. Las pruebas de la etapa 6 lo comprueban.
</details>

<details class="ej" markdown="1">
<summary>Pista: la acción y el <code>autor</code> del formulario</summary>

Una acción es un método decorado con `@admin.action(description=...)` que recibe el `queryset` de las filas seleccionadas: `queryset.update(estado=...)` cierra todas en una sola sentencia (capítulo 11), y `self.message_user` informa del resultado. Para el campo `autor`, `raw_id_fields = ["autor"]` cambia el desplegable por una caja con el id: con miles de usuarios, el `<select>` cargaría todos en cada página de edición.
</details>

## Etapa 3: la vista con plantilla

`/proyectos/<slug>/` muestra el nombre del proyecto y sus incidencias **abiertas**, cada una con su título, el nombre de usuario del autor y `(N comentarios)`. Renderiza la plantilla `incidencias/proyecto.html` con el contexto `proyecto` e `incidencias` (cada incidencia con un atributo `num_comentarios`). Si el proyecto no existe, 404.

<details class="ej" markdown="1">
<summary>Pista: una sola consulta para la lista</summary>

Escribe una función `incidencias_con_datos()` que devuelva `Incidencia.objects.select_related("proyecto", "autor").annotate(num_comentarios=Count("comentarios"))` y úsala en la vista y en la API. Es el «repositorio» del proyecto del capítulo 26 de *SQLAlchemy y Pydantic*, en pequeño: la forma correcta de cargar una incidencia se escribe una vez. El `select_related` evita una consulta por autor al leer `incidencia.autor.username` en la plantilla, y la anotación, un `COUNT` por fila (capítulos 9 y 10). Con `get_object_or_404` para el proyecto, la página entera son dos consultas.
</details>

<details class="ej" markdown="1">
<summary>Pista: el título con <code>&lt;script&gt;</code></summary>

No tienes que hacer nada: `{{ incidencia.titulo }}` pasa por el autoescapado del motor de plantillas (capítulo 15), y el `<` sale como `&lt;`. La prueba está para que no lo rompas con un `|safe` o un `mark_safe` «para que se vean bien las negritas». El título lo escribe cualquier usuario de la API: es exactamente el dato del que no te puedes fiar.
</details>

## Etapa 4: la API con Ninja

Un `NinjaAPI` montado en `/api/` con las tres operaciones de la tabla. La respuesta de una incidencia tiene `id`, `titulo`, `estado`, `proyecto` (el *slug*), `autor` (el nombre de usuario) y `num_comentarios`. La entrada para crear tiene `titulo` (de 3 a 200 caracteres) y `descripcion` (opcional, vacía por defecto). Crear exige un usuario con sesión, que será el autor.

<details class="ej" markdown="1">
<summary>Pista: el orden de los imports</summary>

Importa `ninja` **después** de `django.setup()`: `NinjaAPI` lee ajustes al importarse y crear la API (capítulo 21). Es el mismo motivo por el que tus modelos no pueden importarse antes de que el registro de apps esté listo (capítulo 2). En un proyecto con ficheros, el problema no existe: `api.py` se importa desde `urls.py`, que Django carga después del arranque.
</details>

<details class="ej" markdown="1">
<summary>Pista: <code>proyecto</code> y <code>autor</code> como texto</summary>

Un `Schema` de Ninja es un modelo de Pydantic que lee los atributos del objeto (el `from_attributes` del capítulo 24 de *SQLAlchemy y Pydantic*). Un campo con `Field(alias="autor.username")` sigue el camino con puntos: lee `obj.autor.username`. Por eso importa el `select_related` de `incidencias_con_datos()`: sin él, serializar una lista de cien incidencias haría cien consultas de usuarios, escondidas dentro de la validación.
</details>

<details class="ej" markdown="1">
<summary>Pista: autenticación y respuesta 201</summary>

`auth=django_auth` (de `ninja.security`) usa la sesión de Django, la misma del admin, y responde 401 si `request.user` es anónimo. Como autentica con una *cookie*, comprueba CSRF (capítulo 19); el cliente de pruebas lo desactiva, igual que con las vistas normales. Para el 201, declara `response={201: IncidenciaOut}` y devuelve una tupla `(201, objeto)`. Y devuelve la incidencia recargada con `incidencias_con_datos().get(pk=...)`: la que acabas de crear no tiene la anotación `num_comentarios`.
</details>

## Etapa 5: la tarea

- `notificar_incidencia(incidencia_id)`: una tarea (`@task`) que envía un correo al `responsable_email` del proyecto con el asunto `[<slug>] Nueva incidencia: <título>` y devuelve el número de correos enviados.
- `crear_incidencia(proyecto, autor, titulo, descripcion="")`: crea la incidencia dentro de una transacción y **encola la tarea cuando la transacción se confirme**. La API la usa para crear.

<details class="ej" markdown="1">
<summary>Pista: ¿por qué <code>on_commit</code> y no <code>enqueue</code> directamente?</summary>

Con el `ImmediateBackend`, `enqueue` ejecuta la tarea en el momento. Si la transacción que crea la incidencia se deshace después, el responsable habrá recibido un aviso de algo que no existe. Con un *backend* real es peor: el *worker* puede recoger la tarea antes del *commit*, buscar la incidencia por su id y no encontrarla (capítulo 23). `transaction.on_commit(partial(notificar_incidencia.enqueue, incidencia.pk))` lo arregla. El `partial` fija el argumento ahora; una `lambda: notificar_incidencia.enqueue(incidencia.pk)` también valdría. La prueba abre una transacción, captura los `on_commit` con `TestCase.captureOnCommitCallbacks()` y la deshace: no debe salir ningún correo.
</details>

<details class="ej" markdown="1">
<summary>Pista: el argumento es un id, no la incidencia</summary>

Los argumentos de una tarea tienen que ser JSON: un *backend* real los guarda en una cola o en una tabla y los recupera en otro proceso (capítulo 23). Pasar el id obliga a la tarea a leer la incidencia de la base de datos **cuando se ejecuta**, con los datos de ese momento. La tarea también tiene que estar definida a nivel de módulo, que es lo que comprueba `validate_task`. En el script, «nivel de módulo» es `__main__`, y funciona con `ImmediateBackend`; un *worker* real necesitaría poder importarla por su ruta, así que en un proyecto va en `incidencias/tasks.py`.
</details>

## Etapa 6: presupuestos de consultas

No hay piezas nuevas. Las pruebas miden cada página con 2 incidencias y con 12, y exigen:

- la página del proyecto y el listado de la API: el **mismo número** de consultas con 2 y con 12, y como mucho 2;
- el listado del admin: el mismo número con 2 y con 12;
- el detalle de la API: 1 consulta;
- crear por la API: como mucho 9 consultas, contando la tarea y el `BEGIN`/`COMMIT`.

<details class="ej" markdown="1">
<summary>Pista: si un presupuesto falla</summary>

Mide tú con `CaptureQueriesContext` y mira el SQL de `ctx.captured_queries`: casi siempre es una consulta repetida que solo cambia en un `WHERE ... = <id>`, la firma del N+1. En la vista y la API, revisa que todo pase por `incidencias_con_datos()`; en el admin, la columna de comentarios. Una forma de cazar todas las cargas perezosas a la vez es añadir `.fetch_mode(models.FETCH_RAISE)` a la consulta mientras desarrollas (capítulo 10): la que se te haya escapado lanzará `FieldFetchBlocked` en la línea exacta.
</details>

## Para ir más allá

- Pasa la aplicación a ficheros de verdad (`models.py`, `admin.py`, `api.py`, `tasks.py`, `urls.py`), con un `settings.py` que lea el entorno (capítulo 26), y convierte `comprobar` en tests de pytest-django con las fixtures `client`, `admin_client` y `django_assert_max_num_queries` (capítulo 25).
- Añade una segunda migración con un campo `prioridad` y una migración de datos con `RunPython` que la rellene según el título (capítulo 13). Comprueba que es reversible.
- Añade `POST /api/incidencias/{id}/comentarios` y que el autor de la incidencia reciba un aviso. ¿Qué pasa si quien comenta es el propio autor?
- Pagina el listado de la API con `@paginate` y `CursorPagination` (capítulo 21) y vuelve a comprobar el presupuesto de consultas: la paginación añade un `COUNT`.
- Haz async la vista de la API de detalle con `aget` (capítulo 6) y pruébala con `AsyncClient`. ¿Qué pasa con `incidencia.autor.username` si quitas el `select_related`?
- Despliégala con Gunicorn detrás de un proxy y pasa `check --deploy` sin avisos (capítulo 26).

## Solución

<details class="ej" markdown="1">
<summary>Ver la solución completa (intenta antes hacerlo tú)</summary>

```python
import os, sys
from functools import partial
from pathlib import Path

import django
from django.conf import settings

# --- Etapa 1: el paquete en disco, los ajustes y los modelos ---
sys.path.insert(0, os.getcwd())
for carpeta in ("incidencias/migrations", "incidencias/templates/incidencias"):
    Path(carpeta).mkdir(parents=True, exist_ok=True)
Path("incidencias/__init__.py").write_text("")
Path("incidencias/migrations/__init__.py").write_text("")
Path("incidencias/templates/incidencias/proyecto.html").write_text("""\
<h1>{{ proyecto.nombre }}</h1>
<ul>
{% for incidencia in incidencias %}
  <li>{{ incidencia.titulo }} · {{ incidencia.autor.username }} ({{ incidencia.num_comentarios }} comentarios)</li>
{% empty %}
  <li>No hay incidencias abiertas.</li>
{% endfor %}
</ul>
""")

settings.configure(
    DEBUG=False,
    SECRET_KEY="solo-para-el-proyecto",
    ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
                    "django.contrib.sessions", "django.contrib.messages", "incidencias"],
    MIDDLEWARE=["django.contrib.sessions.middleware.SessionMiddleware",
                "django.middleware.csrf.CsrfViewMiddleware",
                "django.contrib.auth.middleware.AuthenticationMiddleware",
                "django.contrib.messages.middleware.MessageMiddleware"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
                "OPTIONS": {"context_processors": ["django.template.context_processors.request",
                                                   "django.contrib.auth.context_processors.auth",
                                                   "django.contrib.messages.context_processors.messages"]}}],
    TASKS={"default": {"BACKEND": "django.tasks.backends.immediate.ImmediateBackend"}},
    DEFAULT_FROM_EMAIL="avisos@incidencias.example.com",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
django.setup()

from django.db import models, transaction
from django.db.models import Count


class Proyecto(models.Model):
    nombre = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    responsable_email = models.EmailField()

    class Meta:
        app_label = "incidencias"

    def __str__(self):
        return self.nombre


class Incidencia(models.Model):
    class Estado(models.TextChoices):
        ABIERTA = "abierta", "Abierta"
        CERRADA = "cerrada", "Cerrada"

    proyecto = models.ForeignKey(Proyecto, on_delete=models.CASCADE, related_name="incidencias")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="incidencias")
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.ABIERTA)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "incidencias"
        ordering = ["id"]
        indexes = [models.Index(fields=["proyecto", "estado"], name="incidencia_proyecto_estado_idx")]

    def __str__(self):
        return self.titulo


class Comentario(models.Model):
    incidencia = models.ForeignKey(Incidencia, on_delete=models.CASCADE, related_name="comentarios")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    texto = models.TextField()
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "incidencias"
        ordering = ["id"]


def incidencias_con_datos():
    return (Incidencia.objects.select_related("proyecto", "autor")
            .annotate(num_comentarios=Count("comentarios")))

# --- Etapa 2: el admin ---
from django.contrib import admin


class ComentarioInline(admin.TabularInline):
    model = Comentario
    extra = 0
    raw_id_fields = ["autor"]


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "slug", "responsable_email"]
    prepopulated_fields = {"slug": ["nombre"]}


@admin.register(Incidencia)
class IncidenciaAdmin(admin.ModelAdmin):
    list_display = ["titulo", "proyecto", "autor", "estado", "comentarios"]
    list_filter = ["estado", "proyecto"]
    search_fields = ["titulo"]
    list_select_related = ["proyecto", "autor"]
    raw_id_fields = ["autor"]
    inlines = [ComentarioInline]
    actions = ["cerrar"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(num_comentarios=Count("comentarios"))

    @admin.display(description="Comentarios", ordering="num_comentarios")
    def comentarios(self, obj):
        return obj.num_comentarios

    @admin.action(description="Cerrar las incidencias seleccionadas")
    def cerrar(self, request, queryset):
        cerradas = queryset.update(estado=Incidencia.Estado.CERRADA)
        self.message_user(request, f"{cerradas} incidencias cerradas")

# --- Etapa 3: la vista con plantilla ---
from django.shortcuts import get_object_or_404, render


def proyecto_detalle(request, slug):
    proyecto = get_object_or_404(Proyecto, slug=slug)
    abiertas = incidencias_con_datos().filter(proyecto=proyecto, estado=Incidencia.Estado.ABIERTA)
    return render(request, "incidencias/proyecto.html", {"proyecto": proyecto, "incidencias": abiertas})

# --- Etapa 5: la tarea y el servicio ---
from django.core.mail import send_mail
from django.tasks import task


@task
def notificar_incidencia(incidencia_id):
    incidencia = Incidencia.objects.select_related("proyecto").get(pk=incidencia_id)
    return send_mail(
        subject=f"[{incidencia.proyecto.slug}] Nueva incidencia: {incidencia.titulo}",
        message=incidencia.descripcion,
        from_email=None,
        recipient_list=[incidencia.proyecto.responsable_email],
    )


def crear_incidencia(proyecto, autor, titulo, descripcion=""):
    with transaction.atomic():
        incidencia = Incidencia.objects.create(proyecto=proyecto, autor=autor, titulo=titulo,
                                               descripcion=descripcion)
        transaction.on_commit(partial(notificar_incidencia.enqueue, incidencia.pk))
    return incidencia

# --- Etapa 4: la API con Ninja (después de django.setup) ---
from ninja import Field, NinjaAPI, Schema
from ninja.security import django_auth

api = NinjaAPI(title="Incidencias")


class IncidenciaIn(Schema):
    titulo: str = Field(min_length=3, max_length=200)
    descripcion: str = ""


class IncidenciaOut(Schema):
    id: int
    titulo: str
    estado: str
    proyecto: str = Field(alias="proyecto.slug")
    autor: str = Field(alias="autor.username")
    num_comentarios: int


@api.get("/proyectos/{slug}/incidencias", response=list[IncidenciaOut])
def listar(request, slug: str, estado: str | None = None):
    proyecto = get_object_or_404(Proyecto, slug=slug)
    consulta = incidencias_con_datos().filter(proyecto=proyecto)
    if estado:
        consulta = consulta.filter(estado=estado)
    return consulta


@api.post("/proyectos/{slug}/incidencias", response={201: IncidenciaOut}, auth=django_auth)
def crear(request, slug: str, datos: IncidenciaIn):
    proyecto = get_object_or_404(Proyecto, slug=slug)
    incidencia = crear_incidencia(proyecto, request.user, datos.titulo, datos.descripcion)
    return 201, incidencias_con_datos().get(pk=incidencia.pk)


@api.get("/incidencias/{incidencia_id}", response=IncidenciaOut)
def detalle(request, incidencia_id: int):
    return get_object_or_404(incidencias_con_datos(), pk=incidencia_id)

# --- URLs ---
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("proyectos/<slug:slug>/", proyecto_detalle),
    path("api/", api.urls),
]

app = sys.modules[__name__]
print(comprobar(app))  # => todas las pruebas superadas
```

Detalles que merece la pena mirar:

- **La migración es de verdad.** El fichero `incidencias/migrations/0001_initial.py` lo escribe el autodetector a partir del registro de apps, aunque los modelos estén en `__main__`: compara el estado del proyecto (vacío) con los modelos registrados y genera tres `CreateModel` y un `AddIndex` (capítulo 13). `makemigrations --check --dry-run` termina con `SystemExit` si queda algún cambio sin migrar; es una buena comprobación para CI.
- **`DEBUG=False` en los ajustes.** Las pruebas no lo necesitan, pero así el proyecto se parece a producción: `CaptureQueriesContext` funciona igual porque activa `force_debug_cursor` (capítulo 25), y si una prueba depende de la página de error técnica, lo notarás.
- **Las consultas de crear.** Son 8 en mis pruebas: sesión, usuario y proyecto; `BEGIN`, `INSERT` y `COMMIT`; la lectura de la tarea, que se ejecuta en el `on_commit`, y la recarga para la respuesta. Que la tarea aparezca **después** del `COMMIT` es justo lo que querías.
- **La columna del admin.** Sustituye `obj.num_comentarios` por `obj.comentarios.count()` y el presupuesto de la etapa 6 falla: es el N+1 típico de `list_display` (capítulo 17). En cambio, quitar `list_select_related` no rompe nada, porque el admin ya hace `select_related` de las claves ajenas que aparecen **como campos** en `list_display` (`"proyecto"` y `"autor"`); no lo haría con un método ni con una ruta como `"proyecto__responsable"` (capítulo 17).
- **Un solo sitio para cargar incidencias.** La vista, el listado, el detalle y la respuesta de crear usan `incidencias_con_datos()`. Si mañana la API devuelve el email del responsable, el `select_related("proyecto")` ya está ahí.
- **El servicio no sabe nada de HTTP.** `crear_incidencia` recibe objetos y devuelve un objeto; la API traduce HTTP a esa llamada. Puedes usarlo desde un comando de gestión, desde el admin o desde un test, y la garantía de «aviso solo si se confirma» viaja con él.
- **Lo que falta para producción** está en el capítulo 26: los ajustes desde el entorno, `check --deploy`, un *backend* de tareas con *worker* (el `ImmediateBackend` ejecuta la tarea dentro de la petición, así que un SMTP lento la frena), `LOGGING` y un servidor de aplicaciones.
</details>
