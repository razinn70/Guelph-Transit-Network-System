# Agent Protocol: Claude Code builds, Codex reviews

## Why two agents
A second model catches mistakes the first one is blind to. The builder never grades its own work.

## Roles
| Agent | Does | Never does |
|---|---|---|
| Claude Code | Plans, edits code, runs commands, calls Codex | Skips a Codex review on a gated step |
| Codex | Reviews plans and diffs, runs tests read only | Edits files |
| Rajin | Approves plans, settles disagreements, reviews checkpoints | |

Only one agent ever edits files. That is what keeps them from overwriting each other.

## The loop (every task that changes code or data)

1. **Plan.** Claude Code writes a plan entry in `logs/agent_channel.md` (template below):
   goal, PRD ids, files it will touch, commands it will run, how it will test.
2. **Plan review.** Claude Code calls Codex:
   ```
   codex exec --sandbox read-only "Follow AGENTS.md. Review the newest PLAN entry in logs/agent_channel.md against PRD.md. Reply in the AGENTS.md review format."
   ```
   It pastes Codex's reply into the channel under the plan.
3. **Revise.** Blocking issues get fixed in the plan. If Claude Code disagrees with a
   blocker, it writes why, and **asks Rajin**. It does not overrule Codex silently.
4. **Rajin approves** the plan (one word in chat is enough: "approved").
5. **Execute.** Claude Code makes the change and runs `tests/test_pipeline.py`.
6. **Diff review.** Claude Code calls Codex:
   ```
   codex exec --sandbox read-only "Follow AGENTS.md. Run git diff and python tests/test_pipeline.py. Review the change against the newest PLAN in logs/agent_channel.md. Reply in the AGENTS.md review format."
   ```
7. **Close.** Fix blockers, rerun step 6 if anything changed. Then the normal end of session
   protocol in `PRD.md` 10.3 (STATE.md, sessions log, DECISIONS.md, commit).

**Limit:** at most 2 review rounds per step. If Codex still blocks after round 2, stop and ask Rajin.

**What counts as blocking (D13):** A BLOCKING finding must be likely in normal running, or cause
damage that cannot be repaired from the logged data. Rare compound failures whose damage is
repairable offline are SUGGESTIONS.

## When the loop can be skipped
Typos, comments, and edits to `logs/` or `STATE.md`. Everything else goes through it.

## Channel entry template (`logs/agent_channel.md`)
```
## PLAN P<n> | YYYY-MM-DD | Claude Code | PRD ids
Goal:
Files to touch:
Commands:
Test:

### REVIEW P<n>.1 | Codex
(paste Codex reply verbatim)

### RESPONSE P<n>.1 | Claude Code
(what changed, or why not)

### DECISION P<n> | Rajin
approved / changes / rejected
```
