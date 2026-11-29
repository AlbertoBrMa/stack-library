import { test as base, expect, type Page } from "@playwright/test";

export const BOOK = "/python/";
export const CHAPTER = "/python/cap-02/";

/** Falla el test si la página registra errores de JavaScript o en la consola. */
export const test = base.extend<{ errors: string[] }>({
  errors: async ({ page }, use) => {
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("console", (message) => {
      if (message.type() === "error") {
        errors.push(message.text());
      }
    });
    await use(errors);
    expect(errors).toEqual([]);
  },
});

export async function overflowX(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
}

export { expect };
