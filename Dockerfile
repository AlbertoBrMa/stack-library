FROM node:24-alpine AS base
WORKDIR /app

# Desarrollo: el código se monta desde el host. Se ejecuta como `node` (uid 1000) para no dejar
# ficheros de root en el repositorio; node_modules es un volumen que hereda este propietario.
FROM base AS dev
RUN mkdir -p /app/node_modules && chown -R node:node /app
USER node
EXPOSE 4321
CMD ["sh", "-c", "npm ci && npx astro dev --host 0.0.0.0 --port 4321 --ignore-lock"]

FROM base AS build
COPY package.json package-lock.json ./
RUN npm ci
COPY astro.config.mjs tsconfig.json ./
COPY src ./src
COPY books ./books
COPY public ./public
ARG BASE_PATH=/
ENV BASE_PATH=${BASE_PATH}
ARG PUBLIC_FIREBASE_CONFIG=""
ENV PUBLIC_FIREBASE_CONFIG=${PUBLIC_FIREBASE_CONFIG}
RUN npm run build

FROM nginx:1.29-alpine AS web
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
