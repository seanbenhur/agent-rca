# agentRCA

A root-cause investigator for agent systems, packaged as one plugin that installs in Claude Code, Cursor and Codex. It reads traces, database logs and pod logs, picks a diverse sample when a failure spans many traces, and writes a draft RCA an engineer can review, with a locator behind every claim.

The output is a draft. Nothing is filed, posted or changed.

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

The entry point in each tool: Claude Code loads the plugin from `.claude-plugin/marketplace.json`, Cursor from `.cursor-plugin/marketplace.json`, Codex from `.agents/plugins/marketplace.json`. All three point at `plugins/agent-rca`, which holds the skills, so the eight skill files exist once in the repository.

## Configure

Copy `config.example.md` to `.agent-rca/config.md` in the project you investigate from, and fill in where your logs live:

```
mkdir -p .agent-rca && cp config.example.md .agent-rca/config.md
```

The database section takes the engine and version, where the logs live, how to read them, a read-only identity, retention, time semantics, and whether anything carries a trace id into the database. The pod section takes the orchestrator, cluster and namespace, workloads, log backend, how to read it, and retention.

Set a section to `none` if you do not have that source. The investigation runs on the sources you have and lists the rest among the questions it could not answer.

Then set the key for the trace backend you use:

```
export LANGFUSE_SECRET_KEY=sk-lf-...
export LANGFUSE_HOST=https://cloud.langfuse.com

export LANGSMITH_API_KEY=ls_...

export BRAINTRUST_API_KEY=...
```

Only the backend you actually use needs a key.

## Use

Describe the incident, or invoke the coordinator directly: `/agent-rca:rca-investigate` in Claude Code, `/rca-investigate` in Cursor, `$rca-investigate` in Codex.

Give it a symptom with a number, the window, the environment and the project:

> Our support agent started failing at 13:40 UTC. About 12% of runs end with a crm_lookup 502 and the user gets the fallback message, against 0.3% in the hour before. Langfuse project support-agent, production. Find out why.

It asks only for what the incident needs and nothing else can tell it, then works through the sources you have.

## What it reads

- **Traces** in Langfuse, LangSmith or Braintrust: failing runs, error spans, tool calls, prompt versions, model and parameters, latency, tokens, cost, feedback.
- **Database logs**: query errors, deadlocks, lock waits, connection-pool saturation, slow statements, migrations.
- **Pod and runtime logs**: restarts, OOMKills, probe failures, evictions, deploy and config drift, dependency timeouts.
- **Failure-mode clusters**: the failing cohort grouped by signature into modes, each named by the features that define it, counted, given one exemplar trace and a verdict. Deterministic complete-linkage clustering with a stated threshold, no embeddings and no libraries.
- **A trace sample chosen by maximal marginal relevance** inside those modes, with one exemplar per mode guaranteed, so a large cohort is read as different failure modes rather than the same one ten times.

## The report

A draft file with a verdict and a confidence level, impact with the number and its baseline, a failure-mode table naming each mode in the window with its count, exemplar trace and verdict, a UTC timeline marking the first divergence from a healthy baseline, a causal chain, the causes that were ruled out and why, the questions that could not be answered and what would answer them, options with their risk, how to confirm a fix worked, and an evidence index with every locator in one place.

Every claim in the causal chain carries an evidence tag that points into the index, and every locator reopens the thing it cites. Inferences are marked as inferences.

## Read-only

The plugin never writes to Langfuse, LangSmith, Braintrust, your database or your cluster. No prompt edits, no scores, no DDL, no `exec`, no restarts, no tickets, no messages. Where a backend exposes write tools, the skills stay on the read tools.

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
  skills/                          the eight skills
config.example.md                  template for .agent-rca/config.md
```

## Licence

No licence file yet. Add one before you rely on this outside your own machine.
