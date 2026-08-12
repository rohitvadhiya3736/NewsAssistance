# Frontend — Financial AI Assistant Dashboard

Next.js 15 (App Router) + TypeScript + Tailwind CSS.

## Pages

- `/` — Dashboard: live quote, candlestick chart (`lightweight-charts`), technical
  indicators, news feed, sentiment gauge, next-session prediction card, fundamentals.
- `/chat` — AI chat interface backed by the LangChain agent (`POST /chat`).
- `/upload` — PDF upload for annual reports / earnings decks / SEC filings, plus
  a live status list of indexing progress.

## Local development

```bash
cp .env.local.example .env.local
npm install
npm run dev
```

Edit `.env.local` if the backend isn't on `localhost:8000` — set `NEXT_PUBLIC_API_BASE_URL`.

## Production build

```bash
npm run build
npm run start
```

`next.config.mjs` sets `output: "standalone"`, so the Docker image only ships the
minimal server bundle (see `Dockerfile`) rather than the full `node_modules` tree.

## Structure

```
app/            Route segments (dashboard, chat, upload) + layout + globals.css
components/     Presentational + client components (chart, feed, gauge, chat UI, ...)
lib/api.ts      Typed fetch wrapper around the backend's /api/v1 routes
lib/types.ts    TypeScript mirrors of the backend Pydantic schemas
```
