import { expect, test } from "./fixtures";

// El visor del RC está en el capítulo 14 de Circuitos: se monta con el script de la página y
// responde a los deslizadores y al modo carga/descarga. Sin red ni CDN.
const RC_CHAPTER = "/circuits/cap-14/";

test("el visor del RC se monta y actualiza τ, la tensión y la curva", async ({ page, errors }) => {
  await page.goto(RC_CHAPTER);
  const visor = page.locator('[data-visor="rc"]');
  await expect(visor).toHaveAttribute("data-ready", "1");
  await expect(visor.locator('input[type="range"]')).toHaveCount(2);

  // Valor inicial del libro: 1 kΩ y 1 µF, τ = 1 ms, en la carga 3,16 V a un τ.
  const readout = visor.locator(".visor-readout dd");
  await expect(readout.nth(0)).toHaveText("1,00 ms");
  await expect(readout.nth(1)).toHaveText("3,16 V");

  // Resistencia al máximo (1 MΩ): τ = 1 s.
  await visor.locator('input[type="range"]').nth(0).evaluate((input: HTMLInputElement) => {
    input.value = input.max;
    input.dispatchEvent(new Event("input"));
  });
  await expect(readout.nth(0)).toHaveText("1,00 s");
  await expect(visor.locator("output").nth(0)).toHaveText("1 MΩ");

  // Valor intermedio: 31,6 kΩ con 1 µF, τ = 31,6 ms. La curva tiene que cambiar y el lector de pantalla
  // tiene que oír el valor, no la posición del deslizador.
  const curve = visor.locator("path.visor-curve");
  const before = await curve.getAttribute("d");
  await visor.locator('input[type="range"]').nth(0).evaluate((input: HTMLInputElement) => {
    input.value = "500";
    input.dispatchEvent(new Event("input"));
  });
  await expect(readout.nth(0)).toHaveText("31,6 ms");
  await expect(visor.locator("output").nth(0)).toHaveText("31,6 kΩ");
  await expect(visor.locator('input[type="range"]').nth(0)).toHaveAttribute("aria-valuetext", "31,6 kΩ");
  expect(await curve.getAttribute("d")).not.toBe(before);

  // Descarga: a un τ queda el 37 % de 5 V (1,84 V).
  await visor.getByRole("button", { name: "Descarga" }).click();
  await expect(visor.getByRole("button", { name: "Descarga" })).toHaveAttribute("aria-pressed", "true");
  await expect(readout.nth(1)).toHaveText("1,84 V");
  await expect(visor.locator("svg")).toHaveAttribute("aria-label", /descarga/);

  expect(errors).toEqual([]);
});

test("el visor cabe en el móvil y no desborda la página", async ({ page, errors }, info) => {
  test.skip(info.project.name !== "mobile", "solo en el perfil de móvil");
  await page.goto(RC_CHAPTER);
  const visor = page.locator('[data-visor="rc"]');
  await expect(visor).toHaveAttribute("data-ready", "1");
  const width = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(width).toBe(0);
  expect(errors).toEqual([]);
});
