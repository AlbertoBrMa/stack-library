import { expect, test } from "./fixtures";

// El visor de Bode del RC está en el capítulo 23 de Circuitos, en «El filtro paso bajo RC». Se monta
// con el script de la página y responde a los deslizadores de R y C. Sin red ni CDN.
const FILTER_CHAPTER = "/circuits/cap-23/";

test("el visor de Bode se monta y mueve la frecuencia de corte al cambiar R", async ({ page, errors }) => {
  await page.goto(FILTER_CHAPTER);
  const visor = page.locator('[data-visor="bode-rc"]');
  await expect(visor).toHaveAttribute("data-ready", "1");

  // Valor inicial del libro: 1 kΩ y 100 nF, fc = 1,59 kHz, −3,01 dB y −45° en fc.
  const readout = visor.locator(".visor-readout dd");
  await expect(readout.nth(0)).toHaveText("1,59 kHz");
  await expect(readout.nth(1)).toHaveText("-3,01 dB");
  await expect(readout.nth(2)).toHaveText("-45,0°");

  // R a 10 kΩ (posición intermedia): fc = 159 Hz. La curva se desplaza y la etiqueta cambia.
  const curve = visor.locator("path.visor-curve");
  const before = await curve.getAttribute("d");
  await visor.locator('input[type="range"]').nth(0).evaluate((input: HTMLInputElement) => {
    input.value = "500";
    input.dispatchEvent(new Event("input"));
  });
  await expect(visor.locator("output").nth(0)).toHaveText("10 kΩ");
  await expect(readout.nth(0)).toHaveText("159 Hz");
  await expect(visor.locator(".visor-marker-label")).toHaveText("fc = 159 Hz");
  await expect(visor.locator('input[type="range"]').nth(0)).toHaveAttribute("aria-valuetext", "10 kΩ");
  expect(await curve.getAttribute("d")).not.toBe(before);

  expect(errors).toEqual([]);
});

test("el visor de Bode cabe en el móvil y no desborda la página", async ({ page, errors }, info) => {
  test.skip(info.project.name !== "mobile", "solo en el perfil de móvil");
  await page.goto(FILTER_CHAPTER);
  const visor = page.locator('[data-visor="bode-rc"]');
  await expect(visor).toHaveAttribute("data-ready", "1");
  const width = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(width).toBe(0);
  expect(errors).toEqual([]);
});
