"""Score zero-based question flags against a script's planted flaws."""


def score(script, flagged_indexes):
    """Return counts and ratios; an empty denominator yields 0.0."""
    flags = set(flagged_indexes)
    if any(type(index) is not int or not 0 <= index < len(script['questions']) for index in flags):
        raise ValueError('flags must be zero-based question indexes')
    planted = {entry['index'] for entry in script['planted']}
    found = len(flags & planted)
    return {
        'found': found,
        'missed': len(planted - flags),
        'false_flags': len(flags - planted),
        'recall': found / len(planted) if planted else 0.0,
        'precision': found / len(flags) if flags else 0.0,
    }
