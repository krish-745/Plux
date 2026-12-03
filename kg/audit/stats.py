"""Wilson score interval and Cohen's kappa."""
from math import sqrt


def wilson(successes, n):
    if not n:
        return None
    p = successes / n
    z = 1.96
    center = (p + z*z/(2*n))/(1 + z*z/n)
    margin = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/(1 + z*z/n)
    return max(0.0, center-margin), min(1.0, center+margin)


def kappa(pairs):
    if not pairs:
        return None
    labels = set(x for pair in pairs for x in pair)
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    expected = sum(sum(a == x for a, _ in pairs) * sum(b == x for _, b in pairs) for x in labels) / n**2
    return (observed - expected) / (1 - expected) if expected < 1 else None
