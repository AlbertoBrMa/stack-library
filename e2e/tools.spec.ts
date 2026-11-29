import { CHAPTER, expect, test } from "./fixtures";

test("la búsqueda ignora tildes y mayúsculas y resalta la coincidencia", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  await page.locator("#search-input").fill("RECOLECCION DE BASURA");
  const first = page.locator(".search-result").first();
  await expect(first).toBeVisible();
  await expect(first.locator("mark")).toHaveText(/recolección de basura/i);
  await first.click();
  await expect(page).toHaveURL(/cap-\d+\/(#.+)?$/);
  expect(errors).toEqual([]);
});

test("Preguntar incluye la selección y abre ChatGPT con la pregunta", async ({ page, context, errors }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await context.route(/chatgpt\.com/, (route) => route.fulfill({ body: "chat" }));
  await page.goto(CHAPTER);
  const section = page.locator("section#is-frente-a");
  await section.locator(".sec-body p").first().selectText();
  await section.getByRole("button", { name: "Preguntar" }).click();
  await expect(page.locator("#ask-selection-box")).toBeVisible();
  await page.locator("#ask-question").fill("¿Por qué?");
  const requestPromise = context.waitForEvent("request", (request) => request.url().includes("chatgpt.com"));
  await page.getByRole("button", { name: "Abrir en ChatGPT" }).click();
  const request = await requestPromise;
  const prompt = new URL(request.url()).searchParams.get("q") ?? "";
  expect(prompt).toContain("Capítulo 2: Todo es un objeto");
  expect(prompt).toContain("Fragmento concreto que no entiendo:");
  expect(prompt).toContain("Mi duda: ¿Por qué?");
  expect(prompt).not.toContain("Copiar");
  await expect(page.locator("#toast")).toContainText("Copiado y abierto");
  expect(errors).toEqual([]);
});

test("Solo copiar deja la pregunta completa en el portapapeles", async ({ page, context, errors }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto(CHAPTER);
  await page.locator("section#is-frente-a").getByRole("button", { name: "Preguntar" }).click();
  await page.getByRole("button", { name: "Solo copiar la pregunta" }).click();
  await expect(page.locator("#toast")).toContainText("Pregunta copiada");
  const copied = await page.evaluate(() => navigator.clipboard.readText());
  expect(copied).toContain("Sección: is frente a ==");
  expect(copied).toContain("Mi duda: Explícame esta sección de otra manera, más sencilla.");
  expect(errors).toEqual([]);
});

test("una selección deshecha no se envía", async ({ page, errors }) => {
  await page.goto(CHAPTER);
  const section = page.locator("section#is-frente-a");
  await section.locator(".sec-body p").first().selectText();
  await page.evaluate(() => document.getSelection()?.removeAllRanges());
  await section.getByRole("button", { name: "Preguntar" }).click();
  await expect(page.locator("#ask-selection-box")).toBeHidden();
  expect(errors).toEqual([]);
});

test("la búsqueda no descarga el índice sin consulta y se cierra al elegir un resultado", async ({ page, errors }) => {
  const requests: string[] = [];
  page.on("request", (request) => requests.push(request.url()));
  await page.goto(CHAPTER);
  await page.locator("#search-input").fill("a");
  await page.waitForTimeout(300);
  expect(requests.filter((url) => url.endsWith("search.json"))).toEqual([]);
  await page.locator("#search-input").fill("todo es un objeto");
  await page.locator(".search-result").first().click();
  await expect(page.locator("#search-results")).toBeHidden();
  expect(errors).toEqual([]);
});
