import { CHAPTER, expect, overflowX, test } from "./fixtures";

const INPUT = "#library-search-input";
const RESULTS = "#library-search-results";
const STATUS = "#library-search-status";
const QUERY = "BUCLE DE EVENTOS";

test("el buscador de la portada busca en todos los libros y agrupa en el orden de la portada", async ({ page, errors }) => {
  const indexes: string[] = [];
  page.on("request", (request) => {
    if (request.url().endsWith("search.json")) {
      indexes.push(request.url());
    }
  });
  await page.goto("/");
  await expect(page.getByLabel("Buscar en toda la biblioteca")).toBeVisible();
  expect(indexes).toEqual([]);
  await page.locator(INPUT).fill(QUERY);
  const groups = page.locator(`${RESULTS} .ls-group`);
  await expect(groups.first()).toBeVisible();
  const cards = await page.locator(".book-card").evaluateAll((els) => els.map((el) => el.getAttribute("data-book")));
  expect(new Set(indexes).size).toBe(cards.length);
  const found = await groups.evaluateAll((els) => els.map((el) => el.getAttribute("data-book")));
  expect(found.length).toBeGreaterThan(1);
  expect(found).toEqual(cards.filter((id) => found.includes(id)));
  await expect(groups.first().locator(".search-result mark").first()).toHaveText(/bucle de eventos/i);
  await expect(page.locator(STATUS)).toContainText(/resultados en \d+ libros/);
  await page.locator(INPUT).fill("bucle de eventos asíncrono inexistente");
  await expect(page.locator(STATUS)).toContainText("Sin resultados");
  await expect(page.locator(RESULTS)).toBeHidden();
  expect(new Set(indexes).size).toBe(cards.length);
  expect(errors).toEqual([]);
});

test("el buscador de la portada se maneja con el teclado y Escape lo cierra", async ({ page, errors }) => {
  await page.goto("/");
  await page.locator(INPUT).fill("bucle de eventos");
  await expect(page.locator(`${RESULTS} .search-result`).first()).toBeVisible();
  await page.locator(INPUT).press("ArrowDown");
  await expect(page.locator(`${RESULTS} a`).first()).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator(`${RESULTS} a`).nth(1)).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator(RESULTS)).toBeHidden();
  await expect(page.locator(INPUT)).toBeFocused();
  expect(errors).toEqual([]);
});

test("la portada lee ?q= y busca al cargar", async ({ page, errors }) => {
  await page.goto("/?q=bucle%20de%20eventos#buscar");
  await expect(page.locator(INPUT)).toHaveValue("bucle de eventos");
  await expect(page.locator(`${RESULTS} .ls-group`).first()).toBeVisible();
  expect(errors).toEqual([]);
});

test("si falla el índice de un libro se busca en los demás", async ({ page, errors }) => {
  await page.route(/\/python\/search\.json$/, (route) => route.abort());
  await page.goto("/");
  await page.locator(INPUT).fill("bucle de eventos");
  await expect(page.locator(`${RESULTS} .ls-group`).first()).toBeVisible();
  expect(errors.some((error) => error.includes("índice de un libro"))).toBe(true);
  errors.length = 0;
});

test("un error de red en todos los índices se muestra en el buscador de la portada", async ({ page, errors }) => {
  await page.route(/\/search\.json$/, (route) => route.abort());
  await page.goto("/");
  await page.locator(INPUT).fill("bucle de eventos");
  await expect(page.locator(STATUS)).toContainText("No se han podido cargar");
  await expect(page.locator(RESULTS)).toBeHidden();
  expect(errors.some((error) => error.includes("Error en la búsqueda"))).toBe(true);
  errors.length = 0;
});

test("el buscador del libro enlaza a la búsqueda en toda la biblioteca", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  await page.locator("#search-input").fill("bucle de eventos");
  const link = page.getByRole("link", { name: "Buscar «bucle de eventos» en toda la biblioteca →" });
  await expect(link).toBeVisible();
  await expect(page.locator("#search-results .search-result").first()).not.toHaveClass(/search-all/);
  await link.click();
  await expect(page).toHaveURL(/\/\?q=bucle\+de\+eventos#buscar$/);
  await expect(page.locator(INPUT)).toHaveValue("bucle de eventos");
  await expect(page.locator(`${RESULTS} .ls-group`).first()).toBeVisible();
  expect(errors).toEqual([]);
});

test("el enlace a la biblioteca sale también sin resultados en el libro", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  await page.locator("#search-input").fill("zxqvw");
  await expect(page.locator("#search-results")).toContainText("Sin resultados para «zxqvw».");
  await expect(page.getByRole("link", { name: "Buscar «zxqvw» en toda la biblioteca →" })).toBeVisible();
  expect(errors).toEqual([]);
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`los resultados de la portada no desbordan en modo ${colorScheme}`, async ({ page, errors }) => {
    await page.emulateMedia({ colorScheme });
    await page.goto("/");
    await page.locator(INPUT).fill("bucle de eventos");
    await expect(page.locator(`${RESULTS} .ls-group`).first()).toBeVisible();
    expect(await overflowX(page)).toBeLessThanOrEqual(0);
    expect(errors).toEqual([]);
  });
}
