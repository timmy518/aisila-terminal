"""Optional Polygon prices and annualized cash distributions."""
import secret_vault


def _polygon_key() -> str:
    return secret_vault.get_secret("POLYGON_API_KEY")


def previous_close(session, ticker, poly_key):
    price = 0.0
    try:
        url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/prev?adjusted=true&apiKey={poly_key}"
        res = session.get(url, timeout=5).json()
        if res.get("results"): price = float(res["results"][0]["c"])
    except Exception:
        pass
    return price


def annual_dividend(session, ticker, poly_key):
    div = 0.0
    try:
        url = f"https://api.polygon.io/v3/reference/dividends?ticker={ticker}&apiKey={poly_key}"
        res = session.get(url, timeout=5).json()
        if res.get("results"):
            latest = res["results"][0]
            div = float(latest.get("cash_amount", 0)) * float(latest.get("frequency", 4))
    except Exception:
        pass
    return div
