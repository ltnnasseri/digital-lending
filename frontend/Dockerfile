# ── Stage 1: base ────────────────────────────────────────────────────────────
FROM node:22-alpine AS base

WORKDIR /app

ENV NODE_ENV=development

# ── Stage 2: dependencies ────────────────────────────────────────────────────
FROM base AS dependencies

COPY package.json package-lock.json* ./
RUN npm ci --prefer-offline 2>/dev/null || npm install

# ── Stage 3: development ─────────────────────────────────────────────────────
FROM dependencies AS development

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

# ── Stage 4: builder (production) ────────────────────────────────────────────
FROM dependencies AS builder

COPY . .

ENV NODE_ENV=production
RUN npm run build

# ── Stage 5: production (nginx static) ───────────────────────────────────────
FROM nginx:alpine AS production

# Copy built assets
COPY --from=builder /app/dist /usr/share/nginx/html

# SPA routing: redirect all 404s to index.html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost/health || exit 1

CMD ["nginx", "-g", "daemon off;"]
