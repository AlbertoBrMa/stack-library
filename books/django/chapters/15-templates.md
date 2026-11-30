# Plantillas

Con FastAPI devuelves JSON y el HTML lo pinta otro: una aplicación de React, una app móvil. Django nació para lo contrario: el servidor genera el HTML completo de cada página. Para eso trae su propio lenguaje de plantillas (*Django Template Language*, DTL), limitado a propósito: no puedes llamar a una función con argumentos ni escribir expresiones de Python. La idea es que la lógica viva en la vista y la plantilla solo presente datos.

En este capítulo vas a abrir el motor: cómo un texto con `{{ }}` y `{% %}` se convierte en una lista de nodos (`Lexer` y `Parser` de `django/template/base.py`), cómo se renderiza contra una pila de diccionarios (`Context`, en `context.py`), por qué las plantillas se compilan una sola vez (`engine.py` y el *loader* con caché), cómo funciona la herencia (`loader_tags.py`), el autoescapado que te protege del XSS y cómo romperlo sin querer, las etiquetas propias, los *partials* de la 6.0 y cuándo cambiar a Jinja2.

## Un proyecto con plantillas en memoria

Los ejemplos guardan las plantillas en un diccionario con el *loader* `locmem`, envuelto en el *loader* con caché, igual que en producción. También se configura el *backend* de Jinja2 (Jinja2 ya está instalado, porque lo trae `fastapi[standard]`):

```python
import sys
import types

import django
import jinja2
from django.apps import AppConfig
from django.conf import settings

class TiendaConfig(AppConfig):
    name = "tienda"
    label = "tienda"
    path = "."

modulo = types.ModuleType("tienda"); modulo.__path__ = []
apps_mod = types.ModuleType("tienda.apps"); apps_mod.TiendaConfig = TiendaConfig
sys.modules["tienda"] = modulo; sys.modules["tienda.apps"] = apps_mod

PLANTILLAS = {
    "base.html": "<title>{% block titulo %}Tienda{% endblock %}</title>\n"
                 "<main>{% block contenido %}{% endblock %}</main>",
    "lista.html": '{% extends "base.html" %}'
                  "{% block titulo %}Productos · {{ block.super }}{% endblock %}"
                  "{% block contenido %}{% for p in productos %}{% partial fila %}{% endfor %}{% endblock %}"
                  "{% partialdef fila %}<li>{{ p.nombre }} ({{ forloop.counter }}/{{ forloop.length }})</li>"
                  "{% endpartialdef %}",
}

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    INSTALLED_APPS=["django.contrib.contenttypes", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    TEMPLATES=[
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "OPTIONS": {"loaders": [
                ("django.template.loaders.cached.Loader", [("django.template.loaders.locmem.Loader", PLANTILLAS)]),
            ]},
        },
        {
            "BACKEND": "django.template.backends.jinja2.Jinja2",
            "OPTIONS": {"loader": jinja2.DictLoader({"saludo.html": "Hola {{ nombre.upper() }} {{ precio(3) }}"})},
        },
    ],
)
django.setup()
```

`TEMPLATES` es una lista de *backends*. Cada uno es una clase de `django/template/backends/` que adapta un motor concreto a una interfaz común (`get_template`, `from_string` y un `Template` con `render(context, request)`). `DjangoTemplates` envuelve un `django.template.Engine`; `Jinja2` envuelve un `jinja2.Environment`. `django.template.loader.get_template` los prueba en orden hasta que uno encuentra la plantilla.

## Del texto a los *tokens*: el `Lexer`

El primer paso es trocear. `Lexer.tokenize` parte el texto con una sola expresión regular, `tag_re = re.compile(r"({%.*?%}|{{.*?}}|{#.*?#})")`. Como el patrón tiene un grupo, `re.split` devuelve alternativamente texto y etiquetas, y el *lexer* solo tiene que ir cambiando un booleano `in_tag`:

```python
from django.template.base import Lexer

for token in Lexer("Hola {{ usuario.nombre|upper }}{% if vip %} ⭐{% endif %}{# nota #}").tokenize():
    print(token.token_type.name, repr(token.contents))
```

```text
TEXT 'Hola '
VAR 'usuario.nombre|upper'
BLOCK 'if vip'
TEXT ' ⭐'
BLOCK 'endif'
COMMENT 'nota'
```

Cuatro tipos (`TokenType`): texto, variable, bloque y comentario. El *lexer* no entiende nada de lo que hay dentro: ni qué es `if` ni qué es `upper`. Dos consecuencias prácticas salen de esa expresión regular: una etiqueta no puede ocupar varias líneas (`.` no casa con `\n`, así que `{% if` con un salto de línea dentro queda como texto) y no hay forma de escapar `{{` salvo con `{% verbatim %}`, que el *lexer* trata como caso especial.

## Del *token* al nodo: el `Parser`

`Parser.parse` recorre los *tokens* y construye una `NodeList`, una lista de objetos `Node`:

- un `TEXT` se convierte en `TextNode`;
- un `VAR`, en `VariableNode`, con una `FilterExpression` que ya ha separado la variable (`usuario.nombre`) de sus filtros (`upper`), resueltos contra las funciones registradas;
- un `BLOCK` se busca por su primera palabra en `self.tags`, un diccionario `nombre → función de compilación`, y se llama a esa función con el *parser* y el *token*. Lo que devuelve es el nodo.

Las etiquetas con cuerpo (`if`, `for`, `block`) usan el mismo *parser* de forma recursiva: la función de `if` llama a `parser.parse(("elif", "else", "endif"))`, que consume *tokens* hasta encontrar uno de esos y devuelve los nodos del cuerpo. Así se construye el árbol:

```python
from django.template import Context, engines

motor = engines["django"].engine  # el Engine que hay dentro del backend
plantilla = motor.from_string("Hola {{ usuario.nombre|upper }}{% if vip %} ⭐{% endif %}")
print(plantilla.nodelist)  # => [<TextNode: 'Hola '>, <Variable Node: usuario.nombre|upper>, <IfNode>]
print(plantilla.render(Context({"usuario": {"nombre": "ana"}, "vip": True})))  # => Hola ANA ⭐
```

Fíjate en el orden: la compilación ocurre en `Template.__init__` (`compile_nodelist`), y renderizar es solo `self.nodelist.render(context)`, que llama a `render` de cada nodo y concatena. Una etiqueta desconocida o un filtro que no existe fallan **al compilar**, con `TemplateSyntaxError`, aunque estén dentro de un `{% if False %}`. Una variable que no existe, en cambio, no falla nunca, como verás enseguida.

## El `Context`: una pila de diccionarios

`Context` (en `context.py`) guarda una lista de diccionarios, `dicts`. Buscar una variable recorre la pila desde arriba; asignar escribe en el diccionario de arriba. `push()` añade un nivel y `pop()` lo quita. Es como el encadenamiento de ámbitos de Python (capítulo 10 de *Python por dentro*):

```python
contexto = Context({"nombre": "Ana"})
with contexto.push(nombre="Luis", rol="admin"):
    print(contexto["nombre"], contexto["rol"])  # => Luis admin
print(contexto["nombre"], "rol" in contexto)  # => Ana False
print(len(contexto.dicts))  # => 2
```

Los dos diccionarios son el de los *builtins* (`True`, `False` y `None`) y el tuyo. Las etiquetas con ámbito propio, como `{% for %}` y `{% with %}`, hacen `with context.push():` al renderizar, y por eso `forloop` y la variable del bucle desaparecen al salir. `RequestContext` añade los *context processors*: funciones que reciben la petición y devuelven variables para todas las plantillas (`request`, `user`, `messages`, `csrf_token`…). Se ejecutan en cada renderizado, así que uno lento se paga en cada página.

Hay un segundo almacén, `context.render_context`, con su propia pila: uno por plantilla en curso. Ahí guardan los nodos su estado de renderizado. Por ejemplo, `{% cycle %}` guarda su iterador en `render_context[self]`, nunca en `self`. Tiene que ser así porque los nodos **se comparten**: la misma plantilla compilada sirve a todas las peticiones de todos los hilos (capítulo 6). Una etiqueta propia que guarda estado en `self` funciona en tus pruebas y mezcla datos entre usuarios en producción.

## Resolver `{{ a.b.c }}`

`Variable._resolve_lookup` resuelve cada parte separada por puntos probando, en este orden:

1. índice de diccionario: `actual["b"]`;
2. atributo: `getattr(actual, "b")`;
3. índice de lista: `actual[int("b")]`.

Y si el resultado es invocable, **lo llama sin argumentos**. Así es como `{{ pedido.total }}` funciona tanto si `total` es un campo como si es un método, y como `{{ cliente.pedidos.count }}` lanza una consulta desde la plantilla. Si algo falla, el resultado es `string_if_invalid`, que por defecto es la cadena vacía. Hay dos frenos: si el invocable tiene `alters_data = True`, no se llama; y si tiene `do_not_call_in_templates = True`, se devuelve sin llamar (lo usan las enumeraciones de `models.TextChoices`):

```python
from django.db import connection, models
from django.test.utils import CaptureQueriesContext

class Categoria(models.Model):
    nombre = models.CharField(max_length=50)
    class Meta:
        app_label = "tienda"

class Producto(models.Model):
    nombre = models.CharField(max_length=50)
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE)
    class Meta:
        app_label = "tienda"

with connection.schema_editor() as editor:
    editor.create_model(Categoria)
    editor.create_model(Producto)
cafe = Categoria.objects.create(nombre="Café")
for nombre in ("Arábica", "Robusta", "Moca"):
    Producto.objects.create(nombre=nombre, categoria=cafe)

borrar = motor.from_string("[{{ p.delete }}] [{{ p.no_existe.ni_esto }}] [{{ p.nombre.upper }}]")
p = Producto.objects.first()
print(borrar.render(Context({"p": p})))  # => [] [] [ARÁBICA]
print(Producto.objects.count())  # => 3

lista = motor.from_string("{% for p in productos %}{{ p.nombre }} ({{ p.categoria.nombre }}) {% endfor %}")
with CaptureQueriesContext(connection) as consultas:
    lista.render(Context({"productos": Producto.objects.all()}))
print(len(consultas))  # => 4
```

`{{ p.delete }}` no borra nada porque `Model.delete` lleva `alters_data = True`. Un error de escritura (`p.no_existe`) no avisa: sale vacío. Y la plantilla hace **N+1 consultas** (capítulo 10): una para la lista y una por producto al leer `p.categoria`. La plantilla no sabe nada de SQL; quien la escribe tampoco suele mirarlo. La solución está en la vista (`select_related("categoria")`) o, en la 6.1, en `fetch_mode(FETCH_PEERS)`. Para cazar variables mal escritas en desarrollo, configura `string_if_invalid` con algo visible, como `"¡¡%s!!"`, aunque rompe algunas plantillas del admin que cuentan con la cadena vacía.

## El motor, los *loaders* y la caché de plantillas

Compilar es caro (expresiones regulares, búsqueda de etiquetas, construcción del árbol) y renderizar es relativamente barato. Por eso `Engine.get_template` pasa por los *loaders*, y el primero es `django.template.loaders.cached.Loader`, que guarda la `Template` compilada en `get_template_cache` y la devuelve en las peticiones siguientes:

```python
backend = engines["django"]
t1 = backend.get_template("lista.html")
t2 = backend.get_template("lista.html")
print(type(t1).__module__, t1 is t2, t1.template is t2.template)  # => django.template.backends.django False True
```

El `Template` del *backend* es un envoltorio nuevo en cada llamada, pero la plantilla compilada de dentro es la misma. Desde la 4.1, `Engine` activa el *loader* con caché por defecto **también con `DEBUG=True`**: el servidor de desarrollo lo vacía cuando cambia una plantilla (`django/template/autoreload.py`). Si defines `loaders` a mano, como aquí, la caché es cosa tuya: sin el envoltorio `cached.Loader`, cada `render` recompila.

Los *loaders* buscan en este orden: `filesystem.Loader` busca en `DIRS` y `app_directories.Loader` en la carpeta `templates/` de cada app de `INSTALLED_APPS`, **en el orden de la lista**. Por eso, para sobrescribir una plantilla del admin, pones tu app antes que `django.contrib.admin`, o usas `DIRS`.

## Herencia: `extends` y `block`

`{% extends "base.html" %}` tiene que ser la primera etiqueta de la plantilla. La función que lo compila (`do_extends`, en `loader_tags.py`) recoge todos los `BlockNode` hijos y crea un `ExtendsNode`. Al renderizar, `ExtendsNode.render`:

1. carga y compila la plantilla padre (pasando por la caché);
2. crea un `BlockContext` en `render_context` y apila en él los bloques de la hija y, debajo, los del padre;
3. renderiza **el padre**. Cada `BlockNode` del padre, al renderizarse, saca de la pila el bloque más específico con su nombre y renderiza ese.

`{{ block.super }}` es una variable más: `BlockNode.render` pone en el contexto `block`, y su método `super()` renderiza el siguiente bloque de la pila. Todo lo que la hija tenga fuera de los bloques se ignora.

```python
productos = [{"nombre": "Café"}, {"nombre": "<b>Té</b>"}]
print(backend.get_template("lista.html").render({"productos": productos}))
```

```text
<title>Productos · Tienda</title>
<main><li>Café (1/2)</li><li>&lt;b&gt;Té&lt;/b&gt; (2/2)</li></main>
```

`forloop.length` es nuevo en la 6.0. Y el `<b>` del segundo producto ha salido escapado. De eso va la siguiente sección.

## Autoescapado y XSS

Si un usuario se llama `<script>robar()</script>` y lo pintas tal cual, el navegador ejecuta su código en tu página: es un XSS (*cross-site scripting*), con acceso a todo lo que puede hacer tu JavaScript. Django lo evita escapando **toda** variable al renderizarla. `VariableNode.render` termina en `render_value_in_context`, que, con `context.autoescape` activo, llama a `conditional_escape`. Esta escapa `&`, `<`, `>`, `"` y `'`, **salvo que el valor esté marcado como seguro**: una instancia de `SafeData` (como `SafeString`, que devuelve `mark_safe`) o un objeto con método `__html__`.

```python
from django.utils.html import format_html
from django.utils.safestring import mark_safe

xss = "<script>robar()</script>"
t = motor.from_string("{{ v }} | {{ v|safe }} | {% autoescape off %}{{ v }}{% endautoescape %}")
print(t.render(Context({"v": xss})))  # => &lt;script&gt;robar()&lt;/script&gt; | <script>robar()</script> | <script>robar()</script>
print(t.render(Context({"v": "O'Brien"})).split(" | ")[0])  # => O&#x27;Brien

def enlace_malo(nombre):
    return mark_safe(f"<a href='/u/'>{nombre}</a>")

def enlace_bueno(nombre):
    return format_html("<a href='/u/'>{}</a>", nombre)

print(motor.from_string("{{ e }}").render(Context({"e": enlace_malo(xss)})))  # => <a href='/u/'><script>robar()</script></a>
print(motor.from_string("{{ e }}").render(Context({"e": enlace_bueno(xss)})))  # => <a href='/u/'>&lt;script&gt;robar()&lt;/script&gt;</a>
```

`mark_safe` no escapa nada: solo promete que el texto ya es seguro. Si lo envuelves alrededor de datos del usuario, has abierto el agujero tú mismo. Es uno de los fallos más comunes en código generado por IA: ve HTML escapado donde esperaba etiquetas y "lo arregla" con `mark_safe` o `|safe`. `format_html` es la versión correcta: escapa cada argumento y marca como seguro el resultado.

El escapado HTML **no basta en todos los contextos**:

- **Atributos sin comillas**: `<div class={{ clase }}>` permite inyectar atributos con un espacio. Pon siempre comillas.
- **URLs**: `href="{{ url }}"` con `javascript:alert(1)` no tiene nada que escapar. Valida el esquema en el servidor.
- **Dentro de `<script>`**: el escapado HTML no protege JavaScript. Para pasar datos, usa `{{ datos|json_script:"id" }}`, que genera un `<script type="application/json">` con los caracteres peligrosos escapados, y léelo con `JSON.parse`.

La CSP de la 6.0 (capítulo 19) añade una segunda línea de defensa: aunque se cuele un `<script>`, el navegador no lo ejecuta si no lleva el *nonce*.

## Filtros y etiquetas propios

Los filtros y las etiquetas se registran en una `Library` (en `library.py`) dentro de un módulo `templatetags/` de una app, y se cargan con `{% load %}`, que copia sus diccionarios `tags` y `filters` en el *parser*. Aquí el módulo se crea en memoria y se pasa en `libraries` a un `Engine` nuevo:

```python
from django import template
from django.template import Engine, Node
from django.utils.html import conditional_escape

register = template.Library()

@register.filter(needs_autoescape=True)
def resaltar(texto, palabra, autoescape=True):
    escapar = conditional_escape if autoescape else (lambda x: x)
    texto, palabra = escapar(texto), escapar(palabra)
    return mark_safe(texto.replace(palabra, f"<mark>{palabra}</mark>"))

@register.simple_tag(takes_context=True)
def saludo(context, formal=False):
    return f"{'Buenos días' if formal else 'Hola'}, {context['nombre']}"

class MayusculasNode(Node):
    def __init__(self, nodelist):
        self.nodelist = nodelist

    def render(self, context):
        return self.nodelist.render(context).upper()

@register.tag
def mayusculas(parser, token):
    nodelist = parser.parse(("endmayusculas",))
    parser.delete_first_token()
    return MayusculasNode(nodelist)

mis_tags = types.ModuleType("mis_tags"); mis_tags.register = register
sys.modules["mis_tags"] = mis_tags
otro_motor = Engine(libraries={"mis_tags": "mis_tags"})

t = otro_motor.from_string("{% load mis_tags %}{{ texto|resaltar:'café' }} · {% saludo formal=True %} · "
                           "{% mayusculas %}hola {{ nombre }}{% endmayusculas %}")
print(t.render(Context({"texto": "<i>café</i> solo", "nombre": "<Ana>"})))
```

```text
&lt;i&gt;<mark>café</mark>&lt;/i&gt; solo · Buenos días, &lt;Ana&gt; · HOLA &LT;ANA&GT;
```

Tres niveles de control:

- **`filter`**: una función. Con `needs_autoescape=True` recibe si el autoescapado está activo y se responsabiliza de escapar la entrada antes de devolver HTML seguro. El error típico es hacer `mark_safe(texto.replace(...))` sin escapar antes el `texto`: un XSS con forma de filtro inocente.
- **`simple_tag`**: una función con argumentos; Django parsea los argumentos y **escapa el resultado** si el autoescapado está activo (por eso `<Ana>` sale escapado). `simple_block_tag` (5.2) hace lo mismo, pero recibe además el contenido entre la etiqueta de apertura y la de cierre. `inclusion_tag` renderiza otra plantilla.
- **Etiqueta de bajo nivel**: una función de compilación que recibe el *parser* y devuelve un `Node`. Es lo que hacen `if`, `for` o `block` por dentro. Fíjate en `parser.parse(("endmayusculas",))` y `delete_first_token()`: el mismo patrón recursivo de antes. Y en que `MayusculasNode` no guarda nada del renderizado en `self`.

## *Partials* (6.0)

Con htmx o con peticiones que sustituyen un trozo de página, necesitas renderizar un fragmento y también la página completa que lo contiene. Hasta la 6.0, eso obligaba a sacar el fragmento a otro fichero e incluirlo con `{% include %}`. Los *partials* (antes, el paquete externo `django-template-partials`) lo dejan en la misma plantilla:

- `{% partialdef fila %}…{% endpartialdef %}` define el fragmento. Por defecto no se pinta donde está; con `{% partialdef fila inline %}`, sí.
- `{% partial fila %}` lo pinta, con el contexto actual.
- `get_template("lista.html#fila")` devuelve **solo** el fragmento.

```python
fila = backend.get_template("lista.html#fila")
print(type(fila.template).__name__)  # => PartialTemplate
print(fila.render({"p": {"nombre": "Suelto"}, "forloop": {"counter": 1, "length": 1}}))  # => <li>Suelto (1/1)</li>
```

Por dentro, la función de `partialdef` (en `defaulttags.py`) compila el cuerpo y lo guarda como un `PartialTemplate` en `parser.extra_data["partials"]`, que `Template.compile_nodelist` copia en `template.extra_data`. `Engine.get_template` separa el nombre por `#`, carga y compila la plantilla completa (con la caché) y devuelve el *partial* de `extra_data`. `{% partial %}` no copia nodos: busca el *partial* por nombre al renderizar. En una vista, eso queda así:

```py
def lista(request):
    plantilla = "tienda/lista.html#fila" if request.headers.get("HX-Request") else "tienda/lista.html"
    return render(request, plantilla, {"productos": Producto.objects.select_related("categoria")})
```

## Jinja2

El *backend* `Jinja2` usa Jinja2 directamente. Su sintaxis es casi la misma, pero hay diferencias de fondo:

```python
saludo = engines["jinja2"].get_template("saludo.html")
print(saludo.render({"nombre": "<ana>", "precio": lambda n: f"{n * 1.5:.2f} €"}))  # => Hola &lt;ANA&gt; 4.50 €
```

- **Llamadas explícitas con argumentos**: `nombre.upper()` y `precio(3)`. Nada se llama solo, así que `{{ p.delete }}` no hace nada, pero `{{ p.delete() }}` borra el objeto.
- **Compila a código Python**. DTL interpreta el árbol de nodos en cada renderizado; Jinja2 genera una función de Python por plantilla. En plantillas con muchos bucles y filtros suele ser bastante más rápido, aunque en una página típica el tiempo se va en las consultas, no en la plantilla.
- **Autoescapado**: el *backend* de Django lo activa por defecto (`autoescape=True`), cosa que Jinja2 por sí solo no hace.
- **Lo que no tienes**: las etiquetas y filtros de Django (`{% url %}`, `{% csrf_token %}`, `|date`…). Se sustituyen por funciones que añades al `Environment` en un `environment` propio. El admin y muchas apps de terceros traen plantillas DTL, así que lo habitual es tener los dos *backends* a la vez.

La comparación con FastAPI es directa: `Jinja2Templates` de Starlette es un `Environment` de Jinja2 con un `TemplateResponse`. Con Django y Jinja2 tienes lo mismo, más los *context processors* y la integración con `render()`.

## Resumen

- `Lexer` trocea el texto con una expresión regular en *tokens* `TEXT`, `VAR`, `BLOCK` y `COMMENT`; `Parser` los convierte en una `NodeList`, llamando a la función de compilación de cada etiqueta, que a su vez llama a `parser.parse` para su cuerpo.
- Compilar ocurre una vez (`Template.__init__`), y el *loader* `cached.Loader`, activo por defecto, reutiliza la plantilla compilada. Los nodos se comparten entre hilos: el estado de renderizado va en `context.render_context`.
- `Context` es una pila de diccionarios; `for` y `with` apilan un nivel.
- `{{ a.b }}` prueba diccionario, atributo e índice, y llama a lo invocable sin argumentos (salvo `alters_data`). Los fallos son silenciosos, y los accesos a relaciones provocan N+1.
- Toda variable se escapa con `conditional_escape`, salvo que sea `SafeData`. `mark_safe` sobre datos del usuario es un XSS; usa `format_html`, y `json_script` para pasar datos a JavaScript.
- Etiquetas propias: `filter` (con `needs_autoescape`), `simple_tag`, `simple_block_tag`, `inclusion_tag` o una función de compilación que devuelve un `Node`.
- *Partials* (6.0): `partialdef`, `partial` y `plantilla#nombre` para renderizar un fragmento.
- Jinja2: llamadas explícitas, compilación a Python y más velocidad, pero sin las etiquetas de Django.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>{% if usuario.es_admin %}</code> con una errata (<code>usuario.es_amdin</code>) no da ningún error, pero <code>{% if usuario.es_admin %}</code> sin su <code>{% endif %}</code> sí?</summary>

Porque ocurren en momentos distintos. Cerrar etiquetas es cosa del *parser*, al compilar: la función de `if` llama a `parser.parse(("elif", "else", "endif"))`, se acaban los *tokens* sin encontrar el cierre y `unclosed_block_tag` lanza `TemplateSyntaxError`. Eso pasa en `Template.__init__`, antes de renderizar nada.

La variable se resuelve al renderizar, en `Variable._resolve_lookup`, que atrapa el fallo y devuelve `string_if_invalid`. En un `if`, eso es falso, y el bloque desaparece sin avisar. Es una decisión de diseño de DTL ("una plantilla no debe romper la página"), que en desarrollo puedes compensar con `string_if_invalid` y con tests que comprueben el HTML.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un filtro <code>iniciales</code> que convierta <code>"Ana María"</code> en <code>&lt;abbr title="Ana María"&gt;AM&lt;/abbr&gt;</code> sin abrir un XSS</summary>

```python
@register.filter
def iniciales(nombre):
    letras = "".join(parte[0] for parte in str(nombre).split() if parte)
    return format_html('<abbr title="{}">{}</abbr>', nombre, letras)

t = otro_motor.from_string("{% load mis_tags %}{{ n|iniciales }}")
print(t.render(Context({"n": "Ana María"})))  # => <abbr title="Ana María">AM</abbr>
print(t.render(Context({"n": '"><script>x()</script>'})))  # => <abbr title="&quot;&gt;&lt;script&gt;x()&lt;/script&gt;">&quot;</abbr>
```

`format_html` escapa cada argumento antes de insertarlo y devuelve un `SafeString`, así que el autoescapado no lo vuelve a escapar. Fíjate en que el `title` va entre comillas y que `"` también se escapa: el intento de cerrar el atributo no funciona. El filtro se registró en la misma `Library` después de crear `otro_motor`, y aun así se encuentra: `{% load %}` copia los filtros de la biblioteca en el momento de compilar cada plantilla.
</details>

<details class="ej" markdown="1">
<summary>3. Una página de pedidos tarda 2 segundos. El perfil dice que el 80 % del tiempo se va "en la plantilla". Un compañero propone pasar a Jinja2. ¿Qué miras antes?</summary>

Si "en la plantilla" incluye consultas. Como la plantilla llama a todo lo invocable y sigue relaciones, `{{ pedido.cliente.nombre }}` o `{{ pedido.lineas.count }}` dentro de un `{% for %}` lanzan una consulta por fila, y el perfilador las atribuye al renderizado. Cuenta las consultas con `CaptureQueriesContext`, `assertNumQueries` o la barra de depuración (capítulo 26). Lo normal es que el arreglo sea `select_related`, `prefetch_related` o `annotate(n_lineas=Count("lineas"))` en la vista (capítulos 9 y 10), o `fetch_mode(FETCH_PEERS)` en la 6.1.

Si después de eso el renderizado sigue siendo lento, mira si el *loader* con caché está activo (un `loaders` definido a mano sin `cached.Loader` recompila en cada petición) y si algún *context processor* hace trabajo caro. Jinja2 ayuda cuando el coste está de verdad en interpretar nodos (miles de filas, muchos filtros), y tiene un precio: reescribir plantillas y perder las etiquetas de Django.
</details>
