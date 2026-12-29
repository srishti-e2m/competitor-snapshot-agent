# Decisions
- **Gemini 3.1 Flash-Lite.** Has a free tier. Free-tier prompts may be used by Google to improve products, so only public web data is sent. Rate limits are retried with backoff. Shown cost is a paid-rate estimate.
- **Own agent loop, no framework.** Every step, limit and token is visible and explainable.
- **Citations enforced in code.** A claim survives only if its evidence quote is in the text fetched from its URL. This proves the quote exists, not that the model read it correctly, so spot-check.
- **Limits.** Steps, tokens and cost are capped. Research stops at 70% of budget to leave room for the write-up. One call can overshoot slightly. A daily run cap protects the public URL.
- **Untrusted pages.** Scripts and hidden elements are stripped, text is wrapped and labelled as data, tools are read-only, private IPs are blocked, the UI never renders HTML. Prompt injection is reduced, not eliminated. DNS rebinding is a known gap.
- **SSE** rather than WebSockets: the log only flows one way.
- **FastAPI BackgroundTasks** rather than a queue: simpler, but a restart fails in-progress runs.
- **Change detection** uses fuzzy text matching and number comparison. Rewording can show false changes, and "not found" does not mean removed.
- **Plain HTML frontend:** two screens need no build step.

## Agent concepts used
Following Anthropic's "Building effective agents" (simplicity, transparency, clear tool design):
- Augmented LLM with tools, in a loop the model directs; no framework.
- Ground truth from tool results at every step; claims are checked against it in code.
- Stopping conditions: steps, tokens, cost.
- Transparency: every tool call is logged and streamed.
- Tool interface: described tools with structured inputs.
- One feedback round: rejected citations are returned to the model to fix (a code-based check, not a second model).
- Guardrails: untrusted-content wrapping, read-only tools, address blocking.
- Evaluation: unit tests with a fake model, plus live evals in `evals/`.
Not used, on purpose: multi-agent setups, vector databases and long-term memory. This task does not need them.
