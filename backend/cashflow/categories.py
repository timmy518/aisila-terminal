"""수동 자산 분류와 표시 문구."""


def manual_tax(asset):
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
    return tax_rate, is_financial, is_pension, tax_str
