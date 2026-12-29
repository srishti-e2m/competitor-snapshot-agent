# Decisions

## Agent design

The loop is written directly in Python so each model request, tool call, result and stopping condition can be inspected. Gemini chooses between web search, page fetch and snapshot submission. Tavily provides search results and a page extraction fallback. The model can choose its own research order.

The report validator checks that a cited evidence excerpt appears in the text returned for that URL. This establishes the presence of the excerpt. The relationship between the excerpt and the claim still deserves human review. Missing sections are displayed as gaps.

## Limits and accounting

The loop limits tool steps and model requests. Before each model call it estimates an input bound from UTF-8 text size and reserves the remaining output budget. Actual token counts come from provider usage metadata. The estimate can differ from provider accounting, and retries or search credits may add costs. Rates are configurable.

## Data and delivery

PostgreSQL stores runs, steps and snapshots. FastAPI background tasks keep the initial implementation simple. A process restart marks unfinished runs failed. Long-running production workloads would benefit from a durable worker queue.

Server-sent events deliver steps in one direction to the browser. Static HTML, CSS and JavaScript keep the frontend build small. The Vercel build generates the backend URL configuration from an environment variable.

## Changes over time

Runs with the same normalized company input are compared using text similarity. Changed wording can produce a change entry. A claim absent from a later run may reflect incomplete research. The interface labels it as not found this run.

The optional monthly GitHub Actions workflow re-runs recent completed companies. Its scope is limited to the first ten distinct companies in the latest 50 runs.

## Trade-offs

The application uses a single workspace access code and is intended for a small team demonstration. It does not provide individual accounts. Public page text is treated as untrusted data. The model may still misinterpret it. Review source excerpts before using a report in a pitch.

## Section coverage

The agent reserves a bounded research pass for offer, pricing, audience and recent news. It ranks company-matching results and follows relevant homepage navigation when available. Section checks reject misplaced claims. A verbatim excerpt can fill an otherwise empty section. These checks are heuristic and source review remains important. News requires a date or a month wholly inside the last 12 months.

## Pricing evidence

Pricing searches prioritize results containing monetary amounts. If an ordering page requires a store selection and exposes no price, the agent can read a price guide within the same step budget. Extracted table rows retain their product names and amounts. Third-party estimates are labeled and linked to their source. Prices may vary by location, size, ordering channel and date. The agent cannot infer a store-specific price without the source exposing one. A page read may also use a Tavily extraction request for a page that needs a selection or has little readable content. Search and extraction credits are separate from the displayed model-cost estimate.

Product listings retain the product name with its price. Promotions and shipping thresholds are excluded from product-price claims. Audience research uses explicit customer descriptions where available. Gemini may also infer a likely audience from products and use cases, with the inference labeled in the snapshot and linked to its evidence. News searches can provide publication dates through Tavily metadata, which is identified in the evidence excerpt.

## Official social channels and comparison

The agent identifies public social profiles linked from pages on the company domain. When steps remain, it searches for a public post from one linked account and reads the page before displaying its title and source. Social platforms may restrict access or omit posts from search results. A profile link alone does not establish posting activity or audience size. The comparison aligns categories and charts sourced price examples by currency symbol. Examples may differ in product, size, location and date, so the chart does not imply equivalent products or currency conversion. Social research is included in new snapshots when available. Change detection currently covers the four main sections.
