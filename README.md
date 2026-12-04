# Undervisited Radar: Rank the Next Roblox Breakout

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/oliversmith74928-oss/undervisited-radar-20261204/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/oliversmith74928-oss/undervisited-radar-20261204/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A program that reads one JSON snapshot of Roblox game records and writes a
ranked shortlist of at most 10 game ids expected to pass 100,000 visits
within 30 days after the snapshot (only games under 25,000 total visits
are eligible).

## How it works

`main.py` (Python 3.13, standard library only) reads `/input/<id>.in` and
writes `{"ranked": [...]}` to `/output/<id>.out`:

1. **Robust trend fit** — a log-linear fit over each game's 14 daily visit
   counts, with outlier rejection that drops one-day spikes that fade, and
   slope shrinkage when only a few days of history exist.
2. **30-day projection** — extrapolate the fitted daily growth (capped at
   1.10/day) and compare it with the visits still needed to reach 100,000.
3. **Staying-power weighting** — favorites share and average session length
   adjust the ranking.
4. **Week detection** — the platform drift of established games reveals the
   week kind: in a week where nothing breaks out the program outputs an
   empty list; quiet weeks get 3 picks, normal weeks 6, viral weeks 10.

## Local check

```sh
python3 main.py <snapshot.in> <answer.out>
```

Validated against the kit's 13 public examples with the reference checker:
all 13 pass (ex1: 1.000, p01–p09: 0.41–0.77, p10–p12 no-breakout weeks:
1.000 with empty lists).
