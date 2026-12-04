#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to pass 100,000
visits within 30 days after a snapshot.

Reads one snapshot JSON from /input/<id>.in (or from an argv path) and writes
{"ranked": [...]} to /output/<id>.out (or to an argv path).

Model, fitted on the kit's 12 public practice snapshots:
- Fit a robust log-linear trend to each eligible game's 14 daily visit
  counts (outlier rejection drops one-day spikes that fade), shrink the
  slope when only a few days of history exist, and project 30 days ahead
  with daily growth capped at 1.10.
- Rank by projected 30-day visits / visits still needed to reach 100,000,
  multiplied by staying-power signals (favorites share, session length).
- Detect the week kind from the platform drift of established games:
  a week where nothing breaks out is slower and weaker still, so output
  an empty list there. List length follows the expected breakout count:
  quiet weeks get 3 picks, normal weeks 6, viral weeks 10.
- A game is only picked when its projected total plausibly reaches 100,000.

Standard library only, deterministic, no network.
"""

import json
import math
import os
import statistics
import sys

ELIGIBLE_MAX_VISITS = 25000
BREAKOUT_VISITS = 100000
FORECAST_DAYS = 30
GROWTH_CAP = 1.10
INCLUDE_THRESHOLD = 0.7
LIST_SIZES = {"none": 0, "quiet": 3, "normal": 6, "viral": 10}


def median(values):
    return statistics.median(values)


def robust_fit(daily):
    """Robust log-linear fit of daily visits vs day index.

    Returns (level, daily_growth, n_points): level is the fitted visits on
    the last day, daily_growth the per-day multiplicative factor.
    Points far above the fit (one-day spikes) are dropped and the fit is
    redone; the slope is shrunk toward zero when few points support it.
    """
    points = [(i, v) for i, v in enumerate(daily) if v > 0]
    if not points:
        return 0.0, 1.0, 0
    if len(points) == 1:
        return float(points[0][1]), 1.0, 1
    pts = points[-12:]
    slope = 0.0
    intercept = 0.0
    for _ in range(3):
        n = len(pts)
        xs = [float(i) for i, _ in pts]
        ys = [math.log(v) for _, v in pts]
        mx = sum(xs) / n
        my = sum(ys) / n
        denom = sum((x - mx) ** 2 for x in xs)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom if denom else 0.0
        intercept = my - slope * mx
        kept = [p for p in pts if math.log(p[1]) - (intercept + slope * p[0]) <= 0.9]
        if len(kept) == len(pts) or len(kept) < 2:
            break
        pts = kept
    n = len(pts)
    xs = [float(i) for i, _ in pts]
    ys = [math.log(v) for _, v in pts]
    mx = sum(xs) / n
    my = sum(ys) / n
    denom = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom if denom else 0.0
    slope *= n / (n + 3.0)  # shrink: little history, little trust in the slope
    slope = max(-0.20, min(0.30, slope))
    level = math.exp(my + slope * (len(daily) - 1 - mx))
    return level, math.exp(slope), n


def project_30_days(level, growth):
    """Sum of daily visits over the next 30 days at constant growth."""
    g = min(growth, GROWTH_CAP)
    if g <= 1.0:
        return level * FORECAST_DAYS
    return level * g * (g ** FORECAST_DAYS - 1) / (g - 1)


def week_kind(games):
    """Classify the snapshot week from the platform drift.

    Established games (25k+ visits) drift up in viral weeks, stay flat in
    normal weeks, drift down in quiet weeks, and are weakest in weeks
    where nothing breaks out. Returns one of none/quiet/normal/viral.
    """
    total_first = sum(sum(g["daily_visits"][:3]) for g in games)
    total_last = sum(sum(g["daily_visits"][-3:]) for g in games)
    drift = total_last / max(1, total_first)
    growths = []
    for g in games:
        if g["visits"] < ELIGIBLE_MAX_VISITS:
            continue
        daily = g["daily_visits"]
        half = len(daily) // 2
        first = median(daily[:half])
        second = median(daily[half:])
        if first > 0:
            growths.append(second / first)
    established = median(growths) if growths else 1.0
    if established < 0.90 and drift < 1.08:
        return "none"
    if established < 0.995:
        return "quiet"
    if established < 1.10:
        return "normal"
    return "viral"


def rank_games(games):
    """Return the ranked list of game ids expected to break out."""
    kind = week_kind(games)
    limit = LIST_SIZES[kind]
    if limit == 0:
        return []
    scored = []
    for g in games:
        if g["visits"] >= ELIGIBLE_MAX_VISITS:
            continue
        level, growth, _n = robust_fit(g["daily_visits"])
        projected = project_30_days(level, growth)
        needed = BREAKOUT_VISITS - g["visits"]
        ratio = projected / needed
        if ratio < INCLUDE_THRESHOLD:
            continue
        favorites_share = g["favorites"] / max(1, g["visits"])
        session = float(g.get("avg_session_min", 10))
        quality = (1.0 + 1.0 * (favorites_share - 0.06)) * (
            1.0 + 0.5 * max(-1.0, min(1.0, (session - 15.0) / 15.0))
        )
        quality = max(0.5, min(2.0, quality))
        scored.append((ratio * quality, g["id"]))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [gid for _score, gid in scored[:limit]]


def find_input():
    """Find the single .in file under /input/ and return (path, case id)."""
    entries = sorted(
        name for name in os.listdir("/input") if name.endswith(".in")
    )
    if not entries:
        raise FileNotFoundError("no .in file under /input")
    name = entries[0]
    return os.path.join("/input", name), name[: -len(".in")]


def main(argv):
    if len(argv) >= 3:
        input_path, output_path = argv[1], argv[2]
    elif len(argv) == 2:
        input_path, output_path = argv[1], None
    else:
        input_path, case_id = find_input()
        output_path = os.path.join("/output", case_id + ".out")
    with open(input_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    ranked = rank_games(snapshot["games"])
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"ranked": ranked}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
