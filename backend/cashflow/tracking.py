"""Accumulate the existing report categories independently from the payout calendar."""


def record_income(totals, item, amount, rate, *, financial=True, pension=False):
    if financial:
        totals["financial_income_pre_tax"] += amount
    if item.apply_health:
        totals["health_qual_income"] += amount
        totals["health_prem_income"] += amount * 0.5 if pension else amount
    return amount * (1 - rate) if item.apply_tax else amount
