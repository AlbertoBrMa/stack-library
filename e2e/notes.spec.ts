import type { Page } from "@playwright/test";
import { CHAPTER, expect, overflowX, test } from "./fixtures";

const SECTION = "section#is-frente-a";
const NOTES_PAGE = "/apuntes/";

async function writeNote(page: Page, text: string): Promise<void> {
  const section = page.locator(SECTION);
  await section.getByRole("button", { name: /^Apunte/ }).click();
  const textarea = section.locator("textarea");
  await expect(textarea).toBeFocused();
  await textarea.fill(text);
  await section.getByRole("button", { name: "Guardar" }).click();
}

test("un apunte se crea, se edita y se borra, y persiste al recargar", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  const section = page.locator(SECTION);
  await writeNote(page, "Primera línea\n<b>no es HTML</b>");
  const note = section.locator(".note-view");
  await expect(note.locator(".note-text")).toHaveText("Primera línea\n<b>no es HTML</b>");
  await expect(note.locator("b")).toHaveCount(0);
  await expect(section.getByRole("button", { name: "Apunte ✓" })).toBeVisible();

  await page.reload();
  await expect(note.locator(".note-text")).toContainText("Primera línea");
  await note.locator(".note-text").click();
  await expect(section.getByRole("button", { name: "Borrar" })).toBeVisible();
  await section.locator("textarea").fill("Editado");
  await section.getByRole("button", { name: "Guardar" }).click();
  await page.reload();
  await expect(note.locator(".note-text")).toHaveText("Editado");

  await note.getByRole("button", { name: /Editar/ }).click();
  await section.getByRole("button", { name: "Borrar" }).click();
  await expect(section.locator(".note")).toHaveCount(0);
  await page.reload();
  await expect(section.locator(".note")).toHaveCount(0);
  await expect(section.getByRole("button", { name: "Apunte", exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test("Ctrl+Enter guarda, Escape cancela y la introducción admite apunte", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  const intro = page.locator(".chapter-intro");
  await intro.getByRole("button", { name: "Apunte" }).click();
  await page.keyboard.type("Nota de la intro");
  await page.keyboard.press("Control+Enter");
  await expect(intro.locator(".note-text")).toHaveText("Nota de la intro");

  await page.locator(SECTION).getByRole("button", { name: "Apunte" }).click();
  await page.keyboard.type("no se guarda");
  await page.keyboard.press("Escape");
  await expect(page.locator(`${SECTION} .note`)).toHaveCount(0);
  await expect(page.locator(SECTION).getByRole("button", { name: "Apunte" })).toBeFocused();
  expect(errors).toEqual([]);
});

test("Mis apuntes lista los apuntes con su enlace y avisa de secciones desaparecidas", async ({ page, errors }) => {
  await page.goto(NOTES_PAGE);
  await expect(page.locator("#notes-empty")).toBeVisible();
  await page.goto(CHAPTER);
  await writeNote(page, "Para repasar");
  await page.evaluate(() => {
    const key = "stack-library:python:notes";
    const notes: unknown = JSON.parse(localStorage.getItem(key) ?? "{}");
    localStorage.setItem(key, JSON.stringify({ ...(notes as object), "2/ya-no-existe": { text: "Huérfano", at: 1 } }));
  });
  await expect(page.locator("#sidebar a.toc-notes")).toHaveAttribute("href", NOTES_PAGE);
  await page.goto(NOTES_PAGE);
  await expect(page.locator("#notes-empty")).toBeHidden();
  const book = page.locator('.notes-book[data-book="python"]');
  await expect(book.locator("h2")).toHaveText("Python por dentro");
  await expect(book.locator("h3")).toHaveText("2. Todo es un objeto");
  const link = book.getByRole("link", { name: "is frente a ==" });
  await expect(link).toHaveAttribute("href", "/python/cap-02/#is-frente-a");
  await expect(book.locator(".note-card").first()).toContainText("Para repasar");
  await expect(book.getByRole("link", { name: "Sección desaparecida" })).toHaveAttribute("href", "/python/cap-02/");
  await link.click();
  await expect(page).toHaveURL(/cap-02\/#is-frente-a$/);
  expect(errors).toEqual([]);
});

test("la biblioteca enlaza a Mis apuntes", async ({ page, errors }) => {
  await page.goto("/");
  await page.locator(".library-footer").getByRole("link", { name: "Mis apuntes" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Mis apuntes");
  expect(errors).toEqual([]);
});

test("los apuntes no desbordan en horizontal en claro ni en oscuro", async ({ page, errors }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto(CHAPTER);
  await writeNote(page, "x".repeat(300));
  for (const scheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: scheme });
    await page.goto(CHAPTER);
    await page.locator(".chapter-intro").getByRole("button", { name: "Apunte" }).click();
    expect(await overflowX(page), `capítulo (${scheme})`).toBeLessThanOrEqual(0);
    await page.goto(NOTES_PAGE);
    await expect(page.locator(".note-card")).toHaveCount(1);
    expect(await overflowX(page), `apuntes (${scheme})`).toBeLessThanOrEqual(0);
  }
  expect(errors).toEqual([]);
});
