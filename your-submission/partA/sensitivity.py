"""Check how much v0 choices matter outside the sample."""

from audit import DATA, LANGS, ablation, read, tiktoken

enc = tiktoken.get_encoding("gpt2").encode_ordinary
print(
    "GPT2: language, non-whitespace codepoints/word, v0, case, split, pool, raw, clusters (t/unit)"
)
for lang in LANGS:
    lines = read(DATA / (lang + ".devtest"))
    words = [word for s in lines for word in s.split()]
    results = [
        ablation(lines, enc, mode)
        for mode in ("v0", "case", "split", "pool", "raw", "clusters")
    ]
    print(
        lang,
        round(sum(map(len, words)) / len(words), 4),
        *(round(v[0], 5) for v in results[:-1]),
        round(results[-1][1], 5)
    )
