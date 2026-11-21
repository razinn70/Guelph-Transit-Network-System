# Your Step by Step Checklist (Rajin's part, not Claude's)

Stages 01 to 08 are the project's structure. This checklist is what YOU do, in order, to take it from a zip file to a working project with a faculty advisor. Tick each box only when its "Done when" is true.

## What I'm confident in, and what is still unproven

- **Proven:** the code runs correctly on a small sample feed. All 4 tests pass.
- **Not yet proven:** it has never touched Guelph's real data, because Guelph's servers were blocked where I built it. Expect one or two small fixes on the first real run. That is normal, not a sign something is broken.
- **Least certain:** the live vehicle and trip update URLs. Only the alerts URL is confirmed. Phase 2 tests them.

When anything fails, copy the **whole** terminal output and paste it to Claude. Don't paste only the last line.

---

## Phase 0. Set up on your laptop (today, 30 minutes)

- [ ] Unzip `guelph-transit.zip` somewhere simple, like `C:\Projects\guelph-transit`. Make sure you don't end up with a folder inside a folder.
- [ ] Open that folder in VS Code, then open a terminal (press Ctrl and the backtick key).
- [ ] Create a virtual environment: `py -m venv .venv`
- [ ] Activate it: `.venv\Scripts\Activate.ps1` (if PowerShell refuses, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again)
- [ ] Install packages: `pip install -r requirements.txt`
- [ ] Build the test feed: `python tests\make_fixture.py`
- [ ] Run the tests: `python tests\test_pipeline.py`

**Done when:** you see 4 lines that start with PASS. Your prompt should start with `(.venv)` every time you work on this project.

## Phase 1. Put it on GitHub (15 minutes)

- [ ] On GitHub, create a **private** repo called `guelph-transit` (no README, since you already have one).
- [ ] In the terminal: `git init`, `git add .`, `git commit -m "ICM workspace scaffold"`
- [ ] Connect and push: `git remote add origin https://github.com/razinn70/guelph-transit.git`, then `git branch -M main`, then `git push -u origin main`

**Done when:** the repo page shows your files and a Private badge. The `.gitignore` keeps downloaded data out of GitHub.

## Phase 2. Get the real data (Stage 01 checkpoint, 20 minutes)

- [ ] Run `python stages\01_acquire\scripts\fetch_gtfs.py`
  - If the download fails, open https://gismaps.guelph.ca/Pages/GTFS/google_transit.zip in your browser, save the file, then run the script with `--from-file "C:\path\to\google_transit.zip"`.
- [ ] Read what it prints and check:
  - [ ] The service period includes today's date. If it shows "WARNING: this feed has already expired", tell Claude.
  - [ ] About 30 routes and several hundred stops.
  - [ ] No "no shapes.txt" warning.
- [ ] Run `python stages\01_acquire\scripts\snapshot_realtime.py`
- [ ] Check that all 3 lines say OK with a number of entities above 0. Run it during the daytime, when buses are actually running.
  - If any line says FAIL, look up the current URL on the Transitland feed `f-guelph~rt` or the Mobility Database. Update it in `_config\data_sources.md`, `snapshot_realtime.py` and `log_vehicles.py`. Or paste the error to Claude.

**Done when:** you have `stages\01_acquire\output\gtfs_latest.zip`, `feed_manifest.json`, and 3 OK feeds. Commit: `git commit -am "Stage 01 checked"`

## Phase 3. Start the live bus logger (Stage 04, do this ASAP)

This is the most time sensitive step. The analysis needs at least 4 weeks of data, and every day you wait is a day lost.

- [ ] Do a quick test first: `python stages\04_realtime\scripts\log_vehicles.py --iterations 3`. You should see 3 lines showing a vehicle count, and a new CSV in `stages\04_realtime\output\logs\`.
- [ ] Choose where it runs for weeks. It needs a computer that stays awake and online about 18 hours a day:
  - **Option A, your laptop:** in Windows Settings, go to Power, and set sleep when plugged in to Never. Then run the logger in a terminal you leave open.
  - **Option B, the SoCS Linux server (better):** first check SoCS's rules on long running processes, or ask the help desk. If it's allowed, copy the project over with scp, then run `nohup python3 stages/04_realtime/scripts/log_vehicles.py > logger.out 2>&1 &`
- [ ] Start the trip update logger as a second process next to it (FR04.4): `python stages\04_realtime\scripts\log_trip_updates.py` (on SoCS: `nohup python3 stages/04_realtime/scripts/log_trip_updates.py > trip_logger.out 2>&1 &`).
- [ ] Check it once a day: the day's CSV should keep growing.
- [ ] Write down the date logging started, and any gaps (laptop closed, Wi-Fi down) in `stages\04_realtime\references\logging_notes.md`.

**Important to know:** service over the December holidays is reduced, and the January term brings a new schedule. Keep holiday dates separate from normal weeks. Logged positions only match the GTFS feed for the same service period.

**Done when:** the logger has run for 2 days straight with no gaps.

## Phase 4. Check the route numbers (Stage 02 checkpoint, 30 minutes)

- [ ] Run `python stages\02_process\scripts\build_route_metrics.py`
- [ ] Open `stages\02_process\output\route_metrics.csv` in Excel and check:
  - [ ] Route 99 (Mainline) is near the top for annual km.
  - [ ] `avg_speed_kmh` must be between 10 and 40 km/h for every route (pass or fail, FR02.4), unless you explain the outlier in `checkpoint_notes.md`. 15 to 30 km/h is the typical range; routes outside it are flagged for your review, not failures.
  - [ ] `trips_using_stop_fallback` is 0 or close to it.
  - [ ] Look at `invalid_duration_trips`. Those trips have fewer than 2 stop times or zero duration, so they count toward km but not toward hours or speed.
  - [ ] Do the numbers make sense for routes you actually ride?
- [ ] Write 3 to 5 lines about what you noticed in `stages\02_process\references\checkpoint_notes.md`.

**Done when:** every check passes, or you've sent Claude the ones that didn't. Commit.

## Phase 5. Add geography (Stage 03 checkpoint, 30 minutes)

- [ ] On https://explore.guelph.ca, find the Ward boundaries dataset and download it as **GeoJSON**.
- [ ] Save it as `stages\03_spatial\references\wards.geojson`
- [ ] Run `python stages\03_spatial\scripts\route_coverage.py --wards stages\03_spatial\references\wards.geojson`
- [ ] In `route_coverage.csv`, look at `unique_share`. Routes with low values overlap heavily with other routes. Note the 3 lowest.

**Done when:** the file exists and every route has a value. Commit.

## Phase 6. Email Dr. Antonie (this week)

- [ ] Open the **Guelph Transit Project Brief** doc and read it as if you were her. Export it as a PDF named `Guelph_Transit_Project_Brief.pdf`.
- [ ] In the email (`stages\08_outreach\output\professor_email.md`), replace [option 1] and [option 2] with two real times. Check her office hours on CourseLink.
- [ ] Send it from your **@uoguelph.ca** account on a Monday or Tuesday morning, with the PDF attached.
- [ ] Send it before the exam period starts. Professors are much harder to reach once exams begin.
- [ ] If she hasn't replied in 7 to 10 days, send the follow up from `follow_up.md` as a reply in the same thread.

## Phase 7. Prepare for and run the meeting

- [ ] Bring three things: your route_metrics table (Phase 4), the 3 lowest unique_share routes (Phase 5), and how many days of live data you have so far.
- [ ] Open with the 3 questions from the brief. Let her talk, and take notes.
- [ ] Before you leave, ask: "Would you be open to checking in again once I have results?" A small next step keeps the door open.
- [ ] The same day, write her advice into the "Rules for can be improved" section of `stages\05_optimize\CONTEXT.md`. **Lock those rules before you run any analysis.**
- [ ] Send a 3 line thank you email that names one specific thing you'll do based on her advice.

## Phase 8. Ask the City for ridership data

- [ ] Ask Claude to draft a short request to opengov@guelph.ca for boardings by route and stop. Mention that it's for a University of Guelph project, and that a professor is advising if Dr. Antonie says yes.

## Phase 9. Build the rest, one stage at a time

- [ ] For each remaining stage (finishing 03, then 04's reliability script, then 05, 06 and 07), start a fresh Claude session with this prompt:
  `Read CLAUDE.md, CONTEXT.md, then stages/0X_name/CONTEXT.md. Do only stage X. Stop at its checkpoint.`
- [ ] Review the checkpoint yourself, commit, then move on to the next stage.

---

## Rules to follow the whole way through

1. **Never edit anything in `output\raw\`.** If data looks wrong, fix it in code, not by hand.
2. **Stop at every checkpoint.** Skipping a review is how a bad number reaches your professor or the City.
3. **Commit after every stage that passes.** It's your undo button.
4. **Credit YYC Bus Audit to Blessing Udor every time you mention Calgary.** It isn't your work, and it doesn't go on your resume. The Guelph project is yours.
5. **Call results "estimates", and say "revenue km".** Deadhead isn't in GTFS.
6. **Write the rules down before you see the results.** Changing thresholds until the answer looks good is the fastest way to lose a professor's trust.
7. **Understand every line before you show it to anyone.** If you can't explain a method in the meeting, ask Claude to walk you through it first.
