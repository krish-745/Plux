from bank.common import write_items
from bank.families.quant_units1.core import build as _build, generate as _generate

FAMILY = "quant_units1"

def build(seed=0):
    return _build(FAMILY, seed)

def generate(seed=0):
    return _generate(FAMILY, seed)

if __name__ == "__main__":
    write_items(FAMILY, generate())
