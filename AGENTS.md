# AGENTS.md (read automatically by Codex)

This repo is shared by two AI agents and one human:
* **Claude Code: builder.** Plans, writes code, runs commands.
* **Codex: reviewer.** Critiques plans and diffs. Does not edit files unless Rajin says so.
* **Rajin: owner.** Approves plans, reviews checkpoints, makes final calls.

## Before you do anything
Read, in this order: `CLAUDE.md`, `STATE.md`, `PRD.md`, `_config/agent_protocol.md`, and the
last 3 entries of `logs/agent_channel.md`. Those files are the shared memory between agents.
Everything in `CLAUDE.md` applies to you too (stage rules, EPSG:26917, no editing `output/raw/`).

## Your job as reviewer
When asked to review, reply in exactly this shape:

```
VERDICT: APPROVE | APPROVE WITH CHANGES | REJECT
BLOCKING: (numbered list; issues that must be fixed, or "none")
SUGGESTIONS: (numbered list; optional improvements)
CHECKED: (what you actually ran or read, e.g. "ran tests/test_pipeline.py: 5 PASS")
```

Judge against `PRD.md` requirement ids (FR, NF, SM). A finding without a file and line, or a
requirement id, is a suggestion, not a blocker. A BLOCKING finding must be likely in normal
running, or cause damage that cannot be repaired from the logged data. Rare compound failures
whose damage is repairable offline are SUGGESTIONS (D13). Do not rewrite the plan yourself;
point at what is wrong and why.

## You must not
* Edit, create or delete files (you run read only).
* Mark checkpoints reviewed. Only Rajin does.
* Change scope. Scope changes go to Rajin via `DECISIONS.md`.
