# Image du dashboard Next.js (WG-27)
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
# Versions figées par package-lock.json, sans exécuter de scripts d'installation
RUN npm ci --ignore-scripts
COPY . .
# Adresse de l'API vue par le navigateur, intégrée au moment de la construction
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
# L'application ne tourne pas en root
USER node
EXPOSE 3000
CMD ["node", "server.js"]
