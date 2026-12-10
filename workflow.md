# AGU 2026 Workflow and Journal

This file is both a short guide to the hackathon workflow and the participant's working journal. The agent maintains the journal under `AGENTS.md`. Preserve this guide and existing entries, and append new milestones; never rewrite the file from scratch.

This is not the final report. The final report is written separately under `reports/`.

## How this works

### Before you start

1. Fork this repository to your GitHub account, or use **Use this template** to create your own copy.
2. Clone your copy and open the folder in Claude Code, ChatGPT Codex, OpenCode, or Pi.
3. Optional: run `./start` to configure the Earthaccess inference connection and launch your agent. In a Codespace, run `./start` in the terminal.
4. Start working on your scientific question. The agent will fill in the journal sections below as the work develops.

### During the hackathon

- Work normally on your Earthdata question.
- The agent records only meaningful milestones: dataset discovery, data access, preparation, processing, analysis, visualization, interpretation, failures, blockers, and human decisions.
- You do not need to write a diary or continuously evaluate the agent.
- Do not record every prompt, response, shell command, or tool call.

### Data and work directories

- Put downloaded or staged NASA data in `data/`. Raw and staged files are ignored by Git.
- After downloading or staging data, update `data/manifest.tsv` with one row per staged file: relative path, size in bytes, modified time in UTC, and optionally a SHA-256. The manifest is tracked; the data files are not.
- Put notebooks, analysis scripts, small figures, and notes in `work/`. Commit the code and small artifacts; large intermediate outputs are ignored by `work/.gitignore`.
- Review `data/manifest.tsv` before committing. It contains only relative paths and file stats; never add credentials, signed URLs, or private filenames.

### At the end

1. Ask the agent to finalize the workflow report. A universal prompt is:

   > Finalize the AGU workflow report and prepare it for submission to the earthaccess-agu26/reports repository.

2. Review the report for accuracy and privacy.
3. Complete the participant assessment questions at the end of the report.
4. Explicitly approve submission.
5. The agent opens a pull request to `earthaccess-agu26/reports`.
6. Share the pull request URL with the organizers if you wish.

The report will be visible to people with access to the central repository. Remove or redact anything you do not want to share before approving. The agent must not submit without explicit approval, and it must not merge the pull request automatically.

Submission uses the GitHub CLI (`gh`). If it is not installed, not signed in, or your account lacks access to the central repository, the agent will explain the issue and give you the report file for manual submission.

### Platform notes

- **Claude Code:** reads `CLAUDE.md`, which imports `AGENTS.md`, and discovers the skill in `.claude/skills/`. Use your installed version's skill mechanism.
- **ChatGPT Codex:** reads `AGENTS.md` and can follow `.agents/skills/workflow-postmortem/SKILL.md` directly.
- **OpenCode:** reads `AGENTS.md` and discovers `.agents/skills/`. Mention `@workflow-postmortem` in a prompt to load the skill.
- **Pi:** reads `AGENTS.md` and discovers `.agents/skills/`. Use `/skill:workflow-postmortem` when skill commands are enabled.

The agents share the same instructions, so the workflow is the same in all four. Skill invocation differs by agent and installed version. If the skill cannot be invoked directly, use the universal prompt above.

Final submission uses `gh` and `git`, which work in PowerShell on Windows and in POSIX shells on macOS and Linux.

## Privacy

Do not record API keys, credentials, tokens, passwords, unnecessary personal information, raw NASA datasets, large data files, or private research data that has not been approved for sharing. Only the approved Markdown report is submitted to the central repository.

---

## Research objective

Characterise sea surface temperature (SST) gradients in the eastern North Atlantic using AVHRR SST data. Dataset choice and access method still to be settled.

## Agent and tools

Claude Code (Sonnet 5.5); `earthaccess` for Earthdata discovery and access.

## Milestones

_Append short, factual entries below. Include only the fields that are relevant._

### YYYY-MM-DD HH:MM — Short milestone title

- **Task:** What the agent was trying to accomplish.
- **Resources:** Relevant datasets, dataset identifiers, NASA services, APIs, tools, and libraries.
- **Outcome:** Successful, partially successful, failed, or blocked.
- **Evidence:** Relevant output, artifact path, result identifier, or other verifiable evidence.
- **Human involvement:** Important participant decisions, corrections, or interventions.

### 2026-12-09 16:40 — Listed OPeNDAP-enabled collections in CMR

- **Task:** List all CMR collections that are OPeNDAP-enabled (participant changed plan from AVHRR-only discovery).
- **Resources:** CMR collection search (`has_opendap_url=true`), PO.DAAC, GES DISC, OB.DAAC and others.
- **Outcome:** Successful. 2,780 collections; 799 at POCLOUD, of which about 30 are AVHRR SST.
- **Evidence:** `work/opendap_collections.tsv`, built by `work/list_opendap_collections.py`.
- **Human involvement:** Participant redirected the task from AVHRR SST discovery to a catalogue-wide OPeNDAP listing.

### 2026-12-09 17:10 — Identified 1 km AVHRR L2 SST collections for 2002–2024 fronts

- **Task:** Find AVHRR L2 (about 1 km) SST collections covering the eastern North Atlantic (box -30,20,0,60) for 2002–2024.
- **Resources:** CMR REST API (collections and granules search); PO.DAAC collections `AVHRRF_MA/MB/MC-STAR-L2P-v2.80`, `AVHRR_SST_METOP_A/B-OSISAF-L2P-v1.0`, `AVHRRMTA/B/C_G-NAVO-L2P`.
- **Outcome:** Partially successful. 1 km coverage found for 2007–2024 (Metop-A, B, C); none found for 2002–2006.
- **Evidence:** CMR granule hit counts in the box, about 5,300 per collection per year for STAR Metop-A/B/C. One granule's links show data in `podaac-ops-cumulus-protected` and an OPeNDAP link at `opendap.earthdata.nasa.gov`. Granule files not opened.
- **Human involvement:** Participant specified L2 1 km, 2002–2024, and said "Global" (read as global rather than regional products).

### 2026-12-09 17:45 — Assembled first 10 Metop-A orbits from 10-minute L2P granules

- **Task:** Assemble `AVHRRF_MA-STAR-L2P-v2.80` granules into full orbits, from the ascending −79° crossing to 100 scan lines before the next one, for the first 10 orbits from 2007-01-01.
- **Resources:** PO.DAAC `AVHRRF_MA-STAR-L2P-v2.80` (C2205121384-POCLOUD); CMR granule search; Earthdata Login via `curl -n`; `h5py`.
- **Outcome:** Successful. 103 granules (1.7 GB) downloaded; 10 orbit files written (2.1 GB), each about 36,390 scan lines; no granule gaps or seam warnings.
- **Evidence:** `work/metopA_orbit_summary.csv`, `work/assemble_metopA_orbits.log`, `data/avhrr_metopA_orbits/metopA_orbit_001.h5` to `_010.h5`; crossings 6081.5–6081.8 s apart.
- **Human involvement:** Participant specified the orbit definition, the first-10-orbits test and the start date. Granule size (10 min, not 5) corrected the participant's assumption.

### 2026-12-09 18:10 — Reviewed MODIS_L2 orbit-assembly software for transfer to AVHRR

- **Task:** Check which parts of the participant's MODIS orbit-assembly software (canonical orbit, start-of-orbit rule, missing/duplicate granule handling) apply to AVHRR L2P granules.
- **Resources:** `~/Git_Repos/MODIS_L2` (`build_canonical_orbit.m`, `check_for_latlim_crossing_with_clat.m`, `build_orbit.m`, `get_scanline_index.m`); the 10 test orbits already assembled.
- **Outcome:** Partially successful. Design differences identified; no code changed.
- **Evidence:** MODIS start rule is the nadir line closest to 79S on the ascending side, not the first line at or beyond it. Earlier storage estimates in this session were wrong (corrected: about 2.4 GB/day of granules, about 3 GB/day of orbit files, global).
- **Human involvement:** Participant pointed to the MODIS software and the problems met there; the participant's definition of the start line replaces the one used in the first test.

### 2026-12-09 19:05 — Rebuilt 10 Metop-A orbits as netCDF-4 with a canonical orbit

- **Task:** Redo the 10-orbit test with the participant's MODIS start rule (nadir latitude nearest 79S, ascending), a canonical orbit, fixed-length orbit arrays and netCDF-4 output.
- **Resources:** cached `AVHRRF_MA-STAR-L2P-v2.80` granules for 2007-01-01; `netCDF4` in a venv outside the repo; MATLAB R2025b `ncread` for verification.
- **Outcome:** Successful for the 10-orbit test. The sample-day checks across 2007–2021 have not been run.
- **Evidence:** `work/assemble_metopa_orbits_v2.py`, `work/metopA_orbit_summary_v2.csv`, `data/avhrr_metopA_orbits/metopA_orbit_001.nc` to `_010.nc` and `canonical_metopA_nadir_lat.nc`; per-granule position by seam chain and by canonical orbit differs by at most 1 line; SST and lat/lon match the v1 file after scaling (SST max difference 7e-6 K).
- **Human involvement:** Participant approved the redesign, asked for netCDF output, and corrected the earlier assumption about orbit definition.

### 2026-12-09 18:30 — Audited CMR granule listings for Metop-A (2006-12 to 2021-11)

- **Task:** Find missing, duplicate and irregular granules of `AVHRRF_MA-STAR-L2P-v2.80` for every day, using CMR search results only (no data downloads).
- **Resources:** CMR granule search; `work/cmr_granule_audit.py`, `work/metopA_cmr_refine.py`.
- **Outcome:** Successful. 777,522 granules listed; 9,823 of 786,672 ten-minute slots have no granule, 1,505 more have only a partial (off-grid) granule; 76 granules are under 1 MB; no duplicate start times; 4,371 of 5,463 days (80%) are fully clean.
- **Evidence:** `work/metopA_cmr_summary.txt`, `work/metopA_cmr_gaps.csv`, `work/metopA_cmr_granules.csv`. Worst year 2007 (236 of 365 days clean); longest gap 2019-07-30 10:30 for 863 slots (about 6 days).
- **Human involvement:** Participant chose the CMR-only check over a 36 GB download sample.
