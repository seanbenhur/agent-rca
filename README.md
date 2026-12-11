# agentRCA

A Claude Code plugin that investigates a production incident in an agent system and writes a draft root-cause analysis an engineer can review. It reads traces, database logs and pod logs, picks a diverse sample when the failure spans many traces, and cites a locator for every claim it makes.

The output is a draft. Nothing is filed, posted or changed.

## Install

```
/plugin marketplace add seanbenhur/agent-rca
/plugin install agent-rca@agent-rca
```

On install, Claude Code asks for two things: where your database logs live, and where your pod logs live. Answer both, or leave either as `none` to investigate on traces only. You can change them later in `/config`.

Then set the key for the trace backend you use:

```
export LANGFUSE_SECRET_KEY=sk-lf-...
export LANGFUSE_HOST=https://cloud.langfuse.com

export LANGSMITH_API_KEY=ls_...

export BRAINTRUST_API_KEY=...
```

Only the backend you actually use needs a key.

## Use

Describe the incident and let Claude pick the skill up, or run it yourself:

```
/agent-rca:rca-investigate
```

Give it a symptom with a number, the window, the environment and the project:

> Our support agent started failing at 13:40 UTC. About 12% of runs end with a crm_lookup 502 and the user gets the fallback message, against 0.3% in the hour before. Langfuse project support-agent, production. Find out why.

It will ask only for what the incident needs and nothing else can tell it, then work through the sources you have.

## What it reads

- **Traces** in Langfuse, LangSmith or Braintrust: failing runs, error spans, tool calls, prompt versions, model and parameters, latency, tokens, cost, feedback.
- **Database logs**: query errors, deadlocks, lock waits, connection-pool saturation, slow statements, migrations.
- **Pod and runtime logs**: restarts, OOMKills, probe failures, evictions, deploy and config drift, dependency timeouts.
- **A trace sample chosen by maximal marginal relevance**, so a large failing cohort is read as different failure modes rather than the same one ten times.

## The report

A draft file with a verdict and a confidence level, impact with the number and its baseline, a UTC timeline marking the first divergence from a healthy baseline, a causal chain, the causes that were ruled out and why, the questions that could not be answered and what would answer them, options with their risk, how to confirm a fix worked, and an evidence index with every locator in one place.

Every claim in the causal chain carries an evidence tag that points into the index, and every locator reopens the thing it cites. Inferences are marked as inferences.

## Read-only

The plugin never writes to Langfuse, LangSmith, Braintrust, your database or your cluster. No prompt edits, no scores, no DDL, no `exec`, no restarts, no tickets, no messages. Where a backend exposes write tools, the skills stay on the read tools.

## Skills

| Skill | Command | What it does |
| --- | --- | --- |
| `rca-investigate` | `/agent-rca:rca-investigate` | Runs the investigation end to end and decides which sources to pull. |
| `rca-langfuse-traces` | `/agent-rca:rca-langfuse-traces` | Reads Langfuse: observations grouped by trace, scores, prompt versions. |
| `rca-langsmith-traces` | `/agent-rca:rca-langsmith-traces` | Reads LangSmith: run trees, filters, feedback, retention windows. |
| `rca-braintrust-traces` | `/agent-rca:rca-braintrust-traces` | Reads Braintrust: SQL over log tables, span trees, scores. |
| `rca-db-logs` | `/agent-rca:rca-db-logs` | Reads database logs for errors, waits, saturation and schema change. |
| `rca-pod-logs` | `/agent-rca:rca-pod-logs` | Reads runtime logs for restarts, probe failures and dependency errors. |
| `rca-mmr-sampler` | `/agent-rca:rca-mmr-sampler` | Picks a diverse set of traces to read instead of near-duplicates. |
| `rca-report` | `/agent-rca:rca-report` | Writes the draft RCA with an evidence index and the unknown list. |

## Configuration

| Setting | What it holds | Default |
| --- | --- | --- |
| `db_logs_source` | Engine and version, where the logs live, how to read them, read-only credentials, retention. | `none` |
| `pod_logs_source` | Cluster, namespace, workload names, log backend, how to read it, retention. | `none` |

Both are asked for when you enable the plugin and editable in `/config`. With either set to `none`, the investigation runs on the sources that are configured and lists the missing one among the questions it could not answer.

## Licence

No licence file yet. Add one before you rely on this outside your own machine.
