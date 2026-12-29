# Signal Brief presentation scripts

## Before presenting

1. Open the workspace and the Presentation link. Check that the deployed version contains the latest changes.
2. Run `https://www.e2msolutions.com` and wait for completion. Open the audience source and confirm the output describes digital agencies. If the run lacks evidence, explain the gap and use the official About page as a reference.
3. Find completed Starbucks and Tim Hortons runs in the same workspace. If either is missing, run it before recording. Select both and confirm the comparison opens.
4. Keep the official E2M About page and the two comparison source links ready. Avoid showing access codes or API keys on screen.
5. Use the run's actual token and cost figures. Search credits are separate from the estimated model cost.

## Mentor presentation · about 6 minutes

### Opening and problem · 0:00–0:45

“Hello. Our project is the Competitor Snapshot Agent, which we call Signal Brief. Before a pitch, a strategist often opens several competitor pages to understand what a company sells, how it prices its services, who it serves and what it has announced. Our goal was to bring those findings into a short brief with a source for each claim. The user enters a company name or website and follows the agent's progress.”

### Architecture · 0:45–1:30

“The frontend sends a run request to FastAPI. The API starts a background task that runs our Python agent loop. The loop uses Gemini to select actions and draft claims, Tavily to discover pages, and a page reader to retrieve evidence. PostgreSQL stores runs, steps and snapshots. The browser receives the step log through server-sent events. Docker Compose starts the local services. The hosted frontend is on Vercel and the API and database are on Railway.”

### Logic and choices · 1:30–2:45

“We wrote the loop ourselves so we could see each decision and enforce the step, token and estimated cost limits. Search discovers candidate pages. Fetch reads the page. We check whether a claim's evidence appears in the source and whether it fits the section. We prefer explicit audience statements and label supported inferences. When evidence is missing, we report the gap. Social profiles are included when linked from the company site, and public posts are checked when the step budget allows.

Gemini helps interpret varied language and choose actions. A fixed set of rules alone would be easier to predict, but would struggle with varied wording. We still use rules for evidence and section checks. Tavily helps discover relevant pages, while direct reads alone need URLs in advance. FastAPI fits our Python backend. Server-sent events suit the one-way progress log; a WebSocket would add two-way messaging we do not need. PostgreSQL keeps shared history across runs. SQLite would be simpler for a single local process. We used plain JavaScript for the small frontend, keeping the build straightforward. A framework could make sense as the interface grows.”

### E2M demonstration · 2:45–4:00

“Here is a run for E2M Solutions. Watch the search and page-read entries. The snapshot shows the offer, pricing if public, audience and recent news when verified. E2M describes itself as a white-label partner for digital agencies. The audience is digital agencies looking for delivery support under their own brand. Let me open the official About page and FAQ to check that interpretation. The live snapshot may vary with the available pages. Here are the actual token counts and estimated model cost. Search-provider credits are separate.”

### Comparison and close · 4:00–6:00

“I’ll select the saved Starbucks and Tim Hortons runs and open Compare selected. The categories line up across companies, so we can inspect offer, pricing, audience and news together. The chart shows sourced price examples where amounts are available. Sizes, locations and products can differ, so we check the linked pages before comparing prices directly. Here are two source links. A rerun saves a new snapshot and highlights changes in the main sections. The main limitation is public evidence availability. Our next improvement would be broader official-page coverage and more reliable location-specific price collection. Thank you. I’m happy to take questions.”

## Loom recording · about 4 minutes

### 0:00–0:30 · Show the workspace

“Hi, this is Signal Brief, our Competitor Snapshot Agent. Pitch teams spend time collecting competitor information from scattered pages. This workspace accepts a company name or website and produces a brief with links to the evidence.”

### 0:30–1:15 · Open Presentation, show architecture and logic

“The frontend sends a request to FastAPI. A background Python loop uses Gemini to choose actions, Tavily to find pages and a page reader to collect text. We check claims against the fetched evidence, stop at the configured limits and save the result in PostgreSQL. The live log streams back to the browser. We wrote the loop directly so the decisions and limits are visible. Search helps discover pages, and the source checks help keep the output traceable.”

### 1:15–2:35 · Show the E2M run

“I’ll use E2M Solutions. I can see the search and fetch steps here. E2M describes its white-label services for digital agencies. The audience is digital agencies that need delivery capacity under their own brand. I’ll open the official source to check it. The report also shows public pricing when it can verify it, recent news when available, and any gaps. These are the tokens and estimated model cost for this actual run. Search credits are separate.”

### 2:35–3:35 · Compare the saved runs

“Now I’ll select the saved Starbucks and Tim Hortons runs and compare them. The rows align the offer, pricing, audience and news. These price examples may cover different items and locations, so I’ll open the sources before drawing a direct price conclusion. If a snapshot has official social links, we can inspect those too.”

### 3:35–4:00 · Finish

“Each snapshot is saved, and we can run the same company again to see changes. The goal is a quick, traceable starting point for pitch preparation. Thanks for watching.”

## Questions the mentor may ask

- **Why have a model and rules?** The model handles varied language and tool decisions. Rules check evidence presence, section fit and budget limits. These checks cannot guarantee the interpretation is correct.
- **Why not use only a scraper?** A page reader needs a URL and may miss content rendered dynamically. Search helps discover relevant pages; extraction fallback can improve coverage.
- **What if a company has no public price?** The report records the gap. A labeled third-party estimate is only useful with its source and scope.
- **Why PostgreSQL and SSE?** PostgreSQL stores shared run history. SSE streams one-way progress updates to the browser.
- **What is the cost?** The displayed amount estimates model usage using configured rates. Tavily credits and hosting are separate.
- **How accurate is the audience?** Prefer explicit statements. A labeled inference is a starting point that should be checked against its source.

## Local demo talking points

The local workspace has Starbucks run 19, E2M run 22 and Tim Hortons run 21. IDs can differ in the hosted workspace. Run 22 identifies E2M as a white-label partner for digital agencies and links its [official website](https://www.e2msolutions.com/). Its pricing comes from the [official pricing FAQ](https://www.e2msolutions.com/faqs/how-much-do-e2ms-white-label-agency-services-cost/). No recent news was verified in that run.

For the comparison, the saved [Starbucks price guide](https://www.thepricer.org/starbucks-menu-prices/) reports a US beverage range of $3–$8. The saved [Tim Hortons guide](https://timhortonsprices.com/prices/) lists a Take Twelve box at $23.99. These are third-party examples for different products and quantities. Do not compare the two amounts as equivalent unit prices. The Tim Hortons run has no verified audience or news, so explain those gaps during the demo. The older run predates the latest official-social filtering. Use its price source for this example and avoid presenting its social links as official.

## Module topics to mention

| Topic | Where it appears |
|---|---|
| Tool calling | The hand-written loop selects search, fetch and submission actions. |
| Web research | Tavily discovers pages and the page reader retrieves text. |
| Grounding | Evidence excerpts are checked against fetched text and the report links to sources. |
| Limits | Steps, tokens and estimated model cost bound the run. |
| Background work | FastAPI runs the job and streams progress with SSE. |
| Persistence | PostgreSQL saves runs, steps and snapshots for reruns. |
| Delivery | Docker Compose supports local use, CI runs tests, and Vercel and Railway host the services. |

This maps the project to the named assignment topics. Add any course-specific terminology from your module notes before presenting.

## Official E2M references

- https://www.e2msolutions.com/about-e2m/
- https://www.e2msolutions.com/faqs/what-is-e2m-and-what-white-label-services-do-they-offer/
