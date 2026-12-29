# Competitor snapshot agent
Give it a company; it searches and reads the web, then returns a one-page snapshot with a source on every claim.

    form -> FastAPI -> background agent loop (LLM <-> web_search / fetch_page)
      ^                      |
      +---- SSE step log <- PostgreSQL (runs, steps, snapshots)

## Run locally
1. `cp .env.example .env` and add `GEMINI_API_KEY` (free from Google AI Studio) and `TAVILY_API_KEY`
2. `docker compose up --build`
3. Open http://localhost:3000 (API docs at http://localhost:8000/docs)

Tests: `cd backend && pip install -r requirements.txt && python -m pytest`

## Features
Access code on all data, live step log, sourced claims, honest gaps, step/token/cost caps, change tracking,
side-by-side comparison of 2 or 3 saved runs, monthly re-runs and a live eval script.

Set `ACCESS_CODE` in `.env` to a long random value. It is required.

## Deploy
**Railway:** new project from the repo; set the service root directory to `backend`; add PostgreSQL.
Set `DATABASE_URL=${{Postgres.DATABASE_URL}}`, both API keys, `SEED=1`, then generate a domain.

**Vercel:** put the Railway URL in `frontend/config.js` and commit. Import the repo with root directory `frontend`, preset "Other".
Then set `CORS_ORIGINS` on Railway to the Vercel URL (no trailing slash) and redeploy.

Live URL: _add after deploying_

Also set `ACCESS_CODE` on Railway and `/health` as the healthcheck path.
For monthly re-runs add GitHub repository secrets `API_URL` and `ACCESS_CODE`.

## Demo script
1. Sign in, run a small software company and narrate the live steps.
2. Open two Source links.
3. Run a tiny local business and show "What we could not find".
4. Show tokens and estimated cost.
5. Run again to show changes, then compare saved runs.
