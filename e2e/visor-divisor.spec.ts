import { expect, test } from "./fixtures";

// El visor del divisor está en el capítulo 8 de Circuitos, en «El divisor de tensión». Se monta con el
// script de la página y responde a los deslizadores y a la carga de salida. Sin red ni CDN.
const DIVIDER_CHAPTER = "/circuits/cap-08/";

test("el visor del divisor se monta y actualiza la tensión de salida y la carga", async ({ page, errors }) => {
  await page.goto(DIVIDER_CHAPTER);
  const visor = page.locator('[data-visor="divisor"]');
  await expect(visor).toHaveAttribute("data-ready", "1");

  // Valor inicial: R1 = R2 = 10 kΩ, así que la salida es la mitad de 9 V.
  const readout = visor.locator(".visor-readout dd");
  await expect(readout.nth(0)).toHaveText("4,50 V");
  await expect(readout.nth(1)).toHaveText("0,50 (50 %)");

  // R2 a un valor intermedio: 100 kΩ. La salida sube a 8,18 V y la relación a 0,91.
  await visor.locator('input[type="range"]').nth(1).evaluate((input: HTMLInputElement) => {
    input.value = "750";
    input.dispatchEvent(new Event("input"));
  });
  await expect(visor.locator("output").nth(1)).toHaveText("100 kΩ");
  await expect(readout.nth(0)).toHaveText("8,18 V");
  await expect(readout.nth(1)).toHaveText("0,91 (91 %)");

  // Con una carga de 10 kΩ en la salida, la salida baja a 4,29 V: una caída de 3,90 V.
  const bar = visor.locator("svg").first();
  const fill = bar.locator(".visor-bar-fill");
  const widthBefore = await fill.getAttribute("width");
  await visor.getByRole("checkbox").check();
  await expect(readout.nth(0)).toHaveText("4,29 V");
  await expect(readout.nth(3)).toHaveText("3,90 V");
  await expect(bar.locator(".visor-marker")).toHaveAttribute("visibility", "visible");
  expect(await fill.getAttribute("width")).not.toBe(widthBefore);

  expect(errors).toEqual([]);
});

test("el visor del divisor cabe en el móvil y no desborda la página", async ({ page, errors }, info) => {
  test.skip(info.project.name !== "mobile", "solo en el perfil de móvil");
  await page.goto(DIVIDER_CHAPTER);
  const visor = page.locator('[data-visor="divisor"]');
  await expect(visor).toHaveAttribute("data-ready", "1");
  const width = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(width).toBe(0);
  expect(errors).toEqual([]);
});
