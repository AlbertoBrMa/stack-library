import { expect, overflowX, test } from "./fixtures";

const FIGURE_CHAPTER = "/computer/cap-01/";
const FIGURE_SECTION = "section#el-modelo-de-von-neumann";
const WIDE_FIGURE_CHAPTER = "/digital/cap-21/";

test("las figuras se insertan en línea, accesibles y con pie", async ({ page, errors }) => {
  await page.goto(FIGURE_CHAPTER);
  const figure = page.locator(`${FIGURE_SECTION} figure.fig`);
  await expect(figure).toBeVisible();
  const svg = figure.locator("svg");
  await expect(svg).toHaveAttribute("role", "img");
  await expect(svg).toHaveAttribute("aria-label", /arquitectura de von Neumann/);
  await expect(figure.locator("figcaption")).toContainText("CPU, memoria y E/S");
  const box = await svg.boundingBox();
  expect(box?.height ?? 0).toBeGreaterThan(100);
  expect(errors).toEqual([]);
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`una figura ancha no desborda la página (${colorScheme})`, async ({ page, errors }) => {
    await page.emulateMedia({ colorScheme });
    await page.goto(WIDE_FIGURE_CHAPTER);
    await page.locator("figure.fig").first().scrollIntoViewIfNeeded();
    expect(await overflowX(page)).toBeLessThanOrEqual(0);
    expect(errors).toEqual([]);
  });
}

test("Preguntar envía la descripción de la figura, no sus etiquetas", async ({ page, context, errors }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto(FIGURE_CHAPTER);
  await page.locator(FIGURE_SECTION).getByRole("button", { name: "Preguntar" }).click();
  await page.getByRole("button", { name: "Solo copiar la pregunta" }).click();
  await expect(page.locator("#toast")).toContainText("Pregunta copiada");
  const copied = await page.evaluate(() => navigator.clipboard.readText());
  expect(copied).toContain("[Figura: Diagrama de bloques de la arquitectura de von Neumann.");
  expect(copied).not.toContain("bus: direcciones, datos y control");
  expect(errors).toEqual([]);
});

test("la búsqueda encuentra el texto alternativo de una figura", async ({ page, errors }) => {
  await page.goto(FIGURE_CHAPTER);
  const search = page.locator("#search-input");
  await search.fill("flecha de doble sentido");
  await expect(page.locator("a.search-result").first()).toContainText("El modelo de von Neumann");
  expect(errors).toEqual([]);
});
