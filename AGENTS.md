# agentRCA

This repository packages agentRCA, a root-cause investigator for agent systems. The skills live in `plugins/agent-rca/skills/`, one folder per skill with a `SKILL.md`.

To use it in Codex:

```
codex plugin marketplace add seanbenhur/agent-rca
codex plugin add agent-rca@agent-rca
```

Then invoke the coordinator with `$rca-investigate`, or describe the incident and Codex will pick it up from the skill descriptions.

Before the first investigation, create `.agent-rca/config.md` in the project you investigate from, using `config.example.md` as the template. It holds where your database and pod logs live. A section set to `none` means the investigation runs without that source and lists it among the questions it could not answer.

Skills: `rca-investigate` (coordinator), `rca-langfuse-traces`, `rca-langsmith-traces`, `rca-braintrust-traces`, `rca-db-logs`, `rca-pod-logs`, `rca-failure-clusters`, `rca-mmr-sampler`, `rca-report`.
