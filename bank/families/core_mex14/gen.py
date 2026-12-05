"""Bank generator for MEX14."""

from bank.families import core_engg


def generate(_seed=0):
    return core_engg.generate("mex14")


if __name__ == "__main__":
    core_engg.main("mex14")
