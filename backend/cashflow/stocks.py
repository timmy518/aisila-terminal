"""주식·ETF 보고서."""
from cashflow.report import Report
from cashflow.schedule import SCHEDULES, allocate
from cashflow.tracking import record_income


def add_stocks(stocks, usd_to_krw, get_stock_data_us, get_stock_data_kr, report: Report):
    for stock in stocks:

        if stock.market == 'US':
            price_usd, div_usd = get_stock_data_us(stock.ticker)

            value_usd = price_usd * stock.shares
            value_krw = value_usd * usd_to_krw
            report.asset_summary["foreign_usd"] += value_usd
            report.asset_summary["total_krw"] += value_krw
            report.asset_summary["foreign_breakdown"].append({"name": stock.ticker.upper(), "value_usd": value_usd, "value_krw": value_krw})

            pre_tax_annual = div_usd * stock.shares * usd_to_krw
            post_tax_annual = record_income(report.tax_tracking, stock, pre_tax_annual, 0.150)
            tax_str = "적용됨 (15.0% 해외주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            amts = allocate(report.monthly_cashflow, SCHEDULES[4], post_tax_annual)

        elif stock.market == 'KR':
            price_krw, div_krw = get_stock_data_kr(stock.ticker)

            value_krw = price_krw * stock.shares
            report.asset_summary["domestic_krw"] += value_krw
            report.asset_summary["total_krw"] += value_krw
            report.asset_summary["domestic_breakdown"].append({"name": stock.ticker.upper(), "value_krw": value_krw})

            pre_tax_annual = div_krw * stock.shares
            post_tax_annual = record_income(report.tax_tracking, stock, pre_tax_annual, 0.154)
            tax_str = "적용됨 (15.4% 국내주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            amts = allocate(report.monthly_cashflow, (4, 12), post_tax_annual)

        display_ticker = f"{stock.ticker.upper()} (세후)" if stock.apply_tax else f"{stock.ticker.upper()} (세전)"
        report.detailed_monthly.append({"name": display_ticker, "data": amts, "tax_info": tax_str})
