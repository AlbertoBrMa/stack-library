import { BOOK, CHAPTER, expect, test } from "./fixtures";

const SECTION = "section#is-frente-a";

test("un apunte a medio escribir se recupera al volver al capítulo y se descarta al cancelar", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  const section = page.locator(SECTION);
  await section.getByRole("button", { name: /^Apunte/ }).click();
  await section.locator("textarea").fill("Sin guardar todavía");
  await page.goto(BOOK);
  await page.goto(CHAPTER);
  await expect(section.locator("textarea")).toHaveValue("Sin guardar todavía");
  await expect(section.locator(".note-draft")).toBeVisible();
  await section.getByRole("button", { name: "Cancelar" }).click();
  await page.reload();
  await expect(section.locator("textarea")).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("el progreso guardado por capítulo (formato antiguo) se traduce a la clave de cada capítulo", async ({ page, errors }, info) => {
  test.skip(info.project.name === "mobile", "el contador se oculta en móvil");
  await page.goto(BOOK);
  await page.evaluate(() => {
    localStorage.setItem("stack-library:python:progress", JSON.stringify({ read: [1, 3], last: 3, at: Date.now() }));
  });
  await page.goto(CHAPTER);
  await expect(page.locator("#read-counter")).toHaveText("2/23 leídos");
  await expect(page.locator('.toc-link[data-key="execution"]')).toHaveClass(/is-read/);
  await expect(page.locator('.toc-link[data-key="names"]')).toHaveClass(/is-read/);
  const stored = await page.evaluate(() => localStorage.getItem("stack-library:python:progress"));
  // Al abrir el capítulo se guarda ya con claves: lo que se renumere después no lo mueve.
  expect(JSON.parse(stored ?? "{}")).toMatchObject({ read: ["execution", "names"], last: "objects" });
  expect(errors).toEqual([]);
});
