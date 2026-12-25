"""Replay the supplied log, using decimal GB throughout."""

import argparse
import csv
from pathlib import Path

LOG = Path(__file__).resolve().parents[1] / "starter_kit/bench/bench_log.csv"


def capacity(kv_heads=8):
    per_token = 2 * 28 * kv_heads * 128 * 2
    available = 24_000_000_000 * 92 // 100 - 4_200_000_000 * 2 - 1_600_000_000
    return per_token, available, available / (4096 * per_token)


def replay():
    with LOG.open() as f:
        rows = list(csv.DictReader(f))
    print(
        "batch prompt seconds reported total/s output/s scaled/s preempt peak implied_slots p95>wall"
    )
    result = {}
    times = {}
    for row in rows:
        n, p, g = (int(row[k]) for k in ("num_requests", "prompt_len", "gen_len"))
        sec, rate, peak = (
            float(row[k]) for k in ("wall_clock_s", "reported_tok_s", "kv_cache_util")
        )
        total = n * (p + g) / sec
        output = n * g / sec
        scaled = rate * g / (p + g)
        # Last printed digit of time and rate may each be rounded.
        assert (
            n * (p + g) / (sec + 0.005) - 0.05
            <= rate
            <= n * (p + g) / (sec - 0.005) + 0.05
        )
        slots = n * (p + g) / (4096 * peak) if int(row["preempted_seqs"]) == 0 else None
        print(
            n,
            p,
            sec,
            rate,
            round(total, 3),
            round(output, 3),
            round(scaled, 3),
            row["preempted_seqs"],
            peak,
            round(slots, 2) if slots else "-",
            float(row["e2e_ms_p95"]) > 1000 * sec,
        )
        result[p, n] = output
        times[p, n] = sec
    print("24 vs 48 gain %", 100 * (result[3584, 24] / result[3584, 48] - 1))
    print(
        "two waves seconds and saving %",
        2 * times[3584, 24],
        100 * (1 - 2 * times[3584, 24] / times[3584, 48]),
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--kv-heads", type=int, default=8, choices=range(1, 25))
    args = parser.parse_args()
    size, budget, slots = capacity(args.kv_heads)
    print("B/token, B/seq, budget, slots", size, size * 4096, budget, slots)
    replay()
