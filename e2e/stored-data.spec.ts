import { BOOK, CHAPTER, expect, test } from "./fixtures";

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
