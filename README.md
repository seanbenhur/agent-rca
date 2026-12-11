# agentRCA

A root-cause investigator for agent systems, packaged as one plugin that installs in Claude Code, Cursor and Codex. It reads traces, database logs and pod logs, groups the failing cohort into failure modes, and writes a draft RCA an engineer can review, with a locator behind every claim.

## What the vendors ship, and what it costs

The tracing platforms have started selling root-cause analysis as a metered feature, on their own plans, inside their own product.

| | Root-cause capability | Plan it needs | Cost per investigation |
| --- | --- | --- | --- |
| **LangSmith** | Engine scans your agent on a schedule, diagnoses the cause, and proposes a fix as a pull request. Insights sorts traces into categories and tracks failure modes over time. | Plus or Enterprise. Plus is $39/seat/month. | Engine is metered in LSUs at $1 each, and one Engine run takes roughly 7 to 45 LSU, so about $7 to $45 a run. |
| **Langfuse** | Halo answers questions about a project on request, including "fetch failed observations from the last 7 days and cluster the main errors". | Every plan, Hobby included. | No separate price. Halo usage on the free Hobby plan is capped low. |
| **Braintrust** | Patterns uses Loop to find recurring problems; discovery runs once, then Loop checks new traces on a fixed schedule. Each finding carries trace evidence and a suggested fix. | Free Starter. | One credit is $1 and the vendor's own estimate for finding a failure's cause, fixing it and opening a pull request is 0.35 to 7 credits. Starter includes 10 credits a month and 14-day retention. |
| **HolmesGPT** | Open source agent that investigates alerts across Kubernetes, Prometheus, Grafana and Datadog, and can open a pull request with a fix. | Free, Apache 2.0. | Your own model spend. |

Sources: LangSmith [Engine](https://docs.langchain.com/langsmith/engine), [Insights](https://docs.langchain.com/langsmith/insights), [pricing](https://www.langchain.com/pricing). Langfuse [Halo](https://langfuse.com/docs/api-and-data-platform/features/halo), [pricing](https://langfuse.com/pricing). Braintrust [Patterns](https://docs.braintrust.dev/patterns-quickstart), [credits](https://docs.braintrust.dev/admin/billing/braintrust-credits), [pricing](https://www.braintrust.dev/pricing). [HolmesGPT](https://github.com/robusta-dev/holmesgpt).

## What this does about it

- **One investigation across all three backends.** Langfuse, LangSmith or Braintrust, whichever holds the incident, from the editor or CLI you already use, on the plan you already have. No second product and no second bill.
- **Failure modes before the story.** The failing cohort is grouped into modes by signature, each named by the features that define it, counted, given an exemplar trace and a verdict, and that table opens the report. Deterministic, no embeddings.
- **The sources the platforms do not read.** Database logs and pod logs are correlated with the traces on one clock, so the cause can be a migration or an OOMKill rather than a prompt.
- **A draft an engineer argues with.** Verdict, impact, timeline, causal chain, ruled-out causes, the questions that stayed open, and an evidence index where every locator reopens the thing it cites.
- **No metering of its own.** It runs on the model and the tracing plan you already pay for.

## Install

One repository, one copy of the skills, three entry points.

**Claude Code**

```
/plugin marketplace add seanbenhur/agent-rca
/plugin install agent-rca@agent-rca
```

**Cursor**

Customize → Plugins → add a marketplace, paste `https://github.com/seanbenhur/agent-rca`, then install **agent-rca**.

**Codex**

```
codex plugin marketplace add seanbenhur/agent-rca
codex plugin add agent-rca@agent-rca
```

Claude Code loads the plugin from `.claude-plugin/marketplace.json`, Cursor from `.cursor-plugin/marketplace.json`, Codex from `.agents/plugins/marketplace.json`. All three point at `plugins/agent-rca`, so the nine skill files exist once in the repository.

## Configure

Copy `config.example.md` to `.agent-rca/config.md` in the project you investigate from, and fill in where your logs live:

```
mkdir -p .agent-rca && cp config.example.md .agent-rca/config.md
```

The database section takes the engine and version, where the logs live, how to read them, a read-only identity, retention, time semantics, and whether anything carries a trace id into the database. The pod section takes the orchestrator, cluster and namespace, workloads, log backend, how to read it, and retention. Set a section to `none` if you do not have that source; the investigation runs on what you have and lists the rest among the questions it could not answer.

Then set the key for the trace backend you use:

```
export LANGFUSE_SECRET_KEY=sk-lf-...
export LANGFUSE_HOST=https://cloud.langfuse.com

export LANGSMITH_API_KEY=ls_...

export BRAINTRUST_API_KEY=...
```

## Use

Describe the incident, or invoke the coordinator directly: `/agent-rca:rca-investigate` in Claude Code, `/rca-investigate` in Cursor, `$rca-investigate` in Codex.

> Our support agent started failing at 13:40 UTC. About 12% of runs end with a crm_lookup 502 and the user gets the fallback message, against 0.3% in the hour before. Langfuse project support-agent, production. Find out why.

It asks only for what the incident needs and nothing else can tell it, then works through the sources you have.

## The report

A draft file with a verdict and a confidence level, impact with the number and its baseline, a failure-mode table naming each mode in the window with its count, exemplar trace and verdict, a UTC timeline marking the first divergence from a healthy baseline, a causal chain, the causes that were ruled out and why, the questions that could not be answered and what would answer them, options with their risk, how to confirm a fix worked, and an evidence index.

Every claim in the causal chain carries an evidence tag that points into the index. Inferences are marked as inferences. The output is a draft: nothing is filed, posted or changed.

## Read-only

The plugin never writes to Langfuse, LangSmith, Braintrust, your database or your cluster. No prompt edits, no scores, no DDL, no `exec`, no restarts, no tickets, no messages, no pull requests. Where a backend exposes write tools, the skills stay on the read tools.

## Skills

| Skill | What it does |
| --- | --- |
| `rca-investigate` | Runs the investigation end to end and decides which sources to pull. |
| `rca-langfuse-traces` | Reads Langfuse: observations grouped by trace, scores, prompt versions. |
| `rca-langsmith-traces` | Reads LangSmith: run trees, filters, feedback, retention windows. |
| `rca-braintrust-traces` | Reads Braintrust: SQL over log tables, span trees, scores. |
| `rca-db-logs` | Reads database logs for errors, waits, saturation and schema change. |
| `rca-pod-logs` | Reads runtime logs for restarts, probe failures and dependency errors. |
| `rca-failure-clusters` | Groups the failing traces into failure modes, names and counts each, and picks one exemplar per mode. |
| `rca-mmr-sampler` | Picks a diverse set of traces to read instead of near-duplicates, seeded by one exemplar per failure mode. |
| `rca-report` | Writes the draft RCA with an evidence index and the unknown list. |

## Repository layout

```
.claude-plugin/marketplace.json    Claude Code marketplace
.cursor-plugin/marketplace.json    Cursor marketplace
.agents/plugins/marketplace.json   Codex marketplace
plugins/agent-rca/
  plugin.json                      Agent Plugins manifest, read by Cursor and Codex
  .claude-plugin/plugin.json       Claude Code plugin manifest
  skills/                          the nine skills
config.example.md                  template for .agent-rca/config.md
```

## Licence

No licence file yet. Add one before you rely on this outside your own machine.
