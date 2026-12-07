# Round 12 - alloc: can we predict which puzzles improve next?

Verdict: KILL as an allocator (no score.py written). Best top-10% lift on the later windows is 2.5-2.9x for events and
1.8-2.5x for gain, below the 3x PASS line, and all of it comes from two things the fleet already has (class and the
fresh queue). The learned model is worse than plain recency (1.9x). The label itself (public improvements) points the
wrong way for our engine by class.

## Data
- Public history: 107 sampled versions of ishankarnick/santa-2026-frontier-programs (Apache 2.0, parsed only), 25 Nov - 7 Dec,
  about one per 2.2 h from 27 Nov 21:10. 1,487 improvement events; no equal-length swaps ever appear in that dataset.
- From 1 Dec (after the 30 Nov mass merge of 1,265 instructions): 163 events, gain 210, 119 puzzles in 6.5 days.
  142 events on random-like, 21 on pure, 0 on small. Hazard per puzzle-day: rand 0.048, pure 0.008.
- Our own 224-CPU session of 27 Nov (store/kaggle_out/elf-t01_v1, 398 CPU-h, 512 puzzles, 27 puzzles hit, gain 53).

## Evaluation (eval2.py: daily decisions at 00:00 UTC, label = shorter 24 h later, walk-forward training)
Later windows, 3-6 Dec, all classes (976 puzzles/day, 88 events, gain 139). Lift = share in top fraction / fraction.

| score | top 5% | top 10% | top 20% | gain top 10% | AUC | 90% CI top 10% |
|---|---|---|---|---|---|---|
| rand first, then improved < 12 h / < 24 h ago | 3.86 | 2.61 | 2.22 | 2.45 | 0.64 | 2.10 - 3.48 |
| recency only (hours since last improvement) | 2.95 | 2.50 | 1.65 | 1.80 | 0.69 | 1.72 - 3.10 |
| class: rand first (random inside) | 2.95 | 2.05 | 1.82 | 2.37 | 0.68 | |
| logistic model, 17 features, walk-forward | 2.50 | 1.93 | 1.42 | 1.80 | 0.55 | 1.22 - 2.71 |
| number of past improvements | 1.59 | 1.82 | 1.53 | 1.80 | 0.62 | 1.10 - 2.53 |
| length | 2.27 | 1.70 | 1.65 | 1.08 | 0.69 | |
| slack residual (len vs per-family fit on targets x bits) | 1.59 | 1.14 | 1.14 | 1.08 | 0.52 | |
| class: pure first | 0.23 | 0.11 | 0.23 | 0.07 | 0.40 | |
| random | 1.14 | 1.02 | 1.14 | 1.08 | 0.55 | |

Inside a class (3-6 Dec): rand (77 events) recency 1.82 (CI 1.2-2.5), model 1.43, residual 0.78, length 1.30.
Pure (11 events; 18 over 1-6 Dec): past improvements 3.6 (1-6 Dec: 4.4, CI 2.1-5.8), recency 2.7, residual 0.0. Too few events.
All-version panel (evalp.py, overlapping windows, 38 times from 3 Dec): recency top 10% 2.61 events / 1.93 gain, model 1.30;
train to 5 Dec, test 5-7 Dec: recency 2.91 / 2.20, model 1.72. 72 h label (train to 3 Dec): model 2.27, recency 2.18, length 2.05.

## Why it fails
- Recency is a short burst: rand hazard is 0.46 /day within 6 h of an improvement, 0.21 at 6-12 h, 0.12 at 12-24 h, then
  flat at 0.02-0.05. Only 5% of rand puzzle-days are inside 24 h. That is the fleet's existing fresh queue.
- Nothing static is stable inside rand (uni_rand.out): family, digits, length, value_limit, residual all flip between
  1-5 Dec and 5-7 Dec (e.g. 42-bit limit: 0.008 then 0.262 /day). Public gains follow whoever's campaign is running.
- The model trained on 27-30 Nov (fast, unconverged regime) does not transfer to December.

## The label is a poor proxy for our own yield
Our 27 Nov session: pure 0.297 gain per CPU-h (22 of 172 puzzles hit), rand 0.032 (5 of 283), small 0 (0 of 57).
Public December events are 87% rand. So a predictor of public improvement ranks rand first, where our engine made
9x less per CPU-h (measured on the 27 Nov frontier; not re-measured on today's).

## Slack (item 3)
- Residual of length against a per-family fit on targets x bits. Pure, public: top quartile 0.60 vs bottom 0.21 /day on
  27-29 Nov, 0.20 vs 0.11 on 29 Nov-1 Dec, nothing in December (21 events).
- Own session, pure: residual below -0.5: 1 of 61 puzzles hit (0.04 per CPU-h); above: 21 of 111 (0.42 per CPU-h).
  This is the one signal seen in our own results. Shared 0.43, multiplicative 0.13, mixed 0.15 per CPU-h.
- Pure with mostly 7-digit targets (60 puzzles): 2.0x, 2.6x, 3.7x, 3.5x the pure base rate in the four public windows;
  own session 1.4x (7 of 39 hit), not significant.

## Files
build.py (history), feats.py (features), panel.py (panel), evalp.py + eval1.out (all-version splits), eval2.py + eval2.out
(daily walk-forward, bootstrap), explore.py + explore.out (hazards), uni.py + uni_pure.out / uni_rand.out (univariate),
own.py + own.out (our session). Intermediate pickles in the scratchpad (alloc_hist.pkl, alloc_panel.pkl, alloc_ev.pkl).
CPU: about 5 CPU-minutes in total.
