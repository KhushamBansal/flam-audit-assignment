"""Run from the repo root. Compare one change at a time to the actual v0."""

import argparse
import csv
import random
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import regex
import tiktoken
from prepare import DATA, LANGS

ROOT = DATA.parents[1]

SPECS = ("gpt2", "o200k_base")


def read(path):
    return Path(path).read_text(encoding="utf8").splitlines()


def nfc(s):
    return unicodedata.normalize("NFC", s)


def ablation(lines, encode, mode):
    strings = [
        s.strip() if mode == "raw" else nfc(s.strip()) for s in lines if s.strip()
    ]
    if mode != "case":
        strings = [s.lower() for s in strings]
    counts = [len(encode(s)) for s in strings]
    words = [len(s.split() if mode == "split" else s.split(" ")) for s in strings]
    chars = [
        len(regex.findall(r"\X", s)) if mode == "clusters" else len(s) for s in strings
    ]

    def ratio(den):
        if mode == "pool":
            return sum(counts) / sum(den)
        return sum(t / d for t, d in zip(counts, den)) / len(den)

    return ratio(words), ratio(chars), sum(counts), sum(words), sum(chars)


def smoke():
    if not (ROOT / "starter_kit/fertility.py").is_file():
        raise SystemExit("Restore the original Flam starter kit locally (see README.md).")
    sys.path.insert(0, str(ROOT / "starter_kit"))
    import fertility

    enc = fertility.load_tokenizer("gpt2")
    files = [
        ROOT / f"starter_kit/corpus_sample/{lang}_sample.txt" for lang in ("eng", "hin")
    ]
    print(
        "mode     en/w    hi/w    H/E     en/unit hi/unit H/E    (tokens,words,units) EN HI"
    )
    for mode in ("v0", "case", "split", "pool", "raw", "clusters"):
        a, b = [ablation(read(p), enc, mode) for p in files]
        if mode == "v0":
            for p, result in zip(files, (a, b)):
                assert result[:2] == fertility.analyze(fertility.read_lines(p), enc)
        print(
            f"{mode:8}",
            *(f"{x:.5f}" for x in (a[0], b[0], b[0] / a[0], a[1], b[1], b[1] / a[1])),
            a[2:],
            b[2:],
        )
    for s in ("a  b", "a\tb", "a\u00a0b", "GPU", "gpu", "कि"):
        print(
            repr(s),
            enc(s),
            len(s.split(" ")),
            len(s.split()),
            len(s),
            len(regex.findall(r"\X", s)),
        )
    for p in files:
        lines = read(p)
        print(p.stem, "NFC changes", sum(nfc(s) != s for s in lines))
    # Full-sample negative control for the seed.
    for seed in (1337, 42):
        random.seed(seed)
        print(seed, [fertility.analyze(fertility.read_lines(p), enc) for p in files])


def metrics(lines, encode):
    if not lines or any(not s.strip() for s in lines):
        raise ValueError("Empty input or blank row. Check alignment.")
    return [
        (
            len(encode(s)),
            len(s.split()),
            len(regex.findall(r"\X", s)),
            len(s),
            len(s.encode()),
        )
        for s in lines
    ]


def interval(en, other, urls):
    # Same article sample for both languages. Preserve within-article dependence.
    groups = defaultdict(lambda: [0, 0])
    for x, y, key in zip(en, other, urls, strict=True):
        groups[key][0] += x
        groups[key][1] += y
    rng = random.Random(27)
    values = list(groups.values())
    ratios = []
    for _ in range(2000):
        x, y = zip(*rng.choices(values, k=len(values)))
        ratios.append(sum(y) / sum(x))
    ratios.sort()
    return ratios[49], ratios[1949]


def evaluate():
    with (DATA / "metadata_devtest.tsv").open(encoding="utf8") as f:
        meta = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    urls = [row["URL"] for row in meta]
    print(len(set(urls)), "articles", Counter(row["domain"] for row in meta))
    assert len(meta) == 1012
    corpora = {lang: read(DATA / (lang + ".devtest")) for lang in LANGS}
    for lang, lines in corpora.items():
        assert len(lines) == len(meta)
        print(lang, "NFC changes", sum(s != nfc(s) for s in lines))
    with open("partA/counts.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "encoding",
                "lang",
                "line",
                "tokens",
                "words",
                "clusters",
                "codepoints",
                "bytes",
            ]
        )
        print(
            "lang tokens words t/line rel 95%CI t/word t/cluster t/cp t/byte cp/w NFC_tokens"
        )
        for spec in SPECS:
            print(spec)
            enc = tiktoken.get_encoding(spec).encode_ordinary
            for lang, lines in corpora.items():
                rows = metrics(lines, enc)
                writer.writerows((spec, lang, i, *row) for i, row in enumerate(rows, 1))
                tokens = [row[0] for row in rows]
                if lang == LANGS[0]:
                    en = tokens
                t, w, g, c, b = map(sum, zip(*rows))
                numbers = (
                    mean(tokens),
                    t / sum(en),
                    *interval(en, tokens, urls),
                    t / w,
                    t / g,
                    t / c,
                    t / b,
                    c / w,
                )
                print(
                    lang,
                    t,
                    w,
                    *(f"{x:.4f}" for x in numbers),
                    sum(len(enc(nfc(s))) for s in lines),
                )
                if lang == "hin_Deva":
                    print(
                        "first 10 vs last 10 aligned ratios",
                        sum(tokens[:10]) / sum(en[:10]),
                        sum(tokens[-10:]) / sum(en[-10:]),
                    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["sample", "eval", "probe"])
    parser.add_argument("--text")
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    if args.mode == "sample":
        smoke()
    elif args.mode == "eval":
        evaluate()
    else:
        lines = read(args.file) if args.file else [args.text or input()]
        for name in SPECS:
            encode = tiktoken.get_encoding(name).encode_ordinary
            rows = metrics(lines, encode)
            t, w, g, c, b = map(sum, zip(*rows))
            print(
                name,
                "tokens words clusters codepoints bytes",
                t,
                w,
                g,
                c,
                b,
                "t/line",
                t / len(lines),
                "t/word",
                t / w,
            )
