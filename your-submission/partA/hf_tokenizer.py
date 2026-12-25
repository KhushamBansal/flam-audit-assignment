"""Add an open Indic-aware tokenizer (Sarvam-1) to the A3 comparison.

Run from the repo root:
    python partA/hf_tokenizer.py > evidence/hf.txt
    python partA/hf_tokenizer.py --file path/to/tokenizer.json   # offline

Uses the same 1,012 aligned FLORES-200 devtest rows, the same preprocessing
(raw lines, no lowercasing, no special tokens), the same pooled ratios and the
same paired article bootstrap (seed 27, 2,000 draws) as `python partA/audit.py eval`.
Writes per-line counts to partA/counts_hf.csv.
"""

import argparse
import csv
from pathlib import Path

import regex
from tokenizers import Tokenizer

from audit import interval
from prepare import DATA, LANGS

REPO = "sarvamai/sarvam-1"
REVISION = "e9607337286ddf496d4a2562b194e489dcf3feea"  # Hugging Face commit sha of REPO; pinned for reproducibility


def read(path):
    return Path(path).read_text(encoding="utf8").splitlines()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", nargs="?", default=REPO)
    parser.add_argument("--revision", default=REVISION)
    parser.add_argument("--file", type=Path, help="local tokenizer.json instead")
    parser.add_argument("--out", type=Path, default=Path("partA/counts_hf.csv"))
    args = parser.parse_args()
    if args.file:
        tok, name = Tokenizer.from_file(str(args.file)), str(args.file)
    else:
        tok = Tokenizer.from_pretrained(args.repo, revision=args.revision)
        name = f"{args.repo}@{args.revision}"

    with (DATA / "metadata_devtest.tsv").open(encoding="utf8") as f:
        urls = [row["URL"] for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]
    unk = tok.token_to_id("<unk>")
    per_lang, totals, unknown = {}, {}, {}
    with args.out.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["encoding", "lang", "line", "tokens", "words", "clusters"])
        for lang in LANGS:
            lines = read(DATA / (lang + ".devtest"))
            assert len(lines) == len(urls) == 1012 and all(s.strip() for s in lines)
            counts, t, w, g, u = [], 0, 0, 0, 0
            for i, s in enumerate(lines, 1):
                ids = tok.encode(s, add_special_tokens=False).ids
                n, nw, ng = len(ids), len(s.split()), len(regex.findall(r"\X", s))
                writer.writerow([args.repo if not args.file else name, lang, i, n, nw, ng])
                counts.append(n)
                t, w, g = t + n, w + nw, g + ng
                u += sum(1 for x in ids if unk is not None and x == unk)
            per_lang[lang], totals[lang], unknown[lang] = counts, (t, w, g), u
    en = per_lang[LANGS[0]]
    print(name)
    print("lang tokens t/message rel_to_English 95%CI_low 95%CI_high t/word t/cluster unk")
    for lang in LANGS:
        t, w, g = totals[lang]
        lo, hi = interval(en, per_lang[lang], urls)
        print(lang, t, f"{t / 1012:.2f}", f"{t / sum(en):.4f}", f"{lo:.4f}", f"{hi:.4f}",
              f"{t / w:.4f}", f"{t / g:.4f}", unknown[lang])


if __name__ == "__main__":
    main()
