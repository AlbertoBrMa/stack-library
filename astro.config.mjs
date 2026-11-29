import process from "node:process";
import { defineConfig } from "astro/config";

// BASE_PATH permite publicar en una subcarpeta (por ejemplo /stack-library/ en GitHub Pages).
export default defineConfig({
  base: process.env.BASE_PATH ?? "/",
  trailingSlash: "ignore",
  build: { format: "directory" },
});
