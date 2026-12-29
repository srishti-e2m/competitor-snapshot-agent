# Competitor Snapshot Agent

Signal Brief is a research workspace for pitch preparation. Enter a company name or website, follow the agent's tool choices, and open a saved, source-linked snapshot covering offer, pricing, audience and recent news.

## Start locally

Requirements are Docker Desktop with Compose and API keys for Gemini and Tavily.

1. Copy `.env.example` to `.env`.
2. Set `GEMINI_API_KEY` and `TAVILY_API_KEY` in `.env`. Set `ACCESS_CODE` to the code you want to use for this workspace.
3. Run `docker compose up --build`.
4. Open http://localhost:3000 and enter the access code. API documentation is at http://localhost:8000/docs.

Compose starts PostgreSQL, FastAPI and Nginx. A clearly marked fictional example is seeded on first startup. Without provider keys you can browse the example, but live research requires both keys. The local Compose default code is `change-me` if no code is configured. The database persists in the Compose volume.

## Demo

Open **Presentation** in the workspace or visit `/presentation.html` for the slide view. Use the arrow keys to navigate and **Print / Save PDF** to export it. Mentor and Loom scripts are in [docs/presentation-scripts.md](docs/presentation-scripts.md).

1. Start research for Buttondown or another company. Open its run to watch the step log.
2. Open two source links in the snapshot. Hover over a claim to see the evidence excerpt.
3. Try a small business such as Fleurs On Sunday. Review the gaps alongside the available evidence.
4. Inspect input and output tokens and estimated model cost above the report.
5. Run the same company again to see detected changes. Select two or three completed runs in the workspace to compare them.

The comparison aligns categories across companies and shows sourced price examples when amounts are available. Examples can differ by product, size, location and date. New runs also look for public social profiles linked by the company website. When the step budget permits, the agent searches for a public post from a linked account. Open the company website link to verify the profile attribution. Older snapshots may not include social research.

Provider availability, search results and quotas can affect a live run. Costs shown are estimates based on configured model rates. Tavily credits are separate.

## How it works

The FastAPI endpoint creates a PostgreSQL run and launches a background task. The hand-written loop asks Gemini to choose `web_search`, `fetch_page` or `submit_snapshot`. Search uses Tavily and page reads return plain text. Each step records its input, output and model token usage. Server-sent events stream the log to the browser. The final report retains claims with evidence found in the cited source and records missing information.

Runs, steps and snapshots are stored in PostgreSQL. Re-running the same normalized company name compares the new report with the latest earlier snapshot. Changes are heuristic and a missing claim may reflect a failed search. The comparison view supports up to three saved runs.

Step, token and estimated model-cost budgets are configurable in `.env`. The loop reserves space for each model request and caps its output. Token estimation is conservative and actual provider accounting can differ. Provider retries and search credits are outside the model-cost estimate.

## Tests and CI

Run `cd backend`, install `requirements.txt` and run `python -m pytest -q`. Tests use a fake model and do not require provider keys. The GitHub Actions CI workflow runs tests and builds the Compose image on pull requests and pushes to main.

For an optional live evaluation, start the app, set `ACCESS_CODE` and optionally `API_URL` in your shell, then run `python evals/run_evals.py` from the repository root. It uses provider quota.

## Deployment

### Railway

1. Create a Railway project from this GitHub repository and add PostgreSQL.
2. Set the backend service root to `backend`. The service builds from its Dockerfile and uses `/health`.
3. Configure `DATABASE_URL` with the PostgreSQL service reference, `GEMINI_API_KEY`, `TAVILY_API_KEY`, `ACCESS_CODE` and `SEED=1`. Set any desired budgets and model rates.
4. Generate a public domain for the backend.

### Vercel

1. Import the repository and set the root directory to `frontend`.
2. Set the environment variable `API_URL` to the Railway HTTPS domain. The build script writes the deployed frontend configuration.
3. Deploy, then set `CORS_ORIGINS` on Railway to the Vercel origin and redeploy the backend.

Live URL _pending deployment_.

### Monthly research

The optional GitHub Actions monthly workflow re-runs up to ten distinct completed companies on the first day of each month. Set repository Actions secrets `API_URL` and `ACCESS_CODE` to the deployed backend URL and workspace code. It can also be started manually. Each new run is saved with its comparison.

## Git workflow

Create a feature branch, commit focused changes and open a pull request into `main`. CI runs on the pull request. See [DECISIONS.md](DECISIONS.md) for implementation trade-offs.

## Project layout

- `backend/app` — FastAPI, agent loop, tools and PostgreSQL schema
- `backend/tests` — deterministic tests
- `frontend` — static workspace and Vercel build
- `scripts` — API client and scheduled reruns
- `evals` — optional live evaluation
