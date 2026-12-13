"""미국 국채 경매 일정과 결과."""
from regional.http import get
from regional.memo import memo

TD_API = "https://www.treasurydirect.gov/TA_WS/securities/"
TYPE_KO = {"Bill": "단기 국채", "Note": "국채", "Bond": "장기 국채", "TIPS": "물가연동국채", "FRN": "변동금리채", "CMB": "현금관리채"}
term_ko = lambda term: str(term or "").replace("-Year", "년").replace("-Week", "주").replace("-Month", "개월").replace("-Day", "일")


def us_auctions(ctx):
    """위는 다가오는 경매(규모·재발행 여부), 아래는 최근 결과(낙찰 금리, 응찰률, 간접·직접·딜러 비중). 응찰률이 높을수록 수요가 좋다"""
    done = memo("td_auctioned", 1800, lambda: get(TD_API + "auctioned", timeout=15, params={"format": "json", "days": 45}).json())
    soon = memo("td_upcoming", 1800, lambda: get(TD_API + "upcoming", timeout=15, params={"format": "json"}).json())
    def bn(x):
        try: return float(x) / 1e9
        except (TypeError, ValueError): return None
    rows = []
    for a in soon[:12]:
        day, size = str(a.get("auctionDate") or "")[:10], bn(a.get("offeringAmount"))
        rows.append({"name": f"예정 {day[5:].replace('-', '/')} · {term_ko(a.get('securityTerm') or a.get('term'))} {TYPE_KO.get(a.get('securityType'), a.get('securityType') or '')}",
                     "value": f"${size:.0f}B" if size else "규모 미정", "chg": "재발행" if a.get("reopening") == "Yes" else "신규", "cls": "flat", "note": f"경매일 {day} · 발행일 {str(a.get('issueDate') or '')[:10]}"})
    seen = 0
    for a in done:
        if not a.get("bidToCoverRatio"): continue
        kind, term = a.get("securityType") or "", a.get("term") or a.get("securityTerm") or ""
        if kind == "Bill" and term not in ("4-Week", "13-Week", "26-Week", "52-Week"): continue  # 단기채는 대표 만기만
        try: rate, btc = float(a.get("highYield") or a.get("highInvestmentRate") or a.get("highDiscountRate")), float(a["bidToCoverRatio"])
        except (TypeError, ValueError): continue
        tot, ind, direct, dealer = (bn(a.get(k)) for k in ("totalAccepted", "indirectBidderAccepted", "directBidderAccepted", "primaryDealerAccepted"))
        share = lambda x: f"{x / tot * 100:.0f}%" if x is not None and tot else "–"
        day = str(a.get("auctionDate") or "")[:10]
        rows.append({"name": f"{day[5:].replace('-', '/')} · {term_ko(term)} {TYPE_KO.get(kind, kind)}", "value": f"{rate:.3f}%", "chg": f"응찰률 {btc:.2f}", "cls": "up" if btc >= 2.6 else "down" if btc < 2.3 else "flat",
                     "note": f"낙찰 금리 {rate:.3f}% · 응찰률 {btc:.2f}배 · 간접(해외 중앙은행 등) {share(ind)} · 직접 {share(direct)} · 프라이머리 딜러 {share(dealer)}" + (f" · 낙찰 ${tot:.0f}B" if tot else "")})
        seen += 1
        if seen >= 14: break
    return {"kind": "rows", "sub": "TreasuryDirect · 위는 다가오는 경매, 아래는 최근 결과 · 응찰률 2.6 이상 초록, 2.3 아래 빨강", "rows": rows}
