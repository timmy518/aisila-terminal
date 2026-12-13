"""시장 진단 점수."""
from macro.score_world import world_score
from macro.score_credit import credit_score
from macro.score_breadth import breadth_score
from macro.score_consumer import consumer_score
from macro.score_tech import tech_score
from macro.score_rate import rate_score

def _diagnose(fomc, gauges, breadth, indicators, period):
    """시장 상태를 6개 항목 1~5점으로 요약한다. period는 d1(최근 거래일) 또는 d20(최근 20거래일).
    직접 정한 단순 규칙이며 예측이 아니다."""
    k = 1 if period == "d20" else 1 / 3  # 하루 움직임은 20일 움직임보다 작으므로 기준값도 줄인다
    parts = []
    if fomc:
        parts.append(rate_score(fomc))
    if gauges:
        r = {s: v[period] for s, v in gauges["ret"].items()}
        parts.append(tech_score(r, k))
        parts.append(consumer_score(r, k))
    if breadth:
        parts.append(breadth_score(breadth, period))
    if gauges:
        parts.append(credit_score(r, indicators, k))
        parts.append(world_score(r, k))
    if not parts: return None
    total = sum(p[2] for p in parts) / len(parts)
    return {"total": round(total, 2), "label": "강세" if total >= 3.5 else "약세" if total <= 2.5 else "중립",
            "parts": [{"key": k, "name": n, "score": s, "text": t} for k, n, s, t in parts]}
