"""All mutable totals belong to one simulation, never to a shared cache."""
from dataclasses import dataclass, field


@dataclass
class Report:
    monthly_cashflow: dict = field(default_factory=lambda: dict.fromkeys(range(1, 15), 0.0))
    detailed_monthly: list = field(default_factory=list)
    asset_summary: dict = field(default_factory=lambda: {
        "total_krw": 0.0, "foreign_usd": 0.0, "domestic_krw": 0.0,
        "foreign_breakdown": [], "domestic_breakdown": [],
    })
    tax_tracking: dict = field(default_factory=lambda: {
        "financial_income_pre_tax": 0.0, "health_qual_income": 0.0, "health_prem_income": 0.0,
    })

    def as_dict(self):
        return {
            "monthly_cashflow": self.monthly_cashflow,
            "detailed_monthly": self.detailed_monthly,
            "total_annual_cashflow": sum(self.monthly_cashflow.values()),
            "asset_summary": self.asset_summary,
            "tax_tracking": self.tax_tracking,
        }
