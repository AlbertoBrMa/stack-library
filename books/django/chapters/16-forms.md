# Formularios

Todo lo que llega en una petición es texto que no controlas: `request.POST["edad"]` es `"31"`, o `"treinta"`, o no está, o trae `<script>`. Antes de tocar la base de datos hay que convertirlo en valores de Python con el tipo correcto, decidir qué es un error y, si lo hay, volver a enseñar el formulario con lo que escribió el usuario y un mensaje al lado de cada campo. En FastAPI, la primera mitad la hace Pydantic (capítulos 1–9 de *SQLAlchemy y Pydantic*); la segunda, en una API JSON, no existe.

Los formularios de Django hacen las dos mitades: validan **y** pintan HTML. Vas a ver la metaclase que los declara, el orden exacto de `full_clean`, los *widgets*, cómo un `ModelForm` delega en el modelo y por qué `fields = "__all__"` es un agujero de seguridad, y al final la comparación con Pydantic y los *serializers*.

## La app de pruebas

Como siempre, Django arranca dentro del script; esta vez con `LANGUAGE_CODE="es"`, para que los mensajes de error salgan en español:

```python
import sys, types
import django
from django.apps import AppConfig
from django.conf import settings

class TiendaConfig(AppConfig):
    name = "tienda"
    label = "tienda"
    path = "."  # la app no tiene paquete en disco

modulo = types.ModuleType("tienda"); modulo.__path__ = []
apps_mod = types.ModuleType("tienda.apps"); apps_mod.TiendaConfig = TiendaConfig
sys.modules["tienda"] = modulo; sys.modules["tienda.apps"] = apps_mod

settings.configure(
    DEBUG=True,
    SECRET_KEY="solo-para-ejemplos",
    ALLOWED_HOSTS=["testserver"],
    LANGUAGE_CODE="es",
    INSTALLED_APPS=["django.contrib.contenttypes", "django.contrib.auth", "tienda.apps.TiendaConfig"],
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[],
)
django.setup()
```

## Declarar un formulario: otra metaclase

Un formulario se declara como un modelo: atributos de clase que son campos.

```python
from django import forms
from django.http import QueryDict

class AltaCliente(forms.Form):
    nombre = forms.CharField(max_length=50)
    edad = forms.IntegerField(min_value=18)
    email = forms.EmailField(required=False)
    boletin = forms.BooleanField(required=False)

print(list(AltaCliente.base_fields))  # => ['nombre', 'edad', 'email', 'boletin']
print(hasattr(AltaCliente, "nombre"))  # => False
```

La clase no tiene atributo `nombre`: lo ha quitado `DeclarativeFieldsMetaclass` (en `django/forms/forms.py`), la metaclase de `Form`. Su `__new__` sigue el patrón de `ModelBase` (capítulo 7; las metaclases, en el capítulo 12 de *Python por dentro*):

1. Saca de `attrs` los `Field` y los guarda, en orden, en `declared_fields`.
2. Recorre el MRO **al revés** acumulando los campos de cada base: se heredan y se pueden sustituir.
3. Un campo heredado puesto a `None` (`email = None`) desaparece.

El resultado queda en `base_fields`: la definición de **clase**, compartida por todas las instancias.

### Cada instancia copia sus campos

`BaseForm.__init__` hace `self.fields = copy.deepcopy(self.base_fields)`: cada formulario tiene **su propia copia** de los campos, con sus *widgets* y validadores. Eso permite ajustar campos por petición en `__init__`:

```python
CUENTAS = {"ana": ["ES01", "ES02"], "bea": ["ES03"]}

class Traspaso(forms.Form):
    origen = forms.ChoiceField()
    importe = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0)

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["origen"].choices = [(c, c) for c in CUENTAS[usuario]]

f = Traspaso({"origen": "ES03", "importe": "10"}, usuario="ana")
print(f.is_valid(), [e.code for e in f.errors.as_data()["origen"]])  # => False ['invalid_choice']
print(Traspaso(usuario="bea").fields["origen"].choices)  # => [('ES03', 'ES03')]
print(Traspaso.base_fields["origen"].choices)  # => []
```

Ana ha manipulado el `<select>` para sacar dinero de la cuenta de Bea, y el `ChoiceField` lo rechaza porque valida contra **sus** opciones. Esto es control de acceso: las opciones o el `queryset` de un `ModelChoiceField` filtrados por usuario impiden elegir lo que no es tuyo. Si modificaras `base_fields` en lugar de `self.fields`, las opciones de Ana se quedarían para la siguiente petición de cualquier otro usuario del proceso.

## Ligado o no ligado, y la validación perezosa

Un formulario está **ligado** (*bound*) si `data is not None or files is not None`. Sin datos sirve para pintar el HTML vacío (o con `initial`); con datos, para validarlos. Los datos suelen ser `request.POST`, un `QueryDict` de cadenas (capítulo 3):

```python
datos = QueryDict("nombre=+Ana+&edad=31&email=")
f = AltaCliente(datos)
print(f.is_bound, f._errors)  # => True None
print(f.is_valid())  # => True
print(f.cleaned_data)  # => {'nombre': 'Ana', 'edad': 31, 'email': '', 'boletin': False}
```

Crear el formulario no valida nada: `_errors` es `None`. La validación es **perezosa**, como los QuerySets del capítulo 8: la dispara la propiedad `errors`, que llama a `full_clean()` la primera vez y guarda el resultado; `is_valid()` es solo `self.is_bound and not self.errors`. Así que valida una sola vez, no se recalcula si cambias `f.data`, y `cleaned_data` no existe hasta entonces (`AttributeError`). El resultado ya trae tipos: `"31"` es `31`, `" Ana "` es `"Ana"` (`strip=True`) y `boletin`, que no venía, es `False` (lo explica el *widget*, más abajo).

Cuando algo falla, `errors` es un `ErrorDict` campo → `ErrorList`, y cada error lleva un **código**:

```python
f = AltaCliente({"nombre": "", "edad": "diez"})
print(f.is_valid())  # => False
print({c: [e.code for e in errs] for c, errs in f.errors.as_data().items()})  # => {'nombre': ['required'], 'edad': ['invalid']}
print(list(f.errors["edad"]))  # => ['Introduzca un número entero.']
print(f.cleaned_data)  # => {'email': '', 'boletin': False}
```

`as_data()` da las `ValidationError` con su código (lo que deberías comprobar en los tests: el texto cambia con el idioma), iterar da los mensajes y `str()` da HTML (`<ul class="errorlist">…`); para JSON está `get_json_data()`. Y en `cleaned_data` **no están los campos que fallan**.

## `full_clean` paso a paso

`full_clean` (en `forms.py`) es corto y conviene tenerlo delante:

```py
def full_clean(self):
    self._errors = ErrorDict(renderer=self.renderer)
    if not self.is_bound:
        return
    self.cleaned_data = {}
    if self.empty_permitted and not self.has_changed():
        return
    self._clean_fields()
    self._clean_form()
    self._post_clean()
```

Tres fases, en este orden y **sin cortocircuito**: aunque un campo falle, se validan los demás y se llama a `clean()`.

**Fase 1, `_clean_fields`.** Recorre los campos en orden. Para cada uno:

1. El *widget* extrae el valor crudo de `data` (`value_from_datadict`).
2. `Field.clean(valor)` ejecuta `to_python` (convierte: `"31"` → `31`, o lanza `invalid`), `validate` (`required`, las opciones de un `ChoiceField`) y `run_validators` (`max_length`, `min_value`, los tuyos), que no se ejecuta con valores vacíos y junta los errores de todos los validadores.
3. Si `clean` fue bien, guarda el valor en `cleaned_data[nombre]` y, si existe, llama a `clean_<nombre>()`; lo que devuelva **sustituye** el valor.
4. Si algo lanza `ValidationError`, `add_error(nombre, e)` lo apunta y el campo no entra en `cleaned_data`.

**Fase 2, `_clean_form`.** Llama a `clean()`. Si lanza `ValidationError`, el error va a `NON_FIELD_ERRORS` (la clave `"__all__"`, que lees con `non_field_errors()`). Si devuelve algo distinto de `None`, sustituye a `cleaned_data`.

**Fase 3, `_post_clean`.** En `Form` no hace nada. En `ModelForm` es donde entra el modelo (lo verás enseguida).

Míralo con una traza:

```python
traza = []

class Reserva(forms.Form):
    entrada = forms.DateField()
    salida = forms.DateField()
    personas = forms.IntegerField(min_value=1)

    def clean_personas(self):
        traza.append("clean_personas")
        n = self.cleaned_data["personas"]
        if n > 8:
            raise forms.ValidationError("Máximo 8 personas.", code="demasiadas")
        return n

    def clean(self):
        traza.append("clean")
        datos = super().clean()
        entrada, salida = datos.get("entrada"), datos.get("salida")
        if entrada and salida and salida <= entrada:
            self.add_error("salida", forms.ValidationError("Debe ser posterior a la entrada.", code="fechas"))
        return datos

r = Reserva({"entrada": "2026-12-10", "salida": "2026-12-08", "personas": "x"})
print(r.is_valid(), traza)  # => False ['clean']
print(sorted(r.errors))  # => ['personas', 'salida']
print(r.errors.as_data()["salida"][0].code, "salida" in r.cleaned_data)  # => fechas False

traza.clear()
r = Reserva({"entrada": "2026-12-10", "salida": "2026-12-12", "personas": "9"})
print(r.is_valid(), traza, r.errors.as_data()["personas"][0].code)  # => False ['clean_personas', 'clean'] demasiadas
```

`personas="x"` falla en `to_python`, así que `clean_personas` **no se llama**. Pero `clean()` sí, aunque falte un campo: por eso dentro de `clean()` se usa `datos.get(...)`. Con `datos["personas"]` tendrías un `KeyError` y un 500 justo cuando el usuario se equivoca, el bug más frecuente en los `clean()` que escribe una IA. `add_error("salida", ...)` pone el error junto al campo y **lo quita de `cleaned_data`**; si lanzas la `ValidationError`, va a `__all__`, arriba del formulario.

### Un campo propio

Una regla que se repite en varios formularios va en un `Field` propio, sobrescribiendo los pasos de `Field.clean`:

```python
class NIFField(forms.CharField):
    LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"

    def to_python(self, value):
        value = super().to_python(value)  # cadena recortada, o "" si viene vacío
        return value.upper().replace("-", "").replace(" ", "")

    def validate(self, value):
        super().validate(value)  # required
        if value and not (len(value) == 9 and value[:8].isdigit() and self.LETRAS[int(value[:8]) % 23] == value[8]):
            raise forms.ValidationError("NIF no válido.", code="nif")

class Factura(forms.Form):
    nif = NIFField()

print(Factura({"nif": " 12345678-z "}).is_valid())  # => True
print(NIFField().clean(" 12345678-z "))  # => 12345678Z
print(Factura({"nif": "12345678A"}).errors.as_data()["nif"][0].code)  # => nif
```

`to_python` normaliza y `validate` comprueba la letra de control. Si la regla también vale para el modelo, mejor un **validador** (una función que lanza `ValidationError`, en `validators=[...]`): modelos y formularios lo usan igual.

## *Widgets* y `BoundField`: la otra mitad

El campo decide **qué** es válido; el *widget*, **cómo** se pinta en HTML y cómo se lee del POST (`IntegerField` usa `NumberInput`; `BooleanField`, `CheckboxInput`). Y `f["nombre"]` no es el campo, sino un `BoundField` (`django/forms/boundfield.py`), que une campo, formulario y nombre para la plantilla:

```python
print(AltaCliente(initial={"nombre": "Ana"})["nombre"])  # => <input type="text" name="nombre" value="Ana" maxlength="50" required id="id_nombre">
print(AltaCliente({"nombre": "<b>x</b>", "edad": "x"})["nombre"])  # => <input type="text" name="nombre" value="&lt;b&gt;x&lt;/b&gt;" maxlength="50" required id="id_nombre">
```

`maxlength` y `required` salen del campo (`Field.widget_attrs`): comodidad del navegador, no seguridad. En un formulario ligado, el valor pintado es el que envió el usuario (`BoundField.value()`), **escapado** como cualquier variable de plantilla (capítulo 15), así que devolverlo con errores no abre un XSS.

Una casilla desmarcada **no se envía**, de modo que `CheckboxInput.value_from_datadict` interpreta «no está» como `False`; un `TextInput`, como `None`:

```python
casilla = forms.CheckboxInput()
print(casilla.value_from_datadict({}, {}, "boletin"))  # => False
print(casilla.value_omitted_from_data({}, {}, "boletin"))  # => False
print(forms.TextInput().value_from_datadict({}, {}, "nombre"))  # => None
```

`value_omitted_from_data` lo usa `ModelForm`: si un campo no venía y el modelo tiene `default`, se queda el valor por defecto. Para la casilla nunca es «omitido»: ausente significa desmarcada. Pintar el formulario entero (`{{ form }}`) pasa por el *renderer* (`FORM_RENDERER`) y las plantillas `django/forms/div.html` y compañía; para controlar el HTML, recorre los `BoundField` en tu plantilla (`{{ campo.label_tag }}`, `{{ campo }}`, `{{ campo.errors }}`).

## `ModelForm`: el modelo entra en la validación

Si el formulario crea o modifica un modelo, repetir los campos sería absurdo. `ModelForm` los genera:

```python
from django.db import connection, models
from django.test.utils import CaptureQueriesContext

class Cliente(models.Model):
    nombre = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    es_vip = models.BooleanField(default=False)
    alta = models.DateField(auto_now_add=True)

    class Meta:
        app_label = "tienda"

with connection.schema_editor() as e:
    e.create_model(Cliente)

class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nombre", "email"]

print({n: type(c).__name__ for n, c in ClienteForm.base_fields.items()})  # => {'nombre': 'CharField', 'email': 'EmailField'}
print(ClienteForm.base_fields["email"].max_length)  # => 254
```

`ModelFormMetaclass` llama a `fields_for_model`, que pide a cada campo del modelo su campo de formulario con `formfield()`: una FK da un `ModelChoiceField`, un campo con `choices` da un `TypedChoiceField`. Los campos que declares tú tienen prioridad. Y un `ModelForm` sin `fields` ni `exclude` lanza `ImproperlyConfigured` al **definir la clase**; verás por qué en la sección de asignación masiva.

### `_post_clean`: el modelo valida

Tras las fases 1 y 2, `BaseModelForm._post_clean` (en `django/forms/models.py`):

1. Calcula exclusiones (`_get_validation_exclusions`): los campos del modelo que no están en el formulario y los que ya fallaron en el formulario no se vuelven a validar.
2. Copia `cleaned_data` sobre `self.instance` con `construct_instance`, sin guardar nada.
3. Llama a `instance.full_clean(exclude=..., validate_unique=False, validate_constraints=False)`: los validadores de los campos del modelo y su `Model.clean()`.
4. Si `ModelForm.clean()` se ejecutó (activa `_validate_unique`), comprueba unicidad y restricciones con `validate_unique()` y `validate_constraints()`. **Eso es SQL**:

```python
f = ClienteForm({"nombre": "Ana", "email": "ana@example.com"})
with CaptureQueriesContext(connection) as consultas:
    print(f.is_valid())  # => True
print(len(consultas))  # => 1
print(consultas[0]["sql"])
c = f.save()
print(c.pk, c.es_vip)  # => 1 False

duplicado = ClienteForm({"nombre": "Otra", "email": "ana@example.com"})
print(duplicado.is_valid(), list(duplicado.errors["email"]))  # => False ['Ya existe Cliente con este Email.']
```

```text
SELECT 1 AS "a" FROM "tienda_cliente" WHERE "tienda_cliente"."email" = 'ana@example.com' LIMIT 1
```

`is_valid()` de un `ModelForm` hace consultas. Eso tiene dos consecuencias. Primera: **no es una garantía**; entre el `SELECT` y el `INSERT` otra petición puede insertar el mismo email (una carrera, capítulo 16 de *SQLAlchemy y Pydantic*). La garantía es el índice `UNIQUE`; el formulario solo da un mensaje bonito en el caso normal, así que captura `IntegrityError` si te importa. Segunda: en una vista async (capítulo 6), llámalo dentro de `sync_to_async` o tendrás `SynchronousOnlyOperation`.

### `save()` y `commit=False`

`save()` lanza `ValueError` si hay errores, llama a `instance.save()` y guarda las M2M con `_save_m2m`. Con `commit=False` devuelve la instancia **sin guardar** y deja un método `save_m2m` para después:

```python
f = ClienteForm({"nombre": "Bea", "email": "bea@example.com"})
f.is_valid()
nuevo = f.save(commit=False)
print(nuevo.pk, hasattr(f, "save_m2m"))  # => None True
nuevo.es_vip = True  # un campo que el usuario no puede tocar, lo pones tú
nuevo.save()
f.save_m2m()  # si el formulario tuviera M2M, ahora
print(nuevo.pk, nuevo.es_vip)  # => 2 True
```

Es el patrón para rellenar lo que no viene del usuario (el autor, el *tenant*). Olvidar `save_m2m()` es un bug silencioso: el objeto se guarda, sus etiquetas no.

### `fields = "__all__"` y la asignación masiva

¿Por qué Django obliga a listar los campos? Mira lo que pasa con `"__all__"`:

```python
class ClienteTodo(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = "__all__"

print(list(ClienteTodo.base_fields))  # => ['nombre', 'email', 'es_vip']
atacante = ClienteTodo({"nombre": "Eva", "email": "eva@example.com", "es_vip": "on"})
print(atacante.is_valid(), atacante.save().es_vip)  # => True True
```

Aunque la plantilla solo pinte `nombre` y `email`, basta con añadir `es_vip=on` al POST. Es la **asignación masiva** (*mass assignment*), el mismo agujero que un `Usuario(**request.json())` en FastAPI. Con `"__all__"`, cada campo nuevo del modelo (`saldo`, `es_staff`) pasa a ser editable sin que nadie toque el formulario. Lista los campos; `alta` no sale porque `auto_now_add` lo hace no editable.

### El modelo no se valida solo

La otra cara: **`Model.save()` no valida**. Los validadores del modelo solo se ejecutan con `full_clean()`, y `full_clean()` lo llaman los `ModelForm` (y el admin), no `save()`:

```python
raro = Cliente(nombre="Zoe", email="no-es-un-email")
raro.save()  # sin error: SQLite guarda la cadena
print(raro.pk is not None)  # => True
try:
    raro.full_clean()
except Exception as e:
    print(e.message_dict)  # => {'email': ['Introduzca una dirección de correo electrónico válida.']}
```

`EmailField` es un `VARCHAR`: el formato se valida en Python. Desde un comando o una tarea que no llama a `full_clean`, esas reglas no existen; lo que tiene que ser verdad siempre va en restricciones de base de datos (capítulo 11).

## El formulario en una vista

El ciclo clásico: GET pinta el formulario vacío; POST valida y, si es válido, guarda y **redirige** (*Post/Redirect/Get*, para que recargar no repita el POST); si no, vuelve a pintar el formulario ligado con sus errores:

```python
from django.http import HttpResponse, HttpResponseRedirect
from django.test import Client
from django.urls import path

def alta(request):
    if request.method == "POST":
        form = ClienteForm(request.POST)
        if form.is_valid():
            cliente = form.save()
            return HttpResponseRedirect(f"/clientes/{cliente.pk}/")
    else:
        form = ClienteForm()
    return HttpResponse(form.as_div())

urlpatterns = [path("clientes/alta/", alta)]

client = Client()
r = client.post("/clientes/alta/", {"nombre": "Luz", "email": "luz@example.com"})
print(r.status_code, r["Location"])  # => 302 /clientes/5/
r = client.post("/clientes/alta/", {"nombre": "Luz", "email": "luz@example.com"})
print(r.status_code, b"Ya existe Cliente" in r.content, b'value="Luz"' in r.content)  # => 200 True True
```

En la segunda petición la respuesta trae el error junto al campo y los valores enviados, sin código especial en la vista. `CreateView` y `UpdateView` (capítulo 5) implementan este ciclo en `form_valid` y `form_invalid`. En producción faltaría el *token* CSRF (capítulo 19).

## Formularios frente a Pydantic y los *serializers*

Los tres resuelven «datos no confiables → valores con tipo + errores», pero con prioridades distintas:

| | Formularios de Django | Pydantic v2 | *Serializers* de DRF |
|---|---|---|---|
| Entrada típica | `QueryDict` de cadenas (HTML) | JSON / `dict` / objetos | JSON ya decodificado |
| Declaración | campos como atributos, metaclase | anotaciones de tipo | campos como atributos, metaclase |
| Motor | Python puro, campo a campo | `pydantic-core` compilado en Rust | Python puro, campo a campo |
| Reglas cruzadas | `clean()` | `@model_validator` | `validate()` |
| Errores | `ErrorDict` con códigos | `ValidationError` con `loc`, `type` | `dict` de listas |
| Salida HTML | sí (*widgets*) | no | no (solo la API navegable) |
| Integración con el ORM | `ModelForm` | ninguna (tú conviertes) | `ModelSerializer` |
| Serializar la respuesta | no | `model_dump` | `to_representation` |

La diferencia de fondo está en la primera fila. Un formulario HTML solo manda cadenas, a veces ausentes (casillas), a veces repetidas (`getlist`); por eso Django separa el *widget* (leer el dato) del campo (convertirlo). Pydantic recibe JSON con tipos y valida el árbol entero en Rust: más rápido y con tipos más ricos, pero no pinta nada ni conoce tu base de datos. Los *serializers* de DRF (capítulo 20) son, en esencia, formularios para JSON que además **producen** la salida. Para HTML, formularios; para una API JSON, *serializers* o los *schemas* de Django Ninja (capítulo 21).

## Resumen

- `DeclarativeFieldsMetaclass` saca los campos a `base_fields`; cada instancia recibe una **copia profunda** en `self.fields`, ajustable por petición en `__init__`.
- La validación es perezosa: la dispara `errors` (o `is_valid()`), una sola vez.
- `full_clean` = `_clean_fields` (por campo: *widget* → `to_python` → `validate` → validadores → `clean_<campo>`) → `_clean_form` (`clean()`) → `_post_clean`. No hay cortocircuito: `clean()` se ejecuta aunque fallen campos, así que usa `.get()`.
- Los campos con error no están en `cleaned_data`. En los tests, comprueba **códigos** de error, no textos.
- El *widget* lee el valor del POST y lo pinta; el `BoundField` lo une al formulario y escapa los valores.
- `ModelForm` genera los campos con `formfield()` y en `_post_clean` llama a `full_clean` del modelo y a las comprobaciones de unicidad, que hacen SQL y no sustituyen al índice `UNIQUE`.
- `save(commit=False)` + `save_m2m()` para completar datos que no vienen del usuario. Nunca `fields = "__all__"`: asignación masiva.
- `Model.save()` no valida; los invariantes de verdad, en restricciones de la base de datos.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. Un compañero escribe <code>clean()</code> así: <code>if self.cleaned_data["fin"] &lt; self.cleaned_data["inicio"]: raise ValidationError(...)</code>. En producción salen errores 500 «solo a veces». ¿Cuándo y por qué? ¿Cómo lo arreglas para que el error salga junto al campo <code>fin</code>?</summary>

`full_clean` no se detiene cuando un campo falla: lo deja fuera de `cleaned_data` y después llama a `clean()` igualmente. Con una fecha mal escrita en `inicio`, `self.cleaned_data["inicio"]` lanza `KeyError`, que no es una `ValidationError`: nadie la captura y la vista da un 500. Solo pasa cuando hay otro error a la vez.

```python
class Periodo(forms.Form):
    inicio = forms.DateField()
    fin = forms.DateField()

    def clean(self):
        datos = super().clean()
        inicio, fin = datos.get("inicio"), datos.get("fin")
        if inicio and fin and fin < inicio:
            self.add_error("fin", forms.ValidationError("Anterior al inicio.", code="orden"))
        return datos

p = Periodo({"inicio": "no-es-fecha", "fin": "2026-01-01"})
print(p.is_valid(), list(p.errors))  # => False ['inicio']
p = Periodo({"inicio": "2026-02-01", "fin": "2026-01-01"})
print(p.is_valid(), p.errors.as_data()["fin"][0].code)  # => False orden
```

`.get()` evita el `KeyError`, `inicio and fin` no compara si falta alguno (ya tiene su error) y `add_error("fin", ...)` pone el mensaje junto al campo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un <code>ModelForm</code> de <code>Cliente</code> que reciba el usuario que hace la petición en <code>__init__</code> y solo muestre el campo <code>es_vip</code> si ese usuario es <i>staff</i>. Comprueba que un usuario normal no puede marcarlo aunque lo mande en el POST.</summary>

Se quita `es_vip` de **la copia** (`self.fields`) si el usuario no es *staff*. `construct_instance` solo copia lo que está en `cleaned_data`, que solo tiene los campos de `self.fields`, así que el valor del POST se ignora:

```python
from types import SimpleNamespace

class ClientePorRol(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nombre", "email", "es_vip"]

    def __init__(self, *args, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        if not usuario.is_staff:
            del self.fields["es_vip"]

normal = SimpleNamespace(is_staff=False)
jefa = SimpleNamespace(is_staff=True)
f = ClientePorRol({"nombre": "Ian", "email": "ian@example.com", "es_vip": "on"}, usuario=normal)
print(f.is_valid(), "es_vip" in f.cleaned_data, f.save().es_vip)  # => True False False
f = ClientePorRol({"nombre": "Jon", "email": "jon@example.com", "es_vip": "on"}, usuario=jefa)
print(f.is_valid(), f.save().es_vip)  # => True True
print(list(ClientePorRol.base_fields))  # => ['nombre', 'email', 'es_vip']
```

La última línea prueba que la clase sigue intacta. Con `del self.base_fields["es_vip"]`, la primera petición de un usuario normal habría quitado el campo **para todos** hasta reiniciar el proceso, incluida la jefa.
</details>

<details class="ej" markdown="1">
<summary>3. Una API hecha a mano con vistas de Django valida el JSON con un formulario: <code>form = PedidoForm(json.loads(request.body))</code>. Un cliente se queja de que si manda <code>"urgente": "0"</code> el pedido sale urgente; otro, de que un <code>PATCH</code> con solo <code>{"urgente": true}</code> le devuelve errores de campos que no ha tocado. Explica qué pasa y qué usarías en su lugar.</summary>

Los formularios están pensados para datos de un `<form>` HTML, y eso se nota en los dos casos:

```python
class PedidoForm(forms.Form):
    producto = forms.CharField()
    cantidad = forms.IntegerField()
    urgente = forms.BooleanField(required=False)

f = PedidoForm({"producto": "café", "cantidad": 2, "urgente": "0"})
print(f.is_valid(), f.cleaned_data["urgente"])  # => True True
parcial = PedidoForm({"urgente": True})
print(parcial.is_valid(), sorted(parcial.errors))  # => False ['cantidad', 'producto']
```

- **`"0"` es urgente.** Primero lee el valor el *widget*: `CheckboxInput.value_from_datadict` solo traduce `"true"` y `"false"`; cualquier otra cadena pasa por `bool()`, y `bool("0")` es `True`. Cuando llega a `BooleanField.to_python`, que sí entiende `"0"`, ya es `True`. En HTML no pasa: una casilla envía `"on"` o nada.
- **No hay validación parcial.** Un formulario valida **todos** sus campos; no hay equivalente a `partial=True` de DRF ni a `exclude_unset` de Pydantic.

Para JSON, la herramienta es un *serializer* de DRF (capítulo 20) o un *schema* de Django Ninja (capítulo 21): tipos JSON, errores con la ruta del campo, actualizaciones parciales y salida serializada.
</details>
