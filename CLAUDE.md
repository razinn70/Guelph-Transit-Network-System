# Guelph Transit Network Analysis (Layer 0)

You are inside an ICM workspace (Interpretable Context Methodology). Folder structure is the
architecture.

## Read order at the start of every session (do not skip)
1. `CLAUDE.md` (this file): how to work
2. `STATE.md`: where we are and the **Next action**
3. `PRD.md`: what must be delivered and the acceptance tests
4. `CONTEXT.md`: which stage handles the task
5. The stage's own `CONTEXT.md`: its contract

Before doing any work, reply with 3 lines: where we are, what you will do, what blocks it.
Do only the Next action in `STATE.md` unless Rajin says otherwise.

## End of every session (do not skip)
Follow `PRD.md` section 10.3: tests pass, update `STATE.md`, append to `logs/sessions.md`,
log decisions in `DECISIONS.md`, commit. Never mark a checkpoint as reviewed; only Rajin does.

## Working with Codex (reviewer)
Codex is a second agent that reviews your plans and diffs. Follow `_config/agent_protocol.md`:
plan in `logs/agent_channel.md`, get a Codex review with `codex exec --sandbox read-only`,
Rajin approves, execute, get a diff review, then close. You are the only agent that edits files.
Never overrule a Codex blocker silently; ask Rajin.

## Server rules (jinn-vps, D14)
The long loggers run on the server `jinn-vps` (ssh host alias; services `gt-vehicles`,
`gt-trip_updates`). Commands are in `stages/04_realtime/CONTEXT.md`.
* Read only commands are fine without asking: `systemctl is-active` or `status`, `journalctl`,
  `ls`, `df`, `free`, `cat`, `tail`, and downloading logs with `scp`.
* Ask Rajin before any install, restart, redeploy, delete or config change on the server.
* Never re-enable password login (SSH stays key only).
* Never change ssh, ufw or fail2ban without asking Rajin.
* Security setup (D15, read from the server 2026-11-21): SSH on port 22, key login only
  (`PasswordAuthentication no`, `KbdInteractiveAuthentication no`, root by key only,
  `MaxAuthTries 3`, in `/etc/ssh/sshd_config.d/00-hardening.conf`). ufw active: deny incoming,
  allow outgoing, only 22/tcp open. fail2ban active with the `sshd` jail (`jail.local`):
  5 failures in 10 minutes gives a 1 hour ban.
* Second user `r` (D15 note 2): key login only (password locked), passwordless sudo in
  `/etc/sudoers.d/90-r`. Never change sudoers without asking Rajin.
* Never write the server address or login details into committed files; use `jinn-vps`.

## What this project is

A map and analysis of Guelph Transit, built on open data, that answers one question:
**which routes could deliver the same coverage with fewer bus kilometres, and what would that save?**

It is inspired by YYC Bus Audit, Blessing Udor's independent analysis of Calgary Transit
(featured by the City of Calgary). That project is not Rajin's; this Guelph version is his own
work. It aims to be more rigorous: every estimate carries its assumptions and an uncertainty
range, so it can stand up to academic review.

## Folder map

```
guelph-transit/
  CLAUDE.md            Layer 0  how to work (this file)
  STATE.md             where we are now, next action, owner
  PRD.md               scope, requirements (FR ids), acceptance tests, milestones
  DECISIONS.md         append only decision log
  YOUR_CHECKLIST.md    Rajin's own step by step tasks
  logs/sessions.md     append only session log
  logs/agent_channel.md  plans and Codex reviews (append only)
  AGENTS.md            Codex's instructions (reviewer role)
  CONTEXT.md           Layer 1  which stage handles which task
  setup/               one time answers that are baked into every stage
  _config/             Layer 3  conventions and data source registry
  shared/              Layer 3  Python helpers every stage imports (gtransit package)
  stages/
    01_acquire/        download GTFS, take realtime snapshots
    02_process/        route level metrics: trips, service hours, annual km
    03_spatial/        match routes to streets, wards, census areas
    04_realtime/       log live positions over time, measure on time performance
    05_optimize/       find routes that can be improved (OR-Tools)
    06_impact/         km saved to diesel, CO2 and dollars, with ranges
    07_map/            the interactive map
    08_outreach/       professor collaboration, city outreach, write ups
  tests/               fixture GTFS feed so the code runs without internet
```

Every stage folder has the same shape:
`CONTEXT.md` (the stage contract), `scripts/`, `references/`, `output/`.

## Rules that apply everywhere

1. **A stage reads only what its contract lists under Inputs.** Nothing else.
2. **A stage writes only to its own `output/` folder.** The next stage reads it from there.
3. **Human checkpoint after every stage.** Stop, summarize the output, wait for Rajin's review.
4. **Raw data is never edited.** `stages/01_acquire/output/raw/` is read only after download.
5. **Every number in a final result needs a source or a stated assumption.** Put both in
   `stages/06_impact/references/assumptions.md`.
6. **Distances in kilometres, projected CRS EPSG:26917** (NAD83 / UTM zone 17N) for any
   length or area math. Never measure distance in latitude and longitude degrees.
7. **Attribution:** "Contains information licensed under the Open Government Licence, City of Guelph."

## Naming

* Output files: `snake_case`, dated when they are snapshots: `vehicle_positions_20261115T1612.parquet`
* Route ids stay exactly as they appear in GTFS `route_id`. Never rename them.

## Status

See `STATE.md`. If files disagree, `PRD.md` section 11 says which one wins.

## Requirement ids
Refer to work by PRD ids (FR02.1, M3, Q1) in commits, logs and STATE.md, so every change
traces back to a requirement. Work that matches no requirement needs a `DECISIONS.md` entry first.
