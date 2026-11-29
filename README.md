# stack-library

Biblioteca personal de libros-guía técnicos en español, escritos en Markdown (`books/`) y publicados como web estática con [Astro](https://astro.build).

## Uso

Requiere Node 24 (fijado en `mise.toml`).

```bash
npm install
npm run dev       # servidor de desarrollo
npm run build     # genera dist/
npm run preview   # sirve dist/
```

Para publicar en una subcarpeta: `BASE_PATH=/stack-library/ npm run build`. Cada `push` a `main` se publica en GitHub Pages con `.github/workflows/pages.yml` (en *Settings → Pages*, la fuente tiene que ser "GitHub Actions").

## Comprobaciones

```bash
npm run verify    # ESLint, astro check, Vitest y build
npm run e2e       # Playwright en escritorio y móvil (la primera vez: npx playwright install chromium)
```

Los ejemplos de Python de los capítulos se comprueban con `python tools/check_examples.py .venv/bin/python books/python/chapters/*.md` (sus tests: `.venv/bin/python -m pytest`). El entorno Python de desarrollo se crea con `uv venv .venv && uv pip install -r requirements-dev.txt`.
