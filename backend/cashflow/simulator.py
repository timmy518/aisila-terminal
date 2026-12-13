"""Build the 14-slot cashflow report with caller-supplied prices and exchange rate."""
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

    # 1. 고정/수동 자산 연산 (채권, 예금, 임대, 연금)
    for asset in portfolio.manual_assets:
        amts = [0.0] * 14
        tax_rate = 0.154
        tax_name = "이자소득세"
        is_financial = False
        is_pension = False

        if asset.asset_type == 'other':
            if '연금' in asset.name:
                tax_rate = 0.055; tax_name = "연금소득세"; is_pension = True
            else: tax_name = "기타소득세/임대소득"
        else: is_financial = True

        tax_str = f"적용됨 ({tax_rate*100:.1f}% {tax_name})" if asset.apply_tax else "미적용 (세전 수령)"

        if asset.asset_type in ['bond', 'deposit']:
            asset_summary["domestic_krw"] += asset.principal
            asset_summary["total_krw"] += asset.principal
            asset_summary["domestic_breakdown"].append({"name": asset.name, "value_krw": asset.principal})

        pre_tax_annual = 0.0

        # 예금 자산의 단리/월복리 세전 총액 계산
        if asset.asset_type == 'deposit':
            if asset.interest_type == 'compound':
                current_balance = asset.principal
                monthly_rate = asset.annual_rate / 12
                for m in range(12): current_balance += (current_balance * monthly_rate)
                pre_tax_annual = current_balance - asset.principal
            else:
                pre_tax_annual = asset.principal * asset.annual_rate
        else:
            pre_tax_annual = asset.principal * asset.annual_rate

        if is_financial: tax_tracking["financial_income_pre_tax"] += pre_tax_annual

        if asset.apply_health:
            if is_pension:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual * 0.5
            else:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual

        post_tax_annual = pre_tax_annual * (1 - tax_rate) if asset.apply_tax else pre_tax_annual

        # 🚀 [핵심 수정] 정기예금 분리 적용 구조
        if asset.asset_type == 'deposit':
            amts[13] = post_tax_annual  # 예금은 단리/복리 상관없이 무조건 14번째 칸에 일시불 배정
            monthly_cashflow[14] += post_tax_annual
        else:
            if asset.payment_frequency == 12:
                for m in range(12): amts[m] = post_tax_annual / 12; monthly_cashflow[m+1] += post_tax_annual / 12
            elif asset.payment_frequency == 4:
                for m in [2, 5, 8, 11]: amts[m] = post_tax_annual / 4; monthly_cashflow[m+1] += post_tax_annual / 4
            elif asset.payment_frequency == 2:
                for m in [5, 11]: amts[m] = post_tax_annual / 2; monthly_cashflow[m+1] += post_tax_annual / 2
            elif asset.payment_frequency == 1:
                # 🚀 채권(및 기타자산)의 연 1회 수령은 기존 약속대로 12월(11번 인덱스)에 정상 귀속
                amts[11] = post_tax_annual; monthly_cashflow[12] += post_tax_annual

        display_name = f"{asset.name} (세후)" if asset.apply_tax else f"{asset.name} (세전)"
        detailed_monthly.append({"name": display_name, "data": amts, "tax_info": tax_str})

    # 2. 실시간 주식/ETF 자산 연산
    for stock in portfolio.stocks:
        amts = [0.0] * 14
        pre_tax_annual = 0.0

        if stock.market == 'US':
            price_usd, div_usd = get_stock_data_us(stock.ticker)

            value_usd = price_usd * stock.shares
            value_krw = value_usd * usd_to_krw
            asset_summary["foreign_usd"] += value_usd
            asset_summary["total_krw"] += value_krw
            asset_summary["foreign_breakdown"].append({"name": stock.ticker.upper(), "value_usd": value_usd, "value_krw": value_krw})

            pre_tax_annual = div_usd * stock.shares * usd_to_krw
            tax_tracking["financial_income_pre_tax"] += pre_tax_annual

            if stock.apply_health:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual

            post_tax_annual = pre_tax_annual * (1 - 0.150) if stock.apply_tax else pre_tax_annual
            tax_str = "적용됨 (15.0% 해외주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            for m in [2, 5, 8, 11]: amts[m] = post_tax_annual / 4; monthly_cashflow[m+1] += post_tax_annual / 4

        elif stock.market == 'KR':
            price_krw, div_krw = get_stock_data_kr(stock.ticker)

            value_krw = price_krw * stock.shares
            asset_summary["domestic_krw"] += value_krw
            asset_summary["total_krw"] += value_krw
            asset_summary["domestic_breakdown"].append({"name": stock.ticker.upper(), "value_krw": value_krw})

            pre_tax_annual = div_krw * stock.shares
            tax_tracking["financial_income_pre_tax"] += pre_tax_annual

            if stock.apply_health:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual

            post_tax_annual = pre_tax_annual * (1 - 0.154) if stock.apply_tax else pre_tax_annual
            tax_str = "적용됨 (15.4% 국내주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            for m in [3, 11]: amts[m] = post_tax_annual / 2; monthly_cashflow[m+1] += post_tax_annual / 2

        display_ticker = f"{stock.ticker.upper()} (세후)" if stock.apply_tax else f"{stock.ticker.upper()} (세전)"
        detailed_monthly.append({"name": display_ticker, "data": amts, "tax_info": tax_str})

    return {
        "monthly_cashflow": monthly_cashflow,
        "detailed_monthly": detailed_monthly,
        "total_annual_cashflow": sum(monthly_cashflow.values()),
        "asset_summary": asset_summary,
        "tax_tracking": tax_tracking
    }
