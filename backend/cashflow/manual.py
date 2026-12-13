"""수동 자산 보고서."""
from cashflow.report import Report
from cashflow.categories import manual_tax
from cashflow.income import annual_income
from cashflow.schedule import SCHEDULES, allocate
from cashflow.tracking import record_income


def add_manual(assets, report: Report):
    for asset in assets:
        tax_rate, is_financial, is_pension, tax_str = manual_tax(asset)
        if asset.asset_type in ['bond', 'deposit']:
            report.asset_summary["domestic_krw"] += asset.principal
            report.asset_summary["total_krw"] += asset.principal
            report.asset_summary["domestic_breakdown"].append({"name": asset.name, "value_krw": asset.principal})

        pre_tax_annual = annual_income(asset)
        post_tax_annual = record_income(
            report.tax_tracking, asset, pre_tax_annual, tax_rate, financial=is_financial, pension=is_pension
        )

        slots = (14,) if asset.asset_type == "deposit" else SCHEDULES.get(asset.payment_frequency, ())
        amts = allocate(report.monthly_cashflow, slots, post_tax_annual)

        display_name = f"{asset.name} (세후)" if asset.apply_tax else f"{asset.name} (세전)"
        report.detailed_monthly.append({"name": display_name, "data": amts, "tax_info": tax_str})
