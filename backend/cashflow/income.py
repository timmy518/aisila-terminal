"""수동 자산 연간 소득."""


def annual_income(asset):
    if asset.asset_type != "deposit" or asset.interest_type != "compound":
        return asset.principal * asset.annual_rate
    balance = asset.principal
    monthly_rate = asset.annual_rate / 12
    for _ in range(12):
        balance += balance * monthly_rate
    return balance - asset.principal
