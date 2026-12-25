#!/bin/sh
set -eu
cd "$(dirname "$0")"
for required in starter_kit/fertility.py starter_kit/corpus_sample/eng_sample.txt starter_kit/corpus_sample/hin_sample.txt starter_kit/bench/bench_log.csv; do
    if [ ! -f "$required" ]; then
        printf '%s\n' 'The original Flam starter kit is required for the full reproduction run. Restore it locally as described in README.md.' >&2
        exit 1
    fi
done
mkdir -p evidence
python starter_kit/fertility.py --corpus eng=starter_kit/corpus_sample/eng_sample.txt --corpus hin=starter_kit/corpus_sample/hin_sample.txt > evidence/original.txt
python partA/audit.py sample > evidence/sample.txt
python partA/audit.py eval > evidence/eval.txt
python partA/sensitivity.py > evidence/sensitivity.txt
python partB/check.py > evidence/capacity.txt
python partA/hf_tokenizer.py > evidence/hf.txt
python partC/check.py > evidence/decision.txt
python -m unittest -v test_audit
cat evidence/*.txt
