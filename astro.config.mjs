import path from "node:path";
import process from "node:process";
import { defineConfig } from "astro/config";

const BOOKS_DIR = path.resolve("books");
const BOOKS_LOADER = path.resolve("src/lib/books.ts");

// Astro cachea getStaticPaths en dev y no vigila books/: un cambio ahí se anuncia como un cambio
// del cargador para que Astro invalide las rutas que dependen de él y recargue la página.
function reloadOnBookChanges() {
  return {
    name: "reload-on-book-changes",
    configureServer(server) {
      server.watcher.add(BOOKS_DIR);
      server.watcher.on("all", (_event, file) => {
        if (file.startsWith(BOOKS_DIR + path.sep)) {
          server.watcher.emit("change", BOOKS_LOADER);
        }
      });
    },
  };
}

// BASE_PATH permite publicar en una subcarpeta (por ejemplo /stack-library/ en GitHub Pages).
export default defineConfig({
  base: process.env.BASE_PATH ?? "/",
  trailingSlash: "ignore",
  build: { format: "directory" },
  vite: { plugins: [reloadOnBookChanges()] },
});
