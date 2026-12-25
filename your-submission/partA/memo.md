# Routing decision | Retire the 6× Hindi budget

**Keep the current route during a shadow comparison.** Do not move all Indic traffic to a dedicated service on the strength of the starter report. Do not replace a deployed model's tokenizer independently of its learned vocabulary.

On the same 1,012 translated messages, Hindi averages **198.11 input tokens vs 26.72 English with GPT-2**. With the multilingual o200k_base encoding the corresponding means are **41.79 vs 26.55**. The resulting Hindi input multiplier changes from **7.41× to 1.57×**. Across the six target languages the ranges are 7.41–15.54× and 1.57–1.98× respectively. The Indic-trained Sarvam-1 tokenizer gives 1.08–1.28× (Hindi 1.14×), but it also spends more tokens on English, so compare absolute tokens per matched message on the route being priced, not the multiplier alone. Token counts measure input volume, not monetary serving cost, which also depends on the model, decode length and hardware. The original 5.89× compared tokens per whitespace word on different content.

For forecasting, start with total input tokens for a fixed set of translated tasks relative to English. This keeps the work requested approximately constant even when one translation uses more words. Use the actual production tokenizer and template on an anonymized, traffic-weighted replay before setting a budget.

**Biggest uncertainty.** These are input counts on edited prose. None of the three tokenizers has been verified as the production tokenizer for FLM-4B-Instruct. A shorter encoding can still cost more if the model takes longer to decode or needs more retries. Compare complete model–tokenizer pairs on the same tasks under the same load and require equivalent answer quality and latency before changing routes.

**One production check.** Track GPU-seconds per successful, quality-accepted reply by language relative to matched English tasks, charging failed attempts and retries to the numerator. Use the same intent mix in each cohort. If a candidate's token savings fail to reduce this measure, keep the existing route.

Evidence and reproduction appear in [A1–A3](analysis.md). Run `sh run.sh`, or `python partA/audit.py eval` and `python partA/hf_tokenizer.py`.
