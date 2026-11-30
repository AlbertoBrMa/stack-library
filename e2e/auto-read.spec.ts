import { CHAPTER, expect, test } from "./fixtures";

const MIN_READ_MS = 60_000;

test("el capítulo se marca solo al llegar al final tras un rato leyendo", async ({ page, errors }) => {
  await page.clock.install();
  await page.goto(CHAPTER);
  const check = page.getByLabel("Marcar como leído");
  await check.scrollIntoViewIfNeeded();
  await expect(check).not.toBeChecked();
  await page.clock.fastForward(MIN_READ_MS + 1000);
  await expect(check).toBeChecked();
  await expect(page.locator("#toast")).toContainText("marcado como leído");
  await page.reload();
  await expect(page.getByLabel("Marcar como leído")).toBeChecked();
  expect(errors).toEqual([]);
});

test("no se marca si solo se ve el principio, ni si el lector lo desmarca", async ({ page, errors }) => {
  await page.clock.install();
  await page.goto(CHAPTER);
  await page.clock.fastForward(MIN_READ_MS + 1000);
  const check = page.getByLabel("Marcar como leído");
  await expect(check).not.toBeChecked();
  await check.scrollIntoViewIfNeeded();
  await expect(check).toBeChecked();
  await check.uncheck();
  await page.mouse.wheel(0, -400);
  await check.scrollIntoViewIfNeeded();
  await page.clock.fastForward(MIN_READ_MS);
  await expect(check).not.toBeChecked();
  expect(errors).toEqual([]);
});
