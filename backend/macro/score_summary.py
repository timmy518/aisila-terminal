"""시장 진단 종합 점수와 표시."""


def summarize_scores(parts):
    if not parts: return None
    total = sum(p[2] for p in parts) / len(parts)
    return {"total": round(total, 2), "label": "강세" if total >= 3.5 else "약세" if total <= 2.5 else "중립",
            "parts": [{"key": k, "name": n, "score": s, "text": t} for k, n, s, t in parts]}
