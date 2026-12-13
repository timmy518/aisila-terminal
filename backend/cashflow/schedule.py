"""Payout slots 1–12 are months. Slot 13 is blank and 14 is reserved for deposits."""

SCHEDULES = {1: (12,), 2: (6, 12), 4: (3, 6, 9, 12), 12: tuple(range(1, 13))}


def allocate(totals, slots, amount):
    values = [0.0] * 14
    for slot in slots:
        values[slot - 1] = amount / len(slots)
        totals[slot] += values[slot - 1]
    return values
