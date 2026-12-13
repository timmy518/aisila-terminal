"""나스닥 목표가와 의견 추이."""


def apply_consensus(nq, out, whole):
    c = nq.get("consensusOverview") or {}
    buy, hold, sell = (int(c.get(k) or 0) for k in ("buy", "hold", "sell"))
    if c.get("priceTarget") and buy + hold + sell:
        score = (buy + hold * 3 + sell * 5) / (buy + hold + sell)  # 1(매수)~5(매도)
        out.update(all=whole, source="nasdaq", count=buy + hold + sell, mean=c["priceTarget"], median=None, low=c.get("lowPriceTarget"), high=c.get("highPriceTarget"), buy=buy, hold=hold, sell=sell,
                   score=round(score, 2), rating="strong_buy" if score <= 1.5 else "buy" if score <= 2.5 else "hold" if score <= 3.5 else "underperform" if score <= 4.5 else "sell", basis="3m",
                   trend=[{"ts": h.get("x"), "mean": h.get("y"), "buy": (h.get("z") or {}).get("buy"), "hold": (h.get("z") or {}).get("hold"), "sell": (h.get("z") or {}).get("sell")}
                          for h in nq.get("historicalConsensus") or [] if h.get("y")])
