# Capacity reconciliation | One L4

Run `python partB/check.py` from the root for all arithmetic and the 13-row counter check after restoring the original Flam starter kit locally. Inputs are `starter_kit/bench/model_spec.md` and `starter_kit/bench/bench_log.csv`, which are not redistributed in this repository. Saved results are in [capacity.txt](../evidence/capacity.txt). Rates are aggregate generated tokens per second unless marked total.

## B1 · Predict first, then compare

A token stores a key and value for each KV head in every layer. GQA shares these across query heads. At fp16 this is **2 × 28 × 8 × 128 × 2 = 114,688 bytes = 112 KiB/token**. At 4,096 tokens this is **469,762,048 bytes = 448 MiB** per sequence.

Using the stated GB as decimal and applying utilization to the device before subtracting resident allocations gives 24 × 0.92 − 4.2 × 2 − 1.6 = **12.08 GB** for KV. Dividing 12,080,000,000 by 469,762,048 gives **25.715**, or about **25 complete sequences** with no prefix sharing. This is a planning estimate given rounded weights, runtime overhead and block allocation.

At 16 and 24 the predicted peaks are 16/25.715 = 62.2% and 24/25.715 = 93.3%, compared with 62% and 93% observed. Both imply 25.81 equivalent slots. With 64 short requests the prediction is 64 × 768 / (4096 × 25.715) = 46.7%, vs 47% observed. A peak below 100% does not imply a whole sequence fits.

## B2 · The long-context knee

|Batch|Wall s|Peak KV|Sequences preempted|Median first token ms|Output/s|
|---:|---:|---:|---:|---:|---:|
|16|49.97|62%|0|498.3|163.94|
|24|61.16|93%|0|500.5|200.92|
|32|94.71|97%|7|636.9|172.99|
|48|151.41|97%|23|955.4|162.31|

Going from 24 to 48 doubles output but takes 2.48× as long. At 32 even the prompts alone demand 32 × 3584/4096 = 28 full slots. The plateau in KV usage and counts of 32−25 and 48−25 affected sequences support cache pressure. Evicted requests must wait and may require recomputation or transfer. The log cannot distinguish the recovery modes. Median inter-token latency changes only from 96.07 to 100.00 ms between 24 and 48, so it misses much of the added wall time.

**Test a cap of 24 resident long requests**, queuing excess before admission. In vLLM this is `max_num_seqs=24` for the long-context deployment (or a separate long-context pool with that limit), leaving `max_model_len=4096` unchanged. If two successive waves reproduce batch 24 with negligible handoff, 48 requests take 2 × 61.16 = 122.32 s vs 151.41 s (19.2% less time), yielding 200.92 vs 162.31 output/s (+23.8%). This is a prediction. Replay a 48-request burst with and without the cap, timing from original arrival through last completion. Queueing can delay the second wave. Reject the change if output/s fails to improve or user latency exceeds the service target.

## B3 · Count replies, not context

The harness's `reported_tok_s` matches **requests × (prompt + generation) / wall time** on every row within the precision of the printed seconds and rate. Prefill counts toward this counter. Longer input can raise it even when less output reaches users.

For long batch 24, reconstruct goodput two ways.

1. From completed output, 24 × 512 / 61.16 = **200.916 output/s**.
2. From the harness, 1607.4 × 512 / (3584 + 512) = **200.925 output/s**.

These are separate arithmetic checks on the same run. The difference is consistent with rounding. Here goodput means delivered generation rate. The log cannot give an SLO-qualified rate without per-request outcomes and a threshold.

At batch 16 the total counter rises 883.2→1311.4, but delivered output falls from 4096/13.91 = **294.46** to 8192/49.97 = **163.94** (−44.3%). Generation length also changes, so the sweep cannot isolate prompt length or measure GPU utilization. The purported best 1607.4 is only the long-sweep maximum. Short batch 64 reports 2267.3 total and 755.72 generated. **Batch 48 was measured** at 1298.5 total and 162.31 generated, far below the projected 3200 total. Even a counter correction alone would not justify linear scaling past memory saturation.

**Timing caveat.** The check flags 12/13 p95s above wall duration, including batch 24 (69.2213 s vs 61.16 s). Under a common simultaneous-start, last-completion clock this is impossible. Verify measurement boundaries before using the latency fields for an SLA. Rates here condition on the supplied wall times.

## B4 · One falsifiable counter

Pull the scheduler's cumulative **preemption event count**, differenced across each isolated run. Expect zero through long batch 24, at least 7 events at 32 and at least 23 at 48, since the CSV counts distinct affected sequences and a sequence may be evicted repeatedly. Expect zero for two isolated capped waves. Zero events in an uncapped 48 replay with the same throughput collapse would undermine this mechanism and warrant checking scheduler instrumentation and queueing.
