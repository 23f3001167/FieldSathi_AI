FROM node:24-bookworm-slim AS build
WORKDIR /srv
COPY package*.json ./
RUN npm ci
COPY . .
ENV API_INTERNAL=http://backend:8110 NEXT_TELEMETRY_DISABLED=1
RUN npm run build
FROM node:24-bookworm-slim
WORKDIR /srv
COPY --from=build --chown=node:node /srv/.next/standalone ./
COPY --from=build /srv/.next/static ./.next/static
COPY --from=build /srv/public ./public
USER node
ENV HOSTNAME=0.0.0.0 PORT=3000
CMD ["node","server.js"]
