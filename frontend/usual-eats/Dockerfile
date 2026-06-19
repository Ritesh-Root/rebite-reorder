# Build + serve the Re:Bite frontend (TanStack Start SSR) for Cloud Run.
FROM oven/bun:1 AS base
WORKDIR /app

# Install dependencies (cached layer).
COPY package.json bun.lock bunfig.toml ./
RUN bun install --frozen-lockfile

# Build the app.
COPY . .
RUN bun run build

ENV NODE_ENV=production
ENV PORT=8080
EXPOSE 8080

# vite preview serves the production SSR build; bind to all interfaces on Cloud Run's $PORT.
CMD ["sh", "-c", "bun run preview --host 0.0.0.0 --port ${PORT}"]
