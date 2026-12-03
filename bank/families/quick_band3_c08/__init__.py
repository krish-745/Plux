FAMILY = "quick_band3_c08"


def generate(seed=0):
    from .gen import generate as build

    return build(seed=seed)

__all__ = ["FAMILY", "generate"]


if __name__ == "__main__":
    from bank.common import write_items

    print(write_items(FAMILY, generate(seed=0)))
