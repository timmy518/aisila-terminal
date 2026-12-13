"""Build the 14-slot cashflow report with caller-supplied prices and exchange rate."""
from cashflow.stocks import add_stocks
from cashflow.manual import add_manual
from cashflow.models import PortfolioRequest


def simulate(portfolio: PortfolioRequest, usd_to_krw, get_stock_data_us, get_stock_data_kr):
    # 1~12월(12칸) + 공백(1칸) + 연1회성예금(1칸) 합산용 14칸 해시맵 초기화
    monthly_cashflow = {month: 0.0 for month in range(1, 15)}
    detailed_monthly = []



    asset_summary = {
        "total_krw": 0.0, "foreign_usd": 0.0, "domestic_krw": 0.0,
        "foreign_breakdown": [], "domestic_breakdown": []
    }

    tax_tracking = {
        "financial_income_pre_tax": 0.0,
        "health_qual_income": 0.0,
        "health_prem_income": 0.0
    }

    add_manual(portfolio.manual_assets, monthly_cashflow, detailed_monthly, asset_summary, tax_tracking)
    add_stocks(portfolio.stocks, usd_to_krw, get_stock_data_us, get_stock_data_kr,
               monthly_cashflow, detailed_monthly, asset_summary, tax_tracking)
    return {
        "monthly_cashflow": monthly_cashflow,
        "detailed_monthly": detailed_monthly,
        "total_annual_cashflow": sum(monthly_cashflow.values()),
        "asset_summary": asset_summary,
        "tax_tracking": tax_tracking
    }
