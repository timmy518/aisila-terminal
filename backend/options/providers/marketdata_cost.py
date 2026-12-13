"""MarketData 크레딧 과소비 방지."""
import time


def check_cost(body, used, st, nxt):
    n = len(body.get("optionSymbol") or [])
    if used and used > max(10, 3 * (n // 1000 + 1)):  # 문서(계약 1,000개당 1크레딧)보다 훨씬 많이 들면 초기화까지 쉰다 — 몇 번 만에 하루치를 다 쓰지 않게
        st["pause"] = (st.get("reset") or nxt) if (st.get("reset") or 0) > time.time() else nxt
        st["error"] = "크레딧이 문서보다 많이 듦 (계약 " + str(n) + "개에 " + str(used) + ") — 초기화까지 쉼"
