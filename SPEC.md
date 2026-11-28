# SPEC: HEADROOM (HuggingFace trending page)

Status: **approved by Greg 2026-11-27** ("HEADROOM approved") · written 2026-11-27 · kickoff answers below

## Goal

A public, self-refreshing page with two halves given **equal billing**:

1. **Where open models are heading.** Field-level trends on the HuggingFace Hub.
2. **What to try next on my machine.** Trending models filtered to what this laptop can run,
   tagged by the project each one would feed.

`hf_recon.py` (this folder) becomes the engine: it already queries the Hub by lane, reads
`trendingScore`, scores rows against a VRAM budget and keeps an append-only ledger.

## Kickoff decisions (Greg, 2026-11-27)

| # | Question | Answer |
|---|---|---|
| Q1 | What decision does it inform? | "what to try next on my machine", plus "keeping up with where open models are heading" |
| Q2 | Which half leads? | "equal billing" |
| Q3 | Audience? | "public is fine": GPU spec and project tags may be shown |
| Q4 | What would make it wrong? | "runnable claims that won't actually run on my machine and being stale" |

## Done criteria (testable)

1. **Two halves, equal weight**, on one self-contained `docs/index.html`.
2. **No false "runs" claim.** Every model in the to-try half carries exactly one fit label, and
   a test enforces the rule for each:
   - **Ran here.** Only with a ledger record: date, command, measured peak VRAM.
   - **Fits by estimate.** Weight-file bytes from the repo file listing × 1.2 overhead ≤ 6.1 GB
     (the measured free VRAM on the RTX 5060 Laptop, 8 GB).
   - **Fits the next computer.** Estimate ≤ 24 GB.
   - **Won't fit.**
   - **Unknown.** Weight size not determinable. Never shown as fitting.
3. **Not stale, and honest when it is.**
   - The data refreshes on a GitHub Actions schedule.
   - The page shows the data's timestamp.
   - A visible stale banner appears in the browser when the data is more than 24 h old.
   - A failed refresh keeps the last good data and says so, using the HANGAR staleness pattern.
4. **Field trends.** These are drawn from dated snapshots kept in `history.json`:
   - share of trending models by task;
   - median size of trending models;
   - open versus gated licences;
   - rising organisations;
   - climbers and new entrants since the last snapshot.

   Trend lines appear once there are 4 weekly snapshots, and the page says so until then.
5. **Project tags.** Each to-try row names the live project it would feed, from `lanes.toml`
   (e.g. greg-voice and mini-reachy for speech synthesis, transcripts for speech-to-text,
   comfy-what for image).
6. **Same build as the suite.** No LLM, no HF token, no new dependencies without asking.

## Out of scope

- Running or benchmarking models automatically. "Ran here" is recorded by hand after a real trial.
- Papers-to-models linking (idea 5). Possible later.
- Joining the TELEMETRx bar. The page starts in **Dev**; Greg promotes it.

## Constraints

- Public repo and GitHub Pages: nothing beyond the GPU spec and project names.
- The VRAM budget is measured, not assumed (`lanes.toml`). Update it when the hardware changes.

## Open questions

1. ~~Name.~~ **HEADROOM**, approved 2026-11-27.
2. **Refresh cadence.** Every 6 h like OVERHANG, or daily. *Assumption: every 6 h.*
3. **Assumption, to verify before building:** the Hub's public API exposes trending order,
   likes, downloads and per-file sizes without a token.
