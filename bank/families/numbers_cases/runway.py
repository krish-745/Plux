"""Runway case calculations, in thousands of rupees.

Cash flows are constant within each month. A hire starts at the beginning of
month three; the cash floor must be reached after that hire starts.
"""
from fractions import Fraction as F


def sheet(cash, floor, spend, revenue, hire):
    """Return named cells for cash available and the time to the floor."""
    net_burn = spend - revenue
    available = cash - floor
    before_hire = 2 * net_burn
    remaining = available - before_hire
    new_burn = net_burn + hire
    if net_burn <= 0 or remaining <= 0 or new_burn <= 0:
        raise ValueError("case must reach the floor after the hire starts")
    return {"net_burn": net_burn, "available": available,
            "before_hire": before_hire, "remaining": remaining,
            "new_burn": new_burn, "months": 2 + F(remaining, new_burn)}


def simulate(cash, floor, spend, revenue, hire):
    """Independently advance cash month by month, including the final fraction."""
    cash = F(cash)
    for month in range(10000):
        cost = spend + (hire if month >= 2 else 0)
        end = cash + revenue - cost
        if end <= floor:
            return F(month) + (cash - floor) / (cash - end)
        cash = end
    raise ValueError("floor not reached within simulation limit")


def cases():
    """Yield independently checked cases; amounts are in thousands of rupees."""
    for cash, floor, spend, revenue, hire in (
        (200, 20, 30, 10, 5), (240, 30, 40, 15, 10),
        (180, 20, 30, 10, 10), (300, 30, 50, 20, 15),
        (250, 25, 45, 15, 5), (320, 40, 55, 20, 10),
    ):
        cells = sheet(cash, floor, spend, revenue, hire)
        if cells["months"] == simulate(cash, floor, spend, revenue, hire):
            yield (cash, floor, spend, revenue, hire), cells
