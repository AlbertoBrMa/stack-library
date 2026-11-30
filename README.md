# stack-library

Biblioteca personal de libros-guía técnicos en español, escritos en Markdown (`books/`) y publicados como web estática con [Astro](https://astro.build). La portada los ordena en áreas y series según `books/library.json`, que también lista los libros previstos.

## Uso

Requiere Node 24 (fijado en `mise.toml`).

```bash
npm install
npm run dev       # servidor de desarrollo
npm run build     # genera dist/
npm run preview   # sirve dist/
```

Para publicar en una subcarpeta: `BASE_PATH=/stack-library/ npm run build`. Cada `push` a `main` se publica en GitHub Pages con `.github/workflows/pages.yml` (en *Settings → Pages*, la fuente tiene que ser "GitHub Actions").

## Cuentas y sincronización (opcional)

Sin configuración, el progreso y los apuntes se guardan solo en el navegador. Para que cualquiera pueda iniciar sesión con Google y tenerlos en todos sus dispositivos, la web usa Firebase (plan gratuito Spark):

1. Crea un proyecto en la [consola de Firebase](https://console.firebase.google.com).
2. *Authentication → Sign-in method*: activa **Google**. En *Settings → Authorized domains*, añade el dominio donde se publica la web (por ejemplo, `tu-usuario.github.io`); `localhost` ya viene incluido.
3. *Firestore Database*: crea la base de datos en modo producción y, en *Reglas*, pega el contenido de `firestore.rules` (cada usuario solo puede leer y escribir lo suyo).
4. *Configuración del proyecto → Tus apps*: registra una app web y copia su objeto `firebaseConfig` como JSON en una sola línea. No es secreto: lo protegen las reglas.
5. Pásalo en la variable `PUBLIC_FIREBASE_CONFIG`:
   - en GitHub, en *Settings → Secrets and variables → Actions → Variables*;
   - en local, en un fichero `.env` (ignorado por git), por ejemplo `PUBLIC_FIREBASE_CONFIG='{"apiKey":"…","authDomain":"…","projectId":"…","appId":"…"}'`;
   - con Docker, como variable de entorno al ejecutar `docker compose up -d --build web`.

## Con Docker

```bash
docker compose up -d --build web          # web generada servida con nginx en http://localhost:8080
docker compose --profile dev up dev       # servidor de desarrollo con recarga en http://localhost:4321
```

Los puertos se cambian con `WEB_PORT` y `DEV_PORT`, y la subcarpeta con `BASE_PATH`. Tras editar `books/`, la imagen `web` hay que reconstruirla (`--build`); el servicio `dev` lo recoge solo.

## Comprobaciones

```bash
npm run verify    # ESLint, astro check, Vitest y build
npm run e2e       # Playwright en escritorio y móvil (la primera vez: npx playwright install chromium)
```

Los ejemplos de Python de los capítulos se comprueban con `python tools/check_examples.py .venv/bin/python books/python/chapters/*.md` (sus tests: `.venv/bin/python -m pytest`). El entorno Python de desarrollo se crea con `uv venv .venv && uv pip install -r requirements-dev.txt`. Los de JavaScript, con `node tools/check_examples_js.ts node books/javascript/chapters/*.md` (cada bloque ```` ```js ```` es un programa ESM que se ejecuta en su propio proceso; sus tests van con `npm test`). Los de TypeScript, con `node tools/check_examples_ts.ts node tools/typescript/node_modules/.bin/tsc books/typescript/chapters/*.md` después de `npm ci --prefix tools/typescript` (cada bloque ```` ```ts ```` pasa `tsc` y luego se ejecuta con Node; `// error: TS2322` anota un error de tipos esperado). Los de C, con `python tools/check_examples_c.py gcc books/computer/chapters/*.md` (y lo mismo con `clang`): cada bloque ```` ```c ```` es un programa completo que se compila con `-Wall -Wextra -Werror` y se ejecuta, y sus `printf(...);  // => salida` deben coincidir, en orden, con lo que imprime.
