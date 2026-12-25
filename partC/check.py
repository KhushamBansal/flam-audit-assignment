from math import comb


def pass_probability(p):
    return sum(
        comb(100, k) * p**k * (1 - p)**(100 - k)
        for k in range(65, 101)
    )


for p in (0.50, 0.70, 0.75):
    print(f"Preference {p:.0%}: {pass_probability(p):.4%}")
