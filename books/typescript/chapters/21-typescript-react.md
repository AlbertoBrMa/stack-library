# TypeScript con React

En el día a día, casi todo el TypeScript que escribes en el *frontend* está dentro de componentes de React: props, estado, *refs*, eventos, contexto. Y muchos de los errores más crípticos del compilador salen de ahí: «*Type 'string' is not assignable to type 'ReactElement'*», «*'id' does not exist in type '(prevState: null) => null'*», «*Cannot find namespace 'JSX'*». Son el mismo *checker* de siempre aplicado a las declaraciones de `@types/react`.

Vas a ver qué busca tsc para comprobar el JSX, cómo tipar props, `children`, componentes genéricos y variantes, qué infieren los *hooks* (con los cambios de React 19), y cómo tipar eventos, *refs* y contexto. Cómo renderiza React por dentro queda para el libro previsto *React por dentro*; aquí solo los tipos, comprobados con `@types/react` 19.3 y `jsx: react-jsx`.

## Cómo ve el *checker* el JSX

JSX no es JavaScript: es una extensión de sintaxis que alguien tiene que transformar en llamadas a funciones. Con `"jsx": "react-jsx"` (la transformación «automática», desde React 17), tsc convierte cada etiqueta en una llamada a `jsx` o `jsxs` importadas de `react/jsx-runtime`. Este componente:

```tsx
export function Saludo({ nombre }: { nombre: string }) {
  return (
    <p className="saludo">
      Hola, <strong>{nombre}</strong>
    </p>
  );
}
```

sale así de `tsc` 7.0 (con `--target esnext --module nodenext --jsx react-jsx`):

```javascript
import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
export function Saludo({ nombre }) {
    return (_jsxs("p", { className: "saludo", children: ["Hola, ", _jsx("strong", { children: nombre })] }));
}
```

Los hijos acaban en una prop más, `children`, y el import lo añade el compilador: por eso ya no hace falta `import React from "react"`. Con la transformación clásica (`"jsx": "react"`) la salida es `React.createElement("p", …)` y `React` tiene que estar en el ámbito.

Para **comprobar** el JSX, el *checker* necesita saber qué etiquetas existen y qué props aceptan. Lo busca en un espacio de nombres `JSX` del módulo `<jsxImportSource>/jsx-runtime` (por defecto `react/jsx-runtime`), que en `@types/react` hace `export { Fragment, JSX } from "./"`. Dentro de ese `JSX` hay unas cuantas interfaces con nombres fijos que el *checker* consulta:

- `IntrinsicElements`: un mapa de nombre de etiqueta en minúsculas (`div`, `input`, `button`…) a sus props. Una etiqueta en minúscula se busca aquí; si no está, es un error.
- `ElementChildrenAttribute`: le dice al *checker* que los hijos se comprueban contra la prop `children`.
- `Element`: el tipo de una expresión JSX. En React es `React.ReactElement<any, any>`.
- `ElementType` (desde TypeScript 5.1): qué puede ir como etiqueta en mayúscula (en React admite componentes que devuelven una `Promise`).

Una etiqueta en mayúscula (`<Saludo />`) es una expresión: el *checker* toma el tipo de `Saludo` y comprueba los atributos contra su primer parámetro como si fueran un objeto literal (con la comprobación de propiedades de más del capítulo 5).

Desde `@types/react` 19 **ya no hay un `JSX` global**: el espacio de nombres vive dentro de `React`.

```tsx
const vieja: JSX.Element = <div />; // error: TS2503
const nueva: React.JSX.Element = <div />;
```

El error es TS2503, *Cannot find namespace 'JSX'*. Se arregla con `React.JSX.Element` o con `import type { JSX } from "react"`. Y si alguien configura `"jsx": "react"` (clásico) sin el `JSX` global, cada etiqueta da TS7026, *JSX element implicitly has type 'any' because no interface 'JSX.IntrinsicElements' exists*: el *checker* ha ido a buscar el espacio de nombres global y no lo ha encontrado (el mismo error con tsc 7.0 y 6.0).

## Props y `children`

Un componente de función es, para el *checker*, una función cuyo primer parámetro son las props. Se tipa como cualquier función (capítulo 9):

```tsx
import type { ReactNode } from "react";

type TarjetaProps = {
  titulo: string;
  destacada?: boolean;
  children: ReactNode;
};

function Tarjeta({ titulo, destacada = false, children }: TarjetaProps) {
  return (
    <section className={destacada ? "tarjeta destacada" : "tarjeta"}>
      <h2>{titulo}</h2>
      {children}
    </section>
  );
}

const bien = <Tarjeta titulo="Pedidos">Sin pedidos</Tarjeta>;
const sinTitulo = <Tarjeta>Sin pedidos</Tarjeta>; // error: TS2741
const deMas = <Tarjeta titulo="x" color="rojo">y</Tarjeta>; // error: TS2322
```

`<Tarjeta>` sin `titulo` da TS2741 (*Property 'titulo' is missing*), y un atributo que no existe da TS2322 por la comprobación de propiedades de más: los atributos JSX forman un objeto «fresco» (capítulo 5).

Para `children` hay tres tipos que se confunden:

- **`ReactNode`**: todo lo que React sabe renderizar. Es una unión: `ReactElement | string | number | bigint | Iterable<ReactNode> | ReactPortal | boolean | null | undefined | Promise<…>`. Es el tipo correcto para `children` y para cualquier prop que reciba «algo que pintar».
- **`ReactElement`**: un objeto `{ type, props, key }`, lo que devuelve `jsx()`. Un texto o un número **no** son `ReactElement`.
- **`JSX.Element`**: el tipo de una expresión JSX. En React es una interfaz que extiende `ReactElement<any, any>`.

```tsx
import type { JSX, ReactElement, ReactNode } from "react";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

const nodo: ReactNode = "hola";
const elemento: ReactElement = "hola"; // error: TS2322
const jsx: JSX.Element = <b>hola</b>;
const comoElemento: ReactElement = jsx;

ok<Igual<JSX.Element extends ReactElement ? true : false, true>>();
ok<Igual<string extends ReactNode ? true : false, true>>();
ok<Igual<ReactElement extends string ? true : false, false>>();
```

(`Igual` es el ayudante del capítulo 6.) La regla práctica: **acepta `ReactNode` y deja que el retorno se infiera**. `children: JSX.Element` impide pasar un texto.

¿Y `React.FC`? Desde `@types/react` 18 ya no añade `children` por su cuenta, que era la queja principal, pero sigue teniendo dos pegas: con la anotación en la variable **no puedes hacer el componente genérico** (más abajo), y fija el retorno a `ReactNode | Promise<ReactNode>` en lugar de inferirlo. Una función con las props anotadas en el parámetro hace lo mismo con menos ceremonia.

## JSX en ejecución: objetos, no HTML

En ejecución, un elemento es un objeto corriente. Node no ejecuta `.tsx`, pero sí `.ts` con `createElement`, que es lo mismo sin la sintaxis, y `renderToString` lo convierte en HTML:

```ts
import { createElement, isValidElement, type ReactNode } from "react";
import { renderToString } from "react-dom/server";

type ListaProps = { titulo: string; elementos: string[]; vacio?: ReactNode };

function Lista({ titulo, elementos, vacio = "Nada todavía" }: ListaProps) {
  return createElement(
    "section",
    null,
    createElement("h2", null, titulo),
    elementos.length === 0
      ? createElement("p", null, vacio)
      : createElement("ul", null, ...elementos.map((e) => createElement("li", { key: e }, e))),
  );
}

const elemento = createElement(Lista, { titulo: "Tareas", elementos: ["Leer", "Probar"] });
console.log(isValidElement(elemento)); // => true
console.log(elemento.type === Lista); // => true
console.log(elemento.props.titulo); // => Tareas
console.log(renderToString(elemento)); // => <section><h2>Tareas</h2><ul><li>Leer</li><li>Probar</li></ul></section>
console.log(renderToString(createElement(Lista, { titulo: "Vacía", elementos: [] }))); // => <section><h2>Vacía</h2><p>Nada todavía</p></section>
```

`createElement(Lista, { … })` también está comprobado: infiere las props de `Lista` y exige que el segundo argumento las cumpla. Crear el elemento no ejecuta `Lista`, solo la guarda en `type`; la llama React al renderizar.

## Componentes genéricos

Un `<Select>` reutilizable tiene que **relacionar** las opciones con lo que recibe `onChange`: el problema de los genéricos (capítulo 11). Un componente genérico es una función genérica, y `T` se infiere de los atributos:

```tsx
type SelectProps<T> = {
  opciones: readonly T[];
  etiqueta: (opcion: T) => string;
  onChange: (opcion: T) => void;
};

function Select<T>({ opciones, etiqueta, onChange }: SelectProps<T>) {
  return (
    <select onChange={(e) => onChange(opciones[Number(e.target.value)])}>
      {opciones.map((o, i) => <option key={i} value={i}>{etiqueta(o)}</option>)}
    </select>
  );
}

type Usuario = { id: number; nombre: string };
const usuarios: Usuario[] = [{ id: 1, nombre: "Ana" }];

const bien = (
  <Select opciones={usuarios} etiqueta={(u) => u.nombre} onChange={(u) => console.log(u.id)} />
);
const mal = (
  <Select opciones={usuarios} etiqueta={(u) => u.email} onChange={() => {}} /> // error: TS2339
);
```

`T` sale de `opciones` (un `Usuario[]`), y luego `etiqueta` y `onChange` se tipan por contexto: `u` es un `Usuario` sin anotarlo, y `u.email` da TS2339. Es la inferencia en dos fases del capítulo 11: primero los argumentos que no dependen del contexto, después las funciones.

Por esto no encaja `React.FC`: `const Select: React.FC<SelectProps<T>>` no tiene dónde declarar `T`. Con una función flecha en un `.tsx`, el genérico se escribe `<T,>(props: SelectProps<T>) => …`: la coma (o un `extends`) le dice al *parser* que `<T>` no es una etiqueta JSX.

## Variantes con uniones discriminadas

Un componente que unas veces es enlace y otras botón suele acabar con props opcionales sueltas (`href?`, `onClick?`) y combinaciones absurdas. Una unión discriminada (capítulo 7) las elimina:

```tsx
import type { MouseEvent } from "react";

type AccionProps =
  | { tipo: "enlace"; href: string; texto: string }
  | { tipo: "boton"; onClick: (e: MouseEvent<HTMLButtonElement>) => void; texto: string };

function Accion(props: AccionProps) {
  if (props.tipo === "enlace") {
    return <a href={props.href}>{props.texto}</a>;
  }
  return <button onClick={props.onClick}>{props.texto}</button>;
}

const a = <Accion tipo="enlace" href="/pedidos" texto="Ver" />;
const b = <Accion tipo="boton" onClick={() => {}} texto="Guardar" />;
const c = <Accion tipo="enlace" onClick={() => {}} texto="Ver" />; // error: TS2322
```

Dentro de `Accion`, comprobar `props.tipo` estrecha `props` entero. No desestructures `href` en la firma: en la unión, `href` solo existe en una rama, así que no puedes sacarlo antes de estrechar.

## Estado: `useState` y `useReducer`

`useState` es una función genérica con este tipo en `@types/react` 19:

```typescript
function useState<S>(initialState: S | (() => S)): [S, Dispatch<SetStateAction<S>>];
function useState<S = undefined>(): [S | undefined, Dispatch<SetStateAction<S | undefined>>];
```

`S` se infiere del valor inicial, y ahí está la trampa más repetida:

```tsx
import { useState } from "react";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};
type Usuario = { id: number; nombre: string };

export function Perfil() {
  const [contador, setContador] = useState(0);
  ok<Igual<typeof contador, number>>();

  const [usuario, setUsuario] = useState(null);
  setUsuario({ id: 1, nombre: "Ana" }); // error: TS2353

  const [bueno, setBueno] = useState<Usuario | null>(null);
  setBueno({ id: 1, nombre: "Ana" });
  ok<Igual<typeof bueno, Usuario | null>>();

  const [texto] = useState<string>();
  ok<Igual<typeof texto, string | undefined>>();
  return null;
}
```

`useState(null)` infiere `S = null`: el estado solo puede valer `null`. El mensaje (*'id' does not exist in type '(prevState: null) => null'*) despista porque el *checker* informa contra uno de los miembros de la unión `SetStateAction<null>`, la forma función. Cuando el valor inicial no representa todos los estados (`null`, `[]`), **escribe el argumento de tipo**.

Para estado con varias transiciones, `useReducer` con una unión discriminada de acciones da comprobación exhaustiva:

```tsx
import { useReducer } from "react";

type Estado = { items: string[]; cargando: boolean };
type Accion =
  | { tipo: "cargar" }
  | { tipo: "recibidos"; items: string[] }
  | { tipo: "vaciar" };

function reductor(estado: Estado, accion: Accion): Estado {
  switch (accion.tipo) {
    case "cargar":
      return { ...estado, cargando: true };
    case "recibidos":
      return { items: accion.items, cargando: false };
    case "vaciar":
      return { ...estado, items: [] };
    default:
      return accion satisfies never;
  }
}

export function Lista() {
  const [estado, despachar] = useReducer(reductor, { items: [], cargando: false });
  despachar({ tipo: "recibidos", items: ["a"] });
  despachar({ tipo: "recibidos" }); // error: TS2345
  despachar({ tipo: "borrar" }); // error: TS2322
  return estado.cargando ? null : estado.items.length;
}
```

`useReducer` en `@types/react` 19 infiere el tipo de la acción de los parámetros del reductor (`A` es la tupla de argumentos), así que `despachar` solo acepta acciones válidas. Si mañana añades `{ tipo: "ordenar" }` a `Accion`, el `satisfies never` del `default` (capítulo 7) falla hasta que la manejes.

## `useRef` en React 19

`useRef` sirve para guardar un valor mutable que sobrevive a los renderizados y para apuntar a un nodo del DOM. Antes de React 19 los tipos distinguían `MutableRefObject<T>` (con `current` modificable) y `RefObject<T>` (de solo lectura) según pasaras o no `null`, y de ahí salía el famoso «*Cannot assign to 'current' because it is a read-only property*».

`@types/react` 19 lo simplificó: `RefObject<T>` tiene `current` mutable, `MutableRefObject` está marcado `@deprecated`, y **el argumento es obligatorio**:

```tsx
import { useRef, type RefObject } from "react";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

export function Buscador() {
  const input = useRef<HTMLInputElement>(null);
  ok<Igual<typeof input, RefObject<HTMLInputElement | null>>>();
  input.current = null;

  const temporizador = useRef<number | undefined>(undefined);
  temporizador.current = 3;

  const veces = useRef(0);
  ok<Igual<typeof veces, RefObject<number>>>();

  const sinArgumento = useRef<number>(); // error: TS2554
  return <input ref={input} onFocus={() => input.current?.select()} />;
}
```

Las tres sobrecargas son `useRef<T>(inicial: T)`, `useRef<T>(inicial: T | null)` y `useRef<T>(inicial: T | undefined)`; con `useRef<HTMLInputElement>(null)` gana la segunda, y `current` puede ser `null` (antes del montaje y tras el desmontaje). `useRef<number>()` sin argumento da TS2554 (*Expected 1 arguments, but got 0*): es el cambio que más errores produce al actualizar, y se arregla pasando `undefined`.

## `ref` como prop y `forwardRef`

Hasta React 18, un componente de función que quisiera recibir `ref` tenía que envolverse en `forwardRef`. En React 19, **`ref` es una prop más**, y `ComponentProps<"input">` ya incluye `ref?: Ref<HTMLInputElement>`:

```tsx
import { forwardRef, useRef, type ComponentProps, type Ref } from "react";

function Campo({ etiqueta, ref, ...resto }: ComponentProps<"input"> & { etiqueta: string }) {
  return (
    <label>
      {etiqueta}
      <input ref={ref} {...resto} />
    </label>
  );
}

function Contador({ ref }: { ref?: Ref<HTMLSpanElement> }) {
  return <span ref={ref}>0</span>;
}

const Viejo = forwardRef<HTMLInputElement, { etiqueta: string }>(function Viejo({ etiqueta }, ref) {
  return <input aria-label={etiqueta} ref={ref} />;
});

export function Formulario() {
  const email = useRef<HTMLInputElement>(null);
  const span = useRef<HTMLSpanElement>(null);
  return (
    <>
      <Campo etiqueta="Email" ref={email} type="email" />
      <Contador ref={span} />
      <Viejo etiqueta="Antiguo" ref={email} />
      <Contador ref={email} /> {/* error: TS2322 */}
    </>
  );
}
```

El último uso falla porque `RefObject<HTMLInputElement | null>` no es un `Ref<HTMLSpanElement>`: la *ref* también está tipada por el elemento al que apunta. `forwardRef` sigue compilando (no está marcado como obsoleto en `@types/react` 19.3), pero el anuncio de React 19 dice que se deprecará y retirará en el futuro: en código nuevo, `ref` como prop.

## Eventos

Los manejadores de React reciben **eventos sintéticos**, tipados en `@types/react` con el elemento como parámetro: `MouseEvent<HTMLButtonElement>`, `ChangeEvent<HTMLInputElement>`, `KeyboardEvent<HTMLInputElement>`. En línea no necesitas escribirlos: el tipado contextual (capítulo 6) los saca de la prop `onChange` de `<input>`. En una función aparte, sí:

```tsx
import type { ChangeEvent } from "react";

function alCambiar(e: ChangeEvent<HTMLInputElement>) {
  const texto: string = e.target.value;
  console.log(texto);
}

function alCambiarMal(e: ChangeEvent<HTMLSelectElement>) {
  console.log(e.target.value);
}

export const campo = <input onChange={alCambiar} />;
export const enLinea = <input onChange={(e) => console.log(e.target.value.length)} />;
export const mal = <input onChange={alCambiarMal} />; // error: TS2322
```

`alCambiarMal` no encaja en `onChange` de un `<input>`: espera un evento cuyo elemento sea `HTMLSelectElement`, y `<input>` produce `HTMLInputElement`. Es contravarianza de parámetros (capítulo 9).

En `@types/react` 19.3, `FormEvent` y `FormEventHandler` están marcados como obsoletos («*FormEvent doesn't actually exist*»): usa `ChangeEvent`, `InputEvent`, `SubmitEvent` o `SyntheticEvent` según el caso.

## Reutilizar las props del DOM: `ComponentProps`

Un `Boton` propio debería aceptar todo lo que acepta un `<button>` (`type`, `disabled`, `aria-*`, `onClick`…) sin que copies cientos de props. `ComponentProps<"button">` es exactamente `JSX.IntrinsicElements["button"]`, un acceso indexado (capítulo 13), y con una intersección añades lo tuyo:

```tsx
import type { ComponentProps, ComponentPropsWithoutRef } from "react";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

type BotonProps = Omit<ComponentProps<"button">, "type"> & {
  variante: "primario" | "peligro";
  type?: "button" | "submit";
};

function Boton({ variante, type = "button", className, ...resto }: BotonProps) {
  return <button type={type} className={`btn btn-${variante} ${className ?? ""}`} {...resto} />;
}

export const uno = <Boton variante="primario" disabled aria-label="Guardar" onClick={() => {}} />;
export const dos = <Boton variante="primario" type="reset" />; // error: TS2322

function Avatar(props: { url: string; tam: number }) {
  return <img src={props.url} width={props.tam} />;
}
ok<Igual<ComponentProps<typeof Avatar>, { url: string; tam: number }>>();
ok<Igual<"ref" extends keyof ComponentPropsWithoutRef<"button"> ? true : false, false>>();
```

`ComponentProps<typeof Avatar>` saca las props de un componente que no exporta su tipo. `ComponentPropsWithoutRef` quita `ref`. Y el `Omit` de `type` hace falta porque una intersección no sustituye propiedades, las combina (capítulo 8).

## Contexto tipado sin `!`

`createContext` exige un valor por defecto, y casi nunca hay uno razonable. La salida perezosa, `createContext({} as Sesion)`, compila, pero un componente fuera del *provider* recibe un objeto vacío y falla lejos. La salida tipada es aceptar `null` y comprobarlo **una vez**, en un *hook*:

```tsx
import { createContext, useContext, useState, type ReactNode } from "react";

type Sesion = { usuario: string; salir: () => void };

const SesionContext = createContext<Sesion | null>(null);

export function useSesion(): Sesion {
  const sesion = useContext(SesionContext);
  if (sesion === null) {
    throw new Error("useSesion debe usarse dentro de <SesionProvider>");
  }
  return sesion;
}

export function SesionProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState("ana");
  return <SesionContext value={{ usuario, salir: () => setUsuario("") }}>{children}</SesionContext>;
}

export function Cabecera() {
  const { usuario, salir } = useSesion();
  const directo = useContext(SesionContext);
  console.log(directo.usuario); // error: TS18047
  return <button onClick={salir}>Salir ({usuario})</button>;
}
```

El `throw` estrecha `sesion` a `Sesion` (capítulo 7): quien llame a `useSesion` recibe un tipo sin `null`, y un error claro si se equivoca de árbol. Quien use `useContext` directamente se encuentra TS18047 (*'directo' is possibly 'null'*). Fíjate también en `<SesionContext value={…}>`: en React 19 el propio contexto es el *provider* (en los tipos, `Context<T>` extiende `Provider<T>`), y `.Provider` queda como forma antigua.

## Resumen

- Con `jsx: react-jsx`, tsc convierte el JSX en llamadas a `jsx`/`jsxs` de `react/jsx-runtime` y busca ahí el espacio de nombres `JSX`: `IntrinsicElements` para las etiquetas en minúscula, `Element`, `ElementType`, `ElementChildrenAttribute`.
- `@types/react` 19 no declara un `JSX` global: importa `type JSX` de `react` o usa `React.JSX`.
- Los atributos JSX se comprueban como un objeto literal contra el primer parámetro del componente, con la comprobación de propiedades de más.
- `children: ReactNode` acepta todo lo que React renderiza; `ReactElement` y `JSX.Element` solo aceptan elementos.
- Los componentes genéricos son funciones genéricas (`React.FC` no permite expresarlos); las variantes, uniones discriminadas.
- `useState(null)` y `useState([])` infieren `null` y `never[]`: escribe el argumento de tipo.
- En React 19, `useRef` exige argumento, `RefObject` es mutable y `ref` es una prop de los componentes de función; `forwardRef` es la forma antigua.
- `ComponentProps<"button">` y `ComponentProps<typeof X>` reutilizan props; un contexto con `null` y un *hook* que lanza evita el `!`.

## Ejercicios

<details class="ej" markdown="1">
<summary>1. ¿Por qué <code>const [lista, setLista] = useState([]);</code> seguido de <code>setLista(["a"])</code> da error, y qué tipo tiene <code>lista</code>?</summary>

`useState<S>(inicial: S | (() => S))` infiere `S` del argumento. El tipo de `[]` sin contexto es `never[]` con `strictNullChecks` (el array vacío no se ensancha a `any[]`), así que `lista` es `never[]` y `setLista` solo acepta `never[]` o una función que lo devuelva. `"a"` no es asignable a `never` y tsc da TS2322:

```tsx
import { useState } from "react";

type Igual<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
const ok = <T extends true>(): T | void => {};

export function Etiquetas() {
  const [lista, setLista] = useState([]);
  ok<Igual<typeof lista, never[]>>();
  setLista(["a"]); // error: TS2322

  const [bien, setBien] = useState<string[]>([]);
  setBien((previas) => [...previas, "a"]);
  return bien.length;
}
```

El arreglo es decirle al genérico lo que el valor inicial no puede contar: `useState<string[]>([])`. Es el mismo problema que `useState(null)`: el valor inicial es un caso particular del estado, no su tipo.
</details>

<details class="ej" markdown="1">
<summary>2. Escribe un componente genérico <code>Tabla&lt;T&gt;</code> con props <code>filas: T[]</code> y <code>columnas</code>, donde cada columna tiene una <code>clave</code> que debe ser una clave de <code>T</code> y un <code>titulo</code>.</summary>

La clave de cada columna se restringe con `keyof T` (capítulo 13). `T` se infiere de `filas`, y entonces `columnas` se comprueba contra ella:

```tsx
type Columna<T> = { clave: keyof T & string; titulo: string };

function Tabla<T>({ filas, columnas }: { filas: T[]; columnas: Columna<T>[] }) {
  return (
    <table>
      <tbody>
        {filas.map((fila, i) => (
          <tr key={i}>
            {columnas.map((c) => <td key={c.clave}>{String(fila[c.clave])}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const pedidos = [{ id: 1, total: 20, cliente: "Ana" }];
export const bien = <Tabla filas={pedidos} columnas={[{ clave: "cliente", titulo: "Cliente" }]} />;
export const mal = <Tabla filas={pedidos} columnas={[{ clave: "fecha", titulo: "Fecha" }]} />; // error: TS2322
```

`keyof T & string` deja fuera claves numéricas o símbolos, que no sirven como `key` de React. `String(…)` hace falta porque `fila[c.clave]` es `T[keyof T & string]`, que no tiene por qué ser un `ReactNode` (podría ser un objeto).
</details>

<details class="ej" markdown="1">
<summary>3. Revisando un PR generado por IA ves <code>const AuthContext = createContext&lt;Auth&gt;({} as Auth);</code> y, en un test, un componente que falla con «Cannot read properties of undefined (reading 'token')». ¿Qué ha pasado y qué propones?</summary>

`{} as Auth` es una aserción (capítulo 22): le dice al *checker* «confía en mí, este objeto vacío es un `Auth`». Un componente renderizado fuera del `AuthProvider` (un test que lo monta suelto) recibe ese objeto vacío, con un tipo que promete un `usuario` que no existe, y falla lejos, en ejecución.

La propuesta es la de la sección de contexto: `createContext<Auth | null>(null)` y un *hook* `useAuth()` que comprueba `null` y lanza un error con el nombre del *provider*. El tipo deja de mentir y el test falla con un mensaje que explica el problema. En el test, envuelve el componente en el *provider* con un `Auth` falso.
</details>
