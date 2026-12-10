# agentRCA, as skills

A root-cause investigator for an agent system, written as skills only. No Python, no plugin runtime, no package to install. Every folder is a `SKILL.md` plus optional `references/` that an agent loads when it needs the detail.

## Install

Copy the folders inside `skills/` into the skills directory your agent already loads (Claude Code `~/.claude/skills/`, or your own `agent/skills/`). Nothing else to set up. The coordinator's `description` in its frontmatter is what makes an agent reach for it, so keep that line intact if you edit anything.

## The set

| Skill | Role |
| --- | --- |
| `rca-investigate` | Runs the investigation. Frames hypotheses, picks which specialist to call, enforces the evidence contract, decides when to stop. |
| `rca-langfuse-traces` | Pulls traces, scores and prompt versions out of Langfuse and turns them into evidence. |
| `rca-langsmith-traces` | Same job against LangSmith: runs, trace trees, feedback, retention tiers. |
| `rca-braintrust-traces` | Same job against Braintrust, where the read surface is SQL over log tables rather than a resource tree. |
| `rca-db-logs` | Database-side evidence: query errors, deadlocks, pool saturation, migrations. Source is a placeholder until you say where it lives. |
| `rca-pod-logs` | Runtime evidence: restarts, OOMKills, probe failures, deploy and config drift. Source is a placeholder until you say where it lives. |
| `rca-mmr-sampler` | Picks a diverse set of traces with maximal marginal relevance instead of k near-duplicates. |
| `rca-report` | Writes the draft RCA: a claim per line, a locator per claim, and an explicit list of what could not be determined. |

## How they fit together

The coordinator owns the incident. It writes the incident brief, states its hypotheses before it looks at data, then hands each specialist a brief with the time window and correlation keys. Specialists return evidence records in one fixed shape (`rca-investigate/references/evidence-record.md`) so the coordinator can line them up on one clock. If the failure spans more traces than one person can read, the sampler chooses which ones. The report writer only sees evidence records and never invents a locator.

A specialist never reports a cause. It reports observations with locators. Only the report writer assigns confidence, and only the coordinator decides the verdict.

## What is not built

- **DB and pod log sources.** Unknown as of 2026-12-10. Both specialists open with a placeholder block that must be filled before they run a single query. `references/source-adapter.md` in each lists what has to be answered.
- **LangSmith and Braintrust specialists** were added after the first push, so all three tracing backends now exist. The coordinator did not change to accommodate them; that was the test of the shape.
- **Any write action.** No skill files, comments on traces, or messages to an incident channel. The output is a draft file for an engineer.

## Verified vs not

Access details for all three tracing backends were read from each vendor's own docs on 2026-12-10 and recorded with source URLs in each specialist's `references/` file: `langfuse-access.md`, `langsmith-access.md`, `braintrust-access.md`. None of it was executed against a live project, so each skill opens with a proof-of-access step that settles what the docs left open. The Loki query endpoints named in `rca-pod-logs` were read from Grafana's docs the same day. Everything about your DB and your cluster is unknown and marked as such.
