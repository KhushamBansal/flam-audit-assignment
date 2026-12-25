# The Audit · Khusham Bansal

**Recommendation.** Retire the fixed 6× Hindi budget. Replay matched requests on candidate models, test a 24-request long-context cap on the L4, and trial a conversational prompt in the two languages with human review.

|Question|Evidence and decision|
|---|---|
|What is held constant across languages?|[Corpus and tokenizer audit](partA/analysis.md) · [Routing memo](partA/memo.md)|
|Where does serving throughput fall?|[Capacity reconciliation](partB/answers.md)|
|How should tone change be tested?|[Launch memo](partC/memo.md)|
|How were the conclusions reached?|[Lab notebook](NOTEBOOK.md) · [AI use](AI_USAGE.md)|

## Reproduce

The original Flam starter kit is intentionally excluded from this public repository. Reviewers who received the assignment can extract their original `starter_kit` directory alongside this README (inside `your-submission/`). It is ignored by Git; please do not commit it. Saved evidence is included for inspection without the starter kit.

From this directory on macOS or Linux with Python 3.12 (tested on 3.12.16), run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
sh run.sh
```

The first run downloads public tokenizer files through tiktoken and Hugging Face. No API key, model weights or GPU are required. Run once before an offline demonstration. The corpus and [reference outputs](evidence/) are included. With the original starter kit restored, the script regenerates all seven evidence files, both per-line count CSVs and runs nine unit tests. The supplied starter files remain untouched. [Data attribution and restoration](partA/analysis.md) are in A1. Without the starter kit, the probe, FLORES evaluation, sensitivity analysis, Sarvam tokenizer analysis and Part C calculation still run; the unit suite skips the benchmark-log test.

## Inspect one result

```sh
python partA/audit.py sample
python partA/audit.py probe --text 'क्या तुमने खाना खा लिया?'
python partA/audit.py probe --file starter_kit/corpus_sample/hin_sample.txt
python partA/audit.py eval
python partA/sensitivity.py
python partB/check.py
python partA/hf_tokenizer.py  # Sarvam-1 at the pinned revision
python partB/check.py --kv-heads 4
python -m unittest -v test_audit
```

The single Hindi prompt gives 34 vs 8 tokens for five whitespace words. To audit the full Hindi multiplier, sum the tokens column for Hindi and English separately within one encoding. For o200k_base, 42,292 / 26,873 = 1.574. The live probe processes one message or a file of nonblank messages.

Halving KV heads halves bytes per token from 114,688 to 57,344 and doubles the estimated slots from 25.72 to 51.43 if everything else is held fixed. Only the first line of the counterfactual command changes. The remaining rows are the original observations. Throughput on a different model would require a new run.
