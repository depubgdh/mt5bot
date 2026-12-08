"""Indikatorlar va qaror qoidalari (tarmoqsiz, sof hisob-kitob)."""

def ema(values, n):
    k = 2 / (n + 1)
    out = [values[0]]
    for v in values[1:]:
        out.append(v * k + out[-1] * (1 - k))
    return out

def rsi(values, n=14):
    gain = loss = 0.0
    for i in range(1, len(values)):
        d = values[i] - values[i - 1]
        a = 1 / min(i, n)
        gain += (max(d, 0) - gain) * a
        loss += (max(-d, 0) - loss) * a
    if gain == 0 and loss == 0:
        return 50.0
    return 100.0 if loss == 0 else 100 - 100 / (1 + gain / loss)

def atr(candles, n=14):
    tr = [max(c["high"] - c["low"], abs(c["high"] - p["close"]), abs(c["low"] - p["close"]))
          for p, c in zip(candles, candles[1:])]
    return sum(tr[-n:]) / len(tr[-n:])

def summary(candles):
    close = [c["close"] for c in candles]
    e20, e50 = ema(close, 20)[-1], ema(close, 50)[-1]
    trend = "UP" if close[-1] > e20 > e50 else "DOWN" if close[-1] < e20 < e50 else "FLAT"
    return {"price": close[-1], "ema20": round(e20, 2), "ema50": round(e50, 2),
            "rsi": round(rsi(close), 1), "atr": round(atr(candles), 2), "trend": trend,
            "high_50": max(c["high"] for c in candles[-50:]),
            "low_50": min(c["low"] for c in candles[-50:])}

def technical_side(m15, h1):
    """Ikkala vaqt oralig'i bir tomonga qarasagina signal."""
    if m15["trend"] == h1["trend"] == "UP" and m15["rsi"] < 70:
        return "BUY"
    if m15["trend"] == h1["trend"] == "DOWN" and m15["rsi"] > 30:
        return "SELL"
    return "WAIT"

def final_side(tech, ai, min_conf):
    """AI texnik signalni tasdiqlashi shart."""
    if tech != "WAIT" and ai.get("action") == tech and ai.get("confidence", 0) >= min_conf:
        return tech
    return "WAIT"

def weakening(side, m5_candles):
    """Oxirgi YOPILGAN M5 sham EMA9 ni teskari kesdimi."""
    close = [c["close"] for c in m5_candles[:-1]]
    e = ema(close, 9)[-1]
    return close[-1] < e if side == "BUY" else close[-1] > e

def exit_reason(profit, peak, weak, target, early):
    if profit >= target:
        return "maqsadga yetdi"
    if profit >= early and weak:
        return "trend zaiflashdi, foyda olindi"
    if peak >= early and 0 < profit <= peak * 0.6:
        return "foyda qaytayotgan edi"
    return None

def stop_prices(side, price, atr_value, value_per_unit, max_loss, target):
    """value_per_unit: narx 1.0 ga o'zgarsa necha $ (0.01 lot XAUUSD da odatda 1$)."""
    sl_dist = min(atr_value * 1.5, max_loss / value_per_unit)
    tp_dist = target / value_per_unit
    s = 1 if side == "BUY" else -1
    return round(price - s * sl_dist, 2), round(price + s * tp_dist, 2)
