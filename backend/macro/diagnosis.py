"""시장 진단 점수."""

def _grade(value, cuts):
    """오름차순 기준값 4개로 1~5점을 매긴다."""
    return 1 + sum(value >= c for c in cuts)


def _diagnose(fomc, gauges, breadth, indicators, period):
    """시장 상태를 6개 항목 1~5점으로 요약한다. period는 d1(최근 거래일) 또는 d20(최근 20거래일).
    직접 정한 단순 규칙이며 예측이 아니다."""
    k = 1 if period == "d20" else 1 / 3  # 하루 움직임은 20일 움직임보다 작으므로 기준값도 줄인다
    cuts = lambda *values: [v * k for v in values]
    parts = []
    if fomc:
        path = fomc["path"][:4]
        change = path[-1]["after"] - path[0]["before"]
        direction = "거의 그대로일" if abs(change) < 0.125 else f"{abs(change) * 100:.0f}bp {'오를' if change > 0 else '내릴'}"
        parts.append(("rate", "금리 전망", _grade(-change, [-0.375, -0.125, 0.125, 0.375]),
                      f"선물 시장은 앞으로 회의 {len(path)}번 동안 기준금리가 {direction} 것으로 보고 있습니다."))
    if gauges:
        r = {s: v[period] for s, v in gauges["ret"].items()}
        gap = r["QQQ"] - r["SPXT"]
        note = "상승이 기술주에 쏠려 있습니다." if gap > 3 * k else "비기술주가 더 강합니다." if gap < -3 * k else "쏠림은 크지 않습니다."
        parts.append(("tech", "기술 쏠림", _grade(r["SPXT"], cuts(-3, -1, 1, 3)),
                      f"기술주(QQQ) {r['QQQ']:+.1f}%, 비기술주(SPXT) {r['SPXT']:+.1f}%. {note}"))
        gap = r["XLY"] - r["XLP"]
        note = "위험을 감수하는 쪽으로 기울어 있습니다." if gap > k else "방어적인 쪽으로 기울어 있습니다." if gap < -k else "뚜렷한 쏠림이 없습니다."
        parts.append(("consumer", "소비 방향", _grade(gap, cuts(-3, -1, 1, 3)),
                      f"경기소비재(XLY)가 필수소비재(XLP)보다 {gap:+.1f}%p. {note}"))
    if breadth:
        share = breadth["above20"] if period == "d20" else breadth["adv"] / max(breadth["total"], 1) * 100
        basis = "20거래일 전보다 높습니다" if period == "d20" else "최근 거래일에 올랐습니다"
        parts.append(("breadth", "시장 폭", _grade(share, [30, 45, 55, 70]),
                      f"S&P 500 종목의 {share:.0f}%가 {basis}. 최근 거래일은 상승 {breadth['adv']} · 하락 {breadth['dec']}."))
    if gauges:
        gap = r["HYG"] - r["IEF"]
        spread = f" 스프레드는 {indicators['hy_spread']:.2f}%p." if indicators and indicators.get("hy_spread") is not None else ""
        note = "신용 위험을 꺼리지 않는 분위기입니다." if gap > 0.5 * k else "신용 위험을 피하는 움직임이 있습니다." if gap < -0.5 * k else "신용 시장은 잠잠합니다."
        parts.append(("credit", "하이일드", _grade(gap, cuts(-1.5, -0.5, 0.5, 1.5)),
                      f"하이일드 채권(HYG)이 국채(IEF)보다 {gap:+.1f}%p.{spread} {note}"))
        world = (r["EFA"] + r["EEM"]) / 2
        note = "미국이 해외보다 강합니다." if r["SPY"] - world > k else "해외가 미국보다 강합니다." if r["SPY"] - world < -k else "미국과 해외가 비슷하게 움직입니다."
        parts.append(("global", "글로벌", _grade(world, cuts(-3, -1, 1, 3)),
                      f"미국(SPY) {r['SPY']:+.1f}%, 선진국(EFA) {r['EFA']:+.1f}%, 신흥국(EEM) {r['EEM']:+.1f}%. {note}"))
    if not parts: return None
    total = sum(p[2] for p in parts) / len(parts)
    return {"total": round(total, 2), "label": "강세" if total >= 3.5 else "약세" if total <= 2.5 else "중립",
            "parts": [{"key": k, "name": n, "score": s, "text": t} for k, n, s, t in parts]}
