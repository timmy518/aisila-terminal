"""Build the 14-slot cashflow report with caller-supplied prices and exchange rate."""
from cashflow.report import Report
from cashflow.stocks import add_stocks
from cashflow.manual import add_manual
from cashflow.models import PortfolioRequest


def simulate(portfolio: PortfolioRequest, usd_to_krw, get_stock_data_us, get_stock_data_kr):
    report = Report()
    add_manual(portfolio.manual_assets, report)
    add_stocks(portfolio.stocks, usd_to_krw, get_stock_data_us, get_stock_data_kr, report)
    return report.as_dict()
