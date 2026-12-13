"""Build the 14-slot cashflow report with caller-supplied prices and exchange rate."""
from cashflow.manual import add_manual
from cashflow.schedule import SCHEDULES, allocate
from cashflow.tracking import record_income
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
    # 2. 실시간 주식/ETF 자산 연산
    for stock in portfolio.stocks:
        pre_tax_annual = 0.0

        if stock.market == 'US':
            price_usd, div_usd = get_stock_data_us(stock.ticker)

            value_usd = price_usd * stock.shares
            value_krw = value_usd * usd_to_krw
            asset_summary["foreign_usd"] += value_usd
            asset_summary["total_krw"] += value_krw
            asset_summary["foreign_breakdown"].append({"name": stock.ticker.upper(), "value_usd": value_usd, "value_krw": value_krw})

            pre_tax_annual = div_usd * stock.shares * usd_to_krw
            post_tax_annual = record_income(tax_tracking, stock, pre_tax_annual, 0.150)
            tax_str = "적용됨 (15.0% 해외주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            amts = allocate(monthly_cashflow, SCHEDULES[4], post_tax_annual)

        elif stock.market == 'KR':
            price_krw, div_krw = get_stock_data_kr(stock.ticker)

            value_krw = price_krw * stock.shares
            asset_summary["domestic_krw"] += value_krw
            asset_summary["total_krw"] += value_krw
            asset_summary["domestic_breakdown"].append({"name": stock.ticker.upper(), "value_krw": value_krw})

            pre_tax_annual = div_krw * stock.shares
            post_tax_annual = record_income(tax_tracking, stock, pre_tax_annual, 0.154)
            tax_str = "적용됨 (15.4% 국내주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            amts = allocate(monthly_cashflow, (4, 12), post_tax_annual)

        display_ticker = f"{stock.ticker.upper()} (세후)" if stock.apply_tax else f"{stock.ticker.upper()} (세전)"
        detailed_monthly.append({"name": display_ticker, "data": amts, "tax_info": tax_str})

    return {
        "monthly_cashflow": monthly_cashflow,
        "detailed_monthly": detailed_monthly,
        "total_annual_cashflow": sum(monthly_cashflow.values()),
        "asset_summary": asset_summary,
        "tax_tracking": tax_tracking
    }
