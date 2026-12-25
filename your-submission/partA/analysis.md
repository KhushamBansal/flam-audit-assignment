# A1–A3 | What does the same message cost to encode?

## A1 · Corpus and measurement contract

Run `python partA/audit.py eval`. The bundled [FLORES-200](https://github.com/facebookresearch/flores) devtest subset contains 1,012 aligned source IDs × 7 languages = 7,084 texts from 281 distinct article URLs. Source metadata gives 351 Wikibooks, 341 Wikinews and 320 Wikivoyage segments. English is the baseline. Hindi, Bengali and Marathi accompany three Dravidian languages (Kannada, Tamil and Telugu). This covers the product's six target languages. Each language has exactly the same ID weights.

**Provenance.** NLLB Team, [No Language Left Behind](https://arxiv.org/abs/2207.04672), 2022. Data in [data/](data/) are unmodified files selected from the [original distribution](https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz), under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See metadata_devtest.tsv for article links and attribution to their contributors. This license also applies to any adapted corpus data. Optional restore with `python partA/prepare.py` verifies the archive SHA-256 before extracting only the eight named files.

Read UTF-8, remove line endings only, reject missing/blank rows, retain case, spaces, punctuation and original Unicode. Encode each row independently, no special tokens or chat template. GPT-2 is the report baseline. For a multilingual comparator use the local [tiktoken](https://github.com/openai/tiktoken) encoding o200k_base used by [GPT-4o](https://openai.com/index/hello-gpt-4o/). Neither tokenizer is assumed to be FLM's. Per-line sufficient statistics are in [counts.csv](counts.csv), keyed by encoding, language and one-based source line.

**Limits.** Translation approximates fixed meaning. Sentence lengths, punctuation artifacts (see Tamil row 1) and translation choices remain. The 1,012 segments share articles and are edited prose. They cannot establish chat mix, romanization, code-switching, response lengths, user preference or server cost. The intervals below reflect source sampling only. They exclude domain shift and translation error.

## A2 · Change one thing at a time

Run `python partA/audit.py sample`. Each row resets to v0. The first row is checked directly against the starter implementation. E and H denote English and Hindi. Unit means Python code point except in the last row.

**Classification of findings.**

|Finding|Type|Effect on the v0 Hindi/English word ratio (5.88715)|
|---|---|---|
|`split(" ")` counts empty fields and misses tabs|Implementation bug|Understates it: 5.92212 after the fix (+0.035)|
|`line.lower()` before encoding|Preprocessing mismatch, if production preserves case|Understates it: 6.05896 with case kept (+0.172)|
|Mean of per-line ratios|Aggregation mismatch for a corpus-level rate|Understates it: 5.90762 pooled (+0.020)|
|Tokens per whitespace word compared across languages, on non-parallel text|**Conceptual metric flaw**: computes what it says, but a word is not a fixed amount of content|Wrong quantity, not a small shift: see below and A3|
|`unicodedata.normalize("NFC")`|Looks suspicious, harmless on the supplied samples (not on all corpora, see below)|No change: 5.88715|
|`random.seed(1337)`, rounding of the 5.89 ratio|Looks suspicious, harmless|No change: 5.88715|
|Root cause "a property of the script"|Unsupported claim in REPORT_v0|Refuted: same Hindi text, 200,483 tokens on GPT-2 vs 42,292 on o200k_base|

|Single change|E tok/word|H tok/word|H/E word|E tok/unit|H tok/unit|H/E unit|
|---|---:|---:|---:|---:|---:|---:|
|Original|1.26521|7.44845|5.88715|0.22564|1.57911|6.99848|
|Preserve case|1.22933|7.44845|6.05896|0.21956|1.57911|7.19207|
|Whitespace split|1.28306|7.59845|5.92212|0.22564|1.57911|6.99848|
|Pool totals|1.25316|7.40323|5.90762|0.22098|1.58276|7.16238|
|Skip NFC|1.26521|7.44845|5.88715|0.22564|1.57911|6.99848|
|Grapheme clusters|1.26521|7.44845|5.88715|0.22564|2.44973|10.85701|

- **Literal spaces.** `split(" ")` treats “a  b” as three fields and tab-separated a and b as one. Changing only the counter to `split()` removes one phantom word in each corpus (79→78 and 62→61), with tokens fixed at 99 and 459. v0 therefore understates both fertilities and the ratio by 0.035×. It is important to keep the original spaces in the tokenizer input. *Why this proves it:* only the word counter changed and the token counts stayed at 99 and 459, so the whole shift comes from the miscounted words.
- **Lowercasing.** The English token count falls from 99 to 96 when original case is restored. Hindi stays at 459. Lowercasing inflates English fertility by 0.03588 and depresses the relative penalty by 0.172× for these inputs. This is a mismatch if serving retains case. No universal sign is implied. *Why this proves it:* the word counts stayed at 79 and 62 and only the casing of the input changed, so the 3-token English difference is caused by lowercasing alone.
- **Weighting.** A mean of line ratios answers “what does the average line's density look like?” A one-word line and a twenty-word line each receive one vote. For corpus fertility use sum(tokens)/sum(words), giving each word equal weight. With all v0 preprocessing fixed, 99/79 and 459/62 lower the two estimates by 0.01205 and 0.04522 respectively. The relative estimate rises by 0.02047×. A per-message budget needs a different denominator again. *Why this proves it:* the token and word totals are identical in both rows, so the difference is purely the averaging rule.
- **Character semantics.** `len` correctly counts code points. For “कि” that is two code points, one extended grapheme cluster and four GPT-2 tokens. Switching to Unicode `\X` reduces Hindi units from 290 to 188 with no English change. The 7.00× comparison becomes 10.86×. Neither is independent confirmation of input volume. Both reuse the same token counts and change the unit of text. *Why this proves it:* the two tok/char rows (7.00× vs 10.86×) agree on the tokens and disagree only on the unit, so REPORT_v0's claim that tok/char "confirms" tok/word is not independent evidence.
- **Negative controls.** NFC changes 0/20 sample strings and both reported ratios remain identical. Seeds 1337 and 42 also return identical unrounded results. There is no sampling in v0. Do not extrapolate NFC neutrality. In the full eval, Bengali o200k_base totals move from 45,592 raw to 46,011 NFC (+419), while Hindi moves from 42,292 to 42,263 (−29). Match deployment preprocessing. *Why these are fine:* every reported number is identical to five decimals with and without NFC and under both seeds, and v0 seeds the random generator but performs no random sampling, so neither can explain the 5.89×.

- **Conceptual flaw: the denominator does not hold content constant.** Tokens per word compares how finely each language's words are split, not how much it costs to say the same thing. Two facts show it. The starter samples are not translations of each other (see Sample validity), and on aligned FLORES-200 text Hindi uses 25,643 whitespace words where English uses 21,901 (1.171× as many). So on GPT-2 the per-word ratio is 7.8182 / 1.2348 = 6.33×, but the matched-message ratio is 7.41×. *Why this proves it:* both numbers use the same tokens on the same 1,012 aligned sentences and differ only in the denominator, so the per-word metric misstates the input volume of the same request by the word-count factor.

**Replication beyond the toy.** Run `python partA/sensitivity.py` for the same one-factor word tests on devtest. Kannada's space fix increases 22.56981 to 23.01927. Restoring English case reduces 1.28737 to 1.24443. For the report's proposed explanation, count non-whitespace code points divided by whitespace words. Hindi has **4.1501 vs English 5.0718**, fewer even though GPT-2 consumes more tokens. Holding Hindi text fixed and changing the encoding alone reduces 200,483 tokens to 42,292. Script length cannot explain a tokenizer-invariant penalty.

**Sample validity.** Run `head -n 3 starter_kit/corpus_sample/*.txt`. Row 1 pairs airport traffic with tea, row 2 a meeting with rain. Even the v0 total-token ratio 459/99 = 4.64× is not a matched request estimate. In `eval`, comparing first ten vs last ten aligned rows changes Hindi/English on o200k_base from 1.726× to 1.544×. This demonstrates composition sensitivity. No effect size for misalignment alone can be inferred from unrelated texts.

## A3 · Compare the same set of messages

Run `python partA/audit.py eval`. All densities below are pooled. Clusters include spaces and punctuation. Intervals use the 2.5th and 97.5th nearest-rank percentiles of 2,000 paired article bootstrap draws (seed 27). Each draw samples 281 URLs with replacement and includes every segment of each selected article in both languages.

|Encoding|Language|Tokens|Tokens/message|× English [95%]|Tokens/word|Tokens/cluster|
|---|---|---:|---:|---:|---:|---:|
|GPT-2|English|27,044|26.72|1.00|1.235|0.205|
||Hindi|200,483|198.11|7.41 [7.30, 7.53]|7.818|2.332|
||Kannada|367,504|363.15|13.59 [13.38, 13.80]|22.826|4.062|
||Tamil|420,177|415.19|15.54 [15.30, 15.78]|25.048|4.213|
||Telugu|350,797|346.64|12.97 [12.77, 13.18]|20.711|4.580|
||Bengali|258,446|255.38|9.56 [9.42, 9.69]|13.250|3.164|
||Marathi|212,668|210.15|7.86 [7.75, 7.98]|11.166|2.642|
|o200k_base|English|26,873|26.55|1.00|1.227|0.204|
||Hindi|42,292|41.79|1.57 [1.55, 1.59]|1.649|0.492|
||Kannada|52,975|52.35|1.97 [1.95, 2.00]|3.290|0.586|
||Tamil|53,199|52.57|1.98 [1.95, 2.01]|3.171|0.534|
||Telugu|51,863|51.25|1.93 [1.90, 1.96]|3.062|0.677|
||Bengali|45,592|45.05|1.70 [1.68, 1.72]|2.337|0.558|
||Marathi|48,965|48.38|1.82 [1.80, 1.84]|2.571|0.608|

**One offline number per language and route** is the ratio of total input tokens on matched IDs to the English total. Equal message counts cancel. This estimates relative aggregate input volume for the same task mix. Averaging individual ratios would overweight small English denominators for a volume budget. For GPT-2, Hindi/English word density gives 7.8182/1.2348 = 6.33× while matched requests give 7.41×. The missing factor is 25,643/21,901 = 1.171× as many whitespace words. For o200k_base, even the ranking changes. Kannada exceeds Tamil per word (3.290 vs 3.171) yet uses slightly fewer tokens per message (52.35 vs 52.57). Treat that small difference cautiously. No denominator here captures decode work, the model's cost per token or answer quality.

**Open Indic-aware tokenizer.** `python partA/hf_tokenizer.py sarvamai/sarvam-1 > evidence/hf.txt` repeats the comparison on the same 1,012 rows with Sarvam-1's open tokenizer, which was trained for Indic languages. Preprocessing and pooled ratios are the same as above, with no special tokens. Per-line counts go to partA/counts_hf.csv. The tokenizer is pinned to the Hugging Face commit in `REVISION` in partA/hf_tokenizer.py, `run.sh` recomputes it, and a unit test checks that counts_hf.csv covers all 7,084 rows and matches evidence/hf.txt. Intervals use the same paired article bootstrap as above.

|Language|Tokens|Tokens/message|× English [95%]|Tokens/word|Tokens/cluster|
|---|---:|---:|---:|---:|---:|
|English|31,422|31.05|1.00|1.435|0.238|
|Hindi|35,954|35.53|1.14 [1.13, 1.16]|1.402|0.418|
|Kannada|38,265|37.81|1.22 [1.20, 1.23]|2.377|0.423|
|Tamil|36,390|35.96|1.16 [1.14, 1.17]|2.169|0.365|
|Telugu|36,250|35.82|1.15 [1.14, 1.17]|2.140|0.473|
|Bengali|40,283|39.81|1.28 [1.26, 1.30]|2.065|0.493|
|Marathi|33,849|33.45|1.08 [1.07, 1.09]|1.777|0.421|

No row produced an unknown token in any language.

Three readings. First, the Hindi multiplier falls again, from 7.41× (GPT-2) and 1.57× (o200k_base) to 1.14×, on identical text. The magnitude of the tokenization penalty depends strongly on the tokenizer, and script characteristics alone cannot explain the observed differences. Second, the relative number alone can mislead: Sarvam-1 spends more on English (31.05 tokens per message vs 26.55 on o200k_base), so part of its smaller multiplier comes from a larger denominator. For input-token volume, compare absolute tokens per matched message within the route being priced: Hindi is 35.53 on Sarvam-1 vs 41.79 on o200k_base. Third, Hindi tokens per word (1.402) are now lower than English (1.435), while Hindi still needs 14.4% more tokens per matched message (35.53 vs 31.05). This reversal is the clearest demonstration that per-word fertility does not track the input volume of the same content.
