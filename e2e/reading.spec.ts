import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { BOOK, CHAPTER, expect, overflowX, test } from "./fixtures";

// Una tarjeta por cada carpeta de books/ con book.json: añadir un libro no rompe el test.
const PUBLISHED_BOOKS = readdirSync("books").filter((dir) => existsSync(join("books", dir, "book.json"))).length;
// Una estantería por área de library.json (dentro de sus alas): añadir un área tampoco lo rompe.
const LIBRARY = JSON.parse(readFileSync(join("books", "library.json"), "utf8")) as { wings: { areas: unknown[] }[] };
const WINGS = LIBRARY.wings.length;
const AREAS = LIBRARY.wings.reduce((total, wing) => total + wing.areas.length, 0);

test("la biblioteca agrupa por áreas y series y enlaza al libro", async ({ page, errors }, info) => {
  await page.goto("/");
  await expect(page.locator("section.wing")).toHaveCount(WINGS);
  await expect(page.locator("section.area")).toHaveCount(AREAS);
  // Cada ala tiene su propia pared: la electrónica no comparte fila con el software.
  await expect(page.locator('section.wing#electronica .book-card[data-book="circuits"]')).toHaveCount(1);
  await expect(page.locator('section.wing#software .book-card[data-book="circuits"]')).toHaveCount(0);
  await expect(page.locator(".book-card")).toHaveCount(PUBLISHED_BOOKS);
  await expect(page.locator(".planned-card").first()).toContainText("Próximamente");
  const python = page.locator('.book-card[data-book="python"]');
  await expect(python.locator(".book-stats")).toContainText("23 capítulos");
  await expect(python.getByRole("link", { name: /Python por dentro.*23 capítulos.*Sin empezar/ })).toBeVisible();
  // La ficha del libro sale al pasar el ratón; en móvil no hay ficha y el lomo abre el libro.
  if (info.project.name === "desktop") {
    await python.locator(".book-link").hover();
    await expect(python.locator(".book-sheet")).toBeVisible();
    expect(await overflowX(page)).toBe(0);
  } else {
    await expect(python.locator(".book-sheet")).toBeHidden();
    // Si algo es más ancho que la pantalla, el navegador móvil ensancha la ventana de diseño.
    expect(await page.evaluate(() => window.innerWidth)).toBe(page.viewportSize()?.width);
  }
  await expect(python.locator(".progress-label")).toHaveText("Sin empezar");
  await expect(python.locator(".book-continue")).toBeHidden();
  await expect(page.locator("#continue-reading")).toBeHidden();
  await python.locator(".book-link").click();
  await expect(page).toHaveURL(new RegExp(`${BOOK}$`));
  expect(errors).toEqual([]);
});

test("la biblioteca muestra el progreso y Sigue leyendo tras abrir un capítulo", async ({ page, errors }) => {
  await page.goto("/python/cap-06/");
  await page.goto("/");
  const recent = page.locator("#continue-reading");
  await expect(recent).toBeVisible();
  await expect(recent).toContainText("Python por dentro");
  const python = page.locator('.book-card[data-book="python"]');
  await expect(python.locator(".progress-label")).toHaveText("Sin empezar");
  await expect(python.locator(".book-continue")).toContainText("Continuar:");
  await expect(python).toHaveAttribute("data-progress", "none");
  await recent.getByRole("link").click();
  await expect(page).toHaveURL(/cap-06\/$/);
  expect(errors).toEqual([]);
});

test("la portada del libro muestra ilustración, partes y Empezar", async ({ page, errors }) => {
  await page.goto(BOOK);
  await expect(page.locator(".cover-art svg")).toBeVisible();
  await expect(page.locator(".cover-parts .part-name")).toHaveCount(5);
  await page.getByRole("link", { name: "Empezar" }).click();
  await expect(page).toHaveURL(/cap-01\/$/);
  expect(errors).toEqual([]);
});

test("el capítulo tiene mini índice, secciones, ejercicios y botones Copiar", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  const sections = page.locator("section.sec");
  await expect(page.locator(".mini-toc li")).toHaveCount(await sections.count());
  await expect(page.locator("section#is-frente-a")).toHaveCount(1);
  await expect(page.locator("details.ej").first()).not.toHaveAttribute("open");
  await expect(page.locator(".admonition .admonition-title").first()).toHaveText("Free-threaded");
  await expect(page.locator("pre .copy-btn").first()).toBeAttached();
  expect(errors).toEqual([]);
});

test("marcar como leído actualiza el contador y Continuar", async ({ page, errors }, info) => {
  test.skip(info.project.name === "mobile", "el contador se oculta en móvil");
  await page.goto(CHAPTER);
  await page.getByLabel("Marcar como leído").check();
  await expect(page.locator("#read-counter")).toHaveText("1/23 leídos");
  await expect(page.locator('.toc-link[data-chapter="2"]')).toHaveClass(/is-read/);
  await page.goto(BOOK);
  await expect(page.locator("#continue-btn")).toHaveText("Continuar: Todo es un objeto");
  await page.goto("/");
  const python = page.locator('.book-card[data-book="python"]');
  await expect(python).toHaveAttribute("data-progress", "started");
  await expect(python.locator(".spine-ribbon")).toBeVisible();
  await expect(python.locator(".progress-label")).toHaveText("1 de 23 capítulos leídos");
  expect(errors).toEqual([]);
});

const MS_PER_VISIT = 500;

test("ninguna página de ningún libro desborda en horizontal", async ({ page, errors }) => {
  test.setTimeout(120_000);
  await page.goto("/");
  const books = await page.locator(".book-link").evaluateAll((links) => links.map((a) => (a as HTMLAnchorElement).href));
  const hrefs = ["/", ...books];
  for (const book of books) {
    await page.goto(book);
    hrefs.push(...(await page.locator(".toc-link").evaluateAll((links) => links.map((a) => (a as HTMLAnchorElement).href))));
  }
  expect(books.length).toBeGreaterThanOrEqual(2);
  // El recorrido crece con la biblioteca: medio segundo por visita (claro y oscuro) basta de sobra.
  test.setTimeout(60_000 + hrefs.length * 2 * MS_PER_VISIT);
  for (const href of hrefs) {
    for (const scheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme: scheme });
      await page.goto(href);
      expect(await overflowX(page), `${href} (${scheme})`).toBeLessThanOrEqual(0);
    }
  }
  expect(errors).toEqual([]);
});

test("en móvil el índice es un cajón", async ({ page, errors }, info) => {
  test.skip(info.project.name !== "mobile", "solo móvil");
  await page.goto(CHAPTER);
  await expect(page.locator("#sidebar")).not.toBeInViewport();
  await page.getByRole("button", { name: "Abrir índice" }).click();
  await expect(page.locator("#sidebar")).toBeInViewport();
  await page.locator("#drawer-overlay").click({ position: { x: 340, y: 300 } });
  await expect(page.locator("#sidebar")).not.toBeInViewport();
  expect(errors).toEqual([]);
});

test("en escritorio el índice está fijo y no hay botón de menú", async ({ page, errors }, info) => {
  test.skip(info.project.name !== "desktop", "solo escritorio");
  await page.goto(CHAPTER);
  await expect(page.getByRole("button", { name: "Abrir índice" })).toBeHidden();
  await expect(page.locator("#sidebar")).toBeInViewport();
  expect(errors).toEqual([]);
});

test("el progreso se combina entre pestañas", async ({ page, context, errors }, info) => {
  test.skip(info.project.name === "mobile", "el contador se oculta en móvil");
  const other = await context.newPage();
  await page.goto("/python/cap-01/");
  await other.goto("/python/cap-03/");
  await page.getByLabel("Marcar como leído").check();
  await expect(other.locator("#read-counter")).toHaveText("1/23 leídos");
  await other.getByLabel("Marcar como leído").check();
  await expect(page.locator("#read-counter")).toHaveText("2/23 leídos");
  expect(errors).toEqual([]);
});

// Una palabra larga («Electromagnetismo», «matemáticas») no puede invadir la ilustración ni el mueble de al lado.
test("los títulos de las áreas y de las portadas caben en su columna", async ({ page, errors }) => {
  const overflowing = (selector: string) =>
    page.locator(selector).evaluateAll((nodes) => nodes.filter((node) => node.scrollWidth > node.clientWidth).map((node) => node.textContent));
  await page.goto("/");
  expect(await overflowing(".area-head h3")).toEqual([]);
  const books = await page.locator(".book-link").evaluateAll((links) => links.map((a) => (a as HTMLAnchorElement).href));
  for (const book of books) {
    await page.goto(book);
    expect(await overflowing(".cover-title"), book).toEqual([]);
  }
  expect(errors).toEqual([]);
});
