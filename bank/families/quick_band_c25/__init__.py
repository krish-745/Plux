from .gen import FAMILY, generate

__all__ = ["FAMILY", "generate"]

if __name__ == "__main__":
    from bank.common import write_items

    print(write_items(FAMILY, generate(seed=0)))
