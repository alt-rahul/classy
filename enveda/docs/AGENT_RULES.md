# Rules for implementer agents

Several agents work in this repo at the same time on one machine. Follow these rules exactly.

## Read first
- `docs/PLAN.md`: your work package (WP) section, plus every section it references, plus section 7 (code layout and conventions).
- `docs/COMPETITION.md`: competition background.
- The existing `src/casmi/` modules you depend on (at least `paths.py`, `config.py`, `log.py`).

## Ownership
- Only create or edit the files your WP owns (PLAN.md section 7 lists the owner of every module and script).
- If you need something from a module another WP owns, add a clearly named function at the END of that file without changing existing code, and mention it in your report. Never refactor another WP's code.
- New tunables go into `src/casmi/config.py` as new fields appended to the section that owns them. Never rename or remove existing fields.
- Paths always come from `casmi.paths`. No hard-coded absolute paths in code.

## Shared machine
- 4 CPUs, 15 GB RAM, about 29 GB free disk, no GPU, shared with other agents. Stay within the cores and RAM your WP lists; run heavy jobs under `nice -n 10`.
- Several agents run at once and RAM is the tightest resource (15 GB): check `free -g` before any job over 2 GB and never start one that would leave under 1 GB free. Jobs over about 30 CPU-minutes should run as Kaggle CPU kernels where possible (ROADMAP 3).
- Long jobs: run them in the background with nohup, log to `logs/`, and check on them with the Monitor tool or periodic checks (foreground sleep is blocked). Do not end your task while your own job is still running unless you hit a real blocker.

## Git
- Do not commit, push, or run git commands that change the index or working tree (no add, commit, stash, checkout, reset, rebase). The coordinator commits after reviewing your report. Read-only git (status, diff, log) is fine.

## Code
- Python 3.10 to 3.13 compatible.
- Inference code path (anything `casmi.pipeline` imports) may use numpy, pandas, pyarrow, scipy, numba, rdkit, lightgbm, and torch (preinstalled on Kaggle; import it lazily inside the stage that needs it). Every GPU stage needs a CPU fallback guarded by a time budget. Build and training code may also use polars, duckdb, scikit-learn.
- Final submissions must be reproducible from our own code: no third-party model weights without their original training code (host rule); no NIST or NIST-derived data, except the host-approved GNPS-NIST14-MATCHES; never use the `pc_src_mask` column of public PubChem prior tables.
- The binding plan is `docs/ROADMAP.md` (validation protocol in its section 2).
- Deterministic: seeds from `Config.seed`, sorted iteration, stable sorts with explicit tie-breakers.
- `pytest -q` must pass (whole suite, not just your tests) before you report done. Tests that need large data use `@pytest.mark.data`.

## Writing
- Never use the em-dash character in any file. Use " - ".
- Record findings that later WPs need in your report; artefact sizes and checksums go in `docs/ARTEFACTS.md` (append your own section).

## Report
End with a report under 350 words: files created or modified, acceptance results with real numbers, deviations from the plan and why, and anything the next WPs must know.

## Compute allocation (user, 2026-12-08 14:30 UTC)

All compute on this Kaggle account (GPU, TPU, CPU sessions and quota) is allocated to this project. Other projects
must not use it; if one is found using it, it is to be blocked (the user's words). Account-wide kernel listing is
still refused by this session's permission classifier, so main cannot inspect or stop other projects' kernels
itself: report any sign of foreign use (quota moving with none of our kernels running) to the user.

## GPU leases (from 2026-12-07 15:00 UTC)

Several agents push Kaggle GPU kernels at the same time, and Kaggle gives us about 2 concurrent GPU sessions.
- Before any GPU push, run `python scripts/gpu_slots.py --free`. Exit code 1 means both slots are busy: wait, polling at most every 180 s.
- Write `logs/gpu_lease/<slug>` (one line: agent, push time UTC, expected minutes) before the push. Delete it when the kernel ends.
- Never delete or re-push another agent's kernel. Delete and re-push your own only if it stays QUEUED for more than 5 min while `gpu_slots.py` shows a free slot.
- CPU kernels (no GPU) do not need a lease. Prefer CPU when the work allows it.
- Main-session GPU priority when slots are contended: board arms for the next submission slots first, then measurement runs (the bank), then exploration.

## GPU budget (from 2026-12-07 15:35 UTC, binding until the 12-12 weekly reset)
About 14 of the weekly 30 GPU hours are used, and the quota resets on Saturday 12-12. Before the bank v1 verdict (about 00:30-01:00 UTC 12-08; the bank runs 8-9 h), only these GPU runs are allowed:
- casmi26-0527-nlc-swap;
- casmi26-0527-bank-v1;
- the full stack (casmi26-0527-va-nw-nlc-swap);
- casmi26-0527-swap-fix.
Every other arm: build and test it, but do NOT push it. After the verdict, the main session names which arms run.

Short scoring jobs (under 20 min of GPU) that score the bank's lists for the harness are allowed once the bank output exists. Prefer CPU kernels wherever they are fast enough.

## Kaggle API rate limit (from 2026-12-07 18:00 UTC)

A sustained HTTP 429 storm hit at about 17:30: six agent processes polled casmi26-0527-bank-v1 and each failed call retried 4-5 times.
- Only main polls casmi26-0527-bank-v1. Agents wait locally with `python scripts/wait_bank_local.py --every 120` (no API; exits 0 when main's fetch has landed the output in dist/kaggle/output/casmi26-0527-bank-v1_v1).
- Poll your own kernels no more often than every 300 s. No status checks of third-party kernels while 429s persist.
- Never poll a kernel another process already watches; share the result through a local file instead.
- Observed 18:00-20:00: GetKernelSessionStatus kept returning 429 while ListKernelSessionOutput answered. A single no-retry output listing is acceptable for your OWN kernel when its status is unreadable; never loop it.
